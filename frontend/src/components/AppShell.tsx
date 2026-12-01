import { useEffect, useState } from "react"; import { NavLink, Navigate, Outlet, useLocation } from "react-router-dom"; import { api, hasToken, setToken, User } from "../api"; import { Seal, Tricolour, Disclaimer } from "./Brand";
const ROLE: Record<string, string> = { central_admin: "Central Administrator", district_officer: "District Officer", auditor: "Auditor" };
const CRUMB: Record<string, string> = { "": "Dashboard", queue: "Investigation Queue", cases: "Case Review", evidence: "Evidence Review", iot: "Asset Monitoring", admin: "Data & Evaluation" };
export default function AppShell() {
  const [user, setUser] = useState<User | null>(null); const loc = useLocation();
  useEffect(() => { if (hasToken()) api<User>("/api/auth/me").then(setUser).catch(() => {}); }, []);
  if (!hasToken()) return <Navigate to="/login" replace />;
  const tab = ({ isActive }: { isActive: boolean }) => `px-5 py-2.5 text-sm font-semibold border-b-[3px] ${isActive ? "border-saffron text-white bg-navy-800" : "border-transparent text-slate-200 hover:bg-navy-800"}`;
  const crumb = CRUMB[loc.pathname.split("/")[2] ?? ""] ?? "";
  return (<div className="min-h-screen flex flex-col"><Tricolour />
    <div className="bg-navy-950 text-slate-300 text-[11px]"><div className="max-w-[1500px] mx-auto px-4 py-1 flex flex-wrap justify-between gap-2"><span>Officer system · Prototype · Simulated data</span>
      <span className="flex items-center gap-2"><span className="mr-2">Text size</span>{[["A−", 16], ["A", 18], ["A+", 21]].map(([l, px]) => <button key={String(l)} className="border border-slate-500 px-2 rounded-sm hover:bg-white/10" onClick={() => { document.documentElement.style.fontSize = px + "px"; localStorage.setItem("fs", String(px)); }}>{l}</button>)}</span>
      <span>{user ? `${user.name} · ${ROLE[user.role] ?? user.role}${user.district ? " · " + user.district : ""}` : ""} · <NavLink className="underline" to="/">Public portal</NavLink> · <button className="underline" onClick={() => { setToken(null); location.href = "/"; }}>Sign out</button></span></div></div>
    <header className="bg-white border-b border-rule"><div className="max-w-[1500px] mx-auto px-4 py-3 flex items-center gap-4"><Seal />
      <div><div className="font-serif text-xl font-semibold text-navy-900 leading-tight">MPLADS Monitoring &amp; Investigation Support System</div><div className="text-xs text-slate-600 tracking-wide">Anomaly detection, evidence review and case management for authorised officers</div></div></div></header>
    <nav className="bg-navy-900"><div className="max-w-[1500px] mx-auto px-4 flex flex-wrap">
      <NavLink to="/app" end className={tab}>Dashboard</NavLink><NavLink to="/app/queue" className={tab}>Investigation Queue</NavLink><NavLink to="/app/evidence" className={tab}>Evidence Review</NavLink><NavLink to="/app/iot" className={tab}>Asset Monitoring</NavLink>
      {user && ["central_admin", "auditor"].includes(user.role) && <NavLink to="/app/admin" className={tab}>Data &amp; Evaluation</NavLink>}</div></nav>
    <div className="bg-amber-50 border-b border-amber-200 text-amber-900 text-xs"><div className="max-w-[1500px] mx-auto px-4 py-1.5"><Disclaimer /></div></div>
    <main className="max-w-[1500px] w-full mx-auto p-4 flex-1"><div className="text-xs text-slate-500 mb-3">Home › <span className="text-navy-900 font-semibold">{crumb}</span></div><Outlet context={{ user }} /></main>
    <footer className="bg-navy-950 text-slate-400 text-[11px]"><Tricolour /><div className="max-w-[1500px] mx-auto px-4 py-3">Decision-support only: AI detects anomalies, the system presents evidence, authorised officers verify, decisions are audited. A “verified concern” is not a legal finding.</div></footer></div>);
}
