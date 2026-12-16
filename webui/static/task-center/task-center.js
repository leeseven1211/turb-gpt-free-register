import { $ as e, A as t, C as n, F as r, K as i, L as a, M as o, N as s, R as c, S as l, T as u, U as d, V as f, W as p, _ as m, a as h, at as g, c as _, d as v, et as y, f as b, ft as x, g as S, h as C, ht as w, i as T, j as E, k as D, l as O, m as k, mt as A, n as j, nt as M, o as ee, pt as N, q as P, s as F, st as I, t as L, ut as R, v as z, x as B } from "./_plugin-vue_export-helper-BjR0h-zT.js";
import { n as V } from "./time-DOD6oyhP.js";
import { A as te, B as H, C as ne, D as re, E as ie, F as U, H as ae, I as W, L as oe, M as G, N as K, O as se, P as ce, R as q, S as J, T as Y, V as le, _ as ue, a as de, b as fe, c as pe, d as me, f as he, g as ge, h as _e, i as ve, j as ye, k as be, l as xe, m as Se, n as Ce, o as we, p as Te, r as Ee, s as De, t as Oe, u as ke, v as Ae, w as je, x as X, y as Me, z as Ne } from "./DiagnosticPanel-DSJaBXhv.js";
import { a as Pe, i as Fe, n as Ie } from "./taskIds-BlchWwUp.js";
import { t as Le } from "./useVisibilityGate-DALiip42.js";
import { n as Re, t as ze } from "./errorLabels-ByRHv-Dk.js";
import { n as Be, t as Ve } from "./tasks-Okq28lnZ.js";
import { t as He } from "./useAbortableRequest-D161P9N1.js";
import { n as Ue, r as We, t as Ge } from "./ListFilterSummary-3Ygd-SvC.js";
import { t as Ke } from "./FilterRadio-CFw_LniE.js";
import { n as qe, t as Je } from "./ColumnResizer-CQJ5BWt2.js";
import { t as Ye } from "./MobileListTools-Cp-udG4g.js";
import { n as Xe } from "./usePageScroll-LtKp46lw.js";
import { C as Ze, E as Qe, O as $e, S as et, T as tt, _ as nt, c as rt, d as it, f as at, g as ot, l as st, o as ct, p as lt, s as ut, v as dt, w as ft, x as pt } from "./ChoiceSurface-qEdZMeq6.js";
import { t as mt } from "./ListPagination-tUD_RcyW.js";
import { t as ht } from "./ListToolbar-DcggJyU2.js";
import { t as gt } from "./toast-T1KNFB7d.js";
import { n as _t } from "./client-CRe32H5F.js";
import { t as vt } from "./bulkMutations-2DN7GvDH.js";
import { t as yt } from "./dialogService-B_vw-SQL.js";
// src/features/tasks/detail/readContext.ts
var bt = (e) => e instanceof Error ? e.message : "读取失败，请重试";
// src/features/tasks/detail/useTaskEventStream.ts
function xt(e, t) {
	let { taskId: n, runId: r } = t, i = g([]), a = M(""), o = M(!1), s = M(null), c = M("tail"), l = M(!1), u = M(!1), d = 0, f = !1, p = !1, m = null, h = null;
	function _() {
		f = p = !1, m = null, o.value = !1;
	}
	function v() {
		d += 1, _(), h = null, a.value = "", i.value = [], s.value = null, l.value = u.value = !1, c.value = "tail";
	}
	function y(g = "incremental", _ = !1) {
		if (!t.canRead() || !r.value || !n.value) return;
		if (g === "incremental" && f) return p ? (_ || (o.value = !0), m || Promise.resolve()) : void 0;
		if (g === "incremental" && c.value === "start" && u.value || g === "next" && !u.value) return;
		let v = t.version(), y = ++d, b = g === "tail" || g === "start" || s.value === null, x = {
			limit: 500,
			...g === "start" ? { after_id: 0 } : g !== "tail" && s.value !== null ? { after_id: s.value } : {}
		};
		return f = !0, p = _, _ || (o.value = !0), m = (async () => {
			try {
				let o = await e.events(n.value, r.value, x, t.signal());
				if (!t.current(v) || y !== d) return;
				i.value = b ? o.items : _e(i.value, o.items), s.value = o.next_after_id, h = r.value, (g === "tail" || g === "start") && (c.value = g), b && c.value === "tail" ? (l.value = o.has_more, u.value = !1) : (u.value = o.has_more, c.value === "start" && (l.value = !1)), a.value = "";
			} catch (e) {
				t.current(v) && y === d && (a.value = bt(e));
			} finally {
				t.current(v) && y === d && (f = !1, p = !1, m = null, o.value = !1);
			}
		})(), m;
	}
	return {
		events: i,
		eventsError: a,
		eventsLoading: o,
		eventsMode: c,
		eventsEarlier: l,
		eventsMore: u,
		loadEvents: y,
		invalidate: _,
		clearRun: v,
		loadedRun: () => h
	};
}
// src/features/tasks/detail/useTaskLogStream.ts
function St(e, t) {
	let { taskId: n, runId: r, stepFilter: i, tab: a } = t, o = g([]), s = M(""), c = M(!1), l = M(null), u = M("tail"), f = M(!1), p = M(!1), m = M(!0), h = M(null), _ = M(null), v = M(null), y = M(""), b = 0, x = !1, S = !1, C = null, w = null;
	function T() {
		x = S = !1, C = null, c.value = !1;
	}
	function E() {
		b += 1, T(), w = null, s.value = "", o.value = [], l.value = null, f.value = p.value = !1, u.value = "tail", m.value = !0, h.value = _.value = null, v.value = null;
	}
	function D(a = "incremental", d = !1) {
		if (!t.canRead() || !r.value || !n.value) return;
		if (a === "incremental" && x) return S ? (d || (c.value = !0), C || Promise.resolve()) : void 0;
		if (a === "incremental" && p.value || a === "previous" && (!f.value || h.value === null) || a === "next" && !p.value) return;
		let g = t.version(), T = ++b, E = a === "tail" || a === "start" || l.value === null, D = {
			limit: 500,
			...i.value ? { stage: i.value } : {},
			...y.value ? { q: y.value } : {},
			...a === "previous" ? { before: h.value } : a === "start" ? { cursor: 0 } : a !== "tail" && l.value !== null ? { cursor: l.value } : {}
		};
		return x = !0, S = d, d || (c.value = !0), C = (async () => {
			try {
				let i = await e.logs(n.value, r.value, D, t.signal());
				if (!t.current(g) || T !== b) return;
				o.value = E ? i.items : a === "previous" ? [...i.items, ...o.value] : [...o.value, ...i.items], a !== "previous" && (l.value = i.end_cursor ?? i.next_cursor), (E || a === "previous") && (h.value = i.start_cursor ?? (a === "start" ? 0 : null)), _.value = i.size ?? null, v.value = i.unavailable_reason ?? null, w = r.value, (a === "tail" || a === "start") && (u.value = a), a !== "previous" && (p.value = i.has_after ?? i.has_more), (E || a === "previous") && (f.value = i.has_before ?? (u.value === "tail" && i.available)), m.value = i.available, s.value = "";
			} catch (e) {
				t.current(g) && T === b && (s.value = bt(e));
			} finally {
				t.current(g) && T === b && (x = !1, S = !1, C = null, c.value = !1);
			}
		})(), C;
	}
	function O() {
		b += 1, x = S = !1, C = null, c.value = !1, o.value = [], l.value = h.value = null, f.value = p.value = !1, w = null;
	}
	function k(e) {
		return y.value = e.trim(), O(), D("tail");
	}
	return d(i, () => {
		O(), a.value === "logs" && t.canRead() && D("tail");
	}), {
		logs: o,
		logsError: s,
		logsLoading: c,
		logsMode: u,
		logsEarlier: f,
		logsMore: p,
		logsAvailable: m,
		logStartCursor: h,
		logSize: _,
		logUnavailableReason: v,
		logSearch: y,
		searchLogs: k,
		loadLogs: D,
		invalidate: T,
		clearRun: E,
		loadedRun: () => w
	};
}
// src/features/tasks/detail/useTaskDetail.ts
function Ct(t = Be, n = () => {}) {
	let r = M(!1), i = M(!0), a = M(null), o = M(null), s = g(null), c = g(null), l = M("events"), u = M(null), d = M(""), f = M(""), p = M(!1), m = k(() => s.value?.runs || []), h = k(() => m.value.find((e) => Fe(e.id, o.value))), _ = He(), v = _.start(), y = 0, b = null, x, S = !1;
	function C() {
		x !== void 0 && clearTimeout(x), x = void 0;
	}
	function w() {
		v = _.start(), b = null, O.invalidate(), A.invalidate(), p.value = !1, C();
	}
	let T = (e) => _.isCurrent(e) && r.value, E = () => r.value && i.value && !!a.value, D = {
		taskId: a,
		runId: o,
		canRead: E,
		version: () => v.generation,
		current: T,
		signal: () => v.signal
	}, O = xt(t, D), A = St(t, {
		...D,
		stepFilter: u,
		tab: l
	}), { events: j, eventsError: ee, eventsLoading: N, eventsMode: P, eventsEarlier: F, eventsMore: I, loadEvents: L } = O, { logs: R, logsError: z, logsLoading: B, logsMode: V, logsEarlier: te, logsMore: H, logsAvailable: ne, logStartCursor: re, logSize: ie, logUnavailableReason: U, logSearch: ae, searchLogs: W, loadLogs: G } = A;
	function K() {
		C(), E() && (!s.value || oe(s.value)) && (x = setTimeout(() => void J(!0), 2e3));
	}
	function se() {
		O.clearRun(), A.clearRun(), c.value = null, f.value = "";
	}
	async function ce(e) {
		if (a.value && o.value) try {
			let n = await t.progress(a.value, o.value, v.signal);
			if (!T(e)) return;
			c.value = n.progress, f.value = "";
		} catch (t) {
			T(e) && (f.value = bt(t));
		}
	}
	function q() {
		return J(!1);
	}
	function J(e) {
		if (!E() || !a.value) return Promise.resolve();
		if (e && s.value || (p.value = !0), b) return b;
		let t = v.generation, n = ++y;
		return b = Y(t, n, e).finally(() => {
			T(t) && n === y && (b = null, p.value = !1, K());
		}), b;
	}
	async function Y(e, r, i) {
		if (a.value) {
			C();
			try {
				let c = await t.detail(a.value, v.signal);
				if (!T(e) || r !== y) return;
				s.value = c.task;
				let u = c.task.runs || [];
				if (o.value && !u.some((e) => Fe(e.id, o.value))) {
					se(), d.value = `所选运行 #${o.value} 不存在或已不可用，请选择其他运行。`;
					return;
				}
				let f = o.value || c.task.last_run_id || u.at(-1)?.id || null, p = u.some((e) => Fe(e.id, f)) ? f : u.at(-1)?.id || null;
				if (p !== o.value && (se(), o.value = p), d.value = "", o.value) {
					let t = i && Fe(O.loadedRun(), o.value), n = i && Fe(A.loadedRun(), o.value);
					await Promise.allSettled([
						ce(e),
						L("incremental", t),
						...l.value === "logs" ? [G("incremental", n)] : []
					]);
				}
				if (!T(e)) return;
				!oe(c.task) && !S && (S = !0, n());
			} catch (t) {
				T(e) && (d.value = bt(t));
			}
		}
	}
	function le(e, t, n) {
		return w(), r.value = !0, a.value = Pe(e), o.value = Ie(t), s.value = null, d.value = "", l.value = "events", ae.value = "", u.value = n || null, S = !1, se(), q();
	}
	function ue() {
		r.value = !1, w();
	}
	function de(e) {
		if (e = Pe(e), !Fe(e, o.value)) return w(), o.value = e, u.value = null, se(), q();
	}
	function fe(e) {
		if (l.value = e, e === "logs") return G();
	}
	function pe(e) {
		i.value !== e && (i.value = e, e ? r.value && J(!0) : w());
	}
	return e(ue), {
		opened: r,
		taskId: a,
		runId: o,
		task: s,
		runs: m,
		selectedRun: h,
		progress: c,
		events: j,
		logs: R,
		tab: l,
		stepFilter: u,
		error: d,
		progressError: f,
		eventsError: ee,
		logsError: z,
		loading: p,
		eventsLoading: N,
		logsLoading: B,
		eventsMode: P,
		logsMode: V,
		eventsEarlier: F,
		eventsMore: I,
		logsEarlier: te,
		logsMore: H,
		logsAvailable: ne,
		logStartCursor: re,
		logSize: ie,
		logUnavailableReason: U,
		logSearch: ae,
		searchLogs: W,
		open: le,
		close: ue,
		selectRun: de,
		selectTab: fe,
		setVisible: pe,
		refresh: q,
		loadEvents: L,
		loadLogs: G
	};
}
// src/features/tasks/detail/useTaskDetailScroll.ts
function wt(e) {
	let n = M(), r = M(0), i = !1, a = 0, o = () => JSON.stringify([
		e.taskId.value,
		e.runId.value,
		e.tab.value,
		e.stepFilter.value,
		e.logSearch.value
	]);
	function s() {
		a += 1, i = !1;
	}
	function c() {
		r.value = 0;
	}
	function l() {
		n.value && (n.value.scrollTop = 0);
	}
	function u() {
		n.value && (n.value.scrollTop = n.value.scrollHeight), r.value = 0;
	}
	async function f(s) {
		let c = ++a, l = o();
		i = !0;
		let u = n.value?.scrollHeight || 0, d = n.value?.scrollTop || 0;
		e.tab.value === "events" && s !== "previous" ? await e.loadEvents(s) : await e.loadLogs(s), await t(), c === a && l === o() && (n.value && s === "previous" ? n.value.scrollTop = d + n.value.scrollHeight - u : n.value && s !== "next" && (n.value.scrollTop = s === "tail" ? n.value.scrollHeight : 0), r.value = 0, i = !1);
	}
	function p(t) {
		let r = n.value;
		e.dialog.value && e.dialog.value.scrollHeight > e.dialog.value.clientHeight + 1 || t.defaultPrevented || t.target instanceof Element && t.target.closest(".tc-step-dialog") || !r || t.ctrlKey || t.shiftKey || r.contains(t.target) || !t.deltaY || r.scrollHeight <= r.clientHeight || (t.preventDefault(), r.scrollTop += t.deltaY * (t.deltaMode === 1 ? 16 : t.deltaMode === 2 ? r.clientHeight : 1));
	}
	return d([e.events, e.logs], async ([a, o], [s, c]) => {
		if (i) return;
		let l = n.value, d = !l || l.scrollTop + l.clientHeight >= l.scrollHeight - 40, f = e.tab.value === "events" ? a.length - s.length : e.tab.value === "logs" ? o.length - c.length : 0;
		f <= 0 || (await t(), d ? u() : r.value += f);
	}), d([
		e.taskId,
		e.runId,
		e.tab,
		e.stepFilter,
		e.logSearch
	], () => {
		s();
	}), d(e.stepFilter, () => {
		r.value = 0, l();
	}), {
		scroller: n,
		newItems: r,
		cancelWindow: s,
		resetNewItems: c,
		scrollToTop: l,
		scrollLatest: u,
		loadWindow: f,
		scrollFromHeader: p
	};
}
// src/features/tasks/detail/TaskDetailHeader.vue?vue&type=script&setup=true&lang.ts
var Tt = { class: "tc-detail-header" }, Et = { id: "tc-detail-title" }, Dt = { key: 0 }, Ot = ["title"], kt = {
	key: 1,
	class: "tc-detail-run"
}, At = ["value", "disabled"], jt = ["value"], Mt = {
	key: 1,
	value: ""
}, Nt = ["value"], Pt = { class: "tc-detail-header-actions" }, Ft = ["disabled"], It = /* @__PURE__ */ n({
	__name: "TaskDetailHeader",
	props: {
		taskId: {},
		task: {},
		target: {},
		runSummary: {},
		runId: {},
		runs: {},
		selectedRun: {},
		loading: { type: Boolean }
	},
	emits: [
		"refresh",
		"close",
		"selectRun"
	],
	setup(e, { emit: t }) {
		let n = t;
		return (t, i) => (r(), z("header", Tt, [
			C("h2", Et, [B(" 任务 #" + w(e.taskId) + " ", 1), e.task ? (r(), z("span", Dt, w(R(H)("task_type", e.task.task_type)), 1)) : m("", !0)]),
			C("span", {
				class: "tc-detail-target",
				title: String(e.target),
				tabindex: "0"
			}, w(e.target), 9, Ot),
			e.runSummary ? (r(), z("div", {
				key: 0,
				class: x(["tc-detail-status", `tc-detail-status--${R(Ne)(e.runSummary.status)}`])
			}, [C("strong", null, w(R(H)("status", e.runSummary.status)), 1), C("span", null, "耗时 " + w(R(W)(e.runSummary.duration_ms)), 1)], 2)) : m("", !0),
			e.task ? (r(), z("label", kt, [i[3] ||= C("span", null, "运行", -1), C("select", {
				value: e.runId || "",
				"aria-label": "选择执行实例",
				disabled: e.runs.length < 2 && (!e.runId || !!e.selectedRun),
				onChange: i[0] ||= (e) => n("selectRun", e)
			}, [e.runId && !e.selectedRun ? (r(), z("option", {
				key: 0,
				value: e.runId,
				disabled: ""
			}, "运行 #" + w(e.runId) + " 不可用", 9, jt)) : e.runs.length ? m("", !0) : (r(), z("option", Mt, "暂无运行")), (r(!0), z(v, null, a(e.runs, (e) => (r(), z("option", {
				key: e.id,
				value: e.id
			}, " 第 " + w(e.run_no || "—") + " 次 · " + w(R(H)("status", e.status)), 9, Nt))), 128))], 40, At)])) : m("", !0),
			C("div", Pt, [C("button", {
				type: "button",
				class: "ui-refresh-button",
				disabled: e.loading,
				onClick: i[1] ||= (e) => n("refresh")
			}, w(e.loading ? "刷新中…" : "刷新"), 9, Ft), C("button", {
				type: "button",
				autofocus: "",
				"aria-label": "关闭任务详情",
				onClick: i[2] ||= (e) => n("close")
			}, " 关闭 ")])
		]));
	}
}), Lt = { class: "tc-detail-view-toolbar" }, Rt = [
	"id",
	"data-detail-tab",
	"aria-selected",
	"aria-controls",
	"tabindex",
	"onClick"
], zt = {
	key: 0,
	class: "tc-detail-read-toolbar"
}, Bt = ["aria-pressed", "disabled"], Vt = ["aria-pressed", "disabled"], Ht = /* @__PURE__ */ n({
	__name: "TaskDetailToolbar",
	props: {
		tab: {},
		steps: {},
		stepFilter: {},
		eventsMode: {},
		logsMode: {},
		eventsLoading: { type: Boolean },
		logsLoading: { type: Boolean },
		runId: {}
	},
	emits: [
		"selectTab",
		"clearFilter",
		"loadWindow"
	],
	setup(e, { emit: t }) {
		let n = e, i = t, o = [
			{
				id: "events",
				label: "事件时间线"
			},
			{
				id: "logs",
				label: "运行日志"
			},
			{
				id: "artifacts",
				label: "诊断资源"
			}
		], s = k(() => n.steps.find((e) => X(e) === n.stepFilter || !!(n.stepFilter && e.raw_stages?.includes(n.stepFilter))));
		function c(e) {
			if (![
				"ArrowLeft",
				"ArrowRight",
				"Home",
				"End"
			].includes(e.key)) return;
			let t = o.findIndex((e) => e.id === n.tab), r = e.key === "Home" ? 0 : e.key === "End" ? o.length - 1 : (t + (e.key === "ArrowRight" ? 1 : -1) + o.length) % o.length;
			e.preventDefault(), i("selectTab", o[r].id), e.currentTarget.querySelector(`[data-detail-tab="${o[r].id}"]`)?.focus();
		}
		return (t, n) => (r(), z("div", Lt, [
			C("div", {
				class: "tc-detail-tabs",
				role: "tablist",
				"aria-label": "任务详情视图",
				onKeydown: c
			}, [(r(), z(v, null, a(o, (t) => C("button", {
				id: `tc-detail-tab-${t.id}`,
				key: t.id,
				type: "button",
				role: "tab",
				"data-detail-tab": t.id,
				"aria-selected": e.tab === t.id,
				"aria-controls": `tc-detail-panel-${t.id}`,
				tabindex: e.tab === t.id ? 0 : -1,
				onClick: (e) => i("selectTab", t.id)
			}, w(t.label), 9, Rt)), 64))], 32),
			C("div", { class: x(["tc-detail-filter", { "is-active": !!e.stepFilter }]) }, [C("span", null, [n[3] ||= B("当前查看：", -1), C("strong", null, w(s.value ? R(J)(s.value) : e.stepFilter || "全流程"), 1)]), e.stepFilter ? (r(), z("button", {
				key: 0,
				type: "button",
				onClick: n[0] ||= (e) => i("clearFilter")
			}, "清除步骤筛选")) : m("", !0)], 2),
			e.tab === "artifacts" ? m("", !0) : (r(), z("div", zt, [C("button", {
				type: "button",
				"aria-pressed": (e.tab === "events" ? e.eventsMode : e.logsMode) === "start",
				disabled: e.eventsLoading || e.logsLoading || !e.runId,
				onClick: n[1] ||= (e) => i("loadWindow", "start")
			}, " 从头加载", 8, Bt), C("button", {
				type: "button",
				"aria-pressed": (e.tab === "events" ? e.eventsMode : e.logsMode) === "tail",
				disabled: e.eventsLoading || e.logsLoading || !e.runId,
				onClick: n[2] ||= (e) => i("loadWindow", "tail")
			}, " 最近记录 ", 8, Vt)]))
		]));
	}
}), Ut = {
	id: "tc-detail-panel-events",
	role: "tabpanel",
	"aria-labelledby": "tc-detail-tab-events",
	tabindex: "0"
}, Wt = {
	key: 0,
	class: "tc-detail-error",
	role: "alert"
}, Gt = ["disabled"], Kt = {
	key: 1,
	class: "tc-detail-notice"
}, qt = {
	key: 2,
	class: "tc-detail-empty",
	role: "status"
}, Jt = { class: "tc-event-meta" }, Yt = ["data-level"], Xt = { class: "tc-event-stage" }, Zt = {
	key: 0,
	class: "tc-event-step"
}, Qt = ["data-state"], $t = { class: "tc-event-id" }, en = {
	key: 0,
	class: "tc-technical"
}, tn = ["disabled"], nn = /* @__PURE__ */ n({
	__name: "TaskDetailEventsPanel",
	props: {
		active: { type: Boolean },
		events: {},
		steps: {},
		stepFilter: {},
		eventsError: {},
		eventsLoading: { type: Boolean },
		eventsEarlier: { type: Boolean },
		eventsMore: { type: Boolean }
	},
	emits: ["retry", "loadNext"],
	setup(e, { emit: t }) {
		let n = e, i = t, o = k(() => ue(n.events.filter((e) => Te(e, n.stepFilter, n.steps))));
		function s(e) {
			let t = ge(e.detail), r = Y(e.main_step_id || t.main_step_id), i = Y(e.raw_stage || t.raw_stage || e.stage), a = n.steps.filter((e) => r ? X(e) === r : e.raw_stages?.includes(i));
			if (a.length !== 1) {
				let t = Y(e.event_id || e.id);
				if (t) {
					let e = n.steps.filter((e) => je(e.event_ids).includes(t));
					e.length === 1 && (a = e);
				}
			}
			if (a.length !== 1 && (i === "nested_live_check" || (i === "remote_request" || i === "reconcile") && Y(t.action) === "token_refresh")) {
				let e = n.steps.find((e) => X(e) === "refresh_token") || n.steps.find((e) => X(e) === "access_token") || n.steps.find((e) => X(e) === "authenticate");
				if (e) return J(e);
			}
			return a.length !== 1 && (i === "queued" || Y(e.event_type).startsWith("run.")) ? "运行状态" : a.length === 1 ? J(a[0]) : "未关联步骤";
		}
		let c = k(() => o.value.map((e) => {
			let t = ke(e), n = Se(e.detail);
			return {
				event: e,
				state: t,
				timestamp: V(e.created_at),
				stageLabel: e.stage_label || H("stage", e.stage),
				association: s(e),
				stateLabel: t ? Ae(t) : "记录",
				detailJson: n ? JSON.stringify(n, null, 2) : null
			};
		}));
		return (t, n) => P((r(), z("section", Ut, [
			e.eventsError ? (r(), z("p", Wt, [B(" 事件读取失败：" + w(e.eventsError), 1), C("button", {
				type: "button",
				disabled: e.eventsLoading,
				onClick: n[0] ||= (e) => i("retry")
			}, "重试", 8, Gt)])) : m("", !0),
			e.eventsEarlier ? (r(), z("p", Kt, "当前展示最近记录；更早历史可通过“从头加载”读取。")) : m("", !0),
			o.value.length ? m("", !0) : (r(), z("div", qt, w(e.eventsLoading ? "正在读取事件…" : e.stepFilter ? "当前步骤暂无关联事件" : "此运行暂无事件"), 1)),
			(r(!0), z(v, null, a(c.value, (e) => (r(), z("article", {
				key: e.event.id,
				class: x(["tc-event", {
					"tc-event--error": e.state === "failed",
					"tc-event--success": e.state === "success" || e.state === "recovered",
					"tc-event--running": e.state === "running",
					"tc-event--warning": [
						"stopped",
						"interrupted",
						"debug_paused",
						"attention_required",
						"queued"
					].includes(e.state)
				}])
			}, [
				C("div", Jt, [
					C("time", null, w(e.timestamp), 1),
					C("span", {
						class: "tc-event-level",
						"data-level": (e.event.level || "INFO").toUpperCase()
					}, w(e.event.level || "INFO"), 9, Yt),
					C("strong", Xt, w(e.stageLabel), 1),
					e.association ? (r(), z("span", Zt, w(e.association), 1)) : m("", !0),
					C("span", {
						class: "tc-event-state",
						"data-state": e.state || "info"
					}, w(e.stateLabel), 9, Qt),
					C("small", $t, "事件 " + w(e.event.event_id || e.event.id), 1)
				]),
				C("p", null, w(e.event.message || "—"), 1),
				e.detailJson ? (r(), z("details", en, [n[2] ||= C("summary", null, "技术详情", -1), C("pre", null, w(e.detailJson), 1)])) : m("", !0)
			], 2))), 128)),
			e.eventsMore ? (r(), z("button", {
				key: 3,
				class: "tc-load-more",
				type: "button",
				disabled: e.eventsLoading,
				onClick: n[1] ||= (e) => i("loadNext")
			}, w(e.eventsLoading ? "正在读取…" : "继续加载后续事件"), 9, tn)) : m("", !0)
		], 512)), [[F, e.active]]);
	}
}), rn = {
	id: "tc-detail-panel-logs",
	role: "tabpanel",
	"aria-labelledby": "tc-detail-tab-logs",
	tabindex: "0"
}, an = {
	key: 0,
	class: "tc-detail-error",
	role: "alert"
}, on = ["disabled"], sn = { class: "tc-log-toolbar" }, cn = ["disabled"], ln = ["disabled"], un = ["disabled"], dn = {
	class: "tc-log-view",
	role: "group",
	"aria-label": "日志显示方式"
}, fn = ["aria-pressed"], pn = ["aria-pressed"], mn = ["href"], hn = ["href"], gn = { key: 2 }, _n = {
	key: 1,
	class: "tc-detail-notice"
}, vn = {
	key: 2,
	class: "tc-detail-notice",
	role: "status"
}, yn = ["disabled"], bn = {
	key: 4,
	class: "tc-detail-notice"
}, xn = {
	key: 5,
	class: "tc-detail-empty",
	role: "status"
}, Sn = ["data-level"], Cn = { class: "tc-event-meta" }, wn = ["data-level"], Tn = { class: "tc-log-stage" }, En = { key: 0 }, Dn = {
	key: 0,
	class: "tc-log-raw"
}, On = {
	key: 1,
	class: "tc-log-message"
}, kn = {
	key: 2,
	class: "tc-log-truncation"
}, An = {
	key: 3,
	class: "tc-technical"
}, jn = ["disabled"], Mn = /* @__PURE__ */ n({
	__name: "TaskDetailLogsPanel",
	props: {
		active: { type: Boolean },
		taskId: {},
		runId: {},
		logs: {},
		logsError: {},
		logsLoading: { type: Boolean },
		logsEarlier: { type: Boolean },
		logsMore: { type: Boolean },
		logsAvailable: { type: Boolean },
		logStartCursor: {},
		logSize: {},
		logUnavailableReason: {},
		logSearch: {},
		stepFilter: {}
	},
	emits: [
		"retry",
		"search",
		"loadWindow"
	],
	setup(e, { emit: t }) {
		let n = e, i = t, o = M("text"), s = M(""), c = k(() => n.logs), l = (e) => n.taskId && n.runId ? Be.logDownloadUrl(n.taskId, n.runId, e, {
			stage: n.stepFilter || void 0,
			q: n.logSearch || void 0
		}) : "", u = k(() => ({
			not_configured: "此运行没有保存日志文件",
			file_missing: "日志文件已不存在，历史内容可能未采集或已被清理",
			path_rejected: "日志文件路径不可用",
			read_failed: "日志文件暂时无法读取",
			incomplete_last_line: "日志文件末尾有尚未完整保存的记录；其余完整内容可正常阅读"
		})[n.logUnavailableReason || ""] || "当前 Run 没有可用运行日志，可查看事件时间线"), f = /* @__PURE__ */ new WeakMap(), p = 0, h = k(() => c.value.map((e) => {
			f.has(e) || f.set(e, ++p);
			let t = Se(e.fields);
			return {
				item: e,
				key: f.get(e),
				timestamp: e.ts ? V(e.ts) : "时间缺失",
				detailJson: t ? JSON.stringify(t, null, 2) : null,
				rawJson: JSON.stringify(e, null, 2)
			};
		}));
		return d(() => n.logSearch, (e) => {
			s.value = e;
		}), (t, n) => P((r(), z("section", rn, [
			e.logsError ? (r(), z("p", an, [B(" 日志读取失败：" + w(e.logsError), 1), C("button", {
				type: "button",
				disabled: e.logsLoading,
				onClick: n[0] ||= (e) => i("retry")
			}, "重试", 8, on)])) : m("", !0),
			C("div", sn, [C("form", {
				class: "tc-log-search",
				role: "search",
				onSubmit: n[3] ||= O((e) => i("search", s.value), ["prevent"])
			}, [
				P(C("input", {
					"onUpdate:modelValue": n[1] ||= (e) => s.value = e,
					type: "search",
					"aria-label": "搜索本次运行完整日志",
					maxlength: "1000",
					placeholder: "搜索本次运行全部已保存日志",
					disabled: !e.logsAvailable
				}, null, 8, cn), [[ee, s.value]]),
				C("button", {
					type: "submit",
					disabled: e.logsLoading || !e.logsAvailable
				}, "搜索全文", 8, ln),
				e.logSearch ? (r(), z("button", {
					key: 0,
					type: "button",
					disabled: e.logsLoading,
					onClick: n[2] ||= (e) => i("search", "")
				}, " 清除搜索 ", 8, un)) : m("", !0)
			], 32), C("div", dn, [
				C("button", {
					type: "button",
					"aria-pressed": o.value === "text",
					onClick: n[4] ||= (e) => o.value = "text"
				}, "文本", 8, fn),
				C("button", {
					type: "button",
					"aria-label": "查看原始日志记录",
					"aria-pressed": o.value === "raw",
					onClick: n[5] ||= (e) => o.value = "raw"
				}, " 原始记录 ", 8, pn),
				e.logsAvailable && e.runId && !e.logUnavailableReason ? (r(), z("a", {
					key: 0,
					href: l("text"),
					download: ""
				}, "下载文本", 8, mn)) : m("", !0),
				e.logsAvailable && e.runId && !e.logUnavailableReason ? (r(), z("a", {
					key: 1,
					href: l("jsonl"),
					download: ""
				}, "下载 JSONL", 8, hn)) : m("", !0),
				e.logsAvailable && e.logUnavailableReason ? (r(), z("small", gn, "末条记录保存完整后可下载")) : m("", !0)
			])]),
			e.logsAvailable ? (r(), z("p", _n, [
				B(" 已加载 " + w(e.logs.length) + " 条", 1),
				e.logSize == null ? m("", !0) : (r(), z(v, { key: 0 }, [B(" · 文件 " + w((e.logSize / 1024).toFixed(1)) + " KB", 1)], 64)),
				e.logStartCursor == null ? m("", !0) : (r(), z(v, { key: 1 }, [B(" · 起始字节 " + w(e.logStartCursor), 1)], 64)),
				n[8] ||= B("。", -1),
				e.logSearch || e.stepFilter ? (r(), z(v, { key: 2 }, [B("当前条件覆盖本次运行全部已保存日志。")], 64)) : (r(), z(v, { key: 3 }, [B("下载可获取本次运行全部已保存内容。")], 64))
			])) : m("", !0),
			e.logsAvailable && e.logUnavailableReason ? (r(), z("p", vn, w(u.value), 1)) : m("", !0),
			e.logsEarlier && e.logStartCursor != null ? (r(), z("button", {
				key: 3,
				class: "tc-load-more",
				type: "button",
				disabled: e.logsLoading,
				onClick: n[6] ||= (e) => i("loadWindow", "previous")
			}, " 加载更早日志 ", 8, yn)) : e.logsEarlier ? (r(), z("p", bn, "当前为最近记录；更早内容可从头加载。")) : m("", !0),
			c.value.length ? m("", !0) : (r(), z("div", xn, w(e.logsLoading ? "正在读取运行日志…" : e.logsAvailable ? e.logSearch || e.stepFilter ? "本次运行全部已保存日志中没有匹配记录" : "此运行暂无日志" : u.value), 1)),
			(r(!0), z(v, null, a(h.value, (e) => (r(), z("article", {
				key: e.key,
				class: "tc-log-line",
				"data-level": (e.item.level || "INFO").toUpperCase()
			}, [
				C("div", Cn, [
					C("time", null, w(e.timestamp), 1),
					C("strong", {
						class: "tc-log-level",
						"data-level": (e.item.level || "INFO").toUpperCase()
					}, w(e.item.level || "INFO"), 9, wn),
					C("span", Tn, w(e.item.stage_label || e.item.stage || "未关联步骤"), 1),
					e.item.parts && e.item.parts > 1 ? (r(), z("small", En, "长内容 " + w(e.item.part) + "/" + w(e.item.parts), 1)) : m("", !0)
				]),
				o.value === "raw" ? (r(), z("pre", Dn, w(e.rawJson), 1)) : (r(), z("pre", On, w(e.item.message), 1)),
				e.item.truncations?.length ? (r(), z("p", kn, " 部分技术字段保存时受到大小限制，请查看原始记录中的截断说明。 ")) : m("", !0),
				o.value === "text" && e.detailJson ? (r(), z("details", An, [n[9] ||= C("summary", null, "技术详情", -1), C("pre", null, w(e.detailJson), 1)])) : m("", !0)
			], 8, Sn))), 128)),
			e.logsMore ? (r(), z("button", {
				key: 6,
				class: "tc-load-more",
				type: "button",
				disabled: e.logsLoading,
				onClick: n[7] ||= (e) => i("loadWindow", "next")
			}, w(e.logsLoading ? "正在读取…" : "继续加载后续日志"), 9, jn)) : m("", !0)
		], 512)), [[F, e.active]]);
	}
}), Nn = {
	id: "tc-detail-panel-artifacts",
	role: "tabpanel",
	"aria-labelledby": "tc-detail-tab-artifacts",
	tabindex: "0"
}, Pn = {
	key: 0,
	class: "tc-artifact"
}, Fn = { key: 0 }, In = { class: "tc-artifact-links" }, Ln = ["href"], Rn = ["href"], zn = ["href"], Bn = {
	key: 1,
	class: "tc-detail-empty"
}, Vn = {
	key: 2,
	class: "tc-technical"
}, Hn = /* @__PURE__ */ n({
	__name: "TaskDetailArtifactsPanel",
	props: {
		active: { type: Boolean },
		selectedRun: {},
		runSummary: {},
		resources: {}
	},
	setup(e) {
		let t = e, n = k(() => t.selectedRun?.debug_artifacts);
		return (t, i) => P((r(), z("section", Nn, [
			n.value?.available ? (r(), z("article", Pn, [
				i[0] ||= C("h3", null, "Roxy 刷新调试", -1),
				C("p", null, w(n.value.state === "recording" ? "正在抓包" : "诊断已保存") + " · 请求 " + w(R(ge)(n.value.summary).request_count || 0) + " 条 ", 1),
				e.selectedRun?.result_summary?.debug_browser_kept === !0 ? (r(), z("p", Fn, " 失败窗口已保留，可在 Roxy 中查看。 ")) : m("", !0),
				C("div", In, [
					R(xe)(n.value.har_url) ? (r(), z("a", {
						key: 0,
						href: R(xe)(n.value.har_url),
						download: ""
					}, "下载 HAR", 8, Ln)) : m("", !0),
					R(xe)(n.value.page_state_url) ? (r(), z("a", {
						key: 1,
						href: R(xe)(n.value.page_state_url),
						download: ""
					}, "下载页面现场", 8, Rn)) : m("", !0),
					R(xe)(n.value.screenshot_url) ? (r(), z("a", {
						key: 2,
						href: R(xe)(n.value.screenshot_url),
						target: "_blank",
						rel: "noopener"
					}, "查看失败截图", 8, zn)) : m("", !0)
				])
			])) : m("", !0),
			(r(!0), z(v, null, a(e.resources, (e, t) => (r(), z("article", {
				key: R(Y)(e.id) || t,
				class: "tc-artifact"
			}, [
				C("h3", null, w(e.resource_type || "运行资源"), 1),
				C("p", null, w(e.provider || e.state || "—"), 1),
				C("small", null, w(R(V)(e.acquired_at || e.created_at)), 1)
			]))), 128)),
			!n.value?.available && !e.resources.length ? (r(), z("div", Bn, " 当前 Run 没有诊断资源或产物 ")) : m("", !0),
			e.runSummary?.result_summary ? (r(), z("details", Vn, [i[1] ||= C("summary", null, "执行结果字段", -1), C("pre", null, w(JSON.stringify(e.runSummary.result_summary, null, 2)), 1)])) : m("", !0)
		], 512)), [[F, e.active]]);
	}
}), Un = {
	key: 1,
	class: "tc-progress-failure tc-task-failure"
}, Wn = { key: 0 }, Gn = { key: 1 }, Kn = {
	key: 2,
	class: "tc-failure-secondary"
}, qn = { key: 3 }, Jn = { key: 0 }, Yn = { key: 1 }, Xn = { key: 2 }, Zn = /* @__PURE__ */ n({
	__name: "TaskFailure",
	props: {
		failure: {},
		execution: {},
		status: {},
		suppressInferredFailure: { type: Boolean }
	},
	emits: ["child"],
	setup(e, { emit: t }) {
		let n = e, i = t, o = k(() => n.failure && me(n.failure) ? n.failure : null), s = k(() => n.suppressInferredFailure && o.value ? null : n.failure), c = (e) => Y(e).replace(/\s+/g, " ").trim(), l = k(() => {
			let e = o.value, t = n.execution;
			if (!n.suppressInferredFailure || !e || !t) return !1;
			let r = c(e.message), i = c(t.error_message), a = c(e.error_info?.display_code || e.error_info?.code), s = c(t.error_info?.display_code || t.error_info?.code);
			if (!(/^SYS-DIAG-/i.test(s) || /_diagnostics_missing$/.test(s)) || !a || a !== s) return !1;
			let l = c(e.error_info?.cause_summary || e.error_info?.summary), u = c(t.error_info?.cause_summary || t.error_info?.summary);
			return l && u && l !== u ? !1 : !i || !!r && i === r;
		}), u = k(() => l.value ? null : n.execution), d = k(() => !!(u.value?.error_message || u.value?.error_info)), f = k(() => (s.value?.country_failures || []).filter((e) => Y(e.country).trim())), p = k(() => {
			let e = s.value;
			return e ? f.value.length && !e.error_info?.auto_refresh_at_failed ? `${f.value.length} 个国家查询失败，展开查看具体原因` : he(e) : "";
		}), h = [
			"unknown",
			"complete",
			"result",
			"event",
			"queued"
		], g = k(() => {
			let e = s.value;
			if (!e) return "";
			let t = e.stage?.replace(/_result$/, ""), n = e.error_info?.stage?.replace(/_result$/, ""), r = e.error_info?.auto_refresh_at_failed === !0, i = n === "preflight" && !!e.step_id && e.step_id !== "preflight";
			if (!r && !i && n && !h.includes(n) && n !== t) return H("stage", n);
			let a = e.label ? H("stage", e.label) || e.label : e.step_id ? H("stage", e.step_id) : "阶段记录缺失", o = r ? t && !h.includes(t) && t !== "refresh_token" ? t : n : t, c = o && !h.includes(o) && !(r && [
				"refresh_token",
				"plan_check",
				"plan_request"
			].includes(o)) ? H("stage", o) : "";
			return c && c !== a ? `${a} · ${c}` : a;
		}), _ = k(() => d.value ? U(u.value?.error_info, u.value?.error_message) : ""), y = k(() => {
			if (!s.value || !d.value) return !1;
			let e = s.value, t = e.error_info, r = u.value?.error_info, i = c(e.message), a = c(u.value?.error_message);
			if (i && a && i !== a) return !1;
			if (t?.cause_summary && r?.cause_summary) return c(t.cause_summary) === c(r.cause_summary);
			if (i && a) return i === a;
			let o = c(t?.cause_summary || t?.summary || e.message);
			return !!o && o === c(r?.cause_summary || r?.summary || n.execution?.error_message);
		}), b = k(() => ({
			...s.value ? { failure: s.value } : {},
			...d.value ? { execution: {
				error_message: u.value?.error_message,
				error_info: u.value?.error_info
			} } : {}
		}));
		return (t, n) => e.execution?.diagnostic_state === "ready" || e.execution?.diagnostic_state === "stale" ? (r(), S(Oe, {
			key: 0,
			diagnostic: e.execution.diagnostic,
			state: e.execution.diagnostic_state,
			revision: e.execution.diagnostic_revision,
			raw: e.execution.error_message,
			onChild: n[0] ||= (e, t) => i("child", e, t)
		}, null, 8, [
			"diagnostic",
			"state",
			"revision",
			"raw"
		])) : s.value || d.value ? (r(), z("details", Un, [
			C("summary", null, [
				s.value ? (r(), z("strong", Wn, w(R(me)(s.value) ? "历史失败位置" : "失败位置") + "：" + w(g.value), 1)) : (r(), z("strong", Gn, "执行失败")),
				C("span", null, w(p.value || _.value), 1),
				s.value && d.value && !y.value ? (r(), z("span", Kn, "执行错误：" + w(_.value), 1)) : m("", !0),
				u.value?.error_info?.display_code ? (r(), z("small", qn, w(u.value.error_info.display_code), 1)) : m("", !0)
			]),
			f.value.length ? (r(), z("ul", Jn, [(r(!0), z(v, null, a(f.value, (e, t) => (r(), z("li", { key: t }, w(e.country) + "：" + w(e.summary || "诊断记录不完整"), 1))), 128))])) : m("", !0),
			s.value?.event_id ? (r(), z("p", Yn, "关联事件 " + w(s.value.event_id), 1)) : m("", !0),
			s.value?.reconcile_required || ["request_unknown", "attention_required"].includes(R(Y)(e.status)) ? (r(), z("p", Xn, " 原请求证据已保留 ")) : m("", !0),
			C("pre", null, w(JSON.stringify(b.value, null, 2)), 1)
		])) : m("", !0);
	}
}), Qn = {
	class: "tc-team-child-tasks",
	"aria-label": "Team 子任务执行列表"
}, $n = { class: "tc-team-child-tasks__heading" }, er = {
	key: 0,
	class: "tc-detail-muted"
}, tr = {
	key: 1,
	class: "tc-detail-muted"
}, nr = {
	key: 2,
	class: "tc-detail-muted"
}, rr = {
	key: 3,
	class: "tc-team-child-task-list"
}, ir = { class: "tc-team-child-task__main" }, ar = { class: "tc-team-child-task__id" }, or = { class: "tc-team-child-task__facts" }, sr = { key: 0 }, cr = [
	"disabled",
	"title",
	"aria-label",
	"onClick"
], lr = {
	key: 0,
	class: "tc-team-child-task__unavailable"
}, ur = /* @__PURE__ */ n({
	__name: "TeamChildTasks",
	props: {
		children: {},
		parentStatus: {}
	},
	emits: ["child"],
	setup(e, { emit: t }) {
		let n = e, i = t, o = k(() => n.children.map((e) => {
			let t = null;
			try {
				e.task_id != null && e.task_id !== "" && (t = Pe(e.task_id));
			} catch {}
			let n = null;
			try {
				n = Ie(e.run_id);
			} catch {}
			return {
				...e,
				task_id: t,
				run_id: n
			};
		})), s = k(() => Y(n.parentStatus).toLowerCase()), c = k(() => [
			"success",
			"partial_success",
			"failed",
			"stopped",
			"cancelled",
			"interrupted",
			"deactivated",
			"unsupported"
		].includes(s.value)), l = k(() => {
			let e = o.value.find((e) => [
				"waiting",
				"queued",
				"pending"
			].includes(Y(e.status).toLowerCase())), t = Y(e?.current_stage).toLowerCase();
			return e?.task_type === "team_member_roles" ? "等待成员角色调整" : e?.task_type === "team_member_leave" ? "等待成员退出" : e?.task_type === "team_invite" || t === "invite" ? "等待发送邀请" : e?.task_type === "team_accept" || [
				"member_auth",
				"accept",
				"member_verify",
				"persist"
			].includes(t) ? "等待成员核验" : "等待子任务";
		}), u = k(() => [
			"waiting",
			"queued",
			"pending",
			"running"
		].includes(s.value) && o.value.some((e) => [
			"waiting",
			"queued",
			"pending"
		].includes(Y(e.status).toLowerCase())) ? l.value : s.value === "running" || s.value === "queued" || s.value === "pending" ? "执行中" : Ae(s.value)), d = k(() => Ae(s.value));
		function f(e) {
			return Y(e.label).trim() || (e.task_type === "team_invite" ? "发送邀请" : e.task_type === "team_accept" ? "成员认证、接受邀请与保存" : H("task_type", e.task_type));
		}
		function p(e) {
			let t = Y(e.current_stage_label).trim();
			if (t) return t;
			let n = Y(e.current_stage).trim();
			return n ? H("stage", n) : "—";
		}
		function h(e) {
			if (e.duration_ms != null && Number.isFinite(Number(e.duration_ms))) return W(e.duration_ms);
			let t = Date.parse(Y(e.started_at)), n = Date.parse(Y(e.completed_at));
			return Number.isFinite(t) && Number.isFinite(n) && n >= t ? W(n - t) : "—";
		}
		function g(e) {
			let t = ge(e.error_info), n = Object.keys(t).length ? ze(t) : "", r = Y(e.error_message).trim();
			return n && n !== "原因未分类" ? [n, r].filter(Boolean).join(" · ") : r;
		}
		function _(e) {
			return e.available !== !1 && e.task_id != null && e.run_id != null;
		}
		function y(e) {
			return _(e) ? Ae(e.status) : "记录不可用";
		}
		function b(e) {
			e.available !== !1 && e.task_id != null && e.run_id != null && i("child", e.task_id, e.run_id);
		}
		return (e, t) => (r(), z("div", Qn, [C("div", $n, [C("strong", null, w(u.value), 1), C("small", null, "整体状态：" + w(d.value), 1)]), !o.value.length && !c.value ? (r(), z("p", er, "等待子任务创建")) : !o.value.length && s.value === "success" ? (r(), z("p", tr, "本次无独立子任务")) : o.value.length ? (r(), z("ul", rr, [(r(!0), z(v, null, a(o.value, (e, n) => (r(), z("li", {
			key: `${String(e.task_type || "child")}:${String(e.task_id ?? "missing-task")}:${String(e.run_id ?? "missing-run")}:${n}`,
			class: x(["tc-team-child-task", `tc-team-child-task--${_(e) ? R(Ne)(e.status) : "neutral"}`])
		}, [
			C("div", ir, [C("strong", null, w(f(e)), 1), C("span", ar, [B(w(e.task_id == null ? "任务编号缺失" : `任务 #${e.task_id}`), 1), e.run_id == null ? (r(), z(v, { key: 1 }, [B(" · 运行编号缺失")], 64)) : (r(), z(v, { key: 0 }, [B(" · 运行 #" + w(e.run_id), 1)], 64))])]),
			C("span", { class: x(["tc-team-child-task__status", `tc-team-child-task__status--${_(e) ? R(Ne)(e.status) : "neutral"}`]) }, w(y(e)), 3),
			C("dl", or, [
				C("div", null, [t[0] ||= C("dt", null, "当前阶段", -1), C("dd", null, w(p(e)), 1)]),
				C("div", null, [t[1] ||= C("dt", null, "耗时", -1), C("dd", null, w(h(e)), 1)]),
				g(e) ? (r(), z("div", sr, [t[2] ||= C("dt", null, "失败原因", -1), C("dd", null, w(g(e)), 1)])) : m("", !0)
			]),
			C("button", {
				type: "button",
				disabled: !_(e),
				title: _(e) ? "查看详情" : "子任务记录不可用",
				"aria-label": _(e) ? `查看${f(e)}详情` : "子任务记录不可用",
				onClick: (t) => b(e)
			}, " 查看详情 ", 8, cr),
			_(e) ? m("", !0) : (r(), z("small", lr, "子任务记录不可用"))
		], 2))), 128))])) : (r(), z("p", nr, "本次未创建独立子任务"))]));
	}
}), dr = {
	key: 0,
	class: "tc-progress",
	"aria-label": "执行进度"
}, fr = { class: "tc-progress-heading" }, pr = ["data-step-count"], mr = [
	"aria-pressed",
	"title",
	"onClick"
], hr = { class: "tc-step-meta" }, gr = { key: 0 }, _r = {
	key: 0,
	class: "tc-step-deps"
}, vr = ["aria-label", "onClick"], yr = {
	key: 1,
	class: "tc-detail-muted"
}, br = {
	key: 2,
	class: "tc-flow-relations"
}, xr = { class: "tc-flow-relations__count" }, Sr = { class: "tc-flow-relations__panel" }, Cr = { class: "tc-flow-relations__hint" }, wr = { class: "tc-flow-relations__grid" }, Tr = { class: "tc-flow-relation__head" }, Er = { class: "tc-flow-relation__status" }, Dr = {
	key: 2,
	class: "tc-child-tasks"
}, Or = ["onClick"], kr = { id: "tc-step-title" }, Ar = { class: "tc-step-dialog-body" }, jr = /* @__PURE__ */ n({
	__name: "TaskProgress",
	props: {
		progress: {},
		filter: {},
		active: { type: Boolean },
		context: {},
		taskType: {},
		execution: {}
	},
	emits: ["filter", "child"],
	setup(e, { emit: n }) {
		let i = e, o = n, s = k(() => i.taskType === "team_join" || ["team_member_roles", "team_member_leave"].includes(i.taskType || "") && i.progress?.outcome?.is_coordinator === !0), c = k(() => i.progress?.main_steps || []), u = k(() => pe(i.progress?.main_steps)), f = k(() => {
			let e = u.value.length;
			return e <= 1 ? 1 : e === 2 ? 2 : e === 3 ? 3 : e === 4 ? 4 : e === 5 ? 5 : e === 6 ? 3 : e <= 8 ? 4 : 5;
		}), p = M(null), h = k(() => c.value.find((e) => X(e) === p.value)), g = M(), _ = null, y = k(() => Me(i.progress?.outcome?.child_tasks).flatMap((e) => {
			try {
				return [{
					...e,
					task_id: Pe(e.task_id),
					run_id: Ie(e.run_id),
					task_type: e.task_type,
					status: e.status
				}];
			} catch {
				return [];
			}
		})), b = k(() => i.progress?.outcome?.child_tasks || []), T = k(() => b.value.some((e) => e.available === !0 && e.task_id != null && e.run_id != null)), D = k(() => {
			let e = ge(i.progress?.debug_pause);
			if (e.state === "paused") return `调试暂停 · 等待结束调试${e.paused_at ? ` · ${V(Y(e.paused_at))}` : ""}`;
			let t = i.progress?.current;
			if (!t) return "执行阶段";
			let n = t, r = c.value.find((e) => X(e) === Y(n.step_id)), a = r ? J(r) : "", o = Y(n.label || n.step_id), s = Y(n.state).toLowerCase();
			if (s === "success" || s === "skipped") {
				let e = Y(n.next_label);
				return e ? `当前：已完成${o} · 正在进入${e}` : `当前：已完成${o} · 正在进入下一阶段`;
			}
			let l = Y(n.child_label);
			if (a && l && a !== l) return `当前：${a} · ${l}`;
			let u = l && l !== o ? ` · ${l}` : "";
			return `当前：${o || "执行中"}${u}`;
		}), j = k(() => i.progress?.source === "legacy_derived" ? "历史记录还原" : i.progress?.source === "insufficient_evidence" ? "无细分阶段记录" : "按实际执行顺序与依赖排列");
		function ee(e) {
			return [
				J(e),
				De(e),
				...de(e),
				...we(e).filter((e) => e.label === "过程记录").map((e) => e.value),
				e.reason || e.message,
				"点击筛选事件和日志"
			].filter(Boolean).join(" · ");
		}
		function N(e) {
			return X(e) === i.filter || !!(i.filter && e.raw_stages?.includes(i.filter));
		}
		async function P(e) {
			_ = document.activeElement instanceof HTMLElement ? document.activeElement : null, p.value = X(e), await t(), g.value?.open || g.value?.showModal();
		}
		function F() {
			g.value?.close(), p.value = null, _?.isConnected && _.focus({ preventScroll: !0 }), _ = null;
		}
		function I(e) {
			let t = g.value?.querySelector(".tc-step-dialog-body");
			!t || e.ctrlKey || e.shiftKey || !e.deltaY || t.contains(e.target) || t.scrollHeight <= t.clientHeight || (e.preventDefault(), t.scrollTop += e.deltaY * (e.deltaMode === 1 ? 16 : e.deltaMode === 2 ? t.clientHeight : 1));
		}
		return d(() => [i.context, i.active], F), E(() => g.value?.close()), (t, n) => e.progress ? (r(), z("section", dr, [
			s.value ? (r(), S(ur, {
				key: 0,
				children: b.value,
				"parent-status": e.progress.outcome.status,
				onChild: n[0] ||= (e, t) => o("child", e, t)
			}, null, 8, ["children", "parent-status"])) : (r(), z(v, { key: 1 }, [
				C("div", fr, [C("strong", null, w(D.value), 1), C("small", null, w(j.value), 1)]),
				u.value.length ? (r(), z("ul", {
					key: 0,
					class: "tc-progress-track",
					"data-step-count": u.value.length,
					style: A({ "--tc-step-cols": String(f.value) }),
					"aria-label": "执行阶段，排列不代表固定顺序"
				}, [(r(!0), z(v, null, a(u.value, (e) => (r(), z("li", {
					key: R(X)(e),
					class: x([
						"tc-step",
						`tc-step--${R(ne)(e)}`,
						{ "tc-step--selected": N(e) }
					])
				}, [C("button", {
					type: "button",
					class: "tc-step-select",
					"aria-pressed": N(e),
					title: ee(e),
					onClick: (t) => o("filter", N(e) ? null : R(X)(e))
				}, [
					n[4] ||= C("span", {
						class: "tc-step-dot",
						"aria-hidden": "true"
					}, null, -1),
					C("strong", null, w(R(J)(e)), 1),
					C("span", hr, [
						B(w(R(De)(e)), 1),
						R(fe)(e) == null ? m("", !0) : (r(), z("small", gr, " · " + w(R(W)(R(fe)(e))), 1)),
						(r(!0), z(v, null, a(R(de)(e), (e) => (r(), z("small", { key: e }, " · " + w(e), 1))), 128))
					]),
					R(ve)(e, c.value).length ? (r(), z("span", _r, [(r(!0), z(v, null, a(R(ve)(e, c.value), (e) => (r(), z("em", {
						key: e,
						class: "tc-step-dep-chip"
					}, w(e), 1))), 128))])) : m("", !0)
				], 8, mr), C("button", {
					type: "button",
					class: "tc-step-inspect",
					"aria-label": `查看${R(J)(e)}的时间、阶段事件与子步骤`,
					title: "查看阶段关系与证据",
					"aria-haspopup": "dialog",
					onClick: (t) => P(e)
				}, [...n[5] ||= [C("svg", {
					viewBox: "0 0 16 16",
					width: "14",
					height: "14",
					"aria-hidden": "true"
				}, [C("circle", {
					cx: "8",
					cy: "8",
					r: "5.5",
					fill: "none",
					stroke: "currentColor"
				}), C("path", {
					d: "M8 7v4M8 4.5v1",
					stroke: "currentColor",
					"stroke-width": "1.5"
				})], -1)]], 8, vr)], 2))), 128))], 12, pr)) : (r(), z("p", yr, "此运行没有完整步骤快照，可继续查看事件、日志和诊断资源。")),
				c.value.length ? (r(), z("details", br, [C("summary", null, [n[6] ||= C("span", { class: "tc-flow-relations__title" }, "依赖与完整阶段记录", -1), C("span", xr, w(c.value.length) + " 个阶段", 1)]), C("div", Sr, [C("p", Cr, w(e.progress.structure?.parallelism === "explicit" ? "并行分组来自执行记录；依赖关系单独显示。" : "已记录的阶段按首次出现时间排列；未记录的并行关系不作推断。"), 1), C("div", wr, [(r(!0), z(v, null, a(c.value, (e) => (r(), z("div", {
					key: R(X)(e),
					class: "tc-flow-relation"
				}, [C("div", Tr, [C("strong", null, w(R(J)(e)), 1), C("span", Er, w(R(De)(e)), 1)]), l(Ee, {
					step: e,
					siblings: c.value
				}, null, 8, ["step", "siblings"])]))), 128))])])])) : m("", !0)
			], 64)),
			l(Zn, {
				failure: e.progress.failure,
				execution: {
					...e.execution,
					diagnostic: e.progress.diagnostic,
					diagnostic_state: e.progress.diagnostic_state,
					diagnostic_revision: e.progress.diagnostic_revision
				},
				status: e.progress.outcome.status,
				"suppress-inferred-failure": s.value && T.value,
				onChild: n[1] ||= (e, t) => o("child", e, t)
			}, null, 8, [
				"failure",
				"execution",
				"status",
				"suppress-inferred-failure"
			]),
			!s.value && y.value.length ? (r(), z("div", Dr, [n[7] ||= C("strong", null, "独立子任务", -1), (r(!0), z(v, null, a(y.value, (e) => (r(), z("button", {
				key: e.task_id,
				type: "button",
				onClick: (t) => o("child", e.task_id, e.run_id)
			}, w(R(H)("task_type", R(Y)(e.task_type))) + " #" + w(e.task_id) + " · " + w(R(Ae)(e.status)), 9, Or))), 128))])) : m("", !0),
			C("dialog", {
				ref_key: "inspector",
				ref: g,
				class: "tc-step-dialog",
				"aria-labelledby": "tc-step-title",
				onCancel: O(F, ["prevent"]),
				onClose: n[2] ||= (e) => p.value = null,
				onWheel: O(I, ["stop"]),
				onClick: n[3] ||= (e) => {
					e.target === g.value && F();
				}
			}, [C("header", null, [C("h3", kr, w(h.value ? R(J)(h.value) : "步骤详情"), 1), C("button", {
				type: "button",
				autofocus: "",
				onClick: F
			}, "关闭")]), C("div", Ar, [h.value ? (r(), S(Ce, {
				key: 0,
				step: h.value,
				siblings: c.value
			}, null, 8, ["step", "siblings"])) : m("", !0)])], 544)
		])) : m("", !0);
	}
}), Mr = {
	key: 0,
	class: "tc-detail-error",
	role: "alert"
}, Nr = { key: 0 }, Pr = ["disabled"], Fr = {
	key: 1,
	class: "tc-detail-empty",
	role: "status"
}, Ir = {
	key: 0,
	class: "tc-detail-notice"
}, Lr = {
	key: 1,
	class: "tc-detail-notice"
}, Rr = {
	key: 3,
	class: "tc-detail-error",
	role: "status"
}, zr = { class: "tc-detail-footer" }, Br = {
	key: 1,
	role: "status"
}, Vr = /* @__PURE__ */ n({
	__name: "TaskDetail",
	emits: ["close", "refresh"],
	setup(e, { expose: n, emit: i }) {
		let a = i, s = Ct(void 0, () => a("refresh")), { opened: c, taskId: u, runId: f, task: p, runs: h, selectedRun: g, progress: _, events: y, logs: x, tab: T, stepFilter: D, error: A, progressError: j, eventsError: ee, logsError: N, loading: P, eventsLoading: F, logsLoading: I, eventsMode: L, logsMode: te, eventsEarlier: H, eventsMore: ne, logsEarlier: re, logsMore: ie, logsAvailable: U, logStartCursor: ae, logSize: W, logUnavailableReason: oe, logSearch: G } = s, K = M(), se = Intl.DateTimeFormat().resolvedOptions().timeZone, ce = k(() => _.value?.main_steps || []), q = k(() => f.value ? g.value : p.value), J = k(() => p.value?.email_snapshot || p.value?.email || (p.value?.account_id ? `账号 #${p.value.account_id}` : p.value?.target_id || "执行记录与诊断")), Y = k(() => (p.value?.resources || []).filter((e) => !f.value || Fe(e.run_id, f.value))), le = k(() => ge(g.value?.debug_pause || _.value?.debug_pause)), ue = null, { scroller: de, newItems: fe, cancelWindow: pe, resetNewItems: me, scrollToTop: he, scrollLatest: _e, loadWindow: ve, scrollFromHeader: be } = wt({
			dialog: K,
			tab: T,
			taskId: u,
			runId: f,
			stepFilter: D,
			logSearch: G,
			events: y,
			logs: x,
			loadEvents: s.loadEvents,
			loadLogs: s.loadLogs
		});
		function xe() {
			c.value && (pe(), s.close(), ue?.isConnected && ue.focus({ preventScroll: !0 }), ue = null, a("close"));
		}
		function Se() {
			K.value?.close(), xe();
		}
		async function Ce(e, n, r) {
			Re().catch(() => {}), c.value || (ue = document.activeElement instanceof HTMLElement ? document.activeElement : null), me(), s.setVisible(!document.hidden);
			let i = s.open(e, n, r);
			return await t(), !K.value?.open && c.value && K.value?.showModal(), i;
		}
		function we(e) {
			e || pe(), s.setVisible(e);
		}
		function Te(e) {
			me(), s.selectRun(e.target.value);
		}
		async function Ee(e) {
			me(), await s.selectTab(e), await t(), he();
		}
		let De = Le(() => !0);
		return d(De, (e) => we(e), { flush: "sync" }), o(() => {
			we(De.value);
		}), E(() => {
			pe(), K.value?.close();
		}), n({
			open: Ce,
			close: Se,
			setVisible: we
		}), (e, t) => (r(), S(b, { to: "body" }, [C("dialog", {
			ref_key: "dialog",
			ref: K,
			class: "tc-detail-dialog",
			"aria-labelledby": "tc-detail-title",
			onCancel: O(Se, ["prevent"]),
			onClose: xe,
			onWheel: t[7] ||= (...e) => R(be) && R(be)(...e)
		}, [
			l(It, {
				"task-id": R(u),
				task: R(p),
				target: J.value,
				"run-summary": q.value,
				"run-id": R(f),
				runs: R(h),
				"selected-run": R(g),
				loading: R(P),
				onRefresh: R(s).refresh,
				onClose: Se,
				onSelectRun: Te
			}, null, 8, [
				"task-id",
				"task",
				"target",
				"run-summary",
				"run-id",
				"runs",
				"selected-run",
				"loading",
				"onRefresh"
			]),
			R(A) ? (r(), z("div", Mr, [
				B(" 读取任务失败：" + w(R(A)), 1),
				R(p) ? (r(), z("span", Nr, "。保留上次已读取的记录。")) : m("", !0),
				C("button", {
					type: "button",
					disabled: R(P),
					onClick: t[0] ||= (...e) => R(s).refresh && R(s).refresh(...e)
				}, "重试", 8, Pr)
			])) : m("", !0),
			R(P) && !R(p) ? (r(), z("div", Fr, "正在读取任务详情…")) : m("", !0),
			R(p) ? (r(), z(v, { key: 2 }, [
				q.value?.status === "queued" ? (r(), z("p", Ir, w(R(ye)(q.value)), 1)) : m("", !0),
				le.value.state === "paused" ? (r(), z("p", Lr, [t[8] ||= B(" 调试暂停，等待结束调试。", -1), le.value.hold_until ? (r(), z(v, { key: 0 }, [B("保留至 " + w(R(V)(le.value.hold_until)) + "。", 1)], 64)) : m("", !0)])) : m("", !0),
				R(_) ? m("", !0) : (r(), S(Zn, {
					key: 2,
					execution: q.value,
					status: q.value?.status,
					onChild: Ce
				}, null, 8, ["execution", "status"])),
				l(jr, {
					progress: R(_),
					"task-type": R(p)?.task_type,
					execution: q.value,
					filter: R(D),
					active: R(c),
					context: `${R(u)}:${R(f)}`,
					onFilter: t[1] ||= (e) => D.value = e,
					onChild: Ce
				}, null, 8, [
					"progress",
					"task-type",
					"execution",
					"filter",
					"active",
					"context"
				]),
				R(j) ? (r(), z("p", Rr, [B(" 进度读取失败：" + w(R(j)), 1), R(_) ? (r(), z(v, { key: 0 }, [B("；保留上次快照")], 64)) : m("", !0)])) : m("", !0),
				l(Ht, {
					tab: R(T),
					steps: ce.value,
					"step-filter": R(D),
					"events-mode": R(L),
					"logs-mode": R(te),
					"events-loading": R(F),
					"logs-loading": R(I),
					"run-id": R(f),
					onSelectTab: Ee,
					onClearFilter: t[2] ||= (e) => D.value = null,
					onLoadWindow: R(ve)
				}, null, 8, [
					"tab",
					"steps",
					"step-filter",
					"events-mode",
					"logs-mode",
					"events-loading",
					"logs-loading",
					"run-id",
					"onLoadWindow"
				]),
				C("div", {
					ref_key: "scroller",
					ref: de,
					class: "tc-detail-content"
				}, [
					l(nn, {
						active: R(T) === "events",
						events: R(y),
						steps: ce.value,
						"step-filter": R(D),
						"events-error": R(ee),
						"events-loading": R(F),
						"events-earlier": R(H),
						"events-more": R(ne),
						onRetry: t[3] ||= (e) => R(s).loadEvents(),
						onLoadNext: t[4] ||= (e) => R(ve)("next")
					}, null, 8, [
						"active",
						"events",
						"steps",
						"step-filter",
						"events-error",
						"events-loading",
						"events-earlier",
						"events-more"
					]),
					l(Mn, {
						active: R(T) === "logs",
						"task-id": R(u),
						"run-id": R(f),
						logs: R(x),
						"logs-error": R(N),
						"logs-loading": R(I),
						"logs-earlier": R(re),
						"logs-more": R(ie),
						"logs-available": R(U),
						"log-start-cursor": R(ae),
						"log-size": R(W),
						"log-unavailable-reason": R(oe),
						"log-search": R(G),
						"step-filter": R(D),
						onRetry: t[5] ||= (e) => R(s).loadLogs(),
						onSearch: R(s).searchLogs,
						onLoadWindow: R(ve)
					}, null, 8, [
						"active",
						"task-id",
						"run-id",
						"logs",
						"logs-error",
						"logs-loading",
						"logs-earlier",
						"logs-more",
						"logs-available",
						"log-start-cursor",
						"log-size",
						"log-unavailable-reason",
						"log-search",
						"step-filter",
						"onSearch",
						"onLoadWindow"
					]),
					l(Hn, {
						active: R(T) === "artifacts",
						"selected-run": R(g),
						"run-summary": q.value,
						resources: Y.value
					}, null, 8, [
						"active",
						"selected-run",
						"run-summary",
						"resources"
					])
				], 512),
				C("footer", zr, [C("small", null, "时间按浏览器时区显示 · " + w(R(se)), 1), R(fe) && R(T) !== "artifacts" ? (r(), z("button", {
					key: 0,
					type: "button",
					onClick: t[6] ||= (...e) => R(_e) && R(_e)(...e)
				}, " 有 " + w(R(fe)) + " 条新记录，回到底部", 1)) : R(P) || R(F) || R(I) ? (r(), z("small", Br, "正在同步记录…")) : m("", !0)])
			], 64)) : m("", !0)
		], 544)]));
	}
});
// node_modules/reka-ui/dist/shared/useGraceArea.js
function Hr(e, t) {
	let n = ft(!1, 300);
	Qe(() => {
		n.value = !1;
	});
	let r = M(null), i = Ze();
	function a() {
		r.value = null, n.value = !1;
	}
	function o(e, t) {
		if (!t) return;
		let i = e.currentTarget, a = {
			x: e.clientX,
			y: e.clientY
		}, o = Wr(a, Ur(a, i.getBoundingClientRect()), 1), s = Gr(t.getBoundingClientRect()), c = qr([...o, ...s]);
		r.value = c, n.value = !0;
	}
	return p((n) => {
		if (e.value && t.value) {
			let r = e.value, i = t.value, a = (e) => o(e, i), s = (e) => o(e, r);
			r.addEventListener("pointerleave", a), i.addEventListener("pointerleave", s), n(() => {
				r.removeEventListener("pointerleave", a), i.removeEventListener("pointerleave", s);
			});
		}
	}), p((n) => {
		if (r.value) {
			let o = (n) => {
				if (!r.value || !(n.target instanceof Element)) return;
				let o = n.target, s = {
					x: n.clientX,
					y: n.clientY
				}, c = e.value?.contains(o) || t.value?.contains(o), l = !Kr(s, r.value), u = !!o.closest("[data-grace-area-trigger]");
				c ? a() : (l || u) && (a(), i.trigger());
			}, s = e.value?.ownerDocument;
			s?.addEventListener("pointermove", o), n(() => s?.removeEventListener("pointermove", o));
		}
	}), {
		isPointerInTransit: n,
		onPointerExit: i.on
	};
}
function Ur(e, t) {
	let n = Math.abs(t.top - e.y), r = Math.abs(t.bottom - e.y), i = Math.abs(t.right - e.x), a = Math.abs(t.left - e.x);
	switch (Math.min(n, r, i, a)) {
		case a: return "left";
		case i: return "right";
		case n: return "top";
		case r: return "bottom";
		default: throw Error("unreachable");
	}
}
function Wr(e, t, n = 5) {
	let r = [];
	switch (t) {
		case "top":
			r.push({
				x: e.x - n,
				y: e.y + n
			}, {
				x: e.x + n,
				y: e.y + n
			});
			break;
		case "bottom":
			r.push({
				x: e.x - n,
				y: e.y - n
			}, {
				x: e.x + n,
				y: e.y - n
			});
			break;
		case "left":
			r.push({
				x: e.x + n,
				y: e.y - n
			}, {
				x: e.x + n,
				y: e.y + n
			});
			break;
		case "right": r.push({
			x: e.x - n,
			y: e.y - n
		}, {
			x: e.x - n,
			y: e.y + n
		});
	}
	return r;
}
function Gr(e) {
	let { top: t, right: n, bottom: r, left: i } = e;
	return [
		{
			x: i,
			y: t
		},
		{
			x: n,
			y: t
		},
		{
			x: n,
			y: r
		},
		{
			x: i,
			y: r
		}
	];
}
function Kr(e, t) {
	let { x: n, y: r } = e, i = !1;
	for (let e = 0, a = t.length - 1; e < t.length; a = e++) {
		let o = t[e].x, s = t[e].y, c = t[a].x, l = t[a].y;
		s > r != l > r && n < (c - o) * (r - s) / (l - s) + o && (i = !i);
	}
	return i;
}
function qr(e) {
	let t = e.slice();
	return t.sort((e, t) => e.x < t.x ? -1 : e.x > t.x ? 1 : e.y < t.y ? -1 : +(e.y > t.y)), Jr(t);
}
function Jr(e) {
	if (e.length <= 1) return e.slice();
	let t = [];
	for (let n = 0; n < e.length; n++) {
		let r = e[n];
		for (; t.length >= 2;) {
			let e = t.at(-1), n = t[t.length - 2];
			if ((e.x - n.x) * (r.y - n.y) >= (e.y - n.y) * (r.x - n.x)) t.pop();
			else break;
		}
		t.push(r);
	}
	t.pop();
	let n = [];
	for (let t = e.length - 1; t >= 0; t--) {
		let r = e[t];
		for (; n.length >= 2;) {
			let e = n.at(-1), t = n[n.length - 2];
			if ((e.x - t.x) * (r.y - t.y) >= (e.y - t.y) * (r.x - t.x)) n.pop();
			else break;
		}
		n.push(r);
	}
	return n.pop(), t.length === 1 && n.length === 1 && t[0].x === n[0].x && t[0].y === n[0].y ? t : t.concat(n);
}
// node_modules/reka-ui/dist/HoverCard/HoverCardRoot.js
var [Yr, Xr] = /*#__PURE__*/ $e("HoverCardRoot"), Zr = /* @__PURE__ */ n({
	__name: "HoverCardRoot",
	props: {
		defaultOpen: {
			type: Boolean,
			required: !1,
			default: !1
		},
		open: {
			type: Boolean,
			required: !1,
			default: void 0
		},
		openDelay: {
			type: Number,
			required: !1,
			default: 700
		},
		closeDelay: {
			type: Number,
			required: !1,
			default: 300
		},
		enableTouch: {
			type: Boolean,
			required: !1,
			default: !1
		}
	},
	emits: ["update:open"],
	setup(e, { emit: t }) {
		let n = e, a = t, { openDelay: o, closeDelay: s, enableTouch: l } = I(n);
		dt();
		let u = et(n, "open", a, {
			defaultValue: n.defaultOpen,
			passive: n.open === void 0
		}), d = M(0), f = M(0), p = M(!1), m = M(!1), h = M(!1), g = M();
		function _() {
			clearTimeout(f.value), d.value = window.setTimeout(() => u.value = !0, o.value);
		}
		function v() {
			clearTimeout(d.value), !p.value && !m.value && (f.value = window.setTimeout(() => u.value = !1, s.value));
		}
		function y() {
			clearTimeout(d.value), u.value = !1;
		}
		return Xr({
			open: u,
			onOpenChange(e) {
				u.value = e;
			},
			onOpen: _,
			onClose: v,
			onDismiss: y,
			hasSelectionRef: p,
			isPointerDownOnContentRef: m,
			isPointerInTransitRef: h,
			triggerElement: g,
			enableTouch: l
		}), (e, t) => (r(), S(R(rt), null, {
			default: i(() => [c(e.$slots, "default", { open: R(u) })]),
			_: 3
		}));
	}
});
// node_modules/reka-ui/dist/HoverCard/utils.js
function Qr(e) {
	return (t) => t.pointerType === "touch" ? void 0 : e();
}
function $r(e) {
	let t = [], n = document.createTreeWalker(e, NodeFilter.SHOW_ELEMENT, { acceptNode: (e) => e.tabIndex >= 0 ? NodeFilter.FILTER_ACCEPT : NodeFilter.FILTER_SKIP });
	for (; n.nextNode();) t.push(n.currentNode);
	return t;
}
// node_modules/reka-ui/dist/HoverCard/HoverCardContentImpl.js
var ei = /* @__PURE__ */ n({
	__name: "HoverCardContentImpl",
	props: {
		memoDependencies: {
			type: Array,
			required: !1
		},
		side: {
			type: null,
			required: !1
		},
		sideOffset: {
			type: Number,
			required: !1
		},
		sideFlip: {
			type: Boolean,
			required: !1
		},
		align: {
			type: null,
			required: !1
		},
		alignOffset: {
			type: Number,
			required: !1
		},
		alignFlip: {
			type: Boolean,
			required: !1
		},
		avoidCollisions: {
			type: Boolean,
			required: !1
		},
		collisionBoundary: {
			type: null,
			required: !1
		},
		collisionPadding: {
			type: [Number, Object],
			required: !1
		},
		arrowPadding: {
			type: Number,
			required: !1
		},
		hideShiftedArrow: {
			type: Boolean,
			required: !1
		},
		sticky: {
			type: String,
			required: !1
		},
		hideWhenDetached: {
			type: Boolean,
			required: !1
		},
		positionStrategy: {
			type: String,
			required: !1
		},
		updatePositionStrategy: {
			type: String,
			required: !1
		},
		disableUpdateOnLayoutShift: {
			type: Boolean,
			required: !1
		},
		prioritizePosition: {
			type: Boolean,
			required: !1
		},
		reference: {
			type: null,
			required: !1
		},
		dir: {
			type: String,
			required: !1
		},
		asChild: {
			type: Boolean,
			required: !1
		},
		as: {
			type: null,
			required: !1
		}
	},
	emits: [
		"escapeKeyDown",
		"pointerDownOutside",
		"focusOutside",
		"interactOutside"
	],
	setup(e, { emit: n }) {
		let a = e, u = n, d = nt(a), { forwardRef: f, currentElement: m } = dt(), h = Yr(), { isPointerInTransit: g, onPointerExit: _ } = Hr(h.triggerElement, m);
		tt(h.isPointerInTransitRef, g, { direction: "rtl" }), _(() => {
			h.onClose();
		});
		let v = M(!1), y;
		p((e) => {
			if (v.value) {
				let t = document.body;
				y = t.style.userSelect || t.style.webkitUserSelect, t.style.userSelect = "none", t.style.webkitUserSelect = "none", e(() => {
					t.style.userSelect = y, t.style.webkitUserSelect = y;
				});
			}
		});
		function b() {
			v.value = !1, h.isPointerDownOnContentRef.value = !1, t(() => {
				document.getSelection()?.toString() !== "" && (h.hasSelectionRef.value = !0);
			});
		}
		return o(() => {
			m.value && (document.addEventListener("pointerup", b), $r(m.value).forEach((e) => e.setAttribute("tabindex", "-1"))), pt(window, "scroll", (e) => {
				e.target?.contains(h.triggerElement.value) && h.onDismiss();
			}, { capture: !0 });
		}), s(() => {
			document.removeEventListener("pointerup", b), h.hasSelectionRef.value = !1, h.isPointerDownOnContentRef.value = !1;
		}), (e, t) => (r(), S(R(it), {
			"as-child": "",
			"disable-outside-pointer-events": !1,
			onEscapeKeyDown: t[1] ||= (e) => u("escapeKeyDown", e),
			onPointerDownOutside: t[2] ||= (e) => u("pointerDownOutside", e),
			onFocusOutside: t[3] ||= O((e) => u("focusOutside", e), ["prevent"]),
			onDismiss: R(h).onDismiss
		}, {
			default: i(() => [l(R(ct), D({
				...R(d),
				...e.$attrs
			}, {
				ref: R(f),
				"data-state": R(h).open.value ? "open" : "closed",
				style: {
					userSelect: v.value ? "text" : void 0,
					WebkitUserSelect: v.value ? "text" : void 0,
					"--reka-hover-card-content-transform-origin": "var(--reka-popper-transform-origin)",
					"--reka-hover-card-content-available-width": "var(--reka-popper-available-width)",
					"--reka-hover-card-content-available-height": "var(--reka-popper-available-height)",
					"--reka-hover-card-trigger-width": "var(--reka-popper-anchor-width)",
					"--reka-hover-card-trigger-height": "var(--reka-popper-anchor-height)"
				},
				onPointerdown: t[0] ||= (e) => {
					e.currentTarget.contains(e.target) && (v.value = !0), R(h).hasSelectionRef.value = !1, R(h).isPointerDownOnContentRef.value = !0;
				}
			}), {
				default: i(() => [c(e.$slots, "default")]),
				_: 3
			}, 16, ["data-state", "style"])]),
			_: 3
		}, 8, ["onDismiss"]));
	}
}), ti = /* @__PURE__ */ n({
	__name: "HoverCardContent",
	props: {
		forceMount: {
			type: Boolean,
			required: !1
		},
		memoDependencies: {
			type: Array,
			required: !1
		},
		side: {
			type: null,
			required: !1
		},
		sideOffset: {
			type: Number,
			required: !1
		},
		sideFlip: {
			type: Boolean,
			required: !1
		},
		align: {
			type: null,
			required: !1
		},
		alignOffset: {
			type: Number,
			required: !1
		},
		alignFlip: {
			type: Boolean,
			required: !1
		},
		avoidCollisions: {
			type: Boolean,
			required: !1
		},
		collisionBoundary: {
			type: null,
			required: !1
		},
		collisionPadding: {
			type: [Number, Object],
			required: !1
		},
		arrowPadding: {
			type: Number,
			required: !1
		},
		hideShiftedArrow: {
			type: Boolean,
			required: !1
		},
		sticky: {
			type: String,
			required: !1
		},
		hideWhenDetached: {
			type: Boolean,
			required: !1
		},
		positionStrategy: {
			type: String,
			required: !1
		},
		updatePositionStrategy: {
			type: String,
			required: !1
		},
		disableUpdateOnLayoutShift: {
			type: Boolean,
			required: !1
		},
		prioritizePosition: {
			type: Boolean,
			required: !1
		},
		reference: {
			type: null,
			required: !1
		},
		dir: {
			type: String,
			required: !1
		},
		asChild: {
			type: Boolean,
			required: !1
		},
		as: {
			type: null,
			required: !1
		}
	},
	emits: [
		"escapeKeyDown",
		"pointerDownOutside",
		"focusOutside",
		"interactOutside"
	],
	setup(e, { emit: t }) {
		let n = ot(e, t), { forwardRef: a } = dt(), o = Yr();
		return (t, s) => (r(), S(R(lt), { present: e.forceMount || R(o).open.value }, {
			default: i(() => [l(ei, D(R(n), {
				ref: R(a),
				onPointerenter: s[0] ||= (e) => R(Qr)(R(o).onOpen)(e)
			}), {
				default: i(() => [c(t.$slots, "default")]),
				_: 3
			}, 16)]),
			_: 3
		}, 8, ["present"]));
	}
}), ni = /* @__PURE__ */ n({
	__name: "HoverCardPortal",
	props: {
		to: {
			type: null,
			required: !1
		},
		disabled: {
			type: Boolean,
			required: !1
		},
		defer: {
			type: Boolean,
			required: !1
		},
		forceMount: {
			type: Boolean,
			required: !1
		}
	},
	setup(e) {
		let t = e;
		return (e, n) => (r(), S(R(st), N(u(t)), {
			default: i(() => [c(e.$slots, "default")]),
			_: 3
		}, 16));
	}
}), ri = /* @__PURE__ */ n({
	__name: "HoverCardTrigger",
	props: {
		reference: {
			type: null,
			required: !1
		},
		asChild: {
			type: Boolean,
			required: !1
		},
		as: {
			type: null,
			required: !1,
			default: "a"
		}
	},
	setup(e) {
		let { forwardRef: t, currentElement: n } = dt(), a = Yr();
		a.triggerElement = n;
		function o() {
			setTimeout(() => {
				!a.isPointerInTransitRef.value && !a.open.value && a.onClose();
			}, 0);
		}
		function s(e) {
			a.enableTouch.value && e.pointerType === "touch" && (a.open.value ? a.onDismiss() : a.onOpenChange(!0));
		}
		return (n, u) => (r(), S(R(ut), {
			"as-child": "",
			reference: e.reference
		}, {
			default: i(() => [l(R(at), {
				ref: R(t),
				"as-child": e.asChild,
				as: e.as,
				"data-state": R(a).open.value ? "open" : "closed",
				"data-grace-area-trigger": "",
				onPointerenter: u[0] ||= (e) => R(Qr)(R(a).onOpen)(e),
				onPointerleave: u[1] ||= (e) => R(Qr)(o)(e),
				onPointerup: s,
				onFocus: u[2] ||= (e) => R(a).onOpen(),
				onBlur: u[3] ||= (e) => R(a).onClose()
			}, {
				default: i(() => [c(n.$slots, "default")]),
				_: 3
			}, 8, [
				"as-child",
				"as",
				"data-state"
			])]),
			_: 3
		}, 8, ["reference"]));
	}
}), ii = [
	{
		key: "registration",
		label: "注册与补全",
		types: [
			"registration",
			"registration_resume",
			"account_completion",
			"account_setup_retry"
		]
	},
	{
		key: "security",
		label: "账号安全",
		types: [
			"password_setup",
			"password_change",
			"password_reset_required",
			"twofa_setup",
			"twofa_change",
			"twofa_retry",
			"email_change"
		]
	},
	{
		key: "inspection",
		label: "账号检测",
		types: ["live_check", "token_refresh"]
	},
	{
		key: "commerce",
		label: "套餐与店铺",
		types: ["plan_check", "sales_sync"]
	},
	{
		key: "platform",
		label: "Codex 与平台同步",
		types: [
			"codex_retry",
			"codex_token_refresh",
			"sub2api_sync",
			"sub2api_manual_upload",
			"sub2api_scan",
			"c2a_session_reimport",
			"c2a_scan"
		]
	},
	{
		key: "team",
		label: "Team 管理",
		types: Object.keys(ae)
	},
	{
		key: "system",
		label: "批量与系统",
		types: [
			"bulk_mutation",
			"task_terminate_bulk",
			"bulk_terminate",
			"sentinel_maintenance_check"
		]
	}
];
function ai(e, t) {
	let n = H("task_type", e);
	return n === e && t ? t : n;
}
function oi(e, t = [], n = "") {
	let r = new Map(e.map((e) => [e.value, e])), i = /* @__PURE__ */ new Set([
		...Object.keys(le.task_type),
		...Object.keys(ae),
		...r.keys(),
		...t
	]);
	i.delete("");
	let a = n.trim().toLowerCase(), o = new Set(ii.flatMap((e) => e.types)), s = {
		key: "other",
		label: "其他类型",
		types: [...i].filter((e) => !o.has(e))
	};
	return [...ii, s].map(({ key: e, label: t, types: n }) => ({
		key: e,
		label: t,
		options: n.filter((e) => i.has(e)).map((e) => {
			let t = r.get(e);
			return {
				value: e,
				label: ai(e, t?.label),
				count: t?.count
			};
		}).filter((e) => `${t} ${e.label} ${e.value}`.toLowerCase().includes(a))
	})).filter((e) => e.options.length);
}
// src/features/tasks/filterDefinitions.ts
var Z = [
	{
		key: "task_id",
		label: "ID",
		fields: ["task_id"],
		kind: "search",
		placeholder: "任务 ID"
	},
	{
		key: "type",
		label: "类型",
		fields: ["type"],
		kind: "select",
		group: "task_type"
	},
	{
		key: "target",
		label: "目标",
		fields: ["target"],
		kind: "search",
		placeholder: "账号、邮箱或注册尝试"
	},
	{
		key: "status",
		label: "执行状态",
		fields: ["status"],
		kind: "select",
		group: "status"
	},
	{
		key: "target_status",
		label: "目标状态",
		fields: ["target_status"],
		kind: "select",
		group: "target_status"
	},
	{
		key: "batch",
		label: "批次 / 触发",
		fields: ["batch"],
		kind: "search",
		placeholder: "批次或触发方式"
	},
	{
		key: "run_count",
		label: "运行次数",
		fields: ["run_count"],
		kind: "select",
		group: "run_count"
	},
	{
		key: "stage",
		label: "当前步骤",
		fields: ["stage"],
		kind: "select",
		group: "stage"
	},
	{
		key: "created",
		label: "创建 / 完成",
		fields: ["created_from", "created_to"],
		kind: "date-range"
	},
	{
		key: "result",
		label: "结果 / 错误",
		fields: ["result"],
		kind: "search",
		placeholder: "结果或错误关键词"
	}
];
function si(e, t) {
	return e.fields.some((e) => !!t[e]);
}
function ci(e, t, n) {
	if (e.kind === "date-range") {
		let e = t.created_from, n = t.created_to;
		return e && n ? `创建日期 ${e} 至 ${n}` : e ? `创建日期自 ${e}` : n ? `创建日期截至 ${n}` : "";
	}
	let r = t[e.fields[0]];
	if (!r || e.kind !== "select") return r;
	let i = e.group || "", a = n[i] || [];
	return e.key === "type" ? li(r).map((e) => ai(e, a.find((t) => t.value === e)?.label)).join("、") : a.find((e) => e.value === r)?.label || r.split(",").map((e) => {
		let t = e.trim();
		return a.find((e) => e.value === t)?.label || H(i, t);
	}).join("、");
}
function li(e) {
	return [...new Set(e.split(",").map((e) => e.trim()).filter(Boolean))];
}
function ui(e, t) {
	let n = { ...t };
	for (let t of e.fields) n[t] = "";
	return n;
}
// src/features/tasks/TaskTypeFilter.vue?vue&type=script&setup=true&lang.ts
var di = {
	key: 0,
	class: "tc-type-categories",
	role: "group",
	"aria-label": "任务分类"
}, fi = ["aria-pressed", "onClick"], pi = ["aria-label"], mi = { class: "tc-type-results" }, hi = {
	key: 0,
	role: "status"
}, gi = ["aria-label"], _i = { class: "tc-type-heading" }, vi = ["onClick"], yi = { class: "tc-type-options" }, bi = ["title"], xi = ["value"], Si = { class: "tc-filter-option-label" }, Ci = {
	key: 0,
	class: "tc-filter-option-count"
}, wi = { class: "tc-filter-footer" }, Ti = { role: "status" }, Ei = ["disabled"], Di = /*#__PURE__*/ L(/* @__PURE__ */ n({
	__name: "TaskTypeFilter",
	props: {
		value: {},
		facets: {}
	},
	emits: ["apply"],
	setup(e, { emit: t }) {
		let n = e, i = t, o = k(() => li(n.value)), s = M([]), c = M(""), l = k(() => !c.value.trim()), u = k(() => oi(n.facets, [...o.value, ...s.value], c.value)), f = M(""), p = k(() => u.value.find((e) => e.key === f.value) || u.value[0]), h = k(() => l.value && p.value ? [p.value] : u.value);
		d(o, (e) => {
			s.value = [...e], f.value = oi(n.facets, e).find((t) => t.options.some((t) => t.value === e[0]))?.key || "";
		}, { immediate: !0 });
		function g(e) {
			return e.filter((e) => s.value.includes(e.value)).length;
		}
		function _(e) {
			let t = e.map((e) => e.value);
			s.value = g(e) === e.length ? s.value.filter((e) => !t.includes(e)) : [.../* @__PURE__ */ new Set([...s.value, ...t])];
		}
		return (e, t) => (r(), z("form", {
			class: "tc-type-filter",
			onSubmit: t[3] ||= O((e) => i("apply", s.value.join(",")), ["prevent"])
		}, [
			P(C("input", {
				"onUpdate:modelValue": t[0] ||= (e) => c.value = e,
				"aria-label": "搜索任务类型",
				placeholder: "搜索类型名称或代码",
				type: "search",
				autocomplete: "off"
			}, null, 512), [[ee, c.value]]),
			C("div", { class: x(["tc-type-body", { "is-searching": !l.value }]) }, [l.value ? (r(), z("div", di, [(r(!0), z(v, null, a(u.value, (e) => (r(), z("button", {
				key: e.key,
				type: "button",
				"aria-pressed": e.key === p.value?.key,
				onClick: (t) => f.value = e.key
			}, [B(w(e.label) + " ", 1), g(e.options) ? (r(), z("span", {
				key: 0,
				"aria-label": `已选 ${g(e.options)} 项`
			}, w(g(e.options)), 9, pi)) : m("", !0)], 8, fi))), 128))])) : m("", !0), C("div", mi, [h.value.length ? m("", !0) : (r(), z("p", hi, "没有匹配的任务类型")), (r(!0), z(v, null, a(h.value, (e) => (r(), z("section", {
				key: e.key,
				"aria-label": e.label
			}, [C("div", _i, [C("h3", null, w(e.label), 1), l.value ? (r(), z("button", {
				key: 0,
				class: "ui-link",
				type: "button",
				onClick: (t) => _(e.options)
			}, w(g(e.options) === e.options.length ? "取消全选本组" : "全选本组"), 9, vi)) : m("", !0)]), C("div", yi, [(r(!0), z(v, null, a(e.options, (e) => (r(), z("label", {
				key: e.value,
				class: "tc-filter-option",
				title: e.value
			}, [
				P(C("input", {
					"onUpdate:modelValue": t[1] ||= (e) => s.value = e,
					type: "checkbox",
					value: e.value
				}, null, 8, xi), [[T, s.value]]),
				C("span", Si, w(e.label), 1),
				e.count == null ? m("", !0) : (r(), z("span", Ci, w(e.count), 1))
			], 8, bi))), 128))])], 8, gi))), 128))])], 2),
			C("div", wi, [
				C("span", Ti, w(s.value.length ? `已选 ${s.value.length} 种类型` : "全部类型"), 1),
				C("button", {
					type: "button",
					disabled: !s.value.length,
					onClick: t[2] ||= (e) => s.value = []
				}, "清空选择", 8, Ei),
				t[4] ||= C("button", { type: "submit" }, "应用筛选", -1)
			])
		], 32));
	}
}), [["__scopeId", "data-v-6d7fea60"]]), Oi = {
	key: 0,
	class: "tc-filter-field"
}, ki = ["for"], Ai = [
	"id",
	"value",
	"inputmode",
	"placeholder"
], ji = ["aria-label"], Mi = ["aria-label"], Ni = {
	key: 1,
	class: "tc-filter-hint"
}, Pi = {
	key: 2,
	class: "tc-filter-date-range"
}, Fi = { class: "tc-filter-field" }, Ii = ["for"], Li = ["id", "value"], Ri = { class: "tc-filter-field" }, zi = ["for"], Bi = ["id", "value"], Vi = { class: "tc-filter-footer" }, Hi = ["disabled"], Ui = /* @__PURE__ */ n({
	__name: "TaskFilterFields",
	props: {
		column: {},
		modelValue: {},
		facets: {}
	},
	emits: ["update:modelValue", "done"],
	setup(e, { emit: t }) {
		let n = e, i = t, o = f(), s = M(""), c = k(() => n.column.fields[0]), l = k(() => n.modelValue[c.value]);
		d(() => n.column.key, () => {
			s.value = "";
		});
		let u = {
			task_type: "全部类型",
			status: "全部状态",
			target_status: "全部目标状态",
			run_count: "全部次数",
			stage: "全部步骤"
		}, p = {
			stopping: "请求停止",
			cancelling: "请求取消"
		}, h = k(() => {
			let e = n.column.group || "", t = n.facets[e] || [], r = new Map(t.map((e) => [e.value, e])), i = /* @__PURE__ */ new Set([
				...Object.keys(le[e] || {}),
				...t.map((e) => e.value),
				...l.value ? [l.value] : []
			]), a = [
				"queued",
				"running",
				"waiting",
				"stopping",
				"cancelling",
				"settling",
				"success",
				"partial_success",
				"failed",
				"deactivated",
				"unsupported",
				"interrupted",
				"stopped",
				"cancelled"
			];
			return [...i].filter((t) => !!t && (e !== "status" || a.includes(t) || t === l.value)).map((t) => ({
				value: t,
				text: e === "status" && p[t] || r.get(t)?.label || (t.includes(",") ? ci(n.column, {
					...n.modelValue,
					[c.value]: t
				}, n.facets) : H(e, t)),
				count: r.get(t)?.count
			}));
		}), g = k(() => {
			let e = s.value.trim().toLowerCase();
			return e ? h.value.filter((t) => `${t.text} ${t.value}`.toLowerCase().includes(e)) : h.value;
		});
		function _(e, t) {
			i("update:modelValue", {
				...n.modelValue,
				[e]: t
			});
		}
		function y() {
			i("update:modelValue", ui(n.column, n.modelValue)), i("done");
		}
		return (t, n) => e.column.key === "type" ? (r(), S(Di, {
			key: 0,
			value: e.modelValue.type,
			facets: e.facets.task_type || [],
			onApply: n[0] ||= (e) => {
				_("type", e), i("done");
			}
		}, null, 8, ["value", "facets"])) : (r(), z("form", {
			key: 1,
			class: "tc-filter-fields",
			onSubmit: n[9] ||= O((e) => i("done"), ["prevent"])
		}, [e.column.kind === "search" ? (r(), z("div", Oi, [C("label", { for: `${R(o)}-search` }, w(e.column.key === "task_id" ? "任务 ID" : e.column.label), 9, ki), C("input", {
			id: `${R(o)}-search`,
			value: l.value,
			type: "search",
			inputmode: e.column.key === "task_id" ? "numeric" : void 0,
			placeholder: e.column.placeholder,
			onInput: n[1] ||= (e) => _(c.value, e.target.value)
		}, null, 40, Ai)])) : e.column.kind === "select" ? (r(), z(v, { key: 1 }, [h.value.length > 8 ? P((r(), z("input", {
			key: 0,
			"onUpdate:modelValue": n[2] ||= (e) => s.value = e,
			type: "search",
			class: "list-filter-search",
			"aria-label": `搜索${e.column.label}选项`,
			placeholder: "筛选选项...",
			autocomplete: "off"
		}, null, 8, ji)), [[ee, s.value]]) : m("", !0), C("div", {
			class: "tc-filter-options",
			role: "radiogroup",
			"aria-label": e.column.label
		}, [
			s.value.trim() ? m("", !0) : (r(), S(Ke, {
				key: 0,
				class: x(["tc-filter-option", { "is-selected": !l.value }]),
				name: R(o),
				value: "",
				label: u[e.column.group || ""] || "全部",
				checked: !l.value,
				onChange: n[3] ||= (e) => _(c.value, e),
				onDone: n[4] ||= (e) => i("done")
			}, null, 8, [
				"class",
				"name",
				"label",
				"checked"
			])),
			(r(!0), z(v, null, a(g.value, (e) => (r(), S(Ke, {
				key: e.value,
				class: x(["tc-filter-option", { "is-selected": l.value === e.value }]),
				name: R(o),
				value: e.value,
				label: e.text,
				count: e.count,
				checked: l.value === e.value,
				onChange: n[5] ||= (e) => _(c.value, e),
				onDone: n[6] ||= (e) => i("done")
			}, null, 8, [
				"class",
				"name",
				"value",
				"label",
				"count",
				"checked"
			]))), 128)),
			g.value.length ? m("", !0) : (r(), z("p", Ni, "没有匹配的选项"))
		], 8, Mi)], 64)) : (r(), z("div", Pi, [
			n[10] ||= C("p", { class: "tc-filter-hint" }, "按创建日期筛选任务。", -1),
			C("div", Fi, [C("label", { for: `${R(o)}-from` }, "创建日期起", 8, Ii), C("input", {
				id: `${R(o)}-from`,
				value: e.modelValue.created_from,
				type: "date",
				onInput: n[7] ||= (e) => _("created_from", e.target.value)
			}, null, 40, Li)]),
			C("div", Ri, [C("label", { for: `${R(o)}-to` }, "创建日期止", 8, zi), C("input", {
				id: `${R(o)}-to`,
				value: e.modelValue.created_to,
				type: "date",
				onInput: n[8] ||= (e) => _("created_to", e.target.value)
			}, null, 40, Bi)])
		])), C("div", Vi, [C("button", {
			type: "button",
			class: "ui-link",
			disabled: !R(si)(e.column, e.modelValue),
			onClick: y
		}, " 清除此列 ", 8, Hi), n[11] ||= C("button", {
			type: "submit",
			class: "ui-button"
		}, "完成", -1)])], 32));
	}
}), Wi = { class: "tc-mobile-filters" }, Gi = { class: "tc-filter-column-picker" }, Ki = ["value"], qi = /* @__PURE__ */ n({
	__name: "TaskFilters",
	props: {
		modelValue: {},
		facets: {},
		open: { type: Boolean }
	},
	emits: ["update:modelValue", "update:open"],
	setup(e, { emit: t }) {
		let n = e, o = t, s = M(Z[0].key), c = k(() => Z.find((e) => e.key === s.value)), u = k(() => Z.filter((e) => si(e, n.modelValue)).length);
		return (t, n) => (r(), z("div", Wi, [l(We, {
			label: "任务条件",
			wide: s.value === "type",
			"trigger-label": u.value ? `筛选（${u.value}）` : "筛选",
			active: u.value > 0,
			open: e.open,
			"onUpdate:open": n[3] ||= (e) => o("update:open", e)
		}, {
			default: i(() => [C("label", Gi, [n[4] ||= B("筛选列", -1), P(C("select", { "onUpdate:modelValue": n[0] ||= (e) => s.value = e }, [(r(!0), z(v, null, a(R(Z), (t) => (r(), z("option", {
				key: t.key,
				value: t.key
			}, w(t.label) + w(R(si)(t, e.modelValue) ? " · 已筛选" : ""), 9, Ki))), 128))], 512), [[h, s.value]])]), (r(), S(Ui, {
				key: s.value,
				column: c.value,
				"model-value": e.modelValue,
				facets: e.facets,
				"onUpdate:modelValue": n[1] ||= (e) => o("update:modelValue", e),
				onDone: n[2] ||= (e) => o("update:open", !1)
			}, null, 8, [
				"column",
				"model-value",
				"facets"
			]))]),
			_: 1
		}, 8, [
			"wide",
			"trigger-label",
			"active",
			"open"
		])]));
	}
}), Ji = /* @__PURE__ */ n({
	__name: "TaskColumnFilter",
	props: {
		column: {},
		modelValue: {},
		facets: {},
		open: { type: Boolean }
	},
	emits: ["update:modelValue", "update:open"],
	setup(e, { emit: t }) {
		let n = t;
		return (t, a) => (r(), S(We, {
			label: e.column.label,
			wide: e.column.key === "type",
			active: R(si)(e.column, e.modelValue),
			summary: R(ci)(e.column, e.modelValue, e.facets),
			open: e.open,
			"onUpdate:open": a[2] ||= (e) => n("update:open", e)
		}, {
			default: i(() => [l(Ui, {
				column: e.column,
				"model-value": e.modelValue,
				facets: e.facets,
				"onUpdate:modelValue": a[0] ||= (e) => n("update:modelValue", e),
				onDone: a[1] ||= (e) => n("update:open", !1)
			}, null, 8, [
				"column",
				"model-value",
				"facets"
			])]),
			_: 1
		}, 8, [
			"label",
			"wide",
			"active",
			"summary",
			"open"
		]));
	}
}), Yi = /* @__PURE__ */ new Set([
	"failed",
	"attention_required",
	"request_unknown",
	"manual_reconcile",
	"password_confirmation_pending"
]), Xi = /* @__PURE__ */ new Set([
	"running",
	"waiting",
	"stopping",
	"cancelling",
	"settling"
]), Zi = /* @__PURE__ */ new Set([
	"cancelled",
	"stopped",
	"interrupted"
]), Qi = {
	email_verification_pending: "待验证或补全",
	credential_pending_confirmation: "凭证待核验"
};
function $i(e, t, n) {
	let r = `${e === "status" ? "执行状态" : "目标状态"}：${H(e, t)}${t ? `（${t}）` : ""}`;
	return n && n !== t ? `${r} · 原始状态：${n}` : r;
}
function ea(e) {
	return e.next_actions?.some((e) => e.action === "await_child") ? "等待子任务" : "等待中";
}
function ta(e) {
	let t = String(e.status || ""), n = String(e.target_status || ""), r = {
		label: H("status", t),
		tone: Ne(t),
		title: $i("status", t, e.internal_status)
	};
	e.debug_pause ? (r.label = "已暂停", r.tone = "warning", r.secondary = "等待结束调试", r.title = `调试暂停 · ${r.title}`) : ["queued", "pending"].includes(t) ? (r.label = "排队中", r.tone = "warning", r.secondary = ye(e) || void 0) : Xi.has(t) ? (r.label = "进行中", t === "waiting" && (r.secondary = ye(e) || ea(e)), ["stopping", "cancelling"].includes(t) && (r.secondary = "停止中"), t === "settling" && (r.secondary = "收尾中")) : t === "success" ? r.label = "已完成" : t === "partial_success" ? r.label = "部分完成" : Yi.has(t) ? (r.label = "失败", r.tone = "danger") : Zi.has(t) && (r.label = "已停止");
	let i = !e.debug_pause && (Yi.has(n) && Yi.has(t) || n === "completed" && t === "success" || n === "in_progress" && Xi.has(t) || n === "pending" && [
		"queued",
		"pending",
		"waiting"
	].includes(t) || n === "cancelled" && ["cancelled", "stopped"].includes(t));
	return {
		execution: r,
		target: !n || i ? null : {
			label: Qi[n] || H("target_status", n),
			tone: Ne(n),
			title: $i("target_status", n, e.internal_target_status)
		}
	};
}
// src/features/tasks/resultSummaryShared.ts
var Q = (e, t = "neutral", n) => ({
	label: e,
	...n ? { secondary: n } : {},
	tone: t
}), na = (e) => Array.isArray(e) ? e.map(q) : [], $ = (e) => String(e || "").toLowerCase(), ra = /* @__PURE__ */ new Set([
	"unknown",
	"request_unknown",
	"attention_required",
	"manual_reconcile",
	"unconfirmed",
	"password_confirmation_pending",
	"credential_pending_confirmation"
]), ia = /* @__PURE__ */ new Set([
	"failed",
	"error",
	"deactivated"
]);
function aa(e) {
	return e.response === "not_received" || ["confirmed_failure", "unconfirmed"].includes(e.business_result) || e.local_result === "save_failed";
}
function oa(e) {
	return na(e.account_promotions).some((e) => e.plan && e.kind) || [
		"plus_promo_kind",
		"plus_promo_eligible",
		"plus_trial_eligible",
		"plus_discount_eligible",
		"plus_promo_discount_percentage",
		"plus_trial_discount_percentage"
	].some((t) => e[t] != null);
}
function sa(e) {
	let t = q(e.result_summary), n = e.diagnostic_state === "ready" ? e.diagnostic : null;
	return e.status === "success" && !e.error_message && !e.error_code && !e.error_info && !ra.has($(e.internal_status)) && !ra.has($(t.status)) && !ia.has($(t.status)) && ![
		"not_created",
		"email_verification_pending",
		"credential_pending_confirmation",
		"in_progress",
		"deactivated",
		"account_deactivated"
	].includes($(e.target_status)) && (!n || !n.primary && !n.issues.length && !n.actions.some(aa));
}
function ca(e) {
	let t = e.error_info;
	if (!t) return !1;
	for (let e of ["cause_code", "code"]) {
		let n = $(t[e]).trim();
		if (n) {
			if (ra.has(n) || ["unknown.unclassified", "task.pending"].includes(n) || /(?:_receipt_missing|_failure_diagnostics_missing|_evidence_missing|_unconfirmed|_request_unknown|\.confirmation|\.safety)$/.test(n)) return !1;
			if (ze({ [e]: n }) !== ze()) return !0;
		}
	}
	return !1;
}
var la = {
	executor_capacity: "等待执行空位",
	resource_capacity: "等待资源空位",
	global_capacity: "等待全局空位",
	type_capacity: "等待本类空位",
	batch_paused: "等待批次继续",
	batch_capacity: "等待批次空位",
	account_busy: "等待账号空闲",
	not_due: "等待下次查询",
	execution_active: "等待执行退出",
	fairness_turn: "等待调度轮次",
	concurrency_policy_migration_required: "并发配置待迁移",
	scheduler_store_unavailable: "调度存储异常",
	permit_owner_lost: "执行许可变更"
}, ua = {
	registration: "注册完成",
	registration_resume: "续注册完成",
	twofa_retry: "验证配置完成",
	account_setup_retry: "账号配置完成",
	password_setup: "密码已补齐",
	password_change: "密码已修改",
	password_reset_required: "登录后密码已重置",
	twofa_setup: "双重验证已设",
	twofa_change: "双重验证已改",
	account_completion: "账号已补全",
	email_change: "换绑已完成",
	codex_retry: "授权已完成",
	codex_token_refresh: "令牌刷新完成",
	sub2api_sync: "凭证同步完成",
	sub2api_manual_upload: "凭证上传完成",
	sub2api_scan: "异常扫描完成",
	live_check: "查活完成",
	token_refresh: "刷新完成",
	plan_check: "套餐查询完成",
	c2a_session_reimport: "令牌导入完成",
	c2a_scan: "异常扫描完成",
	sentinel_maintenance_check: "维护检查完成",
	bulk_mutation: "批量操作完成",
	task_terminate_bulk: "批量终止完成",
	sales_sync: "销售联动完成"
};
// src/features/tasks/planCheckResultSummary.ts
function da(e, t) {
	let n = q(e.result_summary), r = $(e.status), i = Array.isArray(n.plan_check_countries) && n.plan_check_countries.length === 0, a = i ? [] : na(n.plan_check_country_results).filter((e) => e.country), o = a.length ? a.filter((e) => e.status === "success").length : Number(n.country_success_count || 0), s = a.length ? a.filter((e) => ["failed", "cancelled"].includes($(e.status))).length : !i && Array.isArray(n.failed_countries) ? n.failed_countries.length : 0, c = a.length || (i ? 0 : Number(n.country_total_count || 0)), l = a.length ? a.flatMap((e) => {
		let t = e.status === "success", n = q(e.result);
		return !t && !e.last_success_at ? [] : na(n.account_promotions).map((e) => ({
			...e,
			stale: !t || e.stale === !0
		}));
	}) : na(n.account_promotions), u = l.some((e) => e.stale === !0) || a.some((e) => e.status !== "success" && e.last_success_at && Object.keys(q(e.result)).length > 0);
	if (s > 0 && o > 0 || !i && n.plan_check_partial === !0) return Q("部分失败", "warning", u ? "含历史数据" : void 0);
	if (c > 0 && s >= c) return u ? Q("查询失败", "danger", "含历史数据") : Q(t, "danger");
	if (ca(e)) return Q(t, "danger");
	if (ra.has(r) || ra.has($(e.internal_status)) || ra.has($(n.status))) return Q("查询待确认", "warning", u ? "含历史数据" : void 0);
	if (e.error_message || e.error_info || r === "failed" || n.ok === !1) return u ? Q("查询失败", "danger", "含历史数据") : Q(t, "danger");
	if (r === "partial_success") return Q("部分完成", "warning", u ? "含历史数据" : void 0);
	if (a.some((e) => ["queued", "running"].includes($(e.status)))) return Q("部分仍待查询", "warning");
	if (!Object.keys(n).length) return Q("套餐结果缺失", "warning");
	let d = {
		free: "免费套餐",
		plus: "Plus",
		go: "Go",
		pro: "Pro",
		team: "团队套餐",
		business: "商业套餐",
		enterprise: "企业套餐"
	}[$(n.current_plan_type || n.plan_type)] || "已查询";
	if (u) return Q(d, "warning", "含历史数据");
	let f = {
		free_trial: 0,
		discount: 1,
		other_promo: 2,
		unknown: 3,
		pending: 4,
		failed: 5,
		cancelled: 5,
		none: 6,
		not_applicable: 7
	}, p = [...l].sort((e, t) => (f[$(e.kind)] ?? 3) - (f[$(t.kind)] ?? 3) || Number(t.plan === "plus") - Number(e.plan === "plus"))[0];
	if (p) {
		let e = p.plan === "plus" ? "Plus" : p.plan === "go" ? "Go" : p.plan === "team" ? "Team" : "", t = {
			free_trial: `${e}${p.plan === "team" ? "试用" : "免费"}`,
			discount: `${e}折扣`,
			other_promo: "其他优惠",
			none: "无优惠",
			not_applicable: "优惠不适用",
			unknown: "优惠待复查",
			pending: "优惠待查询",
			failed: "优惠查询失败",
			cancelled: "优惠已取消"
		}[$(p.kind)] || "优惠待复查";
		return Q(d, [
			"unknown",
			"pending",
			"failed",
			"cancelled"
		].includes($(p.kind)) ? "warning" : "success", t);
	}
	return n.plus_trial_eligible === !0 || n.plus_promo_kind === "free_trial" ? Q(d, "success", "Plus免费") : n.plus_discount_eligible === !0 || n.plus_promo_kind === "discount" ? Q(d, "success", "Plus折扣") : n.plus_promo_kind === "none" || n.plus_promo_eligible === !1 ? Q(d, "success", "无优惠") : Q(d, "neutral", "优惠待复查");
}
function fa(e, t) {
	let n = q(e.result_summary), r = Array.isArray(n.plan_check_countries) && !n.plan_check_countries.length, i = r ? [] : na(n.plan_check_country_results).filter((e) => e.country), a = i.filter((e) => oa(q(e.result))), o = typeof (n.current_plan_type || n.plan_type) == "string" ? String(n.current_plan_type || n.plan_type) : "", s = oa(n) || a.length ? [re({
		...t,
		result_summary: {
			...n,
			current_plan_type: o,
			plan_check_country_results: a
		}
	})] : [
		o ? `套餐 ${o}` : "",
		...na(n.country_failures).map((e) => e.country && e.summary ? `${e.country}：${e.summary}` : ""),
		!r && Array.isArray(n.failed_countries) && n.failed_countries.length ? `失败国家：${n.failed_countries.map((e) => typeof e == "string" ? e : String(q(e).country || "")).filter(Boolean).join("、")}` : ""
	].filter(Boolean);
	if (i.length !== a.length && (oa(n) || a.length)) {
		let e = da(t, "查询失败");
		s[0] = [[
			o ? `套餐 ${o}` : "",
			e.label,
			e.secondary
		].filter(Boolean).join(" · "), ...s[0].split("\n").slice(1)].join("\n");
	}
	for (let t of i.filter((e) => !oa(q(e.result)))) {
		let n = q(t.result), r = Object.keys(n).length > 0 && !!t.last_success_at, i = t.status !== "success" && r || ["queued", "running"].includes(String(e.status)), a = [`${String(t.country).toUpperCase()}${i ? "（历史）" : ""}`], o = n.current_plan_type || n.plan_type;
		a.push((t.status === "success" || r) && typeof o == "string" ? `套餐 ${o}` : H("status", t.status)), (t.error || t.http_status) && a.push(`本次查询${t.status === "cancelled" ? "取消" : "失败"}: ${t.error || `HTTP ${t.http_status}`}`), t.checked_at && a.push(`查询于 ${V(t.checked_at)}`), r && i && a.push(`显示上次成功快照；上次成功查询: ${V(t.last_success_at)}`), s.push(a.join("\n"));
	}
	return s;
}
// src/features/tasks/resultDetails.ts
function pa(e) {
	let t = q(e.result_summary), n = {
		...e,
		error_message: void 0,
		error_info: void 0,
		error_code: void 0
	};
	if (e.task_type === "plan_check") return fa(e, n);
	if (e.task_type === "c2a_scan" || e.task_type === "sub2api_scan") {
		let n = [
			[
				"remote_errors",
				"异常",
				" 条"
			],
			[
				"accounts",
				"账号数",
				""
			],
			[
				"processed",
				"已处理",
				""
			],
			[
				"refresh_queued",
				"刷新入队",
				""
			],
			[
				"sync_queued",
				"同步入队",
				""
			]
		];
		e.task_type === "sub2api_scan" && n.push([
			"reauth_queued",
			"重新授权入队",
			""
		]);
		let r = n.flatMap(([e, n, r]) => typeof t[e] == "number" && Number.isSafeInteger(t[e]) && Number(t[e]) >= 0 ? [`${n} ${t[e]}${r}`] : []), i = Array.isArray(t.reasons) ? na(t.reasons) : Object.entries(q(t.reasons)).map(([e, t]) => ({
			code: e,
			count: t
		}));
		for (let { code: e, count: t } of i) {
			if (typeof e != "string" || !/^[a-z0-9_.-]{1,100}$/i.test(e) || typeof t != "number" || !Number.isSafeInteger(t) || t <= 0) continue;
			let n = ze({ cause_code: e });
			r.push(`${n === ze() ? e : n} ${t}`);
		}
		return r;
	}
	return e.task_type === "email_change" && t.email_change_confirmed === !0 && typeof q(t.post_change_live_check).accepted == "boolean" || e.task_type === "codex_retry" && t.ok === !0 && [
		"success",
		"failed",
		"cancelled"
	].includes($(q(t.sub2api_sync).status)) || e.task_type === "codex_token_refresh" && t.ok === !0 && t.sub2_sync === "failed" ? [re(n)] : e.task_type === "sub2api_manual_upload" && t.uploaded === !0 && (e.status !== "success" || t.ok === !1) ? ["上传已完成，回写待确认"] : [];
}
function ma(e) {
	let t = pa(e), n = e.diagnostic;
	e.diagnostic_state === "ready" && n && (n.primary || n.issues.length || n.actions.some(aa) || !sa(e)) && t.push(...[n.primary, ...n.issues].flatMap((e) => e ? [te(e.reason_code)] : []), ...se(n));
	let r = e.error_info;
	return (r?.summary || r?.cause_summary || e.error_message) && t.push(U(r, e.error_message)), t.push(...[
		e.error_message,
		e.error_code,
		r?.display_code,
		r?.cause_display_code,
		r?.code,
		r?.cause_code
	].filter((e) => typeof e == "string" && !!e)), e.diagnostic_state === "stale" && (t.length || !sa(e)) && t.push("诊断已过期，来源已变化，待重新核对"), [...new Set(t.filter(Boolean))];
}
// src/features/tasks/resultSummary.ts
function ha(e, t) {
	let n = be(e);
	if (n) return n;
	let r = q(e.result_summary), i = $(e.status), a = e.task_type, o = t && [...t].length <= 10 ? t : "执行异常";
	if (e.debug_pause) return Q("调试已暂停", "warning");
	if (["queued", "pending"].includes(i)) {
		let t = e.admission_wait_reasons?.[0]?.code || e.admission_wait_reason || "";
		return Q(la[String(t)] || "等待执行", "warning");
	}
	if (i === "waiting") {
		let t = e.admission_wait_reasons?.[0]?.code || e.admission_wait_reason || "";
		return Q(la[String(t)] || ea(e), "warning");
	}
	if (i === "running") return Q("执行中", "active");
	if (["stopping", "cancelling"].includes(i)) return Q("正在停止", "warning");
	if (i === "settling") return Q("正在收尾", "active");
	if (a === "email_change" && r.email_change_confirmed === !0) return Q("邮箱已换绑", "success", q(r.post_change_live_check).accepted ? "刷新已排队" : "刷新待处理");
	if (a === "codex_retry" && r.ok === !0) {
		let e = $(q(r.sub2api_sync).status);
		return e === "failed" ? Q("授权成功", "warning", "同步失败") : e === "cancelled" ? Q("授权成功", "warning", "同步已停止") : e === "success" ? Q("授权成功", "success", "同步已完成") : Q("授权成功", "success", r.credential_confirmed === !0 ? "凭证已确认" : void 0);
	}
	if (a === "codex_token_refresh" && r.ok === !0) return Q("令牌已刷新", r.sub2_sync === "failed" ? "warning" : "success", r.sub2_sync === "failed" ? "同步失败" : void 0);
	if (a === "sub2api_manual_upload" && r.uploaded === !0 && (i !== "success" || r.ok === !1)) return Q("上传已完成", "warning", "回写待确认");
	if (a === "sub2api_sync" && r.superseded === !0) return Q("新凭证已接续");
	if (a === "plan_check") return da(e, o);
	if (i === "cancelled") return Q("已取消");
	if (["stopped", "interrupted"].includes(i)) return Q("执行已中断", "warning");
	if (ca(e)) return Q(o, "danger");
	if (ra.has(i) || ra.has($(e.internal_status)) || ra.has($(r.status))) return Q("结果待确认", "warning");
	if (["deactivated", "account_deactivated"].includes($(e.target_status)) || i === "deactivated") return Q("账号已停用", "danger");
	let s = a === "sub2api_scan" || a === "c2a_scan";
	if (e.error_message || e.error_info || ia.has(i) || !s && r.ok === !1) return Q(o, "danger");
	if (i === "partial_success") return Q("部分完成", "warning");
	if (s) return i === "success" ? Q(a === "c2a_scan" && r.continuation_only === !0 ? "接续检查完成" : ua[a], "success") : Q("扫描未完成", "warning");
	if (a === "registration" || a === "registration_resume") {
		let t = {
			account_available: "账号可用",
			email_verification_pending: "邮箱待验证",
			credential_valid: "凭证有效",
			credential_pending_confirmation: "凭证待确认",
			not_created: "账号未创建",
			in_progress: "账号处理中"
		}[$(e.target_status)];
		if (t) return Q(t, ["account_available", "credential_valid"].includes($(e.target_status)) ? "success" : "warning");
	}
	return a === "live_check" && r.ok === !0 ? Q("账号正常", "success") : a === "token_refresh" && r.ok === !0 ? Q("令牌已刷新", "success") : i === "success" || r.ok === !0 ? Q(ua[a] || "任务已完成", "success") : Q("结果未记录");
}
function ga(e, t = "执行异常") {
	let n = sa(e), r = ha(e.diagnostic_state === "stale" && n ? {
		...e,
		diagnostic_state: "legacy",
		diagnostic: null
	} : e, t);
	return n && r.tone === "success" && !pa(e).length ? Q("成功", "success") : r;
}
// src/features/tasks/TaskResultCell.vue?vue&type=script&setup=true&lang.ts
var _a = ["aria-describedby"], va = /*#__PURE__*/ L(/* @__PURE__ */ n({
	__name: "TaskResultCell",
	props: { task: {} },
	setup(e) {
		let t = e, n = f(), o = k(() => ga(t.task, ze(t.task.error_info))), s = k(() => ma(t.task));
		function c(e) {
			if (e.altKey || e.ctrlKey || e.metaKey) return;
			let t = document.getElementById(n);
			if (!t) return;
			let r = {
				ArrowUp: -40,
				ArrowDown: 40,
				PageUp: -t.clientHeight,
				PageDown: t.clientHeight,
				Home: -t.scrollHeight,
				End: t.scrollHeight
			}[e.key];
			r !== void 0 && (e.preventDefault(), t.scrollTop += r);
		}
		return (e, t) => s.value.length ? (r(), S(R(Zr), {
			key: 0,
			"open-delay": 150,
			"close-delay": 150,
			"enable-touch": ""
		}, {
			default: i(({ open: e }) => [l(R(ri), { "as-child": "" }, {
				default: i(() => [C("button", {
					type: "button",
					class: "tc-result-trigger",
					"aria-describedby": e ? R(n) : void 0,
					onKeydown: c
				}, [l(Ue, {
					text: o.value.label,
					secondary: o.value.secondary,
					tone: o.value.tone,
					title: ""
				}, null, 8, [
					"text",
					"secondary",
					"tone"
				])], 40, _a)]),
				_: 2
			}, 1024), l(R(ni), null, {
				default: i(() => [l(R(ti), {
					id: R(n),
					class: "tc-result-popover list-result-details",
					role: "tooltip",
					side: "top",
					align: "start",
					"side-offset": 6,
					"collision-padding": 12,
					"hide-when-detached": ""
				}, {
					default: i(() => [(r(!0), z(v, null, a(s.value, (e, t) => (r(), z("p", { key: t }, w(e), 1))), 128))]),
					_: 1
				}, 8, ["id"])]),
				_: 1
			})]),
			_: 1
		})) : (r(), S(Ue, {
			key: 1,
			text: o.value.label,
			secondary: o.value.secondary,
			tone: o.value.tone,
			title: ""
		}, null, 8, [
			"text",
			"secondary",
			"tone"
		]));
	}
}), [["__scopeId", "data-v-b090376c"]]), ya = [
	"选择",
	"ID",
	"类型",
	"目标",
	"执行状态",
	"目标状态",
	"批次 / 触发",
	"运行次数",
	"当前步骤",
	"创建 / 完成",
	"结果 / 错误",
	"操作"
], ba = [
	40,
	72,
	148,
	198,
	108,
	112,
	145,
	88,
	160,
	176,
	230,
	145
];
function xa(e) {
	return e.account_id ? `账号 #${e.account_id}` : e.attempt_id ? `注册尝试 #${e.attempt_id}` : "";
}
function Sa(e) {
	return String(e.email_snapshot || e.email || "").trim();
}
function Ca(e) {
	return ie(e) || e.current_stage_label || H("stage", e.current_stage);
}
function wa(e) {
	return [
		e.current_stage_label || H("stage", e.current_stage),
		ie(e),
		W(e.duration_ms)
	].filter(Boolean).join(" · ");
}
function Ta(e) {
	return String(e.bulk_batch_id || q(e.bulk_context).batch_id || "");
}
function Ea(e) {
	return String(e.bulk_round_id || q(e.bulk_context).round_id || "");
}
// src/features/tasks/TaskTable.vue?vue&type=script&setup=true&lang.ts
var Da = ["aria-busy"], Oa = ["title"], ka = [
	"checked",
	"indeterminate",
	"disabled"
], Aa = {
	"data-label": "选择",
	class: "ui-col-check"
}, ja = [
	"checked",
	"aria-label",
	"onChange"
], Ma = { "data-label": "ID" }, Na = ["onClick"], Pa = { "data-label": "类型" }, Fa = { "data-label": "目标" }, Ia = { key: 0 }, La = {
	key: 1,
	class: "tc-muted-placeholder"
}, Ra = {
	key: 1,
	class: "tc-muted-placeholder",
	"aria-label": "无目标"
}, za = { "data-label": "执行状态" }, Ba = ["title"], Va = ["title"], Ha = { "data-label": "目标状态" }, Ua = ["title"], Wa = {
	key: 1,
	class: "tc-cell-line tc-muted-placeholder",
	"aria-label": "无额外目标状态"
}, Ga = { "data-label": "批次 / 触发" }, Ka = ["onClick"], qa = { "data-label": "运行次数" }, Ja = { "data-label": "当前步骤" }, Ya = {
	"data-label": "创建 / 完成",
	class: "ui-time"
}, Xa = { "data-label": "结果 / 错误" }, Za = { "data-label": "操作" }, Qa = { class: "ui-row-actions tc-row-actions" }, $a = ["onClick"], eo = ["disabled", "onClick"], to = ["disabled", "onClick"], no = ["disabled", "onClick"], ro = /* @__PURE__ */ n({
	__name: "TaskTable",
	props: {
		items: {},
		selected: {},
		loading: { type: Boolean },
		error: {},
		busy: { type: Boolean },
		filters: { default: Ve },
		facets: { default: () => ({}) },
		openFilter: { default: null }
	},
	emits: [
		"select",
		"selectPage",
		"detail",
		"action",
		"batch",
		"retry",
		"update:filters",
		"update:openFilter"
	],
	setup(e, { expose: t, emit: n }) {
		let o = e, s = n, c = k(() => o.items.length > 0 && o.items.every((e) => o.selected.has(e.id))), u = k(() => !c.value && o.items.some((e) => o.selected.has(e.id))), d = k(() => o.items.map((e) => ({
			task: e,
			...ta(e)
		}))), f = ya, p = Intl.DateTimeFormat().resolvedOptions().timeZone, { widths: h, resize: g, resizeWithKeyboard: _, resetColumns: y } = qe({
			defaults: ba,
			storageKey: "turb_task_center_columns",
			min: 65,
			max: 800,
			savedMin: 40
		});
		return t({ resetColumns: y }), (t, n) => (r(), z(v, null, [l(Ye, {
			breakpoint: 680,
			label: "全选当前页任务",
			checked: c.value,
			indeterminate: u.value,
			disabled: !e.items.length,
			onChange: n[0] ||= (e) => s("selectPage", e)
		}, null, 8, [
			"checked",
			"indeterminate",
			"disabled"
		]), C("div", {
			"data-list-scroll": "",
			class: "ui-table-scroll tc-table-scroll",
			tabindex: "0",
			"aria-label": "任务列表，可横向滚动",
			"aria-busy": e.loading
		}, [C("table", {
			class: "ui-table ui-table--sticky-end ui-table--cards tc-table",
			style: A({ "--ui-table-width": `${R(h).reduce((e, t) => e + t, 0)}px` })
		}, [
			n[4] ||= C("caption", { class: "ui-sr-only" }, " 任务中心列表，选择任务可批量操作 ", -1),
			C("colgroup", null, [(r(!0), z(v, null, a(R(h), (e, t) => (r(), z("col", {
				key: t,
				style: A({ width: `${e}px` })
			}, null, 4))), 128))]),
			C("thead", null, [C("tr", null, [(r(!0), z(v, null, a(R(f), (t, i) => (r(), z("th", {
				key: t,
				scope: "col",
				class: x({ "ui-col-check": i === 0 }),
				title: t === "创建 / 完成" ? `时间按 ${R(p)} 显示` : void 0
			}, [i === 0 ? (r(), z("input", {
				key: 0,
				type: "checkbox",
				"aria-label": "全选当前页任务",
				checked: c.value,
				indeterminate: u.value,
				disabled: !e.items.length,
				onChange: n[1] ||= (e) => s("selectPage", e.target.checked)
			}, null, 40, ka)) : (r(), z(v, { key: 1 }, [i < R(f).length - 1 && R(Z)[i - 1] ? (r(), S(Ji, {
				key: 0,
				column: R(Z)[i - 1],
				"model-value": e.filters,
				facets: e.facets,
				open: e.openFilter === R(Z)[i - 1].key,
				"onUpdate:modelValue": n[2] ||= (e) => s("update:filters", e),
				"onUpdate:open": (e) => s("update:openFilter", e ? R(Z)[i - 1].key : null)
			}, null, 8, [
				"column",
				"model-value",
				"facets",
				"open",
				"onUpdate:open"
			])) : (r(), z(v, { key: 1 }, [B(w(t), 1)], 64)), i < R(f).length - 1 ? (r(), S(Je, {
				key: 2,
				label: t,
				onStart: (e) => R(g)(i, e),
				onNudge: (e) => R(_)(i, e)
			}, null, 8, [
				"label",
				"onStart",
				"onNudge"
			])) : m("", !0)], 64))], 10, Oa))), 128))])]),
			C("tbody", null, [(r(!0), z(v, null, a(d.value, ({ task: t, execution: n, target: a }) => (r(), z("tr", {
				key: t.id,
				class: x({ "is-selected": e.selected.has(t.id) })
			}, [
				C("td", Aa, [C("input", {
					type: "checkbox",
					checked: e.selected.has(t.id),
					"aria-label": `选择任务 #${t.id}`,
					onChange: (e) => s("select", t.id, e.target.checked)
				}, null, 40, ja)]),
				C("td", Ma, [C("button", {
					type: "button",
					class: "ui-link tc-task-id",
					onClick: (e) => s("detail", t.id)
				}, " #" + w(t.id), 9, Na)]),
				C("td", Pa, [l(Ue, { text: R(H)("task_type", t.task_type) }, null, 8, ["text"])]),
				C("td", Fa, [R(xa)(t) || R(Sa)(t) ? (r(), S(Ue, {
					key: 0,
					text: R(xa)(t) || "—",
					secondary: R(Sa)(t) || void 0
				}, {
					default: i(() => [R(xa)(t) ? (r(), z("strong", Ia, w(R(xa)(t)), 1)) : (r(), z("span", La, "—"))]),
					_: 2
				}, 1032, ["text", "secondary"])) : (r(), z("span", Ra, "—"))]),
				C("td", za, [C("span", {
					class: x(["ui-badge tc-badge", `ui-badge--${n.tone}`]),
					title: n.title
				}, w(n.label), 11, Ba), n.secondary ? (r(), z("span", {
					key: 0,
					class: "tc-subline tc-cell-line",
					title: n.secondary
				}, w(n.secondary), 9, Va)) : m("", !0)]),
				C("td", Ha, [a ? (r(), z("span", {
					key: 0,
					class: x(["ui-badge tc-badge", `ui-badge--${a.tone}`]),
					title: a.title
				}, w(a.label), 11, Ua)) : (r(), z("span", Wa, "—"))]),
				C("td", Ga, [l(Ue, {
					text: t.batch_title || t.batch_uuid || (R(Ta)(t) ? "查看批次" : "单任务"),
					secondary: R(H)("trigger", t.trigger)
				}, {
					default: i(() => [R(Ta)(t) ? (r(), z("button", {
						key: 0,
						type: "button",
						class: "ui-link",
						onClick: (e) => s("batch", R(Ta)(t), R(Ea)(t))
					}, w(t.batch_title || t.batch_uuid || "查看批次"), 9, Ka)) : (r(), z(v, { key: 1 }, [B(w(t.batch_title || t.batch_uuid || "单任务"), 1)], 64))]),
					_: 2
				}, 1032, ["text", "secondary"])]),
				C("td", qa, [l(Ue, {
					text: `${t.run_count || 0} 次`,
					secondary: `最近 #${t.last_run_no || "—"}`
				}, null, 8, ["text", "secondary"])]),
				C("td", Ja, [l(Ue, {
					text: R(Ca)(t),
					secondary: R(W)(t.duration_ms),
					title: R(wa)(t),
					tone: R(ie)(t) ? "danger" : "neutral"
				}, null, 8, [
					"text",
					"secondary",
					"title",
					"tone"
				])]),
				C("td", Ya, [l(Ue, {
					text: R(V)(t.created_at),
					secondary: R(V)(t.completed_at)
				}, null, 8, ["text", "secondary"])]),
				C("td", Xa, [l(va, { task: t }, null, 8, ["task"])]),
				C("td", Za, [C("div", Qa, [
					C("button", {
						type: "button",
						class: "ui-link",
						onClick: (e) => s("detail", t.id)
					}, "详情", 8, $a),
					R(G)(t) ? (r(), z("button", {
						key: 0,
						type: "button",
						class: "ui-link",
						disabled: e.busy,
						onClick: (e) => s("action", t, "retry")
					}, " 重跑", 8, eo)) : m("", !0),
					R(K)(t) ? (r(), z("button", {
						key: 1,
						type: "button",
						class: "ui-link ui-link--danger",
						disabled: e.busy,
						onClick: (e) => s("action", t, "terminate")
					}, w(t.status === "queued" ? "取消" : "终止"), 9, to)) : m("", !0),
					R(oe)(t) ? m("", !0) : (r(), z("button", {
						key: 2,
						type: "button",
						class: "ui-link ui-link--danger",
						disabled: e.busy,
						onClick: (e) => s("action", t, "delete")
					}, " 删除 ", 8, no))
				])])
			], 2))), 128)), e.items.length ? m("", !0) : (r(), S(Xe, {
				key: 0,
				colspan: R(f).length,
				loading: e.loading,
				error: e.error,
				"loading-title": "正在加载任务记录",
				"loading-text": "正在同步任务状态",
				"error-title": "任务列表加载失败",
				title: "没有匹配的任务",
				text: "可调整筛选条件，或清除筛选。",
				"retry-label": "重新加载",
				onRetry: n[3] ||= (e) => s("retry")
			}, null, 8, [
				"colspan",
				"loading",
				"error"
			]))])
		], 4)], 8, Da)], 64));
	}
});
// src/api/taskListRead.ts
function io(e, t, n, r) {
	return e.list({
		...t.filters,
		page: t.page,
		page_size: t.pageSize,
		include_facets: +!!n,
		include_batches: 0
	}, r);
}
// src/features/tasks/useTaskList.ts
function ao() {
	let n = y(Ve()), r = M(1), i = M(20), a = M(0), o = M([]), s = M({}), c = M(/* @__PURE__ */ new Set()), l = M(!1), u = M(""), f = M(!1), p = Le(() => f.value), m = M(n.target || ""), h, g, _ = k(() => Math.max(1, Math.ceil(a.value / i.value))), v = k(() => Z.filter((e) => si(e, n))), b = k(() => !!n.team_id), x = k(() => {
		let e = v.value.map((e) => {
			let t = `${e.label}：${ci(e, n, s.value)}`, r = e.key === "type" ? li(n.type).length : 0;
			return {
				key: e.key,
				label: r > 2 ? `类型：已选 ${r} 种` : t,
				title: t,
				removeLabel: `清除${e.label}筛选`
			};
		});
		if (n.team_id) {
			let t = `Team：#${n.team_id}`;
			e.push({
				key: "team_id",
				label: t,
				title: t,
				removeLabel: "清除 Team 筛选"
			});
		}
		return e;
	}), S = He(), C, w, T = 0, E = 0, D = "", O = "", A = "", j = !1, ee = /* @__PURE__ */ new Set([
		"task_id",
		"target",
		"batch",
		"result"
	]), N, P = () => ({
		filters: { ...n },
		page: r.value,
		pageSize: i.value
	}), F = () => JSON.stringify({ ...n }), I = (e = F()) => j && (D !== e || Date.now() - E >= 3e4);
	function L(e = 0, n = !1) {
		clearTimeout(w);
		let r = ++T, i = () => {
			r === T && p.value && z({ background: n });
		};
		e ? w = setTimeout(i, e) : t(i);
	}
	let R = () => {
		clearTimeout(C), p.value && (C = setTimeout(() => void z({ background: !0 }), 5e3));
	};
	async function z(e = {}) {
		clearTimeout(C), clearTimeout(w), ++T;
		let t = P(), n = JSON.stringify(t), i = F(), d = !!(e.metadata || I(i)), f = S.start();
		l.value = !e.background || A !== n;
		try {
			let e = await io(Be, t, d, f.signal);
			if (!f.isCurrent()) return;
			if (a.value = Number(e.total || 0), r.value > _.value) {
				r.value = _.value;
				return;
			}
			let l = n + (e.revision || JSON.stringify(e.items));
			if (O !== l) {
				o.value = e.items || [], O = l;
				let t = new Set(o.value.map((e) => e.id));
				c.value = new Set([...c.value].filter((e) => t.has(e)));
			}
			e.facets && (s.value = e.facets), d && (E = Date.now(), D = i), A = n, u.value = "";
		} catch (e) {
			f.isCurrent() && !_t(e) && (u.value = e instanceof Error ? e.message : "任务列表加载失败");
		} finally {
			f.isCurrent() && (f.finish(), l.value = !1, !d && I() ? L(0, !0) : R());
		}
	}
	function B(e) {
		e !== f.value && (f.value = e);
	}
	function V(e) {
		e !== j && (j = e, !S.active() && I() && p.value && L(0, !0));
	}
	function te(e, t = !0) {
		Object.assign(n, t ? {
			...Ve(),
			...e
		} : e), r.value = 1, c.value = /* @__PURE__ */ new Set();
	}
	function H(e) {
		Object.assign(n, e);
	}
	function ne(e) {
		clearTimeout(h);
		let r = e.trim();
		if (r === (n.target || "")) return;
		let i = { value: r };
		g = i, clearTimeout(C), clearTimeout(w), ++T, S.cancel(), H({
			...n,
			target: r
		}), t(() => {
			g === i && (g = void 0);
		});
	}
	function re(e) {
		m.value = e, clearTimeout(h), h = setTimeout(() => ne(e), 250);
	}
	function ie() {
		clearTimeout(h), m.value = "", ne("");
	}
	function U(e) {
		if (e === "team_id") {
			H({
				...n,
				team_id: ""
			});
			return;
		}
		let t = Z.find((t) => t.key === e);
		t && H(ui(t, n));
	}
	function ae(e) {
		r.value = e;
	}
	function W(e) {
		i.value = e;
	}
	function oe(e, t) {
		let n = new Set(c.value);
		t ? n.add(e) : n.delete(e), c.value = n;
	}
	function G(e) {
		c.value = new Set(e ? o.value.map((e) => e.id) : []);
	}
	return d(P, (e, t) => {
		c.value = /* @__PURE__ */ new Set(), clearTimeout(C);
		let i = Object.keys(n).filter((n) => e.filters[n] !== t.filters[n]), a = i.includes("target") && g?.value === e.filters.target;
		if (g = void 0, i.length && (s.value = {}, D = "", N = !a && i.every((e) => ee.has(e)) && e.pageSize === t.pageSize ? 260 : 0, r.value !== 1)) {
			r.value = 1;
			return;
		}
		let o = N ?? 0;
		N = void 0, S.cancel(), L(o);
	}), d(() => n.target, (e) => {
		clearTimeout(h), m.value = e || "";
	}), d(p, (e) => {
		clearTimeout(C), clearTimeout(w), e ? L(0, !0) : (++T, S.cancel(), l.value = !1);
	}, { flush: "sync" }), e(() => {
		++T, S.cancel(), clearTimeout(C), clearTimeout(w), clearTimeout(h);
	}), {
		filters: n,
		page: r,
		size: i,
		pages: _,
		total: a,
		items: o,
		facets: s,
		selected: c,
		loading: l,
		error: u,
		visible: f,
		targetDraft: m,
		activeFilters: v,
		hasTeamFilter: b,
		filterChips: x,
		refresh: z,
		setVisible: B,
		setFacetsVisible: V,
		applyFilters: te,
		updateFilters: H,
		removeFilter: U,
		setPage: ae,
		setSize: W,
		onTargetInput: re,
		commitTarget: ne,
		clearTargetSearch: ie,
		toggle: oe,
		togglePage: G
	};
}
// src/features/tasks/useTaskActions.ts
function oo({ list: e, refresh: t, changed: n, notify: r, confirm: i = yt }) {
	let { items: a, selected: o } = e, s = M(!1), c = M([]), l = k(() => a.value.filter((e) => o.value.has(e.id))), u = k(() => Object.fromEntries([
		"retry",
		"cancel",
		"terminate",
		"delete"
	].map((e) => [e, l.value.filter((t) => ce(t, e)).length]))), d = {
		retry: "重跑",
		cancel: "取消排队",
		terminate: "终止运行",
		delete: "删除"
	};
	async function f(e, a) {
		if (!s.value && !(a === "delete" && oe(e)) && (a === "retry" || await i(a === "delete" ? `确定删除任务 #${e.id}？\n\n任务会从任务中心隐藏，历史审计记录仍会保留。` : e.status === "queued" ? `确定取消排队中的任务 #${e.id}？` : `确定终止任务 #${e.id}？\n\n任务会立即收口，已发出的远端请求证据会保留。`))) {
			s.value = !0, c.value = [];
			try {
				let i = await Be.action(e.id, a), s = q(i.data || i);
				r(a === "retry" ? s.round_id || s.bulk_round_id ? "重跑已受理，已创建所属批次的新轮次" : "任务已重新入队" : a === "delete" ? "任务已删除" : i.state === "cancelled" ? "任务已取消" : "任务已终止，原请求证据已保留"), o.value.delete(e.id), await t(), n();
			} catch (e) {
				r(`${d[a]}失败：${e instanceof Error ? e.message : String(e)}`);
			} finally {
				s.value = !1;
			}
		}
	}
	async function p(e) {
		if (s.value) return;
		let a = l.value.filter((t) => ce(t, e));
		if (!a.length) return;
		let u = e === "retry" ? "原任务记录和运行日志会保留，废号或无重跑来源的任务会跳过。" : e === "cancel" ? "只取消尚未开始的排队任务。" : e === "delete" ? "任务会从任务中心隐藏，历史审计记录仍会保留。" : "运行中的任务会立即收口，已发出的远端请求证据会保留。";
		if (await i(`确定${d[e]}选中的 ${a.length} 个任务吗？\n\n${u}`)) {
			s.value = !0, c.value = [];
			try {
				let i = a.map((e) => e.id), s = e === "terminate" ? await Be.bulk(e, i, { onAccepted: (e) => {
					r(`终止请求已受理，正在等待结果（命令 ${e.command_id}）`);
				} }) : await Be.bulk(e, i), l = Array.isArray(s.accepted) ? s.accepted : [];
				c.value = (s.skipped || []).map((e) => ({
					id: e.task_id,
					message: e.error || e.message || "操作未接受"
				}));
				let u = Number(s.accepted_count ?? l.length), f = "";
				if (e === "cancel") {
					let e = l.filter((e) => e.state === "cancelled").length, t = l.filter((e) => e.state === "cancelling").length;
					f = `已取消 ${e} 个，取消中 ${t} 个${u - e - t > 0 ? `，已受理 ${u - e - t} 个` : ""}`;
				} else f = `已${d[e]} ${u} 个`;
				let p = new Set(l.map((e) => String(e.task_id)));
				o.value = new Set([...o.value].filter((e) => !p.has(String(e)))), c.value.length && (f += `，跳过 ${c.value.length} 个`), r(f), await t(), n();
			} catch (t) {
				r(t instanceof vt ? t.message : `${d[e]}失败：${t instanceof Error ? t.message : String(t)}`);
			} finally {
				s.value = !1;
			}
		}
	}
	return {
		busy: s,
		skipped: c,
		selectedRows: l,
		counts: u,
		labels: d,
		action: f,
		bulk: p
	};
}
// src/features/tasks/TaskCenter.vue?vue&type=script&setup=true&lang.ts
var so = {
	class: "tc-root",
	"data-list-outer": "",
	"aria-label": "统一任务中心"
}, co = { class: "ui-list tc-workspace" }, lo = {
	class: "ui-list-count tc-count",
	role: "status"
}, uo = {
	class: "tc-target-search",
	role: "search"
}, fo = ["value", "onKeydown"], po = {
	key: 0,
	class: "tc-selection",
	role: "status"
}, mo = {
	key: 1,
	class: "tc-bulk-actions",
	role: "group",
	"aria-label": "选中任务批量操作"
}, ho = ["disabled", "onClick"], go = ["disabled"], _o = ["role"], vo = {
	key: 1,
	class: "tc-skipped-feedback"
}, yo = /* @__PURE__ */ n({
	__name: "TaskCenter",
	props: {
		notify: { type: Function },
		confirm: { type: Function },
		openTeam: { type: Function }
	},
	emits: ["batch", "changed"],
	setup(e, { expose: n, emit: o }) {
		let s = e, c = o, u = ao(), { filters: f, page: p, size: h, pages: g, total: y, items: b, facets: S, selected: T, loading: E, error: D, visible: k, targetDraft: A, activeFilters: j, hasTeamFilter: ee, filterChips: N } = u, I = M(null), L = M(null), { busy: B, skipped: V, selectedRows: te, counts: H, labels: ne, action: re, bulk: ie } = oo({
			list: u,
			refresh: q,
			changed: () => c("changed"),
			notify: (e) => gt(e, void 0, s.notify),
			confirm: s.confirm
		}), U = M(null), ae = M(null);
		d(U, (e) => {
			u.setFacetsVisible(e === "mobile" || Z.some((t) => t.key === e && t.kind === "select"));
		});
		function W() {
			u.clearTargetSearch(), ae.value?.focus();
		}
		function oe() {
			f.team_id && s.openTeam?.({
				view: "detail",
				team_id: f.team_id,
				section: "invitations"
			});
		}
		function G(e, t, n) {
			I.value?.open(e, t, n);
		}
		async function K(e = {}) {
			e.filters && (e.taskId || I.value?.close?.(), u.applyFilters(e.filters)), e.taskId && (Re().catch(() => {}), await t(), G(e.taskId, e.runId, e.stepId));
		}
		function se(e) {
			e && Re().catch(() => {}), e || (U.value = null), u.setVisible(e);
		}
		function ce() {
			I.value?.close();
		}
		async function q(e = {}) {
			k.value && await u.refresh(e);
		}
		function J() {
			q(), c("changed");
		}
		return n({
			open: K,
			refresh: q,
			closeDetail: ce,
			setVisible: se
		}), (e, t) => (r(), z(v, null, [P(C("section", so, [C("div", co, [
			l(ht, { filtered: R(j).length > 0 || R(ee) }, {
				actions: i(() => [
					R(f).team_id ? (r(), z("button", {
						key: 0,
						type: "button",
						class: "ui-button",
						onClick: oe
					}, " 返回该 Team ")) : m("", !0),
					l(qi, {
						"model-value": R(f),
						facets: R(S),
						open: U.value === "mobile",
						"onUpdate:modelValue": R(u).updateFilters,
						"onUpdate:open": t[2] ||= (e) => U.value = e ? "mobile" : null
					}, null, 8, [
						"model-value",
						"facets",
						"open",
						"onUpdate:modelValue"
					]),
					R(j).length || R(ee) ? (r(), z("button", {
						key: 1,
						type: "button",
						class: "ui-link",
						onClick: t[3] ||= (e) => R(u).applyFilters({})
					}, " 清除筛选 ")) : m("", !0),
					C("button", {
						type: "button",
						class: "ui-link tc-reset-columns",
						onClick: t[4] ||= (e) => L.value?.resetColumns()
					}, " 恢复列宽 "),
					C("button", {
						id: "btnRefreshTasksV2",
						type: "button",
						class: "ui-button ui-refresh-button",
						disabled: R(E),
						onClick: t[5] ||= (e) => R(u).refresh()
					}, w(R(E) ? "刷新中…" : "刷新"), 9, go)
				]),
				default: i(() => [
					C("span", lo, w(R(y).toLocaleString()) + " 个任务", 1),
					C("div", uo, [C("input", {
						ref_key: "targetInput",
						ref: ae,
						type: "search",
						value: R(A),
						placeholder: "搜索目标邮箱 / 账号...",
						"aria-label": "搜索任务目标",
						autocomplete: "off",
						onInput: t[0] ||= (e) => R(u).onTargetInput(e.target.value),
						onKeydown: [t[1] ||= _(O((e) => R(u).commitTarget(R(A)), ["prevent"]), ["enter"]), _(O(W, ["prevent"]), ["esc"])]
					}, null, 40, fo), R(A) ? (r(), z("button", {
						key: 0,
						type: "button",
						class: "tc-target-search__clear",
						"aria-label": "清空目标搜索",
						title: "清空目标搜索",
						onClick: W
					}, " × ")) : m("", !0)]),
					R(te).length ? (r(), z("span", po, "已选 " + w(R(te).length) + " 项", 1)) : m("", !0),
					R(te).length ? (r(), z("div", mo, [(r(), z(v, null, a([
						"retry",
						"cancel",
						"terminate",
						"delete"
					], (e) => C("button", {
						key: e,
						type: "button",
						class: x(["ui-button", { "ui-button--danger": e === "delete" || e === "terminate" }]),
						disabled: R(B) || !R(H)[e],
						onClick: (t) => R(ie)(e)
					}, w(R(ne)[e]) + w(R(H)[e] ? `（${R(H)[e]}）` : ""), 11, ho)), 64))])) : m("", !0),
					l(Ge, {
						items: R(N),
						onRemove: R(u).removeFilter
					}, null, 8, ["items", "onRemove"])
				]),
				_: 1
			}, 8, ["filtered"]),
			R(D) && R(b).length || R(V).length ? (r(), z("div", {
				key: 0,
				class: x(["ui-list-feedback tc-feedback", { "is-error": R(D) && R(b).length }]),
				role: R(D) && R(b).length ? "alert" : "status"
			}, [R(D) && R(b).length ? (r(), z(v, { key: 0 }, [C("span", null, w(R(D)), 1), C("button", {
				type: "button",
				class: "ui-link",
				onClick: t[6] ||= (e) => R(u).refresh()
			}, "重试")], 64)) : m("", !0), R(V).length ? (r(), z("div", vo, [C("details", null, [t[11] ||= C("summary", null, "查看跳过原因", -1), C("ul", null, [(r(!0), z(v, null, a(R(V), (e) => (r(), z("li", { key: e.id }, "#" + w(e.id) + "：" + w(e.message), 1))), 128))])]), C("button", {
				type: "button",
				class: "ui-link tc-feedback-dismiss",
				"aria-label": "关闭跳过原因",
				onClick: t[7] ||= (e) => V.value = []
			}, " 关闭 ")])) : m("", !0)], 10, _o)) : m("", !0),
			l(ro, {
				ref_key: "table",
				ref: L,
				filters: R(f),
				facets: R(S),
				"open-filter": U.value,
				"onUpdate:openFilter": t[8] ||= (e) => U.value = e,
				"onUpdate:filters": R(u).updateFilters,
				items: R(b),
				selected: R(T),
				loading: R(E),
				error: R(D),
				busy: R(B),
				onSelect: R(u).toggle,
				onSelectPage: R(u).togglePage,
				onDetail: G,
				onAction: R(re),
				onBatch: t[9] ||= (e, t) => c("batch", e, t),
				onRetry: t[10] ||= (e) => R(u).refresh()
			}, null, 8, [
				"filters",
				"facets",
				"open-filter",
				"onUpdate:filters",
				"items",
				"selected",
				"loading",
				"error",
				"busy",
				"onSelect",
				"onSelectPage",
				"onAction"
			]),
			l(mt, {
				page: R(p),
				size: R(h),
				"onUpdate:page": R(u).setPage,
				"onUpdate:size": R(u).setSize,
				pages: R(g),
				total: R(y),
				busy: R(E)
			}, null, 8, [
				"page",
				"size",
				"onUpdate:page",
				"onUpdate:size",
				"pages",
				"total",
				"busy"
			])
		])], 512), [[F, R(k)]]), l(Vr, {
			ref_key: "detail",
			ref: I,
			onRefresh: J
		}, null, 512)], 64));
	}
});
// src/main.ts
function bo(e, t = {}) {
	return j(yo, t).mount(e);
}
export { bo as mountTaskCenter };
