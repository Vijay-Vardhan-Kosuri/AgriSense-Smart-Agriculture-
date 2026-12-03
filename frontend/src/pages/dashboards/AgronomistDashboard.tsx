import React, { useEffect, useState } from "react";
import { BookOpen, CheckCircle2, Droplets, Flag, ScanLine } from "lucide-react";
import { DashboardLayout } from "../../components/DashboardLayout";
import { StatusBadge } from "../../components/StatusBadge";
import { api } from "../../lib/api";

export const AgronomistDashboard: React.FC = () => {
  const [overview, setOverview] = useState<any>(null);
  const [recs, setRecs] = useState<any[]>([]);
  const [diseases, setDiseases] = useState<any[]>([]);

  const load = () => {
    api.get("/intelligence/dashboard-overview/").then((r) => setOverview(r.data));
    api.get("/intelligence/crop-recommendations/").then((r) => setRecs(r.data.results || r.data || []));
    api.get("/intelligence/disease-detections/").then((r) => setDiseases(r.data.results || r.data || []));
  };

  useEffect(() => {
    load();
  }, []);

  const validateRec = async (id: number, flagged: boolean) => {
    await api.post(`/intelligence/crop-recommendations/${id}/validate_recommendation/`, {
      agronomist_validated: !flagged,
      flagged_inaccurate: flagged,
      validation_notes: flagged ? "Flagged by Agronomist for seasonal review." : "Validated by Agronomist.",
    });
    load();
  };

  const reviewDisease = async (id: number) => {
    await api.post(`/intelligence/disease-detections/${id}/agronomist_review/`, {
      agronomist_notes: "Confirmed visual symptoms; follow IPM copper/neem threshold schedule.",
    });
    load();
  };

  const m = overview?.metrics || {};

  return (
    <DashboardLayout title="Agronomist Expert Dashboard">
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        {[
          { label: "Pending Crop Reviews", val: m.pending_crop_reviews ?? 0, icon: <CheckCircle2 className="h-5 w-5 text-agri-primary" /> },
          { label: "Disease Cases to Review", val: m.disease_cases_to_review ?? 0, icon: <ScanLine className="h-5 w-5 text-agri-accentWarm" /> },
          { label: "Irrigation Reviews", val: m.irrigation_reviews ?? 0, icon: <Droplets className="h-5 w-5 text-agri-primary" /> },
          { label: "Published Advisories", val: m.published_advisories ?? 0, icon: <BookOpen className="h-5 w-5 text-agri-accent" /> },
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
          <h2 className="text-sm font-bold text-agri-forest mb-3">Validate or Flag ML Crop Recommendations</h2>
          <div className="space-y-3 text-xs">
            {recs.slice(0, 8).map((r) => (
              <div key={r.id} className="border border-agri-border rounded-lg p-3 flex items-center justify-between gap-2">
                <div>
                  <p className="font-semibold text-agri-forest">{r.top_crop} ({r.confidence_percent}%)</p>
                  <p className="text-agri-subink">Farmer: {r.farmer_name} • N={r.input_params?.N}, P={r.input_params?.P}, K={r.input_params?.K}</p>
                </div>
                <div className="flex items-center gap-1.5">
                  {r.agronomist_validated ? (
                    <StatusBadge status="VERIFIED" label="Validated" />
                  ) : r.flagged_inaccurate ? (
                    <StatusBadge status="FLAGGED" label="Flagged" />
                  ) : (
                    <>
                      <button type="button" onClick={() => validateRec(r.id, false)} className="agri-btn-primary py-1 px-2 text-[11px]">Validate</button>
                      <button type="button" onClick={() => validateRec(r.id, true)} className="inline-flex items-center gap-1 rounded bg-red-50 border border-red-200 text-red-700 px-2 py-1 text-[11px] font-semibold">
                        <Flag className="h-3 w-3" /> Flag
                      </button>
                    </>
                  )}
                </div>
              </div>
            ))}
          </div>
        </div>

        <div className="agri-card p-5">
          <h2 className="text-sm font-bold text-agri-forest mb-3">Leaf Disease Screening Cases</h2>
          <div className="space-y-3 text-xs">
            {diseases.length === 0 ? (
              <p className="text-agri-subink">No leaf disease scans submitted yet.</p>
            ) : (
              diseases.slice(0, 8).map((d) => (
                <div key={d.id} className="border border-agri-border rounded-lg p-3 flex items-center justify-between gap-2">
                  <div>
                    <p className="font-semibold text-agri-forest">{d.detected_crop} — {d.possible_condition} ({d.confidence_percent}%)</p>
                    <p className="text-agri-subink">Farmer: {d.farmer_name}</p>
                  </div>
                  {d.agronomist_reviewed ? (
                    <StatusBadge status="VERIFIED" label="Reviewed" />
                  ) : (
                    <button type="button" onClick={() => reviewDisease(d.id)} className="agri-btn-primary py-1 px-2.5 text-[11px]">
                      Confirm Review
                    </button>
                  )}
                </div>
              ))
            )}
          </div>
        </div>
      </div>
    </DashboardLayout>
  );
};
