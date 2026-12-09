import { $ as e, A as t, C as n, F as r, G as i, H as a, K as o, L as s, M as c, N as l, Q as u, R as d, S as f, T as p, U as m, V as h, Z as g, _, a as v, at as y, c as b, ct as x, d as S, dt as C, f as ee, ft as w, g as T, h as E, i as D, j as te, k as O, l as k, m as A, n as j, o as M, pt as N, rt as ne, s as re, t as P, tt as F, ut as I, v as L, x as R } from "./_plugin-vue_export-helper-Hz__jxBW.js";
import { n as ie, t as z } from "./tasks-DASuZ-am.js";
import { t as ae } from "./bulkMutations-3wwPI3-H.js";
import { A as B, B as oe, C as se, D as ce, E as le, F as V, H as ue, I as H, L as de, M as U, N as W, O as G, P as fe, R as K, S as q, T as pe, V as me, _ as J, a as he, b as Y, c as ge, d as _e, f as ve, g as ye, h as be, i as xe, j as Se, k as Ce, l as we, m as Te, n as Ee, o as De, p as Oe, r as ke, s as Ae, t as je, u as Me, v as Ne, w as X, x as Pe, y as Fe, z as Ie } from "./DiagnosticPanel-B5WLoH2L.js";
import { a as Le, i as Re, n as ze } from "./taskIds-BlchWwUp.js";
import { t as Be } from "./errorLabels-BB7SFA-7.js";
import { n as Ve } from "./time-DOD6oyhP.js";
import { n as He, r as Ue, t as We } from "./ListFilterSummary-zBu2IL_F.js";
import { n as Ge, t as Ke } from "./ColumnResizer-C1HqevWn.js";
import { t as qe } from "./TableState-s-z3Xbs6.js";
import { C as Je, E as Ye, O as Xe, S as Ze, T as Qe, _ as $e, c as et, d as tt, f as nt, g as rt, l as it, o as at, p as ot, s as st, v as ct, w as lt, x as ut } from "./PopoverTrigger-BeUXgIS1.js";
import { t as dt } from "./ListPagination-ByHm9pcR.js";
import { t as ft } from "./ListToolbar-CxrdDucn.js";
import { t as pt } from "./toast-T1KNFB7d.js";
import { n as mt } from "./client-B5R_MNgP.js";
// src/features/tasks/detail/useTaskDetail.ts
var ht = (e) => e instanceof Error ? e.message : "读取失败，请重试";
function gt(e = ie, t = () => {}) {
	let n = F(!1), r = F(!0), i = F(null), a = F(null), o = ne(null), s = ne(null), c = ne([]), l = ne([]), d = F("events"), f = F(null), p = F(""), m = F(""), h = F(""), g = F(""), _ = F(!1), v = F(!1), y = F(!1), b = F(null), x = F(null), S = F("tail"), C = F("tail"), ee = F(!1), w = F(!1), T = F(!1), E = F(!1), D = F(!0), te = A(() => o.value?.runs || []), O = A(() => te.value.find((e) => Re(e.id, a.value))), k = 0, j = 0, M = 0, N = 0, re = !1, P = !1, I = !1, L = !1, R = null, z = null, ae = null, B = null, oe = null, se, ce = new AbortController(), le = !1;
	function V() {
		se !== void 0 && clearTimeout(se), se = void 0;
	}
	function ue() {
		k += 1, ce.abort(), ce = new AbortController(), oe = null, re = P = !1, I = L = !1, R = z = null, _.value = v.value = y.value = !1, V();
	}
	let H = (e) => e === k && n.value, de = () => n.value && r.value && !!i.value;
	function W() {
		V(), de() && (!o.value || U(o.value)) && (se = setTimeout(() => void me(!0), 2e3));
	}
	function G() {
		j += 1, M += 1, re = P = !1, I = L = !1, R = z = null, ae = B = null, v.value = y.value = !1, s.value = null, m.value = h.value = g.value = "", c.value = [], l.value = [], b.value = x.value = null, ee.value = w.value = T.value = E.value = !1, S.value = C.value = "tail", D.value = !0;
	}
	function fe(t = "incremental", n = !1) {
		if (!de() || !a.value || !i.value) return;
		if (t === "incremental" && re) return I ? (n || (v.value = !0), R || Promise.resolve()) : void 0;
		if (t === "incremental" && S.value === "start" && w.value || t === "next" && !w.value) return;
		let r = k, o = ++j, s = t === "tail" || t === "start" || b.value === null, l = {
			limit: 500,
			...t === "start" ? { after_id: 0 } : t !== "tail" && b.value !== null ? { after_id: b.value } : {}
		};
		return re = !0, I = n, n || (v.value = !0), R = (async () => {
			try {
				let n = await e.events(i.value, a.value, l, ce.signal);
				if (!H(r) || o !== j) return;
				c.value = s ? n.items : Te(c.value, n.items), b.value = n.next_after_id, ae = a.value, (t === "tail" || t === "start") && (S.value = t), s && S.value === "tail" ? (ee.value = n.has_more, w.value = !1) : (w.value = n.has_more, S.value === "start" && (ee.value = !1)), h.value = "";
			} catch (e) {
				H(r) && o === j && (h.value = ht(e));
			} finally {
				H(r) && o === j && (re = !1, I = !1, R = null, v.value = !1);
			}
		})(), R;
	}
	function K(t = "incremental", n = !1) {
		if (!de() || !a.value || !i.value) return;
		if (t === "incremental" && P) return L ? (n || (y.value = !0), z || Promise.resolve()) : void 0;
		if (t === "incremental" && C.value === "start" && E.value || t === "next" && !E.value) return;
		let r = k, o = ++M, s = t === "tail" || t === "start" || x.value === null, c = {
			limit: 500,
			...t === "start" ? { cursor: 0 } : t !== "tail" && x.value !== null ? { cursor: x.value } : {}
		};
		return P = !0, L = n, n || (y.value = !0), z = (async () => {
			try {
				let n = await e.logs(i.value, a.value, c, ce.signal);
				if (!H(r) || o !== M) return;
				l.value = s ? n.items : [...l.value, ...n.items], x.value = n.next_cursor, B = a.value, (t === "tail" || t === "start") && (C.value = t), E.value = n.has_more, T.value = C.value === "tail" && n.available, D.value = n.available, g.value = "";
			} catch (e) {
				H(r) && o === M && (g.value = ht(e));
			} finally {
				H(r) && o === M && (P = !1, L = !1, z = null, y.value = !1);
			}
		})(), z;
	}
	async function q(t) {
		if (i.value && a.value) try {
			let n = await e.progress(i.value, a.value, ce.signal);
			if (!H(t)) return;
			s.value = n.progress, m.value = "";
		} catch (e) {
			H(t) && (m.value = ht(e));
		}
	}
	function pe() {
		return me(!1);
	}
	function me(e) {
		if (!de() || !i.value) return Promise.resolve();
		if (e && o.value || (_.value = !0), oe) return oe;
		let t = k, n = ++N;
		return oe = J(t, n, e).finally(() => {
			H(t) && n === N && (oe = null, _.value = !1, W());
		}), oe;
	}
	async function J(n, r, s) {
		if (i.value) {
			V();
			try {
				let c = await e.detail(i.value, ce.signal);
				if (!H(n) || r !== N) return;
				o.value = c.task;
				let l = c.task.runs || [];
				if (a.value && !l.some((e) => Re(e.id, a.value))) {
					G(), p.value = `所选运行 #${a.value} 不存在或已不可用，请选择其他运行。`;
					return;
				}
				let u = a.value || c.task.last_run_id || l.at(-1)?.id || null, f = l.some((e) => Re(e.id, u)) ? u : l.at(-1)?.id || null;
				if (f !== a.value && (G(), a.value = f), p.value = "", a.value) {
					let e = s && Re(ae, a.value), t = s && Re(B, a.value);
					await Promise.allSettled([
						q(n),
						fe("incremental", e),
						...d.value === "logs" ? [K("incremental", t)] : []
					]);
				}
				if (!H(n)) return;
				!U(c.task) && !le && (le = !0, t());
			} catch (e) {
				H(n) && (p.value = ht(e));
			}
		}
	}
	function he(e, t, r) {
		return ue(), n.value = !0, i.value = Le(e), a.value = ze(t), o.value = null, p.value = "", d.value = "events", f.value = r || null, le = !1, G(), pe();
	}
	function Y() {
		n.value = !1, ue();
	}
	function ge(e) {
		if (e = Le(e), !Re(e, a.value)) return ue(), a.value = e, f.value = null, G(), pe();
	}
	function _e(e) {
		if (d.value = e, e === "logs") return K();
	}
	function ve(e) {
		r.value !== e && (r.value = e, e ? n.value && me(!0) : ue());
	}
	return u(Y), {
		opened: n,
		taskId: i,
		runId: a,
		task: o,
		runs: te,
		selectedRun: O,
		progress: s,
		events: c,
		logs: l,
		tab: d,
		stepFilter: f,
		error: p,
		progressError: m,
		eventsError: h,
		logsError: g,
		loading: _,
		eventsLoading: v,
		logsLoading: y,
		eventsMode: S,
		logsMode: C,
		eventsEarlier: ee,
		eventsMore: w,
		logsEarlier: T,
		logsMore: E,
		logsAvailable: D,
		open: he,
		close: Y,
		selectRun: ge,
		selectTab: _e,
		setVisible: ve,
		refresh: pe,
		loadEvents: fe,
		loadLogs: K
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
		let n = e, i = t, a = A(() => n.failure && Me(n.failure) ? n.failure : null), o = A(() => n.suppressInferredFailure && a.value ? null : n.failure), c = (e) => X(e).replace(/\s+/g, " ").trim(), l = A(() => {
			let e = a.value, t = n.execution;
			if (!n.suppressInferredFailure || !e || !t) return !1;
			let r = c(e.message), i = c(t.error_message), o = c(e.error_info?.display_code || e.error_info?.code), s = c(t.error_info?.display_code || t.error_info?.code);
			if (!(/^SYS-DIAG-/i.test(s) || /_diagnostics_missing$/.test(s)) || !o || o !== s) return !1;
			let l = c(e.error_info?.cause_summary || e.error_info?.summary), u = c(t.error_info?.cause_summary || t.error_info?.summary);
			return l && u && l !== u ? !1 : !i || !!r && i === r;
		}), u = A(() => l.value ? null : n.execution), d = A(() => !!(u.value?.error_message || u.value?.error_info)), f = A(() => (o.value?.country_failures || []).filter((e) => X(e.country).trim())), p = A(() => {
			let e = o.value;
			return e ? f.value.length && !e.error_info?.auto_refresh_at_failed ? `${f.value.length} 个国家查询失败，展开查看具体原因` : _e(e) : "";
		}), m = [
			"unknown",
			"complete",
			"result",
			"event",
			"queued"
		], h = A(() => {
			let e = o.value;
			if (!e) return "";
			let t = e.stage?.replace(/_result$/, ""), n = e.error_info?.stage?.replace(/_result$/, ""), r = e.error_info?.auto_refresh_at_failed === !0, i = n === "preflight" && !!e.step_id && e.step_id !== "preflight";
			if (!r && !i && n && !m.includes(n) && n !== t) return W("stage", n);
			let a = e.label ? W("stage", e.label) || e.label : e.step_id ? W("stage", e.step_id) : "阶段记录缺失", s = r ? t && !m.includes(t) && t !== "refresh_token" ? t : n : t, c = s && !m.includes(s) && !(r && [
				"refresh_token",
				"plan_check",
				"plan_request",
				"extract_link",
				"extraction"
			].includes(s)) ? W("stage", s) : "";
			return c && c !== a ? `${a} · ${c}` : a;
		}), g = A(() => d.value ? Ce(u.value?.error_info, u.value?.error_message) : ""), v = A(() => {
			if (!o.value || !d.value) return !1;
			let e = o.value, t = e.error_info, r = u.value?.error_info, i = c(e.message), a = c(u.value?.error_message);
			if (i && a && i !== a) return !1;
			if (t?.cause_summary && r?.cause_summary) return c(t.cause_summary) === c(r.cause_summary);
			if (i && a) return i === a;
			let s = c(t?.cause_summary || t?.summary || e.message);
			return !!s && s === c(r?.cause_summary || r?.summary || n.execution?.error_message);
		}), y = A(() => ({
			...o.value ? { failure: o.value } : {},
			...d.value ? { execution: {
				error_message: u.value?.error_message,
				error_info: u.value?.error_info
			} } : {}
		}));
		return (t, n) => e.execution?.diagnostic_state === "ready" || e.execution?.diagnostic_state === "stale" ? (r(), T(je, {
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
			E("summary", null, [
				o.value ? (r(), L("strong", vt, N(x(Me)(o.value) ? "历史失败位置" : "失败位置") + "：" + N(h.value), 1)) : (r(), L("strong", yt, "执行失败")),
				E("span", null, N(p.value || g.value), 1),
				o.value && d.value && !v.value ? (r(), L("span", bt, "执行错误：" + N(g.value), 1)) : _("", !0),
				u.value?.error_info?.display_code ? (r(), L("small", xt, N(u.value.error_info.display_code), 1)) : _("", !0)
			]),
			f.value.length ? (r(), L("ul", St, [(r(!0), L(S, null, s(f.value, (e, t) => (r(), L("li", { key: t }, N(e.country) + "：" + N(e.summary || "诊断记录不完整"), 1))), 128))])) : _("", !0),
			o.value?.event_id ? (r(), L("p", Ct, "关联事件 " + N(o.value.event_id), 1)) : _("", !0),
			o.value?.reconcile_required || ["request_unknown", "attention_required"].includes(x(X)(e.status)) ? (r(), L("p", wt, "原请求证据已保留")) : _("", !0),
			E("pre", null, N(JSON.stringify(y.value, null, 2)), 1)
		])) : _("", !0);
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
		let n = e, i = t, a = A(() => n.children.map((e) => {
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
		})), o = A(() => X(n.parentStatus).toLowerCase()), c = A(() => [
			"success",
			"partial_success",
			"failed",
			"stopped",
			"cancelled",
			"interrupted",
			"deactivated",
			"unsupported"
		].includes(o.value)), l = A(() => {
			let e = a.value.find((e) => [
				"waiting",
				"queued",
				"pending"
			].includes(X(e.status).toLowerCase())), t = X(e?.current_stage).toLowerCase();
			return e?.task_type === "team_member_roles" ? "等待成员角色调整" : e?.task_type === "team_member_leave" ? "等待成员退出" : e?.task_type === "team_invite" || t === "invite" ? "等待发送邀请" : e?.task_type === "team_accept" || [
				"member_auth",
				"accept",
				"member_verify",
				"persist"
			].includes(t) ? "等待成员核验" : "等待子任务";
		}), u = A(() => [
			"waiting",
			"queued",
			"pending",
			"running"
		].includes(o.value) && a.value.some((e) => [
			"waiting",
			"queued",
			"pending"
		].includes(X(e.status).toLowerCase())) ? l.value : o.value === "running" || o.value === "queued" || o.value === "pending" ? "执行中" : J(o.value)), d = A(() => J(o.value));
		function f(e) {
			return X(e.label).trim() || (e.task_type === "team_invite" ? "发送邀请" : e.task_type === "team_accept" ? "成员认证、接受邀请与保存" : W("task_type", e.task_type));
		}
		function p(e) {
			let t = X(e.current_stage_label).trim();
			if (t) return t;
			let n = X(e.current_stage).trim();
			return n ? W("stage", n) : "—";
		}
		function m(e) {
			if (e.duration_ms != null && Number.isFinite(Number(e.duration_ms))) return Se(e.duration_ms);
			let t = Date.parse(X(e.started_at)), n = Date.parse(X(e.completed_at));
			return Number.isFinite(t) && Number.isFinite(n) && n >= t ? Se(n - t) : "—";
		}
		function h(e) {
			let t = be(e.error_info), n = Object.keys(t).length ? Be(t) : "", r = X(e.error_message).trim();
			return n && n !== "原因未分类" ? [n, r].filter(Boolean).join(" · ") : r;
		}
		function g(e) {
			return e.available !== !1 && e.task_id != null && e.run_id != null;
		}
		function v(e) {
			return g(e) ? J(e.status) : "记录不可用";
		}
		function y(e) {
			e.available !== !1 && e.task_id != null && e.run_id != null && i("child", e.task_id, e.run_id);
		}
		return (e, t) => (r(), L("div", Et, [E("div", Dt, [E("strong", null, N(u.value), 1), E("small", null, "整体状态：" + N(d.value), 1)]), !a.value.length && !c.value ? (r(), L("p", Ot, "等待子任务创建")) : !a.value.length && o.value === "success" ? (r(), L("p", kt, "本次无独立子任务")) : a.value.length ? (r(), L("ul", jt, [(r(!0), L(S, null, s(a.value, (e, n) => (r(), L("li", {
			key: `${String(e.task_type || "child")}:${String(e.task_id ?? "missing-task")}:${String(e.run_id ?? "missing-run")}:${n}`,
			class: I(["tc-team-child-task", `tc-team-child-task--${g(e) ? x(de)(e.status) : "neutral"}`])
		}, [
			E("div", Mt, [E("strong", null, N(f(e)), 1), E("span", Nt, [R(N(e.task_id == null ? "任务编号缺失" : `任务 #${e.task_id}`), 1), e.run_id == null ? (r(), L(S, { key: 1 }, [R(" · 运行编号缺失")], 64)) : (r(), L(S, { key: 0 }, [R(" · 运行 #" + N(e.run_id), 1)], 64))])]),
			E("span", { class: I(["tc-team-child-task__status", `tc-team-child-task__status--${g(e) ? x(de)(e.status) : "neutral"}`]) }, N(v(e)), 3),
			E("dl", Pt, [
				E("div", null, [t[0] ||= E("dt", null, "当前阶段", -1), E("dd", null, N(p(e)), 1)]),
				E("div", null, [t[1] ||= E("dt", null, "耗时", -1), E("dd", null, N(m(e)), 1)]),
				h(e) ? (r(), L("div", Ft, [t[2] ||= E("dt", null, "失败原因", -1), E("dd", null, N(h(e)), 1)])) : _("", !0)
			]),
			E("button", {
				type: "button",
				disabled: !g(e),
				title: g(e) ? "查看详情" : "子任务记录不可用",
				"aria-label": g(e) ? `查看${f(e)}详情` : "子任务记录不可用",
				onClick: (t) => y(e)
			}, "查看详情", 8, It),
			g(e) ? _("", !0) : (r(), L("small", Lt, "子任务记录不可用"))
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
		let i = e, o = n, c = A(() => i.taskType === "team_join" || ["team_member_roles", "team_member_leave"].includes(i.taskType || "") && i.progress?.outcome?.is_coordinator === !0), l = A(() => i.progress?.main_steps || []), u = A(() => Ae(i.progress?.main_steps)), d = A(() => {
			let e = u.value.length;
			return e <= 1 ? 1 : e === 2 ? 2 : e === 3 ? 3 : e === 4 ? 4 : e === 5 ? 5 : e === 6 ? 3 : e <= 8 ? 4 : 5;
		}), p = F(null), m = A(() => l.value.find((e) => Y(e) === p.value)), h = F(), g = null, v = A(() => Ne(i.progress?.outcome?.child_tasks).flatMap((e) => {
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
		})), y = A(() => i.progress?.outcome?.child_tasks || []), b = A(() => y.value.some((e) => e.available === !0 && e.task_id != null && e.run_id != null)), C = A(() => {
			let e = be(i.progress?.debug_pause);
			if (e.state === "paused") return `调试暂停 · 等待结束调试${e.paused_at ? ` · ${Ve(X(e.paused_at))}` : ""}`;
			let t = i.progress?.current;
			if (!t) return "执行阶段";
			let n = t, r = l.value.find((e) => Y(e) === X(n.step_id)), a = r ? Pe(r) : "", o = X(n.label || n.step_id), s = X(n.state).toLowerCase();
			if (s === "success" || s === "skipped") {
				let e = X(n.next_label);
				return e ? `当前：已完成${o} · 正在进入${e}` : `当前：已完成${o} · 正在进入下一阶段`;
			}
			let c = X(n.child_label);
			if (a && c && a !== c) return `当前：${a} · ${c}`;
			let u = c && c !== o ? ` · ${c}` : "";
			return `当前：${o || "执行中"}${u}`;
		}), ee = A(() => i.progress?.source === "legacy_derived" ? "历史记录还原" : i.progress?.source === "insufficient_evidence" ? "无细分阶段记录" : "按实际执行顺序与依赖排列");
		function D(e) {
			return [
				Pe(e),
				De(e),
				...he(e),
				e.reason || e.message,
				"点击筛选事件和日志"
			].filter(Boolean).join(" · ");
		}
		function O(e) {
			return Y(e) === i.filter || !!(i.filter && e.raw_stages?.includes(i.filter));
		}
		async function j(e) {
			g = document.activeElement instanceof HTMLElement ? document.activeElement : null, p.value = Y(e), await t(), h.value?.open || h.value?.showModal();
		}
		function M() {
			h.value?.close(), p.value = null, g?.isConnected && g.focus({ preventScroll: !0 }), g = null;
		}
		function ne(e) {
			let t = h.value?.querySelector(".tc-step-dialog-body");
			!t || e.ctrlKey || e.shiftKey || !e.deltaY || t.contains(e.target) || t.scrollHeight <= t.clientHeight || (e.preventDefault(), t.scrollTop += e.deltaY * (e.deltaMode === 1 ? 16 : e.deltaMode === 2 ? t.clientHeight : 1));
		}
		return a(() => [i.context, i.active], M), te(() => h.value?.close()), (t, n) => e.progress ? (r(), L("section", zt, [
			c.value ? (r(), T(Rt, {
				key: 0,
				children: y.value,
				"parent-status": e.progress.outcome.status,
				onChild: n[0] ||= (e, t) => o("child", e, t)
			}, null, 8, ["children", "parent-status"])) : (r(), L(S, { key: 1 }, [
				E("div", Bt, [E("strong", null, N(C.value), 1), E("small", null, N(ee.value), 1)]),
				u.value.length ? (r(), L("ul", {
					key: 0,
					class: "tc-progress-track",
					"data-step-count": u.value.length,
					style: w({ "--tc-step-cols": String(d.value) }),
					"aria-label": "执行阶段，排列不代表固定顺序"
				}, [(r(!0), L(S, null, s(u.value, (e) => (r(), L("li", {
					key: x(Y)(e),
					class: I([
						"tc-step",
						`tc-step--${x(q)(e)}`,
						{ "tc-step--selected": O(e) }
					])
				}, [E("button", {
					type: "button",
					class: "tc-step-select",
					"aria-pressed": O(e),
					title: D(e),
					onClick: (t) => o("filter", O(e) ? null : x(Y)(e))
				}, [
					n[4] ||= E("span", {
						class: "tc-step-dot",
						"aria-hidden": "true"
					}, null, -1),
					E("strong", null, N(x(Pe)(e)), 1),
					E("span", Ut, [
						R(N(x(De)(e)), 1),
						x(Fe)(e) == null ? _("", !0) : (r(), L("small", Wt, " · " + N(x(Se)(x(Fe)(e))), 1)),
						(r(!0), L(S, null, s(x(he)(e), (e) => (r(), L("small", { key: e }, " · " + N(e), 1))), 128))
					]),
					x(xe)(e, l.value).length ? (r(), L("span", Gt, [(r(!0), L(S, null, s(x(xe)(e, l.value), (e) => (r(), L("em", {
						key: e,
						class: "tc-step-dep-chip"
					}, N(e), 1))), 128))])) : _("", !0)
				], 8, Ht), E("button", {
					type: "button",
					class: "tc-step-inspect",
					"aria-label": `查看${x(Pe)(e)}的时间、阶段事件与子步骤`,
					title: "查看阶段关系与证据",
					"aria-haspopup": "dialog",
					onClick: (t) => j(e)
				}, [...n[5] ||= [E("svg", {
					viewBox: "0 0 16 16",
					width: "14",
					height: "14",
					"aria-hidden": "true"
				}, [E("circle", {
					cx: "8",
					cy: "8",
					r: "5.5",
					fill: "none",
					stroke: "currentColor"
				}), E("path", {
					d: "M8 7v4M8 4.5v1",
					stroke: "currentColor",
					"stroke-width": "1.5"
				})], -1)]], 8, Kt)], 2))), 128))], 12, Vt)) : (r(), L("p", qt, "此运行没有完整步骤快照，可继续查看事件、日志和诊断资源。")),
				l.value.length ? (r(), L("details", Jt, [E("summary", null, [n[6] ||= E("span", { class: "tc-flow-relations__title" }, "依赖与完整阶段记录", -1), E("span", Yt, N(l.value.length) + " 个阶段", 1)]), E("div", Xt, [E("p", Zt, N(e.progress.structure?.parallelism === "explicit" ? "并行分组来自执行记录；依赖关系单独显示。" : "已记录的阶段按首次出现时间排列；未记录的并行关系不作推断。"), 1), E("div", Qt, [(r(!0), L(S, null, s(l.value, (e) => (r(), L("div", {
					key: x(Y)(e),
					class: "tc-flow-relation"
				}, [E("div", $t, [E("strong", null, N(x(Pe)(e)), 1), E("span", en, N(x(De)(e)), 1)]), f(ke, {
					step: e,
					siblings: l.value
				}, null, 8, ["step", "siblings"])]))), 128))])])])) : _("", !0)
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
				"suppress-inferred-failure": c.value && b.value,
				onChild: n[1] ||= (e, t) => o("child", e, t)
			}, null, 8, [
				"failure",
				"execution",
				"status",
				"suppress-inferred-failure"
			]),
			!c.value && v.value.length ? (r(), L("div", tn, [n[7] ||= E("strong", null, "独立子任务", -1), (r(!0), L(S, null, s(v.value, (e) => (r(), L("button", {
				key: e.task_id,
				type: "button",
				onClick: (t) => o("child", e.task_id, e.run_id)
			}, N(x(W)("task_type", x(X)(e.task_type))) + " #" + N(e.task_id) + " · " + N(x(J)(e.status)), 9, nn))), 128))])) : _("", !0),
			E("dialog", {
				ref_key: "inspector",
				ref: h,
				class: "tc-step-dialog",
				"aria-labelledby": "tc-step-title",
				onCancel: k(M, ["prevent"]),
				onClose: n[2] ||= (e) => p.value = null,
				onWheel: k(ne, ["stop"]),
				onClick: n[3] ||= (e) => {
					e.target === h.value && M();
				}
			}, [E("header", null, [E("h3", rn, N(m.value ? x(Pe)(m.value) : "步骤详情"), 1), E("button", {
				type: "button",
				autofocus: "",
				onClick: M
			}, "关闭")]), E("div", an, [m.value ? (r(), T(Ee, {
				key: 0,
				step: m.value,
				siblings: l.value
			}, null, 8, ["step", "siblings"])) : _("", !0)])], 544)
		])) : _("", !0);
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
}, Gn = ["disabled"], Kn = {
	key: 1,
	class: "tc-detail-notice"
}, qn = {
	key: 2,
	class: "tc-detail-empty",
	role: "status"
}, Jn = ["data-level"], Yn = { class: "tc-event-meta" }, Xn = ["data-level"], Zn = { class: "tc-log-stage" }, Qn = {
	key: 0,
	class: "tc-technical"
}, $n = ["disabled"], er = {
	id: "tc-detail-panel-artifacts",
	role: "tabpanel",
	"aria-labelledby": "tc-detail-tab-artifacts",
	tabindex: "0"
}, tr = {
	key: 0,
	class: "tc-artifact"
}, nr = { key: 0 }, rr = { class: "tc-artifact-links" }, ir = ["href"], ar = ["href"], or = ["href"], sr = {
	key: 1,
	class: "tc-detail-empty"
}, cr = {
	key: 2,
	class: "tc-technical"
}, lr = { class: "tc-detail-footer" }, ur = {
	key: 1,
	role: "status"
}, dr = /* @__PURE__ */ n({
	__name: "TaskDetail",
	emits: ["close", "refresh"],
	setup(e, { expose: n, emit: i }) {
		let l = i, u = gt(void 0, () => l("refresh")), { opened: d, taskId: p, runId: m, task: h, runs: g, selectedRun: v, progress: y, events: b, logs: C, tab: w, stepFilter: D, error: O, progressError: j, eventsError: M, logsError: ne, loading: P, eventsLoading: ie, logsLoading: z, eventsMode: ae, logsMode: B, eventsEarlier: oe, eventsMore: ce, logsEarlier: le, logsMore: V, logsAvailable: ue } = u, H = F(), U = F(), G = F(0), fe = Intl.DateTimeFormat().resolvedOptions().timeZone, K = [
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
		], q = A(() => y.value?.main_steps || []), me = A(() => q.value.find((e) => Y(e) === D.value || !!(D.value && e.raw_stages?.includes(D.value)))), he = A(() => ye(b.value.filter((e) => ve(e, D.value, q.value)))), _e = A(() => C.value.filter((e) => ve(e, D.value, q.value, !0))), xe = A(() => he.value.map((e) => {
			let t = we(e), n = Oe(e.detail);
			return {
				event: e,
				state: t,
				timestamp: Ve(e.created_at),
				stageLabel: e.stage_label || W("stage", e.stage),
				association: Ne(e),
				stateLabel: t ? J(t) : "记录",
				detailJson: n ? JSON.stringify(n, null, 2) : null
			};
		})), Ce = A(() => _e.value.map((e) => {
			let t = Oe(e.fields);
			return {
				item: e,
				timestamp: e.ts ? Ve(e.ts) : "时间缺失",
				detailJson: t ? JSON.stringify(t, null, 2) : null
			};
		})), Te = A(() => m.value ? v.value : h.value), Ee = A(() => h.value?.email_snapshot || h.value?.email || (h.value?.account_id ? `账号 #${h.value.account_id}` : h.value?.target_id || "执行记录与诊断")), De = A(() => (h.value?.resources || []).filter((e) => !m.value || Re(e.run_id, m.value))), ke = A(() => v.value?.debug_artifacts), Ae = A(() => be(v.value?.debug_pause || y.value?.debug_pause)), je = null, Me = !1;
		function Ne(e) {
			let t = be(e.detail), n = X(e.main_step_id || t.main_step_id), r = X(e.raw_stage || t.raw_stage || e.stage), i = q.value.filter((e) => n ? Y(e) === n : e.raw_stages?.includes(r));
			if (i.length !== 1) {
				let t = X(e.event_id || e.id);
				if (t) {
					let e = q.value.filter((e) => se(e.event_ids).includes(t));
					e.length === 1 && (i = e);
				}
			}
			if (i.length !== 1 && (r === "nested_live_check" || (r === "remote_request" || r === "reconcile") && X(t.action) === "token_refresh")) {
				let e = q.value.find((e) => Y(e) === "refresh_token") || q.value.find((e) => Y(e) === "access_token") || q.value.find((e) => Y(e) === "authenticate");
				if (e) return Pe(e);
			}
			return i.length !== 1 && (r === "queued" || X(e.event_type).startsWith("run.")) ? "运行状态" : i.length === 1 ? Pe(i[0]) : "未关联步骤";
		}
		function Fe() {
			d.value && (u.close(), je?.isConnected && je.focus({ preventScroll: !0 }), je = null, l("close"));
		}
		function Ie() {
			H.value?.close(), Fe();
		}
		async function Le(e, n, r) {
			d.value || (je = document.activeElement instanceof HTMLElement ? document.activeElement : null), G.value = 0, u.setVisible(!document.hidden);
			let i = u.open(e, n, r);
			return await t(), !H.value?.open && d.value && H.value?.showModal(), i;
		}
		function ze(e) {
			u.setVisible(e);
		}
		function Be() {
			ze(!document.hidden);
		}
		function He(e) {
			G.value = 0, u.selectRun(e.target.value);
		}
		async function Ue(e) {
			G.value = 0, await u.selectTab(e), await t(), U.value && (U.value.scrollTop = 0);
		}
		function We(e) {
			if (![
				"ArrowLeft",
				"ArrowRight",
				"Home",
				"End"
			].includes(e.key)) return;
			let t = K.findIndex((e) => e.id === w.value), n = e.key === "Home" ? 0 : e.key === "End" ? K.length - 1 : (t + (e.key === "ArrowRight" ? 1 : -1) + K.length) % K.length;
			e.preventDefault(), Ue(K[n].id), e.currentTarget.querySelector(`[data-detail-tab="${K[n].id}"]`)?.focus();
		}
		async function Ge(e) {
			Me = !0, w.value === "events" ? await u.loadEvents(e) : await u.loadLogs(e), await t(), U.value && e !== "next" && (U.value.scrollTop = e === "tail" ? U.value.scrollHeight : 0), G.value = 0, Me = !1;
		}
		function Ke() {
			U.value && (U.value.scrollTop = U.value.scrollHeight), G.value = 0;
		}
		function qe(e) {
			let t = U.value;
			H.value && H.value.scrollHeight > H.value.clientHeight + 1 || e.defaultPrevented || e.target instanceof Element && e.target.closest(".tc-step-dialog") || !t || e.ctrlKey || e.shiftKey || t.contains(e.target) || !e.deltaY || t.scrollHeight <= t.clientHeight || (e.preventDefault(), t.scrollTop += e.deltaY * (e.deltaMode === 1 ? 16 : e.deltaMode === 2 ? t.clientHeight : 1));
		}
		return a([b, C], async ([e, n], [r, i]) => {
			if (Me) return;
			let a = U.value, o = !a || a.scrollTop + a.clientHeight >= a.scrollHeight - 40, s = w.value === "events" ? e.length - r.length : w.value === "logs" ? n.length - i.length : 0;
			s <= 0 || (await t(), o ? Ke() : G.value += s);
		}), a(D, () => {
			G.value = 0, U.value && (U.value.scrollTop = 0);
		}), c(() => {
			Be(), document.addEventListener("visibilitychange", Be);
		}), te(() => {
			document.removeEventListener("visibilitychange", Be), H.value?.close();
		}), n({
			open: Le,
			close: Ie,
			setVisible: ze
		}), (e, t) => (r(), T(ee, { to: "body" }, [E("dialog", {
			ref_key: "dialog",
			ref: H,
			class: "tc-detail-dialog",
			"aria-labelledby": "tc-detail-title",
			onCancel: k(Ie, ["prevent"]),
			onClose: Fe,
			onWheel: qe
		}, [
			E("header", sn, [
				E("h2", cn, [R("任务 #" + N(x(p)) + " ", 1), x(h) ? (r(), L("span", ln, N(x(W)("task_type", x(h).task_type)), 1)) : _("", !0)]),
				E("span", {
					class: "tc-detail-target",
					title: String(Ee.value),
					tabindex: "0"
				}, N(Ee.value), 9, un),
				Te.value ? (r(), L("div", {
					key: 0,
					class: I(["tc-detail-status", `tc-detail-status--${x(de)(Te.value.status)}`])
				}, [E("strong", null, N(x(W)("status", Te.value.status)), 1), E("span", null, "耗时 " + N(x(Se)(Te.value.duration_ms)), 1)], 2)) : _("", !0),
				x(h) ? (r(), L("label", dn, [t[10] ||= E("span", null, "运行", -1), E("select", {
					value: x(m) || "",
					"aria-label": "选择执行实例",
					disabled: x(g).length < 2 && (!x(m) || !!x(v)),
					onChange: He
				}, [x(m) && !x(v) ? (r(), L("option", {
					key: 0,
					value: x(m),
					disabled: ""
				}, "运行 #" + N(x(m)) + " 不可用", 9, pn)) : x(g).length ? _("", !0) : (r(), L("option", mn, "暂无运行")), (r(!0), L(S, null, s(x(g), (e) => (r(), L("option", {
					key: e.id,
					value: e.id
				}, "第 " + N(e.run_no || "—") + " 次 · " + N(x(W)("status", e.status)), 9, hn))), 128))], 40, fn)])) : _("", !0),
				E("div", gn, [E("button", {
					type: "button",
					class: "ui-refresh-button",
					disabled: x(P),
					onClick: t[0] ||= (...e) => x(u).refresh && x(u).refresh(...e)
				}, N(x(P) ? "刷新中…" : "刷新"), 9, _n), E("button", {
					type: "button",
					autofocus: "",
					"aria-label": "关闭任务详情",
					onClick: Ie
				}, "关闭")])
			]),
			x(O) ? (r(), L("div", vn, [
				R("读取任务失败：" + N(x(O)), 1),
				x(h) ? (r(), L("span", yn, "。保留上次已读取的记录。")) : _("", !0),
				E("button", {
					type: "button",
					disabled: x(P),
					onClick: t[1] ||= (...e) => x(u).refresh && x(u).refresh(...e)
				}, "重试", 8, bn)
			])) : _("", !0),
			x(P) && !x(h) ? (r(), L("div", xn, "正在读取任务详情…")) : _("", !0),
			x(h) ? (r(), L(S, { key: 2 }, [
				Te.value?.status === "queued" ? (r(), L("p", Sn, N(x(pe)(Te.value)), 1)) : _("", !0),
				Ae.value.state === "paused" ? (r(), L("p", Cn, [t[11] ||= R("调试暂停，等待结束调试。", -1), Ae.value.hold_until ? (r(), L(S, { key: 0 }, [R("保留至 " + N(x(Ve)(Ae.value.hold_until)) + "。", 1)], 64)) : _("", !0)])) : _("", !0),
				x(y) ? _("", !0) : (r(), T(Tt, {
					key: 2,
					execution: Te.value,
					status: Te.value?.status,
					onChild: Le
				}, null, 8, ["execution", "status"])),
				f(on, {
					progress: x(y),
					"task-type": x(h)?.task_type,
					execution: Te.value,
					filter: x(D),
					active: x(d),
					context: `${x(p)}:${x(m)}`,
					onFilter: t[2] ||= (e) => D.value = e,
					onChild: Le
				}, null, 8, [
					"progress",
					"task-type",
					"execution",
					"filter",
					"active",
					"context"
				]),
				x(j) ? (r(), L("p", wn, [R("进度读取失败：" + N(x(j)), 1), x(y) ? (r(), L(S, { key: 0 }, [R("；保留上次快照")], 64)) : _("", !0)])) : _("", !0),
				E("div", Tn, [
					E("div", {
						class: "tc-detail-tabs",
						role: "tablist",
						"aria-label": "任务详情视图",
						onKeydown: We
					}, [(r(), L(S, null, s(K, (e) => E("button", {
						id: `tc-detail-tab-${e.id}`,
						key: e.id,
						type: "button",
						role: "tab",
						"data-detail-tab": e.id,
						"aria-selected": x(w) === e.id,
						"aria-controls": `tc-detail-panel-${e.id}`,
						tabindex: x(w) === e.id ? 0 : -1,
						onClick: (t) => Ue(e.id)
					}, N(e.label), 9, En)), 64))], 32),
					E("div", { class: I(["tc-detail-filter", { "is-active": !!x(D) }]) }, [E("span", null, [t[12] ||= R("当前查看：", -1), E("strong", null, N(me.value ? x(Pe)(me.value) : x(D) || "全流程"), 1)]), x(D) ? (r(), L("button", {
						key: 0,
						type: "button",
						onClick: t[3] ||= (e) => D.value = null
					}, "清除步骤筛选")) : _("", !0)], 2),
					x(w) === "artifacts" ? _("", !0) : (r(), L("div", Dn, [E("button", {
						type: "button",
						"aria-pressed": (x(w) === "events" ? x(ae) : x(B)) === "start",
						disabled: x(ie) || x(z) || !x(m),
						onClick: t[4] ||= (e) => Ge("start")
					}, "从头加载", 8, On), E("button", {
						type: "button",
						"aria-pressed": (x(w) === "events" ? x(ae) : x(B)) === "tail",
						disabled: x(ie) || x(z) || !x(m),
						onClick: t[5] ||= (e) => Ge("tail")
					}, "最近记录", 8, kn)]))
				]),
				E("div", {
					ref_key: "scroller",
					ref: U,
					class: "tc-detail-content"
				}, [
					o(E("section", An, [
						x(M) ? (r(), L("p", jn, [R("事件读取失败：" + N(x(M)), 1), E("button", {
							type: "button",
							disabled: x(ie),
							onClick: t[6] ||= (e) => x(u).loadEvents()
						}, "重试", 8, Mn)])) : _("", !0),
						x(oe) ? (r(), L("p", Nn, "当前展示最近记录；更早历史可通过“从头加载”读取。")) : _("", !0),
						he.value.length ? _("", !0) : (r(), L("div", Pn, N(x(ie) ? "正在读取事件…" : x(D) ? "当前步骤暂无关联事件" : "此运行暂无事件"), 1)),
						(r(!0), L(S, null, s(xe.value, (e) => (r(), L("article", {
							key: e.event.id,
							class: I(["tc-event", {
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
							E("div", Fn, [
								E("time", null, N(e.timestamp), 1),
								E("span", {
									class: "tc-event-level",
									"data-level": (e.event.level || "INFO").toUpperCase()
								}, N(e.event.level || "INFO"), 9, In),
								E("strong", Ln, N(e.stageLabel), 1),
								e.association ? (r(), L("span", Rn, N(e.association), 1)) : _("", !0),
								E("span", {
									class: "tc-event-state",
									"data-state": e.state || "info"
								}, N(e.stateLabel), 9, zn),
								E("small", Bn, "事件 " + N(e.event.event_id || e.event.id), 1)
							]),
							E("p", null, N(e.event.message || "—"), 1),
							e.detailJson ? (r(), L("details", Vn, [t[13] ||= E("summary", null, "技术详情", -1), E("pre", null, N(e.detailJson), 1)])) : _("", !0)
						], 2))), 128)),
						x(ce) ? (r(), L("button", {
							key: 3,
							class: "tc-load-more",
							type: "button",
							disabled: x(ie),
							onClick: t[7] ||= (e) => Ge("next")
						}, N(x(ie) ? "正在读取…" : "继续加载后续事件"), 9, Hn)) : _("", !0)
					], 512), [[re, x(w) === "events"]]),
					o(E("section", Un, [
						x(ne) ? (r(), L("p", Wn, [R("日志读取失败：" + N(x(ne)), 1), E("button", {
							type: "button",
							disabled: x(z),
							onClick: t[8] ||= (e) => x(u).loadLogs()
						}, "重试", 8, Gn)])) : _("", !0),
						x(le) ? (r(), L("p", Kn, "正在查看文件尾部；“从头加载”将按顺序分页读取。")) : _("", !0),
						_e.value.length ? _("", !0) : (r(), L("div", qn, N(x(z) ? "正在读取运行日志…" : x(ue) ? x(D) ? "当前步骤暂无关联运行日志" : "此运行暂无日志" : "当前 Run 暂无技术日志，历史任务可能只有事件时间线"), 1)),
						(r(!0), L(S, null, s(Ce.value, (e, n) => (r(), L("article", {
							key: `${e.item.event_uuid || e.item.event_id || ""}:${e.item.ts}:${n}`,
							class: "tc-log-line",
							"data-level": (e.item.level || "INFO").toUpperCase()
						}, [
							E("div", Yn, [
								E("time", null, N(e.timestamp), 1),
								E("strong", {
									class: "tc-log-level",
									"data-level": (e.item.level || "INFO").toUpperCase()
								}, N(e.item.level || "INFO"), 9, Xn),
								E("span", Zn, N(e.item.stage_label || e.item.stage || "未关联步骤"), 1)
							]),
							E("p", null, N(e.item.message), 1),
							e.detailJson ? (r(), L("details", Qn, [t[14] ||= E("summary", null, "技术详情", -1), E("pre", null, N(e.detailJson), 1)])) : _("", !0)
						], 8, Jn))), 128)),
						x(V) ? (r(), L("button", {
							key: 3,
							class: "tc-load-more",
							type: "button",
							disabled: x(z),
							onClick: t[9] ||= (e) => Ge("next")
						}, N(x(z) ? "正在读取…" : "继续加载后续日志"), 9, $n)) : _("", !0)
					], 512), [[re, x(w) === "logs"]]),
					o(E("section", er, [
						ke.value?.available ? (r(), L("article", tr, [
							t[15] ||= E("h3", null, "Roxy 刷新调试", -1),
							E("p", null, N(ke.value.state === "recording" ? "正在抓包" : "诊断已保存") + " · 请求 " + N(x(be)(ke.value.summary).request_count || 0) + " 条", 1),
							x(v)?.result_summary?.debug_browser_kept === !0 ? (r(), L("p", nr, "失败窗口已保留，可在 Roxy 中查看。")) : _("", !0),
							E("div", rr, [
								x(ge)(ke.value.har_url) ? (r(), L("a", {
									key: 0,
									href: x(ge)(ke.value.har_url),
									download: ""
								}, "下载 HAR", 8, ir)) : _("", !0),
								x(ge)(ke.value.page_state_url) ? (r(), L("a", {
									key: 1,
									href: x(ge)(ke.value.page_state_url),
									download: ""
								}, "下载页面现场", 8, ar)) : _("", !0),
								x(ge)(ke.value.screenshot_url) ? (r(), L("a", {
									key: 2,
									href: x(ge)(ke.value.screenshot_url),
									target: "_blank",
									rel: "noopener"
								}, "查看失败截图", 8, or)) : _("", !0)
							])
						])) : _("", !0),
						(r(!0), L(S, null, s(De.value, (e, t) => (r(), L("article", {
							key: x(X)(e.id) || t,
							class: "tc-artifact"
						}, [
							E("h3", null, N(e.resource_type || "运行资源"), 1),
							E("p", null, N(e.provider || e.state || "—"), 1),
							E("small", null, N(x(Ve)(e.acquired_at || e.created_at)), 1)
						]))), 128)),
						!ke.value?.available && !De.value.length ? (r(), L("div", sr, "当前 Run 没有诊断资源或产物")) : _("", !0),
						Te.value?.result_summary ? (r(), L("details", cr, [t[16] ||= E("summary", null, "执行结果字段", -1), E("pre", null, N(JSON.stringify(Te.value.result_summary, null, 2)), 1)])) : _("", !0)
					], 512), [[re, x(w) === "artifacts"]])
				], 512),
				E("footer", lr, [E("small", null, "时间按浏览器时区显示 · " + N(x(fe)), 1), G.value && x(w) !== "artifacts" ? (r(), L("button", {
					key: 0,
					type: "button",
					onClick: Ke
				}, "有 " + N(G.value) + " 条新记录，回到底部", 1)) : x(P) || x(ie) || x(z) ? (r(), L("small", ur, "正在同步记录…")) : _("", !0)])
			], 64)) : _("", !0)
		], 544)]));
	}
});
// ../../../../../code/personal/gpt/turb-gpt-free-register/frontend/node_modules/reka-ui/dist/shared/useGraceArea.js
function fr(e, t) {
	let n = lt(!1, 300);
	Ye(() => {
		n.value = !1;
	});
	let r = F(null), i = Je();
	function a() {
		r.value = null, n.value = !1;
	}
	function o(e, t) {
		if (!t) return;
		let i = e.currentTarget, a = {
			x: e.clientX,
			y: e.clientY
		}, o = mr(a, pr(a, i.getBoundingClientRect()), 1), s = hr(t.getBoundingClientRect()), c = _r([...o, ...s]);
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
				}, c = e.value?.contains(o) || t.value?.contains(o), l = !gr(s, r.value), u = !!o.closest("[data-grace-area-trigger]");
				c ? a() : (l || u) && (a(), i.trigger());
			}, s = e.value?.ownerDocument;
			s?.addEventListener("pointermove", o), n(() => s?.removeEventListener("pointermove", o));
		}
	}), {
		isPointerInTransit: n,
		onPointerExit: i.on
	};
}
function pr(e, t) {
	let n = Math.abs(t.top - e.y), r = Math.abs(t.bottom - e.y), i = Math.abs(t.right - e.x), a = Math.abs(t.left - e.x);
	switch (Math.min(n, r, i, a)) {
		case a: return "left";
		case i: return "right";
		case n: return "top";
		case r: return "bottom";
		default: throw Error("unreachable");
	}
}
function mr(e, t, n = 5) {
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
function hr(e) {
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
function gr(e, t) {
	let { x: n, y: r } = e, i = !1;
	for (let e = 0, a = t.length - 1; e < t.length; a = e++) {
		let o = t[e].x, s = t[e].y, c = t[a].x, l = t[a].y;
		s > r != l > r && n < (c - o) * (r - s) / (l - s) + o && (i = !i);
	}
	return i;
}
function _r(e) {
	let t = e.slice();
	return t.sort((e, t) => e.x < t.x ? -1 : e.x > t.x ? 1 : e.y < t.y ? -1 : +(e.y > t.y)), vr(t);
}
function vr(e) {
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
var [yr, br] = /*#__PURE__*/ Xe("HoverCardRoot"), xr = /* @__PURE__ */ n({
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
		let n = e, a = t, { openDelay: o, closeDelay: s, enableTouch: c } = y(n);
		ct();
		let l = Ze(n, "open", a, {
			defaultValue: n.defaultOpen,
			passive: n.open === void 0
		}), u = F(0), f = F(0), p = F(!1), m = F(!1), h = F(!1), g = F();
		function _() {
			clearTimeout(f.value), u.value = window.setTimeout(() => l.value = !0, o.value);
		}
		function v() {
			clearTimeout(u.value), !p.value && !m.value && (f.value = window.setTimeout(() => l.value = !1, s.value));
		}
		function b() {
			clearTimeout(u.value), l.value = !1;
		}
		return br({
			open: l,
			onOpenChange(e) {
				l.value = e;
			},
			onOpen: _,
			onClose: v,
			onDismiss: b,
			hasSelectionRef: p,
			isPointerDownOnContentRef: m,
			isPointerInTransitRef: h,
			triggerElement: g,
			enableTouch: c
		}), (e, t) => (r(), T(x(et), null, {
			default: i(() => [d(e.$slots, "default", { open: x(l) })]),
			_: 3
		}));
	}
});
// ../../../../../code/personal/gpt/turb-gpt-free-register/frontend/node_modules/reka-ui/dist/HoverCard/utils.js
function Sr(e) {
	return (t) => t.pointerType === "touch" ? void 0 : e();
}
function Cr(e) {
	let t = [], n = document.createTreeWalker(e, NodeFilter.SHOW_ELEMENT, { acceptNode: (e) => e.tabIndex >= 0 ? NodeFilter.FILTER_ACCEPT : NodeFilter.FILTER_SKIP });
	for (; n.nextNode();) t.push(n.currentNode);
	return t;
}
// ../../../../../code/personal/gpt/turb-gpt-free-register/frontend/node_modules/reka-ui/dist/HoverCard/HoverCardContentImpl.js
var wr = /* @__PURE__ */ n({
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
		let a = e, o = n, s = $e(a), { forwardRef: u, currentElement: p } = ct(), h = yr(), { isPointerInTransit: g, onPointerExit: _ } = fr(h.triggerElement, p);
		Qe(h.isPointerInTransitRef, g, { direction: "rtl" }), _(() => {
			h.onClose();
		});
		let v = F(!1), y;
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
			p.value && (document.addEventListener("pointerup", b), Cr(p.value).forEach((e) => e.setAttribute("tabindex", "-1"))), ut(window, "scroll", (e) => {
				e.target?.contains(h.triggerElement.value) && h.onDismiss();
			}, { capture: !0 });
		}), l(() => {
			document.removeEventListener("pointerup", b), h.hasSelectionRef.value = !1, h.isPointerDownOnContentRef.value = !1;
		}), (e, t) => (r(), T(x(tt), {
			"as-child": "",
			"disable-outside-pointer-events": !1,
			onEscapeKeyDown: t[1] ||= (e) => o("escapeKeyDown", e),
			onPointerDownOutside: t[2] ||= (e) => o("pointerDownOutside", e),
			onFocusOutside: t[3] ||= k((e) => o("focusOutside", e), ["prevent"]),
			onDismiss: x(h).onDismiss
		}, {
			default: i(() => [f(x(at), O({
				...x(s),
				...e.$attrs
			}, {
				ref: x(u),
				"data-state": x(h).open.value ? "open" : "closed",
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
					e.currentTarget.contains(e.target) && (v.value = !0), x(h).hasSelectionRef.value = !1, x(h).isPointerDownOnContentRef.value = !0;
				}
			}), {
				default: i(() => [d(e.$slots, "default")]),
				_: 3
			}, 16, ["data-state", "style"])]),
			_: 3
		}, 8, ["onDismiss"]));
	}
}), Tr = /* @__PURE__ */ n({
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
		let n = rt(e, t), { forwardRef: a } = ct(), o = yr();
		return (t, s) => (r(), T(x(ot), { present: e.forceMount || x(o).open.value }, {
			default: i(() => [f(wr, O(x(n), {
				ref: x(a),
				onPointerenter: s[0] ||= (e) => x(Sr)(x(o).onOpen)(e)
			}), {
				default: i(() => [d(t.$slots, "default")]),
				_: 3
			}, 16)]),
			_: 3
		}, 8, ["present"]));
	}
}), Er = /* @__PURE__ */ n({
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
		return (e, n) => (r(), T(x(it), C(p(t)), {
			default: i(() => [d(e.$slots, "default")]),
			_: 3
		}, 16));
	}
}), Dr = /* @__PURE__ */ n({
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
		let { forwardRef: t, currentElement: n } = ct(), a = yr();
		a.triggerElement = n;
		function o() {
			setTimeout(() => {
				!a.isPointerInTransitRef.value && !a.open.value && a.onClose();
			}, 0);
		}
		function s(e) {
			a.enableTouch.value && e.pointerType === "touch" && (a.open.value ? a.onDismiss() : a.onOpenChange(!0));
		}
		return (n, c) => (r(), T(x(st), {
			"as-child": "",
			reference: e.reference
		}, {
			default: i(() => [f(x(nt), {
				ref: x(t),
				"as-child": e.asChild,
				as: e.as,
				"data-state": x(a).open.value ? "open" : "closed",
				"data-grace-area-trigger": "",
				onPointerenter: c[0] ||= (e) => x(Sr)(x(a).onOpen)(e),
				onPointerleave: c[1] ||= (e) => x(Sr)(o)(e),
				onPointerup: s,
				onFocus: c[2] ||= (e) => x(a).onOpen(),
				onBlur: c[3] ||= (e) => x(a).onClose()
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
}), Or = [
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
		label: "账号巡检",
		types: [
			"live_check",
			"token_refresh",
			"deactivation_mail",
			"account_inspection",
			"account_inspection_batch",
			"account_inspection_item"
		]
	},
	{
		key: "commerce",
		label: "套餐与店铺",
		types: [
			"plan_check",
			"extract_link",
			"sales_sync"
		]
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
		types: Object.keys(K)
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
function kr(e, t) {
	let n = W("task_type", e);
	return n === e && t ? t : n;
}
function Ar(e, t = [], n = "") {
	let r = new Map(e.map((e) => [e.value, e])), i = /* @__PURE__ */ new Set([
		...Object.keys(fe.task_type),
		...Object.keys(K),
		...r.keys(),
		...t
	]);
	i.delete("");
	let a = n.trim().toLowerCase(), o = new Set(Or.flatMap((e) => e.types)), s = {
		key: "other",
		label: "其他类型",
		types: [...i].filter((e) => !o.has(e))
	};
	return [...Or, s].map(({ key: e, label: t, types: n }) => ({
		key: e,
		label: t,
		options: n.filter((e) => i.has(e)).map((e) => {
			let t = r.get(e);
			return {
				value: e,
				label: kr(e, t?.label),
				count: t?.count
			};
		}).filter((e) => `${t} ${e.label} ${e.value}`.toLowerCase().includes(a))
	})).filter((e) => e.options.length);
}
// src/features/tasks/filterDefinitions.ts
var jr = [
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
	},
	{
		key: "failure_step",
		label: "失败步骤",
		fields: ["failure_step"],
		kind: "select",
		group: "failure_step"
	},
	{
		key: "reason_category",
		label: "原因类别",
		fields: ["reason_category"],
		kind: "select",
		group: "reason_category"
	},
	{
		key: "reason_code",
		label: "具体原因",
		fields: ["reason_code"],
		kind: "select",
		group: "reason_code"
	},
	{
		key: "diagnostic_state",
		label: "诊断状态",
		fields: ["diagnostic_state"],
		kind: "select",
		group: "diagnostic_state"
	}
];
function Mr(e, t) {
	return e.fields.some((e) => !!t[e]);
}
function Nr(e, t, n) {
	if (e.kind === "date-range") {
		let e = t.created_from, n = t.created_to;
		return e && n ? `创建日期 ${e} 至 ${n}` : e ? `创建日期自 ${e}` : n ? `创建日期截至 ${n}` : "";
	}
	let r = t[e.fields[0]];
	if (!r || e.kind !== "select") return r;
	let i = e.group || "", a = n[i] || [];
	return e.key === "type" ? Pr(r).map((e) => kr(e, a.find((t) => t.value === e)?.label)).join("、") : a.find((e) => e.value === r)?.label || r.split(",").map((e) => {
		let t = e.trim();
		return a.find((e) => e.value === t)?.label || W(i, t);
	}).join("、");
}
function Pr(e) {
	return [...new Set(e.split(",").map((e) => e.trim()).filter(Boolean))];
}
function Fr(e, t) {
	let n = { ...t };
	for (let t of e.fields) n[t] = "";
	return n;
}
// src/features/tasks/TaskTypeFilter.vue?vue&type=script&setup=true&lang.ts
var Ir = {
	key: 0,
	class: "tc-type-categories",
	role: "group",
	"aria-label": "任务分类"
}, Lr = ["aria-pressed", "onClick"], Rr = ["aria-label"], zr = { class: "tc-type-results" }, Br = {
	key: 0,
	role: "status"
}, Vr = ["aria-label"], Hr = { class: "tc-type-heading" }, Ur = ["onClick"], Wr = { class: "tc-type-options" }, Gr = ["title"], Kr = ["value"], qr = { class: "tc-filter-option-label" }, Jr = {
	key: 0,
	class: "tc-filter-option-count"
}, Yr = { class: "tc-filter-footer" }, Xr = { role: "status" }, Zr = ["disabled"], Qr = /*#__PURE__*/ P(/* @__PURE__ */ n({
	__name: "TaskTypeFilter",
	props: {
		value: {},
		facets: {}
	},
	emits: ["apply"],
	setup(e, { emit: t }) {
		let n = e, i = t, c = A(() => Pr(n.value)), l = F([]), u = F(""), d = A(() => !u.value.trim()), f = A(() => Ar(n.facets, [...c.value, ...l.value], u.value)), p = F(""), m = A(() => f.value.find((e) => e.key === p.value) || f.value[0]), h = A(() => d.value && m.value ? [m.value] : f.value);
		a(c, (e) => {
			l.value = [...e], p.value = Ar(n.facets, e).find((t) => t.options.some((t) => t.value === e[0]))?.key || "";
		}, { immediate: !0 });
		function g(e) {
			return e.filter((e) => l.value.includes(e.value)).length;
		}
		function v(e) {
			let t = e.map((e) => e.value);
			l.value = g(e) === e.length ? l.value.filter((e) => !t.includes(e)) : [.../* @__PURE__ */ new Set([...l.value, ...t])];
		}
		return (e, t) => (r(), L("form", {
			class: "tc-type-filter",
			onSubmit: t[3] ||= k((e) => i("apply", l.value.join(",")), ["prevent"])
		}, [
			o(E("input", {
				"onUpdate:modelValue": t[0] ||= (e) => u.value = e,
				"aria-label": "搜索任务类型",
				placeholder: "搜索类型名称或代码",
				type: "search",
				autocomplete: "off"
			}, null, 512), [[M, u.value]]),
			E("div", { class: I(["tc-type-body", { "is-searching": !d.value }]) }, [d.value ? (r(), L("div", Ir, [(r(!0), L(S, null, s(f.value, (e) => (r(), L("button", {
				key: e.key,
				type: "button",
				"aria-pressed": e.key === m.value?.key,
				onClick: (t) => p.value = e.key
			}, [R(N(e.label) + " ", 1), g(e.options) ? (r(), L("span", {
				key: 0,
				"aria-label": `已选 ${g(e.options)} 项`
			}, N(g(e.options)), 9, Rr)) : _("", !0)], 8, Lr))), 128))])) : _("", !0), E("div", zr, [h.value.length ? _("", !0) : (r(), L("p", Br, "没有匹配的任务类型")), (r(!0), L(S, null, s(h.value, (e) => (r(), L("section", {
				key: e.key,
				"aria-label": e.label
			}, [E("div", Hr, [E("h3", null, N(e.label), 1), d.value ? (r(), L("button", {
				key: 0,
				class: "ui-link",
				type: "button",
				onClick: (t) => v(e.options)
			}, N(g(e.options) === e.options.length ? "取消全选本组" : "全选本组"), 9, Ur)) : _("", !0)]), E("div", Wr, [(r(!0), L(S, null, s(e.options, (e) => (r(), L("label", {
				key: e.value,
				class: "tc-filter-option",
				title: e.value
			}, [
				o(E("input", {
					"onUpdate:modelValue": t[1] ||= (e) => l.value = e,
					type: "checkbox",
					value: e.value
				}, null, 8, Kr), [[D, l.value]]),
				E("span", qr, N(e.label), 1),
				e.count == null ? _("", !0) : (r(), L("span", Jr, N(e.count), 1))
			], 8, Gr))), 128))])], 8, Vr))), 128))])], 2),
			E("div", Yr, [
				E("span", Xr, N(l.value.length ? `已选 ${l.value.length} 种类型` : "全部类型"), 1),
				E("button", {
					type: "button",
					disabled: !l.value.length,
					onClick: t[2] ||= (e) => l.value = []
				}, "清空选择", 8, Zr),
				t[4] ||= E("button", { type: "submit" }, "应用筛选", -1)
			])
		], 32));
	}
}), [["__scopeId", "data-v-760fb92d"]]), $r = {
	key: 0,
	class: "tc-filter-field"
}, ei = ["for"], ti = [
	"id",
	"value",
	"inputmode",
	"placeholder"
], ni = ["aria-label"], ri = ["aria-label"], ii = ["name", "checked"], ai = { class: "tc-filter-option-label" }, oi = [
	"name",
	"value",
	"checked",
	"onChange",
	"onClick"
], si = { class: "tc-filter-option-label" }, ci = {
	key: 0,
	class: "tc-filter-option-count"
}, li = {
	key: 1,
	class: "tc-filter-hint"
}, ui = {
	key: 2,
	class: "tc-filter-date-range"
}, di = { class: "tc-filter-field" }, fi = ["for"], pi = ["id", "value"], mi = { class: "tc-filter-field" }, hi = ["for"], gi = ["id", "value"], _i = { class: "tc-filter-footer" }, vi = ["disabled"], yi = /* @__PURE__ */ n({
	__name: "TaskFilterFields",
	props: {
		column: {},
		modelValue: {},
		facets: {}
	},
	emits: ["update:modelValue", "done"],
	setup(e, { emit: t }) {
		let n = e, i = t, c = h(), l = F(""), u = A(() => n.column.fields[0]), d = A(() => n.modelValue[u.value]);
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
		}, m = A(() => {
			let e = n.column.group || "", t = n.facets[e] || [], r = new Map(t.map((e) => [e.value, e])), i = /* @__PURE__ */ new Set([
				...Object.keys(fe[e] || {}),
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
				text: e === "status" && p[t] || r.get(t)?.label || (t.includes(",") ? Nr(n.column, {
					...n.modelValue,
					[u.value]: t
				}, n.facets) : W(e, t)),
				count: r.get(t)?.count
			}));
		}), g = A(() => {
			let e = l.value.trim().toLowerCase();
			return e ? m.value.filter((t) => `${t.text} ${t.value}`.toLowerCase().includes(e)) : m.value;
		});
		function v(e, t) {
			i("update:modelValue", {
				...n.modelValue,
				[e]: t
			});
		}
		function y(e, t) {
			v(u.value, e), t.detail > 0 && i("done");
		}
		function b() {
			i("update:modelValue", Fr(n.column, n.modelValue)), i("done");
		}
		return (t, n) => e.column.key === "type" ? (r(), T(Qr, {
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
		}, [e.column.kind === "search" ? (r(), L("div", $r, [E("label", { for: `${x(c)}-search` }, N(e.column.key === "task_id" ? "任务 ID" : e.column.label), 9, ei), E("input", {
			id: `${x(c)}-search`,
			value: d.value,
			type: "search",
			inputmode: e.column.key === "task_id" ? "numeric" : void 0,
			placeholder: e.column.placeholder,
			onInput: n[1] ||= (e) => v(u.value, e.target.value)
		}, null, 40, ti)])) : e.column.kind === "select" ? (r(), L(S, { key: 1 }, [m.value.length > 8 ? o((r(), L("input", {
			key: 0,
			"onUpdate:modelValue": n[2] ||= (e) => l.value = e,
			type: "search",
			class: "list-filter-search",
			"aria-label": `搜索${e.column.label}选项`,
			placeholder: "筛选选项...",
			autocomplete: "off"
		}, null, 8, ni)), [[M, l.value]]) : _("", !0), E("div", {
			class: "tc-filter-options",
			role: "radiogroup",
			"aria-label": e.column.label
		}, [
			l.value.trim() ? _("", !0) : (r(), L("label", {
				key: 0,
				class: I(["tc-filter-option", { "is-selected": !d.value }])
			}, [E("input", {
				type: "radio",
				name: x(c),
				value: "",
				checked: !d.value,
				onChange: n[3] ||= (e) => v(u.value, ""),
				onClick: n[4] ||= (e) => y("", e)
			}, null, 40, ii), E("span", ai, N(f[e.column.group || ""] || "全部"), 1)], 2)),
			(r(!0), L(S, null, s(g.value, (e) => (r(), L("label", {
				key: e.value,
				class: I(["tc-filter-option", { "is-selected": d.value === e.value }])
			}, [
				E("input", {
					type: "radio",
					name: x(c),
					value: e.value,
					checked: d.value === e.value,
					onChange: (t) => v(u.value, e.value),
					onClick: (t) => y(e.value, t)
				}, null, 40, oi),
				E("span", si, N(e.text), 1),
				e.count == null ? _("", !0) : (r(), L("span", ci, N(e.count), 1))
			], 2))), 128)),
			g.value.length ? _("", !0) : (r(), L("p", li, "没有匹配的选项"))
		], 8, ri)], 64)) : (r(), L("div", ui, [
			n[8] ||= E("p", { class: "tc-filter-hint" }, "按创建日期筛选任务。", -1),
			E("div", di, [E("label", { for: `${x(c)}-from` }, "创建日期起", 8, fi), E("input", {
				id: `${x(c)}-from`,
				value: e.modelValue.created_from,
				type: "date",
				onInput: n[5] ||= (e) => v("created_from", e.target.value)
			}, null, 40, pi)]),
			E("div", mi, [E("label", { for: `${x(c)}-to` }, "创建日期止", 8, hi), E("input", {
				id: `${x(c)}-to`,
				value: e.modelValue.created_to,
				type: "date",
				onInput: n[6] ||= (e) => v("created_to", e.target.value)
			}, null, 40, gi)])
		])), E("div", _i, [E("button", {
			type: "button",
			class: "ui-link",
			disabled: !x(Mr)(e.column, e.modelValue),
			onClick: b
		}, "清除此列", 8, vi), n[9] ||= E("button", {
			type: "submit",
			class: "ui-button"
		}, "完成", -1)])], 32));
	}
}), bi = { class: "tc-mobile-filters" }, xi = { class: "tc-filter-column-picker" }, Si = ["value"], Ci = /* @__PURE__ */ n({
	__name: "TaskFilters",
	props: {
		modelValue: {},
		facets: {},
		open: { type: Boolean }
	},
	emits: ["update:modelValue", "update:open"],
	setup(e, { emit: t }) {
		let n = e, a = t, c = F(jr[0].key), l = A(() => jr.find((e) => e.key === c.value)), u = A(() => jr.filter((e) => Mr(e, n.modelValue)).length);
		return (t, n) => (r(), L("div", bi, [f(Ue, {
			label: "任务条件",
			wide: c.value === "type",
			"trigger-label": u.value ? `筛选（${u.value}）` : "筛选",
			active: u.value > 0,
			open: e.open,
			"onUpdate:open": n[3] ||= (e) => a("update:open", e)
		}, {
			default: i(() => [E("label", xi, [n[4] ||= R("筛选列", -1), o(E("select", { "onUpdate:modelValue": n[0] ||= (e) => c.value = e }, [(r(!0), L(S, null, s(x(jr), (t) => (r(), L("option", {
				key: t.key,
				value: t.key
			}, N(t.label) + N(x(Mr)(t, e.modelValue) ? " · 已筛选" : ""), 9, Si))), 128))], 512), [[v, c.value]])]), (r(), T(yi, {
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
}), wi = /* @__PURE__ */ n({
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
		return (t, a) => (r(), T(Ue, {
			label: e.column.label,
			wide: e.column.key === "type",
			active: x(Mr)(e.column, e.modelValue),
			summary: x(Nr)(e.column, e.modelValue, e.facets),
			open: e.open,
			"onUpdate:open": a[2] ||= (e) => n("update:open", e)
		}, {
			default: i(() => [f(yi, {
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
}), Ti = /* @__PURE__ */ new Set([
	"failed",
	"attention_required",
	"request_unknown",
	"manual_reconcile",
	"password_confirmation_pending"
]), Ei = /* @__PURE__ */ new Set([
	"running",
	"waiting",
	"stopping",
	"cancelling",
	"settling"
]), Di = /* @__PURE__ */ new Set([
	"cancelled",
	"stopped",
	"interrupted"
]), Oi = {
	email_verification_pending: "待验证或补全",
	credential_pending_confirmation: "凭证待核验"
};
function ki(e, t, n) {
	let r = `${e === "status" ? "执行状态" : "目标状态"}：${W(e, t)}${t ? `（${t}）` : ""}`;
	return n && n !== t ? `${r} · 原始状态：${n}` : r;
}
function Ai(e) {
	return e.next_actions?.some((e) => e.action === "await_child") ? "等待子任务" : "等待中";
}
function ji(e) {
	let t = String(e.status || ""), n = String(e.target_status || ""), r = {
		label: W("status", t),
		tone: de(t),
		title: ki("status", t, e.internal_status)
	};
	e.debug_pause ? (r.label = "已暂停", r.tone = "warning", r.secondary = "等待结束调试", r.title = `调试暂停 · ${r.title}`) : ["queued", "pending"].includes(t) ? (r.label = "排队中", r.tone = "warning", r.secondary = pe(e) || void 0) : Ei.has(t) ? (r.label = "进行中", t === "waiting" && (r.secondary = pe(e) || Ai(e)), ["stopping", "cancelling"].includes(t) && (r.secondary = "停止中"), t === "settling" && (r.secondary = "收尾中")) : t === "success" ? r.label = "已完成" : t === "partial_success" ? r.label = "部分完成" : Ti.has(t) ? (r.label = "失败", r.tone = "danger") : Di.has(t) && (r.label = "已停止");
	let i = !e.debug_pause && (Ti.has(n) && Ti.has(t) || n === "completed" && t === "success" || n === "in_progress" && Ei.has(t) || n === "pending" && [
		"queued",
		"pending",
		"waiting"
	].includes(t) || n === "cancelled" && ["cancelled", "stopped"].includes(t));
	return {
		execution: r,
		target: !n || i ? null : {
			label: Oi[n] || W("target_status", n),
			tone: de(n),
			title: ki("target_status", n, e.internal_target_status)
		}
	};
}
// src/features/tasks/resultSummary.ts
var Z = (e, t = "neutral", n) => ({
	label: e,
	...n ? { secondary: n } : {},
	tone: t
}), Mi = (e) => Array.isArray(e) ? e.map(V) : [], Q = (e) => String(e || "").toLowerCase(), $ = /* @__PURE__ */ new Set([
	"unknown",
	"request_unknown",
	"attention_required",
	"manual_reconcile",
	"unconfirmed",
	"password_confirmation_pending",
	"credential_pending_confirmation"
]), Ni = /* @__PURE__ */ new Set([
	"failed",
	"error",
	"deactivated"
]);
function Pi(e) {
	return e.response === "not_received" || ["confirmed_failure", "unconfirmed"].includes(e.business_result) || e.local_result === "save_failed";
}
function Fi(e) {
	return Mi(e.account_promotions).some((e) => e.plan && e.kind) || [
		"plus_promo_kind",
		"plus_promo_eligible",
		"plus_trial_eligible",
		"plus_discount_eligible",
		"plus_promo_discount_percentage",
		"plus_trial_discount_percentage"
	].some((t) => e[t] != null);
}
function Ii(e) {
	let t = V(e.result_summary), n = e.diagnostic_state === "ready" ? e.diagnostic : null;
	return e.status === "success" && !e.error_message && !e.error_code && !e.error_info && !$.has(Q(e.internal_status)) && !$.has(Q(t.status)) && !Ni.has(Q(t.status)) && ![
		"not_created",
		"email_verification_pending",
		"credential_pending_confirmation",
		"in_progress",
		"deactivated",
		"account_deactivated"
	].includes(Q(e.target_status)) && (!n || !n.primary && !n.issues.length && !n.actions.some(Pi));
}
function Li(e) {
	let t = V(e.result_summary), n = {
		...e,
		error_message: void 0,
		error_info: void 0,
		error_code: void 0
	};
	if (e.task_type === "plan_check") {
		let r = Array.isArray(t.plan_check_countries) && !t.plan_check_countries.length, i = r ? [] : Mi(t.plan_check_country_results).filter((e) => e.country), a = i.filter((e) => Fi(V(e.result))), o = typeof (t.current_plan_type || t.plan_type) == "string" ? String(t.current_plan_type || t.plan_type) : "", s = Fi(t) || a.length ? [H({
			...n,
			result_summary: {
				...t,
				current_plan_type: o,
				plan_check_country_results: a
			}
		})] : [
			o ? `套餐 ${o}` : "",
			...Mi(t.country_failures).map((e) => e.country && e.summary ? `${e.country}：${e.summary}` : ""),
			!r && Array.isArray(t.failed_countries) && t.failed_countries.length ? `失败国家：${t.failed_countries.map((e) => typeof e == "string" ? e : String(V(e).country || "")).filter(Boolean).join("、")}` : ""
		].filter(Boolean);
		if (i.length !== a.length && (Fi(t) || a.length)) {
			let e = Ui(n, "查询失败");
			s[0] = [[
				o ? `套餐 ${o}` : "",
				e.label,
				e.secondary
			].filter(Boolean).join(" · "), ...s[0].split("\n").slice(1)].join("\n");
		}
		for (let t of i.filter((e) => !Fi(V(e.result)))) {
			let n = V(t.result), r = Object.keys(n).length > 0 && !!t.last_success_at, i = t.status !== "success" && r || ["queued", "running"].includes(String(e.status)), a = [`${String(t.country).toUpperCase()}${i ? "（历史）" : ""}`], o = n.current_plan_type || n.plan_type;
			a.push((t.status === "success" || r) && typeof o == "string" ? `套餐 ${o}` : W("status", t.status)), (t.error || t.http_status) && a.push(`本次查询${t.status === "cancelled" ? "取消" : "失败"}: ${t.error || `HTTP ${t.http_status}`}`), t.checked_at && a.push(`查询于 ${Ve(t.checked_at)}`), r && i && a.push(`显示上次成功快照；上次成功查询: ${Ve(t.last_success_at)}`), s.push(a.join("\n"));
		}
		return s;
	}
	if (e.task_type === "extract_link") {
		let e = Q(t.extraction_status), r = Q(t.payment_status);
		if (e || r || typeof t.has_link == "boolean" || t.link_type) return [H(n)];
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
		let r = n.flatMap(([e, n, r]) => typeof t[e] == "number" && Number.isSafeInteger(t[e]) && Number(t[e]) >= 0 ? [`${n} ${t[e]}${r}`] : []), i = Array.isArray(t.reasons) ? Mi(t.reasons) : Object.entries(V(t.reasons)).map(([e, t]) => ({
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
	if (e.task_type === "deactivation_mail" && typeof t.detected == "boolean") return [t.detected ? "发现封号邮件" : "未发现封号邮件"];
	if (e.task_type === "account_inspection") {
		let e = {
			valid: "令牌本地有效",
			refreshed: "令牌已刷新",
			deactivated_skipped: "已废账号跳过",
			deleted_skipped: "已删账号跳过"
		}[Q(t.inspection_outcome)];
		return e ? [e, ...t.plan_ok === !1 ? ["查套餐失败"] : []] : [];
	}
	return e.task_type === "account_inspection_batch" ? [
		"child_count",
		"processed_count",
		"failed_count"
	].flatMap((e) => typeof t[e] == "number" && Number.isSafeInteger(t[e]) && Number(t[e]) >= 0 ? [`${{
		child_count: "巡检总数",
		processed_count: "已处理",
		failed_count: "失败"
	}[e]} ${t[e]}`] : []) : e.task_type === "email_change" && t.email_change_confirmed === !0 && typeof V(t.post_change_live_check).accepted == "boolean" || e.task_type === "codex_retry" && t.ok === !0 && [
		"success",
		"failed",
		"cancelled"
	].includes(Q(V(t.sub2api_sync).status)) || e.task_type === "codex_token_refresh" && t.ok === !0 && t.sub2_sync === "failed" ? [H(n)] : e.task_type === "sub2api_manual_upload" && t.uploaded === !0 && (e.status !== "success" || t.ok === !1) ? ["上传已完成，回写待确认"] : [];
}
function Ri(e) {
	let t = Li(e), n = e.diagnostic;
	e.diagnostic_state === "ready" && n && (n.primary || n.issues.length || n.actions.some(Pi) || !Ii(e)) && t.push(...[n.primary, ...n.issues].flatMap((e) => e ? [ue(e.reason_code)] : []), ...Ie(n));
	let r = e.error_info;
	return (r?.summary || r?.cause_summary || e.error_message) && t.push(Ce(r, e.error_message)), t.push(...[
		e.error_message,
		e.error_code,
		r?.display_code,
		r?.cause_display_code,
		r?.code,
		r?.cause_code
	].filter((e) => typeof e == "string" && !!e)), e.diagnostic_state === "stale" && (t.length || !Ii(e)) && t.push("诊断已过期，来源已变化，待重新核对"), [...new Set(t.filter(Boolean))];
}
function zi(e) {
	let t = e.error_info;
	if (!t) return !1;
	for (let e of ["cause_code", "code"]) {
		let n = Q(t[e]).trim();
		if (n) {
			if ($.has(n) || ["unknown.unclassified", "task.pending"].includes(n) || /(?:_receipt_missing|_failure_diagnostics_missing|_evidence_missing|_unconfirmed|_request_unknown|\.confirmation|\.safety)$/.test(n)) return !1;
			if (Be({ [e]: n }) !== Be()) return !0;
		}
	}
	return !1;
}
var Bi = {
	executor_capacity: "等待执行空位",
	resource_capacity: "等待资源空位",
	global_capacity: "等待全局空位",
	type_capacity: "等待本类空位",
	batch_paused: "等待批次继续",
	batch_capacity: "等待批次空位",
	provider_capacity: "等待平台空位",
	account_busy: "等待账号空闲",
	remote_order_capacity: "等待订单名额",
	not_due: "等待下次查询",
	execution_active: "等待执行退出",
	fairness_turn: "等待调度轮次",
	concurrency_policy_migration_required: "并发配置待迁移",
	scheduler_store_unavailable: "调度存储异常",
	permit_owner_lost: "执行许可变更"
}, Vi = {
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
	extract_link: "提链流程完成",
	account_inspection: "账号巡检完成",
	account_inspection_batch: "批次巡检完成",
	c2a_session_reimport: "令牌导入完成",
	c2a_scan: "异常扫描完成",
	sentinel_maintenance_check: "维护检查完成",
	bulk_mutation: "批量操作完成",
	task_terminate_bulk: "批量终止完成",
	sales_sync: "销售联动完成"
};
function Hi(e, t) {
	let n = V(e.result_summary), r = Q(e.status), i = Q(n.extraction_status), a = Q(n.payment_status);
	return ["succeeded", "success"].includes(i) || !i && n.ok === !0 && n.has_link === !0 ? ["failed", "error"].includes(a) ? Z("提链成功", "danger", "支付失败") : [
		"succeeded",
		"success",
		"paid"
	].includes(a) ? Z("提链成功", "success", "支付成功") : $.has(a) ? Z("提链成功", "warning", "支付待确认") : [
		"pending",
		"pending_payment",
		"processing"
	].includes(a) || n.mode === "manual_payment" && a === "not_started" ? Z("提链成功", "warning", n.mode === "manual_payment" ? "待手动支付" : "支付处理中") : [
		"cancelled",
		"stopped",
		"interrupted"
	].includes(r) ? Z("提链成功", "warning", "后续已中断") : $.has(r) || $.has(Q(e.internal_status)) ? Z("提链成功", "warning", "后续待确认") : ["failed", "partial_success"].includes(r) ? Z("提链成功", "danger", "后续失败") : Z("提链成功", "success") : Ni.has(i) || zi(e) ? Z(t, "danger") : $.has(i) ? Z("提链待确认", "warning") : ["pending", "queued"].includes(i) ? Z("等待提链", "warning") : i === "running" ? Z("提链中", "active") : r === "cancelled" ? Z("已取消") : ["stopped", "interrupted"].includes(r) ? Z("执行已中断", "warning") : $.has(r) || $.has(Q(e.internal_status)) ? Z("提链待确认", "warning") : e.error_message || e.error_info || n.ok === !1 || r === "failed" ? Z(t, "danger") : n.ok === !0 ? Z("提链流程完成", "success") : Z("提链结果缺失", "warning");
}
function Ui(e, t) {
	let n = V(e.result_summary), r = Q(e.status), i = Array.isArray(n.plan_check_countries) && n.plan_check_countries.length === 0, a = i ? [] : Mi(n.plan_check_country_results).filter((e) => e.country), o = a.length ? a.filter((e) => e.status === "success").length : Number(n.country_success_count || 0), s = a.length ? a.filter((e) => ["failed", "cancelled"].includes(Q(e.status))).length : !i && Array.isArray(n.failed_countries) ? n.failed_countries.length : 0, c = a.length || (i ? 0 : Number(n.country_total_count || 0)), l = a.length ? a.flatMap((e) => {
		let t = e.status === "success", n = V(e.result);
		return !t && !e.last_success_at ? [] : Mi(n.account_promotions).map((e) => ({
			...e,
			stale: !t || e.stale === !0
		}));
	}) : Mi(n.account_promotions), u = l.some((e) => e.stale === !0) || a.some((e) => e.status !== "success" && e.last_success_at && Object.keys(V(e.result)).length > 0);
	if (s > 0 && o > 0 || !i && n.plan_check_partial === !0) return Z("部分失败", "warning", u ? "含历史数据" : void 0);
	if (c > 0 && s >= c) return u ? Z("查询失败", "danger", "含历史数据") : Z(t, "danger");
	if (zi(e)) return Z(t, "danger");
	if ($.has(r) || $.has(Q(e.internal_status)) || $.has(Q(n.status))) return Z("查询待确认", "warning", u ? "含历史数据" : void 0);
	if (e.error_message || e.error_info || r === "failed" || n.ok === !1) return u ? Z("查询失败", "danger", "含历史数据") : Z(t, "danger");
	if (r === "partial_success") return Z("部分完成", "warning", u ? "含历史数据" : void 0);
	if (a.some((e) => ["queued", "running"].includes(Q(e.status)))) return Z("部分仍待查询", "warning");
	if (!Object.keys(n).length) return Z("套餐结果缺失", "warning");
	let d = {
		free: "免费套餐",
		plus: "Plus",
		go: "Go",
		pro: "Pro",
		team: "团队套餐",
		business: "商业套餐",
		enterprise: "企业套餐"
	}[Q(n.current_plan_type || n.plan_type)] || "已查询";
	if (u) return Z(d, "warning", "含历史数据");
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
	}, p = [...l].sort((e, t) => (f[Q(e.kind)] ?? 3) - (f[Q(t.kind)] ?? 3) || Number(t.plan === "plus") - Number(e.plan === "plus"))[0];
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
		}[Q(p.kind)] || "优惠待复查";
		return Z(d, [
			"unknown",
			"pending",
			"failed",
			"cancelled"
		].includes(Q(p.kind)) ? "warning" : "success", t);
	}
	return n.plus_trial_eligible === !0 || n.plus_promo_kind === "free_trial" ? Z(d, "success", "Plus免费") : n.plus_discount_eligible === !0 || n.plus_promo_kind === "discount" ? Z(d, "success", "Plus折扣") : n.plus_promo_kind === "none" || n.plus_promo_eligible === !1 ? Z(d, "success", "无优惠") : Z(d, "neutral", "优惠待复查");
}
function Wi(e, t) {
	let n = me(e);
	if (n) return n;
	let r = V(e.result_summary), i = Q(e.status), a = e.task_type, o = t && [...t].length <= 10 ? t : "执行异常";
	if (e.debug_pause) return Z("调试已暂停", "warning");
	if (["queued", "pending"].includes(i)) {
		let t = e.admission_wait_reasons?.[0]?.code || e.admission_wait_reason || "";
		return Z(Bi[String(t)] || "等待执行", "warning");
	}
	if (i === "waiting") {
		let t = e.admission_wait_reasons?.[0]?.code || e.admission_wait_reason || "";
		return Z(Bi[String(t)] || Ai(e), "warning");
	}
	if (i === "running") return Z("执行中", "active");
	if (["stopping", "cancelling"].includes(i)) return Z("正在停止", "warning");
	if (i === "settling") return Z("正在收尾", "active");
	if (a === "extract_link") return Hi(e, o);
	if (a === "email_change" && r.email_change_confirmed === !0) return Z("邮箱已换绑", "success", V(r.post_change_live_check).accepted ? "刷新已排队" : "刷新待处理");
	if (a === "codex_retry" && r.ok === !0) {
		let e = Q(V(r.sub2api_sync).status);
		return e === "failed" ? Z("授权成功", "warning", "同步失败") : e === "cancelled" ? Z("授权成功", "warning", "同步已停止") : e === "success" ? Z("授权成功", "success", "同步已完成") : Z("授权成功", "success", r.credential_confirmed === !0 ? "凭证已确认" : void 0);
	}
	if (a === "codex_token_refresh" && r.ok === !0) return Z("令牌已刷新", r.sub2_sync === "failed" ? "warning" : "success", r.sub2_sync === "failed" ? "同步失败" : void 0);
	if (a === "sub2api_manual_upload" && r.uploaded === !0 && (i !== "success" || r.ok === !1)) return Z("上传已完成", "warning", "回写待确认");
	if (a === "sub2api_sync" && r.superseded === !0) return Z("新凭证已接续");
	if (a === "account_inspection") {
		if (r.inspection_outcome === "deactivated_skipped") return Z("已废账号跳过");
		if (r.inspection_outcome === "deleted_skipped") return Z("已删账号跳过");
		if (r.inspection_outcome === "valid") return Z("令牌本地有效", "success");
		if (r.inspection_outcome === "refreshed") return Z("令牌已刷新", r.plan_ok === !1 ? "warning" : "success", r.plan_ok === !1 ? "查套餐失败" : void 0);
	}
	if (a === "plan_check") return Ui(e, o);
	if (i === "cancelled") return Z("已取消");
	if (["stopped", "interrupted"].includes(i)) return Z("执行已中断", "warning");
	if (zi(e)) return Z(o, "danger");
	if ($.has(i) || $.has(Q(e.internal_status)) || $.has(Q(r.status))) return Z("结果待确认", "warning");
	if (["deactivated", "account_deactivated"].includes(Q(e.target_status)) || i === "deactivated") return Z("账号已停用", "danger");
	let s = a === "sub2api_scan" || a === "c2a_scan";
	if (e.error_message || e.error_info || Ni.has(i) || !s && r.ok === !1) return Z(o, "danger");
	if (i === "partial_success") return Z("部分完成", "warning");
	if (s) return i === "success" ? Z(a === "c2a_scan" && r.continuation_only === !0 ? "接续检查完成" : Vi[a], "success") : Z("扫描未完成", "warning");
	if (a === "registration" || a === "registration_resume") {
		let t = {
			account_available: "账号可用",
			email_verification_pending: "邮箱待验证",
			credential_valid: "凭证有效",
			credential_pending_confirmation: "凭证待确认",
			not_created: "账号未创建",
			in_progress: "账号处理中"
		}[Q(e.target_status)];
		if (t) return Z(t, ["account_available", "credential_valid"].includes(Q(e.target_status)) ? "success" : "warning");
	}
	return a === "deactivation_mail" && typeof r.detected == "boolean" ? Z(r.detected ? "发现封号邮件" : "未见封号邮件", r.detected ? "warning" : "neutral") : a === "live_check" && r.ok === !0 ? Z("账号正常", "success") : a === "token_refresh" && r.ok === !0 ? Z("令牌已刷新", "success") : a === "account_inspection_batch" && Number(r.failed_count) > 0 ? Z("巡检已完成", "warning", "存在失败") : i === "success" || r.ok === !0 ? Z(Vi[a] || "任务已完成", "success") : Z("结果未记录");
}
function Gi(e, t = "执行异常") {
	let n = Ii(e), r = Wi(e.diagnostic_state === "stale" && n ? {
		...e,
		diagnostic_state: "legacy",
		diagnostic: null
	} : e, t);
	return n && r.tone === "success" && !Li(e).length ? Z("成功", "success") : r;
}
// src/features/tasks/TaskResultCell.vue?vue&type=script&setup=true&lang.ts
var Ki = ["aria-describedby"], qi = /*#__PURE__*/ P(/* @__PURE__ */ n({
	__name: "TaskResultCell",
	props: { task: {} },
	setup(e) {
		let t = e, n = h(), a = A(() => Gi(t.task, Be(t.task.error_info))), o = A(() => Ri(t.task));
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
		return (e, t) => o.value.length ? (r(), T(x(xr), {
			key: 0,
			"open-delay": 150,
			"close-delay": 150,
			"enable-touch": ""
		}, {
			default: i(({ open: e }) => [f(x(Dr), { "as-child": "" }, {
				default: i(() => [E("button", {
					type: "button",
					class: "tc-result-trigger",
					"aria-describedby": e ? x(n) : void 0,
					onKeydown: c
				}, [f(He, {
					text: a.value.label,
					secondary: a.value.secondary,
					tone: a.value.tone,
					title: ""
				}, null, 8, [
					"text",
					"secondary",
					"tone"
				])], 40, Ki)]),
				_: 2
			}, 1024), f(x(Er), null, {
				default: i(() => [f(x(Tr), {
					id: x(n),
					class: "tc-result-popover list-result-details",
					role: "tooltip",
					side: "top",
					align: "start",
					"side-offset": 6,
					"collision-padding": 12,
					"hide-when-detached": ""
				}, {
					default: i(() => [(r(!0), L(S, null, s(o.value, (e, t) => (r(), L("p", { key: t }, N(e), 1))), 128))]),
					_: 1
				}, 8, ["id"])]),
				_: 1
			})]),
			_: 1
		})) : (r(), T(He, {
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
}), [["__scopeId", "data-v-88cbc233"]]), Ji = ["aria-busy"], Yi = ["title"], Xi = [
	"checked",
	"indeterminate",
	"disabled"
], Zi = {
	"data-label": "选择",
	class: "ui-col-check"
}, Qi = [
	"checked",
	"aria-label",
	"onChange"
], $i = { "data-label": "ID" }, ea = ["onClick"], ta = { "data-label": "类型" }, na = { "data-label": "目标" }, ra = { key: 0 }, ia = {
	key: 1,
	class: "tc-muted-placeholder"
}, aa = {
	key: 1,
	class: "tc-muted-placeholder",
	"aria-label": "无目标"
}, oa = { "data-label": "执行状态" }, sa = ["title"], ca = ["title"], la = { "data-label": "目标状态" }, ua = ["title"], da = {
	key: 1,
	class: "tc-cell-line tc-muted-placeholder",
	"aria-label": "无额外目标状态"
}, fa = { "data-label": "批次 / 触发" }, pa = ["onClick"], ma = { "data-label": "运行次数" }, ha = { "data-label": "当前步骤" }, ga = {
	"data-label": "创建 / 完成",
	class: "ui-time"
}, _a = { "data-label": "结果 / 错误" }, va = { "data-label": "操作" }, ya = { class: "ui-row-actions tc-row-actions" }, ba = ["onClick"], xa = ["disabled", "onClick"], Sa = ["disabled", "onClick"], Ca = ["disabled", "onClick"], wa = /* @__PURE__ */ n({
	__name: "TaskTable",
	props: {
		items: {},
		selected: {},
		loading: { type: Boolean },
		error: {},
		busy: { type: Boolean },
		filters: { default: z },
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
		let a = e, o = n, c = A(() => a.items.length > 0 && a.items.every((e) => a.selected.has(e.id))), l = A(() => !c.value && a.items.some((e) => a.selected.has(e.id))), u = A(() => a.items.map((e) => ({
			task: e,
			...ji(e)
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
		], p = Intl.DateTimeFormat().resolvedOptions().timeZone, { widths: m, resize: h, resizeWithKeyboard: g, resetColumns: v } = Ge({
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
		function y(e) {
			return e.account_id ? `账号 #${e.account_id}` : e.attempt_id ? `注册尝试 #${e.attempt_id}` : "";
		}
		function b(e) {
			return String(e.email_snapshot || e.email || "").trim();
		}
		function C(e) {
			return B(e) || e.current_stage_label || W("stage", e.current_stage);
		}
		function ee(e) {
			return [
				e.current_stage_label || W("stage", e.current_stage),
				B(e),
				Se(e.duration_ms)
			].filter(Boolean).join(" · ");
		}
		function D(e) {
			return String(e.bulk_batch_id || V(e.bulk_context).batch_id || "");
		}
		function te(e) {
			return String(e.bulk_round_id || V(e.bulk_context).round_id || "");
		}
		return t({ resetColumns: v }), (t, n) => (r(), L("div", {
			class: "ui-table-scroll tc-table-scroll",
			tabindex: "0",
			"aria-label": "任务列表，可横向滚动",
			"aria-busy": e.loading
		}, [E("table", {
			class: "ui-table ui-table--sticky-end ui-table--cards tc-table",
			style: w({ "--ui-table-width": `${x(m).reduce((e, t) => e + t, 0)}px` })
		}, [
			n[3] ||= E("caption", { class: "ui-sr-only" }, "任务中心列表，选择任务可批量操作", -1),
			E("colgroup", null, [(r(!0), L(S, null, s(x(m), (e, t) => (r(), L("col", {
				key: t,
				style: w({ width: `${e}px` })
			}, null, 4))), 128))]),
			E("thead", null, [E("tr", null, [(r(), L(S, null, s(d, (t, i) => E("th", {
				key: t,
				scope: "col",
				class: I({ "ui-col-check": i === 0 }),
				title: t === "创建 / 完成" ? `时间按 ${x(p)} 显示` : void 0
			}, [i === 0 ? (r(), L("input", {
				key: 0,
				type: "checkbox",
				"aria-label": "全选当前页任务",
				checked: c.value,
				indeterminate: l.value,
				disabled: !e.items.length,
				onChange: n[0] ||= (e) => o("selectPage", e.target.checked)
			}, null, 40, Xi)) : (r(), L(S, { key: 1 }, [i < d.length - 1 && x(jr)[i - 1] ? (r(), T(wi, {
				key: 0,
				column: x(jr)[i - 1],
				"model-value": e.filters,
				facets: e.facets,
				open: e.openFilter === x(jr)[i - 1].key,
				"onUpdate:modelValue": n[1] ||= (e) => o("update:filters", e),
				"onUpdate:open": (e) => o("update:openFilter", e ? x(jr)[i - 1].key : null)
			}, null, 8, [
				"column",
				"model-value",
				"facets",
				"open",
				"onUpdate:open"
			])) : (r(), L(S, { key: 1 }, [R(N(t), 1)], 64)), i < d.length - 1 ? (r(), T(Ke, {
				key: 2,
				label: t,
				onStart: (e) => x(h)(i, e),
				onNudge: (e) => x(g)(i, e)
			}, null, 8, [
				"label",
				"onStart",
				"onNudge"
			])) : _("", !0)], 64))], 10, Yi)), 64))])]),
			E("tbody", null, [(r(!0), L(S, null, s(u.value, ({ task: t, execution: n, target: a }) => (r(), L("tr", {
				key: t.id,
				class: I({ "is-selected": e.selected.has(t.id) })
			}, [
				E("td", Zi, [E("input", {
					type: "checkbox",
					checked: e.selected.has(t.id),
					"aria-label": `选择任务 #${t.id}`,
					onChange: (e) => o("select", t.id, e.target.checked)
				}, null, 40, Qi)]),
				E("td", $i, [E("button", {
					type: "button",
					class: "ui-link tc-task-id",
					onClick: (e) => o("detail", t.id)
				}, "#" + N(t.id), 9, ea)]),
				E("td", ta, [f(He, { text: x(W)("task_type", t.task_type) }, null, 8, ["text"])]),
				E("td", na, [y(t) || b(t) ? (r(), T(He, {
					key: 0,
					text: y(t) || "—",
					secondary: b(t) || void 0
				}, {
					default: i(() => [y(t) ? (r(), L("strong", ra, N(y(t)), 1)) : (r(), L("span", ia, "—"))]),
					_: 2
				}, 1032, ["text", "secondary"])) : (r(), L("span", aa, "—"))]),
				E("td", oa, [E("span", {
					class: I(["ui-badge tc-badge", `ui-badge--${n.tone}`]),
					title: n.title
				}, N(n.label), 11, sa), n.secondary ? (r(), L("span", {
					key: 0,
					class: "tc-subline tc-cell-line",
					title: n.secondary
				}, N(n.secondary), 9, ca)) : _("", !0)]),
				E("td", la, [a ? (r(), L("span", {
					key: 0,
					class: I(["ui-badge tc-badge", `ui-badge--${a.tone}`]),
					title: a.title
				}, N(a.label), 11, ua)) : (r(), L("span", da, "—"))]),
				E("td", fa, [f(He, {
					text: t.batch_title || t.batch_uuid || (D(t) ? "查看批次" : "单任务"),
					secondary: x(W)("trigger", t.trigger)
				}, {
					default: i(() => [D(t) ? (r(), L("button", {
						key: 0,
						type: "button",
						class: "ui-link",
						onClick: (e) => o("batch", D(t), te(t))
					}, N(t.batch_title || t.batch_uuid || "查看批次"), 9, pa)) : (r(), L(S, { key: 1 }, [R(N(t.batch_title || t.batch_uuid || "单任务"), 1)], 64))]),
					_: 2
				}, 1032, ["text", "secondary"])]),
				E("td", ma, [f(He, {
					text: `${t.run_count || 0} 次`,
					secondary: `最近 #${t.last_run_no || "—"}`
				}, null, 8, ["text", "secondary"])]),
				E("td", ha, [f(He, {
					text: C(t),
					secondary: x(Se)(t.duration_ms),
					title: ee(t),
					tone: x(B)(t) ? "danger" : "neutral"
				}, null, 8, [
					"text",
					"secondary",
					"title",
					"tone"
				])]),
				E("td", ga, [f(He, {
					text: x(Ve)(t.created_at),
					secondary: x(Ve)(t.completed_at)
				}, null, 8, ["text", "secondary"])]),
				E("td", _a, [f(qi, { task: t }, null, 8, ["task"])]),
				E("td", va, [E("div", ya, [
					E("button", {
						type: "button",
						class: "ui-link",
						onClick: (e) => o("detail", t.id)
					}, "详情", 8, ba),
					x(le)(t) ? (r(), L("button", {
						key: 0,
						type: "button",
						class: "ui-link",
						disabled: e.busy,
						onClick: (e) => o("action", t, "retry")
					}, "重跑", 8, xa)) : _("", !0),
					x(ce)(t) ? (r(), L("button", {
						key: 1,
						type: "button",
						class: "ui-link ui-link--danger",
						disabled: e.busy,
						onClick: (e) => o("action", t, "terminate")
					}, N(t.status === "queued" ? "取消" : "终止"), 9, Sa)) : _("", !0),
					x(U)(t) ? _("", !0) : (r(), L("button", {
						key: 2,
						type: "button",
						class: "ui-link ui-link--danger",
						disabled: e.busy,
						onClick: (e) => o("action", t, "delete")
					}, "删除", 8, Ca))
				])])
			], 2))), 128)), e.items.length ? _("", !0) : (r(), T(qe, {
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
		], 4)], 8, Ji));
	}
});
// src/features/tasks/useTaskList.ts
function Ta() {
	let n = e(z()), r = F(1), i = F(20), o = F(0), s = F([]), c = F({}), l = F(), d = F(/* @__PURE__ */ new Set()), f = F(!1), p = F(""), m = F(!1), h = A(() => Math.max(1, Math.ceil(o.value / i.value))), g = 0, _ = null, v, y, b = 0, x = 0, S = "", C = "", ee = "", w = !1, T = /* @__PURE__ */ new Set([
		"task_id",
		"target",
		"batch",
		"result"
	]), E, D = () => JSON.stringify({ ...n }), te = (e = D()) => w && (S !== e || Date.now() - x >= 3e4);
	function O(e = 0, n = !1) {
		clearTimeout(y);
		let r = ++b, i = () => {
			r === b && m.value && !document.hidden && j({ background: n });
		};
		e ? y = setTimeout(i, e) : t(i);
	}
	let k = () => {
		clearTimeout(v), m.value && !document.hidden && (v = setTimeout(() => void j({ background: !0 }), 5e3));
	};
	async function j(e = {}) {
		clearTimeout(v), clearTimeout(y), ++b;
		let t = {
			...n,
			page: r.value,
			page_size: i.value
		}, a = JSON.stringify(t), u = D(), m = !!(e.metadata || te(u)), w = ++g;
		_?.abort(), _ = new AbortController(), f.value = !e.background || ee !== a;
		try {
			let e = await ie.list({
				...t,
				include_facets: +!!m,
				include_diagnostic_facets: +!!m,
				include_batches: 0
			}, _.signal);
			if (w !== g) return;
			if (o.value = Number(e.total || 0), r.value > h.value) {
				r.value = h.value;
				return;
			}
			let n = a + (e.revision || JSON.stringify(e.items));
			if (C !== n) {
				s.value = e.items || [], C = n;
				let t = new Set(s.value.map((e) => e.id));
				d.value = new Set([...d.value].filter((e) => t.has(e)));
			}
			e.facets && (c.value = e.facets), e.diagnostic_coverage && (l.value = e.diagnostic_coverage), m && (x = Date.now(), S = u), ee = a, p.value = "";
		} catch (e) {
			w === g && !mt(e) && (p.value = e instanceof Error ? e.message : "任务列表加载失败");
		} finally {
			w === g && (f.value = !1, _ = null, !m && te() ? O(0, !0) : k());
		}
	}
	function M(e) {
		e !== m.value && (m.value = e, clearTimeout(v), clearTimeout(y), e && !document.hidden ? O(0, !0) : (++b, _?.abort(), ++g, f.value = !1));
	}
	function N(e) {
		e !== w && (w = e, !_ && te() && m.value && !document.hidden && O(0, !0));
	}
	function ne(e, t = !0) {
		Object.assign(n, t ? {
			...z(),
			...e
		} : e), r.value = 1, d.value = /* @__PURE__ */ new Set();
	}
	function re(e, t) {
		let n = new Set(d.value);
		t ? n.add(e) : n.delete(e), d.value = n;
	}
	function P(e) {
		d.value = new Set(e ? s.value.map((e) => e.id) : []);
	}
	a(() => ({
		...n,
		page: r.value,
		page_size: i.value
	}), (e, t) => {
		d.value = /* @__PURE__ */ new Set(), clearTimeout(v);
		let i = Object.keys(n).filter((n) => e[n] !== t[n]);
		if (i.length && (c.value = {}, l.value = void 0, S = "", E = i.every((e) => T.has(e)) && e.page_size === t.page_size ? 260 : 0, r.value !== 1)) {
			r.value = 1;
			return;
		}
		let a = E ?? 0;
		E = void 0, ++g, _?.abort(), O(a);
	});
	let I = () => {
		clearTimeout(v), document.hidden ? (++b, clearTimeout(y), _?.abort(), ++g, f.value = !1) : m.value && O(0, !0);
	};
	return document.addEventListener("visibilitychange", I), u(() => {
		++g, ++b, _?.abort(), clearTimeout(v), clearTimeout(y), document.removeEventListener("visibilitychange", I);
	}), {
		filters: n,
		page: r,
		size: i,
		pages: h,
		total: o,
		items: s,
		facets: c,
		diagnosticCoverage: l,
		selected: d,
		loading: f,
		error: p,
		visible: m,
		refresh: j,
		setVisible: M,
		setFacetsVisible: N,
		applyFilters: ne,
		toggle: re,
		togglePage: P
	};
}
// src/features/tasks/TaskCenter.vue?vue&type=script&setup=true&lang.ts
var Ea = {
	class: "tc-root",
	"aria-label": "统一任务中心"
}, Da = { class: "ui-list tc-workspace" }, Oa = {
	class: "ui-list-count tc-count",
	role: "status"
}, ka = {
	class: "tc-target-search",
	role: "search"
}, Aa = ["value", "onKeydown"], ja = {
	key: 0,
	class: "tc-selection",
	role: "status"
}, Ma = {
	key: 1,
	class: "tc-bulk-actions",
	role: "group",
	"aria-label": "选中任务批量操作"
}, Na = ["disabled", "onClick"], Pa = { class: "tc-diag-trigger" }, Fa = { class: "tc-diag-popover" }, Ia = [
	"aria-label",
	"value",
	"onChange"
], La = { value: "" }, Ra = ["value"], za = {
	key: 0,
	class: "tc-diag-hint",
	role: "status"
}, Ba = { class: "list-filter-actions" }, Va = ["disabled"], Ha = ["disabled"], Ua = ["role"], Wa = {
	key: 1,
	class: "tc-skipped-feedback"
}, Ga = /* @__PURE__ */ n({
	__name: "TaskCenter",
	props: { notify: { type: Function } },
	emits: ["batch", "changed"],
	setup(e, { expose: n, emit: c }) {
		let l = e, u = c, d = Ta(), { filters: p, page: m, size: h, pages: v, total: y, items: C, facets: ee, diagnosticCoverage: w, selected: T, loading: D, error: O, visible: j } = d, M = F(null), ne = F(null), P = F(!1), R = F(null), z = F(null), B = F(p.target || ""), se;
		a(() => p.target, (e) => {
			clearTimeout(se), B.value = e || "";
		}), te(() => clearTimeout(se)), a(R, (e) => {
			d.setFacetsVisible(e === "mobile" || e === "diagnostics" || jr.some((t) => t.key === e && t.kind === "select"));
		});
		let ce = [
			"failure_step",
			"reason_category",
			"reason_code",
			"diagnostic_state"
		], le = A(() => jr.filter((e) => ce.includes(e.key))), ue = A(() => le.value.filter((e) => Mr(e, p)).length), H = {
			failure_step: "全部失败步骤",
			reason_category: "全部原因类别",
			reason_code: "全部具体原因",
			diagnostic_state: "全部诊断状态"
		};
		function de(e, t) {
			let n = ee.value[e] || [], r = new Map(n.map((e) => [e.value, e])), i = e === "reason_code" ? oe : fe[e] || {}, a = p[t];
			return [.../* @__PURE__ */ new Set([
				...Object.keys(i),
				...n.map((e) => e.value),
				...a ? [a] : []
			])].filter(Boolean).map((t) => ({
				value: t,
				text: r.get(t)?.label || (e === "reason_code" ? oe[t] || t : W(e, t)),
				count: r.get(t)?.count
			}));
		}
		function K() {
			_e({
				...p,
				failure_step: "",
				reason_category: "",
				reason_code: "",
				diagnostic_state: ""
			}), R.value = null;
		}
		let q = A(() => jr.filter((e) => Mr(e, p))), pe = A(() => !!p.team_id), me = A(() => {
			let e = q.value.map((e) => {
				let t = `${e.label}：${Nr(e, p, ee.value)}`, n = e.key === "type" ? Pr(p.type).length : 0;
				return {
					key: e.key,
					label: n > 2 ? `类型：已选 ${n} 种` : t,
					title: t,
					removeLabel: `清除${e.label}筛选`
				};
			});
			if (p.team_id) {
				let t = `Team：#${p.team_id}`;
				e.push({
					key: "team_id",
					label: t,
					title: t,
					removeLabel: "清除 Team 筛选"
				});
			}
			return e;
		}), J = F([]), he = A(() => C.value.filter((e) => T.value.has(e.id))), Y = A(() => Object.fromEntries([
			"retry",
			"cancel",
			"terminate",
			"delete"
		].map((e) => [e, he.value.filter((t) => G(t, e)).length]))), ge = {
			retry: "重跑",
			cancel: "取消排队",
			terminate: "终止运行",
			delete: "删除"
		};
		function _e(e) {
			Object.assign(p, e);
		}
		function ve(e) {
			clearTimeout(se);
			let t = e.trim();
			t !== (p.target || "") && _e({
				...p,
				target: t
			});
		}
		function ye(e) {
			B.value = e, clearTimeout(se), se = setTimeout(() => ve(e), 250);
		}
		function be() {
			clearTimeout(se), B.value = "", ve(""), z.value?.focus();
		}
		function xe(e) {
			if (e === "team_id") {
				_e({
					...p,
					team_id: ""
				});
				return;
			}
			let t = jr.find((t) => t.key === e);
			t && _e(Fr(t, p));
		}
		function Se() {
			p.team_id && window.TeamsPage?.navigate?.({
				view: "detail",
				team_id: p.team_id,
				section: "invitations"
			});
		}
		function Ce(e, t, n) {
			M.value?.open(e, t, n);
		}
		async function we(e = {}) {
			e.filters && (e.taskId || M.value?.close?.(), d.applyFilters(e.filters)), e.taskId && (await t(), Ce(e.taskId, e.runId, e.stepId));
		}
		function Te(e) {
			e || (R.value = null), d.setVisible(e);
		}
		function Ee() {
			M.value?.close();
		}
		async function De(e = {}) {
			j.value && await d.refresh(e);
		}
		function Oe() {
			De(), u("changed");
		}
		async function ke(e, t) {
			if (!P.value && !(t === "delete" && U(e))) {
				if (t !== "retry") {
					let n = t === "delete" ? `确定删除任务 #${e.id}？\n\n任务会从任务中心隐藏，历史审计记录仍会保留。` : e.status === "queued" ? `确定取消排队中的任务 #${e.id}？` : `确定终止任务 #${e.id}？\n\n任务会立即收口，已发出的远端请求证据会保留。`;
					if (!window.confirm(n)) return;
				}
				P.value = !0, J.value = [];
				try {
					let n = await ie.action(e.id, t), r = V(n.data || n), i = t === "retry" ? r.round_id || r.bulk_round_id ? "重跑已受理，已创建所属批次的新轮次" : "任务已重新入队" : t === "delete" ? "任务已删除" : n.state === "cancelled" ? "任务已取消" : "任务已终止，原请求证据已保留";
					pt(i, void 0, l.notify), T.value.delete(e.id), await De(), u("changed");
				} catch (e) {
					pt(`${ge[t]}失败：${e instanceof Error ? e.message : String(e)}`, void 0, l.notify);
				} finally {
					P.value = !1;
				}
			}
		}
		async function Ae(e) {
			if (P.value) return;
			let t = he.value.filter((t) => G(t, e));
			if (!t.length) return;
			let n = e === "retry" ? "原任务记录和运行日志会保留，废号或无重跑来源的任务会跳过。" : e === "cancel" ? "只取消尚未开始的排队任务。" : e === "delete" ? "任务会从任务中心隐藏，历史审计记录仍会保留。" : "运行中的任务会立即收口，已发出的远端请求证据会保留。";
			if (window.confirm(`确定${ge[e]}选中的 ${t.length} 个任务吗？\n\n${n}`)) {
				P.value = !0, J.value = [];
				try {
					let n = t.map((e) => e.id), r = e === "terminate" ? await ie.bulk(e, n, { onAccepted: (e) => {
						pt(`终止请求已受理，正在等待结果（命令 ${e.command_id}）`, void 0, l.notify);
					} }) : await ie.bulk(e, n), i = Array.isArray(r.accepted) ? r.accepted : [];
					J.value = (r.skipped || []).map((e) => ({
						id: e.task_id,
						message: e.error || e.message || "操作未接受"
					}));
					let a = Number(r.accepted_count ?? i.length), o = "";
					if (e === "cancel") {
						let e = i.filter((e) => e.state === "cancelled").length, t = i.filter((e) => e.state === "cancelling").length;
						o = `已取消 ${e} 个，取消中 ${t} 个${a - e - t > 0 ? `，已受理 ${a - e - t} 个` : ""}`;
					} else o = `已${ge[e]} ${a} 个`;
					let s = new Set(i.map((e) => String(e.task_id)));
					T.value = new Set([...T.value].filter((e) => !s.has(String(e)))), J.value.length && (o += `，跳过 ${J.value.length} 个`), pt(o, void 0, l.notify), await De(), u("changed");
				} catch (t) {
					pt(t instanceof ae ? t.message : `${ge[e]}失败：${t instanceof Error ? t.message : String(t)}`, void 0, l.notify);
				} finally {
					P.value = !1;
				}
			}
		}
		return n({
			open: we,
			refresh: De,
			closeDetail: Ee,
			setVisible: Te
		}), (e, t) => (r(), L(S, null, [o(E("section", Ea, [E("div", Da, [
			f(ft, { filtered: q.value.length > 0 || pe.value }, {
				actions: i(() => [
					x(p).team_id ? (r(), L("button", {
						key: 0,
						type: "button",
						class: "ui-button",
						onClick: Se
					}, "返回该 Team")) : _("", !0),
					E("div", Pa, [f(Ue, {
						label: "原因筛选",
						"trigger-label": ue.value ? `原因筛选（${ue.value}）` : "原因筛选",
						active: ue.value > 0,
						open: R.value === "diagnostics",
						"onUpdate:open": t[3] ||= (e) => R.value = e ? "diagnostics" : null
					}, {
						default: i(() => [E("div", Fa, [
							(r(!0), L(S, null, s(le.value, (e) => (r(), L("label", {
								key: e.key,
								class: "tc-diag-field"
							}, [E("span", null, N(e.label), 1), E("select", {
								"aria-label": e.label,
								value: x(p)[e.fields[0]],
								onChange: (t) => _e({
									...x(p),
									[e.fields[0]]: t.target.value
								})
							}, [E("option", La, N(H[e.key] || "全部"), 1), (r(!0), L(S, null, s(de(e.group || "", e.fields[0]), (e) => (r(), L("option", {
								key: e.value,
								value: e.value
							}, N(e.text) + N(e.count == null ? "" : ` (${e.count})`), 9, Ra))), 128))], 40, Ia)]))), 128)),
							x(w) && !x(w).complete ? (r(), L("p", za, " 已诊断 " + N(x(w).ready.toLocaleString()) + " / " + N(x(w).total.toLocaleString()) + " 项（其余历史未规范化） ", 1)) : _("", !0),
							E("div", Ba, [E("button", {
								type: "button",
								disabled: !ue.value,
								onClick: K
							}, "清除此列", 8, Va), E("button", {
								type: "button",
								class: "list-filter-primary",
								onClick: t[2] ||= (e) => R.value = null
							}, "完成")])
						])]),
						_: 1
					}, 8, [
						"trigger-label",
						"active",
						"open"
					])]),
					f(Ci, {
						"model-value": x(p),
						facets: x(ee),
						open: R.value === "mobile",
						"onUpdate:modelValue": _e,
						"onUpdate:open": t[4] ||= (e) => R.value = e ? "mobile" : null
					}, null, 8, [
						"model-value",
						"facets",
						"open"
					]),
					q.value.length || pe.value ? (r(), L("button", {
						key: 1,
						type: "button",
						class: "ui-link",
						onClick: t[5] ||= (e) => x(d).applyFilters({})
					}, "清除筛选")) : _("", !0),
					E("button", {
						type: "button",
						class: "ui-link",
						onClick: t[6] ||= (e) => ne.value?.resetColumns()
					}, "恢复列宽"),
					E("button", {
						id: "btnRefreshTasksV2",
						type: "button",
						class: "ui-button ui-refresh-button",
						disabled: x(D),
						onClick: t[7] ||= (e) => x(d).refresh()
					}, N(x(D) ? "刷新中…" : "刷新"), 9, Ha)
				]),
				default: i(() => [
					E("span", Oa, N(x(y).toLocaleString()) + " 个任务", 1),
					E("div", ka, [E("input", {
						ref_key: "targetInput",
						ref: z,
						type: "search",
						value: B.value,
						placeholder: "搜索目标邮箱 / 账号...",
						"aria-label": "搜索任务目标",
						autocomplete: "off",
						onInput: t[0] ||= (e) => ye(e.target.value),
						onKeydown: [t[1] ||= b(k((e) => ve(B.value), ["prevent"]), ["enter"]), b(k(be, ["prevent"]), ["esc"])]
					}, null, 40, Aa), B.value ? (r(), L("button", {
						key: 0,
						type: "button",
						class: "tc-target-search__clear",
						"aria-label": "清空目标搜索",
						title: "清空目标搜索",
						onClick: be
					}, "×")) : _("", !0)]),
					he.value.length ? (r(), L("span", ja, "已选 " + N(he.value.length) + " 项", 1)) : _("", !0),
					he.value.length ? (r(), L("div", Ma, [(r(), L(S, null, s([
						"retry",
						"cancel",
						"terminate",
						"delete"
					], (e) => E("button", {
						key: e,
						type: "button",
						class: I(["ui-button", { "ui-button--danger": e === "delete" || e === "terminate" }]),
						disabled: P.value || !Y.value[e],
						onClick: (t) => Ae(e)
					}, N(ge[e]) + N(Y.value[e] ? `（${Y.value[e]}）` : ""), 11, Na)), 64))])) : _("", !0),
					f(We, {
						items: me.value,
						onRemove: xe
					}, null, 8, ["items"])
				]),
				_: 1
			}, 8, ["filtered"]),
			x(O) && x(C).length || J.value.length ? (r(), L("div", {
				key: 0,
				class: I(["ui-list-feedback tc-feedback", { "is-error": x(O) && x(C).length }]),
				role: x(O) && x(C).length ? "alert" : "status"
			}, [x(O) && x(C).length ? (r(), L(S, { key: 0 }, [E("span", null, N(x(O)), 1), E("button", {
				type: "button",
				class: "ui-link",
				onClick: t[8] ||= (e) => x(d).refresh()
			}, "重试")], 64)) : _("", !0), J.value.length ? (r(), L("div", Wa, [E("details", null, [t[15] ||= E("summary", null, "查看跳过原因", -1), E("ul", null, [(r(!0), L(S, null, s(J.value, (e) => (r(), L("li", { key: e.id }, "#" + N(e.id) + "：" + N(e.message), 1))), 128))])]), E("button", {
				type: "button",
				class: "ui-link tc-feedback-dismiss",
				"aria-label": "关闭跳过原因",
				onClick: t[9] ||= (e) => J.value = []
			}, "关闭")])) : _("", !0)], 10, Ua)) : _("", !0),
			f(wa, {
				ref_key: "table",
				ref: ne,
				filters: x(p),
				facets: x(ee),
				"open-filter": R.value,
				"onUpdate:openFilter": t[10] ||= (e) => R.value = e,
				"onUpdate:filters": _e,
				items: x(C),
				selected: x(T),
				loading: x(D),
				error: x(O),
				busy: P.value,
				onSelect: x(d).toggle,
				onSelectPage: x(d).togglePage,
				onDetail: Ce,
				onAction: ke,
				onBatch: t[11] ||= (e, t) => u("batch", e, t),
				onRetry: t[12] ||= (e) => x(d).refresh()
			}, null, 8, [
				"filters",
				"facets",
				"open-filter",
				"items",
				"selected",
				"loading",
				"error",
				"busy",
				"onSelect",
				"onSelectPage"
			]),
			f(dt, {
				page: x(m),
				"onUpdate:page": t[13] ||= (e) => g(m) ? m.value = e : null,
				size: x(h),
				"onUpdate:size": t[14] ||= (e) => g(h) ? h.value = e : null,
				pages: x(v),
				total: x(y),
				busy: x(D)
			}, null, 8, [
				"page",
				"size",
				"pages",
				"total",
				"busy"
			])
		])], 512), [[re, x(j)]]), f(dr, {
			ref_key: "detail",
			ref: M,
			onRefresh: Oe
		}, null, 512)], 64));
	}
});
// src/main.ts
function Ka(e, t = {}) {
	return j(Ga, t).mount(e);
}
export { Ka as mountTaskCenter };
