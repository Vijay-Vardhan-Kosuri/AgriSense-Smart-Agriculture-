import React from "react";
import { Navigate } from "react-router-dom";
import { useAuth } from "../lib/auth";
import { ROLE_HOME_ROUTES } from "../lib/constants";

interface ProtectedRouteProps {
  allowedRoles?: string[];
  children: React.ReactNode;
}

export const ProtectedRoute: React.FC<ProtectedRouteProps> = ({ allowedRoles, children }) => {
  const { user, loading, hasRole } = useAuth();

  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-agri-cream text-agri-forest font-medium">
        Loading AgriSense Intelligence...
      </div>
    );
  }

  if (!user) {
    return <Navigate to="/login" replace />;
  }

  if (allowedRoles && allowedRoles.length > 0 && !hasRole(...allowedRoles)) {
    const home = ROLE_HOME_ROUTES[user.primary_role] || "/app/dashboard/farmer";
    return <Navigate to={home} replace />;
  }

  return <>{children}</>;
};
