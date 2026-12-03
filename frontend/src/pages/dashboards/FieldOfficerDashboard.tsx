import React, { useEffect, useState } from "react";
import { ClipboardCheck, FlaskConical, MapPin, Sprout, UserPlus } from "lucide-react";
import { DashboardLayout } from "../../components/DashboardLayout";
import { StatusBadge } from "../../components/StatusBadge";
import { api } from "../../lib/api";

export const FieldOfficerDashboard: React.FC = () => {
  const [overview, setOverview] = useState<any>(null);
  const [farms, setFarms] = useState<any[]>([]);
  const [inspections, setInspections] = useState<any[]>([]);
  const [selectedFarm, setSelectedFarm] = useState("");
  const [obsText, setObsText] = useState("");
  const [cropObs, setCropObs] = useState("");

  const load = () => {
    api.get("/intelligence/dashboard-overview/").then((r) => setOverview(r.data));
    api.get("/agriculture/farms/").then((r) => {
      const list = r.data.results || r.data || [];
      setFarms(list);
      if (list.length > 0 && !selectedFarm) setSelectedFarm(String(list[0].id));
    });
    api.get("/agriculture/inspections/").then((r) => setInspections(r.data.results || r.data || []));
  };

  useEffect(() => {
    load();
  }, []);

  const verifyFarm = async (id: number) => {
    await api.post(`/agriculture/farms/${id}/verify_farm/`, { verification_status: "VERIFIED" });
    load();
  };

  const submitInspection = async (e: React.FormEvent) => {
    e.preventDefault();
    await api.post("/agriculture/inspections/", {
      farm: Number(selectedFarm),
      inspection_date: new Date().toISOString().slice(0, 10),
      crop_observed: cropObs,
      observations: obsText,
      verification_recommended: true,
    });
    setObsText("");
    setCropObs("");
    load();
  };

  const m = overview?.metrics || {};

  return (
    <DashboardLayout title="Field Officer Operations Dashboard">
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        {[
          { label: "Assigned Farmers", val: m.assigned_farmers ?? 0, icon: <UserPlus className="h-5 w-5 text-agri-primary" /> },
          { label: "Assigned Farms", val: m.assigned_farms ?? 0, icon: <Sprout className="h-5 w-5 text-agri-primary" /> },
          { label: "Pending Verifications", val: m.pending_farm_verifications ?? 0, icon: <MapPin className="h-5 w-5 text-agri-accentWarm" /> },
          { label: "Soil & Inspection Logs", val: `${m.soil_records_count ?? 0} / ${m.inspections_submitted ?? 0}`, icon: <FlaskConical className="h-5 w-5 text-agri-accent" /> },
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
          <h2 className="text-sm font-bold text-agri-forest mb-3">Assigned Farms (District Scope Only)</h2>
          <div className="space-y-2.5 text-xs">
            {farms.map((f) => (
              <div key={f.id} className="border border-agri-border rounded-lg p-3 flex items-center justify-between">
                <div>
                  <p className="font-semibold text-agri-forest">{f.farm_name}</p>
                  <p className="text-agri-subink">{f.farmer_name} • {f.farm_area} {f.area_unit} • {f.soil_type}</p>
                </div>
                <div className="flex items-center gap-2">
                  <StatusBadge status={f.verification_status} />
                  {f.verification_status !== "VERIFIED" && (
                    <button type="button" onClick={() => verifyFarm(f.id)} className="agri-btn-primary py-1 px-2.5 text-[11px]">
                      Verify Farm
                    </button>
                  )}
                </div>
              </div>
            ))}
          </div>
        </div>

        <div className="agri-card p-5">
          <h2 className="text-sm font-bold text-agri-forest mb-3 flex items-center gap-2">
            <ClipboardCheck className="h-4 w-4 text-agri-primary" />
            Submit Field Inspection Report
          </h2>
          <form onSubmit={submitInspection} className="space-y-3">
            <select value={selectedFarm} onChange={(e) => setSelectedFarm(e.target.value)} className="agri-input">
              {farms.map((f) => (
                <option key={f.id} value={f.id}>{f.farm_name} ({f.farmer_name})</option>
              ))}
            </select>
            <input value={cropObs} onChange={(e) => setCropObs(e.target.value)} placeholder="Observed Crop & Stage" className="agri-input" required />
            <textarea rows={3} value={obsText} onChange={(e) => setObsText(e.target.value)} placeholder="Field observations, moisture & pest notes..." className="agri-input" required />
            <button type="submit" className="agri-btn-primary">Submit Inspection</button>
          </form>
        </div>
      </div>

      <div className="agri-card p-5">
        <h2 className="text-sm font-bold text-agri-forest mb-3">Recent Field Inspection History</h2>
        <div className="space-y-2 text-xs">
          {inspections.map((ins) => (
            <div key={ins.id} className="border-b border-agri-border pb-2 flex items-center justify-between">
              <div>
                <p className="font-semibold text-agri-forest">{ins.farm_name} — {ins.crop_observed}</p>
                <p className="text-agri-subink">{ins.observations}</p>
              </div>
              <span className="text-agri-subink">{ins.inspection_date}</span>
            </div>
          ))}
        </div>
      </div>
    </DashboardLayout>
  );
};
