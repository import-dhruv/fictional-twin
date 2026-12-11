"use client";

import { useRef, useState } from "react";
import { Camera, ImagePlus, RotateCcw, Trash2, UploadCloud } from "lucide-react";

interface UploadZoneProps {
  file: File | null;
  previewUrl: string | null;
  onSelect: (file: File) => void;
  onRemove: () => void;
}

const ALLOWED_TYPES = ["image/jpeg", "image/jpg", "image/png", "image/webp"];
const ALLOWED_EXTENSIONS = ["jpg", "jpeg", "png", "webp"];
const MAX_BYTES = 10 * 1024 * 1024;

function validateFile(file: File): string | null {
  const extension = file.name.split(".").pop()?.toLowerCase() ?? "";
  const typeOk = ALLOWED_TYPES.includes(file.type) || (file.type === "" && ALLOWED_EXTENSIONS.includes(extension));
  if (!typeOk) return "Oops — only JPG, PNG or WEBP selfies work. Try another photo.";
  if (file.size === 0) return "That file is empty. Pick a real selfie!";
  if (file.size > MAX_BYTES) return "Whoa, that's over 10 MB. Try a smaller photo.";
  return null;
}

export function UploadZone({ file, previewUrl, onSelect, onRemove }: UploadZoneProps) {
  const [dragging, setDragging] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);
  const cameraInputRef = useRef<HTMLInputElement>(null);

  const acceptFile = (candidate: File | undefined) => {
    if (!candidate) return;
    const problem = validateFile(candidate);
    if (problem) {
      setError(problem);
      return;
    }
    setError(null);
    onSelect(candidate);
  };

  const resetInput = (input: HTMLInputElement | null) => {
    if (input) input.value = "";
  };

  return (
    <div className="w-full">
      <div
        onDragOver={(event) => {
          event.preventDefault();
          setDragging(true);
        }}
        onDragLeave={(event) => {
          event.preventDefault();
          setDragging(false);
        }}
        onDrop={(event) => {
          event.preventDefault();
          setDragging(false);
          acceptFile(event.dataTransfer.files[0]);
        }}
        className={`relative min-h-[230px] overflow-hidden rounded-[2rem] border-2 border-dashed p-5 transition-colors sm:min-h-[250px] ${
          dragging
            ? "border-lime-pop bg-lime-pop/10"
            : "border-white/25 bg-white/[0.045] hover:border-grape/70 hover:bg-white/[0.07]"
        }`}
      >
        {!file ? (
          <>
            <button
              type="button"
              onClick={() => fileInputRef.current?.click()}
              className="ft-focus absolute inset-0 z-10 rounded-[2rem]"
              aria-label="Choose a selfie to upload. You can also drag and drop a photo here."
            />
            <div className="pointer-events-none relative z-0 flex min-h-[190px] flex-col items-center justify-center gap-3 text-center">
              <div className="relative">
                <div className="absolute -inset-3 rounded-full bg-grape/25 blur-xl" />
                <div className="relative flex h-16 w-16 items-center justify-center rounded-2xl bg-gradient-to-br from-grape to-bubble shadow-lg shadow-grape/30">
                  <UploadCloud className="h-8 w-8 text-white" aria-hidden="true" />
                </div>
              </div>
              <p className="font-display text-lg text-white sm:text-xl">UPLOAD MY SELFIE 📸</p>
              <p className="text-sm text-white/60">Drop it here or tap to browse your camera roll</p>
              <p className="rounded-full bg-white/10 px-3 py-1 text-[11px] font-semibold tracking-wide text-white/60">
                JPG · PNG · WEBP · MAX 10 MB
              </p>
            </div>
            <button
              type="button"
              onClick={() => cameraInputRef.current?.click()}
              className="ft-focus ft-press relative z-20 mx-auto mt-1 flex items-center gap-2 rounded-full border border-white/20 bg-white/10 px-4 py-2 text-sm font-bold text-white hover:bg-white/20"
            >
              <Camera className="h-4 w-4 text-lime-pop" aria-hidden="true" />
              Use camera 📷
            </button>
          </>
        ) : (
          <div className="relative z-20 flex min-h-[190px] flex-col items-center justify-center gap-4 sm:flex-row sm:gap-6">
            <div className="relative h-36 w-36 shrink-0 overflow-hidden rounded-2xl border-2 border-lime-pop/60 shadow-lg shadow-lime-pop/10 sm:h-40 sm:w-40">
              {/* eslint-disable-next-line @next/next/no-img-element */}
              <img src={previewUrl ?? ""} alt="Your selected selfie preview" className="h-full w-full object-cover" />
              <span className="absolute bottom-2 left-2 rounded-full bg-ink/80 px-2 py-0.5 text-[10px] font-bold text-lime-pop">
                LOOKING GOOD ✓
              </span>
            </div>
            <div className="flex flex-col items-center gap-3 text-center sm:items-start sm:text-left">
              <div className="max-w-[16rem]">
                <p className="break-all text-sm font-bold text-white">{file.name}</p>
                <p className="mt-1 text-xs text-white/50">{(file.size / 1024 / 1024).toFixed(1)} MB · ready to scan</p>
              </div>
              <div className="flex flex-wrap justify-center gap-2 sm:justify-start">
                <button
                  type="button"
                  onClick={() => fileInputRef.current?.click()}
                  className="ft-focus ft-press flex items-center gap-2 rounded-full bg-white/10 px-4 py-2 text-xs font-bold text-white hover:bg-white/20"
                >
                  <RotateCcw className="h-3.5 w-3.5" aria-hidden="true" />
                  Replace
                </button>
                <button
                  type="button"
                  onClick={onRemove}
                  className="ft-focus ft-press flex items-center gap-2 rounded-full bg-bubble/15 px-4 py-2 text-xs font-bold text-bubble hover:bg-bubble/25"
                >
                  <Trash2 className="h-3.5 w-3.5" aria-hidden="true" />
                  Remove
                </button>
              </div>
            </div>
          </div>
        )}

        <input
          ref={fileInputRef}
          type="file"
          accept="image/jpeg,image/png,image/webp,.jpg,.jpeg,.png,.webp"
          className="sr-only"
          aria-label="Choose a selfie from your device"
          onChange={(event) => {
            acceptFile(event.target.files?.[0]);
            resetInput(event.target);
          }}
        />
        <input
          ref={cameraInputRef}
          type="file"
          accept="image/*"
          capture="user"
          className="sr-only"
          aria-label="Take a selfie with your camera"
          onChange={(event) => {
            acceptFile(event.target.files?.[0]);
            resetInput(event.target);
          }}
        />
      </div>

      <div className="mt-2 min-h-5 text-center" aria-live="polite">
        {error && <p className="text-sm font-semibold text-bubble">{error}</p>}
        {!error && file && (
          <p className="flex items-center justify-center gap-1 text-xs text-lime-pop/80">
            <ImagePlus className="h-3.5 w-3.5" aria-hidden="true" /> Photo locked in. You&apos;re ready for destiny.
          </p>
        )}
      </div>
    </div>
  );
}
