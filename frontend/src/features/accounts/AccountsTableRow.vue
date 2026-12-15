<script setup lang="ts">
import { PopoverContent, PopoverPortal, PopoverRoot, PopoverTrigger } from 'reka-ui';
import ListCell from '../../components/ListCell.vue';
import AccountEmailCopyButton from './AccountEmailCopyButton.vue';
import AccountPasswordCell from './AccountPasswordCell.vue';
import AccountRowMenu from './AccountRowMenu.vue';
import AccountTableCell from './AccountTableCell.vue';
import {
  teamMembershipText,
  teamMembershipTitle,
  type AccountRenderedRowEntry,
} from './accountTableFormatters';
import type { AccountPresentation, AccountRenderRow, AccountTableColumn } from './presentation';

defineProps<{
  entry: AccountRenderedRowEntry;
  selected: boolean;
  stale: boolean;
  visible: boolean;
  menuOpen: boolean;
  bodyColumns: readonly AccountTableColumn[];
  presentation: AccountPresentation;
  isRowActionPending?: (action: string, id: string) => boolean;
}>();

const emit = defineEmits<{
  select: [string, boolean];
  rowClick: [MouseEvent, AccountRenderRow];
  'update:menuOpen': [boolean];
}>();
</script>
<template>
  <tr
    :data-account-row="entry.id"
    :class="{ 'ac-row-selected': selected }"
    @click="emit('rowClick', $event, entry.row)"
  >
    <td class="col-check">
      <input
        type="checkbox"
        class="account-row-check"
        :data-account-id="entry.id"
        :aria-label="`选择账号 ${entry.row.email || entry.id}`"
        :checked="selected"
        :disabled="stale"
        @change="emit('select', entry.id, ($event.target as HTMLInputElement).checked)"
      />
    </td>
    <td class="col-id"><ListCell :text="`#${entry.id}`" /></td>
    <td class="col-email">
      <div class="account-email-line">
        <button
          type="button"
          class="acc-v2-email-link"
          :disabled="stale"
          :data-account-detail-id="entry.id"
          title="查看账号详情"
        >
          <span class="acc-mobile-dot" :class="`is-${entry.tone}`" aria-hidden="true"></span>
          <span class="acc-v2-email">{{ entry.row.email }}</span>
        </button>
        <AccountEmailCopyButton :email="entry.row.email" :disabled="stale || !visible" />
        <span v-if="entry.row.archived" class="pill status-used" title="该账号已归档">归档</span>
      </div>
      <div class="acc-v2-sub account-cell-line account-cell-line--sub account-email-meta">
        <span v-if="!entry.row.team_memberships?.length" class="account-email-name">{{
          entry.row.user_name || '-'
        }}</span
        ><span
          v-if="entry.invalidBadge"
          class="pill status-failed account-email-invalid-badge"
          :title="entry.invalidBadge.title"
          >{{ entry.invalidBadge.label }}</span
        ><span v-if="entry.row.team_memberships?.length" class="acc-team-membership-badges"
          ><span
            v-if="entry.row.team_memberships.length > 1"
            class="acc-team-pill acc-team-pill--conflict"
            title="该账号在本地同时关联了多个 Team 工作区"
            >归属冲突</span
          ><span
            v-for="m in entry.row.team_memberships"
            :key="String(m.team_id)"
            class="acc-team-pill"
            :title="teamMembershipTitle(m)"
            >{{ teamMembershipText(m) }}</span
          ></span
        >
      </div>
      <div class="acc-mobile-meta">{{ entry.mobile }}</div>
    </td>
    <td class="col-source">
      <ListCell
        :text="
          entry.row.email_source === 'manual_import'
            ? presentation.facetLabel('source', 'manual_import')
            : entry.row.email_source || '-'
        "
      />
    </td>
    <td class="col-registration-driver">
      <ListCell :text="presentation.registrationDriverLabel(entry.row.registration_driver)" />
    </td>
    <td v-for="column in bodyColumns" :key="column.key" :class="column.className" :data-label="column.label">
      <AccountPasswordCell
        v-if="column.cell === 'password'"
        :row="entry.row"
        :remote="presentation.passwordAuthDisplay(entry.row)"
        :disabled="
          stale || !visible || isRowActionPending?.('account-copy-secret:account_password', entry.id) === true
        "
      />
      <AccountTableCell
        v-else-if="column.cell"
        :cell="entry.cells[column.cell]"
        :stale="stale"
      />
    </td>
    <td class="col-actions">
      <div class="account-cell-lines acc-v2-actions">
        <button type="button" class="acc-v2-detail" :disabled="stale" :data-account-detail-id="entry.id">
          详情
        </button>
        <PopoverRoot :open="menuOpen" :modal="false" @update:open="emit('update:menuOpen', $event)"
          ><PopoverTrigger as-child
            ><button type="button" class="acc-v2-more-btn" :disabled="stale" aria-label="更多账号操作">
              更多
            </button></PopoverTrigger
          ><PopoverPortal
            ><PopoverContent
              class="ac-row-menu accounts-table-v2"
              :data-account-menu="entry.id"
              side="bottom"
              align="end"
              :side-offset="4"
              :collision-padding="8"
              @open-auto-focus.prevent
              ><div
                class="acc-v2-more-menu ac-menu-content"
                @click="emit('rowClick', $event, entry.row)"
              >
                <AccountRowMenu :menu="entry.menu" :stale="stale" />
              </div></PopoverContent></PopoverPortal
        ></PopoverRoot>
      </div>
    </td>
  </tr>
</template>
