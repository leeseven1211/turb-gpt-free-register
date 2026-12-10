<script setup lang="ts">
import type { TeamDTO, TeamsHostCallbacks } from './contracts';
import { teamEffectiveLimit, formatNullableCount, teamSyncLabel, teamSyncTone, type BadgeTone } from './statusLabels';
import type { formatSeatLimitDisplay } from './statusLabels';

defineProps<{
  team: TeamDTO;
  callbacks: TeamsHostCallbacks;
  seatDisplay: ReturnType<typeof formatSeatLimitDisplay> | null;
}>();

function badgeClass(tone: BadgeTone): string {
  return `tm-badge--${tone}`;
}
</script>

<template>
  <!-- 下半部分：4 个独立非相加指标砖块 + 右侧席位容量安全条 -->
  <div class="tm-facts-grid">
    <div class="tm-fact-tile">
      <div class="tm-fact-tile__label">
        <span>已确认成员</span>
      </div>
      <div class="tm-fact-tile__value" :class="{ 'is-null': team.confirmed_member_count === null }">
        {{ formatNullableCount(team.confirmed_member_count, '待同步') }}
      </div>
      <div class="tm-fact-tile__sub">远端已确认（含母号）</div>
    </div>

    <div class="tm-fact-tile">
      <div class="tm-fact-tile__label">
        <span>待接受邀请</span>
      </div>
      <div class="tm-fact-tile__value" :class="{ 'is-null': team.pending_invite_count === null }">
        {{ formatNullableCount(team.pending_invite_count, '待同步') }}
      </div>
      <div class="tm-fact-tile__sub">远端有效待接受</div>
    </div>

    <div class="tm-fact-tile">
      <div class="tm-fact-tile__label">
        <span>本系统处理中</span>
      </div>
      <div class="tm-fact-tile__value">
        {{ formatNullableCount(team.processing_count, '—') }}
      </div>
      <div class="tm-fact-tile__sub">独立计数，勿直接相加</div>
    </div>

    <div class="tm-fact-tile">
      <div class="tm-fact-tile__label">
        <span>同步状态</span>
      </div>
      <div class="tm-fact-tile__value">
        <span class="tm-badge" :class="badgeClass(teamSyncTone(team.last_sync_status))">
          <span
            v-if="team.last_sync_status === 'queued' || team.last_sync_status === 'running'"
            class="tm-badge__dot"
          ></span>
          {{ teamSyncLabel(team.last_sync_status) }}
        </span>
      </div>
      <div class="tm-fact-tile__sub">
        {{ team.last_synced_at ? callbacks.formatDateTime(team.last_synced_at) : '待同步' }}
      </div>
    </div>

    <div class="tm-seat-meter">
      <div class="tm-seat-meter__head">
        <span class="tm-seat-meter__title">席位与本地上限</span>
        <span v-if="seatDisplay" class="tm-badge" :class="badgeClass(seatDisplay.tone)">
          加入前核算容量
        </span>
      </div>

      <div class="tm-seat-meter__foot">
        <span>
          已占待预检 /
          有效上限 {{ formatNullableCount(teamEffectiveLimit(team), '未设置') }}
        </span>
        <span>
          可用余量待预检
        </span>
      </div>
      <div class="tm-seat-meter__foot">
        <span>已购 {{ formatNullableCount(team.purchased_seats, '未返回', ' 席') }}</span>
        <span>本地上限 {{ formatNullableCount(team.planned_member_limit, '未设置', ' 人') }}</span>
      </div>
    </div>
  </div>
</template>
