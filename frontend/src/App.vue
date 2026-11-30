<template>
	<div v-if="!store.me" class="spinner">{{ error || "Loading Vellox Studio…" }}</div>
	<div v-else class="shell">
		<aside class="side" :class="{ open: menuOpen }" @click="menuOpen = false">
			<div class="logo">Vellox <span>Studio</span></div>
			<RouterLink v-for="item in menu" :key="item.to" :to="item.to" class="nav">
				{{ item.label }}
			</RouterLink>
			<div class="side-foot">
				<div class="me">
					<Avatar :person="{ user: store.me.user, name: store.me.name, image: store.me.image }" />
					<span class="grow">{{ store.me.name }}<br /><span class="tiny muted">{{ modeLabel }}</span></span>
				</div>
				<a v-if="store.me.full_erp" class="nav" href="/desk" title="Accounts, taxes, bank and settings">Full ERP <small>↗</small></a>
				<a class="nav" href="#" @click.prevent="signOut">Sign out</a>
			</div>
		</aside>
		<div class="scrim" v-if="menuOpen" @click="menuOpen = false" style="z-index: 35"></div>
		<div style="min-width: 0">
			<div class="topbar">
				<button class="btn ghost" @click="menuOpen = true" aria-label="Menu">☰</button>
				<div class="logo" style="padding: 0">Vellox <span>Studio</span></div>
			</div>
			<main class="main">
				<RouterView :key="$route.fullPath" />
			</main>
		</div>
		<TaskPanel v-if="store.panelTask" :name="store.panelTask" @close="store.panelTask = null" />
	</div>
	<div class="toasts">
		<div v-for="t in store.toasts" :key="t.id" class="toast" :class="t.kind">{{ t.text }}</div>
	</div>
</template>

<script setup>
import { computed, onMounted, ref, watch } from "vue";
import { useRoute, useRouter } from "vue-router";
import Avatar from "./components/Avatar.vue";
import TaskPanel from "./components/TaskPanel.vue";
import { get } from "./api.js";
import { store } from "./store.js";

const router = useRouter();
const route = useRoute();
const menuOpen = ref(false);
const error = ref("");

const menu = computed(() => {
	const me = store.me;
	const items = [];
	if (me.mode !== "member") items.push({ to: "/overview", label: "Overview" });
	items.push({ to: "/my-work", label: "My work" });
	items.push({ to: "/projects", label: "Projects" });
	if (me.can_manage_people) items.push({ to: "/people", label: "People & access" });
	return items;
});
const modeLabel = computed(() => ({ owner: "Owner", manager: "Manager", member: "Team member" })[store.me.mode]);

function goHome() {
	if (route.name === "home") router.replace(store.me.mode === "member" ? "/my-work" : "/overview");
}

onMounted(async () => {
	try {
		store.me = await get("boot");
		goHome();
	} catch (e) {
		error.value = e.message;
	}
});
watch(() => route.name, () => store.me && goHome());

async function signOut() {
	await fetch("/api/method/logout", { credentials: "same-origin" });
	window.location.href = "/login";
}
</script>
