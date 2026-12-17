/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,ts,jsx,tsx}'],
  theme: {
    extend: {
      fontFamily: {
        sans: ['Archivo Variable', 'Arial', 'sans-serif'],
      },
      colors: {
        ink: '#17191b',
        muted: '#5b6166',
        line: '#d9dcdd',
        track: { DEFAULT: '#c92a1c', dark: '#a81f13' },
      },
    },
  },
  plugins: [],
}
