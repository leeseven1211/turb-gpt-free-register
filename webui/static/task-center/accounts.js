import { $ as e, A as t, C as n, D as r, F as i, K as a, L as o, M as s, N as c, Q as l, R as u, S as d, U as f, _ as p, a as m, at as h, c as g, d as _, et as v, f as y, ft as b, g as x, h as S, ht as C, it as w, j as T, k as E, l as D, m as O, mt as k, n as A, nt as j, o as M, q as N, rt as P, s as ee, t as F, tt as I, ut as L, v as R, x as z } from "./_plugin-vue_export-helper-BjR0h-zT.js";
import { a as te, c as ne, d as re, i as ie, l as ae, n as oe, o as se, r as ce, s as le, t as ue, u as de } from "./queryAdapter-BozLQLX7.js";
import { t as fe } from "./useVisibilityGate-DALiip42.js";
import { t as pe } from "./ListPagination-tUD_RcyW.js";
import { n as me, r as he, t as ge } from "./ListFilterSummary-3Ygd-SvC.js";
import { t as _e } from "./MobileListTools-Cp-udG4g.js";
import { n as ve, t as ye } from "./ColumnResizer-CQJ5BWt2.js";
import { n as be } from "./usePageScroll-LtKp46lw.js";
import { a as xe, i as Se, n as Ce, r as we } from "./ChoiceSurface-qEdZMeq6.js";
import { n as Te, r as B, t as Ee } from "./client-CRe32H5F.js";
import { t as De } from "./useAbortableRequest-D161P9N1.js";
import { t as Oe } from "./useNativeDialog-CEe8I01x.js";
import { a as ke, n as Ae } from "./taskIds-BlchWwUp.js";
import { n as je } from "./teams-DhKWSSdx.js";
import { n as Me, t as V } from "./dialogService-B_vw-SQL.js";
import { a as Ne, i as Pe, t as Fe } from "./bulkMutations-2DN7GvDH.js";
// src/features/accounts/accountFilterLabels.ts
var Ie = {
	...Object.fromEntries(Object.values(re.fields).map((e) => [e.group, e.labels])),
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
	token: {
		has: "有 Token",
		none: "无 Token"
	},
	run_count: {
		0: "0 次",
		1: "1 次",
		2: "2 次",
		3: "3 次",
		"4+": "4 次及以上"
	}
};
function H(e) {
	return e;
}
function Le(e) {
	let t = H(e);
	return [
		"account_status",
		"codex_status",
		"codex_credential_state"
	].some((e) => String(t[e] ?? "").toLowerCase() === "deactivated");
}
function Re(e, t) {
	let n = String(t ?? "").toLowerCase();
	if (e === "plan") return n === "unqueried" ? "未查询" : n ? n.charAt(0).toUpperCase() + n.slice(1) : "-";
	if (e === "quota" && n.includes("+")) {
		let e = Ie.quota ?? {};
		return n.split("+").map((t) => Object.hasOwn(e, t) ? e[t] : t).join(" + ");
	}
	let r = Object.hasOwn(Ie, e) ? Ie[e] : void 0;
	return (r && Object.hasOwn(r, n) ? r[n] : void 0) || n || "-";
}
function ze(e) {
	let t = String(e ?? "").trim().toLowerCase(), n = re.fields.registration_driver.labels;
	return Object.hasOwn(n, t) ? n[t] : n.unknown;
}
function Be(e) {
	if (e == null || e === "") return "-";
	let t = e instanceof Date ? e : new Date(String(e));
	if (Number.isNaN(t.getTime())) {
		let t = String(e).trim();
		return t ? `无效时间：${t}` : "时间缺失";
	}
	let n = (e) => String(e).padStart(2, "0");
	return `${t.getFullYear()}-${n(t.getMonth() + 1)}-${n(t.getDate())} ${n(t.getHours())}:${n(t.getMinutes())}:${n(t.getSeconds())}`;
}
function U(e, t = !1) {
	if (!e) return "";
	try {
		let n = e instanceof Date ? e : new Date(String(e));
		if (Number.isNaN(n.getTime())) {
			let n = String(e).replace("T", " ").replace(/(\+00:00|Z)$/, "");
			return t ? n.slice(0, 10) : n;
		}
		let r = (e) => String(e).padStart(2, "0"), i = `${n.getFullYear()}-${r(n.getMonth() + 1)}-${r(n.getDate())}`;
		return t ? i : `${i} ${r(n.getHours())}:${r(n.getMinutes())}`;
	} catch {
		return String(e);
	}
}
function Ve(e) {
	let t = String(e ?? "").toLowerCase();
	return t === "monthly" ? "月付" : t === "yearly" || t === "annual" || t === "annually" ? "年付" : String(e ?? "");
}
function He(e) {
	let t = H(e), n = t.discount_amount, r = String(t.discount_type ?? "").toLowerCase();
	if (n == null || n === "") return "";
	let i = Number(n);
	return r === "percentage" && !Number.isNaN(i) ? `${String(i)}折扣`.replace(/^(\d+(?:\.\d+)?)折扣$/, "$1%折扣") : Number.isNaN(i) ? `${String(n)}折扣` : `${i}折扣`;
}
function Ue(e = []) {
	let t = Array.isArray(e) ? e : [], n = t.find((e) => e?.key === "ACCOUNT_AT_REFRESH_DRIVER"), r = String(n?.value ?? "protocol").trim().toLowerCase() === "browser_roxy" ? "browser_roxy" : "protocol", i = t.find((e) => e?.key === "ACCOUNT_AT_REFRESH_ROXY_DEBUG_ENABLED")?.value, a = i === !0 || String(i ?? "").trim().toLowerCase() === "true", o = String(t.find((e) => e?.key === "OPENAI_PROTOCOL_VERSION")?.value ?? "v1").trim().toLowerCase(), s = ["v2", "v3"].includes(o) ? o : "v1", c = n ? r === "browser_roxy" ? "Roxy 指纹浏览器" : `协议刷新（${s}）` : "已保存的刷新驱动", l = r === "protocol" && s === "v3" ? `使用${c}先复用该账号有效的登录会话；会话失效或尚未保存时，按实际挑战完成密码、2FA 或邮箱验证，核对账号身份并保存最新 accessToken。` : `使用${c}重新登录，按实际挑战完成密码、2FA 或邮箱验证，并保存最新 accessToken。`;
	return {
		driver: r,
		debugEnabled: a,
		label: c,
		description: l,
		debugDescription: a ? "Roxy 刷新调试已开启：实际使用 Roxy 时将显示浏览器并全程抓包；失败保留窗口，可从任务日志查看现场并下载 HAR。" : "",
		title: l + (a ? " Roxy 调试已开启，失败保留窗口。" : "")
	};
}
// src/features/accounts/accountPromotionResults.ts
var We = [
	"free_trial",
	"discount",
	"other_promo",
	"none",
	"unknown"
];
function Ge(e) {
	let t = H(e), n = String(t.plus_promo_kind ?? "").trim().toLowerCase();
	if (We.includes(n)) return n;
	let r = t.plus_promo_discount_percentage ?? t.plus_trial_discount_percentage, i = r == null || r === "" ? NaN : Number(r), a = String(t.plus_promo_campaign_id ?? t.plus_trial_campaign_id ?? "").trim().toLowerCase(), o = [
		a,
		t.plus_promo_title ?? t.plus_trial_title,
		t.plus_promo_promotion_type,
		t.plus_promo_promotion_type_label ?? t.plus_trial_promotion_type_label
	].join(" ").toLowerCase();
	return i === 100 ? "free_trial" : Number.isFinite(i) && i > 0 && i < 100 || o.includes("pct-off") || o.includes("discount") || o.includes("% off") ? "discount" : o.includes("free trial") || a.includes("-free") || a.includes("trial") ? "free_trial" : o.trim() ? "other_promo" : t.plus_discount_eligible === !0 ? "discount" : t.plus_promo_eligible === !0 || t.plus_trial_eligible === !0 ? "unknown" : "none";
}
function Ke(e) {
	return {
		go: "Go",
		plus: "Plus",
		team: "Team（Business）"
	}[e] || "Plus";
}
function qe(e) {
	let t = H(e);
	if (Array.isArray(t.account_promotions)) {
		let e = t.account_promotions;
		return [
			"go",
			"plus",
			"team"
		].flatMap((t) => {
			let n = e.filter((e) => e && String(e.plan ?? "").toLowerCase() === t);
			return n.length ? n.map((e) => {
				let n = String(e.kind ?? "").toLowerCase();
				return {
					...e,
					plan: t,
					kind: We.includes(n) ? n : "unknown"
				};
			}) : t === "team" ? [] : [{
				plan: t,
				kind: "unknown"
			}];
		});
	}
	let n = String(t.current_plan_type ?? t.plan_type ?? "").toLowerCase();
	return [{
		plan: "go",
		kind: "pending",
		summary: "旧查询未记录 Go 优惠，请重新查询套餐"
	}, {
		plan: "plus",
		kind: n && n !== "free" ? "not_applicable" : Ge(t),
		title: t.plus_promo_title ?? t.plus_trial_title,
		campaign_id: t.plus_promo_campaign_id ?? t.plus_trial_campaign_id,
		discount_percentage: t.plus_promo_discount_percentage ?? t.plus_trial_discount_percentage,
		duration_num_periods: t.plus_promo_duration_num_periods ?? t.plus_trial_duration_num_periods,
		duration_period: t.plus_promo_duration_period ?? t.plus_trial_duration_period
	}];
}
function Je(e) {
	let t = String(e?.error ?? "").trim();
	if (t) return t;
	let n = Number(e?.http_status);
	return Number.isFinite(n) && n > 0 ? `HTTP ${n}` : "";
}
function Ye(e, t = "") {
	let n = String(e ?? "").toLowerCase();
	return n === "queued" ? "新任务排队中" : n === "running" ? "新任务正在执行" : n === "failed" ? `本次查询失败: ${t || "未知错误"}` : n === "cancelled" ? `本次查询已取消${t ? `: ${t}` : ""}` : "";
}
function Xe(e, t = "") {
	let n = String(e?.country ?? "").trim().toUpperCase(), r = String(e?.status ?? "").trim().toLowerCase(), i = String(t ?? "").trim().toLowerCase(), a = e?.result && typeof e.result == "object" ? e.result : null, o = !!(a && Object.keys(a).length && e?.last_success_at), s = (e, t = !1) => e.map((e) => ({
		...e,
		country: n,
		stale: t
	})), c = ["queued", "running"].includes(i), l = ["failed", "cancelled"].includes(i);
	if (r === "success" && c) return {
		country: n,
		items: s(a ? qe(a) : ["go", "plus"].map((e) => ({
			plan: e,
			kind: "unknown"
		})), !0),
		stale: !0,
		context: `${n}：${i === "queued" ? "新任务排队中" : "新任务正在执行"}；沿用上次成功快照${e?.checked_at ? `；上次成功查询: ${String(e.checked_at)}` : ""}`
	};
	if (["queued", "running"].includes(r) && l) {
		let t = i === "cancelled";
		return o && a ? {
			country: n,
			items: s(qe(a), !0),
			stale: !0,
			context: `${n}：${t ? "已取消" : "查询中断"}；显示上次成功快照；上次成功查询: ${String(e.last_success_at)}`
		} : {
			country: n,
			items: ["go", "plus"].map((e) => ({
				plan: e,
				kind: t ? "cancelled" : "failed",
				country: n
			})),
			stale: !1,
			context: `${n}：${t ? "已取消" : "查询中断"}`
		};
	}
	if (r === "queued" || r === "running") return {
		country: n,
		items: ["go", "plus"].map((e) => ({
			plan: e,
			kind: "pending",
			country: n
		})),
		stale: !1,
		context: `${n}：${r === "queued" ? "查询排队中" : "查询中"}${e?.checked_at ? `；记录于 ${String(e.checked_at)}` : ""}`
	};
	if (r === "success") return {
		country: n,
		items: s(a ? qe(a) : ["go", "plus"].map((e) => ({
			plan: e,
			kind: "unknown"
		}))),
		stale: !1,
		context: e?.checked_at ? `${n}：查询于 ${String(e.checked_at)}` : `${n}：查询完成`
	};
	let u = Je(e) || (r === "cancelled" ? "查询已取消" : "未知错误");
	return o && a ? {
		country: n,
		items: s(qe(a), !0),
		stale: !0,
		context: `${n}：显示上次成功快照；上次成功查询: ${String(e.last_success_at)}；本次查询${r === "cancelled" ? "取消" : "失败"}: ${u}`
	} : {
		country: n,
		items: ["go", "plus"].map((e) => ({
			plan: e,
			kind: r === "cancelled" ? "cancelled" : "failed",
			country: n
		})),
		stale: !1,
		context: `${n}：本次查询${r === "cancelled" ? "取消" : "失败"}: ${u}`
	};
}
function Ze(e) {
	let t = H(e);
	if (Array.isArray(t.plan_check_countries) && t.plan_check_countries.length === 0) return [];
	let n = Array.isArray(t.plan_check_country_results) ? t.plan_check_country_results.filter((e) => e && String(e.country ?? "").trim()) : [];
	if (n.length) return n.map((e) => ({
		...Xe(e, String(t.plan_check_status ?? "")),
		checkedAt: [e.checked_at, e.last_success_at].map((e) => Date.parse(String(e ?? ""))).find(Number.isFinite) ?? 0,
		queryContext: ["failed", "cancelled"].includes(String(e.status ?? "").toLowerCase()) ? Ye(e.status, Je(e)) : ""
	}));
	let r = Array.isArray(t.account_promotions) ? qe(t).filter((e) => String(e.country ?? "").trim()) : [];
	if (!r.length) return [];
	let i = /* @__PURE__ */ new Map();
	return r.forEach((e) => {
		let t = String(e.country ?? "").trim().toUpperCase(), n = i.get(t) ?? [];
		n.push({
			...e,
			country: t
		}), i.set(t, n);
	}), [...i.entries()].map(([e, t]) => ({
		country: e,
		items: [
			"go",
			"plus",
			"team"
		].flatMap((n) => {
			let r = t.filter((e) => e.plan === n);
			return r.length ? r : n === "team" ? [] : [{
				plan: n,
				kind: "unknown",
				country: e
			}];
		}),
		stale: t.some((e) => e.stale === !0),
		context: `${e}：${t.some((e) => e.stale === !0) ? "显示上次成功快照" : "查询结果"}`
	}));
}
// src/features/accounts/accountPromotionSummary.ts
function Qe(e) {
	let t = Array.isArray(e.payment_method_types) ? e.payment_method_types : [], n = {
		card: "银行卡",
		link: "Link",
		upi: "UPI"
	};
	return [...new Set(t.filter((e) => typeof e == "string").map((e) => e.trim().toLowerCase()).filter((e) => /^[a-z][a-z0-9_-]{0,63}$/.test(e) && !/^(?:cs_(?:live|test)|oaics|(?:pk|sk)_(?:live|test))(?:_|$)/.test(e) && !e.includes("secret")).map((e) => Object.hasOwn(n, e) ? n[e] : e))];
}
function $e(e) {
	let t = String(e.country ?? "").trim().toUpperCase(), n = String(e.checkout_country ?? "").trim().toUpperCase();
	if (t && n && t !== n) return "mismatched";
	let r = String(e.checkout_status ?? "").toLowerCase();
	return [
		"success",
		"failed",
		"skipped"
	].includes(r) ? r : "";
}
function et(e) {
	let t = e.checkout_amount_due_minor, n = e.checkout_currency_exponent, r = typeof e.checkout_currency == "string" ? e.checkout_currency.trim().toUpperCase() : "";
	if (typeof t != "number" || !Number.isSafeInteger(t) || t < 0 || typeof n != "number" || !Number.isInteger(n) || n < 0 || n > 3 || !/^[A-Z]{3}$/.test(r)) return "";
	let i = String(t).padStart(n + 1, "0");
	return `${n ? `${i.slice(0, -n)}.${i.slice(-n)}`.replace(/\.?0+$/, "") : i} ${r}`;
}
function tt(e) {
	return (typeof e.checkout_error == "string" ? e.checkout_error : "").replace(/https?:\/\/[^\s；，]+/gi, "[链接已隐藏]").replace(/\b(?:cs_(?:live|test)|oaics|(?:pk|sk)_(?:live|test))_[a-z0-9_-]+\b/gi, "[结账标识已隐藏]").replace(/\b[^\s；，]*secret[^\s；，]*\b/gi, "[凭据已隐藏]").slice(0, 240).trim();
}
function nt(e) {
	let t = $e(e);
	if (t === "failed" || t === "skipped") {
		let n = tt(e), r = e.checkout_http_status, i = typeof r == "number" && Number.isInteger(r) && r >= 100 && r <= 599 ? `HTTP ${r}` : "";
		return [t === "failed" ? "支付方式查询失败" : "支付方式待查询", n || i].filter(Boolean);
	}
	if (t === "mismatched") return ["支付方式: 待查询"];
	let n = Qe(e), r = t === "success" ? et(e) : "", i = String(e.session_type ?? "").toLowerCase(), a = t === "success" && ["cs_live", "oaics"].includes(i) ? i : "";
	return [
		r ? `实际应付: ${r}` : "",
		a ? `结账会话: ${a}` : "",
		`支付方式: ${n.join(" ") || (t === "success" ? "未返回" : "待查询")}`
	].filter(Boolean);
}
// src/features/accounts/accountPromotionDisplay.ts
var rt = {
	free_trial: 0,
	discount: 1,
	other_promo: 2,
	unknown: 3,
	pending: 4,
	failed: 5,
	cancelled: 5,
	none: 6,
	not_applicable: 7
};
function it(e, t) {
	let n = (rt[e.kind] ?? 3) - (rt[t.kind] ?? 3);
	if (n) return n;
	if (["free_trial", "discount"].includes(e.kind)) {
		let n = (e) => {
			let t = Number(e.discount_percentage);
			return Number.isFinite(t) && t > 0 && t <= 100 ? t : 0;
		}, r = n(t) - n(e);
		if (e.kind === "discount" && r) return r;
		let i = (e) => {
			let t = {
				day: 1,
				week: 7,
				month: 30,
				year: 365
			}, n = typeof e.duration_num_periods == "boolean" ? 0 : Number(e.duration_num_periods);
			return Number.isFinite(n) && n > 0 ? n * (t[String(e.duration_period ?? "").toLowerCase()] || 0) : 0;
		}, a = i(t) - i(e);
		if (a) return a;
	}
	return Number(t.plan === "plus") - Number(e.plan === "plus");
}
function at(e) {
	let t = Number(e.duration_num_periods), n = {
		month: "个月",
		year: "年",
		week: "周",
		day: "天"
	}[String(e.duration_period ?? "").toLowerCase()], r = Number.isFinite(t) && t > 0 && n ? ` ${t}${n}` : "";
	if (e.kind === "free_trial") return `${e.plan === "team" ? "免费试用" : "免费"}${r}`;
	if (e.kind === "discount") {
		let t = e.discount_percentage, n = t == null || t === "" ? NaN : Number(t);
		return `${n === 50 ? "五折" : Number.isFinite(n) && n > 0 && n < 100 ? `减 ${n}%` : "折扣"}${r}`;
	}
	return {
		other_promo: "其他优惠",
		none: "无优惠",
		unknown: "待复查",
		pending: "待查询",
		failed: "查询失败",
		cancelled: "已取消",
		not_applicable: "不适用"
	}[e.kind] || "待复查";
}
function ot(e, t = "") {
	let n = [`${Ke(e.plan)}: ${at(e)}`];
	return e.summary && e.summary !== at(e) && n.push(String(e.summary)), e.title && n.push(String(e.title)), e.campaign_id && n.push(`活动 ${String(e.campaign_id)}`), [
		"free_trial",
		"discount",
		"other_promo"
	].includes(e.kind) && n.push(...nt(e)), t && n.push(t), n.join("；");
}
function st(e) {
	let t = H(e), n = String(t.plan_check_status ?? "").toLowerCase();
	if (["queued", "running"].includes(n)) {
		let e = n === "queued" ? t.plan_check_queued_at : t.plan_check_started_at;
		return {
			items: ["go", "plus"].map((e) => ({
				plan: e,
				kind: "pending"
			})),
			context: `套餐查询${n === "queued" ? "排队中" : "正在执行"}${e ? `: ${String(e)}` : ""}`
		};
	}
	if (n === "failed") {
		let e = `本次查询失败: ${String(t.plan_check_error ?? "未知错误")}`;
		return t.plan_last_success_at ? {
			items: qe(t),
			context: `显示上次成功快照；上次成功查询: ${String(t.plan_last_success_at)}；${e}`
		} : {
			items: ["go", "plus"].map((e) => ({
				plan: e,
				kind: "failed"
			})),
			context: e
		};
	}
	return n !== "success" && t.plan_check_ok !== !0 ? {
		items: ["go", "plus"].map((e) => ({
			plan: e,
			kind: "pending"
		})),
		context: "尚未查询套餐优惠"
	} : {
		items: qe(t),
		context: t.plan_checked_at ? `查询于 ${String(t.plan_checked_at)}` : ""
	};
}
function ct(e) {
	return e.kind === "free_trial" ? "success" : e.kind === "failed" || e.kind === "cancelled" ? "danger" : [
		"discount",
		"other_promo",
		"unknown",
		"pending"
	].includes(e.kind) ? "warning" : "neutral";
}
function lt(e) {
	return [
		"go",
		"plus",
		"team"
	].map((t) => {
		let n = e.filter((e) => e.plan === t).sort(it);
		return t === "team" && !n.length && n.push({
			plan: t,
			kind: "pending",
			summary: "旧查询未记录 Team（Business）优惠，请重新查询套餐"
		}), {
			plan: t,
			items: n,
			lead: n[0]
		};
	});
}
function ut(e) {
	let t = e.items.length > 1 ? ` +${e.items.length - 1}` : "";
	return `${Ke(e.plan)}: ${at(e.lead)}${t}`;
}
function dt(e, t = "") {
	let n = e.items.map((e) => ot(e));
	return t && n.push(t), n.join("；");
}
function ft(e) {
	return [...e?.items || []].sort(it)[0] || {
		plan: "go",
		kind: "unknown"
	};
}
function pt(e) {
	return [lt(e?.items || []).flatMap((e) => e.items).map((e) => ot(e)).join("；"), e?.context || ""].filter(Boolean).join("；");
}
function mt(e) {
	let t = H(e), n = Ze(t), r = n.length ? null : st(t), i = t.plan_check_status === "failed" && !!t.plan_last_success_at, a = n.length ? n.flatMap((e) => e.items) : r.items.map((e) => ({
		...e,
		stale: e.stale || i
	})), o = Ye(t.plan_check_status, String(t.plan_check_error ?? ""));
	return {
		kind: "promotion",
		tags: [
			"team",
			"plus",
			"go"
		].map((e) => {
			let i = a.filter((t) => t.plan === e), s = i.sort((e, t) => it(e, t) || Number(!!e.stale) - Number(!!t.stale))[0] || {
				plan: e,
				kind: "pending"
			}, c = {
				team: "Team",
				plus: "Plus",
				go: "Go"
			}[e], l = {
				plan: e,
				kind: "pending",
				summary: `旧查询未记录 ${Ke(e)} 优惠，请重新查询套餐`
			}, u = n.length ? n.map((t) => {
				let n = t.items.filter((t) => t.plan === e);
				return [
					...(n.length ? n : [l]).map((e) => `${t.country}${t.stale ? "（历史）" : ""} ${ot(e)}`),
					t.context,
					t.queryContext
				].filter(Boolean).join("\n");
			}) : [...(i.length ? i : [l]).map((e) => `${String(e.country ?? t.plan_promotion_country ?? "国家未记录").trim().toUpperCase()}${e.stale ? "（历史）" : ""} ${ot(e)}`), r.context];
			return {
				plan: e,
				label: c,
				toneClass: s.kind === "free_trial" ? "is-free" : s.kind === "discount" && Number(s.discount_percentage) === 50 ? "is-discount" : "is-muted",
				tooltip: [...u, o].filter(Boolean).join("\n"),
				accessible: `${c}：${at(s)}${s.stale ? "（历史）" : ""}`
			};
		})
	};
}
// src/features/accounts/accountStatusPresentation.ts
function ht(e, t) {
	return Array.from(e).length > 10 ? t : e;
}
function gt(e) {
	let t = H(e), n = Number.parseInt(String(t.live_check_http_status ?? ""), 10);
	if (Number.isFinite(n) && n >= 100 && n <= 599) return n;
	let r = String(t.live_check_error ?? "").match(/\bHTTP\s*([1-5]\d{2})\b/i);
	return r ? Number.parseInt(r[1], 10) : null;
}
function _t(e) {
	let t = H(e);
	if (t.token_state === "invalid_401") return 401;
	if (t.token_state === "invalid_403") return 403;
	let n = Number.parseInt(String(t.token_verification_http_status ?? ""), 10);
	return Number.isFinite(n) && n >= 100 && n <= 599 ? n : null;
}
function vt(e) {
	let t = H(e);
	if (t.token_state === "none" || !t.token_state && !t.has_access_token) return {
		key: "missing",
		label: "无 Token",
		title: "账号没有 Token"
	};
	let n = Be(t.token_expires_at) || "未知", r = String(t.token_state ?? "");
	if ([
		"invalid_401",
		"invalid_403",
		"invalid_other"
	].includes(r)) {
		let e = _t(t), r = String(t.token_verification_cause_code || "当前 Token 未通过认证验证");
		return {
			key: "invalid",
			label: `失效 · ${e || "未知"}`,
			title: `${e ? `HTTP ${e}` : "状态码未知"}；${r}；JWT 标称到期：${n}；点击复制完整 Token`
		};
	}
	return r === "expired" ? {
		key: "expired",
		label: "过期",
		title: `Token 到期：${n}；点击复制完整 Token`
	} : r === "has" ? {
		key: "normal",
		label: "正常",
		title: `当前 Token 已验证；Token 到期：${n}；点击复制完整 Token`
	} : {
		key: "unverified",
		label: "待验证",
		title: "当前 Token 已保存，尚无对应的有效核验结果；点击复制完整 Token"
	};
}
function yt(e) {
	let t = H(e), n = String(t.codex_status ?? "").toLowerCase(), r = String(t.codex_execution_status || n).toLowerCase(), i = [
		"queued",
		"running",
		"cancelling"
	].includes(r), a = String(t.codex_error || (i ? "授权处理中" : "")), o = (e, t, n = a) => ({
		label: e,
		style: t,
		title: n,
		secondary: ht(a, "执行异常"),
		secondaryTitle: a
	});
	return Le(t) ? o("封号", "fail", "账号已确认停用/封禁") : i ? o({
		queued: "排队中",
		running: "补跑中",
		cancelling: "停止中"
	}[r] || "补跑中", "run") : n === "success" || n === "completed" ? o("已通过", "ok") : n === "retrying" ? o("补跑中", "run") : n === "stopped" ? o("已停止", "mute") : n === "failed" ? o("失败", "fail") : n === "pending_confirmation" || t.codex_credential_state === "pending_confirmation" ? o("凭据核验缺失", "mute") : n === "skipped" ? o("已跳过", "skip") : o("-", "mute");
}
function bt(e) {
	let t = H(e);
	if (Le(t)) {
		let e = String(t.account_status_reason ?? "").trim();
		return {
			label: "已废号",
			style: "fail",
			title: e,
			secondary: ht(e, "账号已停用"),
			secondaryTitle: e
		};
	}
	let n = vt(t);
	if (n.key === "invalid") {
		let e = _t(t), r = String(t.token_verification_cause_code ?? "").trim();
		return {
			label: "Token 异常",
			style: "fail",
			title: n.title,
			secondary: e ? `HTTP ${e}` : ht(r, "认证未通过"),
			secondaryTitle: r || n.title
		};
	}
	if (n.key === "expired") return {
		label: "Token 过期",
		style: "fail",
		title: n.title
	};
	if (["queued", "running"].includes(String(t.live_check_status ?? "").toLowerCase())) return {
		label: "查活中",
		style: "mute"
	};
	if (n.key === "normal") {
		let e = U(t.token_verification_checked_at);
		return {
			label: "Token 有效",
			style: "ok",
			title: `当前 Token 验证通过：${e || "时间未记录"}`,
			secondary: e ? e.replace(/^\d{4}-/, "") : "时间未记录",
			secondaryTitle: e
		};
	}
	return {
		label: n.key === "missing" ? "无 Token" : "待验证",
		style: "mute",
		title: n.title
	};
}
function xt(e) {
	let t = H(e), n = {
		change_required: {
			label: "需要修改密码",
			cellLabel: "需改密",
			tone: "warning"
		},
		verified: {
			label: "登录验证通过",
			cellLabel: "已验证",
			tone: "success"
		},
		accepted: {
			label: "密码设置被接受",
			cellLabel: "设置已接受",
			tone: "success"
		},
		rejected: {
			label: "密码被拒绝",
			cellLabel: "被拒绝",
			tone: "danger"
		},
		unknown: {
			label: "密码验证记录不完整",
			cellLabel: "记录不完整",
			tone: "warning"
		},
		skipped: {
			label: "未提交",
			cellLabel: "未提交",
			tone: "neutral"
		}
	}, r = String(t.last_password_auth_status ?? "");
	return Object.hasOwn(n, r) ? n[r] : {
		label: "未验证",
		cellLabel: "未验证",
		tone: "neutral"
	};
}
// src/features/accounts/accountDetailSections.ts
function W(e, t, n = "neutral", r = "") {
	return {
		label: e,
		value: t ? String(t) : "-",
		tone: n,
		...r ? { detail: String(r) } : {}
	};
}
function St(e) {
	let t = H(e), n = String(t.roxy_profile_name ?? "").trim(), r = String(t.roxy_profile_id ?? "").trim();
	return W("Roxy Profile 窗口名称", n || "未记录", n ? "info" : "neutral", r ? `Profile ID: ${r}` : "");
}
function Ct(e) {
	let t = Array.isArray(e.team_memberships) ? e.team_memberships.filter(Boolean) : [];
	if (!t.length) return null;
	let n = {
		owner: "所有者",
		admin: "管理员",
		member: "成员",
		unknown: "待核验"
	}, r = {
		joined: "已加入",
		invited: "待接受",
		joining: "入组中",
		left: "已离开",
		removed: "已移除",
		unconfirmed: "待确认"
	}, i = t.length > 1, a = t.map((e) => {
		let t = String(e.display_name || e.workspace_name || e.name || e.workspace_id || `#${String(e.team_id)}`), i = String(e.role ?? "").toLowerCase(), a = String(e.membership_state ?? "").toLowerCase(), o = n[i] || String(e.role ?? "待核验"), s = r[a] || String(e.membership_state ?? "未知"), c = a === "joined" ? "success" : a === "invited" || a === "joining" ? "warning" : "neutral", l = [`Team #${String(e.team_id)}`, e.workspace_id ? `工作区 ${String(e.workspace_id)}` : ""].filter(Boolean).join(" · ");
		return W(t, `${o} · ${s}`, c, l);
	});
	return {
		title: `所属 Team 工作区${i ? "（归属冲突）" : ""}`,
		...i ? { copy: "检测到该账号在本地存在多条 Team 归属记录，请核对后再发起新的加入操作。" } : {},
		items: a
	};
}
function wt(e) {
	let t = e.fingerprint_summary && typeof e.fingerprint_summary == "object" ? e.fingerprint_summary : {}, n = {
		protocol: "协议认证",
		roxy: "RoxyBrowser",
		browser: "浏览器",
		unknown: "未知来源"
	}[String(t.source ?? "").toLowerCase()] || String(t.source ?? "未记录"), r = t.device_pixel_ratio == null ? "未记录" : `${String(t.device_pixel_ratio)}x`, i = Object.keys(t).length > 0;
	return {
		title: "最近认证指纹",
		copy: "只展示最近一次认证观测的安全摘要，不代表注册时永久固定的浏览器环境。",
		items: [
			W("来源", i ? n : "未记录", i ? "info" : "neutral"),
			W("Profile 摘要", t.profile_ref || "未记录", t.profile_ref ? "info" : "neutral"),
			St(e),
			W("浏览器 / 系统", t.browser || "未记录"),
			W("屏幕 / DPR", t.screen ? `${String(t.screen)} / ${r}` : "未记录"),
			W("语言", t.language || "未记录"),
			W("时区", t.timezone || "未记录"),
			W("观测国家", t.geo_country || "未记录"),
			W("硬件摘要", t.hardware || "未记录"),
			W("观测时间", t.observed_at ? U(t.observed_at) : "未记录")
		]
	};
}
function Tt(e, t) {
	let n = Array.isArray(e.plan_check_country_results) ? e.plan_check_country_results : [], r = new Map(n.filter((e) => e && String(e.country ?? "").trim()).map((e) => [String(e.country).trim().toUpperCase(), e])), i = {
		queued: "排队中",
		running: "查询中",
		success: "已完成",
		failed: "失败",
		cancelled: "已取消"
	}, a = [...r.values()].filter((e) => String(e.status ?? "").toLowerCase() === "success").length, o = r.size, s = [...r.values()].filter((e) => ["failed", "cancelled"].includes(String(e.status ?? "").toLowerCase())).length, c = [...r.values()].some((e) => ["queued", "running"].includes(String(e.status ?? "").toLowerCase())), l = String(e.plan_check_status ?? "").toLowerCase(), u = ["failed", "cancelled"].includes(l) && c, d = o > 0 && a === 0 && s >= o, f = !d && (a > 0 && s > 0 || e.plan_check_partial === !0 && a > 0), p = o ? `${a}/${o} 个国家成功${d ? " · 全部失败" : u ? ` · ${l === "cancelled" ? "已取消" : "查询中断"}` : f ? " · 部分失败" : c ? " · 查询中" : ""}` : "未记录国家结果";
	return [...t.map((e) => {
		let t = r.get(e.country), n = ft(e), a = String(t?.status ?? "").toLowerCase(), o = [e.stale && ["queued", "running"].includes(l) ? l === "queued" ? "新任务排队中" : "新任务正在执行" : u && ["queued", "running"].includes(a) ? l === "cancelled" ? "已取消" : "查询中断" : i[a] || "查询结果记录缺失", pt(e)].filter(Boolean).join("；");
		return W(`${e.country} 优惠`, ut({
			plan: n.plan,
			items: [n],
			lead: n
		}), ct(n), o);
	}), W("多国套餐检查", p, d || u ? "danger" : f || c ? "warning" : "success", e.plan_checked_at ? `检查于 ${U(e.plan_checked_at)}` : "")];
}
// src/features/accounts/accountDetailModel.ts
var Et = {
	buildSections: Ot,
	sourceLabel: (e) => Re("source", e)
};
function Dt(e) {
	return {
		password: "密码登录",
		email_otp: "邮箱 OTP",
		token: "Token",
		protocol: "协议认证",
		browser: "浏览器认证"
	}[String(e ?? "").toLowerCase()] || String(e ?? "") || "未记录";
}
function Ot(e, t = Et.sourceLabel) {
	let n = H(e), r = gt(n), i = r ? ` (HTTP ${r})` : "", a = vt(n), o = _t(n), s = {
		missing: "无 Token",
		normal: "Token 正常",
		unverified: "Token 待验证",
		expired: "Token 已过期",
		invalid: `Token 已失效${o ? ` (HTTP ${o})` : ""}`
	}[a.key] || a.label, c = a.key === "normal" ? "success" : a.key === "unverified" ? "warning" : a.key === "missing" ? "neutral" : "danger", l = n.live_check_status === "live" ? "上次查活通过" : n.live_check_status === "failed" ? `查活失败${i}` : n.live_check_status === "running" ? "查活中" : "未查活", u = n.live_check_status === "live" ? "success" : n.live_check_status === "failed" ? "danger" : n.live_check_status === "running" ? "warning" : "neutral", d = String(n.email_source ?? "").trim().toLowerCase() === "manual_import", f = String(n.current_plan_type || n.plan_type || "未查询"), p = st(n), m = Ze(n), h = yt(n), g = {
		ok: "success",
		fail: "danger",
		run: "warning"
	}[h.style] || "neutral", _ = [n.live_checked_at ? `检查于 ${U(n.live_checked_at)}` : "", n.live_check_status === "failed" ? String(n.live_check_error ?? "") : ""].filter(Boolean).join("；"), v = n.last_auth_fallback_used === !0 ? "已使用回退" : n.last_auth_fallback_used === !1 ? "未使用回退" : "未记录", y = n.last_auth_fallback_used === !0 ? "warning" : n.last_auth_fallback_used === !1 ? "success" : "neutral", b = xt(n), x = String(n.note ?? "").trim(), S = Ct(n);
	return [
		{
			title: "账号与注册",
			items: [
				W("账号 ID", `#${String(n.id ?? "")}`, "info"),
				W("邮箱来源", t(n.email_source) || "未知"),
				W("姓名", n.user_name || "未设置"),
				W("注册出口国家", n.registration_proxy_region || "未记录", n.registration_proxy_region ? "info" : "neutral"),
				W("注册代理", n.registration_proxy_provider || "未记录"),
				W(d ? "导入时间" : "注册时间", U(d && n.manual_imported_at || n.created_at) || "-")
			],
			...x ? { notes: [{
				label: "备注",
				text: x
			}] } : {}
		},
		{
			title: "健康与安全",
			copy: "本地保存不代表远端已接受。远端密码结果是最近一次有记录的认证结果，不代表当前密码或登录态仍有效。",
			items: [
				W("访问 Token", s, c, n.token_expires_at ? `${a.key === "invalid" ? "JWT 标称到期" : "到期"} ${U(n.token_expires_at)}` : ""),
				W("最近查活", l, u, _),
				...Le(n) ? [W("账号状态", "已废号", "danger", String(n.account_status_reason ?? ""))] : [],
				W("邮箱状态", n.email_invalid === !0 ? "邮箱失效" : "未标记失效", n.email_invalid === !0 ? "danger" : "neutral", n.email_invalid === !0 ? [n.email_invalid_reason, n.email_invalid_at ? `标记于 ${U(n.email_invalid_at)}` : ""].filter(Boolean).join("；") : "未标记不代表已验证邮箱可用"),
				W("账号密码（本地）", d ? "已导入密码" : n.has_account_password ? "本地已保存" : "本地未保存", d || n.has_account_password ? "info" : "neutral"),
				W("最近远端密码结果", b.label, b.tone),
				W("Authenticator 2FA", d ? "已导入 2FA" : n.totp_enabled ? "已启用" : "未启用", d ? "info" : n.totp_enabled ? "success" : "neutral"),
				W("最近认证方式", Dt(n.last_auth_method)),
				W("认证回退", v, y),
				W("归档状态", n.archived ? "已归档" : "活跃", n.archived ? "neutral" : "success")
			],
			...d ? { notes: [{
				label: "手动导入凭据",
				copyImportId: String(n.id ?? ""),
				paragraphs: a.key === "missing" ? ["此账号尚无访问令牌（AT），当前无法在 Turb 刷新。"] : []
			}] } : {}
		},
		...S ? [S] : [],
		wt(n),
		{
			title: "套餐与授权",
			items: [
				W("当前套餐", f, f.toLowerCase() === "free" ? "info" : "success", n.plan_checked_at ? `检查于 ${U(n.plan_checked_at)}` : ""),
				...m.length ? Tt(n, m) : lt(p.items).map((e) => W(`${Ke(e.plan)} 优惠`, ut(e), ct(e.lead), dt(e, p.context))),
				W("Codex", h.label === "-" ? "未授权" : h.label, g, h.secondaryTitle),
				W("套餐检查", n.plan_checked_at ? U(n.plan_checked_at) : "未检查")
			]
		}
	];
}
// src/features/accounts/accountToolbarPrimaryButtons.ts
var kt = Object.freeze([
	Object.freeze({
		id: "btnCheckSelectedLiveV2",
		label: "查活",
		section: "状态检测",
		scope: "batch",
		action: "checkSelectedLive",
		className: "jobs-tb-btn",
		title: "只在线验证选中账号现有 Token，不发送邮箱验证码或刷新 AT",
		selection: !0,
		feature: "live_check"
	}),
	Object.freeze({
		id: "btnCheckSelectedPlansV2",
		label: "查套餐",
		section: "状态检测",
		scope: "batch",
		action: "checkSelectedPlans",
		className: "jobs-tb-btn",
		title: "查询选中账号当前套餐，并检查 free 账号可用的 Plus 免费试用或折扣优惠",
		selection: !0,
		feature: "plan_check"
	}),
	Object.freeze({
		id: "btnRefreshSelectedTokenV2",
		label: "刷新AT",
		section: "修复与补全",
		scope: "batch",
		action: "refreshSelectedToken",
		className: "jobs-tb-btn",
		title: "按已保存的刷新驱动为选中账号获取最新 AT",
		selection: !0,
		feature: "token_refresh"
	}),
	Object.freeze({
		id: "btnCompleteSelectedAccountsV2",
		label: "补全账号",
		section: "修复与补全",
		scope: "batch",
		action: "completeSelectedAccounts",
		className: "jobs-tb-btn",
		title: "按配置补全选中账号的密码、套餐、2FA 和 Codex，刷新 AT 是否包含由配置决定",
		selection: !0
	}),
	Object.freeze({
		id: "btnRetrySelectedRegistrationV2",
		label: "重跑注册",
		section: "修复与补全",
		scope: "batch",
		action: "retryAccountRegistration",
		className: "jobs-tb-btn",
		title: "找到选中账号的原注册任务，按当前进度继续注册或补跑缺失步骤",
		selection: !0
	}),
	Object.freeze({
		id: "btnRetrySelectedCodexV2",
		label: "补Codex",
		section: "修复与补全",
		scope: "batch",
		action: "retrySelectedCodex",
		className: "jobs-tb-btn",
		title: "给选中的账号批量补跑 Codex 授权",
		selection: !0,
		feature: "codex_retry"
	}),
	Object.freeze({
		id: "btnAddPasswordSelectedAccountsV2",
		label: "补密码",
		section: "密码与安全",
		scope: "batch",
		action: "addPasswordSelectedAccounts",
		className: "jobs-tb-btn",
		title: "只给选中账号补充登录密码",
		selection: !0,
		feature: "password_setup"
	}),
	Object.freeze({
		id: "btnChangePasswordSelectedAccountsV2",
		label: "修改密码",
		section: "密码与安全",
		scope: "batch",
		action: "changePasswordSelectedAccounts",
		className: "jobs-tb-btn",
		title: "强制通过忘记密码流程修改选中账号密码",
		selection: !0,
		feature: "password_setup"
	}),
	Object.freeze({
		id: "btnResetPasswordSelectedAccountsV2",
		label: "重置密码",
		section: "密码与安全",
		scope: "batch",
		action: "resetPasswordSelectedAccounts",
		className: "jobs-tb-btn",
		title: "登录后按 OpenAI 强制改密流程重置选中账号密码",
		selection: !0,
		feature: "password_setup"
	}),
	Object.freeze({
		id: "btnAddTwofaSelectedAccountsV2",
		label: "补2FA",
		section: "密码与安全",
		scope: "batch",
		action: "addTwofaSelectedAccounts",
		className: "jobs-tb-btn",
		title: "只给选中账号补充 Authenticator 2FA",
		selection: !0
	}),
	Object.freeze({
		id: "btnChangeTwofaSelectedAccountsV2",
		label: "改2FA",
		section: "密码与安全",
		scope: "batch",
		action: "changeTwofaSelectedAccounts",
		className: "jobs-tb-btn",
		title: "先关闭选中账号旧 Authenticator，再启用并确认新的 2FA",
		selection: !0,
		feature: "twofa_change"
	}),
	Object.freeze({
		id: "btnEmailChangeSelectedV2",
		label: "换绑邮箱",
		section: "密码与安全",
		scope: "batch",
		action: "openBulkEmailChangeForSelectedAccounts",
		className: "jobs-tb-btn",
		title: "为选中账号批量领取新邮箱并执行协议换绑",
		selection: !0
	})
]), At = Object.freeze([
	Object.freeze({
		id: "btnReimportSelectedC2aV2",
		label: "同步C2A",
		section: "同步与流转",
		scope: "batch",
		action: "reimportSelectedC2a",
		className: "jobs-tb-btn",
		title: "批量同步选中账号的本地当前 AT 到 C2A，唯一同邮箱时覆盖，未找到时新建账号",
		selection: !0,
		feature: "c2a_sync"
	}),
	Object.freeze({
		id: "btnUploadSelectedCodexSub2V2",
		label: "传sub2",
		section: "同步与流转",
		scope: "batch",
		action: "uploadSelectedCodexSub2",
		className: "jobs-tb-btn",
		title: "把选中账号已通过的 Codex OAuth 凭证上传到 sub2api",
		selection: !0,
		feature: "sub2_upload"
	}),
	Object.freeze({
		id: "btnDownloadSelectedCpaV2",
		label: "导CPA",
		section: "同步与流转",
		scope: "batch",
		action: "downloadSelectedCpa",
		className: "jobs-tb-btn",
		title: "从 CPA auth-files 下载选中账号的 Codex JSON，并打包为 ZIP",
		selection: !0,
		feature: "cpa_download"
	}),
	Object.freeze({
		id: "btnJoinTeamSelectedV2",
		label: "加入Team",
		section: "同步与流转",
		scope: "batch",
		action: "joinSelectedAccountsToTeam",
		className: "jobs-tb-btn",
		title: "将选中的账号批量加入指定 Team 工作区（进入预览与席位确认）",
		selection: !0
	}),
	Object.freeze({
		id: "btnAddSelectedAccountsToSales",
		label: "加入贩卖区",
		section: "同步与流转",
		scope: "batch",
		action: "addSelectedAccountsToSales",
		className: "jobs-tb-btn",
		title: "把选中的账号加入贩卖区待售列表，不改变账号当前归档状态",
		selection: !0
	}),
	Object.freeze({
		id: "btnBulkFromSelectedAccounts",
		label: "已选建批",
		section: "同步与流转",
		scope: "batch",
		action: "bulk-from-selected-accounts",
		className: "jobs-tb-btn",
		title: "按当前已选账号创建批次，使用跨页选择结果",
		selection: !1
	}),
	Object.freeze({
		id: "btnCopySelectedEmailsV2",
		label: "复制邮箱",
		section: "复制与导出",
		scope: "batch",
		action: "copySelectedAccountEmails",
		className: "jobs-tb-btn",
		title: "复制选中账号的邮箱，每个账号一行",
		selection: !0
	}),
	Object.freeze({
		id: "btnCopySelectedPasswordsV2",
		label: "复制密码",
		section: "复制与导出",
		scope: "batch",
		action: "copySelectedAccountPasswords",
		className: "jobs-tb-btn",
		title: "复制选中账号中本地已保存的账号密码，格式为 邮箱----密码",
		selection: !0
	}),
	Object.freeze({
		id: "btnCopySelectedTotpsV2",
		label: "复制密钥",
		section: "复制与导出",
		scope: "batch",
		action: "copySelectedAccountTotpSecrets",
		className: "jobs-tb-btn",
		title: "复制选中账号的 2FA 密钥（Authenticator 密钥），不是 6 位验证码，每个账号一行",
		selection: !0
	}),
	Object.freeze({
		id: "btnCopySelectedTokensV2",
		label: "复制AT",
		section: "复制与导出",
		scope: "batch",
		action: "copySelectedAccountTokens",
		className: "jobs-tb-btn",
		title: "复制选中账号的 AT，每个账号一行",
		selection: !0
	}),
	Object.freeze({
		id: "btnCopySelectedLinesV2",
		label: "复制整行",
		section: "复制与导出",
		scope: "batch",
		action: "copySelectedAccountLines",
		className: "jobs-tb-btn",
		title: "复制选中账号的账号、密码和 2FA，每个账号一行",
		selection: !0
	}),
	Object.freeze({
		id: "btnDownloadSelectedTxtV2",
		label: "下载TXT",
		section: "复制与导出",
		scope: "batch",
		action: "downloadSelectedAccountTxt",
		className: "jobs-tb-btn",
		title: "把选中账号的完整整行保存为 TXT 文件，每个账号一行",
		selection: !0
	}),
	Object.freeze({
		id: "btnDownloadSelectedSessionsV2",
		label: "下载会话",
		section: "复制与导出",
		scope: "batch",
		action: "downloadSelectedAccountSessions",
		className: "jobs-tb-btn",
		title: "把选中账号已保存的 Session 按每个账号一个 JSON 打包为 ZIP，缺失账号列入结果清单",
		selection: !0
	}),
	Object.freeze({
		id: "btnArchiveSelectedAccountsV2",
		label: "归档选中",
		section: "标记与高危",
		scope: "batch",
		action: "archiveSelectedAccounts",
		className: "jobs-tb-btn",
		title: "给选中的账号加上归档标记",
		selection: !0
	}),
	Object.freeze({
		id: "btnMarkSelectedEmailInvalidV2",
		label: "标记失效",
		section: "标记与高危",
		scope: "batch",
		action: "setAccountsEmailInvalid:1",
		className: "jobs-tb-btn",
		title: "为选中账号标记邮箱失效，不修改 OpenAI 账号状态",
		selection: !0
	}),
	Object.freeze({
		id: "btnClearSelectedEmailInvalidV2",
		label: "解除失效",
		section: "标记与高危",
		scope: "batch",
		action: "setAccountsEmailInvalid:0",
		className: "jobs-tb-btn",
		title: "仅清除选中账号的本地邮箱失效标记，邮箱可用性仍需确认",
		selection: !0
	}),
	Object.freeze({
		id: "btnStopSelectedCodexV2",
		label: "停Codex",
		section: "标记与高危",
		scope: "batch",
		action: "stopSelectedCodex",
		className: "jobs-tb-btn jobs-tb-btn--danger",
		title: "停止选中账号中正在补跑的 Codex 授权",
		selection: !0
	}),
	Object.freeze({
		id: "btnDeleteSelectedAccountsV2",
		label: "删除选中",
		section: "标记与高危",
		scope: "batch",
		action: "deleteSelectedAccounts",
		className: "jobs-tb-btn jobs-tb-btn--danger",
		title: "删除选中的本地账号和 Token 记录",
		selection: !0
	}),
	Object.freeze({
		id: "btnBulkFromAccountFilters",
		label: "筛选建批",
		section: "批次创建",
		scope: "global",
		action: "bulk-from-account-filters",
		className: "jobs-tb-btn",
		title: "按当前账号筛选条件创建批次，不改变当前列表筛选",
		selection: !1
	}),
	Object.freeze({
		id: "btnDeleteDeactivatedAccounts",
		label: "清理已废",
		section: "全局清理",
		scope: "global",
		action: "deleteDeactivatedAccounts",
		className: "jobs-tb-btn jobs-tb-btn--danger",
		title: "清理确认范围内的全部已废账号，不受勾选、搜索或分页限制",
		selection: !1
	})
]), jt = Object.freeze([
	"状态检测",
	"修复与补全",
	"密码与安全",
	"同步与流转",
	"复制与导出",
	"标记与高危"
]), Mt = Object.freeze(["批次创建", "全局清理"]), Nt = Object.freeze([...kt, ...At]), Pt = {
	id: "btnRestoreSelectedAccountsV2",
	label: "解除选中归档",
	section: "标记与高危",
	scope: "batch",
	action: "restoreSelectedAccounts",
	className: "jobs-tb-btn",
	title: "解除选中账号的归档标记",
	selection: !0
}, Ft = Nt.flatMap((e) => e.action === "archiveSelectedAccounts" ? [e, Pt] : [e]);
function It(e = !1) {
	return e ? Ft : Nt;
}
var Lt = new Map(Ft.map((e) => [e.action, e])), Rt = Object.freeze([
	"copySelectedAccountTokens",
	"refreshSelectedToken",
	"copySelectedAccountLines",
	"retrySelectedCodex",
	"archiveSelectedAccounts"
].map((e) => Lt.get(e)));
function zt(e, t = null) {
	if (t) return t;
	let n = Lt.get(e);
	return n ? document.getElementById(n.id) : null;
}
// src/features/accounts/AccountsToolbar.vue?vue&type=script&setup=true&lang.ts
var Bt = {
	class: "accounts-command-deck",
	id: "accountsCommandDeck"
}, Vt = {
	class: "list-selection-hint",
	id: "accountsSelectedHintV2"
}, Ht = { class: "toolbar-overflow-menu" }, Ut = { class: "toolbar-overflow-section-title" }, Wt = ["id", "onClick"], Gt = {
	class: "acc-v2-btn-group account-quick-actions",
	id: "accountsQuickActionsV2",
	role: "group",
	"aria-label": "常用账号操作",
	title: "固定显示五项常用账号操作"
}, Kt = ["data-account-shortcut", "onClick"], qt = { class: "toolbar-overflow-menu toolbar-overflow-menu--tools" }, Jt = { class: "toolbar-overflow-section-title" }, Yt = ["id", "onClick"], Xt = /* @__PURE__ */ n({
	__name: "AccountsToolbar",
	props: {
		state: {},
		capabilities: {},
		getContext: { type: Function },
		invoke: { type: Function },
		notify: { type: Function },
		onClearSelection: { type: Function }
	},
	setup(e) {
		let t = e, n = j(), r = j(), a = j(), c = j(), l = j(), u = O(() => jt.map((e) => ({
			title: e,
			items: It(t.state.mixedArchive).filter((t) => t.scope === "batch" && t.section === e)
		}))), d = O(() => Mt.map((e) => ({
			title: e,
			items: Nt.filter((t) => t.scope === "global" && t.section === e)
		}))), f = h(/* @__PURE__ */ new Set()), m = (e) => e.feature ? t.capabilities[e.feature] : void 0, v = (e) => m(e)?.enabled === !1, y = (e) => e.selection && t.state.selectedCount === 0 || f.value.has(e.action) || !!t.state.pending?.[e.action], x = (e) => t.state.labels?.[e.action] || (e.id === "btnArchiveSelectedAccountsV2" && t.state.archived ? "恢复选中" : e.label), w = (e) => e.id === "btnArchiveSelectedAccountsV2" && t.state.archived ? "解除选中账号的归档标记" : e.title;
		function D(e) {
			let t = m(e), n = t?.enabled === !1;
			return {
				class: [e.className, { "feature-unavailable": n }],
				disabled: y(e),
				title: n ? `不可用：${t.reason || "缺少必要配置"}` : w(e),
				"data-feature": t ? e.feature : void 0,
				"data-feature-base-title": t ? w(e) : void 0,
				"aria-disabled": t ? n : void 0
			};
		}
		function k(e, t) {
			let n = e === "more" ? r.value : c.value, i = e === "more" ? a.value : l.value;
			n?.open && (t.preventDefault(), t.stopPropagation(), n.open = !1, i?.focus({ preventScroll: !0 }));
		}
		function A(e) {
			let t = n.value?.closest(".ac-toolbar"), i = t?.ownerDocument.defaultView;
			if (!i || !t) return;
			let a = t.getBoundingClientRect().bottom, o = `${Math.max(0, i.innerHeight - a - 12)}px`;
			for (let t of e ? [e] : [r.value, c.value]) t?.open && t.style.setProperty("--ac-batch-menu-height", o);
		}
		function M(e) {
			e === "more" && r.value?.open && c.value?.open && (c.value.open = !1), e === "tools" && c.value?.open && r.value?.open && (r.value.open = !1), A(e === "more" ? r.value : c.value);
		}
		function N(e) {
			let t = e.target, n = t instanceof Element && t.closest(".toolbar-overflow-menu button");
			for (let e of [r.value, c.value]) e?.open && (n || !e.contains(t)) && (e.open = !1);
		}
		let P = () => A();
		async function ee(e, n) {
			let r = n.currentTarget;
			if (!(y(e) || v(e) || r.disabled || r.getAttribute("aria-disabled") === "true")) {
				f.value = /* @__PURE__ */ new Set([...f.value, e.action]);
				try {
					await t.invoke(e.action, t.getContext(), r);
				} catch (e) {
					t.notify?.(e instanceof Error ? e.message : "账号操作失败，请稍后重试。");
				} finally {
					let t = new Set(f.value);
					t.delete(e.action), f.value = t;
				}
			}
		}
		let F;
		return s(() => {
			F = n.value?.ownerDocument;
			let e = F?.defaultView;
			e?.addEventListener("resize", P), e?.addEventListener("scroll", P, { passive: !0 }), F?.addEventListener("click", N);
		}), T(() => {
			let e = F?.defaultView;
			e?.removeEventListener("resize", P), e?.removeEventListener("scroll", P), F?.removeEventListener("click", N);
		}), (t, s) => (i(), R("div", Bt, [S("div", {
			ref_key: "toolbar",
			ref: n,
			class: b(["jobs-toolbar-v2 list-action-toolbar", { "has-selection": e.state.selectedCount > 0 }]),
			id: "accountsToolbarV2"
		}, [
			S("span", Vt, C(e.state.selectedCount ? `已选 ${e.state.selectedCount} 个` : "选择账号后批量操作"), 1),
			e.state.selectedCount > 0 && e.onClearSelection ? (i(), R("button", {
				key: 0,
				type: "button",
				class: "ac-link ac-clear-selection",
				onClick: s[0] ||= (...t) => e.onClearSelection && e.onClearSelection(...t)
			}, " 清空 ")) : p("", !0),
			S("details", {
				ref_key: "more",
				ref: r,
				class: "toolbar-overflow",
				id: "accountsMoreActionsV2",
				onToggle: s[1] ||= (e) => M("more"),
				onKeydown: s[2] ||= g((e) => k("more", e), ["esc"])
			}, [S("summary", {
				ref_key: "summary",
				ref: a
			}, "批量操作", 512), S("div", Ht, [(i(!0), R(_, null, o(u.value, (e) => (i(), R("div", {
				key: e.title,
				class: b(["toolbar-overflow-section toolbar-overflow-section--wide", { "toolbar-overflow-section--danger": e.title === "标记与高危" }])
			}, [S("span", Ut, C(e.title), 1), (i(!0), R(_, null, o(e.items, (e) => (i(), R("button", E({
				key: e.id,
				id: e.id,
				type: "button"
			}, { ref_for: !0 }, D(e), { onClick: (t) => ee(e, t) }), C(x(e)), 17, Wt))), 128))], 2))), 128))])], 544),
			S("div", Gt, [(i(!0), R(_, null, o(L(Rt), (e) => (i(), R("button", E({
				key: e.id,
				"data-account-shortcut": e.id,
				type: "button"
			}, { ref_for: !0 }, D(e), { onClick: (t) => ee(e, t) }), C(x(e)), 17, Kt))), 128))]),
			S("details", {
				ref_key: "tools",
				ref: c,
				class: "toolbar-overflow toolbar-overflow--tools",
				id: "accountsGlobalToolsV2",
				onToggle: s[3] ||= (e) => M("tools"),
				onKeydown: s[4] ||= g((e) => k("tools", e), ["esc"])
			}, [S("summary", {
				ref_key: "toolsSummary",
				ref: l
			}, "更多工具", 512), S("div", qt, [(i(!0), R(_, null, o(d.value, (e) => (i(), R("div", {
				key: e.title,
				class: b(["toolbar-overflow-section", { "toolbar-overflow-section--danger": e.title === "全局清理" }])
			}, [S("span", Jt, C(e.title), 1), (i(!0), R(_, null, o(e.items, (e) => (i(), R("button", E({
				key: e.id,
				id: e.id,
				type: "button"
			}, { ref_for: !0 }, D(e), { onClick: (t) => ee(e, t) }), C(x(e)), 17, Yt))), 128))], 2))), 128))])], 544)
		], 2)]));
	}
}), Zt = { class: "ac-filter-fields" }, Qt = {
	key: 0,
	class: "ac-filter-field"
}, $t = ["value"], en = ["aria-label"], tn = { class: "list-filter-options" }, nn = { class: "ac-sr-only" }, rn = {
	key: 0,
	class: "list-filter-option"
}, an = ["checked"], on = {
	key: 0,
	class: "ac-filter-group-title"
}, sn = {
	key: 1,
	class: "ac-filter-empty"
}, cn = [
	"type",
	"inputmode",
	"value",
	"placeholder",
	"onInput"
], ln = { class: "list-filter-actions" }, un = ["disabled"], dn = /* @__PURE__ */ n({
	__name: "AccountFilters",
	props: {
		query: {},
		facets: {},
		label: { type: Function },
		open: { type: Boolean },
		column: {}
	},
	emits: [
		"update:open",
		"change",
		"clear"
	],
	setup(e, { emit: t }) {
		let n = e, r = t, s = j("id"), c = j(""), l = O(() => n.column || ie.find((e) => e.key === s.value) || ie[0]);
		f(() => l.value.key, () => {
			c.value = "";
		});
		let u = O(() => n.column ? te(n.query, n.column) : ie.some((e) => te(n.query, e))), d = O(() => le(n.query, n.label, n.facets).find((e) => e.key === l.value.key)?.label || ""), h = O(() => se(n.query, n.facets, l.value, n.label)), v = O(() => h.value.reduce((e, t) => e + t.options.length, 0)), y = O(() => {
			let e = c.value.trim().toLowerCase();
			return e ? h.value.map((t) => ({
				...t,
				options: t.options.filter((t) => `${t.label || ""} ${t.value}`.toLowerCase().includes(e))
			})).filter((e) => e.options.length > 0) : h.value;
		}), b = O(() => ne(n.query, l.value.key)), w = O(() => l.value.kind === "date-range" ? ["date_from", "date_to"] : [l.value.key]);
		function T(e, t) {
			let n = new Set(b.value);
			t ? n.add(e) : n.delete(e), r("change", l.value.key, [...n]);
		}
		function E() {
			r("clear", l.value.key), r("update:open", !1);
		}
		return (t, n) => (i(), x(he, {
			label: e.column?.label || "账号",
			"trigger-label": e.column ? void 0 : "筛选",
			active: u.value,
			summary: d.value,
			open: e.open,
			"onUpdate:open": n[5] ||= (e) => r("update:open", e)
		}, {
			default: a(() => [S("div", Zt, [
				e.column ? p("", !0) : (i(), R("label", Qt, [n[6] ||= z("筛选列", -1), N(S("select", {
					"onUpdate:modelValue": n[0] ||= (e) => s.value = e,
					"aria-label": "选择账号筛选列"
				}, [(i(!0), R(_, null, o(L(ie), (e) => (i(), R("option", {
					key: e.key,
					value: e.key
				}, C(e.label), 9, $t))), 128))], 512), [[m, s.value]])])),
				l.value.kind === "enum" ? (i(), R(_, { key: 1 }, [v.value > 8 ? N((i(), R("input", {
					key: 0,
					"onUpdate:modelValue": n[1] ||= (e) => c.value = e,
					type: "search",
					class: "list-filter-search",
					"aria-label": `搜索${l.value.label}选项`,
					placeholder: "筛选选项...",
					autocomplete: "off"
				}, null, 8, en)), [[M, c.value]]) : p("", !0), S("fieldset", tn, [
					S("legend", nn, C(l.value.label) + "，可多选", 1),
					c.value.trim() ? p("", !0) : (i(), R("label", rn, [S("input", {
						type: "checkbox",
						checked: !b.value.length,
						onChange: n[2] ||= (e) => r("change", l.value.key, [])
					}, null, 40, an), n[7] ||= S("span", null, "全部", -1)])),
					(i(!0), R(_, null, o(y.value, (e) => (i(), R("div", {
						key: e.key,
						class: "ac-filter-group"
					}, [e.label ? (i(), R("p", on, C(e.label), 1)) : p("", !0), (i(!0), R(_, null, o(e.options, (e) => (i(), x(de, {
						key: e.value,
						value: e.value,
						checked: b.value.includes(e.value),
						label: e.label || e.value,
						count: e.count,
						onChange: (t) => T(e.value, t)
					}, null, 8, [
						"value",
						"checked",
						"label",
						"count",
						"onChange"
					]))), 128))]))), 128)),
					y.value.length ? p("", !0) : (i(), R("p", sn, "没有匹配的选项"))
				])], 64)) : (i(!0), R(_, { key: 2 }, o(w.value, (t, a) => (i(), R("label", {
					key: t,
					class: "ac-filter-field"
				}, [z(C(l.value.kind === "date-range" ? a ? "截止日期" : "开始日期" : l.value.label), 1), S("input", {
					type: l.value.kind === "date-range" ? "date" : "text",
					inputmode: l.value.key === "id" ? "numeric" : void 0,
					value: L(ae)(e.query, t),
					placeholder: l.value.placeholder,
					autocomplete: "off",
					onInput: (e) => r("change", t, e.target.value),
					onKeydown: n[3] ||= g(D((e) => r("update:open", !1), ["prevent"]), ["enter"])
				}, null, 40, cn)]))), 128)),
				S("div", ln, [S("button", {
					type: "button",
					disabled: !u.value,
					onClick: E
				}, "清除此列", 8, un), S("button", {
					type: "button",
					class: "list-filter-primary",
					onClick: n[4] ||= (e) => r("update:open", !1)
				}, "完成")])
			])]),
			_: 1
		}, 8, [
			"label",
			"trigger-label",
			"active",
			"summary",
			"open"
		]));
	}
}), fn = { class: "ac-toolbar" }, pn = {
	key: 0,
	class: "ac-toolbar-main"
}, mn = { class: "ac-toolbar-utilities" }, hn = { class: "ac-mobile-filters" }, gn = ["disabled"], _n = { class: "ac-toolbar-filters" }, vn = ["value", "aria-invalid"], yn = /* @__PURE__ */ n({
	__name: "AccountsListToolbar",
	props: {
		chips: {},
		query: {},
		facets: {},
		facetLabel: { type: Function },
		documentVisible: { type: Boolean },
		openFilter: {},
		loading: { type: Boolean },
		draftSearch: {},
		invalidSearch: { type: Boolean },
		emailStatus: {}
	},
	emits: [
		"update:openFilter",
		"changeFilter",
		"clearFilter",
		"resetFilters",
		"resetColumns",
		"refresh",
		"submitSearch",
		"clearSearch",
		"searchDraft",
		"compositionStart",
		"compositionEnd"
	],
	setup(e, { expose: t, emit: n }) {
		let r = n, a = j();
		return t({ focusSearch: () => a.value?.focus() }), (t, n) => (i(), R("div", fn, [
			e.chips.length ? (i(), R("div", pn, [d(ge, {
				items: e.chips,
				onRemove: n[0] ||= (e) => r("clearFilter", e)
			}, null, 8, ["items"])])) : p("", !0),
			u(t.$slots, "actions"),
			S("div", mn, [
				S("div", hn, [d(dn, {
					query: e.query,
					facets: e.facets,
					label: e.facetLabel,
					open: e.documentVisible && e.openFilter === "all",
					"onUpdate:open": n[1] ||= (e) => r("update:openFilter", e ? "all" : null),
					onChange: n[2] ||= (e, t) => r("changeFilter", e, t),
					onClear: n[3] ||= (e) => r("clearFilter", e)
				}, null, 8, [
					"query",
					"facets",
					"label",
					"open"
				])]),
				N(S("button", {
					id: "btnResetAccountFiltersV2",
					type: "button",
					class: "ac-link",
					title: "清除全部列筛选",
					onClick: n[4] ||= (e) => r("resetFilters")
				}, " 清除筛选", 512), [[ee, e.chips.length]]),
				S("button", {
					id: "btnResetAccountsColumnsV2",
					type: "button",
					class: "ac-link",
					title: "恢复账号列表默认列宽",
					onClick: n[5] ||= (e) => r("resetColumns")
				}, " 恢复列宽"),
				S("button", {
					id: "btnRefreshAccountsV2",
					type: "button",
					class: "ac-button ui-refresh-button",
					disabled: e.loading,
					onClick: n[6] ||= (e) => r("refresh")
				}, C(e.loading ? "刷新中…" : "刷新"), 9, gn),
				S("div", _n, [
					S("form", {
						class: "ac-search",
						role: "search",
						onSubmit: n[12] ||= D((e) => r("submitSearch"), ["prevent"])
					}, [
						n[16] ||= S("label", { for: "accountAdvancedSearchV2" }, "高级搜索", -1),
						S("input", {
							id: "accountAdvancedSearchV2",
							ref_key: "search",
							ref: a,
							type: "search",
							value: e.draftSearch,
							placeholder: "空格或 / 组合，如：协议 jp",
							autocomplete: "off",
							"aria-describedby": "accountAdvancedSearchHintV2 accountAdvancedSearchErrorV2",
							"aria-invalid": e.invalidSearch || void 0,
							onKeydown: n[7] ||= g(D((e) => r("clearSearch"), ["prevent"]), ["esc"]),
							onInput: n[8] ||= (e) => r("searchDraft", e.target.value),
							onCompositionstart: n[9] ||= (e) => r("compositionStart"),
							onCompositionend: n[10] ||= (e) => r("compositionEnd", e.target.value)
						}, null, 40, vn),
						e.draftSearch ? (i(), R("button", {
							key: 0,
							type: "button",
							"aria-label": "清空高级搜索",
							title: "清空高级搜索",
							onClick: n[11] ||= (e) => r("clearSearch")
						}, " × ")) : p("", !0)
					], 32),
					n[17] ||= S("span", {
						id: "accountAdvancedSearchHintV2",
						class: "ac-sr-only"
					}, "空格或 / 表示同时满足；支持方式、地区、邮箱、姓名、来源、备注、ID。完整文字加双引号。", -1),
					d(dn, {
						column: e.emailStatus,
						query: e.query,
						facets: e.facets,
						label: e.facetLabel,
						open: e.documentVisible && e.openFilter === "email_status",
						"onUpdate:open": n[13] ||= (e) => r("update:openFilter", e ? "email_status" : null),
						onChange: n[14] ||= (e, t) => r("changeFilter", e, t),
						onClear: n[15] ||= (e) => r("clearFilter", e)
					}, null, 8, [
						"column",
						"query",
						"facets",
						"label",
						"open"
					])
				])
			])
		]));
	}
});
// src/features/accounts/accountPlanQuotaPresentation.ts
function bn(e) {
	let t = H(e), n = String(t.plan_check_error ?? ""), r = String(t.current_plan_type ?? "").trim() || String(t.plan_type ?? "").trim() || "未查询", i = t.plan_checked_at ? `查询: ${String(t.plan_checked_at)}` : "未查询实时套餐", a = String(t.plan_check_network_route ?? ""), o = a === "proxy" ? `网络: 代理${t.plan_check_proxy_used ? ` (${String(t.plan_check_proxy_used)})` : ""}` : a === "direct_fallback" ? `网络: 直连回退${t.plan_check_proxy_fallback_reason ? ` (${String(t.plan_check_proxy_fallback_reason)})` : ""}` : a === "direct" ? "网络: 直连" : "", s = t.registration_proxy_region ? `注册出口: ${String(t.registration_proxy_provider ?? "代理")} / ${String(t.registration_proxy_region)}` : "", c = [
		n || i,
		s,
		o
	].filter(Boolean).join("；"), l = r.toLowerCase();
	if (l === "free") return {
		kind: "plan",
		text: r,
		pillClass: "status-success",
		tooltip: c
	};
	let u = l === "未查询" ? "status-used" : "status-success", d = t.plan_expires_at || t.expires_at || t.plan_renews_at || t.renews_at || "", f = U(d, !0), p = Ve(t.billing_period), m = He(t), h = [c];
	return p && h.push(`计费周期: ${p}`), t.billing_currency && h.push(`币种: ${String(t.billing_currency)}`), d && h.push(`到期时间: ${f || String(d)}`), t.plan_renews_at && h.push(`续费时间: ${String(t.plan_renews_at)}`), m && h.push(`折扣: ${m}`), t.discount_expires_at && h.push(`折扣结束: ${String(t.discount_expires_at)}`), t.discount_promo_campaign_id && h.push(`优惠: ${String(t.discount_promo_campaign_id)}`), {
		kind: "plan",
		text: r,
		pillClass: u,
		tooltip: h.join("；")
	};
}
function xn(e) {
	return {
		five_hour: "5H",
		weekly: "WEEKLY",
		monthly: "MONTH",
		daily: "DAY",
		custom: "CUSTOM"
	}[String(e?.kind ?? "").toLowerCase()] || String(e?.label ?? "OTHER").trim().toUpperCase();
}
function Sn(e) {
	let t = Number(e);
	return Number.isFinite(t) ? `${Math.round(Math.max(0, Math.min(100, t)))}%` : "";
}
function Cn(e) {
	let t = [xn(e)], n = Sn(e.used_percent), r = Sn(e.remaining_percent);
	n && t.push(`已用 ${n}`), r && t.push(`剩余 ${r}`);
	let i = Number(e.reset_at);
	if (Number.isFinite(i) && i > 0) {
		let e = /* @__PURE__ */ new Date((i > 0xe8d4a51000 ? i / 1e3 : i) * 1e3);
		Number.isNaN(e.getTime()) || t.push(`重置于 ${e.toLocaleString()}`);
	}
	return t.join(" · ");
}
function wn(e) {
	let t = H(e), n = Array.isArray(t.quota_windows) ? t.quota_windows.filter(Boolean) : [], r = String(t.quota_status ?? "").toLowerCase(), i = String(t.quota_checked_at ?? t.quota_last_success_at ?? ""), a = String(t.quota_error ?? "");
	if (!n.length) return r === "queued" || r === "running" || ["queued", "running"].includes(String(t.plan_check_status ?? "").toLowerCase()) ? {
		kind: "quota",
		state: "running",
		label: "查询中",
		tooltip: "",
		lines: [],
		singleLine: !1
	} : r === "failed" ? {
		kind: "quota",
		state: "failed",
		label: "查询失败",
		tooltip: a || "额度查询失败",
		lines: [],
		singleLine: !1
	} : r === "success" ? {
		kind: "quota",
		state: "empty_success",
		label: "未返回窗口",
		tooltip: i ? `查询于 ${i}` : "额度接口未返回窗口",
		lines: [],
		singleLine: !1
	} : {
		kind: "quota",
		state: "unqueried",
		label: "未查询",
		tooltip: "尚未查询额度",
		lines: [],
		singleLine: !1
	};
	let o = n.map(Cn);
	r === "failed" && o.push(`本次查询失败: ${a || "未知错误"}；显示上次成功快照`), i && o.push(`查询于 ${i}`);
	let s = {
		five_hour: 0,
		weekly: 1
	}, c = n.map((e, t) => ({
		window: e,
		index: t
	})).sort((e, t) => (s[String(e.window.kind ?? "").toLowerCase()] ?? 2) - (s[String(t.window.kind ?? "").toLowerCase()] ?? 2) || e.index - t.index).slice(0, 2);
	return {
		kind: "quota",
		state: "windows",
		label: "",
		tooltip: o.join("；"),
		lines: c.map(({ window: e }) => xn(e)),
		singleLine: c.length === 1
	};
}
// src/features/accounts/accountCellModels.ts
function Tn(e) {
	let t = H(e), n = vt(t);
	return {
		kind: "token",
		missing: n.key === "missing",
		key: n.key,
		label: n.key === "invalid" ? "失效" : n.label,
		title: n.title,
		httpStatus: n.key === "invalid" ? _t(t) : null,
		accountId: String(t.id ?? "")
	};
}
function En(e) {
	let t = H(e);
	return {
		kind: "totp",
		accountId: String(t.id ?? ""),
		totpEnabled: !!t.totp_enabled,
		manualImport: String(t.email_source ?? "").trim().toLowerCase() === "manual_import",
		deactivated: Le(t)
	};
}
function Dn(e) {
	let t = H(e), n = (e) => String(e || "-").replace("T", " "), r = (e) => {
		let t = n(e), r = t.match(/^\d{4}-(\d{2}-\d{2})(?:\s+(\d{2}:\d{2}))?/);
		return r ? [r[1], r[2]].filter(Boolean).join(" ") : t;
	}, i = (e, t) => ({
		label: e,
		datetime: String(t || ""),
		display: r(t)
	});
	if (String(t.email_source ?? "").trim().toLowerCase() === "manual_import") {
		let e = t.manual_imported_at || t.created_at;
		return {
			kind: "time",
			tooltip: `导入 ${n(e)}；更新 ${n(t.updated_at)}`,
			lines: [i("导入", e), i("更新", t.updated_at)]
		};
	}
	return {
		kind: "time",
		tooltip: `创建 ${n(t.created_at)}；更新 ${n(t.updated_at)}`,
		lines: [i("创建", t.created_at), i("更新", t.updated_at)]
	};
}
function On(e) {
	let t = H(e);
	return t.email_invalid === !0 ? {
		label: "邮箱失效",
		title: [String(t.email_invalid_reason || "该账号关联邮箱已标记失效"), t.email_invalid_at ? `标记时间：${String(t.email_invalid_at)}` : ""].filter(Boolean).join("；")
	} : null;
}
// src/features/accounts/accountMoreMenuModel.ts
function kn(e, t) {
	if (Le(e)) return null;
	if (["queued", "running"].includes(String(e.plan_check_status ?? ""))) {
		let n = e.plan_check_trigger === "registration_auto", r = e.plan_check_status === "queued";
		return {
			label: n ? r ? "自动查询排队中…" : "自动查询中…" : r ? "查询排队中…" : "查询中…",
			disabled: !0,
			title: "套餐查询正在执行，完成后可再次查询",
			attrs: { "data-plan-check": t }
		};
	}
	return {
		label: "查套餐",
		title: "查询当前套餐以及 Go、Plus 免费试用或折扣优惠",
		attrs: { "data-plan-check": t }
	};
}
function An(e) {
	if (Le(e)) return null;
	let t = String(e.codex_status ?? ""), n = String(e.codex_execution_status ?? ""), r = String(e.email ?? "");
	return [
		"queued",
		"running",
		"cancelling"
	].includes(n) || t === "retrying" ? {
		label: n === "cancelling" ? "停止中…" : "停止补跑",
		danger: !0,
		title: "协作式停止该账号正在进行的 Codex 补跑",
		attrs: { "data-codex-stop": r }
	} : t === "deactivated" ? null : {
		label: t === "success" ? "重新补跑 Codex" : "补跑 Codex",
		title: "重新跑一次 Codex 授权；按实际验证要求使用邮箱 OTP 和手机接码",
		attrs: { "data-codex-retry": r }
	};
}
function jn(e, t, n) {
	let r = e.registration_retry && typeof e.registration_retry == "object" ? e.registration_retry : null;
	return r ? r.active && Number(r.source_job_id) > 0 ? {
		label: "查看进行中的注册任务",
		title: String(r.reason || "原注册任务正在执行"),
		attrs: {
			"data-account-registration-task": String(r.source_job_id),
			"data-account-id": t
		}
	} : r.available && !n ? {
		label: String(r.label || "重跑注册"),
		title: String(r.reason || "复用原注册记录，继续未完成步骤"),
		attrs: { "data-account-registration-retry": t }
	} : {
		label: "重跑注册",
		disabled: !0,
		title: String(r.reason || "当前没有可重跑的原注册任务"),
		attrs: {}
	} : null;
}
function Mn(e, t = []) {
	let n = H(e), r = String(n.id ?? ""), i = String(n.email ?? ""), a = Le(n), o = Ue(t), s = jn(n, r, a), c = kn(n, r), l = An(n);
	return {
		sections: [
			{
				title: "凭据与查看",
				items: [
					{
						label: "复制整行",
						attrs: {
							"data-account-copy-secret": "copy_line",
							"data-account-id": r
						}
					},
					n.has_account_password ? {
						label: "复制账号密码",
						attrs: {
							"data-account-copy-secret": "account_password",
							"data-account-id": r
						}
					} : null,
					{
						label: "复制 Session",
						title: "复制已保存的浏览器 session JSON",
						attrs: {
							"data-account-copy-secret": "chatgpt_session",
							"data-account-id": r
						}
					},
					{
						label: "任务记录",
						title: "在任务实例中查看该账号的 Codex 补跑、查活、AT 刷新和套餐历史",
						attrs: { "data-account-task-history": i }
					}
				]
			},
			{
				title: "认证与补全",
				items: [
					a ? null : {
						label: "补密码",
						attrs: {
							"data-account-action": "password",
							"data-account-id": r
						}
					},
					a ? null : {
						label: "补 2FA",
						attrs: {
							"data-account-action": "twofa",
							"data-account-id": r
						}
					},
					a ? null : {
						label: "修改密码",
						attrs: {
							"data-account-action": "password_change",
							"data-account-id": r
						}
					},
					a ? null : {
						label: "修改 2FA",
						attrs: {
							"data-account-action": "twofa_change",
							"data-account-id": r
						}
					},
					a ? null : {
						label: "补全账号",
						attrs: {
							"data-account-action": "complete",
							"data-account-id": r
						}
					},
					a ? null : {
						label: "换绑邮箱",
						title: "协议自动领取新邮箱并换绑；不会启动浏览器",
						attrs: { "data-account-email-change": r }
					},
					a ? null : {
						label: "加入 Team",
						title: "将该账号加入指定 Team 工作区",
						attrs: { "data-account-join-team": r }
					},
					s
				]
			},
			{
				title: "检测与同步",
				items: [
					a ? null : {
						label: "查活",
						title: "只在线验证现有 Token；不会发送邮箱验证码或刷新 AT",
						attrs: { "data-account-live-check": r }
					},
					a ? null : {
						label: "刷新AT",
						title: o.title,
						attrs: {
							"data-account-refresh-token": r,
							"data-account-token-refresh": r
						}
					},
					c,
					l,
					{
						label: n.email_invalid === !0 ? "解除邮箱失效" : "标记邮箱失效",
						title: "仅更新独立邮箱失效标记，不修改 OpenAI 账号状态",
						attrs: {
							"data-account-email-invalid": r,
							"data-invalid": n.email_invalid === !0 ? "0" : "1"
						}
					},
					{
						label: n.archived ? "恢复" : "归档",
						title: n.archived ? "解除账号的归档标记" : "给账号加上归档标记",
						attrs: {
							"data-account-archive": r,
							"data-archived": n.archived ? "0" : "1"
						}
					}
				]
			}
		].map((e) => ({
			title: e.title,
			items: e.items.filter((e) => e !== null)
		})).filter((e) => e.items.length > 0),
		footer: [...a ? [{
			label: "已解封，恢复账号",
			title: "已确认 OpenAI 恢复访问权限后，解除本地停用标记",
			attrs: { "data-account-restore": r }
		}] : [], {
			label: "删除账号",
			danger: !0,
			title: "删除该账号本地记录；不可撤销",
			attrs: {
				"data-account-delete": r,
				"data-email": i
			}
		}]
	};
}
// src/features/accounts/presentation.ts
var Nn = [
	{
		key: "selection",
		label: "选择",
		className: "col-check"
	},
	{
		key: "id",
		label: "ID",
		className: "col-id",
		filter: "id"
	},
	{
		key: "email",
		label: "邮箱 / 姓名",
		className: "col-email",
		filter: "email"
	},
	{
		key: "source",
		label: "来源",
		className: "col-source",
		filter: "source"
	},
	{
		key: "registration_driver",
		label: "注册驱动",
		className: "col-registration-driver",
		filter: "registration_driver"
	},
	{
		key: "token",
		label: "Token",
		className: "col-token",
		filter: "token",
		cell: "token"
	},
	{
		key: "account_status",
		label: "账号状态",
		className: "col-account-status",
		filter: "account_status",
		cell: "account_status"
	},
	{
		key: "password",
		label: "账号密码",
		className: "col-small col-password",
		filter: "password",
		cell: "password"
	},
	{
		key: "plan",
		label: "套餐",
		className: "col-plan",
		filter: "plan",
		cell: "plan"
	},
	{
		key: "quota",
		label: "额度",
		className: "col-quota",
		filter: "quota",
		cell: "quota"
	},
	{
		key: "promotion",
		label: "套餐优惠",
		className: "col-trial",
		filter: "promotion",
		cell: "promotion"
	},
	{
		key: "totp",
		label: "2FA",
		className: "col-small col-2fa",
		filter: "totp",
		cell: "totp"
	},
	{
		key: "codex",
		label: "Codex",
		className: "col-status",
		filter: "codex",
		cell: "codex"
	},
	{
		key: "time",
		label: "创建 / 更新",
		className: "col-time",
		filter: "date",
		cell: "time"
	},
	{
		key: "actions",
		label: "操作",
		className: "col-actions"
	}
], Pn = [
	36,
	72,
	160,
	80,
	104,
	84,
	88,
	72,
	88,
	88,
	192,
	72,
	72,
	96,
	108
], Fn = Pn.map((e) => e / Pn.reduce((e, t) => e + t, 0) * 1500);
function In(e = {}) {
	return {
		cell(e, t) {
			switch (e) {
				case "token": return Tn(t);
				case "account_status": return {
					kind: "status_lines",
					className: "acc-v2-account-status",
					display: bt(t)
				};
				case "plan": return bn(t);
				case "quota": return wn(t);
				case "promotion": return mt(t);
				case "totp": return En(t);
				case "codex": return {
					kind: "status_lines",
					className: "acc-v2-codex",
					display: yt(t)
				};
				case "time": return Dn(t);
			}
		},
		passwordAuthDisplay: xt,
		menu: (t) => Mn(t, e.getConfigFields?.() ?? []),
		emailInvalidBadge: On,
		registrationDriverLabel: ze,
		facetLabel: Re,
		mobileSummary(e) {
			let t = bn(e).text, n = yt(e).label;
			return [
				e.email_source,
				t,
				e.totp_enabled ? "2FA 已验证" : "2FA 未验证",
				n && n !== "-" ? `Codex ${n}` : ""
			].filter((e) => e && e !== "-").join(" · ");
		},
		rowTone(e) {
			let t = bt(e).style;
			return t === "fail" ? "bad" : ["mute", "run"].includes(t) ? "warn" : "ok";
		}
	};
}
var Ln = [
	"account-registration-retry",
	"account-registration-task",
	"account-email-change",
	"account-join-team",
	"account-totp-copy",
	"account-copy-secret",
	"account-action",
	"plan-check",
	"account-live-check",
	"account-refresh-token",
	"account-task-history",
	"account-delete",
	"account-archive",
	"account-restore",
	"account-email-invalid",
	"codex-stop",
	"codex-retry",
	"copy-id"
];
function Rn(e) {
	if (!(e instanceof Element)) return;
	let t = e.closest("button,[data-copy-id]");
	if (!t || t.hasAttribute("disabled") || t.getAttribute("aria-disabled") === "true" || t.classList.contains("feature-unavailable")) return;
	let n = Ln.find((e) => t.hasAttribute(`data-${e}`));
	if (!n) return;
	let r = [
		"account-registration-task",
		"account-copy-secret",
		"account-action",
		"copy-id"
	].includes(n), i = n === "account-email-invalid" ? t.dataset.invalid : n === "account-archive" ? t.dataset.archived : r ? t.getAttribute(`data-${n}`) : void 0;
	return {
		action: i == null ? n : `${n}:${i}`,
		trigger: t
	};
}
// src/features/accounts/useAccountColumnWidths.ts
var zn = "gpt_console_table_widths_accounts", Bn = "gpt_console_table_total_accounts", Vn = "gpt_console_accounts_columns_v2", Hn = "3";
function Un() {
	let e = JSON.parse(localStorage.getItem(zn) || "null");
	if (!Array.isArray(e) || ![15, 16].includes(e.length)) return;
	let t = localStorage.getItem(Vn);
	if (t === Hn) return;
	let n = e.length === 15, r = Number(localStorage.getItem(Bn)), i = Number.isFinite(r) && r > 0 ? r : n ? 1396 : 1500, a = e.map((e) => Math.max(0, Number(e) || 0)), o = a.reduce((e, t) => e + t, 0), s = a.map((e) => o > 0 ? e / o * i : 0), c = s.length - 1, l = s[c], u = Pn.at(-1), d = t === "1" && l > u, f = l > u * 2 && l > i * .2;
	t !== "2" && (d || f) && (s[c] = u), n && s.splice(4, 0, Pn[4]), s.splice(12, 1);
	let p = Number(s.reduce((e, t) => e + t, 0).toFixed(4));
	if (!p) return;
	let m = s.map((e) => Number((e / p).toFixed(8)));
	localStorage.setItem(zn, JSON.stringify(m)), localStorage.setItem(Bn, String(p)), localStorage.setItem(Vn, Hn);
}
function Wn() {
	try {
		Un();
	} catch {}
	return ve({
		defaults: Fn,
		storageKey: zn,
		totalStorageKey: Bn,
		min: 28,
		max: 2e4,
		ratioPrecision: 8,
		totalPrecision: 4,
		onPersist: () => localStorage.setItem(Vn, Hn),
		onReset: () => localStorage.removeItem(Vn)
	});
}
// src/features/accounts/AccountEmailCopyButton.vue?vue&type=script&setup=true&lang.ts
var Gn = ["disabled"], Kn = Symbol("copyAccountEmail"), qn = /*#__PURE__*/ F(/* @__PURE__ */ n({
	__name: "AccountEmailCopyButton",
	props: {
		email: {},
		disabled: { type: Boolean }
	},
	setup(e) {
		let t = r(Kn, void 0);
		return (n, r) => e.email?.trim() ? (i(), R("button", {
			key: 0,
			type: "button",
			class: "account-email-copy",
			disabled: e.disabled || !L(t),
			"aria-label": "复制邮箱",
			title: "复制邮箱",
			onClick: r[0] ||= D((n) => L(t)?.(e.email.trim()), ["stop"])
		}, [...r[1] ||= [S("svg", {
			width: "15",
			height: "15",
			viewBox: "0 0 24 24",
			fill: "none",
			stroke: "currentColor",
			"stroke-width": "1.8",
			"stroke-linecap": "round",
			"stroke-linejoin": "round",
			"aria-hidden": "true",
			focusable: "false"
		}, [S("rect", {
			x: "8",
			y: "8",
			width: "12",
			height: "13",
			rx: "2"
		}), S("path", { d: "M15 8V5a2 2 0 0 0-2-2H5a2 2 0 0 0-2 2v9a2 2 0 0 0 2 2h3" })], -1)]], 8, Gn)) : p("", !0);
	}
}), [["__scopeId", "data-v-3c458f4e"]]), Jn = { class: "ac-password-cell" }, Yn = { class: "account-cell-lines" }, Xn = { class: "account-cell-line" }, Zn = [
	"data-account-id",
	"title",
	"disabled"
], Qn = {
	key: 1,
	class: "acc-v2-muted"
}, $n = {
	key: 0,
	class: "account-cell-line account-cell-line--sub"
}, er = { class: "account-cell-line account-cell-line--sub" }, tr = ["title"], nr = /* @__PURE__ */ n({
	__name: "AccountPasswordCell",
	props: {
		row: {},
		remote: {},
		disabled: { type: Boolean }
	},
	setup(e) {
		let t = e, n = O(() => String(t.row.email_source || "").trim().toLowerCase() === "manual_import"), r = O(() => n.value ? "手动导入资料已保存；点击复制账号密码。本地材料不代表远端已验证。" : "本地已保存；点击复制账号密码。本地保存不代表远端已接受。"), a = O(() => `最近远端密码结果：${t.remote.label}；最近一次有记录的认证结果，不代表当前密码或登录态仍有效。`);
		return (t, o) => (i(), R("div", Jn, [S("div", Yn, [
			S("div", Xn, [e.row.has_account_password ? (i(), R("button", {
				key: 0,
				type: "button",
				class: "acc-v2-token-copy",
				"data-account-copy-secret": "account_password",
				"data-account-id": e.row.id,
				title: r.value,
				disabled: e.disabled
			}, " 复制 ", 8, Zn)) : (i(), R("span", Qn, C(n.value ? "已导入密码" : "本地未保存"), 1))]),
			n.value && e.row.has_account_password ? (i(), R("div", $n, " 已导入密码 ")) : p("", !0),
			S("div", er, [S("span", { title: a.value }, C(e.remote.cellLabel), 9, tr)])
		])]));
	}
}), rr = { class: "ac-menu-group-label" }, ir = ["disabled", "title"], ar = ["disabled", "title"], or = /* @__PURE__ */ n({
	__name: "AccountRowMenu",
	props: {
		menu: {},
		stale: { type: Boolean }
	},
	setup(e) {
		return (t, n) => (i(), R(_, null, [(i(!0), R(_, null, o(e.menu.sections, (t) => (i(), R(_, { key: t.title }, [S("div", rr, C(t.title), 1), (i(!0), R(_, null, o(t.items, (t) => (i(), R("button", E({
			key: t.label,
			type: "button"
		}, { ref_for: !0 }, t.attrs, {
			class: { danger: t.danger },
			disabled: e.stale || t.disabled,
			title: t.title
		}), C(t.label), 17, ir))), 128))], 64))), 128)), e.menu.footer.length ? (i(), R(_, { key: 0 }, [n[0] ||= S("div", {
			class: "ac-menu-divider",
			role: "separator"
		}, null, -1), (i(!0), R(_, null, o(e.menu.footer, (t) => (i(), R("button", E({
			key: t.label,
			type: "button"
		}, { ref_for: !0 }, t.attrs, {
			class: { danger: t.danger },
			disabled: e.stale || t.disabled,
			title: t.title
		}), C(t.label), 17, ar))), 128))], 64)) : p("", !0)], 64));
	}
}), sr = [
	"data-copy-id",
	"disabled",
	"title"
], cr = {
	key: 1,
	class: "acc-v2-muted"
}, lr = {
	key: 2,
	class: "account-cell-lines"
}, ur = { class: "account-cell-line" }, dr = [
	"data-account-id",
	"disabled",
	"title"
], fr = {
	key: 0,
	class: "account-cell-line account-cell-line--sub"
}, pr = {
	key: 1,
	class: "account-cell-lines"
}, mr = { class: "account-cell-line" }, hr = ["title"], gr = ["title"], _r = {
	key: 2,
	class: "account-cell-lines"
}, vr = { class: "account-cell-line" }, yr = ["data-accounts-tooltip"], br = {
	key: 0,
	class: "pill status-running"
}, xr = ["data-accounts-tooltip"], Sr = ["data-accounts-tooltip"], Cr = ["data-accounts-tooltip"], wr = {
	key: 4,
	class: "account-promotion-cell account-promotion-cell--plans"
}, Tr = [
	"data-promotion-plan",
	"data-accounts-tooltip",
	"aria-label"
], Er = { class: "account-promotion-label" }, Dr = ["data-account-totp-cell"], Or = { class: "account-cell-line" }, kr = ["data-account-totp-copy", "disabled"], Ar = {
	key: 1,
	class: "acc-v2-muted"
}, jr = [
	"data-account-id",
	"disabled",
	"title"
], Mr = {
	key: 0,
	class: "account-cell-line account-cell-line--sub"
}, Nr = ["title"], Pr = { class: "account-time-label" }, Fr = ["datetime"], Ir = /* @__PURE__ */ n({
	__name: "AccountTableCell",
	props: {
		cell: {},
		stale: { type: Boolean }
	},
	setup(e) {
		return (t, n) => e.cell.kind === "token" ? (i(), R(_, { key: 0 }, [e.cell.copyId ? (i(), R("button", {
			key: 0,
			type: "button",
			class: "acc-v2-token-state",
			"data-copy-id": e.cell.copyId,
			disabled: e.stale,
			title: e.cell.title
		}, C(e.cell.label), 9, sr)) : e.cell.missing ? (i(), R("span", cr, C(e.cell.label), 1)) : (i(), R("div", lr, [S("div", ur, [S("button", {
			type: "button",
			class: b(["acc-v2-token-state", `is-${e.cell.key}`]),
			"data-account-copy-secret": "access_token",
			"data-account-id": e.cell.accountId,
			disabled: e.stale,
			title: e.cell.title
		}, C(e.cell.label), 11, dr)]), e.cell.httpStatus ? (i(), R("div", fr, " HTTP " + C(e.cell.httpStatus), 1)) : p("", !0)]))], 64)) : e.cell.kind === "status_lines" ? (i(), R("div", pr, [S("div", mr, [S("span", {
			class: b([e.cell.className, `is-${e.cell.display.style}`]),
			title: e.cell.display.title || void 0
		}, C(e.cell.display.label), 11, hr)]), e.cell.display.secondary ? (i(), R("div", {
			key: 0,
			class: "account-cell-line account-cell-line--sub",
			title: e.cell.display.secondaryTitle || e.cell.display.secondary
		}, C(e.cell.display.secondary), 9, gr)) : p("", !0)])) : e.cell.kind === "plan" ? (i(), R("div", _r, [S("div", vr, [S("span", {
			class: b(["pill", e.cell.pillClass]),
			"data-accounts-tooltip": e.cell.tooltip,
			tabindex: "0"
		}, C(e.cell.text), 11, yr)])])) : e.cell.kind === "quota" ? (i(), R(_, { key: 3 }, [e.cell.state === "running" ? (i(), R("span", br, C(e.cell.label), 1)) : e.cell.state === "failed" ? (i(), R("span", {
			key: 1,
			class: "pill status-failed",
			"data-accounts-tooltip": e.cell.tooltip,
			tabindex: "0"
		}, C(e.cell.label), 9, xr)) : e.cell.state === "empty_success" || e.cell.state === "unqueried" ? (i(), R("span", {
			key: 2,
			class: "acc-v2-muted",
			"data-accounts-tooltip": e.cell.tooltip,
			tabindex: "0"
		}, C(e.cell.label), 9, Sr)) : (i(), R("div", {
			key: 3,
			class: b(["quota-cell", { "quota-cell--single": e.cell.singleLine }]),
			"data-accounts-tooltip": e.cell.tooltip,
			tabindex: "0"
		}, [(i(!0), R(_, null, o(e.cell.lines, (e, t) => (i(), R("div", {
			key: t,
			class: "quota-cell-line"
		}, C(e), 1))), 128))], 10, Cr))], 64)) : e.cell.kind === "promotion" ? (i(), R("div", wr, [(i(!0), R(_, null, o(e.cell.tags, (e) => (i(), R("span", {
			key: e.plan,
			class: b(["account-promotion-tag", e.toneClass]),
			"data-promotion-plan": e.plan,
			"data-accounts-tooltip": e.tooltip,
			tabindex: "0",
			"aria-label": e.accessible
		}, [S("span", Er, C(e.label), 1)], 10, Tr))), 128))])) : e.cell.kind === "totp" ? (i(), R("div", {
			key: 5,
			class: "account-cell-lines status-action-cell",
			"data-account-totp-cell": e.cell.accountId
		}, [S("div", Or, [e.cell.totpEnabled ? (i(), R("button", {
			key: 0,
			type: "button",
			"data-account-totp-copy": e.cell.accountId,
			disabled: e.stale,
			title: "获取并复制当前 6 位 TOTP 验证码"
		}, " 复制 ", 8, kr)) : e.cell.manualImport ? (i(), R("span", Ar, "已导入 2FA")) : (i(), R("button", {
			key: 2,
			type: "button",
			"data-account-action": "twofa",
			"data-account-id": e.cell.accountId,
			disabled: e.stale || e.cell.deactivated,
			title: e.cell.deactivated ? "账号已停用，无法补充 2FA" : "为该账号补充 Authenticator 2FA"
		}, " 补充 ", 8, jr))]), e.cell.manualImport && e.cell.totpEnabled ? (i(), R("div", Mr, " 已导入 2FA ")) : p("", !0)], 8, Dr)) : e.cell.kind === "time" ? (i(), R("div", {
			key: 6,
			class: "account-cell-lines account-times-cell",
			title: e.cell.tooltip
		}, [(i(!0), R(_, null, o(e.cell.lines, (e) => (i(), R("div", {
			key: e.label,
			class: "account-cell-line"
		}, [S("span", Pr, C(e.label), 1), S("time", { datetime: e.datetime }, C(e.display), 9, Fr)]))), 128))], 8, Nr)) : p("", !0);
	}
}), Lr = {
	owner: "所有者",
	admin: "管理员",
	member: "成员"
}, Rr = {
	unconfirmed: "待确认",
	left: "已退出"
};
function zr(e) {
	let t = e.display_name || e.name || e.workspace_id || `#${e.team_id}`, n = [Lr[String(e.role || "").toLowerCase()] || "", Rr[String(e.membership_state || "").toLowerCase()] || ""].filter(Boolean).join("·");
	return n ? `${t} · ${n}` : t;
}
function Br(e) {
	return `${e.display_name || e.name || e.workspace_id || `#${e.team_id}`} · 角色：${Lr[String(e.role || "").toLowerCase()] || e.role || "待核验"} · 状态：${{
		joined: "已加入",
		unconfirmed: "待确认",
		left: "已退出"
	}[String(e.membership_state || "").toLowerCase()] || e.membership_state || "未知"} · Team #${e.team_id}`;
}
// src/features/accounts/AccountsTableRow.vue?vue&type=script&setup=true&lang.ts
var Vr = ["data-account-row"], Hr = { class: "col-check" }, Ur = [
	"data-account-id",
	"aria-label",
	"checked",
	"disabled"
], Wr = { class: "col-id" }, Gr = { class: "col-email" }, Kr = { class: "account-email-line" }, qr = ["disabled", "data-account-detail-id"], Jr = { class: "acc-v2-email" }, Yr = {
	key: 0,
	class: "pill status-used",
	title: "该账号已归档"
}, Xr = { class: "acc-v2-sub account-cell-line account-cell-line--sub account-email-meta" }, Zr = {
	key: 0,
	class: "account-email-name"
}, Qr = ["title"], $r = {
	key: 2,
	class: "acc-team-membership-badges"
}, ei = {
	key: 0,
	class: "acc-team-pill acc-team-pill--conflict",
	title: "该账号在本地同时关联了多个 Team 工作区"
}, ti = ["title"], ni = { class: "acc-mobile-meta" }, ri = { class: "col-source" }, ii = { class: "col-registration-driver" }, ai = ["data-label"], oi = { class: "col-actions" }, si = { class: "account-cell-lines acc-v2-actions" }, ci = ["disabled", "data-account-detail-id"], li = ["disabled"], ui = /* @__PURE__ */ n({
	__name: "AccountsTableRow",
	props: {
		entry: {},
		selected: { type: Boolean },
		stale: { type: Boolean },
		visible: { type: Boolean },
		menuOpen: { type: Boolean },
		bodyColumns: {},
		presentation: {},
		isRowActionPending: { type: Function }
	},
	emits: [
		"select",
		"rowClick",
		"update:menuOpen"
	],
	setup(e, { emit: t }) {
		let n = t;
		return (t, r) => (i(), R("tr", {
			"data-account-row": e.entry.id,
			class: b({ "ac-row-selected": e.selected }),
			onClick: r[4] ||= (t) => n("rowClick", t, e.entry.row)
		}, [
			S("td", Hr, [S("input", {
				type: "checkbox",
				class: "account-row-check",
				"data-account-id": e.entry.id,
				"aria-label": `选择账号 ${e.entry.row.email || e.entry.id}`,
				checked: e.selected,
				disabled: e.stale,
				onChange: r[0] ||= (t) => n("select", e.entry.id, t.target.checked)
			}, null, 40, Ur)]),
			S("td", Wr, [d(me, { text: `#${e.entry.id}` }, null, 8, ["text"])]),
			S("td", Gr, [
				S("div", Kr, [
					S("button", {
						type: "button",
						class: "acc-v2-email-link",
						disabled: e.stale,
						"data-account-detail-id": e.entry.id,
						title: "查看账号详情"
					}, [S("span", {
						class: b(["acc-mobile-dot", `is-${e.entry.tone}`]),
						"aria-hidden": "true"
					}, null, 2), S("span", Jr, C(e.entry.row.email), 1)], 8, qr),
					d(qn, {
						email: e.entry.row.email,
						disabled: e.stale || !e.visible
					}, null, 8, ["email", "disabled"]),
					e.entry.row.archived ? (i(), R("span", Yr, "归档")) : p("", !0)
				]),
				S("div", Xr, [
					e.entry.row.team_memberships?.length ? p("", !0) : (i(), R("span", Zr, C(e.entry.row.user_name || "-"), 1)),
					e.entry.invalidBadge ? (i(), R("span", {
						key: 1,
						class: "pill status-failed account-email-invalid-badge",
						title: e.entry.invalidBadge.title
					}, C(e.entry.invalidBadge.label), 9, Qr)) : p("", !0),
					e.entry.row.team_memberships?.length ? (i(), R("span", $r, [e.entry.row.team_memberships.length > 1 ? (i(), R("span", ei, "归属冲突")) : p("", !0), (i(!0), R(_, null, o(e.entry.row.team_memberships, (e) => (i(), R("span", {
						key: String(e.team_id),
						class: "acc-team-pill",
						title: L(Br)(e)
					}, C(L(zr)(e)), 9, ti))), 128))])) : p("", !0)
				]),
				S("div", ni, C(e.entry.mobile), 1)
			]),
			S("td", ri, [d(me, { text: e.entry.row.email_source === "manual_import" ? e.presentation.facetLabel("source", "manual_import") : e.entry.row.email_source || "-" }, null, 8, ["text"])]),
			S("td", ii, [d(me, { text: e.presentation.registrationDriverLabel(e.entry.row.registration_driver) }, null, 8, ["text"])]),
			(i(!0), R(_, null, o(e.bodyColumns, (t) => (i(), R("td", {
				key: t.key,
				class: b(t.className),
				"data-label": t.label
			}, [t.cell === "password" ? (i(), x(nr, {
				key: 0,
				row: e.entry.row,
				remote: e.presentation.passwordAuthDisplay(e.entry.row),
				disabled: e.stale || !e.visible || e.isRowActionPending?.("account-copy-secret:account_password", e.entry.id) === !0
			}, null, 8, [
				"row",
				"remote",
				"disabled"
			])) : t.cell ? (i(), x(Ir, {
				key: 1,
				cell: e.entry.cells[t.cell],
				stale: e.stale
			}, null, 8, ["cell", "stale"])) : p("", !0)], 10, ai))), 128)),
			S("td", oi, [S("div", si, [S("button", {
				type: "button",
				class: "acc-v2-detail",
				disabled: e.stale,
				"data-account-detail-id": e.entry.id
			}, " 详情 ", 8, ci), d(L(xe), {
				open: e.menuOpen,
				modal: !1,
				"onUpdate:open": r[3] ||= (e) => n("update:menuOpen", e)
			}, {
				default: a(() => [d(L(Ce), { "as-child": "" }, {
					default: a(() => [S("button", {
						type: "button",
						class: "acc-v2-more-btn",
						disabled: e.stale,
						"aria-label": "更多账号操作"
					}, " 更多 ", 8, li)]),
					_: 1
				}), d(L(we), null, {
					default: a(() => [d(L(Se), {
						class: "ac-row-menu accounts-table-v2",
						"data-account-menu": e.entry.id,
						side: "bottom",
						align: "end",
						"side-offset": 4,
						"collision-padding": 8,
						onOpenAutoFocus: r[2] ||= D(() => {}, ["prevent"])
					}, {
						default: a(() => [S("div", {
							class: "acc-v2-more-menu ac-menu-content",
							onClick: r[1] ||= (t) => n("rowClick", t, e.entry.row)
						}, [d(or, {
							menu: e.entry.menu,
							stale: e.stale
						}, null, 8, ["menu", "stale"])])]),
						_: 1
					}, 8, ["data-account-menu"])]),
					_: 1
				})]),
				_: 1
			}, 8, ["open"])])])
		], 10, Vr));
	}
}), di = ["aria-busy"], fi = ["data-stale"], pi = [
	"checked",
	"indeterminate",
	"disabled"
], mi = { id: "accountsBodyV2" }, hi = /* @__PURE__ */ n({
	__name: "AccountsTable",
	props: {
		items: {},
		selected: {},
		query: {},
		facets: {},
		presentation: {},
		isRowActionPending: { type: Function },
		loading: { type: Boolean },
		error: {},
		invalidSearch: { type: Boolean },
		stale: { type: Boolean },
		visible: { type: Boolean },
		pageSelected: { type: Boolean },
		pageIndeterminate: { type: Boolean },
		openFilter: {}
	},
	emits: [
		"select",
		"selectPage",
		"action",
		"detail",
		"retry",
		"filter",
		"clearFilter",
		"update:openFilter"
	],
	setup(e, { expose: t, emit: n }) {
		let r = e, a = n, { widths: c, total: l, resize: u, resizeWithKeyboard: m, resetColumns: h } = Wn(), g = j(), v = j(null), y = Nn.filter((e) => e.cell), w = y.flatMap(({ cell: e }) => e && e !== "password" ? [e] : []), E = O(() => (r.stale && r.loading ? [] : r.items).map((e) => ({
			row: e,
			id: String(e.id),
			cells: Object.fromEntries(w.map((t) => [t, r.presentation.cell(t, e)])),
			menu: r.presentation.menu(e),
			invalidBadge: r.presentation.emailInvalidBadge(e),
			mobile: r.presentation.mobileSummary(e),
			tone: r.presentation.rowTone(e)
		}))), D = (e) => ie.find((t) => t.key === e);
		function A(e, t) {
			if (r.stale || !r.visible) {
				e.preventDefault(), e.stopPropagation();
				return;
			}
			let n = e.target instanceof Element ? e.target : null, i = n?.closest("[data-account-detail-id]");
			if (i) {
				e.preventDefault(), e.stopPropagation(), a("detail", String(t.id), i);
				return;
			}
			let o = Rn(e.target);
			o ? (e.preventDefault(), e.stopPropagation(), v.value = null, a("action", o.action, String(t.id), o.trigger)) : window.matchMedia("(max-width:860px)").matches && !n?.closest("button,a,input,label,[role=\"dialog\"]") && a("detail", String(t.id), null);
		}
		function M() {
			v.value = null;
		}
		function N(e) {
			e.target instanceof Element && e.target.closest(".ac-row-menu") || M();
		}
		return f(() => r.visible, (e) => {
			e || M();
		}), f(() => r.stale, (e) => {
			e && M();
		}), f(() => r.items, (e) => {
			v.value && !e.some((e) => String(e.id) === v.value) && M();
		}), s(() => {
			window.addEventListener("resize", M), window.addEventListener("scroll", N, !0);
		}), T(() => {
			window.removeEventListener("resize", M), window.removeEventListener("scroll", N, !0);
		}), t({ resetColumns: h }), (t, n) => (i(), R(_, null, [d(_e, {
			label: "全选当前页账号",
			checked: e.pageSelected,
			indeterminate: e.pageIndeterminate,
			disabled: e.stale || !e.items.length,
			onChange: n[0] ||= (e) => a("selectPage", e)
		}, null, 8, [
			"checked",
			"indeterminate",
			"disabled"
		]), S("div", {
			"data-list-scroll": "",
			ref_key: "root",
			ref: g,
			class: "accounts-table-v2-wrap ac-table-scroll",
			tabindex: "0",
			"aria-label": "账号列表，可横向滚动",
			"aria-busy": e.loading,
			onScroll: M
		}, [S("table", {
			class: "accounts-table-v2 ac-table",
			style: k({ width: `${L(l)}px` }),
			"data-stale": e.stale || void 0
		}, [
			n[6] ||= S("caption", { class: "ac-sr-only" }, " 账号资产，支持跨页选择 ", -1),
			S("colgroup", null, [(i(!0), R(_, null, o(L(c), (e, t) => (i(), R("col", {
				key: t,
				style: k({ width: `${e}px` })
			}, null, 4))), 128))]),
			S("thead", null, [S("tr", null, [(i(!0), R(_, null, o(L(Nn), (t, r) => (i(), R("th", {
				key: t.key,
				scope: "col",
				class: b(t.className)
			}, [t.key === "selection" ? (i(), R("input", {
				key: 0,
				id: "accountsSelectAllV2",
				type: "checkbox",
				"aria-label": "全选当前页账号",
				checked: e.pageSelected,
				indeterminate: e.pageIndeterminate,
				disabled: e.stale || !e.items.length,
				onChange: n[1] ||= (e) => a("selectPage", e.target.checked)
			}, null, 40, pi)) : t.filter ? (i(), x(dn, {
				key: 1,
				column: D(t.filter),
				query: e.query,
				facets: e.facets,
				label: e.presentation.facetLabel,
				open: e.visible && e.openFilter === t.filter,
				"onUpdate:open": (e) => a("update:openFilter", e ? t.filter : null),
				onChange: n[2] ||= (e, t) => a("filter", e, t),
				onClear: n[3] ||= (e) => a("clearFilter", e)
			}, null, 8, [
				"column",
				"query",
				"facets",
				"label",
				"open",
				"onUpdate:open"
			])) : (i(), R(_, { key: 2 }, [z(C(t.label), 1)], 64)), r ? (i(), x(ye, {
				key: 3,
				label: t.label,
				onStart: (e) => L(u)(r, e),
				onNudge: (e) => L(m)(r, e)
			}, null, 8, [
				"label",
				"onStart",
				"onNudge"
			])) : p("", !0)], 2))), 128))])]),
			S("tbody", mi, [(i(!0), R(_, null, o(E.value, (t) => (i(), x(ui, {
				key: t.id,
				entry: t,
				selected: e.selected.has(t.id),
				stale: e.stale,
				visible: e.visible,
				"menu-open": e.visible && !e.stale && v.value === t.id,
				"body-columns": L(y),
				presentation: e.presentation,
				"is-row-action-pending": e.isRowActionPending,
				"onUpdate:menuOpen": (e) => v.value = e ? t.id : null,
				onSelect: n[4] ||= (e, t) => a("select", e, t),
				onRowClick: A
			}, null, 8, [
				"entry",
				"selected",
				"stale",
				"visible",
				"menu-open",
				"body-columns",
				"presentation",
				"is-row-action-pending",
				"onUpdate:menuOpen"
			]))), 128)), E.value.length ? p("", !0) : (i(), x(be, {
				key: 0,
				class: "ac-empty",
				colspan: L(Nn).length,
				loading: e.loading,
				error: e.invalidSearch ? "" : e.error,
				"loading-title": "正在加载账号",
				"loading-text": "正在同步账号状态和授权信息",
				"error-title": "账号加载失败",
				title: e.invalidSearch ? "搜索条件有误" : "暂无匹配账号",
				text: e.invalidSearch ? "请按输入框旁的提示修改，或清空高级搜索。" : "可移除部分搜索条件，或切换活跃与归档账号视图。",
				"retry-label": "重试",
				onRetry: n[5] ||= (e) => a("retry")
			}, null, 8, [
				"colspan",
				"loading",
				"error",
				"title",
				"text"
			]))])
		], 12, fi)], 40, di)], 64));
	}
});
// src/api/accounts/query.ts
function gi(e, t, n) {
	return n ? e.toLegacy(t, {
		page: n.page,
		page_size: n.pageSize
	}).toString() : e.toLegacy(t).toString();
}
// src/features/accounts/accountListModel.ts
function G(e) {
	return Array.isArray(e) ? e.map(G) : e && typeof e == "object" ? Object.fromEntries(Object.entries(e).map(([e, t]) => [e, G(t)])) : e;
}
function _i(e) {
	return e && typeof e == "object" && (Object.values(e).forEach(_i), Object.freeze(e)), e;
}
function vi(e) {
	return _i(G(e));
}
function yi(e) {
	let t = String(e);
	if (!/^[1-9]\d*$/.test(t) || !Number.isSafeInteger(Number(t))) throw Error("账号 ID 无效");
	return t;
}
// src/features/accounts/accountFacetCache.ts
var bi = 3e4, xi = [
	"source",
	"registration_driver",
	"token",
	"password",
	"plan",
	"quota",
	"promotion",
	"totp",
	"codex",
	"account_status",
	"email_status"
];
function Si(e, t) {
	let n = G(t);
	for (let t of xi) {
		let r = t === "plan" ? e.plan : e.filters[t] || [];
		if (!r.length) continue;
		let i = n[t] ?? [];
		n[t] = [...i, ...r.filter((e) => !i.some((t) => t.value === e)).map((e) => ({
			value: e,
			count: 0
		}))];
	}
	return n;
}
function Ci() {
	let e;
	return {
		shouldFetch(t, n) {
			return !t || e?.filter !== n || Date.now() - e.readAt >= bi;
		},
		commit(t, n) {
			e = {
				filter: t,
				readAt: n
			};
		},
		reset() {
			e = void 0;
		}
	};
}
// src/features/accounts/useAccountSelection.ts
function wi(e) {
	let { query: t, items: n, stale: r, invalidSearch: i, isDisposed: a } = e, o = h(/* @__PURE__ */ new Set()), s = h({}), c = 0, l = O(() => n.value.length > 0 && n.value.every((e) => o.value.has(String(e.id)))), u = O(() => !l.value && n.value.some((e) => o.value.has(String(e.id))));
	function d() {
		o.value = /* @__PURE__ */ new Set(), s.value = {}, ++c;
	}
	function f(e, t) {
		if (a()) return;
		if (t && (r.value || i.value)) throw Error("当前筛选结果尚未加载");
		let l = yi(e), u = n.value.find((e) => String(e.id) === l);
		if (t && !u) throw Error("账号不在当前页");
		let d = new Set(o.value), f = { ...s.value };
		t ? (d.add(l), u?.email?.trim() ? f[l] = u.email : delete f[l]) : (d.delete(l), delete f[l]), o.value = d, s.value = f, ++c;
	}
	function p(e) {
		for (let t of n.value) f(String(t.id), e);
	}
	function m(e) {
		for (let t of e) f(t, !1);
	}
	function g(e = {}) {
		let r = [...new Set((e.ids ?? [...o.value]).map(yi))], i = {}, a = new Map(n.value.map((e) => [String(e.id), e]));
		for (let e of r) {
			let t = a.has(e) ? a.get(e)?.email : s.value[e];
			t && (i[e] = t);
		}
		if (e.requireEmails && (r.length > 500 || r.some((e) => !i[e]?.trim()))) throw Error(r.length > 500 ? "一次最多处理 500 个账号" : "账号邮箱快照不完整，请刷新后重新选择");
		return vi({
			query: t.value,
			ids: r,
			expectedEmails: i,
			created_at: (/* @__PURE__ */ new Date()).toISOString(),
			source: "accounts",
			generation: c
		});
	}
	function _(e = {}) {
		let t = g(e), r = new Set(t.ids);
		return vi({
			accountIds: t.ids,
			expectedEmails: t.expectedEmails,
			querySnapshot: t.query,
			archived: t.query.archived,
			rowHints: n.value.filter((e) => r.has(String(e.id)))
		});
	}
	function v(e) {
		let t = n.value.find((t) => String(t.id) === e);
		return t ? vi(t) : void 0;
	}
	return {
		selected: o,
		selectedEmails: s,
		pageSelected: l,
		pageIndeterminate: u,
		clearSelection: d,
		toggle: f,
		togglePage: p,
		removeAcknowledgedSelection: m,
		getAccountSelectionSnapshot: g,
		getActionContext: _,
		getRowSnapshot: v
	};
}
// src/features/accounts/useAccountPlanDetails.ts
function Ti() {
	throw new DOMException("读取已失效", "AbortError");
}
function Ei(e) {
	return G({
		account_promotions: e.account_promotions ?? null,
		promotion_query_snapshot: e.promotion_query_snapshot ?? null,
		plan_check_country_results: e.plan_check_country_results ?? []
	});
}
function Di(e, t, n) {
	let r = /* @__PURE__ */ new Map(), i = /* @__PURE__ */ new Map(), a = 0;
	function o(e) {
		return [...i.values()].some((t) => t === e);
	}
	function s() {
		let e = /* @__PURE__ */ new Set([...t.value.map((e) => String(e.id)), ...i.values()]);
		for (let [t, n] of r) e.has(t) || (n.request?.controller.abort(), r.delete(t));
	}
	function c() {
		for (let e of r.values()) e.request?.controller.abort(), e.request = void 0, ++e.version;
	}
	function l(e) {
		let t = String(e.id), n = r.get(t);
		n?.request?.controller.abort(), r.set(t, {
			revision: "",
			version: (n?.version ?? 0) + 1,
			details: Ei(e)
		});
	}
	function u() {
		c(), i.clear(), s();
	}
	function d() {
		c(), i.clear(), r.clear();
	}
	function f(e, t, n) {
		let i = G(e);
		for (let e of n) delete i[e];
		Object.assign(i, G(t));
		let a = String(e.id), o = r.get(a);
		if (!o || o.revision !== t.plan_details_revision) {
			o?.request?.controller.abort(), r.set(a, {
				revision: t.plan_details_revision,
				version: (o?.version ?? 0) + 1
			});
			let e = (e) => e?.map((e) => {
				let t = e.plan;
				return {
					...e,
					plan: typeof t == "string" && t.trim() ? t : "plus"
				};
			}) ?? null;
			i.account_promotions = e(t.plan_summary.promotions), i.plan_check_country_results = t.plan_summary.countries.map((t) => {
				let { promotions: n, ...r } = t;
				return {
					...r,
					...Array.isArray(n) ? { result: { account_promotions: e(n) } } : {}
				};
			}), delete i.promotion_query_snapshot;
		}
		return i;
	}
	async function p(i) {
		n() && o(i) || Ti();
		let a = r.get(i);
		if (a || Ti(), a.details) return vi({
			accountId: i,
			revision: a.revision,
			item: a.details
		});
		if (a.request) return a.request.promise;
		let c = new AbortController(), l = a.version, u = e.planDetails(i, c.signal).then(async (e) => {
			n() && o(i) || Ti();
			let s = r.get(i);
			return s || Ti(), s !== a || s.version !== l ? p(i) : (s.details = G(e.item), t.value = t.value.map((t) => String(t.id) === i ? {
				...t,
				...G(e.item)
			} : t), vi({
				accountId: i,
				revision: s.revision,
				item: s.details
			}));
		}, (e) => {
			n() && o(i) || Ti();
			let t = r.get(i);
			if (t && (t !== a || t.version !== l)) return p(i);
			throw e;
		}).finally(() => {
			a.request?.promise === u && (a.request = void 0), s();
		});
		return a.request = {
			version: l,
			controller: c,
			promise: u
		}, u;
	}
	async function m(e, t) {
		let a = yi(e);
		for (;;) {
			i.get(t) === a && n() || Ti();
			let e = r.get(a), o = e?.version, s;
			try {
				s = await p(a);
			} catch (e) {
				throw i.get(t) === a && n() || Ti(), e;
			}
			if (i.get(t) === a && n() || Ti(), r.get(a) === e && e?.version === o) return s;
		}
	}
	function h(e) {
		let t = yi(e), n = ++a;
		if (!r.has(t)) throw Error("账号详情已失效，请刷新列表");
		return i.set(n, t), {
			openGeneration: n,
			loadPlanDetails: m,
			release() {
				if (i.delete(n)) {
					if (!o(t)) {
						let e = r.get(t);
						e?.request && (e.request.controller.abort(), e.request = void 0, ++e.version);
					}
					s();
				}
			}
		};
	}
	return {
		pruneDetails: s,
		cancelDetails: c,
		acceptFullRow: l,
		applyStatus: f,
		hideConsumers: u,
		disposeDetails: d,
		openPlanDetailsConsumer: h,
		loadPlanDetails: m
	};
}
// src/features/accounts/useAccountReads.ts
function Oi(e) {
	let n = 0, r = 0, i = De(), a = De(), o, s, c = "", l, u = (t, r) => t === n && r === e.signature.value && e.canRead();
	function d() {
		++n, ++r, i.cancel(), a.cancel(), clearTimeout(o), clearTimeout(s), o = s = void 0, e.loading.value = e.polling.value = !1;
	}
	function f() {
		clearTimeout(o), o = void 0, e.canRead() && l !== e.query.value.q && (o = setTimeout(() => {
			_();
		}, 5e3));
	}
	function p(t) {
		l = e.query.value.q, e.invalidSearch.value = !0, e.error.value = t, e.facetCache.reset(), e.items.value = [], e.total.value = 0, e.searchTerms.value = [], e.facets.value = {}, e.planDetails.pruneDetails();
	}
	function m(t) {
		e.items.value = G(t);
		for (let t of e.items.value) e.planDetails.acceptFullRow(t);
		e.planDetails.pruneDetails();
	}
	async function h(t) {
		if (d(), !e.canRead()) return;
		let r = n, a = i.start(), o = gi(e.adapter, e.query.value), s = e.facetCache.shouldFetch(t, o), h;
		e.loading.value = !0;
		try {
			for (let t = 0; t < 2; t++) {
				let n = e.signature.value, i = G(e.query.value), d = e.page.value, f = e.size.value, p = s && !h, g = await e.api.list(i, d, f, a.signal, { includeFacets: p });
				if (!u(r, n) || !a.isCurrent()) return;
				p && (h = {
					values: g.facets,
					readAt: Date.now()
				});
				let _ = Math.max(1, Math.ceil(g.total / f));
				if (d > _) {
					if (e.page.value = _, !t) continue;
					e.error.value = "列表范围已变化，请刷新后重试";
					return;
				}
				h && (e.facets.value = Si(e.query.value, h.values), e.facetCache.commit(o, h.readAt)), m(g.items), e.total.value = g.total, e.searchTerms.value = G(g.search_terms), e.renderedSignature.value = n, c = "", e.error.value = "", e.invalidSearch.value = !1, l = void 0;
				return;
			}
		} catch (t) {
			if (r !== n || !a.isCurrent() || !e.canRead() || Te(t)) return;
			let i = t instanceof Error ? t.message : "加载账号失败";
			t instanceof Ee && t.code === "account_search_invalid" ? p(i) : e.error.value = i;
		} finally {
			a.finish(), r === n && (e.loading.value = !1, f());
		}
	}
	function g() {
		return h(!1);
	}
	async function _() {
		if (clearTimeout(o), o = void 0, !e.canRead() || e.loading.value || e.polling.value || e.stale.value || l === e.query.value.q) return f(), !1;
		let t = n, r = e.signature.value, i = a.start();
		e.polling.value = !0;
		try {
			let n = await e.api.statuses(G(e.query.value), e.page.value, e.size.value, i.signal);
			if (!u(t, r) || !i.isCurrent()) return !1;
			let a = new Map(e.items.value.map((e) => [String(e.id), e]));
			if (n.total !== e.total.value || n.items.length !== e.items.value.length || n.items.some((t, n) => String(t.id) !== String(e.items.value[n]?.id)) || new Set(n.items.map((e) => e.id)).size !== n.items.length) return await g(), !1;
			e.queue.value = G(n.queue);
			let o = (e) => e === "queued" || e === "running", s = !1;
			return c !== n.revision && (e.items.value = n.items.map((t) => {
				let r = a.get(String(t.id));
				return o(r.plan_check_status) && !o(t.plan_check_status) && (s = !0), e.planDetails.applyStatus(r, t, n.status_fields);
			}), c = n.revision), !u(t, r) || !i.isCurrent() ? !1 : !s || (await g(), !1);
		} catch (e) {
			return u(t, r) && i.isCurrent() && e instanceof Ee && e.code === "account_search_invalid" && p(e instanceof Error ? e.message : "筛选语法无效"), !1;
		} finally {
			i.finish(), t === n && (e.polling.value = !1, f());
		}
	}
	function v(n = 0, i = !1) {
		if (d(), !e.canRead()) return;
		let a = r, o = () => {
			a === r && e.canRead() && h(i);
		};
		n ? s = setTimeout(o, n) : t(o);
	}
	function y() {
		l = void 0;
	}
	function b(t) {
		t !== e.visible.value && (e.visible.value = t, t ? v() : (d(), e.planDetails.hideConsumers()));
	}
	function x() {
		e.documentVisible() ? e.visible.value && v() : (d(), e.planDetails.cancelDetails());
	}
	return {
		invalidate: d,
		refresh: g,
		pollStatuses: _,
		requestRefresh: v,
		clearInvalidQuery: y,
		setVisible: b,
		visibilityChanged: x
	};
}
// src/features/accounts/useAccountQueryActions.ts
function ki(e) {
	let t = !1, n;
	function r(t, r = 0) {
		if (e.isDisposed()) return;
		let i = e.adapter.normalize(t);
		clearTimeout(n), n = void 0, gi(e.adapter, i) === gi(e.adapter, e.query.value) && i.limit === e.query.value.limit ? e.draftSearch.value = i.q : (e.query.value = G(i), e.draftSearch.value = i.q, e.page.value = 1, e.clearSelection(), e.invalidSearch.value = !1, e.error.value = "", e.clearInvalidQuery(), e.requestRefresh(r));
	}
	function i(t, n = 0) {
		r({
			...G(e.query.value),
			...G(t)
		}, n);
	}
	function a(t, n = 0) {
		i({ filters: {
			...G(e.query.value.filters),
			...G(t)
		} }, n);
	}
	function o(t) {
		let n = e.adapter.viewScope(t);
		i(n.plus_scope === "plus" == (e.query.value.plus_scope === "plus") ? n : {
			...n,
			plan: []
		});
	}
	function s() {
		let { archived: t, team_scope: n, plus_scope: i } = e.query.value;
		r(e.adapter.normalize({
			archived: t,
			team_scope: n,
			plus_scope: i
		}));
	}
	function c(t) {
		if (e.isDisposed() || !Number.isFinite(t)) return;
		let n = Math.min(e.pages.value, Math.max(1, Math.floor(t)));
		n !== e.page.value && (e.page.value = n, e.requestRefresh(0, !0));
	}
	function l(t) {
		if (e.isDisposed() || !Number.isFinite(t) || t < 1) return;
		let n = Math.min(500, Math.floor(t));
		n !== e.size.value && (e.size.value = n, e.page.value = 1, e.requestRefresh(0, !0));
	}
	function u(r) {
		e.draftSearch.value = r, clearTimeout(n), n = void 0, !t && !e.isDisposed() && (n = setTimeout(() => {
			i({ q: e.draftSearch.value });
		}, 250));
	}
	function d() {
		t = !0, clearTimeout(n), n = void 0;
	}
	function f(e) {
		t = !1, u(e);
	}
	function p() {
		t || (clearTimeout(n), i({ q: e.draftSearch.value }));
	}
	function m() {
		t = !1, clearTimeout(n), i({ q: "" });
	}
	function h(e) {
		i({ q: e.query_without });
	}
	function g() {
		clearTimeout(n);
	}
	return {
		commitQuery: r,
		updateQuery: i,
		updateFilters: a,
		setViewScope: o,
		resetFilters: s,
		setPage: c,
		setSize: l,
		setSearchDraft: u,
		compositionStart: d,
		compositionEnd: f,
		submitSearch: p,
		clearSearch: m,
		removeSearchTerm: h,
		disposeSearch: g
	};
}
// src/features/accounts/useAccounts.ts
function Ai(t, n) {
	let r = h(t.normalize()), i = h([]), a = h({}), o = h([]), s = h(null), c = j(0), l = j(1), u = j(20), d = j(!1), p = j(!1), m = j(!1), g = j(""), _ = j(!1), v = j(""), y = j(""), b = O(() => Math.max(1, Math.ceil(c.value / u.value))), x = O(() => gi(t, r.value, {
		page: l.value,
		pageSize: u.value
	})), S = O(() => y.value !== x.value), C = !1, w = fe(() => !0), T = () => w.value, E = () => !C && m.value && w.value, D = wi({
		query: r,
		items: i,
		stale: S,
		invalidSearch: _,
		isDisposed: () => C
	}), k = Di(n, i, E), A = Oi({
		adapter: t,
		api: n,
		query: r,
		items: i,
		facets: a,
		searchTerms: o,
		queue: s,
		total: c,
		page: l,
		size: u,
		visible: m,
		loading: d,
		polling: p,
		error: g,
		invalidSearch: _,
		renderedSignature: y,
		signature: x,
		stale: S,
		canRead: E,
		documentVisible: T,
		planDetails: k,
		facetCache: Ci()
	}), M = ki({
		adapter: t,
		query: r,
		page: l,
		size: u,
		pages: b,
		draftSearch: v,
		error: g,
		invalidSearch: _,
		clearSelection: D.clearSelection,
		clearInvalidQuery: A.clearInvalidQuery,
		requestRefresh: A.requestRefresh,
		isDisposed: () => C
	});
	function N(e) {
		C || A.setVisible(e);
	}
	return f(w, () => A.visibilityChanged(), { flush: "sync" }), e(() => {
		C = !0, A.invalidate(), M.disposeSearch(), k.disposeDetails();
	}), {
		query: I(r),
		items: I(i),
		facets: I(a),
		searchTerms: I(o),
		queue: I(s),
		total: I(c),
		page: I(l),
		size: I(u),
		pages: b,
		selected: I(D.selected),
		selectedEmails: I(D.selectedEmails),
		loading: I(d),
		polling: I(p),
		visible: I(m),
		error: I(g),
		invalidSearch: I(_),
		draftSearch: I(v),
		renderedSignature: I(y),
		signature: x,
		stale: S,
		pageSelected: D.pageSelected,
		pageIndeterminate: D.pageIndeterminate,
		refresh: A.refresh,
		pollStatuses: A.pollStatuses,
		setVisible: N,
		setPage: M.setPage,
		setSize: M.setSize,
		setViewScope: M.setViewScope,
		commitQuery: M.commitQuery,
		updateQuery: M.updateQuery,
		updateFilters: M.updateFilters,
		resetFilters: M.resetFilters,
		setSearchDraft: M.setSearchDraft,
		compositionStart: M.compositionStart,
		compositionEnd: M.compositionEnd,
		submitSearch: M.submitSearch,
		clearSearch: M.clearSearch,
		removeSearchTerm: M.removeSearchTerm,
		toggle: D.toggle,
		togglePage: D.togglePage,
		clearSelection: D.clearSelection,
		removeAcknowledgedSelection: D.removeAcknowledgedSelection,
		getAccountSelectionSnapshot: D.getAccountSelectionSnapshot,
		getActionContext: D.getActionContext,
		getRowSnapshot: D.getRowSnapshot,
		openPlanDetailsConsumer: k.openPlanDetailsConsumer,
		loadPlanDetails: k.loadPlanDetails
	};
}
// src/features/accounts/useAccountTooltip.ts
var ji = ".accounts-table-v2 .col-plan [data-accounts-tooltip], .accounts-table-v2 .col-quota [data-accounts-tooltip], .accounts-table-v2 .col-trial [data-accounts-tooltip]";
function Mi(e) {
	return JSON.parse(JSON.stringify(e));
}
function Ni(e, t) {
	let n = e && typeof e == "object" ? e : null, r = n?.item && typeof n.item == "object" && !Array.isArray(n.item) ? n.item : null;
	if (!n || String(n.accountId) !== String(t) || !r || r.id != null && String(r.id) !== String(t)) throw Error("账号详情响应不匹配");
	return JSON.parse(JSON.stringify(r));
}
function Pi(t) {
	let n = De(), r = null, i = null, a = null, o, s = null, c = 0;
	function l() {
		clearTimeout(o);
		let e = s;
		s = null, c += 1, n.cancel(), e?.lease?.release(), r && (r.classList.remove("show"), r.hidden = !0), i && (a == null ? i.removeAttribute("aria-describedby") : i.setAttribute("aria-describedby", a)), i = null, a = null;
	}
	function u() {
		let e = i, t = r?.contains(document.activeElement);
		l(), t && e?.isConnected && e.focus?.({ preventScroll: !0 });
	}
	function d() {
		i && !i.isConnected && l();
	}
	function f(e) {
		return d(), !!(e && s === e && e.generation === c && i === e.target && e.target.isConnected);
	}
	function p() {
		clearTimeout(o), o = setTimeout(() => {
			r?.matches(":hover") || r?.contains(document.activeElement) || l();
		}, 150);
	}
	function m(e) {
		let r = e.closest(".col-trial"), i = e.closest("tr")?.querySelector("[data-account-id]")?.dataset?.accountId;
		if (!r || !i) return;
		let a = t.getRowSnapshot(i);
		if (!a) return;
		let o = n.start(), l = {
			target: e,
			message: e.dataset.accountsTooltip || "",
			lease: null,
			generation: ++c
		};
		s = l;
		let u = [...r.querySelectorAll("[data-accounts-tooltip]")].indexOf(e);
		(async () => {
			try {
				l.lease = t.openPlanDetailsConsumer(i);
				let n = await l.lease.loadPlanDetails(i, l.lease.openGeneration);
				if (!o.isCurrent() || !f(l)) return;
				let r = mt({
					...Mi(a),
					...Ni(n, i)
				}).tags[u];
				if (!r) return;
				l.message = r.tooltip, h(e);
			} catch {}
		})();
	}
	function h(e) {
		let t = i === e, n = t && s?.target === e ? s.message : e.dataset?.accountsTooltip || "";
		if (!n || !e.isConnected || !e.getClientRects().length) return;
		clearTimeout(o), t || l(), r || (r = document.createElement("div"), r.className = "accounts-hover-tooltip", r.id = "accountsHoverTooltip", r.setAttribute("role", "tooltip"), r.addEventListener("mouseenter", () => clearTimeout(o)), r.addEventListener("mouseleave", p), r.addEventListener("focusout", p), document.body.appendChild(r)), i = e, t || (a = e.getAttribute("aria-describedby")), e.setAttribute("aria-describedby", [a, r.id].filter(Boolean).join(" ")), r.classList.remove("is-task-step"), r.classList.toggle("is-promotion", !!e.closest(".col-trial")), r.tabIndex = e.closest(".col-trial") ? 0 : -1, r.textContent = n, r.hidden = !1, r.style.left = "0px", r.style.top = "0px", r.classList.add("show");
		let c = e.getBoundingClientRect(), u = r.getBoundingClientRect(), d = Math.max(8, Math.min(c.left, window.innerWidth - u.width - 8)), f = c.bottom + 6;
		f + u.height > window.innerHeight - 8 && c.top - u.height - 6 >= 8 && (f = c.top - u.height - 6), r.style.left = `${d}px`, r.style.top = `${Math.max(8, Math.min(f, window.innerHeight - u.height - 8))}px`, t || m(e);
	}
	let g = (e) => e instanceof Element ? e.closest(ji) : null, _ = (e) => {
		let t = g(e.target);
		!t || e.relatedTarget instanceof Node && t.contains(e.relatedTarget) || h(t);
	}, v = (e) => {
		let t = g(e.target);
		!t || e.relatedTarget instanceof Node && t.contains(e.relatedTarget) || i && i !== t || p();
	}, y = (e) => {
		let t = g(e.target);
		t && h(t);
	}, b = (e) => {
		let t = g(e.target);
		!t || e.relatedTarget instanceof Node && t.contains(e.relatedTarget) || i && i !== t || p();
	}, x = (e) => {
		if (e.target instanceof Node && r?.contains(e.target)) return;
		let t = i;
		if (t?.closest(".col-trial") && document.activeElement === t) {
			let e = t.getBoundingClientRect();
			if (e.right > 0 && e.left < window.innerWidth && e.bottom > 0 && e.top < window.innerHeight) {
				h(t);
				return;
			}
		}
		l();
	}, S = (e) => {
		let t = g(e.target);
		t?.closest(".col-trial") ? h(t) : e.target instanceof Node && r?.contains(e.target) || l();
	}, C = (e) => {
		i?.closest(".col-trial") && (e.key === "ArrowDown" && document.activeElement === i ? (e.preventDefault(), r?.focus({ preventScroll: !0 })) : e.key === "Escape" && (e.preventDefault(), e.stopImmediatePropagation(), r?.contains(document.activeElement) && i.focus({ preventScroll: !0 }), l()));
	};
	return typeof document < "u" && (document.addEventListener("mouseover", _), document.addEventListener("mouseout", v), document.addEventListener("focusin", y), document.addEventListener("focus", y, !0), document.addEventListener("focusout", b), document.addEventListener("click", S, !0), document.addEventListener("keydown", C, !0), window.addEventListener("scroll", x, !0), window.addEventListener("resize", l)), e(() => {
		l(), r?.remove(), r = null, typeof document < "u" && (document.removeEventListener("mouseover", _), document.removeEventListener("mouseout", v), document.removeEventListener("focusin", y), document.removeEventListener("focus", y, !0), document.removeEventListener("focusout", b), document.removeEventListener("click", S, !0), document.removeEventListener("keydown", C, !0), window.removeEventListener("scroll", x, !0), window.removeEventListener("resize", l));
	}), {
		sync: d,
		close: u,
		hide: l
	};
}
// src/features/accounts/AccountsList.vue?vue&type=script&setup=true&lang.ts
var Fi = {
	class: "ac-root",
	"aria-label": "账号列表"
}, Ii = {
	key: 0,
	id: "accountAdvancedSearchErrorV2",
	class: "ac-feedback",
	role: "alert"
}, Li = {
	key: 1,
	class: "ac-feedback",
	role: "alert"
}, Ri = /* @__PURE__ */ n({
	__name: "AccountsList",
	props: {
		adapter: {},
		api: {},
		presentation: {},
		callbacks: {}
	},
	setup(e, { expose: n }) {
		let r = e, o = Ai(r.adapter, r.api), { query: s, items: c, facets: l, searchTerms: m, total: h, page: g, size: _, pages: v, selected: y, loading: b, error: x, visible: w, invalidSearch: E, draftSearch: D, stale: k, pageSelected: A, pageIndeterminate: M } = o, F = j(), I = j(), z = j(null), te = fe(() => !0), ne = Pi({
			getRowSnapshot: o.getRowSnapshot,
			openPlanDetailsConsumer: o.openPlanDetailsConsumer
		}), re = P(/* @__PURE__ */ new Set()), ae = (e, t) => JSON.stringify([t, e]), oe = (e, t) => re.has(ae(e, t)), se = ie.find((e) => e.key === "email_status"), ce = O(() => [...le(s.value, r.presentation.facetLabel, l.value), ...m.value.map((e, t) => ({
			key: `search:${t}`,
			label: `${e.label}：${e.display_value}`,
			title: `高级搜索 · 同时满足：${e.label}：${e.display_value}`,
			removeLabel: `移除${e.label}：${e.display_value}`
		}))]);
		function ue(e, t) {
			e === "plan" ? o.updateQuery({ plan: [...t] }) : e === "date_from" || e === "date_to" ? o.updateQuery({ [e]: String(t) }) : e === "id" || e === "email" ? o.updateFilters({ [e]: String(t) }, 250) : o.updateFilters({ [e]: [...t] });
		}
		function de(e) {
			if (e.startsWith("search:")) {
				let t = m.value[Number(e.slice(7))];
				t && o.removeSearchTerm({ ...t }), I.value?.focusSearch();
				return;
			}
			if (e === "date") {
				o.updateQuery({
					date_from: "",
					date_to: ""
				});
				return;
			}
			let t = ie.find((t) => t.key === e);
			t && ue(t.key, t.kind === "text" ? "" : []);
		}
		function me(e) {
			r.callbacks.notify?.(e instanceof Error ? e.message : "账号操作暂不可用");
		}
		async function he(e, t, n) {
			if (k.value || !w.value || !te.value) return;
			let i = ae(e, t);
			if (!re.has(i)) {
				re.add(i);
				try {
					let i = o.getActionContext({
						ids: [t],
						requireEmails: e.startsWith("account-email-invalid:")
					});
					await r.callbacks.invoke(e, i, n);
				} catch (e) {
					me(e);
				} finally {
					re.delete(i);
				}
			}
		}
		function ge(e, t) {
			if (k.value || !w.value || !te.value) return;
			let n = o.getRowSnapshot(e);
			if (!n) {
				me(/* @__PURE__ */ Error("账号详情暂不可用，请先刷新列表"));
				return;
			}
			let i;
			try {
				i = o.openPlanDetailsConsumer(e), r.callbacks.openDetail(e, n, i, t);
			} catch (e) {
				i?.release(), me(e);
			}
		}
		function _e(e) {
			e || (z.value = null, ne.close(), r.callbacks.closeConsumers?.(!1)), o.setVisible(e);
		}
		function ve(e) {
			z.value = null, o.setViewScope(e);
		}
		function ye() {
			o.clearSearch(), I.value?.focusSearch();
		}
		function be() {
			F.value?.resetColumns();
		}
		async function xe() {
			return await o.refresh(), !x.value;
		}
		return f([
			o.selected,
			o.selectedEmails,
			h,
			g,
			_,
			s,
			b,
			w
		], () => r.callbacks.onStateChange?.(Object.freeze({
			selectedIds: Object.freeze([...y.value]),
			selectedEmails: Object.freeze({ ...o.selectedEmails.value }),
			total: h.value,
			page: g.value,
			size: _.value,
			archived: s.value.archived,
			loading: b.value,
			visible: w.value
		})), {
			immediate: !0,
			flush: "post"
		}), f([c, k], () => {
			t(() => ne.sync());
		}, { flush: "post" }), f(te, (e) => {
			e || (z.value = null, ne.close(), r.callbacks.closeConsumers?.());
		}, { flush: "sync" }), T(() => {
			ne.close(), r.callbacks.closeConsumers?.();
		}), n({
			refresh: o.refresh,
			refreshForImport: xe,
			pollStatuses: o.pollStatuses,
			setVisible: _e,
			setViewScope: ve,
			openDetail: ge,
			setPage: o.setPage,
			updateQuery: o.updateQuery,
			updateFilters: o.updateFilters,
			getAccountSelectionSnapshot: o.getAccountSelectionSnapshot,
			getActionContext: o.getActionContext,
			getRowSnapshot: o.getRowSnapshot,
			openPlanDetailsConsumer: o.openPlanDetailsConsumer,
			removeAcknowledgedSelection: o.removeAcknowledgedSelection,
			clearSelection: o.clearSelection
		}), (t, n) => N((i(), R("section", Fi, [
			u(t.$slots, "banner"),
			d(yn, {
				ref_key: "toolbar",
				ref: I,
				chips: ce.value,
				query: L(s),
				facets: L(l),
				"facet-label": e.presentation.facetLabel,
				"document-visible": L(te),
				"open-filter": z.value,
				loading: L(b),
				"draft-search": L(D),
				"invalid-search": L(E),
				"email-status": L(se),
				"onUpdate:openFilter": n[0] ||= (e) => z.value = e,
				onChangeFilter: ue,
				onClearFilter: de,
				onResetFilters: L(o).resetFilters,
				onResetColumns: be,
				onRefresh: L(o).refresh,
				onSubmitSearch: L(o).submitSearch,
				onClearSearch: ye,
				onSearchDraft: L(o).setSearchDraft,
				onCompositionStart: L(o).compositionStart,
				onCompositionEnd: L(o).compositionEnd
			}, {
				actions: a(() => [u(t.$slots, "actions")]),
				_: 3
			}, 8, [
				"chips",
				"query",
				"facets",
				"facet-label",
				"document-visible",
				"open-filter",
				"loading",
				"draft-search",
				"invalid-search",
				"email-status",
				"onResetFilters",
				"onRefresh",
				"onSubmitSearch",
				"onSearchDraft",
				"onCompositionStart",
				"onCompositionEnd"
			]),
			u(t.$slots, "feedback"),
			L(E) ? (i(), R("p", Ii, C(L(x)), 1)) : L(x) && L(c).length ? (i(), R("div", Li, [S("span", null, C(L(x)), 1), S("button", {
				type: "button",
				class: "ac-link",
				onClick: n[1] ||= (...e) => L(o).refresh && L(o).refresh(...e)
			}, "重试")])) : p("", !0),
			d(hi, {
				ref_key: "table",
				ref: F,
				items: L(c),
				selected: L(y),
				query: L(s),
				facets: L(l),
				presentation: e.presentation,
				"is-row-action-pending": oe,
				loading: L(b),
				error: L(x),
				"invalid-search": L(E),
				stale: L(k),
				visible: L(w) && L(te),
				"page-selected": L(A),
				"page-indeterminate": L(M),
				"open-filter": z.value,
				"onUpdate:openFilter": n[2] ||= (e) => z.value = e,
				onFilter: ue,
				onClearFilter: de,
				onSelect: L(o).toggle,
				onSelectPage: L(o).togglePage,
				onAction: he,
				onDetail: ge,
				onRetry: L(o).refresh
			}, null, 8, [
				"items",
				"selected",
				"query",
				"facets",
				"presentation",
				"loading",
				"error",
				"invalid-search",
				"stale",
				"visible",
				"page-selected",
				"page-indeterminate",
				"open-filter",
				"onSelect",
				"onSelectPage",
				"onRetry"
			]),
			d(pe, {
				compact: "",
				page: L(g),
				size: L(_),
				pages: L(v),
				total: L(h),
				busy: L(b),
				"page-sizes": [
					10,
					20,
					30,
					50,
					100
				],
				label: "账号列表分页",
				"onUpdate:page": L(o).setPage,
				"onUpdate:size": L(o).setSize
			}, null, 8, [
				"page",
				"size",
				"pages",
				"total",
				"busy",
				"onUpdate:page",
				"onUpdate:size"
			])
		], 512)), [[ee, L(w)]]);
	}
});
// src/features/accounts/useAccountDetail.ts
function zi(e) {
	return JSON.parse(JSON.stringify(e));
}
function Bi(e, t) {
	if (!e || typeof e != "object" || !("accountId" in e) || String(e.accountId) !== t || !("item" in e) || !e.item || typeof e.item != "object" || Array.isArray(e.item) || "id" in e.item && e.item.id != null && String(e.item.id) !== t) throw Error("账号详情响应不匹配");
	return zi(e.item);
}
function Vi(e, t) {
	let n = h(null), r = h(0), i = O(() => n.value !== null), a = O(() => n.value ? String(n.value.id) : ""), o = null, s = (e) => o === e && r.value === e.generation;
	function c(e) {
		n.value = { ...e.account };
	}
	async function l(n) {
		try {
			let e = await n.lease.loadPlanDetails(n.id, n.lease.openGeneration);
			if (!s(n)) return;
			Object.assign(n.account, Bi(e, n.id)), c(n);
		} catch (e) {
			let r = e && typeof e == "object" && "name" in e && e.name === "AbortError";
			s(n) && !r && t.notify("优惠详情加载失败，请重新打开详情重试");
			return;
		}
		let r = "", i = "";
		try {
			let t = await e.roxyProfile(n.id, n.roxyAbort.signal);
			r = String(t.profile_id || "").trim(), i = String(t.window_name || "").trim();
		} catch {}
		s(n) && (n.account.roxy_profile_id = r, n.account.roxy_profile_name = i, c(n));
	}
	function u(e = !0) {
		let i = o;
		if (!i) return;
		o = null;
		let a = ++r.value;
		n.value = null, i.roxyAbort.abort(), i.lease.release(), t.closed?.(e, i.trigger, a);
	}
	function d(e, n, i, a) {
		if (!/^[1-9]\d*$/.test(e) || !n || String(n.id) !== e || !i || typeof i.loadPlanDetails != "function" || typeof i.release != "function") return i?.release?.(), t.notify("账号详情暂不可用，请先刷新列表"), !1;
		let s = zi(n);
		u(!1);
		let d = {
			id: e,
			generation: ++r.value,
			trigger: a,
			lease: i,
			roxyAbort: new AbortController(),
			account: {
				...s,
				roxy_profile_id: "",
				roxy_profile_name: ""
			}
		};
		return o = d, c(d), t.opened?.(d.generation), l(d), !0;
	}
	return {
		account: w(n),
		generation: w(r),
		isOpen: i,
		accountId: a,
		open: d,
		close: u
	};
}
// src/features/accounts/AccountDetailSections.vue?vue&type=script&setup=true&lang.ts
var Hi = { class: "account-detail-section-title" }, Ui = {
	key: 0,
	class: "account-detail-section-copy"
}, Wi = {
	key: 1,
	class: "account-detail-grid"
}, Gi = { class: "account-detail-label" }, Ki = { class: "account-detail-state-value" }, qi = { key: 0 }, Ji = { key: 0 }, Yi = ["data-account-id"], Xi = /* @__PURE__ */ n({
	__name: "AccountDetailSections",
	props: { sections: {} },
	setup(e) {
		return (t, n) => (i(!0), R(_, null, o(e.sections, (e) => (i(), R("div", {
			key: e.title,
			class: "account-detail-section"
		}, [
			S("div", Hi, C(e.title), 1),
			e.copy ? (i(), R("p", Ui, C(e.copy), 1)) : p("", !0),
			e.items.length ? (i(), R("div", Wi, [(i(!0), R(_, null, o(e.items, (e) => (i(), R("div", {
				key: e.label,
				class: "account-detail-state"
			}, [
				S("span", Gi, C(e.label), 1),
				S("div", Ki, [S("span", { class: b(["account-detail-dot", `account-detail-dot--${e.tone}`]) }, null, 2), S("strong", null, C(e.value), 1)]),
				e.detail ? (i(), R("small", qi, C(e.detail), 1)) : p("", !0)
			]))), 128))])) : p("", !0),
			(i(!0), R(_, null, o(e.notes || [], (e, t) => (i(), R("div", {
				key: t,
				class: "account-detail-note"
			}, [
				S("span", null, C(e.label), 1),
				e.text ? (i(), R("p", Ji, C(e.text), 1)) : p("", !0),
				e.copyImportId ? (i(), R("button", {
					key: 1,
					type: "button",
					class: "account-detail-copy",
					"data-account-id": e.copyImportId,
					"data-account-copy-secret": "manual_import_line"
				}, " 复制导入资料 ", 8, Yi)) : p("", !0),
				(i(!0), R(_, null, o(e.paragraphs || [], (e, t) => (i(), R("p", { key: t }, C(e), 1))), 128))
			]))), 128))
		]))), 128));
	}
}), Zi = ["aria-hidden"], Qi = ["data-account-id"], $i = { class: "account-detail-head" }, ea = { class: "account-detail-heading" }, ta = { class: "account-detail-email" }, na = { id: "accountDetailTitle" }, ra = { id: "accountDetailSubtitle" }, ia = /* @__PURE__ */ n({
	__name: "AccountDetail",
	props: {
		api: {},
		presentation: {},
		callbacks: {}
	},
	emits: ["copyImport"],
	setup(e, { expose: n, emit: r }) {
		let a = e, o = r, s = j(), l = j(), u = !1, f = null;
		function p() {
			let e = f;
			f = null, e?.isConnected && e.focus({ preventScroll: !0 });
		}
		let m = Vi(a.api, {
			notify: (e) => a.callbacks.notify(e),
			opened(e) {
				f = null, t(() => {
					!u && m.generation.value === e && m.isOpen.value && (a.callbacks.syncModalScrollLock(), l.value && (l.value.scrollTop = 0), s.value?.focus({ preventScroll: !0 }));
				});
			},
			closed(e, n, r) {
				f = e ? n : null, t(() => {
					u || m.generation.value !== r || m.isOpen.value || (a.callbacks.syncModalScrollLock(), p());
				});
			}
		}), { account: h, accountId: _, isOpen: v } = m, w = O(() => h.value ? h.value.email || `账号 #${h.value.id}` : "账号详情"), E = O(() => h.value ? `账号 #${h.value.id} · ${a.presentation.sourceLabel(h.value.email_source) || "未知来源"}` : ""), k = O(() => h.value ? a.presentation.buildSections(h.value) : []);
		function A(e, t, n, r) {
			let i = typeof document < "u" && document.activeElement instanceof HTMLElement ? document.activeElement : null;
			return m.open(e, t, n, r || i);
		}
		function M(e = !0) {
			m.close(e);
		}
		function N(e) {
			let t = Rn(e.target);
			v.value && t?.action === "account-copy-secret:manual_import_line" && o("copyImport", _.value, t.trigger);
		}
		function P(e) {
			let t = e.currentTarget.querySelector("button:not(:disabled)");
			e.shiftKey && document.activeElement === t ? (e.preventDefault(), l.value?.focus()) : !e.shiftKey && document.activeElement === l.value && (e.preventDefault(), t?.focus());
		}
		return T(() => {
			u = !0, m.close();
		}), c(() => {
			a.callbacks.syncModalScrollLock(), p();
		}), n({
			open: A,
			close: M
		}), (e, t) => (i(), x(y, { to: "#accountDetailHost" }, [S("div", {
			id: "accountDetailBackdrop",
			class: b(["account-detail-backdrop", { hidden: !L(v) }]),
			"aria-hidden": !L(v),
			onClick: t[2] ||= D((e) => M(), ["self"])
		}, [S("section", {
			id: "accountDetailDrawer",
			class: b(["account-detail-dialog", { hidden: !L(v) }]),
			"data-account-id": L(v) ? L(_) : void 0,
			role: "dialog",
			"aria-modal": "true",
			"aria-labelledby": "accountDetailTitle",
			onKeydown: [t[1] ||= g(D((e) => M(), ["stop", "prevent"]), ["esc"]), g(P, ["tab"])]
		}, [S("header", $i, [S("div", ea, [
			t[3] ||= S("div", { class: "data-panel-kicker" }, "账号详情", -1),
			S("div", ta, [S("h2", na, C(w.value), 1), d(qn, { email: L(h)?.email }, null, 8, ["email"])]),
			S("p", ra, C(E.value), 1)
		]), S("button", {
			id: "btnCloseAccountDetail",
			ref_key: "closeButton",
			ref: s,
			type: "button",
			class: "account-detail-close",
			"aria-label": "关闭账号详情",
			onClick: t[0] ||= (e) => M()
		}, " × ", 512)]), S("div", {
			id: "accountDetailBody",
			ref_key: "detailBody",
			ref: l,
			class: "account-detail-body",
			tabindex: "0",
			role: "region",
			"aria-label": "账号详细信息",
			onClick: N
		}, [d(Xi, { sections: k.value }, null, 8, ["sections"])], 512)], 42, Qi)], 10, Zi)]));
	}
}), aa = { class: "ac-live-log-dialog__header" }, oa = {
	id: "accountLiveLogTitle",
	class: "ac-live-log-dialog__title"
}, sa = /*#__PURE__*/ F(/* @__PURE__ */ n({
	__name: "AccountLiveLogDialog",
	props: {
		request: { type: Function },
		onDone: { type: Function }
	},
	setup(n, { expose: r }) {
		let a = n, o = j(), s = j(), c = j(!1), l = j(""), u = j("加载中…"), d = De(), f;
		Oe(o, () => c.value, () => !0);
		function p() {
			f !== void 0 && (clearInterval(f), f = void 0);
		}
		async function m() {
			let e = l.value;
			if (!c.value || !e) return;
			let n = d.start(), r = a.request ?? B;
			try {
				let i = await r(`/api/accounts/live-check-log?email=${encodeURIComponent(e)}`, { signal: n.signal });
				if (!n.isCurrent() || !c.value) return;
				let o = s.value, l = o ? o.scrollTop + o.clientHeight >= o.scrollHeight - 30 : !1;
				u.value = i.log || "(暂无日志，等待任务写入…)", await t(), l && s.value && (s.value.scrollTop = s.value.scrollHeight), i.running || (p(), await a.onDone?.());
			} catch {}
		}
		function h(e) {
			p(), d.cancel(), l.value = e, u.value = "加载中…", c.value = !0, m(), f = setInterval(() => void m(), 2e3);
		}
		function g() {
			p(), d.cancel(), c.value = !1, l.value = "";
		}
		return e(g), r({
			open: h,
			close: g
		}), (e, t) => (i(), R("dialog", {
			ref_key: "dialog",
			ref: o,
			class: "ac-live-log-dialog",
			"aria-modal": "true",
			"aria-labelledby": "accountLiveLogTitle",
			onCancel: D(g, ["prevent"]),
			onClose: g
		}, [S("header", aa, [S("h3", oa, [t[0] ||= z(" 查活实时日志：", -1), S("span", null, C(l.value), 1)]), S("button", {
			type: "button",
			class: "ui-button",
			onClick: g
		}, "关闭")]), S("pre", {
			ref_key: "logEl",
			ref: s,
			class: "log ac-live-log-dialog__body"
		}, C(u.value), 513)], 544));
	}
}), [["__scopeId", "data-v-082e233e"]]);
// src/features/accounts/taskNavigation.ts
function ca(e) {
	if (!e || typeof e != "object" || Array.isArray(e)) return null;
	let t = e, n = [t, ...[
		"started",
		"queued",
		"reused"
	].flatMap((e) => Array.isArray(t[e]) ? t[e] : [])];
	for (let e of n) {
		if (!e || typeof e != "object" || Array.isArray(e)) continue;
		let t = e, n = t.operation_task_id || t.task_id;
		if (n) return {
			taskId: ke(n),
			runId: Ae(t.operation_run_id || t.run_id)
		};
	}
	return null;
}
async function la(e, t) {
	let n = t.single ? ca(t.result) : null;
	n && e.openTask ? await e.openTask(n.taskId, n.runId) : await e.openTasks({
		filters: {
			type: t.type,
			target: t.single && t.target || ""
		},
		...n || {}
	});
}
// src/features/accounts/accountActionShared.ts
var K = (e, t) => Object.prototype.hasOwnProperty.call(e, t);
function q(e) {
	let t = e.indexOf(":");
	return t < 0 ? {
		name: e,
		value: "",
		hasValue: !1
	} : {
		name: e.slice(0, t),
		value: e.slice(t + 1),
		hasValue: !0
	};
}
function J(e, t = !0) {
	if (!e || typeof e != "object" || Array.isArray(e)) throw Error("服务端响应格式无效");
	let n = e;
	if (t && n.ok === !1) throw Error(typeof n.error == "string" ? n.error : "请求失败");
	return n;
}
function ua(e) {
	if (!Array.isArray(e?.accountIds)) throw Error("账号动作上下文不可用，请刷新后重试");
	return [...new Set(e.accountIds.map((e) => {
		if (typeof e != "string" || !/^[1-9]\d*$/.test(e) || !Number.isSafeInteger(Number(e))) throw Error("账号 ID 无效");
		return e;
	}))];
}
function Y(e) {
	return Array.isArray(e) ? Object.freeze(e.map(Y)) : e && typeof e == "object" ? Object.freeze(Object.fromEntries(Object.entries(e).map(([e, t]) => [e, Y(t)]))) : e;
}
function da(e) {
	return e instanceof Error ? e.message : "请求失败，请稍后重试。";
}
// src/features/accounts/useC2aReimport.ts
function fa(e) {
	if (!e || typeof e != "object" || Array.isArray(e)) throw Error("服务端响应格式无效");
	let t = e;
	if (t.ok === !1) throw Error(typeof t.error == "string" ? t.error : "请求失败");
	return t;
}
function pa(e) {
	return e && typeof e == "object" && (Object.values(e).forEach(pa), Object.freeze(e)), e;
}
function ma(e) {
	return pa(JSON.parse(JSON.stringify(e)));
}
var ha = (e) => e && typeof e == "object" && "message" in e ? String(e.message) : "请求失败";
function ga(e) {
	let t = /* @__PURE__ */ new Map();
	for (let n of [e.skipped, e.failed]) for (let e of Array.isArray(n) ? n : []) {
		let n = e && typeof e == "object" ? e : {}, r = String(n.reason || n.error || n.error_code || "服务端未返回原因，请重试");
		t.set(r, (t.get(r) || 0) + 1);
	}
	return t.size ? `；未入队原因：${[...t].slice(0, 3).map(([e, t]) => `${e}${t > 1 ? `（${t} 个）` : ""}`).join("；")}${t.size > 3 ? `；另有 ${t.size - 3} 类原因` : ""}` : "；未入队原因：服务端未返回原因，请重试";
}
function _a(t, n = {}) {
	let r = j(!1), i = j(!1), a = h([]), o = null, s = null, c = !1;
	function l(e, n = null) {
		if (c) return !1;
		if (r.value) return t.notify("C2A 同步确认窗口不可用，请刷新页面后重试"), !1;
		let l = e.accountIds.map((e) => {
			if (!/^[1-9]\d*$/.test(e) || !Number.isSafeInteger(Number(e))) throw Error("账号 ID 无效");
			return Number(e);
		});
		return l.length ? (o = ma(e), a.value = Object.freeze([...l]), s = n, i.value = !1, r.value = !0, !0) : (t.notify("请先选择账号"), !1);
	}
	function u(e = "cancel", t = !1) {
		if (!r.value || i.value && !t) return !1;
		let c = s;
		return r.value = !1, a.value = [], o = null, s = null, n.closed?.(c, e), !0;
	}
	async function d(e, n) {
		try {
			await e();
		} catch (e) {
			t.notify(n + ha(e));
		}
	}
	async function f() {
		if (c || !r.value || !o || !a.value.length || i.value) return;
		let e = [...a.value], n = o, l = s;
		i.value = !0;
		let f = t.beginBusy?.(l, "提交导入…"), p;
		try {
			p = fa(await t.request("/api/accounts/c2a/sync-bulk", {
				method: "POST",
				headers: { "Content-Type": "application/json" },
				body: JSON.stringify({ account_ids: e })
			}));
		} catch (e) {
			t.notify(`重新导入 C2A 失败：${ha(e)}。请检查后再次提交。`), i.value = !1, f?.(), t.selectionChanged?.(n);
			return;
		}
		let m = !1;
		try {
			let e = Number(p.skipped_count ?? (Array.isArray(p.skipped) ? p.skipped.length : 0)) + Number(p.failed_count ?? (Array.isArray(p.failed) ? p.failed.length : 0)), r = e ? ga(p) : "";
			p.accepted ? (m = Number(p.queued_count ?? (Array.isArray(p.queued) ? p.queued.length : 0)) > 0, t.notify(`C2A 重新导入已入队 ${p.queued_count ?? (Array.isArray(p.queued) ? p.queued.length : 0)} 个，未入队 ${e} 个，请在任务中心查看结果${r}`)) : (t.notify(e ? `C2A 已重新导入 ${p.updated_count || 0} 个，跳过/失败 ${e} 个${r}` : `C2A 已重新导入 ${p.updated_count || 0} 个`), await d(() => t.refreshAccounts(n), "C2A 请求已处理，页面更新失败: "));
		} catch (e) {
			t.notify("C2A 请求已处理，回执更新失败: " + ha(e));
		} finally {
			i.value = !1;
			try {
				f?.();
			} finally {
				c || u(m ? "submitted" : "cancel", !0);
			}
		}
		m && !c && await d(() => la({
			openTasks: t.openTasks,
			openTask: t.openTask
		}, {
			single: !1,
			type: "c2a_session_reimport",
			target: "",
			result: p
		}), "C2A 请求已处理，打开任务失败: ");
	}
	return e(() => {
		c = !0, u("cancel", !0);
	}), {
		isOpen: r,
		submitting: i,
		accountIds: a,
		open: l,
		close: u,
		submit: f
	};
}
// src/features/accounts/emailChangeSupport.ts
function va(e) {
	return Y(JSON.parse(JSON.stringify(e)));
}
function ya(e) {
	return e && typeof e == "object" && "message" in e ? String(e.message) : "请求失败，请稍后重试";
}
function ba(e) {
	return [...new Set((Array.isArray(e?.accountIds) ? e.accountIds : []).map(Number).filter((e) => Number.isSafeInteger(e) && e > 0).map(String))];
}
function xa(e, t) {
	if (t === "single") return !0;
	let n = [
		"started",
		"queued",
		"reused"
	].filter((t) => K(e, t)).map((t) => e[t]);
	if (n.length) return n.some((e) => Array.isArray(e) && e.length > 0);
	let r = [
		"started_count",
		"queued_count",
		"reused_count"
	].filter((t) => K(e, t)).map((t) => Number(e[t]));
	return r.length ? r.some((e) => Number.isFinite(e) && e > 0) : e.accepted !== !1;
}
function Sa(e) {
	for (let t of ["skipped", "failed"]) for (let n of Array.isArray(e[t]) ? e[t] : []) {
		if (!n || typeof n != "object" || Array.isArray(n)) continue;
		let e = n;
		if ([
			"reason",
			"error",
			"error_code"
		].some((t) => String(e[t] || "").trim())) return !0;
	}
	return !1;
}
function Ca(e, t) {
	if (t !== "bulk") return String(e.message || `邮箱换绑已入队 · 任务 #${e.task_id || "-"}`);
	let n = Number(e.started_count ?? (Array.isArray(e.started) ? e.started.length : 0)), r = Number(e.skipped_count ?? (Array.isArray(e.skipped) ? e.skipped.length : 0)) + Number(e.failed_count ?? (Array.isArray(e.failed) ? e.failed.length : 0)), i = r && Sa(e) ? ga(e) : "";
	return `批量换绑已入队 ${n} 个${r ? `，跳过 ${r} 个${i}` : ""}`;
}
// src/features/accounts/useAccountEmailChange.ts
function wa(t, n = {}) {
	let r = j(!1), i = j(0), a = j("single"), o = h(null), s = h(null), c = h([]), l = h([]), u = j(""), d = j("idle"), f = j(""), p = j(!1), m = O(() => d.value !== "ready" || !l.value.some((e) => e.enabled)), g = null, _ = !1, v = (e) => !_ && g === e && i.value === e.generation && r.value;
	function y({ restoreFocus: e = !0 } = {}) {
		let t = g;
		t && (g = null, ++i.value, t.controller.abort(), r.value = !1, o.value = null, s.value = null, c.value = [], l.value = [], u.value = "", d.value = "idle", f.value = "", p.value = !1, n.closed?.(e, t.trigger, i.value));
	}
	async function b(e, r) {
		try {
			let n = J(await t.request("/api/email-sources", { signal: e.controller.signal }));
			if (!v(e)) return;
			l.value = Y((Array.isArray(n.sources) ? n.sources : []).map((e) => {
				let t = J(e);
				return {
					value: String(t.value || ""),
					label: String(t.label || t.value || ""),
					enabled: !!t.enabled,
					reason: String(t.reason || "")
				};
			}));
			let i = l.value.filter((e) => e.enabled);
			u.value = (i.find((e) => e.value === r) || i[0])?.value || "", d.value = "ready", f.value = i.length ? "" : "没有已配置且可用的新邮箱来源";
		} catch (t) {
			if (!v(e)) return;
			d.value = "failed", l.value = [], u.value = "", f.value = `邮箱来源读取失败：${ya(t)}`;
		}
		v(e) && n.sourcesReady?.(e.generation);
	}
	function x(e, t, m, h, v) {
		if (_) return !1;
		let x = va({
			...h,
			accountIds: t
		});
		y({ restoreFocus: !1 });
		let S = {
			generation: ++i.value,
			mode: e,
			account: m,
			accountIds: Y([...t]),
			context: x,
			trigger: v,
			controller: new AbortController(),
			submitting: !1
		};
		return g = S, a.value = e, o.value = m, c.value = S.accountIds, s.value = x, r.value = !0, d.value = "loading", u.value = "", f.value = "", l.value = [], p.value = !1, n.opened?.(S.generation), b(S, String(m?.email_source || "").trim().toLowerCase()), !0;
	}
	function S(e, n, r = null) {
		let i = Number(e), a = String(i), o = n?.rowHints?.find((e) => String(e.id) === a);
		return !Number.isSafeInteger(i) || i <= 0 || !ba(n).includes(a) || !o ? (t.notify("账号详情暂不可用，请先刷新列表"), !1) : x("single", [a], Y({
			id: i,
			email: String(o.email || ""),
			email_source: String(o.email_source || "")
		}), n, r);
	}
	function C(e, n = null) {
		let r = ba(e);
		return r.length ? r.length > 500 ? (t.notify("单次最多换绑 500 个账号"), !1) : x("bulk", r, null, e, n) : (t.notify("请先选择账号"), !1);
	}
	function w(e, n) {
		try {
			Promise.resolve(e()).catch((e) => t.notify(n + ya(e)));
		} catch (e) {
			t.notify(n + ya(e));
		}
	}
	async function T() {
		let e = g;
		if (!e || !v(e) || e.submitting) return;
		let n = u.value;
		if (d.value !== "ready" || !n || !l.value.some((e) => e.value === n && e.enabled)) {
			f.value = "请选择新邮箱来源";
			return;
		}
		f.value = "", p.value = !0, e.submitting = !0;
		let r;
		try {
			r = J(await t.request(e.mode === "bulk" ? "/api/accounts/email-change-bulk" : `/api/accounts/${e.account.id}/email-change`, {
				method: "POST",
				headers: { "Content-Type": "application/json" },
				body: JSON.stringify(e.mode === "bulk" ? {
					account_ids: e.accountIds.map(Number),
					email_source: n
				} : { email_source: n })
			}));
		} catch (e) {
			t.notify("换绑邮箱失败: " + ya(e));
			return;
		} finally {
			e.submitting = !1, v(e) && (p.value = !1);
		}
		let i = v(e);
		t.notify(Ca(r, e.mode)), i && y({ restoreFocus: !1 }), w(() => t.refreshAccounts(e.context), "换绑已受理，刷新账号失败："), i && !_ && !g && xa(r, e.mode) && w(() => la({
			openTasks: t.openTasks,
			openTask: t.openTask
		}, {
			single: e.mode === "single",
			type: "email_change",
			target: e.mode === "single" ? e.account.email || String(e.account.id) : "",
			result: r
		}), "换绑已受理，打开任务失败：");
	}
	return e(() => {
		_ = !0, y();
	}), {
		isOpen: r,
		generation: i,
		mode: a,
		account: o,
		context: s,
		accountIds: c,
		sources: l,
		source: u,
		sourceStatus: d,
		sourceDisabled: m,
		error: f,
		submitting: p,
		openSingle: S,
		openBulk: C,
		close: y,
		submit: T
	};
}
// src/features/accounts/EmailChange.vue?vue&type=script&setup=true&lang.ts
var Ta = [
	"aria-hidden",
	"data-account-id",
	"data-account-ids"
], Ea = {
	class: "email-change-dialog",
	role: "document"
}, Da = { class: "email-change-head" }, Oa = { id: "emailChangeTitle" }, ka = { id: "emailChangeAccountLabel" }, Aa = {
	class: "email-change-field",
	for: "emailChangeSource"
}, ja = ["disabled"], Ma = { value: "" }, Na = [
	"value",
	"disabled",
	"title",
	"data-reason"
], Pa = ["hidden"], Fa = { class: "email-change-foot" }, Ia = ["disabled"], La = /* @__PURE__ */ n({
	__name: "EmailChange",
	props: { deps: {} },
	setup(e, { expose: n }) {
		let r = e, a = j(), s = j(), u = j(), d = !1, f = null;
		function p() {
			let e = f;
			f = null, e?.isConnected && e.focus({ preventScroll: !0 });
		}
		let h = wa(r.deps, {
			opened(e) {
				f = null, t(() => {
					!d && h.generation.value === e && h.isOpen.value && (s.value?.setCustomValidity(""), r.deps.syncModalScrollLock(), u.value?.focus({ preventScroll: !0 }));
				});
			},
			sourcesReady(e) {
				t(() => {
					!d && h.generation.value === e && h.isOpen.value && s.value?.focus({ preventScroll: !0 });
				});
			},
			closed(e, n, i) {
				f = e ? n : null, t(() => {
					d || h.generation.value !== i || h.isOpen.value || (r.deps.syncModalScrollLock(), p());
				});
			}
		}), { isOpen: g, account: v, accountIds: w, mode: E, sources: k, source: A, sourceStatus: M, sourceDisabled: P, error: ee, submitting: F } = h, I = O(() => g.value && E.value === "bulk" ? "批量换绑邮箱" : "换绑邮箱"), z = O(() => g.value ? E.value === "bulk" ? `已选 ${w.value.length} 个账号 · 将按账号分别领取新邮箱` : `账号 #${v.value?.id} · 当前邮箱 ${v.value?.email || "-"}` : ""), te = O(() => M.value === "loading" ? "正在读取邮箱来源…" : M.value === "failed" ? "邮箱来源读取失败" : M.value === "ready" ? "请选择邮箱来源" : "打开弹窗后读取可用来源");
		function ne(e) {
			return e || (document.activeElement instanceof HTMLElement ? document.activeElement : null);
		}
		function re(e, t, n = null) {
			return h.openSingle(e, t, ne(n));
		}
		function ie(e, t = null) {
			return h.openBulk(e, ne(t));
		}
		function ae(e = {}) {
			h.close(e);
		}
		async function oe() {
			s.value?.setCustomValidity(""), !s.value?.checkValidity() || !A.value || P.value ? (s.value?.setCustomValidity("请选择新邮箱来源"), h.error.value = "请选择新邮箱来源", s.value?.reportValidity(), s.value?.focus()) : await h.submit();
		}
		function se(e) {
			if (!g.value) return;
			if (e.key === "Escape") {
				e.preventDefault(), ae();
				return;
			}
			if (e.key !== "Tab") return;
			let t = Array.from(a.value?.querySelectorAll("button, select, [href], [tabindex]:not([tabindex=\"-1\"])") || []).filter((e) => !("disabled" in e && e.disabled) && !e.hidden), n = t[0], r = t.at(-1);
			e.shiftKey && document.activeElement === n ? (e.preventDefault(), r?.focus()) : !e.shiftKey && document.activeElement === r && (e.preventDefault(), n?.focus());
		}
		return document.addEventListener("keydown", se), T(() => {
			d = !0, document.removeEventListener("keydown", se), h.close();
		}), c(() => {
			r.deps.syncModalScrollLock(), p();
		}), n({
			openSingle: re,
			openBulk: ie,
			close: ae
		}), (e, t) => (i(), x(y, { to: "#accountEmailChangeHost" }, [S("div", {
			ref_key: "modal",
			ref: a,
			id: "emailChangeModal",
			class: b(["email-change-modal", { hidden: !L(g) }]),
			role: "dialog",
			"aria-modal": "true",
			"aria-hidden": !L(g),
			"aria-labelledby": "emailChangeTitle",
			"aria-describedby": "emailChangeNote",
			"data-account-id": L(g) && L(E) === "single" ? String(L(v)?.id) : "",
			"data-account-ids": L(g) && L(E) === "bulk" ? JSON.stringify(L(w).map(Number)) : "",
			onClick: t[3] ||= D((e) => ae(), ["self"])
		}, [S("div", Ea, [S("div", Da, [S("div", null, [
			t[4] ||= S("div", { class: "data-panel-kicker" }, "PROTOCOL OPERATION", -1),
			S("h2", Oa, C(I.value), 1),
			S("p", ka, C(z.value), 1)
		]), S("button", {
			ref_key: "closeButton",
			ref: u,
			id: "btnCloseEmailChange",
			type: "button",
			class: "account-detail-close",
			"aria-label": "关闭换绑邮箱",
			onClick: t[0] ||= (e) => ae()
		}, " × ", 512)]), S("form", {
			id: "emailChangeForm",
			class: "email-change-form",
			novalidate: "",
			onSubmit: D(oe, ["prevent"])
		}, [
			S("label", Aa, [
				t[5] ||= S("span", null, "新邮箱来源", -1),
				N(S("select", {
					ref_key: "select",
					ref: s,
					id: "emailChangeSource",
					"onUpdate:modelValue": t[1] ||= (e) => l(A) ? A.value = e : null,
					name: "email_source",
					required: "",
					disabled: L(P),
					"aria-describedby": "emailChangeSourceHelp emailChangeSourceError"
				}, [S("option", Ma, C(te.value), 1), (i(!0), R(_, null, o(L(k), (e, t) => (i(), R("option", {
					key: `${e.value}:${t}`,
					value: e.value,
					disabled: !e.enabled,
					title: e.reason,
					"data-reason": e.reason
				}, C(e.label) + C(e.enabled ? "" : "（不可用）"), 9, Na))), 128))], 8, ja), [[m, L(A)]]),
				t[6] ||= S("small", { id: "emailChangeSourceHelp" }, "系统会从所选邮箱池自动领取新地址，并读取新邮箱验证码。", -1),
				S("small", {
					id: "emailChangeSourceError",
					class: "email-change-error",
					role: "alert",
					hidden: !L(ee)
				}, C(L(ee)), 9, Pa)
			]),
			t[7] ||= S("div", {
				id: "emailChangeNote",
				class: "email-change-note"
			}, " 换绑、Recent Login 和验证码校验全部走协议任务，不会启动浏览器。成功写回后会自动创建一次协议查活任务刷新 AT。 ", -1),
			S("div", Fa, [S("button", {
				id: "btnCancelEmailChange",
				type: "button",
				class: "jobs-tb-btn",
				onClick: t[2] ||= (e) => ae()
			}, "取消"), S("button", {
				id: "btnSubmitEmailChange",
				type: "submit",
				class: "jobs-tb-btn jobs-tb-btn--primary",
				disabled: L(F)
			}, C(L(F) ? "提交中…" : "开始换绑"), 9, Ia)])
		], 32)])], 10, Ta)]));
	}
}), Ra = { class: "c2a-reimport-confirm-head" }, za = ["disabled"], Ba = { class: "c2a-reimport-confirm-body" }, Va = { class: "c2a-reimport-confirm-scope" }, Ha = { id: "c2aReimportConfirmCountV2" }, Ua = ["hidden"], Wa = { class: "c2a-reimport-confirm-foot" }, Ga = ["disabled"], Ka = ["disabled"], qa = /* @__PURE__ */ n({
	__name: "C2aReimport",
	props: { deps: {} },
	setup(e, { expose: n }) {
		let r = e, a = j(), o = !1, s = 0, c = 0, l;
		function u(e, t) {
			!o && e?.isConnected && typeof e.focus == "function" && (e.focus({ preventScroll: !0 }), l = requestAnimationFrame(() => {
				if (l = void 0, o || c !== t || d.isOpen.value) return;
				let n = e.closest("#accountsMoreActionsV2"), r = n?.open === !1 ? n.querySelector("summary") : e;
				r?.isConnected && r.focus({ preventScroll: !0 });
			}));
		}
		let d = _a({
			...r.deps,
			beginBusy: (e, t) => {
				if (r.deps.beginBusy) return r.deps.beginBusy(e, t);
				let n = e instanceof HTMLButtonElement ? e : null, i = n?.textContent || "";
				return n && (n.disabled = !0, n.textContent = t), () => {
					n && (n.textContent = i, n.disabled = !1);
				};
			}
		}, { closed: (e, t) => {
			a.value?.open && (++s, a.value.close(t)), t !== "submitted" && u(e, c);
		} }), { isOpen: f, submitting: p, accountIds: m } = d;
		function h(e, n = null) {
			return !a.value || typeof a.value.showModal != "function" ? (r.deps.notify("C2A 同步确认窗口不可用，请刷新页面后重试"), !1) : d.open(e, n) ? (++c, l !== void 0 && (cancelAnimationFrame(l), l = void 0), t(() => {
				!o && f.value && !a.value?.open && a.value?.showModal();
			}), !0) : !1;
		}
		function g(e = "cancel", t = {}) {
			return d.close(e, t.force);
		}
		function _() {
			s ? --s : a.value?.open || d.close(a.value?.returnValue || "cancel", !0);
		}
		function v(e) {
			p.value && e.preventDefault();
		}
		return T(() => {
			o = !0, ++c, l !== void 0 && cancelAnimationFrame(l), d.close("cancel", !0);
		}), n({
			open: h,
			close: g,
			isSubmitting: p
		}), (e, t) => (i(), x(y, { to: "#accountC2aConfirmHost" }, [S("dialog", {
			ref_key: "dialog",
			ref: a,
			onClose: _,
			onCancel: v,
			id: "c2aReimportConfirmModal",
			"aria-labelledby": "c2aReimportConfirmTitle",
			"aria-describedby": "c2aReimportConfirmDescription"
		}, [
			S("div", Ra, [t[3] ||= S("div", null, [
				S("p", { class: "c2a-reimport-confirm-kicker" }, "本地 AT · 远端账号同步"),
				S("h3", { id: "c2aReimportConfirmTitle" }, "批量同步到 C2A"),
				S("p", { id: "c2aReimportConfirmDescription" }, "查到唯一的同邮箱 C2A 账号时覆盖 AT；未找到时新建账号。")
			], -1), S("button", {
				type: "button",
				class: "c2a-reimport-confirm-close",
				id: "btnCloseC2aReimportV2",
				disabled: L(p),
				onClick: t[0] ||= (e) => g(),
				"aria-label": "关闭 C2A 同步确认窗口"
			}, " × ", 8, za)]),
			S("div", Ba, [
				S("p", Va, [
					t[4] ||= z(" 将为 ", -1),
					S("strong", Ha, C(L(m).length), 1),
					t[5] ||= z(" 个已选账号创建同步任务。 ", -1)
				]),
				t[6] ||= S("section", {
					class: "c2a-reimport-confirm-note",
					"aria-labelledby": "c2aReimportConfirmScopeTitle"
				}, [S("h4", { id: "c2aReimportConfirmScopeTitle" }, "更新范围"), S("ul", null, [S("li", null, "任务执行时读取本地保存的当前 AT；不会刷新本地 AT，也不会重新登录。"), S("li", null, " 按完整邮箱匹配 C2A 账号：唯一匹配时覆盖 AT，未找到时新建；同邮箱存在多条账号时不执行覆盖。 ")])], -1),
				t[7] ||= S("section", {
					class: "c2a-reimport-confirm-note",
					"aria-labelledby": "c2aReimportConfirmSafetyTitle"
				}, [S("h4", { id: "c2aReimportConfirmSafetyTitle" }, "提交安全条件"), S("p", null, " 任务写入前会确认 C2A 的“自动移除异常账号”和“自动移除限流账号”都已关闭；无法确认或任一开关开启时，不会发送更新。执行期间请保持两个开关关闭。 ")], -1),
				t[8] ||= S("section", {
					class: "c2a-reimport-confirm-note c2a-reimport-confirm-note--warning",
					"aria-labelledby": "c2aReimportConfirmSideEffectTitle"
				}, [S("h4", { id: "c2aReimportConfirmSideEffectTitle" }, "C2A 端状态可能变化"), S("p", null, " 当前 C2A 通用更新接口会按自身规则清除凭据错误。AT 更新确认后，异常账号可能恢复正常；最终以 C2A 状态和任务回执为准。 ")], -1),
				S("p", {
					class: "c2a-reimport-confirm-status",
					id: "c2aReimportConfirmStatusV2",
					role: "status",
					"aria-live": "polite",
					"aria-atomic": "true",
					hidden: !L(p)
				}, C(L(p) ? "正在创建 C2A 同步任务…" : ""), 9, Ua)
			]),
			S("div", Wa, [S("button", {
				type: "button",
				class: "jobs-tb-btn",
				id: "btnCancelC2aReimportV2",
				disabled: L(p),
				onClick: t[1] ||= (e) => g()
			}, " 取消 ", 8, Ga), S("button", {
				type: "button",
				class: "jobs-tb-btn jobs-tb-btn--primary",
				id: "btnConfirmC2aReimportV2",
				disabled: L(p),
				onClick: t[2] ||= (...e) => L(d).submit && L(d).submit(...e)
			}, C(L(p) ? "正在提交…" : "提交并入队"), 9, Ka)])
		], 544)]));
	}
}), Ja = ["hidden"], Ya = [
	"data-registration-retry-result",
	"data-registration-retry-task-id",
	"data-registration-retry-run-id",
	"onClick",
	"textContent"
], Xa = /* @__PURE__ */ n({
	__name: "RegistrationRetryReceipt",
	props: { notify: { type: Function } },
	setup(e, { expose: t }) {
		let n = e, r = h(null), a = j(0), s = !1;
		function c(e) {
			return Array.isArray(e) ? Object.freeze(e.map(c)) : e && typeof e == "object" ? Object.freeze(Object.fromEntries(Object.entries(e).map(([e, t]) => [e, c(t)]))) : e;
		}
		let l = O(() => Array.isArray(r.value?.result.started) ? r.value.result.started : []), u = O(() => Array.isArray(r.value?.result.reused) ? r.value.result.reused : []), d = O(() => Array.isArray(r.value?.result.skipped) ? r.value.result.skipped : []), f = O(() => [...l.value, ...u.value]), m = (e) => e.operation_task_id || e.task_id, g = (e) => m(e) ? e.operation_run_id || e.run_id : void 0, v = (e) => m(e) || e.job_id;
		function b(e, t, n) {
			s || (r.value = {
				result: c(e),
				context: c(t),
				open: n
			}, ++a.value);
		}
		async function w(e = f.value) {
			if (s || !r.value) return;
			let t = r.value.open;
			try {
				await t(c(e));
			} catch (e) {
				s || n.notify?.("注册重跑请求已处理，打开任务失败: " + (e instanceof Error ? e.message : "请求失败"));
			}
		}
		return T(() => {
			s = !0, r.value = null;
		}), t({
			showResult: b,
			openTasks: w
		}), (e, t) => (i(), x(y, { to: "#accountRegistrationReceiptHost" }, [S("div", {
			id: "accountRegistrationRetryResultV2",
			class: "column-filter-summary account-search-summary",
			hidden: !f.value.length && !d.value.length
		}, [f.value.length ? (i(), R("button", {
			key: 0,
			type: "button",
			class: "jobs-tb-btn",
			"data-registration-retry-tasks": "",
			onClick: t[0] ||= (e) => w()
		}, " 打开任务中心 ")) : p("", !0), f.value.length || d.value.length ? (i(), R("details", { key: a.value }, [S("summary", null, "查看注册重跑" + C(d.value.length ? "任务及跳过原因" : "任务"), 1), S("ul", null, [(i(!0), R(_, null, o(f.value, (e, t) => (i(), R("li", { key: `task-${t}` }, [z(" 账号 #" + C(e.account_id) + " · " + C(t < l.value.length ? "已创建" : "进行中") + " ", 1), S("button", {
			type: "button",
			class: "jobs-tb-btn",
			"data-registration-retry-result": t,
			"data-registration-retry-task-id": m(e) || void 0,
			"data-registration-retry-run-id": g(e) || void 0,
			onClick: (t) => w([e]),
			textContent: C(`查看任务${v(e) ? ` #${v(e)}` : ""}`)
		}, null, 8, Ya)]))), 128)), (i(!0), R(_, null, o(d.value, (e, t) => (i(), R("li", { key: `skipped-${t}` }, " 账号 #" + C(e.account_id) + " · " + C(e.reason || e.error || "当前不可重跑"), 1))), 128))])])) : p("", !0)], 8, Ja)]));
	}
}), Za = {
	key: 0,
	class: "ac-operation-receipts",
	open: ""
}, Qa = { class: "ac-operation-receipt-list" }, $a = { class: "ac-operation-receipt-row" }, eo = { role: "status" }, to = ["disabled", "onClick"], no = ["onClick"], ro = {
	key: 0,
	class: "ac-operation-receipt-row"
}, io = ["onClick"], ao = /*#__PURE__*/ F(/* @__PURE__ */ n({
	__name: "AccountOperationReceipts",
	props: { receipts: {} },
	setup(e) {
		let t = e, n = O(() => t.receipts.entries.value), r = new Intl.DateTimeFormat("zh-CN", {
			month: "numeric",
			day: "numeric",
			hour: "2-digit",
			minute: "2-digit",
			second: "2-digit"
		});
		return (t, a) => n.value.length ? (i(), R("details", Za, [S("summary", null, C(n.value.length) + " 次提交需核对回执", 1), S("ul", Qa, [(i(!0), R(_, null, o(n.value, (t) => (i(), R("li", { key: t.key }, [S("div", $a, [
			S("strong", null, C(t.label) + " · " + C(t.count) + " 个账号 · " + C(L(r).format(t.submittedAt)), 1),
			S("span", eo, C(t.message), 1),
			S("button", {
				class: "ac-button",
				type: "button",
				disabled: t.loading,
				onClick: (n) => e.receipts.lookup(t.key)
			}, C(t.loading ? "查询中…" : "查询回执"), 9, to),
			S("button", {
				class: "ac-link",
				type: "button",
				onClick: (n) => e.receipts.dismiss(t.key)
			}, "移除此提示", 8, no)
		]), t.items.length ? (i(), R("div", ro, [(i(!0), R(_, null, o(t.items, (t) => (i(), R("button", {
			key: `${t.task_id}:${t.run_id}`,
			class: "ac-link",
			type: "button",
			onClick: (n) => e.receipts.open(t)
		}, [z(" 任务 #" + C(t.task_id), 1), t.run_id ? (i(), R(_, { key: 0 }, [z(" · 执行 #" + C(t.run_id), 1)], 64)) : p("", !0)], 8, io))), 128))])) : p("", !0)]))), 128))])])) : p("", !0);
	}
}), [["__scopeId", "data-v-e36862a2"]]), oo = ["aria-busy"], so = { class: "ac-import-dialog__head" }, co = ["disabled"], lo = { class: "ac-import-dialog__body" }, uo = {
	key: 0,
	class: "ac-import-dialog__error",
	role: "alert"
}, fo = { class: "ac-import-dialog__field" }, po = ["value", "disabled"], mo = {
	key: 1,
	class: "ac-import-dialog__result",
	"aria-label": "逐行导入结果"
}, ho = { class: "ac-import-dialog__rows" }, go = {
	key: 0,
	class: "ac-import-dialog__reason"
}, _o = { class: "ac-import-dialog__foot" }, vo = ["disabled"], yo = ["disabled"], bo = /* @__PURE__ */ n({
	__name: "AccountManualImport",
	props: {
		owner: {},
		active: { type: Boolean }
	},
	setup(e) {
		let t = e, n = j();
		Oe(n, () => t.owner.state.open, () => t.active);
		let r = {
			imported: "已导入",
			duplicate: "已跳过",
			invalid: "无效"
		}, a = (e) => `is-${e}`, s = (e) => r[e.status] || e.status;
		function c() {
			t.owner.state.busy || t.owner.close();
		}
		return (t, r) => (i(), R(_, null, [S("button", {
			id: "btnOpenAccountImport",
			type: "button",
			class: "ac-button ac-button--primary ac-import-entry",
			onClick: r[0] ||= (...t) => e.owner.open && e.owner.open(...t)
		}, " 批量导入账号 "), S("dialog", {
			ref_key: "dialog",
			ref: n,
			class: "ac-import-dialog",
			"aria-labelledby": "accountManualImportTitle",
			"aria-describedby": "accountManualImportDescription",
			"aria-busy": e.owner.state.busy,
			onCancel: D(c, ["prevent"]),
			onClick: r[5] ||= (e) => e.target === n.value && c()
		}, [
			S("div", so, [r[6] ||= S("div", null, [S("h2", { id: "accountManualImportTitle" }, "批量导入账号"), S("p", { id: "accountManualImportDescription" }, "每行一条：邮箱----密码----2FA密钥[----邮箱取码链接]")], -1), S("button", {
				id: "btnCloseAccountImport",
				type: "button",
				class: "ac-button",
				disabled: e.owner.state.busy,
				onClick: r[1] ||= (...t) => e.owner.close && e.owner.close(...t)
			}, " 关闭 ", 8, co)]),
			S("div", lo, [
				r[8] ||= S("p", { class: "ac-import-dialog__hint" }, " 前三项必填；缺少邮箱取码链接的行会标记为邮箱失效。已有账号和批内重复会跳过。 ", -1),
				e.owner.state.error ? (i(), R("p", uo, C(e.owner.state.error), 1)) : p("", !0),
				S("label", fo, [r[7] ||= S("span", null, "账号内容", -1), S("textarea", {
					"aria-label": "账号内容",
					value: e.owner.state.text,
					disabled: e.owner.state.busy,
					placeholder: "邮箱----密码----2FA密钥----邮箱取码链接",
					autocomplete: "off",
					spellcheck: "false",
					onInput: r[2] ||= (t) => e.owner.update(t.target.value)
				}, null, 40, po)]),
				e.owner.state.result?.rows.length ? (i(), R("section", mo, [S("ul", ho, [(i(!0), R(_, null, o(e.owner.state.result.rows, (e) => (i(), R("li", { key: `${e.line}-${e.status}` }, [
					S("span", { class: b(["ac-import-dialog__status", a(e.status)]) }, C(s(e)), 3),
					S("span", null, "第 " + C(e.line) + " 行", 1),
					e.reason ? (i(), R("span", go, C(e.reason), 1)) : p("", !0)
				]))), 128))])])) : p("", !0)
			]),
			S("div", _o, [S("button", {
				type: "button",
				class: "ac-button",
				disabled: e.owner.state.busy,
				onClick: r[3] ||= (...t) => e.owner.close && e.owner.close(...t)
			}, "取消", 8, vo), S("button", {
				id: "btnSubmitAccountImport",
				type: "button",
				class: "ac-button ac-button--primary",
				disabled: e.owner.state.busy || !e.owner.state.text.trim(),
				onClick: r[4] ||= (...t) => e.owner.submit && e.owner.submit(...t)
			}, C(e.owner.state.busy ? "导入中…" : "导入账号"), 9, yo)])
		], 40, oo)], 64));
	}
}), xo = {
	key: 0,
	class: "ac-team-target-banner",
	role: "region",
	"aria-label": "Team 候选选人"
}, So = { class: "ac-team-target-banner__info" }, Co = { class: "ac-team-target-banner__actions" }, wo = ["disabled"], To = ["disabled"], Eo = /* @__PURE__ */ n({
	__name: "AccountTeamTargetBanner",
	props: {
		targetTeam: {},
		visible: { type: Boolean },
		selectedCount: {},
		total: {},
		submitting: { type: Boolean }
	},
	emits: [
		"submitSelected",
		"submitFiltered",
		"exit"
	],
	setup(e, { emit: t }) {
		let n = t;
		return (t, r) => e.targetTeam && e.visible ? (i(), R("div", xo, [S("div", So, [S("span", null, [
			r[3] ||= z("正在为工作区【", -1),
			S("strong", null, C(e.targetTeam.effective_name || `#${e.targetTeam.team_id}`), 1),
			r[4] ||= z("】挑选候选账号 · 当前已勾选 ", -1),
			S("strong", null, C(e.selectedCount), 1),
			r[5] ||= z(" 个", -1)
		])]), S("div", Co, [
			S("button", {
				type: "button",
				class: "ac-button",
				disabled: e.selectedCount < 1 || e.submitting,
				onClick: r[0] ||= (e) => n("submitSelected")
			}, " 已选账号下一步 (" + C(e.selectedCount) + ") ", 9, wo),
			S("button", {
				type: "button",
				class: "ac-button",
				disabled: e.total < 1 || e.submitting,
				onClick: r[1] ||= (e) => n("submitFiltered")
			}, C(e.submitting ? "正在固定名单…" : `按当前筛选结果全量加入 (${e.total})`), 9, To),
			S("button", {
				type: "button",
				class: "ac-link",
				onClick: r[2] ||= (e) => n("exit")
			}, "退出选人并返回 Team")
		])])) : p("", !0);
	}
});
// src/features/accounts/useAccountManualImport.ts
function Do(e, t) {
	let n = v({
		open: !1,
		text: "",
		busy: !1,
		error: "",
		result: null
	}), r = !1, i = !1, a = 0;
	function o() {
		++a, n.text = "", n.error = "", n.result = null;
	}
	function s(e) {
		++a, n.text = e, n.error = "", n.result = null;
	}
	async function c() {
		if (i || n.busy) return;
		let o = n.text;
		if (!o.trim()) {
			n.error = "请粘贴要导入的账号";
			return;
		}
		if (!r || document.hidden || !n.open) return;
		n.busy = !0, n.error = "";
		let s = a;
		try {
			let r = await e.importAccounts(o);
			if (i || s !== a) return;
			n.result = r, n.text = "";
			let c = `账号导入完成：新增 ${r.imported_count} 个，跳过 ${r.duplicate_count} 个，无效 ${r.invalid_count} 行`, l = "";
			try {
				await t.refresh() === !1 && (l = "账号列表刷新失败");
			} catch (e) {
				l = `账号列表刷新失败：${e instanceof Error ? e.message : "未知原因"}`;
			}
			let u = !!l || r.duplicate_count > 0 || r.invalid_count > 0;
			t.notify?.(l ? `${c}；${l}` : c, { tone: u ? "warning" : "success" });
		} catch (e) {
			if (i) return;
			n.error = e instanceof Error ? e.message : "账号导入失败，请稍后重试";
		} finally {
			n.busy = !1;
		}
	}
	function l() {
		i || (o(), n.open = !0);
	}
	function u() {
		n.open = !1, o();
	}
	function d(e) {
		r = e, e || u();
	}
	function f() {
		i = !0, u();
	}
	return {
		state: n,
		update: s,
		submit: c,
		open: l,
		close: u,
		setActive: d,
		dispose: f
	};
}
// src/features/accounts/useAccountTeamCandidate.ts
function Oo(e) {
	let t = j(null), n = j(!1), r = De();
	function i() {
		r.cancel(), n.value = !1;
	}
	function a() {
		i(), t.value = null;
	}
	function o(e) {
		i(), t.value = {
			team_id: String(e.team_id),
			effective_name: String(e.effective_name || "")
		};
	}
	async function s() {
		if (!t.value || n.value) return;
		let r = e.getActionContext();
		if (!r.accountIds.length) {
			e.notify("请先选择账号");
			return;
		}
		let i = t.value.team_id, o = e.teamBridge;
		o?.openJoinFromAccounts ? (a(), await o.openJoinFromAccounts({
			mode: "explicit",
			accountIds: [...r.accountIds],
			expectedEmails: { ...r.expectedEmails },
			targetTeamId: i
		})) : e.notify("Team 管理模块尚未就绪，请稍后重试");
	}
	async function c() {
		if (!e.isAccountsVisible() || !t.value || e.getTotal() < 1 || n.value) return;
		let i = e.teamBridge;
		if (!i?.openJoinFromAccounts) {
			e.notify("Team 管理模块尚未就绪，请稍后重试");
			return;
		}
		let a = t.value.team_id, o = r.start();
		n.value = !0;
		let s = () => o.isCurrent() && e.isAccountsVisible() && !o.signal.aborted;
		try {
			let n = e.getActionContext(), r = await je.freezeAccountSelection(a, n.querySnapshot, o.signal);
			if (!s() || t.value?.team_id !== a) return;
			t.value = null, await i.openJoinFromAccounts({
				mode: "selection",
				selectionId: r.selection_id,
				selectionRevision: r.selection_revision,
				selectedCount: r.matched_count,
				targetTeamId: a
			});
		} catch (t) {
			if (!s()) return;
			e.notify(t instanceof Error ? t.message : "固定筛选名单失败，请稍后重试");
		} finally {
			o.isCurrent() && (o.finish(), n.value = !1);
		}
	}
	function l() {
		let n = t.value?.team_id;
		a(), n && e.teamBridge?.navigate?.({
			view: "detail",
			team_id: n,
			section: "members"
		});
	}
	function u(n) {
		if (!n.accountIds.length) {
			e.notify("请先选择账号");
			return;
		}
		let r = t.value?.team_id || null;
		r && a();
		let i = e.teamBridge;
		i?.openJoinFromAccounts ? i.openJoinFromAccounts({
			mode: "explicit",
			accountIds: [...n.accountIds],
			expectedEmails: { ...n.expectedEmails },
			targetTeamId: r
		}) : e.notify("Team 管理模块尚未就绪，请稍后重试");
	}
	return {
		targetTeam: t,
		submittingTeamSelection: n,
		invalidateTeamSelection: i,
		clearTeamCandidateMode: a,
		enterTeamCandidateMode: o,
		submitSelectedToTargetTeam: s,
		submitFilteredToTargetTeam: c,
		exitTeamCandidateMode: l,
		openTeamJoin: u
	};
}
// src/features/accounts/salesActions.ts
async function ko(e, t) {
	if (!Array.isArray(e?.accountIds)) throw Error("账号动作上下文不可用，请刷新后重试");
	let n = e.accountIds.map(Number);
	if (!n.length) {
		t.notify("请先选择账号");
		return;
	}
	let r = await t.request("/api/sales/items/add", {
		method: "POST",
		headers: { "Content-Type": "application/json" },
		body: JSON.stringify({
			source_id: "local",
			account_ids: n
		})
	});
	if (r?.ok !== !0 || !Array.isArray(r.items)) throw Error(r?.error || "加入贩卖区的回执无效");
	let i = new Set(e.accountIds.map(String)), a = [...new Set(r.items.filter((e) => !e.error_code && [
		"for_sale",
		"listed",
		"sold"
	].includes(String(e.status ?? ""))).map((e) => String(e.account_id)))].filter((e) => i.has(e));
	t.removeAcknowledgedSelection(a, e);
	let o = Number(r.success_count || 0), s = Number(r.failed_count || 0), c = r.items.find((e) => e.status === "failed");
	return t.notify(s ? `已加入 ${o} 个，失败 ${s} 个${c?.message ? `：${String(c.message)}` : ""}` : `已加入 ${o} 个账号，可在贩卖区查看`), t.openSales?.();
}
// src/features/accounts/useAccountShellDispatch.ts
function Ao(e) {
	return function(t, n, r) {
		if (e.actions.isSupported(t)) return e.actions.invoke(t, n, r);
		switch (t) {
			case "account-join-team":
			case "joinSelectedAccountsToTeam": return e.teamJoin(n);
			case "addSelectedAccountsToSales": return ko(n, {
				request: e.request ?? B,
				notify: (t) => e.callbacks.notify?.(t),
				removeAcknowledgedSelection: (t) => e.removeAcknowledgedSelection([...t]),
				openSales: e.onOpenSales
			});
			case "bulk-from-account-filters":
			case "bulk-from-selected-accounts": return e.onOpenBulkFromAccounts?.(t === "bulk-from-selected-accounts", {
				ids: [...n.accountIds],
				query: n.querySnapshot
			});
			case "account-task-history": {
				let t = n.accountIds[0];
				if (!t) {
					e.callbacks.notify?.("请先选择账号");
					return;
				}
				return e.onOpenTaskHistory?.(n.expectedEmails[t] || "");
			}
			case "reimportSelectedC2a": return e.c2a.value?.open(n, r);
			case "openBulkEmailChangeForSelectedAccounts": return e.emailChange.value?.openBulk(n, r);
			case "account-email-change": {
				let t = n.accountIds[0];
				if (!t) {
					e.callbacks.notify?.("请先选择账号");
					return;
				}
				return e.emailChange.value?.openSingle(t, n, r);
			}
			default: return e.callbacks.invoke(t, n, r);
		}
	};
}
// src/features/accounts/AccountsPageShell.vue?vue&type=script&setup=true&lang.ts
var jo = { class: "ac-actions-row" }, Mo = /* @__PURE__ */ n({
	__name: "AccountsPageShell",
	props: {
		adapter: {},
		api: {},
		presentation: {},
		callbacks: {},
		detailApi: {},
		detailPresentation: {},
		syncModalScrollLock: { type: Function },
		actions: {},
		emailChangeDependencies: {},
		c2aDependencies: {},
		initialCapabilities: {},
		teamBridge: {},
		request: { type: Function },
		onOpenSales: { type: Function },
		onOpenBulkFromAccounts: { type: Function },
		onOpenTaskHistory: { type: Function }
	},
	setup(e, { expose: t }) {
		let n = e, r = j(), o = j(), s = j(), c = j(), l = j(), u = j(), f = h(), m = h(n.initialCapabilities), g = j(0), v = h({}), y = O(() => n.detailPresentation ?? {
			buildSections: Ot,
			sourceLabel: (e) => Re("source", e)
		}), b = !1;
		function C() {
			if (!r.value) throw Error("账号列表正在加载，请稍后重试");
			return r.value;
		}
		let w = Do({ importAccounts: async (e) => {
			if (!n.api.importAccounts) throw Error("账号导入接口尚未就绪，请刷新页面后重试");
			return n.api.importAccounts(e);
		} }, {
			refresh: () => C().refreshForImport(),
			notify: (e, t) => n.callbacks.notify?.(e, t)
		}), E = Oo({
			getActionContext: () => C().getActionContext(),
			getTotal: () => f.value?.total || 0,
			isAccountsVisible: () => b,
			notify: (e) => n.callbacks.notify?.(e),
			teamBridge: n.teamBridge
		}), D = O(() => {
			g.value;
			let e = r.value?.getActionContext(), t = e?.archived === "all", i = e ? Object.fromEntries(It(t).map((t) => [t.action, n.actions.isPending(t.action, e)])) : {};
			return i.reimportSelectedC2a = l.value?.isSubmitting === !0, {
				selectedCount: f.value?.selectedIds.length || 0,
				archived: f.value?.archived === "only",
				mixedArchive: t,
				pending: i,
				labels: v.value
			};
		}), k = Ao({
			actions: n.actions,
			callbacks: n.callbacks,
			request: n.request,
			teamJoin: E.openTeamJoin,
			removeAcknowledgedSelection: (e) => C().removeAcknowledgedSelection(e),
			emailChange: c,
			c2a: l,
			onOpenSales: n.onOpenSales,
			onOpenBulkFromAccounts: n.onOpenBulkFromAccounts,
			onOpenTaskHistory: n.onOpenTaskHistory
		});
		async function A(e, t, n = null) {
			let r = k(e, t, n);
			++g.value;
			try {
				await r;
			} finally {
				++g.value;
			}
		}
		function M(e, t) {
			return A("account-copy-secret:manual_import_line", C().getActionContext({ ids: [e] }), t);
		}
		let N = {
			...n.callbacks,
			invoke: A,
			onStateChange: (e) => {
				f.value = e, n.callbacks.onStateChange?.(e);
			},
			openDetail: (e, t, n, r) => {
				o.value ? o.value.open(e, t, n, r) : n.release();
			},
			closeConsumers: (e = !0) => {
				o.value?.close(e), s.value?.close(), n.callbacks.closeConsumers?.(e);
			}
		}, P = {
			notify: (e) => n.callbacks.notify?.(e),
			syncModalScrollLock: () => n.syncModalScrollLock()
		};
		return T(() => {
			b = !1, E.invalidateTeamSelection(), w.dispose(), n.actions.dispose();
		}), t({
			setVisible: (e) => {
				b = e, e || E.invalidateTeamSelection(), w.setActive(e), n.actions.setVisible(e), C().setVisible(e);
			},
			setAccountView: (e) => C().setViewScope(e),
			enterTeamCandidateMode: E.enterTeamCandidateMode,
			clearTeamCandidateMode: E.clearTeamCandidateMode,
			refresh: () => C().refresh(),
			pollStatuses: () => C().pollStatuses(),
			getAccountSelectionSnapshot: (...e) => C().getAccountSelectionSnapshot(...e),
			getActionContext: (...e) => C().getActionContext(...e),
			getRowSnapshot: (e) => C().getRowSnapshot(e),
			openPlanDetailsConsumer: (e) => C().openPlanDetailsConsumer(e),
			removeAcknowledgedSelection: (e) => C().removeAcknowledgedSelection(e),
			clearSelection: () => C().clearSelection(),
			setPage: (e) => C().setPage(e),
			updateQuery: (...e) => C().updateQuery(...e),
			openDetail: (e, t = null) => C().openDetail(e, t),
			closeDetail: (e = !0) => o.value?.close(e),
			openLiveLog: (e) => s.value?.open(e),
			closeLiveLog: () => s.value?.close(),
			syncToolbarPending: () => {
				++g.value;
			},
			setToolbarBusyLabel: (e, t) => {
				let n = { ...v.value };
				t ? n[e] = t : delete n[e], v.value = n;
			},
			setCapabilities: (e) => {
				m.value = e;
			},
			showRegistrationResult: (e, t, n) => u.value?.showResult(e, t, n),
			closeEmailChange: (e = {}) => c.value?.close(e)
		}), (t, h) => (i(), R(_, null, [
			d(Ri, {
				ref_key: "list",
				ref: r,
				adapter: e.adapter,
				api: e.api,
				presentation: e.presentation,
				callbacks: N
			}, {
				banner: a(() => [d(Eo, {
					"target-team": L(E).targetTeam.value,
					visible: f.value?.visible,
					"selected-count": D.value.selectedCount,
					total: f.value?.total || 0,
					submitting: L(E).submittingTeamSelection.value,
					onSubmitSelected: L(E).submitSelectedToTargetTeam,
					onSubmitFiltered: L(E).submitFilteredToTargetTeam,
					onExit: L(E).exitTeamCandidateMode
				}, null, 8, [
					"target-team",
					"visible",
					"selected-count",
					"total",
					"submitting",
					"onSubmitSelected",
					"onSubmitFiltered",
					"onExit"
				])]),
				actions: a(() => [S("div", jo, [d(Xt, {
					state: D.value,
					capabilities: m.value,
					"get-context": () => C().getActionContext(),
					invoke: A,
					notify: N.notify,
					"on-clear-selection": () => C().clearSelection()
				}, null, 8, [
					"state",
					"capabilities",
					"get-context",
					"notify",
					"on-clear-selection"
				]), d(bo, {
					owner: L(w),
					active: L(b)
				}, null, 8, ["owner", "active"])])]),
				feedback: a(() => [e.actions.receipts ? (i(), x(ao, {
					key: 0,
					receipts: e.actions.receipts
				}, null, 8, ["receipts"])) : p("", !0)]),
				_: 1
			}, 8, [
				"adapter",
				"api",
				"presentation"
			]),
			d(ia, {
				ref_key: "drawer",
				ref: o,
				api: e.detailApi,
				presentation: y.value,
				callbacks: P,
				onCopyImport: M
			}, null, 8, ["api", "presentation"]),
			d(sa, {
				ref_key: "liveLog",
				ref: s,
				request: n.request,
				"on-done": () => C().refresh()
			}, null, 8, ["request", "on-done"]),
			d(La, {
				ref_key: "emailChange",
				ref: c,
				deps: e.emailChangeDependencies
			}, null, 8, ["deps"]),
			d(qa, {
				ref_key: "c2a",
				ref: l,
				deps: e.c2aDependencies
			}, null, 8, ["deps"]),
			d(Xa, {
				ref_key: "registrationReceipt",
				ref: u,
				notify: N.notify
			}, null, 8, ["notify"])
		], 64));
	}
});
// src/api/accounts.ts
function No(e) {
	return typeof e == "object" && !!e && !Array.isArray(e);
}
function X(e, t) {
	return typeof e == "number" && Number.isSafeInteger(e) && e >= t;
}
function Po(e) {
	return No(e) && e.ok === !0 && Array.isArray(e.items) && X(e.total, 0) && X(e.page, 1) && X(e.page_size, 1) && X(e.offset, 0) && X(e.limit, 1) && typeof e.revision == "string";
}
function Fo() {
	throw new Ee("账号查询返回了无效的响应，请刷新后重试。", 200, "account_response_invalid");
}
function Io(e) {
	return No(e) && e.ok === !0 && X(e.imported_count, 0) && X(e.duplicate_count, 0) && X(e.invalid_count, 0) && Array.isArray(e.rows) && e.rows.every((e) => No(e) && X(e.line, 1) && (e.status === "imported" || e.status === "duplicate" || e.status === "invalid") && typeof e.reason == "string");
}
function Lo() {
	throw new Ee("账号导入返回了无效的响应，请重试。", 200, "account_import_response_invalid");
}
var Ro = "X-Account-Request-Key";
async function zo(e, t = B) {
	let n = await t("/api/accounts/operation-receipt", {
		method: "GET",
		cache: "no-store",
		headers: { [Ro]: e }
	});
	if (n?.ok !== !0 || typeof n.found != "boolean" || !Array.isArray(n.items) || n.found !== n.items.length > 0) throw Error("回执格式无效");
	return n.items.map((e) => ({
		task_id: ke(e.task_id),
		run_id: Ae(e.run_id)
	}));
}
function Bo(e) {
	return {
		async list(t, n, r, i, a) {
			let o = e.toLegacy(t, {
				page: n,
				page_size: r
			});
			a?.includeFacets === !1 && o.set("include_facets", "0");
			let s = await B(`/api/accounts?${o}`, { signal: i });
			return Po(s) && s.compact === !0 && No(s.facets) && Array.isArray(s.search_terms) || Fo(), s;
		},
		async statuses(t, n, r, i) {
			let a = e.toLegacy(t, {
				page: n,
				page_size: r
			});
			a.set("compact", "1");
			let o = await B(`/api/accounts/plan-check-status?${a}`, { signal: i });
			return Po(o) && No(o.queue) && Array.isArray(o.status_fields) && o.status_fields.every((e) => typeof e == "string") || Fo(), o;
		},
		async planDetails(e, t) {
			if (!/^[1-9]\d*$/.test(e)) throw Error("账号 ID 无效");
			let n = await B(`/api/accounts/${encodeURIComponent(e)}/plan-details`, { signal: t });
			return No(n) && n.ok === !0 && No(n.item) && Object.hasOwn(n.item, "account_promotions") && Object.hasOwn(n.item, "promotion_query_snapshot") && Array.isArray(n.item.plan_check_country_results) || Fo(), n;
		},
		async importAccounts(e) {
			let t = await B("/api/accounts/import", {
				method: "POST",
				headers: { "Content-Type": "application/json" },
				body: JSON.stringify({ text: e })
			});
			return Io(t) || Lo(), t;
		}
	};
}
// src/api/accountDetail.ts
function Vo() {
	return { async roxyProfile(e, t) {
		if (!/^[1-9]\d*$/.test(e)) throw Error("账号 ID 无效");
		let n = await B(`/api/accounts/${encodeURIComponent(e)}/roxy-profile`, { signal: t });
		if (!n || typeof n != "object" || Array.isArray(n) || !("ok" in n) || n.ok !== !0 || !("profile_id" in n) || n.profile_id !== null && typeof n.profile_id != "string" || !("window_name" in n) || n.window_name !== null && typeof n.window_name != "string") throw new Ee("账号详情返回了无效的响应，请重新打开详情重试。", 200, "account_response_invalid");
		return {
			ok: !0,
			profile_id: n.profile_id,
			window_name: n.window_name
		};
	} };
}
// src/features/accounts/operationReceipts.ts
var Ho = "turb_account_operation_receipts", Uo = /^(?:[0-9a-f]{32}|[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12})$/, Wo = 1e4;
function Go() {
	try {
		let e = JSON.parse(sessionStorage.getItem(Ho) || "[]");
		return Array.isArray(e) ? e.filter((e) => e && typeof e == "object" && typeof e.key == "string" && Uo.test(e.key) && typeof e.label == "string" && Number.isSafeInteger(e.count) && e.count > 0 && Number.isSafeInteger(e.submittedAt) && e.submittedAt > 0) : [];
	} catch {
		return [];
	}
}
function Ko(e) {
	try {
		sessionStorage.setItem(Ho, JSON.stringify(e));
	} catch {}
}
function qo(e) {
	return {
		...e,
		items: [],
		message: "受理结果未确认，可能已入队。",
		loading: !1
	};
}
function Jo(e, t) {
	let n = h(Go().map(qo)), r = (e, t) => {
		n.value = n.value.map((n) => n.key === e ? {
			...n,
			...t
		} : n);
	};
	function i(e) {
		n.value = n.value.filter((t) => t.key !== e), Ko(Go().filter((t) => t.key !== e));
	}
	async function a(t, r, a) {
		let o = crypto.randomUUID?.() ?? Array.from(crypto.getRandomValues(/* @__PURE__ */ new Uint8Array(16)), (e) => e.toString(16).padStart(2, "0")).join(""), s = {
			key: o,
			label: t,
			count: r,
			submittedAt: e.now().getTime()
		};
		Ko([s, ...Go()]);
		let c;
		try {
			let e = new Promise((e, t) => {
				c = setTimeout(() => t(/* @__PURE__ */ Error("等待受理超时")), Wo);
			}), t = await Promise.race([a(o), e]);
			return i(o), t;
		} catch (r) {
			if (r instanceof Ee && (r.unavailableFeature || r.status >= 400 && r.status < 500 && r.status !== 408)) throw i(o), r;
			n.value = [qo(s), ...n.value];
			let a = r instanceof Ee ? `。${r.message}` : "";
			e.notify(`${t}受理结果未确认，可在账号页查询回执${a}`);
			return;
		} finally {
			clearTimeout(c);
		}
	}
	async function o(t) {
		let i = n.value.find((e) => e.key === t);
		if (i && !i.loading) {
			r(t, { loading: !0 });
			try {
				let n = await zo(t, (t, n) => e.request(t, n));
				r(t, {
					items: n,
					message: n.length ? `当前查到 ${n.length} 条任务回执` : "暂未查到任务回执，原请求可能仍在处理中。"
				});
			} catch (e) {
				r(t, { message: `回执查询失败：${e instanceof Error ? e.message : "请稍后再查"}` });
			} finally {
				r(t, { loading: !1 });
			}
		}
	}
	async function s(n) {
		try {
			await t(n.task_id, n.run_id);
		} catch (t) {
			e.notify(`打开任务失败：${t instanceof Error ? t.message : "请稍后重试"}`);
		}
	}
	return {
		submit: a,
		view: {
			entries: I(n),
			lookup: o,
			open: s,
			dismiss: i
		}
	};
}
// src/features/accounts/queuedActionSupport.ts
var Yo = {
	"plan-check": {
		kind: "plan",
		single: !0,
		error: ""
	},
	checkSelectedPlans: {
		kind: "plan",
		single: !1,
		error: "批量查询失败: "
	},
	"account-live-check": {
		kind: "live",
		single: !0,
		error: "查活失败: "
	},
	checkSelectedLive: {
		kind: "live",
		single: !1,
		error: "查活失败: "
	},
	"account-refresh-token": {
		kind: "token",
		single: !0,
		error: "刷新AT失败: "
	},
	refreshSelectedToken: {
		kind: "token",
		single: !1,
		error: "刷新AT失败: "
	}
}, Xo = {
	plan: "plan_check",
	live: "live_check",
	token: "token_refresh"
}, Zo = {
	plan: "查套餐",
	live: "查活",
	token: "刷新 AT"
}, Qo = (e) => K(Yo, e);
function $o(e) {
	if (e == null) return [];
	if (!Array.isArray(e)) throw Error("服务端响应格式无效");
	return e.map((e) => {
		if (!e || typeof e != "object" || Array.isArray(e)) throw Error("服务端响应格式无效");
		return e;
	});
}
function Z(e) {
	let t = Number(e || 0);
	if (!Number.isSafeInteger(t) || t < 0) throw Error("服务端响应格式无效");
	return t;
}
function es(e, t) {
	return Y({
		accountIds: t.map(String),
		expectedEmails: { ...e.expectedEmails },
		querySnapshot: e.querySnapshot,
		archived: e.archived,
		rowHints: []
	});
}
function ts(e) {
	let t = [...$o(e.skipped), ...$o(e.failed)].map((e) => String(e.reason || e.error || "").replace(/\s+/g, " ").trim()).filter(Boolean);
	return t.length ? `；${t.slice(0, 3).map((e) => e.length > 80 ? `${e.slice(0, 80)}…` : e).join("；")}${t.length > 3 ? `；另有 ${t.length - 3} 条原因` : ""}` : "";
}
function ns(e, t) {
	let n = e.rowHints.find((e) => String(e.id) === String(t));
	return String(n?.email || e.expectedEmails[String(t)] || "").trim() || String(t);
}
function rs(e) {
	return Array.isArray(e) ? e.length : 0;
}
function is(e, t) {
	let n = rs(e.started) + rs(e.queued) + rs(e.reused), r = Z(e.started_count) + Z(e.queued_count) + Z(e.reused_count);
	return n > 0 || r > 0 || t && (e.accepted === !0 || e.started === !0);
}
function as(e) {
	let t = Array.isArray(e) ? e.filter((e) => e && typeof e == "object") : [], n = (e) => t.find((t) => t.key === e), r = n("ACCOUNT_AT_REFRESH_DRIVER"), i = String(r?.value || "protocol").trim().toLowerCase(), a = i === "browser_roxy" ? "browser_roxy" : [
		"rust",
		"sentinel_rs",
		"sentinel-rs"
	].includes(i) ? "rust" : "protocol", o = n("ACCOUNT_AT_REFRESH_ROXY_DEBUG_ENABLED")?.value, s = o === !0 || String(o).trim().toLowerCase() === "true", c = String(n("OPENAI_PROTOCOL_VERSION")?.value || "v1").trim().toLowerCase(), l = ["v2", "v3"].includes(c) ? c : "v1", u = r ? a === "browser_roxy" ? "Roxy 指纹浏览器" : a === "rust" ? "Rust sentinel-rs" : `协议刷新（${l}）` : "已保存的刷新驱动";
	return {
		description: a === "protocol" && l === "v3" || a === "rust" ? `使用${u}先复用该账号有效的登录会话；会话失效或尚未保存时，按实际挑战完成密码、2FA 或邮箱验证，核对账号身份并保存最新 accessToken。` : `使用${u}重新登录，按实际挑战完成密码、2FA 或邮箱验证，并保存最新 accessToken。`,
		debugDescription: s ? "Roxy 刷新调试已开启：实际使用 Roxy 时将显示浏览器并全程抓包；失败保留窗口，可从任务日志查看现场并下载 HAR。" : ""
	};
}
// src/features/accounts/queuedActions.ts
function os(e, t) {
	let n = e.confirm ?? V, r = /* @__PURE__ */ new Set(), i = Jo(e, t.openReceiptTask ?? t.openAccountTaskLog), a = !0, o = !1, s = 0, c = (e, t) => Yo[e]?.single ? JSON.stringify([e, ...t.map(String)]) : e, l = (e) => !o && a && e === s && t.isOwnerActive();
	function u() {
		++s;
	}
	async function d(t, n = () => !0) {
		try {
			n() && await t();
		} catch (t) {
			n() && e.notify(`请求已处理，但页面更新失败: ${da(t)}`);
		}
	}
	function f(e, n, r, i) {
		is(r, e.single) && d(() => la({
			openTasks: t.openTasks,
			openTask: t.openAccountTaskLog
		}, {
			single: e.single,
			type: Xo[e.kind],
			target: n || void 0,
			result: r
		}), i);
	}
	async function p(u, p, m = null) {
		if (!Qo(u)) throw Error(`未支持的账号动作：${u}`);
		if (o || !a || e.canInvoke?.(u, m) === !1) return;
		let h = Yo[u], g, _, v = s, y = () => l(v);
		try {
			let a = ua(p).map(Number);
			if (!a.length) {
				e.notify("请先选择账号");
				return;
			}
			if (h.single && a.length !== 1) throw Error("此操作只能选择一个账号");
			let o = a.length === 1 ? ns(p, a[0]) : "";
			if (g = c(u, a), r.has(g)) {
				g = void 0;
				return;
			}
			r.add(g);
			let s = es(p, a), l = (t) => {
				_ = e.beginBusy?.(u, m, t) || void 0;
			}, v = async (t, n, r) => {
				let i = {}, a = { method: "POST" };
				r && (i[Ro] = r), n !== void 0 && (i["Content-Type"] = "application/json", a.body = JSON.stringify(n)), (r || n !== void 0) && (a.headers = i);
				let o = J(await e.request(t, a));
				if (r && o.ok !== !0) throw Error("服务端响应格式无效");
				return o;
			}, b = (e, t, n) => i.submit(Zo[e], a.length, (e) => v(t, n, e));
			if (h.kind === "plan") {
				l("查询中…");
				let n;
				try {
					n = await b("plan", h.single ? "/api/accounts/check-plan" : "/api/accounts/check-plan-bulk", h.single ? { account_id: a[0] } : { account_ids: a });
				} catch (n) {
					e.notify(h.error + da(n)), h.single && y() && t.pollStatuses(s).catch((t) => {
						y() && e.notify(`套餐状态读取失败: ${da(t)}`);
					});
					return;
				}
				if (!n) return;
				let r = Z(n.failed_count);
				e.notify(h.single ? String(n.message || "套餐查询已加入后台队列") : `已入队 ${Z(n.started_count)} 个，查询中跳过 ${Z(n.busy_count)} 个${r ? `，入队失败 ${r} 个` : ""}${$o(n.skipped).length ? `，跳过 ${$o(n.skipped).length} 个` : ""}${ts(n)}`), f(h, o, n, y), d(() => t.pollStatuses(s), y);
			} else if (h.kind === "live") {
				let r = t.operationWorkers(), i = h.single ? "确定查活这个账号吗？\n\n只在线验证现有 accessToken，不会发送邮箱验证码，也不会刷新 AT。" : `确定查活选中的 ${a.length} 个账号吗？\n\n只在线验证现有 accessToken，不会发送邮箱验证码，也不会刷新 AT。\n\n并发线程数：${r}`;
				if (!await n(i)) return;
				l("查活中…");
				let c = await b("live", "/api/accounts/check-live-bulk", {
					account_ids: a,
					driver: t.configuredLiveCheckDriver()
				});
				if (!c) return;
				let u = $o(c.skipped).length, p = Z(c.failed_count);
				e.notify(`查活已入队 ${Z(c.started_count)} 个，忙碌 ${Z(c.busy_count)} 个${p ? `，失败 ${p}` : ""}${u ? `，跳过 ${u}` : ""}（配置驱动：${t.configuredLiveCheckDriver() || "默认"}，实际驱动：${c.live_check_driver || "未知"}）${ts(c)}`), f(h, o, c, y), d(() => t.refresh(s), y), d(() => t.refreshSummary(), y);
			} else if (h.kind === "token") {
				let r = t.operationWorkers(), i = t.fallbackConfig(), c = Array.isArray(i) && i.some((e) => e?.key === "ACCOUNT_AT_REFRESH_DRIVER");
				if (l(c ? "刷新 AT…" : "读取配置…"), !c) try {
					i = await t.readConfig();
				} catch {
					i = t.fallbackConfig();
				}
				let p = as(i), g = a.length === 1 ? "这个账号" : `选中的 ${a.length} 个账号`;
				if (!await n(`确定刷新${g}的 AT 吗？\n\n${p.description}${p.debugDescription ? `\n\n${p.debugDescription}` : ""}${a.length > 1 ? `\n\n并发线程数：${r}` : ""}`)) return;
				t.updateBusyLabel?.(u, m, "刷新中…");
				let _ = await b("token", "/api/accounts/refresh-token-bulk", { account_ids: a });
				if (!_) return;
				let v = $o(_.skipped).length, x = Z(_.failed_count);
				e.notify(`刷新AT已入队 ${Z(_.started_count)} 个，忙碌 ${Z(_.busy_count)} 个${x ? `，失败 ${x}` : ""}${v ? `，跳过 ${v}` : ""}${ts(_)}`), f(h, o, _, y), d(() => t.refresh(s), y), d(() => t.refreshSummary(), y);
			}
		} catch (t) {
			e.notify(h.error + da(t));
		} finally {
			g && r.delete(g), _?.();
		}
	}
	return {
		isSupported: Qo,
		invoke: p,
		receipts: i.view,
		isPending: (e, t) => r.has(c(e, t.accountIds)),
		setVisible(e) {
			a = e, e || u();
		},
		dispose() {
			o = !0, u();
		}
	};
}
// src/features/accounts/setupActionContracts.ts
var ss = {
	password: {
		label: "补密码",
		type: "password_setup"
	},
	twofa: {
		label: "补 2FA",
		type: "twofa_setup"
	},
	password_change: {
		label: "修改密码",
		type: "password_change"
	},
	password_reset: {
		label: "重置密码",
		type: "password_reset_required"
	},
	twofa_change: {
		label: "修改 2FA",
		type: "twofa_change"
	},
	complete: {
		label: "补全账号",
		type: "account_completion"
	}
}, cs = {
	addPasswordSelectedAccounts: "password",
	addTwofaSelectedAccounts: "twofa",
	changePasswordSelectedAccounts: "password_change",
	resetPasswordSelectedAccounts: "password_reset",
	changeTwofaSelectedAccounts: "twofa_change",
	completeSelectedAccounts: "complete"
}, ls = /* @__PURE__ */ new Set([
	"codex-stop",
	"codex-retry",
	"stopSelectedCodex",
	"retrySelectedCodex",
	"uploadSelectedCodexSub2",
	"account-registration-retry",
	"retryAccountRegistration"
]);
function us(e) {
	let { name: t, value: n, hasValue: r } = q(e);
	return t === "account-action" ? K(ss, n) : t === "account-registration-task" ? /^[1-9]\d*$/.test(n) : !r && (ls.has(t) || K(cs, t));
}
var ds = (e) => e === "account-registration-retry" || e === "retryAccountRegistration", fs = (e) => e.startsWith("account-") || e.startsWith("codex-");
function ps(e, t) {
	return t ? `${t.label}失败: ` : e === "codex-stop" ? "停止失败: " : e === "codex-retry" ? "触发补跑失败: " : e === "stopSelectedCodex" ? "停止选中补跑失败: " : e === "retrySelectedCodex" ? "批量补跑失败: " : e === "uploadSelectedCodexSub2" ? "批量上传 sub2 失败: " : "注册重跑提交失败: ";
}
function ms(e) {
	let { name: t, details: n, ids: r, id: i, email: a, labelEmail: o, retryLabel: s, operationWorkers: c } = e;
	return n ? fs(t) ? `${n.label}？\n\n${o}` : `确定${n.label}选中的 ${r.length} 个账号吗？` : t === "codex-stop" ? `确定停止该账号的 Codex 补跑吗？\n\n${a}\n\n会发送停止信号并将状态标记为“已停止”。` : t === "codex-retry" ? `重新跑 Codex 授权？\n\n${a}\n\n按实际验证要求使用邮箱 OTP（自动收）。手机接码仅在开关开启且遇到手机验证时使用；关闭后遇到手机验证会报错退出。\n\n补跑会在后台进行，完成后状态自动更新。` : t === "stopSelectedCodex" ? `确定停止选中的 ${r.length} 个账号的 Codex 补跑吗？\n\n会向正在补跑的任务发送停止信号，并将状态标记为“已停止”；未在补跑的账号会自动跳过。` : t === "retrySelectedCodex" ? `批量补跑选中的 ${r.length} 个账号 Codex 授权？\n\n并发线程数：${c}\n\n按实际验证要求使用邮箱 OTP。手机接码仅在开关开启且遇到手机验证时使用；关闭后遇到手机验证会报错退出。\n\n补跑中和已废号账号会自动跳过。` : t === "uploadSelectedCodexSub2" ? `确定上传选中的 ${r.length} 个账号的 Codex OAuth 凭证到 sub2api 吗？\n\n未完成 Codex OAuth 的账号会自动跳过。` : `确定为${r.length === 1 ? `账号 #${i}` : `选中的 ${r.length} 个账号`}${r.length === 1 && s || "重跑原注册任务"}吗？\n\n复用原注册记录，按当前进度重跑或补齐缺失步骤。正在执行、已完成或没有原任务的账号会显示对应结果。`;
}
// src/features/accounts/setupActionReceipts.ts
function Q(e) {
	if (e == null) return [];
	if (!Array.isArray(e)) throw Error("服务端响应格式无效");
	return e.map((e) => J(e, !1));
}
function $(e) {
	let t = Number(e || 0);
	if (!Number.isSafeInteger(t) || t < 0) throw Error("服务端响应格式无效");
	return t;
}
function hs(e) {
	return Y({
		accountIds: ua(e),
		expectedEmails: e.expectedEmails,
		querySnapshot: e.querySnapshot,
		archived: e.archived,
		rowHints: e.rowHints
	});
}
function gs(e) {
	let t = Q(e.started), n = Q(e.reused), r = Q(e.skipped);
	return Y({
		started: t,
		reused: n,
		skipped: r,
		started_count: $(e.started_count ?? t.length),
		reused_count: $(e.reused_count ?? n.length),
		skipped_count: $(e.skipped_count ?? r.length)
	});
}
function _s(e) {
	return `注册重跑：已创建 ${e.started_count} 个，进行中 ${e.reused_count} 个，跳过 ${e.skipped_count} 个`;
}
var vs = {
	registration: "registration",
	registration_resume: "registration_resume",
	codex: "codex_retry",
	twofa: "account_setup_retry",
	plan_check: "plan_check"
};
function ys(e) {
	return e && typeof e == "object" && !Array.isArray(e) ? e : null;
}
function bs(e) {
	return ["skipped", "failed"].some((t) => Array.isArray(e[t]) && e[t].length > 0 || Number(e[`${t}_count`] || 0) > 0) ? ga(e) : "";
}
function xs(e, t = [
	"started",
	"queued",
	"reused"
], n = !1) {
	let r = ys(e);
	return r ? ca(e) ? !0 : t.some((e) => Array.isArray(r[e]) && r[e].length > 0) || t.some((e) => Number(r[`${e}_count`] || 0) > 0) || r.accepted === !0 && n : !1;
}
function Ss(e) {
	let t = ys(e);
	if (!t) return [];
	let n = [t.retry_action, ...["started", "reused"].flatMap((e) => Array.isArray(t[e]) ? t[e].map((e) => ys(e)?.retry_action) : [])];
	return [...new Set(n.filter((e) => typeof e == "string" && e in vs).map((e) => vs[e]))];
}
function Cs(e, t, n) {
	let r = ys(e);
	if (!n) return r?.registration_resume ? "registration_resume" : t;
	let i = Array.isArray(r?.started) ? r.started : [], a = /* @__PURE__ */ new Set();
	return i.length ? (i.some((e) => ys(e)?.registration_resume) && a.add("registration_resume"), i.some((e) => !ys(e)?.registration_resume) && a.add(t)) : Number(r?.started_count || 0) > 0 && a.add(t), [...a].join(",");
}
// src/features/accounts/setupActionHandlers.ts
async function ws(e, t) {
	let { name: n, action: r, details: i, ids: a, id: o, labelEmail: s, context: c } = t, l = n === "account-action", u = await e.post(l ? `/api/accounts/${o}/action` : "/api/accounts/action-bulk", l ? { action: r } : {
		account_ids: a,
		action: r
	}), d = Q(u.skipped).length;
	e.base.notify(l ? String(u.message || `${i.label}已入队`) : (d ? `已开始 ${$(u.started_count)} 个，跳过 ${d} 个` : String(u.message || `${i.label}已入队`)) + bs(u));
	let f = Cs(u, i.type, !l);
	e.refreshAndOpen(c, f ? {
		single: l,
		target: l ? s : "",
		type: f,
		result: u
	} : void 0);
}
async function Ts(e, t) {
	let { name: n, ids: r, email: i, context: a } = t;
	if (n.startsWith("codex-")) {
		let t = n === "codex-stop" ? "stop" : "retry", r = await e.post(`/api/codex/${t}`, { email: i });
		e.base.notify(String(r.message || (n === "codex-stop" ? "已发送停止信号" : "已开始补跑"))), e.refreshAndOpen(a, n === "codex-retry" ? {
			single: !0,
			target: i,
			type: "codex_retry",
			result: r
		} : void 0);
		return;
	}
	let o = n === "stopSelectedCodex", s = await e.post(`/api/codex/${o ? "stop" : "retry"}-bulk`, { account_ids: r }), c = Q(s.skipped).length;
	e.base.notify(o ? `已停止 ${$(s.stopped_count)} 个${c ? `，跳过 ${c} 个` : ""}` : (c ? `已开始 ${$(s.started_count)} 个，跳过 ${c} 个` : String(s.message || "已开始批量补跑")) + bs(s)), e.refreshAndOpen(a, o ? void 0 : {
		single: !1,
		target: "",
		type: "codex_retry",
		result: s
	});
}
async function Es(e, t, n) {
	let r = await e.post("/api/accounts/codex/upload-sub2-bulk", { account_ids: t }), i = $(r.skipped_count ?? Q(r.skipped).length) + $(r.failed_count ?? Q(r.failed).length), a = i ? bs(r) : "";
	r.accepted ? (e.base.notify(`手动上传已入队 ${$(r.queued_count ?? Q(r.queued).length)} 个，未入队 ${i} 个，请在任务中心查看结果${a}`), e.refreshAndOpen(n, {
		single: !1,
		type: "sub2api_manual_upload",
		result: r
	})) : (e.base.notify(`已上传 ${$(r.uploaded_count)} 个${i ? `，跳过/失败 ${i} 个${a}` : ""}`), await e.pageUpdate(() => e.deps.pollStatuses(n)));
}
async function Ds(e, t) {
	let { name: n, ids: r, id: i, email: a, context: o } = t, s = await e.post(r.length === 1 ? `/api/accounts/${i}/registration-retry` : "/api/accounts/registration-retry-bulk", r.length === 1 ? {} : { account_ids: r }), c = gs(s), l = fs(n);
	if (e.base.notify(_s(c) + (l ? "" : bs(s))), l && e.deps.showRegistrationResult(c, o, (t) => e.openRegistrationTasks(t, o)), l) {
		if ((c.started[0] || c.reused[0]) && xs(c)) {
			let t = Ss(s)[0] || "registration";
			await e.pageUpdate(() => la(e.deps, {
				single: !0,
				target: a,
				type: t,
				result: s
			}));
		}
	} else {
		let t = Ss(s);
		t.length && xs(c) ? await e.pageUpdate(() => la(e.deps, {
			single: !1,
			type: t.join(","),
			result: s
		})) : xs(c) && await e.pageUpdate(() => la(e.deps, {
			single: !1,
			type: "registration",
			result: s
		}));
	}
	await e.deps.refresh(o);
}
// src/features/accounts/setupActions.ts
function Os(e, t) {
	let n = e.confirm ?? V, r = /* @__PURE__ */ new Set(), i = /* @__PURE__ */ new Set(), a = (e, t) => fs(q(e).name) ? JSON.stringify([e, ...t]) : e;
	async function o(e, n) {
		let r = e.length === 1 ? e[0] : void 0, i = r && n.rowHints.find((e) => String(e.id) === String(r.account_id)), a = ca(r);
		await t.openTasks({
			filters: { target: r?.email || i?.email || (r ? n.expectedEmails[String(r.account_id)] || String(r.account_id ?? "") : "") || "" },
			taskId: a?.taskId,
			runId: a?.runId ?? null
		}), !a && r?.job_id && await t.openLog(ke(r.job_id));
	}
	async function s(t) {
		try {
			await t();
		} catch (t) {
			e.notify(`请求已处理，但页面更新失败: ${da(t)}`);
		}
	}
	function c(e, n) {
		n && xs(n.result, n.type === "sub2api_manual_upload" ? ["queued"] : void 0, n.single) && s(() => la(t, n)), s(() => t.refresh(e));
	}
	async function l(l, u, d = null) {
		if (!us(l)) throw Error(`未支持的账号动作：${q(l).name}`);
		if (e.canInvoke?.(l, d) === !1) return;
		let { name: f, value: p } = q(l), m = f === "account-action" ? p : K(cs, f) ? cs[f] : void 0, h = m ? ss[m] : void 0, g, _, v = [], y = !1, b = ps(f, h);
		try {
			let b = hs(u), x = b.accountIds.map(Number), S = x[0];
			if (!x.length) {
				e.notify("请先选择账号");
				return;
			}
			if (fs(f) && x.length !== 1) throw Error("此操作只能选择一个账号");
			let C = b.rowHints.find((e) => String(e.id) === String(S)), w = b.expectedEmails[String(S)] || C?.email || "", T = C?.email || w || `账号 #${S}`;
			if (f === "account-registration-task") {
				await o([{
					account_id: S,
					email: w,
					job_id: ke(p)
				}], b);
				return;
			}
			if (ds(f) && b.accountIds.some((e) => i.has(e))) {
				e.notify("所选账号的注册重跑正在提交，请稍后查看结果");
				return;
			}
			if (g = a(l, b.accountIds), r.has(g)) {
				g = void 0;
				return;
			}
			r.add(g), ds(f) && (v = b.accountIds, v.forEach((e) => i.add(e)));
			let E = ms({
				name: f,
				details: h,
				ids: x,
				id: S,
				email: w,
				labelEmail: T,
				retryLabel: C?.registration_retry?.label,
				operationWorkers: t.operationWorkers()
			});
			if (!await n(E)) return;
			_ = e.beginBusy?.(l, d, ds(f) ? "提交中…" : f === "uploadSelectedCodexSub2" ? "提交上传…" : void 0) || void 0;
			let D = {
				base: e,
				deps: t,
				post: async (t, n) => {
					let r = J(await e.request(t, {
						method: "POST",
						headers: { "Content-Type": "application/json" },
						body: JSON.stringify(n)
					}), !0);
					return y = !0, r;
				},
				pageUpdate: s,
				refreshAndOpen: c,
				openRegistrationTasks: o
			};
			m && h ? await ws(D, {
				name: f,
				action: m,
				details: h,
				ids: x,
				id: S,
				labelEmail: T,
				context: b
			}) : f.startsWith("codex-") || f === "stopSelectedCodex" || f === "retrySelectedCodex" ? await Ts(D, {
				name: f,
				ids: x,
				email: w,
				context: b
			}) : f === "uploadSelectedCodexSub2" ? await Es(D, x, b) : ds(f) && await Ds(D, {
				name: f,
				ids: x,
				id: S,
				email: w,
				context: b
			});
		} catch (t) {
			y && (b = ds(f) ? "注册重跑请求已处理，页面更新失败: " : "请求已处理，但页面更新失败: "), e.notify(b + da(t));
		} finally {
			g && r.delete(g), v.forEach((e) => i.delete(e)), _?.();
		}
	}
	return {
		isSupported: us,
		invoke: l,
		isPending: (e, t) => ds(q(e).name) ? t.accountIds.some((e) => i.has(e)) : r.has(a(e, t.accountIds))
	};
}
// src/features/accounts/localMutationSupport.ts
var ks = (e) => e && typeof e == "object" && "message" in e ? String(e.message) : "请求失败，请稍后重试。";
function As(e) {
	let { name: t, value: n, hasValue: r } = q(e);
	return ["account-archive", "account-email-invalid"].includes(t) ? n === "0" || n === "1" : t === "setAccountsEmailInvalid" ? !r || n === "0" || n === "1" : !r && [
		"account-delete",
		"account-restore",
		"archiveSelectedAccounts",
		"restoreSelectedAccounts",
		"deleteSelectedAccounts",
		"deleteDeactivatedAccounts"
	].includes(t);
}
function js(e) {
	let t = Number(e);
	if (e == null || e === "" || typeof e == "boolean" || !Number.isSafeInteger(t) || t < 0) throw Error("服务端响应格式无效");
	return t;
}
function Ms(e) {
	if (!Array.isArray(e?.accountIds)) throw Error("账号动作上下文不可用，请刷新后重试");
	return [...new Set(e.accountIds.map((e) => {
		if (typeof e != "string" || !/^[1-9]\d*$/.test(e)) throw Error("账号 ID 无效");
		return Number.isSafeInteger(Number(e)) ? Number(e) : e;
	}))];
}
function Ns(e, t) {
	if (!Array.isArray(e)) throw Error("服务端响应格式无效");
	let n = new Set(t.map(String));
	return [...new Set(e.map((e) => J(e).id).filter((e) => (typeof e == "number" && Number.isSafeInteger(e) || typeof e == "string") && n.has(String(e))).map(String))];
}
function Ps(e, t) {
	return e.startsWith("account-") ? JSON.stringify([e, ...t.accountIds]) : e === "restoreSelectedAccounts" ? "archiveSelectedAccounts" : q(e).name;
}
function Fs(e, t, n) {
	return t ? "删除请求失败，请刷新核实：" : n ? "更新邮箱失效标记失败: " : e === "account-restore" ? "恢复账号失败: " : e === "deleteSelectedAccounts" ? "批量删除失败: " : "删除失败: ";
}
// src/features/accounts/localMutationHandlers.ts
async function Is(e) {
	let { deps: t, post: n, descriptor: r, value: i, context: a, trigger: o, ids: s, state: c } = e;
	if (s.length > 500) {
		t.notify("单次最多操作 500 个账号");
		return;
	}
	let l = {};
	for (let e of s) {
		let n = a.expectedEmails[String(e)];
		if (!n) {
			t.notify("部分账号缺少邮箱快照，请重新勾选后操作");
			return;
		}
		l[String(e)] = n;
	}
	let u = i !== "0", d = "";
	if (u) {
		let e = await (t.prompt ?? Me)(`为 ${s.length} 个账号标记邮箱失效，请填写原因（最多 300 字）`, "用户确认邮箱失效");
		if (e === null) return;
		if (d = e.trim() || "用户确认邮箱失效", d.length > 300) {
			t.notify("邮箱失效原因最多 300 字");
			return;
		}
	} else if (!await (t.confirm ?? V)(`确定解除 ${s.length} 个账号的邮箱失效标记？\n\n仅清除本地标记，邮箱可用性仍需确认。`)) return;
	c.restore = t.beginBusy?.(r, o, "更新中…") || void 0, c.attempted = !0;
	let f = await n("/api/accounts/email-invalid-bulk", {
		account_ids: s,
		invalid: u,
		reason: d,
		expected_emails: l
	}), p = js(f.updated_count), m = Array.isArray(f.skipped) ? f.skipped.length : 0;
	if (c.accepted = !0, Array.isArray(f.items)) {
		let e = Ns(f.updated, s);
		e.length && t.removeAcknowledgedSelection(e, a);
	}
	t.notify(`${u ? "已标记邮箱失效" : "已清除本地邮箱失效标记"} ${p} 个${m ? `，跳过 ${m} 个（邮箱可能已变更）` : ""}`);
}
async function Ls(e) {
	let { deps: t, post: n, descriptor: r, context: i, trigger: a, state: o } = e, s = i.archived;
	if (![
		"0",
		"only",
		"all"
	].includes(s)) throw Error("归档范围无效");
	let { plus_scope: c, team_scope: l } = i.querySnapshot, u = oe(s, c, l);
	if (!await (t.confirm ?? V)(`确定删除「${ue(s, c, l)}」范围内全部已废账号？\n\n不限当前页，不受勾选、搜索或其他筛选影响。仅删除本地账号记录，保留邮箱池和操作历史。此操作不可撤销。`)) return;
	o.restore = t.beginBusy?.(r, a) || void 0, o.attempted = !0, o.refreshSummary = !0;
	let d = js((await n("/api/accounts/delete-deactivated", u, !0)).deleted_count);
	o.accepted = !0, t.clearSelection(i), t.notify(`已删除 ${d} 个已废账号`);
}
async function Rs(e) {
	let { deps: t, post: n, descriptor: r, trigger: i, id: a, row: o, state: s } = e;
	if (![
		"account_status",
		"codex_status",
		"codex_credential_state"
	].some((e) => String(o?.[e] || "").toLowerCase() === "deactivated")) {
		t.notify("当前账号没有本地停用标记，无需恢复");
		return;
	}
	if (!await (t.confirm ?? V)(`确定恢复账号 #${a}？\n\n已确认 OpenAI 恢复访问权限后，解除本地停用标记；历史封禁记录保留，AT 和 Codex 凭证需要重新验证。`)) return;
	s.restore = t.beginBusy?.(r, i, "恢复中…") || void 0, s.attempted = !0;
	let c = await n(`/api/accounts/${a}/restore`, { reason: "已收到 OpenAI 恢复访问通知" });
	if (String(c.id) !== String(a)) throw Error("服务端未确认账号恢复结果");
	s.accepted = !0, s.refreshSummary = !0, t.notify(typeof c.message == "string" && c.message ? c.message : "已解除本地停用标记，请刷新 AT 重新验证");
}
async function zs(e) {
	let { deps: t, post: n, descriptor: r, name: i, value: a, context: o, trigger: s, ids: c, id: l, email: u, state: d } = e, f = !i.startsWith("account-"), p = [
		"account-archive",
		"archiveSelectedAccounts",
		"restoreSelectedAccounts"
	].includes(i), m = f ? i === "archiveSelectedAccounts" && o.archived !== "only" : a === "1", h = p ? m ? "归档" : "恢复" : "删除";
	d.prefix = `${f ? "批量" : ""}${h}失败: `;
	let g = "会从本地账号列表、注册成功邮箱和 token 文件中移除。";
	if (p && (g = m ? "归档后可在「归档账号」查看。" : "恢复后会按当前套餐和 Team 归属显示。"), !await (t.confirm ?? V)(f ? `确定${h}选中的 ${c.length} 个账号吗？\n\n${g}` : `确定${h}账号 #${l}？\n\n${u}\n\n${g}`)) return;
	d.restore = t.beginBusy?.(r, s, p ? `${h}中…` : void 0) || void 0, d.attempted = !0;
	let _ = await n(f ? `/api/accounts/${p ? "archive" : "delete"}-bulk` : `/api/accounts/${l}/${p ? "archive" : "delete"}`, f ? {
		account_ids: c,
		...p ? { archived: m } : {}
	} : p ? { archived: m } : {}), v, y;
	if (f) {
		v = Ns(_[p ? "updated" : "deleted"], c);
		let e = js(_[p ? "updated_count" : "deleted_count"]), t = Array.isArray(_.skipped) ? _.skipped.length : 0;
		y = `已${h} ${e} 个${t ? `，跳过 ${t} 个` : ""}`;
	} else {
		if (_[p ? "updated" : "deleted"] !== !0 || (p || _.id !== void 0) && String(_.id) !== String(l)) throw Error("服务端未确认账号操作结果");
		v = [String(l)], y = p ? m ? "账号已归档" : "账号已恢复" : "账号已删除";
	}
	d.accepted = !0, d.refreshSummary = !0, v.length && t.removeAcknowledgedSelection(v, o), t.notify(y);
}
// src/features/accounts/localMutations.ts
function Bs(e) {
	let t = {
		...e,
		confirm: e.confirm ?? V,
		prompt: e.prompt ?? Me
	}, n = /* @__PURE__ */ new Set();
	async function r(t, n, r = !1) {
		if ([
			"/api/accounts/archive-bulk",
			"/api/accounts/delete-bulk",
			"/api/accounts/note-bulk",
			"/api/accounts/email-invalid-bulk"
		].includes(t)) {
			let r = await Ne(e.request, t, n, { onAccepted: (t) => e.notify(`批量命令已受理，正在执行（命令 ${t.command_id}）`) });
			return J(Pe(r, "accounts", t.endsWith("/delete-bulk") ? "delete" : "update"));
		}
		let i = r ? new AbortController() : void 0, a = i ? setTimeout(() => i.abort(), 3e4) : void 0;
		try {
			return J(await e.request(t, {
				method: "POST",
				headers: { "Content-Type": "application/json" },
				body: JSON.stringify(n),
				...i ? { signal: i.signal } : {}
			}));
		} finally {
			a !== void 0 && clearTimeout(a);
		}
	}
	async function i(t, n, r) {
		let i = (await Promise.allSettled([Promise.resolve().then(() => e.refresh(t)), ...n ? [Promise.resolve().then(() => e.refreshSummary())] : []])).find((e) => e.status === "rejected");
		i && e.notify(`${r ? "操作已处理，" : ""}页面刷新失败: ${ks(i.reason)}`);
	}
	async function a(a, o, s = null) {
		if (!As(a)) throw Error(`未支持的账号动作：${q(a).name}`);
		if (e.canInvoke?.(a, s) === !1) return;
		let { name: c, value: l, hasValue: u } = q(a), d = c === "deleteDeactivatedAccounts", f = c === "account-email-invalid" || c === "setAccountsEmailInvalid", p, m = {
			prefix: Fs(c, d, f),
			restore: void 0,
			attempted: !1,
			accepted: !1,
			refreshSummary: !1
		};
		try {
			let i = d ? [] : Ms(o);
			if (!d && !i.length) {
				e.notify("请先选择账号");
				return;
			}
			if (c.startsWith("account-") && i.length !== 1) throw Error("此操作只能选择一个账号");
			if (p = Ps(a, o), n.has(p)) {
				p = void 0;
				return;
			}
			n.add(p);
			let h = i[0], g = d ? void 0 : o.rowHints.find((e) => String(e.id) === String(h)), _ = d ? "" : o.expectedEmails[String(h)] || g?.email || "", v = {
				deps: t,
				post: r,
				descriptor: a,
				name: c,
				value: u ? l : void 0,
				context: o,
				trigger: s,
				ids: i,
				id: h,
				row: g,
				email: _,
				state: m
			};
			f ? await Is(v) : d ? await Ls(v) : c === "account-restore" ? await Rs(v) : await zs(v);
		} catch (t) {
			e.notify(t instanceof Fe ? t.message : `${m.accepted ? "操作已处理，页面更新失败: " : m.prefix}${ks(t)}`);
		} finally {
			(m.accepted || d && m.attempted) && await i(o, m.refreshSummary || d, m.accepted);
			try {
				m.attempted && e.selectionChanged?.(o);
			} finally {
				try {
					m.restore?.();
				} finally {
					p && n.delete(p);
				}
			}
		}
	}
	return {
		isSupported: As,
		invoke: a,
		isPending: (e, t) => n.has(Ps(e, t))
	};
}
// src/features/accounts/actionSupport.ts
var Vs = {
	copySelectedAccountTokens: {
		field: "access_token",
		empty: "选中账号没有可复制 Token",
		success: (e) => `已复制 ${e} 个 Token`,
		error: "复制失败: "
	},
	copySelectedAccountLines: {
		field: "account_credentials_line",
		empty: "选中账号没有可复制整行",
		success: (e) => `已复制 ${e} 行`,
		error: "复制失败: "
	},
	copySelectedAccountEmails: {
		field: "email",
		empty: "选中账号没有可复制的邮箱",
		success: (e) => `已复制 ${e} 个邮箱`,
		error: "复制邮箱失败: ",
		feedback: !1,
		copyFailed: "复制邮箱失败"
	},
	copySelectedAccountPasswords: {
		field: "account_password_line",
		empty: "选中账号均未在本地保存密码",
		success: (e) => `已复制 ${e} 个账号密码；本地未保存密码的账号已跳过`,
		error: "复制密码失败: "
	},
	copySelectedAccountTotpSecrets: {
		field: "totp_secret",
		empty: "选中账号没有已设置的 2FA 密钥",
		success: (e) => `已复制 ${e} 个 2FA 密钥；未设置 2FA 的账号已跳过`,
		error: "复制 2FA 失败: "
	}
}, Hs = {
	copy_line: "账号整行已复制",
	chatgpt_session: "ChatGPT session 已复制",
	account_password: "账号密码已复制",
	totp_secret: "TOTP 密钥已复制",
	access_token: "Token 已复制",
	manual_import_line: "手动导入资料已复制"
}, Us = {
	downloadSelectedAccountTxt: "生成 TXT 失败: ",
	downloadSelectedAccountSessions: "下载 Session 失败: ",
	downloadSelectedCpa: "下载 CPA 失败: "
};
function Ws(e) {
	let { name: t, value: n, hasValue: r } = q(e);
	return t === "account-copy-secret" ? r && K(Hs, n) : !r && (t === "account-totp-copy" || K(Vs, t) || K(Us, t));
}
function Gs(e) {
	if (!e) return "";
	if (typeof e != "string") throw Error("服务端响应格式无效");
	return e;
}
function Ks(e) {
	let t = Number(e || 0);
	if (!Number.isFinite(t) || !Number.isInteger(t) || t < 0) throw Error("服务端响应格式无效");
	return t;
}
function qs(e) {
	if (e.download_url == null || e.download_url === "") throw Error("服务端未返回下载地址");
	if (typeof e.download_url != "string" || e.filename != null && typeof e.filename != "string") throw Error("服务端响应格式无效");
	if (!e.download_url.trim()) throw Error("服务端未返回下载地址");
	return {
		url: e.download_url,
		filename: e.filename || ""
	};
}
// src/features/accounts/actions.ts
function Js(e) {
	let t = e.confirm ?? V, n = e.queued ? os(e, e.queued) : void 0, r = e.setup ? Os(e, e.setup) : void 0, i = e.local ? Bs({
		...e.local,
		request: e.request,
		notify: e.notify,
		confirm: t,
		canInvoke: e.canInvoke,
		beginBusy: e.beginBusy
	}) : void 0, a = /* @__PURE__ */ new Set(), o = (e, t) => e.startsWith("account-") ? JSON.stringify([e, ...t.map(String)]) : e, s = async (t, n) => J(await e.request(t, {
		method: "POST",
		headers: { "Content-Type": "application/json" },
		body: JSON.stringify(n)
	}));
	async function c(e, t) {
		let n = await s("/api/accounts/secret-bulk", {
			account_ids: e,
			field: t
		});
		if (!Array.isArray(n.values)) throw Error("服务端响应格式无效");
		return n.values.map((e) => Gs(J(e).value)).filter(Boolean);
	}
	async function l(l, u, d = null) {
		if (n?.isSupported(l)) return n.invoke(l, u, d);
		if (r?.isSupported(l)) return r.invoke(l, u, d);
		if (i?.isSupported(l)) return i.invoke(l, u, d);
		if (!Ws(l)) throw Error(`未支持的账号动作：${q(l).name}`);
		if (e.canInvoke?.(l, d) === !1) return;
		let { name: f, value: p } = q(l), m = K(Vs, f) ? Vs[f] : void 0, h = m?.error ?? Us[f] ?? (f === "account-totp-copy" ? "复制验证码失败: " : "复制失败: "), g, _, v = !1, y = () => {
			g && a.delete(g);
			let e = _;
			_ = void 0, e?.();
		};
		try {
			let n = Object.freeze(ua(u).map(Number));
			if (!n.length) {
				e.notify("请先选择账号");
				return;
			}
			if (f.startsWith("account-") && n.length !== 1) throw Error("此操作只能选择一个账号");
			if (g = o(l, n), a.has(g)) {
				g = void 0;
				return;
			}
			if (a.add(g), f === "downloadSelectedCpa" && !await t(`确定从 CPA 下载选中的 ${n.length} 个账号的 CPA/Codex JSON 吗？\n\n会按账号邮箱匹配 CPA auth-files，成功的文件会打包成 ZIP，缺失文件会写入 manifest 错误清单。`)) return;
			let r = f === "account-totp-copy" ? "查询中…" : f === "downloadSelectedAccountSessions" ? "打包中…" : f === "downloadSelectedCpa" ? "下载中…" : void 0;
			if (_ = e.beginBusy?.(l, d, r) || void 0, v = f === "downloadSelectedCpa", m) {
				let t = await c(n, m.field);
				if (!t.length) {
					e.notify(m.empty);
					return;
				}
				let r = m.feedback === !1 ? await e.clipboard(t.join("\n"), !1) : await e.clipboard(t.join("\n"));
				e.notify(m.copyFailed && !r ? m.copyFailed : m.success(t.length));
			} else if (f === "account-copy-secret") {
				let t = Gs(J(await e.request(`/api/accounts/${n[0]}/secret?field=${encodeURIComponent(p)}`)).value);
				if (!t) {
					e.notify("可复制内容为空");
					return;
				}
				let r = await e.clipboard(t, !1);
				e.notify(r ? Hs[p] : "复制失败");
			} else if (f === "account-totp-copy") {
				let t = J(await e.request(`/api/accounts/${n[0]}/totp-code`)), r = Gs(t.code);
				if (!r) throw Error("验证码为空");
				let i = Ks(t.remaining_seconds), a = await e.clipboard(r, !1);
				e.notify(a ? `验证码已复制，剩余 ${i} 秒` : "验证码已查询，但复制失败");
			} else if (f === "downloadSelectedAccountTxt") {
				let t = await c(n, "copy_line");
				if (!t.length) {
					e.notify("选中账号没有可下载整行");
					return;
				}
				let r = e.now(), i = (e) => String(e).padStart(2, "0"), a = `accounts-selected-${r.getFullYear()}${i(r.getMonth() + 1)}${i(r.getDate())}-${i(r.getHours())}${i(r.getMinutes())}${i(r.getSeconds())}.txt`;
				await e.downloadBlob(new Blob(["﻿" + t.join("\n") + "\n"], { type: "text/plain;charset=utf-8" }), a), e.notify(`已下载 ${t.length} 个账号 TXT`);
			} else if (f === "downloadSelectedAccountSessions") {
				let t = await s("/api/accounts/download-session-bulk", {
					account_ids: n,
					prepare: !0
				}), { url: r, filename: i } = qs(t), a = Ks(t.added_count), o = Ks(t.skipped_count);
				await e.downloadUrl(r, i), e.notify(a === 0 ? `没有可下载的 Session，已生成结果清单，跳过 ${o} 个；开始下载，分类原因见 ZIP 内 manifest.json；Session 缺失或无效的账号请先刷新 AT，读取失败的账号请重试` : `已打包 ${a} 个账号 Session，跳过 ${o} 个；开始下载，结果见 ZIP 内 manifest.json`);
			} else if (f === "downloadSelectedCpa") {
				let t = await s("/api/accounts/download-cpa-bulk", {
					account_ids: n,
					prepare: !0
				}), { url: r, filename: i } = qs(t), a = Ks(t.error_count);
				await e.downloadUrl(r, i), e.notify(`已生成 ZIP，开始下载${a ? `（${a} 个失败见 manifest）` : ""}`), e.schedule(() => {
					Promise.resolve().then(() => e.reloadCodex()).catch((t) => e.notify(`下载已开始，但 Codex 列表刷新失败: ${da(t)}`));
				}, 1200);
			}
		} catch (t) {
			e.notify(h + da(t));
		} finally {
			v ? e.schedule(y, 1200) : y();
		}
	}
	return {
		isSupported: (e) => Ws(e) || n?.isSupported(e) === !0 || r?.isSupported(e) === !0 || i?.isSupported(e) === !0,
		invoke: l,
		isPending: (e, t) => a.has(o(e, t.accountIds)) || n?.isPending(e, t) === !0 || r?.isPending(e, t) === !0 || i?.isPending(e, t) === !0,
		receipts: n?.receipts,
		setVisible: (e) => n?.setVisible(e),
		dispose: () => n?.dispose()
	};
}
// src/features/accounts/browserDownloads.ts
function Ys(e) {
	function t(t, n, r, i) {
		let a, o = () => {
			try {
				i?.();
			} finally {
				a?.remove();
			}
		};
		try {
			a = e.document.createElement("a"), a.href = t, a.download = n, i || (a.rel = "noopener"), e.document.body.appendChild(a), a.click(), e.schedule(o, r);
		} catch (e) {
			throw o(), e;
		}
	}
	return {
		downloadBlob(n, r) {
			let i = e.urls.createObjectURL(n);
			t(i, r, 800, () => e.urls.revokeObjectURL(i));
		},
		downloadUrl(n, r) {
			let i;
			try {
				i = new URL(n, e.origin);
			} catch {
				throw Error("下载地址必须为同源 HTTP 地址");
			}
			if (!["http:", "https:"].includes(i.protocol) || i.origin !== new URL(e.origin).origin || i.username || i.password) throw Error("下载地址必须为同源 HTTP 地址");
			t(n, r, 1e3);
		}
	};
}
// src/accounts.ts
function Xs(e, t) {
	let n = ce(t.query), r = Ys({
		document,
		origin: window.location.origin,
		urls: URL,
		schedule: (e, t) => setTimeout(e, t)
	}), i = {}, a = t.actionDependencies, o = Js({
		...a,
		queued: a.queued ? {
			...a.queued,
			openLiveLog: a.queued.openLiveLog ?? ((e) => i.openLiveLog?.(e))
		} : void 0,
		local: a.local ? {
			...a.local,
			removeAcknowledgedSelection: a.local.removeAcknowledgedSelection ?? ((e) => i.removeAcknowledgedSelection?.([...e]))
		} : void 0,
		request: B,
		...r,
		now: () => /* @__PURE__ */ new Date(),
		schedule: (e, t) => setTimeout(e, t)
	}), s = A(Mo, {
		adapter: n,
		api: Bo(n),
		presentation: t.presentation ?? In({ getConfigFields: t.getConfigFields }),
		callbacks: t.callbacks,
		detailApi: Vo(),
		detailPresentation: t.detailPresentation,
		syncModalScrollLock: t.syncModalScrollLock,
		actions: o,
		emailChangeDependencies: {
			...t.emailChangeDependencies,
			request: B
		},
		c2aDependencies: {
			...t.c2aDependencies,
			request: B
		},
		initialCapabilities: t.capabilities,
		teamBridge: t.teamBridge,
		request: B,
		onOpenSales: t.onOpenSales,
		onOpenBulkFromAccounts: t.onOpenBulkFromAccounts,
		onOpenTaskHistory: t.onOpenTaskHistory
	}).provide(Kn, a.clipboard).mount(e);
	return i.openLiveLog = s.openLiveLog, i.removeAcknowledgedSelection = s.removeAcknowledgedSelection, s;
}
export { zt as accountActionButton, Xs as mountAccounts };
