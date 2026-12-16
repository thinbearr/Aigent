import { mascotSvg, personSvg, type Look } from "../../design/avatars";
/** Illustrated characters from the shared design kit (inline SVG so they follow the light/dark theme). */
export function Mascot({ size = 280, className = "" }: { size?: number; className?: string }) {
  return <div className={`figure ${className}`} style={{ width: size }} dangerouslySetInnerHTML={{ __html: mascotSvg(size) }} />;
}
export function Person({ look, size = 120, className = "" }: { look: Look; size?: number; className?: string }) {
  return <div className={`figure ${className}`} style={{ width: size }} dangerouslySetInnerHTML={{ __html: personSvg(look, size) }} />;
}
