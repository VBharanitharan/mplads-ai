import { Routes, Route, Navigate, useNavigate, Outlet, useOutletContext } from "react-router-dom";
import PublicLayout from "./components/PublicLayout"; import AppShell from "./components/AppShell"; import { User } from "./api";
import Home from "./pages/public/Home"; import Works from "./pages/public/Works"; import WorkPublic from "./pages/public/WorkPublic"; import About from "./pages/public/About"; import Statistics from "./pages/public/Statistics";
import Login from "./pages/Login"; import Dashboard from "./pages/Dashboard"; import Queue from "./pages/Queue"; import CaseView from "./pages/CaseView"; import Admin from "./pages/Admin"; import EvidenceReview from "./pages/EvidenceReview"; import IoT from "./pages/IoT";

const CaseRoute = () => { const { user } = useOutletContext<{ user: User | null }>(); return <CaseView user={user} />; };
const AdminRoute = () => { const { user } = useOutletContext<{ user: User | null }>(); return <Admin user={user} />; };

export default function App() {
  const nav = useNavigate();
  return (<Routes>
    <Route element={<PublicLayout />}>
      <Route path="/" element={<Home />} /><Route path="/about" element={<About />} /><Route path="/works" element={<Works />} /><Route path="/works/:id" element={<WorkPublic />} /><Route path="/statistics" element={<Statistics />} />
    </Route>
    <Route path="/login" element={<Login onLogin={() => nav("/app")} />} />
    <Route path="/app" element={<AppShell />}>
      <Route index element={<Dashboard />} /><Route path="queue" element={<Queue />} /><Route path="cases/:id" element={<CaseRoute />} /><Route path="evidence" element={<EvidenceReview />} /><Route path="iot" element={<IoT />} /><Route path="admin" element={<AdminRoute />} />
    </Route>
    <Route path="*" element={<Navigate to="/" />} />
  </Routes>);
}
