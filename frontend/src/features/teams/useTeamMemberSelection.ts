import { computed, ref, type Ref } from 'vue';
import { canChangeTeamMemberRole, type TeamDecimalId, type TeamMemberDTO } from './contracts';

export function useTeamMemberSelection(items: Ref<TeamMemberDTO[]>) {
  const selectedIds = ref<Set<TeamDecimalId>>(new Set());
  const selectedMembers = computed(() => items.value.filter((member) => selectedIds.value.has(member.id)));
  const selectableMembers = computed(() => items.value.filter(canChangeTeamMemberRole));
  const pageSelected = computed(
    () =>
      selectableMembers.value.length > 0 &&
      selectableMembers.value.every((member) => selectedIds.value.has(member.id)),
  );
  const pageIndeterminate = computed(() => !pageSelected.value && selectedMembers.value.length > 0);

  function clearSelection(): void {
    selectedIds.value = new Set();
  }

  function toggleSelectAllPage(checked: boolean): void {
    selectedIds.value = new Set(checked ? selectableMembers.value.map((member) => member.id) : []);
  }

  function toggleSelectRow(member: TeamMemberDTO, checked: boolean): void {
    if (!canChangeTeamMemberRole(member)) return;
    const next = new Set(selectedIds.value);
    if (checked) next.add(member.id);
    else next.delete(member.id);
    selectedIds.value = next;
  }

  function retainSelectableMembers(): void {
    selectedIds.value = new Set(
      items.value
        .filter((member) => canChangeTeamMemberRole(member) && selectedIds.value.has(member.id))
        .map((member) => member.id),
    );
  }

  return {
    selectedIds,
    selectedMembers,
    selectableMembers,
    pageSelected,
    pageIndeterminate,
    clearSelection,
    toggleSelectAllPage,
    toggleSelectRow,
    retainSelectableMembers,
  };
}
