async function api(url, opts = {}) {
  const method = String(opts.method || 'GET').toUpperCase();
  const key = method === 'GET' ? String(url) : '';
  if (key && API_INFLIGHT.has(key)) return API_INFLIGHT.get(key);
  const request = (async () => {
    const r = await fetch(url, opts);
    const j = await r.json().catch(()=>({}));
    if (!r.ok) {
      const error = new Error(j.error || ('HTTP '+r.status));
      error.status = r.status;
      error.code = j.code || '';
      error.fields = j.fields && typeof j.fields === 'object' ? j.fields : {};
      throw error;
    }
    return j;
  })();
  if (key) {
    API_INFLIGHT.set(key, request);
    request.then(() => API_INFLIGHT.delete(key), () => API_INFLIGHT.delete(key));
  }
  return request;
}

async function apiCached(url, opts = {}, ttlMs = 10000) {
  const method = String(opts.method || 'GET').toUpperCase();
  if (method !== 'GET' || ttlMs <= 0) return api(url, opts);
  const key = String(url);
  const cached = API_CACHE.get(key);
  if (cached && cached.expiresAt > Date.now()) return cached.value;
  const value = await api(url, opts);
  API_CACHE.set(key, {value, expiresAt: Date.now() + ttlMs});
  return value;
}

function invalidateApiCache(prefix = '') {
  for (const key of API_CACHE.keys()) if (!prefix || key.startsWith(prefix)) API_CACHE.delete(key);
}

function markViewReady(key) {
  if (key) VIEW_READY.set(key, Date.now());
}

function ensureViewLoaded(key, loader, maxAge = VIEW_REFRESH_MAX_AGE_MS) {
  const loadedAt = VIEW_READY.get(key) || 0;
  if (!loadedAt || Date.now() - loadedAt > maxAge) return loader();
  return Promise.resolve();
}

function applyFeatureGates(root=document) {
  for (const [feature, selector] of Object.entries(FEATURE_SELECTORS)) {
    const item = (CAPABILITIES.features || {})[feature];
    if (!item) continue;
    root.querySelectorAll(selector).forEach(btn => {
      if (!btn.dataset.featureBaseTitle) btn.dataset.featureBaseTitle = btn.title || '';
      btn.dataset.feature = feature;
      btn.classList.toggle('feature-unavailable', !item.enabled);
      btn.setAttribute('aria-disabled', item.enabled ? 'false' : 'true');
      btn.title = item.enabled ? btn.dataset.featureBaseTitle : `不可用：${item.reason || '缺少必要配置'}`;
    });
  }
}

async function loadCapabilities() {
  try {
    CAPABILITIES = await apiCached('/api/capabilities', {}, 30000);
    window.AccountsPage?.setCapabilities?.(CAPABILITIES.features || {});
    applyFeatureGates();
  } catch (_) {}
}

function debounce(fn, wait=250) {
  let t = null;
  return (...args) => { clearTimeout(t); t = setTimeout(() => fn(...args), wait); };
}
