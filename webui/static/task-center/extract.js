import { $ as e, C as t, F as n, G as r, H as i, K as a, L as o, M as s, R as c, S as l, _ as u, a as d, b as f, c as p, ct as m, d as h, ft as g, g as _, h as v, j as y, l as b, m as x, n as S, o as C, pt as w, s as T, t as E, tt as D, ut as O, v as k, x as A } from "./_plugin-vue_export-helper-Hz__jxBW.js";
import { r as j, t as M } from "./client-B5R_MNgP.js";
import { a as N, i as P, r as F } from "./taskIds-BlchWwUp.js";
import { a as I, n as L, t as ee } from "./bulkMutations-3wwPI3-H.js";
import { t as te } from "./useNativeDialog-CqooBh3J.js";
import { t as ne } from "./ListPagination-ByHm9pcR.js";
import { n as R, r as z, t as re } from "./ListFilterSummary-zBu2IL_F.js";
import { t as ie } from "./TableState-s-z3Xbs6.js";
import { t as ae } from "./ListResult-CfJ-7BBe.js";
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
function Ne(t = {}) {
	let n = t.api || H(t), r = e({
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
		visible: t.visible !== !1,
		selected: /* @__PURE__ */ new Set(),
		cancellingBatch: "",
		bulkBusy: !1,
		receipt: null
	}), i = !1, a = 0, o = 0, s = 0, c = 0, l = 0, u = 0, d = 0, f = 0, p = 0, m = "", h, g, _, v, y = /* @__PURE__ */ new Map(), b = /* @__PURE__ */ new Map(), x = /* @__PURE__ */ new Set(), S = () => !i && r.visible && !document.hidden, C = (e) => e === a && S(), w = (e) => t.notify?.(e);
	function T() {
		let e = new AbortController();
		return x.add(e), e;
	}
	function E() {
		h && clearTimeout(h), h = void 0;
	}
	function D() {
		let e = r.config?.poll || {}, t = (e, t, n) => Number.isFinite(Number(e)) && Number(e) > 0 ? Math.min(n, Number(e)) * 1e3 : t;
		return {
			active: t(e.active_seconds, 3e3, 60),
			idle: t(e.idle_seconds, 15e3, 300),
			backoff: t(e.backoff_max_seconds, 3e5, 1800)
		};
	}
	function O(e = !1) {
		if (E(), !S()) return;
		let t = D(), n = r.counts, i = r.batchDetail?.counts || {}, a = Number(n.processing || i.processing || 0) > 0, o = Number(n.awaiting_payment || i.awaiting_payment || 0) > 0, s = e ? Math.min(t.backoff, t.idle * 2 ** Math.min(10, Math.max(0, p - 1))) : a ? t.active : o ? t.idle : 0;
		s && (h = setTimeout(() => void I({ quiet: !0 }), s));
	}
	function k(e, t) {
		if (!e && r.config && Date.now() - l < je) return Promise.resolve(r.config);
		if (g) return g.promise;
		let i = ++s, a = T(), o = n.config(a.signal).then((e) => (C(t) && g?.version === i && (r.config = e, r.auxErrors.config = "", l = Date.now(), O(p > 0)), e)).catch((e) => {
			throw C(t) && (r.auxErrors.config = X(e)), e;
		}).finally(() => {
			x.delete(a), g?.version === i && (g = void 0);
		});
		return g = {
			version: i,
			promise: o
		}, o;
	}
	function A(e) {
		if (_) return _.promise;
		let t = ++s, i = T(), a = n.summary(i.signal).then((t) => (C(e) && (r.summary = t, r.auxErrors.summary = ""), t)).catch((t) => {
			throw C(e) && (r.auxErrors.summary = X(t)), t;
		}).finally(() => {
			x.delete(i), _?.version === t && (_ = void 0);
		});
		return _ = {
			version: t,
			promise: a
		}, a;
	}
	function j(e, t, i = !1, a = !1) {
		let o = y.get(e);
		if (o) return i || (r.batchLoading = !0, f = o.version), a || (r.auxErrors.batches = ""), o.promise;
		let c = ++s, l = T();
		i || (r.batchLoading = !0, f = c), a || (r.auxErrors.batches = "");
		let p = () => C(t) && e === r.batchPage && y.get(e)?.version === c, m = n.batches(e, l.signal).then((t) => (p() && (r.batches = t.items, r.batchTotal = t.total, r.auxErrors.batches = "", d = e, u = Date.now()), t)).catch((e) => {
			throw p() && (r.auxErrors.batches = X(e)), e;
		}).finally(() => {
			x.delete(l), p() && f === c && (r.batchLoading = !1, f = 0), y.get(e)?.version === c && y.delete(e);
		});
		return y.set(e, {
			version: c,
			promise: m
		}), m;
	}
	async function M(e) {
		if (!S() || r.batchLoading) return;
		let t = r.batchPage, n = a;
		r.batchPage = e;
		try {
			await j(e, n);
		} catch {
			C(n) && r.batchPage === e && (r.batchPage = t);
		}
	}
	function P(e, t) {
		let r = b.get(e);
		if (r) return r.promise;
		let i = ++s, a = T(), o = n.batch(e, a.signal).finally(() => {
			x.delete(a), b.get(e)?.version === i && b.delete(e);
		});
		return b.set(e, {
			version: i,
			promise: o
		}), o;
	}
	async function F(e, t, n = !1, i = !1) {
		k(!!e.force, t).catch(() => {}), A(t).catch(() => {});
		let a = r.batchPage, o = r.query.batch, s = ++c, l = !!e.force || d !== a || Date.now() - u >= je;
		try {
			let u = l ? (await j(a, t, n && d === a, i)).items : r.batches;
			if (!C(t) || a !== r.batchPage || o !== r.query.batch || s !== c) return;
			if (!o) {
				r.batchDetail = null;
				return;
			}
			let f = (!e.quiet || l ? u.find((e) => String(e.batch_id) === o) : null) || (await P(o, t)).item;
			C(t) && o === r.query.batch && s === c && (r.batchDetail = f, r.auxErrors.detail = "", O(p > 0));
		} catch (e) {
			C(t) && o === r.query.batch && a === r.batchPage && (r.auxErrors.detail = X(e));
		}
	}
	async function I(e = {}, i = !1) {
		if (!S()) return;
		E();
		let s = ++o, c = a, l = { ...r.query }, u = Me(l), d = e.quiet === !0 || i, f = m === u && d, h = e.quiet !== !0 && !i;
		v?.abort();
		let g = T();
		v = g, f || (r.loading = !0), h && (r.error = ""), F(e, c, f, d);
		try {
			let e = await n.tasks(l, g.signal);
			if (!C(c) || s !== o) return;
			r.items = e.items, r.total = e.total, r.counts = e.counts || {}, r.query.page = e.page, m = Me({
				...l,
				page: e.page
			});
			for (let t of [...r.selected]) e.items.some((e) => String(e.task_id) === t) || r.selected.delete(t);
			r.error = "", p = 0, t.onReady?.(), O();
		} catch (e) {
			C(c) && s === o && (r.error = X(e), p++, O(!0));
		} finally {
			x.delete(g), C(c) && s === o && (r.loading = !1);
		}
	}
	async function L(e) {
		Object.assign(r.query, Ae(), { batch: e ? String(N(e)) : "" }), r.batchDetail = null, r.selected.clear(), c++, await I();
	}
	async function te(e) {
		if (e === "clear") {
			r.selected.clear();
			return;
		}
		if (e === "export") {
			await R(!1);
			return;
		}
		if (r.bulkBusy) return;
		let i = r.items.filter((e) => r.selected.has(String(e.task_id))), a = i.map((e) => e.task_id);
		if (a.length) {
			r.bulkBusy = !0;
			try {
				if (e === "links") {
					let e = i.filter((e) => e.has_payment_entry || e.has_payment_link || e.has_qr), r = i.length - e.length, a = [];
					if (e.length) {
						let t = await n.paymentEntries(e.map((e) => e.task_id)), i = new Map(t.items.map((e) => [String(e.task_id), e]));
						for (let t of e) {
							let e = i.get(String(t.task_id)), n = e?.status === "updated" ? e.entry : void 0, o = n && (Y(n.payment_page_url) || Y(n.payment_url) || n.qr_data);
							o ? a.push(`${t.email || ""}\t${o}`) : r++;
						}
					}
					a.length ? (await (t.copyText ? t.copyText(a.join("\n")) : navigator.clipboard.writeText(a.join("\n"))), w(`已复制 ${a.length} 条支付链接${r ? `，跳过 ${r} 个` : ""}`)) : w("所选任务没有可复制的支付入口");
					return;
				}
				if (e !== "sync" && e !== "sync_status") throw Error("不支持的批量操作");
				let o = await n.actionBulk(a, "sync_status");
				r.receipt = o;
				let s = 0, c = 0, l = 0;
				for (let e of o.items) e.status === "updated" ? (s++, r.selected.delete(String(e.data?.task_id ?? e.key))) : e.status === "failed" ? l++ : c++;
				w(`原单同步已入队：${s} 个${c ? `，跳过 ${c} 个` : ""}${l ? `，失败 ${l} 个` : ""}`), await I({ force: !0 });
			} catch (e) {
				if (e instanceof ee) r.receipt = {
					command_id: e.commandId,
					accepted: !0
				}, w(e.message);
				else {
					let t = X(e);
					w(/失败|错误/.test(t) ? t : `操作失败：${t}`);
				}
			} finally {
				r.bulkBusy = !1;
			}
		}
	}
	async function ne(e = {}) {
		let i = r.query.batch;
		if (i && !r.cancellingBatch) {
			r.cancellingBatch = i;
			try {
				if (!e.confirmed && !await (t.confirm ? t.confirm("确认取消当前整批尚未开始的排队任务？运行中与已完成任务保留，不受当前筛选和分页限制。") : window.confirm("确认取消当前整批尚未开始的排队任务？运行中与已完成任务保留。"))) return;
				let a = await n.cancel(i);
				if (a.ok === !1) throw Error(a.error || "取消批次失败");
				r.receipt = a, w(`批次 #${i}：已取消 ${a.cancelled || 0} 个排队任务，跳过 ${a.skipped || 0} 个${a.failed ? `，失败 ${a.failed} 个，可再次处理剩余任务` : ""}。`), await I({ force: !0 });
			} catch (e) {
				let t = X(e);
				w(/失败|错误/.test(t) ? t : `取消批次失败：${t}`);
			} finally {
				r.cancellingBatch = "";
			}
		}
	}
	async function R(e = !0) {
		try {
			if (e) {
				Ee(await n.export({ ...r.query }), "extract-workbench.csv"), w("已导出当前筛选结果（最多 5000 条）");
				return;
			}
			let t = r.items.filter((e) => r.selected.has(String(e.task_id)));
			Ee(new Blob([Z(t)], { type: "text/csv;charset=utf-8" }), "extract-workbench-selected.csv");
		} catch (e) {
			let t = X(e);
			w(/失败|错误/.test(t) ? t : `导出失败：${t}`);
		}
	}
	function z() {
		a++, o++, c++, E(), x.forEach((e) => e.abort()), x.clear(), v = void 0, g = void 0, _ = void 0, y.clear(), b.clear(), f = 0, r.batchPage = d || 1, r.batchLoading = !1, r.loading = !1;
	}
	function re(e) {
		r.visible === e ? e && !r.loading && I({}, !0) : (r.visible = e, e ? I({}, !0) : z());
	}
	function ie() {
		document.hidden ? z() : r.visible && I({}, !0);
	}
	document.addEventListener("visibilitychange", ie);
	function ae() {
		i = !0, z(), document.removeEventListener("visibilitychange", ie);
	}
	return {
		state: r,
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
function Pe(t = {}, n = async () => {}) {
	let r = t.api || H(t), a = e({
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
	}), o = !1, s = 0, c = 0, l, u = !1, d = null, f = () => JSON.stringify({
		filters: { ...a.filters },
		limit: Number(a.limit)
	});
	function p() {
		s++, l?.abort(), a.preview = null, a.previewSignature = "", a.loading = !1, a.feedback = "筛选条件已变更，请刷新匹配数量。";
	}
	let m = i(() => f(), p, { flush: "sync" });
	function h(e) {
		a.provider = e;
		let t = a.config?.providers.find((t) => t.id === e), n = he(t), r = ge(t);
		a.mode = n.includes(a.mode) ? a.mode : n.includes("extract_only") ? "extract_only" : n.includes("manual_payment") ? "manual_payment" : "", a.type = r.includes(a.type) ? a.type : r.includes(t?.default_type || "") ? t.default_type : r[0] || "";
	}
	async function g(e) {
		a.opened = !0, a.error = "";
		let t = ++c, n = e || await r.config();
		if (!o && t === c && a.opened) {
			if (a.config = n, !u) {
				let e = _(), t = n.batch_workers_default;
				a.workers = Number.isInteger(t) && Number(t) >= 1 && Number(t) <= e ? t : 1, u = !0;
			}
			h(n.providers.some((e) => e.id === a.provider) ? a.provider : n.providers.some((e) => e.id === n.default_provider) ? n.default_provider : n.providers[0]?.id || "");
		}
	}
	function _() {
		let e = a.config?.batch_workers_max;
		return Number.isInteger(e) && Number(e) >= 1 && Number(e) <= 50 ? e : 50;
	}
	async function v() {
		if (o || !a.opened) return;
		l?.abort(), l = new AbortController();
		let e = ++s, t = f(), n = { ...a.filters }, i = Number(a.limit);
		a.preview = null, a.previewSignature = "", a.loading = !0, a.error = "";
		try {
			if (!Number.isInteger(i) || i < 1 || i > 5e3) throw Error("本批运行数量须为 1 至 5000 的整数");
			let c = await r.candidates(n, i, l.signal);
			if (o || e !== s || !a.opened || t !== f()) return;
			if (!Number.isSafeInteger(c.total) || !Number.isSafeInteger(c.selected_count) || c.selected_count < 0 || c.selected_count > i) throw Error("候选统计响应无效");
			a.preview = c, a.previewSignature = t, a.feedback = `匹配 ${c.total.toLocaleString("zh-CN")} 个可用账号，本批计划运行 ${c.selected_count.toLocaleString("zh-CN")} 个。`;
		} catch (t) {
			!o && e === s && a.opened && (a.error = `匹配数量统计失败：${X(t)}`, a.feedback = "请检查筛选条件后重试。");
		} finally {
			e === s && (a.loading = !1);
		}
	}
	async function y() {
		if (!o && !a.creating && a.opened && a.preview?.selected_count && a.previewSignature === f()) {
			a.creating = !0, a.error = "";
			try {
				let e = a.config?.providers.find((e) => e.id === a.provider), i = he(e), s = ge(e), c = Number(a.workers), l = Number(a.limit);
				if (!e || !i.includes(a.mode) || !s.includes(a.type)) throw Error("请选择平台公布的运行模式和提链类型");
				if (!Number.isInteger(c) || c < 1 || c > _()) throw Error(`批次并发请输入 1 到 ${_()} 的整数`);
				let u = {
					workers: c,
					title: a.title.trim(),
					provider_id: a.provider,
					mode: a.mode,
					type: a.type,
					filters: { ...a.filters },
					limit: l
				}, f = JSON.stringify(u);
				if (u.mode === "auto_payment" && !await (t.confirm ? t.confirm(`将为本批约 ${a.preview.selected_count} 个账号启用自动支付任务${ve({
					...e,
					mode: u.mode
				})}，确认继续？`) : window.confirm("确认继续此批自动支付任务？")) || o || !a.opened || f !== JSON.stringify({
					workers: Number(a.workers),
					title: a.title.trim(),
					provider_id: a.provider,
					mode: a.mode,
					type: a.type,
					filters: { ...a.filters },
					limit: Number(a.limit)
				})) return;
				d && d.signature === f || (d = {
					signature: f,
					id: globalThis.crypto.randomUUID()
				}, a.receipt = null), a.submissionSignature = f;
				let p = {
					...u,
					submission_id: d.id
				}, m = await r.create(p), h = {
					...m,
					submission_id: d.id
				};
				a.receipt = h, a.preview = null, a.previewSignature = "", d = null, a.feedback = `已创建批次，入队 ${m.started || 0} 个任务，跳过 ${m.skipped || 0} 个，提交失败 ${m.failed || 0} 个。`, a.error = "";
				try {
					await n();
				} catch {}
				return h;
			} catch (e) {
				a.error = `${X(e)}；可重试获取同一批次的提交结果。`;
			} finally {
				a.creating = !1;
			}
		}
	}
	function b() {
		a.opened = !1, c++, p();
	}
	function x() {
		o = !0, b(), m();
	}
	return {
		state: a,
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
function Fe(t = {}, n = async () => {}) {
	let r = t.api || H(t), i = e({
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
	}), a = !1, o = 0, s = 0, c = 0, l, u, d, f = (e) => t.notify?.(e);
	async function p(e) {
		if (!e) throw Error("没有可复制内容");
		await (t.copyText ? t.copyText(e) : navigator.clipboard.writeText(e)), f("已复制");
	}
	async function m(e) {
		e = N(e);
		let t = ++o;
		l?.abort(), S(), l = new AbortController(), i.drawer = !0, i.detail = null, i.detailLoading = !0, i.detailError = "";
		try {
			let n = await r.detail(e, l.signal);
			!a && t === o && i.drawer && (i.detail = n, (n.item.has_payment_entry || n.item.has_payment_link || n.item.has_qr) && h(e));
		} catch (e) {
			!a && t === o && (i.detailError = X(e));
		} finally {
			t === o && (i.detailLoading = !1);
		}
	}
	async function h(e) {
		e = N(e);
		let t = ++c;
		d?.abort(), d = new AbortController(), i.nodeA = {
			entry: null,
			taskId: e,
			loading: !0,
			error: ""
		};
		try {
			let n = await r.paymentEntry(e, d.signal);
			if (!n.entry) throw Error("当前任务没有已保存的支付入口");
			!a && i.drawer && t === c && P(i.detail?.item.task_id, e) && (i.nodeA.entry = n.entry);
		} catch (e) {
			!a && i.drawer && t === c && (i.nodeA.error = X(e));
		} finally {
			t === c && (i.nodeA.loading = !1);
		}
	}
	async function g(e) {
		e = N(e);
		let t = ++s;
		u?.abort(), u = new AbortController(), i.payment = {
			entry: null,
			taskId: e,
			loading: !0,
			error: "",
			open: !0
		};
		try {
			let n = await r.paymentEntry(e, u.signal);
			if (!n.entry) throw Error("当前任务没有已保存的支付入口");
			!a && t === s && i.payment.open && (i.payment.entry = n.entry);
		} catch (e) {
			!a && t === s && (i.payment.error = X(e));
		} finally {
			t === s && (i.payment.loading = !1);
		}
	}
	async function _(e, o) {
		e = N(e);
		let s = String(e);
		if (!(a || i.busy.has(s))) {
			i.busy.add(s), i.error = "";
			try {
				if (![
					"sync_status",
					"retry",
					"manual_payment",
					"auto_payment"
				].includes(o)) throw Error("不支持的任务操作");
				let a = P(i.detail?.item.task_id, e) ? i.detail.item : (await r.detail(e)).item;
				if (ye(a)) throw Error("任务正在执行，请等待当前运行结束");
				if (o !== "sync_status" && !xe(a)) throw Error("远端结果尚未确认，请同步原任务状态，不能重新提交");
				if (o === "auto_payment" && !await (t.confirm ? t.confirm("确认查询并继续此任务已保存的自动支付原单？") : window.confirm("确认继续此任务的自动支付？"))) return;
				let s = await r.action(e, o);
				if (s.accepted !== !0) throw Error(s.error || "操作未接受");
				i.receipt = s, f("任务操作已提交");
				try {
					await n();
				} catch {}
			} catch (e) {
				i.error = X(e), f(i.error);
			} finally {
				i.busy.delete(s);
			}
		}
	}
	async function v(e, t) {
		let n = `link:${e}:${t}`;
		if (!i.busy.has(n)) {
			i.busy.add(n), i.error = "";
			try {
				if (!["extract", "payment"].includes(t)) throw Error("不支持的链接类型");
				let n = await r.links(N(e), t), i = Y(n.url || n.link);
				if (!i) throw Error("服务端未返回有效链接");
				t === "extract" ? await p(i) : window.open(i, "_blank", "noopener,noreferrer");
			} catch (e) {
				i.error = X(e), f(i.error);
			} finally {
				i.busy.delete(n);
			}
		}
	}
	async function y(e, t) {
		let n = `copy:${e}:${t}`;
		if (!i.busy.has(n)) {
			i.busy.add(n);
			try {
				if (t === "at") {
					let t = P(i.detail?.item.task_id, e) ? i.detail : await r.detail(e);
					if (!t.item.account_id) throw Error("任务未记录账号");
					await p((await r.secret(t.item.account_id)).value || "");
				} else if (t === "email") await p((P(i.detail?.item.task_id, e) ? i.detail : await r.detail(e)).item.email || "");
				else throw Error("不支持的复制类型");
			} catch (e) {
				i.error = X(e), f(i.error);
			} finally {
				i.busy.delete(n);
			}
		}
	}
	async function b(e) {
		try {
			await p(e === "qr_data" ? String(i.payment.entry?.qr_data || "") : Y(i.payment.entry?.[e]));
		} catch (e) {
			i.payment.error = X(e);
		}
	}
	async function x(e) {
		try {
			await p(e === "qr_data" ? String(i.nodeA.entry?.qr_data || "") : Y(i.nodeA.entry?.[e]));
		} catch (e) {
			i.nodeA.error = X(e);
		}
	}
	function S() {
		c++, d?.abort(), i.nodeA = {
			entry: null,
			taskId: null,
			loading: !1,
			error: ""
		};
	}
	function C() {
		o++, l?.abort(), S(), i.drawer = !1, i.detail = null, i.detailLoading = !1, i.detailError = "";
	}
	function w() {
		s++, u?.abort(), i.payment = {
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
		a = !0, T();
	}
	return {
		state: i,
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
], We = { key: 0 }, Ge = { class: "list-filter-actions" }, Ke = ["disabled"], qe = /*#__PURE__*/ E(/* @__PURE__ */ t({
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
	setup(e, { emit: t }) {
		let i = {
			query: "账号",
			provider: "平台",
			mode: "模式",
			status: "提链状态",
			batch: "批次"
		}, s = e, l = t, d = D("query"), f = x(() => s.column || d.value), m = x(() => s.values[f.value]);
		function g(e) {
			l("change", f.value, e);
		}
		function y(e, t) {
			t.detail <= 0 || (g(e), l("update:open", !1));
		}
		function S() {
			g(""), l("update:open", !1);
		}
		function C(e) {
			d.value = e;
		}
		let E = x(() => f.value === "provider" ? [{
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
			return t === void 0 || t > 0 || e === m.value;
		}).map(([e, t]) => ({
			value: e,
			label: t,
			count: s.counts?.[e || "all"]
		})) : f.value === "batch" ? [
			{
				value: "",
				label: "全部任务"
			},
			...m.value && !s.batches.some((e) => String(e.batch_id) === m.value) ? [{
				value: m.value,
				label: `批次 #${m.value}`
			}] : [],
			...s.batches.map((e) => ({
				value: String(e.batch_id),
				label: e.title || `批次 #${e.batch_id}`
			}))
		] : []);
		return (t, s) => (n(), _(z, {
			label: e.column ? i[e.column] : "提链任务",
			"trigger-label": e.column ? i[e.column] : "筛选",
			active: e.column ? !!e.values[e.column] : Object.values(e.values).some(Boolean),
			summary: m.value,
			open: e.open,
			"onUpdate:open": s[3] ||= (e) => l("update:open", e)
		}, {
			default: r(() => [v("div", Ie, [
				e.column ? u("", !0) : (n(), k("div", Le, [s[4] ||= A("筛选列", -1), v("div", Re, [(n(), k(h, null, o(i, (t, n) => a(v("label", {
					key: n,
					class: "list-filter-option"
				}, [v("input", {
					type: "radio",
					name: `extract-column-${t}`,
					value: n,
					checked: d.value === n,
					onChange: (e) => C(n)
				}, null, 40, ze), v("span", null, w(t), 1)], 512), [[T, n !== "batch" || !e.omitBatch]])), 64))])])),
				v("div", Q, [A(w(i[f.value]) + " ", 1), f.value === "query" ? (n(), k("input", {
					key: 0,
					type: "search",
					value: m.value,
					"aria-label": "筛选账号值",
					placeholder: "邮箱或任务号",
					onChange: s[0] ||= (e) => g(e.target.value),
					onKeydown: s[1] ||= p(b((e) => {
						g(e.target.value), l("update:open", !1);
					}, ["prevent"]), ["enter"])
				}, null, 40, Be)) : (n(), k("div", {
					key: 1,
					class: "list-filter-options",
					role: "radiogroup",
					"aria-label": `筛选${i[f.value]}值`
				}, [(n(!0), k(h, null, o(E.value, (t) => (n(), k("label", {
					key: t.value,
					class: O(["list-filter-option", { "is-disabled": e.batchBusy && f.value === "batch" }]),
					"data-extract-option": t.value
				}, [
					v("input", {
						type: "radio",
						name: `extract-${f.value}`,
						value: t.value,
						checked: m.value === t.value,
						disabled: e.batchBusy && f.value === "batch",
						onChange: (e) => g(t.value),
						onClick: (e) => y(t.value, e)
					}, null, 40, Ue),
					v("span", null, w(t.label), 1),
					t.count === void 0 ? u("", !0) : (n(), k("small", We, w(t.count), 1))
				], 10, He))), 128))], 8, Ve))]),
				f.value === "batch" ? c(t.$slots, "default", {}, void 0, !0, 1) : u("", !0),
				v("div", Ge, [v("button", {
					type: "button",
					disabled: !m.value,
					onClick: S
				}, "清除此列", 8, Ke), v("button", {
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
}, mn = { class: "extract-facts" }, hn = { class: "extract-detail-actions" }, gn = ["href"], _n = ["onClick"], vn = { key: 1 }, yn = ["src"], bn = { key: 1 }, xn = { key: 1 }, Sn = /*#__PURE__*/ E(/* @__PURE__ */ t({
	__name: "ExtractWorkbench",
	props: { deps: {} },
	setup(e, { expose: t }) {
		let c = e.deps || {}, p = Ne(c), S = Pe(c, () => p.load({ force: !0 })), T = Fe(c, () => p.load({ force: !0 })), E = D(c.visible !== !1), j = D(!1), M = D(), N = D(), P = D(), F = p.state.query, I = x(() => p.state.selected);
		x(() => Math.max(1, Math.ceil(p.state.total / F.size)));
		let L = x(() => p.state.config?.providers || S.state.config?.providers || []), ee = D(), z = 0, B = x(() => p.state.items.length > 0 && p.state.items.every((e) => I.value.has(String(e.task_id))));
		te(M, () => j.value, () => E.value), te(N, () => !!T.state.drawer, () => E.value), te(P, () => !!T.state.payment.open, () => E.value);
		let V = D(null), H = x(() => ({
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
		}, se = x(() => Object.entries(H.value).filter(([, e]) => e).map(([e, t]) => ({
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
		let _e = x(() => p.state.batchDetail?.title || `批次 #${F.batch}`);
		function be(e) {
			p.loadBatchPage(e);
		}
		let J = x(() => [...L.value, ...(p.state.config?.unavailable_providers || []).filter((e) => !L.value.some((t) => t.id === e.id)).map((e) => ({
			...e,
			label: `${e.label || G(e.id)}（已停用）`
		}))]), X = x(() => L.value.find((e) => e.id === S.state.provider)), Z = x(() => T.state.detail?.item), Ee = x(() => Y(T.state.payment.entry?.payment_page_url)), Oe = x(() => Y(T.state.payment.entry?.payment_url)), Ae = D(0), je = D(!1), Me = x(() => Ce(T.state.nodeA.entry || {}));
		i(() => T.state.nodeA.entry, () => {
			Ae.value = 0, je.value = !1;
		});
		function Ie() {
			Ae.value + 1 < Me.value.length ? Ae.value++ : je.value = !0;
		}
		let Le = D(0), Re = D(!1), ze = D(Date.now()), Q;
		i(() => T.state.payment.open, (e) => {
			Q && clearInterval(Q), Q = void 0, e && (ze.value = Date.now(), Q = setInterval(() => {
				ze.value = Date.now();
			}, 1e3));
		}), y(() => {
			Q && clearInterval(Q);
		});
		let Be = x(() => Ce(T.state.payment.entry || {}));
		function Ve() {
			Le.value + 1 < Be.value.length ? Le.value++ : Re.value = !0;
		}
		async function He(e) {
			Le.value = 0, Re.value = !1, await T.showPaymentEntry(e);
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
			S.setProvider(S.state.provider);
		}
		function En() {
			ee.value && (ee.value.scrollTop = 0, ee.value.scrollLeft = 0);
		}
		async function Dn(e = {}) {
			let t = e.quiet ? z : ++z;
			await p.load(e), !e.quiet && t === z && E.value && !p.state.error && En();
		}
		async function On(e) {
			let t = ++z;
			await p.switchBatch(e), t === z && E.value && !p.state.error && En();
		}
		function kn(e, t, n) {
			if (e.target !== t || !t) return;
			let r = t.getBoundingClientRect();
			(e.clientX < r.left || e.clientX > r.right || e.clientY < r.top || e.clientY > r.bottom) && n();
		}
		function $() {
			j.value = !1, S.close();
		}
		function An() {
			$(), T.closeDialogs();
		}
		function jn(e) {
			E.value = e, p.setVisible(e), e || (V.value = null, $(), T.closeDialogs());
		}
		function Mn(e) {
			I.value.has(e) ? I.value.delete(e) : I.value.add(e);
		}
		function Nn(e) {
			p.state.items.forEach((t) => e ? I.value.add(String(t.task_id)) : I.value.delete(String(t.task_id)));
		}
		async function Pn() {
			j.value = !0, await S.open(p.state.config || void 0), await S.preview();
		}
		async function Fn() {
			let e = await S.submit();
			e?.batch_id && ($(), await On(e.batch_id));
		}
		async function In() {
			await Dn({ force: !0 });
		}
		return s(() => p.load()), y(() => {
			p.destroy(), S.destroy(), T.destroy();
		}), t({
			load: Dn,
			setVisible: jn,
			openCreate: Pn,
			switchBatch: On,
			openDetail: T.openDetail,
			showPaymentEntry: He,
			taskAction: T.taskAction,
			showLink: T.showLink,
			copy: T.copy,
			copyPayment: T.copyPayment,
			bulkAction: p.bulkAction,
			cancelBatch: p.cancelBatch,
			exportRows: p.exportRows,
			closeDialogs: An
		}), (e, t) => (n(), k("section", {
			class: "extract-page",
			"aria-busy": m(p).state.loading
		}, [
			t[97] ||= v("h1", { class: "ui-sr-only" }, "提链工作台", -1),
			v("div", Ye, [
				v("div", Xe, [v("div", Ze, [
					v("span", Qe, "共 " + w(m(q)(m(p).state.total)) + " 条任务", 1),
					m(p).state.summary ? (n(), k("div", $e, [v("span", null, [t[52] ||= A("今日出链 ", -1), v("strong", null, w(m(q)(m(p).state.summary.today_extracted)), 1)]), v("span", null, [t[53] ||= A("待支付 ", -1), v("strong", null, w(m(q)(m(p).state.summary.awaiting_payment)), 1)])])) : u("", !0),
					I.value.size ? (n(), k("div", et, [
						v("strong", tt, "已选 " + w(I.value.size) + " 项", 1),
						v("button", {
							type: "button",
							class: "ui-button",
							disabled: m(p).state.bulkBusy,
							onClick: t[0] ||= (e) => m(p).bulkAction("sync_status")
						}, "同步原单", 8, nt),
						v("button", {
							type: "button",
							class: "ui-button",
							onClick: t[1] ||= (e) => m(p).bulkAction("links")
						}, "复制支付链接"),
						v("button", {
							type: "button",
							class: "ui-button",
							onClick: t[2] ||= (e) => m(p).exportRows(!1)
						}, "导出选中"),
						v("button", {
							type: "button",
							class: "ui-link",
							onClick: t[3] ||= (e) => m(p).bulkAction("clear")
						}, "清除选择")
					])) : u("", !0),
					l(re, {
						items: se.value,
						onRemove: t[4] ||= (e) => U(e, "")
					}, null, 8, ["items"])
				]), v("div", rt, [
					se.value.length ? (n(), k("button", {
						key: 0,
						type: "button",
						class: "ui-link",
						onClick: K
					}, "清除筛选")) : u("", !0),
					l(qe, {
						column: "batch",
						values: H.value,
						providers: J.value,
						batches: m(p).state.batches,
						"batch-busy": m(p).state.batchLoading,
						open: V.value === "batch",
						"onUpdate:open": t[6] ||= (e) => V.value = e ? "batch" : null,
						onChange: U
					}, {
						default: r(() => [
							m(p).state.batchLoading ? (n(), k("p", it, "正在读取批次…")) : u("", !0),
							m(p).state.auxErrors.batches ? (n(), k("div", at, [t[54] ||= A(" 批次读取失败 ", -1), v("button", {
								type: "button",
								class: "ui-link",
								onClick: t[5] ||= (e) => be(m(p).state.batchPage)
							}, "重试")])) : u("", !0),
							m(p).state.batchTotal > 20 ? (n(), _(ne, {
								key: 2,
								class: "extract-batch-pager",
								label: "提链批次分页",
								page: m(p).state.batchPage,
								size: 20,
								"page-sizes": [20],
								total: m(p).state.batchTotal,
								busy: m(p).state.batchLoading,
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
					v("span", ot, [l(qe, {
						"omit-batch": "",
						values: H.value,
						providers: J.value,
						batches: m(p).state.batches,
						counts: m(p).state.counts,
						open: V.value === "all",
						"onUpdate:open": t[7] ||= (e) => V.value = e ? "all" : null,
						onChange: U
					}, null, 8, [
						"values",
						"providers",
						"batches",
						"counts",
						"open"
					])]),
					m(F).batch ? (n(), k("button", {
						key: 1,
						type: "button",
						class: "ui-link ui-link--danger extract-cancel",
						title: _e.value,
						disabled: !!m(p).state.cancellingBatch,
						onClick: t[8] ||= (e) => m(p).cancelBatch()
					}, "取消当前批次", 8, st)) : u("", !0),
					v("button", {
						type: "button",
						class: "ui-button",
						onClick: t[9] ||= (e) => m(p).exportRows(!0)
					}, "导出当前筛选"),
					v("button", {
						type: "button",
						class: "ui-button ui-refresh-button",
						disabled: m(p).state.loading,
						onClick: In
					}, w(m(p).state.loading ? "刷新中…" : "刷新"), 9, ct),
					v("button", {
						type: "button",
						class: "ui-button ui-button--primary",
						onClick: Pn
					}, "新建批次")
				])]),
				m(p).state.error ? (n(), k("p", lt, [A(w(m(p).state.error) + " ", 1), v("button", {
					type: "button",
					class: "ui-link",
					onClick: In
				}, "重试")])) : u("", !0),
				v("div", {
					ref_key: "tableScroll",
					ref: ee,
					class: "ui-table-scroll extract-table-wrap",
					role: "region",
					"aria-label": "提链任务表格",
					tabindex: "0"
				}, [v("table", ut, [
					t[60] ||= v("colgroup", null, [
						v("col", { class: "extract-col-check" }),
						v("col", { class: "extract-col-email" }),
						v("col", { class: "extract-col-provider" }),
						v("col", { class: "extract-col-mode" }),
						v("col", { class: "extract-col-preflight" }),
						v("col", { class: "extract-col-status" }),
						v("col", { class: "extract-col-payment" }),
						v("col", { class: "extract-col-plus" }),
						v("col", { class: "extract-col-time" }),
						v("col", { class: "extract-col-actions" })
					], -1),
					v("thead", null, [v("tr", null, [
						v("th", dt, [v("input", {
							type: "checkbox",
							"aria-label": "选择本页提链任务",
							checked: B.value,
							onChange: t[10] ||= (e) => Nn(e.target.checked)
						}, null, 40, ft)]),
						(n(), k(h, null, o([
							"query",
							"provider",
							"mode"
						], (e) => v("th", { key: e }, [l(qe, {
							column: e,
							values: H.value,
							providers: J.value,
							batches: m(p).state.batches,
							counts: m(p).state.counts,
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
						t[55] ||= v("th", null, "准备", -1),
						v("th", null, [l(qe, {
							column: "status",
							values: H.value,
							providers: J.value,
							batches: m(p).state.batches,
							counts: m(p).state.counts,
							open: V.value === "status",
							"onUpdate:open": t[11] ||= (e) => V.value = e ? "status" : null,
							onChange: U
						}, null, 8, [
							"values",
							"providers",
							"batches",
							"counts",
							"open"
						])]),
						t[56] ||= v("th", null, "支付", -1),
						t[57] ||= v("th", null, "Plus", -1),
						t[58] ||= v("th", null, "更新时间", -1),
						t[59] ||= v("th", null, "操作", -1)
					])]),
					v("tbody", null, [(n(!0), k(h, null, o(m(p).state.items, (e) => (n(), k("tr", {
						key: String(e.task_id),
						class: O({ "is-selected": I.value.has(String(e.task_id)) })
					}, [
						v("td", pt, [v("input", {
							type: "checkbox",
							"aria-label": `选择提链任务 ${e.task_id}`,
							checked: I.value.has(String(e.task_id)),
							onChange: (t) => Mn(String(e.task_id))
						}, null, 40, mt)]),
						v("td", null, [l(R, {
							text: e.email || "账号未记录",
							secondary: `#${e.task_id}`
						}, null, 8, ["text", "secondary"])]),
						v("td", null, [l(R, {
							text: m(G)(e.provider_id),
							secondary: e.link_type || void 0,
							title: `${m(G)(e.provider_id)}${e.link_type ? " · " + e.link_type : ""}`
						}, {
							default: r(() => [v("span", ht, [v("i", {
								style: g({ background: We(e.provider_id) }),
								"aria-hidden": "true"
							}, null, 4), v("span", gt, w(m(G)(e.provider_id)), 1)])]),
							_: 2
						}, 1032, [
							"text",
							"secondary",
							"title"
						])]),
						v("td", null, [l(R, {
							text: m(de)(e.mode),
							secondary: m(ve)(e) || void 0
						}, null, 8, ["text", "secondary"])]),
						v("td", null, [l(R, {
							text: m(W)(e.preflight_status, "未开始"),
							tone: Ge(e.preflight_status)
						}, null, 8, ["text", "tone"])]),
						v("td", null, [l(ae, {
							"data-extract-result": "",
							label: m(Ue)(e).label,
							tone: m(Ue)(e).tone,
							title: m(Se)(e).detail
						}, {
							details: r(() => [
								v("p", null, w(m(Se)(e).label), 1),
								v("p", null, w(m(Se)(e).detail), 1),
								e.message ? (n(), k("p", _t, w(e.message), 1)) : u("", !0),
								e.error ? (n(), k("p", vt, w(e.error), 1)) : u("", !0),
								e.progress?.label ? (n(), k("p", yt, w(e.progress.label), 1)) : u("", !0)
							]),
							_: 2
						}, 1032, [
							"label",
							"tone",
							"title"
						])]),
						v("td", null, [l(R, {
							text: m(W)(e.payment_phase || e.payment_status, "—"),
							tone: Ke(e.payment_phase || e.payment_status)
						}, null, 8, ["text", "tone"])]),
						v("td", null, [l(R, {
							text: m(W)(e.plus_state || e.plus_status, "未核验"),
							tone: Sn(e.plus_state || e.plus_status)
						}, null, 8, ["text", "tone"])]),
						v("td", null, [l(R, {
							class: "ui-time extract-time-cell",
							text: wn(e.updated_at || e.created_at).text,
							secondary: wn(e.updated_at || e.created_at).secondary,
							title: wn(e.updated_at || e.created_at).full
						}, null, 8, [
							"text",
							"secondary",
							"title"
						])]),
						v("td", null, [v("div", bt, [v("button", {
							type: "button",
							class: "ui-link",
							onClick: (t) => m(T).openDetail(e.task_id)
						}, "详情", 8, xt), v("button", {
							type: "button",
							class: "ui-link",
							disabled: !(e.has_payment_entry || e.has_payment_link || e.has_qr),
							onClick: (t) => He(e.task_id)
						}, "支付入口", 8, St)])])
					], 2))), 128)), m(p).state.items.length ? u("", !0) : (n(), _(ie, {
						key: 0,
						colspan: 10,
						loading: m(p).state.loading,
						error: m(p).state.error ? " " : "",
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
					page: m(F).page,
					size: m(F).size,
					total: m(p).state.total,
					busy: m(p).state.loading,
					"onUpdate:page": fe,
					"onUpdate:size": pe
				}, null, 8, [
					"page",
					"size",
					"total",
					"busy"
				])
			]),
			v("dialog", {
				ref_key: "createDialog",
				ref: M,
				class: "extract-dialog",
				"aria-labelledby": "extract-create-title",
				onCancel: b($, ["prevent"]),
				onClose: $,
				onClick: t[32] ||= (e) => kn(e, M.value, $)
			}, [
				v("header", null, [t[61] ||= v("h2", { id: "extract-create-title" }, "新建提链批次", -1), v("button", {
					type: "button",
					class: "ui-button",
					onClick: $
				}, "关闭")]),
				v("div", Ct, [
					v("div", wt, [
						v("label", null, [t[62] ||= A("批次名称", -1), a(v("input", { "onUpdate:modelValue": t[12] ||= (e) => m(S).state.title = e }, null, 512), [[C, m(S).state.title]])]),
						v("label", null, [t[63] ||= A("账号搜索", -1), a(v("input", {
							"onUpdate:modelValue": t[13] ||= (e) => m(S).state.filters.query = e,
							onInput: t[14] ||= (...e) => m(S).invalidate && m(S).invalidate(...e)
						}, null, 544), [[C, m(S).state.filters.query]])]),
						v("label", null, [t[65] ||= A("来源", -1), a(v("select", {
							"onUpdate:modelValue": t[15] ||= (e) => m(S).state.filters.source = e,
							onChange: t[16] ||= (...e) => m(S).invalidate && m(S).invalidate(...e)
						}, [t[64] ||= v("option", { value: "" }, "全部来源", -1), (n(!0), k(h, null, o(m(c).accountSources || {}, (e, t) => (n(), k("option", {
							key: t,
							value: t
						}, w(e), 9, Tt))), 128))], 544), [[d, m(S).state.filters.source]])]),
						v("label", null, [t[66] ||= A("注册日期从", -1), a(v("input", {
							"onUpdate:modelValue": t[17] ||= (e) => m(S).state.filters.date_from = e,
							type: "date",
							onChange: t[18] ||= (...e) => m(S).invalidate && m(S).invalidate(...e)
						}, null, 544), [[C, m(S).state.filters.date_from]])]),
						v("label", null, [t[67] ||= A("注册日期至", -1), a(v("input", {
							"onUpdate:modelValue": t[19] ||= (e) => m(S).state.filters.date_to = e,
							type: "date",
							onChange: t[20] ||= (...e) => m(S).invalidate && m(S).invalidate(...e)
						}, null, 544), [[C, m(S).state.filters.date_to]])]),
						v("label", null, [t[69] ||= A("提链状态", -1), a(v("select", {
							"onUpdate:modelValue": t[21] ||= (e) => m(S).state.filters.extract_status = e,
							onChange: t[22] ||= (...e) => m(S).invalidate && m(S).invalidate(...e)
						}, [...t[68] ||= [f("<option value=\"not_succeeded\" data-v-3bc12b5d>未成功提链</option><option value=\"all\" data-v-3bc12b5d>全部可用账号</option><option value=\"failed\" data-v-3bc12b5d>失败</option><option value=\"never\" data-v-3bc12b5d>从未提链</option><option value=\"success\" data-v-3bc12b5d>已成功提链</option>", 5)]], 544), [[d, m(S).state.filters.extract_status]])]),
						v("label", null, [t[70] ||= A("套餐优惠", -1), a(v("select", {
							"onUpdate:modelValue": t[23] ||= (e) => m(S).state.filters.promotion = e,
							onChange: t[24] ||= (...e) => m(S).invalidate && m(S).invalidate(...e)
						}, [(n(!0), k(h, null, o(m(le), (e, t) => (n(), k("option", {
							key: t,
							value: t
						}, w(e), 9, Et))), 128))], 544), [[d, m(S).state.filters.promotion]])]),
						v("label", null, [t[71] ||= A("本批运行数量", -1), a(v("input", {
							"onUpdate:modelValue": t[25] ||= (e) => m(S).state.limit = e,
							type: "number",
							min: "1",
							max: "5000",
							step: "1",
							onInput: t[26] ||= (...e) => m(S).invalidate && m(S).invalidate(...e)
						}, null, 544), [[
							C,
							m(S).state.limit,
							void 0,
							{ number: !0 }
						]])]),
						v("label", null, [t[72] ||= A("平台", -1), a(v("select", {
							"onUpdate:modelValue": t[27] ||= (e) => m(S).state.provider = e,
							onChange: Tn
						}, [(n(!0), k(h, null, o(L.value, (e) => (n(), k("option", {
							key: e.id,
							value: e.id
						}, w(e.label || m(G)(e.id)), 9, Dt))), 128)), (n(!0), k(h, null, o(m(S).state.config?.unavailable_providers || [], (e) => (n(), k("option", {
							key: e.id,
							value: e.id,
							disabled: ""
						}, w(e.label || m(G)(e.id)) + "（" + w(e.unavailable_reason || "已停用") + "）", 9, Ot))), 128))], 544), [[d, m(S).state.provider]])]),
						v("label", null, [t[73] ||= A("模式", -1), a(v("select", { "onUpdate:modelValue": t[28] ||= (e) => m(S).state.mode = e }, [(n(!0), k(h, null, o(m(he)(X.value), (e) => (n(), k("option", {
							key: e,
							value: e
						}, w(m(de)(e)), 9, kt))), 128))], 512), [[d, m(S).state.mode]])]),
						v("label", null, [t[74] ||= A("链接类型", -1), a(v("select", { "onUpdate:modelValue": t[29] ||= (e) => m(S).state.type = e }, [(n(!0), k(h, null, o(m(ge)(X.value), (e) => (n(), k("option", {
							key: e,
							value: e
						}, w(m(ce)[e] || e), 9, At))), 128))], 512), [[d, m(S).state.type]])]),
						v("label", null, [t[75] ||= A("并发", -1), a(v("input", {
							"onUpdate:modelValue": t[30] ||= (e) => m(S).state.workers = e,
							type: "number",
							min: "1",
							max: m(S).workersMax(),
							step: "1"
						}, null, 8, jt), [[
							C,
							m(S).state.workers,
							void 0,
							{ number: !0 }
						]])])
					]),
					v("p", Mt, w(m(Te)(m(S).state.filters.promotion)), 1),
					v("p", Nt, w(m(S).state.feedback), 1),
					m(S).state.error ? (n(), k("p", Pt, w(m(S).state.error), 1)) : u("", !0)
				]),
				v("footer", null, [
					v("button", {
						type: "button",
						class: "ui-button",
						disabled: m(S).state.loading || m(S).state.creating,
						onClick: t[31] ||= (...e) => m(S).preview && m(S).preview(...e)
					}, "刷新匹配数量", 8, Ft),
					v("button", {
						type: "button",
						class: "ui-button ui-button--primary primary",
						disabled: m(S).state.creating || !m(S).state.preview?.selected_count,
						onClick: Fn
					}, "创建并运行（" + w(m(S).state.preview?.selected_count || 0) + "）", 9, It),
					v("button", {
						type: "button",
						class: "ui-button",
						onClick: $
					}, "取消")
				])
			], 544),
			v("dialog", {
				ref_key: "detailDialog",
				ref: N,
				class: "extract-dialog",
				"aria-labelledby": "extract-detail-title",
				onCancel: t[44] ||= b((...e) => m(T).closeDetail && m(T).closeDetail(...e), ["prevent"]),
				onClick: t[45] ||= (e) => kn(e, N.value, m(T).closeDetail)
			}, [
				v("header", null, [t[76] ||= v("h2", { id: "extract-detail-title" }, "任务详情", -1), v("button", {
					type: "button",
					class: "ui-button",
					onClick: t[33] ||= (...e) => m(T).closeDetail && m(T).closeDetail(...e)
				}, "关闭")]),
				v("div", Lt, [
					m(T).state.detailLoading ? (n(), k("p", Rt, "正在读取任务详情…")) : u("", !0),
					m(T).state.detailError ? (n(), k("p", zt, w(m(T).state.detailError), 1)) : u("", !0),
					Z.value ? (n(), k(h, { key: 2 }, [
						v("h3", null, w(Z.value.email || "账号未记录") + " · #" + w(Z.value.task_id), 1),
						v("div", Bt, [
							v("button", {
								type: "button",
								class: "ui-button",
								disabled: m(ye)(Z.value),
								onClick: t[34] ||= (e) => m(T).taskAction(Z.value.task_id, "sync_status")
							}, "同步状态", 8, Vt),
							v("button", {
								type: "button",
								class: "ui-button",
								disabled: !m(xe)(Z.value),
								onClick: t[35] ||= (e) => m(T).taskAction(Z.value.task_id, "retry")
							}, "重跑", 8, Ht),
							Z.value.mode === "auto_payment" && Z.value.payment_status !== "paid" ? (n(), k("button", {
								key: 0,
								type: "button",
								class: "ui-button",
								disabled: m(ye)(Z.value),
								onClick: t[36] ||= (e) => m(T).taskAction(Z.value.task_id, "auto_payment")
							}, "查询自动支付", 8, Ut)) : u("", !0),
							v("button", {
								type: "button",
								class: "ui-button",
								onClick: t[37] ||= (e) => m(T).copy(Z.value.task_id, "email")
							}, "复制邮箱"),
							Z.value.account_id ? (n(), k("button", {
								key: 1,
								type: "button",
								class: "ui-button",
								onClick: t[38] ||= (e) => m(T).copy(Z.value.task_id, "at")
							}, "复制 AT")) : u("", !0),
							Z.value.has_extract_link ? (n(), k("button", {
								key: 2,
								type: "button",
								class: "ui-button",
								onClick: t[39] ||= (e) => m(T).showLink(Z.value.task_id, "extract")
							}, "复制提链链接")) : u("", !0),
							Z.value.has_payment_entry || Z.value.has_payment_link || Z.value.has_qr ? (n(), k("button", {
								key: 3,
								type: "button",
								class: "ui-button ui-button--primary",
								onClick: t[40] ||= (e) => He(Z.value.task_id)
							}, "读取支付入口")) : u("", !0)
						]),
						v("p", null, w(m(G)(Z.value.provider_id)) + " · " + w(m(de)(Z.value.mode)) + w(m(ve)(Z.value)), 1),
						v("p", null, w(m(Se)(Z.value).label) + " · " + w(m(Se)(Z.value).detail), 1),
						v("dl", Wt, [
							v("div", null, [t[77] ||= v("dt", null, "准备", -1), v("dd", null, w(m(W)(Z.value.preflight_status, "未开始")), 1)]),
							v("div", null, [t[78] ||= v("dt", null, "提链", -1), v("dd", null, w(m(W)(Z.value.extraction_status)), 1)]),
							v("div", null, [t[79] ||= v("dt", null, "支付", -1), v("dd", null, w(m(W)(Z.value.payment_status)), 1)]),
							v("div", null, [t[80] ||= v("dt", null, "本地 Plus 到账核验", -1), v("dd", null, w(m(W)(Z.value.plus_status, "未核验")), 1)])
						]),
						Z.value.stages ? (n(), k("section", Gt, [t[81] ||= v("h3", null, "执行阶段", -1), (n(!0), k(h, null, o(Z.value.stages, (e, t) => (n(), k("div", {
							key: t,
							class: "extract-stage"
						}, [
							v("strong", null, w({
								prepare: "准备",
								run: "运行",
								verify: "核验"
							}[t] || t), 1),
							A(" · " + w(m(W)(e?.state || e?.status)) + " ", 1),
							v("span", null, w(e?.step), 1)
						]))), 128))])) : u("", !0),
						Z.value.payment_order ? (n(), k("dl", Kt, [
							v("div", null, [t[82] ||= v("dt", null, "支付订单", -1), v("dd", null, w(Z.value.payment_order.remote_order_id || "等待平台回执"), 1)]),
							v("div", null, [t[83] ||= v("dt", null, "支付提交", -1), v("dd", null, w(Z.value.payment_order.submission_state || "响应缺失"), 1)]),
							v("div", null, [t[84] ||= v("dt", null, "支付状态", -1), v("dd", null, w(m(W)(Z.value.payment_order.payment_state, "支付响应缺失")), 1)])
						])) : u("", !0),
						Z.value.reconcile_halt?.halted ? (n(), k("p", qt, w(Z.value.reconcile_halt.label || "已停止自动续查") + " · " + w(Z.value.reconcile_halt.reason), 1)) : u("", !0),
						v("section", Jt, [t[85] ||= v("h3", null, [A("支付凭据与二维码 "), v("small", { style: {
							"font-weight": "500",
							"font-size": "12px",
							color: "var(--ui-color-text-secondary)",
							"margin-left": "6px"
						} }, "支付入口与二维码凭据")], -1), m(T).state.nodeA.loading ? (n(), k("p", Yt, "读取支付入口中…")) : m(T).state.nodeA.error ? (n(), k("div", Xt, [v("p", null, w(m(T).state.nodeA.error), 1), v("button", {
							type: "button",
							class: "ui-button",
							onClick: t[41] ||= (e) => m(T).loadNodeA(Z.value.task_id)
						}, "重新读取支付入口")])) : m(T).state.nodeA.entry ? (n(), k(h, { key: 2 }, [
							v("p", null, "金额 " + w(m(T).state.nodeA.entry.amount ?? "平台未返回") + " " + w(m(T).state.nodeA.entry.currency || "") + " · 有效期 " + w(m(T).state.nodeA.entry.expires_at ? m(me)(m(T).state.nodeA.entry.expires_at) : "平台未返回"), 1),
							v("div", Zt, [(n(), k(h, null, o(["payment_page_url", "payment_url"], (e) => (n(), k(h, { key: e }, [m(Y)(m(T).state.nodeA.entry[e]) ? (n(), k(h, { key: 0 }, [v("a", {
								href: m(Y)(m(T).state.nodeA.entry[e]),
								target: "_blank",
								rel: "noopener noreferrer"
							}, "打开" + w(e === "payment_page_url" ? "支付页面" : "支付入口"), 9, Qt), v("button", {
								type: "button",
								class: "ui-button",
								onClick: (t) => m(T).copyNodeA(e)
							}, "复制" + w(e === "payment_page_url" ? "支付页面" : "支付入口"), 9, $t)], 64)) : u("", !0)], 64))), 64)), m(T).state.nodeA.entry.qr_data ? (n(), k("button", {
								key: 0,
								type: "button",
								class: "ui-button",
								onClick: t[42] ||= (e) => m(T).copyNodeA("qr_data")
							}, "复制二维码内容")) : u("", !0)]),
							Me.value.length && !je.value ? (n(), k("img", {
								key: 0,
								src: Me.value[Ae.value],
								width: "208",
								height: "208",
								alt: "支付二维码",
								referrerpolicy: "no-referrer",
								onError: Ie
							}, null, 40, en)) : je.value ? (n(), k("p", tn, "二维码图片加载失败，可使用支付链接或二维码原文。")) : u("", !0),
							m(T).state.nodeA.entry.qr_data ? (n(), k("pre", nn, w(m(T).state.nodeA.entry.qr_data), 1)) : u("", !0)
						], 64)) : (n(), k("p", rn, "这一步还没有支付入口"))]),
						Z.value.remote_raw ? (n(), k("details", an, [t[86] ||= v("summary", null, "平台原文", -1), v("pre", null, w(typeof Z.value.remote_raw == "object" ? JSON.stringify(Z.value.remote_raw, null, 2) : Z.value.remote_raw), 1)])) : u("", !0),
						v("section", null, [
							t[87] ||= v("h3", null, "执行时间线", -1),
							v("ol", on, [(n(!0), k(h, null, o(m(T).state.detail?.events || [], (e, t) => (n(), k("li", { key: t }, [
								v("strong", null, w(e.label || e.stage || "事件"), 1),
								A(" · " + w(m(W)(e.status, "")) + " · " + w(m(me)(e.at || e.created_at || e.time)), 1),
								e.message ? (n(), k("p", sn, w(e.message), 1)) : u("", !0)
							]))), 128))]),
							m(T).state.detail?.events?.length ? u("", !0) : (n(), k("p", cn, "暂无阶段事件"))
						]),
						m(T).state.detail?.history?.length ? (n(), k("details", ln, [v("summary", null, "历史运行 " + w(m(T).state.detail.history.length) + " 次", 1), (n(!0), k(h, null, o(m(T).state.detail.history, (e, t) => (n(), k("article", { key: String(e.run_id || t) }, [
							v("h4", null, "运行 #" + w(e.run_id || t + 1), 1),
							v("p", un, w(Cn(e)), 1),
							v("pre", null, w(JSON.stringify(e, null, 2)), 1)
						]))), 128))])) : u("", !0),
						v("details", null, [t[88] ||= v("summary", null, "完整任务记录", -1), v("pre", null, w(JSON.stringify(Z.value, null, 2)), 1)])
					], 64)) : u("", !0)
				]),
				v("footer", null, [v("button", {
					type: "button",
					class: "ui-button",
					onClick: t[43] ||= (...e) => m(T).closeDetail && m(T).closeDetail(...e)
				}, "关闭")])
			], 544),
			v("dialog", {
				ref_key: "paymentDialog",
				ref: P,
				class: "extract-dialog",
				"aria-labelledby": "extract-payment-title",
				onCancel: t[50] ||= b((...e) => m(T).closePayment && m(T).closePayment(...e), ["prevent"]),
				onClick: t[51] ||= (e) => kn(e, P.value, m(T).closePayment)
			}, [
				v("header", null, [t[89] ||= v("h2", { id: "extract-payment-title" }, "支付入口", -1), v("button", {
					type: "button",
					class: "ui-button",
					onClick: t[46] ||= (...e) => m(T).closePayment && m(T).closePayment(...e)
				}, "关闭")]),
				v("div", dn, [m(T).state.payment.loading ? (n(), k("p", fn, "读取中…")) : (n(), k(h, { key: 1 }, [m(T).state.payment.error ? (n(), k("div", pn, [v("p", null, w(m(T).state.payment.error), 1), v("button", {
					type: "button",
					class: "ui-button",
					onClick: t[47] ||= (e) => He(m(T).state.payment.taskId)
				}, "重新读取")])) : u("", !0), m(T).state.payment.entry ? (n(), k(h, { key: 1 }, [
					v("dl", mn, [
						v("div", null, [t[90] ||= v("dt", null, "金额", -1), v("dd", null, w(m(T).state.payment.entry.amount ?? "平台未返回") + " " + w(m(T).state.payment.entry.currency || ""), 1)]),
						v("div", null, [t[91] ||= v("dt", null, "平台支付状态", -1), v("dd", null, w(m(we)(m(T).state.payment.entry.payment_status)), 1)]),
						v("div", null, [t[92] ||= v("dt", null, "平台 Plus 核验", -1), v("dd", null, w(m(we)(m(T).state.payment.entry.platform_plus_status, !0)), 1)]),
						v("div", null, [t[93] ||= v("dt", null, "有效期至", -1), v("dd", null, w(m(T).state.payment.entry.expires_at ? `${m(me)(m(T).state.payment.entry.expires_at)} · ${m(ke)(m(T).state.payment.entry.expires_at, ze.value)}` : "平台未返回"), 1)])
					]),
					t[96] ||= v("p", { class: "extract-hint" }, "平台 Plus 状态供参考，本地到账以任务中的“Plus 到账核验”为准。", -1),
					(n(), k(h, null, o(["payment_page_url", "payment_url"], (e) => v("section", { key: e }, [v("h3", null, w(e === "payment_page_url" ? "支付页面" : "支付入口"), 1), (e === "payment_page_url" ? Ee.value : Oe.value) ? (n(), k(h, { key: 0 }, [v("div", hn, [v("a", {
						href: e === "payment_page_url" ? Ee.value : Oe.value,
						target: "_blank",
						rel: "noopener noreferrer"
					}, "打开", 8, gn), v("button", {
						type: "button",
						class: "ui-button",
						onClick: (t) => m(T).copyPayment(e)
					}, "复制", 8, _n)]), v("pre", null, w(e === "payment_page_url" ? Ee.value : Oe.value), 1)], 64)) : (n(), k("p", vn, "平台未返回"))])), 64)),
					v("section", null, [t[94] ||= v("h3", null, "支付二维码", -1), Be.value.length && !Re.value ? (n(), k("img", {
						key: 0,
						src: Be.value[Le.value],
						width: "208",
						height: "208",
						alt: "平台返回的支付二维码",
						referrerpolicy: "no-referrer",
						onError: Ve
					}, null, 40, yn)) : (n(), k("p", bn, w(Re.value ? "二维码图片加载失败。" : "平台未返回二维码图片。") + "可使用支付链接或复制下方二维码原文。", 1))]),
					v("section", null, [t[95] ||= v("h3", null, "二维码原文", -1), m(T).state.payment.entry.qr_data ? (n(), k(h, { key: 0 }, [v("button", {
						type: "button",
						class: "ui-button",
						onClick: t[48] ||= (e) => m(T).copyPayment("qr_data")
					}, "复制二维码内容"), v("pre", null, w(m(T).state.payment.entry.qr_data), 1)], 64)) : (n(), k("p", xn, "平台未返回"))])
				], 64)) : u("", !0)], 64))]),
				v("footer", null, [v("button", {
					type: "button",
					class: "ui-button",
					onClick: t[49] ||= (...e) => m(T).closePayment && m(T).closePayment(...e)
				}, "关闭")])
			], 544)
		], 8, Je));
	}
}), [["__scopeId", "data-v-3bc12b5d"]]);
// src/features/extract/useExtractStats.ts
function Cn(t = {}) {
	let n = t.api || H(t), r = e({
		days: 30,
		provider: "",
		data: null,
		scope: "",
		error: "",
		loading: !1,
		visible: t.visible !== !1,
		providers: { ...oe }
	}), i = !1, a = 0, o, s = null, c = () => !i && r.visible && !document.hidden;
	async function l() {
		if (!c()) return;
		let e = ++a, i = `${r.days}:${r.provider}`, l = s?.scope === i ? s.data : null;
		o?.abort(), o = new AbortController(), r.loading = !0, r.error = "", r.data = l;
		try {
			let l = await n.analytics(r.days, r.provider, o.signal);
			if (e !== a || !c()) return;
			r.data = l, r.scope = i, s = {
				scope: i,
				data: l
			};
			for (let e of l.providers || []) e.provider_id && (r.providers[e.provider_id] = oe[e.provider_id] || e.provider_id);
			t.onReady?.();
		} catch (t) {
			e === a && c() && (r.error = X(t), r.data = l);
		} finally {
			e === a && (r.loading = !1);
		}
	}
	function u() {
		a++, o?.abort(), r.loading = !1;
	}
	function d(e) {
		r.visible = e, e ? l() : u();
	}
	function f() {
		document.hidden ? u() : r.visible && l();
	}
	document.addEventListener("visibilitychange", f);
	function p() {
		i = !0, u(), document.removeEventListener("visibilitychange", f);
	}
	return {
		state: r,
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
}, hr = /*#__PURE__*/ E(/* @__PURE__ */ t({
	__name: "ExtractStats",
	props: { deps: {} },
	setup(e, { expose: t }) {
		let r = Cn(e.deps || {}), { state: i } = r, c = x(() => i.data), l = x(() => c.value?.totals || {}), f = x(() => c.value?.current || {}), p = x(() => c.value?.daily || []), _ = x(() => p.value.at(-1) || {}), b = x(() => Object.entries(i.providers).filter(([e]) => e !== "lumen")), S = x(() => (c.value?.failures || []).filter((e) => K(e.count) > 0).sort((e, t) => K(t.count) - K(e.count)).slice(0, 5)), C = x(() => Math.max(1, ...S.value.map((e) => K(e.count)))), T = [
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
		], E = x(() => p.value.some((e) => K(e.total) > 0)), D = x(() => {
			let e = Math.max(1, ...p.value.flatMap((e) => T.map((t) => K(e[t.key]))));
			return e <= 4 ? 4 : Math.ceil(e / 4) * 4;
		}), j = (e) => 48 + (p.value.length === 1 ? 406 : e * 812 / Math.max(1, p.value.length - 1)), M = (e) => 22 + 184 * (1 - K(e) / D.value), N = x(() => [.../* @__PURE__ */ new Set([
			0,
			...p.value.map((e, t) => t).filter((e) => e % Math.max(1, Math.ceil(p.value.length / 7)) === 0),
			p.value.length - 1
		])].filter((e) => e >= 0)), P = (e) => p.value.map((t, n) => `${n ? "L" : "M"}${j(n).toFixed(2)},${M(t[e]).toFixed(2)}`).join(" "), F = (e) => K(l.value.total) ? Math.min(100, K(e.total) / K(l.value.total) * 100) : 0;
		function I(e) {
			r.setVisible(e);
		}
		return s(() => void r.load()), y(r.destroy), t({
			load: r.load,
			setVisible: I
		}), (e, t) => (n(), k("section", {
			class: "extract-stats-page",
			"aria-busy": m(i).loading
		}, [
			v("div", Tn, [
				v("div", En, [(n(), k(h, null, o([
					7,
					30,
					90
				], (e) => v("button", {
					key: e,
					type: "button",
					"data-extract-stats-days": e,
					"aria-pressed": m(i).days === e,
					onClick: (t) => {
						m(i).days = e, m(r).load();
					}
				}, "近 " + w(e) + " 天", 9, Dn)), 64))]),
				v("label", null, [t[5] ||= A("平台", -1), a(v("select", {
					"onUpdate:modelValue": t[0] ||= (e) => m(i).provider = e,
					"data-extract-stats-provider": "",
					onChange: t[1] ||= (...e) => m(r).load && m(r).load(...e)
				}, [t[4] ||= v("option", { value: "" }, "全部平台", -1), (n(!0), k(h, null, o(b.value, ([e, t]) => (n(), k("option", {
					key: e,
					value: e
				}, w(t), 9, On))), 128))], 544), [[d, m(i).provider]])]),
				v("button", {
					type: "button",
					class: "ui-refresh-button",
					"data-extract-stats-refresh": "",
					disabled: m(i).loading,
					onClick: t[2] ||= (...e) => m(r).load && m(r).load(...e)
				}, "刷新", 8, kn),
				v("span", $, w(m(i).loading ? "正在汇总提链任务…" : c.value?.generated_at ? `更新于 ${m(me)(c.value.generated_at)}` : ""), 1)
			]),
			m(i).error ? (n(), k("div", An, [v("span", null, w(m(i).data ? "刷新失败，以下保留上次统计。" : "未取得所选范围的统计。") + w(m(i).error), 1), v("button", {
				type: "button",
				"data-extract-stats-retry": "",
				onClick: t[3] ||= (...e) => m(r).load && m(r).load(...e)
			}, "重试")])) : u("", !0),
			!c.value && m(i).loading ? (n(), k("div", jn, "正在汇总提链任务…")) : u("", !0),
			c.value ? (n(), k(h, { key: 2 }, [
				v("section", Mn, [t[9] ||= v("div", { class: "es-panel-header" }, [v("h2", null, "今日与当前"), v("span", null, "今日任务按北京时间创建日归属")], -1), v("dl", null, [
					v("div", null, [t[6] ||= v("dt", null, "今日任务出链", -1), v("dd", null, w(m(q)(_.value.extracted)), 1)]),
					v("div", null, [t[7] ||= v("dt", null, "今日任务 Plus", -1), v("dd", null, w(m(q)(_.value.plus_confirmed)), 1)]),
					v("div", null, [t[8] ||= v("dt", null, [A("当前待支付"), v("small", null, "全部日期")], -1), v("dd", null, w(m(q)(f.value.awaiting_payment)), 1)])
				])]),
				v("div", Nn, [v("span", null, w(c.value.date_from || "—") + " — " + w(c.value.date_to || "—"), 1), t[10] ||= v("span", null, "按北京时间任务创建日归属", -1)]),
				v("div", Pn, [(n(), k(h, null, o([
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
				], (e) => v("article", {
					key: e.key,
					class: O(["es-metric", `es-metric--${e.key}`])
				}, [
					v("span", null, w(e.label), 1),
					v("strong", null, w(m(q)(l.value[e.key])), 1),
					v("small", null, w(e.hint), 1)
				], 2)), 64))]),
				v("div", Fn, [v("section", In, [t[17] ||= v("div", { class: "es-panel-header" }, [v("h2", null, "转化与耗时"), v("span", null, "未结束任务不进入成功率分母")], -1), v("dl", Ln, [
					v("div", null, [
						t[11] ||= v("dt", null, "提链成功率", -1),
						v("dd", null, w(m(fe)(l.value.extraction_rate)), 1),
						t[12] ||= v("span", null, "已出链 /（已出链 + 提链失败）", -1),
						v("small", null, "出链 " + w(m(q)(l.value.extracted)) + " · 失败 " + w(m(q)(l.value.extraction_failed)), 1)
					]),
					v("div", null, [
						t[13] ||= v("dt", null, "支付成功率", -1),
						v("dd", null, w(m(fe)(l.value.payment_rate)), 1),
						t[14] ||= v("span", null, "已支付 /（已支付 + 支付失败）", -1),
						v("small", null, "支付 " + w(m(q)(l.value.paid)) + " · 失败 " + w(m(q)(l.value.payment_failed)), 1)
					]),
					v("div", null, [
						t[15] ||= v("dt", null, "平均耗时", -1),
						v("dd", null, w(m(pe)(l.value.avg_seconds)), 1),
						t[16] ||= v("span", null, "最新成功运行的总耗时", -1)
					])
				])]), v("section", Rn, [
					t[18] ||= v("div", { class: "es-panel-header" }, [v("h2", null, "区间任务状态"), v("span", null, "所选范围的最新结果")], -1),
					v("dl", zn, [(n(), k(h, null, o([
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
					], (e) => v("div", { key: e.key }, [v("dt", null, w(e.label), 1), v("dd", null, w(m(q)(l.value[e.key])), 1)])), 64))]),
					v("p", Bn, w(m(i).provider ? "当前所选平台" : "当前全部平台") + "，全部日期：处理中 " + w(m(q)(f.value.processing)) + " · 待支付 " + w(m(q)(f.value.awaiting_payment)), 1)
				])]),
				v("div", Vn, [v("section", Hn, [
					t[23] ||= v("div", { class: "es-panel-header" }, [v("h2", null, "每日趋势"), v("span", null, "按北京时间任务创建日归属")], -1),
					E.value ? (n(), k(h, { key: 0 }, [v("div", Un, [(n(), k(h, null, o(T, (e) => v("span", {
						key: e.key,
						class: O(`es-series--${e.tone}`)
					}, w(e.label), 3)), 64))]), (n(), k("svg", Wn, [
						t[19] ||= v("title", null, "每日提链趋势，完整数据见下方表格", -1),
						(n(), k(h, null, o([
							0,
							1,
							2,
							3,
							4
						], (e) => v("g", { key: e }, [v("line", {
							x1: "48",
							x2: "860",
							y1: M(D.value * e / 4),
							y2: M(D.value * e / 4),
							class: "es-chart-gridline"
						}, null, 8, Gn), v("text", {
							x: "38",
							y: M(D.value * e / 4) + 4,
							"text-anchor": "end",
							class: "es-chart-label"
						}, w(m(q)(D.value * e / 4)), 9, Kn)])), 64)),
						(n(!0), k(h, null, o(N.value, (e) => (n(), k("text", {
							key: e,
							x: j(e),
							y: "232",
							"text-anchor": "middle",
							class: "es-chart-label"
						}, w(String(p.value[e]?.date || "").slice(5)), 9, qn))), 128)),
						(n(), k(h, null, o(T, (e) => v("path", {
							key: e.key,
							d: P(e.key),
							class: O(["es-chart-line", `es-series--${e.tone}`])
						}, null, 10, Jn)), 64)),
						(n(), k(h, null, o(T, (e) => v("g", { key: `${e.key}-pts` }, [(n(!0), k(h, null, o(p.value, (t, r) => (n(), k("circle", {
							key: `${e.key}-${t.date}`,
							cx: j(r),
							cy: M(t[e.key]),
							r: "3",
							class: O(["es-chart-point", `es-series--${e.tone}`])
						}, [v("title", null, w(t.date) + " · " + w(e.label) + "：" + w(m(q)(t[e.key])), 1)], 10, Yn))), 128))])), 64))
					]))], 64)) : (n(), k("div", Xn, [...t[20] ||= [v("strong", null, "这个时间段还没有提链任务", -1), v("p", null, "选择其他时间范围，或在提链工作台新建批次。", -1)]])),
					p.value.length ? (n(), k("details", Zn, [t[22] ||= v("summary", null, "查看每日明细数据", -1), v("div", Qn, [v("table", $n, [t[21] ||= v("thead", null, [v("tr", null, [
						v("th", null, "日期（北京时间）"),
						v("th", null, "任务总数"),
						v("th", null, "已出链"),
						v("th", null, "已支付"),
						v("th", null, "Plus 已确认")
					])], -1), v("tbody", null, [(n(!0), k(h, null, o(p.value, (e) => (n(), k("tr", { key: e.date }, [
						v("th", null, w(e.date), 1),
						v("td", null, w(m(q)(e.total)), 1),
						v("td", null, w(m(q)(e.extracted)), 1),
						v("td", null, w(m(q)(e.paid)), 1),
						v("td", null, w(m(q)(e.plus_confirmed)), 1)
					]))), 128))])])])])) : u("", !0)
				]), v("section", er, [v("div", tr, [t[24] ||= v("h2", null, "失败分类", -1), v("span", null, w(m(q)(l.value.failed)) + " 个失败任务", 1)]), S.value.length ? (n(), k("ol", nr, [(n(!0), k(h, null, o(S.value, (e) => (n(), k("li", { key: e.code || e.label }, [
					v("div", null, [v("span", null, w(e.label || e.code || "原因未记录"), 1), v("strong", null, w(m(q)(e.count)), 1)]),
					v("div", rr, [v("span", { style: g({ width: `${m(K)(e.count) / C.value * 100}%` }) }, null, 4)]),
					v("code", null, w(e.code || "未记录错误码"), 1)
				]))), 128))])) : (n(), k("div", ir, [...t[25] ||= [v("strong", null, "暂无失败记录", -1), v("p", null, "所选范围没有失败任务。", -1)]]))])]),
				v("section", ar, [t[28] ||= v("div", { class: "es-panel-header" }, [v("h2", null, "平台对比"), v("span", null, "支付成功与 Plus 到账分别统计")], -1), c.value.providers?.length ? (n(), k("div", or, [v("table", sr, [t[26] ||= v("thead", null, [v("tr", null, [
					v("th", null, "平台"),
					v("th", null, "任务数"),
					v("th", null, "已出链"),
					v("th", { title: "已出链 /（已出链 + 提链失败）" }, "提链成功率"),
					v("th", null, "已支付"),
					v("th", { title: "已支付 /（已支付 + 支付失败）" }, "支付成功率"),
					v("th", null, "Plus 已确认"),
					v("th", null, "失败"),
					v("th", null, "处理中"),
					v("th", { title: "最新成功运行的平均总耗时" }, "平均耗时")
				])], -1), v("tbody", null, [(n(!0), k(h, null, o(c.value.providers, (e) => (n(), k("tr", { key: e.provider_id }, [
					v("th", null, w(m(G)(e.provider_id)), 1),
					v("td", null, w(m(q)(e.total)), 1),
					v("td", null, w(m(q)(e.extracted)), 1),
					v("td", { title: `已出链 ${m(q)(e.extracted)}，提链失败 ${m(q)(e.extraction_failed)}` }, w(m(fe)(e.extraction_rate)), 9, cr),
					v("td", null, w(m(q)(e.paid)), 1),
					v("td", { title: `已支付 ${m(q)(e.paid)}，支付失败 ${m(q)(e.payment_failed)}` }, w(m(fe)(e.payment_rate)), 9, lr),
					v("td", null, w(m(q)(e.plus_confirmed)), 1),
					v("td", null, w(m(q)(e.failed)), 1),
					v("td", null, w(m(q)(e.processing)), 1),
					v("td", null, w(m(pe)(e.avg_seconds)), 1)
				]))), 128))])])])) : (n(), k("div", ur, [...t[27] ||= [v("strong", null, "暂无平台数据", -1), v("p", null, "所选范围没有提链任务。", -1)]]))]),
				v("section", dr, [t[30] ||= v("div", { class: "es-panel-header" }, [v("h2", null, "模式分布"), v("span", null, "所选范围内的任务组成")], -1), c.value.modes?.length ? (n(), k("div", fr, [(n(!0), k(h, null, o(c.value.modes, (e) => (n(), k("article", {
					key: e.mode,
					class: "es-mode"
				}, [
					v("div", null, [v("h3", null, w(m(de)(e.mode)), 1), v("span", null, w(m(K)(l.value.total) ? m(fe)(F(e) / 100) : "—"), 1)]),
					v("strong", null, [A(w(m(q)(e.total)), 1), t[29] ||= v("small", null, " 个任务", -1)]),
					v("div", pr, [v("span", { style: g({ width: `${F(e)}%` }) }, null, 4)]),
					v("dl", null, [(n(), k(h, null, o([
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
					], (t) => v("div", { key: t.key }, [v("dt", null, w(t.label), 1), v("dd", null, w(m(q)(e[t.key])), 1)])), 64))])
				]))), 128))])) : (n(), k("div", mr, "暂无模式数据"))])
			], 64)) : u("", !0)
		], 8, wn));
	}
}), [["__scopeId", "data-v-9a415bbe"]]);
// src/extract.ts
function gr(e, t = {}) {
	let n = S(Sn, { deps: t }), r = n.mount(e);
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
	let n = S(hr, { deps: t }), r = n.mount(e);
	return {
		load: r.load,
		setVisible: r.setVisible,
		destroy: () => n.unmount()
	};
}
export { _r as mountExtractStats, gr as mountExtractWorkbench };
