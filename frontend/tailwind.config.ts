import type { Config } from "tailwindcss";

const config: Config = {
  content: ["./app/**/*.{ts,tsx}", "./components/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        paper: "var(--app-paper)",
        ink: "var(--app-ink)",
        muted: "var(--app-muted)",
        brand: "var(--color-primary)",
        forest: "var(--color-secondary)",
      },
      fontFamily: {
        brand: ["var(--font-brand)", "system-ui", "sans-serif"],
      },
    },
  },
  plugins: [],
};

export default config;
