import React, { useEffect, useState } from "react";
import { ShieldCheck, UserPlus } from "lucide-react";
import { DashboardLayout } from "../../components/DashboardLayout";
import { StatusBadge } from "../../components/StatusBadge";
import { api } from "../../lib/api";
import { useAuth } from "../../lib/auth";
import { ROLE_LABELS } from "../../lib/constants";

export const UserManagementPage: React.FC = () => {
  const { hasRole } = useAuth();
  const isSuperAdmin = hasRole("SUPER_ADMIN");
  const [users, setUsers] = useState<any[]>([]);
  const [form, setForm] = useState({
    full_name: "",
    email: "",
    password: "",
    role_code: "FARMER",
    state: "Telangana",
    district: "Warangal",
  });
  const [msg, setMsg] = useState("");
  const [err, setErr] = useState("");

  const load = () => {
    api.get("/core/users/").then((r) => setUsers(r.data.results || r.data || []));
  };

  useEffect(() => {
    load();
  }, []);

  const createUser = async (e: React.FormEvent) => {
    e.preventDefault();
    setMsg("");
    setErr("");
    try {
      await api.post("/core/users/", form);
      setMsg(`Created account for ${form.email}`);
      setForm({ full_name: "", email: "", password: "", role_code: "FARMER", state: "Telangana", district: "Warangal" });
      load();
    } catch (e: any) {
      setErr(e.response?.data?.message || "Failed to create user.");
    }
  };

  const toggleActive = async (id: number) => {
    setErr("");
    try {
      await api.post(`/core/users/${id}/toggle_active/`);
      load();
    } catch (e: any) {
      setErr(e.response?.data?.message || "Operation forbidden.");
    }
  };

  const allowedCreateRoles = isSuperAdmin
    ? Object.keys(ROLE_LABELS)
    : ["FARMER", "FIELD_OFFICER", "AGRONOMIST"];

  return (
    <DashboardLayout title="User & RBAC Governance">
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        <div className="lg:col-span-4 agri-card p-5 h-fit">
          <h2 className="text-sm font-bold text-agri-forest mb-3 flex items-center gap-2">
            <UserPlus className="h-4 w-4 text-agri-primary" /> Create Account
          </h2>
          {msg && <p className="mb-3 rounded bg-agri-mutedGreen p-2.5 text-xs text-agri-primary">{msg}</p>}
          {err && <p className="mb-3 rounded bg-red-50 p-2.5 text-xs text-red-700">{err}</p>}
          <form onSubmit={createUser} className="space-y-3 text-xs">
            <input required value={form.full_name} onChange={(e) => setForm({ ...form, full_name: e.target.value })} placeholder="Full Name" className="agri-input" />
            <input required type="email" value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} placeholder="Email Address" className="agri-input" />
            <input required type="password" minLength={8} value={form.password} onChange={(e) => setForm({ ...form, password: e.target.value })} placeholder="Initial Password (min 8 chars)" className="agri-input" />
            <select value={form.role_code} onChange={(e) => setForm({ ...form, role_code: e.target.value })} className="agri-input">
              {allowedCreateRoles.map((r) => (
                <option key={r} value={r}>{ROLE_LABELS[r]}</option>
              ))}
            </select>
            <div className="grid grid-cols-2 gap-2">
              <input value={form.state} onChange={(e) => setForm({ ...form, state: e.target.value })} placeholder="State" className="agri-input" />
              <input value={form.district} onChange={(e) => setForm({ ...form, district: e.target.value })} placeholder="District" className="agri-input" />
            </div>
            <button type="submit" className="agri-btn-primary w-full">Create Account</button>
          </form>
        </div>

        <div className="lg:col-span-8 agri-card p-5 overflow-x-auto">
          <div className="flex items-center justify-between mb-3">
            <h2 className="text-sm font-bold text-agri-forest flex items-center gap-2">
              <ShieldCheck className="h-4 w-4 text-agri-primary" /> Platform Accounts ({users.length})
            </h2>
            {!isSuperAdmin && (
              <span className="text-[11px] text-agri-subink">Platform Admin scope: Super Admin accounts are hidden &amp; protected.</span>
            )}
          </div>
          <table className="w-full text-xs text-left">
            <thead className="bg-agri-beige text-agri-forest">
              <tr>
                <th className="p-2.5">Name &amp; Email</th>
                <th className="p-2.5">Role</th>
                <th className="p-2.5">Location</th>
                <th className="p-2.5">Status</th>
                <th className="p-2.5">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-agri-border">
              {users.map((u) => (
                <tr key={u.id}>
                  <td className="p-2.5">
                    <p className="font-semibold text-agri-forest">{u.full_name}</p>
                    <p className="text-agri-subink">{u.email}</p>
                  </td>
                  <td className="p-2.5 font-semibold">{ROLE_LABELS[u.primary_role] || u.primary_role}</td>
                  <td className="p-2.5">{u.district}, {u.state}</td>
                  <td className="p-2.5"><StatusBadge status={u.is_active ? "ACTIVE" : "REJECTED"} label={u.is_active ? "Active" : "Suspended"} /></td>
                  <td className="p-2.5">
                    <button type="button" onClick={() => toggleActive(u.id)} className="agri-btn-secondary py-1 px-2 text-[11px]">
                      {u.is_active ? "Suspend" : "Activate"}
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </DashboardLayout>
  );
};
