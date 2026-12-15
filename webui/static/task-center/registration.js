import { C as e, F as t, L as n, M as r, S as i, U as a, _ as o, a as s, d as c, et as l, ft as u, g as d, h as f, ht as p, i as m, j as h, l as g, m as _, mt as v, n as y, nt as b, o as x, q as S, ut as C, v as w, w as T, x as E } from "./_plugin-vue_export-helper-BjR0h-zT.js";
import { C as D, I as O, S as k, T as A, a as j, b as M, c as N, g as P, k as F, n as I, r as L, s as R, t as z, v as B, x as V, y as H } from "./DiagnosticPanel-D-xyWLN8.js";
import { t as ee } from "./useNativeDialog-dX46RJjf.js";
import { t as U } from "./errorLabels-Bhdqzgv8.js";
import { n as W, t as G } from "./time-DOD6oyhP.js";
import { n as K, r as te } from "./client-B5R_MNgP.js";
import { t as ne } from "./toast-T1KNFB7d.js";
import { a as q, r as re } from "./taskIds-BlchWwUp.js";
// src/features/registration/RegistrationProgress.vue?vue&type=script&setup=true&lang.ts
var ie = { class: "registration-progress" }, J = {
	key: 1,
	class: "registration-stage-heading"
}, ae = { key: 0 }, oe = [
	"title",
	"aria-pressed",
	"onClick"
], se = { class: "registration-step-title" }, ce = {
	key: 0,
	class: "registration-step-mark",
	"aria-hidden": "true"
}, le = {
	key: 1,
	class: "registration-step-mark",
	"aria-hidden": "true"
}, ue = {
	key: 2,
	class: "registration-step-dot is-pulse",
	"aria-hidden": "true"
}, de = {
	key: 3,
	class: "registration-step-dot is-warning",
	"aria-hidden": "true"
}, fe = {
	key: 4,
	class: "registration-step-dot is-muted",
	"aria-hidden": "true"
}, pe = { class: "registration-step-name" }, me = { class: "registration-step-meta" }, he = { class: "registration-step-state" }, ge = { "data-registration-step-duration": "" }, _e = {
	key: 0,
	class: "registration-step-pause"
}, ve = {
	key: 1,
	class: "registration-step-dep"
}, ye = ["aria-label", "onClick"], be = ["data-tone"], xe = {
	class: "registration-stage-selected-info",
	"aria-live": "polite"
}, Se = { class: "registration-stage-selected-head" }, Ce = { class: "registration-stage-selected-state" }, we = { key: 0 }, Te = { key: 1 }, Ee = { class: "registration-batch-actions registration-stage-selected-actions" }, De = ["aria-label"], Oe = {
	key: 4,
	class: "registration-step-note"
}, ke = {
	key: 5,
	class: "registration-relations-details"
}, Ae = { class: "registration-relations-list" }, je = { class: "registration-relations-head" }, Me = { class: "registration-relations-state" }, Ne = { class: "registration-dialog-title" }, Pe = ["data-tone"], Fe = { class: "registration-dialog-body" }, Ie = {
	key: 0,
	class: "registration-dialog-pause"
}, Le = /* @__PURE__ */ e({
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
			return N(e.map((e, t) => ({
				...e,
				id: String(e.id || e.step_id || e.key || `step-${t + 1}`),
				label: e.label || e.name || e.id || e.step_id
			})));
		}), h = b(), y = b(), x = b(), S = _(() => {
			if (!a.inline) return;
			if (x.value) return m.value.find((e) => V(e) === x.value);
			if (!a.focusFailure) return;
			let e = String(P(a.job?.progress?.failure).step_id || "");
			return m.value.find((t) => V(t) === e) || m.value.find((e) => D(e) === "failed");
		});
		function T(e) {
			a.inline ? x.value = V(e) : s("log", V(e));
		}
		ee(y, () => !!h.value && a.active, () => a.active);
		let E = (e) => O(M(e)), A = _(() => {
			let e = m.value.length;
			return e <= 1 ? 1 : e === 2 ? 2 : e === 3 || e === 6 ? 3 : e === 4 || e === 7 || e === 8 ? 4 : 5;
		});
		function F(e) {
			let t = [];
			return e.depends_on?.length && t.push("前置：" + e.depends_on.map((e) => {
				let t = m.value.find((t) => t.id === e || V(t) === e);
				return t ? k(t) : e;
			}).join("、")), e.execution?.condition?.label && t.push("条件：" + e.execution.condition.label), e.execution?.parallel_group && t.push("并行：" + e.execution.parallel_group), t.join(" · ");
		}
		function H(e) {
			let t = y.value;
			if (!t || e.target !== t) return;
			let n = t.getBoundingClientRect();
			(e.clientX < n.left || e.clientX > n.right || e.clientY < n.top || e.clientY > n.bottom) && (h.value = void 0);
		}
		function U(e) {
			let t = P(e.debug_pause);
			return t.state === "paused" ? `调试暂停 · 等待结束调试${t.paused_at ? ` · 暂停于 ${W(t.paused_at)}` : " · 暂停时间未记录"}${t.hold_until ? ` · 保留至 ${W(t.hold_until)}` : ""}` : "";
		}
		function G(e) {
			let t = e.attempts || [], n = e.children || [], r = (e) => e.raw_stage_label || n.find((t) => t.id === e.raw_stage)?.label || e.raw_stage || "阶段", i = [...new Set(t.map(r))];
			return [
				`${k(e)} · ${R(e)}`,
				U(e),
				e.reason || e.message || "",
				`开始：${W(e.started_at)}`,
				`结束：${W(e.completed_at)}`,
				`耗时：${E(e)}`,
				i.length ? `已记录阶段：${i.join("、")}` : "",
				n.length ? `子步骤（${n.length}）` : "",
				...n.map((e) => `${k(e)} · ${R(e)} · ${E(e)}${e.reason || e.message ? `\n${e.reason || e.message}` : ""}`),
				t.length ? `阶段事件（${t.length} 条）` : "",
				...t.map((e, t) => `${t + 1}. ${r(e)} · ${B(e.display_status || e.state)}${e.created_at ? ` · ${W(e.created_at)}` : e.event_time_known === !1 ? " · 发生时间未记录" : ""}${e.message ? `\n${e.message}` : ""}`),
				a.inline ? "点击步骤查看阶段摘要" : "点击步骤查看对应日志"
			].filter(Boolean).join("\n");
		}
		return (r, a) => (t(), w("div", ie, [
			["ready", "stale"].includes(l.value?.diagnostic_state) ? (t(), d(z, {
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
			m.value.length ? (t(), w("div", J, [e.inline ? (t(), w("h3", ae, "执行阶段")) : o("", !0), a[6] ||= f("p", { class: "registration-step-note" }, "按首次记录排列，不代表固定执行顺序", -1)])) : o("", !0),
			m.value.length ? (t(), w("ul", {
				key: 2,
				class: u(["registration-steps", `is-count-${m.value.length === 1 ? "1" : m.value.length === 2 ? "2" : "many"}`]),
				style: v({ "--reg-step-cols": A.value }),
				"aria-label": "注册执行阶段，排列不代表固定顺序"
			}, [(t(!0), w(c, null, n(m.value, (r) => (t(), w("li", {
				key: C(V)(r),
				class: u([`is-${C(D)(r)}`, { "is-inspected": S.value === r }])
			}, [f("button", {
				type: "button",
				title: G(r),
				"aria-pressed": e.inline ? S.value === r : void 0,
				onClick: (e) => T(r)
			}, [
				f("strong", se, [C(D)(r) === "success" || C(D)(r) === "recovered" ? (t(), w("span", ce, "✓")) : [
					"failed",
					"request_unknown",
					"manual_reconcile",
					"password_confirmation_pending"
				].includes(C(D)(r)) ? (t(), w("span", le, "!")) : [
					"running",
					"active",
					"queued",
					"waiting",
					"awaiting_confirmation"
				].includes(C(D)(r)) ? (t(), w("span", ue)) : [
					"stopped",
					"interrupted",
					"debug_paused",
					"attention_required",
					"partial_success",
					"unconfirmed",
					"record_incomplete",
					"deferred"
				].includes(C(D)(r)) ? (t(), w("span", de)) : (t(), w("span", fe)), f("span", pe, p(C(k)(r)), 1)]),
				f("span", me, [f("small", he, p(C(R)(r)), 1), f("small", ge, "耗时 " + p(E(r)), 1)]),
				(t(!0), w(c, null, n(C(j)(r), (e) => (t(), w("small", {
					key: e,
					class: "registration-step-marker"
				}, p(e), 1))), 128)),
				U(r) ? (t(), w("small", _e, p(U(r)), 1)) : o("", !0),
				F(r) ? (t(), w("span", ve, p(F(r)), 1)) : o("", !0)
			], 8, oe), e.inline ? o("", !0) : (t(), w("button", {
				key: 0,
				type: "button",
				"aria-label": `查看${C(k)(r)}的关系与证据`,
				onClick: (e) => h.value = r
			}, "详情", 8, ye))], 2))), 128))], 6)) : o("", !0),
			S.value ? (t(), w("div", {
				key: 3,
				class: "registration-stage-selected",
				"data-tone": C(D)(S.value)
			}, [f("div", xe, [f("div", Se, [f("strong", null, p(C(k)(S.value)), 1), f("span", Ce, " · " + p(C(R)(S.value)), 1)]), S.value.reason || S.value.message ? (t(), w("p", we, p(S.value.reason || S.value.message), 1)) : e.focusFailure && C(V)(S.value) === C(P)(e.job.progress?.failure).step_id && C(P)(e.job.progress?.failure).message ? (t(), w("p", Te, p(C(P)(e.job.progress?.failure).message), 1)) : o("", !0)]), f("div", Ee, [f("button", {
				type: "button",
				class: "registration-stage-btn-detail",
				"aria-label": `查看${C(k)(S.value)}的关系与证据`,
				onClick: a[1] ||= (e) => h.value = S.value
			}, "阶段详情", 8, De), f("button", {
				type: "button",
				class: "registration-stage-btn-log",
				onClick: a[2] ||= (e) => s("log", C(V)(S.value))
			}, "阶段日志")])], 8, be)) : m.value.length ? o("", !0) : (t(), w("p", Oe, "暂无阶段记录，可查看任务日志。")),
			m.value.length ? (t(), w("details", ke, [a[7] ||= f("summary", null, "依赖与执行记录", -1), f("div", Ae, [(t(!0), w(c, null, n(m.value, (e) => (t(), w("div", {
				key: C(V)(e),
				class: "registration-relations-item"
			}, [f("div", je, [f("strong", null, p(C(k)(e)), 1), f("span", Me, p(C(R)(e)), 1)]), i(L, {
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
				onClick: H
			}, [f("header", null, [f("div", Ne, [f("h3", null, p(h.value ? C(k)(h.value) : "步骤详情"), 1), h.value ? (t(), w("span", {
				key: 0,
				class: "registration-dialog-pill",
				"data-tone": C(D)(h.value)
			}, p(C(R)(h.value)), 9, Pe)) : o("", !0)]), f("button", {
				type: "button",
				class: "ui-button registration-dialog-close",
				onClick: a[3] ||= (e) => h.value = void 0
			}, "关闭")]), f("div", Fe, [h.value && U(h.value) ? (t(), w("p", Ie, p(U(h.value)), 1)) : o("", !0), h.value ? (t(), d(I, {
				key: 1,
				step: h.value,
				siblings: m.value
			}, null, 8, ["step", "siblings"])) : o("", !0)])], 544)
		]));
	}
}), Re = [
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
var ze = (e, t, n) => {
	let r = (t ? Date.parse(A(t)) : n ?? NaN) - Date.parse(A(e));
	return Number.isFinite(r) && r >= 0 ? O(r) : "";
}, Be = (e) => e.toLocaleString("zh-CN"), Ve = (e) => P(P(e.progress).failure);
function He(e) {
	if (!e || !Number.isFinite(Date.parse(e))) return null;
	let { text: t, secondary: n } = G(e);
	return {
		label: n ? `${t.slice(5)} ${n}` : t,
		full: n ? `${t} ${n}` : t
	};
}
function Ue(e, t) {
	let n = F({
		...e,
		task_type: "registration"
	});
	if (n) return [n.label, n.secondary].filter(Boolean).join(" · ");
	if (t === "failed" || Y(e) === "partial_success") {
		let t = e.error_info ? U(P(e.error_info)) : "", n = A(Ve(e).label);
		return t && t !== "执行异常" ? t : n && Array.from(n).length <= 10 ? n : t || "执行异常";
	}
	return t === "running" || t === "queued" ? A(P(P(e.progress).current).label) : "";
}
function We(e) {
	if (e && typeof e == "object") return !0;
	if (typeof e != "string") return !1;
	let t = e.trim();
	return t.startsWith("{") && t.endsWith("}") || t.startsWith("[") && t.endsWith("]") || t.length > 140 || t.includes("\n");
}
function Ge(e) {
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
function Ke(e) {
	let t = e.status_counts || {}, n = Number(t.running || 0) + Number(t.stopping || 0), r = Number(t.pending || 0), i = e.created_at ? W(e.created_at).replace(/:\d{2}$/, "") : String(e.batch_id), a = Number(t.partial_success || 0);
	return `${i} · ${n || r ? `运行 ${n} / 等待 ${r}` : [
		`成功 ${t.success || 0}`,
		...a ? [`部分 ${a}`] : [],
		`失败 ${t.failed || 0}`
	].join(" / ")}`;
}
// src/features/registration/RegistrationBatchHeader.vue?vue&type=script&setup=true&lang.ts
var qe = { class: "registration-batch-header" }, Je = { class: "registration-batch-title" }, Ye = ["data-tone"], Xe = {
	key: 1,
	class: "registration-hint"
}, Ze = {
	key: 0,
	class: "registration-hint registration-batch-meta"
}, Qe = { key: 0 }, $e = { key: 1 }, et = {
	key: 0,
	class: "registration-batch-actions"
}, tt = ["value"], nt = ["value"], rt = ["disabled"], it = ["disabled"], at = ["disabled"], ot = /* @__PURE__ */ e({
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
		return (r, a) => (t(), w("header", qe, [f("div", null, [f("div", Je, [
			a[4] ||= f("h2", { id: "registration-batch-title" }, "任务批次进度", -1),
			e.batch ? (t(), w("span", {
				key: 0,
				class: "registration-state",
				"data-tone": e.batchStatus.tone
			}, p(e.batchStatus.label), 9, Ye)) : o("", !0),
			e.batch?.projection_delayed ? (t(), w("span", Xe, "进度同步中")) : o("", !0)
		]), e.batch ? (t(), w("p", Ze, [
			f("span", null, p(C(Be)(e.batch.total ?? e.counts.all)) + " 个任务", 1),
			e.batch.workers ? (t(), w("span", Qe, "并发 " + p(e.batch.workers), 1)) : o("", !0),
			e.batchDuration ? (t(), w("span", $e, "批次耗时 " + p(e.batchDuration), 1)) : o("", !0)
		])) : o("", !0)]), e.batchOptions.length ? (t(), w("div", et, [
			f("select", {
				value: e.batchId,
				"aria-label": "选择任务批次",
				onChange: a[0] ||= (e) => i("select", e.target.value)
			}, [(t(!0), w(c, null, n(e.batchOptions, (e) => (t(), w("option", {
				key: String(e.batch_id),
				value: String(e.batch_id)
			}, p(C(Ke)(e)), 9, nt))), 128))], 40, tt),
			e.actions.stopBatch ? (t(), w("button", {
				key: 0,
				type: "button",
				disabled: e.mutating,
				onClick: a[1] ||= (e) => i("batchAction", "stopBatch")
			}, "停止运行", 8, rt)) : o("", !0),
			e.actions.cancelBatch ? (t(), w("button", {
				key: 1,
				type: "button",
				disabled: e.mutating,
				onClick: a[2] ||= (e) => i("batchAction", "cancelBatch")
			}, "取消排队", 8, it)) : o("", !0),
			e.actions.retryBatch ? (t(), w("button", {
				key: 2,
				type: "button",
				disabled: e.mutating,
				onClick: a[3] ||= (e) => i("batchAction", "retryBatch")
			}, "重跑失败", 8, at)) : o("", !0)
		])) : o("", !0)]));
	}
}), st = {
	class: "registration-batch-meter",
	"aria-hidden": "true"
}, ct = ["data-tone"], lt = {
	class: "registration-batch-filters",
	role: "group",
	"aria-label": "按批次任务状态筛选"
}, ut = [
	"data-batch-filter",
	"aria-pressed",
	"onClick"
], dt = ["data-tone"], ft = /* @__PURE__ */ e({
	__name: "RegistrationBatchStats",
	props: {
		displayedFilters: {},
		counts: {},
		filter: {}
	},
	emits: ["filter"],
	setup(e, { emit: r }) {
		let i = r;
		return (r, a) => (t(), w(c, null, [f("div", st, [(t(!0), w(c, null, n(e.displayedFilters.slice(1), (n) => (t(), w("span", {
			key: n.key,
			"data-tone": n.key,
			style: v({ flexGrow: e.counts[n.key] })
		}, null, 12, ct))), 128))]), f("div", lt, [(t(!0), w(c, null, n(e.displayedFilters, (n) => (t(), w("button", {
			key: n.key,
			type: "button",
			"data-batch-filter": n.key,
			"aria-pressed": e.filter === n.key,
			onClick: (e) => i("filter", n.key)
		}, [n.key === "all" ? o("", !0) : (t(), w("span", {
			key: 0,
			class: "registration-status-dot",
			"data-tone": n.key,
			"aria-hidden": "true"
		}, null, 8, dt)), E(p(n.label) + " " + p(C(Be)(e.counts[n.key])), 1)], 8, ut))), 128))])], 64));
	}
});
// src/features/registration/useRegistrationBatchPanel.ts
function pt(e) {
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
	}), c = _(() => Re.filter((e) => e.key !== "other" || s.value.other || t.value === "other")), l = _(() => t.value === "all" ? i.value : i.value.filter((e) => X(e) === t.value)), u = _(() => l.value.find((e) => String(e.id) === n.value)), d = b(), f = b(""), p, m = _(() => {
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
	}), g = _(() => ze(e.batch?.started_at, e.batch?.completed_at)), v = _(() => {
		let t = Date.now();
		return l.value.map((n) => {
			let r = X(n), i = r === "running";
			return {
				job: n,
				tone: r,
				result: Ue(n, r),
				identity: [
					`#${n.id}`,
					n.email_source && e.sourceLabel(n.email_source),
					n.registration_driver && e.driverLabel(n.registration_driver),
					typeof n.retry_count == "number" && `人工重试 ${n.retry_count} 次`
				].filter(Boolean).join(" · "),
				elapsed: ze(n.started_at, n.completed_at, i ? t : void 0),
				started: He(n.started_at),
				completed: He(n.completed_at)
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
			if (!r.ok || !r.job || String(r.job.id) !== String(t.id) || !Array.isArray(P(r.job.progress).main_steps)) throw Error("阶段详情读取失败，请重试");
			if (w(t) && w(t) !== w(r.job)) throw Error("当前执行已更新，请刷新批次后重试");
			d.value = r.job;
		} catch (e) {
			!n.signal.aborted && !K(e) && (f.value = e instanceof Error ? e.message : "阶段详情读取失败，请重试");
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
var mt = ["aria-busy"], ht = {
	key: 0,
	class: "registration-batch-notice",
	role: "alert"
}, gt = {
	key: 1,
	class: "registration-batch-notice"
}, _t = ["data-tone"], vt = { class: "registration-batch-row" }, yt = { class: "registration-batch-identity" }, bt = { class: "registration-batch-result" }, xt = ["data-tone"], St = { key: 0 }, Ct = {
	key: 0,
	class: "registration-batch-timing"
}, wt = { key: 0 }, Tt = { class: "registration-batch-dates" }, Et = { key: 0 }, Dt = ["datetime", "title"], Ot = { key: 1 }, kt = ["datetime", "title"], At = { class: "registration-batch-actions registration-batch-row-actions" }, jt = [
	"aria-label",
	"aria-expanded",
	"aria-controls",
	"onClick"
], Mt = ["aria-label", "onClick"], Nt = ["disabled", "onClick"], Pt = [
	"id",
	"hidden",
	"data-progress-state"
], Ft = {
	key: 0,
	class: "registration-step-note",
	role: "alert"
}, It = ["onClick"], Lt = {
	key: 1,
	class: "registration-step-note",
	role: "status"
}, Rt = { key: 0 }, zt = { class: "registration-diagnostic-code" }, Bt = { key: 1 }, Vt = { class: "registration-attempt-head" }, Ht = {
	key: 0,
	class: "registration-diagnostic-code"
}, Ut = { key: 1 }, Wt = { class: "registration-attempt-head" }, Gt = {
	key: 0,
	class: "registration-diagnostic-code"
}, Kt = { key: 1 }, qt = {
	key: 0,
	class: "registration-batch-notice"
}, Jt = {
	class: "registration-batch-footer registration-hint",
	"aria-live": "polite"
}, Yt = /* @__PURE__ */ e({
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
		let a = e, s = r, { filter: l, expandedId: u, focusFailure: d, rows: m, batchOptions: h, counts: g, displayedFilters: _, displayedRows: v, progressJob: y, progressError: b, batchStatus: x, batchDuration: S, rowSummaries: T, rowStatus: D, setFilter: O, toggleDetails: k, loadProgress: j } = pt(a);
		return (r, a) => (t(), w("section", {
			class: "registration-batch",
			"aria-labelledby": "registration-batch-title",
			"aria-busy": e.loading
		}, [
			i(ot, {
				batch: e.batch,
				"batch-id": e.batchId,
				"batch-options": C(h),
				"batch-status": C(x),
				"batch-duration": C(S),
				counts: C(g),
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
			e.error ? (t(), w("div", ht, [E(p(e.error) + " ", 1), f("button", {
				type: "button",
				onClick: a[2] ||= (e) => s("refresh")
			}, "刷新批次")])) : !e.batch || !C(m).length ? (t(), w("p", gt, p(e.loading ? "正在读取任务批次…" : "暂无注册任务批次"), 1)) : o("", !0),
			e.batch && C(g).all ? (t(), w(c, { key: 2 }, [
				i(ft, {
					"displayed-filters": C(_),
					counts: C(g),
					filter: C(l),
					onFilter: C(O)
				}, null, 8, [
					"displayed-filters",
					"counts",
					"filter",
					"onFilter"
				]),
				(t(!0), w(c, null, n(C(T), ({ job: r, tone: l, result: m, identity: h, elapsed: g, started: _, completed: v }) => (t(), w("article", {
					key: String(r.id),
					class: "registration-batch-card",
					"data-tone": l
				}, [f("div", vt, [
					f("div", yt, [f("strong", null, p(r.email || ([
						"pending",
						"queued",
						"waiting"
					].includes(C(Y)(r)) ? "等待执行…" : "准备邮箱中…")), 1), f("small", null, p(h), 1)]),
					f("div", bt, [f("span", {
						class: "registration-state",
						"data-tone": l
					}, p(C(D)(r)), 9, xt), m ? (t(), w("small", St, p(m), 1)) : o("", !0)]),
					g || _ || v ? (t(), w("div", Ct, [g ? (t(), w("strong", wt, "运行耗时 " + p(g), 1)) : o("", !0), f("div", Tt, [_ ? (t(), w("small", Et, [a[4] ||= E("开始 ", -1), f("time", {
						datetime: r.started_at || void 0,
						title: _.full
					}, p(_.label), 9, Dt)])) : o("", !0), v ? (t(), w("small", Ot, [a[5] ||= E("结束 ", -1), f("time", {
						datetime: r.completed_at || void 0,
						title: v.full
					}, p(v.label), 9, kt)])) : o("", !0)])])) : o("", !0),
					f("div", At, [
						f("button", {
							type: "button",
							"aria-label": `查看阶段 · ${r.email || `任务 #${r.id}`}`,
							"aria-expanded": C(u) === String(r.id),
							"aria-controls": `registration-stages-${r.id}`,
							onClick: (e) => C(k)(r)
						}, "阶段", 8, jt),
						f("button", {
							type: "button",
							"aria-label": `查看日志 · ${r.email || `任务 #${r.id}`}`,
							onClick: (e) => s("log", r.id)
						}, "日志", 8, Mt),
						r.retryable ? (t(), w("button", {
							key: 0,
							type: "button",
							disabled: e.mutating,
							onClick: (e) => s("retry", r)
						}, p(r.retry_label || "重试"), 9, Nt)) : o("", !0)
					])
				]), f("div", {
					id: `registration-stages-${r.id}`,
					class: "registration-batch-evidence",
					hidden: C(u) !== String(r.id),
					"data-progress-state": C(u) === String(r.id) ? C(b) ? "error" : C(y) ? "ready" : "loading" : void 0
				}, [C(u) === String(r.id) ? (t(), w(c, { key: 0 }, [C(b) ? (t(), w("p", Ft, [E(p(C(b)) + " ", 1), f("button", {
					type: "button",
					onClick: (e) => C(j)(r)
				}, "重试读取", 8, It)])) : C(y) ? o("", !0) : (t(), w("p", Lt, "正在读取阶段详情…")), C(y) ? (t(), w(c, { key: 2 }, [
					i(Le, {
						job: C(y),
						active: e.active,
						inline: "",
						"focus-failure": C(d),
						onLog: (e) => s("log", r.id, e),
						onChild: a[3] ||= (e, t) => s("child", e, t)
					}, null, 8, [
						"job",
						"active",
						"focus-failure",
						"onLog"
					]),
					C(y).error_message ? (t(), w("details", Rt, [a[6] ||= f("summary", null, "原始错误摘要", -1), f("pre", zt, p(C(Ge)(C(y).error_message)), 1)])) : o("", !0),
					C(H)(C(y).attempts).length || C(H)(C(y).route_attempts).length ? (t(), w("details", Bt, [
						a[7] ||= f("summary", null, "尝试与线路记录", -1),
						(t(!0), w(c, null, n(C(H)(C(y).attempts), (n) => (t(), w("div", {
							key: C(A)(n.id || n.attempt_id),
							class: "registration-attempt-item"
						}, [f("span", Vt, p(e.statusLabel(n.status)), 1), C(We)(n.error_message) ? (t(), w("pre", Ht, p(C(Ge)(n.error_message)), 1)) : (t(), w("p", Ut, p(n.error_message || "已记录"), 1))]))), 128)),
						(t(!0), w(c, null, n(C(H)(C(y).route_attempts), (n) => (t(), w("div", {
							key: C(A)(n.route_attempt_no),
							class: "registration-attempt-item"
						}, [f("span", Wt, "线路尝试 " + p(n.route_attempt_no || 1), 1), C(We)(n.retry_reason) ? (t(), w("pre", Gt, p(C(Ge)(n.retry_reason)), 1)) : (t(), w("p", Kt, p(n.retry_reason || e.statusLabel(n.status)), 1))]))), 128))
					])) : o("", !0)
				], 64)) : o("", !0)], 64)) : o("", !0)], 8, Pt)], 8, _t))), 128)),
				C(v).length ? o("", !0) : (t(), w("p", qt, "没有符合条件的任务")),
				f("p", Jt, "显示 " + p(C(Be)(C(v).length)) + " 条任务", 1)
			], 64)) : o("", !0)
		], 8, mt));
	}
}), Z = (e, t = {}) => te(e, t, re), Xt = (e) => ({
	method: "POST",
	headers: { "Content-Type": "application/json" },
	body: JSON.stringify(e ?? {})
});
function Zt() {
	return {
		metadata: (e) => Z("/api/email-sources", { signal: e }),
		summary: (e) => Z("/api/summary", { signal: e }),
		jobs: (e, t) => Z(`/api/jobs?${new URLSearchParams(Object.entries(e).map(([e, t]) => [e, String(t)]))}`, { signal: t }),
		progress: (e, t) => Z(`/api/jobs/${encodeURIComponent(String(e))}/progress`, { signal: t }),
		create: (e, t) => Z("/api/jobs", {
			...Xt(e),
			signal: t
		}),
		action: (e, t = {}, n) => Z(e, {
			...Xt(t),
			signal: n
		}),
		log: (e, t) => Z(`/api/jobs/${encodeURIComponent(String(e))}/log`, { signal: t }),
		debug: (e, t) => Z(`/api/jobs/${encodeURIComponent(String(e))}/debug?limit=300`, { signal: t }),
		diagnostics: (e, t) => Z(`/api/jobs/${encodeURIComponent(String(e))}/diagnostics?limit=100`, { signal: t }),
		compare: (e, t) => Z(`/api/jobs/${encodeURIComponent(String(e))}/debug/compare`, { signal: t })
	};
}
// src/features/registration/registrationState.ts
var Qt = [
	"pending",
	"queued",
	"waiting"
], $t = ["running", "stopping"], en = [...Qt, ...$t], tn = [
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
], nn = [
	"failed",
	"partial_success",
	"interrupted",
	"request_unknown",
	"manual_reconcile",
	"attention_required"
], rn = () => ({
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
}), Q = (e) => e instanceof Error ? e.message : "请求失败", $ = (e) => e == null ? "" : String(e).trim(), an = () => ({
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
function on(e, t, n) {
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
function sn({ api: e, state: t, active: n, mutations: r }) {
	let i = 0, a = 0, o = "", s, c = () => JSON.stringify({
		batchId: t.batchId,
		...t.query
	});
	function l() {
		i++, s?.controller.abort(), s = void 0, t.loading = !1;
	}
	function u() {
		if (!n.value || r.hold > 0) return !1;
		let e = t.batch;
		return !e || String(e.batch_id) !== t.batchId || e.projection_delayed || r.refreshPending ? !0 : en.some((t) => Number(e.status_counts?.[t] || 0) > 0) || e.items.some((e) => en.includes(String(e.status || "")));
	}
	function d(e) {
		for (let n of Object.keys(rn())) {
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
	function f(l = {}, f = !1) {
		if (d(l), !n.value || l.automatic && !u()) return Promise.resolve();
		let p = c();
		if ((l.automatic || l.coalesce) && s?.signature === p) return s.promise;
		s?.controller.abort();
		let m = ++i, h = new AbortController();
		l.automatic || a++;
		let g = a;
		t.loading = !l.automatic && !f || o !== p, !l.automatic && !f && (t.error = "");
		let _ = () => n.value && m === i, v = (async () => {
			try {
				for (let n = 0; n < 2; n++) {
					let i = await on(e, {
						listQuery: { ...t.query },
						batchId: t.batchId,
						refreshGeneration: g
					}, h.signal);
					if (!_()) return;
					Object.prototype.hasOwnProperty.call(i, "status_counts") && (t.statusCounts = i.status_counts || {}), t.batches = i.progress_batches || [];
					let a = i.progress_batch || null;
					if (!a && t.batchId) {
						let e = $(t.batches[0]?.batch_id);
						if (e !== t.batchId && (t.batchId = e, t.batch = null, e && !n)) continue;
					}
					!t.batchId && a?.batch_id && (t.batchId = $(a.batch_id)), t.batch = a, t.batchRefreshGeneration = g, t.error = "", r.refreshPending = !1, o = c();
					return;
				}
			} catch (e) {
				_() && !K(e) && (t.error = Q(e));
			} finally {
				m === i && (t.loading = !1, s = void 0);
			}
		})();
		return s = {
			signature: p,
			promise: v,
			controller: h
		}, v;
	}
	function p(e) {
		return f({ progress_batch_id: $(e) });
	}
	function m(t, n) {
		return e.progress(q(t), n);
	}
	return {
		invalidateJobs: l,
		load: f,
		setBatch: p,
		readBatchProgress: m
	};
}
// src/features/registration/useRegistrationDetail.ts
function cn({ api: e, deps: t, state: n, docVisible: r, isDisposed: i }) {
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
			m() && (n.detail.loading = !1, tn.includes(String(n.detail.job?.status || "")) || (o = window.setTimeout(() => void p(), 2e3)));
		}
	}
	function m(e, r) {
		let i = q(e), a = n.batch?.items?.find((e) => String(e.id) === String(i));
		a?.operation_task_id && t.openTask ? t.openTask(a.operation_task_id, a.operation_run_id || null, r || null) : (f(), s = !1, n.detail = {
			...an(),
			id: i
		}, p(!1, !0));
	}
	function h() {
		f(), s = !1, n.detail = an();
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
var ln = (e) => encodeURIComponent(String(q(e)));
function un({ api: e, deps: t, state: n, registrationUnavailable: r, mutations: i, notify: a, invalidatePageReads: o, load: s, closeDetail: c, refreshDetail: l }) {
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
				return p(a), i.refreshPending = !0, f(a), /\/delete(?:-bulk)?$/.test(t) && n.detail.id !== null && (Array.isArray(a.deleted) ? a.deleted : a.deleted === !0 ? [t.split("/").at(-2)] : []).some((e) => String(e) === String(n.detail.id)) && c(), s(), n.detail.id !== null && l(), a;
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
				let n = await e.create({ ...t });
				return p(n), f(n, `已提交 ${n.submitted || 0} 个任务`), s(), n;
			} catch (e) {
				throw a(Q(e), { tone: "error" }), e;
			} finally {
				n.creating = !1, u = void 0;
			}
		})(), u);
	}
	function g(e) {
		let t = n.batch?.items || [], r = (e) => String(e.display_status || e.status || "");
		return e === "stopBatch" ? t.filter((e) => $t.includes(r(e))) : e === "cancelBatch" ? t.filter((e) => Qt.includes(r(e))) : t.filter((e) => {
			let t = String(e.status || "");
			return t === "cancelled" || t === "stopped" ? !1 : nn.includes(r(e)) && e.retryable;
		});
	}
	let v = _(() => ({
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
		}, u = e === "retry" && r?.retry_action === "codex" ? "仅补跑 Codex 授权" : e === "retry" && r?.retry_action === "twofa" ? "重新登录检查并补齐 Authenticator 2FA" : e === "retry" && r?.retry_action === "registration_resume" ? "使用已保存账号密码继续邮箱验证" : "有原邮箱则复用，没有原邮箱则重新领取；已创建账号的任务按缺失步骤补跑，不能重试的由后端校验", d = e === "retry" || e === "retryBulk" || e === "retryBatch" ? `\n${u}。原任务记录和日志会保留。` : e === "stop" || e === "stopBatch" ? "\n任务会在当前步骤检查点退出。" : e === "cancelAll" || e === "cancelBatch" ? "\n运行中的任务不受影响。" : "", f = encodeURIComponent(n.batchId), p = r ? ln(r.id) : "";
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
var dn = 1e4;
function fn(e) {
	let t = e.api || Zt(), n = b(!!e.visible), r = b(!document.hidden), i = !1, a = _(() => n.value && r.value && !i), o = l({
		batch: null,
		batches: [],
		meta: null,
		summary: null,
		loading: !1,
		error: "",
		query: rn(),
		batchId: "",
		batchRefreshGeneration: 0,
		statusCounts: {},
		creating: !1,
		pendingActions: {},
		detail: an(),
		metaError: ""
	}), s = _(() => {
		let e = o.meta?.capabilities?.features?.register;
		return o.metaError ? o.metaError : o.meta ? e?.enabled === !0 ? "" : String(e?.reason || "注册资格未确认，请刷新后重试") : o.metaError || "注册资格未确认，请刷新后重试";
	}), c = (t, n) => ne(t, n, e.notify), u = 0, d = 0, f, p, m, g, v = 0, y = !0, x = {
		hold: 0,
		refreshPending: !1
	}, { invalidateJobs: S, load: C, setBatch: w, readBatchProgress: E } = sn({
		api: t,
		state: o,
		active: a,
		mutations: x
	}), { invalidateDetail: D, refreshDetail: O, openLog: k, closeDetail: A, compare: j } = cn({
		api: t,
		deps: e,
		state: o,
		docVisible: r,
		isDisposed: () => i
	}), { create: M, action: N, executeAction: P, batchActions: F } = un({
		api: t,
		deps: e,
		state: o,
		registrationUnavailable: s,
		mutations: x,
		notify: c,
		invalidatePageReads: I,
		load: C,
		closeDetail: A,
		refreshDetail: O
	});
	function I() {
		S(), u++, m?.controller.abort(), m = void 0, d++, g?.controller.abort(), g = void 0;
	}
	function L() {
		window.clearInterval(f), window.clearInterval(p), f = p = void 0;
	}
	function R(e) {
		o.summary = e;
	}
	function z(e) {
		o.summary = {
			...o.summary || {},
			email_supply: e || {}
		};
	}
	function B() {
		if (!a.value) return Promise.resolve();
		m?.controller.abort();
		let e = ++u, n = new AbortController(), r = (async () => {
			try {
				let r = await t.summary(n.signal);
				e === u && a.value && R(r);
			} catch (t) {
				e === u && a.value && !K(t) && z({
					status: "error",
					reason: "本地库存读取失败，请稍后重试"
				});
			} finally {
				e === u && (m = void 0);
			}
		})();
		return m = {
			version: e,
			promise: r,
			controller: n
		}, r;
	}
	function V(e = !1) {
		if (g) return g.promise;
		if (e && (y = !0), !a.value || !y && o.meta && Date.now() - v < dn) return Promise.resolve();
		let n = ++d, r = new AbortController(), i = (async () => {
			try {
				let e = await t.metadata(r.signal);
				if (n !== d || !a.value) return;
				o.meta = {
					...e,
					sources: Array.isArray(e.sources) ? e.sources : []
				}, o.metaError = "", v = Date.now(), y = !1;
			} catch (e) {
				if (n === d && a.value && !K(e)) {
					let t = Q(e);
					o.metaError = /[\u3400-\u9fff]/.test(t) ? t : `邮箱来源读取失败，请稍后重试${t ? `（${t}）` : ""}`;
				}
			} finally {
				n === d && (g = void 0);
			}
		})();
		return g = {
			version: n,
			promise: i,
			controller: r
		}, i;
	}
	function H(e = !1) {
		L(), a.value && (V(e), C({ coalesce: !0 }, !0), B(), f = window.setInterval(() => {
			C({ automatic: !0 });
		}, 5e3), p = window.setInterval(() => {
			m || B(), V(!0);
		}, 1e4));
	}
	function ee(e) {
		n.value !== e && (n.value = e, e ? H(!0) : (L(), I()));
	}
	function U() {
		r.value = !document.hidden, r.value ? (H(!0), o.detail.id !== null && O()) : (L(), I(), D());
	}
	function W() {
		i = !0, L(), I(), D(), document.removeEventListener("visibilitychange", U);
	}
	return document.addEventListener("visibilitychange", U), T() && h(W), {
		state: o,
		active: a,
		registrationUnavailable: s,
		ensureMeta: V,
		load: C,
		loadSummary: B,
		renderEmailSupply: z,
		applySummary: R,
		setVisible: ee,
		setBatch: w,
		create: M,
		action: N,
		executeAction: P,
		compare: j,
		openLog: k,
		closeDetail: A,
		notify: c,
		batchActions: F,
		readBatchProgress: E,
		dispose: W
	};
}
// src/features/registration/RegistrationPage.vue?vue&type=script&setup=true&lang.ts
var pn = {
	class: "registration-vue-page",
	"data-view": "launch"
}, mn = { class: "registration-launch" }, hn = {
	class: "registration-summary",
	"aria-label": "注册与本地邮箱概览"
}, gn = {
	class: "registration-launch-panel",
	"aria-labelledby": "registration-launch-title"
}, _n = { class: "registration-launcher" }, vn = ["disabled", "aria-describedby"], yn = ["value"], bn = { class: "registration-debug" }, xn = ["disabled", "title"], Sn = { class: "registration-hint registration-hint-bar" }, Cn = {
	id: "registrationEmailSupplyHint",
	class: "registration-supply-note"
}, wn = { class: "registration-dialog-title" }, Tn = { id: "registration-log-title" }, En = ["title"], Dn = { class: "registration-dialog-body" }, On = {
	key: 0,
	class: "registration-dialog-status"
}, kn = {
	key: 1,
	class: "registration-dialog-error",
	role: "alert"
}, An = { class: "registration-dialog-log" }, jn = {
	key: 3,
	class: "registration-dialog-section"
}, Mn = { class: "registration-dialog-actions" }, Nn = ["disabled"], Pn = ["href"], Fn = { key: 0 }, In = {
	key: 1,
	class: "registration-dialog-error",
	role: "alert"
}, Ln = {
	key: 4,
	class: "registration-dialog-section"
}, Rn = ["href"], zn = { class: "registration-dialog-details" }, Bn = /* @__PURE__ */ e({
	__name: "RegistrationPage",
	props: { deps: {} },
	setup(e, { expose: l }) {
		let h = e, v = fn(h.deps), { state: y } = v, T = b();
		ee(T, () => y.detail.id !== null, () => v.active.value);
		let D = b(1), O = b(3), k = b(""), A = b(!1), j = _(() => y.statusCounts.active ?? [
			"pending",
			"running",
			"stopping"
		].reduce((e, t) => e + Number((Object.keys(y.statusCounts).length ? y.statusCounts : y.batch?.status_counts || {})[t] || 0), 0)), M = _(() => !!y.meta?.manual_mode), N = b(!1), P = _(() => new Map((y.meta?.sources || []).map((e) => [String(e.value), e.label || String(e.value)]))), F = _(() => M.value ? [{
			value: "manual",
			label: "手动配置邮箱"
		}] : y.meta?.sources?.filter((e) => e.enabled === !0) || []), I = _(() => y.metaError || y.meta && (v.registrationUnavailable.value || (F.value.length ? "" : "没有可用的邮箱来源。请先导入本地邮箱，再重新选择。")) || ""), L = _(() => I.value || y.metaError || (y.meta ? M.value ? "使用手动配置的邮箱来源。" : k.value ? "" : "请选择本批使用的邮箱来源。" : "正在读取邮箱来源…")), R = _(() => y.summary?.email_supply || {}), B = (e) => {
			let t = R.value[e];
			return Number.isInteger(t) && Number(t) >= 0 ? t : R.value.status === "error" ? "读取失败" : "未知";
		}, V = _(() => `仅统计本地库存；用完后请手动导入；邮箱由 Email Butler 等邮箱服务准备${R.value.reason ? `；${R.value.reason}` : ""}`), H = _(() => [
			{
				label: "已注册",
				value: y.summary?.accounts ?? "—"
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
		]), U = (e) => y.meta?.registration_drivers?.find((t) => String(t.value) === String(e))?.label || {
			protocol: "本地优化 Protocol（历史）",
			protocol_oss: "开源 Protocol（历史）",
			protocol_oss_2: "开源protocol-2",
			sentinel_rs: "Rust sentinel-rs",
			roxy: "本地 Roxy",
			roxy_oss: "开源 Roxy（历史）"
		}[String(e || "")] || String(e || "未知"), W = (e) => P.value.get(String(e)) || String(e || "-"), G = (e) => ({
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
		let te = async (e) => h.deps.confirm ? await h.deps.confirm(e) : window.confirm(e);
		function ne(e) {
			v.setVisible(e);
		}
		function q(e) {}
		function re(e) {
			let t = T.value;
			if (!t || e.target !== t) return;
			let n = t.getBoundingClientRect();
			(e.clientX < n.left || e.clientX > n.right || e.clientY < n.top || e.clientY > n.bottom) && v.closeDetail();
		}
		async function ie() {
			if (y.creating || N.value) return;
			if (I.value) {
				v.notify(I.value);
				return;
			}
			let e = Number(D.value), t = Number(O.value);
			if (!Number.isSafeInteger(e) || e < 1) {
				v.notify("注册数量必须为有效的正整数");
				return;
			}
			if (!Number.isSafeInteger(t) || t < 1) {
				v.notify("并发线程数必须为有效的正整数");
				return;
			}
			if (!F.value.some((e) => e.value === k.value)) {
				v.notify("请选择本次注册使用的邮箱来源");
				return;
			}
			let n = {
				count: e,
				workers: t,
				email_source: k.value,
				debug_enabled: A.value
			};
			N.value = !0;
			try {
				if (j.value > 0 && !await te(`当前任务表里已有 ${j.value} 个任务在跑或排队，这次会再加 ${e} 个，确定继续？`)) return;
				let t = await v.create(n);
				Number.isSafeInteger(t?.workers) && t.workers > 0 && (O.value = t.workers);
			} catch {} finally {
				N.value = !1;
			}
		}
		async function J(e, t) {
			try {
				await v.executeAction(e, t, [], A.value);
			} catch {}
		}
		function ae(e) {
			v.setBatch(e);
		}
		async function oe() {
			if (y.detail.id != null) try {
				await v.compare(y.detail.id);
			} catch {}
		}
		return l({
			create: v.create,
			runAction: v.executeAction,
			setBatch: v.setBatch,
			loadSources: () => v.ensureMeta(!0),
			load: v.load,
			ensureMeta: v.ensureMeta,
			setVisible: ne,
			setView: q,
			loadSummary: v.loadSummary,
			renderEmailSupply: v.renderEmailSupply,
			applySummary: v.applySummary,
			action: v.action,
			openLog: v.openLog,
			closeDetail: v.closeDetail
		}), a([M, F], () => {
			M.value ? k.value = "manual" : F.value.some((e) => e.value === k.value) || (k.value = "");
		}, { immediate: !0 }), r(() => {
			v.ensureMeta();
		}), (r, a) => (t(), w("div", pn, [f("section", mn, [
			f("dl", hn, [(t(!0), w(c, null, n(H.value, (e) => (t(), w("div", { key: e.label }, [f("dt", null, p(e.label), 1), f("dd", null, p(typeof e.value == "number" ? e.value.toLocaleString("zh-CN") : e.value), 1)]))), 128))]),
			f("section", gn, [a[19] ||= f("h2", { id: "registration-launch-title" }, "新建注册批次", -1), f("form", {
				novalidate: "",
				onSubmit: g(ie, ["prevent"])
			}, [f("div", _n, [
				f("label", null, [a[15] ||= E("邮箱来源 ", -1), S(f("select", {
					"onUpdate:modelValue": a[0] ||= (e) => k.value = e,
					disabled: !C(y).meta || M.value || !F.value.length,
					"aria-describedby": L.value ? "registration-launch-hint registrationEmailSupplyHint" : "registrationEmailSupplyHint"
				}, [a[14] ||= f("option", { value: "" }, "请选择本次邮箱来源", -1), (t(!0), w(c, null, n(F.value, (e) => (t(), w("option", {
					key: String(e.value),
					value: String(e.value)
				}, p(e.label || e.value), 9, yn))), 128))], 8, vn), [[s, k.value]])]),
				f("label", null, [a[16] ||= E("注册数量", -1), S(f("input", {
					"onUpdate:modelValue": a[1] ||= (e) => D.value = e,
					min: "1",
					type: "number",
					inputmode: "numeric"
				}, null, 512), [[
					x,
					D.value,
					void 0,
					{ number: !0 }
				]])]),
				f("label", null, [a[17] ||= E("并发线程", -1), S(f("input", {
					"onUpdate:modelValue": a[2] ||= (e) => O.value = e,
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
				f("label", bn, [S(f("input", {
					"onUpdate:modelValue": a[3] ||= (e) => A.value = e,
					type: "checkbox"
				}, null, 512), [[m, A.value]]), a[18] ||= E(" 调试模式", -1)]),
				f("button", {
					type: "submit",
					class: "registration-start",
					disabled: C(y).creating || N.value || !k.value || !!I.value,
					title: I.value || void 0
				}, p(C(y).creating ? "提交中…" : "开始注册"), 9, xn)
			]), f("p", Sn, [
				L.value ? (t(), w("span", {
					key: 0,
					id: "registration-launch-hint",
					class: u(["registration-hint-badge", { "registration-warning": I.value }]),
					role: "status"
				}, p(L.value), 3)) : o("", !0),
				C(y).metaError ? (t(), w("button", {
					key: 1,
					type: "button",
					class: "ui-link",
					"data-registration-source-retry": "",
					onClick: a[4] ||= (e) => C(v).ensureMeta(!0)
				}, "重试")) : o("", !0),
				f("span", Cn, p(V.value), 1)
			])], 32)]),
			i(Yt, {
				batch: C(y).batch,
				batches: C(y).batches,
				"batch-id": C(y).batchId,
				"refresh-generation": C(y).batchRefreshGeneration,
				active: C(v).active.value,
				loading: C(y).loading,
				error: C(y).error,
				actions: C(v).batchActions.value,
				mutating: Object.keys(C(y).pendingActions).length > 0,
				"status-label": G,
				"source-label": W,
				"driver-label": U,
				"read-progress": C(v).readBatchProgress,
				onSelect: ae,
				onRefresh: a[5] ||= (e) => C(v).load(),
				onBatchAction: a[6] ||= (e) => J(e),
				onRetry: a[7] ||= (e) => J("retry", e),
				onLog: C(v).openLog,
				onChild: a[8] ||= (t, n) => e.deps.openTask?.(t, n)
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
			])
		]), f("dialog", {
			ref_key: "logDialog",
			ref: T,
			class: "registration-dialog registration-log-dialog",
			"aria-labelledby": "registration-log-title",
			onCancel: a[12] ||= g((...e) => C(v).closeDetail && C(v).closeDetail(...e), ["prevent"]),
			onClose: a[13] ||= (...e) => C(v).closeDetail && C(v).closeDetail(...e),
			onClick: re
		}, [f("header", null, [f("div", wn, [f("h2", Tn, "任务 #" + p(C(y).detail.id) + " 日志", 1), C(y).detail.job ? (t(), w(c, { key: 0 }, [C(y).detail.job.email ? (t(), w("span", {
			key: 0,
			class: "registration-dialog-email",
			title: String(C(y).detail.job.email)
		}, p(C(y).detail.job.email), 9, En)) : o("", !0), f("span", { class: u(["ui-badge registration-status-badge", `ui-badge--${K(C(y).detail.job)}`]) }, p(G(C(y).detail.job.debug_state === "paused" ? "debug_paused" : C(y).detail.job.display_status || C(y).detail.job.status)), 3)], 64)) : o("", !0)]), f("button", {
			type: "button",
			class: "ui-button registration-dialog-close",
			onClick: a[9] ||= (...e) => C(v).closeDetail && C(v).closeDetail(...e)
		}, "关闭")]), f("div", Dn, [
			C(y).detail.loading ? (t(), w("p", On, "加载中…")) : o("", !0),
			C(y).detail.error ? (t(), w("p", kn, p(C(y).detail.error), 1)) : o("", !0),
			["ready", "stale"].includes(C(y).detail.job?.diagnostic_state) ? (t(), d(z, {
				key: 2,
				diagnostic: C(y).detail.job.diagnostic,
				state: C(y).detail.job.diagnostic_state,
				revision: C(y).detail.job.diagnostic_revision,
				raw: C(y).detail.job.error_message,
				onChild: a[10] ||= (t, n) => e.deps.openTask?.(t, n)
			}, null, 8, [
				"diagnostic",
				"state",
				"revision",
				"raw"
			])) : o("", !0),
			f("pre", An, p(C(y).detail.log || "（暂无日志）"), 1),
			C(y).detail.debug?.enabled ? (t(), w("div", jn, [
				a[20] ||= f("strong", null, "网络调试", -1),
				f("div", Mn, [
					f("button", {
						type: "button",
						class: "ui-button",
						disabled: C(y).detail.comparing,
						onClick: oe
					}, "与同批成功任务对比", 8, Nn),
					f("a", {
						class: "ui-link",
						href: `/api/jobs/${C(y).detail.id}/debug/har`,
						download: ""
					}, "下载脱敏 HAR", 8, Pn),
					f("button", {
						type: "button",
						class: "ui-button ui-button--primary",
						onClick: a[11] ||= (e) => C(v).action(`/api/jobs/${C(y).detail.id}/debug/release`, { action: "finish" })
					}, "结束调试并收口")
				]),
				C(y).detail.comparison ? (t(), w("pre", Fn, p(typeof C(y).detail.comparison == "object" ? JSON.stringify(C(y).detail.comparison, null, 2) : C(y).detail.comparison), 1)) : o("", !0),
				C(y).detail.compareError ? (t(), w("p", In, p(C(y).detail.compareError), 1)) : o("", !0)
			])) : o("", !0),
			C(y).detail.diagnostics?.captured ? (t(), w("div", Ln, [
				a[22] ||= f("strong", null, "失败诊断", -1),
				C(y).detail.diagnostics.screenshot_url ? (t(), w("a", {
					key: 0,
					class: "ui-link",
					href: String(C(y).detail.diagnostics.screenshot_url),
					target: "_blank",
					rel: "noopener"
				}, "打开失败截图", 8, Rn)) : o("", !0),
				f("details", zn, [a[21] ||= f("summary", null, "完整诊断证据", -1), f("pre", null, p(typeof C(y).detail.diagnostics == "object" ? JSON.stringify(C(y).detail.diagnostics, null, 2) : C(y).detail.diagnostics), 1)])
			])) : o("", !0)
		])], 544)]));
	}
});
// src/registration.ts
function Vn(e, t = {}) {
	let n = y(Bn, { deps: {
		...t,
		api: t.api || Zt()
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
export { Vn as mountRegistration };
