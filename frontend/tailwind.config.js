/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,ts,jsx,tsx}"],
  theme: {
    extend: {
      colors: {
        ink: {
          950: "#0B0F14",
          900: "#111826",
          800: "#1A2332",
          700: "#243044",
          600: "#33415A",
        },
        signal: {
          500: "#3E7BFA",
          400: "#5C93FF",
          300: "#8FB4FF",
        },
        alert: {
          500: "#E2542B",
        },
        mist: {
          400: "#7C8798",
          200: "#C7CEDA",
          50: "#F4F6F9",
        },
      },
      fontFamily: {
        display: ["'Space Grotesk'", "system-ui", "sans-serif"],
        body: ["'Inter'", "system-ui", "sans-serif"],
        mono: ["'JetBrains Mono'", "ui-monospace", "monospace"],
      },
      borderRadius: {
        sm: "4px",
      },
    },
  },
  plugins: [],
};
