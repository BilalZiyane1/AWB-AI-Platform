/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,ts,jsx,tsx}"],
  theme: {
    extend: {
      colors: {
        awb: {
          gold: {
            50: "#FDF8E8",
            100: "#FAF0C8",
            200: "#F3DE8A",
            300: "#ECCC4D",
            400: "#D4A017",
            500: "#C69214",
            600: "#A67A10",
            700: "#85610D",
            800: "#6B4E0B",
            900: "#503A08",
          },
          red: {
            50: "#FDE8E6",
            100: "#FACCC8",
            200: "#F49991",
            300: "#EF665A",
            400: "#DA291C",
            500: "#C42518",
            600: "#A31E14",
            700: "#831810",
            800: "#62120C",
            900: "#420C08",
          },
        },
      },
      fontFamily: {
        sans: [
          "Inter",
          "system-ui",
          "-apple-system",
          "Segoe UI",
          "Roboto",
          "sans-serif",
        ],
      },
    },
  },
  plugins: [],
};
