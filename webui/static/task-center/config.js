import { $ as e, A as t, C as n, E as r, F as i, K as a, L as o, M as s, S as c, U as l, X as u, _ as d, at as f, d as p, et as m, ft as h, g, h as _, ht as v, j as y, k as b, m as x, n as S, nt as C, o as w, q as T, s as E, t as D, tt as O, ut as k, v as A, x as j } from "./_plugin-vue_export-helper-BjR0h-zT.js";
import { t as M } from "./dialogService-B_vw-SQL.js";
import { t as N } from "./ChoiceSurface-qEdZMeq6.js";
import { n as P } from "./time-DOD6oyhP.js";
import { t as F } from "./toast-T1KNFB7d.js";
import { t as I } from "./useVisibilityGate-DALiip42.js";
import { r as ee } from "./client-B5R_MNgP.js";
import { a as te, n as ne, r as re } from "./taskIds-BlchWwUp.js";
// src/features/config/navigationDefinitions.ts
var L = {
	注册与账号: [
		"注册主链路",
		"账号补全",
		"注册与账号",
		"查活",
		"刷新 AT",
		"补密码",
		"补 2FA",
		"邮箱换绑"
	],
	代理与网络: ["代理与网络"],
	邮箱与验证码: ["邮箱 / OTP", "接码平台"],
	浏览器: [
		"RoxyBrowser",
		"浏览器画像",
		"人工节奏"
	],
	服务集成: [
		"Codex 授权路由",
		"CPA",
		"Sub2API",
		"C2A",
		"链动小铺"
	],
	系统与维护: [
		"并发控制",
		"通用配置",
		"WebUI 授权",
		"定时任务",
		"任务历史保留",
		"注册调试"
	]
}, R = {
	注册设置: "注册主链路",
	账号设置: "账号补全",
	注册与账号: "注册主链路",
	执行方式: "注册主链路",
	"邮箱 / OTP": "邮箱 / OTP",
	接码平台: "接码平台",
	邮箱: "邮箱 / OTP",
	浏览器设置: "RoxyBrowser",
	Codex: "Codex 授权路由",
	"Codex 授权": "Codex 授权路由",
	sub2api: "Sub2API",
	cpa: "CPA",
	任务中心: "任务历史保留",
	系统设置: "通用配置",
	网站配置: "WebUI 授权"
}, ie = [
	"ACCOUNT_PLAN_CHECK_DRIVER",
	"PLAN_CHECK_AUTO_REFRESH_AT_ENABLED",
	"PLAN_CHECK_PAYMENT_METHODS_ENABLED",
	"PLAN_CHECK_COUNTRIES",
	"PLAN_CHECK_COUNTRY_WAIT_TIMEOUT",
	"PLAN_CHECK_TIMEOUT",
	"PLAN_CHECK_MAX_ATTEMPTS",
	"PLAN_CHECK_RETRY_DELAY",
	"PLAN_CHECK_REGISTRATION_RECHECK_DELAY",
	"PLAN_CHECK_MIN_INTERVAL",
	"PLAN_CHECK_JITTER"
], ae = {
	查活: [["查活策略", ["ACCOUNT_LIVE_CHECK_DRIVER", "ACCOUNT_LIVE_CHECK_BROWSER_ENABLED"]]],
	"刷新 AT": [["刷新 AT 策略", [
		"ACCOUNT_AT_REFRESH_DRIVER",
		"SENTINEL_RS_REFRESH_BIN",
		"ACCOUNT_AT_REFRESH_COUNTRY",
		"OPENAI_PROTOCOL_VERSION",
		"ACCOUNT_AT_REFRESH_NETWORK_RETRIES",
		"ACCOUNT_AT_REFRESH_NETWORK_TIMEOUT_SECONDS",
		"LIVE_CHECK_ROXY_FALLBACK_ENABLED",
		"ACCOUNT_AT_REFRESH_ROXY_DEBUG_ENABLED"
	]], ["协议认证策略", ["ACCOUNT_AUTH_PASSWORD_EMAIL_FALLBACK", "ACCOUNT_AUTH_PROFILE_MODE"]]],
	补密码: [["密码补全策略", [
		"ACCOUNT_PASSWORD_DRIVER",
		"ACCOUNT_PASSWORD_RESET_ENABLED",
		"ACCOUNT_PASSWORD_CHANGE_REFRESH_BEFORE_RESET"
	]]],
	"补 2FA": [["2FA 补全策略", [
		"ACCOUNT_2FA_DRIVER",
		"ACCOUNT_2FA_BROWSER_FALLBACK_ENABLED",
		"ACCOUNT_2FA_PROTOCOL_REAUTH_ENABLED"
	]], ["2FA 重认证参数", ["TWOFA_REAUTH_MAX_ATTEMPTS", "TWOFA_REAUTH_RETRY_DELAY"]]],
	邮箱换绑: [["邮箱换绑策略", ["ACCOUNT_EMAIL_CHANGE_ENABLED", "ACCOUNT_EMAIL_CHANGE_MIN_ACCOUNT_AGE_HOURS"]]]
}, oe = "gpt_console_config_group", se = {
	"1024proxy": "PROXY_1024_",
	"711proxy": "PROXY_711_"
}, ce = {
	"邮箱 / OTP": [
		"通用邮箱 / OTP",
		"iCloud 隐藏邮箱",
		"Email Butler",
		"Remail",
		"其他邮箱配置"
	],
	接码平台: [
		"通用接码",
		"GrizzlySMS",
		"H 接码",
		"L 接码",
		"其他接码配置"
	],
	代理与网络: [
		"任务用池",
		"代理来源",
		"库存策略",
		"高级兼容"
	],
	CPA: ["连接", "凭证确认"],
	Sub2API: [
		"连接",
		"上传目标",
		"自动同步",
		"巡检范围"
	]
}, le = {
	...ae,
	C2A: [["连接", [
		"C2A_API_BASE",
		"C2A_API_KEY",
		"C2A_API_TIMEOUT"
	]]],
	CPA: [["连接", [
		"CPA_MANAGEMENT_URL",
		"CPA_MANAGEMENT_KEY",
		"CPA_REQUEST_TIMEOUT"
	]], ["凭证确认", ["CPA_CREDENTIAL_CONFIRM_TIMEOUT", "CPA_SAVE_CALLBACK_RECEIPT"]]],
	Sub2API: [
		["连接", [
			"SUB2API_API_BASE",
			"SUB2API_API_KEY",
			"SUB2API_API_TIMEOUT"
		]],
		["上传目标", [
			"SUB2API_UPLOAD_GROUP_IDS",
			"SUB2API_UPLOAD_PROXY_ID",
			"SUB2API_UPLOAD_CONCURRENCY",
			"SUB2API_UPLOAD_PRIORITY",
			"SUB2API_UPLOAD_LOAD_FACTOR",
			"SUB2API_UPLOAD_MODELS"
		]],
		["自动同步", ["CODEX_OAUTH_AUTO_UPLOAD_SUB2API", "CODEX_TOKEN_AUTO_SYNC_SUB2API"]],
		["巡检范围", ["SUB2API_MONITOR_GROUP_IDS"]]
	],
	注册主链路: [["注册基础流程", [
		"REGISTRATION_DRIVER",
		"REGISTRATION_COUNTRY",
		"REGISTRATION_AUTH_MODE",
		"REGISTER_NAME",
		"REGISTRATION_PASSWORD_TRANSITION_TIMEOUT_SECONDS"
	]], ["注册后能力", [
		"REGISTRATION_PLAN_CHECK_ENABLED",
		"ENABLE_2FA",
		"TWOFA_DRIVER",
		"ENABLE_CODEX_AUTO",
		"CODEX_OAUTH_DRIVER",
		"ENABLE_FLOW_TRIGGER"
	]]],
	账号补全: [["补全项目", [
		"ACCOUNT_COMPLETION_PASSWORD_ENABLED",
		"ACCOUNT_COMPLETION_PLAN_CHECK_ENABLED",
		"ACCOUNT_COMPLETION_2FA_ENABLED",
		"ACCOUNT_COMPLETION_CODEX_ENABLED",
		"ACCOUNT_COMPLETION_REFRESH_AT_ENABLED"
	]], ["账号处理策略", [
		"ACCOUNT_AUTH_V2_ENABLED",
		"ACCOUNT_AUTH_RAW_CONTEXT_ENABLED",
		"ACCOUNT_AUTH_RAW_CONTEXT_RETENTION_DAYS",
		"ACCOUNT_CODEX_DRIVER"
	]]],
	注册调试: [
		["失败诊断", [
			"REGISTRATION_FAILURE_DIAGNOSTICS_ENABLED",
			"REGISTRATION_FAILURE_DIAGNOSTICS_RESOURCE_LIMIT",
			"REGISTRATION_FAILURE_DIAGNOSTICS_TEXT_MAX_KB"
		]],
		["失败现场运行", ["REGISTRATION_DEBUG_HOLD_TIMEOUT_SECONDS", "REGISTRATION_DEBUG_MAX_HELD_SESSIONS"]],
		["抓包存储与清理", [
			"REGISTRATION_DEBUG_BODY_MAX_KB",
			"REGISTRATION_DEBUG_BODY_BUDGET_MB",
			"REGISTRATION_DEBUG_GLOBAL_BUDGET_MB",
			"REGISTRATION_DEBUG_RETENTION_DAYS",
			"REGISTRATION_DEBUG_QUEUE_SIZE"
		]]
	]
}, ue = [
	["REGISTRATION_PROXY_RETRIES", "注册主链路"],
	["REGISTRATION_PROXY_RETRY_DELAY", "注册主链路"],
	["ACCOUNT_ACTION_PROXY_RETRIES", "账号补全"],
	["ACCOUNT_ACTION_PROXY_RETRY_DELAY", "账号补全"],
	["ACCOUNT_LIVE_CHECK_DRIVER", "查活"],
	["ACCOUNT_LIVE_CHECK_BROWSER_ENABLED", "查活"],
	["ACCOUNT_AT_REFRESH_DRIVER", "刷新 AT"],
	["SENTINEL_RS_REFRESH_BIN", "刷新 AT"],
	["ACCOUNT_AT_REFRESH_COUNTRY", "刷新 AT"],
	["OPENAI_PROTOCOL_VERSION", "刷新 AT"],
	["ACCOUNT_AT_REFRESH_NETWORK_RETRIES", "刷新 AT"],
	["ACCOUNT_AT_REFRESH_NETWORK_TIMEOUT_SECONDS", "刷新 AT"],
	["LIVE_CHECK_ROXY_FALLBACK_ENABLED", "刷新 AT"],
	["ACCOUNT_AT_REFRESH_ROXY_DEBUG_ENABLED", "刷新 AT"],
	["ACCOUNT_AUTH_PASSWORD_EMAIL_FALLBACK", "刷新 AT"],
	["ACCOUNT_AUTH_PROFILE_MODE", "刷新 AT"],
	["ACCOUNT_PASSWORD_DRIVER", "补密码"],
	["ACCOUNT_PASSWORD_RESET_ENABLED", "补密码"],
	["ACCOUNT_PASSWORD_CHANGE_REFRESH_BEFORE_RESET", "补密码"],
	["ACCOUNT_2FA_DRIVER", "补 2FA"],
	["ACCOUNT_2FA_BROWSER_FALLBACK_ENABLED", "补 2FA"],
	["ACCOUNT_2FA_PROTOCOL_REAUTH_ENABLED", "补 2FA"],
	["TWOFA_REAUTH_MAX_ATTEMPTS", "补 2FA"],
	["TWOFA_REAUTH_RETRY_DELAY", "补 2FA"],
	["ACCOUNT_EMAIL_CHANGE_ENABLED", "邮箱换绑"],
	["ACCOUNT_EMAIL_CHANGE_MIN_ACCOUNT_AGE_HOURS", "邮箱换绑"],
	["CODEX_AUTH_URL_SOURCE", "Codex 授权路由"],
	["CPA_MANAGEMENT_URL", "CPA"],
	["CPA_MANAGEMENT_KEY", "CPA"],
	["CPA_REQUEST_TIMEOUT", "CPA"],
	["CPA_CREDENTIAL_CONFIRM_TIMEOUT", "CPA"],
	["CPA_SAVE_CALLBACK_RECEIPT", "CPA"],
	["SUB2API_API_BASE", "Sub2API"],
	["SUB2API_API_KEY", "Sub2API"],
	["SUB2API_API_TIMEOUT", "Sub2API"],
	["SUB2API_UPLOAD_GROUP_IDS", "Sub2API"],
	["SUB2API_UPLOAD_PROXY_ID", "Sub2API"],
	["SUB2API_UPLOAD_CONCURRENCY", "Sub2API"],
	["SUB2API_UPLOAD_PRIORITY", "Sub2API"],
	["SUB2API_UPLOAD_LOAD_FACTOR", "Sub2API"],
	["SUB2API_UPLOAD_MODELS", "Sub2API"],
	["CODEX_OAUTH_AUTO_UPLOAD_SUB2API", "Sub2API"],
	["CODEX_TOKEN_AUTO_SYNC_SUB2API", "Sub2API"],
	["SUB2API_MONITOR_GROUP_IDS", "Sub2API"],
	["C2A_MONITOR_ENABLED", "定时任务"],
	["C2A_MONITOR_INTERVAL_SECONDS", "定时任务"],
	["C2A_MONITOR_COOLDOWN_SECONDS", "定时任务"],
	["C2A_MONITOR_MAX_PER_CYCLE", "定时任务"],
	["TASK_CENTER_RETENTION_DAYS", "任务历史保留"],
	["TASK_CENTER_ARCHIVE_RETENTION_DAYS", "任务历史保留"]
], de = {
	"1024proxy": { prefix: "PROXY_1024_" },
	"711proxy": { prefix: "PROXY_711_" }
};
function fe(e) {
	return [
		"USE_EMAIL_SERVICE",
		"REGISTER_EMAIL",
		"OTP_MAX_WAIT",
		"OTP_RESEND_COUNT",
		"OTP_POLL_INTERVAL",
		"EMAIL_SOURCE"
	].includes(e) ? ["通用邮箱 / OTP", "邮箱来源选择、OTP 等待参数、手动邮箱等通用设置"] : e.startsWith("EMAIL_BUTLER_") ? ["Email Butler", "已导入邮箱的租约连接与取码权限"] : e.startsWith("REMAIL_") ? ["Remail", "历史 Remail 原订单收码连接；新邮箱请在邮箱服务中准备后导入"] : e.startsWith("ICLOUD_HME_") ? ["iCloud 隐藏邮箱", "已导入与历史隐藏邮箱的固定收件连接；邮箱管理在邮箱服务完成"] : ["其他邮箱配置", ""];
}
function pe(e) {
	return ["REGISTRATION_PROXY_RETRIES", "REGISTRATION_PROXY_RETRY_DELAY"].includes(e) ? ["注册主链路", "注册任务重试参数已归入注册主链路；线路本身由统一代理池按国家需求领取。"] : ["ACCOUNT_ACTION_PROXY_RETRIES", "ACCOUNT_ACTION_PROXY_RETRY_DELAY"].includes(e) ? ["账号补全", "账号动作重试参数已归入账号补全；新任务不在这里选择代理供应商。"] : [
		"PROXY_1024_REGION",
		"PROXY_1024_ROTATE_SESSION_TIME",
		"PROXY_1024_VALIDATE",
		"PROXY_1024_MAX_ATTEMPTS"
	].includes(e) ? ["高级兼容", "1024Proxy 的历史区域值仅用于读取旧配置；新任务按各自业务国家向代理池申请。"] : [
		"PROXY_POOL_SOURCE",
		"PROXY_POOL_DEFAULT_COUNTRY",
		"PROXY_POOL"
	].includes(e) ? ["代理来源", "统一代理池的当前供给来源与默认国家。业务任务只提出国家和用途需求。"] : e === "PROXY_POOL_WAIT_TIMEOUT" ? ["库存策略", "库存不足时持续等待或按配置时限等待，不在业务线程直接调用供应商。"] : ["PLAN_CHECK_PROXY_ALLOW_REUSE", "PLAN_CHECK_PROXY_REUSE_LIMIT"].includes(e) ? ["库存策略", "仅套餐查询用途允许按策略复用已检测出口，其他认证链路仍保持租约隔离。"] : e.startsWith("PROXY_POOL_") ? ["库存策略", "统一代理池的容量、预热、领取和回收策略。"] : (/* @__PURE__ */ new Set([
		"REGISTRATION_PROXY_MODE",
		"ACCOUNT_PASSWORD_PROXY_MODE",
		"ACCOUNT_2FA_PROXY_MODE",
		"ACCOUNT_PLAN_CHECK_PROXY_MODE",
		"ACCOUNT_LIVE_CHECK_PROXY_MODE",
		"ACCOUNT_REFRESH_AT_PROXY_MODE",
		"ACCOUNT_CODEX_PROXY_MODE",
		"ACCOUNT_EMAIL_CHANGE_PROXY_MODE",
		"PLAN_CHECK_PROXY_MODE",
		"PLAN_CHECK_PROXY",
		"REGISTRATION_PROXY_PROVIDER",
		"REGISTRATION_PROXY_REGION",
		"ACCOUNT_PLAN_CHECK_PROVIDER",
		"ACCOUNT_PLAN_CHECK_REGION"
	])).has(e) || e.endsWith("_PROXY_MODE") ? ["高级兼容", "旧版逐动作来源字段仅用于读取历史快照，不参与新任务的代理池选择。"] : [
		"ACCOUNT_PASSWORD_PROXY_MODE",
		"ACCOUNT_2FA_PROXY_MODE",
		"ACCOUNT_PLAN_CHECK_PROXY_MODE",
		"PLAN_CHECK_PROXY_ALLOW_REUSE",
		"PLAN_CHECK_PROXY_REUSE_LIMIT",
		"PLAN_CHECK_PAYMENT_METHODS_ENABLED",
		"PLAN_CHECK_COUNTRIES",
		"PLAN_CHECK_COUNTRY_WAIT_TIMEOUT",
		"ACCOUNT_LIVE_CHECK_PROXY_MODE",
		"ACCOUNT_REFRESH_AT_PROXY_MODE",
		"ACCOUNT_CODEX_PROXY_MODE",
		"ACCOUNT_EMAIL_CHANGE_PROXY_MODE",
		"PLAN_CHECK_TIMEOUT",
		"PLAN_CHECK_MAX_ATTEMPTS",
		"PLAN_CHECK_RETRY_DELAY",
		"PLAN_CHECK_REGISTRATION_RECHECK_DELAY",
		"PLAN_CHECK_MIN_INTERVAL",
		"PLAN_CHECK_JITTER"
	].includes(e) ? ["高级兼容", "旧版逐动作来源字段仅用于读取历史快照；新任务按账号国家和业务用途从统一代理池领取线路。"] : Object.values(de).some((t) => e.startsWith(t.prefix)) || e.startsWith("REGISTRATION_PROXY_") ? ["代理来源", "当前供应商的提取、检测和粘性参数；切换来源会保留各供应商配置。"] : ["高级兼容", "历史代理配置保留供兼容读取；新任务统一向代理池申请线路。"];
}
function me(e) {
	return [
		"CODEX_PHONE_ENABLED",
		"SMS_PROVIDER",
		"SMS_COUNTRY",
		"SMS_SERVICE",
		"SMS_MAX_PRICE",
		"SMS_AUTO_SELECT_COUNTRY",
		"SMS_AUTO_COUNTRY_MIN_RATIO",
		"SMS_MAX_RETRIES",
		"SMS_CODE_WAIT",
		"CODEX_PHONE_TOTAL_TIMEOUT"
	].includes(e) ? ["通用接码", "手机接码关闭时，Codex OAuth 遇到手机验证会报错退出；接码配置只在开启且实际需要时检查。H 通道可复用 SMS_SERVICE/SMS_COUNTRY 作为 projectId/country"] : e === "SMS_API_KEY" ? ["GrizzlySMS", "GrizzlySMS 平台 API Key 配置"] : e.startsWith("H_") ? ["H 接码", "H_API.md 本地 H 取号服务配置；项目ID/国家留空时复用通用字段"] : e.startsWith("L_") ? ["L 接码", "本地 L 取号服务配置，接口约定见 README"] : ["其他接码配置", ""];
}
function he(e) {
	return [
		"CPA_MANAGEMENT_URL",
		"CPA_MANAGEMENT_KEY",
		"CPA_REQUEST_TIMEOUT"
	].includes(e) ? ["连接", "CPA 管理接口的地址、密钥和请求超时"] : ["凭证确认", "Callback 后等待 CPA 生成真实凭证，以及是否保存回执"];
}
function ge(e) {
	return [
		"SUB2API_API_BASE",
		"SUB2API_API_KEY",
		"SUB2API_API_TIMEOUT"
	].includes(e) ? ["连接", "Sub2API 管理接口的地址、密钥和请求超时"] : e.startsWith("SUB2API_UPLOAD_") ? ["上传目标", "上传到 Sub2API 后的分组、代理、调度属性和模型映射"] : ["CODEX_OAUTH_AUTO_UPLOAD_SUB2API", "CODEX_TOKEN_AUTO_SYNC_SUB2API"].includes(e) ? ["自动同步", "授权完成或 Token 刷新后，是否自动把凭证同步到 Sub2API"] : e === "SUB2API_MONITOR_GROUP_IDS" ? ["巡检范围", "异常巡检只扫描这些分组；留空扫描全部账号"] : ["连接", ""];
}
// src/features/config/navigationProjection.ts
var _e = new Map(ue), ve = new Set(ie), ye = /* @__PURE__ */ new Map();
for (let [e, t] of Object.entries(R)) {
	let n = ye.get(t);
	n ? n.push(e) : ye.set(t, [e]);
}
var be = /* @__PURE__ */ new WeakMap(), xe = /* @__PURE__ */ new WeakMap();
function Se(e) {
	return ve.has(e.key) ? "注册与账号" : _e.get(e.key) || e.group || "其他";
}
function z(e) {
	if (L[e]) return e;
	let t = R[e] || e || "其他";
	return Object.keys(L).find((e) => L[e].includes(t)) || t;
}
function B(e) {
	let t = be.get(e);
	if (!t) {
		let n = /* @__PURE__ */ new Set();
		t = e.filter((e) => !e.hidden && !n.has(e.key) && !!n.add(e.key)).map((e) => ({
			...e,
			group: Se(e)
		})), be.set(e, t);
	}
	return t;
}
function Ce(e) {
	return B(e).slice();
}
function we(e) {
	let t = [...new Set(B(e).map((e) => z(e.group)))];
	return [...Object.keys(L).filter((e) => t.includes(e)), ...t.filter((e) => !L[e])];
}
function Te(e, t) {
	let n = [...new Set(B(t).filter((t) => z(t.group) === e).map((e) => e.group))];
	return [...(L[e] || []).filter((e) => n.includes(e)), ...n.filter((t) => !(L[e] || []).includes(t))];
}
function Ee(e) {
	return (e?.options || []).flatMap((e) => typeof e == "string" ? [{
		value: e,
		label: e
	}] : e && e.value != null ? [{
		...e,
		value: String(e.value),
		label: String(e.label ?? e.value)
	}] : []);
}
function De(e) {
	let t = String(e ?? "roxy").trim().toLowerCase() || "roxy";
	return {
		protocol: "protocol_oss_2",
		protocol_oss: "protocol_oss_2",
		roxy_oss: "roxy"
	}[t] || t;
}
function Oe(e, t) {
	let n = Se(e), r = e.key;
	return n === "邮箱 / OTP" ? fe(r)[0] : n === "代理与网络" ? pe(r)[0] : n === "接码平台" ? me(r)[0] : n === "CPA" ? he(r)[0] : n === "Sub2API" ? ge(r)[0] : "";
}
function V(e, t) {
	let n = [...new Set(B(t).filter((t) => t.group === e).map((e) => Oe(e, t)))].filter(Boolean), r = ce[e] || [];
	return e === "代理与网络" && n.unshift("任务用池"), [...r.filter((e) => n.includes(e)), ...n.filter((e) => !r.includes(e))];
}
function H(e, t) {
	let n = z(e), r = L[e] ? Te(n, t)[0] || e : R[e] || e;
	return {
		menu: n,
		domain: r,
		section: V(r, t)[0] || ""
	};
}
function ke(e, t) {
	let n = Se(e);
	return {
		menu: z(n),
		domain: n,
		section: Oe(e, t)
	};
}
function Ae(e, t) {
	let n = xe.get(t);
	n || (n = /* @__PURE__ */ new Map(), xe.set(t, n));
	let r = n.get(e.key);
	if (r && r.label === e.label && r.help === e.help && r.group === e.group) return r.text;
	let i = Se(e), a = [
		e.key,
		e.label,
		e.help,
		e.group,
		i,
		z(i),
		Oe(e, t),
		...ye.get(i) || []
	].join(" ").toLowerCase();
	return n.set(e.key, {
		label: e.label,
		help: e.help,
		group: e.group,
		text: a
	}), a;
}
function je(e, t, n = "") {
	let r = e.trim().toLowerCase();
	if (!r) return null;
	let i = B(t), a = i.find((e) => e.key.toLowerCase() === r);
	if (a) return ke(a, t);
	let o = [...new Set(i.map((e) => e.group))], s = Object.entries(R).find(([e]) => e.toLowerCase() === r)?.[1], c = o.find((e) => e.toLowerCase() === r) || (s && o.includes(s) ? s : void 0);
	if (c) return {
		menu: z(c),
		domain: c,
		section: V(c, t)[0] || ""
	};
	let l = Object.keys(L).find((e) => e.toLowerCase() === r);
	if (l) return H(l, t);
	let u = i.filter((e) => Ae(e, t).includes(r)), d = u.find((e) => z(e.group) === n) || u[0];
	if (d) return ke(d, t);
	let f = we(t).find((e) => e.toLowerCase().includes(r));
	return f ? H(f, t) : null;
}
function Me(e, t, n) {
	let r = B(e.fields.value).filter((n) => n.group === t.domain && (!t.section || Oe(n, e.fields.value) === t.section));
	if (t.domain === "代理与网络" && t.section === "代理来源" && !n) {
		let t = String(e.readField("PROXY_POOL_SOURCE") || "1024proxy");
		r = r.filter((e) => {
			if (e.key === "PROXY_POOL") return t === "manual";
			let n = Object.keys(se).find((t) => e.key.startsWith(se[t]));
			return !n || t === n;
		});
	}
	return r.filter((e) => e.key !== "CONCURRENCY_POLICY_REVISION");
}
function Ne(e, t) {
	if (e === "注册与账号") return [{
		title: "查询套餐",
		fields: t
	}];
	let n = le[e];
	if (e === "定时任务" && (n = [
		["ChatGPT AT 自动刷新", ["AT_"]],
		["Codex Token 自动刷新", ["CODEX_TOKEN_"]],
		["Sub2API 同步与异常巡检", ["SUB2API_"]],
		["C2A 异常巡检", ["C2A_MONITOR_"]]
	].map(([e, n]) => [e, t.filter((e) => n.some((t) => e.key.startsWith(t))).map((e) => e.key)])), !n) return [{
		title: "",
		fields: t
	}];
	let r = new Set(n.flatMap(([, e]) => e));
	return [...n.map(([e, n]) => ({
		title: e,
		fields: n.flatMap((e) => t.find((t) => t.key === e) || [])
	})), {
		title: "其他参数",
		fields: t.filter((e) => !r.has(e.key))
	}].filter((e) => e.fields.length);
}
function Pe(e) {
	return ["注册与账号", "邮箱与验证码"].includes(e) ? "业务流程" : [
		"代理与网络",
		"浏览器",
		"服务集成"
	].includes(e) ? "资源与服务" : "系统";
}
// src/features/config/ConfigNavigation.vue?vue&type=script&setup=true&lang.ts
var Fe = {
	class: "config-vue-navigation",
	"aria-label": "配置分类"
}, Ie = { class: "config-vue-navigation-head" }, Le = { class: "config-vue-search-box" }, Re = ["value"], ze = ["aria-expanded"], Be = [
	"data-config-nav",
	"aria-current",
	"onClick"
], Ve = { class: "config-vue-nav-label" }, He = {
	key: 0,
	class: "config-vue-pending"
}, Ue = {
	key: 0,
	class: "hint config-vue-no-match",
	role: "status"
}, We = /* @__PURE__ */ n({
	__name: "ConfigNavigation",
	props: {
		owner: {},
		active: {},
		query: {}
	},
	emits: ["select", "search"],
	setup(e, { emit: n }) {
		let r = e, a = n, s = C(!1), c = C(), u = x(() => r.query.trim().toLowerCase()), f = x(() => we(r.owner.fields.value)), m = x(() => {
			let e = /* @__PURE__ */ new Map();
			for (let t of Ce(r.owner.fields.value)) {
				let n = z(t.group), r = e.get(n) || [];
				r.push(t), e.set(n, r);
			}
			return e;
		}), g = x(() => {
			let e = /* @__PURE__ */ new Map();
			for (let [t, n] of m.value) for (let r of n) e.set(r.key, t);
			return e;
		}), y = x(() => {
			let e = /* @__PURE__ */ new Map();
			for (let t of r.owner.dirtyKeys.value) {
				let n = g.value.get(t);
				n && e.set(n, (e.get(n) || 0) + 1);
			}
			return e;
		}), b = x(() => {
			let e = u.value, t = r.owner.fields.value, n = f.value.flatMap((n) => {
				let r = m.value.get(n) || [];
				return e && !n.toLowerCase().includes(e) && !r.some((n) => Ae(n, t).includes(e)) ? [] : [{
					name: n,
					category: Pe(n),
					dirty: y.value.get(n) || 0
				}];
			});
			return [
				"业务流程",
				"资源与服务",
				"系统"
			].map((e) => ({
				name: e,
				items: n.filter((t) => t.category === e)
			})).filter((e) => e.items.length);
		});
		function S(e) {
			s.value = !1, a("select", e), t(() => {
				c.value?.getClientRects().length && c.value.focus({ preventScroll: !0 });
			});
		}
		return l(u, (e) => {
			s.value = !!e;
		}), (t, n) => (i(), A("nav", Fe, [_("div", Ie, [
			n[4] ||= _("label", { for: "config-vue-search" }, "搜索配置", -1),
			_("div", Le, [n[2] ||= _("svg", {
				class: "config-vue-search-icon",
				viewBox: "0 0 16 16",
				fill: "none",
				"aria-hidden": "true"
			}, [_("circle", {
				cx: "7",
				cy: "7",
				r: "4.5",
				stroke: "currentColor",
				"stroke-width": "1.4"
			}), _("path", {
				d: "M10.5 10.5L13.5 13.5",
				stroke: "currentColor",
				"stroke-width": "1.4",
				"stroke-linecap": "round"
			})], -1), _("input", {
				id: "config-vue-search",
				type: "search",
				value: e.query,
				placeholder: "搜索名称或配置键",
				onInput: n[0] ||= (e) => a("search", e.target.value)
			}, null, 40, Re)]),
			_("button", {
				ref_key: "toggle",
				ref: c,
				type: "button",
				class: "config-vue-nav-toggle",
				"aria-expanded": s.value,
				"aria-controls": "config-vue-menu",
				"aria-label": "切换配置分类",
				onClick: n[1] ||= (e) => s.value = !s.value
			}, [_("span", null, v(e.active || "选择配置分类"), 1), n[3] ||= _("span", {
				class: "config-vue-chevron",
				"aria-hidden": "true"
			}, null, -1)], 8, ze)
		]), _("div", {
			id: "config-vue-menu",
			class: h(["config-vue-menu", { "is-expanded": s.value }])
		}, [(i(!0), A(p, null, o(b.value, (t) => (i(), A("div", {
			key: t.name,
			class: "config-vue-nav-group"
		}, [_("p", null, v(t.name), 1), (i(!0), A(p, null, o(t.items, (t) => (i(), A("button", {
			key: t.name,
			type: "button",
			"data-config-nav": t.name,
			"aria-current": e.active === t.name ? "page" : void 0,
			onClick: (e) => S(t.name)
		}, [_("span", Ve, v(t.name), 1), t.dirty ? (i(), A("small", He, v(t.dirty) + " 待保存", 1)) : d("", !0)], 8, Be))), 128))]))), 128)), u.value && !b.value.length ? (i(), A("p", Ue, " 未找到匹配配置 ")) : d("", !0)], 2)]));
	}
}), Ge = [
	"aria-label",
	"disabled",
	"title"
], Ke = [
	"disabled",
	"aria-label",
	"placeholder"
], qe = ["aria-label"], Je = ["aria-label", "onClick"], Ye = ["aria-label"], Xe = [
	"disabled",
	"aria-pressed",
	"title",
	"onClick"
], Ze = {
	class: "config-vue-choice-mark",
	"aria-hidden": "true"
}, Qe = { class: "config-vue-choice-label" }, $e = {
	key: 2,
	class: "hint config-vue-picker-empty",
	role: "status"
}, et = /* @__PURE__ */ n({
	inheritAttrs: !1,
	__name: "ConfigChoicePicker",
	props: {
		label: {},
		values: {},
		options: {},
		country: { type: Boolean },
		emptyLabel: { default: "未选择" },
		emptySearchText: { default: "未找到匹配选项" },
		emptyOptionsText: { default: "暂无可选项" },
		placeholder: {},
		single: { type: Boolean },
		disabled: { type: Boolean }
	},
	emits: ["change"],
	setup(e, { emit: t }) {
		let n = e, r = t, s = C(""), c = C(!1), u = C(), f = C(), m = !1, h = x(() => [...n.values.filter((e) => e !== "" && !n.options.some((t) => t.value === e)).map((e) => ({
			value: e,
			label: `当前值（${e}）`
		})), ...n.options]), y = x(() => {
			let e;
			if (n.country) try {
				e = new Intl.DisplayNames(["en"], { type: "region" });
			} catch {}
			return h.value.map((t) => {
				let n = "";
				if (e && /^[A-Za-z]{2}$/.test(t.value)) try {
					n = e.of(t.value.toUpperCase()) || "";
				} catch {}
				let r = t.value.replace(/::/g, " ");
				return {
					item: t,
					text: `${t.value} ${r} ${t.label} ${n} ${t.reason || ""}`.toLowerCase()
				};
			});
		}), S = x(() => {
			let e = s.value.trim().toLowerCase();
			if (!e) return h.value;
			if (n.country && /^[a-z]{2}$/.test(e)) {
				let t = h.value.find((t) => t.value.toLowerCase() === e);
				if (t) return n.single ? [t] : [t, ...y.value.filter(({ item: n, text: r }) => n.value !== t.value && r.includes(e)).map(({ item: e }) => e)];
			}
			let t = e.split(/\s+/), r = y.value.filter(({ text: e }) => t.every((t) => e.includes(t))).map(({ item: e }) => e), i = r.filter((t) => t.value.toLowerCase() === e || t.label.toLowerCase() === e);
			if (!i.length || i.length === r.length) return r;
			let a = new Set(i);
			return [...i, ...r.filter((e) => !a.has(e))];
		}), E = x(() => n.values.map((e) => h.value.find((t) => t.value === e)?.label || e).join("、") || n.emptyLabel), D = x(() => n.placeholder || (n.country ? "搜索国家名称或代码" : "搜索并筛选"));
		function O(e) {
			n.disabled || (n.single ? (r("change", [e]), c.value = !1) : e === "" ? r("change", []) : r("change", n.values.includes(e) ? n.values.filter((t) => t !== e) : [...n.values, e]));
		}
		function k(e) {
			return n.values.includes(e) || e === "" && n.values.length === 0;
		}
		function j(e) {
			e && (s.value = ""), c.value = e;
		}
		function M(e) {
			e.preventDefault(), u.value?.focus({ preventScroll: !0 });
		}
		function P(e) {
			if (e.key !== "Tab" || e.isComposing || e.altKey || e.ctrlKey || e.metaKey) return;
			let t = e.currentTarget;
			if (t.closest("dialog")) return;
			let n = t.querySelectorAll("input:not(:disabled), button:not(:disabled)"), r = e.shiftKey ? n[0] : n[n.length - 1];
			e.target === r && f.value && (e.stopPropagation(), e.shiftKey && e.preventDefault(), m = !0, f.value.focus({ preventScroll: !0 }), c.value = !1);
		}
		function F(e) {
			m && e.preventDefault(), m = !1;
		}
		l(() => n.disabled, (e) => {
			e && (c.value = !1);
		});
		function I(e) {
			if (e.isComposing) return;
			let t = e.currentTarget;
			if (e.target === u.value) {
				if (e.key === "Enter") {
					e.preventDefault();
					let t = S.value.find((e) => !e.disabled);
					t && O(t.value);
				} else if (["ArrowDown", "ArrowUp"].includes(e.key)) {
					e.preventDefault();
					let n = t.querySelectorAll("[data-choice]:not(:disabled)");
					n[e.key === "ArrowDown" ? 0 : n.length - 1]?.focus();
				}
				return;
			}
			if (![
				"ArrowDown",
				"ArrowUp",
				"ArrowLeft",
				"ArrowRight",
				"Home",
				"End"
			].includes(e.key)) return;
			let n = Array.from(t.querySelectorAll("[data-choice]:not(:disabled)")), r = n.indexOf(e.target);
			r < 0 || !n.length || (e.preventDefault(), n[e.key === "Home" ? 0 : e.key === "End" ? n.length - 1 : (r + (["ArrowUp", "ArrowLeft"].includes(e.key) ? -1 : 1) + n.length) % n.length]?.focus());
		}
		return (t, n) => (i(), g(N, {
			open: c.value,
			label: e.label,
			sheet: "",
			"keep-input": "",
			"onUpdate:open": j,
			onOpenAutoFocus: M,
			onCloseAutoFocus: F
		}, {
			trigger: a(() => [_("button", b({
				ref_key: "trigger",
				ref: f
			}, t.$attrs, {
				type: "button",
				class: "config-vue-picker",
				"aria-label": `${e.label}：${E.value}`,
				disabled: e.disabled,
				title: E.value
			}), v(E.value), 17, Ge)]),
			default: a(() => [_("div", b(typeof t.$attrs.id == "string" ? { "aria-labelledby": t.$attrs.id } : {}, {
				class: "config-vue-picker-menu",
				onKeydownCapture: P,
				onKeydown: I
			}), [
				T(_("input", {
					ref_key: "searchInput",
					ref: u,
					"onUpdate:modelValue": n[0] ||= (e) => s.value = e,
					type: "search",
					disabled: e.disabled,
					"aria-label": `搜索${e.label}`,
					placeholder: D.value
				}, null, 8, Ke), [[w, s.value]]),
				c.value && !e.single && e.values.length ? (i(), A("div", {
					key: 0,
					class: "config-vue-chips",
					"aria-label": e.country ? "已选国家，可点击移除" : `已选${e.label}，可点击移除`
				}, [(i(!0), A(p, null, o(e.values, (e) => (i(), A("button", {
					key: e,
					type: "button",
					class: "config-vue-chip",
					"aria-label": `移除 ${e}`,
					onClick: (t) => O(e)
				}, v(h.value.find((t) => t.value === e)?.label || e) + " × ", 9, Je))), 128))], 8, qe)) : d("", !0),
				c.value ? (i(), A("div", {
					key: 1,
					class: "config-vue-picker-options",
					"aria-label": e.label,
					role: "group"
				}, [(i(!0), A(p, null, o(S.value, (e) => (i(), A("button", {
					key: e.value,
					type: "button",
					"data-choice": "",
					disabled: e.disabled,
					"aria-pressed": k(e.value),
					title: e.reason,
					onClick: (t) => O(e.value)
				}, [_("span", Ze, v(k(e.value) ? "✓" : "○"), 1), _("span", Qe, v(e.label) + v(e.disabled && e.reason ? `（${e.reason}）` : ""), 1)], 8, Xe))), 128))], 8, Ye)) : d("", !0),
				c.value && !S.value.length ? (i(), A("p", $e, v(h.value.length ? e.emptySearchText : e.emptyOptionsText), 1)) : d("", !0)
			], 16)]),
			_: 1
		}, 8, ["open", "label"]));
	}
}), tt = ["aria-busy"], nt = [
	"aria-label",
	"aria-describedby",
	"disabled",
	"data-config-field-action"
], rt = ["id", "role"], it = /*#__PURE__*/ D(/* @__PURE__ */ n({
	__name: "ConfigFieldActions",
	props: {
		actions: {},
		fieldKey: {}
	},
	setup(e) {
		let t = e, n = { SALES_LIANDONG_TOKEN: {
			name: "liandongBrowserToken",
			label: "从浏览器获取",
			accessibleLabel: "从 Chrome 获取链动小铺 Token",
			loadingLabel: "获取中…",
			feedback: !0,
			run: () => t.actions.getLiandongBrowserToken()
		} }, r = x(() => n[t.fieldKey]), a = x(() => r.value ? t.actions.states[r.value.name] : null);
		return (t, n) => r.value && a.value ? (i(), A("div", {
			key: 0,
			class: "config-field-actions",
			"aria-busy": a.value.loading || a.value.posting
		}, [_("button", {
			type: "button",
			class: "btn",
			"aria-label": r.value.accessibleLabel,
			"aria-describedby": r.value.feedback && a.value.text ? `config-field-action-${e.fieldKey}-feedback` : void 0,
			disabled: a.value.loading || a.value.posting,
			"data-config-field-action": e.fieldKey,
			onClick: n[0] ||= (e) => r.value.run()
		}, v(a.value.loading || a.value.posting ? r.value.loadingLabel || "正在查询…" : r.value.label), 9, nt), r.value.feedback && a.value.text ? (i(), A("p", {
			key: 0,
			id: `config-field-action-${e.fieldKey}-feedback`,
			class: h(["config-field-action-feedback", a.value.error ? "config-vue-error" : "hint"]),
			role: a.value.error ? "alert" : "status"
		}, v(a.value.text), 11, rt)) : d("", !0)], 8, tt)) : d("", !0);
	}
}), [["__scopeId", "data-v-e565219c"]]), at = ["aria-busy"], ot = { class: "config-sub2api-input-row" }, st = [
	"id",
	"value",
	"aria-label",
	"aria-describedby"
], ct = ["disabled"], lt = ["id"], ut = {
	key: 0,
	class: "config-sub2api-search-row"
}, dt = {
	key: 0,
	class: "config-sub2api-search-count"
}, ft = {
	class: "config-multi-options-v2",
	"data-sub2api-monitor-group-options": "",
	role: "group",
	"aria-label": "选择异常巡检分组"
}, pt = [
	"data-sub2api-monitor-group-id",
	"checked",
	"onChange"
], mt = {
	key: 1,
	class: "config-setting-short-help-v2 config-sub2api-empty",
	"data-sub2api-monitor-group-empty": "",
	role: "status"
}, ht = ["id"], gt = /* @__PURE__ */ n({
	__name: "ConfigSub2ApiGroups",
	props: {
		id: {},
		label: {},
		value: {},
		actions: {}
	},
	emits: ["change"],
	setup(e, { emit: t }) {
		let n = e, r = t, a = C(""), s = x(() => [...new Set(n.value.split(/[,，\s]+/).filter(Boolean))]), c = x(() => n.actions.states.sub2apiGroups), l = x(() => [...n.actions.sub2apiGroups.value, ...s.value.filter((e) => !n.actions.sub2apiGroups.value.some((t) => t.value === e)).map((e) => ({
			value: e,
			label: `已配置分组（ID ${e}）`
		}))]), u = x(() => {
			let e = a.value.trim().toLowerCase();
			if (!e) return l.value;
			let t = e.split(/\s+/);
			return l.value.filter((e) => {
				let n = `${e.value} ${e.label}`.toLowerCase();
				return t.every((e) => n.includes(e));
			});
		}), f = x(() => s.value.length ? `当前选择分组 ID：${s.value.join("、")}。` : "当前选择全部分组（可查询分组后勾选，也可直接填写 ID）。");
		function m(e, t) {
			r("change", (t ? [...s.value, e] : s.value.filter((t) => t !== e)).join(","));
		}
		return (t, n) => (i(), A("div", {
			class: "config-sub2api-groups-v2",
			"data-sub2api-monitor-groups": "",
			"aria-busy": c.value.loading
		}, [
			_("div", ot, [_("input", {
				id: e.id,
				type: "text",
				"data-key": "SUB2API_MONITOR_GROUP_IDS",
				value: e.value,
				placeholder: "例如：17,18；留空扫描全部",
				"aria-label": e.label,
				"aria-describedby": `${e.id}-groups-help ${e.id}-groups-status`,
				autocomplete: "off",
				spellcheck: "false",
				onInput: n[0] ||= (e) => r("change", e.target.value)
			}, null, 40, st), _("button", {
				type: "button",
				class: "btn",
				"data-query-sub2api-groups": "",
				disabled: c.value.loading,
				onClick: n[1] ||= (t) => e.actions.querySub2ApiGroups()
			}, v(c.value.loading ? "正在查询…" : "查询分组"), 9, ct)]),
			_("p", {
				id: `${e.id}-groups-help`,
				class: "config-setting-short-help-v2"
			}, " 使用已保存的 Sub2API 连接查询；可多选，不选时扫描全部分组，修改后点击保存生效。 ", 8, lt),
			l.value.length ? (i(), A("div", ut, [T(_("input", {
				"onUpdate:modelValue": n[2] ||= (e) => a.value = e,
				type: "search",
				"data-sub2api-monitor-group-search": "",
				placeholder: "搜索分组名称或 ID",
				"aria-label": "搜索异常巡检分组",
				autocomplete: "off",
				spellcheck: "false"
			}, null, 512), [[w, a.value]]), a.value.trim() ? (i(), A("span", dt, " 匹配 " + v(u.value.length) + " / " + v(l.value.length), 1)) : d("", !0)])) : d("", !0),
			_("div", ft, [(i(!0), A(p, null, o(u.value, (e) => (i(), A("label", {
				key: e.value,
				class: h(["config-multi-option-v2", { "is-selected": s.value.includes(e.value) }])
			}, [_("input", {
				type: "checkbox",
				"data-sub2api-monitor-group-id": e.value,
				checked: s.value.includes(e.value),
				onChange: (t) => m(e.value, t.target.checked)
			}, null, 40, pt), _("span", null, v(e.label), 1)], 2))), 128))]),
			l.value.length && !u.value.length ? (i(), A("p", mt, " 未找到匹配分组 ")) : d("", !0),
			_("p", {
				id: `${e.id}-groups-status`,
				class: "config-setting-short-help-v2 config-sub2api-status",
				"data-sub2api-monitor-groups-status": "",
				role: "status",
				"aria-live": "polite"
			}, v(f.value), 9, ht)
		], 8, at));
	}
}), _t = { class: "config-vue-field-control" }, vt = {
	key: 0,
	class: "config-vue-readonly-note"
}, yt = {
	key: 1,
	class: "config-vue-readonly-note"
}, bt = ["disabled"], xt = {
	key: 1,
	class: "config-vue-composite"
}, St = [
	"id",
	"data-key",
	"value",
	"aria-label",
	"aria-invalid"
], Ct = [
	"value",
	"min",
	"step",
	"aria-label",
	"aria-invalid"
], wt = [
	"id",
	"data-key",
	"value",
	"aria-label",
	"aria-invalid",
	"aria-describedby",
	"disabled"
], Tt = [
	"value",
	"disabled",
	"title"
], Et = [
	"id",
	"data-key",
	"value",
	"aria-label",
	"aria-invalid",
	"aria-describedby",
	"placeholder"
], Dt = [
	"id",
	"data-key",
	"checked",
	"aria-label",
	"aria-invalid",
	"aria-describedby"
], Ot = {
	class: "config-vue-switch-text",
	"aria-hidden": "true"
}, kt = [
	"id",
	"data-key",
	"type",
	"value",
	"min",
	"max",
	"step",
	"placeholder",
	"aria-label",
	"aria-invalid",
	"aria-describedby"
], At = ["aria-label"], jt = {
	key: 3,
	class: "hint"
}, Mt = {
	key: 4,
	class: "hint",
	role: "status"
}, Nt = ["id"], Pt = /* @__PURE__ */ n({
	__name: "ConfigFieldControl",
	props: {
		owner: {},
		field: {},
		id: {},
		actions: {},
		legacy: { type: Boolean },
		readonly: { type: Boolean },
		value: { type: [
			String,
			Number,
			Boolean,
			null,
			Array
		] },
		error: {},
		accountCodex: { type: Boolean },
		composite: {},
		compositeActive: { type: Boolean },
		isCountry: { type: Boolean },
		multi: { type: Boolean },
		searchableSingleSelect: { type: Boolean },
		isCountryPicker: { type: Boolean },
		pickerDisabled: { type: Boolean },
		selectValue: {},
		list: {},
		options: {},
		hasSelect: { type: Boolean }
	},
	emits: [
		"set",
		"input",
		"normalizeText",
		"setList",
		"setCompositeMode",
		"setComposite",
		"clearSecret",
		"locateConcurrencyTasks"
	],
	setup(e, { emit: t }) {
		let n = t, r = ["SALES_LIANDONG_TOKEN"];
		return (t, a) => (i(), A("div", _t, [
			e.legacy ? (i(), A("p", vt, "兼容保留")) : e.accountCodex ? (i(), A("p", yt, v(k(Ee)(e.owner.field("CODEX_OAUTH_DRIVER")).find((t) => t.value === e.owner.readField("CODEX_OAUTH_DRIVER"))?.label || e.owner.readField("CODEX_OAUTH_DRIVER")) + " · 由注册主链路统一维护 ", 1)) : (i(), A("fieldset", {
				key: 2,
				disabled: e.readonly,
				class: h(["config-vue-control-group", {
					"has-multiline": e.field.type === "list_str_multiline",
					"has-secret": !!e.field.secret
				}])
			}, [e.field.key === "SUB2API_MONITOR_GROUP_IDS" && e.actions ? (i(), g(gt, {
				key: 0,
				id: e.id,
				label: e.field.label,
				value: String(e.value ?? ""),
				actions: e.actions,
				onChange: a[0] ||= (e) => n("set", e)
			}, null, 8, [
				"id",
				"label",
				"value",
				"actions"
			])) : ["PROXY_POOL_WAIT_TIMEOUT", "SMS_MAX_PRICE"].includes(e.field.key) ? (i(), A("div", xt, [_("select", {
				id: e.id,
				"data-key": e.field.key,
				value: e.composite.mode,
				"aria-label": e.field.key === "SMS_MAX_PRICE" ? "价格上限模式" : "领取等待模式",
				"aria-invalid": !!e.error,
				onChange: a[1] ||= (e) => n("setCompositeMode", e.target.value)
			}, [e.field.key === "PROXY_POOL_WAIT_TIMEOUT" ? (i(), A(p, { key: 0 }, [a[11] ||= _("option", { value: "continuous" }, "持续等待", -1), a[12] ||= _("option", { value: "timed" }, "限时等待", -1)], 64)) : (i(), A(p, { key: 1 }, [a[13] ||= _("option", { value: "unlimited" }, "不设上限", -1), a[14] ||= _("option", { value: "limited" }, "设上限", -1)], 64))], 40, St), e.compositeActive ? (i(), A("input", {
				key: 0,
				type: "number",
				value: e.composite.raw,
				min: e.field.key === "SMS_MAX_PRICE" ? 0 : 1,
				step: e.field.key === "SMS_MAX_PRICE" ? "0.001" : "1",
				"aria-label": e.field.key === "SMS_MAX_PRICE" ? "短信价格上限" : "限时等待秒数",
				"aria-invalid": !!e.error,
				onInput: a[2] ||= (t) => n("setComposite", {
					mode: e.composite.mode,
					raw: t.target.value
				})
			}, null, 40, Ct)) : d("", !0)])) : e.isCountry || e.multi || e.searchableSingleSelect ? (i(), g(et, {
				key: 2,
				id: e.id,
				"data-key": e.field.key,
				label: e.field.label,
				country: e.isCountryPicker,
				single: e.searchableSingleSelect,
				disabled: e.pickerDisabled,
				"aria-invalid": !!e.error,
				"aria-describedby": `${e.id}-help ${e.id}-error`,
				values: e.searchableSingleSelect ? [e.selectValue] : e.list,
				options: e.options,
				"empty-label": e.field.key === "PLAN_CHECK_COUNTRIES" ? "跟随注册国家" : e.field.key === "PROXY_POOL_COUNTRIES" ? "未选择额外预热国家" : "未选择",
				onChange: a[3] ||= (t) => e.searchableSingleSelect ? n("set", t[0] ?? "") : n("setList", t)
			}, null, 8, [
				"id",
				"data-key",
				"label",
				"country",
				"single",
				"disabled",
				"aria-invalid",
				"aria-describedby",
				"values",
				"options",
				"empty-label"
			])) : e.hasSelect ? (i(), A("select", {
				key: 3,
				id: e.id,
				"data-key": e.field.key,
				value: e.selectValue,
				"aria-label": e.field.label,
				"aria-invalid": !!e.error,
				"aria-describedby": `${e.id}-help ${e.id}-error`,
				disabled: e.options.length === 1 || e.options.every((e) => e.disabled),
				onChange: a[4] ||= (e) => n("set", e.target.value)
			}, [(i(!0), A(p, null, o(e.options, (e) => (i(), A("option", {
				key: e.value,
				value: e.value,
				disabled: e.disabled,
				title: e.reason
			}, v(e.label) + v(e.disabled && e.reason ? `（${e.reason}）` : ""), 9, Tt))), 128))], 40, wt)) : e.field.type === "list_str_multiline" ? (i(), A("textarea", {
				key: 4,
				id: e.id,
				"data-key": e.field.key,
				value: e.list.join("\n"),
				"aria-label": e.field.label,
				"aria-invalid": !!e.error,
				"aria-describedby": `${e.id}-help ${e.id}-error`,
				placeholder: e.field.secret ? "留空保留已有值" : "每行一条，可留空",
				onInput: a[5] ||= (e) => n("input", e)
			}, null, 40, Et)) : e.field.type === "bool" ? (i(), A("label", {
				key: 5,
				class: h(["config-vue-switch", { "is-checked": !!e.value }])
			}, [_("input", {
				id: e.id,
				"data-key": e.field.key,
				type: "checkbox",
				role: "switch",
				checked: !!e.value,
				"aria-label": e.field.label,
				"aria-invalid": !!e.error,
				"aria-describedby": `${e.id}-help ${e.id}-error`,
				onInput: a[6] ||= (e) => n("input", e)
			}, null, 40, Dt), _("span", Ot, v(e.value ? "已开启" : "已关闭"), 1)], 2)) : (i(), A("input", {
				key: 6,
				id: e.id,
				"data-key": e.field.key,
				type: ["int", "float"].includes(e.field.type) ? "number" : e.field.secret ? "password" : "text",
				value: e.value ?? "",
				min: e.field.range?.min ?? e.field.min,
				max: e.field.range?.max ?? e.field.max,
				step: e.field.type === "int" ? "1" : e.field.type === "float" ? "0.1" : void 0,
				placeholder: e.field.secret ? "留空保留已有值" : "可留空",
				autocomplete: "off",
				"aria-label": e.field.label,
				"aria-invalid": !!e.error,
				"aria-describedby": `${e.id}-help ${e.id}-error`,
				onInput: a[7] ||= (e) => n("input", e),
				onChange: a[8] ||= (e) => n("normalizeText", e)
			}, null, 40, kt)), e.field.secret ? (i(), A("button", {
				key: 7,
				type: "button",
				class: "config-vue-secret-clear",
				"aria-label": `明确清除${e.field.label}`,
				onClick: a[9] ||= (e) => n("clearSecret")
			}, " 清除 ", 8, At)) : d("", !0)], 10, bt)),
			e.accountCodex ? (i(), A("p", jt, " 注册和账号补全共用同一套 Codex OAuth 执行方式，请到注册主链路修改。 ")) : d("", !0),
			e.field.reason ? (i(), A("p", Mt, v(e.field.reason), 1)) : d("", !0),
			e.error ? (i(), A("p", {
				key: 5,
				id: `${e.id}-error`,
				class: "config-vue-error",
				role: "alert"
			}, v(e.error), 9, Nt)) : d("", !0),
			e.actions && r.includes(e.field.key) ? (i(), g(it, {
				key: 6,
				actions: e.actions,
				"field-key": e.field.key
			}, null, 8, ["actions", "field-key"])) : d("", !0),
			e.actions && e.field.group === "并发控制" && e.field.key !== "GLOBAL_TASK_WORKERS" ? (i(), A("button", {
				key: 7,
				type: "button",
				class: "config-vue-locate-btn",
				onClick: a[10] ||= (e) => n("locateConcurrencyTasks")
			}, " 定位任务 ")) : d("", !0)
		]));
	}
});
// src/features/config/useConfigFieldHelp.ts
function Ft(e) {
	let t = x(() => {
		let t = e.field.help;
		if (!t || !/[;；]/.test(t) || !/[A-Za-z0-9_]+=/.test(t)) return null;
		let n = t.split(/([;；])/), r = [], i = 0;
		for (let e = 0; e < n.length; e += 2) {
			let t = n[e] ?? "", a = n[e + 1] ?? "", o = t.match(/^(\s*)([A-Za-z0-9_.-]+)=([\s\S]*)$/);
			o ? (i++, r.push({
				leading: o[1] ?? "",
				key: o[2] ?? "",
				val: o[3] ?? "",
				raw: "",
				sep: a
			})) : (t || a) && r.push({
				leading: "",
				key: "",
				val: "",
				raw: t,
				sep: a
			});
		}
		return i >= 2 ? r : null;
	}), n = [
		"重启",
		"默认关闭",
		"默认开启",
		"高风险",
		"不可",
		"必须",
		"仅保存",
		"留空"
	], r = x(() => (e.field.help || "").trim()), i = x(() => n.some((e) => r.value.includes(e)) ? 72 : 40), a = x(() => {
		let e = r.value, t = i.value;
		if (e.length <= t) return e;
		let n = e.slice(0, t), a = Math.max(...[
			"。",
			"；",
			"，",
			"、"
		].map((e) => n.lastIndexOf(e))), o = a >= Math.min(18, Math.floor(t / 2)) ? a + 1 : t, s = e.slice(0, o).replace(/[，、；：\s]+$/, "");
		return `${s}${s.length < e.length ? "…" : ""}`;
	}), o = x(() => {
		let e = t.value;
		if (!e) return "";
		if (e.some((e) => !e.key && e.raw.trim())) return a.value;
		let n = e.map((e) => e.key).filter(Boolean), r = n.length >= 2 && n.every((e) => ["true", "false"].includes(e.toLowerCase()));
		return n.length >= 2 && !r ? n.join(" / ") : a.value;
	});
	return {
		structuredHelp: t,
		showStructuredFull: x(() => !!t.value && r.value.length <= i.value),
		compactHelp: x(() => t.value ? o.value : a.value)
	};
}
// src/features/config/ConfigFieldHelp.vue?vue&type=script&setup=true&lang.ts
var It = ["id"], Lt = {
	key: 0,
	class: "config-hint-sep"
}, Rt = { class: "config-hint-key" }, zt = { class: "config-hint-val" }, Bt = {
	key: 2,
	class: "config-hint-sep"
}, Vt = /* @__PURE__ */ n({
	__name: "ConfigFieldHelp",
	props: {
		field: {},
		id: {}
	},
	setup(e) {
		let { structuredHelp: t, showStructuredFull: n, compactHelp: r } = Ft(e);
		return (a, s) => e.field.help ? (i(), A("p", {
			key: 0,
			id: `${e.id}-help`,
			class: h(["hint", { "is-structured-hint": k(n) }])
		}, [k(n) ? (i(!0), A(p, { key: 0 }, o(k(t), (e, t) => (i(), A("span", {
			key: t,
			class: h(["config-hint-segment", { "is-plain": !e.key }])
		}, [e.key ? (i(), A(p, { key: 0 }, [
			e.leading ? (i(), A("span", Lt, v(e.leading), 1)) : d("", !0),
			_("span", Rt, v(e.key), 1),
			s[0] ||= _("span", { class: "config-hint-eq" }, "=", -1),
			_("span", zt, v(e.val), 1)
		], 64)) : (i(), A(p, { key: 1 }, [j(v(e.raw), 1)], 64)), e.sep ? (i(), A("span", Bt, v(e.sep), 1)) : d("", !0)], 2))), 128)) : (i(), A(p, { key: 1 }, [j(v(k(r)), 1)], 64))], 10, It)) : d("", !0);
	}
});
// src/features/config/configFieldValue.ts
function Ht(e) {
	let t = x(() => e.owner.readField(e.field.key)), n = x(() => `config-field-${e.field.key}`), r = x(() => e.owner.fieldErrors[e.field.key] || ""), i = x(() => !!e.field.readonly || e.field.editable === !1 || !!e.field.disable_enable && !t.value), a = x(() => [
		"PROXY_POOL_COUNTRIES",
		"PLAN_CHECK_COUNTRIES",
		"REGISTRATION_COUNTRY"
	].includes(e.field.key)), o = x(() => [
		"EMAIL_SOURCE",
		"ROXY_RANDOM_OS_CHOICES",
		"BROWSER_DATA_SAVER_AUTH_FLOWS",
		"BROWSER_DATA_SAVER_BLOCKED_RESOURCE_TYPES"
	].includes(e.field.key) || e.field.type === "list_str_multiline" && !!(e.field.options?.length || e.field.csv_options?.length)), s = x(() => e.owner.readComposite(e.field.key) || (e.field.key === "PROXY_POOL_WAIT_TIMEOUT" ? {
		mode: Number(t.value) > 0 ? "timed" : "continuous",
		raw: Number(t.value) > 0 ? String(t.value) : ""
	} : {
		mode: String(t.value ?? "").trim() ? "limited" : "unlimited",
		raw: String(t.value ?? "")
	})), c = x(() => ["timed", "limited"].includes(s.value.mode)), l = x(() => e.owner.isDirty(e.field.key) ? e.field.secret && e.owner.secretDraft(e.field.key).mode === "clear" ? "待清除" : "待保存" : e.field.invalid_env ? "配置值无效，未生效" : e.field.secret ? e.field.configured ? "密钥已配置" : "未配置" : e.field.restart ? "已配置 · 需重启" : ""), u = x(() => e.owner.isDirty(e.field.key) ? e.field.secret && e.owner.secretDraft(e.field.key).mode === "clear" ? "is-clear" : "is-pending" : e.field.invalid_env ? "is-error" : e.field.secret ? e.field.configured ? "is-configured" : "is-unconfigured" : e.field.restart ? "is-restart" : ""), d = x(() => e.field.key === "ACCOUNT_CODEX_DRIVER"), f = x(() => e.field.type === "bool" && !e.legacy && !d.value);
	function p(t) {
		e.owner.setComposite(e.field.key, {
			mode: t,
			raw: s.value.raw || (["timed", "limited"].includes(t) ? e.field.key === "SMS_MAX_PRICE" ? "0.1" : "60" : "")
		});
	}
	function m(t) {
		e.owner.setField(e.field.key, t), e.field.key === "CODEX_OAUTH_DRIVER" && e.owner.field("ACCOUNT_CODEX_DRIVER") && e.owner.setField("ACCOUNT_CODEX_DRIVER", t);
	}
	function h(t) {
		let n = t.target, r = e.field.type;
		if (r === "bool") m(n.checked);
		else if (r === "list_str_multiline") {
			let e = n.value.split(a.value ? /[,\n\s]+/ : /\n/).map((e) => e.trim()).filter(Boolean);
			m(a.value ? [...new Set(e.map((e) => e.toUpperCase()))] : e);
		} else m(r === "int" || r === "float" ? e.field.group === "并发控制" ? n.value : n.value === "" ? null : Number(n.value) : n.value);
	}
	function g(t) {
		if (e.field.type !== "str" || e.field.secret) return;
		let n = t.target.value.trim();
		m([
			"",
			"-",
			"—",
			"无",
			"空",
			"none",
			"null",
			"n/a",
			"na",
			"未设置",
			"未配置"
		].includes(n.toLowerCase()) ? "" : n);
	}
	function _(t) {
		m([
			"EMAIL_SOURCE",
			"ROXY_RANDOM_OS_CHOICES",
			"REGISTRATION_COUNTRY"
		].includes(e.field.key) ? t.join(",") : t);
	}
	return {
		value: t,
		id: n,
		error: r,
		readonly: i,
		countryList: a,
		multi: o,
		composite: s,
		compositeActive: c,
		status: l,
		statusTone: u,
		accountCodex: d,
		isSwitch: f,
		setCompositeMode: p,
		set: m,
		input: h,
		normalizeText: g,
		setList: _
	};
}
// src/features/config/useConfigFieldOptions.ts
var Ut, Wt = /* @__PURE__ */ new Map(), Gt = /* @__PURE__ */ new Map();
function Kt(e) {
	let t = Wt.get(e);
	if (t !== void 0) return t;
	let n;
	try {
		Ut ??= new Intl.DisplayNames(["zh-CN"], { type: "region" }), n = `${Ut.of(e) || e} · ${e}`;
	} catch {
		n = e;
	}
	return Wt.set(e, n), n;
}
function qt(e, t) {
	if (t && Object.keys(t).length > 0) return e.map((e) => {
		let n = t[e];
		return {
			value: e,
			label: n ? `${n} · ${e}` : Kt(e)
		};
	});
	let n = e.join(","), r = Gt.get(n);
	return r || (Gt.size >= 16 && Gt.clear(), r = e.map((e) => ({
		value: e,
		label: Kt(e)
	})), Gt.set(n, r)), r;
}
function Jt(e, t) {
	let { value: n, readonly: r, countryList: i, multi: a } = t, o = x(() => i.value && !!e.field.country_codes?.length), s = x(() => [
		"PROXY_POOL_DEFAULT_COUNTRY",
		"REGISTRATION_COUNTRY",
		"ACCOUNT_AT_REFRESH_COUNTRY"
	].includes(e.field.key) && !!e.field.country_codes?.length), c = x(() => Ee(e.field)), l = x(() => {
		let t = ["EMAIL_SOURCE", "ROXY_RANDOM_OS_CHOICES"].includes(e.field.key) ? /[,\n]+/ : o.value || a.value ? /[,\n\s]+/ : /\n/, r = (Array.isArray(n.value) ? n.value : String(n.value ?? "").split(t)).map((e) => e.trim()).filter(Boolean), s = i.value ? [...new Set(r.map((e) => e.toUpperCase()))] : r;
		return e.field.key === "EMAIL_SOURCE" && Array.isArray(e.field.options) ? s.filter((e) => c.value.some((t) => t.value === e)) : s;
	}), u = x(() => {
		let t = o.value || s.value ? qt(e.field.country_codes || [], e.field.country_names) : c.value;
		return !t.length && e.field.csv_options && (t = e.field.csv_options.map((e) => ({
			value: e,
			label: e
		}))), e.field.key === "ACCOUNT_LIVE_CHECK_DRIVER" && !e.owner.readField("ACCOUNT_LIVE_CHECK_BROWSER_ENABLED") && (t = t.filter((e) => e.value !== "browser_roxy" || e.disabled)), ["ACCOUNT_AT_REFRESH_COUNTRY", "PLAN_CHECK_COUNTRIES"].includes(e.field.key) && (t = [{
			value: "",
			label: "跟随注册国家"
		}, ...t]), t;
	}), d = x(() => {
		let t = e.field.key === "REGISTRATION_DRIVER" ? De(n.value) : String(n.value ?? "");
		return u.value.find((e) => e.value.toLowerCase() === t.trim().toLowerCase())?.value ?? t;
	}), f = x(() => {
		let e = u.value, t = d.value;
		return !a.value && !o.value && t && !e.some((e) => e.value === t) ? [{
			value: t,
			label: `当前配置（${t}）`
		}, ...e] : e;
	}), p = x(() => s.value || !!e.field.options?.length), m = x(() => !a.value && !o.value && p.value && (s.value || f.value.length >= 5));
	return {
		isCountry: o,
		singleCountry: s,
		parsedSchemaOptions: c,
		list: l,
		baseOptions: u,
		selectValue: d,
		options: f,
		hasSelect: p,
		searchableSingleSelect: m,
		isCountryPicker: x(() => o.value || s.value || ["PROXY_1024_REGION", "BROWSER_LOCALE_PROFILE"].includes(e.field.key)),
		pickerDisabled: x(() => r.value || m.value && (f.value.length <= 1 || f.value.every((e) => e.disabled)))
	};
}
// src/features/config/ConfigField.vue?vue&type=script&setup=true&lang.ts
var Yt = ["data-config-setting"], Xt = { class: "config-vue-field-copy" }, Zt = { class: "config-vue-field-name" }, Qt = { class: "config-vue-field-title" }, $t = ["for", "title"], en = ["title"], U = /* @__PURE__ */ n({
	__name: "ConfigField",
	props: {
		owner: {},
		field: {},
		actions: {},
		legacy: { type: Boolean }
	},
	setup(e) {
		let t = e, n = Ht(t), { value: r, id: a, error: o, readonly: s, multi: l, composite: u, compositeActive: f, status: p, statusTone: m, accountCodex: g, isSwitch: y, setCompositeMode: b, set: x, input: S, normalizeText: C, setList: w } = n, { isCountry: T, list: E, selectValue: D, options: O, hasSelect: j, searchableSingleSelect: M, isCountryPicker: N, pickerDisabled: P } = Jt(t, n);
		return (t, n) => (i(), A("div", {
			class: h(["config-vue-field", {
				"is-invalid": k(o),
				"is-dirty": e.owner.isDirty(e.field.key),
				"is-switch": k(y),
				"is-readonly": k(s) || e.legacy || k(g),
				"is-secret": !!e.field.secret
			}]),
			"data-config-setting": e.field.key
		}, [_("div", Xt, [_("div", Zt, [_("span", Qt, [_("label", {
			for: k(a),
			title: e.field.key
		}, v(e.field.label || e.field.key), 9, $t), e.field.label && e.field.label !== e.field.key ? (i(), A("code", {
			key: 0,
			title: e.field.key
		}, v(e.field.key), 9, en)) : d("", !0)]), k(p) ? (i(), A("span", {
			key: 0,
			class: h(["config-vue-field-status", k(m)]),
			role: "status"
		}, v(k(p)), 3)) : d("", !0)]), c(Vt, {
			field: e.field,
			id: k(a)
		}, null, 8, ["field", "id"])]), c(Pt, {
			owner: e.owner,
			field: e.field,
			id: k(a),
			actions: e.actions,
			legacy: e.legacy,
			readonly: k(s),
			value: k(r),
			error: k(o),
			"account-codex": k(g),
			composite: k(u),
			"composite-active": k(f),
			"is-country": k(T),
			multi: k(l),
			"searchable-single-select": k(M),
			"is-country-picker": k(N),
			"picker-disabled": k(P),
			"select-value": k(D),
			list: k(E),
			options: k(O),
			"has-select": k(j),
			onSet: k(x),
			onInput: k(S),
			onNormalizeText: k(C),
			onSetList: k(w),
			onSetCompositeMode: k(b),
			onSetComposite: n[0] ||= (t) => e.owner.setComposite(e.field.key, t),
			onClearSecret: n[1] ||= (t) => e.owner.clearSecret(e.field.key),
			onLocateConcurrencyTasks: n[2] ||= (t) => e.actions.locateConcurrencyTasks(e.field.key)
		}, null, 8, [
			"owner",
			"field",
			"id",
			"actions",
			"legacy",
			"readonly",
			"value",
			"error",
			"account-codex",
			"composite",
			"composite-active",
			"is-country",
			"multi",
			"searchable-single-select",
			"is-country-picker",
			"picker-disabled",
			"select-value",
			"list",
			"options",
			"has-select",
			"onSet",
			"onInput",
			"onNormalizeText",
			"onSetList",
			"onSetCompositeMode"
		])], 10, Yt));
	}
}), tn = { class: "config-tool-picker-group" }, nn = { class: "config-tool-controls config-tool-controls--roxy" }, rn = ["disabled"], an = ["disabled"], on = {
	key: 0,
	class: "config-tool-notice",
	role: "status"
}, sn = /*#__PURE__*/ D(/* @__PURE__ */ n({
	__name: "ConfigRoxyTool",
	props: {
		busy: { type: Boolean },
		state: {},
		presentation: {}
	},
	emits: [
		"select",
		"load",
		"save"
	],
	setup(e, { emit: t }) {
		let n = e, r = t, { workspaceSelection: a, roxyWorkspaceOptions: o, roxyEmptyLabel: s, selectedWorkspace: l, unavailable: u } = n.presentation;
		return (t, n) => (i(), A(p, null, [
			n[4] ||= _("div", { class: "config-tool-head" }, [_("strong", null, "团队 / 项目选择"), _("p", { class: "hint" }, "获取已保存连接中的团队与项目，选择后单独保存。")], -1),
			_("div", tn, [n[3] ||= _("span", { class: "config-tool-field-label" }, "团队 / 项目", -1), _("div", nn, [
				c(et, {
					class: "config-roxy-picker",
					"data-roxy-workspace-picker": "",
					label: "团队 / 项目",
					single: "",
					disabled: e.busy || !!k(u),
					values: k(l) ? [k(a)] : [],
					options: k(o),
					"empty-label": k(s),
					"empty-options-text": "请先点击「获取团队」加载列表",
					placeholder: "搜索团队、项目名称或 ID",
					onChange: n[0] ||= (e) => r("select", e)
				}, null, 8, [
					"disabled",
					"values",
					"options",
					"empty-label"
				]),
				_("button", {
					type: "button",
					class: "btn",
					"data-config-action": "load-roxy",
					disabled: e.busy || !!k(u),
					onClick: n[1] ||= (e) => r("load")
				}, v(e.state.loading ? "正在获取…" : "获取团队"), 9, rn),
				_("button", {
					type: "button",
					class: "btn primary",
					"data-config-action": "save-roxy",
					disabled: e.busy || !k(l) || !!k(u),
					onClick: n[2] ||= (e) => r("save")
				}, v(e.state.posting ? "正在保存…" : "保存选择"), 9, an)
			])]),
			k(u) ? (i(), A("p", on, v(k(u)), 1)) : d("", !0)
		], 64));
	}
}), [["__scopeId", "data-v-cab25981"]]), cn = { class: "config-tool-controls" }, ln = ["disabled"], un = {
	key: 1,
	class: "config-tool-head config-tool-head--inline"
}, dn = ["disabled"], fn = /*#__PURE__*/ D(/* @__PURE__ */ n({
	__name: "ConfigConnectionTool",
	props: {
		tool: {},
		busy: { type: Boolean }
	},
	emits: ["testProxy", "testButler"],
	setup(e, { emit: t }) {
		let n = t;
		return (t, r) => e.tool === "proxy" ? (i(), A(p, { key: 0 }, [r[2] ||= _("div", { class: "config-tool-head" }, [_("strong", null, "代理供应商本地联调"), _("p", { class: "hint" }, "会实际提取并检测 1 个 IP，可能产生少量流量或配额消耗。API 请求会绕过系统代理。")], -1), _("div", cn, [_("button", {
			type: "button",
			class: "btn",
			"data-config-action": "test-proxy",
			disabled: e.busy,
			onClick: r[0] ||= (e) => n("testProxy")
		}, v(e.busy ? "正在测试…" : "提取并测试 1 个 IP"), 9, ln)])], 64)) : (i(), A("div", un, [r[3] ||= _("strong", null, "Email Butler 连接与权限", -1), _("button", {
			type: "button",
			class: "btn",
			"data-config-action": "test-butler",
			disabled: e.busy,
			onClick: r[1] ||= (e) => n("testButler")
		}, v(e.busy ? "正在检测…" : "测试连接与权限"), 9, dn)]));
	}
}), [["__scopeId", "data-v-c2f2a21e"]]), W = (e) => e && typeof e == "object" && !Array.isArray(e) ? e : {}, G = (e, t = "—") => typeof e == "string" || typeof e == "number" ? String(e) : t, pn = (e) => Array.isArray(e) ? e.map(W) : [], mn = (e) => {
	let t = W(e), n = G(t.code || t.reason || e), r = t.occupied != null && t.limit != null ? `（${t.occupied}/${t.limit}）` : "", i = {
		global_capacity: "等待全局空位",
		type_capacity: "等待本类空位",
		batch_capacity: "等待当前批次空位",
		account_busy: "账号正由其他任务使用",
		email_busy: "邮箱资源忙碌",
		runtime_not_ready: "执行服务尚未就绪",
		concurrency_policy_migration_required: "等待配置并发迁移策略",
		not_due: "等待下次平台查询",
		fairness_turn: "等待公平调度轮次",
		executor_capacity: "等待执行承载空位",
		resource_capacity: "等待业务资源空位",
		scheduler_store_unavailable: "调度存储暂不可用",
		permit_owner_lost: "执行许可归属已变化",
		execution_active: "上一执行仍在退出或清理"
	};
	return i[n] ? i[n] + r : `调度等待原因未登记（${n || "缺少原因代码"}）`;
}, hn = { class: "config-tool-controls" }, gn = ["disabled"], _n = ["disabled"], vn = { class: "config-tool-facts" }, yn = /*#__PURE__*/ D(/* @__PURE__ */ n({
	__name: "ConfigSentinelTool",
	props: {
		busy: { type: Boolean },
		state: {},
		presentation: {}
	},
	emits: ["check", "refresh"],
	setup(e, { emit: t }) {
		let n = e, r = t, { candidate: a, builtin: o, comparison: s, staticStatus: c, checkedAt: l } = n.presentation;
		return (t, n) => (i(), A(p, null, [
			n[8] ||= _("div", { class: "config-tool-head" }, [_("strong", null, "Sentinel 检查"), _("p", { class: "hint" }, "手动获取候选资源；不自动切换现用版本。")], -1),
			_("div", hn, [_("button", {
				type: "button",
				class: "btn",
				"data-config-action": "check-sentinel",
				disabled: e.busy || !!e.state.snapshot?.running,
				onClick: n[0] ||= (e) => r("check")
			}, v(e.state.posting || e.state.snapshot?.running ? "检查中…" : "检查 Sentinel 更新"), 9, gn), _("button", {
				type: "button",
				class: "btn",
				disabled: e.busy,
				onClick: n[1] ||= (e) => r("refresh")
			}, "刷新状态", 8, _n)]),
			_("dl", vn, [
				_("div", null, [n[2] ||= _("dt", null, "当前内置版本", -1), _("dd", null, v(k(G)(k(o).version, "读取后显示")), 1)]),
				_("div", null, [n[3] ||= _("dt", null, "发现版本", -1), _("dd", null, v(k(G)(k(a).version, "尚未发现")), 1)]),
				_("div", null, [n[4] ||= _("dt", null, "上次检查时间", -1), _("dd", null, v(k(l)), 1)]),
				_("div", null, [n[5] ||= _("dt", null, "版本比较", -1), _("dd", null, v(k(s)), 1)]),
				_("div", null, [n[6] ||= _("dt", null, "generic 静态检查", -1), _("dd", null, v(k(c)(k(a).generic_status)), 1)]),
				_("div", null, [n[7] ||= _("dt", null, "Proto2 静态检查", -1), _("dd", null, v(k(c)(k(a).proto2_status)), 1)])
			])
		], 64));
	}
}), [["__scopeId", "data-v-db88445a"]]), bn = { class: "config-tool-controls" }, xn = ["disabled"], Sn = ["disabled"], Cn = { class: "config-tool-controls" }, wn = ["disabled"], Tn = ["disabled"], En = /*#__PURE__*/ D(/* @__PURE__ */ n({
	__name: "ConfigIntegrationCheckTool",
	props: {
		tool: {},
		busy: { type: Boolean }
	},
	emits: [
		"refreshSub2Api",
		"checkSub2Api",
		"refreshC2a",
		"checkC2a"
	],
	setup(e, { emit: t }) {
		let n = t;
		return (t, r) => e.tool === "sub2api" ? (i(), A(p, { key: 0 }, [r[4] ||= _("div", { class: "config-tool-head" }, [_("strong", null, "Sub2API 同步与巡检"), _("p", { class: "hint" }, " 使用已保存配置检查远端异常账号；巡检开关、间隔和冷却在「系统与维护 → 定时任务 → Sub2API 同步与异常巡检」维护，巡检范围在本页「巡检范围」维护。修复进度可在任务中心查看。 ")], -1), _("div", bn, [_("button", {
			type: "button",
			class: "btn",
			disabled: e.busy,
			onClick: r[0] ||= (e) => n("refreshSub2Api")
		}, "查看状态", 8, xn), _("button", {
			type: "button",
			class: "btn",
			"data-config-action": "check-sub2api",
			disabled: e.busy,
			onClick: r[1] ||= (e) => n("checkSub2Api")
		}, " 立即巡检 ", 8, Sn)])], 64)) : (i(), A(p, { key: 1 }, [r[5] ||= _("div", { class: "config-tool-head" }, [_("strong", null, "C2A 同步与巡检"), _("p", { class: "hint" }, " 立即巡检使用已保存的 C2A 配置；巡检开关、间隔和冷却在「系统与维护 → 定时任务 → C2A 异常巡检」维护。扫描和修复任务可在任务中心查看。 ")], -1), _("div", Cn, [_("button", {
			type: "button",
			class: "btn",
			disabled: e.busy,
			onClick: r[2] ||= (e) => n("refreshC2a")
		}, "查看状态", 8, wn), _("button", {
			type: "button",
			class: "btn",
			"data-config-action": "check-c2a",
			disabled: e.busy,
			onClick: r[3] ||= (e) => n("checkC2a")
		}, " 立即巡检 ", 8, Tn)])], 64));
	}
}), [["__scopeId", "data-v-18e1f663"]]), Dn = { class: "config-tool-head config-tool-head--inline" }, On = { class: "config-tool-controls" }, kn = ["disabled"], An = ["disabled"], jn = {
	key: 0,
	class: "hint"
}, Mn = {
	key: 1,
	class: "config-tool-notice config-action-error",
	role: "alert"
}, Nn = ["disabled"], Pn = {
	key: 2,
	class: "config-migration-preview"
}, Fn = { class: "config-tool-controls" }, In = ["disabled"], Ln = {
	key: 3,
	class: "config-concurrency-types"
}, Rn = { class: "config-concurrency-metrics" }, zn = { key: 0 }, Bn = { key: 1 }, Vn = ["onClick"], Hn = {
	key: 4,
	class: "config-concurrency-extra"
}, Un = /*#__PURE__*/ D(/* @__PURE__ */ n({
	__name: "ConfigConcurrencyTool",
	props: {
		busy: { type: Boolean },
		state: {},
		presentation: {}
	},
	emits: [
		"refresh",
		"refreshDetails",
		"loadPreview",
		"applyPreview",
		"locateTasks"
	],
	setup(e, { emit: t }) {
		let n = e, r = t, { concurrencyTypes: a, details: s, preview: c, globalLimit: l, isTypeLimitedByGlobal: u } = n.presentation;
		return (t, n) => (i(), A(p, null, [
			_("div", Dn, [n[4] ||= _("strong", null, "并发运行状态", -1), _("div", On, [_("button", {
				type: "button",
				class: "btn",
				disabled: e.busy,
				onClick: n[0] ||= (e) => r("refresh")
			}, "刷新状态", 8, kn), _("button", {
				type: "button",
				class: "btn",
				disabled: e.busy,
				onClick: n[1] ||= (e) => r("refreshDetails")
			}, "查看附加限制", 8, An)])]),
			e.state.snapshot ? (i(), A("p", jn, " 部署范围 " + v(k(G)(k(W)(e.state.snapshot.scope).label || e.state.snapshot.scope, "当前部署")) + " · 策略版本 " + v(k(G)(e.state.snapshot.policy_revision)) + " · 观察时间 " + v(k(P)(e.state.snapshot.observed_at)), 1)) : d("", !0),
			n[5] ||= _("p", { class: "config-section-v2-subhelp" }, " 各类型上限是上限，不预留配额，合计可以超过全局。内部同步刷新 AT、查套餐与后处理归属自动巡检或注册父任务，复用父任务许可；独立子任务按实际动作重新排队。 ", -1),
			k(c).error ? (i(), A("div", Mn, [_("span", null, v(k(c).error), 1), _("button", {
				type: "button",
				class: "btn",
				disabled: k(c).loading,
				onClick: n[2] ||= (e) => r("loadPreview")
			}, " 重试迁移预览 ", 8, Nn)])) : d("", !0),
			k(c).snapshot?.migration_required || e.state.snapshot?.migration_required ? (i(), A("div", Pn, [
				_("p", null, " 新策略需要完整保存。历史账号池上限：" + v(k(G)(k(c).snapshot?.legacy_account_workers, "未记录")), 1),
				(i(!0), A(p, null, o(Array.isArray(k(c).snapshot?.notes) ? k(c).snapshot.notes : [], (e, t) => (i(), A("p", { key: t }, v(k(G)(e, "")), 1))), 128)),
				_("div", Fn, [_("button", {
					type: "button",
					class: "btn",
					disabled: !k(c).snapshot,
					onClick: n[3] ||= (e) => r("applyPreview")
				}, " 填入迁移建议 ", 8, In)])
			])) : d("", !0),
			k(a).length ? (i(), A("ul", Ln, [(i(!0), A(p, null, o(k(a), (e) => (i(), A("li", { key: k(G)(e.key) }, [_("div", null, [
				_("strong", null, v(k(G)(e.label || e.key)), 1),
				_("span", Rn, " 占用 " + v(e.occupied ?? 0) + " / " + v(e.limit ?? "—") + " · 排队 " + v(e.queued ?? 0) + v(e.draining ? " · 等待现有任务结束" : ""), 1),
				k(u)(e.config_key) ? (i(), A("small", zn, " 当前实际最多受全局 " + v(k(l)()) + " 限制；保存后的类型值仍会保留。 ", 1)) : d("", !0),
				Array.isArray(e.blocked_by) && e.blocked_by.length ? (i(), A("small", Bn, v(e.blocked_by.map(k(mn)).join("；")), 1)) : d("", !0)
			]), _("button", {
				type: "button",
				class: "btn",
				onClick: (t) => r("locateTasks", k(G)(e.config_key || e.key))
			}, " 定位任务 ", 8, Vn)]))), 128))])) : d("", !0),
			k(s).length ? (i(), A("ul", Hn, [(i(!0), A(p, null, o(k(s), (e, t) => (i(), A("li", { key: t }, v(e.label) + "：" + v(e.occupied) + " / " + v(e.limit), 1))), 128))])) : d("", !0),
			n[6] ||= _("details", { class: "config-concurrency-details-v2" }, [
				_("summary", null, "业务附加限制与计量说明"),
				_("p", { class: "hint" }, " 注册批次并发填写正整数，并与全局、类型限制同时生效。调试保留、停止清理和已预约执行仍计入占用。 "),
				_("p", { class: "hint" }, " 账号补全等待独立子任务时不重复占全局槽。邮箱导入按实际远端交接调用计数。Sub2API 远端账号并发属性在服务集成中维护。 ")
			], -1)
		], 64));
	}
}), [["__scopeId", "data-v-36662946"]]);
// src/features/config/tools/useConfigToolPresentation.ts
function Wn(e) {
	let t = x(() => e.actions.states[e.tool]), n = x(() => t.value.loading || t.value.posting), r = x(() => `${e.owner.readField("ROXY_WORKSPACE_ID") || ""}::${e.owner.readField("ROXY_PROJECT_ID") || ""}`), i = x(() => e.actions.roxyWorkspaces.value.map((e) => ({
		value: `${e.id}::${e.projectId}`,
		label: e.label
	}))), a = x(() => `当前团队：${e.owner.readField("ROXY_WORKSPACE_ID") || "未设置"}`);
	function o(t) {
		let n = t[0] || "", r = e.actions.roxyWorkspaces.value.find((e) => `${e.id}::${e.projectId}` === n);
		r && (e.owner.setField("ROXY_WORKSPACE_ID", r.id), e.owner.setField("ROXY_PROJECT_ID", r.projectId));
	}
	function s() {
		return e.actions.saveRoxySelection(String(e.owner.readField("ROXY_WORKSPACE_ID") || ""), String(e.owner.readField("ROXY_PROJECT_ID") || ""));
	}
	let c = x(() => e.actions.roxyWorkspaces.value.some((e) => `${e.id}::${e.projectId}` === r.value)), u = x(() => e.tool === "roxy" ? ["ROXY_WORKSPACE_ID", "ROXY_PROJECT_ID"].map((t) => e.owner.field(t)).find((e) => e?.readonly || e?.editable === !1) : void 0), d = x(() => u.value ? u.value.reason || "当前部署不可编辑 Roxy 团队与项目。" : ""), f;
	l(() => [e.tool, e.active], ([t, n]) => {
		f && e.actions.setVisible(f, !1), f = t === "sentinel" || t === "concurrency" ? t : void 0, f && e.actions.setVisible(f, n);
	}, { immediate: !0 }), y(() => {
		f && e.actions.setVisible(f, !1);
	});
	let p = x(() => W(t.value.snapshot?.candidate)), m = x(() => W(t.value.snapshot?.builtin)), h = x(() => ({
		not_checked: "尚未检查",
		same: "同当前一致",
		version_changed: "发现新版本",
		content_changed: "同版本内容变化",
		unknown: "暂无法比较"
	})[G(t.value.snapshot?.comparison)] || "暂无法比较"), g = (e) => e === "static_markers_present" ? "通过（未运行验证）" : e === "needs_adaptation" ? "需要适配" : "尚未检查", _ = x(() => {
		let e = Number(t.value.snapshot?.last_checked_at);
		return e > 0 && Number.isFinite(e) ? (/* @__PURE__ */ new Date(e * 1e3)).toLocaleString("zh-CN", { hour12: !1 }) : "尚未检查";
	}), v = x(() => pn(t.value.snapshot?.types)), b = x(() => pn(t.value.snapshot?.batches).map((e) => ({
		label: G(e.label || e.key || e.id || e.batch_id, "当前"),
		occupied: e.occupied ?? e.active ?? 0,
		limit: e.limit ?? "—"
	}))), S = x(() => e.actions.states.concurrencyPreview), C = () => W(t.value.snapshot?.global).limit;
	return {
		state: t,
		busy: n,
		selectWorkspaceValues: o,
		saveWorkspace: s,
		roxy: {
			workspaceSelection: r,
			roxyWorkspaceOptions: i,
			roxyEmptyLabel: a,
			selectedWorkspace: c,
			unavailable: d
		},
		sentinel: {
			candidate: p,
			builtin: m,
			comparison: h,
			staticStatus: g,
			checkedAt: _
		},
		concurrency: {
			concurrencyTypes: v,
			details: b,
			preview: S,
			globalLimit: C,
			isTypeLimitedByGlobal: (t) => Number(e.owner.readField(G(t))) > Number(C())
		}
	};
}
// src/features/config/ConfigActionTools.vue?vue&type=script&setup=true&lang.ts
var Gn = ["data-config-tool", "aria-busy"], Kn = /*#__PURE__*/ D(/* @__PURE__ */ n({
	__name: "ConfigActionTools",
	props: {
		owner: {},
		actions: {},
		tool: {},
		active: {
			type: Boolean,
			default: !0
		}
	},
	setup(e) {
		let { state: t, busy: n, roxy: r, sentinel: a, concurrency: o, selectWorkspaceValues: s, saveWorkspace: c } = Wn(e);
		return (l, u) => (i(), A("div", {
			class: "config-tool-panel-v2 config-action-tools",
			"data-config-tool": e.tool,
			"aria-busy": k(n)
		}, [e.tool === "roxy" ? (i(), g(sn, {
			key: 0,
			busy: k(n),
			state: k(t),
			presentation: k(r),
			onSelect: k(s),
			onLoad: u[0] ||= (t) => e.actions.loadRoxyWorkspaces(),
			onSave: k(c)
		}, null, 8, [
			"busy",
			"state",
			"presentation",
			"onSelect",
			"onSave"
		])) : e.tool === "proxy" || e.tool === "butler" ? (i(), g(fn, {
			key: 1,
			tool: e.tool,
			busy: k(n),
			onTestProxy: u[1] ||= (t) => e.actions.testProxy(),
			onTestButler: u[2] ||= (t) => e.actions.testButler()
		}, null, 8, ["tool", "busy"])) : e.tool === "sentinel" ? (i(), g(yn, {
			key: 2,
			busy: k(n),
			state: k(t),
			presentation: k(a),
			onCheck: u[3] ||= (t) => e.actions.checkSentinel(),
			onRefresh: u[4] ||= (t) => e.actions.refreshSentinel()
		}, null, 8, [
			"busy",
			"state",
			"presentation"
		])) : e.tool === "sub2api" || e.tool === "c2a" ? (i(), g(En, {
			key: 3,
			tool: e.tool,
			busy: k(n),
			onRefreshSub2Api: u[5] ||= (t) => e.actions.refreshSub2Api(),
			onCheckSub2Api: u[6] ||= (t) => e.actions.checkSub2Api(),
			onRefreshC2a: u[7] ||= (t) => e.actions.refreshC2a(),
			onCheckC2a: u[8] ||= (t) => e.actions.checkC2a()
		}, null, 8, ["tool", "busy"])) : e.tool === "concurrency" ? (i(), g(Un, {
			key: 4,
			busy: k(n),
			state: k(t),
			presentation: k(o),
			onRefresh: u[9] ||= (t) => e.actions.refreshConcurrency(),
			onRefreshDetails: u[10] ||= (t) => e.actions.refreshConcurrency({ details: !0 }),
			onLoadPreview: u[11] ||= (t) => e.actions.loadConcurrencyPreview(),
			onApplyPreview: u[12] ||= (t) => e.actions.applyConcurrencyPreview(),
			onLocateTasks: u[13] ||= (t) => e.actions.locateConcurrencyTasks(t)
		}, null, 8, [
			"busy",
			"state",
			"presentation"
		])) : d("", !0)], 8, Gn));
	}
}), [["__scopeId", "data-v-0b49242f"]]);
// src/features/config/useConfigSettingsPresentation.ts
function qn(e) {
	let t = /* @__PURE__ */ new Set([
		"PROXY_POOL_SOURCE",
		"PROXY_POOL_DEFAULT_COUNTRY",
		"PROXY_POOL",
		...["PROXY_1024_", "PROXY_711_"].flatMap((e) => [
			"API_URL",
			"PROTOCOL",
			"SESSION_MINUTES"
		].map((t) => `${e}${t}`))
	]), n = x(() => e.fields.filter((e) => t.has(e.key))), r = x(() => e.fields.filter((e) => !t.has(e.key)));
	function i(e, t = !1) {
		return e.type === "bool" && !t && e.key !== "ACCOUNT_CODEX_DRIVER";
	}
	function a(e, t = !1) {
		let n = [], r = [];
		for (let a of e) i(a, t) ? n.push(a) : r.push(a);
		return {
			switches: n,
			inputs: r
		};
	}
	return {
		proxyAdvanced: r,
		proxyPrimaryParts: x(() => a(n.value)),
		proxyAdvancedParts: x(() => a(r.value)),
		groupSections: x(() => {
			let t = e.current.domain === "代理与网络" && e.current.section === "高级兼容";
			return e.groups.map((e) => ({
				title: e.title,
				legacy: t,
				...a(e.fields, t)
			}));
		}),
		tool: x(() => e.current.domain === "RoxyBrowser" ? "roxy" : e.current.domain === "代理与网络" && e.current.section === "代理来源" && e.owner.readField("PROXY_POOL_SOURCE") !== "manual" ? "proxy" : e.current.domain === "邮箱 / OTP" && e.current.section === "Email Butler" ? "butler" : e.current.domain === "通用配置" ? "sentinel" : e.current.domain === "Sub2API" ? "sub2api" : e.current.domain === "C2A" ? "c2a" : e.current.domain === "并发控制" ? "concurrency" : null),
		poolRules: [
			[
				"注册与账号认证",
				"注册主链路的注册国家；账号认证沿用账号历史国家",
				"独占租约"
			],
			[
				"查询套餐",
				"业务国家顺序（逐国申请）",
				"按池用途策略复用"
			],
			[
				"查活",
				"账号历史国家；缺失时使用池默认国家",
				"认证链路保持同一线路"
			],
			[
				"刷新 AT",
				"优先使用独立的 AT 刷新国家；留空时跟随账号注册国家",
				"单次登录保持同线；网络故障换线重新登录"
			],
			[
				"补密码 / 2FA / 换绑 / Codex",
				"账号历史国家；缺失时使用池默认国家",
				"独占租约"
			]
		]
	};
}
// src/features/config/ConfigSettingsSection.vue?vue&type=script&setup=true&lang.ts
var Jn = ["data-config-section"], Yn = {
	key: 0,
	class: "config-vue-table-card"
}, Xn = { class: "config-vue-pool-rules" }, Zn = {
	key: 0,
	class: "config-vue-subblock config-vue-subblock--switches"
}, Qn = { class: "config-vue-switch-grid" }, $n = {
	key: 1,
	class: "config-vue-subblock config-vue-subblock--inputs"
}, er = { class: "config-vue-input-card" }, tr = ["open"], nr = { class: "config-vue-advanced-body" }, rr = {
	key: 0,
	class: "config-vue-subblock config-vue-subblock--switches"
}, ir = { class: "config-vue-switch-grid" }, ar = {
	key: 1,
	class: "config-vue-subblock config-vue-subblock--inputs"
}, or = { class: "config-vue-input-card" }, sr = { key: 0 }, cr = {
	key: 1,
	class: "config-vue-subblock config-vue-subblock--switches"
}, lr = { class: "config-vue-switch-grid" }, ur = {
	key: 2,
	class: "config-vue-subblock config-vue-subblock--inputs"
}, dr = { class: "config-vue-input-card" }, fr = {
	key: 3,
	class: "hint config-vue-section-note"
}, pr = {
	key: 4,
	class: "hint config-vue-section-note"
}, mr = /* @__PURE__ */ n({
	__name: "ConfigSettingsSection",
	props: {
		owner: {},
		current: {},
		fields: {},
		groups: {},
		actions: {},
		active: { type: Boolean },
		isSearching: { type: Boolean }
	},
	setup(e) {
		let { proxyAdvanced: t, proxyPrimaryParts: n, proxyAdvancedParts: r, groupSections: a, tool: s, poolRules: c } = qn(e);
		return (l, u) => (i(), A("section", {
			class: "config-vue-editor",
			"data-config-section": e.current.domain
		}, [
			e.current.domain === "代理与网络" && e.current.section === "任务用池" ? (i(), A("div", Yn, [_("table", Xn, [
				u[0] ||= _("caption", null, " 任务用池规则 ", -1),
				u[1] ||= _("thead", null, [_("tr", null, [
					_("th", null, "任务"),
					_("th", null, "国家需求"),
					_("th", null, "领取规则")
				])], -1),
				_("tbody", null, [(i(!0), A(p, null, o(k(c), (e) => (i(), A("tr", { key: e[0] }, [(i(!0), A(p, null, o(e, (e) => (i(), A("td", { key: e }, v(e), 1))), 128))]))), 128))])
			])])) : d("", !0),
			e.current.domain === "代理与网络" && e.current.section === "代理来源" ? (i(), A(p, { key: 1 }, [
				k(n).switches.length ? (i(), A("div", Zn, [_("div", Qn, [(i(!0), A(p, null, o(k(n).switches, (t) => (i(), g(U, {
					key: t.key,
					owner: e.owner,
					field: t,
					actions: e.actions
				}, null, 8, [
					"owner",
					"field",
					"actions"
				]))), 128))])])) : d("", !0),
				k(n).inputs.length ? (i(), A("div", $n, [_("div", er, [(i(!0), A(p, null, o(k(n).inputs, (t) => (i(), g(U, {
					key: t.key,
					owner: e.owner,
					field: t,
					actions: e.actions
				}, null, 8, [
					"owner",
					"field",
					"actions"
				]))), 128))])])) : d("", !0),
				k(t).length ? (i(), A("details", {
					key: 2,
					class: "config-vue-source-advanced",
					open: e.isSearching
				}, [u[2] ||= _("summary", null, "高级提取与检测参数", -1), _("div", nr, [k(r).switches.length ? (i(), A("div", rr, [_("div", ir, [(i(!0), A(p, null, o(k(r).switches, (t) => (i(), g(U, {
					key: t.key,
					owner: e.owner,
					field: t,
					actions: e.actions
				}, null, 8, [
					"owner",
					"field",
					"actions"
				]))), 128))])])) : d("", !0), k(r).inputs.length ? (i(), A("div", ar, [_("div", or, [(i(!0), A(p, null, o(k(r).inputs, (t) => (i(), g(U, {
					key: t.key,
					owner: e.owner,
					field: t,
					actions: e.actions
				}, null, 8, [
					"owner",
					"field",
					"actions"
				]))), 128))])])) : d("", !0)])], 8, tr)) : d("", !0)
			], 64)) : (i(!0), A(p, { key: 2 }, o(k(a), (t) => (i(), A("div", {
				key: t.title,
				class: "config-vue-setting-group"
			}, [
				t.title ? (i(), A("h3", sr, v(t.title), 1)) : d("", !0),
				t.switches.length ? (i(), A("div", cr, [_("div", lr, [(i(!0), A(p, null, o(t.switches, (n) => (i(), g(U, {
					key: n.key,
					owner: e.owner,
					field: n,
					actions: e.actions,
					legacy: t.legacy
				}, null, 8, [
					"owner",
					"field",
					"actions",
					"legacy"
				]))), 128))])])) : d("", !0),
				t.inputs.length ? (i(), A("div", ur, [_("div", dr, [(i(!0), A(p, null, o(t.inputs, (n) => (i(), g(U, {
					key: n.key,
					owner: e.owner,
					field: n,
					actions: e.actions,
					legacy: t.legacy
				}, null, 8, [
					"owner",
					"field",
					"actions",
					"legacy"
				]))), 128))])])) : d("", !0)
			]))), 128)),
			e.current.domain === "邮箱 / OTP" && e.current.section === "iCloud 隐藏邮箱" ? (i(), A("p", fr, " 隐藏邮箱的创建、状态与管理请在邮箱服务（Email Butler）中完成。本页只维护已导入与历史邮箱的固定收件连接。 ")) : d("", !0),
			e.current.domain === "注册调试" ? (i(), A("p", pr, " “调试模式”仍是单个注册批次的现场保留开关，本页只控制失败诊断、保留时长和抓包预算。 ")) : d("", !0),
			k(s) ? (i(), g(Kn, {
				key: k(s),
				owner: e.owner,
				actions: e.actions,
				tool: k(s),
				active: e.active
			}, null, 8, [
				"owner",
				"actions",
				"tool",
				"active"
			])) : d("", !0)
		], 8, Jn));
	}
});
// src/features/config/useConfigNavigation.ts
function hr(e) {
	let n = C(""), r = m({
		menu: "",
		domain: "",
		section: ""
	}), i = C(), a = {}, o = {}, s = x(() => !!n.value.trim()), c = x(() => Te(r.menu, e.owner.fields.value)), l = x(() => V(r.domain, e.owner.fields.value)), u = x(() => Me(e.owner, r, s.value)), d = x(() => Ne(r.domain, u.value));
	function f() {
		try {
			localStorage.setItem(oe, r.domain || r.menu);
		} catch {}
	}
	function p() {
		t(() => {
			let e = i.value?.querySelector(".config-vue-content"), t = !!(e?.scrollTop || e?.scrollLeft || window.scrollY || window.scrollX || document.documentElement.scrollTop);
			e && (e.scrollTop = 0, e.scrollLeft = 0), t && window.scrollTo({
				top: 0,
				left: 0,
				behavior: "auto"
			});
		});
	}
	function h(t) {
		let n = H(t, e.owner.fields.value);
		L[t] && a[n.menu] && (n.domain = a[n.menu]), n.section = o[n.domain] || V(n.domain, e.owner.fields.value)[0] || "", Object.assign(r, n), f(), p();
	}
	function g(t) {
		r.domain = t, a[r.menu] = t, r.section = o[t] || V(t, e.owner.fields.value)[0] || "", f(), p();
	}
	function _(e) {
		r.section = e, o[r.domain] = e, p();
	}
	function v(t) {
		n.value = t;
		let i = je(t, e.owner.fields.value, r.menu);
		!i || r.menu === i.menu && r.domain === i.domain && r.section === i.section || (Object.assign(r, i), p());
	}
	async function y(a) {
		let o = e.owner.field(a);
		if (!o) return;
		n.value.trim() && !Ae(o, e.owner.fields.value).includes(n.value.trim().toLowerCase()) && (n.value = ""), Object.assign(r, ke(o, e.owner.fields.value)), f(), await t();
		let s = Array.from(i.value?.querySelectorAll("[data-config-setting]") || []).find((e) => e.dataset.configSetting === a);
		s?.querySelectorAll("details").forEach((e) => {
			e.open = !0;
		});
		let c = s?.closest("details");
		c && (c.open = !0);
		let l = s?.querySelector("input:not([type=hidden]),select,textarea,summary,button");
		l?.focus(), l?.scrollIntoView?.({ block: "nearest" });
	}
	function b() {
		let t = we(e.owner.fields.value);
		if (t.length) {
			if (!r.menu) {
				let n = "";
				try {
					n = localStorage.getItem("gpt_console_config_group") || "";
				} catch {}
				Object.assign(r, H(n || t[0], e.owner.fields.value));
			}
			t.includes(r.menu) || Object.assign(r, H(t[0], e.owner.fields.value)), c.value.includes(r.domain) || (r.domain = c.value[0] || r.menu), l.value.includes(r.section) || (r.section = l.value[0] || "");
		}
	}
	return {
		query: n,
		current: r,
		root: i,
		isSearching: s,
		domainNames: c,
		sections: l,
		fields: u,
		groups: d,
		selectMenu: h,
		selectDomain: g,
		selectSection: _,
		search: v,
		focusField: y,
		syncFields: b
	};
}
// src/features/config/ConfigPage.vue?vue&type=script&setup=true&lang.ts
var gr = {
	key: 0,
	class: "config-vue-banner",
	role: "status"
}, _r = {
	key: 1,
	class: "config-vue-banner config-vue-error",
	role: "status"
}, vr = {
	key: 2,
	class: "config-vue-error-summary",
	role: "alert",
	tabindex: "-1"
}, yr = ["onClick"], br = { class: "config-vue-layout" }, xr = {
	key: 0,
	class: "config-vue-content"
}, Sr = { class: "config-vue-content-header" }, Cr = ["aria-label"], wr = [
	"data-config-domain-v2",
	"aria-pressed",
	"onClick"
], Tr = ["aria-label"], Er = [
	"data-config-subsection",
	"aria-pressed",
	"onClick"
], Dr = {
	key: 3,
	class: "config-vue-savebar"
}, Or = {
	class: "config-vue-save-state",
	role: "status",
	"aria-live": "polite"
}, kr = { key: 0 }, Ar = { key: 1 }, jr = { class: "config-vue-save-actions" }, Mr = ["disabled"], Nr = ["disabled"], Pr = /* @__PURE__ */ n({
	__name: "ConfigPage",
	props: {
		owner: {},
		actions: {},
		active: {
			type: Boolean,
			default: !0
		},
		notify: {},
		confirm: {}
	},
	setup(e, { expose: t }) {
		let n = e, { query: r, current: a, root: u, isSearching: f, domainNames: m, sections: h, fields: g, groups: b, selectMenu: S, selectDomain: C, selectSection: w, search: D, focusField: O, syncFields: j } = hr(n), N = x(() => Object.entries(n.owner.fieldErrors));
		async function P() {
			n.owner.dirtyCount.value && await (n.confirm ?? M)("确定撤销全部未保存的配置修改？") && n.owner.reset();
		}
		function F(e) {
			n.owner.dirtyCount.value && (e.preventDefault(), e.returnValue = "");
		}
		async function I() {
			let e = await n.owner.saveAll({ notify: n.notify });
			if (e.status === "validation-error") {
				let t = Object.keys(e.fields || {})[0];
				t && n.owner.navigateField(t);
			}
		}
		return l(() => n.owner.navigationTarget.value, (e) => {
			e && O(e.key);
		}), l(() => n.active, (e) => n.actions.setPageActive(e), { immediate: !0 }), y(() => {
			n.actions.setPageActive(!1), window.removeEventListener("beforeunload", F);
		}), l(() => n.owner.fields.value, j, { immediate: !0 }), s(() => {
			window.addEventListener("beforeunload", F), n.owner.initialize().catch(() => {});
		}), t({
			open: S,
			focusField: O
		}), (t, n) => (i(), A("div", {
			ref_key: "root",
			ref: u,
			class: "config-vue-page"
		}, [
			e.owner.loading.value ? (i(), A("p", gr, "正在读取配置…")) : d("", !0),
			e.owner.refreshError.value ? (i(), A("p", _r, [_("span", null, v(e.owner.refreshError.value), 1), _("button", {
				type: "button",
				onClick: n[0] ||= (t) => e.owner.refresh({ force: !0 })
			}, "重新读取配置")])) : d("", !0),
			N.value.length ? (i(), A("div", vr, [_("strong", null, "请检查 " + v(N.value.length) + " 项配置，草稿已保留", 1), _("ul", null, [(i(!0), A(p, null, o(N.value, ([t, n]) => (i(), A("li", { key: t }, [_("button", {
				type: "button",
				onClick: (n) => e.owner.navigateField(t)
			}, v(e.owner.field(t)?.label || t) + "：" + v(n), 9, yr)]))), 128))])])) : d("", !0),
			_("div", br, [c(We, {
				owner: e.owner,
				active: k(a).menu,
				query: k(r),
				onSelect: k(S),
				onSearch: k(D)
			}, null, 8, [
				"owner",
				"active",
				"query",
				"onSelect",
				"onSearch"
			]), k(a).domain ? (i(), A("div", xr, [_("header", Sr, [
				_("h2", null, v(k(m).length > 1 ? k(a).menu : k(a).domain === "注册与账号" ? "查询套餐" : k(a).domain), 1),
				T(_("div", {
					class: "config-vue-tabs config-vue-domains",
					role: "group",
					"aria-label": `${k(a).menu}配置领域`
				}, [(i(!0), A(p, null, o(k(m), (e) => (i(), A("button", {
					key: e,
					type: "button",
					"data-config-domain-v2": e,
					"aria-pressed": k(a).domain === e,
					onClick: (t) => k(C)(e)
				}, v(e === "注册与账号" ? "查询套餐" : e), 9, wr))), 128))], 8, Cr), [[E, k(m).length > 1]]),
				k(h).length ? (i(), A("div", {
					key: 0,
					class: "config-vue-tabs config-vue-subsections",
					role: "group",
					"aria-label": `${k(a).domain}配置分类`
				}, [(i(!0), A(p, null, o(k(h), (e) => (i(), A("button", {
					key: e,
					type: "button",
					"data-config-subsection": e,
					"aria-pressed": k(a).section === e,
					onClick: (t) => k(w)(e)
				}, v(e), 9, Er))), 128))], 8, Tr)) : d("", !0)
			]), c(mr, {
				owner: e.owner,
				actions: e.actions,
				active: e.active,
				current: k(a),
				fields: k(g),
				groups: k(b),
				"is-searching": k(f)
			}, null, 8, [
				"owner",
				"actions",
				"active",
				"current",
				"fields",
				"groups",
				"is-searching"
			])])) : d("", !0)]),
			e.owner.dirtyCount.value > 0 || e.owner.saving.value ? (i(), A("div", Dr, [_("div", Or, [_("strong", null, v(N.value.length ? "请检查标记的配置项" : e.owner.saving.value ? "正在保存配置…" : `${e.owner.dirtyCount.value} 项待保存`), 1), N.value.length ? (i(), A("span", kr, "请修正标红项后重新保存")) : e.owner.dirtyCount.value ? (i(), A("span", Ar, "草稿仅保留在当前页面，点击右侧按钮保存全部修改")) : d("", !0)]), _("div", jr, [_("button", {
				type: "button",
				disabled: !e.owner.dirtyCount.value || e.owner.saving.value,
				onClick: P
			}, " 撤销修改 ", 8, Mr), _("button", {
				type: "button",
				class: "primary",
				disabled: !e.owner.dirtyCount.value || e.owner.saving.value,
				onClick: I
			}, v(e.owner.saving.value ? "正在保存…" : "保存全部配置"), 9, Nr)])])) : d("", !0)
		], 512));
	}
}), K = class extends Error {
	status;
	code;
	fields;
	constructor(e, t, n = "", r = {}) {
		super(e), this.status = t, this.code = n, this.fields = r, this.name = "ConfigApiError";
	}
}, q = (e) => e && typeof e == "object" && !Array.isArray(e) ? e : {}, Fr = (e) => JSON.parse(JSON.stringify(e));
function Ir(e) {
	if (!Array.isArray(e)) throw new K("配置字段响应格式无效", 0, "config_schema_invalid");
	let t = /* @__PURE__ */ new Set();
	return e.map((e) => {
		let n = q(e);
		if (typeof n.key != "string" || !n.key || typeof n.type != "string" || t.has(n.key)) throw new K("配置字段响应格式无效", 0, "config_schema_invalid");
		t.add(n.key);
		let r = Fr({
			...n,
			group: String(n.group || "其他"),
			label: String(n.label || n.key)
		});
		return r.secret && (r.value = "", "configured_value" in r && (r.configured_value = ""), "published_effective_value" in r && (r.published_effective_value = ""), delete r.default), r;
	});
}
function Lr(e = fetch) {
	let t = 0, n = null, r = null;
	async function i(t, n) {
		let r = await e(t, {
			credentials: "same-origin",
			...n
		});
		if (!(r.headers.get("content-type") || "").includes("application/json")) throw new K(r.status === 401 || r.redirected ? "登录已失效，请重新登录后刷新。" : "配置接口返回了非 JSON 响应", r.status);
		let i;
		try {
			i = await r.json();
		} catch {
			throw new K("配置接口返回了无效 JSON", r.status);
		}
		let a = q(i);
		if (!r.ok || a.ok === !1) {
			let e = q(a.error), t = {};
			for (let [n, r] of Object.entries(q(a.fields || e.fields))) typeof r == "string" && (t[n] = r);
			throw new K(typeof a.error == "string" ? a.error : String(e.message || a.message || `请求失败（HTTP ${r.status}）`), r.status, String(e.code || a.code || a.error_code || ""), t);
		}
		return i;
	}
	function a() {
		t++, n = null, r = null;
	}
	return {
		async getSchema(e = {}) {
			if (e.signal?.aborted) throw new DOMException("读取已取消", "AbortError");
			if (r?.generation === t) return Fr(await r.promise);
			if (!e.force && n && Date.now() - n.at < 3e4) return Fr(n.fields);
			let a = t, o = i("/api/config", { signal: e.signal }).then((e) => {
				let r = Ir(e);
				return t === a && (n = {
					fields: r,
					at: Date.now()
				}), r;
			});
			r = {
				generation: a,
				promise: o
			};
			try {
				return Fr(await o);
			} finally {
				r?.promise === o && (r = null);
			}
		},
		async save(e) {
			let t = await i("/api/config", {
				method: "POST",
				headers: { "Content-Type": "application/json" },
				body: JSON.stringify({ updates: e })
			});
			if (!t || typeof t != "object" || Array.isArray(t) || !Array.isArray(q(t).updated) || !q(t).updated.every((e) => typeof e == "string")) throw new K("配置保存响应格式无效", 0, "config_save_response_invalid");
			return a(), t;
		},
		invalidate: a
	};
}
// src/features/config/configState.ts
function Rr(e, t) {
	let n = e.ignored || [];
	return {
		savedKeys: [...e.updated ?? t.filter((e) => !n.includes(e))],
		ignoredKeys: [...n],
		persistedDbRevision: e.persisted_db_revision ?? null,
		localSnapshotRevision: e.local_snapshot_revision ?? e.config_revision ?? null,
		webReloaded: e.web_reloaded ?? e.reloaded ?? null,
		workerApplication: e.worker_application ? { ...e.worker_application } : {
			state: "unknown",
			applied_db_revision: null
		},
		restartRequired: [...e.restart_required || []],
		refreshFailed: !1
	};
}
function zr(e, t) {
	let n = {}, r = new Map(t.map((e) => [e.key, e]));
	for (let [t, i] of Object.entries(e)) {
		let e = r.get(t);
		if (e?.group === "并发控制" && e.type === "int" && t !== "CONCURRENCY_POLICY_REVISION") {
			let e = String(i ?? "").trim();
			/^\d+$/.test(e) && /[1-9]/.test(e) || (n[t] = "请填写不小于 1 的整数；暂停请使用任务暂停或取消。");
		}
	}
	return n;
}
// src/features/config/configDraftValues.ts
var J = (e) => e === void 0 ? e : JSON.parse(JSON.stringify(e)), Br = (e, t) => JSON.stringify(e) === JSON.stringify(t);
function Vr(e, t) {
	return e === "PROXY_POOL_WAIT_TIMEOUT" ? t.mode === "timed" ? t.raw.trim() === "" ? null : Number(t.raw) : 0 : e === "SMS_MAX_PRICE" ? t.mode === "limited" ? t.raw : "" : t.raw;
}
function Hr(e, t) {
	let n = {};
	for (let r of Object.keys(e)) {
		let e = t[r]?.composite;
		e && (r === "PROXY_POOL_WAIT_TIMEOUT" && e.mode === "timed" && (!e.raw.trim() || !Number.isFinite(Number(e.raw)) || Number(e.raw) <= 0) && (n[r] = "请填写限时等待秒数，或切换为持续等待"), r === "SMS_MAX_PRICE" && e.mode === "limited" && (!e.raw.trim() || !Number.isFinite(Number(e.raw)) || Number(e.raw) < 0) && (n[r] = "请填写短信价格上限，或切换为不设上限"));
	}
	return n;
}
// src/features/config/configDraftSave.ts
function Ur(e) {
	let t = [
		"配置已保存",
		e.persistedDbRevision === null ? "数据库保存成功" : `数据库保存版本 ${e.persistedDbRevision}`,
		e.workerApplication.state === "applied" ? "Worker 已应用" : e.workerApplication.state === "error" ? "Worker 应用异常" : e.workerApplication.state === "pending" ? "Worker 等待应用" : "Worker 应用状态待确认"
	];
	e.restartRequired.length && t.push(`需重启：${e.restartRequired.join("、")}`);
	let n = e.restartRequired.length || e.workerApplication.state === "error" ? "warning" : "success";
	return {
		message: t.join(" · "),
		tone: n
	};
}
function Wr(e, t, n) {
	return e.map((e) => {
		let r = t.get(e.key);
		return !r || !n.has(e.key) ? e : e.secret ? {
			...e,
			value: "",
			configured: r.secret?.mode !== "clear",
			configured_value: "",
			published_effective_value: ""
		} : {
			...e,
			value: J(r.value),
			configured_value: J(r.value)
		};
	});
}
function Gr(e, t, n) {
	return Object.fromEntries(Object.entries(e).filter(([e]) => {
		let r = t.get(e);
		return !r || n.get(e) === r.generation;
	}));
}
async function Kr(e, t, n = {}) {
	if (e.isDisposed()) return { status: "disposed" };
	if (e.saving.value) return { status: "busy" };
	let r = /* @__PURE__ */ new Map(), i = {};
	for (let n of t) e.entries[n] && (r.set(n, J(e.entries[n])), i[n] = J(e.entries[n].value));
	if (!r.size) return { status: "noop" };
	let a = e.validate(i);
	if (Object.keys(a).length) return e.showErrors(a), {
		status: "validation-error",
		fields: a
	};
	e.saving.value = !0, e.error.value = "", e.setSubmittedKeys(new Set(r.keys()));
	let o = (t, r) => {
		n.notify !== !1 && F(t, { tone: r }, n.notify ?? e.deps.notify);
	};
	try {
		let t = await e.deps.api.save(i);
		if (e.isDisposed()) return { status: "disposed" };
		e.bumpReadGeneration();
		let n = Rr(t, [...r.keys()]), a = new Set(n.savedKeys);
		e.fields.value = Wr(e.fields.value, r, a);
		for (let [t, n] of r) a.has(t) && e.generations.get(t) === n.generation && (delete e.entries[t], delete e.errors[t]);
		e.deps.api.invalidate(), e.receipt.value = n;
		try {
			await e.refresh({ force: !0 });
		} catch {
			n.refreshFailed = !0, e.receipt.value = { ...n };
		}
		if (!e.isDisposed()) {
			let t = Ur(n);
			o(t.message, t.tone);
			let r = {
				keys: n.savedKeys,
				receipt: J(n),
				fields: J(e.fields.value)
			};
			for (let t of e.listeners) try {
				t(r);
			} catch {}
		}
		return {
			status: "saved",
			receipt: J(n)
		};
	} catch (t) {
		if (e.isDisposed()) return { status: "disposed" };
		let n = t instanceof K ? t.fields : {};
		if (Object.keys(n).length) {
			let t = Gr(n, r, e.generations);
			return e.showErrors(t), {
				status: "validation-error",
				fields: J(t)
			};
		}
		let i = t instanceof K ? t.message : "配置保存失败，草稿已保留";
		return e.error.value = i, o(i, "error"), { status: "error" };
	} finally {
		e.saving.value = !1, e.setSubmittedKeys(/* @__PURE__ */ new Set());
	}
}
// src/features/config/useConfigDraft.ts
function qr(e) {
	let t = f(Ir(e.initialFields || [])), n = m({}), r = m({}), i = C(!1), a = C(!1), o = C(""), s = C(""), c = C(null), l = C(null), u = /* @__PURE__ */ new Map(), d = /* @__PURE__ */ new Set(), p = /* @__PURE__ */ new Set(), h = !1, g = 0, _ = 0, v = null, y = /* @__PURE__ */ new Set(), b = x(() => new Map(t.value.map((e) => [e.key, e]))), S = x(() => Object.keys(n)), w = x(() => S.value.length), T = (e) => b.value.get(e), E = (e) => {
		let t = (u.get(e) || 0) + 1;
		return u.set(e, t), t;
	};
	function D(e, t = "effective") {
		return J(t === "effective" && n[e] ? n[e].value : T(e)?.value);
	}
	function k(e) {
		let t = T(e);
		if (!t) throw Error(`未知配置字段：${e}`);
		return t;
	}
	function A(e) {
		return J(n[e]?.secret || { mode: "retain" });
	}
	function j(e, t) {
		if (h) return;
		let i = k(e);
		if (!i.secret) throw Error(`字段不是密钥：${e}`);
		let a = E(e);
		if (i.group !== "并发控制" && Object.keys(r).forEach((e) => delete r[e]), delete r[e], t.mode === "retain") {
			delete n[e];
			return;
		}
		let o = t.mode === "clear" ? i.type === "list_str_multiline" ? [] : "" : J(t.value);
		n[e] = {
			value: o,
			generation: a,
			secret: J(t)
		};
	}
	function M(e, t, i = {}) {
		if (h) return;
		let a = k(e);
		if (a.group !== "并发控制" && Object.keys(r).forEach((e) => delete r[e]), a.secret) {
			j(e, t === null || typeof t == "string" && t.trim() === "" || Array.isArray(t) && !t.length ? { mode: "retain" } : {
				mode: "set",
				value: J(t)
			});
			return;
		}
		let o = E(e);
		delete r[e];
		let s = !!i.force || !!n[e]?.forced;
		!s && !y.has(e) && Br(t, a.value) ? delete n[e] : n[e] = {
			value: J(t),
			generation: o,
			forced: s
		};
	}
	function N(e, t) {
		if (h) return;
		let i = k(e), a = Vr(e, t), o = E(e);
		i.group !== "并发控制" && Object.keys(r).forEach((e) => delete r[e]), delete r[e], n[e] = {
			value: a,
			generation: o,
			composite: J(t)
		};
	}
	function P(e = S.value) {
		for (let t of e) E(t), delete n[t], delete r[t];
		o.value = "";
	}
	function F(t) {
		l.value = {
			key: t,
			generation: ++_
		}, e.onNavigateField?.(t);
	}
	async function I(n = {}) {
		if (h) return;
		let r = ++g, a = new AbortController();
		p.add(a), i.value = !0;
		try {
			let i = await e.api.getSchema({
				...n,
				signal: a.signal
			});
			if (h || r !== g || a.signal.aborted) return;
			t.value = Ir(i), s.value = "";
		} catch (e) {
			if (!h && r === g && !a.signal.aborted) throw s.value = "配置读取失败，当前草稿已保留", e;
		} finally {
			p.delete(a), r === g && (i.value = !1);
		}
	}
	async function ee() {
		if (!(h || t.value.length)) return v ||= I().finally(() => {
			v = null;
		}), v;
	}
	function te(r) {
		return {
			...zr(r, t.value),
			...e.validate?.(r, t.value),
			...Hr(r, n)
		};
	}
	function ne(e) {
		Object.assign(r, e);
		let t = Object.keys(e)[0];
		t && F(t);
	}
	let re = {
		deps: e,
		fields: t,
		entries: n,
		errors: r,
		saving: a,
		error: o,
		receipt: c,
		generations: u,
		listeners: d,
		isDisposed: () => h,
		bumpReadGeneration: () => {
			g++;
		},
		setSubmittedKeys: (e) => {
			y = e;
		},
		validate: te,
		showErrors: ne,
		refresh: I
	};
	function L(e, t = {}) {
		return Kr(re, e, t);
	}
	async function R(e) {
		if (h) return { status: "disposed" };
		if (a.value) return { status: "busy" };
		if (Array.isArray(e)) return L(e, { notify: !1 });
		for (let [t, n] of Object.entries(e)) M(t, n, { force: !0 });
		return L(Object.keys(e), { notify: !1 });
	}
	function ie() {
		h = !0, g++;
		for (let e of p) e.abort();
		p.clear(), d.clear();
		for (let e of Object.keys(n)) delete n[e];
		i.value = !1;
	}
	return {
		fields: t,
		dirtyKeys: S,
		dirtyCount: w,
		fieldErrors: O(r),
		loading: i,
		saving: a,
		error: o,
		refreshError: s,
		receipt: c,
		navigationTarget: l,
		field: T,
		readField: D,
		isDirty: (e) => !!n[e],
		secretDraft: A,
		readComposite: (e) => J(n[e]?.composite),
		setField: M,
		setSecret: j,
		clearSecret: (e) => j(e, { mode: "clear" }),
		setComposite: N,
		reset: P,
		initialize: ee,
		refresh: I,
		saveAll: (e) => L(S.value, e),
		saveSubset: R,
		navigateField: F,
		subscribeSaved(e) {
			return d.add(e), () => d.delete(e);
		},
		dispose: ie
	};
}
// src/api/config/tools.ts
function Y(e) {
	return {
		method: "POST",
		headers: { "Content-Type": "application/json" },
		body: JSON.stringify(e)
	};
}
var Jr = (e, t) => ee(e, t, re), X = {
	roxyWorkspaces: () => ["/api/roxy/workspaces", { method: "GET" }],
	proxyTest: (e) => ["/api/proxy-provider/test", Y(e)],
	butlerTest: (e) => ["/api/email-butler/test-connection", Y(e)],
	liandongBrowserToken: () => ["/api/sales/browser-token", Y({})],
	sentinel: (e) => [e ? "/api/maintenance/sentinel/check" : "/api/maintenance/sentinel", e ? Y({}) : { method: "GET" }],
	sub2api: (e) => [e ? "/api/sub2api/automation/check" : "/api/sub2api/automation", e ? Y({}) : { method: "GET" }],
	sub2apiGroups: () => ["/api/sub2api/groups", { method: "GET" }],
	c2aStatus: () => ["/api/c2a/automation", { method: "GET" }],
	c2aCheck: () => ["/api/c2a/automation/check", Y({})],
	concurrencyPreview: () => ["/api/config/concurrency-preview", { method: "GET" }],
	concurrency: (e) => [`/api/operations/concurrency${e ? "?details=1" : ""}`, { method: "GET" }]
};
// src/features/config/tools/configActionValues.ts
function Z(e) {
	return e && typeof e == "object" && !Array.isArray(e) ? e : {};
}
function Q(e, t = "") {
	return typeof e == "string" || typeof e == "number" ? String(e).slice(0, 1e3) : t;
}
function Yr(e) {
	return typeof e == "string" ? e.trim() : "";
}
function $(e) {
	return Array.isArray(e) ? e : [];
}
function Xr(e) {
	return Number.isSafeInteger(e) && Number(e) >= 0;
}
function Zr() {
	throw { code: "invalid_response" };
}
function Qr(e) {
	return {
		sales_browser_unsupported: "当前部署无法读取本机 Chrome，请手动填写商户 Token。",
		sales_browser_unavailable: "无法连接 Chrome，请先打开本机 Chrome 并登录链动小铺后重试。",
		sales_browser_permission_denied: "Chrome 自动化权限不足，请在 Chrome「开发者」菜单勾选「允许 Apple Events 中的 JavaScript」，并允许系统自动化访问后重试。",
		sales_browser_timeout: "从 Chrome 获取超时，请检查链动小铺页面后重试。",
		sales_browser_tab_missing: "未找到链动小铺页面，请在 Chrome 打开并登录后重试。",
		sales_browser_token_missing: "未找到链动小铺登录凭证，请在 Chrome 重新登录链动小铺后重试。",
		sales_browser_response_invalid: "Chrome 返回的凭证或商户信息无效，请刷新链动小铺页面后重试。",
		sales_browser_multiple_accounts: "关联了多个站点或商户，请检查店铺 Token 环境变量及 Chrome 中的登录页面。",
		shop_auth_invalid: "链动小铺登录凭证无效或已过期，请在 Chrome 重新登录后重试。",
		shop_identity_mismatch: "链动小铺商户身份不一致，请检查 Chrome 中登录的商户后重试。",
		shop_network_error: "链动小铺商户身份校验遇到网络连接异常，请检查网络后重试。",
		shop_timeout: "链动小铺商户身份校验超时，请稍后重试。",
		shop_http_error: "链动小铺服务暂时无法完成商户身份校验，请稍后重试。",
		shop_response_invalid: "链动小铺商户身份响应无效，请稍后重试。",
		shop_url_invalid: "链动小铺店铺地址无效，请检查店铺地址后重试。",
		shop_protocol_error: "链动小铺商户身份响应的业务码无法识别，请检查店铺接口后重试。",
		invalid_response: "Chrome 返回的凭证或商户信息无效，请刷新链动小铺页面后重试。"
	}[Q(Z(e).code || Z(e).error_code).toLowerCase()] || "从浏览器获取失败，请检查 Chrome 登录状态后重试。";
}
// src/features/config/tools/configActionWatchers.ts
var $r = [
	"roxy",
	"proxy",
	"butler",
	"sentinel",
	"sub2api",
	"c2a",
	"concurrency",
	"concurrencyPreview",
	"sub2apiGroups",
	"liandongBrowserToken"
], ei = /* @__PURE__ */ new Set([
	"sentinel",
	"sub2api",
	"c2a",
	"proxy"
]), ti = {
	roxy: ["ROXY_API_BASE", "ROXY_API_TOKEN"],
	proxy: [
		"PROXY_POOL_SOURCE",
		"PROXY_POOL_DEFAULT_COUNTRY",
		"PROXY_1024_API_URL",
		"PROXY_1024_PROTOCOL",
		"PROXY_1024_SESSION_MINUTES",
		"PROXY_1024_VALIDATE",
		"PROXY_711_API_URL",
		"PROXY_711_PROTOCOL",
		"PROXY_711_SESSION_MINUTES"
	],
	butler: ["EMAIL_BUTLER_API_BASE", "EMAIL_BUTLER_API_KEY"]
};
function ni() {
	return m(Object.fromEntries($r.map((e) => [e, {
		loading: !1,
		posting: !1,
		text: "",
		error: "",
		snapshot: null,
		receipt: null
	}])));
}
function ri() {
	return Object.fromEntries($r.map((e) => [e, 0]));
}
function ii(e) {
	if (e.accepted !== !0) return null;
	let t = {
		accepted: !0,
		task_id: te(e.task_id)
	};
	return e.run_id != null && (t.run_id = ne(e.run_id)), t;
}
function ai(e, t, n) {
	let r = [];
	for (let [n, i] of Object.entries(ti)) r.push(l(() => i.map((t) => [
		e.readField(t),
		e.isDirty(t),
		e.secretDraft(t)
	]), () => t(n), {
		deep: !0,
		flush: "sync"
	}));
	return r.push(l(() => [e.readField("SALES_LIANDONG_TOKEN"), e.secretDraft("SALES_LIANDONG_TOKEN")], () => {
		n() || t("liandongBrowserToken");
	}, {
		deep: !0,
		flush: "sync"
	})), r.push(l(() => e.saving.value, (e) => {
		e && t("liandongBrowserToken");
	}, { flush: "sync" })), r.push(e.subscribeSaved((n) => {
		for (let [e, r] of Object.entries(ti)) r.some((e) => n.keys.includes(e)) && t(e);
		n.keys.some((e) => [
			"SUB2API_API_BASE",
			"SUB2API_API_KEY",
			"SUB2API_API_TIMEOUT"
		].includes(e)) && t("sub2apiGroups"), n.keys.some((e) => e.startsWith("C2A_API_") || e.startsWith("C2A_MONITOR_")) && t("c2a"), n.keys.some((t) => e.field(t)?.group === "并发控制") && t("concurrencyPreview"), n.keys.includes("SALES_LIANDONG_TOKEN") && t("liandongBrowserToken");
	})), r;
}
// src/features/config/tools/useConfigActionState.ts
function oi(e, t, n) {
	let { refreshSentinel: r, refreshConcurrency: i } = n, a = t.request || Jr, o = ni(), s = ri(), c = /* @__PURE__ */ new Map(), l = /* @__PURE__ */ new Map(), u = {
		sentinel: !1,
		concurrency: !1
	}, d = /* @__PURE__ */ new Map(), f = !0, p = !0, m = !1, h = !1, g = (t, n = "") => e.readField(t) ?? n;
	function _(t) {
		let n = e.secretDraft(t);
		return n.mode === "set" ? Yr(n.value) : n.mode === "clear" ? "" : Yr(g(t));
	}
	function v(e) {
		let t = d.get(e);
		t !== void 0 && clearTimeout(t), d.delete(e);
	}
	function y(e, t = !1) {
		s[e]++;
		let n = c.get(e);
		n?.posting || n?.controller?.abort(), o[e].loading = !1, o[e].posting = !1, o[e].error = "", o[e].text = "", t || (o[e].snapshot = null, o[e].receipt = null);
	}
	let b = ai(e, y, () => h);
	function x(e, n) {
		!m && e && F(e, n ? { tone: n } : void 0, t.notify);
	}
	function S(e) {
		v(e), !m && f && p && u[e] && !o[e].loading && !o[e].posting && (e !== "sentinel" || o.sentinel.snapshot?.running && !o.sentinel.error) && d.set(e, setTimeout(() => {
			d.delete(e), e === "sentinel" ? r({ silent: !0 }) : i({ silent: !0 });
		}, e === "sentinel" ? 1500 : 3e3));
	}
	function C(e, t, n, r) {
		if (m) return Promise.resolve();
		let i = r.posting && ei.has(e), u = i ? l.get(e) : void 0;
		if (u) return u;
		let d = c.get(e);
		if (d?.generation === s[e] || d?.posting && i) return d.promise;
		let f = ++s[e], p = r.posting ? void 0 : new AbortController();
		o[e].loading = !r.posting, o[e].posting = !!r.posting, o[e].error = "", (e === "sentinel" || e === "concurrency") && v(e);
		let h = () => !m && s[e] === f, g = (async () => {
			try {
				if (d && await d.promise, !h()) return;
				let i = Z(await Promise.resolve().then(() => a(t, {
					...n,
					...p ? { signal: p.signal } : {}
				})));
				if (i.ok === !1) throw i;
				let s = r.label ? ii(i) : null;
				if (!h()) return;
				o[e].receipt = s;
				let c = r.apply(i, s);
				!r.silent && h() && (o[e].error ? r.inlineError || x(o[e].error, "error") : o[e].text && x(o[e].text, c || "success"));
			} catch (t) {
				if (!h()) return;
				o[e].error = r.error?.(t) || "请求未完成，请稍后重试。", o[e].text = o[e].error, !r.silent && !r.inlineError && x(o[e].error, "error");
			} finally {
				i && l.delete(e), c.get(e)?.generation === f && c.delete(e), h() && (o[e].loading = !1, o[e].posting = !1, (e === "sentinel" || e === "concurrency") && S(e));
			}
		})();
		return c.set(e, {
			generation: f,
			promise: g,
			controller: p,
			posting: !!r.posting
		}), i && l.set(e, g), g;
	}
	function w(e, t) {
		return o[e].text = t, o[e].error = "", x(t, "warning"), Promise.resolve();
	}
	function T(e, t) {
		m || u[e] === t || (u[e] = t, t ? f && p && (e === "sentinel" ? r({ silent: !0 }) : i({ silent: !0 })) : (v(e), y(e, !0), e === "concurrency" && y("concurrencyPreview", !0)));
	}
	function E(e) {
		if (!(m || f === e)) {
			f = e;
			for (let t of ["sentinel", "concurrency"]) v(t), e ? p && u[t] && (t === "sentinel" ? r({ silent: !0 }) : i({ silent: !0 })) : (y(t, !0), t === "concurrency" && y("concurrencyPreview", !0));
		}
	}
	function D(e) {
		if (!(m || p === e)) {
			if (p = e, v("sentinel"), v("concurrency"), e) f && (u.sentinel && r({ silent: !0 }), u.concurrency && i({ silent: !0 }));
			else for (let e of $r) y(e, !0);
		}
	}
	function O() {
		if (!m) {
			m = !0, b.forEach((e) => e()), v("sentinel"), v("concurrency");
			for (let e of $r) y(e, !0);
		}
	}
	function k(t) {
		h = !0;
		try {
			e.setSecret("SALES_LIANDONG_TOKEN", {
				mode: "set",
				value: t
			});
		} finally {
			h = !1;
		}
	}
	return {
		states: o,
		value: g,
		secretValue: _,
		run: C,
		refuse: w,
		emitToast: x,
		applyLiandongToken: k,
		get disposed() {
			return m;
		},
		setVisible: T,
		setForeground: E,
		setPageActive: D,
		dispose: O
	};
}
// src/features/config/tools/configConnectionActions.ts
function si(e, t) {
	let { states: n, value: r, secretValue: i, run: a, refuse: o, emitToast: s } = t;
	function c() {
		return a("roxy", ...X.roxyWorkspaces(), {
			apply: (e) => {
				let t = $(e.items).map((e) => {
					let t = Z(e);
					return {
						id: Q(t.id),
						projectId: Q(t.projectId),
						label: Q(t.label) || `${Q(t.name)} (${Q(t.id)})`
					};
				}).filter((e) => e.id);
				return t.length || Zr(), n.roxy.snapshot = { items: t }, n.roxy.text = `已获取 ${t.length} 个团队/项目`, "success";
			},
			error: () => "获取团队/项目失败，请检查已保存的 Roxy 连接配置后重试。"
		});
	}
	async function l(r, i) {
		if (!(t.disposed || !r || n.roxy.posting || n.roxy.loading)) {
			n.roxy.posting = !0;
			try {
				let a = await e.saveSubset({
					ROXY_WORKSPACE_ID: r,
					ROXY_PROJECT_ID: i
				});
				if (t.disposed) return a;
				let o = a.status === "saved" ? "Roxy 团队/项目已保存。" : a.status === "busy" ? "配置正在保存，请稍后重试。" : "保存未完成，请检查配置反馈。";
				return n.roxy.text = o, s(o, a.status === "saved" ? "success" : a.status === "busy" ? "warning" : "error"), a;
			} catch {
				t.disposed || (n.roxy.error = "保存未完成，请稍后重试。", s(n.roxy.error, "error"));
			} finally {
				t.disposed || (n.roxy.posting = !1);
			}
		}
	}
	function u() {
		let e = Q(r("PROXY_POOL_SOURCE")), t = e === "1024proxy" ? "PROXY_1024_" : e === "711proxy" ? "PROXY_711_" : "";
		return t ? a("proxy", ...X.proxyTest({
			provider: e,
			api_url: r(`${t}API_URL`),
			region: r("PROXY_POOL_DEFAULT_COUNTRY", "JP"),
			protocol: r(`${t}PROTOCOL`, "http"),
			session_minutes: r(`${t}SESSION_MINUTES`, 30),
			...e === "1024proxy" ? { validate: r("PROXY_1024_VALIDATE", !0) } : {}
		}), {
			posting: !0,
			label: "代理提取测试",
			apply: (t, r) => {
				if (r) return n.proxy.text = `测试已入队 · 任务 #${r.task_id}`, "success";
				let i = Z(t.lease), a = Q(i.endpoint, "—").replace(/\/\/[^/]*@/, "//").replace(/^[^/]*@/, "");
				return n.proxy.snapshot = {
					provider: Q(i.provider, e),
					endpoint: a,
					exit_ip: Q(i.exit_ip, "—"),
					region: Q(i.region, "—"),
					expires_at: Q(i.expires_at, "—")
				}, n.proxy.text = `测试成功 · ${Q(i.provider, e)} · ${a} · 出口 ${Q(i.exit_ip, "—")} · ${Q(i.region, "—")} · 有效至 ${Q(i.expires_at, "—")}`, "success";
			},
			error: () => "代理提取测试失败，请检查供应商配置后重试。"
		}) : o("proxy", "请选择支持提取测试的代理供应商。");
	}
	function d() {
		return a("butler", ...X.butlerTest({
			api_base: Yr(r("EMAIL_BUTLER_API_BASE")),
			api_key: i("EMAIL_BUTLER_API_KEY")
		}), {
			posting: !0,
			apply: (e) => {
				let t = $(e.missing_permissions).map((e) => Q(e)).filter(Boolean);
				n.butler.snapshot = {
					name: Q(e.name, "Email Butler"),
					consumer: Q(e.consumer),
					service: Q(e.service),
					missing_permissions: t
				};
				let r = [Q(e.consumer), Q(e.service)].filter(Boolean).join(" / ") || "未绑定策略";
				return n.butler.text = t.length ? `连接成功，权限尚未齐全：${t.join("、")}。请在 Butler 为原客户端补充权限。` : `连接成功：${Q(e.name, "Email Butler")} · ${r}`, t.length ? "warning" : "success";
			},
			error: () => "Email Butler 连接失败，请检查地址和客户端权限后重试。"
		});
	}
	function f() {
		return a("liandongBrowserToken", ...X.liandongBrowserToken(), {
			posting: !0,
			inlineError: !0,
			apply: (e) => {
				let r = Yr(e.token), i = Yr(e.merchant_id);
				return e.ok === !0 && r && i || Zr(), t.applyLiandongToken(r), n.liandongBrowserToken.snapshot = {
					merchant_id: i,
					...e.shop_name ? { shop_name: Q(e.shop_name) } : {}
				}, n.liandongBrowserToken.text = "已从 Chrome 获取并校验，请保存配置后检查连接。", "success";
			},
			error: Qr
		});
	}
	return {
		loadRoxyWorkspaces: c,
		saveRoxySelection: l,
		testProxy: u,
		testButler: d,
		getLiandongBrowserToken: f
	};
}
// src/features/config/tools/configInspectionActions.ts
function ci(e) {
	let { states: t, run: n } = e;
	function r(e, r = !1) {
		return e && t.sentinel.snapshot?.running ? Promise.resolve() : n("sentinel", ...X.sentinel(e), {
			posting: e,
			label: e ? "Sentinel 检查" : void 0,
			silent: r,
			apply: (e, n) => {
				let r = t.sentinel.snapshot;
				return t.sentinel.snapshot = {
					...e,
					candidate: e.candidate || r?.candidate || null,
					comparison: !e.candidate && r?.candidate ? r.comparison : e.comparison
				}, t.sentinel.text = n ? `检查已入队 · 任务 #${n.task_id}` : e.running ? "正在检查 Sentinel 更新…" : "已读取 Sentinel 检查状态。", !e.running && (["failed", "corrupt"].includes(Q(e.last_status)) || e.error_code) ? (t.sentinel.error = e.last_status === "corrupt" ? "候选资源不可用，请重试。" : "检查失败，请重试。", "error") : n ? "success" : e.running ? "info" : "success";
			},
			error: () => e ? "检查请求未完成，请重试。" : "状态读取失败，请重试。"
		});
	}
	function i(e = {}) {
		return r(!1, !!e.silent);
	}
	function a() {
		return r(!0, !1);
	}
	function o(e) {
		return n("sub2api", ...X.sub2api(e), {
			posting: e,
			label: e ? "Sub2API 异常扫描" : void 0,
			apply: (n, r) => {
				if (t.sub2api.snapshot = n, r) return t.sub2api.text = `异常扫描已入队 · 任务 #${r.task_id}，最终结果在任务回执中更新。`, "success";
				if (e) {
					let e = Z(n.result), r = {
						account_busy: "账号忙碌",
						cooldown: "冷却中",
						account_archived: "账号已归档",
						account_deactivated: "账号已停用",
						automatic_login_material_missing: "自动登录资料不足",
						unrecognized_remote_error: "远端错误原因未识别",
						remote_transient_error: "远端网络或限流错误",
						needs_reconciliation: "上次请求结果待核实",
						repair_in_progress: "修复进行中",
						sub2api_remote_deleted: "远端已删除并解除关联",
						remote_account_inventory_failed: "远端账号清单读取失败",
						local_association_state_unavailable: "本地关联读取失败",
						local_association_update_failed: "本地关联更新失败"
					}, i = Object.entries(Z(e.reasons)).filter(([, e]) => Xr(e)).map(([e, t]) => `${r[e] || "其他原因"} ${t}`).join("，");
					return t.sub2api.text = `本轮检查 ${e.remote_errors ?? 0} 条异常记录，已调度同步 ${e.sync_queued ?? 0}、刷新 ${e.refresh_queued ?? 0}、重授权 ${e.reauth_queued ?? 0}。${i ? `处理说明：${i}。` : ""}`, "success";
				}
				{
					let e = Z(n.sync), r = Z(n.monitor), i = Z(e.counts), a = $(r.group_ids).map((e) => Q(e)).filter(Boolean), o = a.length ? `分组 ID ${a.join("、")}` : "全部分组";
					return t.sub2api.text = `自动补传${e.enabled ? "已开启" : "已关闭"}；异常巡检${r.enabled ? "已开启" : "已关闭"}；巡检范围：${o}。待同步 ${i.pending ?? 0}，排队 ${i.queued ?? 0}，执行 ${i.running ?? 0}。`, "info";
				}
			},
			error: () => "Sub2API 状态或巡检请求未完成，请稍后重试。"
		});
	}
	function s() {
		return n("sub2apiGroups", ...X.sub2apiGroups(), {
			apply: (e) => {
				if (e.ok !== !0 || !Array.isArray(e.groups) || e.groups.some((e) => {
					let t = Z(e);
					return !Number.isSafeInteger(t.id) || Number(t.id) <= 0 || typeof t.name != "string";
				})) throw Error("分组响应格式无效，请重试");
				let n = [...new Map(e.groups.map((e) => {
					let t = Z(e);
					return [t.id, t];
				})).values()];
				return t.sub2apiGroups.snapshot = { options: n.map((e) => ({
					value: String(e.id),
					label: `${e.name}（ID ${e.id}）`
				})) }, t.sub2apiGroups.text = `已查询 ${n.length} 个分组`, "success";
			},
			error: (e) => {
				let t = e instanceof Error ? e.message : Q(Z(e).error);
				return t === "分组响应格式无效，请重试" ? t : `查询分组失败：${t || "请检查已保存的连接配置后重试"}`;
			}
		});
	}
	function c() {
		return o(!1);
	}
	function l() {
		return o(!0);
	}
	function u() {
		return n("c2a", ...X.c2aStatus(), {
			apply: (e) => {
				let n = Z(e.monitor);
				typeof n.enabled != "boolean" && Zr(), t.c2a.snapshot = n;
				let r = `自动巡检${n.enabled ? "已开启" : "已关闭"}`;
				if (n.error_code === "c2a_config_invalid") return t.c2a.text = `${r}。请检查并保存 C2A 连接配置。`, "warning";
				if (!n.state_available) return t.c2a.text = `${r}。修复状态暂不可用，请稍后重试。`, "warning";
				let i = Z(n.repair_stages), a = (e) => Xr(i[e]) ? i[e] : 0;
				return t.c2a.text = `${r}。待提交刷新 ${a("refresh_pending")}，等待刷新 ${a("refresh_wait")}，刷新冷却 ${a("refresh_retry")}，刷新失败已跳过 ${a("refresh_exhausted")}，同步待完成 ${a("sync_wait")}，已结束 ${a("done")}，已取消 ${a("cancelled")}。`, "info";
			},
			error: () => "暂时无法读取 C2A 巡检状态，请稍后重试。"
		});
	}
	function d() {
		return n("c2a", ...X.c2aCheck(), {
			posting: !0,
			label: "C2A 异常巡检",
			apply: (e, n) => (n || Zr(), t.c2a.text = `C2A 异常巡检已入队 · 任务 #${n.task_id}。扫描结果在任务回执中更新。`, "success"),
			error: (e) => Z(e).code === "c2a_config_invalid" || Z(e).error_code === "c2a_config_invalid" ? "C2A 连接配置无效，请检查并保存 API 基址和管理员 Key。" : "C2A 巡检暂时无法入队，请稍后重试。"
		});
	}
	return {
		refreshSentinel: i,
		checkSentinel: a,
		querySub2ApiGroups: s,
		refreshSub2Api: c,
		checkSub2Api: l,
		refreshC2a: u,
		checkC2a: d
	};
}
// src/features/config/tools/configConcurrencyActions.ts
function li(e, t, n) {
	let { states: r, run: i, emitToast: a } = n;
	function o(e = {}) {
		return i("concurrencyPreview", ...X.concurrencyPreview(), {
			silent: !!e.silent,
			inlineError: !0,
			apply: (t) => (r.concurrencyPreview.snapshot = t, e.silent || (r.concurrencyPreview.text = "迁移预览已刷新"), "success"),
			error: () => "迁移预览暂不可用，请刷新重试。"
		});
	}
	async function s(e = {}) {
		let t = r.concurrencyPreview.snapshot ? Promise.resolve() : o({ silent: !0 });
		await Promise.all([t, i("concurrency", ...X.concurrency(e.details), {
			silent: !!e.silent,
			apply: (e) => {
				r.concurrency.snapshot = e;
				let t = Z(e.global);
				return r.concurrency.text = `当前占用 ${t.occupied ?? 0} / ${t.limit ?? "—"}${t.draining ? "，等待现有任务结束" : ""}；预约 ${t.reserved ?? 0} · 执行 ${t.executing ?? 0} · 清理 ${t.cleaning ?? 0} · 调试保留 ${t.debug_hold ?? 0}；排队 ${e.queued ?? 0}`, "info";
			},
			error: () => "状态读取失败，请重试；显示的数据为上次观察结果。"
		})]);
	}
	function c() {
		if (n.disposed) return [];
		let t = [];
		for (let [n, i] of Object.entries(Z(r.concurrencyPreview.snapshot?.proposed_values))) {
			let r = e.field(n);
			!r || r.group !== "并发控制" || r.type !== "int" || e.isDirty(n) || !Xr(i) || Number(i) <= 0 || (e.setField(n, Number(i), { force: !0 }), t.push(n));
		}
		let i = t.length ? "迁移建议已填入草稿；核对全局和各类型上限后点击保存。" : "没有可填入的迁移建议，或相关字段已有未保存修改。";
		return r.concurrencyPreview.text = i, a(i, t.length ? "success" : "warning"), t;
	}
	function l(e) {
		if (n.disposed) return;
		if (e.startsWith("REGISTRATION_")) {
			t.onNavigateTasks?.({ registration: !0 });
			return;
		}
		let i = $(r.concurrency.snapshot?.types).map(Z).find((t) => t.config_key === e || t.key === e), a = i ? $(i.task_types).length ? $(i.task_types).map((e) => Q(e)) : [Q(i.key)] : [];
		t.onNavigateTasks?.({ types: [...new Set(a.filter(Boolean))] });
	}
	return {
		refreshConcurrency: s,
		loadConcurrencyPreview: o,
		applyConcurrencyPreview: c,
		locateConcurrencyTasks: l
	};
}
// src/features/config/configActions.ts
function ui(e, t = {}) {
	let n = oi(e, t, {
		refreshSentinel: (e) => p.refreshSentinel(e),
		refreshConcurrency: (e) => S.refreshConcurrency(e)
	}), { states: r, setVisible: i, setForeground: a, setPageActive: o, dispose: s } = n, { loadRoxyWorkspaces: c, saveRoxySelection: l, testProxy: u, testButler: d, getLiandongBrowserToken: f } = si(e, n), p = ci(n), { querySub2ApiGroups: m, refreshSentinel: h, checkSentinel: g, refreshSub2Api: _, checkSub2Api: v, refreshC2a: y, checkC2a: b } = p, S = li(e, t, n), { refreshConcurrency: C, loadConcurrencyPreview: w, applyConcurrencyPreview: T, locateConcurrencyTasks: E } = S;
	return {
		states: r,
		sub2apiGroups: x(() => r.sub2apiGroups.snapshot?.options || []),
		querySub2ApiGroups: m,
		roxyWorkspaces: x(() => r.roxy.snapshot?.items || []),
		loadRoxyWorkspaces: c,
		saveRoxySelection: l,
		testProxy: u,
		testButler: d,
		getLiandongBrowserToken: f,
		refreshSentinel: h,
		checkSentinel: g,
		refreshSub2Api: _,
		checkSub2Api: v,
		refreshC2a: y,
		checkC2a: b,
		refreshConcurrency: C,
		loadConcurrencyPreview: w,
		applyConcurrencyPreview: T,
		locateConcurrencyTasks: E,
		setVisible: i,
		setForeground: a,
		setPageActive: o,
		dispose: s
	};
}
// src/features/config/useConfigActions.ts
function di(t, n = {}) {
	let r = ui(t, n), i = I(() => !0);
	return l(i, (e) => {
		r.setForeground(e);
	}, {
		immediate: !0,
		flush: "sync"
	}), e(() => {
		r.dispose();
	}), r;
}
// src/config.ts
function fi(e, t) {
	let n = qr({
		api: Lr(),
		notify: t.notify
	}), i = u(), a = i.run(() => di(n, {
		onNavigateTasks: t.onNavigateTasks,
		notify: t.notify
	})), o = C(t.visible !== !1), s = null, c = l(n.fields, (e) => t.onSavedFields(e), { immediate: !0 }), d = n.subscribeSaved(() => t.onSaved?.()), f = S({ render: () => r(Pr, {
		owner: n,
		actions: a,
		active: o.value,
		notify: t.notify,
		ref: (e) => {
			s = e;
		}
	}) });
	return f.mount(e), {
		load: () => n.initialize(),
		refresh: () => n.refresh({ force: !0 }),
		open: (e) => s?.open(e),
		setVisible: (e) => {
			o.value = e, a.setPageActive(e);
		},
		destroy: () => {
			c(), d(), f.unmount(), i.stop(), n.dispose();
		}
	};
}
export { fi as mountConfig };
