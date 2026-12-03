import React, { useEffect, useState } from "react";
import { AlertTriangle, CloudRain, CloudSun, Droplets, Thermometer, Wind } from "lucide-react";
import { Bar, BarChart, CartesianGrid, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { DashboardLayout } from "../../components/DashboardLayout";
import { StatusBadge } from "../../components/StatusBadge";
import { api } from "../../lib/api";

export const WeatherPage: React.FC = () => {
  const [farms, setFarms] = useState<any[]>([]);
  const [selectedFarm, setSelectedFarm] = useState("");
  const [district, setDistrict] = useState("Warangal");
  const [weather, setWeather] = useState<any>(null);

  useEffect(() => {
    api.get("/agriculture/farms/").then((r) => setFarms(r.data.results || r.data || [])).catch(() => {});
  }, []);

  useEffect(() => {
    const query = selectedFarm
      ? `/agriculture/weather/?farm_id=${selectedFarm}`
      : `/agriculture/weather/?district=${encodeURIComponent(district)}`;
    api.get(query).then((r) => setWeather(r.data));
  }, [selectedFarm, district]);

  return (
    <DashboardLayout title="Weather Intelligence & Agro-Alerts">
      <div className="agri-card p-4 flex flex-wrap items-center justify-between gap-4">
        <div className="flex flex-wrap items-center gap-3 text-xs">
          {farms.length > 0 && (
            <select value={selectedFarm} onChange={(e) => setSelectedFarm(e.target.value)} className="agri-input w-56">
              <option value="">Select by District Instead</option>
              {farms.map((f) => <option key={f.id} value={f.id}>Farm: {f.farm_name}</option>)}
            </select>
          )}
          {!selectedFarm && (
            <select value={district} onChange={(e) => setDistrict(e.target.value)} className="agri-input w-48">
              {(weather?.available_districts || ["Warangal", "Guntur", "Khammam", "Nashik", "Ludhiana", "Indore"]).map((d: string) => (
                <option key={d} value={d}>{d}</option>
              ))}
            </select>
          )}
        </div>
        {weather && (
          <div className="flex items-center gap-2 text-xs">
            <StatusBadge status={weather.is_demo_mode ? "DEMO_MODE" : "ACTIVE"} label={weather.is_demo_mode ? "Demo Mode Reference" : "Live Provider"} />
            <span className="text-agri-subink">Updated: {new Date(weather.last_updated).toLocaleString()}</span>
          </div>
        )}
      </div>

      {weather && (
        <>
          {weather.alerts?.length > 0 && (
            <div className="rounded-xl border border-amber-300 bg-amber-50 p-4 space-y-1 text-xs text-amber-900">
              <p className="font-bold flex items-center gap-1.5"><AlertTriangle className="h-4 w-4" /> Regional Agro-Weather Advisories</p>
              {weather.alerts.map((a: string, i: number) => <p key={i}>• {a}</p>)}
            </div>
          )}

          <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
            <div className="agri-card p-4">
              <p className="text-xs text-agri-subink flex items-center gap-1"><Thermometer className="h-3.5 w-3.5 text-agri-accentWarm" /> Temperature</p>
              <p className="mt-1 text-2xl font-bold text-agri-forest">{weather.temp_c}°C</p>
              <p className="text-[11px] text-agri-subink">Min {weather.temp_min_c}°C / Max {weather.temp_max_c}°C</p>
            </div>
            <div className="agri-card p-4">
              <p className="text-xs text-agri-subink flex items-center gap-1"><Droplets className="h-3.5 w-3.5 text-agri-primary" /> Humidity</p>
              <p className="mt-1 text-2xl font-bold text-agri-forest">{weather.humidity_percent}%</p>
              <p className="text-[11px] text-agri-subink">{weather.condition}</p>
            </div>
            <div className="agri-card p-4">
              <p className="text-xs text-agri-subink flex items-center gap-1"><CloudRain className="h-3.5 w-3.5 text-agri-primary" /> Rainfall</p>
              <p className="mt-1 text-2xl font-bold text-agri-forest">{weather.rainfall_mm} mm</p>
              <p className="text-[11px] text-agri-subink">{weather.district}, {weather.state}</p>
            </div>
            <div className="agri-card p-4">
              <p className="text-xs text-agri-subink flex items-center gap-1"><Wind className="h-3.5 w-3.5 text-agri-accent" /> Wind Speed</p>
              <p className="mt-1 text-2xl font-bold text-agri-forest">{weather.wind_speed_kmh} km/h</p>
              <p className="text-[11px] text-agri-subink">{weather.source_name}</p>
            </div>
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            <div className="agri-card p-5">
              <h2 className="text-sm font-bold text-agri-forest mb-4 flex items-center gap-2">
                <CloudSun className="h-4 w-4 text-agri-accentWarm" /> Short-Term Temperature &amp; Humidity Forecast
              </h2>
              <div className="h-60">
                <ResponsiveContainer width="100%" height="100%">
                  <LineChart data={weather.forecast || []}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#E2E0D8" />
                    <XAxis dataKey="date" tick={{ fontSize: 10 }} />
                    <YAxis tick={{ fontSize: 11 }} />
                    <Tooltip />
                    <Line type="monotone" dataKey="temp_c" name="Temp (°C)" stroke="#E67E22" strokeWidth={2} />
                    <Line type="monotone" dataKey="humidity" name="Humidity (%)" stroke="#2E7D32" strokeWidth={2} />
                  </LineChart>
                </ResponsiveContainer>
              </div>
            </div>

            <div className="agri-card p-5">
              <h2 className="text-sm font-bold text-agri-forest mb-4">Seasonal Rainfall History (mm)</h2>
              <div className="h-60">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={weather.rainfall_history || []}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#E2E0D8" />
                    <XAxis dataKey="month" tick={{ fontSize: 11 }} />
                    <YAxis tick={{ fontSize: 11 }} />
                    <Tooltip />
                    <Bar dataKey="rainfall_mm" name="Rainfall (mm)" fill="#2E7D32" radius={[4, 4, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>
          </div>
        </>
      )}
    </DashboardLayout>
  );
};
