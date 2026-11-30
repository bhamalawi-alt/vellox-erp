<template>
	<div class="card" :draggable="draggable" @click="openTask(task.name)" @dragstart="onDrag" @dragend="dragging = false" :class="{ dragging }">
		<div class="ttl">{{ task.subject }}</div>
		<div class="tags" v-if="showProject || task.stage || task.late || task.milestone || task.column === 'In review'">
			<span v-if="showProject && task.project_title" class="chip">{{ task.project_title }}</span>
			<span v-if="task.stage && !showProject" class="chip">{{ task.stage }}</span>
			<span v-if="task.milestone" class="chip acc">Milestone</span>
			<span v-if="task.late" class="chip bad">Late</span>
		</div>
		<div class="meta">
			<span class="tiny muted row-flex" style="gap: 10px">
				<span v-if="task.due" :style="task.late ? 'color: var(--bad)' : ''">Due {{ formatDate(task.due) }}</span>
				<span v-if="task.steps_total">☑ {{ task.steps_done }}/{{ task.steps_total }}</span>
				<span v-if="task.comments">💬 {{ task.comments }}</span>
			</span>
			<span class="avs">
				<Avatar v-for="p in task.assignees.slice(0, 3)" :key="p.user" :person="p" />
			</span>
		</div>
	</div>
</template>

<script setup>
import { ref } from "vue";
import Avatar from "./Avatar.vue";
import { formatDate, openTask } from "../store.js";

const props = defineProps({ task: Object, draggable: Boolean, showProject: Boolean });
const dragging = ref(false);
function onDrag(event) {
	dragging.value = true;
	event.dataTransfer.effectAllowed = "move";
	event.dataTransfer.setData("text/plain", props.task.name);
}
</script>
