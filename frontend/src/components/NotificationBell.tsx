import React, { useEffect, useState } from "react";
import { Bell, CheckCheck } from "lucide-react";
import { useNavigate } from "react-router-dom";
import { api } from "../lib/api";

interface NotificationItem {
  id: number;
  title: string;
  message: string;
  category: string;
  severity: string;
  is_read: boolean;
  link: string;
  created_at: string;
}

export const NotificationBell: React.FC = () => {
  const [open, setOpen] = useState(false);
  const [items, setItems] = useState<NotificationItem[]>([]);
  const navigate = useNavigate();

  const load = async () => {
    try {
      const res = await api.get("/core/notifications/");
      setItems(res.data.results || res.data || []);
    } catch {
      // ignore
    }
  };

  useEffect(() => {
    load();
  }, []);

  const unreadCount = items.filter((i) => !i.is_read).length;

  const markRead = async (item: NotificationItem) => {
    try {
      await api.post(`/core/notifications/${item.id}/mark_read/`);
      setItems((prev) => prev.map((x) => (x.id === item.id ? { ...x, is_read: true } : x)));
      if (item.link) {
        setOpen(false);
        navigate(item.link);
      }
    } catch {
      // ignore
    }
  };

  const markAllRead = async () => {
    try {
      await api.post("/core/notifications/mark_all_read/");
      setItems((prev) => prev.map((x) => ({ ...x, is_read: true })));
    } catch {
      // ignore
    }
  };

  return (
    <div className="relative">
      <button
        type="button"
        onClick={() => {
          setOpen((o) => !o);
          if (!open) load();
        }}
        className="relative rounded-lg border border-agri-border bg-white p-2 text-agri-ink hover:bg-agri-beige"
        aria-label="Notifications"
      >
        <Bell className="h-4 w-4" />
        {unreadCount > 0 && (
          <span className="absolute -right-1 -top-1 flex h-4 min-w-[16px] items-center justify-center rounded-full bg-agri-accentWarm px-1 text-[10px] font-bold text-white">
            {unreadCount}
          </span>
        )}
      </button>

      {open && (
        <div className="absolute right-0 mt-2 w-80 rounded-xl border border-agri-border bg-white shadow-lg z-50">
          <div className="flex items-center justify-between border-b border-agri-border px-4 py-2.5">
            <span className="text-sm font-semibold text-agri-forest">Notifications</span>
            {unreadCount > 0 && (
              <button
                type="button"
                onClick={markAllRead}
                className="inline-flex items-center gap-1 text-xs font-medium text-agri-primary hover:underline"
              >
                <CheckCheck className="h-3.5 w-3.5" />
                Mark all read
              </button>
            )}
          </div>
          <div className="max-h-80 overflow-y-auto divide-y divide-agri-border">
            {items.length === 0 ? (
              <p className="p-4 text-xs text-agri-subink">No notifications yet.</p>
            ) : (
              items.slice(0, 10).map((n) => (
                <button
                  type="button"
                  key={n.id}
                  onClick={() => markRead(n)}
                  className={`w-full text-left px-4 py-3 hover:bg-agri-cream transition-colors ${
                    n.is_read ? "opacity-75" : "bg-emerald-50/40"
                  }`}
                >
                  <div className="flex items-center justify-between gap-2">
                    <span className="text-xs font-semibold text-agri-ink">{n.title}</span>
                    {!n.is_read && <span className="h-2 w-2 rounded-full bg-agri-accentWarm shrink-0" />}
                  </div>
                  <p className="mt-0.5 text-xs text-agri-subink line-clamp-2">{n.message}</p>
                </button>
              ))
            )}
          </div>
        </div>
      )}
    </div>
  );
};
