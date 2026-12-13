import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';

// The Flask backend runs on :5000; /api calls are proxied so no CORS or hard-coded URLs are needed.
export default defineConfig({
  plugins: [react()],
  server: { port: 5173, proxy: { '/api': process.env.BACKEND_URL || 'http://127.0.0.1:5000' } },
});
