import { useEffect, useState } from "react"; import { Link } from "react-router-dom"; import { api } from "../api"; import PhotoCard from "../components/PhotoCard";
export default function EvidenceReview() {
  const [page, setPage] = useState(1); const [d, setD] = useState<any>(null); const [err, setErr] = useState("");
  useEffect(() => { api(`/api/evidence/review?page=${page}&page_size=6`).then(setD).catch((e) => setErr(e.message)); }, [page]);
  const pages = d ? Math.max(1, Math.ceil(d.total / 6)) : 1;
  return (<div className="space-y-4"><h1>Evidence Review</h1>
    <div className="bg-amber-50 border border-amber-300 text-amber-900 text-sm p-3">Works whose photographs look inconsistent: the same picture used on different works (even if edited), geotags far from the site, or dates before work began. Images are <b>simulated illustrations</b>. A flag is a point to verify, not proof of wrongdoing.</div>
    {err && <p className="text-red-700">{err}</p>}
    {d?.items.map((it: any) => (<div key={it.work_id} className="card">
      <div className="flex flex-wrap items-center gap-3 mb-3"><h2 className="!border-0 !pb-0 !mb-0 !text-lg">{it.name}</h2><span className="num text-slate-600">{it.work_id}</span><span className="text-slate-600">{it.district} · {it.category}</span>
        {it.case_id && <Link className="btn ml-auto" to={`/app/cases/${it.case_id}`}>Open case</Link>}</div>
      <ul className="list-disc ml-6 mb-3">{it.reasons.map((r: string, i: number) => <li key={i}>{r}</li>)}</ul>
      <div className="grid md:grid-cols-2 gap-4">{it.photos.map((p: any) => <PhotoCard key={p.id} p={p} />)}</div></div>))}
    {d && d.items.length === 0 && <div className="card">No evidence flags in the latest detection run.</div>}
    <div className="flex items-center gap-3"><button className="btn-ghost" disabled={page <= 1} onClick={() => setPage(page - 1)}>Previous</button><span>Page {page} of {pages} · {d?.total ?? 0} works</span><button className="btn-ghost" disabled={page >= pages} onClick={() => setPage(page + 1)}>Next</button></div></div>);
}
