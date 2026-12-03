import React, { useState } from "react";
import { UserCheck } from "lucide-react";
import { DashboardLayout } from "../../components/DashboardLayout";
import { useLanguage } from "../../i18n/LanguageContext";
import { api } from "../../lib/api";
import { useAuth } from "../../lib/auth";
import { ROLE_LABELS } from "../../lib/constants";

export const ProfileSettingsPage: React.FC = () => {
  const { user, refreshProfile } = useAuth();
  const { setLang } = useLanguage();
  const [form, setForm] = useState({
    full_name: user?.full_name || "",
    mobile_number: user?.mobile_number || "",
    preferred_language: user?.preferred_language || "en",
    state: user?.state || "",
    district: user?.district || "",
  });
  const [saved, setSaved] = useState("");

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    await api.patch("/core/auth/me/", form);
    setLang(form.preferred_language as "en" | "te");
    await refreshProfile();
    setSaved("Profile settings updated.");
  };

  return (
    <DashboardLayout title="Profile & Account Settings">
      <div className="max-w-xl agri-card p-6 space-y-4">
        <div className="flex items-center gap-3 border-b border-agri-border pb-3">
          <div className="rounded-lg bg-agri-mutedGreen p-2.5 text-agri-primary"><UserCheck className="h-5 w-5" /></div>
          <div>
            <p className="text-sm font-bold text-agri-forest">{user?.email}</p>
            <p className="text-xs text-agri-subink">Assigned Role: <strong>{ROLE_LABELS[user?.primary_role || "FARMER"]}</strong></p>
          </div>
        </div>
        {saved && <p className="rounded bg-agri-mutedGreen p-2.5 text-xs text-agri-primary font-medium">{saved}</p>}
        <form onSubmit={submit} className="space-y-3 text-xs">
          <div><label className="font-semibold block mb-1">Full Name</label><input value={form.full_name} onChange={(e) => setForm({ ...form, full_name: e.target.value })} className="agri-input" /></div>
          <div><label className="font-semibold block mb-1">Mobile Number</label><input value={form.mobile_number} onChange={(e) => setForm({ ...form, mobile_number: e.target.value })} className="agri-input" /></div>
          <div>
            <label className="font-semibold block mb-1">Preferred Interface Language</label>
            <select value={form.preferred_language} onChange={(e) => setForm({ ...form, preferred_language: e.target.value as "en" | "te" })} className="agri-input">
              <option value="en">English</option>
              <option value="te">తెలుగు (Telugu)</option>
            </select>
          </div>
          <div className="grid grid-cols-2 gap-2.5">
            <div><label className="font-semibold block mb-1">State</label><input value={form.state} onChange={(e) => setForm({ ...form, state: e.target.value })} className="agri-input" /></div>
            <div><label className="font-semibold block mb-1">District</label><input value={form.district} onChange={(e) => setForm({ ...form, district: e.target.value })} className="agri-input" /></div>
          </div>
          <button type="submit" className="agri-btn-primary">Save Settings</button>
        </form>
      </div>
    </DashboardLayout>
  );
};
