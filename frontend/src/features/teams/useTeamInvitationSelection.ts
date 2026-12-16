import { computed, ref, type Ref } from 'vue';
import type { TeamDecimalId, TeamInvitationDTO } from './contracts';
import { isInviteOnlyInvitation } from './statusLabels';

export function useTeamInvitationSelection(items: Ref<TeamInvitationDTO[]>) {
  const selectedIds = ref<Set<TeamDecimalId>>(new Set());
  const selectedInviteOnlyIds = ref<Set<TeamDecimalId>>(new Set());
  const pageSelected = computed(
    () => items.value.length > 0 && items.value.every((row) => selectedIds.value.has(row.id)),
  );
  const pageIndeterminate = computed(
    () => !pageSelected.value && items.value.some((row) => selectedIds.value.has(row.id)),
  );
  const showBulkContinue = computed(() =>
    selectedIds.value.size
      ? selectedInviteOnlyIds.value.size === 0
      : items.value.some((row) => !isInviteOnlyInvitation(row)),
  );
  const bulkRetryLabel = computed(() => {
    const count = selectedIds.value.size;
    const inviteOnlyCount = selectedInviteOnlyIds.value.size;
    if (count && inviteOnlyCount) return inviteOnlyCount === count ? '批量重试发送' : '批量重试处理';
    if (!count && items.value.length && items.value.every(isInviteOnlyInvitation)) return '批量重试发送';
    return '批量重跑';
  });

  function toggleSelectAllPage(checked: boolean): void {
    const next = new Set(selectedIds.value);
    const inviteOnlyNext = new Set(selectedInviteOnlyIds.value);
    for (const row of items.value) {
      if (checked) {
        next.add(row.id);
        if (isInviteOnlyInvitation(row)) inviteOnlyNext.add(row.id);
      } else {
        next.delete(row.id);
        inviteOnlyNext.delete(row.id);
      }
    }
    selectedIds.value = next;
    selectedInviteOnlyIds.value = inviteOnlyNext;
  }

  function toggleSelectRow(row: TeamInvitationDTO, checked: boolean): void {
    const next = new Set(selectedIds.value);
    const inviteOnlyNext = new Set(selectedInviteOnlyIds.value);
    if (checked) {
      next.add(row.id);
      if (isInviteOnlyInvitation(row)) inviteOnlyNext.add(row.id);
    } else {
      next.delete(row.id);
      inviteOnlyNext.delete(row.id);
    }
    selectedIds.value = next;
    selectedInviteOnlyIds.value = inviteOnlyNext;
  }

  function clearSelection(): void {
    selectedIds.value = new Set();
    selectedInviteOnlyIds.value = new Set();
  }

  return {
    selectedIds,
    selectedInviteOnlyIds,
    pageSelected,
    pageIndeterminate,
    showBulkContinue,
    bulkRetryLabel,
    toggleSelectAllPage,
    toggleSelectRow,
    clearSelection,
  };
}
