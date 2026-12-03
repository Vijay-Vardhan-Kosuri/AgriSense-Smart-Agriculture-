/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        agri: {
          primary: '#2E7D32',
          primaryHover: '#236427',
          forest: '#14452F',
          accent: '#D97706',
          accentWarm: '#E67E22',
          cream: '#FAF8F5',
          beige: '#F2EFE9',
          surface: '#FFFFFF',
          mutedGreen: '#E8F5E9',
          border: '#E2E0D8',
          ink: '#1F2933',
          subink: '#52606D',
        }
      },
      fontFamily: {
        sans: ['Inter', 'system-ui', '-apple-system', 'Segoe UI', 'Roboto', 'sans-serif'],
      }
    },
  },
  plugins: [],
}
