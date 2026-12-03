import React, { useEffect, useState } from "react";
import { CheckCircle2, LifeBuoy, Megaphone, UserCheck, Users } from "lucide-react";
import { DashboardLayout } from "../../components/DashboardLayout";
import { StatusBadge } from "../../components/StatusBadge";
import { api } from "../../lib/api";

export const PlatformAdminDashboard: React.FC = () => {
  const [overview, setOverview] = useState<any>(null);
  const [farmers, setFarmers] = useState<any[]>([]);
  const [tickets, setTickets] = useState<any[]>([]);
  const [broadcastTitle, setBroadcastTitle] = useState("");
  const [broadcastMsg, setBroadcastMsg] = useState("");
  const [broadcastInfo, setBroadcastInfo] = useState("");

  const load = () => {
    api.get("/intelligence/dashboard-overview/").then((r) => setOverview(r.data));
    api.get("/agriculture/farmers/").then((r) => setFarmers(r.data.results || r.data || []));
    api.get("/core/support-tickets/").then((r) => setTickets(r.data.results || r.data || []));
  };

  useEffect(() => {
    load();
  }, []);

  const verifyFarmer = async (id: number, statusVal: string) => {
    await api.post(`/agriculture/farmers/${id}/verify/`, { verification_status: statusVal });
    load();
  };

  const resolveTicket = async (id: number) => {
    await api.patch(`/core/support-tickets/${id}/`, { status: "RESOLVED", resolution_notes: "Handled by Platform Admin." });
    load();
  };

  const sendBroadcast = async (e: React.FormEvent) => {
    e.preventDefault();
    const res = await api.post("/core/notifications/broadcast/", { title: broadcastTitle, message: broadcastMsg });
    setBroadcastInfo(`Broadcast delivered to ${res.data.sent_count} active users.`);
    setBroadcastTitle("");
    setBroadcastMsg("");
  };

  const m = overview?.metrics || {};

  return (
    <DashboardLayout title="Platform Operations Admin Dashboard">
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        {[
          { label: "Total Farmers", val: m.total_farmers ?? 0, icon: <Users className="h-5 w-5 text-agri-primary" /> },
          { label: "Pending Verifications", val: m.pending_verifications ?? 0, icon: <UserCheck className="h-5 w-5 text-agri-accentWarm" /> },
          { label: "Field Officers / Agronomists", val: `${m.field_officers ?? 0} / ${m.agronomists ?? 0}`, icon: <CheckCircle2 className="h-5 w-5 text-agri-primary" /> },
          { label: "Open Support Tickets", val: m.open_tickets ?? 0, icon: <LifeBuoy className="h-5 w-5 text-agri-accent" /> },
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

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="agri-card p-5">
          <h2 className="text-sm font-bold text-agri-forest mb-3">Farmer Registration Verification Queue</h2>
          <div className="space-y-2.5 text-xs">
            {farmers.map((f) => (
              <div key={f.id} className="flex items-center justify-between border border-agri-border rounded-lg p-3">
                <div>
                  <p className="font-semibold text-agri-forest">{f.full_name}</p>
                  <p className="text-agri-subink">{f.village}, {f.district}, {f.state}</p>
                </div>
                <div className="flex items-center gap-2">
                  <StatusBadge status={f.verification_status} />
                  {f.verification_status === "PENDING" && (
                    <button type="button" onClick={() => verifyFarmer(f.id, "VERIFIED")} className="agri-btn-primary py-1 px-2.5 text-xs">
                      Verify
                    </button>
                  )}
                </div>
              </div>
            ))}
          </div>
        </div>

        <div className="agri-card p-5 space-y-4">
          <h2 className="text-sm font-bold text-agri-forest flex items-center gap-2">
            <Megaphone className="h-4 w-4 text-agri-accentWarm" />
            Platform Broadcast Announcement
          </h2>
          <form onSubmit={sendBroadcast} className="space-y-3">
            <input required value={broadcastTitle} onChange={(e) => setBroadcastTitle(e.target.value)} placeholder="Announcement Title" className="agri-input" />
            <textarea required rows={3} value={broadcastMsg} onChange={(e) => setBroadcastMsg(e.target.value)} placeholder="Agricultural update or advisory message..." className="agri-input" />
            <button type="submit" className="agri-btn-primary">Send Notification Broadcast</button>
            {broadcastInfo && <p className="text-xs text-agri-primary font-medium">{broadcastInfo}</p>}
          </form>
        </div>
      </div>

      <div className="agri-card p-5">
        <h2 className="text-sm font-bold text-agri-forest mb-3">Support Requests</h2>
        <div className="space-y-2 text-xs">
          {tickets.map((t) => (
            <div key={t.id} className="flex flex-wrap items-center justify-between gap-3 border-b border-agri-border pb-2.5">
              <div>
                <p className="font-semibold text-agri-forest">{t.subject}</p>
                <p className="text-agri-subink">{t.created_by_name} ({t.created_by_email}) — {t.description}</p>
              </div>
              <div className="flex items-center gap-2">
                <StatusBadge status={t.status} />
                {t.status !== "RESOLVED" && (
                  <button type="button" onClick={() => resolveTicket(t.id)} className="agri-btn-secondary py-1 px-2.5 text-xs">
                    Mark Resolved
                  </button>
                )}
              </div>
            </div>
          ))}
        </div>
      </div>
    </DashboardLayout>
  );
};
