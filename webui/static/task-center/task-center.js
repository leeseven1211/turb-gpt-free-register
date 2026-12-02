import { A as e, C as t, F as n, G as r, H as i, K as a, L as o, M as s, Q as c, S as l, V as u, X as d, Z as f, _ as p, a as m, c as h, d as g, dt as _, et as v, f as y, ft as b, g as x, h as S, i as C, j as ee, k as w, l as T, lt as E, m as D, n as O, nt as k, o as A, s as te, st as j, t as M, v as N, x as P } from "./_plugin-vue_export-helper-BSZsFlS8.js";
import { n as F, t as ne } from "./tasks-DNVuPh6N.js";
import { t as I } from "./bulkMutations-3wwPI3-H.js";
import { A as L, C as R, D as re, E as z, F as B, I as ie, L as V, M as H, N as U, O as ae, P as W, S as oe, T as G, _ as K, a as se, b as q, c as ce, d as le, f as ue, g as de, h as fe, i as pe, j as me, k as J, l as Y, m as he, n as ge, o as _e, p as ve, r as ye, s as be, t as xe, u as Se, v as Ce, w as we, x as Te, y as Ee } from "./StepEvidence-Cqf9xX8J.js";
import { a as De, i as Oe, n as X } from "./taskIds-BlchWwUp.js";
import { t as ke } from "./errorLabels-D-ix4LMj.js";
import { n as Ae } from "./time-DOD6oyhP.js";
import { n as je, r as Me, t as Ne } from "./ListFilterSummary-CVBQXPLg.js";
import { n as Pe, t as Fe } from "./ColumnResizer-SH_iGXBa.js";
import { t as Ie } from "./TableState-DIqc-308.js";
import { t as Le } from "./ListResult-CkJjKQHM.js";
import { t as Re } from "./ListPagination-DkDYBtdx.js";
import { t as ze } from "./ListToolbar-DKzsGzeg.js";
import { t as Be } from "./toast-T1KNFB7d.js";
import { n as Ve } from "./client-B5R_MNgP.js";
// src/features/tasks/detail/useTaskDetail.ts
var He = (e) => e instanceof Error ? e.message : "读取失败，请重试";
function Ue(e = F, t = () => {}) {
	let n = v(!1), r = v(!0), i = v(null), a = v(null), o = k(null), s = k(null), c = k([]), l = k([]), u = v("events"), d = v(null), p = v(""), m = v(""), h = v(""), g = v(""), _ = v(!1), y = v(!1), b = v(!1), x = v(null), S = v(null), C = v("tail"), ee = v("tail"), w = v(!1), T = v(!1), E = v(!1), O = v(!1), A = v(!0), te = D(() => o.value?.runs || []), j = D(() => te.value.find((e) => Oe(e.id, a.value))), M = 0, N = 0, P = 0, ne = 0, I = !1, L = !1, R = !1, re = !1, z = null, B = null, ie = null, V = null, H = null, U, ae = new AbortController(), W = !1;
	function oe() {
		U !== void 0 && clearTimeout(U), U = void 0;
	}
	function G() {
		M += 1, ae.abort(), ae = new AbortController(), H = null, I = L = !1, R = re = !1, z = B = null, _.value = y.value = b.value = !1, oe();
	}
	let K = (e) => e === M && n.value, se = () => n.value && r.value && !!i.value;
	function q() {
		oe(), se() && (!o.value || me(o.value)) && (U = setTimeout(() => void pe(!0), 2e3));
	}
	function ce() {
		N += 1, P += 1, I = L = !1, R = re = !1, z = B = null, ie = V = null, y.value = b.value = !1, s.value = null, m.value = h.value = g.value = "", c.value = [], l.value = [], x.value = S.value = null, w.value = T.value = E.value = O.value = !1, C.value = ee.value = "tail", A.value = !0;
	}
	function le(t = "incremental", n = !1) {
		if (!se() || !a.value || !i.value) return;
		if (t === "incremental" && I) return R ? (n || (y.value = !0), z || Promise.resolve()) : void 0;
		if (t === "incremental" && C.value === "start" && T.value || t === "next" && !T.value) return;
		let r = M, o = ++N, s = t === "tail" || t === "start" || x.value === null, l = {
			limit: 500,
			...t === "start" ? { after_id: 0 } : t !== "tail" && x.value !== null ? { after_id: x.value } : {}
		};
		return I = !0, R = n, n || (y.value = !0), z = (async () => {
			try {
				let n = await e.events(i.value, a.value, l, ae.signal);
				if (!K(r) || o !== N) return;
				c.value = s ? n.items : ve(c.value, n.items), x.value = n.next_after_id, ie = a.value, (t === "tail" || t === "start") && (C.value = t), s && C.value === "tail" ? (w.value = n.has_more, T.value = !1) : (T.value = n.has_more, C.value === "start" && (w.value = !1)), h.value = "";
			} catch (e) {
				K(r) && o === N && (h.value = He(e));
			} finally {
				K(r) && o === N && (I = !1, R = !1, z = null, y.value = !1);
			}
		})(), z;
	}
	function ue(t = "incremental", n = !1) {
		if (!se() || !a.value || !i.value) return;
		if (t === "incremental" && L) return re ? (n || (b.value = !0), B || Promise.resolve()) : void 0;
		if (t === "incremental" && ee.value === "start" && O.value || t === "next" && !O.value) return;
		let r = M, o = ++P, s = t === "tail" || t === "start" || S.value === null, c = {
			limit: 500,
			...t === "start" ? { cursor: 0 } : t !== "tail" && S.value !== null ? { cursor: S.value } : {}
		};
		return L = !0, re = n, n || (b.value = !0), B = (async () => {
			try {
				let n = await e.logs(i.value, a.value, c, ae.signal);
				if (!K(r) || o !== P) return;
				l.value = s ? n.items : [...l.value, ...n.items], S.value = n.next_cursor, V = a.value, (t === "tail" || t === "start") && (ee.value = t), O.value = n.has_more, E.value = ee.value === "tail" && n.available, A.value = n.available, g.value = "";
			} catch (e) {
				K(r) && o === P && (g.value = He(e));
			} finally {
				K(r) && o === P && (L = !1, re = !1, B = null, b.value = !1);
			}
		})(), B;
	}
	async function de(t) {
		if (i.value && a.value) try {
			let n = await e.progress(i.value, a.value, ae.signal);
			if (!K(t)) return;
			s.value = n.progress, m.value = "";
		} catch (e) {
			K(t) && (m.value = He(e));
		}
	}
	function fe() {
		return pe(!1);
	}
	function pe(e) {
		if (!se() || !i.value) return Promise.resolve();
		if (e && o.value || (_.value = !0), H) return H;
		let t = M, n = ++ne;
		return H = J(t, n, e).finally(() => {
			K(t) && n === ne && (H = null, _.value = !1, q());
		}), H;
	}
	async function J(n, r, s) {
		if (i.value) {
			oe();
			try {
				let c = await e.detail(i.value, ae.signal);
				if (!K(n) || r !== ne) return;
				o.value = c.task;
				let l = c.task.runs || [];
				if (a.value && !l.some((e) => Oe(e.id, a.value))) {
					ce(), p.value = `所选运行 #${a.value} 不存在或已不可用，请选择其他运行。`;
					return;
				}
				let d = a.value || c.task.last_run_id || l.at(-1)?.id || null, f = l.some((e) => Oe(e.id, d)) ? d : l.at(-1)?.id || null;
				if (f !== a.value && (ce(), a.value = f), p.value = "", a.value) {
					let e = s && Oe(ie, a.value), t = s && Oe(V, a.value);
					await Promise.allSettled([
						de(n),
						le("incremental", e),
						...u.value === "logs" ? [ue("incremental", t)] : []
					]);
				}
				if (!K(n)) return;
				!me(c.task) && !W && (W = !0, t());
			} catch (e) {
				K(n) && (p.value = He(e));
			}
		}
	}
	function Y(e, t, r) {
		return G(), n.value = !0, i.value = De(e), a.value = X(t), o.value = null, p.value = "", u.value = "events", d.value = r || null, W = !1, ce(), fe();
	}
	function he() {
		n.value = !1, G();
	}
	function ge(e) {
		if (e = De(e), !Oe(e, a.value)) return G(), a.value = e, d.value = null, ce(), fe();
	}
	function _e(e) {
		if (u.value = e, e === "logs") return ue();
	}
	function ye(e) {
		r.value !== e && (r.value = e, e ? n.value && pe(!0) : G());
	}
	return f(he), {
		opened: n,
		taskId: i,
		runId: a,
		task: o,
		runs: te,
		selectedRun: j,
		progress: s,
		events: c,
		logs: l,
		tab: u,
		stepFilter: d,
		error: p,
		progressError: m,
		eventsError: h,
		logsError: g,
		loading: _,
		eventsLoading: y,
		logsLoading: b,
		eventsMode: C,
		logsMode: ee,
		eventsEarlier: w,
		eventsMore: T,
		logsEarlier: E,
		logsMore: O,
		logsAvailable: A,
		open: Y,
		close: he,
		selectRun: ge,
		selectTab: _e,
		setVisible: ye,
		refresh: fe,
		loadEvents: le,
		loadLogs: ue
	};
}
// src/features/tasks/detail/TaskFailure.vue?vue&type=script&setup=true&lang.ts
var We = {
	key: 0,
	class: "tc-progress-failure tc-task-failure"
}, Ge = { key: 0 }, Ke = { key: 1 }, qe = {
	key: 2,
	class: "tc-failure-secondary"
}, Je = { key: 3 }, Ye = { key: 0 }, Xe = { key: 1 }, Ze = { key: 2 }, Qe = /* @__PURE__ */ t({
	__name: "TaskFailure",
	props: {
		failure: {},
		execution: {},
		status: {},
		suppressInferredFailure: { type: Boolean }
	},
	setup(e) {
		let t = e, r = D(() => t.failure && Y(t.failure) ? t.failure : null), i = D(() => t.suppressInferredFailure && r.value ? null : t.failure), a = (e) => R(e).replace(/\s+/g, " ").trim(), s = D(() => {
			let e = r.value, n = t.execution;
			if (!t.suppressInferredFailure || !e || !n) return !1;
			let i = a(e.message), o = a(n.error_message), s = a(e.error_info?.display_code || e.error_info?.code), c = a(n.error_info?.display_code || n.error_info?.code);
			if (!(/^SYS-DIAG-/i.test(c) || /_diagnostics_missing$/.test(c)) || !s || s !== c) return !1;
			let l = a(e.error_info?.cause_summary || e.error_info?.summary), u = a(n.error_info?.cause_summary || n.error_info?.summary);
			return l && u && l !== u ? !1 : !o || !!i && o === i;
		}), c = D(() => s.value ? null : t.execution), l = D(() => !!(c.value?.error_message || c.value?.error_info)), u = D(() => (i.value?.country_failures || []).filter((e) => R(e.country).trim())), d = D(() => {
			let e = i.value;
			return e ? u.value.length && !e.error_info?.auto_refresh_at_failed ? `${u.value.length} 个国家查询失败，展开查看具体原因` : Se(e) : "";
		}), f = [
			"unknown",
			"complete",
			"result",
			"event",
			"queued"
		], m = D(() => {
			let e = i.value;
			if (!e) return "";
			let t = e.stage?.replace(/_result$/, ""), n = e.error_info?.stage?.replace(/_result$/, ""), r = e.error_info?.auto_refresh_at_failed === !0, a = n === "preflight" && !!e.step_id && e.step_id !== "preflight";
			if (!r && !a && n && !f.includes(n) && n !== t) return H("stage", n);
			let o = e.label ? H("stage", e.label) || e.label : e.step_id ? H("stage", e.step_id) : "阶段记录缺失", s = r ? t && !f.includes(t) && t !== "refresh_token" ? t : n : t, c = s && !f.includes(s) && !(r && [
				"refresh_token",
				"plan_check",
				"plan_request",
				"extract_link",
				"extraction"
			].includes(s)) ? H("stage", s) : "";
			return c && c !== o ? `${o} · ${c}` : o;
		}), h = D(() => l.value ? ae(c.value?.error_info, c.value?.error_message) : ""), _ = D(() => {
			if (!i.value || !l.value) return !1;
			let e = i.value, n = e.error_info, r = c.value?.error_info, o = a(e.message), s = a(c.value?.error_message);
			if (o && s && o !== s) return !1;
			if (n?.cause_summary && r?.cause_summary) return a(n.cause_summary) === a(r.cause_summary);
			if (o && s) return o === s;
			let u = a(n?.cause_summary || n?.summary || e.message);
			return !!u && u === a(r?.cause_summary || r?.summary || t.execution?.error_message);
		}), v = D(() => ({
			...i.value ? { failure: i.value } : {},
			...l.value ? { execution: {
				error_message: c.value?.error_message,
				error_info: c.value?.error_info
			} } : {}
		}));
		return (t, r) => i.value || l.value ? (n(), N("details", We, [
			S("summary", null, [
				i.value ? (n(), N("strong", Ge, b(j(Y)(i.value) ? "历史失败位置" : "失败位置") + "：" + b(m.value), 1)) : (n(), N("strong", Ke, "执行失败")),
				S("span", null, b(d.value || h.value), 1),
				i.value && l.value && !_.value ? (n(), N("span", qe, "执行错误：" + b(h.value), 1)) : p("", !0),
				c.value?.error_info?.display_code ? (n(), N("small", Je, b(c.value.error_info.display_code), 1)) : p("", !0)
			]),
			u.value.length ? (n(), N("ul", Ye, [(n(!0), N(g, null, o(u.value, (e, t) => (n(), N("li", { key: t }, b(e.country) + "：" + b(e.summary || "诊断记录不完整"), 1))), 128))])) : p("", !0),
			i.value?.event_id ? (n(), N("p", Xe, "关联事件 " + b(i.value.event_id), 1)) : p("", !0),
			i.value?.reconcile_required || ["request_unknown", "attention_required"].includes(j(R)(e.status)) ? (n(), N("p", Ze, "原请求证据已保留")) : p("", !0),
			S("pre", null, b(JSON.stringify(v.value, null, 2)), 1)
		])) : p("", !0);
	}
}), $e = {
	class: "tc-team-child-tasks",
	"aria-label": "Team 子任务执行列表"
}, et = { class: "tc-team-child-tasks__heading" }, tt = {
	key: 0,
	class: "tc-detail-muted"
}, nt = {
	key: 1,
	class: "tc-detail-muted"
}, rt = {
	key: 2,
	class: "tc-detail-muted"
}, it = {
	key: 3,
	class: "tc-team-child-task-list"
}, at = { class: "tc-team-child-task__main" }, ot = { class: "tc-team-child-task__id" }, st = { class: "tc-team-child-task__facts" }, ct = { key: 0 }, lt = [
	"disabled",
	"title",
	"aria-label",
	"onClick"
], ut = {
	key: 0,
	class: "tc-team-child-task__unavailable"
}, dt = /* @__PURE__ */ t({
	__name: "TeamChildTasks",
	props: {
		children: {},
		parentStatus: {}
	},
	emits: ["child"],
	setup(e, { emit: t }) {
		let r = e, i = t, a = D(() => r.children.map((e) => {
			let t = null;
			try {
				e.task_id != null && e.task_id !== "" && (t = De(e.task_id));
			} catch {}
			let n = null;
			try {
				n = X(e.run_id);
			} catch {}
			return {
				...e,
				task_id: t,
				run_id: n
			};
		})), s = D(() => R(r.parentStatus).toLowerCase()), c = D(() => [
			"success",
			"partial_success",
			"failed",
			"stopped",
			"cancelled",
			"interrupted",
			"deactivated",
			"unsupported"
		].includes(s.value)), l = D(() => {
			let e = a.value.find((e) => [
				"waiting",
				"queued",
				"pending"
			].includes(R(e.status).toLowerCase())), t = R(e?.current_stage).toLowerCase();
			return e?.task_type === "team_member_roles" ? "等待成员角色调整" : e?.task_type === "team_member_leave" ? "等待成员退出" : e?.task_type === "team_invite" || t === "invite" ? "等待发送邀请" : e?.task_type === "team_accept" || [
				"member_auth",
				"accept",
				"member_verify",
				"persist"
			].includes(t) ? "等待成员核验" : "等待子任务";
		}), u = D(() => [
			"waiting",
			"queued",
			"pending",
			"running"
		].includes(s.value) && a.value.some((e) => [
			"waiting",
			"queued",
			"pending"
		].includes(R(e.status).toLowerCase())) ? l.value : s.value === "running" || s.value === "queued" || s.value === "pending" ? "执行中" : de(s.value)), d = D(() => de(s.value));
		function f(e) {
			return R(e.label).trim() || (e.task_type === "team_invite" ? "发送邀请" : e.task_type === "team_accept" ? "成员认证、接受邀请与保存" : H("task_type", e.task_type));
		}
		function m(e) {
			let t = R(e.current_stage_label).trim();
			if (t) return t;
			let n = R(e.current_stage).trim();
			return n ? H("stage", n) : "—";
		}
		function h(e) {
			if (e.duration_ms != null && Number.isFinite(Number(e.duration_ms))) return L(e.duration_ms);
			let t = Date.parse(R(e.started_at)), n = Date.parse(R(e.completed_at));
			return Number.isFinite(t) && Number.isFinite(n) && n >= t ? L(n - t) : "—";
		}
		function _(e) {
			let t = he(e.error_info), n = Object.keys(t).length ? ke(t) : "", r = R(e.error_message).trim();
			return n && n !== "原因未分类" ? [n, r].filter(Boolean).join(" · ") : r;
		}
		function v(e) {
			return e.available !== !1 && e.task_id != null && e.run_id != null;
		}
		function y(e) {
			return v(e) ? de(e.status) : "记录不可用";
		}
		function x(e) {
			e.available !== !1 && e.task_id != null && e.run_id != null && i("child", e.task_id, e.run_id);
		}
		return (e, t) => (n(), N("div", $e, [S("div", et, [S("strong", null, b(u.value), 1), S("small", null, "整体状态：" + b(d.value), 1)]), !a.value.length && !c.value ? (n(), N("p", tt, "等待子任务创建")) : !a.value.length && s.value === "success" ? (n(), N("p", nt, "本次无独立子任务")) : a.value.length ? (n(), N("ul", it, [(n(!0), N(g, null, o(a.value, (e, r) => (n(), N("li", {
			key: `${String(e.task_type || "child")}:${String(e.task_id ?? "missing-task")}:${String(e.run_id ?? "missing-run")}:${r}`,
			class: E(["tc-team-child-task", `tc-team-child-task--${v(e) ? j(ie)(e.status) : "neutral"}`])
		}, [
			S("div", at, [S("strong", null, b(f(e)), 1), S("span", ot, [P(b(e.task_id == null ? "任务编号缺失" : `任务 #${e.task_id}`), 1), e.run_id == null ? (n(), N(g, { key: 1 }, [P(" · 运行编号缺失")], 64)) : (n(), N(g, { key: 0 }, [P(" · 运行 #" + b(e.run_id), 1)], 64))])]),
			S("span", { class: E(["tc-team-child-task__status", `tc-team-child-task__status--${v(e) ? j(ie)(e.status) : "neutral"}`]) }, b(y(e)), 3),
			S("dl", st, [
				S("div", null, [t[0] ||= S("dt", null, "当前阶段", -1), S("dd", null, b(m(e)), 1)]),
				S("div", null, [t[1] ||= S("dt", null, "耗时", -1), S("dd", null, b(h(e)), 1)]),
				_(e) ? (n(), N("div", ct, [t[2] ||= S("dt", null, "失败原因", -1), S("dd", null, b(_(e)), 1)])) : p("", !0)
			]),
			S("button", {
				type: "button",
				disabled: !v(e),
				title: v(e) ? "查看详情" : "子任务记录不可用",
				"aria-label": v(e) ? `查看${f(e)}详情` : "子任务记录不可用",
				onClick: (t) => x(e)
			}, "查看详情", 8, lt),
			v(e) ? p("", !0) : (n(), N("small", ut, "子任务记录不可用"))
		], 2))), 128))])) : (n(), N("p", rt, "本次未创建独立子任务"))]));
	}
}), ft = {
	key: 0,
	class: "tc-progress",
	"aria-label": "执行进度"
}, pt = { class: "tc-progress-heading" }, mt = ["data-step-count"], ht = [
	"aria-pressed",
	"title",
	"onClick"
], gt = { class: "tc-step-meta" }, _t = { key: 0 }, vt = {
	key: 0,
	class: "tc-step-deps"
}, yt = ["aria-label", "onClick"], bt = {
	key: 1,
	class: "tc-detail-muted"
}, xt = {
	key: 2,
	class: "tc-flow-relations"
}, St = { class: "tc-flow-relations__count" }, Ct = { class: "tc-flow-relations__panel" }, wt = { class: "tc-flow-relations__hint" }, Tt = { class: "tc-flow-relations__grid" }, Et = { class: "tc-flow-relation__head" }, Dt = { class: "tc-flow-relation__status" }, Ot = {
	key: 2,
	class: "tc-child-tasks"
}, kt = ["onClick"], At = { id: "tc-step-title" }, jt = { class: "tc-step-dialog-body" }, Mt = /* @__PURE__ */ t({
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
	setup(t, { emit: r }) {
		let a = t, s = r, c = D(() => a.taskType === "team_join" || ["team_member_roles", "team_member_leave"].includes(a.taskType || "") && a.progress?.outcome?.is_coordinator === !0), u = D(() => a.progress?.main_steps || []), d = D(() => _e(a.progress?.main_steps)), f = D(() => {
			let e = d.value.length;
			return e <= 1 ? 1 : e === 2 ? 2 : e === 3 ? 3 : e === 4 ? 4 : e === 5 ? 5 : e === 6 ? 3 : e <= 8 ? 4 : 5;
		}), m = v(null), h = D(() => u.value.find((e) => Ee(e) === m.value)), y = v(), C = null, w = D(() => K(a.progress?.outcome?.child_tasks).flatMap((e) => {
			try {
				return [{
					...e,
					task_id: De(e.task_id),
					run_id: X(e.run_id),
					task_type: e.task_type,
					status: e.status
				}];
			} catch {
				return [];
			}
		})), O = D(() => a.progress?.outcome?.child_tasks || []), k = D(() => O.value.some((e) => e.available === !0 && e.task_id != null && e.run_id != null)), A = D(() => {
			let e = he(a.progress?.debug_pause);
			if (e.state === "paused") return `调试暂停 · 等待结束调试${e.paused_at ? ` · ${Ae(R(e.paused_at))}` : ""}`;
			let t = a.progress?.current;
			if (!t) return "执行阶段";
			let n = t, r = u.value.find((e) => Ee(e) === R(n.step_id)), i = r ? q(r) : "", o = R(n.label || n.step_id), s = R(n.state).toLowerCase();
			if (s === "success" || s === "skipped") {
				let e = R(n.next_label);
				return e ? `当前：已完成${o} · 正在进入${e}` : `当前：已完成${o} · 正在进入下一阶段`;
			}
			let c = R(n.child_label);
			if (i && c && i !== c) return `当前：${i} · ${c}`;
			let l = c && c !== o ? ` · ${c}` : "";
			return `当前：${o || "执行中"}${l}`;
		}), te = D(() => a.progress?.source === "legacy_derived" ? "历史记录还原" : a.progress?.source === "insufficient_evidence" ? "无细分阶段记录" : "按实际执行顺序与依赖排列");
		function M(e) {
			return [
				q(e),
				se(e),
				...pe(e),
				e.reason || e.message,
				"点击筛选事件和日志"
			].filter(Boolean).join(" · ");
		}
		function F(e) {
			return Ee(e) === a.filter || !!(a.filter && e.raw_stages?.includes(a.filter));
		}
		async function ne(t) {
			C = document.activeElement instanceof HTMLElement ? document.activeElement : null, m.value = Ee(t), await e(), y.value?.open || y.value?.showModal();
		}
		function I() {
			y.value?.close(), m.value = null, C?.isConnected && C.focus({ preventScroll: !0 }), C = null;
		}
		function re(e) {
			let t = y.value?.querySelector(".tc-step-dialog-body");
			!t || e.ctrlKey || e.shiftKey || !e.deltaY || t.contains(e.target) || t.scrollHeight <= t.clientHeight || (e.preventDefault(), t.scrollTop += e.deltaY * (e.deltaMode === 1 ? 16 : e.deltaMode === 2 ? t.clientHeight : 1));
		}
		return i(() => [a.context, a.active], I), ee(() => y.value?.close()), (e, r) => t.progress ? (n(), N("section", ft, [
			c.value ? (n(), x(dt, {
				key: 0,
				children: O.value,
				"parent-status": t.progress.outcome.status,
				onChild: r[0] ||= (e, t) => s("child", e, t)
			}, null, 8, ["children", "parent-status"])) : (n(), N(g, { key: 1 }, [
				S("div", pt, [S("strong", null, b(A.value), 1), S("small", null, b(te.value), 1)]),
				d.value.length ? (n(), N("ul", {
					key: 0,
					class: "tc-progress-track",
					"data-step-count": d.value.length,
					style: _({ "--tc-step-cols": String(f.value) }),
					"aria-label": "执行阶段，排列不代表固定顺序"
				}, [(n(!0), N(g, null, o(d.value, (e) => (n(), N("li", {
					key: j(Ee)(e),
					class: E([
						"tc-step",
						`tc-step--${j(Te)(e)}`,
						{ "tc-step--selected": F(e) }
					])
				}, [S("button", {
					type: "button",
					class: "tc-step-select",
					"aria-pressed": F(e),
					title: M(e),
					onClick: (t) => s("filter", F(e) ? null : j(Ee)(e))
				}, [
					r[3] ||= S("span", {
						class: "tc-step-dot",
						"aria-hidden": "true"
					}, null, -1),
					S("strong", null, b(j(q)(e)), 1),
					S("span", gt, [
						P(b(j(se)(e)), 1),
						j(Ce)(e) == null ? p("", !0) : (n(), N("small", _t, " · " + b(j(L)(j(Ce)(e))), 1)),
						(n(!0), N(g, null, o(j(pe)(e), (e) => (n(), N("small", { key: e }, " · " + b(e), 1))), 128))
					]),
					j(ye)(e, u.value).length ? (n(), N("span", vt, [(n(!0), N(g, null, o(j(ye)(e, u.value), (e) => (n(), N("em", {
						key: e,
						class: "tc-step-dep-chip"
					}, b(e), 1))), 128))])) : p("", !0)
				], 8, ht), S("button", {
					type: "button",
					class: "tc-step-inspect",
					"aria-label": `查看${j(q)(e)}的时间、阶段事件与子步骤`,
					title: "查看阶段关系与证据",
					"aria-haspopup": "dialog",
					onClick: (t) => ne(e)
				}, [...r[4] ||= [S("svg", {
					viewBox: "0 0 16 16",
					width: "14",
					height: "14",
					"aria-hidden": "true"
				}, [S("circle", {
					cx: "8",
					cy: "8",
					r: "5.5",
					fill: "none",
					stroke: "currentColor"
				}), S("path", {
					d: "M8 7v4M8 4.5v1",
					stroke: "currentColor",
					"stroke-width": "1.5"
				})], -1)]], 8, yt)], 2))), 128))], 12, mt)) : (n(), N("p", bt, "此运行没有完整步骤快照，可继续查看事件、日志和诊断资源。")),
				u.value.length ? (n(), N("details", xt, [S("summary", null, [r[5] ||= S("span", { class: "tc-flow-relations__title" }, "依赖与完整阶段记录", -1), S("span", St, b(u.value.length) + " 个阶段", 1)]), S("div", Ct, [S("p", wt, b(t.progress.structure?.parallelism === "explicit" ? "并行分组来自执行记录；依赖关系单独显示。" : "已记录的阶段按首次出现时间排列；未记录的并行关系不作推断。"), 1), S("div", Tt, [(n(!0), N(g, null, o(u.value, (e) => (n(), N("div", {
					key: j(Ee)(e),
					class: "tc-flow-relation"
				}, [S("div", Et, [S("strong", null, b(j(q)(e)), 1), S("span", Dt, b(j(se)(e)), 1)]), l(ge, {
					step: e,
					siblings: u.value
				}, null, 8, ["step", "siblings"])]))), 128))])])])) : p("", !0)
			], 64)),
			l(Qe, {
				failure: t.progress.failure,
				execution: t.execution,
				status: t.progress.outcome.status,
				"suppress-inferred-failure": c.value && k.value
			}, null, 8, [
				"failure",
				"execution",
				"status",
				"suppress-inferred-failure"
			]),
			!c.value && w.value.length ? (n(), N("div", Ot, [r[6] ||= S("strong", null, "独立子任务", -1), (n(!0), N(g, null, o(w.value, (e) => (n(), N("button", {
				key: e.task_id,
				type: "button",
				onClick: (t) => s("child", e.task_id, e.run_id)
			}, b(j(H)("task_type", j(R)(e.task_type))) + " #" + b(e.task_id) + " · " + b(j(de)(e.status)), 9, kt))), 128))])) : p("", !0),
			S("dialog", {
				ref_key: "inspector",
				ref: y,
				class: "tc-step-dialog",
				"aria-labelledby": "tc-step-title",
				onCancel: T(I, ["prevent"]),
				onClose: r[1] ||= (e) => m.value = null,
				onWheel: T(re, ["stop"]),
				onClick: r[2] ||= (e) => {
					e.target === y.value && I();
				}
			}, [S("header", null, [S("h3", At, b(h.value ? j(q)(h.value) : "步骤详情"), 1), S("button", {
				type: "button",
				autofocus: "",
				onClick: I
			}, "关闭")]), S("div", jt, [h.value ? (n(), x(xe, {
				key: 0,
				step: h.value,
				siblings: u.value
			}, null, 8, ["step", "siblings"])) : p("", !0)])], 544)
		])) : p("", !0);
	}
}), Nt = { class: "tc-detail-header" }, Pt = { id: "tc-detail-title" }, Ft = { key: 0 }, It = ["title"], Lt = {
	key: 1,
	class: "tc-detail-run"
}, Rt = ["value", "disabled"], zt = ["value"], Bt = {
	key: 1,
	value: ""
}, Vt = ["value"], Ht = { class: "tc-detail-header-actions" }, Ut = ["disabled"], Wt = {
	key: 0,
	class: "tc-detail-error",
	role: "alert"
}, Gt = { key: 0 }, Kt = ["disabled"], qt = {
	key: 1,
	class: "tc-detail-empty",
	role: "status"
}, Jt = {
	key: 0,
	class: "tc-detail-notice"
}, Yt = {
	key: 1,
	class: "tc-detail-notice"
}, Xt = {
	key: 3,
	class: "tc-detail-error",
	role: "status"
}, Zt = { class: "tc-detail-view-toolbar" }, Qt = [
	"id",
	"data-detail-tab",
	"aria-selected",
	"aria-controls",
	"tabindex",
	"onClick"
], $t = {
	key: 0,
	class: "tc-detail-read-toolbar"
}, en = ["aria-pressed", "disabled"], tn = ["aria-pressed", "disabled"], nn = {
	id: "tc-detail-panel-events",
	role: "tabpanel",
	"aria-labelledby": "tc-detail-tab-events",
	tabindex: "0"
}, rn = {
	key: 0,
	class: "tc-detail-error",
	role: "alert"
}, an = ["disabled"], on = {
	key: 1,
	class: "tc-detail-notice"
}, sn = {
	key: 2,
	class: "tc-detail-empty",
	role: "status"
}, cn = { class: "tc-event-meta" }, ln = ["data-level"], un = { class: "tc-event-stage" }, dn = {
	key: 0,
	class: "tc-event-step"
}, fn = ["data-state"], pn = { class: "tc-event-id" }, mn = {
	key: 0,
	class: "tc-technical"
}, hn = ["disabled"], gn = {
	id: "tc-detail-panel-logs",
	role: "tabpanel",
	"aria-labelledby": "tc-detail-tab-logs",
	tabindex: "0"
}, _n = {
	key: 0,
	class: "tc-detail-error",
	role: "alert"
}, vn = ["disabled"], yn = {
	key: 1,
	class: "tc-detail-notice"
}, bn = {
	key: 2,
	class: "tc-detail-empty",
	role: "status"
}, xn = ["data-level"], Sn = { class: "tc-event-meta" }, Cn = ["data-level"], wn = { class: "tc-log-stage" }, Tn = {
	key: 0,
	class: "tc-technical"
}, En = ["disabled"], Dn = {
	id: "tc-detail-panel-artifacts",
	role: "tabpanel",
	"aria-labelledby": "tc-detail-tab-artifacts",
	tabindex: "0"
}, On = {
	key: 0,
	class: "tc-artifact"
}, kn = { key: 0 }, An = { class: "tc-artifact-links" }, jn = ["href"], Mn = ["href"], Nn = ["href"], Pn = {
	key: 1,
	class: "tc-detail-empty"
}, Fn = {
	key: 2,
	class: "tc-technical"
}, In = { class: "tc-detail-footer" }, Ln = {
	key: 1,
	role: "status"
}, Rn = /* @__PURE__ */ t({
	__name: "TaskDetail",
	emits: ["close", "refresh"],
	setup(t, { expose: r, emit: c }) {
		let u = c, d = Ue(void 0, () => u("refresh")), { opened: f, taskId: m, runId: h, task: _, runs: C, selectedRun: w, progress: O, events: k, logs: A, tab: M, stepFilter: F, error: ne, progressError: I, eventsError: re, logsError: z, loading: B, eventsLoading: V, logsLoading: U, eventsMode: ae, logsMode: W, eventsEarlier: G, eventsMore: K, logsEarlier: se, logsMore: pe, logsAvailable: me } = d, J = v(), Y = v(), ge = v(0), _e = Intl.DateTimeFormat().resolvedOptions().timeZone, ve = [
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
		], ye = D(() => O.value?.main_steps || []), xe = D(() => ye.value.find((e) => Ee(e) === F.value || !!(F.value && e.raw_stages?.includes(F.value)))), Se = D(() => fe(k.value.filter((e) => le(e, F.value, ye.value)))), Ce = D(() => A.value.filter((e) => le(e, F.value, ye.value, !0))), Te = D(() => Se.value.map((e) => {
			let t = ce(e), n = ue(e.detail);
			return {
				event: e,
				state: t,
				timestamp: Ae(e.created_at),
				stageLabel: e.stage_label || H("stage", e.stage),
				association: Ie(e),
				stateLabel: t ? de(t) : "记录",
				detailJson: n ? JSON.stringify(n, null, 2) : null
			};
		})), De = D(() => Ce.value.map((e) => {
			let t = ue(e.fields);
			return {
				item: e,
				timestamp: e.ts ? Ae(e.ts) : "时间缺失",
				detailJson: t ? JSON.stringify(t, null, 2) : null
			};
		})), X = D(() => h.value ? w.value : _.value), ke = D(() => _.value?.email_snapshot || _.value?.email || (_.value?.account_id ? `账号 #${_.value.account_id}` : _.value?.target_id || "执行记录与诊断")), je = D(() => (_.value?.resources || []).filter((e) => !h.value || Oe(e.run_id, h.value))), Me = D(() => w.value?.debug_artifacts), Ne = D(() => he(w.value?.debug_pause || O.value?.debug_pause)), Pe = null, Fe = !1;
		function Ie(e) {
			let t = he(e.detail), n = R(e.main_step_id || t.main_step_id), r = R(e.raw_stage || t.raw_stage || e.stage), i = ye.value.filter((e) => n ? Ee(e) === n : e.raw_stages?.includes(r));
			if (i.length !== 1) {
				let t = R(e.event_id || e.id);
				if (t) {
					let e = ye.value.filter((e) => oe(e.event_ids).includes(t));
					e.length === 1 && (i = e);
				}
			}
			if (i.length !== 1 && (r === "nested_live_check" || (r === "remote_request" || r === "reconcile") && R(t.action) === "token_refresh")) {
				let e = ye.value.find((e) => Ee(e) === "refresh_token") || ye.value.find((e) => Ee(e) === "access_token") || ye.value.find((e) => Ee(e) === "authenticate");
				if (e) return q(e);
			}
			return i.length !== 1 && (r === "queued" || R(e.event_type).startsWith("run.")) ? "运行状态" : i.length === 1 ? q(i[0]) : "未关联步骤";
		}
		function Le() {
			f.value && (d.close(), Pe?.isConnected && Pe.focus({ preventScroll: !0 }), Pe = null, u("close"));
		}
		function Re() {
			J.value?.close(), Le();
		}
		async function ze(t, n, r) {
			f.value || (Pe = document.activeElement instanceof HTMLElement ? document.activeElement : null), ge.value = 0, d.setVisible(!document.hidden);
			let i = d.open(t, n, r);
			return await e(), !J.value?.open && f.value && J.value?.showModal(), i;
		}
		function Be(e) {
			d.setVisible(e);
		}
		function Ve() {
			Be(!document.hidden);
		}
		function He(e) {
			ge.value = 0, d.selectRun(e.target.value);
		}
		async function We(t) {
			ge.value = 0, await d.selectTab(t), await e(), Y.value && (Y.value.scrollTop = 0);
		}
		function Ge(e) {
			if (![
				"ArrowLeft",
				"ArrowRight",
				"Home",
				"End"
			].includes(e.key)) return;
			let t = ve.findIndex((e) => e.id === M.value), n = e.key === "Home" ? 0 : e.key === "End" ? ve.length - 1 : (t + (e.key === "ArrowRight" ? 1 : -1) + ve.length) % ve.length;
			e.preventDefault(), We(ve[n].id), e.currentTarget.querySelector(`[data-detail-tab="${ve[n].id}"]`)?.focus();
		}
		async function Ke(t) {
			Fe = !0, M.value === "events" ? await d.loadEvents(t) : await d.loadLogs(t), await e(), Y.value && t !== "next" && (Y.value.scrollTop = t === "tail" ? Y.value.scrollHeight : 0), ge.value = 0, Fe = !1;
		}
		function qe() {
			Y.value && (Y.value.scrollTop = Y.value.scrollHeight), ge.value = 0;
		}
		function Je(e) {
			let t = Y.value;
			J.value && J.value.scrollHeight > J.value.clientHeight + 1 || e.defaultPrevented || e.target instanceof Element && e.target.closest(".tc-step-dialog") || !t || e.ctrlKey || e.shiftKey || t.contains(e.target) || !e.deltaY || t.scrollHeight <= t.clientHeight || (e.preventDefault(), t.scrollTop += e.deltaY * (e.deltaMode === 1 ? 16 : e.deltaMode === 2 ? t.clientHeight : 1));
		}
		return i([k, A], async ([t, n], [r, i]) => {
			if (Fe) return;
			let a = Y.value, o = !a || a.scrollTop + a.clientHeight >= a.scrollHeight - 40, s = M.value === "events" ? t.length - r.length : M.value === "logs" ? n.length - i.length : 0;
			s <= 0 || (await e(), o ? qe() : ge.value += s);
		}), i(F, () => {
			ge.value = 0, Y.value && (Y.value.scrollTop = 0);
		}), s(() => {
			Ve(), document.addEventListener("visibilitychange", Ve);
		}), ee(() => {
			document.removeEventListener("visibilitychange", Ve), J.value?.close();
		}), r({
			open: ze,
			close: Re,
			setVisible: Be
		}), (e, t) => (n(), x(y, { to: "body" }, [S("dialog", {
			ref_key: "dialog",
			ref: J,
			class: "tc-detail-dialog",
			"aria-labelledby": "tc-detail-title",
			onCancel: T(Re, ["prevent"]),
			onClose: Le,
			onWheel: Je
		}, [
			S("header", Nt, [
				S("h2", Pt, [P("任务 #" + b(j(m)) + " ", 1), j(_) ? (n(), N("span", Ft, b(j(H)("task_type", j(_).task_type)), 1)) : p("", !0)]),
				S("span", {
					class: "tc-detail-target",
					title: String(ke.value),
					tabindex: "0"
				}, b(ke.value), 9, It),
				X.value ? (n(), N("div", {
					key: 0,
					class: E(["tc-detail-status", `tc-detail-status--${j(ie)(X.value.status)}`])
				}, [S("strong", null, b(j(H)("status", X.value.status)), 1), S("span", null, "耗时 " + b(j(L)(X.value.duration_ms)), 1)], 2)) : p("", !0),
				j(_) ? (n(), N("label", Lt, [t[10] ||= S("span", null, "运行", -1), S("select", {
					value: j(h) || "",
					"aria-label": "选择执行实例",
					disabled: j(C).length < 2 && (!j(h) || !!j(w)),
					onChange: He
				}, [j(h) && !j(w) ? (n(), N("option", {
					key: 0,
					value: j(h),
					disabled: ""
				}, "运行 #" + b(j(h)) + " 不可用", 9, zt)) : j(C).length ? p("", !0) : (n(), N("option", Bt, "暂无运行")), (n(!0), N(g, null, o(j(C), (e) => (n(), N("option", {
					key: e.id,
					value: e.id
				}, "第 " + b(e.run_no || "—") + " 次 · " + b(j(H)("status", e.status)), 9, Vt))), 128))], 40, Rt)])) : p("", !0),
				S("div", Ht, [S("button", {
					type: "button",
					class: "ui-refresh-button",
					disabled: j(B),
					onClick: t[0] ||= (...e) => j(d).refresh && j(d).refresh(...e)
				}, b(j(B) ? "刷新中…" : "刷新"), 9, Ut), S("button", {
					type: "button",
					autofocus: "",
					"aria-label": "关闭任务详情",
					onClick: Re
				}, "关闭")])
			]),
			j(ne) ? (n(), N("div", Wt, [
				P("读取任务失败：" + b(j(ne)), 1),
				j(_) ? (n(), N("span", Gt, "。保留上次已读取的记录。")) : p("", !0),
				S("button", {
					type: "button",
					disabled: j(B),
					onClick: t[1] ||= (...e) => j(d).refresh && j(d).refresh(...e)
				}, "重试", 8, Kt)
			])) : p("", !0),
			j(B) && !j(_) ? (n(), N("div", qt, "正在读取任务详情…")) : p("", !0),
			j(_) ? (n(), N(g, { key: 2 }, [
				X.value?.status === "queued" ? (n(), N("p", Jt, b(j(we)(X.value)), 1)) : p("", !0),
				Ne.value.state === "paused" ? (n(), N("p", Yt, [t[11] ||= P("调试暂停，等待结束调试。", -1), Ne.value.hold_until ? (n(), N(g, { key: 0 }, [P("保留至 " + b(j(Ae)(Ne.value.hold_until)) + "。", 1)], 64)) : p("", !0)])) : p("", !0),
				j(O) ? p("", !0) : (n(), x(Qe, {
					key: 2,
					execution: X.value,
					status: X.value?.status
				}, null, 8, ["execution", "status"])),
				l(Mt, {
					progress: j(O),
					"task-type": j(_)?.task_type,
					execution: X.value,
					filter: j(F),
					active: j(f),
					context: `${j(m)}:${j(h)}`,
					onFilter: t[2] ||= (e) => F.value = e,
					onChild: ze
				}, null, 8, [
					"progress",
					"task-type",
					"execution",
					"filter",
					"active",
					"context"
				]),
				j(I) ? (n(), N("p", Xt, [P("进度读取失败：" + b(j(I)), 1), j(O) ? (n(), N(g, { key: 0 }, [P("；保留上次快照")], 64)) : p("", !0)])) : p("", !0),
				S("div", Zt, [
					S("div", {
						class: "tc-detail-tabs",
						role: "tablist",
						"aria-label": "任务详情视图",
						onKeydown: Ge
					}, [(n(), N(g, null, o(ve, (e) => S("button", {
						id: `tc-detail-tab-${e.id}`,
						key: e.id,
						type: "button",
						role: "tab",
						"data-detail-tab": e.id,
						"aria-selected": j(M) === e.id,
						"aria-controls": `tc-detail-panel-${e.id}`,
						tabindex: j(M) === e.id ? 0 : -1,
						onClick: (t) => We(e.id)
					}, b(e.label), 9, Qt)), 64))], 32),
					S("div", { class: E(["tc-detail-filter", { "is-active": !!j(F) }]) }, [S("span", null, [t[12] ||= P("当前查看：", -1), S("strong", null, b(xe.value ? j(q)(xe.value) : j(F) || "全流程"), 1)]), j(F) ? (n(), N("button", {
						key: 0,
						type: "button",
						onClick: t[3] ||= (e) => F.value = null
					}, "清除步骤筛选")) : p("", !0)], 2),
					j(M) === "artifacts" ? p("", !0) : (n(), N("div", $t, [S("button", {
						type: "button",
						"aria-pressed": (j(M) === "events" ? j(ae) : j(W)) === "start",
						disabled: j(V) || j(U) || !j(h),
						onClick: t[4] ||= (e) => Ke("start")
					}, "从头加载", 8, en), S("button", {
						type: "button",
						"aria-pressed": (j(M) === "events" ? j(ae) : j(W)) === "tail",
						disabled: j(V) || j(U) || !j(h),
						onClick: t[5] ||= (e) => Ke("tail")
					}, "最近记录", 8, tn)]))
				]),
				S("div", {
					ref_key: "scroller",
					ref: Y,
					class: "tc-detail-content"
				}, [
					a(S("section", nn, [
						j(re) ? (n(), N("p", rn, [P("事件读取失败：" + b(j(re)), 1), S("button", {
							type: "button",
							disabled: j(V),
							onClick: t[6] ||= (e) => j(d).loadEvents()
						}, "重试", 8, an)])) : p("", !0),
						j(G) ? (n(), N("p", on, "当前展示最近记录；更早历史可通过“从头加载”读取。")) : p("", !0),
						Se.value.length ? p("", !0) : (n(), N("div", sn, b(j(V) ? "正在读取事件…" : j(F) ? "当前步骤暂无关联事件" : "此运行暂无事件"), 1)),
						(n(!0), N(g, null, o(Te.value, (e) => (n(), N("article", {
							key: e.event.id,
							class: E(["tc-event", {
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
							S("div", cn, [
								S("time", null, b(e.timestamp), 1),
								S("span", {
									class: "tc-event-level",
									"data-level": (e.event.level || "INFO").toUpperCase()
								}, b(e.event.level || "INFO"), 9, ln),
								S("strong", un, b(e.stageLabel), 1),
								e.association ? (n(), N("span", dn, b(e.association), 1)) : p("", !0),
								S("span", {
									class: "tc-event-state",
									"data-state": e.state || "info"
								}, b(e.stateLabel), 9, fn),
								S("small", pn, "事件 " + b(e.event.event_id || e.event.id), 1)
							]),
							S("p", null, b(e.event.message || "—"), 1),
							e.detailJson ? (n(), N("details", mn, [t[13] ||= S("summary", null, "技术详情", -1), S("pre", null, b(e.detailJson), 1)])) : p("", !0)
						], 2))), 128)),
						j(K) ? (n(), N("button", {
							key: 3,
							class: "tc-load-more",
							type: "button",
							disabled: j(V),
							onClick: t[7] ||= (e) => Ke("next")
						}, b(j(V) ? "正在读取…" : "继续加载后续事件"), 9, hn)) : p("", !0)
					], 512), [[te, j(M) === "events"]]),
					a(S("section", gn, [
						j(z) ? (n(), N("p", _n, [P("日志读取失败：" + b(j(z)), 1), S("button", {
							type: "button",
							disabled: j(U),
							onClick: t[8] ||= (e) => j(d).loadLogs()
						}, "重试", 8, vn)])) : p("", !0),
						j(se) ? (n(), N("p", yn, "正在查看文件尾部；“从头加载”将按顺序分页读取。")) : p("", !0),
						Ce.value.length ? p("", !0) : (n(), N("div", bn, b(j(U) ? "正在读取运行日志…" : j(me) ? j(F) ? "当前步骤暂无关联运行日志" : "此运行暂无日志" : "当前 Run 暂无技术日志，历史任务可能只有事件时间线"), 1)),
						(n(!0), N(g, null, o(De.value, (e, r) => (n(), N("article", {
							key: `${e.item.event_uuid || e.item.event_id || ""}:${e.item.ts}:${r}`,
							class: "tc-log-line",
							"data-level": (e.item.level || "INFO").toUpperCase()
						}, [
							S("div", Sn, [
								S("time", null, b(e.timestamp), 1),
								S("strong", {
									class: "tc-log-level",
									"data-level": (e.item.level || "INFO").toUpperCase()
								}, b(e.item.level || "INFO"), 9, Cn),
								S("span", wn, b(e.item.stage_label || e.item.stage || "未关联步骤"), 1)
							]),
							S("p", null, b(e.item.message), 1),
							e.detailJson ? (n(), N("details", Tn, [t[14] ||= S("summary", null, "技术详情", -1), S("pre", null, b(e.detailJson), 1)])) : p("", !0)
						], 8, xn))), 128)),
						j(pe) ? (n(), N("button", {
							key: 3,
							class: "tc-load-more",
							type: "button",
							disabled: j(U),
							onClick: t[9] ||= (e) => Ke("next")
						}, b(j(U) ? "正在读取…" : "继续加载后续日志"), 9, En)) : p("", !0)
					], 512), [[te, j(M) === "logs"]]),
					a(S("section", Dn, [
						Me.value?.available ? (n(), N("article", On, [
							t[15] ||= S("h3", null, "Roxy 刷新调试", -1),
							S("p", null, b(Me.value.state === "recording" ? "正在抓包" : "诊断已保存") + " · 请求 " + b(j(he)(Me.value.summary).request_count || 0) + " 条", 1),
							j(w)?.result_summary?.debug_browser_kept === !0 ? (n(), N("p", kn, "失败窗口已保留，可在 Roxy 中查看。")) : p("", !0),
							S("div", An, [
								j(be)(Me.value.har_url) ? (n(), N("a", {
									key: 0,
									href: j(be)(Me.value.har_url),
									download: ""
								}, "下载 HAR", 8, jn)) : p("", !0),
								j(be)(Me.value.page_state_url) ? (n(), N("a", {
									key: 1,
									href: j(be)(Me.value.page_state_url),
									download: ""
								}, "下载页面现场", 8, Mn)) : p("", !0),
								j(be)(Me.value.screenshot_url) ? (n(), N("a", {
									key: 2,
									href: j(be)(Me.value.screenshot_url),
									target: "_blank",
									rel: "noopener"
								}, "查看失败截图", 8, Nn)) : p("", !0)
							])
						])) : p("", !0),
						(n(!0), N(g, null, o(je.value, (e, t) => (n(), N("article", {
							key: j(R)(e.id) || t,
							class: "tc-artifact"
						}, [
							S("h3", null, b(e.resource_type || "运行资源"), 1),
							S("p", null, b(e.provider || e.state || "—"), 1),
							S("small", null, b(j(Ae)(e.acquired_at || e.created_at)), 1)
						]))), 128)),
						!Me.value?.available && !je.value.length ? (n(), N("div", Pn, "当前 Run 没有诊断资源或产物")) : p("", !0),
						X.value?.result_summary ? (n(), N("details", Fn, [t[16] ||= S("summary", null, "执行结果字段", -1), S("pre", null, b(JSON.stringify(X.value.result_summary, null, 2)), 1)])) : p("", !0)
					], 512), [[te, j(M) === "artifacts"]])
				], 512),
				S("footer", In, [S("small", null, "时间按浏览器时区显示 · " + b(j(_e)), 1), ge.value && j(M) !== "artifacts" ? (n(), N("button", {
					key: 0,
					type: "button",
					onClick: qe
				}, "有 " + b(ge.value) + " 条新记录，回到底部", 1)) : j(B) || j(V) || j(U) ? (n(), N("small", Ln, "正在同步记录…")) : p("", !0)])
			], 64)) : p("", !0)
		], 544)]));
	}
}), zn = [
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
		types: Object.keys(V)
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
function Bn(e, t) {
	let n = H("task_type", e);
	return n === e && t ? t : n;
}
function Vn(e, t = [], n = "") {
	let r = new Map(e.map((e) => [e.value, e])), i = /* @__PURE__ */ new Set([
		...Object.keys(U.task_type),
		...Object.keys(V),
		...r.keys(),
		...t
	]);
	i.delete("");
	let a = n.trim().toLowerCase(), o = new Set(zn.flatMap((e) => e.types)), s = {
		key: "other",
		label: "其他类型",
		types: [...i].filter((e) => !o.has(e))
	};
	return [...zn, s].map(({ key: e, label: t, types: n }) => ({
		key: e,
		label: t,
		options: n.filter((e) => i.has(e)).map((e) => {
			let t = r.get(e);
			return {
				value: e,
				label: Bn(e, t?.label),
				count: t?.count
			};
		}).filter((e) => `${t} ${e.label} ${e.value}`.toLowerCase().includes(a))
	})).filter((e) => e.options.length);
}
// src/features/tasks/filterDefinitions.ts
var Hn = [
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
function Un(e, t) {
	return e.fields.some((e) => !!t[e]);
}
function Wn(e, t, n) {
	if (e.kind === "date-range") {
		let e = t.created_from, n = t.created_to;
		return e && n ? `创建日期 ${e} 至 ${n}` : e ? `创建日期自 ${e}` : n ? `创建日期截至 ${n}` : "";
	}
	let r = t[e.fields[0]];
	if (!r || e.kind !== "select") return r;
	let i = e.group || "", a = n[i] || [];
	return e.key === "type" ? Gn(r).map((e) => Bn(e, a.find((t) => t.value === e)?.label)).join("、") : a.find((e) => e.value === r)?.label || r.split(",").map((e) => {
		let t = e.trim();
		return a.find((e) => e.value === t)?.label || H(i, t);
	}).join("、");
}
function Gn(e) {
	return [...new Set(e.split(",").map((e) => e.trim()).filter(Boolean))];
}
function Kn(e, t) {
	let n = { ...t };
	for (let t of e.fields) n[t] = "";
	return n;
}
// src/features/tasks/TaskTypeFilter.vue?vue&type=script&setup=true&lang.ts
var qn = {
	key: 0,
	class: "tc-type-categories",
	role: "group",
	"aria-label": "任务分类"
}, Jn = ["aria-pressed", "onClick"], Yn = ["aria-label"], Xn = { class: "tc-type-results" }, Zn = {
	key: 0,
	role: "status"
}, Qn = ["aria-label"], $n = { class: "tc-type-heading" }, er = ["onClick"], tr = { class: "tc-type-options" }, nr = ["title"], rr = ["value"], ir = { class: "tc-filter-option-label" }, ar = {
	key: 0,
	class: "tc-filter-option-count"
}, or = { class: "tc-filter-footer" }, sr = { role: "status" }, cr = ["disabled"], lr = /*#__PURE__*/ M(/* @__PURE__ */ t({
	__name: "TaskTypeFilter",
	props: {
		value: {},
		facets: {}
	},
	emits: ["apply"],
	setup(e, { emit: t }) {
		let r = e, s = t, c = D(() => Gn(r.value)), l = v([]), u = v(""), d = D(() => !u.value.trim()), f = D(() => Vn(r.facets, [...c.value, ...l.value], u.value)), m = v(""), h = D(() => f.value.find((e) => e.key === m.value) || f.value[0]), _ = D(() => d.value && h.value ? [h.value] : f.value);
		i(c, (e) => {
			l.value = [...e], m.value = Vn(r.facets, e).find((t) => t.options.some((t) => t.value === e[0]))?.key || "";
		}, { immediate: !0 });
		function y(e) {
			return e.filter((e) => l.value.includes(e.value)).length;
		}
		function x(e) {
			let t = e.map((e) => e.value);
			l.value = y(e) === e.length ? l.value.filter((e) => !t.includes(e)) : [.../* @__PURE__ */ new Set([...l.value, ...t])];
		}
		return (e, t) => (n(), N("form", {
			class: "tc-type-filter",
			onSubmit: t[3] ||= T((e) => s("apply", l.value.join(",")), ["prevent"])
		}, [
			a(S("input", {
				"onUpdate:modelValue": t[0] ||= (e) => u.value = e,
				"aria-label": "搜索任务类型",
				placeholder: "搜索类型名称或代码",
				type: "search",
				autocomplete: "off"
			}, null, 512), [[A, u.value]]),
			S("div", { class: E(["tc-type-body", { "is-searching": !d.value }]) }, [d.value ? (n(), N("div", qn, [(n(!0), N(g, null, o(f.value, (e) => (n(), N("button", {
				key: e.key,
				type: "button",
				"aria-pressed": e.key === h.value?.key,
				onClick: (t) => m.value = e.key
			}, [P(b(e.label) + " ", 1), y(e.options) ? (n(), N("span", {
				key: 0,
				"aria-label": `已选 ${y(e.options)} 项`
			}, b(y(e.options)), 9, Yn)) : p("", !0)], 8, Jn))), 128))])) : p("", !0), S("div", Xn, [_.value.length ? p("", !0) : (n(), N("p", Zn, "没有匹配的任务类型")), (n(!0), N(g, null, o(_.value, (e) => (n(), N("section", {
				key: e.key,
				"aria-label": e.label
			}, [S("div", $n, [S("h3", null, b(e.label), 1), d.value ? (n(), N("button", {
				key: 0,
				class: "ui-link",
				type: "button",
				onClick: (t) => x(e.options)
			}, b(y(e.options) === e.options.length ? "取消全选本组" : "全选本组"), 9, er)) : p("", !0)]), S("div", tr, [(n(!0), N(g, null, o(e.options, (e) => (n(), N("label", {
				key: e.value,
				class: "tc-filter-option",
				title: e.value
			}, [
				a(S("input", {
					"onUpdate:modelValue": t[1] ||= (e) => l.value = e,
					type: "checkbox",
					value: e.value
				}, null, 8, rr), [[C, l.value]]),
				S("span", ir, b(e.label), 1),
				e.count == null ? p("", !0) : (n(), N("span", ar, b(e.count), 1))
			], 8, nr))), 128))])], 8, Qn))), 128))])], 2),
			S("div", or, [
				S("span", sr, b(l.value.length ? `已选 ${l.value.length} 种类型` : "全部类型"), 1),
				S("button", {
					type: "button",
					disabled: !l.value.length,
					onClick: t[2] ||= (e) => l.value = []
				}, "清空选择", 8, cr),
				t[4] ||= S("button", { type: "submit" }, "应用筛选", -1)
			])
		], 32));
	}
}), [["__scopeId", "data-v-760fb92d"]]), ur = {
	key: 0,
	class: "tc-filter-field"
}, dr = ["for"], fr = [
	"id",
	"value",
	"inputmode",
	"placeholder"
], pr = ["aria-label"], mr = ["name", "checked"], hr = { class: "tc-filter-option-label" }, gr = [
	"name",
	"value",
	"checked",
	"onChange",
	"onClick"
], _r = { class: "tc-filter-option-label" }, vr = {
	key: 0,
	class: "tc-filter-option-count"
}, yr = {
	key: 2,
	class: "tc-filter-date-range"
}, br = { class: "tc-filter-field" }, xr = ["for"], Sr = ["id", "value"], Cr = { class: "tc-filter-field" }, wr = ["for"], Tr = ["id", "value"], Er = { class: "tc-filter-footer" }, Dr = ["disabled"], Or = /* @__PURE__ */ t({
	__name: "TaskFilterFields",
	props: {
		column: {},
		modelValue: {},
		facets: {}
	},
	emits: ["update:modelValue", "done"],
	setup(e, { emit: t }) {
		let r = e, i = t, a = u(), s = D(() => r.column.fields[0]), c = D(() => r.modelValue[s.value]), l = {
			task_type: "全部类型",
			status: "全部状态",
			target_status: "全部目标状态",
			run_count: "全部次数",
			stage: "全部步骤"
		}, d = {
			stopping: "请求停止",
			cancelling: "请求取消"
		}, f = D(() => {
			let e = r.column.group || "", t = r.facets[e] || [], n = new Map(t.map((e) => [e.value, e])), i = /* @__PURE__ */ new Set([
				...Object.keys(U[e] || {}),
				...t.map((e) => e.value),
				...c.value ? [c.value] : []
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
			return [...i].filter((t) => !!t && (e !== "status" || a.includes(t) || t === c.value)).map((t) => ({
				value: t,
				text: e === "status" && d[t] || n.get(t)?.label || (t.includes(",") ? Wn(r.column, {
					...r.modelValue,
					[s.value]: t
				}, r.facets) : H(e, t)),
				count: n.get(t)?.count
			}));
		});
		function m(e, t) {
			i("update:modelValue", {
				...r.modelValue,
				[e]: t
			});
		}
		function h(e, t) {
			m(s.value, e), t.detail > 0 && i("done");
		}
		function _() {
			i("update:modelValue", Kn(r.column, r.modelValue)), i("done");
		}
		return (t, r) => e.column.key === "type" ? (n(), x(lr, {
			key: 0,
			value: e.modelValue.type,
			facets: e.facets.task_type || [],
			onApply: r[0] ||= (e) => {
				m("type", e), i("done");
			}
		}, null, 8, ["value", "facets"])) : (n(), N("form", {
			key: 1,
			class: "tc-filter-fields",
			onSubmit: r[6] ||= T((e) => i("done"), ["prevent"])
		}, [e.column.kind === "search" ? (n(), N("div", ur, [S("label", { for: `${j(a)}-search` }, b(e.column.key === "task_id" ? "任务 ID" : e.column.label), 9, dr), S("input", {
			id: `${j(a)}-search`,
			value: c.value,
			type: "search",
			inputmode: e.column.key === "task_id" ? "numeric" : void 0,
			placeholder: e.column.placeholder,
			onInput: r[1] ||= (e) => m(s.value, e.target.value)
		}, null, 40, fr)])) : e.column.kind === "select" ? (n(), N("div", {
			key: 1,
			class: "tc-filter-options",
			role: "radiogroup",
			"aria-label": e.column.label
		}, [S("label", { class: E(["tc-filter-option", { "is-selected": !c.value }]) }, [S("input", {
			type: "radio",
			name: j(a),
			value: "",
			checked: !c.value,
			onChange: r[2] ||= (e) => m(s.value, ""),
			onClick: r[3] ||= (e) => h("", e)
		}, null, 40, mr), S("span", hr, b(l[e.column.group || ""] || "全部"), 1)], 2), (n(!0), N(g, null, o(f.value, (e) => (n(), N("label", {
			key: e.value,
			class: E(["tc-filter-option", { "is-selected": c.value === e.value }])
		}, [
			S("input", {
				type: "radio",
				name: j(a),
				value: e.value,
				checked: c.value === e.value,
				onChange: (t) => m(s.value, e.value),
				onClick: (t) => h(e.value, t)
			}, null, 40, gr),
			S("span", _r, b(e.text), 1),
			e.count == null ? p("", !0) : (n(), N("span", vr, b(e.count), 1))
		], 2))), 128))], 8, pr)) : (n(), N("div", yr, [
			r[7] ||= S("p", { class: "tc-filter-hint" }, "按创建日期筛选任务。", -1),
			S("div", br, [S("label", { for: `${j(a)}-from` }, "创建日期起", 8, xr), S("input", {
				id: `${j(a)}-from`,
				value: e.modelValue.created_from,
				type: "date",
				onInput: r[4] ||= (e) => m("created_from", e.target.value)
			}, null, 40, Sr)]),
			S("div", Cr, [S("label", { for: `${j(a)}-to` }, "创建日期止", 8, wr), S("input", {
				id: `${j(a)}-to`,
				value: e.modelValue.created_to,
				type: "date",
				onInput: r[5] ||= (e) => m("created_to", e.target.value)
			}, null, 40, Tr)])
		])), S("div", Er, [S("button", {
			type: "button",
			class: "ui-link",
			disabled: !j(Un)(e.column, e.modelValue),
			onClick: _
		}, "清除此列", 8, Dr), r[8] ||= S("button", {
			type: "submit",
			class: "ui-button"
		}, "完成", -1)])], 32));
	}
}), kr = { class: "tc-mobile-filters" }, Ar = { class: "tc-filter-column-picker" }, jr = ["value"], Mr = /* @__PURE__ */ t({
	__name: "TaskFilters",
	props: {
		modelValue: {},
		facets: {},
		open: { type: Boolean }
	},
	emits: ["update:modelValue", "update:open"],
	setup(e, { emit: t }) {
		let i = e, s = t, c = v(Hn[0].key), u = D(() => Hn.find((e) => e.key === c.value)), d = D(() => Hn.filter((e) => Un(e, i.modelValue)).length);
		return (t, i) => (n(), N("div", kr, [l(Me, {
			label: "任务条件",
			wide: c.value === "type",
			"trigger-label": d.value ? `筛选（${d.value}）` : "筛选",
			active: d.value > 0,
			open: e.open,
			"onUpdate:open": i[3] ||= (e) => s("update:open", e)
		}, {
			default: r(() => [S("label", Ar, [i[4] ||= P("筛选列", -1), a(S("select", { "onUpdate:modelValue": i[0] ||= (e) => c.value = e }, [(n(!0), N(g, null, o(j(Hn), (t) => (n(), N("option", {
				key: t.key,
				value: t.key
			}, b(t.label) + b(j(Un)(t, e.modelValue) ? " · 已筛选" : ""), 9, jr))), 128))], 512), [[m, c.value]])]), (n(), x(Or, {
				key: c.value,
				column: u.value,
				"model-value": e.modelValue,
				facets: e.facets,
				"onUpdate:modelValue": i[1] ||= (e) => s("update:modelValue", e),
				onDone: i[2] ||= (e) => s("update:open", !1)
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
}), Nr = /* @__PURE__ */ t({
	__name: "TaskColumnFilter",
	props: {
		column: {},
		modelValue: {},
		facets: {},
		open: { type: Boolean }
	},
	emits: ["update:modelValue", "update:open"],
	setup(e, { emit: t }) {
		let i = t;
		return (t, a) => (n(), x(Me, {
			label: e.column.label,
			wide: e.column.key === "type",
			active: j(Un)(e.column, e.modelValue),
			summary: j(Wn)(e.column, e.modelValue, e.facets),
			open: e.open,
			"onUpdate:open": a[2] ||= (e) => i("update:open", e)
		}, {
			default: r(() => [l(Or, {
				column: e.column,
				"model-value": e.modelValue,
				facets: e.facets,
				"onUpdate:modelValue": a[0] ||= (e) => i("update:modelValue", e),
				onDone: a[1] ||= (e) => i("update:open", !1)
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
}), Pr = /* @__PURE__ */ new Set([
	"failed",
	"attention_required",
	"request_unknown",
	"manual_reconcile",
	"password_confirmation_pending"
]), Fr = /* @__PURE__ */ new Set([
	"running",
	"waiting",
	"stopping",
	"cancelling",
	"settling"
]), Ir = /* @__PURE__ */ new Set([
	"cancelled",
	"stopped",
	"interrupted"
]), Lr = {
	email_verification_pending: "待验证或补全",
	credential_pending_confirmation: "凭证待核验"
};
function Rr(e, t, n) {
	let r = `${e === "status" ? "执行状态" : "目标状态"}：${H(e, t)}${t ? `（${t}）` : ""}`;
	return n && n !== t ? `${r} · 原始状态：${n}` : r;
}
function zr(e) {
	return e.next_actions?.some((e) => e.action === "await_child") ? "等待子任务" : "等待中";
}
function Br(e) {
	let t = String(e.status || ""), n = String(e.target_status || ""), r = {
		label: H("status", t),
		tone: ie(t),
		title: Rr("status", t, e.internal_status)
	};
	e.debug_pause ? (r.label = "已暂停", r.tone = "warning", r.secondary = "等待结束调试", r.title = `调试暂停 · ${r.title}`) : ["queued", "pending"].includes(t) ? (r.label = "排队中", r.tone = "warning", r.secondary = we(e) || void 0) : Fr.has(t) ? (r.label = "进行中", t === "waiting" && (r.secondary = we(e) || zr(e)), ["stopping", "cancelling"].includes(t) && (r.secondary = "停止中"), t === "settling" && (r.secondary = "收尾中")) : t === "success" ? r.label = "已完成" : t === "partial_success" ? r.label = "部分完成" : Pr.has(t) ? (r.label = "失败", r.tone = "danger") : Ir.has(t) && (r.label = "已停止");
	let i = !e.debug_pause && (Pr.has(n) && Pr.has(t) || n === "completed" && t === "success" || n === "in_progress" && Fr.has(t) || n === "pending" && [
		"queued",
		"pending",
		"waiting"
	].includes(t) || n === "cancelled" && ["cancelled", "stopped"].includes(t));
	return {
		execution: r,
		target: !n || i ? null : {
			label: Lr[n] || H("target_status", n),
			tone: ie(n),
			title: Rr("target_status", n, e.internal_target_status)
		}
	};
}
// src/features/tasks/resultSummary.ts
var Z = (e, t = "neutral", n) => ({
	label: e,
	...n ? { secondary: n } : {},
	tone: t
}), Vr = (e) => Array.isArray(e) ? e.map(W) : [], Q = (e) => String(e || "").toLowerCase(), $ = /* @__PURE__ */ new Set([
	"unknown",
	"request_unknown",
	"attention_required",
	"manual_reconcile",
	"unconfirmed",
	"password_confirmation_pending",
	"credential_pending_confirmation"
]), Hr = /* @__PURE__ */ new Set([
	"failed",
	"error",
	"deactivated"
]);
function Ur(e) {
	let t = e.error_info;
	if (!t) return !1;
	for (let e of ["cause_code", "code"]) {
		let n = Q(t[e]).trim();
		if (n) {
			if ($.has(n) || ["unknown.unclassified", "task.pending"].includes(n) || /(?:_receipt_missing|_failure_diagnostics_missing|_evidence_missing|_unconfirmed|_request_unknown|\.confirmation|\.safety)$/.test(n)) return !1;
			if (ke({ [e]: n }) !== ke()) return !0;
		}
	}
	return !1;
}
var Wr = {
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
}, Gr = {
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
function Kr(e, t) {
	let n = W(e.result_summary), r = Q(e.status), i = Q(n.extraction_status), a = Q(n.payment_status);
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
	].includes(r) ? Z("提链成功", "warning", "后续已中断") : $.has(r) || $.has(Q(e.internal_status)) ? Z("提链成功", "warning", "后续待确认") : ["failed", "partial_success"].includes(r) ? Z("提链成功", "danger", "后续失败") : Z("提链成功", "success") : Hr.has(i) || Ur(e) ? Z(t, "danger") : $.has(i) ? Z("提链待确认", "warning") : ["pending", "queued"].includes(i) ? Z("等待提链", "warning") : i === "running" ? Z("提链中", "active") : r === "cancelled" ? Z("已取消") : ["stopped", "interrupted"].includes(r) ? Z("执行已中断", "warning") : $.has(r) || $.has(Q(e.internal_status)) ? Z("提链待确认", "warning") : e.error_message || e.error_info || n.ok === !1 || r === "failed" ? Z(t, "danger") : n.ok === !0 ? Z("提链流程完成", "success") : Z("提链结果缺失", "warning");
}
function qr(e, t) {
	let n = W(e.result_summary), r = Q(e.status), i = Array.isArray(n.plan_check_countries) && n.plan_check_countries.length === 0, a = i ? [] : Vr(n.plan_check_country_results).filter((e) => e.country), o = a.length ? a.filter((e) => e.status === "success").length : Number(n.country_success_count || 0), s = a.length ? a.filter((e) => ["failed", "cancelled"].includes(Q(e.status))).length : !i && Array.isArray(n.failed_countries) ? n.failed_countries.length : 0, c = a.length || (i ? 0 : Number(n.country_total_count || 0)), l = a.length ? a.flatMap((e) => {
		let t = e.status === "success", n = W(e.result);
		return !t && !e.last_success_at ? [] : Vr(n.account_promotions).map((e) => ({
			...e,
			stale: !t || e.stale === !0
		}));
	}) : Vr(n.account_promotions), u = l.some((e) => e.stale === !0) || a.some((e) => e.status !== "success" && e.last_success_at && Object.keys(W(e.result)).length > 0);
	if (s > 0 && o > 0 || !i && n.plan_check_partial === !0) return Z("部分失败", "warning", u ? "含历史数据" : void 0);
	if (c > 0 && s >= c) return u ? Z("查询失败", "danger", "含历史数据") : Z(t, "danger");
	if (Ur(e)) return Z(t, "danger");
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
function Jr(e, t = "执行异常") {
	let n = W(e.result_summary), r = Q(e.status), i = e.task_type, a = t && [...t].length <= 10 ? t : "执行异常";
	if (e.debug_pause) return Z("调试已暂停", "warning");
	if (["queued", "pending"].includes(r)) {
		let t = e.admission_wait_reasons?.[0]?.code || e.admission_wait_reason || "";
		return Z(Wr[String(t)] || "等待执行", "warning");
	}
	if (r === "waiting") {
		let t = e.admission_wait_reasons?.[0]?.code || e.admission_wait_reason || "";
		return Z(Wr[String(t)] || zr(e), "warning");
	}
	if (r === "running") return Z("执行中", "active");
	if (["stopping", "cancelling"].includes(r)) return Z("正在停止", "warning");
	if (r === "settling") return Z("正在收尾", "active");
	if (i === "extract_link") return Kr(e, a);
	if (i === "email_change" && n.email_change_confirmed === !0) return Z("邮箱已换绑", "success", W(n.post_change_live_check).accepted ? "刷新已排队" : "刷新待处理");
	if (i === "codex_retry" && n.ok === !0) {
		let e = Q(W(n.sub2api_sync).status);
		return e === "failed" ? Z("授权成功", "warning", "同步失败") : e === "cancelled" ? Z("授权成功", "warning", "同步已停止") : e === "success" ? Z("授权成功", "success", "同步已完成") : Z("授权成功", "success", n.credential_confirmed === !0 ? "凭证已确认" : void 0);
	}
	if (i === "codex_token_refresh" && n.ok === !0) return Z("令牌已刷新", n.sub2_sync === "failed" ? "warning" : "success", n.sub2_sync === "failed" ? "同步失败" : void 0);
	if (i === "sub2api_manual_upload" && n.uploaded === !0 && (r !== "success" || n.ok === !1)) return Z("上传已完成", "warning", "回写待确认");
	if (i === "sub2api_sync" && n.superseded === !0) return Z("新凭证已接续");
	if (i === "account_inspection") {
		if (n.inspection_outcome === "deactivated_skipped") return Z("已废账号跳过");
		if (n.inspection_outcome === "deleted_skipped") return Z("已删账号跳过");
		if (n.inspection_outcome === "valid") return Z("令牌本地有效", "success");
		if (n.inspection_outcome === "refreshed") return Z("令牌已刷新", n.plan_ok === !1 ? "warning" : "success", n.plan_ok === !1 ? "查套餐失败" : void 0);
	}
	if (i === "plan_check") return qr(e, a);
	if (r === "cancelled") return Z("已取消");
	if (["stopped", "interrupted"].includes(r)) return Z("执行已中断", "warning");
	if (Ur(e)) return Z(a, "danger");
	if ($.has(r) || $.has(Q(e.internal_status)) || $.has(Q(n.status))) return Z("结果待确认", "warning");
	if (["deactivated", "account_deactivated"].includes(Q(e.target_status)) || r === "deactivated") return Z("账号已停用", "danger");
	let o = i === "sub2api_scan" || i === "c2a_scan";
	if (e.error_message || e.error_info || Hr.has(r) || !o && n.ok === !1) return Z(a, "danger");
	if (r === "partial_success") return Z("部分完成", "warning");
	if (o) return r === "success" ? Z(i === "c2a_scan" && n.continuation_only === !0 ? "接续检查完成" : Gr[i], "success") : Z("扫描未完成", "warning");
	if (i === "registration" || i === "registration_resume") {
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
	return i === "deactivation_mail" && typeof n.detected == "boolean" ? Z(n.detected ? "发现封号邮件" : "未见封号邮件", n.detected ? "warning" : "neutral") : i === "live_check" && n.ok === !0 ? Z("账号正常", "success") : i === "token_refresh" && n.ok === !0 ? Z("令牌已刷新", "success") : i === "account_inspection_batch" && Number(n.failed_count) > 0 ? Z("巡检已完成", "warning", "存在失败") : r === "success" || n.ok === !0 ? Z(Gr[i] || "任务已完成", "success") : Z("结果未记录");
}
// src/features/tasks/TaskResultCell.vue
var Yr = /* @__PURE__ */ t({
	__name: "TaskResultCell",
	props: { task: {} },
	setup(e) {
		let t = e, i = D(() => Jr(t.task, ke(t.task.error_info))), a = D(() => [...new Set([
			B(t.task),
			t.task.error_info?.display_code,
			t.task.error_info?.cause_display_code,
			t.task.error_info || t.task.error_message ? ae(t.task.error_info, t.task.error_message) : "",
			t.task.error_message,
			t.task.error_code,
			t.task.error_info?.code,
			t.task.error_info?.cause_code
		].filter((e) => !!e))]);
		return (e, t) => (n(), x(Le, w(i.value, { title: a.value.join("\n") }), {
			details: r(() => [(n(!0), N(g, null, o(a.value, (e, t) => (n(), N("p", { key: t }, b(e), 1))), 128))]),
			_: 1
		}, 16, ["title"]));
	}
}), Xr = ["aria-busy"], Zr = [
	"checked",
	"indeterminate",
	"disabled"
], Qr = {
	"data-label": "选择",
	class: "ui-col-check"
}, $r = [
	"checked",
	"aria-label",
	"onChange"
], ei = { "data-label": "ID" }, ti = ["onClick"], ni = { "data-label": "类型" }, ri = { "data-label": "目标" }, ii = { key: 0 }, ai = {
	key: 1,
	class: "tc-muted-placeholder"
}, oi = {
	key: 1,
	class: "tc-muted-placeholder",
	"aria-label": "无目标"
}, si = { "data-label": "执行状态" }, ci = ["title"], li = ["title"], ui = { "data-label": "目标状态" }, di = ["title"], fi = {
	key: 1,
	class: "tc-cell-line tc-muted-placeholder",
	"aria-label": "无额外目标状态"
}, pi = { "data-label": "批次 / 触发" }, mi = ["onClick"], hi = { "data-label": "运行次数" }, gi = { "data-label": "当前步骤" }, _i = {
	"data-label": "创建 / 完成",
	class: "ui-time"
}, vi = { "data-label": "结果 / 错误" }, yi = { "data-label": "操作" }, bi = { class: "ui-row-actions tc-row-actions" }, xi = ["onClick"], Si = ["disabled", "onClick"], Ci = ["disabled", "onClick"], wi = ["disabled", "onClick"], Ti = /* @__PURE__ */ t({
	__name: "TaskTable",
	props: {
		items: {},
		selected: {},
		loading: { type: Boolean },
		error: {},
		busy: { type: Boolean },
		filters: { default: ne },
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
	setup(e, { expose: t, emit: i }) {
		let a = e, s = i, c = D(() => a.items.length > 0 && a.items.every((e) => a.selected.has(e.id))), u = D(() => !c.value && a.items.some((e) => a.selected.has(e.id))), d = D(() => a.items.map((e) => ({
			task: e,
			...Br(e)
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
		], { widths: m, resize: h, resizeWithKeyboard: v, resetColumns: y } = Pe({
			defaults: [
				40,
				72,
				148,
				198,
				108,
				112,
				145,
				88,
				204,
				176,
				170,
				145
			],
			storageKey: "turb_task_center_columns",
			min: 65,
			max: 800,
			savedMin: 40
		});
		function C(e) {
			return e.account_id ? `账号 #${e.account_id}` : e.attempt_id ? `注册尝试 #${e.attempt_id}` : "";
		}
		function ee(e) {
			return String(e.email_snapshot || e.email || "").trim();
		}
		function w(e) {
			return J(e) || e.current_stage_label || H("stage", e.current_stage);
		}
		function T(e) {
			return [
				e.current_stage_label || H("stage", e.current_stage),
				J(e),
				L(e.duration_ms)
			].filter(Boolean).join(" · ");
		}
		function O(e) {
			return String(e.bulk_batch_id || W(e.bulk_context).batch_id || "");
		}
		function k(e) {
			return String(e.bulk_round_id || W(e.bulk_context).round_id || "");
		}
		return t({ resetColumns: y }), (t, i) => (n(), N("div", {
			class: "ui-table-scroll tc-table-scroll",
			tabindex: "0",
			"aria-label": "任务列表，可横向滚动",
			"aria-busy": e.loading
		}, [S("table", {
			class: "ui-table ui-table--sticky-end ui-table--cards tc-table",
			style: _({ "--ui-table-width": `${j(m).reduce((e, t) => e + t, 0)}px` })
		}, [
			i[3] ||= S("caption", { class: "ui-sr-only" }, "任务中心列表，选择任务可批量操作", -1),
			S("colgroup", null, [(n(!0), N(g, null, o(j(m), (e, t) => (n(), N("col", {
				key: t,
				style: _({ width: `${e}px` })
			}, null, 4))), 128))]),
			S("thead", null, [S("tr", null, [(n(), N(g, null, o(f, (t, r) => S("th", {
				key: t,
				scope: "col",
				class: E({ "ui-col-check": r === 0 })
			}, [r === 0 ? (n(), N("input", {
				key: 0,
				type: "checkbox",
				"aria-label": "全选当前页任务",
				checked: c.value,
				indeterminate: u.value,
				disabled: !e.items.length,
				onChange: i[0] ||= (e) => s("selectPage", e.target.checked)
			}, null, 40, Zr)) : (n(), N(g, { key: 1 }, [j(Hn)[r - 1] ? (n(), x(Nr, {
				key: 0,
				column: j(Hn)[r - 1],
				"model-value": e.filters,
				facets: e.facets,
				open: e.openFilter === j(Hn)[r - 1].key,
				"onUpdate:modelValue": i[1] ||= (e) => s("update:filters", e),
				"onUpdate:open": (e) => s("update:openFilter", e ? j(Hn)[r - 1].key : null)
			}, null, 8, [
				"column",
				"model-value",
				"facets",
				"open",
				"onUpdate:open"
			])) : (n(), N(g, { key: 1 }, [P(b(t), 1)], 64)), r < f.length - 1 ? (n(), x(Fe, {
				key: 2,
				label: t,
				onStart: (e) => j(h)(r, e),
				onNudge: (e) => j(v)(r, e)
			}, null, 8, [
				"label",
				"onStart",
				"onNudge"
			])) : p("", !0)], 64))], 2)), 64))])]),
			S("tbody", null, [(n(!0), N(g, null, o(d.value, ({ task: t, execution: i, target: a }) => (n(), N("tr", {
				key: t.id,
				class: E({ "is-selected": e.selected.has(t.id) })
			}, [
				S("td", Qr, [S("input", {
					type: "checkbox",
					checked: e.selected.has(t.id),
					"aria-label": `选择任务 #${t.id}`,
					onChange: (e) => s("select", t.id, e.target.checked)
				}, null, 40, $r)]),
				S("td", ei, [S("button", {
					type: "button",
					class: "ui-link tc-task-id",
					onClick: (e) => s("detail", t.id)
				}, "#" + b(t.id), 9, ti)]),
				S("td", ni, [l(je, { text: j(H)("task_type", t.task_type) }, null, 8, ["text"])]),
				S("td", ri, [C(t) || ee(t) ? (n(), x(je, {
					key: 0,
					text: C(t) || "—",
					secondary: ee(t) || void 0
				}, {
					default: r(() => [C(t) ? (n(), N("strong", ii, b(C(t)), 1)) : (n(), N("span", ai, "—"))]),
					_: 2
				}, 1032, ["text", "secondary"])) : (n(), N("span", oi, "—"))]),
				S("td", si, [S("span", {
					class: E(["ui-badge tc-badge", `ui-badge--${i.tone}`]),
					title: i.title
				}, b(i.label), 11, ci), i.secondary ? (n(), N("span", {
					key: 0,
					class: "tc-subline tc-cell-line",
					title: i.secondary
				}, b(i.secondary), 9, li)) : p("", !0)]),
				S("td", ui, [a ? (n(), N("span", {
					key: 0,
					class: E(["ui-badge tc-badge", `ui-badge--${a.tone}`]),
					title: a.title
				}, b(a.label), 11, di)) : (n(), N("span", fi, "—"))]),
				S("td", pi, [l(je, {
					text: t.batch_title || t.batch_uuid || (O(t) ? "查看批次" : "单任务"),
					secondary: j(H)("trigger", t.trigger)
				}, {
					default: r(() => [O(t) ? (n(), N("button", {
						key: 0,
						type: "button",
						class: "ui-link",
						onClick: (e) => s("batch", O(t), k(t))
					}, b(t.batch_title || t.batch_uuid || "查看批次"), 9, mi)) : (n(), N(g, { key: 1 }, [P(b(t.batch_title || t.batch_uuid || "单任务"), 1)], 64))]),
					_: 2
				}, 1032, ["text", "secondary"])]),
				S("td", hi, [l(je, {
					text: `${t.run_count || 0} 次`,
					secondary: `最近 #${t.last_run_no || "—"}`
				}, null, 8, ["text", "secondary"])]),
				S("td", gi, [l(je, {
					text: w(t),
					secondary: j(L)(t.duration_ms),
					title: T(t),
					tone: j(J)(t) ? "danger" : "neutral"
				}, null, 8, [
					"text",
					"secondary",
					"title",
					"tone"
				])]),
				S("td", _i, [l(je, {
					text: j(Ae)(t.created_at),
					secondary: j(Ae)(t.completed_at)
				}, null, 8, ["text", "secondary"])]),
				S("td", vi, [l(Yr, { task: t }, null, 8, ["task"])]),
				S("td", yi, [S("div", bi, [
					S("button", {
						type: "button",
						class: "ui-link",
						onClick: (e) => s("detail", t.id)
					}, "详情", 8, xi),
					j(G)(t) ? (n(), N("button", {
						key: 0,
						type: "button",
						class: "ui-link",
						disabled: e.busy,
						onClick: (e) => s("action", t, "retry")
					}, "重跑", 8, Si)) : p("", !0),
					j(z)(t) ? (n(), N("button", {
						key: 1,
						type: "button",
						class: "ui-link ui-link--danger",
						disabled: e.busy,
						onClick: (e) => s("action", t, "terminate")
					}, b(t.status === "queued" ? "取消" : "终止"), 9, Ci)) : p("", !0),
					j(me)(t) ? p("", !0) : (n(), N("button", {
						key: 2,
						type: "button",
						class: "ui-link ui-link--danger",
						disabled: e.busy,
						onClick: (e) => s("action", t, "delete")
					}, "删除", 8, wi))
				])])
			], 2))), 128)), e.items.length ? p("", !0) : (n(), x(Ie, {
				key: 0,
				colspan: f.length,
				loading: e.loading,
				error: e.error,
				"loading-title": "正在加载任务记录",
				"loading-text": "正在同步任务状态",
				"error-title": "任务列表加载失败",
				title: "没有匹配的任务",
				text: "可调整筛选条件，或清除全部筛选。",
				"retry-label": "重新加载",
				onRetry: i[2] ||= (e) => s("retry")
			}, null, 8, [
				"colspan",
				"loading",
				"error"
			]))])
		], 4)], 8, Xr));
	}
});
// src/features/tasks/useTaskList.ts
function Ei() {
	let t = c(ne()), n = v(1), r = v(20), a = v(0), o = v([]), s = v({}), l = v(/* @__PURE__ */ new Set()), u = v(!1), d = v(""), p = v(!1), m = D(() => Math.max(1, Math.ceil(a.value / r.value))), h = 0, g = null, _, y, b = 0, x = 0, S = "", C = "", ee = "", w = !1, T = /* @__PURE__ */ new Set([
		"task_id",
		"target",
		"batch",
		"result"
	]), E, O = () => JSON.stringify({ ...t }), k = (e = O()) => w && (S !== e || Date.now() - x >= 3e4);
	function A(t = 0, n = !1) {
		clearTimeout(y);
		let r = ++b, i = () => {
			r === b && p.value && !document.hidden && j({ background: n });
		};
		t ? y = setTimeout(i, t) : e(i);
	}
	let te = () => {
		clearTimeout(_), p.value && !document.hidden && (_ = setTimeout(() => void j({ background: !0 }), 5e3));
	};
	async function j(e = {}) {
		clearTimeout(_), clearTimeout(y), ++b;
		let i = {
			...t,
			page: n.value,
			page_size: r.value
		}, c = JSON.stringify(i), f = O(), p = !!(e.metadata || k(f)), v = ++h;
		g?.abort(), g = new AbortController(), u.value = !e.background || ee !== c;
		try {
			let e = await F.list({
				...i,
				include_facets: +!!p,
				include_batches: 0
			}, g.signal);
			if (v !== h) return;
			if (a.value = Number(e.total || 0), n.value > m.value) {
				n.value = m.value;
				return;
			}
			let t = c + (e.revision || JSON.stringify(e.items));
			if (C !== t) {
				o.value = e.items || [], C = t;
				let n = new Set(o.value.map((e) => e.id));
				l.value = new Set([...l.value].filter((e) => n.has(e)));
			}
			e.facets && (s.value = e.facets), p && (x = Date.now(), S = f), ee = c, d.value = "";
		} catch (e) {
			v === h && !Ve(e) && (d.value = e instanceof Error ? e.message : "任务列表加载失败");
		} finally {
			v === h && (u.value = !1, g = null, !p && k() ? A(0, !0) : te());
		}
	}
	function M(e) {
		e !== p.value && (p.value = e, clearTimeout(_), clearTimeout(y), e && !document.hidden ? A(0, !0) : (++b, g?.abort(), ++h, u.value = !1));
	}
	function N(e) {
		e !== w && (w = e, !g && k() && p.value && !document.hidden && A(0, !0));
	}
	function P(e, r = !0) {
		Object.assign(t, r ? {
			...ne(),
			...e
		} : e), n.value = 1, l.value = /* @__PURE__ */ new Set();
	}
	function I(e, t) {
		let n = new Set(l.value);
		t ? n.add(e) : n.delete(e), l.value = n;
	}
	function L(e) {
		l.value = new Set(e ? o.value.map((e) => e.id) : []);
	}
	i(() => ({
		...t,
		page: n.value,
		page_size: r.value
	}), (e, r) => {
		l.value = /* @__PURE__ */ new Set(), clearTimeout(_);
		let i = Object.keys(t).filter((t) => e[t] !== r[t]);
		if (i.length && (s.value = {}, S = "", E = i.every((e) => T.has(e)) && e.page_size === r.page_size ? 260 : 0, n.value !== 1)) {
			n.value = 1;
			return;
		}
		let a = E ?? 0;
		E = void 0, ++h, g?.abort(), A(a);
	});
	let R = () => {
		clearTimeout(_), document.hidden ? (++b, clearTimeout(y), g?.abort(), ++h, u.value = !1) : p.value && A(0, !0);
	};
	return document.addEventListener("visibilitychange", R), f(() => {
		++h, ++b, g?.abort(), clearTimeout(_), clearTimeout(y), document.removeEventListener("visibilitychange", R);
	}), {
		filters: t,
		page: n,
		size: r,
		pages: m,
		total: a,
		items: o,
		facets: s,
		selected: l,
		loading: u,
		error: d,
		visible: p,
		refresh: j,
		setVisible: M,
		setFacetsVisible: N,
		applyFilters: P,
		toggle: I,
		togglePage: L
	};
}
// src/features/tasks/TaskCenter.vue?vue&type=script&setup=true&lang.ts
var Di = {
	class: "tc-root",
	"aria-label": "统一任务中心"
}, Oi = { class: "ui-list tc-workspace" }, ki = {
	class: "ui-list-count tc-count",
	role: "status"
}, Ai = {
	class: "tc-target-search",
	role: "search"
}, ji = ["value", "onKeydown"], Mi = {
	key: 0,
	class: "tc-selection",
	role: "status"
}, Ni = {
	key: 1,
	class: "tc-bulk-actions",
	role: "group",
	"aria-label": "选中任务批量操作"
}, Pi = ["disabled", "onClick"], Fi = ["title"], Ii = ["disabled"], Li = ["role"], Ri = {
	key: 1,
	class: "tc-skipped-feedback"
}, zi = /* @__PURE__ */ t({
	__name: "TaskCenter",
	props: { notify: { type: Function } },
	emits: ["batch", "changed"],
	setup(t, { expose: s, emit: c }) {
		let u = t, f = c, m = Ei(), { filters: _, page: y, size: x, pages: C, total: w, items: O, facets: k, selected: A, loading: M, error: P, visible: ne } = m, L = v(null), R = v(null), z = v(!1), B = v(null), ie = v(null), V = v(_.target || ""), H;
		i(() => _.target, (e) => {
			clearTimeout(H), V.value = e || "";
		}), ee(() => clearTimeout(H)), i(B, (e) => {
			m.setFacetsVisible(e === "mobile" || Hn.some((t) => t.key === e && t.kind === "select"));
		});
		let U = D(() => Hn.filter((e) => Un(e, _))), ae = D(() => !!_.team_id), oe = D(() => {
			let e = U.value.map((e) => {
				let t = `${e.label}：${Wn(e, _, k.value)}`, n = e.key === "type" ? Gn(_.type).length : 0;
				return {
					key: e.key,
					label: n > 2 ? `类型：已选 ${n} 种` : t,
					title: t,
					removeLabel: `清除${e.label}筛选`
				};
			});
			if (_.team_id) {
				let t = `Team：#${_.team_id}`;
				e.push({
					key: "team_id",
					label: t,
					title: t,
					removeLabel: "清除 Team 筛选"
				});
			}
			return e;
		}), G = v([]), K = D(() => O.value.filter((e) => A.value.has(e.id))), se = D(() => Object.fromEntries([
			"retry",
			"cancel",
			"terminate",
			"delete"
		].map((e) => [e, K.value.filter((t) => re(t, e)).length]))), q = {
			retry: "重跑",
			cancel: "取消排队",
			terminate: "终止运行",
			delete: "删除"
		}, ce = Intl.DateTimeFormat().resolvedOptions().timeZone;
		function le(e) {
			Object.assign(_, e);
		}
		function ue(e) {
			clearTimeout(H);
			let t = e.trim();
			t !== (_.target || "") && le({
				..._,
				target: t
			});
		}
		function de(e) {
			V.value = e, clearTimeout(H), H = setTimeout(() => ue(e), 250);
		}
		function fe() {
			clearTimeout(H), V.value = "", ue(""), ie.value?.focus();
		}
		function pe(e) {
			if (e === "team_id") {
				le({
					..._,
					team_id: ""
				});
				return;
			}
			let t = Hn.find((t) => t.key === e);
			t && le(Kn(t, _));
		}
		function J() {
			_.team_id && window.TeamsPage?.navigate?.({
				view: "detail",
				team_id: _.team_id,
				section: "invitations"
			});
		}
		function Y(e, t, n) {
			L.value?.open(e, t, n);
		}
		async function he(t = {}) {
			t.filters && (t.taskId || L.value?.close?.(), m.applyFilters(t.filters)), t.taskId && (await e(), Y(t.taskId, t.runId, t.stepId));
		}
		function ge(e) {
			e || (B.value = null), m.setVisible(e);
		}
		function _e() {
			L.value?.close();
		}
		async function ve(e = {}) {
			ne.value && await m.refresh(e);
		}
		function ye() {
			ve(), f("changed");
		}
		async function be(e, t) {
			if (!z.value && !(t === "delete" && me(e))) {
				if (t !== "retry") {
					let n = t === "delete" ? `确定删除任务 #${e.id}？\n\n任务会从任务中心隐藏，历史审计记录仍会保留。` : e.status === "queued" ? `确定取消排队中的任务 #${e.id}？` : `确定终止任务 #${e.id}？\n\n任务会立即收口，已发出的远端请求证据会保留。`;
					if (!window.confirm(n)) return;
				}
				z.value = !0, G.value = [];
				try {
					let n = await F.action(e.id, t), r = W(n.data || n), i = t === "retry" ? r.round_id || r.bulk_round_id ? "重跑已受理，已创建所属批次的新轮次" : "任务已重新入队" : t === "delete" ? "任务已删除" : n.state === "cancelled" ? "任务已取消" : "任务已终止，原请求证据已保留";
					Be(i, void 0, u.notify), A.value.delete(e.id), await ve(), f("changed");
				} catch (e) {
					Be(`${q[t]}失败：${e instanceof Error ? e.message : String(e)}`, void 0, u.notify);
				} finally {
					z.value = !1;
				}
			}
		}
		async function xe(e) {
			if (z.value) return;
			let t = K.value.filter((t) => re(t, e));
			if (!t.length) return;
			let n = e === "retry" ? "原任务记录和运行日志会保留，废号或无重跑来源的任务会跳过。" : e === "cancel" ? "只取消尚未开始的排队任务。" : e === "delete" ? "任务会从任务中心隐藏，历史审计记录仍会保留。" : "运行中的任务会立即收口，已发出的远端请求证据会保留。";
			if (window.confirm(`确定${q[e]}选中的 ${t.length} 个任务吗？\n\n${n}`)) {
				z.value = !0, G.value = [];
				try {
					let n = t.map((e) => e.id), r = e === "terminate" ? await F.bulk(e, n, { onAccepted: (e) => {
						Be(`终止请求已受理，正在等待结果（命令 ${e.command_id}）`, void 0, u.notify);
					} }) : await F.bulk(e, n), i = Array.isArray(r.accepted) ? r.accepted : [];
					G.value = (r.skipped || []).map((e) => ({
						id: e.task_id,
						message: e.error || e.message || "操作未接受"
					}));
					let a = Number(r.accepted_count ?? i.length), o = "";
					if (e === "cancel") {
						let e = i.filter((e) => e.state === "cancelled").length, t = i.filter((e) => e.state === "cancelling").length;
						o = `已取消 ${e} 个，取消中 ${t} 个${a - e - t > 0 ? `，已受理 ${a - e - t} 个` : ""}`;
					} else o = `已${q[e]} ${a} 个`;
					let s = new Set(i.map((e) => String(e.task_id)));
					A.value = new Set([...A.value].filter((e) => !s.has(String(e)))), G.value.length && (o += `，跳过 ${G.value.length} 个`), Be(o, void 0, u.notify), await ve(), f("changed");
				} catch (t) {
					Be(t instanceof I ? t.message : `${q[e]}失败：${t instanceof Error ? t.message : String(t)}`, void 0, u.notify);
				} finally {
					z.value = !1;
				}
			}
		}
		return s({
			open: he,
			refresh: ve,
			closeDetail: _e,
			setVisible: ge
		}), (e, t) => (n(), N(g, null, [a(S("section", Di, [S("div", Oi, [
			l(ze, { filtered: U.value.length > 0 || ae.value }, {
				actions: r(() => [
					j(_).team_id ? (n(), N("button", {
						key: 0,
						type: "button",
						class: "ui-button",
						onClick: J
					}, "返回该 Team")) : p("", !0),
					l(Mr, {
						"model-value": j(_),
						facets: j(k),
						open: B.value === "mobile",
						"onUpdate:modelValue": le,
						"onUpdate:open": t[2] ||= (e) => B.value = e ? "mobile" : null
					}, null, 8, [
						"model-value",
						"facets",
						"open"
					]),
					U.value.length || ae.value ? (n(), N("button", {
						key: 1,
						type: "button",
						class: "ui-link",
						onClick: t[3] ||= (e) => j(m).applyFilters({})
					}, "清除全部筛选")) : p("", !0),
					S("span", {
						class: "tc-timezone",
						title: j(ce)
					}, "时间按 " + b(j(ce)) + " 显示", 9, Fi),
					S("button", {
						type: "button",
						class: "ui-link",
						onClick: t[4] ||= (e) => R.value?.resetColumns()
					}, "恢复列宽"),
					S("button", {
						id: "btnRefreshTasksV2",
						type: "button",
						class: "ui-button ui-refresh-button",
						disabled: j(M),
						onClick: t[5] ||= (e) => j(m).refresh()
					}, b(j(M) ? "刷新中…" : "刷新"), 9, Ii)
				]),
				default: r(() => [
					S("span", ki, b(j(w).toLocaleString()) + " 个任务", 1),
					S("div", Ai, [S("input", {
						ref_key: "targetInput",
						ref: ie,
						type: "search",
						value: V.value,
						placeholder: "搜索目标邮箱 / 账号...",
						"aria-label": "搜索任务目标",
						autocomplete: "off",
						onInput: t[0] ||= (e) => de(e.target.value),
						onKeydown: [t[1] ||= h(T((e) => ue(V.value), ["prevent"]), ["enter"]), h(T(fe, ["prevent"]), ["esc"])]
					}, null, 40, ji), V.value ? (n(), N("button", {
						key: 0,
						type: "button",
						class: "tc-target-search__clear",
						"aria-label": "清空目标搜索",
						title: "清空目标搜索",
						onClick: fe
					}, "×")) : p("", !0)]),
					K.value.length ? (n(), N("span", Mi, "已选 " + b(K.value.length) + " 项", 1)) : p("", !0),
					K.value.length ? (n(), N("div", Ni, [(n(), N(g, null, o([
						"retry",
						"cancel",
						"terminate",
						"delete"
					], (e) => S("button", {
						key: e,
						type: "button",
						class: E(["ui-button", { "ui-button--danger": e === "delete" || e === "terminate" }]),
						disabled: z.value || !se.value[e],
						onClick: (t) => xe(e)
					}, b(q[e]) + b(se.value[e] ? `（${se.value[e]}）` : ""), 11, Pi)), 64))])) : p("", !0),
					l(Ne, {
						items: oe.value,
						onRemove: pe
					}, null, 8, ["items"])
				]),
				_: 1
			}, 8, ["filtered"]),
			j(P) && j(O).length || G.value.length ? (n(), N("div", {
				key: 0,
				class: E(["ui-list-feedback tc-feedback", { "is-error": j(P) && j(O).length }]),
				role: j(P) && j(O).length ? "alert" : "status"
			}, [j(P) && j(O).length ? (n(), N(g, { key: 0 }, [S("span", null, b(j(P)), 1), S("button", {
				type: "button",
				class: "ui-link",
				onClick: t[6] ||= (e) => j(m).refresh()
			}, "重试")], 64)) : p("", !0), G.value.length ? (n(), N("div", Ri, [S("details", null, [t[13] ||= S("summary", null, "查看跳过原因", -1), S("ul", null, [(n(!0), N(g, null, o(G.value, (e) => (n(), N("li", { key: e.id }, "#" + b(e.id) + "：" + b(e.message), 1))), 128))])]), S("button", {
				type: "button",
				class: "ui-link tc-feedback-dismiss",
				"aria-label": "关闭跳过原因",
				onClick: t[7] ||= (e) => G.value = []
			}, "关闭")])) : p("", !0)], 10, Li)) : p("", !0),
			l(Ti, {
				ref_key: "table",
				ref: R,
				filters: j(_),
				facets: j(k),
				"open-filter": B.value,
				"onUpdate:openFilter": t[8] ||= (e) => B.value = e,
				"onUpdate:filters": le,
				items: j(O),
				selected: j(A),
				loading: j(M),
				error: j(P),
				busy: z.value,
				onSelect: j(m).toggle,
				onSelectPage: j(m).togglePage,
				onDetail: Y,
				onAction: be,
				onBatch: t[9] ||= (e, t) => f("batch", e, t),
				onRetry: t[10] ||= (e) => j(m).refresh()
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
			l(Re, {
				page: j(y),
				"onUpdate:page": t[11] ||= (e) => d(y) ? y.value = e : null,
				size: j(x),
				"onUpdate:size": t[12] ||= (e) => d(x) ? x.value = e : null,
				pages: j(C),
				total: j(w),
				busy: j(M)
			}, null, 8, [
				"page",
				"size",
				"pages",
				"total",
				"busy"
			])
		])], 512), [[te, j(ne)]]), l(Rn, {
			ref_key: "detail",
			ref: L,
			onRefresh: ye
		}, null, 512)], 64));
	}
});
// src/main.ts
function Bi(e, t = {}) {
	return O(zi, t).mount(e);
}
export { Bi as mountTaskCenter };
