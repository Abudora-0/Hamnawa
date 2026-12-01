import { useEffect, useRef, useState } from "react";
import { useLocation, useNavigate } from "react-router-dom";
import Navbar from "./Navbar";
import SkipLink from "./SkipLink";
import Logo from "./Logo";
import Footer from "./Footer";
import TopProgress from "./TopProgress";
import { useAnnouncer } from "../../context/AnnouncementContext";
import { useSettings } from "../../context/SettingsContext";
import { InfoIcon } from "../ui/icons";
import { AnimatePresence, m } from "framer-motion";
import { useMotionPreference } from "../ui/MotionProvider";

const pageNames = {
  "/": "Home",
  "/upload": "Upload",
  "/reader": "Reader",
  "/speak": "Speak Aloud",
  "/settings": "Settings",
  "/help": "Help",
};

function Layout({ children }) {
  const location = useLocation();
  const navigate = useNavigate();
  const mainRef = useRef(null);
  const headerSentinelRef = useRef(null);
  const hasRenderedRef = useRef(false);
  const { announcement } = useAnnouncer();
  const { screenReaderMode } = useSettings();
  const shouldReduceMotion = useMotionPreference();
  const shouldAnimateToast =
    !shouldReduceMotion && !location.pathname.startsWith("/reader");
  const [toastAnnouncement, setToastAnnouncement] = useState("");
  const [isHeaderCompact, setIsHeaderCompact] = useState(false);

  useEffect(() => {
    if (!headerSentinelRef.current || !("IntersectionObserver" in window)) {
      return undefined;
    }

    const observer = new IntersectionObserver(
      ([entry]) => setIsHeaderCompact(!entry.isIntersecting),
      { threshold: 0 },
    );
    observer.observe(headerSentinelRef.current);
    return () => observer.disconnect();
  }, []);

  useEffect(() => {
    function handleHelpShortcut(event) {
      const isFormField = ["INPUT", "SELECT", "TEXTAREA"].includes(
        event.target.tagName,
      );
      const isHelpShortcut = screenReaderMode
        ? event.code === "KeyQ" &&
          event.altKey &&
          event.shiftKey &&
          !event.ctrlKey &&
          !event.metaKey
        : event.key === "?" &&
          !event.altKey &&
          !event.ctrlKey &&
          !event.metaKey;
      if (!isHelpShortcut || isFormField) {
        return;
      }
      event.preventDefault();
      navigate("/help");
    }

    window.addEventListener("keydown", handleHelpShortcut);
    return () => window.removeEventListener("keydown", handleHelpShortcut);
  }, [navigate, screenReaderMode]);

  useEffect(() => {
    const firstPath = `/${location.pathname.split("/")[1]}`;
    const pageName = pageNames[firstPath] || "This page is not here";
    const usesPageTitleHook =
      location.pathname === "/upload" ||
      location.pathname.startsWith("/reader") ||
      !pageNames[firstPath];
    if (!usesPageTitleHook) {
      document.title = `${pageName} | Hamnawa`;
    }

    if (!hasRenderedRef.current) {
      hasRenderedRef.current = true;
      return;
    }
    if (location.hash) {
      return;
    }
    window.scrollTo({ top: 0, behavior: "auto" });
    mainRef.current?.focus();
  }, [location.pathname, location.hash]);

  useEffect(() => {
    if (typeof announcement !== "string" || !announcement) {
      return undefined;
    }
    setToastAnnouncement(announcement);
    const timeout = window.setTimeout(() => setToastAnnouncement(""), 4000);
    return () => window.clearTimeout(timeout);
  }, [announcement]);

  return (
    <>
      <SkipLink />
      <TopProgress />
      <span className="header-sentinel" ref={headerSentinelRef} aria-hidden="true" />
      <header className={`site-header${isHeaderCompact ? " is-compact" : ""}`}>
        <Logo />
        <Navbar />
      </header>
      <main id="main" ref={mainRef} tabIndex={-1}>
        <m.div
          key={location.pathname}
          initial={shouldReduceMotion ? false : { opacity: 0, y: 8 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: shouldReduceMotion ? 0 : 0.25 }}
        >
          {children}
        </m.div>
      </main>
      <div className="live-region" aria-live="polite" aria-atomic="true">
        {announcement}
      </div>
      <AnimatePresence>
        {toastAnnouncement ? (
          <m.div
            className="toast panel"
            aria-hidden="true"
            initial={shouldAnimateToast ? { opacity: 0, y: 8 } : false}
            animate={{ opacity: 1, y: 0 }}
            exit={shouldAnimateToast ? { opacity: 0, y: 8 } : undefined}
            transition={{ duration: shouldAnimateToast ? 0.2 : 0 }}
          >
            <span className="toast-icon"><InfoIcon /></span>
            <span>{toastAnnouncement}</span>
            <span className="toast-timer" />
          </m.div>
        ) : null}
      </AnimatePresence>
      <Footer />
    </>
  );
}

export default Layout;
