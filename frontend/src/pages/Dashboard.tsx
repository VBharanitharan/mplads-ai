import { useEffect, useState } from "react"; import { Link } from "react-router-dom";
import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, LineChart, Line, CartesianGrid } from "recharts";
import { api, inr, BAND_STYLE } from "../api";
const Stat = ({ l, v }: { l: string; v: string | number }) => <div className="stat"><div className="text-[11px] uppercase tracking-wider text-slate-500 font-semibold">{l}</div><div className="num text-xl font-medium text-navy-900 mt-1">{v}</div></div>;
export default function Dashboard() {
  const [d, setD] = useState<any>(null); const [district, setDistrict] = useState("");
  useEffect(() => { api("/api/dashboard/metrics" + (district ? `?district=${encodeURIComponent(district)}` : "")).then(setD); }, [district]);
  if (!d) return <p>Loading…</p>;
  if (!d.loaded) return <div className="card">No data loaded yet. An administrator can load simulated data from “Data &amp; evaluation”.</div>;
  const risk = Object.entries(d.risk_distribution).map(([k, v]) => ({ name: k, value: v as number }));
  return (<div className="space-y-4">
    <div className="flex items-center gap-3"><h1>Programme Overview</h1><span className="badge bg-white border-slate-400 text-slate-700">data: {d.data_source}</span>
      <select className="input ml-auto" value={district} onChange={(e) => setDistrict(e.target.value)}><option value="">All districts</option>{d.by_district.map((x: any) => <option key={x.name}>{x.name}</option>)}</select></div>
    <div className="grid grid-cols-2 md:grid-cols-6 gap-3">
      <Stat l="Total works" v={d.totals.works} /><Stat l="Sanctioned" v={inr(d.totals.sanctioned)} /><Stat l="Expenditure" v={inr(d.totals.expenditure)} />
      <Stat l="Completed" v={d.totals.completed} /><Stat l="Delayed" v={d.totals.delayed} /><Stat l="Pending investigations" v={d.pending_investigations} /></div>
    <div className="grid md:grid-cols-2 gap-4">
      <div className="card"><h2 className="font-medium mb-2 text-sm">Works by category</h2><ResponsiveContainer height={240}><BarChart data={d.by_category}><XAxis dataKey="name" fontSize={10} interval={0} angle={-30} textAnchor="end" height={60} /><YAxis fontSize={11} /><Tooltip /><Bar dataKey="works" fill="#0b2a4a" /></BarChart></ResponsiveContainer></div>
      <div className="card"><h2 className="font-medium mb-2 text-sm">Review-priority bands (latest run)</h2><ResponsiveContainer height={240}><BarChart data={risk}><XAxis dataKey="name" fontSize={11} /><YAxis fontSize={11} /><Tooltip /><Bar dataKey="value" fill="#d9822b" /></BarChart></ResponsiveContainer>
        <p className="text-xs text-slate-500">Prototype bands, not validated fraud-risk categories. Single-signal alerts can sit in “low” by design; see the queue.</p></div>
      <div className="card"><h2 className="font-medium mb-2 text-sm">Sanctioned amount by district</h2><ResponsiveContainer height={240}><BarChart data={d.by_district}><XAxis dataKey="name" fontSize={10} interval={0} angle={-30} textAnchor="end" height={60} /><YAxis fontSize={11} tickFormatter={(v) => `${(v / 1e7).toFixed(0)}Cr`} /><Tooltip formatter={(v: number) => inr(v)} /><Bar dataKey="sanctioned" fill="#0b2a4a" /></BarChart></ResponsiveContainer></div>
      <div className="card"><h2 className="font-medium mb-2 text-sm">Payments per quarter</h2><ResponsiveContainer height={240}><LineChart data={d.expenditure_trend}><CartesianGrid strokeDasharray="3 3" /><XAxis dataKey="period" fontSize={10} /><YAxis fontSize={11} tickFormatter={(v) => `${(v / 1e7).toFixed(0)}Cr`} /><Tooltip formatter={(v: number) => inr(v)} /><Line dataKey="amount" stroke="#0b2a4a" dot={false} /></LineChart></ResponsiveContainer></div></div>
    <div className="card"><h2 className="font-medium mb-2 text-sm">Highest-priority open cases</h2><table className="w-full data"><thead><tr><th>Work</th><th>District</th><th>Score</th><th>Status</th></tr></thead><tbody>
      {d.high_priority.map((c: any) => <tr key={c.case_id}><td><Link className="text-blue-700 hover:underline" to={`/app/cases/${c.case_id}`}>{c.work_id}</Link> {c.name}</td><td>{c.district}</td>
        <td><span className={`${BAND_STYLE[c.band]} num`}>{c.score}</span></td><td>{c.status.replace(/_/g, " ")}</td></tr>)}</tbody></table></div>
  </div>);
}
