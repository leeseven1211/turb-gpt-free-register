<script setup lang="ts">
import type { SalesEvent, SalesItem } from '../../api/sales';
import { syncTime } from './salesPresentation';

defineProps<{
  item: SalesItem | null;
  events: SalesEvent[];
  loading: boolean;
  error: string;
}>();

const emit = defineEmits<{
  retry: [];
  close: [];
}>();
</script>

<template>
  <section
    class="sales-dialog sales-dialog--wide"
    role="dialog"
    aria-modal="true"
    aria-labelledby="salesEventsTitle"
  >
    <header>
      <div>
        <h2 id="salesEventsTitle">条目历史</h2>
        <p>{{ item?.email }} · 销售条目 #{{ item?.id }}</p>
      </div>
      <button type="button" class="ui-button" @click="emit('close')">关闭</button>
    </header>
    <div class="sales-dialog-body sales-events">
      <p v-if="loading" class="sales-empty">正在读取条目历史…</p>
      <p v-else-if="error" class="sales-notice sales-notice--warning" role="alert">
        {{ error }}
        <button type="button" class="ui-link" @click="emit('retry')">重试</button>
      </p>
      <p v-else-if="!events.length" class="sales-empty">暂无变更记录。</p>
      <article v-for="event in events" :key="event.id">
        <div class="sales-event-head">
          <strong>{{ event.event }}</strong>
          <time>{{ syncTime(event.created_at) }}</time>
        </div>
        <dl v-if="event.changes && Object.keys(event.changes).length" class="sales-event-changes">
          <div v-for="(val, key) in event.changes" :key="String(key)">
            <dt>{{ key }}</dt>
            <dd>
              {{ typeof val === 'object' && val !== null ? JSON.stringify(val) : String(val ?? '—') }}
            </dd>
          </div>
        </dl>
        <details v-if="event.changes && Object.keys(event.changes).length" class="sales-event-raw">
          <summary>原始变更数据</summary>
          <pre>{{ JSON.stringify(event.changes, null, 2) }}</pre>
        </details>
      </article>
    </div>
  </section>
</template>
