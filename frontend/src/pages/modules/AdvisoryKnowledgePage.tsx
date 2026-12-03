import React, { useEffect, useState } from "react";
import { BookOpen, Plus } from "lucide-react";
import { useSearchParams } from "react-router-dom";
import { DashboardLayout } from "../../components/DashboardLayout";
import { useLanguage } from "../../i18n/LanguageContext";
import { api } from "../../lib/api";
import { useAuth } from "../../lib/auth";

export const AdvisoryKnowledgePage: React.FC = () => {
  const { hasRole } = useAuth();
  const { lang } = useLanguage();
  const [params] = useSearchParams();
  const [advisories, setAdvisories] = useState<any[]>([]);
  const [search, setSearch] = useState(params.get("q") || "");
  const [form, setForm] = useState({
    title: "",
    title_te: "",
    summary: "",
    content: "",
    crop_name: "",
    state: "Telangana",
    season: "Kharif",
    category: "CROP_GUIDANCE",
  });
  const [msg, setMsg] = useState("");

  const canPublish = hasRole("SUPER_ADMIN", "PLATFORM_ADMIN", "AGRONOMIST");

  const load = () => {
    api.get("/core/advisories/").then((r) => setAdvisories(r.data.results || r.data || []));
  };

  useEffect(() => {
    load();
  }, []);

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    await api.post("/core/advisories/", { ...form, is_published: true });
    setMsg("Agricultural advisory published.");
    setForm({ title: "", title_te: "", summary: "", content: "", crop_name: "", state: "Telangana", season: "Kharif", category: "CROP_GUIDANCE" });
    load();
  };

  const filtered = advisories.filter(
    (a) =>
      !search.trim() ||
      a.title.toLowerCase().includes(search.toLowerCase()) ||
      (a.crop_name || "").toLowerCase().includes(search.toLowerCase()) ||
      a.content.toLowerCase().includes(search.toLowerCase())
  );

  return (
    <DashboardLayout title="Agricultural Knowledge & Advisories">
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        <div className={`${canPublish ? "lg:col-span-7" : "lg:col-span-12"} space-y-4`}>
          <div className="agri-card p-4">
            <input
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Search advisories by crop, pest, or season..."
              className="agri-input"
            />
          </div>
          {filtered.map((a) => (
            <article key={a.id} className="agri-card p-5 space-y-2">
              <div className="flex items-center justify-between text-xs">
                <span className="rounded bg-agri-mutedGreen px-2.5 py-0.5 font-semibold text-agri-forest">
                  {a.category.replace(/_/g, " ")}
                </span>
                <span className="text-agri-subink">{a.crop_name || "General"} • {a.state} • {a.season}</span>
              </div>
              <h2 className="text-base font-bold text-agri-forest">
                {lang === "te" && a.title_te ? a.title_te : a.title}
              </h2>
              <p className="text-xs text-agri-ink leading-relaxed">
                {lang === "te" && a.content_te ? a.content_te : a.content}
              </p>
              <p className="text-[11px] text-agri-primary font-medium pt-1">Published by {a.author_name}</p>
            </article>
          ))}
        </div>

        {canPublish && (
          <div className="lg:col-span-5 agri-card p-5 h-fit">
            <h2 className="text-sm font-bold text-agri-forest mb-3 flex items-center gap-2">
              <Plus className="h-4 w-4 text-agri-primary" /> Publish New Advisory
            </h2>
            {msg && <p className="mb-3 rounded bg-agri-mutedGreen p-2.5 text-xs text-agri-primary">{msg}</p>}
            <form onSubmit={submit} className="space-y-3 text-xs">
              <input required value={form.title} onChange={(e) => setForm({ ...form, title: e.target.value })} placeholder="Advisory Title (English) *" className="agri-input" />
              <input value={form.title_te} onChange={(e) => setForm({ ...form, title_te: e.target.value })} placeholder="Advisory Title (Telugu, optional)" className="agri-input" />
              <input required value={form.summary} onChange={(e) => setForm({ ...form, summary: e.target.value })} placeholder="Short Summary *" className="agri-input" />
              <textarea required rows={4} value={form.content} onChange={(e) => setForm({ ...form, content: e.target.value })} placeholder="Detailed agronomic guidance..." className="agri-input" />
              <div className="grid grid-cols-2 gap-2">
                <input value={form.crop_name} onChange={(e) => setForm({ ...form, crop_name: e.target.value })} placeholder="Crop (e.g. Cotton)" className="agri-input" />
                <select value={form.category} onChange={(e) => setForm({ ...form, category: e.target.value })} className="agri-input">
                  <option value="CROP_GUIDANCE">Crop Guidance</option>
                  <option value="PEST_DISEASE">Pest &amp; Disease</option>
                  <option value="IRRIGATION">Irrigation</option>
                  <option value="SOIL_HEALTH">Soil Health</option>
                  <option value="ANNOUNCEMENT">Announcement</option>
                </select>
              </div>
              <button type="submit" className="agri-btn-primary w-full"><BookOpen className="h-4 w-4" /> Publish Advisory</button>
            </form>
          </div>
        )}
      </div>
    </DashboardLayout>
  );
};
