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

    </div>
  );
};
