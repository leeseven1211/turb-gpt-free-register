import { A as e, C as t, F as n, G as r, H as i, K as a, L as o, M as s, Q as c, S as l, V as u, X as d, Z as f, _ as p, a as m, c as h, d as g, dt as _, et as v, f as y, ft as b, g as x, h as S, i as C, j as ee, k as w, l as T, lt as E, m as D, n as O, nt as k, o as A, s as te, st as j, t as M, v as N, x as P } from "./_plugin-vue_export-helper-BSZsFlS8.js";
import { n as F, t as I } from "./tasks-DASuZ-am.js";
import { t as ne } from "./bulkMutations-3wwPI3-H.js";
import { A as L, B as R, C as re, D as z, E as B, F as V, I as H, L as U, M as ie, N as W, O as ae, P as oe, R as se, S as ce, T as G, V as le, _ as K, a as q, b as J, c as Y, d as X, f as ue, g as de, h as fe, i as pe, j as me, k as he, l as ge, m as _e, n as ve, o as ye, p as be, r as xe, s as Se, t as Ce, u as we, v as Te, w as Z, x as Ee, y as De, z as Oe } from "./DiagnosticPanel-BoLP4JM8.js";
import { a as ke, i as Ae, n as je } from "./taskIds-BlchWwUp.js";
import { t as Me } from "./errorLabels-BVDq84hb.js";
import { n as Ne } from "./time-DOD6oyhP.js";
import { n as Pe, r as Fe, t as Ie } from "./ListFilterSummary-CVBQXPLg.js";
import { n as Le, t as Re } from "./ColumnResizer-SH_iGXBa.js";
import { t as ze } from "./TableState-DIqc-308.js";
import { t as Be } from "./ListResult-CkJjKQHM.js";
import { t as Ve } from "./ListPagination-DkDYBtdx.js";
import { t as He } from "./ListToolbar-DKzsGzeg.js";
import { t as Ue } from "./toast-T1KNFB7d.js";
import { n as We } from "./client-B5R_MNgP.js";
// src/features/tasks/detail/useTaskDetail.ts
var Ge = (e) => e instanceof Error ? e.message : "读取失败，请重试";
function Ke(e = F, t = () => {}) {
	let n = v(!1), r = v(!0), i = v(null), a = v(null), o = k(null), s = k(null), c = k([]), l = k([]), u = v("events"), d = v(null), p = v(""), m = v(""), h = v(""), g = v(""), _ = v(!1), y = v(!1), b = v(!1), x = v(null), S = v(null), C = v("tail"), ee = v("tail"), w = v(!1), T = v(!1), E = v(!1), O = v(!1), A = v(!0), te = D(() => o.value?.runs || []), j = D(() => te.value.find((e) => Ae(e.id, a.value))), M = 0, N = 0, P = 0, I = 0, ne = !1, L = !1, R = !1, re = !1, z = null, B = null, V = null, H = null, U = null, W, ae = new AbortController(), oe = !1;
	function se() {
		W !== void 0 && clearTimeout(W), W = void 0;
	}
	function ce() {
		M += 1, ae.abort(), ae = new AbortController(), U = null, ne = L = !1, R = re = !1, z = B = null, _.value = y.value = b.value = !1, se();
	}
	let G = (e) => e === M && n.value, le = () => n.value && r.value && !!i.value;
	function K() {
		se(), le() && (!o.value || ie(o.value)) && (W = setTimeout(() => void de(!0), 2e3));
	}
	function q() {
		N += 1, P += 1, ne = L = !1, R = re = !1, z = B = null, V = H = null, y.value = b.value = !1, s.value = null, m.value = h.value = g.value = "", c.value = [], l.value = [], x.value = S.value = null, w.value = T.value = E.value = O.value = !1, C.value = ee.value = "tail", A.value = !0;
	}
	function J(t = "incremental", n = !1) {
		if (!le() || !a.value || !i.value) return;
		if (t === "incremental" && ne) return R ? (n || (y.value = !0), z || Promise.resolve()) : void 0;
		if (t === "incremental" && C.value === "start" && T.value || t === "next" && !T.value) return;
		let r = M, o = ++N, s = t === "tail" || t === "start" || x.value === null, l = {
			limit: 500,
			...t === "start" ? { after_id: 0 } : t !== "tail" && x.value !== null ? { after_id: x.value } : {}
		};
		return ne = !0, R = n, n || (y.value = !0), z = (async () => {
			try {
				let n = await e.events(i.value, a.value, l, ae.signal);
				if (!G(r) || o !== N) return;
				c.value = s ? n.items : _e(c.value, n.items), x.value = n.next_after_id, V = a.value, (t === "tail" || t === "start") && (C.value = t), s && C.value === "tail" ? (w.value = n.has_more, T.value = !1) : (T.value = n.has_more, C.value === "start" && (w.value = !1)), h.value = "";
			} catch (e) {
				G(r) && o === N && (h.value = Ge(e));
			} finally {
				G(r) && o === N && (ne = !1, R = !1, z = null, y.value = !1);
			}
		})(), z;
	}
	function Y(t = "incremental", n = !1) {
		if (!le() || !a.value || !i.value) return;
		if (t === "incremental" && L) return re ? (n || (b.value = !0), B || Promise.resolve()) : void 0;
		if (t === "incremental" && ee.value === "start" && O.value || t === "next" && !O.value) return;
		let r = M, o = ++P, s = t === "tail" || t === "start" || S.value === null, c = {
			limit: 500,
			...t === "start" ? { cursor: 0 } : t !== "tail" && S.value !== null ? { cursor: S.value } : {}
		};
		return L = !0, re = n, n || (b.value = !0), B = (async () => {
			try {
				let n = await e.logs(i.value, a.value, c, ae.signal);
				if (!G(r) || o !== P) return;
				l.value = s ? n.items : [...l.value, ...n.items], S.value = n.next_cursor, H = a.value, (t === "tail" || t === "start") && (ee.value = t), O.value = n.has_more, E.value = ee.value === "tail" && n.available, A.value = n.available, g.value = "";
			} catch (e) {
				G(r) && o === P && (g.value = Ge(e));
			} finally {
				G(r) && o === P && (L = !1, re = !1, B = null, b.value = !1);
			}
		})(), B;
	}
	async function X(t) {
		if (i.value && a.value) try {
			let n = await e.progress(i.value, a.value, ae.signal);
			if (!G(t)) return;
			s.value = n.progress, m.value = "";
		} catch (e) {
			G(t) && (m.value = Ge(e));
		}
	}
	function ue() {
		return de(!1);
	}
	function de(e) {
		if (!le() || !i.value) return Promise.resolve();
		if (e && o.value || (_.value = !0), U) return U;
		let t = M, n = ++I;
		return U = fe(t, n, e).finally(() => {
			G(t) && n === I && (U = null, _.value = !1, K());
		}), U;
	}
	async function fe(n, r, s) {
		if (i.value) {
			se();
			try {
				let c = await e.detail(i.value, ae.signal);
				if (!G(n) || r !== I) return;
				o.value = c.task;
				let l = c.task.runs || [];
				if (a.value && !l.some((e) => Ae(e.id, a.value))) {
					q(), p.value = `所选运行 #${a.value} 不存在或已不可用，请选择其他运行。`;
					return;
				}
				let d = a.value || c.task.last_run_id || l.at(-1)?.id || null, f = l.some((e) => Ae(e.id, d)) ? d : l.at(-1)?.id || null;
				if (f !== a.value && (q(), a.value = f), p.value = "", a.value) {
					let e = s && Ae(V, a.value), t = s && Ae(H, a.value);
					await Promise.allSettled([
						X(n),
						J("incremental", e),
						...u.value === "logs" ? [Y("incremental", t)] : []
					]);
				}
				if (!G(n)) return;
				!ie(c.task) && !oe && (oe = !0, t());
			} catch (e) {
				G(n) && (p.value = Ge(e));
			}
		}
	}
	function pe(e, t, r) {
		return ce(), n.value = !0, i.value = ke(e), a.value = je(t), o.value = null, p.value = "", u.value = "events", d.value = r || null, oe = !1, q(), ue();
	}
	function me() {
		n.value = !1, ce();
	}
	function he(e) {
		if (e = ke(e), !Ae(e, a.value)) return ce(), a.value = e, d.value = null, q(), ue();
	}
	function ge(e) {
		if (u.value = e, e === "logs") return Y();
	}
	function ve(e) {
		r.value !== e && (r.value = e, e ? n.value && de(!0) : ce());
	}
	return f(me), {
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
		open: pe,
		close: me,
		selectRun: he,
		selectTab: ge,
		setVisible: ve,
		refresh: ue,
		loadEvents: J,
		loadLogs: Y
	};
}
// src/features/tasks/detail/TaskFailure.vue?vue&type=script&setup=true&lang.ts
var qe = {
	key: 1,
	class: "tc-progress-failure tc-task-failure"
}, Je = { key: 0 }, Ye = { key: 1 }, Xe = {
	key: 2,
	class: "tc-failure-secondary"
}, Ze = { key: 3 }, Qe = { key: 0 }, $e = { key: 1 }, et = { key: 2 }, tt = /* @__PURE__ */ t({
	__name: "TaskFailure",
	props: {
		failure: {},
		execution: {},
		status: {},
		suppressInferredFailure: { type: Boolean }
	},
	emits: ["child"],
	setup(e, { emit: t }) {
		let r = e, i = t, a = D(() => r.failure && we(r.failure) ? r.failure : null), s = D(() => r.suppressInferredFailure && a.value ? null : r.failure), c = (e) => Z(e).replace(/\s+/g, " ").trim(), l = D(() => {
			let e = a.value, t = r.execution;
			if (!r.suppressInferredFailure || !e || !t) return !1;
			let n = c(e.message), i = c(t.error_message), o = c(e.error_info?.display_code || e.error_info?.code), s = c(t.error_info?.display_code || t.error_info?.code);
			if (!(/^SYS-DIAG-/i.test(s) || /_diagnostics_missing$/.test(s)) || !o || o !== s) return !1;
			let l = c(e.error_info?.cause_summary || e.error_info?.summary), u = c(t.error_info?.cause_summary || t.error_info?.summary);
			return l && u && l !== u ? !1 : !i || !!n && i === n;
		}), u = D(() => l.value ? null : r.execution), d = D(() => !!(u.value?.error_message || u.value?.error_info)), f = D(() => (s.value?.country_failures || []).filter((e) => Z(e.country).trim())), m = D(() => {
			let e = s.value;
			return e ? f.value.length && !e.error_info?.auto_refresh_at_failed ? `${f.value.length} 个国家查询失败，展开查看具体原因` : X(e) : "";
		}), h = [
			"unknown",
			"complete",
			"result",
			"event",
			"queued"
		], _ = D(() => {
			let e = s.value;
			if (!e) return "";
			let t = e.stage?.replace(/_result$/, ""), n = e.error_info?.stage?.replace(/_result$/, ""), r = e.error_info?.auto_refresh_at_failed === !0, i = n === "preflight" && !!e.step_id && e.step_id !== "preflight";
			if (!r && !i && n && !h.includes(n) && n !== t) return W("stage", n);
			let a = e.label ? W("stage", e.label) || e.label : e.step_id ? W("stage", e.step_id) : "阶段记录缺失", o = r ? t && !h.includes(t) && t !== "refresh_token" ? t : n : t, c = o && !h.includes(o) && !(r && [
				"refresh_token",
				"plan_check",
				"plan_request",
				"extract_link",
				"extraction"
			].includes(o)) ? W("stage", o) : "";
			return c && c !== a ? `${a} · ${c}` : a;
		}), v = D(() => d.value ? he(u.value?.error_info, u.value?.error_message) : ""), y = D(() => {
			if (!s.value || !d.value) return !1;
			let e = s.value, t = e.error_info, n = u.value?.error_info, i = c(e.message), a = c(u.value?.error_message);
			if (i && a && i !== a) return !1;
			if (t?.cause_summary && n?.cause_summary) return c(t.cause_summary) === c(n.cause_summary);
			if (i && a) return i === a;
			let o = c(t?.cause_summary || t?.summary || e.message);
			return !!o && o === c(n?.cause_summary || n?.summary || r.execution?.error_message);
		}), C = D(() => ({
			...s.value ? { failure: s.value } : {},
			...d.value ? { execution: {
				error_message: u.value?.error_message,
				error_info: u.value?.error_info
			} } : {}
		}));
		return (t, r) => e.execution?.diagnostic_state === "ready" || e.execution?.diagnostic_state === "stale" ? (n(), x(Ce, {
			key: 0,
			diagnostic: e.execution.diagnostic,
			state: e.execution.diagnostic_state,
			revision: e.execution.diagnostic_revision,
			raw: e.execution.error_message,
			onChild: r[0] ||= (e, t) => i("child", e, t)
		}, null, 8, [
			"diagnostic",
			"state",
			"revision",
			"raw"
		])) : s.value || d.value ? (n(), N("details", qe, [
			S("summary", null, [
				s.value ? (n(), N("strong", Je, b(j(we)(s.value) ? "历史失败位置" : "失败位置") + "：" + b(_.value), 1)) : (n(), N("strong", Ye, "执行失败")),
				S("span", null, b(m.value || v.value), 1),
				s.value && d.value && !y.value ? (n(), N("span", Xe, "执行错误：" + b(v.value), 1)) : p("", !0),
				u.value?.error_info?.display_code ? (n(), N("small", Ze, b(u.value.error_info.display_code), 1)) : p("", !0)
			]),
			f.value.length ? (n(), N("ul", Qe, [(n(!0), N(g, null, o(f.value, (e, t) => (n(), N("li", { key: t }, b(e.country) + "：" + b(e.summary || "诊断记录不完整"), 1))), 128))])) : p("", !0),
			s.value?.event_id ? (n(), N("p", $e, "关联事件 " + b(s.value.event_id), 1)) : p("", !0),
			s.value?.reconcile_required || ["request_unknown", "attention_required"].includes(j(Z)(e.status)) ? (n(), N("p", et, "原请求证据已保留")) : p("", !0),
			S("pre", null, b(JSON.stringify(C.value, null, 2)), 1)
		])) : p("", !0);
	}
}), nt = {
	class: "tc-team-child-tasks",
	"aria-label": "Team 子任务执行列表"
}, rt = { class: "tc-team-child-tasks__heading" }, it = {
	key: 0,
	class: "tc-detail-muted"
}, at = {
	key: 1,
	class: "tc-detail-muted"
}, ot = {
	key: 2,
	class: "tc-detail-muted"
}, st = {
	key: 3,
	class: "tc-team-child-task-list"
}, ct = { class: "tc-team-child-task__main" }, lt = { class: "tc-team-child-task__id" }, ut = { class: "tc-team-child-task__facts" }, dt = { key: 0 }, ft = [
	"disabled",
	"title",
	"aria-label",
	"onClick"
], pt = {
	key: 0,
	class: "tc-team-child-task__unavailable"
}, mt = /* @__PURE__ */ t({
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
				e.task_id != null && e.task_id !== "" && (t = ke(e.task_id));
			} catch {}
			let n = null;
			try {
				n = je(e.run_id);
			} catch {}
			return {
				...e,
				task_id: t,
				run_id: n
			};
		})), s = D(() => Z(r.parentStatus).toLowerCase()), c = D(() => [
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
			].includes(Z(e.status).toLowerCase())), t = Z(e?.current_stage).toLowerCase();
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
		].includes(Z(e.status).toLowerCase())) ? l.value : s.value === "running" || s.value === "queued" || s.value === "pending" ? "执行中" : K(s.value)), d = D(() => K(s.value));
		function f(e) {
			return Z(e.label).trim() || (e.task_type === "team_invite" ? "发送邀请" : e.task_type === "team_accept" ? "成员认证、接受邀请与保存" : W("task_type", e.task_type));
		}
		function m(e) {
			let t = Z(e.current_stage_label).trim();
			if (t) return t;
			let n = Z(e.current_stage).trim();
			return n ? W("stage", n) : "—";
		}
		function h(e) {
			if (e.duration_ms != null && Number.isFinite(Number(e.duration_ms))) return me(e.duration_ms);
			let t = Date.parse(Z(e.started_at)), n = Date.parse(Z(e.completed_at));
			return Number.isFinite(t) && Number.isFinite(n) && n >= t ? me(n - t) : "—";
		}
		function _(e) {
			let t = fe(e.error_info), n = Object.keys(t).length ? Me(t) : "", r = Z(e.error_message).trim();
			return n && n !== "原因未分类" ? [n, r].filter(Boolean).join(" · ") : r;
		}
		function v(e) {
			return e.available !== !1 && e.task_id != null && e.run_id != null;
		}
		function y(e) {
			return v(e) ? K(e.status) : "记录不可用";
		}
		function x(e) {
			e.available !== !1 && e.task_id != null && e.run_id != null && i("child", e.task_id, e.run_id);
		}
		return (e, t) => (n(), N("div", nt, [S("div", rt, [S("strong", null, b(u.value), 1), S("small", null, "整体状态：" + b(d.value), 1)]), !a.value.length && !c.value ? (n(), N("p", it, "等待子任务创建")) : !a.value.length && s.value === "success" ? (n(), N("p", at, "本次无独立子任务")) : a.value.length ? (n(), N("ul", st, [(n(!0), N(g, null, o(a.value, (e, r) => (n(), N("li", {
			key: `${String(e.task_type || "child")}:${String(e.task_id ?? "missing-task")}:${String(e.run_id ?? "missing-run")}:${r}`,
			class: E(["tc-team-child-task", `tc-team-child-task--${v(e) ? j(U)(e.status) : "neutral"}`])
		}, [
			S("div", ct, [S("strong", null, b(f(e)), 1), S("span", lt, [P(b(e.task_id == null ? "任务编号缺失" : `任务 #${e.task_id}`), 1), e.run_id == null ? (n(), N(g, { key: 1 }, [P(" · 运行编号缺失")], 64)) : (n(), N(g, { key: 0 }, [P(" · 运行 #" + b(e.run_id), 1)], 64))])]),
			S("span", { class: E(["tc-team-child-task__status", `tc-team-child-task__status--${v(e) ? j(U)(e.status) : "neutral"}`]) }, b(y(e)), 3),
			S("dl", ut, [
				S("div", null, [t[0] ||= S("dt", null, "当前阶段", -1), S("dd", null, b(m(e)), 1)]),
				S("div", null, [t[1] ||= S("dt", null, "耗时", -1), S("dd", null, b(h(e)), 1)]),
				_(e) ? (n(), N("div", dt, [t[2] ||= S("dt", null, "失败原因", -1), S("dd", null, b(_(e)), 1)])) : p("", !0)
			]),
			S("button", {
				type: "button",
				disabled: !v(e),
				title: v(e) ? "查看详情" : "子任务记录不可用",
				"aria-label": v(e) ? `查看${f(e)}详情` : "子任务记录不可用",
				onClick: (t) => x(e)
			}, "查看详情", 8, ft),
			v(e) ? p("", !0) : (n(), N("small", pt, "子任务记录不可用"))
		], 2))), 128))])) : (n(), N("p", ot, "本次未创建独立子任务"))]));
	}
}), ht = {
	key: 0,
	class: "tc-progress",
	"aria-label": "执行进度"
}, gt = { class: "tc-progress-heading" }, _t = ["data-step-count"], vt = [
	"aria-pressed",
	"title",
	"onClick"
], yt = { class: "tc-step-meta" }, bt = { key: 0 }, xt = {
	key: 0,
	class: "tc-step-deps"
}, St = ["aria-label", "onClick"], Ct = {
	key: 1,
	class: "tc-detail-muted"
}, wt = {
	key: 2,
	class: "tc-flow-relations"
}, Tt = { class: "tc-flow-relations__count" }, Et = { class: "tc-flow-relations__panel" }, Dt = { class: "tc-flow-relations__hint" }, Ot = { class: "tc-flow-relations__grid" }, kt = { class: "tc-flow-relation__head" }, At = { class: "tc-flow-relation__status" }, jt = {
	key: 2,
	class: "tc-child-tasks"
}, Mt = ["onClick"], Nt = { id: "tc-step-title" }, Pt = { class: "tc-step-dialog-body" }, Ft = /* @__PURE__ */ t({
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
		let a = t, s = r, c = D(() => a.taskType === "team_join" || ["team_member_roles", "team_member_leave"].includes(a.taskType || "") && a.progress?.outcome?.is_coordinator === !0), u = D(() => a.progress?.main_steps || []), d = D(() => Se(a.progress?.main_steps)), f = D(() => {
			let e = d.value.length;
			return e <= 1 ? 1 : e === 2 ? 2 : e === 3 ? 3 : e === 4 ? 4 : e === 5 ? 5 : e === 6 ? 3 : e <= 8 ? 4 : 5;
		}), m = v(null), h = D(() => u.value.find((e) => J(e) === m.value)), y = v(), C = null, w = D(() => Te(a.progress?.outcome?.child_tasks).flatMap((e) => {
			try {
				return [{
					...e,
					task_id: ke(e.task_id),
					run_id: je(e.run_id),
					task_type: e.task_type,
					status: e.status
				}];
			} catch {
				return [];
			}
		})), O = D(() => a.progress?.outcome?.child_tasks || []), k = D(() => O.value.some((e) => e.available === !0 && e.task_id != null && e.run_id != null)), A = D(() => {
			let e = fe(a.progress?.debug_pause);
			if (e.state === "paused") return `调试暂停 · 等待结束调试${e.paused_at ? ` · ${Ne(Z(e.paused_at))}` : ""}`;
			let t = a.progress?.current;
			if (!t) return "执行阶段";
			let n = t, r = u.value.find((e) => J(e) === Z(n.step_id)), i = r ? Ee(r) : "", o = Z(n.label || n.step_id), s = Z(n.state).toLowerCase();
			if (s === "success" || s === "skipped") {
				let e = Z(n.next_label);
				return e ? `当前：已完成${o} · 正在进入${e}` : `当前：已完成${o} · 正在进入下一阶段`;
			}
			let c = Z(n.child_label);
			if (i && c && i !== c) return `当前：${i} · ${c}`;
			let l = c && c !== o ? ` · ${c}` : "";
			return `当前：${o || "执行中"}${l}`;
		}), te = D(() => a.progress?.source === "legacy_derived" ? "历史记录还原" : a.progress?.source === "insufficient_evidence" ? "无细分阶段记录" : "按实际执行顺序与依赖排列");
		function M(e) {
			return [
				Ee(e),
				ye(e),
				...q(e),
				e.reason || e.message,
				"点击筛选事件和日志"
			].filter(Boolean).join(" · ");
		}
		function F(e) {
			return J(e) === a.filter || !!(a.filter && e.raw_stages?.includes(a.filter));
		}
		async function I(t) {
			C = document.activeElement instanceof HTMLElement ? document.activeElement : null, m.value = J(t), await e(), y.value?.open || y.value?.showModal();
		}
		function ne() {
			y.value?.close(), m.value = null, C?.isConnected && C.focus({ preventScroll: !0 }), C = null;
		}
		function L(e) {
			let t = y.value?.querySelector(".tc-step-dialog-body");
			!t || e.ctrlKey || e.shiftKey || !e.deltaY || t.contains(e.target) || t.scrollHeight <= t.clientHeight || (e.preventDefault(), t.scrollTop += e.deltaY * (e.deltaMode === 1 ? 16 : e.deltaMode === 2 ? t.clientHeight : 1));
		}
		return i(() => [a.context, a.active], ne), ee(() => y.value?.close()), (e, r) => t.progress ? (n(), N("section", ht, [
			c.value ? (n(), x(mt, {
				key: 0,
				children: O.value,
				"parent-status": t.progress.outcome.status,
				onChild: r[0] ||= (e, t) => s("child", e, t)
			}, null, 8, ["children", "parent-status"])) : (n(), N(g, { key: 1 }, [
				S("div", gt, [S("strong", null, b(A.value), 1), S("small", null, b(te.value), 1)]),
				d.value.length ? (n(), N("ul", {
					key: 0,
					class: "tc-progress-track",
					"data-step-count": d.value.length,
					style: _({ "--tc-step-cols": String(f.value) }),
					"aria-label": "执行阶段，排列不代表固定顺序"
				}, [(n(!0), N(g, null, o(d.value, (e) => (n(), N("li", {
					key: j(J)(e),
					class: E([
						"tc-step",
						`tc-step--${j(ce)(e)}`,
						{ "tc-step--selected": F(e) }
					])
				}, [S("button", {
					type: "button",
					class: "tc-step-select",
					"aria-pressed": F(e),
					title: M(e),
					onClick: (t) => s("filter", F(e) ? null : j(J)(e))
				}, [
					r[4] ||= S("span", {
						class: "tc-step-dot",
						"aria-hidden": "true"
					}, null, -1),
					S("strong", null, b(j(Ee)(e)), 1),
					S("span", yt, [
						P(b(j(ye)(e)), 1),
						j(De)(e) == null ? p("", !0) : (n(), N("small", bt, " · " + b(j(me)(j(De)(e))), 1)),
						(n(!0), N(g, null, o(j(q)(e), (e) => (n(), N("small", { key: e }, " · " + b(e), 1))), 128))
					]),
					j(pe)(e, u.value).length ? (n(), N("span", xt, [(n(!0), N(g, null, o(j(pe)(e, u.value), (e) => (n(), N("em", {
						key: e,
						class: "tc-step-dep-chip"
					}, b(e), 1))), 128))])) : p("", !0)
				], 8, vt), S("button", {
					type: "button",
					class: "tc-step-inspect",
					"aria-label": `查看${j(Ee)(e)}的时间、阶段事件与子步骤`,
					title: "查看阶段关系与证据",
					"aria-haspopup": "dialog",
					onClick: (t) => I(e)
				}, [...r[5] ||= [S("svg", {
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
				})], -1)]], 8, St)], 2))), 128))], 12, _t)) : (n(), N("p", Ct, "此运行没有完整步骤快照，可继续查看事件、日志和诊断资源。")),
				u.value.length ? (n(), N("details", wt, [S("summary", null, [r[6] ||= S("span", { class: "tc-flow-relations__title" }, "依赖与完整阶段记录", -1), S("span", Tt, b(u.value.length) + " 个阶段", 1)]), S("div", Et, [S("p", Dt, b(t.progress.structure?.parallelism === "explicit" ? "并行分组来自执行记录；依赖关系单独显示。" : "已记录的阶段按首次出现时间排列；未记录的并行关系不作推断。"), 1), S("div", Ot, [(n(!0), N(g, null, o(u.value, (e) => (n(), N("div", {
					key: j(J)(e),
					class: "tc-flow-relation"
				}, [S("div", kt, [S("strong", null, b(j(Ee)(e)), 1), S("span", At, b(j(ye)(e)), 1)]), l(xe, {
					step: e,
					siblings: u.value
				}, null, 8, ["step", "siblings"])]))), 128))])])])) : p("", !0)
			], 64)),
			l(tt, {
				failure: t.progress.failure,
				execution: {
					...t.execution,
					diagnostic: t.progress.diagnostic,
					diagnostic_state: t.progress.diagnostic_state,
					diagnostic_revision: t.progress.diagnostic_revision
				},
				status: t.progress.outcome.status,
				"suppress-inferred-failure": c.value && k.value,
				onChild: r[1] ||= (e, t) => s("child", e, t)
			}, null, 8, [
				"failure",
				"execution",
				"status",
				"suppress-inferred-failure"
			]),
			!c.value && w.value.length ? (n(), N("div", jt, [r[7] ||= S("strong", null, "独立子任务", -1), (n(!0), N(g, null, o(w.value, (e) => (n(), N("button", {
				key: e.task_id,
				type: "button",
				onClick: (t) => s("child", e.task_id, e.run_id)
			}, b(j(W)("task_type", j(Z)(e.task_type))) + " #" + b(e.task_id) + " · " + b(j(K)(e.status)), 9, Mt))), 128))])) : p("", !0),
			S("dialog", {
				ref_key: "inspector",
				ref: y,
				class: "tc-step-dialog",
				"aria-labelledby": "tc-step-title",
				onCancel: T(ne, ["prevent"]),
				onClose: r[2] ||= (e) => m.value = null,
				onWheel: T(L, ["stop"]),
				onClick: r[3] ||= (e) => {
					e.target === y.value && ne();
				}
			}, [S("header", null, [S("h3", Nt, b(h.value ? j(Ee)(h.value) : "步骤详情"), 1), S("button", {
				type: "button",
				autofocus: "",
				onClick: ne
			}, "关闭")]), S("div", Pt, [h.value ? (n(), x(ve, {
				key: 0,
				step: h.value,
				siblings: u.value
			}, null, 8, ["step", "siblings"])) : p("", !0)])], 544)
		])) : p("", !0);
	}
}), It = { class: "tc-detail-header" }, Lt = { id: "tc-detail-title" }, Rt = { key: 0 }, zt = ["title"], Bt = {
	key: 1,
	class: "tc-detail-run"
}, Vt = ["value", "disabled"], Ht = ["value"], Ut = {
	key: 1,
	value: ""
}, Wt = ["value"], Gt = { class: "tc-detail-header-actions" }, Kt = ["disabled"], qt = {
	key: 0,
	class: "tc-detail-error",
	role: "alert"
}, Jt = { key: 0 }, Yt = ["disabled"], Xt = {
	key: 1,
	class: "tc-detail-empty",
	role: "status"
}, Zt = {
	key: 0,
	class: "tc-detail-notice"
}, Qt = {
	key: 1,
	class: "tc-detail-notice"
}, $t = {
	key: 3,
	class: "tc-detail-error",
	role: "status"
}, en = { class: "tc-detail-view-toolbar" }, tn = [
	"id",
	"data-detail-tab",
	"aria-selected",
	"aria-controls",
	"tabindex",
	"onClick"
], nn = {
	key: 0,
	class: "tc-detail-read-toolbar"
}, rn = ["aria-pressed", "disabled"], an = ["aria-pressed", "disabled"], on = {
	id: "tc-detail-panel-events",
	role: "tabpanel",
	"aria-labelledby": "tc-detail-tab-events",
	tabindex: "0"
}, sn = {
	key: 0,
	class: "tc-detail-error",
	role: "alert"
}, cn = ["disabled"], ln = {
	key: 1,
	class: "tc-detail-notice"
}, un = {
	key: 2,
	class: "tc-detail-empty",
	role: "status"
}, dn = { class: "tc-event-meta" }, fn = ["data-level"], pn = { class: "tc-event-stage" }, mn = {
	key: 0,
	class: "tc-event-step"
}, hn = ["data-state"], gn = { class: "tc-event-id" }, _n = {
	key: 0,
	class: "tc-technical"
}, vn = ["disabled"], yn = {
	id: "tc-detail-panel-logs",
	role: "tabpanel",
	"aria-labelledby": "tc-detail-tab-logs",
	tabindex: "0"
}, bn = {
	key: 0,
	class: "tc-detail-error",
	role: "alert"
}, xn = ["disabled"], Sn = {
	key: 1,
	class: "tc-detail-notice"
}, Cn = {
	key: 2,
	class: "tc-detail-empty",
	role: "status"
}, wn = ["data-level"], Tn = { class: "tc-event-meta" }, En = ["data-level"], Dn = { class: "tc-log-stage" }, On = {
	key: 0,
	class: "tc-technical"
}, kn = ["disabled"], An = {
	id: "tc-detail-panel-artifacts",
	role: "tabpanel",
	"aria-labelledby": "tc-detail-tab-artifacts",
	tabindex: "0"
}, jn = {
	key: 0,
	class: "tc-artifact"
}, Mn = { key: 0 }, Nn = { class: "tc-artifact-links" }, Pn = ["href"], Fn = ["href"], In = ["href"], Ln = {
	key: 1,
	class: "tc-detail-empty"
}, Rn = {
	key: 2,
	class: "tc-technical"
}, zn = { class: "tc-detail-footer" }, Bn = {
	key: 1,
	role: "status"
}, Vn = /* @__PURE__ */ t({
	__name: "TaskDetail",
	emits: ["close", "refresh"],
	setup(t, { expose: r, emit: c }) {
		let u = c, d = Ke(void 0, () => u("refresh")), { opened: f, taskId: m, runId: h, task: _, runs: C, selectedRun: w, progress: O, events: k, logs: A, tab: M, stepFilter: F, error: I, progressError: ne, eventsError: L, logsError: R, loading: z, eventsLoading: B, logsLoading: V, eventsMode: H, logsMode: ie, eventsEarlier: ae, eventsMore: oe, logsEarlier: se, logsMore: ce, logsAvailable: le } = d, q = v(), X = v(), pe = v(0), he = Intl.DateTimeFormat().resolvedOptions().timeZone, _e = [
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
		], ve = D(() => O.value?.main_steps || []), ye = D(() => ve.value.find((e) => J(e) === F.value || !!(F.value && e.raw_stages?.includes(F.value)))), xe = D(() => de(k.value.filter((e) => ue(e, F.value, ve.value)))), Se = D(() => A.value.filter((e) => ue(e, F.value, ve.value, !0))), Ce = D(() => xe.value.map((e) => {
			let t = ge(e), n = be(e.detail);
			return {
				event: e,
				state: t,
				timestamp: Ne(e.created_at),
				stageLabel: e.stage_label || W("stage", e.stage),
				association: Fe(e),
				stateLabel: t ? K(t) : "记录",
				detailJson: n ? JSON.stringify(n, null, 2) : null
			};
		})), we = D(() => Se.value.map((e) => {
			let t = be(e.fields);
			return {
				item: e,
				timestamp: e.ts ? Ne(e.ts) : "时间缺失",
				detailJson: t ? JSON.stringify(t, null, 2) : null
			};
		})), Te = D(() => h.value ? w.value : _.value), De = D(() => _.value?.email_snapshot || _.value?.email || (_.value?.account_id ? `账号 #${_.value.account_id}` : _.value?.target_id || "执行记录与诊断")), Oe = D(() => (_.value?.resources || []).filter((e) => !h.value || Ae(e.run_id, h.value))), ke = D(() => w.value?.debug_artifacts), je = D(() => fe(w.value?.debug_pause || O.value?.debug_pause)), Me = null, Pe = !1;
		function Fe(e) {
			let t = fe(e.detail), n = Z(e.main_step_id || t.main_step_id), r = Z(e.raw_stage || t.raw_stage || e.stage), i = ve.value.filter((e) => n ? J(e) === n : e.raw_stages?.includes(r));
			if (i.length !== 1) {
				let t = Z(e.event_id || e.id);
				if (t) {
					let e = ve.value.filter((e) => re(e.event_ids).includes(t));
					e.length === 1 && (i = e);
				}
			}
			if (i.length !== 1 && (r === "nested_live_check" || (r === "remote_request" || r === "reconcile") && Z(t.action) === "token_refresh")) {
				let e = ve.value.find((e) => J(e) === "refresh_token") || ve.value.find((e) => J(e) === "access_token") || ve.value.find((e) => J(e) === "authenticate");
				if (e) return Ee(e);
			}
			return i.length !== 1 && (r === "queued" || Z(e.event_type).startsWith("run.")) ? "运行状态" : i.length === 1 ? Ee(i[0]) : "未关联步骤";
		}
		function Ie() {
			f.value && (d.close(), Me?.isConnected && Me.focus({ preventScroll: !0 }), Me = null, u("close"));
		}
		function Le() {
			q.value?.close(), Ie();
		}
		async function Re(t, n, r) {
			f.value || (Me = document.activeElement instanceof HTMLElement ? document.activeElement : null), pe.value = 0, d.setVisible(!document.hidden);
			let i = d.open(t, n, r);
			return await e(), !q.value?.open && f.value && q.value?.showModal(), i;
		}
		function ze(e) {
			d.setVisible(e);
		}
		function Be() {
			ze(!document.hidden);
		}
		function Ve(e) {
			pe.value = 0, d.selectRun(e.target.value);
		}
		async function He(t) {
			pe.value = 0, await d.selectTab(t), await e(), X.value && (X.value.scrollTop = 0);
		}
		function Ue(e) {
			if (![
				"ArrowLeft",
				"ArrowRight",
				"Home",
				"End"
			].includes(e.key)) return;
			let t = _e.findIndex((e) => e.id === M.value), n = e.key === "Home" ? 0 : e.key === "End" ? _e.length - 1 : (t + (e.key === "ArrowRight" ? 1 : -1) + _e.length) % _e.length;
			e.preventDefault(), He(_e[n].id), e.currentTarget.querySelector(`[data-detail-tab="${_e[n].id}"]`)?.focus();
		}
		async function We(t) {
			Pe = !0, M.value === "events" ? await d.loadEvents(t) : await d.loadLogs(t), await e(), X.value && t !== "next" && (X.value.scrollTop = t === "tail" ? X.value.scrollHeight : 0), pe.value = 0, Pe = !1;
		}
		function Ge() {
			X.value && (X.value.scrollTop = X.value.scrollHeight), pe.value = 0;
		}
		function qe(e) {
			let t = X.value;
			q.value && q.value.scrollHeight > q.value.clientHeight + 1 || e.defaultPrevented || e.target instanceof Element && e.target.closest(".tc-step-dialog") || !t || e.ctrlKey || e.shiftKey || t.contains(e.target) || !e.deltaY || t.scrollHeight <= t.clientHeight || (e.preventDefault(), t.scrollTop += e.deltaY * (e.deltaMode === 1 ? 16 : e.deltaMode === 2 ? t.clientHeight : 1));
		}
		return i([k, A], async ([t, n], [r, i]) => {
			if (Pe) return;
			let a = X.value, o = !a || a.scrollTop + a.clientHeight >= a.scrollHeight - 40, s = M.value === "events" ? t.length - r.length : M.value === "logs" ? n.length - i.length : 0;
			s <= 0 || (await e(), o ? Ge() : pe.value += s);
		}), i(F, () => {
			pe.value = 0, X.value && (X.value.scrollTop = 0);
		}), s(() => {
			Be(), document.addEventListener("visibilitychange", Be);
		}), ee(() => {
			document.removeEventListener("visibilitychange", Be), q.value?.close();
		}), r({
			open: Re,
			close: Le,
			setVisible: ze
		}), (e, t) => (n(), x(y, { to: "body" }, [S("dialog", {
			ref_key: "dialog",
			ref: q,
			class: "tc-detail-dialog",
			"aria-labelledby": "tc-detail-title",
			onCancel: T(Le, ["prevent"]),
			onClose: Ie,
			onWheel: qe
		}, [
			S("header", It, [
				S("h2", Lt, [P("任务 #" + b(j(m)) + " ", 1), j(_) ? (n(), N("span", Rt, b(j(W)("task_type", j(_).task_type)), 1)) : p("", !0)]),
				S("span", {
					class: "tc-detail-target",
					title: String(De.value),
					tabindex: "0"
				}, b(De.value), 9, zt),
				Te.value ? (n(), N("div", {
					key: 0,
					class: E(["tc-detail-status", `tc-detail-status--${j(U)(Te.value.status)}`])
				}, [S("strong", null, b(j(W)("status", Te.value.status)), 1), S("span", null, "耗时 " + b(j(me)(Te.value.duration_ms)), 1)], 2)) : p("", !0),
				j(_) ? (n(), N("label", Bt, [t[10] ||= S("span", null, "运行", -1), S("select", {
					value: j(h) || "",
					"aria-label": "选择执行实例",
					disabled: j(C).length < 2 && (!j(h) || !!j(w)),
					onChange: Ve
				}, [j(h) && !j(w) ? (n(), N("option", {
					key: 0,
					value: j(h),
					disabled: ""
				}, "运行 #" + b(j(h)) + " 不可用", 9, Ht)) : j(C).length ? p("", !0) : (n(), N("option", Ut, "暂无运行")), (n(!0), N(g, null, o(j(C), (e) => (n(), N("option", {
					key: e.id,
					value: e.id
				}, "第 " + b(e.run_no || "—") + " 次 · " + b(j(W)("status", e.status)), 9, Wt))), 128))], 40, Vt)])) : p("", !0),
				S("div", Gt, [S("button", {
					type: "button",
					class: "ui-refresh-button",
					disabled: j(z),
					onClick: t[0] ||= (...e) => j(d).refresh && j(d).refresh(...e)
				}, b(j(z) ? "刷新中…" : "刷新"), 9, Kt), S("button", {
					type: "button",
					autofocus: "",
					"aria-label": "关闭任务详情",
					onClick: Le
				}, "关闭")])
			]),
			j(I) ? (n(), N("div", qt, [
				P("读取任务失败：" + b(j(I)), 1),
				j(_) ? (n(), N("span", Jt, "。保留上次已读取的记录。")) : p("", !0),
				S("button", {
					type: "button",
					disabled: j(z),
					onClick: t[1] ||= (...e) => j(d).refresh && j(d).refresh(...e)
				}, "重试", 8, Yt)
			])) : p("", !0),
			j(z) && !j(_) ? (n(), N("div", Xt, "正在读取任务详情…")) : p("", !0),
			j(_) ? (n(), N(g, { key: 2 }, [
				Te.value?.status === "queued" ? (n(), N("p", Zt, b(j(G)(Te.value)), 1)) : p("", !0),
				je.value.state === "paused" ? (n(), N("p", Qt, [t[11] ||= P("调试暂停，等待结束调试。", -1), je.value.hold_until ? (n(), N(g, { key: 0 }, [P("保留至 " + b(j(Ne)(je.value.hold_until)) + "。", 1)], 64)) : p("", !0)])) : p("", !0),
				j(O) ? p("", !0) : (n(), x(tt, {
					key: 2,
					execution: Te.value,
					status: Te.value?.status,
					onChild: Re
				}, null, 8, ["execution", "status"])),
				l(Ft, {
					progress: j(O),
					"task-type": j(_)?.task_type,
					execution: Te.value,
					filter: j(F),
					active: j(f),
					context: `${j(m)}:${j(h)}`,
					onFilter: t[2] ||= (e) => F.value = e,
					onChild: Re
				}, null, 8, [
					"progress",
					"task-type",
					"execution",
					"filter",
					"active",
					"context"
				]),
				j(ne) ? (n(), N("p", $t, [P("进度读取失败：" + b(j(ne)), 1), j(O) ? (n(), N(g, { key: 0 }, [P("；保留上次快照")], 64)) : p("", !0)])) : p("", !0),
				S("div", en, [
					S("div", {
						class: "tc-detail-tabs",
						role: "tablist",
						"aria-label": "任务详情视图",
						onKeydown: Ue
					}, [(n(), N(g, null, o(_e, (e) => S("button", {
						id: `tc-detail-tab-${e.id}`,
						key: e.id,
						type: "button",
						role: "tab",
						"data-detail-tab": e.id,
						"aria-selected": j(M) === e.id,
						"aria-controls": `tc-detail-panel-${e.id}`,
						tabindex: j(M) === e.id ? 0 : -1,
						onClick: (t) => He(e.id)
					}, b(e.label), 9, tn)), 64))], 32),
					S("div", { class: E(["tc-detail-filter", { "is-active": !!j(F) }]) }, [S("span", null, [t[12] ||= P("当前查看：", -1), S("strong", null, b(ye.value ? j(Ee)(ye.value) : j(F) || "全流程"), 1)]), j(F) ? (n(), N("button", {
						key: 0,
						type: "button",
						onClick: t[3] ||= (e) => F.value = null
					}, "清除步骤筛选")) : p("", !0)], 2),
					j(M) === "artifacts" ? p("", !0) : (n(), N("div", nn, [S("button", {
						type: "button",
						"aria-pressed": (j(M) === "events" ? j(H) : j(ie)) === "start",
						disabled: j(B) || j(V) || !j(h),
						onClick: t[4] ||= (e) => We("start")
					}, "从头加载", 8, rn), S("button", {
						type: "button",
						"aria-pressed": (j(M) === "events" ? j(H) : j(ie)) === "tail",
						disabled: j(B) || j(V) || !j(h),
						onClick: t[5] ||= (e) => We("tail")
					}, "最近记录", 8, an)]))
				]),
				S("div", {
					ref_key: "scroller",
					ref: X,
					class: "tc-detail-content"
				}, [
					a(S("section", on, [
						j(L) ? (n(), N("p", sn, [P("事件读取失败：" + b(j(L)), 1), S("button", {
							type: "button",
							disabled: j(B),
							onClick: t[6] ||= (e) => j(d).loadEvents()
						}, "重试", 8, cn)])) : p("", !0),
						j(ae) ? (n(), N("p", ln, "当前展示最近记录；更早历史可通过“从头加载”读取。")) : p("", !0),
						xe.value.length ? p("", !0) : (n(), N("div", un, b(j(B) ? "正在读取事件…" : j(F) ? "当前步骤暂无关联事件" : "此运行暂无事件"), 1)),
						(n(!0), N(g, null, o(Ce.value, (e) => (n(), N("article", {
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
							S("div", dn, [
								S("time", null, b(e.timestamp), 1),
								S("span", {
									class: "tc-event-level",
									"data-level": (e.event.level || "INFO").toUpperCase()
								}, b(e.event.level || "INFO"), 9, fn),
								S("strong", pn, b(e.stageLabel), 1),
								e.association ? (n(), N("span", mn, b(e.association), 1)) : p("", !0),
								S("span", {
									class: "tc-event-state",
									"data-state": e.state || "info"
								}, b(e.stateLabel), 9, hn),
								S("small", gn, "事件 " + b(e.event.event_id || e.event.id), 1)
							]),
							S("p", null, b(e.event.message || "—"), 1),
							e.detailJson ? (n(), N("details", _n, [t[13] ||= S("summary", null, "技术详情", -1), S("pre", null, b(e.detailJson), 1)])) : p("", !0)
						], 2))), 128)),
						j(oe) ? (n(), N("button", {
							key: 3,
							class: "tc-load-more",
							type: "button",
							disabled: j(B),
							onClick: t[7] ||= (e) => We("next")
						}, b(j(B) ? "正在读取…" : "继续加载后续事件"), 9, vn)) : p("", !0)
					], 512), [[te, j(M) === "events"]]),
					a(S("section", yn, [
						j(R) ? (n(), N("p", bn, [P("日志读取失败：" + b(j(R)), 1), S("button", {
							type: "button",
							disabled: j(V),
							onClick: t[8] ||= (e) => j(d).loadLogs()
						}, "重试", 8, xn)])) : p("", !0),
						j(se) ? (n(), N("p", Sn, "正在查看文件尾部；“从头加载”将按顺序分页读取。")) : p("", !0),
						Se.value.length ? p("", !0) : (n(), N("div", Cn, b(j(V) ? "正在读取运行日志…" : j(le) ? j(F) ? "当前步骤暂无关联运行日志" : "此运行暂无日志" : "当前 Run 暂无技术日志，历史任务可能只有事件时间线"), 1)),
						(n(!0), N(g, null, o(we.value, (e, r) => (n(), N("article", {
							key: `${e.item.event_uuid || e.item.event_id || ""}:${e.item.ts}:${r}`,
							class: "tc-log-line",
							"data-level": (e.item.level || "INFO").toUpperCase()
						}, [
							S("div", Tn, [
								S("time", null, b(e.timestamp), 1),
								S("strong", {
									class: "tc-log-level",
									"data-level": (e.item.level || "INFO").toUpperCase()
								}, b(e.item.level || "INFO"), 9, En),
								S("span", Dn, b(e.item.stage_label || e.item.stage || "未关联步骤"), 1)
							]),
							S("p", null, b(e.item.message), 1),
							e.detailJson ? (n(), N("details", On, [t[14] ||= S("summary", null, "技术详情", -1), S("pre", null, b(e.detailJson), 1)])) : p("", !0)
						], 8, wn))), 128)),
						j(ce) ? (n(), N("button", {
							key: 3,
							class: "tc-load-more",
							type: "button",
							disabled: j(V),
							onClick: t[9] ||= (e) => We("next")
						}, b(j(V) ? "正在读取…" : "继续加载后续日志"), 9, kn)) : p("", !0)
					], 512), [[te, j(M) === "logs"]]),
					a(S("section", An, [
						ke.value?.available ? (n(), N("article", jn, [
							t[15] ||= S("h3", null, "Roxy 刷新调试", -1),
							S("p", null, b(ke.value.state === "recording" ? "正在抓包" : "诊断已保存") + " · 请求 " + b(j(fe)(ke.value.summary).request_count || 0) + " 条", 1),
							j(w)?.result_summary?.debug_browser_kept === !0 ? (n(), N("p", Mn, "失败窗口已保留，可在 Roxy 中查看。")) : p("", !0),
							S("div", Nn, [
								j(Y)(ke.value.har_url) ? (n(), N("a", {
									key: 0,
									href: j(Y)(ke.value.har_url),
									download: ""
								}, "下载 HAR", 8, Pn)) : p("", !0),
								j(Y)(ke.value.page_state_url) ? (n(), N("a", {
									key: 1,
									href: j(Y)(ke.value.page_state_url),
									download: ""
								}, "下载页面现场", 8, Fn)) : p("", !0),
								j(Y)(ke.value.screenshot_url) ? (n(), N("a", {
									key: 2,
									href: j(Y)(ke.value.screenshot_url),
									target: "_blank",
									rel: "noopener"
								}, "查看失败截图", 8, In)) : p("", !0)
							])
						])) : p("", !0),
						(n(!0), N(g, null, o(Oe.value, (e, t) => (n(), N("article", {
							key: j(Z)(e.id) || t,
							class: "tc-artifact"
						}, [
							S("h3", null, b(e.resource_type || "运行资源"), 1),
							S("p", null, b(e.provider || e.state || "—"), 1),
							S("small", null, b(j(Ne)(e.acquired_at || e.created_at)), 1)
						]))), 128)),
						!ke.value?.available && !Oe.value.length ? (n(), N("div", Ln, "当前 Run 没有诊断资源或产物")) : p("", !0),
						Te.value?.result_summary ? (n(), N("details", Rn, [t[16] ||= S("summary", null, "执行结果字段", -1), S("pre", null, b(JSON.stringify(Te.value.result_summary, null, 2)), 1)])) : p("", !0)
					], 512), [[te, j(M) === "artifacts"]])
				], 512),
				S("footer", zn, [S("small", null, "时间按浏览器时区显示 · " + b(j(he)), 1), pe.value && j(M) !== "artifacts" ? (n(), N("button", {
					key: 0,
					type: "button",
					onClick: Ge
				}, "有 " + b(pe.value) + " 条新记录，回到底部", 1)) : j(z) || j(B) || j(V) ? (n(), N("small", Bn, "正在同步记录…")) : p("", !0)])
			], 64)) : p("", !0)
		], 544)]));
	}
}), Hn = [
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
		types: Object.keys(se)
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
function Un(e, t) {
	let n = W("task_type", e);
	return n === e && t ? t : n;
}
function Wn(e, t = [], n = "") {
	let r = new Map(e.map((e) => [e.value, e])), i = /* @__PURE__ */ new Set([
		...Object.keys(oe.task_type),
		...Object.keys(se),
		...r.keys(),
		...t
	]);
	i.delete("");
	let a = n.trim().toLowerCase(), o = new Set(Hn.flatMap((e) => e.types)), s = {
		key: "other",
		label: "其他类型",
		types: [...i].filter((e) => !o.has(e))
	};
	return [...Hn, s].map(({ key: e, label: t, types: n }) => ({
		key: e,
		label: t,
		options: n.filter((e) => i.has(e)).map((e) => {
			let t = r.get(e);
			return {
				value: e,
				label: Un(e, t?.label),
				count: t?.count
			};
		}).filter((e) => `${t} ${e.label} ${e.value}`.toLowerCase().includes(a))
	})).filter((e) => e.options.length);
}
// src/features/tasks/filterDefinitions.ts
var Gn = [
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
function Kn(e, t) {
	return e.fields.some((e) => !!t[e]);
}
function qn(e, t, n) {
	if (e.kind === "date-range") {
		let e = t.created_from, n = t.created_to;
		return e && n ? `创建日期 ${e} 至 ${n}` : e ? `创建日期自 ${e}` : n ? `创建日期截至 ${n}` : "";
	}
	let r = t[e.fields[0]];
	if (!r || e.kind !== "select") return r;
	let i = e.group || "", a = n[i] || [];
	return e.key === "type" ? Jn(r).map((e) => Un(e, a.find((t) => t.value === e)?.label)).join("、") : a.find((e) => e.value === r)?.label || r.split(",").map((e) => {
		let t = e.trim();
		return a.find((e) => e.value === t)?.label || W(i, t);
	}).join("、");
}
function Jn(e) {
	return [...new Set(e.split(",").map((e) => e.trim()).filter(Boolean))];
}
function Yn(e, t) {
	let n = { ...t };
	for (let t of e.fields) n[t] = "";
	return n;
}
// src/features/tasks/TaskTypeFilter.vue?vue&type=script&setup=true&lang.ts
var Xn = {
	key: 0,
	class: "tc-type-categories",
	role: "group",
	"aria-label": "任务分类"
}, Zn = ["aria-pressed", "onClick"], Qn = ["aria-label"], $n = { class: "tc-type-results" }, er = {
	key: 0,
	role: "status"
}, tr = ["aria-label"], nr = { class: "tc-type-heading" }, rr = ["onClick"], ir = { class: "tc-type-options" }, ar = ["title"], or = ["value"], sr = { class: "tc-filter-option-label" }, cr = {
	key: 0,
	class: "tc-filter-option-count"
}, lr = { class: "tc-filter-footer" }, ur = { role: "status" }, dr = ["disabled"], fr = /*#__PURE__*/ M(/* @__PURE__ */ t({
	__name: "TaskTypeFilter",
	props: {
		value: {},
		facets: {}
	},
	emits: ["apply"],
	setup(e, { emit: t }) {
		let r = e, s = t, c = D(() => Jn(r.value)), l = v([]), u = v(""), d = D(() => !u.value.trim()), f = D(() => Wn(r.facets, [...c.value, ...l.value], u.value)), m = v(""), h = D(() => f.value.find((e) => e.key === m.value) || f.value[0]), _ = D(() => d.value && h.value ? [h.value] : f.value);
		i(c, (e) => {
			l.value = [...e], m.value = Wn(r.facets, e).find((t) => t.options.some((t) => t.value === e[0]))?.key || "";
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
			S("div", { class: E(["tc-type-body", { "is-searching": !d.value }]) }, [d.value ? (n(), N("div", Xn, [(n(!0), N(g, null, o(f.value, (e) => (n(), N("button", {
				key: e.key,
				type: "button",
				"aria-pressed": e.key === h.value?.key,
				onClick: (t) => m.value = e.key
			}, [P(b(e.label) + " ", 1), y(e.options) ? (n(), N("span", {
				key: 0,
				"aria-label": `已选 ${y(e.options)} 项`
			}, b(y(e.options)), 9, Qn)) : p("", !0)], 8, Zn))), 128))])) : p("", !0), S("div", $n, [_.value.length ? p("", !0) : (n(), N("p", er, "没有匹配的任务类型")), (n(!0), N(g, null, o(_.value, (e) => (n(), N("section", {
				key: e.key,
				"aria-label": e.label
			}, [S("div", nr, [S("h3", null, b(e.label), 1), d.value ? (n(), N("button", {
				key: 0,
				class: "ui-link",
				type: "button",
				onClick: (t) => x(e.options)
			}, b(y(e.options) === e.options.length ? "取消全选本组" : "全选本组"), 9, rr)) : p("", !0)]), S("div", ir, [(n(!0), N(g, null, o(e.options, (e) => (n(), N("label", {
				key: e.value,
				class: "tc-filter-option",
				title: e.value
			}, [
				a(S("input", {
					"onUpdate:modelValue": t[1] ||= (e) => l.value = e,
					type: "checkbox",
					value: e.value
				}, null, 8, or), [[C, l.value]]),
				S("span", sr, b(e.label), 1),
				e.count == null ? p("", !0) : (n(), N("span", cr, b(e.count), 1))
			], 8, ar))), 128))])], 8, tr))), 128))])], 2),
			S("div", lr, [
				S("span", ur, b(l.value.length ? `已选 ${l.value.length} 种类型` : "全部类型"), 1),
				S("button", {
					type: "button",
					disabled: !l.value.length,
					onClick: t[2] ||= (e) => l.value = []
				}, "清空选择", 8, dr),
				t[4] ||= S("button", { type: "submit" }, "应用筛选", -1)
			])
		], 32));
	}
}), [["__scopeId", "data-v-760fb92d"]]), pr = {
	key: 0,
	class: "tc-filter-field"
}, mr = ["for"], hr = [
	"id",
	"value",
	"inputmode",
	"placeholder"
], gr = ["aria-label"], _r = ["name", "checked"], vr = { class: "tc-filter-option-label" }, yr = [
	"name",
	"value",
	"checked",
	"onChange",
	"onClick"
], br = { class: "tc-filter-option-label" }, xr = {
	key: 0,
	class: "tc-filter-option-count"
}, Sr = {
	key: 2,
	class: "tc-filter-date-range"
}, Cr = { class: "tc-filter-field" }, wr = ["for"], Tr = ["id", "value"], Er = { class: "tc-filter-field" }, Dr = ["for"], Or = ["id", "value"], kr = { class: "tc-filter-footer" }, Ar = ["disabled"], jr = /* @__PURE__ */ t({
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
				...Object.keys(oe[e] || {}),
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
				text: e === "status" && d[t] || n.get(t)?.label || (t.includes(",") ? qn(r.column, {
					...r.modelValue,
					[s.value]: t
				}, r.facets) : W(e, t)),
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
			i("update:modelValue", Yn(r.column, r.modelValue)), i("done");
		}
		return (t, r) => e.column.key === "type" ? (n(), x(fr, {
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
		}, [e.column.kind === "search" ? (n(), N("div", pr, [S("label", { for: `${j(a)}-search` }, b(e.column.key === "task_id" ? "任务 ID" : e.column.label), 9, mr), S("input", {
			id: `${j(a)}-search`,
			value: c.value,
			type: "search",
			inputmode: e.column.key === "task_id" ? "numeric" : void 0,
			placeholder: e.column.placeholder,
			onInput: r[1] ||= (e) => m(s.value, e.target.value)
		}, null, 40, hr)])) : e.column.kind === "select" ? (n(), N("div", {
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
		}, null, 40, _r), S("span", vr, b(l[e.column.group || ""] || "全部"), 1)], 2), (n(!0), N(g, null, o(f.value, (e) => (n(), N("label", {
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
			}, null, 40, yr),
			S("span", br, b(e.text), 1),
			e.count == null ? p("", !0) : (n(), N("span", xr, b(e.count), 1))
		], 2))), 128))], 8, gr)) : (n(), N("div", Sr, [
			r[7] ||= S("p", { class: "tc-filter-hint" }, "按创建日期筛选任务。", -1),
			S("div", Cr, [S("label", { for: `${j(a)}-from` }, "创建日期起", 8, wr), S("input", {
				id: `${j(a)}-from`,
				value: e.modelValue.created_from,
				type: "date",
				onInput: r[4] ||= (e) => m("created_from", e.target.value)
			}, null, 40, Tr)]),
			S("div", Er, [S("label", { for: `${j(a)}-to` }, "创建日期止", 8, Dr), S("input", {
				id: `${j(a)}-to`,
				value: e.modelValue.created_to,
				type: "date",
				onInput: r[5] ||= (e) => m("created_to", e.target.value)
			}, null, 40, Or)])
		])), S("div", kr, [S("button", {
			type: "button",
			class: "ui-link",
			disabled: !j(Kn)(e.column, e.modelValue),
			onClick: _
		}, "清除此列", 8, Ar), r[8] ||= S("button", {
			type: "submit",
			class: "ui-button"
		}, "完成", -1)])], 32));
	}
}), Mr = { class: "tc-mobile-filters" }, Nr = { class: "tc-filter-column-picker" }, Pr = ["value"], Fr = /* @__PURE__ */ t({
	__name: "TaskFilters",
	props: {
		modelValue: {},
		facets: {},
		open: { type: Boolean }
	},
	emits: ["update:modelValue", "update:open"],
	setup(e, { emit: t }) {
		let i = e, s = t, c = v(Gn[0].key), u = D(() => Gn.find((e) => e.key === c.value)), d = D(() => Gn.filter((e) => Kn(e, i.modelValue)).length);
		return (t, i) => (n(), N("div", Mr, [l(Fe, {
			label: "任务条件",
			wide: c.value === "type",
			"trigger-label": d.value ? `筛选（${d.value}）` : "筛选",
			active: d.value > 0,
			open: e.open,
			"onUpdate:open": i[3] ||= (e) => s("update:open", e)
		}, {
			default: r(() => [S("label", Nr, [i[4] ||= P("筛选列", -1), a(S("select", { "onUpdate:modelValue": i[0] ||= (e) => c.value = e }, [(n(!0), N(g, null, o(j(Gn), (t) => (n(), N("option", {
				key: t.key,
				value: t.key
			}, b(t.label) + b(j(Kn)(t, e.modelValue) ? " · 已筛选" : ""), 9, Pr))), 128))], 512), [[m, c.value]])]), (n(), x(jr, {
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
}), Ir = /* @__PURE__ */ t({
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
		return (t, a) => (n(), x(Fe, {
			label: e.column.label,
			wide: e.column.key === "type",
			active: j(Kn)(e.column, e.modelValue),
			summary: j(qn)(e.column, e.modelValue, e.facets),
			open: e.open,
			"onUpdate:open": a[2] ||= (e) => i("update:open", e)
		}, {
			default: r(() => [l(jr, {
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
}), Lr = /* @__PURE__ */ new Set([
	"failed",
	"attention_required",
	"request_unknown",
	"manual_reconcile",
	"password_confirmation_pending"
]), Rr = /* @__PURE__ */ new Set([
	"running",
	"waiting",
	"stopping",
	"cancelling",
	"settling"
]), zr = /* @__PURE__ */ new Set([
	"cancelled",
	"stopped",
	"interrupted"
]), Br = {
	email_verification_pending: "待验证或补全",
	credential_pending_confirmation: "凭证待核验"
};
function Vr(e, t, n) {
	let r = `${e === "status" ? "执行状态" : "目标状态"}：${W(e, t)}${t ? `（${t}）` : ""}`;
	return n && n !== t ? `${r} · 原始状态：${n}` : r;
}
function Hr(e) {
	return e.next_actions?.some((e) => e.action === "await_child") ? "等待子任务" : "等待中";
}
function Ur(e) {
	let t = String(e.status || ""), n = String(e.target_status || ""), r = {
		label: W("status", t),
		tone: U(t),
		title: Vr("status", t, e.internal_status)
	};
	e.debug_pause ? (r.label = "已暂停", r.tone = "warning", r.secondary = "等待结束调试", r.title = `调试暂停 · ${r.title}`) : ["queued", "pending"].includes(t) ? (r.label = "排队中", r.tone = "warning", r.secondary = G(e) || void 0) : Rr.has(t) ? (r.label = "进行中", t === "waiting" && (r.secondary = G(e) || Hr(e)), ["stopping", "cancelling"].includes(t) && (r.secondary = "停止中"), t === "settling" && (r.secondary = "收尾中")) : t === "success" ? r.label = "已完成" : t === "partial_success" ? r.label = "部分完成" : Lr.has(t) ? (r.label = "失败", r.tone = "danger") : zr.has(t) && (r.label = "已停止");
	let i = !e.debug_pause && (Lr.has(n) && Lr.has(t) || n === "completed" && t === "success" || n === "in_progress" && Rr.has(t) || n === "pending" && [
		"queued",
		"pending",
		"waiting"
	].includes(t) || n === "cancelled" && ["cancelled", "stopped"].includes(t));
	return {
		execution: r,
		target: !n || i ? null : {
			label: Br[n] || W("target_status", n),
			tone: U(n),
			title: Vr("target_status", n, e.internal_target_status)
		}
	};
}
// src/features/tasks/resultSummary.ts
var Q = (e, t = "neutral", n) => ({
	label: e,
	...n ? { secondary: n } : {},
	tone: t
}), Wr = (e) => Array.isArray(e) ? e.map(V) : [], $ = (e) => String(e || "").toLowerCase(), Gr = /* @__PURE__ */ new Set([
	"unknown",
	"request_unknown",
	"attention_required",
	"manual_reconcile",
	"unconfirmed",
	"password_confirmation_pending",
	"credential_pending_confirmation"
]), Kr = /* @__PURE__ */ new Set([
	"failed",
	"error",
	"deactivated"
]);
function qr(e) {
	let t = e.error_info;
	if (!t) return !1;
	for (let e of ["cause_code", "code"]) {
		let n = $(t[e]).trim();
		if (n) {
			if (Gr.has(n) || ["unknown.unclassified", "task.pending"].includes(n) || /(?:_receipt_missing|_failure_diagnostics_missing|_evidence_missing|_unconfirmed|_request_unknown|\.confirmation|\.safety)$/.test(n)) return !1;
			if (Me({ [e]: n }) !== Me()) return !0;
		}
	}
	return !1;
}
var Jr = {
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
}, Yr = {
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
function Xr(e, t) {
	let n = V(e.result_summary), r = $(e.status), i = $(n.extraction_status), a = $(n.payment_status);
	return ["succeeded", "success"].includes(i) || !i && n.ok === !0 && n.has_link === !0 ? ["failed", "error"].includes(a) ? Q("提链成功", "danger", "支付失败") : [
		"succeeded",
		"success",
		"paid"
	].includes(a) ? Q("提链成功", "success", "支付成功") : Gr.has(a) ? Q("提链成功", "warning", "支付待确认") : [
		"pending",
		"pending_payment",
		"processing"
	].includes(a) || n.mode === "manual_payment" && a === "not_started" ? Q("提链成功", "warning", n.mode === "manual_payment" ? "待手动支付" : "支付处理中") : [
		"cancelled",
		"stopped",
		"interrupted"
	].includes(r) ? Q("提链成功", "warning", "后续已中断") : Gr.has(r) || Gr.has($(e.internal_status)) ? Q("提链成功", "warning", "后续待确认") : ["failed", "partial_success"].includes(r) ? Q("提链成功", "danger", "后续失败") : Q("提链成功", "success") : Kr.has(i) || qr(e) ? Q(t, "danger") : Gr.has(i) ? Q("提链待确认", "warning") : ["pending", "queued"].includes(i) ? Q("等待提链", "warning") : i === "running" ? Q("提链中", "active") : r === "cancelled" ? Q("已取消") : ["stopped", "interrupted"].includes(r) ? Q("执行已中断", "warning") : Gr.has(r) || Gr.has($(e.internal_status)) ? Q("提链待确认", "warning") : e.error_message || e.error_info || n.ok === !1 || r === "failed" ? Q(t, "danger") : n.ok === !0 ? Q("提链流程完成", "success") : Q("提链结果缺失", "warning");
}
function Zr(e, t) {
	let n = V(e.result_summary), r = $(e.status), i = Array.isArray(n.plan_check_countries) && n.plan_check_countries.length === 0, a = i ? [] : Wr(n.plan_check_country_results).filter((e) => e.country), o = a.length ? a.filter((e) => e.status === "success").length : Number(n.country_success_count || 0), s = a.length ? a.filter((e) => ["failed", "cancelled"].includes($(e.status))).length : !i && Array.isArray(n.failed_countries) ? n.failed_countries.length : 0, c = a.length || (i ? 0 : Number(n.country_total_count || 0)), l = a.length ? a.flatMap((e) => {
		let t = e.status === "success", n = V(e.result);
		return !t && !e.last_success_at ? [] : Wr(n.account_promotions).map((e) => ({
			...e,
			stale: !t || e.stale === !0
		}));
	}) : Wr(n.account_promotions), u = l.some((e) => e.stale === !0) || a.some((e) => e.status !== "success" && e.last_success_at && Object.keys(V(e.result)).length > 0);
	if (s > 0 && o > 0 || !i && n.plan_check_partial === !0) return Q("部分失败", "warning", u ? "含历史数据" : void 0);
	if (c > 0 && s >= c) return u ? Q("查询失败", "danger", "含历史数据") : Q(t, "danger");
	if (qr(e)) return Q(t, "danger");
	if (Gr.has(r) || Gr.has($(e.internal_status)) || Gr.has($(n.status))) return Q("查询待确认", "warning", u ? "含历史数据" : void 0);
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
function Qr(e, t = "执行异常") {
	let n = R(e);
	if (n) return n;
	let r = V(e.result_summary), i = $(e.status), a = e.task_type, o = t && [...t].length <= 10 ? t : "执行异常";
	if (e.debug_pause) return Q("调试已暂停", "warning");
	if (["queued", "pending"].includes(i)) {
		let t = e.admission_wait_reasons?.[0]?.code || e.admission_wait_reason || "";
		return Q(Jr[String(t)] || "等待执行", "warning");
	}
	if (i === "waiting") {
		let t = e.admission_wait_reasons?.[0]?.code || e.admission_wait_reason || "";
		return Q(Jr[String(t)] || Hr(e), "warning");
	}
	if (i === "running") return Q("执行中", "active");
	if (["stopping", "cancelling"].includes(i)) return Q("正在停止", "warning");
	if (i === "settling") return Q("正在收尾", "active");
	if (a === "extract_link") return Xr(e, o);
	if (a === "email_change" && r.email_change_confirmed === !0) return Q("邮箱已换绑", "success", V(r.post_change_live_check).accepted ? "刷新已排队" : "刷新待处理");
	if (a === "codex_retry" && r.ok === !0) {
		let e = $(V(r.sub2api_sync).status);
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
	if (a === "plan_check") return Zr(e, o);
	if (i === "cancelled") return Q("已取消");
	if (["stopped", "interrupted"].includes(i)) return Q("执行已中断", "warning");
	if (qr(e)) return Q(o, "danger");
	if (Gr.has(i) || Gr.has($(e.internal_status)) || Gr.has($(r.status))) return Q("结果待确认", "warning");
	if (["deactivated", "account_deactivated"].includes($(e.target_status)) || i === "deactivated") return Q("账号已停用", "danger");
	let s = a === "sub2api_scan" || a === "c2a_scan";
	if (e.error_message || e.error_info || Kr.has(i) || !s && r.ok === !1) return Q(o, "danger");
	if (i === "partial_success") return Q("部分完成", "warning");
	if (s) return i === "success" ? Q(a === "c2a_scan" && r.continuation_only === !0 ? "接续检查完成" : Yr[a], "success") : Q("扫描未完成", "warning");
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
	return a === "deactivation_mail" && typeof r.detected == "boolean" ? Q(r.detected ? "发现封号邮件" : "未见封号邮件", r.detected ? "warning" : "neutral") : a === "live_check" && r.ok === !0 ? Q("账号正常", "success") : a === "token_refresh" && r.ok === !0 ? Q("令牌已刷新", "success") : a === "account_inspection_batch" && Number(r.failed_count) > 0 ? Q("巡检已完成", "warning", "存在失败") : i === "success" || r.ok === !0 ? Q(Yr[a] || "任务已完成", "success") : Q("结果未记录");
}
// src/features/tasks/TaskResultCell.vue
var $r = /* @__PURE__ */ t({
	__name: "TaskResultCell",
	props: { task: {} },
	setup(e) {
		let t = e, i = D(() => Qr(t.task, Me(t.task.error_info))), a = D(() => {
			if (["ready", "stale"].includes(String(t.task.diagnostic_state))) {
				let e = t.task.diagnostic;
				return [
					e?.primary ? le(e.primary.reason_code) : "",
					...e ? Oe(e) : [],
					t.task.error_message ? `原始记录：${t.task.error_message}` : ""
				].filter(Boolean);
			}
			return [...new Set([
				H(t.task),
				t.task.error_info?.display_code,
				t.task.error_info?.cause_display_code,
				t.task.error_info || t.task.error_message ? he(t.task.error_info, t.task.error_message) : "",
				t.task.error_message,
				t.task.error_code,
				t.task.error_info?.code,
				t.task.error_info?.cause_code
			].filter((e) => !!e))];
		});
		return (e, t) => (n(), x(Be, w(i.value, { title: a.value.join("\n") }), {
			details: r(() => [(n(!0), N(g, null, o(a.value, (e, t) => (n(), N("p", { key: t }, b(e), 1))), 128))]),
			_: 1
		}, 16, ["title"]));
	}
}), ei = ["aria-busy"], ti = [
	"checked",
	"indeterminate",
	"disabled"
], ni = {
	"data-label": "选择",
	class: "ui-col-check"
}, ri = [
	"checked",
	"aria-label",
	"onChange"
], ii = { "data-label": "ID" }, ai = ["onClick"], oi = { "data-label": "类型" }, si = { "data-label": "目标" }, ci = { key: 0 }, li = {
	key: 1,
	class: "tc-muted-placeholder"
}, ui = {
	key: 1,
	class: "tc-muted-placeholder",
	"aria-label": "无目标"
}, di = { "data-label": "执行状态" }, fi = ["title"], pi = ["title"], mi = { "data-label": "目标状态" }, hi = ["title"], gi = {
	key: 1,
	class: "tc-cell-line tc-muted-placeholder",
	"aria-label": "无额外目标状态"
}, _i = { "data-label": "批次 / 触发" }, vi = ["onClick"], yi = { "data-label": "运行次数" }, bi = { "data-label": "当前步骤" }, xi = {
	"data-label": "创建 / 完成",
	class: "ui-time"
}, Si = { "data-label": "结果 / 错误" }, Ci = { "data-label": "操作" }, wi = { class: "ui-row-actions tc-row-actions" }, Ti = ["onClick"], Ei = ["disabled", "onClick"], Di = ["disabled", "onClick"], Oi = ["disabled", "onClick"], ki = /* @__PURE__ */ t({
	__name: "TaskTable",
	props: {
		items: {},
		selected: {},
		loading: { type: Boolean },
		error: {},
		busy: { type: Boolean },
		filters: { default: I },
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
			...Ur(e)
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
		], { widths: m, resize: h, resizeWithKeyboard: v, resetColumns: y } = Le({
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
			return L(e) || e.current_stage_label || W("stage", e.current_stage);
		}
		function T(e) {
			return [
				e.current_stage_label || W("stage", e.current_stage),
				L(e),
				me(e.duration_ms)
			].filter(Boolean).join(" · ");
		}
		function O(e) {
			return String(e.bulk_batch_id || V(e.bulk_context).batch_id || "");
		}
		function k(e) {
			return String(e.bulk_round_id || V(e.bulk_context).round_id || "");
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
			}, null, 40, ti)) : (n(), N(g, { key: 1 }, [r < f.length - 1 && j(Gn)[r - 1] ? (n(), x(Ir, {
				key: 0,
				column: j(Gn)[r - 1],
				"model-value": e.filters,
				facets: e.facets,
				open: e.openFilter === j(Gn)[r - 1].key,
				"onUpdate:modelValue": i[1] ||= (e) => s("update:filters", e),
				"onUpdate:open": (e) => s("update:openFilter", e ? j(Gn)[r - 1].key : null)
			}, null, 8, [
				"column",
				"model-value",
				"facets",
				"open",
				"onUpdate:open"
			])) : (n(), N(g, { key: 1 }, [P(b(t), 1)], 64)), r < f.length - 1 ? (n(), x(Re, {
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
				S("td", ni, [S("input", {
					type: "checkbox",
					checked: e.selected.has(t.id),
					"aria-label": `选择任务 #${t.id}`,
					onChange: (e) => s("select", t.id, e.target.checked)
				}, null, 40, ri)]),
				S("td", ii, [S("button", {
					type: "button",
					class: "ui-link tc-task-id",
					onClick: (e) => s("detail", t.id)
				}, "#" + b(t.id), 9, ai)]),
				S("td", oi, [l(Pe, { text: j(W)("task_type", t.task_type) }, null, 8, ["text"])]),
				S("td", si, [C(t) || ee(t) ? (n(), x(Pe, {
					key: 0,
					text: C(t) || "—",
					secondary: ee(t) || void 0
				}, {
					default: r(() => [C(t) ? (n(), N("strong", ci, b(C(t)), 1)) : (n(), N("span", li, "—"))]),
					_: 2
				}, 1032, ["text", "secondary"])) : (n(), N("span", ui, "—"))]),
				S("td", di, [S("span", {
					class: E(["ui-badge tc-badge", `ui-badge--${i.tone}`]),
					title: i.title
				}, b(i.label), 11, fi), i.secondary ? (n(), N("span", {
					key: 0,
					class: "tc-subline tc-cell-line",
					title: i.secondary
				}, b(i.secondary), 9, pi)) : p("", !0)]),
				S("td", mi, [a ? (n(), N("span", {
					key: 0,
					class: E(["ui-badge tc-badge", `ui-badge--${a.tone}`]),
					title: a.title
				}, b(a.label), 11, hi)) : (n(), N("span", gi, "—"))]),
				S("td", _i, [l(Pe, {
					text: t.batch_title || t.batch_uuid || (O(t) ? "查看批次" : "单任务"),
					secondary: j(W)("trigger", t.trigger)
				}, {
					default: r(() => [O(t) ? (n(), N("button", {
						key: 0,
						type: "button",
						class: "ui-link",
						onClick: (e) => s("batch", O(t), k(t))
					}, b(t.batch_title || t.batch_uuid || "查看批次"), 9, vi)) : (n(), N(g, { key: 1 }, [P(b(t.batch_title || t.batch_uuid || "单任务"), 1)], 64))]),
					_: 2
				}, 1032, ["text", "secondary"])]),
				S("td", yi, [l(Pe, {
					text: `${t.run_count || 0} 次`,
					secondary: `最近 #${t.last_run_no || "—"}`
				}, null, 8, ["text", "secondary"])]),
				S("td", bi, [l(Pe, {
					text: w(t),
					secondary: j(me)(t.duration_ms),
					title: T(t),
					tone: j(L)(t) ? "danger" : "neutral"
				}, null, 8, [
					"text",
					"secondary",
					"title",
					"tone"
				])]),
				S("td", xi, [l(Pe, {
					text: j(Ne)(t.created_at),
					secondary: j(Ne)(t.completed_at)
				}, null, 8, ["text", "secondary"])]),
				S("td", Si, [l($r, { task: t }, null, 8, ["task"])]),
				S("td", Ci, [S("div", wi, [
					S("button", {
						type: "button",
						class: "ui-link",
						onClick: (e) => s("detail", t.id)
					}, "详情", 8, Ti),
					j(B)(t) ? (n(), N("button", {
						key: 0,
						type: "button",
						class: "ui-link",
						disabled: e.busy,
						onClick: (e) => s("action", t, "retry")
					}, "重跑", 8, Ei)) : p("", !0),
					j(z)(t) ? (n(), N("button", {
						key: 1,
						type: "button",
						class: "ui-link ui-link--danger",
						disabled: e.busy,
						onClick: (e) => s("action", t, "terminate")
					}, b(t.status === "queued" ? "取消" : "终止"), 9, Di)) : p("", !0),
					j(ie)(t) ? p("", !0) : (n(), N("button", {
						key: 2,
						type: "button",
						class: "ui-link ui-link--danger",
						disabled: e.busy,
						onClick: (e) => s("action", t, "delete")
					}, "删除", 8, Oi))
				])])
			], 2))), 128)), e.items.length ? p("", !0) : (n(), x(ze, {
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
		], 4)], 8, ei));
	}
});
// src/features/tasks/useTaskList.ts
function Ai() {
	let t = c(I()), n = v(1), r = v(20), a = v(0), o = v([]), s = v({}), l = v(), u = v(/* @__PURE__ */ new Set()), d = v(!1), p = v(""), m = v(!1), h = D(() => Math.max(1, Math.ceil(a.value / r.value))), g = 0, _ = null, y, b, x = 0, S = 0, C = "", ee = "", w = "", T = !1, E = /* @__PURE__ */ new Set([
		"task_id",
		"target",
		"batch",
		"result"
	]), O, k = () => JSON.stringify({ ...t }), A = (e = k()) => T && (C !== e || Date.now() - S >= 3e4);
	function te(t = 0, n = !1) {
		clearTimeout(b);
		let r = ++x, i = () => {
			r === x && m.value && !document.hidden && M({ background: n });
		};
		t ? b = setTimeout(i, t) : e(i);
	}
	let j = () => {
		clearTimeout(y), m.value && !document.hidden && (y = setTimeout(() => void M({ background: !0 }), 5e3));
	};
	async function M(e = {}) {
		clearTimeout(y), clearTimeout(b), ++x;
		let i = {
			...t,
			page: n.value,
			page_size: r.value
		}, c = JSON.stringify(i), f = k(), m = !!(e.metadata || A(f)), v = ++g;
		_?.abort(), _ = new AbortController(), d.value = !e.background || w !== c;
		try {
			let e = await F.list({
				...i,
				include_facets: +!!m,
				include_diagnostic_facets: +!!m,
				include_batches: 0
			}, _.signal);
			if (v !== g) return;
			if (a.value = Number(e.total || 0), n.value > h.value) {
				n.value = h.value;
				return;
			}
			let t = c + (e.revision || JSON.stringify(e.items));
			if (ee !== t) {
				o.value = e.items || [], ee = t;
				let n = new Set(o.value.map((e) => e.id));
				u.value = new Set([...u.value].filter((e) => n.has(e)));
			}
			e.facets && (s.value = e.facets), e.diagnostic_coverage && (l.value = e.diagnostic_coverage), m && (S = Date.now(), C = f), w = c, p.value = "";
		} catch (e) {
			v === g && !We(e) && (p.value = e instanceof Error ? e.message : "任务列表加载失败");
		} finally {
			v === g && (d.value = !1, _ = null, !m && A() ? te(0, !0) : j());
		}
	}
	function N(e) {
		e !== m.value && (m.value = e, clearTimeout(y), clearTimeout(b), e && !document.hidden ? te(0, !0) : (++x, _?.abort(), ++g, d.value = !1));
	}
	function P(e) {
		e !== T && (T = e, !_ && A() && m.value && !document.hidden && te(0, !0));
	}
	function ne(e, r = !0) {
		Object.assign(t, r ? {
			...I(),
			...e
		} : e), n.value = 1, u.value = /* @__PURE__ */ new Set();
	}
	function L(e, t) {
		let n = new Set(u.value);
		t ? n.add(e) : n.delete(e), u.value = n;
	}
	function R(e) {
		u.value = new Set(e ? o.value.map((e) => e.id) : []);
	}
	i(() => ({
		...t,
		page: n.value,
		page_size: r.value
	}), (e, r) => {
		u.value = /* @__PURE__ */ new Set(), clearTimeout(y);
		let i = Object.keys(t).filter((t) => e[t] !== r[t]);
		if (i.length && (s.value = {}, l.value = void 0, C = "", O = i.every((e) => E.has(e)) && e.page_size === r.page_size ? 260 : 0, n.value !== 1)) {
			n.value = 1;
			return;
		}
		let a = O ?? 0;
		O = void 0, ++g, _?.abort(), te(a);
	});
	let re = () => {
		clearTimeout(y), document.hidden ? (++x, clearTimeout(b), _?.abort(), ++g, d.value = !1) : m.value && te(0, !0);
	};
	return document.addEventListener("visibilitychange", re), f(() => {
		++g, ++x, _?.abort(), clearTimeout(y), clearTimeout(b), document.removeEventListener("visibilitychange", re);
	}), {
		filters: t,
		page: n,
		size: r,
		pages: h,
		total: a,
		items: o,
		facets: s,
		diagnosticCoverage: l,
		selected: u,
		loading: d,
		error: p,
		visible: m,
		refresh: M,
		setVisible: N,
		setFacetsVisible: P,
		applyFilters: ne,
		toggle: L,
		togglePage: R
	};
}
// src/features/tasks/TaskCenter.vue?vue&type=script&setup=true&lang.ts
var ji = {
	class: "tc-root",
	"aria-label": "统一任务中心"
}, Mi = { class: "ui-list tc-workspace" }, Ni = {
	class: "ui-list-count tc-count",
	role: "status"
}, Pi = {
	class: "tc-target-search",
	role: "search"
}, Fi = ["value", "onKeydown"], Ii = {
	key: 0,
	class: "tc-selection",
	role: "status"
}, Li = {
	key: 1,
	class: "tc-bulk-actions",
	role: "group",
	"aria-label": "选中任务批量操作"
}, Ri = ["disabled", "onClick"], zi = ["title"], Bi = ["disabled"], Vi = {
	class: "tc-diagnostic-filters",
	"aria-label": "原因筛选"
}, Hi = {
	key: 0,
	class: "tc-diagnostic-coverage",
	role: "status"
}, Ui = ["role"], Wi = {
	key: 1,
	class: "tc-skipped-feedback"
}, Gi = /* @__PURE__ */ t({
	__name: "TaskCenter",
	props: { notify: { type: Function } },
	emits: ["batch", "changed"],
	setup(t, { expose: s, emit: c }) {
		let u = t, f = c, m = Ai(), { filters: _, page: y, size: C, pages: w, total: O, items: k, facets: A, diagnosticCoverage: M, selected: I, loading: L, error: R, visible: re } = m, z = v(null), B = v(null), H = v(!1), U = v(null), W = v(null), oe = v(_.target || ""), se;
		i(() => _.target, (e) => {
			clearTimeout(se), oe.value = e || "";
		}), ee(() => clearTimeout(se)), i(U, (e) => {
			m.setFacetsVisible(e === "mobile" || Gn.some((t) => t.key === e && t.kind === "select"));
		});
		let ce = D(() => Gn.filter((e) => Kn(e, _))), G = D(() => !!_.team_id), le = D(() => {
			let e = ce.value.map((e) => {
				let t = `${e.label}：${qn(e, _, A.value)}`, n = e.key === "type" ? Jn(_.type).length : 0;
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
		}), K = v([]), q = D(() => k.value.filter((e) => I.value.has(e.id))), J = D(() => Object.fromEntries([
			"retry",
			"cancel",
			"terminate",
			"delete"
		].map((e) => [e, q.value.filter((t) => ae(t, e)).length]))), Y = {
			retry: "重跑",
			cancel: "取消排队",
			terminate: "终止运行",
			delete: "删除"
		}, X = Intl.DateTimeFormat().resolvedOptions().timeZone;
		function ue(e) {
			Object.assign(_, e);
		}
		function de(e) {
			clearTimeout(se);
			let t = e.trim();
			t !== (_.target || "") && ue({
				..._,
				target: t
			});
		}
		function fe(e) {
			oe.value = e, clearTimeout(se), se = setTimeout(() => de(e), 250);
		}
		function pe() {
			clearTimeout(se), oe.value = "", de(""), W.value?.focus();
		}
		function me(e) {
			if (e === "team_id") {
				ue({
					..._,
					team_id: ""
				});
				return;
			}
			let t = Gn.find((t) => t.key === e);
			t && ue(Yn(t, _));
		}
		function he() {
			_.team_id && window.TeamsPage?.navigate?.({
				view: "detail",
				team_id: _.team_id,
				section: "invitations"
			});
		}
		function ge(e, t, n) {
			z.value?.open(e, t, n);
		}
		async function _e(t = {}) {
			t.filters && (t.taskId || z.value?.close?.(), m.applyFilters(t.filters)), t.taskId && (await e(), ge(t.taskId, t.runId, t.stepId));
		}
		function ve(e) {
			e || (U.value = null), m.setVisible(e);
		}
		function ye() {
			z.value?.close();
		}
		async function be(e = {}) {
			re.value && await m.refresh(e);
		}
		function xe() {
			be(), f("changed");
		}
		async function Se(e, t) {
			if (!H.value && !(t === "delete" && ie(e))) {
				if (t !== "retry") {
					let n = t === "delete" ? `确定删除任务 #${e.id}？\n\n任务会从任务中心隐藏，历史审计记录仍会保留。` : e.status === "queued" ? `确定取消排队中的任务 #${e.id}？` : `确定终止任务 #${e.id}？\n\n任务会立即收口，已发出的远端请求证据会保留。`;
					if (!window.confirm(n)) return;
				}
				H.value = !0, K.value = [];
				try {
					let n = await F.action(e.id, t), r = V(n.data || n), i = t === "retry" ? r.round_id || r.bulk_round_id ? "重跑已受理，已创建所属批次的新轮次" : "任务已重新入队" : t === "delete" ? "任务已删除" : n.state === "cancelled" ? "任务已取消" : "任务已终止，原请求证据已保留";
					Ue(i, void 0, u.notify), I.value.delete(e.id), await be(), f("changed");
				} catch (e) {
					Ue(`${Y[t]}失败：${e instanceof Error ? e.message : String(e)}`, void 0, u.notify);
				} finally {
					H.value = !1;
				}
			}
		}
		async function Ce(e) {
			if (H.value) return;
			let t = q.value.filter((t) => ae(t, e));
			if (!t.length) return;
			let n = e === "retry" ? "原任务记录和运行日志会保留，废号或无重跑来源的任务会跳过。" : e === "cancel" ? "只取消尚未开始的排队任务。" : e === "delete" ? "任务会从任务中心隐藏，历史审计记录仍会保留。" : "运行中的任务会立即收口，已发出的远端请求证据会保留。";
			if (window.confirm(`确定${Y[e]}选中的 ${t.length} 个任务吗？\n\n${n}`)) {
				H.value = !0, K.value = [];
				try {
					let n = t.map((e) => e.id), r = e === "terminate" ? await F.bulk(e, n, { onAccepted: (e) => {
						Ue(`终止请求已受理，正在等待结果（命令 ${e.command_id}）`, void 0, u.notify);
					} }) : await F.bulk(e, n), i = Array.isArray(r.accepted) ? r.accepted : [];
					K.value = (r.skipped || []).map((e) => ({
						id: e.task_id,
						message: e.error || e.message || "操作未接受"
					}));
					let a = Number(r.accepted_count ?? i.length), o = "";
					if (e === "cancel") {
						let e = i.filter((e) => e.state === "cancelled").length, t = i.filter((e) => e.state === "cancelling").length;
						o = `已取消 ${e} 个，取消中 ${t} 个${a - e - t > 0 ? `，已受理 ${a - e - t} 个` : ""}`;
					} else o = `已${Y[e]} ${a} 个`;
					let s = new Set(i.map((e) => String(e.task_id)));
					I.value = new Set([...I.value].filter((e) => !s.has(String(e)))), K.value.length && (o += `，跳过 ${K.value.length} 个`), Ue(o, void 0, u.notify), await be(), f("changed");
				} catch (t) {
					Ue(t instanceof ne ? t.message : `${Y[e]}失败：${t instanceof Error ? t.message : String(t)}`, void 0, u.notify);
				} finally {
					H.value = !1;
				}
			}
		}
		return s({
			open: _e,
			refresh: be,
			closeDetail: ye,
			setVisible: ve
		}), (e, t) => (n(), N(g, null, [a(S("section", ji, [S("div", Mi, [
			l(He, { filtered: ce.value.length > 0 || G.value }, {
				actions: r(() => [
					j(_).team_id ? (n(), N("button", {
						key: 0,
						type: "button",
						class: "ui-button",
						onClick: he
					}, "返回该 Team")) : p("", !0),
					l(Fr, {
						"model-value": j(_),
						facets: j(A),
						open: U.value === "mobile",
						"onUpdate:modelValue": ue,
						"onUpdate:open": t[2] ||= (e) => U.value = e ? "mobile" : null
					}, null, 8, [
						"model-value",
						"facets",
						"open"
					]),
					ce.value.length || G.value ? (n(), N("button", {
						key: 1,
						type: "button",
						class: "ui-link",
						onClick: t[3] ||= (e) => j(m).applyFilters({})
					}, "清除全部筛选")) : p("", !0),
					S("span", {
						class: "tc-timezone",
						title: j(X)
					}, "时间按 " + b(j(X)) + " 显示", 9, zi),
					S("button", {
						type: "button",
						class: "ui-link",
						onClick: t[4] ||= (e) => B.value?.resetColumns()
					}, "恢复列宽"),
					S("button", {
						id: "btnRefreshTasksV2",
						type: "button",
						class: "ui-button ui-refresh-button",
						disabled: j(L),
						onClick: t[5] ||= (e) => j(m).refresh()
					}, b(j(L) ? "刷新中…" : "刷新"), 9, Bi)
				]),
				default: r(() => [
					S("span", Ni, b(j(O).toLocaleString()) + " 个任务", 1),
					S("div", Pi, [S("input", {
						ref_key: "targetInput",
						ref: W,
						type: "search",
						value: oe.value,
						placeholder: "搜索目标邮箱 / 账号...",
						"aria-label": "搜索任务目标",
						autocomplete: "off",
						onInput: t[0] ||= (e) => fe(e.target.value),
						onKeydown: [t[1] ||= h(T((e) => de(oe.value), ["prevent"]), ["enter"]), h(T(pe, ["prevent"]), ["esc"])]
					}, null, 40, Fi), oe.value ? (n(), N("button", {
						key: 0,
						type: "button",
						class: "tc-target-search__clear",
						"aria-label": "清空目标搜索",
						title: "清空目标搜索",
						onClick: pe
					}, "×")) : p("", !0)]),
					q.value.length ? (n(), N("span", Ii, "已选 " + b(q.value.length) + " 项", 1)) : p("", !0),
					q.value.length ? (n(), N("div", Li, [(n(), N(g, null, o([
						"retry",
						"cancel",
						"terminate",
						"delete"
					], (e) => S("button", {
						key: e,
						type: "button",
						class: E(["ui-button", { "ui-button--danger": e === "delete" || e === "terminate" }]),
						disabled: H.value || !J.value[e],
						onClick: (t) => Ce(e)
					}, b(Y[e]) + b(J.value[e] ? `（${J.value[e]}）` : ""), 11, Ri)), 64))])) : p("", !0),
					l(Ie, {
						items: le.value,
						onRemove: me
					}, null, 8, ["items"])
				]),
				_: 1
			}, 8, ["filtered"]),
			S("div", Vi, [(n(!0), N(g, null, o(j(Gn).slice(10), (e) => (n(), x(Ir, {
				key: e.key,
				column: e,
				"model-value": j(_),
				facets: j(A),
				open: U.value === e.key,
				"onUpdate:modelValue": ue,
				"onUpdate:open": (t) => U.value = t ? e.key : null
			}, null, 8, [
				"column",
				"model-value",
				"facets",
				"open",
				"onUpdate:open"
			]))), 128))]),
			j(M) ? (n(), N("p", Hi, [P(" 当前普通筛选范围共 " + b(j(M).total) + " 项，诊断有效 " + b(j(M).ready) + " 项。 ", 1), j(M).complete ? (n(), N(g, { key: 1 }, [P("规范诊断已覆盖当前范围。")], 64)) : (n(), N(g, { key: 0 }, [P("历史待规范化 " + b(j(M).legacy) + " 项、诊断已过期 " + b(j(M).stale) + " 项；具体原因筛选只查询有效诊断，未覆盖项仍可在默认列表或诊断状态中查看。", 1)], 64))])) : p("", !0),
			j(R) && j(k).length || K.value.length ? (n(), N("div", {
				key: 1,
				class: E(["ui-list-feedback tc-feedback", { "is-error": j(R) && j(k).length }]),
				role: j(R) && j(k).length ? "alert" : "status"
			}, [j(R) && j(k).length ? (n(), N(g, { key: 0 }, [S("span", null, b(j(R)), 1), S("button", {
				type: "button",
				class: "ui-link",
				onClick: t[6] ||= (e) => j(m).refresh()
			}, "重试")], 64)) : p("", !0), K.value.length ? (n(), N("div", Wi, [S("details", null, [t[13] ||= S("summary", null, "查看跳过原因", -1), S("ul", null, [(n(!0), N(g, null, o(K.value, (e) => (n(), N("li", { key: e.id }, "#" + b(e.id) + "：" + b(e.message), 1))), 128))])]), S("button", {
				type: "button",
				class: "ui-link tc-feedback-dismiss",
				"aria-label": "关闭跳过原因",
				onClick: t[7] ||= (e) => K.value = []
			}, "关闭")])) : p("", !0)], 10, Ui)) : p("", !0),
			l(ki, {
				ref_key: "table",
				ref: B,
				filters: j(_),
				facets: j(A),
				"open-filter": U.value,
				"onUpdate:openFilter": t[8] ||= (e) => U.value = e,
				"onUpdate:filters": ue,
				items: j(k),
				selected: j(I),
				loading: j(L),
				error: j(R),
				busy: H.value,
				onSelect: j(m).toggle,
				onSelectPage: j(m).togglePage,
				onDetail: ge,
				onAction: Se,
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
			l(Ve, {
				page: j(y),
				"onUpdate:page": t[11] ||= (e) => d(y) ? y.value = e : null,
				size: j(C),
				"onUpdate:size": t[12] ||= (e) => d(C) ? C.value = e : null,
				pages: j(w),
				total: j(O),
				busy: j(L)
			}, null, 8, [
				"page",
				"size",
				"pages",
				"total",
				"busy"
			])
		])], 512), [[te, j(re)]]), l(Vn, {
			ref_key: "detail",
			ref: z,
			onRefresh: xe
		}, null, 512)], 64));
	}
});
// src/main.ts
function Ki(e, t = {}) {
	return O(Gi, t).mount(e);
}
export { Ki as mountTaskCenter };
