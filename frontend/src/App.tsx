import React from "react";
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { ProtectedRoute } from "./components/ProtectedRoute";
import { LanguageProvider } from "./i18n/LanguageContext";
import { AuthProvider } from "./lib/auth";
import { DashboardRouter } from "./pages/DashboardRouter";
import { ForgotPasswordPage } from "./pages/ForgotPasswordPage";
import { HomePage } from "./pages/HomePage";
import { LoginPage } from "./pages/LoginPage";
import { RegisterPage } from "./pages/RegisterPage";
import { ResetPasswordPage } from "./pages/ResetPasswordPage";
import { AgronomistDashboard } from "./pages/dashboards/AgronomistDashboard";
import { FarmerDashboard } from "./pages/dashboards/FarmerDashboard";
import { FieldOfficerDashboard } from "./pages/dashboards/FieldOfficerDashboard";
import { MarketAnalystDashboard } from "./pages/dashboards/MarketAnalystDashboard";
import { MLDataAdminDashboard } from "./pages/dashboards/MLDataAdminDashboard";
import { PlatformAdminDashboard } from "./pages/dashboards/PlatformAdminDashboard";
import { SuperAdminDashboard } from "./pages/dashboards/SuperAdminDashboard";
import { AdvisoryKnowledgePage } from "./pages/modules/AdvisoryKnowledgePage";
import { AuditLogsPage } from "./pages/modules/AuditLogsPage";
import { CropRecommendationPage } from "./pages/modules/CropRecommendationPage";
import { DiseaseDetectionPage } from "./pages/modules/DiseaseDetectionPage";
import { FarmsPage } from "./pages/modules/FarmsPage";
import { IrrigationPage } from "./pages/modules/IrrigationPage";
import { MarketIntelligencePage } from "./pages/modules/MarketIntelligencePage";
import { MLStudioPage } from "./pages/modules/MLStudioPage";
import { ProfileSettingsPage } from "./pages/modules/ProfileSettingsPage";
import { ReportsPage } from "./pages/modules/ReportsPage";
import { SoilAnalysisPage } from "./pages/modules/SoilAnalysisPage";
import { UserManagementPage } from "./pages/modules/UserManagementPage";
import { WeatherPage } from "./pages/modules/WeatherPage";
import { YieldPredictionPage } from "./pages/modules/YieldPredictionPage";

export const App: React.FC = () => {
  return (
    <LanguageProvider>
      <AuthProvider>
        <BrowserRouter>
          <Routes>
            <Route path="/" element={<HomePage />} />
            <Route path="/login" element={<LoginPage />} />
            <Route path="/register" element={<RegisterPage />} />
            <Route path="/forgot-password" element={<ForgotPasswordPage />} />
            <Route path="/reset-password" element={<ResetPasswordPage />} />

            <Route path="/app" element={<ProtectedRoute><DashboardRouter /></ProtectedRoute>} />
            <Route path="/app/dashboard/super-admin" element={<ProtectedRoute allowedRoles={["SUPER_ADMIN"]}><SuperAdminDashboard /></ProtectedRoute>} />
            <Route path="/app/dashboard/platform-admin" element={<ProtectedRoute allowedRoles={["SUPER_ADMIN", "PLATFORM_ADMIN"]}><PlatformAdminDashboard /></ProtectedRoute>} />
            <Route path="/app/dashboard/ml-admin" element={<ProtectedRoute allowedRoles={["SUPER_ADMIN", "ML_DATA_ADMIN"]}><MLDataAdminDashboard /></ProtectedRoute>} />
            <Route path="/app/dashboard/agronomist" element={<ProtectedRoute allowedRoles={["SUPER_ADMIN", "AGRONOMIST"]}><AgronomistDashboard /></ProtectedRoute>} />
            <Route path="/app/dashboard/field-officer" element={<ProtectedRoute allowedRoles={["SUPER_ADMIN", "FIELD_OFFICER"]}><FieldOfficerDashboard /></ProtectedRoute>} />
            <Route path="/app/dashboard/market-analyst" element={<ProtectedRoute allowedRoles={["SUPER_ADMIN", "MARKET_ANALYST"]}><MarketAnalystDashboard /></ProtectedRoute>} />
            <Route path="/app/dashboard/farmer" element={<ProtectedRoute allowedRoles={["SUPER_ADMIN", "FARMER"]}><FarmerDashboard /></ProtectedRoute>} />

            <Route path="/app/farms" element={<ProtectedRoute allowedRoles={["SUPER_ADMIN", "PLATFORM_ADMIN", "FIELD_OFFICER", "AGRONOMIST", "FARMER"]}><FarmsPage /></ProtectedRoute>} />
            <Route path="/app/soil" element={<ProtectedRoute allowedRoles={["SUPER_ADMIN", "PLATFORM_ADMIN", "FIELD_OFFICER", "AGRONOMIST", "FARMER"]}><SoilAnalysisPage /></ProtectedRoute>} />
            <Route path="/app/weather" element={<ProtectedRoute><WeatherPage /></ProtectedRoute>} />
            <Route path="/app/crop-recommendation" element={<ProtectedRoute allowedRoles={["SUPER_ADMIN", "PLATFORM_ADMIN", "AGRONOMIST", "FIELD_OFFICER", "FARMER"]}><CropRecommendationPage /></ProtectedRoute>} />
            <Route path="/app/yield-prediction" element={<ProtectedRoute allowedRoles={["SUPER_ADMIN", "PLATFORM_ADMIN", "AGRONOMIST", "FIELD_OFFICER", "FARMER"]}><YieldPredictionPage /></ProtectedRoute>} />
            <Route path="/app/disease-detection" element={<ProtectedRoute allowedRoles={["SUPER_ADMIN", "PLATFORM_ADMIN", "AGRONOMIST", "FIELD_OFFICER", "FARMER"]}><DiseaseDetectionPage /></ProtectedRoute>} />
            <Route path="/app/irrigation" element={<ProtectedRoute allowedRoles={["SUPER_ADMIN", "PLATFORM_ADMIN", "AGRONOMIST", "FIELD_OFFICER", "FARMER"]}><IrrigationPage /></ProtectedRoute>} />
            <Route path="/app/market" element={<ProtectedRoute allowedRoles={["SUPER_ADMIN", "MARKET_ANALYST", "AGRONOMIST", "FARMER"]}><MarketIntelligencePage /></ProtectedRoute>} />
            <Route path="/app/advisories" element={<ProtectedRoute><AdvisoryKnowledgePage /></ProtectedRoute>} />
            <Route path="/app/ml-studio" element={<ProtectedRoute allowedRoles={["SUPER_ADMIN", "ML_DATA_ADMIN"]}><MLStudioPage /></ProtectedRoute>} />
            <Route path="/app/users" element={<ProtectedRoute allowedRoles={["SUPER_ADMIN", "PLATFORM_ADMIN"]}><UserManagementPage /></ProtectedRoute>} />
            <Route path="/app/audit-logs" element={<ProtectedRoute allowedRoles={["SUPER_ADMIN"]}><AuditLogsPage /></ProtectedRoute>} />
            <Route path="/app/reports" element={<ProtectedRoute><ReportsPage /></ProtectedRoute>} />
            <Route path="/app/profile" element={<ProtectedRoute><ProfileSettingsPage /></ProtectedRoute>} />

            <Route path="*" element={<Navigate to="/" replace />} />
          </Routes>
        </BrowserRouter>
      </AuthProvider>
    </LanguageProvider>
  );
};

export default App;
