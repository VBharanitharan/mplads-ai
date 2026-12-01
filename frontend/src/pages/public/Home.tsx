import { useEffect, useState } from "react"; import { Link, useNavigate } from "react-router-dom";
import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer } from "recharts"; import { api } from "../../api"; import { crore, fmtDate, illustration, STATUS_STYLE } from "../../components/format";

const STEPS = [["1", "Recommendation", "A work is recommended for a local area need such as a road, school, water supply or health facility."], ["2", "Sanction", "The recommended work is examined and a sanction is issued with an amount and timeline."],
  ["3", "Execution", "The implementing agency carries out the work and records physical progress."], ["4", "Payment & monitoring", "Payments are made against progress and the work is monitored until completion."]];

export default function Home() {
  const [s, setS] = useState<any>(null); const [q, setQ] = useState(""); const [cat, setCat] = useState(""); const nav = useNavigate();
  useEffect(() => { api("/api/public/summary").then(setS).catch(() => {}); }, []);
  const go = () => nav(`/works?${new URLSearchParams({ ...(q ? { q } : {}), ...(cat ? { category: cat } : {}) })}`);
  const t = s?.totals;
  return (<div>
    <section className="bg-navy-900 text-white"><div className="max-w-[1300px] mx-auto px-4 pt-12 pb-24 grid lg:grid-cols-2 gap-10 items-center">
      <div><div className="text-xs uppercase tracking-[0.2em] text-saffron font-semibold">Public information</div>
        <h1 className="!text-white !text-4xl md:!text-5xl mt-2 leading-tight">See how local area development works are progressing</h1>
        <p className="mt-4 text-slate-200 text-lg max-w-xl">Search works by place and type, see what was sanctioned, how much has been spent, and whether each work is complete.</p>
        <form role="search" className="mt-6 bg-white p-2 flex flex-wrap gap-2 rounded-[3px]" onSubmit={(e) => { e.preventDefault(); go(); }}>
          <input aria-label="Search works" className="input flex-1 min-w-[200px] !border-0 text-ink" placeholder="Search by work name or ID" value={q} onChange={(e) => setQ(e.target.value)} />
          <select aria-label="Type of work" className="input !border-0 text-ink" value={cat} onChange={(e) => setCat(e.target.value)}><option value="">All types of work</option>{s?.by_category.map((c: any) => <option key={c.name}>{c.name}</option>)}</select>
          <button className="btn !bg-saffron !border-saffron !text-navy-950">Search works</button></form>
        <div className="mt-4 text-sm text-slate-300 flex gap-4"><Link className="underline" to="/works?view=map">Browse on the map</Link><Link className="underline" to="/statistics">View statistics</Link></div></div>
      <div className="hidden lg:grid grid-cols-2 gap-3">{["Road", "School", "Drinking Water", "Street Light"].map((c, i) => (
        <figure key={c} className={i % 2 ? "mt-6" : ""}><img src={illustration(c, 360)} alt={`Illustration of a ${c.toLowerCase()} work`} className="w-full border-4 border-white/90 shadow-lg" /><figcaption className="text-[11px] text-slate-300 mt-1">{c} · illustration</figcaption></figure>))}</div></div></section>

    <section className="max-w-[1300px] mx-auto px-4 -mt-14"><div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
      {[["Works recorded", t?.works?.toLocaleString("en-IN")], ["Amount sanctioned", crore(t?.sanctioned)], ["Expenditure reported", crore(t?.expenditure)], ["Works completed", t ? `${Math.round((t.completed / t.works) * 100)}%` : "—"]].map(([l, v]) => (
        <div key={l} className="stat !p-5 shadow-md"><div className="text-xs uppercase tracking-wider text-slate-500 font-semibold">{l}</div><div className="num text-3xl text-navy-900 mt-1">{v ?? "—"}</div></div>))}</div></section>

    <section className="max-w-[1300px] mx-auto px-4 py-14"><h2 className="!text-2xl">Browse by type of work</h2><p className="text-slate-600 mb-5">Select a type to see all works of that kind.</p>
      <div className="grid sm:grid-cols-2 lg:grid-cols-5 gap-4">{s?.by_category.map((c: any) => (<Link key={c.name} to={`/works?category=${encodeURIComponent(c.name)}`} className="card !p-0 overflow-hidden hover:shadow-lg focus:ring-2 focus:ring-navy-700">
        <img src={illustration(c.name, 360)} alt="" className="w-full h-28 object-cover" /><div className="p-3"><div className="font-semibold text-navy-900">{c.name}</div><div className="text-sm text-slate-600"><span className="num">{c.works}</span> works · {crore(c.sanctioned)}</div></div></Link>))}</div></section>

    <section className="bg-white border-y border-rule"><div className="max-w-[1300px] mx-auto px-4 py-14"><h2 className="!text-2xl">How a work progresses</h2>
      <div className="grid md:grid-cols-4 gap-4 mt-5">{STEPS.map(([n, h, d]) => (<div key={n} className="border border-rule p-4 bg-paper"><div className="w-10 h-10 rounded-full bg-saffron text-white grid place-items-center font-bold text-lg">{n}</div><div className="font-serif text-lg font-semibold text-navy-900 mt-3">{h}</div><p className="text-sm text-slate-700 mt-1">{d}</p></div>))}</div></div></section>

    <section className="max-w-[1300px] mx-auto px-4 py-14 grid lg:grid-cols-5 gap-8">
      <div className="lg:col-span-3"><div className="flex items-baseline justify-between"><h2 className="!text-2xl">Recently completed works</h2><Link to="/works?status=Completed" className="text-navy-700 underline text-sm">All completed works</Link></div>
        <div className="overflow-x-auto mt-3 border border-rule bg-white"><table className="w-full data"><thead><tr><th>Work</th><th>District</th><th>Sanctioned</th><th>Completed</th></tr></thead><tbody>
          {s?.recently_completed.map((w: any) => (<tr key={w.work_id}><td><Link className="text-navy-700 underline" to={`/works/${w.work_id}`}>{w.name}</Link><div className="text-xs text-slate-500 num">{w.work_id}</div></td><td>{w.district}</td><td className="num">{crore(w.sanctioned_amount)}</td><td>{fmtDate(w.actual_completion_date)}</td></tr>))}</tbody></table></div></div>
      <div className="lg:col-span-2"><h2 className="!text-2xl">Works by district</h2><div className="card mt-3"><ResponsiveContainer height={300}><BarChart data={s?.by_district} layout="vertical" margin={{ left: 20 }}><XAxis type="number" fontSize={11} /><YAxis type="category" dataKey="name" fontSize={11} width={95} /><Tooltip /><Bar dataKey="works" fill="#0b2a4a" /></BarChart></ResponsiveContainer></div></div></section>

    <section className="bg-navy-800 text-white"><div className="max-w-[1300px] mx-auto px-4 py-10 flex flex-wrap items-center gap-4"><div className="flex-1 min-w-[260px]"><div className="font-serif text-2xl">Are you an authorised officer?</div><p className="text-slate-200 text-sm">Sign in to the monitoring and investigation support system.</p></div><Link to="/login" className="btn !bg-saffron !border-saffron !text-navy-950">Officer login</Link></div></section>
  </div>);
}
