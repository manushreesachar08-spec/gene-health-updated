/** @type {import('tailwindcss').Config} */
export default {
  darkMode: 'class',
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        obsidian: {
          950: '#060810',
          900: '#090B14',
          800: '#101426',
          700: '#181E38',
        },
        navy: {
          900: '#090B14',
          800: '#101426',
          700: '#181E38',
        },
        iris: {
          600: '#5046E5',
          500: '#635BFF',
          400: '#7C6CF6',
        },
        jade: {
          600: '#059669',
          500: '#10B981',
          400: '#14D89C',
        },
        wisteria: {
          400: '#A78BFA',
          300: '#C4B5FD',
          200: '#DDD6FE',
        },
        champagne: {
          500: '#EAB308',
          400: '#F3D078',
          300: '#FDE68A',
        },
        teal: {
          600: '#10B981',
          500: '#14D89C',
          50: '#ecfdf5',
        },
      },
      fontFamily: {
        sans: ['"Plus Jakarta Sans"', 'Inter', 'system-ui', '-apple-system', 'sans-serif'],
        mono: ['"JetBrains Mono"', 'ui-monospace', 'SFMono-Regular', 'monospace'],
      },
    },
  },
  plugins: [],
}
