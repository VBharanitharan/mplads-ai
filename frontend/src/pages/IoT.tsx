import { useEffect, useState } from "react"; import { Link } from "react-router-dom"; import { api } from "../api"; import DeviceChart from "../components/DeviceChart";
export default function IoT() {
  const [s, setS] = useState<any>(null); const [d, setD] = useState<any>(null); const [page, setPage] = useState(1); const [err, setErr] = useState("");
  useEffect(() => { api("/api/iot/summary").then(setS).catch((e) => setErr(e.message)); }, []);
  useEffect(() => { api(`/api/iot/review?page=${page}&page_size=6`).then(setD).catch((e) => setErr(e.message)); }, [page]);
  const pages = d ? Math.max(1, Math.ceil(d.total / 6)) : 1;
  return (<div className="space-y-4"><h1>Asset Monitoring (IoT)</h1>
    <div className="bg-amber-50 border border-amber-300 text-amber-900 text-sm p-3">Devices and readings in this prototype are <b>simulated</b>. A quiet or silent device is something to <b>check</b> (maintenance, outage, sensor fault, seasonal use). It is not proof that a work was not built or used.</div>
    {err && <p className="text-red-700">{err}</p>}
    {s && <div className="grid sm:grid-cols-3 gap-3">{[["Devices registered", s.devices], ["Works flagged by sensors", s.flagged_works], ["Under maintenance", s.by_status?.maintenance ?? 0]].map(([l, v]) => <div key={String(l)} className="stat"><div className="text-xs uppercase tracking-wider text-slate-500 font-semibold">{l}</div><div className="num text-3xl text-navy-900">{v}</div></div>)}</div>}
    {d?.items.map((it: any) => (<div key={it.work_id} className="card"><div className="flex flex-wrap items-center gap-3 mb-2"><h2 className="!border-0 !pb-0 !mb-0 !text-lg">{it.name}</h2><span className="num text-slate-600">{it.work_id}</span><span className="text-slate-600">{it.district} · {it.category}</span>
      {it.case_id && <Link className="btn ml-auto" to={`/app/cases/${it.case_id}`}>Open case</Link>}</div>
      <ul className="list-disc ml-6 mb-3">{it.reasons.map((r: string, i: number) => <li key={i}>{r}</li>)}</ul>
      <div className="grid md:grid-cols-2 gap-4">{it.devices.map((dv: any) => <DeviceChart key={dv.device_id} d={dv} />)}</div></div>))}
    {d && d.items.length === 0 && <div className="card">No sensor flags in the latest detection run. Load data and run detection first.</div>}
    <div className="flex items-center gap-3"><button className="btn-ghost" disabled={page <= 1} onClick={() => setPage(page - 1)}>Previous</button><span>Page {page} of {pages} · {d?.total ?? 0} works</span><button className="btn-ghost" disabled={page >= pages} onClick={() => setPage(page + 1)}>Next</button></div></div>);
}
