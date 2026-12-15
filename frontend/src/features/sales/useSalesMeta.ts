import { computed, ref, type Ref } from 'vue';
import type { SalesApi, SalesProduct, SalesShop, SalesSource } from '../../api/sales';

export function useSalesMeta(options: {
  api: SalesApi;
  visible: Ref<boolean>;
  shopFilterId: Ref<number | null>;
  addSourceId: Ref<string>;
  listingProductId: Ref<number | null>;
  notify: (message: string) => void;
}) {
  const sources = ref<SalesSource[]>([]);
  const shops = ref<SalesShop[]>([]);
  const products = ref<SalesProduct[]>([]);
  const metaLoading = ref(false);
  const metaError = ref('');
  const metaLoaded = ref(false);
  let metaGeneration = 0;

  const syncErrors = computed(() =>
    shops.value.filter(
      (shop) =>
        shop.error_code && (options.shopFilterId.value == null || options.shopFilterId.value === shop.id),
    ),
  );

  async function loadMeta() {
    const current = ++metaGeneration;
    metaLoading.value = true;
    metaError.value = '';
    try {
      const [sourceResult, shopResult] = await Promise.all([options.api.sources(), options.api.shops()]);
      if (current !== metaGeneration || !options.visible.value) return;
      sources.value = sourceResult.sources;
      shops.value = shopResult.shops;
      if (!options.addSourceId.value && sources.value[0]) {
        options.addSourceId.value = sources.value[0].id;
      }
      metaLoaded.value = true;
    } catch (cause) {
      if (current === metaGeneration && options.visible.value) {
        metaError.value = cause instanceof Error ? cause.message : '销售配置加载失败，请重试。';
      }
    } finally {
      if (current === metaGeneration) metaLoading.value = false;
    }
  }

  async function loadProducts(shopId: number | null) {
    products.value = [];
    options.listingProductId.value = null;
    if (shopId == null) return;
    try {
      products.value = (await options.api.products(shopId)).products;
    } catch (cause) {
      options.notify(cause instanceof Error ? cause.message : '商品加载失败，请重试。');
    }
  }

  function resetMetaGeneration() {
    metaGeneration++;
  }

  return {
    sources,
    shops,
    products,
    metaLoading,
    metaError,
    metaLoaded,
    syncErrors,
    loadMeta,
    loadProducts,
    resetMetaGeneration,
  };
}
