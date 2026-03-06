/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  darkMode: "class",
  theme: {
    extend: {
      colors: {
        "primary": "#800000", // Maroon
        "primary-light": "#a52a2a", // Brownish/Maroon light
        "background-light": "#fff5f5", // Light maroon tint
        "background-dark": "#1a0505", // Very dark maroon
        "surface-dark": "#300d0d", // Dark maroon surface
      },
      fontFamily: {
        "display": ["Public Sans", "sans-serif"]
      },
      borderRadius: { "DEFAULT": "0.25rem", "lg": "0.5rem", "xl": "0.75rem", "full": "9999px" },
    },
  },
  plugins: [],
}
