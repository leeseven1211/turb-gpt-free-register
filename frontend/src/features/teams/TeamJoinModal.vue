<script setup lang="ts">
import { ref } from 'vue';
import { useNativeDialog } from '../../shared/useNativeDialog';
import type { JoinRequestDTO, TeamDTO } from './contracts';
import { formatNullableCount, teamCapacityBasisLabel, teamExecutionTone, teamReasonLabel } from './statusLabels';
import { receiptOutcomeBadge, receiptStatusLabel, type TeamJoinProps } from './teamJoinState';
import { useTeamJoin } from './useTeamJoin';
import TeamJoinTeamPicker from './TeamJoinTeamPicker.vue';
import TeamJoinPreviewSummary from './TeamJoinPreviewSummary.vue';
import TeamJoinCapacityPanel from './TeamJoinCapacityPanel.vue';
import TeamJoinReceiptPanel from './TeamJoinReceiptPanel.vue';

const props = defineProps<TeamJoinProps>();
const emit = defineEmits<{
  close: [];
  submitted: [receipt: JoinRequestDTO, teamId: string];
  openTask: [taskId: string, runId?: string | null];
  openTeamDetail: [teamId: string];
  teamUpdated: [team: TeamDTO];
  notify: [message: string];
}>();

const dialogRef = ref<HTMLDialogElement>();
useNativeDialog(dialogRef, () => props.open && props.visible, () => props.visible);
const {
  stage, availableTeams, teamsLoading, teamsError, selectedTeamId, selectedTeam,
  preview, previewLoading, previewError, inlineLimitInput, savingLimit, limitError,
  submitting, submitError, submitNotice, receipt, receiptItems, receiptLoading, receiptError,
  needsTeamPicker, effectiveTeamId, canConfirmJoin, meterOccupiedPercent, meterAddedPercent,
  remainingAfterSubmit, needsCapacityWait, meterToneClass, receiptPage, receiptTotalPages,
  onTeamDropdownChange, selectAndLoadTeam, loadTeamOptions, runPreview,
  saveInlinePlannedLimit, confirmJoin, loadReceiptPage, requestClose,
} = useTeamJoin(props, emit);

function onBackdropClick(event: MouseEvent) {
  const dialog = dialogRef.value;
  if (!dialog || event.target !== dialog) return;
  const rect = dialog.getBoundingClientRect();
  if (rect.width === 0 && rect.height === 0) {
    requestClose();
    return;
  }
  if (
    event.clientX < rect.left ||
    event.clientX > rect.right ||
    event.clientY < rect.top ||
    event.clientY > rect.bottom
  ) {
    requestClose();
  }
}
</script>

<template>
  <dialog
    ref="dialogRef"
    class="tm-dialog tm-dialog--lg"
    aria-labelledby="teamJoinDialogTitle"
    :aria-busy="submitting || savingLimit || previewLoading || receiptLoading"
    @cancel.prevent="requestClose"
    @click="onBackdropClick"
  >
    <div class="tm-dialog__head">
      <div>
        <p class="tm-dialog__kicker">
          {{ stage === 'receipt' ? 'JOIN REQUEST RECEIPT' : 'TEAM JOIN PREVIEW' }}
        </p>
        <h3 id="teamJoinDialogTitle" class="tm-dialog__title">
          {{ stage === 'receipt' ? '加入请求受理回执' : '加入 Team 预览与席位确认' }}
          <template v-if="stage === 'receipt' && receipt">
            <span class="tm-mono">#{{ receipt.id }}</span>
            <span class="tm-badge" :class="`tm-badge--${teamExecutionTone(receipt.status)}`" role="status">
              {{ receiptStatusLabel(receipt.status) }}
            </span>
          </template>
        </h3>
        <p class="tm-dialog__desc">
          <template v-if="selectedTeam">
            目标工作区：<strong>{{ selectedTeam.display_name || selectedTeam.name || selectedTeam.workspace_id }}</strong>
            （<span class="tm-mono">{{ selectedTeam.workspace_id }}</span>）
          </template>
          <template v-else>
            请选择目标 Team，系统将执行纯本地名单去重与席位容量核算。
          </template>
        </p>
      </div>
      <button
        type="button"
        class="tm-dialog__close"
        aria-label="关闭加入确认弹窗"
        :disabled="submitting || savingLimit"
        @click="requestClose"
      >
        ×
      </button>
    </div>

    <!-- 阶段 A：预览与席位确认 -->
    <div v-if="stage === 'preview'" class="tm-dialog__body">
      <!-- 未预选 Team 时提供选择器 -->
      <TeamJoinTeamPicker
        :needs-team-picker="needsTeamPicker"
        :selected-team-id="selectedTeamId"
        :teams-loading="teamsLoading"
        :submitting="submitting"
        :saving-limit="savingLimit"
        :available-teams="availableTeams"
        :teams-error="teamsError"
        :format-nullable-count="formatNullableCount"
        @team-dropdown-change="onTeamDropdownChange"
        @retry="target?.targetTeamId ? selectAndLoadTeam(target.targetTeamId) : loadTeamOptions()"
      />

      <div v-if="previewLoading" class="tm-banner tm-banner--info" role="status">
        <div class="tm-banner__copy">正在执行本地名单分类与席位容量核算…</div>
      </div>

      <div v-if="previewError" class="tm-banner tm-banner--danger" role="alert">
        <div class="tm-banner__copy">{{ previewError }}</div>
        <button
          v-if="effectiveTeamId"
          type="button"
          class="tm-btn tm-btn--sm"
          @click="runPreview(effectiveTeamId)"
        >
          重新核算
        </button>
      </div>

      <template v-if="preview">
        <TeamJoinPreviewSummary
          :preview="preview"
          :format-date-time="formatDateTime"
        />

        <TeamJoinCapacityPanel
          :preview="preview"
          :meter-tone-class="meterToneClass"
          :meter-occupied-percent="meterOccupiedPercent"
          :meter-added-percent="meterAddedPercent"
          :remaining-after-submit="remainingAfterSubmit"
          :needs-capacity-wait="needsCapacityWait"
          :inline-limit-input="inlineLimitInput"
          :saving-limit="savingLimit"
          :limit-error="limitError"
          :format-nullable-count="formatNullableCount"
          :team-capacity-basis-label="teamCapacityBasisLabel"
          :team-reason-label="teamReasonLabel"
          @update:inline-limit-input="inlineLimitInput = $event"
          @save-inline-planned-limit="saveInlinePlannedLimit"
        />

      </template>

      <div v-if="submitNotice" class="tm-banner tm-banner--warning" role="status">
        <div class="tm-banner__copy">{{ submitNotice }}</div>
      </div>

      <div v-if="submitError" class="tm-banner tm-banner--danger" role="alert">
        <div class="tm-banner__copy">{{ submitError }}</div>
      </div>
    </div>

    <!-- 阶段 B：加入请求回执视图 -->
    <div v-else-if="receipt" class="tm-dialog__body">
      <TeamJoinReceiptPanel
        :receipt="receipt"
        :receipt-items="receiptItems"
        :receipt-loading="receiptLoading"
        :receipt-error="receiptError"
        :receipt-page="receiptPage"
        :receipt-total-pages="receiptTotalPages"
        :receipt-outcome-badge="receiptOutcomeBadge"
        :team-reason-label="teamReasonLabel"
        @load-receipt-page="loadReceiptPage"
        @open-task="(taskId, runId) => emit('openTask', taskId, runId)"
      />
    </div>

    <div class="tm-dialog__foot">
      <template v-if="stage === 'preview'">
        <span class="tm-field__hint">
          默认普通成员角色，自动接受指定工作区邀请并保留原个人空间
        </span>
        <div class="tm-dialog__foot-right">
          <button
            type="button"
            class="tm-btn"
            :disabled="submitting || savingLimit"
            @click="requestClose"
          >
            取消
          </button>
          <button
            type="button"
            class="tm-btn tm-btn--primary"
            :disabled="!canConfirmJoin"
            @click="confirmJoin"
          >
            {{ submitting ? '正在受理…' : '确认发起加入' }}
          </button>
        </div>
      </template>

      <template v-else>
        <span class="tm-field__hint">
          共请求 {{ receipt?.counts.requested_count ?? 0 }} 个目标账号
        </span>
        <div class="tm-dialog__foot-right">
          <button
            v-if="effectiveTeamId"
            type="button"
            class="tm-btn tm-btn--soft"
            @click="emit('openTeamDetail', effectiveTeamId)"
          >
            进入 Team 邀请列表追踪
          </button>
          <button
            type="button"
            class="tm-btn tm-btn--primary"
            @click="requestClose"
          >
            完成并关闭
          </button>
        </div>
      </template>
    </div>
  </dialog>
</template>
