/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,ts,jsx,tsx}"],
  darkMode: "class",
  theme: {
    extend: {
      colors: {
        brand: {
          50: "#f2f6ff", 100: "#e4edff", 300: "#9db8ff", 500: "#4f6fff",
          600: "#3a54e0", 700: "#2c40b3", 900: "#1a2566",
        },
      },
    },
  },
  plugins: [],
}
