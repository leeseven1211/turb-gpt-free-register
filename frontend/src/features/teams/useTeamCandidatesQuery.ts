import {computed,ref} from 'vue';
import {TeamApiError} from '../../api/teams';
import type {TeamCandidateDTO,TeamCandidatesQuery} from './contracts';
import {isAbortError,type TeamCandidatePickerProps} from './teamCandidatePickerState';

export function useTeamCandidatesQuery(props:TeamCandidatePickerProps){
  const searchQuery = ref('');
  const scopeUnassignedOnly = ref(true);
  const filterHasToken = ref(false);
  const filterHasPassword = ref(false);
  const filterTotpEnabled = ref(false);
  const filterIncludeArchived = ref(false);

  const page = ref(1);
  const pageSize = 20;
  const total = ref(0);
  const loading = ref(false);
  const loadError = ref('');
  const items = ref<TeamCandidateDTO[]>([]);

  let loadController: AbortController | null = null;
  let searchTimer: number | null = null;

  const isActiveDialog = computed(() => props.open && props.visible);
  const totalPages = computed(() => Math.max(1, Math.ceil(total.value / pageSize)));

  function buildCandidatesQuery(): TeamCandidatesQuery {
    return {
      page: page.value,
      page_size: pageSize,
      ...(searchQuery.value.trim() ? { q: searchQuery.value.trim() } : {}),
      scope: scopeUnassignedOnly.value ? 'unassigned' : 'all',
      archived: filterIncludeArchived.value ? 'all' : '0',
      ...(filterHasToken.value ? { has_access_token: 'true' } : {}),
      ...(filterHasPassword.value ? { has_password: 'true' } : {}),
      ...(filterTotpEnabled.value ? { totp_enabled: 'true' } : {}),
    };
  }

  async function fetchCandidates() {
    if (!isActiveDialog.value || !props.team) return;
    if (loadController) loadController.abort();
    const controller = new AbortController();
    loadController = controller;
    loading.value = true;
    loadError.value = '';

    try {
      const res = await props.api.listCandidates(
        props.team.id,
        buildCandidatesQuery(),
        controller.signal,
      );
      if (controller.signal.aborted || !isActiveDialog.value) return;
      items.value = res.items;
      total.value = res.total;
    } catch (err) {
      if (isAbortError(err) || controller.signal.aborted) return;
      loadError.value =
        err instanceof TeamApiError
          ? err.message
          : err instanceof Error
            ? err.message
            : '加载候选账号失败';
    } finally {
      if (loadController === controller) {
        loadController = null;
        loading.value = false;
      }
    }
  }

  function triggerFilterReload() {
    page.value = 1;
    void fetchCandidates();
  }

  function scheduleSearch() {
    if (searchTimer !== null) window.clearTimeout(searchTimer);
    searchTimer = window.setTimeout(() => {
      searchTimer = null;
      triggerFilterReload();
    }, 260);
  }

  function clearSearch() {
    searchQuery.value = '';
    triggerFilterReload();
  }

  function goPage(nextPage: number) {
    if (nextPage < 1 || nextPage > totalPages.value || loading.value) return;
    page.value = nextPage;
    void fetchCandidates();
  }

  function abortCandidates() {
    if (searchTimer !== null) {
      window.clearTimeout(searchTimer);
      searchTimer = null;
    }
    if (loadController) {
      loadController.abort();
      loadController = null;
    }
  }
  return {searchQuery,scopeUnassignedOnly,filterHasToken,filterHasPassword,filterTotpEnabled,
    filterIncludeArchived,page,pageSize,total,loading,loadError,items,isActiveDialog,totalPages,
    buildCandidatesQuery,fetchCandidates,triggerFilterReload,scheduleSearch,clearSearch,goPage,abortCandidates};
}
