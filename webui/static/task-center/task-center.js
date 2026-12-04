import { A as e, C as t, F as n, G as r, H as i, K as a, L as o, M as s, Q as c, S as l, V as u, X as d, Z as f, _ as p, a as m, c as h, d as g, dt as _, et as v, f as y, ft as b, g as x, h as S, i as C, j as w, k as T, l as E, lt as D, m as O, n as k, nt as A, o as j, s as ee, st as M, t as N, v as P, x as F } from "./_plugin-vue_export-helper-BSZsFlS8.js";
import { n as I, t as L } from "./tasks-DASuZ-am.js";
import { t as te } from "./bulkMutations-3wwPI3-H.js";
import { A as ne, B as re, C as ie, D as R, E as z, F as B, H as V, I as ae, L as H, M as oe, N as U, O as se, P as ce, R as le, S as W, T as ue, V as G, _ as de, a as K, b as q, c as fe, d as J, f as pe, g as me, h as he, i as ge, j as _e, k as Y, l as ve, m as ye, n as be, o as xe, p as Se, r as Ce, s as we, t as Te, u as X, v as Ee, w as Z, x as De, y as Oe, z as ke } from "./DiagnosticPanel-BBuHHNCZ.js";
import { a as Ae, i as je, n as Me } from "./taskIds-BlchWwUp.js";
import { t as Ne } from "./errorLabels-CTxl8QLo.js";
import { n as Pe } from "./time-DOD6oyhP.js";
import { n as Fe, r as Ie, t as Le } from "./ListFilterSummary-BHj5oP71.js";
import { n as Re, t as ze } from "./ColumnResizer-SH_iGXBa.js";
import { t as Be } from "./TableState-DIqc-308.js";
import { t as Ve } from "./ListResult-DB6ymNQb.js";
import { t as He } from "./ListPagination-DkDYBtdx.js";
import { t as Ue } from "./ListToolbar-DKzsGzeg.js";
import { t as We } from "./toast-T1KNFB7d.js";
import { n as Ge } from "./client-B5R_MNgP.js";
// src/features/tasks/detail/useTaskDetail.ts
var Ke = (e) => e instanceof Error ? e.message : "读取失败，请重试";
function qe(e = I, t = () => {}) {
	let n = v(!1), r = v(!0), i = v(null), a = v(null), o = A(null), s = A(null), c = A([]), l = A([]), u = v("events"), d = v(null), p = v(""), m = v(""), h = v(""), g = v(""), _ = v(!1), y = v(!1), b = v(!1), x = v(null), S = v(null), C = v("tail"), w = v("tail"), T = v(!1), E = v(!1), D = v(!1), k = v(!1), j = v(!0), ee = O(() => o.value?.runs || []), M = O(() => ee.value.find((e) => je(e.id, a.value))), N = 0, P = 0, F = 0, L = 0, te = !1, ne = !1, re = !1, ie = !1, R = null, z = null, B = null, V = null, ae = null, H, U = new AbortController(), se = !1;
	function ce() {
		H !== void 0 && clearTimeout(H), H = void 0;
	}
	function le() {
		N += 1, U.abort(), U = new AbortController(), ae = null, te = ne = !1, re = ie = !1, R = z = null, _.value = y.value = b.value = !1, ce();
	}
	let W = (e) => e === N && n.value, ue = () => n.value && r.value && !!i.value;
	function G() {
		ce(), ue() && (!o.value || oe(o.value)) && (H = setTimeout(() => void pe(!0), 2e3));
	}
	function de() {
		P += 1, F += 1, te = ne = !1, re = ie = !1, R = z = null, B = V = null, y.value = b.value = !1, s.value = null, m.value = h.value = g.value = "", c.value = [], l.value = [], x.value = S.value = null, T.value = E.value = D.value = k.value = !1, C.value = w.value = "tail", j.value = !0;
	}
	function K(t = "incremental", n = !1) {
		if (!ue() || !a.value || !i.value) return;
		if (t === "incremental" && te) return re ? (n || (y.value = !0), R || Promise.resolve()) : void 0;
		if (t === "incremental" && C.value === "start" && E.value || t === "next" && !E.value) return;
		let r = N, o = ++P, s = t === "tail" || t === "start" || x.value === null, l = {
			limit: 500,
			...t === "start" ? { after_id: 0 } : t !== "tail" && x.value !== null ? { after_id: x.value } : {}
		};
		return te = !0, re = n, n || (y.value = !0), R = (async () => {
			try {
				let n = await e.events(i.value, a.value, l, U.signal);
				if (!W(r) || o !== P) return;
				c.value = s ? n.items : ye(c.value, n.items), x.value = n.next_after_id, B = a.value, (t === "tail" || t === "start") && (C.value = t), s && C.value === "tail" ? (T.value = n.has_more, E.value = !1) : (E.value = n.has_more, C.value === "start" && (T.value = !1)), h.value = "";
			} catch (e) {
				W(r) && o === P && (h.value = Ke(e));
			} finally {
				W(r) && o === P && (te = !1, re = !1, R = null, y.value = !1);
			}
		})(), R;
	}
	function q(t = "incremental", n = !1) {
		if (!ue() || !a.value || !i.value) return;
		if (t === "incremental" && ne) return ie ? (n || (b.value = !0), z || Promise.resolve()) : void 0;
		if (t === "incremental" && w.value === "start" && k.value || t === "next" && !k.value) return;
		let r = N, o = ++F, s = t === "tail" || t === "start" || S.value === null, c = {
			limit: 500,
			...t === "start" ? { cursor: 0 } : t !== "tail" && S.value !== null ? { cursor: S.value } : {}
		};
		return ne = !0, ie = n, n || (b.value = !0), z = (async () => {
			try {
				let n = await e.logs(i.value, a.value, c, U.signal);
				if (!W(r) || o !== F) return;
				l.value = s ? n.items : [...l.value, ...n.items], S.value = n.next_cursor, V = a.value, (t === "tail" || t === "start") && (w.value = t), k.value = n.has_more, D.value = w.value === "tail" && n.available, j.value = n.available, g.value = "";
			} catch (e) {
				W(r) && o === F && (g.value = Ke(e));
			} finally {
				W(r) && o === F && (ne = !1, ie = !1, z = null, b.value = !1);
			}
		})(), z;
	}
	async function fe(t) {
		if (i.value && a.value) try {
			let n = await e.progress(i.value, a.value, U.signal);
			if (!W(t)) return;
			s.value = n.progress, m.value = "";
		} catch (e) {
			W(t) && (m.value = Ke(e));
		}
	}
	function J() {
		return pe(!1);
	}
	function pe(e) {
		if (!ue() || !i.value) return Promise.resolve();
		if (e && o.value || (_.value = !0), ae) return ae;
		let t = N, n = ++L;
		return ae = me(t, n, e).finally(() => {
			W(t) && n === L && (ae = null, _.value = !1, G());
		}), ae;
	}
	async function me(n, r, s) {
		if (i.value) {
			ce();
			try {
				let c = await e.detail(i.value, U.signal);
				if (!W(n) || r !== L) return;
				o.value = c.task;
				let l = c.task.runs || [];
				if (a.value && !l.some((e) => je(e.id, a.value))) {
					de(), p.value = `所选运行 #${a.value} 不存在或已不可用，请选择其他运行。`;
					return;
				}
				let d = a.value || c.task.last_run_id || l.at(-1)?.id || null, f = l.some((e) => je(e.id, d)) ? d : l.at(-1)?.id || null;
				if (f !== a.value && (de(), a.value = f), p.value = "", a.value) {
					let e = s && je(B, a.value), t = s && je(V, a.value);
					await Promise.allSettled([
						fe(n),
						K("incremental", e),
						...u.value === "logs" ? [q("incremental", t)] : []
					]);
				}
				if (!W(n)) return;
				!oe(c.task) && !se && (se = !0, t());
			} catch (e) {
				W(n) && (p.value = Ke(e));
			}
		}
	}
	function he(e, t, r) {
		return le(), n.value = !0, i.value = Ae(e), a.value = Me(t), o.value = null, p.value = "", u.value = "events", d.value = r || null, se = !1, de(), J();
	}
	function ge() {
		n.value = !1, le();
	}
	function _e(e) {
		if (e = Ae(e), !je(e, a.value)) return le(), a.value = e, d.value = null, de(), J();
	}
	function Y(e) {
		if (u.value = e, e === "logs") return q();
	}
	function ve(e) {
		r.value !== e && (r.value = e, e ? n.value && pe(!0) : le());
	}
	return f(ge), {
		opened: n,
		taskId: i,
		runId: a,
		task: o,
		runs: ee,
		selectedRun: M,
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
		logsMode: w,
		eventsEarlier: T,
		eventsMore: E,
		logsEarlier: D,
		logsMore: k,
		logsAvailable: j,
		open: he,
		close: ge,
		selectRun: _e,
		selectTab: Y,
		setVisible: ve,
		refresh: J,
		loadEvents: K,
		loadLogs: q
	};
}
// src/features/tasks/detail/TaskFailure.vue?vue&type=script&setup=true&lang.ts
var Je = {
	key: 1,
	class: "tc-progress-failure tc-task-failure"
}, Ye = { key: 0 }, Xe = { key: 1 }, Ze = {
	key: 2,
	class: "tc-failure-secondary"
}, Qe = { key: 3 }, $e = { key: 0 }, et = { key: 1 }, tt = { key: 2 }, nt = /* @__PURE__ */ t({
	__name: "TaskFailure",
	props: {
		failure: {},
		execution: {},
		status: {},
		suppressInferredFailure: { type: Boolean }
	},
	emits: ["child"],
	setup(e, { emit: t }) {
		let r = e, i = t, a = O(() => r.failure && X(r.failure) ? r.failure : null), s = O(() => r.suppressInferredFailure && a.value ? null : r.failure), c = (e) => Z(e).replace(/\s+/g, " ").trim(), l = O(() => {
			let e = a.value, t = r.execution;
			if (!r.suppressInferredFailure || !e || !t) return !1;
			let n = c(e.message), i = c(t.error_message), o = c(e.error_info?.display_code || e.error_info?.code), s = c(t.error_info?.display_code || t.error_info?.code);
			if (!(/^SYS-DIAG-/i.test(s) || /_diagnostics_missing$/.test(s)) || !o || o !== s) return !1;
			let l = c(e.error_info?.cause_summary || e.error_info?.summary), u = c(t.error_info?.cause_summary || t.error_info?.summary);
			return l && u && l !== u ? !1 : !i || !!n && i === n;
		}), u = O(() => l.value ? null : r.execution), d = O(() => !!(u.value?.error_message || u.value?.error_info)), f = O(() => (s.value?.country_failures || []).filter((e) => Z(e.country).trim())), m = O(() => {
			let e = s.value;
			return e ? f.value.length && !e.error_info?.auto_refresh_at_failed ? `${f.value.length} 个国家查询失败，展开查看具体原因` : J(e) : "";
		}), h = [
			"unknown",
			"complete",
			"result",
			"event",
			"queued"
		], _ = O(() => {
			let e = s.value;
			if (!e) return "";
			let t = e.stage?.replace(/_result$/, ""), n = e.error_info?.stage?.replace(/_result$/, ""), r = e.error_info?.auto_refresh_at_failed === !0, i = n === "preflight" && !!e.step_id && e.step_id !== "preflight";
			if (!r && !i && n && !h.includes(n) && n !== t) return U("stage", n);
			let a = e.label ? U("stage", e.label) || e.label : e.step_id ? U("stage", e.step_id) : "阶段记录缺失", o = r ? t && !h.includes(t) && t !== "refresh_token" ? t : n : t, c = o && !h.includes(o) && !(r && [
				"refresh_token",
				"plan_check",
				"plan_request",
				"extract_link",
				"extraction"
			].includes(o)) ? U("stage", o) : "";
			return c && c !== a ? `${a} · ${c}` : a;
		}), v = O(() => d.value ? Y(u.value?.error_info, u.value?.error_message) : ""), y = O(() => {
			if (!s.value || !d.value) return !1;
			let e = s.value, t = e.error_info, n = u.value?.error_info, i = c(e.message), a = c(u.value?.error_message);
			if (i && a && i !== a) return !1;
			if (t?.cause_summary && n?.cause_summary) return c(t.cause_summary) === c(n.cause_summary);
			if (i && a) return i === a;
			let o = c(t?.cause_summary || t?.summary || e.message);
			return !!o && o === c(n?.cause_summary || n?.summary || r.execution?.error_message);
		}), C = O(() => ({
			...s.value ? { failure: s.value } : {},
			...d.value ? { execution: {
				error_message: u.value?.error_message,
				error_info: u.value?.error_info
			} } : {}
		}));
		return (t, r) => e.execution?.diagnostic_state === "ready" || e.execution?.diagnostic_state === "stale" ? (n(), x(Te, {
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
		])) : s.value || d.value ? (n(), P("details", Je, [
			S("summary", null, [
				s.value ? (n(), P("strong", Ye, b(M(X)(s.value) ? "历史失败位置" : "失败位置") + "：" + b(_.value), 1)) : (n(), P("strong", Xe, "执行失败")),
				S("span", null, b(m.value || v.value), 1),
				s.value && d.value && !y.value ? (n(), P("span", Ze, "执行错误：" + b(v.value), 1)) : p("", !0),
				u.value?.error_info?.display_code ? (n(), P("small", Qe, b(u.value.error_info.display_code), 1)) : p("", !0)
			]),
			f.value.length ? (n(), P("ul", $e, [(n(!0), P(g, null, o(f.value, (e, t) => (n(), P("li", { key: t }, b(e.country) + "：" + b(e.summary || "诊断记录不完整"), 1))), 128))])) : p("", !0),
			s.value?.event_id ? (n(), P("p", et, "关联事件 " + b(s.value.event_id), 1)) : p("", !0),
			s.value?.reconcile_required || ["request_unknown", "attention_required"].includes(M(Z)(e.status)) ? (n(), P("p", tt, "原请求证据已保留")) : p("", !0),
			S("pre", null, b(JSON.stringify(C.value, null, 2)), 1)
		])) : p("", !0);
	}
}), rt = {
	class: "tc-team-child-tasks",
	"aria-label": "Team 子任务执行列表"
}, it = { class: "tc-team-child-tasks__heading" }, at = {
	key: 0,
	class: "tc-detail-muted"
}, ot = {
	key: 1,
	class: "tc-detail-muted"
}, st = {
	key: 2,
	class: "tc-detail-muted"
}, ct = {
	key: 3,
	class: "tc-team-child-task-list"
}, lt = { class: "tc-team-child-task__main" }, ut = { class: "tc-team-child-task__id" }, dt = { class: "tc-team-child-task__facts" }, ft = { key: 0 }, pt = [
	"disabled",
	"title",
	"aria-label",
	"onClick"
], mt = {
	key: 0,
	class: "tc-team-child-task__unavailable"
}, ht = /* @__PURE__ */ t({
	__name: "TeamChildTasks",
	props: {
		children: {},
		parentStatus: {}
	},
	emits: ["child"],
	setup(e, { emit: t }) {
		let r = e, i = t, a = O(() => r.children.map((e) => {
			let t = null;
			try {
				e.task_id != null && e.task_id !== "" && (t = Ae(e.task_id));
			} catch {}
			let n = null;
			try {
				n = Me(e.run_id);
			} catch {}
			return {
				...e,
				task_id: t,
				run_id: n
			};
		})), s = O(() => Z(r.parentStatus).toLowerCase()), c = O(() => [
			"success",
			"partial_success",
			"failed",
			"stopped",
			"cancelled",
			"interrupted",
			"deactivated",
			"unsupported"
		].includes(s.value)), l = O(() => {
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
		}), u = O(() => [
			"waiting",
			"queued",
			"pending",
			"running"
		].includes(s.value) && a.value.some((e) => [
			"waiting",
			"queued",
			"pending"
		].includes(Z(e.status).toLowerCase())) ? l.value : s.value === "running" || s.value === "queued" || s.value === "pending" ? "执行中" : de(s.value)), d = O(() => de(s.value));
		function f(e) {
			return Z(e.label).trim() || (e.task_type === "team_invite" ? "发送邀请" : e.task_type === "team_accept" ? "成员认证、接受邀请与保存" : U("task_type", e.task_type));
		}
		function m(e) {
			let t = Z(e.current_stage_label).trim();
			if (t) return t;
			let n = Z(e.current_stage).trim();
			return n ? U("stage", n) : "—";
		}
		function h(e) {
			if (e.duration_ms != null && Number.isFinite(Number(e.duration_ms))) return _e(e.duration_ms);
			let t = Date.parse(Z(e.started_at)), n = Date.parse(Z(e.completed_at));
			return Number.isFinite(t) && Number.isFinite(n) && n >= t ? _e(n - t) : "—";
		}
		function _(e) {
			let t = he(e.error_info), n = Object.keys(t).length ? Ne(t) : "", r = Z(e.error_message).trim();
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
		return (e, t) => (n(), P("div", rt, [S("div", it, [S("strong", null, b(u.value), 1), S("small", null, "整体状态：" + b(d.value), 1)]), !a.value.length && !c.value ? (n(), P("p", at, "等待子任务创建")) : !a.value.length && s.value === "success" ? (n(), P("p", ot, "本次无独立子任务")) : a.value.length ? (n(), P("ul", ct, [(n(!0), P(g, null, o(a.value, (e, r) => (n(), P("li", {
			key: `${String(e.task_type || "child")}:${String(e.task_id ?? "missing-task")}:${String(e.run_id ?? "missing-run")}:${r}`,
			class: D(["tc-team-child-task", `tc-team-child-task--${v(e) ? M(H)(e.status) : "neutral"}`])
		}, [
			S("div", lt, [S("strong", null, b(f(e)), 1), S("span", ut, [F(b(e.task_id == null ? "任务编号缺失" : `任务 #${e.task_id}`), 1), e.run_id == null ? (n(), P(g, { key: 1 }, [F(" · 运行编号缺失")], 64)) : (n(), P(g, { key: 0 }, [F(" · 运行 #" + b(e.run_id), 1)], 64))])]),
			S("span", { class: D(["tc-team-child-task__status", `tc-team-child-task__status--${v(e) ? M(H)(e.status) : "neutral"}`]) }, b(y(e)), 3),
			S("dl", dt, [
				S("div", null, [t[0] ||= S("dt", null, "当前阶段", -1), S("dd", null, b(m(e)), 1)]),
				S("div", null, [t[1] ||= S("dt", null, "耗时", -1), S("dd", null, b(h(e)), 1)]),
				_(e) ? (n(), P("div", ft, [t[2] ||= S("dt", null, "失败原因", -1), S("dd", null, b(_(e)), 1)])) : p("", !0)
			]),
			S("button", {
				type: "button",
				disabled: !v(e),
				title: v(e) ? "查看详情" : "子任务记录不可用",
				"aria-label": v(e) ? `查看${f(e)}详情` : "子任务记录不可用",
				onClick: (t) => x(e)
			}, "查看详情", 8, pt),
			v(e) ? p("", !0) : (n(), P("small", mt, "子任务记录不可用"))
		], 2))), 128))])) : (n(), P("p", st, "本次未创建独立子任务"))]));
	}
}), gt = {
	key: 0,
	class: "tc-progress",
	"aria-label": "执行进度"
}, _t = { class: "tc-progress-heading" }, vt = ["data-step-count"], yt = [
	"aria-pressed",
	"title",
	"onClick"
], bt = { class: "tc-step-meta" }, xt = { key: 0 }, St = {
	key: 0,
	class: "tc-step-deps"
}, Ct = ["aria-label", "onClick"], wt = {
	key: 1,
	class: "tc-detail-muted"
}, Tt = {
	key: 2,
	class: "tc-flow-relations"
}, Et = { class: "tc-flow-relations__count" }, Dt = { class: "tc-flow-relations__panel" }, Ot = { class: "tc-flow-relations__hint" }, kt = { class: "tc-flow-relations__grid" }, At = { class: "tc-flow-relation__head" }, jt = { class: "tc-flow-relation__status" }, Mt = {
	key: 2,
	class: "tc-child-tasks"
}, Nt = ["onClick"], Pt = { id: "tc-step-title" }, Ft = { class: "tc-step-dialog-body" }, It = /* @__PURE__ */ t({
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
		let a = t, s = r, c = O(() => a.taskType === "team_join" || ["team_member_roles", "team_member_leave"].includes(a.taskType || "") && a.progress?.outcome?.is_coordinator === !0), u = O(() => a.progress?.main_steps || []), d = O(() => we(a.progress?.main_steps)), f = O(() => {
			let e = d.value.length;
			return e <= 1 ? 1 : e === 2 ? 2 : e === 3 ? 3 : e === 4 ? 4 : e === 5 ? 5 : e === 6 ? 3 : e <= 8 ? 4 : 5;
		}), m = v(null), h = O(() => u.value.find((e) => q(e) === m.value)), y = v(), C = null, T = O(() => Ee(a.progress?.outcome?.child_tasks).flatMap((e) => {
			try {
				return [{
					...e,
					task_id: Ae(e.task_id),
					run_id: Me(e.run_id),
					task_type: e.task_type,
					status: e.status
				}];
			} catch {
				return [];
			}
		})), k = O(() => a.progress?.outcome?.child_tasks || []), A = O(() => k.value.some((e) => e.available === !0 && e.task_id != null && e.run_id != null)), j = O(() => {
			let e = he(a.progress?.debug_pause);
			if (e.state === "paused") return `调试暂停 · 等待结束调试${e.paused_at ? ` · ${Pe(Z(e.paused_at))}` : ""}`;
			let t = a.progress?.current;
			if (!t) return "执行阶段";
			let n = t, r = u.value.find((e) => q(e) === Z(n.step_id)), i = r ? De(r) : "", o = Z(n.label || n.step_id), s = Z(n.state).toLowerCase();
			if (s === "success" || s === "skipped") {
				let e = Z(n.next_label);
				return e ? `当前：已完成${o} · 正在进入${e}` : `当前：已完成${o} · 正在进入下一阶段`;
			}
			let c = Z(n.child_label);
			if (i && c && i !== c) return `当前：${i} · ${c}`;
			let l = c && c !== o ? ` · ${c}` : "";
			return `当前：${o || "执行中"}${l}`;
		}), ee = O(() => a.progress?.source === "legacy_derived" ? "历史记录还原" : a.progress?.source === "insufficient_evidence" ? "无细分阶段记录" : "按实际执行顺序与依赖排列");
		function N(e) {
			return [
				De(e),
				xe(e),
				...K(e),
				e.reason || e.message,
				"点击筛选事件和日志"
			].filter(Boolean).join(" · ");
		}
		function I(e) {
			return q(e) === a.filter || !!(a.filter && e.raw_stages?.includes(a.filter));
		}
		async function L(t) {
			C = document.activeElement instanceof HTMLElement ? document.activeElement : null, m.value = q(t), await e(), y.value?.open || y.value?.showModal();
		}
		function te() {
			y.value?.close(), m.value = null, C?.isConnected && C.focus({ preventScroll: !0 }), C = null;
		}
		function ne(e) {
			let t = y.value?.querySelector(".tc-step-dialog-body");
			!t || e.ctrlKey || e.shiftKey || !e.deltaY || t.contains(e.target) || t.scrollHeight <= t.clientHeight || (e.preventDefault(), t.scrollTop += e.deltaY * (e.deltaMode === 1 ? 16 : e.deltaMode === 2 ? t.clientHeight : 1));
		}
		return i(() => [a.context, a.active], te), w(() => y.value?.close()), (e, r) => t.progress ? (n(), P("section", gt, [
			c.value ? (n(), x(ht, {
				key: 0,
				children: k.value,
				"parent-status": t.progress.outcome.status,
				onChild: r[0] ||= (e, t) => s("child", e, t)
			}, null, 8, ["children", "parent-status"])) : (n(), P(g, { key: 1 }, [
				S("div", _t, [S("strong", null, b(j.value), 1), S("small", null, b(ee.value), 1)]),
				d.value.length ? (n(), P("ul", {
					key: 0,
					class: "tc-progress-track",
					"data-step-count": d.value.length,
					style: _({ "--tc-step-cols": String(f.value) }),
					"aria-label": "执行阶段，排列不代表固定顺序"
				}, [(n(!0), P(g, null, o(d.value, (e) => (n(), P("li", {
					key: M(q)(e),
					class: D([
						"tc-step",
						`tc-step--${M(W)(e)}`,
						{ "tc-step--selected": I(e) }
					])
				}, [S("button", {
					type: "button",
					class: "tc-step-select",
					"aria-pressed": I(e),
					title: N(e),
					onClick: (t) => s("filter", I(e) ? null : M(q)(e))
				}, [
					r[4] ||= S("span", {
						class: "tc-step-dot",
						"aria-hidden": "true"
					}, null, -1),
					S("strong", null, b(M(De)(e)), 1),
					S("span", bt, [
						F(b(M(xe)(e)), 1),
						M(Oe)(e) == null ? p("", !0) : (n(), P("small", xt, " · " + b(M(_e)(M(Oe)(e))), 1)),
						(n(!0), P(g, null, o(M(K)(e), (e) => (n(), P("small", { key: e }, " · " + b(e), 1))), 128))
					]),
					M(ge)(e, u.value).length ? (n(), P("span", St, [(n(!0), P(g, null, o(M(ge)(e, u.value), (e) => (n(), P("em", {
						key: e,
						class: "tc-step-dep-chip"
					}, b(e), 1))), 128))])) : p("", !0)
				], 8, yt), S("button", {
					type: "button",
					class: "tc-step-inspect",
					"aria-label": `查看${M(De)(e)}的时间、阶段事件与子步骤`,
					title: "查看阶段关系与证据",
					"aria-haspopup": "dialog",
					onClick: (t) => L(e)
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
				})], -1)]], 8, Ct)], 2))), 128))], 12, vt)) : (n(), P("p", wt, "此运行没有完整步骤快照，可继续查看事件、日志和诊断资源。")),
				u.value.length ? (n(), P("details", Tt, [S("summary", null, [r[6] ||= S("span", { class: "tc-flow-relations__title" }, "依赖与完整阶段记录", -1), S("span", Et, b(u.value.length) + " 个阶段", 1)]), S("div", Dt, [S("p", Ot, b(t.progress.structure?.parallelism === "explicit" ? "并行分组来自执行记录；依赖关系单独显示。" : "已记录的阶段按首次出现时间排列；未记录的并行关系不作推断。"), 1), S("div", kt, [(n(!0), P(g, null, o(u.value, (e) => (n(), P("div", {
					key: M(q)(e),
					class: "tc-flow-relation"
				}, [S("div", At, [S("strong", null, b(M(De)(e)), 1), S("span", jt, b(M(xe)(e)), 1)]), l(Ce, {
					step: e,
					siblings: u.value
				}, null, 8, ["step", "siblings"])]))), 128))])])])) : p("", !0)
			], 64)),
			l(nt, {
				failure: t.progress.failure,
				execution: {
					...t.execution,
					diagnostic: t.progress.diagnostic,
					diagnostic_state: t.progress.diagnostic_state,
					diagnostic_revision: t.progress.diagnostic_revision
				},
				status: t.progress.outcome.status,
				"suppress-inferred-failure": c.value && A.value,
				onChild: r[1] ||= (e, t) => s("child", e, t)
			}, null, 8, [
				"failure",
				"execution",
				"status",
				"suppress-inferred-failure"
			]),
			!c.value && T.value.length ? (n(), P("div", Mt, [r[7] ||= S("strong", null, "独立子任务", -1), (n(!0), P(g, null, o(T.value, (e) => (n(), P("button", {
				key: e.task_id,
				type: "button",
				onClick: (t) => s("child", e.task_id, e.run_id)
			}, b(M(U)("task_type", M(Z)(e.task_type))) + " #" + b(e.task_id) + " · " + b(M(de)(e.status)), 9, Nt))), 128))])) : p("", !0),
			S("dialog", {
				ref_key: "inspector",
				ref: y,
				class: "tc-step-dialog",
				"aria-labelledby": "tc-step-title",
				onCancel: E(te, ["prevent"]),
				onClose: r[2] ||= (e) => m.value = null,
				onWheel: E(ne, ["stop"]),
				onClick: r[3] ||= (e) => {
					e.target === y.value && te();
				}
			}, [S("header", null, [S("h3", Pt, b(h.value ? M(De)(h.value) : "步骤详情"), 1), S("button", {
				type: "button",
				autofocus: "",
				onClick: te
			}, "关闭")]), S("div", Ft, [h.value ? (n(), x(be, {
				key: 0,
				step: h.value,
				siblings: u.value
			}, null, 8, ["step", "siblings"])) : p("", !0)])], 544)
		])) : p("", !0);
	}
}), Lt = { class: "tc-detail-header" }, Rt = { id: "tc-detail-title" }, zt = { key: 0 }, Bt = ["title"], Vt = {
	key: 1,
	class: "tc-detail-run"
}, Ht = ["value", "disabled"], Ut = ["value"], Wt = {
	key: 1,
	value: ""
}, Gt = ["value"], Kt = { class: "tc-detail-header-actions" }, qt = ["disabled"], Jt = {
	key: 0,
	class: "tc-detail-error",
	role: "alert"
}, Yt = { key: 0 }, Xt = ["disabled"], Zt = {
	key: 1,
	class: "tc-detail-empty",
	role: "status"
}, Qt = {
	key: 0,
	class: "tc-detail-notice"
}, $t = {
	key: 1,
	class: "tc-detail-notice"
}, en = {
	key: 3,
	class: "tc-detail-error",
	role: "status"
}, tn = { class: "tc-detail-view-toolbar" }, nn = [
	"id",
	"data-detail-tab",
	"aria-selected",
	"aria-controls",
	"tabindex",
	"onClick"
], rn = {
	key: 0,
	class: "tc-detail-read-toolbar"
}, an = ["aria-pressed", "disabled"], on = ["aria-pressed", "disabled"], sn = {
	id: "tc-detail-panel-events",
	role: "tabpanel",
	"aria-labelledby": "tc-detail-tab-events",
	tabindex: "0"
}, cn = {
	key: 0,
	class: "tc-detail-error",
	role: "alert"
}, ln = ["disabled"], un = {
	key: 1,
	class: "tc-detail-notice"
}, dn = {
	key: 2,
	class: "tc-detail-empty",
	role: "status"
}, fn = { class: "tc-event-meta" }, pn = ["data-level"], mn = { class: "tc-event-stage" }, hn = {
	key: 0,
	class: "tc-event-step"
}, gn = ["data-state"], _n = { class: "tc-event-id" }, vn = {
	key: 0,
	class: "tc-technical"
}, yn = ["disabled"], bn = {
	id: "tc-detail-panel-logs",
	role: "tabpanel",
	"aria-labelledby": "tc-detail-tab-logs",
	tabindex: "0"
}, xn = {
	key: 0,
	class: "tc-detail-error",
	role: "alert"
}, Sn = ["disabled"], Cn = {
	key: 1,
	class: "tc-detail-notice"
}, wn = {
	key: 2,
	class: "tc-detail-empty",
	role: "status"
}, Tn = ["data-level"], En = { class: "tc-event-meta" }, Dn = ["data-level"], On = { class: "tc-log-stage" }, kn = {
	key: 0,
	class: "tc-technical"
}, An = ["disabled"], jn = {
	id: "tc-detail-panel-artifacts",
	role: "tabpanel",
	"aria-labelledby": "tc-detail-tab-artifacts",
	tabindex: "0"
}, Mn = {
	key: 0,
	class: "tc-artifact"
}, Nn = { key: 0 }, Pn = { class: "tc-artifact-links" }, Fn = ["href"], In = ["href"], Ln = ["href"], Rn = {
	key: 1,
	class: "tc-detail-empty"
}, zn = {
	key: 2,
	class: "tc-technical"
}, Bn = { class: "tc-detail-footer" }, Vn = {
	key: 1,
	role: "status"
}, Hn = /* @__PURE__ */ t({
	__name: "TaskDetail",
	emits: ["close", "refresh"],
	setup(t, { expose: r, emit: c }) {
		let u = c, d = qe(void 0, () => u("refresh")), { opened: f, taskId: m, runId: h, task: _, runs: C, selectedRun: T, progress: k, events: A, logs: j, tab: N, stepFilter: I, error: L, progressError: te, eventsError: ne, logsError: re, loading: R, eventsLoading: z, logsLoading: B, eventsMode: V, logsMode: ae, eventsEarlier: oe, eventsMore: se, logsEarlier: ce, logsMore: le, logsAvailable: W } = d, G = v(), K = v(), J = v(0), ge = Intl.DateTimeFormat().resolvedOptions().timeZone, Y = [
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
		], ye = O(() => k.value?.main_steps || []), be = O(() => ye.value.find((e) => q(e) === I.value || !!(I.value && e.raw_stages?.includes(I.value)))), xe = O(() => me(A.value.filter((e) => pe(e, I.value, ye.value)))), Ce = O(() => j.value.filter((e) => pe(e, I.value, ye.value, !0))), we = O(() => xe.value.map((e) => {
			let t = ve(e), n = Se(e.detail);
			return {
				event: e,
				state: t,
				timestamp: Pe(e.created_at),
				stageLabel: e.stage_label || U("stage", e.stage),
				association: Fe(e),
				stateLabel: t ? de(t) : "记录",
				detailJson: n ? JSON.stringify(n, null, 2) : null
			};
		})), Te = O(() => Ce.value.map((e) => {
			let t = Se(e.fields);
			return {
				item: e,
				timestamp: e.ts ? Pe(e.ts) : "时间缺失",
				detailJson: t ? JSON.stringify(t, null, 2) : null
			};
		})), X = O(() => h.value ? T.value : _.value), Ee = O(() => _.value?.email_snapshot || _.value?.email || (_.value?.account_id ? `账号 #${_.value.account_id}` : _.value?.target_id || "执行记录与诊断")), Oe = O(() => (_.value?.resources || []).filter((e) => !h.value || je(e.run_id, h.value))), ke = O(() => T.value?.debug_artifacts), Ae = O(() => he(T.value?.debug_pause || k.value?.debug_pause)), Me = null, Ne = !1;
		function Fe(e) {
			let t = he(e.detail), n = Z(e.main_step_id || t.main_step_id), r = Z(e.raw_stage || t.raw_stage || e.stage), i = ye.value.filter((e) => n ? q(e) === n : e.raw_stages?.includes(r));
			if (i.length !== 1) {
				let t = Z(e.event_id || e.id);
				if (t) {
					let e = ye.value.filter((e) => ie(e.event_ids).includes(t));
					e.length === 1 && (i = e);
				}
			}
			if (i.length !== 1 && (r === "nested_live_check" || (r === "remote_request" || r === "reconcile") && Z(t.action) === "token_refresh")) {
				let e = ye.value.find((e) => q(e) === "refresh_token") || ye.value.find((e) => q(e) === "access_token") || ye.value.find((e) => q(e) === "authenticate");
				if (e) return De(e);
			}
			return i.length !== 1 && (r === "queued" || Z(e.event_type).startsWith("run.")) ? "运行状态" : i.length === 1 ? De(i[0]) : "未关联步骤";
		}
		function Ie() {
			f.value && (d.close(), Me?.isConnected && Me.focus({ preventScroll: !0 }), Me = null, u("close"));
		}
		function Le() {
			G.value?.close(), Ie();
		}
		async function Re(t, n, r) {
			f.value || (Me = document.activeElement instanceof HTMLElement ? document.activeElement : null), J.value = 0, d.setVisible(!document.hidden);
			let i = d.open(t, n, r);
			return await e(), !G.value?.open && f.value && G.value?.showModal(), i;
		}
		function ze(e) {
			d.setVisible(e);
		}
		function Be() {
			ze(!document.hidden);
		}
		function Ve(e) {
			J.value = 0, d.selectRun(e.target.value);
		}
		async function He(t) {
			J.value = 0, await d.selectTab(t), await e(), K.value && (K.value.scrollTop = 0);
		}
		function Ue(e) {
			if (![
				"ArrowLeft",
				"ArrowRight",
				"Home",
				"End"
			].includes(e.key)) return;
			let t = Y.findIndex((e) => e.id === N.value), n = e.key === "Home" ? 0 : e.key === "End" ? Y.length - 1 : (t + (e.key === "ArrowRight" ? 1 : -1) + Y.length) % Y.length;
			e.preventDefault(), He(Y[n].id), e.currentTarget.querySelector(`[data-detail-tab="${Y[n].id}"]`)?.focus();
		}
		async function We(t) {
			Ne = !0, N.value === "events" ? await d.loadEvents(t) : await d.loadLogs(t), await e(), K.value && t !== "next" && (K.value.scrollTop = t === "tail" ? K.value.scrollHeight : 0), J.value = 0, Ne = !1;
		}
		function Ge() {
			K.value && (K.value.scrollTop = K.value.scrollHeight), J.value = 0;
		}
		function Ke(e) {
			let t = K.value;
			G.value && G.value.scrollHeight > G.value.clientHeight + 1 || e.defaultPrevented || e.target instanceof Element && e.target.closest(".tc-step-dialog") || !t || e.ctrlKey || e.shiftKey || t.contains(e.target) || !e.deltaY || t.scrollHeight <= t.clientHeight || (e.preventDefault(), t.scrollTop += e.deltaY * (e.deltaMode === 1 ? 16 : e.deltaMode === 2 ? t.clientHeight : 1));
		}
		return i([A, j], async ([t, n], [r, i]) => {
			if (Ne) return;
			let a = K.value, o = !a || a.scrollTop + a.clientHeight >= a.scrollHeight - 40, s = N.value === "events" ? t.length - r.length : N.value === "logs" ? n.length - i.length : 0;
			s <= 0 || (await e(), o ? Ge() : J.value += s);
		}), i(I, () => {
			J.value = 0, K.value && (K.value.scrollTop = 0);
		}), s(() => {
			Be(), document.addEventListener("visibilitychange", Be);
		}), w(() => {
			document.removeEventListener("visibilitychange", Be), G.value?.close();
		}), r({
			open: Re,
			close: Le,
			setVisible: ze
		}), (e, t) => (n(), x(y, { to: "body" }, [S("dialog", {
			ref_key: "dialog",
			ref: G,
			class: "tc-detail-dialog",
			"aria-labelledby": "tc-detail-title",
			onCancel: E(Le, ["prevent"]),
			onClose: Ie,
			onWheel: Ke
		}, [
			S("header", Lt, [
				S("h2", Rt, [F("任务 #" + b(M(m)) + " ", 1), M(_) ? (n(), P("span", zt, b(M(U)("task_type", M(_).task_type)), 1)) : p("", !0)]),
				S("span", {
					class: "tc-detail-target",
					title: String(Ee.value),
					tabindex: "0"
				}, b(Ee.value), 9, Bt),
				X.value ? (n(), P("div", {
					key: 0,
					class: D(["tc-detail-status", `tc-detail-status--${M(H)(X.value.status)}`])
				}, [S("strong", null, b(M(U)("status", X.value.status)), 1), S("span", null, "耗时 " + b(M(_e)(X.value.duration_ms)), 1)], 2)) : p("", !0),
				M(_) ? (n(), P("label", Vt, [t[10] ||= S("span", null, "运行", -1), S("select", {
					value: M(h) || "",
					"aria-label": "选择执行实例",
					disabled: M(C).length < 2 && (!M(h) || !!M(T)),
					onChange: Ve
				}, [M(h) && !M(T) ? (n(), P("option", {
					key: 0,
					value: M(h),
					disabled: ""
				}, "运行 #" + b(M(h)) + " 不可用", 9, Ut)) : M(C).length ? p("", !0) : (n(), P("option", Wt, "暂无运行")), (n(!0), P(g, null, o(M(C), (e) => (n(), P("option", {
					key: e.id,
					value: e.id
				}, "第 " + b(e.run_no || "—") + " 次 · " + b(M(U)("status", e.status)), 9, Gt))), 128))], 40, Ht)])) : p("", !0),
				S("div", Kt, [S("button", {
					type: "button",
					class: "ui-refresh-button",
					disabled: M(R),
					onClick: t[0] ||= (...e) => M(d).refresh && M(d).refresh(...e)
				}, b(M(R) ? "刷新中…" : "刷新"), 9, qt), S("button", {
					type: "button",
					autofocus: "",
					"aria-label": "关闭任务详情",
					onClick: Le
				}, "关闭")])
			]),
			M(L) ? (n(), P("div", Jt, [
				F("读取任务失败：" + b(M(L)), 1),
				M(_) ? (n(), P("span", Yt, "。保留上次已读取的记录。")) : p("", !0),
				S("button", {
					type: "button",
					disabled: M(R),
					onClick: t[1] ||= (...e) => M(d).refresh && M(d).refresh(...e)
				}, "重试", 8, Xt)
			])) : p("", !0),
			M(R) && !M(_) ? (n(), P("div", Zt, "正在读取任务详情…")) : p("", !0),
			M(_) ? (n(), P(g, { key: 2 }, [
				X.value?.status === "queued" ? (n(), P("p", Qt, b(M(ue)(X.value)), 1)) : p("", !0),
				Ae.value.state === "paused" ? (n(), P("p", $t, [t[11] ||= F("调试暂停，等待结束调试。", -1), Ae.value.hold_until ? (n(), P(g, { key: 0 }, [F("保留至 " + b(M(Pe)(Ae.value.hold_until)) + "。", 1)], 64)) : p("", !0)])) : p("", !0),
				M(k) ? p("", !0) : (n(), x(nt, {
					key: 2,
					execution: X.value,
					status: X.value?.status,
					onChild: Re
				}, null, 8, ["execution", "status"])),
				l(It, {
					progress: M(k),
					"task-type": M(_)?.task_type,
					execution: X.value,
					filter: M(I),
					active: M(f),
					context: `${M(m)}:${M(h)}`,
					onFilter: t[2] ||= (e) => I.value = e,
					onChild: Re
				}, null, 8, [
					"progress",
					"task-type",
					"execution",
					"filter",
					"active",
					"context"
				]),
				M(te) ? (n(), P("p", en, [F("进度读取失败：" + b(M(te)), 1), M(k) ? (n(), P(g, { key: 0 }, [F("；保留上次快照")], 64)) : p("", !0)])) : p("", !0),
				S("div", tn, [
					S("div", {
						class: "tc-detail-tabs",
						role: "tablist",
						"aria-label": "任务详情视图",
						onKeydown: Ue
					}, [(n(), P(g, null, o(Y, (e) => S("button", {
						id: `tc-detail-tab-${e.id}`,
						key: e.id,
						type: "button",
						role: "tab",
						"data-detail-tab": e.id,
						"aria-selected": M(N) === e.id,
						"aria-controls": `tc-detail-panel-${e.id}`,
						tabindex: M(N) === e.id ? 0 : -1,
						onClick: (t) => He(e.id)
					}, b(e.label), 9, nn)), 64))], 32),
					S("div", { class: D(["tc-detail-filter", { "is-active": !!M(I) }]) }, [S("span", null, [t[12] ||= F("当前查看：", -1), S("strong", null, b(be.value ? M(De)(be.value) : M(I) || "全流程"), 1)]), M(I) ? (n(), P("button", {
						key: 0,
						type: "button",
						onClick: t[3] ||= (e) => I.value = null
					}, "清除步骤筛选")) : p("", !0)], 2),
					M(N) === "artifacts" ? p("", !0) : (n(), P("div", rn, [S("button", {
						type: "button",
						"aria-pressed": (M(N) === "events" ? M(V) : M(ae)) === "start",
						disabled: M(z) || M(B) || !M(h),
						onClick: t[4] ||= (e) => We("start")
					}, "从头加载", 8, an), S("button", {
						type: "button",
						"aria-pressed": (M(N) === "events" ? M(V) : M(ae)) === "tail",
						disabled: M(z) || M(B) || !M(h),
						onClick: t[5] ||= (e) => We("tail")
					}, "最近记录", 8, on)]))
				]),
				S("div", {
					ref_key: "scroller",
					ref: K,
					class: "tc-detail-content"
				}, [
					a(S("section", sn, [
						M(ne) ? (n(), P("p", cn, [F("事件读取失败：" + b(M(ne)), 1), S("button", {
							type: "button",
							disabled: M(z),
							onClick: t[6] ||= (e) => M(d).loadEvents()
						}, "重试", 8, ln)])) : p("", !0),
						M(oe) ? (n(), P("p", un, "当前展示最近记录；更早历史可通过“从头加载”读取。")) : p("", !0),
						xe.value.length ? p("", !0) : (n(), P("div", dn, b(M(z) ? "正在读取事件…" : M(I) ? "当前步骤暂无关联事件" : "此运行暂无事件"), 1)),
						(n(!0), P(g, null, o(we.value, (e) => (n(), P("article", {
							key: e.event.id,
							class: D(["tc-event", {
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
							S("div", fn, [
								S("time", null, b(e.timestamp), 1),
								S("span", {
									class: "tc-event-level",
									"data-level": (e.event.level || "INFO").toUpperCase()
								}, b(e.event.level || "INFO"), 9, pn),
								S("strong", mn, b(e.stageLabel), 1),
								e.association ? (n(), P("span", hn, b(e.association), 1)) : p("", !0),
								S("span", {
									class: "tc-event-state",
									"data-state": e.state || "info"
								}, b(e.stateLabel), 9, gn),
								S("small", _n, "事件 " + b(e.event.event_id || e.event.id), 1)
							]),
							S("p", null, b(e.event.message || "—"), 1),
							e.detailJson ? (n(), P("details", vn, [t[13] ||= S("summary", null, "技术详情", -1), S("pre", null, b(e.detailJson), 1)])) : p("", !0)
						], 2))), 128)),
						M(se) ? (n(), P("button", {
							key: 3,
							class: "tc-load-more",
							type: "button",
							disabled: M(z),
							onClick: t[7] ||= (e) => We("next")
						}, b(M(z) ? "正在读取…" : "继续加载后续事件"), 9, yn)) : p("", !0)
					], 512), [[ee, M(N) === "events"]]),
					a(S("section", bn, [
						M(re) ? (n(), P("p", xn, [F("日志读取失败：" + b(M(re)), 1), S("button", {
							type: "button",
							disabled: M(B),
							onClick: t[8] ||= (e) => M(d).loadLogs()
						}, "重试", 8, Sn)])) : p("", !0),
						M(ce) ? (n(), P("p", Cn, "正在查看文件尾部；“从头加载”将按顺序分页读取。")) : p("", !0),
						Ce.value.length ? p("", !0) : (n(), P("div", wn, b(M(B) ? "正在读取运行日志…" : M(W) ? M(I) ? "当前步骤暂无关联运行日志" : "此运行暂无日志" : "当前 Run 暂无技术日志，历史任务可能只有事件时间线"), 1)),
						(n(!0), P(g, null, o(Te.value, (e, r) => (n(), P("article", {
							key: `${e.item.event_uuid || e.item.event_id || ""}:${e.item.ts}:${r}`,
							class: "tc-log-line",
							"data-level": (e.item.level || "INFO").toUpperCase()
						}, [
							S("div", En, [
								S("time", null, b(e.timestamp), 1),
								S("strong", {
									class: "tc-log-level",
									"data-level": (e.item.level || "INFO").toUpperCase()
								}, b(e.item.level || "INFO"), 9, Dn),
								S("span", On, b(e.item.stage_label || e.item.stage || "未关联步骤"), 1)
							]),
							S("p", null, b(e.item.message), 1),
							e.detailJson ? (n(), P("details", kn, [t[14] ||= S("summary", null, "技术详情", -1), S("pre", null, b(e.detailJson), 1)])) : p("", !0)
						], 8, Tn))), 128)),
						M(le) ? (n(), P("button", {
							key: 3,
							class: "tc-load-more",
							type: "button",
							disabled: M(B),
							onClick: t[9] ||= (e) => We("next")
						}, b(M(B) ? "正在读取…" : "继续加载后续日志"), 9, An)) : p("", !0)
					], 512), [[ee, M(N) === "logs"]]),
					a(S("section", jn, [
						ke.value?.available ? (n(), P("article", Mn, [
							t[15] ||= S("h3", null, "Roxy 刷新调试", -1),
							S("p", null, b(ke.value.state === "recording" ? "正在抓包" : "诊断已保存") + " · 请求 " + b(M(he)(ke.value.summary).request_count || 0) + " 条", 1),
							M(T)?.result_summary?.debug_browser_kept === !0 ? (n(), P("p", Nn, "失败窗口已保留，可在 Roxy 中查看。")) : p("", !0),
							S("div", Pn, [
								M(fe)(ke.value.har_url) ? (n(), P("a", {
									key: 0,
									href: M(fe)(ke.value.har_url),
									download: ""
								}, "下载 HAR", 8, Fn)) : p("", !0),
								M(fe)(ke.value.page_state_url) ? (n(), P("a", {
									key: 1,
									href: M(fe)(ke.value.page_state_url),
									download: ""
								}, "下载页面现场", 8, In)) : p("", !0),
								M(fe)(ke.value.screenshot_url) ? (n(), P("a", {
									key: 2,
									href: M(fe)(ke.value.screenshot_url),
									target: "_blank",
									rel: "noopener"
								}, "查看失败截图", 8, Ln)) : p("", !0)
							])
						])) : p("", !0),
						(n(!0), P(g, null, o(Oe.value, (e, t) => (n(), P("article", {
							key: M(Z)(e.id) || t,
							class: "tc-artifact"
						}, [
							S("h3", null, b(e.resource_type || "运行资源"), 1),
							S("p", null, b(e.provider || e.state || "—"), 1),
							S("small", null, b(M(Pe)(e.acquired_at || e.created_at)), 1)
						]))), 128)),
						!ke.value?.available && !Oe.value.length ? (n(), P("div", Rn, "当前 Run 没有诊断资源或产物")) : p("", !0),
						X.value?.result_summary ? (n(), P("details", zn, [t[16] ||= S("summary", null, "执行结果字段", -1), S("pre", null, b(JSON.stringify(X.value.result_summary, null, 2)), 1)])) : p("", !0)
					], 512), [[ee, M(N) === "artifacts"]])
				], 512),
				S("footer", Bn, [S("small", null, "时间按浏览器时区显示 · " + b(M(ge)), 1), J.value && M(N) !== "artifacts" ? (n(), P("button", {
					key: 0,
					type: "button",
					onClick: Ge
				}, "有 " + b(J.value) + " 条新记录，回到底部", 1)) : M(R) || M(z) || M(B) ? (n(), P("small", Vn, "正在同步记录…")) : p("", !0)])
			], 64)) : p("", !0)
		], 544)]));
	}
}), Un = [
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
		types: Object.keys(le)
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
function Wn(e, t) {
	let n = U("task_type", e);
	return n === e && t ? t : n;
}
function Gn(e, t = [], n = "") {
	let r = new Map(e.map((e) => [e.value, e])), i = /* @__PURE__ */ new Set([
		...Object.keys(ce.task_type),
		...Object.keys(le),
		...r.keys(),
		...t
	]);
	i.delete("");
	let a = n.trim().toLowerCase(), o = new Set(Un.flatMap((e) => e.types)), s = {
		key: "other",
		label: "其他类型",
		types: [...i].filter((e) => !o.has(e))
	};
	return [...Un, s].map(({ key: e, label: t, types: n }) => ({
		key: e,
		label: t,
		options: n.filter((e) => i.has(e)).map((e) => {
			let t = r.get(e);
			return {
				value: e,
				label: Wn(e, t?.label),
				count: t?.count
			};
		}).filter((e) => `${t} ${e.label} ${e.value}`.toLowerCase().includes(a))
	})).filter((e) => e.options.length);
}
// src/features/tasks/filterDefinitions.ts
var Kn = [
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
function qn(e, t) {
	return e.fields.some((e) => !!t[e]);
}
function Jn(e, t, n) {
	if (e.kind === "date-range") {
		let e = t.created_from, n = t.created_to;
		return e && n ? `创建日期 ${e} 至 ${n}` : e ? `创建日期自 ${e}` : n ? `创建日期截至 ${n}` : "";
	}
	let r = t[e.fields[0]];
	if (!r || e.kind !== "select") return r;
	let i = e.group || "", a = n[i] || [];
	return e.key === "type" ? Yn(r).map((e) => Wn(e, a.find((t) => t.value === e)?.label)).join("、") : a.find((e) => e.value === r)?.label || r.split(",").map((e) => {
		let t = e.trim();
		return a.find((e) => e.value === t)?.label || U(i, t);
	}).join("、");
}
function Yn(e) {
	return [...new Set(e.split(",").map((e) => e.trim()).filter(Boolean))];
}
function Xn(e, t) {
	let n = { ...t };
	for (let t of e.fields) n[t] = "";
	return n;
}
// src/features/tasks/TaskTypeFilter.vue?vue&type=script&setup=true&lang.ts
var Zn = {
	key: 0,
	class: "tc-type-categories",
	role: "group",
	"aria-label": "任务分类"
}, Qn = ["aria-pressed", "onClick"], $n = ["aria-label"], er = { class: "tc-type-results" }, tr = {
	key: 0,
	role: "status"
}, nr = ["aria-label"], rr = { class: "tc-type-heading" }, ir = ["onClick"], ar = { class: "tc-type-options" }, or = ["title"], sr = ["value"], cr = { class: "tc-filter-option-label" }, lr = {
	key: 0,
	class: "tc-filter-option-count"
}, ur = { class: "tc-filter-footer" }, dr = { role: "status" }, fr = ["disabled"], pr = /*#__PURE__*/ N(/* @__PURE__ */ t({
	__name: "TaskTypeFilter",
	props: {
		value: {},
		facets: {}
	},
	emits: ["apply"],
	setup(e, { emit: t }) {
		let r = e, s = t, c = O(() => Yn(r.value)), l = v([]), u = v(""), d = O(() => !u.value.trim()), f = O(() => Gn(r.facets, [...c.value, ...l.value], u.value)), m = v(""), h = O(() => f.value.find((e) => e.key === m.value) || f.value[0]), _ = O(() => d.value && h.value ? [h.value] : f.value);
		i(c, (e) => {
			l.value = [...e], m.value = Gn(r.facets, e).find((t) => t.options.some((t) => t.value === e[0]))?.key || "";
		}, { immediate: !0 });
		function y(e) {
			return e.filter((e) => l.value.includes(e.value)).length;
		}
		function x(e) {
			let t = e.map((e) => e.value);
			l.value = y(e) === e.length ? l.value.filter((e) => !t.includes(e)) : [.../* @__PURE__ */ new Set([...l.value, ...t])];
		}
		return (e, t) => (n(), P("form", {
			class: "tc-type-filter",
			onSubmit: t[3] ||= E((e) => s("apply", l.value.join(",")), ["prevent"])
		}, [
			a(S("input", {
				"onUpdate:modelValue": t[0] ||= (e) => u.value = e,
				"aria-label": "搜索任务类型",
				placeholder: "搜索类型名称或代码",
				type: "search",
				autocomplete: "off"
			}, null, 512), [[j, u.value]]),
			S("div", { class: D(["tc-type-body", { "is-searching": !d.value }]) }, [d.value ? (n(), P("div", Zn, [(n(!0), P(g, null, o(f.value, (e) => (n(), P("button", {
				key: e.key,
				type: "button",
				"aria-pressed": e.key === h.value?.key,
				onClick: (t) => m.value = e.key
			}, [F(b(e.label) + " ", 1), y(e.options) ? (n(), P("span", {
				key: 0,
				"aria-label": `已选 ${y(e.options)} 项`
			}, b(y(e.options)), 9, $n)) : p("", !0)], 8, Qn))), 128))])) : p("", !0), S("div", er, [_.value.length ? p("", !0) : (n(), P("p", tr, "没有匹配的任务类型")), (n(!0), P(g, null, o(_.value, (e) => (n(), P("section", {
				key: e.key,
				"aria-label": e.label
			}, [S("div", rr, [S("h3", null, b(e.label), 1), d.value ? (n(), P("button", {
				key: 0,
				class: "ui-link",
				type: "button",
				onClick: (t) => x(e.options)
			}, b(y(e.options) === e.options.length ? "取消全选本组" : "全选本组"), 9, ir)) : p("", !0)]), S("div", ar, [(n(!0), P(g, null, o(e.options, (e) => (n(), P("label", {
				key: e.value,
				class: "tc-filter-option",
				title: e.value
			}, [
				a(S("input", {
					"onUpdate:modelValue": t[1] ||= (e) => l.value = e,
					type: "checkbox",
					value: e.value
				}, null, 8, sr), [[C, l.value]]),
				S("span", cr, b(e.label), 1),
				e.count == null ? p("", !0) : (n(), P("span", lr, b(e.count), 1))
			], 8, or))), 128))])], 8, nr))), 128))])], 2),
			S("div", ur, [
				S("span", dr, b(l.value.length ? `已选 ${l.value.length} 种类型` : "全部类型"), 1),
				S("button", {
					type: "button",
					disabled: !l.value.length,
					onClick: t[2] ||= (e) => l.value = []
				}, "清空选择", 8, fr),
				t[4] ||= S("button", { type: "submit" }, "应用筛选", -1)
			])
		], 32));
	}
}), [["__scopeId", "data-v-760fb92d"]]), mr = {
	key: 0,
	class: "tc-filter-field"
}, hr = ["for"], gr = [
	"id",
	"value",
	"inputmode",
	"placeholder"
], _r = ["aria-label"], vr = ["aria-label"], yr = ["name", "checked"], br = { class: "tc-filter-option-label" }, xr = [
	"name",
	"value",
	"checked",
	"onChange",
	"onClick"
], Sr = { class: "tc-filter-option-label" }, Cr = {
	key: 0,
	class: "tc-filter-option-count"
}, wr = {
	key: 1,
	class: "tc-filter-hint"
}, Tr = {
	key: 2,
	class: "tc-filter-date-range"
}, Er = { class: "tc-filter-field" }, Dr = ["for"], Or = ["id", "value"], kr = { class: "tc-filter-field" }, Ar = ["for"], jr = ["id", "value"], Mr = { class: "tc-filter-footer" }, Nr = ["disabled"], Pr = /* @__PURE__ */ t({
	__name: "TaskFilterFields",
	props: {
		column: {},
		modelValue: {},
		facets: {}
	},
	emits: ["update:modelValue", "done"],
	setup(e, { emit: t }) {
		let r = e, s = t, c = u(), l = v(""), d = O(() => r.column.fields[0]), f = O(() => r.modelValue[d.value]);
		i(() => r.column.key, () => {
			l.value = "";
		});
		let m = {
			task_type: "全部类型",
			status: "全部状态",
			target_status: "全部目标状态",
			run_count: "全部次数",
			stage: "全部步骤"
		}, h = {
			stopping: "请求停止",
			cancelling: "请求取消"
		}, _ = O(() => {
			let e = r.column.group || "", t = r.facets[e] || [], n = new Map(t.map((e) => [e.value, e])), i = /* @__PURE__ */ new Set([
				...Object.keys(ce[e] || {}),
				...t.map((e) => e.value),
				...f.value ? [f.value] : []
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
			return [...i].filter((t) => !!t && (e !== "status" || a.includes(t) || t === f.value)).map((t) => ({
				value: t,
				text: e === "status" && h[t] || n.get(t)?.label || (t.includes(",") ? Jn(r.column, {
					...r.modelValue,
					[d.value]: t
				}, r.facets) : U(e, t)),
				count: n.get(t)?.count
			}));
		}), y = O(() => {
			let e = l.value.trim().toLowerCase();
			return e ? _.value.filter((t) => `${t.text} ${t.value}`.toLowerCase().includes(e)) : _.value;
		});
		function C(e, t) {
			s("update:modelValue", {
				...r.modelValue,
				[e]: t
			});
		}
		function w(e, t) {
			C(d.value, e), t.detail > 0 && s("done");
		}
		function T() {
			s("update:modelValue", Xn(r.column, r.modelValue)), s("done");
		}
		return (t, r) => e.column.key === "type" ? (n(), x(pr, {
			key: 0,
			value: e.modelValue.type,
			facets: e.facets.task_type || [],
			onApply: r[0] ||= (e) => {
				C("type", e), s("done");
			}
		}, null, 8, ["value", "facets"])) : (n(), P("form", {
			key: 1,
			class: "tc-filter-fields",
			onSubmit: r[7] ||= E((e) => s("done"), ["prevent"])
		}, [e.column.kind === "search" ? (n(), P("div", mr, [S("label", { for: `${M(c)}-search` }, b(e.column.key === "task_id" ? "任务 ID" : e.column.label), 9, hr), S("input", {
			id: `${M(c)}-search`,
			value: f.value,
			type: "search",
			inputmode: e.column.key === "task_id" ? "numeric" : void 0,
			placeholder: e.column.placeholder,
			onInput: r[1] ||= (e) => C(d.value, e.target.value)
		}, null, 40, gr)])) : e.column.kind === "select" ? (n(), P(g, { key: 1 }, [_.value.length > 8 ? a((n(), P("input", {
			key: 0,
			"onUpdate:modelValue": r[2] ||= (e) => l.value = e,
			type: "search",
			class: "list-filter-search",
			"aria-label": `搜索${e.column.label}选项`,
			placeholder: "筛选选项...",
			autocomplete: "off"
		}, null, 8, _r)), [[j, l.value]]) : p("", !0), S("div", {
			class: "tc-filter-options",
			role: "radiogroup",
			"aria-label": e.column.label
		}, [
			l.value.trim() ? p("", !0) : (n(), P("label", {
				key: 0,
				class: D(["tc-filter-option", { "is-selected": !f.value }])
			}, [S("input", {
				type: "radio",
				name: M(c),
				value: "",
				checked: !f.value,
				onChange: r[3] ||= (e) => C(d.value, ""),
				onClick: r[4] ||= (e) => w("", e)
			}, null, 40, yr), S("span", br, b(m[e.column.group || ""] || "全部"), 1)], 2)),
			(n(!0), P(g, null, o(y.value, (e) => (n(), P("label", {
				key: e.value,
				class: D(["tc-filter-option", { "is-selected": f.value === e.value }])
			}, [
				S("input", {
					type: "radio",
					name: M(c),
					value: e.value,
					checked: f.value === e.value,
					onChange: (t) => C(d.value, e.value),
					onClick: (t) => w(e.value, t)
				}, null, 40, xr),
				S("span", Sr, b(e.text), 1),
				e.count == null ? p("", !0) : (n(), P("span", Cr, b(e.count), 1))
			], 2))), 128)),
			y.value.length ? p("", !0) : (n(), P("p", wr, "没有匹配的选项"))
		], 8, vr)], 64)) : (n(), P("div", Tr, [
			r[8] ||= S("p", { class: "tc-filter-hint" }, "按创建日期筛选任务。", -1),
			S("div", Er, [S("label", { for: `${M(c)}-from` }, "创建日期起", 8, Dr), S("input", {
				id: `${M(c)}-from`,
				value: e.modelValue.created_from,
				type: "date",
				onInput: r[5] ||= (e) => C("created_from", e.target.value)
			}, null, 40, Or)]),
			S("div", kr, [S("label", { for: `${M(c)}-to` }, "创建日期止", 8, Ar), S("input", {
				id: `${M(c)}-to`,
				value: e.modelValue.created_to,
				type: "date",
				onInput: r[6] ||= (e) => C("created_to", e.target.value)
			}, null, 40, jr)])
		])), S("div", Mr, [S("button", {
			type: "button",
			class: "ui-link",
			disabled: !M(qn)(e.column, e.modelValue),
			onClick: T
		}, "清除此列", 8, Nr), r[9] ||= S("button", {
			type: "submit",
			class: "ui-button"
		}, "完成", -1)])], 32));
	}
}), Fr = { class: "tc-mobile-filters" }, Ir = { class: "tc-filter-column-picker" }, Lr = ["value"], Rr = /* @__PURE__ */ t({
	__name: "TaskFilters",
	props: {
		modelValue: {},
		facets: {},
		open: { type: Boolean }
	},
	emits: ["update:modelValue", "update:open"],
	setup(e, { emit: t }) {
		let i = e, s = t, c = v(Kn[0].key), u = O(() => Kn.find((e) => e.key === c.value)), d = O(() => Kn.filter((e) => qn(e, i.modelValue)).length);
		return (t, i) => (n(), P("div", Fr, [l(Ie, {
			label: "任务条件",
			wide: c.value === "type",
			"trigger-label": d.value ? `筛选（${d.value}）` : "筛选",
			active: d.value > 0,
			open: e.open,
			"onUpdate:open": i[3] ||= (e) => s("update:open", e)
		}, {
			default: r(() => [S("label", Ir, [i[4] ||= F("筛选列", -1), a(S("select", { "onUpdate:modelValue": i[0] ||= (e) => c.value = e }, [(n(!0), P(g, null, o(M(Kn), (t) => (n(), P("option", {
				key: t.key,
				value: t.key
			}, b(t.label) + b(M(qn)(t, e.modelValue) ? " · 已筛选" : ""), 9, Lr))), 128))], 512), [[m, c.value]])]), (n(), x(Pr, {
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
}), zr = /* @__PURE__ */ t({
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
		return (t, a) => (n(), x(Ie, {
			label: e.column.label,
			wide: e.column.key === "type",
			active: M(qn)(e.column, e.modelValue),
			summary: M(Jn)(e.column, e.modelValue, e.facets),
			open: e.open,
			"onUpdate:open": a[2] ||= (e) => i("update:open", e)
		}, {
			default: r(() => [l(Pr, {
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
}), Br = /* @__PURE__ */ new Set([
	"failed",
	"attention_required",
	"request_unknown",
	"manual_reconcile",
	"password_confirmation_pending"
]), Vr = /* @__PURE__ */ new Set([
	"running",
	"waiting",
	"stopping",
	"cancelling",
	"settling"
]), Hr = /* @__PURE__ */ new Set([
	"cancelled",
	"stopped",
	"interrupted"
]), Ur = {
	email_verification_pending: "待验证或补全",
	credential_pending_confirmation: "凭证待核验"
};
function Wr(e, t, n) {
	let r = `${e === "status" ? "执行状态" : "目标状态"}：${U(e, t)}${t ? `（${t}）` : ""}`;
	return n && n !== t ? `${r} · 原始状态：${n}` : r;
}
function Gr(e) {
	return e.next_actions?.some((e) => e.action === "await_child") ? "等待子任务" : "等待中";
}
function Kr(e) {
	let t = String(e.status || ""), n = String(e.target_status || ""), r = {
		label: U("status", t),
		tone: H(t),
		title: Wr("status", t, e.internal_status)
	};
	e.debug_pause ? (r.label = "已暂停", r.tone = "warning", r.secondary = "等待结束调试", r.title = `调试暂停 · ${r.title}`) : ["queued", "pending"].includes(t) ? (r.label = "排队中", r.tone = "warning", r.secondary = ue(e) || void 0) : Vr.has(t) ? (r.label = "进行中", t === "waiting" && (r.secondary = ue(e) || Gr(e)), ["stopping", "cancelling"].includes(t) && (r.secondary = "停止中"), t === "settling" && (r.secondary = "收尾中")) : t === "success" ? r.label = "已完成" : t === "partial_success" ? r.label = "部分完成" : Br.has(t) ? (r.label = "失败", r.tone = "danger") : Hr.has(t) && (r.label = "已停止");
	let i = !e.debug_pause && (Br.has(n) && Br.has(t) || n === "completed" && t === "success" || n === "in_progress" && Vr.has(t) || n === "pending" && [
		"queued",
		"pending",
		"waiting"
	].includes(t) || n === "cancelled" && ["cancelled", "stopped"].includes(t));
	return {
		execution: r,
		target: !n || i ? null : {
			label: Ur[n] || U("target_status", n),
			tone: H(n),
			title: Wr("target_status", n, e.internal_target_status)
		}
	};
}
// src/features/tasks/resultSummary.ts
var Q = (e, t = "neutral", n) => ({
	label: e,
	...n ? { secondary: n } : {},
	tone: t
}), qr = (e) => Array.isArray(e) ? e.map(B) : [], $ = (e) => String(e || "").toLowerCase(), Jr = /* @__PURE__ */ new Set([
	"unknown",
	"request_unknown",
	"attention_required",
	"manual_reconcile",
	"unconfirmed",
	"password_confirmation_pending",
	"credential_pending_confirmation"
]), Yr = /* @__PURE__ */ new Set([
	"failed",
	"error",
	"deactivated"
]);
function Xr(e) {
	let t = e.error_info;
	if (!t) return !1;
	for (let e of ["cause_code", "code"]) {
		let n = $(t[e]).trim();
		if (n) {
			if (Jr.has(n) || ["unknown.unclassified", "task.pending"].includes(n) || /(?:_receipt_missing|_failure_diagnostics_missing|_evidence_missing|_unconfirmed|_request_unknown|\.confirmation|\.safety)$/.test(n)) return !1;
			if (Ne({ [e]: n }) !== Ne()) return !0;
		}
	}
	return !1;
}
var Zr = {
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
}, Qr = {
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
function $r(e, t) {
	let n = B(e.result_summary), r = $(e.status), i = $(n.extraction_status), a = $(n.payment_status);
	return ["succeeded", "success"].includes(i) || !i && n.ok === !0 && n.has_link === !0 ? ["failed", "error"].includes(a) ? Q("提链成功", "danger", "支付失败") : [
		"succeeded",
		"success",
		"paid"
	].includes(a) ? Q("提链成功", "success", "支付成功") : Jr.has(a) ? Q("提链成功", "warning", "支付待确认") : [
		"pending",
		"pending_payment",
		"processing"
	].includes(a) || n.mode === "manual_payment" && a === "not_started" ? Q("提链成功", "warning", n.mode === "manual_payment" ? "待手动支付" : "支付处理中") : [
		"cancelled",
		"stopped",
		"interrupted"
	].includes(r) ? Q("提链成功", "warning", "后续已中断") : Jr.has(r) || Jr.has($(e.internal_status)) ? Q("提链成功", "warning", "后续待确认") : ["failed", "partial_success"].includes(r) ? Q("提链成功", "danger", "后续失败") : Q("提链成功", "success") : Yr.has(i) || Xr(e) ? Q(t, "danger") : Jr.has(i) ? Q("提链待确认", "warning") : ["pending", "queued"].includes(i) ? Q("等待提链", "warning") : i === "running" ? Q("提链中", "active") : r === "cancelled" ? Q("已取消") : ["stopped", "interrupted"].includes(r) ? Q("执行已中断", "warning") : Jr.has(r) || Jr.has($(e.internal_status)) ? Q("提链待确认", "warning") : e.error_message || e.error_info || n.ok === !1 || r === "failed" ? Q(t, "danger") : n.ok === !0 ? Q("提链流程完成", "success") : Q("提链结果缺失", "warning");
}
function ei(e, t) {
	let n = B(e.result_summary), r = $(e.status), i = Array.isArray(n.plan_check_countries) && n.plan_check_countries.length === 0, a = i ? [] : qr(n.plan_check_country_results).filter((e) => e.country), o = a.length ? a.filter((e) => e.status === "success").length : Number(n.country_success_count || 0), s = a.length ? a.filter((e) => ["failed", "cancelled"].includes($(e.status))).length : !i && Array.isArray(n.failed_countries) ? n.failed_countries.length : 0, c = a.length || (i ? 0 : Number(n.country_total_count || 0)), l = a.length ? a.flatMap((e) => {
		let t = e.status === "success", n = B(e.result);
		return !t && !e.last_success_at ? [] : qr(n.account_promotions).map((e) => ({
			...e,
			stale: !t || e.stale === !0
		}));
	}) : qr(n.account_promotions), u = l.some((e) => e.stale === !0) || a.some((e) => e.status !== "success" && e.last_success_at && Object.keys(B(e.result)).length > 0);
	if (s > 0 && o > 0 || !i && n.plan_check_partial === !0) return Q("部分失败", "warning", u ? "含历史数据" : void 0);
	if (c > 0 && s >= c) return u ? Q("查询失败", "danger", "含历史数据") : Q(t, "danger");
	if (Xr(e)) return Q(t, "danger");
	if (Jr.has(r) || Jr.has($(e.internal_status)) || Jr.has($(n.status))) return Q("查询待确认", "warning", u ? "含历史数据" : void 0);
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
function ti(e, t = "执行异常") {
	let n = G(e);
	if (n) return n;
	let r = B(e.result_summary), i = $(e.status), a = e.task_type, o = t && [...t].length <= 10 ? t : "执行异常";
	if (e.debug_pause) return Q("调试已暂停", "warning");
	if (["queued", "pending"].includes(i)) {
		let t = e.admission_wait_reasons?.[0]?.code || e.admission_wait_reason || "";
		return Q(Zr[String(t)] || "等待执行", "warning");
	}
	if (i === "waiting") {
		let t = e.admission_wait_reasons?.[0]?.code || e.admission_wait_reason || "";
		return Q(Zr[String(t)] || Gr(e), "warning");
	}
	if (i === "running") return Q("执行中", "active");
	if (["stopping", "cancelling"].includes(i)) return Q("正在停止", "warning");
	if (i === "settling") return Q("正在收尾", "active");
	if (a === "extract_link") return $r(e, o);
	if (a === "email_change" && r.email_change_confirmed === !0) return Q("邮箱已换绑", "success", B(r.post_change_live_check).accepted ? "刷新已排队" : "刷新待处理");
	if (a === "codex_retry" && r.ok === !0) {
		let e = $(B(r.sub2api_sync).status);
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
	if (a === "plan_check") return ei(e, o);
	if (i === "cancelled") return Q("已取消");
	if (["stopped", "interrupted"].includes(i)) return Q("执行已中断", "warning");
	if (Xr(e)) return Q(o, "danger");
	if (Jr.has(i) || Jr.has($(e.internal_status)) || Jr.has($(r.status))) return Q("结果待确认", "warning");
	if (["deactivated", "account_deactivated"].includes($(e.target_status)) || i === "deactivated") return Q("账号已停用", "danger");
	let s = a === "sub2api_scan" || a === "c2a_scan";
	if (e.error_message || e.error_info || Yr.has(i) || !s && r.ok === !1) return Q(o, "danger");
	if (i === "partial_success") return Q("部分完成", "warning");
	if (s) return i === "success" ? Q(a === "c2a_scan" && r.continuation_only === !0 ? "接续检查完成" : Qr[a], "success") : Q("扫描未完成", "warning");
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
	return a === "deactivation_mail" && typeof r.detected == "boolean" ? Q(r.detected ? "发现封号邮件" : "未见封号邮件", r.detected ? "warning" : "neutral") : a === "live_check" && r.ok === !0 ? Q("账号正常", "success") : a === "token_refresh" && r.ok === !0 ? Q("令牌已刷新", "success") : a === "account_inspection_batch" && Number(r.failed_count) > 0 ? Q("巡检已完成", "warning", "存在失败") : i === "success" || r.ok === !0 ? Q(Qr[a] || "任务已完成", "success") : Q("结果未记录");
}
// src/features/tasks/TaskResultCell.vue
var ni = /* @__PURE__ */ t({
	__name: "TaskResultCell",
	props: { task: {} },
	setup(e) {
		let t = e, i = O(() => ti(t.task, Ne(t.task.error_info))), a = O(() => {
			if (["ready", "stale"].includes(String(t.task.diagnostic_state))) {
				let e = t.task.diagnostic;
				return [
					e?.primary ? V(e.primary.reason_code) : "",
					...e ? ke(e) : [],
					t.task.error_message ? `原始记录：${t.task.error_message}` : ""
				].filter(Boolean);
			}
			return [...new Set([
				ae(t.task),
				t.task.error_info?.display_code,
				t.task.error_info?.cause_display_code,
				t.task.error_info || t.task.error_message ? Y(t.task.error_info, t.task.error_message) : "",
				t.task.error_message,
				t.task.error_code,
				t.task.error_info?.code,
				t.task.error_info?.cause_code
			].filter((e) => !!e))];
		});
		return (e, t) => (n(), x(Ve, T(i.value, { title: a.value.join("\n") }), {
			details: r(() => [(n(!0), P(g, null, o(a.value, (e, t) => (n(), P("p", { key: t }, b(e), 1))), 128))]),
			_: 1
		}, 16, ["title"]));
	}
}), ri = ["aria-busy"], ii = ["title"], ai = [
	"checked",
	"indeterminate",
	"disabled"
], oi = {
	"data-label": "选择",
	class: "ui-col-check"
}, si = [
	"checked",
	"aria-label",
	"onChange"
], ci = { "data-label": "ID" }, li = ["onClick"], ui = { "data-label": "类型" }, di = { "data-label": "目标" }, fi = { key: 0 }, pi = {
	key: 1,
	class: "tc-muted-placeholder"
}, mi = {
	key: 1,
	class: "tc-muted-placeholder",
	"aria-label": "无目标"
}, hi = { "data-label": "执行状态" }, gi = ["title"], _i = ["title"], vi = { "data-label": "目标状态" }, yi = ["title"], bi = {
	key: 1,
	class: "tc-cell-line tc-muted-placeholder",
	"aria-label": "无额外目标状态"
}, xi = { "data-label": "批次 / 触发" }, Si = ["onClick"], Ci = { "data-label": "运行次数" }, wi = { "data-label": "当前步骤" }, Ti = {
	"data-label": "创建 / 完成",
	class: "ui-time"
}, Ei = { "data-label": "结果 / 错误" }, Di = { "data-label": "操作" }, Oi = { class: "ui-row-actions tc-row-actions" }, ki = ["onClick"], Ai = ["disabled", "onClick"], ji = ["disabled", "onClick"], Mi = ["disabled", "onClick"], Ni = /* @__PURE__ */ t({
	__name: "TaskTable",
	props: {
		items: {},
		selected: {},
		loading: { type: Boolean },
		error: {},
		busy: { type: Boolean },
		filters: { default: L },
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
		let a = e, s = i, c = O(() => a.items.length > 0 && a.items.every((e) => a.selected.has(e.id))), u = O(() => !c.value && a.items.some((e) => a.selected.has(e.id))), d = O(() => a.items.map((e) => ({
			task: e,
			...Kr(e)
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
		], m = Intl.DateTimeFormat().resolvedOptions().timeZone, { widths: h, resize: v, resizeWithKeyboard: y, resetColumns: C } = Re({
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
		function w(e) {
			return e.account_id ? `账号 #${e.account_id}` : e.attempt_id ? `注册尝试 #${e.attempt_id}` : "";
		}
		function T(e) {
			return String(e.email_snapshot || e.email || "").trim();
		}
		function E(e) {
			return ne(e) || e.current_stage_label || U("stage", e.current_stage);
		}
		function k(e) {
			return [
				e.current_stage_label || U("stage", e.current_stage),
				ne(e),
				_e(e.duration_ms)
			].filter(Boolean).join(" · ");
		}
		function A(e) {
			return String(e.bulk_batch_id || B(e.bulk_context).batch_id || "");
		}
		function j(e) {
			return String(e.bulk_round_id || B(e.bulk_context).round_id || "");
		}
		return t({ resetColumns: C }), (t, i) => (n(), P("div", {
			class: "ui-table-scroll tc-table-scroll",
			tabindex: "0",
			"aria-label": "任务列表，可横向滚动",
			"aria-busy": e.loading
		}, [S("table", {
			class: "ui-table ui-table--sticky-end ui-table--cards tc-table",
			style: _({ "--ui-table-width": `${M(h).reduce((e, t) => e + t, 0)}px` })
		}, [
			i[3] ||= S("caption", { class: "ui-sr-only" }, "任务中心列表，选择任务可批量操作", -1),
			S("colgroup", null, [(n(!0), P(g, null, o(M(h), (e, t) => (n(), P("col", {
				key: t,
				style: _({ width: `${e}px` })
			}, null, 4))), 128))]),
			S("thead", null, [S("tr", null, [(n(), P(g, null, o(f, (t, r) => S("th", {
				key: t,
				scope: "col",
				class: D({ "ui-col-check": r === 0 }),
				title: t === "创建 / 完成" ? `时间按 ${M(m)} 显示` : void 0
			}, [r === 0 ? (n(), P("input", {
				key: 0,
				type: "checkbox",
				"aria-label": "全选当前页任务",
				checked: c.value,
				indeterminate: u.value,
				disabled: !e.items.length,
				onChange: i[0] ||= (e) => s("selectPage", e.target.checked)
			}, null, 40, ai)) : (n(), P(g, { key: 1 }, [r < f.length - 1 && M(Kn)[r - 1] ? (n(), x(zr, {
				key: 0,
				column: M(Kn)[r - 1],
				"model-value": e.filters,
				facets: e.facets,
				open: e.openFilter === M(Kn)[r - 1].key,
				"onUpdate:modelValue": i[1] ||= (e) => s("update:filters", e),
				"onUpdate:open": (e) => s("update:openFilter", e ? M(Kn)[r - 1].key : null)
			}, null, 8, [
				"column",
				"model-value",
				"facets",
				"open",
				"onUpdate:open"
			])) : (n(), P(g, { key: 1 }, [F(b(t), 1)], 64)), r < f.length - 1 ? (n(), x(ze, {
				key: 2,
				label: t,
				onStart: (e) => M(v)(r, e),
				onNudge: (e) => M(y)(r, e)
			}, null, 8, [
				"label",
				"onStart",
				"onNudge"
			])) : p("", !0)], 64))], 10, ii)), 64))])]),
			S("tbody", null, [(n(!0), P(g, null, o(d.value, ({ task: t, execution: i, target: a }) => (n(), P("tr", {
				key: t.id,
				class: D({ "is-selected": e.selected.has(t.id) })
			}, [
				S("td", oi, [S("input", {
					type: "checkbox",
					checked: e.selected.has(t.id),
					"aria-label": `选择任务 #${t.id}`,
					onChange: (e) => s("select", t.id, e.target.checked)
				}, null, 40, si)]),
				S("td", ci, [S("button", {
					type: "button",
					class: "ui-link tc-task-id",
					onClick: (e) => s("detail", t.id)
				}, "#" + b(t.id), 9, li)]),
				S("td", ui, [l(Fe, { text: M(U)("task_type", t.task_type) }, null, 8, ["text"])]),
				S("td", di, [w(t) || T(t) ? (n(), x(Fe, {
					key: 0,
					text: w(t) || "—",
					secondary: T(t) || void 0
				}, {
					default: r(() => [w(t) ? (n(), P("strong", fi, b(w(t)), 1)) : (n(), P("span", pi, "—"))]),
					_: 2
				}, 1032, ["text", "secondary"])) : (n(), P("span", mi, "—"))]),
				S("td", hi, [S("span", {
					class: D(["ui-badge tc-badge", `ui-badge--${i.tone}`]),
					title: i.title
				}, b(i.label), 11, gi), i.secondary ? (n(), P("span", {
					key: 0,
					class: "tc-subline tc-cell-line",
					title: i.secondary
				}, b(i.secondary), 9, _i)) : p("", !0)]),
				S("td", vi, [a ? (n(), P("span", {
					key: 0,
					class: D(["ui-badge tc-badge", `ui-badge--${a.tone}`]),
					title: a.title
				}, b(a.label), 11, yi)) : (n(), P("span", bi, "—"))]),
				S("td", xi, [l(Fe, {
					text: t.batch_title || t.batch_uuid || (A(t) ? "查看批次" : "单任务"),
					secondary: M(U)("trigger", t.trigger)
				}, {
					default: r(() => [A(t) ? (n(), P("button", {
						key: 0,
						type: "button",
						class: "ui-link",
						onClick: (e) => s("batch", A(t), j(t))
					}, b(t.batch_title || t.batch_uuid || "查看批次"), 9, Si)) : (n(), P(g, { key: 1 }, [F(b(t.batch_title || t.batch_uuid || "单任务"), 1)], 64))]),
					_: 2
				}, 1032, ["text", "secondary"])]),
				S("td", Ci, [l(Fe, {
					text: `${t.run_count || 0} 次`,
					secondary: `最近 #${t.last_run_no || "—"}`
				}, null, 8, ["text", "secondary"])]),
				S("td", wi, [l(Fe, {
					text: E(t),
					secondary: M(_e)(t.duration_ms),
					title: k(t),
					tone: M(ne)(t) ? "danger" : "neutral"
				}, null, 8, [
					"text",
					"secondary",
					"title",
					"tone"
				])]),
				S("td", Ti, [l(Fe, {
					text: M(Pe)(t.created_at),
					secondary: M(Pe)(t.completed_at)
				}, null, 8, ["text", "secondary"])]),
				S("td", Ei, [l(ni, { task: t }, null, 8, ["task"])]),
				S("td", Di, [S("div", Oi, [
					S("button", {
						type: "button",
						class: "ui-link",
						onClick: (e) => s("detail", t.id)
					}, "详情", 8, ki),
					M(z)(t) ? (n(), P("button", {
						key: 0,
						type: "button",
						class: "ui-link",
						disabled: e.busy,
						onClick: (e) => s("action", t, "retry")
					}, "重跑", 8, Ai)) : p("", !0),
					M(R)(t) ? (n(), P("button", {
						key: 1,
						type: "button",
						class: "ui-link ui-link--danger",
						disabled: e.busy,
						onClick: (e) => s("action", t, "terminate")
					}, b(t.status === "queued" ? "取消" : "终止"), 9, ji)) : p("", !0),
					M(oe)(t) ? p("", !0) : (n(), P("button", {
						key: 2,
						type: "button",
						class: "ui-link ui-link--danger",
						disabled: e.busy,
						onClick: (e) => s("action", t, "delete")
					}, "删除", 8, Mi))
				])])
			], 2))), 128)), e.items.length ? p("", !0) : (n(), x(Be, {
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
				onRetry: i[2] ||= (e) => s("retry")
			}, null, 8, [
				"colspan",
				"loading",
				"error"
			]))])
		], 4)], 8, ri));
	}
});
// src/features/tasks/useTaskList.ts
function Pi() {
	let t = c(L()), n = v(1), r = v(20), a = v(0), o = v([]), s = v({}), l = v(), u = v(/* @__PURE__ */ new Set()), d = v(!1), p = v(""), m = v(!1), h = O(() => Math.max(1, Math.ceil(a.value / r.value))), g = 0, _ = null, y, b, x = 0, S = 0, C = "", w = "", T = "", E = !1, D = /* @__PURE__ */ new Set([
		"task_id",
		"target",
		"batch",
		"result"
	]), k, A = () => JSON.stringify({ ...t }), j = (e = A()) => E && (C !== e || Date.now() - S >= 3e4);
	function ee(t = 0, n = !1) {
		clearTimeout(b);
		let r = ++x, i = () => {
			r === x && m.value && !document.hidden && N({ background: n });
		};
		t ? b = setTimeout(i, t) : e(i);
	}
	let M = () => {
		clearTimeout(y), m.value && !document.hidden && (y = setTimeout(() => void N({ background: !0 }), 5e3));
	};
	async function N(e = {}) {
		clearTimeout(y), clearTimeout(b), ++x;
		let i = {
			...t,
			page: n.value,
			page_size: r.value
		}, c = JSON.stringify(i), f = A(), m = !!(e.metadata || j(f)), v = ++g;
		_?.abort(), _ = new AbortController(), d.value = !e.background || T !== c;
		try {
			let e = await I.list({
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
			if (w !== t) {
				o.value = e.items || [], w = t;
				let n = new Set(o.value.map((e) => e.id));
				u.value = new Set([...u.value].filter((e) => n.has(e)));
			}
			e.facets && (s.value = e.facets), e.diagnostic_coverage && (l.value = e.diagnostic_coverage), m && (S = Date.now(), C = f), T = c, p.value = "";
		} catch (e) {
			v === g && !Ge(e) && (p.value = e instanceof Error ? e.message : "任务列表加载失败");
		} finally {
			v === g && (d.value = !1, _ = null, !m && j() ? ee(0, !0) : M());
		}
	}
	function P(e) {
		e !== m.value && (m.value = e, clearTimeout(y), clearTimeout(b), e && !document.hidden ? ee(0, !0) : (++x, _?.abort(), ++g, d.value = !1));
	}
	function F(e) {
		e !== E && (E = e, !_ && j() && m.value && !document.hidden && ee(0, !0));
	}
	function te(e, r = !0) {
		Object.assign(t, r ? {
			...L(),
			...e
		} : e), n.value = 1, u.value = /* @__PURE__ */ new Set();
	}
	function ne(e, t) {
		let n = new Set(u.value);
		t ? n.add(e) : n.delete(e), u.value = n;
	}
	function re(e) {
		u.value = new Set(e ? o.value.map((e) => e.id) : []);
	}
	i(() => ({
		...t,
		page: n.value,
		page_size: r.value
	}), (e, r) => {
		u.value = /* @__PURE__ */ new Set(), clearTimeout(y);
		let i = Object.keys(t).filter((t) => e[t] !== r[t]);
		if (i.length && (s.value = {}, l.value = void 0, C = "", k = i.every((e) => D.has(e)) && e.page_size === r.page_size ? 260 : 0, n.value !== 1)) {
			n.value = 1;
			return;
		}
		let a = k ?? 0;
		k = void 0, ++g, _?.abort(), ee(a);
	});
	let ie = () => {
		clearTimeout(y), document.hidden ? (++x, clearTimeout(b), _?.abort(), ++g, d.value = !1) : m.value && ee(0, !0);
	};
	return document.addEventListener("visibilitychange", ie), f(() => {
		++g, ++x, _?.abort(), clearTimeout(y), clearTimeout(b), document.removeEventListener("visibilitychange", ie);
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
		refresh: N,
		setVisible: P,
		setFacetsVisible: F,
		applyFilters: te,
		toggle: ne,
		togglePage: re
	};
}
// src/features/tasks/TaskCenter.vue?vue&type=script&setup=true&lang.ts
var Fi = {
	class: "tc-root",
	"aria-label": "统一任务中心"
}, Ii = { class: "ui-list tc-workspace" }, Li = {
	class: "ui-list-count tc-count",
	role: "status"
}, Ri = {
	class: "tc-target-search",
	role: "search"
}, zi = ["value", "onKeydown"], Bi = {
	key: 0,
	class: "tc-selection",
	role: "status"
}, Vi = {
	key: 1,
	class: "tc-bulk-actions",
	role: "group",
	"aria-label": "选中任务批量操作"
}, Hi = ["disabled", "onClick"], Ui = { class: "tc-diag-trigger" }, Wi = { class: "tc-diag-popover" }, Gi = [
	"aria-label",
	"value",
	"onChange"
], Ki = { value: "" }, qi = ["value"], Ji = {
	key: 0,
	class: "tc-diag-hint",
	role: "status"
}, Yi = { class: "list-filter-actions" }, Xi = ["disabled"], Zi = ["disabled"], Qi = ["role"], $i = {
	key: 1,
	class: "tc-skipped-feedback"
}, ea = /* @__PURE__ */ t({
	__name: "TaskCenter",
	props: { notify: { type: Function } },
	emits: ["batch", "changed"],
	setup(t, { expose: s, emit: c }) {
		let u = t, f = c, m = Pi(), { filters: _, page: y, size: x, pages: C, total: T, items: k, facets: A, diagnosticCoverage: j, selected: N, loading: F, error: L, visible: ne } = m, ie = v(null), R = v(null), z = v(!1), V = v(null), ae = v(null), H = v(_.target || ""), le;
		i(() => _.target, (e) => {
			clearTimeout(le), H.value = e || "";
		}), w(() => clearTimeout(le)), i(V, (e) => {
			m.setFacetsVisible(e === "mobile" || e === "diagnostics" || Kn.some((t) => t.key === e && t.kind === "select"));
		});
		let W = [
			"failure_step",
			"reason_category",
			"reason_code",
			"diagnostic_state"
		], ue = O(() => Kn.filter((e) => W.includes(e.key))), G = O(() => ue.value.filter((e) => qn(e, _)).length), de = {
			failure_step: "全部失败步骤",
			reason_category: "全部原因类别",
			reason_code: "全部具体原因",
			diagnostic_state: "全部诊断状态"
		};
		function K(e, t) {
			let n = A.value[e] || [], r = new Map(n.map((e) => [e.value, e])), i = e === "reason_code" ? re : ce[e] || {}, a = _[t];
			return [.../* @__PURE__ */ new Set([
				...Object.keys(i),
				...n.map((e) => e.value),
				...a ? [a] : []
			])].filter(Boolean).map((t) => ({
				value: t,
				text: r.get(t)?.label || (e === "reason_code" ? re[t] || t : U(e, t)),
				count: r.get(t)?.count
			}));
		}
		function q() {
			Y({
				..._,
				failure_step: "",
				reason_category: "",
				reason_code: "",
				diagnostic_state: ""
			}), V.value = null;
		}
		let fe = O(() => Kn.filter((e) => qn(e, _))), J = O(() => !!_.team_id), pe = O(() => {
			let e = fe.value.map((e) => {
				let t = `${e.label}：${Jn(e, _, A.value)}`, n = e.key === "type" ? Yn(_.type).length : 0;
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
		}), me = v([]), he = O(() => k.value.filter((e) => N.value.has(e.id))), ge = O(() => Object.fromEntries([
			"retry",
			"cancel",
			"terminate",
			"delete"
		].map((e) => [e, he.value.filter((t) => se(t, e)).length]))), _e = {
			retry: "重跑",
			cancel: "取消排队",
			terminate: "终止运行",
			delete: "删除"
		};
		function Y(e) {
			Object.assign(_, e);
		}
		function ve(e) {
			clearTimeout(le);
			let t = e.trim();
			t !== (_.target || "") && Y({
				..._,
				target: t
			});
		}
		function ye(e) {
			H.value = e, clearTimeout(le), le = setTimeout(() => ve(e), 250);
		}
		function be() {
			clearTimeout(le), H.value = "", ve(""), ae.value?.focus();
		}
		function xe(e) {
			if (e === "team_id") {
				Y({
					..._,
					team_id: ""
				});
				return;
			}
			let t = Kn.find((t) => t.key === e);
			t && Y(Xn(t, _));
		}
		function Se() {
			_.team_id && window.TeamsPage?.navigate?.({
				view: "detail",
				team_id: _.team_id,
				section: "invitations"
			});
		}
		function Ce(e, t, n) {
			ie.value?.open(e, t, n);
		}
		async function we(t = {}) {
			t.filters && (t.taskId || ie.value?.close?.(), m.applyFilters(t.filters)), t.taskId && (await e(), Ce(t.taskId, t.runId, t.stepId));
		}
		function Te(e) {
			e || (V.value = null), m.setVisible(e);
		}
		function X() {
			ie.value?.close();
		}
		async function Ee(e = {}) {
			ne.value && await m.refresh(e);
		}
		function Z() {
			Ee(), f("changed");
		}
		async function De(e, t) {
			if (!z.value && !(t === "delete" && oe(e))) {
				if (t !== "retry") {
					let n = t === "delete" ? `确定删除任务 #${e.id}？\n\n任务会从任务中心隐藏，历史审计记录仍会保留。` : e.status === "queued" ? `确定取消排队中的任务 #${e.id}？` : `确定终止任务 #${e.id}？\n\n任务会立即收口，已发出的远端请求证据会保留。`;
					if (!window.confirm(n)) return;
				}
				z.value = !0, me.value = [];
				try {
					let n = await I.action(e.id, t), r = B(n.data || n), i = t === "retry" ? r.round_id || r.bulk_round_id ? "重跑已受理，已创建所属批次的新轮次" : "任务已重新入队" : t === "delete" ? "任务已删除" : n.state === "cancelled" ? "任务已取消" : "任务已终止，原请求证据已保留";
					We(i, void 0, u.notify), N.value.delete(e.id), await Ee(), f("changed");
				} catch (e) {
					We(`${_e[t]}失败：${e instanceof Error ? e.message : String(e)}`, void 0, u.notify);
				} finally {
					z.value = !1;
				}
			}
		}
		async function Oe(e) {
			if (z.value) return;
			let t = he.value.filter((t) => se(t, e));
			if (!t.length) return;
			let n = e === "retry" ? "原任务记录和运行日志会保留，废号或无重跑来源的任务会跳过。" : e === "cancel" ? "只取消尚未开始的排队任务。" : e === "delete" ? "任务会从任务中心隐藏，历史审计记录仍会保留。" : "运行中的任务会立即收口，已发出的远端请求证据会保留。";
			if (window.confirm(`确定${_e[e]}选中的 ${t.length} 个任务吗？\n\n${n}`)) {
				z.value = !0, me.value = [];
				try {
					let n = t.map((e) => e.id), r = e === "terminate" ? await I.bulk(e, n, { onAccepted: (e) => {
						We(`终止请求已受理，正在等待结果（命令 ${e.command_id}）`, void 0, u.notify);
					} }) : await I.bulk(e, n), i = Array.isArray(r.accepted) ? r.accepted : [];
					me.value = (r.skipped || []).map((e) => ({
						id: e.task_id,
						message: e.error || e.message || "操作未接受"
					}));
					let a = Number(r.accepted_count ?? i.length), o = "";
					if (e === "cancel") {
						let e = i.filter((e) => e.state === "cancelled").length, t = i.filter((e) => e.state === "cancelling").length;
						o = `已取消 ${e} 个，取消中 ${t} 个${a - e - t > 0 ? `，已受理 ${a - e - t} 个` : ""}`;
					} else o = `已${_e[e]} ${a} 个`;
					let s = new Set(i.map((e) => String(e.task_id)));
					N.value = new Set([...N.value].filter((e) => !s.has(String(e)))), me.value.length && (o += `，跳过 ${me.value.length} 个`), We(o, void 0, u.notify), await Ee(), f("changed");
				} catch (t) {
					We(t instanceof te ? t.message : `${_e[e]}失败：${t instanceof Error ? t.message : String(t)}`, void 0, u.notify);
				} finally {
					z.value = !1;
				}
			}
		}
		return s({
			open: we,
			refresh: Ee,
			closeDetail: X,
			setVisible: Te
		}), (e, t) => (n(), P(g, null, [a(S("section", Fi, [S("div", Ii, [
			l(Ue, { filtered: fe.value.length > 0 || J.value }, {
				actions: r(() => [
					M(_).team_id ? (n(), P("button", {
						key: 0,
						type: "button",
						class: "ui-button",
						onClick: Se
					}, "返回该 Team")) : p("", !0),
					S("div", Ui, [l(Ie, {
						label: "原因筛选",
						"trigger-label": G.value ? `原因筛选（${G.value}）` : "原因筛选",
						active: G.value > 0,
						open: V.value === "diagnostics",
						"onUpdate:open": t[3] ||= (e) => V.value = e ? "diagnostics" : null
					}, {
						default: r(() => [S("div", Wi, [
							(n(!0), P(g, null, o(ue.value, (e) => (n(), P("label", {
								key: e.key,
								class: "tc-diag-field"
							}, [S("span", null, b(e.label), 1), S("select", {
								"aria-label": e.label,
								value: M(_)[e.fields[0]],
								onChange: (t) => Y({
									...M(_),
									[e.fields[0]]: t.target.value
								})
							}, [S("option", Ki, b(de[e.key] || "全部"), 1), (n(!0), P(g, null, o(K(e.group || "", e.fields[0]), (e) => (n(), P("option", {
								key: e.value,
								value: e.value
							}, b(e.text) + b(e.count == null ? "" : ` (${e.count})`), 9, qi))), 128))], 40, Gi)]))), 128)),
							M(j) && !M(j).complete ? (n(), P("p", Ji, " 已诊断 " + b(M(j).ready.toLocaleString()) + " / " + b(M(j).total.toLocaleString()) + " 项（其余历史未规范化） ", 1)) : p("", !0),
							S("div", Yi, [S("button", {
								type: "button",
								disabled: !G.value,
								onClick: q
							}, "清除此列", 8, Xi), S("button", {
								type: "button",
								class: "list-filter-primary",
								onClick: t[2] ||= (e) => V.value = null
							}, "完成")])
						])]),
						_: 1
					}, 8, [
						"trigger-label",
						"active",
						"open"
					])]),
					l(Rr, {
						"model-value": M(_),
						facets: M(A),
						open: V.value === "mobile",
						"onUpdate:modelValue": Y,
						"onUpdate:open": t[4] ||= (e) => V.value = e ? "mobile" : null
					}, null, 8, [
						"model-value",
						"facets",
						"open"
					]),
					fe.value.length || J.value ? (n(), P("button", {
						key: 1,
						type: "button",
						class: "ui-link",
						onClick: t[5] ||= (e) => M(m).applyFilters({})
					}, "清除筛选")) : p("", !0),
					S("button", {
						type: "button",
						class: "ui-link",
						onClick: t[6] ||= (e) => R.value?.resetColumns()
					}, "恢复列宽"),
					S("button", {
						id: "btnRefreshTasksV2",
						type: "button",
						class: "ui-button ui-refresh-button",
						disabled: M(F),
						onClick: t[7] ||= (e) => M(m).refresh()
					}, b(M(F) ? "刷新中…" : "刷新"), 9, Zi)
				]),
				default: r(() => [
					S("span", Li, b(M(T).toLocaleString()) + " 个任务", 1),
					S("div", Ri, [S("input", {
						ref_key: "targetInput",
						ref: ae,
						type: "search",
						value: H.value,
						placeholder: "搜索目标邮箱 / 账号...",
						"aria-label": "搜索任务目标",
						autocomplete: "off",
						onInput: t[0] ||= (e) => ye(e.target.value),
						onKeydown: [t[1] ||= h(E((e) => ve(H.value), ["prevent"]), ["enter"]), h(E(be, ["prevent"]), ["esc"])]
					}, null, 40, zi), H.value ? (n(), P("button", {
						key: 0,
						type: "button",
						class: "tc-target-search__clear",
						"aria-label": "清空目标搜索",
						title: "清空目标搜索",
						onClick: be
					}, "×")) : p("", !0)]),
					he.value.length ? (n(), P("span", Bi, "已选 " + b(he.value.length) + " 项", 1)) : p("", !0),
					he.value.length ? (n(), P("div", Vi, [(n(), P(g, null, o([
						"retry",
						"cancel",
						"terminate",
						"delete"
					], (e) => S("button", {
						key: e,
						type: "button",
						class: D(["ui-button", { "ui-button--danger": e === "delete" || e === "terminate" }]),
						disabled: z.value || !ge.value[e],
						onClick: (t) => Oe(e)
					}, b(_e[e]) + b(ge.value[e] ? `（${ge.value[e]}）` : ""), 11, Hi)), 64))])) : p("", !0),
					l(Le, {
						items: pe.value,
						onRemove: xe
					}, null, 8, ["items"])
				]),
				_: 1
			}, 8, ["filtered"]),
			M(L) && M(k).length || me.value.length ? (n(), P("div", {
				key: 0,
				class: D(["ui-list-feedback tc-feedback", { "is-error": M(L) && M(k).length }]),
				role: M(L) && M(k).length ? "alert" : "status"
			}, [M(L) && M(k).length ? (n(), P(g, { key: 0 }, [S("span", null, b(M(L)), 1), S("button", {
				type: "button",
				class: "ui-link",
				onClick: t[8] ||= (e) => M(m).refresh()
			}, "重试")], 64)) : p("", !0), me.value.length ? (n(), P("div", $i, [S("details", null, [t[15] ||= S("summary", null, "查看跳过原因", -1), S("ul", null, [(n(!0), P(g, null, o(me.value, (e) => (n(), P("li", { key: e.id }, "#" + b(e.id) + "：" + b(e.message), 1))), 128))])]), S("button", {
				type: "button",
				class: "ui-link tc-feedback-dismiss",
				"aria-label": "关闭跳过原因",
				onClick: t[9] ||= (e) => me.value = []
			}, "关闭")])) : p("", !0)], 10, Qi)) : p("", !0),
			l(Ni, {
				ref_key: "table",
				ref: R,
				filters: M(_),
				facets: M(A),
				"open-filter": V.value,
				"onUpdate:openFilter": t[10] ||= (e) => V.value = e,
				"onUpdate:filters": Y,
				items: M(k),
				selected: M(N),
				loading: M(F),
				error: M(L),
				busy: z.value,
				onSelect: M(m).toggle,
				onSelectPage: M(m).togglePage,
				onDetail: Ce,
				onAction: De,
				onBatch: t[11] ||= (e, t) => f("batch", e, t),
				onRetry: t[12] ||= (e) => M(m).refresh()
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
			l(He, {
				page: M(y),
				"onUpdate:page": t[13] ||= (e) => d(y) ? y.value = e : null,
				size: M(x),
				"onUpdate:size": t[14] ||= (e) => d(x) ? x.value = e : null,
				pages: M(C),
				total: M(T),
				busy: M(F)
			}, null, 8, [
				"page",
				"size",
				"pages",
				"total",
				"busy"
			])
		])], 512), [[ee, M(ne)]]), l(Hn, {
			ref_key: "detail",
			ref: ie,
			onRefresh: Z
		}, null, 512)], 64));
	}
});
// src/main.ts
function ta(e, t = {}) {
	return k(ea, t).mount(e);
}
export { ta as mountTaskCenter };
