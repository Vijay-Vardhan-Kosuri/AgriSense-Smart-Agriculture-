import React, { createContext, useContext, useState } from "react";
import { en, TranslationDict } from "./en";
import { te } from "./te";

export type LangCode = "en" | "te";

interface LanguageCtx {
  lang: LangCode;
  setLang: (l: LangCode) => void;
  t: TranslationDict;
}

const LanguageContext = createContext<LanguageCtx>({
  lang: "en",
  setLang: () => {},
  t: en,
});

export const LanguageProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [lang, setLangState] = useState<LangCode>(() => {
    const saved = localStorage.getItem("agrisense_lang");
    return saved === "te" ? "te" : "en";
  });

  const setLang = (next: LangCode) => {
    setLangState(next);
    localStorage.setItem("agrisense_lang", next);
  };

  const t = lang === "te" ? te : en;
  return <LanguageContext.Provider value={{ lang, setLang, t }}>{children}</LanguageContext.Provider>;
};

export const useLanguage = () => useContext(LanguageContext);
