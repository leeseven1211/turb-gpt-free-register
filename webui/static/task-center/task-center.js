import { $ as e, A as t, C as n, F as r, G as i, H as a, K as o, L as s, M as c, N as l, Q as u, R as d, S as f, T as p, U as m, V as h, Z as g, _, a as v, at as y, c as b, ct as x, d as S, dt as C, f as w, ft as T, g as E, h as D, i as O, j as ee, k, l as A, m as j, n as M, o as N, pt as P, rt as te, s as ne, t as F, tt as I, ut as L, v as R, x as z } from "./_plugin-vue_export-helper-Di6Ipbtt.js";
import { n as re, t as B } from "./tasks-DASuZ-am.js";
import { t as ie } from "./bulkMutations-3wwPI3-H.js";
import { A as V, B as ae, C as oe, D as se, E as ce, F as H, H as le, I as U, L as ue, M as W, N as G, O as K, P as de, R as q, S as J, T as fe, V as pe, _ as Y, a as me, b as X, c as he, d as ge, f as _e, g as ve, h as ye, i as be, j as xe, k as Se, l as Ce, m as we, n as Te, o as Ee, p as De, r as Oe, s as ke, t as Ae, u as je, v as Me, w as Z, x as Ne, y as Pe, z as Fe } from "./DiagnosticPanel-Cc0CvRes.js";
import { a as Ie, i as Le, n as Re } from "./taskIds-BlchWwUp.js";
import { t as ze } from "./errorLabels-BB7SFA-7.js";
import { n as Be } from "./time-DOD6oyhP.js";
import { n as Ve, r as He, t as Ue } from "./ListFilterSummary-DZ46yAOW.js";
import { n as We, t as Ge } from "./ColumnResizer-DyQYHpdY.js";
import { t as Ke } from "./TableState-Cu7jYcl_.js";
import { C as qe, E as Je, O as Ye, S as Xe, T as Ze, _ as Qe, c as $e, d as et, f as tt, g as nt, l as rt, o as it, p as at, s as ot, v as st, w as ct, x as lt } from "./PopoverTrigger-1TvoLytg.js";
import { t as ut } from "./ListPagination-CsTmungi.js";
import { t as dt } from "./ListToolbar-Bu74qPgN.js";
import { t as ft } from "./toast-T1KNFB7d.js";
import { n as pt } from "./client-B5R_MNgP.js";
// src/features/tasks/detail/useTaskDetail.ts
var mt = (e) => e instanceof Error ? e.message : "读取失败，请重试";
function ht(e = re, t = () => {}) {
	let n = I(!1), r = I(!0), i = I(null), a = I(null), o = te(null), s = te(null), c = te([]), l = te([]), d = I("events"), f = I(null), p = I(""), m = I(""), h = I(""), g = I(""), _ = I(!1), v = I(!1), y = I(!1), b = I(null), x = I(null), S = I("tail"), C = I("tail"), w = I(!1), T = I(!1), E = I(!1), D = I(!1), O = I(!0), ee = j(() => o.value?.runs || []), k = j(() => ee.value.find((e) => Le(e.id, a.value))), A = 0, M = 0, N = 0, P = 0, ne = !1, F = !1, L = !1, R = !1, z = null, B = null, ie = null, V = null, ae = null, oe, se = new AbortController(), ce = !1;
	function H() {
		oe !== void 0 && clearTimeout(oe), oe = void 0;
	}
	function le() {
		A += 1, se.abort(), se = new AbortController(), ae = null, ne = F = !1, L = R = !1, z = B = null, _.value = v.value = y.value = !1, H();
	}
	let U = (e) => e === A && n.value, ue = () => n.value && r.value && !!i.value;
	function G() {
		H(), ue() && (!o.value || W(o.value)) && (oe = setTimeout(() => void pe(!0), 2e3));
	}
	function K() {
		M += 1, N += 1, ne = F = !1, L = R = !1, z = B = null, ie = V = null, v.value = y.value = !1, s.value = null, m.value = h.value = g.value = "", c.value = [], l.value = [], b.value = x.value = null, w.value = T.value = E.value = D.value = !1, S.value = C.value = "tail", O.value = !0;
	}
	function de(t = "incremental", n = !1) {
		if (!ue() || !a.value || !i.value) return;
		if (t === "incremental" && ne) return L ? (n || (v.value = !0), z || Promise.resolve()) : void 0;
		if (t === "incremental" && S.value === "start" && T.value || t === "next" && !T.value) return;
		let r = A, o = ++M, s = t === "tail" || t === "start" || b.value === null, l = {
			limit: 500,
			...t === "start" ? { after_id: 0 } : t !== "tail" && b.value !== null ? { after_id: b.value } : {}
		};
		return ne = !0, L = n, n || (v.value = !0), z = (async () => {
			try {
				let n = await e.events(i.value, a.value, l, se.signal);
				if (!U(r) || o !== M) return;
				c.value = s ? n.items : we(c.value, n.items), b.value = n.next_after_id, ie = a.value, (t === "tail" || t === "start") && (S.value = t), s && S.value === "tail" ? (w.value = n.has_more, T.value = !1) : (T.value = n.has_more, S.value === "start" && (w.value = !1)), h.value = "";
			} catch (e) {
				U(r) && o === M && (h.value = mt(e));
			} finally {
				U(r) && o === M && (ne = !1, L = !1, z = null, v.value = !1);
			}
		})(), z;
	}
	function q(t = "incremental", n = !1) {
		if (!ue() || !a.value || !i.value) return;
		if (t === "incremental" && F) return R ? (n || (y.value = !0), B || Promise.resolve()) : void 0;
		if (t === "incremental" && C.value === "start" && D.value || t === "next" && !D.value) return;
		let r = A, o = ++N, s = t === "tail" || t === "start" || x.value === null, c = {
			limit: 500,
			...t === "start" ? { cursor: 0 } : t !== "tail" && x.value !== null ? { cursor: x.value } : {}
		};
		return F = !0, R = n, n || (y.value = !0), B = (async () => {
			try {
				let n = await e.logs(i.value, a.value, c, se.signal);
				if (!U(r) || o !== N) return;
				l.value = s ? n.items : [...l.value, ...n.items], x.value = n.next_cursor, V = a.value, (t === "tail" || t === "start") && (C.value = t), D.value = n.has_more, E.value = C.value === "tail" && n.available, O.value = n.available, g.value = "";
			} catch (e) {
				U(r) && o === N && (g.value = mt(e));
			} finally {
				U(r) && o === N && (F = !1, R = !1, B = null, y.value = !1);
			}
		})(), B;
	}
	async function J(t) {
		if (i.value && a.value) try {
			let n = await e.progress(i.value, a.value, se.signal);
			if (!U(t)) return;
			s.value = n.progress, m.value = "";
		} catch (e) {
			U(t) && (m.value = mt(e));
		}
	}
	function fe() {
		return pe(!1);
	}
	function pe(e) {
		if (!ue() || !i.value) return Promise.resolve();
		if (e && o.value || (_.value = !0), ae) return ae;
		let t = A, n = ++P;
		return ae = Y(t, n, e).finally(() => {
			U(t) && n === P && (ae = null, _.value = !1, G());
		}), ae;
	}
	async function Y(n, r, s) {
		if (i.value) {
			H();
			try {
				let c = await e.detail(i.value, se.signal);
				if (!U(n) || r !== P) return;
				o.value = c.task;
				let l = c.task.runs || [];
				if (a.value && !l.some((e) => Le(e.id, a.value))) {
					K(), p.value = `所选运行 #${a.value} 不存在或已不可用，请选择其他运行。`;
					return;
				}
				let u = a.value || c.task.last_run_id || l.at(-1)?.id || null, f = l.some((e) => Le(e.id, u)) ? u : l.at(-1)?.id || null;
				if (f !== a.value && (K(), a.value = f), p.value = "", a.value) {
					let e = s && Le(ie, a.value), t = s && Le(V, a.value);
					await Promise.allSettled([
						J(n),
						de("incremental", e),
						...d.value === "logs" ? [q("incremental", t)] : []
					]);
				}
				if (!U(n)) return;
				!W(c.task) && !ce && (ce = !0, t());
			} catch (e) {
				U(n) && (p.value = mt(e));
			}
		}
	}
	function me(e, t, r) {
		return le(), n.value = !0, i.value = Ie(e), a.value = Re(t), o.value = null, p.value = "", d.value = "events", f.value = r || null, ce = !1, K(), fe();
	}
	function X() {
		n.value = !1, le();
	}
	function he(e) {
		if (e = Ie(e), !Le(e, a.value)) return le(), a.value = e, f.value = null, K(), fe();
	}
	function ge(e) {
		if (d.value = e, e === "logs") return q();
	}
	function _e(e) {
		r.value !== e && (r.value = e, e ? n.value && pe(!0) : le());
	}
	return u(X), {
		opened: n,
		taskId: i,
		runId: a,
		task: o,
		runs: ee,
		selectedRun: k,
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
		eventsEarlier: w,
		eventsMore: T,
		logsEarlier: E,
		logsMore: D,
		logsAvailable: O,
		open: me,
		close: X,
		selectRun: he,
		selectTab: ge,
		setVisible: _e,
		refresh: fe,
		loadEvents: de,
		loadLogs: q
	};
}
// src/features/tasks/detail/TaskFailure.vue?vue&type=script&setup=true&lang.ts
var gt = {
	key: 1,
	class: "tc-progress-failure tc-task-failure"
}, _t = { key: 0 }, vt = { key: 1 }, yt = {
	key: 2,
	class: "tc-failure-secondary"
}, bt = { key: 3 }, xt = { key: 0 }, St = { key: 1 }, Ct = { key: 2 }, wt = /* @__PURE__ */ n({
	__name: "TaskFailure",
	props: {
		failure: {},
		execution: {},
		status: {},
		suppressInferredFailure: { type: Boolean }
	},
	emits: ["child"],
	setup(e, { emit: t }) {
		let n = e, i = t, a = j(() => n.failure && je(n.failure) ? n.failure : null), o = j(() => n.suppressInferredFailure && a.value ? null : n.failure), c = (e) => Z(e).replace(/\s+/g, " ").trim(), l = j(() => {
			let e = a.value, t = n.execution;
			if (!n.suppressInferredFailure || !e || !t) return !1;
			let r = c(e.message), i = c(t.error_message), o = c(e.error_info?.display_code || e.error_info?.code), s = c(t.error_info?.display_code || t.error_info?.code);
			if (!(/^SYS-DIAG-/i.test(s) || /_diagnostics_missing$/.test(s)) || !o || o !== s) return !1;
			let l = c(e.error_info?.cause_summary || e.error_info?.summary), u = c(t.error_info?.cause_summary || t.error_info?.summary);
			return l && u && l !== u ? !1 : !i || !!r && i === r;
		}), u = j(() => l.value ? null : n.execution), d = j(() => !!(u.value?.error_message || u.value?.error_info)), f = j(() => (o.value?.country_failures || []).filter((e) => Z(e.country).trim())), p = j(() => {
			let e = o.value;
			return e ? f.value.length && !e.error_info?.auto_refresh_at_failed ? `${f.value.length} 个国家查询失败，展开查看具体原因` : ge(e) : "";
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
			if (!r && !i && n && !m.includes(n) && n !== t) return G("stage", n);
			let a = e.label ? G("stage", e.label) || e.label : e.step_id ? G("stage", e.step_id) : "阶段记录缺失", s = r ? t && !m.includes(t) && t !== "refresh_token" ? t : n : t, c = s && !m.includes(s) && !(r && [
				"refresh_token",
				"plan_check",
				"plan_request",
				"extract_link",
				"extraction"
			].includes(s)) ? G("stage", s) : "";
			return c && c !== a ? `${a} · ${c}` : a;
		}), g = j(() => d.value ? Se(u.value?.error_info, u.value?.error_message) : ""), v = j(() => {
			if (!o.value || !d.value) return !1;
			let e = o.value, t = e.error_info, r = u.value?.error_info, i = c(e.message), a = c(u.value?.error_message);
			if (i && a && i !== a) return !1;
			if (t?.cause_summary && r?.cause_summary) return c(t.cause_summary) === c(r.cause_summary);
			if (i && a) return i === a;
			let s = c(t?.cause_summary || t?.summary || e.message);
			return !!s && s === c(r?.cause_summary || r?.summary || n.execution?.error_message);
		}), y = j(() => ({
			...o.value ? { failure: o.value } : {},
			...d.value ? { execution: {
				error_message: u.value?.error_message,
				error_info: u.value?.error_info
			} } : {}
		}));
		return (t, n) => e.execution?.diagnostic_state === "ready" || e.execution?.diagnostic_state === "stale" ? (r(), E(Ae, {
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
		])) : o.value || d.value ? (r(), R("details", gt, [
			D("summary", null, [
				o.value ? (r(), R("strong", _t, P(x(je)(o.value) ? "历史失败位置" : "失败位置") + "：" + P(h.value), 1)) : (r(), R("strong", vt, "执行失败")),
				D("span", null, P(p.value || g.value), 1),
				o.value && d.value && !v.value ? (r(), R("span", yt, "执行错误：" + P(g.value), 1)) : _("", !0),
				u.value?.error_info?.display_code ? (r(), R("small", bt, P(u.value.error_info.display_code), 1)) : _("", !0)
			]),
			f.value.length ? (r(), R("ul", xt, [(r(!0), R(S, null, s(f.value, (e, t) => (r(), R("li", { key: t }, P(e.country) + "：" + P(e.summary || "诊断记录不完整"), 1))), 128))])) : _("", !0),
			o.value?.event_id ? (r(), R("p", St, "关联事件 " + P(o.value.event_id), 1)) : _("", !0),
			o.value?.reconcile_required || ["request_unknown", "attention_required"].includes(x(Z)(e.status)) ? (r(), R("p", Ct, "原请求证据已保留")) : _("", !0),
			D("pre", null, P(JSON.stringify(y.value, null, 2)), 1)
		])) : _("", !0);
	}
}), Tt = {
	class: "tc-team-child-tasks",
	"aria-label": "Team 子任务执行列表"
}, Et = { class: "tc-team-child-tasks__heading" }, Dt = {
	key: 0,
	class: "tc-detail-muted"
}, Ot = {
	key: 1,
	class: "tc-detail-muted"
}, kt = {
	key: 2,
	class: "tc-detail-muted"
}, At = {
	key: 3,
	class: "tc-team-child-task-list"
}, jt = { class: "tc-team-child-task__main" }, Mt = { class: "tc-team-child-task__id" }, Nt = { class: "tc-team-child-task__facts" }, Pt = { key: 0 }, Ft = [
	"disabled",
	"title",
	"aria-label",
	"onClick"
], It = {
	key: 0,
	class: "tc-team-child-task__unavailable"
}, Lt = /* @__PURE__ */ n({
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
		})), o = j(() => Z(n.parentStatus).toLowerCase()), c = j(() => [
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
			].includes(Z(e.status).toLowerCase())), t = Z(e?.current_stage).toLowerCase();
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
		].includes(Z(e.status).toLowerCase())) ? l.value : o.value === "running" || o.value === "queued" || o.value === "pending" ? "执行中" : Y(o.value)), d = j(() => Y(o.value));
		function f(e) {
			return Z(e.label).trim() || (e.task_type === "team_invite" ? "发送邀请" : e.task_type === "team_accept" ? "成员认证、接受邀请与保存" : G("task_type", e.task_type));
		}
		function p(e) {
			let t = Z(e.current_stage_label).trim();
			if (t) return t;
			let n = Z(e.current_stage).trim();
			return n ? G("stage", n) : "—";
		}
		function m(e) {
			if (e.duration_ms != null && Number.isFinite(Number(e.duration_ms))) return xe(e.duration_ms);
			let t = Date.parse(Z(e.started_at)), n = Date.parse(Z(e.completed_at));
			return Number.isFinite(t) && Number.isFinite(n) && n >= t ? xe(n - t) : "—";
		}
		function h(e) {
			let t = ye(e.error_info), n = Object.keys(t).length ? ze(t) : "", r = Z(e.error_message).trim();
			return n && n !== "原因未分类" ? [n, r].filter(Boolean).join(" · ") : r;
		}
		function g(e) {
			return e.available !== !1 && e.task_id != null && e.run_id != null;
		}
		function v(e) {
			return g(e) ? Y(e.status) : "记录不可用";
		}
		function y(e) {
			e.available !== !1 && e.task_id != null && e.run_id != null && i("child", e.task_id, e.run_id);
		}
		return (e, t) => (r(), R("div", Tt, [D("div", Et, [D("strong", null, P(u.value), 1), D("small", null, "整体状态：" + P(d.value), 1)]), !a.value.length && !c.value ? (r(), R("p", Dt, "等待子任务创建")) : !a.value.length && o.value === "success" ? (r(), R("p", Ot, "本次无独立子任务")) : a.value.length ? (r(), R("ul", At, [(r(!0), R(S, null, s(a.value, (e, n) => (r(), R("li", {
			key: `${String(e.task_type || "child")}:${String(e.task_id ?? "missing-task")}:${String(e.run_id ?? "missing-run")}:${n}`,
			class: L(["tc-team-child-task", `tc-team-child-task--${g(e) ? x(ue)(e.status) : "neutral"}`])
		}, [
			D("div", jt, [D("strong", null, P(f(e)), 1), D("span", Mt, [z(P(e.task_id == null ? "任务编号缺失" : `任务 #${e.task_id}`), 1), e.run_id == null ? (r(), R(S, { key: 1 }, [z(" · 运行编号缺失")], 64)) : (r(), R(S, { key: 0 }, [z(" · 运行 #" + P(e.run_id), 1)], 64))])]),
			D("span", { class: L(["tc-team-child-task__status", `tc-team-child-task__status--${g(e) ? x(ue)(e.status) : "neutral"}`]) }, P(v(e)), 3),
			D("dl", Nt, [
				D("div", null, [t[0] ||= D("dt", null, "当前阶段", -1), D("dd", null, P(p(e)), 1)]),
				D("div", null, [t[1] ||= D("dt", null, "耗时", -1), D("dd", null, P(m(e)), 1)]),
				h(e) ? (r(), R("div", Pt, [t[2] ||= D("dt", null, "失败原因", -1), D("dd", null, P(h(e)), 1)])) : _("", !0)
			]),
			D("button", {
				type: "button",
				disabled: !g(e),
				title: g(e) ? "查看详情" : "子任务记录不可用",
				"aria-label": g(e) ? `查看${f(e)}详情` : "子任务记录不可用",
				onClick: (t) => y(e)
			}, "查看详情", 8, Ft),
			g(e) ? _("", !0) : (r(), R("small", It, "子任务记录不可用"))
		], 2))), 128))])) : (r(), R("p", kt, "本次未创建独立子任务"))]));
	}
}), Rt = {
	key: 0,
	class: "tc-progress",
	"aria-label": "执行进度"
}, zt = { class: "tc-progress-heading" }, Bt = ["data-step-count"], Vt = [
	"aria-pressed",
	"title",
	"onClick"
], Ht = { class: "tc-step-meta" }, Ut = { key: 0 }, Wt = {
	key: 0,
	class: "tc-step-deps"
}, Gt = ["aria-label", "onClick"], Kt = {
	key: 1,
	class: "tc-detail-muted"
}, qt = {
	key: 2,
	class: "tc-flow-relations"
}, Jt = { class: "tc-flow-relations__count" }, Yt = { class: "tc-flow-relations__panel" }, Xt = { class: "tc-flow-relations__hint" }, Zt = { class: "tc-flow-relations__grid" }, Qt = { class: "tc-flow-relation__head" }, $t = { class: "tc-flow-relation__status" }, en = {
	key: 2,
	class: "tc-child-tasks"
}, tn = ["onClick"], nn = { id: "tc-step-title" }, rn = { class: "tc-step-dialog-body" }, an = /* @__PURE__ */ n({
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
		let i = e, o = n, c = j(() => i.taskType === "team_join" || ["team_member_roles", "team_member_leave"].includes(i.taskType || "") && i.progress?.outcome?.is_coordinator === !0), l = j(() => i.progress?.main_steps || []), u = j(() => ke(i.progress?.main_steps)), d = j(() => {
			let e = u.value.length;
			return e <= 1 ? 1 : e === 2 ? 2 : e === 3 ? 3 : e === 4 ? 4 : e === 5 ? 5 : e === 6 ? 3 : e <= 8 ? 4 : 5;
		}), p = I(null), m = j(() => l.value.find((e) => X(e) === p.value)), h = I(), g = null, v = j(() => Me(i.progress?.outcome?.child_tasks).flatMap((e) => {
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
		})), y = j(() => i.progress?.outcome?.child_tasks || []), b = j(() => y.value.some((e) => e.available === !0 && e.task_id != null && e.run_id != null)), C = j(() => {
			let e = ye(i.progress?.debug_pause);
			if (e.state === "paused") return `调试暂停 · 等待结束调试${e.paused_at ? ` · ${Be(Z(e.paused_at))}` : ""}`;
			let t = i.progress?.current;
			if (!t) return "执行阶段";
			let n = t, r = l.value.find((e) => X(e) === Z(n.step_id)), a = r ? Ne(r) : "", o = Z(n.label || n.step_id), s = Z(n.state).toLowerCase();
			if (s === "success" || s === "skipped") {
				let e = Z(n.next_label);
				return e ? `当前：已完成${o} · 正在进入${e}` : `当前：已完成${o} · 正在进入下一阶段`;
			}
			let c = Z(n.child_label);
			if (a && c && a !== c) return `当前：${a} · ${c}`;
			let u = c && c !== o ? ` · ${c}` : "";
			return `当前：${o || "执行中"}${u}`;
		}), w = j(() => i.progress?.source === "legacy_derived" ? "历史记录还原" : i.progress?.source === "insufficient_evidence" ? "无细分阶段记录" : "按实际执行顺序与依赖排列");
		function O(e) {
			return [
				Ne(e),
				Ee(e),
				...me(e),
				e.reason || e.message,
				"点击筛选事件和日志"
			].filter(Boolean).join(" · ");
		}
		function k(e) {
			return X(e) === i.filter || !!(i.filter && e.raw_stages?.includes(i.filter));
		}
		async function M(e) {
			g = document.activeElement instanceof HTMLElement ? document.activeElement : null, p.value = X(e), await t(), h.value?.open || h.value?.showModal();
		}
		function N() {
			h.value?.close(), p.value = null, g?.isConnected && g.focus({ preventScroll: !0 }), g = null;
		}
		function te(e) {
			let t = h.value?.querySelector(".tc-step-dialog-body");
			!t || e.ctrlKey || e.shiftKey || !e.deltaY || t.contains(e.target) || t.scrollHeight <= t.clientHeight || (e.preventDefault(), t.scrollTop += e.deltaY * (e.deltaMode === 1 ? 16 : e.deltaMode === 2 ? t.clientHeight : 1));
		}
		return a(() => [i.context, i.active], N), ee(() => h.value?.close()), (t, n) => e.progress ? (r(), R("section", Rt, [
			c.value ? (r(), E(Lt, {
				key: 0,
				children: y.value,
				"parent-status": e.progress.outcome.status,
				onChild: n[0] ||= (e, t) => o("child", e, t)
			}, null, 8, ["children", "parent-status"])) : (r(), R(S, { key: 1 }, [
				D("div", zt, [D("strong", null, P(C.value), 1), D("small", null, P(w.value), 1)]),
				u.value.length ? (r(), R("ul", {
					key: 0,
					class: "tc-progress-track",
					"data-step-count": u.value.length,
					style: T({ "--tc-step-cols": String(d.value) }),
					"aria-label": "执行阶段，排列不代表固定顺序"
				}, [(r(!0), R(S, null, s(u.value, (e) => (r(), R("li", {
					key: x(X)(e),
					class: L([
						"tc-step",
						`tc-step--${x(J)(e)}`,
						{ "tc-step--selected": k(e) }
					])
				}, [D("button", {
					type: "button",
					class: "tc-step-select",
					"aria-pressed": k(e),
					title: O(e),
					onClick: (t) => o("filter", k(e) ? null : x(X)(e))
				}, [
					n[4] ||= D("span", {
						class: "tc-step-dot",
						"aria-hidden": "true"
					}, null, -1),
					D("strong", null, P(x(Ne)(e)), 1),
					D("span", Ht, [
						z(P(x(Ee)(e)), 1),
						x(Pe)(e) == null ? _("", !0) : (r(), R("small", Ut, " · " + P(x(xe)(x(Pe)(e))), 1)),
						(r(!0), R(S, null, s(x(me)(e), (e) => (r(), R("small", { key: e }, " · " + P(e), 1))), 128))
					]),
					x(be)(e, l.value).length ? (r(), R("span", Wt, [(r(!0), R(S, null, s(x(be)(e, l.value), (e) => (r(), R("em", {
						key: e,
						class: "tc-step-dep-chip"
					}, P(e), 1))), 128))])) : _("", !0)
				], 8, Vt), D("button", {
					type: "button",
					class: "tc-step-inspect",
					"aria-label": `查看${x(Ne)(e)}的时间、阶段事件与子步骤`,
					title: "查看阶段关系与证据",
					"aria-haspopup": "dialog",
					onClick: (t) => M(e)
				}, [...n[5] ||= [D("svg", {
					viewBox: "0 0 16 16",
					width: "14",
					height: "14",
					"aria-hidden": "true"
				}, [D("circle", {
					cx: "8",
					cy: "8",
					r: "5.5",
					fill: "none",
					stroke: "currentColor"
				}), D("path", {
					d: "M8 7v4M8 4.5v1",
					stroke: "currentColor",
					"stroke-width": "1.5"
				})], -1)]], 8, Gt)], 2))), 128))], 12, Bt)) : (r(), R("p", Kt, "此运行没有完整步骤快照，可继续查看事件、日志和诊断资源。")),
				l.value.length ? (r(), R("details", qt, [D("summary", null, [n[6] ||= D("span", { class: "tc-flow-relations__title" }, "依赖与完整阶段记录", -1), D("span", Jt, P(l.value.length) + " 个阶段", 1)]), D("div", Yt, [D("p", Xt, P(e.progress.structure?.parallelism === "explicit" ? "并行分组来自执行记录；依赖关系单独显示。" : "已记录的阶段按首次出现时间排列；未记录的并行关系不作推断。"), 1), D("div", Zt, [(r(!0), R(S, null, s(l.value, (e) => (r(), R("div", {
					key: x(X)(e),
					class: "tc-flow-relation"
				}, [D("div", Qt, [D("strong", null, P(x(Ne)(e)), 1), D("span", $t, P(x(Ee)(e)), 1)]), f(Oe, {
					step: e,
					siblings: l.value
				}, null, 8, ["step", "siblings"])]))), 128))])])])) : _("", !0)
			], 64)),
			f(wt, {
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
			!c.value && v.value.length ? (r(), R("div", en, [n[7] ||= D("strong", null, "独立子任务", -1), (r(!0), R(S, null, s(v.value, (e) => (r(), R("button", {
				key: e.task_id,
				type: "button",
				onClick: (t) => o("child", e.task_id, e.run_id)
			}, P(x(G)("task_type", x(Z)(e.task_type))) + " #" + P(e.task_id) + " · " + P(x(Y)(e.status)), 9, tn))), 128))])) : _("", !0),
			D("dialog", {
				ref_key: "inspector",
				ref: h,
				class: "tc-step-dialog",
				"aria-labelledby": "tc-step-title",
				onCancel: A(N, ["prevent"]),
				onClose: n[2] ||= (e) => p.value = null,
				onWheel: A(te, ["stop"]),
				onClick: n[3] ||= (e) => {
					e.target === h.value && N();
				}
			}, [D("header", null, [D("h3", nn, P(m.value ? x(Ne)(m.value) : "步骤详情"), 1), D("button", {
				type: "button",
				autofocus: "",
				onClick: N
			}, "关闭")]), D("div", rn, [m.value ? (r(), E(Te, {
				key: 0,
				step: m.value,
				siblings: l.value
			}, null, 8, ["step", "siblings"])) : _("", !0)])], 544)
		])) : _("", !0);
	}
}), on = { class: "tc-detail-header" }, sn = { id: "tc-detail-title" }, cn = { key: 0 }, ln = ["title"], un = {
	key: 1,
	class: "tc-detail-run"
}, dn = ["value", "disabled"], fn = ["value"], pn = {
	key: 1,
	value: ""
}, mn = ["value"], hn = { class: "tc-detail-header-actions" }, gn = ["disabled"], _n = {
	key: 0,
	class: "tc-detail-error",
	role: "alert"
}, vn = { key: 0 }, yn = ["disabled"], bn = {
	key: 1,
	class: "tc-detail-empty",
	role: "status"
}, xn = {
	key: 0,
	class: "tc-detail-notice"
}, Sn = {
	key: 1,
	class: "tc-detail-notice"
}, Cn = {
	key: 3,
	class: "tc-detail-error",
	role: "status"
}, wn = { class: "tc-detail-view-toolbar" }, Tn = [
	"id",
	"data-detail-tab",
	"aria-selected",
	"aria-controls",
	"tabindex",
	"onClick"
], En = {
	key: 0,
	class: "tc-detail-read-toolbar"
}, Dn = ["aria-pressed", "disabled"], On = ["aria-pressed", "disabled"], kn = {
	id: "tc-detail-panel-events",
	role: "tabpanel",
	"aria-labelledby": "tc-detail-tab-events",
	tabindex: "0"
}, An = {
	key: 0,
	class: "tc-detail-error",
	role: "alert"
}, jn = ["disabled"], Mn = {
	key: 1,
	class: "tc-detail-notice"
}, Nn = {
	key: 2,
	class: "tc-detail-empty",
	role: "status"
}, Pn = { class: "tc-event-meta" }, Fn = ["data-level"], In = { class: "tc-event-stage" }, Ln = {
	key: 0,
	class: "tc-event-step"
}, Rn = ["data-state"], zn = { class: "tc-event-id" }, Bn = {
	key: 0,
	class: "tc-technical"
}, Vn = ["disabled"], Hn = {
	id: "tc-detail-panel-logs",
	role: "tabpanel",
	"aria-labelledby": "tc-detail-tab-logs",
	tabindex: "0"
}, Un = {
	key: 0,
	class: "tc-detail-error",
	role: "alert"
}, Wn = ["disabled"], Gn = {
	key: 1,
	class: "tc-detail-notice"
}, Kn = {
	key: 2,
	class: "tc-detail-empty",
	role: "status"
}, qn = ["data-level"], Jn = { class: "tc-event-meta" }, Yn = ["data-level"], Xn = { class: "tc-log-stage" }, Zn = {
	key: 0,
	class: "tc-technical"
}, Qn = ["disabled"], $n = {
	id: "tc-detail-panel-artifacts",
	role: "tabpanel",
	"aria-labelledby": "tc-detail-tab-artifacts",
	tabindex: "0"
}, er = {
	key: 0,
	class: "tc-artifact"
}, tr = { key: 0 }, nr = { class: "tc-artifact-links" }, rr = ["href"], ir = ["href"], ar = ["href"], or = {
	key: 1,
	class: "tc-detail-empty"
}, sr = {
	key: 2,
	class: "tc-technical"
}, cr = { class: "tc-detail-footer" }, lr = {
	key: 1,
	role: "status"
}, ur = /* @__PURE__ */ n({
	__name: "TaskDetail",
	emits: ["close", "refresh"],
	setup(e, { expose: n, emit: i }) {
		let l = i, u = ht(void 0, () => l("refresh")), { opened: d, taskId: p, runId: m, task: h, runs: g, selectedRun: v, progress: y, events: b, logs: C, tab: T, stepFilter: O, error: k, progressError: M, eventsError: N, logsError: te, loading: F, eventsLoading: re, logsLoading: B, eventsMode: ie, logsMode: V, eventsEarlier: ae, eventsMore: se, logsEarlier: ce, logsMore: H, logsAvailable: le } = u, U = I(), W = I(), K = I(0), de = Intl.DateTimeFormat().resolvedOptions().timeZone, q = [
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
		], J = j(() => y.value?.main_steps || []), pe = j(() => J.value.find((e) => X(e) === O.value || !!(O.value && e.raw_stages?.includes(O.value)))), me = j(() => ve(b.value.filter((e) => _e(e, O.value, J.value)))), ge = j(() => C.value.filter((e) => _e(e, O.value, J.value, !0))), be = j(() => me.value.map((e) => {
			let t = Ce(e), n = De(e.detail);
			return {
				event: e,
				state: t,
				timestamp: Be(e.created_at),
				stageLabel: e.stage_label || G("stage", e.stage),
				association: Me(e),
				stateLabel: t ? Y(t) : "记录",
				detailJson: n ? JSON.stringify(n, null, 2) : null
			};
		})), Se = j(() => ge.value.map((e) => {
			let t = De(e.fields);
			return {
				item: e,
				timestamp: e.ts ? Be(e.ts) : "时间缺失",
				detailJson: t ? JSON.stringify(t, null, 2) : null
			};
		})), we = j(() => m.value ? v.value : h.value), Te = j(() => h.value?.email_snapshot || h.value?.email || (h.value?.account_id ? `账号 #${h.value.account_id}` : h.value?.target_id || "执行记录与诊断")), Ee = j(() => (h.value?.resources || []).filter((e) => !m.value || Le(e.run_id, m.value))), Oe = j(() => v.value?.debug_artifacts), ke = j(() => ye(v.value?.debug_pause || y.value?.debug_pause)), Ae = null, je = !1;
		function Me(e) {
			let t = ye(e.detail), n = Z(e.main_step_id || t.main_step_id), r = Z(e.raw_stage || t.raw_stage || e.stage), i = J.value.filter((e) => n ? X(e) === n : e.raw_stages?.includes(r));
			if (i.length !== 1) {
				let t = Z(e.event_id || e.id);
				if (t) {
					let e = J.value.filter((e) => oe(e.event_ids).includes(t));
					e.length === 1 && (i = e);
				}
			}
			if (i.length !== 1 && (r === "nested_live_check" || (r === "remote_request" || r === "reconcile") && Z(t.action) === "token_refresh")) {
				let e = J.value.find((e) => X(e) === "refresh_token") || J.value.find((e) => X(e) === "access_token") || J.value.find((e) => X(e) === "authenticate");
				if (e) return Ne(e);
			}
			return i.length !== 1 && (r === "queued" || Z(e.event_type).startsWith("run.")) ? "运行状态" : i.length === 1 ? Ne(i[0]) : "未关联步骤";
		}
		function Pe() {
			d.value && (u.close(), Ae?.isConnected && Ae.focus({ preventScroll: !0 }), Ae = null, l("close"));
		}
		function Fe() {
			U.value?.close(), Pe();
		}
		async function Ie(e, n, r) {
			d.value || (Ae = document.activeElement instanceof HTMLElement ? document.activeElement : null), K.value = 0, u.setVisible(!document.hidden);
			let i = u.open(e, n, r);
			return await t(), !U.value?.open && d.value && U.value?.showModal(), i;
		}
		function Re(e) {
			u.setVisible(e);
		}
		function ze() {
			Re(!document.hidden);
		}
		function Ve(e) {
			K.value = 0, u.selectRun(e.target.value);
		}
		async function He(e) {
			K.value = 0, await u.selectTab(e), await t(), W.value && (W.value.scrollTop = 0);
		}
		function Ue(e) {
			if (![
				"ArrowLeft",
				"ArrowRight",
				"Home",
				"End"
			].includes(e.key)) return;
			let t = q.findIndex((e) => e.id === T.value), n = e.key === "Home" ? 0 : e.key === "End" ? q.length - 1 : (t + (e.key === "ArrowRight" ? 1 : -1) + q.length) % q.length;
			e.preventDefault(), He(q[n].id), e.currentTarget.querySelector(`[data-detail-tab="${q[n].id}"]`)?.focus();
		}
		async function We(e) {
			je = !0, T.value === "events" ? await u.loadEvents(e) : await u.loadLogs(e), await t(), W.value && e !== "next" && (W.value.scrollTop = e === "tail" ? W.value.scrollHeight : 0), K.value = 0, je = !1;
		}
		function Ge() {
			W.value && (W.value.scrollTop = W.value.scrollHeight), K.value = 0;
		}
		function Ke(e) {
			let t = W.value;
			U.value && U.value.scrollHeight > U.value.clientHeight + 1 || e.defaultPrevented || e.target instanceof Element && e.target.closest(".tc-step-dialog") || !t || e.ctrlKey || e.shiftKey || t.contains(e.target) || !e.deltaY || t.scrollHeight <= t.clientHeight || (e.preventDefault(), t.scrollTop += e.deltaY * (e.deltaMode === 1 ? 16 : e.deltaMode === 2 ? t.clientHeight : 1));
		}
		return a([b, C], async ([e, n], [r, i]) => {
			if (je) return;
			let a = W.value, o = !a || a.scrollTop + a.clientHeight >= a.scrollHeight - 40, s = T.value === "events" ? e.length - r.length : T.value === "logs" ? n.length - i.length : 0;
			s <= 0 || (await t(), o ? Ge() : K.value += s);
		}), a(O, () => {
			K.value = 0, W.value && (W.value.scrollTop = 0);
		}), c(() => {
			ze(), document.addEventListener("visibilitychange", ze);
		}), ee(() => {
			document.removeEventListener("visibilitychange", ze), U.value?.close();
		}), n({
			open: Ie,
			close: Fe,
			setVisible: Re
		}), (e, t) => (r(), E(w, { to: "body" }, [D("dialog", {
			ref_key: "dialog",
			ref: U,
			class: "tc-detail-dialog",
			"aria-labelledby": "tc-detail-title",
			onCancel: A(Fe, ["prevent"]),
			onClose: Pe,
			onWheel: Ke
		}, [
			D("header", on, [
				D("h2", sn, [z("任务 #" + P(x(p)) + " ", 1), x(h) ? (r(), R("span", cn, P(x(G)("task_type", x(h).task_type)), 1)) : _("", !0)]),
				D("span", {
					class: "tc-detail-target",
					title: String(Te.value),
					tabindex: "0"
				}, P(Te.value), 9, ln),
				we.value ? (r(), R("div", {
					key: 0,
					class: L(["tc-detail-status", `tc-detail-status--${x(ue)(we.value.status)}`])
				}, [D("strong", null, P(x(G)("status", we.value.status)), 1), D("span", null, "耗时 " + P(x(xe)(we.value.duration_ms)), 1)], 2)) : _("", !0),
				x(h) ? (r(), R("label", un, [t[10] ||= D("span", null, "运行", -1), D("select", {
					value: x(m) || "",
					"aria-label": "选择执行实例",
					disabled: x(g).length < 2 && (!x(m) || !!x(v)),
					onChange: Ve
				}, [x(m) && !x(v) ? (r(), R("option", {
					key: 0,
					value: x(m),
					disabled: ""
				}, "运行 #" + P(x(m)) + " 不可用", 9, fn)) : x(g).length ? _("", !0) : (r(), R("option", pn, "暂无运行")), (r(!0), R(S, null, s(x(g), (e) => (r(), R("option", {
					key: e.id,
					value: e.id
				}, "第 " + P(e.run_no || "—") + " 次 · " + P(x(G)("status", e.status)), 9, mn))), 128))], 40, dn)])) : _("", !0),
				D("div", hn, [D("button", {
					type: "button",
					class: "ui-refresh-button",
					disabled: x(F),
					onClick: t[0] ||= (...e) => x(u).refresh && x(u).refresh(...e)
				}, P(x(F) ? "刷新中…" : "刷新"), 9, gn), D("button", {
					type: "button",
					autofocus: "",
					"aria-label": "关闭任务详情",
					onClick: Fe
				}, "关闭")])
			]),
			x(k) ? (r(), R("div", _n, [
				z("读取任务失败：" + P(x(k)), 1),
				x(h) ? (r(), R("span", vn, "。保留上次已读取的记录。")) : _("", !0),
				D("button", {
					type: "button",
					disabled: x(F),
					onClick: t[1] ||= (...e) => x(u).refresh && x(u).refresh(...e)
				}, "重试", 8, yn)
			])) : _("", !0),
			x(F) && !x(h) ? (r(), R("div", bn, "正在读取任务详情…")) : _("", !0),
			x(h) ? (r(), R(S, { key: 2 }, [
				we.value?.status === "queued" ? (r(), R("p", xn, P(x(fe)(we.value)), 1)) : _("", !0),
				ke.value.state === "paused" ? (r(), R("p", Sn, [t[11] ||= z("调试暂停，等待结束调试。", -1), ke.value.hold_until ? (r(), R(S, { key: 0 }, [z("保留至 " + P(x(Be)(ke.value.hold_until)) + "。", 1)], 64)) : _("", !0)])) : _("", !0),
				x(y) ? _("", !0) : (r(), E(wt, {
					key: 2,
					execution: we.value,
					status: we.value?.status,
					onChild: Ie
				}, null, 8, ["execution", "status"])),
				f(an, {
					progress: x(y),
					"task-type": x(h)?.task_type,
					execution: we.value,
					filter: x(O),
					active: x(d),
					context: `${x(p)}:${x(m)}`,
					onFilter: t[2] ||= (e) => O.value = e,
					onChild: Ie
				}, null, 8, [
					"progress",
					"task-type",
					"execution",
					"filter",
					"active",
					"context"
				]),
				x(M) ? (r(), R("p", Cn, [z("进度读取失败：" + P(x(M)), 1), x(y) ? (r(), R(S, { key: 0 }, [z("；保留上次快照")], 64)) : _("", !0)])) : _("", !0),
				D("div", wn, [
					D("div", {
						class: "tc-detail-tabs",
						role: "tablist",
						"aria-label": "任务详情视图",
						onKeydown: Ue
					}, [(r(), R(S, null, s(q, (e) => D("button", {
						id: `tc-detail-tab-${e.id}`,
						key: e.id,
						type: "button",
						role: "tab",
						"data-detail-tab": e.id,
						"aria-selected": x(T) === e.id,
						"aria-controls": `tc-detail-panel-${e.id}`,
						tabindex: x(T) === e.id ? 0 : -1,
						onClick: (t) => He(e.id)
					}, P(e.label), 9, Tn)), 64))], 32),
					D("div", { class: L(["tc-detail-filter", { "is-active": !!x(O) }]) }, [D("span", null, [t[12] ||= z("当前查看：", -1), D("strong", null, P(pe.value ? x(Ne)(pe.value) : x(O) || "全流程"), 1)]), x(O) ? (r(), R("button", {
						key: 0,
						type: "button",
						onClick: t[3] ||= (e) => O.value = null
					}, "清除步骤筛选")) : _("", !0)], 2),
					x(T) === "artifacts" ? _("", !0) : (r(), R("div", En, [D("button", {
						type: "button",
						"aria-pressed": (x(T) === "events" ? x(ie) : x(V)) === "start",
						disabled: x(re) || x(B) || !x(m),
						onClick: t[4] ||= (e) => We("start")
					}, "从头加载", 8, Dn), D("button", {
						type: "button",
						"aria-pressed": (x(T) === "events" ? x(ie) : x(V)) === "tail",
						disabled: x(re) || x(B) || !x(m),
						onClick: t[5] ||= (e) => We("tail")
					}, "最近记录", 8, On)]))
				]),
				D("div", {
					ref_key: "scroller",
					ref: W,
					class: "tc-detail-content"
				}, [
					o(D("section", kn, [
						x(N) ? (r(), R("p", An, [z("事件读取失败：" + P(x(N)), 1), D("button", {
							type: "button",
							disabled: x(re),
							onClick: t[6] ||= (e) => x(u).loadEvents()
						}, "重试", 8, jn)])) : _("", !0),
						x(ae) ? (r(), R("p", Mn, "当前展示最近记录；更早历史可通过“从头加载”读取。")) : _("", !0),
						me.value.length ? _("", !0) : (r(), R("div", Nn, P(x(re) ? "正在读取事件…" : x(O) ? "当前步骤暂无关联事件" : "此运行暂无事件"), 1)),
						(r(!0), R(S, null, s(be.value, (e) => (r(), R("article", {
							key: e.event.id,
							class: L(["tc-event", {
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
							D("div", Pn, [
								D("time", null, P(e.timestamp), 1),
								D("span", {
									class: "tc-event-level",
									"data-level": (e.event.level || "INFO").toUpperCase()
								}, P(e.event.level || "INFO"), 9, Fn),
								D("strong", In, P(e.stageLabel), 1),
								e.association ? (r(), R("span", Ln, P(e.association), 1)) : _("", !0),
								D("span", {
									class: "tc-event-state",
									"data-state": e.state || "info"
								}, P(e.stateLabel), 9, Rn),
								D("small", zn, "事件 " + P(e.event.event_id || e.event.id), 1)
							]),
							D("p", null, P(e.event.message || "—"), 1),
							e.detailJson ? (r(), R("details", Bn, [t[13] ||= D("summary", null, "技术详情", -1), D("pre", null, P(e.detailJson), 1)])) : _("", !0)
						], 2))), 128)),
						x(se) ? (r(), R("button", {
							key: 3,
							class: "tc-load-more",
							type: "button",
							disabled: x(re),
							onClick: t[7] ||= (e) => We("next")
						}, P(x(re) ? "正在读取…" : "继续加载后续事件"), 9, Vn)) : _("", !0)
					], 512), [[ne, x(T) === "events"]]),
					o(D("section", Hn, [
						x(te) ? (r(), R("p", Un, [z("日志读取失败：" + P(x(te)), 1), D("button", {
							type: "button",
							disabled: x(B),
							onClick: t[8] ||= (e) => x(u).loadLogs()
						}, "重试", 8, Wn)])) : _("", !0),
						x(ce) ? (r(), R("p", Gn, "正在查看文件尾部；“从头加载”将按顺序分页读取。")) : _("", !0),
						ge.value.length ? _("", !0) : (r(), R("div", Kn, P(x(B) ? "正在读取运行日志…" : x(le) ? x(O) ? "当前步骤暂无关联运行日志" : "此运行暂无日志" : "当前 Run 暂无技术日志，历史任务可能只有事件时间线"), 1)),
						(r(!0), R(S, null, s(Se.value, (e, n) => (r(), R("article", {
							key: `${e.item.event_uuid || e.item.event_id || ""}:${e.item.ts}:${n}`,
							class: "tc-log-line",
							"data-level": (e.item.level || "INFO").toUpperCase()
						}, [
							D("div", Jn, [
								D("time", null, P(e.timestamp), 1),
								D("strong", {
									class: "tc-log-level",
									"data-level": (e.item.level || "INFO").toUpperCase()
								}, P(e.item.level || "INFO"), 9, Yn),
								D("span", Xn, P(e.item.stage_label || e.item.stage || "未关联步骤"), 1)
							]),
							D("p", null, P(e.item.message), 1),
							e.detailJson ? (r(), R("details", Zn, [t[14] ||= D("summary", null, "技术详情", -1), D("pre", null, P(e.detailJson), 1)])) : _("", !0)
						], 8, qn))), 128)),
						x(H) ? (r(), R("button", {
							key: 3,
							class: "tc-load-more",
							type: "button",
							disabled: x(B),
							onClick: t[9] ||= (e) => We("next")
						}, P(x(B) ? "正在读取…" : "继续加载后续日志"), 9, Qn)) : _("", !0)
					], 512), [[ne, x(T) === "logs"]]),
					o(D("section", $n, [
						Oe.value?.available ? (r(), R("article", er, [
							t[15] ||= D("h3", null, "Roxy 刷新调试", -1),
							D("p", null, P(Oe.value.state === "recording" ? "正在抓包" : "诊断已保存") + " · 请求 " + P(x(ye)(Oe.value.summary).request_count || 0) + " 条", 1),
							x(v)?.result_summary?.debug_browser_kept === !0 ? (r(), R("p", tr, "失败窗口已保留，可在 Roxy 中查看。")) : _("", !0),
							D("div", nr, [
								x(he)(Oe.value.har_url) ? (r(), R("a", {
									key: 0,
									href: x(he)(Oe.value.har_url),
									download: ""
								}, "下载 HAR", 8, rr)) : _("", !0),
								x(he)(Oe.value.page_state_url) ? (r(), R("a", {
									key: 1,
									href: x(he)(Oe.value.page_state_url),
									download: ""
								}, "下载页面现场", 8, ir)) : _("", !0),
								x(he)(Oe.value.screenshot_url) ? (r(), R("a", {
									key: 2,
									href: x(he)(Oe.value.screenshot_url),
									target: "_blank",
									rel: "noopener"
								}, "查看失败截图", 8, ar)) : _("", !0)
							])
						])) : _("", !0),
						(r(!0), R(S, null, s(Ee.value, (e, t) => (r(), R("article", {
							key: x(Z)(e.id) || t,
							class: "tc-artifact"
						}, [
							D("h3", null, P(e.resource_type || "运行资源"), 1),
							D("p", null, P(e.provider || e.state || "—"), 1),
							D("small", null, P(x(Be)(e.acquired_at || e.created_at)), 1)
						]))), 128)),
						!Oe.value?.available && !Ee.value.length ? (r(), R("div", or, "当前 Run 没有诊断资源或产物")) : _("", !0),
						we.value?.result_summary ? (r(), R("details", sr, [t[16] ||= D("summary", null, "执行结果字段", -1), D("pre", null, P(JSON.stringify(we.value.result_summary, null, 2)), 1)])) : _("", !0)
					], 512), [[ne, x(T) === "artifacts"]])
				], 512),
				D("footer", cr, [D("small", null, "时间按浏览器时区显示 · " + P(x(de)), 1), K.value && x(T) !== "artifacts" ? (r(), R("button", {
					key: 0,
					type: "button",
					onClick: Ge
				}, "有 " + P(K.value) + " 条新记录，回到底部", 1)) : x(F) || x(re) || x(B) ? (r(), R("small", lr, "正在同步记录…")) : _("", !0)])
			], 64)) : _("", !0)
		], 544)]));
	}
});
// node_modules/reka-ui/dist/shared/useGraceArea.js
function dr(e, t) {
	let n = ct(!1, 300);
	Je(() => {
		n.value = !1;
	});
	let r = I(null), i = qe();
	function a() {
		r.value = null, n.value = !1;
	}
	function o(e, t) {
		if (!t) return;
		let i = e.currentTarget, a = {
			x: e.clientX,
			y: e.clientY
		}, o = pr(a, fr(a, i.getBoundingClientRect()), 1), s = mr(t.getBoundingClientRect()), c = gr([...o, ...s]);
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
				}, c = e.value?.contains(o) || t.value?.contains(o), l = !hr(s, r.value), u = !!o.closest("[data-grace-area-trigger]");
				c ? a() : (l || u) && (a(), i.trigger());
			}, s = e.value?.ownerDocument;
			s?.addEventListener("pointermove", o), n(() => s?.removeEventListener("pointermove", o));
		}
	}), {
		isPointerInTransit: n,
		onPointerExit: i.on
	};
}
function fr(e, t) {
	let n = Math.abs(t.top - e.y), r = Math.abs(t.bottom - e.y), i = Math.abs(t.right - e.x), a = Math.abs(t.left - e.x);
	switch (Math.min(n, r, i, a)) {
		case a: return "left";
		case i: return "right";
		case n: return "top";
		case r: return "bottom";
		default: throw Error("unreachable");
	}
}
function pr(e, t, n = 5) {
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
function mr(e) {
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
function hr(e, t) {
	let { x: n, y: r } = e, i = !1;
	for (let e = 0, a = t.length - 1; e < t.length; a = e++) {
		let o = t[e].x, s = t[e].y, c = t[a].x, l = t[a].y;
		s > r != l > r && n < (c - o) * (r - s) / (l - s) + o && (i = !i);
	}
	return i;
}
function gr(e) {
	let t = e.slice();
	return t.sort((e, t) => e.x < t.x ? -1 : e.x > t.x ? 1 : e.y < t.y ? -1 : +(e.y > t.y)), _r(t);
}
function _r(e) {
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
var [vr, yr] = /*#__PURE__*/ Ye("HoverCardRoot"), br = /* @__PURE__ */ n({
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
		st();
		let l = Xe(n, "open", a, {
			defaultValue: n.defaultOpen,
			passive: n.open === void 0
		}), u = I(0), f = I(0), p = I(!1), m = I(!1), h = I(!1), g = I();
		function _() {
			clearTimeout(f.value), u.value = window.setTimeout(() => l.value = !0, o.value);
		}
		function v() {
			clearTimeout(u.value), !p.value && !m.value && (f.value = window.setTimeout(() => l.value = !1, s.value));
		}
		function b() {
			clearTimeout(u.value), l.value = !1;
		}
		return yr({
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
		}), (e, t) => (r(), E(x($e), null, {
			default: i(() => [d(e.$slots, "default", { open: x(l) })]),
			_: 3
		}));
	}
});
// node_modules/reka-ui/dist/HoverCard/utils.js
function xr(e) {
	return (t) => t.pointerType === "touch" ? void 0 : e();
}
function Sr(e) {
	let t = [], n = document.createTreeWalker(e, NodeFilter.SHOW_ELEMENT, { acceptNode: (e) => e.tabIndex >= 0 ? NodeFilter.FILTER_ACCEPT : NodeFilter.FILTER_SKIP });
	for (; n.nextNode();) t.push(n.currentNode);
	return t;
}
// node_modules/reka-ui/dist/HoverCard/HoverCardContentImpl.js
var Cr = /* @__PURE__ */ n({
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
		let a = e, o = n, s = Qe(a), { forwardRef: u, currentElement: p } = st(), h = vr(), { isPointerInTransit: g, onPointerExit: _ } = dr(h.triggerElement, p);
		Ze(h.isPointerInTransitRef, g, { direction: "rtl" }), _(() => {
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
			p.value && (document.addEventListener("pointerup", b), Sr(p.value).forEach((e) => e.setAttribute("tabindex", "-1"))), lt(window, "scroll", (e) => {
				e.target?.contains(h.triggerElement.value) && h.onDismiss();
			}, { capture: !0 });
		}), l(() => {
			document.removeEventListener("pointerup", b), h.hasSelectionRef.value = !1, h.isPointerDownOnContentRef.value = !1;
		}), (e, t) => (r(), E(x(et), {
			"as-child": "",
			"disable-outside-pointer-events": !1,
			onEscapeKeyDown: t[1] ||= (e) => o("escapeKeyDown", e),
			onPointerDownOutside: t[2] ||= (e) => o("pointerDownOutside", e),
			onFocusOutside: t[3] ||= A((e) => o("focusOutside", e), ["prevent"]),
			onDismiss: x(h).onDismiss
		}, {
			default: i(() => [f(x(it), k({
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
}), wr = /* @__PURE__ */ n({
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
		let n = nt(e, t), { forwardRef: a } = st(), o = vr();
		return (t, s) => (r(), E(x(at), { present: e.forceMount || x(o).open.value }, {
			default: i(() => [f(Cr, k(x(n), {
				ref: x(a),
				onPointerenter: s[0] ||= (e) => x(xr)(x(o).onOpen)(e)
			}), {
				default: i(() => [d(t.$slots, "default")]),
				_: 3
			}, 16)]),
			_: 3
		}, 8, ["present"]));
	}
}), Tr = /* @__PURE__ */ n({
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
		return (e, n) => (r(), E(x(rt), C(p(t)), {
			default: i(() => [d(e.$slots, "default")]),
			_: 3
		}, 16));
	}
}), Er = /* @__PURE__ */ n({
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
		let { forwardRef: t, currentElement: n } = st(), a = vr();
		a.triggerElement = n;
		function o() {
			setTimeout(() => {
				!a.isPointerInTransitRef.value && !a.open.value && a.onClose();
			}, 0);
		}
		function s(e) {
			a.enableTouch.value && e.pointerType === "touch" && (a.open.value ? a.onDismiss() : a.onOpenChange(!0));
		}
		return (n, c) => (r(), E(x(ot), {
			"as-child": "",
			reference: e.reference
		}, {
			default: i(() => [f(x(tt), {
				ref: x(t),
				"as-child": e.asChild,
				as: e.as,
				"data-state": x(a).open.value ? "open" : "closed",
				"data-grace-area-trigger": "",
				onPointerenter: c[0] ||= (e) => x(xr)(x(a).onOpen)(e),
				onPointerleave: c[1] ||= (e) => x(xr)(o)(e),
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
}), Dr = [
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
		types: Object.keys(q)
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
function Or(e, t) {
	let n = G("task_type", e);
	return n === e && t ? t : n;
}
function kr(e, t = [], n = "") {
	let r = new Map(e.map((e) => [e.value, e])), i = /* @__PURE__ */ new Set([
		...Object.keys(de.task_type),
		...Object.keys(q),
		...r.keys(),
		...t
	]);
	i.delete("");
	let a = n.trim().toLowerCase(), o = new Set(Dr.flatMap((e) => e.types)), s = {
		key: "other",
		label: "其他类型",
		types: [...i].filter((e) => !o.has(e))
	};
	return [...Dr, s].map(({ key: e, label: t, types: n }) => ({
		key: e,
		label: t,
		options: n.filter((e) => i.has(e)).map((e) => {
			let t = r.get(e);
			return {
				value: e,
				label: Or(e, t?.label),
				count: t?.count
			};
		}).filter((e) => `${t} ${e.label} ${e.value}`.toLowerCase().includes(a))
	})).filter((e) => e.options.length);
}
// src/features/tasks/filterDefinitions.ts
var Ar = [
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
function jr(e, t) {
	return e.fields.some((e) => !!t[e]);
}
function Mr(e, t, n) {
	if (e.kind === "date-range") {
		let e = t.created_from, n = t.created_to;
		return e && n ? `创建日期 ${e} 至 ${n}` : e ? `创建日期自 ${e}` : n ? `创建日期截至 ${n}` : "";
	}
	let r = t[e.fields[0]];
	if (!r || e.kind !== "select") return r;
	let i = e.group || "", a = n[i] || [];
	return e.key === "type" ? Nr(r).map((e) => Or(e, a.find((t) => t.value === e)?.label)).join("、") : a.find((e) => e.value === r)?.label || r.split(",").map((e) => {
		let t = e.trim();
		return a.find((e) => e.value === t)?.label || G(i, t);
	}).join("、");
}
function Nr(e) {
	return [...new Set(e.split(",").map((e) => e.trim()).filter(Boolean))];
}
function Pr(e, t) {
	let n = { ...t };
	for (let t of e.fields) n[t] = "";
	return n;
}
// src/features/tasks/TaskTypeFilter.vue?vue&type=script&setup=true&lang.ts
var Fr = {
	key: 0,
	class: "tc-type-categories",
	role: "group",
	"aria-label": "任务分类"
}, Ir = ["aria-pressed", "onClick"], Lr = ["aria-label"], Rr = { class: "tc-type-results" }, zr = {
	key: 0,
	role: "status"
}, Br = ["aria-label"], Vr = { class: "tc-type-heading" }, Hr = ["onClick"], Ur = { class: "tc-type-options" }, Wr = ["title"], Gr = ["value"], Kr = { class: "tc-filter-option-label" }, qr = {
	key: 0,
	class: "tc-filter-option-count"
}, Jr = { class: "tc-filter-footer" }, Yr = { role: "status" }, Xr = ["disabled"], Zr = /*#__PURE__*/ F(/* @__PURE__ */ n({
	__name: "TaskTypeFilter",
	props: {
		value: {},
		facets: {}
	},
	emits: ["apply"],
	setup(e, { emit: t }) {
		let n = e, i = t, c = j(() => Nr(n.value)), l = I([]), u = I(""), d = j(() => !u.value.trim()), f = j(() => kr(n.facets, [...c.value, ...l.value], u.value)), p = I(""), m = j(() => f.value.find((e) => e.key === p.value) || f.value[0]), h = j(() => d.value && m.value ? [m.value] : f.value);
		a(c, (e) => {
			l.value = [...e], p.value = kr(n.facets, e).find((t) => t.options.some((t) => t.value === e[0]))?.key || "";
		}, { immediate: !0 });
		function g(e) {
			return e.filter((e) => l.value.includes(e.value)).length;
		}
		function v(e) {
			let t = e.map((e) => e.value);
			l.value = g(e) === e.length ? l.value.filter((e) => !t.includes(e)) : [.../* @__PURE__ */ new Set([...l.value, ...t])];
		}
		return (e, t) => (r(), R("form", {
			class: "tc-type-filter",
			onSubmit: t[3] ||= A((e) => i("apply", l.value.join(",")), ["prevent"])
		}, [
			o(D("input", {
				"onUpdate:modelValue": t[0] ||= (e) => u.value = e,
				"aria-label": "搜索任务类型",
				placeholder: "搜索类型名称或代码",
				type: "search",
				autocomplete: "off"
			}, null, 512), [[N, u.value]]),
			D("div", { class: L(["tc-type-body", { "is-searching": !d.value }]) }, [d.value ? (r(), R("div", Fr, [(r(!0), R(S, null, s(f.value, (e) => (r(), R("button", {
				key: e.key,
				type: "button",
				"aria-pressed": e.key === m.value?.key,
				onClick: (t) => p.value = e.key
			}, [z(P(e.label) + " ", 1), g(e.options) ? (r(), R("span", {
				key: 0,
				"aria-label": `已选 ${g(e.options)} 项`
			}, P(g(e.options)), 9, Lr)) : _("", !0)], 8, Ir))), 128))])) : _("", !0), D("div", Rr, [h.value.length ? _("", !0) : (r(), R("p", zr, "没有匹配的任务类型")), (r(!0), R(S, null, s(h.value, (e) => (r(), R("section", {
				key: e.key,
				"aria-label": e.label
			}, [D("div", Vr, [D("h3", null, P(e.label), 1), d.value ? (r(), R("button", {
				key: 0,
				class: "ui-link",
				type: "button",
				onClick: (t) => v(e.options)
			}, P(g(e.options) === e.options.length ? "取消全选本组" : "全选本组"), 9, Hr)) : _("", !0)]), D("div", Ur, [(r(!0), R(S, null, s(e.options, (e) => (r(), R("label", {
				key: e.value,
				class: "tc-filter-option",
				title: e.value
			}, [
				o(D("input", {
					"onUpdate:modelValue": t[1] ||= (e) => l.value = e,
					type: "checkbox",
					value: e.value
				}, null, 8, Gr), [[O, l.value]]),
				D("span", Kr, P(e.label), 1),
				e.count == null ? _("", !0) : (r(), R("span", qr, P(e.count), 1))
			], 8, Wr))), 128))])], 8, Br))), 128))])], 2),
			D("div", Jr, [
				D("span", Yr, P(l.value.length ? `已选 ${l.value.length} 种类型` : "全部类型"), 1),
				D("button", {
					type: "button",
					disabled: !l.value.length,
					onClick: t[2] ||= (e) => l.value = []
				}, "清空选择", 8, Xr),
				t[4] ||= D("button", { type: "submit" }, "应用筛选", -1)
			])
		], 32));
	}
}), [["__scopeId", "data-v-760fb92d"]]), Qr = {
	key: 0,
	class: "tc-filter-field"
}, $r = ["for"], ei = [
	"id",
	"value",
	"inputmode",
	"placeholder"
], ti = ["aria-label"], ni = ["aria-label"], ri = ["name", "checked"], ii = { class: "tc-filter-option-label" }, ai = [
	"name",
	"value",
	"checked",
	"onChange",
	"onClick"
], oi = { class: "tc-filter-option-label" }, si = {
	key: 0,
	class: "tc-filter-option-count"
}, ci = {
	key: 1,
	class: "tc-filter-hint"
}, li = {
	key: 2,
	class: "tc-filter-date-range"
}, ui = { class: "tc-filter-field" }, di = ["for"], fi = ["id", "value"], pi = { class: "tc-filter-field" }, mi = ["for"], hi = ["id", "value"], gi = { class: "tc-filter-footer" }, _i = ["disabled"], vi = /* @__PURE__ */ n({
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
				...Object.keys(de[e] || {}),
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
				text: e === "status" && p[t] || r.get(t)?.label || (t.includes(",") ? Mr(n.column, {
					...n.modelValue,
					[u.value]: t
				}, n.facets) : G(e, t)),
				count: r.get(t)?.count
			}));
		}), g = j(() => {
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
			i("update:modelValue", Pr(n.column, n.modelValue)), i("done");
		}
		return (t, n) => e.column.key === "type" ? (r(), E(Zr, {
			key: 0,
			value: e.modelValue.type,
			facets: e.facets.task_type || [],
			onApply: n[0] ||= (e) => {
				v("type", e), i("done");
			}
		}, null, 8, ["value", "facets"])) : (r(), R("form", {
			key: 1,
			class: "tc-filter-fields",
			onSubmit: n[7] ||= A((e) => i("done"), ["prevent"])
		}, [e.column.kind === "search" ? (r(), R("div", Qr, [D("label", { for: `${x(c)}-search` }, P(e.column.key === "task_id" ? "任务 ID" : e.column.label), 9, $r), D("input", {
			id: `${x(c)}-search`,
			value: d.value,
			type: "search",
			inputmode: e.column.key === "task_id" ? "numeric" : void 0,
			placeholder: e.column.placeholder,
			onInput: n[1] ||= (e) => v(u.value, e.target.value)
		}, null, 40, ei)])) : e.column.kind === "select" ? (r(), R(S, { key: 1 }, [m.value.length > 8 ? o((r(), R("input", {
			key: 0,
			"onUpdate:modelValue": n[2] ||= (e) => l.value = e,
			type: "search",
			class: "list-filter-search",
			"aria-label": `搜索${e.column.label}选项`,
			placeholder: "筛选选项...",
			autocomplete: "off"
		}, null, 8, ti)), [[N, l.value]]) : _("", !0), D("div", {
			class: "tc-filter-options",
			role: "radiogroup",
			"aria-label": e.column.label
		}, [
			l.value.trim() ? _("", !0) : (r(), R("label", {
				key: 0,
				class: L(["tc-filter-option", { "is-selected": !d.value }])
			}, [D("input", {
				type: "radio",
				name: x(c),
				value: "",
				checked: !d.value,
				onChange: n[3] ||= (e) => v(u.value, ""),
				onClick: n[4] ||= (e) => y("", e)
			}, null, 40, ri), D("span", ii, P(f[e.column.group || ""] || "全部"), 1)], 2)),
			(r(!0), R(S, null, s(g.value, (e) => (r(), R("label", {
				key: e.value,
				class: L(["tc-filter-option", { "is-selected": d.value === e.value }])
			}, [
				D("input", {
					type: "radio",
					name: x(c),
					value: e.value,
					checked: d.value === e.value,
					onChange: (t) => v(u.value, e.value),
					onClick: (t) => y(e.value, t)
				}, null, 40, ai),
				D("span", oi, P(e.text), 1),
				e.count == null ? _("", !0) : (r(), R("span", si, P(e.count), 1))
			], 2))), 128)),
			g.value.length ? _("", !0) : (r(), R("p", ci, "没有匹配的选项"))
		], 8, ni)], 64)) : (r(), R("div", li, [
			n[8] ||= D("p", { class: "tc-filter-hint" }, "按创建日期筛选任务。", -1),
			D("div", ui, [D("label", { for: `${x(c)}-from` }, "创建日期起", 8, di), D("input", {
				id: `${x(c)}-from`,
				value: e.modelValue.created_from,
				type: "date",
				onInput: n[5] ||= (e) => v("created_from", e.target.value)
			}, null, 40, fi)]),
			D("div", pi, [D("label", { for: `${x(c)}-to` }, "创建日期止", 8, mi), D("input", {
				id: `${x(c)}-to`,
				value: e.modelValue.created_to,
				type: "date",
				onInput: n[6] ||= (e) => v("created_to", e.target.value)
			}, null, 40, hi)])
		])), D("div", gi, [D("button", {
			type: "button",
			class: "ui-link",
			disabled: !x(jr)(e.column, e.modelValue),
			onClick: b
		}, "清除此列", 8, _i), n[9] ||= D("button", {
			type: "submit",
			class: "ui-button"
		}, "完成", -1)])], 32));
	}
}), yi = { class: "tc-mobile-filters" }, bi = { class: "tc-filter-column-picker" }, xi = ["value"], Si = /* @__PURE__ */ n({
	__name: "TaskFilters",
	props: {
		modelValue: {},
		facets: {},
		open: { type: Boolean }
	},
	emits: ["update:modelValue", "update:open"],
	setup(e, { emit: t }) {
		let n = e, a = t, c = I(Ar[0].key), l = j(() => Ar.find((e) => e.key === c.value)), u = j(() => Ar.filter((e) => jr(e, n.modelValue)).length);
		return (t, n) => (r(), R("div", yi, [f(He, {
			label: "任务条件",
			wide: c.value === "type",
			"trigger-label": u.value ? `筛选（${u.value}）` : "筛选",
			active: u.value > 0,
			open: e.open,
			"onUpdate:open": n[3] ||= (e) => a("update:open", e)
		}, {
			default: i(() => [D("label", bi, [n[4] ||= z("筛选列", -1), o(D("select", { "onUpdate:modelValue": n[0] ||= (e) => c.value = e }, [(r(!0), R(S, null, s(x(Ar), (t) => (r(), R("option", {
				key: t.key,
				value: t.key
			}, P(t.label) + P(x(jr)(t, e.modelValue) ? " · 已筛选" : ""), 9, xi))), 128))], 512), [[v, c.value]])]), (r(), E(vi, {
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
}), Ci = /* @__PURE__ */ n({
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
		return (t, a) => (r(), E(He, {
			label: e.column.label,
			wide: e.column.key === "type",
			active: x(jr)(e.column, e.modelValue),
			summary: x(Mr)(e.column, e.modelValue, e.facets),
			open: e.open,
			"onUpdate:open": a[2] ||= (e) => n("update:open", e)
		}, {
			default: i(() => [f(vi, {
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
}), wi = /* @__PURE__ */ new Set([
	"failed",
	"attention_required",
	"request_unknown",
	"manual_reconcile",
	"password_confirmation_pending"
]), Ti = /* @__PURE__ */ new Set([
	"running",
	"waiting",
	"stopping",
	"cancelling",
	"settling"
]), Ei = /* @__PURE__ */ new Set([
	"cancelled",
	"stopped",
	"interrupted"
]), Di = {
	email_verification_pending: "待验证或补全",
	credential_pending_confirmation: "凭证待核验"
};
function Oi(e, t, n) {
	let r = `${e === "status" ? "执行状态" : "目标状态"}：${G(e, t)}${t ? `（${t}）` : ""}`;
	return n && n !== t ? `${r} · 原始状态：${n}` : r;
}
function ki(e) {
	return e.next_actions?.some((e) => e.action === "await_child") ? "等待子任务" : "等待中";
}
function Ai(e) {
	let t = String(e.status || ""), n = String(e.target_status || ""), r = {
		label: G("status", t),
		tone: ue(t),
		title: Oi("status", t, e.internal_status)
	};
	e.debug_pause ? (r.label = "已暂停", r.tone = "warning", r.secondary = "等待结束调试", r.title = `调试暂停 · ${r.title}`) : ["queued", "pending"].includes(t) ? (r.label = "排队中", r.tone = "warning", r.secondary = fe(e) || void 0) : Ti.has(t) ? (r.label = "进行中", t === "waiting" && (r.secondary = fe(e) || ki(e)), ["stopping", "cancelling"].includes(t) && (r.secondary = "停止中"), t === "settling" && (r.secondary = "收尾中")) : t === "success" ? r.label = "已完成" : t === "partial_success" ? r.label = "部分完成" : wi.has(t) ? (r.label = "失败", r.tone = "danger") : Ei.has(t) && (r.label = "已停止");
	let i = !e.debug_pause && (wi.has(n) && wi.has(t) || n === "completed" && t === "success" || n === "in_progress" && Ti.has(t) || n === "pending" && [
		"queued",
		"pending",
		"waiting"
	].includes(t) || n === "cancelled" && ["cancelled", "stopped"].includes(t));
	return {
		execution: r,
		target: !n || i ? null : {
			label: Di[n] || G("target_status", n),
			tone: ue(n),
			title: Oi("target_status", n, e.internal_target_status)
		}
	};
}
// src/features/tasks/resultSummary.ts
var Q = (e, t = "neutral", n) => ({
	label: e,
	...n ? { secondary: n } : {},
	tone: t
}), ji = (e) => Array.isArray(e) ? e.map(H) : [], $ = (e) => String(e || "").toLowerCase(), Mi = /* @__PURE__ */ new Set([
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
	let t = e.error_info;
	if (!t) return !1;
	for (let e of ["cause_code", "code"]) {
		let n = $(t[e]).trim();
		if (n) {
			if (Mi.has(n) || ["unknown.unclassified", "task.pending"].includes(n) || /(?:_receipt_missing|_failure_diagnostics_missing|_evidence_missing|_unconfirmed|_request_unknown|\.confirmation|\.safety)$/.test(n)) return !1;
			if (ze({ [e]: n }) !== ze()) return !0;
		}
	}
	return !1;
}
var Fi = {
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
}, Ii = {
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
function Li(e, t) {
	let n = H(e.result_summary), r = $(e.status), i = $(n.extraction_status), a = $(n.payment_status);
	return ["succeeded", "success"].includes(i) || !i && n.ok === !0 && n.has_link === !0 ? ["failed", "error"].includes(a) ? Q("提链成功", "danger", "支付失败") : [
		"succeeded",
		"success",
		"paid"
	].includes(a) ? Q("提链成功", "success", "支付成功") : Mi.has(a) ? Q("提链成功", "warning", "支付待确认") : [
		"pending",
		"pending_payment",
		"processing"
	].includes(a) || n.mode === "manual_payment" && a === "not_started" ? Q("提链成功", "warning", n.mode === "manual_payment" ? "待手动支付" : "支付处理中") : [
		"cancelled",
		"stopped",
		"interrupted"
	].includes(r) ? Q("提链成功", "warning", "后续已中断") : Mi.has(r) || Mi.has($(e.internal_status)) ? Q("提链成功", "warning", "后续待确认") : ["failed", "partial_success"].includes(r) ? Q("提链成功", "danger", "后续失败") : Q("提链成功", "success") : Ni.has(i) || Pi(e) ? Q(t, "danger") : Mi.has(i) ? Q("提链待确认", "warning") : ["pending", "queued"].includes(i) ? Q("等待提链", "warning") : i === "running" ? Q("提链中", "active") : r === "cancelled" ? Q("已取消") : ["stopped", "interrupted"].includes(r) ? Q("执行已中断", "warning") : Mi.has(r) || Mi.has($(e.internal_status)) ? Q("提链待确认", "warning") : e.error_message || e.error_info || n.ok === !1 || r === "failed" ? Q(t, "danger") : n.ok === !0 ? Q("提链流程完成", "success") : Q("提链结果缺失", "warning");
}
function Ri(e, t) {
	let n = H(e.result_summary), r = $(e.status), i = Array.isArray(n.plan_check_countries) && n.plan_check_countries.length === 0, a = i ? [] : ji(n.plan_check_country_results).filter((e) => e.country), o = a.length ? a.filter((e) => e.status === "success").length : Number(n.country_success_count || 0), s = a.length ? a.filter((e) => ["failed", "cancelled"].includes($(e.status))).length : !i && Array.isArray(n.failed_countries) ? n.failed_countries.length : 0, c = a.length || (i ? 0 : Number(n.country_total_count || 0)), l = a.length ? a.flatMap((e) => {
		let t = e.status === "success", n = H(e.result);
		return !t && !e.last_success_at ? [] : ji(n.account_promotions).map((e) => ({
			...e,
			stale: !t || e.stale === !0
		}));
	}) : ji(n.account_promotions), u = l.some((e) => e.stale === !0) || a.some((e) => e.status !== "success" && e.last_success_at && Object.keys(H(e.result)).length > 0);
	if (s > 0 && o > 0 || !i && n.plan_check_partial === !0) return Q("部分失败", "warning", u ? "含历史数据" : void 0);
	if (c > 0 && s >= c) return u ? Q("查询失败", "danger", "含历史数据") : Q(t, "danger");
	if (Pi(e)) return Q(t, "danger");
	if (Mi.has(r) || Mi.has($(e.internal_status)) || Mi.has($(n.status))) return Q("查询待确认", "warning", u ? "含历史数据" : void 0);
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
function zi(e, t = "执行异常") {
	let n = pe(e);
	if (n) return n;
	let r = H(e.result_summary), i = $(e.status), a = e.task_type, o = t && [...t].length <= 10 ? t : "执行异常";
	if (e.debug_pause) return Q("调试已暂停", "warning");
	if (["queued", "pending"].includes(i)) {
		let t = e.admission_wait_reasons?.[0]?.code || e.admission_wait_reason || "";
		return Q(Fi[String(t)] || "等待执行", "warning");
	}
	if (i === "waiting") {
		let t = e.admission_wait_reasons?.[0]?.code || e.admission_wait_reason || "";
		return Q(Fi[String(t)] || ki(e), "warning");
	}
	if (i === "running") return Q("执行中", "active");
	if (["stopping", "cancelling"].includes(i)) return Q("正在停止", "warning");
	if (i === "settling") return Q("正在收尾", "active");
	if (a === "extract_link") return Li(e, o);
	if (a === "email_change" && r.email_change_confirmed === !0) return Q("邮箱已换绑", "success", H(r.post_change_live_check).accepted ? "刷新已排队" : "刷新待处理");
	if (a === "codex_retry" && r.ok === !0) {
		let e = $(H(r.sub2api_sync).status);
		return e === "failed" ? Q("授权成功", "warning", "同步失败") : e === "cancelled" ? Q("授权成功", "warning", "同步已停止") : e === "success" ? Q("授权成功", "success", "同步已完成") : Q("授权成功", "success", r.credential_confirmed === !0 ? "凭证已确认" : void 0);
	}
	if (a === "codex_token_refresh" && r.ok === !0) return Q("令牌已刷新", r.sub2_sync === "failed" ? "warning" : "success", r.sub2_sync === "failed" ? "同步失败" : void 0);
	if (a === "sub2api_manual_upload" && r.uploaded === !0 && (i !== "success" || r.ok === !1)) return Q("上传已完成", "warning", "回写待确认");
	if (a === "sub2api_sync" && r.superseded === !0) return Q("新凭证已接续");
	if (a === "account_inspection") {
		if (r.inspection_outcome === "deactivated_skipped") return Q("已废账号跳过");
		if (r.inspection_outcome === "deleted_skipped") return Q("已删账号跳过");
		if (r.inspection_outcome === "valid") return Q("令牌本地有效", "success");
		if (r.inspection_outcome === "refreshed") return Q("令牌已刷新", r.plan_ok === !1 ? "warning" : "success", r.plan_ok === !1 ? "查套餐失败" : void 0);
	}
	if (a === "plan_check") return Ri(e, o);
	if (i === "cancelled") return Q("已取消");
	if (["stopped", "interrupted"].includes(i)) return Q("执行已中断", "warning");
	if (Pi(e)) return Q(o, "danger");
	if (Mi.has(i) || Mi.has($(e.internal_status)) || Mi.has($(r.status))) return Q("结果待确认", "warning");
	if (["deactivated", "account_deactivated"].includes($(e.target_status)) || i === "deactivated") return Q("账号已停用", "danger");
	let s = a === "sub2api_scan" || a === "c2a_scan";
	if (e.error_message || e.error_info || Ni.has(i) || !s && r.ok === !1) return Q(o, "danger");
	if (i === "partial_success") return Q("部分完成", "warning");
	if (s) return i === "success" ? Q(a === "c2a_scan" && r.continuation_only === !0 ? "接续检查完成" : Ii[a], "success") : Q("扫描未完成", "warning");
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
	return a === "deactivation_mail" && typeof r.detected == "boolean" ? Q(r.detected ? "发现封号邮件" : "未见封号邮件", r.detected ? "warning" : "neutral") : a === "live_check" && r.ok === !0 ? Q("账号正常", "success") : a === "token_refresh" && r.ok === !0 ? Q("令牌已刷新", "success") : a === "account_inspection_batch" && Number(r.failed_count) > 0 ? Q("巡检已完成", "warning", "存在失败") : i === "success" || r.ok === !0 ? Q(Ii[a] || "任务已完成", "success") : Q("结果未记录");
}
// src/features/tasks/TaskResultCell.vue?vue&type=script&setup=true&lang.ts
var Bi = ["aria-describedby"], Vi = /*#__PURE__*/ F(/* @__PURE__ */ n({
	__name: "TaskResultCell",
	props: { task: {} },
	setup(e) {
		let t = e, n = h(), a = j(() => zi(t.task, ze(t.task.error_info))), o = j(() => {
			if (["ready", "stale"].includes(String(t.task.diagnostic_state))) {
				let e = t.task.diagnostic;
				return [
					e?.primary ? le(e.primary.reason_code) : "",
					...e ? Fe(e) : [],
					t.task.error_message ? `原始记录：${t.task.error_message}` : ""
				].filter(Boolean);
			}
			return [...new Set([
				U(t.task),
				t.task.error_info?.display_code,
				t.task.error_info?.cause_display_code,
				t.task.error_info || t.task.error_message ? Se(t.task.error_info, t.task.error_message) : "",
				t.task.error_message,
				t.task.error_code,
				t.task.error_info?.code,
				t.task.error_info?.cause_code
			].filter((e) => !!e))];
		});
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
		return (e, t) => o.value.length ? (r(), E(x(br), {
			key: 0,
			"open-delay": 150,
			"close-delay": 150,
			"enable-touch": ""
		}, {
			default: i(({ open: e }) => [f(x(Er), { "as-child": "" }, {
				default: i(() => [D("button", {
					type: "button",
					class: "tc-result-trigger",
					"aria-describedby": e ? x(n) : void 0,
					onKeydown: c
				}, [f(Ve, {
					text: a.value.label,
					secondary: a.value.secondary,
					tone: a.value.tone,
					title: ""
				}, null, 8, [
					"text",
					"secondary",
					"tone"
				])], 40, Bi)]),
				_: 2
			}, 1024), f(x(Tr), null, {
				default: i(() => [f(x(wr), {
					id: x(n),
					class: "tc-result-popover list-result-details",
					role: "tooltip",
					side: "top",
					align: "start",
					"side-offset": 6,
					"collision-padding": 12,
					"hide-when-detached": ""
				}, {
					default: i(() => [(r(!0), R(S, null, s(o.value, (e, t) => (r(), R("p", { key: t }, P(e), 1))), 128))]),
					_: 1
				}, 8, ["id"])]),
				_: 1
			})]),
			_: 1
		})) : (r(), E(Ve, {
			key: 1,
			text: a.value.label,
			secondary: a.value.secondary,
			tone: a.value.tone
		}, null, 8, [
			"text",
			"secondary",
			"tone"
		]));
	}
}), [["__scopeId", "data-v-b29672b5"]]), Hi = ["aria-busy"], Ui = ["title"], Wi = [
	"checked",
	"indeterminate",
	"disabled"
], Gi = {
	"data-label": "选择",
	class: "ui-col-check"
}, Ki = [
	"checked",
	"aria-label",
	"onChange"
], qi = { "data-label": "ID" }, Ji = ["onClick"], Yi = { "data-label": "类型" }, Xi = { "data-label": "目标" }, Zi = { key: 0 }, Qi = {
	key: 1,
	class: "tc-muted-placeholder"
}, $i = {
	key: 1,
	class: "tc-muted-placeholder",
	"aria-label": "无目标"
}, ea = { "data-label": "执行状态" }, ta = ["title"], na = ["title"], ra = { "data-label": "目标状态" }, ia = ["title"], aa = {
	key: 1,
	class: "tc-cell-line tc-muted-placeholder",
	"aria-label": "无额外目标状态"
}, oa = { "data-label": "批次 / 触发" }, sa = ["onClick"], ca = { "data-label": "运行次数" }, la = { "data-label": "当前步骤" }, ua = {
	"data-label": "创建 / 完成",
	class: "ui-time"
}, da = { "data-label": "结果 / 错误" }, fa = { "data-label": "操作" }, pa = { class: "ui-row-actions tc-row-actions" }, ma = ["onClick"], ha = ["disabled", "onClick"], ga = ["disabled", "onClick"], _a = ["disabled", "onClick"], va = /* @__PURE__ */ n({
	__name: "TaskTable",
	props: {
		items: {},
		selected: {},
		loading: { type: Boolean },
		error: {},
		busy: { type: Boolean },
		filters: { default: B },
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
			...Ai(e)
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
		], p = Intl.DateTimeFormat().resolvedOptions().timeZone, { widths: m, resize: h, resizeWithKeyboard: g, resetColumns: v } = We({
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
			return V(e) || e.current_stage_label || G("stage", e.current_stage);
		}
		function w(e) {
			return [
				e.current_stage_label || G("stage", e.current_stage),
				V(e),
				xe(e.duration_ms)
			].filter(Boolean).join(" · ");
		}
		function O(e) {
			return String(e.bulk_batch_id || H(e.bulk_context).batch_id || "");
		}
		function ee(e) {
			return String(e.bulk_round_id || H(e.bulk_context).round_id || "");
		}
		return t({ resetColumns: v }), (t, n) => (r(), R("div", {
			class: "ui-table-scroll tc-table-scroll",
			tabindex: "0",
			"aria-label": "任务列表，可横向滚动",
			"aria-busy": e.loading
		}, [D("table", {
			class: "ui-table ui-table--sticky-end ui-table--cards tc-table",
			style: T({ "--ui-table-width": `${x(m).reduce((e, t) => e + t, 0)}px` })
		}, [
			n[3] ||= D("caption", { class: "ui-sr-only" }, "任务中心列表，选择任务可批量操作", -1),
			D("colgroup", null, [(r(!0), R(S, null, s(x(m), (e, t) => (r(), R("col", {
				key: t,
				style: T({ width: `${e}px` })
			}, null, 4))), 128))]),
			D("thead", null, [D("tr", null, [(r(), R(S, null, s(d, (t, i) => D("th", {
				key: t,
				scope: "col",
				class: L({ "ui-col-check": i === 0 }),
				title: t === "创建 / 完成" ? `时间按 ${x(p)} 显示` : void 0
			}, [i === 0 ? (r(), R("input", {
				key: 0,
				type: "checkbox",
				"aria-label": "全选当前页任务",
				checked: c.value,
				indeterminate: l.value,
				disabled: !e.items.length,
				onChange: n[0] ||= (e) => o("selectPage", e.target.checked)
			}, null, 40, Wi)) : (r(), R(S, { key: 1 }, [i < d.length - 1 && x(Ar)[i - 1] ? (r(), E(Ci, {
				key: 0,
				column: x(Ar)[i - 1],
				"model-value": e.filters,
				facets: e.facets,
				open: e.openFilter === x(Ar)[i - 1].key,
				"onUpdate:modelValue": n[1] ||= (e) => o("update:filters", e),
				"onUpdate:open": (e) => o("update:openFilter", e ? x(Ar)[i - 1].key : null)
			}, null, 8, [
				"column",
				"model-value",
				"facets",
				"open",
				"onUpdate:open"
			])) : (r(), R(S, { key: 1 }, [z(P(t), 1)], 64)), i < d.length - 1 ? (r(), E(Ge, {
				key: 2,
				label: t,
				onStart: (e) => x(h)(i, e),
				onNudge: (e) => x(g)(i, e)
			}, null, 8, [
				"label",
				"onStart",
				"onNudge"
			])) : _("", !0)], 64))], 10, Ui)), 64))])]),
			D("tbody", null, [(r(!0), R(S, null, s(u.value, ({ task: t, execution: n, target: a }) => (r(), R("tr", {
				key: t.id,
				class: L({ "is-selected": e.selected.has(t.id) })
			}, [
				D("td", Gi, [D("input", {
					type: "checkbox",
					checked: e.selected.has(t.id),
					"aria-label": `选择任务 #${t.id}`,
					onChange: (e) => o("select", t.id, e.target.checked)
				}, null, 40, Ki)]),
				D("td", qi, [D("button", {
					type: "button",
					class: "ui-link tc-task-id",
					onClick: (e) => o("detail", t.id)
				}, "#" + P(t.id), 9, Ji)]),
				D("td", Yi, [f(Ve, { text: x(G)("task_type", t.task_type) }, null, 8, ["text"])]),
				D("td", Xi, [y(t) || b(t) ? (r(), E(Ve, {
					key: 0,
					text: y(t) || "—",
					secondary: b(t) || void 0
				}, {
					default: i(() => [y(t) ? (r(), R("strong", Zi, P(y(t)), 1)) : (r(), R("span", Qi, "—"))]),
					_: 2
				}, 1032, ["text", "secondary"])) : (r(), R("span", $i, "—"))]),
				D("td", ea, [D("span", {
					class: L(["ui-badge tc-badge", `ui-badge--${n.tone}`]),
					title: n.title
				}, P(n.label), 11, ta), n.secondary ? (r(), R("span", {
					key: 0,
					class: "tc-subline tc-cell-line",
					title: n.secondary
				}, P(n.secondary), 9, na)) : _("", !0)]),
				D("td", ra, [a ? (r(), R("span", {
					key: 0,
					class: L(["ui-badge tc-badge", `ui-badge--${a.tone}`]),
					title: a.title
				}, P(a.label), 11, ia)) : (r(), R("span", aa, "—"))]),
				D("td", oa, [f(Ve, {
					text: t.batch_title || t.batch_uuid || (O(t) ? "查看批次" : "单任务"),
					secondary: x(G)("trigger", t.trigger)
				}, {
					default: i(() => [O(t) ? (r(), R("button", {
						key: 0,
						type: "button",
						class: "ui-link",
						onClick: (e) => o("batch", O(t), ee(t))
					}, P(t.batch_title || t.batch_uuid || "查看批次"), 9, sa)) : (r(), R(S, { key: 1 }, [z(P(t.batch_title || t.batch_uuid || "单任务"), 1)], 64))]),
					_: 2
				}, 1032, ["text", "secondary"])]),
				D("td", ca, [f(Ve, {
					text: `${t.run_count || 0} 次`,
					secondary: `最近 #${t.last_run_no || "—"}`
				}, null, 8, ["text", "secondary"])]),
				D("td", la, [f(Ve, {
					text: C(t),
					secondary: x(xe)(t.duration_ms),
					title: w(t),
					tone: x(V)(t) ? "danger" : "neutral"
				}, null, 8, [
					"text",
					"secondary",
					"title",
					"tone"
				])]),
				D("td", ua, [f(Ve, {
					text: x(Be)(t.created_at),
					secondary: x(Be)(t.completed_at)
				}, null, 8, ["text", "secondary"])]),
				D("td", da, [f(Vi, { task: t }, null, 8, ["task"])]),
				D("td", fa, [D("div", pa, [
					D("button", {
						type: "button",
						class: "ui-link",
						onClick: (e) => o("detail", t.id)
					}, "详情", 8, ma),
					x(ce)(t) ? (r(), R("button", {
						key: 0,
						type: "button",
						class: "ui-link",
						disabled: e.busy,
						onClick: (e) => o("action", t, "retry")
					}, "重跑", 8, ha)) : _("", !0),
					x(se)(t) ? (r(), R("button", {
						key: 1,
						type: "button",
						class: "ui-link ui-link--danger",
						disabled: e.busy,
						onClick: (e) => o("action", t, "terminate")
					}, P(t.status === "queued" ? "取消" : "终止"), 9, ga)) : _("", !0),
					x(W)(t) ? _("", !0) : (r(), R("button", {
						key: 2,
						type: "button",
						class: "ui-link ui-link--danger",
						disabled: e.busy,
						onClick: (e) => o("action", t, "delete")
					}, "删除", 8, _a))
				])])
			], 2))), 128)), e.items.length ? _("", !0) : (r(), E(Ke, {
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
		], 4)], 8, Hi));
	}
});
// src/features/tasks/useTaskList.ts
function ya() {
	let n = e(B()), r = I(1), i = I(20), o = I(0), s = I([]), c = I({}), l = I(), d = I(/* @__PURE__ */ new Set()), f = I(!1), p = I(""), m = I(!1), h = j(() => Math.max(1, Math.ceil(o.value / i.value))), g = 0, _ = null, v, y, b = 0, x = 0, S = "", C = "", w = "", T = !1, E = /* @__PURE__ */ new Set([
		"task_id",
		"target",
		"batch",
		"result"
	]), D, O = () => JSON.stringify({ ...n }), ee = (e = O()) => T && (S !== e || Date.now() - x >= 3e4);
	function k(e = 0, n = !1) {
		clearTimeout(y);
		let r = ++b, i = () => {
			r === b && m.value && !document.hidden && M({ background: n });
		};
		e ? y = setTimeout(i, e) : t(i);
	}
	let A = () => {
		clearTimeout(v), m.value && !document.hidden && (v = setTimeout(() => void M({ background: !0 }), 5e3));
	};
	async function M(e = {}) {
		clearTimeout(v), clearTimeout(y), ++b;
		let t = {
			...n,
			page: r.value,
			page_size: i.value
		}, a = JSON.stringify(t), u = O(), m = !!(e.metadata || ee(u)), T = ++g;
		_?.abort(), _ = new AbortController(), f.value = !e.background || w !== a;
		try {
			let e = await re.list({
				...t,
				include_facets: +!!m,
				include_diagnostic_facets: +!!m,
				include_batches: 0
			}, _.signal);
			if (T !== g) return;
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
			e.facets && (c.value = e.facets), e.diagnostic_coverage && (l.value = e.diagnostic_coverage), m && (x = Date.now(), S = u), w = a, p.value = "";
		} catch (e) {
			T === g && !pt(e) && (p.value = e instanceof Error ? e.message : "任务列表加载失败");
		} finally {
			T === g && (f.value = !1, _ = null, !m && ee() ? k(0, !0) : A());
		}
	}
	function N(e) {
		e !== m.value && (m.value = e, clearTimeout(v), clearTimeout(y), e && !document.hidden ? k(0, !0) : (++b, _?.abort(), ++g, f.value = !1));
	}
	function P(e) {
		e !== T && (T = e, !_ && ee() && m.value && !document.hidden && k(0, !0));
	}
	function te(e, t = !0) {
		Object.assign(n, t ? {
			...B(),
			...e
		} : e), r.value = 1, d.value = /* @__PURE__ */ new Set();
	}
	function ne(e, t) {
		let n = new Set(d.value);
		t ? n.add(e) : n.delete(e), d.value = n;
	}
	function F(e) {
		d.value = new Set(e ? s.value.map((e) => e.id) : []);
	}
	a(() => ({
		...n,
		page: r.value,
		page_size: i.value
	}), (e, t) => {
		d.value = /* @__PURE__ */ new Set(), clearTimeout(v);
		let i = Object.keys(n).filter((n) => e[n] !== t[n]);
		if (i.length && (c.value = {}, l.value = void 0, S = "", D = i.every((e) => E.has(e)) && e.page_size === t.page_size ? 260 : 0, r.value !== 1)) {
			r.value = 1;
			return;
		}
		let a = D ?? 0;
		D = void 0, ++g, _?.abort(), k(a);
	});
	let L = () => {
		clearTimeout(v), document.hidden ? (++b, clearTimeout(y), _?.abort(), ++g, f.value = !1) : m.value && k(0, !0);
	};
	return document.addEventListener("visibilitychange", L), u(() => {
		++g, ++b, _?.abort(), clearTimeout(v), clearTimeout(y), document.removeEventListener("visibilitychange", L);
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
		refresh: M,
		setVisible: N,
		setFacetsVisible: P,
		applyFilters: te,
		toggle: ne,
		togglePage: F
	};
}
// src/features/tasks/TaskCenter.vue?vue&type=script&setup=true&lang.ts
var ba = {
	class: "tc-root",
	"aria-label": "统一任务中心"
}, xa = { class: "ui-list tc-workspace" }, Sa = {
	class: "ui-list-count tc-count",
	role: "status"
}, Ca = {
	class: "tc-target-search",
	role: "search"
}, wa = ["value", "onKeydown"], Ta = {
	key: 0,
	class: "tc-selection",
	role: "status"
}, Ea = {
	key: 1,
	class: "tc-bulk-actions",
	role: "group",
	"aria-label": "选中任务批量操作"
}, Da = ["disabled", "onClick"], Oa = { class: "tc-diag-trigger" }, ka = { class: "tc-diag-popover" }, Aa = [
	"aria-label",
	"value",
	"onChange"
], ja = { value: "" }, Ma = ["value"], Na = {
	key: 0,
	class: "tc-diag-hint",
	role: "status"
}, Pa = { class: "list-filter-actions" }, Fa = ["disabled"], Ia = ["disabled"], La = ["role"], Ra = {
	key: 1,
	class: "tc-skipped-feedback"
}, za = /* @__PURE__ */ n({
	__name: "TaskCenter",
	props: { notify: { type: Function } },
	emits: ["batch", "changed"],
	setup(e, { expose: n, emit: c }) {
		let l = e, u = c, d = ya(), { filters: p, page: m, size: h, pages: v, total: y, items: C, facets: w, diagnosticCoverage: T, selected: E, loading: O, error: k, visible: M } = d, N = I(null), te = I(null), F = I(!1), z = I(null), B = I(null), V = I(p.target || ""), oe;
		a(() => p.target, (e) => {
			clearTimeout(oe), V.value = e || "";
		}), ee(() => clearTimeout(oe)), a(z, (e) => {
			d.setFacetsVisible(e === "mobile" || e === "diagnostics" || Ar.some((t) => t.key === e && t.kind === "select"));
		});
		let se = [
			"failure_step",
			"reason_category",
			"reason_code",
			"diagnostic_state"
		], ce = j(() => Ar.filter((e) => se.includes(e.key))), le = j(() => ce.value.filter((e) => jr(e, p)).length), U = {
			failure_step: "全部失败步骤",
			reason_category: "全部原因类别",
			reason_code: "全部具体原因",
			diagnostic_state: "全部诊断状态"
		};
		function ue(e, t) {
			let n = w.value[e] || [], r = new Map(n.map((e) => [e.value, e])), i = e === "reason_code" ? ae : de[e] || {}, a = p[t];
			return [.../* @__PURE__ */ new Set([
				...Object.keys(i),
				...n.map((e) => e.value),
				...a ? [a] : []
			])].filter(Boolean).map((t) => ({
				value: t,
				text: r.get(t)?.label || (e === "reason_code" ? ae[t] || t : G(e, t)),
				count: r.get(t)?.count
			}));
		}
		function q() {
			ge({
				...p,
				failure_step: "",
				reason_category: "",
				reason_code: "",
				diagnostic_state: ""
			}), z.value = null;
		}
		let J = j(() => Ar.filter((e) => jr(e, p))), fe = j(() => !!p.team_id), pe = j(() => {
			let e = J.value.map((e) => {
				let t = `${e.label}：${Mr(e, p, w.value)}`, n = e.key === "type" ? Nr(p.type).length : 0;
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
		}), Y = I([]), me = j(() => C.value.filter((e) => E.value.has(e.id))), X = j(() => Object.fromEntries([
			"retry",
			"cancel",
			"terminate",
			"delete"
		].map((e) => [e, me.value.filter((t) => K(t, e)).length]))), he = {
			retry: "重跑",
			cancel: "取消排队",
			terminate: "终止运行",
			delete: "删除"
		};
		function ge(e) {
			Object.assign(p, e);
		}
		function _e(e) {
			clearTimeout(oe);
			let t = e.trim();
			t !== (p.target || "") && ge({
				...p,
				target: t
			});
		}
		function ve(e) {
			V.value = e, clearTimeout(oe), oe = setTimeout(() => _e(e), 250);
		}
		function ye() {
			clearTimeout(oe), V.value = "", _e(""), B.value?.focus();
		}
		function be(e) {
			if (e === "team_id") {
				ge({
					...p,
					team_id: ""
				});
				return;
			}
			let t = Ar.find((t) => t.key === e);
			t && ge(Pr(t, p));
		}
		function xe() {
			p.team_id && window.TeamsPage?.navigate?.({
				view: "detail",
				team_id: p.team_id,
				section: "invitations"
			});
		}
		function Se(e, t, n) {
			N.value?.open(e, t, n);
		}
		async function Ce(e = {}) {
			e.filters && (e.taskId || N.value?.close?.(), d.applyFilters(e.filters)), e.taskId && (await t(), Se(e.taskId, e.runId, e.stepId));
		}
		function we(e) {
			e || (z.value = null), d.setVisible(e);
		}
		function Te() {
			N.value?.close();
		}
		async function Ee(e = {}) {
			M.value && await d.refresh(e);
		}
		function De() {
			Ee(), u("changed");
		}
		async function Oe(e, t) {
			if (!F.value && !(t === "delete" && W(e))) {
				if (t !== "retry") {
					let n = t === "delete" ? `确定删除任务 #${e.id}？\n\n任务会从任务中心隐藏，历史审计记录仍会保留。` : e.status === "queued" ? `确定取消排队中的任务 #${e.id}？` : `确定终止任务 #${e.id}？\n\n任务会立即收口，已发出的远端请求证据会保留。`;
					if (!window.confirm(n)) return;
				}
				F.value = !0, Y.value = [];
				try {
					let n = await re.action(e.id, t), r = H(n.data || n), i = t === "retry" ? r.round_id || r.bulk_round_id ? "重跑已受理，已创建所属批次的新轮次" : "任务已重新入队" : t === "delete" ? "任务已删除" : n.state === "cancelled" ? "任务已取消" : "任务已终止，原请求证据已保留";
					ft(i, void 0, l.notify), E.value.delete(e.id), await Ee(), u("changed");
				} catch (e) {
					ft(`${he[t]}失败：${e instanceof Error ? e.message : String(e)}`, void 0, l.notify);
				} finally {
					F.value = !1;
				}
			}
		}
		async function ke(e) {
			if (F.value) return;
			let t = me.value.filter((t) => K(t, e));
			if (!t.length) return;
			let n = e === "retry" ? "原任务记录和运行日志会保留，废号或无重跑来源的任务会跳过。" : e === "cancel" ? "只取消尚未开始的排队任务。" : e === "delete" ? "任务会从任务中心隐藏，历史审计记录仍会保留。" : "运行中的任务会立即收口，已发出的远端请求证据会保留。";
			if (window.confirm(`确定${he[e]}选中的 ${t.length} 个任务吗？\n\n${n}`)) {
				F.value = !0, Y.value = [];
				try {
					let n = t.map((e) => e.id), r = e === "terminate" ? await re.bulk(e, n, { onAccepted: (e) => {
						ft(`终止请求已受理，正在等待结果（命令 ${e.command_id}）`, void 0, l.notify);
					} }) : await re.bulk(e, n), i = Array.isArray(r.accepted) ? r.accepted : [];
					Y.value = (r.skipped || []).map((e) => ({
						id: e.task_id,
						message: e.error || e.message || "操作未接受"
					}));
					let a = Number(r.accepted_count ?? i.length), o = "";
					if (e === "cancel") {
						let e = i.filter((e) => e.state === "cancelled").length, t = i.filter((e) => e.state === "cancelling").length;
						o = `已取消 ${e} 个，取消中 ${t} 个${a - e - t > 0 ? `，已受理 ${a - e - t} 个` : ""}`;
					} else o = `已${he[e]} ${a} 个`;
					let s = new Set(i.map((e) => String(e.task_id)));
					E.value = new Set([...E.value].filter((e) => !s.has(String(e)))), Y.value.length && (o += `，跳过 ${Y.value.length} 个`), ft(o, void 0, l.notify), await Ee(), u("changed");
				} catch (t) {
					ft(t instanceof ie ? t.message : `${he[e]}失败：${t instanceof Error ? t.message : String(t)}`, void 0, l.notify);
				} finally {
					F.value = !1;
				}
			}
		}
		return n({
			open: Ce,
			refresh: Ee,
			closeDetail: Te,
			setVisible: we
		}), (e, t) => (r(), R(S, null, [o(D("section", ba, [D("div", xa, [
			f(dt, { filtered: J.value.length > 0 || fe.value }, {
				actions: i(() => [
					x(p).team_id ? (r(), R("button", {
						key: 0,
						type: "button",
						class: "ui-button",
						onClick: xe
					}, "返回该 Team")) : _("", !0),
					D("div", Oa, [f(He, {
						label: "原因筛选",
						"trigger-label": le.value ? `原因筛选（${le.value}）` : "原因筛选",
						active: le.value > 0,
						open: z.value === "diagnostics",
						"onUpdate:open": t[3] ||= (e) => z.value = e ? "diagnostics" : null
					}, {
						default: i(() => [D("div", ka, [
							(r(!0), R(S, null, s(ce.value, (e) => (r(), R("label", {
								key: e.key,
								class: "tc-diag-field"
							}, [D("span", null, P(e.label), 1), D("select", {
								"aria-label": e.label,
								value: x(p)[e.fields[0]],
								onChange: (t) => ge({
									...x(p),
									[e.fields[0]]: t.target.value
								})
							}, [D("option", ja, P(U[e.key] || "全部"), 1), (r(!0), R(S, null, s(ue(e.group || "", e.fields[0]), (e) => (r(), R("option", {
								key: e.value,
								value: e.value
							}, P(e.text) + P(e.count == null ? "" : ` (${e.count})`), 9, Ma))), 128))], 40, Aa)]))), 128)),
							x(T) && !x(T).complete ? (r(), R("p", Na, " 已诊断 " + P(x(T).ready.toLocaleString()) + " / " + P(x(T).total.toLocaleString()) + " 项（其余历史未规范化） ", 1)) : _("", !0),
							D("div", Pa, [D("button", {
								type: "button",
								disabled: !le.value,
								onClick: q
							}, "清除此列", 8, Fa), D("button", {
								type: "button",
								class: "list-filter-primary",
								onClick: t[2] ||= (e) => z.value = null
							}, "完成")])
						])]),
						_: 1
					}, 8, [
						"trigger-label",
						"active",
						"open"
					])]),
					f(Si, {
						"model-value": x(p),
						facets: x(w),
						open: z.value === "mobile",
						"onUpdate:modelValue": ge,
						"onUpdate:open": t[4] ||= (e) => z.value = e ? "mobile" : null
					}, null, 8, [
						"model-value",
						"facets",
						"open"
					]),
					J.value.length || fe.value ? (r(), R("button", {
						key: 1,
						type: "button",
						class: "ui-link",
						onClick: t[5] ||= (e) => x(d).applyFilters({})
					}, "清除筛选")) : _("", !0),
					D("button", {
						type: "button",
						class: "ui-link",
						onClick: t[6] ||= (e) => te.value?.resetColumns()
					}, "恢复列宽"),
					D("button", {
						id: "btnRefreshTasksV2",
						type: "button",
						class: "ui-button ui-refresh-button",
						disabled: x(O),
						onClick: t[7] ||= (e) => x(d).refresh()
					}, P(x(O) ? "刷新中…" : "刷新"), 9, Ia)
				]),
				default: i(() => [
					D("span", Sa, P(x(y).toLocaleString()) + " 个任务", 1),
					D("div", Ca, [D("input", {
						ref_key: "targetInput",
						ref: B,
						type: "search",
						value: V.value,
						placeholder: "搜索目标邮箱 / 账号...",
						"aria-label": "搜索任务目标",
						autocomplete: "off",
						onInput: t[0] ||= (e) => ve(e.target.value),
						onKeydown: [t[1] ||= b(A((e) => _e(V.value), ["prevent"]), ["enter"]), b(A(ye, ["prevent"]), ["esc"])]
					}, null, 40, wa), V.value ? (r(), R("button", {
						key: 0,
						type: "button",
						class: "tc-target-search__clear",
						"aria-label": "清空目标搜索",
						title: "清空目标搜索",
						onClick: ye
					}, "×")) : _("", !0)]),
					me.value.length ? (r(), R("span", Ta, "已选 " + P(me.value.length) + " 项", 1)) : _("", !0),
					me.value.length ? (r(), R("div", Ea, [(r(), R(S, null, s([
						"retry",
						"cancel",
						"terminate",
						"delete"
					], (e) => D("button", {
						key: e,
						type: "button",
						class: L(["ui-button", { "ui-button--danger": e === "delete" || e === "terminate" }]),
						disabled: F.value || !X.value[e],
						onClick: (t) => ke(e)
					}, P(he[e]) + P(X.value[e] ? `（${X.value[e]}）` : ""), 11, Da)), 64))])) : _("", !0),
					f(Ue, {
						items: pe.value,
						onRemove: be
					}, null, 8, ["items"])
				]),
				_: 1
			}, 8, ["filtered"]),
			x(k) && x(C).length || Y.value.length ? (r(), R("div", {
				key: 0,
				class: L(["ui-list-feedback tc-feedback", { "is-error": x(k) && x(C).length }]),
				role: x(k) && x(C).length ? "alert" : "status"
			}, [x(k) && x(C).length ? (r(), R(S, { key: 0 }, [D("span", null, P(x(k)), 1), D("button", {
				type: "button",
				class: "ui-link",
				onClick: t[8] ||= (e) => x(d).refresh()
			}, "重试")], 64)) : _("", !0), Y.value.length ? (r(), R("div", Ra, [D("details", null, [t[15] ||= D("summary", null, "查看跳过原因", -1), D("ul", null, [(r(!0), R(S, null, s(Y.value, (e) => (r(), R("li", { key: e.id }, "#" + P(e.id) + "：" + P(e.message), 1))), 128))])]), D("button", {
				type: "button",
				class: "ui-link tc-feedback-dismiss",
				"aria-label": "关闭跳过原因",
				onClick: t[9] ||= (e) => Y.value = []
			}, "关闭")])) : _("", !0)], 10, La)) : _("", !0),
			f(va, {
				ref_key: "table",
				ref: te,
				filters: x(p),
				facets: x(w),
				"open-filter": z.value,
				"onUpdate:openFilter": t[10] ||= (e) => z.value = e,
				"onUpdate:filters": ge,
				items: x(C),
				selected: x(E),
				loading: x(O),
				error: x(k),
				busy: F.value,
				onSelect: x(d).toggle,
				onSelectPage: x(d).togglePage,
				onDetail: Se,
				onAction: Oe,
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
			f(ut, {
				page: x(m),
				"onUpdate:page": t[13] ||= (e) => g(m) ? m.value = e : null,
				size: x(h),
				"onUpdate:size": t[14] ||= (e) => g(h) ? h.value = e : null,
				pages: x(v),
				total: x(y),
				busy: x(O)
			}, null, 8, [
				"page",
				"size",
				"pages",
				"total",
				"busy"
			])
		])], 512), [[ne, x(M)]]), f(ur, {
			ref_key: "detail",
			ref: N,
			onRefresh: De
		}, null, 512)], 64));
	}
});
// src/main.ts
function Ba(e, t = {}) {
	return M(za, t).mount(e);
}
export { Ba as mountTaskCenter };
