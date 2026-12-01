import { useState } from "react"; import { api, setToken, User } from "../api"; import { Seal, Tricolour, Disclaimer } from "../components/Brand";
export default function Login({ onLogin }: { onLogin: (u: User) => void }) {
  const [email, setEmail] = useState("admin@mplads.test"); const [password, setPassword] = useState(""); const [err, setErr] = useState("");
  const submit = async () => { try { const r = await api("/api/auth/login", { body: { email, password } }); setToken(r.token); onLogin(r.user); } catch (e: any) { setErr(e.message); } };
  return (
    <div className="min-h-screen flex flex-col"><Tricolour />
      <div className="flex-1 grid md:grid-cols-2">
        <section className="bg-navy-900 text-white p-10 flex flex-col justify-center"><Seal size={72} /><a href="/" className="text-saffron text-sm underline mt-3 inline-block">← Public portal</a>
          <h1 className="!text-white text-3xl mt-5 leading-snug">MPLADS Monitoring &amp; Investigation Support System</h1>
          <p className="mt-3 text-slate-300 max-w-md text-sm leading-relaxed">An analytical aid for authorised officers: it highlights unusual patterns in works, payments and progress records, shows the supporting evidence, and records every verification decision.</p>
          <ul className="mt-6 text-sm text-slate-200 space-y-1 list-disc ml-5"><li>Explainable review-priority scoring</li><li>Human verification at every step</li><li>Tamper-evident audit trail</li></ul></section>
        <section className="bg-paper p-10 grid place-items-center"><div className="w-full max-w-sm bg-white border border-rule border-t-[3px] border-t-saffron p-6 space-y-4">
          <h2 className="!text-lg">Officer sign-in</h2>
          <div><label className="block text-xs font-semibold text-slate-600 mb-1">Official e-mail</label><input className="input w-full" value={email} onChange={(e) => setEmail(e.target.value)} /></div>
          <div><label className="block text-xs font-semibold text-slate-600 mb-1">Password</label><input className="input w-full" type="password" value={password} onChange={(e) => setPassword(e.target.value)} onKeyDown={(e) => e.key === "Enter" && submit()} /></div>
          {err && <p className="text-sm text-red-700 bg-red-50 border border-red-200 px-2 py-1">{err}</p>}
          <button className="btn w-full" onClick={submit}>Sign in</button>
          <p className="text-[11px] text-slate-500 border-t border-rule pt-3"><Disclaimer /> Demo accounts: admin@ · auditor@ · officer.chennai@mplads.test</p></div></section></div></div>);
}
