import React, { useEffect, useState } from "react";
import { BarChart3, CloudSun, Droplets, FlaskConical, Leaf, ScanLine, Sprout, TrendingUp } from "lucide-react";
import { Link } from "react-router-dom";
import { DashboardLayout } from "../../components/DashboardLayout";
import { StatusBadge } from "../../components/StatusBadge";
import { api } from "../../lib/api";

export const FarmerDashboard: React.FC = () => {
  const [overview, setOverview] = useState<any>(null);
  const [weather, setWeather] = useState<any>(null);
  const [plans, setPlans] = useState<any[]>([]);

  useEffect(() => {
    api.get("/intelligence/dashboard-overview/").then((r) => setOverview(r.data));
    api.get("/agriculture/weather/").then((r) => setWeather(r.data));
    api.get("/agriculture/farming-plans/").then((r) => setPlans(r.data.results || r.data || []));
  }, []);

  const m = overview?.metrics || {};
  const recentRecs = overview?.recent_recommendations || [];

  const quickActions = [
    { label: "My Farms", to: "/app/farms", icon: <Sprout className="h-4 w-4" />, val: `${m.my_farms ?? 0} Farms` },
    { label: "Soil Health", to: "/app/soil", icon: <FlaskConical className="h-4 w-4" />, val: `${m.soil_records ?? 0} Records` },
    { label: "Crop Recommender", to: "/app/crop-recommendation", icon: <Leaf className="h-4 w-4" />, val: `${m.crop_recommendations ?? 0} Runs` },
    { label: "Yield Estimate", to: "/app/yield-prediction", icon: <BarChart3 className="h-4 w-4" />, val: `${m.yield_predictions ?? 0} Est.` },
    { label: "Leaf Disease Scan", to: "/app/disease-detection", icon: <ScanLine className="h-4 w-4" />, val: `${m.disease_scans ?? 0} Scans` },
    { label: "Smart Irrigation", to: "/app/irrigation", icon: <Droplets className="h-4 w-4" />, val: `${m.irrigation_plans ?? 0} Advice` },
  ];

  return (
    <DashboardLayout title="Farmer Intelligence Dashboard">
      <div className="agri-card p-4 flex flex-wrap items-center justify-between gap-3">
        <div>
          <p className="text-xs text-agri-subink">Profile Verification Status</p>
          <div className="mt-1 flex items-center gap-2">
            <StatusBadge status={m.verification_status || "PENDING"} />
            <span className="text-xs text-agri-subink">Private farmer workspace — all farm &amp; prediction records are isolated to your account.</span>
          </div>
        </div>
        <Link to="/app/market" className="agri-btn-secondary text-xs">
          <TrendingUp className="h-3.5 w-3.5 text-agri-primary" /> Explore Mandi Prices
        </Link>
      </div>

      <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-3.5">
        {quickActions.map((qa) => (
          <Link key={qa.label} to={qa.to} className="agri-card p-4 hover:border-agri-primary transition-colors">
            <div className="rounded-lg bg-agri-mutedGreen w-fit p-2 text-agri-primary">{qa.icon}</div>
            <p className="mt-2.5 text-xs text-agri-subink font-medium">{qa.label}</p>
            <p className="text-sm font-bold text-agri-forest">{qa.val}</p>
          </Link>
        ))}
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        <div className="lg:col-span-5 agri-card p-5 space-y-3">
          <div className="flex items-center justify-between">
            <h2 className="text-sm font-bold text-agri-forest flex items-center gap-2">
              <CloudSun className="h-4 w-4 text-agri-accentWarm" /> Farm Weather Overview
            </h2>
            {weather && <StatusBadge status={weather.is_demo_mode ? "DEMO_MODE" : "ACTIVE"} label={weather.is_demo_mode ? "Demo Mode" : "Live"} />}
          </div>
          {weather && (
            <>
              <p className="text-2xl font-bold text-agri-forest">{weather.temp_c}°C <span className="text-xs font-normal text-agri-subink">({weather.condition} in {weather.district})</span></p>
              <div className="grid grid-cols-3 gap-2 text-xs text-center">
                <div className="rounded bg-agri-cream p-2 border border-agri-border"><strong>{weather.humidity_percent}%</strong><br />Humidity</div>
                <div className="rounded bg-agri-cream p-2 border border-agri-border"><strong>{weather.rainfall_mm} mm</strong><br />Rain</div>
                <div className="rounded bg-agri-cream p-2 border border-agri-border"><strong>{weather.wind_speed_kmh} km/h</strong><br />Wind</div>
              </div>
              <Link to="/app/weather" className="inline-block text-xs font-semibold text-agri-primary hover:underline">
                View 5-Day Forecast &amp; Crop Alerts →
              </Link>
            </>
          )}
        </div>

        <div className="lg:col-span-7 agri-card p-5">
          <div className="flex items-center justify-between mb-3">
            <h2 className="text-sm font-bold text-agri-forest">Recent ML Crop Recommendations</h2>
            <Link to="/app/crop-recommendation" className="text-xs font-semibold text-agri-primary hover:underline">Run New Prediction →</Link>
          </div>
          {recentRecs.length === 0 ? (
            <p className="text-xs text-agri-subink">No crop recommendations generated yet.</p>
          ) : (
            <div className="space-y-2.5 text-xs">
              {recentRecs.map((r: any) => (
                <div key={r.id} className="rounded-lg bg-agri-cream border border-agri-border p-3 flex items-center justify-between">
                  <div>
                    <p className="font-bold text-agri-forest text-sm">{r.top_crop} ({r.confidence_percent}% confidence)</p>
                    <p className="text-agri-subink">N={r.input_params?.N}, P={r.input_params?.P}, K={r.input_params?.K}, pH={r.input_params?.ph}</p>
                  </div>
                  <StatusBadge status={r.agronomist_validated ? "VERIFIED" : "TRAINED"} label={r.agronomist_validated ? "Expert Validated" : r.model_version} />
                </div>
              ))}
            </div>
          )}
        </div>
      </div>

      <div className="agri-card p-5">
        <h2 className="text-sm font-bold text-agri-forest mb-3">Saved Farming Plans</h2>
        {plans.length === 0 ? (
          <p className="text-xs text-agri-subink">Save seasonal farming plans from Crop Recommendations or Farms.</p>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-3 gap-3 text-xs">
            {plans.map((p) => (
              <div key={p.id} className="rounded-lg border border-agri-border bg-agri-cream p-3.5">
                <p className="font-bold text-agri-forest">{p.title}</p>
                <p className="text-agri-primary font-medium mt-0.5">{p.crop_name} • {p.season} • {p.farm_name}</p>
                <p className="text-agri-subink mt-1">{p.notes}</p>
              </div>
            ))}
          </div>
        )}
      </div>
    </DashboardLayout>
  );
};
