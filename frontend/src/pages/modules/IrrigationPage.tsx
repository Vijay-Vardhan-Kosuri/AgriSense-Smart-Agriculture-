import React, { useEffect, useState } from "react";
import { Download, Droplets } from "lucide-react";
import { DashboardLayout } from "../../components/DashboardLayout";
import { StatusBadge } from "../../components/StatusBadge";
import { api, downloadAuthorizedFile } from "../../lib/api";
import { IRRIGATION_TYPES, SOIL_TYPES } from "../../lib/constants";

export const IrrigationPage: React.FC = () => {
  const [farms, setFarms] = useState<any[]>([]);
  const [history, setHistory] = useState<any[]>([]);
  const [active, setActive] = useState<any>(null);
  const [form, setForm] = useState({
    farm: "",
    crop_name: "Cotton",
    growth_stage: "Flowering",
    soil_moisture_percent: "22",
    soil_type: "Black",
    temperature_c: "30",
    humidity_percent: "55",
    rainfall_history_mm: "4",
    forecast_rainfall_mm: "2",
    irrigation_method: "Drip",
    water_availability: "MODERATE",
  });
  const [err, setErr] = useState("");

  const load = () => {
    api.get("/agriculture/farms/").then((r) => {
      const list = r.data.results || r.data || [];
      setFarms(list);
      if (list.length > 0 && !form.farm) setForm((f) => ({ ...f, farm: String(list[0].id) }));
    });
    api.get("/agriculture/irrigation/").then((r) => {
      const list = r.data.results || r.data || [];
      setHistory(list);
      if (list.length > 0 && !active) setActive(list[0]);
    });
  };

  useEffect(() => {
    load();
  }, []);

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    setErr("");
    try {
      const res = await api.post("/agriculture/irrigation/", {
        ...form,
        farm: Number(form.farm),
        soil_moisture_percent: Number(form.soil_moisture_percent),
        temperature_c: Number(form.temperature_c),
        humidity_percent: Number(form.humidity_percent),
        rainfall_history_mm: Number(form.rainfall_history_mm),
        forecast_rainfall_mm: Number(form.forecast_rainfall_mm),
      });
      setActive(res.data);
      load();
    } catch (e: any) {
      setErr(e.response?.data?.message || "Please ensure a valid farm and all parameters are supplied.");
    }
  };

  return (
    <DashboardLayout title="Smart Irrigation Recommendation Engine">
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        <div className="lg:col-span-5 agri-card p-5">
          <h2 className="text-sm font-bold text-agri-forest mb-3 flex items-center gap-2">
            <Droplets className="h-4 w-4 text-agri-primary" /> Crop, Soil &amp; Weather Inputs
          </h2>
          {err && <p className="mb-3 rounded bg-red-50 p-2.5 text-xs text-red-700">{err}</p>}
          <form onSubmit={submit} className="space-y-3 text-xs">
            <div>
              <label className="font-semibold block mb-1">Select Farm *</label>
              <select required value={form.farm} onChange={(e) => setForm({ ...form, farm: e.target.value })} className="agri-input">
                {farms.map((f) => <option key={f.id} value={f.id}>{f.farm_name}</option>)}
              </select>
            </div>
            <div className="grid grid-cols-2 gap-2.5">
              <div>
                <label className="font-semibold block mb-1">Crop</label>
                <select value={form.crop_name} onChange={(e) => setForm({ ...form, crop_name: e.target.value })} className="agri-input">
                  {["Cotton", "Rice", "Maize", "Wheat", "Chilli", "Turmeric", "Groundnut", "Sugarcane", "Tomato"].map((c) => <option key={c}>{c}</option>)}
                </select>
              </div>
              <div>
                <label className="font-semibold block mb-1">Growth Stage</label>
                <select value={form.growth_stage} onChange={(e) => setForm({ ...form, growth_stage: e.target.value })} className="agri-input">
                  {["Initial", "Vegetative", "Flowering", "Maturity"].map((s) => <option key={s}>{s}</option>)}
                </select>
              </div>
            </div>
            <div className="grid grid-cols-3 gap-2">
              <div><label className="font-semibold block mb-1">Soil Moisture (%)</label><input type="number" step="0.1" required value={form.soil_moisture_percent} onChange={(e) => setForm({ ...form, soil_moisture_percent: e.target.value })} className="agri-input" /></div>
              <div><label className="font-semibold block mb-1">Temp (°C)</label><input type="number" step="0.1" required value={form.temperature_c} onChange={(e) => setForm({ ...form, temperature_c: e.target.value })} className="agri-input" /></div>
              <div><label className="font-semibold block mb-1">Humidity (%)</label><input type="number" step="0.1" required value={form.humidity_percent} onChange={(e) => setForm({ ...form, humidity_percent: e.target.value })} className="agri-input" /></div>
            </div>
            <div className="grid grid-cols-2 gap-2.5">
              <div><label className="font-semibold block mb-1">48h Past Rain (mm)</label><input type="number" step="0.1" value={form.rainfall_history_mm} onChange={(e) => setForm({ ...form, rainfall_history_mm: e.target.value })} className="agri-input" /></div>
              <div><label className="font-semibold block mb-1">Forecast Rain (mm)</label><input type="number" step="0.1" value={form.forecast_rainfall_mm} onChange={(e) => setForm({ ...form, forecast_rainfall_mm: e.target.value })} className="agri-input" /></div>
            </div>
            <div className="grid grid-cols-3 gap-2">
              <div>
                <label className="font-semibold block mb-1">Soil Type</label>
                <select value={form.soil_type} onChange={(e) => setForm({ ...form, soil_type: e.target.value })} className="agri-input">
                  {SOIL_TYPES.map((s) => <option key={s}>{s}</option>)}
                </select>
              </div>
              <div>
                <label className="font-semibold block mb-1">Method</label>
                <select value={form.irrigation_method} onChange={(e) => setForm({ ...form, irrigation_method: e.target.value })} className="agri-input">
                  {IRRIGATION_TYPES.map((s) => <option key={s}>{s}</option>)}
                </select>
              </div>
              <div>
                <label className="font-semibold block mb-1">Water Supply</label>
                <select value={form.water_availability} onChange={(e) => setForm({ ...form, water_availability: e.target.value })} className="agri-input">
                  <option value="ABUNDANT">Abundant</option>
                  <option value="MODERATE">Moderate</option>
                  <option value="SCARCE">Scarce</option>
                </select>
              </div>
            </div>
            <button type="submit" className="agri-btn-primary w-full py-2.5">Compute Irrigation Schedule</button>
          </form>
        </div>

        <div className="lg:col-span-7 space-y-5">
          {active && (
            <div className="agri-card p-5 space-y-4">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div>
                  <span className="text-xs text-agri-subink">{active.farm_name} • {active.crop_name} ({active.growth_stage})</span>
                  <h2 className="text-xl font-bold text-agri-forest">
                    {active.estimated_water_mm} mm ({Number(active.estimated_water_liters_per_ha).toLocaleString("en-IN")} L/ha)
                  </h2>
                </div>
                <div className="flex items-center gap-2">
                  <StatusBadge status={active.requirement_level} />
                  <button type="button" onClick={() => downloadAuthorizedFile(`/agriculture/irrigation/${active.id}/export_report/?format=pdf`, `irrigation_${active.id}.pdf`)} className="agri-btn-secondary py-1 px-2.5 text-xs">
                    <Download className="h-3.5 w-3.5" /> PDF
                  </button>
                </div>
              </div>
              <div className="rounded-lg bg-agri-mutedGreen/60 border border-agri-primary/20 p-3 text-xs space-y-1">
                <p><strong>Recommended Timing:</strong> {active.recommended_timing}</p>
                <p><strong>Rainfall Adjustment:</strong> {active.rainfall_adjustment_note}</p>
              </div>
              <ul className="list-disc pl-5 text-xs text-agri-subink space-y-1">
                {(active.conservation_tips || []).map((t: string, i: number) => <li key={i}>{t}</li>)}
              </ul>
            </div>
          )}

          <div className="agri-card p-5">
            <h3 className="text-sm font-bold text-agri-forest mb-2">Irrigation History</h3>
            <div className="space-y-2 text-xs">
              {history.map((h) => (
                <button type="button" key={h.id} onClick={() => setActive(h)} className="w-full text-left border border-agri-border rounded-lg p-2.5 hover:bg-agri-cream flex justify-between items-center">
                  <span><strong>{h.crop_name}</strong> ({h.growth_stage}) — {h.estimated_water_mm} mm</span>
                  <StatusBadge status={h.requirement_level} />
                </button>
              ))}
            </div>
          </div>
        </div>
      </div>
    </DashboardLayout>
  );
};
