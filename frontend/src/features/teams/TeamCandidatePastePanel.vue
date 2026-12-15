<script setup lang="ts">
import { computed } from 'vue';
import type { TeamDecimalId } from './contracts';
import { badgeFor, rowReasonText, type CandidateResolveSummary } from './teamCandidatePickerState';

const props = defineProps<{
  pasteText: string;
  resolving: boolean;
  resolveError: string;
  resolveSummary: CandidateResolveSummary | null;
  selectedSet: ReadonlySet<TeamDecimalId>;
}>();

const emit = defineEmits<{
  'update:pasteText': [value: string];
  resolve: [];
  toggleCandidate: [accountId: TeamDecimalId, email: string | null, selectable: boolean];
}>();

const pasteText = computed({
  get: () => props.pasteText,
  set: (value: string) => emit('update:pasteText', value),
});
</script>

<template>
  <!-- 批量粘贴邮箱或账号 ID 解析面板 -->
  <section
    style="
      padding: 12px 14px;
      border: 1px solid var(--ui-color-border);
      border-radius: 9px;
      background: var(--ui-color-surface-subtle);
      display: grid;
      gap: 10px;
    "
  >
    <div class="tm-field">
      <div style="display: flex; align-items: center; justify-content: space-between; gap: 8px">
        <span class="tm-field__label">粘贴多行或逗号分隔的邮箱 / 本地账号 ID</span>
        <span class="tm-field__hint">仅查询本地账号集合，不触发登录或远端请求</span>
      </div>
      <textarea
        v-model="pasteText"
        rows="3"
        placeholder="例如：&#10;user-a@example.com&#10;1024, 1025"
        :disabled="resolving"
      />
    </div>

    <div style="display: flex; align-items: center; justify-content: space-between; gap: 8px">
      <span v-if="resolveError" style="color: var(--ui-color-danger, #b91c1c); font-size: 12px">
        {{ resolveError }}
      </span>
      <span v-else class="tm-field__hint">系统将自动识别可选账号并勾选，列出未命中与同名冲突项</span>
      <button
        type="button"
        class="tm-btn tm-btn--soft tm-btn--sm"
        :disabled="resolving"
        @click="emit('resolve')"
      >
        {{ resolving ? '解析中…' : '解析并勾选' }}
      </button>
    </div>

    <div
      v-if="resolveSummary"
      style="
        display: grid;
        gap: 8px;
        padding-top: 8px;
        border-top: 1px solid var(--ui-color-border);
        font-size: 12px;
      "
    >
      <div style="display: flex; align-items: center; gap: 12px; flex-wrap: wrap">
        <span v-if="resolveSummary.matchedIneligible.length">
          不可选跳过：<strong>{{ resolveSummary.matchedIneligible.length }}</strong> 个
        </span>
        <span v-if="resolveSummary.notFound.length">
          未找到：<strong>{{ resolveSummary.notFound.length }}</strong> 项
        </span>
        <span v-if="resolveSummary.ambiguous.length">
          同名冲突：<strong>{{ resolveSummary.ambiguous.length }}</strong> 项
        </span>
      </div>

      <div
        v-if="resolveSummary.matchedIneligible.length"
        style="display: grid; gap: 3px; color: var(--ui-color-text-secondary)"
      >
        <strong>不可选明细：</strong>
        <div v-for="skip in resolveSummary.matchedIneligible" :key="`skip:${skip.account_id}`">
          {{ skip.email }} (#{{ skip.account_id }}) — {{ skip.reason }}
        </div>
      </div>

      <div v-if="resolveSummary.notFound.length" style="color: var(--ui-color-danger, #b91c1c)">
        未找到项：{{ resolveSummary.notFound.join('、') }}
      </div>

      <div v-if="resolveSummary.ambiguous.length" style="display: grid; gap: 6px">
        <strong>同名/多匹配冲突（请手工核对具体 #account_id 后勾选）：</strong>
        <div
          v-for="amb in resolveSummary.ambiguous"
          :key="amb.input"
          style="
            padding: 8px 10px;
            border: 1px solid var(--ui-color-border);
            border-radius: 7px;
            background: var(--ui-color-surface);
            display: grid;
            gap: 5px;
          "
        >
          <div>
            输入项：<span class="tm-mono">{{ amb.input }}</span>
          </div>
          <label
            v-for="cand in amb.candidates"
            :key="cand.account.id"
            style="display: flex; align-items: center; gap: 8px"
          >
            <input
              type="checkbox"
              :checked="selectedSet.has(cand.account.id)"
              :disabled="cand.disabled"
              @change="emit('toggleCandidate', cand.account.id, cand.account.email, !cand.disabled)"
            />
            <span>{{ cand.account.email }}</span>
            <span class="tm-mono">#{{ cand.account.id }}</span>
            <span v-if="cand.account.archived" class="tm-badge tm-badge--neutral">已归档</span>
            <span class="tm-badge" :class="`tm-badge--${badgeFor(cand.category).tone}`">
              {{ badgeFor(cand.category).label }}
            </span>
            <span v-if="cand.disabled && cand.reason_code" class="tm-field__hint">
              {{ rowReasonText(cand) }}
            </span>
          </label>
        </div>
      </div>
    </div>
  </section>
</template>
