import { useRef, useState } from "react";
import { useSpeaker } from "../hooks/useSpeaker";
import { useAnnouncer } from "../context/AnnouncementContext";
import { getJSON, setJSON } from "../utils/storage";
import { speech } from "../services/speech";
import PageHeader from "../components/PageHeader";
import EmptyState from "../components/EmptyState";

const QUICK_PHRASES_KEY = "hamnawa-quick-phrases";
const SPEAK_HISTORY_KEY = "hamnawa-speak-history";
const defaultPhrases = [
  "Yes",
  "No",
  "Thank you",
  "Please wait",
  "I need help",
  "Excuse me",
  "Please repeat that",
  "Where is the restroom",
];

function readList(key, fallback) {
  const value = getJSON(key, fallback);
  return Array.isArray(value) ? value.filter((item) => typeof item === "string") : fallback;
}

function SpeakAloud() {
  const [text, setText] = useState("");
  const [newPhrase, setNewPhrase] = useState("");
  const [phrases, setPhrases] = useState(() =>
    readList(QUICK_PHRASES_KEY, defaultPhrases),
  );
  const [history, setHistory] = useState(() =>
    readList(SPEAK_HISTORY_KEY, []),
  );
  const quickPhrasesRef = useRef(null);
  const { speak, stop, isSpeaking } = useSpeaker();
  const { announce } = useAnnouncer();

  function saveHistory(value) {
    const nextHistory = [value, ...history.filter((item) => item !== value)].slice(
      0,
      20,
    );
    setHistory(nextHistory);
    setJSON(SPEAK_HISTORY_KEY, nextHistory);
  }

  function speakText(value) {
    const trimmedValue = value.trim();
    if (!trimmedValue) {
      return;
    }
    setText(trimmedValue);
    saveHistory(trimmedValue);
    speak(trimmedValue);
  }

  function handleSubmit(event) {
    event.preventDefault();
    speakText(text);
  }

  function handleTextKeyDown(event) {
    if (event.ctrlKey && event.key === "Enter") {
      event.preventDefault();
      speakText(text);
    }
  }

  function addPhrase(event) {
    event.preventDefault();
    const trimmedPhrase = newPhrase.trim();
    if (!trimmedPhrase || phrases.includes(trimmedPhrase)) {
      return;
    }
    const nextPhrases = [...phrases, trimmedPhrase];
    setPhrases(nextPhrases);
    setJSON(QUICK_PHRASES_KEY, nextPhrases);
    setNewPhrase("");
    announce("Phrase added");
  }

  function removePhrase(phrase) {
    const nextPhrases = phrases.filter((item) => item !== phrase);
    setPhrases(nextPhrases);
    setJSON(QUICK_PHRASES_KEY, nextPhrases);
    announce("Phrase removed");
    requestAnimationFrame(() => quickPhrasesRef.current?.focus());
  }

  function clearHistory() {
    setHistory([]);
    setJSON(SPEAK_HISTORY_KEY, []);
    announce("Speaking history cleared");
  }

  if (!speech.isSupported()) {
    return (
      <section>
        <PageHeader
          eyebrow="Speak Aloud / Hands free"
          title="Speak Aloud"
          description="Type a message for Hamnawa to say out loud."
        />
        <p role="alert">
          Speech is not supported in this browser. You can still type and use
          the other accessibility features.
        </p>
      </section>
    );
  }

  return (
    <section className="speak-page">
      <PageHeader
        eyebrow="Speak Aloud / Hands free"
        title="Speak Aloud"
        description="Type a message for Hamnawa to say out loud."
      />
      <form className="speak-form panel" onSubmit={handleSubmit}>
        <label htmlFor="speak-text">Type what you want to say</label>
        <textarea
          id="speak-text"
          value={text}
          onChange={(event) => setText(event.target.value)}
          onKeyDown={handleTextKeyDown}
          rows="5"
        />
        <div className="speak-actions">
          <button className="btn" type="submit">Speak</button>
          <button
            className="btn-ghost"
            type="button"
            aria-disabled={!isSpeaking}
            onClick={() => {
              if (isSpeaking) {
                stop();
              }
            }}
          >
            Stop
          </button>
          <button className="btn-ghost" type="button" onClick={() => setText("")}>
            Clear
          </button>
        </div>
      </form>
      <p className="speak-status">
        {isSpeaking ? (
          <>
            <span className="sound-bars is-playing" aria-hidden="true">
              <i /><i /><i /><i />
            </span>{" "}
            Speaking
          </>
        ) : ""}
      </p>

      <h2>Quick phrases</h2>
      <span className="thread thread-under" aria-hidden="true" />
      <div className="quick-phrases" ref={quickPhrasesRef} tabIndex={-1}>
        {phrases.map((phrase) => (
          <div className="quick-phrase" key={phrase}>
            <button className="btn-ghost" type="button" onClick={() => speakText(phrase)}>
              {phrase}
            </button>
            <button
              className="phrase-remove"
              type="button"
              onClick={() => removePhrase(phrase)}
              aria-label={`Remove ${phrase}`}
            >
              <svg aria-hidden="true" viewBox="0 0 24 24">
                <path d="m6 6 12 12M18 6 6 18" fill="none" stroke="currentColor" strokeLinecap="round" strokeWidth="2" />
              </svg>
            </button>
          </div>
        ))}
      </div>
      <form className="add-phrase panel" onSubmit={addPhrase}>
        <label htmlFor="new-phrase">New phrase</label>
        <input
          id="new-phrase"
          value={newPhrase}
          onChange={(event) => setNewPhrase(event.target.value)}
        />
        <button className="btn" type="submit">Add phrase</button>
      </form>

      <h2>History</h2>
      <span className="thread thread-under" aria-hidden="true" />
      {history.length ? (
        <>
          <ol className="speak-history">
            {history.map((item) => (
              <li key={item}>
                <span>{item}</span>
                <button className="btn-ghost" type="button" onClick={() => speakText(item)}>
                  Speak again
                </button>
              </li>
            ))}
          </ol>
          <button className="btn-ghost" type="button" onClick={clearHistory}>
            Clear history
          </button>
        </>
      ) : (
        <EmptyState
          title="No speaking history yet"
          description="Try a phrase and it will appear here for quick access."
          action={
            <button
              className="btn"
              type="button"
              onClick={() => document.getElementById("speak-text")?.focus()}
            >
              Write something
            </button>
          }
        />
      )}
    </section>
  );
}

export default SpeakAloud;
