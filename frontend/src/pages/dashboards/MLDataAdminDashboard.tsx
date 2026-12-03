import React, { useEffect, useState } from "react";
import { Activity, Cpu, Database, GitBranch } from "lucide-react";
import { Link } from "react-router-dom";
import { DashboardLayout } from "../../components/DashboardLayout";
import { StatusBadge } from "../../components/StatusBadge";
import { api } from "../../lib/api";

export const MLDataAdminDashboard: React.FC = () => {
  const [overview, setOverview] = useState<any>(null);
  const [versions, setVersions] = useState<any[]>([]);

  useEffect(() => {
    api.get("/intelligence/dashboard-overview/").then((r) => setOverview(r.data));
    api.get("/intelligence/model-versions/").then((r) => setVersions(r.data.results || r.data || []));
  }, []);

  const m = overview?.metrics || {};
  const evals = overview?.evaluations || {};

  return (
    <DashboardLayout title="ML & Data Science Admin Dashboard">
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        {[
          { label: "Available Datasets", val: m.datasets ?? 0, icon: <Database className="h-5 w-5 text-agri-primary" /> },
          { label: "Model Versions", val: m.model_versions ?? 0, icon: <GitBranch className="h-5 w-5 text-agri-primary" /> },
          { label: "Pending SA Approval", val: m.pending_approvals ?? 0, icon: <Cpu className="h-5 w-5 text-agri-accentWarm" /> },
          { label: "Avg Inference Latency", val: `${m.avg_latency_ms ?? 0} ms`, icon: <Activity className="h-5 w-5 text-agri-accent" /> },
        ].map((c) => (
          <div key={c.label} className="agri-card p-4 flex items-center justify-between">
            <div>
              <p className="text-xs text-agri-subink">{c.label}</p>
              <p className="mt-1 text-2xl font-bold text-agri-forest">{c.val}</p>
            </div>
            <div className="rounded-lg bg-agri-mutedGreen p-2.5">{c.icon}</div>
          </div>
        ))}
      </div>

      <div className="agri-card p-5 flex items-center justify-between">
        <div>
          <h2 className="text-sm font-bold text-agri-forest">Dataset Cleaning, Retraining &amp; Drift Studio</h2>
          <p className="text-xs text-agri-subink">Upload CSV datasets, inspect missing values, trigger model retraining, and submit candidates for Super Admin approval.</p>
        </div>
        <Link to="/app/ml-studio" className="agri-btn-primary">Open ML Studio →</Link>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {Object.entries(evals).map(([task, info]: [string, any]) => (
          <div key={task} className="agri-card p-5">
            <div className="flex items-center justify-between mb-3">
              <h3 className="text-sm font-bold text-agri-forest capitalize">{task.replace(/_/g, " ")}</h3>
              <StatusBadge status="APPROVED_DEPLOYED" label={info.selected_model} />
            </div>
            <div className="space-y-2 text-xs">
              {Object.entries(info.model_comparison || {}).map(([modelName, metrics]: [string, any]) => (
                <div key={modelName} className="rounded-lg bg-agri-cream border border-agri-border p-3">
                  <p className="font-semibold text-agri-forest">{modelName}</p>
                  <div className="mt-1 flex flex-wrap gap-3 text-agri-subink">
                    {Object.entries(metrics)
                      .filter(([k]) => !k.includes("confusion") && !k.includes("params"))
                      .map(([k, v]) => (
                        <span key={k}><strong>{k}:</strong> {String(v)}</span>
                      ))}
                  </div>
                </div>
              ))}
            </div>
          </div>
        ))}
      </div>

      <div className="agri-card p-5 overflow-x-auto">
        <h2 className="text-sm font-bold text-agri-forest mb-3">Model Version Registry</h2>
        <table className="w-full text-xs text-left">
          <thead className="bg-agri-beige text-agri-forest">
            <tr>
              <th className="p-2.5">Model</th>
              <th className="p-2.5">Version</th>
              <th className="p-2.5">Status</th>
              <th className="p-2.5">Drift</th>
              <th className="p-2.5">Approved By</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-agri-border">
            {versions.map((v) => (
              <tr key={v.id}>
                <td className="p-2.5 font-semibold">{v.model_name}</td>
                <td className="p-2.5">{v.version_tag}</td>
                <td className="p-2.5"><StatusBadge status={v.status} /></td>
                <td className="p-2.5"><StatusBadge status={v.drift_status} /></td>
                <td className="p-2.5">{v.approved_by_name || "Awaiting Super Admin"}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </DashboardLayout>
  );
};
