"use client";

import { motion, useReducedMotion } from "framer-motion";
import { CharacterPortrait } from "@/components/CharacterPortrait";
import type { AlternativeCharacter } from "@/types";

export function CharacterCard({ character, index }: { character: AlternativeCharacter; index: number }) {
  const reduceMotion = useReducedMotion();

  return (
    <motion.article
      initial={reduceMotion ? undefined : { opacity: 0, y: 24, rotate: index % 2 === 0 ? -2 : 2 }}
      whileInView={reduceMotion ? undefined : { opacity: 1, y: 0, rotate: 0 }}
      viewport={{ once: true }}
      transition={{ duration: 0.45, delay: index * 0.1 }}
      className="ft-glass group rounded-3xl p-3 transition-transform hover:-translate-y-1"
    >
      <div className="relative aspect-square overflow-hidden rounded-2xl bg-[#1a1240]">
        <CharacterPortrait
          path={character.image_url}
          alt={`${character.name} reference image`}
          className="h-full w-full transition-transform duration-500 group-hover:scale-105"
        />
        {character.image_kind === "photo" && (
          <span className="absolute left-2 top-2 rounded-full bg-bubble/85 px-2 py-0.5 text-[8px] font-extrabold uppercase tracking-widest text-ink">
            Real photo
          </span>
        )}
      </div>
      <div className="px-1 pb-1 pt-3">
        <p className="text-[10px] font-extrabold uppercase tracking-widest text-lime-pop/80">
          Identity #{index + 1}
        </p>
        <h3 className="mt-1 text-sm font-extrabold leading-tight text-white sm:text-base">{character.name}</h3>
        <p className="mt-1 line-clamp-1 text-xs text-white/55">
          {character.universe} · {character.category_label}
        </p>
        <p className="mt-3 font-display text-xl text-bubble">
          {character.similarity}%
          <span className="ml-1 font-sans text-[10px] font-semibold text-white/45">score</span>
        </p>
      </div>
    </motion.article>
  );
}
