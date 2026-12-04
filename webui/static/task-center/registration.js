import { C as e, F as t, G as n, H as r, K as i, L as a, M as o, Q as s, S as c, V as l, _ as u, a as d, c as f, d as p, dt as m, et as h, ft as g, g as _, h as v, i as y, j as b, l as x, lt as S, m as C, n as w, o as T, s as E, st as D, t as O, v as k, w as A, x as j } from "./_plugin-vue_export-helper-CXUAgC44.js";
import { n as M, r as N, t as ee } from "./ListFilterSummary-B426B2H-.js";
import { n as te, t as ne } from "./ColumnResizer-BunlyHKJ.js";
import { t as re } from "./TableState-BUxNA1sS.js";
import { t as ie } from "./ListResult-CVo7dUoj.js";
import { n as P, r as ae } from "./client-B5R_MNgP.js";
import { t as oe } from "./errorLabels-BxyuvYOF.js";
import { S as F, V as se, _ as I, a as L, b as R, h as z, j as B, n as V, o as H, r as U, s as W, t as ce, v as G, w as K, x as q, y as J } from "./DiagnosticPanel-DMrhFKAc.js";
import { n as Y, t as le } from "./time-DOD6oyhP.js";
import { t as ue } from "./useNativeDialog-CdQpH_-z.js";
import { t as de } from "./ListPagination-B7lawqfH.js";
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
], Se = { class: "list-filter-actions" }, Ce = ["disabled"], we = /*#__PURE__*/ O(/* @__PURE__ */ e({
	__name: "RegistrationFilters",
	props: {
		column: {},
		values: {},
		sources: {},
		open: { type: Boolean }
	},
	emits: ["update:open", "change"],
	setup(e, { emit: r }) {
		let o = {
			id: "ID",
			email: "邮箱",
			email_source: "邮箱来源",
			status: "状态",
			proxy: "代理",
			error: "错误",
			date_from: "开始日期",
			date_to: "截止日期"
		}, s = e, c = r, m = h("email"), y = l(), b = C(() => s.column || m.value), S = C(() => s.values[b.value]), w = C(() => [.../* @__PURE__ */ new Set([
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
		})[e] || e, E = C(() => b.value === "email_source" ? [{
			value: "",
			label: "全部邮箱来源"
		}, ...s.sources.map((e) => ({
			value: e.value,
			label: e.label || e.value
		}))] : b.value === "status" ? [{
			value: "",
			label: "全部状态"
		}, ...w.value.map((e) => ({
			value: e,
			label: T(e)
		}))] : []);
		function O(e) {
			c("change", b.value, e);
		}
		function A(e, t) {
			t.detail <= 0 || (O(e), c("update:open", !1));
		}
		function M() {
			O(""), c("update:open", !1);
		}
		return (r, s) => (t(), _(N, {
			label: e.column ? o[e.column] : "注册任务",
			"trigger-label": e.column ? o[e.column] : "筛选",
			active: e.column ? !!e.values[e.column] : Object.values(e.values).some(Boolean),
			summary: S.value,
			open: e.open,
			"onUpdate:open": s[4] ||= (e) => c("update:open", e)
		}, {
			default: n(() => [v("div", X, [
				e.column ? u("", !0) : (t(), k("label", he, [s[5] ||= j("筛选列", -1), i(v("select", {
					"onUpdate:modelValue": s[0] ||= (e) => m.value = e,
					"aria-label": "选择注册任务筛选列"
				}, [(t(), k(p, null, a(o, (e, t) => v("option", {
					key: t,
					value: t
				}, g(e), 9, ge)), 64))], 512), [[d, m.value]])])),
				b.value === "email_source" || b.value === "status" ? (t(), k("div", _e, [v("span", Z, g(o[b.value]), 1), v("div", {
					class: "list-filter-options",
					role: "radiogroup",
					"aria-label": `筛选${o[b.value]}值`
				}, [(t(!0), k(p, null, a(E.value, (e) => (t(), k("label", {
					key: e.value,
					class: "list-filter-option"
				}, [v("input", {
					type: "radio",
					name: `${D(y)}-${b.value}`,
					value: e.value,
					checked: S.value === e.value,
					onChange: (t) => O(e.value),
					onClick: (t) => A(e.value, t)
				}, null, 40, ye), v("span", null, g(e.label), 1)]))), 128))], 8, ve)])) : (t(), k("label", be, [j(g(o[b.value]) + " ", 1), v("input", {
					type: b.value.startsWith("date_") ? "date" : "search",
					value: S.value,
					"aria-label": `筛选${o[b.value]}值`,
					onChange: s[1] ||= (e) => O(e.target.value),
					onKeydown: s[2] ||= f(x((e) => {
						O(e.target.value), c("update:open", !1);
					}, ["prevent"]), ["enter"])
				}, null, 40, xe)])),
				v("div", Se, [v("button", {
					type: "button",
					disabled: !S.value,
					onClick: M
				}, "清除此列", 8, Ce), v("button", {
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
}, it = /* @__PURE__ */ e({
	__name: "RegistrationProgress",
	props: {
		job: {},
		active: { type: Boolean },
		inline: { type: Boolean },
		focusFailure: { type: Boolean }
	},
	emits: ["log", "child"],
	setup(e, { emit: n }) {
		let r = e, i = n, o = C(() => r.job?.progress?.diagnostic_state ? r.job.progress : r.job), s = C(() => {
			let e = [
				r.job?.progress,
				r.job?.progress_snapshot,
				r.job?.progress_v2
			].find((e) => Array.isArray(e?.main_steps))?.main_steps || Object.entries(r.job?.progress_steps || {}).map(([e, t]) => ({
				id: e,
				...t
			}));
			return W(e.map((e, t) => ({
				...e,
				id: String(e.id || e.step_id || e.key || `step-${t + 1}`),
				label: e.label || e.name || e.id || e.step_id
			})));
		}), l = h(), d = h(), f = h(), y = C(() => {
			if (!r.inline) return;
			if (f.value) return s.value.find((e) => R(e) === f.value);
			if (!r.focusFailure) return;
			let e = String(z(r.job?.progress?.failure).step_id || "");
			return s.value.find((t) => R(t) === e) || s.value.find((e) => F(e) === "failed");
		});
		function b(e) {
			r.inline ? f.value = R(e) : i("log", R(e));
		}
		ue(d, () => !!l.value && r.active, () => r.active);
		let w = (e) => B(J(e)), T = C(() => {
			let e = s.value.length;
			return e <= 1 ? 1 : e === 2 ? 2 : e === 3 || e === 6 ? 3 : e === 4 || e === 7 || e === 8 ? 4 : 5;
		});
		function E(e) {
			let t = [];
			return e.depends_on?.length && t.push("前置：" + e.depends_on.map((e) => {
				let t = s.value.find((t) => t.id === e || R(t) === e);
				return t ? q(t) : e;
			}).join("、")), e.execution?.condition?.label && t.push("条件：" + e.execution.condition.label), e.execution?.parallel_group && t.push("并行：" + e.execution.parallel_group), t.join(" · ");
		}
		function O(e) {
			let t = d.value;
			if (!t || e.target !== t) return;
			let n = t.getBoundingClientRect();
			(e.clientX < n.left || e.clientX > n.right || e.clientY < n.top || e.clientY > n.bottom) && (l.value = void 0);
		}
		function A(e) {
			let t = z(e.debug_pause);
			return t.state === "paused" ? `调试暂停 · 等待结束调试${t.paused_at ? ` · 暂停于 ${Y(t.paused_at)}` : " · 暂停时间未记录"}${t.hold_until ? ` · 保留至 ${Y(t.hold_until)}` : ""}` : "";
		}
		function j(e) {
			let t = e.attempts || [], n = e.children || [], i = (e) => e.raw_stage_label || n.find((t) => t.id === e.raw_stage)?.label || e.raw_stage || "阶段", a = [...new Set(t.map(i))];
			return [
				`${q(e)} · ${H(e)}`,
				A(e),
				e.reason || e.message || "",
				`开始：${Y(e.started_at)}`,
				`结束：${Y(e.completed_at)}`,
				`耗时：${w(e)}`,
				a.length ? `已记录阶段：${a.join("、")}` : "",
				n.length ? `子步骤（${n.length}）` : "",
				...n.map((e) => `${q(e)} · ${H(e)} · ${w(e)}${e.reason || e.message ? `\n${e.reason || e.message}` : ""}`),
				t.length ? `阶段事件（${t.length} 条）` : "",
				...t.map((e, t) => `${t + 1}. ${i(e)} · ${I(e.display_status || e.state)}${e.created_at ? ` · ${Y(e.created_at)}` : e.event_time_known === !1 ? " · 发生时间未记录" : ""}${e.message ? `\n${e.message}` : ""}`),
				r.inline ? "点击步骤查看阶段摘要" : "点击步骤查看对应日志"
			].filter(Boolean).join("\n");
		}
		return (n, r) => (t(), k("div", Te, [
			["ready", "stale"].includes(o.value?.diagnostic_state) ? (t(), _(ce, {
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
			])) : u("", !0),
			s.value.length ? (t(), k("div", Ee, [e.inline ? (t(), k("h3", De, "执行阶段")) : u("", !0), r[6] ||= v("p", { class: "registration-step-note" }, "按首次记录排列，不代表固定执行顺序", -1)])) : u("", !0),
			s.value.length ? (t(), k("ul", {
				key: 2,
				class: S(["registration-steps", `is-count-${s.value.length === 1 ? "1" : s.value.length === 2 ? "2" : "many"}`]),
				style: m({ "--reg-step-cols": T.value }),
				"aria-label": "注册执行阶段，排列不代表固定顺序"
			}, [(t(!0), k(p, null, a(s.value, (n) => (t(), k("li", {
				key: D(R)(n),
				class: S([`is-${D(F)(n)}`, { "is-inspected": y.value === n }])
			}, [v("button", {
				type: "button",
				title: j(n),
				"aria-pressed": e.inline ? y.value === n : void 0,
				onClick: (e) => b(n)
			}, [
				v("strong", ke, [D(F)(n) === "success" || D(F)(n) === "recovered" ? (t(), k("span", Ae, "✓")) : [
					"failed",
					"request_unknown",
					"manual_reconcile",
					"password_confirmation_pending"
				].includes(D(F)(n)) ? (t(), k("span", je, "!")) : [
					"running",
					"active",
					"queued",
					"waiting",
					"awaiting_confirmation"
				].includes(D(F)(n)) ? (t(), k("span", Me)) : [
					"stopped",
					"interrupted",
					"debug_paused",
					"attention_required",
					"partial_success",
					"unconfirmed",
					"record_incomplete",
					"deferred"
				].includes(D(F)(n)) ? (t(), k("span", Ne)) : (t(), k("span", Pe)), v("span", Fe, g(D(q)(n)), 1)]),
				v("span", Ie, [v("small", Le, g(D(H)(n)), 1), v("small", Re, "耗时 " + g(w(n)), 1)]),
				(t(!0), k(p, null, a(D(L)(n), (e) => (t(), k("small", {
					key: e,
					class: "registration-step-marker"
				}, g(e), 1))), 128)),
				A(n) ? (t(), k("small", ze, g(A(n)), 1)) : u("", !0),
				E(n) ? (t(), k("span", Be, g(E(n)), 1)) : u("", !0)
			], 8, Oe), e.inline ? u("", !0) : (t(), k("button", {
				key: 0,
				type: "button",
				"aria-label": `查看${D(q)(n)}的关系与证据`,
				onClick: (e) => l.value = n
			}, "详情", 8, Q))], 2))), 128))], 6)) : u("", !0),
			y.value ? (t(), k("div", {
				key: 3,
				class: "registration-stage-selected",
				"data-tone": D(F)(y.value)
			}, [v("div", He, [v("div", Ue, [v("strong", null, g(D(q)(y.value)), 1), v("span", We, " · " + g(D(H)(y.value)), 1)]), y.value.reason || y.value.message ? (t(), k("p", Ge, g(y.value.reason || y.value.message), 1)) : e.focusFailure && D(R)(y.value) === D(z)(e.job.progress?.failure).step_id && D(z)(e.job.progress?.failure).message ? (t(), k("p", Ke, g(D(z)(e.job.progress?.failure).message), 1)) : u("", !0)]), v("div", qe, [v("button", {
				type: "button",
				class: "registration-stage-btn-detail",
				"aria-label": `查看${D(q)(y.value)}的关系与证据`,
				onClick: r[1] ||= (e) => l.value = y.value
			}, "阶段详情", 8, Je), v("button", {
				type: "button",
				class: "registration-stage-btn-log",
				onClick: r[2] ||= (e) => i("log", D(R)(y.value))
			}, "阶段日志")])], 8, Ve)) : s.value.length ? u("", !0) : (t(), k("p", Ye, "暂无阶段记录，可查看任务日志。")),
			s.value.length ? (t(), k("details", Xe, [r[7] ||= v("summary", null, "依赖与执行记录", -1), v("div", Ze, [(t(!0), k(p, null, a(s.value, (e) => (t(), k("div", {
				key: D(R)(e),
				class: "registration-relations-item"
			}, [v("div", Qe, [v("strong", null, g(D(q)(e)), 1), v("span", $e, g(D(H)(e)), 1)]), c(U, {
				step: e,
				siblings: s.value
			}, null, 8, ["step", "siblings"])]))), 128))])])) : u("", !0),
			v("dialog", {
				ref_key: "dialog",
				ref: d,
				class: "registration-dialog registration-step-dialog",
				"aria-label": "注册步骤关系与证据",
				onCancel: r[4] ||= x((e) => l.value = void 0, ["prevent"]),
				onClose: r[5] ||= (e) => l.value = void 0,
				onClick: O
			}, [v("header", null, [v("div", et, [v("h3", null, g(l.value ? D(q)(l.value) : "步骤详情"), 1), l.value ? (t(), k("span", {
				key: 0,
				class: "registration-dialog-pill",
				"data-tone": D(F)(l.value)
			}, g(D(H)(l.value)), 9, tt)) : u("", !0)]), v("button", {
				type: "button",
				class: "ui-button registration-dialog-close",
				onClick: r[3] ||= (e) => l.value = void 0
			}, "关闭")]), v("div", nt, [l.value && A(l.value) ? (t(), k("p", rt, g(A(l.value)), 1)) : u("", !0), l.value ? (t(), _(V, {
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
}, an = /* @__PURE__ */ e({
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
	setup(e, { emit: n }) {
		let i = e, o = n, s = [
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
		], l = h("all"), d = h(null), f = h(!1), _ = C(() => i.batch?.items || []), y = C(() => i.batch && !i.batches.some((e) => String(e.batch_id) === String(i.batch?.batch_id)) ? [i.batch, ...i.batches] : i.batches), x = (e) => e.display_status || e.status || "";
		function S(e) {
			let t = x(e);
			return t === "success" || t === "failed" ? t : ["running", "stopping"].includes(t) ? "running" : [
				"pending",
				"queued",
				"waiting"
			].includes(t) ? "queued" : "other";
		}
		let w = C(() => {
			let e = {
				all: _.value.length,
				success: 0,
				failed: 0,
				running: 0,
				queued: 0,
				other: 0
			};
			for (let t of _.value) e[S(t)]++;
			return e;
		}), T = C(() => s.filter((e) => e.key !== "other" || w.value.other || l.value === "other")), E = C(() => l.value === "all" ? _.value : _.value.filter((e) => S(e) === l.value)), O = C(() => E.value.find((e) => String(e.id) === d.value)), A = h(), M = h(""), N, ee = C(() => {
			let e = w.value;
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
			let r = (t ? Date.parse(K(t)) : n ?? NaN) - Date.parse(K(e));
			return Number.isFinite(r) && r >= 0 ? B(r) : "";
		}, ne = C(() => te(i.batch?.started_at, i.batch?.completed_at)), re = (e) => e.toLocaleString("zh-CN"), ie = (e) => z(z(e.progress).failure), ae = C(() => {
			let e = Date.now();
			return E.value.map((t) => {
				let n = S(t), r = n === "running";
				return {
					job: t,
					tone: n,
					result: I(t, n),
					identity: [
						`#${t.id}`,
						t.email_source && i.sourceLabel(t.email_source),
						t.registration_driver && i.driverLabel(t.registration_driver),
						typeof t.retry_count == "number" && `人工重试 ${t.retry_count} 次`
					].filter(Boolean).join(" · "),
					elapsed: te(t.started_at, t.completed_at, r ? e : void 0),
					started: F(t.started_at),
					completed: F(t.completed_at)
				};
			});
		});
		function F(e) {
			if (!e || !Number.isFinite(Date.parse(e))) return null;
			let { text: t, secondary: n } = le(e);
			return {
				label: n ? `${t.slice(5)} ${n}` : t,
				full: n ? `${t} ${n}` : t
			};
		}
		function I(e, t) {
			let n = se({
				...e,
				task_type: "registration"
			});
			if (n) return [n.label, n.secondary].filter(Boolean).join(" · ");
			if (t === "failed" || x(e) === "partial_success") {
				let t = e.error_info ? oe(z(e.error_info)) : "", n = K(ie(e).label);
				return t && t !== "执行异常" ? t : n && Array.from(n).length <= 10 ? n : t || "执行异常";
			}
			return t === "running" || t === "queued" ? K(z(z(e.progress).current).label) : "";
		}
		function L(e) {
			return e.debug_state === "paused" ? "调试暂停" : i.statusLabel(e.display_status || x(e));
		}
		function R(e) {
			if (e && typeof e == "object") return !0;
			if (typeof e != "string") return !1;
			let t = e.trim();
			return t.startsWith("{") && t.endsWith("}") || t.startsWith("[") && t.endsWith("]") || t.length > 140 || t.includes("\n");
		}
		function V(e) {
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
		function H(e) {
			let t = e.status_counts || {}, n = Number(t.running || 0) + Number(t.stopping || 0), r = Number(t.pending || 0), i = e.created_at ? Y(e.created_at).replace(/:\d{2}$/, "") : String(e.batch_id), a = Number(t.partial_success || 0);
			return `${i} · ${n || r ? `运行 ${n} / 等待 ${r}` : [
				`成功 ${t.success || 0}`,
				...a ? [`部分 ${a}`] : [],
				`失败 ${t.failed || 0}`
			].join(" / ")}`;
		}
		function U(e) {
			l.value = e, d.value = null, f.value = !1, e === "failed" && E.value.length === 1 && (d.value = String(E.value[0].id), f.value = !0);
		}
		function W(e) {
			let t = String(e.id);
			d.value = d.value === t ? null : t, f.value = d.value !== null && S(e) === "failed";
		}
		function ce() {
			N?.abort(), N = void 0, A.value = void 0, M.value = "";
		}
		let q = (e) => String(e?.operation_run_id ?? "");
		async function J(e) {
			if (N || !i.active) return;
			let t = new AbortController();
			N = t, M.value = "";
			try {
				let n = await i.readProgress(e.id, t.signal);
				if (t.signal.aborted) return;
				if (!n.ok || !n.job || String(n.job.id) !== String(e.id) || !Array.isArray(z(n.job.progress).main_steps)) throw Error("阶段详情读取失败，请重试");
				if (q(e) && q(e) !== q(n.job)) throw Error("当前执行已更新，请刷新批次后重试");
				A.value = n.job;
			} catch (e) {
				!t.signal.aborted && !P(e) && (M.value = e instanceof Error ? e.message : "阶段详情读取失败，请重试");
			} finally {
				N === t && (N = void 0);
			}
		}
		return r(() => i.batchId, () => U("all")), r([
			() => i.active,
			() => i.batchId,
			O,
			() => i.refreshGeneration
		], ([e, t, n, r], [, a, o, s]) => {
			if (!e || !n) {
				ce(), e && i.batch && d.value !== null && (d.value = null, f.value = !1);
				return;
			}
			let c = t !== a || String(n.id) !== String(o?.id) || q(n) !== q(o) || x(n) !== (o && x(o)), l = r !== s;
			(c || l) && ce(), (c || l || !A.value && !M.value || S(n) === "running") && J(n);
		}), b(ce), (n, r) => (t(), k("section", {
			class: "registration-batch",
			"aria-labelledby": "registration-batch-title",
			"aria-busy": e.loading
		}, [
			v("header", ot, [v("div", null, [v("div", st, [
				r[6] ||= v("h2", { id: "registration-batch-title" }, "任务批次进度", -1),
				e.batch ? (t(), k("span", {
					key: 0,
					class: "registration-state",
					"data-tone": ee.value.tone
				}, g(ee.value.label), 9, ct)) : u("", !0),
				e.batch?.projection_delayed ? (t(), k("span", lt, "进度同步中")) : u("", !0)
			]), e.batch ? (t(), k("p", ut, [
				v("span", null, g(re(e.batch.total ?? w.value.all)) + " 个任务", 1),
				e.batch.workers ? (t(), k("span", dt, "并发 " + g(e.batch.workers), 1)) : u("", !0),
				ne.value ? (t(), k("span", ft, "批次耗时 " + g(ne.value), 1)) : u("", !0)
			])) : u("", !0)]), y.value.length ? (t(), k("div", pt, [
				v("select", {
					value: e.batchId,
					"aria-label": "选择任务批次",
					onChange: r[0] ||= (e) => o("select", e.target.value)
				}, [(t(!0), k(p, null, a(y.value, (e) => (t(), k("option", {
					key: String(e.batch_id),
					value: String(e.batch_id)
				}, g(H(e)), 9, ht))), 128))], 40, mt),
				e.actions.stopBatch ? (t(), k("button", {
					key: 0,
					type: "button",
					disabled: e.mutating,
					onClick: r[1] ||= (e) => o("batchAction", "stopBatch")
				}, "停止运行", 8, gt)) : u("", !0),
				e.actions.cancelBatch ? (t(), k("button", {
					key: 1,
					type: "button",
					disabled: e.mutating,
					onClick: r[2] ||= (e) => o("batchAction", "cancelBatch")
				}, "取消排队", 8, _t)) : u("", !0),
				e.actions.retryBatch ? (t(), k("button", {
					key: 2,
					type: "button",
					disabled: e.mutating,
					onClick: r[3] ||= (e) => o("batchAction", "retryBatch")
				}, "重跑失败", 8, vt)) : u("", !0)
			])) : u("", !0)]),
			e.error ? (t(), k("div", yt, [j(g(e.error) + " ", 1), v("button", {
				type: "button",
				onClick: r[4] ||= (e) => o("refresh")
			}, "刷新批次")])) : !e.batch || !_.value.length ? (t(), k("p", bt, g(e.loading ? "正在读取任务批次…" : "暂无注册任务批次"), 1)) : u("", !0),
			e.batch && w.value.all ? (t(), k(p, { key: 2 }, [
				v("div", xt, [(t(!0), k(p, null, a(T.value.slice(1), (e) => (t(), k("span", {
					key: e.key,
					"data-tone": e.key,
					style: m({ flexGrow: w.value[e.key] })
				}, null, 12, St))), 128))]),
				v("div", Ct, [(t(!0), k(p, null, a(T.value, (e) => (t(), k("button", {
					key: e.key,
					type: "button",
					"data-batch-filter": e.key,
					"aria-pressed": l.value === e.key,
					onClick: (t) => U(e.key)
				}, [e.key === "all" ? u("", !0) : (t(), k("span", {
					key: 0,
					class: "registration-status-dot",
					"data-tone": e.key,
					"aria-hidden": "true"
				}, null, 8, Tt)), j(g(e.label) + " " + g(re(w.value[e.key])), 1)], 8, wt))), 128))]),
				(t(!0), k(p, null, a(ae.value, ({ job: n, tone: i, result: s, identity: l, elapsed: m, started: h, completed: _ }) => (t(), k("article", {
					key: String(n.id),
					class: "registration-batch-card",
					"data-tone": i
				}, [v("div", Dt, [
					v("div", Ot, [v("strong", null, g(n.email || ([
						"pending",
						"queued",
						"waiting"
					].includes(x(n)) ? "等待执行…" : "准备邮箱中…")), 1), v("small", null, g(l), 1)]),
					v("div", kt, [v("span", {
						class: "registration-state",
						"data-tone": i
					}, g(L(n)), 9, At), s ? (t(), k("small", jt, g(s), 1)) : u("", !0)]),
					m || h || _ ? (t(), k("div", Mt, [m ? (t(), k("strong", Nt, "运行耗时 " + g(m), 1)) : u("", !0), v("div", Pt, [h ? (t(), k("small", Ft, [r[7] ||= j("开始 ", -1), v("time", {
						datetime: n.started_at || void 0,
						title: h.full
					}, g(h.label), 9, It)])) : u("", !0), _ ? (t(), k("small", Lt, [r[8] ||= j("结束 ", -1), v("time", {
						datetime: n.completed_at || void 0,
						title: _.full
					}, g(_.label), 9, Rt)])) : u("", !0)])])) : u("", !0),
					v("div", zt, [
						v("button", {
							type: "button",
							"aria-label": `查看阶段 · ${n.email || `任务 #${n.id}`}`,
							"aria-expanded": d.value === String(n.id),
							"aria-controls": `registration-stages-${n.id}`,
							onClick: (e) => W(n)
						}, "阶段", 8, Bt),
						v("button", {
							type: "button",
							"aria-label": `查看日志 · ${n.email || `任务 #${n.id}`}`,
							onClick: (e) => o("log", n.id)
						}, "日志", 8, Vt),
						n.retryable ? (t(), k("button", {
							key: 0,
							type: "button",
							disabled: e.mutating,
							onClick: (e) => o("retry", n)
						}, g(n.retry_label || "重试"), 9, Ht)) : u("", !0)
					])
				]), v("div", {
					id: `registration-stages-${n.id}`,
					class: "registration-batch-evidence",
					hidden: d.value !== String(n.id),
					"data-progress-state": d.value === String(n.id) ? M.value ? "error" : A.value ? "ready" : "loading" : void 0
				}, [d.value === String(n.id) ? (t(), k(p, { key: 0 }, [M.value ? (t(), k("p", Wt, [j(g(M.value) + " ", 1), v("button", {
					type: "button",
					onClick: (e) => J(n)
				}, "重试读取", 8, Gt)])) : A.value ? u("", !0) : (t(), k("p", Kt, "正在读取阶段详情…")), A.value ? (t(), k(p, { key: 2 }, [
					c(it, {
						job: A.value,
						active: e.active,
						inline: "",
						"focus-failure": f.value,
						onLog: (e) => o("log", n.id, e),
						onChild: r[5] ||= (e, t) => o("child", e, t)
					}, null, 8, [
						"job",
						"active",
						"focus-failure",
						"onLog"
					]),
					A.value.error_message ? (t(), k("details", qt, [r[9] ||= v("summary", null, "原始错误摘要", -1), v("pre", Jt, g(V(A.value.error_message)), 1)])) : u("", !0),
					D(G)(A.value.attempts).length || D(G)(A.value.route_attempts).length ? (t(), k("details", Yt, [
						r[10] ||= v("summary", null, "尝试与线路记录", -1),
						(t(!0), k(p, null, a(D(G)(A.value.attempts), (n) => (t(), k("div", {
							key: D(K)(n.id || n.attempt_id),
							class: "registration-attempt-item"
						}, [v("span", Xt, g(e.statusLabel(n.status)), 1), R(n.error_message) ? (t(), k("pre", Zt, g(V(n.error_message)), 1)) : (t(), k("p", Qt, g(n.error_message || "已记录"), 1))]))), 128)),
						(t(!0), k(p, null, a(D(G)(A.value.route_attempts), (n) => (t(), k("div", {
							key: D(K)(n.route_attempt_no),
							class: "registration-attempt-item"
						}, [v("span", $t, "线路尝试 " + g(n.route_attempt_no || 1), 1), R(n.retry_reason) ? (t(), k("pre", en, g(V(n.retry_reason)), 1)) : (t(), k("p", tn, g(n.retry_reason || e.statusLabel(n.status)), 1))]))), 128))
					])) : u("", !0)
				], 64)) : u("", !0)], 64)) : u("", !0)], 8, Ut)], 8, Et))), 128)),
				E.value.length ? u("", !0) : (t(), k("p", nn, "没有符合条件的任务")),
				v("p", rn, "显示 " + g(re(E.value.length)) + " 条任务", 1)
			], 64)) : u("", !0)
		], 8, at));
	}
}), $ = (e, t = {}) => ae(e, t, pe), on = (e) => ({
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
function yn(e) {
	let t = e.api || sn(), n = h(!!e.visible), r = h(!document.hidden), i = !1, a = C(() => n.value && r.value && !i), o = s({
		jobs: [],
		total: 0,
		batch: null,
		batches: [],
		meta: null,
		summary: null,
		view: e.view || "launch",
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
	}), c = C(() => o.creating), l = C(() => {
		let e = o.meta?.capabilities?.features?.register;
		return o.metaError ? o.metaError : o.meta ? e?.enabled === !0 ? "" : String(e?.reason || "注册资格未确认，请刷新后重试") : o.metaError || "注册资格未确认，请刷新后重试";
	}), u = (t, n) => me(t, n, e.notify), d = 0, f = 0, p = 0, m = 0, g = 0, _ = "", v, y, x, S = !1, w, T, E, D, O, k = "", j = 0, M = 0, N = !0, ee, te = /* @__PURE__ */ new Map(), ne = 0, re = !1, ie = () => !i && r.value && o.detail.id !== null, ae = (e, t) => ie() && e === g && String(o.detail.id) === String(t);
	function oe() {
		d++, w?.controller.abort(), w = void 0, o.loading = !1;
	}
	function F() {
		oe(), p++, T?.controller.abort(), T = void 0, m++, E?.controller.abort(), E = void 0;
	}
	function se() {
		window.clearInterval(v), window.clearInterval(y), v = y = void 0;
	}
	function I() {
		if (!a.value || ne > 0) return !1;
		if (o.view === "tasks") return !0;
		let e = o.batch;
		return !e || String(e.batch_id) !== o.batchId || e.projection_delayed || re ? !0 : un.some((t) => Number(e.status_counts?.[t] || 0) > 0) || e.items.some((e) => un.includes(String(e.status || "")));
	}
	function L(e) {
		for (let t of Object.keys(mn())) {
			let n = e[t];
			if (n !== void 0) {
				if (t === "page" || t === "page_size") {
					let e = Number(n);
					Number.isSafeInteger(e) && e > 0 && (o.query[t] = t === "page_size" ? Math.min(e, 500) : e);
				} else o.query[t] = String(n);
			}
		}
		if (e.progress_batch_id !== void 0) {
			let t = gn(e.progress_batch_id);
			t !== o.batchId && (o.batchId = t, o.batch = null);
		}
	}
	function R(e = {}, n = !1) {
		if (L(e), !a.value || e.automatic && !I()) return Promise.resolve();
		let r = JSON.stringify({
			view: o.view,
			batchId: o.batchId,
			...o.query
		});
		if ((e.automatic || e.coalesce) && w?.signature === r) return w.promise;
		w?.controller.abort();
		let i = ++d, s = new AbortController(), c = o.view;
		e.automatic || f++;
		let l = f, u = !(!e.automatic && !n || _ !== r);
		o.loading = !u, !e.automatic && !n && (o.error = "");
		let p = () => a.value && i === d && c === o.view, m = (async () => {
			try {
				for (let n = 0; n < 2; n++) {
					let i = {
						paged: 1,
						...o.query,
						view: c === "tasks" ? "table" : "batch",
						progress_batch_id: o.batchId,
						refresh_generation: l
					};
					(c === "launch" || e.automatic) && (i.progress_detail = 0), c === "tasks" && e.automatic && k === r && Date.now() - j < 3e4 && (i.include_facets = 0);
					let a = await t.jobs(i, s.signal);
					if (!p()) return;
					if (Object.prototype.hasOwnProperty.call(a, "status_counts") && (o.statusCounts = a.status_counts || {}), c === "launch") {
						o.batches = a.progress_batches || [];
						let e = a.progress_batch || null;
						if (!e && o.batchId) {
							let e = gn(o.batches[0]?.batch_id);
							if (e !== o.batchId && (o.batchId = e, o.batch = null, e && !n)) continue;
						}
						!o.batchId && e?.batch_id && (o.batchId = gn(e.batch_id)), o.batch = e, o.batchRefreshGeneration = l;
					} else {
						o.total = Math.max(0, Number(a.total ?? a.items?.length ?? 0) || 0), Object.prototype.hasOwnProperty.call(a, "facets") && (o.facets = a.facets || {}, k = r, j = Date.now());
						let e = Math.max(1, Math.ceil(o.total / o.query.page_size));
						if (o.query.page > e) {
							if (o.query.page = e, !n) continue;
							throw Error("列表范围已变化，请刷新后重试");
						}
						o.jobs = a.items || [];
					}
					o.error = "", re = !1, _ = JSON.stringify({
						view: c,
						batchId: o.batchId,
						...o.query
					});
					return;
				}
			} catch (e) {
				p() && !P(e) && (o.error = hn(e));
			} finally {
				i === d && (o.loading = !1, w = void 0);
			}
		})();
		return w = {
			version: i,
			signature: r,
			promise: m,
			controller: s
		}, m;
	}
	function z(e) {
		return R({ progress_batch_id: gn(e) });
	}
	function B(e, n) {
		return t.progress(fe(e), n);
	}
	function V(e) {
		return R({
			...e,
			page: e.page ?? 1
		});
	}
	function H(e) {
		return R({ page: e });
	}
	function U(e) {
		return R({
			page: 1,
			page_size: e
		});
	}
	function W(e) {
		o.summary = e;
	}
	function ce(e) {
		o.summary = {
			...o.summary || {},
			email_supply: e || {}
		};
	}
	function G() {
		if (!a.value) return Promise.resolve();
		T?.controller.abort();
		let e = ++p, n = new AbortController(), r = (async () => {
			try {
				let r = await t.summary(n.signal);
				e === p && a.value && W(r);
			} catch (t) {
				e === p && a.value && !P(t) && ce({
					status: "error",
					reason: "本地库存读取失败，请稍后重试"
				});
			} finally {
				e === p && (T = void 0);
			}
		})();
		return T = {
			version: e,
			promise: r,
			controller: n
		}, r;
	}
	function K(e = !1) {
		if (E) return E.promise;
		if (e && (N = !0), !a.value || !N && o.meta && Date.now() - M < pn) return Promise.resolve();
		let n = ++m, r = new AbortController(), i = (async () => {
			try {
				let e = await t.metadata(r.signal);
				if (n !== m || !a.value) return;
				o.meta = {
					...e,
					sources: Array.isArray(e.sources) ? e.sources : []
				}, o.metaError = "", M = Date.now(), N = !1;
			} catch (e) {
				if (n === m && a.value && !P(e)) {
					let t = hn(e);
					o.metaError = /[\u3400-\u9fff]/.test(t) ? t : `邮箱来源读取失败，请稍后重试${t ? `（${t}）` : ""}`;
				}
			} finally {
				n === m && (E = void 0);
			}
		})();
		return E = {
			version: n,
			promise: i,
			controller: r
		}, i;
	}
	function q(e = !1) {
		se(), a.value && (K(e), R({ coalesce: !0 }, !0), G(), v = window.setInterval(() => {
			R({ automatic: !0 });
		}, 5e3), y = window.setInterval(() => {
			T || G(), K(!0);
		}, 1e4));
	}
	function J(e) {
		n.value !== e && (n.value = e, e ? q(!0) : (se(), F()));
	}
	function Y(e) {
		["launch", "tasks"].includes(e) && o.view !== e && (o.view = e, oe(), R({ coalesce: !0 }));
	}
	function le(e, t = "已受理") {
		let n = e.message || e.warning || (e.started_count == null ? e.deleted_count == null ? e.cancelled == null ? t : `已取消 ${e.cancelled} 个排队任务` : `已删除 ${e.deleted_count} 个任务` : `已提交 ${e.started_count} 个失败任务重跑`), r = Array.isArray(e.skipped) ? e.skipped.length : 0, i = e.ok === !1 ? "error" : r ? "warning" : "success";
		u(String(n) + (r ? `，跳过 ${r} 个` : ""), { tone: i });
	}
	function ue(e) {
		let t = gn(e.jobs?.[0]?.batch_id || e.job?.batch_id || e.batch_id);
		t && t !== o.batchId && (o.batchId = t, o.batch = null);
	}
	function de(e, n = {}) {
		let r = JSON.stringify([e, n]), i = te.get(r);
		if (i) return i;
		o.pendingActions[r] = !0, ne += 1, F();
		let a = (async () => {
			try {
				let r = await t.action(e, n);
				return o.lastAction = r, ue(r), re = !0, le(r), /\/delete(?:-bulk)?$/.test(e) && o.detail.id !== null && (Array.isArray(r.deleted) ? r.deleted : r.deleted === !0 ? [e.split("/").at(-2)] : []).some((e) => String(e) === String(o.detail.id)) && ye(), R(), o.detail.id !== null && Z(), r;
			} catch (e) {
				throw u(hn(e), { tone: "error" }), e;
			} finally {
				--ne, te.delete(r), delete o.pendingActions[r];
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
		return !Number.isSafeInteger(e.count) || e.count < 1 || !Number.isSafeInteger(e.workers) || e.workers < 1 ? Promise.reject(/* @__PURE__ */ Error("注册数量与并发线程数必须为有效的正整数")) : (o.creating = !0, ee = (async () => {
			try {
				let n = await t.create({ ...e });
				return o.lastCreate = n, ue(n), le(n, `已提交 ${n.submitted || 0} 个任务`), R(), n;
			} catch (e) {
				throw u(hn(e), { tone: "error" }), e;
			} finally {
				o.creating = !1, ee = void 0;
			}
		})(), ee);
	}
	function X(e) {
		let t = o.batch?.items || [], n = (e) => String(e.display_status || e.status || "");
		return e === "stopBatch" ? t.filter((e) => ln.includes(n(e))) : e === "cancelBatch" ? t.filter((e) => cn.includes(n(e))) : t.filter((e) => {
			let t = String(e.status || "");
			return t === "cancelled" || t === "stopped" ? !1 : fn.includes(n(e)) && e.retryable;
		});
	}
	let he = C(() => ({
		stopBatch: !!o.batchId && X("stopBatch").length > 0,
		cancelBatch: !!o.batchId && X("cancelBatch").length > 0,
		retryBatch: X("retryBatch").length > 0
	}));
	async function ge(t, n, r = [], i = !1) {
		let a = t === "stopBatch" || t === "cancelBatch" || t === "retryBatch" ? X(t) : [], s = t === "retryBulk" || t === "deleteBulk" ? r.map((e) => fe(e)) : a.map((e) => fe(e.id));
		if ([
			"stopBatch",
			"cancelBatch",
			"retryBatch",
			"retryBulk",
			"deleteBulk"
		].includes(t) && !s.length) return u("当前没有可操作的任务"), null;
		if (["stopBatch", "cancelBatch"].includes(t) && !o.batchId) return null;
		if (t === "retry" && !n?.retryable) return u("该任务当前不可重试"), null;
		if ([
			"stop",
			"delete",
			"retry"
		].includes(t) && !n) throw Error("任务不存在");
		let c = {
			cancelAll: "取消所有排队任务",
			stopBatch: `停止当前批次的 ${s.length} 个运行中任务`,
			cancelBatch: `取消当前批次的 ${s.length} 个排队任务`,
			retryBatch: `重跑当前批次的 ${s.length} 个失败任务`,
			stop: `停止任务 #${n?.id}`,
			delete: `删除任务 #${n?.id} 与对应日志`,
			retry: `${n?.retry_label || "重试"}任务 #${n?.id}`,
			deleteBulk: `删除选中的 ${s.length} 个任务与对应日志`,
			retryBulk: `重试选中的 ${s.length} 个任务`
		}, l = t === "retry" && n?.retry_action === "codex" ? "仅补跑 Codex 授权" : t === "retry" && n?.retry_action === "twofa" ? "重新登录检查并补齐 Authenticator 2FA" : t === "retry" && n?.retry_action === "registration_resume" ? "使用已保存账号密码继续邮箱验证" : "有原邮箱则复用，没有原邮箱则重新领取；已创建账号的任务按缺失步骤补跑，不能重试的由后端校验", d = t === "retry" || t === "retryBulk" || t === "retryBatch" ? `\n${l}。原任务记录和日志会保留。` : t === "stop" || t === "stopBatch" ? "\n任务会在当前步骤检查点退出。" : t === "cancelAll" || t === "cancelBatch" ? "\n运行中的任务不受影响。" : "", f = encodeURIComponent(o.batchId), p = n ? _n(n.id) : "";
		return await (e.confirm ? e.confirm(`确定${c[t]}吗？${d}`) : window.confirm(`确定${c[t]}吗？${d}`)) ? de(...{
			cancelAll: ["/api/jobs/cancel-pending", {}],
			stopBatch: [`/api/jobs/batches/${f}/stop`, {}],
			cancelBatch: [`/api/jobs/batches/${f}/cancel`, {}],
			retryBatch: ["/api/jobs/retry-bulk", {
				job_ids: s,
				debug_enabled: i
			}],
			stop: [`/api/jobs/${p}/stop`, {}],
			delete: [`/api/jobs/${p}/delete`, {}],
			retry: [`/api/jobs/${p}/retry`, { debug_enabled: i }],
			deleteBulk: ["/api/jobs/delete-bulk", { job_ids: s }],
			retryBulk: ["/api/jobs/retry-bulk", {
				job_ids: s,
				debug_enabled: i
			}]
		}[t]) : null;
	}
	function _e() {
		g++, D?.abort(), O?.abort(), D = O = void 0, window.clearTimeout(x), x = void 0, o.detail.loading = !1, o.detail.comparing = !1;
	}
	async function Z(e = S, n = !1) {
		if (!ie()) return;
		D?.abort(), window.clearTimeout(x);
		let r = o.detail.id, i = ++g, a = new AbortController();
		D = a, e || (o.detail.loading = !0), n && (o.detail.error = "");
		let s = () => ae(i, r);
		try {
			let e = await t.log(r, a.signal);
			if (!s()) return;
			o.detail.job = e.job || null, o.detail.log = String(e.log || "");
			let n = await t.debug(r, a.signal);
			if (!s()) return;
			if (o.detail.debug = n?.enabled ? n : null, n?.enabled) o.detail.diagnostics = null;
			else {
				let e = await t.diagnostics(r, a.signal);
				if (!s()) return;
				o.detail.diagnostics = e;
			}
			S = !0, o.detail.error = "";
		} catch (e) {
			s() && !P(e) && (o.detail.error = hn(e));
		} finally {
			s() && (o.detail.loading = !1, dn.includes(String(o.detail.job?.status || "")) || (x = window.setTimeout(() => void Z(), 2e3)));
		}
	}
	function ve(t, n) {
		let r = fe(t), i = [...o.jobs, ...o.batch?.items || []].find((e) => String(e.id) === String(r));
		i?.operation_task_id && e.openTask ? e.openTask(i.operation_task_id, i.operation_run_id || null, n || null) : (_e(), S = !1, o.detail = {
			...vn(),
			id: r
		}, Z(!1, !0));
	}
	function ye() {
		_e(), S = !1, o.detail = vn();
	}
	async function be(e) {
		let n = fe(e);
		if (!ae(g, n)) return null;
		O?.abort();
		let r = new AbortController();
		O = r;
		let i = () => ie() && O === r && !r.signal.aborted && String(o.detail.id) === String(n);
		o.detail.comparing = !0, o.detail.compareError = "";
		try {
			let e = await t.compare(n, r.signal);
			return i() ? (o.detail.comparison = e, e) : null;
		} catch (e) {
			if (i() && !P(e)) throw o.detail.compareError = hn(e), e;
			return null;
		} finally {
			i() && (o.detail.comparing = !1, O = void 0);
		}
	}
	function xe() {
		r.value = !document.hidden, r.value ? (q(!0), o.detail.id !== null && Z()) : (se(), F(), _e());
	}
	function Se() {
		i = !0, se(), F(), _e(), document.removeEventListener("visibilitychange", xe);
	}
	return document.addEventListener("visibilitychange", xe), A() && b(Se), {
		state: o,
		active: a,
		creating: c,
		registrationUnavailable: l,
		ensureMeta: K,
		load: R,
		loadSummary: G,
		renderEmailSupply: ce,
		applySummary: W,
		setVisible: J,
		setView: Y,
		setBatch: z,
		updateQuery: V,
		setPage: H,
		setSize: U,
		shouldPollJobs: I,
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
		readBatchProgress: B,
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
}, vr = ["href"], yr = { class: "registration-dialog-details" }, br = /* @__PURE__ */ e({
	__name: "RegistrationPage",
	props: { deps: {} },
	setup(e, { expose: s }) {
		let l = e, f = yn(l.deps), { state: b } = f, w = te({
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
		function O() {
			w.resetColumns(), f.notify("已恢复默认列宽");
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
		], N = h();
		ue(N, () => b.detail.id !== null, () => f.active.value);
		let P = h(1), ae = h(3), F = h(""), I = h(!1), L = h(""), R = h(""), z = h(""), B = h(""), V = h(""), H = h(""), U = h(""), W = h(""), G = h(1), K = h(20), q = h(/* @__PURE__ */ new Set()), J = h({}), fe = C(() => b.view === "launch"), pe = C(() => b.view === "tasks"), me = C(() => b.jobs), X = h(null), he = C(() => ({
			id: R.value,
			email: z.value,
			email_source: B.value,
			status: L.value,
			proxy: V.value,
			error: H.value,
			date_from: U.value,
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
		}, _e = C(() => Object.entries(he.value).filter(([, e]) => e).map(([e, t]) => ({
			key: e,
			label: `${ge[e]}：${e === "status" ? Pe(t) : e === "email_source" ? Ne(t) : t}`,
			removeLabel: `清除${ge[e]}筛选`
		})));
		function Z(e, t) {
			let n = {
				id: R,
				email: z,
				email_source: B,
				status: L,
				proxy: V,
				error: H,
				date_from: U,
				date_to: W
			};
			n[e].value = t, X.value = null, He();
		}
		let ve = (e) => se({
			...e,
			task_type: e.job_type || "registration"
		}), ye = (e) => ve(e)?.label || (e.error_info ? oe(e.error_info) : e.error_message ? "执行异常" : "—"), be = C(() => b.statusCounts.active ?? [
			"pending",
			"running",
			"stopping"
		].reduce((e, t) => e + Number((Object.keys(b.statusCounts).length ? b.statusCounts : b.batch?.status_counts || {})[t] || 0), 0)), xe = C(() => !!b.meta?.manual_mode), Se = h(!1), Ce = C(() => {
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
			return B.value && !e.has(B.value) && e.set(B.value, {
				value: B.value,
				label: B.value
			}), [...e.values()];
		}), Te = C(() => xe.value ? [{
			value: "manual",
			label: "手动配置邮箱"
		}] : b.meta?.sources?.filter((e) => e.enabled === !0) || []), Ee = C(() => b.metaError || b.meta && (f.registrationUnavailable.value || (Te.value.length ? "" : "没有可用的邮箱来源。请先导入本地邮箱，再重新选择。")) || ""), De = C(() => Ee.value || b.metaError || (b.meta ? xe.value ? "使用手动配置的邮箱来源。" : F.value ? "" : "请选择本批使用的邮箱来源。" : "正在读取邮箱来源…")), Oe = C(() => b.summary?.email_supply || {}), ke = (e) => {
			let t = Oe.value[e];
			return Number.isInteger(t) && Number(t) >= 0 ? t : Oe.value.status === "error" ? "读取失败" : "未知";
		}, Ae = C(() => `仅统计本地库存；用完后请手动导入；邮箱由 Email Butler 等邮箱服务准备${Oe.value.reason ? `；${Oe.value.reason}` : ""}`), je = C(() => [
			{
				label: "已注册",
				value: b.summary?.accounts ?? "—"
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
		]), Me = (e) => b.meta?.registration_drivers?.find((t) => String(t.value) === String(e))?.label || {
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
			if (b.creating || Se.value) return;
			if (Ee.value) {
				f.notify(Ee.value);
				return;
			}
			let e = Number(P.value), t = Number(ae.value);
			if (!Number.isSafeInteger(e) || e < 1) {
				f.notify("注册数量必须为有效的正整数");
				return;
			}
			if (!Number.isSafeInteger(t) || t < 1) {
				f.notify("并发线程数必须为有效的正整数");
				return;
			}
			if (!Te.value.some((e) => e.value === F.value)) {
				f.notify("请选择本次注册使用的邮箱来源");
				return;
			}
			let n = {
				count: e,
				workers: t,
				email_source: F.value,
				debug_enabled: I.value
			};
			Se.value = !0;
			try {
				if (be.value > 0 && !await Ie(`当前任务表里已有 ${be.value} 个任务在跑或排队，这次会再加 ${e} 个，确定继续？`)) return;
				let t = await f.create(n);
				Number.isSafeInteger(t?.workers) && t.workers > 0 && (ae.value = t.workers);
			} catch {} finally {
				Se.value = !1;
			}
		}
		async function Q(e, t) {
			let n = Array.from(q.value);
			try {
				await f.executeAction(e, t, n, I.value), (e === "deleteBulk" || e === "retryBulk") && (q.value = /* @__PURE__ */ new Set());
			} catch {}
		}
		function Ve() {
			L.value = R.value = z.value = B.value = V.value = H.value = U.value = W.value = "", G.value = 1, f.load(qe());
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
				status: L.value,
				id: R.value,
				email: z.value,
				email_source: B.value,
				proxy: V.value,
				error: H.value,
				date_from: U.value,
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
			if (b.detail.id != null) try {
				await f.compare(b.detail.id);
			} catch {}
		}
		return s({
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
		}), r(() => ({ ...b.query }), (e) => {
			G.value = e.page, K.value = e.page_size, R.value = e.id, z.value = e.email, B.value = e.email_source, L.value = e.status, V.value = e.proxy, H.value = e.error, U.value = e.date_from, W.value = e.date_to;
		}, { immediate: !0 }), r([xe, Te], () => {
			xe.value ? F.value = "manual" : Te.value.some((e) => e.value === F.value) || (F.value = "");
		}, { immediate: !0 }), o(() => {
			f.ensureMeta();
		}), (r, o) => (t(), k("div", {
			class: "registration-vue-page",
			"data-view": D(b).view
		}, [
			i(v("section", xn, [
				v("dl", Sn, [(t(!0), k(p, null, a(je.value, (e) => (t(), k("div", { key: e.label }, [v("dt", null, g(e.label), 1), v("dd", null, g(typeof e.value == "number" ? e.value.toLocaleString("zh-CN") : e.value), 1)]))), 128))]),
				v("section", Cn, [o[26] ||= v("h2", { id: "registration-launch-title" }, "新建注册批次", -1), v("form", {
					novalidate: "",
					onSubmit: x(Be, ["prevent"])
				}, [v("div", wn, [
					v("label", null, [o[22] ||= j("邮箱来源 ", -1), i(v("select", {
						"onUpdate:modelValue": o[0] ||= (e) => F.value = e,
						disabled: !D(b).meta || xe.value || !Te.value.length,
						"aria-describedby": De.value ? "registration-launch-hint registrationEmailSupplyHint" : "registrationEmailSupplyHint"
					}, [o[21] ||= v("option", { value: "" }, "请选择本次邮箱来源", -1), (t(!0), k(p, null, a(Te.value, (e) => (t(), k("option", {
						key: String(e.value),
						value: String(e.value)
					}, g(e.label || e.value), 9, En))), 128))], 8, Tn), [[d, F.value]])]),
					v("label", null, [o[23] ||= j("注册数量", -1), i(v("input", {
						"onUpdate:modelValue": o[1] ||= (e) => P.value = e,
						min: "1",
						type: "number",
						inputmode: "numeric"
					}, null, 512), [[
						T,
						P.value,
						void 0,
						{ number: !0 }
					]])]),
					v("label", null, [o[24] ||= j("并发线程", -1), i(v("input", {
						"onUpdate:modelValue": o[2] ||= (e) => ae.value = e,
						min: "1",
						step: "1",
						type: "number",
						inputmode: "numeric"
					}, null, 512), [[
						T,
						ae.value,
						void 0,
						{ number: !0 }
					]])]),
					v("label", Dn, [i(v("input", {
						"onUpdate:modelValue": o[3] ||= (e) => I.value = e,
						type: "checkbox"
					}, null, 512), [[y, I.value]]), o[25] ||= j(" 调试模式", -1)]),
					v("button", {
						type: "submit",
						class: "registration-start",
						disabled: D(b).creating || Se.value || !F.value || !!Ee.value,
						title: Ee.value || void 0
					}, g(D(b).creating ? "提交中…" : "开始注册"), 9, On)
				]), v("p", kn, [
					De.value ? (t(), k("span", {
						key: 0,
						id: "registration-launch-hint",
						class: S(["registration-hint-badge", { "registration-warning": Ee.value }]),
						role: "status"
					}, g(De.value), 3)) : u("", !0),
					D(b).metaError ? (t(), k("button", {
						key: 1,
						type: "button",
						class: "ui-link",
						"data-registration-source-retry": "",
						onClick: o[4] ||= (e) => D(f).ensureMeta(!0)
					}, "重试")) : u("", !0),
					v("span", An, g(Ae.value), 1)
				])], 32)]),
				fe.value ? (t(), _(an, {
					key: 0,
					batch: D(b).batch,
					batches: D(b).batches,
					"batch-id": D(b).batchId,
					"refresh-generation": D(b).batchRefreshGeneration,
					active: D(f).active.value,
					loading: D(b).loading,
					error: D(b).error,
					actions: D(f).batchActions.value,
					mutating: Object.keys(D(b).pendingActions).length > 0,
					"status-label": Pe,
					"source-label": Ne,
					"driver-label": Me,
					"read-progress": D(f).readBatchProgress,
					onSelect: Ke,
					onRefresh: o[5] ||= (e) => D(f).load(),
					onBatchAction: o[6] ||= (e) => Q(e),
					onRetry: o[7] ||= (e) => Q("retry", e),
					onLog: D(f).openLog,
					onChild: o[8] ||= (t, n) => e.deps.openTask?.(t, n)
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
			i(v("section", jn, [
				v("div", Mn, [v("div", Nn, [
					v("span", Pn, "共 " + g(D(b).total.toLocaleString()) + " 条任务", 1),
					q.value.size ? (t(), k("span", Fn, "已选 " + g(q.value.size) + " 项", 1)) : u("", !0),
					c(ee, {
						items: _e.value,
						onRemove: o[9] ||= (e) => Z(e, "")
					}, null, 8, ["items"])
				]), v("div", In, [
					v("div", Ln, [
						v("button", {
							type: "button",
							class: S(["ui-button registration-toolbar-bulk", { "is-idle": !q.value.size }]),
							onClick: o[10] ||= (e) => Q("retryBulk"),
							disabled: !q.value.size
						}, "重试", 10, Rn),
						v("button", {
							type: "button",
							class: S(["ui-button ui-button--danger registration-toolbar-bulk", { "is-idle": !q.value.size }]),
							onClick: o[11] ||= (e) => Q("deleteBulk"),
							disabled: !q.value.size
						}, "删除", 10, zn),
						v("button", {
							type: "button",
							class: "ui-button",
							onClick: o[12] ||= (e) => Q("cancelAll")
						}, "取消排队"),
						v("button", {
							type: "button",
							class: "ui-button ui-refresh-button",
							disabled: D(b).loading,
							onClick: He
						}, g(D(b).loading ? "刷新中…" : "刷新"), 9, Bn)
					]),
					v("button", {
						type: "button",
						class: "ui-link",
						"aria-label": "恢复注册任务列宽",
						onClick: O
					}, "恢复列宽"),
					v("span", Vn, [c(we, {
						values: he.value,
						sources: Ce.value,
						open: X.value === "all",
						"onUpdate:open": o[13] ||= (e) => X.value = e ? "all" : null,
						onChange: Z
					}, null, 8, [
						"values",
						"sources",
						"open"
					])]),
					_e.value.length ? (t(), k("button", {
						key: 0,
						type: "button",
						class: "ui-link",
						onClick: Ve
					}, "清除筛选")) : u("", !0)
				])]),
				D(b).error ? (t(), k("div", Hn, [j(g(D(b).error) + " ", 1), v("button", {
					type: "button",
					class: "ui-link",
					onClick: He
				}, "重试")])) : u("", !0),
				v("div", Un, [v("table", {
					class: "ui-table ui-table--sticky-end registration-table",
					style: m({ "--ui-table-width": `${D(w).total.value}px` })
				}, [
					v("colgroup", null, [(t(!0), k(p, null, a(D(w).widths.value, (e, n) => (t(), k("col", {
						key: n,
						style: m({ width: `${e}px` })
					}, null, 4))), 128))]),
					v("thead", null, [v("tr", null, [(t(), k(p, null, a(A, (e, n) => v("th", {
						key: e.label,
						class: S({ "ui-col-check": n === 0 })
					}, [n === 0 ? (t(), k("input", {
						key: 0,
						type: "checkbox",
						"aria-label": "选择本页可操作任务",
						onChange: Ue
					}, null, 32)) : e.filter ? (t(), _(we, {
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
					])) : (t(), k("span", Wn, g(e.label), 1)), n < A.length - 1 ? (t(), _(ne, {
						key: 3,
						label: e.label,
						onStart: (e) => D(w).resize(n, e),
						onNudge: (e) => D(w).resizeWithKeyboard(n, e)
					}, null, 8, [
						"label",
						"onStart",
						"onNudge"
					])) : u("", !0)], 2)), 64))])]),
					v("tbody", null, [me.value.length ? u("", !0) : (t(), _(re, {
						key: 0,
						colspan: 11,
						loading: D(b).loading,
						"loading-title": "正在加载任务…",
						title: "暂无匹配任务"
					}, null, 8, ["loading"])), (t(!0), k(p, null, a(me.value, (e) => (t(), k("tr", {
						key: String(e.id),
						class: S({ "is-selected": q.value.has(String(e.id)) })
					}, [
						v("td", Gn, [v("input", {
							type: "checkbox",
							"aria-label": `选择任务 ${e.id}`,
							checked: q.value.has(String(e.id)),
							disabled: ["running", "stopping"].includes(String(e.status)),
							onChange: (t) => We(e.id, t)
						}, null, 40, Kn)]),
						v("td", null, [c(M, {
							text: `#${e.id}`,
							secondary: e.parent_job_id ? `↳ #${e.parent_job_id}` : void 0
						}, null, 8, ["text", "secondary"])]),
						v("td", qn, [c(M, {
							text: String(e.email || "—"),
							title: e.email ? String(e.email) : void 0
						}, null, 8, ["text", "title"])]),
						v("td", null, [c(M, { text: Ne(e.email_source) }, null, 8, ["text"])]),
						v("td", null, [c(M, { text: Me(e.registration_driver) }, null, 8, ["text"])]),
						v("td", null, [c(M, {
							text: Ge(e),
							secondary: String(e.proxy_status || "")
						}, null, 8, ["text", "secondary"])]),
						v("td", null, [v("span", {
							class: S(["ui-badge registration-status-badge", `ui-badge--${Fe(e)}`]),
							title: Pe(e.debug_state === "paused" ? "debug_paused" : e.display_status || e.status)
						}, g(Pe(e.debug_state === "paused" ? "debug_paused" : e.display_status || e.status)), 11, Jn)]),
						v("td", null, [c(M, {
							class: "ui-time",
							text: D(le)(e.started_at).text,
							secondary: D(le)(e.started_at).secondary,
							title: D(Y)(e.started_at)
						}, null, 8, [
							"text",
							"secondary",
							"title"
						])]),
						v("td", null, [c(M, {
							class: "ui-time",
							text: D(le)(e.completed_at).text,
							secondary: D(le)(e.completed_at).secondary,
							title: D(Y)(e.completed_at)
						}, null, 8, [
							"text",
							"secondary",
							"title"
						])]),
						v("td", null, [e.error_message || e.error_info || ve(e) ? (t(), _(ie, {
							key: 0,
							"data-registration-result": "",
							label: ye(e),
							secondary: ve(e)?.secondary,
							title: String(e.error_message || ye(e)),
							tone: ve(e)?.tone || "danger"
						}, {
							details: n(() => [v("p", null, g(e.error_message || ye(e)), 1), e.error_info && !ve(e) ? (t(), k("p", Yn, g(e.error_info), 1)) : u("", !0)]),
							_: 2
						}, 1032, [
							"label",
							"secondary",
							"title",
							"tone"
						])) : (t(), _(M, {
							key: 1,
							text: "—"
						}))]),
						v("td", Xn, [v("div", Zn, [
							v("button", {
								type: "button",
								class: "ui-link",
								onClick: (t) => D(f).openLog(e.id)
							}, "日志", 8, Qn),
							e.manual_otp_required && e.status === "running" ? (t(), k(p, { key: 0 }, [i(v("input", {
								"onUpdate:modelValue": (t) => J.value[String(e.id)] = t,
								class: "registration-otp-input",
								placeholder: "邮箱验证码"
							}, null, 8, $n), [[T, J.value[String(e.id)]]]), v("button", {
								type: "button",
								class: "ui-button registration-otp-btn",
								onClick: (t) => Je(e)
							}, "提交验证码", 8, er)], 64)) : u("", !0),
							[
								"pending",
								"running",
								"stopping"
							].includes(String(e.status)) ? (t(), k("button", {
								key: 1,
								type: "button",
								class: "ui-link ui-link--danger",
								onClick: (t) => Q("stop", e)
							}, "停止", 8, tr)) : u("", !0),
							e.retryable ? (t(), k("button", {
								key: 2,
								type: "button",
								class: "ui-link",
								onClick: (t) => Q("retry", e)
							}, "重试", 8, nr)) : u("", !0),
							v("button", {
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
					total: D(b).total,
					busy: D(b).loading,
					"onUpdate:page": o[14] ||= (e) => {
						G.value = e, D(f).load(qe());
					},
					"onUpdate:size": o[15] ||= (e) => {
						K.value = e, G.value = 1, D(f).load(qe());
					}
				}, null, 8, [
					"page",
					"size",
					"total",
					"busy"
				])
			], 512), [[E, pe.value]]),
			v("dialog", {
				ref_key: "logDialog",
				ref: N,
				class: "registration-dialog registration-log-dialog",
				"aria-labelledby": "registration-log-title",
				onCancel: o[19] ||= x((...e) => D(f).closeDetail && D(f).closeDetail(...e), ["prevent"]),
				onClose: o[20] ||= (...e) => D(f).closeDetail && D(f).closeDetail(...e),
				onClick: ze
			}, [v("header", null, [v("div", ir, [v("h2", ar, "任务 #" + g(D(b).detail.id) + " 日志", 1), D(b).detail.job ? (t(), k(p, { key: 0 }, [D(b).detail.job.email ? (t(), k("span", {
				key: 0,
				class: "registration-dialog-email",
				title: String(D(b).detail.job.email)
			}, g(D(b).detail.job.email), 9, or)) : u("", !0), v("span", { class: S(["ui-badge registration-status-badge", `ui-badge--${Fe(D(b).detail.job)}`]) }, g(Pe(D(b).detail.job.debug_state === "paused" ? "debug_paused" : D(b).detail.job.display_status || D(b).detail.job.status)), 3)], 64)) : u("", !0)]), v("button", {
				type: "button",
				class: "ui-button registration-dialog-close",
				onClick: o[16] ||= (...e) => D(f).closeDetail && D(f).closeDetail(...e)
			}, "关闭")]), v("div", sr, [
				D(b).detail.loading ? (t(), k("p", cr, "加载中…")) : u("", !0),
				D(b).detail.error ? (t(), k("p", lr, g(D(b).detail.error), 1)) : u("", !0),
				["ready", "stale"].includes(D(b).detail.job?.diagnostic_state) ? (t(), _(ce, {
					key: 2,
					diagnostic: D(b).detail.job.diagnostic,
					state: D(b).detail.job.diagnostic_state,
					revision: D(b).detail.job.diagnostic_revision,
					raw: D(b).detail.job.error_message,
					onChild: o[17] ||= (t, n) => e.deps.openTask?.(t, n)
				}, null, 8, [
					"diagnostic",
					"state",
					"revision",
					"raw"
				])) : u("", !0),
				v("pre", ur, g(D(b).detail.log || "（暂无日志）"), 1),
				D(b).detail.debug?.enabled ? (t(), k("div", dr, [
					o[27] ||= v("strong", null, "网络调试", -1),
					v("div", fr, [
						v("button", {
							type: "button",
							class: "ui-button",
							disabled: D(b).detail.comparing,
							onClick: Ye
						}, "与同批成功任务对比", 8, pr),
						v("a", {
							class: "ui-link",
							href: `/api/jobs/${D(b).detail.id}/debug/har`,
							download: ""
						}, "下载脱敏 HAR", 8, mr),
						v("button", {
							type: "button",
							class: "ui-button ui-button--primary",
							onClick: o[18] ||= (e) => D(f).action(`/api/jobs/${D(b).detail.id}/debug/release`, { action: "finish" })
						}, "结束调试并收口")
					]),
					D(b).detail.comparison ? (t(), k("pre", hr, g(typeof D(b).detail.comparison == "object" ? JSON.stringify(D(b).detail.comparison, null, 2) : D(b).detail.comparison), 1)) : u("", !0),
					D(b).detail.compareError ? (t(), k("p", gr, g(D(b).detail.compareError), 1)) : u("", !0)
				])) : u("", !0),
				D(b).detail.diagnostics?.captured ? (t(), k("div", _r, [
					o[29] ||= v("strong", null, "失败诊断", -1),
					D(b).detail.diagnostics.screenshot_url ? (t(), k("a", {
						key: 0,
						class: "ui-link",
						href: String(D(b).detail.diagnostics.screenshot_url),
						target: "_blank",
						rel: "noopener"
					}, "打开失败截图", 8, vr)) : u("", !0),
					v("details", yr, [o[28] ||= v("summary", null, "完整诊断证据", -1), v("pre", null, g(typeof D(b).detail.diagnostics == "object" ? JSON.stringify(D(b).detail.diagnostics, null, 2) : D(b).detail.diagnostics), 1)])
				])) : u("", !0)
			])], 544)
		], 8, bn));
	}
});
// src/registration.ts
function xr(e, t = {}) {
	let n = w(br, { deps: {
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
