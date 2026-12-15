<script setup lang="ts">
import type {
  ConfigCompositeDraft,
  ConfigDraftOwner,
  ConfigField as Field,
  ConfigOption,
  ConfigValue,
} from './contracts';
import type { ConfigActions } from './configActions';
import ConfigChoicePicker from './ConfigChoicePicker.vue';
import ConfigFieldActions from './ConfigFieldActions.vue';
import ConfigSub2ApiGroups from './ConfigSub2ApiGroups.vue';
import { schemaOptions } from './navigation';

defineProps<{
  owner: Pick<ConfigDraftOwner, 'field' | 'readField'>;
  field: Field;
  id: string;
  actions?: ConfigActions;
  legacy?: boolean;
  readonly: boolean;
  value: ConfigValue | undefined;
  error: string;
  accountCodex: boolean;
  composite: ConfigCompositeDraft;
  compositeActive: boolean;
  isCountry: boolean;
  multi: boolean;
  searchableSingleSelect: boolean;
  isCountryPicker: boolean;
  pickerDisabled: boolean;
  selectValue: string;
  list: string[];
  options: ConfigOption[];
  hasSelect: boolean;
}>();

const emit = defineEmits<{
  set: [value: ConfigValue];
  input: [event: Event];
  normalizeText: [event: Event];
  setList: [values: string[]];
  setCompositeMode: [mode: string];
  setComposite: [draft: ConfigCompositeDraft];
  clearSecret: [];
  locateConcurrencyTasks: [];
}>();

const fieldActionKeys = ['SALES_LIANDONG_TOKEN'];
</script>

<template>
  <div class="config-vue-field-control">
    <p v-if="legacy" class="config-vue-readonly-note">兼容保留</p>
    <p v-else-if="accountCodex" class="config-vue-readonly-note">
      {{
        schemaOptions(owner.field('CODEX_OAUTH_DRIVER')).find(
          (item) => item.value === owner.readField('CODEX_OAUTH_DRIVER'),
        )?.label || owner.readField('CODEX_OAUTH_DRIVER')
      }}
      · 由注册主链路统一维护
    </p>
    <fieldset
      v-else
      :disabled="readonly"
      class="config-vue-control-group"
      :class="{ 'has-multiline': field.type === 'list_str_multiline', 'has-secret': !!field.secret }"
    >
      <ConfigSub2ApiGroups
        v-if="field.key === 'SUB2API_MONITOR_GROUP_IDS' && actions"
        :id="id"
        :label="field.label"
        :value="String(value ?? '')"
        :actions="actions"
        @change="emit('set', $event)"
      />
      <div
        v-else-if="['PROXY_POOL_WAIT_TIMEOUT', 'SMS_MAX_PRICE'].includes(field.key)"
        class="config-vue-composite"
      >
        <select
          :id="id"
          :data-key="field.key"
          :value="composite.mode"
          :aria-label="field.key === 'SMS_MAX_PRICE' ? '价格上限模式' : '领取等待模式'"
          :aria-invalid="!!error"
          @change="emit('setCompositeMode', ($event.target as HTMLSelectElement).value)"
        >
          <template v-if="field.key === 'PROXY_POOL_WAIT_TIMEOUT'">
            <option value="continuous">持续等待</option>
            <option value="timed">限时等待</option>
          </template>
          <template v-else>
            <option value="unlimited">不设上限</option>
            <option value="limited">设上限</option>
          </template>
        </select>
        <input
          v-if="compositeActive"
          type="number"
          :value="composite.raw"
          :min="field.key === 'SMS_MAX_PRICE' ? 0 : 1"
          :step="field.key === 'SMS_MAX_PRICE' ? '0.001' : '1'"
          :aria-label="field.key === 'SMS_MAX_PRICE' ? '短信价格上限' : '限时等待秒数'"
          :aria-invalid="!!error"
          @input="
            emit('setComposite', { mode: composite.mode, raw: ($event.target as HTMLInputElement).value })
          "
        />
      </div>
      <ConfigChoicePicker
        v-else-if="isCountry || multi || searchableSingleSelect"
        :id="id"
        :data-key="field.key"
        :label="field.label"
        :country="isCountryPicker"
        :single="searchableSingleSelect"
        :disabled="pickerDisabled"
        :aria-invalid="!!error"
        :aria-describedby="`${id}-help ${id}-error`"
        :values="searchableSingleSelect ? [selectValue] : list"
        :options="options"
        :empty-label="
          field.key === 'PLAN_CHECK_COUNTRIES'
            ? '跟随注册国家'
            : field.key === 'PROXY_POOL_COUNTRIES'
              ? '未选择额外预热国家'
              : '未选择'
        "
        @change="
          (values) => (searchableSingleSelect ? emit('set', values[0] ?? '') : emit('setList', values))
        "
      />
      <select
        v-else-if="hasSelect"
        :id="id"
        :data-key="field.key"
        :value="selectValue"
        :aria-label="field.label"
        :aria-invalid="!!error"
        :aria-describedby="`${id}-help ${id}-error`"
        :disabled="options.length === 1 || options.every((item) => item.disabled)"
        @change="emit('set', ($event.target as HTMLSelectElement).value)"
      >
        <option
          v-for="option in options"
          :key="option.value"
          :value="option.value"
          :disabled="option.disabled"
          :title="option.reason"
        >
          {{ option.label }}{{ option.disabled && option.reason ? `（${option.reason}）` : '' }}
        </option>
      </select>
      <textarea
        v-else-if="field.type === 'list_str_multiline'"
        :id="id"
        :data-key="field.key"
        :value="list.join('\n')"
        :aria-label="field.label"
        :aria-invalid="!!error"
        :aria-describedby="`${id}-help ${id}-error`"
        :placeholder="field.secret ? '留空保留已有值' : '每行一条，可留空'"
        @input="emit('input', $event)"
      />
      <label v-else-if="field.type === 'bool'" class="config-vue-switch" :class="{ 'is-checked': !!value }">
        <input
          :id="id"
          :data-key="field.key"
          type="checkbox"
          role="switch"
          :checked="!!value"
          :aria-label="field.label"
          :aria-invalid="!!error"
          :aria-describedby="`${id}-help ${id}-error`"
          @input="emit('input', $event)"
        />
        <span class="config-vue-switch-text" aria-hidden="true">{{ value ? '已开启' : '已关闭' }}</span>
      </label>
      <input
        v-else
        :id="id"
        :data-key="field.key"
        :type="['int', 'float'].includes(field.type) ? 'number' : field.secret ? 'password' : 'text'"
        :value="value ?? ''"
        :min="field.range?.min ?? field.min"
        :max="field.range?.max ?? field.max"
        :step="field.type === 'int' ? '1' : field.type === 'float' ? '0.1' : undefined"
        :placeholder="field.secret ? '留空保留已有值' : '可留空'"
        autocomplete="off"
        :aria-label="field.label"
        :aria-invalid="!!error"
        :aria-describedby="`${id}-help ${id}-error`"
        @input="emit('input', $event)"
        @change="emit('normalizeText', $event)"
      />
      <button
        v-if="field.secret"
        type="button"
        class="config-vue-secret-clear"
        :aria-label="`明确清除${field.label}`"
        @click="emit('clearSecret')"
      >
        清除
      </button>
    </fieldset>

    <p v-if="accountCodex" class="hint">
      注册和账号补全共用同一套 Codex OAuth 执行方式，请到注册主链路修改。
    </p>
    <p v-if="field.reason" class="hint" role="status">{{ field.reason }}</p>
    <p v-if="error" :id="`${id}-error`" class="config-vue-error" role="alert">{{ error }}</p>
    <ConfigFieldActions
      v-if="actions && fieldActionKeys.includes(field.key)"
      :actions="actions"
      :field-key="field.key"
    />
    <button
      v-if="actions && field.group === '并发控制' && field.key !== 'GLOBAL_TASK_WORKERS'"
      type="button"
      class="config-vue-locate-btn"
      @click="emit('locateConcurrencyTasks')"
    >
      定位任务
    </button>
  </div>
</template>
