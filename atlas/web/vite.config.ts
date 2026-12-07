import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
// yazı tipleri hiçbir zaman data: URI olarak gömülmez (sunucu CSP: font-src 'self')
export default defineConfig({ plugins: [react()], base: "./", build: { outDir: "dist", sourcemap: false, chunkSizeWarningLimit: 1500,
  assetsInlineLimit: (dosya: string) => (/\.(woff2?|ttf)$/.test(dosya) ? false : undefined) }, server: { host: true } });
