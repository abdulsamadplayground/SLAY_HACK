import { Routes, Route } from "react-router-dom";
import AppShell from "./components/AppShell.tsx";
import HomePage from "./pages/HomePage.tsx";
import ReportPage from "./pages/ReportPage.tsx";

export default function App() {
  return (
    <AppShell>
      <Routes>
        <Route path="/" element={<HomePage />} />
        <Route path="/report" element={<ReportPage />} />
        <Route path="*" element={<HomePage />} />
      </Routes>
    </AppShell>
  );
}
