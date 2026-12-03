import React, { useState } from "react";
import { useForm } from "react-hook-form";
import { AlertCircle, ArrowRight, KeyRound, Lock, Mail } from "lucide-react";
import { Link, useNavigate } from "react-router-dom";
import { Logo } from "../components/Logo";
import { useAuth } from "../lib/auth";
import { ROLE_HOME_ROUTES } from "../lib/constants";

interface LoginForm {
  email: string;
  password: string;
}

const DEV_DEMO_ACCOUNTS = [
  { label: "Super Admin", email: "superadmin@agrisense.local", pass: "AgriSuper@2026" },
  { label: "Platform Admin", email: "platformadmin@agrisense.local", pass: "AgriPlatform@2026" },
  { label: "ML Data Admin", email: "mldataadmin@agrisense.local", pass: "AgriML@2026" },
  { label: "Agronomist", email: "agronomist@agrisense.local", pass: "AgriExpert@2026" },
  { label: "Field Officer", email: "fieldofficer@agrisense.local", pass: "AgriField@2026" },
  { label: "Market Analyst", email: "marketanalyst@agrisense.local", pass: "AgriMarket@2026" },
  { label: "Farmer (Ramesh)", email: "farmer@agrisense.local", pass: "AgriFarmer@2026" },
];

export const LoginPage: React.FC = () => {
  const { login } = useAuth();
  const navigate = useNavigate();
  const [errorMsg, setErrorMsg] = useState("");
  const {
    register,
    handleSubmit,
    setValue,
    formState: { errors, isSubmitting },
  } = useForm<LoginForm>();

  const onSubmit = async (data: LoginForm) => {
    setErrorMsg("");
    try {
      const user = await login(data.email, data.password);
      navigate(ROLE_HOME_ROUTES[user.primary_role] || "/app/dashboard/farmer");
    } catch (err: any) {
      setErrorMsg(err.response?.data?.message || err.response?.data?.detail || "Invalid credentials.");
    }
  };

  return (
    <div className="min-h-screen bg-agri-cream flex flex-col justify-center items-center px-4 py-10">
      <div className="w-full max-w-md">
        <div className="flex justify-center mb-6">
          <Link to="/">
            <Logo />
          </Link>
        </div>

        <div className="agri-card p-6 sm:p-8">
          <h1 className="text-xl font-bold text-agri-forest">Sign in to AgriSense Intelligence</h1>
          <p className="mt-1 text-xs text-agri-subink">Role-based access for farmers, officers, agronomists, analysts &amp; admins.</p>

          {errorMsg && (
            <div className="mt-4 flex items-center gap-2 rounded-lg border border-red-200 bg-red-50 p-3 text-xs text-red-800">
              <AlertCircle className="h-4 w-4 shrink-0" />
              <span>{errorMsg}</span>
            </div>
          )}

          <form onSubmit={handleSubmit(onSubmit)} className="mt-5 space-y-4">
            <div>
              <label className="block text-xs font-semibold text-agri-ink mb-1">Email Address</label>
              <div className="relative">
                <Mail className="h-4 w-4 text-gray-400 absolute left-3 top-1/2 -translate-y-1/2" />
                <input
                  type="email"
                  {...register("email", { required: "Email is required" })}
                  className="agri-input pl-9"
                  placeholder="farmer@agrisense.local"
                />
              </div>
              {errors.email && <p className="mt-1 text-xs text-red-600">{errors.email.message}</p>}
            </div>

            <div>
              <label className="block text-xs font-semibold text-agri-ink mb-1">Password</label>
              <div className="relative">
                <Lock className="h-4 w-4 text-gray-400 absolute left-3 top-1/2 -translate-y-1/2" />
                <input
                  type="password"
                  {...register("password", { required: "Password is required" })}
                  className="agri-input pl-9"
                  placeholder="••••••••"
                />
              </div>
              {errors.password && <p className="mt-1 text-xs text-red-600">{errors.password.message}</p>}
            </div>

            <div className="flex items-center justify-between text-xs">
              <Link to="/forgot-password" className="text-agri-primary font-medium hover:underline">
                Forgot password?
              </Link>
              <Link to="/register" className="text-agri-accent font-medium hover:underline">
                New Farmer? Register
              </Link>
            </div>

            <button type="submit" disabled={isSubmitting} className="agri-btn-primary w-full py-2.5">
              {isSubmitting ? "Signing in..." : "Sign In"}
              <ArrowRight className="h-4 w-4" />
            </button>
          </form>

          {/* Development-only quick switcher */}
          <div className="mt-6 pt-5 border-t border-agri-border">
            <div className="flex items-center gap-1.5 text-[11px] font-bold text-agri-subink uppercase tracking-wider mb-2.5">
              <KeyRound className="h-3.5 w-3.5 text-agri-accentWarm" />
              Development Demo Accounts (Click to Fill)
            </div>
            <div className="flex flex-wrap gap-1.5">
              {DEV_DEMO_ACCOUNTS.map((acc) => (
                <button
                  type="button"
                  key={acc.email}
                  onClick={() => {
                    setValue("email", acc.email);
                    setValue("password", acc.pass);
                  }}
                  className="rounded-md border border-agri-border bg-agri-cream px-2 py-1 text-[11px] font-medium text-agri-forest hover:bg-agri-mutedGreen"
                >
                  {acc.label}
                </button>
              ))}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};
