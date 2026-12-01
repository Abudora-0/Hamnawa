import { createContext, useContext } from "react";
import {
  LazyMotion,
  MotionConfig,
  domAnimation,
  useReducedMotion,
} from "framer-motion";
import { useSettings } from "../../context/SettingsContext";

const MotionPreferenceContext = createContext(false);

function MotionProvider({ children }) {
  const { reduceMotion } = useSettings();
  const systemReducedMotion = useReducedMotion();
  const shouldReduceMotion = reduceMotion || Boolean(systemReducedMotion);

  return (
    <MotionPreferenceContext.Provider value={shouldReduceMotion}>
      <LazyMotion features={domAnimation}>
        <MotionConfig reducedMotion={reduceMotion ? "always" : "user"}>
          {children}
        </MotionConfig>
      </LazyMotion>
    </MotionPreferenceContext.Provider>
  );
}

export function useMotionPreference() {
  return useContext(MotionPreferenceContext);
}

export default MotionProvider;
