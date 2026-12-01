import { useEffect, useState } from "react"; import { api, User } from "../api";
export default function Admin({ user }: { user: User | null }) {
  const [msg, setMsg] = useState(""); const [dq, setDq] = useState<any>(null); const [ev, setEv] = useState<any>(null); const [aud, setAud] = useState<any>(null); const [busy, setBusy] = useState(false);
  const isAdmin = user?.role === "central_admin";
  const refresh = () => { api("/api/data-quality/summary").then(setDq).catch(() => {}); api("/api/audit/verify").then(setAud).catch(() => {}); };
  useEffect(refresh, []);
  const run = async (label: string, fn: () => Promise<any>) => { setBusy(true); setMsg(label + "…"); try { const r = await fn(); setMsg(label + " done: " + JSON.stringify(r).slice(0, 300)); refresh(); } catch (e: any) { setMsg(e.message); } setBusy(false); };
  const upload = (e: React.ChangeEvent<HTMLInputElement>) => { const f = e.target.files?.[0]; if (!f) return; const fd = new FormData(); fd.append("works", f); run("Upload", () => api("/api/datasets/upload", { form: fd })); };
  return (<div className="space-y-4"><h1 >Data, detection &amp; evaluation</h1>
    {isAdmin && <div className="card flex flex-wrap gap-3 items-center"><button className="btn" disabled={busy} onClick={() => run("Load simulated data", () => api("/api/datasets/load-simulated?seed=42", { method: "POST" }))}>Load simulated data (seed 42)</button>
      <label className="btn-ghost cursor-pointer">Upload works CSV/XLSX<input type="file" accept=".csv,.xlsx" className="hidden" onChange={upload} /></label>
      <button className="btn" disabled={busy} onClick={() => run("Detection run", () => api("/api/detection/run", { method: "POST" }))}>Run detection</button></div>}
    {msg && <p className="text-sm bg-slate-100 rounded p-2 break-all">{msg}</p>}
    {dq?.loaded && <div className="card"><h2>Data quality <span className="text-xs text-slate-500">(source: {dq.source}; separate from risk)</span></h2>
      <p className="text-sm">{dq.summary.n_works} works · mean DQ score {dq.summary.mean_dq_score} · {dq.summary.works_with_errors} works with errors needing correction · distribution {JSON.stringify(dq.dq_distribution)}</p>
      <table className="mt-2 w-full max-w-xl data"><thead><tr><th>Rule</th><th>Severity</th><th>Count</th></tr></thead><tbody>{dq.summary.issues_by_rule.map((r: any, i: number) => <tr key={i}><td>{r.rule_code}</td><td>{r.severity}</td><td>{r.count}</td></tr>)}</tbody></table></div>}
    <div className="card"><div className="flex items-center gap-3"><h2>Model evaluation</h2><button className="btn-ghost" onClick={() => api("/api/evaluation/latest").then(setEv).catch((e) => setMsg(e.message))}>Evaluate latest run</button></div>
      {ev && <div className="mt-2 text-sm space-y-2"><p className="font-medium text-amber-800">{ev.label}</p>
        <table className="w-full max-w-2xl data"><thead><tr><th>Engine</th><th>Precision</th><th>Recall</th><th>F1</th><th>FPR</th></tr></thead><tbody>{Object.entries(ev.engines).map(([k, m]: any) => <tr key={k}><td>{k}</td><td>{m.precision}</td><td>{m.recall}</td><td>{m.f1}</td><td>{m.fpr}</td></tr>)}
          <tr className="font-medium"><td>overall (alert rule)</td><td>{ev.overall_alert_rule.precision}</td><td>{ev.overall_alert_rule.recall}</td><td>{ev.overall_alert_rule.f1}</td><td>{ev.overall_alert_rule.fpr}</td></tr></tbody></table>
        <p>Top-K precision: {JSON.stringify(ev.top_k_precision)} · Recall@K: {JSON.stringify(ev.recall_at_k)} · coverage (≥3 engines evaluable): {ev.detection_coverage_3plus_engines}</p>
        <p className="text-xs text-slate-500">Flag rate by scenario (legit/data-error rows should be low): {JSON.stringify(ev.per_scenario_flag_rate)}</p></div>}</div>
    {aud && <div className="card text-sm">Audit chain integrity: <b className={aud.valid ? "text-green-700" : "text-red-700"}>{aud.valid ? "valid" : "BROKEN"}</b> ({aud.checked} entries checked)</div>}
  </div>);
}
