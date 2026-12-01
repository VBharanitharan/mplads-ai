import { Link } from "react-router-dom"; import AuthImage from "./AuthImage";
export default function PhotoCard({ p, compact = false }: { p: any; compact?: boolean }) {
  const m = p.matches?.[0];
  return (<div className="border border-rule bg-white">
    <AuthImage path={p.has_image ? `/api/evidence/${p.id}/image?width=${compact ? 420 : 640}` : null} alt={`Evidence photo ${p.id}`} />
    <div className="p-2 text-sm space-y-1">
      <div className="text-slate-600 num text-xs">{p.captured_at?.slice(0, 16).replace("T", " ") ?? "date unknown"} · {p.file_ref}</div>
      <div className="flex flex-wrap gap-1">
        {m && <span className="badge bg-red-50 text-red-800 border-red-500">{m.kind === "identical" ? "Same file on another work" : "Looks like another work’s photo"}</span>}
        {p.far_from_site && <span className="badge bg-orange-50 text-orange-900 border-orange-500">Geotag {p.distance_from_site_km} km from site</span>}
        {p.before_work_start && <span className="badge bg-yellow-50 text-yellow-900 border-yellow-500">Dated before work began</span>}
        {!m && !p.far_from_site && !p.before_work_start && <span className="badge bg-emerald-50 text-emerald-800 border-emerald-500">No issue noticed</span>}
      </div>
      {!compact && p.distance_from_site_km != null && !p.far_from_site && <div className="text-xs text-slate-500">Geotag {Math.round(p.distance_from_site_km * 1000)} m from the recorded site</div>}
      {!compact && m && (<div className="border-t border-rule pt-2 mt-1">
        <div className="text-xs font-semibold text-navy-700 uppercase tracking-wider mb-1">Compare with the matching photo</div>
        {m.restricted ? <div className="text-xs bg-slate-100 p-2">The matching photo belongs to a work outside your district (details restricted). Escalate to the central administrator to review.</div> :
          <><AuthImage path={`/api/evidence/${m.evidence_id}/image?width=420`} alt="Matching photo" />
            <div className="text-xs mt-1">On work <b className="num">{m.other_work}</b> — {m.other_work_name}. Picture difference <span className="num">{m.distance}/256</span> ({m.distance === 0 ? "pixel-identical" : "very similar"}).</div></>}
      </div>)}
    </div></div>);
}
