import { m } from "framer-motion";
import { formatExpiry } from "../../utils/expiry";
import { useMotionPreference } from "../ui/MotionProvider";

function ReaderTitleBar({ document, progress, isPlaying }) {
  const shouldAnimate = !useMotionPreference() && !isPlaying;
  const count = document.file_type === "pptx"
    ? `${document.page_count || document.sections.length} slides`
    : `${document.page_count || document.sections.length} pages`;

  return (
    <m.header
      className="reader-title-bar"
      initial={shouldAnimate ? { opacity: 0 } : false}
      animate={{ opacity: 1 }}
      transition={{ duration: shouldAnimate ? 0.25 : 0 }}
    >
      <div>
        <p className="eyebrow">Reader / In focus</p>
        <h1>{document.title}</h1>
      </div>
      <div className="reader-title-meta">
        <span className="tag">{document.file_type}</span>
        <span>{count}</span>
        <span>
          {document.expires_at
            ? formatExpiry(document.expires_at)
            : "Sample, not stored on the server"}
        </span>
      </div>
      <div className="reading-progress" aria-hidden="true">
        <span style={{ width: `${progress}%` }} />
      </div>
      <span className="live-region">Reading progress: {progress}%</span>
    </m.header>
  );
}

export default ReaderTitleBar;
