import { browserSpeech } from "./browserSpeech";
import { cloudSpeech } from "./cloudSpeech";

let cloudFailureNotified = false;
let deviceFailureNotified = false;

function notifyDeviceFailure(notify) {
  if (!deviceFailureNotified) {
    deviceFailureNotified = true;
    notify?.("The device voice could not play. Check your voice settings.");
  }
}

export const speech = {
  isSupported: browserSpeech.isSupported.bind(browserSpeech),
  getVoices: browserSpeech.getVoices.bind(browserSpeech),
  onVoicesChanged: browserSpeech.onVoicesChanged.bind(browserSpeech),

  speak(text, options, onEnd, notify) {
    if (options.engine !== "cloud") {
      browserSpeech.speak(text, options, onEnd, () =>
        notifyDeviceFailure(notify),
      );
      return;
    }

    cloudSpeech.speak(text, options, onEnd).catch((error) => {
      if (error.name === "AbortError") {
        return;
      }
      cloudSpeech.cancel();
      browserSpeech.speak(text, options, onEnd, () =>
        notifyDeviceFailure(notify),
      );
      if (!cloudFailureNotified) {
        cloudFailureNotified = true;
        notify?.("Cloud voice failed. Using the device voice.");
      }
    });
  },

  cancel() {
    cloudSpeech.cancel();
    browserSpeech.cancel();
  },

  prefetch(text) {
    return cloudSpeech.prefetch(text);
  },
};
