<script setup lang="ts">
import {computed} from 'vue';
import type {Receipt} from './contracts';
const props=defineProps<{receipt:Receipt|null}>();
const summary=computed(()=>props.receipt?.detail.split(/\r?\n/,1)[0]||'');
</script>
<template>
 <div v-if="receipt" class="em-receipt" role="status" :aria-label="`${receipt.label}：${summary}`">
  <p class="em-receipt-summary" :class="`is-${receipt.tone}`"><strong>{{ receipt.label }}</strong><span>：{{ summary }}</span></p>
  <details v-if="receipt.detail!==summary" class="em-receipt-details" open>
   <summary>查看完整结果</summary>
   <div>{{ receipt.detail }}</div>
  </details>
 </div>
</template>
