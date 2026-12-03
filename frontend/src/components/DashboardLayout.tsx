import React, { useState } from "react";
import {
  Activity,
  BarChart3,
  BookOpen,
  ChevronRight,
  CloudSun,
  Cpu,
  Droplets,
  FileSpreadsheet,
  FlaskConical,
  Home,
  LayoutDashboard,
  Leaf,
  LogOut,
  Menu,
  ScanLine,
  Search,
  Settings,
  ShieldCheck,
  Sprout,
  TrendingUp,
  Users,
  X,
} from "lucide-react";
import { Link, NavLink, useLocation, useNavigate } from "react-router-dom";
import { useAuth } from "../lib/auth";
import { ROLE_HOME_ROUTES, ROLE_LABELS } from "../lib/constants";
import { useLanguage } from "../i18n/LanguageContext";
import { Logo } from "./Logo";
import { NotificationBell } from "./NotificationBell";

interface NavItem {
  label: string;
  to: string;
  icon: React.ReactNode;
  roles: string[];
}

export const DashboardLayout: React.FC<{ title: string; children: React.ReactNode }> = ({ title, children }) => {
  const { user, logout, hasRole } = useAuth();
  const { lang, setLang } = useLanguage();
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [quickSearch, setQuickSearch] = useState("");
  const location = useLocation();
  const navigate = useNavigate();

  const homeRoute = user ? ROLE_HOME_ROUTES[user.primary_role] || "/app/dashboard/farmer" : "/";

  const navItems: NavItem[] = [
    { label: "Role Dashboard", to: homeRoute, icon: <LayoutDashboard className="h-4 w-4" />, roles: ["SUPER_ADMIN", "PLATFORM_ADMIN", "ML_DATA_ADMIN", "AGRONOMIST", "FIELD_OFFICER", "MARKET_ANALYST", "FARMER"] },
    { label: "Farms & Farmers", to: "/app/farms", icon: <Sprout className="h-4 w-4" />, roles: ["SUPER_ADMIN", "PLATFORM_ADMIN", "FIELD_OFFICER", "AGRONOMIST", "FARMER"] },
    { label: "Soil Analysis", to: "/app/soil", icon: <FlaskConical className="h-4 w-4" />, roles: ["SUPER_ADMIN", "PLATFORM_ADMIN", "FIELD_OFFICER", "AGRONOMIST", "FARMER"] },
    { label: "Weather Intelligence", to: "/app/weather", icon: <CloudSun className="h-4 w-4" />, roles: ["SUPER_ADMIN", "PLATFORM_ADMIN", "AGRONOMIST", "FIELD_OFFICER", "FARMER"] },
    { label: "Crop Recommender (ML)", to: "/app/crop-recommendation", icon: <Leaf className="h-4 w-4" />, roles: ["SUPER_ADMIN", "PLATFORM_ADMIN", "AGRONOMIST", "FIELD_OFFICER", "FARMER"] },
    { label: "Yield Prediction (ML)", to: "/app/yield-prediction", icon: <BarChart3 className="h-4 w-4" />, roles: ["SUPER_ADMIN", "PLATFORM_ADMIN", "AGRONOMIST", "FIELD_OFFICER", "FARMER"] },
    { label: "Disease Detection (CV)", to: "/app/disease-detection", icon: <ScanLine className="h-4 w-4" />, roles: ["SUPER_ADMIN", "PLATFORM_ADMIN", "AGRONOMIST", "FIELD_OFFICER", "FARMER"] },
    { label: "Smart Irrigation", to: "/app/irrigation", icon: <Droplets className="h-4 w-4" />, roles: ["SUPER_ADMIN", "PLATFORM_ADMIN", "AGRONOMIST", "FIELD_OFFICER", "FARMER"] },
    { label: "Mandi Market Intel", to: "/app/market", icon: <TrendingUp className="h-4 w-4" />, roles: ["SUPER_ADMIN", "MARKET_ANALYST", "AGRONOMIST", "FARMER"] },
    { label: "Knowledge & Advisories", to: "/app/advisories", icon: <BookOpen className="h-4 w-4" />, roles: ["SUPER_ADMIN", "PLATFORM_ADMIN", "AGRONOMIST", "FIELD_OFFICER", "MARKET_ANALYST", "FARMER"] },
    { label: "ML Studio & Datasets", to: "/app/ml-studio", icon: <Cpu className="h-4 w-4" />, roles: ["SUPER_ADMIN", "ML_DATA_ADMIN"] },
    { label: "User & RBAC Admin", to: "/app/users", icon: <Users className="h-4 w-4" />, roles: ["SUPER_ADMIN", "PLATFORM_ADMIN"] },
    { label: "Audit & Security", to: "/app/audit-logs", icon: <ShieldCheck className="h-4 w-4" />, roles: ["SUPER_ADMIN"] },
    { label: "Reports & Exports", to: "/app/reports", icon: <FileSpreadsheet className="h-4 w-4" />, roles: ["SUPER_ADMIN", "PLATFORM_ADMIN", "ML_DATA_ADMIN", "AGRONOMIST", "FIELD_OFFICER", "MARKET_ANALYST", "FARMER"] },
    { label: "Profile & Settings", to: "/app/profile", icon: <Settings className="h-4 w-4" />, roles: ["SUPER_ADMIN", "PLATFORM_ADMIN", "ML_DATA_ADMIN", "AGRONOMIST", "FIELD_OFFICER", "MARKET_ANALYST", "FARMER"] },
  ];

  const visibleItems = navItems.filter((item) => hasRole(...item.roles));

  const crumbs = location.pathname
    .split("/")
    .filter(Boolean)
    .slice(1)
    .map((seg) => seg.replace(/-/g, " "));

  const handleQuickSearch = (e: React.FormEvent) => {
    e.preventDefault();
    if (!quickSearch.trim()) return;
    navigate(`/app/advisories?q=${encodeURIComponent(quickSearch.trim())}`);
  };

  return (
    <div className="min-h-screen flex bg-agri-cream">
      {/* Persistent Sidebar */}
      <aside
        className={`fixed inset-y-0 left-0 z-40 w-64 bg-agri-forest text-white flex flex-col transition-transform duration-200 lg:static lg:translate-x-0 ${
          sidebarOpen ? "translate-x-0" : "-translate-x-full"
        }`}
      >
        <div className="flex items-center justify-between px-4 py-4 border-b border-white/10">
          <Link to="/" className="hover:opacity-95">
            <Logo lightText />
          </Link>
          <button type="button" onClick={() => setSidebarOpen(false)} className="lg:hidden text-white/80">
            <X className="h-5 w-5" />
          </button>
        </div>

        <div className="px-4 py-3 border-b border-white/10 bg-black/15">
          <p className="text-xs font-semibold text-amber-300 uppercase tracking-wider">
            {ROLE_LABELS[user?.primary_role || "FARMER"]}
          </p>
          <p className="text-sm font-medium text-white truncate">{user?.full_name}</p>
          <p className="text-[11px] text-emerald-100/75 truncate">{user?.district}, {user?.state}</p>
        </div>

        <nav className="flex-1 overflow-y-auto px-3 py-3 space-y-1">
          {visibleItems.map((item) => (
            <NavLink
              key={item.to}
              to={item.to}
              onClick={() => setSidebarOpen(false)}
              className={({ isActive }) =>
                `flex items-center gap-2.5 rounded-lg px-3 py-2 text-sm font-medium transition-colors ${
                  isActive
                    ? "bg-agri-primary text-white shadow-sm"
                    : "text-emerald-100/85 hover:bg-white/10 hover:text-white"
                }`
              }
            >
              {item.icon}
              <span>{item.label}</span>
            </NavLink>
          ))}
        </nav>

        <div className="p-3 border-t border-white/10 space-y-1.5">
          <Link
            to="/"
            className="flex items-center gap-2 rounded-lg px-3 py-2 text-xs font-medium text-emerald-100 hover:bg-white/10"
          >
            <Home className="h-4 w-4" />
            Public Portal Home
          </Link>
          <button
            type="button"
            onClick={async () => {
              await logout();
              navigate("/login");
            }}
            className="w-full flex items-center gap-2 rounded-lg px-3 py-2 text-xs font-medium text-amber-200 hover:bg-white/10"
          >
            <LogOut className="h-4 w-4" />
            Sign Out
          </button>
        </div>
      </aside>

      {/* Main Content Area */}
      <div className="flex-1 flex flex-col min-w-0">
        {/* Top Navigation Bar */}
        <header className="sticky top-0 z-30 bg-white border-b border-agri-border px-4 lg:px-6 py-3 flex items-center justify-between gap-4">
          <div className="flex items-center gap-3">
            <button
              type="button"
              onClick={() => setSidebarOpen(true)}
              className="lg:hidden rounded-lg border border-agri-border p-2 text-agri-ink"
              aria-label="Open menu"
            >
              <Menu className="h-4 w-4" />
            </button>
            <div>
              <div className="flex items-center gap-1.5 text-xs text-agri-subink capitalize">
                <span>AgriSense</span>
                {crumbs.map((c, idx) => (
                  <React.Fragment key={idx}>
                    <ChevronRight className="h-3 w-3" />
                    <span>{c}</span>
                  </React.Fragment>
                ))}
              </div>
              <h1 className="text-lg font-bold text-agri-forest leading-tight">{title}</h1>
            </div>
          </div>

          <div className="flex items-center gap-2.5">
            <form onSubmit={handleQuickSearch} className="hidden md:flex items-center relative">
              <Search className="h-3.5 w-3.5 text-gray-400 absolute left-3" />
              <input
                type="text"
                value={quickSearch}
                onChange={(e) => setQuickSearch(e.target.value)}
                placeholder="Search advisories or crops..."
                className="w-56 rounded-lg border border-agri-border bg-agri-cream pl-8 pr-3 py-1.5 text-xs focus:border-agri-primary focus:outline-none"
              />
            </form>

            <select
              aria-label="Language"
              value={lang}
              onChange={(e) => setLang(e.target.value as "en" | "te")}
              className="rounded-lg border border-agri-border bg-white px-2.5 py-1.5 text-xs font-semibold text-agri-ink"
            >
              <option value="en">EN</option>
              <option value="te">తెలుగు</option>
            </select>

            <NotificationBell />

            <Link
              to="/app/profile"
              className="hidden sm:flex items-center gap-2 rounded-lg border border-agri-border bg-agri-cream px-2.5 py-1.5 text-xs font-medium text-agri-ink hover:bg-agri-beige"
            >
              <Activity className="h-3.5 w-3.5 text-agri-primary" />
              <span>Account</span>
            </Link>
          </div>
        </header>

        {/* Scrollable Content */}
        <main className="flex-1 overflow-y-auto p-4 lg:p-6 space-y-6">{children}</main>
      </div>
    </div>
  );
};
