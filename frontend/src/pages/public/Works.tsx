import { useEffect, useState } from "react"; import { Link, useSearchParams } from "react-router-dom"; import { api } from "../../api"; import WorkMap from "../../components/WorkMap"; import { crore, fmtDate, STATUS_STYLE } from "../../components/format";
export default function Works() {
  const [sp, setSp] = useSearchParams(); const [f, setF] = useState<any>(null); const [d, setD] = useState<any>(null); const [pts, setPts] = useState<any[]>([]); const [err, setErr] = useState("");
  const g = (k: string) => sp.get(k) ?? ""; const view = g("view") === "map" ? "map" : "list"; const page = Number(g("page") || 1);
  const set = (k: string, v: string) => { const n = new URLSearchParams(sp); v ? n.set(k, v) : n.delete(k); if (k !== "page") n.delete("page"); if (k === "state") n.delete("district"); setSp(n); };
  useEffect(() => { api("/api/public/filters").then(setF).catch((e) => setErr(e.message)); }, []);
  useEffect(() => { const p = new URLSearchParams(); ["q", "state", "district", "category", "status"].forEach((k) => g(k) && p.set(k, g(k)));
    if (view === "map") api(`/api/public/map?${p}`).then(setPts).catch((e) => setErr(e.message));
    else { p.set("page", String(page)); p.set("page_size", "15"); api(`/api/public/works?${p}`).then(setD).catch((e) => setErr(e.message)); } }, [sp]);
  const pages = d ? Math.max(1, Math.ceil(d.total / 15)) : 1;
  return (<div className="max-w-[1300px] mx-auto px-4 py-8"><div className="text-xs text-slate-500 mb-2">Home › <b className="text-navy-900">Works explorer</b></div><h1>Works explorer</h1>
    <div className="grid lg:grid-cols-4 gap-6 mt-5">
      <aside className="lg:col-span-1"><form className="card space-y-3" role="search" aria-label="Filter works" onSubmit={(e) => e.preventDefault()}>
        <h2 className="!text-base">Filter works</h2>
        <div><label className="block text-sm font-semibold mb-1" htmlFor="q">Search</label><input id="q" className="input w-full" placeholder="Name or work ID" value={g("q")} onChange={(e) => set("q", e.target.value)} /></div>
        <div><label className="block text-sm font-semibold mb-1" htmlFor="st">State</label><select id="st" className="input w-full" value={g("state")} onChange={(e) => set("state", e.target.value)}><option value="">All states</option>{f?.states.map((s: string) => <option key={s}>{s}</option>)}</select></div>
        <div><label className="block text-sm font-semibold mb-1" htmlFor="di">District</label><select id="di" className="input w-full" value={g("district")} onChange={(e) => set("district", e.target.value)}><option value="">All districts</option>{f?.districts.filter((x: any) => !g("state") || x.state === g("state")).map((x: any) => <option key={x.name}>{x.name}</option>)}</select></div>
        <div><label className="block text-sm font-semibold mb-1" htmlFor="ca">Type of work</label><select id="ca" className="input w-full" value={g("category")} onChange={(e) => set("category", e.target.value)}><option value="">All types</option>{f?.categories.map((c: string) => <option key={c}>{c}</option>)}</select></div>
        <div><label className="block text-sm font-semibold mb-1" htmlFor="ss">Status</label><select id="ss" className="input w-full" value={g("status")} onChange={(e) => set("status", e.target.value)}><option value="">Any status</option>{f?.statuses.map((c: string) => <option key={c}>{c}</option>)}</select></div>
        <button type="button" className="btn-ghost w-full" onClick={() => setSp(view === "map" ? { view: "map" } : {})}>Clear filters</button></form></aside>
      <section className="lg:col-span-3">
        <div className="flex items-center gap-2 mb-3" role="tablist"><button role="tab" aria-selected={view === "list"} className={view === "list" ? "btn" : "btn-ghost"} onClick={() => set("view", "")}>List</button><button role="tab" aria-selected={view === "map"} className={view === "map" ? "btn" : "btn-ghost"} onClick={() => set("view", "map")}>Map</button>
          <span className="ml-auto text-sm text-slate-600" aria-live="polite">{view === "list" ? `${d?.total ?? 0} works found` : `${pts.length} works shown`}</span></div>
        {err && <p className="text-red-700">{err}</p>}
        {view === "map" ? <WorkMap points={pts} /> : (<>
          <div className="overflow-x-auto border border-rule bg-white"><table className="w-full data"><thead><tr><th>Work</th><th>Location</th><th>Sanctioned</th><th>Spent</th><th>Progress</th><th>Status</th></tr></thead><tbody>
            {d?.items.map((w: any) => (<tr key={w.work_id}><td><Link className="text-navy-700 underline font-semibold" to={`/works/${w.work_id}`}>{w.name}</Link><div className="text-xs text-slate-500"><span className="num">{w.work_id}</span> · {w.category}</div></td>
              <td>{w.district}<div className="text-xs text-slate-500">{w.state}</div></td><td className="num">{crore(w.sanctioned_amount)}</td><td className="num">{crore(w.expenditure)}</td>
              <td className="min-w-[110px]">{w.progress != null ? <><div className="h-2 bg-slate-200"><div className="h-2 bg-navy-800" style={{ width: `${w.progress}%` }} /></div><div className="text-xs num mt-0.5">{Math.round(w.progress)}%</div></> : "—"}</td>
              <td><span className={`badge ${STATUS_STYLE[w.status]}`}>{w.status}</span></td></tr>))}</tbody></table></div>
          {d && d.items.length === 0 && <div className="card mt-3">No works match these filters.</div>}
          <div className="flex items-center gap-3 mt-4"><button className="btn-ghost" disabled={page <= 1} onClick={() => set("page", String(page - 1))}>Previous</button><span>Page {page} of {pages}</span><button className="btn-ghost" disabled={page >= pages} onClick={() => set("page", String(page + 1))}>Next</button></div></>)}</section></div></div>);
}
