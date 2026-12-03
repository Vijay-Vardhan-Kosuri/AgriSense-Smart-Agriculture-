import React, { useEffect, useState } from "react";
import { Download, Plus, Sprout } from "lucide-react";
import { DashboardLayout } from "../../components/DashboardLayout";
import { StatusBadge } from "../../components/StatusBadge";
import { api, downloadAuthorizedFile } from "../../lib/api";
import { useAuth } from "../../lib/auth";
import { IRRIGATION_TYPES, SOIL_TYPES } from "../../lib/constants";

export const FarmsPage: React.FC = () => {
  const { hasRole } = useAuth();
  const [farms, setFarms] = useState<any[]>([]);
  const [farmers, setFarmers] = useState<any[]>([]);
  const [form, setForm] = useState({
    farmer: "",
    farm_name: "",
    farm_area: "2.5",
    area_unit: "ACRES",
    soil_type: "Black",
    irrigation_type: "Drip",
    water_availability: "MODERATE",
    cultivation_status: "ACTIVE_CROP",
    current_crop: "Cotton",
    latitude: "17.9689",
    longitude: "79.5941",
  });
  const [msg, setMsg] = useState("");
  const [err, setErr] = useState("");

  const load = () => {
    api.get("/agriculture/farms/").then((r) => setFarms(r.data.results || r.data || []));
    if (!hasRole("FARMER") || hasRole("SUPER_ADMIN", "PLATFORM_ADMIN", "FIELD_OFFICER")) {
      api.get("/agriculture/farmers/").then((r) => setFarmers(r.data.results || r.data || [])).catch(() => {});
    }
  };

  useEffect(() => {
    load();
  }, []);

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    setMsg("");
    setErr("");
    try {
      const payload: any = { ...form };
      if (!payload.farmer) delete payload.farmer;
      await api.post("/agriculture/farms/", payload);
      setMsg("Farm registered successfully.");
      setForm((f) => ({ ...f, farm_name: "" }));
      load();
    } catch (e: any) {
      setErr(e.response?.data?.message || "Could not create farm.");
    }
  };

  return (
    <DashboardLayout title="Farmer & Farm Management">
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        <div className="lg:col-span-5 agri-card p-5">
          <h2 className="text-sm font-bold text-agri-forest mb-3 flex items-center gap-2">
            <Plus className="h-4 w-4 text-agri-primary" /> Register New Farm
          </h2>
          {msg && <p className="mb-3 rounded bg-agri-mutedGreen p-2.5 text-xs text-agri-primary font-medium">{msg}</p>}
          {err && <p className="mb-3 rounded bg-red-50 p-2.5 text-xs text-red-700">{err}</p>}
          <form onSubmit={submit} className="space-y-3 text-xs">
            {farmers.length > 0 && (
              <div>
                <label className="font-semibold block mb-1">Farmer (for staff creation)</label>
                <select value={form.farmer} onChange={(e) => setForm({ ...form, farmer: e.target.value })} className="agri-input">
                  <option value="">— My Profile / Select Farmer —</option>
                  {farmers.map((f) => <option key={f.id} value={f.id}>{f.full_name} ({f.district})</option>)}
                </select>
              </div>
            )}
            <div>
              <label className="font-semibold block mb-1">Farm Name *</label>
              <input required value={form.farm_name} onChange={(e) => setForm({ ...form, farm_name: e.target.value })} className="agri-input" placeholder="e.g. East Canal Plot" />
            </div>
            <div className="grid grid-cols-2 gap-2.5">
              <div>
                <label className="font-semibold block mb-1">Area *</label>
                <input type="number" step="0.01" required value={form.farm_area} onChange={(e) => setForm({ ...form, farm_area: e.target.value })} className="agri-input" />
              </div>
              <div>
                <label className="font-semibold block mb-1">Unit</label>
                <select value={form.area_unit} onChange={(e) => setForm({ ...form, area_unit: e.target.value })} className="agri-input">
                  <option value="ACRES">Acres</option>
                  <option value="HECTARES">Hectares</option>
                  <option value="GUNTAS">Guntas</option>
                </select>
              </div>
            </div>
            <div className="grid grid-cols-2 gap-2.5">
              <div>
                <label className="font-semibold block mb-1">Soil Type</label>
                <select value={form.soil_type} onChange={(e) => setForm({ ...form, soil_type: e.target.value })} className="agri-input">
                  {SOIL_TYPES.map((s) => <option key={s} value={s}>{s}</option>)}
                </select>
              </div>
              <div>
                <label className="font-semibold block mb-1">Irrigation Type</label>
                <select value={form.irrigation_type} onChange={(e) => setForm({ ...form, irrigation_type: e.target.value })} className="agri-input">
                  {IRRIGATION_TYPES.map((s) => <option key={s} value={s}>{s}</option>)}
                </select>
              </div>
            </div>
            <div className="grid grid-cols-2 gap-2.5">
              <div>
                <label className="font-semibold block mb-1">Water Availability</label>
                <select value={form.water_availability} onChange={(e) => setForm({ ...form, water_availability: e.target.value })} className="agri-input">
                  <option value="ABUNDANT">Abundant</option>
                  <option value="MODERATE">Moderate</option>
                  <option value="SCARCE">Scarce</option>
                </select>
              </div>
              <div>
                <label className="font-semibold block mb-1">Current Crop</label>
                <input value={form.current_crop} onChange={(e) => setForm({ ...form, current_crop: e.target.value })} className="agri-input" />
              </div>
            </div>
            <div className="grid grid-cols-2 gap-2.5">
              <div>
                <label className="font-semibold block mb-1">Latitude</label>
                <input type="number" step="0.0001" value={form.latitude} onChange={(e) => setForm({ ...form, latitude: e.target.value })} className="agri-input" />
              </div>
              <div>
                <label className="font-semibold block mb-1">Longitude</label>
                <input type="number" step="0.0001" value={form.longitude} onChange={(e) => setForm({ ...form, longitude: e.target.value })} className="agri-input" />
              </div>
            </div>
            <button type="submit" className="agri-btn-primary w-full">Save Farm Record</button>
          </form>
        </div>

        <div className="lg:col-span-7 space-y-4">
          <div className="agri-card p-5">
            <h2 className="text-sm font-bold text-agri-forest mb-3 flex items-center gap-2">
              <Sprout className="h-4 w-4 text-agri-primary" /> Registered Farms ({farms.length})
            </h2>
            <div className="space-y-3 text-xs">
              {farms.map((f) => (
                <div key={f.id} className="border border-agri-border rounded-lg p-4 bg-agri-cream/60">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div>
                      <h3 className="text-sm font-bold text-agri-forest">{f.farm_name}</h3>
                      <p className="text-agri-subink">Owner: {f.farmer_name} • {f.farmer_district}, {f.farmer_state}</p>
                    </div>
                    <StatusBadge status={f.verification_status} />
                  </div>
                  <div className="mt-2.5 grid grid-cols-2 sm:grid-cols-4 gap-2 text-agri-ink">
                    <span><strong>Area:</strong> {f.farm_area} {f.area_unit} ({f.area_ha} ha)</span>
                    <span><strong>Soil:</strong> {f.soil_type}</span>
                    <span><strong>Irrigation:</strong> {f.irrigation_type}</span>
                    <span><strong>Crop:</strong> {f.current_crop || "Fallow"}</span>
                  </div>
                  <div className="mt-3 flex gap-2">
                    <button
                      type="button"
                      onClick={() => downloadAuthorizedFile(`/agriculture/farms/${f.id}/export_report/?format=pdf`, `farm_${f.id}_profile.pdf`)}
                      className="agri-btn-secondary py-1 px-2.5 text-[11px]"
                    >
                      <Download className="h-3 w-3" /> PDF Profile
                    </button>
                    <button
                      type="button"
                      onClick={() => downloadAuthorizedFile(`/agriculture/farms/${f.id}/export_report/?format=csv`, `farm_${f.id}_profile.csv`)}
                      className="agri-btn-secondary py-1 px-2.5 text-[11px]"
                    >
                      <Download className="h-3 w-3" /> CSV
                    </button>
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>
    </DashboardLayout>
  );
};
