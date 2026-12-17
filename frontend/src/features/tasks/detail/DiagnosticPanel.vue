<script setup lang="ts">
import { computed, ref } from 'vue';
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
const copied = ref('');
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

async function copyText(key: string, value: string) {
  try {
    await navigator.clipboard?.writeText(value);
    copied.value = key;
    setTimeout(() => {
      if (copied.value === key) copied.value = '';
    }, 1600);
  } catch {
    /* Clipboard is optional in restricted environments. */
  }
}

function diagnosticSummaryText() {
  const primary = props.diagnostic?.primary;
  return [
    primary ? `主要原因：${reasonLabel(primary.reason_code)} (${primary.reason_code})` : '',
    primary ? `分类：${diagnosticCategoryLabels[primary.category]}` : '',
    primary ? `停止位置：${location.value || '失败位置未记录'}` : '',
    props.raw ? `原始记录：${props.raw}` : '',
  ]
    .filter(Boolean)
    .join('\n');
}
</script>

<template>
  <section class="tc-diagnostic-panel" aria-label="规范诊断">
    <div v-if="state === 'stale'" class="tc-diag-stale">
      <strong>诊断已过期</strong>
      <p>来源或证据已变化，失败位置与具体原因需要重新核对。</p>
    </div>
    <template v-else-if="diagnostic">
      <div v-if="diagnostic.primary" class="tc-diag-primary">
        <div class="tc-diag-primary-main">
          <strong>{{ reasonLabel(diagnostic.primary.reason_code) }}</strong>
          <span class="tc-diag-badge"> · {{ diagnosticCategoryLabels[diagnostic.primary.category] }}</span>
          <code class="tc-diag-code">{{ diagnostic.primary.reason_code }}</code>
        </div>
        <button type="button" class="ui-link" @click="copyText('summary', diagnosticSummaryText())">
          {{ copied === 'summary' ? '已复制诊断' : '复制诊断' }}
        </button>
      </div>
      <div
        v-if="diagnostic.primary || diagnostic.last_success || diagnostic.last_observed_stage"
        class="tc-diag-checkpoints"
      >
        <p v-if="diagnostic.primary">停止位置：{{ location || '失败位置未记录' }}</p>
        <p v-if="diagnostic.last_success">
          已确认完成：{{ diagnosticLocation(diagnostic.last_success, (value) => label('stage', value)) }}
        </p>
        <p v-if="diagnostic.last_observed_stage">
          最后观测进度：{{ label('stage', diagnostic.last_observed_stage) }}
        </p>
      </div>
      <div v-for="(action, index) in diagnostic.actions" :key="index" class="tc-diagnostic-action">
        <strong>{{ operationLabel(action.operation) || `动作 ${index + 1}` }}</strong>
        <dl>
          <template v-for="fact in actionFacts(action)" :key="fact.axis"
            ><dt>{{ fact.axis }}</dt>
            <dd>{{ fact.text }}</dd></template
          >
        </dl>
      </div>
      <div v-if="diagnostic.issues.length" class="tc-diag-block">
        <span class="tc-diag-label">本次其他问题</span>
        <ul aria-label="本次其他问题">
          <li v-for="(issue, index) in diagnostic.issues" :key="index">
            {{ reasonLabel(issue.reason_code) }} · {{ diagnosticCategoryLabels[issue.category]
            }}<template v-if="issue.location">
              · {{ diagnosticLocation(issue.location, (value) => label('stage', value)) }}</template
            >
            <template v-if="issue.evidence.country"> · {{ issue.evidence.country }}</template>
          </li>
        </ul>
      </div>
      <div v-if="diagnostic.related_causes.length" class="tc-diag-block">
        <span class="tc-diag-label">关联原因</span>
        <ul aria-label="关联原因">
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
      </div>
      <div v-if="diagnostic.aggregate" class="tc-diag-block" aria-label="逐项结果汇总">
        <strong>{{ outcomeLabels[diagnostic.aggregate.observed_outcome || ''] || '逐项结果' }}</strong>
        <p v-if="aggregateCounts.length">
          {{ aggregateCounts.map(([key, count]) => `${countLabels[key] || key} ${count}`).join(' · ') }}
        </p>
        <p v-else>未记录逐项数量统计</p>
        <ul>
          <li v-for="group in diagnostic.aggregate.reason_groups" :key="group.reason_code">
            {{ reasonLabel(group.reason_code) }}：{{ group.count }}
            <template v-for="(sample, index) in group.samples" :key="index">
              <span v-if="sample.summary"> · {{ sample.summary }}</span>
              <button
                v-if="sample.task_id"
                type="button"
                class="ui-link"
                @click="emit('child', sample.task_id, sample.run_id || null)"
              >
                · 任务 #{{ sample.task_id
                }}<template v-if="sample.run_id"> / 运行 #{{ sample.run_id }}</template>
              </button>
            </template>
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
      <p v-if="diagnostic.primary?.evidence.refs.length" class="tc-diag-refs">
        依据：<span v-for="(ref, index) in diagnostic.primary.evidence.refs" :key="index"
          >{{ index ? '、' : ''
          }}{{
            ref.event_id ? `事件 #${ref.event_id}` : ref.run_id ? `运行 #${ref.run_id}` : '本次结构化结果'
          }}</span
        >
      </p>
      <details class="tc-technical">
        <summary>
          <span>诊断技术详情 · 版本 {{ revision || 0 }}</span>
          <button
            type="button"
            class="ui-link"
            @click.stop="copyText('json', JSON.stringify(diagnostic, null, 2))"
          >
            {{ copied === 'json' ? '已复制' : '复制 JSON' }}
          </button>
        </summary>
        <pre>{{ JSON.stringify(diagnostic, null, 2) }}</pre>
      </details>
    </template>
    <details v-if="raw" class="tc-technical">
      <summary>原始记录</summary>
      <pre>{{ raw }}</pre>
    </details>
  </section>
</template>

<style scoped src="./styles/diagnostic-panel.css"></style>
