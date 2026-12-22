import { defineConfig } from 'vite';
import { viteSingleFile } from 'vite-plugin-singlefile';
// npm run build: one file that also opens from disk. npm run build:pages: the website, where the fighters (.bin) are fetched when they are needed.
export default defineConfig(({ mode }) => ({
  base: './', plugins: [viteSingleFile({ useRecommendedBuildConfig: false })], worker: { format: 'iife' }, server: { port: 5188, strictPort: true },
  build: { target: 'es2022', assetsDir: '', cssCodeSplit: false, chunkSizeWarningLimit: 1e6, assetsInlineLimit: (file) => !(mode === 'pages' && file.endsWith('.bin')), rolldownOptions: { output: { codeSplitting: false } } },
}));
