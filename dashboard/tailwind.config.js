/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        tarmac: "#14181C",
        board: "#1F262C",
        "flap-amber": "#F2A93B",
        "runway-teal": "#2BA6A4",
        "beacon-coral": "#E8604A",
        fog: "#8B95A1",
      },
      fontFamily: {
        display: ['"IBM Plex Mono"', "monospace"],
        body: ["Inter", "sans-serif"],
      },
      borderRadius: {
        base: "2px",
      },
      spacing: {
        base: "8px",
      },
    },
  },
  plugins: [],
};
