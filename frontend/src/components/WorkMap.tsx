import { MapContainer, TileLayer, CircleMarker, Popup } from "react-leaflet"; import { Link } from "react-router-dom"; import "leaflet/dist/leaflet.css";
import { STATUS_COLOR } from "./format";
export type Pt = { id: string; name: string; category: string; lat: number; lng: number; status: string };
export default function WorkMap({ points, height = 520, single = false }: { points: Pt[]; height?: number; single?: boolean }) {
  if (!points.length) return <div className="grid place-items-center bg-slate-100 text-slate-600 border border-rule" style={{ height }}>No mapped works for this selection.</div>;
  const lats = points.map((p) => p.lat), lngs = points.map((p) => p.lng);
  const bounds: [[number, number], [number, number]] = [[Math.min(...lats) - 0.02, Math.min(...lngs) - 0.02], [Math.max(...lats) + 0.02, Math.max(...lngs) + 0.02]];
  return (<div>
    <MapContainer bounds={bounds} style={{ height, width: "100%" }} preferCanvas scrollWheelZoom={!single} aria-label="Map of works">
      <TileLayer attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors' url="https://tile.openstreetmap.org/{z}/{x}/{y}.png" />
      {points.map((p) => (<CircleMarker key={p.id} center={[p.lat, p.lng]} radius={single ? 9 : 5} pathOptions={{ color: "#ffffff", weight: 1, fillColor: STATUS_COLOR[p.status] ?? "#1b4a7a", fillOpacity: 0.9 }}>
        <Popup><div className="text-sm"><b>{p.name}</b><br />{p.category} · {p.status}<br />{!single && <Link to={`/works/${p.id}`} className="text-navy-700 underline">View details</Link>}</div></Popup></CircleMarker>))}
    </MapContainer>
    <div className="flex gap-4 text-xs text-slate-600 mt-2">{Object.entries(STATUS_COLOR).map(([k, c]) => <span key={k} className="flex items-center gap-1"><span className="inline-block w-3 h-3 rounded-full" style={{ background: c }} />{k}</span>)}<span className="ml-auto">Locations are approximate (rounded).</span></div></div>);
}
