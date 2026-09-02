import { defineConfig } from 'vite';
import { resolve, dirname } from 'path';
import { fileURLToPath } from 'url';

const __filename = fileURLToPath(import.meta.url);
const __dirname = dirname(__filename);

export default defineConfig({
  root: resolve(__dirname, './'),
  build: {
    outDir: 'dist',
    rollupOptions: {
      input: {
        main: resolve(__dirname, 'index.html'),
        auth: resolve(__dirname, 'auth.html'),
        dashboard: resolve(__dirname, 'dashboard.html'),
        gameReview: resolve(__dirname, 'game-review.html'),
        analysisBoard: resolve(__dirname, 'analysis-board.html'),
        liveGame: resolve(__dirname, 'live-game.html'),
        sparring: resolve(__dirname, 'sparring.html'),
        room: resolve(__dirname, 'room.html'),
        profile: resolve(__dirname, 'profile.html'),
        blindfold: resolve(__dirname, 'blindfold.html'),
      },
    },
  },
  server: {
    port: 3000,
  },
});
