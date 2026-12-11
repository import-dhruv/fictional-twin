"use client";

import { useEffect, useRef, useState } from "react";
import { motion, useReducedMotion } from "framer-motion";
import { AlertTriangle, ArrowLeft, RotateCcw, ScanFace } from "lucide-react";
import { getJobStatus } from "@/lib/api";
import type { AnalysisResult } from "@/types";

interface AnalyzingViewProps {
  file: File;
  previewUrl: string;
  jobId: string | null;
  error: string | null;
  onRetry: () => void;
  onBack: () => void;
  onComplete: (result: AnalysisResult) => void;
  onFail: (message: string) => void;
}

const POLL_INTERVAL_MS = 700;

function funnyLines(stage: string): string[] {
  const value = stage.toLowerCase();
  if (value.includes("detect") || value.includes("face")) {
    return ["Scanning your main character energy...", "Finding the eyebrow of destiny...", "Making sure that's a face and not a croissant..."];
  }
  if (value.includes("feature") || value.includes("extract")) {
    return ["Measuring your villain arc potential...", "Cataloguing your suspiciously specific vibe...", "Checking for hidden anime protagonist traits..."];
  }
  if (value.includes("search") || value.includes("multiverse")) {
    return ["Checking the multiverse database...", "Consulting anime studios...", "Interrogating fictional characters...", "Asking 1,200 characters to line up..."];
  }
  if (value.includes("writ") || value.includes("destiny") || value.includes("done")) {
    return ["Finding your alternate universe identity...", "Writing your destiny (very seriously)...", "Picking the perfect dramatic soundtrack..."];
  }
  return ["Warming up the dimension scanner...", "Checking the multiverse database...", "Consulting anime studios..."];
}

const particles = [
  { left: "8%", top: "18%", color: "bg-lime-pop", delay: 0.2 },
  { left: "88%", top: "12%", color: "bg-bubble", delay: 0.9 },
  { left: "80%", top: "76%", color: "bg-lime-pop", delay: 1.4 },
  { left: "12%", top: "82%", color: "bg-grape", delay: 0.6 },
  { left: "50%", top: "4%", color: "bg-bubble", delay: 1.1 },
];

export function AnalyzingView({
  previewUrl,
  jobId,
  error,
  onRetry,
  onBack,
  onComplete,
  onFail,
}: AnalyzingViewProps) {
  const [progress, setProgress] = useState(0);
  const [stage, setStage] = useState("Queued");
  const [lineIndex, setLineIndex] = useState(0);
  const reduceMotion = useReducedMotion();
  const onCompleteRef = useRef(onComplete);
  const onFailRef = useRef(onFail);

  useEffect(() => {
    onCompleteRef.current = onComplete;
    onFailRef.current = onFail;
  }, [onComplete, onFail]);

  useEffect(() => {
    if (!jobId || error) return;

    let cancelled = false;
    let timer: number | undefined;
    const controller = new AbortController();

    const poll = async () => {
      try {
        const status = await getJobStatus(jobId, controller.signal);
        if (cancelled) return;
        setProgress(typeof status.progress === "number" ? status.progress : 0);
        setStage(status.stage || "Processing");

        if (status.status === "complete") {
          if (status.result) onCompleteRef.current(status.result);
          else onFailRef.current("Your result went missing in the multiverse. Let's try again.");
          return;
        }
        if (status.status === "failed") {
          onFailRef.current(status.error || "The scan didn't work. Try a clearer, well-lit selfie.");
          return;
        }
        timer = window.setTimeout(poll, POLL_INTERVAL_MS);
      } catch (pollError) {
        if (cancelled || controller.signal.aborted) return;
        const message =
          pollError instanceof Error && pollError.message
            ? pollError.message
            : "Connection lost while scanning. Let's try that again.";
        onFailRef.current(message);
      }
    };

    void poll();

    return () => {
      cancelled = true;
      controller.abort();
      if (timer !== undefined) window.clearTimeout(timer);
    };
  }, [jobId, error]);

  useEffect(() => {
    setLineIndex(0);
    const interval = window.setInterval(() => setLineIndex((index) => index + 1), 1900);
    return () => window.clearInterval(interval);
  }, [stage]);

  const lines = funnyLines(stage);
  const currentLine = lines[lineIndex % lines.length];

  return (
    <main className="relative mx-auto flex min-h-screen w-full max-w-2xl flex-col items-center justify-center px-4 py-12 text-center">
      <motion.p
        initial={reduceMotion ? undefined : { opacity: 0, y: -16 }}
        animate={reduceMotion ? undefined : { opacity: 1, y: 0 }}
        className="font-display text-sm tracking-[0.15em] text-lime-pop sm:text-base"
      >
        {error ? "THE SCAN HIT A GLITCH" : "THE MULTIVERSE IS CHECKING ITS NOTES..."}
      </motion.p>

      {error ? (
        <motion.div
          initial={reduceMotion ? undefined : { opacity: 0, scale: 0.94 }}
          animate={reduceMotion ? undefined : { opacity: 1, scale: 1 }}
          role="alert"
          className="ft-glass mt-8 w-full rounded-[2rem] p-7 sm:p-9"
        >
          <div className="mx-auto flex h-14 w-14 items-center justify-center rounded-2xl bg-bubble/15">
            <AlertTriangle className="h-7 w-7 text-bubble" aria-hidden="true" />
          </div>
          <h2 className="mt-5 font-display text-2xl text-white sm:text-3xl">Plot twist: it didn&apos;t work.</h2>
          <p className="mx-auto mt-3 max-w-md text-sm leading-relaxed text-white/70">{error}</p>
          <div className="mt-7 flex flex-col justify-center gap-3 sm:flex-row">
            <button
              type="button"
              onClick={onRetry}
              className="ft-focus ft-press inline-flex items-center justify-center gap-2 rounded-2xl bg-lime-pop px-6 py-3 font-display text-sm text-ink"
            >
              <RotateCcw className="h-4 w-4" aria-hidden="true" />
              TRY AGAIN
            </button>
            <button
              type="button"
              onClick={onBack}
              className="ft-focus ft-press inline-flex items-center justify-center gap-2 rounded-2xl border border-white/20 bg-white/10 px-6 py-3 font-display text-sm text-white hover:bg-white/20"
            >
              <ArrowLeft className="h-4 w-4" aria-hidden="true" />
              BACK TO HOME
            </button>
          </div>
        </motion.div>
      ) : (
        <>
          <motion.div
            initial={reduceMotion ? undefined : { opacity: 0, scale: 0.9, rotate: -3 }}
            animate={reduceMotion ? undefined : { opacity: 1, scale: 1, rotate: 0 }}
            transition={{ duration: 0.6, ease: "easeOut" }}
            className="relative mt-9 h-64 w-64 sm:h-80 sm:w-80"
          >
            <div className="absolute -inset-4 rounded-[2.5rem] bg-grape/20 blur-2xl" />
            {/* eslint-disable-next-line @next/next/no-img-element */}
            <img
              src={previewUrl}
              alt="Your selfie being scanned"
              className="relative h-full w-full rounded-[2rem] object-cover shadow-2xl shadow-grape/30"
            />
            <div className="pointer-events-none absolute inset-0 rounded-[2rem] bg-gradient-to-b from-transparent via-grape/5 to-[#0a0a1f]/50" />

            {!reduceMotion && (
              <div
                aria-hidden="true"
                className="ft-scan-line absolute left-3 right-3 top-1 h-[3px] rounded-full bg-lime-pop shadow-[0_0_18px_5px_rgba(198,255,61,0.65)]"
              />
            )}

            {[
              "left-1 top-1 border-l-4 border-t-4 rounded-tl-xl",
              "right-1 top-1 border-r-4 border-t-4 rounded-tr-xl",
              "left-1 bottom-1 border-b-4 border-l-4 rounded-bl-xl",
              "right-1 bottom-1 border-b-4 border-r-4 rounded-br-xl",
            ].map((corner) => (
              <span key={corner} aria-hidden="true" className={`absolute h-12 w-12 border-lime-pop ${corner}`} />
            ))}

            {!reduceMotion &&
              particles.map((particle, index) => (
                <motion.span
                  key={index}
                  aria-hidden="true"
                  className={`absolute h-2 w-2 rounded-full ${particle.color}`}
                  style={{ left: particle.left, top: particle.top }}
                  animate={{ opacity: [0.2, 1, 0.2], y: [0, -18, 0], scale: [0.7, 1.3, 0.7] }}
                  transition={{ duration: 2.2 + index * 0.3, repeat: Infinity, delay: particle.delay }}
                />
              ))}

            <span className="absolute -bottom-4 left-1/2 -translate-x-1/2 whitespace-nowrap rounded-full border border-lime-pop/40 bg-ink/90 px-3 py-1 text-[10px] font-extrabold tracking-widest text-lime-pop">
              FACE LOCKED ✓
            </span>
          </motion.div>

          <div className="mt-10 w-full max-w-md" aria-live="polite" aria-atomic="true">
            <div className="flex items-baseline justify-between text-xs font-bold text-white/60">
              <span className="flex items-center gap-2">
                <ScanFace className="h-4 w-4 text-grape" aria-hidden="true" />
                {stage || "Queued"}
              </span>
              <span className="text-lime-pop">{jobId ? `${Math.round(progress)}%` : "connecting..."}</span>
            </div>
            <div className="mt-3 h-3 w-full overflow-hidden rounded-full border border-white/10 bg-white/10">
              <div
                className="h-full rounded-full bg-gradient-to-r from-grape via-bubble to-lime-pop transition-[width] duration-500 ease-out"
                style={{ width: `${Math.min(100, Math.max(0, progress))}%` }}
              />
            </div>
            <AnimatedLine text={currentLine} reduceMotion={Boolean(reduceMotion)} />
          </div>

          <button
            type="button"
            onClick={onBack}
            className="ft-focus ft-press mt-10 inline-flex items-center gap-2 rounded-full border border-white/15 bg-white/5 px-5 py-2 text-xs font-bold text-white/70 hover:bg-white/15"
          >
            <ArrowLeft className="h-4 w-4" aria-hidden="true" />
            Try another selfie
          </button>
        </>
      )}
    </main>
  );
}

function AnimatedLine({ text, reduceMotion }: { text: string; reduceMotion: boolean }) {
  return (
    <motion.p
      key={text}
      initial={reduceMotion ? undefined : { opacity: 0, y: 8 }}
      animate={reduceMotion ? undefined : { opacity: 1, y: 0 }}
      className="mt-5 min-h-6 text-sm font-semibold text-white/80 sm:text-base"
    >
      {text}
    </motion.p>
  );
}
