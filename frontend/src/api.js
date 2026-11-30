// Calls to vellox_agency.api.studio. Errors come back as plain sentences.
const BASE = "/api/method/vellox_agency.api.studio.";

function serverMessage(data) {
	try {
		if (data._server_messages) {
			const list = JSON.parse(data._server_messages).map((m) => JSON.parse(m).message);
			if (list.length) return list.join(" ");
		}
	} catch (e) {
		/* fall through */
	}
	if (data.exception) return data.exception.replace(/^[\w.]+(Error|Exception):\s*/, "");
	return null;
}

function plain(text) {
	const div = document.createElement("div");
	div.innerHTML = text;
	return div.textContent || div.innerText || text;
}

export async function call(method, args = {}, { post = false } = {}) {
	let url = BASE + method;
	const options = { headers: { Accept: "application/json" }, credentials: "same-origin" };
	if (post) {
		options.method = "POST";
		options.headers["Content-Type"] = "application/json";
		options.headers["X-Frappe-CSRF-Token"] = window.csrf_token || "";
		options.body = JSON.stringify(args);
	} else {
		const query = new URLSearchParams();
		for (const [key, value] of Object.entries(args)) {
			if (value !== undefined && value !== null) query.set(key, typeof value === "object" ? JSON.stringify(value) : value);
		}
		if ([...query].length) url += "?" + query;
	}
	const response = await fetch(url, options);
	let data = {};
	try {
		data = await response.json();
	} catch (e) {
		/* not JSON */
	}
	if (response.status === 401 || response.status === 403) {
		if (!serverMessage(data)) {
			window.location.href = "/login?redirect-to=" + encodeURIComponent(window.location.pathname);
		}
	}
	if (!response.ok) {
		throw new Error(plain(serverMessage(data) || "Something went wrong. Please try again."));
	}
	return data.message;
}

export const get = (method, args) => call(method, args);
export const post = (method, args) => call(method, args, { post: true });
