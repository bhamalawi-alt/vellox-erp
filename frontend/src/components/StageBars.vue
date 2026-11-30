<template>
	<div class="mini" :style="{ '--n': stages.length || 4 }" :title="label">
		<i v-for="s in stages" :key="s.name" :class="{ d: s.state === 'done', n: s.state === 'current' }"></i>
		<template v-if="!stages.length"><i></i><i></i><i></i><i></i></template>
	</div>
</template>

<script setup>
import { computed } from "vue";
const props = defineProps({ stages: { type: Array, default: () => [] } });
const label = computed(() => props.stages.map((s) => `${s.name}: ${s.done} of ${s.total}`).join(" · "));
</script>
