export const ROLE_LABELS: Record<string, string> = {
  SUPER_ADMIN: "Super Admin",
  PLATFORM_ADMIN: "Platform Admin",
  ML_DATA_ADMIN: "ML & Data Science Admin",
  AGRONOMIST: "Agronomist",
  FIELD_OFFICER: "Field Officer",
  MARKET_ANALYST: "Market Analyst",
  FARMER: "Farmer",
};

export const ROLE_HOME_ROUTES: Record<string, string> = {
  SUPER_ADMIN: "/app/dashboard/super-admin",
  PLATFORM_ADMIN: "/app/dashboard/platform-admin",
  ML_DATA_ADMIN: "/app/dashboard/ml-admin",
  AGRONOMIST: "/app/dashboard/agronomist",
  FIELD_OFFICER: "/app/dashboard/field-officer",
  MARKET_ANALYST: "/app/dashboard/market-analyst",
  FARMER: "/app/dashboard/farmer",
};

export const INDIAN_STATES = [
  "Telangana",
  "Andhra Pradesh",
  "Maharashtra",
  "Punjab",
  "Karnataka",
  "Madhya Pradesh",
  "Tamil Nadu",
  "Uttar Pradesh",
  "Gujarat",
  "West Bengal",
];

export const SOIL_TYPES = ["Alluvial", "Black", "Red", "Loamy", "Clay", "Sandy", "Laterite"];
export const IRRIGATION_TYPES = ["Drip", "Sprinkler", "Canal", "Borewell", "Rainfed"];
export const SEASONS = ["Kharif", "Rabi", "Zaid"];

export const formatINR = (amount: number | string) => {
  const num = Number(amount);
  if (Number.isNaN(num)) return "₹0";
  return new Intl.NumberFormat("en-IN", {
    style: "currency",
    currency: "INR",
    maximumFractionDigits: 0,
  }).format(num);
};
