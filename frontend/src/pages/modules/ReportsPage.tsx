import React, { useEffect, useState } from "react";
import { Download, FileSpreadsheet } from "lucide-react";
import { DashboardLayout } from "../../components/DashboardLayout";
import { api, downloadAuthorizedFile } from "../../lib/api";
import { useAuth } from "../../lib/auth";

export const ReportsPage: React.FC = () => {
  const { hasRole } = useAuth();
  const [farms, setFarms] = useState<any[]>([]);
  const [recs, setRecs] = useState<any[]>([]);
  const [yields, setYields] = useState<any[]>([]);

  useEffect(() => {
    api.get("/agriculture/farms/").then((r) => setFarms(r.data.results || r.data || [])).catch(() => {});
    api.get("/intelligence/crop-recommendations/").then((r) => setRecs(r.data.results || r.data || [])).catch(() => {});
    api.get("/intelligence/yield-predictions/").then((r) => setYields(r.data.results || r.data || [])).catch(() => {});
  }, []);

  return (
    <DashboardLayout title="Authorized Reports & Exports (PDF / CSV)">
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6 text-xs">
        <div className="agri-card p-5 space-y-3">
          <h2 className="text-sm font-bold text-agri-forest flex items-center gap-2">
            <FileSpreadsheet className="h-4 w-4 text-agri-primary" /> Mandi Market Comparison Reports
          </h2>
          <p className="text-agri-subink">Download latest reported APMC mandi price comparisons across Indian states.</p>
          <div className="flex gap-2">
            <button type="button" onClick={() => downloadAuthorizedFile("/intelligence/market-prices/export_comparison/?format=pdf", "mandi_prices.pdf")} className="agri-btn-primary">
              <Download className="h-3.5 w-3.5" /> Download PDF
            </button>
            <button type="button" onClick={() => downloadAuthorizedFile("/intelligence/market-prices/export_comparison/?format=csv", "mandi_prices.csv")} className="agri-btn-secondary">
              <Download className="h-3.5 w-3.5" /> Download CSV
            </button>
          </div>
        </div>

        {farms.length > 0 && (
          <div className="agri-card p-5 space-y-2.5">
            <h2 className="text-sm font-bold text-agri-forest">Farm Profile Reports</h2>
            {farms.slice(0, 4).map((f) => (
              <div key={f.id} className="flex items-center justify-between border-b border-agri-border pb-2">
                <span className="font-medium">{f.farm_name}</span>
                <div className="flex gap-1.5">
                  <button type="button" onClick={() => downloadAuthorizedFile(`/agriculture/farms/${f.id}/export_report/?format=pdf`, `farm_${f.id}.pdf`)} className="agri-btn-secondary py-1 px-2 text-[11px]">PDF</button>
                  <button type="button" onClick={() => downloadAuthorizedFile(`/agriculture/farms/${f.id}/export_report/?format=csv`, `farm_${f.id}.csv`)} className="agri-btn-secondary py-1 px-2 text-[11px]">CSV</button>
                </div>
              </div>
            ))}
          </div>
        )}

        {recs.length > 0 && (
          <div className="agri-card p-5 space-y-2.5">
            <h2 className="text-sm font-bold text-agri-forest">Crop Recommendation Reports</h2>
            {recs.slice(0, 4).map((r) => (
              <div key={r.id} className="flex items-center justify-between border-b border-agri-border pb-2">
                <span className="font-medium">{r.top_crop} ({r.confidence_percent}%)</span>
                <div className="flex gap-1.5">
                  <button type="button" onClick={() => downloadAuthorizedFile(`/intelligence/crop-recommendations/${r.id}/export_report/?format=pdf`, `crop_rec_${r.id}.pdf`)} className="agri-btn-secondary py-1 px-2 text-[11px]">PDF</button>
                  <button type="button" onClick={() => downloadAuthorizedFile(`/intelligence/crop-recommendations/${r.id}/export_report/?format=csv`, `crop_rec_${r.id}.csv`)} className="agri-btn-secondary py-1 px-2 text-[11px]">CSV</button>
                </div>
              </div>
            ))}
          </div>
        )}

        {yields.length > 0 && (
          <div className="agri-card p-5 space-y-2.5">
            <h2 className="text-sm font-bold text-agri-forest">Yield Prediction Reports</h2>
            {yields.slice(0, 4).map((y) => (
              <div key={y.id} className="flex items-center justify-between border-b border-agri-border pb-2">
                <span className="font-medium">{y.crop_name} — {y.predicted_yield_t_per_ha} t/ha</span>
                <button type="button" onClick={() => downloadAuthorizedFile(`/intelligence/yield-predictions/${y.id}/export_report/?format=pdf`, `yield_${y.id}.pdf`)} className="agri-btn-secondary py-1 px-2 text-[11px]">PDF</button>
              </div>
            ))}
          </div>
        )}

        {hasRole("SUPER_ADMIN", "ML_DATA_ADMIN") && (
          <div className="agri-card p-5 space-y-2">
            <h2 className="text-sm font-bold text-agri-forest">ML Evaluation Reports</h2>
            <p className="text-agri-subink">Export model evaluation metrics from ML Studio.</p>
          </div>
        )}
      </div>
    </DashboardLayout>
  );
};
