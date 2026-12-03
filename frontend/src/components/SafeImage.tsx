import React, { useState } from "react";
import { Sprout } from "lucide-react";

interface SafeImageProps {
  src?: string;
  alt: string;
  caption?: string;
  className?: string;
}

/**
 * Displays genuine licensed photographic assets with an automatic CSS-based
 * agricultural placeholder fallback when offline or if external image loading fails.
 */
export const SafeImage: React.FC<SafeImageProps> = ({ src, alt, caption, className = "" }) => {
  const [failed, setFailed] = useState(!src);

  if (failed || !src) {
    return (
      <div
        role="img"
        aria-label={alt}
        className={`relative overflow-hidden bg-gradient-to-br from-agri-forest via-agri-primary to-emerald-700 text-white flex flex-col justify-end p-5 ${className}`}
      >
        <div
          className="absolute inset-0 opacity-15"
          style={{
            backgroundImage:
              "repeating-linear-gradient(135deg, #ffffff 0px, #ffffff 2px, transparent 2px, transparent 18px)",
          }}
        />
        <div className="relative z-10 flex items-center gap-2.5">
          <div className="rounded-lg bg-white/15 p-2">
            <Sprout className="h-5 w-5 text-amber-300" />
          </div>
          <div>
            <p className="text-sm font-semibold">{caption || alt}</p>
            <p className="text-xs text-emerald-100">AgriSense Verified Field Visual</p>
          </div>
        </div>
      </div>
    );
  }

  return (
    <img
      src={src}
      alt={alt}
      loading="lazy"
      onError={() => setFailed(true)}
      className={className}
    />
  );
};
