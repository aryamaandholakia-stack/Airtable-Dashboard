/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        beco: {
          ink: "#111111",
          paper: "#FFFFFF",
          muted: "#666666",
          line: "#E5E5E5",
          accent: "#1F3B73",
        },
      },
      fontFamily: {
        sans: ["Inter", "ui-sans-serif", "system-ui"],
      },
    },
  },
  plugins: [],
};
