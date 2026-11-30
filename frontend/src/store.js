import { reactive } from "vue";

// What the whole app shares: who is signed in, and short messages at the bottom.
export const store = reactive({
	me: null,
	toasts: [],
	panelTask: null, // the task open in the side panel
	refreshKey: 0, // bumped when a task changes, so open screens reload
});

let toastId = 0;
export function toast(text, kind = "info") {
	const id = ++toastId;
	store.toasts.push({ id, text, kind });
	setTimeout(() => {
		store.toasts = store.toasts.filter((t) => t.id !== id);
	}, kind === "error" ? 6000 : 3000);
}

export function openTask(name) {
	store.panelTask = name;
}

export function changed() {
	store.refreshKey++;
}

export function initials(name) {
	return (name || "?")
		.split(/[\s@.]+/)
		.filter(Boolean)
		.slice(0, 2)
		.map((p) => p[0].toUpperCase())
		.join("");
}

export function avatarClass(user) {
	let sum = 0;
	for (const ch of user || "") sum += ch.charCodeAt(0);
	return "a" + ((sum % 5) + 1);
}

export function formatDate(value) {
	if (!value) return "";
	const d = new Date(value + (String(value).length === 10 ? "T00:00:00" : ""));
	return d.toLocaleDateString(undefined, { day: "numeric", month: "short" });
}
