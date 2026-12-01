import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

const browserSpeech = {
  isSupported: vi.fn(() => true),
  getVoices: vi.fn(() => []),
  onVoicesChanged: vi.fn(() => () => {}),
  speak: vi.fn(),
  cancel: vi.fn(),
};

async function loadSpeech(apiFails = false) {
  vi.resetModules();
  vi.doMock("./browserSpeech", () => ({ browserSpeech }));
  vi.doMock("../api", () => ({
    synthesizeSpeech: apiFails
      ? vi.fn().mockRejectedValue(new Error("Unavailable"))
      : vi.fn().mockResolvedValue(new Blob(["audio"])),
  }));
  return import("./index");
}

beforeEach(() => {
  browserSpeech.speak.mockClear();
  browserSpeech.cancel.mockClear();
  vi.stubGlobal("URL", {
    createObjectURL: vi.fn(() => "blob:test"),
    revokeObjectURL: vi.fn(),
  });
  vi.stubGlobal(
    "Audio",
    vi.fn(function Audio() {
      this.play = vi.fn(() => Promise.resolve());
      this.pause = vi.fn();
    }),
  );
});

afterEach(() => {
  vi.restoreAllMocks();
  vi.unstubAllEnvs();
});

describe("speech facade", () => {
  it("uses the device voice without calling cloud speech", async () => {
    const { speech } = await loadSpeech();
    const notify = vi.fn();
    speech.speak(
      "Hello",
      { rate: 1, voiceName: "", engine: "device" },
      vi.fn(),
      notify,
    );
    expect(browserSpeech.speak).toHaveBeenCalledOnce();
    const onError = browserSpeech.speak.mock.calls[0][3];
    onError({ error: "audio-busy" });
    expect(notify).toHaveBeenCalledWith(
      "The device voice could not play. Check your voice settings.",
    );
    expect(notify.mock.calls.every(([value]) => typeof value === "string")).toBe(
      true,
    );
  });

  it("plays cloud audio and completes when the audio ends", async () => {
    const { speech } = await loadSpeech();
    const onEnd = vi.fn();
    speech.speak("Hello", { rate: 1.25, voiceName: "", engine: "cloud" }, onEnd);
    await vi.waitFor(() => expect(Audio).toHaveBeenCalledOnce());
    const audio = Audio.mock.results[0].value;
    expect(audio.playbackRate).toBe(1.25);
    audio.onended();
    expect(onEnd).toHaveBeenCalledOnce();
  });

  it("falls back to device voice and sends string notifications once", async () => {
    const { speech } = await loadSpeech(true);
    const notify = vi.fn();
    speech.speak("Hello", { rate: 1, voiceName: "", engine: "cloud" }, vi.fn(), notify);
    await vi.waitFor(() => expect(browserSpeech.speak).toHaveBeenCalledOnce());
    expect(notify).toHaveBeenCalledWith(
      "Cloud voice failed. Using the device voice.",
    );
    expect(notify.mock.calls.every(([value]) => typeof value === "string")).toBe(
      true,
    );
  });
});
