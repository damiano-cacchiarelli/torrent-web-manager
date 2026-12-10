<script setup>
defineProps({
  message: { type: String, default: "" },
  error: Boolean,
});
</script>

<template>
  <p class="view-message" role="status" :hidden="!message" :data-type="error ? 'error' : undefined">{{ message }}</p>
</template>
