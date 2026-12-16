<script setup lang="ts">
import { computed } from 'vue';
import type { OperationRun, OperationTask } from '../../../api/tasks';
import { formatDateTime } from '../presentation';
import { artifactUrl, object, text } from './model';

const props = defineProps<{
  active: boolean;
  selectedRun: OperationRun | undefined;
  runSummary: OperationTask | OperationRun | null | undefined;
  resources: NonNullable<OperationTask['resources']>;
}>();

const debug = computed(() => props.selectedRun?.debug_artifacts);
</script>
<template>
  <section
    v-show="active"
    id="tc-detail-panel-artifacts"
    role="tabpanel"
    aria-labelledby="tc-detail-tab-artifacts"
    tabindex="0"
  >
    <article v-if="debug?.available" class="tc-artifact">
      <h3>Roxy 刷新调试</h3>
      <p>
        {{ debug.state === 'recording' ? '正在抓包' : '诊断已保存' }} · 请求
        {{ object(debug.summary).request_count || 0 }} 条
      </p>
      <p v-if="selectedRun?.result_summary?.debug_browser_kept === true">
        失败窗口已保留，可在 Roxy 中查看。
      </p>
      <div class="tc-artifact-links">
        <a v-if="artifactUrl(debug.har_url)" :href="artifactUrl(debug.har_url)!" download>下载 HAR</a
        ><a v-if="artifactUrl(debug.page_state_url)" :href="artifactUrl(debug.page_state_url)!" download
          >下载页面现场</a
        ><a
          v-if="artifactUrl(debug.screenshot_url)"
          :href="artifactUrl(debug.screenshot_url)!"
          target="_blank"
          rel="noopener"
          >查看失败截图</a
        >
      </div>
    </article>
    <article v-for="(resource, index) in resources" :key="text(resource.id) || index" class="tc-artifact">
      <h3>{{ resource.resource_type || '运行资源' }}</h3>
      <p>{{ resource.provider || resource.state || '—' }}</p>
      <small>{{ formatDateTime(resource.acquired_at || resource.created_at) }}</small>
    </article>
    <div v-if="!debug?.available && !resources.length" class="tc-detail-empty">
      当前 Run 没有诊断资源或产物
    </div>
    <details v-if="runSummary?.result_summary" class="tc-technical">
      <summary>执行结果字段</summary>
      <pre>{{ JSON.stringify(runSummary.result_summary, null, 2) }}</pre>
    </details>
  </section>
</template>
