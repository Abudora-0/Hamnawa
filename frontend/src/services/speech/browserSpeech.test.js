import { beforeAll, beforeEach, describe, expect, it, vi } from "vitest";

let browserSpeech;
let lastUtterance;

beforeAll(async () => {
  vi.stubGlobal("window", {
    speechSynthesis: {
      getVoices: () => [{ name: "English", lang: "en-US" }],
      speak: vi.fn(),
      cancel: vi.fn(),
      addEventListener: vi.fn(),
      removeEventListener: vi.fn(),
    },
  });
  vi.stubGlobal(
    "SpeechSynthesisUtterance",
    vi.fn(function Utterance(text) {
      this.text = text;
      lastUtterance = this;
    }),
  );
  ({ browserSpeech } = await import("./browserSpeech"));
});

beforeEach(() => {
  window.speechSynthesis.speak.mockClear();
  window.speechSynthesis.cancel.mockClear();
  lastUtterance = null;
});

describe("browser speech", () => {
  it("reports support and speaks Urdu with the selected rate", () => {
    expect(browserSpeech.isSupported()).toBe(true);
    const onEnd = vi.fn();
    browserSpeech.speak("یہ متن ہے", { rate: 1.5, voiceName: "" }, onEnd);
    expect(lastUtterance.lang).toBe("ur-PK");
    expect(lastUtterance.rate).toBe(1.5);
    lastUtterance.onend();
    lastUtterance.onend();
    expect(onEnd).toHaveBeenCalledOnce();
  });

  it.each(["canceled", "interrupted"])(
    "does not report %s as a real error",
    (error) => {
      const onError = vi.fn();
      browserSpeech.speak("Hello", { rate: 1, voiceName: "" }, vi.fn(), onError);
      lastUtterance.onerror({ error });
      expect(onError).not.toHaveBeenCalled();
    },
  );

  it("reports other speech errors and cancels speech", () => {
    const onError = vi.fn();
    browserSpeech.speak("Hello", { rate: 1, voiceName: "" }, vi.fn(), onError);
    lastUtterance.onerror({ error: "audio-busy" });
    expect(onError).toHaveBeenCalledOnce();
    browserSpeech.cancel();
    expect(window.speechSynthesis.cancel).toHaveBeenCalledOnce();
  });
});
