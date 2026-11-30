// The page Frappe serves at /vellox: the built index.html with the session's CSRF token.
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const here = path.dirname(fileURLToPath(import.meta.url));
const built = path.resolve(here, "../../vellox_agency/public/vellox/index.html");
const target = path.resolve(here, "../../vellox_agency/www/vellox.html");
let html = fs.readFileSync(built, "utf8");
html = html.replace(
	"<!-- boot -->",
	'<script>window.csrf_token = "{{ csrf_token }}"; window.site_name = "{{ site_name }}";</script>'
);
fs.mkdirSync(path.dirname(target), { recursive: true });
fs.writeFileSync(target, html);
fs.unlinkSync(built);
console.log("wrote", target);
