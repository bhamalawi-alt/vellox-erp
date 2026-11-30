<template>
	<div class="scrim" @click="$emit('close')"></div>
	<aside class="panel" role="dialog" aria-label="Task">
		<div class="panel-head">
			<div class="grow">
				<div class="tiny muted" v-if="task">
					<RouterLink v-if="task.project" :to="`/projects/${task.project}`" @click="$emit('close')">{{ task.project_title }}</RouterLink>
					<span v-if="task.stage"> · {{ task.stage }}</span>
				</div>
				<textarea
					v-if="task"
					class="title-input"
					rows="1"
					v-model="draft.subject"
					:disabled="!task.can_edit"
					@blur="saveField('subject', draft.subject)"
					@keydown.enter.prevent="$event.target.blur()"
				></textarea>
			</div>
			<button class="btn ghost" @click="$emit('close')" aria-label="Close">✕</button>
		</div>

		<div v-if="!task" class="spinner">Loading…</div>
		<div v-else class="panel-body">
			<div class="row-flex">
				<span v-if="task.late" class="chip bad">Late</span>
				<span v-if="task.milestone" class="chip acc">Milestone</span>
				<span v-if="task.role" class="chip">{{ task.role }}</span>
			</div>

			<div class="fields2">
				<div class="field">
					<label>Column</label>
					<select class="input" :value="task.column" :disabled="!task.can_edit" @change="saveField('column', $event.target.value)">
						<option v-for="c in columns" :key="c">{{ c }}</option>
					</select>
				</div>
				<div class="field">
					<label>Stage</label>
					<select class="input" :value="task.stage || ''" :disabled="!task.can_edit" @change="saveField('stage', $event.target.value)">
						<option value="">No stage</option>
						<option v-for="s in task.stages" :key="s">{{ s }}</option>
					</select>
				</div>
				<div class="field">
					<label>Due</label>
					<input class="input" type="date" :value="task.due || ''" :disabled="!task.can_edit" @change="saveField('due', $event.target.value)" />
				</div>
				<div class="field" v-if="task.hours_left !== null">
					<label>Hours left</label>
					<input class="input" type="number" min="0" step="0.5" :value="task.hours_left" :disabled="!task.can_set_hours" @change="saveField('hours_left', Number($event.target.value))" />
				</div>
			</div>

			<div v-if="task.waiting_on.length" class="notice">
				Waiting for: <span v-for="(w, i) in task.waiting_on" :key="w.name">{{ i ? ", " : "" }}{{ w.subject }}</span>
			</div>

			<div class="field">
				<label>People</label>
				<div class="row-flex">
					<span v-for="p in task.assignees" :key="p.user" class="chip" style="padding: 2px 8px 2px 2px">
						<Avatar :person="p" /> {{ p.name }}
					</span>
					<span v-if="!task.assignees.length" class="small muted">Nobody yet</span>
					<button v-if="task.can_edit" class="btn ghost" @click="togglePicker">{{ picking ? "Done" : "+ Assign" }}</button>
				</div>
				<div v-if="picking" class="picker">
					<div v-if="!candidates.length" class="pick muted">Loading people…</div>
					<label v-for="p in candidates" :key="p.user" class="pick">
						<input type="checkbox" :checked="assigned.has(p.user)" @change="toggleAssignee(p.user)" />
						<Avatar :person="p" /> {{ p.name }}
					</label>
				</div>
			</div>

			<div class="field">
				<label>Steps {{ task.steps.length ? `(${task.steps.filter((s) => s.done).length} of ${task.steps.length})` : "" }}</label>
				<div>
					<div v-for="s in task.steps" :key="s.name" class="sub" :class="{ done: s.done }">
						<input type="checkbox" :checked="s.done" :disabled="!task.can_edit" @change="tickStep(s, $event.target.checked)" />
						<span class="grow">{{ s.subject }}</span>
						<button v-if="task.can_edit" class="btn ghost tiny" @click="removeStep(s)" aria-label="Remove step">✕</button>
					</div>
				</div>
				<form v-if="task.can_edit" class="row-flex" @submit.prevent="addStep">
					<input class="input grow" v-model="newStep" placeholder="Add a step" />
					<button class="btn" :disabled="!newStep.trim()">Add</button>
				</form>
			</div>

			<div class="field">
				<label>Notes</label>
				<textarea class="input" v-model="draft.description" :disabled="!task.can_edit" placeholder="What needs doing, links, files…" @blur="saveField('description', draft.description)"></textarea>
			</div>

			<div class="field">
				<label>Comments</label>
				<div class="stack" style="gap: 8px">
					<div v-for="c in task.comments" :key="c.name" class="row-flex" style="align-items: flex-start; flex-wrap: nowrap">
						<Avatar :person="c.by" />
						<div class="grow">
							<div class="tiny muted">{{ c.by.name }} · {{ when(c.when) }}</div>
							<div class="cmt">{{ c.text }}</div>
						</div>
					</div>
				</div>
				<form class="stack" style="gap: 6px" @submit.prevent="comment">
					<textarea class="input" v-model="newComment" rows="1" placeholder="Write a comment"></textarea>
					<div><button class="btn pri" :disabled="!newComment.trim()">Comment</button></div>
				</form>
			</div>

			<a class="tiny muted" v-if="store.me.full_erp" :href="`/desk/task/${task.name}`">Open in the full ERP ↗</a>
		</div>
	</aside>
</template>

<script setup>
import { computed, onMounted, reactive, ref, watch } from "vue";
import Avatar from "./Avatar.vue";
import { get, post } from "../api.js";
import { changed, store, toast } from "../store.js";

const props = defineProps({ name: String });
defineEmits(["close"]);

const task = ref(null);
const draft = reactive({ subject: "", description: "" });
const picking = ref(false);
const candidates = ref([]);
const newStep = ref("");
const newComment = ref("");
const columns = computed(() => store.me.columns);
const assigned = computed(() => new Set((task.value?.assignees || []).map((p) => p.user)));

function show(data) {
	task.value = data;
	draft.subject = data.subject;
	draft.description = data.description;
}

async function load() {
	try {
		show(await get("task", { name: props.name }));
	} catch (e) {
		toast(e.message, "error");
	}
}
onMounted(load);
watch(() => props.name, load);

async function run(method, args, message) {
	try {
		show(await post(method, args));
		changed();
		if (message) toast(message);
	} catch (e) {
		toast(e.message, "error");
		await load();
	}
}

function saveField(key, value) {
	if (!task.value) return;
	const current = { subject: task.value.subject, description: task.value.description, column: task.value.column, stage: task.value.stage || "", due: task.value.due || "", hours_left: task.value.hours_left }[key];
	if (value === current) return;
	run("update_task", { name: props.name, changes: { [key]: value } }, key === "column" ? `Moved to ${value}` : "Saved");
}

async function togglePicker() {
	picking.value = !picking.value;
	if (picking.value && !candidates.value.length && task.value.project) {
		try {
			candidates.value = await get("assignable_people", { project: task.value.project });
		} catch (e) {
			toast(e.message, "error");
		}
	}
}

function toggleAssignee(user) {
	const users = new Set(assigned.value);
	users.has(user) ? users.delete(user) : users.add(user);
	run("set_assignees", { name: props.name, users: [...users] });
}

function addStep() {
	const subject = newStep.value.trim();
	if (!subject) return;
	newStep.value = "";
	run("add_task", { parent: props.name, subject });
}
const tickStep = (s, done) => run("set_step_done", { name: s.name, done: done ? 1 : 0 });
const removeStep = (s) => run("delete_step", { name: s.name });

function comment() {
	const text = newComment.value.trim();
	if (!text) return;
	newComment.value = "";
	run("add_comment", { name: props.name, text });
}

function when(value) {
	return new Date(String(value).replace(" ", "T")).toLocaleString(undefined, { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" });
}
</script>
