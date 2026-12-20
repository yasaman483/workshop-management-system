import { defineConfig, loadEnv, normalizePath } from 'vite';

export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, process.cwd(), '');
  const target = process.env.API_PROXY_TARGET || env.API_PROXY_TARGET || 'http://localhost:8000';
  // Regex key: proxy the workshop API only, so a plain '/workshops' prefix does
  // not also swallow the standalone /workshops.html reference page.
  const proxy = {
    ...Object.fromEntries(['/auth', '/appointments', '/media', '/vehicles', '/vehicle-brands', '/notifications', '/reviews'].map(path => [path, { target, changeOrigin: true }])),
    '^/admin/[^?]': { target, changeOrigin: true },
    '^/workshops(?:/|\\?|$)': { target, changeOrigin: true },
  };
  return {
    build: { rollupOptions: { input: ['index.html', 'workshops.html'] } },
    esbuild: { jsx: 'automatic' },
    server: {
      proxy,
      watch: {
        usePolling: process.env.CHOKIDAR_USEPOLLING === 'true',
        interval: 500,
        ignored: ['.local', 'test-reports', 'tests', 'UI'].map(directory => `${normalizePath(process.cwd())}/${directory}/**`),
      },
    },
    preview: { proxy },
  };
});
