<script setup lang="ts">
import type { ConfigActionState } from '../configActions';
import { formatDateTime } from '../../../shared/time';
import { display, record, waitReason } from './configToolPresentation';
import type { useConfigToolPresentation } from './useConfigToolPresentation';

const props = defineProps<{
  busy: boolean;
  state: ConfigActionState;
  presentation: ReturnType<typeof useConfigToolPresentation>['concurrency'];
}>();

const emit = defineEmits<{
  refresh: [];
  refreshDetails: [];
  loadPreview: [];
  applyPreview: [];
  locateTasks: [key: string];
}>();

const { concurrencyTypes, details, preview, globalLimit, isTypeLimitedByGlobal } = props.presentation;
</script>

<template>
  <div class="config-tool-head config-tool-head--inline">
    <strong>并发运行状态</strong>
    <div class="config-tool-controls">
      <button type="button" class="btn" :disabled="busy" @click="emit('refresh')">刷新状态</button>
      <button type="button" class="btn" :disabled="busy" @click="emit('refreshDetails')">查看附加限制</button>
    </div>
  </div>
  <p v-if="state.snapshot" class="hint">
    部署范围 {{ display(record(state.snapshot.scope).label || state.snapshot.scope, '当前部署') }} · 策略版本
    {{ display(state.snapshot.policy_revision) }} · 观察时间 {{ formatDateTime(state.snapshot.observed_at) }}
  </p>
  <p class="config-section-v2-subhelp">
    各类型上限是上限，不预留配额，合计可以超过全局。内部同步刷新
    AT、查套餐与后处理归属自动巡检或注册父任务，复用父任务许可；独立子任务按实际动作重新排队。
  </p>
  <div v-if="preview.error" class="config-tool-notice config-action-error" role="alert">
    <span>{{ preview.error }}</span>
    <button type="button" class="btn" :disabled="preview.loading" @click="emit('loadPreview')">
      重试迁移预览
    </button>
  </div>
  <div
    v-if="preview.snapshot?.migration_required || state.snapshot?.migration_required"
    class="config-migration-preview"
  >
    <p>
      新策略需要完整保存。历史账号池上限：{{ display(preview.snapshot?.legacy_account_workers, '未记录') }}
    </p>
    <p
      v-for="(note, index) in Array.isArray(preview.snapshot?.notes) ? preview.snapshot.notes : []"
      :key="index"
    >
      {{ display(note, '') }}
    </p>
    <div class="config-tool-controls">
      <button type="button" class="btn" :disabled="!preview.snapshot" @click="emit('applyPreview')">
        填入迁移建议
      </button>
    </div>
  </div>
  <ul v-if="concurrencyTypes.length" class="config-concurrency-types">
    <li v-for="item in concurrencyTypes" :key="display(item.key)">
      <div>
        <strong>{{ display(item.label || item.key) }}</strong>
        <span class="config-concurrency-metrics">
          占用 {{ item.occupied ?? 0 }} / {{ item.limit ?? '—' }} · 排队 {{ item.queued ?? 0
          }}{{ item.draining ? ' · 等待现有任务结束' : '' }}
        </span>
        <small v-if="isTypeLimitedByGlobal(item.config_key)">
          当前实际最多受全局 {{ globalLimit() }} 限制；保存后的类型值仍会保留。
        </small>
        <small v-if="Array.isArray(item.blocked_by) && item.blocked_by.length">
          {{ item.blocked_by.map(waitReason).join('；') }}
        </small>
      </div>
      <button type="button" class="btn" @click="emit('locateTasks', display(item.config_key || item.key))">
        定位任务
      </button>
    </li>
  </ul>
  <ul v-if="details.length" class="config-concurrency-extra">
    <li v-for="(item, index) in details" :key="index">
      {{ item.label }}：{{ item.occupied }} / {{ item.limit }}
    </li>
  </ul>
  <details class="config-concurrency-details-v2">
    <summary>业务附加限制与计量说明</summary>
    <p class="hint">
      注册批次并发填写正整数，并与全局、类型限制同时生效。调试保留、停止清理和已预约执行仍计入占用。
    </p>
    <p class="hint">
      账号补全等待独立子任务时不重复占全局槽。邮箱导入按实际远端交接调用计数。Sub2API
      远端账号并发属性在服务集成中维护。
    </p>
  </details>
</template>

<style scoped src="./action-tools.css"></style>
