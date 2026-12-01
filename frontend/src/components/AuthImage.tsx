import { useEffect, useState } from "react"; import { blobUrl } from "../api";
export default function AuthImage({ path, alt, className = "" }: { path: string | null; alt: string; className?: string }) {
  const [src, setSrc] = useState<string | null>(null); const [failed, setFailed] = useState(false);
  useEffect(() => { let url: string | null = null; let live = true; setSrc(null); setFailed(false);
    if (!path) { setFailed(true); return; }
    blobUrl(path).then((u) => { url = u; live ? setSrc(u) : URL.revokeObjectURL(u); }).catch(() => live && setFailed(true));
    return () => { live = false; if (url) URL.revokeObjectURL(url); }; }, [path]);
  if (failed) return <div className={`grid place-items-center bg-slate-100 text-slate-500 text-sm border border-rule aspect-[8/5] ${className}`}>No image file attached</div>;
  if (!src) return <div className={`bg-slate-100 animate-pulse aspect-[8/5] ${className}`} />;
  return <img src={src} alt={alt} className={`w-full border border-rule ${className}`} />;
}
