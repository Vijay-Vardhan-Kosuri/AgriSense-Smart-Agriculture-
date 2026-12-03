import React, { useEffect, useState } from "react";
import { BarChart3, Calendar, Store, TrendingUp } from "lucide-react";
import { Link } from "react-router-dom";
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { DashboardLayout } from "../../components/DashboardLayout";
import { StatusBadge } from "../../components/StatusBadge";
import { api } from "../../lib/api";
import { formatINR } from "../../lib/constants";

export const MarketAnalystDashboard: React.FC = () => {
  const [overview, setOverview] = useState<any>(null);
  const [highlights, setHighlights] = useState<any[]>([]);

  useEffect(() => {
    api.get("/intelligence/dashboard-overview/").then((r) => setOverview(r.data));
    api.get("/intelligence/market-prices/latest_highlights/").then((r) => setHighlights(r.data.results || []));
  }, []);

  const m = overview?.metrics || {};
  const chartData = highlights.slice(0, 8).map((h) => ({
    commodity: h.commodity,
    modal: Number(h.modal_price_inr),
  }));

  return (
    <DashboardLayout title="Market Analyst Intelligence Dashboard">
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        {[
          { label: "Tracked APMC Markets", val: m.total_markets ?? 0, icon: <Store className="h-5 w-5 text-agri-primary" /> },
          { label: "Historical Price Records", val: m.price_records ?? 0, icon: <BarChart3 className="h-5 w-5 text-agri-primary" /> },
          { label: "Commodities Tracked", val: m.commodities_tracked ?? 0, icon: <TrendingUp className="h-5 w-5 text-agri-accentWarm" /> },
          { label: "Latest Reported Date", val: m.latest_price_date || "—", icon: <Calendar className="h-5 w-5 text-agri-accent" /> },
        ].map((c) => (
          <div key={c.label} className="agri-card p-4 flex items-center justify-between">
            <div>
              <p className="text-xs text-agri-subink">{c.label}</p>
              <p className="mt-1 text-xl font-bold text-agri-forest">{c.val}</p>
            </div>
            <div className="rounded-lg bg-agri-mutedGreen p-2.5">{c.icon}</div>
          </div>
        ))}
      </div>

      <div className="agri-card p-5 flex flex-wrap items-center justify-between gap-4">
        <div>
          <h2 className="text-sm font-bold text-agri-forest">Mandi Price Entry, CSV Import &amp; Time-Series Forecasting</h2>
          <p className="text-xs text-agri-subink">Manage daily mandi quotes, compare state prices, and publish forecasted commodity trends.</p>
        </div>
        <Link to="/app/market" className="agri-btn-primary">Open Market Intelligence →</Link>
      </div>

      <div className="agri-card p-5">
        <h2 className="text-sm font-bold text-agri-forest mb-4">Latest Modal Mandi Prices (INR / Quintal)</h2>
        <div className="h-64">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={chartData}>
              <CartesianGrid strokeDasharray="3 3" stroke="#E2E0D8" />
              <XAxis dataKey="commodity" tick={{ fontSize: 10 }} />
              <YAxis tick={{ fontSize: 11 }} />
              <Tooltip />
              <Bar dataKey="modal" fill="#2E7D32" radius={[4, 4, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>

      <div className="agri-card p-5 overflow-x-auto">
        <h2 className="text-sm font-bold text-agri-forest mb-3">Latest Reported Mandi Quotes</h2>
        <table className="w-full text-xs text-left">
          <thead className="bg-agri-beige text-agri-forest">
            <tr>
              <th className="p-2.5">Commodity</th>
              <th className="p-2.5">Market</th>
              <th className="p-2.5">Modal Price</th>
              <th className="p-2.5">Type</th>
              <th className="p-2.5">Date</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-agri-border">
            {highlights.slice(0, 10).map((h) => (
              <tr key={h.id}>
                <td className="p-2.5 font-semibold">{h.commodity}</td>
                <td className="p-2.5">{h.market_name} ({h.state})</td>
                <td className="p-2.5 font-bold text-agri-primary">{formatINR(h.modal_price_inr)}</td>
                <td className="p-2.5"><StatusBadge status={h.price_type} /></td>
                <td className="p-2.5">{h.price_date}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </DashboardLayout>
  );
};
