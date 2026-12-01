import { ENGINE } from "../api";
export const EngineChips = ({ engines }: { engines: string[] }) => <div className="flex flex-wrap gap-1">{engines.map((e) => <span key={e} className={`badge ${ENGINE[e]?.chip}`}>{ENGINE[e]?.label ?? e}</span>)}</div>;
export const Bar = ({ label, value, max, color = "bg-navy-900", text }: { label: string; value: number; max: number; color?: string; text: string }) => (
  <div className="mb-2"><div className="flex justify-between text-sm"><span>{label}</span><span className="num font-medium">{text}</span></div>
    <div className="h-3 bg-slate-200 rounded-sm"><div className={`h-3 rounded-sm ${color}`} style={{ width: `${Math.min(100, (value / max) * 100)}%` }} /></div></div>);
