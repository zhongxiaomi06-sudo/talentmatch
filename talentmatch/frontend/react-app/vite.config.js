import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

// https://vite.dev/config/
export default defineConfig({
  plugins: [react()],
  build: {
    // React + Ant Design vendor bundles legitimately exceed the default 500 kB
    // warning; raise the threshold rather than forcing suboptimal splits.
    chunkSizeWarningLimit: 1000,
    rollupOptions: {
      output: {
        manualChunks(id) {
          // Split heavy icon and react vendor code so the main application
          // chunks stay small and page chunks can be cached independently.
          if (id.includes('node_modules')) {
            if (id.includes('@ant-design/icons')) {
              return 'icons-vendor'
            }
            if (id.includes('react') || id.includes('scheduler') || id.includes('use-sync-external-store')) {
              return 'react-vendor'
            }
          }
        },
      },
    },
  },
})
