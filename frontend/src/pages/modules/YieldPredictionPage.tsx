import React, { useEffect, useState } from "react";
import { AlertCircle, BarChart3, Download } from "lucide-react";
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { DashboardLayout } from "../../components/DashboardLayout";
import { api, downloadAuthorizedFile } from "../../lib/api";
import { INDIAN_STATES, SEASONS, SOIL_TYPES } from "../../lib/constants";

const CROPS = ["Cotton", "Rice", "Maize", "Wheat", "Chilli", "Turmeric", "Groundnut", "Chickpea", "Soybean", "Sugarcane"];

export const YieldPredictionPage: React.FC = () => {
  const [farms, setFarms] = useState<any[]>([]);
  const [history, setHistory] = useState<any[]>([]);
  const [active, setActive] = useState<any>(null);
  const [form, setForm] = useState({
    farm: "",
    state: "Telangana",
    crop: "Cotton",
    season: "Kharif",
    soil_type: "Black",
    N: "92",
    P: "44",
    K: "41",
    ph: "6.8",
    rainfall: "90",
    temperature: "27",
    humidity: "66",
    irrigation_available: "true",
    area_ha: "1.82",
    historical_regional_yield: "2.1",
  });
  const [loading, setLoading] = useState(false);

  const load = () => {
    api.get("/agriculture/farms/").then((r) => setFarms(r.data.results || r.data || [])).catch(() => {});
    api.get("/intelligence/yield-predictions/").then((r) => {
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
    setLoading(true);
    try {
      const payload: any = {
        ...form,
        N: Number(form.N),
        P: Number(form.P),
        K: Number(form.K),
        ph: Number(form.ph),
        rainfall: Number(form.rainfall),
        temperature: Number(form.temperature),
        humidity: Number(form.humidity),
        irrigation_available: form.irrigation_available === "true",
        area_ha: Number(form.area_ha),
        historical_regional_yield: form.historical_regional_yield ? Number(form.historical_regional_yield) : null,
      };
      if (!payload.farm) delete payload.farm;
      const res = await api.post("/intelligence/yield-predictions/", payload);
      setActive(res.data);
      load();
    } finally {
      setLoading(false);
    }
  };

  const compareChart = active
    ? [
        { name: "Predicted Yield (t/ha)", value: active.predicted_yield_t_per_ha },
        { name: "Historical Regional (t/ha)", value: active.historical_regional_yield || 0 },
      ]
    : [];

  return (
    <DashboardLayout title="Crop Yield Prediction (ML Regression)">
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        <div className="lg:col-span-5 agri-card p-5">
          <h2 className="text-sm font-bold text-agri-forest mb-3 flex items-center gap-2">
            <BarChart3 className="h-4 w-4 text-agri-primary" /> Yield Estimation Parameters
          </h2>
          <form onSubmit={submit} className="space-y-3 text-xs">
            <div className="grid grid-cols-2 gap-2.5">
              <div>
                <label className="font-semibold block mb-1">Crop</label>
                <select value={form.crop} onChange={(e) => setForm({ ...form, crop: e.target.value })} className="agri-input">
                  {CROPS.map((c) => <option key={c} value={c}>{c}</option>)}
                </select>
              </div>
              <div>
                <label className="font-semibold block mb-1">State</label>
                <select value={form.state} onChange={(e) => setForm({ ...form, state: e.target.value })} className="agri-input">
                  {INDIAN_STATES.map((s) => <option key={s} value={s}>{s}</option>)}
                </select>
              </div>
            </div>
            <div className="grid grid-cols-3 gap-2">
              <div>
                <label className="font-semibold block mb-1">Season</label>
                <select value={form.season} onChange={(e) => setForm({ ...form, season: e.target.value })} className="agri-input">
                  {SEASONS.map((s) => <option key={s} value={s}>{s}</option>)}
                </select>
              </div>
              <div>
                <label className="font-semibold block mb-1">Soil Type</label>
                <select value={form.soil_type} onChange={(e) => setForm({ ...form, soil_type: e.target.value })} className="agri-input">
                  {SOIL_TYPES.map((s) => <option key={s} value={s}>{s}</option>)}
                </select>
              </div>
              <div>
                <label className="font-semibold block mb-1">Area (ha)</label>
                <input type="number" step="0.01" required value={form.area_ha} onChange={(e) => setForm({ ...form, area_ha: e.target.value })} className="agri-input" />
              </div>
            </div>
            <div className="grid grid-cols-4 gap-2">
              <div><label className="font-semibold block mb-1">N</label><input type="number" required value={form.N} onChange={(e) => setForm({ ...form, N: e.target.value })} className="agri-input" /></div>
              <div><label className="font-semibold block mb-1">P</label><input type="number" required value={form.P} onChange={(e) => setForm({ ...form, P: e.target.value })} className="agri-input" /></div>
              <div><label className="font-semibold block mb-1">K</label><input type="number" required value={form.K} onChange={(e) => setForm({ ...form, K: e.target.value })} className="agri-input" /></div>
              <div><label className="font-semibold block mb-1">pH</label><input type="number" step="0.1" required value={form.ph} onChange={(e) => setForm({ ...form, ph: e.target.value })} className="agri-input" /></div>
            </div>
            <div className="grid grid-cols-3 gap-2">
              <div><label className="font-semibold block mb-1">Rainfall (mm)</label><input type="number" required value={form.rainfall} onChange={(e) => setForm({ ...form, rainfall: e.target.value })} className="agri-input" /></div>
              <div><label className="font-semibold block mb-1">Temp (°C)</label><input type="number" step="0.1" required value={form.temperature} onChange={(e) => setForm({ ...form, temperature: e.target.value })} className="agri-input" /></div>
              <div><label className="font-semibold block mb-1">Humidity (%)</label><input type="number" required value={form.humidity} onChange={(e) => setForm({ ...form, humidity: e.target.value })} className="agri-input" /></div>
            </div>
            <div className="grid grid-cols-2 gap-2.5">
              <div>
                <label className="font-semibold block mb-1">Irrigation Available</label>
                <select value={form.irrigation_available} onChange={(e) => setForm({ ...form, irrigation_available: e.target.value })} className="agri-input">
                  <option value="true">Yes (Irrigated)</option>
                  <option value="false">No (Rainfed)</option>
                </select>
              </div>
              <div>
                <label className="font-semibold block mb-1">Historical Yield (t/ha)</label>
                <input type="number" step="0.1" value={form.historical_regional_yield} onChange={(e) => setForm({ ...form, historical_regional_yield: e.target.value })} className="agri-input" />
              </div>
            </div>
            {farms.length > 0 && (
              <div>
                <label className="font-semibold block mb-1">Link Farm (optional)</label>
                <select value={form.farm} onChange={(e) => setForm({ ...form, farm: e.target.value })} className="agri-input">
                  <option value="">— Standalone Estimate —</option>
                  {farms.map((f) => <option key={f.id} value={f.id}>{f.farm_name}</option>)}
                </select>
              </div>
            )}
            <button type="submit" disabled={loading} className="agri-btn-primary w-full py-2.5">
              {loading ? "Computing Yield Regression..." : "Predict Estimated Yield"}
            </button>
          </form>
        </div>

        <div className="lg:col-span-7 space-y-5">
          {active && (
            <div className="agri-card p-5 space-y-4">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div>
                  <span className="text-xs text-agri-subink">{active.model_name} ({active.model_version})</span>
                  <h2 className="text-xl font-bold text-agri-forest">
                    {active.crop_name}: {active.predicted_yield_t_per_ha} tonnes/ha
                  </h2>
                </div>
                <div className="flex gap-2">
                  <button type="button" onClick={() => downloadAuthorizedFile(`/intelligence/yield-predictions/${active.id}/export_report/?format=pdf`, `yield_${active.id}.pdf`)} className="agri-btn-secondary py-1.5 px-3 text-xs">
                    <Download className="h-3.5 w-3.5" /> PDF
                  </button>
                  <button type="button" onClick={() => downloadAuthorizedFile(`/intelligence/yield-predictions/${active.id}/export_report/?format=csv`, `yield_${active.id}.csv`)} className="agri-btn-secondary py-1.5 px-3 text-xs">
                    <Download className="h-3.5 w-3.5" /> CSV
                  </button>
                </div>
              </div>

              <div className="grid grid-cols-3 gap-3 text-xs">
                <div className="rounded-lg bg-agri-cream p-3 border border-agri-border">
                  <p className="text-agri-subink">Total Farm Production</p>
                  <p className="text-lg font-bold text-agri-forest">{active.estimated_total_tonnes} t</p>
                </div>
                <div className="rounded-lg bg-agri-cream p-3 border border-agri-border">
                  <p className="text-agri-subink">90% Uncertainty Interval</p>
                  <p className="text-sm font-bold text-agri-primary">
                    {active.confidence_interval?.length === 2 ? `${active.confidence_interval[0]} – ${active.confidence_interval[1]} t/ha` : "N/A"}
                  </p>
                </div>
                <div className="rounded-lg bg-agri-cream p-3 border border-agri-border">
                  <p className="text-agri-subink">Historical Regional Ref.</p>
                  <p className="text-lg font-bold text-agri-ink">{active.historical_regional_yield} t/ha</p>
                </div>
              </div>

              <div className="h-44">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={compareChart}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#E2E0D8" />
                    <XAxis dataKey="name" tick={{ fontSize: 11 }} />
                    <YAxis tick={{ fontSize: 11 }} />
                    <Tooltip />
                    <Bar dataKey="value" fill="#2E7D32" radius={[4, 4, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>

              <div className="flex items-start gap-2 rounded-lg border border-amber-200 bg-amber-50 p-3 text-[11px] text-amber-900">
                <AlertCircle className="h-4 w-4 shrink-0 mt-0.5" />
                <span>Estimated statistical yield only based on supplied soil &amp; weather features — not a guaranteed harvest outcome.</span>
              </div>
            </div>
          )}

          <div className="agri-card p-5">
            <h3 className="text-sm font-bold text-agri-forest mb-2">Previous Yield Estimates</h3>
            <div className="space-y-2 text-xs">
              {history.slice(0, 5).map((h) => (
                <button
                  type="button"
                  key={h.id}
                  onClick={() => setActive(h)}
                  className="w-full text-left border border-agri-border rounded-lg p-2.5 hover:bg-agri-cream flex justify-between"
                >
                  <span><strong>{h.crop_name}</strong> ({h.season}) — {h.predicted_yield_t_per_ha} t/ha</span>
                  <span className="text-agri-subink">{h.area_ha} ha → {h.estimated_total_tonnes} t</span>
                </button>
              ))}
            </div>
          </div>
        </div>
      </div>
    </DashboardLayout>
  );
};
