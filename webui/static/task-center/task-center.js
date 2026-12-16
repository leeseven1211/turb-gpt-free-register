import { $ as e, A as t, C as n, F as r, K as i, L as a, M as o, N as s, R as c, S as l, T as u, U as d, V as f, W as p, _ as m, a as h, at as g, c as _, d as v, et as y, f as b, ft as x, g as S, h as C, ht as w, i as T, j as E, k as D, l as O, m as k, mt as A, n as j, nt as M, o as ee, pt as te, q as N, s as ne, st as P, t as F, ut as I, v as L, x as R } from "./_plugin-vue_export-helper-BjR0h-zT.js";
import { n as z } from "./time-DOD6oyhP.js";
import { A as re, B, C as ie, D as V, E as H, F as U, H as ae, I as oe, L as se, M as ce, N as le, O as ue, P as W, R as G, S as K, T as q, V as de, _ as fe, a as pe, b as me, c as he, d as ge, f as _e, g as ve, h as J, i as ye, j as be, k as xe, l as Se, m as Ce, n as we, o as Te, p as Ee, r as De, s as Oe, t as ke, u as Ae, v as je, w as Me, x as Y, y as Ne, z as Pe } from "./DiagnosticPanel-DPW1Sy9O.js";
import { n as Fe, t as Ie } from "./tasks-DUKA859L.js";
import { a as Le, i as Re, n as ze } from "./taskIds-BbeylhNy.js";
import { t as Be } from "./errorLabels-DFP5AAjD.js";
import { n as X, r as Ve, t as He } from "./ListFilterSummary-8Ot7gR5M.js";
import { t as Z } from "./FilterRadio-CFw_LniE.js";
import { n as Ue, t as We } from "./ColumnResizer-CQJ5BWt2.js";
import { t as Ge } from "./MobileListTools-BoCZQrpr.js";
import { n as Ke } from "./usePageScroll-LtKp46lw.js";
import { C as qe, E as Je, O as Ye, S as Xe, T as Ze, _ as Qe, c as $e, d as et, f as tt, g as nt, l as rt, o as it, p as at, s as ot, v as st, w as ct, x as lt } from "./ChoiceSurface-B-5fEs9P.js";
import { t as ut } from "./ListPagination-BPrxmoJH.js";
import { t as dt } from "./ListToolbar-DcggJyU2.js";
import { t as ft } from "./toast-T1KNFB7d.js";
import { n as pt } from "./client-B5R_MNgP.js";
import { t as mt } from "./bulkMutations-BfKWkyU9.js";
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
				i.value = b ? o.items : J(i.value, o.items), s.value = o.next_after_id, h = r.value, (g === "tail" || g === "start") && (c.value = g), b && c.value === "tail" ? (l.value = o.has_more, u.value = !1) : (u.value = o.has_more, c.value === "start" && (l.value = !1)), a.value = "";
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
function vt(t = Fe, n = () => {}) {
	let r = M(!1), i = M(!0), a = M(null), o = M(null), s = g(null), c = g(null), l = M("events"), u = M(null), d = M(""), f = M(""), p = M(!1), m = k(() => s.value?.runs || []), h = k(() => m.value.find((e) => Re(e.id, o.value))), _ = 0, v = 0, y = null, b, x = new AbortController(), S = !1;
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
	}), { events: j, eventsError: ee, eventsLoading: te, eventsMode: N, eventsEarlier: ne, eventsMore: P, loadEvents: F } = O, { logs: I, logsError: L, logsLoading: R, logsMode: z, logsEarlier: re, logsMore: B, logsAvailable: ie, logStartCursor: V, logSize: H, logUnavailableReason: U, logSearch: ae, searchLogs: oe, loadLogs: ce } = A;
	function le() {
		C(), E() && (!s.value || se(s.value)) && (b = setTimeout(() => void K(!0), 2e3));
	}
	function ue() {
		O.clearRun(), A.clearRun(), c.value = null, f.value = "";
	}
	async function W(e) {
		if (a.value && o.value) try {
			let n = await t.progress(a.value, o.value, x.signal);
			if (!T(e)) return;
			c.value = n.progress, f.value = "";
		} catch (t) {
			T(e) && (f.value = ht(t));
		}
	}
	function G() {
		return K(!1);
	}
	function K(e) {
		if (!E() || !a.value) return Promise.resolve();
		if (e && s.value || (p.value = !0), y) return y;
		let t = _, n = ++v;
		return y = q(t, n, e).finally(() => {
			T(t) && n === v && (y = null, p.value = !1, le());
		}), y;
	}
	async function q(e, r, i) {
		if (a.value) {
			C();
			try {
				let c = await t.detail(a.value, x.signal);
				if (!T(e) || r !== v) return;
				s.value = c.task;
				let u = c.task.runs || [];
				if (o.value && !u.some((e) => Re(e.id, o.value))) {
					ue(), d.value = `所选运行 #${o.value} 不存在或已不可用，请选择其他运行。`;
					return;
				}
				let f = o.value || c.task.last_run_id || u.at(-1)?.id || null, p = u.some((e) => Re(e.id, f)) ? f : u.at(-1)?.id || null;
				if (p !== o.value && (ue(), o.value = p), d.value = "", o.value) {
					let t = i && Re(O.loadedRun(), o.value), n = i && Re(A.loadedRun(), o.value);
					await Promise.allSettled([
						W(e),
						F("incremental", t),
						...l.value === "logs" ? [ce("incremental", n)] : []
					]);
				}
				if (!T(e)) return;
				!se(c.task) && !S && (S = !0, n());
			} catch (t) {
				T(e) && (d.value = ht(t));
			}
		}
	}
	function de(e, t, n) {
		return w(), r.value = !0, a.value = Le(e), o.value = ze(t), s.value = null, d.value = "", l.value = "events", ae.value = "", u.value = n || null, S = !1, ue(), G();
	}
	function fe() {
		r.value = !1, w();
	}
	function pe(e) {
		if (e = Le(e), !Re(e, o.value)) return w(), o.value = e, u.value = null, ue(), G();
	}
	function me(e) {
		if (l.value = e, e === "logs") return ce();
	}
	function he(e) {
		i.value !== e && (i.value = e, e ? r.value && K(!0) : w());
	}
	return e(fe), {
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
		logsAvailable: ie,
		logStartCursor: V,
		logSize: H,
		logUnavailableReason: U,
		logSearch: ae,
		searchLogs: oe,
		open: de,
		close: fe,
		selectRun: pe,
		selectTab: me,
		setVisible: he,
		refresh: G,
		loadEvents: F,
		loadLogs: ce
	};
}
// src/features/tasks/detail/useTaskDetailNavigation.ts
function yt(e) {
	try {
		return ze(e);
	} catch {
		return null;
	}
}
function bt(e) {
	let t = g(null), n = k(() => {
		if (t.value) return t.value;
		let n = e.task.value;
		if (n?.source_system !== "team_management") return null;
		let r = yt(n.parent_task_id || n.parent?.id);
		if (!r || Re(r, n.id)) return null;
		let i = ve(e.selectedRun.value?.data), a = Re(i.parent_task_id, r) ? yt(i.parent_run_id) : null, o = Re(i.coordinator_task_id, r) ? yt(i.coordinator_run_id) : null;
		return {
			taskId: r,
			runId: a || o,
			filter: null
		};
	});
	function r() {
		!t.value && e.task.value?.source_system === "team_management" && e.taskId.value && (t.value = {
			taskId: e.taskId.value,
			runId: e.runId.value,
			filter: e.stepFilter.value
		});
	}
	function i() {
		t.value = null;
	}
	return {
		returnLocation: n,
		rememberCurrent: r,
		reset: i
	};
}
// src/features/tasks/teamWaitPresentation.ts
function xt(e) {
	return ["team_member_leave", "team_accept"].includes(String(e)) ? "等待成员账号空闲" : [
		"team_probe",
		"team_sync",
		"team_reverify",
		"team_member_roles",
		"team_member_remove",
		"team_invite"
	].includes(String(e)) ? "等待管理账号空闲" : "等待操作账号空闲";
}
function St(e) {
	if (e.source_system !== "team_management" || e.debug_pause || !["queued", "waiting"].includes(String(e.status))) return null;
	let t = e.waiting_reason;
	if (t === "waiting_child") return {
		label: "等待子任务结果",
		active: !0
	};
	if (t === "waiting_summary") return {
		label: "正在汇总结果",
		active: !0
	};
	if (t === "waiting_account") return {
		label: xt(e.task_type),
		active: !1
	};
	if (t === "waiting_sync") return {
		label: "等待工作区同步",
		active: !1
	};
	if (t === "waiting_capacity") return {
		label: "等待可用席位",
		active: !1
	};
	if (t === "waiting_remote") return {
		label: "等待远端结果",
		active: !0
	};
	if (["runtime_execution_paused", "execution_scope_entry_failed"].includes(String(t))) return {
		label: "等待执行恢复",
		active: !1
	};
	if (!t && e.next_actions?.some((e) => e.action === "await_child")) return {
		label: "等待子任务结果",
		active: !0
	};
	let n = e.admission_wait_reasons?.[0];
	return (n?.code || e.admission_wait_reason) === "account_busy" ? {
		label: n?.scope_kind === "account" ? xt(e.task_type) : "等待执行条件",
		active: !1
	} : null;
}
// src/features/tasks/detail/TaskFailure.vue?vue&type=script&setup=true&lang.ts
var Ct = {
	key: 1,
	class: "tc-progress-failure tc-task-failure"
}, wt = { key: 0 }, Tt = { key: 1 }, Et = {
	key: 2,
	class: "tc-failure-secondary"
}, Dt = { key: 3 }, Ot = { key: 0 }, kt = { key: 1 }, At = { key: 2 }, jt = /* @__PURE__ */ n({
	__name: "TaskFailure",
	props: {
		failure: {},
		execution: {},
		status: {},
		suppressInferredFailure: { type: Boolean }
	},
	emits: ["child"],
	setup(e, { emit: t }) {
		let n = e, i = t, o = k(() => n.failure && ge(n.failure) ? n.failure : null), s = k(() => n.suppressInferredFailure && o.value ? null : n.failure), c = (e) => q(e).replace(/\s+/g, " ").trim(), l = k(() => {
			let e = o.value, t = n.execution;
			if (!n.suppressInferredFailure || !e || !t) return !1;
			let r = c(e.message), i = c(t.error_message), a = c(e.error_info?.display_code || e.error_info?.code), s = c(t.error_info?.display_code || t.error_info?.code);
			if (!(/^SYS-DIAG-/i.test(s) || /_diagnostics_missing$/.test(s)) || !a || a !== s) return !1;
			let l = c(e.error_info?.cause_summary || e.error_info?.summary), u = c(t.error_info?.cause_summary || t.error_info?.summary);
			return l && u && l !== u ? !1 : !i || !!r && i === r;
		}), u = k(() => l.value ? null : n.execution), d = k(() => !!(u.value?.error_message || u.value?.error_info)), f = k(() => (s.value?.country_failures || []).filter((e) => q(e.country).trim())), p = k(() => {
			let e = s.value;
			return e ? f.value.length && !e.error_info?.auto_refresh_at_failed ? `${f.value.length} 个国家查询失败，展开查看具体原因` : _e(e) : "";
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
		return (t, n) => e.execution?.diagnostic_state === "ready" || e.execution?.diagnostic_state === "stale" ? (r(), S(ke, {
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
		])) : s.value || d.value ? (r(), L("details", Ct, [
			C("summary", null, [
				s.value ? (r(), L("strong", wt, w(I(ge)(s.value) ? "历史失败位置" : "失败位置") + "：" + w(g.value), 1)) : (r(), L("strong", Tt, "执行失败")),
				C("span", null, w(p.value || _.value), 1),
				s.value && d.value && !y.value ? (r(), L("span", Et, "执行错误：" + w(_.value), 1)) : m("", !0),
				u.value?.error_info?.display_code ? (r(), L("small", Dt, w(u.value.error_info.display_code), 1)) : m("", !0)
			]),
			f.value.length ? (r(), L("ul", Ot, [(r(!0), L(v, null, a(f.value, (e, t) => (r(), L("li", { key: t }, w(e.country) + "：" + w(e.summary || "诊断记录不完整"), 1))), 128))])) : m("", !0),
			s.value?.event_id ? (r(), L("p", kt, "关联事件 " + w(s.value.event_id), 1)) : m("", !0),
			s.value?.reconcile_required || ["request_unknown", "attention_required"].includes(I(q)(e.status)) ? (r(), L("p", At, "原请求证据已保留")) : m("", !0),
			C("pre", null, w(JSON.stringify(b.value, null, 2)), 1)
		])) : m("", !0);
	}
}), Mt = {
	class: "tc-team-child-tasks",
	"aria-label": "Team 子任务执行列表"
}, Nt = { class: "tc-team-child-tasks__heading" }, Pt = {
	key: 0,
	class: "tc-detail-muted"
}, Ft = {
	key: 1,
	class: "tc-detail-muted"
}, It = {
	key: 2,
	class: "tc-detail-muted"
}, Lt = {
	key: 3,
	class: "tc-team-child-task-list"
}, Rt = { class: "tc-team-child-task__main" }, zt = { class: "tc-team-child-task__id" }, Bt = { class: "tc-team-child-task__facts" }, Vt = { key: 0 }, Ht = [
	"disabled",
	"title",
	"aria-label",
	"onClick"
], Ut = {
	key: 0,
	class: "tc-team-child-task__unavailable"
}, Wt = /* @__PURE__ */ n({
	__name: "TeamChildTasks",
	props: {
		children: {},
		parentStatus: {},
		waitLabel: {}
	},
	emits: ["child"],
	setup(e, { emit: t }) {
		let n = e, i = t, o = k(() => n.children.map((e) => {
			let t = null;
			try {
				e.task_id != null && e.task_id !== "" && (t = Le(e.task_id));
			} catch {}
			let n = null;
			try {
				n = ze(e.run_id);
			} catch {}
			return {
				...e,
				task_id: t,
				run_id: n
			};
		})), s = k(() => q(n.parentStatus).toLowerCase()), c = k(() => [
			"success",
			"partial_success",
			"failed",
			"stopped",
			"cancelled",
			"interrupted",
			"deactivated",
			"unsupported",
			"attention_required",
			"request_unknown",
			"manual_reconcile",
			"password_confirmation_pending"
		].includes(s.value)), l = k(() => {
			let e = o.value.find((e) => [
				"waiting",
				"queued",
				"pending"
			].includes(q(e.status).toLowerCase())), t = q(e?.current_stage).toLowerCase();
			return e?.task_type === "team_member_roles" ? "等待成员角色调整" : e?.task_type === "team_member_leave" ? "等待成员退出" : e?.task_type === "team_member_remove" ? "等待成员移出" : e?.task_type === "team_invite" || t === "invite" ? "等待发送邀请" : e?.task_type === "team_accept" || [
				"member_auth",
				"accept",
				"member_verify",
				"persist"
			].includes(t) ? "等待成员核验" : "等待子任务";
		}), u = k(() => c.value ? je(s.value) : n.waitLabel ? n.waitLabel : [
			"waiting",
			"queued",
			"pending",
			"running"
		].includes(s.value) && o.value.some((e) => [
			"waiting",
			"queued",
			"pending"
		].includes(q(e.status).toLowerCase())) ? l.value : s.value === "running" || s.value === "queued" || s.value === "pending" ? "执行中" : je(s.value)), d = k(() => je(s.value));
		function f(e) {
			return q(e.label).trim() || (e.task_type === "team_invite" ? "发送邀请" : e.task_type === "team_accept" ? "成员认证、接受邀请与保存" : B("task_type", e.task_type));
		}
		function p(e) {
			let t = q(e.current_stage_label).trim();
			if (t) return t;
			let n = q(e.current_stage).trim();
			return n ? B("stage", n) : "—";
		}
		function h(e) {
			if (e.duration_ms != null && Number.isFinite(Number(e.duration_ms))) return oe(e.duration_ms);
			let t = Date.parse(q(e.started_at)), n = Date.parse(q(e.completed_at));
			return Number.isFinite(t) && Number.isFinite(n) && n >= t ? oe(n - t) : "—";
		}
		function g(e) {
			let t = ve(e.error_info), n = Object.keys(t).length ? Be(t) : "", r = q(e.error_message).trim();
			return n && n !== "原因未分类" ? [n, r].filter(Boolean).join(" · ") : r;
		}
		function _(e) {
			return e.available !== !1 && e.task_id != null && e.run_id != null;
		}
		function y(e) {
			return _(e) ? je(e.status) : "记录不可用";
		}
		function b(e) {
			e.available !== !1 && e.task_id != null && e.run_id != null && i("child", e.task_id, e.run_id);
		}
		return (e, t) => (r(), L("div", Mt, [C("div", Nt, [C("div", null, [t[0] ||= R("子任务明细 · ", -1), C("strong", null, w(u.value), 1)]), C("small", null, "整体状态：" + w(d.value), 1)]), !o.value.length && !c.value ? (r(), L("p", Pt, "等待子任务创建")) : !o.value.length && s.value === "success" ? (r(), L("p", Ft, "本次无独立子任务")) : o.value.length ? (r(), L("ul", Lt, [(r(!0), L(v, null, a(o.value, (e, n) => (r(), L("li", {
			key: `${String(e.task_type || "child")}:${String(e.task_id ?? "missing-task")}:${String(e.run_id ?? "missing-run")}:${n}`,
			class: x(["tc-team-child-task", `tc-team-child-task--${_(e) ? I(Pe)(e.status) : "neutral"}`])
		}, [
			C("div", Rt, [C("strong", null, w(f(e)), 1), C("span", zt, [R(w(e.task_id == null ? "任务编号缺失" : `任务 #${e.task_id}`), 1), e.run_id == null ? (r(), L(v, { key: 1 }, [R(" · 运行编号缺失")], 64)) : (r(), L(v, { key: 0 }, [R(" · 运行 #" + w(e.run_id), 1)], 64))])]),
			C("span", { class: x(["tc-team-child-task__status", `tc-team-child-task__status--${_(e) ? I(Pe)(e.status) : "neutral"}`]) }, w(y(e)), 3),
			C("dl", Bt, [
				C("div", null, [t[1] ||= C("dt", null, "当前阶段", -1), C("dd", null, w(p(e)), 1)]),
				C("div", null, [t[2] ||= C("dt", null, "耗时", -1), C("dd", null, w(h(e)), 1)]),
				g(e) ? (r(), L("div", Vt, [t[3] ||= C("dt", null, "失败原因", -1), C("dd", null, w(g(e)), 1)])) : m("", !0)
			]),
			C("button", {
				type: "button",
				disabled: !_(e),
				title: _(e) ? "查看详情" : "子任务记录不可用",
				"aria-label": _(e) ? `查看${f(e)}详情` : "子任务记录不可用",
				onClick: (t) => b(e)
			}, "查看详情", 8, Ht),
			_(e) ? m("", !0) : (r(), L("small", Ut, "子任务记录不可用"))
		], 2))), 128))])) : (r(), L("p", It, "本次未创建独立子任务"))]));
	}
}), Gt = {
	key: 0,
	class: "tc-progress",
	"aria-label": "执行进度"
}, Kt = { class: "tc-progress-heading" }, qt = ["data-step-count"], Jt = [
	"aria-pressed",
	"title",
	"onClick"
], Yt = { class: "tc-step-meta" }, Xt = { key: 0 }, Zt = {
	key: 0,
	class: "tc-step-deps"
}, Qt = ["aria-label", "onClick"], $t = {
	key: 1,
	class: "tc-detail-muted"
}, en = {
	key: 2,
	class: "tc-flow-relations"
}, tn = { class: "tc-flow-relations__count" }, nn = { class: "tc-flow-relations__panel" }, rn = { class: "tc-flow-relations__hint" }, an = { class: "tc-flow-relations__grid" }, on = { class: "tc-flow-relation__head" }, sn = { class: "tc-flow-relation__status" }, cn = {
	key: 2,
	class: "tc-child-tasks"
}, ln = ["onClick"], un = { id: "tc-step-title" }, dn = { class: "tc-step-dialog-body" }, fn = /* @__PURE__ */ n({
	__name: "TaskProgress",
	props: {
		progress: {},
		filter: {},
		active: { type: Boolean },
		context: {},
		taskType: {},
		waitLabel: {},
		execution: {}
	},
	emits: ["filter", "child"],
	setup(e, { emit: n }) {
		let i = e, o = n, s = k(() => i.taskType === "team_join" || i.taskType?.startsWith("team_") && i.progress?.outcome?.is_coordinator === !0), c = k(() => i.progress?.main_steps || []), u = k(() => he(i.progress?.main_steps)), f = k(() => {
			let e = u.value.length;
			return e <= 1 ? 1 : e === 2 ? 2 : e === 3 ? 3 : e === 4 ? 4 : e === 5 ? 5 : e === 6 ? 3 : e <= 8 ? 4 : 5;
		}), p = M(null), h = k(() => c.value.find((e) => Y(e) === p.value)), g = M(), _ = null, y = k(() => Ne(i.progress?.outcome?.child_tasks).flatMap((e) => {
			try {
				return [{
					...e,
					task_id: Le(e.task_id),
					run_id: ze(e.run_id),
					task_type: e.task_type,
					status: e.status
				}];
			} catch {
				return [];
			}
		})), b = k(() => i.progress?.outcome?.child_tasks || []), T = k(() => b.value.some((e) => e.available === !0 && e.task_id != null && e.run_id != null)), D = k(() => {
			let e = ve(i.progress?.debug_pause);
			if (e.state === "paused") return `调试暂停 · 等待结束调试${e.paused_at ? ` · ${z(q(e.paused_at))}` : ""}`;
			let t = i.progress?.current;
			if (!t) return "执行阶段";
			let n = t, r = c.value.find((e) => Y(e) === q(n.step_id)), a = r ? K(r) : "", o = q(n.label || n.step_id), s = q(n.state).toLowerCase();
			if (s === "success" || s === "skipped") {
				let e = q(n.next_label);
				return e ? `当前：已完成${o} · 正在进入${e}` : `当前：已完成${o} · 正在进入下一阶段`;
			}
			let l = q(n.child_label);
			if (a && l && a !== l) return `当前：${a} · ${l}`;
			let u = l && l !== o ? ` · ${l}` : "";
			return `当前：${o || "执行中"}${u}`;
		}), j = k(() => i.progress?.source === "legacy_derived" ? "历史记录还原" : i.progress?.source === "insufficient_evidence" ? "无细分阶段记录" : "按实际执行顺序与依赖排列");
		function ee(e) {
			return [
				K(e),
				Oe(e),
				...pe(e),
				...Te(e).filter((e) => e.label === "过程记录").map((e) => e.value),
				e.reason || e.message,
				"点击筛选事件和日志"
			].filter(Boolean).join(" · ");
		}
		function te(e) {
			return Y(e) === i.filter || !!(i.filter && e.raw_stages?.includes(i.filter));
		}
		async function N(e) {
			_ = document.activeElement instanceof HTMLElement ? document.activeElement : null, p.value = Y(e), await t(), g.value?.open || g.value?.showModal();
		}
		function ne() {
			g.value?.close(), p.value = null, _?.isConnected && _.focus({ preventScroll: !0 }), _ = null;
		}
		function P(e) {
			let t = g.value?.querySelector(".tc-step-dialog-body");
			!t || e.ctrlKey || e.shiftKey || !e.deltaY || t.contains(e.target) || t.scrollHeight <= t.clientHeight || (e.preventDefault(), t.scrollTop += e.deltaY * (e.deltaMode === 1 ? 16 : e.deltaMode === 2 ? t.clientHeight : 1));
		}
		return d(() => [i.context, i.active], ne), E(() => g.value?.close()), (t, n) => e.progress ? (r(), L("section", Gt, [
			s.value ? (r(), S(Wt, {
				key: 0,
				children: b.value,
				"parent-status": e.progress.outcome.status,
				"wait-label": e.waitLabel,
				onChild: n[0] ||= (e, t) => o("child", e, t)
			}, null, 8, [
				"children",
				"parent-status",
				"wait-label"
			])) : (r(), L(v, { key: 1 }, [
				C("div", Kt, [C("strong", null, w(D.value), 1), C("small", null, w(j.value), 1)]),
				u.value.length ? (r(), L("ul", {
					key: 0,
					class: "tc-progress-track",
					"data-step-count": u.value.length,
					style: A({ "--tc-step-cols": String(f.value) }),
					"aria-label": "执行阶段，排列不代表固定顺序"
				}, [(r(!0), L(v, null, a(u.value, (e) => (r(), L("li", {
					key: I(Y)(e),
					class: x([
						"tc-step",
						`tc-step--${I(ie)(e)}`,
						{ "tc-step--selected": te(e) }
					])
				}, [C("button", {
					type: "button",
					class: "tc-step-select",
					"aria-pressed": te(e),
					title: ee(e),
					onClick: (t) => o("filter", te(e) ? null : I(Y)(e))
				}, [
					n[4] ||= C("span", {
						class: "tc-step-dot",
						"aria-hidden": "true"
					}, null, -1),
					C("strong", null, w(I(K)(e)), 1),
					C("span", Yt, [
						R(w(I(Oe)(e)), 1),
						I(me)(e) == null ? m("", !0) : (r(), L("small", Xt, " · " + w(I(oe)(I(me)(e))), 1)),
						(r(!0), L(v, null, a(I(pe)(e), (e) => (r(), L("small", { key: e }, " · " + w(e), 1))), 128))
					]),
					I(ye)(e, c.value).length ? (r(), L("span", Zt, [(r(!0), L(v, null, a(I(ye)(e, c.value), (e) => (r(), L("em", {
						key: e,
						class: "tc-step-dep-chip"
					}, w(e), 1))), 128))])) : m("", !0)
				], 8, Jt), C("button", {
					type: "button",
					class: "tc-step-inspect",
					"aria-label": `查看${I(K)(e)}的时间、阶段事件与子步骤`,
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
				})], -1)]], 8, Qt)], 2))), 128))], 12, qt)) : (r(), L("p", $t, "此运行没有完整步骤快照，可继续查看事件、日志和诊断资源。")),
				c.value.length ? (r(), L("details", en, [C("summary", null, [n[6] ||= C("span", { class: "tc-flow-relations__title" }, "依赖与完整阶段记录", -1), C("span", tn, w(c.value.length) + " 个阶段", 1)]), C("div", nn, [C("p", rn, w(e.progress.structure?.parallelism === "explicit" ? "并行分组来自执行记录；依赖关系单独显示。" : "已记录的阶段按首次出现时间排列；未记录的并行关系不作推断。"), 1), C("div", an, [(r(!0), L(v, null, a(c.value, (e) => (r(), L("div", {
					key: I(Y)(e),
					class: "tc-flow-relation"
				}, [C("div", on, [C("strong", null, w(I(K)(e)), 1), C("span", sn, w(I(Oe)(e)), 1)]), l(De, {
					step: e,
					siblings: c.value
				}, null, 8, ["step", "siblings"])]))), 128))])])])) : m("", !0)
			], 64)),
			l(jt, {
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
			!s.value && y.value.length ? (r(), L("div", cn, [n[7] ||= C("strong", null, "独立子任务", -1), (r(!0), L(v, null, a(y.value, (e) => (r(), L("button", {
				key: e.task_id,
				type: "button",
				onClick: (t) => o("child", e.task_id, e.run_id)
			}, w(I(B)("task_type", I(q)(e.task_type))) + " #" + w(e.task_id) + " · " + w(I(je)(e.status)), 9, ln))), 128))])) : m("", !0),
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
			}, [C("header", null, [C("h3", un, w(h.value ? I(K)(h.value) : "步骤详情"), 1), C("button", {
				type: "button",
				autofocus: "",
				onClick: ne
			}, "关闭")]), C("div", dn, [h.value ? (r(), S(we, {
				key: 0,
				step: h.value,
				siblings: c.value
			}, null, 8, ["step", "siblings"])) : m("", !0)])], 544)
		])) : m("", !0);
	}
}), pn = { class: "tc-detail-header" }, mn = { id: "tc-detail-title" }, hn = { key: 0 }, gn = ["title"], _n = {
	key: 1,
	class: "tc-detail-run"
}, vn = ["value", "disabled"], yn = ["value"], bn = {
	key: 1,
	value: ""
}, xn = ["value"], Sn = { class: "tc-detail-header-actions" }, Cn = ["disabled"], wn = {
	key: 0,
	class: "tc-detail-navigation",
	"aria-label": "任务层级"
}, Tn = ["disabled"], En = { key: 0 }, Dn = {
	key: 1,
	class: "tc-detail-error",
	role: "alert"
}, On = { key: 0 }, kn = ["disabled"], An = {
	key: 2,
	class: "tc-detail-empty",
	role: "status"
}, jn = {
	key: 0,
	class: "tc-detail-notice"
}, Mn = {
	key: 1,
	class: "tc-detail-notice"
}, Nn = {
	key: 3,
	class: "tc-detail-error",
	role: "status"
}, Pn = { class: "tc-detail-view-toolbar" }, Fn = [
	"id",
	"data-detail-tab",
	"aria-selected",
	"aria-controls",
	"tabindex",
	"onClick"
], In = {
	key: 0,
	class: "tc-detail-read-toolbar"
}, Ln = ["aria-pressed", "disabled"], Rn = ["aria-pressed", "disabled"], zn = {
	id: "tc-detail-panel-events",
	role: "tabpanel",
	"aria-labelledby": "tc-detail-tab-events",
	tabindex: "0"
}, Bn = {
	key: 0,
	class: "tc-detail-error",
	role: "alert"
}, Vn = ["disabled"], Hn = {
	key: 1,
	class: "tc-detail-notice"
}, Un = {
	key: 2,
	class: "tc-detail-empty",
	role: "status"
}, Wn = { class: "tc-event-meta" }, Gn = ["data-level"], Kn = { class: "tc-event-stage" }, qn = {
	key: 0,
	class: "tc-event-step"
}, Jn = ["data-state"], Yn = { class: "tc-event-id" }, Xn = {
	key: 0,
	class: "tc-technical"
}, Zn = ["disabled"], Qn = {
	id: "tc-detail-panel-logs",
	role: "tabpanel",
	"aria-labelledby": "tc-detail-tab-logs",
	tabindex: "0"
}, $n = {
	key: 0,
	class: "tc-detail-error",
	role: "alert"
}, er = ["disabled"], tr = { class: "tc-log-toolbar" }, nr = ["disabled"], rr = ["disabled"], ir = ["disabled"], ar = {
	class: "tc-log-view",
	role: "group",
	"aria-label": "日志显示方式"
}, or = ["aria-pressed"], sr = ["aria-pressed"], cr = ["href"], lr = ["href"], ur = { key: 2 }, dr = {
	key: 1,
	class: "tc-detail-notice"
}, fr = {
	key: 2,
	class: "tc-detail-notice",
	role: "status"
}, pr = ["disabled"], mr = {
	key: 4,
	class: "tc-detail-notice"
}, hr = {
	key: 5,
	class: "tc-detail-empty",
	role: "status"
}, gr = ["data-level"], _r = { class: "tc-event-meta" }, vr = ["data-level"], yr = { class: "tc-log-stage" }, br = { key: 0 }, xr = {
	key: 0,
	class: "tc-log-raw"
}, Sr = {
	key: 1,
	class: "tc-log-message"
}, Cr = {
	key: 2,
	class: "tc-log-truncation"
}, wr = {
	key: 3,
	class: "tc-technical"
}, Tr = ["disabled"], Er = {
	id: "tc-detail-panel-artifacts",
	role: "tabpanel",
	"aria-labelledby": "tc-detail-tab-artifacts",
	tabindex: "0"
}, Dr = {
	key: 0,
	class: "tc-artifact"
}, Or = { key: 0 }, kr = { class: "tc-artifact-links" }, Ar = ["href"], jr = ["href"], Mr = ["href"], Nr = {
	key: 1,
	class: "tc-detail-empty"
}, Pr = {
	key: 2,
	class: "tc-technical"
}, Fr = { class: "tc-detail-footer" }, Ir = {
	key: 1,
	role: "status"
}, Lr = /* @__PURE__ */ n({
	__name: "TaskDetail",
	emits: ["close", "refresh"],
	setup(e, { expose: n, emit: i }) {
		let s = i, c = vt(void 0, () => s("refresh")), { opened: u, taskId: f, runId: p, task: h, runs: g, selectedRun: _, progress: y, events: T, logs: D, tab: A, stepFilter: j, error: te, progressError: P, eventsError: F, logsError: re, loading: ie, eventsLoading: V, logsLoading: H, eventsMode: U, logsMode: ae, eventsEarlier: se, eventsMore: ce, logsEarlier: le, logsMore: ue, logsAvailable: W, logStartCursor: G, logSize: de, logUnavailableReason: pe, logSearch: me } = c, he = bt(c), { returnLocation: ge } = he, _e = M(), J = M(), ye = M(0), xe = M("text"), we = M(""), Te = Intl.DateTimeFormat().resolvedOptions().timeZone, De = [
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
		], Oe = k(() => y.value?.main_steps || []), ke = k(() => Oe.value.find((e) => Y(e) === j.value || !!(j.value && e.raw_stages?.includes(j.value)))), Ne = k(() => fe(T.value.filter((e) => Ee(e, j.value, Oe.value)))), Ie = k(() => D.value), Le = (e) => f.value && p.value ? Fe.logDownloadUrl(f.value, p.value, e, {
			stage: j.value || void 0,
			q: me.value || void 0
		}) : "", ze = k(() => ({
			not_configured: "此运行没有保存日志文件",
			file_missing: "日志文件已不存在，历史内容可能未采集或已被清理",
			path_rejected: "日志文件路径不可用",
			read_failed: "日志文件暂时无法读取",
			incomplete_last_line: "日志文件末尾有尚未完整保存的记录；其余完整内容可正常阅读"
		})[pe.value || ""] || "当前 Run 没有可用运行日志，可查看事件时间线"), Be = k(() => Ne.value.map((e) => {
			let t = Ae(e), n = Ce(e.detail);
			return {
				event: e,
				state: t,
				timestamp: z(e.created_at),
				stageLabel: e.stage_label || B("stage", e.stage),
				association: $e(e),
				stateLabel: t ? je(t) : "记录",
				detailJson: n ? JSON.stringify(n, null, 2) : null
			};
		})), X = /* @__PURE__ */ new WeakMap(), Ve = 0, He = k(() => Ie.value.map((e) => {
			X.has(e) || X.set(e, ++Ve);
			let t = Ce(e.fields);
			return {
				item: e,
				key: X.get(e),
				timestamp: e.ts ? z(e.ts) : "时间缺失",
				detailJson: t ? JSON.stringify(t, null, 2) : null,
				rawJson: JSON.stringify(e, null, 2)
			};
		})), Z = k(() => p.value ? _.value : h.value), Ue = k(() => St({
			source_system: h.value?.source_system,
			task_type: h.value?.task_type,
			account_id: h.value?.account_id,
			...Z.value
		})), We = k(() => Ue.value?.label || (Z.value?.status === "queued" ? be(Z.value) : "")), Ge = k(() => h.value?.email_snapshot || h.value?.email || (h.value?.account_id ? `账号 #${h.value.account_id}` : h.value?.target_id || "执行记录与诊断")), Ke = k(() => (h.value?.resources || []).filter((e) => !p.value || Re(e.run_id, p.value))), qe = k(() => _.value?.debug_artifacts), Je = k(() => ve(_.value?.debug_pause || y.value?.debug_pause)), Ye = null, Xe = !1, Ze = 0, Qe = () => JSON.stringify([
			f.value,
			p.value,
			A.value,
			j.value,
			me.value
		]);
		function $e(e) {
			let t = ve(e.detail), n = q(e.main_step_id || t.main_step_id), r = q(e.raw_stage || t.raw_stage || e.stage), i = Oe.value.filter((e) => n ? Y(e) === n : e.raw_stages?.includes(r));
			if (i.length !== 1) {
				let t = q(e.event_id || e.id);
				if (t) {
					let e = Oe.value.filter((e) => Me(e.event_ids).includes(t));
					e.length === 1 && (i = e);
				}
			}
			if (i.length !== 1 && (r === "nested_live_check" || (r === "remote_request" || r === "reconcile") && q(t.action) === "token_refresh")) {
				let e = Oe.value.find((e) => Y(e) === "refresh_token") || Oe.value.find((e) => Y(e) === "access_token") || Oe.value.find((e) => Y(e) === "authenticate");
				if (e) return K(e);
			}
			return i.length !== 1 && (r === "queued" || q(e.event_type).startsWith("run.")) ? "运行状态" : i.length === 1 ? K(i[0]) : "未关联步骤";
		}
		function et() {
			u.value && (Ze += 1, Xe = !1, c.close(), he.reset(), Ye?.isConnected && Ye.focus({ preventScroll: !0 }), Ye = null, s("close"));
		}
		function tt() {
			_e.value?.close(), et();
		}
		async function nt(e, t, n) {
			return he.reset(), at(e, t, n);
		}
		function rt(e, t) {
			return he.rememberCurrent(), at(e, t);
		}
		function it() {
			let e = ge.value;
			if (e?.runId) return he.reset(), at(e.taskId, e.runId, e.filter);
		}
		async function at(e, n, r) {
			u.value || (Ye = document.activeElement instanceof HTMLElement ? document.activeElement : null), ye.value = 0, c.setVisible(!document.hidden);
			let i = c.open(e, n, r);
			return await t(), !_e.value?.open && u.value && _e.value?.showModal(), i;
		}
		function ot(e) {
			e || (Ze += 1, Xe = !1), c.setVisible(e);
		}
		function st() {
			ot(!document.hidden);
		}
		function ct(e) {
			ye.value = 0, c.selectRun(e.target.value);
		}
		async function lt(e) {
			ye.value = 0, await c.selectTab(e), await t(), J.value && (J.value.scrollTop = 0);
		}
		function ut(e) {
			if (![
				"ArrowLeft",
				"ArrowRight",
				"Home",
				"End"
			].includes(e.key)) return;
			let t = De.findIndex((e) => e.id === A.value), n = e.key === "Home" ? 0 : e.key === "End" ? De.length - 1 : (t + (e.key === "ArrowRight" ? 1 : -1) + De.length) % De.length;
			e.preventDefault(), lt(De[n].id), e.currentTarget.querySelector(`[data-detail-tab="${De[n].id}"]`)?.focus();
		}
		async function dt(e) {
			let n = ++Ze, r = Qe();
			Xe = !0;
			let i = J.value?.scrollHeight || 0, a = J.value?.scrollTop || 0;
			A.value === "events" && e !== "previous" ? await c.loadEvents(e) : await c.loadLogs(e), await t(), n === Ze && r === Qe() && (J.value && e === "previous" ? J.value.scrollTop = a + J.value.scrollHeight - i : J.value && e !== "next" && (J.value.scrollTop = e === "tail" ? J.value.scrollHeight : 0), ye.value = 0, Xe = !1);
		}
		function ft() {
			J.value && (J.value.scrollTop = J.value.scrollHeight), ye.value = 0;
		}
		function pt(e) {
			let t = J.value;
			_e.value && _e.value.scrollHeight > _e.value.clientHeight + 1 || e.defaultPrevented || e.target instanceof Element && e.target.closest(".tc-step-dialog") || !t || e.ctrlKey || e.shiftKey || t.contains(e.target) || !e.deltaY || t.scrollHeight <= t.clientHeight || (e.preventDefault(), t.scrollTop += e.deltaY * (e.deltaMode === 1 ? 16 : e.deltaMode === 2 ? t.clientHeight : 1));
		}
		return d([T, D], async ([e, n], [r, i]) => {
			if (Xe) return;
			let a = J.value, o = !a || a.scrollTop + a.clientHeight >= a.scrollHeight - 40, s = A.value === "events" ? e.length - r.length : A.value === "logs" ? n.length - i.length : 0;
			s <= 0 || (await t(), o ? ft() : ye.value += s);
		}), d([
			f,
			p,
			A,
			j,
			me
		], () => {
			Ze += 1, Xe = !1;
		}), d(me, (e) => {
			we.value = e;
		}), d(j, () => {
			ye.value = 0, J.value && (J.value.scrollTop = 0);
		}), o(() => {
			st(), document.addEventListener("visibilitychange", st);
		}), E(() => {
			Ze += 1, document.removeEventListener("visibilitychange", st), _e.value?.close();
		}), n({
			open: nt,
			close: tt,
			setVisible: ot
		}), (e, t) => (r(), S(b, { to: "body" }, [C("dialog", {
			ref_key: "dialog",
			ref: _e,
			class: "tc-detail-dialog",
			"aria-labelledby": "tc-detail-title",
			onCancel: O(tt, ["prevent"]),
			onClose: et,
			onWheel: pt
		}, [
			C("header", pn, [
				C("h2", mn, [R("任务 #" + w(I(f)) + " ", 1), I(h) ? (r(), L("span", hn, w(I(B)("task_type", I(h).task_type)), 1)) : m("", !0)]),
				C("span", {
					class: "tc-detail-target",
					title: String(Ge.value),
					tabindex: "0"
				}, w(Ge.value), 9, gn),
				Z.value ? (r(), L("div", {
					key: 0,
					class: x(["tc-detail-status", `tc-detail-status--${I(Pe)(Z.value.status)}`])
				}, [C("strong", null, w(I(B)("status", Z.value.status)), 1), C("span", null, "耗时 " + w(I(oe)(Z.value.duration_ms)), 1)], 2)) : m("", !0),
				I(h) ? (r(), L("label", _n, [t[16] ||= C("span", null, "运行", -1), C("select", {
					value: I(p) || "",
					"aria-label": "选择执行实例",
					disabled: I(g).length < 2 && (!I(p) || !!I(_)),
					onChange: ct
				}, [I(p) && !I(_) ? (r(), L("option", {
					key: 0,
					value: I(p),
					disabled: ""
				}, "运行 #" + w(I(p)) + " 不可用", 9, yn)) : I(g).length ? m("", !0) : (r(), L("option", bn, "暂无运行")), (r(!0), L(v, null, a(I(g), (e) => (r(), L("option", {
					key: e.id,
					value: e.id
				}, "第 " + w(e.run_no || "—") + " 次 · " + w(I(B)("status", e.status)), 9, xn))), 128))], 40, vn)])) : m("", !0),
				C("div", Sn, [C("button", {
					type: "button",
					class: "ui-refresh-button",
					disabled: I(ie),
					onClick: t[0] ||= (...e) => I(c).refresh && I(c).refresh(...e)
				}, w(I(ie) ? "刷新中…" : "刷新"), 9, Cn), C("button", {
					type: "button",
					autofocus: "",
					"aria-label": "关闭任务详情",
					onClick: tt
				}, "关闭")])
			]),
			I(ge) ? (r(), L("nav", wn, [C("button", {
				type: "button",
				disabled: I(ge).runId == null,
				onClick: it
			}, "返回主任务 #" + w(I(ge).taskId), 9, Tn), I(ge).runId == null ? (r(), L("small", En, "主任务运行引用缺失，无法定位原执行。")) : m("", !0)])) : m("", !0),
			I(te) ? (r(), L("div", Dn, [
				R("读取任务失败：" + w(I(te)), 1),
				I(h) ? (r(), L("span", On, "。保留上次已读取的记录。")) : m("", !0),
				C("button", {
					type: "button",
					disabled: I(ie),
					onClick: t[1] ||= (...e) => I(c).refresh && I(c).refresh(...e)
				}, "重试", 8, kn)
			])) : m("", !0),
			I(ie) && !I(h) ? (r(), L("div", An, "正在读取任务详情…")) : m("", !0),
			I(h) ? (r(), L(v, { key: 3 }, [
				We.value && Je.value.state !== "paused" ? (r(), L("p", jn, w(We.value), 1)) : m("", !0),
				Je.value.state === "paused" ? (r(), L("p", Mn, [t[17] ||= R("调试暂停，等待结束调试。", -1), Je.value.hold_until ? (r(), L(v, { key: 0 }, [R("保留至 " + w(I(z)(Je.value.hold_until)) + "。", 1)], 64)) : m("", !0)])) : m("", !0),
				I(y) ? m("", !0) : (r(), S(jt, {
					key: 2,
					execution: Z.value,
					status: Z.value?.status,
					onChild: rt
				}, null, 8, ["execution", "status"])),
				l(fn, {
					progress: I(y),
					"task-type": I(h)?.task_type,
					"wait-label": Ue.value?.label,
					execution: Z.value,
					filter: I(j),
					active: I(u),
					context: `${I(f)}:${I(p)}`,
					onFilter: t[2] ||= (e) => j.value = e,
					onChild: rt
				}, null, 8, [
					"progress",
					"task-type",
					"wait-label",
					"execution",
					"filter",
					"active",
					"context"
				]),
				I(P) ? (r(), L("p", Nn, [R("进度读取失败：" + w(I(P)), 1), I(y) ? (r(), L(v, { key: 0 }, [R("；保留上次快照")], 64)) : m("", !0)])) : m("", !0),
				C("div", Pn, [
					C("div", {
						class: "tc-detail-tabs",
						role: "tablist",
						"aria-label": "任务详情视图",
						onKeydown: ut
					}, [(r(), L(v, null, a(De, (e) => C("button", {
						id: `tc-detail-tab-${e.id}`,
						key: e.id,
						type: "button",
						role: "tab",
						"data-detail-tab": e.id,
						"aria-selected": I(A) === e.id,
						"aria-controls": `tc-detail-panel-${e.id}`,
						tabindex: I(A) === e.id ? 0 : -1,
						onClick: (t) => lt(e.id)
					}, w(e.label), 9, Fn)), 64))], 32),
					C("div", { class: x(["tc-detail-filter", { "is-active": !!I(j) }]) }, [C("span", null, [t[18] ||= R("当前查看：", -1), C("strong", null, w(ke.value ? I(K)(ke.value) : I(j) || "全流程"), 1)]), I(j) ? (r(), L("button", {
						key: 0,
						type: "button",
						onClick: t[3] ||= (e) => j.value = null
					}, "清除步骤筛选")) : m("", !0)], 2),
					I(A) === "artifacts" ? m("", !0) : (r(), L("div", In, [C("button", {
						type: "button",
						"aria-pressed": (I(A) === "events" ? I(U) : I(ae)) === "start",
						disabled: I(V) || I(H) || !I(p),
						onClick: t[4] ||= (e) => dt("start")
					}, "从头加载", 8, Ln), C("button", {
						type: "button",
						"aria-pressed": (I(A) === "events" ? I(U) : I(ae)) === "tail",
						disabled: I(V) || I(H) || !I(p),
						onClick: t[5] ||= (e) => dt("tail")
					}, "最近记录", 8, Rn)]))
				]),
				C("div", {
					ref_key: "scroller",
					ref: J,
					class: "tc-detail-content"
				}, [
					N(C("section", zn, [
						I(F) ? (r(), L("p", Bn, [R("事件读取失败：" + w(I(F)), 1), C("button", {
							type: "button",
							disabled: I(V),
							onClick: t[6] ||= (e) => I(c).loadEvents()
						}, "重试", 8, Vn)])) : m("", !0),
						I(se) ? (r(), L("p", Hn, "当前展示最近记录；更早历史可通过“从头加载”读取。")) : m("", !0),
						Ne.value.length ? m("", !0) : (r(), L("div", Un, w(I(V) ? "正在读取事件…" : I(j) ? "当前步骤暂无关联事件" : "此运行暂无事件"), 1)),
						(r(!0), L(v, null, a(Be.value, (e) => (r(), L("article", {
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
							C("div", Wn, [
								C("time", null, w(e.timestamp), 1),
								C("span", {
									class: "tc-event-level",
									"data-level": (e.event.level || "INFO").toUpperCase()
								}, w(e.event.level || "INFO"), 9, Gn),
								C("strong", Kn, w(e.stageLabel), 1),
								e.association ? (r(), L("span", qn, w(e.association), 1)) : m("", !0),
								C("span", {
									class: "tc-event-state",
									"data-state": e.state || "info"
								}, w(e.stateLabel), 9, Jn),
								C("small", Yn, "事件 " + w(e.event.event_id || e.event.id), 1)
							]),
							C("p", null, w(e.event.message || "—"), 1),
							e.detailJson ? (r(), L("details", Xn, [t[19] ||= C("summary", null, "技术详情", -1), C("pre", null, w(e.detailJson), 1)])) : m("", !0)
						], 2))), 128)),
						I(ce) ? (r(), L("button", {
							key: 3,
							class: "tc-load-more",
							type: "button",
							disabled: I(V),
							onClick: t[7] ||= (e) => dt("next")
						}, w(I(V) ? "正在读取…" : "继续加载后续事件"), 9, Zn)) : m("", !0)
					], 512), [[ne, I(A) === "events"]]),
					N(C("section", Qn, [
						I(re) ? (r(), L("p", $n, [R("日志读取失败：" + w(I(re)), 1), C("button", {
							type: "button",
							disabled: I(H),
							onClick: t[8] ||= (e) => I(c).loadLogs()
						}, "重试", 8, er)])) : m("", !0),
						C("div", tr, [C("form", {
							class: "tc-log-search",
							role: "search",
							onSubmit: t[11] ||= O((e) => I(c).searchLogs(we.value), ["prevent"])
						}, [
							N(C("input", {
								"onUpdate:modelValue": t[9] ||= (e) => we.value = e,
								type: "search",
								"aria-label": "搜索本次运行完整日志",
								maxlength: "1000",
								placeholder: "搜索本次运行全部已保存日志",
								disabled: !I(W)
							}, null, 8, nr), [[ee, we.value]]),
							C("button", {
								type: "submit",
								disabled: I(H) || !I(W)
							}, "搜索全文", 8, rr),
							I(me) ? (r(), L("button", {
								key: 0,
								type: "button",
								disabled: I(H),
								onClick: t[10] ||= (e) => I(c).searchLogs("")
							}, "清除搜索", 8, ir)) : m("", !0)
						], 32), C("div", ar, [
							C("button", {
								type: "button",
								"aria-pressed": xe.value === "text",
								onClick: t[12] ||= (e) => xe.value = "text"
							}, "文本", 8, or),
							C("button", {
								type: "button",
								"aria-label": "查看原始日志记录",
								"aria-pressed": xe.value === "raw",
								onClick: t[13] ||= (e) => xe.value = "raw"
							}, "原始记录", 8, sr),
							I(W) && I(p) && !I(pe) ? (r(), L("a", {
								key: 0,
								href: Le("text"),
								download: ""
							}, "下载文本", 8, cr)) : m("", !0),
							I(W) && I(p) && !I(pe) ? (r(), L("a", {
								key: 1,
								href: Le("jsonl"),
								download: ""
							}, "下载 JSONL", 8, lr)) : m("", !0),
							I(W) && I(pe) ? (r(), L("small", ur, "末条记录保存完整后可下载")) : m("", !0)
						])]),
						I(W) ? (r(), L("p", dr, [
							R("已加载 " + w(I(D).length) + " 条", 1),
							I(de) == null ? m("", !0) : (r(), L(v, { key: 0 }, [R(" · 文件 " + w((I(de) / 1024).toFixed(1)) + " KB", 1)], 64)),
							I(G) == null ? m("", !0) : (r(), L(v, { key: 1 }, [R(" · 起始字节 " + w(I(G)), 1)], 64)),
							t[20] ||= R("。", -1),
							I(me) || I(j) ? (r(), L(v, { key: 2 }, [R("当前条件覆盖本次运行全部已保存日志。")], 64)) : (r(), L(v, { key: 3 }, [R("下载可获取本次运行全部已保存内容。")], 64))
						])) : m("", !0),
						I(W) && I(pe) ? (r(), L("p", fr, w(ze.value), 1)) : m("", !0),
						I(le) && I(G) != null ? (r(), L("button", {
							key: 3,
							class: "tc-load-more",
							type: "button",
							disabled: I(H),
							onClick: t[14] ||= (e) => dt("previous")
						}, "加载更早日志", 8, pr)) : I(le) ? (r(), L("p", mr, "当前为最近记录；更早内容可从头加载。")) : m("", !0),
						Ie.value.length ? m("", !0) : (r(), L("div", hr, w(I(H) ? "正在读取运行日志…" : I(W) ? I(me) || I(j) ? "本次运行全部已保存日志中没有匹配记录" : "此运行暂无日志" : ze.value), 1)),
						(r(!0), L(v, null, a(He.value, (e) => (r(), L("article", {
							key: e.key,
							class: "tc-log-line",
							"data-level": (e.item.level || "INFO").toUpperCase()
						}, [
							C("div", _r, [
								C("time", null, w(e.timestamp), 1),
								C("strong", {
									class: "tc-log-level",
									"data-level": (e.item.level || "INFO").toUpperCase()
								}, w(e.item.level || "INFO"), 9, vr),
								C("span", yr, w(e.item.stage_label || e.item.stage || "未关联步骤"), 1),
								e.item.parts && e.item.parts > 1 ? (r(), L("small", br, "长内容 " + w(e.item.part) + "/" + w(e.item.parts), 1)) : m("", !0)
							]),
							xe.value === "raw" ? (r(), L("pre", xr, w(e.rawJson), 1)) : (r(), L("pre", Sr, w(e.item.message), 1)),
							e.item.truncations?.length ? (r(), L("p", Cr, "部分技术字段保存时受到大小限制，请查看原始记录中的截断说明。")) : m("", !0),
							xe.value === "text" && e.detailJson ? (r(), L("details", wr, [t[21] ||= C("summary", null, "技术详情", -1), C("pre", null, w(e.detailJson), 1)])) : m("", !0)
						], 8, gr))), 128)),
						I(ue) ? (r(), L("button", {
							key: 6,
							class: "tc-load-more",
							type: "button",
							disabled: I(H),
							onClick: t[15] ||= (e) => dt("next")
						}, w(I(H) ? "正在读取…" : "继续加载后续日志"), 9, Tr)) : m("", !0)
					], 512), [[ne, I(A) === "logs"]]),
					N(C("section", Er, [
						qe.value?.available ? (r(), L("article", Dr, [
							t[22] ||= C("h3", null, "Roxy 刷新调试", -1),
							C("p", null, w(qe.value.state === "recording" ? "正在抓包" : "诊断已保存") + " · 请求 " + w(I(ve)(qe.value.summary).request_count || 0) + " 条", 1),
							I(_)?.result_summary?.debug_browser_kept === !0 ? (r(), L("p", Or, "失败窗口已保留，可在 Roxy 中查看。")) : m("", !0),
							C("div", kr, [
								I(Se)(qe.value.har_url) ? (r(), L("a", {
									key: 0,
									href: I(Se)(qe.value.har_url),
									download: ""
								}, "下载 HAR", 8, Ar)) : m("", !0),
								I(Se)(qe.value.page_state_url) ? (r(), L("a", {
									key: 1,
									href: I(Se)(qe.value.page_state_url),
									download: ""
								}, "下载页面现场", 8, jr)) : m("", !0),
								I(Se)(qe.value.screenshot_url) ? (r(), L("a", {
									key: 2,
									href: I(Se)(qe.value.screenshot_url),
									target: "_blank",
									rel: "noopener"
								}, "查看失败截图", 8, Mr)) : m("", !0)
							])
						])) : m("", !0),
						(r(!0), L(v, null, a(Ke.value, (e, t) => (r(), L("article", {
							key: I(q)(e.id) || t,
							class: "tc-artifact"
						}, [
							C("h3", null, w(e.resource_type || "运行资源"), 1),
							C("p", null, w(e.provider || e.state || "—"), 1),
							C("small", null, w(I(z)(e.acquired_at || e.created_at)), 1)
						]))), 128)),
						!qe.value?.available && !Ke.value.length ? (r(), L("div", Nr, "当前 Run 没有诊断资源或产物")) : m("", !0),
						Z.value?.result_summary ? (r(), L("details", Pr, [t[23] ||= C("summary", null, "执行结果字段", -1), C("pre", null, w(JSON.stringify(Z.value.result_summary, null, 2)), 1)])) : m("", !0)
					], 512), [[ne, I(A) === "artifacts"]])
				], 512),
				C("footer", Fr, [C("small", null, "时间按浏览器时区显示 · " + w(I(Te)), 1), ye.value && I(A) !== "artifacts" ? (r(), L("button", {
					key: 0,
					type: "button",
					onClick: ft
				}, "有 " + w(ye.value) + " 条新记录，回到底部", 1)) : I(ie) || I(V) || I(H) ? (r(), L("small", Ir, "正在同步记录…")) : m("", !0)])
			], 64)) : m("", !0)
		], 544)]));
	}
});
// node_modules/reka-ui/dist/shared/useGraceArea.js
function Rr(e, t) {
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
		}, o = Br(a, zr(a, i.getBoundingClientRect()), 1), s = Vr(t.getBoundingClientRect()), c = Ur([...o, ...s]);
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
				}, c = e.value?.contains(o) || t.value?.contains(o), l = !Hr(s, r.value), u = !!o.closest("[data-grace-area-trigger]");
				c ? a() : (l || u) && (a(), i.trigger());
			}, s = e.value?.ownerDocument;
			s?.addEventListener("pointermove", o), n(() => s?.removeEventListener("pointermove", o));
		}
	}), {
		isPointerInTransit: n,
		onPointerExit: i.on
	};
}
function zr(e, t) {
	let n = Math.abs(t.top - e.y), r = Math.abs(t.bottom - e.y), i = Math.abs(t.right - e.x), a = Math.abs(t.left - e.x);
	switch (Math.min(n, r, i, a)) {
		case a: return "left";
		case i: return "right";
		case n: return "top";
		case r: return "bottom";
		default: throw Error("unreachable");
	}
}
function Br(e, t, n = 5) {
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
function Vr(e) {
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
function Hr(e, t) {
	let { x: n, y: r } = e, i = !1;
	for (let e = 0, a = t.length - 1; e < t.length; a = e++) {
		let o = t[e].x, s = t[e].y, c = t[a].x, l = t[a].y;
		s > r != l > r && n < (c - o) * (r - s) / (l - s) + o && (i = !i);
	}
	return i;
}
function Ur(e) {
	let t = e.slice();
	return t.sort((e, t) => e.x < t.x ? -1 : e.x > t.x ? 1 : e.y < t.y ? -1 : +(e.y > t.y)), Wr(t);
}
function Wr(e) {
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
var [Gr, Kr] = /*#__PURE__*/ Ye("HoverCardRoot"), qr = /* @__PURE__ */ n({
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
		return Kr({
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
function Jr(e) {
	return (t) => t.pointerType === "touch" ? void 0 : e();
}
function Yr(e) {
	let t = [], n = document.createTreeWalker(e, NodeFilter.SHOW_ELEMENT, { acceptNode: (e) => e.tabIndex >= 0 ? NodeFilter.FILTER_ACCEPT : NodeFilter.FILTER_SKIP });
	for (; n.nextNode();) t.push(n.currentNode);
	return t;
}
// node_modules/reka-ui/dist/HoverCard/HoverCardContentImpl.js
var Xr = /* @__PURE__ */ n({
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
		let a = e, u = n, d = Qe(a), { forwardRef: f, currentElement: m } = st(), h = Gr(), { isPointerInTransit: g, onPointerExit: _ } = Rr(h.triggerElement, m);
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
			m.value && (document.addEventListener("pointerup", b), Yr(m.value).forEach((e) => e.setAttribute("tabindex", "-1"))), lt(window, "scroll", (e) => {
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
}), Zr = /* @__PURE__ */ n({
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
		let n = nt(e, t), { forwardRef: a } = st(), o = Gr();
		return (t, s) => (r(), S(I(at), { present: e.forceMount || I(o).open.value }, {
			default: i(() => [l(Xr, D(I(n), {
				ref: I(a),
				onPointerenter: s[0] ||= (e) => I(Jr)(I(o).onOpen)(e)
			}), {
				default: i(() => [c(t.$slots, "default")]),
				_: 3
			}, 16)]),
			_: 3
		}, 8, ["present"]));
	}
}), Qr = /* @__PURE__ */ n({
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
}), $r = /* @__PURE__ */ n({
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
		let { forwardRef: t, currentElement: n } = st(), a = Gr();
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
				onPointerenter: u[0] ||= (e) => I(Jr)(I(a).onOpen)(e),
				onPointerleave: u[1] ||= (e) => I(Jr)(o)(e),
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
}), ei = [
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
function ti(e, t) {
	let n = B("task_type", e);
	return n === e && t ? t : n;
}
function ni(e, t = [], n = "") {
	let r = new Map(e.map((e) => [e.value, e])), i = /* @__PURE__ */ new Set([
		...Object.keys(de.task_type),
		...Object.keys(ae),
		...r.keys(),
		...t
	]);
	i.delete("");
	let a = n.trim().toLowerCase(), o = new Set(ei.flatMap((e) => e.types)), s = {
		key: "other",
		label: "其他类型",
		types: [...i].filter((e) => !o.has(e))
	};
	return [...ei, s].map(({ key: e, label: t, types: n }) => ({
		key: e,
		label: t,
		options: n.filter((e) => i.has(e)).map((e) => {
			let t = r.get(e);
			return {
				value: e,
				label: ti(e, t?.label),
				count: t?.count
			};
		}).filter((e) => `${t} ${e.label} ${e.value}`.toLowerCase().includes(a))
	})).filter((e) => e.options.length);
}
// src/features/tasks/filterDefinitions.ts
var ri = [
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
function ii(e, t) {
	return e.fields.some((e) => !!t[e]);
}
function ai(e, t, n) {
	if (e.kind === "date-range") {
		let e = t.created_from, n = t.created_to;
		return e && n ? `创建日期 ${e} 至 ${n}` : e ? `创建日期自 ${e}` : n ? `创建日期截至 ${n}` : "";
	}
	let r = t[e.fields[0]];
	if (!r || e.kind !== "select") return r;
	let i = e.group || "", a = n[i] || [];
	return e.key === "type" ? oi(r).map((e) => ti(e, a.find((t) => t.value === e)?.label)).join("、") : a.find((e) => e.value === r)?.label || r.split(",").map((e) => {
		let t = e.trim();
		return a.find((e) => e.value === t)?.label || B(i, t);
	}).join("、");
}
function oi(e) {
	return [...new Set(e.split(",").map((e) => e.trim()).filter(Boolean))];
}
function si(e, t) {
	let n = { ...t };
	for (let t of e.fields) n[t] = "";
	return n;
}
// src/features/tasks/TaskTypeFilter.vue?vue&type=script&setup=true&lang.ts
var ci = {
	key: 0,
	class: "tc-type-categories",
	role: "group",
	"aria-label": "任务分类"
}, li = ["aria-pressed", "onClick"], ui = ["aria-label"], di = { class: "tc-type-results" }, fi = {
	key: 0,
	role: "status"
}, pi = ["aria-label"], mi = { class: "tc-type-heading" }, hi = ["onClick"], gi = { class: "tc-type-options" }, _i = ["title"], vi = ["value"], yi = { class: "tc-filter-option-label" }, bi = {
	key: 0,
	class: "tc-filter-option-count"
}, xi = { class: "tc-filter-footer" }, Si = { role: "status" }, Ci = ["disabled"], wi = /*#__PURE__*/ F(/* @__PURE__ */ n({
	__name: "TaskTypeFilter",
	props: {
		value: {},
		facets: {}
	},
	emits: ["apply"],
	setup(e, { emit: t }) {
		let n = e, i = t, o = k(() => oi(n.value)), s = M([]), c = M(""), l = k(() => !c.value.trim()), u = k(() => ni(n.facets, [...o.value, ...s.value], c.value)), f = M(""), p = k(() => u.value.find((e) => e.key === f.value) || u.value[0]), h = k(() => l.value && p.value ? [p.value] : u.value);
		d(o, (e) => {
			s.value = [...e], f.value = ni(n.facets, e).find((t) => t.options.some((t) => t.value === e[0]))?.key || "";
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
			C("div", { class: x(["tc-type-body", { "is-searching": !l.value }]) }, [l.value ? (r(), L("div", ci, [(r(!0), L(v, null, a(u.value, (e) => (r(), L("button", {
				key: e.key,
				type: "button",
				"aria-pressed": e.key === p.value?.key,
				onClick: (t) => f.value = e.key
			}, [R(w(e.label) + " ", 1), g(e.options) ? (r(), L("span", {
				key: 0,
				"aria-label": `已选 ${g(e.options)} 项`
			}, w(g(e.options)), 9, ui)) : m("", !0)], 8, li))), 128))])) : m("", !0), C("div", di, [h.value.length ? m("", !0) : (r(), L("p", fi, "没有匹配的任务类型")), (r(!0), L(v, null, a(h.value, (e) => (r(), L("section", {
				key: e.key,
				"aria-label": e.label
			}, [C("div", mi, [C("h3", null, w(e.label), 1), l.value ? (r(), L("button", {
				key: 0,
				class: "ui-link",
				type: "button",
				onClick: (t) => _(e.options)
			}, w(g(e.options) === e.options.length ? "取消全选本组" : "全选本组"), 9, hi)) : m("", !0)]), C("div", gi, [(r(!0), L(v, null, a(e.options, (e) => (r(), L("label", {
				key: e.value,
				class: "tc-filter-option",
				title: e.value
			}, [
				N(C("input", {
					"onUpdate:modelValue": t[1] ||= (e) => s.value = e,
					type: "checkbox",
					value: e.value
				}, null, 8, vi), [[T, s.value]]),
				C("span", yi, w(e.label), 1),
				e.count == null ? m("", !0) : (r(), L("span", bi, w(e.count), 1))
			], 8, _i))), 128))])], 8, pi))), 128))])], 2),
			C("div", xi, [
				C("span", Si, w(s.value.length ? `已选 ${s.value.length} 种类型` : "全部类型"), 1),
				C("button", {
					type: "button",
					disabled: !s.value.length,
					onClick: t[2] ||= (e) => s.value = []
				}, "清空选择", 8, Ci),
				t[4] ||= C("button", { type: "submit" }, "应用筛选", -1)
			])
		], 32));
	}
}), [["__scopeId", "data-v-760fb92d"]]), Ti = {
	key: 0,
	class: "tc-filter-field"
}, Ei = ["for"], Di = [
	"id",
	"value",
	"inputmode",
	"placeholder"
], Oi = ["aria-label"], ki = ["aria-label"], Ai = {
	key: 1,
	class: "tc-filter-hint"
}, ji = {
	key: 2,
	class: "tc-filter-date-range"
}, Mi = { class: "tc-filter-field" }, Ni = ["for"], Pi = ["id", "value"], Fi = { class: "tc-filter-field" }, Ii = ["for"], Li = ["id", "value"], Ri = { class: "tc-filter-footer" }, zi = ["disabled"], Bi = /* @__PURE__ */ n({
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
				...Object.keys(de[e] || {}),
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
				text: e === "status" && p[t] || r.get(t)?.label || (t.includes(",") ? ai(n.column, {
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
			i("update:modelValue", si(n.column, n.modelValue)), i("done");
		}
		return (t, n) => e.column.key === "type" ? (r(), S(wi, {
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
		}, [e.column.kind === "search" ? (r(), L("div", Ti, [C("label", { for: `${I(o)}-search` }, w(e.column.key === "task_id" ? "任务 ID" : e.column.label), 9, Ei), C("input", {
			id: `${I(o)}-search`,
			value: l.value,
			type: "search",
			inputmode: e.column.key === "task_id" ? "numeric" : void 0,
			placeholder: e.column.placeholder,
			onInput: n[1] ||= (e) => _(c.value, e.target.value)
		}, null, 40, Di)])) : e.column.kind === "select" ? (r(), L(v, { key: 1 }, [h.value.length > 8 ? N((r(), L("input", {
			key: 0,
			"onUpdate:modelValue": n[2] ||= (e) => s.value = e,
			type: "search",
			class: "list-filter-search",
			"aria-label": `搜索${e.column.label}选项`,
			placeholder: "筛选选项...",
			autocomplete: "off"
		}, null, 8, Oi)), [[ee, s.value]]) : m("", !0), C("div", {
			class: "tc-filter-options",
			role: "radiogroup",
			"aria-label": e.column.label
		}, [
			s.value.trim() ? m("", !0) : (r(), S(Z, {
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
			(r(!0), L(v, null, a(g.value, (e) => (r(), S(Z, {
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
			g.value.length ? m("", !0) : (r(), L("p", Ai, "没有匹配的选项"))
		], 8, ki)], 64)) : (r(), L("div", ji, [
			n[10] ||= C("p", { class: "tc-filter-hint" }, "按创建日期筛选任务。", -1),
			C("div", Mi, [C("label", { for: `${I(o)}-from` }, "创建日期起", 8, Ni), C("input", {
				id: `${I(o)}-from`,
				value: e.modelValue.created_from,
				type: "date",
				onInput: n[7] ||= (e) => _("created_from", e.target.value)
			}, null, 40, Pi)]),
			C("div", Fi, [C("label", { for: `${I(o)}-to` }, "创建日期止", 8, Ii), C("input", {
				id: `${I(o)}-to`,
				value: e.modelValue.created_to,
				type: "date",
				onInput: n[8] ||= (e) => _("created_to", e.target.value)
			}, null, 40, Li)])
		])), C("div", Ri, [C("button", {
			type: "button",
			class: "ui-link",
			disabled: !I(ii)(e.column, e.modelValue),
			onClick: y
		}, "清除此列", 8, zi), n[11] ||= C("button", {
			type: "submit",
			class: "ui-button"
		}, "完成", -1)])], 32));
	}
}), Vi = { class: "tc-mobile-filters" }, Hi = { class: "tc-filter-column-picker" }, Ui = ["value"], Wi = /* @__PURE__ */ n({
	__name: "TaskFilters",
	props: {
		modelValue: {},
		facets: {},
		open: { type: Boolean }
	},
	emits: ["update:modelValue", "update:open"],
	setup(e, { emit: t }) {
		let n = e, o = t, s = M(ri[0].key), c = k(() => ri.find((e) => e.key === s.value)), u = k(() => ri.filter((e) => ii(e, n.modelValue)).length);
		return (t, n) => (r(), L("div", Vi, [l(Ve, {
			label: "任务条件",
			wide: s.value === "type",
			"trigger-label": u.value ? `筛选（${u.value}）` : "筛选",
			active: u.value > 0,
			open: e.open,
			"onUpdate:open": n[3] ||= (e) => o("update:open", e)
		}, {
			default: i(() => [C("label", Hi, [n[4] ||= R("筛选列", -1), N(C("select", { "onUpdate:modelValue": n[0] ||= (e) => s.value = e }, [(r(!0), L(v, null, a(I(ri), (t) => (r(), L("option", {
				key: t.key,
				value: t.key
			}, w(t.label) + w(I(ii)(t, e.modelValue) ? " · 已筛选" : ""), 9, Ui))), 128))], 512), [[h, s.value]])]), (r(), S(Bi, {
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
}), Gi = /* @__PURE__ */ n({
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
		return (t, a) => (r(), S(Ve, {
			label: e.column.label,
			wide: e.column.key === "type",
			active: I(ii)(e.column, e.modelValue),
			summary: I(ai)(e.column, e.modelValue, e.facets),
			open: e.open,
			"onUpdate:open": a[2] ||= (e) => n("update:open", e)
		}, {
			default: i(() => [l(Bi, {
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
}), Ki = /* @__PURE__ */ new Set([
	"failed",
	"attention_required",
	"request_unknown",
	"manual_reconcile",
	"password_confirmation_pending"
]), qi = /* @__PURE__ */ new Set([
	"running",
	"waiting",
	"stopping",
	"cancelling",
	"settling"
]), Ji = /* @__PURE__ */ new Set([
	"cancelled",
	"stopped",
	"interrupted"
]), Yi = {
	email_verification_pending: "待验证或补全",
	credential_pending_confirmation: "凭证待核验"
};
function Xi(e, t, n) {
	let r = `${e === "status" ? "执行状态" : "目标状态"}：${B(e, t)}${t ? `（${t}）` : ""}`;
	return n && n !== t ? `${r} · 原始状态：${n}` : r;
}
function Zi(e) {
	return e.next_actions?.some((e) => e.action === "await_child") ? "等待子任务" : "等待中";
}
function Qi(e) {
	let t = String(e.status || ""), n = String(e.target_status || ""), r = {
		label: B("status", t),
		tone: Pe(t),
		title: Xi("status", t, e.internal_status)
	}, i = St(e);
	e.debug_pause ? (r.label = "已暂停", r.tone = "warning", r.secondary = "等待结束调试", r.title = `调试暂停 · ${r.title}`) : i ? (r.label = i.active || t === "waiting" ? "进行中" : "排队中", r.tone = "warning", r.secondary = i.label) : ["queued", "pending"].includes(t) ? (r.label = "排队中", r.tone = "warning", r.secondary = be(e) || void 0) : qi.has(t) ? (r.label = "进行中", t === "waiting" && (r.secondary = be(e) || Zi(e)), ["stopping", "cancelling"].includes(t) && (r.secondary = "停止中"), t === "settling" && (r.secondary = "收尾中")) : t === "success" ? r.label = "已完成" : t === "partial_success" ? r.label = "部分完成" : Ki.has(t) ? (r.label = "失败", r.tone = "danger") : Ji.has(t) && (r.label = "已停止");
	let a = !e.debug_pause && (Ki.has(n) && Ki.has(t) || n === "completed" && t === "success" || n === "in_progress" && qi.has(t) || n === "pending" && [
		"queued",
		"pending",
		"waiting"
	].includes(t) || n === "cancelled" && ["cancelled", "stopped"].includes(t));
	return {
		execution: r,
		target: !n || a ? null : {
			label: Yi[n] || B("target_status", n),
			tone: Pe(n),
			title: Xi("target_status", n, e.internal_target_status)
		}
	};
}
// src/features/tasks/resultSummary.ts
var Q = (e, t = "neutral", n) => ({
	label: e,
	...n ? { secondary: n } : {},
	tone: t
}), $i = (e) => Array.isArray(e) ? e.map(G) : [], $ = (e) => String(e || "").toLowerCase(), ea = /* @__PURE__ */ new Set([
	"unknown",
	"request_unknown",
	"attention_required",
	"manual_reconcile",
	"unconfirmed",
	"password_confirmation_pending",
	"credential_pending_confirmation"
]), ta = /* @__PURE__ */ new Set([
	"failed",
	"error",
	"deactivated"
]);
function na(e) {
	return e.response === "not_received" || ["confirmed_failure", "unconfirmed"].includes(e.business_result) || e.local_result === "save_failed";
}
function ra(e) {
	return $i(e.account_promotions).some((e) => e.plan && e.kind) || [
		"plus_promo_kind",
		"plus_promo_eligible",
		"plus_trial_eligible",
		"plus_discount_eligible",
		"plus_promo_discount_percentage",
		"plus_trial_discount_percentage"
	].some((t) => e[t] != null);
}
function ia(e) {
	let t = G(e.result_summary), n = e.diagnostic_state === "ready" ? e.diagnostic : null;
	return e.status === "success" && !e.error_message && !e.error_code && !e.error_info && !ea.has($(e.internal_status)) && !ea.has($(t.status)) && !ta.has($(t.status)) && ![
		"not_created",
		"email_verification_pending",
		"credential_pending_confirmation",
		"in_progress",
		"deactivated",
		"account_deactivated"
	].includes($(e.target_status)) && (!n || !n.primary && !n.issues.length && !n.actions.some(na));
}
function aa(e) {
	let t = G(e.result_summary), n = {
		...e,
		error_message: void 0,
		error_info: void 0,
		error_code: void 0
	};
	if (e.task_type === "plan_check") {
		let r = Array.isArray(t.plan_check_countries) && !t.plan_check_countries.length, i = r ? [] : $i(t.plan_check_country_results).filter((e) => e.country), a = i.filter((e) => ra(G(e.result))), o = typeof (t.current_plan_type || t.plan_type) == "string" ? String(t.current_plan_type || t.plan_type) : "", s = ra(t) || a.length ? [V({
			...n,
			result_summary: {
				...t,
				current_plan_type: o,
				plan_check_country_results: a
			}
		})] : [
			o ? `套餐 ${o}` : "",
			...$i(t.country_failures).map((e) => e.country && e.summary ? `${e.country}：${e.summary}` : ""),
			!r && Array.isArray(t.failed_countries) && t.failed_countries.length ? `失败国家：${t.failed_countries.map((e) => typeof e == "string" ? e : String(G(e).country || "")).filter(Boolean).join("、")}` : ""
		].filter(Boolean);
		if (i.length !== a.length && (ra(t) || a.length)) {
			let e = ua(n, "查询失败");
			s[0] = [[
				o ? `套餐 ${o}` : "",
				e.label,
				e.secondary
			].filter(Boolean).join(" · "), ...s[0].split("\n").slice(1)].join("\n");
		}
		for (let t of i.filter((e) => !ra(G(e.result)))) {
			let n = G(t.result), r = Object.keys(n).length > 0 && !!t.last_success_at, i = t.status !== "success" && r || ["queued", "running"].includes(String(e.status)), a = [`${String(t.country).toUpperCase()}${i ? "（历史）" : ""}`], o = n.current_plan_type || n.plan_type;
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
		let r = n.flatMap(([e, n, r]) => typeof t[e] == "number" && Number.isSafeInteger(t[e]) && Number(t[e]) >= 0 ? [`${n} ${t[e]}${r}`] : []), i = Array.isArray(t.reasons) ? $i(t.reasons) : Object.entries(G(t.reasons)).map(([e, t]) => ({
			code: e,
			count: t
		}));
		for (let { code: e, count: t } of i) {
			if (typeof e != "string" || !/^[a-z0-9_.-]{1,100}$/i.test(e) || typeof t != "number" || !Number.isSafeInteger(t) || t <= 0) continue;
			let n = Be({ cause_code: e });
			r.push(`${n === Be() ? e : n} ${t}`);
		}
		return r;
	}
	return e.task_type === "email_change" && t.email_change_confirmed === !0 && typeof G(t.post_change_live_check).accepted == "boolean" || e.task_type === "codex_retry" && t.ok === !0 && [
		"success",
		"failed",
		"cancelled"
	].includes($(G(t.sub2api_sync).status)) || e.task_type === "codex_token_refresh" && t.ok === !0 && t.sub2_sync === "failed" ? [V(n)] : e.task_type === "sub2api_manual_upload" && t.uploaded === !0 && (e.status !== "success" || t.ok === !1) ? ["上传已完成，回写待确认"] : [];
}
function oa(e) {
	let t = aa(e), n = e.diagnostic;
	e.diagnostic_state === "ready" && n && (n.primary || n.issues.length || n.actions.some(na) || !ia(e)) && t.push(...[n.primary, ...n.issues].flatMap((e) => e ? [re(e.reason_code)] : []), ...ue(n));
	let r = e.error_info;
	return (r?.summary || r?.cause_summary || e.error_message) && t.push(U(r, e.error_message)), t.push(...[
		e.error_message,
		e.error_code,
		r?.display_code,
		r?.cause_display_code,
		r?.code,
		r?.cause_code
	].filter((e) => typeof e == "string" && !!e)), e.diagnostic_state === "stale" && (t.length || !ia(e)) && t.push("诊断已过期，来源已变化，待重新核对"), [...new Set(t.filter(Boolean))];
}
function sa(e) {
	let t = e.error_info;
	if (!t) return !1;
	for (let e of ["cause_code", "code"]) {
		let n = $(t[e]).trim();
		if (n) {
			if (ea.has(n) || ["unknown.unclassified", "task.pending"].includes(n) || /(?:_receipt_missing|_failure_diagnostics_missing|_evidence_missing|_unconfirmed|_request_unknown|\.confirmation|\.safety)$/.test(n)) return !1;
			if (Be({ [e]: n }) !== Be()) return !0;
		}
	}
	return !1;
}
var ca = {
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
}, la = {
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
function ua(e, t) {
	let n = G(e.result_summary), r = $(e.status), i = Array.isArray(n.plan_check_countries) && n.plan_check_countries.length === 0, a = i ? [] : $i(n.plan_check_country_results).filter((e) => e.country), o = a.length ? a.filter((e) => e.status === "success").length : Number(n.country_success_count || 0), s = a.length ? a.filter((e) => ["failed", "cancelled"].includes($(e.status))).length : !i && Array.isArray(n.failed_countries) ? n.failed_countries.length : 0, c = a.length || (i ? 0 : Number(n.country_total_count || 0)), l = a.length ? a.flatMap((e) => {
		let t = e.status === "success", n = G(e.result);
		return !t && !e.last_success_at ? [] : $i(n.account_promotions).map((e) => ({
			...e,
			stale: !t || e.stale === !0
		}));
	}) : $i(n.account_promotions), u = l.some((e) => e.stale === !0) || a.some((e) => e.status !== "success" && e.last_success_at && Object.keys(G(e.result)).length > 0);
	if (s > 0 && o > 0 || !i && n.plan_check_partial === !0) return Q("部分失败", "warning", u ? "含历史数据" : void 0);
	if (c > 0 && s >= c) return u ? Q("查询失败", "danger", "含历史数据") : Q(t, "danger");
	if (sa(e)) return Q(t, "danger");
	if (ea.has(r) || ea.has($(e.internal_status)) || ea.has($(n.status))) return Q("查询待确认", "warning", u ? "含历史数据" : void 0);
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
function da(e, t) {
	let n = xe(e);
	if (n) return n;
	let r = G(e.result_summary), i = $(e.status), a = e.task_type, o = t && [...t].length <= 10 ? t : "执行异常";
	if (e.debug_pause) return Q("调试已暂停", "warning");
	let s = St(e);
	if (s) return Q(s.label, "warning");
	if (["queued", "pending"].includes(i)) {
		let t = e.admission_wait_reasons?.[0]?.code || e.admission_wait_reason || "";
		return Q(ca[String(t)] || "等待执行", "warning");
	}
	if (i === "waiting") {
		let t = e.admission_wait_reasons?.[0]?.code || e.admission_wait_reason || "";
		return Q(ca[String(t)] || Zi(e), "warning");
	}
	if (i === "running") return Q("执行中", "active");
	if (["stopping", "cancelling"].includes(i)) return Q("正在停止", "warning");
	if (i === "settling") return Q("正在收尾", "active");
	if (a === "email_change" && r.email_change_confirmed === !0) return Q("邮箱已换绑", "success", G(r.post_change_live_check).accepted ? "刷新已排队" : "刷新待处理");
	if (a === "codex_retry" && r.ok === !0) {
		let e = $(G(r.sub2api_sync).status);
		return e === "failed" ? Q("授权成功", "warning", "同步失败") : e === "cancelled" ? Q("授权成功", "warning", "同步已停止") : e === "success" ? Q("授权成功", "success", "同步已完成") : Q("授权成功", "success", r.credential_confirmed === !0 ? "凭证已确认" : void 0);
	}
	if (a === "codex_token_refresh" && r.ok === !0) return Q("令牌已刷新", r.sub2_sync === "failed" ? "warning" : "success", r.sub2_sync === "failed" ? "同步失败" : void 0);
	if (a === "sub2api_manual_upload" && r.uploaded === !0 && (i !== "success" || r.ok === !1)) return Q("上传已完成", "warning", "回写待确认");
	if (a === "sub2api_sync" && r.superseded === !0) return Q("新凭证已接续");
	if (a === "plan_check") return ua(e, o);
	if (i === "cancelled") return Q("已取消");
	if (["stopped", "interrupted"].includes(i)) return Q("执行已中断", "warning");
	if (sa(e)) return Q(o, "danger");
	if (ea.has(i) || ea.has($(e.internal_status)) || ea.has($(r.status))) return Q("结果待确认", "warning");
	if (["deactivated", "account_deactivated"].includes($(e.target_status)) || i === "deactivated") return Q("账号已停用", "danger");
	let c = a === "sub2api_scan" || a === "c2a_scan";
	if (e.error_message || e.error_info || ta.has(i) || !c && r.ok === !1) return Q(o, "danger");
	if (i === "partial_success") return Q("部分完成", "warning");
	if (c) return i === "success" ? Q(a === "c2a_scan" && r.continuation_only === !0 ? "接续检查完成" : la[a], "success") : Q("扫描未完成", "warning");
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
	return a === "live_check" && r.ok === !0 ? Q("账号正常", "success") : a === "token_refresh" && r.ok === !0 ? Q("令牌已刷新", "success") : i === "success" || r.ok === !0 ? Q(la[a] || "任务已完成", "success") : Q("结果未记录");
}
function fa(e, t = "执行异常") {
	let n = ia(e), r = da(e.diagnostic_state === "stale" && n ? {
		...e,
		diagnostic_state: "legacy",
		diagnostic: null
	} : e, t);
	return n && r.tone === "success" && !aa(e).length ? Q("成功", "success") : r;
}
// src/features/tasks/TaskResultCell.vue?vue&type=script&setup=true&lang.ts
var pa = ["aria-describedby"], ma = /*#__PURE__*/ F(/* @__PURE__ */ n({
	__name: "TaskResultCell",
	props: { task: {} },
	setup(e) {
		let t = e, n = f(), o = k(() => fa(t.task, Be(t.task.error_info))), s = k(() => oa(t.task));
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
		return (e, t) => s.value.length ? (r(), S(I(qr), {
			key: 0,
			"open-delay": 150,
			"close-delay": 150,
			"enable-touch": ""
		}, {
			default: i(({ open: e }) => [l(I($r), { "as-child": "" }, {
				default: i(() => [C("button", {
					type: "button",
					class: "tc-result-trigger",
					"aria-describedby": e ? I(n) : void 0,
					onKeydown: c
				}, [l(X, {
					text: o.value.label,
					secondary: o.value.secondary,
					tone: o.value.tone,
					title: ""
				}, null, 8, [
					"text",
					"secondary",
					"tone"
				])], 40, pa)]),
				_: 2
			}, 1024), l(I(Qr), null, {
				default: i(() => [l(I(Zr), {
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
		})) : (r(), S(X, {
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
}), [["__scopeId", "data-v-88cbc233"]]), ha = ["aria-busy"], ga = ["title"], _a = [
	"checked",
	"indeterminate",
	"disabled"
], va = {
	"data-label": "选择",
	class: "ui-col-check"
}, ya = [
	"checked",
	"aria-label",
	"onChange"
], ba = { "data-label": "ID" }, xa = ["onClick"], Sa = { "data-label": "类型" }, Ca = { "data-label": "目标" }, wa = { key: 0 }, Ta = {
	key: 1,
	class: "tc-muted-placeholder"
}, Ea = {
	key: 1,
	class: "tc-muted-placeholder",
	"aria-label": "无目标"
}, Da = { "data-label": "执行状态" }, Oa = ["title"], ka = ["title"], Aa = { "data-label": "目标状态" }, ja = ["title"], Ma = {
	key: 1,
	class: "tc-cell-line tc-muted-placeholder",
	"aria-label": "无额外目标状态"
}, Na = { "data-label": "批次 / 触发" }, Pa = ["onClick"], Fa = { "data-label": "运行次数" }, Ia = { "data-label": "当前步骤" }, La = {
	"data-label": "创建 / 完成",
	class: "ui-time"
}, Ra = { "data-label": "结果 / 错误" }, za = { "data-label": "操作" }, Ba = { class: "ui-row-actions tc-row-actions" }, Va = ["onClick"], Ha = ["disabled", "onClick"], Ua = ["disabled", "onClick"], Wa = ["disabled", "onClick"], Ga = /* @__PURE__ */ n({
	__name: "TaskTable",
	props: {
		items: {},
		selected: {},
		loading: { type: Boolean },
		error: {},
		busy: { type: Boolean },
		filters: { default: Ie },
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
			...Qi(e)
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
			return e.account_id ? `账号 #${e.account_id}` : e.attempt_id ? `注册尝试 #${e.attempt_id}` : e.source_system === "team_management" && e.team_id ? `Team #${e.team_id}` : "";
		}
		function T(e) {
			return String(e.email_snapshot || e.email || "").trim();
		}
		function E(e) {
			return St(e)?.label || H(e) || e.current_stage_label || B("stage", e.current_stage);
		}
		function D(e) {
			let t = St(e)?.label;
			return [
				t || e.current_stage_label || B("stage", e.current_stage),
				t ? "" : H(e),
				oe(e.duration_ms)
			].filter(Boolean).join(" · ");
		}
		function O(e) {
			return String(e.bulk_batch_id || G(e.bulk_context).batch_id || "");
		}
		function j(e) {
			return String(e.bulk_round_id || G(e.bulk_context).round_id || "");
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
			}, null, 40, _a)) : (r(), L(v, { key: 1 }, [i < f.length - 1 && I(ri)[i - 1] ? (r(), S(Gi, {
				key: 0,
				column: I(ri)[i - 1],
				"model-value": e.filters,
				facets: e.facets,
				open: e.openFilter === I(ri)[i - 1].key,
				"onUpdate:modelValue": n[2] ||= (e) => s("update:filters", e),
				"onUpdate:open": (e) => s("update:openFilter", e ? I(ri)[i - 1].key : null)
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
			])) : m("", !0)], 64))], 10, ga)), 64))])]),
			C("tbody", null, [(r(!0), L(v, null, a(d.value, ({ task: t, execution: n, target: a }) => (r(), L("tr", {
				key: t.id,
				class: x({ "is-selected": e.selected.has(t.id) })
			}, [
				C("td", va, [C("input", {
					type: "checkbox",
					checked: e.selected.has(t.id),
					"aria-label": `选择任务 #${t.id}`,
					onChange: (e) => s("select", t.id, e.target.checked)
				}, null, 40, ya)]),
				C("td", ba, [C("button", {
					type: "button",
					class: "ui-link tc-task-id",
					onClick: (e) => s("detail", t.id)
				}, "#" + w(t.id), 9, xa)]),
				C("td", Sa, [l(X, { text: I(B)("task_type", t.task_type) }, null, 8, ["text"])]),
				C("td", Ca, [b(t) || T(t) ? (r(), S(X, {
					key: 0,
					text: b(t) || "—",
					secondary: T(t) || void 0
				}, {
					default: i(() => [b(t) ? (r(), L("strong", wa, w(b(t)), 1)) : (r(), L("span", Ta, "—"))]),
					_: 2
				}, 1032, ["text", "secondary"])) : (r(), L("span", Ea, "—"))]),
				C("td", Da, [C("span", {
					class: x(["ui-badge tc-badge", `ui-badge--${n.tone}`]),
					title: n.title
				}, w(n.label), 11, Oa), n.secondary ? (r(), L("span", {
					key: 0,
					class: "tc-subline tc-cell-line",
					title: n.secondary
				}, w(n.secondary), 9, ka)) : m("", !0)]),
				C("td", Aa, [a ? (r(), L("span", {
					key: 0,
					class: x(["ui-badge tc-badge", `ui-badge--${a.tone}`]),
					title: a.title
				}, w(a.label), 11, ja)) : (r(), L("span", Ma, "—"))]),
				C("td", Na, [l(X, {
					text: t.batch_title || t.batch_uuid || (O(t) ? "查看批次" : "单任务"),
					secondary: I(B)("trigger", t.trigger)
				}, {
					default: i(() => [O(t) ? (r(), L("button", {
						key: 0,
						type: "button",
						class: "ui-link",
						onClick: (e) => s("batch", O(t), j(t))
					}, w(t.batch_title || t.batch_uuid || "查看批次"), 9, Pa)) : (r(), L(v, { key: 1 }, [R(w(t.batch_title || t.batch_uuid || "单任务"), 1)], 64))]),
					_: 2
				}, 1032, ["text", "secondary"])]),
				C("td", Fa, [l(X, {
					text: `${t.run_count || 0} 次`,
					secondary: `最近 #${t.last_run_no || "—"}`
				}, null, 8, ["text", "secondary"])]),
				C("td", Ia, [l(X, {
					text: E(t),
					secondary: I(oe)(t.duration_ms),
					title: D(t),
					tone: I(H)(t) ? "danger" : "neutral"
				}, null, 8, [
					"text",
					"secondary",
					"title",
					"tone"
				])]),
				C("td", La, [l(X, {
					text: I(z)(t.created_at),
					secondary: I(z)(t.completed_at)
				}, null, 8, ["text", "secondary"])]),
				C("td", Ra, [l(ma, { task: t }, null, 8, ["task"])]),
				C("td", za, [C("div", Ba, [
					C("button", {
						type: "button",
						class: "ui-link",
						onClick: (e) => s("detail", t.id)
					}, "详情", 8, Va),
					I(ce)(t) ? (r(), L("button", {
						key: 0,
						type: "button",
						class: "ui-link",
						disabled: e.busy,
						onClick: (e) => s("action", t, "retry")
					}, "重跑", 8, Ha)) : m("", !0),
					I(le)(t) ? (r(), L("button", {
						key: 1,
						type: "button",
						class: "ui-link ui-link--danger",
						disabled: e.busy,
						onClick: (e) => s("action", t, "terminate")
					}, w(t.status === "queued" ? "取消" : "终止"), 9, Ua)) : m("", !0),
					I(se)(t) ? m("", !0) : (r(), L("button", {
						key: 2,
						type: "button",
						class: "ui-link ui-link--danger",
						disabled: e.busy,
						onClick: (e) => s("action", t, "delete")
					}, "删除", 8, Wa))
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
		], 4)], 8, ha)], 64));
	}
});
// src/api/taskListRead.ts
function Ka(e, t, n, r) {
	return e.list({
		...t.filters,
		page: t.page,
		page_size: t.pageSize,
		include_facets: +!!n,
		include_batches: 0
	}, r);
}
// src/features/tasks/useTaskList.ts
function qa() {
	let n = y(Ie()), r = M(1), i = M(20), a = M(0), o = M([]), s = M({}), c = M(/* @__PURE__ */ new Set()), l = M(!1), u = M(""), f = M(!1), p = M(n.target || ""), m, h, g = k(() => Math.max(1, Math.ceil(a.value / i.value))), _ = k(() => ri.filter((e) => ii(e, n))), v = k(() => !!n.team_id), b = k(() => {
		let e = _.value.map((e) => {
			let t = `${e.label}：${ai(e, n, s.value)}`, r = e.key === "type" ? oi(n.type).length : 0;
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
			let e = await Ka(Fe, t, d, S.signal);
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
			...Ie(),
			...e
		} : e), r.value = 1, c.value = /* @__PURE__ */ new Set();
	}
	function B(e) {
		Object.assign(n, e);
	}
	function ie(e) {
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
	function V(e) {
		p.value = e, clearTimeout(m), m = setTimeout(() => ie(e), 250);
	}
	function H() {
		clearTimeout(m), p.value = "", ie("");
	}
	function U(e) {
		if (e === "team_id") {
			B({
				...n,
				team_id: ""
			});
			return;
		}
		let t = ri.find((t) => t.key === e);
		t && B(si(t, n));
	}
	function ae(e) {
		r.value = e;
	}
	function oe(e) {
		i.value = e;
	}
	function se(e, t) {
		let n = new Set(c.value);
		t ? n.add(e) : n.delete(e), c.value = n;
	}
	function ce(e) {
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
	let le = () => {
		clearTimeout(C), document.hidden ? (++T, clearTimeout(w), S?.abort(), ++x, l.value = !1) : f.value && F(0, !0);
	};
	return document.addEventListener("visibilitychange", le), e(() => {
		++x, ++T, S?.abort(), clearTimeout(C), clearTimeout(w), clearTimeout(m), document.removeEventListener("visibilitychange", le);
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
		removeFilter: U,
		setPage: ae,
		setSize: oe,
		onTargetInput: V,
		commitTarget: ie,
		clearTargetSearch: H,
		toggle: se,
		togglePage: ce
	};
}
// src/features/tasks/useTaskActions.ts
function Ja({ list: e, refresh: t, changed: n, notify: r }) {
	let { items: i, selected: a } = e, o = M(!1), s = M([]), c = k(() => i.value.filter((e) => a.value.has(e.id))), l = k(() => Object.fromEntries([
		"retry",
		"cancel",
		"terminate",
		"delete"
	].map((e) => [e, c.value.filter((t) => W(t, e)).length]))), u = {
		retry: "重跑",
		cancel: "取消排队",
		terminate: "终止运行",
		delete: "删除"
	};
	async function d(e, i) {
		if (!o.value && !(i === "delete" && se(e))) {
			if (i !== "retry") {
				let t = i === "delete" ? `确定删除任务 #${e.id}？\n\n任务会从任务中心隐藏，历史审计记录仍会保留。` : e.status === "queued" ? `确定取消排队中的任务 #${e.id}？` : `确定终止任务 #${e.id}？\n\n任务会立即收口，已发出的远端请求证据会保留。`;
				if (!window.confirm(t)) return;
			}
			o.value = !0, s.value = [];
			try {
				let o = await Fe.action(e.id, i), s = G(o.data || o);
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
		let i = c.value.filter((t) => W(t, e));
		if (!i.length) return;
		let l = e === "retry" ? "原任务记录和运行日志会保留，废号或无重跑来源的任务会跳过。" : e === "cancel" ? "只取消尚未开始的排队任务。" : e === "delete" ? "任务会从任务中心隐藏，历史审计记录仍会保留。" : "运行中的任务会立即收口，已发出的远端请求证据会保留。";
		if (window.confirm(`确定${u[e]}选中的 ${i.length} 个任务吗？\n\n${l}`)) {
			o.value = !0, s.value = [];
			try {
				let o = i.map((e) => e.id), c = e === "terminate" ? await Fe.bulk(e, o, { onAccepted: (e) => {
					r(`终止请求已受理，正在等待结果（命令 ${e.command_id}）`);
				} }) : await Fe.bulk(e, o), l = Array.isArray(c.accepted) ? c.accepted : [];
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
var Ya = {
	class: "tc-root",
	"data-list-outer": "",
	"aria-label": "统一任务中心"
}, Xa = { class: "ui-list tc-workspace" }, Za = {
	class: "ui-list-count tc-count",
	role: "status"
}, Qa = {
	class: "tc-target-search",
	role: "search"
}, $a = ["value", "onKeydown"], eo = {
	key: 0,
	class: "tc-selection",
	role: "status"
}, to = {
	key: 1,
	class: "tc-bulk-actions",
	role: "group",
	"aria-label": "选中任务批量操作"
}, no = ["disabled", "onClick"], ro = ["disabled"], io = ["role"], ao = {
	key: 1,
	class: "tc-skipped-feedback"
}, oo = /* @__PURE__ */ n({
	__name: "TaskCenter",
	props: { notify: { type: Function } },
	emits: ["batch", "changed"],
	setup(e, { expose: n, emit: o }) {
		let s = e, c = o, u = qa(), { filters: f, page: p, size: h, pages: g, total: y, items: b, facets: S, selected: T, loading: E, error: D, visible: k, targetDraft: A, activeFilters: j, hasTeamFilter: ee, filterChips: te } = u, P = M(null), F = M(null), { busy: R, skipped: z, selectedRows: re, counts: B, labels: ie, action: V, bulk: H } = Ja({
			list: u,
			refresh: G,
			changed: () => c("changed"),
			notify: (e) => ft(e, void 0, s.notify)
		}), U = M(null), ae = M(null);
		d(U, (e) => {
			u.setFacetsVisible(e === "mobile" || ri.some((t) => t.key === e && t.kind === "select"));
		});
		function oe() {
			u.clearTargetSearch(), ae.value?.focus();
		}
		function se() {
			f.team_id && window.TeamsPage?.navigate?.({
				view: "detail",
				team_id: f.team_id,
				section: "invitations"
			});
		}
		function ce(e, t, n) {
			P.value?.open(e, t, n);
		}
		async function le(e = {}) {
			e.filters && (e.taskId || P.value?.close?.(), u.applyFilters(e.filters)), e.taskId && (await t(), ce(e.taskId, e.runId, e.stepId));
		}
		function ue(e) {
			e || (U.value = null), u.setVisible(e);
		}
		function W() {
			P.value?.close();
		}
		async function G(e = {}) {
			k.value && await u.refresh(e);
		}
		function K() {
			G(), c("changed");
		}
		return n({
			open: le,
			refresh: G,
			closeDetail: W,
			setVisible: ue
		}), (e, t) => (r(), L(v, null, [N(C("section", Ya, [C("div", Xa, [
			l(dt, { filtered: I(j).length > 0 || I(ee) }, {
				actions: i(() => [
					I(f).team_id ? (r(), L("button", {
						key: 0,
						type: "button",
						class: "ui-button",
						onClick: se
					}, "返回该 Team")) : m("", !0),
					l(Wi, {
						"model-value": I(f),
						facets: I(S),
						open: U.value === "mobile",
						"onUpdate:modelValue": I(u).updateFilters,
						"onUpdate:open": t[2] ||= (e) => U.value = e ? "mobile" : null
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
					}, w(I(E) ? "刷新中…" : "刷新"), 9, ro)
				]),
				default: i(() => [
					C("span", Za, w(I(y).toLocaleString()) + " 个任务", 1),
					C("div", Qa, [C("input", {
						ref_key: "targetInput",
						ref: ae,
						type: "search",
						value: I(A),
						placeholder: "搜索目标邮箱 / 账号...",
						"aria-label": "搜索任务目标",
						autocomplete: "off",
						onInput: t[0] ||= (e) => I(u).onTargetInput(e.target.value),
						onKeydown: [t[1] ||= _(O((e) => I(u).commitTarget(I(A)), ["prevent"]), ["enter"]), _(O(oe, ["prevent"]), ["esc"])]
					}, null, 40, $a), I(A) ? (r(), L("button", {
						key: 0,
						type: "button",
						class: "tc-target-search__clear",
						"aria-label": "清空目标搜索",
						title: "清空目标搜索",
						onClick: oe
					}, "×")) : m("", !0)]),
					I(re).length ? (r(), L("span", eo, "已选 " + w(I(re).length) + " 项", 1)) : m("", !0),
					I(re).length ? (r(), L("div", to, [(r(), L(v, null, a([
						"retry",
						"cancel",
						"terminate",
						"delete"
					], (e) => C("button", {
						key: e,
						type: "button",
						class: x(["ui-button", { "ui-button--danger": e === "delete" || e === "terminate" }]),
						disabled: I(R) || !I(B)[e],
						onClick: (t) => I(H)(e)
					}, w(I(ie)[e]) + w(I(B)[e] ? `（${I(B)[e]}）` : ""), 11, no)), 64))])) : m("", !0),
					l(He, {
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
			}, "重试")], 64)) : m("", !0), I(z).length ? (r(), L("div", ao, [C("details", null, [t[11] ||= C("summary", null, "查看跳过原因", -1), C("ul", null, [(r(!0), L(v, null, a(I(z), (e) => (r(), L("li", { key: e.id }, "#" + w(e.id) + "：" + w(e.message), 1))), 128))])]), C("button", {
				type: "button",
				class: "ui-link tc-feedback-dismiss",
				"aria-label": "关闭跳过原因",
				onClick: t[7] ||= (e) => z.value = []
			}, "关闭")])) : m("", !0)], 10, io)) : m("", !0),
			l(Ga, {
				ref_key: "table",
				ref: F,
				filters: I(f),
				facets: I(S),
				"open-filter": U.value,
				"onUpdate:openFilter": t[8] ||= (e) => U.value = e,
				"onUpdate:filters": I(u).updateFilters,
				items: I(b),
				selected: I(T),
				loading: I(E),
				error: I(D),
				busy: I(R),
				onSelect: I(u).toggle,
				onSelectPage: I(u).togglePage,
				onDetail: ce,
				onAction: I(V),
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
		])], 512), [[ne, I(k)]]), l(Lr, {
			ref_key: "detail",
			ref: P,
			onRefresh: K
		}, null, 512)], 64));
	}
});
// src/main.ts
function so(e, t = {}) {
	return j(oo, t).mount(e);
}
export { so as mountTaskCenter };
