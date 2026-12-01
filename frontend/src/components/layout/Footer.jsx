import { Link, useLocation } from "react-router-dom";
import { m } from "framer-motion";
import Logo from "./Logo";
import { BackToTopIcon } from "../ui/icons";
import { useMotionPreference } from "../ui/MotionProvider";
import { fadeUp } from "../../utils/motion";

function Footer() {
  const location = useLocation();
  const shouldAnimate =
    !useMotionPreference() && !location.pathname.startsWith("/reader");

  function handleBackToTop() {
    window.scrollTo({ top: 0, behavior: "smooth" });
    document.getElementById("main")?.focus();
  }

  return (
    <m.footer
      className="site-footer"
      variants={fadeUp}
      initial={shouldAnimate ? "hidden" : false}
      whileInView={shouldAnimate ? "visible" : undefined}
      viewport={{ once: true, margin: "-80px" }}
    >
      <span className="thread thread-divider" aria-hidden="true" />
      <div className="footer-grid">
        <section className="footer-brand">
          <Logo />
          <p>Study material that speaks your way.</p>
          <p lang="ur">اپنے انداز میں پڑھیں اور سنیں</p>
        </section>
        <nav aria-label="Explore">
          <h2>Explore</h2>
          <Link to="/">Home</Link>
          <Link to="/upload">Upload</Link>
          <Link to="/reader">Reader</Link>
          <Link to="/speak">Speak Aloud</Link>
        </nav>
        <nav aria-label="Support">
          <h2>Support</h2>
          <Link to="/help">Help</Link>
          <Link to="/help#keyboard-shortcuts">Keyboard shortcuts</Link>
          <Link to="/settings">Settings</Link>
        </nav>
        <div className="privacy-card panel">
          <h2>Private by default</h2>
          <p>No accounts. Documents are deleted after 24 hours.</p>
          <Link className="link" to="/settings">Erase saved data in Settings</Link>
        </div>
      </div>
      <div className="footer-bottom">
        <p>Hamnawa, a university software engineering project</p>
        <button className="btn-ghost" type="button" onClick={handleBackToTop}>
          <BackToTopIcon />
          Back to top
        </button>
      </div>
    </m.footer>
  );
}

export default Footer;
