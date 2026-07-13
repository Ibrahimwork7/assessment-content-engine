import type { Config } from 'tailwindcss'

export default {
  content: ['./index.html', './src/**/*.{js,ts,jsx,tsx}'],
  theme: {
    extend: {
      colors: {
        midnight: '#07111f', ink: '#0b1020', surface: '#151d2c',
        elevated: '#202a3f', line: '#2d3850', accent: '#5b8cff',
        'accent-bright': '#7aa2ff',
      },
      fontFamily: { sans: ['Inter', 'Segoe UI', 'sans-serif'] },
      boxShadow: { panel: '0 24px 70px rgba(0, 0, 0, 0.32)' },
    },
  },
  plugins: [],
} satisfies Config
