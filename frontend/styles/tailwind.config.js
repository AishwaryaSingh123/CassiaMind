/** @type {import('tailwindcss').Config} */
module.exports = {
  content: [
    "../**/*.html",
    "../**/*.js",
    "../**/*.ts",
    "../**/*.jsx",
    "../**/*.tsx"
  ],
  theme: {
    extend: {
      colors: {
        // CaissaMinds custom color palette
        'bg-primary': '#0f1117',
        'bg-secondary': '#1a1d2e',
        'bg-card': '#1e2235',
        'bg-hover': '#252840',
        'border-color': '#2d3154',
        'accent-gold': '#c9a84c',
        'accent-gold-hover': '#e2c068',
        'text-primary': '#e8e8f0',
        'text-secondary': '#8b90b0',
        'text-muted': '#555878',
        'success': '#4caf82',
        'warning': '#e8a84c',
        'danger': '#e85c4c',
        'engine-blue': '#4c9ae8',
      },
      fontFamily: {
        'inter': ['Inter', 'sans-serif'],
      }
    },
  },
  plugins: [],
}
