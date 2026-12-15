import { computed, reactive, ref, type Ref } from 'vue';
import type { TeamCandidateDTO, TeamDecimalId } from './contracts';

export function useTeamCandidateSelection(items: Ref<TeamCandidateDTO[]>) {
  const selectedIds = ref<TeamDecimalId[]>([]);
  const expectedEmails = reactive<Record<string, string>>({});

  const selectedSet = computed(() => new Set(selectedIds.value));
  const selectableOnPage = computed(() => items.value.filter((row) => !row.disabled));
  const allPageSelectableChecked = computed(
    () =>
      selectableOnPage.value.length > 0 &&
      selectableOnPage.value.every((row) => selectedSet.value.has(row.account.id)),
  );

  function clearSelection() {
    selectedIds.value = [];
    for (const key of Object.keys(expectedEmails)) {
      delete expectedEmails[key];
    }
  }

  function addSelection(accountId: TeamDecimalId, email: string | null) {
    if (!selectedSet.value.has(accountId)) {
      selectedIds.value = [...selectedIds.value, accountId];
    }
    if (email && !Object.hasOwn(expectedEmails, accountId)) {
      expectedEmails[accountId] = email;
    }
  }

  function removeSelection(accountId: TeamDecimalId) {
    if (selectedSet.value.has(accountId)) {
      selectedIds.value = selectedIds.value.filter((id) => id !== accountId);
    }
    delete expectedEmails[accountId];
  }

  function toggleCandidate(accountId: TeamDecimalId, email: string | null, selectable: boolean) {
    if (!selectable) return;
    if (selectedSet.value.has(accountId)) {
      removeSelection(accountId);
    } else {
      addSelection(accountId, email);
    }
  }

  function toggleSelectAllPage() {
    if (allPageSelectableChecked.value) {
      const pageIdSet = new Set(selectableOnPage.value.map((r) => r.account.id));
      selectedIds.value = selectedIds.value.filter((id) => !pageIdSet.has(id));
      for (const id of pageIdSet) delete expectedEmails[id];
    } else {
      for (const row of selectableOnPage.value) {
        addSelection(row.account.id, row.account.email);
      }
    }
  }

  return {
    selectedIds,
    expectedEmails,
    selectedSet,
    selectableOnPage,
    allPageSelectableChecked,
    clearSelection,
    addSelection,
    removeSelection,
    toggleCandidate,
    toggleSelectAllPage,
  };
}
