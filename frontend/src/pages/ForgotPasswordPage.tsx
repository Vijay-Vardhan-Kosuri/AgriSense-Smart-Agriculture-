import React, { useState } from "react";
import { Link } from "react-router-dom";
import { Logo } from "../components/Logo";
import { api } from "../lib/api";

export const ForgotPasswordPage: React.FC = () => {
  const [email, setEmail] = useState("");
  const [message, setMessage] = useState("");
  const [devToken, setDevToken] = useState("");

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    const res = await api.post("/core/auth/forgot-password/", { email });
    setMessage(res.data.detail);
    if (res.data.dev_reset_token) {
      setDevToken(res.data.dev_reset_token);
    }
  };

  return (
    <div className="min-h-screen bg-agri-cream flex flex-col justify-center items-center px-4">
      <div className="w-full max-w-md agri-card p-6 space-y-4">
        <Link to="/"><Logo /></Link>
        <h1 className="text-lg font-bold text-agri-forest">Forgot Password</h1>
        <form onSubmit={submit} className="space-y-3">
          <input type="email" required value={email} onChange={(e) => setEmail(e.target.value)} placeholder="Enter registered email" className="agri-input" />
          <button type="submit" className="agri-btn-primary w-full">Request Reset Token</button>
        </form>
        {message && <p className="text-xs text-agri-primary bg-agri-mutedGreen p-3 rounded-lg">{message}</p>}
        {devToken && (
          <div className="text-xs bg-amber-50 border border-amber-200 p-3 rounded-lg">
            <strong>Dev Reset Token:</strong> <code>{devToken}</code>
            <div className="mt-2">
              <Link to={`/reset-password?token=${devToken}`} className="text-agri-primary font-semibold underline">Proceed to Reset Password →</Link>
            </div>
          </div>
        )}
        <Link to="/login" className="block text-xs text-center text-agri-subink hover:underline">Back to Sign In</Link>
      </div>
    </div>
  );
};
