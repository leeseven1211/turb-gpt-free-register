<script setup lang="ts">
import type { AccountDetailSection } from './accountDetailModel';

defineProps<{
  sections: readonly AccountDetailSection[];
}>();
</script>

<template>
  <div v-for="section in sections" :key="section.title" class="account-detail-section">
    <div class="account-detail-section-title">{{ section.title }}</div>
    <p v-if="section.copy" class="account-detail-section-copy">{{ section.copy }}</p>
    <div v-if="section.items.length" class="account-detail-grid">
      <div v-for="item in section.items" :key="item.label" class="account-detail-state">
        <span class="account-detail-label">{{ item.label }}</span>
        <div class="account-detail-state-value">
          <span class="account-detail-dot" :class="`account-detail-dot--${item.tone}`"></span>
          <strong>{{ item.value }}</strong>
        </div>
        <small v-if="item.detail">{{ item.detail }}</small>
      </div>
    </div>
    <div v-for="(note, index) in section.notes || []" :key="index" class="account-detail-note">
      <span>{{ note.label }}</span>
      <p v-if="note.text">{{ note.text }}</p>
      <button
        v-if="note.copyImportId"
        type="button"
        class="account-detail-copy"
        :data-account-id="note.copyImportId"
        data-account-copy-secret="manual_import_line"
      >
        复制导入资料
      </button>
      <p v-for="(paragraph, pIndex) in note.paragraphs || []" :key="pIndex">{{ paragraph }}</p>
    </div>
  </div>
</template>
