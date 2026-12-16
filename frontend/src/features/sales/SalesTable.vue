<script setup lang="ts">
import { computed } from 'vue';
import type { SalesItem } from '../../api/sales';
import TableState from '../../components/TableState.vue';
const props = defineProps<{
  items: SalesItem[];
  selected: ReadonlySet<number>;
  loading: boolean;
  error: string;
}>();
const emit = defineEmits<{
  select: [id: number, checked: boolean];
  selectPage: [checked: boolean];
  history: [item: SalesItem];
  release: [id: number, event: MouseEvent];
  retry: [];
}>();
const selectedCount = computed(() => props.selected.size);
const pageSelected = computed(
  () => props.items.length > 0 && props.items.every((item) => props.selected.has(item.id)),
);
const statusLabel = (value: string) =>
  (({ for_sale: '待售', listed: '已上架', sold: '已售出' }) as Record<string, string>)[value] ||
  value ||
  '全部';
const syncLabel = (item: SalesItem) =>
  item.sync_status === 'idle'
    ? item.listed_at
      ? '已同步'
      : item.status === 'for_sale'
        ? '未上架'
        : '手工标记'
    : (
        {
          pending: '等待上架',
          running: '同步中',
          success: '已同步',
          failed: '同步失败',
          paused: '已暂停',
          unknown: '待确认',
        } as Record<string, string>
      )[item.sync_status] || '待确认';
const money = (value: number | null | undefined, currency: string) =>
  value == null ? '—' : `${value.toFixed(2)} ${currency}`;
const displayAmount = (item: SalesItem) =>
  money(
    item.order_amount ??
      (item.order_ref ? null : (item.price ?? (item.status === 'sold' ? null : item.product_price))),
    item.currency,
  );
const amountLabel = (item: SalesItem) =>
  item.order_amount != null
    ? '订单实付'
    : item.order_ref
      ? '订单金额待补全'
      : item.price != null
        ? '标记价格'
        : item.status === 'sold'
          ? '售出金额未记录'
          : item.product_price != null
            ? '商品价 · 尚未售出'
            : '尚未产生订单';
const statusTone = (value: string) =>
  value === 'sold' ? 'success' : value === 'listed' ? 'active' : 'neutral';
</script>
<template>
  <div class="ui-table-scroll">
    <table class="ui-table ui-table--sticky-end sales-table">
      <thead>
        <tr>
          <th class="ui-col-check">
            <input
              type="checkbox"
              :checked="pageSelected"
              :indeterminate="selectedCount > 0 && !pageSelected"
              aria-label="选择当前页"
              @change="emit('selectPage', ($event.target as HTMLInputElement).checked)"
            />
          </th>
          <th>账号与来源</th>
          <th>销售状态</th>
          <th>店铺 / 商品</th>
          <th>订单与金额</th>
          <th>同步与归档</th>
          <th>操作</th>
        </tr>
      </thead>
      <tbody>
        <TableState
          v-if="loading || error || !items.length"
          :colspan="7"
          :loading="loading"
          :error="error"
          title="暂无销售条目"
          text="可从账号列表批量加入待售，或调整筛选条件。"
          retry-label="重试"
          @retry="emit('retry')"
        />
        <tr v-for="item in items" v-else :key="item.id" :class="{ 'is-selected': selected.has(item.id) }">
          <td class="ui-col-check">
            <input
              :data-item-check="item.id"
              type="checkbox"
              :checked="selected.has(item.id)"
              :aria-label="`选择销售条目 ${item.id}`"
              @change="emit('select', item.id, ($event.target as HTMLInputElement).checked)"
            />
          </td>
          <td>
            <strong>{{ item.email }}</strong><small
              >{{ item.source_id }} · 账号 #{{ item.account_id }} · {{ item.plan || '套餐未记录' }}</small
            >
          </td>
          <td>
            <span class="ui-badge" :class="`ui-badge--${statusTone(item.status)}`">{{
              statusLabel(item.status)
            }}</span><small v-if="item.error_message" class="sales-error">{{ item.error_message }}</small>
          </td>
          <td>
            <strong>{{ item.shop_name || '未上架' }}</strong><small>{{
              item.product_name || '尚未选择商品'
            }}</small>
          </td>
          <td>
            <strong>{{ displayAmount(item) }}</strong><small>{{ amountLabel(item) }}</small
            ><small v-if="item.order_ref">{{ item.order_ref }}</small>
          </td>
          <td>
            <span
              class="ui-badge"
              :class="
                item.sync_status === 'failed'
                  ? 'ui-badge--danger'
                  : item.sync_status === 'running'
                    ? 'ui-badge--active'
                    : ''
              "
              >{{ syncLabel(item) }}</span><small v-if="item.archive_pending" class="sales-warning"
              >归档待办</small
            ><small v-if="item.archived" class="sales-muted">来源已归档</small>
          </td>
          <td>
            <div class="sales-row-actions">
              <button type="button" class="ui-link" @click="emit('history', item)">历史</button>
              <button
                type="button"
                class="ui-link"
                :data-release-item="item.id"
                @click="emit('release', item.id, $event)"
              >
                移出贩卖区
              </button>
            </div>
          </td>
        </tr>
      </tbody>
    </table>
  </div>
</template>
