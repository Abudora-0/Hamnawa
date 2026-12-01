import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

export default defineConfig({
  plugins: [react()],
  test: {
    coverage: {
      provider: "v8",
      include: ["src/utils/**/*.js", "src/services/**/*.js"],
      exclude: ["**/*.test.js", "src/services/mockData.js"],
      thresholds: {
        statements: 70,
      },
    },
  },
});
