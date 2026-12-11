<script setup>
import { t } from "../i18n.js";

const categories = ["Files", "Movies", "TV Series", "Music"];
defineProps({ draft: { type: Object, required: true }, messageId: String, collapsible: Boolean });
</script>

<template>
  <div class="task-fields" :class="{ 'task-fields-create': collapsible }">
    <label class="field">{{ t("tasks.title") }}<input v-model="draft.title" name="title" required maxlength="300" :aria-describedby="messageId"></label>
    <label class="field"><span :id="messageId + '-category-label'">{{ t("common.category") }}</span>
      <select v-model="draft.category" name="category" :aria-labelledby="messageId + '-category-label'">
        <option v-for="category in categories" :key="category" :value="category">{{ t("category." + category) }}</option>
      </select>
    </label>
    <slot />
    <component :is="collapsible ? 'details' : 'div'" class="task-extras task-wide">
      <summary v-if="collapsible">{{ t("tasks.optionalDetails") }}</summary>
      <div class="task-extra-fields">
        <label class="field">{{ t("tasks.description") }}<textarea v-model="draft.description" name="description" rows="2" maxlength="4000"></textarea></label>
        <label class="field">{{ t("tasks.magnetsHint") }}<textarea v-model="draft.links" name="magnet_links" rows="3" spellcheck="false"></textarea></label>
      </div>
    </component>
  </div>
</template>
