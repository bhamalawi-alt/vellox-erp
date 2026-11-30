<template>
	<div v-if="!data" class="spinner">Loading…</div>
	<template v-else>
		<div class="top">
			<div>
				<div class="tiny muted"><RouterLink to="/projects">Projects</RouterLink> / {{ p.customer || "No client" }}</div>
				<h1>{{ p.title }}</h1>
				<p class="small muted">
					{{ p.tasks_done }} of {{ p.tasks_total }} tasks done<span v-if="p.due"> · due {{ formatDate(p.due) }}</span><span v-if="p.late" style="color: var(--bad)"> · {{ p.late }} late</span>
				</p>
			</div>
			<div class="avs" v-if="data.members.length" title="People on this project">
				<Avatar v-for="m in data.members.slice(0, 6)" :key="m.user" :person="m" large />
			</div>
		</div>

		<div class="track box" :style="{ '--n': p.stages.length || 1 }" v-if="p.stages.length">
			<div v-for="s in p.stages" :key="s.name" class="stage">
				<div class="bar" :class="{ done: s.state === 'done' }"><i :style="{ width: (s.total ? (s.done / s.total) * 100 : 0) + '%' }"></i></div>
				<b :style="s.state === 'current' ? 'color: var(--accent)' : ''">{{ s.name }}</b>
				<span>{{ s.state === "done" ? "Done" : `${s.done} of ${s.total} done` }}{{ s.state === "current" ? " · now" : "" }}</span>
			</div>
		</div>

		<div class="filters">
			<select class="input" v-model="filter.person">
				<option value="">Everyone</option>
				<option value="me">Only mine</option>
				<option v-for="m in data.members" :key="m.user" :value="m.user">{{ m.name }}</option>
			</select>
			<select class="input" v-model="filter.stage" v-if="p.stages.length">
				<option value="">All stages</option>
				<option v-for="s in p.stages" :key="s.name">{{ s.name }}</option>
			</select>
			<label class="small row-flex" style="gap: 6px"><input type="checkbox" v-model="filter.late" /> Only late</label>
			<a v-if="store.me.full_erp" class="small" :href="`/desk/project/${p.name}`" style="margin-left: auto">Open in full ERP ↗</a>
		</div>

		<div class="board-scroll">
			<div class="board">
				<div
					v-for="col in data.columns"
					:key="col"
					class="col"
					:class="{ over: over === col }"
					@dragover.prevent="over = col"
					@dragleave="over === col && (over = null)"
					@drop.prevent="drop($event, col)"
				>
					<div class="colh"><span>{{ col }}</span><span class="muted">{{ byColumn[col].length }}</span></div>
					<TaskCard v-for="t in byColumn[col]" :key="t.name" :task="t" draggable />
					<template v-if="data.can_add_tasks && col !== 'Done'">
						<form v-if="adding === col" class="quick" @submit.prevent="addTask(col)">
							<input class="input" v-model="newTitle" placeholder="Task title" autofocus @keydown.esc="adding = null" />
							<div class="row-flex">
								<button class="btn pri" :disabled="!newTitle.trim()">Add</button>
								<button type="button" class="btn ghost" @click="adding = null">Cancel</button>
							</div>
						</form>
						<button v-else class="add" @click="startAdd(col)">+ Add task</button>
					</template>
				</div>
			</div>
		</div>
	</template>
</template>

<script setup>
import { computed, onMounted, reactive, ref, watch } from "vue";
import Avatar from "../components/Avatar.vue";
import TaskCard from "../components/TaskCard.vue";
import { get, post } from "../api.js";
import { changed, formatDate, store, toast } from "../store.js";

const props = defineProps({ name: String });
const data = ref(null);
const over = ref(null);
const adding = ref(null);
const newTitle = ref("");
const filter = reactive({ person: "", stage: "", late: false });
const p = computed(() => data.value.project);

const byColumn = computed(() => {
	const out = Object.fromEntries(data.value.columns.map((c) => [c, []]));
	for (const t of data.value.tasks) {
		const who = filter.person === "me" ? store.me.user : filter.person;
		if (who && !t.assignees.some((a) => a.user === who)) continue;
		if (filter.stage && t.stage !== filter.stage) continue;
		if (filter.late && !t.late) continue;
		(out[t.column] || out["To do"]).push(t);
	}
	return out;
});

async function load() {
	try {
		data.value = await get("board", { project: props.name });
	} catch (e) {
		toast(e.message, "error");
	}
}
onMounted(load);
watch(() => store.refreshKey, load);

async function drop(event, column) {
	over.value = null;
	const name = event.dataTransfer.getData("text/plain");
	const task = data.value.tasks.find((t) => t.name === name);
	if (!task || task.column === column) return;
	const before = task.column;
	task.column = column; // move at once, undo if refused
	try {
		await post("update_task", { name, changes: { column } });
		changed();
	} catch (e) {
		task.column = before;
		toast(e.message, "error");
	}
}

function startAdd(col) {
	adding.value = col;
	newTitle.value = "";
}
async function addTask(column) {
	const subject = newTitle.value.trim();
	if (!subject) return;
	try {
		const stage = filter.stage || p.value.current_stage || null;
		await post("add_task", { project: props.name, subject, column, stage });
		newTitle.value = "";
		adding.value = null;
		changed();
	} catch (e) {
		toast(e.message, "error");
	}
}
</script>
