<template>
	<div class="top">
		<div>
			<h1>Projects</h1>
			<p class="muted small">Each project follows its service's four stages from velloxstudio.com.</p>
		</div>
		<div class="row-flex">
			<select class="input" style="width: auto" v-model="status">
				<option value="Open">Open</option>
				<option value="Completed">Finished</option>
				<option value="">All</option>
			</select>
			<button v-if="store.me.can_create_projects" class="btn pri" @click="openNew">+ New project</button>
		</div>
	</div>
	<div v-if="!list" class="spinner">Loading…</div>
	<div v-else-if="!list.length" class="empty">
		{{ store.me.mode === "member" ? "You are not on any project yet." : "No projects here yet." }}
	</div>
	<div v-else class="rows">
		<div class="prow head"><span>Project</span><span class="hide-sm">Client</span><span class="hide-sm">Stages</span><span class="hide-sm">Due</span><span>Status</span></div>
		<RouterLink v-for="p in list" :key="p.name" :to="`/projects/${p.name}`" class="prow">
			<span>
				<span class="t">{{ p.title }}</span><br />
				<span class="tiny muted">{{ p.current_stage || (p.tasks_total ? "All stages done" : "No tasks yet") }} · {{ p.tasks_done }}/{{ p.tasks_total }} tasks</span>
			</span>
			<span class="hide-sm muted">{{ p.customer || "No client" }}</span>
			<span class="hide-sm"><StageBars :stages="p.stages" /></span>
			<span class="hide-sm" :style="isPast(p.due) ? 'color: var(--bad)' : ''">{{ formatDate(p.due) || "—" }}</span>
			<span class="row-flex" style="gap: 4px">
				<span v-if="p.late" class="chip bad">{{ p.late }} late</span>
				<span v-if="p.in_review" class="chip warn">{{ p.in_review }} to review</span>
				<span v-if="!p.late && !p.in_review" class="chip" :class="p.status === 'Open' ? 'ok' : ''">{{ p.status === "Open" ? "On track" : p.status }}</span>
			</span>
		</RouterLink>
	</div>

	<Modal v-if="creating" title="New project" @close="creating = false">
		<form class="stack" @submit.prevent="create">
			<div class="field">
				<label>Service</label>
				<select class="input" v-model="form.service" required>
					<option disabled value="">Pick a service</option>
					<option v-for="s in services" :key="s.template" :value="s.template">{{ s.label }}</option>
				</select>
				<span v-if="chosen" class="tiny muted">Stages: {{ chosen.stages.join(" → ") }}. Starter tasks are added for each.</span>
			</div>
			<div class="field">
				<label>Project name</label>
				<input class="input" v-model="form.title" placeholder="For example: Nile Bakery website" required />
			</div>
			<div class="field">
				<label>Due date</label>
				<input class="input" type="date" v-model="form.due" />
			</div>
			<div class="row-flex" style="justify-content: flex-end">
				<button type="button" class="btn" @click="creating = false">Cancel</button>
				<button class="btn pri" :disabled="saving || !form.service || !form.title.trim()">{{ saving ? "Creating…" : "Create project" }}</button>
			</div>
		</form>
	</Modal>
</template>

<script setup>
import { computed, onMounted, reactive, ref, watch } from "vue";
import { useRoute, useRouter } from "vue-router";
import Modal from "../components/Modal.vue";
import StageBars from "../components/StageBars.vue";
import { get, post } from "../api.js";
import { formatDate, store, toast } from "../store.js";

const route = useRoute();
const router = useRouter();
const list = ref(null);
const status = ref("Open");
const creating = ref(false);
const saving = ref(false);
const services = ref([]);
const form = reactive({ service: "", title: "", due: "" });
const chosen = computed(() => services.value.find((s) => s.template === form.service));
const isPast = (d) => d && new Date(d + "T23:59:59") < new Date();

async function load() {
	try {
		list.value = await get("projects", { status: status.value });
	} catch (e) {
		toast(e.message, "error");
	}
}
async function openNew() {
	creating.value = true;
	if (!services.value.length) services.value = await get("services");
}
async function create() {
	saving.value = true;
	try {
		const { project } = await post("new_project", { ...form });
		toast("Project created");
		router.push(`/projects/${project}`);
	} catch (e) {
		toast(e.message, "error");
	} finally {
		saving.value = false;
	}
}
onMounted(() => {
	load();
	if (route.query.new && store.me.can_create_projects) openNew();
});
watch(status, load);
</script>
