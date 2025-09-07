import { defineConfig } from 'vite'
import { resolve } from 'path'

export default defineConfig({
  // Build configuration for Flask static assets
  build: {
    outDir: 'src/presentation/web/static/js',
    lib: {
      entry: {
        'graph-manager': resolve(__dirname, 'src/presentation/web/static/js/graph-manager.ts'),
        'data-controller': resolve(__dirname, 'src/presentation/web/static/js/data-controller.ts'),
        'interaction-handler': resolve(__dirname, 'src/presentation/web/static/js/interaction-handler.ts')
      },
      formats: ['es']  // ES modules for modern browsers
    },
    rollupOptions: {
      external: ['3d-force-graph', 'three'],  // External dependencies loaded via CDN
      output: {
        entryFileNames: '[name].js',
        chunkFileNames: '[name].js',
        assetFileNames: '[name].[ext]'
      }
    },
    sourcemap: true,
    minify: 'terser'
  },
  
  // Development server for testing
  server: {
    port: 3000,
    proxy: {
      '/api': 'http://localhost:5000',  // Proxy API calls to Flask
      '/static': 'http://localhost:5000'  // Proxy static assets to Flask
    }
  },
  
  resolve: {
    alias: {
      '@': resolve(__dirname, 'src')
    }
  }
})