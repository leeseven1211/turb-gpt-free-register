<script setup lang="ts">
import { computed } from 'vue';
import type { SalesProduct, SalesShop } from '../../api/sales';

const props = defineProps<{
  selectedCount: number;
  shops: SalesShop[];
  products: SalesProduct[];
  shopId: number | null;
  productId: number | null;
  executorId: string;
  busy: boolean;
}>();

const emit = defineEmits<{
  'update:shopId': [number | null];
  'update:productId': [number | null];
  submit: [];
  close: [];
}>();

const ownerWarning = computed(() => {
  const shop = props.shops.find((item) => item.id === props.shopId);
  return shop && shop.owner_id !== props.executorId
    ? `当前执行端为 ${props.executorId}，店铺绑定 ${shop.owner_id}；提交后由后端校验执行端权限。`
    : '';
});

function onShopChange(event: Event) {
  const raw = (event.target as HTMLSelectElement).value;
  emit('update:shopId', raw === '' ? null : Number(raw));
}

function onProductChange(event: Event) {
  const raw = (event.target as HTMLSelectElement).value;
  emit('update:productId', raw === '' ? null : Number(raw));
}
</script>

<template>
  <section class="sales-dialog" role="dialog" aria-modal="true" aria-labelledby="salesListingTitle">
    <header>
      <div>
        <h2 id="salesListingTitle">选择店铺商品</h2>
        <p>将 {{ selectedCount }} 个销售条目提交为持久上架任务。</p>
      </div>
      <button type="button" class="ui-button" @click="emit('close')">关闭</button>
    </header>
    <div class="sales-dialog-body">
      <label>
        店铺
        <select :value="shopId ?? ''" @change="onShopChange">
          <option value="">请选择</option>
          <option v-for="shop in shops" :key="shop.id" :value="shop.id">{{ shop.name }}</option>
        </select>
      </label>
      <p v-if="ownerWarning" class="sales-notice sales-notice--warning">{{ ownerWarning }}</p>
      <label>
        商品
        <select :value="productId ?? ''" @change="onProductChange">
          <option value="">请选择</option>
          <option
            v-for="product in products"
            :key="product.id"
            :value="product.id"
            :disabled="product.status === 'unavailable'"
          >
            {{ product.name }} · {{ product.goods_key }}
          </option>
        </select>
      </label>
    </div>
    <footer>
      <button type="button" class="ui-button" @click="emit('close')">取消</button>
      <button
        type="button"
        class="ui-button ui-button--primary"
        data-listing-submit
        :disabled="busy"
        @click="emit('submit')"
      >
        {{ busy ? '提交中…' : '提交上架' }}
      </button>
    </footer>
  </section>
</template>
