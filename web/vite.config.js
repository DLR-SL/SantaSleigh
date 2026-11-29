import { defineConfig } from 'vite'

// A GitHub Pages project site is served from /<repo>/. The Pages workflow
// passes the prefix in via BASE_PATH (from actions/configure-pages); the
// fallback keeps `npm run dev` and local builds working.
const raw = process.env.BASE_PATH || '/SantaSleigh-CPACS/'
const base = raw.endsWith('/') ? raw : `${raw}/`

// three.js alone is above Vite's 500 kB warning limit
export default defineConfig({ base, build: { chunkSizeWarningLimit: 1000 } })
