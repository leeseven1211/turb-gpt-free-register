import { C as e, F as t, G as n, H as r, K as i, L as a, M as o, Q as s, S as c, _ as l, a as u, c as d, d as f, dt as p, et as m, ft as h, g, h as _, i as v, j as y, l as b, lt as x, m as S, n as C, o as w, s as T, st as E, t as D, v as O, w as ee, x as k } from "./_plugin-vue_export-helper-BSZsFlS8.js";
import { n as A, r as j, t as M } from "./ListFilterSummary-CVBQXPLg.js";
import { n as te, t as ne } from "./ColumnResizer-SH_iGXBa.js";
import { t as re } from "./TableState-DIqc-308.js";
import { t as ie } from "./ListResult-CkJjKQHM.js";
import { n as N, r as ae } from "./client-B5R_MNgP.js";
import { t as oe } from "./errorLabels-D-ix4LMj.js";
import { n as P, t as F } from "./time-DOD6oyhP.js";
import { A as I, C as L, _ as R, a as z, b as B, g as se, i as V, m as H, n as U, o as W, t as G, v as K, x as q, y as J } from "./StepEvidence-Cqf9xX8J.js";
import { t as ce } from "./useNativeDialog-DWisXYg9.js";
import { t as le } from "./ListPagination-DkDYBtdx.js";
import { a as Y, r as ue } from "./taskIds-BlchWwUp.js";
import { t as de } from "./toast-T1KNFB7d.js";
// src/features/registration/RegistrationFilters.vue?vue&type=script&setup=true&lang.ts
var fe = { class: "registration-filter-fields" }, X = { key: 0 }, pe = ["value"], me = ["value", "aria-label"], he = ["value"], ge = ["value"], _e = ["value"], ve = [
	"type",
	"value",
	"aria-label"
], ye = { class: "list-filter-actions" }, be = /*#__PURE__*/ D(/* @__PURE__ */ e({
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
			default: n(() => [_("div", fe, [
				e.column ? l("", !0) : (t(), O("label", X, [s[8] ||= k("筛选列", -1), i(_("select", {
					"onUpdate:modelValue": s[0] ||= (e) => p.value = e,
					"aria-label": "选择注册任务筛选列"
				}, [(t(), O(f, null, a(o, (e, t) => _("option", {
					key: t,
					value: t
				}, h(e), 9, pe)), 64))], 512), [[u, p.value]])])),
				_("label", null, [k(h(o[v.value]) + " ", 1), v.value === "email_source" ? (t(), O("select", {
					key: 0,
					value: y.value,
					"aria-label": `筛选${o[v.value]}值`,
					onChange: s[1] ||= (e) => C(e.target.value)
				}, [s[9] ||= _("option", { value: "" }, "全部邮箱来源", -1), (t(!0), O(f, null, a(e.sources, (e) => (t(), O("option", {
					key: e.value,
					value: e.value
				}, h(e.label || e.value), 9, he))), 128))], 40, me)) : v.value === "status" ? (t(), O("select", {
					key: 1,
					value: y.value,
					"aria-label": "筛选状态值",
					onChange: s[2] ||= (e) => C(e.target.value)
				}, [s[10] ||= _("option", { value: "" }, "全部状态", -1), (t(!0), O(f, null, a(b.value, (e) => (t(), O("option", {
					key: e,
					value: e
				}, h(x(e)), 9, _e))), 128))], 40, ge)) : (t(), O("input", {
					key: 2,
					type: v.value.startsWith("date_") ? "date" : "search",
					value: y.value,
					"aria-label": `筛选${o[v.value]}值`,
					onChange: s[3] ||= (e) => C(e.target.value),
					onKeydown: s[4] ||= d((e) => c("update:open", !1), ["enter"])
				}, null, 40, ve))]),
				_("div", ye, [_("button", {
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
}), [["__scopeId", "data-v-e4a53bb8"]]), xe = { class: "registration-progress" }, Se = {
	key: 0,
	class: "registration-stage-heading"
}, Z = { key: 0 }, Ce = [
	"title",
	"aria-pressed",
	"onClick"
], we = { class: "registration-step-title" }, Te = {
	key: 0,
	class: "registration-step-mark",
	"aria-hidden": "true"
}, Ee = {
	key: 1,
	class: "registration-step-mark",
	"aria-hidden": "true"
}, De = {
	key: 2,
	class: "registration-step-dot is-pulse",
	"aria-hidden": "true"
}, Oe = {
	key: 3,
	class: "registration-step-dot is-warning",
	"aria-hidden": "true"
}, ke = {
	key: 4,
	class: "registration-step-dot is-muted",
	"aria-hidden": "true"
}, Ae = { class: "registration-step-name" }, je = { class: "registration-step-meta" }, Me = { class: "registration-step-state" }, Ne = { "data-registration-step-duration": "" }, Pe = {
	key: 0,
	class: "registration-step-pause"
}, Fe = {
	key: 1,
	class: "registration-step-dep"
}, Ie = ["aria-label", "onClick"], Le = ["data-tone"], Q = {
	class: "registration-stage-selected-info",
	"aria-live": "polite"
}, Re = { class: "registration-stage-selected-head" }, ze = { class: "registration-stage-selected-state" }, Be = { key: 0 }, Ve = { key: 1 }, He = { class: "registration-batch-actions registration-stage-selected-actions" }, Ue = ["aria-label"], We = {
	key: 3,
	class: "registration-step-note"
}, Ge = {
	key: 4,
	class: "registration-relations-details"
}, Ke = { class: "registration-relations-list" }, qe = { class: "registration-relations-head" }, Je = { class: "registration-relations-state" }, Ye = { class: "registration-dialog-title" }, Xe = ["data-tone"], Ze = { class: "registration-dialog-body" }, Qe = {
	key: 0,
	class: "registration-dialog-pause"
}, $e = /* @__PURE__ */ e({
	__name: "RegistrationProgress",
	props: {
		job: {},
		active: { type: Boolean },
		inline: { type: Boolean },
		focusFailure: { type: Boolean }
	},
	emits: ["log"],
	setup(e, { emit: n }) {
		let r = e, i = n, o = S(() => {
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
		}), s = m(), u = m(), d = m(), v = S(() => {
			if (!r.inline) return;
			if (d.value) return o.value.find((e) => J(e) === d.value);
			if (!r.focusFailure) return;
			let e = String(H(r.job?.progress?.failure).step_id || "");
			return o.value.find((t) => J(t) === e) || o.value.find((e) => q(e) === "failed");
		});
		function y(e) {
			r.inline ? d.value = J(e) : i("log", J(e));
		}
		ce(u, () => !!s.value && r.active, () => r.active);
		let C = (e) => I(K(e)), w = S(() => {
			let e = o.value.length;
			return e <= 1 ? 1 : e === 2 ? 2 : e === 3 || e === 6 ? 3 : e === 4 || e === 7 || e === 8 ? 4 : 5;
		});
		function T(e) {
			let t = [];
			return e.depends_on?.length && t.push("前置：" + e.depends_on.map((e) => {
				let t = o.value.find((t) => t.id === e || J(t) === e);
				return t ? B(t) : e;
			}).join("、")), e.execution?.condition?.label && t.push("条件：" + e.execution.condition.label), e.execution?.parallel_group && t.push("并行：" + e.execution.parallel_group), t.join(" · ");
		}
		function D(e) {
			let t = u.value;
			if (!t || e.target !== t) return;
			let n = t.getBoundingClientRect();
			(e.clientX < n.left || e.clientX > n.right || e.clientY < n.top || e.clientY > n.bottom) && (s.value = void 0);
		}
		function ee(e) {
			let t = H(e.debug_pause);
			return t.state === "paused" ? `调试暂停 · 等待结束调试${t.paused_at ? ` · 暂停于 ${P(t.paused_at)}` : " · 暂停时间未记录"}${t.hold_until ? ` · 保留至 ${P(t.hold_until)}` : ""}` : "";
		}
		function k(e) {
			let t = e.attempts || [], n = e.children || [], i = (e) => e.raw_stage_label || n.find((t) => t.id === e.raw_stage)?.label || e.raw_stage || "阶段", a = [...new Set(t.map(i))];
			return [
				`${B(e)} · ${z(e)}`,
				ee(e),
				e.reason || e.message || "",
				`开始：${P(e.started_at)}`,
				`结束：${P(e.completed_at)}`,
				`耗时：${C(e)}`,
				a.length ? `已记录阶段：${a.join("、")}` : "",
				n.length ? `子步骤（${n.length}）` : "",
				...n.map((e) => `${B(e)} · ${z(e)} · ${C(e)}${e.reason || e.message ? `\n${e.reason || e.message}` : ""}`),
				t.length ? `阶段事件（${t.length} 条）` : "",
				...t.map((e, t) => `${t + 1}. ${i(e)} · ${se(e.display_status || e.state)}${e.created_at ? ` · ${P(e.created_at)}` : e.event_time_known === !1 ? " · 发生时间未记录" : ""}${e.message ? `\n${e.message}` : ""}`),
				r.inline ? "点击步骤查看阶段摘要" : "点击步骤查看对应日志"
			].filter(Boolean).join("\n");
		}
		return (n, r) => (t(), O("div", xe, [
			o.value.length ? (t(), O("div", Se, [e.inline ? (t(), O("h3", Z, "执行阶段")) : l("", !0), r[5] ||= _("p", { class: "registration-step-note" }, "按首次记录排列，不代表固定执行顺序", -1)])) : l("", !0),
			o.value.length ? (t(), O("ul", {
				key: 1,
				class: x(["registration-steps", `is-count-${o.value.length === 1 ? "1" : o.value.length === 2 ? "2" : "many"}`]),
				style: p({ "--reg-step-cols": w.value }),
				"aria-label": "注册执行阶段，排列不代表固定顺序"
			}, [(t(!0), O(f, null, a(o.value, (n) => (t(), O("li", {
				key: E(J)(n),
				class: x([`is-${E(q)(n)}`, { "is-inspected": v.value === n }])
			}, [_("button", {
				type: "button",
				title: k(n),
				"aria-pressed": e.inline ? v.value === n : void 0,
				onClick: (e) => y(n)
			}, [
				_("strong", we, [E(q)(n) === "success" || E(q)(n) === "recovered" ? (t(), O("span", Te, "✓")) : [
					"failed",
					"request_unknown",
					"manual_reconcile",
					"password_confirmation_pending"
				].includes(E(q)(n)) ? (t(), O("span", Ee, "!")) : [
					"running",
					"active",
					"queued",
					"waiting",
					"awaiting_confirmation"
				].includes(E(q)(n)) ? (t(), O("span", De)) : [
					"stopped",
					"interrupted",
					"debug_paused",
					"attention_required",
					"partial_success",
					"unconfirmed",
					"record_incomplete",
					"deferred"
				].includes(E(q)(n)) ? (t(), O("span", Oe)) : (t(), O("span", ke)), _("span", Ae, h(E(B)(n)), 1)]),
				_("span", je, [_("small", Me, h(E(z)(n)), 1), _("small", Ne, "耗时 " + h(C(n)), 1)]),
				(t(!0), O(f, null, a(E(V)(n), (e) => (t(), O("small", {
					key: e,
					class: "registration-step-marker"
				}, h(e), 1))), 128)),
				ee(n) ? (t(), O("small", Pe, h(ee(n)), 1)) : l("", !0),
				T(n) ? (t(), O("span", Fe, h(T(n)), 1)) : l("", !0)
			], 8, Ce), e.inline ? l("", !0) : (t(), O("button", {
				key: 0,
				type: "button",
				"aria-label": `查看${E(B)(n)}的关系与证据`,
				onClick: (e) => s.value = n
			}, "详情", 8, Ie))], 2))), 128))], 6)) : l("", !0),
			v.value ? (t(), O("div", {
				key: 2,
				class: "registration-stage-selected",
				"data-tone": E(q)(v.value)
			}, [_("div", Q, [_("div", Re, [_("strong", null, h(E(B)(v.value)), 1), _("span", ze, " · " + h(E(z)(v.value)), 1)]), v.value.reason || v.value.message ? (t(), O("p", Be, h(v.value.reason || v.value.message), 1)) : e.focusFailure && E(J)(v.value) === E(H)(e.job.progress?.failure).step_id && E(H)(e.job.progress?.failure).message ? (t(), O("p", Ve, h(E(H)(e.job.progress?.failure).message), 1)) : l("", !0)]), _("div", He, [_("button", {
				type: "button",
				class: "registration-stage-btn-detail",
				"aria-label": `查看${E(B)(v.value)}的关系与证据`,
				onClick: r[0] ||= (e) => s.value = v.value
			}, "阶段详情", 8, Ue), _("button", {
				type: "button",
				class: "registration-stage-btn-log",
				onClick: r[1] ||= (e) => i("log", E(J)(v.value))
			}, "阶段日志")])], 8, Le)) : o.value.length ? l("", !0) : (t(), O("p", We, "暂无阶段记录，可查看任务日志。")),
			o.value.length ? (t(), O("details", Ge, [r[6] ||= _("summary", null, "依赖与执行记录", -1), _("div", Ke, [(t(!0), O(f, null, a(o.value, (e) => (t(), O("div", {
				key: E(J)(e),
				class: "registration-relations-item"
			}, [_("div", qe, [_("strong", null, h(E(B)(e)), 1), _("span", Je, h(E(z)(e)), 1)]), c(U, {
				step: e,
				siblings: o.value
			}, null, 8, ["step", "siblings"])]))), 128))])])) : l("", !0),
			_("dialog", {
				ref_key: "dialog",
				ref: u,
				class: "registration-dialog registration-step-dialog",
				"aria-label": "注册步骤关系与证据",
				onCancel: r[3] ||= b((e) => s.value = void 0, ["prevent"]),
				onClose: r[4] ||= (e) => s.value = void 0,
				onClick: D
			}, [_("header", null, [_("div", Ye, [_("h3", null, h(s.value ? E(B)(s.value) : "步骤详情"), 1), s.value ? (t(), O("span", {
				key: 0,
				class: "registration-dialog-pill",
				"data-tone": E(q)(s.value)
			}, h(E(z)(s.value)), 9, Xe)) : l("", !0)]), _("button", {
				type: "button",
				class: "ui-button registration-dialog-close",
				onClick: r[2] ||= (e) => s.value = void 0
			}, "关闭")]), _("div", Ze, [s.value && ee(s.value) ? (t(), O("p", Qe, h(ee(s.value)), 1)) : l("", !0), s.value ? (t(), g(G, {
				key: 1,
				step: s.value,
				siblings: o.value
			}, null, 8, ["step", "siblings"])) : l("", !0)])], 544)
		]));
	}
}), et = ["aria-busy"], tt = { class: "registration-batch-header" }, nt = { class: "registration-batch-title" }, rt = ["data-tone"], it = {
	key: 1,
	class: "registration-hint"
}, at = {
	key: 0,
	class: "registration-hint registration-batch-meta"
}, ot = { key: 0 }, st = { key: 1 }, ct = {
	key: 0,
	class: "registration-batch-actions"
}, lt = ["value"], ut = ["value"], dt = ["disabled"], ft = ["disabled"], pt = ["disabled"], mt = {
	key: 0,
	class: "registration-batch-notice",
	role: "alert"
}, ht = {
	key: 1,
	class: "registration-batch-notice"
}, gt = {
	class: "registration-batch-meter",
	"aria-hidden": "true"
}, _t = ["data-tone"], vt = {
	class: "registration-batch-filters",
	role: "group",
	"aria-label": "按批次任务状态筛选"
}, yt = [
	"data-batch-filter",
	"aria-pressed",
	"onClick"
], bt = ["data-tone"], xt = ["data-tone"], St = { class: "registration-batch-row" }, Ct = { class: "registration-batch-identity" }, wt = { class: "registration-batch-result" }, Tt = ["data-tone"], Et = { key: 0 }, Dt = {
	key: 0,
	class: "registration-batch-timing"
}, Ot = { key: 0 }, kt = { class: "registration-batch-dates" }, At = { key: 0 }, jt = ["datetime", "title"], Mt = { key: 1 }, Nt = ["datetime", "title"], Pt = { class: "registration-batch-actions registration-batch-row-actions" }, Ft = [
	"aria-label",
	"aria-expanded",
	"aria-controls",
	"onClick"
], It = ["aria-label", "onClick"], Lt = ["disabled", "onClick"], Rt = [
	"id",
	"hidden",
	"data-progress-state"
], zt = {
	key: 0,
	class: "registration-step-note",
	role: "alert"
}, Bt = ["onClick"], Vt = {
	key: 1,
	class: "registration-step-note",
	role: "status"
}, Ht = { key: 0 }, Ut = { class: "registration-diagnostic-code" }, Wt = { key: 1 }, Gt = { class: "registration-attempt-head" }, Kt = {
	key: 0,
	class: "registration-diagnostic-code"
}, qt = { key: 1 }, Jt = { class: "registration-attempt-head" }, Yt = {
	key: 0,
	class: "registration-diagnostic-code"
}, Xt = { key: 1 }, Zt = {
	key: 0,
	class: "registration-batch-notice"
}, Qt = {
	class: "registration-batch-footer registration-hint",
	"aria-live": "polite"
}, $t = /* @__PURE__ */ e({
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
		"log"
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
			let r = (t ? Date.parse(L(t)) : n ?? NaN) - Date.parse(L(e));
			return Number.isFinite(r) && r >= 0 ? I(r) : "";
		}, re = S(() => ne(i.batch?.started_at, i.batch?.completed_at)), ie = (e) => e.toLocaleString("zh-CN"), ae = (e) => H(H(e.progress).failure), z = S(() => {
			let e = Date.now();
			return D.value.map((t) => {
				let n = C(t), r = n === "running";
				return {
					job: t,
					tone: n,
					result: se(t, n),
					identity: [
						`#${t.id}`,
						t.email_source && i.sourceLabel(t.email_source),
						t.registration_driver && i.driverLabel(t.registration_driver),
						typeof t.retry_count == "number" && `人工重试 ${t.retry_count} 次`
					].filter(Boolean).join(" · "),
					elapsed: ne(t.started_at, t.completed_at, r ? e : void 0),
					started: B(t.started_at),
					completed: B(t.completed_at)
				};
			});
		});
		function B(e) {
			if (!e || !Number.isFinite(Date.parse(e))) return null;
			let { text: t, secondary: n } = F(e);
			return {
				label: n ? `${t.slice(5)} ${n}` : t,
				full: n ? `${t} ${n}` : t
			};
		}
		function se(e, t) {
			if (t === "failed" || x(e) === "partial_success") {
				let t = e.error_info ? oe(H(e.error_info)) : "", n = L(ae(e).label);
				return t && t !== "执行异常" ? t : n && Array.from(n).length <= 10 ? n : t || "执行异常";
			}
			return t === "running" || t === "queued" ? L(H(H(e.progress).current).label) : "";
		}
		function V(e) {
			return e.debug_state === "paused" ? "调试暂停" : i.statusLabel(e.display_status || x(e));
		}
		function U(e) {
			if (e && typeof e == "object") return !0;
			if (typeof e != "string") return !1;
			let t = e.trim();
			return t.startsWith("{") && t.endsWith("}") || t.startsWith("[") && t.endsWith("]") || t.length > 140 || t.includes("\n");
		}
		function W(e) {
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
		function G(e) {
			let t = e.status_counts || {}, n = Number(t.running || 0) + Number(t.stopping || 0), r = Number(t.pending || 0), i = e.created_at ? P(e.created_at).replace(/:\d{2}$/, "") : String(e.batch_id), a = Number(t.partial_success || 0);
			return `${i} · ${n || r ? `运行 ${n} / 等待 ${r}` : [
				`成功 ${t.success || 0}`,
				...a ? [`部分 ${a}`] : [],
				`失败 ${t.failed || 0}`
			].join(" / ")}`;
		}
		function K(e) {
			u.value = e, d.value = null, g.value = !1, e === "failed" && D.value.length === 1 && (d.value = String(D.value[0].id), g.value = !0);
		}
		function q(e) {
			let t = String(e.id);
			d.value = d.value === t ? null : t, g.value = d.value !== null && C(e) === "failed";
		}
		function J() {
			M?.abort(), M = void 0, A.value = void 0, j.value = "";
		}
		let ce = (e) => String(e?.operation_run_id ?? "");
		async function le(e) {
			if (M || !i.active) return;
			let t = new AbortController();
			M = t, j.value = "";
			try {
				let n = await i.readProgress(e.id, t.signal);
				if (t.signal.aborted) return;
				if (!n.ok || !n.job || String(n.job.id) !== String(e.id) || !Array.isArray(H(n.job.progress).main_steps)) throw Error("阶段详情读取失败，请重试");
				if (ce(e) && ce(e) !== ce(n.job)) throw Error("当前执行已更新，请刷新批次后重试");
				A.value = n.job;
			} catch (e) {
				!t.signal.aborted && !N(e) && (j.value = e instanceof Error ? e.message : "阶段详情读取失败，请重试");
			} finally {
				M === t && (M = void 0);
			}
		}
		return r(() => i.batchId, () => K("all")), r([
			() => i.active,
			() => i.batchId,
			ee,
			() => i.refreshGeneration
		], ([e, t, n, r], [, a, o, s]) => {
			if (!e || !n) {
				J(), e && i.batch && d.value !== null && (d.value = null, g.value = !1);
				return;
			}
			let c = t !== a || String(n.id) !== String(o?.id) || ce(n) !== ce(o) || x(n) !== (o && x(o)), l = r !== s;
			(c || l) && J(), (c || l || !A.value && !j.value || C(n) === "running") && le(n);
		}), y(J), (n, r) => (t(), O("section", {
			class: "registration-batch",
			"aria-labelledby": "registration-batch-title",
			"aria-busy": e.loading
		}, [
			_("header", tt, [_("div", null, [_("div", nt, [
				r[5] ||= _("h2", { id: "registration-batch-title" }, "任务批次进度", -1),
				e.batch ? (t(), O("span", {
					key: 0,
					class: "registration-state",
					"data-tone": te.value.tone
				}, h(te.value.label), 9, rt)) : l("", !0),
				e.batch?.projection_delayed ? (t(), O("span", it, "进度同步中")) : l("", !0)
			]), e.batch ? (t(), O("p", at, [
				_("span", null, h(ie(e.batch.total ?? w.value.all)) + " 个任务", 1),
				e.batch.workers ? (t(), O("span", ot, "并发 " + h(e.batch.workers), 1)) : l("", !0),
				re.value ? (t(), O("span", st, "批次耗时 " + h(re.value), 1)) : l("", !0)
			])) : l("", !0)]), b.value.length ? (t(), O("div", ct, [
				_("select", {
					value: e.batchId,
					"aria-label": "选择任务批次",
					onChange: r[0] ||= (e) => o("select", e.target.value)
				}, [(t(!0), O(f, null, a(b.value, (e) => (t(), O("option", {
					key: String(e.batch_id),
					value: String(e.batch_id)
				}, h(G(e)), 9, ut))), 128))], 40, lt),
				e.actions.stopBatch ? (t(), O("button", {
					key: 0,
					type: "button",
					disabled: e.mutating,
					onClick: r[1] ||= (e) => o("batchAction", "stopBatch")
				}, "停止运行", 8, dt)) : l("", !0),
				e.actions.cancelBatch ? (t(), O("button", {
					key: 1,
					type: "button",
					disabled: e.mutating,
					onClick: r[2] ||= (e) => o("batchAction", "cancelBatch")
				}, "取消排队", 8, ft)) : l("", !0),
				e.actions.retryBatch ? (t(), O("button", {
					key: 2,
					type: "button",
					disabled: e.mutating,
					onClick: r[3] ||= (e) => o("batchAction", "retryBatch")
				}, "重跑失败", 8, pt)) : l("", !0)
			])) : l("", !0)]),
			e.error ? (t(), O("div", mt, [k(h(e.error) + " ", 1), _("button", {
				type: "button",
				onClick: r[4] ||= (e) => o("refresh")
			}, "刷新批次")])) : !e.batch || !v.value.length ? (t(), O("p", ht, h(e.loading ? "正在读取任务批次…" : "暂无注册任务批次"), 1)) : l("", !0),
			e.batch && w.value.all ? (t(), O(f, { key: 2 }, [
				_("div", gt, [(t(!0), O(f, null, a(T.value.slice(1), (e) => (t(), O("span", {
					key: e.key,
					"data-tone": e.key,
					style: p({ flexGrow: w.value[e.key] })
				}, null, 12, _t))), 128))]),
				_("div", vt, [(t(!0), O(f, null, a(T.value, (e) => (t(), O("button", {
					key: e.key,
					type: "button",
					"data-batch-filter": e.key,
					"aria-pressed": u.value === e.key,
					onClick: (t) => K(e.key)
				}, [e.key === "all" ? l("", !0) : (t(), O("span", {
					key: 0,
					class: "registration-status-dot",
					"data-tone": e.key,
					"aria-hidden": "true"
				}, null, 8, bt)), k(h(e.label) + " " + h(ie(w.value[e.key])), 1)], 8, yt))), 128))]),
				(t(!0), O(f, null, a(z.value, ({ job: n, tone: i, result: s, identity: u, elapsed: p, started: m, completed: v }) => (t(), O("article", {
					key: String(n.id),
					class: "registration-batch-card",
					"data-tone": i
				}, [_("div", St, [
					_("div", Ct, [_("strong", null, h(n.email || ([
						"pending",
						"queued",
						"waiting"
					].includes(x(n)) ? "等待执行…" : "准备邮箱中…")), 1), _("small", null, h(u), 1)]),
					_("div", wt, [_("span", {
						class: "registration-state",
						"data-tone": i
					}, h(V(n)), 9, Tt), s ? (t(), O("small", Et, h(s), 1)) : l("", !0)]),
					p || m || v ? (t(), O("div", Dt, [p ? (t(), O("strong", Ot, "运行耗时 " + h(p), 1)) : l("", !0), _("div", kt, [m ? (t(), O("small", At, [r[6] ||= k("开始 ", -1), _("time", {
						datetime: n.started_at || void 0,
						title: m.full
					}, h(m.label), 9, jt)])) : l("", !0), v ? (t(), O("small", Mt, [r[7] ||= k("结束 ", -1), _("time", {
						datetime: n.completed_at || void 0,
						title: v.full
					}, h(v.label), 9, Nt)])) : l("", !0)])])) : l("", !0),
					_("div", Pt, [
						_("button", {
							type: "button",
							"aria-label": `查看阶段 · ${n.email || `任务 #${n.id}`}`,
							"aria-expanded": d.value === String(n.id),
							"aria-controls": `registration-stages-${n.id}`,
							onClick: (e) => q(n)
						}, "阶段", 8, Ft),
						_("button", {
							type: "button",
							"aria-label": `查看日志 · ${n.email || `任务 #${n.id}`}`,
							onClick: (e) => o("log", n.id)
						}, "日志", 8, It),
						n.retryable ? (t(), O("button", {
							key: 0,
							type: "button",
							disabled: e.mutating,
							onClick: (e) => o("retry", n)
						}, h(n.retry_label || "重试"), 9, Lt)) : l("", !0)
					])
				]), _("div", {
					id: `registration-stages-${n.id}`,
					class: "registration-batch-evidence",
					hidden: d.value !== String(n.id),
					"data-progress-state": d.value === String(n.id) ? j.value ? "error" : A.value ? "ready" : "loading" : void 0
				}, [d.value === String(n.id) ? (t(), O(f, { key: 0 }, [j.value ? (t(), O("p", zt, [k(h(j.value) + " ", 1), _("button", {
					type: "button",
					onClick: (e) => le(n)
				}, "重试读取", 8, Bt)])) : A.value ? l("", !0) : (t(), O("p", Vt, "正在读取阶段详情…")), A.value ? (t(), O(f, { key: 2 }, [
					c($e, {
						job: A.value,
						active: e.active,
						inline: "",
						"focus-failure": g.value,
						onLog: (e) => o("log", n.id, e)
					}, null, 8, [
						"job",
						"active",
						"focus-failure",
						"onLog"
					]),
					A.value.error_message ? (t(), O("details", Ht, [r[8] ||= _("summary", null, "原始错误摘要", -1), _("pre", Ut, h(W(A.value.error_message)), 1)])) : l("", !0),
					E(R)(A.value.attempts).length || E(R)(A.value.route_attempts).length ? (t(), O("details", Wt, [
						r[9] ||= _("summary", null, "尝试与线路记录", -1),
						(t(!0), O(f, null, a(E(R)(A.value.attempts), (n) => (t(), O("div", {
							key: E(L)(n.id || n.attempt_id),
							class: "registration-attempt-item"
						}, [_("span", Gt, h(e.statusLabel(n.status)), 1), U(n.error_message) ? (t(), O("pre", Kt, h(W(n.error_message)), 1)) : (t(), O("p", qt, h(n.error_message || "已记录"), 1))]))), 128)),
						(t(!0), O(f, null, a(E(R)(A.value.route_attempts), (n) => (t(), O("div", {
							key: E(L)(n.route_attempt_no),
							class: "registration-attempt-item"
						}, [_("span", Jt, "线路尝试 " + h(n.route_attempt_no || 1), 1), U(n.retry_reason) ? (t(), O("pre", Yt, h(W(n.retry_reason)), 1)) : (t(), O("p", Xt, h(n.retry_reason || e.statusLabel(n.status)), 1))]))), 128))
					])) : l("", !0)
				], 64)) : l("", !0)], 64)) : l("", !0)], 8, Rt)], 8, xt))), 128)),
				D.value.length ? l("", !0) : (t(), O("p", Zt, "没有符合条件的任务")),
				_("p", Qt, "显示 " + h(ie(D.value.length)) + " 条任务", 1)
			], 64)) : l("", !0)
		], 8, et));
	}
}), $ = (e, t = {}) => ae(e, t, ue), en = (e) => ({
	method: "POST",
	headers: { "Content-Type": "application/json" },
	body: JSON.stringify(e ?? {})
});
function tn() {
	return {
		metadata: (e) => $("/api/email-sources", { signal: e }),
		summary: (e) => $("/api/summary", { signal: e }),
		jobs: (e, t) => $(`/api/jobs?${new URLSearchParams(Object.entries(e).map(([e, t]) => [e, String(t)]))}`, { signal: t }),
		progress: (e, t) => $(`/api/jobs/${encodeURIComponent(String(e))}/progress`, { signal: t }),
		create: (e, t) => $("/api/jobs", {
			...en(e),
			signal: t
		}),
		action: (e, t = {}, n) => $(e, {
			...en(t),
			signal: n
		}),
		log: (e, t) => $(`/api/jobs/${encodeURIComponent(String(e))}/log`, { signal: t }),
		debug: (e, t) => $(`/api/jobs/${encodeURIComponent(String(e))}/debug?limit=300`, { signal: t }),
		diagnostics: (e, t) => $(`/api/jobs/${encodeURIComponent(String(e))}/diagnostics?limit=100`, { signal: t }),
		compare: (e, t) => $(`/api/jobs/${encodeURIComponent(String(e))}/debug/compare`, { signal: t })
	};
}
// src/features/registration/useRegistration.ts
var nn = [
	"pending",
	"queued",
	"waiting"
], rn = ["running", "stopping"], an = [...nn, ...rn], on = [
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
], sn = [
	"failed",
	"partial_success",
	"interrupted",
	"request_unknown",
	"manual_reconcile",
	"attention_required"
], cn = 1e4, ln = () => ({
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
}), un = (e) => e instanceof Error ? e.message : "请求失败", dn = (e) => e == null ? "" : String(e).trim(), fn = (e) => encodeURIComponent(String(Y(e))), pn = () => ({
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
function mn(e) {
	let t = e.api || tn(), n = m(!!e.visible), r = m(!document.hidden), i = !1, a = S(() => n.value && r.value && !i), o = s({
		jobs: [],
		total: 0,
		batch: null,
		batches: [],
		meta: null,
		summary: null,
		view: e.view || "launch",
		loading: !1,
		error: "",
		query: ln(),
		batchId: "",
		batchRefreshGeneration: 0,
		statusCounts: {},
		facets: {},
		creating: !1,
		pendingActions: {},
		lastCreate: null,
		lastAction: null,
		detail: pn(),
		metaError: ""
	}), c = S(() => o.creating), l = S(() => {
		let e = o.meta?.capabilities?.features?.register;
		return o.metaError ? o.metaError : o.meta ? e?.enabled === !0 ? "" : String(e?.reason || "注册资格未确认，请刷新后重试") : o.metaError || "注册资格未确认，请刷新后重试";
	}), u = (t) => de(t, void 0, e.notify), d = 0, f = 0, p = 0, h = 0, g = 0, _ = "", v, b, x, C = !1, w, T, E, D, O, k = "", A = 0, j = 0, M = !0, te, ne = /* @__PURE__ */ new Map(), re = 0, ie = !1, ae = () => !i && r.value && o.detail.id !== null, oe = (e, t) => ae() && e === g && String(o.detail.id) === String(t);
	function P() {
		d++, w?.controller.abort(), w = void 0, o.loading = !1;
	}
	function F() {
		P(), p++, T?.controller.abort(), T = void 0, h++, E?.controller.abort(), E = void 0;
	}
	function I() {
		window.clearInterval(v), window.clearInterval(b), v = b = void 0;
	}
	function L() {
		if (!a.value || re > 0) return !1;
		if (o.view === "tasks") return !0;
		let e = o.batch;
		return !e || String(e.batch_id) !== o.batchId || e.projection_delayed || ie ? !0 : an.some((t) => Number(e.status_counts?.[t] || 0) > 0) || e.items.some((e) => an.includes(String(e.status || "")));
	}
	function R(e) {
		for (let t of Object.keys(ln())) {
			let n = e[t];
			if (n !== void 0) {
				if (t === "page" || t === "page_size") {
					let e = Number(n);
					Number.isSafeInteger(e) && e > 0 && (o.query[t] = t === "page_size" ? Math.min(e, 500) : e);
				} else o.query[t] = String(n);
			}
		}
		if (e.progress_batch_id !== void 0) {
			let t = dn(e.progress_batch_id);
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
							let e = dn(o.batches[0]?.batch_id);
							if (e !== o.batchId && (o.batchId = e, o.batch = null, e && !n)) continue;
						}
						!o.batchId && e?.batch_id && (o.batchId = dn(e.batch_id)), o.batch = e, o.batchRefreshGeneration = l;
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
				p() && !N(e) && (o.error = un(e));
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
	function B(e) {
		return z({ progress_batch_id: dn(e) });
	}
	function se(e, n) {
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
	function W(e) {
		o.summary = e;
	}
	function G(e) {
		o.summary = {
			...o.summary || {},
			email_supply: e || {}
		};
	}
	function K() {
		if (!a.value) return Promise.resolve();
		T?.controller.abort();
		let e = ++p, n = new AbortController(), r = (async () => {
			try {
				let r = await t.summary(n.signal);
				e === p && a.value && W(r);
			} catch (t) {
				e === p && a.value && !N(t) && G({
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
	function q(e = !1) {
		if (E) return E.promise;
		if (e && (M = !0), !a.value || !M && o.meta && Date.now() - j < cn) return Promise.resolve();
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
					let t = un(e);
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
	function J(e = !1) {
		I(), a.value && (q(e), z({ coalesce: !0 }, !0), K(), v = window.setInterval(() => {
			z({ automatic: !0 });
		}, 5e3), b = window.setInterval(() => {
			T || K(), q(!0);
		}, 1e4));
	}
	function ce(e) {
		n.value !== e && (n.value = e, e ? J(!0) : (I(), F()));
	}
	function le(e) {
		["launch", "tasks"].includes(e) && o.view !== e && (o.view = e, P(), z({ coalesce: !0 }));
	}
	function ue(e, t = "已受理") {
		let n = e.message || e.warning || (e.started_count == null ? e.deleted_count == null ? e.cancelled == null ? t : `已取消 ${e.cancelled} 个排队任务` : `已删除 ${e.deleted_count} 个任务` : `已提交 ${e.started_count} 个失败任务`), r = Array.isArray(e.skipped) ? e.skipped.length : 0;
		u(String(n) + (r ? `，跳过 ${r} 个` : ""));
	}
	function fe(e) {
		let t = dn(e.jobs?.[0]?.batch_id || e.job?.batch_id || e.batch_id);
		t && t !== o.batchId && (o.batchId = t, o.batch = null);
	}
	function X(e, n = {}) {
		let r = JSON.stringify([e, n]), i = ne.get(r);
		if (i) return i;
		o.pendingActions[r] = !0, re += 1, F();
		let a = (async () => {
			try {
				let r = await t.action(e, n);
				return o.lastAction = r, fe(r), ie = !0, ue(r), /\/delete(?:-bulk)?$/.test(e) && o.detail.id !== null && (Array.isArray(r.deleted) ? r.deleted : r.deleted === !0 ? [e.split("/").at(-2)] : []).some((e) => String(e) === String(o.detail.id)) && be(), z(), o.detail.id !== null && ve(), r;
			} catch (e) {
				throw u(un(e)), e;
			} finally {
				--re, ne.delete(r), delete o.pendingActions[r];
			}
		})();
		return ne.set(r, a), a;
	}
	function pe(e) {
		if (te) return te;
		if (l.value) {
			let e = l.value;
			return u(e), Promise.reject(Error(e));
		}
		return !Number.isSafeInteger(e.count) || e.count < 1 || !Number.isSafeInteger(e.workers) || e.workers < 1 ? Promise.reject(/* @__PURE__ */ Error("注册数量与并发线程数必须为有效的正整数")) : (o.creating = !0, te = (async () => {
			try {
				let n = await t.create({ ...e });
				return o.lastCreate = n, fe(n), ue(n, `已提交 ${n.submitted || 0} 个任务`), z(), n;
			} catch (e) {
				throw u(un(e)), e;
			} finally {
				o.creating = !1, te = void 0;
			}
		})(), te);
	}
	function me(e) {
		let t = o.batch?.items || [], n = (e) => String(e.display_status || e.status || "");
		return e === "stopBatch" ? t.filter((e) => rn.includes(n(e))) : e === "cancelBatch" ? t.filter((e) => nn.includes(n(e))) : t.filter((e) => {
			let t = String(e.status || "");
			return t === "cancelled" || t === "stopped" ? !1 : sn.includes(n(e)) && e.retryable;
		});
	}
	let he = S(() => ({
		stopBatch: !!o.batchId && me("stopBatch").length > 0,
		cancelBatch: !!o.batchId && me("cancelBatch").length > 0,
		retryBatch: me("retryBatch").length > 0
	}));
	async function ge(t, n, r = [], i = !1) {
		let a = t === "stopBatch" || t === "cancelBatch" || t === "retryBatch" ? me(t) : [], s = t === "retryBulk" || t === "deleteBulk" ? r.map((e) => Y(e)) : a.map((e) => Y(e.id));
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
		}, l = t === "retry" && n?.retry_action === "codex" ? "仅补跑 Codex 授权" : t === "retry" && n?.retry_action === "twofa" ? "重新登录检查并补齐 Authenticator 2FA" : t === "retry" && n?.retry_action === "registration_resume" ? "使用已保存账号密码继续邮箱验证" : "有原邮箱则复用，没有原邮箱则重新领取；已创建账号的任务按缺失步骤补跑，不能重试的由后端校验", d = t === "retry" || t === "retryBulk" || t === "retryBatch" ? `\n${l}。原任务记录和日志会保留。` : t === "stop" || t === "stopBatch" ? "\n任务会在当前步骤检查点退出。" : t === "cancelAll" || t === "cancelBatch" ? "\n运行中的任务不受影响。" : "", f = encodeURIComponent(o.batchId), p = n ? fn(n.id) : "";
		return await (e.confirm ? e.confirm(`确定${c[t]}吗？${d}`) : window.confirm(`确定${c[t]}吗？${d}`)) ? X(...{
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
	async function ve(e = C, n = !1) {
		if (!ae()) return;
		D?.abort(), window.clearTimeout(x);
		let r = o.detail.id, i = ++g, a = new AbortController();
		D = a, e || (o.detail.loading = !0), n && (o.detail.error = "");
		let s = () => oe(i, r);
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
			s() && !N(e) && (o.detail.error = un(e));
		} finally {
			s() && (o.detail.loading = !1, on.includes(String(o.detail.job?.status || "")) || (x = window.setTimeout(() => void ve(), 2e3)));
		}
	}
	function ye(t, n) {
		let r = Y(t), i = [...o.jobs, ...o.batch?.items || []].find((e) => String(e.id) === String(r));
		i?.operation_task_id && e.openTask ? e.openTask(i.operation_task_id, i.operation_run_id || null, n || null) : (_e(), C = !1, o.detail = {
			...pn(),
			id: r
		}, ve(!1, !0));
	}
	function be() {
		_e(), C = !1, o.detail = pn();
	}
	async function xe(e) {
		let n = Y(e);
		if (!oe(g, n)) return null;
		O?.abort();
		let r = new AbortController();
		O = r;
		let i = () => ae() && O === r && !r.signal.aborted && String(o.detail.id) === String(n);
		o.detail.comparing = !0, o.detail.compareError = "";
		try {
			let e = await t.compare(n, r.signal);
			return i() ? (o.detail.comparison = e, e) : null;
		} catch (e) {
			if (i() && !N(e)) throw o.detail.compareError = un(e), e;
			return null;
		} finally {
			i() && (o.detail.comparing = !1, O = void 0);
		}
	}
	function Se() {
		r.value = !document.hidden, r.value ? (J(!0), o.detail.id !== null && ve()) : (I(), F(), _e());
	}
	function Z() {
		i = !0, I(), F(), _e(), document.removeEventListener("visibilitychange", Se);
	}
	return document.addEventListener("visibilitychange", Se), ee() && y(Z), {
		state: o,
		active: a,
		creating: c,
		registrationUnavailable: l,
		ensureMeta: q,
		load: z,
		loadSummary: K,
		renderEmailSupply: G,
		applySummary: W,
		setVisible: ce,
		setView: le,
		setBatch: B,
		updateQuery: V,
		setPage: H,
		setSize: U,
		shouldPollJobs: L,
		create: pe,
		action: X,
		executeAction: ge,
		compare: xe,
		openLog: ye,
		refreshDetail: ve,
		closeDetail: be,
		notify: u,
		terminalStatuses: on,
		activeStatuses: an,
		batchActions: he,
		readBatchProgress: se,
		dispose: Z
	};
}
// src/features/registration/RegistrationPage.vue?vue&type=script&setup=true&lang.ts
var hn = ["data-view"], gn = { class: "registration-launch" }, _n = {
	class: "registration-summary",
	"aria-label": "注册与本地邮箱概览"
}, vn = {
	class: "registration-launch-panel",
	"aria-labelledby": "registration-launch-title"
}, yn = { class: "registration-launcher" }, bn = ["disabled", "aria-describedby"], xn = ["value"], Sn = { class: "registration-debug" }, Cn = ["disabled", "title"], wn = { class: "registration-hint registration-hint-bar" }, Tn = {
	id: "registrationEmailSupplyHint",
	class: "registration-supply-note"
}, En = { class: "ui-list registration-tasks" }, Dn = {
	class: "ui-list-toolbar registration-count-row",
	"data-registration-count-row": ""
}, On = { class: "ui-list-toolbar__main registration-count-main" }, kn = { class: "ui-list-count registration-count" }, An = {
	key: 0,
	class: "registration-selection",
	role: "status"
}, jn = { class: "ui-list-toolbar__actions registration-count-actions" }, Mn = {
	class: "registration-toolbar",
	role: "group",
	"aria-label": "注册任务操作"
}, Nn = ["disabled"], Pn = ["disabled"], Fn = { class: "registration-mobile-filter" }, In = {
	key: 0,
	class: "ui-list-feedback is-error registration-list-error",
	role: "alert"
}, Ln = {
	class: "ui-table-scroll registration-table-wrap",
	tabindex: "0",
	"aria-label": "注册任务列表，可横向滚动"
}, Rn = { key: 2 }, zn = { class: "ui-col-check" }, Bn = [
	"aria-label",
	"checked",
	"disabled",
	"onChange"
], Vn = { class: "registration-col-email" }, Hn = ["title"], Un = { key: 0 }, Wn = { class: "registration-row-actions" }, Gn = { class: "ui-row-actions registration-row-actions-inner" }, Kn = ["onClick"], qn = ["onUpdate:modelValue"], Jn = ["onClick"], Yn = ["onClick"], Xn = ["onClick"], Zn = ["disabled", "onClick"], Qn = { class: "registration-dialog-title" }, $n = { id: "registration-log-title" }, er = ["title"], tr = { class: "registration-dialog-body" }, nr = {
	key: 0,
	class: "registration-dialog-status"
}, rr = {
	key: 1,
	class: "registration-dialog-error",
	role: "alert"
}, ir = { class: "registration-dialog-log" }, ar = {
	key: 2,
	class: "registration-dialog-section"
}, or = { class: "registration-dialog-actions" }, sr = ["disabled"], cr = ["href"], lr = { key: 0 }, ur = {
	key: 1,
	class: "registration-dialog-error",
	role: "alert"
}, dr = {
	key: 3,
	class: "registration-dialog-section"
}, fr = ["href"], pr = { class: "registration-dialog-details" }, mr = /* @__PURE__ */ e({
	__name: "RegistrationPage",
	props: { deps: {} },
	setup(e, { expose: s }) {
		let d = e, y = mn(d.deps), { state: C } = y, D = te({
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
		ce(N, () => C.detail.id !== null, () => y.active.value);
		let ae = m(1), I = m(3), L = m(""), R = m(!1), z = m(""), B = m(""), se = m(""), V = m(""), H = m(""), U = m(""), W = m(""), G = m(""), K = m(1), q = m(20), J = m(/* @__PURE__ */ new Set()), Y = m({}), ue = S(() => C.view === "launch"), de = S(() => C.view === "tasks"), fe = S(() => C.jobs), X = m(null), pe = S(() => ({
			id: B.value,
			email: se.value,
			email_source: V.value,
			status: z.value,
			proxy: H.value,
			error: U.value,
			date_from: W.value,
			date_to: G.value
		})), me = {
			id: "ID",
			email: "邮箱",
			email_source: "邮箱来源",
			status: "状态",
			proxy: "代理",
			error: "错误",
			date_from: "开始日期",
			date_to: "截止日期"
		}, he = S(() => Object.entries(pe.value).filter(([, e]) => e).map(([e, t]) => ({
			key: e,
			label: `${me[e]}：${e === "status" ? je(t) : e === "email_source" ? Ae(t) : t}`,
			removeLabel: `清除${me[e]}筛选`
		})));
		function ge(e, t) {
			let n = {
				id: B,
				email: se,
				email_source: V,
				status: z,
				proxy: H,
				error: U,
				date_from: W,
				date_to: G
			};
			n[e].value = t, X.value = null, ze();
		}
		let _e = (e) => e.error_info ? oe(e.error_info) : e.error_message ? "执行异常" : "—", ve = S(() => C.statusCounts.active ?? [
			"pending",
			"running",
			"stopping"
		].reduce((e, t) => e + Number((Object.keys(C.statusCounts).length ? C.statusCounts : C.batch?.status_counts || {})[t] || 0), 0)), ye = S(() => !!C.meta?.manual_mode), xe = m(!1), Se = S(() => {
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
			return V.value && !e.has(V.value) && e.set(V.value, {
				value: V.value,
				label: V.value
			}), [...e.values()];
		}), Z = S(() => ye.value ? [{
			value: "manual",
			label: "手动配置邮箱"
		}] : C.meta?.sources?.filter((e) => e.enabled === !0) || []), Ce = S(() => C.metaError || C.meta && (y.registrationUnavailable.value || (Z.value.length ? "" : "没有可用的邮箱来源。请先导入本地邮箱，再重新选择。")) || ""), we = S(() => Ce.value || C.metaError || (C.meta ? ye.value ? "使用手动配置的邮箱来源。" : L.value ? "" : "请选择本批使用的邮箱来源。" : "正在读取邮箱来源…")), Te = S(() => C.summary?.email_supply || {}), Ee = (e) => {
			let t = Te.value[e];
			return Number.isInteger(t) && Number(t) >= 0 ? t : Te.value.status === "error" ? "读取失败" : "未知";
		}, De = S(() => `仅统计本地库存；用完后请手动导入；邮箱由 Email Butler 等邮箱服务准备${Te.value.reason ? `；${Te.value.reason}` : ""}`), Oe = S(() => [
			{
				label: "已注册",
				value: C.summary?.accounts ?? "—"
			},
			{
				label: "本地邮箱总数",
				value: Ee("total")
			},
			{
				label: "本地可用",
				value: Ee("available")
			},
			{
				label: "本地已用",
				value: Ee("used")
			},
			{
				label: "本地失败",
				value: Ee("failed")
			}
		]), ke = (e) => C.meta?.registration_drivers?.find((t) => String(t.value) === String(e))?.label || {
			protocol: "本地优化 Protocol（历史）",
			protocol_oss: "开源 Protocol（历史）",
			protocol_oss_2: "开源protocol-2",
			sentinel_rs: "Rust sentinel-rs",
			roxy: "本地 Roxy",
			roxy_oss: "开源 Roxy（历史）"
		}[String(e || "")] || String(e || "未知"), Ae = (e) => Se.value.find((t) => String(t.value) === String(e))?.label || String(e || "-"), je = (e) => ({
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
		function Me(e) {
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
		let Ne = async (e) => d.deps.confirm ? await d.deps.confirm(e) : window.confirm(e);
		function Pe(e) {
			e || (X.value = null), y.setVisible(e);
		}
		function Fe(e) {
			X.value = null, y.setView(e);
		}
		function Ie(e) {
			let t = N.value;
			if (!t || e.target !== t) return;
			let n = t.getBoundingClientRect();
			(e.clientX < n.left || e.clientX > n.right || e.clientY < n.top || e.clientY > n.bottom) && y.closeDetail();
		}
		async function Le() {
			if (C.creating || xe.value) return;
			if (Ce.value) {
				y.notify(Ce.value);
				return;
			}
			let e = Number(ae.value), t = Number(I.value);
			if (!Number.isSafeInteger(e) || e < 1) {
				y.notify("注册数量必须为有效的正整数");
				return;
			}
			if (!Number.isSafeInteger(t) || t < 1) {
				y.notify("并发线程数必须为有效的正整数");
				return;
			}
			if (!Z.value.some((e) => e.value === L.value)) {
				y.notify("请选择本次注册使用的邮箱来源");
				return;
			}
			let n = {
				count: e,
				workers: t,
				email_source: L.value,
				debug_enabled: R.value
			};
			xe.value = !0;
			try {
				if (ve.value > 0 && !await Ne(`当前任务表里已有 ${ve.value} 个任务在跑或排队，这次会再加 ${e} 个，确定继续？`)) return;
				let t = await y.create(n);
				Number.isSafeInteger(t?.workers) && t.workers > 0 && (I.value = t.workers);
			} catch {} finally {
				xe.value = !1;
			}
		}
		async function Q(e, t) {
			let n = Array.from(J.value);
			try {
				await y.executeAction(e, t, n, R.value), (e === "deleteBulk" || e === "retryBulk") && (J.value = /* @__PURE__ */ new Set());
			} catch {}
		}
		function Re() {
			z.value = B.value = se.value = V.value = H.value = U.value = W.value = G.value = "", K.value = 1, y.load(We());
		}
		function ze() {
			K.value = 1, y.load(We());
		}
		function Be(e) {
			let t = e.target.checked;
			fe.value.filter((e) => !["running", "stopping"].includes(String(e.status))).forEach((e) => t ? J.value.add(String(e.id)) : J.value.delete(String(e.id))), J.value = new Set(J.value);
		}
		function Ve(e, t) {
			let n = new Set(J.value);
			t.target.checked ? n.add(String(e)) : n.delete(String(e)), J.value = n;
		}
		function He(e) {
			return [
				e.proxy_provider,
				e.proxy_endpoint && e.proxy_endpoint !== "-" ? e.proxy_endpoint : "",
				e.proxy_region && e.proxy_region !== "-" ? e.proxy_region : ""
			].filter(Boolean).join(" · ") || "-";
		}
		function Ue(e) {
			K.value = 1, y.setBatch(e);
		}
		function We() {
			return {
				status: z.value,
				id: B.value,
				email: se.value,
				email_source: V.value,
				proxy: H.value,
				error: U.value,
				date_from: W.value,
				date_to: G.value,
				page: K.value,
				page_size: q.value
			};
		}
		function Ge(e) {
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
		async function Ke() {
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
			setVisible: Pe,
			setView: Fe,
			loadSummary: y.loadSummary,
			renderEmailSupply: y.renderEmailSupply,
			applySummary: y.applySummary,
			action: y.action,
			openLog: y.openLog,
			closeDetail: y.closeDetail
		}), r(() => ({ ...C.query }), (e) => {
			K.value = e.page, q.value = e.page_size, B.value = e.id, se.value = e.email, V.value = e.email_source, z.value = e.status, H.value = e.proxy, U.value = e.error, W.value = e.date_from, G.value = e.date_to;
		}, { immediate: !0 }), r([ye, Z], () => {
			ye.value ? L.value = "manual" : Z.value.some((e) => e.value === L.value) || (L.value = "");
		}, { immediate: !0 }), o(() => {
			y.ensureMeta();
		}), (e, r) => (t(), O("div", {
			class: "registration-vue-page",
			"data-view": E(C).view
		}, [
			i(_("section", gn, [
				_("dl", _n, [(t(!0), O(f, null, a(Oe.value, (e) => (t(), O("div", { key: e.label }, [_("dt", null, h(e.label), 1), _("dd", null, h(typeof e.value == "number" ? e.value.toLocaleString("zh-CN") : e.value), 1)]))), 128))]),
				_("section", vn, [r[24] ||= _("h2", { id: "registration-launch-title" }, "新建注册批次", -1), _("form", {
					novalidate: "",
					onSubmit: b(Le, ["prevent"])
				}, [_("div", yn, [
					_("label", null, [r[20] ||= k("邮箱来源 ", -1), i(_("select", {
						"onUpdate:modelValue": r[0] ||= (e) => L.value = e,
						disabled: !E(C).meta || ye.value || !Z.value.length,
						"aria-describedby": we.value ? "registration-launch-hint registrationEmailSupplyHint" : "registrationEmailSupplyHint"
					}, [r[19] ||= _("option", { value: "" }, "请选择本次邮箱来源", -1), (t(!0), O(f, null, a(Z.value, (e) => (t(), O("option", {
						key: String(e.value),
						value: String(e.value)
					}, h(e.label || e.value), 9, xn))), 128))], 8, bn), [[u, L.value]])]),
					_("label", null, [r[21] ||= k("注册数量", -1), i(_("input", {
						"onUpdate:modelValue": r[1] ||= (e) => ae.value = e,
						min: "1",
						type: "number",
						inputmode: "numeric"
					}, null, 512), [[
						w,
						ae.value,
						void 0,
						{ number: !0 }
					]])]),
					_("label", null, [r[22] ||= k("并发线程", -1), i(_("input", {
						"onUpdate:modelValue": r[2] ||= (e) => I.value = e,
						min: "1",
						step: "1",
						type: "number",
						inputmode: "numeric"
					}, null, 512), [[
						w,
						I.value,
						void 0,
						{ number: !0 }
					]])]),
					_("label", Sn, [i(_("input", {
						"onUpdate:modelValue": r[3] ||= (e) => R.value = e,
						type: "checkbox"
					}, null, 512), [[v, R.value]]), r[23] ||= k(" 调试模式", -1)]),
					_("button", {
						type: "submit",
						class: "registration-start",
						disabled: E(C).creating || xe.value || !L.value || !!Ce.value,
						title: Ce.value || void 0
					}, h(E(C).creating ? "提交中…" : "开始注册"), 9, Cn)
				]), _("p", wn, [
					we.value ? (t(), O("span", {
						key: 0,
						id: "registration-launch-hint",
						class: x(["registration-hint-badge", { "registration-warning": Ce.value }]),
						role: "status"
					}, h(we.value), 3)) : l("", !0),
					E(C).metaError ? (t(), O("button", {
						key: 1,
						type: "button",
						class: "ui-link",
						"data-registration-source-retry": "",
						onClick: r[4] ||= (e) => E(y).ensureMeta(!0)
					}, "重试")) : l("", !0),
					_("span", Tn, h(De.value), 1)
				])], 32)]),
				ue.value ? (t(), g($t, {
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
					"status-label": je,
					"source-label": Ae,
					"driver-label": ke,
					"read-progress": E(y).readBatchProgress,
					onSelect: Ue,
					onRefresh: r[5] ||= (e) => E(y).load(),
					onBatchAction: r[6] ||= (e) => Q(e),
					onRetry: r[7] ||= (e) => Q("retry", e),
					onLog: E(y).openLog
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
			], 512), [[T, ue.value]]),
			i(_("section", En, [
				_("div", Dn, [_("div", On, [
					_("span", kn, "共 " + h(E(C).total.toLocaleString()) + " 条任务", 1),
					J.value.size ? (t(), O("span", An, "已选 " + h(J.value.size) + " 项", 1)) : l("", !0),
					c(M, {
						items: he.value,
						onRemove: r[8] ||= (e) => ge(e, "")
					}, null, 8, ["items"])
				]), _("div", jn, [
					_("div", Mn, [
						_("button", {
							type: "button",
							class: x(["ui-button registration-toolbar-bulk", { "is-idle": !J.value.size }]),
							onClick: r[9] ||= (e) => Q("retryBulk"),
							disabled: !J.value.size
						}, "重试", 10, Nn),
						_("button", {
							type: "button",
							class: x(["ui-button ui-button--danger registration-toolbar-bulk", { "is-idle": !J.value.size }]),
							onClick: r[10] ||= (e) => Q("deleteBulk"),
							disabled: !J.value.size
						}, "删除", 10, Pn),
						_("button", {
							type: "button",
							class: "ui-button",
							onClick: r[11] ||= (e) => Q("cancelAll")
						}, "取消排队"),
						_("button", {
							type: "button",
							class: "ui-button",
							onClick: ze
						}, "刷新")
					]),
					_("button", {
						type: "button",
						class: "ui-link",
						"aria-label": "恢复注册任务列宽",
						onClick: ee
					}, "恢复列宽"),
					_("span", Fn, [c(be, {
						values: pe.value,
						sources: Se.value,
						open: X.value === "all",
						"onUpdate:open": r[12] ||= (e) => X.value = e ? "all" : null,
						onChange: ge
					}, null, 8, [
						"values",
						"sources",
						"open"
					])]),
					he.value.length ? (t(), O("button", {
						key: 0,
						type: "button",
						class: "ui-link",
						onClick: Re
					}, "清筛")) : l("", !0)
				])]),
				E(C).error ? (t(), O("div", In, [k(h(E(C).error) + " ", 1), _("button", {
					type: "button",
					class: "ui-link",
					onClick: ze
				}, "重试")])) : l("", !0),
				_("div", Ln, [_("table", {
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
						onChange: Be
					}, null, 32)) : e.filter ? (t(), g(be, {
						key: 1,
						column: e.filter,
						values: pe.value,
						sources: Se.value,
						open: X.value === e.filter,
						"onUpdate:open": (t) => X.value = t ? e.filter : null,
						onChange: ge
					}, null, 8, [
						"column",
						"values",
						"sources",
						"open",
						"onUpdate:open"
					])) : (t(), O("span", Rn, h(e.label), 1)), n < j.length - 1 ? (t(), g(ne, {
						key: 3,
						label: e.label,
						onStart: (e) => E(D).resize(n, e),
						onNudge: (e) => E(D).resizeWithKeyboard(n, e)
					}, null, 8, [
						"label",
						"onStart",
						"onNudge"
					])) : l("", !0)], 2)), 64))])]),
					_("tbody", null, [fe.value.length ? l("", !0) : (t(), g(re, {
						key: 0,
						colspan: 11,
						loading: E(C).loading,
						"loading-title": "正在加载任务…",
						title: "暂无匹配任务"
					}, null, 8, ["loading"])), (t(!0), O(f, null, a(fe.value, (e) => (t(), O("tr", {
						key: String(e.id),
						class: x({ "is-selected": J.value.has(String(e.id)) })
					}, [
						_("td", zn, [_("input", {
							type: "checkbox",
							"aria-label": `选择任务 ${e.id}`,
							checked: J.value.has(String(e.id)),
							disabled: ["running", "stopping"].includes(String(e.status)),
							onChange: (t) => Ve(e.id, t)
						}, null, 40, Bn)]),
						_("td", null, [c(A, {
							text: `#${e.id}`,
							secondary: e.parent_job_id ? `↳ #${e.parent_job_id}` : void 0
						}, null, 8, ["text", "secondary"])]),
						_("td", Vn, [c(A, {
							text: String(e.email || "—"),
							title: e.email ? String(e.email) : void 0
						}, null, 8, ["text", "title"])]),
						_("td", null, [c(A, { text: Ae(e.email_source) }, null, 8, ["text"])]),
						_("td", null, [c(A, { text: ke(e.registration_driver) }, null, 8, ["text"])]),
						_("td", null, [c(A, {
							text: He(e),
							secondary: String(e.proxy_status || "")
						}, null, 8, ["text", "secondary"])]),
						_("td", null, [_("span", {
							class: x(["ui-badge registration-status-badge", `ui-badge--${Me(e)}`]),
							title: je(e.debug_state === "paused" ? "debug_paused" : e.display_status || e.status)
						}, h(je(e.debug_state === "paused" ? "debug_paused" : e.display_status || e.status)), 11, Hn)]),
						_("td", null, [c(A, {
							class: "ui-time",
							text: E(F)(e.started_at).text,
							secondary: E(F)(e.started_at).secondary,
							title: E(P)(e.started_at)
						}, null, 8, [
							"text",
							"secondary",
							"title"
						])]),
						_("td", null, [c(A, {
							class: "ui-time",
							text: E(F)(e.completed_at).text,
							secondary: E(F)(e.completed_at).secondary,
							title: E(P)(e.completed_at)
						}, null, 8, [
							"text",
							"secondary",
							"title"
						])]),
						_("td", null, [e.error_message || e.error_info ? (t(), g(ie, {
							key: 0,
							"data-registration-result": "",
							label: _e(e),
							title: String(e.error_message || _e(e)),
							tone: "danger"
						}, {
							details: n(() => [_("p", null, h(e.error_message || _e(e)), 1), e.error_info ? (t(), O("p", Un, h(e.error_info), 1)) : l("", !0)]),
							_: 2
						}, 1032, ["label", "title"])) : (t(), g(A, {
							key: 1,
							text: "—"
						}))]),
						_("td", Wn, [_("div", Gn, [
							_("button", {
								type: "button",
								class: "ui-link",
								onClick: (t) => E(y).openLog(e.id)
							}, "日志", 8, Kn),
							e.manual_otp_required && e.status === "running" ? (t(), O(f, { key: 0 }, [i(_("input", {
								"onUpdate:modelValue": (t) => Y.value[String(e.id)] = t,
								class: "registration-otp-input",
								placeholder: "邮箱验证码"
							}, null, 8, qn), [[w, Y.value[String(e.id)]]]), _("button", {
								type: "button",
								class: "ui-button registration-otp-btn",
								onClick: (t) => Ge(e)
							}, "提交验证码", 8, Jn)], 64)) : l("", !0),
							[
								"pending",
								"running",
								"stopping"
							].includes(String(e.status)) ? (t(), O("button", {
								key: 1,
								type: "button",
								class: "ui-link ui-link--danger",
								onClick: (t) => Q("stop", e)
							}, "停止", 8, Yn)) : l("", !0),
							e.retryable ? (t(), O("button", {
								key: 2,
								type: "button",
								class: "ui-link",
								onClick: (t) => Q("retry", e)
							}, "重试", 8, Xn)) : l("", !0),
							_("button", {
								type: "button",
								class: "ui-link ui-link--danger",
								disabled: ["running", "stopping"].includes(String(e.status)),
								onClick: (t) => Q("delete", e)
							}, "删除", 8, Zn)
						])])
					], 2))), 128))])
				], 4)]),
				c(le, {
					label: "注册任务分页",
					page: K.value,
					size: q.value,
					total: E(C).total,
					busy: E(C).loading,
					"onUpdate:page": r[13] ||= (e) => {
						K.value = e, E(y).load(We());
					},
					"onUpdate:size": r[14] ||= (e) => {
						q.value = e, K.value = 1, E(y).load(We());
					}
				}, null, 8, [
					"page",
					"size",
					"total",
					"busy"
				])
			], 512), [[T, de.value]]),
			_("dialog", {
				ref_key: "logDialog",
				ref: N,
				class: "registration-dialog registration-log-dialog",
				"aria-labelledby": "registration-log-title",
				onCancel: r[17] ||= b((...e) => E(y).closeDetail && E(y).closeDetail(...e), ["prevent"]),
				onClose: r[18] ||= (...e) => E(y).closeDetail && E(y).closeDetail(...e),
				onClick: Ie
			}, [_("header", null, [_("div", Qn, [_("h2", $n, "任务 #" + h(E(C).detail.id) + " 日志", 1), E(C).detail.job ? (t(), O(f, { key: 0 }, [E(C).detail.job.email ? (t(), O("span", {
				key: 0,
				class: "registration-dialog-email",
				title: String(E(C).detail.job.email)
			}, h(E(C).detail.job.email), 9, er)) : l("", !0), _("span", { class: x(["ui-badge registration-status-badge", `ui-badge--${Me(E(C).detail.job)}`]) }, h(je(E(C).detail.job.debug_state === "paused" ? "debug_paused" : E(C).detail.job.display_status || E(C).detail.job.status)), 3)], 64)) : l("", !0)]), _("button", {
				type: "button",
				class: "ui-button registration-dialog-close",
				onClick: r[15] ||= (...e) => E(y).closeDetail && E(y).closeDetail(...e)
			}, "关闭")]), _("div", tr, [
				E(C).detail.loading ? (t(), O("p", nr, "加载中…")) : l("", !0),
				E(C).detail.error ? (t(), O("p", rr, h(E(C).detail.error), 1)) : l("", !0),
				_("pre", ir, h(E(C).detail.log || "（暂无日志）"), 1),
				E(C).detail.debug?.enabled ? (t(), O("div", ar, [
					r[25] ||= _("strong", null, "网络调试", -1),
					_("div", or, [
						_("button", {
							type: "button",
							class: "ui-button",
							disabled: E(C).detail.comparing,
							onClick: Ke
						}, "与同批成功任务对比", 8, sr),
						_("a", {
							class: "ui-link",
							href: `/api/jobs/${E(C).detail.id}/debug/har`,
							download: ""
						}, "下载脱敏 HAR", 8, cr),
						_("button", {
							type: "button",
							class: "ui-button ui-button--primary",
							onClick: r[16] ||= (e) => E(y).action(`/api/jobs/${E(C).detail.id}/debug/release`, { action: "finish" })
						}, "结束调试并收口")
					]),
					E(C).detail.comparison ? (t(), O("pre", lr, h(typeof E(C).detail.comparison == "object" ? JSON.stringify(E(C).detail.comparison, null, 2) : E(C).detail.comparison), 1)) : l("", !0),
					E(C).detail.compareError ? (t(), O("p", ur, h(E(C).detail.compareError), 1)) : l("", !0)
				])) : l("", !0),
				E(C).detail.diagnostics?.captured ? (t(), O("div", dr, [
					r[27] ||= _("strong", null, "失败诊断", -1),
					E(C).detail.diagnostics.screenshot_url ? (t(), O("a", {
						key: 0,
						class: "ui-link",
						href: String(E(C).detail.diagnostics.screenshot_url),
						target: "_blank",
						rel: "noopener"
					}, "打开失败截图", 8, fr)) : l("", !0),
					_("details", pr, [r[26] ||= _("summary", null, "完整诊断证据", -1), _("pre", null, h(typeof E(C).detail.diagnostics == "object" ? JSON.stringify(E(C).detail.diagnostics, null, 2) : E(C).detail.diagnostics), 1)])
				])) : l("", !0)
			])], 544)
		], 8, hn));
	}
});
// src/registration.ts
function hr(e, t = {}) {
	let n = C(mr, { deps: {
		...t,
		api: t.api || tn()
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
export { hr as mountRegistration };
