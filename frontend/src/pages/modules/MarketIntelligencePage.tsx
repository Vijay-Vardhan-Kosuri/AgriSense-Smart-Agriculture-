import React, { useEffect, useState } from "react";
import { Download, Plus, TrendingUp } from "lucide-react";
import { CartesianGrid, Legend, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { DashboardLayout } from "../../components/DashboardLayout";
import { StatusBadge } from "../../components/StatusBadge";
import { api, downloadAuthorizedFile } from "../../lib/api";
import { useAuth } from "../../lib/auth";
import { formatINR } from "../../lib/constants";

export const MarketIntelligencePage: React.FC = () => {
  const { hasRole } = useAuth();
  const [prices, setPrices] = useState<any[]>([]);
  const [markets, setMarkets] = useState<any[]>([]);
  const [commodityFilter, setCommodityFilter] = useState("Cotton");
  const [stateFilter, setStateFilter] = useState("");
  const [forecastData, setForecastData] = useState<any>(null);
  const [newPrice, setNewPrice] = useState({
    market: "",
    commodity: "Cotton",
    price_date: new Date().toISOString().slice(0, 10),
    min_price_inr: "6600",
    modal_price_inr: "6950",
    max_price_inr: "7250",
    arrivals_tonnes: "180",
  });
  const [msg, setMsg] = useState("");

  const canEditMarket = hasRole("SUPER_ADMIN", "MARKET_ANALYST");

  const loadHighlights = () => {
    const q = new URLSearchParams();
    if (stateFilter) q.set("state", stateFilter);
    api.get(`/intelligence/market-prices/latest_highlights/?${q.toString()}`).then((r) => setPrices(r.data.results || []));
  };

  const loadForecast = (comm: string) => {
    api
      .get(`/intelligence/market-prices/forecast/?commodity=${encodeURIComponent(comm)}&days=14`)
      .then((r) => setForecastData(r.data))
      .catch(() => setForecastData(null));
  };

  useEffect(() => {
    loadHighlights();
    loadForecast(commodityFilter);
    api.get("/intelligence/markets/").then((r) => {
      const list = r.data.results || r.data || [];
      setMarkets(list);
      if (list.length > 0 && !newPrice.market) setNewPrice((p) => ({ ...p, market: String(list[0].id) }));
    });
  }, []);

  useEffect(() => {
    loadHighlights();
  }, [stateFilter]);

  useEffect(() => {
    loadForecast(commodityFilter);
  }, [commodityFilter]);

  const submitPrice = async (e: React.FormEvent) => {
    e.preventDefault();
    setMsg("");
    await api.post("/intelligence/market-prices/", {
      ...newPrice,
      market: Number(newPrice.market),
      price_type: "ACTUAL_REPORTED",
      data_source: "ANALYST_PORTAL_ENTRY",
    });
    setMsg("Reported mandi price recorded.");
    loadHighlights();
    loadForecast(newPrice.commodity);
  };

  // Merge historical actuals and future forecasts cleanly without conflating them
  const mergedSeries = [
    ...(forecastData?.historical_actual || []).map((h: any) => ({
      date: h.date,
      actual_inr: h.modal_price_inr,
      forecast_inr: null,
    })),
    ...(forecastData?.forecasted_future || []).map((f: any) => ({
      date: f.forecast_date,
      actual_inr: null,
      forecast_inr: f.predicted_modal_price_inr,
    })),
  ];

  return (
    <DashboardLayout title="Agricultural Market Intelligence & Mandi Forecasting">
      <div className="agri-card p-4 flex flex-wrap items-center justify-between gap-3">
        <div className="flex flex-wrap items-center gap-3 text-xs">
          <select value={commodityFilter} onChange={(e) => setCommodityFilter(e.target.value)} className="agri-input w-44">
            {["Cotton", "Paddy", "Chilli", "Turmeric", "Maize", "Groundnut", "Onion", "Wheat", "Soybean", "Chickpea"].map((c) => (
              <option key={c} value={c}>{c}</option>
            ))}
          </select>
          <input
            value={stateFilter}
            onChange={(e) => setStateFilter(e.target.value)}
            placeholder="Filter by State (e.g. Telangana)"
            className="agri-input w-52"
          />
        </div>
        <div className="flex gap-2">
          <button type="button" onClick={() => downloadAuthorizedFile(`/intelligence/market-prices/export_comparison/?format=pdf&commodity=${encodeURIComponent(commodityFilter)}`, "mandi_comparison.pdf")} className="agri-btn-secondary py-1.5 px-3 text-xs">
            <Download className="h-3.5 w-3.5" /> Export PDF
          </button>
          <button type="button" onClick={() => downloadAuthorizedFile(`/intelligence/market-prices/export_comparison/?format=csv&commodity=${encodeURIComponent(commodityFilter)}`, "mandi_comparison.csv")} className="agri-btn-secondary py-1.5 px-3 text-xs">
            <Download className="h-3.5 w-3.5" /> Export CSV
          </button>
        </div>
      </div>

      {/* Price Forecast Chart */}
      {forecastData && (
        <div className="agri-card p-5 space-y-3">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div>
              <h2 className="text-sm font-bold text-agri-forest flex items-center gap-2">
                <TrendingUp className="h-4 w-4 text-agri-primary" />
                {forecastData.commodity} — {forecastData.market?.name} ({forecastData.market?.state})
              </h2>
              <p className="text-[11px] text-agri-subink">{forecastData.disclaimer}</p>
            </div>
            <div className="flex gap-2">
              <StatusBadge status="ACTUAL_REPORTED" label="Green: Actual Reported" />
              <StatusBadge status="FORECASTED_FUTURE_PRICE" label="Orange: ML Forecast" />
            </div>
          </div>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={mergedSeries}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E2E0D8" />
                <XAxis dataKey="date" tick={{ fontSize: 10 }} />
                <YAxis tick={{ fontSize: 11 }} />
                <Tooltip />
                <Legend />
                <Line type="monotone" dataKey="actual_inr" name="Actual Reported (INR/q)" stroke="#2E7D32" strokeWidth={2.5} dot={false} />
                <Line type="monotone" dataKey="forecast_inr" name="ML Forecast (INR/q)" stroke="#E67E22" strokeWidth={2.5} strokeDasharray="5 5" dot={false} />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        <div className={`${canEditMarket ? "lg:col-span-8" : "lg:col-span-12"} agri-card p-5 overflow-x-auto`}>
          <h2 className="text-sm font-bold text-agri-forest mb-3">Latest Mandi Prices Across Regions</h2>
          <table className="w-full text-xs text-left">
            <thead className="bg-agri-forest text-white">
              <tr>
                <th className="p-2.5">Commodity</th>
                <th className="p-2.5">Market</th>
                <th className="p-2.5">Min</th>
                <th className="p-2.5">Modal</th>
                <th className="p-2.5">Max</th>
                <th className="p-2.5">Type</th>
                <th className="p-2.5">Source</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-agri-border">
              {prices.map((p) => (
                <tr key={p.id}>
                  <td className="p-2.5 font-semibold">{p.commodity}</td>
                  <td className="p-2.5">{p.market_name} ({p.district}, {p.state})</td>
                  <td className="p-2.5">{formatINR(p.min_price_inr)}</td>
                  <td className="p-2.5 font-bold text-agri-primary">{formatINR(p.modal_price_inr)}</td>
                  <td className="p-2.5">{formatINR(p.max_price_inr)}</td>
                  <td className="p-2.5"><StatusBadge status={p.price_type} /></td>
                  <td className="p-2.5 text-[11px] text-agri-subink">{p.data_source}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>

        {canEditMarket && (
          <div className="lg:col-span-4 agri-card p-5">
            <h2 className="text-sm font-bold text-agri-forest mb-3 flex items-center gap-2">
              <Plus className="h-4 w-4 text-agri-primary" /> Record Actual Mandi Quote
            </h2>
            {msg && <p className="mb-3 rounded bg-agri-mutedGreen p-2.5 text-xs text-agri-primary">{msg}</p>}
            <form onSubmit={submitPrice} className="space-y-2.5 text-xs">
              <select value={newPrice.market} onChange={(e) => setNewPrice({ ...newPrice, market: e.target.value })} className="agri-input">
                {markets.map((m) => <option key={m.id} value={m.id}>{m.name} ({m.state})</option>)}
              </select>
              <input value={newPrice.commodity} onChange={(e) => setNewPrice({ ...newPrice, commodity: e.target.value })} placeholder="Commodity" className="agri-input" required />
              <input type="date" value={newPrice.price_date} onChange={(e) => setNewPrice({ ...newPrice, price_date: e.target.value })} className="agri-input" required />
              <div className="grid grid-cols-3 gap-2">
                <input type="number" value={newPrice.min_price_inr} onChange={(e) => setNewPrice({ ...newPrice, min_price_inr: e.target.value })} placeholder="Min" className="agri-input" required />
                <input type="number" value={newPrice.modal_price_inr} onChange={(e) => setNewPrice({ ...newPrice, modal_price_inr: e.target.value })} placeholder="Modal" className="agri-input" required />
                <input type="number" value={newPrice.max_price_inr} onChange={(e) => setNewPrice({ ...newPrice, max_price_inr: e.target.value })} placeholder="Max" className="agri-input" required />
              </div>
              <button type="submit" className="agri-btn-primary w-full">Save Reported Price</button>
            </form>
          </div>
        )}
      </div>
    </DashboardLayout>
  );
};
