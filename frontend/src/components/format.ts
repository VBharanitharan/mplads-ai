export const crore = (n: number | null | undefined) => n == null ? "—" : "₹" + (n / 1e7).toLocaleString("en-IN", { maximumFractionDigits: 2 }) + " Cr";
export const fmtDate = (d: string | null | undefined) => d ? new Date(d).toLocaleDateString("en-IN", { day: "2-digit", month: "short", year: "numeric" }) : "—";
export const STATUS_STYLE: Record<string, string> = { "Completed": "bg-emerald-50 text-emerald-900 border-emerald-500", "In progress": "bg-sky-50 text-sky-900 border-sky-500", "Not started": "bg-slate-100 text-slate-700 border-slate-400" };
export const STATUS_COLOR: Record<string, string> = { "Completed": "#1f7a3d", "In progress": "#1b4a7a", "Not started": "#6b7785" };
export const illustration = (category: string, w = 480) => `/api/public/illustration/${encodeURIComponent(category)}?width=${w}`;
