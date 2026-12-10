<script setup>
defineProps({ draft: { type: Object, required: true }, messageId: String });
</script>

<template>
  <div class="task-fields">
    <label class="field">Task title<input v-model="draft.title" name="title" required maxlength="300" :aria-describedby="messageId"></label>
    <label class="field"><span :id="messageId + '-category-label'">Category</span>
      <select v-model="draft.category" name="category" :aria-labelledby="messageId + '-category-label'">
        <option>Files</option><option>Movies</option><option>TV Series</option><option>Music</option>
      </select>
    </label>
    <label class="field task-wide">Description<textarea v-model="draft.description" name="description" rows="2" maxlength="4000"></textarea></label>
    <label class="field task-wide">Magnet links (one per line)<textarea v-model="draft.links" name="magnet_links" rows="3" spellcheck="false"></textarea></label>
  </div>
</template>
