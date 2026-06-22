import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

// https://vite.dev/config/
export default defineConfig({
  plugins: [react()],
  build: {
    // React + Ant Design vendor bundles legitimately exceed the default 500 kB
    // warning; raise the threshold rather than forcing suboptimal splits.
    chunkSizeWarningLimit: 1000,
  },
})
