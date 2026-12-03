import React, { useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { Logo } from "../components/Logo";
import { api } from "../lib/api";

export const ResetPasswordPage: React.FC = () => {
  const [params] = useSearchParams();
  const [token, setToken] = useState(params.get("token") || "");
  const [password, setPassword] = useState("");
  const [statusMsg, setStatusMsg] = useState("");
  const [err, setErr] = useState("");

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    setErr("");
    setStatusMsg("");
    try {
      const res = await api.post("/core/auth/reset-password/", { token, new_password: password });
      setStatusMsg(res.data.detail);
    } catch (e: any) {
      setErr(e.response?.data?.message || "Invalid or expired reset token.");
    }
  };

  return (
    <div className="min-h-screen bg-agri-cream flex flex-col justify-center items-center px-4">
      <div className="w-full max-w-md agri-card p-6 space-y-4">
        <Link to="/"><Logo /></Link>
        <h1 className="text-lg font-bold text-agri-forest">Reset Password</h1>
        <form onSubmit={submit} className="space-y-3">
          <input value={token} onChange={(e) => setToken(e.target.value)} required placeholder="Reset UUID token" className="agri-input" />
          <input type="password" value={password} onChange={(e) => setPassword(e.target.value)} required minLength={8} placeholder="New password (min 8 chars)" className="agri-input" />
          <button type="submit" className="agri-btn-primary w-full">Update Password</button>
        </form>
        {statusMsg && <p className="text-xs text-agri-primary bg-agri-mutedGreen p-3 rounded-lg">{statusMsg}</p>}
        {err && <p className="text-xs text-red-700 bg-red-50 p-3 rounded-lg">{err}</p>}
        <Link to="/login" className="block text-xs text-center text-agri-primary font-semibold hover:underline">Go to Sign In</Link>
      </div>
    </div>
  );
};
