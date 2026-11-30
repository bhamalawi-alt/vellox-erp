<template>
	<div class="top">
		<div>
			<h1>{{ greeting }}, {{ firstName }}</h1>
			<p class="muted small">Everything running in the studio today.</p>
		</div>
		<RouterLink v-if="store.me.can_create_projects" class="btn pri" to="/projects?new=1">+ New project</RouterLink>
	</div>
	<div v-if="!data" class="spinner">Loading…</div>
	<template v-else>
		<div class="tiles">
			<div class="tile"><span class="small muted">Active projects</span><b>{{ data.totals.projects }}</b></div>
			<div class="tile" :class="{ bad: data.totals.late }"><span class="small muted">Late tasks</span><b>{{ data.totals.late }}</b></div>
			<div class="tile" :class="{ warn: data.totals.in_review }"><span class="small muted">Waiting for review</span><b>{{ data.totals.in_review }}</b></div>
			<div class="tile" :class="{ bad: data.totals.at_risk }"><span class="small muted">Projects at risk</span><b>{{ data.totals.at_risk }}</b></div>
		</div>

		<div class="home">
			<div class="box">
				<div class="top"><h2>Projects</h2><RouterLink class="small" to="/projects">All projects</RouterLink></div>
				<div v-if="!data.projects.length" class="empty">No open projects yet.</div>
				<RouterLink v-for="p in data.projects" :key="p.name" :to="`/projects/${p.name}`" class="li click" style="color: inherit">
					<div class="grow">
						<div class="t">{{ p.title }}</div>
						<div class="tiny muted">{{ p.customer || "No client" }} · {{ p.current_stage || "Not started" }}</div>
					</div>
					<StageBars :stages="p.stages" style="width: 90px" />
					<span class="row-flex" style="gap: 4px; justify-content: flex-end; min-width: 120px">
						<span v-if="p.late" class="chip bad">{{ p.late }} late</span>
						<span v-if="p.profit && p.profit.signal" class="chip" :class="signalClass(p.profit.signal)" :title="profitTitle(p.profit)">Profit {{ p.profit.signal.toLowerCase() }}</span>
						<span v-else-if="p.health && p.health !== 'On Track'" class="chip warn">{{ p.health }}</span>
						<span v-else-if="!p.late" class="chip ok">On track</span>
					</span>
				</RouterLink>
			</div>

			<div class="stack" style="gap: 16px">
				<div class="box">
					<h2>Waiting for you</h2>
					<div v-if="!data.waiting.reviews.length && !data.waiting.quotes && !data.waiting.changes" class="small muted">Nothing is waiting. 🎉</div>
					<div v-for="t in data.waiting.reviews" :key="t.name" class="li click" @click="openTask(t.name)">
						<div class="grow">
							<div class="t">{{ t.subject }}</div>
							<div class="tiny muted">{{ t.project_title }} · ready for review</div>
						</div>
						<span class="avs"><Avatar v-for="a in t.assignees" :key="a.user" :person="a" /></span>
					</div>
					<a v-if="data.waiting.quotes" class="li click" href="/desk/quotation?custom_vellox_approval_status=Pending" style="color: inherit">
						<span class="t">Quotes to approve</span><span class="chip warn">{{ data.waiting.quotes }}</span>
					</a>
					<a v-if="data.waiting.changes" class="li click" href="/desk/vellox-change-request?status=Under%20Review" style="color: inherit">
						<span class="t">Change requests to decide</span><span class="chip warn">{{ data.waiting.changes }}</span>
					</a>
				</div>

				<div class="box">
					<h2>Team this week</h2>
					<div v-if="!data.team.length" class="small muted">
						Nobody on the team yet.
						<RouterLink v-if="store.me.can_manage_people" to="/people">Add people</RouterLink>
					</div>
					<div v-for="m in data.team" :key="m.user" class="li">
						<Avatar :person="{ user: m.user, name: m.name, image: m.image }" />
						<div class="grow">
							<div class="t">{{ m.name }}</div>
							<div class="tiny muted">{{ m.role || "No role set" }} · {{ m.open }} open<span v-if="m.late" style="color: var(--bad)"> · {{ m.late }} late</span></div>
						</div>
						<div v-if="m.available_hours" class="tiny muted" style="text-align: right">
							<div class="load"><i :class="{ over: m.booked_hours > m.available_hours }" :style="{ width: Math.min(100, (m.booked_hours / m.available_hours) * 100) + '%' }"></i></div>
							{{ m.booked_hours }} of {{ m.available_hours }} h booked
						</div>
					</div>
				</div>
			</div>
		</div>
	</template>
</template>

<script setup>
import { computed, onMounted, ref, watch } from "vue";
import Avatar from "../components/Avatar.vue";
import StageBars from "../components/StageBars.vue";
import { get } from "../api.js";
import { openTask, store, toast } from "../store.js";

const data = ref(null);
const firstName = computed(() => (store.me.name || "").split(" ")[0]);
const greeting = computed(() => {
	const h = new Date().getHours();
	return h < 12 ? "Good morning" : h < 18 ? "Good afternoon" : "Good evening";
});
const signalClass = (s) => ({ Green: "ok", Amber: "warn", Red: "bad" })[s];
const profitTitle = (p) => [p.budget_used != null ? `Budget used ${p.budget_used}%` : "", p.margin_drift != null ? `Margin ${p.margin_drift > 0 ? "+" : ""}${p.margin_drift} pts vs quote` : ""].filter(Boolean).join(" · ");

async function load() {
	try {
		data.value = await get("overview");
	} catch (e) {
		toast(e.message, "error");
	}
}
onMounted(load);
watch(() => store.refreshKey, load);
</script>
