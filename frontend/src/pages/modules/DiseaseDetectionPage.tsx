import React, { useEffect, useState } from "react";
import { AlertTriangle, Download, ScanLine, Upload } from "lucide-react";
import { DashboardLayout } from "../../components/DashboardLayout";
import { StatusBadge } from "../../components/StatusBadge";
import { api, downloadAuthorizedFile } from "../../lib/api";

export const DiseaseDetectionPage: React.FC = () => {
  const [farms, setFarms] = useState<any[]>([]);
  const [history, setHistory] = useState<any[]>([]);
  const [active, setActive] = useState<any>(null);
  const [file, setFile] = useState<File | null>(null);
  const [preview, setPreview] = useState<string>("");
  const [farmId, setFarmId] = useState("");
  const [loading, setLoading] = useState(false);
  const [err, setErr] = useState("");

  const load = () => {
    api.get("/agriculture/farms/").then((r) => setFarms(r.data.results || r.data || [])).catch(() => {});
    api.get("/intelligence/disease-detections/").then((r) => {
      const list = r.data.results || r.data || [];
      setHistory(list);
      if (list.length > 0 && !active) setActive(list[0]);
    });
  };

  useEffect(() => {
    load();
  }, []);

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const chosen = e.target.files?.[0] || null;
    setFile(chosen);
    if (chosen) {
      setPreview(URL.createObjectURL(chosen));
    } else {
      setPreview("");
    }
  };

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!file) return;
    setLoading(true);
    setErr("");
    try {
      const fd = new FormData();
      fd.append("leaf_image", file);
      if (farmId) fd.append("farm", farmId);
      const res = await api.post("/intelligence/disease-detections/", fd);
      setActive(res.data);
      load();
    } catch (e: any) {
      setErr(e.response?.data?.message || "Invalid image or classification error.");
    } finally {
      setLoading(false);
    }
  };

  const requestReview = async (id: number) => {
    const res = await api.post(`/intelligence/disease-detections/${id}/request_review/`);
    setActive(res.data);
    load();
  };

  return (
    <DashboardLayout title="Plant Disease Detection (Computer Vision)">
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        <div className="lg:col-span-5 agri-card p-5 space-y-4">
          <h2 className="text-sm font-bold text-agri-forest flex items-center gap-2">
            <ScanLine className="h-4 w-4 text-agri-accentWarm" /> Upload Leaf Photograph
          </h2>
          <p className="text-xs text-agri-subink">
            Supported: JPG, PNG, WEBP up to 5 MB. Ensure the leaf fills the frame in clear daylight.
          </p>
          {err && <p className="rounded bg-red-50 p-2.5 text-xs text-red-700">{err}</p>}
          <form onSubmit={submit} className="space-y-3 text-xs">
            {farms.length > 0 && (
              <div>
                <label className="font-semibold block mb-1">Link Farm (optional)</label>
                <select value={farmId} onChange={(e) => setFarmId(e.target.value)} className="agri-input">
                  <option value="">— Select Farm —</option>
                  {farms.map((f) => <option key={f.id} value={f.id}>{f.farm_name}</option>)}
                </select>
              </div>
            )}

            <label className="flex flex-col items-center justify-center border-2 border-dashed border-agri-border rounded-xl p-5 bg-agri-cream cursor-pointer hover:border-agri-primary">
              <Upload className="h-6 w-6 text-agri-primary mb-2" />
              <span className="font-semibold text-agri-forest">{file ? file.name : "Click to select leaf photo"}</span>
              <input type="file" accept=".jpg,.jpeg,.png,.webp" onChange={handleFileChange} className="hidden" />
            </label>

            {preview && (
              <div className="rounded-lg overflow-hidden border border-agri-border bg-white p-2">
                <img src={preview} alt="Leaf preview" className="max-h-52 mx-auto rounded object-contain" />
              </div>
            )}

            <button type="submit" disabled={!file || loading} className="agri-btn-primary w-full py-2.5">
              {loading ? "Running CV Feature Classifier..." : "Analyze Leaf Image"}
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
                    {active.detected_crop} — {active.possible_condition} ({active.confidence_percent}%)
                  </h2>
                </div>
                <div className="flex gap-2">
                  <StatusBadge status={active.is_healthy ? "HEALTHY" : "HIGH"} label={active.is_healthy ? "Healthy Leaf" : "Potential Issue"} />
                  <button type="button" onClick={() => downloadAuthorizedFile(`/intelligence/disease-detections/${active.id}/export_report/?format=pdf`, `disease_${active.id}.pdf`)} className="agri-btn-secondary py-1 px-2.5 text-xs">
                    <Download className="h-3.5 w-3.5" /> PDF
                  </button>
                </div>
              </div>

              {active.uncertainty_warning && (
                <div className="rounded-lg border border-amber-300 bg-amber-50 p-3 text-xs text-amber-900 flex items-start gap-2">
                  <AlertTriangle className="h-4 w-4 shrink-0 mt-0.5" />
                  <div>
                    <p className="font-bold">Uncertainty / Image Quality Warning</p>
                    <p>{active.uncertainty_warning}</p>
                  </div>
                </div>
              )}

              <div className="grid grid-cols-3 gap-2 text-xs">
                {(active.top_predictions || []).map((tp: any) => (
                  <div key={tp.class_key} className="rounded-lg bg-agri-cream border border-agri-border p-2.5">
                    <p className="font-semibold text-agri-forest">{tp.crop}: {tp.condition}</p>
                    <p className="text-agri-primary font-bold">{tp.probability_percent}%</p>
                  </div>
                ))}
              </div>

              {active.knowledge && (
                <div className="rounded-lg bg-agri-mutedGreen/50 border border-agri-primary/20 p-3.5 text-xs space-y-1.5">
                  <p><strong>General Symptoms:</strong> {active.knowledge.symptoms}</p>
                  <p><strong>Suggested Management Practices:</strong> {active.knowledge.management_practices}</p>
                  <p><strong>When to Consult Agronomist:</strong> {active.knowledge.when_to_consult_expert}</p>
                </div>
              )}

              <div className="flex flex-wrap items-center justify-between gap-2 pt-2 border-t border-agri-border text-xs">
                <span className="text-agri-subink">Screening result only — never treat as a definitive laboratory diagnosis.</span>
                {!active.agronomist_reviewed ? (
                  <button type="button" onClick={() => requestReview(active.id)} className="agri-btn-secondary py-1 px-3 text-xs">
                    {active.review_requested ? "Expert Review Requested" : "Request Agronomist Review"}
                  </button>
                ) : (
                  <StatusBadge status="VERIFIED" label="Agronomist Reviewed" />
                )}
              </div>
              {active.agronomist_notes && (
                <p className="text-xs bg-emerald-50 border border-emerald-200 rounded p-2.5 text-emerald-900">
                  <strong>Agronomist Note:</strong> {active.agronomist_notes}
                </p>
              )}
            </div>
          )}

          <div className="agri-card p-5">
            <h3 className="text-sm font-bold text-agri-forest mb-2">Previous Leaf Scans</h3>
            <div className="space-y-2 text-xs">
              {history.map((h) => (
                <button
                  type="button"
                  key={h.id}
                  onClick={() => setActive(h)}
                  className="w-full text-left border border-agri-border rounded-lg p-2.5 hover:bg-agri-cream flex justify-between items-center"
                >
                  <span><strong>{h.detected_crop}</strong> — {h.possible_condition} ({h.confidence_percent}%)</span>
                  <StatusBadge status={h.agronomist_reviewed ? "VERIFIED" : "PENDING"} label={h.agronomist_reviewed ? "Reviewed" : "Screening"} />
                </button>
              ))}
            </div>
          </div>
        </div>
      </div>
    </DashboardLayout>
  );
};
