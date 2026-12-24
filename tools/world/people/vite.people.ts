import { defineConfig } from 'vite';
// The people workbench: its own port and cache, so it can run beside the other parts' servers.
export default defineConfig({ root: new URL('../../../', import.meta.url).pathname, base: './', cacheDir: 'node_modules/.vite-people', server: { port: 5213, strictPort: true, hmr: false } });
