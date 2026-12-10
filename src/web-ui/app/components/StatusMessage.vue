<script setup>
import { computed } from "vue";
import { renderMessage } from "../i18n.js";

const props = defineProps({
  message: { type: [String, Number, Object, Array], default: "" },
  error: Boolean,
});
const text = computed(() => renderMessage(props.message));
</script>

<template>
  <p class="view-message" role="status" :hidden="!text" :data-type="error ? 'error' : undefined">{{ text }}</p>
</template>
