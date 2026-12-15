<script setup lang="ts">
import type { ConfigActions } from './configActions';
import ConfigField from './ConfigField.vue';
import ConfigActionTools from './ConfigActionTools.vue';
import {
  useConfigSettingsPresentation,
  type ConfigSettingsPresentationInput,
} from './useConfigSettingsPresentation';

const props = defineProps<
  ConfigSettingsPresentationInput & {
    actions: ConfigActions;
    active: boolean;
    isSearching: boolean;
  }
>();

const { proxyAdvanced, proxyPrimaryParts, proxyAdvancedParts, groupSections, tool, poolRules } =
  useConfigSettingsPresentation(props);
</script>

<template>
  <section class="config-vue-editor" :data-config-section="current.domain">
    <div
      v-if="current.domain === '代理与网络' && current.section === '任务用池'"
      class="config-vue-table-card"
    >
      <table class="config-vue-pool-rules">
        <caption>
          任务用池规则
        </caption>
        <thead>
          <tr>
            <th>任务</th>
            <th>国家需求</th>
            <th>领取规则</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="row in poolRules" :key="row[0]">
            <td v-for="cell in row" :key="cell">{{ cell }}</td>
          </tr>
        </tbody>
      </table>
    </div>

    <template v-if="current.domain === '代理与网络' && current.section === '代理来源'">
      <div v-if="proxyPrimaryParts.switches.length" class="config-vue-subblock config-vue-subblock--switches">
        <div class="config-vue-switch-grid">
          <ConfigField
            v-for="field in proxyPrimaryParts.switches"
            :key="field.key"
            :owner="owner"
            :field="field"
            :actions="actions"
          />
        </div>
      </div>

      <div v-if="proxyPrimaryParts.inputs.length" class="config-vue-subblock config-vue-subblock--inputs">
        <div class="config-vue-input-card">
          <ConfigField
            v-for="field in proxyPrimaryParts.inputs"
            :key="field.key"
            :owner="owner"
            :field="field"
            :actions="actions"
          />
        </div>
      </div>

      <details v-if="proxyAdvanced.length" class="config-vue-source-advanced" :open="isSearching">
        <summary>高级提取与检测参数</summary>
        <div class="config-vue-advanced-body">
          <div
            v-if="proxyAdvancedParts.switches.length"
            class="config-vue-subblock config-vue-subblock--switches"
          >
            <div class="config-vue-switch-grid">
              <ConfigField
                v-for="field in proxyAdvancedParts.switches"
                :key="field.key"
                :owner="owner"
                :field="field"
                :actions="actions"
              />
            </div>
          </div>

          <div
            v-if="proxyAdvancedParts.inputs.length"
            class="config-vue-subblock config-vue-subblock--inputs"
          >
            <div class="config-vue-input-card">
              <ConfigField
                v-for="field in proxyAdvancedParts.inputs"
                :key="field.key"
                :owner="owner"
                :field="field"
                :actions="actions"
              />
            </div>
          </div>
        </div>
      </details>
    </template>

    <template v-else>
      <div v-for="group in groupSections" :key="group.title" class="config-vue-setting-group">
        <h3 v-if="group.title">{{ group.title }}</h3>

        <div v-if="group.switches.length" class="config-vue-subblock config-vue-subblock--switches">
          <div class="config-vue-switch-grid">
            <ConfigField
              v-for="field in group.switches"
              :key="field.key"
              :owner="owner"
              :field="field"
              :actions="actions"
              :legacy="group.legacy"
            />
          </div>
        </div>

        <div v-if="group.inputs.length" class="config-vue-subblock config-vue-subblock--inputs">
          <div class="config-vue-input-card">
            <ConfigField
              v-for="field in group.inputs"
              :key="field.key"
              :owner="owner"
              :field="field"
              :actions="actions"
              :legacy="group.legacy"
            />
          </div>
        </div>
      </div>
    </template>

    <p
      v-if="current.domain === '邮箱 / OTP' && current.section === 'iCloud 隐藏邮箱'"
      class="hint config-vue-section-note"
    >
      隐藏邮箱的创建、状态与管理请在邮箱服务（Email Butler）中完成。本页只维护已导入与历史邮箱的固定收件连接。
    </p>
    <p v-if="current.domain === '注册调试'" class="hint config-vue-section-note">
      “调试模式”仍是单个注册批次的现场保留开关，本页只控制失败诊断、保留时长和抓包预算。
    </p>

    <ConfigActionTools
      v-if="tool"
      :key="tool"
      :owner="owner"
      :actions="actions"
      :tool="tool"
      :active="active"
    />
  </section>
</template>
