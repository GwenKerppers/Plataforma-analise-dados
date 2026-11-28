/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        // Cor de ação principal. Contraste do texto branco sobre brand-700 > 7:1 (WCAG AA/AAA).
        brand: { 50: "#eef2ff", 600: "#4338ca", 700: "#3730a3", 800: "#312e81" },
      },
    },
  },
  plugins: [],
};
