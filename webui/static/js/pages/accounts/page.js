// Account list/query/selection state belongs to the Vue page.
let ACCOUNT_BATCH_WORKERS = 3;

function getAccountOperationWorkers() {
  const configured = CONFIG.find(item => item.key === 'ACCOUNT_BATCH_WORKERS');
  return Math.max(1, Number(configured?.value ?? ACCOUNT_BATCH_WORKERS) || 3);
}

function configuredLiveCheckDriver() {
  const configured = CONFIG.find(item => item.key === 'ACCOUNT_LIVE_CHECK_DRIVER');
  const value = String(configured?.value ?? '').trim().toLowerCase();
  return value || null;
}

async function loadRuntimeUiSettings() {
  try {
    const settings = await apiCached('/api/ui-settings', {}, 30000);
    ACCOUNT_BATCH_WORKERS = Math.max(1, Number(settings.account_batch_workers) || 3);
  } catch (e) {}
}
