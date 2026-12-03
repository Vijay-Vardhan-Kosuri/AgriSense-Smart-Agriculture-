import React, { useEffect, useState } from "react";
import { CheckCircle2, Cpu, Database, Download, RefreshCw, Upload } from "lucide-react";
import { DashboardLayout } from "../../components/DashboardLayout";
import { StatusBadge } from "../../components/StatusBadge";
import { api, downloadAuthorizedFile } from "../../lib/api";
import { useAuth } from "../../lib/auth";

export const MLStudioPage: React.FC = () => {
  const { hasRole } = useAuth();
  const isSuperAdmin = hasRole("SUPER_ADMIN");
  const [datasets, setDatasets] = useState<any[]>([]);
  const [versions, setVersions] = useState<any[]>([]);
  const [logs, setLogs] = useState<any[]>([]);
  const [taskType, setTaskType] = useState("CROP_RECOMMENDATION");
  const [csvFile, setCsvFile] = useState<File | null>(null);
  const [dsName, setDsName] = useState("");
  const [retraining, setRetraining] = useState(false);
  const [msg, setMsg] = useState("");

  const load = () => {
    api.get("/intelligence/datasets/").then((r) => setDatasets(r.data.results || r.data || []));
    api.get("/intelligence/model-versions/").then((r) => setVersions(r.data.results || r.data || []));
    api.get("/intelligence/prediction-logs/").then((r) => setLogs(r.data.results || r.data || []));
  };

  useEffect(() => {
    load();
  }, []);

  const uploadDataset = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!csvFile) return;
    const fd = new FormData();
    fd.append("file", csvFile);
    fd.append("name", dsName || csvFile.name);
    fd.append("task_type", taskType);
    await api.post("/intelligence/datasets/", fd);
    setMsg("Dataset uploaded & EDA inspected.");
    setCsvFile(null);
    setDsName("");
    load();
  };

  const cleanDataset = async (id: number) => {
    await api.post(`/intelligence/datasets/${id}/clean/`);
    setMsg("Dataset cleaned: duplicates removed, missing values imputed, outliers handled.");
    load();
  };

  const retrainModel = async () => {
    setRetraining(true);
    setMsg("");
    try {
      const res = await api.post("/intelligence/model-versions/retrain/", { task_type: taskType });
      setMsg(`Trained ${res.data.model_name} (${res.data.version_tag}) — submitted as PENDING_APPROVAL for Super Admin.`);
      load();
    } finally {
      setRetraining(false);
    }
  };

  const approveModel = async (id: number, decision: "APPROVE" | "REJECT") => {
    await api.post(`/intelligence/model-versions/${id}/approve_deployment/`, { decision });
    load();
  };

  return (
    <DashboardLayout title="ML Studio, Datasets & Model Governance">
      {msg && <div className="rounded-xl bg-agri-mutedGreen border border-agri-primary/30 p-3 text-xs font-medium text-agri-forest">{msg}</div>}

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        <div className="lg:col-span-5 agri-card p-5 space-y-4">
          <h2 className="text-sm font-bold text-agri-forest flex items-center gap-2">
            <Upload className="h-4 w-4 text-agri-primary" /> Upload Dataset &amp; Trigger Retraining
          </h2>
          <form onSubmit={uploadDataset} className="space-y-3 text-xs">
            <select value={taskType} onChange={(e) => setTaskType(e.target.value)} className="agri-input">
              <option value="CROP_RECOMMENDATION">Crop Recommendation</option>
              <option value="YIELD_PREDICTION">Crop Yield Prediction</option>
              <option value="DISEASE_DETECTION">Plant Disease Vision</option>
              <option value="PRICE_FORECASTING">Mandi Price Forecasting</option>
            </select>
            <input value={dsName} onChange={(e) => setDsName(e.target.value)} placeholder="Dataset Name" className="agri-input" />
            <input type="file" accept=".csv" onChange={(e) => setCsvFile(e.target.files?.[0] || null)} className="text-xs" />
            <div className="flex gap-2">
              <button type="submit" disabled={!csvFile} className="agri-btn-secondary">Upload CSV</button>
              <button type="button" onClick={retrainModel} disabled={retraining} className="agri-btn-primary">
                <RefreshCw className={`h-3.5 w-3.5 ${retraining ? "animate-spin" : ""}`} />
                {retraining ? "Retraining..." : "Retrain Selected Task"}
              </button>
            </div>
          </form>
        </div>

        <div className="lg:col-span-7 agri-card p-5">
          <h2 className="text-sm font-bold text-agri-forest mb-3 flex items-center gap-2">
            <Database className="h-4 w-4 text-agri-primary" /> Registered Datasets &amp; Quality Stats
          </h2>
          <div className="space-y-2.5 text-xs">
            {datasets.map((d) => (
              <div key={d.id} className="border border-agri-border rounded-lg p-3 flex flex-wrap items-center justify-between gap-2">
                <div>
                  <p className="font-bold text-agri-forest">{d.name} <span className="font-normal text-agri-subink">({d.task_type})</span></p>
                  <p className="text-agri-subink">Rows: {d.row_count} | Cols: {d.column_count} | Missing: {d.missing_count} | Duplicates: {d.duplicate_count}</p>
                </div>
                <button type="button" onClick={() => cleanDataset(d.id)} className="agri-btn-secondary py-1 px-2.5 text-[11px]">
                  Run Cleaning Pipeline
                </button>
              </div>
            ))}
          </div>
        </div>
      </div>

      <div className="agri-card p-5 overflow-x-auto">
        <h2 className="text-sm font-bold text-agri-forest mb-3 flex items-center gap-2">
          <Cpu className="h-4 w-4 text-agri-primary" /> Model Versions &amp; Deployment Workflow
        </h2>
        <table className="w-full text-xs text-left">
          <thead className="bg-agri-beige text-agri-forest">
            <tr>
              <th className="p-2.5">Model</th>
              <th className="p-2.5">Version</th>
              <th className="p-2.5">Status</th>
              <th className="p-2.5">Metrics Summary</th>
              <th className="p-2.5">Actions</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-agri-border">
            {versions.map((v) => (
              <tr key={v.id}>
                <td className="p-2.5 font-semibold">{v.model_name}</td>
                <td className="p-2.5">{v.version_tag}</td>
                <td className="p-2.5"><StatusBadge status={v.status} /></td>
                <td className="p-2.5 font-mono text-[11px]">{JSON.stringify(v.metrics_summary)}</td>
                <td className="p-2.5 flex flex-wrap gap-1.5">
                  <button type="button" onClick={() => downloadAuthorizedFile(`/intelligence/model-versions/${v.id}/export_evaluation/?format=pdf`, `model_eval_${v.id}.pdf`)} className="agri-btn-secondary py-1 px-2 text-[11px]">
                    <Download className="h-3 w-3" /> Report
                  </button>
                  {isSuperAdmin && v.status === "PENDING_APPROVAL" && (
                    <button type="button" onClick={() => approveModel(v.id, "APPROVE")} className="agri-btn-primary py-1 px-2 text-[11px]">
                      <CheckCircle2 className="h-3 w-3" /> Approve Deploy
                    </button>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <div className="agri-card p-5">
        <h2 className="text-sm font-bold text-agri-forest mb-3">Recent Prediction Inference Logs</h2>
        <div className="space-y-1.5 text-xs">
          {logs.slice(0, 10).map((l) => (
            <div key={l.id} className="flex justify-between border-b border-agri-border pb-1.5">
              <span><strong>{l.task_type}</strong> — {l.user_email} ({JSON.stringify(l.input_summary)})</span>
              <span className="text-agri-subink">{l.latency_ms} ms</span>
            </div>
          ))}
        </div>
      </div>
    </DashboardLayout>
  );
};
