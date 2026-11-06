import type { Config } from "tailwindcss";

const config: Config = {
  content: ["./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        ink: "#0b1c2c",
        paper: "#f6f8f7",
        accent: {
          50: "#eef8f5",
          100: "#d7efe8",
          200: "#aeddd1",
          300: "#7cc5b3",
          400: "#4ba690",
          500: "#2f8874",
          600: "#226d5e",
          700: "#1c584d",
          800: "#194840",
          900: "#173c36"
        },
        warm: "#c97b4a"
      },
      fontFamily: {
        sans: [
          "ui-sans-serif",
          "system-ui",
          "-apple-system",
          "Segoe UI",
          "Roboto",
          "Helvetica Neue",
          "Arial",
          "sans-serif"
        ],
        mono: ["ui-monospace", "SFMono-Regular", "Menlo", "Consolas", "monospace"]
      },
      boxShadow: {
        card: "0 1px 2px rgba(11, 28, 44, 0.04), 0 12px 32px rgba(11, 28, 44, 0.06)"
      },
      keyframes: {
        rise: {
          "0%": { opacity: "0", transform: "translateY(8px)" },
          "100%": { opacity: "1", transform: "translateY(0)" }
        }
      },
      animation: {
        rise: "rise 0.45s ease-out both"
      }
    }
  },
  plugins: []
};

export default config;
