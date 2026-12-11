"use client";

import { useEffect, useState } from "react";
import type { CSSProperties } from "react";
import { motion, useReducedMotion } from "framer-motion";
import { Sparkles } from "lucide-react";
import { UploadZone } from "@/components/UploadZone";
import { getStats, loadSamplePortraits } from "@/lib/api";
import type { StatsInfo } from "@/types";

interface HeroProps {
  file: File | null;
  previewUrl: string | null;
  onSelect: (file: File) => void;
  onRemove: () => void;
  onAnalyze: (file: File) => void;
}

const categoryChips = [
  "🎬 Movie",
  "🌸 Anime",
  "🎮 Games",
  "📚 Books",
  "🧸 Cartoons",
  "🐉 Mythology",
  "💜 Webtoons",
  "🦸 Comics",
  "📺 TV",
];

const stickers = [
  { emoji: "👀", className: "left-[4%] top-[16%] text-3xl sm:text-4xl", delay: 0.2, tilt: -12 },
  { emoji: "✨", className: "right-[6%] top-[12%] text-3xl sm:text-5xl", delay: 0.8, tilt: 10 },
  { emoji: "🎭", className: "right-[3%] top-[48%] text-3xl sm:text-4xl", delay: 1.4, tilt: -8 },
  { emoji: "💫", className: "left-[2%] top-[62%] text-2xl sm:text-4xl", delay: 1.1, tilt: 14 },
  { emoji: "🪄", className: "right-[12%] bottom-[10%] text-2xl sm:text-3xl", delay: 0.5, tilt: -6 },
];

function Marquee() {
  return (
    <div className="ft-marquee-paused relative mx-[-1rem] overflow-hidden py-2 sm:mx-0" aria-label="Character categories">
      <div className="ft-marquee flex w-max gap-3">
        {[0, 1].map((copy) => (
          <div key={copy} className="flex shrink-0 gap-3" aria-hidden={copy === 1 ? true : undefined}>
            {categoryChips.map((chip) => (
              <span
                key={`${copy}-${chip}`}
                className="whitespace-nowrap rounded-full border border-white/10 bg-white/[0.06] px-4 py-2 text-xs font-bold text-white/80 sm:text-sm"
              >
                {chip}
              </span>
            ))}
          </div>
        ))}
      </div>
      <div className="pointer-events-none absolute inset-y-0 left-0 w-12 bg-gradient-to-r from-[#0a0a1f] to-transparent" />
      <div className="pointer-events-none absolute inset-y-0 right-0 w-12 bg-gradient-to-l from-[#0a0a1f] to-transparent" />
    </div>
  );
}

function SampleStrip() {
  const [stats, setStats] = useState<StatsInfo | null>(null);
  const [portraits, setPortraits] = useState<string[]>([]);

  useEffect(() => {
    let active = true;
    const controller = new AbortController();

    getStats(controller.signal)
      .then((data) => {
        if (active) setStats(data);
      })
      .catch(() => {
        /* Backend optional — fall back to decorative preview. */
      });

    loadSamplePortraits(4, controller.signal)
      .then((urls) => {
        if (active) setPortraits(urls);
      })
      .catch(() => {
        /* Keep the emoji fallback. */
      });

    return () => {
      active = false;
      controller.abort();
    };
  }, []);

  const avatars = portraits.length > 0 ? portraits : ["🦸", "🧙", "🐉", "🌸"];

  return (
    <div className="ft-glass mx-auto flex w-full max-w-2xl flex-col items-center gap-3 rounded-3xl px-4 py-3 sm:flex-row sm:justify-between">
      <div className="flex items-center gap-3">
        <div className="flex -space-x-3">
          {avatars.map((avatar, index) =>
            avatar.startsWith("http") ? (
              // eslint-disable-next-line @next/next/no-img-element
              <img
                key={avatar}
                src={avatar}
                alt="Sample generated fictional character portrait"
                className="h-9 w-9 rounded-full border-2 border-[#15103a] object-cover"
              />
            ) : (
              <span
                key={avatar}
                className="flex h-9 w-9 items-center justify-center rounded-full border-2 border-[#15103a] bg-[#241452] text-base"
                aria-hidden="true"
              >
                {avatar}
              </span>
            ),
          )}
        </div>
        <span className="text-xs font-semibold text-white/70 sm:text-sm">
          {stats ? `${stats.characters.toLocaleString()} characters · ${stats.universes} universes` : "A multiverse full of suspects"}
        </span>
      </div>
      <span className="text-[11px] font-bold uppercase tracking-widest text-lime-pop/80">
        {stats?.index_ready ? "Database online" : "Scanning the archives"}
      </span>
    </div>
  );
}

export function Hero({ file, previewUrl, onSelect, onRemove, onAnalyze }: HeroProps) {
  const reduceMotion = useReducedMotion();
  const rise = (delay: number) =>
    reduceMotion
      ? {}
      : {
          initial: { opacity: 0, y: 28 },
          animate: { opacity: 1, y: 0 },
          transition: { duration: 0.55, delay, ease: "easeOut" as const },
        };

  return (
    <main className="relative mx-auto flex min-h-screen w-full max-w-5xl flex-col px-4 pb-8 pt-10 sm:px-6 sm:pt-14">
      {!reduceMotion &&
        stickers.map((sticker, index) => (
          <motion.span
            key={sticker.emoji}
            aria-hidden="true"
            className={`ft-float pointer-events-none absolute hidden select-none opacity-80 sm:block ${sticker.className}`}
            style={{ animationDelay: `${sticker.delay}s`, "--tilt": `${sticker.tilt}deg` } as CSSProperties}
            animate={{ y: [0, -16, 0], rotate: [0, sticker.tilt / 2, 0] }}
            transition={{ duration: 5 + index * 0.6, repeat: Infinity, ease: "easeInOut", delay: sticker.delay }}
          >
            {sticker.emoji}
          </motion.span>
        ))}

      <motion.header {...rise(0)} className="flex flex-col items-center text-center">
        <span className="mb-5 inline-flex items-center gap-2 rounded-full border border-lime-pop/30 bg-lime-pop/10 px-4 py-1.5 text-[10px] font-extrabold uppercase tracking-[0.2em] text-lime-pop sm:text-xs">
          <Sparkles className="h-3.5 w-3.5" aria-hidden="true" />
          The internet&apos;s least scientific personality test
        </span>

        <h1 className="font-display text-[clamp(2.1rem,8vw,5.5rem)] leading-[0.98] tracking-[-0.045em] text-white">
          WHICH FICTIONAL CHARACTER{" "}
          <span className="ft-gradient-text">STOLE YOUR FACE?</span>
        </h1>

        <p className="mt-4 text-sm font-semibold text-bubble sm:text-base">
          Your face. Their character. One questionable destiny.
        </p>
        <p className="mt-2 max-w-lg text-base text-white/70 sm:text-lg">
          Upload your selfie. Let AI expose your fictional identity.
        </p>
      </motion.header>

      <motion.div {...rise(0.15)} className="mt-8 w-full max-w-xl self-center">
        <UploadZone file={file} previewUrl={previewUrl} onSelect={onSelect} onRemove={onRemove} />
      </motion.div>

      <motion.div {...rise(0.25)} className="mt-5 flex w-full max-w-xl flex-col items-center self-center">
        <button
          type="button"
          disabled={!file}
          onClick={() => file && onAnalyze(file)}
          className={`ft-focus ft-press w-full rounded-2xl px-6 py-4 font-display text-base tracking-tight sm:text-lg ${
            file
              ? "bg-lime-pop text-ink shadow-[0_0_45px_-8px_rgba(198,255,61,0.75)] hover:shadow-[0_0_60px_-4px_rgba(198,255,61,0.9)]"
              : "cursor-not-allowed bg-white/10 text-white/40"
          }`}
          aria-describedby="cta-hint"
        >
          ANALYZE MY FACE ✨
        </button>
        <p id="cta-hint" className="mt-2 text-center text-xs text-white/50" aria-live="polite">
          {file ? "Destiny is one tap away." : "Pick a selfie above to unlock this button."}
        </p>
      </motion.div>

      <motion.div {...rise(0.35)} className="mt-8 w-full">
        <Marquee />
        <p className="mt-1 text-center text-xs text-white/55">
          Movies. Anime. Games. Books. Cartoons. Absolutely everyone.
        </p>
      </motion.div>

      <motion.div {...rise(0.45)} className="mt-5 w-full">
        <SampleStrip />
      </motion.div>

      <motion.footer {...rise(0.55)} className="mt-auto pt-10 text-center">
        <p className="mx-auto max-w-xl text-xs leading-relaxed text-white/45">
          No sign-up. Selfies are processed in memory and deleted immediately. Not stored, never used for training.
        </p>
        <details className="mx-auto mt-3 max-w-lg text-left">
          <summary className="ft-focus w-fit cursor-pointer list-none rounded-full border border-white/15 px-3 py-1 text-[11px] font-bold text-white/60 hover:text-white [&::marker]:hidden">
            🔒 Privacy details
          </summary>
          <p className="mt-2 rounded-2xl bg-white/[0.04] p-4 text-xs leading-relaxed text-white/55">
            Uploaded bytes live in memory only while your scan runs. Nothing is written to a public path, nothing is
            persisted, and jobs are discarded after ten minutes. No accounts, no training on your uploads, no
            sensitive-attribute inference.
          </p>
        </details>
        <p className="mt-6 text-[11px] font-bold uppercase tracking-[0.18em] text-bubble/70">
          Warning: Results may cause an identity crisis.
        </p>
      </motion.footer>
    </main>
  );
}
