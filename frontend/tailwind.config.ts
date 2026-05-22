import type { Config } from "tailwindcss";

const config: Config = {
  content: [
    "./src/**/*.{js,ts,jsx,tsx,mdx}"
  ],
  theme: {
    extend: {
      colors: {
        sand: "#f3efe4",
        ink: "#1f2937",
        ember: "#b45309",
        moss: "#556b2f",
        "brand-cream": "#f6f1e7",
        "brand-ink": "#132238",
        "brand-ocean": "#0f766e",
        "brand-ocean-dark": "#115e59",
        "brand-gold": "#c27a1f"
      },
      boxShadow: {
        soft: "0 20px 50px rgba(15, 23, 42, 0.08)"
      }
    }
  },
  plugins: []
};

export default config;
