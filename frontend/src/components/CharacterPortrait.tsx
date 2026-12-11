"use client";

import { useEffect, useState } from "react";
import { characterImageUrl } from "@/lib/api";

interface CharacterPortraitProps {
  path: string | undefined | null;
  alt: string;
  className?: string;
  imageClassName?: string;
}

/** Plain <img> on purpose: API portraits are image/png, no next/image config needed. */
export function CharacterPortrait({ path, alt, className = "", imageClassName = "" }: CharacterPortraitProps) {
  const [failed, setFailed] = useState(false);
  const src = characterImageUrl(path);

  useEffect(() => setFailed(false), [path]);

  if (!src || failed) {
    return (
      <div
        className={`flex items-center justify-center bg-[linear-gradient(135deg,#2a1555,#5b1d6e_50%,#0d0b2e)] text-5xl ${className}`}
        role="img"
        aria-label={alt}
      >
        <span aria-hidden="true">✦</span>
      </div>
    );
  }

  return (
    // eslint-disable-next-line @next/next/no-img-element
    <img
      src={src}
      alt={alt}
      loading="lazy"
      onError={() => setFailed(true)}
      className={`object-cover ${className} ${imageClassName}`}
    />
  );
}
