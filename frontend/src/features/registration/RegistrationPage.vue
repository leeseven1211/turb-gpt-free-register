<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue';
import { confirmDialog } from '../../shared/dialogService';
import { ensureDiagnosticLabels } from '../../shared/diagnosticLabels';
import RegistrationBatchPanel from './RegistrationBatchPanel.vue';
import RegistrationLogDialog from './RegistrationLogDialog.vue';
import type { RegistrationJob } from '../../api/registration';
import type { RegistrationAction, RegistrationDeps } from './contracts';
import {
  buildInventoryMetrics,
  computeActiveJobCount,
  formatDriverLabel,
  formatStatusLabel,
  formatStatusTone,
  formatSupplyHint,
} from './registrationPagePresentation';
import { useRegistration } from './useRegistration';
import './registration.css';

const props = defineProps<{ deps: RegistrationDeps }>();
const owner = useRegistration(props.deps);
const { state } = owner;
const count = ref(1),
  workers = ref(3),
  source = ref(''),
  debug = ref(false);
const activeCount = computed(() => computeActiveJobCount(state.statusCounts, state.batch));
const manualMode = computed(() => Boolean(state.meta?.manual_mode));
const confirmingStart = ref(false);
// 历史批次仍显示已停用来源的名称，新建批次只允许选择可用来源。
const sourceLabels = computed(
  () =>
    new Map(
      (state.meta?.sources || []).map((item) => [String(item.value), item.label || String(item.value)]),
    ),
);
const sourceOptions = computed(() =>
  manualMode.value
    ? [{ value: 'manual', label: '手动配置邮箱' }]
    : state.meta?.sources?.filter((item) => item.enabled === true) || [],
);
const launchBlock = computed(
  () =>
    state.metaError ||
    (state.meta &&
      (owner.registrationUnavailable.value ||
        (!sourceOptions.value.length ? '没有可用的邮箱来源。请先导入本地邮箱，再重新选择。' : ''))) ||
    '',
);
const launchHint = computed(
  () =>
    launchBlock.value ||
    state.metaError ||
    (!state.meta
      ? '正在读取邮箱来源…'
      : manualMode.value
        ? '使用手动配置的邮箱来源。'
        : !source.value
          ? '请选择本批使用的邮箱来源。'
          : ''),
);
const supply = computed(() => state.summary?.email_supply || {}),
  supplyHint = computed(() => formatSupplyHint(supply.value)),
  inventoryMetrics = computed(() => buildInventoryMetrics(state.summary, supply.value));
const driverLabel = (value: unknown) => formatDriverLabel(state.meta, value);
const sourceLabel = (value: unknown) => sourceLabels.value.get(String(value)) || String(value || '-');
const ask = async (message: string) =>
  props.deps.confirm ? await props.deps.confirm(message) : await confirmDialog(message);
function setVisible(value: boolean) {
  owner.setVisible(value);
}
async function start() {
  if (state.creating || confirmingStart.value) return;
  if (launchBlock.value) {
    owner.notify(launchBlock.value);
    return;
  }
  const c = Number(count.value),
    w = Number(workers.value);
  if (!Number.isSafeInteger(c) || c < 1) {
    owner.notify('注册数量必须为有效的正整数');
    return;
  }
  if (!Number.isSafeInteger(w) || w < 1) {
    owner.notify('并发线程数必须为有效的正整数');
    return;
  }
  if (!sourceOptions.value.some((item) => item.value === source.value)) {
    owner.notify('请选择本次注册使用的邮箱来源');
    return;
  }
  const payload = { count: c, workers: w, email_source: source.value, debug_enabled: debug.value };
  confirmingStart.value = true;
  try {
    if (
      activeCount.value > 0 &&
      !(await ask(`当前任务表里已有 ${activeCount.value} 个任务在跑或排队，这次会再加 ${c} 个，确定继续？`))
    )
      return;
    const receipt = await owner.create(payload);
    if (
      typeof receipt?.workers === 'number' &&
      Number.isSafeInteger(receipt.workers) &&
      receipt.workers > 0
    ) {
      workers.value = receipt.workers;
    }
  } catch {
    /* 异常由 owner 统一通知并保留错误状态 */
  } finally {
    confirmingStart.value = false;
  }
}
async function action(kind: RegistrationAction, job?: RegistrationJob) {
  try {
    await owner.executeAction(kind, job, [], debug.value);
  } catch {
    /* 动作失败已由 owner 通知 */
  }
}
function chooseBatch(value: string) {
  void owner.setBatch(value);
}
async function compareDebug() {
  if (state.detail.id == null) return;
  try {
    await owner.compare(state.detail.id);
  } catch {
    /* 对比失败已写入 state.detail.compareError */
  }
}
function releaseDebug() {
  if (state.detail.id == null) return;
  void owner.action(`/api/jobs/${state.detail.id}/debug/release`, { action: 'finish' });
}
defineExpose({
  create: owner.create,
  runAction: owner.executeAction,
  setBatch: owner.setBatch,
  loadSources: () => owner.ensureMeta(true),
  load: owner.load,
  ensureMeta: owner.ensureMeta,
  setVisible,
  loadSummary: owner.loadSummary,
  renderEmailSupply: owner.renderEmailSupply,
  applySummary: owner.applySummary,
  action: owner.action,
  openLog: owner.openLog,
  closeDetail: owner.closeDetail,
});
watch(
  [manualMode, sourceOptions],
  () => {
    if (manualMode.value) source.value = 'manual';
    else if (!sourceOptions.value.some((item) => item.value === source.value)) source.value = '';
  },
  { immediate: true },
);
onMounted(() => {
  void owner.ensureMeta();
  void ensureDiagnosticLabels().catch(() => {});
});
</script>
<template>
  <div class="registration-vue-page" data-view="launch">
    <section class="registration-launch">
      <dl class="registration-summary" aria-label="注册与本地邮箱概览">
        <div v-for="item in inventoryMetrics" :key="item.label">
          <dt>{{ item.label }}</dt>
          <dd>{{ typeof item.value === 'number' ? item.value.toLocaleString('zh-CN') : item.value }}</dd>
        </div>
      </dl>

      <section class="registration-launch-panel" aria-labelledby="registration-launch-title">
        <h2 id="registration-launch-title">新建注册批次</h2>
        <form novalidate @submit.prevent="start">
          <div class="registration-launcher">
            <label
              >邮箱来源
              <select
                v-model="source"
                :disabled="!state.meta || manualMode || !sourceOptions.length"
                :aria-describedby="
                  launchHint
                    ? 'registration-launch-hint registrationEmailSupplyHint'
                    : 'registrationEmailSupplyHint'
                "
              >
                <option value="">请选择本次邮箱来源</option>
                <option v-for="item in sourceOptions" :key="String(item.value)" :value="String(item.value)">
                  {{ item.label || item.value }}
                </option>
              </select>
            </label>
            <label>注册数量<input v-model.number="count" min="1" type="number" inputmode="numeric" /></label>
            <label
              >并发线程<input v-model.number="workers" min="1" step="1" type="number" inputmode="numeric"
            /></label>
            <label class="registration-debug"><input v-model="debug" type="checkbox" /> 调试模式</label>
            <button
              type="submit"
              class="registration-start"
              :disabled="state.creating || confirmingStart || !source || Boolean(launchBlock)"
              :title="launchBlock || undefined"
            >
              {{ state.creating ? '提交中…' : '开始注册' }}
            </button>
          </div>
          <p class="registration-hint registration-hint-bar">
            <span
              v-if="launchHint"
              id="registration-launch-hint"
              class="registration-hint-badge"
              :class="{ 'registration-warning': launchBlock }"
              role="status"
              >{{ launchHint }}</span
            >
            <button
              v-if="state.metaError"
              type="button"
              class="ui-link"
              data-registration-source-retry
              @click="owner.ensureMeta(true)"
            >
              重试
            </button>
            <span id="registrationEmailSupplyHint" class="registration-supply-note">{{ supplyHint }}</span>
          </p>
        </form>
      </section>

      <RegistrationBatchPanel
        :batch="state.batch"
        :batches="state.batches"
        :batch-id="state.batchId"
        :refresh-generation="state.batchRefreshGeneration"
        :active="owner.active.value"
        :loading="state.loading"
        :error="state.error"
        :actions="owner.batchActions.value"
        :mutating="Object.keys(state.pendingActions).length > 0"
        :status-label="formatStatusLabel"
        :source-label="sourceLabel"
        :driver-label="driverLabel"
        :read-progress="owner.readBatchProgress"
        @select="chooseBatch"
        @refresh="owner.load()"
        @batch-action="action($event)"
        @retry="action('retry', $event)"
        @log="owner.openLog"
        @child="(taskId, runId) => deps.openTask?.(taskId, runId)"
      />
    </section>
    <RegistrationLogDialog
      :detail="state.detail"
      :active="owner.active.value"
      :status-label="formatStatusLabel"
      :status-tone="formatStatusTone"
      @close="owner.closeDetail"
      @compare="compareDebug"
      @release-debug="releaseDebug"
      @child="(taskId, runId) => deps.openTask?.(taskId, runId)"
    />
  </div>
</template>
