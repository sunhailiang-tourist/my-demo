import { useEffect, useState } from 'react';
import { motion, AnimatePresence } from 'motion/react';

type SplashScreenProps = {
  onComplete: () => void;
};

export function SplashScreen({ onComplete }: SplashScreenProps) {
  const [isAnimatingOut, setIsAnimatingOut] = useState(false);

  useEffect(() => {
    // Start animation out after 2.5 seconds
    const timer = setTimeout(() => {
      setIsAnimatingOut(true);
      // Wait for exit animation to finish before calling onComplete
      setTimeout(onComplete, 800);
    }, 2500);

    return () => clearTimeout(timer);
  }, [onComplete]);

  return (
    <AnimatePresence>
      {!isAnimatingOut && (
        <motion.div
          initial={{ opacity: 1 }}
          exit={{ opacity: 0, scale: 1.05, filter: "blur(10px)" }}
          transition={{ duration: 0.8, ease: "easeInOut" }}
          className="fixed inset-0 z-50 flex flex-col items-center justify-center bg-[#11131a] overflow-hidden"
        >
          {/* Background radial glow */}
          <div className="absolute inset-0 bg-[radial-gradient(ellipse_at_center,_var(--tw-gradient-stops))] from-[#00d4aa]/10 via-[#11131a]/80 to-[#0b0c10] pointer-events-none" />

          <div className="relative flex flex-col items-center">
            {/* Tech Logo / Spinner */}
            <motion.div
              initial={{ scale: 0.8, opacity: 0 }}
              animate={{ scale: 1, opacity: 1 }}
              transition={{ duration: 1, ease: "easeOut" }}
              className="relative w-32 h-32 mb-8 flex items-center justify-center"
            >
              {/* Outer Ring */}
              <motion.svg
                viewBox="0 0 100 100"
                className="absolute inset-0 w-full h-full text-[#3c4150]"
                animate={{ rotate: 360 }}
                transition={{ duration: 8, repeat: Infinity, ease: "linear" }}
              >
                <circle
                  cx="50"
                  cy="50"
                  r="48"
                  fill="none"
                  stroke="currentColor"
                  strokeWidth="1"
                  strokeDasharray="4 8"
                />
              </motion.svg>

              {/* Inner Glowing Ring */}
              <motion.svg
                viewBox="0 0 100 100"
                className="absolute inset-0 w-full h-full text-[#00d4aa]"
                animate={{ rotate: -360 }}
                transition={{ duration: 4, repeat: Infinity, ease: "linear" }}
              >
                <circle
                  cx="50"
                  cy="50"
                  r="40"
                  fill="none"
                  stroke="currentColor"
                  strokeWidth="2"
                  strokeDasharray="60 120"
                  strokeLinecap="round"
                  style={{ filter: 'drop-shadow(0 0 8px rgba(0, 212, 170, 0.6))' }}
                />
              </motion.svg>

              {/* Center Dot */}
              <motion.div
                animate={{ scale: [1, 1.2, 1], opacity: [0.5, 1, 0.5] }}
                transition={{ duration: 2, repeat: Infinity, ease: "easeInOut" }}
                className="w-4 h-4 rounded-full bg-[#00d4aa] shadow-[0_0_15px_rgba(0,212,170,0.8)]"
              />
            </motion.div>

            {/* App Name */}
            <div className="overflow-hidden">
              <motion.h1
                initial={{ y: 40, opacity: 0 }}
                animate={{ y: 0, opacity: 1 }}
                transition={{ duration: 0.8, delay: 0.3, ease: "easeOut" }}
                className="text-[#e2e4e9] text-3xl font-medium tracking-[0.2em] relative"
              >
                JDO BYOD 应用
                {/* Sweeping Light Effect on Text */}
                <motion.div
                  initial={{ x: "-100%" }}
                  animate={{ x: "200%" }}
                  transition={{ duration: 2, repeat: Infinity, ease: "easeInOut", delay: 1 }}
                  className="absolute inset-0 bg-gradient-to-r from-transparent via-white/20 to-transparent -skew-x-12"
                  style={{ mixBlendMode: 'overlay' }}
                />
              </motion.h1>
            </div>

            {/* Subtitle / Loading Status */}
            <motion.div
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              transition={{ duration: 0.8, delay: 0.8 }}
              className="mt-6 flex items-center gap-3 text-[#00d4aa]/70 text-sm tracking-widest font-mono"
            >
              <span>SYSTEM INITIALIZING</span>
              <motion.span
                animate={{ opacity: [0, 1, 0] }}
                transition={{ duration: 1.5, repeat: Infinity, ease: "linear" }}
              >
                ...
              </motion.span>
            </motion.div>

            {/* Bottom Progress Bar */}
            <motion.div
              initial={{ width: 0, opacity: 0 }}
              animate={{ width: 240, opacity: 1 }}
              transition={{ duration: 2, delay: 0.5, ease: "easeInOut" }}
              className="mt-8 h-[2px] bg-[#3c4150] relative overflow-hidden rounded-full"
            >
              <motion.div
                initial={{ x: "-100%" }}
                animate={{ x: "100%" }}
                transition={{ duration: 1.5, repeat: Infinity, ease: "linear" }}
                className="absolute inset-0 w-1/2 bg-gradient-to-r from-transparent via-[#00d4aa] to-transparent"
              />
            </motion.div>
          </div>
        </motion.div>
      )}
    </AnimatePresence>
  );
}
