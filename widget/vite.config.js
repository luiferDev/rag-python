import { defineConfig } from 'vite';
import { resolve } from 'path';

export default defineConfig({
  build: {
    lib: {
      entry: resolve(__dirname, 'src/main.js'),
      name: 'RagChatWidget',
      fileName: 'rag-chat-widget',
      formats: ['umd', 'es']
    },
    rollupOptions: {
      output: {
        globals: {
          // No external dependencies - all bundled
        }
      }
    },
    cssCodeSplit: false,
    minify: 'esbuild',
    sourcemap: false,
    assetsInclude: ['**/*.js']
  },
  resolve: {
    alias: {
      '@': resolve(__dirname, 'src')
    }
  }
});
