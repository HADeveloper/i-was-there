import { defineConfig } from 'vite';
export default defineConfig({ root: new URL('../../..', import.meta.url).pathname, base: './', cacheDir: 'node_modules/.vite-land', server: { port: 5211, strictPort: true, hmr: false, watch: { ignored: ['**/art/**', '**/shots/**'] } } });
