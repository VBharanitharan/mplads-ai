import { useEffect, useState } from "react"; import { Link } from "react-router-dom"; import { api, BAND_STYLE } from "../api"; import { EngineChips } from "../components/Chips";
const STATUSES = ["pending_assignment", "assigned", "under_review", "verification_requested", "verified_concern", "false_positive", "data_error", "escalated", "closed"];
export default function Queue() {
  const [f, setF] = useState({ q: "", status: "", band: "", district: "", sort: "score", desc: true, page: 1 }); const [d, setD] = useState<any>(null); const [err, setErr] = useState("");
  useEffect(() => { const p = new URLSearchParams(); Object.entries(f).forEach(([k, v]) => v !== "" && p.set(k, String(v))); p.set("page_size", "20");
    api("/api/queue?" + p).then(setD).catch((e) => setErr(e.message)); }, [f]);
  const set = (k: string, v: any) => setF({ ...f, [k]: v, page: k === "page" ? v : 1 });
  const pages = d ? Math.max(1, Math.ceil(d.total / 20)) : 1;
  return (<div className="space-y-3"><h1 >Investigation queue</h1>
    <div className="card flex flex-wrap gap-2"><input className="input" placeholder="Search work ID / name" value={f.q} onChange={(e) => set("q", e.target.value)} />
      <select className="input" value={f.status} onChange={(e) => set("status", e.target.value)}><option value="">Any status</option>{STATUSES.map((s) => <option key={s} value={s}>{s.replace(/_/g, " ")}</option>)}</select>
      <select className="input" value={f.band} onChange={(e) => set("band", e.target.value)}><option value="">Any band</option>{["low", "medium", "high", "critical"].map((s) => <option key={s}>{s}</option>)}</select>
      <input className="input" placeholder="District" value={f.district} onChange={(e) => set("district", e.target.value)} />
      <select className="input" value={f.sort} onChange={(e) => set("sort", e.target.value)}><option value="score">Sort: score</option><option value="created">Sort: date flagged</option><option value="district">Sort: district</option><option value="status">Sort: status</option></select>
      <button className="btn-ghost" onClick={() => set("desc", !f.desc)}>{f.desc ? "↓ desc" : "↑ asc"}</button></div>
    {err && <p className="text-red-600 text-sm">{err}</p>}
    <div className="card overflow-x-auto p-0"><table className="w-full data"><thead><tr><th>Work</th><th>District</th><th>Category</th><th>Score</th><th>What was noticed</th><th>Data quality</th><th>Flagged</th><th>Assigned</th><th>Status</th></tr></thead><tbody>
      {d?.items.map((c: any) => <tr key={c.case_id} className="hover:bg-slate-50 align-top"><td><Link className="text-navy-700 font-mono font-medium underline" to={`/app/cases/${c.case_id}`}>{c.work_id}</Link><div className="text-xs text-slate-500 max-w-[220px]">{c.name}</div></td>
        <td>{c.district}</td><td>{c.category}</td><td><span className={`${BAND_STYLE[c.band]} num`}>{c.score} · {c.band}</span></td>
        <td className="max-w-md"><div className="font-semibold text-navy-900 mb-1">{c.headline}</div><EngineChips engines={c.engines} /><div className="text-sm text-slate-600 mt-1">{c.reasons[0]}</div></td><td>{c.data_quality ?? "—"}</td><td className="text-xs">{c.flagged_on?.slice(0, 10)}</td>
        <td>{c.assigned_to ?? "—"}</td><td>{c.status.replace(/_/g, " ")}</td></tr>)}</tbody></table></div>
    <div className="flex items-center gap-3 text-sm"><button className="btn-ghost" disabled={f.page <= 1} onClick={() => set("page", f.page - 1)}>Prev</button>
      <span>Page {f.page} of {pages} · {d?.total ?? 0} cases</span><button className="btn-ghost" disabled={f.page >= pages} onClick={() => set("page", f.page + 1)}>Next</button></div></div>);
}
