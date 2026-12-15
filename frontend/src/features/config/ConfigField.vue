<script setup lang="ts">
import ConfigFieldControl from './ConfigFieldControl.vue';
import ConfigFieldHelp from './ConfigFieldHelp.vue';
import { useConfigFieldValue, type ConfigFieldProps } from './configFieldValue';
import { useConfigFieldOptions } from './useConfigFieldOptions';

const props = defineProps<ConfigFieldProps>();
const fieldValue = useConfigFieldValue(props);
const {
  value,
  id,
  error,
  readonly,
  multi,
  composite,
  compositeActive,
  status,
  statusTone,
  accountCodex,
  isSwitch,
  setCompositeMode,
  set,
  input,
  normalizeText,
  setList,
} = fieldValue;
const {
  isCountry,
  list,
  selectValue,
  options,
  hasSelect,
  searchableSingleSelect,
  isCountryPicker,
  pickerDisabled,
} = useConfigFieldOptions(props, fieldValue);
</script>

<template>
  <div
    class="config-vue-field"
    :data-config-setting="field.key"
    :class="{
      'is-invalid': error,
      'is-dirty': owner.isDirty(field.key),
      'is-switch': isSwitch,
      'is-readonly': readonly || legacy || accountCodex,
      'is-secret': !!field.secret,
    }"
  >
    <div class="config-vue-field-copy">
      <div class="config-vue-field-name">
        <span class="config-vue-field-title">
          <label :for="id" :title="field.key">{{ field.label || field.key }}</label>
          <code v-if="field.label && field.label !== field.key" :title="field.key">{{ field.key }}</code>
        </span>
        <span v-if="status" class="config-vue-field-status" :class="statusTone" role="status">{{
          status
        }}</span>
      </div>
      <ConfigFieldHelp :field="field" :id="id" />
    </div>

    <ConfigFieldControl
      :owner="owner"
      :field="field"
      :id="id"
      :actions="actions"
      :legacy="legacy"
      :readonly="readonly"
      :value="value"
      :error="error"
      :account-codex="accountCodex"
      :composite="composite"
      :composite-active="compositeActive"
      :is-country="isCountry"
      :multi="multi"
      :searchable-single-select="searchableSingleSelect"
      :is-country-picker="isCountryPicker"
      :picker-disabled="pickerDisabled"
      :select-value="selectValue"
      :list="list"
      :options="options"
      :has-select="hasSelect"
      @set="set"
      @input="input"
      @normalize-text="normalizeText"
      @set-list="setList"
      @set-composite-mode="setCompositeMode"
      @set-composite="owner.setComposite(field.key, $event)"
      @clear-secret="owner.clearSecret(field.key)"
      @locate-concurrency-tasks="actions!.locateConcurrencyTasks(field.key)"
    />
  </div>
</template>
