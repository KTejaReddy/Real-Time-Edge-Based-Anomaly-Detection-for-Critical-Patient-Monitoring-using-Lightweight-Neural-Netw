import { Navigate, Route, Routes } from "react-router-dom";
import { RequirePermission, Shell } from "./components/Shell";
import { Login } from "./pages/Login";
import { Dashboard } from "./pages/Dashboard";
import { Patients } from "./pages/Patients";
import { PatientDetailPage } from "./pages/PatientDetail";
import { Alerts } from "./pages/Alerts";
import { Devices } from "./pages/Devices";
import { Models } from "./pages/Models";
import { Analytics } from "./pages/Analytics";
import { Simulation } from "./pages/Simulation";
import { Settings } from "./pages/Settings";

export function AppRoutes() {
  return (
    <Routes>
      <Route path="/login" element={<Login />} />
      <Route element={<Shell />}>
        <Route index element={<Dashboard />} />
        <Route path="patients" element={<RequirePermission perm="patients.view"><Patients /></RequirePermission>} />
        <Route path="patients/:id" element={<RequirePermission perm="patients.view"><PatientDetailPage /></RequirePermission>} />
        <Route path="alerts" element={<RequirePermission perm="alerts.view"><Alerts /></RequirePermission>} />
        <Route path="devices" element={<RequirePermission perm="devices.view"><Devices /></RequirePermission>} />
        <Route path="models" element={<RequirePermission perm="models.view"><Models /></RequirePermission>} />
        <Route path="analytics" element={<RequirePermission perm="analytics.view"><Analytics /></RequirePermission>} />
        <Route path="simulation" element={<RequirePermission perm="simulation.manage"><Simulation /></RequirePermission>} />
        <Route path="settings" element={<RequirePermission perm="settings.manage"><Settings /></RequirePermission>} />
      </Route>
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}
