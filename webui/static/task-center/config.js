import { $ as e, A as t, C as n, E as r, F as i, G as a, H as o, J as s, K as c, L as l, M as u, Q as d, S as f, Z as p, _ as m, d as h, et as g, ft as _, g as v, h as y, j as b, k as x, lt as S, m as C, n as w, nt as T, o as E, s as D, st as O, t as k, v as A, x as j } from "./_plugin-vue_export-helper-BSZsFlS8.js";
import { i as M, n as N, r as P, t as F } from "./PopoverTrigger-CYkW8izb.js";
import { n as I } from "./time-DOD6oyhP.js";
import { t as L } from "./toast-T1KNFB7d.js";
import { r as ee } from "./client-B5R_MNgP.js";
import { a as R, n as z, r as B } from "./taskIds-BlchWwUp.js";
// src/features/config/navigation.ts
var V = {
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
		"C2A"
	],
	提链: ["提链"],
	系统与维护: [
		"并发控制",
		"通用配置",
		"WebUI 授权",
		"定时任务",
		"任务历史保留",
		"注册调试"
	]
}, H = {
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
	提链: "提链",
	系统设置: "通用配置",
	网站配置: "WebUI 授权"
}, U = [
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
], W = {
	查活: [["查活策略", ["ACCOUNT_LIVE_CHECK_DRIVER", "ACCOUNT_LIVE_CHECK_BROWSER_ENABLED"]]],
	"刷新 AT": [["刷新 AT 策略", [
		"ACCOUNT_AT_REFRESH_DRIVER",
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
}, G = [
	["REGISTRATION_PROXY_RETRIES", "注册主链路"],
	["REGISTRATION_PROXY_RETRY_DELAY", "注册主链路"],
	["ACCOUNT_ACTION_PROXY_RETRIES", "账号补全"],
	["ACCOUNT_ACTION_PROXY_RETRY_DELAY", "账号补全"],
	["ACCOUNT_LIVE_CHECK_DRIVER", "查活"],
	["ACCOUNT_LIVE_CHECK_BROWSER_ENABLED", "查活"],
	["ACCOUNT_AT_REFRESH_DRIVER", "刷新 AT"],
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
], te = {
	"1024proxy": { prefix: "PROXY_1024_" },
	"711proxy": { prefix: "PROXY_711_" }
};
function ne(e) {
	return [
		"USE_EMAIL_SERVICE",
		"REGISTER_EMAIL",
		"OTP_MAX_WAIT",
		"OTP_RESEND_COUNT",
		"OTP_POLL_INTERVAL",
		"EMAIL_SOURCE"
	].includes(e) ? ["通用邮箱 / OTP", "邮箱来源选择、OTP 等待参数、手动邮箱等通用设置"] : e.startsWith("EMAIL_BUTLER_") ? ["Email Butler", "已导入邮箱的租约连接与取码权限"] : e.startsWith("REMAIL_") ? ["Remail", "历史 Remail 原订单收码连接；新邮箱请在邮箱服务中准备后导入"] : e.startsWith("ICLOUD_HME_") ? ["iCloud 隐藏邮箱", "已导入与历史隐藏邮箱的固定收件连接；邮箱管理在邮箱服务完成"] : ["其他邮箱配置", ""];
}
function K(e) {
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
	].includes(e) ? ["高级兼容", "旧版逐动作来源字段仅用于读取历史快照；新任务按账号国家和业务用途从统一代理池领取线路。"] : Object.values(te).some((t) => e.startsWith(t.prefix)) || e.startsWith("REGISTRATION_PROXY_") ? ["代理来源", "当前供应商的提取、检测和粘性参数；切换来源会保留各供应商配置。"] : ["高级兼容", "历史代理配置保留供兼容读取；新任务统一向代理池申请线路。"];
}
function re(e) {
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
function ie(e) {
	return [
		"CPA_MANAGEMENT_URL",
		"CPA_MANAGEMENT_KEY",
		"CPA_REQUEST_TIMEOUT"
	].includes(e) ? ["连接", "CPA 管理接口的地址、密钥和请求超时"] : ["凭证确认", "Callback 后等待 CPA 生成真实凭证，以及是否保存回执"];
}
function ae(e) {
	return [
		"SUB2API_API_BASE",
		"SUB2API_API_KEY",
		"SUB2API_API_TIMEOUT"
	].includes(e) ? ["连接", "Sub2API 管理接口的地址、密钥和请求超时"] : e.startsWith("SUB2API_UPLOAD_") ? ["上传目标", "上传到 Sub2API 后的分组、代理、调度属性和模型映射"] : ["CODEX_OAUTH_AUTO_UPLOAD_SUB2API", "CODEX_TOKEN_AUTO_SYNC_SUB2API"].includes(e) ? ["自动同步", "授权完成或 Token 刷新后，是否自动把凭证同步到 Sub2API"] : e === "SUB2API_MONITOR_GROUP_IDS" ? ["巡检范围", "异常巡检只扫描这些分组；留空扫描全部账号"] : ["连接", ""];
}
var oe = new Map(G), se = new Set(U), ce = /* @__PURE__ */ new Map();
for (let [e, t] of Object.entries(H)) {
	let n = ce.get(t);
	n ? n.push(e) : ce.set(t, [e]);
}
var le = /* @__PURE__ */ new WeakMap(), ue = /* @__PURE__ */ new WeakMap(), de = /* @__PURE__ */ new WeakMap(), fe = "gpt_console_config_group", pe = {
	legacy: "虾扯蛋链",
	lumen_flow: "流光",
	huanguang: "幻光",
	anguang: "暗光（XXSYUN 一条龙）"
}, me = /* @__PURE__ */ new Set([
	"EXTRACT_LINK_API_BASE",
	"EXTRACT_LINK_CDK",
	"EXTRACT_LINK_TYPE",
	"EXTRACT_LINK_REQUEST_TIMEOUT",
	"EXTRACT_LINK_EVENT_TIMEOUT"
]), he = {
	"1024proxy": "PROXY_1024_",
	"711proxy": "PROXY_711_"
};
function ge(e) {
	return se.has(e.key) ? "注册与账号" : oe.get(e.key) || e.group || "其他";
}
function q(e) {
	if (V[e]) return e;
	let t = H[e] || e || "其他";
	return Object.keys(V).find((e) => V[e].includes(t)) || t;
}
function _e(e) {
	let t = le.get(e);
	if (!t) {
		let n = /* @__PURE__ */ new Set();
		t = e.filter((e) => !e.hidden && !n.has(e.key) && !!n.add(e.key)).map((e) => ({
			...e,
			group: ge(e)
		})), le.set(e, t);
	}
	return t;
}
function ve(e) {
	return _e(e).slice();
}
function ye(e) {
	let t = [...new Set(_e(e).map((e) => q(e.group)))];
	return [...Object.keys(V).filter((e) => t.includes(e)), ...t.filter((e) => !V[e])];
}
function be(e, t) {
	let n = [...new Set(_e(t).filter((t) => q(t.group) === e).map((e) => e.group))];
	return [...(V[e] || []).filter((e) => n.includes(e)), ...n.filter((t) => !(V[e] || []).includes(t))];
}
function xe(e) {
	return (e?.options || []).flatMap((e) => typeof e == "string" ? [{
		value: e,
		label: e
	}] : e && e.value != null ? [{
		...e,
		value: String(e.value),
		label: String(e.label ?? e.value)
	}] : []);
}
function Se(e) {
	let t = String(e ?? "roxy").trim().toLowerCase() || "roxy";
	return {
		protocol: "protocol_oss_2",
		protocol_oss: "protocol_oss_2",
		roxy_oss: "roxy"
	}[t] || t;
}
function Ce(e) {
	let t = ue.get(e);
	if (!t) {
		let n = new Set(e.map((e) => e.key));
		t = xe(e.find((e) => e.key === "EXTRACT_LINK_DEFAULT_PROVIDER")).map((e) => ({
			...e,
			value: e.value.toLowerCase(),
			label: pe[e.value.toLowerCase()] || e.label,
			enabledKey: `EXTRACT_LINK_${e.value.toUpperCase()}_ENABLED`
		})).filter((e) => n.has(e.enabledKey)), ue.set(e, t);
	}
	return t;
}
function we(e) {
	return Ce(e).slice();
}
function Te(e, t) {
	let n = ge(e), r = e.key;
	if (n === "邮箱 / OTP") return ne(r)[0];
	if (n === "代理与网络") return K(r)[0];
	if (n === "接码平台") return re(r)[0];
	if (n === "CPA") return ie(r)[0];
	if (n === "Sub2API") return ae(r)[0];
	if (n === "提链") {
		if (r.startsWith("EXTRACT_LINK_PAYMENT_")) return "独立支付";
		let e = Ce(t);
		return e.some((e) => e.enabledKey === r) ? "通用配置" : e.find((e) => e.value === "legacy" ? me.has(r) || r.startsWith("EXTRACT_LINK_LEGACY_") : r.startsWith(`EXTRACT_LINK_${e.value.toUpperCase()}_`))?.label || "通用配置";
	}
	return "";
}
var Ee = {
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
};
function De(e, t) {
	if (e === "提链") return [
		"通用配置",
		...Ce(t).map((e) => e.label),
		"独立支付"
	];
	let n = [...new Set(_e(t).filter((t) => t.group === e).map((e) => Te(e, t)))].filter(Boolean), r = Ee[e] || [];
	return e === "代理与网络" && n.unshift("任务用池"), [...r.filter((e) => n.includes(e)), ...n.filter((e) => !r.includes(e))];
}
function Oe(e, t) {
	let n = q(e), r = V[e] ? be(n, t)[0] || e : H[e] || e;
	return {
		menu: n,
		domain: r,
		section: De(r, t)[0] || ""
	};
}
function ke(e, t) {
	let n = ge(e);
	return {
		menu: q(n),
		domain: n,
		section: Te(e, t)
	};
}
function Ae(e, t) {
	let n = de.get(t);
	n || (n = /* @__PURE__ */ new Map(), de.set(t, n));
	let r = n.get(e.key);
	if (r && r.label === e.label && r.help === e.help && r.group === e.group) return r.text;
	let i = ge(e), a = [
		e.key,
		e.label,
		e.help,
		e.group,
		i,
		q(i),
		Te(e, t),
		...ce.get(i) || []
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
	let i = _e(t), a = i.find((e) => e.key.toLowerCase() === r);
	if (a) return ke(a, t);
	let o = [...new Set(i.map((e) => e.group))], s = Object.entries(H).find(([e]) => e.toLowerCase() === r)?.[1], c = o.find((e) => e.toLowerCase() === r) || (s && o.includes(s) ? s : void 0);
	if (c) return {
		menu: q(c),
		domain: c,
		section: De(c, t)[0] || ""
	};
	let l = Object.keys(V).find((e) => e.toLowerCase() === r);
	if (l) return Oe(l, t);
	let u = i.filter((e) => Ae(e, t).includes(r)), d = u.find((e) => q(e.group) === n) || u[0];
	if (d) return ke(d, t);
	let f = ye(t).find((e) => e.toLowerCase().includes(r));
	return f ? Oe(f, t) : null;
}
function Me(e, t, n) {
	let r = _e(e.fields.value).filter((n) => n.group === t.domain && (!t.section || Te(n, e.fields.value) === t.section));
	if (t.domain === "提链" && t.section === "通用配置") {
		let t = new Set(Ce(e.fields.value).map((e) => e.enabledKey));
		r = r.filter((e) => !t.has(e.key));
	}
	if (t.domain === "代理与网络" && t.section === "代理来源" && !n) {
		let t = String(e.readField("PROXY_POOL_SOURCE") || "1024proxy");
		r = r.filter((e) => {
			if (e.key === "PROXY_POOL") return t === "manual";
			let n = Object.keys(he).find((t) => e.key.startsWith(he[t]));
			return !n || t === n;
		});
	}
	return r.filter((e) => e.key !== "CONCURRENCY_POLICY_REVISION");
}
var Ne = {
	...W,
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
};
function Pe(e, t) {
	if (e === "注册与账号") return [{
		title: "查询套餐",
		fields: t
	}];
	let n = Ne[e];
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
function Fe(e) {
	return ["注册与账号", "邮箱与验证码"].includes(e) ? "业务流程" : [
		"代理与网络",
		"浏览器",
		"服务集成",
		"提链"
	].includes(e) ? "资源与服务" : "系统";
}
// src/features/config/ConfigNavigation.vue?vue&type=script&setup=true&lang.ts
var Ie = {
	class: "config-vue-navigation",
	"aria-label": "配置分类"
}, Le = { class: "config-vue-navigation-head" }, Re = { class: "config-vue-search-box" }, ze = ["value"], Be = ["aria-expanded"], Ve = [
	"data-config-nav",
	"aria-current",
	"onClick"
], He = { class: "config-vue-nav-label" }, Ue = {
	key: 0,
	class: "config-vue-pending"
}, We = {
	key: 0,
	class: "hint config-vue-no-match",
	role: "status"
}, Ge = /* @__PURE__ */ n({
	__name: "ConfigNavigation",
	props: {
		owner: {},
		active: {},
		query: {}
	},
	emits: ["select", "search"],
	setup(e, { emit: n }) {
		let r = e, a = n, s = g(!1), c = g(), u = C(() => r.query.trim().toLowerCase()), d = C(() => ye(r.owner.fields.value)), f = C(() => {
			let e = /* @__PURE__ */ new Map();
			for (let t of ve(r.owner.fields.value)) {
				let n = q(t.group), r = e.get(n) || [];
				r.push(t), e.set(n, r);
			}
			return e;
		}), p = C(() => {
			let e = /* @__PURE__ */ new Map();
			for (let [t, n] of f.value) for (let r of n) e.set(r.key, t);
			return e;
		}), v = C(() => {
			let e = /* @__PURE__ */ new Map();
			for (let t of r.owner.dirtyKeys.value) {
				let n = p.value.get(t);
				n && e.set(n, (e.get(n) || 0) + 1);
			}
			return e;
		}), b = C(() => {
			let e = u.value, t = r.owner.fields.value, n = d.value.flatMap((n) => {
				let r = f.value.get(n) || [];
				return e && !n.toLowerCase().includes(e) && !r.some((n) => Ae(n, t).includes(e)) ? [] : [{
					name: n,
					category: Fe(n),
					dirty: v.value.get(n) || 0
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
		function x(e) {
			s.value = !1, a("select", e), t(() => {
				c.value?.getClientRects().length && c.value.focus({ preventScroll: !0 });
			});
		}
		return o(u, (e) => {
			s.value = !!e;
		}), (t, n) => (i(), A("nav", Ie, [y("div", Le, [
			n[4] ||= y("label", { for: "config-vue-search" }, "搜索配置", -1),
			y("div", Re, [n[2] ||= y("svg", {
				class: "config-vue-search-icon",
				viewBox: "0 0 16 16",
				fill: "none",
				"aria-hidden": "true"
			}, [y("circle", {
				cx: "7",
				cy: "7",
				r: "4.5",
				stroke: "currentColor",
				"stroke-width": "1.4"
			}), y("path", {
				d: "M10.5 10.5L13.5 13.5",
				stroke: "currentColor",
				"stroke-width": "1.4",
				"stroke-linecap": "round"
			})], -1), y("input", {
				id: "config-vue-search",
				type: "search",
				value: e.query,
				placeholder: "搜索名称或配置键",
				onInput: n[0] ||= (e) => a("search", e.target.value)
			}, null, 40, ze)]),
			y("button", {
				ref_key: "toggle",
				ref: c,
				type: "button",
				class: "config-vue-nav-toggle",
				"aria-expanded": s.value,
				"aria-controls": "config-vue-menu",
				"aria-label": "切换配置分类",
				onClick: n[1] ||= (e) => s.value = !s.value
			}, [y("span", null, _(e.active || "选择配置分类"), 1), n[3] ||= y("span", {
				class: "config-vue-chevron",
				"aria-hidden": "true"
			}, null, -1)], 8, Be)
		]), y("div", {
			id: "config-vue-menu",
			class: S(["config-vue-menu", { "is-expanded": s.value }])
		}, [(i(!0), A(h, null, l(b.value, (t) => (i(), A("div", {
			key: t.name,
			class: "config-vue-nav-group"
		}, [y("p", null, _(t.name), 1), (i(!0), A(h, null, l(t.items, (t) => (i(), A("button", {
			key: t.name,
			type: "button",
			"data-config-nav": t.name,
			"aria-current": e.active === t.name ? "page" : void 0,
			onClick: (e) => x(t.name)
		}, [y("span", He, _(t.name), 1), t.dirty ? (i(), A("small", Ue, _(t.dirty) + " 待保存", 1)) : m("", !0)], 8, Ve))), 128))]))), 128)), u.value && !b.value.length ? (i(), A("p", We, "未找到匹配配置")) : m("", !0)], 2)]));
	}
}), Ke = [
	"aria-label",
	"disabled",
	"title"
], qe = [
	"disabled",
	"aria-label",
	"placeholder"
], Je = ["aria-label"], Ye = ["aria-label", "onClick"], Xe = ["aria-label"], Ze = [
	"disabled",
	"aria-pressed",
	"title",
	"onClick"
], Qe = {
	class: "config-vue-choice-mark",
	"aria-hidden": "true"
}, $e = { class: "config-vue-choice-label" }, et = {
	key: 1,
	class: "hint config-vue-picker-empty",
	role: "status"
}, tt = /* @__PURE__ */ n({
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
		let n = e, r = t, s = g(""), u = g(!1), d = g(), p = g(), b = !1, S = C(() => [...n.values.filter((e) => e !== "" && !n.options.some((t) => t.value === e)).map((e) => ({
			value: e,
			label: `当前值（${e}）`
		})), ...n.options]), w = C(() => {
			let e;
			if (n.country) try {
				e = new Intl.DisplayNames(["en"], { type: "region" });
			} catch {}
			return S.value.map((t) => {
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
			let e = s.value.trim().toLowerCase();
			if (!e) return S.value;
			if (n.country && /^[a-z]{2}$/.test(e)) {
				let t = S.value.find((t) => t.value.toLowerCase() === e);
				if (t) return n.single ? [t] : [t, ...w.value.filter(({ item: n, text: r }) => n.value !== t.value && r.includes(e)).map(({ item: e }) => e)];
			}
			let t = e.split(/\s+/), r = w.value.filter(({ text: e }) => t.every((t) => e.includes(t))).map(({ item: e }) => e), i = r.filter((t) => t.value.toLowerCase() === e || t.label.toLowerCase() === e);
			if (!i.length || i.length === r.length) return r;
			let a = new Set(i);
			return [...i, ...r.filter((e) => !a.has(e))];
		}), D = C(() => n.values.map((e) => S.value.find((t) => t.value === e)?.label || e).join("、") || n.emptyLabel), k = C(() => n.placeholder || (n.country ? "搜索国家名称或代码" : "搜索并筛选"));
		function j(e) {
			n.disabled || (n.single ? (r("change", [e]), u.value = !1) : r("change", n.values.includes(e) ? n.values.filter((t) => t !== e) : [...n.values, e]));
		}
		function I(e) {
			e && (s.value = ""), u.value = e;
		}
		function L(e) {
			e.preventDefault(), d.value?.focus({ preventScroll: !0 });
		}
		function ee(e) {
			if (e.key !== "Tab" || e.isComposing || e.altKey || e.ctrlKey || e.metaKey) return;
			let t = e.currentTarget.querySelectorAll("input:not(:disabled), button:not(:disabled)"), n = e.shiftKey ? t[0] : t[t.length - 1];
			e.target === n && p.value && (e.stopPropagation(), e.shiftKey && e.preventDefault(), b = !0, p.value.focus({ preventScroll: !0 }), u.value = !1);
		}
		function R(e) {
			b && e.preventDefault(), b = !1;
		}
		o(() => n.disabled, (e) => {
			e && (u.value = !1);
		});
		function z(e) {
			if (e.isComposing) return;
			let t = e.currentTarget;
			if (e.target === d.value) {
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
		return (t, n) => (i(), v(O(M), {
			open: u.value,
			"onUpdate:open": I
		}, {
			default: a(() => [f(O(F), { "as-child": "" }, {
				default: a(() => [y("button", x({
					ref_key: "trigger",
					ref: p
				}, t.$attrs, {
					type: "button",
					class: "config-vue-picker",
					"aria-label": `${e.label}：${D.value}`,
					disabled: e.disabled,
					title: D.value
				}), _(D.value), 17, Ke)]),
				_: 1
			}), f(O(N), null, {
				default: a(() => [f(O(P), {
					"as-child": "",
					side: "bottom",
					align: "start",
					"side-offset": 6,
					"collision-padding": 10,
					"hide-when-detached": "",
					onOpenAutoFocus: L,
					onCloseAutoFocus: R,
					onEscapeKeyDown: n[1] ||= (e) => {
						e.isComposing && e.preventDefault();
					}
				}, {
					default: a(() => [y("div", x(typeof t.$attrs.id == "string" ? { "aria-labelledby": t.$attrs.id } : {}, {
						class: "config-vue-picker-menu",
						onKeydownCapture: ee,
						onKeydown: z
					}), [
						c(y("input", {
							ref_key: "searchInput",
							ref: d,
							"onUpdate:modelValue": n[0] ||= (e) => s.value = e,
							type: "search",
							disabled: e.disabled,
							"aria-label": `搜索${e.label}`,
							placeholder: k.value
						}, null, 8, qe), [[E, s.value]]),
						!e.single && e.values.length ? (i(), A("div", {
							key: 0,
							class: "config-vue-chips",
							"aria-label": e.country ? "已选国家，可点击移除" : `已选${e.label}，可点击移除`
						}, [(i(!0), A(h, null, l(e.values, (e) => (i(), A("button", {
							key: e,
							type: "button",
							class: "config-vue-chip",
							"aria-label": `移除 ${e}`,
							onClick: (t) => j(e)
						}, _(S.value.find((t) => t.value === e)?.label || e) + " × ", 9, Ye))), 128))], 8, Je)) : m("", !0),
						y("div", {
							class: "config-vue-picker-options",
							"aria-label": e.label,
							role: "group"
						}, [(i(!0), A(h, null, l(T.value, (t) => (i(), A("button", {
							key: t.value,
							type: "button",
							"data-choice": "",
							disabled: t.disabled,
							"aria-pressed": e.values.includes(t.value),
							title: t.reason,
							onClick: (e) => j(t.value)
						}, [y("span", Qe, _(e.values.includes(t.value) ? "✓" : "○"), 1), y("span", $e, _(t.label) + _(t.disabled && t.reason ? `（${t.reason}）` : ""), 1)], 8, Ze))), 128))], 8, Xe),
						T.value.length ? m("", !0) : (i(), A("p", et, _(S.value.length ? e.emptySearchText : e.emptyOptionsText), 1))
					], 16)]),
					_: 1
				})]),
				_: 1
			})]),
			_: 1
		}, 8, ["open"]));
	}
}), nt = ["aria-busy"], rt = [
	"aria-label",
	"disabled",
	"data-config-field-action"
], it = /*#__PURE__*/ k(/* @__PURE__ */ n({
	__name: "ConfigFieldActions",
	props: {
		actions: {},
		fieldKey: {}
	},
	setup(e) {
		let t = e, n = {
			EXTRACT_LINK_HUANGUANG_CDK: {
				name: "huanguangExtraction",
				label: "查询剩余次数",
				accessibleLabel: "查询幻光提链 CDK 剩余次数",
				run: () => t.actions.queryHuanguangQuota("extraction")
			},
			EXTRACT_LINK_HUANGUANG_PAYMENT_CDK: {
				name: "huanguangPayment",
				label: "查询剩余次数",
				accessibleLabel: "查询幻光支付扫码 CDK 剩余次数",
				run: () => t.actions.queryHuanguangQuota("payment")
			},
			EXTRACT_LINK_HUANGUANG_XXSYUN_API_KEY: {
				name: "huanguangXxsyun",
				label: "查询剩余次数",
				accessibleLabel: "查询幻光 XXSYUN API Key 剩余次数",
				run: () => t.actions.queryHuanguangXxsyun()
			},
			EXTRACT_LINK_PAYMENT_XXSYUN_API_KEY: {
				name: "xxsyunBalance",
				label: "查询积分",
				accessibleLabel: "查询独立支付 XXSYUN 积分",
				run: () => t.actions.queryXxsyunBalance()
			}
		}, r = C(() => n[t.fieldKey]), a = C(() => r.value ? t.actions.states[r.value.name] : null);
		return (t, n) => r.value && a.value ? (i(), A("div", {
			key: 0,
			class: "config-field-actions",
			"aria-busy": a.value.loading || a.value.posting
		}, [y("button", {
			type: "button",
			class: "btn",
			"aria-label": r.value.accessibleLabel,
			disabled: a.value.loading || a.value.posting,
			"data-config-field-action": e.fieldKey,
			onClick: n[0] ||= (e) => r.value.run()
		}, _(a.value.loading || a.value.posting ? "正在查询…" : r.value.label), 9, rt)], 8, nt)) : m("", !0);
	}
}), [["__scopeId", "data-v-f9e8a619"]]), at = ["aria-busy"], ot = { class: "config-sub2api-input-row" }, st = [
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
		let n = e, r = t, a = g(""), o = C(() => [...new Set(n.value.split(/[,，\s]+/).filter(Boolean))]), s = C(() => n.actions.states.sub2apiGroups), u = C(() => [...n.actions.sub2apiGroups.value, ...o.value.filter((e) => !n.actions.sub2apiGroups.value.some((t) => t.value === e)).map((e) => ({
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
		function p(e, t) {
			r("change", (t ? [...o.value, e] : o.value.filter((t) => t !== e)).join(","));
		}
		return (t, n) => (i(), A("div", {
			class: "config-sub2api-groups-v2",
			"data-sub2api-monitor-groups": "",
			"aria-busy": s.value.loading
		}, [
			y("div", ot, [y("input", {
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
			}, null, 40, st), y("button", {
				type: "button",
				class: "btn",
				"data-query-sub2api-groups": "",
				disabled: s.value.loading,
				onClick: n[1] ||= (t) => e.actions.querySub2ApiGroups()
			}, _(s.value.loading ? "正在查询…" : "查询分组"), 9, ct)]),
			y("p", {
				id: `${e.id}-groups-help`,
				class: "config-setting-short-help-v2"
			}, " 使用已保存的 Sub2API 连接查询；可多选，不选时扫描全部分组，修改后点击保存生效。 ", 8, lt),
			u.value.length ? (i(), A("div", ut, [c(y("input", {
				"onUpdate:modelValue": n[2] ||= (e) => a.value = e,
				type: "search",
				"data-sub2api-monitor-group-search": "",
				placeholder: "搜索分组名称或 ID",
				"aria-label": "搜索异常巡检分组",
				autocomplete: "off",
				spellcheck: "false"
			}, null, 512), [[E, a.value]]), a.value.trim() ? (i(), A("span", dt, " 匹配 " + _(d.value.length) + " / " + _(u.value.length), 1)) : m("", !0)])) : m("", !0),
			y("div", ft, [(i(!0), A(h, null, l(d.value, (e) => (i(), A("label", {
				key: e.value,
				class: S(["config-multi-option-v2", { "is-selected": o.value.includes(e.value) }])
			}, [y("input", {
				type: "checkbox",
				"data-sub2api-monitor-group-id": e.value,
				checked: o.value.includes(e.value),
				onChange: (t) => p(e.value, t.target.checked)
			}, null, 40, pt), y("span", null, _(e.label), 1)], 2))), 128))]),
			u.value.length && !d.value.length ? (i(), A("p", mt, " 未找到匹配分组 ")) : m("", !0),
			y("p", {
				id: `${e.id}-groups-status`,
				class: "config-setting-short-help-v2 config-sub2api-status",
				"data-sub2api-monitor-groups-status": "",
				role: "status",
				"aria-live": "polite"
			}, _(f.value), 9, ht)
		], 8, at));
	}
}), _t = ["data-config-setting"], vt = { class: "config-vue-field-copy" }, yt = { class: "config-vue-field-name" }, bt = { class: "config-vue-field-title" }, xt = ["for", "title"], St = ["title"], Ct = ["id"], wt = {
	key: 0,
	class: "config-hint-sep"
}, Tt = { class: "config-hint-key" }, Et = { class: "config-hint-val" }, Dt = {
	key: 2,
	class: "config-hint-sep"
}, Ot = { class: "config-vue-field-control" }, kt = {
	key: 0,
	class: "config-vue-readonly-note"
}, At = {
	key: 1,
	class: "config-vue-readonly-note"
}, jt = ["disabled"], Mt = {
	key: 1,
	class: "config-vue-composite"
}, Nt = [
	"id",
	"data-key",
	"value",
	"aria-label",
	"aria-invalid"
], Pt = [
	"value",
	"min",
	"step",
	"aria-label",
	"aria-invalid"
], Ft = [
	"id",
	"data-key",
	"value",
	"aria-label",
	"aria-invalid",
	"aria-describedby",
	"disabled"
], It = [
	"value",
	"disabled",
	"title"
], Lt = [
	"id",
	"data-key",
	"value",
	"aria-label",
	"aria-invalid",
	"aria-describedby",
	"placeholder"
], Rt = [
	"id",
	"data-key",
	"checked",
	"aria-label",
	"aria-invalid",
	"aria-describedby"
], zt = {
	class: "config-vue-switch-text",
	"aria-hidden": "true"
}, Bt = [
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
], Vt = ["aria-label"], Ht = {
	key: 3,
	class: "hint"
}, Ut = {
	key: 4,
	class: "hint",
	role: "status"
}, Wt = ["id"], Gt, Kt = /* @__PURE__ */ new Map(), qt = /* @__PURE__ */ new Map();
function Jt(e) {
	let t = Kt.get(e);
	if (t !== void 0) return t;
	let n;
	try {
		Gt ??= new Intl.DisplayNames(["zh-CN"], { type: "region" }), n = `${Gt.of(e) || e} · ${e}`;
	} catch {
		n = e;
	}
	return Kt.set(e, n), n;
}
function Yt(e, t) {
	if (t && Object.keys(t).length > 0) return e.map((e) => {
		let n = t[e];
		return {
			value: e,
			label: n ? `${n} · ${e}` : Jt(e)
		};
	});
	let n = e.join(","), r = qt.get(n);
	return r || (qt.size >= 16 && qt.clear(), r = e.map((e) => ({
		value: e,
		label: Jt(e)
	})), qt.set(n, r)), r;
}
// src/features/config/ConfigField.vue
var Xt = /* @__PURE__ */ n({
	__name: "ConfigField",
	props: {
		owner: {},
		field: {},
		actions: {},
		legacy: { type: Boolean }
	},
	setup(e) {
		let t = e, n = C(() => t.owner.readField(t.field.key)), r = C(() => `config-field-${t.field.key}`), a = C(() => t.owner.fieldErrors[t.field.key] || ""), o = C(() => !!t.field.readonly || t.field.editable === !1 || !!t.field.disable_enable && !n.value), s = C(() => ["PROXY_POOL_COUNTRIES", "PLAN_CHECK_COUNTRIES"].includes(t.field.key)), c = C(() => s.value && !!t.field.country_codes?.length), u = C(() => [
			"PROXY_POOL_DEFAULT_COUNTRY",
			"REGISTRATION_COUNTRY",
			"ACCOUNT_AT_REFRESH_COUNTRY"
		].includes(t.field.key) && !!t.field.country_codes?.length), d = C(() => [
			"EMAIL_SOURCE",
			"ROXY_RANDOM_OS_CHOICES",
			"BROWSER_DATA_SAVER_AUTH_FLOWS",
			"BROWSER_DATA_SAVER_BLOCKED_RESOURCE_TYPES"
		].includes(t.field.key) || t.field.type === "list_str_multiline" && !!(t.field.options?.length || t.field.csv_options?.length)), f = C(() => xe(t.field)), p = C(() => {
			let e = ["EMAIL_SOURCE", "ROXY_RANDOM_OS_CHOICES"].includes(t.field.key) ? /[,\n]+/ : c.value || d.value ? /[,\n\s]+/ : /\n/, r = (Array.isArray(n.value) ? n.value : String(n.value ?? "").split(e)).map((e) => e.trim()).filter(Boolean), i = s.value ? [...new Set(r.map((e) => e.toUpperCase()))] : r;
			return t.field.key === "EMAIL_SOURCE" && Array.isArray(t.field.options) ? i.filter((e) => f.value.some((t) => t.value === e)) : i;
		}), g = C(() => {
			let e = c.value || u.value ? Yt(t.field.country_codes || [], t.field.country_names) : f.value;
			return !e.length && t.field.csv_options && (e = t.field.csv_options.map((e) => ({
				value: e,
				label: e
			}))), t.field.key === "EXTRACT_LINK_TYPE" && t.actions?.extractTypeOptions.value.length && (e = t.actions.extractTypeOptions.value), t.field.key === "ACCOUNT_LIVE_CHECK_DRIVER" && !t.owner.readField("ACCOUNT_LIVE_CHECK_BROWSER_ENABLED") && (e = e.filter((e) => e.value !== "browser_roxy" || e.disabled)), t.field.key === "ACCOUNT_AT_REFRESH_COUNTRY" && (e = [{
				value: "",
				label: "跟随注册国家"
			}, ...e]), e;
		}), b = C(() => {
			let e = t.field.key === "REGISTRATION_DRIVER" ? Se(n.value) : String(n.value ?? "");
			return g.value.find((t) => t.value.toLowerCase() === e.trim().toLowerCase())?.value ?? e;
		}), x = C(() => {
			let e = g.value, t = b.value;
			return !d.value && !c.value && t && !e.some((e) => e.value === t) ? [{
				value: t,
				label: `当前配置（${t}）`
			}, ...e] : e;
		}), w = C(() => u.value || !!t.field.options?.length || t.field.key === "EXTRACT_LINK_TYPE" && x.value.length > 0), T = C(() => !d.value && !c.value && w.value && (u.value || t.field.key === "EXTRACT_LINK_TYPE" || x.value.length >= 5)), E = C(() => c.value || u.value || ["PROXY_1024_REGION", "BROWSER_LOCALE_PROFILE"].includes(t.field.key)), D = C(() => o.value || T.value && (x.value.length <= 1 || x.value.every((e) => e.disabled))), k = C(() => t.owner.readComposite(t.field.key) || (t.field.key === "PROXY_POOL_WAIT_TIMEOUT" ? {
			mode: Number(n.value) > 0 ? "timed" : "continuous",
			raw: Number(n.value) > 0 ? String(n.value) : ""
		} : {
			mode: String(n.value ?? "").trim() ? "limited" : "unlimited",
			raw: String(n.value ?? "")
		})), M = C(() => ["timed", "limited"].includes(k.value.mode));
		function N(e) {
			t.owner.setComposite(t.field.key, {
				mode: e,
				raw: k.value.raw || (["timed", "limited"].includes(e) ? t.field.key === "SMS_MAX_PRICE" ? "0.1" : "60" : "")
			});
		}
		function P(e) {
			t.owner.setField(t.field.key, e), t.field.key === "CODEX_OAUTH_DRIVER" && t.owner.field("ACCOUNT_CODEX_DRIVER") && t.owner.setField("ACCOUNT_CODEX_DRIVER", e);
		}
		function F(e) {
			let n = e.target, r = t.field.type;
			if (r === "bool") P(n.checked);
			else if (r === "list_str_multiline") {
				let e = n.value.split(s.value ? /[,\n\s]+/ : /\n/).map((e) => e.trim()).filter(Boolean);
				P(s.value ? [...new Set(e.map((e) => e.toUpperCase()))] : e);
			} else P(r === "int" || r === "float" ? t.field.group === "并发控制" ? n.value : n.value === "" ? null : Number(n.value) : n.value);
		}
		function I(e) {
			if (t.field.type !== "str" || t.field.secret) return;
			let n = e.target.value.trim();
			P([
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
		function L(e) {
			P(["EMAIL_SOURCE", "ROXY_RANDOM_OS_CHOICES"].includes(t.field.key) ? e.join(",") : e);
		}
		let ee = C(() => t.owner.isDirty(t.field.key) ? t.field.secret && t.owner.secretDraft(t.field.key).mode === "clear" ? "待清除" : "待保存" : t.field.invalid_env ? "配置值无效，未生效" : t.field.secret ? t.field.configured ? "密钥已配置" : "未配置" : t.field.restart ? "已配置 · 需重启" : ""), R = C(() => t.owner.isDirty(t.field.key) ? t.field.secret && t.owner.secretDraft(t.field.key).mode === "clear" ? "is-clear" : "is-pending" : t.field.invalid_env ? "is-error" : t.field.secret ? t.field.configured ? "is-configured" : "is-unconfigured" : t.field.restart ? "is-restart" : ""), z = C(() => t.field.key === "ACCOUNT_CODEX_DRIVER"), B = C(() => t.field.type === "bool" && !t.legacy && !z.value), V = C(() => {
			let e = t.field.help;
			if (!e || !/[;；]/.test(e) || !/[A-Za-z0-9_]+=/.test(e)) return null;
			let n = e.split(/([;；])/), r = [], i = 0;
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
		}), H = [
			"重启",
			"默认关闭",
			"默认开启",
			"高风险",
			"不可",
			"必须",
			"仅保存",
			"留空"
		], U = C(() => (t.field.help || "").trim()), W = C(() => H.some((e) => U.value.includes(e)) ? 72 : 40), G = C(() => {
			let e = U.value, t = W.value;
			if (e.length <= t) return e;
			let n = e.slice(0, t), r = Math.max(...[
				"。",
				"；",
				"，",
				"、"
			].map((e) => n.lastIndexOf(e))), i = r >= Math.min(18, Math.floor(t / 2)) ? r + 1 : t, a = e.slice(0, i).replace(/[，、；：\s]+$/, "");
			return `${a}${a.length < e.length ? "…" : ""}`;
		}), te = C(() => {
			let e = V.value;
			if (!e) return "";
			if (e.some((e) => !e.key && e.raw.trim())) return G.value;
			let t = e.map((e) => e.key).filter(Boolean), n = t.length >= 2 && t.every((e) => ["true", "false"].includes(e.toLowerCase()));
			return t.length >= 2 && !n ? t.join(" / ") : G.value;
		}), ne = C(() => !!V.value && U.value.length <= W.value), K = C(() => V.value ? te.value : G.value), re = [
			"EXTRACT_LINK_HUANGUANG_CDK",
			"EXTRACT_LINK_HUANGUANG_PAYMENT_CDK",
			"EXTRACT_LINK_HUANGUANG_XXSYUN_API_KEY",
			"EXTRACT_LINK_PAYMENT_XXSYUN_API_KEY"
		];
		return (t, s) => (i(), A("div", {
			class: S(["config-vue-field", {
				"is-invalid": a.value,
				"is-dirty": e.owner.isDirty(e.field.key),
				"is-switch": B.value,
				"is-readonly": o.value || e.legacy || z.value,
				"is-secret": !!e.field.secret
			}]),
			"data-config-setting": e.field.key
		}, [y("div", vt, [y("div", yt, [y("span", bt, [y("label", {
			for: r.value,
			title: e.field.key
		}, _(e.field.label || e.field.key), 9, xt), e.field.label && e.field.label !== e.field.key ? (i(), A("code", {
			key: 0,
			title: e.field.key
		}, _(e.field.key), 9, St)) : m("", !0)]), ee.value ? (i(), A("span", {
			key: 0,
			class: S(["config-vue-field-status", R.value]),
			role: "status"
		}, _(ee.value), 3)) : m("", !0)]), e.field.help ? (i(), A("p", {
			key: 0,
			id: `${r.value}-help`,
			class: S(["hint", { "is-structured-hint": ne.value }])
		}, [ne.value ? (i(!0), A(h, { key: 0 }, l(V.value, (e, t) => (i(), A("span", {
			key: t,
			class: S(["config-hint-segment", { "is-plain": !e.key }])
		}, [e.key ? (i(), A(h, { key: 0 }, [
			e.leading ? (i(), A("span", wt, _(e.leading), 1)) : m("", !0),
			y("span", Tt, _(e.key), 1),
			s[6] ||= y("span", { class: "config-hint-eq" }, "=", -1),
			y("span", Et, _(e.val), 1)
		], 64)) : (i(), A(h, { key: 1 }, [j(_(e.raw), 1)], 64)), e.sep ? (i(), A("span", Dt, _(e.sep), 1)) : m("", !0)], 2))), 128)) : (i(), A(h, { key: 1 }, [j(_(K.value), 1)], 64))], 10, Ct)) : m("", !0)]), y("div", Ot, [
			e.legacy ? (i(), A("p", kt, "兼容保留")) : z.value ? (i(), A("p", At, _(O(xe)(e.owner.field("CODEX_OAUTH_DRIVER")).find((t) => t.value === e.owner.readField("CODEX_OAUTH_DRIVER"))?.label || e.owner.readField("CODEX_OAUTH_DRIVER")) + " · 由注册主链路统一维护 ", 1)) : (i(), A("fieldset", {
				key: 2,
				disabled: o.value,
				class: S(["config-vue-control-group", {
					"has-multiline": e.field.type === "list_str_multiline",
					"has-secret": !!e.field.secret
				}])
			}, [e.field.key === "SUB2API_MONITOR_GROUP_IDS" && e.actions ? (i(), v(gt, {
				key: 0,
				id: r.value,
				label: e.field.label,
				value: String(n.value ?? ""),
				actions: e.actions,
				onChange: P
			}, null, 8, [
				"id",
				"label",
				"value",
				"actions"
			])) : ["PROXY_POOL_WAIT_TIMEOUT", "SMS_MAX_PRICE"].includes(e.field.key) ? (i(), A("div", Mt, [y("select", {
				id: r.value,
				"data-key": e.field.key,
				value: k.value.mode,
				"aria-label": e.field.key === "SMS_MAX_PRICE" ? "价格上限模式" : "领取等待模式",
				"aria-invalid": !!a.value,
				onChange: s[0] ||= (e) => N(e.target.value)
			}, [e.field.key === "PROXY_POOL_WAIT_TIMEOUT" ? (i(), A(h, { key: 0 }, [s[7] ||= y("option", { value: "continuous" }, "持续等待", -1), s[8] ||= y("option", { value: "timed" }, "限时等待", -1)], 64)) : (i(), A(h, { key: 1 }, [s[9] ||= y("option", { value: "unlimited" }, "不设上限", -1), s[10] ||= y("option", { value: "limited" }, "设上限", -1)], 64))], 40, Nt), M.value ? (i(), A("input", {
				key: 0,
				type: "number",
				value: k.value.raw,
				min: e.field.key === "SMS_MAX_PRICE" ? 0 : 1,
				step: e.field.key === "SMS_MAX_PRICE" ? "0.001" : "1",
				"aria-label": e.field.key === "SMS_MAX_PRICE" ? "短信价格上限" : "限时等待秒数",
				"aria-invalid": !!a.value,
				onInput: s[1] ||= (t) => e.owner.setComposite(e.field.key, {
					mode: k.value.mode,
					raw: t.target.value
				})
			}, null, 40, Pt)) : m("", !0)])) : c.value || d.value || T.value ? (i(), v(tt, {
				key: 2,
				id: r.value,
				"data-key": e.field.key,
				label: e.field.label,
				country: E.value,
				single: T.value,
				disabled: D.value,
				"aria-invalid": !!a.value,
				"aria-describedby": `${r.value}-help ${r.value}-error`,
				values: T.value ? [b.value] : p.value,
				options: x.value,
				"empty-label": e.field.key === "PLAN_CHECK_COUNTRIES" ? "沿用账号注册国家" : e.field.key === "PROXY_POOL_COUNTRIES" ? "未选择额外预热国家" : "未选择",
				onChange: s[2] ||= (e) => T.value ? P(e[0] ?? "") : L(e)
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
			])) : w.value ? (i(), A("select", {
				key: 3,
				id: r.value,
				"data-key": e.field.key,
				value: b.value,
				"aria-label": e.field.label,
				"aria-invalid": !!a.value,
				"aria-describedby": `${r.value}-help ${r.value}-error`,
				disabled: x.value.length === 1 || x.value.every((e) => e.disabled),
				onChange: s[3] ||= (e) => P(e.target.value)
			}, [(i(!0), A(h, null, l(x.value, (e) => (i(), A("option", {
				key: e.value,
				value: e.value,
				disabled: e.disabled,
				title: e.reason
			}, _(e.label) + _(e.disabled && e.reason ? `（${e.reason}）` : ""), 9, It))), 128))], 40, Ft)) : e.field.type === "list_str_multiline" ? (i(), A("textarea", {
				key: 4,
				id: r.value,
				"data-key": e.field.key,
				value: p.value.join("\n"),
				"aria-label": e.field.label,
				"aria-invalid": !!a.value,
				"aria-describedby": `${r.value}-help ${r.value}-error`,
				placeholder: e.field.secret ? "留空保留已有值" : "每行一条，可留空",
				onInput: F
			}, null, 40, Lt)) : e.field.type === "bool" ? (i(), A("label", {
				key: 5,
				class: S(["config-vue-switch", { "is-checked": !!n.value }])
			}, [y("input", {
				id: r.value,
				"data-key": e.field.key,
				type: "checkbox",
				role: "switch",
				checked: !!n.value,
				"aria-label": e.field.label,
				"aria-invalid": !!a.value,
				"aria-describedby": `${r.value}-help ${r.value}-error`,
				onInput: F
			}, null, 40, Rt), y("span", zt, _(n.value ? "已开启" : "已关闭"), 1)], 2)) : (i(), A("input", {
				key: 6,
				id: r.value,
				"data-key": e.field.key,
				type: ["int", "float"].includes(e.field.type) ? "number" : e.field.secret ? "password" : "text",
				value: n.value ?? "",
				min: e.field.range?.min ?? e.field.min,
				max: e.field.range?.max ?? e.field.max,
				step: e.field.type === "int" ? "1" : e.field.type === "float" ? "0.1" : void 0,
				placeholder: e.field.secret ? "留空保留已有值" : "可留空",
				autocomplete: "off",
				"aria-label": e.field.label,
				"aria-invalid": !!a.value,
				"aria-describedby": `${r.value}-help ${r.value}-error`,
				onInput: F,
				onChange: I
			}, null, 40, Bt)), e.field.secret ? (i(), A("button", {
				key: 7,
				type: "button",
				class: "config-vue-secret-clear",
				"aria-label": `明确清除${e.field.label}`,
				onClick: s[4] ||= (t) => e.owner.clearSecret(e.field.key)
			}, " 清除 ", 8, Vt)) : m("", !0)], 10, jt)),
			z.value ? (i(), A("p", Ht, "注册和账号补全共用同一套 Codex OAuth 执行方式，请到注册主链路修改。")) : m("", !0),
			e.field.reason ? (i(), A("p", Ut, _(e.field.reason), 1)) : m("", !0),
			a.value ? (i(), A("p", {
				key: 5,
				id: `${r.value}-error`,
				class: "config-vue-error",
				role: "alert"
			}, _(a.value), 9, Wt)) : m("", !0),
			e.actions && re.includes(e.field.key) ? (i(), v(it, {
				key: 6,
				actions: e.actions,
				"field-key": e.field.key
			}, null, 8, ["actions", "field-key"])) : m("", !0),
			e.actions && e.field.group === "并发控制" && e.field.key !== "GLOBAL_TASK_WORKERS" ? (i(), A("button", {
				key: 7,
				type: "button",
				class: "config-vue-locate-btn",
				onClick: s[5] ||= (t) => e.actions.locateConcurrencyTasks(e.field.key)
			}, " 定位任务 ")) : m("", !0)
		])], 10, _t));
	}
}), Zt = ["data-config-tool", "aria-busy"], Qt = { class: "config-tool-picker-group" }, $t = { class: "config-tool-controls config-tool-controls--roxy" }, en = ["disabled"], tn = ["disabled"], nn = {
	key: 0,
	class: "config-tool-notice",
	role: "status"
}, rn = { class: "config-tool-controls" }, an = ["disabled"], on = {
	key: 2,
	class: "config-tool-head config-tool-head--inline"
}, sn = ["disabled"], cn = { class: "config-tool-controls" }, ln = ["disabled"], un = ["disabled"], dn = { class: "config-tool-facts" }, fn = { class: "config-tool-controls" }, pn = ["disabled"], mn = ["disabled"], hn = { class: "config-tool-controls" }, gn = ["disabled"], _n = ["disabled"], vn = { class: "config-tool-head config-tool-head--inline" }, yn = { class: "config-tool-controls" }, bn = ["disabled"], xn = ["disabled"], Sn = {
	key: 0,
	class: "hint"
}, Cn = {
	key: 1,
	class: "config-tool-notice config-action-error",
	role: "alert"
}, wn = ["disabled"], Tn = {
	key: 2,
	class: "config-migration-preview"
}, En = { class: "config-tool-controls" }, Dn = ["disabled"], On = {
	key: 3,
	class: "config-concurrency-types"
}, kn = { class: "config-concurrency-metrics" }, An = { key: 0 }, jn = { key: 1 }, Mn = ["onClick"], Nn = {
	key: 4,
	class: "config-concurrency-extra"
}, Pn = /*#__PURE__*/ k(/* @__PURE__ */ n({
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
		let t = e, n = C(() => t.actions.states[t.tool]), r = C(() => n.value.loading || n.value.posting), a = (e) => e && typeof e == "object" && !Array.isArray(e) ? e : {}, s = (e, t = "—") => typeof e == "string" || typeof e == "number" ? String(e) : t, c = (e) => Array.isArray(e) ? e.map(a) : [], u = C(() => `${t.owner.readField("ROXY_WORKSPACE_ID") || ""}::${t.owner.readField("ROXY_PROJECT_ID") || ""}`), d = C(() => t.actions.roxyWorkspaces.value.map((e) => ({
			value: `${e.id}::${e.projectId}`,
			label: e.label
		}))), p = C(() => `当前团队：${t.owner.readField("ROXY_WORKSPACE_ID") || "未设置"}`);
		function g(e) {
			let n = e[0] || "", r = t.actions.roxyWorkspaces.value.find((e) => `${e.id}::${e.projectId}` === n);
			r && (t.owner.setField("ROXY_WORKSPACE_ID", r.id), t.owner.setField("ROXY_PROJECT_ID", r.projectId));
		}
		function v() {
			return t.actions.saveRoxySelection(String(t.owner.readField("ROXY_WORKSPACE_ID") || ""), String(t.owner.readField("ROXY_PROJECT_ID") || ""));
		}
		let x = C(() => t.actions.roxyWorkspaces.value.some((e) => `${e.id}::${e.projectId}` === u.value)), S = C(() => t.tool === "roxy" ? ["ROXY_WORKSPACE_ID", "ROXY_PROJECT_ID"].map((e) => t.owner.field(e)).find((e) => e?.readonly || e?.editable === !1) : void 0), w = C(() => S.value ? S.value.reason || "当前部署不可编辑 Roxy 团队与项目。" : ""), T;
		o(() => [t.tool, t.active], ([e, n]) => {
			T && t.actions.setVisible(T, !1), T = e === "sentinel" || e === "concurrency" ? e : void 0, T && t.actions.setVisible(T, n);
		}, { immediate: !0 }), b(() => {
			T && t.actions.setVisible(T, !1);
		});
		let E = C(() => a(n.value.snapshot?.candidate)), D = C(() => a(n.value.snapshot?.builtin)), k = C(() => ({
			not_checked: "尚未检查",
			same: "同当前一致",
			version_changed: "发现新版本",
			content_changed: "同版本内容变化",
			unknown: "暂无法比较"
		})[s(n.value.snapshot?.comparison)] || "暂无法比较"), j = (e) => e === "static_markers_present" ? "通过（未运行验证）" : e === "needs_adaptation" ? "需要适配" : "尚未检查", M = C(() => {
			let e = Number(n.value.snapshot?.last_checked_at);
			return e > 0 && Number.isFinite(e) ? (/* @__PURE__ */ new Date(e * 1e3)).toLocaleString("zh-CN", { hour12: !1 }) : "尚未检查";
		}), N = C(() => c(n.value.snapshot?.types)), P = C(() => [
			"providers",
			"batches",
			"remote_orders"
		].flatMap((e) => c(n.value.snapshot?.[e]).map((e) => ({
			label: s(e.label || e.key || e.id || e.batch_id, "当前"),
			occupied: e.occupied ?? e.active ?? 0,
			limit: e.limit ?? "—"
		})))), F = C(() => t.actions.states.concurrencyPreview), L = (e) => {
			let t = a(e), n = s(t.code || t.reason || e), r = t.occupied != null && t.limit != null ? `（${t.occupied}/${t.limit}）` : "", i = {
				global_capacity: "等待全局空位",
				type_capacity: "等待本类空位",
				batch_capacity: "等待当前批次空位",
				provider_capacity: "等待平台空位",
				account_busy: "账号正由其他任务使用",
				email_busy: "邮箱资源忙碌",
				runtime_not_ready: "执行服务尚未就绪",
				concurrency_policy_migration_required: "等待配置并发迁移策略",
				remote_order_capacity: "等待远端订单名额",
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
		}, [e.tool === "roxy" ? (i(), A(h, { key: 0 }, [
			o[14] ||= y("div", { class: "config-tool-head" }, [y("strong", null, "团队 / 项目选择"), y("p", { class: "hint" }, "获取已保存连接中的团队与项目，选择后单独保存。")], -1),
			y("div", Qt, [o[13] ||= y("span", { class: "config-tool-field-label" }, "团队 / 项目", -1), y("div", $t, [
				f(tt, {
					class: "config-roxy-picker",
					"data-roxy-workspace-picker": "",
					label: "团队 / 项目",
					single: "",
					disabled: r.value || !!w.value,
					values: x.value ? [u.value] : [],
					options: d.value,
					"empty-label": p.value,
					"empty-options-text": "请先点击「获取团队」加载列表",
					placeholder: "搜索团队、项目名称或 ID",
					onChange: g
				}, null, 8, [
					"disabled",
					"values",
					"options",
					"empty-label"
				]),
				y("button", {
					type: "button",
					class: "btn",
					"data-config-action": "load-roxy",
					disabled: r.value || !!w.value,
					onClick: o[0] ||= (t) => e.actions.loadRoxyWorkspaces()
				}, _(n.value.loading ? "正在获取…" : "获取团队"), 9, en),
				y("button", {
					type: "button",
					class: "btn primary",
					"data-config-action": "save-roxy",
					disabled: r.value || !x.value || !!w.value,
					onClick: v
				}, _(n.value.posting ? "正在保存…" : "保存选择"), 9, tn)
			])]),
			w.value ? (i(), A("p", nn, _(w.value), 1)) : m("", !0)
		], 64)) : e.tool === "proxy" ? (i(), A(h, { key: 1 }, [o[15] ||= y("div", { class: "config-tool-head" }, [y("strong", null, "代理供应商本地联调"), y("p", { class: "hint" }, "会实际提取并检测 1 个 IP，可能产生少量流量或配额消耗。API 请求会绕过系统代理。")], -1), y("div", rn, [y("button", {
			type: "button",
			class: "btn",
			"data-config-action": "test-proxy",
			disabled: r.value,
			onClick: o[1] ||= (t) => e.actions.testProxy()
		}, _(r.value ? "正在测试…" : "提取并测试 1 个 IP"), 9, an)])], 64)) : e.tool === "butler" ? (i(), A("div", on, [o[16] ||= y("strong", null, "Email Butler 连接与权限", -1), y("button", {
			type: "button",
			class: "btn",
			"data-config-action": "test-butler",
			disabled: r.value,
			onClick: o[2] ||= (t) => e.actions.testButler()
		}, _(r.value ? "正在检测…" : "测试连接与权限"), 9, sn)])) : e.tool === "sentinel" ? (i(), A(h, { key: 3 }, [
			o[23] ||= y("div", { class: "config-tool-head" }, [y("strong", null, "Sentinel 检查"), y("p", { class: "hint" }, "手动获取候选资源；不自动切换现用版本。")], -1),
			y("div", cn, [y("button", {
				type: "button",
				class: "btn",
				"data-config-action": "check-sentinel",
				disabled: r.value || !!n.value.snapshot?.running,
				onClick: o[3] ||= (t) => e.actions.checkSentinel()
			}, _(n.value.posting || n.value.snapshot?.running ? "检查中…" : "检查 Sentinel 更新"), 9, ln), y("button", {
				type: "button",
				class: "btn",
				disabled: r.value,
				onClick: o[4] ||= (t) => e.actions.refreshSentinel()
			}, "刷新状态", 8, un)]),
			y("dl", dn, [
				y("div", null, [o[17] ||= y("dt", null, "当前内置版本", -1), y("dd", null, _(s(D.value.version, "读取后显示")), 1)]),
				y("div", null, [o[18] ||= y("dt", null, "发现版本", -1), y("dd", null, _(s(E.value.version, "尚未发现")), 1)]),
				y("div", null, [o[19] ||= y("dt", null, "上次检查时间", -1), y("dd", null, _(M.value), 1)]),
				y("div", null, [o[20] ||= y("dt", null, "版本比较", -1), y("dd", null, _(k.value), 1)]),
				y("div", null, [o[21] ||= y("dt", null, "generic 静态检查", -1), y("dd", null, _(j(E.value.generic_status)), 1)]),
				y("div", null, [o[22] ||= y("dt", null, "Proto2 静态检查", -1), y("dd", null, _(j(E.value.proto2_status)), 1)])
			])
		], 64)) : e.tool === "sub2api" ? (i(), A(h, { key: 4 }, [o[24] ||= y("div", { class: "config-tool-head" }, [y("strong", null, "Sub2API 同步与巡检"), y("p", { class: "hint" }, "使用已保存配置检查远端异常账号；巡检开关、间隔和冷却在「系统与维护 → 定时任务 → Sub2API 同步与异常巡检」维护，巡检范围在本页「巡检范围」维护。修复进度可在任务中心查看。")], -1), y("div", fn, [y("button", {
			type: "button",
			class: "btn",
			disabled: r.value,
			onClick: o[5] ||= (t) => e.actions.refreshSub2Api()
		}, "查看状态", 8, pn), y("button", {
			type: "button",
			class: "btn",
			"data-config-action": "check-sub2api",
			disabled: r.value,
			onClick: o[6] ||= (t) => e.actions.checkSub2Api()
		}, " 立即巡检 ", 8, mn)])], 64)) : e.tool === "c2a" ? (i(), A(h, { key: 5 }, [o[25] ||= y("div", { class: "config-tool-head" }, [y("strong", null, "C2A 同步与巡检"), y("p", { class: "hint" }, "立即巡检使用已保存的 C2A 配置；巡检开关、间隔和冷却在「系统与维护 → 定时任务 → C2A 异常巡检」维护。扫描和修复任务可在任务中心查看。")], -1), y("div", hn, [y("button", {
			type: "button",
			class: "btn",
			disabled: r.value,
			onClick: o[7] ||= (t) => e.actions.refreshC2a()
		}, "查看状态", 8, gn), y("button", {
			type: "button",
			class: "btn",
			"data-config-action": "check-c2a",
			disabled: r.value,
			onClick: o[8] ||= (t) => e.actions.checkC2a()
		}, " 立即巡检 ", 8, _n)])], 64)) : e.tool === "concurrency" ? (i(), A(h, { key: 6 }, [
			y("div", vn, [o[26] ||= y("strong", null, "并发运行状态", -1), y("div", yn, [y("button", {
				type: "button",
				class: "btn",
				disabled: r.value,
				onClick: o[9] ||= (t) => e.actions.refreshConcurrency()
			}, "刷新状态", 8, bn), y("button", {
				type: "button",
				class: "btn",
				disabled: r.value,
				onClick: o[10] ||= (t) => e.actions.refreshConcurrency({ details: !0 })
			}, " 查看附加限制 ", 8, xn)])]),
			n.value.snapshot ? (i(), A("p", Sn, " 部署范围 " + _(s(a(n.value.snapshot.scope).label || n.value.snapshot.scope, "当前部署")) + " · 策略版本 " + _(s(n.value.snapshot.policy_revision)) + " · 观察时间 " + _(O(I)(n.value.snapshot.observed_at)), 1)) : m("", !0),
			o[27] ||= y("p", { class: "config-section-v2-subhelp" }, " 各类型上限是上限，不预留配额，合计可以超过全局。内部同步刷新 AT、查套餐与后处理归属巡检、提链或注册父任务，复用父任务许可；独立子任务按实际动作重新排队。 ", -1),
			F.value.error ? (i(), A("div", Cn, [y("span", null, _(F.value.error), 1), y("button", {
				type: "button",
				class: "btn",
				disabled: F.value.loading,
				onClick: o[11] ||= (t) => e.actions.loadConcurrencyPreview()
			}, " 重试迁移预览 ", 8, wn)])) : m("", !0),
			F.value.snapshot?.migration_required || n.value.snapshot?.migration_required ? (i(), A("div", Tn, [
				y("p", null, "新策略需要完整保存。历史账号池上限：" + _(s(F.value.snapshot?.legacy_account_workers, "未记录")), 1),
				(i(!0), A(h, null, l(Array.isArray(F.value.snapshot?.notes) ? F.value.snapshot.notes : [], (e, t) => (i(), A("p", { key: t }, _(s(e, "")), 1))), 128)),
				y("div", En, [y("button", {
					type: "button",
					class: "btn",
					disabled: !F.value.snapshot,
					onClick: o[12] ||= (t) => e.actions.applyConcurrencyPreview()
				}, " 填入迁移建议 ", 8, Dn)])
			])) : m("", !0),
			N.value.length ? (i(), A("ul", On, [(i(!0), A(h, null, l(N.value, (t) => (i(), A("li", { key: s(t.key) }, [y("div", null, [
				y("strong", null, _(s(t.label || t.key)), 1),
				y("span", kn, " 占用 " + _(t.occupied ?? 0) + " / " + _(t.limit ?? "—") + " · 排队 " + _(t.queued ?? 0) + _(t.draining ? " · 等待现有任务结束" : ""), 1),
				Number(e.owner.readField(s(t.config_key))) > Number(a(n.value.snapshot?.global).limit) ? (i(), A("small", An, " 当前实际最多受全局 " + _(a(n.value.snapshot?.global).limit) + " 限制；保存后的类型值仍会保留。 ", 1)) : m("", !0),
				Array.isArray(t.blocked_by) && t.blocked_by.length ? (i(), A("small", jn, _(t.blocked_by.map(L).join("；")), 1)) : m("", !0)
			]), y("button", {
				type: "button",
				class: "btn",
				onClick: (n) => e.actions.locateConcurrencyTasks(s(t.config_key || t.key))
			}, " 定位任务 ", 8, Mn)]))), 128))])) : m("", !0),
			P.value.length ? (i(), A("ul", Nn, [(i(!0), A(h, null, l(P.value, (e, t) => (i(), A("li", { key: t }, _(e.label) + "：" + _(e.occupied) + " / " + _(e.limit), 1))), 128))])) : m("", !0),
			o[28] ||= y("details", { class: "config-concurrency-details-v2" }, [
				y("summary", null, "业务附加限制与计量说明"),
				y("p", { class: "hint" }, " 注册批次并发填写正整数，提链批次与平台保留 1–50；它们与全局、类型限制同时生效。XXSYUN 未结束订单名额在远端等待时仍占用，本地查询间隔不占执行槽。调试保留、停止清理和已预约执行仍计入占用。 "),
				y("p", { class: "hint" }, " 账号补全等待独立子任务时不重复占全局槽；HME 合并扫描按一个扫描 Run 计数；邮箱导入按实际远端交接调用计数。Sub2API 远端账号并发属性在服务集成中维护。 ")
			], -1)
		], 64)) : m("", !0)], 8, Zt));
	}
}), [["__scopeId", "data-v-c58479cd"]]), Fn = {
	key: 0,
	class: "config-vue-banner",
	role: "status"
}, In = {
	key: 1,
	class: "config-vue-banner config-vue-error",
	role: "status"
}, Ln = {
	key: 2,
	class: "config-vue-error-summary",
	role: "alert",
	tabindex: "-1"
}, Rn = ["onClick"], zn = { class: "config-vue-layout" }, Bn = {
	key: 0,
	class: "config-vue-content"
}, Vn = { class: "config-vue-content-header" }, Hn = ["aria-label"], Un = [
	"data-config-domain-v2",
	"aria-pressed",
	"onClick"
], Wn = ["aria-label"], Gn = [
	"data-config-subsection",
	"aria-pressed",
	"onClick"
], Kn = ["data-config-section"], qn = {
	key: 0,
	class: "config-vue-table-card"
}, Jn = { class: "config-vue-pool-rules" }, Yn = {
	key: 1,
	class: "config-vue-subblock config-vue-subblock--inputs"
}, Xn = { class: "config-vue-input-card" }, Zn = { class: "config-vue-field" }, Qn = { class: "config-vue-field-control" }, $n = {
	key: 0,
	class: "config-vue-subblock config-vue-subblock--switches"
}, er = { class: "config-vue-switch-grid" }, tr = {
	key: 1,
	class: "config-vue-subblock config-vue-subblock--inputs"
}, nr = { class: "config-vue-input-card" }, rr = ["open"], ir = { class: "config-vue-advanced-body" }, ar = {
	key: 0,
	class: "config-vue-subblock config-vue-subblock--switches"
}, or = { class: "config-vue-switch-grid" }, sr = {
	key: 1,
	class: "config-vue-subblock config-vue-subblock--inputs"
}, cr = { class: "config-vue-input-card" }, lr = { key: 0 }, ur = {
	key: 1,
	class: "config-vue-subblock config-vue-subblock--switches"
}, dr = { class: "config-vue-switch-grid" }, fr = {
	key: 2,
	class: "config-vue-subblock config-vue-subblock--inputs"
}, pr = { class: "config-vue-input-card" }, mr = {
	key: 4,
	class: "hint config-vue-section-note"
}, hr = {
	key: 5,
	class: "hint config-vue-section-note"
}, gr = {
	key: 3,
	class: "config-vue-savebar"
}, _r = {
	class: "config-vue-save-state",
	role: "status",
	"aria-live": "polite"
}, vr = { key: 0 }, yr = { key: 1 }, br = { class: "config-vue-save-actions" }, xr = ["disabled"], Sr = ["disabled"], Cr = /* @__PURE__ */ n({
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
	setup(e, { expose: n }) {
		let r = e, a = g(""), s = d({
			menu: "",
			domain: "",
			section: ""
		}), p = g(), x = {}, S = {}, w = C(() => !!a.value.trim()), T = C(() => be(s.menu, r.owner.fields.value)), E = C(() => De(s.domain, r.owner.fields.value)), O = C(() => Me(r.owner, s, w.value)), k = C(() => Pe(s.domain, O.value)), j = /* @__PURE__ */ new Set([
			"PROXY_POOL_SOURCE",
			"PROXY_POOL_DEFAULT_COUNTRY",
			"PROXY_POOL",
			...["PROXY_1024_", "PROXY_711_"].flatMap((e) => [
				"API_URL",
				"PROTOCOL",
				"SESSION_MINUTES"
			].map((t) => `${e}${t}`))
		]), M = C(() => O.value.filter((e) => j.has(e.key))), N = C(() => O.value.filter((e) => !j.has(e.key)));
		function P(e, t = !1) {
			return e.type === "bool" && !t && e.key !== "ACCOUNT_CODEX_DRIVER";
		}
		function F(e, t = !1) {
			let n = [], r = [];
			for (let i of e) P(i, t) ? n.push(i) : r.push(i);
			return {
				switches: n,
				inputs: r
			};
		}
		let I = C(() => F(M.value)), L = C(() => F(N.value)), ee = C(() => {
			let e = s.domain === "代理与网络" && s.section === "高级兼容";
			return k.value.map((t) => ({
				title: t.title,
				legacy: e,
				...F(t.fields, e)
			}));
		}), R = C(() => we(r.owner.fields.value)), z = C(() => R.value.filter((e) => r.owner.readField(e.enabledKey) === !0).map((e) => e.value)), B = C(() => Object.entries(r.owner.fieldErrors)), H = C(() => s.domain === "RoxyBrowser" ? "roxy" : s.domain === "代理与网络" && s.section === "代理来源" && r.owner.readField("PROXY_POOL_SOURCE") !== "manual" ? "proxy" : s.domain === "邮箱 / OTP" && s.section === "Email Butler" ? "butler" : s.domain === "通用配置" ? "sentinel" : s.domain === "Sub2API" ? "sub2api" : s.domain === "C2A" ? "c2a" : s.domain === "并发控制" ? "concurrency" : null);
		function U() {
			try {
				localStorage.setItem(fe, s.domain || s.menu);
			} catch {}
		}
		function W() {
			t(() => {
				let e = p.value?.querySelector(".config-vue-content"), t = !!(e?.scrollTop || e?.scrollLeft || window.scrollY || window.scrollX || document.documentElement.scrollTop);
				e && (e.scrollTop = 0, e.scrollLeft = 0), t && window.scrollTo({
					top: 0,
					left: 0,
					behavior: "auto"
				});
			});
		}
		function G(e) {
			let t = Oe(e, r.owner.fields.value);
			V[e] && x[t.menu] && (t.domain = x[t.menu]), t.section = S[t.domain] || De(t.domain, r.owner.fields.value)[0] || "", Object.assign(s, t), U(), W();
		}
		function te(e) {
			s.domain = e, x[s.menu] = e, s.section = S[e] || De(e, r.owner.fields.value)[0] || "", U(), W();
		}
		function ne(e) {
			s.section = e, S[s.domain] = e, W();
		}
		function K(e) {
			a.value = e;
			let t = je(e, r.owner.fields.value, s.menu);
			!t || s.menu === t.menu && s.domain === t.domain && s.section === t.section || (Object.assign(s, t), W());
		}
		function re(e) {
			for (let t of R.value) r.owner.setField(t.enabledKey, e.includes(t.value));
		}
		async function ie(e) {
			let n = r.owner.field(e);
			if (!n) return;
			a.value.trim() && !Ae(n, r.owner.fields.value).includes(a.value.trim().toLowerCase()) && (a.value = ""), Object.assign(s, ke(n, r.owner.fields.value)), U(), await t();
			let i = Array.from(p.value?.querySelectorAll("[data-config-setting]") || []).find((t) => t.dataset.configSetting === e);
			i?.querySelectorAll("details").forEach((e) => {
				e.open = !0;
			});
			let o = i?.closest("details");
			o && (o.open = !0);
			let c = i?.querySelector("input:not([type=hidden]),select,textarea,summary,button");
			c?.focus(), c?.scrollIntoView?.({ block: "nearest" });
		}
		function ae() {
			r.owner.dirtyCount.value && window.confirm("确定撤销全部未保存的配置修改？") && r.owner.reset();
		}
		function oe(e) {
			r.owner.dirtyCount.value && (e.preventDefault(), e.returnValue = "");
		}
		async function se() {
			let e = await r.owner.saveAll({ notify: r.notify });
			if (e.status === "validation-error") {
				let t = Object.keys(e.fields || {})[0];
				t && r.owner.navigateField(t);
			}
		}
		o(() => r.owner.navigationTarget.value, (e) => {
			e && ie(e.key);
		}), o(() => r.active, (e) => r.actions.setPageActive(e), { immediate: !0 }), b(() => {
			r.actions.setPageActive(!1), window.removeEventListener("beforeunload", oe);
		}), o(() => r.owner.fields.value, () => {
			let e = ye(r.owner.fields.value);
			if (e.length) {
				if (!s.menu) {
					let t = "";
					try {
						t = localStorage.getItem("gpt_console_config_group") || "";
					} catch {}
					Object.assign(s, Oe(t || e[0], r.owner.fields.value));
				}
				e.includes(s.menu) || Object.assign(s, Oe(e[0], r.owner.fields.value)), T.value.includes(s.domain) || (s.domain = T.value[0] || s.menu), E.value.includes(s.section) || (s.section = E.value[0] || "");
			}
		}, { immediate: !0 }), u(() => {
			window.addEventListener("beforeunload", oe), r.owner.initialize().catch(() => {}), r.actions.loadExtractTypes();
		}), n({
			open: G,
			focusField: ie
		});
		let ce = [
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
		];
		return (t, n) => (i(), A("div", {
			ref_key: "root",
			ref: p,
			class: "config-vue-page"
		}, [
			e.owner.loading.value ? (i(), A("p", Fn, "正在读取配置…")) : m("", !0),
			e.owner.refreshError.value ? (i(), A("p", In, [y("span", null, _(e.owner.refreshError.value), 1), y("button", {
				type: "button",
				onClick: n[0] ||= (t) => e.owner.refresh({ force: !0 })
			}, "重新读取配置")])) : m("", !0),
			B.value.length ? (i(), A("div", Ln, [y("strong", null, "请检查 " + _(B.value.length) + " 项配置，草稿已保留", 1), y("ul", null, [(i(!0), A(h, null, l(B.value, ([t, n]) => (i(), A("li", { key: t }, [y("button", {
				type: "button",
				onClick: (n) => e.owner.navigateField(t)
			}, _(e.owner.field(t)?.label || t) + "：" + _(n), 9, Rn)]))), 128))])])) : m("", !0),
			y("div", zn, [f(Ge, {
				owner: e.owner,
				active: s.menu,
				query: a.value,
				onSelect: G,
				onSearch: K
			}, null, 8, [
				"owner",
				"active",
				"query"
			]), s.domain ? (i(), A("div", Bn, [y("header", Vn, [
				y("h2", null, _(T.value.length > 1 ? s.menu : s.domain === "注册与账号" ? "查询套餐" : s.domain), 1),
				c(y("div", {
					class: "config-vue-tabs config-vue-domains",
					role: "group",
					"aria-label": `${s.menu}配置领域`
				}, [(i(!0), A(h, null, l(T.value, (e) => (i(), A("button", {
					key: e,
					type: "button",
					"data-config-domain-v2": e,
					"aria-pressed": s.domain === e,
					onClick: (t) => te(e)
				}, _(e === "注册与账号" ? "查询套餐" : e), 9, Un))), 128))], 8, Hn), [[D, T.value.length > 1]]),
				E.value.length ? (i(), A("div", {
					key: 0,
					class: "config-vue-tabs config-vue-subsections",
					role: "group",
					"aria-label": `${s.domain}配置分类`
				}, [(i(!0), A(h, null, l(E.value, (e) => (i(), A("button", {
					key: e,
					type: "button",
					"data-config-subsection": e,
					"aria-pressed": s.section === e,
					onClick: (t) => ne(e)
				}, _(e), 9, Gn))), 128))], 8, Wn)) : m("", !0)
			]), y("section", {
				class: "config-vue-editor",
				"data-config-section": s.domain
			}, [
				s.domain === "代理与网络" && s.section === "任务用池" ? (i(), A("div", qn, [y("table", Jn, [
					n[1] ||= y("caption", null, "任务用池规则", -1),
					n[2] ||= y("thead", null, [y("tr", null, [
						y("th", null, "任务"),
						y("th", null, "国家需求"),
						y("th", null, "领取规则")
					])], -1),
					y("tbody", null, [(i(), A(h, null, l(ce, (e) => y("tr", { key: e[0] }, [(i(!0), A(h, null, l(e, (e) => (i(), A("td", { key: e }, _(e), 1))), 128))])), 64))])
				])])) : m("", !0),
				s.domain === "提链" && s.section === "通用配置" ? (i(), A("div", Yn, [y("div", Xn, [y("div", Zn, [n[3] ||= y("div", { class: "config-vue-field-copy" }, [y("div", { class: "config-vue-field-name" }, [y("label", null, "启用平台")]), y("p", { class: "hint" }, "选择允许在提链工作台中使用的平台；取消选择不会清除该平台的地址或 CDK。")], -1), y("div", Qn, [f(tt, {
					label: "启用平台",
					values: z.value,
					options: R.value,
					onChange: re
				}, null, 8, ["values", "options"])])])])])) : m("", !0),
				s.domain === "代理与网络" && s.section === "代理来源" ? (i(), A(h, { key: 2 }, [
					I.value.switches.length ? (i(), A("div", $n, [y("div", er, [(i(!0), A(h, null, l(I.value.switches, (t) => (i(), v(Xt, {
						key: t.key,
						owner: e.owner,
						field: t,
						actions: e.actions
					}, null, 8, [
						"owner",
						"field",
						"actions"
					]))), 128))])])) : m("", !0),
					I.value.inputs.length ? (i(), A("div", tr, [y("div", nr, [(i(!0), A(h, null, l(I.value.inputs, (t) => (i(), v(Xt, {
						key: t.key,
						owner: e.owner,
						field: t,
						actions: e.actions
					}, null, 8, [
						"owner",
						"field",
						"actions"
					]))), 128))])])) : m("", !0),
					N.value.length ? (i(), A("details", {
						key: 2,
						class: "config-vue-source-advanced",
						open: w.value
					}, [n[4] ||= y("summary", null, "高级提取与检测参数", -1), y("div", ir, [L.value.switches.length ? (i(), A("div", ar, [y("div", or, [(i(!0), A(h, null, l(L.value.switches, (t) => (i(), v(Xt, {
						key: t.key,
						owner: e.owner,
						field: t,
						actions: e.actions
					}, null, 8, [
						"owner",
						"field",
						"actions"
					]))), 128))])])) : m("", !0), L.value.inputs.length ? (i(), A("div", sr, [y("div", cr, [(i(!0), A(h, null, l(L.value.inputs, (t) => (i(), v(Xt, {
						key: t.key,
						owner: e.owner,
						field: t,
						actions: e.actions
					}, null, 8, [
						"owner",
						"field",
						"actions"
					]))), 128))])])) : m("", !0)])], 8, rr)) : m("", !0)
				], 64)) : (i(!0), A(h, { key: 3 }, l(ee.value, (t) => (i(), A("div", {
					key: t.title,
					class: "config-vue-setting-group"
				}, [
					t.title ? (i(), A("h3", lr, _(t.title), 1)) : m("", !0),
					t.switches.length ? (i(), A("div", ur, [y("div", dr, [(i(!0), A(h, null, l(t.switches, (n) => (i(), v(Xt, {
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
					]))), 128))])])) : m("", !0),
					t.inputs.length ? (i(), A("div", fr, [y("div", pr, [(i(!0), A(h, null, l(t.inputs, (n) => (i(), v(Xt, {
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
					]))), 128))])])) : m("", !0)
				]))), 128)),
				s.domain === "邮箱 / OTP" && s.section === "iCloud 隐藏邮箱" ? (i(), A("p", mr, " 隐藏邮箱的创建、状态与管理请在邮箱服务（Email Butler）中完成。本页只维护已导入与历史邮箱的固定收件连接。 ")) : m("", !0),
				s.domain === "注册调试" ? (i(), A("p", hr, " “调试模式”仍是单个注册批次的现场保留开关，本页只控制失败诊断、保留时长和抓包预算。 ")) : m("", !0),
				H.value ? (i(), v(Pn, {
					key: H.value,
					owner: e.owner,
					actions: e.actions,
					tool: H.value,
					active: e.active
				}, null, 8, [
					"owner",
					"actions",
					"tool",
					"active"
				])) : m("", !0)
			], 8, Kn)])) : m("", !0)]),
			e.owner.dirtyCount.value > 0 || e.owner.saving.value ? (i(), A("div", gr, [y("div", _r, [y("strong", null, _(B.value.length ? "请检查标记的配置项" : e.owner.saving.value ? "正在保存配置…" : `${e.owner.dirtyCount.value} 项待保存`), 1), B.value.length ? (i(), A("span", vr, "请修正标红项后重新保存")) : e.owner.dirtyCount.value ? (i(), A("span", yr, "草稿仅保留在当前页面，点击右侧按钮保存全部修改")) : m("", !0)]), y("div", br, [y("button", {
				type: "button",
				disabled: !e.owner.dirtyCount.value || e.owner.saving.value,
				onClick: ae
			}, "撤销修改", 8, xr), y("button", {
				type: "button",
				class: "primary",
				disabled: !e.owner.dirtyCount.value || e.owner.saving.value,
				onClick: se
			}, _(e.owner.saving.value ? "正在保存…" : "保存全部配置"), 9, Sr)])])) : m("", !0)
		], 512));
	}
}), J = class extends Error {
	status;
	code;
	fields;
	constructor(e, t, n = "", r = {}) {
		super(e), this.status = t, this.code = n, this.fields = r, this.name = "ConfigApiError";
	}
}, wr = (e) => e && typeof e == "object" && !Array.isArray(e) ? e : {}, Tr = (e) => JSON.parse(JSON.stringify(e));
function Er(e) {
	if (!Array.isArray(e)) throw new J("配置字段响应格式无效", 0, "config_schema_invalid");
	let t = /* @__PURE__ */ new Set();
	return e.map((e) => {
		let n = wr(e);
		if (typeof n.key != "string" || !n.key || typeof n.type != "string" || t.has(n.key)) throw new J("配置字段响应格式无效", 0, "config_schema_invalid");
		t.add(n.key);
		let r = Tr({
			...n,
			group: String(n.group || "其他"),
			label: String(n.label || n.key)
		});
		return r.secret && (r.value = "", "configured_value" in r && (r.configured_value = ""), "published_effective_value" in r && (r.published_effective_value = ""), delete r.default), r;
	});
}
function Dr(e = fetch) {
	let t = 0, n = null, r = null;
	async function i(t, n) {
		let r = await e(t, {
			credentials: "same-origin",
			...n
		});
		if (!(r.headers.get("content-type") || "").includes("application/json")) throw new J(r.status === 401 || r.redirected ? "登录已失效，请重新登录后刷新。" : "配置接口返回了非 JSON 响应", r.status);
		let i;
		try {
			i = await r.json();
		} catch {
			throw new J("配置接口返回了无效 JSON", r.status);
		}
		let a = wr(i);
		if (!r.ok || a.ok === !1) {
			let e = wr(a.error), t = {};
			for (let [n, r] of Object.entries(wr(a.fields || e.fields))) typeof r == "string" && (t[n] = r);
			throw new J(typeof a.error == "string" ? a.error : String(e.message || a.message || `请求失败（HTTP ${r.status}）`), r.status, String(e.code || a.code || a.error_code || ""), t);
		}
		return i;
	}
	function a() {
		t++, n = null, r = null;
	}
	return {
		async getSchema(e = {}) {
			if (e.signal?.aborted) throw new DOMException("读取已取消", "AbortError");
			if (r?.generation === t) return Tr(await r.promise);
			if (!e.force && n && Date.now() - n.at < 3e4) return Tr(n.fields);
			let a = t, o = i("/api/config", { signal: e.signal }).then((e) => {
				let r = Er(e);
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
				return Tr(await o);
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
			if (!t || typeof t != "object" || Array.isArray(t) || !Array.isArray(wr(t).updated) || !wr(t).updated.every((e) => typeof e == "string")) throw new J("配置保存响应格式无效", 0, "config_save_response_invalid");
			return a(), t;
		},
		invalidate: a
	};
}
// src/features/config/configState.ts
function Or(e, t) {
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
function kr(e, t) {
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
function Ar(e) {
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
var Y = (e) => e === void 0 ? e : JSON.parse(JSON.stringify(e)), jr = (e, t) => JSON.stringify(e) === JSON.stringify(t);
function Mr(t) {
	let n = T(Er(t.initialFields || [])), r = d({}), i = d({}), a = g(!1), o = g(!1), s = g(""), c = g(""), l = g(null), u = g(null), f = /* @__PURE__ */ new Map(), p = /* @__PURE__ */ new Set(), m = /* @__PURE__ */ new Set(), h = !1, _ = 0, v = 0, y = null, b = /* @__PURE__ */ new Set(), x = C(() => new Map(n.value.map((e) => [e.key, e]))), S = C(() => Object.keys(r)), w = C(() => S.value.length), E = (e) => x.value.get(e), D = (e) => {
		let t = (f.get(e) || 0) + 1;
		return f.set(e, t), t;
	};
	function O(e, t = "effective") {
		return Y(t === "effective" && r[e] ? r[e].value : E(e)?.value);
	}
	function k(e) {
		let t = E(e);
		if (!t) throw Error(`未知配置字段：${e}`);
		return t;
	}
	function A(e) {
		return Y(r[e]?.secret || { mode: "retain" });
	}
	function j(e, t) {
		if (h) return;
		let n = k(e);
		if (!n.secret) throw Error(`字段不是密钥：${e}`);
		let a = D(e);
		if (n.group !== "并发控制" && Object.keys(i).forEach((e) => delete i[e]), delete i[e], t.mode === "retain") {
			delete r[e];
			return;
		}
		let o = t.mode === "clear" ? n.type === "list_str_multiline" ? [] : "" : Y(t.value);
		r[e] = {
			value: o,
			generation: a,
			secret: Y(t)
		};
	}
	function M(e, t, n = {}) {
		if (h) return;
		let a = k(e);
		if (a.group !== "并发控制" && Object.keys(i).forEach((e) => delete i[e]), a.secret) {
			j(e, t === null || typeof t == "string" && t.trim() === "" || Array.isArray(t) && !t.length ? { mode: "retain" } : {
				mode: "set",
				value: Y(t)
			});
			return;
		}
		let o = D(e);
		delete i[e];
		let s = !!n.force || !!r[e]?.forced;
		!s && !b.has(e) && jr(t, a.value) ? delete r[e] : r[e] = {
			value: Y(t),
			generation: o,
			forced: s
		};
	}
	function N(e, t) {
		if (h) return;
		k(e);
		let n;
		n = e === "PROXY_POOL_WAIT_TIMEOUT" ? t.mode === "timed" ? t.raw.trim() === "" ? null : Number(t.raw) : 0 : e === "SMS_MAX_PRICE" ? t.mode === "limited" ? t.raw : "" : t.raw;
		let a = D(e);
		k(e).group !== "并发控制" && Object.keys(i).forEach((e) => delete i[e]), delete i[e], r[e] = {
			value: n,
			generation: a,
			composite: Y(t)
		};
	}
	function P(e = S.value) {
		for (let t of e) D(t), delete r[t], delete i[t];
		s.value = "";
	}
	function F(e) {
		u.value = {
			key: e,
			generation: ++v
		}, t.onNavigateField?.(e);
	}
	async function I(e = {}) {
		if (h) return;
		let r = ++_, i = new AbortController();
		m.add(i), a.value = !0;
		try {
			let a = await t.api.getSchema({
				...e,
				signal: i.signal
			});
			if (h || r !== _ || i.signal.aborted) return;
			n.value = Er(a), c.value = "";
		} catch (e) {
			if (!h && r === _ && !i.signal.aborted) throw c.value = "配置读取失败，当前草稿已保留", e;
		} finally {
			m.delete(i), r === _ && (a.value = !1);
		}
	}
	async function ee() {
		if (!(h || n.value.length)) return y ||= I().finally(() => {
			y = null;
		}), y;
	}
	function R(e) {
		let i = {
			...kr(e, n.value),
			...t.validate?.(e, n.value)
		};
		for (let t of Object.keys(e)) {
			let e = r[t]?.composite;
			e && (t === "PROXY_POOL_WAIT_TIMEOUT" && e.mode === "timed" && (!e.raw.trim() || !Number.isFinite(Number(e.raw)) || Number(e.raw) <= 0) && (i[t] = "请填写限时等待秒数，或切换为持续等待"), t === "SMS_MAX_PRICE" && e.mode === "limited" && (!e.raw.trim() || !Number.isFinite(Number(e.raw)) || Number(e.raw) < 0) && (i[t] = "请填写短信价格上限，或切换为不设上限"));
		}
		return i;
	}
	function z(e) {
		Object.assign(i, e);
		let t = Object.keys(e)[0];
		t && F(t);
	}
	async function B(e, a = {}) {
		if (h) return { status: "disposed" };
		if (o.value) return { status: "busy" };
		let c = /* @__PURE__ */ new Map(), u = {};
		for (let t of e) r[t] && (c.set(t, Y(r[t])), u[t] = Y(r[t].value));
		if (!c.size) return { status: "noop" };
		let d = R(u);
		if (Object.keys(d).length) return z(d), {
			status: "validation-error",
			fields: d
		};
		o.value = !0, s.value = "", b = new Set(c.keys());
		let m = (e, n) => {
			a.notify !== !1 && L(e, { tone: n }, a.notify ?? t.notify);
		};
		try {
			let e = await t.api.save(u);
			if (h) return { status: "disposed" };
			_++;
			let a = Or(e, [...c.keys()]), o = new Set(a.savedKeys);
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
					value: Y(t.value),
					configured_value: Y(t.value)
				};
			});
			for (let [e, t] of c) o.has(e) && f.get(e) === t.generation && (delete r[e], delete i[e]);
			t.api.invalidate(), l.value = a;
			try {
				await I({ force: !0 });
			} catch {
				a.refreshFailed = !0, l.value = { ...a };
			}
			if (!h) {
				let e = Ar(a);
				m(e.message, e.tone);
				let t = {
					keys: a.savedKeys,
					receipt: Y(a),
					fields: Y(n.value)
				};
				for (let e of p) try {
					e(t);
				} catch {}
			}
			return {
				status: "saved",
				receipt: Y(a)
			};
		} catch (e) {
			if (h) return { status: "disposed" };
			let t = e instanceof J ? e.fields : {};
			if (Object.keys(t).length) {
				let e = Object.fromEntries(Object.entries(t).filter(([e]) => {
					let t = c.get(e);
					return !t || f.get(e) === t.generation;
				}));
				return z(e), {
					status: "validation-error",
					fields: Y(e)
				};
			}
			let n = e instanceof J ? e.message : "配置保存失败，草稿已保留";
			return s.value = n, m(n, "error"), { status: "error" };
		} finally {
			o.value = !1, b = /* @__PURE__ */ new Set();
		}
	}
	async function V(e) {
		if (h) return { status: "disposed" };
		if (o.value) return { status: "busy" };
		if (Array.isArray(e)) return B(e, { notify: !1 });
		for (let [t, n] of Object.entries(e)) M(t, n, { force: !0 });
		return B(Object.keys(e), { notify: !1 });
	}
	function H() {
		h = !0, _++;
		for (let e of m) e.abort();
		m.clear(), p.clear();
		for (let e of Object.keys(r)) delete r[e];
		a.value = !1;
	}
	return {
		fields: n,
		dirtyKeys: S,
		dirtyCount: w,
		fieldErrors: e(i),
		loading: a,
		saving: o,
		error: s,
		refreshError: c,
		receipt: l,
		navigationTarget: u,
		field: E,
		readField: O,
		isDirty: (e) => !!r[e],
		secretDraft: A,
		readComposite: (e) => Y(r[e]?.composite),
		setField: M,
		setSecret: j,
		clearSecret: (e) => j(e, { mode: "clear" }),
		setComposite: N,
		reset: P,
		initialize: ee,
		refresh: I,
		saveAll: (e) => B(S.value, e),
		saveSubset: V,
		navigateField: F,
		subscribeSaved(e) {
			return p.add(e), () => p.delete(e);
		},
		dispose: H
	};
}
// src/features/config/configActions.ts
var Nr = [
	"extractTypes",
	"roxy",
	"proxy",
	"butler",
	"huanguangExtraction",
	"huanguangPayment",
	"huanguangXxsyun",
	"xxsyunBalance",
	"sentinel",
	"sub2api",
	"c2a",
	"concurrency",
	"concurrencyPreview",
	"sub2apiGroups"
], Pr = /* @__PURE__ */ new Set([
	"sentinel",
	"sub2api",
	"c2a",
	"proxy"
]), Fr = {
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
	butler: ["EMAIL_BUTLER_API_BASE", "EMAIL_BUTLER_API_KEY"],
	huanguangExtraction: ["EXTRACT_LINK_HUANGUANG_CDK", "EXTRACT_LINK_HUANGUANG_API_BASE"],
	huanguangPayment: ["EXTRACT_LINK_HUANGUANG_PAYMENT_CDK", "EXTRACT_LINK_HUANGUANG_API_BASE"],
	huanguangXxsyun: ["EXTRACT_LINK_HUANGUANG_XXSYUN_API_KEY", "EXTRACT_LINK_HUANGUANG_API_BASE"],
	xxsyunBalance: ["EXTRACT_LINK_PAYMENT_XXSYUN_API_KEY", "EXTRACT_LINK_PAYMENT_XXSYUN_API_BASE"]
};
function X(e) {
	return e && typeof e == "object" && !Array.isArray(e) ? e : {};
}
function Z(e, t = "") {
	return typeof e == "string" || typeof e == "number" ? String(e).slice(0, 1e3) : t;
}
function Ir(e) {
	return typeof e == "string" ? e.trim() : "";
}
function Q(e) {
	return Array.isArray(e) ? e : [];
}
function Lr(e) {
	return typeof e == "number" && Number.isFinite(e) && e >= 0;
}
function $(e) {
	return Number.isSafeInteger(e) && Number(e) >= 0;
}
function Rr() {
	throw { code: "invalid_response" };
}
function zr(e) {
	return {
		method: "POST",
		headers: { "Content-Type": "application/json" },
		body: JSON.stringify(e)
	};
}
function Br(e, t = !1, n = "CDK") {
	let r = Z(X(e).code || X(e).error_code).toLowerCase();
	return {
		key_missing: "未配置 XXSYUN API Key，请填写后重试",
		api_key_missing: "未配置 XXSYUN API Key，请填写后重试",
		key_invalid: "XXSYUN API Key 无效或已失效，请更新后重试",
		api_key_invalid: "XXSYUN API Key 无效或已失效，请更新后重试",
		unauthorized: "XXSYUN API Key 无效或已失效，请更新后重试",
		unauthenticated: "XXSYUN API Key 无效或已失效，请更新后重试",
		forbidden: "当前 XXSYUN API Key 无权查询积分",
		cdk_invalid: `${n} 无效或已失效，请更新并保存后重试`,
		cdk_missing: `未配置${n}，请填写并保存后重试`,
		config_invalid: "查询配置无效，请检查服务地址并保存后重试",
		network_error: "查询遇到网络连接异常，请稍后重试",
		transport_error: "查询遇到网络连接异常，请稍后重试",
		upstream_http_error: "上游服务暂时无法完成查询，请稍后重试",
		rate_limited: "查询过于频繁，请稍后重试",
		invalid_response: t ? "XXSYUN 积分响应无效，请稍后重试" : "上游查询响应无效，请稍后重试",
		request_timeout: "查询超时，请稍后重试",
		employer_pending: "XXSYUN 平台账号尚未就绪，请在平台检查账号状态",
		password_change_required: "XXSYUN 平台要求先修改密码，请在平台处理后重试",
		insufficient_quota: "XXSYUN 积分不足，请在平台检查积分余额"
	}[r] || (t ? "查询积分失败，请检查 XXSYUN 配置或稍后重试" : "查询失败，请稍后重试");
}
function Vr(e, t = {}) {
	let n = t.request || ((e, t) => ee(e, t, B)), r = d(Object.fromEntries(Nr.map((e) => [e, {
		loading: !1,
		posting: !1,
		text: "",
		error: "",
		snapshot: null,
		receipt: null
	}]))), i = Object.fromEntries(Nr.map((e) => [e, 0])), a = /* @__PURE__ */ new Map(), s = /* @__PURE__ */ new Map(), c = {
		sentinel: !1,
		concurrency: !1
	}, l = /* @__PURE__ */ new Map(), u = !0, f = !0, p = !1, m = [], h = (t, n = "") => e.readField(t) ?? n;
	function g(t) {
		let n = e.secretDraft(t);
		return n.mode === "set" ? Ir(n.value) : n.mode === "clear" ? "" : Ir(h(t));
	}
	function _(t) {
		let n = e.secretDraft(t);
		return n.mode === "clear" ? { api_key: "" } : n.mode === "set" ? { api_key: Ir(n.value) } : e.isDirty(t) ? { api_key: Ir(h(t)) } : {};
	}
	function v(e) {
		let t = l.get(e);
		t !== void 0 && clearTimeout(t), l.delete(e);
	}
	function y(e, t = !1) {
		i[e]++;
		let n = a.get(e);
		n?.posting || n?.controller?.abort(), r[e].loading = !1, r[e].posting = !1, r[e].error = "", r[e].text = "", t || (r[e].snapshot = null, r[e].receipt = null);
	}
	for (let [t, n] of Object.entries(Fr)) m.push(o(() => n.map((t) => [
		e.readField(t),
		e.isDirty(t),
		e.secretDraft(t)
	]), () => y(t), {
		deep: !0,
		flush: "sync"
	}));
	m.push(e.subscribeSaved((t) => {
		for (let [e, n] of Object.entries(Fr)) n.some((e) => t.keys.includes(e)) && y(e);
		t.keys.some((e) => [
			"SUB2API_API_BASE",
			"SUB2API_API_KEY",
			"SUB2API_API_TIMEOUT"
		].includes(e)) && y("sub2apiGroups"), t.keys.some((e) => e.startsWith("C2A_API_") || e.startsWith("C2A_MONITOR_")) && y("c2a"), t.keys.some((t) => e.field(t)?.group === "并发控制") && y("concurrencyPreview");
	}));
	function b(e) {
		if (e.accepted !== !0) return null;
		let t = {
			accepted: !0,
			task_id: R(e.task_id)
		};
		return e.run_id != null && (t.run_id = z(e.run_id)), t;
	}
	function x(e, n) {
		!p && e && L(e, n ? { tone: n } : void 0, t.notify);
	}
	function S(e) {
		v(e), !p && u && f && c[e] && !r[e].loading && !r[e].posting && (e !== "sentinel" || r.sentinel.snapshot?.running && !r.sentinel.error) && l.set(e, setTimeout(() => {
			l.delete(e), e === "sentinel" ? F({ silent: !0 }) : K({ silent: !0 });
		}, e === "sentinel" ? 1500 : 3e3));
	}
	function w(e, t, o, c) {
		if (p) return Promise.resolve();
		let l = c.posting && Pr.has(e), u = l ? s.get(e) : void 0;
		if (u) return u;
		let d = a.get(e);
		if (d?.generation === i[e] || d?.posting && l) return d.promise;
		let f = ++i[e], m = c.posting ? void 0 : new AbortController();
		r[e].loading = !c.posting, r[e].posting = !!c.posting, r[e].error = "", (e === "sentinel" || e === "concurrency") && v(e);
		let h = () => !p && i[e] === f, g = (async () => {
			try {
				if (d && await d.promise, !h()) return;
				let i = X(await Promise.resolve().then(() => n(t, {
					...o,
					...m ? { signal: m.signal } : {}
				})));
				if (i.ok === !1) throw i;
				let a = c.label ? b(i) : null;
				if (!h()) return;
				r[e].receipt = a;
				let s = c.apply(i, a);
				!c.silent && h() && (r[e].error ? c.inlineError || x(r[e].error, "error") : r[e].text && x(r[e].text, s || "success"));
			} catch (t) {
				if (!h()) return;
				r[e].error = c.error?.(t) || "请求未完成，请稍后重试。", r[e].text = r[e].error, !c.silent && !c.inlineError && x(r[e].error, "error");
			} finally {
				l && s.delete(e), a.get(e)?.generation === f && a.delete(e), h() && (r[e].loading = !1, r[e].posting = !1, (e === "sentinel" || e === "concurrency") && S(e));
			}
		})();
		return a.set(e, {
			generation: f,
			promise: g,
			controller: m,
			posting: !!c.posting
		}), l && s.set(e, g), g;
	}
	function T(e, t) {
		return r[e].text = t, r[e].error = "", x(t, "warning"), Promise.resolve();
	}
	function E() {
		return w("extractTypes", "/api/extract-link/types", { method: "GET" }, {
			silent: !0,
			apply: (e) => {
				let t = /* @__PURE__ */ new Set(), n = [];
				for (let r of Q(e.items)) {
					let e = X(r), i = Z(e.type).trim().toLowerCase();
					i && !t.has(i) && e.visible !== !1 && e.enabled !== !1 && (t.add(i), n.push({
						value: i,
						label: Z(e.label, i) || i
					}));
				}
				n.length || Rr(), r.extractTypes.snapshot = { options: n };
			},
			error: () => "提链类型读取失败，保留当前选择。"
		});
	}
	function D() {
		return w("roxy", "/api/roxy/workspaces", { method: "GET" }, {
			apply: (e) => {
				let t = Q(e.items).map((e) => {
					let t = X(e);
					return {
						id: Z(t.id),
						projectId: Z(t.projectId),
						label: Z(t.label) || `${Z(t.name)} (${Z(t.id)})`
					};
				}).filter((e) => e.id);
				return t.length || Rr(), r.roxy.snapshot = { items: t }, r.roxy.text = `已获取 ${t.length} 个团队/项目`, "success";
			},
			error: () => "获取团队/项目失败，请检查已保存的 Roxy 连接配置后重试。"
		});
	}
	async function O(t, n) {
		if (!(p || !t || r.roxy.posting || r.roxy.loading)) {
			r.roxy.posting = !0;
			try {
				let i = await e.saveSubset({
					ROXY_WORKSPACE_ID: t,
					ROXY_PROJECT_ID: n
				});
				if (p) return i;
				let a = i.status === "saved" ? "Roxy 团队/项目已保存。" : i.status === "busy" ? "配置正在保存，请稍后重试。" : "保存未完成，请检查配置反馈。";
				return r.roxy.text = a, x(a, i.status === "saved" ? "success" : i.status === "busy" ? "warning" : "error"), i;
			} catch {
				p || (r.roxy.error = "保存未完成，请稍后重试。", x(r.roxy.error, "error"));
			} finally {
				p || (r.roxy.posting = !1);
			}
		}
	}
	function k() {
		let e = Z(h("PROXY_POOL_SOURCE")), t = e === "1024proxy" ? "PROXY_1024_" : e === "711proxy" ? "PROXY_711_" : "";
		return t ? w("proxy", "/api/proxy-provider/test", zr({
			provider: e,
			api_url: h(`${t}API_URL`),
			region: h("PROXY_POOL_DEFAULT_COUNTRY", "JP"),
			protocol: h(`${t}PROTOCOL`, "http"),
			session_minutes: h(`${t}SESSION_MINUTES`, 30),
			...e === "1024proxy" ? { validate: h("PROXY_1024_VALIDATE", !0) } : {}
		}), {
			posting: !0,
			label: "代理提取测试",
			apply: (t, n) => {
				if (n) return r.proxy.text = `测试已入队 · 任务 #${n.task_id}`, "success";
				let i = X(t.lease), a = Z(i.endpoint, "—").replace(/\/\/[^/]*@/, "//").replace(/^[^/]*@/, "");
				return r.proxy.snapshot = {
					provider: Z(i.provider, e),
					endpoint: a,
					exit_ip: Z(i.exit_ip, "—"),
					region: Z(i.region, "—"),
					expires_at: Z(i.expires_at, "—")
				}, r.proxy.text = `测试成功 · ${Z(i.provider, e)} · ${a} · 出口 ${Z(i.exit_ip, "—")} · ${Z(i.region, "—")} · 有效至 ${Z(i.expires_at, "—")}`, "success";
			},
			error: () => "代理提取测试失败，请检查供应商配置后重试。"
		}) : T("proxy", "请选择支持提取测试的代理供应商。");
	}
	function A() {
		return w("butler", "/api/email-butler/test-connection", zr({
			api_base: Ir(h("EMAIL_BUTLER_API_BASE")),
			api_key: g("EMAIL_BUTLER_API_KEY")
		}), {
			posting: !0,
			apply: (e) => {
				let t = Q(e.missing_permissions).map((e) => Z(e)).filter(Boolean);
				r.butler.snapshot = {
					name: Z(e.name, "Email Butler"),
					consumer: Z(e.consumer),
					service: Z(e.service),
					missing_permissions: t
				};
				let n = [Z(e.consumer), Z(e.service)].filter(Boolean).join(" / ") || "未绑定策略";
				return r.butler.text = t.length ? `连接成功，权限尚未齐全：${t.join("、")}。请在 Butler 为原客户端补充权限。` : `连接成功：${Z(e.name, "Email Butler")} · ${n}`, t.length ? "warning" : "success";
			},
			error: () => "Email Butler 连接失败，请检查地址和客户端权限后重试。"
		});
	}
	function j(t) {
		let n = t === "extraction" ? "huanguangExtraction" : "huanguangPayment", i = t === "extraction" ? "EXTRACT_LINK_HUANGUANG_CDK" : "EXTRACT_LINK_HUANGUANG_PAYMENT_CDK";
		return e.isDirty(i) || e.isDirty("EXTRACT_LINK_HUANGUANG_API_BASE") ? T(n, "请先保存此 CDK 或服务地址的更改，再查询剩余次数") : w(n, `/api/extract-link/huanguang/cdk-quota/${t}`, { method: "GET" }, {
			apply: (e) => {
				let t = X(e.quota);
				return (typeof t.required != "boolean" || !(t.remaining === null || $(t.remaining)) || !(t.reserved === null || $(t.reserved)) || t.active !== null && typeof t.active != "boolean") && Rr(), r[n].snapshot = {
					required: t.required,
					remaining: t.remaining,
					reserved: t.reserved,
					active: t.active
				}, r[n].text = t.required ? `剩余 ${t.remaining ?? "未知"} 次 · 占用 ${t.reserved ?? "未知"} · ${t.active === !1 ? "已停用" : t.active === !0 ? "已启用" : "可用状态未知"}` : "平台免计次", t.active === !1 ? "warning" : "success";
			},
			error: (e) => Br(e, !1, t === "extraction" ? "幻光提链 CDK" : "幻光支付扫码 CDK")
		});
	}
	function M() {
		return e.isDirty("EXTRACT_LINK_HUANGUANG_API_BASE") ? T("huanguangXxsyun", "请先保存服务地址的更改，再查询剩余次数") : w("huanguangXxsyun", "/api/extract-link/huanguang/xxsyun-quota", zr(_("EXTRACT_LINK_HUANGUANG_XXSYUN_API_KEY")), {
			posting: !0,
			apply: (e) => ($(e.remainingUses) && (e.totalUses == null || $(e.totalUses)) && (e.reservedUses == null || $(e.reservedUses)) || Rr(), r.huanguangXxsyun.snapshot = {
				remainingUses: e.remainingUses,
				totalUses: e.totalUses ?? null,
				reservedUses: e.reservedUses ?? null
			}, r.huanguangXxsyun.text = `剩余 ${e.remainingUses} 次 · 总次数 ${e.totalUses ?? "未知"} · 占用 ${e.reservedUses ?? "未知"}`, "success"),
			error: (e) => Br(e)
		});
	}
	function N() {
		return e.isDirty("EXTRACT_LINK_PAYMENT_XXSYUN_API_BASE") ? T("xxsyunBalance", "请先保存服务地址的更改，再查询积分") : w("xxsyunBalance", "/api/extract-link/payments/xxsyun/balance", zr(_("EXTRACT_LINK_PAYMENT_XXSYUN_API_KEY")), {
			posting: !0,
			apply: (e) => {
				let t = X(e.balance), n = [
					"available_points",
					"pending_points",
					"used_points",
					"cost_points"
				];
				e.balance && !Array.isArray(e.balance) && n.every((e) => t[e] == null || Lr(t[e])) || Rr(), r.xxsyunBalance.snapshot = Object.fromEntries(n.map((e) => [e, t[e] ?? null]));
				let i = (e) => e == null ? "未知" : `${e} 积分`;
				return r.xxsyunBalance.text = `可用 ${i(t.available_points)} · 预占 ${i(t.pending_points)} · 已用 ${i(t.used_points)} · 每单 ${i(t.cost_points)}`, "success";
			},
			error: (e) => Br(e, !0)
		});
	}
	function P(e, t = !1) {
		return e && r.sentinel.snapshot?.running ? Promise.resolve() : w("sentinel", e ? "/api/maintenance/sentinel/check" : "/api/maintenance/sentinel", e ? zr({}) : { method: "GET" }, {
			posting: e,
			label: e ? "Sentinel 检查" : void 0,
			silent: t,
			apply: (e, t) => {
				let n = r.sentinel.snapshot;
				return r.sentinel.snapshot = {
					...e,
					candidate: e.candidate || n?.candidate || null,
					comparison: !e.candidate && n?.candidate ? n.comparison : e.comparison
				}, r.sentinel.text = t ? `检查已入队 · 任务 #${t.task_id}` : e.running ? "正在检查 Sentinel 更新…" : "已读取 Sentinel 检查状态。", !e.running && (["failed", "corrupt"].includes(Z(e.last_status)) || e.error_code) ? (r.sentinel.error = e.last_status === "corrupt" ? "候选资源不可用，请重试。" : "检查失败，请重试。", "error") : t ? "success" : e.running ? "info" : "success";
			},
			error: () => e ? "检查请求未完成，请重试。" : "状态读取失败，请重试。"
		});
	}
	function F(e = {}) {
		return P(!1, !!e.silent);
	}
	function I() {
		return P(!0, !1);
	}
	function V(e) {
		return w("sub2api", e ? "/api/sub2api/automation/check" : "/api/sub2api/automation", e ? zr({}) : { method: "GET" }, {
			posting: e,
			label: e ? "Sub2API 异常扫描" : void 0,
			apply: (t, n) => {
				if (r.sub2api.snapshot = t, n) return r.sub2api.text = `异常扫描已入队 · 任务 #${n.task_id}，最终结果在任务回执中更新。`, "success";
				if (e) {
					let e = X(t.result), n = {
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
					}, i = Object.entries(X(e.reasons)).filter(([, e]) => $(e)).map(([e, t]) => `${n[e] || "其他原因"} ${t}`).join("，");
					return r.sub2api.text = `本轮检查 ${e.remote_errors ?? 0} 条异常记录，已调度同步 ${e.sync_queued ?? 0}、刷新 ${e.refresh_queued ?? 0}、重授权 ${e.reauth_queued ?? 0}。${i ? `处理说明：${i}。` : ""}`, "success";
				}
				{
					let e = X(t.sync), n = X(t.monitor), i = X(e.counts), a = Q(n.group_ids).map((e) => Z(e)).filter(Boolean), o = a.length ? `分组 ID ${a.join("、")}` : "全部分组";
					return r.sub2api.text = `自动补传${e.enabled ? "已开启" : "已关闭"}；异常巡检${n.enabled ? "已开启" : "已关闭"}；巡检范围：${o}。待同步 ${i.pending ?? 0}，排队 ${i.queued ?? 0}，执行 ${i.running ?? 0}。`, "info";
				}
			},
			error: () => "Sub2API 状态或巡检请求未完成，请稍后重试。"
		});
	}
	function H() {
		return w("sub2apiGroups", "/api/sub2api/groups", { method: "GET" }, {
			apply: (e) => {
				if (e.ok !== !0 || !Array.isArray(e.groups) || e.groups.some((e) => {
					let t = X(e);
					return !Number.isSafeInteger(t.id) || Number(t.id) <= 0 || typeof t.name != "string";
				})) throw Error("分组响应格式无效，请重试");
				let t = [...new Map(e.groups.map((e) => {
					let t = X(e);
					return [t.id, t];
				})).values()];
				return r.sub2apiGroups.snapshot = { options: t.map((e) => ({
					value: String(e.id),
					label: `${e.name}（ID ${e.id}）`
				})) }, r.sub2apiGroups.text = `已查询 ${t.length} 个分组`, "success";
			},
			error: (e) => {
				let t = e instanceof Error ? e.message : Z(X(e).error);
				return t === "分组响应格式无效，请重试" ? t : `查询分组失败：${t || "请检查已保存的连接配置后重试"}`;
			}
		});
	}
	function U() {
		return V(!1);
	}
	function W() {
		return V(!0);
	}
	function G() {
		return w("c2a", "/api/c2a/automation", { method: "GET" }, {
			apply: (e) => {
				let t = X(e.monitor);
				typeof t.enabled != "boolean" && Rr(), r.c2a.snapshot = t;
				let n = `自动巡检${t.enabled ? "已开启" : "已关闭"}`;
				if (t.error_code === "c2a_config_invalid") return r.c2a.text = `${n}。请检查并保存 C2A 连接配置。`, "warning";
				if (!t.state_available) return r.c2a.text = `${n}。修复状态暂不可用，请稍后重试。`, "warning";
				let i = X(t.repair_stages), a = (e) => $(i[e]) ? i[e] : 0;
				return r.c2a.text = `${n}。待提交刷新 ${a("refresh_pending")}，等待刷新 ${a("refresh_wait")}，刷新冷却 ${a("refresh_retry")}，刷新失败已跳过 ${a("refresh_exhausted")}，同步待完成 ${a("sync_wait")}，已结束 ${a("done")}，已取消 ${a("cancelled")}。`, "info";
			},
			error: () => "暂时无法读取 C2A 巡检状态，请稍后重试。"
		});
	}
	function te() {
		return w("c2a", "/api/c2a/automation/check", zr({}), {
			posting: !0,
			label: "C2A 异常巡检",
			apply: (e, t) => (t || Rr(), r.c2a.text = `C2A 异常巡检已入队 · 任务 #${t.task_id}。扫描结果在任务回执中更新。`, "success"),
			error: (e) => X(e).code === "c2a_config_invalid" || X(e).error_code === "c2a_config_invalid" ? "C2A 连接配置无效，请检查并保存 API 基址和管理员 Key。" : "C2A 巡检暂时无法入队，请稍后重试。"
		});
	}
	function ne(e = {}) {
		return w("concurrencyPreview", "/api/config/concurrency-preview", { method: "GET" }, {
			silent: !!e.silent,
			inlineError: !0,
			apply: (t) => (r.concurrencyPreview.snapshot = t, e.silent || (r.concurrencyPreview.text = "迁移预览已刷新"), "success"),
			error: () => "迁移预览暂不可用，请刷新重试。"
		});
	}
	async function K(e = {}) {
		let t = r.concurrencyPreview.snapshot ? Promise.resolve() : ne({ silent: !0 });
		await Promise.all([t, w("concurrency", `/api/operations/concurrency${e.details ? "?details=1" : ""}`, { method: "GET" }, {
			silent: !!e.silent,
			apply: (e) => {
				r.concurrency.snapshot = e;
				let t = X(e.global);
				return r.concurrency.text = `当前占用 ${t.occupied ?? 0} / ${t.limit ?? "—"}${t.draining ? "，等待现有任务结束" : ""}；预约 ${t.reserved ?? 0} · 执行 ${t.executing ?? 0} · 清理 ${t.cleaning ?? 0} · 调试保留 ${t.debug_hold ?? 0}；排队 ${e.queued ?? 0} · 远端等待 ${e.remote_waiting ?? "—"}`, "info";
			},
			error: () => "状态读取失败，请重试；显示的数据为上次观察结果。"
		})]);
	}
	function re() {
		if (p) return [];
		let t = [];
		for (let [n, i] of Object.entries(X(r.concurrencyPreview.snapshot?.proposed_values))) {
			let r = e.field(n);
			!r || r.group !== "并发控制" || r.type !== "int" || e.isDirty(n) || !$(i) || Number(i) <= 0 || (e.setField(n, Number(i), { force: !0 }), t.push(n));
		}
		let n = t.length ? "迁移建议已填入草稿；核对全局和各类型上限后点击保存。" : "没有可填入的迁移建议，或相关字段已有未保存修改。";
		return r.concurrencyPreview.text = n, x(n, t.length ? "success" : "warning"), t;
	}
	function ie(e) {
		if (p) return;
		if (e.startsWith("REGISTRATION_")) {
			t.onNavigateTasks?.({ registration: !0 });
			return;
		}
		let n = Q(r.concurrency.snapshot?.types).map(X).find((t) => t.config_key === e || t.key === e), i = n ? Q(n.task_types).length ? Q(n.task_types).map((e) => Z(e)) : [Z(n.key)] : [];
		t.onNavigateTasks?.({ types: [...new Set(i.filter(Boolean))] });
	}
	function ae(e, t) {
		p || c[e] === t || (c[e] = t, t ? u && f && (e === "sentinel" ? F({ silent: !0 }) : K({ silent: !0 })) : (v(e), y(e, !0), e === "concurrency" && y("concurrencyPreview", !0)));
	}
	function oe(e) {
		if (!(p || u === e)) {
			u = e;
			for (let t of ["sentinel", "concurrency"]) v(t), e ? f && c[t] && (t === "sentinel" ? F({ silent: !0 }) : K({ silent: !0 })) : (y(t, !0), t === "concurrency" && y("concurrencyPreview", !0));
		}
	}
	function se(e) {
		if (!(p || f === e)) {
			if (f = e, v("sentinel"), v("concurrency"), e) u && (c.sentinel && F({ silent: !0 }), c.concurrency && K({ silent: !0 }));
			else for (let e of Nr) y(e, !0);
		}
	}
	function ce() {
		if (!p) {
			p = !0, m.forEach((e) => e()), v("sentinel"), v("concurrency");
			for (let e of Nr) y(e, !0);
		}
	}
	return {
		states: r,
		sub2apiGroups: C(() => r.sub2apiGroups.snapshot?.options || []),
		querySub2ApiGroups: H,
		extractTypeOptions: C(() => r.extractTypes.snapshot?.options || []),
		roxyWorkspaces: C(() => r.roxy.snapshot?.items || []),
		loadExtractTypes: E,
		loadRoxyWorkspaces: D,
		saveRoxySelection: O,
		testProxy: k,
		testButler: A,
		queryHuanguangQuota: j,
		queryHuanguangXxsyun: M,
		queryXxsyunBalance: N,
		refreshSentinel: F,
		checkSentinel: I,
		refreshSub2Api: U,
		checkSub2Api: W,
		refreshC2a: G,
		checkC2a: te,
		refreshConcurrency: K,
		loadConcurrencyPreview: ne,
		applyConcurrencyPreview: re,
		locateConcurrencyTasks: ie,
		setVisible: ae,
		setForeground: oe,
		setPageActive: se,
		dispose: ce
	};
}
// src/features/config/useConfigActions.ts
function Hr(e, t = {}) {
	let n = Vr(e, t), r = () => n.setForeground(!document.hidden);
	return typeof document < "u" && (r(), document.addEventListener("visibilitychange", r)), p(() => {
		typeof document < "u" && document.removeEventListener("visibilitychange", r), n.dispose();
	}), n;
}
// src/config.ts
function Ur(e, t) {
	let n = Mr({
		api: Dr(),
		notify: t.notify
	}), i = s(), a = i.run(() => Hr(n, {
		onNavigateTasks: t.onNavigateTasks,
		notify: t.notify
	})), c = g(t.visible !== !1), l = null, u = o(n.fields, (e) => t.onSavedFields(e), { immediate: !0 }), d = n.subscribeSaved(() => t.onSaved?.()), f = w({ render: () => r(Cr, {
		owner: n,
		actions: a,
		active: c.value,
		notify: t.notify,
		ref: (e) => {
			l = e;
		}
	}) });
	return f.mount(e), {
		load: () => n.initialize(),
		refresh: () => n.refresh({ force: !0 }),
		open: (e) => l?.open(e),
		setVisible: (e) => {
			c.value = e, a.setPageActive(e);
		},
		destroy: () => {
			u(), d(), f.unmount(), i.stop(), n.dispose();
		}
	};
}
export { Ur as mountConfig };
