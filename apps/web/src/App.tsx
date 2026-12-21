import { Routes, Route } from "react-router-dom";
import AppShell from "./components/AppShell.tsx";
import HomePage from "./pages/HomePage.tsx";
import DiagnosePage from "./pages/DiagnosePage.tsx";
import ReportPage from "./pages/ReportPage.tsx";
import PassportPage from "./pages/PassportPage.tsx";
import HowItWorksPage from "./pages/HowItWorksPage.tsx";

export default function App() {
  return (
    <AppShell>
      <Routes>
        <Route path="/" element={<HomePage />} />
        <Route path="/diagnose" element={<DiagnosePage />} />
        <Route path="/report" element={<ReportPage />} />
        <Route path="/passport" element={<PassportPage />} />
        <Route path="/how-it-works" element={<HowItWorksPage />} />
        <Route path="*" element={<HomePage />} />
      </Routes>
    </AppShell>
  );
}
