import { $ as e, C as t, F as n, H as r, K as i, L as a, M as o, S as s, _ as c, a as l, d as u, dt as d, g as f, h as p, i as m, j as h, l as g, lt as _, m as v, mt as y, n as b, o as x, pt as S, s as C, tt as w, v as T, w as E, x as D } from "./_plugin-vue_export-helper-PNBfOiF6.js";
import { C as O, I as k, S as A, T as j, a as M, b as N, c as P, g as F, k as I, n as L, r as R, s as z, t as ee, v as B, x as V, y as H } from "./DiagnosticPanel-Cbq5JE81.js";
import { t as te } from "./useNativeDialog-B9Yd_dZw.js";
import { t as U } from "./errorLabels-BBfo7YJe.js";
import { n as W, t as G } from "./time-DOD6oyhP.js";
import { n as K, r as ne } from "./client-B5R_MNgP.js";
import { t as re } from "./toast-T1KNFB7d.js";
import { a as q, r as J } from "./taskIds-BlchWwUp.js";
// src/features/registration/RegistrationProgress.vue?vue&type=script&setup=true&lang.ts
var ie = { class: "registration-progress" }, ae = {
	key: 1,
	class: "registration-stage-heading"
}, oe = { key: 0 }, se = [
	"title",
	"aria-pressed",
	"onClick"
], ce = { class: "registration-step-title" }, le = {
	key: 0,
	class: "registration-step-mark",
	"aria-hidden": "true"
}, ue = {
	key: 1,
	class: "registration-step-mark",
	"aria-hidden": "true"
}, de = {
	key: 2,
	class: "registration-step-dot is-pulse",
	"aria-hidden": "true"
}, fe = {
	key: 3,
	class: "registration-step-dot is-warning",
	"aria-hidden": "true"
}, pe = {
	key: 4,
	class: "registration-step-dot is-muted",
	"aria-hidden": "true"
}, me = { class: "registration-step-name" }, he = { class: "registration-step-meta" }, ge = { class: "registration-step-state" }, _e = { "data-registration-step-duration": "" }, ve = {
	key: 0,
	class: "registration-step-pause"
}, ye = {
	key: 1,
	class: "registration-step-dep"
}, be = ["aria-label", "onClick"], xe = ["data-tone"], Se = {
	class: "registration-stage-selected-info",
	"aria-live": "polite"
}, Ce = { class: "registration-stage-selected-head" }, we = { class: "registration-stage-selected-state" }, Te = { key: 0 }, Ee = { key: 1 }, De = { class: "registration-batch-actions registration-stage-selected-actions" }, Oe = ["aria-label"], ke = {
	key: 4,
	class: "registration-step-note"
}, Ae = {
	key: 5,
	class: "registration-relations-details"
}, je = { class: "registration-relations-list" }, Me = { class: "registration-relations-head" }, Ne = { class: "registration-relations-state" }, Pe = { class: "registration-dialog-title" }, Fe = ["data-tone"], Ie = { class: "registration-dialog-body" }, Le = {
	key: 0,
	class: "registration-dialog-pause"
}, Re = /* @__PURE__ */ t({
	__name: "RegistrationProgress",
	props: {
		job: {},
		active: { type: Boolean },
		inline: { type: Boolean },
		focusFailure: { type: Boolean }
	},
	emits: ["log", "child"],
	setup(e, { emit: t }) {
		let r = e, i = t, o = v(() => r.job?.progress?.diagnostic_state ? r.job.progress : r.job), l = v(() => {
			let e = [
				r.job?.progress,
				r.job?.progress_snapshot,
				r.job?.progress_v2
			].find((e) => Array.isArray(e?.main_steps))?.main_steps || Object.entries(r.job?.progress_steps || {}).map(([e, t]) => ({
				id: e,
				...t
			}));
			return P(e.map((e, t) => ({
				...e,
				id: String(e.id || e.step_id || e.key || `step-${t + 1}`),
				label: e.label || e.name || e.id || e.step_id
			})));
		}), m = w(), h = w(), b = w(), x = v(() => {
			if (!r.inline) return;
			if (b.value) return l.value.find((e) => V(e) === b.value);
			if (!r.focusFailure) return;
			let e = String(F(r.job?.progress?.failure).step_id || "");
			return l.value.find((t) => V(t) === e) || l.value.find((e) => O(e) === "failed");
		});
		function C(e) {
			r.inline ? b.value = V(e) : i("log", V(e));
		}
		te(h, () => !!m.value && r.active, () => r.active);
		let E = (e) => k(N(e)), D = v(() => {
			let e = l.value.length;
			return e <= 1 ? 1 : e === 2 ? 2 : e === 3 || e === 6 ? 3 : e === 4 || e === 7 || e === 8 ? 4 : 5;
		});
		function j(e) {
			let t = [];
			return e.depends_on?.length && t.push("前置：" + e.depends_on.map((e) => {
				let t = l.value.find((t) => t.id === e || V(t) === e);
				return t ? A(t) : e;
			}).join("、")), e.execution?.condition?.label && t.push("条件：" + e.execution.condition.label), e.execution?.parallel_group && t.push("并行：" + e.execution.parallel_group), t.join(" · ");
		}
		function I(e) {
			let t = h.value;
			if (!t || e.target !== t) return;
			let n = t.getBoundingClientRect();
			(e.clientX < n.left || e.clientX > n.right || e.clientY < n.top || e.clientY > n.bottom) && (m.value = void 0);
		}
		function H(e) {
			let t = F(e.debug_pause);
			return t.state === "paused" ? `调试暂停 · 等待结束调试${t.paused_at ? ` · 暂停于 ${W(t.paused_at)}` : " · 暂停时间未记录"}${t.hold_until ? ` · 保留至 ${W(t.hold_until)}` : ""}` : "";
		}
		function U(e) {
			let t = e.attempts || [], n = e.children || [], i = (e) => e.raw_stage_label || n.find((t) => t.id === e.raw_stage)?.label || e.raw_stage || "阶段", a = [...new Set(t.map(i))];
			return [
				`${A(e)} · ${z(e)}`,
				H(e),
				e.reason || e.message || "",
				`开始：${W(e.started_at)}`,
				`结束：${W(e.completed_at)}`,
				`耗时：${E(e)}`,
				a.length ? `已记录阶段：${a.join("、")}` : "",
				n.length ? `子步骤（${n.length}）` : "",
				...n.map((e) => `${A(e)} · ${z(e)} · ${E(e)}${e.reason || e.message ? `\n${e.reason || e.message}` : ""}`),
				t.length ? `阶段事件（${t.length} 条）` : "",
				...t.map((e, t) => `${t + 1}. ${i(e)} · ${B(e.display_status || e.state)}${e.created_at ? ` · ${W(e.created_at)}` : e.event_time_known === !1 ? " · 发生时间未记录" : ""}${e.message ? `\n${e.message}` : ""}`),
				r.inline ? "点击步骤查看阶段摘要" : "点击步骤查看对应日志"
			].filter(Boolean).join("\n");
		}
		return (t, r) => (n(), T("div", ie, [
			["ready", "stale"].includes(o.value?.diagnostic_state) ? (n(), f(ee, {
				key: 0,
				diagnostic: o.value.diagnostic,
				state: o.value.diagnostic_state,
				revision: o.value.diagnostic_revision,
				raw: e.job.error_message,
				onChild: r[0] ||= (e, t) => i("child", e, t)
			}, null, 8, [
				"diagnostic",
				"state",
				"revision",
				"raw"
			])) : c("", !0),
			l.value.length ? (n(), T("div", ae, [e.inline ? (n(), T("h3", oe, "执行阶段")) : c("", !0), r[6] ||= p("p", { class: "registration-step-note" }, "按首次记录排列，不代表固定执行顺序", -1)])) : c("", !0),
			l.value.length ? (n(), T("ul", {
				key: 2,
				class: d(["registration-steps", `is-count-${l.value.length === 1 ? "1" : l.value.length === 2 ? "2" : "many"}`]),
				style: S({ "--reg-step-cols": D.value }),
				"aria-label": "注册执行阶段，排列不代表固定顺序"
			}, [(n(!0), T(u, null, a(l.value, (t) => (n(), T("li", {
				key: _(V)(t),
				class: d([`is-${_(O)(t)}`, { "is-inspected": x.value === t }])
			}, [p("button", {
				type: "button",
				title: U(t),
				"aria-pressed": e.inline ? x.value === t : void 0,
				onClick: (e) => C(t)
			}, [
				p("strong", ce, [_(O)(t) === "success" || _(O)(t) === "recovered" ? (n(), T("span", le, "✓")) : [
					"failed",
					"request_unknown",
					"manual_reconcile",
					"password_confirmation_pending"
				].includes(_(O)(t)) ? (n(), T("span", ue, "!")) : [
					"running",
					"active",
					"queued",
					"waiting",
					"awaiting_confirmation"
				].includes(_(O)(t)) ? (n(), T("span", de)) : [
					"stopped",
					"interrupted",
					"debug_paused",
					"attention_required",
					"partial_success",
					"unconfirmed",
					"record_incomplete",
					"deferred"
				].includes(_(O)(t)) ? (n(), T("span", fe)) : (n(), T("span", pe)), p("span", me, y(_(A)(t)), 1)]),
				p("span", he, [p("small", ge, y(_(z)(t)), 1), p("small", _e, "耗时 " + y(E(t)), 1)]),
				(n(!0), T(u, null, a(_(M)(t), (e) => (n(), T("small", {
					key: e,
					class: "registration-step-marker"
				}, y(e), 1))), 128)),
				H(t) ? (n(), T("small", ve, y(H(t)), 1)) : c("", !0),
				j(t) ? (n(), T("span", ye, y(j(t)), 1)) : c("", !0)
			], 8, se), e.inline ? c("", !0) : (n(), T("button", {
				key: 0,
				type: "button",
				"aria-label": `查看${_(A)(t)}的关系与证据`,
				onClick: (e) => m.value = t
			}, "详情", 8, be))], 2))), 128))], 6)) : c("", !0),
			x.value ? (n(), T("div", {
				key: 3,
				class: "registration-stage-selected",
				"data-tone": _(O)(x.value)
			}, [p("div", Se, [p("div", Ce, [p("strong", null, y(_(A)(x.value)), 1), p("span", we, " · " + y(_(z)(x.value)), 1)]), x.value.reason || x.value.message ? (n(), T("p", Te, y(x.value.reason || x.value.message), 1)) : e.focusFailure && _(V)(x.value) === _(F)(e.job.progress?.failure).step_id && _(F)(e.job.progress?.failure).message ? (n(), T("p", Ee, y(_(F)(e.job.progress?.failure).message), 1)) : c("", !0)]), p("div", De, [p("button", {
				type: "button",
				class: "registration-stage-btn-detail",
				"aria-label": `查看${_(A)(x.value)}的关系与证据`,
				onClick: r[1] ||= (e) => m.value = x.value
			}, "阶段详情", 8, Oe), p("button", {
				type: "button",
				class: "registration-stage-btn-log",
				onClick: r[2] ||= (e) => i("log", _(V)(x.value))
			}, "阶段日志")])], 8, xe)) : l.value.length ? c("", !0) : (n(), T("p", ke, "暂无阶段记录，可查看任务日志。")),
			l.value.length ? (n(), T("details", Ae, [r[7] ||= p("summary", null, "依赖与执行记录", -1), p("div", je, [(n(!0), T(u, null, a(l.value, (e) => (n(), T("div", {
				key: _(V)(e),
				class: "registration-relations-item"
			}, [p("div", Me, [p("strong", null, y(_(A)(e)), 1), p("span", Ne, y(_(z)(e)), 1)]), s(R, {
				step: e,
				siblings: l.value
			}, null, 8, ["step", "siblings"])]))), 128))])])) : c("", !0),
			p("dialog", {
				ref_key: "dialog",
				ref: h,
				class: "registration-dialog registration-step-dialog",
				"aria-label": "注册步骤关系与证据",
				onCancel: r[4] ||= g((e) => m.value = void 0, ["prevent"]),
				onClose: r[5] ||= (e) => m.value = void 0,
				onClick: I
			}, [p("header", null, [p("div", Pe, [p("h3", null, y(m.value ? _(A)(m.value) : "步骤详情"), 1), m.value ? (n(), T("span", {
				key: 0,
				class: "registration-dialog-pill",
				"data-tone": _(O)(m.value)
			}, y(_(z)(m.value)), 9, Fe)) : c("", !0)]), p("button", {
				type: "button",
				class: "ui-button registration-dialog-close",
				onClick: r[3] ||= (e) => m.value = void 0
			}, "关闭")]), p("div", Ie, [m.value && H(m.value) ? (n(), T("p", Le, y(H(m.value)), 1)) : c("", !0), m.value ? (n(), f(L, {
				key: 1,
				step: m.value,
				siblings: l.value
			}, null, 8, ["step", "siblings"])) : c("", !0)])], 544)
		]));
	}
}), ze = [
	{
		key: "all",
		label: "全部"
	},
	{
		key: "success",
		label: "成功"
	},
	{
		key: "failed",
		label: "失败"
	},
	{
		key: "running",
		label: "运行"
	},
	{
		key: "queued",
		label: "排队"
	},
	{
		key: "other",
		label: "其他"
	}
], Y = (e) => e.display_status || e.status || "";
function X(e) {
	let t = Y(e);
	return t === "success" || t === "failed" ? t : ["running", "stopping"].includes(t) ? "running" : [
		"pending",
		"queued",
		"waiting"
	].includes(t) ? "queued" : "other";
}
var Be = (e, t, n) => {
	let r = (t ? Date.parse(j(t)) : n ?? NaN) - Date.parse(j(e));
	return Number.isFinite(r) && r >= 0 ? k(r) : "";
}, Ve = (e) => e.toLocaleString("zh-CN"), He = (e) => F(F(e.progress).failure);
function Ue(e) {
	if (!e || !Number.isFinite(Date.parse(e))) return null;
	let { text: t, secondary: n } = G(e);
	return {
		label: n ? `${t.slice(5)} ${n}` : t,
		full: n ? `${t} ${n}` : t
	};
}
function We(e, t) {
	let n = I({
		...e,
		task_type: "registration"
	});
	if (n) return [n.label, n.secondary].filter(Boolean).join(" · ");
	if (t === "failed" || Y(e) === "partial_success") {
		let t = e.error_info ? U(F(e.error_info)) : "", n = j(He(e).label);
		return t && t !== "执行异常" ? t : n && Array.from(n).length <= 10 ? n : t || "执行异常";
	}
	return t === "running" || t === "queued" ? j(F(F(e.progress).current).label) : "";
}
function Ge(e) {
	if (e && typeof e == "object") return !0;
	if (typeof e != "string") return !1;
	let t = e.trim();
	return t.startsWith("{") && t.endsWith("}") || t.startsWith("[") && t.endsWith("]") || t.length > 140 || t.includes("\n");
}
function Ke(e) {
	if (e == null) return "";
	if (typeof e == "object") try {
		return JSON.stringify(e, null, 2);
	} catch {
		return String(e);
	}
	let t = String(e), n = t.trim();
	if (n.startsWith("{") && n.endsWith("}") || n.startsWith("[") && n.endsWith("]")) try {
		return JSON.stringify(JSON.parse(n), null, 2);
	} catch {
		return t;
	}
	return t;
}
function qe(e) {
	let t = e.status_counts || {}, n = Number(t.running || 0) + Number(t.stopping || 0), r = Number(t.pending || 0), i = e.created_at ? W(e.created_at).replace(/:\d{2}$/, "") : String(e.batch_id), a = Number(t.partial_success || 0);
	return `${i} · ${n || r ? `运行 ${n} / 等待 ${r}` : [
		`成功 ${t.success || 0}`,
		...a ? [`部分 ${a}`] : [],
		`失败 ${t.failed || 0}`
	].join(" / ")}`;
}
// src/features/registration/RegistrationBatchHeader.vue?vue&type=script&setup=true&lang.ts
var Je = { class: "registration-batch-header" }, Ye = { class: "registration-batch-title" }, Xe = ["data-tone"], Ze = {
	key: 1,
	class: "registration-hint"
}, Qe = {
	key: 0,
	class: "registration-hint registration-batch-meta"
}, $e = { key: 0 }, et = { key: 1 }, tt = {
	key: 0,
	class: "registration-batch-actions"
}, nt = ["value"], rt = ["value"], it = ["disabled"], at = ["disabled"], ot = ["disabled"], st = /* @__PURE__ */ t({
	__name: "RegistrationBatchHeader",
	props: {
		batch: {},
		batchId: {},
		batchOptions: {},
		batchStatus: {},
		batchDuration: {},
		counts: {},
		actions: {},
		mutating: { type: Boolean }
	},
	emits: ["select", "batchAction"],
	setup(e, { emit: t }) {
		let r = t;
		return (t, i) => (n(), T("header", Je, [p("div", null, [p("div", Ye, [
			i[4] ||= p("h2", { id: "registration-batch-title" }, "任务批次进度", -1),
			e.batch ? (n(), T("span", {
				key: 0,
				class: "registration-state",
				"data-tone": e.batchStatus.tone
			}, y(e.batchStatus.label), 9, Xe)) : c("", !0),
			e.batch?.projection_delayed ? (n(), T("span", Ze, "进度同步中")) : c("", !0)
		]), e.batch ? (n(), T("p", Qe, [
			p("span", null, y(_(Ve)(e.batch.total ?? e.counts.all)) + " 个任务", 1),
			e.batch.workers ? (n(), T("span", $e, "并发 " + y(e.batch.workers), 1)) : c("", !0),
			e.batchDuration ? (n(), T("span", et, "批次耗时 " + y(e.batchDuration), 1)) : c("", !0)
		])) : c("", !0)]), e.batchOptions.length ? (n(), T("div", tt, [
			p("select", {
				value: e.batchId,
				"aria-label": "选择任务批次",
				onChange: i[0] ||= (e) => r("select", e.target.value)
			}, [(n(!0), T(u, null, a(e.batchOptions, (e) => (n(), T("option", {
				key: String(e.batch_id),
				value: String(e.batch_id)
			}, y(_(qe)(e)), 9, rt))), 128))], 40, nt),
			e.actions.stopBatch ? (n(), T("button", {
				key: 0,
				type: "button",
				disabled: e.mutating,
				onClick: i[1] ||= (e) => r("batchAction", "stopBatch")
			}, "停止运行", 8, it)) : c("", !0),
			e.actions.cancelBatch ? (n(), T("button", {
				key: 1,
				type: "button",
				disabled: e.mutating,
				onClick: i[2] ||= (e) => r("batchAction", "cancelBatch")
			}, "取消排队", 8, at)) : c("", !0),
			e.actions.retryBatch ? (n(), T("button", {
				key: 2,
				type: "button",
				disabled: e.mutating,
				onClick: i[3] ||= (e) => r("batchAction", "retryBatch")
			}, "重跑失败", 8, ot)) : c("", !0)
		])) : c("", !0)]));
	}
}), ct = {
	class: "registration-batch-meter",
	"aria-hidden": "true"
}, lt = ["data-tone"], ut = {
	class: "registration-batch-filters",
	role: "group",
	"aria-label": "按批次任务状态筛选"
}, dt = [
	"data-batch-filter",
	"aria-pressed",
	"onClick"
], ft = ["data-tone"], pt = /* @__PURE__ */ t({
	__name: "RegistrationBatchStats",
	props: {
		displayedFilters: {},
		counts: {},
		filter: {}
	},
	emits: ["filter"],
	setup(e, { emit: t }) {
		let r = t;
		return (t, i) => (n(), T(u, null, [p("div", ct, [(n(!0), T(u, null, a(e.displayedFilters.slice(1), (t) => (n(), T("span", {
			key: t.key,
			"data-tone": t.key,
			style: S({ flexGrow: e.counts[t.key] })
		}, null, 12, lt))), 128))]), p("div", ut, [(n(!0), T(u, null, a(e.displayedFilters, (t) => (n(), T("button", {
			key: t.key,
			type: "button",
			"data-batch-filter": t.key,
			"aria-pressed": e.filter === t.key,
			onClick: (e) => r("filter", t.key)
		}, [t.key === "all" ? c("", !0) : (n(), T("span", {
			key: 0,
			class: "registration-status-dot",
			"data-tone": t.key,
			"aria-hidden": "true"
		}, null, 8, ft)), D(y(t.label) + " " + y(_(Ve)(e.counts[t.key])), 1)], 8, dt))), 128))])], 64));
	}
});
// src/features/registration/useRegistrationBatchPanel.ts
function mt(e) {
	let t = w("all"), n = w(null), i = w(!1), a = v(() => e.batch?.items || []), o = v(() => e.batch && !e.batches.some((t) => String(t.batch_id) === String(e.batch?.batch_id)) ? [e.batch, ...e.batches] : e.batches), s = v(() => {
		let e = {
			all: a.value.length,
			success: 0,
			failed: 0,
			running: 0,
			queued: 0,
			other: 0
		};
		for (let t of a.value) e[X(t)]++;
		return e;
	}), c = v(() => ze.filter((e) => e.key !== "other" || s.value.other || t.value === "other")), l = v(() => t.value === "all" ? a.value : a.value.filter((e) => X(e) === t.value)), u = v(() => l.value.find((e) => String(e.id) === n.value)), d = w(), f = w(""), p, m = v(() => {
		let e = s.value;
		return e.all ? e.running ? {
			label: "运行中",
			tone: "running"
		} : e.queued ? {
			label: "排队中",
			tone: "queued"
		} : e.failed ? {
			label: e.failed === e.all ? "失败" : "部分失败",
			tone: "failed"
		} : e.success === e.all ? {
			label: "已完成",
			tone: "success"
		} : {
			label: "已结束",
			tone: "other"
		} : {
			label: "暂无任务",
			tone: "other"
		};
	}), g = v(() => Be(e.batch?.started_at, e.batch?.completed_at)), _ = v(() => {
		let t = Date.now();
		return l.value.map((n) => {
			let r = X(n), i = r === "running";
			return {
				job: n,
				tone: r,
				result: We(n, r),
				identity: [
					`#${n.id}`,
					n.email_source && e.sourceLabel(n.email_source),
					n.registration_driver && e.driverLabel(n.registration_driver),
					typeof n.retry_count == "number" && `人工重试 ${n.retry_count} 次`
				].filter(Boolean).join(" · "),
				elapsed: Be(n.started_at, n.completed_at, i ? t : void 0),
				started: Ue(n.started_at),
				completed: Ue(n.completed_at)
			};
		});
	});
	function y(t) {
		return t.debug_state === "paused" ? "调试暂停" : e.statusLabel(t.display_status || Y(t));
	}
	function b(e) {
		t.value = e, n.value = null, i.value = !1, e === "failed" && l.value.length === 1 && (n.value = String(l.value[0].id), i.value = !0);
	}
	function x(e) {
		let t = String(e.id);
		n.value = n.value === t ? null : t, i.value = n.value !== null && X(e) === "failed";
	}
	function S() {
		p?.abort(), p = void 0, d.value = void 0, f.value = "";
	}
	let C = (e) => String(e?.operation_run_id ?? "");
	async function T(t) {
		if (p || !e.active) return;
		let n = new AbortController();
		p = n, f.value = "";
		try {
			let r = await e.readProgress(t.id, n.signal);
			if (n.signal.aborted) return;
			if (!r.ok || !r.job || String(r.job.id) !== String(t.id) || !Array.isArray(F(r.job.progress).main_steps)) throw Error("阶段详情读取失败，请重试");
			if (C(t) && C(t) !== C(r.job)) throw Error("当前执行已更新，请刷新批次后重试");
			d.value = r.job;
		} catch (e) {
			!n.signal.aborted && !K(e) && (f.value = e instanceof Error ? e.message : "阶段详情读取失败，请重试");
		} finally {
			p === n && (p = void 0);
		}
	}
	return r(() => e.batchId, () => b("all")), r([
		() => e.active,
		() => e.batchId,
		u,
		() => e.refreshGeneration
	], ([t, r, a, o], [, s, c, l]) => {
		if (!t || !a) {
			S(), t && e.batch && n.value !== null && (n.value = null, i.value = !1);
			return;
		}
		let u = r !== s || String(a.id) !== String(c?.id) || C(a) !== C(c) || Y(a) !== (c && Y(c)), p = o !== l;
		(u || p) && S(), (u || p || !d.value && !f.value || X(a) === "running") && T(a);
	}), h(S), {
		filter: t,
		expandedId: n,
		focusFailure: i,
		rows: a,
		batchOptions: o,
		counts: s,
		displayedFilters: c,
		displayedRows: l,
		progressJob: d,
		progressError: f,
		batchStatus: m,
		batchDuration: g,
		rowSummaries: _,
		rowStatus: y,
		setFilter: b,
		toggleDetails: x,
		loadProgress: T
	};
}
// src/features/registration/RegistrationBatchPanel.vue?vue&type=script&setup=true&lang.ts
var ht = ["aria-busy"], gt = {
	key: 0,
	class: "registration-batch-notice",
	role: "alert"
}, _t = {
	key: 1,
	class: "registration-batch-notice"
}, vt = ["data-tone"], yt = { class: "registration-batch-row" }, bt = { class: "registration-batch-identity" }, xt = { class: "registration-batch-result" }, St = ["data-tone"], Ct = { key: 0 }, wt = {
	key: 0,
	class: "registration-batch-timing"
}, Tt = { key: 0 }, Et = { class: "registration-batch-dates" }, Dt = { key: 0 }, Ot = ["datetime", "title"], kt = { key: 1 }, At = ["datetime", "title"], jt = { class: "registration-batch-actions registration-batch-row-actions" }, Mt = [
	"aria-label",
	"aria-expanded",
	"aria-controls",
	"onClick"
], Nt = ["aria-label", "onClick"], Pt = ["disabled", "onClick"], Ft = [
	"id",
	"hidden",
	"data-progress-state"
], It = {
	key: 0,
	class: "registration-step-note",
	role: "alert"
}, Lt = ["onClick"], Rt = {
	key: 1,
	class: "registration-step-note",
	role: "status"
}, zt = { key: 0 }, Bt = { class: "registration-diagnostic-code" }, Vt = { key: 1 }, Ht = { class: "registration-attempt-head" }, Ut = {
	key: 0,
	class: "registration-diagnostic-code"
}, Wt = { key: 1 }, Gt = { class: "registration-attempt-head" }, Kt = {
	key: 0,
	class: "registration-diagnostic-code"
}, qt = { key: 1 }, Jt = {
	key: 0,
	class: "registration-batch-notice"
}, Yt = {
	class: "registration-batch-footer registration-hint",
	"aria-live": "polite"
}, Xt = /* @__PURE__ */ t({
	__name: "RegistrationBatchPanel",
	props: {
		batch: {},
		batches: {},
		batchId: {},
		refreshGeneration: {},
		active: { type: Boolean },
		loading: { type: Boolean },
		error: {},
		actions: {},
		mutating: { type: Boolean },
		statusLabel: { type: Function },
		sourceLabel: { type: Function },
		driverLabel: { type: Function },
		readProgress: { type: Function }
	},
	emits: [
		"select",
		"refresh",
		"batchAction",
		"retry",
		"log",
		"child"
	],
	setup(e, { emit: t }) {
		let r = e, i = t, { filter: o, expandedId: l, focusFailure: d, rows: f, batchOptions: m, counts: h, displayedFilters: g, displayedRows: v, progressJob: b, progressError: x, batchStatus: S, batchDuration: C, rowSummaries: w, rowStatus: E, setFilter: O, toggleDetails: k, loadProgress: A } = mt(r);
		return (t, r) => (n(), T("section", {
			class: "registration-batch",
			"aria-labelledby": "registration-batch-title",
			"aria-busy": e.loading
		}, [
			s(st, {
				batch: e.batch,
				"batch-id": e.batchId,
				"batch-options": _(m),
				"batch-status": _(S),
				"batch-duration": _(C),
				counts: _(h),
				actions: e.actions,
				mutating: e.mutating,
				onSelect: r[0] ||= (e) => i("select", e),
				onBatchAction: r[1] ||= (e) => i("batchAction", e)
			}, null, 8, [
				"batch",
				"batch-id",
				"batch-options",
				"batch-status",
				"batch-duration",
				"counts",
				"actions",
				"mutating"
			]),
			e.error ? (n(), T("div", gt, [D(y(e.error) + " ", 1), p("button", {
				type: "button",
				onClick: r[2] ||= (e) => i("refresh")
			}, "刷新批次")])) : !e.batch || !_(f).length ? (n(), T("p", _t, y(e.loading ? "正在读取任务批次…" : "暂无注册任务批次"), 1)) : c("", !0),
			e.batch && _(h).all ? (n(), T(u, { key: 2 }, [
				s(pt, {
					"displayed-filters": _(g),
					counts: _(h),
					filter: _(o),
					onFilter: _(O)
				}, null, 8, [
					"displayed-filters",
					"counts",
					"filter",
					"onFilter"
				]),
				(n(!0), T(u, null, a(_(w), ({ job: t, tone: o, result: f, identity: m, elapsed: h, started: g, completed: v }) => (n(), T("article", {
					key: String(t.id),
					class: "registration-batch-card",
					"data-tone": o
				}, [p("div", yt, [
					p("div", bt, [p("strong", null, y(t.email || ([
						"pending",
						"queued",
						"waiting"
					].includes(_(Y)(t)) ? "等待执行…" : "准备邮箱中…")), 1), p("small", null, y(m), 1)]),
					p("div", xt, [p("span", {
						class: "registration-state",
						"data-tone": o
					}, y(_(E)(t)), 9, St), f ? (n(), T("small", Ct, y(f), 1)) : c("", !0)]),
					h || g || v ? (n(), T("div", wt, [h ? (n(), T("strong", Tt, "运行耗时 " + y(h), 1)) : c("", !0), p("div", Et, [g ? (n(), T("small", Dt, [r[4] ||= D("开始 ", -1), p("time", {
						datetime: t.started_at || void 0,
						title: g.full
					}, y(g.label), 9, Ot)])) : c("", !0), v ? (n(), T("small", kt, [r[5] ||= D("结束 ", -1), p("time", {
						datetime: t.completed_at || void 0,
						title: v.full
					}, y(v.label), 9, At)])) : c("", !0)])])) : c("", !0),
					p("div", jt, [
						p("button", {
							type: "button",
							"aria-label": `查看阶段 · ${t.email || `任务 #${t.id}`}`,
							"aria-expanded": _(l) === String(t.id),
							"aria-controls": `registration-stages-${t.id}`,
							onClick: (e) => _(k)(t)
						}, "阶段", 8, Mt),
						p("button", {
							type: "button",
							"aria-label": `查看日志 · ${t.email || `任务 #${t.id}`}`,
							onClick: (e) => i("log", t.id)
						}, "日志", 8, Nt),
						t.retryable ? (n(), T("button", {
							key: 0,
							type: "button",
							disabled: e.mutating,
							onClick: (e) => i("retry", t)
						}, y(t.retry_label || "重试"), 9, Pt)) : c("", !0)
					])
				]), p("div", {
					id: `registration-stages-${t.id}`,
					class: "registration-batch-evidence",
					hidden: _(l) !== String(t.id),
					"data-progress-state": _(l) === String(t.id) ? _(x) ? "error" : _(b) ? "ready" : "loading" : void 0
				}, [_(l) === String(t.id) ? (n(), T(u, { key: 0 }, [_(x) ? (n(), T("p", It, [D(y(_(x)) + " ", 1), p("button", {
					type: "button",
					onClick: (e) => _(A)(t)
				}, "重试读取", 8, Lt)])) : _(b) ? c("", !0) : (n(), T("p", Rt, "正在读取阶段详情…")), _(b) ? (n(), T(u, { key: 2 }, [
					s(Re, {
						job: _(b),
						active: e.active,
						inline: "",
						"focus-failure": _(d),
						onLog: (e) => i("log", t.id, e),
						onChild: r[3] ||= (e, t) => i("child", e, t)
					}, null, 8, [
						"job",
						"active",
						"focus-failure",
						"onLog"
					]),
					_(b).error_message ? (n(), T("details", zt, [r[6] ||= p("summary", null, "原始错误摘要", -1), p("pre", Bt, y(_(Ke)(_(b).error_message)), 1)])) : c("", !0),
					_(H)(_(b).attempts).length || _(H)(_(b).route_attempts).length ? (n(), T("details", Vt, [
						r[7] ||= p("summary", null, "尝试与线路记录", -1),
						(n(!0), T(u, null, a(_(H)(_(b).attempts), (t) => (n(), T("div", {
							key: _(j)(t.id || t.attempt_id),
							class: "registration-attempt-item"
						}, [p("span", Ht, y(e.statusLabel(t.status)), 1), _(Ge)(t.error_message) ? (n(), T("pre", Ut, y(_(Ke)(t.error_message)), 1)) : (n(), T("p", Wt, y(t.error_message || "已记录"), 1))]))), 128)),
						(n(!0), T(u, null, a(_(H)(_(b).route_attempts), (t) => (n(), T("div", {
							key: _(j)(t.route_attempt_no),
							class: "registration-attempt-item"
						}, [p("span", Gt, "线路尝试 " + y(t.route_attempt_no || 1), 1), _(Ge)(t.retry_reason) ? (n(), T("pre", Kt, y(_(Ke)(t.retry_reason)), 1)) : (n(), T("p", qt, y(t.retry_reason || e.statusLabel(t.status)), 1))]))), 128))
					])) : c("", !0)
				], 64)) : c("", !0)], 64)) : c("", !0)], 8, Ft)], 8, vt))), 128)),
				_(v).length ? c("", !0) : (n(), T("p", Jt, "没有符合条件的任务")),
				p("p", Yt, "显示 " + y(_(Ve)(_(v).length)) + " 条任务", 1)
			], 64)) : c("", !0)
		], 8, ht));
	}
}), Z = (e, t = {}) => ne(e, t, J), Zt = (e) => ({
	method: "POST",
	headers: { "Content-Type": "application/json" },
	body: JSON.stringify(e ?? {})
});
function Qt() {
	return {
		metadata: (e) => Z("/api/email-sources", { signal: e }),
		summary: (e) => Z("/api/summary", { signal: e }),
		jobs: (e, t) => Z(`/api/jobs?${new URLSearchParams(Object.entries(e).map(([e, t]) => [e, String(t)]))}`, { signal: t }),
		progress: (e, t) => Z(`/api/jobs/${encodeURIComponent(String(e))}/progress`, { signal: t }),
		create: (e, t) => Z("/api/jobs", {
			...Zt(e),
			signal: t
		}),
		action: (e, t = {}, n) => Z(e, {
			...Zt(t),
			signal: n
		}),
		log: (e, t) => Z(`/api/jobs/${encodeURIComponent(String(e))}/log`, { signal: t }),
		debug: (e, t) => Z(`/api/jobs/${encodeURIComponent(String(e))}/debug?limit=300`, { signal: t }),
		diagnostics: (e, t) => Z(`/api/jobs/${encodeURIComponent(String(e))}/diagnostics?limit=100`, { signal: t }),
		compare: (e, t) => Z(`/api/jobs/${encodeURIComponent(String(e))}/debug/compare`, { signal: t })
	};
}
// src/features/registration/registrationState.ts
var $t = [
	"pending",
	"queued",
	"waiting"
], en = ["running", "stopping"], tn = [...$t, ...en], nn = [
	"success",
	"partial_success",
	"failed",
	"stopped",
	"cancelled",
	"interrupted",
	"request_unknown",
	"manual_reconcile",
	"attention_required",
	"password_confirmation_pending",
	"unsupported",
	"deactivated"
], rn = [
	"failed",
	"partial_success",
	"interrupted",
	"request_unknown",
	"manual_reconcile",
	"attention_required"
], an = () => ({
	page: 1,
	page_size: 20,
	status: "",
	id: "",
	email: "",
	email_source: "",
	proxy: "",
	error: "",
	date_from: "",
	date_to: ""
}), Q = (e) => e instanceof Error ? e.message : "请求失败", $ = (e) => e == null ? "" : String(e).trim(), on = () => ({
	id: null,
	job: null,
	log: "",
	debug: null,
	diagnostics: null,
	loading: !1,
	error: "",
	comparison: null,
	compareError: "",
	comparing: !1
});
// src/api/registrationBatchRead.ts
function sn(e, t, n) {
	return e.jobs({
		paged: 1,
		...t.listQuery,
		view: "batch",
		progress_batch_id: t.batchId,
		refresh_generation: t.refreshGeneration,
		progress_detail: 0
	}, n);
}
// src/features/registration/useRegistrationBatch.ts
function cn({ api: e, state: t, active: n, mutations: r }) {
	let i = 0, a = 0, o = "", s, c = "", l = 0;
	function u() {
		i++, s?.controller.abort(), s = void 0, t.loading = !1;
	}
	function d() {
		if (!n.value || r.hold > 0) return !1;
		if (t.view === "tasks") return !0;
		let e = t.batch;
		return !e || String(e.batch_id) !== t.batchId || e.projection_delayed || r.refreshPending ? !0 : tn.some((t) => Number(e.status_counts?.[t] || 0) > 0) || e.items.some((e) => tn.includes(String(e.status || "")));
	}
	function f(e) {
		for (let n of Object.keys(an())) {
			let r = e[n];
			if (r !== void 0) {
				if (n === "page" || n === "page_size") {
					let e = Number(r);
					Number.isSafeInteger(e) && e > 0 && (t.query[n] = n === "page_size" ? Math.min(e, 500) : e);
				} else t.query[n] = String(r);
			}
		}
		if (e.progress_batch_id !== void 0) {
			let n = $(e.progress_batch_id);
			n !== t.batchId && (t.batchId = n, t.batch = null);
		}
	}
	function p(u = {}, p = !1) {
		if (f(u), !n.value || u.automatic && !d()) return Promise.resolve();
		let m = JSON.stringify({
			view: t.view,
			batchId: t.batchId,
			...t.query
		});
		if ((u.automatic || u.coalesce) && s?.signature === m) return s.promise;
		s?.controller.abort();
		let h = ++i, g = new AbortController(), _ = t.view;
		u.automatic || a++;
		let v = a;
		t.loading = !u.automatic && !p || o !== m, !u.automatic && !p && (t.error = "");
		let y = () => n.value && h === i && _ === t.view, b = (async () => {
			try {
				for (let n = 0; n < 2; n++) {
					let i;
					if (_ === "launch") i = await sn(e, {
						listQuery: { ...t.query },
						batchId: t.batchId,
						refreshGeneration: v
					}, g.signal);
					else {
						let n = {
							paged: 1,
							...t.query,
							view: "table",
							progress_batch_id: t.batchId,
							refresh_generation: v
						};
						u.automatic && (n.progress_detail = 0), u.automatic && c === m && Date.now() - l < 3e4 && (n.include_facets = 0), i = await e.jobs(n, g.signal);
					}
					if (!y()) return;
					if (Object.prototype.hasOwnProperty.call(i, "status_counts") && (t.statusCounts = i.status_counts || {}), _ === "launch") {
						t.batches = i.progress_batches || [];
						let e = i.progress_batch || null;
						if (!e && t.batchId) {
							let e = $(t.batches[0]?.batch_id);
							if (e !== t.batchId && (t.batchId = e, t.batch = null, e && !n)) continue;
						}
						!t.batchId && e?.batch_id && (t.batchId = $(e.batch_id)), t.batch = e, t.batchRefreshGeneration = v;
					} else {
						t.total = Math.max(0, Number(i.total ?? i.items?.length ?? 0) || 0), Object.prototype.hasOwnProperty.call(i, "facets") && (t.facets = i.facets || {}, c = m, l = Date.now());
						let e = Math.max(1, Math.ceil(t.total / t.query.page_size));
						if (t.query.page > e) {
							if (t.query.page = e, !n) continue;
							throw Error("列表范围已变化，请刷新后重试");
						}
						t.jobs = i.items || [];
					}
					t.error = "", r.refreshPending = !1, o = JSON.stringify({
						view: _,
						batchId: t.batchId,
						...t.query
					});
					return;
				}
			} catch (e) {
				y() && !K(e) && (t.error = Q(e));
			} finally {
				h === i && (t.loading = !1, s = void 0);
			}
		})();
		return s = {
			version: h,
			signature: m,
			promise: b,
			controller: g
		}, b;
	}
	function m(e) {
		return p({ progress_batch_id: $(e) });
	}
	function h(t, n) {
		return e.progress(q(t), n);
	}
	function g(e) {
		return p({
			...e,
			page: e.page ?? 1
		});
	}
	function _(e) {
		return p({ page: e });
	}
	function v(e) {
		return p({
			page: 1,
			page_size: e
		});
	}
	return {
		invalidateJobs: u,
		shouldPollJobs: d,
		load: p,
		setBatch: m,
		readBatchProgress: h,
		updateQuery: g,
		setPage: _,
		setSize: v
	};
}
// src/features/registration/useRegistrationDetail.ts
function ln({ api: e, deps: t, state: n, docVisible: r, isDisposed: i }) {
	let a = 0, o, s = !1, c, l, u = () => !i() && r.value && n.detail.id !== null, d = (e, t) => u() && e === a && String(n.detail.id) === String(t);
	function f() {
		a++, c?.abort(), l?.abort(), c = l = void 0, window.clearTimeout(o), o = void 0, n.detail.loading = !1, n.detail.comparing = !1;
	}
	async function p(t = s, r = !1) {
		if (!u()) return;
		c?.abort(), window.clearTimeout(o);
		let i = n.detail.id, l = ++a, f = new AbortController();
		c = f, t || (n.detail.loading = !0), r && (n.detail.error = "");
		let m = () => d(l, i);
		try {
			let t = await e.log(i, f.signal);
			if (!m()) return;
			n.detail.job = t.job || null, n.detail.log = String(t.log || "");
			let r = await e.debug(i, f.signal);
			if (!m()) return;
			if (n.detail.debug = r?.enabled ? r : null, r?.enabled) n.detail.diagnostics = null;
			else {
				let t = await e.diagnostics(i, f.signal);
				if (!m()) return;
				n.detail.diagnostics = t;
			}
			s = !0, n.detail.error = "";
		} catch (e) {
			m() && !K(e) && (n.detail.error = Q(e));
		} finally {
			m() && (n.detail.loading = !1, nn.includes(String(n.detail.job?.status || "")) || (o = window.setTimeout(() => void p(), 2e3)));
		}
	}
	function m(e, r) {
		let i = q(e), a = [...n.jobs, ...n.batch?.items || []].find((e) => String(e.id) === String(i));
		a?.operation_task_id && t.openTask ? t.openTask(a.operation_task_id, a.operation_run_id || null, r || null) : (f(), s = !1, n.detail = {
			...on(),
			id: i
		}, p(!1, !0));
	}
	function h() {
		f(), s = !1, n.detail = on();
	}
	async function g(t) {
		let r = q(t);
		if (!d(a, r)) return null;
		l?.abort();
		let i = new AbortController();
		l = i;
		let o = () => u() && l === i && !i.signal.aborted && String(n.detail.id) === String(r);
		n.detail.comparing = !0, n.detail.compareError = "";
		try {
			let t = await e.compare(r, i.signal);
			return o() ? (n.detail.comparison = t, t) : null;
		} catch (e) {
			if (o() && !K(e)) throw n.detail.compareError = Q(e), e;
			return null;
		} finally {
			o() && (n.detail.comparing = !1, l = void 0);
		}
	}
	return {
		invalidateDetail: f,
		refreshDetail: p,
		openLog: m,
		closeDetail: h,
		compare: g
	};
}
// src/features/registration/registrationActions.ts
var un = (e) => encodeURIComponent(String(q(e)));
function dn({ api: e, deps: t, state: n, registrationUnavailable: r, mutations: i, notify: a, invalidatePageReads: o, load: s, closeDetail: c, refreshDetail: l }) {
	let u, d = /* @__PURE__ */ new Map();
	function f(e, t = "已受理") {
		let n = e.message || e.warning || (e.started_count == null ? e.deleted_count == null ? e.cancelled == null ? t : `已取消 ${e.cancelled} 个排队任务` : `已删除 ${e.deleted_count} 个任务` : `已提交 ${e.started_count} 个失败任务重跑`), r = Array.isArray(e.skipped) ? e.skipped.length : 0, i = e.ok === !1 ? "error" : r ? "warning" : "success";
		a(String(n) + (r ? `，跳过 ${r} 个` : ""), { tone: i });
	}
	function p(e) {
		let t = $(e.jobs?.[0]?.batch_id || e.job?.batch_id || e.batch_id);
		t && t !== n.batchId && (n.batchId = t, n.batch = null);
	}
	function m(t, r = {}) {
		let u = JSON.stringify([t, r]), m = d.get(u);
		if (m) return m;
		n.pendingActions[u] = !0, i.hold += 1, o();
		let h = (async () => {
			try {
				let a = await e.action(t, r);
				return n.lastAction = a, p(a), i.refreshPending = !0, f(a), /\/delete(?:-bulk)?$/.test(t) && n.detail.id !== null && (Array.isArray(a.deleted) ? a.deleted : a.deleted === !0 ? [t.split("/").at(-2)] : []).some((e) => String(e) === String(n.detail.id)) && c(), s(), n.detail.id !== null && l(), a;
			} catch (e) {
				throw a(Q(e), { tone: "error" }), e;
			} finally {
				--i.hold, d.delete(u), delete n.pendingActions[u];
			}
		})();
		return d.set(u, h), h;
	}
	function h(t) {
		if (u) return u;
		if (r.value) {
			let e = r.value;
			return a(e), Promise.reject(Error(e));
		}
		return !Number.isSafeInteger(t.count) || t.count < 1 || !Number.isSafeInteger(t.workers) || t.workers < 1 ? Promise.reject(/* @__PURE__ */ Error("注册数量与并发线程数必须为有效的正整数")) : (n.creating = !0, u = (async () => {
			try {
				let r = await e.create({ ...t });
				return n.lastCreate = r, p(r), f(r, `已提交 ${r.submitted || 0} 个任务`), s(), r;
			} catch (e) {
				throw a(Q(e), { tone: "error" }), e;
			} finally {
				n.creating = !1, u = void 0;
			}
		})(), u);
	}
	function g(e) {
		let t = n.batch?.items || [], r = (e) => String(e.display_status || e.status || "");
		return e === "stopBatch" ? t.filter((e) => en.includes(r(e))) : e === "cancelBatch" ? t.filter((e) => $t.includes(r(e))) : t.filter((e) => {
			let t = String(e.status || "");
			return t === "cancelled" || t === "stopped" ? !1 : rn.includes(r(e)) && e.retryable;
		});
	}
	let _ = v(() => ({
		stopBatch: !!n.batchId && g("stopBatch").length > 0,
		cancelBatch: !!n.batchId && g("cancelBatch").length > 0,
		retryBatch: g("retryBatch").length > 0
	}));
	async function y(e, r, i = [], o = !1) {
		let s = e === "stopBatch" || e === "cancelBatch" || e === "retryBatch" ? g(e) : [], c = e === "retryBulk" || e === "deleteBulk" ? i.map((e) => q(e)) : s.map((e) => q(e.id));
		if ([
			"stopBatch",
			"cancelBatch",
			"retryBatch",
			"retryBulk",
			"deleteBulk"
		].includes(e) && !c.length) return a("当前没有可操作的任务"), null;
		if (["stopBatch", "cancelBatch"].includes(e) && !n.batchId) return null;
		if (e === "retry" && !r?.retryable) return a("该任务当前不可重试"), null;
		if ([
			"stop",
			"delete",
			"retry"
		].includes(e) && !r) throw Error("任务不存在");
		let l = {
			cancelAll: "取消所有排队任务",
			stopBatch: `停止当前批次的 ${c.length} 个运行中任务`,
			cancelBatch: `取消当前批次的 ${c.length} 个排队任务`,
			retryBatch: `重跑当前批次的 ${c.length} 个失败任务`,
			stop: `停止任务 #${r?.id}`,
			delete: `删除任务 #${r?.id} 与对应日志`,
			retry: `${r?.retry_label || "重试"}任务 #${r?.id}`,
			deleteBulk: `删除选中的 ${c.length} 个任务与对应日志`,
			retryBulk: `重试选中的 ${c.length} 个任务`
		}, u = e === "retry" && r?.retry_action === "codex" ? "仅补跑 Codex 授权" : e === "retry" && r?.retry_action === "twofa" ? "重新登录检查并补齐 Authenticator 2FA" : e === "retry" && r?.retry_action === "registration_resume" ? "使用已保存账号密码继续邮箱验证" : "有原邮箱则复用，没有原邮箱则重新领取；已创建账号的任务按缺失步骤补跑，不能重试的由后端校验", d = e === "retry" || e === "retryBulk" || e === "retryBatch" ? `\n${u}。原任务记录和日志会保留。` : e === "stop" || e === "stopBatch" ? "\n任务会在当前步骤检查点退出。" : e === "cancelAll" || e === "cancelBatch" ? "\n运行中的任务不受影响。" : "", f = encodeURIComponent(n.batchId), p = r ? un(r.id) : "";
		return await (t.confirm ? t.confirm(`确定${l[e]}吗？${d}`) : window.confirm(`确定${l[e]}吗？${d}`)) ? m(...{
			cancelAll: ["/api/jobs/cancel-pending", {}],
			stopBatch: [`/api/jobs/batches/${f}/stop`, {}],
			cancelBatch: [`/api/jobs/batches/${f}/cancel`, {}],
			retryBatch: ["/api/jobs/retry-bulk", {
				job_ids: c,
				debug_enabled: o
			}],
			stop: [`/api/jobs/${p}/stop`, {}],
			delete: [`/api/jobs/${p}/delete`, {}],
			retry: [`/api/jobs/${p}/retry`, { debug_enabled: o }],
			deleteBulk: ["/api/jobs/delete-bulk", { job_ids: c }],
			retryBulk: ["/api/jobs/retry-bulk", {
				job_ids: c,
				debug_enabled: o
			}]
		}[e]) : null;
	}
	return {
		create: h,
		action: m,
		executeAction: y,
		batchActions: _
	};
}
// src/features/registration/useRegistration.ts
var fn = 1e4;
function pn(t) {
	let n = t.api || Qt(), r = w(!!t.visible), i = w(!document.hidden), a = !1, o = v(() => r.value && i.value && !a), s = e({
		jobs: [],
		total: 0,
		batch: null,
		batches: [],
		meta: null,
		summary: null,
		view: t.view || "launch",
		loading: !1,
		error: "",
		query: an(),
		batchId: "",
		batchRefreshGeneration: 0,
		statusCounts: {},
		facets: {},
		creating: !1,
		pendingActions: {},
		lastCreate: null,
		lastAction: null,
		detail: on(),
		metaError: ""
	}), c = v(() => s.creating), l = v(() => {
		let e = s.meta?.capabilities?.features?.register;
		return s.metaError ? s.metaError : s.meta ? e?.enabled === !0 ? "" : String(e?.reason || "注册资格未确认，请刷新后重试") : s.metaError || "注册资格未确认，请刷新后重试";
	}), u = (e, n) => re(e, n, t.notify), d = 0, f = 0, p, m, g, _, y = 0, b = !0, x = {
		hold: 0,
		refreshPending: !1
	}, { invalidateJobs: S, shouldPollJobs: C, load: T, setBatch: D, readBatchProgress: O, updateQuery: k, setPage: A, setSize: j } = cn({
		api: n,
		state: s,
		active: o,
		mutations: x
	}), { invalidateDetail: M, refreshDetail: N, openLog: P, closeDetail: F, compare: I } = ln({
		api: n,
		deps: t,
		state: s,
		docVisible: i,
		isDisposed: () => a
	}), { create: L, action: R, executeAction: z, batchActions: ee } = dn({
		api: n,
		deps: t,
		state: s,
		registrationUnavailable: l,
		mutations: x,
		notify: u,
		invalidatePageReads: B,
		load: T,
		closeDetail: F,
		refreshDetail: N
	});
	function B() {
		S(), d++, g?.controller.abort(), g = void 0, f++, _?.controller.abort(), _ = void 0;
	}
	function V() {
		window.clearInterval(p), window.clearInterval(m), p = m = void 0;
	}
	function H(e) {
		s.summary = e;
	}
	function te(e) {
		s.summary = {
			...s.summary || {},
			email_supply: e || {}
		};
	}
	function U() {
		if (!o.value) return Promise.resolve();
		g?.controller.abort();
		let e = ++d, t = new AbortController(), r = (async () => {
			try {
				let r = await n.summary(t.signal);
				e === d && o.value && H(r);
			} catch (t) {
				e === d && o.value && !K(t) && te({
					status: "error",
					reason: "本地库存读取失败，请稍后重试"
				});
			} finally {
				e === d && (g = void 0);
			}
		})();
		return g = {
			version: e,
			promise: r,
			controller: t
		}, r;
	}
	function W(e = !1) {
		if (_) return _.promise;
		if (e && (b = !0), !o.value || !b && s.meta && Date.now() - y < fn) return Promise.resolve();
		let t = ++f, r = new AbortController(), i = (async () => {
			try {
				let e = await n.metadata(r.signal);
				if (t !== f || !o.value) return;
				s.meta = {
					...e,
					sources: Array.isArray(e.sources) ? e.sources : []
				}, s.metaError = "", y = Date.now(), b = !1;
			} catch (e) {
				if (t === f && o.value && !K(e)) {
					let t = Q(e);
					s.metaError = /[\u3400-\u9fff]/.test(t) ? t : `邮箱来源读取失败，请稍后重试${t ? `（${t}）` : ""}`;
				}
			} finally {
				t === f && (_ = void 0);
			}
		})();
		return _ = {
			version: t,
			promise: i,
			controller: r
		}, i;
	}
	function G(e = !1) {
		V(), o.value && (W(e), T({ coalesce: !0 }, !0), U(), p = window.setInterval(() => {
			T({ automatic: !0 });
		}, 5e3), m = window.setInterval(() => {
			g || U(), W(!0);
		}, 1e4));
	}
	function ne(e) {
		r.value !== e && (r.value = e, e ? G(!0) : (V(), B()));
	}
	function q(e) {
		["launch", "tasks"].includes(e) && s.view !== e && (s.view = e, S(), T({ coalesce: !0 }));
	}
	function J() {
		i.value = !document.hidden, i.value ? (G(!0), s.detail.id !== null && N()) : (V(), B(), M());
	}
	function ie() {
		a = !0, V(), B(), M(), document.removeEventListener("visibilitychange", J);
	}
	return document.addEventListener("visibilitychange", J), E() && h(ie), {
		state: s,
		active: o,
		creating: c,
		registrationUnavailable: l,
		ensureMeta: W,
		load: T,
		loadSummary: U,
		renderEmailSupply: te,
		applySummary: H,
		setVisible: ne,
		setView: q,
		setBatch: D,
		updateQuery: k,
		setPage: A,
		setSize: j,
		shouldPollJobs: C,
		create: L,
		action: R,
		executeAction: z,
		compare: I,
		openLog: P,
		refreshDetail: N,
		closeDetail: F,
		notify: u,
		terminalStatuses: nn,
		activeStatuses: tn,
		batchActions: ee,
		readBatchProgress: O,
		dispose: ie
	};
}
// src/features/registration/RegistrationPage.vue?vue&type=script&setup=true&lang.ts
var mn = ["data-view"], hn = { class: "registration-launch" }, gn = {
	class: "registration-summary",
	"aria-label": "注册与本地邮箱概览"
}, _n = {
	class: "registration-launch-panel",
	"aria-labelledby": "registration-launch-title"
}, vn = { class: "registration-launcher" }, yn = ["disabled", "aria-describedby"], bn = ["value"], xn = { class: "registration-debug" }, Sn = ["disabled", "title"], Cn = { class: "registration-hint registration-hint-bar" }, wn = {
	id: "registrationEmailSupplyHint",
	class: "registration-supply-note"
}, Tn = { class: "registration-dialog-title" }, En = { id: "registration-log-title" }, Dn = ["title"], On = { class: "registration-dialog-body" }, kn = {
	key: 0,
	class: "registration-dialog-status"
}, An = {
	key: 1,
	class: "registration-dialog-error",
	role: "alert"
}, jn = { class: "registration-dialog-log" }, Mn = {
	key: 3,
	class: "registration-dialog-section"
}, Nn = { class: "registration-dialog-actions" }, Pn = ["disabled"], Fn = ["href"], In = { key: 0 }, Ln = {
	key: 1,
	class: "registration-dialog-error",
	role: "alert"
}, Rn = {
	key: 4,
	class: "registration-dialog-section"
}, zn = ["href"], Bn = { class: "registration-dialog-details" }, Vn = /* @__PURE__ */ t({
	__name: "RegistrationPage",
	props: { deps: {} },
	setup(e, { expose: t }) {
		let s = e, h = pn({
			...s.deps,
			view: "launch"
		}), { state: b } = h, S = w();
		te(S, () => b.detail.id !== null, () => h.active.value);
		let E = w(1), O = w(3), k = w(""), A = w(!1), j = v(() => b.view === "launch"), M = v(() => b.statusCounts.active ?? [
			"pending",
			"running",
			"stopping"
		].reduce((e, t) => e + Number((Object.keys(b.statusCounts).length ? b.statusCounts : b.batch?.status_counts || {})[t] || 0), 0)), N = v(() => !!b.meta?.manual_mode), P = w(!1), F = v(() => {
			let e = new Map((b.meta?.sources || []).map((e) => [String(e.value), {
				value: String(e.value),
				label: e.label || String(e.value)
			}])), t = b.facets.email_source;
			for (let n of Array.isArray(t) ? t : []) {
				let t = String(typeof n == "object" ? n.value : n);
				e.has(t) || e.set(t, {
					value: t,
					label: typeof n == "object" && n.label || t
				});
			}
			return [...e.values()];
		}), I = v(() => N.value ? [{
			value: "manual",
			label: "手动配置邮箱"
		}] : b.meta?.sources?.filter((e) => e.enabled === !0) || []), L = v(() => b.metaError || b.meta && (h.registrationUnavailable.value || (I.value.length ? "" : "没有可用的邮箱来源。请先导入本地邮箱，再重新选择。")) || ""), R = v(() => L.value || b.metaError || (b.meta ? N.value ? "使用手动配置的邮箱来源。" : k.value ? "" : "请选择本批使用的邮箱来源。" : "正在读取邮箱来源…")), z = v(() => b.summary?.email_supply || {}), B = (e) => {
			let t = z.value[e];
			return Number.isInteger(t) && Number(t) >= 0 ? t : z.value.status === "error" ? "读取失败" : "未知";
		}, V = v(() => `仅统计本地库存；用完后请手动导入；邮箱由 Email Butler 等邮箱服务准备${z.value.reason ? `；${z.value.reason}` : ""}`), H = v(() => [
			{
				label: "已注册",
				value: b.summary?.accounts ?? "—"
			},
			{
				label: "本地邮箱总数",
				value: B("total")
			},
			{
				label: "本地可用",
				value: B("available")
			},
			{
				label: "本地已用",
				value: B("used")
			},
			{
				label: "本地失败",
				value: B("failed")
			}
		]), U = (e) => b.meta?.registration_drivers?.find((t) => String(t.value) === String(e))?.label || {
			protocol: "本地优化 Protocol（历史）",
			protocol_oss: "开源 Protocol（历史）",
			protocol_oss_2: "开源protocol-2",
			sentinel_rs: "Rust sentinel-rs",
			roxy: "本地 Roxy",
			roxy_oss: "开源 Roxy（历史）"
		}[String(e || "")] || String(e || "未知"), W = (e) => F.value.find((t) => String(t.value) === String(e))?.label || String(e || "-"), G = (e) => ({
			pending: "排队中",
			queued: "排队中",
			waiting: "等待中",
			running: "运行中",
			stopping: "停止中",
			success: "成功",
			failed: "失败",
			partial_success: "部分成功",
			cancelled: "已取消",
			stopped: "已停止",
			interrupted: "执行中断",
			request_unknown: "失败",
			manual_reconcile: "失败",
			attention_required: "失败",
			unsupported: "不支持",
			deactivated: "已停用",
			debug_paused: "调试暂停",
			password_confirmation_pending: "失败·密码响应缺失"
		})[String(e)] || String(e || "等待中");
		function K(e) {
			let t = String(e?.debug_state === "paused" ? "debug_paused" : e?.display_status || e?.status || "");
			return t === "success" ? "success" : [
				"partial_success",
				"debug_paused",
				"stopping"
			].includes(t) ? "warning" : [
				"running",
				"pending",
				"queued",
				"waiting"
			].includes(t) ? "active" : [
				"failed",
				"interrupted",
				"request_unknown",
				"manual_reconcile",
				"attention_required",
				"unsupported",
				"deactivated",
				"password_confirmation_pending"
			].includes(t) ? "danger" : "neutral";
		}
		let ne = async (e) => s.deps.confirm ? await s.deps.confirm(e) : window.confirm(e);
		function re(e) {
			h.setVisible(e);
		}
		function q(e) {
			h.setView(e === "tasks" ? "launch" : e);
		}
		function J(e) {
			let t = S.value;
			if (!t || e.target !== t) return;
			let n = t.getBoundingClientRect();
			(e.clientX < n.left || e.clientX > n.right || e.clientY < n.top || e.clientY > n.bottom) && h.closeDetail();
		}
		async function ie() {
			if (b.creating || P.value) return;
			if (L.value) {
				h.notify(L.value);
				return;
			}
			let e = Number(E.value), t = Number(O.value);
			if (!Number.isSafeInteger(e) || e < 1) {
				h.notify("注册数量必须为有效的正整数");
				return;
			}
			if (!Number.isSafeInteger(t) || t < 1) {
				h.notify("并发线程数必须为有效的正整数");
				return;
			}
			if (!I.value.some((e) => e.value === k.value)) {
				h.notify("请选择本次注册使用的邮箱来源");
				return;
			}
			let n = {
				count: e,
				workers: t,
				email_source: k.value,
				debug_enabled: A.value
			};
			P.value = !0;
			try {
				if (M.value > 0 && !await ne(`当前任务表里已有 ${M.value} 个任务在跑或排队，这次会再加 ${e} 个，确定继续？`)) return;
				let t = await h.create(n);
				Number.isSafeInteger(t?.workers) && t.workers > 0 && (O.value = t.workers);
			} catch {} finally {
				P.value = !1;
			}
		}
		async function ae(e, t) {
			try {
				await h.executeAction(e, t, [], A.value);
			} catch {}
		}
		function oe(e) {
			h.setBatch(e);
		}
		async function se() {
			if (b.detail.id != null) try {
				await h.compare(b.detail.id);
			} catch {}
		}
		return t({
			create: h.create,
			runAction: h.executeAction,
			setBatch: h.setBatch,
			loadSources: () => h.ensureMeta(!0),
			load: h.load,
			ensureMeta: h.ensureMeta,
			setVisible: re,
			setView: q,
			loadSummary: h.loadSummary,
			renderEmailSupply: h.renderEmailSupply,
			applySummary: h.applySummary,
			action: h.action,
			openLog: h.openLog,
			closeDetail: h.closeDetail
		}), r([N, I], () => {
			N.value ? k.value = "manual" : I.value.some((e) => e.value === k.value) || (k.value = "");
		}, { immediate: !0 }), o(() => {
			h.ensureMeta();
		}), (t, r) => (n(), T("div", {
			class: "registration-vue-page",
			"data-view": _(b).view
		}, [i(p("section", hn, [
			p("dl", gn, [(n(!0), T(u, null, a(H.value, (e) => (n(), T("div", { key: e.label }, [p("dt", null, y(e.label), 1), p("dd", null, y(typeof e.value == "number" ? e.value.toLocaleString("zh-CN") : e.value), 1)]))), 128))]),
			p("section", _n, [r[19] ||= p("h2", { id: "registration-launch-title" }, "新建注册批次", -1), p("form", {
				novalidate: "",
				onSubmit: g(ie, ["prevent"])
			}, [p("div", vn, [
				p("label", null, [r[15] ||= D("邮箱来源 ", -1), i(p("select", {
					"onUpdate:modelValue": r[0] ||= (e) => k.value = e,
					disabled: !_(b).meta || N.value || !I.value.length,
					"aria-describedby": R.value ? "registration-launch-hint registrationEmailSupplyHint" : "registrationEmailSupplyHint"
				}, [r[14] ||= p("option", { value: "" }, "请选择本次邮箱来源", -1), (n(!0), T(u, null, a(I.value, (e) => (n(), T("option", {
					key: String(e.value),
					value: String(e.value)
				}, y(e.label || e.value), 9, bn))), 128))], 8, yn), [[l, k.value]])]),
				p("label", null, [r[16] ||= D("注册数量", -1), i(p("input", {
					"onUpdate:modelValue": r[1] ||= (e) => E.value = e,
					min: "1",
					type: "number",
					inputmode: "numeric"
				}, null, 512), [[
					x,
					E.value,
					void 0,
					{ number: !0 }
				]])]),
				p("label", null, [r[17] ||= D("并发线程", -1), i(p("input", {
					"onUpdate:modelValue": r[2] ||= (e) => O.value = e,
					min: "1",
					step: "1",
					type: "number",
					inputmode: "numeric"
				}, null, 512), [[
					x,
					O.value,
					void 0,
					{ number: !0 }
				]])]),
				p("label", xn, [i(p("input", {
					"onUpdate:modelValue": r[3] ||= (e) => A.value = e,
					type: "checkbox"
				}, null, 512), [[m, A.value]]), r[18] ||= D(" 调试模式", -1)]),
				p("button", {
					type: "submit",
					class: "registration-start",
					disabled: _(b).creating || P.value || !k.value || !!L.value,
					title: L.value || void 0
				}, y(_(b).creating ? "提交中…" : "开始注册"), 9, Sn)
			]), p("p", Cn, [
				R.value ? (n(), T("span", {
					key: 0,
					id: "registration-launch-hint",
					class: d(["registration-hint-badge", { "registration-warning": L.value }]),
					role: "status"
				}, y(R.value), 3)) : c("", !0),
				_(b).metaError ? (n(), T("button", {
					key: 1,
					type: "button",
					class: "ui-link",
					"data-registration-source-retry": "",
					onClick: r[4] ||= (e) => _(h).ensureMeta(!0)
				}, "重试")) : c("", !0),
				p("span", wn, y(V.value), 1)
			])], 32)]),
			j.value ? (n(), f(Xt, {
				key: 0,
				batch: _(b).batch,
				batches: _(b).batches,
				"batch-id": _(b).batchId,
				"refresh-generation": _(b).batchRefreshGeneration,
				active: _(h).active.value,
				loading: _(b).loading,
				error: _(b).error,
				actions: _(h).batchActions.value,
				mutating: Object.keys(_(b).pendingActions).length > 0,
				"status-label": G,
				"source-label": W,
				"driver-label": U,
				"read-progress": _(h).readBatchProgress,
				onSelect: oe,
				onRefresh: r[5] ||= (e) => _(h).load(),
				onBatchAction: r[6] ||= (e) => ae(e),
				onRetry: r[7] ||= (e) => ae("retry", e),
				onLog: _(h).openLog,
				onChild: r[8] ||= (t, n) => e.deps.openTask?.(t, n)
			}, null, 8, [
				"batch",
				"batches",
				"batch-id",
				"refresh-generation",
				"active",
				"loading",
				"error",
				"actions",
				"mutating",
				"read-progress",
				"onLog"
			])) : c("", !0)
		], 512), [[C, j.value]]), p("dialog", {
			ref_key: "logDialog",
			ref: S,
			class: "registration-dialog registration-log-dialog",
			"aria-labelledby": "registration-log-title",
			onCancel: r[12] ||= g((...e) => _(h).closeDetail && _(h).closeDetail(...e), ["prevent"]),
			onClose: r[13] ||= (...e) => _(h).closeDetail && _(h).closeDetail(...e),
			onClick: J
		}, [p("header", null, [p("div", Tn, [p("h2", En, "任务 #" + y(_(b).detail.id) + " 日志", 1), _(b).detail.job ? (n(), T(u, { key: 0 }, [_(b).detail.job.email ? (n(), T("span", {
			key: 0,
			class: "registration-dialog-email",
			title: String(_(b).detail.job.email)
		}, y(_(b).detail.job.email), 9, Dn)) : c("", !0), p("span", { class: d(["ui-badge registration-status-badge", `ui-badge--${K(_(b).detail.job)}`]) }, y(G(_(b).detail.job.debug_state === "paused" ? "debug_paused" : _(b).detail.job.display_status || _(b).detail.job.status)), 3)], 64)) : c("", !0)]), p("button", {
			type: "button",
			class: "ui-button registration-dialog-close",
			onClick: r[9] ||= (...e) => _(h).closeDetail && _(h).closeDetail(...e)
		}, "关闭")]), p("div", On, [
			_(b).detail.loading ? (n(), T("p", kn, "加载中…")) : c("", !0),
			_(b).detail.error ? (n(), T("p", An, y(_(b).detail.error), 1)) : c("", !0),
			["ready", "stale"].includes(_(b).detail.job?.diagnostic_state) ? (n(), f(ee, {
				key: 2,
				diagnostic: _(b).detail.job.diagnostic,
				state: _(b).detail.job.diagnostic_state,
				revision: _(b).detail.job.diagnostic_revision,
				raw: _(b).detail.job.error_message,
				onChild: r[10] ||= (t, n) => e.deps.openTask?.(t, n)
			}, null, 8, [
				"diagnostic",
				"state",
				"revision",
				"raw"
			])) : c("", !0),
			p("pre", jn, y(_(b).detail.log || "（暂无日志）"), 1),
			_(b).detail.debug?.enabled ? (n(), T("div", Mn, [
				r[20] ||= p("strong", null, "网络调试", -1),
				p("div", Nn, [
					p("button", {
						type: "button",
						class: "ui-button",
						disabled: _(b).detail.comparing,
						onClick: se
					}, "与同批成功任务对比", 8, Pn),
					p("a", {
						class: "ui-link",
						href: `/api/jobs/${_(b).detail.id}/debug/har`,
						download: ""
					}, "下载脱敏 HAR", 8, Fn),
					p("button", {
						type: "button",
						class: "ui-button ui-button--primary",
						onClick: r[11] ||= (e) => _(h).action(`/api/jobs/${_(b).detail.id}/debug/release`, { action: "finish" })
					}, "结束调试并收口")
				]),
				_(b).detail.comparison ? (n(), T("pre", In, y(typeof _(b).detail.comparison == "object" ? JSON.stringify(_(b).detail.comparison, null, 2) : _(b).detail.comparison), 1)) : c("", !0),
				_(b).detail.compareError ? (n(), T("p", Ln, y(_(b).detail.compareError), 1)) : c("", !0)
			])) : c("", !0),
			_(b).detail.diagnostics?.captured ? (n(), T("div", Rn, [
				r[22] ||= p("strong", null, "失败诊断", -1),
				_(b).detail.diagnostics.screenshot_url ? (n(), T("a", {
					key: 0,
					class: "ui-link",
					href: String(_(b).detail.diagnostics.screenshot_url),
					target: "_blank",
					rel: "noopener"
				}, "打开失败截图", 8, zn)) : c("", !0),
				p("details", Bn, [r[21] ||= p("summary", null, "完整诊断证据", -1), p("pre", null, y(typeof _(b).detail.diagnostics == "object" ? JSON.stringify(_(b).detail.diagnostics, null, 2) : _(b).detail.diagnostics), 1)])
			])) : c("", !0)
		])], 544)], 8, mn));
	}
});
// src/registration.ts
function Hn(e, t = {}) {
	let n = b(Vn, { deps: {
		...t,
		api: t.api || Qt()
	} }), r = n.mount(e);
	return {
		load: r.load,
		ensureMeta: r.ensureMeta,
		loadSources: r.loadSources,
		setBatch: r.setBatch,
		create: r.create,
		runAction: r.runAction,
		setVisible: r.setVisible,
		setView: r.setView,
		loadSummary: r.loadSummary,
		renderEmailSupply: r.renderEmailSupply,
		applySummary: r.applySummary,
		action: r.action,
		openLog: r.openLog,
		closeDetail: r.closeDetail,
		destroy: () => n.unmount()
	};
}
export { Hn as mountRegistration };
