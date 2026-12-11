import { $ as e, A as t, C as n, F as r, G as i, H as a, K as o, L as s, M as c, N as l, Q as u, R as d, S as f, T as p, U as m, V as h, _ as g, a as _, c as v, d as y, dt as b, f as x, ft as S, g as C, h as w, i as T, it as E, j as D, k as O, l as k, lt as A, m as j, mt as M, n as N, o as ee, ot as P, pt as F, s as te, t as ne, tt as I, v as L, x as R } from "./_plugin-vue_export-helper-DEroNXrJ.js";
import { n as z } from "./time-DOD6oyhP.js";
import { A as B, B as V, C as re, D as H, E as U, F as W, H as ie, I as ae, L as oe, M as se, N as ce, O as le, P as G, R as K, S as q, T as J, V as ue, _ as de, a as fe, b as pe, c as me, d as Y, f as he, g as ge, h as _e, i as ve, j as ye, k as be, l as xe, m as Se, n as Ce, o as we, p as Te, r as Ee, s as De, t as Oe, u as ke, v as Ae, w as je, x as X, y as Me, z as Ne } from "./DiagnosticPanel-D3CTxGPm.js";
import { n as Pe, t as Fe } from "./tasks-CZxXcv3L.js";
import { a as Ie, i as Le, n as Re } from "./taskIds-BlchWwUp.js";
import { t as ze } from "./errorLabels-BBfo7YJe.js";
import { n as Be, r as Z, t as Ve } from "./ListFilterSummary-DYPOWdLS.js";
import { n as He, t as Ue } from "./ColumnResizer-a0P1Gypo.js";
import { t as We } from "./TableState-0Tih13KL.js";
import { C as Ge, E as Ke, O as qe, S as Je, T as Ye, _ as Xe, c as Ze, d as Qe, f as $e, g as et, l as tt, o as nt, p as rt, s as it, v as at, w as ot, x as st } from "./PopoverTrigger-CyZVnFyy.js";
import { t as ct } from "./ListPagination-JnIXFJcm.js";
import { t as lt } from "./ListToolbar-BhIFtclu.js";
import { t as ut } from "./toast-T1KNFB7d.js";
import { n as dt } from "./client-B5R_MNgP.js";
import { t as ft } from "./bulkMutations-3wwPI3-H.js";
// src/features/tasks/detail/readContext.ts
var pt = (e) => e instanceof Error ? e.message : "读取失败，请重试";
// src/features/tasks/detail/useTaskEventStream.ts
function mt(e, t) {
	let { taskId: n, runId: r } = t, i = E([]), a = I(""), o = I(!1), s = I(null), c = I("tail"), l = I(!1), u = I(!1), d = 0, f = !1, p = !1, m = null, h = null;
	function g() {
		f = p = !1, m = null, o.value = !1;
	}
	function _() {
		d += 1, g(), h = null, a.value = "", i.value = [], s.value = null, l.value = u.value = !1, c.value = "tail";
	}
	function v(g = "incremental", _ = !1) {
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
				t.current(v) && y === d && (a.value = pt(e));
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
		loadEvents: v,
		invalidate: g,
		clearRun: _,
		loadedRun: () => h
	};
}
// src/features/tasks/detail/useTaskLogStream.ts
function ht(e, t) {
	let { taskId: n, runId: r, stepFilter: i, tab: o } = t, s = E([]), c = I(""), l = I(!1), u = I(null), d = I("tail"), f = I(!1), p = I(!1), m = I(!0), h = I(null), g = I(null), _ = I(null), v = I(""), y = 0, b = !1, x = !1, S = null, C = null;
	function w() {
		b = x = !1, S = null, l.value = !1;
	}
	function T() {
		y += 1, w(), C = null, c.value = "", s.value = [], u.value = null, f.value = p.value = !1, d.value = "tail", m.value = !0, h.value = g.value = null, _.value = null;
	}
	function D(a = "incremental", o = !1) {
		if (!t.canRead() || !r.value || !n.value) return;
		if (a === "incremental" && b) return x ? (o || (l.value = !0), S || Promise.resolve()) : void 0;
		if (a === "incremental" && p.value || a === "previous" && (!f.value || h.value === null) || a === "next" && !p.value) return;
		let w = t.version(), T = ++y, E = a === "tail" || a === "start" || u.value === null, D = {
			limit: 500,
			...i.value ? { stage: i.value } : {},
			...v.value ? { q: v.value } : {},
			...a === "previous" ? { before: h.value } : a === "start" ? { cursor: 0 } : a !== "tail" && u.value !== null ? { cursor: u.value } : {}
		};
		return b = !0, x = o, o || (l.value = !0), S = (async () => {
			try {
				let i = await e.logs(n.value, r.value, D, t.signal());
				if (!t.current(w) || T !== y) return;
				s.value = E ? i.items : a === "previous" ? [...i.items, ...s.value] : [...s.value, ...i.items], a !== "previous" && (u.value = i.end_cursor ?? i.next_cursor), (E || a === "previous") && (h.value = i.start_cursor ?? (a === "start" ? 0 : null)), g.value = i.size ?? null, _.value = i.unavailable_reason ?? null, C = r.value, (a === "tail" || a === "start") && (d.value = a), a !== "previous" && (p.value = i.has_after ?? i.has_more), (E || a === "previous") && (f.value = i.has_before ?? (d.value === "tail" && i.available)), m.value = i.available, c.value = "";
			} catch (e) {
				t.current(w) && T === y && (c.value = pt(e));
			} finally {
				t.current(w) && T === y && (b = !1, x = !1, S = null, l.value = !1);
			}
		})(), S;
	}
	function O() {
		y += 1, b = x = !1, S = null, l.value = !1, s.value = [], u.value = h.value = null, f.value = p.value = !1, C = null;
	}
	function k(e) {
		return v.value = e.trim(), O(), D("tail");
	}
	return a(i, () => {
		O(), o.value === "logs" && t.canRead() && D("tail");
	}), {
		logs: s,
		logsError: c,
		logsLoading: l,
		logsMode: d,
		logsEarlier: f,
		logsMore: p,
		logsAvailable: m,
		logStartCursor: h,
		logSize: g,
		logUnavailableReason: _,
		logSearch: v,
		searchLogs: k,
		loadLogs: D,
		invalidate: w,
		clearRun: T,
		loadedRun: () => C
	};
}
// src/features/tasks/detail/useTaskDetail.ts
function gt(e = Pe, t = () => {}) {
	let n = I(!1), r = I(!0), i = I(null), a = I(null), o = E(null), s = E(null), c = I("events"), l = I(null), d = I(""), f = I(""), p = I(!1), m = j(() => o.value?.runs || []), h = j(() => m.value.find((e) => Le(e.id, a.value))), g = 0, _ = 0, v = null, y, b = new AbortController(), x = !1;
	function S() {
		y !== void 0 && clearTimeout(y), y = void 0;
	}
	function C() {
		g += 1, b.abort(), b = new AbortController(), v = null, O.invalidate(), k.invalidate(), p.value = !1, S();
	}
	let w = (e) => e === g && n.value, T = () => n.value && r.value && !!i.value, D = {
		taskId: i,
		runId: a,
		canRead: T,
		version: () => g,
		current: w,
		signal: () => b.signal
	}, O = mt(e, D), k = ht(e, {
		...D,
		stepFilter: l,
		tab: c
	}), { events: A, eventsError: M, eventsLoading: N, eventsMode: ee, eventsEarlier: P, eventsMore: F, loadEvents: te } = O, { logs: ne, logsError: L, logsLoading: R, logsMode: z, logsEarlier: B, logsMore: V, logsAvailable: re, logStartCursor: H, logSize: U, logUnavailableReason: W, logSearch: ie, searchLogs: ae, loadLogs: se } = k;
	function ce() {
		S(), T() && (!o.value || oe(o.value)) && (y = setTimeout(() => void q(!0), 2e3));
	}
	function le() {
		O.clearRun(), k.clearRun(), s.value = null, f.value = "";
	}
	async function G(t) {
		if (i.value && a.value) try {
			let n = await e.progress(i.value, a.value, b.signal);
			if (!w(t)) return;
			s.value = n.progress, f.value = "";
		} catch (e) {
			w(t) && (f.value = pt(e));
		}
	}
	function K() {
		return q(!1);
	}
	function q(e) {
		if (!T() || !i.value) return Promise.resolve();
		if (e && o.value || (p.value = !0), v) return v;
		let t = g, n = ++_;
		return v = J(t, n, e).finally(() => {
			w(t) && n === _ && (v = null, p.value = !1, ce());
		}), v;
	}
	async function J(n, r, s) {
		if (i.value) {
			S();
			try {
				let l = await e.detail(i.value, b.signal);
				if (!w(n) || r !== _) return;
				o.value = l.task;
				let u = l.task.runs || [];
				if (a.value && !u.some((e) => Le(e.id, a.value))) {
					le(), d.value = `所选运行 #${a.value} 不存在或已不可用，请选择其他运行。`;
					return;
				}
				let f = a.value || l.task.last_run_id || u.at(-1)?.id || null, p = u.some((e) => Le(e.id, f)) ? f : u.at(-1)?.id || null;
				if (p !== a.value && (le(), a.value = p), d.value = "", a.value) {
					let e = s && Le(O.loadedRun(), a.value), t = s && Le(k.loadedRun(), a.value);
					await Promise.allSettled([
						G(n),
						te("incremental", e),
						...c.value === "logs" ? [se("incremental", t)] : []
					]);
				}
				if (!w(n)) return;
				!oe(l.task) && !x && (x = !0, t());
			} catch (e) {
				w(n) && (d.value = pt(e));
			}
		}
	}
	function ue(e, t, r) {
		return C(), n.value = !0, i.value = Ie(e), a.value = Re(t), o.value = null, d.value = "", c.value = "events", ie.value = "", l.value = r || null, x = !1, le(), K();
	}
	function de() {
		n.value = !1, C();
	}
	function fe(e) {
		if (e = Ie(e), !Le(e, a.value)) return C(), a.value = e, l.value = null, le(), K();
	}
	function pe(e) {
		if (c.value = e, e === "logs") return se();
	}
	function me(e) {
		r.value !== e && (r.value = e, e ? n.value && q(!0) : C());
	}
	return u(de), {
		opened: n,
		taskId: i,
		runId: a,
		task: o,
		runs: m,
		selectedRun: h,
		progress: s,
		events: A,
		logs: ne,
		tab: c,
		stepFilter: l,
		error: d,
		progressError: f,
		eventsError: M,
		logsError: L,
		loading: p,
		eventsLoading: N,
		logsLoading: R,
		eventsMode: ee,
		logsMode: z,
		eventsEarlier: P,
		eventsMore: F,
		logsEarlier: B,
		logsMore: V,
		logsAvailable: re,
		logStartCursor: H,
		logSize: U,
		logUnavailableReason: W,
		logSearch: ie,
		searchLogs: ae,
		open: ue,
		close: de,
		selectRun: fe,
		selectTab: pe,
		setVisible: me,
		refresh: K,
		loadEvents: te,
		loadLogs: se
	};
}
// src/features/tasks/detail/TaskFailure.vue?vue&type=script&setup=true&lang.ts
var _t = {
	key: 1,
	class: "tc-progress-failure tc-task-failure"
}, vt = { key: 0 }, yt = { key: 1 }, bt = {
	key: 2,
	class: "tc-failure-secondary"
}, xt = { key: 3 }, St = { key: 0 }, Ct = { key: 1 }, wt = { key: 2 }, Tt = /* @__PURE__ */ n({
	__name: "TaskFailure",
	props: {
		failure: {},
		execution: {},
		status: {},
		suppressInferredFailure: { type: Boolean }
	},
	emits: ["child"],
	setup(e, { emit: t }) {
		let n = e, i = t, a = j(() => n.failure && Y(n.failure) ? n.failure : null), o = j(() => n.suppressInferredFailure && a.value ? null : n.failure), c = (e) => J(e).replace(/\s+/g, " ").trim(), l = j(() => {
			let e = a.value, t = n.execution;
			if (!n.suppressInferredFailure || !e || !t) return !1;
			let r = c(e.message), i = c(t.error_message), o = c(e.error_info?.display_code || e.error_info?.code), s = c(t.error_info?.display_code || t.error_info?.code);
			if (!(/^SYS-DIAG-/i.test(s) || /_diagnostics_missing$/.test(s)) || !o || o !== s) return !1;
			let l = c(e.error_info?.cause_summary || e.error_info?.summary), u = c(t.error_info?.cause_summary || t.error_info?.summary);
			return l && u && l !== u ? !1 : !i || !!r && i === r;
		}), u = j(() => l.value ? null : n.execution), d = j(() => !!(u.value?.error_message || u.value?.error_info)), f = j(() => (o.value?.country_failures || []).filter((e) => J(e.country).trim())), p = j(() => {
			let e = o.value;
			return e ? f.value.length && !e.error_info?.auto_refresh_at_failed ? `${f.value.length} 个国家查询失败，展开查看具体原因` : he(e) : "";
		}), m = [
			"unknown",
			"complete",
			"result",
			"event",
			"queued"
		], h = j(() => {
			let e = o.value;
			if (!e) return "";
			let t = e.stage?.replace(/_result$/, ""), n = e.error_info?.stage?.replace(/_result$/, ""), r = e.error_info?.auto_refresh_at_failed === !0, i = n === "preflight" && !!e.step_id && e.step_id !== "preflight";
			if (!r && !i && n && !m.includes(n) && n !== t) return V("stage", n);
			let a = e.label ? V("stage", e.label) || e.label : e.step_id ? V("stage", e.step_id) : "阶段记录缺失", s = r ? t && !m.includes(t) && t !== "refresh_token" ? t : n : t, c = s && !m.includes(s) && !(r && [
				"refresh_token",
				"plan_check",
				"plan_request"
			].includes(s)) ? V("stage", s) : "";
			return c && c !== a ? `${a} · ${c}` : a;
		}), _ = j(() => d.value ? W(u.value?.error_info, u.value?.error_message) : ""), v = j(() => {
			if (!o.value || !d.value) return !1;
			let e = o.value, t = e.error_info, r = u.value?.error_info, i = c(e.message), a = c(u.value?.error_message);
			if (i && a && i !== a) return !1;
			if (t?.cause_summary && r?.cause_summary) return c(t.cause_summary) === c(r.cause_summary);
			if (i && a) return i === a;
			let s = c(t?.cause_summary || t?.summary || e.message);
			return !!s && s === c(r?.cause_summary || r?.summary || n.execution?.error_message);
		}), b = j(() => ({
			...o.value ? { failure: o.value } : {},
			...d.value ? { execution: {
				error_message: u.value?.error_message,
				error_info: u.value?.error_info
			} } : {}
		}));
		return (t, n) => e.execution?.diagnostic_state === "ready" || e.execution?.diagnostic_state === "stale" ? (r(), C(Oe, {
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
		])) : o.value || d.value ? (r(), L("details", _t, [
			w("summary", null, [
				o.value ? (r(), L("strong", vt, M(A(Y)(o.value) ? "历史失败位置" : "失败位置") + "：" + M(h.value), 1)) : (r(), L("strong", yt, "执行失败")),
				w("span", null, M(p.value || _.value), 1),
				o.value && d.value && !v.value ? (r(), L("span", bt, "执行错误：" + M(_.value), 1)) : g("", !0),
				u.value?.error_info?.display_code ? (r(), L("small", xt, M(u.value.error_info.display_code), 1)) : g("", !0)
			]),
			f.value.length ? (r(), L("ul", St, [(r(!0), L(y, null, s(f.value, (e, t) => (r(), L("li", { key: t }, M(e.country) + "：" + M(e.summary || "诊断记录不完整"), 1))), 128))])) : g("", !0),
			o.value?.event_id ? (r(), L("p", Ct, "关联事件 " + M(o.value.event_id), 1)) : g("", !0),
			o.value?.reconcile_required || ["request_unknown", "attention_required"].includes(A(J)(e.status)) ? (r(), L("p", wt, "原请求证据已保留")) : g("", !0),
			w("pre", null, M(JSON.stringify(b.value, null, 2)), 1)
		])) : g("", !0);
	}
}), Et = {
	class: "tc-team-child-tasks",
	"aria-label": "Team 子任务执行列表"
}, Dt = { class: "tc-team-child-tasks__heading" }, Ot = {
	key: 0,
	class: "tc-detail-muted"
}, kt = {
	key: 1,
	class: "tc-detail-muted"
}, At = {
	key: 2,
	class: "tc-detail-muted"
}, jt = {
	key: 3,
	class: "tc-team-child-task-list"
}, Mt = { class: "tc-team-child-task__main" }, Nt = { class: "tc-team-child-task__id" }, Pt = { class: "tc-team-child-task__facts" }, Ft = { key: 0 }, It = [
	"disabled",
	"title",
	"aria-label",
	"onClick"
], Lt = {
	key: 0,
	class: "tc-team-child-task__unavailable"
}, Rt = /* @__PURE__ */ n({
	__name: "TeamChildTasks",
	props: {
		children: {},
		parentStatus: {}
	},
	emits: ["child"],
	setup(e, { emit: t }) {
		let n = e, i = t, a = j(() => n.children.map((e) => {
			let t = null;
			try {
				e.task_id != null && e.task_id !== "" && (t = Ie(e.task_id));
			} catch {}
			let n = null;
			try {
				n = Re(e.run_id);
			} catch {}
			return {
				...e,
				task_id: t,
				run_id: n
			};
		})), o = j(() => J(n.parentStatus).toLowerCase()), c = j(() => [
			"success",
			"partial_success",
			"failed",
			"stopped",
			"cancelled",
			"interrupted",
			"deactivated",
			"unsupported"
		].includes(o.value)), l = j(() => {
			let e = a.value.find((e) => [
				"waiting",
				"queued",
				"pending"
			].includes(J(e.status).toLowerCase())), t = J(e?.current_stage).toLowerCase();
			return e?.task_type === "team_member_roles" ? "等待成员角色调整" : e?.task_type === "team_member_leave" ? "等待成员退出" : e?.task_type === "team_invite" || t === "invite" ? "等待发送邀请" : e?.task_type === "team_accept" || [
				"member_auth",
				"accept",
				"member_verify",
				"persist"
			].includes(t) ? "等待成员核验" : "等待子任务";
		}), u = j(() => [
			"waiting",
			"queued",
			"pending",
			"running"
		].includes(o.value) && a.value.some((e) => [
			"waiting",
			"queued",
			"pending"
		].includes(J(e.status).toLowerCase())) ? l.value : o.value === "running" || o.value === "queued" || o.value === "pending" ? "执行中" : Ae(o.value)), d = j(() => Ae(o.value));
		function f(e) {
			return J(e.label).trim() || (e.task_type === "team_invite" ? "发送邀请" : e.task_type === "team_accept" ? "成员认证、接受邀请与保存" : V("task_type", e.task_type));
		}
		function p(e) {
			let t = J(e.current_stage_label).trim();
			if (t) return t;
			let n = J(e.current_stage).trim();
			return n ? V("stage", n) : "—";
		}
		function m(e) {
			if (e.duration_ms != null && Number.isFinite(Number(e.duration_ms))) return ae(e.duration_ms);
			let t = Date.parse(J(e.started_at)), n = Date.parse(J(e.completed_at));
			return Number.isFinite(t) && Number.isFinite(n) && n >= t ? ae(n - t) : "—";
		}
		function h(e) {
			let t = ge(e.error_info), n = Object.keys(t).length ? ze(t) : "", r = J(e.error_message).trim();
			return n && n !== "原因未分类" ? [n, r].filter(Boolean).join(" · ") : r;
		}
		function _(e) {
			return e.available !== !1 && e.task_id != null && e.run_id != null;
		}
		function v(e) {
			return _(e) ? Ae(e.status) : "记录不可用";
		}
		function x(e) {
			e.available !== !1 && e.task_id != null && e.run_id != null && i("child", e.task_id, e.run_id);
		}
		return (e, t) => (r(), L("div", Et, [w("div", Dt, [w("strong", null, M(u.value), 1), w("small", null, "整体状态：" + M(d.value), 1)]), !a.value.length && !c.value ? (r(), L("p", Ot, "等待子任务创建")) : !a.value.length && o.value === "success" ? (r(), L("p", kt, "本次无独立子任务")) : a.value.length ? (r(), L("ul", jt, [(r(!0), L(y, null, s(a.value, (e, n) => (r(), L("li", {
			key: `${String(e.task_type || "child")}:${String(e.task_id ?? "missing-task")}:${String(e.run_id ?? "missing-run")}:${n}`,
			class: b(["tc-team-child-task", `tc-team-child-task--${_(e) ? A(Ne)(e.status) : "neutral"}`])
		}, [
			w("div", Mt, [w("strong", null, M(f(e)), 1), w("span", Nt, [R(M(e.task_id == null ? "任务编号缺失" : `任务 #${e.task_id}`), 1), e.run_id == null ? (r(), L(y, { key: 1 }, [R(" · 运行编号缺失")], 64)) : (r(), L(y, { key: 0 }, [R(" · 运行 #" + M(e.run_id), 1)], 64))])]),
			w("span", { class: b(["tc-team-child-task__status", `tc-team-child-task__status--${_(e) ? A(Ne)(e.status) : "neutral"}`]) }, M(v(e)), 3),
			w("dl", Pt, [
				w("div", null, [t[0] ||= w("dt", null, "当前阶段", -1), w("dd", null, M(p(e)), 1)]),
				w("div", null, [t[1] ||= w("dt", null, "耗时", -1), w("dd", null, M(m(e)), 1)]),
				h(e) ? (r(), L("div", Ft, [t[2] ||= w("dt", null, "失败原因", -1), w("dd", null, M(h(e)), 1)])) : g("", !0)
			]),
			w("button", {
				type: "button",
				disabled: !_(e),
				title: _(e) ? "查看详情" : "子任务记录不可用",
				"aria-label": _(e) ? `查看${f(e)}详情` : "子任务记录不可用",
				onClick: (t) => x(e)
			}, "查看详情", 8, It),
			_(e) ? g("", !0) : (r(), L("small", Lt, "子任务记录不可用"))
		], 2))), 128))])) : (r(), L("p", At, "本次未创建独立子任务"))]));
	}
}), zt = {
	key: 0,
	class: "tc-progress",
	"aria-label": "执行进度"
}, Bt = { class: "tc-progress-heading" }, Vt = ["data-step-count"], Ht = [
	"aria-pressed",
	"title",
	"onClick"
], Ut = { class: "tc-step-meta" }, Wt = { key: 0 }, Gt = {
	key: 0,
	class: "tc-step-deps"
}, Kt = ["aria-label", "onClick"], qt = {
	key: 1,
	class: "tc-detail-muted"
}, Jt = {
	key: 2,
	class: "tc-flow-relations"
}, Yt = { class: "tc-flow-relations__count" }, Xt = { class: "tc-flow-relations__panel" }, Zt = { class: "tc-flow-relations__hint" }, Qt = { class: "tc-flow-relations__grid" }, $t = { class: "tc-flow-relation__head" }, en = { class: "tc-flow-relation__status" }, tn = {
	key: 2,
	class: "tc-child-tasks"
}, nn = ["onClick"], rn = { id: "tc-step-title" }, an = { class: "tc-step-dialog-body" }, on = /* @__PURE__ */ n({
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
		let i = e, o = n, c = j(() => i.taskType === "team_join" || ["team_member_roles", "team_member_leave"].includes(i.taskType || "") && i.progress?.outcome?.is_coordinator === !0), l = j(() => i.progress?.main_steps || []), u = j(() => me(i.progress?.main_steps)), d = j(() => {
			let e = u.value.length;
			return e <= 1 ? 1 : e === 2 ? 2 : e === 3 ? 3 : e === 4 ? 4 : e === 5 ? 5 : e === 6 ? 3 : e <= 8 ? 4 : 5;
		}), p = I(null), m = j(() => l.value.find((e) => X(e) === p.value)), h = I(), _ = null, v = j(() => Me(i.progress?.outcome?.child_tasks).flatMap((e) => {
			try {
				return [{
					...e,
					task_id: Ie(e.task_id),
					run_id: Re(e.run_id),
					task_type: e.task_type,
					status: e.status
				}];
			} catch {
				return [];
			}
		})), x = j(() => i.progress?.outcome?.child_tasks || []), S = j(() => x.value.some((e) => e.available === !0 && e.task_id != null && e.run_id != null)), T = j(() => {
			let e = ge(i.progress?.debug_pause);
			if (e.state === "paused") return `调试暂停 · 等待结束调试${e.paused_at ? ` · ${z(J(e.paused_at))}` : ""}`;
			let t = i.progress?.current;
			if (!t) return "执行阶段";
			let n = t, r = l.value.find((e) => X(e) === J(n.step_id)), a = r ? q(r) : "", o = J(n.label || n.step_id), s = J(n.state).toLowerCase();
			if (s === "success" || s === "skipped") {
				let e = J(n.next_label);
				return e ? `当前：已完成${o} · 正在进入${e}` : `当前：已完成${o} · 正在进入下一阶段`;
			}
			let c = J(n.child_label);
			if (a && c && a !== c) return `当前：${a} · ${c}`;
			let u = c && c !== o ? ` · ${c}` : "";
			return `当前：${o || "执行中"}${u}`;
		}), E = j(() => i.progress?.source === "legacy_derived" ? "历史记录还原" : i.progress?.source === "insufficient_evidence" ? "无细分阶段记录" : "按实际执行顺序与依赖排列");
		function O(e) {
			return [
				q(e),
				De(e),
				...fe(e),
				...we(e).filter((e) => e.label === "过程记录").map((e) => e.value),
				e.reason || e.message,
				"点击筛选事件和日志"
			].filter(Boolean).join(" · ");
		}
		function N(e) {
			return X(e) === i.filter || !!(i.filter && e.raw_stages?.includes(i.filter));
		}
		async function ee(e) {
			_ = document.activeElement instanceof HTMLElement ? document.activeElement : null, p.value = X(e), await t(), h.value?.open || h.value?.showModal();
		}
		function P() {
			h.value?.close(), p.value = null, _?.isConnected && _.focus({ preventScroll: !0 }), _ = null;
		}
		function te(e) {
			let t = h.value?.querySelector(".tc-step-dialog-body");
			!t || e.ctrlKey || e.shiftKey || !e.deltaY || t.contains(e.target) || t.scrollHeight <= t.clientHeight || (e.preventDefault(), t.scrollTop += e.deltaY * (e.deltaMode === 1 ? 16 : e.deltaMode === 2 ? t.clientHeight : 1));
		}
		return a(() => [i.context, i.active], P), D(() => h.value?.close()), (t, n) => e.progress ? (r(), L("section", zt, [
			c.value ? (r(), C(Rt, {
				key: 0,
				children: x.value,
				"parent-status": e.progress.outcome.status,
				onChild: n[0] ||= (e, t) => o("child", e, t)
			}, null, 8, ["children", "parent-status"])) : (r(), L(y, { key: 1 }, [
				w("div", Bt, [w("strong", null, M(T.value), 1), w("small", null, M(E.value), 1)]),
				u.value.length ? (r(), L("ul", {
					key: 0,
					class: "tc-progress-track",
					"data-step-count": u.value.length,
					style: F({ "--tc-step-cols": String(d.value) }),
					"aria-label": "执行阶段，排列不代表固定顺序"
				}, [(r(!0), L(y, null, s(u.value, (e) => (r(), L("li", {
					key: A(X)(e),
					class: b([
						"tc-step",
						`tc-step--${A(re)(e)}`,
						{ "tc-step--selected": N(e) }
					])
				}, [w("button", {
					type: "button",
					class: "tc-step-select",
					"aria-pressed": N(e),
					title: O(e),
					onClick: (t) => o("filter", N(e) ? null : A(X)(e))
				}, [
					n[4] ||= w("span", {
						class: "tc-step-dot",
						"aria-hidden": "true"
					}, null, -1),
					w("strong", null, M(A(q)(e)), 1),
					w("span", Ut, [
						R(M(A(De)(e)), 1),
						A(pe)(e) == null ? g("", !0) : (r(), L("small", Wt, " · " + M(A(ae)(A(pe)(e))), 1)),
						(r(!0), L(y, null, s(A(fe)(e), (e) => (r(), L("small", { key: e }, " · " + M(e), 1))), 128))
					]),
					A(ve)(e, l.value).length ? (r(), L("span", Gt, [(r(!0), L(y, null, s(A(ve)(e, l.value), (e) => (r(), L("em", {
						key: e,
						class: "tc-step-dep-chip"
					}, M(e), 1))), 128))])) : g("", !0)
				], 8, Ht), w("button", {
					type: "button",
					class: "tc-step-inspect",
					"aria-label": `查看${A(q)(e)}的时间、阶段事件与子步骤`,
					title: "查看阶段关系与证据",
					"aria-haspopup": "dialog",
					onClick: (t) => ee(e)
				}, [...n[5] ||= [w("svg", {
					viewBox: "0 0 16 16",
					width: "14",
					height: "14",
					"aria-hidden": "true"
				}, [w("circle", {
					cx: "8",
					cy: "8",
					r: "5.5",
					fill: "none",
					stroke: "currentColor"
				}), w("path", {
					d: "M8 7v4M8 4.5v1",
					stroke: "currentColor",
					"stroke-width": "1.5"
				})], -1)]], 8, Kt)], 2))), 128))], 12, Vt)) : (r(), L("p", qt, "此运行没有完整步骤快照，可继续查看事件、日志和诊断资源。")),
				l.value.length ? (r(), L("details", Jt, [w("summary", null, [n[6] ||= w("span", { class: "tc-flow-relations__title" }, "依赖与完整阶段记录", -1), w("span", Yt, M(l.value.length) + " 个阶段", 1)]), w("div", Xt, [w("p", Zt, M(e.progress.structure?.parallelism === "explicit" ? "并行分组来自执行记录；依赖关系单独显示。" : "已记录的阶段按首次出现时间排列；未记录的并行关系不作推断。"), 1), w("div", Qt, [(r(!0), L(y, null, s(l.value, (e) => (r(), L("div", {
					key: A(X)(e),
					class: "tc-flow-relation"
				}, [w("div", $t, [w("strong", null, M(A(q)(e)), 1), w("span", en, M(A(De)(e)), 1)]), f(Ee, {
					step: e,
					siblings: l.value
				}, null, 8, ["step", "siblings"])]))), 128))])])])) : g("", !0)
			], 64)),
			f(Tt, {
				failure: e.progress.failure,
				execution: {
					...e.execution,
					diagnostic: e.progress.diagnostic,
					diagnostic_state: e.progress.diagnostic_state,
					diagnostic_revision: e.progress.diagnostic_revision
				},
				status: e.progress.outcome.status,
				"suppress-inferred-failure": c.value && S.value,
				onChild: n[1] ||= (e, t) => o("child", e, t)
			}, null, 8, [
				"failure",
				"execution",
				"status",
				"suppress-inferred-failure"
			]),
			!c.value && v.value.length ? (r(), L("div", tn, [n[7] ||= w("strong", null, "独立子任务", -1), (r(!0), L(y, null, s(v.value, (e) => (r(), L("button", {
				key: e.task_id,
				type: "button",
				onClick: (t) => o("child", e.task_id, e.run_id)
			}, M(A(V)("task_type", A(J)(e.task_type))) + " #" + M(e.task_id) + " · " + M(A(Ae)(e.status)), 9, nn))), 128))])) : g("", !0),
			w("dialog", {
				ref_key: "inspector",
				ref: h,
				class: "tc-step-dialog",
				"aria-labelledby": "tc-step-title",
				onCancel: k(P, ["prevent"]),
				onClose: n[2] ||= (e) => p.value = null,
				onWheel: k(te, ["stop"]),
				onClick: n[3] ||= (e) => {
					e.target === h.value && P();
				}
			}, [w("header", null, [w("h3", rn, M(m.value ? A(q)(m.value) : "步骤详情"), 1), w("button", {
				type: "button",
				autofocus: "",
				onClick: P
			}, "关闭")]), w("div", an, [m.value ? (r(), C(Ce, {
				key: 0,
				step: m.value,
				siblings: l.value
			}, null, 8, ["step", "siblings"])) : g("", !0)])], 544)
		])) : g("", !0);
	}
}), sn = { class: "tc-detail-header" }, cn = { id: "tc-detail-title" }, ln = { key: 0 }, un = ["title"], dn = {
	key: 1,
	class: "tc-detail-run"
}, fn = ["value", "disabled"], pn = ["value"], mn = {
	key: 1,
	value: ""
}, hn = ["value"], gn = { class: "tc-detail-header-actions" }, _n = ["disabled"], vn = {
	key: 0,
	class: "tc-detail-error",
	role: "alert"
}, yn = { key: 0 }, bn = ["disabled"], xn = {
	key: 1,
	class: "tc-detail-empty",
	role: "status"
}, Sn = {
	key: 0,
	class: "tc-detail-notice"
}, Cn = {
	key: 1,
	class: "tc-detail-notice"
}, wn = {
	key: 3,
	class: "tc-detail-error",
	role: "status"
}, Tn = { class: "tc-detail-view-toolbar" }, En = [
	"id",
	"data-detail-tab",
	"aria-selected",
	"aria-controls",
	"tabindex",
	"onClick"
], Dn = {
	key: 0,
	class: "tc-detail-read-toolbar"
}, On = ["aria-pressed", "disabled"], kn = ["aria-pressed", "disabled"], An = {
	id: "tc-detail-panel-events",
	role: "tabpanel",
	"aria-labelledby": "tc-detail-tab-events",
	tabindex: "0"
}, jn = {
	key: 0,
	class: "tc-detail-error",
	role: "alert"
}, Mn = ["disabled"], Nn = {
	key: 1,
	class: "tc-detail-notice"
}, Pn = {
	key: 2,
	class: "tc-detail-empty",
	role: "status"
}, Fn = { class: "tc-event-meta" }, In = ["data-level"], Ln = { class: "tc-event-stage" }, Rn = {
	key: 0,
	class: "tc-event-step"
}, zn = ["data-state"], Bn = { class: "tc-event-id" }, Vn = {
	key: 0,
	class: "tc-technical"
}, Hn = ["disabled"], Un = {
	id: "tc-detail-panel-logs",
	role: "tabpanel",
	"aria-labelledby": "tc-detail-tab-logs",
	tabindex: "0"
}, Wn = {
	key: 0,
	class: "tc-detail-error",
	role: "alert"
}, Gn = ["disabled"], Kn = { class: "tc-log-toolbar" }, qn = ["disabled"], Jn = ["disabled"], Yn = ["disabled"], Xn = {
	class: "tc-log-view",
	role: "group",
	"aria-label": "日志显示方式"
}, Zn = ["aria-pressed"], Qn = ["aria-pressed"], $n = ["href"], er = ["href"], tr = { key: 2 }, nr = {
	key: 1,
	class: "tc-detail-notice"
}, rr = {
	key: 2,
	class: "tc-detail-notice",
	role: "status"
}, ir = ["disabled"], ar = {
	key: 4,
	class: "tc-detail-notice"
}, or = {
	key: 5,
	class: "tc-detail-empty",
	role: "status"
}, sr = ["data-level"], cr = { class: "tc-event-meta" }, lr = ["data-level"], ur = { class: "tc-log-stage" }, dr = { key: 0 }, fr = {
	key: 0,
	class: "tc-log-raw"
}, pr = {
	key: 1,
	class: "tc-log-message"
}, mr = {
	key: 2,
	class: "tc-log-truncation"
}, hr = {
	key: 3,
	class: "tc-technical"
}, gr = ["disabled"], _r = {
	id: "tc-detail-panel-artifacts",
	role: "tabpanel",
	"aria-labelledby": "tc-detail-tab-artifacts",
	tabindex: "0"
}, vr = {
	key: 0,
	class: "tc-artifact"
}, yr = { key: 0 }, br = { class: "tc-artifact-links" }, xr = ["href"], Sr = ["href"], Cr = ["href"], wr = {
	key: 1,
	class: "tc-detail-empty"
}, Tr = {
	key: 2,
	class: "tc-technical"
}, Er = { class: "tc-detail-footer" }, Dr = {
	key: 1,
	role: "status"
}, Or = /* @__PURE__ */ n({
	__name: "TaskDetail",
	emits: ["close", "refresh"],
	setup(e, { expose: n, emit: i }) {
		let l = i, u = gt(void 0, () => l("refresh")), { opened: d, taskId: p, runId: m, task: h, runs: _, selectedRun: v, progress: S, events: T, logs: E, tab: O, stepFilter: N, error: P, progressError: F, eventsError: ne, logsError: B, loading: re, eventsLoading: H, logsLoading: U, eventsMode: W, logsMode: ie, eventsEarlier: oe, eventsMore: se, logsEarlier: ce, logsMore: le, logsAvailable: G, logStartCursor: K, logSize: ue, logUnavailableReason: fe, logSearch: pe } = u, me = I(), Y = I(), he = I(0), _e = I("text"), ve = I(""), be = Intl.DateTimeFormat().resolvedOptions().timeZone, Ce = [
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
		], we = j(() => S.value?.main_steps || []), Ee = j(() => we.value.find((e) => X(e) === N.value || !!(N.value && e.raw_stages?.includes(N.value)))), De = j(() => de(T.value.filter((e) => Te(e, N.value, we.value)))), Oe = j(() => E.value), Me = (e) => p.value && m.value ? Pe.logDownloadUrl(p.value, m.value, e, {
			stage: N.value || void 0,
			q: pe.value || void 0
		}) : "", Fe = j(() => ({
			not_configured: "此运行没有保存日志文件",
			file_missing: "日志文件已不存在，历史内容可能未采集或已被清理",
			path_rejected: "日志文件路径不可用",
			read_failed: "日志文件暂时无法读取",
			incomplete_last_line: "日志文件末尾有尚未完整保存的记录；其余完整内容可正常阅读"
		})[fe.value || ""] || "当前 Run 没有可用运行日志，可查看事件时间线"), Ie = j(() => De.value.map((e) => {
			let t = ke(e), n = Se(e.detail);
			return {
				event: e,
				state: t,
				timestamp: z(e.created_at),
				stageLabel: e.stage_label || V("stage", e.stage),
				association: Ye(e),
				stateLabel: t ? Ae(t) : "记录",
				detailJson: n ? JSON.stringify(n, null, 2) : null
			};
		})), Re = /* @__PURE__ */ new WeakMap(), ze = 0, Be = j(() => Oe.value.map((e) => {
			Re.has(e) || Re.set(e, ++ze);
			let t = Se(e.fields);
			return {
				item: e,
				key: Re.get(e),
				timestamp: e.ts ? z(e.ts) : "时间缺失",
				detailJson: t ? JSON.stringify(t, null, 2) : null,
				rawJson: JSON.stringify(e, null, 2)
			};
		})), Z = j(() => m.value ? v.value : h.value), Ve = j(() => h.value?.email_snapshot || h.value?.email || (h.value?.account_id ? `账号 #${h.value.account_id}` : h.value?.target_id || "执行记录与诊断")), He = j(() => (h.value?.resources || []).filter((e) => !m.value || Le(e.run_id, m.value))), Ue = j(() => v.value?.debug_artifacts), We = j(() => ge(v.value?.debug_pause || S.value?.debug_pause)), Ge = null, Ke = !1, qe = 0, Je = () => JSON.stringify([
			p.value,
			m.value,
			O.value,
			N.value,
			pe.value
		]);
		function Ye(e) {
			let t = ge(e.detail), n = J(e.main_step_id || t.main_step_id), r = J(e.raw_stage || t.raw_stage || e.stage), i = we.value.filter((e) => n ? X(e) === n : e.raw_stages?.includes(r));
			if (i.length !== 1) {
				let t = J(e.event_id || e.id);
				if (t) {
					let e = we.value.filter((e) => je(e.event_ids).includes(t));
					e.length === 1 && (i = e);
				}
			}
			if (i.length !== 1 && (r === "nested_live_check" || (r === "remote_request" || r === "reconcile") && J(t.action) === "token_refresh")) {
				let e = we.value.find((e) => X(e) === "refresh_token") || we.value.find((e) => X(e) === "access_token") || we.value.find((e) => X(e) === "authenticate");
				if (e) return q(e);
			}
			return i.length !== 1 && (r === "queued" || J(e.event_type).startsWith("run.")) ? "运行状态" : i.length === 1 ? q(i[0]) : "未关联步骤";
		}
		function Xe() {
			d.value && (qe += 1, Ke = !1, u.close(), Ge?.isConnected && Ge.focus({ preventScroll: !0 }), Ge = null, l("close"));
		}
		function Ze() {
			me.value?.close(), Xe();
		}
		async function Qe(e, n, r) {
			d.value || (Ge = document.activeElement instanceof HTMLElement ? document.activeElement : null), he.value = 0, u.setVisible(!document.hidden);
			let i = u.open(e, n, r);
			return await t(), !me.value?.open && d.value && me.value?.showModal(), i;
		}
		function $e(e) {
			e || (qe += 1, Ke = !1), u.setVisible(e);
		}
		function et() {
			$e(!document.hidden);
		}
		function tt(e) {
			he.value = 0, u.selectRun(e.target.value);
		}
		async function nt(e) {
			he.value = 0, await u.selectTab(e), await t(), Y.value && (Y.value.scrollTop = 0);
		}
		function rt(e) {
			if (![
				"ArrowLeft",
				"ArrowRight",
				"Home",
				"End"
			].includes(e.key)) return;
			let t = Ce.findIndex((e) => e.id === O.value), n = e.key === "Home" ? 0 : e.key === "End" ? Ce.length - 1 : (t + (e.key === "ArrowRight" ? 1 : -1) + Ce.length) % Ce.length;
			e.preventDefault(), nt(Ce[n].id), e.currentTarget.querySelector(`[data-detail-tab="${Ce[n].id}"]`)?.focus();
		}
		async function it(e) {
			let n = ++qe, r = Je();
			Ke = !0;
			let i = Y.value?.scrollHeight || 0, a = Y.value?.scrollTop || 0;
			O.value === "events" && e !== "previous" ? await u.loadEvents(e) : await u.loadLogs(e), await t(), n === qe && r === Je() && (Y.value && e === "previous" ? Y.value.scrollTop = a + Y.value.scrollHeight - i : Y.value && e !== "next" && (Y.value.scrollTop = e === "tail" ? Y.value.scrollHeight : 0), he.value = 0, Ke = !1);
		}
		function at() {
			Y.value && (Y.value.scrollTop = Y.value.scrollHeight), he.value = 0;
		}
		function ot(e) {
			let t = Y.value;
			me.value && me.value.scrollHeight > me.value.clientHeight + 1 || e.defaultPrevented || e.target instanceof Element && e.target.closest(".tc-step-dialog") || !t || e.ctrlKey || e.shiftKey || t.contains(e.target) || !e.deltaY || t.scrollHeight <= t.clientHeight || (e.preventDefault(), t.scrollTop += e.deltaY * (e.deltaMode === 1 ? 16 : e.deltaMode === 2 ? t.clientHeight : 1));
		}
		return a([T, E], async ([e, n], [r, i]) => {
			if (Ke) return;
			let a = Y.value, o = !a || a.scrollTop + a.clientHeight >= a.scrollHeight - 40, s = O.value === "events" ? e.length - r.length : O.value === "logs" ? n.length - i.length : 0;
			s <= 0 || (await t(), o ? at() : he.value += s);
		}), a([
			p,
			m,
			O,
			N,
			pe
		], () => {
			qe += 1, Ke = !1;
		}), a(pe, (e) => {
			ve.value = e;
		}), a(N, () => {
			he.value = 0, Y.value && (Y.value.scrollTop = 0);
		}), c(() => {
			et(), document.addEventListener("visibilitychange", et);
		}), D(() => {
			qe += 1, document.removeEventListener("visibilitychange", et), me.value?.close();
		}), n({
			open: Qe,
			close: Ze,
			setVisible: $e
		}), (e, t) => (r(), C(x, { to: "body" }, [w("dialog", {
			ref_key: "dialog",
			ref: me,
			class: "tc-detail-dialog",
			"aria-labelledby": "tc-detail-title",
			onCancel: k(Ze, ["prevent"]),
			onClose: Xe,
			onWheel: ot
		}, [
			w("header", sn, [
				w("h2", cn, [R("任务 #" + M(A(p)) + " ", 1), A(h) ? (r(), L("span", ln, M(A(V)("task_type", A(h).task_type)), 1)) : g("", !0)]),
				w("span", {
					class: "tc-detail-target",
					title: String(Ve.value),
					tabindex: "0"
				}, M(Ve.value), 9, un),
				Z.value ? (r(), L("div", {
					key: 0,
					class: b(["tc-detail-status", `tc-detail-status--${A(Ne)(Z.value.status)}`])
				}, [w("strong", null, M(A(V)("status", Z.value.status)), 1), w("span", null, "耗时 " + M(A(ae)(Z.value.duration_ms)), 1)], 2)) : g("", !0),
				A(h) ? (r(), L("label", dn, [t[16] ||= w("span", null, "运行", -1), w("select", {
					value: A(m) || "",
					"aria-label": "选择执行实例",
					disabled: A(_).length < 2 && (!A(m) || !!A(v)),
					onChange: tt
				}, [A(m) && !A(v) ? (r(), L("option", {
					key: 0,
					value: A(m),
					disabled: ""
				}, "运行 #" + M(A(m)) + " 不可用", 9, pn)) : A(_).length ? g("", !0) : (r(), L("option", mn, "暂无运行")), (r(!0), L(y, null, s(A(_), (e) => (r(), L("option", {
					key: e.id,
					value: e.id
				}, "第 " + M(e.run_no || "—") + " 次 · " + M(A(V)("status", e.status)), 9, hn))), 128))], 40, fn)])) : g("", !0),
				w("div", gn, [w("button", {
					type: "button",
					class: "ui-refresh-button",
					disabled: A(re),
					onClick: t[0] ||= (...e) => A(u).refresh && A(u).refresh(...e)
				}, M(A(re) ? "刷新中…" : "刷新"), 9, _n), w("button", {
					type: "button",
					autofocus: "",
					"aria-label": "关闭任务详情",
					onClick: Ze
				}, "关闭")])
			]),
			A(P) ? (r(), L("div", vn, [
				R("读取任务失败：" + M(A(P)), 1),
				A(h) ? (r(), L("span", yn, "。保留上次已读取的记录。")) : g("", !0),
				w("button", {
					type: "button",
					disabled: A(re),
					onClick: t[1] ||= (...e) => A(u).refresh && A(u).refresh(...e)
				}, "重试", 8, bn)
			])) : g("", !0),
			A(re) && !A(h) ? (r(), L("div", xn, "正在读取任务详情…")) : g("", !0),
			A(h) ? (r(), L(y, { key: 2 }, [
				Z.value?.status === "queued" ? (r(), L("p", Sn, M(A(ye)(Z.value)), 1)) : g("", !0),
				We.value.state === "paused" ? (r(), L("p", Cn, [t[17] ||= R("调试暂停，等待结束调试。", -1), We.value.hold_until ? (r(), L(y, { key: 0 }, [R("保留至 " + M(A(z)(We.value.hold_until)) + "。", 1)], 64)) : g("", !0)])) : g("", !0),
				A(S) ? g("", !0) : (r(), C(Tt, {
					key: 2,
					execution: Z.value,
					status: Z.value?.status,
					onChild: Qe
				}, null, 8, ["execution", "status"])),
				f(on, {
					progress: A(S),
					"task-type": A(h)?.task_type,
					execution: Z.value,
					filter: A(N),
					active: A(d),
					context: `${A(p)}:${A(m)}`,
					onFilter: t[2] ||= (e) => N.value = e,
					onChild: Qe
				}, null, 8, [
					"progress",
					"task-type",
					"execution",
					"filter",
					"active",
					"context"
				]),
				A(F) ? (r(), L("p", wn, [R("进度读取失败：" + M(A(F)), 1), A(S) ? (r(), L(y, { key: 0 }, [R("；保留上次快照")], 64)) : g("", !0)])) : g("", !0),
				w("div", Tn, [
					w("div", {
						class: "tc-detail-tabs",
						role: "tablist",
						"aria-label": "任务详情视图",
						onKeydown: rt
					}, [(r(), L(y, null, s(Ce, (e) => w("button", {
						id: `tc-detail-tab-${e.id}`,
						key: e.id,
						type: "button",
						role: "tab",
						"data-detail-tab": e.id,
						"aria-selected": A(O) === e.id,
						"aria-controls": `tc-detail-panel-${e.id}`,
						tabindex: A(O) === e.id ? 0 : -1,
						onClick: (t) => nt(e.id)
					}, M(e.label), 9, En)), 64))], 32),
					w("div", { class: b(["tc-detail-filter", { "is-active": !!A(N) }]) }, [w("span", null, [t[18] ||= R("当前查看：", -1), w("strong", null, M(Ee.value ? A(q)(Ee.value) : A(N) || "全流程"), 1)]), A(N) ? (r(), L("button", {
						key: 0,
						type: "button",
						onClick: t[3] ||= (e) => N.value = null
					}, "清除步骤筛选")) : g("", !0)], 2),
					A(O) === "artifacts" ? g("", !0) : (r(), L("div", Dn, [w("button", {
						type: "button",
						"aria-pressed": (A(O) === "events" ? A(W) : A(ie)) === "start",
						disabled: A(H) || A(U) || !A(m),
						onClick: t[4] ||= (e) => it("start")
					}, "从头加载", 8, On), w("button", {
						type: "button",
						"aria-pressed": (A(O) === "events" ? A(W) : A(ie)) === "tail",
						disabled: A(H) || A(U) || !A(m),
						onClick: t[5] ||= (e) => it("tail")
					}, "最近记录", 8, kn)]))
				]),
				w("div", {
					ref_key: "scroller",
					ref: Y,
					class: "tc-detail-content"
				}, [
					o(w("section", An, [
						A(ne) ? (r(), L("p", jn, [R("事件读取失败：" + M(A(ne)), 1), w("button", {
							type: "button",
							disabled: A(H),
							onClick: t[6] ||= (e) => A(u).loadEvents()
						}, "重试", 8, Mn)])) : g("", !0),
						A(oe) ? (r(), L("p", Nn, "当前展示最近记录；更早历史可通过“从头加载”读取。")) : g("", !0),
						De.value.length ? g("", !0) : (r(), L("div", Pn, M(A(H) ? "正在读取事件…" : A(N) ? "当前步骤暂无关联事件" : "此运行暂无事件"), 1)),
						(r(!0), L(y, null, s(Ie.value, (e) => (r(), L("article", {
							key: e.event.id,
							class: b(["tc-event", {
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
							w("div", Fn, [
								w("time", null, M(e.timestamp), 1),
								w("span", {
									class: "tc-event-level",
									"data-level": (e.event.level || "INFO").toUpperCase()
								}, M(e.event.level || "INFO"), 9, In),
								w("strong", Ln, M(e.stageLabel), 1),
								e.association ? (r(), L("span", Rn, M(e.association), 1)) : g("", !0),
								w("span", {
									class: "tc-event-state",
									"data-state": e.state || "info"
								}, M(e.stateLabel), 9, zn),
								w("small", Bn, "事件 " + M(e.event.event_id || e.event.id), 1)
							]),
							w("p", null, M(e.event.message || "—"), 1),
							e.detailJson ? (r(), L("details", Vn, [t[19] ||= w("summary", null, "技术详情", -1), w("pre", null, M(e.detailJson), 1)])) : g("", !0)
						], 2))), 128)),
						A(se) ? (r(), L("button", {
							key: 3,
							class: "tc-load-more",
							type: "button",
							disabled: A(H),
							onClick: t[7] ||= (e) => it("next")
						}, M(A(H) ? "正在读取…" : "继续加载后续事件"), 9, Hn)) : g("", !0)
					], 512), [[te, A(O) === "events"]]),
					o(w("section", Un, [
						A(B) ? (r(), L("p", Wn, [R("日志读取失败：" + M(A(B)), 1), w("button", {
							type: "button",
							disabled: A(U),
							onClick: t[8] ||= (e) => A(u).loadLogs()
						}, "重试", 8, Gn)])) : g("", !0),
						w("div", Kn, [w("form", {
							class: "tc-log-search",
							role: "search",
							onSubmit: t[11] ||= k((e) => A(u).searchLogs(ve.value), ["prevent"])
						}, [
							o(w("input", {
								"onUpdate:modelValue": t[9] ||= (e) => ve.value = e,
								type: "search",
								"aria-label": "搜索本次运行完整日志",
								maxlength: "1000",
								placeholder: "搜索本次运行全部已保存日志",
								disabled: !A(G)
							}, null, 8, qn), [[ee, ve.value]]),
							w("button", {
								type: "submit",
								disabled: A(U) || !A(G)
							}, "搜索全文", 8, Jn),
							A(pe) ? (r(), L("button", {
								key: 0,
								type: "button",
								disabled: A(U),
								onClick: t[10] ||= (e) => A(u).searchLogs("")
							}, "清除搜索", 8, Yn)) : g("", !0)
						], 32), w("div", Xn, [
							w("button", {
								type: "button",
								"aria-pressed": _e.value === "text",
								onClick: t[12] ||= (e) => _e.value = "text"
							}, "文本", 8, Zn),
							w("button", {
								type: "button",
								"aria-label": "查看原始日志记录",
								"aria-pressed": _e.value === "raw",
								onClick: t[13] ||= (e) => _e.value = "raw"
							}, "原始记录", 8, Qn),
							A(G) && A(m) && !A(fe) ? (r(), L("a", {
								key: 0,
								href: Me("text"),
								download: ""
							}, "下载文本", 8, $n)) : g("", !0),
							A(G) && A(m) && !A(fe) ? (r(), L("a", {
								key: 1,
								href: Me("jsonl"),
								download: ""
							}, "下载 JSONL", 8, er)) : g("", !0),
							A(G) && A(fe) ? (r(), L("small", tr, "末条记录保存完整后可下载")) : g("", !0)
						])]),
						A(G) ? (r(), L("p", nr, [
							R("已加载 " + M(A(E).length) + " 条", 1),
							A(ue) == null ? g("", !0) : (r(), L(y, { key: 0 }, [R(" · 文件 " + M((A(ue) / 1024).toFixed(1)) + " KB", 1)], 64)),
							A(K) == null ? g("", !0) : (r(), L(y, { key: 1 }, [R(" · 起始字节 " + M(A(K)), 1)], 64)),
							t[20] ||= R("。", -1),
							A(pe) || A(N) ? (r(), L(y, { key: 2 }, [R("当前条件覆盖本次运行全部已保存日志。")], 64)) : (r(), L(y, { key: 3 }, [R("下载可获取本次运行全部已保存内容。")], 64))
						])) : g("", !0),
						A(G) && A(fe) ? (r(), L("p", rr, M(Fe.value), 1)) : g("", !0),
						A(ce) && A(K) != null ? (r(), L("button", {
							key: 3,
							class: "tc-load-more",
							type: "button",
							disabled: A(U),
							onClick: t[14] ||= (e) => it("previous")
						}, "加载更早日志", 8, ir)) : A(ce) ? (r(), L("p", ar, "当前为最近记录；更早内容可从头加载。")) : g("", !0),
						Oe.value.length ? g("", !0) : (r(), L("div", or, M(A(U) ? "正在读取运行日志…" : A(G) ? A(pe) || A(N) ? "本次运行全部已保存日志中没有匹配记录" : "此运行暂无日志" : Fe.value), 1)),
						(r(!0), L(y, null, s(Be.value, (e) => (r(), L("article", {
							key: e.key,
							class: "tc-log-line",
							"data-level": (e.item.level || "INFO").toUpperCase()
						}, [
							w("div", cr, [
								w("time", null, M(e.timestamp), 1),
								w("strong", {
									class: "tc-log-level",
									"data-level": (e.item.level || "INFO").toUpperCase()
								}, M(e.item.level || "INFO"), 9, lr),
								w("span", ur, M(e.item.stage_label || e.item.stage || "未关联步骤"), 1),
								e.item.parts && e.item.parts > 1 ? (r(), L("small", dr, "长内容 " + M(e.item.part) + "/" + M(e.item.parts), 1)) : g("", !0)
							]),
							_e.value === "raw" ? (r(), L("pre", fr, M(e.rawJson), 1)) : (r(), L("pre", pr, M(e.item.message), 1)),
							e.item.truncations?.length ? (r(), L("p", mr, "部分技术字段保存时受到大小限制，请查看原始记录中的截断说明。")) : g("", !0),
							_e.value === "text" && e.detailJson ? (r(), L("details", hr, [t[21] ||= w("summary", null, "技术详情", -1), w("pre", null, M(e.detailJson), 1)])) : g("", !0)
						], 8, sr))), 128)),
						A(le) ? (r(), L("button", {
							key: 6,
							class: "tc-load-more",
							type: "button",
							disabled: A(U),
							onClick: t[15] ||= (e) => it("next")
						}, M(A(U) ? "正在读取…" : "继续加载后续日志"), 9, gr)) : g("", !0)
					], 512), [[te, A(O) === "logs"]]),
					o(w("section", _r, [
						Ue.value?.available ? (r(), L("article", vr, [
							t[22] ||= w("h3", null, "Roxy 刷新调试", -1),
							w("p", null, M(Ue.value.state === "recording" ? "正在抓包" : "诊断已保存") + " · 请求 " + M(A(ge)(Ue.value.summary).request_count || 0) + " 条", 1),
							A(v)?.result_summary?.debug_browser_kept === !0 ? (r(), L("p", yr, "失败窗口已保留，可在 Roxy 中查看。")) : g("", !0),
							w("div", br, [
								A(xe)(Ue.value.har_url) ? (r(), L("a", {
									key: 0,
									href: A(xe)(Ue.value.har_url),
									download: ""
								}, "下载 HAR", 8, xr)) : g("", !0),
								A(xe)(Ue.value.page_state_url) ? (r(), L("a", {
									key: 1,
									href: A(xe)(Ue.value.page_state_url),
									download: ""
								}, "下载页面现场", 8, Sr)) : g("", !0),
								A(xe)(Ue.value.screenshot_url) ? (r(), L("a", {
									key: 2,
									href: A(xe)(Ue.value.screenshot_url),
									target: "_blank",
									rel: "noopener"
								}, "查看失败截图", 8, Cr)) : g("", !0)
							])
						])) : g("", !0),
						(r(!0), L(y, null, s(He.value, (e, t) => (r(), L("article", {
							key: A(J)(e.id) || t,
							class: "tc-artifact"
						}, [
							w("h3", null, M(e.resource_type || "运行资源"), 1),
							w("p", null, M(e.provider || e.state || "—"), 1),
							w("small", null, M(A(z)(e.acquired_at || e.created_at)), 1)
						]))), 128)),
						!Ue.value?.available && !He.value.length ? (r(), L("div", wr, "当前 Run 没有诊断资源或产物")) : g("", !0),
						Z.value?.result_summary ? (r(), L("details", Tr, [t[23] ||= w("summary", null, "执行结果字段", -1), w("pre", null, M(JSON.stringify(Z.value.result_summary, null, 2)), 1)])) : g("", !0)
					], 512), [[te, A(O) === "artifacts"]])
				], 512),
				w("footer", Er, [w("small", null, "时间按浏览器时区显示 · " + M(A(be)), 1), he.value && A(O) !== "artifacts" ? (r(), L("button", {
					key: 0,
					type: "button",
					onClick: at
				}, "有 " + M(he.value) + " 条新记录，回到底部", 1)) : A(re) || A(H) || A(U) ? (r(), L("small", Dr, "正在同步记录…")) : g("", !0)])
			], 64)) : g("", !0)
		], 544)]));
	}
});
// ../../../../../code/personal/gpt/turb-gpt-free-register/frontend/node_modules/reka-ui/dist/shared/useGraceArea.js
function kr(e, t) {
	let n = ot(!1, 300);
	Ke(() => {
		n.value = !1;
	});
	let r = I(null), i = Ge();
	function a() {
		r.value = null, n.value = !1;
	}
	function o(e, t) {
		if (!t) return;
		let i = e.currentTarget, a = {
			x: e.clientX,
			y: e.clientY
		}, o = jr(a, Ar(a, i.getBoundingClientRect()), 1), s = Mr(t.getBoundingClientRect()), c = Pr([...o, ...s]);
		r.value = c, n.value = !0;
	}
	return m((n) => {
		if (e.value && t.value) {
			let r = e.value, i = t.value, a = (e) => o(e, i), s = (e) => o(e, r);
			r.addEventListener("pointerleave", a), i.addEventListener("pointerleave", s), n(() => {
				r.removeEventListener("pointerleave", a), i.removeEventListener("pointerleave", s);
			});
		}
	}), m((n) => {
		if (r.value) {
			let o = (n) => {
				if (!r.value || !(n.target instanceof Element)) return;
				let o = n.target, s = {
					x: n.clientX,
					y: n.clientY
				}, c = e.value?.contains(o) || t.value?.contains(o), l = !Nr(s, r.value), u = !!o.closest("[data-grace-area-trigger]");
				c ? a() : (l || u) && (a(), i.trigger());
			}, s = e.value?.ownerDocument;
			s?.addEventListener("pointermove", o), n(() => s?.removeEventListener("pointermove", o));
		}
	}), {
		isPointerInTransit: n,
		onPointerExit: i.on
	};
}
function Ar(e, t) {
	let n = Math.abs(t.top - e.y), r = Math.abs(t.bottom - e.y), i = Math.abs(t.right - e.x), a = Math.abs(t.left - e.x);
	switch (Math.min(n, r, i, a)) {
		case a: return "left";
		case i: return "right";
		case n: return "top";
		case r: return "bottom";
		default: throw Error("unreachable");
	}
}
function jr(e, t, n = 5) {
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
function Mr(e) {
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
function Nr(e, t) {
	let { x: n, y: r } = e, i = !1;
	for (let e = 0, a = t.length - 1; e < t.length; a = e++) {
		let o = t[e].x, s = t[e].y, c = t[a].x, l = t[a].y;
		s > r != l > r && n < (c - o) * (r - s) / (l - s) + o && (i = !i);
	}
	return i;
}
function Pr(e) {
	let t = e.slice();
	return t.sort((e, t) => e.x < t.x ? -1 : e.x > t.x ? 1 : e.y < t.y ? -1 : +(e.y > t.y)), Fr(t);
}
function Fr(e) {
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
// ../../../../../code/personal/gpt/turb-gpt-free-register/frontend/node_modules/reka-ui/dist/HoverCard/HoverCardRoot.js
var [Ir, Lr] = /*#__PURE__*/ qe("HoverCardRoot"), Rr = /* @__PURE__ */ n({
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
		let n = e, a = t, { openDelay: o, closeDelay: s, enableTouch: c } = P(n);
		at();
		let l = Je(n, "open", a, {
			defaultValue: n.defaultOpen,
			passive: n.open === void 0
		}), u = I(0), f = I(0), p = I(!1), m = I(!1), h = I(!1), g = I();
		function _() {
			clearTimeout(f.value), u.value = window.setTimeout(() => l.value = !0, o.value);
		}
		function v() {
			clearTimeout(u.value), !p.value && !m.value && (f.value = window.setTimeout(() => l.value = !1, s.value));
		}
		function y() {
			clearTimeout(u.value), l.value = !1;
		}
		return Lr({
			open: l,
			onOpenChange(e) {
				l.value = e;
			},
			onOpen: _,
			onClose: v,
			onDismiss: y,
			hasSelectionRef: p,
			isPointerDownOnContentRef: m,
			isPointerInTransitRef: h,
			triggerElement: g,
			enableTouch: c
		}), (e, t) => (r(), C(A(Ze), null, {
			default: i(() => [d(e.$slots, "default", { open: A(l) })]),
			_: 3
		}));
	}
});
// ../../../../../code/personal/gpt/turb-gpt-free-register/frontend/node_modules/reka-ui/dist/HoverCard/utils.js
function zr(e) {
	return (t) => t.pointerType === "touch" ? void 0 : e();
}
function Br(e) {
	let t = [], n = document.createTreeWalker(e, NodeFilter.SHOW_ELEMENT, { acceptNode: (e) => e.tabIndex >= 0 ? NodeFilter.FILTER_ACCEPT : NodeFilter.FILTER_SKIP });
	for (; n.nextNode();) t.push(n.currentNode);
	return t;
}
// ../../../../../code/personal/gpt/turb-gpt-free-register/frontend/node_modules/reka-ui/dist/HoverCard/HoverCardContentImpl.js
var Vr = /* @__PURE__ */ n({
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
		let a = e, o = n, s = Xe(a), { forwardRef: u, currentElement: p } = at(), h = Ir(), { isPointerInTransit: g, onPointerExit: _ } = kr(h.triggerElement, p);
		Ye(h.isPointerInTransitRef, g, { direction: "rtl" }), _(() => {
			h.onClose();
		});
		let v = I(!1), y;
		m((e) => {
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
		return c(() => {
			p.value && (document.addEventListener("pointerup", b), Br(p.value).forEach((e) => e.setAttribute("tabindex", "-1"))), st(window, "scroll", (e) => {
				e.target?.contains(h.triggerElement.value) && h.onDismiss();
			}, { capture: !0 });
		}), l(() => {
			document.removeEventListener("pointerup", b), h.hasSelectionRef.value = !1, h.isPointerDownOnContentRef.value = !1;
		}), (e, t) => (r(), C(A(Qe), {
			"as-child": "",
			"disable-outside-pointer-events": !1,
			onEscapeKeyDown: t[1] ||= (e) => o("escapeKeyDown", e),
			onPointerDownOutside: t[2] ||= (e) => o("pointerDownOutside", e),
			onFocusOutside: t[3] ||= k((e) => o("focusOutside", e), ["prevent"]),
			onDismiss: A(h).onDismiss
		}, {
			default: i(() => [f(A(nt), O({
				...A(s),
				...e.$attrs
			}, {
				ref: A(u),
				"data-state": A(h).open.value ? "open" : "closed",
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
					e.currentTarget.contains(e.target) && (v.value = !0), A(h).hasSelectionRef.value = !1, A(h).isPointerDownOnContentRef.value = !0;
				}
			}), {
				default: i(() => [d(e.$slots, "default")]),
				_: 3
			}, 16, ["data-state", "style"])]),
			_: 3
		}, 8, ["onDismiss"]));
	}
}), Hr = /* @__PURE__ */ n({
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
		let n = et(e, t), { forwardRef: a } = at(), o = Ir();
		return (t, s) => (r(), C(A(rt), { present: e.forceMount || A(o).open.value }, {
			default: i(() => [f(Vr, O(A(n), {
				ref: A(a),
				onPointerenter: s[0] ||= (e) => A(zr)(A(o).onOpen)(e)
			}), {
				default: i(() => [d(t.$slots, "default")]),
				_: 3
			}, 16)]),
			_: 3
		}, 8, ["present"]));
	}
}), Ur = /* @__PURE__ */ n({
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
		return (e, n) => (r(), C(A(tt), S(p(t)), {
			default: i(() => [d(e.$slots, "default")]),
			_: 3
		}, 16));
	}
}), Wr = /* @__PURE__ */ n({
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
		let { forwardRef: t, currentElement: n } = at(), a = Ir();
		a.triggerElement = n;
		function o() {
			setTimeout(() => {
				!a.isPointerInTransitRef.value && !a.open.value && a.onClose();
			}, 0);
		}
		function s(e) {
			a.enableTouch.value && e.pointerType === "touch" && (a.open.value ? a.onDismiss() : a.onOpenChange(!0));
		}
		return (n, c) => (r(), C(A(it), {
			"as-child": "",
			reference: e.reference
		}, {
			default: i(() => [f(A($e), {
				ref: A(t),
				"as-child": e.asChild,
				as: e.as,
				"data-state": A(a).open.value ? "open" : "closed",
				"data-grace-area-trigger": "",
				onPointerenter: c[0] ||= (e) => A(zr)(A(a).onOpen)(e),
				onPointerleave: c[1] ||= (e) => A(zr)(o)(e),
				onPointerup: s,
				onFocus: c[2] ||= (e) => A(a).onOpen(),
				onBlur: c[3] ||= (e) => A(a).onClose()
			}, {
				default: i(() => [d(n.$slots, "default")]),
				_: 3
			}, 8, [
				"as-child",
				"as",
				"data-state"
			])]),
			_: 3
		}, 8, ["reference"]));
	}
}), Gr = [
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
		types: [
			"live_check",
			"token_refresh",
			"deactivation_mail"
		]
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
		types: Object.keys(ie)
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
function Kr(e, t) {
	let n = V("task_type", e);
	return n === e && t ? t : n;
}
function qr(e, t = [], n = "") {
	let r = new Map(e.map((e) => [e.value, e])), i = /* @__PURE__ */ new Set([
		...Object.keys(ue.task_type),
		...Object.keys(ie),
		...r.keys(),
		...t
	]);
	i.delete("");
	let a = n.trim().toLowerCase(), o = new Set(Gr.flatMap((e) => e.types)), s = {
		key: "other",
		label: "其他类型",
		types: [...i].filter((e) => !o.has(e))
	};
	return [...Gr, s].map(({ key: e, label: t, types: n }) => ({
		key: e,
		label: t,
		options: n.filter((e) => i.has(e)).map((e) => {
			let t = r.get(e);
			return {
				value: e,
				label: Kr(e, t?.label),
				count: t?.count
			};
		}).filter((e) => `${t} ${e.label} ${e.value}`.toLowerCase().includes(a))
	})).filter((e) => e.options.length);
}
// src/features/tasks/filterDefinitions.ts
var Jr = [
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
function Yr(e, t) {
	return e.fields.some((e) => !!t[e]);
}
function Xr(e, t, n) {
	if (e.kind === "date-range") {
		let e = t.created_from, n = t.created_to;
		return e && n ? `创建日期 ${e} 至 ${n}` : e ? `创建日期自 ${e}` : n ? `创建日期截至 ${n}` : "";
	}
	let r = t[e.fields[0]];
	if (!r || e.kind !== "select") return r;
	let i = e.group || "", a = n[i] || [];
	return e.key === "type" ? Zr(r).map((e) => Kr(e, a.find((t) => t.value === e)?.label)).join("、") : a.find((e) => e.value === r)?.label || r.split(",").map((e) => {
		let t = e.trim();
		return a.find((e) => e.value === t)?.label || V(i, t);
	}).join("、");
}
function Zr(e) {
	return [...new Set(e.split(",").map((e) => e.trim()).filter(Boolean))];
}
function Qr(e, t) {
	let n = { ...t };
	for (let t of e.fields) n[t] = "";
	return n;
}
// src/features/tasks/TaskTypeFilter.vue?vue&type=script&setup=true&lang.ts
var $r = {
	key: 0,
	class: "tc-type-categories",
	role: "group",
	"aria-label": "任务分类"
}, ei = ["aria-pressed", "onClick"], ti = ["aria-label"], ni = { class: "tc-type-results" }, ri = {
	key: 0,
	role: "status"
}, ii = ["aria-label"], ai = { class: "tc-type-heading" }, oi = ["onClick"], si = { class: "tc-type-options" }, ci = ["title"], li = ["value"], ui = { class: "tc-filter-option-label" }, di = {
	key: 0,
	class: "tc-filter-option-count"
}, fi = { class: "tc-filter-footer" }, pi = { role: "status" }, mi = ["disabled"], hi = /*#__PURE__*/ ne(/* @__PURE__ */ n({
	__name: "TaskTypeFilter",
	props: {
		value: {},
		facets: {}
	},
	emits: ["apply"],
	setup(e, { emit: t }) {
		let n = e, i = t, c = j(() => Zr(n.value)), l = I([]), u = I(""), d = j(() => !u.value.trim()), f = j(() => qr(n.facets, [...c.value, ...l.value], u.value)), p = I(""), m = j(() => f.value.find((e) => e.key === p.value) || f.value[0]), h = j(() => d.value && m.value ? [m.value] : f.value);
		a(c, (e) => {
			l.value = [...e], p.value = qr(n.facets, e).find((t) => t.options.some((t) => t.value === e[0]))?.key || "";
		}, { immediate: !0 });
		function _(e) {
			return e.filter((e) => l.value.includes(e.value)).length;
		}
		function v(e) {
			let t = e.map((e) => e.value);
			l.value = _(e) === e.length ? l.value.filter((e) => !t.includes(e)) : [.../* @__PURE__ */ new Set([...l.value, ...t])];
		}
		return (e, t) => (r(), L("form", {
			class: "tc-type-filter",
			onSubmit: t[3] ||= k((e) => i("apply", l.value.join(",")), ["prevent"])
		}, [
			o(w("input", {
				"onUpdate:modelValue": t[0] ||= (e) => u.value = e,
				"aria-label": "搜索任务类型",
				placeholder: "搜索类型名称或代码",
				type: "search",
				autocomplete: "off"
			}, null, 512), [[ee, u.value]]),
			w("div", { class: b(["tc-type-body", { "is-searching": !d.value }]) }, [d.value ? (r(), L("div", $r, [(r(!0), L(y, null, s(f.value, (e) => (r(), L("button", {
				key: e.key,
				type: "button",
				"aria-pressed": e.key === m.value?.key,
				onClick: (t) => p.value = e.key
			}, [R(M(e.label) + " ", 1), _(e.options) ? (r(), L("span", {
				key: 0,
				"aria-label": `已选 ${_(e.options)} 项`
			}, M(_(e.options)), 9, ti)) : g("", !0)], 8, ei))), 128))])) : g("", !0), w("div", ni, [h.value.length ? g("", !0) : (r(), L("p", ri, "没有匹配的任务类型")), (r(!0), L(y, null, s(h.value, (e) => (r(), L("section", {
				key: e.key,
				"aria-label": e.label
			}, [w("div", ai, [w("h3", null, M(e.label), 1), d.value ? (r(), L("button", {
				key: 0,
				class: "ui-link",
				type: "button",
				onClick: (t) => v(e.options)
			}, M(_(e.options) === e.options.length ? "取消全选本组" : "全选本组"), 9, oi)) : g("", !0)]), w("div", si, [(r(!0), L(y, null, s(e.options, (e) => (r(), L("label", {
				key: e.value,
				class: "tc-filter-option",
				title: e.value
			}, [
				o(w("input", {
					"onUpdate:modelValue": t[1] ||= (e) => l.value = e,
					type: "checkbox",
					value: e.value
				}, null, 8, li), [[T, l.value]]),
				w("span", ui, M(e.label), 1),
				e.count == null ? g("", !0) : (r(), L("span", di, M(e.count), 1))
			], 8, ci))), 128))])], 8, ii))), 128))])], 2),
			w("div", fi, [
				w("span", pi, M(l.value.length ? `已选 ${l.value.length} 种类型` : "全部类型"), 1),
				w("button", {
					type: "button",
					disabled: !l.value.length,
					onClick: t[2] ||= (e) => l.value = []
				}, "清空选择", 8, mi),
				t[4] ||= w("button", { type: "submit" }, "应用筛选", -1)
			])
		], 32));
	}
}), [["__scopeId", "data-v-760fb92d"]]), gi = {
	key: 0,
	class: "tc-filter-field"
}, _i = ["for"], vi = [
	"id",
	"value",
	"inputmode",
	"placeholder"
], yi = ["aria-label"], bi = ["aria-label"], xi = ["name", "checked"], Si = { class: "tc-filter-option-label" }, Ci = [
	"name",
	"value",
	"checked",
	"onChange",
	"onClick"
], wi = { class: "tc-filter-option-label" }, Ti = {
	key: 0,
	class: "tc-filter-option-count"
}, Ei = {
	key: 1,
	class: "tc-filter-hint"
}, Di = {
	key: 2,
	class: "tc-filter-date-range"
}, Oi = { class: "tc-filter-field" }, ki = ["for"], Ai = ["id", "value"], ji = { class: "tc-filter-field" }, Mi = ["for"], Ni = ["id", "value"], Pi = { class: "tc-filter-footer" }, Fi = ["disabled"], Ii = /* @__PURE__ */ n({
	__name: "TaskFilterFields",
	props: {
		column: {},
		modelValue: {},
		facets: {}
	},
	emits: ["update:modelValue", "done"],
	setup(e, { emit: t }) {
		let n = e, i = t, c = h(), l = I(""), u = j(() => n.column.fields[0]), d = j(() => n.modelValue[u.value]);
		a(() => n.column.key, () => {
			l.value = "";
		});
		let f = {
			task_type: "全部类型",
			status: "全部状态",
			target_status: "全部目标状态",
			run_count: "全部次数",
			stage: "全部步骤"
		}, p = {
			stopping: "请求停止",
			cancelling: "请求取消"
		}, m = j(() => {
			let e = n.column.group || "", t = n.facets[e] || [], r = new Map(t.map((e) => [e.value, e])), i = /* @__PURE__ */ new Set([
				...Object.keys(ue[e] || {}),
				...t.map((e) => e.value),
				...d.value ? [d.value] : []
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
			return [...i].filter((t) => !!t && (e !== "status" || a.includes(t) || t === d.value)).map((t) => ({
				value: t,
				text: e === "status" && p[t] || r.get(t)?.label || (t.includes(",") ? Xr(n.column, {
					...n.modelValue,
					[u.value]: t
				}, n.facets) : V(e, t)),
				count: r.get(t)?.count
			}));
		}), _ = j(() => {
			let e = l.value.trim().toLowerCase();
			return e ? m.value.filter((t) => `${t.text} ${t.value}`.toLowerCase().includes(e)) : m.value;
		});
		function v(e, t) {
			i("update:modelValue", {
				...n.modelValue,
				[e]: t
			});
		}
		function x(e, t) {
			v(u.value, e), t.detail > 0 && i("done");
		}
		function S() {
			i("update:modelValue", Qr(n.column, n.modelValue)), i("done");
		}
		return (t, n) => e.column.key === "type" ? (r(), C(hi, {
			key: 0,
			value: e.modelValue.type,
			facets: e.facets.task_type || [],
			onApply: n[0] ||= (e) => {
				v("type", e), i("done");
			}
		}, null, 8, ["value", "facets"])) : (r(), L("form", {
			key: 1,
			class: "tc-filter-fields",
			onSubmit: n[7] ||= k((e) => i("done"), ["prevent"])
		}, [e.column.kind === "search" ? (r(), L("div", gi, [w("label", { for: `${A(c)}-search` }, M(e.column.key === "task_id" ? "任务 ID" : e.column.label), 9, _i), w("input", {
			id: `${A(c)}-search`,
			value: d.value,
			type: "search",
			inputmode: e.column.key === "task_id" ? "numeric" : void 0,
			placeholder: e.column.placeholder,
			onInput: n[1] ||= (e) => v(u.value, e.target.value)
		}, null, 40, vi)])) : e.column.kind === "select" ? (r(), L(y, { key: 1 }, [m.value.length > 8 ? o((r(), L("input", {
			key: 0,
			"onUpdate:modelValue": n[2] ||= (e) => l.value = e,
			type: "search",
			class: "list-filter-search",
			"aria-label": `搜索${e.column.label}选项`,
			placeholder: "筛选选项...",
			autocomplete: "off"
		}, null, 8, yi)), [[ee, l.value]]) : g("", !0), w("div", {
			class: "tc-filter-options",
			role: "radiogroup",
			"aria-label": e.column.label
		}, [
			l.value.trim() ? g("", !0) : (r(), L("label", {
				key: 0,
				class: b(["tc-filter-option", { "is-selected": !d.value }])
			}, [w("input", {
				type: "radio",
				name: A(c),
				value: "",
				checked: !d.value,
				onChange: n[3] ||= (e) => v(u.value, ""),
				onClick: n[4] ||= (e) => x("", e)
			}, null, 40, xi), w("span", Si, M(f[e.column.group || ""] || "全部"), 1)], 2)),
			(r(!0), L(y, null, s(_.value, (e) => (r(), L("label", {
				key: e.value,
				class: b(["tc-filter-option", { "is-selected": d.value === e.value }])
			}, [
				w("input", {
					type: "radio",
					name: A(c),
					value: e.value,
					checked: d.value === e.value,
					onChange: (t) => v(u.value, e.value),
					onClick: (t) => x(e.value, t)
				}, null, 40, Ci),
				w("span", wi, M(e.text), 1),
				e.count == null ? g("", !0) : (r(), L("span", Ti, M(e.count), 1))
			], 2))), 128)),
			_.value.length ? g("", !0) : (r(), L("p", Ei, "没有匹配的选项"))
		], 8, bi)], 64)) : (r(), L("div", Di, [
			n[8] ||= w("p", { class: "tc-filter-hint" }, "按创建日期筛选任务。", -1),
			w("div", Oi, [w("label", { for: `${A(c)}-from` }, "创建日期起", 8, ki), w("input", {
				id: `${A(c)}-from`,
				value: e.modelValue.created_from,
				type: "date",
				onInput: n[5] ||= (e) => v("created_from", e.target.value)
			}, null, 40, Ai)]),
			w("div", ji, [w("label", { for: `${A(c)}-to` }, "创建日期止", 8, Mi), w("input", {
				id: `${A(c)}-to`,
				value: e.modelValue.created_to,
				type: "date",
				onInput: n[6] ||= (e) => v("created_to", e.target.value)
			}, null, 40, Ni)])
		])), w("div", Pi, [w("button", {
			type: "button",
			class: "ui-link",
			disabled: !A(Yr)(e.column, e.modelValue),
			onClick: S
		}, "清除此列", 8, Fi), n[9] ||= w("button", {
			type: "submit",
			class: "ui-button"
		}, "完成", -1)])], 32));
	}
}), Li = { class: "tc-mobile-filters" }, Ri = { class: "tc-filter-column-picker" }, zi = ["value"], Bi = /* @__PURE__ */ n({
	__name: "TaskFilters",
	props: {
		modelValue: {},
		facets: {},
		open: { type: Boolean }
	},
	emits: ["update:modelValue", "update:open"],
	setup(e, { emit: t }) {
		let n = e, a = t, c = I(Jr[0].key), l = j(() => Jr.find((e) => e.key === c.value)), u = j(() => Jr.filter((e) => Yr(e, n.modelValue)).length);
		return (t, n) => (r(), L("div", Li, [f(Z, {
			label: "任务条件",
			wide: c.value === "type",
			"trigger-label": u.value ? `筛选（${u.value}）` : "筛选",
			active: u.value > 0,
			open: e.open,
			"onUpdate:open": n[3] ||= (e) => a("update:open", e)
		}, {
			default: i(() => [w("label", Ri, [n[4] ||= R("筛选列", -1), o(w("select", { "onUpdate:modelValue": n[0] ||= (e) => c.value = e }, [(r(!0), L(y, null, s(A(Jr), (t) => (r(), L("option", {
				key: t.key,
				value: t.key
			}, M(t.label) + M(A(Yr)(t, e.modelValue) ? " · 已筛选" : ""), 9, zi))), 128))], 512), [[_, c.value]])]), (r(), C(Ii, {
				key: c.value,
				column: l.value,
				"model-value": e.modelValue,
				facets: e.facets,
				"onUpdate:modelValue": n[1] ||= (e) => a("update:modelValue", e),
				onDone: n[2] ||= (e) => a("update:open", !1)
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
}), Vi = /* @__PURE__ */ n({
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
		return (t, a) => (r(), C(Z, {
			label: e.column.label,
			wide: e.column.key === "type",
			active: A(Yr)(e.column, e.modelValue),
			summary: A(Xr)(e.column, e.modelValue, e.facets),
			open: e.open,
			"onUpdate:open": a[2] ||= (e) => n("update:open", e)
		}, {
			default: i(() => [f(Ii, {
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
}), Hi = /* @__PURE__ */ new Set([
	"failed",
	"attention_required",
	"request_unknown",
	"manual_reconcile",
	"password_confirmation_pending"
]), Ui = /* @__PURE__ */ new Set([
	"running",
	"waiting",
	"stopping",
	"cancelling",
	"settling"
]), Wi = /* @__PURE__ */ new Set([
	"cancelled",
	"stopped",
	"interrupted"
]), Gi = {
	email_verification_pending: "待验证或补全",
	credential_pending_confirmation: "凭证待核验"
};
function Ki(e, t, n) {
	let r = `${e === "status" ? "执行状态" : "目标状态"}：${V(e, t)}${t ? `（${t}）` : ""}`;
	return n && n !== t ? `${r} · 原始状态：${n}` : r;
}
function qi(e) {
	return e.next_actions?.some((e) => e.action === "await_child") ? "等待子任务" : "等待中";
}
function Ji(e) {
	let t = String(e.status || ""), n = String(e.target_status || ""), r = {
		label: V("status", t),
		tone: Ne(t),
		title: Ki("status", t, e.internal_status)
	};
	e.debug_pause ? (r.label = "已暂停", r.tone = "warning", r.secondary = "等待结束调试", r.title = `调试暂停 · ${r.title}`) : ["queued", "pending"].includes(t) ? (r.label = "排队中", r.tone = "warning", r.secondary = ye(e) || void 0) : Ui.has(t) ? (r.label = "进行中", t === "waiting" && (r.secondary = ye(e) || qi(e)), ["stopping", "cancelling"].includes(t) && (r.secondary = "停止中"), t === "settling" && (r.secondary = "收尾中")) : t === "success" ? r.label = "已完成" : t === "partial_success" ? r.label = "部分完成" : Hi.has(t) ? (r.label = "失败", r.tone = "danger") : Wi.has(t) && (r.label = "已停止");
	let i = !e.debug_pause && (Hi.has(n) && Hi.has(t) || n === "completed" && t === "success" || n === "in_progress" && Ui.has(t) || n === "pending" && [
		"queued",
		"pending",
		"waiting"
	].includes(t) || n === "cancelled" && ["cancelled", "stopped"].includes(t));
	return {
		execution: r,
		target: !n || i ? null : {
			label: Gi[n] || V("target_status", n),
			tone: Ne(n),
			title: Ki("target_status", n, e.internal_target_status)
		}
	};
}
// src/features/tasks/resultSummary.ts
var Q = (e, t = "neutral", n) => ({
	label: e,
	...n ? { secondary: n } : {},
	tone: t
}), Yi = (e) => Array.isArray(e) ? e.map(K) : [], $ = (e) => String(e || "").toLowerCase(), Xi = /* @__PURE__ */ new Set([
	"unknown",
	"request_unknown",
	"attention_required",
	"manual_reconcile",
	"unconfirmed",
	"password_confirmation_pending",
	"credential_pending_confirmation"
]), Zi = /* @__PURE__ */ new Set([
	"failed",
	"error",
	"deactivated"
]);
function Qi(e) {
	return e.response === "not_received" || ["confirmed_failure", "unconfirmed"].includes(e.business_result) || e.local_result === "save_failed";
}
function $i(e) {
	return Yi(e.account_promotions).some((e) => e.plan && e.kind) || [
		"plus_promo_kind",
		"plus_promo_eligible",
		"plus_trial_eligible",
		"plus_discount_eligible",
		"plus_promo_discount_percentage",
		"plus_trial_discount_percentage"
	].some((t) => e[t] != null);
}
function ea(e) {
	let t = K(e.result_summary), n = e.diagnostic_state === "ready" ? e.diagnostic : null;
	return e.status === "success" && !e.error_message && !e.error_code && !e.error_info && !Xi.has($(e.internal_status)) && !Xi.has($(t.status)) && !Zi.has($(t.status)) && ![
		"not_created",
		"email_verification_pending",
		"credential_pending_confirmation",
		"in_progress",
		"deactivated",
		"account_deactivated"
	].includes($(e.target_status)) && (!n || !n.primary && !n.issues.length && !n.actions.some(Qi));
}
function ta(e) {
	let t = K(e.result_summary), n = {
		...e,
		error_message: void 0,
		error_info: void 0,
		error_code: void 0
	};
	if (e.task_type === "plan_check") {
		let r = Array.isArray(t.plan_check_countries) && !t.plan_check_countries.length, i = r ? [] : Yi(t.plan_check_country_results).filter((e) => e.country), a = i.filter((e) => $i(K(e.result))), o = typeof (t.current_plan_type || t.plan_type) == "string" ? String(t.current_plan_type || t.plan_type) : "", s = $i(t) || a.length ? [H({
			...n,
			result_summary: {
				...t,
				current_plan_type: o,
				plan_check_country_results: a
			}
		})] : [
			o ? `套餐 ${o}` : "",
			...Yi(t.country_failures).map((e) => e.country && e.summary ? `${e.country}：${e.summary}` : ""),
			!r && Array.isArray(t.failed_countries) && t.failed_countries.length ? `失败国家：${t.failed_countries.map((e) => typeof e == "string" ? e : String(K(e).country || "")).filter(Boolean).join("、")}` : ""
		].filter(Boolean);
		if (i.length !== a.length && ($i(t) || a.length)) {
			let e = oa(n, "查询失败");
			s[0] = [[
				o ? `套餐 ${o}` : "",
				e.label,
				e.secondary
			].filter(Boolean).join(" · "), ...s[0].split("\n").slice(1)].join("\n");
		}
		for (let t of i.filter((e) => !$i(K(e.result)))) {
			let n = K(t.result), r = Object.keys(n).length > 0 && !!t.last_success_at, i = t.status !== "success" && r || ["queued", "running"].includes(String(e.status)), a = [`${String(t.country).toUpperCase()}${i ? "（历史）" : ""}`], o = n.current_plan_type || n.plan_type;
			a.push((t.status === "success" || r) && typeof o == "string" ? `套餐 ${o}` : V("status", t.status)), (t.error || t.http_status) && a.push(`本次查询${t.status === "cancelled" ? "取消" : "失败"}: ${t.error || `HTTP ${t.http_status}`}`), t.checked_at && a.push(`查询于 ${z(t.checked_at)}`), r && i && a.push(`显示上次成功快照；上次成功查询: ${z(t.last_success_at)}`), s.push(a.join("\n"));
		}
		return s;
	}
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
		let r = n.flatMap(([e, n, r]) => typeof t[e] == "number" && Number.isSafeInteger(t[e]) && Number(t[e]) >= 0 ? [`${n} ${t[e]}${r}`] : []), i = Array.isArray(t.reasons) ? Yi(t.reasons) : Object.entries(K(t.reasons)).map(([e, t]) => ({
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
	return e.task_type === "deactivation_mail" && typeof t.detected == "boolean" ? [t.detected ? "发现封号邮件" : "未发现封号邮件"] : e.task_type === "email_change" && t.email_change_confirmed === !0 && typeof K(t.post_change_live_check).accepted == "boolean" || e.task_type === "codex_retry" && t.ok === !0 && [
		"success",
		"failed",
		"cancelled"
	].includes($(K(t.sub2api_sync).status)) || e.task_type === "codex_token_refresh" && t.ok === !0 && t.sub2_sync === "failed" ? [H(n)] : e.task_type === "sub2api_manual_upload" && t.uploaded === !0 && (e.status !== "success" || t.ok === !1) ? ["上传已完成，回写待确认"] : [];
}
function na(e) {
	let t = ta(e), n = e.diagnostic;
	e.diagnostic_state === "ready" && n && (n.primary || n.issues.length || n.actions.some(Qi) || !ea(e)) && t.push(...[n.primary, ...n.issues].flatMap((e) => e ? [B(e.reason_code)] : []), ...le(n));
	let r = e.error_info;
	return (r?.summary || r?.cause_summary || e.error_message) && t.push(W(r, e.error_message)), t.push(...[
		e.error_message,
		e.error_code,
		r?.display_code,
		r?.cause_display_code,
		r?.code,
		r?.cause_code
	].filter((e) => typeof e == "string" && !!e)), e.diagnostic_state === "stale" && (t.length || !ea(e)) && t.push("诊断已过期，来源已变化，待重新核对"), [...new Set(t.filter(Boolean))];
}
function ra(e) {
	let t = e.error_info;
	if (!t) return !1;
	for (let e of ["cause_code", "code"]) {
		let n = $(t[e]).trim();
		if (n) {
			if (Xi.has(n) || ["unknown.unclassified", "task.pending"].includes(n) || /(?:_receipt_missing|_failure_diagnostics_missing|_evidence_missing|_unconfirmed|_request_unknown|\.confirmation|\.safety)$/.test(n)) return !1;
			if (ze({ [e]: n }) !== ze()) return !0;
		}
	}
	return !1;
}
var ia = {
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
}, aa = {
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
	deactivation_mail: "邮件检查完成",
	c2a_session_reimport: "令牌导入完成",
	c2a_scan: "异常扫描完成",
	sentinel_maintenance_check: "维护检查完成",
	bulk_mutation: "批量操作完成",
	task_terminate_bulk: "批量终止完成",
	sales_sync: "销售联动完成"
};
function oa(e, t) {
	let n = K(e.result_summary), r = $(e.status), i = Array.isArray(n.plan_check_countries) && n.plan_check_countries.length === 0, a = i ? [] : Yi(n.plan_check_country_results).filter((e) => e.country), o = a.length ? a.filter((e) => e.status === "success").length : Number(n.country_success_count || 0), s = a.length ? a.filter((e) => ["failed", "cancelled"].includes($(e.status))).length : !i && Array.isArray(n.failed_countries) ? n.failed_countries.length : 0, c = a.length || (i ? 0 : Number(n.country_total_count || 0)), l = a.length ? a.flatMap((e) => {
		let t = e.status === "success", n = K(e.result);
		return !t && !e.last_success_at ? [] : Yi(n.account_promotions).map((e) => ({
			...e,
			stale: !t || e.stale === !0
		}));
	}) : Yi(n.account_promotions), u = l.some((e) => e.stale === !0) || a.some((e) => e.status !== "success" && e.last_success_at && Object.keys(K(e.result)).length > 0);
	if (s > 0 && o > 0 || !i && n.plan_check_partial === !0) return Q("部分失败", "warning", u ? "含历史数据" : void 0);
	if (c > 0 && s >= c) return u ? Q("查询失败", "danger", "含历史数据") : Q(t, "danger");
	if (ra(e)) return Q(t, "danger");
	if (Xi.has(r) || Xi.has($(e.internal_status)) || Xi.has($(n.status))) return Q("查询待确认", "warning", u ? "含历史数据" : void 0);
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
function sa(e, t) {
	let n = be(e);
	if (n) return n;
	let r = K(e.result_summary), i = $(e.status), a = e.task_type, o = t && [...t].length <= 10 ? t : "执行异常";
	if (e.debug_pause) return Q("调试已暂停", "warning");
	if (["queued", "pending"].includes(i)) {
		let t = e.admission_wait_reasons?.[0]?.code || e.admission_wait_reason || "";
		return Q(ia[String(t)] || "等待执行", "warning");
	}
	if (i === "waiting") {
		let t = e.admission_wait_reasons?.[0]?.code || e.admission_wait_reason || "";
		return Q(ia[String(t)] || qi(e), "warning");
	}
	if (i === "running") return Q("执行中", "active");
	if (["stopping", "cancelling"].includes(i)) return Q("正在停止", "warning");
	if (i === "settling") return Q("正在收尾", "active");
	if (a === "email_change" && r.email_change_confirmed === !0) return Q("邮箱已换绑", "success", K(r.post_change_live_check).accepted ? "刷新已排队" : "刷新待处理");
	if (a === "codex_retry" && r.ok === !0) {
		let e = $(K(r.sub2api_sync).status);
		return e === "failed" ? Q("授权成功", "warning", "同步失败") : e === "cancelled" ? Q("授权成功", "warning", "同步已停止") : e === "success" ? Q("授权成功", "success", "同步已完成") : Q("授权成功", "success", r.credential_confirmed === !0 ? "凭证已确认" : void 0);
	}
	if (a === "codex_token_refresh" && r.ok === !0) return Q("令牌已刷新", r.sub2_sync === "failed" ? "warning" : "success", r.sub2_sync === "failed" ? "同步失败" : void 0);
	if (a === "sub2api_manual_upload" && r.uploaded === !0 && (i !== "success" || r.ok === !1)) return Q("上传已完成", "warning", "回写待确认");
	if (a === "sub2api_sync" && r.superseded === !0) return Q("新凭证已接续");
	if (a === "plan_check") return oa(e, o);
	if (i === "cancelled") return Q("已取消");
	if (["stopped", "interrupted"].includes(i)) return Q("执行已中断", "warning");
	if (ra(e)) return Q(o, "danger");
	if (Xi.has(i) || Xi.has($(e.internal_status)) || Xi.has($(r.status))) return Q("结果待确认", "warning");
	if (["deactivated", "account_deactivated"].includes($(e.target_status)) || i === "deactivated") return Q("账号已停用", "danger");
	let s = a === "sub2api_scan" || a === "c2a_scan";
	if (e.error_message || e.error_info || Zi.has(i) || !s && r.ok === !1) return Q(o, "danger");
	if (i === "partial_success") return Q("部分完成", "warning");
	if (s) return i === "success" ? Q(a === "c2a_scan" && r.continuation_only === !0 ? "接续检查完成" : aa[a], "success") : Q("扫描未完成", "warning");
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
	return a === "deactivation_mail" && typeof r.detected == "boolean" ? Q(r.detected ? "发现封号邮件" : "未见封号邮件", r.detected ? "warning" : "neutral") : a === "live_check" && r.ok === !0 ? Q("账号正常", "success") : a === "token_refresh" && r.ok === !0 ? Q("令牌已刷新", "success") : i === "success" || r.ok === !0 ? Q(aa[a] || "任务已完成", "success") : Q("结果未记录");
}
function ca(e, t = "执行异常") {
	let n = ea(e), r = sa(e.diagnostic_state === "stale" && n ? {
		...e,
		diagnostic_state: "legacy",
		diagnostic: null
	} : e, t);
	return n && r.tone === "success" && !ta(e).length ? Q("成功", "success") : r;
}
// src/features/tasks/TaskResultCell.vue?vue&type=script&setup=true&lang.ts
var la = ["aria-describedby"], ua = /*#__PURE__*/ ne(/* @__PURE__ */ n({
	__name: "TaskResultCell",
	props: { task: {} },
	setup(e) {
		let t = e, n = h(), a = j(() => ca(t.task, ze(t.task.error_info))), o = j(() => na(t.task));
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
		return (e, t) => o.value.length ? (r(), C(A(Rr), {
			key: 0,
			"open-delay": 150,
			"close-delay": 150,
			"enable-touch": ""
		}, {
			default: i(({ open: e }) => [f(A(Wr), { "as-child": "" }, {
				default: i(() => [w("button", {
					type: "button",
					class: "tc-result-trigger",
					"aria-describedby": e ? A(n) : void 0,
					onKeydown: c
				}, [f(Be, {
					text: a.value.label,
					secondary: a.value.secondary,
					tone: a.value.tone,
					title: ""
				}, null, 8, [
					"text",
					"secondary",
					"tone"
				])], 40, la)]),
				_: 2
			}, 1024), f(A(Ur), null, {
				default: i(() => [f(A(Hr), {
					id: A(n),
					class: "tc-result-popover list-result-details",
					role: "tooltip",
					side: "top",
					align: "start",
					"side-offset": 6,
					"collision-padding": 12,
					"hide-when-detached": ""
				}, {
					default: i(() => [(r(!0), L(y, null, s(o.value, (e, t) => (r(), L("p", { key: t }, M(e), 1))), 128))]),
					_: 1
				}, 8, ["id"])]),
				_: 1
			})]),
			_: 1
		})) : (r(), C(Be, {
			key: 1,
			text: a.value.label,
			secondary: a.value.secondary,
			tone: a.value.tone,
			title: ""
		}, null, 8, [
			"text",
			"secondary",
			"tone"
		]));
	}
}), [["__scopeId", "data-v-88cbc233"]]), da = ["aria-busy"], fa = ["title"], pa = [
	"checked",
	"indeterminate",
	"disabled"
], ma = {
	"data-label": "选择",
	class: "ui-col-check"
}, ha = [
	"checked",
	"aria-label",
	"onChange"
], ga = { "data-label": "ID" }, _a = ["onClick"], va = { "data-label": "类型" }, ya = { "data-label": "目标" }, ba = { key: 0 }, xa = {
	key: 1,
	class: "tc-muted-placeholder"
}, Sa = {
	key: 1,
	class: "tc-muted-placeholder",
	"aria-label": "无目标"
}, Ca = { "data-label": "执行状态" }, wa = ["title"], Ta = ["title"], Ea = { "data-label": "目标状态" }, Da = ["title"], Oa = {
	key: 1,
	class: "tc-cell-line tc-muted-placeholder",
	"aria-label": "无额外目标状态"
}, ka = { "data-label": "批次 / 触发" }, Aa = ["onClick"], ja = { "data-label": "运行次数" }, Ma = { "data-label": "当前步骤" }, Na = {
	"data-label": "创建 / 完成",
	class: "ui-time"
}, Pa = { "data-label": "结果 / 错误" }, Fa = { "data-label": "操作" }, Ia = { class: "ui-row-actions tc-row-actions" }, La = ["onClick"], Ra = ["disabled", "onClick"], za = ["disabled", "onClick"], Ba = ["disabled", "onClick"], Va = /* @__PURE__ */ n({
	__name: "TaskTable",
	props: {
		items: {},
		selected: {},
		loading: { type: Boolean },
		error: {},
		busy: { type: Boolean },
		filters: { default: Fe },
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
		let a = e, o = n, c = j(() => a.items.length > 0 && a.items.every((e) => a.selected.has(e.id))), l = j(() => !c.value && a.items.some((e) => a.selected.has(e.id))), u = j(() => a.items.map((e) => ({
			task: e,
			...Ji(e)
		}))), d = [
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
		], p = Intl.DateTimeFormat().resolvedOptions().timeZone, { widths: m, resize: h, resizeWithKeyboard: _, resetColumns: v } = He({
			defaults: [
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
			],
			storageKey: "turb_task_center_columns",
			min: 65,
			max: 800,
			savedMin: 40
		});
		function x(e) {
			return e.account_id ? `账号 #${e.account_id}` : e.attempt_id ? `注册尝试 #${e.attempt_id}` : "";
		}
		function S(e) {
			return String(e.email_snapshot || e.email || "").trim();
		}
		function T(e) {
			return U(e) || e.current_stage_label || V("stage", e.current_stage);
		}
		function E(e) {
			return [
				e.current_stage_label || V("stage", e.current_stage),
				U(e),
				ae(e.duration_ms)
			].filter(Boolean).join(" · ");
		}
		function D(e) {
			return String(e.bulk_batch_id || K(e.bulk_context).batch_id || "");
		}
		function O(e) {
			return String(e.bulk_round_id || K(e.bulk_context).round_id || "");
		}
		return t({ resetColumns: v }), (t, n) => (r(), L("div", {
			class: "ui-table-scroll tc-table-scroll",
			tabindex: "0",
			"aria-label": "任务列表，可横向滚动",
			"aria-busy": e.loading
		}, [w("table", {
			class: "ui-table ui-table--sticky-end ui-table--cards tc-table",
			style: F({ "--ui-table-width": `${A(m).reduce((e, t) => e + t, 0)}px` })
		}, [
			n[3] ||= w("caption", { class: "ui-sr-only" }, "任务中心列表，选择任务可批量操作", -1),
			w("colgroup", null, [(r(!0), L(y, null, s(A(m), (e, t) => (r(), L("col", {
				key: t,
				style: F({ width: `${e}px` })
			}, null, 4))), 128))]),
			w("thead", null, [w("tr", null, [(r(), L(y, null, s(d, (t, i) => w("th", {
				key: t,
				scope: "col",
				class: b({ "ui-col-check": i === 0 }),
				title: t === "创建 / 完成" ? `时间按 ${A(p)} 显示` : void 0
			}, [i === 0 ? (r(), L("input", {
				key: 0,
				type: "checkbox",
				"aria-label": "全选当前页任务",
				checked: c.value,
				indeterminate: l.value,
				disabled: !e.items.length,
				onChange: n[0] ||= (e) => o("selectPage", e.target.checked)
			}, null, 40, pa)) : (r(), L(y, { key: 1 }, [i < d.length - 1 && A(Jr)[i - 1] ? (r(), C(Vi, {
				key: 0,
				column: A(Jr)[i - 1],
				"model-value": e.filters,
				facets: e.facets,
				open: e.openFilter === A(Jr)[i - 1].key,
				"onUpdate:modelValue": n[1] ||= (e) => o("update:filters", e),
				"onUpdate:open": (e) => o("update:openFilter", e ? A(Jr)[i - 1].key : null)
			}, null, 8, [
				"column",
				"model-value",
				"facets",
				"open",
				"onUpdate:open"
			])) : (r(), L(y, { key: 1 }, [R(M(t), 1)], 64)), i < d.length - 1 ? (r(), C(Ue, {
				key: 2,
				label: t,
				onStart: (e) => A(h)(i, e),
				onNudge: (e) => A(_)(i, e)
			}, null, 8, [
				"label",
				"onStart",
				"onNudge"
			])) : g("", !0)], 64))], 10, fa)), 64))])]),
			w("tbody", null, [(r(!0), L(y, null, s(u.value, ({ task: t, execution: n, target: a }) => (r(), L("tr", {
				key: t.id,
				class: b({ "is-selected": e.selected.has(t.id) })
			}, [
				w("td", ma, [w("input", {
					type: "checkbox",
					checked: e.selected.has(t.id),
					"aria-label": `选择任务 #${t.id}`,
					onChange: (e) => o("select", t.id, e.target.checked)
				}, null, 40, ha)]),
				w("td", ga, [w("button", {
					type: "button",
					class: "ui-link tc-task-id",
					onClick: (e) => o("detail", t.id)
				}, "#" + M(t.id), 9, _a)]),
				w("td", va, [f(Be, { text: A(V)("task_type", t.task_type) }, null, 8, ["text"])]),
				w("td", ya, [x(t) || S(t) ? (r(), C(Be, {
					key: 0,
					text: x(t) || "—",
					secondary: S(t) || void 0
				}, {
					default: i(() => [x(t) ? (r(), L("strong", ba, M(x(t)), 1)) : (r(), L("span", xa, "—"))]),
					_: 2
				}, 1032, ["text", "secondary"])) : (r(), L("span", Sa, "—"))]),
				w("td", Ca, [w("span", {
					class: b(["ui-badge tc-badge", `ui-badge--${n.tone}`]),
					title: n.title
				}, M(n.label), 11, wa), n.secondary ? (r(), L("span", {
					key: 0,
					class: "tc-subline tc-cell-line",
					title: n.secondary
				}, M(n.secondary), 9, Ta)) : g("", !0)]),
				w("td", Ea, [a ? (r(), L("span", {
					key: 0,
					class: b(["ui-badge tc-badge", `ui-badge--${a.tone}`]),
					title: a.title
				}, M(a.label), 11, Da)) : (r(), L("span", Oa, "—"))]),
				w("td", ka, [f(Be, {
					text: t.batch_title || t.batch_uuid || (D(t) ? "查看批次" : "单任务"),
					secondary: A(V)("trigger", t.trigger)
				}, {
					default: i(() => [D(t) ? (r(), L("button", {
						key: 0,
						type: "button",
						class: "ui-link",
						onClick: (e) => o("batch", D(t), O(t))
					}, M(t.batch_title || t.batch_uuid || "查看批次"), 9, Aa)) : (r(), L(y, { key: 1 }, [R(M(t.batch_title || t.batch_uuid || "单任务"), 1)], 64))]),
					_: 2
				}, 1032, ["text", "secondary"])]),
				w("td", ja, [f(Be, {
					text: `${t.run_count || 0} 次`,
					secondary: `最近 #${t.last_run_no || "—"}`
				}, null, 8, ["text", "secondary"])]),
				w("td", Ma, [f(Be, {
					text: T(t),
					secondary: A(ae)(t.duration_ms),
					title: E(t),
					tone: A(U)(t) ? "danger" : "neutral"
				}, null, 8, [
					"text",
					"secondary",
					"title",
					"tone"
				])]),
				w("td", Na, [f(Be, {
					text: A(z)(t.created_at),
					secondary: A(z)(t.completed_at)
				}, null, 8, ["text", "secondary"])]),
				w("td", Pa, [f(ua, { task: t }, null, 8, ["task"])]),
				w("td", Fa, [w("div", Ia, [
					w("button", {
						type: "button",
						class: "ui-link",
						onClick: (e) => o("detail", t.id)
					}, "详情", 8, La),
					A(se)(t) ? (r(), L("button", {
						key: 0,
						type: "button",
						class: "ui-link",
						disabled: e.busy,
						onClick: (e) => o("action", t, "retry")
					}, "重跑", 8, Ra)) : g("", !0),
					A(ce)(t) ? (r(), L("button", {
						key: 1,
						type: "button",
						class: "ui-link ui-link--danger",
						disabled: e.busy,
						onClick: (e) => o("action", t, "terminate")
					}, M(t.status === "queued" ? "取消" : "终止"), 9, za)) : g("", !0),
					A(oe)(t) ? g("", !0) : (r(), L("button", {
						key: 2,
						type: "button",
						class: "ui-link ui-link--danger",
						disabled: e.busy,
						onClick: (e) => o("action", t, "delete")
					}, "删除", 8, Ba))
				])])
			], 2))), 128)), e.items.length ? g("", !0) : (r(), C(We, {
				key: 0,
				colspan: d.length,
				loading: e.loading,
				error: e.error,
				"loading-title": "正在加载任务记录",
				"loading-text": "正在同步任务状态",
				"error-title": "任务列表加载失败",
				title: "没有匹配的任务",
				text: "可调整筛选条件，或清除筛选。",
				"retry-label": "重新加载",
				onRetry: n[2] ||= (e) => o("retry")
			}, null, 8, [
				"colspan",
				"loading",
				"error"
			]))])
		], 4)], 8, da));
	}
});
// src/features/tasks/useTaskList.ts
function Ha() {
	let n = e(Fe()), r = I(1), i = I(20), o = I(0), s = I([]), c = I({}), l = I(/* @__PURE__ */ new Set()), d = I(!1), f = I(""), p = I(!1), m = I(n.target || ""), h, g, _ = j(() => Math.max(1, Math.ceil(o.value / i.value))), v = j(() => Jr.filter((e) => Yr(e, n))), y = j(() => !!n.team_id), b = j(() => {
		let e = v.value.map((e) => {
			let t = `${e.label}：${Xr(e, n, c.value)}`, r = e.key === "type" ? Zr(n.type).length : 0;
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
	}), x = 0, S = null, C, w, T = 0, E = 0, D = "", O = "", k = "", A = !1, M = /* @__PURE__ */ new Set([
		"task_id",
		"target",
		"batch",
		"result"
	]), N, ee = () => JSON.stringify({ ...n }), P = (e = ee()) => A && (D !== e || Date.now() - E >= 3e4);
	function F(e = 0, n = !1) {
		clearTimeout(w);
		let r = ++T, i = () => {
			r === T && p.value && !document.hidden && ne({ background: n });
		};
		e ? w = setTimeout(i, e) : t(i);
	}
	let te = () => {
		clearTimeout(C), p.value && !document.hidden && (C = setTimeout(() => void ne({ background: !0 }), 5e3));
	};
	async function ne(e = {}) {
		clearTimeout(C), clearTimeout(w), ++T;
		let t = {
			...n,
			page: r.value,
			page_size: i.value
		}, a = JSON.stringify(t), u = ee(), p = !!(e.metadata || P(u)), m = ++x;
		S?.abort(), S = new AbortController(), d.value = !e.background || k !== a;
		try {
			let e = await Pe.list({
				...t,
				include_facets: +!!p,
				include_batches: 0
			}, S.signal);
			if (m !== x) return;
			if (o.value = Number(e.total || 0), r.value > _.value) {
				r.value = _.value;
				return;
			}
			let n = a + (e.revision || JSON.stringify(e.items));
			if (O !== n) {
				s.value = e.items || [], O = n;
				let t = new Set(s.value.map((e) => e.id));
				l.value = new Set([...l.value].filter((e) => t.has(e)));
			}
			e.facets && (c.value = e.facets), p && (E = Date.now(), D = u), k = a, f.value = "";
		} catch (e) {
			m === x && !dt(e) && (f.value = e instanceof Error ? e.message : "任务列表加载失败");
		} finally {
			m === x && (d.value = !1, S = null, !p && P() ? F(0, !0) : te());
		}
	}
	function L(e) {
		e !== p.value && (p.value = e, clearTimeout(C), clearTimeout(w), e && !document.hidden ? F(0, !0) : (++T, S?.abort(), ++x, d.value = !1));
	}
	function R(e) {
		e !== A && (A = e, !S && P() && p.value && !document.hidden && F(0, !0));
	}
	function z(e, t = !0) {
		Object.assign(n, t ? {
			...Fe(),
			...e
		} : e), r.value = 1, l.value = /* @__PURE__ */ new Set();
	}
	function B(e) {
		Object.assign(n, e);
	}
	function V(e) {
		clearTimeout(h);
		let r = e.trim();
		if (r === (n.target || "")) return;
		let i = { value: r };
		g = i, clearTimeout(C), clearTimeout(w), ++T, ++x, S?.abort(), B({
			...n,
			target: r
		}), t(() => {
			g === i && (g = void 0);
		});
	}
	function re(e) {
		m.value = e, clearTimeout(h), h = setTimeout(() => V(e), 250);
	}
	function H() {
		clearTimeout(h), m.value = "", V("");
	}
	function U(e) {
		if (e === "team_id") {
			B({
				...n,
				team_id: ""
			});
			return;
		}
		let t = Jr.find((t) => t.key === e);
		t && B(Qr(t, n));
	}
	function W(e) {
		r.value = e;
	}
	function ie(e) {
		i.value = e;
	}
	function ae(e, t) {
		let n = new Set(l.value);
		t ? n.add(e) : n.delete(e), l.value = n;
	}
	function oe(e) {
		l.value = new Set(e ? s.value.map((e) => e.id) : []);
	}
	a(() => ({
		...n,
		page: r.value,
		page_size: i.value
	}), (e, t) => {
		l.value = /* @__PURE__ */ new Set(), clearTimeout(C);
		let i = Object.keys(n).filter((n) => e[n] !== t[n]), a = i.includes("target") && g?.value === e.target;
		if (g = void 0, i.length && (c.value = {}, D = "", N = !a && i.every((e) => M.has(e)) && e.page_size === t.page_size ? 260 : 0, r.value !== 1)) {
			r.value = 1;
			return;
		}
		let o = N ?? 0;
		N = void 0, ++x, S?.abort(), F(o);
	}), a(() => n.target, (e) => {
		clearTimeout(h), m.value = e || "";
	});
	let se = () => {
		clearTimeout(C), document.hidden ? (++T, clearTimeout(w), S?.abort(), ++x, d.value = !1) : p.value && F(0, !0);
	};
	return document.addEventListener("visibilitychange", se), u(() => {
		++x, ++T, S?.abort(), clearTimeout(C), clearTimeout(w), clearTimeout(h), document.removeEventListener("visibilitychange", se);
	}), {
		filters: n,
		page: r,
		size: i,
		pages: _,
		total: o,
		items: s,
		facets: c,
		selected: l,
		loading: d,
		error: f,
		visible: p,
		targetDraft: m,
		activeFilters: v,
		hasTeamFilter: y,
		filterChips: b,
		refresh: ne,
		setVisible: L,
		setFacetsVisible: R,
		applyFilters: z,
		updateFilters: B,
		removeFilter: U,
		setPage: W,
		setSize: ie,
		onTargetInput: re,
		commitTarget: V,
		clearTargetSearch: H,
		toggle: ae,
		togglePage: oe
	};
}
// src/features/tasks/useTaskActions.ts
function Ua({ list: e, refresh: t, changed: n, notify: r }) {
	let { items: i, selected: a } = e, o = I(!1), s = I([]), c = j(() => i.value.filter((e) => a.value.has(e.id))), l = j(() => Object.fromEntries([
		"retry",
		"cancel",
		"terminate",
		"delete"
	].map((e) => [e, c.value.filter((t) => G(t, e)).length]))), u = {
		retry: "重跑",
		cancel: "取消排队",
		terminate: "终止运行",
		delete: "删除"
	};
	async function d(e, i) {
		if (!o.value && !(i === "delete" && oe(e))) {
			if (i !== "retry") {
				let t = i === "delete" ? `确定删除任务 #${e.id}？\n\n任务会从任务中心隐藏，历史审计记录仍会保留。` : e.status === "queued" ? `确定取消排队中的任务 #${e.id}？` : `确定终止任务 #${e.id}？\n\n任务会立即收口，已发出的远端请求证据会保留。`;
				if (!window.confirm(t)) return;
			}
			o.value = !0, s.value = [];
			try {
				let o = await Pe.action(e.id, i), s = K(o.data || o);
				r(i === "retry" ? s.round_id || s.bulk_round_id ? "重跑已受理，已创建所属批次的新轮次" : "任务已重新入队" : i === "delete" ? "任务已删除" : o.state === "cancelled" ? "任务已取消" : "任务已终止，原请求证据已保留"), a.value.delete(e.id), await t(), n();
			} catch (e) {
				r(`${u[i]}失败：${e instanceof Error ? e.message : String(e)}`);
			} finally {
				o.value = !1;
			}
		}
	}
	async function f(e) {
		if (o.value) return;
		let i = c.value.filter((t) => G(t, e));
		if (!i.length) return;
		let l = e === "retry" ? "原任务记录和运行日志会保留，废号或无重跑来源的任务会跳过。" : e === "cancel" ? "只取消尚未开始的排队任务。" : e === "delete" ? "任务会从任务中心隐藏，历史审计记录仍会保留。" : "运行中的任务会立即收口，已发出的远端请求证据会保留。";
		if (window.confirm(`确定${u[e]}选中的 ${i.length} 个任务吗？\n\n${l}`)) {
			o.value = !0, s.value = [];
			try {
				let o = i.map((e) => e.id), c = e === "terminate" ? await Pe.bulk(e, o, { onAccepted: (e) => {
					r(`终止请求已受理，正在等待结果（命令 ${e.command_id}）`);
				} }) : await Pe.bulk(e, o), l = Array.isArray(c.accepted) ? c.accepted : [];
				s.value = (c.skipped || []).map((e) => ({
					id: e.task_id,
					message: e.error || e.message || "操作未接受"
				}));
				let d = Number(c.accepted_count ?? l.length), f = "";
				if (e === "cancel") {
					let e = l.filter((e) => e.state === "cancelled").length, t = l.filter((e) => e.state === "cancelling").length;
					f = `已取消 ${e} 个，取消中 ${t} 个${d - e - t > 0 ? `，已受理 ${d - e - t} 个` : ""}`;
				} else f = `已${u[e]} ${d} 个`;
				let p = new Set(l.map((e) => String(e.task_id)));
				a.value = new Set([...a.value].filter((e) => !p.has(String(e)))), s.value.length && (f += `，跳过 ${s.value.length} 个`), r(f), await t(), n();
			} catch (t) {
				r(t instanceof ft ? t.message : `${u[e]}失败：${t instanceof Error ? t.message : String(t)}`);
			} finally {
				o.value = !1;
			}
		}
	}
	return {
		busy: o,
		skipped: s,
		selectedRows: c,
		counts: l,
		labels: u,
		action: d,
		bulk: f
	};
}
// src/features/tasks/TaskCenter.vue?vue&type=script&setup=true&lang.ts
var Wa = {
	class: "tc-root",
	"aria-label": "统一任务中心"
}, Ga = { class: "ui-list tc-workspace" }, Ka = {
	class: "ui-list-count tc-count",
	role: "status"
}, qa = {
	class: "tc-target-search",
	role: "search"
}, Ja = ["value", "onKeydown"], Ya = {
	key: 0,
	class: "tc-selection",
	role: "status"
}, Xa = {
	key: 1,
	class: "tc-bulk-actions",
	role: "group",
	"aria-label": "选中任务批量操作"
}, Za = ["disabled", "onClick"], Qa = ["disabled"], $a = ["role"], eo = {
	key: 1,
	class: "tc-skipped-feedback"
}, to = /* @__PURE__ */ n({
	__name: "TaskCenter",
	props: { notify: { type: Function } },
	emits: ["batch", "changed"],
	setup(e, { expose: n, emit: c }) {
		let l = e, u = c, d = Ha(), { filters: p, page: m, size: h, pages: _, total: x, items: S, facets: C, selected: T, loading: E, error: D, visible: O, targetDraft: j, activeFilters: N, hasTeamFilter: ee, filterChips: P } = d, F = I(null), ne = I(null), { busy: R, skipped: z, selectedRows: B, counts: V, labels: re, action: H, bulk: U } = Ua({
			list: d,
			refresh: K,
			changed: () => u("changed"),
			notify: (e) => ut(e, void 0, l.notify)
		}), W = I(null), ie = I(null);
		a(W, (e) => {
			d.setFacetsVisible(e === "mobile" || Jr.some((t) => t.key === e && t.kind === "select"));
		});
		function ae() {
			d.clearTargetSearch(), ie.value?.focus();
		}
		function oe() {
			p.team_id && window.TeamsPage?.navigate?.({
				view: "detail",
				team_id: p.team_id,
				section: "invitations"
			});
		}
		function se(e, t, n) {
			F.value?.open(e, t, n);
		}
		async function ce(e = {}) {
			e.filters && (e.taskId || F.value?.close?.(), d.applyFilters(e.filters)), e.taskId && (await t(), se(e.taskId, e.runId, e.stepId));
		}
		function le(e) {
			e || (W.value = null), d.setVisible(e);
		}
		function G() {
			F.value?.close();
		}
		async function K(e = {}) {
			O.value && await d.refresh(e);
		}
		function q() {
			K(), u("changed");
		}
		return n({
			open: ce,
			refresh: K,
			closeDetail: G,
			setVisible: le
		}), (e, t) => (r(), L(y, null, [o(w("section", Wa, [w("div", Ga, [
			f(lt, { filtered: A(N).length > 0 || A(ee) }, {
				actions: i(() => [
					A(p).team_id ? (r(), L("button", {
						key: 0,
						type: "button",
						class: "ui-button",
						onClick: oe
					}, "返回该 Team")) : g("", !0),
					f(Bi, {
						"model-value": A(p),
						facets: A(C),
						open: W.value === "mobile",
						"onUpdate:modelValue": A(d).updateFilters,
						"onUpdate:open": t[2] ||= (e) => W.value = e ? "mobile" : null
					}, null, 8, [
						"model-value",
						"facets",
						"open",
						"onUpdate:modelValue"
					]),
					A(N).length || A(ee) ? (r(), L("button", {
						key: 1,
						type: "button",
						class: "ui-link",
						onClick: t[3] ||= (e) => A(d).applyFilters({})
					}, "清除筛选")) : g("", !0),
					w("button", {
						type: "button",
						class: "ui-link",
						onClick: t[4] ||= (e) => ne.value?.resetColumns()
					}, "恢复列宽"),
					w("button", {
						id: "btnRefreshTasksV2",
						type: "button",
						class: "ui-button ui-refresh-button",
						disabled: A(E),
						onClick: t[5] ||= (e) => A(d).refresh()
					}, M(A(E) ? "刷新中…" : "刷新"), 9, Qa)
				]),
				default: i(() => [
					w("span", Ka, M(A(x).toLocaleString()) + " 个任务", 1),
					w("div", qa, [w("input", {
						ref_key: "targetInput",
						ref: ie,
						type: "search",
						value: A(j),
						placeholder: "搜索目标邮箱 / 账号...",
						"aria-label": "搜索任务目标",
						autocomplete: "off",
						onInput: t[0] ||= (e) => A(d).onTargetInput(e.target.value),
						onKeydown: [t[1] ||= v(k((e) => A(d).commitTarget(A(j)), ["prevent"]), ["enter"]), v(k(ae, ["prevent"]), ["esc"])]
					}, null, 40, Ja), A(j) ? (r(), L("button", {
						key: 0,
						type: "button",
						class: "tc-target-search__clear",
						"aria-label": "清空目标搜索",
						title: "清空目标搜索",
						onClick: ae
					}, "×")) : g("", !0)]),
					A(B).length ? (r(), L("span", Ya, "已选 " + M(A(B).length) + " 项", 1)) : g("", !0),
					A(B).length ? (r(), L("div", Xa, [(r(), L(y, null, s([
						"retry",
						"cancel",
						"terminate",
						"delete"
					], (e) => w("button", {
						key: e,
						type: "button",
						class: b(["ui-button", { "ui-button--danger": e === "delete" || e === "terminate" }]),
						disabled: A(R) || !A(V)[e],
						onClick: (t) => A(U)(e)
					}, M(A(re)[e]) + M(A(V)[e] ? `（${A(V)[e]}）` : ""), 11, Za)), 64))])) : g("", !0),
					f(Ve, {
						items: A(P),
						onRemove: A(d).removeFilter
					}, null, 8, ["items", "onRemove"])
				]),
				_: 1
			}, 8, ["filtered"]),
			A(D) && A(S).length || A(z).length ? (r(), L("div", {
				key: 0,
				class: b(["ui-list-feedback tc-feedback", { "is-error": A(D) && A(S).length }]),
				role: A(D) && A(S).length ? "alert" : "status"
			}, [A(D) && A(S).length ? (r(), L(y, { key: 0 }, [w("span", null, M(A(D)), 1), w("button", {
				type: "button",
				class: "ui-link",
				onClick: t[6] ||= (e) => A(d).refresh()
			}, "重试")], 64)) : g("", !0), A(z).length ? (r(), L("div", eo, [w("details", null, [t[11] ||= w("summary", null, "查看跳过原因", -1), w("ul", null, [(r(!0), L(y, null, s(A(z), (e) => (r(), L("li", { key: e.id }, "#" + M(e.id) + "：" + M(e.message), 1))), 128))])]), w("button", {
				type: "button",
				class: "ui-link tc-feedback-dismiss",
				"aria-label": "关闭跳过原因",
				onClick: t[7] ||= (e) => z.value = []
			}, "关闭")])) : g("", !0)], 10, $a)) : g("", !0),
			f(Va, {
				ref_key: "table",
				ref: ne,
				filters: A(p),
				facets: A(C),
				"open-filter": W.value,
				"onUpdate:openFilter": t[8] ||= (e) => W.value = e,
				"onUpdate:filters": A(d).updateFilters,
				items: A(S),
				selected: A(T),
				loading: A(E),
				error: A(D),
				busy: A(R),
				onSelect: A(d).toggle,
				onSelectPage: A(d).togglePage,
				onDetail: se,
				onAction: A(H),
				onBatch: t[9] ||= (e, t) => u("batch", e, t),
				onRetry: t[10] ||= (e) => A(d).refresh()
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
			f(ct, {
				page: A(m),
				size: A(h),
				"onUpdate:page": A(d).setPage,
				"onUpdate:size": A(d).setSize,
				pages: A(_),
				total: A(x),
				busy: A(E)
			}, null, 8, [
				"page",
				"size",
				"onUpdate:page",
				"onUpdate:size",
				"pages",
				"total",
				"busy"
			])
		])], 512), [[te, A(O)]]), f(Or, {
			ref_key: "detail",
			ref: F,
			onRefresh: q
		}, null, 512)], 64));
	}
});
// src/main.ts
function no(e, t = {}) {
	return N(to, t).mount(e);
}
export { no as mountTaskCenter };
