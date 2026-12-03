import React, { useEffect, useState } from "react";
import { ShieldCheck } from "lucide-react";
import { DashboardLayout } from "../../components/DashboardLayout";
import { StatusBadge } from "../../components/StatusBadge";
import { api } from "../../lib/api";

export const AuditLogsPage: React.FC = () => {
  const [logs, setLogs] = useState<any[]>([]);
  const [configs, setConfigs] = useState<any[]>([]);

  useEffect(() => {
    api.get("/core/audit-logs/").then((r) => setLogs(r.data.results || r.data || []));
    api.get("/core/system-config/").then((r) => setConfigs(r.data.results || r.data || []));
  }, []);

  return (
    <DashboardLayout title="Security Audit Logs & System Configuration (Super Admin)">
      <div className="agri-card p-5 overflow-x-auto">
        <h2 className="text-sm font-bold text-agri-forest mb-3 flex items-center gap-2">
          <ShieldCheck className="h-4 w-4 text-agri-primary" />Immutable Security &amp; RBAC Audit Trail
        </h2>
        <table className="w-full text-xs text-left">
          <thead className="bg-agri-beige text-agri-forest">
            <tr>
              <th className="p-2.5">Timestamp</th>
              <th className="p-2.5">Actor</th>
              <th className="p-2.5">Role</th>
              <th className="p-2.5">Action</th>
              <th className="p-2.5">Resource</th>
              <th className="p-2.5">Status</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-agri-border">
            {logs.map((l) => (
              <tr key={l.id}>
                <td className="p-2.5 text-agri-subink">{new Date(l.created_at).toLocaleString()}</td>
                <td className="p-2.5 font-medium">{l.actor_email || "Anonymous"}</td>
                <td className="p-2.5">{l.actor_role}</td>
                <td className="p-2.5 font-semibold text-agri-forest">{l.action}</td>
                <td className="p-2.5">{l.resource_type} #{l.resource_id}</td>
                <td className="p-2.5"><StatusBadge status={l.status === "SUCCESS" ? "VERIFIED" : "REJECTED"} label={l.status} /></td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <div className="agri-card p-5">
        <h2 className="text-sm font-bold text-agri-forest mb-3">System Configuration Registry</h2>
        <div className="space-y-2 text-xs">
          {configs.map((c) => (
            <div key={c.id} className="border border-agri-border rounded-lg p-3 flex justify-between">
              <div>
                <p className="font-bold text-agri-forest">{c.key}</p>
                <p className="text-agri-subink">{c.description}</p>
              </div>
              <span className="font-mono bg-agri-cream px-2.5 py-1 rounded border border-agri-border h-fit">{c.value_display}</span>
            </div>
          ))}
        </div>
      </div>
    </DashboardLayout>
  );
};
