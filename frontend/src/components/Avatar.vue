<template>
	<img v-if="person.image" :src="person.image" :alt="person.name" :title="person.name" class="av" :class="{ lg: large }" />
	<span v-else class="av" :class="[avatarClass(person.user), { lg: large }]" :title="person.name">{{ initials(person.name) }}</span>
</template>

<script setup>
import { avatarClass, initials } from "../store.js";
defineProps({ person: { type: Object, required: true }, large: Boolean });
</script>
