import { sticker, type Sticker } from "../../design/stickers";
/** An illustrated object (drawn in code). `float` gently bobs it; `tilt` rotates it like a sticker. */
export function Obj({ name, size = 150, tilt = 0, float = false, className = "" }: { name: Sticker; size?: number; tilt?: number; float?: boolean; className?: string }) {
  return <div className={`${float ? "animate-bob" : ""} ${className}`} style={{ width: size, height: size, transform: `rotate(${tilt}deg)`, filter: "drop-shadow(0 14px 12px rgba(40,10,0,.28))" }} dangerouslySetInnerHTML={{ __html: sticker(name, size) }} />;
}
