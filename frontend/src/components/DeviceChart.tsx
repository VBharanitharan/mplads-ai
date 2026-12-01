import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, ReferenceLine } from "recharts";
const THR: Record<string, number> = { lit_hours: 4, flow_m3: 1, kwh: 1, water_use_l: 50 };
const LABEL: Record<string, string> = { lit_hours: "Lighting hours per day", flow_m3: "Water flow (m³) per day", kwh: "Electricity use (kWh) per day", water_use_l: "Water use (litres) per day" };
export default function DeviceChart({ d }: { d: any }) {
  const thr = THR[d.metric] ?? 1; const active = d.series.filter((x: any) => x.v >= thr).length;
  return (<div className="border border-rule bg-white p-3">
    <div className="flex flex-wrap items-center gap-2 mb-1"><span className="num font-semibold">{d.device_id}</span><span className="text-slate-600 text-sm">{String(d.type).replace(/_/g, " ")}</span>
      <span className={`badge ${d.status === "active" ? "bg-emerald-50 text-emerald-800 border-emerald-500" : "bg-yellow-50 text-yellow-900 border-yellow-500"}`}>{d.status}</span></div>
    <div className="text-sm text-slate-600 mb-1">{LABEL[d.metric] ?? d.metric} · active on {active} of {d.series.length} reporting days shown (dashed line = activity threshold)</div>
    {d.status_note && <div className="text-xs text-slate-600 mb-1">Registry note: {d.status_note}</div>}
    <ResponsiveContainer height={140}><BarChart data={d.series}><XAxis dataKey="d" hide /><YAxis fontSize={11} width={32} /><Tooltip /><ReferenceLine y={thr} stroke="#d9822b" strokeDasharray="4 3" /><Bar dataKey="v" fill="#1b4a7a" /></BarChart></ResponsiveContainer>
    <div className="text-[11px] text-slate-500">Simulated device and readings.</div></div>);
}
