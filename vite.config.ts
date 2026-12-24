import { defineConfig } from 'vite';
// Several people work here at once: `PORT=5211 npx vite --bypass-lock` gives each their own server and cache.
const port = +(process.env.PORT || 5199);
export default defineConfig({ base: './', cacheDir: `node_modules/.vite-${port}`, server: { port, strictPort: true, hmr: process.env.HMR !== '0' && !process.env.PORT, watch: { ignored: ['**/art/**', '**/.venv/**', '**/tools/**'] } }, build: { target: 'es2022', chunkSizeWarningLimit: 1500, assetsInlineLimit: 0 } });
