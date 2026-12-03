import React from "react";

const VARIANT_CLASSES: Record<string, string> = {
  VERIFIED: "bg-emerald-50 text-emerald-800 border-emerald-200",
  APPROVED_DEPLOYED: "bg-emerald-50 text-emerald-800 border-emerald-200",
  HEALTHY: "bg-emerald-50 text-emerald-800 border-emerald-200",
  ACTIVE: "bg-emerald-50 text-emerald-800 border-emerald-200",
  RESOLVED: "bg-emerald-50 text-emerald-800 border-emerald-200",
  LOW: "bg-emerald-50 text-emerald-800 border-emerald-200",
  PENDING: "bg-amber-50 text-amber-800 border-amber-200",
  PENDING_APPROVAL: "bg-amber-50 text-amber-800 border-amber-200",
  MODERATE: "bg-amber-50 text-amber-800 border-amber-200",
  OPEN: "bg-amber-50 text-amber-800 border-amber-200",
  IN_PROGRESS: "bg-amber-50 text-amber-800 border-amber-200",
  TRAINED: "bg-stone-100 text-stone-700 border-stone-200",
  REJECTED: "bg-red-50 text-red-800 border-red-200",
  FLAGGED: "bg-red-50 text-red-800 border-red-200",
  HIGH: "bg-red-50 text-red-800 border-red-200",
  CRITICAL: "bg-red-50 text-red-800 border-red-200",
  DEMO_MODE: "bg-amber-100 text-amber-900 border-amber-300",
  FORECASTED_FUTURE_PRICE: "bg-orange-50 text-orange-800 border-orange-200",
  ACTUAL_REPORTED: "bg-emerald-50 text-emerald-800 border-emerald-200",
};

export const StatusBadge: React.FC<{ status: string; label?: string }> = ({ status, label }) => {
  const key = String(status || "").toUpperCase();
  const cls = VARIANT_CLASSES[key] || "bg-stone-100 text-stone-700 border-stone-200";
  return (
    <span className={`inline-flex items-center rounded-full border px-2.5 py-0.5 text-xs font-semibold ${cls}`}>
      {label || status.replace(/_/g, " ")}
    </span>
  );
};
