<template>
	<div class="top">
		<div>
			<h1>My work</h1>
			<p class="muted small">Tasks assigned to you, soonest first. Click one to update it.</p>
		</div>
	</div>
	<div v-if="!data" class="spinner">Loading…</div>
	<template v-else>
		<div v-if="!total" class="empty">Nothing assigned to you right now.</div>
		<section v-for="g in groups" :key="g.key" v-show="data[g.key].length" class="stack">
			<h2>{{ g.label }} <span class="muted small">{{ data[g.key].length }}</span></h2>
			<div class="board" style="grid-template-columns: repeat(auto-fill, minmax(240px, 1fr)); min-width: 0">
				<TaskCard v-for="t in data[g.key]" :key="t.name" :task="t" show-project />
			</div>
		</section>
	</template>
</template>

<script setup>
import { computed, onMounted, ref, watch } from "vue";
import TaskCard from "../components/TaskCard.vue";
import { get } from "../api.js";
import { store, toast } from "../store.js";

const data = ref(null);
const groups = [
	{ key: "late", label: "Late" },
	{ key: "this_week", label: "Due this week" },
	{ key: "later", label: "Later" },
	{ key: "in_review", label: "Waiting for review" },
	{ key: "done", label: "Done this week" },
];
const total = computed(() => groups.reduce((n, g) => n + data.value[g.key].length, 0));

async function load() {
	try {
		data.value = await get("my_work");
	} catch (e) {
		toast(e.message, "error");
	}
}
onMounted(load);
watch(() => store.refreshKey, load);
</script>
