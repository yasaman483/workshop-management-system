import { defineConfig, loadEnv } from 'vite';

export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, process.cwd(), '');
  const target = process.env.API_PROXY_TARGET || env.API_PROXY_TARGET || 'http://localhost:8000';
  const proxy = { '/auth': { target, changeOrigin: true } };
  return {
    esbuild: { jsx: 'automatic' },
    server: { proxy },
    preview: { proxy },
  };
});
