import { Link } from "react-router-dom";
import {
  NextIcon,
  NextSectionIcon,
  PauseIcon,
  PlayIcon,
  PreviousIcon,
  PreviousSectionIcon,
} from "../ui/icons";

function ControlIcon({ type }) {
  const icons = {
    previousSection: PreviousSectionIcon,
    previous: PreviousIcon,
    play: PlayIcon,
    pause: PauseIcon,
    next: NextIcon,
    nextSection: NextSectionIcon,
  };
  const Icon = icons[type];
  return <Icon />;
}

function WaveProgress({ index, total }) {
  return (
    <div className="wave-progress" aria-hidden="true">
      {Array.from({ length: 48 }, (_, barIndex) => (
        <span
          key={barIndex}
          className={barIndex < (total ? ((index + 1) / total) * 48 : 0) ? "is-read" : ""}
          style={{ "--bar-height": `${24 + ((barIndex * 13) % 62)}%` }}
        />
      ))}
    </div>
  );
}

function ReaderControls({
  isPlaying,
  speed,
  index,
  total,
  actions,
}) {
  return (
    <div className="reader-controls panel">
      <WaveProgress index={index} total={total} />
      <div className="now-reading">
        {isPlaying ? (
          <>
            <span>Now reading</span>
            <span className="sound-bars is-playing" aria-hidden="true">
              <i /><i /><i /><i />
            </span>
          </>
        ) : <span>Paused</span>}
      </div>
      <div className="transport-cluster" role="group" aria-label="Reading controls">
        <button className="control-button" type="button" onClick={actions.previousSection}>
          <ControlIcon type="previousSection" /> <span>Previous section</span>
        </button>
        <button className="control-button" type="button" onClick={actions.previous}>
          <ControlIcon type="previous" /> <span>Previous sentence</span>
        </button>
        <button className="control-button play-button" type="button" onClick={actions.toggle}>
          <ControlIcon type={isPlaying ? "pause" : "play"} /> <span>{isPlaying ? "Pause" : "Play"}</span>
        </button>
        <button className="control-button" type="button" onClick={actions.next}>
          <ControlIcon type="next" /> <span>Next sentence</span>
        </button>
        <button className="control-button" type="button" onClick={actions.nextSection}>
          <ControlIcon type="nextSection" /> <span>Next section</span>
        </button>
      </div>
      <div className="speed-controls" role="group" aria-label="Speech speed">
        <button className="btn-ghost" type="button" onClick={actions.slower}>
          Slower
        </button>
        <strong>{speed}x</strong>
        <button className="btn-ghost" type="button" onClick={actions.faster}>
          Faster
        </button>
      </div>
      <p className="position-text">Position: {total ? index + 1 : 0} of {total}</p>
      <details className="more-controls">
        <summary>More controls</summary>
        <div role="group" aria-label="More reading controls">
          <button className="btn-ghost" type="button" onClick={actions.repeat}>
            Repeat
          </button>
          <button className="btn-ghost" type="button" onClick={actions.goToStart}>
            Start
          </button>
          <button className="btn-ghost" type="button" onClick={actions.goToEnd}>
            End
          </button>
        </div>
        <p>Voice commands can hear your speech through your browser&apos;s speech service.</p>
        <Link className="link" to="/help">See all keyboard shortcuts</Link>
      </details>
    </div>
  );
}

export default ReaderControls;
