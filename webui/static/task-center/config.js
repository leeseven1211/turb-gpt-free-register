import { $ as e, A as t, C as n, E as r, F as i, G as a, H as o, K as s, L as c, M as l, Q as u, S as d, Y as f, _ as p, d as m, dt as h, et as g, g as _, h as v, it as y, j as b, k as x, lt as S, m as C, mt as w, n as T, o as E, s as D, t as O, tt as k, v as A, x as j } from "./_plugin-vue_export-helper-DEroNXrJ.js";
import { i as M, n as N, r as P, t as F } from "./PopoverTrigger-CyZVnFyy.js";
import { n as I } from "./time-DOD6oyhP.js";
import { t as ee } from "./toast-T1KNFB7d.js";
import { r as te } from "./client-B5R_MNgP.js";
import { a as ne, n as re, r as ie } from "./taskIds-BlchWwUp.js";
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
}, ae = [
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
], oe = {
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
}, z = "gpt_console_config_group", se = {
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
	...oe,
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
var _e = new Map(ue), ve = new Set(ae), ye = /* @__PURE__ */ new Map();
for (let [e, t] of Object.entries(R)) {
	let n = ye.get(t);
	n ? n.push(e) : ye.set(t, [e]);
}
var be = /* @__PURE__ */ new WeakMap(), xe = /* @__PURE__ */ new WeakMap();
function Se(e) {
	return ve.has(e.key) ? "注册与账号" : _e.get(e.key) || e.group || "其他";
}
function B(e) {
	if (L[e]) return e;
	let t = R[e] || e || "其他";
	return Object.keys(L).find((e) => L[e].includes(t)) || t;
}
function V(e) {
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
	return V(e).slice();
}
function we(e) {
	let t = [...new Set(V(e).map((e) => B(e.group)))];
	return [...Object.keys(L).filter((e) => t.includes(e)), ...t.filter((e) => !L[e])];
}
function Te(e, t) {
	let n = [...new Set(V(t).filter((t) => B(t.group) === e).map((e) => e.group))];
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
function H(e, t) {
	let n = [...new Set(V(t).filter((t) => t.group === e).map((e) => Oe(e, t)))].filter(Boolean), r = ce[e] || [];
	return e === "代理与网络" && n.unshift("任务用池"), [...r.filter((e) => n.includes(e)), ...n.filter((e) => !r.includes(e))];
}
function U(e, t) {
	let n = B(e), r = L[e] ? Te(n, t)[0] || e : R[e] || e;
	return {
		menu: n,
		domain: r,
		section: H(r, t)[0] || ""
	};
}
function ke(e, t) {
	let n = Se(e);
	return {
		menu: B(n),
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
		B(i),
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
	let i = V(t), a = i.find((e) => e.key.toLowerCase() === r);
	if (a) return ke(a, t);
	let o = [...new Set(i.map((e) => e.group))], s = Object.entries(R).find(([e]) => e.toLowerCase() === r)?.[1], c = o.find((e) => e.toLowerCase() === r) || (s && o.includes(s) ? s : void 0);
	if (c) return {
		menu: B(c),
		domain: c,
		section: H(c, t)[0] || ""
	};
	let l = Object.keys(L).find((e) => e.toLowerCase() === r);
	if (l) return U(l, t);
	let u = i.filter((e) => Ae(e, t).includes(r)), d = u.find((e) => B(e.group) === n) || u[0];
	if (d) return ke(d, t);
	let f = we(t).find((e) => e.toLowerCase().includes(r));
	return f ? U(f, t) : null;
}
function Me(e, t, n) {
	let r = V(e.fields.value).filter((n) => n.group === t.domain && (!t.section || Oe(n, e.fields.value) === t.section));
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
		["Email Butler 风险扫描", ["EMAIL_BUTLER_"]],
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
		let r = e, a = n, s = k(!1), l = k(), u = C(() => r.query.trim().toLowerCase()), d = C(() => we(r.owner.fields.value)), f = C(() => {
			let e = /* @__PURE__ */ new Map();
			for (let t of Ce(r.owner.fields.value)) {
				let n = B(t.group), r = e.get(n) || [];
				r.push(t), e.set(n, r);
			}
			return e;
		}), g = C(() => {
			let e = /* @__PURE__ */ new Map();
			for (let [t, n] of f.value) for (let r of n) e.set(r.key, t);
			return e;
		}), _ = C(() => {
			let e = /* @__PURE__ */ new Map();
			for (let t of r.owner.dirtyKeys.value) {
				let n = g.value.get(t);
				n && e.set(n, (e.get(n) || 0) + 1);
			}
			return e;
		}), y = C(() => {
			let e = u.value, t = r.owner.fields.value, n = d.value.flatMap((n) => {
				let r = f.value.get(n) || [];
				return e && !n.toLowerCase().includes(e) && !r.some((n) => Ae(n, t).includes(e)) ? [] : [{
					name: n,
					category: Pe(n),
					dirty: _.value.get(n) || 0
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
		function b(e) {
			s.value = !1, a("select", e), t(() => {
				l.value?.getClientRects().length && l.value.focus({ preventScroll: !0 });
			});
		}
		return o(u, (e) => {
			s.value = !!e;
		}), (t, n) => (i(), A("nav", Fe, [v("div", Ie, [
			n[4] ||= v("label", { for: "config-vue-search" }, "搜索配置", -1),
			v("div", Le, [n[2] ||= v("svg", {
				class: "config-vue-search-icon",
				viewBox: "0 0 16 16",
				fill: "none",
				"aria-hidden": "true"
			}, [v("circle", {
				cx: "7",
				cy: "7",
				r: "4.5",
				stroke: "currentColor",
				"stroke-width": "1.4"
			}), v("path", {
				d: "M10.5 10.5L13.5 13.5",
				stroke: "currentColor",
				"stroke-width": "1.4",
				"stroke-linecap": "round"
			})], -1), v("input", {
				id: "config-vue-search",
				type: "search",
				value: e.query,
				placeholder: "搜索名称或配置键",
				onInput: n[0] ||= (e) => a("search", e.target.value)
			}, null, 40, Re)]),
			v("button", {
				ref_key: "toggle",
				ref: l,
				type: "button",
				class: "config-vue-nav-toggle",
				"aria-expanded": s.value,
				"aria-controls": "config-vue-menu",
				"aria-label": "切换配置分类",
				onClick: n[1] ||= (e) => s.value = !s.value
			}, [v("span", null, w(e.active || "选择配置分类"), 1), n[3] ||= v("span", {
				class: "config-vue-chevron",
				"aria-hidden": "true"
			}, null, -1)], 8, ze)
		]), v("div", {
			id: "config-vue-menu",
			class: h(["config-vue-menu", { "is-expanded": s.value }])
		}, [(i(!0), A(m, null, c(y.value, (t) => (i(), A("div", {
			key: t.name,
			class: "config-vue-nav-group"
		}, [v("p", null, w(t.name), 1), (i(!0), A(m, null, c(t.items, (t) => (i(), A("button", {
			key: t.name,
			type: "button",
			"data-config-nav": t.name,
			"aria-current": e.active === t.name ? "page" : void 0,
			onClick: (e) => b(t.name)
		}, [v("span", Ve, w(t.name), 1), t.dirty ? (i(), A("small", He, w(t.dirty) + " 待保存", 1)) : p("", !0)], 8, Be))), 128))]))), 128)), u.value && !y.value.length ? (i(), A("p", Ue, "未找到匹配配置")) : p("", !0)], 2)]));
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
	key: 1,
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
		let n = e, r = t, l = k(""), u = k(!1), f = k(), h = k(), g = !1, y = C(() => [...n.values.filter((e) => e !== "" && !n.options.some((t) => t.value === e)).map((e) => ({
			value: e,
			label: `当前值（${e}）`
		})), ...n.options]), b = C(() => {
			let e;
			if (n.country) try {
				e = new Intl.DisplayNames(["en"], { type: "region" });
			} catch {}
			return y.value.map((t) => {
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
		}), T = C(() => {
			let e = l.value.trim().toLowerCase();
			if (!e) return y.value;
			if (n.country && /^[a-z]{2}$/.test(e)) {
				let t = y.value.find((t) => t.value.toLowerCase() === e);
				if (t) return n.single ? [t] : [t, ...b.value.filter(({ item: n, text: r }) => n.value !== t.value && r.includes(e)).map(({ item: e }) => e)];
			}
			let t = e.split(/\s+/), r = b.value.filter(({ text: e }) => t.every((t) => e.includes(t))).map(({ item: e }) => e), i = r.filter((t) => t.value.toLowerCase() === e || t.label.toLowerCase() === e);
			if (!i.length || i.length === r.length) return r;
			let a = new Set(i);
			return [...i, ...r.filter((e) => !a.has(e))];
		}), D = C(() => n.values.map((e) => y.value.find((t) => t.value === e)?.label || e).join("、") || n.emptyLabel), O = C(() => n.placeholder || (n.country ? "搜索国家名称或代码" : "搜索并筛选"));
		function j(e) {
			n.disabled || (n.single ? (r("change", [e]), u.value = !1) : r("change", n.values.includes(e) ? n.values.filter((t) => t !== e) : [...n.values, e]));
		}
		function I(e) {
			e && (l.value = ""), u.value = e;
		}
		function ee(e) {
			e.preventDefault(), f.value?.focus({ preventScroll: !0 });
		}
		function te(e) {
			if (e.key !== "Tab" || e.isComposing || e.altKey || e.ctrlKey || e.metaKey) return;
			let t = e.currentTarget.querySelectorAll("input:not(:disabled), button:not(:disabled)"), n = e.shiftKey ? t[0] : t[t.length - 1];
			e.target === n && h.value && (e.stopPropagation(), e.shiftKey && e.preventDefault(), g = !0, h.value.focus({ preventScroll: !0 }), u.value = !1);
		}
		function ne(e) {
			g && e.preventDefault(), g = !1;
		}
		o(() => n.disabled, (e) => {
			e && (u.value = !1);
		});
		function re(e) {
			if (e.isComposing) return;
			let t = e.currentTarget;
			if (e.target === f.value) {
				if (e.key === "Enter") {
					e.preventDefault();
					let t = T.value.find((e) => !e.disabled);
					t && j(t.value);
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
		return (t, n) => (i(), _(S(M), {
			open: u.value,
			"onUpdate:open": I
		}, {
			default: a(() => [d(S(F), { "as-child": "" }, {
				default: a(() => [v("button", x({
					ref_key: "trigger",
					ref: h
				}, t.$attrs, {
					type: "button",
					class: "config-vue-picker",
					"aria-label": `${e.label}：${D.value}`,
					disabled: e.disabled,
					title: D.value
				}), w(D.value), 17, Ge)]),
				_: 1
			}), d(S(N), null, {
				default: a(() => [d(S(P), {
					"as-child": "",
					side: "bottom",
					align: "start",
					"side-offset": 6,
					"collision-padding": 10,
					"hide-when-detached": "",
					onOpenAutoFocus: ee,
					onCloseAutoFocus: ne,
					onEscapeKeyDown: n[1] ||= (e) => {
						e.isComposing && e.preventDefault();
					}
				}, {
					default: a(() => [v("div", x(typeof t.$attrs.id == "string" ? { "aria-labelledby": t.$attrs.id } : {}, {
						class: "config-vue-picker-menu",
						onKeydownCapture: te,
						onKeydown: re
					}), [
						s(v("input", {
							ref_key: "searchInput",
							ref: f,
							"onUpdate:modelValue": n[0] ||= (e) => l.value = e,
							type: "search",
							disabled: e.disabled,
							"aria-label": `搜索${e.label}`,
							placeholder: O.value
						}, null, 8, Ke), [[E, l.value]]),
						!e.single && e.values.length ? (i(), A("div", {
							key: 0,
							class: "config-vue-chips",
							"aria-label": e.country ? "已选国家，可点击移除" : `已选${e.label}，可点击移除`
						}, [(i(!0), A(m, null, c(e.values, (e) => (i(), A("button", {
							key: e,
							type: "button",
							class: "config-vue-chip",
							"aria-label": `移除 ${e}`,
							onClick: (t) => j(e)
						}, w(y.value.find((t) => t.value === e)?.label || e) + " × ", 9, Je))), 128))], 8, qe)) : p("", !0),
						v("div", {
							class: "config-vue-picker-options",
							"aria-label": e.label,
							role: "group"
						}, [(i(!0), A(m, null, c(T.value, (t) => (i(), A("button", {
							key: t.value,
							type: "button",
							"data-choice": "",
							disabled: t.disabled,
							"aria-pressed": e.values.includes(t.value),
							title: t.reason,
							onClick: (e) => j(t.value)
						}, [v("span", Ze, w(e.values.includes(t.value) ? "✓" : "○"), 1), v("span", Qe, w(t.label) + w(t.disabled && t.reason ? `（${t.reason}）` : ""), 1)], 8, Xe))), 128))], 8, Ye),
						T.value.length ? p("", !0) : (i(), A("p", $e, w(y.value.length ? e.emptySearchText : e.emptyOptionsText), 1))
					], 16)]),
					_: 1
				})]),
				_: 1
			})]),
			_: 1
		}, 8, ["open"]));
	}
}), tt = ["aria-busy"], nt = [
	"aria-label",
	"aria-describedby",
	"disabled",
	"data-config-field-action"
], rt = ["id", "role"], it = /*#__PURE__*/ O(/* @__PURE__ */ n({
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
		} }, r = C(() => n[t.fieldKey]), a = C(() => r.value ? t.actions.states[r.value.name] : null);
		return (t, n) => r.value && a.value ? (i(), A("div", {
			key: 0,
			class: "config-field-actions",
			"aria-busy": a.value.loading || a.value.posting
		}, [v("button", {
			type: "button",
			class: "btn",
			"aria-label": r.value.accessibleLabel,
			"aria-describedby": r.value.feedback && a.value.text ? `config-field-action-${e.fieldKey}-feedback` : void 0,
			disabled: a.value.loading || a.value.posting,
			"data-config-field-action": e.fieldKey,
			onClick: n[0] ||= (e) => r.value.run()
		}, w(a.value.loading || a.value.posting ? r.value.loadingLabel || "正在查询…" : r.value.label), 9, nt), r.value.feedback && a.value.text ? (i(), A("p", {
			key: 0,
			id: `config-field-action-${e.fieldKey}-feedback`,
			class: h(["config-field-action-feedback", a.value.error ? "config-vue-error" : "hint"]),
			role: a.value.error ? "alert" : "status"
		}, w(a.value.text), 11, rt)) : p("", !0)], 8, tt)) : p("", !0);
	}
}), [["__scopeId", "data-v-9965eb71"]]), at = ["aria-busy"], ot = { class: "config-sub2api-input-row" }, st = [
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
		let n = e, r = t, a = k(""), o = C(() => [...new Set(n.value.split(/[,，\s]+/).filter(Boolean))]), l = C(() => n.actions.states.sub2apiGroups), u = C(() => [...n.actions.sub2apiGroups.value, ...o.value.filter((e) => !n.actions.sub2apiGroups.value.some((t) => t.value === e)).map((e) => ({
			value: e,
			label: `已配置分组（ID ${e}）`
		}))]), d = C(() => {
			let e = a.value.trim().toLowerCase();
			if (!e) return u.value;
			let t = e.split(/\s+/);
			return u.value.filter((e) => {
				let n = `${e.value} ${e.label}`.toLowerCase();
				return t.every((e) => n.includes(e));
			});
		}), f = C(() => o.value.length ? `当前选择分组 ID：${o.value.join("、")}。` : "当前选择全部分组（可查询分组后勾选，也可直接填写 ID）。");
		function g(e, t) {
			r("change", (t ? [...o.value, e] : o.value.filter((t) => t !== e)).join(","));
		}
		return (t, n) => (i(), A("div", {
			class: "config-sub2api-groups-v2",
			"data-sub2api-monitor-groups": "",
			"aria-busy": l.value.loading
		}, [
			v("div", ot, [v("input", {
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
			}, null, 40, st), v("button", {
				type: "button",
				class: "btn",
				"data-query-sub2api-groups": "",
				disabled: l.value.loading,
				onClick: n[1] ||= (t) => e.actions.querySub2ApiGroups()
			}, w(l.value.loading ? "正在查询…" : "查询分组"), 9, ct)]),
			v("p", {
				id: `${e.id}-groups-help`,
				class: "config-setting-short-help-v2"
			}, " 使用已保存的 Sub2API 连接查询；可多选，不选时扫描全部分组，修改后点击保存生效。 ", 8, lt),
			u.value.length ? (i(), A("div", ut, [s(v("input", {
				"onUpdate:modelValue": n[2] ||= (e) => a.value = e,
				type: "search",
				"data-sub2api-monitor-group-search": "",
				placeholder: "搜索分组名称或 ID",
				"aria-label": "搜索异常巡检分组",
				autocomplete: "off",
				spellcheck: "false"
			}, null, 512), [[E, a.value]]), a.value.trim() ? (i(), A("span", dt, " 匹配 " + w(d.value.length) + " / " + w(u.value.length), 1)) : p("", !0)])) : p("", !0),
			v("div", ft, [(i(!0), A(m, null, c(d.value, (e) => (i(), A("label", {
				key: e.value,
				class: h(["config-multi-option-v2", { "is-selected": o.value.includes(e.value) }])
			}, [v("input", {
				type: "checkbox",
				"data-sub2api-monitor-group-id": e.value,
				checked: o.value.includes(e.value),
				onChange: (t) => g(e.value, t.target.checked)
			}, null, 40, pt), v("span", null, w(e.label), 1)], 2))), 128))]),
			u.value.length && !d.value.length ? (i(), A("p", mt, " 未找到匹配分组 ")) : p("", !0),
			v("p", {
				id: `${e.id}-groups-status`,
				class: "config-setting-short-help-v2 config-sub2api-status",
				"data-sub2api-monitor-groups-status": "",
				role: "status",
				"aria-live": "polite"
			}, w(f.value), 9, ht)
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
			e.legacy ? (i(), A("p", vt, "兼容保留")) : e.accountCodex ? (i(), A("p", yt, w(S(Ee)(e.owner.field("CODEX_OAUTH_DRIVER")).find((t) => t.value === e.owner.readField("CODEX_OAUTH_DRIVER"))?.label || e.owner.readField("CODEX_OAUTH_DRIVER")) + " · 由注册主链路统一维护 ", 1)) : (i(), A("fieldset", {
				key: 2,
				disabled: e.readonly,
				class: h(["config-vue-control-group", {
					"has-multiline": e.field.type === "list_str_multiline",
					"has-secret": !!e.field.secret
				}])
			}, [e.field.key === "SUB2API_MONITOR_GROUP_IDS" && e.actions ? (i(), _(gt, {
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
			])) : ["PROXY_POOL_WAIT_TIMEOUT", "SMS_MAX_PRICE"].includes(e.field.key) ? (i(), A("div", xt, [v("select", {
				id: e.id,
				"data-key": e.field.key,
				value: e.composite.mode,
				"aria-label": e.field.key === "SMS_MAX_PRICE" ? "价格上限模式" : "领取等待模式",
				"aria-invalid": !!e.error,
				onChange: a[1] ||= (e) => n("setCompositeMode", e.target.value)
			}, [e.field.key === "PROXY_POOL_WAIT_TIMEOUT" ? (i(), A(m, { key: 0 }, [a[11] ||= v("option", { value: "continuous" }, "持续等待", -1), a[12] ||= v("option", { value: "timed" }, "限时等待", -1)], 64)) : (i(), A(m, { key: 1 }, [a[13] ||= v("option", { value: "unlimited" }, "不设上限", -1), a[14] ||= v("option", { value: "limited" }, "设上限", -1)], 64))], 40, St), e.compositeActive ? (i(), A("input", {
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
			}, null, 40, Ct)) : p("", !0)])) : e.isCountry || e.multi || e.searchableSingleSelect ? (i(), _(et, {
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
				"empty-label": e.field.key === "PLAN_CHECK_COUNTRIES" ? "沿用账号注册国家" : e.field.key === "PROXY_POOL_COUNTRIES" ? "未选择额外预热国家" : "未选择",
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
			}, [(i(!0), A(m, null, c(e.options, (e) => (i(), A("option", {
				key: e.value,
				value: e.value,
				disabled: e.disabled,
				title: e.reason
			}, w(e.label) + w(e.disabled && e.reason ? `（${e.reason}）` : ""), 9, Tt))), 128))], 40, wt)) : e.field.type === "list_str_multiline" ? (i(), A("textarea", {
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
			}, [v("input", {
				id: e.id,
				"data-key": e.field.key,
				type: "checkbox",
				role: "switch",
				checked: !!e.value,
				"aria-label": e.field.label,
				"aria-invalid": !!e.error,
				"aria-describedby": `${e.id}-help ${e.id}-error`,
				onInput: a[6] ||= (e) => n("input", e)
			}, null, 40, Dt), v("span", Ot, w(e.value ? "已开启" : "已关闭"), 1)], 2)) : (i(), A("input", {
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
			}, " 清除 ", 8, At)) : p("", !0)], 10, bt)),
			e.accountCodex ? (i(), A("p", jt, "注册和账号补全共用同一套 Codex OAuth 执行方式，请到注册主链路修改。")) : p("", !0),
			e.field.reason ? (i(), A("p", Mt, w(e.field.reason), 1)) : p("", !0),
			e.error ? (i(), A("p", {
				key: 5,
				id: `${e.id}-error`,
				class: "config-vue-error",
				role: "alert"
			}, w(e.error), 9, Nt)) : p("", !0),
			e.actions && r.includes(e.field.key) ? (i(), _(it, {
				key: 6,
				actions: e.actions,
				"field-key": e.field.key
			}, null, 8, ["actions", "field-key"])) : p("", !0),
			e.actions && e.field.group === "并发控制" && e.field.key !== "GLOBAL_TASK_WORKERS" ? (i(), A("button", {
				key: 7,
				type: "button",
				class: "config-vue-locate-btn",
				onClick: a[10] ||= (e) => n("locateConcurrencyTasks")
			}, " 定位任务 ")) : p("", !0)
		]));
	}
});
// src/features/config/useConfigFieldHelp.ts
function Ft(e) {
	let t = C(() => {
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
	], r = C(() => (e.field.help || "").trim()), i = C(() => n.some((e) => r.value.includes(e)) ? 72 : 40), a = C(() => {
		let e = r.value, t = i.value;
		if (e.length <= t) return e;
		let n = e.slice(0, t), a = Math.max(...[
			"。",
			"；",
			"，",
			"、"
		].map((e) => n.lastIndexOf(e))), o = a >= Math.min(18, Math.floor(t / 2)) ? a + 1 : t, s = e.slice(0, o).replace(/[，、；：\s]+$/, "");
		return `${s}${s.length < e.length ? "…" : ""}`;
	}), o = C(() => {
		let e = t.value;
		if (!e) return "";
		if (e.some((e) => !e.key && e.raw.trim())) return a.value;
		let n = e.map((e) => e.key).filter(Boolean), r = n.length >= 2 && n.every((e) => ["true", "false"].includes(e.toLowerCase()));
		return n.length >= 2 && !r ? n.join(" / ") : a.value;
	});
	return {
		structuredHelp: t,
		showStructuredFull: C(() => !!t.value && r.value.length <= i.value),
		compactHelp: C(() => t.value ? o.value : a.value)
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
		return (a, o) => e.field.help ? (i(), A("p", {
			key: 0,
			id: `${e.id}-help`,
			class: h(["hint", { "is-structured-hint": S(n) }])
		}, [S(n) ? (i(!0), A(m, { key: 0 }, c(S(t), (e, t) => (i(), A("span", {
			key: t,
			class: h(["config-hint-segment", { "is-plain": !e.key }])
		}, [e.key ? (i(), A(m, { key: 0 }, [
			e.leading ? (i(), A("span", Lt, w(e.leading), 1)) : p("", !0),
			v("span", Rt, w(e.key), 1),
			o[0] ||= v("span", { class: "config-hint-eq" }, "=", -1),
			v("span", zt, w(e.val), 1)
		], 64)) : (i(), A(m, { key: 1 }, [j(w(e.raw), 1)], 64)), e.sep ? (i(), A("span", Bt, w(e.sep), 1)) : p("", !0)], 2))), 128)) : (i(), A(m, { key: 1 }, [j(w(S(r)), 1)], 64))], 10, It)) : p("", !0);
	}
});
// src/features/config/configFieldValue.ts
function Ht(e) {
	let t = C(() => e.owner.readField(e.field.key)), n = C(() => `config-field-${e.field.key}`), r = C(() => e.owner.fieldErrors[e.field.key] || ""), i = C(() => !!e.field.readonly || e.field.editable === !1 || !!e.field.disable_enable && !t.value), a = C(() => [
		"PROXY_POOL_COUNTRIES",
		"PLAN_CHECK_COUNTRIES",
		"REGISTRATION_COUNTRY"
	].includes(e.field.key)), o = C(() => [
		"EMAIL_SOURCE",
		"ROXY_RANDOM_OS_CHOICES",
		"BROWSER_DATA_SAVER_AUTH_FLOWS",
		"BROWSER_DATA_SAVER_BLOCKED_RESOURCE_TYPES"
	].includes(e.field.key) || e.field.type === "list_str_multiline" && !!(e.field.options?.length || e.field.csv_options?.length)), s = C(() => e.owner.readComposite(e.field.key) || (e.field.key === "PROXY_POOL_WAIT_TIMEOUT" ? {
		mode: Number(t.value) > 0 ? "timed" : "continuous",
		raw: Number(t.value) > 0 ? String(t.value) : ""
	} : {
		mode: String(t.value ?? "").trim() ? "limited" : "unlimited",
		raw: String(t.value ?? "")
	})), c = C(() => ["timed", "limited"].includes(s.value.mode)), l = C(() => e.owner.isDirty(e.field.key) ? e.field.secret && e.owner.secretDraft(e.field.key).mode === "clear" ? "待清除" : "待保存" : e.field.invalid_env ? "配置值无效，未生效" : e.field.secret ? e.field.configured ? "密钥已配置" : "未配置" : e.field.restart ? "已配置 · 需重启" : ""), u = C(() => e.owner.isDirty(e.field.key) ? e.field.secret && e.owner.secretDraft(e.field.key).mode === "clear" ? "is-clear" : "is-pending" : e.field.invalid_env ? "is-error" : e.field.secret ? e.field.configured ? "is-configured" : "is-unconfigured" : e.field.restart ? "is-restart" : ""), d = C(() => e.field.key === "ACCOUNT_CODEX_DRIVER"), f = C(() => e.field.type === "bool" && !e.legacy && !d.value);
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
	let { value: n, readonly: r, countryList: i, multi: a } = t, o = C(() => i.value && !!e.field.country_codes?.length), s = C(() => [
		"PROXY_POOL_DEFAULT_COUNTRY",
		"REGISTRATION_COUNTRY",
		"ACCOUNT_AT_REFRESH_COUNTRY"
	].includes(e.field.key) && !!e.field.country_codes?.length), c = C(() => Ee(e.field)), l = C(() => {
		let t = ["EMAIL_SOURCE", "ROXY_RANDOM_OS_CHOICES"].includes(e.field.key) ? /[,\n]+/ : o.value || a.value ? /[,\n\s]+/ : /\n/, r = (Array.isArray(n.value) ? n.value : String(n.value ?? "").split(t)).map((e) => e.trim()).filter(Boolean), s = i.value ? [...new Set(r.map((e) => e.toUpperCase()))] : r;
		return e.field.key === "EMAIL_SOURCE" && Array.isArray(e.field.options) ? s.filter((e) => c.value.some((t) => t.value === e)) : s;
	}), u = C(() => {
		let t = o.value || s.value ? qt(e.field.country_codes || [], e.field.country_names) : c.value;
		return !t.length && e.field.csv_options && (t = e.field.csv_options.map((e) => ({
			value: e,
			label: e
		}))), e.field.key === "ACCOUNT_LIVE_CHECK_DRIVER" && !e.owner.readField("ACCOUNT_LIVE_CHECK_BROWSER_ENABLED") && (t = t.filter((e) => e.value !== "browser_roxy" || e.disabled)), e.field.key === "ACCOUNT_AT_REFRESH_COUNTRY" && (t = [{
			value: "",
			label: "跟随注册国家"
		}, ...t]), t;
	}), d = C(() => {
		let t = e.field.key === "REGISTRATION_DRIVER" ? De(n.value) : String(n.value ?? "");
		return u.value.find((e) => e.value.toLowerCase() === t.trim().toLowerCase())?.value ?? t;
	}), f = C(() => {
		let e = u.value, t = d.value;
		return !a.value && !o.value && t && !e.some((e) => e.value === t) ? [{
			value: t,
			label: `当前配置（${t}）`
		}, ...e] : e;
	}), p = C(() => s.value || !!e.field.options?.length), m = C(() => !a.value && !o.value && p.value && (s.value || f.value.length >= 5));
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
		isCountryPicker: C(() => o.value || s.value || ["PROXY_1024_REGION", "BROWSER_LOCALE_PROFILE"].includes(e.field.key)),
		pickerDisabled: C(() => r.value || m.value && (f.value.length <= 1 || f.value.every((e) => e.disabled)))
	};
}
// src/features/config/ConfigField.vue?vue&type=script&setup=true&lang.ts
var Yt = ["data-config-setting"], Xt = { class: "config-vue-field-copy" }, Zt = { class: "config-vue-field-name" }, Qt = { class: "config-vue-field-title" }, $t = ["for", "title"], en = ["title"], W = /* @__PURE__ */ n({
	__name: "ConfigField",
	props: {
		owner: {},
		field: {},
		actions: {},
		legacy: { type: Boolean }
	},
	setup(e) {
		let t = e, n = Ht(t), { value: r, id: a, error: o, readonly: s, multi: c, composite: l, compositeActive: u, status: f, statusTone: m, accountCodex: g, isSwitch: _, setCompositeMode: y, set: b, input: x, normalizeText: C, setList: T } = n, { isCountry: E, list: D, selectValue: O, options: k, hasSelect: j, searchableSingleSelect: M, isCountryPicker: N, pickerDisabled: P } = Jt(t, n);
		return (t, n) => (i(), A("div", {
			class: h(["config-vue-field", {
				"is-invalid": S(o),
				"is-dirty": e.owner.isDirty(e.field.key),
				"is-switch": S(_),
				"is-readonly": S(s) || e.legacy || S(g),
				"is-secret": !!e.field.secret
			}]),
			"data-config-setting": e.field.key
		}, [v("div", Xt, [v("div", Zt, [v("span", Qt, [v("label", {
			for: S(a),
			title: e.field.key
		}, w(e.field.label || e.field.key), 9, $t), e.field.label && e.field.label !== e.field.key ? (i(), A("code", {
			key: 0,
			title: e.field.key
		}, w(e.field.key), 9, en)) : p("", !0)]), S(f) ? (i(), A("span", {
			key: 0,
			class: h(["config-vue-field-status", S(m)]),
			role: "status"
		}, w(S(f)), 3)) : p("", !0)]), d(Vt, {
			field: e.field,
			id: S(a)
		}, null, 8, ["field", "id"])]), d(Pt, {
			owner: e.owner,
			field: e.field,
			id: S(a),
			actions: e.actions,
			legacy: e.legacy,
			readonly: S(s),
			value: S(r),
			error: S(o),
			"account-codex": S(g),
			composite: S(l),
			"composite-active": S(u),
			"is-country": S(E),
			multi: S(c),
			"searchable-single-select": S(M),
			"is-country-picker": S(N),
			"picker-disabled": S(P),
			"select-value": S(O),
			list: S(D),
			options: S(k),
			"has-select": S(j),
			onSet: S(b),
			onInput: S(x),
			onNormalizeText: S(C),
			onSetList: S(T),
			onSetCompositeMode: S(y),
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
}), tn = ["data-config-tool", "aria-busy"], nn = { class: "config-tool-picker-group" }, rn = { class: "config-tool-controls config-tool-controls--roxy" }, an = ["disabled"], on = ["disabled"], sn = {
	key: 0,
	class: "config-tool-notice",
	role: "status"
}, cn = { class: "config-tool-controls" }, ln = ["disabled"], un = {
	key: 2,
	class: "config-tool-head config-tool-head--inline"
}, dn = ["disabled"], fn = { class: "config-tool-controls" }, pn = ["disabled"], mn = ["disabled"], hn = { class: "config-tool-facts" }, gn = { class: "config-tool-controls" }, _n = ["disabled"], vn = ["disabled"], yn = { class: "config-tool-controls" }, bn = ["disabled"], xn = ["disabled"], Sn = { class: "config-tool-head config-tool-head--inline" }, Cn = { class: "config-tool-controls" }, wn = ["disabled"], Tn = ["disabled"], En = {
	key: 0,
	class: "hint"
}, Dn = {
	key: 1,
	class: "config-tool-notice config-action-error",
	role: "alert"
}, On = ["disabled"], kn = {
	key: 2,
	class: "config-migration-preview"
}, An = { class: "config-tool-controls" }, jn = ["disabled"], Mn = {
	key: 3,
	class: "config-concurrency-types"
}, Nn = { class: "config-concurrency-metrics" }, Pn = { key: 0 }, Fn = { key: 1 }, In = ["onClick"], Ln = {
	key: 4,
	class: "config-concurrency-extra"
}, Rn = /*#__PURE__*/ O(/* @__PURE__ */ n({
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
		let t = e, n = C(() => t.actions.states[t.tool]), r = C(() => n.value.loading || n.value.posting), a = (e) => e && typeof e == "object" && !Array.isArray(e) ? e : {}, s = (e, t = "—") => typeof e == "string" || typeof e == "number" ? String(e) : t, l = (e) => Array.isArray(e) ? e.map(a) : [], u = C(() => `${t.owner.readField("ROXY_WORKSPACE_ID") || ""}::${t.owner.readField("ROXY_PROJECT_ID") || ""}`), f = C(() => t.actions.roxyWorkspaces.value.map((e) => ({
			value: `${e.id}::${e.projectId}`,
			label: e.label
		}))), h = C(() => `当前团队：${t.owner.readField("ROXY_WORKSPACE_ID") || "未设置"}`);
		function g(e) {
			let n = e[0] || "", r = t.actions.roxyWorkspaces.value.find((e) => `${e.id}::${e.projectId}` === n);
			r && (t.owner.setField("ROXY_WORKSPACE_ID", r.id), t.owner.setField("ROXY_PROJECT_ID", r.projectId));
		}
		function _() {
			return t.actions.saveRoxySelection(String(t.owner.readField("ROXY_WORKSPACE_ID") || ""), String(t.owner.readField("ROXY_PROJECT_ID") || ""));
		}
		let y = C(() => t.actions.roxyWorkspaces.value.some((e) => `${e.id}::${e.projectId}` === u.value)), x = C(() => t.tool === "roxy" ? ["ROXY_WORKSPACE_ID", "ROXY_PROJECT_ID"].map((e) => t.owner.field(e)).find((e) => e?.readonly || e?.editable === !1) : void 0), T = C(() => x.value ? x.value.reason || "当前部署不可编辑 Roxy 团队与项目。" : ""), E;
		o(() => [t.tool, t.active], ([e, n]) => {
			E && t.actions.setVisible(E, !1), E = e === "sentinel" || e === "concurrency" ? e : void 0, E && t.actions.setVisible(E, n);
		}, { immediate: !0 }), b(() => {
			E && t.actions.setVisible(E, !1);
		});
		let D = C(() => a(n.value.snapshot?.candidate)), O = C(() => a(n.value.snapshot?.builtin)), k = C(() => ({
			not_checked: "尚未检查",
			same: "同当前一致",
			version_changed: "发现新版本",
			content_changed: "同版本内容变化",
			unknown: "暂无法比较"
		})[s(n.value.snapshot?.comparison)] || "暂无法比较"), j = (e) => e === "static_markers_present" ? "通过（未运行验证）" : e === "needs_adaptation" ? "需要适配" : "尚未检查", M = C(() => {
			let e = Number(n.value.snapshot?.last_checked_at);
			return e > 0 && Number.isFinite(e) ? (/* @__PURE__ */ new Date(e * 1e3)).toLocaleString("zh-CN", { hour12: !1 }) : "尚未检查";
		}), N = C(() => l(n.value.snapshot?.types)), P = C(() => l(n.value.snapshot?.batches).map((e) => ({
			label: s(e.label || e.key || e.id || e.batch_id, "当前"),
			occupied: e.occupied ?? e.active ?? 0,
			limit: e.limit ?? "—"
		}))), F = C(() => t.actions.states.concurrencyPreview), ee = (e) => {
			let t = a(e), n = s(t.code || t.reason || e), r = t.occupied != null && t.limit != null ? `（${t.occupied}/${t.limit}）` : "", i = {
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
		};
		return (t, o) => (i(), A("div", {
			class: "config-tool-panel-v2 config-action-tools",
			"data-config-tool": e.tool,
			"aria-busy": r.value
		}, [e.tool === "roxy" ? (i(), A(m, { key: 0 }, [
			o[14] ||= v("div", { class: "config-tool-head" }, [v("strong", null, "团队 / 项目选择"), v("p", { class: "hint" }, "获取已保存连接中的团队与项目，选择后单独保存。")], -1),
			v("div", nn, [o[13] ||= v("span", { class: "config-tool-field-label" }, "团队 / 项目", -1), v("div", rn, [
				d(et, {
					class: "config-roxy-picker",
					"data-roxy-workspace-picker": "",
					label: "团队 / 项目",
					single: "",
					disabled: r.value || !!T.value,
					values: y.value ? [u.value] : [],
					options: f.value,
					"empty-label": h.value,
					"empty-options-text": "请先点击「获取团队」加载列表",
					placeholder: "搜索团队、项目名称或 ID",
					onChange: g
				}, null, 8, [
					"disabled",
					"values",
					"options",
					"empty-label"
				]),
				v("button", {
					type: "button",
					class: "btn",
					"data-config-action": "load-roxy",
					disabled: r.value || !!T.value,
					onClick: o[0] ||= (t) => e.actions.loadRoxyWorkspaces()
				}, w(n.value.loading ? "正在获取…" : "获取团队"), 9, an),
				v("button", {
					type: "button",
					class: "btn primary",
					"data-config-action": "save-roxy",
					disabled: r.value || !y.value || !!T.value,
					onClick: _
				}, w(n.value.posting ? "正在保存…" : "保存选择"), 9, on)
			])]),
			T.value ? (i(), A("p", sn, w(T.value), 1)) : p("", !0)
		], 64)) : e.tool === "proxy" ? (i(), A(m, { key: 1 }, [o[15] ||= v("div", { class: "config-tool-head" }, [v("strong", null, "代理供应商本地联调"), v("p", { class: "hint" }, "会实际提取并检测 1 个 IP，可能产生少量流量或配额消耗。API 请求会绕过系统代理。")], -1), v("div", cn, [v("button", {
			type: "button",
			class: "btn",
			"data-config-action": "test-proxy",
			disabled: r.value,
			onClick: o[1] ||= (t) => e.actions.testProxy()
		}, w(r.value ? "正在测试…" : "提取并测试 1 个 IP"), 9, ln)])], 64)) : e.tool === "butler" ? (i(), A("div", un, [o[16] ||= v("strong", null, "Email Butler 连接与权限", -1), v("button", {
			type: "button",
			class: "btn",
			"data-config-action": "test-butler",
			disabled: r.value,
			onClick: o[2] ||= (t) => e.actions.testButler()
		}, w(r.value ? "正在检测…" : "测试连接与权限"), 9, dn)])) : e.tool === "sentinel" ? (i(), A(m, { key: 3 }, [
			o[23] ||= v("div", { class: "config-tool-head" }, [v("strong", null, "Sentinel 检查"), v("p", { class: "hint" }, "手动获取候选资源；不自动切换现用版本。")], -1),
			v("div", fn, [v("button", {
				type: "button",
				class: "btn",
				"data-config-action": "check-sentinel",
				disabled: r.value || !!n.value.snapshot?.running,
				onClick: o[3] ||= (t) => e.actions.checkSentinel()
			}, w(n.value.posting || n.value.snapshot?.running ? "检查中…" : "检查 Sentinel 更新"), 9, pn), v("button", {
				type: "button",
				class: "btn",
				disabled: r.value,
				onClick: o[4] ||= (t) => e.actions.refreshSentinel()
			}, "刷新状态", 8, mn)]),
			v("dl", hn, [
				v("div", null, [o[17] ||= v("dt", null, "当前内置版本", -1), v("dd", null, w(s(O.value.version, "读取后显示")), 1)]),
				v("div", null, [o[18] ||= v("dt", null, "发现版本", -1), v("dd", null, w(s(D.value.version, "尚未发现")), 1)]),
				v("div", null, [o[19] ||= v("dt", null, "上次检查时间", -1), v("dd", null, w(M.value), 1)]),
				v("div", null, [o[20] ||= v("dt", null, "版本比较", -1), v("dd", null, w(k.value), 1)]),
				v("div", null, [o[21] ||= v("dt", null, "generic 静态检查", -1), v("dd", null, w(j(D.value.generic_status)), 1)]),
				v("div", null, [o[22] ||= v("dt", null, "Proto2 静态检查", -1), v("dd", null, w(j(D.value.proto2_status)), 1)])
			])
		], 64)) : e.tool === "sub2api" ? (i(), A(m, { key: 4 }, [o[24] ||= v("div", { class: "config-tool-head" }, [v("strong", null, "Sub2API 同步与巡检"), v("p", { class: "hint" }, "使用已保存配置检查远端异常账号；巡检开关、间隔和冷却在「系统与维护 → 定时任务 → Sub2API 同步与异常巡检」维护，巡检范围在本页「巡检范围」维护。修复进度可在任务中心查看。")], -1), v("div", gn, [v("button", {
			type: "button",
			class: "btn",
			disabled: r.value,
			onClick: o[5] ||= (t) => e.actions.refreshSub2Api()
		}, "查看状态", 8, _n), v("button", {
			type: "button",
			class: "btn",
			"data-config-action": "check-sub2api",
			disabled: r.value,
			onClick: o[6] ||= (t) => e.actions.checkSub2Api()
		}, " 立即巡检 ", 8, vn)])], 64)) : e.tool === "c2a" ? (i(), A(m, { key: 5 }, [o[25] ||= v("div", { class: "config-tool-head" }, [v("strong", null, "C2A 同步与巡检"), v("p", { class: "hint" }, "立即巡检使用已保存的 C2A 配置；巡检开关、间隔和冷却在「系统与维护 → 定时任务 → C2A 异常巡检」维护。扫描和修复任务可在任务中心查看。")], -1), v("div", yn, [v("button", {
			type: "button",
			class: "btn",
			disabled: r.value,
			onClick: o[7] ||= (t) => e.actions.refreshC2a()
		}, "查看状态", 8, bn), v("button", {
			type: "button",
			class: "btn",
			"data-config-action": "check-c2a",
			disabled: r.value,
			onClick: o[8] ||= (t) => e.actions.checkC2a()
		}, " 立即巡检 ", 8, xn)])], 64)) : e.tool === "concurrency" ? (i(), A(m, { key: 6 }, [
			v("div", Sn, [o[26] ||= v("strong", null, "并发运行状态", -1), v("div", Cn, [v("button", {
				type: "button",
				class: "btn",
				disabled: r.value,
				onClick: o[9] ||= (t) => e.actions.refreshConcurrency()
			}, "刷新状态", 8, wn), v("button", {
				type: "button",
				class: "btn",
				disabled: r.value,
				onClick: o[10] ||= (t) => e.actions.refreshConcurrency({ details: !0 })
			}, " 查看附加限制 ", 8, Tn)])]),
			n.value.snapshot ? (i(), A("p", En, " 部署范围 " + w(s(a(n.value.snapshot.scope).label || n.value.snapshot.scope, "当前部署")) + " · 策略版本 " + w(s(n.value.snapshot.policy_revision)) + " · 观察时间 " + w(S(I)(n.value.snapshot.observed_at)), 1)) : p("", !0),
			o[27] ||= v("p", { class: "config-section-v2-subhelp" }, " 各类型上限是上限，不预留配额，合计可以超过全局。内部同步刷新 AT、查套餐与后处理归属自动巡检或注册父任务，复用父任务许可；独立子任务按实际动作重新排队。 ", -1),
			F.value.error ? (i(), A("div", Dn, [v("span", null, w(F.value.error), 1), v("button", {
				type: "button",
				class: "btn",
				disabled: F.value.loading,
				onClick: o[11] ||= (t) => e.actions.loadConcurrencyPreview()
			}, " 重试迁移预览 ", 8, On)])) : p("", !0),
			F.value.snapshot?.migration_required || n.value.snapshot?.migration_required ? (i(), A("div", kn, [
				v("p", null, "新策略需要完整保存。历史账号池上限：" + w(s(F.value.snapshot?.legacy_account_workers, "未记录")), 1),
				(i(!0), A(m, null, c(Array.isArray(F.value.snapshot?.notes) ? F.value.snapshot.notes : [], (e, t) => (i(), A("p", { key: t }, w(s(e, "")), 1))), 128)),
				v("div", An, [v("button", {
					type: "button",
					class: "btn",
					disabled: !F.value.snapshot,
					onClick: o[12] ||= (t) => e.actions.applyConcurrencyPreview()
				}, " 填入迁移建议 ", 8, jn)])
			])) : p("", !0),
			N.value.length ? (i(), A("ul", Mn, [(i(!0), A(m, null, c(N.value, (t) => (i(), A("li", { key: s(t.key) }, [v("div", null, [
				v("strong", null, w(s(t.label || t.key)), 1),
				v("span", Nn, " 占用 " + w(t.occupied ?? 0) + " / " + w(t.limit ?? "—") + " · 排队 " + w(t.queued ?? 0) + w(t.draining ? " · 等待现有任务结束" : ""), 1),
				Number(e.owner.readField(s(t.config_key))) > Number(a(n.value.snapshot?.global).limit) ? (i(), A("small", Pn, " 当前实际最多受全局 " + w(a(n.value.snapshot?.global).limit) + " 限制；保存后的类型值仍会保留。 ", 1)) : p("", !0),
				Array.isArray(t.blocked_by) && t.blocked_by.length ? (i(), A("small", Fn, w(t.blocked_by.map(ee).join("；")), 1)) : p("", !0)
			]), v("button", {
				type: "button",
				class: "btn",
				onClick: (n) => e.actions.locateConcurrencyTasks(s(t.config_key || t.key))
			}, " 定位任务 ", 8, In)]))), 128))])) : p("", !0),
			P.value.length ? (i(), A("ul", Ln, [(i(!0), A(m, null, c(P.value, (e, t) => (i(), A("li", { key: t }, w(e.label) + "：" + w(e.occupied) + " / " + w(e.limit), 1))), 128))])) : p("", !0),
			o[28] ||= v("details", { class: "config-concurrency-details-v2" }, [
				v("summary", null, "业务附加限制与计量说明"),
				v("p", { class: "hint" }, " 注册批次并发填写正整数，并与全局、类型限制同时生效。调试保留、停止清理和已预约执行仍计入占用。 "),
				v("p", { class: "hint" }, " 账号补全等待独立子任务时不重复占全局槽；HME 合并扫描按一个扫描 Run 计数；邮箱导入按实际远端交接调用计数。Sub2API 远端账号并发属性在服务集成中维护。 ")
			], -1)
		], 64)) : p("", !0)], 8, tn));
	}
}), [["__scopeId", "data-v-a0f0b030"]]);
// src/features/config/useConfigSettingsPresentation.ts
function zn(e) {
	let t = /* @__PURE__ */ new Set([
		"PROXY_POOL_SOURCE",
		"PROXY_POOL_DEFAULT_COUNTRY",
		"PROXY_POOL",
		...["PROXY_1024_", "PROXY_711_"].flatMap((e) => [
			"API_URL",
			"PROTOCOL",
			"SESSION_MINUTES"
		].map((t) => `${e}${t}`))
	]), n = C(() => e.fields.filter((e) => t.has(e.key))), r = C(() => e.fields.filter((e) => !t.has(e.key)));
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
		proxyPrimaryParts: C(() => a(n.value)),
		proxyAdvancedParts: C(() => a(r.value)),
		groupSections: C(() => {
			let t = e.current.domain === "代理与网络" && e.current.section === "高级兼容";
			return e.groups.map((e) => ({
				title: e.title,
				legacy: t,
				...a(e.fields, t)
			}));
		}),
		tool: C(() => e.current.domain === "RoxyBrowser" ? "roxy" : e.current.domain === "代理与网络" && e.current.section === "代理来源" && e.owner.readField("PROXY_POOL_SOURCE") !== "manual" ? "proxy" : e.current.domain === "邮箱 / OTP" && e.current.section === "Email Butler" ? "butler" : e.current.domain === "通用配置" ? "sentinel" : e.current.domain === "Sub2API" ? "sub2api" : e.current.domain === "C2A" ? "c2a" : e.current.domain === "并发控制" ? "concurrency" : null),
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
var Bn = ["data-config-section"], Vn = {
	key: 0,
	class: "config-vue-table-card"
}, Hn = { class: "config-vue-pool-rules" }, Un = {
	key: 0,
	class: "config-vue-subblock config-vue-subblock--switches"
}, Wn = { class: "config-vue-switch-grid" }, Gn = {
	key: 1,
	class: "config-vue-subblock config-vue-subblock--inputs"
}, Kn = { class: "config-vue-input-card" }, qn = ["open"], Jn = { class: "config-vue-advanced-body" }, Yn = {
	key: 0,
	class: "config-vue-subblock config-vue-subblock--switches"
}, Xn = { class: "config-vue-switch-grid" }, Zn = {
	key: 1,
	class: "config-vue-subblock config-vue-subblock--inputs"
}, Qn = { class: "config-vue-input-card" }, $n = { key: 0 }, er = {
	key: 1,
	class: "config-vue-subblock config-vue-subblock--switches"
}, tr = { class: "config-vue-switch-grid" }, nr = {
	key: 2,
	class: "config-vue-subblock config-vue-subblock--inputs"
}, rr = { class: "config-vue-input-card" }, ir = {
	key: 3,
	class: "hint config-vue-section-note"
}, ar = {
	key: 4,
	class: "hint config-vue-section-note"
}, or = /* @__PURE__ */ n({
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
		let { proxyAdvanced: t, proxyPrimaryParts: n, proxyAdvancedParts: r, groupSections: a, tool: o, poolRules: s } = zn(e);
		return (l, u) => (i(), A("section", {
			class: "config-vue-editor",
			"data-config-section": e.current.domain
		}, [
			e.current.domain === "代理与网络" && e.current.section === "任务用池" ? (i(), A("div", Vn, [v("table", Hn, [
				u[0] ||= v("caption", null, "任务用池规则", -1),
				u[1] ||= v("thead", null, [v("tr", null, [
					v("th", null, "任务"),
					v("th", null, "国家需求"),
					v("th", null, "领取规则")
				])], -1),
				v("tbody", null, [(i(!0), A(m, null, c(S(s), (e) => (i(), A("tr", { key: e[0] }, [(i(!0), A(m, null, c(e, (e) => (i(), A("td", { key: e }, w(e), 1))), 128))]))), 128))])
			])])) : p("", !0),
			e.current.domain === "代理与网络" && e.current.section === "代理来源" ? (i(), A(m, { key: 1 }, [
				S(n).switches.length ? (i(), A("div", Un, [v("div", Wn, [(i(!0), A(m, null, c(S(n).switches, (t) => (i(), _(W, {
					key: t.key,
					owner: e.owner,
					field: t,
					actions: e.actions
				}, null, 8, [
					"owner",
					"field",
					"actions"
				]))), 128))])])) : p("", !0),
				S(n).inputs.length ? (i(), A("div", Gn, [v("div", Kn, [(i(!0), A(m, null, c(S(n).inputs, (t) => (i(), _(W, {
					key: t.key,
					owner: e.owner,
					field: t,
					actions: e.actions
				}, null, 8, [
					"owner",
					"field",
					"actions"
				]))), 128))])])) : p("", !0),
				S(t).length ? (i(), A("details", {
					key: 2,
					class: "config-vue-source-advanced",
					open: e.isSearching
				}, [u[2] ||= v("summary", null, "高级提取与检测参数", -1), v("div", Jn, [S(r).switches.length ? (i(), A("div", Yn, [v("div", Xn, [(i(!0), A(m, null, c(S(r).switches, (t) => (i(), _(W, {
					key: t.key,
					owner: e.owner,
					field: t,
					actions: e.actions
				}, null, 8, [
					"owner",
					"field",
					"actions"
				]))), 128))])])) : p("", !0), S(r).inputs.length ? (i(), A("div", Zn, [v("div", Qn, [(i(!0), A(m, null, c(S(r).inputs, (t) => (i(), _(W, {
					key: t.key,
					owner: e.owner,
					field: t,
					actions: e.actions
				}, null, 8, [
					"owner",
					"field",
					"actions"
				]))), 128))])])) : p("", !0)])], 8, qn)) : p("", !0)
			], 64)) : (i(!0), A(m, { key: 2 }, c(S(a), (t) => (i(), A("div", {
				key: t.title,
				class: "config-vue-setting-group"
			}, [
				t.title ? (i(), A("h3", $n, w(t.title), 1)) : p("", !0),
				t.switches.length ? (i(), A("div", er, [v("div", tr, [(i(!0), A(m, null, c(t.switches, (n) => (i(), _(W, {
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
				]))), 128))])])) : p("", !0),
				t.inputs.length ? (i(), A("div", nr, [v("div", rr, [(i(!0), A(m, null, c(t.inputs, (n) => (i(), _(W, {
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
				]))), 128))])])) : p("", !0)
			]))), 128)),
			e.current.domain === "邮箱 / OTP" && e.current.section === "iCloud 隐藏邮箱" ? (i(), A("p", ir, " 隐藏邮箱的创建、状态与管理请在邮箱服务（Email Butler）中完成。本页只维护已导入与历史邮箱的固定收件连接。 ")) : p("", !0),
			e.current.domain === "注册调试" ? (i(), A("p", ar, " “调试模式”仍是单个注册批次的现场保留开关，本页只控制失败诊断、保留时长和抓包预算。 ")) : p("", !0),
			S(o) ? (i(), _(Rn, {
				key: S(o),
				owner: e.owner,
				actions: e.actions,
				tool: S(o),
				active: e.active
			}, null, 8, [
				"owner",
				"actions",
				"tool",
				"active"
			])) : p("", !0)
		], 8, Bn));
	}
});
// src/features/config/useConfigNavigation.ts
function sr(n) {
	let r = k(""), i = e({
		menu: "",
		domain: "",
		section: ""
	}), a = k(), o = {}, s = {}, c = C(() => !!r.value.trim()), l = C(() => Te(i.menu, n.owner.fields.value)), u = C(() => H(i.domain, n.owner.fields.value)), d = C(() => Me(n.owner, i, c.value)), f = C(() => Ne(i.domain, d.value));
	function p() {
		try {
			localStorage.setItem(z, i.domain || i.menu);
		} catch {}
	}
	function m() {
		t(() => {
			let e = a.value?.querySelector(".config-vue-content"), t = !!(e?.scrollTop || e?.scrollLeft || window.scrollY || window.scrollX || document.documentElement.scrollTop);
			e && (e.scrollTop = 0, e.scrollLeft = 0), t && window.scrollTo({
				top: 0,
				left: 0,
				behavior: "auto"
			});
		});
	}
	function h(e) {
		let t = U(e, n.owner.fields.value);
		L[e] && o[t.menu] && (t.domain = o[t.menu]), t.section = s[t.domain] || H(t.domain, n.owner.fields.value)[0] || "", Object.assign(i, t), p(), m();
	}
	function g(e) {
		i.domain = e, o[i.menu] = e, i.section = s[e] || H(e, n.owner.fields.value)[0] || "", p(), m();
	}
	function _(e) {
		i.section = e, s[i.domain] = e, m();
	}
	function v(e) {
		r.value = e;
		let t = je(e, n.owner.fields.value, i.menu);
		!t || i.menu === t.menu && i.domain === t.domain && i.section === t.section || (Object.assign(i, t), m());
	}
	async function y(e) {
		let o = n.owner.field(e);
		if (!o) return;
		r.value.trim() && !Ae(o, n.owner.fields.value).includes(r.value.trim().toLowerCase()) && (r.value = ""), Object.assign(i, ke(o, n.owner.fields.value)), p(), await t();
		let s = Array.from(a.value?.querySelectorAll("[data-config-setting]") || []).find((t) => t.dataset.configSetting === e);
		s?.querySelectorAll("details").forEach((e) => {
			e.open = !0;
		});
		let c = s?.closest("details");
		c && (c.open = !0);
		let l = s?.querySelector("input:not([type=hidden]),select,textarea,summary,button");
		l?.focus(), l?.scrollIntoView?.({ block: "nearest" });
	}
	function b() {
		let e = we(n.owner.fields.value);
		if (e.length) {
			if (!i.menu) {
				let t = "";
				try {
					t = localStorage.getItem("gpt_console_config_group") || "";
				} catch {}
				Object.assign(i, U(t || e[0], n.owner.fields.value));
			}
			e.includes(i.menu) || Object.assign(i, U(e[0], n.owner.fields.value)), l.value.includes(i.domain) || (i.domain = l.value[0] || i.menu), u.value.includes(i.section) || (i.section = u.value[0] || "");
		}
	}
	return {
		query: r,
		current: i,
		root: a,
		isSearching: c,
		domainNames: l,
		sections: u,
		fields: d,
		groups: f,
		selectMenu: h,
		selectDomain: g,
		selectSection: _,
		search: v,
		focusField: y,
		syncFields: b
	};
}
// src/features/config/ConfigPage.vue?vue&type=script&setup=true&lang.ts
var cr = {
	key: 0,
	class: "config-vue-banner",
	role: "status"
}, lr = {
	key: 1,
	class: "config-vue-banner config-vue-error",
	role: "status"
}, ur = {
	key: 2,
	class: "config-vue-error-summary",
	role: "alert",
	tabindex: "-1"
}, dr = ["onClick"], fr = { class: "config-vue-layout" }, pr = {
	key: 0,
	class: "config-vue-content"
}, mr = { class: "config-vue-content-header" }, hr = ["aria-label"], gr = [
	"data-config-domain-v2",
	"aria-pressed",
	"onClick"
], _r = ["aria-label"], vr = [
	"data-config-subsection",
	"aria-pressed",
	"onClick"
], yr = {
	key: 3,
	class: "config-vue-savebar"
}, br = {
	class: "config-vue-save-state",
	role: "status",
	"aria-live": "polite"
}, xr = { key: 0 }, Sr = { key: 1 }, Cr = { class: "config-vue-save-actions" }, wr = ["disabled"], Tr = ["disabled"], Er = /* @__PURE__ */ n({
	__name: "ConfigPage",
	props: {
		owner: {},
		actions: {},
		active: {
			type: Boolean,
			default: !0
		},
		notify: {}
	},
	setup(e, { expose: t }) {
		let n = e, { query: r, current: a, root: u, isSearching: f, domainNames: h, sections: g, fields: _, groups: y, selectMenu: x, selectDomain: T, selectSection: E, search: O, focusField: k, syncFields: j } = sr(n), M = C(() => Object.entries(n.owner.fieldErrors));
		function N() {
			n.owner.dirtyCount.value && window.confirm("确定撤销全部未保存的配置修改？") && n.owner.reset();
		}
		function P(e) {
			n.owner.dirtyCount.value && (e.preventDefault(), e.returnValue = "");
		}
		async function F() {
			let e = await n.owner.saveAll({ notify: n.notify });
			if (e.status === "validation-error") {
				let t = Object.keys(e.fields || {})[0];
				t && n.owner.navigateField(t);
			}
		}
		return o(() => n.owner.navigationTarget.value, (e) => {
			e && k(e.key);
		}), o(() => n.active, (e) => n.actions.setPageActive(e), { immediate: !0 }), b(() => {
			n.actions.setPageActive(!1), window.removeEventListener("beforeunload", P);
		}), o(() => n.owner.fields.value, j, { immediate: !0 }), l(() => {
			window.addEventListener("beforeunload", P), n.owner.initialize().catch(() => {});
		}), t({
			open: x,
			focusField: k
		}), (t, n) => (i(), A("div", {
			ref_key: "root",
			ref: u,
			class: "config-vue-page"
		}, [
			e.owner.loading.value ? (i(), A("p", cr, "正在读取配置…")) : p("", !0),
			e.owner.refreshError.value ? (i(), A("p", lr, [v("span", null, w(e.owner.refreshError.value), 1), v("button", {
				type: "button",
				onClick: n[0] ||= (t) => e.owner.refresh({ force: !0 })
			}, "重新读取配置")])) : p("", !0),
			M.value.length ? (i(), A("div", ur, [v("strong", null, "请检查 " + w(M.value.length) + " 项配置，草稿已保留", 1), v("ul", null, [(i(!0), A(m, null, c(M.value, ([t, n]) => (i(), A("li", { key: t }, [v("button", {
				type: "button",
				onClick: (n) => e.owner.navigateField(t)
			}, w(e.owner.field(t)?.label || t) + "：" + w(n), 9, dr)]))), 128))])])) : p("", !0),
			v("div", fr, [d(We, {
				owner: e.owner,
				active: S(a).menu,
				query: S(r),
				onSelect: S(x),
				onSearch: S(O)
			}, null, 8, [
				"owner",
				"active",
				"query",
				"onSelect",
				"onSearch"
			]), S(a).domain ? (i(), A("div", pr, [v("header", mr, [
				v("h2", null, w(S(h).length > 1 ? S(a).menu : S(a).domain === "注册与账号" ? "查询套餐" : S(a).domain), 1),
				s(v("div", {
					class: "config-vue-tabs config-vue-domains",
					role: "group",
					"aria-label": `${S(a).menu}配置领域`
				}, [(i(!0), A(m, null, c(S(h), (e) => (i(), A("button", {
					key: e,
					type: "button",
					"data-config-domain-v2": e,
					"aria-pressed": S(a).domain === e,
					onClick: (t) => S(T)(e)
				}, w(e === "注册与账号" ? "查询套餐" : e), 9, gr))), 128))], 8, hr), [[D, S(h).length > 1]]),
				S(g).length ? (i(), A("div", {
					key: 0,
					class: "config-vue-tabs config-vue-subsections",
					role: "group",
					"aria-label": `${S(a).domain}配置分类`
				}, [(i(!0), A(m, null, c(S(g), (e) => (i(), A("button", {
					key: e,
					type: "button",
					"data-config-subsection": e,
					"aria-pressed": S(a).section === e,
					onClick: (t) => S(E)(e)
				}, w(e), 9, vr))), 128))], 8, _r)) : p("", !0)
			]), d(or, {
				owner: e.owner,
				actions: e.actions,
				active: e.active,
				current: S(a),
				fields: S(_),
				groups: S(y),
				"is-searching": S(f)
			}, null, 8, [
				"owner",
				"actions",
				"active",
				"current",
				"fields",
				"groups",
				"is-searching"
			])])) : p("", !0)]),
			e.owner.dirtyCount.value > 0 || e.owner.saving.value ? (i(), A("div", yr, [v("div", br, [v("strong", null, w(M.value.length ? "请检查标记的配置项" : e.owner.saving.value ? "正在保存配置…" : `${e.owner.dirtyCount.value} 项待保存`), 1), M.value.length ? (i(), A("span", xr, "请修正标红项后重新保存")) : e.owner.dirtyCount.value ? (i(), A("span", Sr, "草稿仅保留在当前页面，点击右侧按钮保存全部修改")) : p("", !0)]), v("div", Cr, [v("button", {
				type: "button",
				disabled: !e.owner.dirtyCount.value || e.owner.saving.value,
				onClick: N
			}, "撤销修改", 8, wr), v("button", {
				type: "button",
				class: "primary",
				disabled: !e.owner.dirtyCount.value || e.owner.saving.value,
				onClick: F
			}, w(e.owner.saving.value ? "正在保存…" : "保存全部配置"), 9, Tr)])])) : p("", !0)
		], 512));
	}
}), G = class extends Error {
	status;
	code;
	fields;
	constructor(e, t, n = "", r = {}) {
		super(e), this.status = t, this.code = n, this.fields = r, this.name = "ConfigApiError";
	}
}, K = (e) => e && typeof e == "object" && !Array.isArray(e) ? e : {}, q = (e) => JSON.parse(JSON.stringify(e));
function Dr(e) {
	if (!Array.isArray(e)) throw new G("配置字段响应格式无效", 0, "config_schema_invalid");
	let t = /* @__PURE__ */ new Set();
	return e.map((e) => {
		let n = K(e);
		if (typeof n.key != "string" || !n.key || typeof n.type != "string" || t.has(n.key)) throw new G("配置字段响应格式无效", 0, "config_schema_invalid");
		t.add(n.key);
		let r = q({
			...n,
			group: String(n.group || "其他"),
			label: String(n.label || n.key)
		});
		return r.secret && (r.value = "", "configured_value" in r && (r.configured_value = ""), "published_effective_value" in r && (r.published_effective_value = ""), delete r.default), r;
	});
}
function Or(e = fetch) {
	let t = 0, n = null, r = null;
	async function i(t, n) {
		let r = await e(t, {
			credentials: "same-origin",
			...n
		});
		if (!(r.headers.get("content-type") || "").includes("application/json")) throw new G(r.status === 401 || r.redirected ? "登录已失效，请重新登录后刷新。" : "配置接口返回了非 JSON 响应", r.status);
		let i;
		try {
			i = await r.json();
		} catch {
			throw new G("配置接口返回了无效 JSON", r.status);
		}
		let a = K(i);
		if (!r.ok || a.ok === !1) {
			let e = K(a.error), t = {};
			for (let [n, r] of Object.entries(K(a.fields || e.fields))) typeof r == "string" && (t[n] = r);
			throw new G(typeof a.error == "string" ? a.error : String(e.message || a.message || `请求失败（HTTP ${r.status}）`), r.status, String(e.code || a.code || a.error_code || ""), t);
		}
		return i;
	}
	function a() {
		t++, n = null, r = null;
	}
	return {
		async getSchema(e = {}) {
			if (e.signal?.aborted) throw new DOMException("读取已取消", "AbortError");
			if (r?.generation === t) return q(await r.promise);
			if (!e.force && n && Date.now() - n.at < 3e4) return q(n.fields);
			let a = t, o = i("/api/config", { signal: e.signal }).then((e) => {
				let r = Dr(e);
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
				return q(await o);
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
			if (!t || typeof t != "object" || Array.isArray(t) || !Array.isArray(K(t).updated) || !K(t).updated.every((e) => typeof e == "string")) throw new G("配置保存响应格式无效", 0, "config_save_response_invalid");
			return a(), t;
		},
		invalidate: a
	};
}
// src/features/config/configState.ts
function kr(e, t) {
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
function Ar(e, t) {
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
// src/features/config/useConfigDraft.ts
function jr(e) {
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
var J = (e) => e === void 0 ? e : JSON.parse(JSON.stringify(e)), Mr = (e, t) => JSON.stringify(e) === JSON.stringify(t);
function Nr(t) {
	let n = y(Dr(t.initialFields || [])), r = e({}), i = e({}), a = k(!1), o = k(!1), s = k(""), c = k(""), l = k(null), u = k(null), d = /* @__PURE__ */ new Map(), f = /* @__PURE__ */ new Set(), p = /* @__PURE__ */ new Set(), m = !1, h = 0, _ = 0, v = null, b = /* @__PURE__ */ new Set(), x = C(() => new Map(n.value.map((e) => [e.key, e]))), S = C(() => Object.keys(r)), w = C(() => S.value.length), T = (e) => x.value.get(e), E = (e) => {
		let t = (d.get(e) || 0) + 1;
		return d.set(e, t), t;
	};
	function D(e, t = "effective") {
		return J(t === "effective" && r[e] ? r[e].value : T(e)?.value);
	}
	function O(e) {
		let t = T(e);
		if (!t) throw Error(`未知配置字段：${e}`);
		return t;
	}
	function A(e) {
		return J(r[e]?.secret || { mode: "retain" });
	}
	function j(e, t) {
		if (m) return;
		let n = O(e);
		if (!n.secret) throw Error(`字段不是密钥：${e}`);
		let a = E(e);
		if (n.group !== "并发控制" && Object.keys(i).forEach((e) => delete i[e]), delete i[e], t.mode === "retain") {
			delete r[e];
			return;
		}
		let o = t.mode === "clear" ? n.type === "list_str_multiline" ? [] : "" : J(t.value);
		r[e] = {
			value: o,
			generation: a,
			secret: J(t)
		};
	}
	function M(e, t, n = {}) {
		if (m) return;
		let a = O(e);
		if (a.group !== "并发控制" && Object.keys(i).forEach((e) => delete i[e]), a.secret) {
			j(e, t === null || typeof t == "string" && t.trim() === "" || Array.isArray(t) && !t.length ? { mode: "retain" } : {
				mode: "set",
				value: J(t)
			});
			return;
		}
		let o = E(e);
		delete i[e];
		let s = !!n.force || !!r[e]?.forced;
		!s && !b.has(e) && Mr(t, a.value) ? delete r[e] : r[e] = {
			value: J(t),
			generation: o,
			forced: s
		};
	}
	function N(e, t) {
		if (m) return;
		O(e);
		let n;
		n = e === "PROXY_POOL_WAIT_TIMEOUT" ? t.mode === "timed" ? t.raw.trim() === "" ? null : Number(t.raw) : 0 : e === "SMS_MAX_PRICE" ? t.mode === "limited" ? t.raw : "" : t.raw;
		let a = E(e);
		O(e).group !== "并发控制" && Object.keys(i).forEach((e) => delete i[e]), delete i[e], r[e] = {
			value: n,
			generation: a,
			composite: J(t)
		};
	}
	function P(e = S.value) {
		for (let t of e) E(t), delete r[t], delete i[t];
		s.value = "";
	}
	function F(e) {
		u.value = {
			key: e,
			generation: ++_
		}, t.onNavigateField?.(e);
	}
	async function I(e = {}) {
		if (m) return;
		let r = ++h, i = new AbortController();
		p.add(i), a.value = !0;
		try {
			let a = await t.api.getSchema({
				...e,
				signal: i.signal
			});
			if (m || r !== h || i.signal.aborted) return;
			n.value = Dr(a), c.value = "";
		} catch (e) {
			if (!m && r === h && !i.signal.aborted) throw c.value = "配置读取失败，当前草稿已保留", e;
		} finally {
			p.delete(i), r === h && (a.value = !1);
		}
	}
	async function te() {
		if (!(m || n.value.length)) return v ||= I().finally(() => {
			v = null;
		}), v;
	}
	function ne(e) {
		let i = {
			...Ar(e, n.value),
			...t.validate?.(e, n.value)
		};
		for (let t of Object.keys(e)) {
			let e = r[t]?.composite;
			e && (t === "PROXY_POOL_WAIT_TIMEOUT" && e.mode === "timed" && (!e.raw.trim() || !Number.isFinite(Number(e.raw)) || Number(e.raw) <= 0) && (i[t] = "请填写限时等待秒数，或切换为持续等待"), t === "SMS_MAX_PRICE" && e.mode === "limited" && (!e.raw.trim() || !Number.isFinite(Number(e.raw)) || Number(e.raw) < 0) && (i[t] = "请填写短信价格上限，或切换为不设上限"));
		}
		return i;
	}
	function re(e) {
		Object.assign(i, e);
		let t = Object.keys(e)[0];
		t && F(t);
	}
	async function ie(e, a = {}) {
		if (m) return { status: "disposed" };
		if (o.value) return { status: "busy" };
		let c = /* @__PURE__ */ new Map(), u = {};
		for (let t of e) r[t] && (c.set(t, J(r[t])), u[t] = J(r[t].value));
		if (!c.size) return { status: "noop" };
		let p = ne(u);
		if (Object.keys(p).length) return re(p), {
			status: "validation-error",
			fields: p
		};
		o.value = !0, s.value = "", b = new Set(c.keys());
		let g = (e, n) => {
			a.notify !== !1 && ee(e, { tone: n }, a.notify ?? t.notify);
		};
		try {
			let e = await t.api.save(u);
			if (m) return { status: "disposed" };
			h++;
			let a = kr(e, [...c.keys()]), o = new Set(a.savedKeys);
			n.value = n.value.map((e) => {
				let t = c.get(e.key);
				return !t || !o.has(e.key) ? e : e.secret ? {
					...e,
					value: "",
					configured: t.secret?.mode !== "clear",
					configured_value: "",
					published_effective_value: ""
				} : {
					...e,
					value: J(t.value),
					configured_value: J(t.value)
				};
			});
			for (let [e, t] of c) o.has(e) && d.get(e) === t.generation && (delete r[e], delete i[e]);
			t.api.invalidate(), l.value = a;
			try {
				await I({ force: !0 });
			} catch {
				a.refreshFailed = !0, l.value = { ...a };
			}
			if (!m) {
				let e = jr(a);
				g(e.message, e.tone);
				let t = {
					keys: a.savedKeys,
					receipt: J(a),
					fields: J(n.value)
				};
				for (let e of f) try {
					e(t);
				} catch {}
			}
			return {
				status: "saved",
				receipt: J(a)
			};
		} catch (e) {
			if (m) return { status: "disposed" };
			let t = e instanceof G ? e.fields : {};
			if (Object.keys(t).length) {
				let e = Object.fromEntries(Object.entries(t).filter(([e]) => {
					let t = c.get(e);
					return !t || d.get(e) === t.generation;
				}));
				return re(e), {
					status: "validation-error",
					fields: J(e)
				};
			}
			let n = e instanceof G ? e.message : "配置保存失败，草稿已保留";
			return s.value = n, g(n, "error"), { status: "error" };
		} finally {
			o.value = !1, b = /* @__PURE__ */ new Set();
		}
	}
	async function L(e) {
		if (m) return { status: "disposed" };
		if (o.value) return { status: "busy" };
		if (Array.isArray(e)) return ie(e, { notify: !1 });
		for (let [t, n] of Object.entries(e)) M(t, n, { force: !0 });
		return ie(Object.keys(e), { notify: !1 });
	}
	function R() {
		m = !0, h++;
		for (let e of p) e.abort();
		p.clear(), f.clear();
		for (let e of Object.keys(r)) delete r[e];
		a.value = !1;
	}
	return {
		fields: n,
		dirtyKeys: S,
		dirtyCount: w,
		fieldErrors: g(i),
		loading: a,
		saving: o,
		error: s,
		refreshError: c,
		receipt: l,
		navigationTarget: u,
		field: T,
		readField: D,
		isDirty: (e) => !!r[e],
		secretDraft: A,
		readComposite: (e) => J(r[e]?.composite),
		setField: M,
		setSecret: j,
		clearSecret: (e) => j(e, { mode: "clear" }),
		setComposite: N,
		reset: P,
		initialize: te,
		refresh: I,
		saveAll: (e) => ie(S.value, e),
		saveSubset: L,
		navigateField: F,
		subscribeSaved(e) {
			return f.add(e), () => f.delete(e);
		},
		dispose: R
	};
}
// src/features/config/configActions.ts
var Pr = [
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
], Fr = /* @__PURE__ */ new Set([
	"sentinel",
	"sub2api",
	"c2a",
	"proxy"
]), Ir = {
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
function Y(e) {
	return e && typeof e == "object" && !Array.isArray(e) ? e : {};
}
function X(e, t = "") {
	return typeof e == "string" || typeof e == "number" ? String(e).slice(0, 1e3) : t;
}
function Z(e) {
	return typeof e == "string" ? e.trim() : "";
}
function Q(e) {
	return Array.isArray(e) ? e : [];
}
function Lr(e) {
	return Number.isSafeInteger(e) && Number(e) >= 0;
}
function Rr() {
	throw { code: "invalid_response" };
}
function $(e) {
	return {
		method: "POST",
		headers: { "Content-Type": "application/json" },
		body: JSON.stringify(e)
	};
}
function zr(e) {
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
	}[X(Y(e).code || Y(e).error_code).toLowerCase()] || "从浏览器获取失败，请检查 Chrome 登录状态后重试。";
}
function Br(t, n = {}) {
	let r = n.request || ((e, t) => te(e, t, ie)), i = e(Object.fromEntries(Pr.map((e) => [e, {
		loading: !1,
		posting: !1,
		text: "",
		error: "",
		snapshot: null,
		receipt: null
	}]))), a = Object.fromEntries(Pr.map((e) => [e, 0])), s = /* @__PURE__ */ new Map(), c = /* @__PURE__ */ new Map(), l = {
		sentinel: !1,
		concurrency: !1
	}, u = /* @__PURE__ */ new Map(), d = !0, f = !0, p = !1, m = !1, h = [], g = (e, n = "") => t.readField(e) ?? n;
	function _(e) {
		let n = t.secretDraft(e);
		return n.mode === "set" ? Z(n.value) : n.mode === "clear" ? "" : Z(g(e));
	}
	function v(e) {
		let t = u.get(e);
		t !== void 0 && clearTimeout(t), u.delete(e);
	}
	function y(e, t = !1) {
		a[e]++;
		let n = s.get(e);
		n?.posting || n?.controller?.abort(), i[e].loading = !1, i[e].posting = !1, i[e].error = "", i[e].text = "", t || (i[e].snapshot = null, i[e].receipt = null);
	}
	for (let [e, n] of Object.entries(Ir)) h.push(o(() => n.map((e) => [
		t.readField(e),
		t.isDirty(e),
		t.secretDraft(e)
	]), () => y(e), {
		deep: !0,
		flush: "sync"
	}));
	h.push(o(() => [t.readField("SALES_LIANDONG_TOKEN"), t.secretDraft("SALES_LIANDONG_TOKEN")], () => {
		m || y("liandongBrowserToken");
	}, {
		deep: !0,
		flush: "sync"
	})), h.push(o(() => t.saving.value, (e) => {
		e && y("liandongBrowserToken");
	}, { flush: "sync" })), h.push(t.subscribeSaved((e) => {
		for (let [t, n] of Object.entries(Ir)) n.some((t) => e.keys.includes(t)) && y(t);
		e.keys.some((e) => [
			"SUB2API_API_BASE",
			"SUB2API_API_KEY",
			"SUB2API_API_TIMEOUT"
		].includes(e)) && y("sub2apiGroups"), e.keys.some((e) => e.startsWith("C2A_API_") || e.startsWith("C2A_MONITOR_")) && y("c2a"), e.keys.some((e) => t.field(e)?.group === "并发控制") && y("concurrencyPreview"), e.keys.includes("SALES_LIANDONG_TOKEN") && y("liandongBrowserToken");
	}));
	function b(e) {
		if (e.accepted !== !0) return null;
		let t = {
			accepted: !0,
			task_id: ne(e.task_id)
		};
		return e.run_id != null && (t.run_id = re(e.run_id)), t;
	}
	function x(e, t) {
		!p && e && ee(e, t ? { tone: t } : void 0, n.notify);
	}
	function S(e) {
		v(e), !p && d && f && l[e] && !i[e].loading && !i[e].posting && (e !== "sentinel" || i.sentinel.snapshot?.running && !i.sentinel.error) && u.set(e, setTimeout(() => {
			u.delete(e), e === "sentinel" ? M({ silent: !0 }) : z({ silent: !0 });
		}, e === "sentinel" ? 1500 : 3e3));
	}
	function w(e, t, n, o) {
		if (p) return Promise.resolve();
		let l = o.posting && Fr.has(e), u = l ? c.get(e) : void 0;
		if (u) return u;
		let d = s.get(e);
		if (d?.generation === a[e] || d?.posting && l) return d.promise;
		let f = ++a[e], m = o.posting ? void 0 : new AbortController();
		i[e].loading = !o.posting, i[e].posting = !!o.posting, i[e].error = "", (e === "sentinel" || e === "concurrency") && v(e);
		let h = () => !p && a[e] === f, g = (async () => {
			try {
				if (d && await d.promise, !h()) return;
				let a = Y(await Promise.resolve().then(() => r(t, {
					...n,
					...m ? { signal: m.signal } : {}
				})));
				if (a.ok === !1) throw a;
				let s = o.label ? b(a) : null;
				if (!h()) return;
				i[e].receipt = s;
				let c = o.apply(a, s);
				!o.silent && h() && (i[e].error ? o.inlineError || x(i[e].error, "error") : i[e].text && x(i[e].text, c || "success"));
			} catch (t) {
				if (!h()) return;
				i[e].error = o.error?.(t) || "请求未完成，请稍后重试。", i[e].text = i[e].error, !o.silent && !o.inlineError && x(i[e].error, "error");
			} finally {
				l && c.delete(e), s.get(e)?.generation === f && s.delete(e), h() && (i[e].loading = !1, i[e].posting = !1, (e === "sentinel" || e === "concurrency") && S(e));
			}
		})();
		return s.set(e, {
			generation: f,
			promise: g,
			controller: m,
			posting: !!o.posting
		}), l && c.set(e, g), g;
	}
	function T(e, t) {
		return i[e].text = t, i[e].error = "", x(t, "warning"), Promise.resolve();
	}
	function E() {
		return w("roxy", "/api/roxy/workspaces", { method: "GET" }, {
			apply: (e) => {
				let t = Q(e.items).map((e) => {
					let t = Y(e);
					return {
						id: X(t.id),
						projectId: X(t.projectId),
						label: X(t.label) || `${X(t.name)} (${X(t.id)})`
					};
				}).filter((e) => e.id);
				return t.length || Rr(), i.roxy.snapshot = { items: t }, i.roxy.text = `已获取 ${t.length} 个团队/项目`, "success";
			},
			error: () => "获取团队/项目失败，请检查已保存的 Roxy 连接配置后重试。"
		});
	}
	async function D(e, n) {
		if (!(p || !e || i.roxy.posting || i.roxy.loading)) {
			i.roxy.posting = !0;
			try {
				let r = await t.saveSubset({
					ROXY_WORKSPACE_ID: e,
					ROXY_PROJECT_ID: n
				});
				if (p) return r;
				let a = r.status === "saved" ? "Roxy 团队/项目已保存。" : r.status === "busy" ? "配置正在保存，请稍后重试。" : "保存未完成，请检查配置反馈。";
				return i.roxy.text = a, x(a, r.status === "saved" ? "success" : r.status === "busy" ? "warning" : "error"), r;
			} catch {
				p || (i.roxy.error = "保存未完成，请稍后重试。", x(i.roxy.error, "error"));
			} finally {
				p || (i.roxy.posting = !1);
			}
		}
	}
	function O() {
		let e = X(g("PROXY_POOL_SOURCE")), t = e === "1024proxy" ? "PROXY_1024_" : e === "711proxy" ? "PROXY_711_" : "";
		return t ? w("proxy", "/api/proxy-provider/test", $({
			provider: e,
			api_url: g(`${t}API_URL`),
			region: g("PROXY_POOL_DEFAULT_COUNTRY", "JP"),
			protocol: g(`${t}PROTOCOL`, "http"),
			session_minutes: g(`${t}SESSION_MINUTES`, 30),
			...e === "1024proxy" ? { validate: g("PROXY_1024_VALIDATE", !0) } : {}
		}), {
			posting: !0,
			label: "代理提取测试",
			apply: (t, n) => {
				if (n) return i.proxy.text = `测试已入队 · 任务 #${n.task_id}`, "success";
				let r = Y(t.lease), a = X(r.endpoint, "—").replace(/\/\/[^/]*@/, "//").replace(/^[^/]*@/, "");
				return i.proxy.snapshot = {
					provider: X(r.provider, e),
					endpoint: a,
					exit_ip: X(r.exit_ip, "—"),
					region: X(r.region, "—"),
					expires_at: X(r.expires_at, "—")
				}, i.proxy.text = `测试成功 · ${X(r.provider, e)} · ${a} · 出口 ${X(r.exit_ip, "—")} · ${X(r.region, "—")} · 有效至 ${X(r.expires_at, "—")}`, "success";
			},
			error: () => "代理提取测试失败，请检查供应商配置后重试。"
		}) : T("proxy", "请选择支持提取测试的代理供应商。");
	}
	function k() {
		return w("butler", "/api/email-butler/test-connection", $({
			api_base: Z(g("EMAIL_BUTLER_API_BASE")),
			api_key: _("EMAIL_BUTLER_API_KEY")
		}), {
			posting: !0,
			apply: (e) => {
				let t = Q(e.missing_permissions).map((e) => X(e)).filter(Boolean);
				i.butler.snapshot = {
					name: X(e.name, "Email Butler"),
					consumer: X(e.consumer),
					service: X(e.service),
					missing_permissions: t
				};
				let n = [X(e.consumer), X(e.service)].filter(Boolean).join(" / ") || "未绑定策略";
				return i.butler.text = t.length ? `连接成功，权限尚未齐全：${t.join("、")}。请在 Butler 为原客户端补充权限。` : `连接成功：${X(e.name, "Email Butler")} · ${n}`, t.length ? "warning" : "success";
			},
			error: () => "Email Butler 连接失败，请检查地址和客户端权限后重试。"
		});
	}
	function A() {
		return w("liandongBrowserToken", "/api/sales/browser-token", $({}), {
			posting: !0,
			inlineError: !0,
			apply: (e) => {
				let n = Z(e.token), r = Z(e.merchant_id);
				e.ok === !0 && n && r || Rr(), m = !0;
				try {
					t.setSecret("SALES_LIANDONG_TOKEN", {
						mode: "set",
						value: n
					});
				} finally {
					m = !1;
				}
				return i.liandongBrowserToken.snapshot = {
					merchant_id: r,
					...e.shop_name ? { shop_name: X(e.shop_name) } : {}
				}, i.liandongBrowserToken.text = "已从 Chrome 获取并校验，请保存配置后检查连接。", "success";
			},
			error: zr
		});
	}
	function j(e, t = !1) {
		return e && i.sentinel.snapshot?.running ? Promise.resolve() : w("sentinel", e ? "/api/maintenance/sentinel/check" : "/api/maintenance/sentinel", e ? $({}) : { method: "GET" }, {
			posting: e,
			label: e ? "Sentinel 检查" : void 0,
			silent: t,
			apply: (e, t) => {
				let n = i.sentinel.snapshot;
				return i.sentinel.snapshot = {
					...e,
					candidate: e.candidate || n?.candidate || null,
					comparison: !e.candidate && n?.candidate ? n.comparison : e.comparison
				}, i.sentinel.text = t ? `检查已入队 · 任务 #${t.task_id}` : e.running ? "正在检查 Sentinel 更新…" : "已读取 Sentinel 检查状态。", !e.running && (["failed", "corrupt"].includes(X(e.last_status)) || e.error_code) ? (i.sentinel.error = e.last_status === "corrupt" ? "候选资源不可用，请重试。" : "检查失败，请重试。", "error") : t ? "success" : e.running ? "info" : "success";
			},
			error: () => e ? "检查请求未完成，请重试。" : "状态读取失败，请重试。"
		});
	}
	function M(e = {}) {
		return j(!1, !!e.silent);
	}
	function N() {
		return j(!0, !1);
	}
	function P(e) {
		return w("sub2api", e ? "/api/sub2api/automation/check" : "/api/sub2api/automation", e ? $({}) : { method: "GET" }, {
			posting: e,
			label: e ? "Sub2API 异常扫描" : void 0,
			apply: (t, n) => {
				if (i.sub2api.snapshot = t, n) return i.sub2api.text = `异常扫描已入队 · 任务 #${n.task_id}，最终结果在任务回执中更新。`, "success";
				if (e) {
					let e = Y(t.result), n = {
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
					}, r = Object.entries(Y(e.reasons)).filter(([, e]) => Lr(e)).map(([e, t]) => `${n[e] || "其他原因"} ${t}`).join("，");
					return i.sub2api.text = `本轮检查 ${e.remote_errors ?? 0} 条异常记录，已调度同步 ${e.sync_queued ?? 0}、刷新 ${e.refresh_queued ?? 0}、重授权 ${e.reauth_queued ?? 0}。${r ? `处理说明：${r}。` : ""}`, "success";
				}
				{
					let e = Y(t.sync), n = Y(t.monitor), r = Y(e.counts), a = Q(n.group_ids).map((e) => X(e)).filter(Boolean), o = a.length ? `分组 ID ${a.join("、")}` : "全部分组";
					return i.sub2api.text = `自动补传${e.enabled ? "已开启" : "已关闭"}；异常巡检${n.enabled ? "已开启" : "已关闭"}；巡检范围：${o}。待同步 ${r.pending ?? 0}，排队 ${r.queued ?? 0}，执行 ${r.running ?? 0}。`, "info";
				}
			},
			error: () => "Sub2API 状态或巡检请求未完成，请稍后重试。"
		});
	}
	function F() {
		return w("sub2apiGroups", "/api/sub2api/groups", { method: "GET" }, {
			apply: (e) => {
				if (e.ok !== !0 || !Array.isArray(e.groups) || e.groups.some((e) => {
					let t = Y(e);
					return !Number.isSafeInteger(t.id) || Number(t.id) <= 0 || typeof t.name != "string";
				})) throw Error("分组响应格式无效，请重试");
				let t = [...new Map(e.groups.map((e) => {
					let t = Y(e);
					return [t.id, t];
				})).values()];
				return i.sub2apiGroups.snapshot = { options: t.map((e) => ({
					value: String(e.id),
					label: `${e.name}（ID ${e.id}）`
				})) }, i.sub2apiGroups.text = `已查询 ${t.length} 个分组`, "success";
			},
			error: (e) => {
				let t = e instanceof Error ? e.message : X(Y(e).error);
				return t === "分组响应格式无效，请重试" ? t : `查询分组失败：${t || "请检查已保存的连接配置后重试"}`;
			}
		});
	}
	function I() {
		return P(!1);
	}
	function L() {
		return P(!0);
	}
	function R() {
		return w("c2a", "/api/c2a/automation", { method: "GET" }, {
			apply: (e) => {
				let t = Y(e.monitor);
				typeof t.enabled != "boolean" && Rr(), i.c2a.snapshot = t;
				let n = `自动巡检${t.enabled ? "已开启" : "已关闭"}`;
				if (t.error_code === "c2a_config_invalid") return i.c2a.text = `${n}。请检查并保存 C2A 连接配置。`, "warning";
				if (!t.state_available) return i.c2a.text = `${n}。修复状态暂不可用，请稍后重试。`, "warning";
				let r = Y(t.repair_stages), a = (e) => Lr(r[e]) ? r[e] : 0;
				return i.c2a.text = `${n}。待提交刷新 ${a("refresh_pending")}，等待刷新 ${a("refresh_wait")}，刷新冷却 ${a("refresh_retry")}，刷新失败已跳过 ${a("refresh_exhausted")}，同步待完成 ${a("sync_wait")}，已结束 ${a("done")}，已取消 ${a("cancelled")}。`, "info";
			},
			error: () => "暂时无法读取 C2A 巡检状态，请稍后重试。"
		});
	}
	function ae() {
		return w("c2a", "/api/c2a/automation/check", $({}), {
			posting: !0,
			label: "C2A 异常巡检",
			apply: (e, t) => (t || Rr(), i.c2a.text = `C2A 异常巡检已入队 · 任务 #${t.task_id}。扫描结果在任务回执中更新。`, "success"),
			error: (e) => Y(e).code === "c2a_config_invalid" || Y(e).error_code === "c2a_config_invalid" ? "C2A 连接配置无效，请检查并保存 API 基址和管理员 Key。" : "C2A 巡检暂时无法入队，请稍后重试。"
		});
	}
	function oe(e = {}) {
		return w("concurrencyPreview", "/api/config/concurrency-preview", { method: "GET" }, {
			silent: !!e.silent,
			inlineError: !0,
			apply: (t) => (i.concurrencyPreview.snapshot = t, e.silent || (i.concurrencyPreview.text = "迁移预览已刷新"), "success"),
			error: () => "迁移预览暂不可用，请刷新重试。"
		});
	}
	async function z(e = {}) {
		let t = i.concurrencyPreview.snapshot ? Promise.resolve() : oe({ silent: !0 });
		await Promise.all([t, w("concurrency", `/api/operations/concurrency${e.details ? "?details=1" : ""}`, { method: "GET" }, {
			silent: !!e.silent,
			apply: (e) => {
				i.concurrency.snapshot = e;
				let t = Y(e.global);
				return i.concurrency.text = `当前占用 ${t.occupied ?? 0} / ${t.limit ?? "—"}${t.draining ? "，等待现有任务结束" : ""}；预约 ${t.reserved ?? 0} · 执行 ${t.executing ?? 0} · 清理 ${t.cleaning ?? 0} · 调试保留 ${t.debug_hold ?? 0}；排队 ${e.queued ?? 0}`, "info";
			},
			error: () => "状态读取失败，请重试；显示的数据为上次观察结果。"
		})]);
	}
	function se() {
		if (p) return [];
		let e = [];
		for (let [n, r] of Object.entries(Y(i.concurrencyPreview.snapshot?.proposed_values))) {
			let i = t.field(n);
			!i || i.group !== "并发控制" || i.type !== "int" || t.isDirty(n) || !Lr(r) || Number(r) <= 0 || (t.setField(n, Number(r), { force: !0 }), e.push(n));
		}
		let n = e.length ? "迁移建议已填入草稿；核对全局和各类型上限后点击保存。" : "没有可填入的迁移建议，或相关字段已有未保存修改。";
		return i.concurrencyPreview.text = n, x(n, e.length ? "success" : "warning"), e;
	}
	function ce(e) {
		if (p) return;
		if (e.startsWith("REGISTRATION_")) {
			n.onNavigateTasks?.({ registration: !0 });
			return;
		}
		let t = Q(i.concurrency.snapshot?.types).map(Y).find((t) => t.config_key === e || t.key === e), r = t ? Q(t.task_types).length ? Q(t.task_types).map((e) => X(e)) : [X(t.key)] : [];
		n.onNavigateTasks?.({ types: [...new Set(r.filter(Boolean))] });
	}
	function le(e, t) {
		p || l[e] === t || (l[e] = t, t ? d && f && (e === "sentinel" ? M({ silent: !0 }) : z({ silent: !0 })) : (v(e), y(e, !0), e === "concurrency" && y("concurrencyPreview", !0)));
	}
	function ue(e) {
		if (!(p || d === e)) {
			d = e;
			for (let t of ["sentinel", "concurrency"]) v(t), e ? f && l[t] && (t === "sentinel" ? M({ silent: !0 }) : z({ silent: !0 })) : (y(t, !0), t === "concurrency" && y("concurrencyPreview", !0));
		}
	}
	function de(e) {
		if (!(p || f === e)) {
			if (f = e, v("sentinel"), v("concurrency"), e) d && (l.sentinel && M({ silent: !0 }), l.concurrency && z({ silent: !0 }));
			else for (let e of Pr) y(e, !0);
		}
	}
	function fe() {
		if (!p) {
			p = !0, h.forEach((e) => e()), v("sentinel"), v("concurrency");
			for (let e of Pr) y(e, !0);
		}
	}
	return {
		states: i,
		sub2apiGroups: C(() => i.sub2apiGroups.snapshot?.options || []),
		querySub2ApiGroups: F,
		roxyWorkspaces: C(() => i.roxy.snapshot?.items || []),
		loadRoxyWorkspaces: E,
		saveRoxySelection: D,
		testProxy: O,
		testButler: k,
		getLiandongBrowserToken: A,
		refreshSentinel: M,
		checkSentinel: N,
		refreshSub2Api: I,
		checkSub2Api: L,
		refreshC2a: R,
		checkC2a: ae,
		refreshConcurrency: z,
		loadConcurrencyPreview: oe,
		applyConcurrencyPreview: se,
		locateConcurrencyTasks: ce,
		setVisible: le,
		setForeground: ue,
		setPageActive: de,
		dispose: fe
	};
}
// src/features/config/useConfigActions.ts
function Vr(e, t = {}) {
	let n = Br(e, t), r = () => n.setForeground(!document.hidden);
	return typeof document < "u" && (r(), document.addEventListener("visibilitychange", r)), u(() => {
		typeof document < "u" && document.removeEventListener("visibilitychange", r), n.dispose();
	}), n;
}
// src/config.ts
function Hr(e, t) {
	let n = Nr({
		api: Or(),
		notify: t.notify
	}), i = f(), a = i.run(() => Vr(n, {
		onNavigateTasks: t.onNavigateTasks,
		notify: t.notify
	})), s = k(t.visible !== !1), c = null, l = o(n.fields, (e) => t.onSavedFields(e), { immediate: !0 }), u = n.subscribeSaved(() => t.onSaved?.()), d = T({ render: () => r(Er, {
		owner: n,
		actions: a,
		active: s.value,
		notify: t.notify,
		ref: (e) => {
			c = e;
		}
	}) });
	return d.mount(e), {
		load: () => n.initialize(),
		refresh: () => n.refresh({ force: !0 }),
		open: (e) => c?.open(e),
		setVisible: (e) => {
			s.value = e, a.setPageActive(e);
		},
		destroy: () => {
			l(), u(), d.unmount(), i.stop(), n.dispose();
		}
	};
}
export { Hr as mountConfig };
