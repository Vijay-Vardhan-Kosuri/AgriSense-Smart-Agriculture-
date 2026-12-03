import axios from "axios";

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000/api";

export const api = axios.create({
  baseURL: API_BASE_URL,
  timeout: 25000,
});

api.interceptors.request.use((config) => {
  const token = localStorage.getItem("agrisense_access");
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

let isRefreshing = false;

api.interceptors.response.use(
  (response) => response,
  async (error) => {
    const original = error.config;
    if (error.response?.status === 401 && !original._retry && !original.url?.includes("/auth/login")) {
      const refresh = localStorage.getItem("agrisense_refresh");
      if (refresh && !isRefreshing) {
        isRefreshing = true;
        original._retry = true;
        try {
          const res = await axios.post(`${API_BASE_URL}/core/auth/refresh/`, { refresh });
          localStorage.setItem("agrisense_access", res.data.access);
          if (res.data.refresh) {
            localStorage.setItem("agrisense_refresh", res.data.refresh);
          }
          original.headers.Authorization = `Bearer ${res.data.access}`;
          isRefreshing = false;
          return api(original);
        } catch {
          isRefreshing = false;
          localStorage.removeItem("agrisense_access");
          localStorage.removeItem("agrisense_refresh");
          localStorage.removeItem("agrisense_user");
        }
      }
    }
    return Promise.reject(error);
  }
);

export const downloadAuthorizedFile = async (url: string, filename: string) => {
  const res = await api.get(url, { responseType: "blob" });
  const blobUrl = window.URL.createObjectURL(new Blob([res.data]));
  const link = document.createElement("a");
  link.href = blobUrl;
  link.setAttribute("download", filename);
  document.body.appendChild(link);
  link.click();
  link.remove();
  window.URL.revokeObjectURL(blobUrl);
};
