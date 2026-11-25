import { defineConfig, loadEnv, normalizePath } from 'vite';

export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, process.cwd(), '');
  const target = process.env.API_PROXY_TARGET || env.API_PROXY_TARGET || 'http://localhost:8000';
  const proxy = Object.fromEntries(['/auth', '/vehicles', '/vehicle-brands'].map(path => [path, { target, changeOrigin: true }]));
  return {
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
