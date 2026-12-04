import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import { fileURLToPath } from 'node:url'
import type { Plugin as PostcssPlugin } from 'postcss'

// The Django admin styles bare elements with selectors such as `input[type='text']`, which outrank the UI's class
// selectors. `:not(#…)` gives the UI's own rules the weight of an id without requiring an ancestor, so popups attached
// to <body> are covered too.
const outrankDjangoAdmin: PostcssPlugin = {
  postcssPlugin: 'veratag-outrank-django-admin',
  Rule(rule) {
    rule.selectors = rule.selectors.map((selector) =>
      selector.startsWith('.veratag') ? `:not(#veratag-django-admin)${selector}` : selector,
    )
  },
}

export default defineConfig({
  root: fileURLToPath(new URL('.', import.meta.url)),
  base: './',
  plugins: [react()],
  css: { postcss: { plugins: [outrankDjangoAdmin] } },
  build: {
    outDir: '../../../assets/admin',
    emptyOutDir: true,
    rollupOptions: {
      output: {
        inlineDynamicImports: true,
        entryFileNames: 'veratag-admin-ui.js',
        chunkFileNames: 'veratag-admin-ui-[name].js',
        assetFileNames: (assetInfo) => {
          if (assetInfo.names.includes('index.css')) {
            return 'veratag-admin-ui.css'
          }

          return 'veratag-admin-ui-[name][extname]'
        },
      },
    },
  },
})
