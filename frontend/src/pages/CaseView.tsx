import { useCallback, useEffect, useState } from "react"; import { useParams } from "react-router-dom";
import { api, inr, BAND_STYLE, ENGINE, LEVEL, LEVEL_CHIP, User } from "../api";
import { Bar } from "../components/Chips"; import PhotoCard from "../components/PhotoCard"; import DeviceChart from "../components/DeviceChart";

const Row = ({ k, v }: { k: string; v: any }) => <div className="flex justify-between gap-3 py-1 border-b border-slate-100"><span className="text-slate-500">{k}</span><span className="text-right font-medium">{v ?? "—"}</span></div>;
const NEXT: Record<string, string> = { pending_assignment: "Assign this case to an officer to begin review.", assigned: "Start the review, then record what you verify.", under_review: "Check the items below, then record the outcome (verified concern, false positive or data error).",
  verification_requested: "Waiting for clarification — return to review when received.", verified_concern: "Escalate or close, giving a reason.", false_positive: "Close the case, or reopen if new information appears.", data_error: "Close the case once the record is corrected.", escalated: "Awaiting higher-level action.", closed: "This case is closed." };

function KeyFigures({ engine, w }: { engine: string; w: any }) {
  const e = w.engines.find((x: any) => x.engine === engine); if (!e) return null; const ev = e.evidence || {};
  if (engine === "cost" && e.comparison_group) { const g = e.comparison_group, mx = Math.max(ev.cost_per_unit, g.median_unit_cost) * 1.05;
    return <div className="mt-3"><Bar label={`Typical similar work (${g.n} compared)`} value={g.median_unit_cost} max={mx} text={`${inr(g.median_unit_cost)} / ${w.work.unit}`} color="bg-slate-500" />
      <Bar label="This work" value={ev.cost_per_unit} max={mx} text={`${inr(ev.cost_per_unit)} / ${w.work.unit}`} color="bg-red-600" /></div>; }
  if (engine === "payment" && ev.paid_ratio != null) return <div className="mt-3"><Bar label="Money paid (share of sanction)" value={ev.paid_ratio} max={1.1} text={`${Math.round(ev.paid_ratio * 100)}%`} color="bg-red-600" />
    <Bar label="Work completed (physical progress)" value={ev.progress} max={1.1} text={`${Math.round(ev.progress * 100)}%`} color="bg-emerald-600" /></div>;
  if (engine === "delay" && ev.planned_days) return <div className="mt-3 grid grid-cols-3 gap-2 text-center">
    {[["Planned duration", `${ev.planned_days} d`], ["Days past due date", `${ev.delay_days} d`], ["Days since last update", `${ev.days_since_update} d`]].map(([l, v]) => <div key={l} className="bg-white border border-rule p-2"><div className="num text-xl font-medium">{v}</div><div className="text-xs text-slate-500">{l}</div></div>)}</div>;
  return null;
}

export default function CaseView({ user }: { user: User | null }) {
  const { id } = useParams(); const [c, setC] = useState<any>(null); const [w, setW] = useState<any>(null); const [users, setUsers] = useState<any[]>([]);
  const [note, setNote] = useState(""); const [status, setStatus] = useState(""); const [reason, setReason] = useState(""); const [assignee, setAssignee] = useState(""); const [msg, setMsg] = useState("");
  const load = useCallback(async () => { const cc = await api(`/api/cases/${id}`); setC(cc); setW(await api(`/api/works/${cc.work_id}`)); api("/api/auth/users").then(setUsers).catch(() => {}); }, [id]);
  useEffect(() => { load().catch((e) => setMsg(e.message)); }, [load]);
  const act = async (fn: () => Promise<any>) => { setMsg(""); try { await fn(); await load(); } catch (e: any) { setMsg(e.message); } };
  if (!c || !w) return <p className="text-lg">{msg || "Loading…"}</p>;
  const s = c.alert_snapshot, wk = w.work, ex: any[] = c.explanations; const strongest = ex[0];
  return (<div className="space-y-5">
    <div className="flex flex-wrap items-center gap-3"><h1>{wk.name}</h1><span className="num text-slate-600">{wk.work_id}</span>
      <span className="badge bg-white border-slate-500 text-slate-800">{c.status.replace(/_/g, " ")}</span></div>
    {msg && <p className="text-red-700 bg-red-50 border border-red-200 px-3 py-2">{msg}</p>}

    <section className="bg-navy-900 text-white p-5 rounded-[3px]">
      <div className="text-xs uppercase tracking-widest text-saffron font-semibold">Summary for the reviewing officer</div>
      <p className="text-xl font-serif mt-1 leading-snug">{ex.length === 0 ? "No specific issue is recorded for this case." : <>This work was flagged for <b>{ex.length} {ex.length === 1 ? "reason" : "reasons"}</b>. The most important: <b>{strongest.title.toLowerCase()}</b>.</>}</p>
      <p className="text-sm text-slate-200 mt-2">These are points to <b>verify</b>, not findings of wrongdoing. Each issue explains what was noticed, what innocent explanations may exist, and what to check. <span className="text-saffron font-semibold">Next step: {NEXT[c.status]}</span></p>
    </section>

    <div className="grid md:grid-cols-3 gap-3">
      <div className="stat"><div className="text-xs uppercase tracking-wider text-slate-500 font-semibold">Review priority</div><div className="flex items-baseline gap-2"><span className="num text-3xl text-navy-900">{s.score}</span><span className={`${BAND_STYLE[s.band]}`}>{s.band}</span></div><div className="text-sm text-slate-600 mt-1">How early to look at this, out of 100. It is <b>not</b> a chance of fraud.</div></div>
      <div className="stat"><div className="text-xs uppercase tracking-wider text-slate-500 font-semibold">Evidence strength</div><div className="num text-3xl text-navy-900">{s.reliability != null ? Math.round(s.reliability * 100) + "%" : "—"}</div><div className="text-sm text-slate-600 mt-1">How well the data behind the flags supports them. Checks covered: {Math.round(s.coverage * 100)}% (vendor analysis not built yet).</div></div>
      <div className="stat"><div className="text-xs uppercase tracking-wider text-slate-500 font-semibold">Data quality</div><div className="num text-3xl text-navy-900">{w.data_quality?.score ?? "—"}<span className="text-base text-slate-500"> / 100</span></div><div className="text-sm text-slate-600 mt-1">{w.dq_issues.length} record notes. Shown separately — poor data never raises the priority.</div></div></div>

    <section><h2 className="!text-xl mb-2">What we found, in plain words</h2>
      <div className="space-y-3">{ex.map((x) => (<div key={x.engine} className={`border border-rule border-l-[6px] p-4 ${LEVEL[x.level]}`}>
        <div className="flex flex-wrap items-center gap-2"><span className={`badge ${LEVEL_CHIP[x.level]}`}>{x.level_label}</span><span className={`badge ${ENGINE[x.engine].chip}`}>{ENGINE[x.engine].label}</span><h3 className="!normal-case !tracking-normal !text-lg !text-ink font-serif">{x.title}</h3></div>
        <p className="mt-2">{x.meaning}</p>
        <ul className="list-disc ml-6 mt-2 space-y-1">{x.found.map((t: string, i: number) => <li key={i}>{t}</li>)}</ul>
        <KeyFigures engine={x.engine} w={w} />
        <div className="grid md:grid-cols-2 gap-3 mt-3 text-sm">
          <div className="bg-white border border-rule p-3"><div className="text-xs font-semibold uppercase tracking-wider text-emerald-800 mb-1">It may be innocent if…</div>{x.innocent}</div>
          <div className="bg-white border border-rule p-3"><div className="text-xs font-semibold uppercase tracking-wider text-navy-700 mb-1">What to check</div>{x.check}</div></div>
      </div>))}</div>
      <details className="mt-3 card"><summary className="cursor-pointer font-semibold">How the priority score was built</summary>
        <div className="mt-3 space-y-2">{Object.entries(s.contributions).filter(([, v]: any) => v.raw > 0).map(([e, v]: any) => <div key={e}><Bar label={`${ENGINE[e]?.label ?? e} signal (strength ${Math.round(v.severity * 100)}%)`} value={v.adjusted} max={v.weight} text={`${v.adjusted} of ${v.weight} points${v.discount_applied ? ` (reduced ${v.discount_applied * 100}% — overlaps another signal)` : ""}`} color="bg-saffron" /></div>)}
          <p className="text-xs text-slate-500">Prototype weights, configurable by the administrator. Overlapping signals are discounted so one problem is not counted twice.</p></div></details>
    </section>

    <section><h2 className="!text-xl mb-2">Photographic evidence <span className="text-sm font-normal text-slate-500">({w.evidence.length} photos)</span></h2>
      <div className="bg-amber-50 border border-amber-300 text-amber-900 text-sm p-3 mb-3">The images below are <b>simulated illustrations</b> drawn for this prototype, not real photographs. Matching uses a picture “fingerprint” (perceptual hash) that also catches edited or re-saved copies. A matching photo is a point to verify — it does not prove completion, quality or wrongdoing.</div>
      {w.evidence.length === 0 ? <div className="card">No evidence records are attached to this work.</div> :
        <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-4">{[...w.evidence].sort((a: any, b: any) => (b.matches.length + +b.far_from_site + +b.before_work_start) - (a.matches.length + +a.far_from_site + +a.before_work_start)).map((p: any) => <PhotoCard key={p.id} p={p} />)}</div>}</section>

    {w.devices?.length > 0 && <section><h2 className="!text-xl mb-2">Sensor readings from monitoring devices <span className="text-sm font-normal text-slate-500">({w.devices.length} {w.devices.length === 1 ? "device" : "devices"})</span></h2>
      <div className="bg-amber-50 border border-amber-300 text-amber-900 text-sm p-3 mb-3">Devices and readings are <b>simulated</b> in this prototype. A quiet device is something to check, not proof of wrongdoing.</div>
      <div className="grid md:grid-cols-2 gap-4">{w.devices.map((d: any) => <DeviceChart key={d.device_id} d={d} />)}</div></section>}

    <div className="grid md:grid-cols-2 gap-4">
      <div className="card"><h2>Work details</h2>
        <Row k="Category" v={wk.category} /><Row k="District / block" v={`${wk.district} / ${wk.block}`} /><Row k="Quantity" v={wk.quantity ? `${wk.quantity} ${wk.unit}` : null} /><Row k="Terrain" v={wk.terrain} />
        <Row k="Sanctioned" v={inr(wk.sanctioned_amount)} /><Row k="Expenditure (reported)" v={inr(wk.expenditure)} /><Row k="Physical progress" v={wk.physical_progress != null ? `${wk.physical_progress}%` : null} />
        <Row k="Sanction date" v={wk.sanction_date} /><Row k="Start → expected finish" v={`${wk.start_date} → ${wk.expected_completion_date}`} /><Row k="Actual completion" v={wk.actual_completion_date} /><Row k="Vendor" v={wk.vendor_id} />
        <Row k="Location" v={wk.latitude ? `${wk.latitude.toFixed(4)}, ${wk.longitude.toFixed(4)}` : null} /></div>
      <div className="card"><h2>Record problems (data quality)</h2>{w.dq_issues.length === 0 ? <p>No problems found in the record.</p> : <ul className="space-y-1">{w.dq_issues.map((i: any, k: number) => <li key={k}><span className="badge bg-white border-slate-400 text-slate-700 mr-2">{i.severity}</span>{i.message}</li>)}</ul>}
        <p className="text-xs text-slate-500 mt-3">These are problems with the data entry itself. They are never counted as risk.</p></div></div>

    {w.peers.length > 0 && <div className="card"><h2>Similar works used for the cost comparison</h2>
      {w.engines.filter((e: any) => e.engine === "cost" && e.comparison_group).map((e: any) => <p key="g" className="text-slate-600 mb-2">Compared with {e.comparison_group.n} works with the same {e.comparison_group.by.join(", ")} ({e.comparison_group.key.join(" / ")}).</p>)}
      <table className="w-full data"><thead><tr><th>Work</th><th>District</th><th>Cost per {wk.unit}</th></tr></thead><tbody>{w.peers.map((p: any) => <tr key={p.work_id}><td><span className="num">{p.work_id}</span> {p.name}</td><td>{p.district}</td><td className="num">{inr(p.cost_per_unit)}</td></tr>)}</tbody></table></div>}

    {Object.keys(w.duplicate_partners).length > 0 && <div className="card"><h2>Overlap comparison with similar works</h2><div className="overflow-x-auto"><table className="w-full data"><thead><tr><th></th><th>This work</th>{Object.values(w.duplicate_partners).map((p: any) => <th key={p.work_id}>{p.work_id}</th>)}</tr></thead><tbody>
      {[["Name", "name"], ["Description", "description"], ["Category", "category"], ["Sanctioned", "sanctioned_amount"], ["Quantity", "quantity"], ["Sanction date", "sanction_date"]].map(([l, k]) => <tr key={k}><td className="text-slate-500">{l}</td>
        <td>{k === "sanctioned_amount" ? inr(wk[k]) : String(wk[k] ?? "—")}</td>{Object.values(w.duplicate_partners).map((p: any) => <td key={p.work_id}>{k === "sanctioned_amount" ? inr(p[k]) : String(p[k] ?? "—")}</td>)}</tr>)}</tbody></table></div>
      {w.engines.filter((e: any) => e.engine === "duplicate").flatMap((e: any) => e.evidence.pairs || []).map((p: any, i: number) => <p key={i} className="text-sm text-slate-600 mt-2"><span className="num">{p.pair.join(" ↔ ")}</span>: overall similarity {Math.round(p.score * 100)}% (wording {Math.round(p.indicators.text * 100)}%, place {Math.round(p.indicators.geo * 100)}%, cost {Math.round(p.indicators.cost * 100)}%, timing {p.indicators.time != null ? Math.round(p.indicators.time * 100) + "%" : "n/a"}), {p.distance_km} km apart.</p>)}
      <p className="text-sm text-slate-500 mt-1">Similarity is for human comparison only. Documented phases, repeat requirements or follow-on works can look alike.</p></div>}

    <div className="card"><h2>Payments and progress</h2><table className="w-full data"><thead><tr><th>Date</th><th>Amount</th><th>Type</th><th>Remarks</th></tr></thead><tbody>{w.payments.map((p: any, i: number) => <tr key={i}><td className="num">{p.paid_on}</td><td className="num">{inr(p.amount)}</td><td>{p.type}</td><td>{p.remarks}</td></tr>)}</tbody></table>
      <p className="text-sm text-slate-600 mt-2">Progress updates: {w.progress.map((p: any) => `${p.on}: ${p.pct}%`).join(" · ") || "none"}</p></div>

    <div className="card"><h2>Case handling</h2>
      {c.can_modify ? <div className="grid md:grid-cols-3 gap-4">
        <div className="space-y-2"><label className="text-sm font-semibold">1. Assign to</label><select className="input w-full" value={assignee} onChange={(e) => setAssignee(e.target.value)}><option value="">Select officer</option>{users.map((u) => <option key={u.id} value={u.id}>{u.name}</option>)}</select>
          <button className="btn" disabled={!assignee} onClick={() => act(() => api(`/api/cases/${id}/assign`, { body: { user_id: Number(assignee) } }))}>Assign</button></div>
        <div className="space-y-2"><label className="text-sm font-semibold">2. Record the outcome / change status</label><select className="input w-full" value={status} onChange={(e) => setStatus(e.target.value)}><option value="">Select status</option>{c.allowed_transitions.map((t: string) => <option key={t} value={t}>{t.replace(/_/g, " ")}</option>)}</select>
          <input className="input w-full" placeholder="Reason (required for outcomes)" value={reason} onChange={(e) => setReason(e.target.value)} />
          <button className="btn" disabled={!status} onClick={() => act(async () => { await api(`/api/cases/${id}/status`, { body: { status, note: reason || null } }); setStatus(""); setReason(""); })}>Update status</button>
          {status === "verified_concern" && <p className="text-xs text-slate-600">A verified concern is not a formal legal finding of fraud.</p>}</div>
        <div className="space-y-2"><label className="text-sm font-semibold">3. Add a note</label><textarea className="input w-full" rows={3} value={note} onChange={(e) => setNote(e.target.value)} />
          <button className="btn" disabled={!note.trim()} onClick={() => act(async () => { await api(`/api/cases/${id}/notes`, { body: { body: note } }); setNote(""); })}>Add note</button></div></div>
        : <p className="text-slate-600">You have read-only access to this case.</p>}
      <h3 className="mt-5 mb-1">Notes</h3>{c.notes.length === 0 && <p className="text-slate-500 text-sm">No notes yet.</p>}{c.notes.map((n: any) => <p key={n.id} className="border-t py-2"><b>{n.author}</b> <span className="text-xs text-slate-500">{n.created_at?.slice(0, 16)}</span><br />{n.body}</p>)}
      <h3 className="mt-5 mb-1">Audit trail (tamper-evident)</h3><ul className="text-sm text-slate-700 space-y-0.5">{c.history.map((h: any, i: number) => <li key={i}><span className="num text-xs">{h.ts.slice(0, 19).replace("T", " ")}</span> · {h.actor} · <b>{h.action.replace(/_/g, " ")}</b> {h.payload?.to ? `→ ${h.payload.to.replace(/_/g, " ")}` : ""}</li>)}</ul></div>
  </div>);
}
