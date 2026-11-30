import { defineConfig } from "vite";
import vue from "@vitejs/plugin-vue";
import path from "node:path";

// Built into the app's public folder, served by Frappe at /assets/vellox_agency/vellox/.
export default defineConfig({
	plugins: [vue()],
	base: "/assets/vellox_agency/vellox/",
	build: {
		outDir: path.resolve(__dirname, "../vellox_agency/public/vellox"),
		emptyOutDir: true,
		target: "es2020",
	},
	server: {
		port: 8080,
		proxy: { "^/(api|assets|login|files)": "http://127.0.0.1:8000" },
	},
});
