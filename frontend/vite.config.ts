/** WARNING: DON'T EDIT THIS FILE */
/** WARNING: DON'T EDIT THIS FILE */
/** WARNING: DON'T EDIT THIS FILE */

import { defineConfig, loadEnv } from "vite";
import react from "@vitejs/plugin-react";
import tsconfigPaths from "vite-tsconfig-paths";

function getPlugins() {
  const plugins = [react(), tsconfigPaths()];
  return plugins;
}

export default defineConfig(({ mode }) => {
  // 💡 直接使用参数里的 config.envDir（Vite 会自动处理路径），完美避开 'process' 报错
  const env = loadEnv(mode, './', '');

  return {
    plugins: getPlugins(),
    server: {
      port: 3000,
      proxy: {
        '/api': {
          // 优先读取环境变量，找不到则默认连本地 localhost
          target: env.VITE_PROXY_TARGET || 'http://localhost:8080',
          changeOrigin: true,
        }
      }
    }
  };
});