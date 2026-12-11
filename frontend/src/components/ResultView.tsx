"use client";

import { useEffect, useState } from "react";
import { motion, useReducedMotion } from "framer-motion";
import {
  ArrowLeft,
  Award,
  Download,
  Info,
  Quote,
  Share2,
  Sparkles,
  WandSparkles,
} from "lucide-react";
import { CharacterPortrait } from "@/components/CharacterPortrait";
import { CharacterCard } from "@/components/CharacterCard";
import {
  downloadBlob,
  generateResultCard,
  shareResult,
} from "@/lib/resultCardCanvas";
import type { AnalysisResult } from "@/types";

interface ResultViewProps {
  result: AnalysisResult;
  selfiePreviewUrl: string | null;
  onReset: () => void;
  onToast: (message: string) => void;
}

function AnimatedNumber({ value }: { value: number }) {
  const reduceMotion = useReducedMotion();
  const [display, setDisplay] = useState(reduceMotion ? value : 0);

  useEffect(() => {
    if (reduceMotion) {
      setDisplay(value);
      return;
    }
    let frame = 0;
    const started = performance.now();
    const duration = 1200;
    const tick = (now: number) => {
      const progress = Math.min(1, (now - started) / duration);
      const eased = 1 - Math.pow(1 - progress, 3);
      setDisplay(Math.round(value * eased));
      if (progress < 1) frame = window.requestAnimationFrame(tick);
    };
    frame = window.requestAnimationFrame(tick);
    return () => window.cancelAnimationFrame(frame);
  }, [value, reduceMotion]);

  return <>{display}</>;
}

const confetti = Array.from({ length: 20 }, (_, index) => ({
  left: `${(index * 47) % 100}%`,
  delay: (index % 7) * 0.22,
  duration: 3.6 + (index % 5) * 0.5,
  color: ["#c6ff3d", "#ff6bcb", "#8b5cf6"][index % 3],
  size: 6 + (index % 4) * 3,
  spin: (index % 2 === 0 ? 1 : -1) * (180 + index * 24),
}));

export function ResultView({ result, selfiePreviewUrl, onReset, onToast }: ResultViewProps) {
  const [busy, setBusy] = useState<"share" | "download" | null>(null);
  const reduceMotion = useReducedMotion();
  const { match, alternatives, observed_traits: traits, disclaimer } = result;

  const handleDownload = async () => {
    setBusy("download");
    try {
      const blob = await generateResultCard(result);
      downloadBlob(blob);
      onToast("Result card downloaded! 📸");
    } catch {
      onToast("Couldn't create your card. Please try again.");
    } finally {
      setBusy(null);
    }
  };

  const handleShare = async () => {
    setBusy("share");
    try {
      const blob = await generateResultCard(result);
      await shareResult(result, blob, onToast);
    } catch {
      onToast("Sharing failed — try downloading the card instead.");
    } finally {
      setBusy(null);
    }
  };

  return (
    <main className="relative mx-auto w-full max-w-5xl px-4 pb-16 pt-10 sm:px-6">
      {!reduceMotion &&
        confetti.map((piece, index) => (
          <motion.span
            key={index}
            aria-hidden="true"
            className="pointer-events-none absolute top-0 rounded-sm opacity-0"
            style={{ left: piece.left, width: piece.size, height: piece.size * 1.6, backgroundColor: piece.color }}
            animate={{ y: [-30, 620], rotate: piece.spin, opacity: [0, 0.9, 0] }}
            transition={{ duration: piece.duration, repeat: Infinity, delay: piece.delay, ease: "linear" }}
          />
        ))}

      <motion.header
        initial={reduceMotion ? undefined : { opacity: 0, y: -20 }}
        animate={reduceMotion ? undefined : { opacity: 1, y: 0 }}
        className="text-center"
      >
        <p className="text-[11px] font-extrabold uppercase tracking-[0.25em] text-lime-pop">
          ✦ Your fictional twin is ✦
        </p>
        <h1 className="mt-3 font-display text-[clamp(1.9rem,7vw,4.5rem)] leading-none tracking-[-0.04em] text-white">
          THE MULTIVERSE <span className="ft-gradient-text">HAS SPOKEN.</span>
        </h1>
      </motion.header>

      <div className="mt-9 grid items-start gap-8 lg:grid-cols-[minmax(0,0.9fr)_minmax(0,1.1fr)] lg:gap-12">
        <motion.div
          initial={reduceMotion ? undefined : { opacity: 0, scale: 0.88, rotate: -4 }}
          animate={reduceMotion ? undefined : { opacity: 1, scale: 1, rotate: 0 }}
          transition={{ type: "spring", stiffness: 120, damping: 14 }}
          className="mx-auto w-full max-w-sm lg:sticky lg:top-6"
        >
          <div className="rounded-[2.2rem] bg-gradient-to-br from-lime-pop via-grape to-bubble p-[3px] shadow-[0_0_70px_-15px_rgba(139,92,246,0.9)]">
            <div className="relative overflow-hidden rounded-[2.05rem] bg-[#120d33] p-3">
              <div className="aspect-[4/5] overflow-hidden rounded-[1.6rem] bg-[#1c1245]">
                <CharacterPortrait
                  path={match.image_url}
                  alt={`Stylized portrait of your fictional twin, ${match.name}`}
                  className="h-full w-full"
                />
              </div>
              <span className="absolute left-6 top-6 rounded-full bg-ink/80 px-3 py-1 text-[10px] font-extrabold uppercase tracking-widest text-lime-pop backdrop-blur">
                #{1} match
              </span>
              <span
                className={`absolute bottom-6 left-6 rounded-full px-3 py-1 text-[10px] font-extrabold uppercase tracking-widest backdrop-blur ${
                  match.image_kind === "photo" ? "bg-bubble/85 text-ink" : "bg-white/15 text-white/80"
                }`}
              >
                {match.image_kind === "photo" ? "Real character photo" : "Stylized portrait"}
              </span>
              <span className="absolute bottom-6 right-6 text-2xl" aria-hidden="true">
                ✨
              </span>
            </div>
          </div>

          <div className="mt-5 text-center">
            <p className="text-xs font-extrabold uppercase tracking-[0.2em] text-bubble">{match.category_label}</p>
            <h2 className="mt-2 font-display text-3xl leading-tight text-white sm:text-4xl">{match.name}</h2>
            <p className="mt-1 text-sm text-white/60">
              from <span className="font-bold text-white/85">{match.universe}</span>
            </p>
            {match.franchise && <p className="mt-1 text-xs text-white/40">{match.franchise}</p>}
          </div>
        </motion.div>

        <div className="flex flex-col gap-5">
          <motion.section
            initial={reduceMotion ? undefined : { opacity: 0, x: 24 }}
            animate={reduceMotion ? undefined : { opacity: 1, x: 0 }}
            transition={{ duration: 0.5, delay: 0.15 }}
            className="ft-glass rounded-[2rem] p-6 sm:p-8"
            aria-label="Your entertainment score"
          >
            <div className="flex flex-wrap items-end justify-between gap-4">
              <div>
                <p className="text-[11px] font-extrabold uppercase tracking-[0.2em] text-white/50">
                  Entertainment score
                </p>
                <p className="font-display text-[clamp(4rem,14vw,7rem)] leading-[0.9] tracking-tighter text-lime-pop">
                  <AnimatedNumber value={Math.round(match.similarity)} />
                  <span className="text-[0.55em]">%</span>
                </p>
              </div>
              <div className="rounded-2xl border border-bubble/30 bg-bubble/10 px-4 py-3 text-right">
                <p className="text-[10px] font-extrabold uppercase tracking-widest text-bubble/80">Official title</p>
                <p className="mt-1 max-w-[14rem] text-sm font-bold text-white">{match.label}</p>
              </div>
            </div>
            <div className="mt-5">
              <div className="flex items-center justify-between text-xs font-bold text-white/70">
                <span className="flex items-center gap-2">
                  <Sparkles className="h-4 w-4 text-bubble" aria-hidden="true" />
                  Main Character Energy
                </span>
                <span className="text-bubble">{match.main_character_energy}%</span>
              </div>
              <div className="mt-2 h-2.5 overflow-hidden rounded-full bg-white/10">
                <motion.div
                  initial={reduceMotion ? undefined : { width: 0 }}
                  animate={{ width: `${Math.min(100, Math.max(0, match.main_character_energy))}%` }}
                  transition={{ duration: 1.1, ease: "easeOut" }}
                  className="h-full rounded-full bg-gradient-to-r from-bubble to-grape"
                />
              </div>
            </div>
          </motion.section>

          <motion.section
            initial={reduceMotion ? undefined : { opacity: 0, y: 20 }}
            animate={reduceMotion ? undefined : { opacity: 1, y: 0 }}
            transition={{ duration: 0.5, delay: 0.2 }}
            className="relative rounded-[2rem] border border-lime-pop/25 bg-lime-pop/[0.06] p-6 sm:p-7"
          >
            <Quote className="absolute right-5 top-5 h-8 w-8 text-lime-pop/25" aria-hidden="true" />
            <p className="text-[11px] font-extrabold uppercase tracking-[0.2em] text-lime-pop/80">The verdict</p>
            <blockquote className="mt-3 pr-6 text-base leading-relaxed text-white/90 sm:text-lg">
              “{match.explanation}”
            </blockquote>
          </motion.section>

          {match.comparison.length > 0 && (
            <motion.section
              initial={reduceMotion ? undefined : { opacity: 0, y: 20 }}
              animate={reduceMotion ? undefined : { opacity: 1, y: 0 }}
              transition={{ duration: 0.5, delay: 0.25 }}
              className="ft-glass rounded-[2rem] p-6 sm:p-7"
            >
              <h3 className="flex items-center gap-2 font-display text-lg text-white sm:text-xl">
                <WandSparkles className="h-5 w-5 text-grape" aria-hidden="true" />
                VISIBLE SIMILARITIES
              </h3>
              <div className="mt-5 grid grid-cols-[1fr_auto_1fr] items-end gap-2 sm:gap-4">
                <div className="min-w-0">
                  <div className="aspect-square overflow-hidden rounded-2xl border border-white/15 bg-[#1a1240]">
                    {selfiePreviewUrl && (
                      // eslint-disable-next-line @next/next/no-img-element
                      <img src={selfiePreviewUrl} alt="Your selfie" className="h-full w-full object-cover" />
                    )}
                  </div>
                  <p className="mt-2 text-center text-[10px] font-extrabold uppercase tracking-widest text-white/60">
                    You
                  </p>
                </div>
                <span className="pb-6 text-2xl text-lime-pop sm:text-3xl" aria-hidden="true">
                  ↔
                </span>
                <div className="min-w-0">
                  <div className="aspect-square overflow-hidden rounded-2xl border border-lime-pop/30 bg-[#1a1240]">
                    <CharacterPortrait
                      path={match.image_url}
                      alt={`${match.name} reference image`}
                      className="h-full w-full"
                    />
                  </div>
                  <p className="mt-2 truncate text-center text-[10px] font-extrabold uppercase tracking-widest text-lime-pop/80">
                    {match.name}
                  </p>
                </div>
              </div>
              <div className="mt-4 flex items-center justify-between gap-2">
                <span className="rounded-full bg-white/10 px-3 py-1 text-[10px] font-bold uppercase tracking-widest text-white/60">
                  {match.comparison.length} visible clues
                </span>
                <span className="text-[10px] font-bold uppercase tracking-widest text-bubble/80">
                  {match.image_kind === "photo" ? "Actual character image" : "Generated reference"}
                </span>
              </div>
              <ul className="mt-5 space-y-2.5">
                {match.comparison.map((line, index) => (
                  <li key={index} className="flex items-start gap-3 text-sm leading-relaxed text-white/75">
                    <span className="mt-0.5 text-base text-lime-pop" aria-hidden="true">
                      ✦
                    </span>
                    <span>{line}</span>
                  </li>
                ))}
              </ul>
            </motion.section>
          )}

          <motion.section
            initial={reduceMotion ? undefined : { opacity: 0, y: 20 }}
            animate={reduceMotion ? undefined : { opacity: 1, y: 0 }}
            transition={{ duration: 0.5, delay: 0.3 }}
            className="ft-glass rounded-[2rem] p-6 sm:p-7"
          >
            <h3 className="flex items-center gap-2 font-display text-lg text-white sm:text-xl">
              <Award className="h-5 w-5 text-lime-pop" aria-hidden="true" />
              BADGES UNLOCKED
            </h3>
            <div className="mt-4 flex flex-wrap gap-2">
              {match.badges.map((badge) => (
                <span
                  key={badge}
                  className="rounded-full border border-lime-pop/30 bg-lime-pop/10 px-3 py-1.5 text-xs font-bold text-lime-pop"
                >
                  ✦ {badge}
                </span>
              ))}
            </div>
            {traits.length > 0 && (
              <div className="mt-5 border-t border-white/10 pt-4">
                <p className="text-[10px] font-extrabold uppercase tracking-[0.2em] text-white/45">
                  What we noticed
                </p>
                <div className="mt-2 flex flex-wrap gap-2">
                  {traits.map((trait) => (
                    <span key={trait} className="rounded-full bg-white/10 px-3 py-1 text-xs text-white/70">
                      {trait}
                    </span>
                  ))}
                </div>
              </div>
            )}
          </motion.section>
        </div>
      </div>

      {alternatives.length > 0 && (
        <section className="mt-14">
          <div className="text-center">
            <p className="text-[11px] font-extrabold uppercase tracking-[0.25em] text-bubble">
              The multiverse had backup plans
            </p>
            <h3 className="mt-2 font-display text-2xl text-white sm:text-4xl">YOUR OTHER UNIVERSE IDENTITIES</h3>
          </div>
          <div className="mt-7 grid grid-cols-2 gap-4 sm:grid-cols-3 sm:gap-5">
            {alternatives.slice(0, 3).map((character, index) => (
              <CharacterCard key={`${character.id}-${index}`} character={character} index={index} />
            ))}
          </div>
        </section>
      )}

      <section className="mt-10 flex items-start gap-3 rounded-2xl border border-white/10 bg-white/[0.035] p-4 text-xs leading-relaxed text-white/55">
        <Info className="mt-0.5 h-4 w-4 shrink-0 text-grape" aria-hidden="true" />
        <p>{disclaimer}</p>
      </section>

      <div className="mt-9 flex flex-col justify-center gap-3 sm:flex-row">
        <button
          type="button"
          onClick={onReset}
          className="ft-focus ft-press inline-flex items-center justify-center gap-2 rounded-2xl bg-lime-pop px-6 py-4 font-display text-sm text-ink shadow-[0_0_35px_-10px_rgba(198,255,61,0.8)]"
        >
          <ArrowLeft className="h-4 w-4" aria-hidden="true" />
          TRY ANOTHER SELFIE
        </button>
        <button
          type="button"
          onClick={handleShare}
          disabled={busy !== null}
          className="ft-focus ft-press inline-flex items-center justify-center gap-2 rounded-2xl bg-grape px-6 py-4 font-display text-sm text-white hover:bg-grape/85 disabled:opacity-60"
        >
          <Share2 className="h-4 w-4" aria-hidden="true" />
          {busy === "share" ? "SHARING..." : "SHARE MY RESULT"}
        </button>
        <button
          type="button"
          onClick={handleDownload}
          disabled={busy !== null}
          className="ft-focus ft-press inline-flex items-center justify-center gap-2 rounded-2xl border border-white/20 bg-white/10 px-6 py-4 font-display text-sm text-white hover:bg-white/20 disabled:opacity-60"
        >
          <Download className="h-4 w-4" aria-hidden="true" />
          {busy === "download" ? "CREATING CARD..." : "DOWNLOAD RESULT CARD"}
        </button>
      </div>

      <p className="mt-8 text-center text-[11px] font-bold uppercase tracking-[0.18em] text-bubble/70">
        Warning: Results may cause an identity crisis.
      </p>
    </main>
  );
}
