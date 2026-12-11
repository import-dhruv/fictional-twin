import { characterImageUrl } from "@/lib/api";
import type { AnalysisResult } from "@/types";

const CARD_SIZE = 1080;
const FILE_NAME = "fictional-twin-result.png";

function roundedRectPath(
  ctx: CanvasRenderingContext2D,
  x: number,
  y: number,
  width: number,
  height: number,
  radius: number,
): void {
  const r = Math.min(radius, width / 2, height / 2);
  ctx.beginPath();
  ctx.moveTo(x + r, y);
  ctx.lineTo(x + width - r, y);
  ctx.quadraticCurveTo(x + width, y, x + width, y + r);
  ctx.lineTo(x + width, y + height - r);
  ctx.quadraticCurveTo(x + width, y + height, x + width - r, y + height);
  ctx.lineTo(x + r, y + height);
  ctx.quadraticCurveTo(x, y + height, x, y + height - r);
  ctx.lineTo(x, y + r);
  ctx.quadraticCurveTo(x, y, x + r, y);
  ctx.closePath();
}

function wrapText(ctx: CanvasRenderingContext2D, text: string, maxWidth: number, maxLines: number): string[] {
  const words = text.replace(/\s+/g, " ").trim().split(" ").filter(Boolean);
  const lines: string[] = [];
  let current = "";

  for (const word of words) {
    const candidate = current ? `${current} ${word}` : word;
    if (ctx.measureText(candidate).width <= maxWidth) {
      current = candidate;
      continue;
    }
    if (current) lines.push(current);
    current = word;
    if (lines.length === maxLines - 1) break;
  }

  if (lines.length < maxLines && current) lines.push(current);
  if (lines.length === maxLines) {
    let lastLine = lines[maxLines - 1];
    while (lastLine.length > 0 && ctx.measureText(`${lastLine}…`).width > maxWidth) {
      lastLine = lastLine.slice(0, -1);
    }
    lines[maxLines - 1] = `${lastLine}…`;
  }
  return lines;
}

function loadImage(src: string, useCors: boolean): Promise<HTMLImageElement | null> {
  return new Promise<HTMLImageElement | null>((resolve) => {
    if (!src) {
      resolve(null);
      return;
    }
    const image = new window.Image();
    if (useCors) image.crossOrigin = "anonymous";
    let settled = false;
    const finish = (value: HTMLImageElement | null) => {
      if (settled) return;
      settled = true;
      window.clearTimeout(timer);
      image.onload = null;
      image.onerror = null;
      resolve(value);
    };
    const timer = window.setTimeout(() => finish(null), 6000);
    image.onload = () => finish(image.naturalWidth > 0 ? image : null);
    image.onerror = () => finish(null);
    image.src = src;
  });
}

function drawCover(
  ctx: CanvasRenderingContext2D,
  image: HTMLImageElement | null,
  x: number,
  y: number,
  width: number,
  height: number,
  radius: number,
  accent: string,
): void {
  ctx.save();
  roundedRectPath(ctx, x, y, width, height, radius);
  ctx.clip();

  const gradient = ctx.createLinearGradient(x, y, x + width, y + height);
  gradient.addColorStop(0, "#17113d");
  gradient.addColorStop(0.55, "#241452");
  gradient.addColorStop(1, "#0d0b2e");
  ctx.fillStyle = gradient;
  ctx.fillRect(x, y, width, height);

  if (image) {
    const scale = Math.max(width / image.naturalWidth, height / image.naturalHeight);
    const dw = image.naturalWidth * scale;
    const dh = image.naturalHeight * scale;
    ctx.drawImage(image, x + (width - dw) / 2, y + (height - dh) / 2, dw, dh);
  } else {
    ctx.font = "200px sans-serif";
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    ctx.fillStyle = accent;
    ctx.fillText("✦", x + width / 2, y + height / 2);
  }
  ctx.restore();
}

function drawGlowCircle(
  ctx: CanvasRenderingContext2D,
  x: number,
  y: number,
  radius: number,
  color: string,
): void {
  const glow = ctx.createRadialGradient(x, y, 0, x, y, radius);
  glow.addColorStop(0, color);
  glow.addColorStop(1, "rgba(0,0,0,0)");
  ctx.fillStyle = glow;
  ctx.beginPath();
  ctx.arc(x, y, radius, 0, Math.PI * 2);
  ctx.fill();
}

/** Draws a genuine 1080x1080 shareable result card entirely in the browser. */
export async function generateResultCard(result: AnalysisResult): Promise<Blob> {
  const canvas = document.createElement("canvas");
  canvas.width = CARD_SIZE;
  canvas.height = CARD_SIZE;
  const ctx = canvas.getContext("2d");
  if (!ctx) throw new Error("Canvas is not available in this browser.");

  const match = result.match;
  const [portrait] = await Promise.all([
    loadImage(characterImageUrl(match.image_url), true),
  ]);

  // Background
  const background = ctx.createLinearGradient(0, 0, CARD_SIZE, CARD_SIZE);
  background.addColorStop(0, "#0a0a1f");
  background.addColorStop(0.5, "#140d38");
  background.addColorStop(1, "#2a0e4b");
  ctx.fillStyle = background;
  ctx.fillRect(0, 0, CARD_SIZE, CARD_SIZE);

  drawGlowCircle(ctx, 120, 90, 460, "rgba(139,92,246,0.42)");
  drawGlowCircle(ctx, 1000, 180, 400, "rgba(255,107,203,0.30)");
  drawGlowCircle(ctx, 930, 1000, 480, "rgba(198,255,61,0.20)");

  ctx.fillStyle = "rgba(255,255,255,0.10)";
  for (let x = 30; x < CARD_SIZE; x += 42) {
    for (let y = 30; y < CARD_SIZE; y += 42) {
      ctx.beginPath();
      ctx.arc(x, y, 1.6, 0, Math.PI * 2);
      ctx.fill();
    }
  }

  // Decorative frame
  const frame = ctx.createLinearGradient(0, 0, CARD_SIZE, CARD_SIZE);
  frame.addColorStop(0, "#c6ff3d");
  frame.addColorStop(0.5, "#8b5cf6");
  frame.addColorStop(1, "#ff6bcb");
  ctx.strokeStyle = frame;
  ctx.lineWidth = 8;
  roundedRectPath(ctx, 26, 26, CARD_SIZE - 52, CARD_SIZE - 52, 56);
  ctx.stroke();

  ctx.textAlign = "left";
  ctx.textBaseline = "alphabetic";
  ctx.fillStyle = "#c6ff3d";
  ctx.font = "800 34px 'Archivo Black', 'Plus Jakarta Sans', system-ui, sans-serif";
  ctx.fillText("FICTIONAL TWIN", 78, 112);
  ctx.fillStyle = "rgba(255,255,255,0.72)";
  ctx.font = "500 24px 'Plus Jakarta Sans', system-ui, sans-serif";
  ctx.fillText("Your face. Their character. One questionable destiny.", 78, 152);

  // Portrait with glow
  const portraitX = 350;
  const portraitY = 190;
  const portraitW = 380;
  const portraitH = 380;
  ctx.save();
  ctx.shadowColor = "rgba(139,92,246,0.85)";
  ctx.shadowBlur = 60;
  roundedRectPath(ctx, portraitX, portraitY, portraitW, portraitH, 44);
  ctx.fillStyle = "#8b5cf6";
  ctx.fill();
  ctx.restore();
  drawCover(ctx, portrait, portraitX, portraitY, portraitW, portraitH, 44, "#c6ff3d");

  // Similarity badge
  ctx.save();
  roundedRectPath(ctx, 640, 500, 250, 88, 44);
  ctx.fillStyle = "#c6ff3d";
  ctx.fill();
  ctx.restore();
  ctx.textAlign = "center";
  ctx.fillStyle = "#0a0a1f";
  ctx.font = "800 54px 'Archivo Black', system-ui, sans-serif";
  ctx.fillText(`${Math.round(match.similarity)}%`, 765, 563);

  ctx.textAlign = "left";
  ctx.fillStyle = "#a78bfa";
  ctx.font = "700 22px 'Plus Jakarta Sans', system-ui, sans-serif";
  ctx.fillText("THE MULTIVERSE HAS SPOKEN.", 78, 250);

  ctx.fillStyle = "#ffffff";
  ctx.font = "800 54px 'Archivo Black', 'Plus Jakarta Sans', system-ui, sans-serif";
  const nameLines = wrapText(ctx, match.name, 280, 2);
  nameLines.forEach((line, index) => ctx.fillText(line, 78, 324 + index * 60));

  const metaY = nameLines.length > 1 ? 470 : 410;
  ctx.fillStyle = "#ff6bcb";
  ctx.font = "700 24px 'Plus Jakarta Sans', system-ui, sans-serif";
  const metaLines = wrapText(ctx, `${match.universe} · ${match.category_label}`, 280, 2);
  metaLines.forEach((line, index) => ctx.fillText(line, 78, metaY + index * 30));

  ctx.fillStyle = "rgba(255,255,255,0.55)";
  ctx.font = "600 20px 'Plus Jakarta Sans', system-ui, sans-serif";
  ctx.fillText("ENTERTAINMENT SCORE  ·  JUST FOR FUN", 78, metaY + metaLines.length * 30 + 8);
  ctx.fillStyle = "#ff6bcb";
  ctx.font = "700 18px 'Plus Jakarta Sans', system-ui, sans-serif";
  ctx.fillText(
    match.image_kind === "photo" ? "REAL CHARACTER IMAGE" : "GENERATED REFERENCE PORTRAIT",
    78,
    metaY + metaLines.length * 30 + 36,
  );

  // Explanation quote card
  const quoteY = 620;
  ctx.save();
  roundedRectPath(ctx, 78, quoteY, CARD_SIZE - 156, 190, 32);
  ctx.fillStyle = "rgba(255,255,255,0.07)";
  ctx.fill();
  ctx.strokeStyle = "rgba(198,255,61,0.35)";
  ctx.lineWidth = 2;
  ctx.stroke();
  ctx.restore();
  ctx.fillStyle = "#c6ff3d";
  ctx.font = "800 60px 'Archivo Black', system-ui, sans-serif";
  ctx.fillText("“", 98, quoteY + 64);
  ctx.fillStyle = "rgba(255,255,255,0.92)";
  ctx.font = "500 26px 'Plus Jakarta Sans', system-ui, sans-serif";
  const explanationLines = wrapText(ctx, match.explanation, CARD_SIZE - 250, 4);
  explanationLines.forEach((line, index) => ctx.fillText(line, 132, quoteY + 58 + index * 34));

  // Badges
  ctx.font = "700 22px 'Plus Jakarta Sans', system-ui, sans-serif";
  let badgeX = 78;
  const badgeY = 848;
  for (const rawBadge of match.badges.slice(0, 3)) {
    const badge = `✦ ${rawBadge}`;
    const width = Math.min(ctx.measureText(badge).width + 36, 400);
    if (badgeX + width > CARD_SIZE - 78) break;
    ctx.save();
    roundedRectPath(ctx, badgeX, badgeY, width, 52, 26);
    ctx.fillStyle = "rgba(255,107,203,0.22)";
    ctx.fill();
    ctx.strokeStyle = "rgba(255,107,203,0.6)";
    ctx.lineWidth = 2;
    ctx.stroke();
    ctx.restore();
    ctx.fillStyle = "#ffc4e6";
    ctx.fillText(badge, badgeX + 18, badgeY + 34);
    badgeX += width + 14;
  }

  ctx.fillStyle = "rgba(255,255,255,0.55)";
  ctx.font = "500 20px 'Plus Jakarta Sans', system-ui, sans-serif";
  ctx.fillText("Similarity is an entertainment score, not a scientific measurement.", 78, 970);
  ctx.fillStyle = "rgba(198,255,61,0.85)";
  ctx.font = "700 22px 'Plus Jakarta Sans', system-ui, sans-serif";
  ctx.fillText("Warning: results may cause an identity crisis.", 78, 1002);

  return new Promise<Blob>((resolve, reject) => {
    canvas.toBlob((blob) => {
      if (blob) resolve(blob);
      else reject(new Error("Couldn't render the result card. Please try again."));
    }, "image/png");
  });
}

export function resultSummary(result: AnalysisResult): string {
  const match = result.match;
  return `I'm ${match.name} from ${match.universe} — a ${match.similarity}% entertainment-score match! ${match.label} Your face. Their character. One questionable destiny. Find yours at Fictional Twin.`;
}

export function downloadBlob(blob: Blob, filename = FILE_NAME): void {
  const url = URL.createObjectURL(blob);
  const anchor = document.createElement("a");
  anchor.href = url;
  anchor.download = filename;
  document.body.appendChild(anchor);
  anchor.click();
  anchor.remove();
  window.setTimeout(() => URL.revokeObjectURL(url), 1000);
}

/** Share the generated card where supported, else copy a summary, else download. */
export async function shareResult(
  result: AnalysisResult,
  blob: Blob,
  notify: (message: string) => void,
): Promise<void> {
  const summary = resultSummary(result);

  if (typeof navigator !== "undefined" && typeof navigator.share === "function") {
    try {
      const file = new File([blob], FILE_NAME, { type: "image/png" });
      if (typeof navigator.canShare === "function" && navigator.canShare({ files: [file] })) {
        await navigator.share({ files: [file], title: "My Fictional Twin", text: summary });
        notify("Shared your multiverse identity! ✨");
        return;
      }
      await navigator.share({ title: "My Fictional Twin", text: summary });
      notify("Shared your multiverse identity! ✨");
      return;
    } catch (error) {
      if (error instanceof Error && error.name === "AbortError") return;
      // Fall through to clipboard / download.
    }
  }

  if (typeof navigator !== "undefined" && navigator.clipboard?.writeText) {
    try {
      await navigator.clipboard.writeText(summary);
      notify("Result copied to clipboard! 📋");
      return;
    } catch {
      // Fall through to download.
    }
  }

  downloadBlob(blob);
  notify("Card downloaded instead — go show it off! 📸");
}
