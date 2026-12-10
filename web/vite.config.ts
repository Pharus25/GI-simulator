import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';

export default defineConfig({
  // Relative asset paths, so the built site works from any folder of a static host.
  base: './',
  plugins: [react()],
  worker: { format: 'es' },
  // The default team and rotation are read from ../configs/battle.
  server: { fs: { allow: ['..'] } },
  optimizeDeps: { exclude: ['pyodide'] },
});
