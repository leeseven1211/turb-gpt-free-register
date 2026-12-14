import { C as e, F as t, L as n, M as r, S as i, U as a, _ as o, a as s, d as c, et as l, ft as u, g as d, h as f, ht as p, i as m, j as h, l as g, m as _, mt as v, n as y, nt as b, o as x, q as S, s as C, ut as w, v as T, w as E, x as D } from "./_plugin-vue_export-helper-BjR0h-zT.js";
import { C as O, I as k, S as A, T as j, a as M, b as N, c as P, g as F, k as I, n as L, r as R, s as z, t as ee, v as B, x as V, y as H } from "./DiagnosticPanel-D-xyWLN8.js";
import { t as U } from "./useNativeDialog-dX46RJjf.js";
import { t as W } from "./errorLabels-Bhdqzgv8.js";
import { n as G, t as K } from "./time-DOD6oyhP.js";
import { n as q, r as te } from "./client-B5R_MNgP.js";
import { t as ne } from "./toast-T1KNFB7d.js";
import { a as J, r as re } from "./taskIds-BlchWwUp.js";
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
}, Re = /* @__PURE__ */ e({
	__name: "RegistrationProgress",
	props: {
		job: {},
		active: { type: Boolean },
		inline: { type: Boolean },
		focusFailure: { type: Boolean }
	},
	emits: ["log", "child"],
	setup(e, { emit: r }) {
		let a = e, s = r, l = _(() => a.job?.progress?.diagnostic_state ? a.job.progress : a.job), m = _(() => {
			let e = [
				a.job?.progress,
				a.job?.progress_snapshot,
				a.job?.progress_v2
			].find((e) => Array.isArray(e?.main_steps))?.main_steps || Object.entries(a.job?.progress_steps || {}).map(([e, t]) => ({
				id: e,
				...t
			}));
			return P(e.map((e, t) => ({
				...e,
				id: String(e.id || e.step_id || e.key || `step-${t + 1}`),
				label: e.label || e.name || e.id || e.step_id
			})));
		}), h = b(), y = b(), x = b(), S = _(() => {
			if (!a.inline) return;
			if (x.value) return m.value.find((e) => V(e) === x.value);
			if (!a.focusFailure) return;
			let e = String(F(a.job?.progress?.failure).step_id || "");
			return m.value.find((t) => V(t) === e) || m.value.find((e) => O(e) === "failed");
		});
		function C(e) {
			a.inline ? x.value = V(e) : s("log", V(e));
		}
		U(y, () => !!h.value && a.active, () => a.active);
		let E = (e) => k(N(e)), D = _(() => {
			let e = m.value.length;
			return e <= 1 ? 1 : e === 2 ? 2 : e === 3 || e === 6 ? 3 : e === 4 || e === 7 || e === 8 ? 4 : 5;
		});
		function j(e) {
			let t = [];
			return e.depends_on?.length && t.push("前置：" + e.depends_on.map((e) => {
				let t = m.value.find((t) => t.id === e || V(t) === e);
				return t ? A(t) : e;
			}).join("、")), e.execution?.condition?.label && t.push("条件：" + e.execution.condition.label), e.execution?.parallel_group && t.push("并行：" + e.execution.parallel_group), t.join(" · ");
		}
		function I(e) {
			let t = y.value;
			if (!t || e.target !== t) return;
			let n = t.getBoundingClientRect();
			(e.clientX < n.left || e.clientX > n.right || e.clientY < n.top || e.clientY > n.bottom) && (h.value = void 0);
		}
		function H(e) {
			let t = F(e.debug_pause);
			return t.state === "paused" ? `调试暂停 · 等待结束调试${t.paused_at ? ` · 暂停于 ${G(t.paused_at)}` : " · 暂停时间未记录"}${t.hold_until ? ` · 保留至 ${G(t.hold_until)}` : ""}` : "";
		}
		function W(e) {
			let t = e.attempts || [], n = e.children || [], r = (e) => e.raw_stage_label || n.find((t) => t.id === e.raw_stage)?.label || e.raw_stage || "阶段", i = [...new Set(t.map(r))];
			return [
				`${A(e)} · ${z(e)}`,
				H(e),
				e.reason || e.message || "",
				`开始：${G(e.started_at)}`,
				`结束：${G(e.completed_at)}`,
				`耗时：${E(e)}`,
				i.length ? `已记录阶段：${i.join("、")}` : "",
				n.length ? `子步骤（${n.length}）` : "",
				...n.map((e) => `${A(e)} · ${z(e)} · ${E(e)}${e.reason || e.message ? `\n${e.reason || e.message}` : ""}`),
				t.length ? `阶段事件（${t.length} 条）` : "",
				...t.map((e, t) => `${t + 1}. ${r(e)} · ${B(e.display_status || e.state)}${e.created_at ? ` · ${G(e.created_at)}` : e.event_time_known === !1 ? " · 发生时间未记录" : ""}${e.message ? `\n${e.message}` : ""}`),
				a.inline ? "点击步骤查看阶段摘要" : "点击步骤查看对应日志"
			].filter(Boolean).join("\n");
		}
		return (r, a) => (t(), T("div", ie, [
			["ready", "stale"].includes(l.value?.diagnostic_state) ? (t(), d(ee, {
				key: 0,
				diagnostic: l.value.diagnostic,
				state: l.value.diagnostic_state,
				revision: l.value.diagnostic_revision,
				raw: e.job.error_message,
				onChild: a[0] ||= (e, t) => s("child", e, t)
			}, null, 8, [
				"diagnostic",
				"state",
				"revision",
				"raw"
			])) : o("", !0),
			m.value.length ? (t(), T("div", ae, [e.inline ? (t(), T("h3", oe, "执行阶段")) : o("", !0), a[6] ||= f("p", { class: "registration-step-note" }, "按首次记录排列，不代表固定执行顺序", -1)])) : o("", !0),
			m.value.length ? (t(), T("ul", {
				key: 2,
				class: u(["registration-steps", `is-count-${m.value.length === 1 ? "1" : m.value.length === 2 ? "2" : "many"}`]),
				style: v({ "--reg-step-cols": D.value }),
				"aria-label": "注册执行阶段，排列不代表固定顺序"
			}, [(t(!0), T(c, null, n(m.value, (r) => (t(), T("li", {
				key: w(V)(r),
				class: u([`is-${w(O)(r)}`, { "is-inspected": S.value === r }])
			}, [f("button", {
				type: "button",
				title: W(r),
				"aria-pressed": e.inline ? S.value === r : void 0,
				onClick: (e) => C(r)
			}, [
				f("strong", ce, [w(O)(r) === "success" || w(O)(r) === "recovered" ? (t(), T("span", le, "✓")) : [
					"failed",
					"request_unknown",
					"manual_reconcile",
					"password_confirmation_pending"
				].includes(w(O)(r)) ? (t(), T("span", ue, "!")) : [
					"running",
					"active",
					"queued",
					"waiting",
					"awaiting_confirmation"
				].includes(w(O)(r)) ? (t(), T("span", de)) : [
					"stopped",
					"interrupted",
					"debug_paused",
					"attention_required",
					"partial_success",
					"unconfirmed",
					"record_incomplete",
					"deferred"
				].includes(w(O)(r)) ? (t(), T("span", fe)) : (t(), T("span", pe)), f("span", me, p(w(A)(r)), 1)]),
				f("span", he, [f("small", ge, p(w(z)(r)), 1), f("small", _e, "耗时 " + p(E(r)), 1)]),
				(t(!0), T(c, null, n(w(M)(r), (e) => (t(), T("small", {
					key: e,
					class: "registration-step-marker"
				}, p(e), 1))), 128)),
				H(r) ? (t(), T("small", ve, p(H(r)), 1)) : o("", !0),
				j(r) ? (t(), T("span", ye, p(j(r)), 1)) : o("", !0)
			], 8, se), e.inline ? o("", !0) : (t(), T("button", {
				key: 0,
				type: "button",
				"aria-label": `查看${w(A)(r)}的关系与证据`,
				onClick: (e) => h.value = r
			}, "详情", 8, be))], 2))), 128))], 6)) : o("", !0),
			S.value ? (t(), T("div", {
				key: 3,
				class: "registration-stage-selected",
				"data-tone": w(O)(S.value)
			}, [f("div", Se, [f("div", Ce, [f("strong", null, p(w(A)(S.value)), 1), f("span", we, " · " + p(w(z)(S.value)), 1)]), S.value.reason || S.value.message ? (t(), T("p", Te, p(S.value.reason || S.value.message), 1)) : e.focusFailure && w(V)(S.value) === w(F)(e.job.progress?.failure).step_id && w(F)(e.job.progress?.failure).message ? (t(), T("p", Ee, p(w(F)(e.job.progress?.failure).message), 1)) : o("", !0)]), f("div", De, [f("button", {
				type: "button",
				class: "registration-stage-btn-detail",
				"aria-label": `查看${w(A)(S.value)}的关系与证据`,
				onClick: a[1] ||= (e) => h.value = S.value
			}, "阶段详情", 8, Oe), f("button", {
				type: "button",
				class: "registration-stage-btn-log",
				onClick: a[2] ||= (e) => s("log", w(V)(S.value))
			}, "阶段日志")])], 8, xe)) : m.value.length ? o("", !0) : (t(), T("p", ke, "暂无阶段记录，可查看任务日志。")),
			m.value.length ? (t(), T("details", Ae, [a[7] ||= f("summary", null, "依赖与执行记录", -1), f("div", je, [(t(!0), T(c, null, n(m.value, (e) => (t(), T("div", {
				key: w(V)(e),
				class: "registration-relations-item"
			}, [f("div", Me, [f("strong", null, p(w(A)(e)), 1), f("span", Ne, p(w(z)(e)), 1)]), i(R, {
				step: e,
				siblings: m.value
			}, null, 8, ["step", "siblings"])]))), 128))])])) : o("", !0),
			f("dialog", {
				ref_key: "dialog",
				ref: y,
				class: "registration-dialog registration-step-dialog",
				"aria-label": "注册步骤关系与证据",
				onCancel: a[4] ||= g((e) => h.value = void 0, ["prevent"]),
				onClose: a[5] ||= (e) => h.value = void 0,
				onClick: I
			}, [f("header", null, [f("div", Pe, [f("h3", null, p(h.value ? w(A)(h.value) : "步骤详情"), 1), h.value ? (t(), T("span", {
				key: 0,
				class: "registration-dialog-pill",
				"data-tone": w(O)(h.value)
			}, p(w(z)(h.value)), 9, Fe)) : o("", !0)]), f("button", {
				type: "button",
				class: "ui-button registration-dialog-close",
				onClick: a[3] ||= (e) => h.value = void 0
			}, "关闭")]), f("div", Ie, [h.value && H(h.value) ? (t(), T("p", Le, p(H(h.value)), 1)) : o("", !0), h.value ? (t(), d(L, {
				key: 1,
				step: h.value,
				siblings: m.value
			}, null, 8, ["step", "siblings"])) : o("", !0)])], 544)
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
	let { text: t, secondary: n } = K(e);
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
		let t = e.error_info ? W(F(e.error_info)) : "", n = j(He(e).label);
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
	let t = e.status_counts || {}, n = Number(t.running || 0) + Number(t.stopping || 0), r = Number(t.pending || 0), i = e.created_at ? G(e.created_at).replace(/:\d{2}$/, "") : String(e.batch_id), a = Number(t.partial_success || 0);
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
}, nt = ["value"], rt = ["value"], it = ["disabled"], at = ["disabled"], ot = ["disabled"], st = /* @__PURE__ */ e({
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
	setup(e, { emit: r }) {
		let i = r;
		return (r, a) => (t(), T("header", Je, [f("div", null, [f("div", Ye, [
			a[4] ||= f("h2", { id: "registration-batch-title" }, "任务批次进度", -1),
			e.batch ? (t(), T("span", {
				key: 0,
				class: "registration-state",
				"data-tone": e.batchStatus.tone
			}, p(e.batchStatus.label), 9, Xe)) : o("", !0),
			e.batch?.projection_delayed ? (t(), T("span", Ze, "进度同步中")) : o("", !0)
		]), e.batch ? (t(), T("p", Qe, [
			f("span", null, p(w(Ve)(e.batch.total ?? e.counts.all)) + " 个任务", 1),
			e.batch.workers ? (t(), T("span", $e, "并发 " + p(e.batch.workers), 1)) : o("", !0),
			e.batchDuration ? (t(), T("span", et, "批次耗时 " + p(e.batchDuration), 1)) : o("", !0)
		])) : o("", !0)]), e.batchOptions.length ? (t(), T("div", tt, [
			f("select", {
				value: e.batchId,
				"aria-label": "选择任务批次",
				onChange: a[0] ||= (e) => i("select", e.target.value)
			}, [(t(!0), T(c, null, n(e.batchOptions, (e) => (t(), T("option", {
				key: String(e.batch_id),
				value: String(e.batch_id)
			}, p(w(qe)(e)), 9, rt))), 128))], 40, nt),
			e.actions.stopBatch ? (t(), T("button", {
				key: 0,
				type: "button",
				disabled: e.mutating,
				onClick: a[1] ||= (e) => i("batchAction", "stopBatch")
			}, "停止运行", 8, it)) : o("", !0),
			e.actions.cancelBatch ? (t(), T("button", {
				key: 1,
				type: "button",
				disabled: e.mutating,
				onClick: a[2] ||= (e) => i("batchAction", "cancelBatch")
			}, "取消排队", 8, at)) : o("", !0),
			e.actions.retryBatch ? (t(), T("button", {
				key: 2,
				type: "button",
				disabled: e.mutating,
				onClick: a[3] ||= (e) => i("batchAction", "retryBatch")
			}, "重跑失败", 8, ot)) : o("", !0)
		])) : o("", !0)]));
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
], ft = ["data-tone"], pt = /* @__PURE__ */ e({
	__name: "RegistrationBatchStats",
	props: {
		displayedFilters: {},
		counts: {},
		filter: {}
	},
	emits: ["filter"],
	setup(e, { emit: r }) {
		let i = r;
		return (r, a) => (t(), T(c, null, [f("div", ct, [(t(!0), T(c, null, n(e.displayedFilters.slice(1), (n) => (t(), T("span", {
			key: n.key,
			"data-tone": n.key,
			style: v({ flexGrow: e.counts[n.key] })
		}, null, 12, lt))), 128))]), f("div", ut, [(t(!0), T(c, null, n(e.displayedFilters, (n) => (t(), T("button", {
			key: n.key,
			type: "button",
			"data-batch-filter": n.key,
			"aria-pressed": e.filter === n.key,
			onClick: (e) => i("filter", n.key)
		}, [n.key === "all" ? o("", !0) : (t(), T("span", {
			key: 0,
			class: "registration-status-dot",
			"data-tone": n.key,
			"aria-hidden": "true"
		}, null, 8, ft)), D(p(n.label) + " " + p(w(Ve)(e.counts[n.key])), 1)], 8, dt))), 128))])], 64));
	}
});
// src/features/registration/useRegistrationBatchPanel.ts
function mt(e) {
	let t = b("all"), n = b(null), r = b(!1), i = _(() => e.batch?.items || []), o = _(() => e.batch && !e.batches.some((t) => String(t.batch_id) === String(e.batch?.batch_id)) ? [e.batch, ...e.batches] : e.batches), s = _(() => {
		let e = {
			all: i.value.length,
			success: 0,
			failed: 0,
			running: 0,
			queued: 0,
			other: 0
		};
		for (let t of i.value) e[X(t)]++;
		return e;
	}), c = _(() => ze.filter((e) => e.key !== "other" || s.value.other || t.value === "other")), l = _(() => t.value === "all" ? i.value : i.value.filter((e) => X(e) === t.value)), u = _(() => l.value.find((e) => String(e.id) === n.value)), d = b(), f = b(""), p, m = _(() => {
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
	}), g = _(() => Be(e.batch?.started_at, e.batch?.completed_at)), v = _(() => {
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
	function x(e) {
		t.value = e, n.value = null, r.value = !1, e === "failed" && l.value.length === 1 && (n.value = String(l.value[0].id), r.value = !0);
	}
	function S(e) {
		let t = String(e.id);
		n.value = n.value === t ? null : t, r.value = n.value !== null && X(e) === "failed";
	}
	function C() {
		p?.abort(), p = void 0, d.value = void 0, f.value = "";
	}
	let w = (e) => String(e?.operation_run_id ?? "");
	async function T(t) {
		if (p || !e.active) return;
		let n = new AbortController();
		p = n, f.value = "";
		try {
			let r = await e.readProgress(t.id, n.signal);
			if (n.signal.aborted) return;
			if (!r.ok || !r.job || String(r.job.id) !== String(t.id) || !Array.isArray(F(r.job.progress).main_steps)) throw Error("阶段详情读取失败，请重试");
			if (w(t) && w(t) !== w(r.job)) throw Error("当前执行已更新，请刷新批次后重试");
			d.value = r.job;
		} catch (e) {
			!n.signal.aborted && !q(e) && (f.value = e instanceof Error ? e.message : "阶段详情读取失败，请重试");
		} finally {
			p === n && (p = void 0);
		}
	}
	return a(() => e.batchId, () => x("all")), a([
		() => e.active,
		() => e.batchId,
		u,
		() => e.refreshGeneration
	], ([t, i, a, o], [, s, c, l]) => {
		if (!t || !a) {
			C(), t && e.batch && n.value !== null && (n.value = null, r.value = !1);
			return;
		}
		let u = i !== s || String(a.id) !== String(c?.id) || w(a) !== w(c) || Y(a) !== (c && Y(c)), p = o !== l;
		(u || p) && C(), (u || p || !d.value && !f.value || X(a) === "running") && T(a);
	}), h(C), {
		filter: t,
		expandedId: n,
		focusFailure: r,
		rows: i,
		batchOptions: o,
		counts: s,
		displayedFilters: c,
		displayedRows: l,
		progressJob: d,
		progressError: f,
		batchStatus: m,
		batchDuration: g,
		rowSummaries: v,
		rowStatus: y,
		setFilter: x,
		toggleDetails: S,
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
}, Xt = /* @__PURE__ */ e({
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
	setup(e, { emit: r }) {
		let a = e, s = r, { filter: l, expandedId: u, focusFailure: d, rows: m, batchOptions: h, counts: g, displayedFilters: _, displayedRows: v, progressJob: y, progressError: b, batchStatus: x, batchDuration: S, rowSummaries: C, rowStatus: E, setFilter: O, toggleDetails: k, loadProgress: A } = mt(a);
		return (r, a) => (t(), T("section", {
			class: "registration-batch",
			"aria-labelledby": "registration-batch-title",
			"aria-busy": e.loading
		}, [
			i(st, {
				batch: e.batch,
				"batch-id": e.batchId,
				"batch-options": w(h),
				"batch-status": w(x),
				"batch-duration": w(S),
				counts: w(g),
				actions: e.actions,
				mutating: e.mutating,
				onSelect: a[0] ||= (e) => s("select", e),
				onBatchAction: a[1] ||= (e) => s("batchAction", e)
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
			e.error ? (t(), T("div", gt, [D(p(e.error) + " ", 1), f("button", {
				type: "button",
				onClick: a[2] ||= (e) => s("refresh")
			}, "刷新批次")])) : !e.batch || !w(m).length ? (t(), T("p", _t, p(e.loading ? "正在读取任务批次…" : "暂无注册任务批次"), 1)) : o("", !0),
			e.batch && w(g).all ? (t(), T(c, { key: 2 }, [
				i(pt, {
					"displayed-filters": w(_),
					counts: w(g),
					filter: w(l),
					onFilter: w(O)
				}, null, 8, [
					"displayed-filters",
					"counts",
					"filter",
					"onFilter"
				]),
				(t(!0), T(c, null, n(w(C), ({ job: r, tone: l, result: m, identity: h, elapsed: g, started: _, completed: v }) => (t(), T("article", {
					key: String(r.id),
					class: "registration-batch-card",
					"data-tone": l
				}, [f("div", yt, [
					f("div", bt, [f("strong", null, p(r.email || ([
						"pending",
						"queued",
						"waiting"
					].includes(w(Y)(r)) ? "等待执行…" : "准备邮箱中…")), 1), f("small", null, p(h), 1)]),
					f("div", xt, [f("span", {
						class: "registration-state",
						"data-tone": l
					}, p(w(E)(r)), 9, St), m ? (t(), T("small", Ct, p(m), 1)) : o("", !0)]),
					g || _ || v ? (t(), T("div", wt, [g ? (t(), T("strong", Tt, "运行耗时 " + p(g), 1)) : o("", !0), f("div", Et, [_ ? (t(), T("small", Dt, [a[4] ||= D("开始 ", -1), f("time", {
						datetime: r.started_at || void 0,
						title: _.full
					}, p(_.label), 9, Ot)])) : o("", !0), v ? (t(), T("small", kt, [a[5] ||= D("结束 ", -1), f("time", {
						datetime: r.completed_at || void 0,
						title: v.full
					}, p(v.label), 9, At)])) : o("", !0)])])) : o("", !0),
					f("div", jt, [
						f("button", {
							type: "button",
							"aria-label": `查看阶段 · ${r.email || `任务 #${r.id}`}`,
							"aria-expanded": w(u) === String(r.id),
							"aria-controls": `registration-stages-${r.id}`,
							onClick: (e) => w(k)(r)
						}, "阶段", 8, Mt),
						f("button", {
							type: "button",
							"aria-label": `查看日志 · ${r.email || `任务 #${r.id}`}`,
							onClick: (e) => s("log", r.id)
						}, "日志", 8, Nt),
						r.retryable ? (t(), T("button", {
							key: 0,
							type: "button",
							disabled: e.mutating,
							onClick: (e) => s("retry", r)
						}, p(r.retry_label || "重试"), 9, Pt)) : o("", !0)
					])
				]), f("div", {
					id: `registration-stages-${r.id}`,
					class: "registration-batch-evidence",
					hidden: w(u) !== String(r.id),
					"data-progress-state": w(u) === String(r.id) ? w(b) ? "error" : w(y) ? "ready" : "loading" : void 0
				}, [w(u) === String(r.id) ? (t(), T(c, { key: 0 }, [w(b) ? (t(), T("p", It, [D(p(w(b)) + " ", 1), f("button", {
					type: "button",
					onClick: (e) => w(A)(r)
				}, "重试读取", 8, Lt)])) : w(y) ? o("", !0) : (t(), T("p", Rt, "正在读取阶段详情…")), w(y) ? (t(), T(c, { key: 2 }, [
					i(Re, {
						job: w(y),
						active: e.active,
						inline: "",
						"focus-failure": w(d),
						onLog: (e) => s("log", r.id, e),
						onChild: a[3] ||= (e, t) => s("child", e, t)
					}, null, 8, [
						"job",
						"active",
						"focus-failure",
						"onLog"
					]),
					w(y).error_message ? (t(), T("details", zt, [a[6] ||= f("summary", null, "原始错误摘要", -1), f("pre", Bt, p(w(Ke)(w(y).error_message)), 1)])) : o("", !0),
					w(H)(w(y).attempts).length || w(H)(w(y).route_attempts).length ? (t(), T("details", Vt, [
						a[7] ||= f("summary", null, "尝试与线路记录", -1),
						(t(!0), T(c, null, n(w(H)(w(y).attempts), (n) => (t(), T("div", {
							key: w(j)(n.id || n.attempt_id),
							class: "registration-attempt-item"
						}, [f("span", Ht, p(e.statusLabel(n.status)), 1), w(Ge)(n.error_message) ? (t(), T("pre", Ut, p(w(Ke)(n.error_message)), 1)) : (t(), T("p", Wt, p(n.error_message || "已记录"), 1))]))), 128)),
						(t(!0), T(c, null, n(w(H)(w(y).route_attempts), (n) => (t(), T("div", {
							key: w(j)(n.route_attempt_no),
							class: "registration-attempt-item"
						}, [f("span", Gt, "线路尝试 " + p(n.route_attempt_no || 1), 1), w(Ge)(n.retry_reason) ? (t(), T("pre", Kt, p(w(Ke)(n.retry_reason)), 1)) : (t(), T("p", qt, p(n.retry_reason || e.statusLabel(n.status)), 1))]))), 128))
					])) : o("", !0)
				], 64)) : o("", !0)], 64)) : o("", !0)], 8, Ft)], 8, vt))), 128)),
				w(v).length ? o("", !0) : (t(), T("p", Jt, "没有符合条件的任务")),
				f("p", Yt, "显示 " + p(w(Ve)(w(v).length)) + " 条任务", 1)
			], 64)) : o("", !0)
		], 8, ht));
	}
}), Z = (e, t = {}) => te(e, t, re), Zt = (e) => ({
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
				y() && !q(e) && (t.error = Q(e));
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
		return e.progress(J(t), n);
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
			m() && !q(e) && (n.detail.error = Q(e));
		} finally {
			m() && (n.detail.loading = !1, nn.includes(String(n.detail.job?.status || "")) || (o = window.setTimeout(() => void p(), 2e3)));
		}
	}
	function m(e, r) {
		let i = J(e), a = [...n.jobs, ...n.batch?.items || []].find((e) => String(e.id) === String(i));
		a?.operation_task_id && t.openTask ? t.openTask(a.operation_task_id, a.operation_run_id || null, r || null) : (f(), s = !1, n.detail = {
			...on(),
			id: i
		}, p(!1, !0));
	}
	function h() {
		f(), s = !1, n.detail = on();
	}
	async function g(t) {
		let r = J(t);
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
			if (o() && !q(e)) throw n.detail.compareError = Q(e), e;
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
var un = (e) => encodeURIComponent(String(J(e)));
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
	let v = _(() => ({
		stopBatch: !!n.batchId && g("stopBatch").length > 0,
		cancelBatch: !!n.batchId && g("cancelBatch").length > 0,
		retryBatch: g("retryBatch").length > 0
	}));
	async function y(e, r, i = [], o = !1) {
		let s = e === "stopBatch" || e === "cancelBatch" || e === "retryBatch" ? g(e) : [], c = e === "retryBulk" || e === "deleteBulk" ? i.map((e) => J(e)) : s.map((e) => J(e.id));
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
		batchActions: v
	};
}
// src/features/registration/useRegistration.ts
var fn = 1e4;
function pn(e) {
	let t = e.api || Qt(), n = b(!!e.visible), r = b(!document.hidden), i = !1, a = _(() => n.value && r.value && !i), o = l({
		jobs: [],
		total: 0,
		batch: null,
		batches: [],
		meta: null,
		summary: null,
		view: e.view || "launch",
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
	}), s = _(() => o.creating), c = _(() => {
		let e = o.meta?.capabilities?.features?.register;
		return o.metaError ? o.metaError : o.meta ? e?.enabled === !0 ? "" : String(e?.reason || "注册资格未确认，请刷新后重试") : o.metaError || "注册资格未确认，请刷新后重试";
	}), u = (t, n) => ne(t, n, e.notify), d = 0, f = 0, p, m, g, v, y = 0, x = !0, S = {
		hold: 0,
		refreshPending: !1
	}, { invalidateJobs: C, shouldPollJobs: w, load: T, setBatch: D, readBatchProgress: O, updateQuery: k, setPage: A, setSize: j } = cn({
		api: t,
		state: o,
		active: a,
		mutations: S
	}), { invalidateDetail: M, refreshDetail: N, openLog: P, closeDetail: F, compare: I } = ln({
		api: t,
		deps: e,
		state: o,
		docVisible: r,
		isDisposed: () => i
	}), { create: L, action: R, executeAction: z, batchActions: ee } = dn({
		api: t,
		deps: e,
		state: o,
		registrationUnavailable: c,
		mutations: S,
		notify: u,
		invalidatePageReads: B,
		load: T,
		closeDetail: F,
		refreshDetail: N
	});
	function B() {
		C(), d++, g?.controller.abort(), g = void 0, f++, v?.controller.abort(), v = void 0;
	}
	function V() {
		window.clearInterval(p), window.clearInterval(m), p = m = void 0;
	}
	function H(e) {
		o.summary = e;
	}
	function U(e) {
		o.summary = {
			...o.summary || {},
			email_supply: e || {}
		};
	}
	function W() {
		if (!a.value) return Promise.resolve();
		g?.controller.abort();
		let e = ++d, n = new AbortController(), r = (async () => {
			try {
				let r = await t.summary(n.signal);
				e === d && a.value && H(r);
			} catch (t) {
				e === d && a.value && !q(t) && U({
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
			controller: n
		}, r;
	}
	function G(e = !1) {
		if (v) return v.promise;
		if (e && (x = !0), !a.value || !x && o.meta && Date.now() - y < fn) return Promise.resolve();
		let n = ++f, r = new AbortController(), i = (async () => {
			try {
				let e = await t.metadata(r.signal);
				if (n !== f || !a.value) return;
				o.meta = {
					...e,
					sources: Array.isArray(e.sources) ? e.sources : []
				}, o.metaError = "", y = Date.now(), x = !1;
			} catch (e) {
				if (n === f && a.value && !q(e)) {
					let t = Q(e);
					o.metaError = /[\u3400-\u9fff]/.test(t) ? t : `邮箱来源读取失败，请稍后重试${t ? `（${t}）` : ""}`;
				}
			} finally {
				n === f && (v = void 0);
			}
		})();
		return v = {
			version: n,
			promise: i,
			controller: r
		}, i;
	}
	function K(e = !1) {
		V(), a.value && (G(e), T({ coalesce: !0 }, !0), W(), p = window.setInterval(() => {
			T({ automatic: !0 });
		}, 5e3), m = window.setInterval(() => {
			g || W(), G(!0);
		}, 1e4));
	}
	function te(e) {
		n.value !== e && (n.value = e, e ? K(!0) : (V(), B()));
	}
	function J(e) {
		["launch", "tasks"].includes(e) && o.view !== e && (o.view = e, C(), T({ coalesce: !0 }));
	}
	function re() {
		r.value = !document.hidden, r.value ? (K(!0), o.detail.id !== null && N()) : (V(), B(), M());
	}
	function ie() {
		i = !0, V(), B(), M(), document.removeEventListener("visibilitychange", re);
	}
	return document.addEventListener("visibilitychange", re), E() && h(ie), {
		state: o,
		active: a,
		creating: s,
		registrationUnavailable: c,
		ensureMeta: G,
		load: T,
		loadSummary: W,
		renderEmailSupply: U,
		applySummary: H,
		setVisible: te,
		setView: J,
		setBatch: D,
		updateQuery: k,
		setPage: A,
		setSize: j,
		shouldPollJobs: w,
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
}, zn = ["href"], Bn = { class: "registration-dialog-details" }, Vn = /* @__PURE__ */ e({
	__name: "RegistrationPage",
	props: { deps: {} },
	setup(e, { expose: i }) {
		let l = e, h = pn({
			...l.deps,
			view: "launch"
		}), { state: v } = h, y = b();
		U(y, () => v.detail.id !== null, () => h.active.value);
		let E = b(1), O = b(3), k = b(""), A = b(!1), j = _(() => v.view === "launch"), M = _(() => v.statusCounts.active ?? [
			"pending",
			"running",
			"stopping"
		].reduce((e, t) => e + Number((Object.keys(v.statusCounts).length ? v.statusCounts : v.batch?.status_counts || {})[t] || 0), 0)), N = _(() => !!v.meta?.manual_mode), P = b(!1), F = _(() => {
			let e = new Map((v.meta?.sources || []).map((e) => [String(e.value), {
				value: String(e.value),
				label: e.label || String(e.value)
			}])), t = v.facets.email_source;
			for (let n of Array.isArray(t) ? t : []) {
				let t = String(typeof n == "object" ? n.value : n);
				e.has(t) || e.set(t, {
					value: t,
					label: typeof n == "object" && n.label || t
				});
			}
			return [...e.values()];
		}), I = _(() => N.value ? [{
			value: "manual",
			label: "手动配置邮箱"
		}] : v.meta?.sources?.filter((e) => e.enabled === !0) || []), L = _(() => v.metaError || v.meta && (h.registrationUnavailable.value || (I.value.length ? "" : "没有可用的邮箱来源。请先导入本地邮箱，再重新选择。")) || ""), R = _(() => L.value || v.metaError || (v.meta ? N.value ? "使用手动配置的邮箱来源。" : k.value ? "" : "请选择本批使用的邮箱来源。" : "正在读取邮箱来源…")), z = _(() => v.summary?.email_supply || {}), B = (e) => {
			let t = z.value[e];
			return Number.isInteger(t) && Number(t) >= 0 ? t : z.value.status === "error" ? "读取失败" : "未知";
		}, V = _(() => `仅统计本地库存；用完后请手动导入；邮箱由 Email Butler 等邮箱服务准备${z.value.reason ? `；${z.value.reason}` : ""}`), H = _(() => [
			{
				label: "已注册",
				value: v.summary?.accounts ?? "—"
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
		]), W = (e) => v.meta?.registration_drivers?.find((t) => String(t.value) === String(e))?.label || {
			protocol: "本地优化 Protocol（历史）",
			protocol_oss: "开源 Protocol（历史）",
			protocol_oss_2: "开源protocol-2",
			sentinel_rs: "Rust sentinel-rs",
			roxy: "本地 Roxy",
			roxy_oss: "开源 Roxy（历史）"
		}[String(e || "")] || String(e || "未知"), G = (e) => F.value.find((t) => String(t.value) === String(e))?.label || String(e || "-"), K = (e) => ({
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
		function q(e) {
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
		let te = async (e) => l.deps.confirm ? await l.deps.confirm(e) : window.confirm(e);
		function ne(e) {
			h.setVisible(e);
		}
		function J(e) {
			h.setView(e === "tasks" ? "launch" : e);
		}
		function re(e) {
			let t = y.value;
			if (!t || e.target !== t) return;
			let n = t.getBoundingClientRect();
			(e.clientX < n.left || e.clientX > n.right || e.clientY < n.top || e.clientY > n.bottom) && h.closeDetail();
		}
		async function ie() {
			if (v.creating || P.value) return;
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
				if (M.value > 0 && !await te(`当前任务表里已有 ${M.value} 个任务在跑或排队，这次会再加 ${e} 个，确定继续？`)) return;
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
			if (v.detail.id != null) try {
				await h.compare(v.detail.id);
			} catch {}
		}
		return i({
			create: h.create,
			runAction: h.executeAction,
			setBatch: h.setBatch,
			loadSources: () => h.ensureMeta(!0),
			load: h.load,
			ensureMeta: h.ensureMeta,
			setVisible: ne,
			setView: J,
			loadSummary: h.loadSummary,
			renderEmailSupply: h.renderEmailSupply,
			applySummary: h.applySummary,
			action: h.action,
			openLog: h.openLog,
			closeDetail: h.closeDetail
		}), a([N, I], () => {
			N.value ? k.value = "manual" : I.value.some((e) => e.value === k.value) || (k.value = "");
		}, { immediate: !0 }), r(() => {
			h.ensureMeta();
		}), (r, i) => (t(), T("div", {
			class: "registration-vue-page",
			"data-view": w(v).view
		}, [S(f("section", hn, [
			f("dl", gn, [(t(!0), T(c, null, n(H.value, (e) => (t(), T("div", { key: e.label }, [f("dt", null, p(e.label), 1), f("dd", null, p(typeof e.value == "number" ? e.value.toLocaleString("zh-CN") : e.value), 1)]))), 128))]),
			f("section", _n, [i[19] ||= f("h2", { id: "registration-launch-title" }, "新建注册批次", -1), f("form", {
				novalidate: "",
				onSubmit: g(ie, ["prevent"])
			}, [f("div", vn, [
				f("label", null, [i[15] ||= D("邮箱来源 ", -1), S(f("select", {
					"onUpdate:modelValue": i[0] ||= (e) => k.value = e,
					disabled: !w(v).meta || N.value || !I.value.length,
					"aria-describedby": R.value ? "registration-launch-hint registrationEmailSupplyHint" : "registrationEmailSupplyHint"
				}, [i[14] ||= f("option", { value: "" }, "请选择本次邮箱来源", -1), (t(!0), T(c, null, n(I.value, (e) => (t(), T("option", {
					key: String(e.value),
					value: String(e.value)
				}, p(e.label || e.value), 9, bn))), 128))], 8, yn), [[s, k.value]])]),
				f("label", null, [i[16] ||= D("注册数量", -1), S(f("input", {
					"onUpdate:modelValue": i[1] ||= (e) => E.value = e,
					min: "1",
					type: "number",
					inputmode: "numeric"
				}, null, 512), [[
					x,
					E.value,
					void 0,
					{ number: !0 }
				]])]),
				f("label", null, [i[17] ||= D("并发线程", -1), S(f("input", {
					"onUpdate:modelValue": i[2] ||= (e) => O.value = e,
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
				f("label", xn, [S(f("input", {
					"onUpdate:modelValue": i[3] ||= (e) => A.value = e,
					type: "checkbox"
				}, null, 512), [[m, A.value]]), i[18] ||= D(" 调试模式", -1)]),
				f("button", {
					type: "submit",
					class: "registration-start",
					disabled: w(v).creating || P.value || !k.value || !!L.value,
					title: L.value || void 0
				}, p(w(v).creating ? "提交中…" : "开始注册"), 9, Sn)
			]), f("p", Cn, [
				R.value ? (t(), T("span", {
					key: 0,
					id: "registration-launch-hint",
					class: u(["registration-hint-badge", { "registration-warning": L.value }]),
					role: "status"
				}, p(R.value), 3)) : o("", !0),
				w(v).metaError ? (t(), T("button", {
					key: 1,
					type: "button",
					class: "ui-link",
					"data-registration-source-retry": "",
					onClick: i[4] ||= (e) => w(h).ensureMeta(!0)
				}, "重试")) : o("", !0),
				f("span", wn, p(V.value), 1)
			])], 32)]),
			j.value ? (t(), d(Xt, {
				key: 0,
				batch: w(v).batch,
				batches: w(v).batches,
				"batch-id": w(v).batchId,
				"refresh-generation": w(v).batchRefreshGeneration,
				active: w(h).active.value,
				loading: w(v).loading,
				error: w(v).error,
				actions: w(h).batchActions.value,
				mutating: Object.keys(w(v).pendingActions).length > 0,
				"status-label": K,
				"source-label": G,
				"driver-label": W,
				"read-progress": w(h).readBatchProgress,
				onSelect: oe,
				onRefresh: i[5] ||= (e) => w(h).load(),
				onBatchAction: i[6] ||= (e) => ae(e),
				onRetry: i[7] ||= (e) => ae("retry", e),
				onLog: w(h).openLog,
				onChild: i[8] ||= (t, n) => e.deps.openTask?.(t, n)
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
			])) : o("", !0)
		], 512), [[C, j.value]]), f("dialog", {
			ref_key: "logDialog",
			ref: y,
			class: "registration-dialog registration-log-dialog",
			"aria-labelledby": "registration-log-title",
			onCancel: i[12] ||= g((...e) => w(h).closeDetail && w(h).closeDetail(...e), ["prevent"]),
			onClose: i[13] ||= (...e) => w(h).closeDetail && w(h).closeDetail(...e),
			onClick: re
		}, [f("header", null, [f("div", Tn, [f("h2", En, "任务 #" + p(w(v).detail.id) + " 日志", 1), w(v).detail.job ? (t(), T(c, { key: 0 }, [w(v).detail.job.email ? (t(), T("span", {
			key: 0,
			class: "registration-dialog-email",
			title: String(w(v).detail.job.email)
		}, p(w(v).detail.job.email), 9, Dn)) : o("", !0), f("span", { class: u(["ui-badge registration-status-badge", `ui-badge--${q(w(v).detail.job)}`]) }, p(K(w(v).detail.job.debug_state === "paused" ? "debug_paused" : w(v).detail.job.display_status || w(v).detail.job.status)), 3)], 64)) : o("", !0)]), f("button", {
			type: "button",
			class: "ui-button registration-dialog-close",
			onClick: i[9] ||= (...e) => w(h).closeDetail && w(h).closeDetail(...e)
		}, "关闭")]), f("div", On, [
			w(v).detail.loading ? (t(), T("p", kn, "加载中…")) : o("", !0),
			w(v).detail.error ? (t(), T("p", An, p(w(v).detail.error), 1)) : o("", !0),
			["ready", "stale"].includes(w(v).detail.job?.diagnostic_state) ? (t(), d(ee, {
				key: 2,
				diagnostic: w(v).detail.job.diagnostic,
				state: w(v).detail.job.diagnostic_state,
				revision: w(v).detail.job.diagnostic_revision,
				raw: w(v).detail.job.error_message,
				onChild: i[10] ||= (t, n) => e.deps.openTask?.(t, n)
			}, null, 8, [
				"diagnostic",
				"state",
				"revision",
				"raw"
			])) : o("", !0),
			f("pre", jn, p(w(v).detail.log || "（暂无日志）"), 1),
			w(v).detail.debug?.enabled ? (t(), T("div", Mn, [
				i[20] ||= f("strong", null, "网络调试", -1),
				f("div", Nn, [
					f("button", {
						type: "button",
						class: "ui-button",
						disabled: w(v).detail.comparing,
						onClick: se
					}, "与同批成功任务对比", 8, Pn),
					f("a", {
						class: "ui-link",
						href: `/api/jobs/${w(v).detail.id}/debug/har`,
						download: ""
					}, "下载脱敏 HAR", 8, Fn),
					f("button", {
						type: "button",
						class: "ui-button ui-button--primary",
						onClick: i[11] ||= (e) => w(h).action(`/api/jobs/${w(v).detail.id}/debug/release`, { action: "finish" })
					}, "结束调试并收口")
				]),
				w(v).detail.comparison ? (t(), T("pre", In, p(typeof w(v).detail.comparison == "object" ? JSON.stringify(w(v).detail.comparison, null, 2) : w(v).detail.comparison), 1)) : o("", !0),
				w(v).detail.compareError ? (t(), T("p", Ln, p(w(v).detail.compareError), 1)) : o("", !0)
			])) : o("", !0),
			w(v).detail.diagnostics?.captured ? (t(), T("div", Rn, [
				i[22] ||= f("strong", null, "失败诊断", -1),
				w(v).detail.diagnostics.screenshot_url ? (t(), T("a", {
					key: 0,
					class: "ui-link",
					href: String(w(v).detail.diagnostics.screenshot_url),
					target: "_blank",
					rel: "noopener"
				}, "打开失败截图", 8, zn)) : o("", !0),
				f("details", Bn, [i[21] ||= f("summary", null, "完整诊断证据", -1), f("pre", null, p(typeof w(v).detail.diagnostics == "object" ? JSON.stringify(w(v).detail.diagnostics, null, 2) : w(v).detail.diagnostics), 1)])
			])) : o("", !0)
		])], 544)], 8, mn));
	}
});
// src/registration.ts
function Hn(e, t = {}) {
	let n = y(Vn, { deps: {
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
