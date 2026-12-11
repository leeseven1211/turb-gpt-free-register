// Account list/query/selection state belongs to the Vue page.
let ACCOUNT_BATCH_WORKERS = 3;

let _accountsTooltipNode = null;
let _accountsTooltipTarget = null;
let _accountsTooltipDescription = null;
let _accountsTooltipHideTimer = null;
let _accountsTooltipSession = null;
let _accountsTooltipOpenGeneration = 0;
let _accountsTooltipBound = false;

// ---------- 查活日志面板 ----------
let liveLogEmail = null, liveLogTimer = null;
$('#btnCloseLiveLog').addEventListener('click', closeLiveLogModal);
