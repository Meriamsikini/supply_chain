import type { Config } from "tailwindcss";

const config: Config = {
  content: [
    "./pages/**/*.{js,ts,jsx,tsx,mdx}",
    "./components/**/*.{js,ts,jsx,tsx,mdx}",
    "./app/**/*.{js,ts,jsx,tsx,mdx}",
  ],
  theme: {
    extend: {
      colors: {
        bg: "#0F1117",
        surface: "#1A1F2E",
        "surface-2": "#232B3E",
        border: "#2D3748",
        primary: "#6366F1",
        "primary-dark": "#4F52C9",
        secondary: "#8B5CF6",
        success: "#10B981",
        warning: "#F59E0B",
        danger: "#EF4444",
        muted: "#64748B",
        text: "#E2E8F0",
        "text-muted": "#94A3B8",
      },
    },
  },
  plugins: [],
};

export default config;
