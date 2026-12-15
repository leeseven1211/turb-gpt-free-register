<script setup lang="ts">
import { computed } from 'vue';
import type { OperationRun, TaskDiagnostic, TaskId } from '../../../api/tasks';
import { label } from '../presentation';
import {
  actionFacts,
  diagnosticCategoryLabels,
  diagnosticLocation,
  operationLabel,
  reasonLabel,
} from '../diagnostic';
import DiagnosticItems from './DiagnosticItems.vue';

const props = defineProps<{
  diagnostic?: TaskDiagnostic | null;
  state?: OperationRun['diagnostic_state'];
  revision?: number;
  raw?: string | null;
}>();
const emit = defineEmits<{ child: [TaskId, TaskId | null] }>();
const location = computed(() =>
  diagnosticLocation(props.diagnostic?.primary?.location, (value) => label('stage', value)),
);
const relationLabels = {
  historical: '历史原因',
  child: '子任务原因',
  recovered: '已恢复的问题',
  cleanup: '清理问题',
};
const outcomeLabels: Record<string, string> = {
  all_failed: '全部失败',
  partial_failure: '部分失败',
  partial_success: '部分完成',
  all_succeeded: '全部成功',
  success: '全部成功',
  failed: '失败',
  empty: '无处理项',
};
const countLabels: Record<string, string> = {
  total: '总计',
  succeeded: '成功',
  failed: '失败',
  blocked: '受阻',
  skipped: '跳过',
  cancelled: '取消',
  pending: '待处理',
  unconfirmed: '未确认',
  partial: '部分完成',
};
// 扫描观察可能只保存原因分组，缺少数量不代表处理数量为零。
const aggregateCounts = computed(() => Object.entries(props.diagnostic?.aggregate?.counts ?? {}));
const detailRef = computed(() => {
  const value = props.diagnostic?.aggregate?.detail_ref;
  return value && ['task_results', 'bulk_items', 'child_runs'].includes(value.kind)
    ? (value as import('../../../api/tasks').DiagnosticDetailRef)
    : null;
});
</script>

<template>
  <section class="tc-diagnostic-panel" aria-label="规范诊断">
    <template v-if="state === 'stale'">
      <strong>诊断已过期</strong>
      <p>来源或证据已变化，失败位置与具体原因需要重新核对。</p>
    </template>
    <template v-else-if="diagnostic">
      <p v-if="diagnostic.primary">
        <strong>{{ reasonLabel(diagnostic.primary.reason_code) }}</strong><span>
          · {{ diagnosticCategoryLabels[diagnostic.primary.category] }}</span
        >
      </p>
      <p v-if="diagnostic.primary">停止位置：{{ location || '失败位置未记录' }}</p>
      <p v-if="diagnostic.last_success">
        已确认完成：{{ diagnosticLocation(diagnostic.last_success, (value) => label('stage', value)) }}
      </p>
      <p v-if="diagnostic.last_observed_stage">
        最后观测进度：{{ label('stage', diagnostic.last_observed_stage) }}
      </p>
      <div v-for="(action, index) in diagnostic.actions" :key="index" class="tc-diagnostic-action">
        <strong>{{ operationLabel(action.operation) || `动作 ${index + 1}` }}</strong>
        <dl>
          <template v-for="fact in actionFacts(action)" :key="fact.axis"
            ><dt>{{ fact.axis }}</dt>
            <dd>{{ fact.text }}</dd></template
          >
        </dl>
      </div>
      <ul v-if="diagnostic.issues.length" aria-label="本次其他问题">
        <li v-for="(issue, index) in diagnostic.issues" :key="index">
          {{ reasonLabel(issue.reason_code) }} · {{ diagnosticCategoryLabels[issue.category]
          }}<template v-if="issue.location">
            · {{ diagnosticLocation(issue.location, (value) => label('stage', value)) }}</template
          >
          <template v-if="issue.evidence.country"> · {{ issue.evidence.country }}</template>
        </li>
      </ul>
      <ul v-if="diagnostic.related_causes.length" aria-label="关联原因">
        <li v-for="(cause, index) in diagnostic.related_causes" :key="index">
          {{ relationLabels[cause.relation] }}：{{ reasonLabel(cause.reason_code) }}
          <button
            v-if="cause.task_id"
            type="button"
            class="ui-link"
            @click="emit('child', cause.task_id, cause.run_id)"
          >
            任务 #{{ cause.task_id }}<template v-if="cause.run_id"> · 运行 #{{ cause.run_id }}</template>
          </button>
          <span v-if="cause.diagnostic_revision != null"> · 诊断版本 {{ cause.diagnostic_revision }}</span>
        </li>
      </ul>
      <div v-if="diagnostic.aggregate" aria-label="逐项结果汇总">
        <strong>{{ outcomeLabels[diagnostic.aggregate.observed_outcome || ''] || '逐项结果' }}</strong>
        <p v-if="aggregateCounts.length">
          {{ aggregateCounts.map(([key, count]) => `${countLabels[key] || key} ${count}`).join(' · ') }}
        </p>
        <p v-else>未记录逐项数量统计</p>
        <ul>
          <li v-for="group in diagnostic.aggregate.reason_groups" :key="group.reason_code">
            {{ reasonLabel(group.reason_code) }}：{{ group.count }}
            <template v-for="(sample, index) in group.samples" :key="index"
              ><button
                v-if="sample.task_id"
                type="button"
                class="ui-link"
                @click="emit('child', sample.task_id, sample.run_id || null)"
              >
                · 任务 #{{ sample.task_id
                }}<template v-if="sample.run_id"> / 运行 #{{ sample.run_id }}</template>
              </button></template
            >
          </li>
        </ul>
        <p v-if="diagnostic.aggregate.omitted_group_count">
          另有 {{ diagnostic.aggregate.omitted_group_count }} 组原因、{{
            diagnostic.aggregate.omitted_failed_count || 0
          }}
          项失败，完整结果见逐项明细。
        </p>
        <DiagnosticItems
          v-if="detailRef"
          :detail-ref="detailRef"
          @child="(taskId, runId) => emit('child', taskId, runId)"
        />
      </div>
      <p v-if="diagnostic.primary?.evidence.refs.length">
        依据：<span v-for="(ref, index) in diagnostic.primary.evidence.refs" :key="index"
          >{{ index ? '、' : ''
          }}{{
            ref.event_id ? `事件 #${ref.event_id}` : ref.run_id ? `运行 #${ref.run_id}` : '本次结构化结果'
          }}</span
        >
      </p>
      <details class="tc-technical">
        <summary>诊断技术详情 · 版本 {{ revision || 0 }}</summary>
        <pre>{{ JSON.stringify(diagnostic, null, 2) }}</pre>
      </details>
    </template>
    <details v-if="raw" class="tc-technical">
      <summary>原始记录</summary>
      <pre>{{ raw }}</pre>
    </details>
  </section>
</template>

<style scoped>
.tc-diagnostic-panel {
  margin: 12px 16px;
  padding: 12px 14px;
  border: 1px solid var(--ui-color-border);
  border-radius: 8px;
  font-size: 13px;
  line-height: 1.6;
  overflow-wrap: anywhere;
}
.tc-diagnostic-panel p {
  margin: 4px 0;
}
.tc-diagnostic-panel ul {
  padding-left: 20px;
  margin: 6px 0;
}
.tc-diagnostic-action {
  margin: 10px 0;
}
.tc-diagnostic-action dl {
  display: grid;
  grid-template-columns: max-content 1fr;
  gap: 2px 12px;
  margin: 4px 0;
}
.tc-diagnostic-action dt {
  color: var(--ui-color-text-secondary);
}
.tc-diagnostic-action dd {
  margin: 0;
}
.tc-diagnostic-panel pre {
  white-space: pre-wrap;
  font-size: 12px;
}
</style>
