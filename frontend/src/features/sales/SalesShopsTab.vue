<script setup lang="ts">
import { ref } from 'vue';
import type { SalesApi, SalesShop } from '../../api/sales';
import { syncError, syncTime } from './salesPresentation';

const props = defineProps<{
  api: SalesApi;
  shops: SalesShop[];
  executorId: string;
  deleteBusy: boolean;
  notify: (message: string) => void;
}>();

const emit = defineEmits<{
  'update:deleteBusy': [boolean];
  metaChanged: [];
  shopDeleted: [number];
}>();

const editingShopId = ref<number | null>(null);
const deletingShop = ref<SalesShop | null>(null);
const deleteError = ref('');
const shopDraft = ref<Partial<SalesShop>>(defaultDraft());

function defaultDraft(): Partial<SalesShop> {
  return {
    name: '',
    platform: 'liandong',
    base_url: 'https://wzyp.cn',
    token_env: '',
    enabled: false,
    owner_id: props.executorId,
    sync_interval: 60,
  };
}

function editShop(shop: SalesShop) {
  editingShopId.value = shop.id;
  shopDraft.value = { ...shop };
}

function resetShopDraft() {
  editingShopId.value = null;
  shopDraft.value = defaultDraft();
}

function requestDeleteShop(shop: SalesShop) {
  deletingShop.value = shop;
  deleteError.value = '';
}

async function checkShop(shopId: number) {
  try {
    const result = await props.api.checkShop(shopId);
    props.notify(`连接成功，已读取 ${result.product_count} 个商品。`);
    emit('metaChanged');
  } catch (cause) {
    props.notify(cause instanceof Error ? cause.message : '店铺连接检查失败，请重试。');
  }
}

async function deleteShop() {
  const shop = deletingShop.value;
  if (!shop || props.deleteBusy) return;
  emit('update:deleteBusy', true);
  deleteError.value = '';
  try {
    const result = await props.api.deleteShop(shop.id);
    if (editingShopId.value === shop.id) resetShopDraft();
    deletingShop.value = null;
    props.notify(result.archived ? '店铺已移除，销售历史已保留。' : '店铺已删除。');
    emit('shopDeleted', shop.id);
  } catch (cause) {
    deleteError.value = cause instanceof Error ? cause.message : '店铺删除失败，请重试。';
  } finally {
    emit('update:deleteBusy', false);
  }
}

async function saveShop() {
  if (!shopDraft.value.name) {
    props.notify('请填写店铺名称。');
    return;
  }
  const draft = shopDraft.value;
  const payload: Partial<SalesShop> = {
    id: editingShopId.value || draft.id,
    name: draft.name,
    platform: draft.platform || 'liandong',
    base_url: draft.base_url || 'https://wzyp.cn',
    token_env: draft.token_env || '',
    enabled: draft.enabled === true,
    owner_id: draft.owner_id || props.executorId,
    sync_interval: Number(draft.sync_interval ?? 60),
  };
  try {
    await props.api.saveShop(payload);
    props.notify('店铺已保存。');
    emit('metaChanged');
    resetShopDraft();
  } catch (cause) {
    props.notify(cause instanceof Error ? cause.message : '店铺保存失败，请重试。');
  }
}
</script>

<template>
  <div class="sales-config-list">
    <article v-for="shop in shops" :key="shop.id">
      <strong>{{ shop.name }}</strong>
      <span>
        {{ shop.platform }} · {{ shop.enabled ? '已启用' : '未启用' }} ·
        {{ shop.token_env || '未配置环境变量' }} · Token
        {{ shop.token_configured ? '已配置' : '缺失' }}
      </span>
      <span v-if="shop.error_code" class="sales-error">{{ syncError(shop) }}</span>
      <span>上次成功同步：{{ syncTime(shop.last_synced_at) }}</span>
      <div class="sales-config-actions">
        <button type="button" class="ui-link" :disabled="deleteBusy" @click="editShop(shop)">编辑</button>
        <button type="button" class="ui-link" :disabled="deleteBusy" @click="checkShop(shop.id)">
          检查连接
        </button>
        <button
          type="button"
          class="ui-link sales-delete-action"
          :data-delete-shop="shop.id"
          :disabled="deleteBusy"
          @click="requestDeleteShop(shop)"
        >
          删除
        </button>
      </div>
      <div
        v-if="deletingShop?.id === shop.id"
        class="sales-delete-confirm"
        role="alertdialog"
        :aria-labelledby="`deleteShopTitle-${shop.id}`"
      >
        <strong :id="`deleteShopTitle-${shop.id}`">删除店铺“{{ shop.name }}”？</strong>
        <p>
          空店铺将直接删除；已有销售记录的店铺会移出列表并停止同步，历史记录继续保留。店铺平台上的商品和库存不会被删除。
        </p>
        <p v-if="deleteError" class="sales-error" role="alert">{{ deleteError }}</p>
        <div class="sales-config-actions">
          <button
            type="button"
            class="ui-button"
            data-cancel-delete-shop
            :disabled="deleteBusy"
            @click="
              deletingShop = null;
              deleteError = '';
            "
          >
            取消
          </button>
          <button
            type="button"
            class="ui-button sales-delete-action"
            data-confirm-delete-shop
            :disabled="deleteBusy"
            @click="deleteShop"
          >
            {{ deleteBusy ? '删除中…' : '确认删除' }}
          </button>
        </div>
      </div>
    </article>
    <p v-if="!shops.length" class="sales-empty">还没有店铺配置。</p>
  </div>
  <div class="sales-form-grid">
    <label>店铺名称<input v-model="shopDraft.name" /></label>
    <label>Token 环境变量<input v-model="shopDraft.token_env" placeholder="LIANDONG_TOKEN" /></label>
    <label>基础地址<input v-model="shopDraft.base_url" /></label>
    <label>执行端<input v-model="shopDraft.owner_id" /></label>
    <label>
      同步周期（秒）
      <input v-model.number="shopDraft.sync_interval" type="number" min="1" step="1" />
    </label>
    <label class="sales-check"><input v-model="shopDraft.enabled" type="checkbox" />启用店铺</label>
    <button type="button" class="ui-button ui-button--primary" :disabled="deleteBusy" @click="saveShop">
      {{ editingShopId ? '保存修改' : '保存店铺' }}
    </button>
    <button v-if="editingShopId" type="button" class="ui-link" @click="resetShopDraft">新建店铺</button>
  </div>
</template>
