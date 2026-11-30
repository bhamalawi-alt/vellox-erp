<template>
	<div class="top">
		<div>
			<h1>People & access</h1>
			<p class="muted small">Add your team here. Their job decides what they can see; team members see only the projects you give them.</p>
		</div>
		<button class="btn pri" @click="openAdd">+ Add person</button>
	</div>
	<div v-if="!data" class="spinner">Loading…</div>
	<div v-else-if="!data.people.length" class="empty">Nobody here yet. Add your first team member.</div>
	<div v-else class="table-wrap">
		<table class="table">
			<thead>
				<tr><th>Person</th><th>Job</th><th>Work role</th><th>Projects</th><th>Login</th><th></th></tr>
			</thead>
			<tbody>
				<tr v-for="person in data.people" :key="person.user">
					<td>
						<div class="row-flex" style="flex-wrap: nowrap">
							<Avatar :person="person" />
							<div><div class="t">{{ person.name }}</div><div class="tiny muted">{{ person.user }}</div></div>
						</div>
					</td>
					<td>{{ jobLabel(person.job) }}</td>
					<td class="muted">{{ person.role || "—" }}</td>
					<td class="small">
						<span v-if="!person.projects.length" class="muted">{{ seesAll(person.job) ? "All projects" : "None" }}</span>
						<span v-else>{{ person.projects.map(projectTitle).join(", ") }}</span>
					</td>
					<td>
						<span v-if="!person.enabled" class="chip bad">Off</span>
						<span v-else-if="person.invited_only" class="chip warn">Invited</span>
						<span v-else class="chip ok">Active</span>
					</td>
					<td style="text-align: right">
						<button v-if="person.job !== 'Owner' && person.user !== store.me.user" class="btn" @click="openEdit(person)">Change</button>
					</td>
				</tr>
			</tbody>
		</table>
	</div>

	<Modal v-if="adding" title="Add a person" @close="adding = false">
		<form class="stack" @submit.prevent="add">
			<div class="fields2">
				<div class="field"><label>Full name</label><input class="input" v-model="form.full_name" required /></div>
				<div class="field"><label>Email</label><input class="input" type="email" v-model="form.email" required /></div>
				<div class="field">
					<label>Job</label>
					<select class="input" v-model="form.job">
						<option v-for="j in data.jobs" :key="j" :value="j">{{ jobLabel(j) }}</option>
					</select>
				</div>
				<div class="field">
					<label>Work role</label>
					<select class="input" v-model="form.role">
						<option value="">None</option>
						<option v-for="r in data.roles" :key="r">{{ r }}</option>
					</select>
				</div>
			</div>
			<p class="tiny muted">{{ jobHelp[form.job] }}</p>
			<div class="field" v-if="!seesAll(form.job)">
				<label>Projects they work on</label>
				<div class="checks">
					<span v-if="!data.projects.length" class="small muted">No open projects yet.</span>
					<label v-for="pr in data.projects" :key="pr.name"><input type="checkbox" :value="pr.name" v-model="form.projects" /> {{ pr.title }}</label>
				</div>
			</div>
			<details>
				<summary class="small" style="cursor: pointer">Staff record (for holidays and capacity)</summary>
				<div class="fields2" style="margin-top: 10px">
					<div class="field">
						<label>Gender</label>
						<select class="input" v-model="form.gender"><option value="">Skip</option><option v-for="g in data.genders" :key="g">{{ g }}</option></select>
					</div>
					<div class="field"><label>Date of birth</label><input class="input" type="date" v-model="form.date_of_birth" /></div>
					<div class="field"><label>Start date</label><input class="input" type="date" v-model="form.start_date" /></div>
				</div>
				<p class="tiny muted" style="margin-top: 6px">Fill these to add them to team planning. Without them they get a login only.</p>
			</details>
			<label class="small row-flex" style="gap: 6px"><input type="checkbox" v-model="form.send_invite" /> Email them an invitation to sign in</label>
			<div class="row-flex" style="justify-content: flex-end">
				<button type="button" class="btn" @click="adding = false">Cancel</button>
				<button class="btn pri" :disabled="saving">{{ saving ? "Adding…" : "Add person" }}</button>
			</div>
		</form>
	</Modal>

	<Modal v-if="editing" :title="`Access for ${editing.name}`" @close="editing = null">
		<form class="stack" @submit.prevent="saveAccess">
			<div class="fields2">
				<div class="field">
					<label>Job</label>
					<select class="input" v-model="edit.job">
						<option v-for="j in data.jobs" :key="j" :value="j">{{ jobLabel(j) }}</option>
					</select>
				</div>
				<div class="field">
					<label>Work role</label>
					<select class="input" v-model="edit.role" :disabled="!editing.employee" :title="editing.employee ? '' : 'Needs a staff record'">
						<option value="">None</option>
						<option v-for="r in data.roles" :key="r">{{ r }}</option>
					</select>
				</div>
			</div>
			<p class="tiny muted">{{ jobHelp[edit.job] }}</p>
			<div class="field">
				<label>Projects</label>
				<div class="checks">
					<label v-for="pr in data.projects" :key="pr.name"><input type="checkbox" :value="pr.name" v-model="edit.projects" /> {{ pr.title }}</label>
				</div>
			</div>
			<label class="small row-flex" style="gap: 6px"><input type="checkbox" v-model="edit.enabled" /> Can sign in</label>
			<div class="row-flex" style="justify-content: flex-end">
				<button type="button" class="btn" @click="editing = null">Cancel</button>
				<button class="btn pri" :disabled="saving">{{ saving ? "Saving…" : "Save" }}</button>
			</div>
		</form>
	</Modal>
</template>

<script setup>
import { onMounted, reactive, ref } from "vue";
import Avatar from "../components/Avatar.vue";
import Modal from "../components/Modal.vue";
import { get, post } from "../api.js";
import { store, toast } from "../store.js";

const data = ref(null);
const adding = ref(false);
const editing = ref(null);
const saving = ref(false);
const blank = () => ({ full_name: "", email: "", job: "Team Member", role: "", projects: [], gender: "", date_of_birth: "", start_date: "", send_invite: true });
const form = reactive(blank());
const edit = reactive({ job: "", role: "", projects: [], enabled: true });

const labels = { "Team Member": "Team member", "Project Manager": "Project manager", "Agency Manager": "Manager (sees everything)", Owner: "Owner" };
const jobLabel = (j) => labels[j] || j || "No job";
const seesAll = (j) => j && j !== "Team Member";
const jobHelp = {
	"Team Member": "Sees only the projects ticked below and the tasks on them.",
	"Project Manager": "Runs projects: boards, tasks, people on projects. No invoices or profit.",
	Sales: "Leads, deals and quotes. No invoices.",
	Finance: "Invoices, payments and profit.",
	Operations: "Projects, team load and profit across the studio.",
	"Agency Manager": "Everything, like you, except system settings.",
};
const projectTitle = (name) => (data.value.projects.find((p) => p.name === name) || {}).title || name;

async function load() {
	try {
		data.value = await get("people");
	} catch (e) {
		toast(e.message, "error");
	}
}
onMounted(load);

function openAdd() {
	Object.assign(form, blank());
	adding.value = true;
}
async function add() {
	saving.value = true;
	try {
		await post("add_person", { ...form, send_invite: form.send_invite ? 1 : 0 });
		toast(`${form.full_name} added`);
		adding.value = false;
		await load();
	} catch (e) {
		toast(e.message, "error");
	} finally {
		saving.value = false;
	}
}
function openEdit(person) {
	editing.value = person;
	Object.assign(edit, { job: person.job || "Team Member", role: person.role || "", projects: [...person.projects], enabled: !!person.enabled });
}
async function saveAccess() {
	saving.value = true;
	try {
		await post("set_access", {
			user: editing.value.user,
			job: edit.job,
			role: editing.value.employee ? edit.role : null,
			projects: edit.projects,
			enabled: edit.enabled ? 1 : 0,
		});
		toast("Access saved");
		editing.value = null;
		await load();
	} catch (e) {
		toast(e.message, "error");
	} finally {
		saving.value = false;
	}
}
</script>
