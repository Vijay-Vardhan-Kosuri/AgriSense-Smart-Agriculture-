import React, { useEffect, useState } from "react";
import { Activity, CheckCircle2, Cpu, Database, ShieldAlert, Sprout, Users, XCircle } from "lucide-react";
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { DashboardLayout } from "../../components/DashboardLayout";
import { StatusBadge } from "../../components/StatusBadge";
import { api } from "../../lib/api";

export const SuperAdminDashboard: React.FC = () => {
  const [data, setData] = useState<any>(null);
  const [analytics, setAnalytics] = useState<any>(null);
  const [busyId, setBusyId] = useState<number | null>(null);

  const load = () => {
    api.get("/intelligence/dashboard-overview/").then((r) => setData(r.data));
    api.get("/intelligence/analytics/").then((r) => setAnalytics(r.data));
  };

  useEffect(() => {
    load();
  }, []);

  const decideModel = async (id: number, decision: "APPROVE" | "REJECT") => {
    setBusyId(id);
    try {
      await api.post(`/intelligence/model-versions/${id}/approve_deployment/`, { decision });
      load();
    } finally {
      setBusyId(null);
    }
  };

  const m = data?.metrics || {};
  const roleChart = (data?.role_distribution || []).map((r: any) => ({
    role: (r.user_roles__role__code || "UNKNOWN").replace(/_/g, " "),
    count: r.count,
  }));
  const regionChart = (data?.regional_distribution || []).map((r: any) => ({
    state: r.state || "Other",
    farmers: r.count,
  }));

  return (
    <DashboardLayout title="Super Admin Command Center">
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        {[
          { label: "Total Registered Users", val: m.total_users ?? "—", icon: <Users className="h-5 w-5 text-agri-primary" /> },
          { label: "Active Farmers / Farms", val: `${m.active_farmers ?? 0} / ${m.total_farms ?? 0}`, icon: <Sprout className="h-5 w-5 text-agri-primary" /> },
          { label: "Total ML Predictions", val: m.total_predictions ?? "—", icon: <Activity className="h-5 w-5 text-agri-accentWarm" /> },
          { label: "Pending ML Approvals", val: m.pending_model_approvals ?? "—", icon: <Cpu className="h-5 w-5 text-agri-accent" /> },
        ].map((card) => (
          <div key={card.label} className="agri-card p-4 flex items-center justify-between">
            <div>
              <p className="text-xs text-agri-subink font-medium">{card.label}</p>
              <p className="mt-1 text-2xl font-bold text-agri-forest">{card.val}</p>
            </div>
            <div className="rounded-lg bg-agri-mutedGreen p-2.5">{card.icon}</div>
          </div>
        ))}
      </div>

      {/* System & API Health Strip */}
      <div className="agri-card p-4 flex flex-wrap items-center justify-between gap-4">
        <div className="flex items-center gap-3 text-xs">
          <Database className="h-4 w-4 text-agri-primary" />
          <span>Datasets Registered: <strong>{m.datasets_count ?? 0}</strong></span>
          <span className="text-gray-300">|</span>
          <span>Open Support Tickets: <strong>{m.open_tickets ?? 0}</strong></span>
        </div>
        <div className="flex items-center gap-2 text-xs">
          <span>Weather Integration:</span>
          <StatusBadge status={m.weather_api_mode === "LIVE" ? "ACTIVE" : "DEMO_MODE"} label={m.weather_api_mode || "DEMO_MODE"} />
        </div>
      </div>

      {/* Charts */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="agri-card p-5">
          <h2 className="text-sm font-bold text-agri-forest mb-4">User Distribution by RBAC Role</h2>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={roleChart}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E2E0D8" />
                <XAxis dataKey="role" tick={{ fontSize: 10 }} />
                <YAxis allowDecimals={false} tick={{ fontSize: 11 }} />
                <Tooltip />
                <Bar dataKey="count" fill="#2E7D32" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="agri-card p-5">
          <h2 className="text-sm font-bold text-agri-forest mb-4">Regional Farmer Distribution</h2>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={regionChart}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E2E0D8" />
                <XAxis dataKey="state" tick={{ fontSize: 11 }} />
                <YAxis allowDecimals={false} tick={{ fontSize: 11 }} />
                <Tooltip />
                <Bar dataKey="farmers" fill="#E67E22" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* Pending ML Model Deployment Approvals */}
      <div className="agri-card p-5">
        <div className="flex items-center justify-between mb-3">
          <h2 className="text-sm font-bold text-agri-forest flex items-center gap-2">
            <ShieldAlert className="h-4 w-4 text-agri-accentWarm" />
            ML Model Deployment Approval Queue (Super Admin Exclusive)
          </h2>
        </div>
        {(data?.pending_models || []).length === 0 ? (
          <p className="text-xs text-agri-subink">No model versions awaiting deployment approval.</p>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-xs text-left">
              <thead className="bg-agri-beige text-agri-forest">
                <tr>
                  <th className="p-2.5">Model</th>
                  <th className="p-2.5">Version</th>
                  <th className="p-2.5">Trained By</th>
                  <th className="p-2.5">Metrics</th>
                  <th className="p-2.5">Decision</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-agri-border">
                {data.pending_models.map((mv: any) => (
                  <tr key={mv.id}>
                    <td className="p-2.5 font-semibold">{mv.model_name}</td>
                    <td className="p-2.5">{mv.version_tag}</td>
                    <td className="p-2.5">{mv.trained_by_name}</td>
                    <td className="p-2.5 font-mono text-[11px]">{JSON.stringify(mv.metrics_summary)}</td>
                    <td className="p-2.5 flex gap-2">
                      <button
                        type="button"
                        disabled={busyId === mv.id}
                        onClick={() => decideModel(mv.id, "APPROVE")}
                        className="inline-flex items-center gap-1 rounded bg-agri-primary px-2.5 py-1 text-white font-semibold hover:bg-agri-primaryHover"
                      >
                        <CheckCircle2 className="h-3.5 w-3.5" /> Approve
                      </button>
                      <button
                        type="button"
                        disabled={busyId === mv.id}
                        onClick={() => decideModel(mv.id, "REJECT")}
                        className="inline-flex items-center gap-1 rounded bg-red-600 px-2.5 py-1 text-white font-semibold hover:bg-red-700"
                      >
                        <XCircle className="h-3.5 w-3.5" /> Reject
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* Recent Audit Logs & Crop Distribution */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="agri-card p-5">
          <h2 className="text-sm font-bold text-agri-forest mb-3">Recent Security Audit Activity</h2>
          <div className="space-y-2 text-xs">
            {(data?.recent_audit_logs || []).map((log: any) => (
              <div key={log.id} className="flex items-center justify-between border-b border-agri-border pb-2">
                <div>
                  <span className="font-semibold text-agri-forest">{log.action}</span>
                  <span className="ml-2 text-agri-subink">{log.actor_email || "System"}</span>
                </div>
                <StatusBadge status={log.status} />
              </div>
            ))}
          </div>
        </div>

        <div className="agri-card p-5">
          <h2 className="text-sm font-bold text-agri-forest mb-3">Crop Recommendation Distribution</h2>
          <div className="h-52">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={analytics?.crop_recommendation_distribution || []}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E2E0D8" />
                <XAxis dataKey="top_crop" tick={{ fontSize: 11 }} />
                <YAxis allowDecimals={false} tick={{ fontSize: 11 }} />
                <Tooltip />
                <Bar dataKey="count" fill="#14452F" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>
    </DashboardLayout>
  );
};
