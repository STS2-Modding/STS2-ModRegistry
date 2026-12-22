/// <reference types="vitest/config" />
import { defineConfig, type Plugin } from 'vite'
import vue from '@vitejs/plugin-vue'
import { readFileSync } from 'node:fs'
import { fileURLToPath } from 'node:url'

// The repo-root registry.json is the single source of truth. It is served in dev
// and emitted as dist/registry.json on build (the fixed delivery path for other tools).
const registryPath = fileURLToPath(new URL('../registry.json', import.meta.url))

function registryFile(): Plugin {
  return {
    name: 'registry-json',
    configureServer(server) {
      server.middlewares.use((req, res, next) => {
        if (req.url?.split('?')[0].endsWith('/registry.json')) {
          res.setHeader('Content-Type', 'application/json; charset=utf-8')
          res.end(readFileSync(registryPath))
        } else next()
      })
    },
    generateBundle() {
      this.emitFile({ type: 'asset', fileName: 'registry.json', source: readFileSync(registryPath) })
    },
  }
}

export default defineConfig({
  base: './',
  plugins: [vue(), registryFile()],
  test: { environment: 'jsdom', include: ['tests/**/*.test.ts'] },
})
