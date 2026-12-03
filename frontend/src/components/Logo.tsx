import React from "react";

interface LogoProps {
  compact?: boolean;
  lightText?: boolean;
}

export const Logo: React.FC<LogoProps> = ({ compact = false, lightText = false }) => {
  return (
    <div className="inline-flex items-center gap-2.5 select-none">
      <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-agri-primary shadow-sm border border-agri-forest/20">
        <svg viewBox="0 0 32 32" className="h-6 w-6" aria-hidden="true">
          <path
            d="M16 4C10 7 6 12.5 6 19c0 4.5 3.5 8.5 10 9 6.5-.5 10-4.5 10-9 0-6.5-4-12-10-15z"
            fill="#E8F5E9"
          />
          <path d="M16 8v18M16 14l5-3.5M16 18.5l-5-3.5M16 22l4.5-3" stroke="#14452F" strokeWidth="1.8" strokeLinecap="round" fill="none" />
          <circle cx="24" cy="8" r="3" fill="#E67E22" />
        </svg>
      </div>
      {!compact && (
        <div className="leading-tight">
          <div className={`text-base font-bold tracking-tight ${lightText ? "text-white" : "text-agri-forest"}`}>
            AgriSense <span className="text-agri-accentWarm">Intelligence</span>
          </div>
          <div className={`text-[11px] font-medium ${lightText ? "text-emerald-100/80" : "text-agri-subink"}`}>
            Smart Crop &amp; Farm Analytics
          </div>
        </div>
      )}
    </div>
  );
};
