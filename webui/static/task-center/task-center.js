import { $ as e, A as t, C as n, F as r, K as i, L as a, M as o, N as s, R as c, S as l, T as u, U as d, V as f, W as p, _ as m, a as h, at as g, c as _, d as v, et as y, f as b, ft as x, g as S, h as C, ht as w, i as T, j as E, k as D, l as O, m as k, mt as A, n as j, nt as M, o as ee, pt as te, q as N, s as ne, st as P, t as F, ut as I, v as L, x as R } from "./_plugin-vue_export-helper-BjR0h-zT.js";
import { n as z } from "./time-DOD6oyhP.js";
import { A as re, B, C as V, D as H, E as U, F as W, H as ie, I as ae, L as oe, M as se, N as ce, O as le, P as G, R as K, S as q, T as J, V as ue, _ as de, a as fe, b as pe, c as me, d as Y, f as he, g as ge, h as _e, i as ve, j as ye, k as be, l as xe, m as Se, n as Ce, o as we, p as Te, r as Ee, s as De, t as Oe, u as ke, v as Ae, w as je, x as X, y as Me, z as Ne } from "./DiagnosticPanel-BfqG_J37.js";
import { n as Pe, t as Fe } from "./tasks-CZxXcv3L.js";
import { a as Ie, i as Le, n as Re } from "./taskIds-BlchWwUp.js";
import { t as ze } from "./errorLabels-BBfo7YJe.js";
import { n as Be, r as Z, t as Ve } from "./ListFilterSummary-8Ot7gR5M.js";
import { t as He } from "./FilterRadio-CFw_LniE.js";
import { n as Ue, t as We } from "./ColumnResizer-CQJ5BWt2.js";
import { t as Ge } from "./MobileListTools-BoCZQrpr.js";
import { n as Ke } from "./usePageScroll-LtKp46lw.js";
import { C as qe, E as Je, O as Ye, S as Xe, T as Ze, _ as Qe, c as $e, d as et, f as tt, g as nt, l as rt, o as it, p as at, s as ot, v as st, w as ct, x as lt } from "./ChoiceSurface-B-5fEs9P.js";
import { t as ut } from "./ListPagination-BPrxmoJH.js";
import { t as dt } from "./ListToolbar-DcggJyU2.js";
import { t as ft } from "./toast-T1KNFB7d.js";
import { n as pt } from "./client-B5R_MNgP.js";
import { t as mt } from "./bulkMutations-3wwPI3-H.js";
// src/features/tasks/detail/readContext.ts
var ht = (e) => e instanceof Error ? e.message : "读取失败，请重试";
// src/features/tasks/detail/useTaskEventStream.ts
function gt(e, t) {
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
				t.current(v) && y === d && (a.value = ht(e));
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
function _t(e, t) {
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
				t.current(g) && T === b && (s.value = ht(e));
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
function vt(t = Pe, n = () => {}) {
	let r = M(!1), i = M(!0), a = M(null), o = M(null), s = g(null), c = g(null), l = M("events"), u = M(null), d = M(""), f = M(""), p = M(!1), m = k(() => s.value?.runs || []), h = k(() => m.value.find((e) => Le(e.id, o.value))), _ = 0, v = 0, y = null, b, x = new AbortController(), S = !1;
	function C() {
		b !== void 0 && clearTimeout(b), b = void 0;
	}
	function w() {
		_ += 1, x.abort(), x = new AbortController(), y = null, O.invalidate(), A.invalidate(), p.value = !1, C();
	}
	let T = (e) => e === _ && r.value, E = () => r.value && i.value && !!a.value, D = {
		taskId: a,
		runId: o,
		canRead: E,
		version: () => _,
		current: T,
		signal: () => x.signal
	}, O = gt(t, D), A = _t(t, {
		...D,
		stepFilter: u,
		tab: l
	}), { events: j, eventsError: ee, eventsLoading: te, eventsMode: N, eventsEarlier: ne, eventsMore: P, loadEvents: F } = O, { logs: I, logsError: L, logsLoading: R, logsMode: z, logsEarlier: re, logsMore: B, logsAvailable: V, logStartCursor: H, logSize: U, logUnavailableReason: W, logSearch: ie, searchLogs: ae, loadLogs: se } = A;
	function ce() {
		C(), E() && (!s.value || oe(s.value)) && (b = setTimeout(() => void q(!0), 2e3));
	}
	function le() {
		O.clearRun(), A.clearRun(), c.value = null, f.value = "";
	}
	async function G(e) {
		if (a.value && o.value) try {
			let n = await t.progress(a.value, o.value, x.signal);
			if (!T(e)) return;
			c.value = n.progress, f.value = "";
		} catch (t) {
			T(e) && (f.value = ht(t));
		}
	}
	function K() {
		return q(!1);
	}
	function q(e) {
		if (!E() || !a.value) return Promise.resolve();
		if (e && s.value || (p.value = !0), y) return y;
		let t = _, n = ++v;
		return y = J(t, n, e).finally(() => {
			T(t) && n === v && (y = null, p.value = !1, ce());
		}), y;
	}
	async function J(e, r, i) {
		if (a.value) {
			C();
			try {
				let c = await t.detail(a.value, x.signal);
				if (!T(e) || r !== v) return;
				s.value = c.task;
				let u = c.task.runs || [];
				if (o.value && !u.some((e) => Le(e.id, o.value))) {
					le(), d.value = `所选运行 #${o.value} 不存在或已不可用，请选择其他运行。`;
					return;
				}
				let f = o.value || c.task.last_run_id || u.at(-1)?.id || null, p = u.some((e) => Le(e.id, f)) ? f : u.at(-1)?.id || null;
				if (p !== o.value && (le(), o.value = p), d.value = "", o.value) {
					let t = i && Le(O.loadedRun(), o.value), n = i && Le(A.loadedRun(), o.value);
					await Promise.allSettled([
						G(e),
						F("incremental", t),
						...l.value === "logs" ? [se("incremental", n)] : []
					]);
				}
				if (!T(e)) return;
				!oe(c.task) && !S && (S = !0, n());
			} catch (t) {
				T(e) && (d.value = ht(t));
			}
		}
	}
	function ue(e, t, n) {
		return w(), r.value = !0, a.value = Ie(e), o.value = Re(t), s.value = null, d.value = "", l.value = "events", ie.value = "", u.value = n || null, S = !1, le(), K();
	}
	function de() {
		r.value = !1, w();
	}
	function fe(e) {
		if (e = Ie(e), !Le(e, o.value)) return w(), o.value = e, u.value = null, le(), K();
	}
	function pe(e) {
		if (l.value = e, e === "logs") return se();
	}
	function me(e) {
		i.value !== e && (i.value = e, e ? r.value && q(!0) : w());
	}
	return e(de), {
		opened: r,
		taskId: a,
		runId: o,
		task: s,
		runs: m,
		selectedRun: h,
		progress: c,
		events: j,
		logs: I,
		tab: l,
		stepFilter: u,
		error: d,
		progressError: f,
		eventsError: ee,
		logsError: L,
		loading: p,
		eventsLoading: te,
		logsLoading: R,
		eventsMode: N,
		logsMode: z,
		eventsEarlier: ne,
		eventsMore: P,
		logsEarlier: re,
		logsMore: B,
		logsAvailable: V,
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
		loadEvents: F,
		loadLogs: se
	};
}
// src/features/tasks/detail/TaskFailure.vue?vue&type=script&setup=true&lang.ts
var yt = {
	key: 1,
	class: "tc-progress-failure tc-task-failure"
}, bt = { key: 0 }, xt = { key: 1 }, St = {
	key: 2,
	class: "tc-failure-secondary"
}, Ct = { key: 3 }, wt = { key: 0 }, Tt = { key: 1 }, Et = { key: 2 }, Dt = /* @__PURE__ */ n({
	__name: "TaskFailure",
	props: {
		failure: {},
		execution: {},
		status: {},
		suppressInferredFailure: { type: Boolean }
	},
	emits: ["child"],
	setup(e, { emit: t }) {
		let n = e, i = t, o = k(() => n.failure && Y(n.failure) ? n.failure : null), s = k(() => n.suppressInferredFailure && o.value ? null : n.failure), c = (e) => J(e).replace(/\s+/g, " ").trim(), l = k(() => {
			let e = o.value, t = n.execution;
			if (!n.suppressInferredFailure || !e || !t) return !1;
			let r = c(e.message), i = c(t.error_message), a = c(e.error_info?.display_code || e.error_info?.code), s = c(t.error_info?.display_code || t.error_info?.code);
			if (!(/^SYS-DIAG-/i.test(s) || /_diagnostics_missing$/.test(s)) || !a || a !== s) return !1;
			let l = c(e.error_info?.cause_summary || e.error_info?.summary), u = c(t.error_info?.cause_summary || t.error_info?.summary);
			return l && u && l !== u ? !1 : !i || !!r && i === r;
		}), u = k(() => l.value ? null : n.execution), d = k(() => !!(u.value?.error_message || u.value?.error_info)), f = k(() => (s.value?.country_failures || []).filter((e) => J(e.country).trim())), p = k(() => {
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
			if (!r && !i && n && !h.includes(n) && n !== t) return B("stage", n);
			let a = e.label ? B("stage", e.label) || e.label : e.step_id ? B("stage", e.step_id) : "阶段记录缺失", o = r ? t && !h.includes(t) && t !== "refresh_token" ? t : n : t, c = o && !h.includes(o) && !(r && [
				"refresh_token",
				"plan_check",
				"plan_request"
			].includes(o)) ? B("stage", o) : "";
			return c && c !== a ? `${a} · ${c}` : a;
		}), _ = k(() => d.value ? W(u.value?.error_info, u.value?.error_message) : ""), y = k(() => {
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
		])) : s.value || d.value ? (r(), L("details", yt, [
			C("summary", null, [
				s.value ? (r(), L("strong", bt, w(I(Y)(s.value) ? "历史失败位置" : "失败位置") + "：" + w(g.value), 1)) : (r(), L("strong", xt, "执行失败")),
				C("span", null, w(p.value || _.value), 1),
				s.value && d.value && !y.value ? (r(), L("span", St, "执行错误：" + w(_.value), 1)) : m("", !0),
				u.value?.error_info?.display_code ? (r(), L("small", Ct, w(u.value.error_info.display_code), 1)) : m("", !0)
			]),
			f.value.length ? (r(), L("ul", wt, [(r(!0), L(v, null, a(f.value, (e, t) => (r(), L("li", { key: t }, w(e.country) + "：" + w(e.summary || "诊断记录不完整"), 1))), 128))])) : m("", !0),
			s.value?.event_id ? (r(), L("p", Tt, "关联事件 " + w(s.value.event_id), 1)) : m("", !0),
			s.value?.reconcile_required || ["request_unknown", "attention_required"].includes(I(J)(e.status)) ? (r(), L("p", Et, "原请求证据已保留")) : m("", !0),
			C("pre", null, w(JSON.stringify(b.value, null, 2)), 1)
		])) : m("", !0);
	}
}), Ot = {
	class: "tc-team-child-tasks",
	"aria-label": "Team 子任务执行列表"
}, kt = { class: "tc-team-child-tasks__heading" }, At = {
	key: 0,
	class: "tc-detail-muted"
}, jt = {
	key: 1,
	class: "tc-detail-muted"
}, Mt = {
	key: 2,
	class: "tc-detail-muted"
}, Nt = {
	key: 3,
	class: "tc-team-child-task-list"
}, Pt = { class: "tc-team-child-task__main" }, Ft = { class: "tc-team-child-task__id" }, It = { class: "tc-team-child-task__facts" }, Lt = { key: 0 }, Rt = [
	"disabled",
	"title",
	"aria-label",
	"onClick"
], zt = {
	key: 0,
	class: "tc-team-child-task__unavailable"
}, Bt = /* @__PURE__ */ n({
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
		})), s = k(() => J(n.parentStatus).toLowerCase()), c = k(() => [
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
			].includes(J(e.status).toLowerCase())), t = J(e?.current_stage).toLowerCase();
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
		].includes(J(e.status).toLowerCase())) ? l.value : s.value === "running" || s.value === "queued" || s.value === "pending" ? "执行中" : Ae(s.value)), d = k(() => Ae(s.value));
		function f(e) {
			return J(e.label).trim() || (e.task_type === "team_invite" ? "发送邀请" : e.task_type === "team_accept" ? "成员认证、接受邀请与保存" : B("task_type", e.task_type));
		}
		function p(e) {
			let t = J(e.current_stage_label).trim();
			if (t) return t;
			let n = J(e.current_stage).trim();
			return n ? B("stage", n) : "—";
		}
		function h(e) {
			if (e.duration_ms != null && Number.isFinite(Number(e.duration_ms))) return ae(e.duration_ms);
			let t = Date.parse(J(e.started_at)), n = Date.parse(J(e.completed_at));
			return Number.isFinite(t) && Number.isFinite(n) && n >= t ? ae(n - t) : "—";
		}
		function g(e) {
			let t = ge(e.error_info), n = Object.keys(t).length ? ze(t) : "", r = J(e.error_message).trim();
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
		return (e, t) => (r(), L("div", Ot, [C("div", kt, [C("strong", null, w(u.value), 1), C("small", null, "整体状态：" + w(d.value), 1)]), !o.value.length && !c.value ? (r(), L("p", At, "等待子任务创建")) : !o.value.length && s.value === "success" ? (r(), L("p", jt, "本次无独立子任务")) : o.value.length ? (r(), L("ul", Nt, [(r(!0), L(v, null, a(o.value, (e, n) => (r(), L("li", {
			key: `${String(e.task_type || "child")}:${String(e.task_id ?? "missing-task")}:${String(e.run_id ?? "missing-run")}:${n}`,
			class: x(["tc-team-child-task", `tc-team-child-task--${_(e) ? I(Ne)(e.status) : "neutral"}`])
		}, [
			C("div", Pt, [C("strong", null, w(f(e)), 1), C("span", Ft, [R(w(e.task_id == null ? "任务编号缺失" : `任务 #${e.task_id}`), 1), e.run_id == null ? (r(), L(v, { key: 1 }, [R(" · 运行编号缺失")], 64)) : (r(), L(v, { key: 0 }, [R(" · 运行 #" + w(e.run_id), 1)], 64))])]),
			C("span", { class: x(["tc-team-child-task__status", `tc-team-child-task__status--${_(e) ? I(Ne)(e.status) : "neutral"}`]) }, w(y(e)), 3),
			C("dl", It, [
				C("div", null, [t[0] ||= C("dt", null, "当前阶段", -1), C("dd", null, w(p(e)), 1)]),
				C("div", null, [t[1] ||= C("dt", null, "耗时", -1), C("dd", null, w(h(e)), 1)]),
				g(e) ? (r(), L("div", Lt, [t[2] ||= C("dt", null, "失败原因", -1), C("dd", null, w(g(e)), 1)])) : m("", !0)
			]),
			C("button", {
				type: "button",
				disabled: !_(e),
				title: _(e) ? "查看详情" : "子任务记录不可用",
				"aria-label": _(e) ? `查看${f(e)}详情` : "子任务记录不可用",
				onClick: (t) => b(e)
			}, "查看详情", 8, Rt),
			_(e) ? m("", !0) : (r(), L("small", zt, "子任务记录不可用"))
		], 2))), 128))])) : (r(), L("p", Mt, "本次未创建独立子任务"))]));
	}
}), Vt = {
	key: 0,
	class: "tc-progress",
	"aria-label": "执行进度"
}, Ht = { class: "tc-progress-heading" }, Ut = ["data-step-count"], Wt = [
	"aria-pressed",
	"title",
	"onClick"
], Gt = { class: "tc-step-meta" }, Kt = { key: 0 }, qt = {
	key: 0,
	class: "tc-step-deps"
}, Jt = ["aria-label", "onClick"], Yt = {
	key: 1,
	class: "tc-detail-muted"
}, Xt = {
	key: 2,
	class: "tc-flow-relations"
}, Zt = { class: "tc-flow-relations__count" }, Qt = { class: "tc-flow-relations__panel" }, $t = { class: "tc-flow-relations__hint" }, en = { class: "tc-flow-relations__grid" }, tn = { class: "tc-flow-relation__head" }, nn = { class: "tc-flow-relation__status" }, rn = {
	key: 2,
	class: "tc-child-tasks"
}, an = ["onClick"], on = { id: "tc-step-title" }, sn = { class: "tc-step-dialog-body" }, cn = /* @__PURE__ */ n({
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
		let i = e, o = n, s = k(() => i.taskType === "team_join" || ["team_member_roles", "team_member_leave"].includes(i.taskType || "") && i.progress?.outcome?.is_coordinator === !0), c = k(() => i.progress?.main_steps || []), u = k(() => me(i.progress?.main_steps)), f = k(() => {
			let e = u.value.length;
			return e <= 1 ? 1 : e === 2 ? 2 : e === 3 ? 3 : e === 4 ? 4 : e === 5 ? 5 : e === 6 ? 3 : e <= 8 ? 4 : 5;
		}), p = M(null), h = k(() => c.value.find((e) => X(e) === p.value)), g = M(), _ = null, y = k(() => Me(i.progress?.outcome?.child_tasks).flatMap((e) => {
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
		})), b = k(() => i.progress?.outcome?.child_tasks || []), T = k(() => b.value.some((e) => e.available === !0 && e.task_id != null && e.run_id != null)), D = k(() => {
			let e = ge(i.progress?.debug_pause);
			if (e.state === "paused") return `调试暂停 · 等待结束调试${e.paused_at ? ` · ${z(J(e.paused_at))}` : ""}`;
			let t = i.progress?.current;
			if (!t) return "执行阶段";
			let n = t, r = c.value.find((e) => X(e) === J(n.step_id)), a = r ? q(r) : "", o = J(n.label || n.step_id), s = J(n.state).toLowerCase();
			if (s === "success" || s === "skipped") {
				let e = J(n.next_label);
				return e ? `当前：已完成${o} · 正在进入${e}` : `当前：已完成${o} · 正在进入下一阶段`;
			}
			let l = J(n.child_label);
			if (a && l && a !== l) return `当前：${a} · ${l}`;
			let u = l && l !== o ? ` · ${l}` : "";
			return `当前：${o || "执行中"}${u}`;
		}), j = k(() => i.progress?.source === "legacy_derived" ? "历史记录还原" : i.progress?.source === "insufficient_evidence" ? "无细分阶段记录" : "按实际执行顺序与依赖排列");
		function ee(e) {
			return [
				q(e),
				De(e),
				...fe(e),
				...we(e).filter((e) => e.label === "过程记录").map((e) => e.value),
				e.reason || e.message,
				"点击筛选事件和日志"
			].filter(Boolean).join(" · ");
		}
		function te(e) {
			return X(e) === i.filter || !!(i.filter && e.raw_stages?.includes(i.filter));
		}
		async function N(e) {
			_ = document.activeElement instanceof HTMLElement ? document.activeElement : null, p.value = X(e), await t(), g.value?.open || g.value?.showModal();
		}
		function ne() {
			g.value?.close(), p.value = null, _?.isConnected && _.focus({ preventScroll: !0 }), _ = null;
		}
		function P(e) {
			let t = g.value?.querySelector(".tc-step-dialog-body");
			!t || e.ctrlKey || e.shiftKey || !e.deltaY || t.contains(e.target) || t.scrollHeight <= t.clientHeight || (e.preventDefault(), t.scrollTop += e.deltaY * (e.deltaMode === 1 ? 16 : e.deltaMode === 2 ? t.clientHeight : 1));
		}
		return d(() => [i.context, i.active], ne), E(() => g.value?.close()), (t, n) => e.progress ? (r(), L("section", Vt, [
			s.value ? (r(), S(Bt, {
				key: 0,
				children: b.value,
				"parent-status": e.progress.outcome.status,
				onChild: n[0] ||= (e, t) => o("child", e, t)
			}, null, 8, ["children", "parent-status"])) : (r(), L(v, { key: 1 }, [
				C("div", Ht, [C("strong", null, w(D.value), 1), C("small", null, w(j.value), 1)]),
				u.value.length ? (r(), L("ul", {
					key: 0,
					class: "tc-progress-track",
					"data-step-count": u.value.length,
					style: A({ "--tc-step-cols": String(f.value) }),
					"aria-label": "执行阶段，排列不代表固定顺序"
				}, [(r(!0), L(v, null, a(u.value, (e) => (r(), L("li", {
					key: I(X)(e),
					class: x([
						"tc-step",
						`tc-step--${I(V)(e)}`,
						{ "tc-step--selected": te(e) }
					])
				}, [C("button", {
					type: "button",
					class: "tc-step-select",
					"aria-pressed": te(e),
					title: ee(e),
					onClick: (t) => o("filter", te(e) ? null : I(X)(e))
				}, [
					n[4] ||= C("span", {
						class: "tc-step-dot",
						"aria-hidden": "true"
					}, null, -1),
					C("strong", null, w(I(q)(e)), 1),
					C("span", Gt, [
						R(w(I(De)(e)), 1),
						I(pe)(e) == null ? m("", !0) : (r(), L("small", Kt, " · " + w(I(ae)(I(pe)(e))), 1)),
						(r(!0), L(v, null, a(I(fe)(e), (e) => (r(), L("small", { key: e }, " · " + w(e), 1))), 128))
					]),
					I(ve)(e, c.value).length ? (r(), L("span", qt, [(r(!0), L(v, null, a(I(ve)(e, c.value), (e) => (r(), L("em", {
						key: e,
						class: "tc-step-dep-chip"
					}, w(e), 1))), 128))])) : m("", !0)
				], 8, Wt), C("button", {
					type: "button",
					class: "tc-step-inspect",
					"aria-label": `查看${I(q)(e)}的时间、阶段事件与子步骤`,
					title: "查看阶段关系与证据",
					"aria-haspopup": "dialog",
					onClick: (t) => N(e)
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
				})], -1)]], 8, Jt)], 2))), 128))], 12, Ut)) : (r(), L("p", Yt, "此运行没有完整步骤快照，可继续查看事件、日志和诊断资源。")),
				c.value.length ? (r(), L("details", Xt, [C("summary", null, [n[6] ||= C("span", { class: "tc-flow-relations__title" }, "依赖与完整阶段记录", -1), C("span", Zt, w(c.value.length) + " 个阶段", 1)]), C("div", Qt, [C("p", $t, w(e.progress.structure?.parallelism === "explicit" ? "并行分组来自执行记录；依赖关系单独显示。" : "已记录的阶段按首次出现时间排列；未记录的并行关系不作推断。"), 1), C("div", en, [(r(!0), L(v, null, a(c.value, (e) => (r(), L("div", {
					key: I(X)(e),
					class: "tc-flow-relation"
				}, [C("div", tn, [C("strong", null, w(I(q)(e)), 1), C("span", nn, w(I(De)(e)), 1)]), l(Ee, {
					step: e,
					siblings: c.value
				}, null, 8, ["step", "siblings"])]))), 128))])])])) : m("", !0)
			], 64)),
			l(Dt, {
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
			!s.value && y.value.length ? (r(), L("div", rn, [n[7] ||= C("strong", null, "独立子任务", -1), (r(!0), L(v, null, a(y.value, (e) => (r(), L("button", {
				key: e.task_id,
				type: "button",
				onClick: (t) => o("child", e.task_id, e.run_id)
			}, w(I(B)("task_type", I(J)(e.task_type))) + " #" + w(e.task_id) + " · " + w(I(Ae)(e.status)), 9, an))), 128))])) : m("", !0),
			C("dialog", {
				ref_key: "inspector",
				ref: g,
				class: "tc-step-dialog",
				"aria-labelledby": "tc-step-title",
				onCancel: O(ne, ["prevent"]),
				onClose: n[2] ||= (e) => p.value = null,
				onWheel: O(P, ["stop"]),
				onClick: n[3] ||= (e) => {
					e.target === g.value && ne();
				}
			}, [C("header", null, [C("h3", on, w(h.value ? I(q)(h.value) : "步骤详情"), 1), C("button", {
				type: "button",
				autofocus: "",
				onClick: ne
			}, "关闭")]), C("div", sn, [h.value ? (r(), S(Ce, {
				key: 0,
				step: h.value,
				siblings: c.value
			}, null, 8, ["step", "siblings"])) : m("", !0)])], 544)
		])) : m("", !0);
	}
}), ln = { class: "tc-detail-header" }, un = { id: "tc-detail-title" }, dn = { key: 0 }, fn = ["title"], pn = {
	key: 1,
	class: "tc-detail-run"
}, mn = ["value", "disabled"], hn = ["value"], gn = {
	key: 1,
	value: ""
}, _n = ["value"], vn = { class: "tc-detail-header-actions" }, yn = ["disabled"], bn = {
	key: 0,
	class: "tc-detail-error",
	role: "alert"
}, xn = { key: 0 }, Sn = ["disabled"], Cn = {
	key: 1,
	class: "tc-detail-empty",
	role: "status"
}, wn = {
	key: 0,
	class: "tc-detail-notice"
}, Tn = {
	key: 1,
	class: "tc-detail-notice"
}, En = {
	key: 3,
	class: "tc-detail-error",
	role: "status"
}, Dn = { class: "tc-detail-view-toolbar" }, On = [
	"id",
	"data-detail-tab",
	"aria-selected",
	"aria-controls",
	"tabindex",
	"onClick"
], kn = {
	key: 0,
	class: "tc-detail-read-toolbar"
}, An = ["aria-pressed", "disabled"], jn = ["aria-pressed", "disabled"], Mn = {
	id: "tc-detail-panel-events",
	role: "tabpanel",
	"aria-labelledby": "tc-detail-tab-events",
	tabindex: "0"
}, Nn = {
	key: 0,
	class: "tc-detail-error",
	role: "alert"
}, Pn = ["disabled"], Fn = {
	key: 1,
	class: "tc-detail-notice"
}, In = {
	key: 2,
	class: "tc-detail-empty",
	role: "status"
}, Ln = { class: "tc-event-meta" }, Rn = ["data-level"], zn = { class: "tc-event-stage" }, Bn = {
	key: 0,
	class: "tc-event-step"
}, Vn = ["data-state"], Hn = { class: "tc-event-id" }, Un = {
	key: 0,
	class: "tc-technical"
}, Wn = ["disabled"], Gn = {
	id: "tc-detail-panel-logs",
	role: "tabpanel",
	"aria-labelledby": "tc-detail-tab-logs",
	tabindex: "0"
}, Kn = {
	key: 0,
	class: "tc-detail-error",
	role: "alert"
}, qn = ["disabled"], Jn = { class: "tc-log-toolbar" }, Yn = ["disabled"], Xn = ["disabled"], Zn = ["disabled"], Qn = {
	class: "tc-log-view",
	role: "group",
	"aria-label": "日志显示方式"
}, $n = ["aria-pressed"], er = ["aria-pressed"], tr = ["href"], nr = ["href"], rr = { key: 2 }, ir = {
	key: 1,
	class: "tc-detail-notice"
}, ar = {
	key: 2,
	class: "tc-detail-notice",
	role: "status"
}, or = ["disabled"], sr = {
	key: 4,
	class: "tc-detail-notice"
}, cr = {
	key: 5,
	class: "tc-detail-empty",
	role: "status"
}, lr = ["data-level"], ur = { class: "tc-event-meta" }, dr = ["data-level"], fr = { class: "tc-log-stage" }, pr = { key: 0 }, mr = {
	key: 0,
	class: "tc-log-raw"
}, hr = {
	key: 1,
	class: "tc-log-message"
}, gr = {
	key: 2,
	class: "tc-log-truncation"
}, _r = {
	key: 3,
	class: "tc-technical"
}, vr = ["disabled"], yr = {
	id: "tc-detail-panel-artifacts",
	role: "tabpanel",
	"aria-labelledby": "tc-detail-tab-artifacts",
	tabindex: "0"
}, br = {
	key: 0,
	class: "tc-artifact"
}, xr = { key: 0 }, Sr = { class: "tc-artifact-links" }, Cr = ["href"], wr = ["href"], Tr = ["href"], Er = {
	key: 1,
	class: "tc-detail-empty"
}, Dr = {
	key: 2,
	class: "tc-technical"
}, Or = { class: "tc-detail-footer" }, kr = {
	key: 1,
	role: "status"
}, Ar = /* @__PURE__ */ n({
	__name: "TaskDetail",
	emits: ["close", "refresh"],
	setup(e, { expose: n, emit: i }) {
		let s = i, c = vt(void 0, () => s("refresh")), { opened: u, taskId: f, runId: p, task: h, runs: g, selectedRun: _, progress: y, events: T, logs: D, tab: A, stepFilter: j, error: te, progressError: P, eventsError: F, logsError: re, loading: V, eventsLoading: H, logsLoading: U, eventsMode: W, logsMode: ie, eventsEarlier: oe, eventsMore: se, logsEarlier: ce, logsMore: le, logsAvailable: G, logStartCursor: K, logSize: ue, logUnavailableReason: fe, logSearch: pe } = c, me = M(), Y = M(), he = M(0), _e = M("text"), ve = M(""), be = Intl.DateTimeFormat().resolvedOptions().timeZone, Ce = [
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
		], we = k(() => y.value?.main_steps || []), Ee = k(() => we.value.find((e) => X(e) === j.value || !!(j.value && e.raw_stages?.includes(j.value)))), De = k(() => de(T.value.filter((e) => Te(e, j.value, we.value)))), Oe = k(() => D.value), Me = (e) => f.value && p.value ? Pe.logDownloadUrl(f.value, p.value, e, {
			stage: j.value || void 0,
			q: pe.value || void 0
		}) : "", Fe = k(() => ({
			not_configured: "此运行没有保存日志文件",
			file_missing: "日志文件已不存在，历史内容可能未采集或已被清理",
			path_rejected: "日志文件路径不可用",
			read_failed: "日志文件暂时无法读取",
			incomplete_last_line: "日志文件末尾有尚未完整保存的记录；其余完整内容可正常阅读"
		})[fe.value || ""] || "当前 Run 没有可用运行日志，可查看事件时间线"), Ie = k(() => De.value.map((e) => {
			let t = ke(e), n = Se(e.detail);
			return {
				event: e,
				state: t,
				timestamp: z(e.created_at),
				stageLabel: e.stage_label || B("stage", e.stage),
				association: Ye(e),
				stateLabel: t ? Ae(t) : "记录",
				detailJson: n ? JSON.stringify(n, null, 2) : null
			};
		})), Re = /* @__PURE__ */ new WeakMap(), ze = 0, Be = k(() => Oe.value.map((e) => {
			Re.has(e) || Re.set(e, ++ze);
			let t = Se(e.fields);
			return {
				item: e,
				key: Re.get(e),
				timestamp: e.ts ? z(e.ts) : "时间缺失",
				detailJson: t ? JSON.stringify(t, null, 2) : null,
				rawJson: JSON.stringify(e, null, 2)
			};
		})), Z = k(() => p.value ? _.value : h.value), Ve = k(() => h.value?.email_snapshot || h.value?.email || (h.value?.account_id ? `账号 #${h.value.account_id}` : h.value?.target_id || "执行记录与诊断")), He = k(() => (h.value?.resources || []).filter((e) => !p.value || Le(e.run_id, p.value))), Ue = k(() => _.value?.debug_artifacts), We = k(() => ge(_.value?.debug_pause || y.value?.debug_pause)), Ge = null, Ke = !1, qe = 0, Je = () => JSON.stringify([
			f.value,
			p.value,
			A.value,
			j.value,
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
			u.value && (qe += 1, Ke = !1, c.close(), Ge?.isConnected && Ge.focus({ preventScroll: !0 }), Ge = null, s("close"));
		}
		function Ze() {
			me.value?.close(), Xe();
		}
		async function Qe(e, n, r) {
			u.value || (Ge = document.activeElement instanceof HTMLElement ? document.activeElement : null), he.value = 0, c.setVisible(!document.hidden);
			let i = c.open(e, n, r);
			return await t(), !me.value?.open && u.value && me.value?.showModal(), i;
		}
		function $e(e) {
			e || (qe += 1, Ke = !1), c.setVisible(e);
		}
		function et() {
			$e(!document.hidden);
		}
		function tt(e) {
			he.value = 0, c.selectRun(e.target.value);
		}
		async function nt(e) {
			he.value = 0, await c.selectTab(e), await t(), Y.value && (Y.value.scrollTop = 0);
		}
		function rt(e) {
			if (![
				"ArrowLeft",
				"ArrowRight",
				"Home",
				"End"
			].includes(e.key)) return;
			let t = Ce.findIndex((e) => e.id === A.value), n = e.key === "Home" ? 0 : e.key === "End" ? Ce.length - 1 : (t + (e.key === "ArrowRight" ? 1 : -1) + Ce.length) % Ce.length;
			e.preventDefault(), nt(Ce[n].id), e.currentTarget.querySelector(`[data-detail-tab="${Ce[n].id}"]`)?.focus();
		}
		async function it(e) {
			let n = ++qe, r = Je();
			Ke = !0;
			let i = Y.value?.scrollHeight || 0, a = Y.value?.scrollTop || 0;
			A.value === "events" && e !== "previous" ? await c.loadEvents(e) : await c.loadLogs(e), await t(), n === qe && r === Je() && (Y.value && e === "previous" ? Y.value.scrollTop = a + Y.value.scrollHeight - i : Y.value && e !== "next" && (Y.value.scrollTop = e === "tail" ? Y.value.scrollHeight : 0), he.value = 0, Ke = !1);
		}
		function at() {
			Y.value && (Y.value.scrollTop = Y.value.scrollHeight), he.value = 0;
		}
		function ot(e) {
			let t = Y.value;
			me.value && me.value.scrollHeight > me.value.clientHeight + 1 || e.defaultPrevented || e.target instanceof Element && e.target.closest(".tc-step-dialog") || !t || e.ctrlKey || e.shiftKey || t.contains(e.target) || !e.deltaY || t.scrollHeight <= t.clientHeight || (e.preventDefault(), t.scrollTop += e.deltaY * (e.deltaMode === 1 ? 16 : e.deltaMode === 2 ? t.clientHeight : 1));
		}
		return d([T, D], async ([e, n], [r, i]) => {
			if (Ke) return;
			let a = Y.value, o = !a || a.scrollTop + a.clientHeight >= a.scrollHeight - 40, s = A.value === "events" ? e.length - r.length : A.value === "logs" ? n.length - i.length : 0;
			s <= 0 || (await t(), o ? at() : he.value += s);
		}), d([
			f,
			p,
			A,
			j,
			pe
		], () => {
			qe += 1, Ke = !1;
		}), d(pe, (e) => {
			ve.value = e;
		}), d(j, () => {
			he.value = 0, Y.value && (Y.value.scrollTop = 0);
		}), o(() => {
			et(), document.addEventListener("visibilitychange", et);
		}), E(() => {
			qe += 1, document.removeEventListener("visibilitychange", et), me.value?.close();
		}), n({
			open: Qe,
			close: Ze,
			setVisible: $e
		}), (e, t) => (r(), S(b, { to: "body" }, [C("dialog", {
			ref_key: "dialog",
			ref: me,
			class: "tc-detail-dialog",
			"aria-labelledby": "tc-detail-title",
			onCancel: O(Ze, ["prevent"]),
			onClose: Xe,
			onWheel: ot
		}, [
			C("header", ln, [
				C("h2", un, [R("任务 #" + w(I(f)) + " ", 1), I(h) ? (r(), L("span", dn, w(I(B)("task_type", I(h).task_type)), 1)) : m("", !0)]),
				C("span", {
					class: "tc-detail-target",
					title: String(Ve.value),
					tabindex: "0"
				}, w(Ve.value), 9, fn),
				Z.value ? (r(), L("div", {
					key: 0,
					class: x(["tc-detail-status", `tc-detail-status--${I(Ne)(Z.value.status)}`])
				}, [C("strong", null, w(I(B)("status", Z.value.status)), 1), C("span", null, "耗时 " + w(I(ae)(Z.value.duration_ms)), 1)], 2)) : m("", !0),
				I(h) ? (r(), L("label", pn, [t[16] ||= C("span", null, "运行", -1), C("select", {
					value: I(p) || "",
					"aria-label": "选择执行实例",
					disabled: I(g).length < 2 && (!I(p) || !!I(_)),
					onChange: tt
				}, [I(p) && !I(_) ? (r(), L("option", {
					key: 0,
					value: I(p),
					disabled: ""
				}, "运行 #" + w(I(p)) + " 不可用", 9, hn)) : I(g).length ? m("", !0) : (r(), L("option", gn, "暂无运行")), (r(!0), L(v, null, a(I(g), (e) => (r(), L("option", {
					key: e.id,
					value: e.id
				}, "第 " + w(e.run_no || "—") + " 次 · " + w(I(B)("status", e.status)), 9, _n))), 128))], 40, mn)])) : m("", !0),
				C("div", vn, [C("button", {
					type: "button",
					class: "ui-refresh-button",
					disabled: I(V),
					onClick: t[0] ||= (...e) => I(c).refresh && I(c).refresh(...e)
				}, w(I(V) ? "刷新中…" : "刷新"), 9, yn), C("button", {
					type: "button",
					autofocus: "",
					"aria-label": "关闭任务详情",
					onClick: Ze
				}, "关闭")])
			]),
			I(te) ? (r(), L("div", bn, [
				R("读取任务失败：" + w(I(te)), 1),
				I(h) ? (r(), L("span", xn, "。保留上次已读取的记录。")) : m("", !0),
				C("button", {
					type: "button",
					disabled: I(V),
					onClick: t[1] ||= (...e) => I(c).refresh && I(c).refresh(...e)
				}, "重试", 8, Sn)
			])) : m("", !0),
			I(V) && !I(h) ? (r(), L("div", Cn, "正在读取任务详情…")) : m("", !0),
			I(h) ? (r(), L(v, { key: 2 }, [
				Z.value?.status === "queued" ? (r(), L("p", wn, w(I(ye)(Z.value)), 1)) : m("", !0),
				We.value.state === "paused" ? (r(), L("p", Tn, [t[17] ||= R("调试暂停，等待结束调试。", -1), We.value.hold_until ? (r(), L(v, { key: 0 }, [R("保留至 " + w(I(z)(We.value.hold_until)) + "。", 1)], 64)) : m("", !0)])) : m("", !0),
				I(y) ? m("", !0) : (r(), S(Dt, {
					key: 2,
					execution: Z.value,
					status: Z.value?.status,
					onChild: Qe
				}, null, 8, ["execution", "status"])),
				l(cn, {
					progress: I(y),
					"task-type": I(h)?.task_type,
					execution: Z.value,
					filter: I(j),
					active: I(u),
					context: `${I(f)}:${I(p)}`,
					onFilter: t[2] ||= (e) => j.value = e,
					onChild: Qe
				}, null, 8, [
					"progress",
					"task-type",
					"execution",
					"filter",
					"active",
					"context"
				]),
				I(P) ? (r(), L("p", En, [R("进度读取失败：" + w(I(P)), 1), I(y) ? (r(), L(v, { key: 0 }, [R("；保留上次快照")], 64)) : m("", !0)])) : m("", !0),
				C("div", Dn, [
					C("div", {
						class: "tc-detail-tabs",
						role: "tablist",
						"aria-label": "任务详情视图",
						onKeydown: rt
					}, [(r(), L(v, null, a(Ce, (e) => C("button", {
						id: `tc-detail-tab-${e.id}`,
						key: e.id,
						type: "button",
						role: "tab",
						"data-detail-tab": e.id,
						"aria-selected": I(A) === e.id,
						"aria-controls": `tc-detail-panel-${e.id}`,
						tabindex: I(A) === e.id ? 0 : -1,
						onClick: (t) => nt(e.id)
					}, w(e.label), 9, On)), 64))], 32),
					C("div", { class: x(["tc-detail-filter", { "is-active": !!I(j) }]) }, [C("span", null, [t[18] ||= R("当前查看：", -1), C("strong", null, w(Ee.value ? I(q)(Ee.value) : I(j) || "全流程"), 1)]), I(j) ? (r(), L("button", {
						key: 0,
						type: "button",
						onClick: t[3] ||= (e) => j.value = null
					}, "清除步骤筛选")) : m("", !0)], 2),
					I(A) === "artifacts" ? m("", !0) : (r(), L("div", kn, [C("button", {
						type: "button",
						"aria-pressed": (I(A) === "events" ? I(W) : I(ie)) === "start",
						disabled: I(H) || I(U) || !I(p),
						onClick: t[4] ||= (e) => it("start")
					}, "从头加载", 8, An), C("button", {
						type: "button",
						"aria-pressed": (I(A) === "events" ? I(W) : I(ie)) === "tail",
						disabled: I(H) || I(U) || !I(p),
						onClick: t[5] ||= (e) => it("tail")
					}, "最近记录", 8, jn)]))
				]),
				C("div", {
					ref_key: "scroller",
					ref: Y,
					class: "tc-detail-content"
				}, [
					N(C("section", Mn, [
						I(F) ? (r(), L("p", Nn, [R("事件读取失败：" + w(I(F)), 1), C("button", {
							type: "button",
							disabled: I(H),
							onClick: t[6] ||= (e) => I(c).loadEvents()
						}, "重试", 8, Pn)])) : m("", !0),
						I(oe) ? (r(), L("p", Fn, "当前展示最近记录；更早历史可通过“从头加载”读取。")) : m("", !0),
						De.value.length ? m("", !0) : (r(), L("div", In, w(I(H) ? "正在读取事件…" : I(j) ? "当前步骤暂无关联事件" : "此运行暂无事件"), 1)),
						(r(!0), L(v, null, a(Ie.value, (e) => (r(), L("article", {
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
							C("div", Ln, [
								C("time", null, w(e.timestamp), 1),
								C("span", {
									class: "tc-event-level",
									"data-level": (e.event.level || "INFO").toUpperCase()
								}, w(e.event.level || "INFO"), 9, Rn),
								C("strong", zn, w(e.stageLabel), 1),
								e.association ? (r(), L("span", Bn, w(e.association), 1)) : m("", !0),
								C("span", {
									class: "tc-event-state",
									"data-state": e.state || "info"
								}, w(e.stateLabel), 9, Vn),
								C("small", Hn, "事件 " + w(e.event.event_id || e.event.id), 1)
							]),
							C("p", null, w(e.event.message || "—"), 1),
							e.detailJson ? (r(), L("details", Un, [t[19] ||= C("summary", null, "技术详情", -1), C("pre", null, w(e.detailJson), 1)])) : m("", !0)
						], 2))), 128)),
						I(se) ? (r(), L("button", {
							key: 3,
							class: "tc-load-more",
							type: "button",
							disabled: I(H),
							onClick: t[7] ||= (e) => it("next")
						}, w(I(H) ? "正在读取…" : "继续加载后续事件"), 9, Wn)) : m("", !0)
					], 512), [[ne, I(A) === "events"]]),
					N(C("section", Gn, [
						I(re) ? (r(), L("p", Kn, [R("日志读取失败：" + w(I(re)), 1), C("button", {
							type: "button",
							disabled: I(U),
							onClick: t[8] ||= (e) => I(c).loadLogs()
						}, "重试", 8, qn)])) : m("", !0),
						C("div", Jn, [C("form", {
							class: "tc-log-search",
							role: "search",
							onSubmit: t[11] ||= O((e) => I(c).searchLogs(ve.value), ["prevent"])
						}, [
							N(C("input", {
								"onUpdate:modelValue": t[9] ||= (e) => ve.value = e,
								type: "search",
								"aria-label": "搜索本次运行完整日志",
								maxlength: "1000",
								placeholder: "搜索本次运行全部已保存日志",
								disabled: !I(G)
							}, null, 8, Yn), [[ee, ve.value]]),
							C("button", {
								type: "submit",
								disabled: I(U) || !I(G)
							}, "搜索全文", 8, Xn),
							I(pe) ? (r(), L("button", {
								key: 0,
								type: "button",
								disabled: I(U),
								onClick: t[10] ||= (e) => I(c).searchLogs("")
							}, "清除搜索", 8, Zn)) : m("", !0)
						], 32), C("div", Qn, [
							C("button", {
								type: "button",
								"aria-pressed": _e.value === "text",
								onClick: t[12] ||= (e) => _e.value = "text"
							}, "文本", 8, $n),
							C("button", {
								type: "button",
								"aria-label": "查看原始日志记录",
								"aria-pressed": _e.value === "raw",
								onClick: t[13] ||= (e) => _e.value = "raw"
							}, "原始记录", 8, er),
							I(G) && I(p) && !I(fe) ? (r(), L("a", {
								key: 0,
								href: Me("text"),
								download: ""
							}, "下载文本", 8, tr)) : m("", !0),
							I(G) && I(p) && !I(fe) ? (r(), L("a", {
								key: 1,
								href: Me("jsonl"),
								download: ""
							}, "下载 JSONL", 8, nr)) : m("", !0),
							I(G) && I(fe) ? (r(), L("small", rr, "末条记录保存完整后可下载")) : m("", !0)
						])]),
						I(G) ? (r(), L("p", ir, [
							R("已加载 " + w(I(D).length) + " 条", 1),
							I(ue) == null ? m("", !0) : (r(), L(v, { key: 0 }, [R(" · 文件 " + w((I(ue) / 1024).toFixed(1)) + " KB", 1)], 64)),
							I(K) == null ? m("", !0) : (r(), L(v, { key: 1 }, [R(" · 起始字节 " + w(I(K)), 1)], 64)),
							t[20] ||= R("。", -1),
							I(pe) || I(j) ? (r(), L(v, { key: 2 }, [R("当前条件覆盖本次运行全部已保存日志。")], 64)) : (r(), L(v, { key: 3 }, [R("下载可获取本次运行全部已保存内容。")], 64))
						])) : m("", !0),
						I(G) && I(fe) ? (r(), L("p", ar, w(Fe.value), 1)) : m("", !0),
						I(ce) && I(K) != null ? (r(), L("button", {
							key: 3,
							class: "tc-load-more",
							type: "button",
							disabled: I(U),
							onClick: t[14] ||= (e) => it("previous")
						}, "加载更早日志", 8, or)) : I(ce) ? (r(), L("p", sr, "当前为最近记录；更早内容可从头加载。")) : m("", !0),
						Oe.value.length ? m("", !0) : (r(), L("div", cr, w(I(U) ? "正在读取运行日志…" : I(G) ? I(pe) || I(j) ? "本次运行全部已保存日志中没有匹配记录" : "此运行暂无日志" : Fe.value), 1)),
						(r(!0), L(v, null, a(Be.value, (e) => (r(), L("article", {
							key: e.key,
							class: "tc-log-line",
							"data-level": (e.item.level || "INFO").toUpperCase()
						}, [
							C("div", ur, [
								C("time", null, w(e.timestamp), 1),
								C("strong", {
									class: "tc-log-level",
									"data-level": (e.item.level || "INFO").toUpperCase()
								}, w(e.item.level || "INFO"), 9, dr),
								C("span", fr, w(e.item.stage_label || e.item.stage || "未关联步骤"), 1),
								e.item.parts && e.item.parts > 1 ? (r(), L("small", pr, "长内容 " + w(e.item.part) + "/" + w(e.item.parts), 1)) : m("", !0)
							]),
							_e.value === "raw" ? (r(), L("pre", mr, w(e.rawJson), 1)) : (r(), L("pre", hr, w(e.item.message), 1)),
							e.item.truncations?.length ? (r(), L("p", gr, "部分技术字段保存时受到大小限制，请查看原始记录中的截断说明。")) : m("", !0),
							_e.value === "text" && e.detailJson ? (r(), L("details", _r, [t[21] ||= C("summary", null, "技术详情", -1), C("pre", null, w(e.detailJson), 1)])) : m("", !0)
						], 8, lr))), 128)),
						I(le) ? (r(), L("button", {
							key: 6,
							class: "tc-load-more",
							type: "button",
							disabled: I(U),
							onClick: t[15] ||= (e) => it("next")
						}, w(I(U) ? "正在读取…" : "继续加载后续日志"), 9, vr)) : m("", !0)
					], 512), [[ne, I(A) === "logs"]]),
					N(C("section", yr, [
						Ue.value?.available ? (r(), L("article", br, [
							t[22] ||= C("h3", null, "Roxy 刷新调试", -1),
							C("p", null, w(Ue.value.state === "recording" ? "正在抓包" : "诊断已保存") + " · 请求 " + w(I(ge)(Ue.value.summary).request_count || 0) + " 条", 1),
							I(_)?.result_summary?.debug_browser_kept === !0 ? (r(), L("p", xr, "失败窗口已保留，可在 Roxy 中查看。")) : m("", !0),
							C("div", Sr, [
								I(xe)(Ue.value.har_url) ? (r(), L("a", {
									key: 0,
									href: I(xe)(Ue.value.har_url),
									download: ""
								}, "下载 HAR", 8, Cr)) : m("", !0),
								I(xe)(Ue.value.page_state_url) ? (r(), L("a", {
									key: 1,
									href: I(xe)(Ue.value.page_state_url),
									download: ""
								}, "下载页面现场", 8, wr)) : m("", !0),
								I(xe)(Ue.value.screenshot_url) ? (r(), L("a", {
									key: 2,
									href: I(xe)(Ue.value.screenshot_url),
									target: "_blank",
									rel: "noopener"
								}, "查看失败截图", 8, Tr)) : m("", !0)
							])
						])) : m("", !0),
						(r(!0), L(v, null, a(He.value, (e, t) => (r(), L("article", {
							key: I(J)(e.id) || t,
							class: "tc-artifact"
						}, [
							C("h3", null, w(e.resource_type || "运行资源"), 1),
							C("p", null, w(e.provider || e.state || "—"), 1),
							C("small", null, w(I(z)(e.acquired_at || e.created_at)), 1)
						]))), 128)),
						!Ue.value?.available && !He.value.length ? (r(), L("div", Er, "当前 Run 没有诊断资源或产物")) : m("", !0),
						Z.value?.result_summary ? (r(), L("details", Dr, [t[23] ||= C("summary", null, "执行结果字段", -1), C("pre", null, w(JSON.stringify(Z.value.result_summary, null, 2)), 1)])) : m("", !0)
					], 512), [[ne, I(A) === "artifacts"]])
				], 512),
				C("footer", Or, [C("small", null, "时间按浏览器时区显示 · " + w(I(be)), 1), he.value && I(A) !== "artifacts" ? (r(), L("button", {
					key: 0,
					type: "button",
					onClick: at
				}, "有 " + w(he.value) + " 条新记录，回到底部", 1)) : I(V) || I(H) || I(U) ? (r(), L("small", kr, "正在同步记录…")) : m("", !0)])
			], 64)) : m("", !0)
		], 544)]));
	}
});
// node_modules/reka-ui/dist/shared/useGraceArea.js
function jr(e, t) {
	let n = ct(!1, 300);
	Je(() => {
		n.value = !1;
	});
	let r = M(null), i = qe();
	function a() {
		r.value = null, n.value = !1;
	}
	function o(e, t) {
		if (!t) return;
		let i = e.currentTarget, a = {
			x: e.clientX,
			y: e.clientY
		}, o = Nr(a, Mr(a, i.getBoundingClientRect()), 1), s = Pr(t.getBoundingClientRect()), c = Ir([...o, ...s]);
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
				}, c = e.value?.contains(o) || t.value?.contains(o), l = !Fr(s, r.value), u = !!o.closest("[data-grace-area-trigger]");
				c ? a() : (l || u) && (a(), i.trigger());
			}, s = e.value?.ownerDocument;
			s?.addEventListener("pointermove", o), n(() => s?.removeEventListener("pointermove", o));
		}
	}), {
		isPointerInTransit: n,
		onPointerExit: i.on
	};
}
function Mr(e, t) {
	let n = Math.abs(t.top - e.y), r = Math.abs(t.bottom - e.y), i = Math.abs(t.right - e.x), a = Math.abs(t.left - e.x);
	switch (Math.min(n, r, i, a)) {
		case a: return "left";
		case i: return "right";
		case n: return "top";
		case r: return "bottom";
		default: throw Error("unreachable");
	}
}
function Nr(e, t, n = 5) {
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
function Pr(e) {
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
function Fr(e, t) {
	let { x: n, y: r } = e, i = !1;
	for (let e = 0, a = t.length - 1; e < t.length; a = e++) {
		let o = t[e].x, s = t[e].y, c = t[a].x, l = t[a].y;
		s > r != l > r && n < (c - o) * (r - s) / (l - s) + o && (i = !i);
	}
	return i;
}
function Ir(e) {
	let t = e.slice();
	return t.sort((e, t) => e.x < t.x ? -1 : e.x > t.x ? 1 : e.y < t.y ? -1 : +(e.y > t.y)), Lr(t);
}
function Lr(e) {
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
var [Rr, zr] = /*#__PURE__*/ Ye("HoverCardRoot"), Br = /* @__PURE__ */ n({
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
		let n = e, a = t, { openDelay: o, closeDelay: s, enableTouch: l } = P(n);
		st();
		let u = Xe(n, "open", a, {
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
		return zr({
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
		}), (e, t) => (r(), S(I($e), null, {
			default: i(() => [c(e.$slots, "default", { open: I(u) })]),
			_: 3
		}));
	}
});
// node_modules/reka-ui/dist/HoverCard/utils.js
function Vr(e) {
	return (t) => t.pointerType === "touch" ? void 0 : e();
}
function Hr(e) {
	let t = [], n = document.createTreeWalker(e, NodeFilter.SHOW_ELEMENT, { acceptNode: (e) => e.tabIndex >= 0 ? NodeFilter.FILTER_ACCEPT : NodeFilter.FILTER_SKIP });
	for (; n.nextNode();) t.push(n.currentNode);
	return t;
}
// node_modules/reka-ui/dist/HoverCard/HoverCardContentImpl.js
var Ur = /* @__PURE__ */ n({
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
		let a = e, u = n, d = Qe(a), { forwardRef: f, currentElement: m } = st(), h = Rr(), { isPointerInTransit: g, onPointerExit: _ } = jr(h.triggerElement, m);
		Ze(h.isPointerInTransitRef, g, { direction: "rtl" }), _(() => {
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
			m.value && (document.addEventListener("pointerup", b), Hr(m.value).forEach((e) => e.setAttribute("tabindex", "-1"))), lt(window, "scroll", (e) => {
				e.target?.contains(h.triggerElement.value) && h.onDismiss();
			}, { capture: !0 });
		}), s(() => {
			document.removeEventListener("pointerup", b), h.hasSelectionRef.value = !1, h.isPointerDownOnContentRef.value = !1;
		}), (e, t) => (r(), S(I(et), {
			"as-child": "",
			"disable-outside-pointer-events": !1,
			onEscapeKeyDown: t[1] ||= (e) => u("escapeKeyDown", e),
			onPointerDownOutside: t[2] ||= (e) => u("pointerDownOutside", e),
			onFocusOutside: t[3] ||= O((e) => u("focusOutside", e), ["prevent"]),
			onDismiss: I(h).onDismiss
		}, {
			default: i(() => [l(I(it), D({
				...I(d),
				...e.$attrs
			}, {
				ref: I(f),
				"data-state": I(h).open.value ? "open" : "closed",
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
					e.currentTarget.contains(e.target) && (v.value = !0), I(h).hasSelectionRef.value = !1, I(h).isPointerDownOnContentRef.value = !0;
				}
			}), {
				default: i(() => [c(e.$slots, "default")]),
				_: 3
			}, 16, ["data-state", "style"])]),
			_: 3
		}, 8, ["onDismiss"]));
	}
}), Wr = /* @__PURE__ */ n({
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
		let n = nt(e, t), { forwardRef: a } = st(), o = Rr();
		return (t, s) => (r(), S(I(at), { present: e.forceMount || I(o).open.value }, {
			default: i(() => [l(Ur, D(I(n), {
				ref: I(a),
				onPointerenter: s[0] ||= (e) => I(Vr)(I(o).onOpen)(e)
			}), {
				default: i(() => [c(t.$slots, "default")]),
				_: 3
			}, 16)]),
			_: 3
		}, 8, ["present"]));
	}
}), Gr = /* @__PURE__ */ n({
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
		return (e, n) => (r(), S(I(rt), te(u(t)), {
			default: i(() => [c(e.$slots, "default")]),
			_: 3
		}, 16));
	}
}), Kr = /* @__PURE__ */ n({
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
		let { forwardRef: t, currentElement: n } = st(), a = Rr();
		a.triggerElement = n;
		function o() {
			setTimeout(() => {
				!a.isPointerInTransitRef.value && !a.open.value && a.onClose();
			}, 0);
		}
		function s(e) {
			a.enableTouch.value && e.pointerType === "touch" && (a.open.value ? a.onDismiss() : a.onOpenChange(!0));
		}
		return (n, u) => (r(), S(I(ot), {
			"as-child": "",
			reference: e.reference
		}, {
			default: i(() => [l(I(tt), {
				ref: I(t),
				"as-child": e.asChild,
				as: e.as,
				"data-state": I(a).open.value ? "open" : "closed",
				"data-grace-area-trigger": "",
				onPointerenter: u[0] ||= (e) => I(Vr)(I(a).onOpen)(e),
				onPointerleave: u[1] ||= (e) => I(Vr)(o)(e),
				onPointerup: s,
				onFocus: u[2] ||= (e) => I(a).onOpen(),
				onBlur: u[3] ||= (e) => I(a).onClose()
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
}), qr = [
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
function Jr(e, t) {
	let n = B("task_type", e);
	return n === e && t ? t : n;
}
function Yr(e, t = [], n = "") {
	let r = new Map(e.map((e) => [e.value, e])), i = /* @__PURE__ */ new Set([
		...Object.keys(ue.task_type),
		...Object.keys(ie),
		...r.keys(),
		...t
	]);
	i.delete("");
	let a = n.trim().toLowerCase(), o = new Set(qr.flatMap((e) => e.types)), s = {
		key: "other",
		label: "其他类型",
		types: [...i].filter((e) => !o.has(e))
	};
	return [...qr, s].map(({ key: e, label: t, types: n }) => ({
		key: e,
		label: t,
		options: n.filter((e) => i.has(e)).map((e) => {
			let t = r.get(e);
			return {
				value: e,
				label: Jr(e, t?.label),
				count: t?.count
			};
		}).filter((e) => `${t} ${e.label} ${e.value}`.toLowerCase().includes(a))
	})).filter((e) => e.options.length);
}
// src/features/tasks/filterDefinitions.ts
var Xr = [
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
function Zr(e, t) {
	return e.fields.some((e) => !!t[e]);
}
function Qr(e, t, n) {
	if (e.kind === "date-range") {
		let e = t.created_from, n = t.created_to;
		return e && n ? `创建日期 ${e} 至 ${n}` : e ? `创建日期自 ${e}` : n ? `创建日期截至 ${n}` : "";
	}
	let r = t[e.fields[0]];
	if (!r || e.kind !== "select") return r;
	let i = e.group || "", a = n[i] || [];
	return e.key === "type" ? $r(r).map((e) => Jr(e, a.find((t) => t.value === e)?.label)).join("、") : a.find((e) => e.value === r)?.label || r.split(",").map((e) => {
		let t = e.trim();
		return a.find((e) => e.value === t)?.label || B(i, t);
	}).join("、");
}
function $r(e) {
	return [...new Set(e.split(",").map((e) => e.trim()).filter(Boolean))];
}
function ei(e, t) {
	let n = { ...t };
	for (let t of e.fields) n[t] = "";
	return n;
}
// src/features/tasks/TaskTypeFilter.vue?vue&type=script&setup=true&lang.ts
var ti = {
	key: 0,
	class: "tc-type-categories",
	role: "group",
	"aria-label": "任务分类"
}, ni = ["aria-pressed", "onClick"], ri = ["aria-label"], ii = { class: "tc-type-results" }, ai = {
	key: 0,
	role: "status"
}, oi = ["aria-label"], si = { class: "tc-type-heading" }, ci = ["onClick"], li = { class: "tc-type-options" }, ui = ["title"], di = ["value"], fi = { class: "tc-filter-option-label" }, pi = {
	key: 0,
	class: "tc-filter-option-count"
}, mi = { class: "tc-filter-footer" }, hi = { role: "status" }, gi = ["disabled"], _i = /*#__PURE__*/ F(/* @__PURE__ */ n({
	__name: "TaskTypeFilter",
	props: {
		value: {},
		facets: {}
	},
	emits: ["apply"],
	setup(e, { emit: t }) {
		let n = e, i = t, o = k(() => $r(n.value)), s = M([]), c = M(""), l = k(() => !c.value.trim()), u = k(() => Yr(n.facets, [...o.value, ...s.value], c.value)), f = M(""), p = k(() => u.value.find((e) => e.key === f.value) || u.value[0]), h = k(() => l.value && p.value ? [p.value] : u.value);
		d(o, (e) => {
			s.value = [...e], f.value = Yr(n.facets, e).find((t) => t.options.some((t) => t.value === e[0]))?.key || "";
		}, { immediate: !0 });
		function g(e) {
			return e.filter((e) => s.value.includes(e.value)).length;
		}
		function _(e) {
			let t = e.map((e) => e.value);
			s.value = g(e) === e.length ? s.value.filter((e) => !t.includes(e)) : [.../* @__PURE__ */ new Set([...s.value, ...t])];
		}
		return (e, t) => (r(), L("form", {
			class: "tc-type-filter",
			onSubmit: t[3] ||= O((e) => i("apply", s.value.join(",")), ["prevent"])
		}, [
			N(C("input", {
				"onUpdate:modelValue": t[0] ||= (e) => c.value = e,
				"aria-label": "搜索任务类型",
				placeholder: "搜索类型名称或代码",
				type: "search",
				autocomplete: "off"
			}, null, 512), [[ee, c.value]]),
			C("div", { class: x(["tc-type-body", { "is-searching": !l.value }]) }, [l.value ? (r(), L("div", ti, [(r(!0), L(v, null, a(u.value, (e) => (r(), L("button", {
				key: e.key,
				type: "button",
				"aria-pressed": e.key === p.value?.key,
				onClick: (t) => f.value = e.key
			}, [R(w(e.label) + " ", 1), g(e.options) ? (r(), L("span", {
				key: 0,
				"aria-label": `已选 ${g(e.options)} 项`
			}, w(g(e.options)), 9, ri)) : m("", !0)], 8, ni))), 128))])) : m("", !0), C("div", ii, [h.value.length ? m("", !0) : (r(), L("p", ai, "没有匹配的任务类型")), (r(!0), L(v, null, a(h.value, (e) => (r(), L("section", {
				key: e.key,
				"aria-label": e.label
			}, [C("div", si, [C("h3", null, w(e.label), 1), l.value ? (r(), L("button", {
				key: 0,
				class: "ui-link",
				type: "button",
				onClick: (t) => _(e.options)
			}, w(g(e.options) === e.options.length ? "取消全选本组" : "全选本组"), 9, ci)) : m("", !0)]), C("div", li, [(r(!0), L(v, null, a(e.options, (e) => (r(), L("label", {
				key: e.value,
				class: "tc-filter-option",
				title: e.value
			}, [
				N(C("input", {
					"onUpdate:modelValue": t[1] ||= (e) => s.value = e,
					type: "checkbox",
					value: e.value
				}, null, 8, di), [[T, s.value]]),
				C("span", fi, w(e.label), 1),
				e.count == null ? m("", !0) : (r(), L("span", pi, w(e.count), 1))
			], 8, ui))), 128))])], 8, oi))), 128))])], 2),
			C("div", mi, [
				C("span", hi, w(s.value.length ? `已选 ${s.value.length} 种类型` : "全部类型"), 1),
				C("button", {
					type: "button",
					disabled: !s.value.length,
					onClick: t[2] ||= (e) => s.value = []
				}, "清空选择", 8, gi),
				t[4] ||= C("button", { type: "submit" }, "应用筛选", -1)
			])
		], 32));
	}
}), [["__scopeId", "data-v-760fb92d"]]), vi = {
	key: 0,
	class: "tc-filter-field"
}, yi = ["for"], bi = [
	"id",
	"value",
	"inputmode",
	"placeholder"
], xi = ["aria-label"], Si = ["aria-label"], Ci = {
	key: 1,
	class: "tc-filter-hint"
}, wi = {
	key: 2,
	class: "tc-filter-date-range"
}, Ti = { class: "tc-filter-field" }, Ei = ["for"], Di = ["id", "value"], Oi = { class: "tc-filter-field" }, ki = ["for"], Ai = ["id", "value"], ji = { class: "tc-filter-footer" }, Mi = ["disabled"], Ni = /* @__PURE__ */ n({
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
				...Object.keys(ue[e] || {}),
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
				text: e === "status" && p[t] || r.get(t)?.label || (t.includes(",") ? Qr(n.column, {
					...n.modelValue,
					[c.value]: t
				}, n.facets) : B(e, t)),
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
			i("update:modelValue", ei(n.column, n.modelValue)), i("done");
		}
		return (t, n) => e.column.key === "type" ? (r(), S(_i, {
			key: 0,
			value: e.modelValue.type,
			facets: e.facets.task_type || [],
			onApply: n[0] ||= (e) => {
				_("type", e), i("done");
			}
		}, null, 8, ["value", "facets"])) : (r(), L("form", {
			key: 1,
			class: "tc-filter-fields",
			onSubmit: n[9] ||= O((e) => i("done"), ["prevent"])
		}, [e.column.kind === "search" ? (r(), L("div", vi, [C("label", { for: `${I(o)}-search` }, w(e.column.key === "task_id" ? "任务 ID" : e.column.label), 9, yi), C("input", {
			id: `${I(o)}-search`,
			value: l.value,
			type: "search",
			inputmode: e.column.key === "task_id" ? "numeric" : void 0,
			placeholder: e.column.placeholder,
			onInput: n[1] ||= (e) => _(c.value, e.target.value)
		}, null, 40, bi)])) : e.column.kind === "select" ? (r(), L(v, { key: 1 }, [h.value.length > 8 ? N((r(), L("input", {
			key: 0,
			"onUpdate:modelValue": n[2] ||= (e) => s.value = e,
			type: "search",
			class: "list-filter-search",
			"aria-label": `搜索${e.column.label}选项`,
			placeholder: "筛选选项...",
			autocomplete: "off"
		}, null, 8, xi)), [[ee, s.value]]) : m("", !0), C("div", {
			class: "tc-filter-options",
			role: "radiogroup",
			"aria-label": e.column.label
		}, [
			s.value.trim() ? m("", !0) : (r(), S(He, {
				key: 0,
				class: x(["tc-filter-option", { "is-selected": !l.value }]),
				name: I(o),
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
			(r(!0), L(v, null, a(g.value, (e) => (r(), S(He, {
				key: e.value,
				class: x(["tc-filter-option", { "is-selected": l.value === e.value }]),
				name: I(o),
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
			g.value.length ? m("", !0) : (r(), L("p", Ci, "没有匹配的选项"))
		], 8, Si)], 64)) : (r(), L("div", wi, [
			n[10] ||= C("p", { class: "tc-filter-hint" }, "按创建日期筛选任务。", -1),
			C("div", Ti, [C("label", { for: `${I(o)}-from` }, "创建日期起", 8, Ei), C("input", {
				id: `${I(o)}-from`,
				value: e.modelValue.created_from,
				type: "date",
				onInput: n[7] ||= (e) => _("created_from", e.target.value)
			}, null, 40, Di)]),
			C("div", Oi, [C("label", { for: `${I(o)}-to` }, "创建日期止", 8, ki), C("input", {
				id: `${I(o)}-to`,
				value: e.modelValue.created_to,
				type: "date",
				onInput: n[8] ||= (e) => _("created_to", e.target.value)
			}, null, 40, Ai)])
		])), C("div", ji, [C("button", {
			type: "button",
			class: "ui-link",
			disabled: !I(Zr)(e.column, e.modelValue),
			onClick: y
		}, "清除此列", 8, Mi), n[11] ||= C("button", {
			type: "submit",
			class: "ui-button"
		}, "完成", -1)])], 32));
	}
}), Pi = { class: "tc-mobile-filters" }, Fi = { class: "tc-filter-column-picker" }, Ii = ["value"], Li = /* @__PURE__ */ n({
	__name: "TaskFilters",
	props: {
		modelValue: {},
		facets: {},
		open: { type: Boolean }
	},
	emits: ["update:modelValue", "update:open"],
	setup(e, { emit: t }) {
		let n = e, o = t, s = M(Xr[0].key), c = k(() => Xr.find((e) => e.key === s.value)), u = k(() => Xr.filter((e) => Zr(e, n.modelValue)).length);
		return (t, n) => (r(), L("div", Pi, [l(Z, {
			label: "任务条件",
			wide: s.value === "type",
			"trigger-label": u.value ? `筛选（${u.value}）` : "筛选",
			active: u.value > 0,
			open: e.open,
			"onUpdate:open": n[3] ||= (e) => o("update:open", e)
		}, {
			default: i(() => [C("label", Fi, [n[4] ||= R("筛选列", -1), N(C("select", { "onUpdate:modelValue": n[0] ||= (e) => s.value = e }, [(r(!0), L(v, null, a(I(Xr), (t) => (r(), L("option", {
				key: t.key,
				value: t.key
			}, w(t.label) + w(I(Zr)(t, e.modelValue) ? " · 已筛选" : ""), 9, Ii))), 128))], 512), [[h, s.value]])]), (r(), S(Ni, {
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
}), Ri = /* @__PURE__ */ n({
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
		return (t, a) => (r(), S(Z, {
			label: e.column.label,
			wide: e.column.key === "type",
			active: I(Zr)(e.column, e.modelValue),
			summary: I(Qr)(e.column, e.modelValue, e.facets),
			open: e.open,
			"onUpdate:open": a[2] ||= (e) => n("update:open", e)
		}, {
			default: i(() => [l(Ni, {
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
}), zi = /* @__PURE__ */ new Set([
	"failed",
	"attention_required",
	"request_unknown",
	"manual_reconcile",
	"password_confirmation_pending"
]), Bi = /* @__PURE__ */ new Set([
	"running",
	"waiting",
	"stopping",
	"cancelling",
	"settling"
]), Vi = /* @__PURE__ */ new Set([
	"cancelled",
	"stopped",
	"interrupted"
]), Hi = {
	email_verification_pending: "待验证或补全",
	credential_pending_confirmation: "凭证待核验"
};
function Ui(e, t, n) {
	let r = `${e === "status" ? "执行状态" : "目标状态"}：${B(e, t)}${t ? `（${t}）` : ""}`;
	return n && n !== t ? `${r} · 原始状态：${n}` : r;
}
function Wi(e) {
	return e.next_actions?.some((e) => e.action === "await_child") ? "等待子任务" : "等待中";
}
function Gi(e) {
	let t = String(e.status || ""), n = String(e.target_status || ""), r = {
		label: B("status", t),
		tone: Ne(t),
		title: Ui("status", t, e.internal_status)
	};
	e.debug_pause ? (r.label = "已暂停", r.tone = "warning", r.secondary = "等待结束调试", r.title = `调试暂停 · ${r.title}`) : ["queued", "pending"].includes(t) ? (r.label = "排队中", r.tone = "warning", r.secondary = ye(e) || void 0) : Bi.has(t) ? (r.label = "进行中", t === "waiting" && (r.secondary = ye(e) || Wi(e)), ["stopping", "cancelling"].includes(t) && (r.secondary = "停止中"), t === "settling" && (r.secondary = "收尾中")) : t === "success" ? r.label = "已完成" : t === "partial_success" ? r.label = "部分完成" : zi.has(t) ? (r.label = "失败", r.tone = "danger") : Vi.has(t) && (r.label = "已停止");
	let i = !e.debug_pause && (zi.has(n) && zi.has(t) || n === "completed" && t === "success" || n === "in_progress" && Bi.has(t) || n === "pending" && [
		"queued",
		"pending",
		"waiting"
	].includes(t) || n === "cancelled" && ["cancelled", "stopped"].includes(t));
	return {
		execution: r,
		target: !n || i ? null : {
			label: Hi[n] || B("target_status", n),
			tone: Ne(n),
			title: Ui("target_status", n, e.internal_target_status)
		}
	};
}
// src/features/tasks/resultSummary.ts
var Q = (e, t = "neutral", n) => ({
	label: e,
	...n ? { secondary: n } : {},
	tone: t
}), Ki = (e) => Array.isArray(e) ? e.map(K) : [], $ = (e) => String(e || "").toLowerCase(), qi = /* @__PURE__ */ new Set([
	"unknown",
	"request_unknown",
	"attention_required",
	"manual_reconcile",
	"unconfirmed",
	"password_confirmation_pending",
	"credential_pending_confirmation"
]), Ji = /* @__PURE__ */ new Set([
	"failed",
	"error",
	"deactivated"
]);
function Yi(e) {
	return e.response === "not_received" || ["confirmed_failure", "unconfirmed"].includes(e.business_result) || e.local_result === "save_failed";
}
function Xi(e) {
	return Ki(e.account_promotions).some((e) => e.plan && e.kind) || [
		"plus_promo_kind",
		"plus_promo_eligible",
		"plus_trial_eligible",
		"plus_discount_eligible",
		"plus_promo_discount_percentage",
		"plus_trial_discount_percentage"
	].some((t) => e[t] != null);
}
function Zi(e) {
	let t = K(e.result_summary), n = e.diagnostic_state === "ready" ? e.diagnostic : null;
	return e.status === "success" && !e.error_message && !e.error_code && !e.error_info && !qi.has($(e.internal_status)) && !qi.has($(t.status)) && !Ji.has($(t.status)) && ![
		"not_created",
		"email_verification_pending",
		"credential_pending_confirmation",
		"in_progress",
		"deactivated",
		"account_deactivated"
	].includes($(e.target_status)) && (!n || !n.primary && !n.issues.length && !n.actions.some(Yi));
}
function Qi(e) {
	let t = K(e.result_summary), n = {
		...e,
		error_message: void 0,
		error_info: void 0,
		error_code: void 0
	};
	if (e.task_type === "plan_check") {
		let r = Array.isArray(t.plan_check_countries) && !t.plan_check_countries.length, i = r ? [] : Ki(t.plan_check_country_results).filter((e) => e.country), a = i.filter((e) => Xi(K(e.result))), o = typeof (t.current_plan_type || t.plan_type) == "string" ? String(t.current_plan_type || t.plan_type) : "", s = Xi(t) || a.length ? [H({
			...n,
			result_summary: {
				...t,
				current_plan_type: o,
				plan_check_country_results: a
			}
		})] : [
			o ? `套餐 ${o}` : "",
			...Ki(t.country_failures).map((e) => e.country && e.summary ? `${e.country}：${e.summary}` : ""),
			!r && Array.isArray(t.failed_countries) && t.failed_countries.length ? `失败国家：${t.failed_countries.map((e) => typeof e == "string" ? e : String(K(e).country || "")).filter(Boolean).join("、")}` : ""
		].filter(Boolean);
		if (i.length !== a.length && (Xi(t) || a.length)) {
			let e = ra(n, "查询失败");
			s[0] = [[
				o ? `套餐 ${o}` : "",
				e.label,
				e.secondary
			].filter(Boolean).join(" · "), ...s[0].split("\n").slice(1)].join("\n");
		}
		for (let t of i.filter((e) => !Xi(K(e.result)))) {
			let n = K(t.result), r = Object.keys(n).length > 0 && !!t.last_success_at, i = t.status !== "success" && r || ["queued", "running"].includes(String(e.status)), a = [`${String(t.country).toUpperCase()}${i ? "（历史）" : ""}`], o = n.current_plan_type || n.plan_type;
			a.push((t.status === "success" || r) && typeof o == "string" ? `套餐 ${o}` : B("status", t.status)), (t.error || t.http_status) && a.push(`本次查询${t.status === "cancelled" ? "取消" : "失败"}: ${t.error || `HTTP ${t.http_status}`}`), t.checked_at && a.push(`查询于 ${z(t.checked_at)}`), r && i && a.push(`显示上次成功快照；上次成功查询: ${z(t.last_success_at)}`), s.push(a.join("\n"));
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
		let r = n.flatMap(([e, n, r]) => typeof t[e] == "number" && Number.isSafeInteger(t[e]) && Number(t[e]) >= 0 ? [`${n} ${t[e]}${r}`] : []), i = Array.isArray(t.reasons) ? Ki(t.reasons) : Object.entries(K(t.reasons)).map(([e, t]) => ({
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
function $i(e) {
	let t = Qi(e), n = e.diagnostic;
	e.diagnostic_state === "ready" && n && (n.primary || n.issues.length || n.actions.some(Yi) || !Zi(e)) && t.push(...[n.primary, ...n.issues].flatMap((e) => e ? [re(e.reason_code)] : []), ...le(n));
	let r = e.error_info;
	return (r?.summary || r?.cause_summary || e.error_message) && t.push(W(r, e.error_message)), t.push(...[
		e.error_message,
		e.error_code,
		r?.display_code,
		r?.cause_display_code,
		r?.code,
		r?.cause_code
	].filter((e) => typeof e == "string" && !!e)), e.diagnostic_state === "stale" && (t.length || !Zi(e)) && t.push("诊断已过期，来源已变化，待重新核对"), [...new Set(t.filter(Boolean))];
}
function ea(e) {
	let t = e.error_info;
	if (!t) return !1;
	for (let e of ["cause_code", "code"]) {
		let n = $(t[e]).trim();
		if (n) {
			if (qi.has(n) || ["unknown.unclassified", "task.pending"].includes(n) || /(?:_receipt_missing|_failure_diagnostics_missing|_evidence_missing|_unconfirmed|_request_unknown|\.confirmation|\.safety)$/.test(n)) return !1;
			if (ze({ [e]: n }) !== ze()) return !0;
		}
	}
	return !1;
}
var ta = {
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
}, na = {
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
function ra(e, t) {
	let n = K(e.result_summary), r = $(e.status), i = Array.isArray(n.plan_check_countries) && n.plan_check_countries.length === 0, a = i ? [] : Ki(n.plan_check_country_results).filter((e) => e.country), o = a.length ? a.filter((e) => e.status === "success").length : Number(n.country_success_count || 0), s = a.length ? a.filter((e) => ["failed", "cancelled"].includes($(e.status))).length : !i && Array.isArray(n.failed_countries) ? n.failed_countries.length : 0, c = a.length || (i ? 0 : Number(n.country_total_count || 0)), l = a.length ? a.flatMap((e) => {
		let t = e.status === "success", n = K(e.result);
		return !t && !e.last_success_at ? [] : Ki(n.account_promotions).map((e) => ({
			...e,
			stale: !t || e.stale === !0
		}));
	}) : Ki(n.account_promotions), u = l.some((e) => e.stale === !0) || a.some((e) => e.status !== "success" && e.last_success_at && Object.keys(K(e.result)).length > 0);
	if (s > 0 && o > 0 || !i && n.plan_check_partial === !0) return Q("部分失败", "warning", u ? "含历史数据" : void 0);
	if (c > 0 && s >= c) return u ? Q("查询失败", "danger", "含历史数据") : Q(t, "danger");
	if (ea(e)) return Q(t, "danger");
	if (qi.has(r) || qi.has($(e.internal_status)) || qi.has($(n.status))) return Q("查询待确认", "warning", u ? "含历史数据" : void 0);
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
function ia(e, t) {
	let n = be(e);
	if (n) return n;
	let r = K(e.result_summary), i = $(e.status), a = e.task_type, o = t && [...t].length <= 10 ? t : "执行异常";
	if (e.debug_pause) return Q("调试已暂停", "warning");
	if (["queued", "pending"].includes(i)) {
		let t = e.admission_wait_reasons?.[0]?.code || e.admission_wait_reason || "";
		return Q(ta[String(t)] || "等待执行", "warning");
	}
	if (i === "waiting") {
		let t = e.admission_wait_reasons?.[0]?.code || e.admission_wait_reason || "";
		return Q(ta[String(t)] || Wi(e), "warning");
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
	if (a === "plan_check") return ra(e, o);
	if (i === "cancelled") return Q("已取消");
	if (["stopped", "interrupted"].includes(i)) return Q("执行已中断", "warning");
	if (ea(e)) return Q(o, "danger");
	if (qi.has(i) || qi.has($(e.internal_status)) || qi.has($(r.status))) return Q("结果待确认", "warning");
	if (["deactivated", "account_deactivated"].includes($(e.target_status)) || i === "deactivated") return Q("账号已停用", "danger");
	let s = a === "sub2api_scan" || a === "c2a_scan";
	if (e.error_message || e.error_info || Ji.has(i) || !s && r.ok === !1) return Q(o, "danger");
	if (i === "partial_success") return Q("部分完成", "warning");
	if (s) return i === "success" ? Q(a === "c2a_scan" && r.continuation_only === !0 ? "接续检查完成" : na[a], "success") : Q("扫描未完成", "warning");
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
	return a === "deactivation_mail" && typeof r.detected == "boolean" ? Q(r.detected ? "发现封号邮件" : "未见封号邮件", r.detected ? "warning" : "neutral") : a === "live_check" && r.ok === !0 ? Q("账号正常", "success") : a === "token_refresh" && r.ok === !0 ? Q("令牌已刷新", "success") : i === "success" || r.ok === !0 ? Q(na[a] || "任务已完成", "success") : Q("结果未记录");
}
function aa(e, t = "执行异常") {
	let n = Zi(e), r = ia(e.diagnostic_state === "stale" && n ? {
		...e,
		diagnostic_state: "legacy",
		diagnostic: null
	} : e, t);
	return n && r.tone === "success" && !Qi(e).length ? Q("成功", "success") : r;
}
// src/features/tasks/TaskResultCell.vue?vue&type=script&setup=true&lang.ts
var oa = ["aria-describedby"], sa = /*#__PURE__*/ F(/* @__PURE__ */ n({
	__name: "TaskResultCell",
	props: { task: {} },
	setup(e) {
		let t = e, n = f(), o = k(() => aa(t.task, ze(t.task.error_info))), s = k(() => $i(t.task));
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
		return (e, t) => s.value.length ? (r(), S(I(Br), {
			key: 0,
			"open-delay": 150,
			"close-delay": 150,
			"enable-touch": ""
		}, {
			default: i(({ open: e }) => [l(I(Kr), { "as-child": "" }, {
				default: i(() => [C("button", {
					type: "button",
					class: "tc-result-trigger",
					"aria-describedby": e ? I(n) : void 0,
					onKeydown: c
				}, [l(Be, {
					text: o.value.label,
					secondary: o.value.secondary,
					tone: o.value.tone,
					title: ""
				}, null, 8, [
					"text",
					"secondary",
					"tone"
				])], 40, oa)]),
				_: 2
			}, 1024), l(I(Gr), null, {
				default: i(() => [l(I(Wr), {
					id: I(n),
					class: "tc-result-popover list-result-details",
					role: "tooltip",
					side: "top",
					align: "start",
					"side-offset": 6,
					"collision-padding": 12,
					"hide-when-detached": ""
				}, {
					default: i(() => [(r(!0), L(v, null, a(s.value, (e, t) => (r(), L("p", { key: t }, w(e), 1))), 128))]),
					_: 1
				}, 8, ["id"])]),
				_: 1
			})]),
			_: 1
		})) : (r(), S(Be, {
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
}), [["__scopeId", "data-v-88cbc233"]]), ca = ["aria-busy"], la = ["title"], ua = [
	"checked",
	"indeterminate",
	"disabled"
], da = {
	"data-label": "选择",
	class: "ui-col-check"
}, fa = [
	"checked",
	"aria-label",
	"onChange"
], pa = { "data-label": "ID" }, ma = ["onClick"], ha = { "data-label": "类型" }, ga = { "data-label": "目标" }, _a = { key: 0 }, va = {
	key: 1,
	class: "tc-muted-placeholder"
}, ya = {
	key: 1,
	class: "tc-muted-placeholder",
	"aria-label": "无目标"
}, ba = { "data-label": "执行状态" }, xa = ["title"], Sa = ["title"], Ca = { "data-label": "目标状态" }, wa = ["title"], Ta = {
	key: 1,
	class: "tc-cell-line tc-muted-placeholder",
	"aria-label": "无额外目标状态"
}, Ea = { "data-label": "批次 / 触发" }, Da = ["onClick"], Oa = { "data-label": "运行次数" }, ka = { "data-label": "当前步骤" }, Aa = {
	"data-label": "创建 / 完成",
	class: "ui-time"
}, ja = { "data-label": "结果 / 错误" }, Ma = { "data-label": "操作" }, Na = { class: "ui-row-actions tc-row-actions" }, Pa = ["onClick"], Fa = ["disabled", "onClick"], Ia = ["disabled", "onClick"], La = ["disabled", "onClick"], Ra = /* @__PURE__ */ n({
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
		let o = e, s = n, c = k(() => o.items.length > 0 && o.items.every((e) => o.selected.has(e.id))), u = k(() => !c.value && o.items.some((e) => o.selected.has(e.id))), d = k(() => o.items.map((e) => ({
			task: e,
			...Gi(e)
		}))), f = [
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
		], p = Intl.DateTimeFormat().resolvedOptions().timeZone, { widths: h, resize: g, resizeWithKeyboard: _, resetColumns: y } = Ue({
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
		function b(e) {
			return e.account_id ? `账号 #${e.account_id}` : e.attempt_id ? `注册尝试 #${e.attempt_id}` : "";
		}
		function T(e) {
			return String(e.email_snapshot || e.email || "").trim();
		}
		function E(e) {
			return U(e) || e.current_stage_label || B("stage", e.current_stage);
		}
		function D(e) {
			return [
				e.current_stage_label || B("stage", e.current_stage),
				U(e),
				ae(e.duration_ms)
			].filter(Boolean).join(" · ");
		}
		function O(e) {
			return String(e.bulk_batch_id || K(e.bulk_context).batch_id || "");
		}
		function j(e) {
			return String(e.bulk_round_id || K(e.bulk_context).round_id || "");
		}
		return t({ resetColumns: y }), (t, n) => (r(), L(v, null, [l(Ge, {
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
			style: A({ "--ui-table-width": `${I(h).reduce((e, t) => e + t, 0)}px` })
		}, [
			n[4] ||= C("caption", { class: "ui-sr-only" }, "任务中心列表，选择任务可批量操作", -1),
			C("colgroup", null, [(r(!0), L(v, null, a(I(h), (e, t) => (r(), L("col", {
				key: t,
				style: A({ width: `${e}px` })
			}, null, 4))), 128))]),
			C("thead", null, [C("tr", null, [(r(), L(v, null, a(f, (t, i) => C("th", {
				key: t,
				scope: "col",
				class: x({ "ui-col-check": i === 0 }),
				title: t === "创建 / 完成" ? `时间按 ${I(p)} 显示` : void 0
			}, [i === 0 ? (r(), L("input", {
				key: 0,
				type: "checkbox",
				"aria-label": "全选当前页任务",
				checked: c.value,
				indeterminate: u.value,
				disabled: !e.items.length,
				onChange: n[1] ||= (e) => s("selectPage", e.target.checked)
			}, null, 40, ua)) : (r(), L(v, { key: 1 }, [i < f.length - 1 && I(Xr)[i - 1] ? (r(), S(Ri, {
				key: 0,
				column: I(Xr)[i - 1],
				"model-value": e.filters,
				facets: e.facets,
				open: e.openFilter === I(Xr)[i - 1].key,
				"onUpdate:modelValue": n[2] ||= (e) => s("update:filters", e),
				"onUpdate:open": (e) => s("update:openFilter", e ? I(Xr)[i - 1].key : null)
			}, null, 8, [
				"column",
				"model-value",
				"facets",
				"open",
				"onUpdate:open"
			])) : (r(), L(v, { key: 1 }, [R(w(t), 1)], 64)), i < f.length - 1 ? (r(), S(We, {
				key: 2,
				label: t,
				onStart: (e) => I(g)(i, e),
				onNudge: (e) => I(_)(i, e)
			}, null, 8, [
				"label",
				"onStart",
				"onNudge"
			])) : m("", !0)], 64))], 10, la)), 64))])]),
			C("tbody", null, [(r(!0), L(v, null, a(d.value, ({ task: t, execution: n, target: a }) => (r(), L("tr", {
				key: t.id,
				class: x({ "is-selected": e.selected.has(t.id) })
			}, [
				C("td", da, [C("input", {
					type: "checkbox",
					checked: e.selected.has(t.id),
					"aria-label": `选择任务 #${t.id}`,
					onChange: (e) => s("select", t.id, e.target.checked)
				}, null, 40, fa)]),
				C("td", pa, [C("button", {
					type: "button",
					class: "ui-link tc-task-id",
					onClick: (e) => s("detail", t.id)
				}, "#" + w(t.id), 9, ma)]),
				C("td", ha, [l(Be, { text: I(B)("task_type", t.task_type) }, null, 8, ["text"])]),
				C("td", ga, [b(t) || T(t) ? (r(), S(Be, {
					key: 0,
					text: b(t) || "—",
					secondary: T(t) || void 0
				}, {
					default: i(() => [b(t) ? (r(), L("strong", _a, w(b(t)), 1)) : (r(), L("span", va, "—"))]),
					_: 2
				}, 1032, ["text", "secondary"])) : (r(), L("span", ya, "—"))]),
				C("td", ba, [C("span", {
					class: x(["ui-badge tc-badge", `ui-badge--${n.tone}`]),
					title: n.title
				}, w(n.label), 11, xa), n.secondary ? (r(), L("span", {
					key: 0,
					class: "tc-subline tc-cell-line",
					title: n.secondary
				}, w(n.secondary), 9, Sa)) : m("", !0)]),
				C("td", Ca, [a ? (r(), L("span", {
					key: 0,
					class: x(["ui-badge tc-badge", `ui-badge--${a.tone}`]),
					title: a.title
				}, w(a.label), 11, wa)) : (r(), L("span", Ta, "—"))]),
				C("td", Ea, [l(Be, {
					text: t.batch_title || t.batch_uuid || (O(t) ? "查看批次" : "单任务"),
					secondary: I(B)("trigger", t.trigger)
				}, {
					default: i(() => [O(t) ? (r(), L("button", {
						key: 0,
						type: "button",
						class: "ui-link",
						onClick: (e) => s("batch", O(t), j(t))
					}, w(t.batch_title || t.batch_uuid || "查看批次"), 9, Da)) : (r(), L(v, { key: 1 }, [R(w(t.batch_title || t.batch_uuid || "单任务"), 1)], 64))]),
					_: 2
				}, 1032, ["text", "secondary"])]),
				C("td", Oa, [l(Be, {
					text: `${t.run_count || 0} 次`,
					secondary: `最近 #${t.last_run_no || "—"}`
				}, null, 8, ["text", "secondary"])]),
				C("td", ka, [l(Be, {
					text: E(t),
					secondary: I(ae)(t.duration_ms),
					title: D(t),
					tone: I(U)(t) ? "danger" : "neutral"
				}, null, 8, [
					"text",
					"secondary",
					"title",
					"tone"
				])]),
				C("td", Aa, [l(Be, {
					text: I(z)(t.created_at),
					secondary: I(z)(t.completed_at)
				}, null, 8, ["text", "secondary"])]),
				C("td", ja, [l(sa, { task: t }, null, 8, ["task"])]),
				C("td", Ma, [C("div", Na, [
					C("button", {
						type: "button",
						class: "ui-link",
						onClick: (e) => s("detail", t.id)
					}, "详情", 8, Pa),
					I(se)(t) ? (r(), L("button", {
						key: 0,
						type: "button",
						class: "ui-link",
						disabled: e.busy,
						onClick: (e) => s("action", t, "retry")
					}, "重跑", 8, Fa)) : m("", !0),
					I(ce)(t) ? (r(), L("button", {
						key: 1,
						type: "button",
						class: "ui-link ui-link--danger",
						disabled: e.busy,
						onClick: (e) => s("action", t, "terminate")
					}, w(t.status === "queued" ? "取消" : "终止"), 9, Ia)) : m("", !0),
					I(oe)(t) ? m("", !0) : (r(), L("button", {
						key: 2,
						type: "button",
						class: "ui-link ui-link--danger",
						disabled: e.busy,
						onClick: (e) => s("action", t, "delete")
					}, "删除", 8, La))
				])])
			], 2))), 128)), e.items.length ? m("", !0) : (r(), S(Ke, {
				key: 0,
				colspan: f.length,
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
		], 4)], 8, ca)], 64));
	}
});
// src/api/taskListRead.ts
function za(e, t, n, r) {
	return e.list({
		...t.filters,
		page: t.page,
		page_size: t.pageSize,
		include_facets: +!!n,
		include_batches: 0
	}, r);
}
// src/features/tasks/useTaskList.ts
function Ba() {
	let n = y(Fe()), r = M(1), i = M(20), a = M(0), o = M([]), s = M({}), c = M(/* @__PURE__ */ new Set()), l = M(!1), u = M(""), f = M(!1), p = M(n.target || ""), m, h, g = k(() => Math.max(1, Math.ceil(a.value / i.value))), _ = k(() => Xr.filter((e) => Zr(e, n))), v = k(() => !!n.team_id), b = k(() => {
		let e = _.value.map((e) => {
			let t = `${e.label}：${Qr(e, n, s.value)}`, r = e.key === "type" ? $r(n.type).length : 0;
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
	}), x = 0, S = null, C, w, T = 0, E = 0, D = "", O = "", A = "", j = !1, ee = /* @__PURE__ */ new Set([
		"task_id",
		"target",
		"batch",
		"result"
	]), te, N = () => ({
		filters: { ...n },
		page: r.value,
		pageSize: i.value
	}), ne = () => JSON.stringify({ ...n }), P = (e = ne()) => j && (D !== e || Date.now() - E >= 3e4);
	function F(e = 0, n = !1) {
		clearTimeout(w);
		let r = ++T, i = () => {
			r === T && f.value && !document.hidden && L({ background: n });
		};
		e ? w = setTimeout(i, e) : t(i);
	}
	let I = () => {
		clearTimeout(C), f.value && !document.hidden && (C = setTimeout(() => void L({ background: !0 }), 5e3));
	};
	async function L(e = {}) {
		clearTimeout(C), clearTimeout(w), ++T;
		let t = N(), n = JSON.stringify(t), i = ne(), d = !!(e.metadata || P(i)), f = ++x;
		S?.abort(), S = new AbortController(), l.value = !e.background || A !== n;
		try {
			let e = await za(Pe, t, d, S.signal);
			if (f !== x) return;
			if (a.value = Number(e.total || 0), r.value > g.value) {
				r.value = g.value;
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
			f === x && !pt(e) && (u.value = e instanceof Error ? e.message : "任务列表加载失败");
		} finally {
			f === x && (l.value = !1, S = null, !d && P() ? F(0, !0) : I());
		}
	}
	function R(e) {
		e !== f.value && (f.value = e, clearTimeout(C), clearTimeout(w), e && !document.hidden ? F(0, !0) : (++T, S?.abort(), ++x, l.value = !1));
	}
	function z(e) {
		e !== j && (j = e, !S && P() && f.value && !document.hidden && F(0, !0));
	}
	function re(e, t = !0) {
		Object.assign(n, t ? {
			...Fe(),
			...e
		} : e), r.value = 1, c.value = /* @__PURE__ */ new Set();
	}
	function B(e) {
		Object.assign(n, e);
	}
	function V(e) {
		clearTimeout(m);
		let r = e.trim();
		if (r === (n.target || "")) return;
		let i = { value: r };
		h = i, clearTimeout(C), clearTimeout(w), ++T, ++x, S?.abort(), B({
			...n,
			target: r
		}), t(() => {
			h === i && (h = void 0);
		});
	}
	function H(e) {
		p.value = e, clearTimeout(m), m = setTimeout(() => V(e), 250);
	}
	function U() {
		clearTimeout(m), p.value = "", V("");
	}
	function W(e) {
		if (e === "team_id") {
			B({
				...n,
				team_id: ""
			});
			return;
		}
		let t = Xr.find((t) => t.key === e);
		t && B(ei(t, n));
	}
	function ie(e) {
		r.value = e;
	}
	function ae(e) {
		i.value = e;
	}
	function oe(e, t) {
		let n = new Set(c.value);
		t ? n.add(e) : n.delete(e), c.value = n;
	}
	function se(e) {
		c.value = new Set(e ? o.value.map((e) => e.id) : []);
	}
	d(N, (e, t) => {
		c.value = /* @__PURE__ */ new Set(), clearTimeout(C);
		let i = Object.keys(n).filter((n) => e.filters[n] !== t.filters[n]), a = i.includes("target") && h?.value === e.filters.target;
		if (h = void 0, i.length && (s.value = {}, D = "", te = !a && i.every((e) => ee.has(e)) && e.pageSize === t.pageSize ? 260 : 0, r.value !== 1)) {
			r.value = 1;
			return;
		}
		let o = te ?? 0;
		te = void 0, ++x, S?.abort(), F(o);
	}), d(() => n.target, (e) => {
		clearTimeout(m), p.value = e || "";
	});
	let ce = () => {
		clearTimeout(C), document.hidden ? (++T, clearTimeout(w), S?.abort(), ++x, l.value = !1) : f.value && F(0, !0);
	};
	return document.addEventListener("visibilitychange", ce), e(() => {
		++x, ++T, S?.abort(), clearTimeout(C), clearTimeout(w), clearTimeout(m), document.removeEventListener("visibilitychange", ce);
	}), {
		filters: n,
		page: r,
		size: i,
		pages: g,
		total: a,
		items: o,
		facets: s,
		selected: c,
		loading: l,
		error: u,
		visible: f,
		targetDraft: p,
		activeFilters: _,
		hasTeamFilter: v,
		filterChips: b,
		refresh: L,
		setVisible: R,
		setFacetsVisible: z,
		applyFilters: re,
		updateFilters: B,
		removeFilter: W,
		setPage: ie,
		setSize: ae,
		onTargetInput: H,
		commitTarget: V,
		clearTargetSearch: U,
		toggle: oe,
		togglePage: se
	};
}
// src/features/tasks/useTaskActions.ts
function Va({ list: e, refresh: t, changed: n, notify: r }) {
	let { items: i, selected: a } = e, o = M(!1), s = M([]), c = k(() => i.value.filter((e) => a.value.has(e.id))), l = k(() => Object.fromEntries([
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
				r(t instanceof mt ? t.message : `${u[e]}失败：${t instanceof Error ? t.message : String(t)}`);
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
var Ha = {
	class: "tc-root",
	"data-list-outer": "",
	"aria-label": "统一任务中心"
}, Ua = { class: "ui-list tc-workspace" }, Wa = {
	class: "ui-list-count tc-count",
	role: "status"
}, Ga = {
	class: "tc-target-search",
	role: "search"
}, Ka = ["value", "onKeydown"], qa = {
	key: 0,
	class: "tc-selection",
	role: "status"
}, Ja = {
	key: 1,
	class: "tc-bulk-actions",
	role: "group",
	"aria-label": "选中任务批量操作"
}, Ya = ["disabled", "onClick"], Xa = ["disabled"], Za = ["role"], Qa = {
	key: 1,
	class: "tc-skipped-feedback"
}, $a = /* @__PURE__ */ n({
	__name: "TaskCenter",
	props: { notify: { type: Function } },
	emits: ["batch", "changed"],
	setup(e, { expose: n, emit: o }) {
		let s = e, c = o, u = Ba(), { filters: f, page: p, size: h, pages: g, total: y, items: b, facets: S, selected: T, loading: E, error: D, visible: k, targetDraft: A, activeFilters: j, hasTeamFilter: ee, filterChips: te } = u, P = M(null), F = M(null), { busy: R, skipped: z, selectedRows: re, counts: B, labels: V, action: H, bulk: U } = Va({
			list: u,
			refresh: K,
			changed: () => c("changed"),
			notify: (e) => ft(e, void 0, s.notify)
		}), W = M(null), ie = M(null);
		d(W, (e) => {
			u.setFacetsVisible(e === "mobile" || Xr.some((t) => t.key === e && t.kind === "select"));
		});
		function ae() {
			u.clearTargetSearch(), ie.value?.focus();
		}
		function oe() {
			f.team_id && window.TeamsPage?.navigate?.({
				view: "detail",
				team_id: f.team_id,
				section: "invitations"
			});
		}
		function se(e, t, n) {
			P.value?.open(e, t, n);
		}
		async function ce(e = {}) {
			e.filters && (e.taskId || P.value?.close?.(), u.applyFilters(e.filters)), e.taskId && (await t(), se(e.taskId, e.runId, e.stepId));
		}
		function le(e) {
			e || (W.value = null), u.setVisible(e);
		}
		function G() {
			P.value?.close();
		}
		async function K(e = {}) {
			k.value && await u.refresh(e);
		}
		function q() {
			K(), c("changed");
		}
		return n({
			open: ce,
			refresh: K,
			closeDetail: G,
			setVisible: le
		}), (e, t) => (r(), L(v, null, [N(C("section", Ha, [C("div", Ua, [
			l(dt, { filtered: I(j).length > 0 || I(ee) }, {
				actions: i(() => [
					I(f).team_id ? (r(), L("button", {
						key: 0,
						type: "button",
						class: "ui-button",
						onClick: oe
					}, "返回该 Team")) : m("", !0),
					l(Li, {
						"model-value": I(f),
						facets: I(S),
						open: W.value === "mobile",
						"onUpdate:modelValue": I(u).updateFilters,
						"onUpdate:open": t[2] ||= (e) => W.value = e ? "mobile" : null
					}, null, 8, [
						"model-value",
						"facets",
						"open",
						"onUpdate:modelValue"
					]),
					I(j).length || I(ee) ? (r(), L("button", {
						key: 1,
						type: "button",
						class: "ui-link",
						onClick: t[3] ||= (e) => I(u).applyFilters({})
					}, "清除筛选")) : m("", !0),
					C("button", {
						type: "button",
						class: "ui-link tc-reset-columns",
						onClick: t[4] ||= (e) => F.value?.resetColumns()
					}, "恢复列宽"),
					C("button", {
						id: "btnRefreshTasksV2",
						type: "button",
						class: "ui-button ui-refresh-button",
						disabled: I(E),
						onClick: t[5] ||= (e) => I(u).refresh()
					}, w(I(E) ? "刷新中…" : "刷新"), 9, Xa)
				]),
				default: i(() => [
					C("span", Wa, w(I(y).toLocaleString()) + " 个任务", 1),
					C("div", Ga, [C("input", {
						ref_key: "targetInput",
						ref: ie,
						type: "search",
						value: I(A),
						placeholder: "搜索目标邮箱 / 账号...",
						"aria-label": "搜索任务目标",
						autocomplete: "off",
						onInput: t[0] ||= (e) => I(u).onTargetInput(e.target.value),
						onKeydown: [t[1] ||= _(O((e) => I(u).commitTarget(I(A)), ["prevent"]), ["enter"]), _(O(ae, ["prevent"]), ["esc"])]
					}, null, 40, Ka), I(A) ? (r(), L("button", {
						key: 0,
						type: "button",
						class: "tc-target-search__clear",
						"aria-label": "清空目标搜索",
						title: "清空目标搜索",
						onClick: ae
					}, "×")) : m("", !0)]),
					I(re).length ? (r(), L("span", qa, "已选 " + w(I(re).length) + " 项", 1)) : m("", !0),
					I(re).length ? (r(), L("div", Ja, [(r(), L(v, null, a([
						"retry",
						"cancel",
						"terminate",
						"delete"
					], (e) => C("button", {
						key: e,
						type: "button",
						class: x(["ui-button", { "ui-button--danger": e === "delete" || e === "terminate" }]),
						disabled: I(R) || !I(B)[e],
						onClick: (t) => I(U)(e)
					}, w(I(V)[e]) + w(I(B)[e] ? `（${I(B)[e]}）` : ""), 11, Ya)), 64))])) : m("", !0),
					l(Ve, {
						items: I(te),
						onRemove: I(u).removeFilter
					}, null, 8, ["items", "onRemove"])
				]),
				_: 1
			}, 8, ["filtered"]),
			I(D) && I(b).length || I(z).length ? (r(), L("div", {
				key: 0,
				class: x(["ui-list-feedback tc-feedback", { "is-error": I(D) && I(b).length }]),
				role: I(D) && I(b).length ? "alert" : "status"
			}, [I(D) && I(b).length ? (r(), L(v, { key: 0 }, [C("span", null, w(I(D)), 1), C("button", {
				type: "button",
				class: "ui-link",
				onClick: t[6] ||= (e) => I(u).refresh()
			}, "重试")], 64)) : m("", !0), I(z).length ? (r(), L("div", Qa, [C("details", null, [t[11] ||= C("summary", null, "查看跳过原因", -1), C("ul", null, [(r(!0), L(v, null, a(I(z), (e) => (r(), L("li", { key: e.id }, "#" + w(e.id) + "：" + w(e.message), 1))), 128))])]), C("button", {
				type: "button",
				class: "ui-link tc-feedback-dismiss",
				"aria-label": "关闭跳过原因",
				onClick: t[7] ||= (e) => z.value = []
			}, "关闭")])) : m("", !0)], 10, Za)) : m("", !0),
			l(Ra, {
				ref_key: "table",
				ref: F,
				filters: I(f),
				facets: I(S),
				"open-filter": W.value,
				"onUpdate:openFilter": t[8] ||= (e) => W.value = e,
				"onUpdate:filters": I(u).updateFilters,
				items: I(b),
				selected: I(T),
				loading: I(E),
				error: I(D),
				busy: I(R),
				onSelect: I(u).toggle,
				onSelectPage: I(u).togglePage,
				onDetail: se,
				onAction: I(H),
				onBatch: t[9] ||= (e, t) => c("batch", e, t),
				onRetry: t[10] ||= (e) => I(u).refresh()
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
			l(ut, {
				page: I(p),
				size: I(h),
				"onUpdate:page": I(u).setPage,
				"onUpdate:size": I(u).setSize,
				pages: I(g),
				total: I(y),
				busy: I(E)
			}, null, 8, [
				"page",
				"size",
				"onUpdate:page",
				"onUpdate:size",
				"pages",
				"total",
				"busy"
			])
		])], 512), [[ne, I(k)]]), l(Ar, {
			ref_key: "detail",
			ref: P,
			onRefresh: q
		}, null, 512)], 64));
	}
});
// src/main.ts
function eo(e, t = {}) {
	return j($a, t).mount(e);
}
export { eo as mountTaskCenter };
