/** @type {import('tailwindcss').Config} */
export default {
  darkMode: "class",
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        // near-black canvas + layered surfaces (monochrome, "Krishvain" theme)
        ink: {
          950: "#000000",
          900: "#070707",
          800: "#0d0d0f",
          700: "#141417",
          600: "#1c1c21",
          500: "#2a2a30",
        },
        paper: "#f7f7f7", // primary text / solid display
        mute: "#8b8b90", // secondary text
        faint: "#5a5a60", // tertiary / captions
        // single restrained warm signal, reserved for the data (confidence heat) only
        heat: {
          low: "#d9a441",
          mid: "#e07b4a",
          high: "#e2524a",
        },
      },
      fontFamily: {
        sans: ["Inter", "ui-sans-serif", "system-ui", "sans-serif"],
        display: ["Inter", "ui-sans-serif", "system-ui", "sans-serif"],
        mono: ["'JetBrains Mono'", "ui-monospace", "monospace"],
      },
      letterSpacing: {
        tightest: "-0.04em",
        tightish: "-0.02em",
        label: "0.22em",
      },
      boxShadow: {
        soft: "0 24px 80px -32px rgba(0,0,0,0.9)",
        ring: "inset 0 0 0 1px rgba(255,255,255,0.08)",
      },
      keyframes: {
        marquee: {
          "0%": { transform: "translateX(0)" },
          "100%": { transform: "translateX(-50%)" },
        },
        shimmer: { "100%": { transform: "translateX(100%)" } },
      },
      animation: {
        marquee: "marquee 32s linear infinite",
        "marquee-slow": "marquee 48s linear infinite",
        shimmer: "shimmer 1.6s infinite",
      },
    },
  },
  plugins: [],
};
