import { C as e, F as t, L as n, S as r, U as i, _ as a, d as o, g as s, h as c, ht as l, m as u, nt as d, t as f, ut as p, v as m, x as h, z as g } from "./_plugin-vue_export-helper-BjR0h-zT.js";
import { n as _ } from "./time-DOD6oyhP.js";
import { n as v, r as y, t as b } from "./errorLabels-ByRHv-Dk.js";
import { n as x, t as S } from "./taskIds-BlchWwUp.js";
import { n as ee } from "./tasks-Okq28lnZ.js";
import { t as te } from "./useAbortableRequest-D161P9N1.js";
// src/features/tasks/taskLabels.ts
var C = {
	status: {
		queued: "排队中",
		pending: "排队中",
		running: "运行中",
		waiting: "等待中",
		stopping: "停止中",
		cancelling: "停止中",
		settling: "收尾中",
		failed: "失败",
		partial_success: "部分成功",
		password_confirmation_pending: "失败",
		success: "成功",
		stopped: "已停止",
		cancelled: "已取消",
		interrupted: "执行中断",
		debug_paused: "调试暂停",
		deactivated: "已停用",
		unsupported: "不支持",
		attention_required: "失败",
		request_unknown: "失败",
		manual_reconcile: "失败",
		available: "可用",
		used: "已使用",
		pending_sync: "导入处理中",
		tombstone: "本地已删除",
		replaced: "换绑后邮箱",
		disabled: "停用",
		exported: "已导出",
		unexported: "未导出",
		archived: "已归档"
	},
	source: {
		outlook: "Outlook",
		generic_api: "通用 API",
		cloudflare_domain: "域名邮箱",
		cloudflare_temp: "Cloudflare 临时邮箱",
		icloud_hide: "iCloud 隐藏邮箱",
		email_butler: "Email Butler",
		gptmail: "GPTMail",
		mailnest: "MailNest",
		remail: "Remail",
		cloudmail: "CloudMail",
		mailcode: "域名邮箱 MailCode",
		xigua: "西瓜邮箱"
	},
	registration_driver: {
		roxy: "roxy",
		roxy_oss: "roxy-public",
		protocol: "proto-local",
		protocol_oss: "proto-public",
		protocol_oss_2: "proto-sso",
		sentinel_rs: "rust-kernel",
		cloakbrowser: "CloakBrowser（历史）",
		unknown: "未记录"
	},
	token: {
		has: "有 Token",
		none: "无 Token"
	},
	account_token: {
		has: "正常",
		expired: "过期",
		invalid_401: "失效 · 401",
		invalid_403: "失效 · 403",
		invalid_other: "失效 · 其他",
		none: "无 Token"
	},
	password: {
		has: "本地已保存",
		none: "本地未保存"
	},
	totp: {
		enabled: "已启用",
		disabled: "未启用"
	},
	promotion: {
		free_trial: "免费试用",
		half_price: "半价优惠",
		other_discount: "其他折扣",
		discount: "折扣优惠",
		other_promo: "其他优惠",
		none: "无优惠",
		unknown: "历史优惠待复查",
		pending: "待查询",
		failed: "查询失败",
		not_applicable: "不适用"
	},
	codex: {
		success: "已通过",
		retrying: "进行中",
		failed: "失败",
		stopped: "已停止",
		deactivated: "已停用",
		skipped: "已跳过",
		missing: "缺失"
	},
	account_status: {
		active: "未废号",
		deactivated: "已废号",
		unknown: "未查活"
	},
	task_type: {
		registration: "注册",
		registration_resume: "继续邮箱验证",
		twofa_retry: "2FA 配置补跑",
		account_setup_retry: "账号配置补跑",
		password_setup: "补密码",
		twofa_setup: "补 2FA",
		account_completion: "补全账号",
		email_change: "换绑邮箱",
		password_change: "修改密码",
		password_reset_required: "重置密码（登录后）",
		twofa_change: "修改 2FA",
		codex_retry: "Codex 补跑",
		codex_token_refresh: "Codex Token 刷新",
		sub2api_sync: "sub2api 凭据同步",
		live_check: "查活",
		token_refresh: "AT 刷新",
		plan_check: "查套餐",
		bulk_mutation: "批量数据操作",
		task_terminate_bulk: "批量终止任务",
		sub2api_manual_upload: "Sub2API 手动上传",
		sub2api_scan: "Sub2API 异常扫描",
		c2a_session_reimport: "C2A 重新导入",
		c2a_scan: "C2A 异常巡检",
		sentinel_maintenance_check: "Sentinel 维护检查",
		sales_sync: "店铺销售联动"
	},
	trigger: {
		manual: "手动",
		manual_bulk: "手动批量",
		manual_retry: "失败重跑",
		scheduled: "定时",
		registration_auto: "注册后自动",
		registration_job_retry: "注册任务重试",
		token_refresh_scheduled: "AT 定时刷新",
		c2a_monitor: "C2A 异常巡检",
		codex_token_refresh_scheduled: "Codex 定时刷新",
		sub2api_monitor: "sub2api 异常巡检",
		sub2api_sync_retry: "sub2api 自动补传"
	},
	target_status: {
		not_created: "尚未创建",
		in_progress: "处理中",
		email_verification_pending: "待邮箱验证或资料补全",
		account_available: "账号可用",
		credential_valid: "凭证有效",
		credential_pending_confirmation: "凭据核验缺失",
		attention_required: "失败",
		deactivated: "账号已停用",
		account_deactivated: "账号已停用",
		cancelled: "已取消",
		failed: "失败",
		pending: "等待执行",
		request_unknown: "失败",
		manual_reconcile: "失败",
		completed: "已完成",
		unknown: "状态记录缺失"
	},
	stage: {
		queued: "进入队列",
		running: "执行中",
		preflight: "配置预检",
		network: "分配网络",
		network_route: "分配网络",
		driver: "启动浏览器",
		email: "准备邮箱",
		browser: "启动浏览器",
		page: "打开页面",
		submit_email: "提交邮箱",
		authenticate: "登录验证",
		auth_redirect: "进入认证",
		email_otp: "邮箱验证",
		profile: "账号资料",
		token: "获取 Token",
		codex: "Codex 授权",
		login_password: "账号密码",
		mfa_challenge: "TOTP 验证",
		account_setup: "账号配置",
		access_token: "校验 Token",
		reauth: "重新登录",
		roxy_fallback: "浏览器回退",
		oauth: "Codex 授权",
		auth_url: "获取授权地址",
		login: "登录 OpenAI",
		phone_check: "检查手机验证",
		phone_acquire: "申请接码号码",
		phone_otp: "短信验证",
		consent: "确认授权",
		callback: "接收 OAuth 回调",
		credential_confirm: "确认远端凭证",
		credential_persist: "保存凭证",
		c2a_safety: "确认 C2A 安全策略",
		c2a_resolve: "定位 C2A 账号",
		c2a_update: "更新 C2A AT",
		cancelling: "正在停止",
		c2a_scan: "读取 C2A 异常账号",
		c2a_repair: "调度 C2A 修复",
		sub2api_scan: "扫描 Sub2API 异常账号",
		sub2api_repair: "调度 Sub2API 修复",
		sub2api_sync: "上传并启用 Sub2API",
		bulk_mutation: "执行批量变更",
		bulk_terminate: "执行批量终止",
		sentinel_check: "检查 Sentinel 资源",
		sales_sync: "同步店铺库存与订单",
		sales_listing: "核对与上架账号",
		sales_archive: "归档来源账号",
		manager_verify: "核验管理母号",
		member_leave: "退出工作区",
		member_remove: "移出成员",
		nested_live_check: "内联查活与刷新",
		remote_request: "远端请求",
		reconcile: "结果核验",
		device_replay: "设备证据重放",
		refresh_at: "改密前刷新会话",
		pre_login: "改密前登录准备",
		set_password: "设置账号密码",
		password_checkpoint: "保存密码检查点",
		password_reset: "重置账号密码",
		password_reset_otp: "验证密码重置邮件",
		send_otp: "发送重置验证码",
		wait_otp: "等待重置验证码",
		validate_otp: "校验重置验证码",
		reset: "提交新密码",
		password_completion: "保存与核验凭据",
		password_authentication: "验证新密码会话",
		credential_writeback: "保存新会话凭据",
		credential_readback: "读回账号凭据",
		private_session_readback: "读回私有协议会话",
		business_verification: "核验新 AT 业务身份",
		credential_completion: "完成改密收尾",
		twofa: "设置 2FA",
		plan: "套餐信息",
		plan_check: "查询套餐",
		plan_request: "请求套餐",
		refresh_token: "刷新 Token",
		login_mfa: "TOTP 验证",
		complete: "完成",
		interrupted: "执行中断",
		event: "事件"
	},
	run_count: {
		0: "0 次",
		1: "1 次",
		2: "2 次",
		3: "3 次",
		"4+": "4 次及以上"
	}
};
Object.defineProperties(C.task_type, { bulk_terminate: {
	value: "批量任务终止",
	configurable: !0
} });
var w = {
	team_probe: "Team 工作区探测",
	team_reverify: "Team 管理权限复核",
	team_sync: "Team 同步",
	team_join_request: "Team 加入请求",
	team_join: "加入 Team",
	team_invite: "Team 发送邀请",
	team_accept: "Team 接受邀请",
	team_outbox_drain: "Team 待发任务派发",
	team_member_roles: "Team 成员角色调整",
	team_member_leave: "Team 成员退出",
	team_member_remove: "Team 移出成员"
};
function T(e, t) {
	let n = String(t || "");
	return e === "task_type" ? Object.hasOwn(w, n) ? w[n] : Object.hasOwn(C.task_type, n) ? C.task_type[n] : n || "—" : C[e]?.[n] || n || "—";
}
// src/features/tasks/taskPresentationUtils.ts
function E(e) {
	if (e == null || !Number.isFinite(Number(e))) return "—";
	let t = Math.max(0, Number(e));
	if (t < 1e3) return `${Math.round(t)} 毫秒`;
	if (t < 6e4) return `${(t / 1e3).toFixed(1)} 秒`;
	let n = Math.floor(t / 1e3);
	return n < 3600 ? `${Math.floor(n / 60)} 分 ${n % 60} 秒` : `${Math.floor(n / 3600)} 小时 ${Math.floor(n % 3600 / 60)} 分`;
}
function D(e, t = "") {
	let n = String(e?.summary || t || "错误原因未记录"), r = String(e?.cause_summary || "").trim();
	return r && !n.includes(r) ? `${n} · ${r}` : n;
}
function O(e) {
	return [
		"queued",
		"running",
		"stopping",
		"cancelling",
		"settling",
		"waiting"
	].includes(String(e.status));
}
function k(e) {
	let t = j(e.result_summary), n = e.status === "deactivated" || ["deactivated", "account_deactivated"].includes(String(e.target_status)) || ["status", "requested_status"].some((e) => t[e] === "deactivated");
	return !O(e) && !n && !!e.next_actions?.length;
}
var ne = /* @__PURE__ */ new Set([
	"account_setup_retry",
	"password_setup",
	"password_change",
	"password_reset_required",
	"twofa_setup",
	"twofa_change"
]);
function A(e) {
	return e.source_system === "native_operations" || e.source_system === "webui_runtime" && ne.has(String(e.task_type));
}
function re(e) {
	return A(e) && O(e) && e.status !== "queued";
}
function ie(e) {
	return A(e) && O(e);
}
function ae(e, t) {
	return t === "retry" ? k(e) : t === "cancel" ? e.status === "queued" : t === "delete" ? !O(e) : re(e);
}
function oe(e) {
	let t = String(e);
	return [
		"success",
		"completed",
		"account_available",
		"credential_valid"
	].includes(t) ? "success" : [
		"failed",
		"attention_required",
		"request_unknown",
		"manual_reconcile",
		"deactivated",
		"account_deactivated"
	].includes(t) ? "danger" : ["running", "in_progress"].includes(t) ? "active" : [
		"queued",
		"waiting",
		"partial_success",
		"stopping",
		"cancelling",
		"settling"
	].includes(t) ? "warning" : "neutral";
}
function j(e) {
	return e && typeof e == "object" && !Array.isArray(e) ? e : {};
}
var M = (e) => Array.isArray(e) ? e.map(j) : [];
function N(e) {
	let t = e.admission_wait_reasons?.length ? e.admission_wait_reasons : e.admission_wait_reason ? [{ code: e.admission_wait_reason }] : [], n = {
		executor_capacity: "等待执行承载空位",
		resource_capacity: "等待业务资源空位",
		global_capacity: "等待全局空位",
		type_capacity: "等待本类空位",
		batch_paused: "等待批次继续",
		batch_capacity: "等待当前批次空位",
		account_busy: "账号正由其他任务使用",
		not_due: "等待下次查询",
		execution_active: "上一执行仍在退出或清理",
		fairness_turn: "等待公平调度轮次",
		concurrency_policy_migration_required: "等待配置并发迁移策略",
		scheduler_store_unavailable: "调度存储暂不可用",
		permit_owner_lost: "执行许可归属已变化"
	};
	return t.map((e) => {
		let t = n[String(e.code)], r = j(e).occupied, i = j(e).limit;
		return t ? t + (r != null && i != null ? `（${r}/${i}）` : "") : `调度等待原因未登记（${e.code || "缺少原因代码"}）`;
	}).join("；");
}
// src/features/tasks/diagnostic.ts
function P() {
	let e = y();
	return e || v().catch(() => {}), e;
}
var F = new Proxy({}, {
	get(e, t) {
		if (typeof t != "string") return;
		let n = P()?.categoryLabels;
		return n && Object.hasOwn(n, t) ? n[t] : void 0;
	},
	ownKeys() {
		return Reflect.ownKeys(P()?.categoryLabels ?? {});
	},
	getOwnPropertyDescriptor(e, t) {
		if (typeof t != "string") return;
		let n = P()?.categoryLabels;
		if (n && Object.hasOwn(n, t)) return {
			configurable: !0,
			enumerable: !0,
			value: n[t]
		};
	}
});
function I(e) {
	let t = P(), n = t?.reasonLabels;
	return (n && Object.hasOwn(n, e) ? n[e] : void 0) || t?.fallback || "失败诊断缺失";
}
function se(e) {
	let t = P()?.operationLabels;
	return (t && Object.hasOwn(t, e) ? t[e] : void 0) || "";
}
function L(e, t) {
	if (!e) return "";
	let n = e.step_id ? t(e.step_id) : "", r = e.operation ? se(e.operation) : "", i = e.stage ? t(e.stage) : "";
	return [n || i, r || (i === n ? "" : i)].filter((e, t, n) => e && n.indexOf(e) === t).join(" · ");
}
function ce(e) {
	return [
		{
			axis: "提交",
			text: {
				not_submitted: e.operation === "mfa_activate" ? "本次未提交新配置" : "本次未提交",
				submitted: "已提交",
				unobserved: "提交情况未记录"
			}[e.submission]
		},
		{
			axis: "响应",
			text: {
				received: "已收到响应",
				not_received: "未收到响应",
				unobserved: "响应情况未记录",
				not_applicable: "不适用"
			}[e.response]
		},
		{
			axis: "远端结果",
			text: {
				confirmed_success: "已确认成功",
				confirmed_failure: "已确认失败",
				unconfirmed: "结果待确认",
				not_applicable: "不适用"
			}[e.business_result]
		},
		{
			axis: "本地保存",
			text: {
				saved: "已保存",
				save_failed: "保存失败",
				not_attempted: "未执行保存",
				unobserved: "保存情况未记录",
				not_applicable: "不适用"
			}[e.local_result]
		}
	];
}
function R(e) {
	return [...new Set(e.actions.flatMap((e) => ce(e).filter((e) => ![
		"不适用",
		"提交情况未记录",
		"响应情况未记录",
		"保存情况未记录"
	].includes(e.text)).map((e) => e.axis === "远端结果" ? `远端${e.text}` : e.text)))];
}
function le(e) {
	if ([
		"queued",
		"pending",
		"running",
		"waiting",
		"stopping",
		"cancelling",
		"settling"
	].includes(String(e.status))) return null;
	if (e.diagnostic_state === "stale") return {
		label: "诊断已过期",
		secondary: "来源已变化，待重新核对",
		tone: "warning"
	};
	if (e.diagnostic_state !== "ready" || !e.diagnostic) return null;
	let t = e.diagnostic;
	return t.primary ? {
		label: I(t.primary.reason_code),
		secondary: [F[t.primary.category], ...R(t)].filter(Boolean).join(" · "),
		tone: t.primary.category === "diagnostics" ? "warning" : "danger"
	} : t.issues.length ? {
		label: I(t.issues[0].reason_code),
		secondary: "存在独立步骤问题",
		tone: "warning"
	} : [
		"failed",
		"partial_success",
		"interrupted",
		"request_unknown",
		"attention_required"
	].includes(String(e.status)) ? {
		label: "失败原因未记录",
		tone: "warning"
	} : null;
}
// src/features/tasks/planPromotionPresentation.ts
function ue(e) {
	let t = String(e.plus_promo_kind || "").toLowerCase();
	if ([
		"free_trial",
		"discount",
		"other_promo",
		"none",
		"unknown"
	].includes(t)) return t;
	let n = Number(e.plus_promo_discount_percentage ?? e.plus_trial_discount_percentage), r = String(e.plus_promo_campaign_id || e.plus_trial_campaign_id || "").toLowerCase(), i = [
		r,
		e.plus_promo_title || e.plus_trial_title,
		e.plus_promo_promotion_type,
		e.plus_promo_promotion_type_label || e.plus_trial_promotion_type_label
	].join(" ").toLowerCase();
	return n === 100 ? "free_trial" : n > 0 && n < 100 || /pct-off|discount|% off/.test(i) ? "discount" : i.includes("free trial") || r.includes("-free") || r.includes("trial") ? "free_trial" : i.trim() ? "other_promo" : e.plus_discount_eligible === !0 ? "discount" : e.plus_promo_eligible === !0 || e.plus_trial_eligible === !0 ? "unknown" : "none";
}
function z(e) {
	return {
		go: "Go",
		plus: "Plus",
		team: "Team（Business）"
	}[String(e)] || "Plus";
}
function B(e) {
	if (Array.isArray(e.account_promotions)) return [
		"go",
		"plus",
		"team"
	].flatMap((t) => {
		let n = M(e.account_promotions).filter((e) => String(e.plan).toLowerCase() === t);
		return n.length ? n.map((e) => ({
			...e,
			plan: t
		})) : t === "team" ? [] : [{
			plan: t,
			kind: "unknown"
		}];
	});
	let t = String(e.current_plan_type || e.plan_type || "").toLowerCase();
	return [{
		plan: "go",
		kind: "pending"
	}, {
		plan: "plus",
		kind: t && t !== "free" ? "not_applicable" : ue(e),
		discount_percentage: e.plus_promo_discount_percentage ?? e.plus_trial_discount_percentage,
		duration_num_periods: e.plus_promo_duration_num_periods ?? e.plus_trial_duration_num_periods,
		duration_period: e.plus_promo_duration_period || e.plus_trial_duration_period
	}];
}
function V(e) {
	let t = {
		month: "个月",
		year: "年",
		week: "周",
		day: "天"
	}, n = Number(e.duration_num_periods), r = t[String(e.duration_period)], i = n > 0 && r ? ` ${n}${r}` : "";
	if (e.kind === "free_trial") return `${e.plan === "team" ? "免费试用" : "免费"}${i}`;
	if (e.kind === "discount") {
		let t = Number(e.discount_percentage);
		return `${t === 50 ? "五折" : t > 0 && t < 100 ? `减 ${t}%` : "折扣"}${i}`;
	}
	return {
		other_promo: "其他优惠",
		none: "无优惠",
		unknown: "待复查",
		pending: "待查询",
		failed: "查询失败",
		cancelled: "已取消",
		not_applicable: "不适用"
	}[String(e.kind)] || "待复查";
}
function de(e) {
	let t = {
		free_trial: 0,
		discount: 1,
		other_promo: 2,
		unknown: 3,
		pending: 4,
		failed: 5,
		cancelled: 5,
		none: 6,
		not_applicable: 7
	}, n = (e) => Number(e.duration_num_periods || 0) * ({
		day: 1,
		week: 7,
		month: 30,
		year: 365
	}[String(e.duration_period)] || 0);
	return [...e].sort((e, r) => (t[String(e.kind)] ?? 3) - (t[String(r.kind)] ?? 3) || (e.kind === "discount" ? Number(r.discount_percentage || 0) - Number(e.discount_percentage || 0) : 0) || (["free_trial", "discount"].includes(String(e.kind)) ? n(r) - n(e) : 0) || Number(r.plan === "plus") - Number(e.plan === "plus") || Number(!!e.stale) - Number(!!r.stale))[0] || { kind: "pending" };
}
function H(e, t) {
	return t ? ((e) => `${[
		"free_trial",
		"discount",
		"other_promo"
	].includes(String(e.kind)) ? `${z(e.plan)} ` : ""}${V(e)}${e.stale ? " · 历史" : ""}`)(de(e)) : e.map((e) => `${z(e.plan)}: ${V(e)}${e.stale ? "（历史）" : ""}`).join("；");
}
function U(e) {
	if (Array.isArray(e.plan_check_countries) && !e.plan_check_countries.length) return [];
	let t = /* @__PURE__ */ new Map();
	for (let n of M(e.account_promotions)) {
		let e = String(n.country || "").trim().toUpperCase();
		e && (t.has(e) || t.set(e, []), t.get(e).push({
			...n,
			country: e
		}));
	}
	return [...t].map(([e, t]) => ({
		country: e,
		items: B({ account_promotions: t })
	}));
}
function W(e) {
	let t = [`${z(e.plan)}: ${V(e)}`];
	if (![
		"free_trial",
		"discount",
		"other_promo"
	].includes(String(e.kind))) return t.join("；");
	let n = String(e.checkout_status || ""), r = String(e.country || "").toUpperCase(), i = String(e.checkout_country || "").toUpperCase();
	if (r && i && r !== i) return `${t[0]}；支付方式: 待查询`;
	if (["failed", "skipped"].includes(n)) {
		let r = String(e.checkout_error || "").replace(/https?:\/\/[^\s；，]+/gi, "[链接已隐藏]").replace(/\b(?:cs_(?:live|test)|oaics|(?:pk|sk)_(?:live|test))_[a-z0-9_-]+\b/gi, "[结账标识已隐藏]").replace(/\b[^\s；，]*secret[^\s；，]*\b/gi, "[凭据已隐藏]").slice(0, 240).trim(), i = Number(e.checkout_http_status);
		return t.push(n === "failed" ? "支付方式查询失败" : "支付方式待查询"), (r || i >= 100 && i <= 599) && t.push(r || `HTTP ${i}`), t.join("；");
	}
	let a = Array.isArray(e.payment_method_types) ? e.payment_method_types : [], o = {
		card: "银行卡",
		link: "Link",
		upi: "UPI"
	}, s = [...new Set(a.filter((e) => typeof e == "string").map((e) => e.trim().toLowerCase()).filter((e) => /^[a-z][a-z0-9_-]{0,63}$/.test(e) && !/^(?:cs_(?:live|test)|oaics|(?:pk|sk)_(?:live|test))(?:_|$)/.test(e) && !e.includes("secret")).map((e) => o[e] || e))], c = e.checkout_amount_due_minor, l = e.checkout_currency_exponent, u = String(e.checkout_currency || "").toUpperCase();
	if (n === "success" && typeof c == "number" && Number.isSafeInteger(c) && c >= 0 && typeof l == "number" && Number.isInteger(l) && l >= 0 && l <= 3 && /^[A-Z]{3}$/.test(u)) {
		let e = String(c).padStart(l + 1, "0");
		t.push(`实际应付: ${l ? `${e.slice(0, -l)}.${e.slice(-l)}`.replace(/\.?0+$/, "") : e} ${u}`);
	}
	return n === "success" && ["cs_live", "oaics"].includes(String(e.session_type)) && t.push(`结账会话: ${e.session_type}`), t.push(`支付方式: ${s.join(" ") || (n === "success" ? "未返回" : "待查询")}`), t.join("；");
}
// src/features/tasks/planCheckPresentation.ts
function fe(e, t, n = !1) {
	let r = e.current_plan_type ? `${n ? "" : "套餐 "}${e.current_plan_type} · ` : "", i = Array.isArray(e.plan_check_countries) && !e.plan_check_countries.length, a = i ? [] : M(e.plan_check_country_results).filter((e) => e.country);
	if (a.length) {
		let e = a.filter((e) => e.status === "success").length, i = a.filter((e) => ["failed", "cancelled"].includes(String(e.status))).length, o = a.some((e) => ["queued", "running"].includes(String(e.status))) || ["queued", "running"].includes(t), s = i === a.length ? "全部失败" : ["failed", "cancelled"].includes(t) && o ? t === "cancelled" ? "已取消" : "查询中断" : i && e ? "部分失败" : o ? "查询中" : "", c = a.map((e) => {
			let n = j(e.result), r = !!Object.keys(n).length && !!e.last_success_at, i = ["queued", "running"].includes(String(e.status)), a = ["failed", "cancelled"].includes(t), o = e.status === "success" ? B(n).map((e) => ({
				...e,
				stale: ["queued", "running"].includes(t)
			})) : i && !a ? [{ kind: "pending" }] : r ? B(n).map((e) => ({
				...e,
				stale: !0
			})) : [{ kind: e.status === "cancelled" || t === "cancelled" ? "cancelled" : "failed" }];
			return {
				country: String(e.country).toUpperCase(),
				items: o
			};
		});
		return r + [s, n ? H(c.flatMap((e) => e.items), !0) : c.map((e) => `${e.country} ${H(e.items, !0)}`).join(" · ")].filter(Boolean).join(" · ");
	}
	let o = Number(e.country_total_count || (Array.isArray(e.plan_check_countries) ? e.plan_check_countries.length : 0));
	if (!i && o > 0) {
		let i = Array.isArray(e.failed_countries) ? e.failed_countries.map((e) => String(typeof e == "object" ? j(e).country || "" : e || "").trim().toUpperCase()).filter(Boolean) : [], a = Number(e.country_success_count || 0), s = i.length >= o && !a ? "全部失败" : i.length && a ? "部分失败" : ["queued", "running"].includes(t) ? "查询中" : "", c = U(e), l = c.length ? n ? H(c.flatMap((e) => e.items), !0) : c.map((e) => `${e.country} ${H(e.items, !0)}`).join(" · ") : Array.isArray(e.account_promotions) ? H(B(e), n) : "", u = [
			s,
			!n && i.length ? `失败国家：${i.join("、")}` : "",
			l
		].filter(Boolean).join(" · ");
		if (u) return r + u;
	}
	if (!Array.isArray(e.account_promotions)) {
		let t = String(e.current_plan_type || "");
		return t ? t.toLowerCase() === "free" ? `${r}Plus ${V(B(e)[1])}` : `${n ? "" : "套餐 "}${t}` : "查询完成";
	}
	return r + H(B(e), n);
}
function pe(e, t) {
	let n = j(e.result_summary), r = [t, ...M(n.country_failures).map((e) => `${e.country}：${e.summary || "诊断记录不完整"}`)], i = Array.isArray(n.plan_check_countries) && !n.plan_check_countries.length ? [] : M(n.plan_check_country_results).filter((e) => e.country);
	if (!i.length) {
		let e = U(n);
		e.length ? r.push(...e.map((e) => [`${e.country}${e.items.some((e) => e.stale) ? "（历史）" : ""}`, ...e.items.map(W)].join("\n"))) : r.push(...B(n).map(W));
	}
	for (let t of i) {
		let n = j(t.result), i = Object.keys(n).length > 0 && !!t.last_success_at, a = t.status !== "success" && i || ["queued", "running"].includes(String(e.status)), o = [`${String(t.country).toUpperCase()}${a ? "（历史）" : ""}`];
		t.status === "success" || i ? o.push(...B(n).map((e) => W({
			...e,
			country: t.country
		}))) : o.push(T("status", t.status)), (t.error || t.http_status) && o.push(`本次查询${t.status === "cancelled" ? "取消" : "失败"}: ${t.error || `HTTP ${t.http_status}`}`), t.checked_at && o.push(`查询于 ${_(t.checked_at)}`), i && a && o.push(`显示上次成功快照；上次成功查询: ${_(t.last_success_at)}`), r.push(o.join("\n"));
	}
	return r.filter(Boolean).join("\n");
}
// src/features/tasks/taskResultPresentation.ts
function me(e, t = !1) {
	let n = String(e.status || "");
	if (n === "queued") return N(e) ? N(e) : "等待执行";
	if (n === "running") return "执行中";
	let r = j(e.result_summary);
	if (e.error_message) return D(e.error_info, e.error_message);
	if (e.task_type === "registration" || e.task_type === "registration_resume") return T("target_status", e.target_status) || "注册执行已结束";
	if (e.task_type === "plan_check") return fe(r, n, t);
	if (e.task_type === "live_check" || e.task_type === "token_refresh") return r.ok ? "账号正常" : e.task_type === "token_refresh" ? "AT 刷新失败" : "查活失败";
	if (e.task_type === "email_change") return r.email_change_confirmed ? j(r.post_change_live_check).accepted ? "邮箱已换绑 · AT 刷新已排队" : "邮箱已换绑 · AT 刷新待处理" : r.message || r.status || "邮箱换绑未完成";
	if ([
		"account_setup_retry",
		"password_setup",
		"password_change",
		"password_reset_required",
		"twofa_setup",
		"twofa_change",
		"account_completion"
	].includes(e.task_type)) return r.ok ? r.message || "账号配置操作已完成" : r.message || "账号配置操作失败";
	if (e.task_type === "codex_retry") {
		if (r.ok) {
			let e = j(r.sub2api_sync).status;
			return e === "success" ? "授权成功 · sub2api 已启用" : e === "failed" ? "授权成功 · sub2api 同步失败" : e === "cancelled" ? "授权成功 · sub2api 同步已停止" : r.credential_confirmed ? "授权成功 · 凭证已确认" : "授权成功";
		}
		return ["attention_required", "request_unknown"].includes(String(r.status)) ? "授权失败 · 未取得有效凭据" : r.message || r.status || "补跑失败";
	}
	if (e.task_type === "codex_token_refresh") return r.ok ? r.sub2_sync === "failed" ? "Token 已刷新 · sub2 同步失败" : "OAuth Token 已刷新" : "OAuth Token 刷新失败";
	if (e.task_type === "c2a_session_reimport") return r.ok ? r.message || "C2A AT 已从本地重新导入" : r.error_code || r.message || "C2A 重新导入失败，请查看任务日志";
	if (e.task_type === "sub2api_manual_upload") return r.ok ? "手动上传 Sub2API 已完成" : r.error_code || r.message || "手动上传失败，请查看任务日志";
	if (e.task_type === "c2a_scan") {
		if (n !== "success") return D(e.error_info, r.error_code || r.message || "C2A 异常扫描未完成，请查看任务日志");
		let t = r.continuation_only ? ["C2A 修复接续检查已完成"] : ["C2A 异常扫描已完成", `异常 ${r.remote_errors ?? 0} 条`];
		t.push(`刷新入队 ${r.refresh_queued ?? 0}`, `同步入队 ${r.sync_queued ?? 0}`);
		let i = (Array.isArray(r.reasons) ? M(r.reasons) : Object.entries(j(r.reasons)).map(([e, t]) => ({
			code: e,
			count: t
		}))).flatMap(({ code: e, count: t }) => {
			if (typeof e != "string" || !/^[a-z0-9_.-]{1,100}$/i.test(e) || !Number.isSafeInteger(t) || Number(t) <= 0) return [];
			let n = b({ cause_code: e });
			return [`${n === b() ? e : n} ${t}`];
		});
		return i.length && t.push(i.join("、")), t.join(" · ");
	}
	return e.task_type === "sub2api_scan" ? n === "success" ? "Sub2API 异常扫描已完成" : r.error_code || r.message || "扫描未完成，请查看任务日志" : Object.keys(r).length ? JSON.stringify(r) : "-";
}
function G(e, t = !1) {
	return String(me(e, t));
}
function he(e) {
	if (O(e)) return "";
	if (e.diagnostic_state === "stale") return "失败位置待重新核对";
	if (e.diagnostic_state === "ready") {
		let t = L(e.diagnostic?.primary?.location, (e) => T("stage", e));
		return t ? `停止于 ${t}` : e.status === "success" ? "" : "失败位置未记录";
	}
	let t = j(e.result_summary), n = j(t.auth_diagnostics), r = String(e.failure_stage || t.failure_stage || ""), i = n.operation === "password_email_fallback" ? n.cause_operation : n.operation, a = ["token_refresh", "live_check"].includes(e.task_type) && e.status !== "success" && ["login_password", "email_otp"].includes(r) && ["mfa_verify", "mfa_issue_challenge"].includes(String(i)), o = e.error_info?.stage, s = a ? "mfa_challenge" : o && ![
		"unknown",
		"complete",
		"result",
		"event",
		"queued"
	].includes(o) ? o : r;
	return s ? `失败于 ${s === r && e.failure_stage_label ? e.failure_stage_label : T("stage", s.replace(/_result$/, ""))}` : "";
}
function ge(e) {
	return e.task_type === "plan_check" ? pe(e, G(e)) : G(e);
}
// src/features/tasks/detail/model.ts
function K(e) {
	return typeof e == "object" && e && !Array.isArray(e) ? e : {};
}
var q = (e) => e == null ? "" : String(e), _e = (e) => Array.isArray(e) ? e.map(K) : [], J = (e) => Array.isArray(e) ? e.map(q) : [], ve = {
	pending: "未开始",
	queued: "排队中",
	waiting: "等待中",
	running: "执行中",
	success: "已完成",
	skipped: "已跳过",
	failed: "失败",
	recovered: "重试已恢复",
	unconfirmed: "响应记录缺失",
	not_executed: "未执行",
	request_unknown: "失败",
	record_incomplete: "记录不完整",
	debug_paused: "调试暂停",
	stopped: "已中断",
	cancelled: "已取消",
	interrupted: "已中断",
	attention_required: "失败",
	partial_success: "部分完成",
	deferred: "已延后",
	awaiting_confirmation: "等待响应",
	manual_reconcile: "失败",
	unsupported: "不支持",
	deactivated: "已停用"
}, Y = (e) => q(e.display_status || e.state || "pending").toLowerCase(), X = (e) => ve[q(e)] || q(e) || "状态记录缺失", Z = (e) => q(e.id || e.step_id), Q = (e) => ({
	authenticate: "登录验证",
	set_twofa: "配置 2FA"
})[Z(e)] || e.label || e.name || Z(e);
function ye(e, t, n, r = !1) {
	if (!t) return !0;
	let i = K(r ? e.fields : e.detail), a = n.find((e) => Z(e) === t || e.raw_stages?.includes(t)), o = a?.raw_stages || [], s = q(e.main_step_id || i.main_step_id), c = q(e.stage || i.stage), l = r ? "" : q(e.stage_label || i.stage_label), u = q(e.event_id || (r ? i.event_id : e.id));
	if (s) return s === (a?.id || t) || u === t;
	if (u === t || a && J(a.event_ids).includes(u)) return !0;
	let d = [q(e.raw_stage || i.raw_stage), ...J(e.raw_stages || i.raw_stages)], f = [
		c,
		l,
		...d
	].filter(Boolean);
	if (f.includes("nested_live_check")) {
		let e = n.find((e) => Z(e) === "refresh_token") || n.find((e) => Z(e) === "access_token");
		if (e && (Z(e) === t || a && Z(e) === Z(a))) return !0;
	}
	let p = n.filter((e) => f.some((t) => e.raw_stages?.includes(t)));
	return a && p.length > 1 ? !1 : [
		c,
		l,
		...d
	].includes(t) || f.some((e) => o.includes(e));
}
function be(e, t) {
	let n = new Set(e.map((e) => String(e.id)));
	return [...e, ...t.filter((e) => !n.has(String(e.id)))];
}
function xe(e) {
	return [...e].sort((e, t) => (Date.parse(e.created_at || "") || 0) - (Date.parse(t.created_at || "") || 0) || S(e.id, t.id));
}
function Se(e) {
	let t = Object.entries(K(e)).filter(([e, t]) => e !== "step_state" && t != null && t !== "" && (!Array.isArray(t) || t.length > 0) && (typeof t != "object" || Array.isArray(t) || Object.keys(K(t)).length > 0));
	return t.length ? Object.fromEntries(t) : null;
}
function Ce(e) {
	let t = q(K(e.detail).step_state || (e.event_type || "").replace(/^stage\./, "")).toLowerCase();
	return [
		"pending",
		"running",
		"success",
		"skipped",
		"failed"
	].includes(t) ? t : q(e.level).toUpperCase() === "ERROR" ? "failed" : "";
}
function we(e) {
	let t = e.error_info?.cause_summary || e.error_info?.summary || e.message || "";
	return !t || /^(?:远端)?(?:结果)?(?:待确认|未确认|待核验|未知)$/.test(t) ? "失败诊断记录缺失" : t;
}
function Te(e) {
	let t = K(e.evidence);
	return e.inferred === !0 || t.inferred === !0 || [
		"inferred",
		"legacy",
		"unobserved"
	].includes(q(e.evidence)) || t.source === "inferred" || t.kind === "inferred";
}
function Ee(e, t = Date.now()) {
	let n = Date.parse(e.started_at || ""), r = Date.parse(e.completed_at || ""), i = Date.parse(q(K(e.debug_pause).paused_at)), a = Y(e), o = a === "debug_paused" ? i - n : a === "running" && Number.isFinite(n) ? t - n : e.duration_ms ?? r - n;
	return Number.isFinite(o) && o >= 0 ? o : null;
}
function De(e) {
	let t = q(e);
	return /^\/api\/operations\/\d+\/runs\/\d+\/debug\/(har|page-state|screenshot)(?:\?.*)?$/.test(t) ? t : null;
}
// src/features/tasks/detail/flowPresentation.ts
var $ = (e) => (e || []).filter((e) => Y(e) !== "skipped" || !!e.execution?.condition || e.execution?.kind === "conditional");
function Oe(e) {
	let t = e.execution;
	if (t?.condition?.state === "not_met") return "条件未满足";
	let n = Y(e);
	if (n === "not_executed") return t?.dependency_state === "waiting" && t.waits_for?.length ? "未执行 · 等待子任务" : "未执行";
	if (t?.dependency_state === "blocked") return t.waits_for?.length ? "子任务未完成" : "前置阶段失败";
	if (t?.dependency_state === "waiting") return t.waits_for?.length ? "等待子任务" : "等待前置阶段";
	let r = t?.retry?.state === "recovered" ? "重试已恢复" : X(n);
	return e.record_status === "gaps" && [
		"success",
		"partial_success",
		"recovered"
	].includes(n) ? `${r} · 过程记录有缺口` : r;
}
function ke(e) {
	let t = e.execution;
	return t ? [
		t.kind === "conditional" ? "条件阶段" : t.kind === "child_task" ? "子任务" : "",
		t.parallel_group ? "并行分支" : "",
		t.retry?.state === "observed" ? "有重试记录" : ""
	].filter(Boolean) : [];
}
function Ae(e, t = []) {
	let n = e.execution, r = [];
	for (let t of e.record_gaps || []) {
		let n = e.children?.find((e) => Z(e) === t.step_id);
		r.push({
			label: "过程记录",
			value: `${n ? Q(n) : t.step_id}：${t.reason}`
		});
	}
	let i = e.depends_on || [];
	if (i.length && r.push({
		label: "依赖阶段",
		value: i.map((e) => {
			let n = t.find((t) => t.id === e);
			return n ? Q(n) : e;
		}).join("、")
	}), n?.condition) {
		let e = {
			met: "已满足",
			not_met: "未满足",
			unknown: "未确认"
		}[n.condition.state];
		r.push({
			label: "触发条件",
			value: `${n.condition.label} · ${e}`
		});
	}
	return n?.dependency_state && n.dependency_state !== "unknown" && r.push({
		label: "依赖状态",
		value: {
			waiting: n.waits_for?.length ? "等待子任务完成" : "等待前置完成",
			blocked: n.waits_for?.length ? "子任务未成功完成" : "前置阶段失败",
			satisfied: "已满足"
		}[n.dependency_state]
	}), n?.parallel_group && r.push({
		label: "并行分组",
		value: n.parallel_group
	}), n?.retry && n.retry.state !== "unknown" && r.push({
		label: "重试",
		value: `${n.retry.state === "recovered" ? "重试已恢复" : "有重试记录"}${n.retry.attempt_count ? ` · ${n.retry.attempt_count} 次尝试` : ""}`
	}), n && (r.length || n.waits_for?.length) || r.push({
		label: "关系记录",
		value: "没有足够证据确定依赖或并行关系"
	}), e.observed_order != null && r.push({
		label: "首次记录",
		value: `第 ${e.observed_order} 个被记录的阶段`
	}), r;
}
function je(e, t = []) {
	let n = [];
	e.depends_on?.length && n.push("前置：" + e.depends_on.map((e) => {
		let n = t.find((t) => Z(t) === e);
		return n ? Q(n) : e;
	}).join("、"));
	let r = e.execution?.waits_for;
	if (r?.length) {
		let e = r.filter((e) => e.task_id).map((e) => "#" + e.task_id);
		n.push(e.length ? "等待子任务 " + e.join("、") : "等待关联子任务");
	}
	return e.execution?.condition?.label && n.push("条件：" + e.execution.condition.label), e.execution?.parallel_group && n.push("并行：" + e.execution.parallel_group), n;
}
// src/features/tasks/detail/StepRelations.vue?vue&type=script&setup=true&lang.ts
var Me = { class: "tc-step-relations" }, Ne = /*#__PURE__*/ f(/* @__PURE__ */ e({
	__name: "StepRelations",
	props: {
		step: {},
		siblings: {}
	},
	setup(e) {
		let r = e, i = u(() => Ae(r.step, r.siblings));
		return (r, s) => (t(), m("dl", Me, [(t(!0), m(o, null, n(i.value, (e) => (t(), m("div", { key: e.label }, [c("dt", null, l(e.label), 1), c("dd", null, l(e.value), 1)]))), 128)), (t(!0), m(o, null, n(e.step.execution?.waits_for || [], (e, n) => (t(), m("div", { key: `${e.task_id}:${e.run_id}:${n}` }, [s[1] ||= c("dt", null, "关联子任务", -1), c("dd", null, [e.task_id ? (t(), m(o, { key: 0 }, [
			h(l(p(T)("task_type", e.task_type)) + " #" + l(e.task_id), 1),
			e.run_id ? (t(), m(o, { key: 0 }, [h(" · 运行 #" + l(e.run_id), 1)], 64)) : a("", !0),
			e.status ? (t(), m(o, { key: 1 }, [h(" · " + l(p(X)(e.status)), 1)], 64)) : a("", !0)
		], 64)) : (t(), m(o, { key: 1 }, [s[0] ||= h("子任务关联标识未记录", -1), e.status ? (t(), m(o, { key: 0 }, [h(" · " + l(p(X)(e.status)), 1)], 64)) : a("", !0)], 64))])]))), 128))]));
	}
}), [["__scopeId", "data-v-0a804dc8"]]), Pe = { class: "tc-step-evidence" }, Fe = {
	key: 0,
	class: "tc-step-evidence__summary"
}, Ie = { class: "tc-detail-facts" }, Le = { key: 0 }, Re = {
	key: 1,
	class: "tc-technical"
}, ze = { class: "tc-attempt-list" }, Be = { key: 0 }, Ve = {
	key: 2,
	class: "tc-technical"
}, He = { class: "tc-attempt-list" }, Ue = { class: "tc-event-meta" }, We = {
	key: 3,
	class: "tc-technical"
}, Ge = {
	key: 4,
	class: "tc-technical"
}, Ke = /* @__PURE__ */ e({
	__name: "StepEvidence",
	props: {
		step: {},
		siblings: {}
	},
	setup(e) {
		return (i, s) => {
			let u = g("StepEvidence", !0);
			return t(), m("section", Pe, [
				e.step.reason || e.step.message ? (t(), m("p", Fe, l(e.step.reason || e.step.message), 1)) : a("", !0),
				c("dl", Ie, [
					c("div", null, [s[0] ||= c("dt", null, "状态", -1), c("dd", null, l(p(Oe)(e.step)), 1)]),
					c("div", null, [s[1] ||= c("dt", null, "开始", -1), c("dd", null, l(p(_)(e.step.started_at)), 1)]),
					c("div", null, [s[2] ||= c("dt", null, "结束", -1), c("dd", null, l(p(_)(e.step.completed_at)), 1)]),
					c("div", null, [s[3] ||= c("dt", null, "耗时", -1), c("dd", null, l(p(E)(p(Ee)(e.step))), 1)]),
					e.step.raw_stages?.length ? (t(), m("div", Le, [s[4] ||= c("dt", null, "原始阶段", -1), c("dd", null, l(e.step.raw_stages.join("、")), 1)])) : a("", !0)
				]),
				r(Ne, {
					step: e.step,
					siblings: e.siblings
				}, null, 8, ["step", "siblings"]),
				e.step.step_instances?.length ? (t(), m("details", Re, [c("summary", null, "阶段实例（" + l(e.step.step_instances.length) + "）", 1), c("ol", ze, [(t(!0), m(o, null, n(e.step.step_instances, (e, n) => (t(), m("li", { key: p(q)(e.step_instance_id) || n }, [
					c("strong", null, "记录 " + l(n + 1) + " · " + l(p(X)(e.state)), 1),
					c("p", null, l(p(_)(e.started_at)) + " → " + l(p(_)(e.completed_at)), 1),
					e.message ? (t(), m("p", Be, l(e.message), 1)) : a("", !0)
				]))), 128))])])) : a("", !0),
				e.step.attempts?.length ? (t(), m("details", Ve, [c("summary", null, "阶段事件（" + l(e.step.attempts.length) + "）", 1), c("ol", He, [(t(!0), m(o, null, n(e.step.attempts, (e, n) => (t(), m("li", { key: p(q)(e.event_id) || n }, [
					c("div", Ue, [c("strong", null, "记录 " + l(n + 1) + " · " + l(p(X)(e.display_status || e.state)), 1), c("time", null, l(!e.created_at && e.event_time_known === !1 ? "发生时间未记录" : p(_)(p(q)(e.created_at))), 1)]),
					c("p", null, l(e.message || "无补充说明"), 1),
					c("small", null, [h(l(e.raw_stage_label || e.raw_stage), 1), e.event_id ? (t(), m(o, { key: 0 }, [h(" · 事件 " + l(e.event_id), 1)], 64)) : a("", !0)]),
					c("details", null, [s[5] ||= c("summary", null, "技术字段", -1), c("pre", null, l(JSON.stringify(e, null, 2)), 1)])
				]))), 128))])])) : a("", !0),
				p($)(e.step.children).length ? (t(), m("details", We, [c("summary", null, "子步骤（" + l(p($)(e.step.children).length) + "）", 1), (t(!0), m(o, null, n(p($)(e.step.children), (n) => (t(), m("section", {
					key: n.id,
					class: "tc-child-step"
				}, [c("h4", null, [h(l(p(Q)(n)) + " ", 1), c("span", null, l(p(X)(p(Y)(n))), 1)]), r(u, {
					step: n,
					siblings: e.step.children
				}, null, 8, ["step", "siblings"])]))), 128))])) : a("", !0),
				e.step.evidence && Object.keys(p(K)(e.step.evidence)).length ? (t(), m("details", Ge, [s[6] ||= c("summary", null, "步骤证据", -1), c("pre", null, l(JSON.stringify(e.step.evidence, null, 2)), 1)])) : a("", !0)
			]);
		};
	}
}), qe = 25;
function Je(e) {
	let t = d(!1), n = d(!1), r = d(""), a = d(null), o = te();
	async function s(t = 0) {
		let i = o.start();
		n.value = !0, r.value = "";
		try {
			let n = await ee.diagnosticItems(e(), t, qe, i.signal);
			i.isCurrent() && (a.value = n);
		} catch (e) {
			i.isCurrent() && !i.signal.aborted && (r.value = e instanceof Error ? e.message : "明细读取失败");
		} finally {
			i.isCurrent() && (i.finish(), n.value = !1);
		}
	}
	function c(e) {
		t.value = e, e && !a.value && !n.value && s();
	}
	return i(e, () => {
		o.cancel(), a.value = null, t.value && s();
	}), {
		loading: n,
		error: r,
		page: a,
		setOpen: c,
		retry: () => s(a.value?.offset || 0),
		previous: () => s(Math.max(0, (a.value?.offset || 0) - qe)),
		next: () => s(a.value?.next_offset || 0)
	};
}
// src/features/tasks/detail/DiagnosticItems.vue?vue&type=script&setup=true&lang.ts
var Ye = {
	key: 0,
	role: "alert"
}, Xe = {
	key: 1,
	role: "status"
}, Ze = ["onClick"], Qe = { key: 1 }, $e = ["disabled"], et = ["disabled"], tt = /* @__PURE__ */ e({
	__name: "DiagnosticItems",
	props: { detailRef: {} },
	emits: ["child"],
	setup(e, { emit: r }) {
		let i = e, s = r, { loading: u, error: d, page: f, setOpen: g, retry: _, previous: v, next: y } = Je(() => i.detailRef);
		function b(e) {
			let t = x(e.task_id);
			t && s("child", t, x(e.run_id));
		}
		function S(e) {
			g(e.target.open);
		}
		return (e, r) => (t(), m("details", { onToggle: S }, [
			r[4] ||= c("summary", null, "查看完整逐项结果", -1),
			p(d) ? (t(), m("p", Ye, [h(l(p(d)) + " ", 1), c("button", {
				type: "button",
				onClick: r[0] ||= (...e) => p(_) && p(_)(...e)
			}, "重试")])) : a("", !0),
			p(u) ? (t(), m("p", Xe, "正在读取逐项结果…")) : a("", !0),
			p(f) ? (t(), m(o, { key: 2 }, [
				c("p", null, " 共 " + l(p(f).total) + " 项，当前 " + l(p(f).total ? p(f).offset + 1 : 0) + "–" + l(p(f).offset + p(f).items.length), 1),
				c("ul", null, [(t(!0), m(o, null, n(p(f).items, (e, n) => (t(), m("li", { key: n }, [
					e.task_id ? (t(), m("button", {
						key: 0,
						type: "button",
						class: "ui-link",
						onClick: (t) => b(e)
					}, [h(" 任务 #" + l(e.task_id), 1), e.run_id ? (t(), m(o, { key: 0 }, [h(" · 运行 #" + l(e.run_id), 1)], 64)) : a("", !0)], 8, Ze)) : (t(), m("span", Qe, "项目 " + l(e.key || e.member_id || p(f).offset + n + 1), 1)),
					h(" · " + l(p(T)("status", e.status || e.execution_status)) + " ", 1),
					e.reason_code || e.error_code ? (t(), m(o, { key: 2 }, [h(" · " + l(p(I)(String(e.reason_code || e.error_code))), 1)], 64)) : a("", !0),
					c("details", null, [r[3] ||= c("summary", null, "原始明细", -1), c("pre", null, l(JSON.stringify(e, null, 2)), 1)])
				]))), 128))]),
				c("button", {
					type: "button",
					disabled: p(u) || p(f).offset === 0,
					onClick: r[1] ||= (...e) => p(v) && p(v)(...e)
				}, "上一页", 8, $e),
				c("button", {
					type: "button",
					disabled: p(u) || p(f).next_offset == null,
					onClick: r[2] ||= (...e) => p(y) && p(y)(...e)
				}, "下一页", 8, et)
			], 64)) : a("", !0)
		], 32));
	}
}), nt = {
	class: "tc-diagnostic-panel",
	"aria-label": "规范诊断"
}, rt = { key: 0 }, it = { key: 1 }, at = { key: 2 }, ot = { key: 3 }, st = {
	key: 4,
	"aria-label": "本次其他问题"
}, ct = {
	key: 5,
	"aria-label": "关联原因"
}, lt = ["onClick"], ut = { key: 1 }, dt = {
	key: 6,
	"aria-label": "逐项结果汇总"
}, ft = { key: 0 }, pt = { key: 1 }, mt = ["onClick"], ht = { key: 2 }, gt = { key: 7 }, _t = { class: "tc-technical" }, vt = {
	key: 2,
	class: "tc-technical"
}, yt = /*#__PURE__*/ f(/* @__PURE__ */ e({
	__name: "DiagnosticPanel",
	props: {
		diagnostic: {},
		state: {},
		revision: {},
		raw: {}
	},
	emits: ["child"],
	setup(e, { emit: r }) {
		let i = e, d = r, f = u(() => L(i.diagnostic?.primary?.location, (e) => T("stage", e))), g = {
			historical: "历史原因",
			child: "子任务原因",
			recovered: "已恢复的问题",
			cleanup: "清理问题"
		}, _ = {
			all_failed: "全部失败",
			partial_failure: "部分失败",
			partial_success: "部分完成",
			all_succeeded: "全部成功",
			success: "全部成功",
			failed: "失败",
			empty: "无处理项"
		}, v = {
			total: "总计",
			succeeded: "成功",
			failed: "失败",
			blocked: "受阻",
			skipped: "跳过",
			cancelled: "取消",
			pending: "待处理",
			unconfirmed: "未确认",
			partial: "部分完成"
		}, y = u(() => Object.entries(i.diagnostic?.aggregate?.counts ?? {})), b = u(() => {
			let e = i.diagnostic?.aggregate?.detail_ref;
			return e && [
				"task_results",
				"bulk_items",
				"child_runs"
			].includes(e.kind) ? e : null;
		});
		return (r, i) => (t(), m("section", nt, [e.state === "stale" ? (t(), m(o, { key: 0 }, [i[1] ||= c("strong", null, "诊断已过期", -1), i[2] ||= c("p", null, "来源或证据已变化，失败位置与具体原因需要重新核对。", -1)], 64)) : e.diagnostic ? (t(), m(o, { key: 1 }, [
			e.diagnostic.primary ? (t(), m("p", rt, [c("strong", null, l(p(I)(e.diagnostic.primary.reason_code)), 1), c("span", null, " · " + l(p(F)[e.diagnostic.primary.category]), 1)])) : a("", !0),
			e.diagnostic.primary ? (t(), m("p", it, "停止位置：" + l(f.value || "失败位置未记录"), 1)) : a("", !0),
			e.diagnostic.last_success ? (t(), m("p", at, " 已确认完成：" + l(p(L)(e.diagnostic.last_success, (e) => p(T)("stage", e))), 1)) : a("", !0),
			e.diagnostic.last_observed_stage ? (t(), m("p", ot, " 最后观测进度：" + l(p(T)("stage", e.diagnostic.last_observed_stage)), 1)) : a("", !0),
			(t(!0), m(o, null, n(e.diagnostic.actions, (e, r) => (t(), m("div", {
				key: r,
				class: "tc-diagnostic-action"
			}, [c("strong", null, l(p(se)(e.operation) || `动作 ${r + 1}`), 1), c("dl", null, [(t(!0), m(o, null, n(p(ce)(e), (e) => (t(), m(o, { key: e.axis }, [c("dt", null, l(e.axis), 1), c("dd", null, l(e.text), 1)], 64))), 128))])]))), 128)),
			e.diagnostic.issues.length ? (t(), m("ul", st, [(t(!0), m(o, null, n(e.diagnostic.issues, (e, n) => (t(), m("li", { key: n }, [
				h(l(p(I)(e.reason_code)) + " · " + l(p(F)[e.category]), 1),
				e.location ? (t(), m(o, { key: 0 }, [h(" · " + l(p(L)(e.location, (e) => p(T)("stage", e))), 1)], 64)) : a("", !0),
				e.evidence.country ? (t(), m(o, { key: 1 }, [h(" · " + l(e.evidence.country), 1)], 64)) : a("", !0)
			]))), 128))])) : a("", !0),
			e.diagnostic.related_causes.length ? (t(), m("ul", ct, [(t(!0), m(o, null, n(e.diagnostic.related_causes, (e, n) => (t(), m("li", { key: n }, [
				h(l(g[e.relation]) + "：" + l(p(I)(e.reason_code)) + " ", 1),
				e.task_id ? (t(), m("button", {
					key: 0,
					type: "button",
					class: "ui-link",
					onClick: (t) => d("child", e.task_id, e.run_id)
				}, [h(" 任务 #" + l(e.task_id), 1), e.run_id ? (t(), m(o, { key: 0 }, [h(" · 运行 #" + l(e.run_id), 1)], 64)) : a("", !0)], 8, lt)) : a("", !0),
				e.diagnostic_revision == null ? a("", !0) : (t(), m("span", ut, " · 诊断版本 " + l(e.diagnostic_revision), 1))
			]))), 128))])) : a("", !0),
			e.diagnostic.aggregate ? (t(), m("div", dt, [
				c("strong", null, l(_[e.diagnostic.aggregate.observed_outcome || ""] || "逐项结果"), 1),
				y.value.length ? (t(), m("p", ft, l(y.value.map(([e, t]) => `${v[e] || e} ${t}`).join(" · ")), 1)) : (t(), m("p", pt, "未记录逐项数量统计")),
				c("ul", null, [(t(!0), m(o, null, n(e.diagnostic.aggregate.reason_groups, (e) => (t(), m("li", { key: e.reason_code }, [h(l(p(I)(e.reason_code)) + "：" + l(e.count) + " ", 1), (t(!0), m(o, null, n(e.samples, (e, n) => (t(), m(o, { key: n }, [e.task_id ? (t(), m("button", {
					key: 0,
					type: "button",
					class: "ui-link",
					onClick: (t) => d("child", e.task_id, e.run_id || null)
				}, [h(" · 任务 #" + l(e.task_id), 1), e.run_id ? (t(), m(o, { key: 0 }, [h(" / 运行 #" + l(e.run_id), 1)], 64)) : a("", !0)], 8, mt)) : a("", !0)], 64))), 128))]))), 128))]),
				e.diagnostic.aggregate.omitted_group_count ? (t(), m("p", ht, " 另有 " + l(e.diagnostic.aggregate.omitted_group_count) + " 组原因、" + l(e.diagnostic.aggregate.omitted_failed_count || 0) + " 项失败，完整结果见逐项明细。 ", 1)) : a("", !0),
				b.value ? (t(), s(tt, {
					key: 3,
					"detail-ref": b.value,
					onChild: i[0] ||= (e, t) => d("child", e, t)
				}, null, 8, ["detail-ref"])) : a("", !0)
			])) : a("", !0),
			e.diagnostic.primary?.evidence.refs.length ? (t(), m("p", gt, [i[3] ||= h(" 依据：", -1), (t(!0), m(o, null, n(e.diagnostic.primary.evidence.refs, (e, n) => (t(), m("span", { key: n }, l(n ? "、" : "") + l(e.event_id ? `事件 #${e.event_id}` : e.run_id ? `运行 #${e.run_id}` : "本次结构化结果"), 1))), 128))])) : a("", !0),
			c("details", _t, [c("summary", null, "诊断技术详情 · 版本 " + l(e.revision || 0), 1), c("pre", null, l(JSON.stringify(e.diagnostic, null, 2)), 1)])
		], 64)) : a("", !0), e.raw ? (t(), m("details", vt, [i[4] ||= c("summary", null, "原始记录", -1), c("pre", null, l(e.raw), 1)])) : a("", !0)]));
	}
}), [["__scopeId", "data-v-5371eee2"]]);
export { I as A, T as B, Y as C, ge as D, he as E, D as F, w as H, E as I, O as L, k as M, ie as N, R as O, ae as P, j as R, Q as S, q as T, C as V, xe as _, ke as a, Ee as b, $ as c, Te as d, we as f, K as g, be as h, je as i, N as j, le as k, De as l, Se as m, Ke as n, Ae as o, ye as p, Ne as r, Oe as s, yt as t, Ce as u, X as v, J as w, Z as x, _e as y, oe as z };
