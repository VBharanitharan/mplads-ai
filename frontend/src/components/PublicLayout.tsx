import { useEffect, useState } from "react"; import { Link, NavLink, Outlet } from "react-router-dom"; import { api } from "../api"; import { Seal, Tricolour } from "./Brand"; import { fmtDate } from "./format";
export default function PublicLayout() {
  const [asOn, setAsOn] = useState<string>("");
  useEffect(() => { api("/api/public/summary").then((s) => setAsOn(s.data_as_on)).catch(() => {}); }, []);
  const tab = ({ isActive }: { isActive: boolean }) => `px-4 py-3 text-[15px] font-semibold border-b-[3px] ${isActive ? "border-saffron bg-navy-800 text-white" : "border-transparent text-slate-100 hover:bg-navy-800"}`;
  const size = (px: number) => { document.documentElement.style.fontSize = px + "px"; localStorage.setItem("fs", String(px)); };
  return (<div className="min-h-screen flex flex-col">
    <a href="#main" className="sr-only focus:not-sr-only focus:absolute focus:z-50 focus:bg-white focus:p-3 focus:text-navy-900">Skip to main content</a>
    <Tricolour />
    <div className="bg-navy-950 text-slate-300 text-xs"><div className="max-w-[1300px] mx-auto px-4 py-1.5 flex flex-wrap items-center gap-x-4 gap-y-1">
      <span>Prototype demonstration · simulated data</span><span className="ml-auto flex items-center gap-2">Text size {[["A−", 16], ["A", 18], ["A+", 21]].map(([l, px]) => <button key={String(l)} aria-label={`Text size ${l}`} className="border border-slate-500 px-2 rounded-sm hover:bg-white/10" onClick={() => size(Number(px))}>{l}</button>)}</span>
      <Link to="/login" className="underline">Officer login</Link></div></div>
    <header className="bg-white border-b border-rule"><div className="max-w-[1300px] mx-auto px-4 py-4 flex items-center gap-4"><Link to="/" aria-label="Home"><Seal size={56} /></Link>
      <div><div className="text-xs uppercase tracking-[0.18em] text-saffron font-semibold">Works Transparency Portal · Prototype</div>
        <div className="font-serif text-2xl font-semibold text-navy-900 leading-tight">Members of Parliament Local Area Development Scheme</div></div>
      <div className="ml-auto hidden md:block text-right text-xs text-slate-600">Data as on<br /><b className="text-navy-900 text-sm">{fmtDate(asOn)}</b></div></div></header>
    <nav className="bg-navy-900" aria-label="Main"><div className="max-w-[1300px] mx-auto px-4 flex flex-wrap">
      <NavLink to="/" end className={tab}>Home</NavLink><NavLink to="/about" className={tab}>About the scheme</NavLink><NavLink to="/works" className={tab}>Works explorer</NavLink>
      <NavLink to="/statistics" className={tab}>Statistics</NavLink><Link to="/works?view=map" className="px-4 py-3 text-[15px] font-semibold text-slate-100 hover:bg-navy-800">Map</Link>
      <Link to="/login" className="ml-auto px-4 py-3 text-[15px] font-semibold text-saffron hover:bg-navy-800">Officer login →</Link></div></nav>
    <div className="bg-amber-50 border-b border-amber-200 text-amber-900 text-sm"><div className="max-w-[1300px] mx-auto px-4 py-2">This is a <b>prototype demonstration with simulated data</b>. It is not the official MPLADS website or a Government of India service.</div></div>
    <main id="main" className="flex-1"><Outlet /></main>
    <footer className="bg-navy-950 text-slate-300 text-sm"><Tricolour />
      <div className="max-w-[1300px] mx-auto px-4 py-8 grid md:grid-cols-3 gap-8">
        <div><h3 className="!text-saffron mb-2">About this portal</h3><p>Shows publicly disclosable information about works: location, category, sanctioned amount, expenditure and status. Internal review information is never shown here.</p></div>
        <div><h3 className="!text-saffron mb-2">Explore</h3><ul className="space-y-1"><li><Link className="hover:underline" to="/works">Search works</Link></li><li><Link className="hover:underline" to="/works?view=map">Map of works</Link></li><li><Link className="hover:underline" to="/statistics">Statistics</Link></li><li><Link className="hover:underline" to="/about">About the scheme</Link></li></ul></div>
        <div><h3 className="!text-saffron mb-2">For authorised officers</h3><p className="mb-2">Monitoring and investigation support system.</p><Link to="/login" className="btn-ghost !text-white !border-slate-400 hover:!bg-white/10">Officer login</Link></div></div>
      <div className="border-t border-white/10 text-xs text-slate-400"><div className="max-w-[1300px] mx-auto px-4 py-3">Prototype on simulated data · Not an official portal · Map data © OpenStreetMap contributors · Illustrations are drawn representations, not photographs.</div></div></footer></div>);
}
