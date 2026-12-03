import React, { useEffect, useState } from "react";
import { Download, Leaf, Sparkles } from "lucide-react";
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { DashboardLayout } from "../../components/DashboardLayout";
import { StatusBadge } from "../../components/StatusBadge";
import { api, downloadAuthorizedFile } from "../../lib/api";
import { SEASONS, SOIL_TYPES } from "../../lib/constants";

export const CropRecommendationPage: React.FC = () => {
  const [farms, setFarms] = useState<any[]>([]);
  const [cropsCatalog, setCropsCatalog] = useState<any[]>([]);
  const [history, setHistory] = useState<any[]>([]);
  const [activeResult, setActiveResult] = useState<any>(null);
  const [form, setForm] = useState({
    farm: "",
    N: "90",
    P: "42",
    K: "43",
    temperature: "25",
    humidity: "78",
    ph: "6.5",
    rainfall: "100",
    soil_type: "Loamy",
    season: "Kharif",
  });
  const [loading, setLoading] = useState(false);
  const [err, setErr] = useState("");

  const load = () => {
    api.get("/agriculture/farms/").then((r) => setFarms(r.data.results || r.data || [])).catch(() => {});
    api.get("/agriculture/crops/").then((r) => setCropsCatalog(r.data.results || r.data || [])).catch(() => {});
    api.get("/intelligence/crop-recommendations/").then((r) => {
      const list = r.data.results || r.data || [];
      setHistory(list);
      if (list.length > 0 && !activeResult) setActiveResult(list[0]);
    });
  };

  useEffect(() => {
    load();
  }, []);

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    setErr("");
    try {
      const payload: any = {
        N: Number(form.N),
        P: Number(form.P),
        K: Number(form.K),
        temperature: Number(form.temperature),
        humidity: Number(form.humidity),
        ph: Number(form.ph),
        rainfall: Number(form.rainfall),
        soil_type: form.soil_type,
        season: form.season,
      };
      if (form.farm) payload.farm = Number(form.farm);
      const res = await api.post("/intelligence/crop-recommendations/", payload);
      setActiveResult(res.data);
      load();
    } catch (e: any) {
      setErr(e.response?.data?.message || "Prediction failed. Verify all required parameters.");
    } finally {
      setLoading(false);
    }
  };

  const enrichCropMeta = (cropName: string) =>
    cropsCatalog.find((c) => c.name.toLowerCase() === cropName.toLowerCase());

  return (
    <DashboardLayout title="ML Crop Recommendation Engine">
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        <div className="lg:col-span-4 agri-card p-5">
          <h2 className="text-sm font-bold text-agri-forest mb-3 flex items-center gap-2">
            <Sparkles className="h-4 w-4 text-agri-accentWarm" /> Soil &amp; Climate Inputs
          </h2>
          {err && <p className="mb-3 rounded bg-red-50 p-2.5 text-xs text-red-700">{err}</p>}
          <form onSubmit={submit} className="space-y-3 text-xs">
            {farms.length > 0 && (
              <div>
                <label className="font-semibold block mb-1">Link Farm (optional)</label>
                <select value={form.farm} onChange={(e) => setForm({ ...form, farm: e.target.value })} className="agri-input">
                  <option value="">— Ad-hoc Simulation —</option>
                  {farms.map((f) => <option key={f.id} value={f.id}>{f.farm_name}</option>)}
                </select>
              </div>
            )}
            <div className="grid grid-cols-3 gap-2">
              <div><label className="font-semibold block mb-1">N (kg/ha)</label><input type="number" step="0.1" required value={form.N} onChange={(e) => setForm({ ...form, N: e.target.value })} className="agri-input" /></div>
              <div><label className="font-semibold block mb-1">P (kg/ha)</label><input type="number" step="0.1" required value={form.P} onChange={(e) => setForm({ ...form, P: e.target.value })} className="agri-input" /></div>
              <div><label className="font-semibold block mb-1">K (kg/ha)</label><input type="number" step="0.1" required value={form.K} onChange={(e) => setForm({ ...form, K: e.target.value })} className="agri-input" /></div>
            </div>
            <div className="grid grid-cols-2 gap-2.5">
              <div><label className="font-semibold block mb-1">Temperature (°C)</label><input type="number" step="0.1" required value={form.temperature} onChange={(e) => setForm({ ...form, temperature: e.target.value })} className="agri-input" /></div>
              <div><label className="font-semibold block mb-1">Humidity (%)</label><input type="number" step="0.1" required value={form.humidity} onChange={(e) => setForm({ ...form, humidity: e.target.value })} className="agri-input" /></div>
              <div><label className="font-semibold block mb-1">Soil pH</label><input type="number" step="0.1" required value={form.ph} onChange={(e) => setForm({ ...form, ph: e.target.value })} className="agri-input" /></div>
              <div><label className="font-semibold block mb-1">Rainfall (mm)</label><input type="number" step="0.1" required value={form.rainfall} onChange={(e) => setForm({ ...form, rainfall: e.target.value })} className="agri-input" /></div>
            </div>
            <div className="grid grid-cols-2 gap-2.5">
              <div>
                <label className="font-semibold block mb-1">Soil Type</label>
                <select value={form.soil_type} onChange={(e) => setForm({ ...form, soil_type: e.target.value })} className="agri-input">
                  {SOIL_TYPES.map((s) => <option key={s} value={s}>{s}</option>)}
                </select>
              </div>
              <div>
                <label className="font-semibold block mb-1">Season</label>
                <select value={form.season} onChange={(e) => setForm({ ...form, season: e.target.value })} className="agri-input">
                  {SEASONS.map((s) => <option key={s} value={s}>{s}</option>)}
                </select>
              </div>
            </div>
            <button type="submit" disabled={loading} className="agri-btn-primary w-full py-2.5">
              {loading ? "Running Trained ML Model..." : "Predict Optimal Crops"}
            </button>
          </form>
        </div>

        <div className="lg:col-span-8 space-y-5">
          {activeResult && (
            <div className="agri-card p-5 space-y-4">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div>
                  <span className="text-xs font-semibold text-agri-subink">Top ML Recommendation ({activeResult.model_name} • {activeResult.model_version})</span>
                  <h2 className="text-xl font-bold text-agri-forest flex items-center gap-2">
                    <Leaf className="h-5 w-5 text-agri-primary" />
                    {activeResult.top_crop} — {activeResult.confidence_percent}% Confidence
                  </h2>
                </div>
                <div className="flex gap-2">
                  <button type="button" onClick={() => downloadAuthorizedFile(`/intelligence/crop-recommendations/${activeResult.id}/export_report/?format=pdf`, `crop_rec_${activeResult.id}.pdf`)} className="agri-btn-secondary py-1.5 px-3 text-xs">
                    <Download className="h-3.5 w-3.5" /> PDF
                  </button>
                  <button type="button" onClick={() => downloadAuthorizedFile(`/intelligence/crop-recommendations/${activeResult.id}/export_report/?format=csv`, `crop_rec_${activeResult.id}.csv`)} className="agri-btn-secondary py-1.5 px-3 text-xs">
                    <Download className="h-3.5 w-3.5" /> CSV
                  </button>
                </div>
              </div>

              {/* Ranked Crop Comparison Interface */}
              <div className="overflow-x-auto">
                <table className="w-full text-xs text-left">
                  <thead className="bg-agri-beige text-agri-forest">
                    <tr>
                      <th className="p-2.5">Rank</th>
                      <th className="p-2.5">Crop</th>
                      <th className="p-2.5">Confidence</th>
                      <th className="p-2.5">Suitability</th>
                      <th className="p-2.5">Season &amp; Duration</th>
                      <th className="p-2.5">Water Need</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-agri-border">
                    {(activeResult.ranked_crops || []).map((rc: any) => {
                      const meta = enrichCropMeta(rc.crop);
                      return (
                        <tr key={rc.rank}>
                          <td className="p-2.5 font-bold">#{rc.rank}</td>
                          <td className="p-2.5 font-semibold text-agri-forest">{rc.crop}</td>
                          <td className="p-2.5 font-semibold text-agri-primary">{rc.confidence_percent}%</td>
                          <td className="p-2.5"><StatusBadge status={rc.suitability_band === "High" ? "VERIFIED" : "MODERATE"} label={rc.suitability_band} /></td>
                          <td className="p-2.5 text-agri-subink">{meta ? `${meta.growing_seasons} (${meta.duration_days_min}-${meta.duration_days_max}d)` : "Regional Profile"}</td>
                          <td className="p-2.5 text-agri-subink">{meta ? meta.water_requirement_mm : "Moderate"}</td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>

              {/* Feature Contribution Chart */}
              <div>
                <h3 className="text-xs font-bold text-agri-forest mb-2">Model Contributing Feature Importances</h3>
                <div className="h-44">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={activeResult.contributing_features || []} layout="vertical">
                      <CartesianGrid strokeDasharray="3 3" stroke="#E2E0D8" />
                      <XAxis type="number" tick={{ fontSize: 10 }} />
                      <YAxis dataKey="feature" type="category" width={90} tick={{ fontSize: 10 }} />
                      <Tooltip />
                      <Bar dataKey="importance" fill="#2E7D32" radius={[0, 4, 4, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              </div>

              {activeResult.limitations?.length > 0 && (
                <p className="text-[11px] bg-amber-50 border border-amber-200 rounded p-2.5 text-amber-900">
                  <strong>Input Notes:</strong> {activeResult.limitations.join(" ")}
                </p>
              )}
            </div>
          )}

          <div className="agri-card p-5">
            <h3 className="text-sm font-bold text-agri-forest mb-2">Previous Prediction History</h3>
            <div className="space-y-2 text-xs">
              {history.slice(0, 6).map((h) => (
                <button
                  type="button"
                  key={h.id}
                  onClick={() => setActiveResult(h)}
                  className="w-full text-left border border-agri-border rounded-lg p-2.5 hover:bg-agri-cream flex items-center justify-between"
                >
                  <span><strong>{h.top_crop}</strong> ({h.confidence_percent}%) — N:{h.input_params?.N}, P:{h.input_params?.P}, K:{h.input_params?.K}</span>
                  <StatusBadge status={h.agronomist_validated ? "VERIFIED" : "TRAINED"} label={h.agronomist_validated ? "Validated" : "ML Run"} />
                </button>
              ))}
            </div>
          </div>
        </div>
      </div>
    </DashboardLayout>
  );
};
