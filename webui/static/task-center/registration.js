import { $ as e, C as t, F as n, G as r, H as i, K as a, L as o, M as s, S as c, V as l, _ as u, a as d, c as f, d as p, dt as m, g as h, h as g, i as _, j as v, l as y, lt as b, m as x, mt as S, n as C, o as w, pt as T, s as E, t as D, tt as O, v as k, w as A, x as j } from "./_plugin-vue_export-helper-PNBfOiF6.js";
import { n as M, r as N, t as ee } from "./ListFilterSummary-BtR7cY40.js";
import { n as te, t as ne } from "./ColumnResizer-DEmdA7xP.js";
import { t as re } from "./TableState-CvomNGls.js";
import { t as ie } from "./ListResult-BaaoJ6Xw.js";
import { n as P, r as F } from "./client-B5R_MNgP.js";
import { t as ae } from "./errorLabels-BBfo7YJe.js";
import { C as I, M as L, S as R, T as z, V as B, a as oe, b as V, c as H, g as U, n as se, r as W, s as G, t as ce, v as K, x as q, y as J } from "./DiagnosticPanel-CHV3KN8Q.js";
import { n as Y, t as le } from "./time-DOD6oyhP.js";
import { t as ue } from "./useNativeDialog-B9Yd_dZw.js";
import { t as de } from "./ListPagination-DOgERT3m.js";
import { a as fe, r as pe } from "./taskIds-BlchWwUp.js";
import { t as me } from "./toast-T1KNFB7d.js";
// src/features/registration/RegistrationFilters.vue?vue&type=script&setup=true&lang.ts
var X = { class: "registration-filter-fields" }, he = { key: 0 }, ge = ["value"], _e = {
	key: 1,
	class: "registration-filter-group"
}, Z = { class: "registration-filter-label" }, ve = ["aria-label"], ye = [
	"name",
	"value",
	"checked",
	"onChange",
	"onClick"
], be = { key: 2 }, xe = [
	"type",
	"value",
	"aria-label"
], Se = { class: "list-filter-actions" }, Ce = ["disabled"], we = /*#__PURE__*/ D(/* @__PURE__ */ t({
	__name: "RegistrationFilters",
	props: {
		column: {},
		values: {},
		sources: {},
		open: { type: Boolean }
	},
	emits: ["update:open", "change"],
	setup(e, { emit: t }) {
		let i = {
			id: "ID",
			email: "邮箱",
			email_source: "邮箱来源",
			status: "状态",
			proxy: "代理",
			error: "错误",
			date_from: "开始日期",
			date_to: "截止日期"
		}, s = e, c = t, m = O("email"), _ = l(), v = x(() => s.column || m.value), C = x(() => s.values[v.value]), w = x(() => [.../* @__PURE__ */ new Set([
			"pending",
			"running",
			"stopping",
			"success",
			"partial_success",
			"failed",
			"stopped",
			"cancelled",
			"interrupted",
			"request_unknown",
			"attention_required",
			...s.values.status ? [s.values.status] : []
		])]), T = (e) => ({
			pending: "排队中",
			running: "运行中",
			stopping: "停止中",
			success: "成功",
			partial_success: "部分成功",
			failed: "失败",
			stopped: "已停止",
			cancelled: "已取消",
			interrupted: "执行中断",
			request_unknown: "待核对",
			attention_required: "待核对"
		})[e] || e, E = x(() => v.value === "email_source" ? [{
			value: "",
			label: "全部邮箱来源"
		}, ...s.sources.map((e) => ({
			value: e.value,
			label: e.label || e.value
		}))] : v.value === "status" ? [{
			value: "",
			label: "全部状态"
		}, ...w.value.map((e) => ({
			value: e,
			label: T(e)
		}))] : []);
		function D(e) {
			c("change", v.value, e);
		}
		function A(e, t) {
			t.detail <= 0 || (D(e), c("update:open", !1));
		}
		function M() {
			D(""), c("update:open", !1);
		}
		return (t, s) => (n(), h(N, {
			label: e.column ? i[e.column] : "注册任务",
			"trigger-label": e.column ? i[e.column] : "筛选",
			active: e.column ? !!e.values[e.column] : Object.values(e.values).some(Boolean),
			summary: C.value,
			open: e.open,
			"onUpdate:open": s[4] ||= (e) => c("update:open", e)
		}, {
			default: r(() => [g("div", X, [
				e.column ? u("", !0) : (n(), k("label", he, [s[5] ||= j("筛选列", -1), a(g("select", {
					"onUpdate:modelValue": s[0] ||= (e) => m.value = e,
					"aria-label": "选择注册任务筛选列"
				}, [(n(), k(p, null, o(i, (e, t) => g("option", {
					key: t,
					value: t
				}, S(e), 9, ge)), 64))], 512), [[d, m.value]])])),
				v.value === "email_source" || v.value === "status" ? (n(), k("div", _e, [g("span", Z, S(i[v.value]), 1), g("div", {
					class: "list-filter-options",
					role: "radiogroup",
					"aria-label": `筛选${i[v.value]}值`
				}, [(n(!0), k(p, null, o(E.value, (e) => (n(), k("label", {
					key: e.value,
					class: "list-filter-option"
				}, [g("input", {
					type: "radio",
					name: `${b(_)}-${v.value}`,
					value: e.value,
					checked: C.value === e.value,
					onChange: (t) => D(e.value),
					onClick: (t) => A(e.value, t)
				}, null, 40, ye), g("span", null, S(e.label), 1)]))), 128))], 8, ve)])) : (n(), k("label", be, [j(S(i[v.value]) + " ", 1), g("input", {
					type: v.value.startsWith("date_") ? "date" : "search",
					value: C.value,
					"aria-label": `筛选${i[v.value]}值`,
					onChange: s[1] ||= (e) => D(e.target.value),
					onKeydown: s[2] ||= f(y((e) => {
						D(e.target.value), c("update:open", !1);
					}, ["prevent"]), ["enter"])
				}, null, 40, xe)])),
				g("div", Se, [g("button", {
					type: "button",
					disabled: !C.value,
					onClick: M
				}, "清除此列", 8, Ce), g("button", {
					type: "button",
					class: "list-filter-primary",
					onClick: s[3] ||= (e) => c("update:open", !1)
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
}), [["__scopeId", "data-v-61424d3b"]]), Te = { class: "registration-progress" }, Ee = {
	key: 1,
	class: "registration-stage-heading"
}, De = { key: 0 }, Oe = [
	"title",
	"aria-pressed",
	"onClick"
], ke = { class: "registration-step-title" }, Ae = {
	key: 0,
	class: "registration-step-mark",
	"aria-hidden": "true"
}, je = {
	key: 1,
	class: "registration-step-mark",
	"aria-hidden": "true"
}, Me = {
	key: 2,
	class: "registration-step-dot is-pulse",
	"aria-hidden": "true"
}, Ne = {
	key: 3,
	class: "registration-step-dot is-warning",
	"aria-hidden": "true"
}, Pe = {
	key: 4,
	class: "registration-step-dot is-muted",
	"aria-hidden": "true"
}, Fe = { class: "registration-step-name" }, Ie = { class: "registration-step-meta" }, Le = { class: "registration-step-state" }, Re = { "data-registration-step-duration": "" }, ze = {
	key: 0,
	class: "registration-step-pause"
}, Be = {
	key: 1,
	class: "registration-step-dep"
}, Q = ["aria-label", "onClick"], Ve = ["data-tone"], He = {
	class: "registration-stage-selected-info",
	"aria-live": "polite"
}, Ue = { class: "registration-stage-selected-head" }, We = { class: "registration-stage-selected-state" }, Ge = { key: 0 }, Ke = { key: 1 }, qe = { class: "registration-batch-actions registration-stage-selected-actions" }, Je = ["aria-label"], Ye = {
	key: 4,
	class: "registration-step-note"
}, Xe = {
	key: 5,
	class: "registration-relations-details"
}, Ze = { class: "registration-relations-list" }, Qe = { class: "registration-relations-head" }, $e = { class: "registration-relations-state" }, et = { class: "registration-dialog-title" }, tt = ["data-tone"], nt = { class: "registration-dialog-body" }, rt = {
	key: 0,
	class: "registration-dialog-pause"
}, it = /* @__PURE__ */ t({
	__name: "RegistrationProgress",
	props: {
		job: {},
		active: { type: Boolean },
		inline: { type: Boolean },
		focusFailure: { type: Boolean }
	},
	emits: ["log", "child"],
	setup(e, { emit: t }) {
		let r = e, i = t, a = x(() => r.job?.progress?.diagnostic_state ? r.job.progress : r.job), s = x(() => {
			let e = [
				r.job?.progress,
				r.job?.progress_snapshot,
				r.job?.progress_v2
			].find((e) => Array.isArray(e?.main_steps))?.main_steps || Object.entries(r.job?.progress_steps || {}).map(([e, t]) => ({
				id: e,
				...t
			}));
			return H(e.map((e, t) => ({
				...e,
				id: String(e.id || e.step_id || e.key || `step-${t + 1}`),
				label: e.label || e.name || e.id || e.step_id
			})));
		}), l = O(), d = O(), f = O(), _ = x(() => {
			if (!r.inline) return;
			if (f.value) return s.value.find((e) => q(e) === f.value);
			if (!r.focusFailure) return;
			let e = String(U(r.job?.progress?.failure).step_id || "");
			return s.value.find((t) => q(t) === e) || s.value.find((e) => I(e) === "failed");
		});
		function v(e) {
			r.inline ? f.value = q(e) : i("log", q(e));
		}
		ue(d, () => !!l.value && r.active, () => r.active);
		let C = (e) => L(V(e)), w = x(() => {
			let e = s.value.length;
			return e <= 1 ? 1 : e === 2 ? 2 : e === 3 || e === 6 ? 3 : e === 4 || e === 7 || e === 8 ? 4 : 5;
		});
		function E(e) {
			let t = [];
			return e.depends_on?.length && t.push("前置：" + e.depends_on.map((e) => {
				let t = s.value.find((t) => t.id === e || q(t) === e);
				return t ? R(t) : e;
			}).join("、")), e.execution?.condition?.label && t.push("条件：" + e.execution.condition.label), e.execution?.parallel_group && t.push("并行：" + e.execution.parallel_group), t.join(" · ");
		}
		function D(e) {
			let t = d.value;
			if (!t || e.target !== t) return;
			let n = t.getBoundingClientRect();
			(e.clientX < n.left || e.clientX > n.right || e.clientY < n.top || e.clientY > n.bottom) && (l.value = void 0);
		}
		function A(e) {
			let t = U(e.debug_pause);
			return t.state === "paused" ? `调试暂停 · 等待结束调试${t.paused_at ? ` · 暂停于 ${Y(t.paused_at)}` : " · 暂停时间未记录"}${t.hold_until ? ` · 保留至 ${Y(t.hold_until)}` : ""}` : "";
		}
		function j(e) {
			let t = e.attempts || [], n = e.children || [], i = (e) => e.raw_stage_label || n.find((t) => t.id === e.raw_stage)?.label || e.raw_stage || "阶段", a = [...new Set(t.map(i))];
			return [
				`${R(e)} · ${G(e)}`,
				A(e),
				e.reason || e.message || "",
				`开始：${Y(e.started_at)}`,
				`结束：${Y(e.completed_at)}`,
				`耗时：${C(e)}`,
				a.length ? `已记录阶段：${a.join("、")}` : "",
				n.length ? `子步骤（${n.length}）` : "",
				...n.map((e) => `${R(e)} · ${G(e)} · ${C(e)}${e.reason || e.message ? `\n${e.reason || e.message}` : ""}`),
				t.length ? `阶段事件（${t.length} 条）` : "",
				...t.map((e, t) => `${t + 1}. ${i(e)} · ${K(e.display_status || e.state)}${e.created_at ? ` · ${Y(e.created_at)}` : e.event_time_known === !1 ? " · 发生时间未记录" : ""}${e.message ? `\n${e.message}` : ""}`),
				r.inline ? "点击步骤查看阶段摘要" : "点击步骤查看对应日志"
			].filter(Boolean).join("\n");
		}
		return (t, r) => (n(), k("div", Te, [
			["ready", "stale"].includes(a.value?.diagnostic_state) ? (n(), h(ce, {
				key: 0,
				diagnostic: a.value.diagnostic,
				state: a.value.diagnostic_state,
				revision: a.value.diagnostic_revision,
				raw: e.job.error_message,
				onChild: r[0] ||= (e, t) => i("child", e, t)
			}, null, 8, [
				"diagnostic",
				"state",
				"revision",
				"raw"
			])) : u("", !0),
			s.value.length ? (n(), k("div", Ee, [e.inline ? (n(), k("h3", De, "执行阶段")) : u("", !0), r[6] ||= g("p", { class: "registration-step-note" }, "按首次记录排列，不代表固定执行顺序", -1)])) : u("", !0),
			s.value.length ? (n(), k("ul", {
				key: 2,
				class: m(["registration-steps", `is-count-${s.value.length === 1 ? "1" : s.value.length === 2 ? "2" : "many"}`]),
				style: T({ "--reg-step-cols": w.value }),
				"aria-label": "注册执行阶段，排列不代表固定顺序"
			}, [(n(!0), k(p, null, o(s.value, (t) => (n(), k("li", {
				key: b(q)(t),
				class: m([`is-${b(I)(t)}`, { "is-inspected": _.value === t }])
			}, [g("button", {
				type: "button",
				title: j(t),
				"aria-pressed": e.inline ? _.value === t : void 0,
				onClick: (e) => v(t)
			}, [
				g("strong", ke, [b(I)(t) === "success" || b(I)(t) === "recovered" ? (n(), k("span", Ae, "✓")) : [
					"failed",
					"request_unknown",
					"manual_reconcile",
					"password_confirmation_pending"
				].includes(b(I)(t)) ? (n(), k("span", je, "!")) : [
					"running",
					"active",
					"queued",
					"waiting",
					"awaiting_confirmation"
				].includes(b(I)(t)) ? (n(), k("span", Me)) : [
					"stopped",
					"interrupted",
					"debug_paused",
					"attention_required",
					"partial_success",
					"unconfirmed",
					"record_incomplete",
					"deferred"
				].includes(b(I)(t)) ? (n(), k("span", Ne)) : (n(), k("span", Pe)), g("span", Fe, S(b(R)(t)), 1)]),
				g("span", Ie, [g("small", Le, S(b(G)(t)), 1), g("small", Re, "耗时 " + S(C(t)), 1)]),
				(n(!0), k(p, null, o(b(oe)(t), (e) => (n(), k("small", {
					key: e,
					class: "registration-step-marker"
				}, S(e), 1))), 128)),
				A(t) ? (n(), k("small", ze, S(A(t)), 1)) : u("", !0),
				E(t) ? (n(), k("span", Be, S(E(t)), 1)) : u("", !0)
			], 8, Oe), e.inline ? u("", !0) : (n(), k("button", {
				key: 0,
				type: "button",
				"aria-label": `查看${b(R)(t)}的关系与证据`,
				onClick: (e) => l.value = t
			}, "详情", 8, Q))], 2))), 128))], 6)) : u("", !0),
			_.value ? (n(), k("div", {
				key: 3,
				class: "registration-stage-selected",
				"data-tone": b(I)(_.value)
			}, [g("div", He, [g("div", Ue, [g("strong", null, S(b(R)(_.value)), 1), g("span", We, " · " + S(b(G)(_.value)), 1)]), _.value.reason || _.value.message ? (n(), k("p", Ge, S(_.value.reason || _.value.message), 1)) : e.focusFailure && b(q)(_.value) === b(U)(e.job.progress?.failure).step_id && b(U)(e.job.progress?.failure).message ? (n(), k("p", Ke, S(b(U)(e.job.progress?.failure).message), 1)) : u("", !0)]), g("div", qe, [g("button", {
				type: "button",
				class: "registration-stage-btn-detail",
				"aria-label": `查看${b(R)(_.value)}的关系与证据`,
				onClick: r[1] ||= (e) => l.value = _.value
			}, "阶段详情", 8, Je), g("button", {
				type: "button",
				class: "registration-stage-btn-log",
				onClick: r[2] ||= (e) => i("log", b(q)(_.value))
			}, "阶段日志")])], 8, Ve)) : s.value.length ? u("", !0) : (n(), k("p", Ye, "暂无阶段记录，可查看任务日志。")),
			s.value.length ? (n(), k("details", Xe, [r[7] ||= g("summary", null, "依赖与执行记录", -1), g("div", Ze, [(n(!0), k(p, null, o(s.value, (e) => (n(), k("div", {
				key: b(q)(e),
				class: "registration-relations-item"
			}, [g("div", Qe, [g("strong", null, S(b(R)(e)), 1), g("span", $e, S(b(G)(e)), 1)]), c(W, {
				step: e,
				siblings: s.value
			}, null, 8, ["step", "siblings"])]))), 128))])])) : u("", !0),
			g("dialog", {
				ref_key: "dialog",
				ref: d,
				class: "registration-dialog registration-step-dialog",
				"aria-label": "注册步骤关系与证据",
				onCancel: r[4] ||= y((e) => l.value = void 0, ["prevent"]),
				onClose: r[5] ||= (e) => l.value = void 0,
				onClick: D
			}, [g("header", null, [g("div", et, [g("h3", null, S(l.value ? b(R)(l.value) : "步骤详情"), 1), l.value ? (n(), k("span", {
				key: 0,
				class: "registration-dialog-pill",
				"data-tone": b(I)(l.value)
			}, S(b(G)(l.value)), 9, tt)) : u("", !0)]), g("button", {
				type: "button",
				class: "ui-button registration-dialog-close",
				onClick: r[3] ||= (e) => l.value = void 0
			}, "关闭")]), g("div", nt, [l.value && A(l.value) ? (n(), k("p", rt, S(A(l.value)), 1)) : u("", !0), l.value ? (n(), h(se, {
				key: 1,
				step: l.value,
				siblings: s.value
			}, null, 8, ["step", "siblings"])) : u("", !0)])], 544)
		]));
	}
}), at = ["aria-busy"], ot = { class: "registration-batch-header" }, st = { class: "registration-batch-title" }, ct = ["data-tone"], lt = {
	key: 1,
	class: "registration-hint"
}, ut = {
	key: 0,
	class: "registration-hint registration-batch-meta"
}, dt = { key: 0 }, ft = { key: 1 }, pt = {
	key: 0,
	class: "registration-batch-actions"
}, mt = ["value"], ht = ["value"], gt = ["disabled"], _t = ["disabled"], vt = ["disabled"], yt = {
	key: 0,
	class: "registration-batch-notice",
	role: "alert"
}, bt = {
	key: 1,
	class: "registration-batch-notice"
}, xt = {
	class: "registration-batch-meter",
	"aria-hidden": "true"
}, St = ["data-tone"], Ct = {
	class: "registration-batch-filters",
	role: "group",
	"aria-label": "按批次任务状态筛选"
}, wt = [
	"data-batch-filter",
	"aria-pressed",
	"onClick"
], Tt = ["data-tone"], Et = ["data-tone"], Dt = { class: "registration-batch-row" }, Ot = { class: "registration-batch-identity" }, kt = { class: "registration-batch-result" }, At = ["data-tone"], jt = { key: 0 }, Mt = {
	key: 0,
	class: "registration-batch-timing"
}, Nt = { key: 0 }, Pt = { class: "registration-batch-dates" }, Ft = { key: 0 }, It = ["datetime", "title"], Lt = { key: 1 }, Rt = ["datetime", "title"], zt = { class: "registration-batch-actions registration-batch-row-actions" }, Bt = [
	"aria-label",
	"aria-expanded",
	"aria-controls",
	"onClick"
], Vt = ["aria-label", "onClick"], Ht = ["disabled", "onClick"], Ut = [
	"id",
	"hidden",
	"data-progress-state"
], Wt = {
	key: 0,
	class: "registration-step-note",
	role: "alert"
}, Gt = ["onClick"], Kt = {
	key: 1,
	class: "registration-step-note",
	role: "status"
}, qt = { key: 0 }, Jt = { class: "registration-diagnostic-code" }, Yt = { key: 1 }, Xt = { class: "registration-attempt-head" }, Zt = {
	key: 0,
	class: "registration-diagnostic-code"
}, Qt = { key: 1 }, $t = { class: "registration-attempt-head" }, en = {
	key: 0,
	class: "registration-diagnostic-code"
}, tn = { key: 1 }, nn = {
	key: 0,
	class: "registration-batch-notice"
}, rn = {
	class: "registration-batch-footer registration-hint",
	"aria-live": "polite"
}, an = /* @__PURE__ */ t({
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
		let r = e, a = t, s = [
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
		], l = O("all"), d = O(null), f = O(!1), m = x(() => r.batch?.items || []), h = x(() => r.batch && !r.batches.some((e) => String(e.batch_id) === String(r.batch?.batch_id)) ? [r.batch, ...r.batches] : r.batches), _ = (e) => e.display_status || e.status || "";
		function y(e) {
			let t = _(e);
			return t === "success" || t === "failed" ? t : ["running", "stopping"].includes(t) ? "running" : [
				"pending",
				"queued",
				"waiting"
			].includes(t) ? "queued" : "other";
		}
		let C = x(() => {
			let e = {
				all: m.value.length,
				success: 0,
				failed: 0,
				running: 0,
				queued: 0,
				other: 0
			};
			for (let t of m.value) e[y(t)]++;
			return e;
		}), w = x(() => s.filter((e) => e.key !== "other" || C.value.other || l.value === "other")), E = x(() => l.value === "all" ? m.value : m.value.filter((e) => y(e) === l.value)), D = x(() => E.value.find((e) => String(e.id) === d.value)), A = O(), M = O(""), N, ee = x(() => {
			let e = C.value;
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
		}), te = (e, t, n) => {
			let r = (t ? Date.parse(z(t)) : n ?? NaN) - Date.parse(z(e));
			return Number.isFinite(r) && r >= 0 ? L(r) : "";
		}, ne = x(() => te(r.batch?.started_at, r.batch?.completed_at)), re = (e) => e.toLocaleString("zh-CN"), ie = (e) => U(U(e.progress).failure), F = x(() => {
			let e = Date.now();
			return E.value.map((t) => {
				let n = y(t), i = n === "running";
				return {
					job: t,
					tone: n,
					result: R(t, n),
					identity: [
						`#${t.id}`,
						t.email_source && r.sourceLabel(t.email_source),
						t.registration_driver && r.driverLabel(t.registration_driver),
						typeof t.retry_count == "number" && `人工重试 ${t.retry_count} 次`
					].filter(Boolean).join(" · "),
					elapsed: te(t.started_at, t.completed_at, i ? e : void 0),
					started: I(t.started_at),
					completed: I(t.completed_at)
				};
			});
		});
		function I(e) {
			if (!e || !Number.isFinite(Date.parse(e))) return null;
			let { text: t, secondary: n } = le(e);
			return {
				label: n ? `${t.slice(5)} ${n}` : t,
				full: n ? `${t} ${n}` : t
			};
		}
		function R(e, t) {
			let n = B({
				...e,
				task_type: "registration"
			});
			if (n) return [n.label, n.secondary].filter(Boolean).join(" · ");
			if (t === "failed" || _(e) === "partial_success") {
				let t = e.error_info ? ae(U(e.error_info)) : "", n = z(ie(e).label);
				return t && t !== "执行异常" ? t : n && Array.from(n).length <= 10 ? n : t || "执行异常";
			}
			return t === "running" || t === "queued" ? z(U(U(e.progress).current).label) : "";
		}
		function oe(e) {
			return e.debug_state === "paused" ? "调试暂停" : r.statusLabel(e.display_status || _(e));
		}
		function V(e) {
			if (e && typeof e == "object") return !0;
			if (typeof e != "string") return !1;
			let t = e.trim();
			return t.startsWith("{") && t.endsWith("}") || t.startsWith("[") && t.endsWith("]") || t.length > 140 || t.includes("\n");
		}
		function H(e) {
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
		function se(e) {
			let t = e.status_counts || {}, n = Number(t.running || 0) + Number(t.stopping || 0), r = Number(t.pending || 0), i = e.created_at ? Y(e.created_at).replace(/:\d{2}$/, "") : String(e.batch_id), a = Number(t.partial_success || 0);
			return `${i} · ${n || r ? `运行 ${n} / 等待 ${r}` : [
				`成功 ${t.success || 0}`,
				...a ? [`部分 ${a}`] : [],
				`失败 ${t.failed || 0}`
			].join(" / ")}`;
		}
		function W(e) {
			l.value = e, d.value = null, f.value = !1, e === "failed" && E.value.length === 1 && (d.value = String(E.value[0].id), f.value = !0);
		}
		function G(e) {
			let t = String(e.id);
			d.value = d.value === t ? null : t, f.value = d.value !== null && y(e) === "failed";
		}
		function ce() {
			N?.abort(), N = void 0, A.value = void 0, M.value = "";
		}
		let K = (e) => String(e?.operation_run_id ?? "");
		async function q(e) {
			if (N || !r.active) return;
			let t = new AbortController();
			N = t, M.value = "";
			try {
				let n = await r.readProgress(e.id, t.signal);
				if (t.signal.aborted) return;
				if (!n.ok || !n.job || String(n.job.id) !== String(e.id) || !Array.isArray(U(n.job.progress).main_steps)) throw Error("阶段详情读取失败，请重试");
				if (K(e) && K(e) !== K(n.job)) throw Error("当前执行已更新，请刷新批次后重试");
				A.value = n.job;
			} catch (e) {
				!t.signal.aborted && !P(e) && (M.value = e instanceof Error ? e.message : "阶段详情读取失败，请重试");
			} finally {
				N === t && (N = void 0);
			}
		}
		return i(() => r.batchId, () => W("all")), i([
			() => r.active,
			() => r.batchId,
			D,
			() => r.refreshGeneration
		], ([e, t, n, i], [, a, o, s]) => {
			if (!e || !n) {
				ce(), e && r.batch && d.value !== null && (d.value = null, f.value = !1);
				return;
			}
			let c = t !== a || String(n.id) !== String(o?.id) || K(n) !== K(o) || _(n) !== (o && _(o)), l = i !== s;
			(c || l) && ce(), (c || l || !A.value && !M.value || y(n) === "running") && q(n);
		}), v(ce), (t, r) => (n(), k("section", {
			class: "registration-batch",
			"aria-labelledby": "registration-batch-title",
			"aria-busy": e.loading
		}, [
			g("header", ot, [g("div", null, [g("div", st, [
				r[6] ||= g("h2", { id: "registration-batch-title" }, "任务批次进度", -1),
				e.batch ? (n(), k("span", {
					key: 0,
					class: "registration-state",
					"data-tone": ee.value.tone
				}, S(ee.value.label), 9, ct)) : u("", !0),
				e.batch?.projection_delayed ? (n(), k("span", lt, "进度同步中")) : u("", !0)
			]), e.batch ? (n(), k("p", ut, [
				g("span", null, S(re(e.batch.total ?? C.value.all)) + " 个任务", 1),
				e.batch.workers ? (n(), k("span", dt, "并发 " + S(e.batch.workers), 1)) : u("", !0),
				ne.value ? (n(), k("span", ft, "批次耗时 " + S(ne.value), 1)) : u("", !0)
			])) : u("", !0)]), h.value.length ? (n(), k("div", pt, [
				g("select", {
					value: e.batchId,
					"aria-label": "选择任务批次",
					onChange: r[0] ||= (e) => a("select", e.target.value)
				}, [(n(!0), k(p, null, o(h.value, (e) => (n(), k("option", {
					key: String(e.batch_id),
					value: String(e.batch_id)
				}, S(se(e)), 9, ht))), 128))], 40, mt),
				e.actions.stopBatch ? (n(), k("button", {
					key: 0,
					type: "button",
					disabled: e.mutating,
					onClick: r[1] ||= (e) => a("batchAction", "stopBatch")
				}, "停止运行", 8, gt)) : u("", !0),
				e.actions.cancelBatch ? (n(), k("button", {
					key: 1,
					type: "button",
					disabled: e.mutating,
					onClick: r[2] ||= (e) => a("batchAction", "cancelBatch")
				}, "取消排队", 8, _t)) : u("", !0),
				e.actions.retryBatch ? (n(), k("button", {
					key: 2,
					type: "button",
					disabled: e.mutating,
					onClick: r[3] ||= (e) => a("batchAction", "retryBatch")
				}, "重跑失败", 8, vt)) : u("", !0)
			])) : u("", !0)]),
			e.error ? (n(), k("div", yt, [j(S(e.error) + " ", 1), g("button", {
				type: "button",
				onClick: r[4] ||= (e) => a("refresh")
			}, "刷新批次")])) : !e.batch || !m.value.length ? (n(), k("p", bt, S(e.loading ? "正在读取任务批次…" : "暂无注册任务批次"), 1)) : u("", !0),
			e.batch && C.value.all ? (n(), k(p, { key: 2 }, [
				g("div", xt, [(n(!0), k(p, null, o(w.value.slice(1), (e) => (n(), k("span", {
					key: e.key,
					"data-tone": e.key,
					style: T({ flexGrow: C.value[e.key] })
				}, null, 12, St))), 128))]),
				g("div", Ct, [(n(!0), k(p, null, o(w.value, (e) => (n(), k("button", {
					key: e.key,
					type: "button",
					"data-batch-filter": e.key,
					"aria-pressed": l.value === e.key,
					onClick: (t) => W(e.key)
				}, [e.key === "all" ? u("", !0) : (n(), k("span", {
					key: 0,
					class: "registration-status-dot",
					"data-tone": e.key,
					"aria-hidden": "true"
				}, null, 8, Tt)), j(S(e.label) + " " + S(re(C.value[e.key])), 1)], 8, wt))), 128))]),
				(n(!0), k(p, null, o(F.value, ({ job: t, tone: i, result: s, identity: l, elapsed: m, started: h, completed: v }) => (n(), k("article", {
					key: String(t.id),
					class: "registration-batch-card",
					"data-tone": i
				}, [g("div", Dt, [
					g("div", Ot, [g("strong", null, S(t.email || ([
						"pending",
						"queued",
						"waiting"
					].includes(_(t)) ? "等待执行…" : "准备邮箱中…")), 1), g("small", null, S(l), 1)]),
					g("div", kt, [g("span", {
						class: "registration-state",
						"data-tone": i
					}, S(oe(t)), 9, At), s ? (n(), k("small", jt, S(s), 1)) : u("", !0)]),
					m || h || v ? (n(), k("div", Mt, [m ? (n(), k("strong", Nt, "运行耗时 " + S(m), 1)) : u("", !0), g("div", Pt, [h ? (n(), k("small", Ft, [r[7] ||= j("开始 ", -1), g("time", {
						datetime: t.started_at || void 0,
						title: h.full
					}, S(h.label), 9, It)])) : u("", !0), v ? (n(), k("small", Lt, [r[8] ||= j("结束 ", -1), g("time", {
						datetime: t.completed_at || void 0,
						title: v.full
					}, S(v.label), 9, Rt)])) : u("", !0)])])) : u("", !0),
					g("div", zt, [
						g("button", {
							type: "button",
							"aria-label": `查看阶段 · ${t.email || `任务 #${t.id}`}`,
							"aria-expanded": d.value === String(t.id),
							"aria-controls": `registration-stages-${t.id}`,
							onClick: (e) => G(t)
						}, "阶段", 8, Bt),
						g("button", {
							type: "button",
							"aria-label": `查看日志 · ${t.email || `任务 #${t.id}`}`,
							onClick: (e) => a("log", t.id)
						}, "日志", 8, Vt),
						t.retryable ? (n(), k("button", {
							key: 0,
							type: "button",
							disabled: e.mutating,
							onClick: (e) => a("retry", t)
						}, S(t.retry_label || "重试"), 9, Ht)) : u("", !0)
					])
				]), g("div", {
					id: `registration-stages-${t.id}`,
					class: "registration-batch-evidence",
					hidden: d.value !== String(t.id),
					"data-progress-state": d.value === String(t.id) ? M.value ? "error" : A.value ? "ready" : "loading" : void 0
				}, [d.value === String(t.id) ? (n(), k(p, { key: 0 }, [M.value ? (n(), k("p", Wt, [j(S(M.value) + " ", 1), g("button", {
					type: "button",
					onClick: (e) => q(t)
				}, "重试读取", 8, Gt)])) : A.value ? u("", !0) : (n(), k("p", Kt, "正在读取阶段详情…")), A.value ? (n(), k(p, { key: 2 }, [
					c(it, {
						job: A.value,
						active: e.active,
						inline: "",
						"focus-failure": f.value,
						onLog: (e) => a("log", t.id, e),
						onChild: r[5] ||= (e, t) => a("child", e, t)
					}, null, 8, [
						"job",
						"active",
						"focus-failure",
						"onLog"
					]),
					A.value.error_message ? (n(), k("details", qt, [r[9] ||= g("summary", null, "原始错误摘要", -1), g("pre", Jt, S(H(A.value.error_message)), 1)])) : u("", !0),
					b(J)(A.value.attempts).length || b(J)(A.value.route_attempts).length ? (n(), k("details", Yt, [
						r[10] ||= g("summary", null, "尝试与线路记录", -1),
						(n(!0), k(p, null, o(b(J)(A.value.attempts), (t) => (n(), k("div", {
							key: b(z)(t.id || t.attempt_id),
							class: "registration-attempt-item"
						}, [g("span", Xt, S(e.statusLabel(t.status)), 1), V(t.error_message) ? (n(), k("pre", Zt, S(H(t.error_message)), 1)) : (n(), k("p", Qt, S(t.error_message || "已记录"), 1))]))), 128)),
						(n(!0), k(p, null, o(b(J)(A.value.route_attempts), (t) => (n(), k("div", {
							key: b(z)(t.route_attempt_no),
							class: "registration-attempt-item"
						}, [g("span", $t, "线路尝试 " + S(t.route_attempt_no || 1), 1), V(t.retry_reason) ? (n(), k("pre", en, S(H(t.retry_reason)), 1)) : (n(), k("p", tn, S(t.retry_reason || e.statusLabel(t.status)), 1))]))), 128))
					])) : u("", !0)
				], 64)) : u("", !0)], 64)) : u("", !0)], 8, Ut)], 8, Et))), 128)),
				E.value.length ? u("", !0) : (n(), k("p", nn, "没有符合条件的任务")),
				g("p", rn, "显示 " + S(re(E.value.length)) + " 条任务", 1)
			], 64)) : u("", !0)
		], 8, at));
	}
}), $ = (e, t = {}) => F(e, t, pe), on = (e) => ({
	method: "POST",
	headers: { "Content-Type": "application/json" },
	body: JSON.stringify(e ?? {})
});
function sn() {
	return {
		metadata: (e) => $("/api/email-sources", { signal: e }),
		summary: (e) => $("/api/summary", { signal: e }),
		jobs: (e, t) => $(`/api/jobs?${new URLSearchParams(Object.entries(e).map(([e, t]) => [e, String(t)]))}`, { signal: t }),
		progress: (e, t) => $(`/api/jobs/${encodeURIComponent(String(e))}/progress`, { signal: t }),
		create: (e, t) => $("/api/jobs", {
			...on(e),
			signal: t
		}),
		action: (e, t = {}, n) => $(e, {
			...on(t),
			signal: n
		}),
		log: (e, t) => $(`/api/jobs/${encodeURIComponent(String(e))}/log`, { signal: t }),
		debug: (e, t) => $(`/api/jobs/${encodeURIComponent(String(e))}/debug?limit=300`, { signal: t }),
		diagnostics: (e, t) => $(`/api/jobs/${encodeURIComponent(String(e))}/diagnostics?limit=100`, { signal: t }),
		compare: (e, t) => $(`/api/jobs/${encodeURIComponent(String(e))}/debug/compare`, { signal: t })
	};
}
// src/features/registration/useRegistration.ts
var cn = [
	"pending",
	"queued",
	"waiting"
], ln = ["running", "stopping"], un = [...cn, ...ln], dn = [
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
], fn = [
	"failed",
	"partial_success",
	"interrupted",
	"request_unknown",
	"manual_reconcile",
	"attention_required"
], pn = 1e4, mn = () => ({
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
}), hn = (e) => e instanceof Error ? e.message : "请求失败", gn = (e) => e == null ? "" : String(e).trim(), _n = (e) => encodeURIComponent(String(fe(e))), vn = () => ({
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
function yn(t) {
	let n = t.api || sn(), r = O(!!t.visible), i = O(!document.hidden), a = !1, o = x(() => r.value && i.value && !a), s = e({
		jobs: [],
		total: 0,
		batch: null,
		batches: [],
		meta: null,
		summary: null,
		view: t.view || "launch",
		loading: !1,
		error: "",
		query: mn(),
		batchId: "",
		batchRefreshGeneration: 0,
		statusCounts: {},
		facets: {},
		creating: !1,
		pendingActions: {},
		lastCreate: null,
		lastAction: null,
		detail: vn(),
		metaError: ""
	}), c = x(() => s.creating), l = x(() => {
		let e = s.meta?.capabilities?.features?.register;
		return s.metaError ? s.metaError : s.meta ? e?.enabled === !0 ? "" : String(e?.reason || "注册资格未确认，请刷新后重试") : s.metaError || "注册资格未确认，请刷新后重试";
	}), u = (e, n) => me(e, n, t.notify), d = 0, f = 0, p = 0, m = 0, h = 0, g = "", _, y, b, S = !1, C, w, T, E, D, k = "", j = 0, M = 0, N = !0, ee, te = /* @__PURE__ */ new Map(), ne = 0, re = !1, ie = () => !a && i.value && s.detail.id !== null, F = (e, t) => ie() && e === h && String(s.detail.id) === String(t);
	function ae() {
		d++, C?.controller.abort(), C = void 0, s.loading = !1;
	}
	function I() {
		ae(), p++, w?.controller.abort(), w = void 0, m++, T?.controller.abort(), T = void 0;
	}
	function L() {
		window.clearInterval(_), window.clearInterval(y), _ = y = void 0;
	}
	function R() {
		if (!o.value || ne > 0) return !1;
		if (s.view === "tasks") return !0;
		let e = s.batch;
		return !e || String(e.batch_id) !== s.batchId || e.projection_delayed || re ? !0 : un.some((t) => Number(e.status_counts?.[t] || 0) > 0) || e.items.some((e) => un.includes(String(e.status || "")));
	}
	function z(e) {
		for (let t of Object.keys(mn())) {
			let n = e[t];
			if (n !== void 0) {
				if (t === "page" || t === "page_size") {
					let e = Number(n);
					Number.isSafeInteger(e) && e > 0 && (s.query[t] = t === "page_size" ? Math.min(e, 500) : e);
				} else s.query[t] = String(n);
			}
		}
		if (e.progress_batch_id !== void 0) {
			let t = gn(e.progress_batch_id);
			t !== s.batchId && (s.batchId = t, s.batch = null);
		}
	}
	function B(e = {}, t = !1) {
		if (z(e), !o.value || e.automatic && !R()) return Promise.resolve();
		let r = JSON.stringify({
			view: s.view,
			batchId: s.batchId,
			...s.query
		});
		if ((e.automatic || e.coalesce) && C?.signature === r) return C.promise;
		C?.controller.abort();
		let i = ++d, a = new AbortController(), c = s.view;
		e.automatic || f++;
		let l = f, u = !(!e.automatic && !t || g !== r);
		s.loading = !u, !e.automatic && !t && (s.error = "");
		let p = () => o.value && i === d && c === s.view, m = (async () => {
			try {
				for (let t = 0; t < 2; t++) {
					let i = {
						paged: 1,
						...s.query,
						view: c === "tasks" ? "table" : "batch",
						progress_batch_id: s.batchId,
						refresh_generation: l
					};
					(c === "launch" || e.automatic) && (i.progress_detail = 0), c === "tasks" && e.automatic && k === r && Date.now() - j < 3e4 && (i.include_facets = 0);
					let o = await n.jobs(i, a.signal);
					if (!p()) return;
					if (Object.prototype.hasOwnProperty.call(o, "status_counts") && (s.statusCounts = o.status_counts || {}), c === "launch") {
						s.batches = o.progress_batches || [];
						let e = o.progress_batch || null;
						if (!e && s.batchId) {
							let e = gn(s.batches[0]?.batch_id);
							if (e !== s.batchId && (s.batchId = e, s.batch = null, e && !t)) continue;
						}
						!s.batchId && e?.batch_id && (s.batchId = gn(e.batch_id)), s.batch = e, s.batchRefreshGeneration = l;
					} else {
						s.total = Math.max(0, Number(o.total ?? o.items?.length ?? 0) || 0), Object.prototype.hasOwnProperty.call(o, "facets") && (s.facets = o.facets || {}, k = r, j = Date.now());
						let e = Math.max(1, Math.ceil(s.total / s.query.page_size));
						if (s.query.page > e) {
							if (s.query.page = e, !t) continue;
							throw Error("列表范围已变化，请刷新后重试");
						}
						s.jobs = o.items || [];
					}
					s.error = "", re = !1, g = JSON.stringify({
						view: c,
						batchId: s.batchId,
						...s.query
					});
					return;
				}
			} catch (e) {
				p() && !P(e) && (s.error = hn(e));
			} finally {
				i === d && (s.loading = !1, C = void 0);
			}
		})();
		return C = {
			version: i,
			signature: r,
			promise: m,
			controller: a
		}, m;
	}
	function oe(e) {
		return B({ progress_batch_id: gn(e) });
	}
	function V(e, t) {
		return n.progress(fe(e), t);
	}
	function H(e) {
		return B({
			...e,
			page: e.page ?? 1
		});
	}
	function U(e) {
		return B({ page: e });
	}
	function se(e) {
		return B({
			page: 1,
			page_size: e
		});
	}
	function W(e) {
		s.summary = e;
	}
	function G(e) {
		s.summary = {
			...s.summary || {},
			email_supply: e || {}
		};
	}
	function ce() {
		if (!o.value) return Promise.resolve();
		w?.controller.abort();
		let e = ++p, t = new AbortController(), r = (async () => {
			try {
				let r = await n.summary(t.signal);
				e === p && o.value && W(r);
			} catch (t) {
				e === p && o.value && !P(t) && G({
					status: "error",
					reason: "本地库存读取失败，请稍后重试"
				});
			} finally {
				e === p && (w = void 0);
			}
		})();
		return w = {
			version: e,
			promise: r,
			controller: t
		}, r;
	}
	function K(e = !1) {
		if (T) return T.promise;
		if (e && (N = !0), !o.value || !N && s.meta && Date.now() - M < pn) return Promise.resolve();
		let t = ++m, r = new AbortController(), i = (async () => {
			try {
				let e = await n.metadata(r.signal);
				if (t !== m || !o.value) return;
				s.meta = {
					...e,
					sources: Array.isArray(e.sources) ? e.sources : []
				}, s.metaError = "", M = Date.now(), N = !1;
			} catch (e) {
				if (t === m && o.value && !P(e)) {
					let t = hn(e);
					s.metaError = /[\u3400-\u9fff]/.test(t) ? t : `邮箱来源读取失败，请稍后重试${t ? `（${t}）` : ""}`;
				}
			} finally {
				t === m && (T = void 0);
			}
		})();
		return T = {
			version: t,
			promise: i,
			controller: r
		}, i;
	}
	function q(e = !1) {
		L(), o.value && (K(e), B({ coalesce: !0 }, !0), ce(), _ = window.setInterval(() => {
			B({ automatic: !0 });
		}, 5e3), y = window.setInterval(() => {
			w || ce(), K(!0);
		}, 1e4));
	}
	function J(e) {
		r.value !== e && (r.value = e, e ? q(!0) : (L(), I()));
	}
	function Y(e) {
		["launch", "tasks"].includes(e) && s.view !== e && (s.view = e, ae(), B({ coalesce: !0 }));
	}
	function le(e, t = "已受理") {
		let n = e.message || e.warning || (e.started_count == null ? e.deleted_count == null ? e.cancelled == null ? t : `已取消 ${e.cancelled} 个排队任务` : `已删除 ${e.deleted_count} 个任务` : `已提交 ${e.started_count} 个失败任务重跑`), r = Array.isArray(e.skipped) ? e.skipped.length : 0, i = e.ok === !1 ? "error" : r ? "warning" : "success";
		u(String(n) + (r ? `，跳过 ${r} 个` : ""), { tone: i });
	}
	function ue(e) {
		let t = gn(e.jobs?.[0]?.batch_id || e.job?.batch_id || e.batch_id);
		t && t !== s.batchId && (s.batchId = t, s.batch = null);
	}
	function de(e, t = {}) {
		let r = JSON.stringify([e, t]), i = te.get(r);
		if (i) return i;
		s.pendingActions[r] = !0, ne += 1, I();
		let a = (async () => {
			try {
				let r = await n.action(e, t);
				return s.lastAction = r, ue(r), re = !0, le(r), /\/delete(?:-bulk)?$/.test(e) && s.detail.id !== null && (Array.isArray(r.deleted) ? r.deleted : r.deleted === !0 ? [e.split("/").at(-2)] : []).some((e) => String(e) === String(s.detail.id)) && ye(), B(), s.detail.id !== null && Z(), r;
			} catch (e) {
				throw u(hn(e), { tone: "error" }), e;
			} finally {
				--ne, te.delete(r), delete s.pendingActions[r];
			}
		})();
		return te.set(r, a), a;
	}
	function pe(e) {
		if (ee) return ee;
		if (l.value) {
			let e = l.value;
			return u(e), Promise.reject(Error(e));
		}
		return !Number.isSafeInteger(e.count) || e.count < 1 || !Number.isSafeInteger(e.workers) || e.workers < 1 ? Promise.reject(/* @__PURE__ */ Error("注册数量与并发线程数必须为有效的正整数")) : (s.creating = !0, ee = (async () => {
			try {
				let t = await n.create({ ...e });
				return s.lastCreate = t, ue(t), le(t, `已提交 ${t.submitted || 0} 个任务`), B(), t;
			} catch (e) {
				throw u(hn(e), { tone: "error" }), e;
			} finally {
				s.creating = !1, ee = void 0;
			}
		})(), ee);
	}
	function X(e) {
		let t = s.batch?.items || [], n = (e) => String(e.display_status || e.status || "");
		return e === "stopBatch" ? t.filter((e) => ln.includes(n(e))) : e === "cancelBatch" ? t.filter((e) => cn.includes(n(e))) : t.filter((e) => {
			let t = String(e.status || "");
			return t === "cancelled" || t === "stopped" ? !1 : fn.includes(n(e)) && e.retryable;
		});
	}
	let he = x(() => ({
		stopBatch: !!s.batchId && X("stopBatch").length > 0,
		cancelBatch: !!s.batchId && X("cancelBatch").length > 0,
		retryBatch: X("retryBatch").length > 0
	}));
	async function ge(e, n, r = [], i = !1) {
		let a = e === "stopBatch" || e === "cancelBatch" || e === "retryBatch" ? X(e) : [], o = e === "retryBulk" || e === "deleteBulk" ? r.map((e) => fe(e)) : a.map((e) => fe(e.id));
		if ([
			"stopBatch",
			"cancelBatch",
			"retryBatch",
			"retryBulk",
			"deleteBulk"
		].includes(e) && !o.length) return u("当前没有可操作的任务"), null;
		if (["stopBatch", "cancelBatch"].includes(e) && !s.batchId) return null;
		if (e === "retry" && !n?.retryable) return u("该任务当前不可重试"), null;
		if ([
			"stop",
			"delete",
			"retry"
		].includes(e) && !n) throw Error("任务不存在");
		let c = {
			cancelAll: "取消所有排队任务",
			stopBatch: `停止当前批次的 ${o.length} 个运行中任务`,
			cancelBatch: `取消当前批次的 ${o.length} 个排队任务`,
			retryBatch: `重跑当前批次的 ${o.length} 个失败任务`,
			stop: `停止任务 #${n?.id}`,
			delete: `删除任务 #${n?.id} 与对应日志`,
			retry: `${n?.retry_label || "重试"}任务 #${n?.id}`,
			deleteBulk: `删除选中的 ${o.length} 个任务与对应日志`,
			retryBulk: `重试选中的 ${o.length} 个任务`
		}, l = e === "retry" && n?.retry_action === "codex" ? "仅补跑 Codex 授权" : e === "retry" && n?.retry_action === "twofa" ? "重新登录检查并补齐 Authenticator 2FA" : e === "retry" && n?.retry_action === "registration_resume" ? "使用已保存账号密码继续邮箱验证" : "有原邮箱则复用，没有原邮箱则重新领取；已创建账号的任务按缺失步骤补跑，不能重试的由后端校验", d = e === "retry" || e === "retryBulk" || e === "retryBatch" ? `\n${l}。原任务记录和日志会保留。` : e === "stop" || e === "stopBatch" ? "\n任务会在当前步骤检查点退出。" : e === "cancelAll" || e === "cancelBatch" ? "\n运行中的任务不受影响。" : "", f = encodeURIComponent(s.batchId), p = n ? _n(n.id) : "";
		return await (t.confirm ? t.confirm(`确定${c[e]}吗？${d}`) : window.confirm(`确定${c[e]}吗？${d}`)) ? de(...{
			cancelAll: ["/api/jobs/cancel-pending", {}],
			stopBatch: [`/api/jobs/batches/${f}/stop`, {}],
			cancelBatch: [`/api/jobs/batches/${f}/cancel`, {}],
			retryBatch: ["/api/jobs/retry-bulk", {
				job_ids: o,
				debug_enabled: i
			}],
			stop: [`/api/jobs/${p}/stop`, {}],
			delete: [`/api/jobs/${p}/delete`, {}],
			retry: [`/api/jobs/${p}/retry`, { debug_enabled: i }],
			deleteBulk: ["/api/jobs/delete-bulk", { job_ids: o }],
			retryBulk: ["/api/jobs/retry-bulk", {
				job_ids: o,
				debug_enabled: i
			}]
		}[e]) : null;
	}
	function _e() {
		h++, E?.abort(), D?.abort(), E = D = void 0, window.clearTimeout(b), b = void 0, s.detail.loading = !1, s.detail.comparing = !1;
	}
	async function Z(e = S, t = !1) {
		if (!ie()) return;
		E?.abort(), window.clearTimeout(b);
		let r = s.detail.id, i = ++h, a = new AbortController();
		E = a, e || (s.detail.loading = !0), t && (s.detail.error = "");
		let o = () => F(i, r);
		try {
			let e = await n.log(r, a.signal);
			if (!o()) return;
			s.detail.job = e.job || null, s.detail.log = String(e.log || "");
			let t = await n.debug(r, a.signal);
			if (!o()) return;
			if (s.detail.debug = t?.enabled ? t : null, t?.enabled) s.detail.diagnostics = null;
			else {
				let e = await n.diagnostics(r, a.signal);
				if (!o()) return;
				s.detail.diagnostics = e;
			}
			S = !0, s.detail.error = "";
		} catch (e) {
			o() && !P(e) && (s.detail.error = hn(e));
		} finally {
			o() && (s.detail.loading = !1, dn.includes(String(s.detail.job?.status || "")) || (b = window.setTimeout(() => void Z(), 2e3)));
		}
	}
	function ve(e, n) {
		let r = fe(e), i = [...s.jobs, ...s.batch?.items || []].find((e) => String(e.id) === String(r));
		i?.operation_task_id && t.openTask ? t.openTask(i.operation_task_id, i.operation_run_id || null, n || null) : (_e(), S = !1, s.detail = {
			...vn(),
			id: r
		}, Z(!1, !0));
	}
	function ye() {
		_e(), S = !1, s.detail = vn();
	}
	async function be(e) {
		let t = fe(e);
		if (!F(h, t)) return null;
		D?.abort();
		let r = new AbortController();
		D = r;
		let i = () => ie() && D === r && !r.signal.aborted && String(s.detail.id) === String(t);
		s.detail.comparing = !0, s.detail.compareError = "";
		try {
			let e = await n.compare(t, r.signal);
			return i() ? (s.detail.comparison = e, e) : null;
		} catch (e) {
			if (i() && !P(e)) throw s.detail.compareError = hn(e), e;
			return null;
		} finally {
			i() && (s.detail.comparing = !1, D = void 0);
		}
	}
	function xe() {
		i.value = !document.hidden, i.value ? (q(!0), s.detail.id !== null && Z()) : (L(), I(), _e());
	}
	function Se() {
		a = !0, L(), I(), _e(), document.removeEventListener("visibilitychange", xe);
	}
	return document.addEventListener("visibilitychange", xe), A() && v(Se), {
		state: s,
		active: o,
		creating: c,
		registrationUnavailable: l,
		ensureMeta: K,
		load: B,
		loadSummary: ce,
		renderEmailSupply: G,
		applySummary: W,
		setVisible: J,
		setView: Y,
		setBatch: oe,
		updateQuery: H,
		setPage: U,
		setSize: se,
		shouldPollJobs: R,
		create: pe,
		action: de,
		executeAction: ge,
		compare: be,
		openLog: ve,
		refreshDetail: Z,
		closeDetail: ye,
		notify: u,
		terminalStatuses: dn,
		activeStatuses: un,
		batchActions: he,
		readBatchProgress: V,
		dispose: Se
	};
}
// src/features/registration/RegistrationPage.vue?vue&type=script&setup=true&lang.ts
var bn = ["data-view"], xn = { class: "registration-launch" }, Sn = {
	class: "registration-summary",
	"aria-label": "注册与本地邮箱概览"
}, Cn = {
	class: "registration-launch-panel",
	"aria-labelledby": "registration-launch-title"
}, wn = { class: "registration-launcher" }, Tn = ["disabled", "aria-describedby"], En = ["value"], Dn = { class: "registration-debug" }, On = ["disabled", "title"], kn = { class: "registration-hint registration-hint-bar" }, An = {
	id: "registrationEmailSupplyHint",
	class: "registration-supply-note"
}, jn = { class: "ui-list registration-tasks" }, Mn = {
	class: "ui-list-toolbar registration-count-row",
	"data-registration-count-row": ""
}, Nn = { class: "ui-list-toolbar__main registration-count-main" }, Pn = { class: "ui-list-count registration-count" }, Fn = {
	key: 0,
	class: "registration-selection",
	role: "status"
}, In = { class: "ui-list-toolbar__actions registration-count-actions" }, Ln = {
	class: "registration-toolbar",
	role: "group",
	"aria-label": "注册任务操作"
}, Rn = ["disabled"], zn = ["disabled"], Bn = ["disabled"], Vn = { class: "registration-mobile-filter" }, Hn = {
	key: 0,
	class: "ui-list-feedback is-error registration-list-error",
	role: "alert"
}, Un = {
	class: "ui-table-scroll registration-table-wrap",
	tabindex: "0",
	"aria-label": "注册任务列表，可横向滚动"
}, Wn = { key: 2 }, Gn = { class: "ui-col-check" }, Kn = [
	"aria-label",
	"checked",
	"disabled",
	"onChange"
], qn = { class: "registration-col-email" }, Jn = ["title"], Yn = { key: 0 }, Xn = { class: "registration-row-actions" }, Zn = { class: "ui-row-actions registration-row-actions-inner" }, Qn = ["onClick"], $n = ["onUpdate:modelValue"], er = ["onClick"], tr = ["onClick"], nr = ["onClick"], rr = ["disabled", "onClick"], ir = { class: "registration-dialog-title" }, ar = { id: "registration-log-title" }, or = ["title"], sr = { class: "registration-dialog-body" }, cr = {
	key: 0,
	class: "registration-dialog-status"
}, lr = {
	key: 1,
	class: "registration-dialog-error",
	role: "alert"
}, ur = { class: "registration-dialog-log" }, dr = {
	key: 3,
	class: "registration-dialog-section"
}, fr = { class: "registration-dialog-actions" }, pr = ["disabled"], mr = ["href"], hr = { key: 0 }, gr = {
	key: 1,
	class: "registration-dialog-error",
	role: "alert"
}, _r = {
	key: 4,
	class: "registration-dialog-section"
}, vr = ["href"], yr = { class: "registration-dialog-details" }, br = /* @__PURE__ */ t({
	__name: "RegistrationPage",
	props: { deps: {} },
	setup(e, { expose: t }) {
		let l = e, f = yn(l.deps), { state: v } = f, C = te({
			defaults: [
				38,
				100,
				220,
				156,
				136,
				170,
				104,
				116,
				116,
				148,
				132
			],
			storageKey: "gpt_console_table_widths_jobs",
			totalStorageKey: "gpt_console_table_total_jobs",
			min: 28,
			max: 2e3
		});
		function D() {
			C.resetColumns(), f.notify("已恢复默认列宽");
		}
		let A = [
			{ label: "选择" },
			{
				label: "ID",
				filter: "id"
			},
			{
				label: "邮箱",
				filter: "email"
			},
			{
				label: "邮箱来源",
				filter: "email_source"
			},
			{ label: "注册协议" },
			{
				label: "代理",
				filter: "proxy"
			},
			{
				label: "状态",
				filter: "status"
			},
			{
				label: "开始日期",
				filter: "date_from"
			},
			{
				label: "截止日期",
				filter: "date_to"
			},
			{
				label: "错误",
				filter: "error"
			},
			{ label: "操作" }
		], N = O();
		ue(N, () => v.detail.id !== null, () => f.active.value);
		let P = O(1), F = O(3), I = O(""), L = O(!1), R = O(""), z = O(""), oe = O(""), V = O(""), H = O(""), U = O(""), se = O(""), W = O(""), G = O(1), K = O(20), q = O(/* @__PURE__ */ new Set()), J = O({}), fe = x(() => v.view === "launch"), pe = x(() => v.view === "tasks"), me = x(() => v.jobs), X = O(null), he = x(() => ({
			id: z.value,
			email: oe.value,
			email_source: V.value,
			status: R.value,
			proxy: H.value,
			error: U.value,
			date_from: se.value,
			date_to: W.value
		})), ge = {
			id: "ID",
			email: "邮箱",
			email_source: "邮箱来源",
			status: "状态",
			proxy: "代理",
			error: "错误",
			date_from: "开始日期",
			date_to: "截止日期"
		}, _e = x(() => Object.entries(he.value).filter(([, e]) => e).map(([e, t]) => ({
			key: e,
			label: `${ge[e]}：${e === "status" ? Pe(t) : e === "email_source" ? Ne(t) : t}`,
			removeLabel: `清除${ge[e]}筛选`
		})));
		function Z(e, t) {
			let n = {
				id: z,
				email: oe,
				email_source: V,
				status: R,
				proxy: H,
				error: U,
				date_from: se,
				date_to: W
			};
			n[e].value = t, X.value = null, He();
		}
		let ve = (e) => B({
			...e,
			task_type: e.job_type || "registration"
		}), ye = (e) => ve(e)?.label || (e.error_info ? ae(e.error_info) : e.error_message ? "执行异常" : "—"), be = x(() => v.statusCounts.active ?? [
			"pending",
			"running",
			"stopping"
		].reduce((e, t) => e + Number((Object.keys(v.statusCounts).length ? v.statusCounts : v.batch?.status_counts || {})[t] || 0), 0)), xe = x(() => !!v.meta?.manual_mode), Se = O(!1), Ce = x(() => {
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
			return V.value && !e.has(V.value) && e.set(V.value, {
				value: V.value,
				label: V.value
			}), [...e.values()];
		}), Te = x(() => xe.value ? [{
			value: "manual",
			label: "手动配置邮箱"
		}] : v.meta?.sources?.filter((e) => e.enabled === !0) || []), Ee = x(() => v.metaError || v.meta && (f.registrationUnavailable.value || (Te.value.length ? "" : "没有可用的邮箱来源。请先导入本地邮箱，再重新选择。")) || ""), De = x(() => Ee.value || v.metaError || (v.meta ? xe.value ? "使用手动配置的邮箱来源。" : I.value ? "" : "请选择本批使用的邮箱来源。" : "正在读取邮箱来源…")), Oe = x(() => v.summary?.email_supply || {}), ke = (e) => {
			let t = Oe.value[e];
			return Number.isInteger(t) && Number(t) >= 0 ? t : Oe.value.status === "error" ? "读取失败" : "未知";
		}, Ae = x(() => `仅统计本地库存；用完后请手动导入；邮箱由 Email Butler 等邮箱服务准备${Oe.value.reason ? `；${Oe.value.reason}` : ""}`), je = x(() => [
			{
				label: "已注册",
				value: v.summary?.accounts ?? "—"
			},
			{
				label: "本地邮箱总数",
				value: ke("total")
			},
			{
				label: "本地可用",
				value: ke("available")
			},
			{
				label: "本地已用",
				value: ke("used")
			},
			{
				label: "本地失败",
				value: ke("failed")
			}
		]), Me = (e) => v.meta?.registration_drivers?.find((t) => String(t.value) === String(e))?.label || {
			protocol: "本地优化 Protocol（历史）",
			protocol_oss: "开源 Protocol（历史）",
			protocol_oss_2: "开源protocol-2",
			sentinel_rs: "Rust sentinel-rs",
			roxy: "本地 Roxy",
			roxy_oss: "开源 Roxy（历史）"
		}[String(e || "")] || String(e || "未知"), Ne = (e) => Ce.value.find((t) => String(t.value) === String(e))?.label || String(e || "-"), Pe = (e) => ({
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
		function Fe(e) {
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
		let Ie = async (e) => l.deps.confirm ? await l.deps.confirm(e) : window.confirm(e);
		function Le(e) {
			e || (X.value = null), f.setVisible(e);
		}
		function Re(e) {
			X.value = null, f.setView(e);
		}
		function ze(e) {
			let t = N.value;
			if (!t || e.target !== t) return;
			let n = t.getBoundingClientRect();
			(e.clientX < n.left || e.clientX > n.right || e.clientY < n.top || e.clientY > n.bottom) && f.closeDetail();
		}
		async function Be() {
			if (v.creating || Se.value) return;
			if (Ee.value) {
				f.notify(Ee.value);
				return;
			}
			let e = Number(P.value), t = Number(F.value);
			if (!Number.isSafeInteger(e) || e < 1) {
				f.notify("注册数量必须为有效的正整数");
				return;
			}
			if (!Number.isSafeInteger(t) || t < 1) {
				f.notify("并发线程数必须为有效的正整数");
				return;
			}
			if (!Te.value.some((e) => e.value === I.value)) {
				f.notify("请选择本次注册使用的邮箱来源");
				return;
			}
			let n = {
				count: e,
				workers: t,
				email_source: I.value,
				debug_enabled: L.value
			};
			Se.value = !0;
			try {
				if (be.value > 0 && !await Ie(`当前任务表里已有 ${be.value} 个任务在跑或排队，这次会再加 ${e} 个，确定继续？`)) return;
				let t = await f.create(n);
				Number.isSafeInteger(t?.workers) && t.workers > 0 && (F.value = t.workers);
			} catch {} finally {
				Se.value = !1;
			}
		}
		async function Q(e, t) {
			let n = Array.from(q.value);
			try {
				await f.executeAction(e, t, n, L.value), (e === "deleteBulk" || e === "retryBulk") && (q.value = /* @__PURE__ */ new Set());
			} catch {}
		}
		function Ve() {
			R.value = z.value = oe.value = V.value = H.value = U.value = se.value = W.value = "", G.value = 1, f.load(qe());
		}
		function He() {
			G.value = 1, f.load(qe());
		}
		function Ue(e) {
			let t = e.target.checked;
			me.value.filter((e) => !["running", "stopping"].includes(String(e.status))).forEach((e) => t ? q.value.add(String(e.id)) : q.value.delete(String(e.id))), q.value = new Set(q.value);
		}
		function We(e, t) {
			let n = new Set(q.value);
			t.target.checked ? n.add(String(e)) : n.delete(String(e)), q.value = n;
		}
		function Ge(e) {
			return [
				e.proxy_provider,
				e.proxy_endpoint && e.proxy_endpoint !== "-" ? e.proxy_endpoint : "",
				e.proxy_region && e.proxy_region !== "-" ? e.proxy_region : ""
			].filter(Boolean).join(" · ") || "-";
		}
		function Ke(e) {
			G.value = 1, f.setBatch(e);
		}
		function qe() {
			return {
				status: R.value,
				id: z.value,
				email: oe.value,
				email_source: V.value,
				proxy: H.value,
				error: U.value,
				date_from: se.value,
				date_to: W.value,
				page: G.value,
				page_size: K.value
			};
		}
		function Je(e) {
			let t = String(J.value[String(e.id)] || "").trim();
			t ? f.action("/api/manual-otp", {
				email: e.email,
				code: t,
				job_id: e.id
			}).then(() => {
				J.value = {
					...J.value,
					[String(e.id)]: ""
				};
			}).catch(() => {}) : f.notify("请先填写邮箱验证码");
		}
		async function Ye() {
			if (v.detail.id != null) try {
				await f.compare(v.detail.id);
			} catch {}
		}
		return t({
			create: f.create,
			runAction: f.executeAction,
			setBatch: f.setBatch,
			loadSources: () => f.ensureMeta(!0),
			load: f.load,
			ensureMeta: f.ensureMeta,
			setVisible: Le,
			setView: Re,
			loadSummary: f.loadSummary,
			renderEmailSupply: f.renderEmailSupply,
			applySummary: f.applySummary,
			action: f.action,
			openLog: f.openLog,
			closeDetail: f.closeDetail
		}), i(() => ({ ...v.query }), (e) => {
			G.value = e.page, K.value = e.page_size, z.value = e.id, oe.value = e.email, V.value = e.email_source, R.value = e.status, H.value = e.proxy, U.value = e.error, se.value = e.date_from, W.value = e.date_to;
		}, { immediate: !0 }), i([xe, Te], () => {
			xe.value ? I.value = "manual" : Te.value.some((e) => e.value === I.value) || (I.value = "");
		}, { immediate: !0 }), s(() => {
			f.ensureMeta();
		}), (t, i) => (n(), k("div", {
			class: "registration-vue-page",
			"data-view": b(v).view
		}, [
			a(g("section", xn, [
				g("dl", Sn, [(n(!0), k(p, null, o(je.value, (e) => (n(), k("div", { key: e.label }, [g("dt", null, S(e.label), 1), g("dd", null, S(typeof e.value == "number" ? e.value.toLocaleString("zh-CN") : e.value), 1)]))), 128))]),
				g("section", Cn, [i[26] ||= g("h2", { id: "registration-launch-title" }, "新建注册批次", -1), g("form", {
					novalidate: "",
					onSubmit: y(Be, ["prevent"])
				}, [g("div", wn, [
					g("label", null, [i[22] ||= j("邮箱来源 ", -1), a(g("select", {
						"onUpdate:modelValue": i[0] ||= (e) => I.value = e,
						disabled: !b(v).meta || xe.value || !Te.value.length,
						"aria-describedby": De.value ? "registration-launch-hint registrationEmailSupplyHint" : "registrationEmailSupplyHint"
					}, [i[21] ||= g("option", { value: "" }, "请选择本次邮箱来源", -1), (n(!0), k(p, null, o(Te.value, (e) => (n(), k("option", {
						key: String(e.value),
						value: String(e.value)
					}, S(e.label || e.value), 9, En))), 128))], 8, Tn), [[d, I.value]])]),
					g("label", null, [i[23] ||= j("注册数量", -1), a(g("input", {
						"onUpdate:modelValue": i[1] ||= (e) => P.value = e,
						min: "1",
						type: "number",
						inputmode: "numeric"
					}, null, 512), [[
						w,
						P.value,
						void 0,
						{ number: !0 }
					]])]),
					g("label", null, [i[24] ||= j("并发线程", -1), a(g("input", {
						"onUpdate:modelValue": i[2] ||= (e) => F.value = e,
						min: "1",
						step: "1",
						type: "number",
						inputmode: "numeric"
					}, null, 512), [[
						w,
						F.value,
						void 0,
						{ number: !0 }
					]])]),
					g("label", Dn, [a(g("input", {
						"onUpdate:modelValue": i[3] ||= (e) => L.value = e,
						type: "checkbox"
					}, null, 512), [[_, L.value]]), i[25] ||= j(" 调试模式", -1)]),
					g("button", {
						type: "submit",
						class: "registration-start",
						disabled: b(v).creating || Se.value || !I.value || !!Ee.value,
						title: Ee.value || void 0
					}, S(b(v).creating ? "提交中…" : "开始注册"), 9, On)
				]), g("p", kn, [
					De.value ? (n(), k("span", {
						key: 0,
						id: "registration-launch-hint",
						class: m(["registration-hint-badge", { "registration-warning": Ee.value }]),
						role: "status"
					}, S(De.value), 3)) : u("", !0),
					b(v).metaError ? (n(), k("button", {
						key: 1,
						type: "button",
						class: "ui-link",
						"data-registration-source-retry": "",
						onClick: i[4] ||= (e) => b(f).ensureMeta(!0)
					}, "重试")) : u("", !0),
					g("span", An, S(Ae.value), 1)
				])], 32)]),
				fe.value ? (n(), h(an, {
					key: 0,
					batch: b(v).batch,
					batches: b(v).batches,
					"batch-id": b(v).batchId,
					"refresh-generation": b(v).batchRefreshGeneration,
					active: b(f).active.value,
					loading: b(v).loading,
					error: b(v).error,
					actions: b(f).batchActions.value,
					mutating: Object.keys(b(v).pendingActions).length > 0,
					"status-label": Pe,
					"source-label": Ne,
					"driver-label": Me,
					"read-progress": b(f).readBatchProgress,
					onSelect: Ke,
					onRefresh: i[5] ||= (e) => b(f).load(),
					onBatchAction: i[6] ||= (e) => Q(e),
					onRetry: i[7] ||= (e) => Q("retry", e),
					onLog: b(f).openLog,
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
				])) : u("", !0)
			], 512), [[E, fe.value]]),
			a(g("section", jn, [
				g("div", Mn, [g("div", Nn, [
					g("span", Pn, "共 " + S(b(v).total.toLocaleString()) + " 条任务", 1),
					q.value.size ? (n(), k("span", Fn, "已选 " + S(q.value.size) + " 项", 1)) : u("", !0),
					c(ee, {
						items: _e.value,
						onRemove: i[9] ||= (e) => Z(e, "")
					}, null, 8, ["items"])
				]), g("div", In, [
					g("div", Ln, [
						g("button", {
							type: "button",
							class: m(["ui-button registration-toolbar-bulk", { "is-idle": !q.value.size }]),
							onClick: i[10] ||= (e) => Q("retryBulk"),
							disabled: !q.value.size
						}, "重试", 10, Rn),
						g("button", {
							type: "button",
							class: m(["ui-button ui-button--danger registration-toolbar-bulk", { "is-idle": !q.value.size }]),
							onClick: i[11] ||= (e) => Q("deleteBulk"),
							disabled: !q.value.size
						}, "删除", 10, zn),
						g("button", {
							type: "button",
							class: "ui-button",
							onClick: i[12] ||= (e) => Q("cancelAll")
						}, "取消排队"),
						g("button", {
							type: "button",
							class: "ui-button ui-refresh-button",
							disabled: b(v).loading,
							onClick: He
						}, S(b(v).loading ? "刷新中…" : "刷新"), 9, Bn)
					]),
					g("button", {
						type: "button",
						class: "ui-link",
						"aria-label": "恢复注册任务列宽",
						onClick: D
					}, "恢复列宽"),
					g("span", Vn, [c(we, {
						values: he.value,
						sources: Ce.value,
						open: X.value === "all",
						"onUpdate:open": i[13] ||= (e) => X.value = e ? "all" : null,
						onChange: Z
					}, null, 8, [
						"values",
						"sources",
						"open"
					])]),
					_e.value.length ? (n(), k("button", {
						key: 0,
						type: "button",
						class: "ui-link",
						onClick: Ve
					}, "清除筛选")) : u("", !0)
				])]),
				b(v).error ? (n(), k("div", Hn, [j(S(b(v).error) + " ", 1), g("button", {
					type: "button",
					class: "ui-link",
					onClick: He
				}, "重试")])) : u("", !0),
				g("div", Un, [g("table", {
					class: "ui-table ui-table--sticky-end registration-table",
					style: T({ "--ui-table-width": `${b(C).total.value}px` })
				}, [
					g("colgroup", null, [(n(!0), k(p, null, o(b(C).widths.value, (e, t) => (n(), k("col", {
						key: t,
						style: T({ width: `${e}px` })
					}, null, 4))), 128))]),
					g("thead", null, [g("tr", null, [(n(), k(p, null, o(A, (e, t) => g("th", {
						key: e.label,
						class: m({ "ui-col-check": t === 0 })
					}, [t === 0 ? (n(), k("input", {
						key: 0,
						type: "checkbox",
						"aria-label": "选择本页可操作任务",
						onChange: Ue
					}, null, 32)) : e.filter ? (n(), h(we, {
						key: 1,
						column: e.filter,
						values: he.value,
						sources: Ce.value,
						open: X.value === e.filter,
						"onUpdate:open": (t) => X.value = t ? e.filter : null,
						onChange: Z
					}, null, 8, [
						"column",
						"values",
						"sources",
						"open",
						"onUpdate:open"
					])) : (n(), k("span", Wn, S(e.label), 1)), t < A.length - 1 ? (n(), h(ne, {
						key: 3,
						label: e.label,
						onStart: (e) => b(C).resize(t, e),
						onNudge: (e) => b(C).resizeWithKeyboard(t, e)
					}, null, 8, [
						"label",
						"onStart",
						"onNudge"
					])) : u("", !0)], 2)), 64))])]),
					g("tbody", null, [me.value.length ? u("", !0) : (n(), h(re, {
						key: 0,
						colspan: 11,
						loading: b(v).loading,
						"loading-title": "正在加载任务…",
						title: "暂无匹配任务"
					}, null, 8, ["loading"])), (n(!0), k(p, null, o(me.value, (e) => (n(), k("tr", {
						key: String(e.id),
						class: m({ "is-selected": q.value.has(String(e.id)) })
					}, [
						g("td", Gn, [g("input", {
							type: "checkbox",
							"aria-label": `选择任务 ${e.id}`,
							checked: q.value.has(String(e.id)),
							disabled: ["running", "stopping"].includes(String(e.status)),
							onChange: (t) => We(e.id, t)
						}, null, 40, Kn)]),
						g("td", null, [c(M, {
							text: `#${e.id}`,
							secondary: e.parent_job_id ? `↳ #${e.parent_job_id}` : void 0
						}, null, 8, ["text", "secondary"])]),
						g("td", qn, [c(M, {
							text: String(e.email || "—"),
							title: e.email ? String(e.email) : void 0
						}, null, 8, ["text", "title"])]),
						g("td", null, [c(M, { text: Ne(e.email_source) }, null, 8, ["text"])]),
						g("td", null, [c(M, { text: Me(e.registration_driver) }, null, 8, ["text"])]),
						g("td", null, [c(M, {
							text: Ge(e),
							secondary: String(e.proxy_status || "")
						}, null, 8, ["text", "secondary"])]),
						g("td", null, [g("span", {
							class: m(["ui-badge registration-status-badge", `ui-badge--${Fe(e)}`]),
							title: Pe(e.debug_state === "paused" ? "debug_paused" : e.display_status || e.status)
						}, S(Pe(e.debug_state === "paused" ? "debug_paused" : e.display_status || e.status)), 11, Jn)]),
						g("td", null, [c(M, {
							class: "ui-time",
							text: b(le)(e.started_at).text,
							secondary: b(le)(e.started_at).secondary,
							title: b(Y)(e.started_at)
						}, null, 8, [
							"text",
							"secondary",
							"title"
						])]),
						g("td", null, [c(M, {
							class: "ui-time",
							text: b(le)(e.completed_at).text,
							secondary: b(le)(e.completed_at).secondary,
							title: b(Y)(e.completed_at)
						}, null, 8, [
							"text",
							"secondary",
							"title"
						])]),
						g("td", null, [e.error_message || e.error_info || ve(e) ? (n(), h(ie, {
							key: 0,
							"data-registration-result": "",
							label: ye(e),
							secondary: ve(e)?.secondary,
							title: String(e.error_message || ye(e)),
							tone: ve(e)?.tone || "danger"
						}, {
							details: r(() => [g("p", null, S(e.error_message || ye(e)), 1), e.error_info && !ve(e) ? (n(), k("p", Yn, S(e.error_info), 1)) : u("", !0)]),
							_: 2
						}, 1032, [
							"label",
							"secondary",
							"title",
							"tone"
						])) : (n(), h(M, {
							key: 1,
							text: "—"
						}))]),
						g("td", Xn, [g("div", Zn, [
							g("button", {
								type: "button",
								class: "ui-link",
								onClick: (t) => b(f).openLog(e.id)
							}, "日志", 8, Qn),
							e.manual_otp_required && e.status === "running" ? (n(), k(p, { key: 0 }, [a(g("input", {
								"onUpdate:modelValue": (t) => J.value[String(e.id)] = t,
								class: "registration-otp-input",
								placeholder: "邮箱验证码"
							}, null, 8, $n), [[w, J.value[String(e.id)]]]), g("button", {
								type: "button",
								class: "ui-button registration-otp-btn",
								onClick: (t) => Je(e)
							}, "提交验证码", 8, er)], 64)) : u("", !0),
							[
								"pending",
								"running",
								"stopping"
							].includes(String(e.status)) ? (n(), k("button", {
								key: 1,
								type: "button",
								class: "ui-link ui-link--danger",
								onClick: (t) => Q("stop", e)
							}, "停止", 8, tr)) : u("", !0),
							e.retryable ? (n(), k("button", {
								key: 2,
								type: "button",
								class: "ui-link",
								onClick: (t) => Q("retry", e)
							}, "重试", 8, nr)) : u("", !0),
							g("button", {
								type: "button",
								class: "ui-link ui-link--danger",
								disabled: ["running", "stopping"].includes(String(e.status)),
								onClick: (t) => Q("delete", e)
							}, "删除", 8, rr)
						])])
					], 2))), 128))])
				], 4)]),
				c(de, {
					label: "注册任务分页",
					page: G.value,
					size: K.value,
					total: b(v).total,
					busy: b(v).loading,
					"onUpdate:page": i[14] ||= (e) => {
						G.value = e, b(f).load(qe());
					},
					"onUpdate:size": i[15] ||= (e) => {
						K.value = e, G.value = 1, b(f).load(qe());
					}
				}, null, 8, [
					"page",
					"size",
					"total",
					"busy"
				])
			], 512), [[E, pe.value]]),
			g("dialog", {
				ref_key: "logDialog",
				ref: N,
				class: "registration-dialog registration-log-dialog",
				"aria-labelledby": "registration-log-title",
				onCancel: i[19] ||= y((...e) => b(f).closeDetail && b(f).closeDetail(...e), ["prevent"]),
				onClose: i[20] ||= (...e) => b(f).closeDetail && b(f).closeDetail(...e),
				onClick: ze
			}, [g("header", null, [g("div", ir, [g("h2", ar, "任务 #" + S(b(v).detail.id) + " 日志", 1), b(v).detail.job ? (n(), k(p, { key: 0 }, [b(v).detail.job.email ? (n(), k("span", {
				key: 0,
				class: "registration-dialog-email",
				title: String(b(v).detail.job.email)
			}, S(b(v).detail.job.email), 9, or)) : u("", !0), g("span", { class: m(["ui-badge registration-status-badge", `ui-badge--${Fe(b(v).detail.job)}`]) }, S(Pe(b(v).detail.job.debug_state === "paused" ? "debug_paused" : b(v).detail.job.display_status || b(v).detail.job.status)), 3)], 64)) : u("", !0)]), g("button", {
				type: "button",
				class: "ui-button registration-dialog-close",
				onClick: i[16] ||= (...e) => b(f).closeDetail && b(f).closeDetail(...e)
			}, "关闭")]), g("div", sr, [
				b(v).detail.loading ? (n(), k("p", cr, "加载中…")) : u("", !0),
				b(v).detail.error ? (n(), k("p", lr, S(b(v).detail.error), 1)) : u("", !0),
				["ready", "stale"].includes(b(v).detail.job?.diagnostic_state) ? (n(), h(ce, {
					key: 2,
					diagnostic: b(v).detail.job.diagnostic,
					state: b(v).detail.job.diagnostic_state,
					revision: b(v).detail.job.diagnostic_revision,
					raw: b(v).detail.job.error_message,
					onChild: i[17] ||= (t, n) => e.deps.openTask?.(t, n)
				}, null, 8, [
					"diagnostic",
					"state",
					"revision",
					"raw"
				])) : u("", !0),
				g("pre", ur, S(b(v).detail.log || "（暂无日志）"), 1),
				b(v).detail.debug?.enabled ? (n(), k("div", dr, [
					i[27] ||= g("strong", null, "网络调试", -1),
					g("div", fr, [
						g("button", {
							type: "button",
							class: "ui-button",
							disabled: b(v).detail.comparing,
							onClick: Ye
						}, "与同批成功任务对比", 8, pr),
						g("a", {
							class: "ui-link",
							href: `/api/jobs/${b(v).detail.id}/debug/har`,
							download: ""
						}, "下载脱敏 HAR", 8, mr),
						g("button", {
							type: "button",
							class: "ui-button ui-button--primary",
							onClick: i[18] ||= (e) => b(f).action(`/api/jobs/${b(v).detail.id}/debug/release`, { action: "finish" })
						}, "结束调试并收口")
					]),
					b(v).detail.comparison ? (n(), k("pre", hr, S(typeof b(v).detail.comparison == "object" ? JSON.stringify(b(v).detail.comparison, null, 2) : b(v).detail.comparison), 1)) : u("", !0),
					b(v).detail.compareError ? (n(), k("p", gr, S(b(v).detail.compareError), 1)) : u("", !0)
				])) : u("", !0),
				b(v).detail.diagnostics?.captured ? (n(), k("div", _r, [
					i[29] ||= g("strong", null, "失败诊断", -1),
					b(v).detail.diagnostics.screenshot_url ? (n(), k("a", {
						key: 0,
						class: "ui-link",
						href: String(b(v).detail.diagnostics.screenshot_url),
						target: "_blank",
						rel: "noopener"
					}, "打开失败截图", 8, vr)) : u("", !0),
					g("details", yr, [i[28] ||= g("summary", null, "完整诊断证据", -1), g("pre", null, S(typeof b(v).detail.diagnostics == "object" ? JSON.stringify(b(v).detail.diagnostics, null, 2) : b(v).detail.diagnostics), 1)])
				])) : u("", !0)
			])], 544)
		], 8, bn));
	}
});
// src/registration.ts
function xr(e, t = {}) {
	let n = C(br, { deps: {
		...t,
		api: t.api || sn()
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
export { xr as mountRegistration };
