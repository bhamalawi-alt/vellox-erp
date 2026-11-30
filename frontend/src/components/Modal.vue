<template>
	<div class="scrim modal-scrim" @click="$emit('close')"></div>
	<div class="modal" role="dialog" aria-modal="true">
		<div class="top">
			<h2>{{ title }}</h2>
			<button class="btn ghost" @click="$emit('close')" aria-label="Close">✕</button>
		</div>
		<slot />
	</div>
</template>

<script setup>
defineProps({ title: String });
defineEmits(["close"]);
</script>
