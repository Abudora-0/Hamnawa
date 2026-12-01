export const motionDurations = {
  fast: 0.15,
  normal: 0.25,
  slow: 0.5,
};

export const fadeUp = {
  hidden: { opacity: 0, y: 16 },
  visible: {
    opacity: 1,
    y: 0,
    transition: { duration: motionDurations.normal, ease: "easeOut" },
  },
};

export const staggerContainer = {
  hidden: {},
  visible: {
    transition: { staggerChildren: 0.08 },
  },
};

export const tapSpring = {
  type: "spring",
  stiffness: 400,
  damping: 24,
};
