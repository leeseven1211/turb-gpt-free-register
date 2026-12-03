import { C as e, F as t, G as n, H as r, K as i, L as a, M as o, Q as s, R as c, S as l, _ as u, a as d, b as f, c as p, d as m, dt as h, et as g, ft as _, g as v, h as y, j as b, l as x, lt as S, m as C, n as w, o as T, s as E, st as D, t as O, v as k, x as A } from "./_plugin-vue_export-helper-BSZsFlS8.js";
import { r as j, t as M } from "./client-B5R_MNgP.js";
import { a as N, i as P, r as F } from "./taskIds-BlchWwUp.js";
import { a as I, n as L, t as ee } from "./bulkMutations-3wwPI3-H.js";
import { t as te } from "./useNativeDialog-DWisXYg9.js";
import { t as ne } from "./ListPagination-DkDYBtdx.js";
import { n as R, r as z, t as re } from "./ListFilterSummary-BHj5oP71.js";
import { t as ie } from "./TableState-DIqc-308.js";
import { t as ae } from "./ListResult-DB6ymNQb.js";
// src/api/extract.ts
var B = "/api/extract-workbench";
function V(e) {
	let t = new URLSearchParams({
		provider_id: e.provider,
		mode: e.mode,
		status: e.status,
		query: e.query,
		page: String(e.page),
		page_size: String(e.size)
	});
	return e.batch && t.set("batch_id", String(N(e.batch))), t;
}
function H(e = {}) {
	async function t(t, n = {}, r = !1) {
		let i = r && e.statsDataSource || e.dataSource, a = i ? await i(t, n) : await j(t, n, F);
		if (!a || typeof a != "object" || a.ok === !1) throw Error("提链接口响应无效");
		return a;
	}
	let n = (e, n = {}, r) => t(e, {
		method: "POST",
		headers: { "Content-Type": "application/json" },
		body: JSON.stringify(n),
		signal: r
	}), r = (e) => `${B}/tasks/${encodeURIComponent(N(e))}`;
	function i(e) {
		if (!Array.isArray(e.items) || !Number.isSafeInteger(e.total) || e.total < 0 || !Number.isSafeInteger(e.page) || e.page < 1) throw Error("提链分页响应无效");
		return e;
	}
	return {
		async config(e) {
			let n = await t(`${B}/config`, { signal: e });
			if (!Array.isArray(n.providers)) throw Error("提链配置响应无效");
			return n;
		},
		summary: (e) => t(`${B}/summary`, { signal: e }),
		async batches(e, n) {
			let r = i(await t(`${B}/batches?page=${e}&page_size=20`, { signal: n }));
			for (let e of r.items) N(e.batch_id);
			return r;
		},
		async batch(e, n) {
			let r = await t(`${B}/batches/${encodeURIComponent(N(e))}`, { signal: n });
			if (!r.item || String(N(r.item.batch_id)) !== String(N(e))) throw Error("提链批次响应不匹配");
			return r;
		},
		async tasks(e, n) {
			let r = i(await t(`${B}/tasks?${V(e)}`, { signal: n }));
			for (let e of r.items) N(e.task_id);
			return r;
		},
		async candidates(e, n, r) {
			let i = await t(`${B}/candidates?${new URLSearchParams({
				...e,
				limit: String(n)
			})}`, { signal: r });
			if (!Number.isSafeInteger(i.total) || !Number.isSafeInteger(i.selected_count) || i.total < 0 || i.selected_count < 0 || i.selected_count > Math.min(i.total, n)) throw Error("候选统计响应无效");
			for (let e of i.items || []) N(e.account_id);
			return i;
		},
		create: (e) => n(`${B}/batches`, e),
		cancel: (e) => n(`${B}/batches/${encodeURIComponent(N(e))}/cancel`),
		detail: async (e, n) => {
			let i = await t(r(e), { signal: n });
			if (!i.item || String(i.item.task_id) !== String(e)) throw Error("提链详情响应不匹配");
			return i;
		},
		action: (e, t) => n(`${r(e)}/actions`, { action: t }),
		async actionBulk(t, n) {
			let r = t.map((e) => String(N(e))), i = await I(e.dataSource || L, `${B}/tasks/actions-bulk`, {
				task_ids: r,
				action: n
			});
			if (!Array.isArray(i.items)) throw Error("批量同步缺少逐项回执");
			return i;
		},
		async paymentEntries(e) {
			let t = e.map((e) => String(N(e))), r = await n(`${B}/tasks/payment-entries`, { task_ids: t });
			if (!Array.isArray(r.items)) throw Error("批量支付入口响应无效");
			for (let e of r.items) if (!t.includes(String(N(e.task_id)))) throw Error("批量支付入口响应不匹配");
			return r;
		},
		async paymentEntry(e, t) {
			let i = await n(`${r(e)}/payment-entry`, {}, t);
			if (!i.entry || ![
				"payment_page_url",
				"payment_url",
				"qr_data",
				"qr_image_url_png",
				"qr_image_url_svg"
			].some((e) => typeof i.entry[e] == "string" && i.entry[e])) throw Error("当前任务没有已保存的支付入口");
			return i;
		},
		links: (e, t) => n(`${r(e)}/links`, { kind: t }),
		secret: (e) => t(`/api/accounts/${encodeURIComponent(N(e))}/secret?field=access_token`),
		async analytics(e, n, r) {
			let i = new URLSearchParams({ days: String(e) });
			n && i.set("provider_id", n);
			let a = await t(`${B}/analytics?${i}`, { signal: r }, !0);
			if (!a.totals || !Array.isArray(a.daily)) throw Error("统计响应格式不完整");
			return a;
		},
		async export(e) {
			let t = V(e);
			t.delete("page"), t.delete("page_size");
			let n = await fetch(`${B}/export?${t}`, { credentials: "same-origin" });
			if (!n.ok || n.redirected || !/(text\/csv|application\/octet-stream)/i.test(n.headers.get("content-type") || "")) throw new M("导出失败，请重新登录或重试", n.status);
			return n.blob();
		}
	};
}
// src/features/extract/presentation.ts
var oe = {
	legacy: "虾扯蛋链",
	lumen: "Lumen Flow",
	lumen_flow: "Lumen Flow",
	huanguang: "幻光提链",
	anguang: "暗光（XXSYUN 一条龙）"
}, se = {
	extract_only: "仅提链",
	manual_payment: "手动支付",
	auto_payment: "自动支付"
}, ce = {
	pix: "PIX",
	upi: "UPI",
	gopay: "GoPay",
	momo: "MOMO",
	gcash: "GCash",
	paypal: "PayPal",
	ideal: "iDEAL",
	ideal_short: "iDEAL Short",
	kakao_pay: "Kakao Pay",
	ph_short: "PH Short"
}, le = {
	eligible: "全部可提链优惠",
	all: "全部（有无优惠）",
	free_trial: "免费试用",
	half_price: "半价",
	other_discount: "其他折扣",
	other_promo: "其他优惠",
	none: "无优惠"
}, ue = [
	["", "全部"],
	["queued", "排队中"],
	["extracting", "进行中"],
	["scanning", "扫码中"],
	["paused", "已暂停"],
	["cancelled", "已停止"],
	["extraction_succeeded", "已出链"],
	["payment_succeeded", "扫码完成"],
	["failed", "失败"]
], U = {
	pending: "等待执行",
	queued: "排队中",
	running: "运行中",
	success: "已完成",
	failed: "失败",
	passed: "预检通过",
	succeeded: "已完成",
	waiting: "等待中",
	settling: "收尾中",
	cancelling: "取消中",
	cancelled: "已取消",
	skipped: "已跳过",
	paid: "支付成功",
	unpaid: "未支付",
	pending_payment: "待支付",
	confirmed: "Plus 已确认",
	plus: "Plus 已确认",
	not_confirmed: "Plus 未到账",
	unknown: "响应记录缺失",
	request_unknown: "响应记录缺失",
	attention_required: "响应记录缺失",
	unavailable: "无法确认",
	not_applicable: "不适用",
	query_stopped: "已停止查询",
	waiting_sync: "等待平台同步",
	awaiting_payment: "待支付",
	processing_payment: "支付中",
	expired: "已过期",
	not_started: "未开始",
	checking: "核验中",
	partial_success: "部分成功",
	partial: "部分完成",
	partial_submission: "部分入队",
	completed: "已完成"
}, W = (e, t = "状态记录缺失") => U[String(e || "").toLowerCase()] || String(e || "") || t, G = (e) => oe[e || ""] || e || "未记录平台", de = (e) => se[e || ""] || e || "未记录模式", K = (e) => {
	let t = Number(e);
	return Number.isFinite(t) && t >= 0 ? Math.floor(t) : 0;
}, q = (e) => K(e).toLocaleString("zh-CN");
function fe(e) {
	if (e == null || e === "") return "—";
	let t = Number(e);
	return Number.isFinite(t) && t >= 0 && t <= 1 ? `${(t * 100).toFixed(1)}%` : "—";
}
function pe(e) {
	if (e == null || e === "" || !Number.isFinite(Number(e)) || Number(e) < 0) return "—";
	let t = Math.round(Number(e));
	return t < 60 ? `${t} 秒` : t < 3600 ? `${Math.floor(t / 60)} 分 ${t % 60} 秒` : `${Math.floor(t / 3600)} 小时 ${Math.floor(t % 3600 / 60)} 分`;
}
function me(e) {
	if (!e) return "—";
	let t = new Date(e);
	return Number.isFinite(t.getTime()) ? new Intl.DateTimeFormat("zh-CN", {
		timeZone: "Asia/Shanghai",
		year: "numeric",
		month: "2-digit",
		day: "2-digit",
		hour: "2-digit",
		minute: "2-digit",
		second: "2-digit",
		hour12: !1
	}).format(t).replaceAll("/", "-") : "—";
}
var he = (e) => Array.isArray(e?.modes) ? e.modes : [], ge = (e) => e?.link_types?.length ? [...new Set(e.link_types)] : e?.default_type ? [e.default_type] : [];
function _e(e) {
	return e.payment_source ? e.payment_source_label || {
		native: "平台自带",
		xxsyun: "XXSYUN"
	}[e.payment_source] || "未知来源" : "";
}
var ve = (e) => e.mode === "auto_payment" && _e(e) ? ` · 自动支付来源：${_e(e)}` : "", ye = (e) => [
	"queued",
	"running",
	"waiting",
	"settling",
	"cancelling",
	"stopping"
].includes(e.task_status || "");
function be(e) {
	return [
		"request_unknown",
		"attention_required",
		"manual_reconcile",
		"unknown",
		"unconfirmed"
	].includes(e.internal_task_status || e.task_status || "") || ["unknown", "request_unknown"].includes(e.internal_extraction_status || e.extraction_status || "") || [
		"unknown",
		"request_unknown",
		"pending",
		"pending_payment",
		"succeeded",
		"paid"
	].includes(e.internal_payment_status || e.payment_status || "") || e.payment_order?.submission_state === "unknown" || e.local_reconcile_halted === !0 || e.reconcile_halt?.halted === !0;
}
var xe = (e) => !ye(e) && !be(e);
function J(e) {
	return e.local_reconcile_halted || e.reconcile_halt?.halted || ["request_unknown", "attention_required"].includes(e.task_status || "") && ["queued", "running"].includes(e.extraction_status || "") ? "query_stopped" : ["queued", "waiting"].includes(e.task_status || "") && [
		"passed",
		"success",
		"skipped"
	].includes(e.preflight_status || "") && [
		"pending",
		"queued",
		"running",
		"unknown"
	].includes(e.extraction_status || "") ? "waiting_sync" : "";
}
function Se(e) {
	let t = ["success", "succeeded"].includes(e.extraction_status || ""), n = e.payment_status === "paid", r = ["confirmed", "plus"].includes(e.plus_status || "");
	return n && r ? {
		label: "支付成功 · Plus 已到账",
		tone: "success",
		detail: e.payment_confirmation_source === "local_plan_check" ? "独立套餐查询已确认 Plus 到账" : e.payment_confirmation_source === "platform_order_check" ? "支付平台已核验 Plus 到账" : "平台状态与本地套餐核实分别记录"
	} : n ? {
		label: "支付成功 · 待核验",
		tone: "warning",
		detail: "已记录支付成功，等待本地 Plus 到账核验"
	} : t && r && e.mode !== "extract_only" ? {
		label: "Plus 已到账 · 支付响应缺失",
		tone: "success",
		detail: "本地套餐已核实，平台支付响应记录缺失"
	} : t ? {
		label: e.payment_status === "failed" ? "已出链 · 支付失败" : J(e) === "query_stopped" ? "已出链 · 已停止查询" : [
			"failed",
			"cancelled",
			"stopped",
			"request_unknown",
			"attention_required"
		].includes(e.task_status || "") ? "已出链 · 后续未完成" : "已出链",
		tone: e.payment_status === "failed" || be(e) ? "warning" : "success",
		detail: e.error_info?.summary || e.error || e.message || (e.mode === "extract_only" ? "仅提链已完成，未发起支付" : "支付链接已生成，支付与套餐结果分别记录")
	} : J(e) ? {
		label: W(J(e)),
		tone: "warning",
		detail: e.reconcile_halt?.label || e.error_info?.summary || e.error || e.message || "原远端任务记录已保留"
	} : be(e) ? {
		label: "结果记录缺失",
		tone: "warning",
		detail: e.error_info?.summary || e.error || e.message || "未取得平台有效响应"
	} : [
		"failed",
		"cancelled",
		"stopped"
	].includes(e.task_status || "") || e.extraction_status === "failed" ? {
		label: e.task_status === "cancelled" ? "已取消" : "提链未完成",
		tone: "danger",
		detail: e.error_info?.summary || e.error || e.message || "可查看详情确认原因"
	} : {
		label: e.task_status === "running" ? "运行中" : "排队中",
		tone: e.task_status === "running" ? "active" : "neutral",
		detail: e.progress?.label || e.message || "等待开始提链"
	};
}
function Y(e, t = !1) {
	let n = String(e || "").trim();
	if (t && /^data:image\/(?:png|svg\+xml);base64,[a-z0-9+/=\s]+$/i.test(n)) return n;
	try {
		let e = new URL(n);
		return ["http:", "https:"].includes(e.protocol) && !e.username && !e.password ? e.href : "";
	} catch {
		return "";
	}
}
var Ce = (e) => [...new Set([e.qr_image_url_png, e.qr_image_url_svg].map((e) => Y(e, !0)).filter(Boolean))];
function we(e, t = !1) {
	let n = String(e ?? "").toLowerCase();
	return (t ? {
		true: "平台显示已开通",
		confirmed: "平台显示已开通",
		plus: "平台显示已开通",
		active: "平台显示已开通",
		activated: "平台显示已开通",
		success: "平台显示已开通",
		succeeded: "平台显示已开通",
		false: "平台未返回开通结果",
		waiting_for_payment: "等待支付后核验",
		pending: "等待平台核验",
		unknown: "平台核验结果缺失",
		not_started: "平台尚未核验",
		not_confirmed: "平台未返回开通结果",
		failed: "平台核验失败",
		not_applicable: "不适用"
	} : {
		paid: "支付成功",
		succeeded: "支付成功",
		success: "支付成功",
		pending: "待支付",
		unpaid: "未支付",
		not_started: "未发起支付",
		pending_payment: "待支付",
		requires_action: "等待扫码或付款",
		requires_confirmation: "等待支付确认",
		requires_payment_method: "需要支付方式",
		running: "支付处理中",
		processing: "支付处理中",
		failed: "支付失败",
		canceled: "已取消",
		cancelled: "已取消",
		expired: "已过期",
		unknown: "支付响应缺失"
	})[n] || String(e || "平台未返回");
}
var X = (e) => e instanceof Error ? e.message : "请求失败，请重试";
function Te(e) {
	return e === "all" ? "匹配套餐优惠已查明（有或无）的活跃、未归档 free 账号；套餐待查及状态未知的账号不包含，提交前仍会在线查活。" : e === "none" ? "仅匹配活跃、未归档且上次查询无优惠的 free 账号；当前优惠由提链平台判断，提交前仍会在线查活。" : `仅匹配活跃、未归档且具备${e === "eligible" ? "任一可提链" : `「${le[e] || e}」`}优惠的 free 账号；提交前仍会在线查活。`;
}
function Z(e) {
	let t = [
		"任务号",
		"邮箱",
		"平台",
		"模式",
		"任务状态",
		"提链状态",
		"支付阶段",
		"Plus 核验",
		"消息",
		"创建时间",
		"更新时间"
	], n = (e) => `"${String(e ?? "").replaceAll("\"", "\"\"")}"`;
	return "﻿" + [t, ...e.map((e) => [
		e.task_id,
		e.email,
		e.provider_id,
		e.mode,
		e.task_status,
		e.extraction_status,
		e.payment_phase,
		e.plus_state,
		e.error || e.message,
		e.created_at,
		e.updated_at
	])].map((e) => e.map(n).join(",")).join("\r\n");
}
function Ee(e, t) {
	let n = URL.createObjectURL(e), r = document.createElement("a");
	r.href = n, r.download = t, document.body.append(r), r.click(), r.remove(), setTimeout(() => URL.revokeObjectURL(n), 2e3);
}
function De(e) {
	let t = Se(e), n = e.payment_status === "paid", r = ["confirmed", "plus"].includes(e.plus_status || ""), i = n && r ? "支付与Plus确认" : n ? "已支付待核验" : r ? "Plus已到账" : J(e) ? W(J(e)) : be(e) ? "结果记录缺失" : ["success", "succeeded"].includes(e.extraction_status || "") ? e.payment_status === "failed" ? "已出链支付失败" : "已出链" : [
		"failed",
		"cancelled",
		"stopped"
	].includes(e.task_status || "") ? e.task_status === "cancelled" ? "已取消" : "提链未完成" : ye(e) ? "执行中" : "排队中";
	return {
		...t,
		label: i,
		detail: t.detail
	};
}
function Oe(e) {
	if (e == null || e === "") return null;
	let t = Number(e);
	if (Number.isFinite(t) && t > 1e11) return t;
	let n = Date.parse(String(e));
	return Number.isFinite(n) ? n : null;
}
function ke(e, t = Date.now()) {
	let n = Oe(e);
	if (n == null) return "—";
	let r = Math.floor((n - t) / 1e3);
	return r <= 0 ? "已过期" : `${String(Math.floor(r / 60)).padStart(2, "0")}:${String(r % 60).padStart(2, "0")}`;
}
// src/features/extract/useExtractWorkbench.ts
var Ae = () => ({
	page: 1,
	size: 20,
	provider: "",
	mode: "",
	status: "",
	query: "",
	batch: ""
}), je = 3e4, Me = (e) => JSON.stringify(e);
function Ne(e = {}) {
	let t = e.api || H(e), n = s({
		query: Ae(),
		items: [],
		total: 0,
		counts: {},
		batches: [],
		batchTotal: 0,
		batchPage: 1,
		batchLoading: !1,
		batchDetail: null,
		config: null,
		summary: null,
		loading: !1,
		error: "",
		auxErrors: {
			config: "",
			summary: "",
			batches: "",
			detail: ""
		},
		visible: e.visible !== !1,
		selected: /* @__PURE__ */ new Set(),
		cancellingBatch: "",
		bulkBusy: !1,
		receipt: null
	}), r = !1, i = 0, a = 0, o = 0, c = 0, l = 0, u = 0, d = 0, f = 0, p = 0, m = "", h, g, _, v, y = /* @__PURE__ */ new Map(), b = /* @__PURE__ */ new Map(), x = /* @__PURE__ */ new Set(), S = () => !r && n.visible && !document.hidden, C = (e) => e === i && S(), w = (t) => e.notify?.(t);
	function T() {
		let e = new AbortController();
		return x.add(e), e;
	}
	function E() {
		h && clearTimeout(h), h = void 0;
	}
	function D() {
		let e = n.config?.poll || {}, t = (e, t, n) => Number.isFinite(Number(e)) && Number(e) > 0 ? Math.min(n, Number(e)) * 1e3 : t;
		return {
			active: t(e.active_seconds, 3e3, 60),
			idle: t(e.idle_seconds, 15e3, 300),
			backoff: t(e.backoff_max_seconds, 3e5, 1800)
		};
	}
	function O(e = !1) {
		if (E(), !S()) return;
		let t = D(), r = n.counts, i = n.batchDetail?.counts || {}, a = Number(r.processing || i.processing || 0) > 0, o = Number(r.awaiting_payment || i.awaiting_payment || 0) > 0, s = e ? Math.min(t.backoff, t.idle * 2 ** Math.min(10, Math.max(0, p - 1))) : a ? t.active : o ? t.idle : 0;
		s && (h = setTimeout(() => void I({ quiet: !0 }), s));
	}
	function k(e, r) {
		if (!e && n.config && Date.now() - l < je) return Promise.resolve(n.config);
		if (g) return g.promise;
		let i = ++o, a = T(), s = t.config(a.signal).then((e) => (C(r) && g?.version === i && (n.config = e, n.auxErrors.config = "", l = Date.now(), O(p > 0)), e)).catch((e) => {
			throw C(r) && (n.auxErrors.config = X(e)), e;
		}).finally(() => {
			x.delete(a), g?.version === i && (g = void 0);
		});
		return g = {
			version: i,
			promise: s
		}, s;
	}
	function A(e) {
		if (_) return _.promise;
		let r = ++o, i = T(), a = t.summary(i.signal).then((t) => (C(e) && (n.summary = t, n.auxErrors.summary = ""), t)).catch((t) => {
			throw C(e) && (n.auxErrors.summary = X(t)), t;
		}).finally(() => {
			x.delete(i), _?.version === r && (_ = void 0);
		});
		return _ = {
			version: r,
			promise: a
		}, a;
	}
	function j(e, r, i = !1, a = !1) {
		let s = y.get(e);
		if (s) return i || (n.batchLoading = !0, f = s.version), a || (n.auxErrors.batches = ""), s.promise;
		let c = ++o, l = T();
		i || (n.batchLoading = !0, f = c), a || (n.auxErrors.batches = "");
		let p = () => C(r) && e === n.batchPage && y.get(e)?.version === c, m = t.batches(e, l.signal).then((t) => (p() && (n.batches = t.items, n.batchTotal = t.total, n.auxErrors.batches = "", d = e, u = Date.now()), t)).catch((e) => {
			throw p() && (n.auxErrors.batches = X(e)), e;
		}).finally(() => {
			x.delete(l), p() && f === c && (n.batchLoading = !1, f = 0), y.get(e)?.version === c && y.delete(e);
		});
		return y.set(e, {
			version: c,
			promise: m
		}), m;
	}
	async function M(e) {
		if (!S() || n.batchLoading) return;
		let t = n.batchPage, r = i;
		n.batchPage = e;
		try {
			await j(e, r);
		} catch {
			C(r) && n.batchPage === e && (n.batchPage = t);
		}
	}
	function P(e, n) {
		let r = b.get(e);
		if (r) return r.promise;
		let i = ++o, a = T(), s = t.batch(e, a.signal).finally(() => {
			x.delete(a), b.get(e)?.version === i && b.delete(e);
		});
		return b.set(e, {
			version: i,
			promise: s
		}), s;
	}
	async function F(e, t, r = !1, i = !1) {
		k(!!e.force, t).catch(() => {}), A(t).catch(() => {});
		let a = n.batchPage, o = n.query.batch, s = ++c, l = !!e.force || d !== a || Date.now() - u >= je;
		try {
			let u = l ? (await j(a, t, r && d === a, i)).items : n.batches;
			if (!C(t) || a !== n.batchPage || o !== n.query.batch || s !== c) return;
			if (!o) {
				n.batchDetail = null;
				return;
			}
			let f = (!e.quiet || l ? u.find((e) => String(e.batch_id) === o) : null) || (await P(o, t)).item;
			C(t) && o === n.query.batch && s === c && (n.batchDetail = f, n.auxErrors.detail = "", O(p > 0));
		} catch (e) {
			C(t) && o === n.query.batch && a === n.batchPage && (n.auxErrors.detail = X(e));
		}
	}
	async function I(r = {}, o = !1) {
		if (!S()) return;
		E();
		let s = ++a, c = i, l = { ...n.query }, u = Me(l), d = r.quiet === !0 || o, f = m === u && d, h = r.quiet !== !0 && !o;
		v?.abort();
		let g = T();
		v = g, f || (n.loading = !0), h && (n.error = ""), F(r, c, f, d);
		try {
			let r = await t.tasks(l, g.signal);
			if (!C(c) || s !== a) return;
			n.items = r.items, n.total = r.total, n.counts = r.counts || {}, n.query.page = r.page, m = Me({
				...l,
				page: r.page
			});
			for (let e of [...n.selected]) r.items.some((t) => String(t.task_id) === e) || n.selected.delete(e);
			n.error = "", p = 0, e.onReady?.(), O();
		} catch (e) {
			C(c) && s === a && (n.error = X(e), p++, O(!0));
		} finally {
			x.delete(g), C(c) && s === a && (n.loading = !1);
		}
	}
	async function L(e) {
		Object.assign(n.query, Ae(), { batch: e ? String(N(e)) : "" }), n.batchDetail = null, n.selected.clear(), c++, await I();
	}
	async function te(r) {
		if (r === "clear") {
			n.selected.clear();
			return;
		}
		if (r === "export") {
			await R(!1);
			return;
		}
		if (n.bulkBusy) return;
		let i = n.items.filter((e) => n.selected.has(String(e.task_id))), a = i.map((e) => e.task_id);
		if (a.length) {
			n.bulkBusy = !0;
			try {
				if (r === "links") {
					let n = i.filter((e) => e.has_payment_entry || e.has_payment_link || e.has_qr), r = i.length - n.length, a = [];
					if (n.length) {
						let e = await t.paymentEntries(n.map((e) => e.task_id)), i = new Map(e.items.map((e) => [String(e.task_id), e]));
						for (let e of n) {
							let t = i.get(String(e.task_id)), n = t?.status === "updated" ? t.entry : void 0, o = n && (Y(n.payment_page_url) || Y(n.payment_url) || n.qr_data);
							o ? a.push(`${e.email || ""}\t${o}`) : r++;
						}
					}
					a.length ? (await (e.copyText ? e.copyText(a.join("\n")) : navigator.clipboard.writeText(a.join("\n"))), w(`已复制 ${a.length} 条支付链接${r ? `，跳过 ${r} 个` : ""}`)) : w("所选任务没有可复制的支付入口");
					return;
				}
				if (r !== "sync" && r !== "sync_status") throw Error("不支持的批量操作");
				let o = await t.actionBulk(a, "sync_status");
				n.receipt = o;
				let s = 0, c = 0, l = 0;
				for (let e of o.items) e.status === "updated" ? (s++, n.selected.delete(String(e.data?.task_id ?? e.key))) : e.status === "failed" ? l++ : c++;
				w(`原单同步已入队：${s} 个${c ? `，跳过 ${c} 个` : ""}${l ? `，失败 ${l} 个` : ""}`), await I({ force: !0 });
			} catch (e) {
				if (e instanceof ee) n.receipt = {
					command_id: e.commandId,
					accepted: !0
				}, w(e.message);
				else {
					let t = X(e);
					w(/失败|错误/.test(t) ? t : `操作失败：${t}`);
				}
			} finally {
				n.bulkBusy = !1;
			}
		}
	}
	async function ne(r = {}) {
		let i = n.query.batch;
		if (i && !n.cancellingBatch) {
			n.cancellingBatch = i;
			try {
				if (!r.confirmed && !await (e.confirm ? e.confirm("确认取消当前整批尚未开始的排队任务？运行中与已完成任务保留，不受当前筛选和分页限制。") : window.confirm("确认取消当前整批尚未开始的排队任务？运行中与已完成任务保留。"))) return;
				let a = await t.cancel(i);
				if (a.ok === !1) throw Error(a.error || "取消批次失败");
				n.receipt = a, w(`批次 #${i}：已取消 ${a.cancelled || 0} 个排队任务，跳过 ${a.skipped || 0} 个${a.failed ? `，失败 ${a.failed} 个，可再次处理剩余任务` : ""}。`), await I({ force: !0 });
			} catch (e) {
				let t = X(e);
				w(/失败|错误/.test(t) ? t : `取消批次失败：${t}`);
			} finally {
				n.cancellingBatch = "";
			}
		}
	}
	async function R(e = !0) {
		try {
			if (e) {
				Ee(await t.export({ ...n.query }), "extract-workbench.csv"), w("已导出当前筛选结果（最多 5000 条）");
				return;
			}
			let r = n.items.filter((e) => n.selected.has(String(e.task_id)));
			Ee(new Blob([Z(r)], { type: "text/csv;charset=utf-8" }), "extract-workbench-selected.csv");
		} catch (e) {
			let t = X(e);
			w(/失败|错误/.test(t) ? t : `导出失败：${t}`);
		}
	}
	function z() {
		i++, a++, c++, E(), x.forEach((e) => e.abort()), x.clear(), v = void 0, g = void 0, _ = void 0, y.clear(), b.clear(), f = 0, n.batchPage = d || 1, n.batchLoading = !1, n.loading = !1;
	}
	function re(e) {
		n.visible === e ? e && !n.loading && I({}, !0) : (n.visible = e, e ? I({}, !0) : z());
	}
	function ie() {
		document.hidden ? z() : n.visible && I({}, !0);
	}
	document.addEventListener("visibilitychange", ie);
	function ae() {
		r = !0, z(), document.removeEventListener("visibilitychange", ie);
	}
	return {
		state: n,
		load: I,
		loadBatchPage: M,
		setVisible: re,
		switchBatch: L,
		bulkAction: te,
		cancelBatch: ne,
		exportRows: R,
		destroy: ae
	};
}
// src/features/extract/useExtractBatch.ts
function Pe(e = {}, t = async () => {}) {
	let n = e.api || H(e), i = s({
		config: null,
		filters: {
			query: "",
			source: "",
			date_from: "",
			date_to: "",
			extract_status: "not_succeeded",
			promotion: "eligible"
		},
		limit: 100,
		workers: 1,
		title: "",
		provider: "",
		mode: "",
		type: "",
		preview: null,
		previewSignature: "",
		receipt: null,
		submissionSignature: "",
		error: "",
		feedback: "",
		creating: !1,
		loading: !1,
		opened: !1
	}), a = !1, o = 0, c = 0, l, u = !1, d = null, f = () => JSON.stringify({
		filters: { ...i.filters },
		limit: Number(i.limit)
	});
	function p() {
		o++, l?.abort(), i.preview = null, i.previewSignature = "", i.loading = !1, i.feedback = "筛选条件已变更，请刷新匹配数量。";
	}
	let m = r(() => f(), p, { flush: "sync" });
	function h(e) {
		i.provider = e;
		let t = i.config?.providers.find((t) => t.id === e), n = he(t), r = ge(t);
		i.mode = n.includes(i.mode) ? i.mode : n.includes("extract_only") ? "extract_only" : n.includes("manual_payment") ? "manual_payment" : "", i.type = r.includes(i.type) ? i.type : r.includes(t?.default_type || "") ? t.default_type : r[0] || "";
	}
	async function g(e) {
		i.opened = !0, i.error = "";
		let t = ++c, r = e || await n.config();
		if (!a && t === c && i.opened) {
			if (i.config = r, !u) {
				let e = _(), t = r.batch_workers_default;
				i.workers = Number.isInteger(t) && Number(t) >= 1 && Number(t) <= e ? t : 1, u = !0;
			}
			h(r.providers.some((e) => e.id === i.provider) ? i.provider : r.providers.some((e) => e.id === r.default_provider) ? r.default_provider : r.providers[0]?.id || "");
		}
	}
	function _() {
		let e = i.config?.batch_workers_max;
		return Number.isInteger(e) && Number(e) >= 1 && Number(e) <= 50 ? e : 50;
	}
	async function v() {
		if (a || !i.opened) return;
		l?.abort(), l = new AbortController();
		let e = ++o, t = f(), r = { ...i.filters }, s = Number(i.limit);
		i.preview = null, i.previewSignature = "", i.loading = !0, i.error = "";
		try {
			if (!Number.isInteger(s) || s < 1 || s > 5e3) throw Error("本批运行数量须为 1 至 5000 的整数");
			let c = await n.candidates(r, s, l.signal);
			if (a || e !== o || !i.opened || t !== f()) return;
			if (!Number.isSafeInteger(c.total) || !Number.isSafeInteger(c.selected_count) || c.selected_count < 0 || c.selected_count > s) throw Error("候选统计响应无效");
			i.preview = c, i.previewSignature = t, i.feedback = `匹配 ${c.total.toLocaleString("zh-CN")} 个可用账号，本批计划运行 ${c.selected_count.toLocaleString("zh-CN")} 个。`;
		} catch (t) {
			!a && e === o && i.opened && (i.error = `匹配数量统计失败：${X(t)}`, i.feedback = "请检查筛选条件后重试。");
		} finally {
			e === o && (i.loading = !1);
		}
	}
	async function y() {
		if (!a && !i.creating && i.opened && i.preview?.selected_count && i.previewSignature === f()) {
			i.creating = !0, i.error = "";
			try {
				let r = i.config?.providers.find((e) => e.id === i.provider), o = he(r), s = ge(r), c = Number(i.workers), l = Number(i.limit);
				if (!r || !o.includes(i.mode) || !s.includes(i.type)) throw Error("请选择平台公布的运行模式和提链类型");
				if (!Number.isInteger(c) || c < 1 || c > _()) throw Error(`批次并发请输入 1 到 ${_()} 的整数`);
				let u = {
					workers: c,
					title: i.title.trim(),
					provider_id: i.provider,
					mode: i.mode,
					type: i.type,
					filters: { ...i.filters },
					limit: l
				}, f = JSON.stringify(u);
				if (u.mode === "auto_payment" && !await (e.confirm ? e.confirm(`将为本批约 ${i.preview.selected_count} 个账号启用自动支付任务${ve({
					...r,
					mode: u.mode
				})}，确认继续？`) : window.confirm("确认继续此批自动支付任务？")) || a || !i.opened || f !== JSON.stringify({
					workers: Number(i.workers),
					title: i.title.trim(),
					provider_id: i.provider,
					mode: i.mode,
					type: i.type,
					filters: { ...i.filters },
					limit: Number(i.limit)
				})) return;
				d && d.signature === f || (d = {
					signature: f,
					id: globalThis.crypto.randomUUID()
				}, i.receipt = null), i.submissionSignature = f;
				let p = {
					...u,
					submission_id: d.id
				}, m = await n.create(p), h = {
					...m,
					submission_id: d.id
				};
				i.receipt = h, i.preview = null, i.previewSignature = "", d = null, i.feedback = `已创建批次，入队 ${m.started || 0} 个任务，跳过 ${m.skipped || 0} 个，提交失败 ${m.failed || 0} 个。`, i.error = "";
				try {
					await t();
				} catch {}
				return h;
			} catch (e) {
				i.error = `${X(e)}；可重试获取同一批次的提交结果。`;
			} finally {
				i.creating = !1;
			}
		}
	}
	function b() {
		i.opened = !1, c++, p();
	}
	function x() {
		a = !0, b(), m();
	}
	return {
		state: i,
		open: g,
		setProvider: h,
		workersMax: _,
		preview: v,
		invalidate: p,
		submit: y,
		close: b,
		destroy: x
	};
}
// src/features/extract/useExtractArtifacts.ts
function Fe(e = {}, t = async () => {}) {
	let n = e.api || H(e), r = s({
		detail: null,
		detailLoading: !1,
		detailError: "",
		drawer: !1,
		nodeA: {
			entry: null,
			taskId: null,
			loading: !1,
			error: ""
		},
		payment: {
			entry: null,
			taskId: null,
			loading: !1,
			error: "",
			open: !1
		},
		receipt: null,
		error: "",
		busy: /* @__PURE__ */ new Set()
	}), i = !1, a = 0, o = 0, c = 0, l, u, d, f = (t) => e.notify?.(t);
	async function p(t) {
		if (!t) throw Error("没有可复制内容");
		await (e.copyText ? e.copyText(t) : navigator.clipboard.writeText(t)), f("已复制");
	}
	async function m(e) {
		e = N(e);
		let t = ++a;
		l?.abort(), S(), l = new AbortController(), r.drawer = !0, r.detail = null, r.detailLoading = !0, r.detailError = "";
		try {
			let o = await n.detail(e, l.signal);
			!i && t === a && r.drawer && (r.detail = o, (o.item.has_payment_entry || o.item.has_payment_link || o.item.has_qr) && h(e));
		} catch (e) {
			!i && t === a && (r.detailError = X(e));
		} finally {
			t === a && (r.detailLoading = !1);
		}
	}
	async function h(e) {
		e = N(e);
		let t = ++c;
		d?.abort(), d = new AbortController(), r.nodeA = {
			entry: null,
			taskId: e,
			loading: !0,
			error: ""
		};
		try {
			let a = await n.paymentEntry(e, d.signal);
			if (!a.entry) throw Error("当前任务没有已保存的支付入口");
			!i && r.drawer && t === c && P(r.detail?.item.task_id, e) && (r.nodeA.entry = a.entry);
		} catch (e) {
			!i && r.drawer && t === c && (r.nodeA.error = X(e));
		} finally {
			t === c && (r.nodeA.loading = !1);
		}
	}
	async function g(e) {
		e = N(e);
		let t = ++o;
		u?.abort(), u = new AbortController(), r.payment = {
			entry: null,
			taskId: e,
			loading: !0,
			error: "",
			open: !0
		};
		try {
			let a = await n.paymentEntry(e, u.signal);
			if (!a.entry) throw Error("当前任务没有已保存的支付入口");
			!i && t === o && r.payment.open && (r.payment.entry = a.entry);
		} catch (e) {
			!i && t === o && (r.payment.error = X(e));
		} finally {
			t === o && (r.payment.loading = !1);
		}
	}
	async function _(a, o) {
		a = N(a);
		let s = String(a);
		if (!(i || r.busy.has(s))) {
			r.busy.add(s), r.error = "";
			try {
				if (![
					"sync_status",
					"retry",
					"manual_payment",
					"auto_payment"
				].includes(o)) throw Error("不支持的任务操作");
				let i = P(r.detail?.item.task_id, a) ? r.detail.item : (await n.detail(a)).item;
				if (ye(i)) throw Error("任务正在执行，请等待当前运行结束");
				if (o !== "sync_status" && !xe(i)) throw Error("远端结果尚未确认，请同步原任务状态，不能重新提交");
				if (o === "auto_payment" && !await (e.confirm ? e.confirm("确认查询并继续此任务已保存的自动支付原单？") : window.confirm("确认继续此任务的自动支付？"))) return;
				let s = await n.action(a, o);
				if (s.accepted !== !0) throw Error(s.error || "操作未接受");
				r.receipt = s, f("任务操作已提交");
				try {
					await t();
				} catch {}
			} catch (e) {
				r.error = X(e), f(r.error);
			} finally {
				r.busy.delete(s);
			}
		}
	}
	async function v(e, t) {
		let i = `link:${e}:${t}`;
		if (!r.busy.has(i)) {
			r.busy.add(i), r.error = "";
			try {
				if (!["extract", "payment"].includes(t)) throw Error("不支持的链接类型");
				let r = await n.links(N(e), t), i = Y(r.url || r.link);
				if (!i) throw Error("服务端未返回有效链接");
				t === "extract" ? await p(i) : window.open(i, "_blank", "noopener,noreferrer");
			} catch (e) {
				r.error = X(e), f(r.error);
			} finally {
				r.busy.delete(i);
			}
		}
	}
	async function y(e, t) {
		let i = `copy:${e}:${t}`;
		if (!r.busy.has(i)) {
			r.busy.add(i);
			try {
				if (t === "at") {
					let t = P(r.detail?.item.task_id, e) ? r.detail : await n.detail(e);
					if (!t.item.account_id) throw Error("任务未记录账号");
					await p((await n.secret(t.item.account_id)).value || "");
				} else if (t === "email") await p((P(r.detail?.item.task_id, e) ? r.detail : await n.detail(e)).item.email || "");
				else throw Error("不支持的复制类型");
			} catch (e) {
				r.error = X(e), f(r.error);
			} finally {
				r.busy.delete(i);
			}
		}
	}
	async function b(e) {
		try {
			await p(e === "qr_data" ? String(r.payment.entry?.qr_data || "") : Y(r.payment.entry?.[e]));
		} catch (e) {
			r.payment.error = X(e);
		}
	}
	async function x(e) {
		try {
			await p(e === "qr_data" ? String(r.nodeA.entry?.qr_data || "") : Y(r.nodeA.entry?.[e]));
		} catch (e) {
			r.nodeA.error = X(e);
		}
	}
	function S() {
		c++, d?.abort(), r.nodeA = {
			entry: null,
			taskId: null,
			loading: !1,
			error: ""
		};
	}
	function C() {
		a++, l?.abort(), S(), r.drawer = !1, r.detail = null, r.detailLoading = !1, r.detailError = "";
	}
	function w() {
		o++, u?.abort(), r.payment = {
			entry: null,
			taskId: null,
			loading: !1,
			error: "",
			open: !1
		};
	}
	function T() {
		C(), w();
	}
	function E() {
		i = !0, T();
	}
	return {
		state: r,
		openDetail: m,
		loadNodeA: h,
		showPaymentEntry: g,
		taskAction: _,
		showLink: v,
		copy: y,
		copyPayment: b,
		copyNodeA: x,
		closeDetail: C,
		closePayment: w,
		closeDialogs: T,
		destroy: E
	};
}
// src/features/extract/ExtractFilters.vue?vue&type=script&setup=true&lang.ts
var Ie = { class: "extract-filter-fields" }, Le = {
	key: 0,
	class: "extract-filter-field"
}, Re = {
	class: "list-filter-options",
	role: "radiogroup",
	"aria-label": "选择提链任务筛选列"
}, ze = [
	"name",
	"value",
	"checked",
	"onChange"
], Q = { class: "extract-filter-field" }, Be = ["value"], Ve = ["aria-label"], He = ["data-extract-option"], Ue = [
	"name",
	"value",
	"checked",
	"disabled",
	"onChange",
	"onClick"
], We = { key: 0 }, Ge = { class: "list-filter-actions" }, Ke = ["disabled"], qe = /*#__PURE__*/ O(/* @__PURE__ */ e({
	__name: "ExtractFilters",
	props: {
		column: {},
		values: {},
		providers: {},
		batches: {},
		counts: {},
		batchBusy: { type: Boolean },
		omitBatch: { type: Boolean },
		open: { type: Boolean }
	},
	emits: ["update:open", "change"],
	setup(e, { emit: r }) {
		let o = {
			query: "账号",
			provider: "平台",
			mode: "模式",
			status: "提链状态",
			batch: "批次"
		}, s = e, l = r, d = g("query"), f = C(() => s.column || d.value), h = C(() => s.values[f.value]);
		function b(e) {
			l("change", f.value, e);
		}
		function w(e, t) {
			t.detail <= 0 || (b(e), l("update:open", !1));
		}
		function T() {
			b(""), l("update:open", !1);
		}
		function D(e) {
			d.value = e;
		}
		let O = C(() => f.value === "provider" ? [{
			value: "",
			label: "全部平台"
		}, ...s.providers.map((e) => ({
			value: e.id,
			label: e.label || e.id
		}))] : f.value === "mode" ? [{
			value: "",
			label: "全部模式"
		}, ...[
			"extract_only",
			"manual_payment",
			"auto_payment"
		].map((e) => ({
			value: e,
			label: de(e)
		}))] : f.value === "status" ? ue.filter(([e]) => {
			let t = s.counts?.[e || "all"];
			return t === void 0 || t > 0 || e === h.value;
		}).map(([e, t]) => ({
			value: e,
			label: t,
			count: s.counts?.[e || "all"]
		})) : f.value === "batch" ? [
			{
				value: "",
				label: "全部任务"
			},
			...h.value && !s.batches.some((e) => String(e.batch_id) === h.value) ? [{
				value: h.value,
				label: `批次 #${h.value}`
			}] : [],
			...s.batches.map((e) => ({
				value: String(e.batch_id),
				label: e.title || `批次 #${e.batch_id}`
			}))
		] : []);
		return (r, s) => (t(), v(z, {
			label: e.column ? o[e.column] : "提链任务",
			"trigger-label": e.column ? o[e.column] : "筛选",
			active: e.column ? !!e.values[e.column] : Object.values(e.values).some(Boolean),
			summary: h.value,
			open: e.open,
			"onUpdate:open": s[3] ||= (e) => l("update:open", e)
		}, {
			default: n(() => [y("div", Ie, [
				e.column ? u("", !0) : (t(), k("div", Le, [s[4] ||= A("筛选列", -1), y("div", Re, [(t(), k(m, null, a(o, (t, n) => i(y("label", {
					key: n,
					class: "list-filter-option"
				}, [y("input", {
					type: "radio",
					name: `extract-column-${t}`,
					value: n,
					checked: d.value === n,
					onChange: (e) => D(n)
				}, null, 40, ze), y("span", null, _(t), 1)], 512), [[E, n !== "batch" || !e.omitBatch]])), 64))])])),
				y("div", Q, [A(_(o[f.value]) + " ", 1), f.value === "query" ? (t(), k("input", {
					key: 0,
					type: "search",
					value: h.value,
					"aria-label": "筛选账号值",
					placeholder: "邮箱或任务号",
					onChange: s[0] ||= (e) => b(e.target.value),
					onKeydown: s[1] ||= p(x((e) => {
						b(e.target.value), l("update:open", !1);
					}, ["prevent"]), ["enter"])
				}, null, 40, Be)) : (t(), k("div", {
					key: 1,
					class: "list-filter-options",
					role: "radiogroup",
					"aria-label": `筛选${o[f.value]}值`
				}, [(t(!0), k(m, null, a(O.value, (n) => (t(), k("label", {
					key: n.value,
					class: S(["list-filter-option", { "is-disabled": e.batchBusy && f.value === "batch" }]),
					"data-extract-option": n.value
				}, [
					y("input", {
						type: "radio",
						name: `extract-${f.value}`,
						value: n.value,
						checked: h.value === n.value,
						disabled: e.batchBusy && f.value === "batch",
						onChange: (e) => b(n.value),
						onClick: (e) => w(n.value, e)
					}, null, 40, Ue),
					y("span", null, _(n.label), 1),
					n.count === void 0 ? u("", !0) : (t(), k("small", We, _(n.count), 1))
				], 10, He))), 128))], 8, Ve))]),
				f.value === "batch" ? c(r.$slots, "default", {}, void 0, !0, 1) : u("", !0),
				y("div", Ge, [y("button", {
					type: "button",
					disabled: !h.value,
					onClick: T
				}, "清除此列", 8, Ke), y("button", {
					type: "button",
					class: "list-filter-primary",
					onClick: s[2] ||= (e) => l("update:open", !1)
				}, "完成")])
			])]),
			_: 3
		}, 8, [
			"label",
			"trigger-label",
			"active",
			"summary",
			"open"
		]));
	}
}), [["__scopeId", "data-v-9a34b2e7"]]), Je = ["aria-busy"], Ye = { class: "ui-list extract-list-panel" }, Xe = {
	class: "ui-list-toolbar extract-count-row",
	"data-extract-count-row": ""
}, Ze = { class: "ui-list-toolbar__main extract-count-main" }, Qe = { class: "ui-list-count extract-count" }, $e = {
	key: 0,
	class: "extract-metrics",
	"aria-label": "提链概况"
}, et = {
	key: 1,
	class: "extract-bulk-actions",
	role: "group",
	"aria-label": "选中提链任务批量操作"
}, tt = { class: "ui-list-bulkbar__count" }, nt = ["disabled"], rt = { class: "ui-list-toolbar__actions extract-count-actions" }, it = {
	key: 0,
	class: "extract-batch-message",
	role: "status"
}, at = {
	key: 1,
	class: "extract-batch-message",
	role: "alert"
}, ot = { class: "extract-mobile-filter" }, st = ["title", "disabled"], ct = ["disabled"], lt = {
	key: 0,
	class: "ui-list-feedback is-error",
	role: "alert"
}, ut = {
	class: "ui-table ui-table--sticky-end extract-table",
	"aria-label": "提链任务"
}, dt = { class: "ui-col-check" }, ft = ["checked"], pt = { class: "ui-col-check" }, mt = [
	"aria-label",
	"checked",
	"onChange"
], ht = { class: "extract-tone" }, gt = { class: "extract-tone-label" }, _t = { key: 0 }, vt = { key: 1 }, yt = { key: 2 }, bt = { class: "ui-row-actions extract-row-actions" }, xt = ["onClick"], St = ["disabled", "onClick"], Ct = { class: "extract-dialog-body" }, wt = { class: "extract-form-grid" }, Tt = ["value"], Et = ["value"], Dt = ["value"], Ot = ["value"], kt = ["value"], At = ["value"], jt = ["max"], Mt = { class: "extract-hint" }, Nt = { role: "status" }, Pt = {
	key: 0,
	class: "error",
	role: "alert"
}, Ft = ["disabled"], It = ["disabled"], Lt = { class: "extract-dialog-body" }, Rt = {
	key: 0,
	role: "status"
}, zt = {
	key: 1,
	class: "error",
	role: "alert"
}, Bt = {
	class: "extract-detail-actions",
	role: "group",
	"aria-label": "任务操作"
}, Vt = ["disabled"], Ht = ["disabled"], Ut = ["disabled"], Wt = { class: "extract-facts" }, Gt = {
	key: 0,
	"aria-label": "阶段证据"
}, Kt = {
	key: 1,
	class: "extract-facts"
}, qt = {
	key: 2,
	class: "notice"
}, Jt = {
	class: "extract-node-a",
	"data-extract-node-a": ""
}, Yt = {
	key: 0,
	role: "status"
}, Xt = {
	key: 1,
	role: "alert"
}, Zt = { class: "extract-detail-actions" }, Qt = ["href"], $t = ["onClick"], en = ["src"], tn = { key: 1 }, nn = { key: 2 }, rn = { key: 3 }, an = { key: 3 }, on = { class: "extract-timeline" }, sn = { key: 0 }, cn = { key: 0 }, ln = {
	key: 4,
	"data-extract-history": ""
}, un = { "data-extract-run-outcome": "" }, dn = { class: "extract-dialog-body" }, fn = {
	key: 0,
	role: "status"
}, pn = {
	key: 0,
	class: "error",
	role: "alert"
}, mn = { class: "extract-facts" }, hn = { class: "extract-detail-actions" }, gn = ["href"], _n = ["onClick"], vn = { key: 1 }, yn = ["src"], bn = { key: 1 }, xn = { key: 1 }, Sn = /*#__PURE__*/ O(/* @__PURE__ */ e({
	__name: "ExtractWorkbench",
	props: { deps: {} },
	setup(e, { expose: s }) {
		let c = e.deps || {}, p = Ne(c), w = Pe(c, () => p.load({ force: !0 })), E = Fe(c, () => p.load({ force: !0 })), O = g(c.visible !== !1), j = g(!1), M = g(), N = g(), P = g(), F = p.state.query, I = C(() => p.state.selected);
		C(() => Math.max(1, Math.ceil(p.state.total / F.size)));
		let L = C(() => p.state.config?.providers || w.state.config?.providers || []), ee = g(), z = 0, B = C(() => p.state.items.length > 0 && p.state.items.every((e) => I.value.has(String(e.task_id))));
		te(M, () => j.value, () => O.value), te(N, () => !!E.state.drawer, () => O.value), te(P, () => !!E.state.payment.open, () => O.value);
		let V = g(null), H = C(() => ({
			query: F.query,
			provider: F.provider,
			mode: F.mode,
			status: F.status,
			batch: F.batch
		})), oe = {
			query: "账号",
			provider: "平台",
			mode: "模式",
			status: "提链状态",
			batch: "批次"
		}, se = C(() => Object.entries(H.value).filter(([, e]) => e).map(([e, t]) => ({
			key: e,
			label: `${oe[e]}：${e === "provider" ? L.value.find((e) => e.id === t)?.label || G(t) : e === "mode" ? de(t) : e === "status" ? ue.find((e) => e[0] === t)?.[1] || t : e === "batch" ? p.state.batchDetail?.title || `#${t}` : t}`,
			removeLabel: `清除${oe[e]}筛选`
		})));
		function U(e, t) {
			V.value = null, e === "batch" ? On(t) : (F[e] = t, F.page = 1, Dn());
		}
		function K() {
			Object.assign(F, {
				query: "",
				provider: "",
				mode: "",
				status: "",
				page: 1
			}), On("");
		}
		function fe(e) {
			F.page = e, Dn();
		}
		function pe(e) {
			F.page = 1, F.size = e, Dn();
		}
		let _e = C(() => p.state.batchDetail?.title || `批次 #${F.batch}`);
		function be(e) {
			p.loadBatchPage(e);
		}
		let J = C(() => [...L.value, ...(p.state.config?.unavailable_providers || []).filter((e) => !L.value.some((t) => t.id === e.id)).map((e) => ({
			...e,
			label: `${e.label || G(e.id)}（已停用）`
		}))]), X = C(() => L.value.find((e) => e.id === w.state.provider)), Z = C(() => E.state.detail?.item), Ee = C(() => Y(E.state.payment.entry?.payment_page_url)), Oe = C(() => Y(E.state.payment.entry?.payment_url)), Ae = g(0), je = g(!1), Me = C(() => Ce(E.state.nodeA.entry || {}));
		r(() => E.state.nodeA.entry, () => {
			Ae.value = 0, je.value = !1;
		});
		function Ie() {
			Ae.value + 1 < Me.value.length ? Ae.value++ : je.value = !0;
		}
		let Le = g(0), Re = g(!1), ze = g(Date.now()), Q;
		r(() => E.state.payment.open, (e) => {
			Q && clearInterval(Q), Q = void 0, e && (ze.value = Date.now(), Q = setInterval(() => {
				ze.value = Date.now();
			}, 1e3));
		}), b(() => {
			Q && clearInterval(Q);
		});
		let Be = C(() => Ce(E.state.payment.entry || {}));
		function Ve() {
			Le.value + 1 < Be.value.length ? Le.value++ : Re.value = !0;
		}
		async function He(e) {
			Le.value = 0, Re.value = !1, await E.showPaymentEntry(e);
		}
		let Ue = De;
		function We(e) {
			return {
				legacy: "#64748b",
				huanguang: "#7c5cf0",
				anguang: "#0e9aa7",
				lumen: "#377dff",
				lumen_flow: "#377dff"
			}[e || ""] || "#98a2b3";
		}
		function Ge(e) {
			return {
				passed: "success",
				success: "success",
				failed: "danger",
				running: "active",
				queued: "active",
				waiting: "active"
			}[e || ""] || "neutral";
		}
		function Ke(e) {
			return {
				paid: "success",
				succeeded: "success",
				success: "success",
				awaiting_payment: "warning",
				pending: "warning",
				unpaid: "warning",
				pending_payment: "warning",
				processing: "active",
				running: "active",
				failed: "danger",
				expired: "danger",
				cancelled: "danger",
				canceled: "danger"
			}[e || ""] || "neutral";
		}
		function Sn(e) {
			return {
				confirmed: "success",
				plus: "success",
				not_confirmed: "danger",
				checking: "active",
				unavailable: "warning"
			}[e || ""] || "neutral";
		}
		function Cn(e) {
			let t = W(e.status || e.task_status, "状态未记录"), n = e.error_info?.summary || e.error_message || e.error || e.message || "";
			return n ? `${t} · ${n}` : t;
		}
		function wn(e) {
			let t = me(e), n = /^(\d{4}-\d{2}-\d{2})\s+(\d{2}:\d{2}:\d{2})$/.exec(t);
			return n ? {
				text: n[1],
				secondary: n[2],
				full: t
			} : {
				text: t,
				full: t
			};
		}
		function Tn() {
			w.setProvider(w.state.provider);
		}
		function En() {
			ee.value && (ee.value.scrollTop = 0, ee.value.scrollLeft = 0);
		}
		async function Dn(e = {}) {
			let t = e.quiet ? z : ++z;
			await p.load(e), !e.quiet && t === z && O.value && !p.state.error && En();
		}
		async function On(e) {
			let t = ++z;
			await p.switchBatch(e), t === z && O.value && !p.state.error && En();
		}
		function kn(e, t, n) {
			if (e.target !== t || !t) return;
			let r = t.getBoundingClientRect();
			(e.clientX < r.left || e.clientX > r.right || e.clientY < r.top || e.clientY > r.bottom) && n();
		}
		function $() {
			j.value = !1, w.close();
		}
		function An() {
			$(), E.closeDialogs();
		}
		function jn(e) {
			O.value = e, p.setVisible(e), e || (V.value = null, $(), E.closeDialogs());
		}
		function Mn(e) {
			I.value.has(e) ? I.value.delete(e) : I.value.add(e);
		}
		function Nn(e) {
			p.state.items.forEach((t) => e ? I.value.add(String(t.task_id)) : I.value.delete(String(t.task_id)));
		}
		async function Pn() {
			j.value = !0, await w.open(p.state.config || void 0), await w.preview();
		}
		async function Fn() {
			let e = await w.submit();
			e?.batch_id && ($(), await On(e.batch_id));
		}
		async function In() {
			await Dn({ force: !0 });
		}
		return o(() => p.load()), b(() => {
			p.destroy(), w.destroy(), E.destroy();
		}), s({
			load: Dn,
			setVisible: jn,
			openCreate: Pn,
			switchBatch: On,
			openDetail: E.openDetail,
			showPaymentEntry: He,
			taskAction: E.taskAction,
			showLink: E.showLink,
			copy: E.copy,
			copyPayment: E.copyPayment,
			bulkAction: p.bulkAction,
			cancelBatch: p.cancelBatch,
			exportRows: p.exportRows,
			closeDialogs: An
		}), (e, r) => (t(), k("section", {
			class: "extract-page",
			"aria-busy": D(p).state.loading
		}, [
			r[97] ||= y("h1", { class: "ui-sr-only" }, "提链工作台", -1),
			y("div", Ye, [
				y("div", Xe, [y("div", Ze, [
					y("span", Qe, "共 " + _(D(q)(D(p).state.total)) + " 条任务", 1),
					D(p).state.summary ? (t(), k("div", $e, [y("span", null, [r[52] ||= A("今日出链 ", -1), y("strong", null, _(D(q)(D(p).state.summary.today_extracted)), 1)]), y("span", null, [r[53] ||= A("待支付 ", -1), y("strong", null, _(D(q)(D(p).state.summary.awaiting_payment)), 1)])])) : u("", !0),
					I.value.size ? (t(), k("div", et, [
						y("strong", tt, "已选 " + _(I.value.size) + " 项", 1),
						y("button", {
							type: "button",
							class: "ui-button",
							disabled: D(p).state.bulkBusy,
							onClick: r[0] ||= (e) => D(p).bulkAction("sync_status")
						}, "同步原单", 8, nt),
						y("button", {
							type: "button",
							class: "ui-button",
							onClick: r[1] ||= (e) => D(p).bulkAction("links")
						}, "复制支付链接"),
						y("button", {
							type: "button",
							class: "ui-button",
							onClick: r[2] ||= (e) => D(p).exportRows(!1)
						}, "导出选中"),
						y("button", {
							type: "button",
							class: "ui-link",
							onClick: r[3] ||= (e) => D(p).bulkAction("clear")
						}, "清除选择")
					])) : u("", !0),
					l(re, {
						items: se.value,
						onRemove: r[4] ||= (e) => U(e, "")
					}, null, 8, ["items"])
				]), y("div", rt, [
					se.value.length ? (t(), k("button", {
						key: 0,
						type: "button",
						class: "ui-link",
						onClick: K
					}, "清除筛选")) : u("", !0),
					l(qe, {
						column: "batch",
						values: H.value,
						providers: J.value,
						batches: D(p).state.batches,
						"batch-busy": D(p).state.batchLoading,
						open: V.value === "batch",
						"onUpdate:open": r[6] ||= (e) => V.value = e ? "batch" : null,
						onChange: U
					}, {
						default: n(() => [
							D(p).state.batchLoading ? (t(), k("p", it, "正在读取批次…")) : u("", !0),
							D(p).state.auxErrors.batches ? (t(), k("div", at, [r[54] ||= A(" 批次读取失败 ", -1), y("button", {
								type: "button",
								class: "ui-link",
								onClick: r[5] ||= (e) => be(D(p).state.batchPage)
							}, "重试")])) : u("", !0),
							D(p).state.batchTotal > 20 ? (t(), v(ne, {
								key: 2,
								class: "extract-batch-pager",
								label: "提链批次分页",
								page: D(p).state.batchPage,
								size: 20,
								"page-sizes": [20],
								total: D(p).state.batchTotal,
								busy: D(p).state.batchLoading,
								"onUpdate:page": be
							}, null, 8, [
								"page",
								"total",
								"busy"
							])) : u("", !0)
						]),
						_: 1
					}, 8, [
						"values",
						"providers",
						"batches",
						"batch-busy",
						"open"
					]),
					y("span", ot, [l(qe, {
						"omit-batch": "",
						values: H.value,
						providers: J.value,
						batches: D(p).state.batches,
						counts: D(p).state.counts,
						open: V.value === "all",
						"onUpdate:open": r[7] ||= (e) => V.value = e ? "all" : null,
						onChange: U
					}, null, 8, [
						"values",
						"providers",
						"batches",
						"counts",
						"open"
					])]),
					D(F).batch ? (t(), k("button", {
						key: 1,
						type: "button",
						class: "ui-link ui-link--danger extract-cancel",
						title: _e.value,
						disabled: !!D(p).state.cancellingBatch,
						onClick: r[8] ||= (e) => D(p).cancelBatch()
					}, "取消当前批次", 8, st)) : u("", !0),
					y("button", {
						type: "button",
						class: "ui-button",
						onClick: r[9] ||= (e) => D(p).exportRows(!0)
					}, "导出当前筛选"),
					y("button", {
						type: "button",
						class: "ui-button ui-refresh-button",
						disabled: D(p).state.loading,
						onClick: In
					}, _(D(p).state.loading ? "刷新中…" : "刷新"), 9, ct),
					y("button", {
						type: "button",
						class: "ui-button ui-button--primary",
						onClick: Pn
					}, "新建批次")
				])]),
				D(p).state.error ? (t(), k("p", lt, [A(_(D(p).state.error) + " ", 1), y("button", {
					type: "button",
					class: "ui-link",
					onClick: In
				}, "重试")])) : u("", !0),
				y("div", {
					ref_key: "tableScroll",
					ref: ee,
					class: "ui-table-scroll extract-table-wrap",
					role: "region",
					"aria-label": "提链任务表格",
					tabindex: "0"
				}, [y("table", ut, [
					r[60] ||= y("colgroup", null, [
						y("col", { class: "extract-col-check" }),
						y("col", { class: "extract-col-email" }),
						y("col", { class: "extract-col-provider" }),
						y("col", { class: "extract-col-mode" }),
						y("col", { class: "extract-col-preflight" }),
						y("col", { class: "extract-col-status" }),
						y("col", { class: "extract-col-payment" }),
						y("col", { class: "extract-col-plus" }),
						y("col", { class: "extract-col-time" }),
						y("col", { class: "extract-col-actions" })
					], -1),
					y("thead", null, [y("tr", null, [
						y("th", dt, [y("input", {
							type: "checkbox",
							"aria-label": "选择本页提链任务",
							checked: B.value,
							onChange: r[10] ||= (e) => Nn(e.target.checked)
						}, null, 40, ft)]),
						(t(), k(m, null, a([
							"query",
							"provider",
							"mode"
						], (e) => y("th", { key: e }, [l(qe, {
							column: e,
							values: H.value,
							providers: J.value,
							batches: D(p).state.batches,
							counts: D(p).state.counts,
							open: V.value === e,
							"onUpdate:open": (t) => V.value = t ? e : null,
							onChange: U
						}, null, 8, [
							"column",
							"values",
							"providers",
							"batches",
							"counts",
							"open",
							"onUpdate:open"
						])])), 64)),
						r[55] ||= y("th", null, "准备", -1),
						y("th", null, [l(qe, {
							column: "status",
							values: H.value,
							providers: J.value,
							batches: D(p).state.batches,
							counts: D(p).state.counts,
							open: V.value === "status",
							"onUpdate:open": r[11] ||= (e) => V.value = e ? "status" : null,
							onChange: U
						}, null, 8, [
							"values",
							"providers",
							"batches",
							"counts",
							"open"
						])]),
						r[56] ||= y("th", null, "支付", -1),
						r[57] ||= y("th", null, "Plus", -1),
						r[58] ||= y("th", null, "更新时间", -1),
						r[59] ||= y("th", null, "操作", -1)
					])]),
					y("tbody", null, [(t(!0), k(m, null, a(D(p).state.items, (e) => (t(), k("tr", {
						key: String(e.task_id),
						class: S({ "is-selected": I.value.has(String(e.task_id)) })
					}, [
						y("td", pt, [y("input", {
							type: "checkbox",
							"aria-label": `选择提链任务 ${e.task_id}`,
							checked: I.value.has(String(e.task_id)),
							onChange: (t) => Mn(String(e.task_id))
						}, null, 40, mt)]),
						y("td", null, [l(R, {
							text: e.email || "账号未记录",
							secondary: `#${e.task_id}`
						}, null, 8, ["text", "secondary"])]),
						y("td", null, [l(R, {
							text: D(G)(e.provider_id),
							secondary: e.link_type || void 0,
							title: `${D(G)(e.provider_id)}${e.link_type ? " · " + e.link_type : ""}`
						}, {
							default: n(() => [y("span", ht, [y("i", {
								style: h({ background: We(e.provider_id) }),
								"aria-hidden": "true"
							}, null, 4), y("span", gt, _(D(G)(e.provider_id)), 1)])]),
							_: 2
						}, 1032, [
							"text",
							"secondary",
							"title"
						])]),
						y("td", null, [l(R, {
							text: D(de)(e.mode),
							secondary: D(ve)(e) || void 0
						}, null, 8, ["text", "secondary"])]),
						y("td", null, [l(R, {
							text: D(W)(e.preflight_status, "未开始"),
							tone: Ge(e.preflight_status)
						}, null, 8, ["text", "tone"])]),
						y("td", null, [l(ae, {
							"data-extract-result": "",
							label: D(Ue)(e).label,
							tone: D(Ue)(e).tone,
							title: D(Se)(e).detail
						}, {
							details: n(() => [
								y("p", null, _(D(Se)(e).label), 1),
								y("p", null, _(D(Se)(e).detail), 1),
								e.message ? (t(), k("p", _t, _(e.message), 1)) : u("", !0),
								e.error ? (t(), k("p", vt, _(e.error), 1)) : u("", !0),
								e.progress?.label ? (t(), k("p", yt, _(e.progress.label), 1)) : u("", !0)
							]),
							_: 2
						}, 1032, [
							"label",
							"tone",
							"title"
						])]),
						y("td", null, [l(R, {
							text: D(W)(e.payment_phase || e.payment_status, "—"),
							tone: Ke(e.payment_phase || e.payment_status)
						}, null, 8, ["text", "tone"])]),
						y("td", null, [l(R, {
							text: D(W)(e.plus_state || e.plus_status, "未核验"),
							tone: Sn(e.plus_state || e.plus_status)
						}, null, 8, ["text", "tone"])]),
						y("td", null, [l(R, {
							class: "ui-time extract-time-cell",
							text: wn(e.updated_at || e.created_at).text,
							secondary: wn(e.updated_at || e.created_at).secondary,
							title: wn(e.updated_at || e.created_at).full
						}, null, 8, [
							"text",
							"secondary",
							"title"
						])]),
						y("td", null, [y("div", bt, [y("button", {
							type: "button",
							class: "ui-link",
							onClick: (t) => D(E).openDetail(e.task_id)
						}, "详情", 8, xt), y("button", {
							type: "button",
							class: "ui-link",
							disabled: !(e.has_payment_entry || e.has_payment_link || e.has_qr),
							onClick: (t) => He(e.task_id)
						}, "支付入口", 8, St)])])
					], 2))), 128)), D(p).state.items.length ? u("", !0) : (t(), v(ie, {
						key: 0,
						colspan: 10,
						loading: D(p).state.loading,
						error: D(p).state.error ? " " : "",
						"loading-title": "正在读取任务…",
						"error-title": "任务读取失败",
						title: se.value.length ? "没有符合筛选条件的任务" : "暂无提链任务"
					}, null, 8, [
						"loading",
						"error",
						"title"
					]))])
				])], 512),
				l(ne, {
					class: "extract-task-pager",
					label: "提链任务分页",
					page: D(F).page,
					size: D(F).size,
					total: D(p).state.total,
					busy: D(p).state.loading,
					"onUpdate:page": fe,
					"onUpdate:size": pe
				}, null, 8, [
					"page",
					"size",
					"total",
					"busy"
				])
			]),
			y("dialog", {
				ref_key: "createDialog",
				ref: M,
				class: "extract-dialog",
				"aria-labelledby": "extract-create-title",
				onCancel: x($, ["prevent"]),
				onClose: $,
				onClick: r[32] ||= (e) => kn(e, M.value, $)
			}, [
				y("header", null, [r[61] ||= y("h2", { id: "extract-create-title" }, "新建提链批次", -1), y("button", {
					type: "button",
					class: "ui-button",
					onClick: $
				}, "关闭")]),
				y("div", Ct, [
					y("div", wt, [
						y("label", null, [r[62] ||= A("批次名称", -1), i(y("input", { "onUpdate:modelValue": r[12] ||= (e) => D(w).state.title = e }, null, 512), [[T, D(w).state.title]])]),
						y("label", null, [r[63] ||= A("账号搜索", -1), i(y("input", {
							"onUpdate:modelValue": r[13] ||= (e) => D(w).state.filters.query = e,
							onInput: r[14] ||= (...e) => D(w).invalidate && D(w).invalidate(...e)
						}, null, 544), [[T, D(w).state.filters.query]])]),
						y("label", null, [r[65] ||= A("来源", -1), i(y("select", {
							"onUpdate:modelValue": r[15] ||= (e) => D(w).state.filters.source = e,
							onChange: r[16] ||= (...e) => D(w).invalidate && D(w).invalidate(...e)
						}, [r[64] ||= y("option", { value: "" }, "全部来源", -1), (t(!0), k(m, null, a(D(c).accountSources || {}, (e, n) => (t(), k("option", {
							key: n,
							value: n
						}, _(e), 9, Tt))), 128))], 544), [[d, D(w).state.filters.source]])]),
						y("label", null, [r[66] ||= A("注册日期从", -1), i(y("input", {
							"onUpdate:modelValue": r[17] ||= (e) => D(w).state.filters.date_from = e,
							type: "date",
							onChange: r[18] ||= (...e) => D(w).invalidate && D(w).invalidate(...e)
						}, null, 544), [[T, D(w).state.filters.date_from]])]),
						y("label", null, [r[67] ||= A("注册日期至", -1), i(y("input", {
							"onUpdate:modelValue": r[19] ||= (e) => D(w).state.filters.date_to = e,
							type: "date",
							onChange: r[20] ||= (...e) => D(w).invalidate && D(w).invalidate(...e)
						}, null, 544), [[T, D(w).state.filters.date_to]])]),
						y("label", null, [r[69] ||= A("提链状态", -1), i(y("select", {
							"onUpdate:modelValue": r[21] ||= (e) => D(w).state.filters.extract_status = e,
							onChange: r[22] ||= (...e) => D(w).invalidate && D(w).invalidate(...e)
						}, [...r[68] ||= [f("<option value=\"not_succeeded\" data-v-3bc12b5d>未成功提链</option><option value=\"all\" data-v-3bc12b5d>全部可用账号</option><option value=\"failed\" data-v-3bc12b5d>失败</option><option value=\"never\" data-v-3bc12b5d>从未提链</option><option value=\"success\" data-v-3bc12b5d>已成功提链</option>", 5)]], 544), [[d, D(w).state.filters.extract_status]])]),
						y("label", null, [r[70] ||= A("套餐优惠", -1), i(y("select", {
							"onUpdate:modelValue": r[23] ||= (e) => D(w).state.filters.promotion = e,
							onChange: r[24] ||= (...e) => D(w).invalidate && D(w).invalidate(...e)
						}, [(t(!0), k(m, null, a(D(le), (e, n) => (t(), k("option", {
							key: n,
							value: n
						}, _(e), 9, Et))), 128))], 544), [[d, D(w).state.filters.promotion]])]),
						y("label", null, [r[71] ||= A("本批运行数量", -1), i(y("input", {
							"onUpdate:modelValue": r[25] ||= (e) => D(w).state.limit = e,
							type: "number",
							min: "1",
							max: "5000",
							step: "1",
							onInput: r[26] ||= (...e) => D(w).invalidate && D(w).invalidate(...e)
						}, null, 544), [[
							T,
							D(w).state.limit,
							void 0,
							{ number: !0 }
						]])]),
						y("label", null, [r[72] ||= A("平台", -1), i(y("select", {
							"onUpdate:modelValue": r[27] ||= (e) => D(w).state.provider = e,
							onChange: Tn
						}, [(t(!0), k(m, null, a(L.value, (e) => (t(), k("option", {
							key: e.id,
							value: e.id
						}, _(e.label || D(G)(e.id)), 9, Dt))), 128)), (t(!0), k(m, null, a(D(w).state.config?.unavailable_providers || [], (e) => (t(), k("option", {
							key: e.id,
							value: e.id,
							disabled: ""
						}, _(e.label || D(G)(e.id)) + "（" + _(e.unavailable_reason || "已停用") + "）", 9, Ot))), 128))], 544), [[d, D(w).state.provider]])]),
						y("label", null, [r[73] ||= A("模式", -1), i(y("select", { "onUpdate:modelValue": r[28] ||= (e) => D(w).state.mode = e }, [(t(!0), k(m, null, a(D(he)(X.value), (e) => (t(), k("option", {
							key: e,
							value: e
						}, _(D(de)(e)), 9, kt))), 128))], 512), [[d, D(w).state.mode]])]),
						y("label", null, [r[74] ||= A("链接类型", -1), i(y("select", { "onUpdate:modelValue": r[29] ||= (e) => D(w).state.type = e }, [(t(!0), k(m, null, a(D(ge)(X.value), (e) => (t(), k("option", {
							key: e,
							value: e
						}, _(D(ce)[e] || e), 9, At))), 128))], 512), [[d, D(w).state.type]])]),
						y("label", null, [r[75] ||= A("并发", -1), i(y("input", {
							"onUpdate:modelValue": r[30] ||= (e) => D(w).state.workers = e,
							type: "number",
							min: "1",
							max: D(w).workersMax(),
							step: "1"
						}, null, 8, jt), [[
							T,
							D(w).state.workers,
							void 0,
							{ number: !0 }
						]])])
					]),
					y("p", Mt, _(D(Te)(D(w).state.filters.promotion)), 1),
					y("p", Nt, _(D(w).state.feedback), 1),
					D(w).state.error ? (t(), k("p", Pt, _(D(w).state.error), 1)) : u("", !0)
				]),
				y("footer", null, [
					y("button", {
						type: "button",
						class: "ui-button",
						disabled: D(w).state.loading || D(w).state.creating,
						onClick: r[31] ||= (...e) => D(w).preview && D(w).preview(...e)
					}, "刷新匹配数量", 8, Ft),
					y("button", {
						type: "button",
						class: "ui-button ui-button--primary primary",
						disabled: D(w).state.creating || !D(w).state.preview?.selected_count,
						onClick: Fn
					}, "创建并运行（" + _(D(w).state.preview?.selected_count || 0) + "）", 9, It),
					y("button", {
						type: "button",
						class: "ui-button",
						onClick: $
					}, "取消")
				])
			], 544),
			y("dialog", {
				ref_key: "detailDialog",
				ref: N,
				class: "extract-dialog",
				"aria-labelledby": "extract-detail-title",
				onCancel: r[44] ||= x((...e) => D(E).closeDetail && D(E).closeDetail(...e), ["prevent"]),
				onClick: r[45] ||= (e) => kn(e, N.value, D(E).closeDetail)
			}, [
				y("header", null, [r[76] ||= y("h2", { id: "extract-detail-title" }, "任务详情", -1), y("button", {
					type: "button",
					class: "ui-button",
					onClick: r[33] ||= (...e) => D(E).closeDetail && D(E).closeDetail(...e)
				}, "关闭")]),
				y("div", Lt, [
					D(E).state.detailLoading ? (t(), k("p", Rt, "正在读取任务详情…")) : u("", !0),
					D(E).state.detailError ? (t(), k("p", zt, _(D(E).state.detailError), 1)) : u("", !0),
					Z.value ? (t(), k(m, { key: 2 }, [
						y("h3", null, _(Z.value.email || "账号未记录") + " · #" + _(Z.value.task_id), 1),
						y("div", Bt, [
							y("button", {
								type: "button",
								class: "ui-button",
								disabled: D(ye)(Z.value),
								onClick: r[34] ||= (e) => D(E).taskAction(Z.value.task_id, "sync_status")
							}, "同步状态", 8, Vt),
							y("button", {
								type: "button",
								class: "ui-button",
								disabled: !D(xe)(Z.value),
								onClick: r[35] ||= (e) => D(E).taskAction(Z.value.task_id, "retry")
							}, "重跑", 8, Ht),
							Z.value.mode === "auto_payment" && Z.value.payment_status !== "paid" ? (t(), k("button", {
								key: 0,
								type: "button",
								class: "ui-button",
								disabled: D(ye)(Z.value),
								onClick: r[36] ||= (e) => D(E).taskAction(Z.value.task_id, "auto_payment")
							}, "查询自动支付", 8, Ut)) : u("", !0),
							y("button", {
								type: "button",
								class: "ui-button",
								onClick: r[37] ||= (e) => D(E).copy(Z.value.task_id, "email")
							}, "复制邮箱"),
							Z.value.account_id ? (t(), k("button", {
								key: 1,
								type: "button",
								class: "ui-button",
								onClick: r[38] ||= (e) => D(E).copy(Z.value.task_id, "at")
							}, "复制 AT")) : u("", !0),
							Z.value.has_extract_link ? (t(), k("button", {
								key: 2,
								type: "button",
								class: "ui-button",
								onClick: r[39] ||= (e) => D(E).showLink(Z.value.task_id, "extract")
							}, "复制提链链接")) : u("", !0),
							Z.value.has_payment_entry || Z.value.has_payment_link || Z.value.has_qr ? (t(), k("button", {
								key: 3,
								type: "button",
								class: "ui-button ui-button--primary",
								onClick: r[40] ||= (e) => He(Z.value.task_id)
							}, "读取支付入口")) : u("", !0)
						]),
						y("p", null, _(D(G)(Z.value.provider_id)) + " · " + _(D(de)(Z.value.mode)) + _(D(ve)(Z.value)), 1),
						y("p", null, _(D(Se)(Z.value).label) + " · " + _(D(Se)(Z.value).detail), 1),
						y("dl", Wt, [
							y("div", null, [r[77] ||= y("dt", null, "准备", -1), y("dd", null, _(D(W)(Z.value.preflight_status, "未开始")), 1)]),
							y("div", null, [r[78] ||= y("dt", null, "提链", -1), y("dd", null, _(D(W)(Z.value.extraction_status)), 1)]),
							y("div", null, [r[79] ||= y("dt", null, "支付", -1), y("dd", null, _(D(W)(Z.value.payment_status)), 1)]),
							y("div", null, [r[80] ||= y("dt", null, "本地 Plus 到账核验", -1), y("dd", null, _(D(W)(Z.value.plus_status, "未核验")), 1)])
						]),
						Z.value.stages ? (t(), k("section", Gt, [r[81] ||= y("h3", null, "执行阶段", -1), (t(!0), k(m, null, a(Z.value.stages, (e, n) => (t(), k("div", {
							key: n,
							class: "extract-stage"
						}, [
							y("strong", null, _({
								prepare: "准备",
								run: "运行",
								verify: "核验"
							}[n] || n), 1),
							A(" · " + _(D(W)(e?.state || e?.status)) + " ", 1),
							y("span", null, _(e?.step), 1)
						]))), 128))])) : u("", !0),
						Z.value.payment_order ? (t(), k("dl", Kt, [
							y("div", null, [r[82] ||= y("dt", null, "支付订单", -1), y("dd", null, _(Z.value.payment_order.remote_order_id || "等待平台回执"), 1)]),
							y("div", null, [r[83] ||= y("dt", null, "支付提交", -1), y("dd", null, _(Z.value.payment_order.submission_state || "响应缺失"), 1)]),
							y("div", null, [r[84] ||= y("dt", null, "支付状态", -1), y("dd", null, _(D(W)(Z.value.payment_order.payment_state, "支付响应缺失")), 1)])
						])) : u("", !0),
						Z.value.reconcile_halt?.halted ? (t(), k("p", qt, _(Z.value.reconcile_halt.label || "已停止自动续查") + " · " + _(Z.value.reconcile_halt.reason), 1)) : u("", !0),
						y("section", Jt, [r[85] ||= y("h3", null, [A("支付凭据与二维码 "), y("small", { style: {
							"font-weight": "500",
							"font-size": "12px",
							color: "var(--ui-color-text-secondary)",
							"margin-left": "6px"
						} }, "支付入口与二维码凭据")], -1), D(E).state.nodeA.loading ? (t(), k("p", Yt, "读取支付入口中…")) : D(E).state.nodeA.error ? (t(), k("div", Xt, [y("p", null, _(D(E).state.nodeA.error), 1), y("button", {
							type: "button",
							class: "ui-button",
							onClick: r[41] ||= (e) => D(E).loadNodeA(Z.value.task_id)
						}, "重新读取支付入口")])) : D(E).state.nodeA.entry ? (t(), k(m, { key: 2 }, [
							y("p", null, "金额 " + _(D(E).state.nodeA.entry.amount ?? "平台未返回") + " " + _(D(E).state.nodeA.entry.currency || "") + " · 有效期 " + _(D(E).state.nodeA.entry.expires_at ? D(me)(D(E).state.nodeA.entry.expires_at) : "平台未返回"), 1),
							y("div", Zt, [(t(), k(m, null, a(["payment_page_url", "payment_url"], (e) => (t(), k(m, { key: e }, [D(Y)(D(E).state.nodeA.entry[e]) ? (t(), k(m, { key: 0 }, [y("a", {
								href: D(Y)(D(E).state.nodeA.entry[e]),
								target: "_blank",
								rel: "noopener noreferrer"
							}, "打开" + _(e === "payment_page_url" ? "支付页面" : "支付入口"), 9, Qt), y("button", {
								type: "button",
								class: "ui-button",
								onClick: (t) => D(E).copyNodeA(e)
							}, "复制" + _(e === "payment_page_url" ? "支付页面" : "支付入口"), 9, $t)], 64)) : u("", !0)], 64))), 64)), D(E).state.nodeA.entry.qr_data ? (t(), k("button", {
								key: 0,
								type: "button",
								class: "ui-button",
								onClick: r[42] ||= (e) => D(E).copyNodeA("qr_data")
							}, "复制二维码内容")) : u("", !0)]),
							Me.value.length && !je.value ? (t(), k("img", {
								key: 0,
								src: Me.value[Ae.value],
								width: "208",
								height: "208",
								alt: "支付二维码",
								referrerpolicy: "no-referrer",
								onError: Ie
							}, null, 40, en)) : je.value ? (t(), k("p", tn, "二维码图片加载失败，可使用支付链接或二维码原文。")) : u("", !0),
							D(E).state.nodeA.entry.qr_data ? (t(), k("pre", nn, _(D(E).state.nodeA.entry.qr_data), 1)) : u("", !0)
						], 64)) : (t(), k("p", rn, "这一步还没有支付入口"))]),
						Z.value.remote_raw ? (t(), k("details", an, [r[86] ||= y("summary", null, "平台原文", -1), y("pre", null, _(typeof Z.value.remote_raw == "object" ? JSON.stringify(Z.value.remote_raw, null, 2) : Z.value.remote_raw), 1)])) : u("", !0),
						y("section", null, [
							r[87] ||= y("h3", null, "执行时间线", -1),
							y("ol", on, [(t(!0), k(m, null, a(D(E).state.detail?.events || [], (e, n) => (t(), k("li", { key: n }, [
								y("strong", null, _(e.label || e.stage || "事件"), 1),
								A(" · " + _(D(W)(e.status, "")) + " · " + _(D(me)(e.at || e.created_at || e.time)), 1),
								e.message ? (t(), k("p", sn, _(e.message), 1)) : u("", !0)
							]))), 128))]),
							D(E).state.detail?.events?.length ? u("", !0) : (t(), k("p", cn, "暂无阶段事件"))
						]),
						D(E).state.detail?.history?.length ? (t(), k("details", ln, [y("summary", null, "历史运行 " + _(D(E).state.detail.history.length) + " 次", 1), (t(!0), k(m, null, a(D(E).state.detail.history, (e, n) => (t(), k("article", { key: String(e.run_id || n) }, [
							y("h4", null, "运行 #" + _(e.run_id || n + 1), 1),
							y("p", un, _(Cn(e)), 1),
							y("pre", null, _(JSON.stringify(e, null, 2)), 1)
						]))), 128))])) : u("", !0),
						y("details", null, [r[88] ||= y("summary", null, "完整任务记录", -1), y("pre", null, _(JSON.stringify(Z.value, null, 2)), 1)])
					], 64)) : u("", !0)
				]),
				y("footer", null, [y("button", {
					type: "button",
					class: "ui-button",
					onClick: r[43] ||= (...e) => D(E).closeDetail && D(E).closeDetail(...e)
				}, "关闭")])
			], 544),
			y("dialog", {
				ref_key: "paymentDialog",
				ref: P,
				class: "extract-dialog",
				"aria-labelledby": "extract-payment-title",
				onCancel: r[50] ||= x((...e) => D(E).closePayment && D(E).closePayment(...e), ["prevent"]),
				onClick: r[51] ||= (e) => kn(e, P.value, D(E).closePayment)
			}, [
				y("header", null, [r[89] ||= y("h2", { id: "extract-payment-title" }, "支付入口", -1), y("button", {
					type: "button",
					class: "ui-button",
					onClick: r[46] ||= (...e) => D(E).closePayment && D(E).closePayment(...e)
				}, "关闭")]),
				y("div", dn, [D(E).state.payment.loading ? (t(), k("p", fn, "读取中…")) : (t(), k(m, { key: 1 }, [D(E).state.payment.error ? (t(), k("div", pn, [y("p", null, _(D(E).state.payment.error), 1), y("button", {
					type: "button",
					class: "ui-button",
					onClick: r[47] ||= (e) => He(D(E).state.payment.taskId)
				}, "重新读取")])) : u("", !0), D(E).state.payment.entry ? (t(), k(m, { key: 1 }, [
					y("dl", mn, [
						y("div", null, [r[90] ||= y("dt", null, "金额", -1), y("dd", null, _(D(E).state.payment.entry.amount ?? "平台未返回") + " " + _(D(E).state.payment.entry.currency || ""), 1)]),
						y("div", null, [r[91] ||= y("dt", null, "平台支付状态", -1), y("dd", null, _(D(we)(D(E).state.payment.entry.payment_status)), 1)]),
						y("div", null, [r[92] ||= y("dt", null, "平台 Plus 核验", -1), y("dd", null, _(D(we)(D(E).state.payment.entry.platform_plus_status, !0)), 1)]),
						y("div", null, [r[93] ||= y("dt", null, "有效期至", -1), y("dd", null, _(D(E).state.payment.entry.expires_at ? `${D(me)(D(E).state.payment.entry.expires_at)} · ${D(ke)(D(E).state.payment.entry.expires_at, ze.value)}` : "平台未返回"), 1)])
					]),
					r[96] ||= y("p", { class: "extract-hint" }, "平台 Plus 状态供参考，本地到账以任务中的“Plus 到账核验”为准。", -1),
					(t(), k(m, null, a(["payment_page_url", "payment_url"], (e) => y("section", { key: e }, [y("h3", null, _(e === "payment_page_url" ? "支付页面" : "支付入口"), 1), (e === "payment_page_url" ? Ee.value : Oe.value) ? (t(), k(m, { key: 0 }, [y("div", hn, [y("a", {
						href: e === "payment_page_url" ? Ee.value : Oe.value,
						target: "_blank",
						rel: "noopener noreferrer"
					}, "打开", 8, gn), y("button", {
						type: "button",
						class: "ui-button",
						onClick: (t) => D(E).copyPayment(e)
					}, "复制", 8, _n)]), y("pre", null, _(e === "payment_page_url" ? Ee.value : Oe.value), 1)], 64)) : (t(), k("p", vn, "平台未返回"))])), 64)),
					y("section", null, [r[94] ||= y("h3", null, "支付二维码", -1), Be.value.length && !Re.value ? (t(), k("img", {
						key: 0,
						src: Be.value[Le.value],
						width: "208",
						height: "208",
						alt: "平台返回的支付二维码",
						referrerpolicy: "no-referrer",
						onError: Ve
					}, null, 40, yn)) : (t(), k("p", bn, _(Re.value ? "二维码图片加载失败。" : "平台未返回二维码图片。") + "可使用支付链接或复制下方二维码原文。", 1))]),
					y("section", null, [r[95] ||= y("h3", null, "二维码原文", -1), D(E).state.payment.entry.qr_data ? (t(), k(m, { key: 0 }, [y("button", {
						type: "button",
						class: "ui-button",
						onClick: r[48] ||= (e) => D(E).copyPayment("qr_data")
					}, "复制二维码内容"), y("pre", null, _(D(E).state.payment.entry.qr_data), 1)], 64)) : (t(), k("p", xn, "平台未返回"))])
				], 64)) : u("", !0)], 64))]),
				y("footer", null, [y("button", {
					type: "button",
					class: "ui-button",
					onClick: r[49] ||= (...e) => D(E).closePayment && D(E).closePayment(...e)
				}, "关闭")])
			], 544)
		], 8, Je));
	}
}), [["__scopeId", "data-v-3bc12b5d"]]);
// src/features/extract/useExtractStats.ts
function Cn(e = {}) {
	let t = e.api || H(e), n = s({
		days: 30,
		provider: "",
		data: null,
		scope: "",
		error: "",
		loading: !1,
		visible: e.visible !== !1,
		providers: { ...oe }
	}), r = !1, i = 0, a, o = null, c = () => !r && n.visible && !document.hidden;
	async function l() {
		if (!c()) return;
		let r = ++i, s = `${n.days}:${n.provider}`, l = o?.scope === s ? o.data : null;
		a?.abort(), a = new AbortController(), n.loading = !0, n.error = "", n.data = l;
		try {
			let l = await t.analytics(n.days, n.provider, a.signal);
			if (r !== i || !c()) return;
			n.data = l, n.scope = s, o = {
				scope: s,
				data: l
			};
			for (let e of l.providers || []) e.provider_id && (n.providers[e.provider_id] = oe[e.provider_id] || e.provider_id);
			e.onReady?.();
		} catch (e) {
			r === i && c() && (n.error = X(e), n.data = l);
		} finally {
			r === i && (n.loading = !1);
		}
	}
	function u() {
		i++, a?.abort(), n.loading = !1;
	}
	function d(e) {
		n.visible = e, e ? l() : u();
	}
	function f() {
		document.hidden ? u() : n.visible && l();
	}
	document.addEventListener("visibilitychange", f);
	function p() {
		r = !0, u(), document.removeEventListener("visibilitychange", f);
	}
	return {
		state: n,
		load: l,
		setVisible: d,
		destroy: p
	};
}
// src/features/extract/ExtractStats.vue?vue&type=script&setup=true&lang.ts
var wn = ["aria-busy"], Tn = { class: "es-controls" }, En = {
	class: "es-periods",
	role: "group",
	"aria-label": "统计时间范围"
}, Dn = [
	"data-extract-stats-days",
	"aria-pressed",
	"onClick"
], On = ["value"], kn = ["disabled"], $ = {
	class: "es-updated",
	role: "status"
}, An = {
	key: 0,
	class: "es-notice",
	role: "alert"
}, jn = {
	key: 1,
	class: "es-empty",
	role: "status"
}, Mn = {
	class: "es-today",
	"aria-label": "今日与当前"
}, Nn = { class: "es-scope" }, Pn = { class: "es-metrics" }, Fn = { class: "es-summary-grid" }, In = { class: "es-panel" }, Ln = { class: "es-conversion" }, Rn = { class: "es-panel" }, zn = { class: "es-state-grid" }, Bn = { class: "es-current" }, Vn = { class: "es-chart-grid" }, Hn = { class: "es-panel es-trend" }, Un = { class: "es-legend" }, Wn = {
	viewBox: "0 0 880 242",
	role: "img",
	"aria-label": "每日提链任务、出链和支付趋势"
}, Gn = ["y1", "y2"], Kn = ["y"], qn = ["x"], Jn = ["d"], Yn = ["cx", "cy"], Xn = {
	key: 1,
	class: "es-empty"
}, Zn = {
	key: 2,
	class: "es-daily-data"
}, Qn = { class: "es-table-scroll" }, $n = { "aria-label": "每日趋势数据" }, er = { class: "es-panel" }, tr = { class: "es-panel-header" }, nr = {
	key: 0,
	class: "es-failures"
}, rr = {
	class: "es-failure-track",
	"aria-hidden": "true"
}, ir = {
	key: 1,
	class: "es-empty"
}, ar = { class: "es-panel" }, or = {
	key: 0,
	class: "es-table-scroll",
	tabindex: "0",
	"aria-label": "平台统计，可左右滚动"
}, sr = { class: "es-provider-table" }, cr = ["title"], lr = ["title"], ur = {
	key: 1,
	class: "es-empty"
}, dr = { class: "es-panel" }, fr = {
	key: 0,
	class: "es-modes"
}, pr = {
	class: "es-mode-track",
	"aria-hidden": "true"
}, mr = {
	key: 1,
	class: "es-empty"
}, hr = /*#__PURE__*/ O(/* @__PURE__ */ e({
	__name: "ExtractStats",
	props: { deps: {} },
	setup(e, { expose: n }) {
		let r = Cn(e.deps || {}), { state: s } = r, c = C(() => s.data), l = C(() => c.value?.totals || {}), f = C(() => c.value?.current || {}), p = C(() => c.value?.daily || []), g = C(() => p.value.at(-1) || {}), v = C(() => Object.entries(s.providers).filter(([e]) => e !== "lumen")), x = C(() => (c.value?.failures || []).filter((e) => K(e.count) > 0).sort((e, t) => K(t.count) - K(e.count)).slice(0, 5)), w = C(() => Math.max(1, ...x.value.map((e) => K(e.count)))), T = [
			{
				key: "total",
				label: "任务总数",
				tone: "total"
			},
			{
				key: "extracted",
				label: "已出链",
				tone: "extracted"
			},
			{
				key: "paid",
				label: "已支付",
				tone: "paid"
			}
		], E = C(() => p.value.some((e) => K(e.total) > 0)), O = C(() => {
			let e = Math.max(1, ...p.value.flatMap((e) => T.map((t) => K(e[t.key]))));
			return e <= 4 ? 4 : Math.ceil(e / 4) * 4;
		}), j = (e) => 48 + (p.value.length === 1 ? 406 : e * 812 / Math.max(1, p.value.length - 1)), M = (e) => 22 + 184 * (1 - K(e) / O.value), N = C(() => [.../* @__PURE__ */ new Set([
			0,
			...p.value.map((e, t) => t).filter((e) => e % Math.max(1, Math.ceil(p.value.length / 7)) === 0),
			p.value.length - 1
		])].filter((e) => e >= 0)), P = (e) => p.value.map((t, n) => `${n ? "L" : "M"}${j(n).toFixed(2)},${M(t[e]).toFixed(2)}`).join(" "), F = (e) => K(l.value.total) ? Math.min(100, K(e.total) / K(l.value.total) * 100) : 0;
		function I(e) {
			r.setVisible(e);
		}
		return o(() => void r.load()), b(r.destroy), n({
			load: r.load,
			setVisible: I
		}), (e, n) => (t(), k("section", {
			class: "extract-stats-page",
			"aria-busy": D(s).loading
		}, [
			y("div", Tn, [
				y("div", En, [(t(), k(m, null, a([
					7,
					30,
					90
				], (e) => y("button", {
					key: e,
					type: "button",
					"data-extract-stats-days": e,
					"aria-pressed": D(s).days === e,
					onClick: (t) => {
						D(s).days = e, D(r).load();
					}
				}, "近 " + _(e) + " 天", 9, Dn)), 64))]),
				y("label", null, [n[5] ||= A("平台", -1), i(y("select", {
					"onUpdate:modelValue": n[0] ||= (e) => D(s).provider = e,
					"data-extract-stats-provider": "",
					onChange: n[1] ||= (...e) => D(r).load && D(r).load(...e)
				}, [n[4] ||= y("option", { value: "" }, "全部平台", -1), (t(!0), k(m, null, a(v.value, ([e, n]) => (t(), k("option", {
					key: e,
					value: e
				}, _(n), 9, On))), 128))], 544), [[d, D(s).provider]])]),
				y("button", {
					type: "button",
					class: "ui-refresh-button",
					"data-extract-stats-refresh": "",
					disabled: D(s).loading,
					onClick: n[2] ||= (...e) => D(r).load && D(r).load(...e)
				}, "刷新", 8, kn),
				y("span", $, _(D(s).loading ? "正在汇总提链任务…" : c.value?.generated_at ? `更新于 ${D(me)(c.value.generated_at)}` : ""), 1)
			]),
			D(s).error ? (t(), k("div", An, [y("span", null, _(D(s).data ? "刷新失败，以下保留上次统计。" : "未取得所选范围的统计。") + _(D(s).error), 1), y("button", {
				type: "button",
				"data-extract-stats-retry": "",
				onClick: n[3] ||= (...e) => D(r).load && D(r).load(...e)
			}, "重试")])) : u("", !0),
			!c.value && D(s).loading ? (t(), k("div", jn, "正在汇总提链任务…")) : u("", !0),
			c.value ? (t(), k(m, { key: 2 }, [
				y("section", Mn, [n[9] ||= y("div", { class: "es-panel-header" }, [y("h2", null, "今日与当前"), y("span", null, "今日任务按北京时间创建日归属")], -1), y("dl", null, [
					y("div", null, [n[6] ||= y("dt", null, "今日任务出链", -1), y("dd", null, _(D(q)(g.value.extracted)), 1)]),
					y("div", null, [n[7] ||= y("dt", null, "今日任务 Plus", -1), y("dd", null, _(D(q)(g.value.plus_confirmed)), 1)]),
					y("div", null, [n[8] ||= y("dt", null, [A("当前待支付"), y("small", null, "全部日期")], -1), y("dd", null, _(D(q)(f.value.awaiting_payment)), 1)])
				])]),
				y("div", Nn, [y("span", null, _(c.value.date_from || "—") + " — " + _(c.value.date_to || "—"), 1), n[10] ||= y("span", null, "按北京时间任务创建日归属", -1)]),
				y("div", Pn, [(t(), k(m, null, a([
					{
						key: "total",
						label: "任务总数",
						hint: "所选时间内创建的任务"
					},
					{
						key: "extracted",
						label: "已出链",
						hint: "已获得支付链接"
					},
					{
						key: "paid",
						label: "已支付",
						hint: "支付结果已确认"
					},
					{
						key: "plus_confirmed",
						label: "Plus 已确认",
						hint: "套餐到账已核验"
					}
				], (e) => y("article", {
					key: e.key,
					class: S(["es-metric", `es-metric--${e.key}`])
				}, [
					y("span", null, _(e.label), 1),
					y("strong", null, _(D(q)(l.value[e.key])), 1),
					y("small", null, _(e.hint), 1)
				], 2)), 64))]),
				y("div", Fn, [y("section", In, [n[17] ||= y("div", { class: "es-panel-header" }, [y("h2", null, "转化与耗时"), y("span", null, "未结束任务不进入成功率分母")], -1), y("dl", Ln, [
					y("div", null, [
						n[11] ||= y("dt", null, "提链成功率", -1),
						y("dd", null, _(D(fe)(l.value.extraction_rate)), 1),
						n[12] ||= y("span", null, "已出链 /（已出链 + 提链失败）", -1),
						y("small", null, "出链 " + _(D(q)(l.value.extracted)) + " · 失败 " + _(D(q)(l.value.extraction_failed)), 1)
					]),
					y("div", null, [
						n[13] ||= y("dt", null, "支付成功率", -1),
						y("dd", null, _(D(fe)(l.value.payment_rate)), 1),
						n[14] ||= y("span", null, "已支付 /（已支付 + 支付失败）", -1),
						y("small", null, "支付 " + _(D(q)(l.value.paid)) + " · 失败 " + _(D(q)(l.value.payment_failed)), 1)
					]),
					y("div", null, [
						n[15] ||= y("dt", null, "平均耗时", -1),
						y("dd", null, _(D(pe)(l.value.avg_seconds)), 1),
						n[16] ||= y("span", null, "最新成功运行的总耗时", -1)
					])
				])]), y("section", Rn, [
					n[18] ||= y("div", { class: "es-panel-header" }, [y("h2", null, "区间任务状态"), y("span", null, "所选范围的最新结果")], -1),
					y("dl", zn, [(t(), k(m, null, a([
						{
							key: "failed",
							label: "失败"
						},
						{
							key: "processing",
							label: "处理中"
						},
						{
							key: "awaiting_payment",
							label: "待支付"
						}
					], (e) => y("div", { key: e.key }, [y("dt", null, _(e.label), 1), y("dd", null, _(D(q)(l.value[e.key])), 1)])), 64))]),
					y("p", Bn, _(D(s).provider ? "当前所选平台" : "当前全部平台") + "，全部日期：处理中 " + _(D(q)(f.value.processing)) + " · 待支付 " + _(D(q)(f.value.awaiting_payment)), 1)
				])]),
				y("div", Vn, [y("section", Hn, [
					n[23] ||= y("div", { class: "es-panel-header" }, [y("h2", null, "每日趋势"), y("span", null, "按北京时间任务创建日归属")], -1),
					E.value ? (t(), k(m, { key: 0 }, [y("div", Un, [(t(), k(m, null, a(T, (e) => y("span", {
						key: e.key,
						class: S(`es-series--${e.tone}`)
					}, _(e.label), 3)), 64))]), (t(), k("svg", Wn, [
						n[19] ||= y("title", null, "每日提链趋势，完整数据见下方表格", -1),
						(t(), k(m, null, a([
							0,
							1,
							2,
							3,
							4
						], (e) => y("g", { key: e }, [y("line", {
							x1: "48",
							x2: "860",
							y1: M(O.value * e / 4),
							y2: M(O.value * e / 4),
							class: "es-chart-gridline"
						}, null, 8, Gn), y("text", {
							x: "38",
							y: M(O.value * e / 4) + 4,
							"text-anchor": "end",
							class: "es-chart-label"
						}, _(D(q)(O.value * e / 4)), 9, Kn)])), 64)),
						(t(!0), k(m, null, a(N.value, (e) => (t(), k("text", {
							key: e,
							x: j(e),
							y: "232",
							"text-anchor": "middle",
							class: "es-chart-label"
						}, _(String(p.value[e]?.date || "").slice(5)), 9, qn))), 128)),
						(t(), k(m, null, a(T, (e) => y("path", {
							key: e.key,
							d: P(e.key),
							class: S(["es-chart-line", `es-series--${e.tone}`])
						}, null, 10, Jn)), 64)),
						(t(), k(m, null, a(T, (e) => y("g", { key: `${e.key}-pts` }, [(t(!0), k(m, null, a(p.value, (n, r) => (t(), k("circle", {
							key: `${e.key}-${n.date}`,
							cx: j(r),
							cy: M(n[e.key]),
							r: "3",
							class: S(["es-chart-point", `es-series--${e.tone}`])
						}, [y("title", null, _(n.date) + " · " + _(e.label) + "：" + _(D(q)(n[e.key])), 1)], 10, Yn))), 128))])), 64))
					]))], 64)) : (t(), k("div", Xn, [...n[20] ||= [y("strong", null, "这个时间段还没有提链任务", -1), y("p", null, "选择其他时间范围，或在提链工作台新建批次。", -1)]])),
					p.value.length ? (t(), k("details", Zn, [n[22] ||= y("summary", null, "查看每日明细数据", -1), y("div", Qn, [y("table", $n, [n[21] ||= y("thead", null, [y("tr", null, [
						y("th", null, "日期（北京时间）"),
						y("th", null, "任务总数"),
						y("th", null, "已出链"),
						y("th", null, "已支付"),
						y("th", null, "Plus 已确认")
					])], -1), y("tbody", null, [(t(!0), k(m, null, a(p.value, (e) => (t(), k("tr", { key: e.date }, [
						y("th", null, _(e.date), 1),
						y("td", null, _(D(q)(e.total)), 1),
						y("td", null, _(D(q)(e.extracted)), 1),
						y("td", null, _(D(q)(e.paid)), 1),
						y("td", null, _(D(q)(e.plus_confirmed)), 1)
					]))), 128))])])])])) : u("", !0)
				]), y("section", er, [y("div", tr, [n[24] ||= y("h2", null, "失败分类", -1), y("span", null, _(D(q)(l.value.failed)) + " 个失败任务", 1)]), x.value.length ? (t(), k("ol", nr, [(t(!0), k(m, null, a(x.value, (e) => (t(), k("li", { key: e.code || e.label }, [
					y("div", null, [y("span", null, _(e.label || e.code || "原因未记录"), 1), y("strong", null, _(D(q)(e.count)), 1)]),
					y("div", rr, [y("span", { style: h({ width: `${D(K)(e.count) / w.value * 100}%` }) }, null, 4)]),
					y("code", null, _(e.code || "未记录错误码"), 1)
				]))), 128))])) : (t(), k("div", ir, [...n[25] ||= [y("strong", null, "暂无失败记录", -1), y("p", null, "所选范围没有失败任务。", -1)]]))])]),
				y("section", ar, [n[28] ||= y("div", { class: "es-panel-header" }, [y("h2", null, "平台对比"), y("span", null, "支付成功与 Plus 到账分别统计")], -1), c.value.providers?.length ? (t(), k("div", or, [y("table", sr, [n[26] ||= y("thead", null, [y("tr", null, [
					y("th", null, "平台"),
					y("th", null, "任务数"),
					y("th", null, "已出链"),
					y("th", { title: "已出链 /（已出链 + 提链失败）" }, "提链成功率"),
					y("th", null, "已支付"),
					y("th", { title: "已支付 /（已支付 + 支付失败）" }, "支付成功率"),
					y("th", null, "Plus 已确认"),
					y("th", null, "失败"),
					y("th", null, "处理中"),
					y("th", { title: "最新成功运行的平均总耗时" }, "平均耗时")
				])], -1), y("tbody", null, [(t(!0), k(m, null, a(c.value.providers, (e) => (t(), k("tr", { key: e.provider_id }, [
					y("th", null, _(D(G)(e.provider_id)), 1),
					y("td", null, _(D(q)(e.total)), 1),
					y("td", null, _(D(q)(e.extracted)), 1),
					y("td", { title: `已出链 ${D(q)(e.extracted)}，提链失败 ${D(q)(e.extraction_failed)}` }, _(D(fe)(e.extraction_rate)), 9, cr),
					y("td", null, _(D(q)(e.paid)), 1),
					y("td", { title: `已支付 ${D(q)(e.paid)}，支付失败 ${D(q)(e.payment_failed)}` }, _(D(fe)(e.payment_rate)), 9, lr),
					y("td", null, _(D(q)(e.plus_confirmed)), 1),
					y("td", null, _(D(q)(e.failed)), 1),
					y("td", null, _(D(q)(e.processing)), 1),
					y("td", null, _(D(pe)(e.avg_seconds)), 1)
				]))), 128))])])])) : (t(), k("div", ur, [...n[27] ||= [y("strong", null, "暂无平台数据", -1), y("p", null, "所选范围没有提链任务。", -1)]]))]),
				y("section", dr, [n[30] ||= y("div", { class: "es-panel-header" }, [y("h2", null, "模式分布"), y("span", null, "所选范围内的任务组成")], -1), c.value.modes?.length ? (t(), k("div", fr, [(t(!0), k(m, null, a(c.value.modes, (e) => (t(), k("article", {
					key: e.mode,
					class: "es-mode"
				}, [
					y("div", null, [y("h3", null, _(D(de)(e.mode)), 1), y("span", null, _(D(K)(l.value.total) ? D(fe)(F(e) / 100) : "—"), 1)]),
					y("strong", null, [A(_(D(q)(e.total)), 1), n[29] ||= y("small", null, " 个任务", -1)]),
					y("div", pr, [y("span", { style: h({ width: `${F(e)}%` }) }, null, 4)]),
					y("dl", null, [(t(), k(m, null, a([
						{
							key: "extracted",
							label: "出链"
						},
						{
							key: "paid",
							label: "支付"
						},
						{
							key: "plus_confirmed",
							label: "Plus"
						},
						{
							key: "failed",
							label: "失败"
						}
					], (t) => y("div", { key: t.key }, [y("dt", null, _(t.label), 1), y("dd", null, _(D(q)(e[t.key])), 1)])), 64))])
				]))), 128))])) : (t(), k("div", mr, "暂无模式数据"))])
			], 64)) : u("", !0)
		], 8, wn));
	}
}), [["__scopeId", "data-v-9a415bbe"]]);
// src/extract.ts
function gr(e, t = {}) {
	let n = w(Sn, { deps: t }), r = n.mount(e);
	return {
		load: r.load,
		setVisible: r.setVisible,
		openCreate: r.openCreate,
		switchBatch: r.switchBatch,
		openDetail: r.openDetail,
		showPaymentEntry: r.showPaymentEntry,
		taskAction: r.taskAction,
		showLink: r.showLink,
		copy: r.copy,
		copyPayment: r.copyPayment,
		bulkAction: r.bulkAction,
		cancelBatch: r.cancelBatch,
		exportRows: r.exportRows,
		closeDialogs: r.closeDialogs,
		destroy: () => n.unmount()
	};
}
function _r(e, t = {}) {
	let n = w(hr, { deps: t }), r = n.mount(e);
	return {
		load: r.load,
		setVisible: r.setVisible,
		destroy: () => n.unmount()
	};
}
export { _r as mountExtractStats, gr as mountExtractWorkbench };
