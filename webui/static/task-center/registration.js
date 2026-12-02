import { C as e, F as t, G as n, H as r, K as i, L as a, M as o, Q as s, S as c, _ as l, a as u, c as d, d as f, dt as p, et as m, ft as h, g, h as _, i as v, j as y, l as b, lt as x, m as S, n as C, o as w, s as T, st as E, t as D, v as O, w as ee, x as k } from "./_plugin-vue_export-helper-BSZsFlS8.js";
import { n as A, r as j, t as M } from "./ListFilterSummary-CVBQXPLg.js";
import { n as te, t as ne } from "./ColumnResizer-SH_iGXBa.js";
import { t as re } from "./TableState-DIqc-308.js";
import { t as ie } from "./ListResult-CkJjKQHM.js";
import { n as N, r as P } from "./client-B5R_MNgP.js";
import { t as ae } from "./errorLabels-BVDq84hb.js";
import { B as oe, S as F, _ as I, a as L, b as R, h as z, j as se, n as B, o as V, r as H, s as U, t as ce, v as W, w as G, x as K, y as q } from "./DiagnosticPanel-BoLP4JM8.js";
import { n as J, t as le } from "./time-DOD6oyhP.js";
import { t as ue } from "./useNativeDialog-DWisXYg9.js";
import { t as de } from "./ListPagination-DkDYBtdx.js";
import { a as Y, r as fe } from "./taskIds-BlchWwUp.js";
import { t as pe } from "./toast-T1KNFB7d.js";
// src/features/registration/RegistrationFilters.vue?vue&type=script&setup=true&lang.ts
var me = { class: "registration-filter-fields" }, X = { key: 0 }, he = ["value"], ge = ["value", "aria-label"], _e = ["value"], Z = ["value"], ve = ["value"], ye = [
	"type",
	"value",
	"aria-label"
], be = { class: "list-filter-actions" }, xe = /*#__PURE__*/ D(/* @__PURE__ */ e({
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
		}, s = e, c = r, p = m("email"), v = S(() => s.column || p.value), y = S(() => s.values[v.value]), b = S(() => [.../* @__PURE__ */ new Set([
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
		])]), x = (e) => ({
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
		})[e] || e;
		function C(e) {
			c("change", v.value, e);
		}
		return (r, s) => (t(), g(j, {
			label: e.column ? o[e.column] : "注册任务",
			"trigger-label": e.column ? o[e.column] : "筛选",
			active: e.column ? !!e.values[e.column] : Object.values(e.values).some(Boolean),
			summary: y.value,
			open: e.open,
			"onUpdate:open": s[7] ||= (e) => c("update:open", e)
		}, {
			default: n(() => [_("div", me, [
				e.column ? l("", !0) : (t(), O("label", X, [s[8] ||= k("筛选列", -1), i(_("select", {
					"onUpdate:modelValue": s[0] ||= (e) => p.value = e,
					"aria-label": "选择注册任务筛选列"
				}, [(t(), O(f, null, a(o, (e, t) => _("option", {
					key: t,
					value: t
				}, h(e), 9, he)), 64))], 512), [[u, p.value]])])),
				_("label", null, [k(h(o[v.value]) + " ", 1), v.value === "email_source" ? (t(), O("select", {
					key: 0,
					value: y.value,
					"aria-label": `筛选${o[v.value]}值`,
					onChange: s[1] ||= (e) => C(e.target.value)
				}, [s[9] ||= _("option", { value: "" }, "全部邮箱来源", -1), (t(!0), O(f, null, a(e.sources, (e) => (t(), O("option", {
					key: e.value,
					value: e.value
				}, h(e.label || e.value), 9, _e))), 128))], 40, ge)) : v.value === "status" ? (t(), O("select", {
					key: 1,
					value: y.value,
					"aria-label": "筛选状态值",
					onChange: s[2] ||= (e) => C(e.target.value)
				}, [s[10] ||= _("option", { value: "" }, "全部状态", -1), (t(!0), O(f, null, a(b.value, (e) => (t(), O("option", {
					key: e,
					value: e
				}, h(x(e)), 9, ve))), 128))], 40, Z)) : (t(), O("input", {
					key: 2,
					type: v.value.startsWith("date_") ? "date" : "search",
					value: y.value,
					"aria-label": `筛选${o[v.value]}值`,
					onChange: s[3] ||= (e) => C(e.target.value),
					onKeydown: s[4] ||= d((e) => c("update:open", !1), ["enter"])
				}, null, 40, ye))]),
				_("div", be, [_("button", {
					type: "button",
					onClick: s[5] ||= (e) => C("")
				}, "清除此列"), _("button", {
					type: "button",
					class: "list-filter-primary",
					onClick: s[6] ||= (e) => c("update:open", !1)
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
}), [["__scopeId", "data-v-e4a53bb8"]]), Se = { class: "registration-progress" }, Ce = {
	key: 1,
	class: "registration-stage-heading"
}, we = { key: 0 }, Te = [
	"title",
	"aria-pressed",
	"onClick"
], Ee = { class: "registration-step-title" }, De = {
	key: 0,
	class: "registration-step-mark",
	"aria-hidden": "true"
}, Oe = {
	key: 1,
	class: "registration-step-mark",
	"aria-hidden": "true"
}, ke = {
	key: 2,
	class: "registration-step-dot is-pulse",
	"aria-hidden": "true"
}, Ae = {
	key: 3,
	class: "registration-step-dot is-warning",
	"aria-hidden": "true"
}, je = {
	key: 4,
	class: "registration-step-dot is-muted",
	"aria-hidden": "true"
}, Me = { class: "registration-step-name" }, Ne = { class: "registration-step-meta" }, Pe = { class: "registration-step-state" }, Fe = { "data-registration-step-duration": "" }, Ie = {
	key: 0,
	class: "registration-step-pause"
}, Le = {
	key: 1,
	class: "registration-step-dep"
}, Re = ["aria-label", "onClick"], ze = ["data-tone"], Be = {
	class: "registration-stage-selected-info",
	"aria-live": "polite"
}, Q = { class: "registration-stage-selected-head" }, Ve = { class: "registration-stage-selected-state" }, He = { key: 0 }, Ue = { key: 1 }, We = { class: "registration-batch-actions registration-stage-selected-actions" }, Ge = ["aria-label"], Ke = {
	key: 4,
	class: "registration-step-note"
}, qe = {
	key: 5,
	class: "registration-relations-details"
}, Je = { class: "registration-relations-list" }, Ye = { class: "registration-relations-head" }, Xe = { class: "registration-relations-state" }, Ze = { class: "registration-dialog-title" }, Qe = ["data-tone"], $e = { class: "registration-dialog-body" }, et = {
	key: 0,
	class: "registration-dialog-pause"
}, tt = /* @__PURE__ */ e({
	__name: "RegistrationProgress",
	props: {
		job: {},
		active: { type: Boolean },
		inline: { type: Boolean },
		focusFailure: { type: Boolean }
	},
	emits: ["log", "child"],
	setup(e, { emit: n }) {
		let r = e, i = n, o = S(() => r.job?.progress?.diagnostic_state ? r.job.progress : r.job), s = S(() => {
			let e = [
				r.job?.progress,
				r.job?.progress_snapshot,
				r.job?.progress_v2
			].find((e) => Array.isArray(e?.main_steps))?.main_steps || Object.entries(r.job?.progress_steps || {}).map(([e, t]) => ({
				id: e,
				...t
			}));
			return U(e.map((e, t) => ({
				...e,
				id: String(e.id || e.step_id || e.key || `step-${t + 1}`),
				label: e.label || e.name || e.id || e.step_id
			})));
		}), u = m(), d = m(), v = m(), y = S(() => {
			if (!r.inline) return;
			if (v.value) return s.value.find((e) => R(e) === v.value);
			if (!r.focusFailure) return;
			let e = String(z(r.job?.progress?.failure).step_id || "");
			return s.value.find((t) => R(t) === e) || s.value.find((e) => F(e) === "failed");
		});
		function C(e) {
			r.inline ? v.value = R(e) : i("log", R(e));
		}
		ue(d, () => !!u.value && r.active, () => r.active);
		let w = (e) => se(q(e)), T = S(() => {
			let e = s.value.length;
			return e <= 1 ? 1 : e === 2 ? 2 : e === 3 || e === 6 ? 3 : e === 4 || e === 7 || e === 8 ? 4 : 5;
		});
		function D(e) {
			let t = [];
			return e.depends_on?.length && t.push("前置：" + e.depends_on.map((e) => {
				let t = s.value.find((t) => t.id === e || R(t) === e);
				return t ? K(t) : e;
			}).join("、")), e.execution?.condition?.label && t.push("条件：" + e.execution.condition.label), e.execution?.parallel_group && t.push("并行：" + e.execution.parallel_group), t.join(" · ");
		}
		function ee(e) {
			let t = d.value;
			if (!t || e.target !== t) return;
			let n = t.getBoundingClientRect();
			(e.clientX < n.left || e.clientX > n.right || e.clientY < n.top || e.clientY > n.bottom) && (u.value = void 0);
		}
		function k(e) {
			let t = z(e.debug_pause);
			return t.state === "paused" ? `调试暂停 · 等待结束调试${t.paused_at ? ` · 暂停于 ${J(t.paused_at)}` : " · 暂停时间未记录"}${t.hold_until ? ` · 保留至 ${J(t.hold_until)}` : ""}` : "";
		}
		function A(e) {
			let t = e.attempts || [], n = e.children || [], i = (e) => e.raw_stage_label || n.find((t) => t.id === e.raw_stage)?.label || e.raw_stage || "阶段", a = [...new Set(t.map(i))];
			return [
				`${K(e)} · ${V(e)}`,
				k(e),
				e.reason || e.message || "",
				`开始：${J(e.started_at)}`,
				`结束：${J(e.completed_at)}`,
				`耗时：${w(e)}`,
				a.length ? `已记录阶段：${a.join("、")}` : "",
				n.length ? `子步骤（${n.length}）` : "",
				...n.map((e) => `${K(e)} · ${V(e)} · ${w(e)}${e.reason || e.message ? `\n${e.reason || e.message}` : ""}`),
				t.length ? `阶段事件（${t.length} 条）` : "",
				...t.map((e, t) => `${t + 1}. ${i(e)} · ${I(e.display_status || e.state)}${e.created_at ? ` · ${J(e.created_at)}` : e.event_time_known === !1 ? " · 发生时间未记录" : ""}${e.message ? `\n${e.message}` : ""}`),
				r.inline ? "点击步骤查看阶段摘要" : "点击步骤查看对应日志"
			].filter(Boolean).join("\n");
		}
		return (n, r) => (t(), O("div", Se, [
			["ready", "stale"].includes(o.value?.diagnostic_state) ? (t(), g(ce, {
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
			])) : l("", !0),
			s.value.length ? (t(), O("div", Ce, [e.inline ? (t(), O("h3", we, "执行阶段")) : l("", !0), r[6] ||= _("p", { class: "registration-step-note" }, "按首次记录排列，不代表固定执行顺序", -1)])) : l("", !0),
			s.value.length ? (t(), O("ul", {
				key: 2,
				class: x(["registration-steps", `is-count-${s.value.length === 1 ? "1" : s.value.length === 2 ? "2" : "many"}`]),
				style: p({ "--reg-step-cols": T.value }),
				"aria-label": "注册执行阶段，排列不代表固定顺序"
			}, [(t(!0), O(f, null, a(s.value, (n) => (t(), O("li", {
				key: E(R)(n),
				class: x([`is-${E(F)(n)}`, { "is-inspected": y.value === n }])
			}, [_("button", {
				type: "button",
				title: A(n),
				"aria-pressed": e.inline ? y.value === n : void 0,
				onClick: (e) => C(n)
			}, [
				_("strong", Ee, [E(F)(n) === "success" || E(F)(n) === "recovered" ? (t(), O("span", De, "✓")) : [
					"failed",
					"request_unknown",
					"manual_reconcile",
					"password_confirmation_pending"
				].includes(E(F)(n)) ? (t(), O("span", Oe, "!")) : [
					"running",
					"active",
					"queued",
					"waiting",
					"awaiting_confirmation"
				].includes(E(F)(n)) ? (t(), O("span", ke)) : [
					"stopped",
					"interrupted",
					"debug_paused",
					"attention_required",
					"partial_success",
					"unconfirmed",
					"record_incomplete",
					"deferred"
				].includes(E(F)(n)) ? (t(), O("span", Ae)) : (t(), O("span", je)), _("span", Me, h(E(K)(n)), 1)]),
				_("span", Ne, [_("small", Pe, h(E(V)(n)), 1), _("small", Fe, "耗时 " + h(w(n)), 1)]),
				(t(!0), O(f, null, a(E(L)(n), (e) => (t(), O("small", {
					key: e,
					class: "registration-step-marker"
				}, h(e), 1))), 128)),
				k(n) ? (t(), O("small", Ie, h(k(n)), 1)) : l("", !0),
				D(n) ? (t(), O("span", Le, h(D(n)), 1)) : l("", !0)
			], 8, Te), e.inline ? l("", !0) : (t(), O("button", {
				key: 0,
				type: "button",
				"aria-label": `查看${E(K)(n)}的关系与证据`,
				onClick: (e) => u.value = n
			}, "详情", 8, Re))], 2))), 128))], 6)) : l("", !0),
			y.value ? (t(), O("div", {
				key: 3,
				class: "registration-stage-selected",
				"data-tone": E(F)(y.value)
			}, [_("div", Be, [_("div", Q, [_("strong", null, h(E(K)(y.value)), 1), _("span", Ve, " · " + h(E(V)(y.value)), 1)]), y.value.reason || y.value.message ? (t(), O("p", He, h(y.value.reason || y.value.message), 1)) : e.focusFailure && E(R)(y.value) === E(z)(e.job.progress?.failure).step_id && E(z)(e.job.progress?.failure).message ? (t(), O("p", Ue, h(E(z)(e.job.progress?.failure).message), 1)) : l("", !0)]), _("div", We, [_("button", {
				type: "button",
				class: "registration-stage-btn-detail",
				"aria-label": `查看${E(K)(y.value)}的关系与证据`,
				onClick: r[1] ||= (e) => u.value = y.value
			}, "阶段详情", 8, Ge), _("button", {
				type: "button",
				class: "registration-stage-btn-log",
				onClick: r[2] ||= (e) => i("log", E(R)(y.value))
			}, "阶段日志")])], 8, ze)) : s.value.length ? l("", !0) : (t(), O("p", Ke, "暂无阶段记录，可查看任务日志。")),
			s.value.length ? (t(), O("details", qe, [r[7] ||= _("summary", null, "依赖与执行记录", -1), _("div", Je, [(t(!0), O(f, null, a(s.value, (e) => (t(), O("div", {
				key: E(R)(e),
				class: "registration-relations-item"
			}, [_("div", Ye, [_("strong", null, h(E(K)(e)), 1), _("span", Xe, h(E(V)(e)), 1)]), c(H, {
				step: e,
				siblings: s.value
			}, null, 8, ["step", "siblings"])]))), 128))])])) : l("", !0),
			_("dialog", {
				ref_key: "dialog",
				ref: d,
				class: "registration-dialog registration-step-dialog",
				"aria-label": "注册步骤关系与证据",
				onCancel: r[4] ||= b((e) => u.value = void 0, ["prevent"]),
				onClose: r[5] ||= (e) => u.value = void 0,
				onClick: ee
			}, [_("header", null, [_("div", Ze, [_("h3", null, h(u.value ? E(K)(u.value) : "步骤详情"), 1), u.value ? (t(), O("span", {
				key: 0,
				class: "registration-dialog-pill",
				"data-tone": E(F)(u.value)
			}, h(E(V)(u.value)), 9, Qe)) : l("", !0)]), _("button", {
				type: "button",
				class: "ui-button registration-dialog-close",
				onClick: r[3] ||= (e) => u.value = void 0
			}, "关闭")]), _("div", $e, [u.value && k(u.value) ? (t(), O("p", et, h(k(u.value)), 1)) : l("", !0), u.value ? (t(), g(B, {
				key: 1,
				step: u.value,
				siblings: s.value
			}, null, 8, ["step", "siblings"])) : l("", !0)])], 544)
		]));
	}
}), nt = ["aria-busy"], rt = { class: "registration-batch-header" }, it = { class: "registration-batch-title" }, at = ["data-tone"], ot = {
	key: 1,
	class: "registration-hint"
}, st = {
	key: 0,
	class: "registration-hint registration-batch-meta"
}, ct = { key: 0 }, lt = { key: 1 }, ut = {
	key: 0,
	class: "registration-batch-actions"
}, dt = ["value"], ft = ["value"], pt = ["disabled"], mt = ["disabled"], ht = ["disabled"], gt = {
	key: 0,
	class: "registration-batch-notice",
	role: "alert"
}, _t = {
	key: 1,
	class: "registration-batch-notice"
}, vt = {
	class: "registration-batch-meter",
	"aria-hidden": "true"
}, yt = ["data-tone"], bt = {
	class: "registration-batch-filters",
	role: "group",
	"aria-label": "按批次任务状态筛选"
}, xt = [
	"data-batch-filter",
	"aria-pressed",
	"onClick"
], St = ["data-tone"], Ct = ["data-tone"], wt = { class: "registration-batch-row" }, Tt = { class: "registration-batch-identity" }, Et = { class: "registration-batch-result" }, Dt = ["data-tone"], Ot = { key: 0 }, kt = {
	key: 0,
	class: "registration-batch-timing"
}, At = { key: 0 }, jt = { class: "registration-batch-dates" }, Mt = { key: 0 }, Nt = ["datetime", "title"], Pt = { key: 1 }, Ft = ["datetime", "title"], It = { class: "registration-batch-actions registration-batch-row-actions" }, Lt = [
	"aria-label",
	"aria-expanded",
	"aria-controls",
	"onClick"
], Rt = ["aria-label", "onClick"], zt = ["disabled", "onClick"], Bt = [
	"id",
	"hidden",
	"data-progress-state"
], Vt = {
	key: 0,
	class: "registration-step-note",
	role: "alert"
}, Ht = ["onClick"], Ut = {
	key: 1,
	class: "registration-step-note",
	role: "status"
}, Wt = { key: 0 }, Gt = { class: "registration-diagnostic-code" }, Kt = { key: 1 }, qt = { class: "registration-attempt-head" }, Jt = {
	key: 0,
	class: "registration-diagnostic-code"
}, Yt = { key: 1 }, Xt = { class: "registration-attempt-head" }, Zt = {
	key: 0,
	class: "registration-diagnostic-code"
}, Qt = { key: 1 }, $t = {
	key: 0,
	class: "registration-batch-notice"
}, en = {
	class: "registration-batch-footer registration-hint",
	"aria-live": "polite"
}, tn = /* @__PURE__ */ e({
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
		], u = m("all"), d = m(null), g = m(!1), v = S(() => i.batch?.items || []), b = S(() => i.batch && !i.batches.some((e) => String(e.batch_id) === String(i.batch?.batch_id)) ? [i.batch, ...i.batches] : i.batches), x = (e) => e.display_status || e.status || "";
		function C(e) {
			let t = x(e);
			return t === "success" || t === "failed" ? t : ["running", "stopping"].includes(t) ? "running" : [
				"pending",
				"queued",
				"waiting"
			].includes(t) ? "queued" : "other";
		}
		let w = S(() => {
			let e = {
				all: v.value.length,
				success: 0,
				failed: 0,
				running: 0,
				queued: 0,
				other: 0
			};
			for (let t of v.value) e[C(t)]++;
			return e;
		}), T = S(() => s.filter((e) => e.key !== "other" || w.value.other || u.value === "other")), D = S(() => u.value === "all" ? v.value : v.value.filter((e) => C(e) === u.value)), ee = S(() => D.value.find((e) => String(e.id) === d.value)), A = m(), j = m(""), M, te = S(() => {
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
		}), ne = (e, t, n) => {
			let r = (t ? Date.parse(G(t)) : n ?? NaN) - Date.parse(G(e));
			return Number.isFinite(r) && r >= 0 ? se(r) : "";
		}, re = S(() => ne(i.batch?.started_at, i.batch?.completed_at)), ie = (e) => e.toLocaleString("zh-CN"), P = (e) => z(z(e.progress).failure), F = S(() => {
			let e = Date.now();
			return D.value.map((t) => {
				let n = C(t), r = n === "running";
				return {
					job: t,
					tone: n,
					result: L(t, n),
					identity: [
						`#${t.id}`,
						t.email_source && i.sourceLabel(t.email_source),
						t.registration_driver && i.driverLabel(t.registration_driver),
						typeof t.retry_count == "number" && `人工重试 ${t.retry_count} 次`
					].filter(Boolean).join(" · "),
					elapsed: ne(t.started_at, t.completed_at, r ? e : void 0),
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
		function L(e, t) {
			let n = oe({
				...e,
				task_type: "registration"
			});
			if (n) return [n.label, n.secondary].filter(Boolean).join(" · ");
			if (t === "failed" || x(e) === "partial_success") {
				let t = e.error_info ? ae(z(e.error_info)) : "", n = G(P(e).label);
				return t && t !== "执行异常" ? t : n && Array.from(n).length <= 10 ? n : t || "执行异常";
			}
			return t === "running" || t === "queued" ? G(z(z(e.progress).current).label) : "";
		}
		function R(e) {
			return e.debug_state === "paused" ? "调试暂停" : i.statusLabel(e.display_status || x(e));
		}
		function B(e) {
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
			let t = e.status_counts || {}, n = Number(t.running || 0) + Number(t.stopping || 0), r = Number(t.pending || 0), i = e.created_at ? J(e.created_at).replace(/:\d{2}$/, "") : String(e.batch_id), a = Number(t.partial_success || 0);
			return `${i} · ${n || r ? `运行 ${n} / 等待 ${r}` : [
				`成功 ${t.success || 0}`,
				...a ? [`部分 ${a}`] : [],
				`失败 ${t.failed || 0}`
			].join(" / ")}`;
		}
		function U(e) {
			u.value = e, d.value = null, g.value = !1, e === "failed" && D.value.length === 1 && (d.value = String(D.value[0].id), g.value = !0);
		}
		function ce(e) {
			let t = String(e.id);
			d.value = d.value === t ? null : t, g.value = d.value !== null && C(e) === "failed";
		}
		function K() {
			M?.abort(), M = void 0, A.value = void 0, j.value = "";
		}
		let q = (e) => String(e?.operation_run_id ?? "");
		async function ue(e) {
			if (M || !i.active) return;
			let t = new AbortController();
			M = t, j.value = "";
			try {
				let n = await i.readProgress(e.id, t.signal);
				if (t.signal.aborted) return;
				if (!n.ok || !n.job || String(n.job.id) !== String(e.id) || !Array.isArray(z(n.job.progress).main_steps)) throw Error("阶段详情读取失败，请重试");
				if (q(e) && q(e) !== q(n.job)) throw Error("当前执行已更新，请刷新批次后重试");
				A.value = n.job;
			} catch (e) {
				!t.signal.aborted && !N(e) && (j.value = e instanceof Error ? e.message : "阶段详情读取失败，请重试");
			} finally {
				M === t && (M = void 0);
			}
		}
		return r(() => i.batchId, () => U("all")), r([
			() => i.active,
			() => i.batchId,
			ee,
			() => i.refreshGeneration
		], ([e, t, n, r], [, a, o, s]) => {
			if (!e || !n) {
				K(), e && i.batch && d.value !== null && (d.value = null, g.value = !1);
				return;
			}
			let c = t !== a || String(n.id) !== String(o?.id) || q(n) !== q(o) || x(n) !== (o && x(o)), l = r !== s;
			(c || l) && K(), (c || l || !A.value && !j.value || C(n) === "running") && ue(n);
		}), y(K), (n, r) => (t(), O("section", {
			class: "registration-batch",
			"aria-labelledby": "registration-batch-title",
			"aria-busy": e.loading
		}, [
			_("header", rt, [_("div", null, [_("div", it, [
				r[6] ||= _("h2", { id: "registration-batch-title" }, "任务批次进度", -1),
				e.batch ? (t(), O("span", {
					key: 0,
					class: "registration-state",
					"data-tone": te.value.tone
				}, h(te.value.label), 9, at)) : l("", !0),
				e.batch?.projection_delayed ? (t(), O("span", ot, "进度同步中")) : l("", !0)
			]), e.batch ? (t(), O("p", st, [
				_("span", null, h(ie(e.batch.total ?? w.value.all)) + " 个任务", 1),
				e.batch.workers ? (t(), O("span", ct, "并发 " + h(e.batch.workers), 1)) : l("", !0),
				re.value ? (t(), O("span", lt, "批次耗时 " + h(re.value), 1)) : l("", !0)
			])) : l("", !0)]), b.value.length ? (t(), O("div", ut, [
				_("select", {
					value: e.batchId,
					"aria-label": "选择任务批次",
					onChange: r[0] ||= (e) => o("select", e.target.value)
				}, [(t(!0), O(f, null, a(b.value, (e) => (t(), O("option", {
					key: String(e.batch_id),
					value: String(e.batch_id)
				}, h(H(e)), 9, ft))), 128))], 40, dt),
				e.actions.stopBatch ? (t(), O("button", {
					key: 0,
					type: "button",
					disabled: e.mutating,
					onClick: r[1] ||= (e) => o("batchAction", "stopBatch")
				}, "停止运行", 8, pt)) : l("", !0),
				e.actions.cancelBatch ? (t(), O("button", {
					key: 1,
					type: "button",
					disabled: e.mutating,
					onClick: r[2] ||= (e) => o("batchAction", "cancelBatch")
				}, "取消排队", 8, mt)) : l("", !0),
				e.actions.retryBatch ? (t(), O("button", {
					key: 2,
					type: "button",
					disabled: e.mutating,
					onClick: r[3] ||= (e) => o("batchAction", "retryBatch")
				}, "重跑失败", 8, ht)) : l("", !0)
			])) : l("", !0)]),
			e.error ? (t(), O("div", gt, [k(h(e.error) + " ", 1), _("button", {
				type: "button",
				onClick: r[4] ||= (e) => o("refresh")
			}, "刷新批次")])) : !e.batch || !v.value.length ? (t(), O("p", _t, h(e.loading ? "正在读取任务批次…" : "暂无注册任务批次"), 1)) : l("", !0),
			e.batch && w.value.all ? (t(), O(f, { key: 2 }, [
				_("div", vt, [(t(!0), O(f, null, a(T.value.slice(1), (e) => (t(), O("span", {
					key: e.key,
					"data-tone": e.key,
					style: p({ flexGrow: w.value[e.key] })
				}, null, 12, yt))), 128))]),
				_("div", bt, [(t(!0), O(f, null, a(T.value, (e) => (t(), O("button", {
					key: e.key,
					type: "button",
					"data-batch-filter": e.key,
					"aria-pressed": u.value === e.key,
					onClick: (t) => U(e.key)
				}, [e.key === "all" ? l("", !0) : (t(), O("span", {
					key: 0,
					class: "registration-status-dot",
					"data-tone": e.key,
					"aria-hidden": "true"
				}, null, 8, St)), k(h(e.label) + " " + h(ie(w.value[e.key])), 1)], 8, xt))), 128))]),
				(t(!0), O(f, null, a(F.value, ({ job: n, tone: i, result: s, identity: u, elapsed: p, started: m, completed: v }) => (t(), O("article", {
					key: String(n.id),
					class: "registration-batch-card",
					"data-tone": i
				}, [_("div", wt, [
					_("div", Tt, [_("strong", null, h(n.email || ([
						"pending",
						"queued",
						"waiting"
					].includes(x(n)) ? "等待执行…" : "准备邮箱中…")), 1), _("small", null, h(u), 1)]),
					_("div", Et, [_("span", {
						class: "registration-state",
						"data-tone": i
					}, h(R(n)), 9, Dt), s ? (t(), O("small", Ot, h(s), 1)) : l("", !0)]),
					p || m || v ? (t(), O("div", kt, [p ? (t(), O("strong", At, "运行耗时 " + h(p), 1)) : l("", !0), _("div", jt, [m ? (t(), O("small", Mt, [r[7] ||= k("开始 ", -1), _("time", {
						datetime: n.started_at || void 0,
						title: m.full
					}, h(m.label), 9, Nt)])) : l("", !0), v ? (t(), O("small", Pt, [r[8] ||= k("结束 ", -1), _("time", {
						datetime: n.completed_at || void 0,
						title: v.full
					}, h(v.label), 9, Ft)])) : l("", !0)])])) : l("", !0),
					_("div", It, [
						_("button", {
							type: "button",
							"aria-label": `查看阶段 · ${n.email || `任务 #${n.id}`}`,
							"aria-expanded": d.value === String(n.id),
							"aria-controls": `registration-stages-${n.id}`,
							onClick: (e) => ce(n)
						}, "阶段", 8, Lt),
						_("button", {
							type: "button",
							"aria-label": `查看日志 · ${n.email || `任务 #${n.id}`}`,
							onClick: (e) => o("log", n.id)
						}, "日志", 8, Rt),
						n.retryable ? (t(), O("button", {
							key: 0,
							type: "button",
							disabled: e.mutating,
							onClick: (e) => o("retry", n)
						}, h(n.retry_label || "重试"), 9, zt)) : l("", !0)
					])
				]), _("div", {
					id: `registration-stages-${n.id}`,
					class: "registration-batch-evidence",
					hidden: d.value !== String(n.id),
					"data-progress-state": d.value === String(n.id) ? j.value ? "error" : A.value ? "ready" : "loading" : void 0
				}, [d.value === String(n.id) ? (t(), O(f, { key: 0 }, [j.value ? (t(), O("p", Vt, [k(h(j.value) + " ", 1), _("button", {
					type: "button",
					onClick: (e) => ue(n)
				}, "重试读取", 8, Ht)])) : A.value ? l("", !0) : (t(), O("p", Ut, "正在读取阶段详情…")), A.value ? (t(), O(f, { key: 2 }, [
					c(tt, {
						job: A.value,
						active: e.active,
						inline: "",
						"focus-failure": g.value,
						onLog: (e) => o("log", n.id, e),
						onChild: r[5] ||= (e, t) => o("child", e, t)
					}, null, 8, [
						"job",
						"active",
						"focus-failure",
						"onLog"
					]),
					A.value.error_message ? (t(), O("details", Wt, [r[9] ||= _("summary", null, "原始错误摘要", -1), _("pre", Gt, h(V(A.value.error_message)), 1)])) : l("", !0),
					E(W)(A.value.attempts).length || E(W)(A.value.route_attempts).length ? (t(), O("details", Kt, [
						r[10] ||= _("summary", null, "尝试与线路记录", -1),
						(t(!0), O(f, null, a(E(W)(A.value.attempts), (n) => (t(), O("div", {
							key: E(G)(n.id || n.attempt_id),
							class: "registration-attempt-item"
						}, [_("span", qt, h(e.statusLabel(n.status)), 1), B(n.error_message) ? (t(), O("pre", Jt, h(V(n.error_message)), 1)) : (t(), O("p", Yt, h(n.error_message || "已记录"), 1))]))), 128)),
						(t(!0), O(f, null, a(E(W)(A.value.route_attempts), (n) => (t(), O("div", {
							key: E(G)(n.route_attempt_no),
							class: "registration-attempt-item"
						}, [_("span", Xt, "线路尝试 " + h(n.route_attempt_no || 1), 1), B(n.retry_reason) ? (t(), O("pre", Zt, h(V(n.retry_reason)), 1)) : (t(), O("p", Qt, h(n.retry_reason || e.statusLabel(n.status)), 1))]))), 128))
					])) : l("", !0)
				], 64)) : l("", !0)], 64)) : l("", !0)], 8, Bt)], 8, Ct))), 128)),
				D.value.length ? l("", !0) : (t(), O("p", $t, "没有符合条件的任务")),
				_("p", en, "显示 " + h(ie(D.value.length)) + " 条任务", 1)
			], 64)) : l("", !0)
		], 8, nt));
	}
}), $ = (e, t = {}) => P(e, t, fe), nn = (e) => ({
	method: "POST",
	headers: { "Content-Type": "application/json" },
	body: JSON.stringify(e ?? {})
});
function rn() {
	return {
		metadata: (e) => $("/api/email-sources", { signal: e }),
		summary: (e) => $("/api/summary", { signal: e }),
		jobs: (e, t) => $(`/api/jobs?${new URLSearchParams(Object.entries(e).map(([e, t]) => [e, String(t)]))}`, { signal: t }),
		progress: (e, t) => $(`/api/jobs/${encodeURIComponent(String(e))}/progress`, { signal: t }),
		create: (e, t) => $("/api/jobs", {
			...nn(e),
			signal: t
		}),
		action: (e, t = {}, n) => $(e, {
			...nn(t),
			signal: n
		}),
		log: (e, t) => $(`/api/jobs/${encodeURIComponent(String(e))}/log`, { signal: t }),
		debug: (e, t) => $(`/api/jobs/${encodeURIComponent(String(e))}/debug?limit=300`, { signal: t }),
		diagnostics: (e, t) => $(`/api/jobs/${encodeURIComponent(String(e))}/diagnostics?limit=100`, { signal: t }),
		compare: (e, t) => $(`/api/jobs/${encodeURIComponent(String(e))}/debug/compare`, { signal: t })
	};
}
// src/features/registration/useRegistration.ts
var an = [
	"pending",
	"queued",
	"waiting"
], on = ["running", "stopping"], sn = [...an, ...on], cn = [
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
], ln = [
	"failed",
	"partial_success",
	"interrupted",
	"request_unknown",
	"manual_reconcile",
	"attention_required"
], un = 1e4, dn = () => ({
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
}), fn = (e) => e instanceof Error ? e.message : "请求失败", pn = (e) => e == null ? "" : String(e).trim(), mn = (e) => encodeURIComponent(String(Y(e))), hn = () => ({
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
function gn(e) {
	let t = e.api || rn(), n = m(!!e.visible), r = m(!document.hidden), i = !1, a = S(() => n.value && r.value && !i), o = s({
		jobs: [],
		total: 0,
		batch: null,
		batches: [],
		meta: null,
		summary: null,
		view: e.view || "launch",
		loading: !1,
		error: "",
		query: dn(),
		batchId: "",
		batchRefreshGeneration: 0,
		statusCounts: {},
		facets: {},
		creating: !1,
		pendingActions: {},
		lastCreate: null,
		lastAction: null,
		detail: hn(),
		metaError: ""
	}), c = S(() => o.creating), l = S(() => {
		let e = o.meta?.capabilities?.features?.register;
		return o.metaError ? o.metaError : o.meta ? e?.enabled === !0 ? "" : String(e?.reason || "注册资格未确认，请刷新后重试") : o.metaError || "注册资格未确认，请刷新后重试";
	}), u = (t) => pe(t, void 0, e.notify), d = 0, f = 0, p = 0, h = 0, g = 0, _ = "", v, b, x, C = !1, w, T, E, D, O, k = "", A = 0, j = 0, M = !0, te, ne = /* @__PURE__ */ new Map(), re = 0, ie = !1, P = () => !i && r.value && o.detail.id !== null, ae = (e, t) => P() && e === g && String(o.detail.id) === String(t);
	function oe() {
		d++, w?.controller.abort(), w = void 0, o.loading = !1;
	}
	function F() {
		oe(), p++, T?.controller.abort(), T = void 0, h++, E?.controller.abort(), E = void 0;
	}
	function I() {
		window.clearInterval(v), window.clearInterval(b), v = b = void 0;
	}
	function L() {
		if (!a.value || re > 0) return !1;
		if (o.view === "tasks") return !0;
		let e = o.batch;
		return !e || String(e.batch_id) !== o.batchId || e.projection_delayed || ie ? !0 : sn.some((t) => Number(e.status_counts?.[t] || 0) > 0) || e.items.some((e) => sn.includes(String(e.status || "")));
	}
	function R(e) {
		for (let t of Object.keys(dn())) {
			let n = e[t];
			if (n !== void 0) {
				if (t === "page" || t === "page_size") {
					let e = Number(n);
					Number.isSafeInteger(e) && e > 0 && (o.query[t] = t === "page_size" ? Math.min(e, 500) : e);
				} else o.query[t] = String(n);
			}
		}
		if (e.progress_batch_id !== void 0) {
			let t = pn(e.progress_batch_id);
			t !== o.batchId && (o.batchId = t, o.batch = null);
		}
	}
	function z(e = {}, n = !1) {
		if (R(e), !a.value || e.automatic && !L()) return Promise.resolve();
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
					(c === "launch" || e.automatic) && (i.progress_detail = 0), c === "tasks" && e.automatic && k === r && Date.now() - A < 3e4 && (i.include_facets = 0);
					let a = await t.jobs(i, s.signal);
					if (!p()) return;
					if (Object.prototype.hasOwnProperty.call(a, "status_counts") && (o.statusCounts = a.status_counts || {}), c === "launch") {
						o.batches = a.progress_batches || [];
						let e = a.progress_batch || null;
						if (!e && o.batchId) {
							let e = pn(o.batches[0]?.batch_id);
							if (e !== o.batchId && (o.batchId = e, o.batch = null, e && !n)) continue;
						}
						!o.batchId && e?.batch_id && (o.batchId = pn(e.batch_id)), o.batch = e, o.batchRefreshGeneration = l;
					} else {
						o.total = Math.max(0, Number(a.total ?? a.items?.length ?? 0) || 0), Object.prototype.hasOwnProperty.call(a, "facets") && (o.facets = a.facets || {}, k = r, A = Date.now());
						let e = Math.max(1, Math.ceil(o.total / o.query.page_size));
						if (o.query.page > e) {
							if (o.query.page = e, !n) continue;
							throw Error("列表范围已变化，请刷新后重试");
						}
						o.jobs = a.items || [];
					}
					o.error = "", ie = !1, _ = JSON.stringify({
						view: c,
						batchId: o.batchId,
						...o.query
					});
					return;
				}
			} catch (e) {
				p() && !N(e) && (o.error = fn(e));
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
	function se(e) {
		return z({ progress_batch_id: pn(e) });
	}
	function B(e, n) {
		return t.progress(Y(e), n);
	}
	function V(e) {
		return z({
			...e,
			page: e.page ?? 1
		});
	}
	function H(e) {
		return z({ page: e });
	}
	function U(e) {
		return z({
			page: 1,
			page_size: e
		});
	}
	function ce(e) {
		o.summary = e;
	}
	function W(e) {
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
				e === p && a.value && ce(r);
			} catch (t) {
				e === p && a.value && !N(t) && W({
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
		if (e && (M = !0), !a.value || !M && o.meta && Date.now() - j < un) return Promise.resolve();
		let n = ++h, r = new AbortController(), i = (async () => {
			try {
				let e = await t.metadata(r.signal);
				if (n !== h || !a.value) return;
				o.meta = {
					...e,
					sources: Array.isArray(e.sources) ? e.sources : []
				}, o.metaError = "", j = Date.now(), M = !1;
			} catch (e) {
				if (n === h && a.value && !N(e)) {
					let t = fn(e);
					o.metaError = /[\u3400-\u9fff]/.test(t) ? t : `邮箱来源读取失败，请稍后重试${t ? `（${t}）` : ""}`;
				}
			} finally {
				n === h && (E = void 0);
			}
		})();
		return E = {
			version: n,
			promise: i,
			controller: r
		}, i;
	}
	function q(e = !1) {
		I(), a.value && (K(e), z({ coalesce: !0 }, !0), G(), v = window.setInterval(() => {
			z({ automatic: !0 });
		}, 5e3), b = window.setInterval(() => {
			T || G(), K(!0);
		}, 1e4));
	}
	function J(e) {
		n.value !== e && (n.value = e, e ? q(!0) : (I(), F()));
	}
	function le(e) {
		["launch", "tasks"].includes(e) && o.view !== e && (o.view = e, oe(), z({ coalesce: !0 }));
	}
	function ue(e, t = "已受理") {
		let n = e.message || e.warning || (e.started_count == null ? e.deleted_count == null ? e.cancelled == null ? t : `已取消 ${e.cancelled} 个排队任务` : `已删除 ${e.deleted_count} 个任务` : `已提交 ${e.started_count} 个失败任务`), r = Array.isArray(e.skipped) ? e.skipped.length : 0;
		u(String(n) + (r ? `，跳过 ${r} 个` : ""));
	}
	function de(e) {
		let t = pn(e.jobs?.[0]?.batch_id || e.job?.batch_id || e.batch_id);
		t && t !== o.batchId && (o.batchId = t, o.batch = null);
	}
	function fe(e, n = {}) {
		let r = JSON.stringify([e, n]), i = ne.get(r);
		if (i) return i;
		o.pendingActions[r] = !0, re += 1, F();
		let a = (async () => {
			try {
				let r = await t.action(e, n);
				return o.lastAction = r, de(r), ie = !0, ue(r), /\/delete(?:-bulk)?$/.test(e) && o.detail.id !== null && (Array.isArray(r.deleted) ? r.deleted : r.deleted === !0 ? [e.split("/").at(-2)] : []).some((e) => String(e) === String(o.detail.id)) && ye(), z(), o.detail.id !== null && Z(), r;
			} catch (e) {
				throw u(fn(e)), e;
			} finally {
				--re, ne.delete(r), delete o.pendingActions[r];
			}
		})();
		return ne.set(r, a), a;
	}
	function me(e) {
		if (te) return te;
		if (l.value) {
			let e = l.value;
			return u(e), Promise.reject(Error(e));
		}
		return !Number.isSafeInteger(e.count) || e.count < 1 || !Number.isSafeInteger(e.workers) || e.workers < 1 ? Promise.reject(/* @__PURE__ */ Error("注册数量与并发线程数必须为有效的正整数")) : (o.creating = !0, te = (async () => {
			try {
				let n = await t.create({ ...e });
				return o.lastCreate = n, de(n), ue(n, `已提交 ${n.submitted || 0} 个任务`), z(), n;
			} catch (e) {
				throw u(fn(e)), e;
			} finally {
				o.creating = !1, te = void 0;
			}
		})(), te);
	}
	function X(e) {
		let t = o.batch?.items || [], n = (e) => String(e.display_status || e.status || "");
		return e === "stopBatch" ? t.filter((e) => on.includes(n(e))) : e === "cancelBatch" ? t.filter((e) => an.includes(n(e))) : t.filter((e) => {
			let t = String(e.status || "");
			return t === "cancelled" || t === "stopped" ? !1 : ln.includes(n(e)) && e.retryable;
		});
	}
	let he = S(() => ({
		stopBatch: !!o.batchId && X("stopBatch").length > 0,
		cancelBatch: !!o.batchId && X("cancelBatch").length > 0,
		retryBatch: X("retryBatch").length > 0
	}));
	async function ge(t, n, r = [], i = !1) {
		let a = t === "stopBatch" || t === "cancelBatch" || t === "retryBatch" ? X(t) : [], s = t === "retryBulk" || t === "deleteBulk" ? r.map((e) => Y(e)) : a.map((e) => Y(e.id));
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
		}, l = t === "retry" && n?.retry_action === "codex" ? "仅补跑 Codex 授权" : t === "retry" && n?.retry_action === "twofa" ? "重新登录检查并补齐 Authenticator 2FA" : t === "retry" && n?.retry_action === "registration_resume" ? "使用已保存账号密码继续邮箱验证" : "有原邮箱则复用，没有原邮箱则重新领取；已创建账号的任务按缺失步骤补跑，不能重试的由后端校验", d = t === "retry" || t === "retryBulk" || t === "retryBatch" ? `\n${l}。原任务记录和日志会保留。` : t === "stop" || t === "stopBatch" ? "\n任务会在当前步骤检查点退出。" : t === "cancelAll" || t === "cancelBatch" ? "\n运行中的任务不受影响。" : "", f = encodeURIComponent(o.batchId), p = n ? mn(n.id) : "";
		return await (e.confirm ? e.confirm(`确定${c[t]}吗？${d}`) : window.confirm(`确定${c[t]}吗？${d}`)) ? fe(...{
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
	async function Z(e = C, n = !1) {
		if (!P()) return;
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
			C = !0, o.detail.error = "";
		} catch (e) {
			s() && !N(e) && (o.detail.error = fn(e));
		} finally {
			s() && (o.detail.loading = !1, cn.includes(String(o.detail.job?.status || "")) || (x = window.setTimeout(() => void Z(), 2e3)));
		}
	}
	function ve(t, n) {
		let r = Y(t), i = [...o.jobs, ...o.batch?.items || []].find((e) => String(e.id) === String(r));
		i?.operation_task_id && e.openTask ? e.openTask(i.operation_task_id, i.operation_run_id || null, n || null) : (_e(), C = !1, o.detail = {
			...hn(),
			id: r
		}, Z(!1, !0));
	}
	function ye() {
		_e(), C = !1, o.detail = hn();
	}
	async function be(e) {
		let n = Y(e);
		if (!ae(g, n)) return null;
		O?.abort();
		let r = new AbortController();
		O = r;
		let i = () => P() && O === r && !r.signal.aborted && String(o.detail.id) === String(n);
		o.detail.comparing = !0, o.detail.compareError = "";
		try {
			let e = await t.compare(n, r.signal);
			return i() ? (o.detail.comparison = e, e) : null;
		} catch (e) {
			if (i() && !N(e)) throw o.detail.compareError = fn(e), e;
			return null;
		} finally {
			i() && (o.detail.comparing = !1, O = void 0);
		}
	}
	function xe() {
		r.value = !document.hidden, r.value ? (q(!0), o.detail.id !== null && Z()) : (I(), F(), _e());
	}
	function Se() {
		i = !0, I(), F(), _e(), document.removeEventListener("visibilitychange", xe);
	}
	return document.addEventListener("visibilitychange", xe), ee() && y(Se), {
		state: o,
		active: a,
		creating: c,
		registrationUnavailable: l,
		ensureMeta: K,
		load: z,
		loadSummary: G,
		renderEmailSupply: W,
		applySummary: ce,
		setVisible: J,
		setView: le,
		setBatch: se,
		updateQuery: V,
		setPage: H,
		setSize: U,
		shouldPollJobs: L,
		create: me,
		action: fe,
		executeAction: ge,
		compare: be,
		openLog: ve,
		refreshDetail: Z,
		closeDetail: ye,
		notify: u,
		terminalStatuses: cn,
		activeStatuses: sn,
		batchActions: he,
		readBatchProgress: B,
		dispose: Se
	};
}
// src/features/registration/RegistrationPage.vue?vue&type=script&setup=true&lang.ts
var _n = ["data-view"], vn = { class: "registration-launch" }, yn = {
	class: "registration-summary",
	"aria-label": "注册与本地邮箱概览"
}, bn = {
	class: "registration-launch-panel",
	"aria-labelledby": "registration-launch-title"
}, xn = { class: "registration-launcher" }, Sn = ["disabled", "aria-describedby"], Cn = ["value"], wn = { class: "registration-debug" }, Tn = ["disabled", "title"], En = { class: "registration-hint registration-hint-bar" }, Dn = {
	id: "registrationEmailSupplyHint",
	class: "registration-supply-note"
}, On = { class: "ui-list registration-tasks" }, kn = {
	class: "ui-list-toolbar registration-count-row",
	"data-registration-count-row": ""
}, An = { class: "ui-list-toolbar__main registration-count-main" }, jn = { class: "ui-list-count registration-count" }, Mn = {
	key: 0,
	class: "registration-selection",
	role: "status"
}, Nn = { class: "ui-list-toolbar__actions registration-count-actions" }, Pn = {
	class: "registration-toolbar",
	role: "group",
	"aria-label": "注册任务操作"
}, Fn = ["disabled"], In = ["disabled"], Ln = { class: "registration-mobile-filter" }, Rn = {
	key: 0,
	class: "ui-list-feedback is-error registration-list-error",
	role: "alert"
}, zn = {
	class: "ui-table-scroll registration-table-wrap",
	tabindex: "0",
	"aria-label": "注册任务列表，可横向滚动"
}, Bn = { key: 2 }, Vn = { class: "ui-col-check" }, Hn = [
	"aria-label",
	"checked",
	"disabled",
	"onChange"
], Un = { class: "registration-col-email" }, Wn = ["title"], Gn = { key: 0 }, Kn = { class: "registration-row-actions" }, qn = { class: "ui-row-actions registration-row-actions-inner" }, Jn = ["onClick"], Yn = ["onUpdate:modelValue"], Xn = ["onClick"], Zn = ["onClick"], Qn = ["onClick"], $n = ["disabled", "onClick"], er = { class: "registration-dialog-title" }, tr = { id: "registration-log-title" }, nr = ["title"], rr = { class: "registration-dialog-body" }, ir = {
	key: 0,
	class: "registration-dialog-status"
}, ar = {
	key: 1,
	class: "registration-dialog-error",
	role: "alert"
}, or = { class: "registration-dialog-log" }, sr = {
	key: 3,
	class: "registration-dialog-section"
}, cr = { class: "registration-dialog-actions" }, lr = ["disabled"], ur = ["href"], dr = { key: 0 }, fr = {
	key: 1,
	class: "registration-dialog-error",
	role: "alert"
}, pr = {
	key: 4,
	class: "registration-dialog-section"
}, mr = ["href"], hr = { class: "registration-dialog-details" }, gr = /* @__PURE__ */ e({
	__name: "RegistrationPage",
	props: { deps: {} },
	setup(e, { expose: s }) {
		let d = e, y = gn(d.deps), { state: C } = y, D = te({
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
		function ee() {
			D.resetColumns(), y.notify("已恢复默认列宽");
		}
		let j = [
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
		], N = m();
		ue(N, () => C.detail.id !== null, () => y.active.value);
		let P = m(1), F = m(3), I = m(""), L = m(!1), R = m(""), z = m(""), se = m(""), B = m(""), V = m(""), H = m(""), U = m(""), W = m(""), G = m(1), K = m(20), q = m(/* @__PURE__ */ new Set()), Y = m({}), fe = S(() => C.view === "launch"), pe = S(() => C.view === "tasks"), me = S(() => C.jobs), X = m(null), he = S(() => ({
			id: z.value,
			email: se.value,
			email_source: B.value,
			status: R.value,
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
		}, _e = S(() => Object.entries(he.value).filter(([, e]) => e).map(([e, t]) => ({
			key: e,
			label: `${ge[e]}：${e === "status" ? Pe(t) : e === "email_source" ? Ne(t) : t}`,
			removeLabel: `清除${ge[e]}筛选`
		})));
		function Z(e, t) {
			let n = {
				id: z,
				email: se,
				email_source: B,
				status: R,
				proxy: V,
				error: H,
				date_from: U,
				date_to: W
			};
			n[e].value = t, X.value = null, He();
		}
		let ve = (e) => oe({
			...e,
			task_type: e.job_type || "registration"
		}), ye = (e) => ve(e)?.label || (e.error_info ? ae(e.error_info) : e.error_message ? "执行异常" : "—"), be = S(() => C.statusCounts.active ?? [
			"pending",
			"running",
			"stopping"
		].reduce((e, t) => e + Number((Object.keys(C.statusCounts).length ? C.statusCounts : C.batch?.status_counts || {})[t] || 0), 0)), Se = S(() => !!C.meta?.manual_mode), Ce = m(!1), we = S(() => {
			let e = new Map((C.meta?.sources || []).map((e) => [String(e.value), {
				value: String(e.value),
				label: e.label || String(e.value)
			}])), t = C.facets.email_source;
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
		}), Te = S(() => Se.value ? [{
			value: "manual",
			label: "手动配置邮箱"
		}] : C.meta?.sources?.filter((e) => e.enabled === !0) || []), Ee = S(() => C.metaError || C.meta && (y.registrationUnavailable.value || (Te.value.length ? "" : "没有可用的邮箱来源。请先导入本地邮箱，再重新选择。")) || ""), De = S(() => Ee.value || C.metaError || (C.meta ? Se.value ? "使用手动配置的邮箱来源。" : I.value ? "" : "请选择本批使用的邮箱来源。" : "正在读取邮箱来源…")), Oe = S(() => C.summary?.email_supply || {}), ke = (e) => {
			let t = Oe.value[e];
			return Number.isInteger(t) && Number(t) >= 0 ? t : Oe.value.status === "error" ? "读取失败" : "未知";
		}, Ae = S(() => `仅统计本地库存；用完后请手动导入；邮箱由 Email Butler 等邮箱服务准备${Oe.value.reason ? `；${Oe.value.reason}` : ""}`), je = S(() => [
			{
				label: "已注册",
				value: C.summary?.accounts ?? "—"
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
		]), Me = (e) => C.meta?.registration_drivers?.find((t) => String(t.value) === String(e))?.label || {
			protocol: "本地优化 Protocol（历史）",
			protocol_oss: "开源 Protocol（历史）",
			protocol_oss_2: "开源protocol-2",
			sentinel_rs: "Rust sentinel-rs",
			roxy: "本地 Roxy",
			roxy_oss: "开源 Roxy（历史）"
		}[String(e || "")] || String(e || "未知"), Ne = (e) => we.value.find((t) => String(t.value) === String(e))?.label || String(e || "-"), Pe = (e) => ({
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
		let Ie = async (e) => d.deps.confirm ? await d.deps.confirm(e) : window.confirm(e);
		function Le(e) {
			e || (X.value = null), y.setVisible(e);
		}
		function Re(e) {
			X.value = null, y.setView(e);
		}
		function ze(e) {
			let t = N.value;
			if (!t || e.target !== t) return;
			let n = t.getBoundingClientRect();
			(e.clientX < n.left || e.clientX > n.right || e.clientY < n.top || e.clientY > n.bottom) && y.closeDetail();
		}
		async function Be() {
			if (C.creating || Ce.value) return;
			if (Ee.value) {
				y.notify(Ee.value);
				return;
			}
			let e = Number(P.value), t = Number(F.value);
			if (!Number.isSafeInteger(e) || e < 1) {
				y.notify("注册数量必须为有效的正整数");
				return;
			}
			if (!Number.isSafeInteger(t) || t < 1) {
				y.notify("并发线程数必须为有效的正整数");
				return;
			}
			if (!Te.value.some((e) => e.value === I.value)) {
				y.notify("请选择本次注册使用的邮箱来源");
				return;
			}
			let n = {
				count: e,
				workers: t,
				email_source: I.value,
				debug_enabled: L.value
			};
			Ce.value = !0;
			try {
				if (be.value > 0 && !await Ie(`当前任务表里已有 ${be.value} 个任务在跑或排队，这次会再加 ${e} 个，确定继续？`)) return;
				let t = await y.create(n);
				Number.isSafeInteger(t?.workers) && t.workers > 0 && (F.value = t.workers);
			} catch {} finally {
				Ce.value = !1;
			}
		}
		async function Q(e, t) {
			let n = Array.from(q.value);
			try {
				await y.executeAction(e, t, n, L.value), (e === "deleteBulk" || e === "retryBulk") && (q.value = /* @__PURE__ */ new Set());
			} catch {}
		}
		function Ve() {
			R.value = z.value = se.value = B.value = V.value = H.value = U.value = W.value = "", G.value = 1, y.load(qe());
		}
		function He() {
			G.value = 1, y.load(qe());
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
			G.value = 1, y.setBatch(e);
		}
		function qe() {
			return {
				status: R.value,
				id: z.value,
				email: se.value,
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
			let t = String(Y.value[String(e.id)] || "").trim();
			t ? y.action("/api/manual-otp", {
				email: e.email,
				code: t,
				job_id: e.id
			}).then(() => {
				Y.value = {
					...Y.value,
					[String(e.id)]: ""
				};
			}).catch(() => {}) : y.notify("请先填写邮箱验证码");
		}
		async function Ye() {
			if (C.detail.id != null) try {
				await y.compare(C.detail.id);
			} catch {}
		}
		return s({
			create: y.create,
			runAction: y.executeAction,
			setBatch: y.setBatch,
			loadSources: () => y.ensureMeta(!0),
			load: y.load,
			ensureMeta: y.ensureMeta,
			setVisible: Le,
			setView: Re,
			loadSummary: y.loadSummary,
			renderEmailSupply: y.renderEmailSupply,
			applySummary: y.applySummary,
			action: y.action,
			openLog: y.openLog,
			closeDetail: y.closeDetail
		}), r(() => ({ ...C.query }), (e) => {
			G.value = e.page, K.value = e.page_size, z.value = e.id, se.value = e.email, B.value = e.email_source, R.value = e.status, V.value = e.proxy, H.value = e.error, U.value = e.date_from, W.value = e.date_to;
		}, { immediate: !0 }), r([Se, Te], () => {
			Se.value ? I.value = "manual" : Te.value.some((e) => e.value === I.value) || (I.value = "");
		}, { immediate: !0 }), o(() => {
			y.ensureMeta();
		}), (r, o) => (t(), O("div", {
			class: "registration-vue-page",
			"data-view": E(C).view
		}, [
			i(_("section", vn, [
				_("dl", yn, [(t(!0), O(f, null, a(je.value, (e) => (t(), O("div", { key: e.label }, [_("dt", null, h(e.label), 1), _("dd", null, h(typeof e.value == "number" ? e.value.toLocaleString("zh-CN") : e.value), 1)]))), 128))]),
				_("section", bn, [o[26] ||= _("h2", { id: "registration-launch-title" }, "新建注册批次", -1), _("form", {
					novalidate: "",
					onSubmit: b(Be, ["prevent"])
				}, [_("div", xn, [
					_("label", null, [o[22] ||= k("邮箱来源 ", -1), i(_("select", {
						"onUpdate:modelValue": o[0] ||= (e) => I.value = e,
						disabled: !E(C).meta || Se.value || !Te.value.length,
						"aria-describedby": De.value ? "registration-launch-hint registrationEmailSupplyHint" : "registrationEmailSupplyHint"
					}, [o[21] ||= _("option", { value: "" }, "请选择本次邮箱来源", -1), (t(!0), O(f, null, a(Te.value, (e) => (t(), O("option", {
						key: String(e.value),
						value: String(e.value)
					}, h(e.label || e.value), 9, Cn))), 128))], 8, Sn), [[u, I.value]])]),
					_("label", null, [o[23] ||= k("注册数量", -1), i(_("input", {
						"onUpdate:modelValue": o[1] ||= (e) => P.value = e,
						min: "1",
						type: "number",
						inputmode: "numeric"
					}, null, 512), [[
						w,
						P.value,
						void 0,
						{ number: !0 }
					]])]),
					_("label", null, [o[24] ||= k("并发线程", -1), i(_("input", {
						"onUpdate:modelValue": o[2] ||= (e) => F.value = e,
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
					_("label", wn, [i(_("input", {
						"onUpdate:modelValue": o[3] ||= (e) => L.value = e,
						type: "checkbox"
					}, null, 512), [[v, L.value]]), o[25] ||= k(" 调试模式", -1)]),
					_("button", {
						type: "submit",
						class: "registration-start",
						disabled: E(C).creating || Ce.value || !I.value || !!Ee.value,
						title: Ee.value || void 0
					}, h(E(C).creating ? "提交中…" : "开始注册"), 9, Tn)
				]), _("p", En, [
					De.value ? (t(), O("span", {
						key: 0,
						id: "registration-launch-hint",
						class: x(["registration-hint-badge", { "registration-warning": Ee.value }]),
						role: "status"
					}, h(De.value), 3)) : l("", !0),
					E(C).metaError ? (t(), O("button", {
						key: 1,
						type: "button",
						class: "ui-link",
						"data-registration-source-retry": "",
						onClick: o[4] ||= (e) => E(y).ensureMeta(!0)
					}, "重试")) : l("", !0),
					_("span", Dn, h(Ae.value), 1)
				])], 32)]),
				fe.value ? (t(), g(tn, {
					key: 0,
					batch: E(C).batch,
					batches: E(C).batches,
					"batch-id": E(C).batchId,
					"refresh-generation": E(C).batchRefreshGeneration,
					active: E(y).active.value,
					loading: E(C).loading,
					error: E(C).error,
					actions: E(y).batchActions.value,
					mutating: Object.keys(E(C).pendingActions).length > 0,
					"status-label": Pe,
					"source-label": Ne,
					"driver-label": Me,
					"read-progress": E(y).readBatchProgress,
					onSelect: Ke,
					onRefresh: o[5] ||= (e) => E(y).load(),
					onBatchAction: o[6] ||= (e) => Q(e),
					onRetry: o[7] ||= (e) => Q("retry", e),
					onLog: E(y).openLog,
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
				])) : l("", !0)
			], 512), [[T, fe.value]]),
			i(_("section", On, [
				_("div", kn, [_("div", An, [
					_("span", jn, "共 " + h(E(C).total.toLocaleString()) + " 条任务", 1),
					q.value.size ? (t(), O("span", Mn, "已选 " + h(q.value.size) + " 项", 1)) : l("", !0),
					c(M, {
						items: _e.value,
						onRemove: o[9] ||= (e) => Z(e, "")
					}, null, 8, ["items"])
				]), _("div", Nn, [
					_("div", Pn, [
						_("button", {
							type: "button",
							class: x(["ui-button registration-toolbar-bulk", { "is-idle": !q.value.size }]),
							onClick: o[10] ||= (e) => Q("retryBulk"),
							disabled: !q.value.size
						}, "重试", 10, Fn),
						_("button", {
							type: "button",
							class: x(["ui-button ui-button--danger registration-toolbar-bulk", { "is-idle": !q.value.size }]),
							onClick: o[11] ||= (e) => Q("deleteBulk"),
							disabled: !q.value.size
						}, "删除", 10, In),
						_("button", {
							type: "button",
							class: "ui-button",
							onClick: o[12] ||= (e) => Q("cancelAll")
						}, "取消排队"),
						_("button", {
							type: "button",
							class: "ui-button",
							onClick: He
						}, "刷新")
					]),
					_("button", {
						type: "button",
						class: "ui-link",
						"aria-label": "恢复注册任务列宽",
						onClick: ee
					}, "恢复列宽"),
					_("span", Ln, [c(xe, {
						values: he.value,
						sources: we.value,
						open: X.value === "all",
						"onUpdate:open": o[13] ||= (e) => X.value = e ? "all" : null,
						onChange: Z
					}, null, 8, [
						"values",
						"sources",
						"open"
					])]),
					_e.value.length ? (t(), O("button", {
						key: 0,
						type: "button",
						class: "ui-link",
						onClick: Ve
					}, "清筛")) : l("", !0)
				])]),
				E(C).error ? (t(), O("div", Rn, [k(h(E(C).error) + " ", 1), _("button", {
					type: "button",
					class: "ui-link",
					onClick: He
				}, "重试")])) : l("", !0),
				_("div", zn, [_("table", {
					class: "ui-table ui-table--sticky-end registration-table",
					style: p({ "--ui-table-width": `${E(D).total.value}px` })
				}, [
					_("colgroup", null, [(t(!0), O(f, null, a(E(D).widths.value, (e, n) => (t(), O("col", {
						key: n,
						style: p({ width: `${e}px` })
					}, null, 4))), 128))]),
					_("thead", null, [_("tr", null, [(t(), O(f, null, a(j, (e, n) => _("th", {
						key: e.label,
						class: x({ "ui-col-check": n === 0 })
					}, [n === 0 ? (t(), O("input", {
						key: 0,
						type: "checkbox",
						"aria-label": "选择本页可操作任务",
						onChange: Ue
					}, null, 32)) : e.filter ? (t(), g(xe, {
						key: 1,
						column: e.filter,
						values: he.value,
						sources: we.value,
						open: X.value === e.filter,
						"onUpdate:open": (t) => X.value = t ? e.filter : null,
						onChange: Z
					}, null, 8, [
						"column",
						"values",
						"sources",
						"open",
						"onUpdate:open"
					])) : (t(), O("span", Bn, h(e.label), 1)), n < j.length - 1 ? (t(), g(ne, {
						key: 3,
						label: e.label,
						onStart: (e) => E(D).resize(n, e),
						onNudge: (e) => E(D).resizeWithKeyboard(n, e)
					}, null, 8, [
						"label",
						"onStart",
						"onNudge"
					])) : l("", !0)], 2)), 64))])]),
					_("tbody", null, [me.value.length ? l("", !0) : (t(), g(re, {
						key: 0,
						colspan: 11,
						loading: E(C).loading,
						"loading-title": "正在加载任务…",
						title: "暂无匹配任务"
					}, null, 8, ["loading"])), (t(!0), O(f, null, a(me.value, (e) => (t(), O("tr", {
						key: String(e.id),
						class: x({ "is-selected": q.value.has(String(e.id)) })
					}, [
						_("td", Vn, [_("input", {
							type: "checkbox",
							"aria-label": `选择任务 ${e.id}`,
							checked: q.value.has(String(e.id)),
							disabled: ["running", "stopping"].includes(String(e.status)),
							onChange: (t) => We(e.id, t)
						}, null, 40, Hn)]),
						_("td", null, [c(A, {
							text: `#${e.id}`,
							secondary: e.parent_job_id ? `↳ #${e.parent_job_id}` : void 0
						}, null, 8, ["text", "secondary"])]),
						_("td", Un, [c(A, {
							text: String(e.email || "—"),
							title: e.email ? String(e.email) : void 0
						}, null, 8, ["text", "title"])]),
						_("td", null, [c(A, { text: Ne(e.email_source) }, null, 8, ["text"])]),
						_("td", null, [c(A, { text: Me(e.registration_driver) }, null, 8, ["text"])]),
						_("td", null, [c(A, {
							text: Ge(e),
							secondary: String(e.proxy_status || "")
						}, null, 8, ["text", "secondary"])]),
						_("td", null, [_("span", {
							class: x(["ui-badge registration-status-badge", `ui-badge--${Fe(e)}`]),
							title: Pe(e.debug_state === "paused" ? "debug_paused" : e.display_status || e.status)
						}, h(Pe(e.debug_state === "paused" ? "debug_paused" : e.display_status || e.status)), 11, Wn)]),
						_("td", null, [c(A, {
							class: "ui-time",
							text: E(le)(e.started_at).text,
							secondary: E(le)(e.started_at).secondary,
							title: E(J)(e.started_at)
						}, null, 8, [
							"text",
							"secondary",
							"title"
						])]),
						_("td", null, [c(A, {
							class: "ui-time",
							text: E(le)(e.completed_at).text,
							secondary: E(le)(e.completed_at).secondary,
							title: E(J)(e.completed_at)
						}, null, 8, [
							"text",
							"secondary",
							"title"
						])]),
						_("td", null, [e.error_message || e.error_info || ve(e) ? (t(), g(ie, {
							key: 0,
							"data-registration-result": "",
							label: ye(e),
							secondary: ve(e)?.secondary,
							title: String(e.error_message || ye(e)),
							tone: ve(e)?.tone || "danger"
						}, {
							details: n(() => [_("p", null, h(e.error_message || ye(e)), 1), e.error_info && !ve(e) ? (t(), O("p", Gn, h(e.error_info), 1)) : l("", !0)]),
							_: 2
						}, 1032, [
							"label",
							"secondary",
							"title",
							"tone"
						])) : (t(), g(A, {
							key: 1,
							text: "—"
						}))]),
						_("td", Kn, [_("div", qn, [
							_("button", {
								type: "button",
								class: "ui-link",
								onClick: (t) => E(y).openLog(e.id)
							}, "日志", 8, Jn),
							e.manual_otp_required && e.status === "running" ? (t(), O(f, { key: 0 }, [i(_("input", {
								"onUpdate:modelValue": (t) => Y.value[String(e.id)] = t,
								class: "registration-otp-input",
								placeholder: "邮箱验证码"
							}, null, 8, Yn), [[w, Y.value[String(e.id)]]]), _("button", {
								type: "button",
								class: "ui-button registration-otp-btn",
								onClick: (t) => Je(e)
							}, "提交验证码", 8, Xn)], 64)) : l("", !0),
							[
								"pending",
								"running",
								"stopping"
							].includes(String(e.status)) ? (t(), O("button", {
								key: 1,
								type: "button",
								class: "ui-link ui-link--danger",
								onClick: (t) => Q("stop", e)
							}, "停止", 8, Zn)) : l("", !0),
							e.retryable ? (t(), O("button", {
								key: 2,
								type: "button",
								class: "ui-link",
								onClick: (t) => Q("retry", e)
							}, "重试", 8, Qn)) : l("", !0),
							_("button", {
								type: "button",
								class: "ui-link ui-link--danger",
								disabled: ["running", "stopping"].includes(String(e.status)),
								onClick: (t) => Q("delete", e)
							}, "删除", 8, $n)
						])])
					], 2))), 128))])
				], 4)]),
				c(de, {
					label: "注册任务分页",
					page: G.value,
					size: K.value,
					total: E(C).total,
					busy: E(C).loading,
					"onUpdate:page": o[14] ||= (e) => {
						G.value = e, E(y).load(qe());
					},
					"onUpdate:size": o[15] ||= (e) => {
						K.value = e, G.value = 1, E(y).load(qe());
					}
				}, null, 8, [
					"page",
					"size",
					"total",
					"busy"
				])
			], 512), [[T, pe.value]]),
			_("dialog", {
				ref_key: "logDialog",
				ref: N,
				class: "registration-dialog registration-log-dialog",
				"aria-labelledby": "registration-log-title",
				onCancel: o[19] ||= b((...e) => E(y).closeDetail && E(y).closeDetail(...e), ["prevent"]),
				onClose: o[20] ||= (...e) => E(y).closeDetail && E(y).closeDetail(...e),
				onClick: ze
			}, [_("header", null, [_("div", er, [_("h2", tr, "任务 #" + h(E(C).detail.id) + " 日志", 1), E(C).detail.job ? (t(), O(f, { key: 0 }, [E(C).detail.job.email ? (t(), O("span", {
				key: 0,
				class: "registration-dialog-email",
				title: String(E(C).detail.job.email)
			}, h(E(C).detail.job.email), 9, nr)) : l("", !0), _("span", { class: x(["ui-badge registration-status-badge", `ui-badge--${Fe(E(C).detail.job)}`]) }, h(Pe(E(C).detail.job.debug_state === "paused" ? "debug_paused" : E(C).detail.job.display_status || E(C).detail.job.status)), 3)], 64)) : l("", !0)]), _("button", {
				type: "button",
				class: "ui-button registration-dialog-close",
				onClick: o[16] ||= (...e) => E(y).closeDetail && E(y).closeDetail(...e)
			}, "关闭")]), _("div", rr, [
				E(C).detail.loading ? (t(), O("p", ir, "加载中…")) : l("", !0),
				E(C).detail.error ? (t(), O("p", ar, h(E(C).detail.error), 1)) : l("", !0),
				["ready", "stale"].includes(E(C).detail.job?.diagnostic_state) ? (t(), g(ce, {
					key: 2,
					diagnostic: E(C).detail.job.diagnostic,
					state: E(C).detail.job.diagnostic_state,
					revision: E(C).detail.job.diagnostic_revision,
					raw: E(C).detail.job.error_message,
					onChild: o[17] ||= (t, n) => e.deps.openTask?.(t, n)
				}, null, 8, [
					"diagnostic",
					"state",
					"revision",
					"raw"
				])) : l("", !0),
				_("pre", or, h(E(C).detail.log || "（暂无日志）"), 1),
				E(C).detail.debug?.enabled ? (t(), O("div", sr, [
					o[27] ||= _("strong", null, "网络调试", -1),
					_("div", cr, [
						_("button", {
							type: "button",
							class: "ui-button",
							disabled: E(C).detail.comparing,
							onClick: Ye
						}, "与同批成功任务对比", 8, lr),
						_("a", {
							class: "ui-link",
							href: `/api/jobs/${E(C).detail.id}/debug/har`,
							download: ""
						}, "下载脱敏 HAR", 8, ur),
						_("button", {
							type: "button",
							class: "ui-button ui-button--primary",
							onClick: o[18] ||= (e) => E(y).action(`/api/jobs/${E(C).detail.id}/debug/release`, { action: "finish" })
						}, "结束调试并收口")
					]),
					E(C).detail.comparison ? (t(), O("pre", dr, h(typeof E(C).detail.comparison == "object" ? JSON.stringify(E(C).detail.comparison, null, 2) : E(C).detail.comparison), 1)) : l("", !0),
					E(C).detail.compareError ? (t(), O("p", fr, h(E(C).detail.compareError), 1)) : l("", !0)
				])) : l("", !0),
				E(C).detail.diagnostics?.captured ? (t(), O("div", pr, [
					o[29] ||= _("strong", null, "失败诊断", -1),
					E(C).detail.diagnostics.screenshot_url ? (t(), O("a", {
						key: 0,
						class: "ui-link",
						href: String(E(C).detail.diagnostics.screenshot_url),
						target: "_blank",
						rel: "noopener"
					}, "打开失败截图", 8, mr)) : l("", !0),
					_("details", hr, [o[28] ||= _("summary", null, "完整诊断证据", -1), _("pre", null, h(typeof E(C).detail.diagnostics == "object" ? JSON.stringify(E(C).detail.diagnostics, null, 2) : E(C).detail.diagnostics), 1)])
				])) : l("", !0)
			])], 544)
		], 8, _n));
	}
});
// src/registration.ts
function _r(e, t = {}) {
	let n = C(gr, { deps: {
		...t,
		api: t.api || rn()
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
export { _r as mountRegistration };
