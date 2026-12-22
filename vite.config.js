import { defineConfig } from 'vite';
import { viteSingleFile } from 'vite-plugin-singlefile';
export default defineConfig({ base: './', plugins: [viteSingleFile()], worker: { format: 'iife' }, build: { target: 'es2022', assetsInlineLimit: 1e9, chunkSizeWarningLimit: 1e6 }, server: { port: 5188, strictPort: true } });
