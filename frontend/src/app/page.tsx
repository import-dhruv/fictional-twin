"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { AnalyzingView } from "@/components/AnalyzingView";
import { Backdrop } from "@/components/Backdrop";
import { Hero } from "@/components/Hero";
import { ResultView } from "@/components/ResultView";
import { Toast } from "@/components/Toast";
import { startAnalysis } from "@/lib/api";
import type { AnalysisResult } from "@/types";

type View = "home" | "analyzing" | "result";

export default function Home() {
  const [view, setView] = useState<View>("home");
  const [file, setFile] = useState<File | null>(null);
  const [previewUrl, setPreviewUrl] = useState<string | null>(null);
  const [jobId, setJobId] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<AnalysisResult | null>(null);
  const [toast, setToast] = useState<string | null>(null);

  const previewRef = useRef<string | null>(null);
  const startAbortRef = useRef<AbortController | null>(null);
  const requestIdRef = useRef(0);
  const toastTimerRef = useRef<number | undefined>(undefined);

  const notify = useCallback((message: string) => {
    setToast(message);
    if (toastTimerRef.current !== undefined) window.clearTimeout(toastTimerRef.current);
    toastTimerRef.current = window.setTimeout(() => setToast(null), 3400);
  }, []);

  useEffect(() => {
    return () => {
      startAbortRef.current?.abort();
      if (previewRef.current) URL.revokeObjectURL(previewRef.current);
      if (toastTimerRef.current !== undefined) window.clearTimeout(toastTimerRef.current);
    };
  }, []);

  const handleSelect = useCallback((candidate: File) => {
    if (previewRef.current) URL.revokeObjectURL(previewRef.current);
    const url = URL.createObjectURL(candidate);
    previewRef.current = url;
    setPreviewUrl(url);
    setFile(candidate);
  }, []);

  const handleRemove = useCallback(() => {
    if (previewRef.current) URL.revokeObjectURL(previewRef.current);
    previewRef.current = null;
    setPreviewUrl(null);
    setFile(null);
    setError(null);
  }, []);

  const launch = useCallback(async (candidate: File) => {
    requestIdRef.current += 1;
    const requestId = requestIdRef.current;

    startAbortRef.current?.abort();
    const controller = new AbortController();
    startAbortRef.current = controller;

    setFile(candidate);
    setJobId(null);
    setError(null);
    setResult(null);
    setView("analyzing");

    try {
      const data = await startAnalysis(candidate, controller.signal);
      if (requestId !== requestIdRef.current) return;
      if (data.result) {
        // Serverless mode: the analysis completed inside the upload request.
        setResult(data.result);
        setView("result");
        return;
      }
      setJobId(data.job_id);
    } catch (startError) {
      if (controller.signal.aborted || requestId !== requestIdRef.current) return;
      setError(
        startError instanceof Error && startError.message
          ? startError.message
          : "Something went wrong sending your selfie. Please try again.",
      );
    } finally {
      if (startAbortRef.current === controller) startAbortRef.current = null;
    }
  }, []);

  const handleAnalyze = useCallback(
    (candidate: File) => {
      void launch(candidate);
    },
    [launch],
  );

  const handleRetry = useCallback(() => {
    if (file) void launch(file);
  }, [file, launch]);

  const handleReset = useCallback(() => {
    requestIdRef.current += 1;
    startAbortRef.current?.abort();
    startAbortRef.current = null;
    if (previewRef.current) URL.revokeObjectURL(previewRef.current);
    previewRef.current = null;
    setPreviewUrl(null);
    setFile(null);
    setJobId(null);
    setError(null);
    setResult(null);
    setView("home");
  }, []);

  const handleComplete = useCallback((data: AnalysisResult) => {
    setResult(data);
    setView("result");
  }, []);

  const handleFail = useCallback((message: string) => {
    setError(message);
  }, []);

  return (
    <>
      <Backdrop />
      {view === "home" && (
        <Hero
          file={file}
          previewUrl={previewUrl}
          onSelect={handleSelect}
          onRemove={handleRemove}
          onAnalyze={handleAnalyze}
        />
      )}
      {view === "analyzing" && file && (
        <AnalyzingView
          file={file}
          previewUrl={previewUrl ?? ""}
          jobId={jobId}
          error={error}
          onRetry={handleRetry}
          onBack={handleReset}
          onComplete={handleComplete}
          onFail={handleFail}
        />
      )}
      {view === "result" && result && (
        <ResultView result={result} selfiePreviewUrl={previewUrl} onReset={handleReset} onToast={notify} />
      )}
      <Toast message={toast} />
    </>
  );
}
