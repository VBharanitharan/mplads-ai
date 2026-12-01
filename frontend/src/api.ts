export type User = { id: number; name: string; email: string; role: string; district: string | null };
let token: string | null = localStorage.getItem("token");
export const setToken = (t: string | null) => { token = t; t ? localStorage.setItem("token", t) : localStorage.removeItem("token"); };
export const hasToken = () => !!token;

export async function api<T = any>(path: string, opts: { method?: string; body?: any; form?: FormData } = {}): Promise<T> {
  const headers: Record<string, string> = {};
  if (token) headers.Authorization = `Bearer ${token}`;
  if (opts.body) headers["Content-Type"] = "application/json";
  const r = await fetch(path, { method: opts.method || (opts.body || opts.form ? "POST" : "GET"), headers, body: opts.form ?? (opts.body ? JSON.stringify(opts.body) : undefined) });
  if (r.status === 401) { setToken(null); if (!path.includes("/auth/login")) location.href = "/login"; }
  const data = await r.json().catch(() => ({}));
  if (!r.ok) throw new Error(typeof data.detail === "string" ? data.detail : JSON.stringify(data.detail ?? data));
  return data;
}
/** <img> tags cannot send the Authorization header, so images are fetched as blobs. */
export async function blobUrl(path: string): Promise<string> {
  const r = await fetch(path, { headers: token ? { Authorization: `Bearer ${token}` } : {} });
  if (!r.ok) throw new Error("image unavailable");
  return URL.createObjectURL(await r.blob());
}
export const inr = (n: number | null | undefined) => n == null ? "—" : "₹" + Math.round(n).toLocaleString("en-IN");
export const BAND_STYLE: Record<string, string> = { low: "badge bg-slate-100 text-slate-700 border-slate-300", medium: "badge bg-yellow-50 text-yellow-900 border-yellow-400", high: "badge bg-orange-50 text-orange-900 border-orange-500", critical: "badge bg-red-50 text-red-800 border-red-600" };
export const ENGINE: Record<string, { label: string; chip: string }> = {
  cost: { label: "Cost", chip: "bg-amber-50 text-amber-900 border-amber-400" }, duplicate: { label: "Overlap", chip: "bg-purple-50 text-purple-900 border-purple-400" },
  payment: { label: "Payment", chip: "bg-rose-50 text-rose-900 border-rose-400" }, delay: { label: "Delay", chip: "bg-sky-50 text-sky-900 border-sky-400" },
  iot: { label: "Sensor", chip: "bg-teal-50 text-teal-900 border-teal-500" }, evidence: { label: "Photos", chip: "bg-emerald-50 text-emerald-900 border-emerald-500" }, vendor: { label: "Vendor", chip: "bg-slate-50 text-slate-800 border-slate-400" } };
export const LEVEL: Record<string, string> = { strong: "border-l-red-600 bg-red-50/40", moderate: "border-l-orange-500 bg-orange-50/40", mild: "border-l-yellow-500 bg-yellow-50/40" };
export const LEVEL_CHIP: Record<string, string> = { strong: "bg-red-600 text-white border-red-700", moderate: "bg-orange-500 text-white border-orange-600", mild: "bg-yellow-400 text-slate-900 border-yellow-500" };
