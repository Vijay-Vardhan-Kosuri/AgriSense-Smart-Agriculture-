import React, { useEffect, useState } from "react";
import {
  ArrowRight,
  BarChart3,
  BookOpen,
  CloudRain,
  CloudSun,
  Droplets,
  FlaskConical,
  Leaf,
  MapPin,
  Megaphone,
  Phone,
  ScanLine,
  Search,
  Sprout,
  Thermometer,
  TrendingUp,
  Wind,
} from "lucide-react";
import { Link } from "react-router-dom";
import { Logo } from "../components/Logo";
import { SafeImage } from "../components/SafeImage";
import { StatusBadge } from "../components/StatusBadge";
import { useLanguage } from "../i18n/LanguageContext";
import { api } from "../lib/api";
import { useAuth } from "../lib/auth";
import { formatINR, ROLE_HOME_ROUTES } from "../lib/constants";

// Genuine Wikimedia Commons public-domain / CC agricultural photographs (SafeImage falls back gracefully offline)
const HERO_FARM_PHOTO =
  "https://upload.wikimedia.org/wikipedia/commons/thumb/3/3e/Green_Paddy_Field_in_India.jpg/1280px-Green_Paddy_Field_in_India.jpg";

export const HomePage: React.FC = () => {
  const { lang, setLang, t } = useLanguage();
  const { user } = useAuth();

  const [searchTerm, setSearchTerm] = useState("");
  const [seasonTab, setSeasonTab] = useState<"Kharif" | "Rabi" | "Zaid">("Kharif");
  const [selectedDistrict, setSelectedDistrict] = useState("Warangal");

  const [advisories, setAdvisories] = useState<any[]>([]);
  const [crops, setCrops] = useState<any[]>([]);
  const [seasons, setSeasons] = useState<any[]>([]);
  const [weather, setWeather] = useState<any>(null);
  const [mandi, setMandi] = useState<any[]>([]);
  const [mandiSource, setMandiSource] = useState("HISTORICAL_REFERENCE_DATASET");

  useEffect(() => {
    api.get("/core/advisories/").then((r) => setAdvisories(r.data.results || r.data || [])).catch(() => {});
    api.get("/agriculture/crops/").then((r) => setCrops(r.data.results || r.data || [])).catch(() => {});
    api.get("/agriculture/crop-seasons/").then((r) => setSeasons(r.data.results || r.data || [])).catch(() => {});
    api.get("/intelligence/market-prices/latest_highlights/").then((r) => {
      setMandi(r.data.results || []);
      setMandiSource(r.data.data_freshness || "HISTORICAL_REFERENCE_DATASET");
    }).catch(() => {});
  }, []);

  useEffect(() => {
    api
      .get(`/agriculture/weather/?district=${encodeURIComponent(selectedDistrict)}`)
      .then((r) => setWeather(r.data))
      .catch(() => {});
  }, [selectedDistrict]);

  const announcement = advisories.find((a) => a.is_announcement) || advisories[0];
  const q = searchTerm.trim().toLowerCase();

  const filteredCrops = crops
    .filter((c) => !q || c.name.toLowerCase().includes(q) || (c.name_te || "").toLowerCase().includes(q) || c.category.toLowerCase().includes(q))
    .slice(0, 6);

  const filteredMandi = mandi
    .filter((m) => !q || m.commodity.toLowerCase().includes(q) || m.market_name.toLowerCase().includes(q) || m.state.toLowerCase().includes(q))
    .slice(0, 8);

  const filteredAdvisories = advisories
    .filter((a) => !q || a.title.toLowerCase().includes(q) || (a.crop_name || "").toLowerCase().includes(q))
    .slice(0, 4);

  const seasonalMatches = seasons.filter((s) => s.season_name === seasonTab);

  const services = [
    {
      title: "ML Crop Recommender",
      desc: "NPK, pH & rainfall-driven multi-crop ranking",
      icon: <Leaf className="h-5 w-5 text-agri-primary" />,
      to: user ? "/app/crop-recommendation" : "/login",
    },
    {
      title: "Yield Prediction",
      desc: "Regional regression estimates with confidence intervals",
      icon: <BarChart3 className="h-5 w-5 text-agri-primary" />,
      to: user ? "/app/yield-prediction" : "/login",
    },
    {
      title: "Leaf Disease Detection",
      desc: "Computer vision leaf screening & agronomist review",
      icon: <ScanLine className="h-5 w-5 text-agri-accentWarm" />,
      to: user ? "/app/disease-detection" : "/login",
    },
    {
      title: "Smart Irrigation",
      desc: "FAO-56 Kc moisture & rain-adjusted scheduling",
      icon: <Droplets className="h-5 w-5 text-agri-primary" />,
      to: user ? "/app/irrigation" : "/login",
    },
    {
      title: "Soil Health Analysis",
      desc: "Lab vs estimated NPK cards & suitability scores",
      icon: <FlaskConical className="h-5 w-5 text-agri-accent" />,
      to: user ? "/app/soil" : "/login",
    },
    {
      title: "Mandi Price Forecast",
      desc: "Reported APMC prices + time-series projections",
      icon: <TrendingUp className="h-5 w-5 text-agri-primary" />,
      to: user ? "/app/market" : "/login",
    },
  ];

  return (
    <div className="min-h-screen flex flex-col bg-agri-cream text-agri-ink">
      {/* 1. Announcement Bar */}
      <div className="bg-agri-forest text-white text-xs py-2 px-4">
        <div className="max-w-7xl mx-auto flex flex-wrap items-center justify-between gap-2">
          <div className="flex items-center gap-2">
            <Megaphone className="h-3.5 w-3.5 text-amber-300 shrink-0" />
            <span className="font-medium">
              {announcement
                ? lang === "te" && announcement.title_te
                  ? announcement.title_te
                  : announcement.title
                : "Kharif & Rabi Soil Health Advisory: Test your farm soil NPK before basal fertilizer application."}
            </span>
          </div>
          <div className="flex items-center gap-3">
            <span className="text-emerald-200 hidden sm:inline">Farmer Helpline: 1800-419-AGRI</span>
            <select
              aria-label="Language"
              value={lang}
              onChange={(e) => setLang(e.target.value as "en" | "te")}
              className="rounded bg-white/15 px-2 py-0.5 text-xs font-semibold text-white border border-white/20"
            >
              <option value="en" className="text-agri-ink">English</option>
              <option value="te" className="text-agri-ink">తెలుగు (Telugu)</option>
            </select>
          </div>
        </div>
      </div>

      {/* 2, 3, 4, 5, 6. Main Navigation Header */}
      <header className="sticky top-0 z-30 bg-white border-b border-agri-border shadow-sm">
        <div className="max-w-7xl mx-auto px-4 py-3 flex flex-wrap items-center justify-between gap-4">
          <Link to="/">
            <Logo />
          </Link>

          {/* Prominent Search Bar */}
          <div className="flex-1 max-w-md min-w-[220px] relative">
            <Search className="h-4 w-4 text-gray-400 absolute left-3 top-1/2 -translate-y-1/2" />
            <input
              type="text"
              value={searchTerm}
              onChange={(e) => setSearchTerm(e.target.value)}
              placeholder={t.common.searchPlaceholder}
              className="w-full rounded-lg border border-agri-border bg-agri-cream pl-9 pr-3 py-2 text-sm focus:border-agri-primary focus:outline-none focus:ring-2 focus:ring-agri-primary/20"
            />
          </div>

          <div className="flex items-center gap-2.5">
            {user ? (
              <Link
                to={ROLE_HOME_ROUTES[user.primary_role] || "/app/dashboard/farmer"}
                className="agri-btn-primary"
              >
                {t.nav.dashboard}
                <ArrowRight className="h-4 w-4" />
              </Link>
            ) : (
              <>
                <Link to="/login" className="agri-btn-secondary">
                  {t.nav.login}
                </Link>
                <Link to="/register" className="agri-btn-primary">
                  {t.nav.register}
                </Link>
              </>
            )}
          </div>
        </div>

        {/* Navigation Links Bar */}
        <nav className="bg-agri-beige/70 border-t border-agri-border">
          <div className="max-w-7xl mx-auto px-4 py-2 flex flex-wrap items-center gap-6 text-sm font-medium text-agri-forest">
            <a href="#crop-intelligence" className="hover:text-agri-primary flex items-center gap-1.5">
              <Sprout className="h-4 w-4" /> {t.nav.cropIntelligence}
            </a>
            <a href="#services" className="hover:text-agri-primary flex items-center gap-1.5">
              <ScanLine className="h-4 w-4" /> {t.nav.diseaseDetection}
            </a>
            <a href="#weather-section" className="hover:text-agri-primary flex items-center gap-1.5">
              <CloudSun className="h-4 w-4" /> {t.nav.weather}
            </a>
            <a href="#mandi-section" className="hover:text-agri-primary flex items-center gap-1.5">
              <TrendingUp className="h-4 w-4" /> {t.nav.marketPrices}
            </a>
            <a href="#resources-section" className="hover:text-agri-primary flex items-center gap-1.5">
              <BookOpen className="h-4 w-4" /> {t.nav.resources}
            </a>
          </div>
        </nav>
      </header>

      {/* 7. Large Agricultural Promotional Banner */}
      <section className="max-w-7xl mx-auto w-full px-4 pt-6">
        <div className="grid grid-cols-1 lg:grid-cols-12 rounded-2xl overflow-hidden border border-agri-border bg-white shadow-sm">
          <div className="lg:col-span-7 p-7 lg:p-10 flex flex-col justify-center bg-gradient-to-br from-white to-agri-mutedGreen/45">
            <span className="inline-flex w-fit items-center gap-1.5 rounded-full bg-agri-mutedGreen px-3 py-1 text-xs font-semibold text-agri-forest border border-agri-primary/20">
              <Sprout className="h-3.5 w-3.5 text-agri-primary" />
              {t.hero.badge}
            </span>
            <h1 className="mt-4 text-2xl sm:text-4xl font-bold text-agri-forest leading-tight">
              {t.hero.title}
            </h1>
            <p className="mt-3 text-sm sm:text-base text-agri-subink leading-relaxed">
              {t.hero.subtitle}
            </p>
            <div className="mt-6 flex flex-wrap gap-3">
              <Link to={user ? "/app/crop-recommendation" : "/register"} className="agri-btn-primary px-5 py-2.5">
                {t.hero.ctaPrimary}
                <ArrowRight className="h-4 w-4" />
              </Link>
              <a href="#mandi-section" className="agri-btn-secondary px-5 py-2.5">
                {t.hero.ctaSecondary}
              </a>
            </div>
          </div>

          <div className="lg:col-span-5 min-h-[260px] lg:min-h-[340px] relative">
            <SafeImage
              src={HERO_FARM_PHOTO}
              alt="Green Indian paddy agricultural field"
              caption="Indian Agricultural Crop Intelligence"
              className="w-full h-full object-cover"
            />
          </div>
        </div>
      </section>

      {/* 8. Quick-Access Agricultural Service Cards */}
      <section id="services" className="max-w-7xl mx-auto w-full px-4 pt-8">
        <h2 className="text-lg font-bold text-agri-forest mb-4">{t.sections.quickServices}</h2>
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
          {services.map((srv) => (
            <Link
              key={srv.title}
              to={srv.to}
              className="agri-card p-4 hover:border-agri-primary transition-colors flex items-start gap-3.5 group"
            >
              <div className="rounded-lg bg-agri-mutedGreen p-2.5 shrink-0">{srv.icon}</div>
              <div className="flex-1">
                <h3 className="text-sm font-bold text-agri-forest group-hover:text-agri-primary flex items-center justify-between">
                  {srv.title}
                  <ArrowRight className="h-3.5 w-3.5 opacity-60 group-hover:translate-x-0.5 transition-transform" />
                </h3>
                <p className="mt-1 text-xs text-agri-subink">{srv.desc}</p>
              </div>
            </Link>
          ))}
        </div>
      </section>

      {/* 9. Popular Crop Recommendations + 10. Seasonal Crop Insights */}
      <section id="crop-intelligence" className="max-w-7xl mx-auto w-full px-4 pt-10 grid grid-cols-1 lg:grid-cols-12 gap-6">
        <div className="lg:col-span-7">
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-lg font-bold text-agri-forest">{t.sections.popularCrops}</h2>
            <Link to={user ? "/app/crop-recommendation" : "/login"} className="text-xs font-semibold text-agri-primary hover:underline">
              Run Personalized ML Check →
            </Link>
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3.5">
            {filteredCrops.map((crop) => (
              <div key={crop.id} className="agri-card p-4">
                <div className="flex items-center justify-between">
                  <h3 className="font-bold text-agri-forest text-sm">
                    {crop.name}
                    {crop.name_te && <span className="ml-1.5 text-xs font-normal text-agri-subink">({crop.name_te})</span>}
                  </h3>
                  <span className="rounded bg-agri-mutedGreen px-2 py-0.5 text-[11px] font-semibold text-agri-primary">
                    {crop.category}
                  </span>
                </div>
                <p className="mt-1.5 text-xs text-agri-subink line-clamp-2">{crop.description}</p>
                <div className="mt-3 pt-2.5 border-t border-agri-border flex flex-wrap gap-3 text-[11px] text-agri-ink">
                  <span><strong>Seasons:</strong> {crop.growing_seasons}</span>
                  <span><strong>Duration:</strong> {crop.duration_days_min}-{crop.duration_days_max}d</span>
                  <span><strong>pH:</strong> {crop.ideal_ph_min}-{crop.ideal_ph_max}</span>
                </div>
              </div>
            ))}
          </div>
        </div>

        {/* 10. Seasonal Crop Insights */}
        <div className="lg:col-span-5">
          <h2 className="text-lg font-bold text-agri-forest mb-4">{t.sections.seasonalInsights}</h2>
          <div className="agri-card p-4">
            <div className="flex gap-2 border-b border-agri-border pb-3">
              {(["Kharif", "Rabi", "Zaid"] as const).map((tab) => (
                <button
                  type="button"
                  key={tab}
                  onClick={() => setSeasonTab(tab)}
                  className={`px-3.5 py-1.5 rounded-lg text-xs font-semibold transition-colors ${
                    seasonTab === tab
                      ? "bg-agri-primary text-white"
                      : "bg-agri-beige text-agri-ink hover:bg-agri-border"
                  }`}
                >
                  {tab}
                </button>
              ))}
            </div>
            <div className="mt-3 space-y-3">
              {seasonalMatches.length === 0 ? (
                <p className="text-xs text-agri-subink py-4">
                  Zaid summer short-duration crops include Watermelon, Mungbean, and Fodder Maize where borewell irrigation is assured.
                </p>
              ) : (
                seasonalMatches.slice(0, 4).map((s) => (
                  <div key={s.id} className="rounded-lg bg-agri-cream p-3 border border-agri-border">
                    <div className="flex items-center justify-between">
                      <span className="text-sm font-bold text-agri-forest">{s.crop_name}</span>
                      <span className="text-[11px] font-medium text-agri-accent">{s.state}</span>
                    </div>
                    <p className="mt-1 text-xs text-agri-subink">
                      Sowing: <strong>{s.sowing_months}</strong> | Harvest: <strong>{s.harvesting_months}</strong>
                    </p>
                    <p className="mt-1 text-xs text-agri-ink">{s.practices}</p>
                  </div>
                ))
              )}
            </div>
          </div>
        </div>
      </section>

      {/* 11. Weather Information + 12. Regional Mandi Price Highlights */}
      <section className="max-w-7xl mx-auto w-full px-4 pt-10 grid grid-cols-1 lg:grid-cols-12 gap-6">
        <div id="weather-section" className="lg:col-span-5">
          <div className="flex items-center justify-between mb-3">
            <h2 className="text-lg font-bold text-agri-forest">{t.sections.weatherTitle}</h2>
            <select
              aria-label="Select District"
              value={selectedDistrict}
              onChange={(e) => setSelectedDistrict(e.target.value)}
              className="rounded-lg border border-agri-border bg-white px-2.5 py-1 text-xs font-semibold"
            >
              {(weather?.available_districts || ["Warangal", "Guntur", "Khammam", "Nashik", "Ludhiana", "Indore"]).map((d: string) => (
                <option key={d} value={d}>{d}</option>
              ))}
            </select>
          </div>
          {weather && (
            <div className="agri-card p-5 space-y-4">
              <div className="flex items-start justify-between gap-2">
                <div>
                  <div className="flex items-center gap-1.5 text-sm font-bold text-agri-forest">
                    <MapPin className="h-4 w-4 text-agri-primary" />
                    {weather.district}, {weather.state}
                  </div>
                  <p className="text-xs text-agri-subink mt-0.5">{weather.condition}</p>
                </div>
                {weather.is_demo_mode ? (
                  <StatusBadge status="DEMO_MODE" label="Demo Reference" />
                ) : (
                  <StatusBadge status="ACTIVE" label="Live API" />
                )}
              </div>

              <div className="grid grid-cols-3 gap-2.5 text-center">
                <div className="rounded-lg bg-agri-cream p-3 border border-agri-border">
                  <Thermometer className="h-4 w-4 text-agri-accentWarm mx-auto" />
                  <p className="mt-1 text-lg font-bold text-agri-forest">{weather.temp_c}°C</p>
                  <p className="text-[11px] text-agri-subink">{weather.temp_min_c}° / {weather.temp_max_c}°</p>
                </div>
                <div className="rounded-lg bg-agri-cream p-3 border border-agri-border">
                  <Droplets className="h-4 w-4 text-agri-primary mx-auto" />
                  <p className="mt-1 text-lg font-bold text-agri-forest">{weather.humidity_percent}%</p>
                  <p className="text-[11px] text-agri-subink">Humidity</p>
                </div>
                <div className="rounded-lg bg-agri-cream p-3 border border-agri-border">
                  <CloudRain className="h-4 w-4 text-agri-primary mx-auto" />
                  <p className="mt-1 text-lg font-bold text-agri-forest">{weather.rainfall_mm} mm</p>
                  <p className="text-[11px] text-agri-subink flex items-center justify-center gap-1">
                    <Wind className="h-3 w-3" /> {weather.wind_speed_kmh} km/h
                  </p>
                </div>
              </div>

              <div className="text-[11px] text-agri-subink border-t border-agri-border pt-2.5">
                <strong>Source:</strong> {weather.source_name}
              </div>
            </div>
          )}
        </div>

        {/* 12. Regional Mandi Price Highlights */}
        <div id="mandi-section" className="lg:col-span-7">
          <div className="flex items-center justify-between mb-3">
            <h2 className="text-lg font-bold text-agri-forest">{t.sections.mandiTitle}</h2>
            <StatusBadge status="ACTUAL_REPORTED" label={mandiSource.replace(/_/g, " ")} />
          </div>
          <div className="agri-card overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="bg-agri-forest text-white">
                <tr>
                  <th className="px-3.5 py-2.5">Commodity</th>
                  <th className="px-3.5 py-2.5">Market (APMC)</th>
                  <th className="px-3.5 py-2.5">Min</th>
                  <th className="px-3.5 py-2.5">Modal</th>
                  <th className="px-3.5 py-2.5">Max</th>
                  <th className="px-3.5 py-2.5">Date</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-agri-border">
                {filteredMandi.map((m) => (
                  <tr key={m.id} className="hover:bg-agri-cream">
                    <td className="px-3.5 py-2.5 font-semibold text-agri-forest">{m.commodity}</td>
                    <td className="px-3.5 py-2.5 text-agri-subink">{m.market_name} ({m.state})</td>
                    <td className="px-3.5 py-2.5">{formatINR(m.min_price_inr)}</td>
                    <td className="px-3.5 py-2.5 font-bold text-agri-primary">{formatINR(m.modal_price_inr)}</td>
                    <td className="px-3.5 py-2.5">{formatINR(m.max_price_inr)}</td>
                    <td className="px-3.5 py-2.5 text-agri-subink">{m.price_date}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </section>

      {/* 13. Agricultural Knowledge & Advisory Section */}
      <section id="resources-section" className="max-w-7xl mx-auto w-full px-4 pt-10 pb-12">
        <h2 className="text-lg font-bold text-agri-forest mb-4">{t.sections.knowledgeTitle}</h2>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {filteredAdvisories.map((adv) => (
            <article key={adv.id} className="agri-card p-5">
              <div className="flex items-center justify-between gap-2">
                <span className="rounded bg-agri-mutedGreen px-2 py-0.5 text-[11px] font-semibold text-agri-forest">
                  {adv.category.replace(/_/g, " ")}
                </span>
                <span className="text-xs text-agri-subink">{adv.state || "All India"} • {adv.season || "All Seasons"}</span>
              </div>
              <h3 className="mt-2 font-bold text-agri-forest text-base">
                {lang === "te" && adv.title_te ? adv.title_te : adv.title}
              </h3>
              <p className="mt-1.5 text-xs text-agri-subink leading-relaxed">
                {lang === "te" && adv.content_te ? adv.content_te : adv.content}
              </p>
              <p className="mt-3 text-[11px] font-medium text-agri-primary">By {adv.author_name}</p>
            </article>
          ))}
        </div>
      </section>

      {/* 14. Footer */}
      <footer className="mt-auto bg-agri-forest text-emerald-50 border-t border-emerald-900">
        <div className="max-w-7xl mx-auto px-4 py-8 grid grid-cols-1 md:grid-cols-3 gap-6 text-xs">
          <div>
            <Logo lightText />
            <p className="mt-3 text-emerald-100/80 leading-relaxed">
              AgriSense Intelligence empowers Indian farmers, field officers, agronomists, and market analysts with verified ML predictions, soil analytics, and transparent RBAC governance.
            </p>
          </div>
          <div>
            <h4 className="font-bold text-white uppercase tracking-wider mb-2">Platform Modules</h4>
            <ul className="space-y-1.5 text-emerald-100/85">
              <li><Link to="/login" className="hover:underline">Crop Recommendation &amp; Yield ML</Link></li>
              <li><Link to="/login" className="hover:underline">Leaf Disease Computer Vision</Link></li>
              <li><Link to="/login" className="hover:underline">Smart Irrigation &amp; Soil Cards</Link></li>
              <li><a href="http://127.0.0.1:8088/api/docs/" target="_blank" rel="noreferrer" className="hover:underline text-amber-300">OpenAPI / Swagger Documentation</a></li>
            </ul>
          </div>
          <div>
            <h4 className="font-bold text-white uppercase tracking-wider mb-2">Support &amp; Helpline</h4>
            <p className="flex items-center gap-1.5 text-emerald-100/90"><Phone className="h-3.5 w-3.5 text-amber-300" /> Toll-Free Kisan Desk: 1800-419-2474</p>
            <p className="mt-1.5 text-emerald-100/80">support@agrisense.local • Hyderabad Agricultural Tech Hub</p>
            <p className="mt-3 text-[11px] text-emerald-200/60">© 2026 AgriSense Intelligence. Original Agricultural Platform.</p>
          </div>
        </div>
      </footer>
    </div>
  );
};
