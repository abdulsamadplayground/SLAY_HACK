import { Routes, Route } from "react-router-dom";
import AppShell from "./components/AppShell.tsx";
import IntakePage from "./pages/IntakePage.tsx";
import ReportPage from "./pages/ReportPage.tsx";
import PassportPage from "./pages/PassportPage.tsx";

export default function App() {
  return (
    <AppShell>
      <Routes>
        <Route path="/" element={<IntakePage />} />
        <Route path="/report" element={<ReportPage />} />
        <Route path="/passport" element={<PassportPage />} />
        <Route path="*" element={<IntakePage />} />
      </Routes>
    </AppShell>
  );
}
