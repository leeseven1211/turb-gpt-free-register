<script setup lang="ts">
import type { BindingProbeDTO, BindingProbeWorkspaceDTO } from './contracts';

defineProps<{
  probe: BindingProbeDTO | null;
  selectedWorkspaceId: string;
  isProbeExpired: boolean;
  submitting: boolean;
  isWorkspaceSelectable: (workspace: BindingProbeWorkspaceDTO) => boolean;
  formatWorkspaceSeats: (seats: number | null | undefined) => string;
  workspaceDisabledReason: (workspace: BindingProbeWorkspaceDTO) => string;
  teamRoleLabel: (role?: string | null) => string;
  teamRoleTone: (role?: string | null) => string;
}>();

const emit = defineEmits<{
  selectWorkspace: [workspace: BindingProbeWorkspaceDTO];
}>();
</script>

<template>
  <!-- 第 3 步：单选工作区列表 -->
  <section v-if="probe && probe.status === 'success'" class="tm-field">
    <div style="display: flex; align-items: center; justify-content: space-between; gap: 8px">
      <span class="tm-field__label">3. 选择目标工作区（单选确认）</span>
      <span class="tm-field__hint">
        核验账号：{{ probe.manager_account.email || `#${probe.manager_account.id}` }}
      </span>
    </div>

    <div v-if="!probe.workspaces.length" class="tm-banner tm-banner--warning">
      <div class="tm-banner__copy">未在该账号下发现任何工作区。</div>
    </div>

    <div v-else class="tm-workspace-list">
      <div
        v-for="ws in probe.workspaces"
        :key="ws.workspace_id"
        class="tm-workspace-option"
        :class="{
          'is-selected': selectedWorkspaceId === ws.workspace_id,
          'is-disabled': !isWorkspaceSelectable(ws) || isProbeExpired,
        }"
        role="radio"
        :aria-checked="selectedWorkspaceId === ws.workspace_id"
        :aria-disabled="!isWorkspaceSelectable(ws) || isProbeExpired"
        @click="emit('selectWorkspace', ws)"
      >
        <div style="display: flex; align-items: flex-start; gap: 10px; min-width: 0; flex: 1">
          <input
            type="radio"
            name="tm_probe_workspace"
            :checked="selectedWorkspaceId === ws.workspace_id"
            :disabled="!isWorkspaceSelectable(ws) || isProbeExpired || submitting"
            style="margin-top: 3px"
            @change="emit('selectWorkspace', ws)"
          />
          <div class="tm-cell-stack" style="min-width: 0; flex: 1">
            <div class="tm-cell-primary" style="flex-wrap: wrap">
              <span>{{ ws.name || ws.workspace_id }}</span>
              <span class="tm-mono" style="color: var(--ui-color-text-muted)">{{ ws.workspace_id }}</span>
              <span class="tm-plan-tag">{{
                ws.workspace_type === 'team'
                  ? 'Team'
                  : ws.workspace_type === 'personal'
                    ? '个人空间'
                    : '类型待确认'
              }}</span>
              <span class="tm-badge" :class="`tm-badge--${teamRoleTone(ws.role)}`">
                {{ teamRoleLabel(ws.role) }}
              </span>
              <span
                class="tm-badge"
                :class="
                  ws.can_manage === true
                    ? 'tm-badge--success'
                    : ws.can_manage === false
                      ? 'tm-badge--danger'
                      : 'tm-badge--neutral'
                "
              >
                {{
                  ws.can_manage === true ? '可管理' : ws.can_manage === false ? '无管理权限' : '权限待确认'
                }}
              </span>
            </div>
            <div class="tm-cell-sub" style="display: flex; align-items: center; gap: 10px; flex-wrap: wrap">
              <span>{{ formatWorkspaceSeats(ws.purchased_seats) }}</span>
            </div>
            <div v-if="!isWorkspaceSelectable(ws)" class="tm-cell-sub is-danger">
              不可选原因：{{ workspaceDisabledReason(ws) }}
            </div>
          </div>
        </div>
      </div>
    </div>
  </section>
</template>
