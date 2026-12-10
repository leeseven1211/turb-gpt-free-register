<script setup lang="ts">
import type { JoinPreviewResponse } from './contracts';

defineProps<{
  preview: JoinPreviewResponse;
  formatDateTime: (value: string | null | undefined) => string;
}>();
</script>

<template>
  <!-- 七类互斥统计，合格目标包含可复用执行。 -->
  <section class="tm-field">
    <div style="display: flex; align-items: center; justify-content: space-between; gap: 8px; flex-wrap: wrap;">
      <span class="tm-field__label">
        本次选定名单拆解（去重共 {{ preview.counts.unique_count }} 个）
      </span>
      <span class="tm-field__hint">
        最近同步：{{ preview.team_last_synced_at ? formatDateTime(preview.team_last_synced_at) : '尚未同步' }}
      </span>
    </div>

    <div class="tm-preview-grid">
      <div class="tm-preview-stat is-highlight">
        <span>新加入目标</span>
        <strong>{{ preview.counts.new_count }}</strong>
      </div>
      <div class="tm-preview-stat">
        <span>已有邀请直接续接</span>
        <strong>{{ preview.counts.resume_invite_count }}</strong>
      </div>
      <div class="tm-preview-stat">
        <span>已是成员跳过</span>
        <strong>{{ preview.counts.already_member_count }}</strong>
      </div>
      <div class="tm-preview-stat">
        <span>同 Team 执行可复用</span>
        <strong>{{ preview.counts.same_team_active_count }}</strong>
      </div>
      <div class="tm-preview-stat">
        <span>已属其他Team跳过</span>
        <strong>{{ preview.counts.another_team_count }}</strong>
      </div>
      <div class="tm-preview-stat">
        <span>缺认证材料跳过</span>
        <strong>{{ preview.counts.missing_auth_count }}</strong>
      </div>
      <div class="tm-preview-stat">
        <span>账号不可用或身份变化</span>
        <strong>{{ preview.counts.unavailable_count }}</strong>
      </div>
    </div>
  </section>
</template>
