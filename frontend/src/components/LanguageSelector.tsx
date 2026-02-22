import React from "react";
import { LanguageInfo } from "../types/messages";

// Static fallback list — will be replaced by server-sent list on connect
export const DEFAULT_LANGUAGES: LanguageInfo[] = [
  { code: "hi", name: "Hindi" },
  { code: "mr", name: "Marathi" },
  { code: "gu", name: "Gujarati" },
  { code: "bn", name: "Bengali" },
  { code: "ta", name: "Tamil" },
  { code: "te", name: "Telugu" },
  { code: "kn", name: "Kannada" },
  { code: "ml", name: "Malayalam" },
  { code: "pa", name: "Punjabi" },
  { code: "ur", name: "Urdu" },
];

// Native script labels shown in the dropdown alongside the English name
const NATIVE_LABELS: Record<string, string> = {
  hi: "हिन्दी",
  mr: "मराठी",
  gu: "ગુજરાતી",
  bn: "বাংলা",
  ta: "தமிழ்",
  te: "తెలుగు",
  kn: "ಕನ್ನಡ",
  ml: "മലയാളം",
  pa: "ਪੰਜਾਬੀ",
  ur: "اردو",
};

interface Props {
  languages: LanguageInfo[];
  selected: string;
  disabled: boolean;
  onChange: (code: string) => void;
}

export const LanguageSelector: React.FC<Props> = ({
  languages,
  selected,
  disabled,
  onChange,
}) => {
  return (
    <div style={{ display: "flex", alignItems: "center", gap: "10px" }}>
      <label
        htmlFor="lang-select"
        style={{ fontSize: "13px", color: "#9ca3af", whiteSpace: "nowrap" }}
      >
        Speak in:
      </label>
      <select
        id="lang-select"
        value={selected}
        disabled={disabled}
        onChange={(e) => onChange(e.target.value)}
        style={{
          padding: "8px 12px",
          fontSize: "14px",
          background: disabled ? "#1f2937" : "#111827",
          color: disabled ? "#6b7280" : "#e5e7eb",
          border: "1px solid #374151",
          borderRadius: "8px",
          cursor: disabled ? "not-allowed" : "pointer",
          outline: "none",
          appearance: "none",
          WebkitAppearance: "none",
          backgroundImage:
            "url(\"data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='12' height='12' viewBox='0 0 12 12'%3E%3Cpath fill='%236b7280' d='M6 8L1 3h10z'/%3E%3C/svg%3E\")",
          backgroundRepeat: "no-repeat",
          backgroundPosition: "right 10px center",
          paddingRight: "30px",
          minWidth: "180px",
        }}
      >
        {languages.map((lang) => (
          <option key={lang.code} value={lang.code}>
            {NATIVE_LABELS[lang.code]
              ? `${lang.name} — ${NATIVE_LABELS[lang.code]}`
              : lang.name}
          </option>
        ))}
      </select>
    </div>
  );
};
