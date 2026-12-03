import React from "react";
import { Navigate } from "react-router-dom";
import { useAuth } from "../lib/auth";
import { ROLE_HOME_ROUTES } from "../lib/constants";

export const DashboardRouter: React.FC = () => {
  const { user, loading } = useAuth();
  if (loading) return null;
  if (!user) return <Navigate to="/login" replace />;
  return <Navigate to={ROLE_HOME_ROUTES[user.primary_role] || "/app/dashboard/farmer"} replace />;
};
