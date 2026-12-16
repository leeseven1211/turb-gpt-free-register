import { computed, ref } from 'vue';
import type { TeamsApi } from '../../api/teams';
import type { TeamJoinReceiptPage } from '../../api/teams/joinReceiptRead';
import type {
  AccountsJoinRequestPayload,
  JoinPreviewResponse,
  JoinRequestDTO,
  JoinRequestItemDTO,
  TeamDTO,
} from './contracts';
import { teamExecutionLabel, type BadgeTone } from './statusLabels';

const DEFAULT_RECEIPT_PAGE_SIZE = 20;

export interface TeamJoinProps {
  open: boolean;
  api: TeamsApi;
  initialTeam?: TeamDTO | null;
  target: AccountsJoinRequestPayload | null;
  visible: boolean;
  formatDateTime: (v: string | null | undefined) => string;
}

export interface TeamJoinEmit {
  (event: 'close'): void;
  (event: 'submitted', receipt: JoinRequestDTO, teamId: string): void;
  (event: 'openTask', taskId: string, runId?: string | null): void;
  (event: 'openTeamDetail', teamId: string): void;
  (event: 'teamUpdated', team: TeamDTO): void;
  (event: 'notify', message: string): void;
}

export function isAbortError(err: unknown): boolean {
  return err instanceof DOMException && err.name === 'AbortError';
}

export function receiptOutcomeBadge(status: JoinRequestItemDTO['acceptance_status']): {
  label: string;
  tone: BadgeTone;
} {
  if (status === 'pending') return { label: '待处理', tone: 'neutral' };
  if (status === 'accepted') return { label: '已受理', tone: 'success' };
  if (status === 'reused') return { label: '复用进行中', tone: 'active' };
  if (status === 'failed') return { label: '受理失败', tone: 'danger' };
  return { label: '已跳过', tone: 'warning' };
}

export function receiptStatusLabel(status: JoinRequestDTO['status']): string {
  return status === 'preparing' ? '正在准备' : teamExecutionLabel(status);
}

export function createTeamJoinState(props: TeamJoinProps) {
  const stage = ref<'preview' | 'receipt'>('preview');
  const availableTeams = ref<TeamDTO[]>([]);
  const teamsLoading = ref(false);
  const teamsError = ref('');
  const selectedTeamId = ref<string>('');
  const selectedTeam = ref<TeamDTO | null>(null);
  const preview = ref<JoinPreviewResponse | null>(null);
  const previewLoading = ref(false);
  const previewError = ref('');
  const inlineLimitInput = ref('');
  const savingLimit = ref(false);
  const limitError = ref('');
  const submitting = ref(false);
  const submitError = ref('');
  const submitNotice = ref('');
  const receipt = ref<JoinRequestDTO | null>(null);
  const receiptItems = ref<TeamJoinReceiptPage | null>(null);
  const receiptLoading = ref(false);
  const receiptError = ref('');
  const dialogEpoch = { value: 0 };

  const isActiveDialog = computed(() => props.open && props.visible);

  const needsTeamPicker = computed(() => !props.initialTeam);

  const effectiveTeamId = computed(
    () => selectedTeam.value?.id || selectedTeamId.value || props.target?.targetTeamId || '',
  );

  const eligibleJoinCount = computed(() => preview.value?.counts.eligible_count ?? 0);

  const canConfirmJoin = computed(() => {
    if (
      submitting.value ||
      savingLimit.value ||
      previewLoading.value ||
      !selectedTeam.value ||
      !preview.value
    ) {
      return false;
    }
    return preview.value.capacity.can_submit && eligibleJoinCount.value > 0;
  });

  const meterOccupiedPercent = computed(() => {
    const cap = preview.value?.capacity;
    if (!cap || cap.effective_limit === null || cap.effective_limit <= 0 || cap.occupied_count === null) {
      return 0;
    }
    return Math.min(100, Math.max(0, Math.round((cap.occupied_count / cap.effective_limit) * 100)));
  });

  const meterAddedPercent = computed(() => {
    const cap = preview.value?.capacity;
    if (!cap || cap.effective_limit === null || cap.effective_limit <= 0) return 0;
    const pct = Math.round(((cap.additional_required ?? 0) / cap.effective_limit) * 100);
    return Math.min(Math.max(0, 100 - meterOccupiedPercent.value), Math.max(0, pct));
  });

  const remainingAfterSubmit = computed(() => {
    const cap = preview.value?.capacity;
    if (!cap || cap.available_count === null || cap.additional_required === null) return null;
    return Math.max(0, cap.available_count - cap.additional_required);
  });

  const needsCapacityWait = computed(() => {
    const cap = preview.value?.capacity;
    const occupied = cap?.occupied_count;
    const limit = cap?.effective_limit;
    const additional = cap?.additional_required;
    return (
      typeof occupied === 'number' &&
      Number.isFinite(occupied) &&
      typeof limit === 'number' &&
      Number.isFinite(limit) &&
      typeof additional === 'number' &&
      Number.isFinite(additional) &&
      additional > 0 &&
      occupied + additional > limit
    );
  });

  const meterToneClass = computed(() => {
    const cap = preview.value?.capacity;
    if (!cap) return '';
    if (
      cap.blocking_reason_code === 'team_limit_required' ||
      (cap.available_count !== null && cap.available_count <= 1)
    )
      return 'is-warn';
    return '';
  });

  const receiptPage = computed(() => receiptItems.value?.page ?? 1);

  const receiptPageSize = computed(() => receiptItems.value?.pageSize ?? DEFAULT_RECEIPT_PAGE_SIZE);

  const receiptTotalPages = computed(() =>
    Math.max(
      1,
      Math.ceil(
        (receiptItems.value?.total ?? receipt.value?.counts.unique_count ?? 0) / receiptPageSize.value,
      ),
    ),
  );

  return {
    stage,
    availableTeams,
    teamsLoading,
    teamsError,
    selectedTeamId,
    selectedTeam,
    preview,
    previewLoading,
    previewError,
    inlineLimitInput,
    savingLimit,
    limitError,
    submitting,
    submitError,
    submitNotice,
    receipt,
    receiptItems,
    receiptLoading,
    receiptError,
    isActiveDialog,
    needsTeamPicker,
    effectiveTeamId,
    eligibleJoinCount,
    canConfirmJoin,
    meterOccupiedPercent,
    meterAddedPercent,
    remainingAfterSubmit,
    needsCapacityWait,
    meterToneClass,
    receiptPage,
    receiptPageSize,
    receiptTotalPages,
    dialogEpoch,
  };
}

export type TeamJoinState = ReturnType<typeof createTeamJoinState>;
