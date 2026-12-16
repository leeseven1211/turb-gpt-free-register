<script setup lang="ts">
import { computed, onBeforeUnmount, ref, watch } from 'vue';
import type { TeamsApi } from '../../api/teams';
import { useNativeDialog } from '../../shared/useNativeDialog';
import type { TeamDTO, TeamDecimalId } from './contracts';
import { teamDisplayName } from './statusLabels';

const props = defineProps<{ api: TeamsApi; team: TeamDTO | null; open: boolean; visible: boolean }>();
const emit = defineEmits<{ close: []; deleted: [teamId: TeamDecimalId]; conflict: [] }>();
const dialogRef = ref<HTMLDialogElement>();
const active = computed(() => props.open && props.visible);
useNativeDialog(
  dialogRef,
  () => active.value,
  () => props.visible,
);
const submitting = ref(false),
  errorMessage = ref(''),
  hasConflict = ref(false);
let session = 0,
  controller: AbortController | null = null;
function invalidate() {
  session += 1;
  controller?.abort();
  controller = null;
  submitting.value = false;
  errorMessage.value = '';
  hasConflict.value = false;
}
watch([() => props.open, () => props.team?.id, () => props.visible], invalidate, { flush: 'sync' });
onBeforeUnmount(invalidate);
function close() {
  if (submitting.value) return;
  invalidate();
  emit('close');
}
async function submit() {
  const team = props.team;
  if (!active.value || !team || submitting.value || hasConflict.value) return;
  const currentSession = session,
    requestController = new AbortController();
  controller = requestController;
  submitting.value = true;
  errorMessage.value = '';
  const current = () =>
    session === currentSession &&
    active.value &&
    props.team?.id === team.id &&
    !requestController.signal.aborted;
  try {
    await props.api.deleteTeam(team.id, { expected_revision: team.revision }, requestController.signal);
    if (!current()) return;
    emit('deleted', team.id);
    emit('close');
  } catch (error) {
    if (!current()) return;
    errorMessage.value = error instanceof Error ? error.message : '删除工作区失败，请重试';
    if (error && typeof error === 'object' && 'code' in error && error.code === 'revision_conflict') {
      hasConflict.value = true;
      emit('conflict');
    }
  } finally {
    if (current()) submitting.value = false;
    if (controller === requestController) controller = null;
  }
}
function backdrop(event: MouseEvent) {
  const dialog = dialogRef.value;
  if (!dialog || event.target !== dialog) return;
  const rect = dialog.getBoundingClientRect();
  if (
    (!rect.width && !rect.height) ||
    event.clientX < rect.left ||
    event.clientX > rect.right ||
    event.clientY < rect.top ||
    event.clientY > rect.bottom
  )
    close();
}
</script>

<template>
  <dialog
    ref="dialogRef"
    class="tm-dialog"
    aria-labelledby="teamDeleteTitle"
    aria-describedby="teamDeleteScope"
    :aria-busy="submitting"
    @cancel.prevent="close"
    @click="backdrop"
  >
    <div class="tm-dialog__head">
      <div>
        <h3 id="teamDeleteTitle" class="tm-dialog__title">删除工作区</h3>
        <p class="tm-dialog__desc">确认移除工作区的本地管理记录。</p>
      </div>
      <button
        type="button"
        class="tm-dialog__close"
        aria-label="关闭删除工作区弹窗"
        :disabled="submitting"
        @click="close"
      >
        ×
      </button>
    </div>
    <form class="tm-dialog__body" @submit.prevent="submit">
      <div v-if="team" class="tm-cell-stack">
        <strong>{{ teamDisplayName(team) }}</strong><span class="tm-field__hint tm-mono">{{
          team.workspace_id
        }}</span>
      </div>
      <div class="tm-banner tm-banner--warning">
        <div id="teamDeleteScope" class="tm-banner__copy">
          将删除本地工作区及成员、邀请和管理关联，保留账号和远端工作区。远端成员与邀请不受影响，后续可重新绑定。
        </div>
      </div>
      <div v-if="errorMessage" class="tm-banner tm-banner--danger" role="alert">
        <div class="tm-banner__copy">{{ errorMessage }}</div>
      </div>
      <div class="tm-dialog__foot" style="margin: 4px -22px -18px">
        <span class="tm-field__hint">已有任务历史保留</span>
        <div class="tm-dialog__foot-right">
          <button type="button" class="tm-btn" :disabled="submitting" @click="close">
            {{ hasConflict ? '关闭并刷新' : '取消' }}
          </button>
          <button type="submit" class="tm-btn tm-btn--danger" :disabled="submitting || !team || hasConflict">
            {{ submitting ? '删除中…' : '确认删除' }}
          </button>
        </div>
      </div>
    </form>
  </dialog>
</template>
