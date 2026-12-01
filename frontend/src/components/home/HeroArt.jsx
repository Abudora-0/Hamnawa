import { PlayIcon } from "../ui/icons";
import { m } from "framer-motion";
import { useMotionPreference } from "../ui/MotionProvider";

function HeroArt() {
  const shouldReduceMotion = useMotionPreference();
  return (
    <div className="hero-art" aria-hidden="true">
      <div className="hero-shape hero-shape-circle" />
      <div className="hero-shape hero-shape-petal" />
      <m.div
        className="document-sheet"
        initial={shouldReduceMotion ? false : { opacity: 0, y: -16, rotate: -3 }}
        animate={{ opacity: 1, y: 0, rotate: -5 }}
        transition={{ duration: shouldReduceMotion ? 0 : 0.5, type: "spring", stiffness: 180, damping: 20 }}
      >
        <span className="sheet-kicker">HAMNAWA / NOTES</span>
        <strong>Listening makes ideas stick</strong>
        <span className="sheet-line sheet-line-short" />
        <span className="sheet-line" />
        <span className="sheet-line sheet-line-highlight" />
        <span className="sheet-line sheet-line-short" />
        <span className="sheet-line" />
        <span className="sheet-line sheet-line-highlight" />
        <span className="sheet-line sheet-line-short" />
      </m.div>
      <m.div
        className="player-pill"
        initial={shouldReduceMotion ? false : { opacity: 0, y: 12, scale: 0.92 }}
        animate={shouldReduceMotion
          ? { opacity: 1, y: 0, scale: 1 }
          : { opacity: 1, y: [0, -6, 0], scale: 1 }}
        transition={shouldReduceMotion
          ? { duration: 0 }
          : {
              opacity: { duration: 0.25, delay: 0.15 },
              scale: { type: "spring", stiffness: 220, damping: 16, delay: 0.15 },
              y: { duration: 4, ease: "easeInOut", repeat: Infinity, delay: 0.45 },
            }}
      >
        <span className="hero-play"><PlayIcon /></span>
        <span className="hero-waveform">
          <i /><i /><i /><i /><i /><i /><i />
        </span>
        <span className="hero-progress" />
      </m.div>
      <m.div
        className="hero-urdu-card"
        lang="ur"
        initial={shouldReduceMotion ? false : { opacity: 0, y: 10, rotate: 2 }}
        animate={shouldReduceMotion
          ? { opacity: 1, y: 0, rotate: 4 }
          : { opacity: 1, y: [0, -5, 0], rotate: 4 }}
        transition={shouldReduceMotion
          ? { duration: 0 }
          : {
              opacity: { duration: 0.25, delay: 0.3 },
              rotate: { type: "spring", stiffness: 200, damping: 16, delay: 0.3 },
              y: { duration: 5, ease: "easeInOut", repeat: Infinity, delay: 0.6 },
            }}
      >
        علم سن کر یاد رہتا ہے
      </m.div>
    </div>
  );
}

export default HeroArt;
