import React, { useEffect, useState } from "react";
import { Download, FlaskConical } from "lucide-react";
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { DashboardLayout } from "../../components/DashboardLayout";
import { StatusBadge } from "../../components/StatusBadge";
import { api, downloadAuthorizedFile } from "../../lib/api";
import { SOIL_TYPES } from "../../lib/constants";

export const SoilAnalysisPage: React.FC = () => {
  const [farms, setFarms] = useState<any[]>([]);
  const [records, setRecords] = useState<any[]>([]);
  const [farmId, setFarmId] = useState("");
  const [n, setN] = useState("90");
  const [p, setP] = useState("42");
  const [k, setK] = useState("43");
  const [ph, setPh] = useState("6.5");
  const [ec, setEc] = useState("");
  const [oc, setOc] = useState("");
  const [moisture, setMoisture] = useState("");
  const [soilType, setSoilType] = useState("Loamy");
  const [source, setSource] = useState("LABORATORY");
  const [reportFile, setReportFile] = useState<File | null>(null);
  const [msg, setMsg] = useState("");
  const [err, setErr] = useState("");

  const load = () => {
    api.get("/agriculture/farms/").then((r) => {
      const list = r.data.results || r.data || [];
      setFarms(list);
      if (list.length > 0 && !farmId) setFarmId(String(list[0].id));
    });
    api.get("/agriculture/soil-records/").then((r) => setRecords(r.data.results || r.data || []));
  };

  useEffect(() => {
    load();
  }, []);

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    setMsg("");
    setErr("");
    const fd = new FormData();
    fd.append("farm", farmId);
    fd.append("nitrogen", n);
    fd.append("phosphorus", p);
    fd.append("potassium", k);
    fd.append("ph", ph);
    fd.append("soil_type", soilType);
    fd.append("measurement_source", source);
    if (ec) fd.append("electrical_conductivity", ec);
    if (oc) fd.append("organic_carbon", oc);
    if (moisture) fd.append("moisture_percent", moisture);
    if (reportFile) fd.append("lab_report_file", reportFile);

    try {
      await api.post("/agriculture/soil-records/", fd);
      setMsg("Soil analysis record saved and health score computed.");
      load();
    } catch (e: any) {
      setErr(e.response?.data?.message || "Failed to save soil record.");
    }
  };

  const latest = records[0];
  const npkChart = latest
    ? [
        { nutrient: "Nitrogen (N)", value: latest.nitrogen },
        { nutrient: "Phosphorus (P)", value: latest.phosphorus },
        { nutrient: "Potassium (K)", value: latest.potassium },
      ]
    : [];

  return (
    <DashboardLayout title="Soil Health & Nutrient Analysis">
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        <div className="lg:col-span-5 agri-card p-5">
          <h2 className="text-sm font-bold text-agri-forest mb-1 flex items-center gap-2">
            <FlaskConical className="h-4 w-4 text-agri-primary" /> Record Soil Parameters
          </h2>
          <p className="text-[11px] text-agri-subink mb-3">
            Optional parameters (EC, OC, moisture) are left blank if unmeasured — never fabricated.
          </p>
          {msg && <p className="mb-3 rounded bg-agri-mutedGreen p-2.5 text-xs text-agri-primary font-medium">{msg}</p>}
          {err && <p className="mb-3 rounded bg-red-50 p-2.5 text-xs text-red-700">{err}</p>}
          <form onSubmit={submit} className="space-y-3 text-xs">
            <div>
              <label className="font-semibold block mb-1">Select Farm *</label>
              <select required value={farmId} onChange={(e) => setFarmId(e.target.value)} className="agri-input">
                {farms.map((f) => <option key={f.id} value={f.id}>{f.farm_name}</option>)}
              </select>
            </div>
            <div className="grid grid-cols-2 gap-2.5">
              <div>
                <label className="font-semibold block mb-1">Measurement Source</label>
                <select value={source} onChange={(e) => setSource(e.target.value)} className="agri-input">
                  <option value="LABORATORY">Laboratory Measured</option>
                  <option value="ESTIMATED">Field Estimated</option>
                </select>
              </div>
              <div>
                <label className="font-semibold block mb-1">Soil Type</label>
                <select value={soilType} onChange={(e) => setSoilType(e.target.value)} className="agri-input">
                  {SOIL_TYPES.map((s) => <option key={s} value={s}>{s}</option>)}
                </select>
              </div>
            </div>
            <div className="grid grid-cols-2 gap-2.5">
              <div><label className="font-semibold block mb-1">Nitrogen N (kg/ha) *</label><input type="number" step="0.1" required value={n} onChange={(e) => setN(e.target.value)} className="agri-input" /></div>
              <div><label className="font-semibold block mb-1">Phosphorus P (kg/ha) *</label><input type="number" step="0.1" required value={p} onChange={(e) => setP(e.target.value)} className="agri-input" /></div>
              <div><label className="font-semibold block mb-1">Potassium K (kg/ha) *</label><input type="number" step="0.1" required value={k} onChange={(e) => setK(e.target.value)} className="agri-input" /></div>
              <div><label className="font-semibold block mb-1">Soil pH *</label><input type="number" step="0.1" required value={ph} onChange={(e) => setPh(e.target.value)} className="agri-input" /></div>
            </div>
            <div className="grid grid-cols-3 gap-2">
              <div><label className="font-semibold block mb-1">EC (dS/m)</label><input type="number" step="0.01" value={ec} onChange={(e) => setEc(e.target.value)} className="agri-input" placeholder="Optional" /></div>
              <div><label className="font-semibold block mb-1">OC (%)</label><input type="number" step="0.01" value={oc} onChange={(e) => setOc(e.target.value)} className="agri-input" placeholder="Optional" /></div>
              <div><label className="font-semibold block mb-1">Moisture (%)</label><input type="number" step="0.1" value={moisture} onChange={(e) => setMoisture(e.target.value)} className="agri-input" placeholder="Optional" /></div>
            </div>
            <div>
              <label className="font-semibold block mb-1">Upload Soil Lab Report (PDF/Image, max 5MB)</label>
              <input type="file" accept=".pdf,.png,.jpg,.jpeg" onChange={(e) => setReportFile(e.target.files?.[0] || null)} className="text-xs" />
            </div>
            <button type="submit" className="agri-btn-primary w-full">Analyze &amp; Save Soil Record</button>
          </form>
        </div>

        <div className="lg:col-span-7 space-y-5">
          {latest && (
            <div className="agri-card p-5">
              <div className="flex items-center justify-between mb-3">
                <h2 className="text-sm font-bold text-agri-forest">Latest Soil Health Visualization — {latest.farm_name}</h2>
                <StatusBadge status={latest.measurement_source === "LABORATORY" ? "VERIFIED" : "PENDING"} label={latest.measurement_source} />
              </div>
              <div className="h-48">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={npkChart}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#E2E0D8" />
                    <XAxis dataKey="nutrient" tick={{ fontSize: 11 }} />
                    <YAxis tick={{ fontSize: 11 }} />
                    <Tooltip />
                    <Bar dataKey="value" fill="#2E7D32" radius={[4, 4, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
              <div className="mt-3 rounded-lg bg-agri-cream p-3 border border-agri-border text-xs space-y-1">
                <p><strong>Soil Health Score:</strong> {latest.suitability_summary?.health_score ?? "—"}/100 | <strong>pH Status:</strong> {latest.suitability_summary?.ph_status}</p>
                <ul className="list-disc pl-4 text-agri-subink">
                  {(latest.suitability_summary?.recommendations || []).map((rec: string, i: number) => <li key={i}>{rec}</li>)}
                </ul>
              </div>
            </div>
          )}

          <div className="agri-card p-5">
            <h2 className="text-sm font-bold text-agri-forest mb-3">Historical Soil Records</h2>
            <div className="space-y-2.5 text-xs">
              {records.map((r) => (
                <div key={r.id} className="border border-agri-border rounded-lg p-3 flex flex-wrap items-center justify-between gap-2">
                  <div>
                    <p className="font-bold text-agri-forest">{r.farm_name} — N:{r.nitrogen} P:{r.phosphorus} K:{r.potassium} | pH {r.ph}</p>
                    <p className="text-agri-subink">Source: {r.measurement_source} • Score: {r.suitability_summary?.health_score ?? "—"}/100</p>
                  </div>
                  <div className="flex gap-2">
                    <button type="button" onClick={() => downloadAuthorizedFile(`/agriculture/soil-records/${r.id}/export_report/?format=pdf`, `soil_${r.id}.pdf`)} className="agri-btn-secondary py-1 px-2 text-[11px]">
                      <Download className="h-3 w-3" /> PDF
                    </button>
                    <button type="button" onClick={() => downloadAuthorizedFile(`/agriculture/soil-records/${r.id}/export_report/?format=csv`, `soil_${r.id}.csv`)} className="agri-btn-secondary py-1 px-2 text-[11px]">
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
