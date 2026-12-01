import { useEffect, useState } from "react"; import { Link, useParams } from "react-router-dom"; import { api } from "../../api"; import WorkMap from "../../components/WorkMap"; import { crore, fmtDate, illustration, STATUS_STYLE } from "../../components/format";
const Fact = ({ k, v }: { k: string; v: any }) => <div className="border-b border-slate-200 py-2 flex justify-between gap-3"><span className="text-slate-600">{k}</span><span className="font-semibold text-right">{v ?? "—"}</span></div>;
export default function WorkPublic() {
  const { id } = useParams(); const [w, setW] = useState<any>(null); const [err, setErr] = useState("");
  useEffect(() => { setW(null); api(`/api/public/works/${id}`).then(setW).catch((e) => setErr(e.message)); }, [id]);
  if (err) return <div className="max-w-[1300px] mx-auto px-4 py-10"><div className="card">Work not found. <Link className="underline text-navy-700" to="/works">Back to works explorer</Link></div></div>;
  if (!w) return <div className="max-w-[1300px] mx-auto px-4 py-10">Loading…</div>;
  const spent = w.sanctioned_amount ? Math.min(100, ((w.expenditure ?? 0) / w.sanctioned_amount) * 100) : 0;
  const steps = [["Sanctioned", w.sanction_date], ["Work started", w.start_date], ["Expected completion", w.expected_completion_date], ["Completed", w.actual_completion_date]];
  return (<div className="max-w-[1300px] mx-auto px-4 py-8">
    <div className="text-xs text-slate-500 mb-2">Home › <Link to="/works" className="underline">Works explorer</Link> › <b className="text-navy-900">{w.work_id}</b></div>
    <div className="flex flex-wrap items-center gap-3"><h1>{w.name}</h1><span className={`badge ${STATUS_STYLE[w.status]}`}>{w.status}</span><button className="btn-ghost ml-auto print:hidden" onClick={() => window.print()}>Print this page</button></div>
    <p className="text-slate-700 mt-1">{w.description}</p>
    <div className="grid lg:grid-cols-3 gap-6 mt-6">
      <div className="lg:col-span-1"><figure><img src={illustration(w.category, 600)} alt={`Illustration of a ${w.category} work`} className="w-full border border-rule" /><figcaption className="text-xs text-slate-500 mt-1">Representative illustration for this type of work — not a photograph of this work.</figcaption></figure>
        <div className="card mt-4"><h2>Location</h2><Fact k="State" v={w.state} /><Fact k="District" v={w.district} /><Fact k="Block" v={w.block} /><Fact k="Ward" v={w.ward} /></div></div>
      <div className="lg:col-span-2 space-y-5">
        <div className="card"><h2>Money</h2><div className="grid sm:grid-cols-2 gap-4"><div><div className="text-xs uppercase tracking-wider text-slate-500 font-semibold">Amount sanctioned</div><div className="num text-3xl text-navy-900">{crore(w.sanctioned_amount)}</div></div>
          <div><div className="text-xs uppercase tracking-wider text-slate-500 font-semibold">Expenditure reported</div><div className="num text-3xl text-navy-900">{crore(w.expenditure)}</div></div></div>
          <div className="mt-3"><div className="flex justify-between text-sm"><span>Spent so far</span><span className="num">{Math.round(spent)}% of sanction</span></div><div className="h-3 bg-slate-200"><div className="h-3 bg-saffron" style={{ width: `${spent}%` }} /></div></div></div>
        <div className="card"><h2>Progress and timeline</h2>
          <div className="flex justify-between text-sm"><span>Physical progress</span><span className="num">{w.progress != null ? Math.round(w.progress) + "%" : "not reported"}</span></div><div className="h-3 bg-slate-200 mb-5"><div className="h-3 bg-navy-800" style={{ width: `${w.progress ?? 0}%` }} /></div>
          <ol className="grid sm:grid-cols-4 gap-3">{steps.map(([l, d]) => (<li key={String(l)} className="border-t-4 pt-2" style={{ borderColor: d ? "#1f7a3d" : "#cfd6df" }}><div className="text-xs uppercase tracking-wider text-slate-500 font-semibold">{l}</div><div className="num">{fmtDate(d as string)}</div></li>))}</ol></div>
        <div className="card"><h2>Scope</h2><Fact k="Type of work" v={w.category} /><Fact k="Quantity" v={w.quantity ? `${w.quantity} ${w.unit ?? ""}` : null} /><Fact k="Work ID" v={<span className="num">{w.work_id}</span>} /></div>
        {w.latitude != null && <div className="card"><h2>Map</h2><WorkMap single height={300} points={[{ id: w.work_id, name: w.name, category: w.category, lat: w.latitude, lng: w.longitude, status: w.status }]} /></div>}
      </div></div>
    <p className="text-xs text-slate-500 mt-6">Data as on {fmtDate(w.data_as_on)}. {w.notice}</p></div>);
}
