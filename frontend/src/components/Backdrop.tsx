"use client";

import { motion, useReducedMotion } from "framer-motion";

const blobs = [
  {
    color: "rgba(139, 92, 246, 0.62)",
    position: "-left-32 -top-40 h-[32rem] w-[32rem]",
    x: [0, 90, -30, 0],
    y: [0, 60, 120, 0],
    duration: 22,
  },
  {
    color: "rgba(255, 107, 203, 0.42)",
    position: "-right-40 top-1/4 h-[30rem] w-[30rem]",
    x: [0, -80, 30, 0],
    y: [0, 90, -40, 0],
    duration: 26,
  },
  {
    color: "rgba(198, 255, 61, 0.26)",
    position: "-bottom-52 left-1/4 h-[34rem] w-[34rem]",
    x: [0, 60, -70, 0],
    y: [0, -60, 30, 0],
    duration: 30,
  },
];

const grain =
  "url(\"data:image/svg+xml,%3Csvg viewBox='0 0 200 200' xmlns='http://www.w3.org/2000/svg'%3E%3Cfilter id='n'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='0.85' numOctaves='3' stitchTiles='stitch'/%3E%3C/filter%3E%3Crect width='100%25' height='100%25' filter='url(%23n)' opacity='0.4'/%3E%3C/svg%3E\")";

export function Backdrop() {
  const reduceMotion = useReducedMotion();

  return (
    <div aria-hidden="true" className="pointer-events-none fixed inset-0 -z-10 overflow-hidden bg-[#0a0a1f]">
      <div className="absolute inset-0 bg-[radial-gradient(circle_at_50%_0%,#1b1145_0%,#0d0b2e_45%,#0a0a1f_100%)]" />
      {blobs.map((blob, index) => (
        <motion.div
          key={index}
          className={`absolute rounded-full blur-[100px] ${blob.position}`}
          style={{ backgroundColor: blob.color }}
          animate={reduceMotion ? undefined : { x: blob.x, y: blob.y, scale: [1, 1.12, 0.95, 1] }}
          transition={{ duration: blob.duration, repeat: Infinity, ease: "easeInOut" }}
        />
      ))}
      <div className="ft-dots absolute inset-0 opacity-40" />
      <div className="absolute inset-0 opacity-[0.09] mix-blend-overlay" style={{ backgroundImage: grain }} />
    </div>
  );
}
