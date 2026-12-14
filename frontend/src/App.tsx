import { Route, Routes } from "react-router";
import { ProtectedRoute } from "./components/ProtectedRoute";
import { AppLayout } from "./layouts/AppLayout";
import { FaultDetectionPage } from "./pages/FaultDetectionPage";
import { HistoryPage } from "./pages/HistoryPage";
import { LoginPage } from "./pages/LoginPage";
import { ModelManagementPage } from "./pages/ModelManagementPage";
import { NotFoundPage } from "./pages/NotFoundPage";
import { RegisterPage } from "./pages/RegisterPage";
import { SystemStatusPage } from "./pages/SystemStatusPage";

export function App() {
  return (
    <Routes>
      <Route element={<AppLayout />}>
        <Route index element={<SystemStatusPage />} />
        <Route path="detect" element={<FaultDetectionPage />} />
        <Route path="login" element={<LoginPage />} />
        <Route path="register" element={<RegisterPage />} />
        <Route element={<ProtectedRoute />}>
          <Route path="history" element={<HistoryPage />} />
        </Route>
        <Route element={<ProtectedRoute role="admin" />}>
          <Route path="admin/models" element={<ModelManagementPage />} />
        </Route>
        <Route path="*" element={<NotFoundPage />} />
      </Route>
    </Routes>
  );
}
