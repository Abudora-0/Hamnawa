import { afterEach, describe, expect, it, vi } from "vitest";

async function loadApi(useMock) {
  vi.resetModules();
  vi.stubEnv("VITE_USE_MOCK", String(useMock));
  return import("./api");
}

afterEach(() => {
  vi.restoreAllMocks();
  vi.unstubAllEnvs();
});

describe("api real mode", () => {
  it("uploads a file with its language", async () => {
    const api = await loadApi(false);
    const responseDocument = { id: "doc-1" };
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue(
        new Response(JSON.stringify(responseDocument), { status: 201 }),
      ),
    );
    const file = new File(["content"], "notes.pdf", { type: "application/pdf" });

    await expect(api.uploadDocument(file, "ur")).resolves.toEqual(
      responseDocument,
    );
    const [, options] = fetch.mock.calls[0];
    expect(options.method).toBe("POST");
    expect(options.body.get("file")).toBe(file);
    expect(options.body.get("language")).toBe("ur");
    expect(options.body.get("notes")).toBe("false");
  });

  it("sends the speaker notes choice", async () => {
    const api = await loadApi(false);
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue(new Response("{}", { status: 201 })),
    );
    const file = new File(["content"], "deck.pptx");
    await api.uploadDocument(file, "auto", undefined, { notes: true });
    expect(fetch.mock.calls[0][1].body.get("notes")).toBe("true");
  });

  it("opens the bundled sample without calling the server", async () => {
    const api = await loadApi(false);
    vi.stubGlobal("fetch", vi.fn());
    await expect(api.getDocument("doc-1")).resolves.toHaveProperty(
      "title",
      "Introduction to Software Engineering",
    );
    await expect(api.deleteDocument("doc-1")).resolves.toBeUndefined();
    expect(fetch).not.toHaveBeenCalled();
  });

  it("gets and deletes a document", async () => {
    const api = await loadApi(false);
    vi.stubGlobal(
      "fetch",
      vi.fn()
        .mockResolvedValueOnce(
          new Response(JSON.stringify({ id: "doc-1" }), { status: 200 }),
        )
        .mockResolvedValueOnce(new Response(null, { status: 204 })),
    );

    await expect(api.getDocument("doc-9")).resolves.toEqual({ id: "doc-1" });
    await expect(api.deleteDocument("doc-9")).resolves.toBeUndefined();
    expect(fetch.mock.calls[1][1].method).toBe("DELETE");
  });

  it("returns a speech blob and rethrows abort errors", async () => {
    const api = await loadApi(false);
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue(
        new Response("audio", {
          status: 200,
          headers: { "Content-Type": "audio/mpeg" },
        }),
      ),
    );
    await expect(
      api.synthesizeSpeech({ text: "Hello", lang: "en-US", voice: null }),
    ).resolves.toBeInstanceOf(Blob);

    const abortError = new DOMException("Aborted", "AbortError");
    fetch.mockRejectedValueOnce(abortError);
    await expect(
      api.synthesizeSpeech(
        { text: "Hello", lang: "en-US", voice: null },
        new AbortController().signal,
      ),
    ).rejects.toBe(abortError);
  });
});

describe("api mock mode", () => {
  it("uploads using the file name as the title", async () => {
    const api = await loadApi(true);
    const file = new File(["content"], "sample.pdf");
    await expect(api.uploadDocument(file)).resolves.toMatchObject({
      title: "sample",
    });
  });

  it("returns the sample document and does nothing on delete", async () => {
    const api = await loadApi(true);
    await expect(api.getDocument("doc-1")).resolves.toHaveProperty("id");
    await expect(api.deleteDocument("doc-1")).resolves.toBeUndefined();
  });

  it("rejects cloud synthesis", async () => {
    const api = await loadApi(true);
    await expect(
      api.synthesizeSpeech({ text: "Hello", lang: "en-US", voice: null }),
    ).rejects.toThrow("Cloud voice is not available.");
  });
});
