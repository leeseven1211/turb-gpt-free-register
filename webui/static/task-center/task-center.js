import { $ as e, A as t, C as n, F as r, G as i, H as a, K as o, L as s, M as c, N as l, Q as u, R as d, S as f, T as p, U as m, V as h, Z as g, _, a as v, at as y, c as b, ct as x, d as S, dt as C, f as w, ft as T, g as E, h as D, i as O, j as ee, k, l as A, m as j, n as te, o as M, pt as N, rt as P, s as ne, t as F, tt as I, ut as L, v as R, x as z } from "./_plugin-vue_export-helper-Hz__jxBW.js";
import { n as re, t as B } from "./tasks-CZxXcv3L.js";
import { t as ie } from "./bulkMutations-3wwPI3-H.js";
import { A as V, B as ae, C as oe, D as se, E as H, F as ce, H as le, I as U, L as W, M as ue, N as de, O as fe, P as G, R as K, S as q, T as J, V as pe, _ as me, a as Y, b as he, c as X, d as ge, f as _e, g as ve, h as ye, i as be, j as xe, k as Se, l as Ce, m as we, n as Te, o as Ee, p as De, r as Oe, s as ke, t as Ae, u as je, v as Me, w as Ne, x as Pe, y as Fe, z as Ie } from "./DiagnosticPanel-BGtNEi3a.js";
import { a as Le, i as Re, n as ze } from "./taskIds-BlchWwUp.js";
import { t as Z } from "./errorLabels-DBhJT_tu.js";
import { n as Be } from "./time-DOD6oyhP.js";
import { n as Ve, r as He, t as Ue } from "./ListFilterSummary-zBu2IL_F.js";
import { n as We, t as Ge } from "./ColumnResizer-C1HqevWn.js";
import { t as Ke } from "./TableState-s-z3Xbs6.js";
import { C as qe, E as Je, O as Ye, S as Xe, T as Ze, _ as Qe, c as $e, d as et, f as tt, g as nt, l as rt, o as it, p as at, s as ot, v as st, w as ct, x as lt } from "./PopoverTrigger-BeUXgIS1.js";
import { t as ut } from "./ListPagination-ByHm9pcR.js";
import { t as dt } from "./ListToolbar-CxrdDucn.js";
import { t as ft } from "./toast-T1KNFB7d.js";
import { n as pt } from "./client-B5R_MNgP.js";
// src/features/tasks/detail/useTaskDetail.ts
var mt = (e) => e instanceof Error ? e.message : "读取失败，请重试";
function ht(e = re, t = () => {}) {
	let n = I(!1), r = I(!0), i = I(null), o = I(null), s = P(null), c = P(null), l = P([]), d = P([]), f = I("events"), p = I(null), m = I(""), h = I(""), g = I(""), _ = I(""), v = I(!1), y = I(!1), b = I(!1), x = I(null), S = I(null), C = I("tail"), w = I("tail"), T = I(!1), E = I(!1), D = I(!1), O = I(!1), ee = I(!0), k = I(null), A = I(null), te = I(null), M = I(""), N = j(() => s.value?.runs || []), ne = j(() => N.value.find((e) => Re(e.id, o.value))), F = 0, L = 0, R = 0, z = 0, B = !1, ie = !1, V = !1, ae = !1, oe = null, se = null, H = null, ce = null, le = null, U, W = new AbortController(), ue = !1;
	function fe() {
		U !== void 0 && clearTimeout(U), U = void 0;
	}
	function G() {
		F += 1, W.abort(), W = new AbortController(), le = null, B = ie = !1, V = ae = !1, oe = se = null, v.value = y.value = b.value = !1, fe();
	}
	let K = (e) => e === F && n.value, q = () => n.value && r.value && !!i.value;
	function J() {
		fe(), q() && (!s.value || de(s.value)) && (U = setTimeout(() => void ve(!0), 2e3));
	}
	function pe() {
		L += 1, R += 1, B = ie = !1, V = ae = !1, oe = se = null, H = ce = null, y.value = b.value = !1, c.value = null, h.value = g.value = _.value = "", l.value = [], d.value = [], x.value = S.value = null, T.value = E.value = D.value = O.value = !1, C.value = w.value = "tail", ee.value = !0, k.value = A.value = null, te.value = null;
	}
	function me(t = "incremental", n = !1) {
		if (!q() || !o.value || !i.value) return;
		if (t === "incremental" && B) return V ? (n || (y.value = !0), oe || Promise.resolve()) : void 0;
		if (t === "incremental" && C.value === "start" && E.value || t === "next" && !E.value) return;
		let r = F, a = ++L, s = t === "tail" || t === "start" || x.value === null, c = {
			limit: 500,
			...t === "start" ? { after_id: 0 } : t !== "tail" && x.value !== null ? { after_id: x.value } : {}
		};
		return B = !0, V = n, n || (y.value = !0), oe = (async () => {
			try {
				let n = await e.events(i.value, o.value, c, W.signal);
				if (!K(r) || a !== L) return;
				l.value = s ? n.items : ye(l.value, n.items), x.value = n.next_after_id, H = o.value, (t === "tail" || t === "start") && (C.value = t), s && C.value === "tail" ? (T.value = n.has_more, E.value = !1) : (E.value = n.has_more, C.value === "start" && (T.value = !1)), g.value = "";
			} catch (e) {
				K(r) && a === L && (g.value = mt(e));
			} finally {
				K(r) && a === L && (B = !1, V = !1, oe = null, y.value = !1);
			}
		})(), oe;
	}
	function Y(t = "incremental", n = !1) {
		if (!q() || !o.value || !i.value) return;
		if (t === "incremental" && ie) return ae ? (n || (b.value = !0), se || Promise.resolve()) : void 0;
		if (t === "incremental" && O.value || t === "previous" && (!D.value || k.value === null) || t === "next" && !O.value) return;
		let r = F, a = ++R, s = t === "tail" || t === "start" || S.value === null, c = {
			limit: 500,
			...p.value ? { stage: p.value } : {},
			...M.value ? { q: M.value } : {},
			...t === "previous" ? { before: k.value } : t === "start" ? { cursor: 0 } : t !== "tail" && S.value !== null ? { cursor: S.value } : {}
		};
		return ie = !0, ae = n, n || (b.value = !0), se = (async () => {
			try {
				let n = await e.logs(i.value, o.value, c, W.signal);
				if (!K(r) || a !== R) return;
				d.value = s ? n.items : t === "previous" ? [...n.items, ...d.value] : [...d.value, ...n.items], t !== "previous" && (S.value = n.end_cursor ?? n.next_cursor), (s || t === "previous") && (k.value = n.start_cursor ?? (t === "start" ? 0 : null)), A.value = n.size ?? null, te.value = n.unavailable_reason ?? null, ce = o.value, (t === "tail" || t === "start") && (w.value = t), t !== "previous" && (O.value = n.has_after ?? n.has_more), (s || t === "previous") && (D.value = n.has_before ?? (w.value === "tail" && n.available)), ee.value = n.available, _.value = "";
			} catch (e) {
				K(r) && a === R && (_.value = mt(e));
			} finally {
				K(r) && a === R && (ie = !1, ae = !1, se = null, b.value = !1);
			}
		})(), se;
	}
	function he() {
		R += 1, ie = ae = !1, se = null, b.value = !1, d.value = [], S.value = k.value = null, D.value = O.value = !1, ce = null;
	}
	function X(e) {
		return M.value = e.trim(), he(), Y("tail");
	}
	a(p, () => {
		he(), f.value === "logs" && q() && Y("tail");
	});
	async function ge(t) {
		if (i.value && o.value) try {
			let n = await e.progress(i.value, o.value, W.signal);
			if (!K(t)) return;
			c.value = n.progress, h.value = "";
		} catch (e) {
			K(t) && (h.value = mt(e));
		}
	}
	function _e() {
		return ve(!1);
	}
	function ve(e) {
		if (!q() || !i.value) return Promise.resolve();
		if (e && s.value || (v.value = !0), le) return le;
		let t = F, n = ++z;
		return le = be(t, n, e).finally(() => {
			K(t) && n === z && (le = null, v.value = !1, J());
		}), le;
	}
	async function be(n, r, a) {
		if (i.value) {
			fe();
			try {
				let c = await e.detail(i.value, W.signal);
				if (!K(n) || r !== z) return;
				s.value = c.task;
				let l = c.task.runs || [];
				if (o.value && !l.some((e) => Re(e.id, o.value))) {
					pe(), m.value = `所选运行 #${o.value} 不存在或已不可用，请选择其他运行。`;
					return;
				}
				let u = o.value || c.task.last_run_id || l.at(-1)?.id || null, d = l.some((e) => Re(e.id, u)) ? u : l.at(-1)?.id || null;
				if (d !== o.value && (pe(), o.value = d), m.value = "", o.value) {
					let e = a && Re(H, o.value), t = a && Re(ce, o.value);
					await Promise.allSettled([
						ge(n),
						me("incremental", e),
						...f.value === "logs" ? [Y("incremental", t)] : []
					]);
				}
				if (!K(n)) return;
				!de(c.task) && !ue && (ue = !0, t());
			} catch (e) {
				K(n) && (m.value = mt(e));
			}
		}
	}
	function xe(e, t, r) {
		return G(), n.value = !0, i.value = Le(e), o.value = ze(t), s.value = null, m.value = "", f.value = "events", M.value = "", p.value = r || null, ue = !1, pe(), _e();
	}
	function Se() {
		n.value = !1, G();
	}
	function Ce(e) {
		if (e = Le(e), !Re(e, o.value)) return G(), o.value = e, p.value = null, pe(), _e();
	}
	function we(e) {
		if (f.value = e, e === "logs") return Y();
	}
	function Te(e) {
		r.value !== e && (r.value = e, e ? n.value && ve(!0) : G());
	}
	return u(Se), {
		opened: n,
		taskId: i,
		runId: o,
		task: s,
		runs: N,
		selectedRun: ne,
		progress: c,
		events: l,
		logs: d,
		tab: f,
		stepFilter: p,
		error: m,
		progressError: h,
		eventsError: g,
		logsError: _,
		loading: v,
		eventsLoading: y,
		logsLoading: b,
		eventsMode: C,
		logsMode: w,
		eventsEarlier: T,
		eventsMore: E,
		logsEarlier: D,
		logsMore: O,
		logsAvailable: ee,
		logStartCursor: k,
		logSize: A,
		logUnavailableReason: te,
		logSearch: M,
		searchLogs: X,
		open: xe,
		close: Se,
		selectRun: Ce,
		selectTab: we,
		setVisible: Te,
		refresh: _e,
		loadEvents: me,
		loadLogs: Y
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
		let n = e, i = t, a = j(() => n.failure && ge(n.failure) ? n.failure : null), o = j(() => n.suppressInferredFailure && a.value ? null : n.failure), c = (e) => J(e).replace(/\s+/g, " ").trim(), l = j(() => {
			let e = a.value, t = n.execution;
			if (!n.suppressInferredFailure || !e || !t) return !1;
			let r = c(e.message), i = c(t.error_message), o = c(e.error_info?.display_code || e.error_info?.code), s = c(t.error_info?.display_code || t.error_info?.code);
			if (!(/^SYS-DIAG-/i.test(s) || /_diagnostics_missing$/.test(s)) || !o || o !== s) return !1;
			let l = c(e.error_info?.cause_summary || e.error_info?.summary), u = c(t.error_info?.cause_summary || t.error_info?.summary);
			return l && u && l !== u ? !1 : !i || !!r && i === r;
		}), u = j(() => l.value ? null : n.execution), d = j(() => !!(u.value?.error_message || u.value?.error_info)), f = j(() => (o.value?.country_failures || []).filter((e) => J(e.country).trim())), p = j(() => {
			let e = o.value;
			return e ? f.value.length && !e.error_info?.auto_refresh_at_failed ? `${f.value.length} 个国家查询失败，展开查看具体原因` : _e(e) : "";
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
		}), g = j(() => d.value ? V(u.value?.error_info, u.value?.error_message) : ""), v = j(() => {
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
				o.value ? (r(), R("strong", _t, N(x(ge)(o.value) ? "历史失败位置" : "失败位置") + "：" + N(h.value), 1)) : (r(), R("strong", vt, "执行失败")),
				D("span", null, N(p.value || g.value), 1),
				o.value && d.value && !v.value ? (r(), R("span", yt, "执行错误：" + N(g.value), 1)) : _("", !0),
				u.value?.error_info?.display_code ? (r(), R("small", bt, N(u.value.error_info.display_code), 1)) : _("", !0)
			]),
			f.value.length ? (r(), R("ul", xt, [(r(!0), R(S, null, s(f.value, (e, t) => (r(), R("li", { key: t }, N(e.country) + "：" + N(e.summary || "诊断记录不完整"), 1))), 128))])) : _("", !0),
			o.value?.event_id ? (r(), R("p", St, "关联事件 " + N(o.value.event_id), 1)) : _("", !0),
			o.value?.reconcile_required || ["request_unknown", "attention_required"].includes(x(J)(e.status)) ? (r(), R("p", Ct, "原请求证据已保留")) : _("", !0),
			D("pre", null, N(JSON.stringify(y.value, null, 2)), 1)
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
		].includes(J(e.status).toLowerCase())) ? l.value : o.value === "running" || o.value === "queued" || o.value === "pending" ? "执行中" : Me(o.value)), d = j(() => Me(o.value));
		function f(e) {
			return J(e.label).trim() || (e.task_type === "team_invite" ? "发送邀请" : e.task_type === "team_accept" ? "成员认证、接受邀请与保存" : G("task_type", e.task_type));
		}
		function p(e) {
			let t = J(e.current_stage_label).trim();
			if (t) return t;
			let n = J(e.current_stage).trim();
			return n ? G("stage", n) : "—";
		}
		function m(e) {
			if (e.duration_ms != null && Number.isFinite(Number(e.duration_ms))) return ue(e.duration_ms);
			let t = Date.parse(J(e.started_at)), n = Date.parse(J(e.completed_at));
			return Number.isFinite(t) && Number.isFinite(n) && n >= t ? ue(n - t) : "—";
		}
		function h(e) {
			let t = ve(e.error_info), n = Object.keys(t).length ? Z(t) : "", r = J(e.error_message).trim();
			return n && n !== "原因未分类" ? [n, r].filter(Boolean).join(" · ") : r;
		}
		function g(e) {
			return e.available !== !1 && e.task_id != null && e.run_id != null;
		}
		function v(e) {
			return g(e) ? Me(e.status) : "记录不可用";
		}
		function y(e) {
			e.available !== !1 && e.task_id != null && e.run_id != null && i("child", e.task_id, e.run_id);
		}
		return (e, t) => (r(), R("div", Tt, [D("div", Et, [D("strong", null, N(u.value), 1), D("small", null, "整体状态：" + N(d.value), 1)]), !a.value.length && !c.value ? (r(), R("p", Dt, "等待子任务创建")) : !a.value.length && o.value === "success" ? (r(), R("p", Ot, "本次无独立子任务")) : a.value.length ? (r(), R("ul", At, [(r(!0), R(S, null, s(a.value, (e, n) => (r(), R("li", {
			key: `${String(e.task_type || "child")}:${String(e.task_id ?? "missing-task")}:${String(e.run_id ?? "missing-run")}:${n}`,
			class: L(["tc-team-child-task", `tc-team-child-task--${g(e) ? x(K)(e.status) : "neutral"}`])
		}, [
			D("div", jt, [D("strong", null, N(f(e)), 1), D("span", Mt, [z(N(e.task_id == null ? "任务编号缺失" : `任务 #${e.task_id}`), 1), e.run_id == null ? (r(), R(S, { key: 1 }, [z(" · 运行编号缺失")], 64)) : (r(), R(S, { key: 0 }, [z(" · 运行 #" + N(e.run_id), 1)], 64))])]),
			D("span", { class: L(["tc-team-child-task__status", `tc-team-child-task__status--${g(e) ? x(K)(e.status) : "neutral"}`]) }, N(v(e)), 3),
			D("dl", Nt, [
				D("div", null, [t[0] ||= D("dt", null, "当前阶段", -1), D("dd", null, N(p(e)), 1)]),
				D("div", null, [t[1] ||= D("dt", null, "耗时", -1), D("dd", null, N(m(e)), 1)]),
				h(e) ? (r(), R("div", Pt, [t[2] ||= D("dt", null, "失败原因", -1), D("dd", null, N(h(e)), 1)])) : _("", !0)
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
		let i = e, o = n, c = j(() => i.taskType === "team_join" || ["team_member_roles", "team_member_leave"].includes(i.taskType || "") && i.progress?.outcome?.is_coordinator === !0), l = j(() => i.progress?.main_steps || []), u = j(() => X(i.progress?.main_steps)), d = j(() => {
			let e = u.value.length;
			return e <= 1 ? 1 : e === 2 ? 2 : e === 3 ? 3 : e === 4 ? 4 : e === 5 ? 5 : e === 6 ? 3 : e <= 8 ? 4 : 5;
		}), p = I(null), m = j(() => l.value.find((e) => Pe(e) === p.value)), h = I(), g = null, v = j(() => Fe(i.progress?.outcome?.child_tasks).flatMap((e) => {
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
		})), y = j(() => i.progress?.outcome?.child_tasks || []), b = j(() => y.value.some((e) => e.available === !0 && e.task_id != null && e.run_id != null)), C = j(() => {
			let e = ve(i.progress?.debug_pause);
			if (e.state === "paused") return `调试暂停 · 等待结束调试${e.paused_at ? ` · ${Be(J(e.paused_at))}` : ""}`;
			let t = i.progress?.current;
			if (!t) return "执行阶段";
			let n = t, r = l.value.find((e) => Pe(e) === J(n.step_id)), a = r ? q(r) : "", o = J(n.label || n.step_id), s = J(n.state).toLowerCase();
			if (s === "success" || s === "skipped") {
				let e = J(n.next_label);
				return e ? `当前：已完成${o} · 正在进入${e}` : `当前：已完成${o} · 正在进入下一阶段`;
			}
			let c = J(n.child_label);
			if (a && c && a !== c) return `当前：${a} · ${c}`;
			let u = c && c !== o ? ` · ${c}` : "";
			return `当前：${o || "执行中"}${u}`;
		}), w = j(() => i.progress?.source === "legacy_derived" ? "历史记录还原" : i.progress?.source === "insufficient_evidence" ? "无细分阶段记录" : "按实际执行顺序与依赖排列");
		function O(e) {
			return [
				q(e),
				ke(e),
				...Y(e),
				...Ee(e).filter((e) => e.label === "过程记录").map((e) => e.value),
				e.reason || e.message,
				"点击筛选事件和日志"
			].filter(Boolean).join(" · ");
		}
		function k(e) {
			return Pe(e) === i.filter || !!(i.filter && e.raw_stages?.includes(i.filter));
		}
		async function te(e) {
			g = document.activeElement instanceof HTMLElement ? document.activeElement : null, p.value = Pe(e), await t(), h.value?.open || h.value?.showModal();
		}
		function M() {
			h.value?.close(), p.value = null, g?.isConnected && g.focus({ preventScroll: !0 }), g = null;
		}
		function P(e) {
			let t = h.value?.querySelector(".tc-step-dialog-body");
			!t || e.ctrlKey || e.shiftKey || !e.deltaY || t.contains(e.target) || t.scrollHeight <= t.clientHeight || (e.preventDefault(), t.scrollTop += e.deltaY * (e.deltaMode === 1 ? 16 : e.deltaMode === 2 ? t.clientHeight : 1));
		}
		return a(() => [i.context, i.active], M), ee(() => h.value?.close()), (t, n) => e.progress ? (r(), R("section", Rt, [
			c.value ? (r(), E(Lt, {
				key: 0,
				children: y.value,
				"parent-status": e.progress.outcome.status,
				onChild: n[0] ||= (e, t) => o("child", e, t)
			}, null, 8, ["children", "parent-status"])) : (r(), R(S, { key: 1 }, [
				D("div", zt, [D("strong", null, N(C.value), 1), D("small", null, N(w.value), 1)]),
				u.value.length ? (r(), R("ul", {
					key: 0,
					class: "tc-progress-track",
					"data-step-count": u.value.length,
					style: T({ "--tc-step-cols": String(d.value) }),
					"aria-label": "执行阶段，排列不代表固定顺序"
				}, [(r(!0), R(S, null, s(u.value, (e) => (r(), R("li", {
					key: x(Pe)(e),
					class: L([
						"tc-step",
						`tc-step--${x(oe)(e)}`,
						{ "tc-step--selected": k(e) }
					])
				}, [D("button", {
					type: "button",
					class: "tc-step-select",
					"aria-pressed": k(e),
					title: O(e),
					onClick: (t) => o("filter", k(e) ? null : x(Pe)(e))
				}, [
					n[4] ||= D("span", {
						class: "tc-step-dot",
						"aria-hidden": "true"
					}, null, -1),
					D("strong", null, N(x(q)(e)), 1),
					D("span", Ht, [
						z(N(x(ke)(e)), 1),
						x(he)(e) == null ? _("", !0) : (r(), R("small", Ut, " · " + N(x(ue)(x(he)(e))), 1)),
						(r(!0), R(S, null, s(x(Y)(e), (e) => (r(), R("small", { key: e }, " · " + N(e), 1))), 128))
					]),
					x(be)(e, l.value).length ? (r(), R("span", Wt, [(r(!0), R(S, null, s(x(be)(e, l.value), (e) => (r(), R("em", {
						key: e,
						class: "tc-step-dep-chip"
					}, N(e), 1))), 128))])) : _("", !0)
				], 8, Vt), D("button", {
					type: "button",
					class: "tc-step-inspect",
					"aria-label": `查看${x(q)(e)}的时间、阶段事件与子步骤`,
					title: "查看阶段关系与证据",
					"aria-haspopup": "dialog",
					onClick: (t) => te(e)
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
				l.value.length ? (r(), R("details", qt, [D("summary", null, [n[6] ||= D("span", { class: "tc-flow-relations__title" }, "依赖与完整阶段记录", -1), D("span", Jt, N(l.value.length) + " 个阶段", 1)]), D("div", Yt, [D("p", Xt, N(e.progress.structure?.parallelism === "explicit" ? "并行分组来自执行记录；依赖关系单独显示。" : "已记录的阶段按首次出现时间排列；未记录的并行关系不作推断。"), 1), D("div", Zt, [(r(!0), R(S, null, s(l.value, (e) => (r(), R("div", {
					key: x(Pe)(e),
					class: "tc-flow-relation"
				}, [D("div", Qt, [D("strong", null, N(x(q)(e)), 1), D("span", $t, N(x(ke)(e)), 1)]), f(Oe, {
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
			}, N(x(G)("task_type", x(J)(e.task_type))) + " #" + N(e.task_id) + " · " + N(x(Me)(e.status)), 9, tn))), 128))])) : _("", !0),
			D("dialog", {
				ref_key: "inspector",
				ref: h,
				class: "tc-step-dialog",
				"aria-labelledby": "tc-step-title",
				onCancel: A(M, ["prevent"]),
				onClose: n[2] ||= (e) => p.value = null,
				onWheel: A(P, ["stop"]),
				onClick: n[3] ||= (e) => {
					e.target === h.value && M();
				}
			}, [D("header", null, [D("h3", nn, N(m.value ? x(q)(m.value) : "步骤详情"), 1), D("button", {
				type: "button",
				autofocus: "",
				onClick: M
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
}, Wn = ["disabled"], Gn = { class: "tc-log-toolbar" }, Kn = ["disabled"], qn = ["disabled"], Jn = ["disabled"], Yn = {
	class: "tc-log-view",
	role: "group",
	"aria-label": "日志显示方式"
}, Xn = ["aria-pressed"], Zn = ["aria-pressed"], Qn = ["href"], $n = ["href"], er = { key: 2 }, tr = {
	key: 1,
	class: "tc-detail-notice"
}, nr = {
	key: 2,
	class: "tc-detail-notice",
	role: "status"
}, rr = ["disabled"], ir = {
	key: 4,
	class: "tc-detail-notice"
}, ar = {
	key: 5,
	class: "tc-detail-empty",
	role: "status"
}, or = ["data-level"], sr = { class: "tc-event-meta" }, cr = ["data-level"], lr = { class: "tc-log-stage" }, ur = { key: 0 }, dr = {
	key: 0,
	class: "tc-log-raw"
}, fr = {
	key: 1,
	class: "tc-log-message"
}, pr = {
	key: 2,
	class: "tc-log-truncation"
}, mr = {
	key: 3,
	class: "tc-technical"
}, hr = ["disabled"], gr = {
	id: "tc-detail-panel-artifacts",
	role: "tabpanel",
	"aria-labelledby": "tc-detail-tab-artifacts",
	tabindex: "0"
}, _r = {
	key: 0,
	class: "tc-artifact"
}, vr = { key: 0 }, yr = { class: "tc-artifact-links" }, br = ["href"], xr = ["href"], Sr = ["href"], Cr = {
	key: 1,
	class: "tc-detail-empty"
}, wr = {
	key: 2,
	class: "tc-technical"
}, Tr = { class: "tc-detail-footer" }, Er = {
	key: 1,
	role: "status"
}, Dr = /* @__PURE__ */ n({
	__name: "TaskDetail",
	emits: ["close", "refresh"],
	setup(e, { expose: n, emit: i }) {
		let l = i, u = ht(void 0, () => l("refresh")), { opened: d, taskId: p, runId: m, task: h, runs: g, selectedRun: v, progress: y, events: b, logs: C, tab: T, stepFilter: O, error: k, progressError: te, eventsError: P, logsError: F, loading: B, eventsLoading: ie, logsLoading: V, eventsMode: ae, logsMode: oe, eventsEarlier: se, eventsMore: ce, logsEarlier: le, logsMore: U, logsAvailable: W, logStartCursor: de, logSize: fe, logUnavailableReason: pe, logSearch: Y } = u, he = I(), X = I(), ge = I(0), _e = I("text"), ye = I(""), be = Intl.DateTimeFormat().resolvedOptions().timeZone, xe = [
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
		], Se = j(() => y.value?.main_steps || []), Te = j(() => Se.value.find((e) => Pe(e) === O.value || !!(O.value && e.raw_stages?.includes(O.value)))), Ee = j(() => me(b.value.filter((e) => De(e, O.value, Se.value)))), Oe = j(() => C.value), ke = (e) => p.value && m.value ? re.logDownloadUrl(p.value, m.value, e, {
			stage: O.value || void 0,
			q: Y.value || void 0
		}) : "", Ae = j(() => ({
			not_configured: "此运行没有保存日志文件",
			file_missing: "日志文件已不存在，历史内容可能未采集或已被清理",
			path_rejected: "日志文件路径不可用",
			read_failed: "日志文件暂时无法读取",
			incomplete_last_line: "日志文件末尾有尚未完整保存的记录；其余完整内容可正常阅读"
		})[pe.value || ""] || "当前 Run 没有可用运行日志，可查看事件时间线"), Fe = j(() => Ee.value.map((e) => {
			let t = je(e), n = we(e.detail);
			return {
				event: e,
				state: t,
				timestamp: Be(e.created_at),
				stageLabel: e.stage_label || G("stage", e.stage),
				association: Ye(e),
				stateLabel: t ? Me(t) : "记录",
				detailJson: n ? JSON.stringify(n, null, 2) : null
			};
		})), Ie = /* @__PURE__ */ new WeakMap(), Le = 0, ze = j(() => Oe.value.map((e) => {
			Ie.has(e) || Ie.set(e, ++Le);
			let t = we(e.fields);
			return {
				item: e,
				key: Ie.get(e),
				timestamp: e.ts ? Be(e.ts) : "时间缺失",
				detailJson: t ? JSON.stringify(t, null, 2) : null,
				rawJson: JSON.stringify(e, null, 2)
			};
		})), Z = j(() => m.value ? v.value : h.value), Ve = j(() => h.value?.email_snapshot || h.value?.email || (h.value?.account_id ? `账号 #${h.value.account_id}` : h.value?.target_id || "执行记录与诊断")), He = j(() => (h.value?.resources || []).filter((e) => !m.value || Re(e.run_id, m.value))), Ue = j(() => v.value?.debug_artifacts), We = j(() => ve(v.value?.debug_pause || y.value?.debug_pause)), Ge = null, Ke = !1, qe = 0, Je = () => JSON.stringify([
			p.value,
			m.value,
			T.value,
			O.value,
			Y.value
		]);
		function Ye(e) {
			let t = ve(e.detail), n = J(e.main_step_id || t.main_step_id), r = J(e.raw_stage || t.raw_stage || e.stage), i = Se.value.filter((e) => n ? Pe(e) === n : e.raw_stages?.includes(r));
			if (i.length !== 1) {
				let t = J(e.event_id || e.id);
				if (t) {
					let e = Se.value.filter((e) => Ne(e.event_ids).includes(t));
					e.length === 1 && (i = e);
				}
			}
			if (i.length !== 1 && (r === "nested_live_check" || (r === "remote_request" || r === "reconcile") && J(t.action) === "token_refresh")) {
				let e = Se.value.find((e) => Pe(e) === "refresh_token") || Se.value.find((e) => Pe(e) === "access_token") || Se.value.find((e) => Pe(e) === "authenticate");
				if (e) return q(e);
			}
			return i.length !== 1 && (r === "queued" || J(e.event_type).startsWith("run.")) ? "运行状态" : i.length === 1 ? q(i[0]) : "未关联步骤";
		}
		function Xe() {
			d.value && (qe += 1, Ke = !1, u.close(), Ge?.isConnected && Ge.focus({ preventScroll: !0 }), Ge = null, l("close"));
		}
		function Ze() {
			he.value?.close(), Xe();
		}
		async function Qe(e, n, r) {
			d.value || (Ge = document.activeElement instanceof HTMLElement ? document.activeElement : null), ge.value = 0, u.setVisible(!document.hidden);
			let i = u.open(e, n, r);
			return await t(), !he.value?.open && d.value && he.value?.showModal(), i;
		}
		function $e(e) {
			e || (qe += 1, Ke = !1), u.setVisible(e);
		}
		function et() {
			$e(!document.hidden);
		}
		function tt(e) {
			ge.value = 0, u.selectRun(e.target.value);
		}
		async function nt(e) {
			ge.value = 0, await u.selectTab(e), await t(), X.value && (X.value.scrollTop = 0);
		}
		function rt(e) {
			if (![
				"ArrowLeft",
				"ArrowRight",
				"Home",
				"End"
			].includes(e.key)) return;
			let t = xe.findIndex((e) => e.id === T.value), n = e.key === "Home" ? 0 : e.key === "End" ? xe.length - 1 : (t + (e.key === "ArrowRight" ? 1 : -1) + xe.length) % xe.length;
			e.preventDefault(), nt(xe[n].id), e.currentTarget.querySelector(`[data-detail-tab="${xe[n].id}"]`)?.focus();
		}
		async function it(e) {
			let n = ++qe, r = Je();
			Ke = !0;
			let i = X.value?.scrollHeight || 0, a = X.value?.scrollTop || 0;
			T.value === "events" && e !== "previous" ? await u.loadEvents(e) : await u.loadLogs(e), await t(), n === qe && r === Je() && (X.value && e === "previous" ? X.value.scrollTop = a + X.value.scrollHeight - i : X.value && e !== "next" && (X.value.scrollTop = e === "tail" ? X.value.scrollHeight : 0), ge.value = 0, Ke = !1);
		}
		function at() {
			X.value && (X.value.scrollTop = X.value.scrollHeight), ge.value = 0;
		}
		function ot(e) {
			let t = X.value;
			he.value && he.value.scrollHeight > he.value.clientHeight + 1 || e.defaultPrevented || e.target instanceof Element && e.target.closest(".tc-step-dialog") || !t || e.ctrlKey || e.shiftKey || t.contains(e.target) || !e.deltaY || t.scrollHeight <= t.clientHeight || (e.preventDefault(), t.scrollTop += e.deltaY * (e.deltaMode === 1 ? 16 : e.deltaMode === 2 ? t.clientHeight : 1));
		}
		return a([b, C], async ([e, n], [r, i]) => {
			if (Ke) return;
			let a = X.value, o = !a || a.scrollTop + a.clientHeight >= a.scrollHeight - 40, s = T.value === "events" ? e.length - r.length : T.value === "logs" ? n.length - i.length : 0;
			s <= 0 || (await t(), o ? at() : ge.value += s);
		}), a([
			p,
			m,
			T,
			O,
			Y
		], () => {
			qe += 1, Ke = !1;
		}), a(Y, (e) => {
			ye.value = e;
		}), a(O, () => {
			ge.value = 0, X.value && (X.value.scrollTop = 0);
		}), c(() => {
			et(), document.addEventListener("visibilitychange", et);
		}), ee(() => {
			qe += 1, document.removeEventListener("visibilitychange", et), he.value?.close();
		}), n({
			open: Qe,
			close: Ze,
			setVisible: $e
		}), (e, t) => (r(), E(w, { to: "body" }, [D("dialog", {
			ref_key: "dialog",
			ref: he,
			class: "tc-detail-dialog",
			"aria-labelledby": "tc-detail-title",
			onCancel: A(Ze, ["prevent"]),
			onClose: Xe,
			onWheel: ot
		}, [
			D("header", on, [
				D("h2", sn, [z("任务 #" + N(x(p)) + " ", 1), x(h) ? (r(), R("span", cn, N(x(G)("task_type", x(h).task_type)), 1)) : _("", !0)]),
				D("span", {
					class: "tc-detail-target",
					title: String(Ve.value),
					tabindex: "0"
				}, N(Ve.value), 9, ln),
				Z.value ? (r(), R("div", {
					key: 0,
					class: L(["tc-detail-status", `tc-detail-status--${x(K)(Z.value.status)}`])
				}, [D("strong", null, N(x(G)("status", Z.value.status)), 1), D("span", null, "耗时 " + N(x(ue)(Z.value.duration_ms)), 1)], 2)) : _("", !0),
				x(h) ? (r(), R("label", un, [t[16] ||= D("span", null, "运行", -1), D("select", {
					value: x(m) || "",
					"aria-label": "选择执行实例",
					disabled: x(g).length < 2 && (!x(m) || !!x(v)),
					onChange: tt
				}, [x(m) && !x(v) ? (r(), R("option", {
					key: 0,
					value: x(m),
					disabled: ""
				}, "运行 #" + N(x(m)) + " 不可用", 9, fn)) : x(g).length ? _("", !0) : (r(), R("option", pn, "暂无运行")), (r(!0), R(S, null, s(x(g), (e) => (r(), R("option", {
					key: e.id,
					value: e.id
				}, "第 " + N(e.run_no || "—") + " 次 · " + N(x(G)("status", e.status)), 9, mn))), 128))], 40, dn)])) : _("", !0),
				D("div", hn, [D("button", {
					type: "button",
					class: "ui-refresh-button",
					disabled: x(B),
					onClick: t[0] ||= (...e) => x(u).refresh && x(u).refresh(...e)
				}, N(x(B) ? "刷新中…" : "刷新"), 9, gn), D("button", {
					type: "button",
					autofocus: "",
					"aria-label": "关闭任务详情",
					onClick: Ze
				}, "关闭")])
			]),
			x(k) ? (r(), R("div", _n, [
				z("读取任务失败：" + N(x(k)), 1),
				x(h) ? (r(), R("span", vn, "。保留上次已读取的记录。")) : _("", !0),
				D("button", {
					type: "button",
					disabled: x(B),
					onClick: t[1] ||= (...e) => x(u).refresh && x(u).refresh(...e)
				}, "重试", 8, yn)
			])) : _("", !0),
			x(B) && !x(h) ? (r(), R("div", bn, "正在读取任务详情…")) : _("", !0),
			x(h) ? (r(), R(S, { key: 2 }, [
				Z.value?.status === "queued" ? (r(), R("p", xn, N(x(H)(Z.value)), 1)) : _("", !0),
				We.value.state === "paused" ? (r(), R("p", Sn, [t[17] ||= z("调试暂停，等待结束调试。", -1), We.value.hold_until ? (r(), R(S, { key: 0 }, [z("保留至 " + N(x(Be)(We.value.hold_until)) + "。", 1)], 64)) : _("", !0)])) : _("", !0),
				x(y) ? _("", !0) : (r(), E(wt, {
					key: 2,
					execution: Z.value,
					status: Z.value?.status,
					onChild: Qe
				}, null, 8, ["execution", "status"])),
				f(an, {
					progress: x(y),
					"task-type": x(h)?.task_type,
					execution: Z.value,
					filter: x(O),
					active: x(d),
					context: `${x(p)}:${x(m)}`,
					onFilter: t[2] ||= (e) => O.value = e,
					onChild: Qe
				}, null, 8, [
					"progress",
					"task-type",
					"execution",
					"filter",
					"active",
					"context"
				]),
				x(te) ? (r(), R("p", Cn, [z("进度读取失败：" + N(x(te)), 1), x(y) ? (r(), R(S, { key: 0 }, [z("；保留上次快照")], 64)) : _("", !0)])) : _("", !0),
				D("div", wn, [
					D("div", {
						class: "tc-detail-tabs",
						role: "tablist",
						"aria-label": "任务详情视图",
						onKeydown: rt
					}, [(r(), R(S, null, s(xe, (e) => D("button", {
						id: `tc-detail-tab-${e.id}`,
						key: e.id,
						type: "button",
						role: "tab",
						"data-detail-tab": e.id,
						"aria-selected": x(T) === e.id,
						"aria-controls": `tc-detail-panel-${e.id}`,
						tabindex: x(T) === e.id ? 0 : -1,
						onClick: (t) => nt(e.id)
					}, N(e.label), 9, Tn)), 64))], 32),
					D("div", { class: L(["tc-detail-filter", { "is-active": !!x(O) }]) }, [D("span", null, [t[18] ||= z("当前查看：", -1), D("strong", null, N(Te.value ? x(q)(Te.value) : x(O) || "全流程"), 1)]), x(O) ? (r(), R("button", {
						key: 0,
						type: "button",
						onClick: t[3] ||= (e) => O.value = null
					}, "清除步骤筛选")) : _("", !0)], 2),
					x(T) === "artifacts" ? _("", !0) : (r(), R("div", En, [D("button", {
						type: "button",
						"aria-pressed": (x(T) === "events" ? x(ae) : x(oe)) === "start",
						disabled: x(ie) || x(V) || !x(m),
						onClick: t[4] ||= (e) => it("start")
					}, "从头加载", 8, Dn), D("button", {
						type: "button",
						"aria-pressed": (x(T) === "events" ? x(ae) : x(oe)) === "tail",
						disabled: x(ie) || x(V) || !x(m),
						onClick: t[5] ||= (e) => it("tail")
					}, "最近记录", 8, On)]))
				]),
				D("div", {
					ref_key: "scroller",
					ref: X,
					class: "tc-detail-content"
				}, [
					o(D("section", kn, [
						x(P) ? (r(), R("p", An, [z("事件读取失败：" + N(x(P)), 1), D("button", {
							type: "button",
							disabled: x(ie),
							onClick: t[6] ||= (e) => x(u).loadEvents()
						}, "重试", 8, jn)])) : _("", !0),
						x(se) ? (r(), R("p", Mn, "当前展示最近记录；更早历史可通过“从头加载”读取。")) : _("", !0),
						Ee.value.length ? _("", !0) : (r(), R("div", Nn, N(x(ie) ? "正在读取事件…" : x(O) ? "当前步骤暂无关联事件" : "此运行暂无事件"), 1)),
						(r(!0), R(S, null, s(Fe.value, (e) => (r(), R("article", {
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
								D("time", null, N(e.timestamp), 1),
								D("span", {
									class: "tc-event-level",
									"data-level": (e.event.level || "INFO").toUpperCase()
								}, N(e.event.level || "INFO"), 9, Fn),
								D("strong", In, N(e.stageLabel), 1),
								e.association ? (r(), R("span", Ln, N(e.association), 1)) : _("", !0),
								D("span", {
									class: "tc-event-state",
									"data-state": e.state || "info"
								}, N(e.stateLabel), 9, Rn),
								D("small", zn, "事件 " + N(e.event.event_id || e.event.id), 1)
							]),
							D("p", null, N(e.event.message || "—"), 1),
							e.detailJson ? (r(), R("details", Bn, [t[19] ||= D("summary", null, "技术详情", -1), D("pre", null, N(e.detailJson), 1)])) : _("", !0)
						], 2))), 128)),
						x(ce) ? (r(), R("button", {
							key: 3,
							class: "tc-load-more",
							type: "button",
							disabled: x(ie),
							onClick: t[7] ||= (e) => it("next")
						}, N(x(ie) ? "正在读取…" : "继续加载后续事件"), 9, Vn)) : _("", !0)
					], 512), [[ne, x(T) === "events"]]),
					o(D("section", Hn, [
						x(F) ? (r(), R("p", Un, [z("日志读取失败：" + N(x(F)), 1), D("button", {
							type: "button",
							disabled: x(V),
							onClick: t[8] ||= (e) => x(u).loadLogs()
						}, "重试", 8, Wn)])) : _("", !0),
						D("div", Gn, [D("form", {
							class: "tc-log-search",
							role: "search",
							onSubmit: t[11] ||= A((e) => x(u).searchLogs(ye.value), ["prevent"])
						}, [
							o(D("input", {
								"onUpdate:modelValue": t[9] ||= (e) => ye.value = e,
								type: "search",
								"aria-label": "搜索本次运行完整日志",
								maxlength: "1000",
								placeholder: "搜索本次运行全部已保存日志",
								disabled: !x(W)
							}, null, 8, Kn), [[M, ye.value]]),
							D("button", {
								type: "submit",
								disabled: x(V) || !x(W)
							}, "搜索全文", 8, qn),
							x(Y) ? (r(), R("button", {
								key: 0,
								type: "button",
								disabled: x(V),
								onClick: t[10] ||= (e) => x(u).searchLogs("")
							}, "清除搜索", 8, Jn)) : _("", !0)
						], 32), D("div", Yn, [
							D("button", {
								type: "button",
								"aria-pressed": _e.value === "text",
								onClick: t[12] ||= (e) => _e.value = "text"
							}, "文本", 8, Xn),
							D("button", {
								type: "button",
								"aria-label": "查看原始日志记录",
								"aria-pressed": _e.value === "raw",
								onClick: t[13] ||= (e) => _e.value = "raw"
							}, "原始记录", 8, Zn),
							x(W) && x(m) && !x(pe) ? (r(), R("a", {
								key: 0,
								href: ke("text"),
								download: ""
							}, "下载文本", 8, Qn)) : _("", !0),
							x(W) && x(m) && !x(pe) ? (r(), R("a", {
								key: 1,
								href: ke("jsonl"),
								download: ""
							}, "下载 JSONL", 8, $n)) : _("", !0),
							x(W) && x(pe) ? (r(), R("small", er, "末条记录保存完整后可下载")) : _("", !0)
						])]),
						x(W) ? (r(), R("p", tr, [
							z("已加载 " + N(x(C).length) + " 条", 1),
							x(fe) == null ? _("", !0) : (r(), R(S, { key: 0 }, [z(" · 文件 " + N((x(fe) / 1024).toFixed(1)) + " KB", 1)], 64)),
							x(de) == null ? _("", !0) : (r(), R(S, { key: 1 }, [z(" · 起始字节 " + N(x(de)), 1)], 64)),
							t[20] ||= z("。", -1),
							x(Y) || x(O) ? (r(), R(S, { key: 2 }, [z("当前条件覆盖本次运行全部已保存日志。")], 64)) : (r(), R(S, { key: 3 }, [z("下载可获取本次运行全部已保存内容。")], 64))
						])) : _("", !0),
						x(W) && x(pe) ? (r(), R("p", nr, N(Ae.value), 1)) : _("", !0),
						x(le) && x(de) != null ? (r(), R("button", {
							key: 3,
							class: "tc-load-more",
							type: "button",
							disabled: x(V),
							onClick: t[14] ||= (e) => it("previous")
						}, "加载更早日志", 8, rr)) : x(le) ? (r(), R("p", ir, "当前为最近记录；更早内容可从头加载。")) : _("", !0),
						Oe.value.length ? _("", !0) : (r(), R("div", ar, N(x(V) ? "正在读取运行日志…" : x(W) ? x(Y) || x(O) ? "本次运行全部已保存日志中没有匹配记录" : "此运行暂无日志" : Ae.value), 1)),
						(r(!0), R(S, null, s(ze.value, (e) => (r(), R("article", {
							key: e.key,
							class: "tc-log-line",
							"data-level": (e.item.level || "INFO").toUpperCase()
						}, [
							D("div", sr, [
								D("time", null, N(e.timestamp), 1),
								D("strong", {
									class: "tc-log-level",
									"data-level": (e.item.level || "INFO").toUpperCase()
								}, N(e.item.level || "INFO"), 9, cr),
								D("span", lr, N(e.item.stage_label || e.item.stage || "未关联步骤"), 1),
								e.item.parts && e.item.parts > 1 ? (r(), R("small", ur, "长内容 " + N(e.item.part) + "/" + N(e.item.parts), 1)) : _("", !0)
							]),
							_e.value === "raw" ? (r(), R("pre", dr, N(e.rawJson), 1)) : (r(), R("pre", fr, N(e.item.message), 1)),
							e.item.truncations?.length ? (r(), R("p", pr, "部分技术字段保存时受到大小限制，请查看原始记录中的截断说明。")) : _("", !0),
							_e.value === "text" && e.detailJson ? (r(), R("details", mr, [t[21] ||= D("summary", null, "技术详情", -1), D("pre", null, N(e.detailJson), 1)])) : _("", !0)
						], 8, or))), 128)),
						x(U) ? (r(), R("button", {
							key: 6,
							class: "tc-load-more",
							type: "button",
							disabled: x(V),
							onClick: t[15] ||= (e) => it("next")
						}, N(x(V) ? "正在读取…" : "继续加载后续日志"), 9, hr)) : _("", !0)
					], 512), [[ne, x(T) === "logs"]]),
					o(D("section", gr, [
						Ue.value?.available ? (r(), R("article", _r, [
							t[22] ||= D("h3", null, "Roxy 刷新调试", -1),
							D("p", null, N(Ue.value.state === "recording" ? "正在抓包" : "诊断已保存") + " · 请求 " + N(x(ve)(Ue.value.summary).request_count || 0) + " 条", 1),
							x(v)?.result_summary?.debug_browser_kept === !0 ? (r(), R("p", vr, "失败窗口已保留，可在 Roxy 中查看。")) : _("", !0),
							D("div", yr, [
								x(Ce)(Ue.value.har_url) ? (r(), R("a", {
									key: 0,
									href: x(Ce)(Ue.value.har_url),
									download: ""
								}, "下载 HAR", 8, br)) : _("", !0),
								x(Ce)(Ue.value.page_state_url) ? (r(), R("a", {
									key: 1,
									href: x(Ce)(Ue.value.page_state_url),
									download: ""
								}, "下载页面现场", 8, xr)) : _("", !0),
								x(Ce)(Ue.value.screenshot_url) ? (r(), R("a", {
									key: 2,
									href: x(Ce)(Ue.value.screenshot_url),
									target: "_blank",
									rel: "noopener"
								}, "查看失败截图", 8, Sr)) : _("", !0)
							])
						])) : _("", !0),
						(r(!0), R(S, null, s(He.value, (e, t) => (r(), R("article", {
							key: x(J)(e.id) || t,
							class: "tc-artifact"
						}, [
							D("h3", null, N(e.resource_type || "运行资源"), 1),
							D("p", null, N(e.provider || e.state || "—"), 1),
							D("small", null, N(x(Be)(e.acquired_at || e.created_at)), 1)
						]))), 128)),
						!Ue.value?.available && !He.value.length ? (r(), R("div", Cr, "当前 Run 没有诊断资源或产物")) : _("", !0),
						Z.value?.result_summary ? (r(), R("details", wr, [t[23] ||= D("summary", null, "执行结果字段", -1), D("pre", null, N(JSON.stringify(Z.value.result_summary, null, 2)), 1)])) : _("", !0)
					], 512), [[ne, x(T) === "artifacts"]])
				], 512),
				D("footer", Tr, [D("small", null, "时间按浏览器时区显示 · " + N(x(be)), 1), ge.value && x(T) !== "artifacts" ? (r(), R("button", {
					key: 0,
					type: "button",
					onClick: at
				}, "有 " + N(ge.value) + " 条新记录，回到底部", 1)) : x(B) || x(ie) || x(V) ? (r(), R("small", Er, "正在同步记录…")) : _("", !0)])
			], 64)) : _("", !0)
		], 544)]));
	}
});
// ../../../../../code/personal/gpt/turb-gpt-free-register/frontend/node_modules/reka-ui/dist/shared/useGraceArea.js
function Or(e, t) {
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
		}, o = Ar(a, kr(a, i.getBoundingClientRect()), 1), s = jr(t.getBoundingClientRect()), c = Nr([...o, ...s]);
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
				}, c = e.value?.contains(o) || t.value?.contains(o), l = !Mr(s, r.value), u = !!o.closest("[data-grace-area-trigger]");
				c ? a() : (l || u) && (a(), i.trigger());
			}, s = e.value?.ownerDocument;
			s?.addEventListener("pointermove", o), n(() => s?.removeEventListener("pointermove", o));
		}
	}), {
		isPointerInTransit: n,
		onPointerExit: i.on
	};
}
function kr(e, t) {
	let n = Math.abs(t.top - e.y), r = Math.abs(t.bottom - e.y), i = Math.abs(t.right - e.x), a = Math.abs(t.left - e.x);
	switch (Math.min(n, r, i, a)) {
		case a: return "left";
		case i: return "right";
		case n: return "top";
		case r: return "bottom";
		default: throw Error("unreachable");
	}
}
function Ar(e, t, n = 5) {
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
function jr(e) {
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
function Mr(e, t) {
	let { x: n, y: r } = e, i = !1;
	for (let e = 0, a = t.length - 1; e < t.length; a = e++) {
		let o = t[e].x, s = t[e].y, c = t[a].x, l = t[a].y;
		s > r != l > r && n < (c - o) * (r - s) / (l - s) + o && (i = !i);
	}
	return i;
}
function Nr(e) {
	let t = e.slice();
	return t.sort((e, t) => e.x < t.x ? -1 : e.x > t.x ? 1 : e.y < t.y ? -1 : +(e.y > t.y)), Pr(t);
}
function Pr(e) {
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
var [Fr, Ir] = /*#__PURE__*/ Ye("HoverCardRoot"), Lr = /* @__PURE__ */ n({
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
		return Ir({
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
// ../../../../../code/personal/gpt/turb-gpt-free-register/frontend/node_modules/reka-ui/dist/HoverCard/utils.js
function Rr(e) {
	return (t) => t.pointerType === "touch" ? void 0 : e();
}
function zr(e) {
	let t = [], n = document.createTreeWalker(e, NodeFilter.SHOW_ELEMENT, { acceptNode: (e) => e.tabIndex >= 0 ? NodeFilter.FILTER_ACCEPT : NodeFilter.FILTER_SKIP });
	for (; n.nextNode();) t.push(n.currentNode);
	return t;
}
// ../../../../../code/personal/gpt/turb-gpt-free-register/frontend/node_modules/reka-ui/dist/HoverCard/HoverCardContentImpl.js
var Br = /* @__PURE__ */ n({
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
		let a = e, o = n, s = Qe(a), { forwardRef: u, currentElement: p } = st(), h = Fr(), { isPointerInTransit: g, onPointerExit: _ } = Or(h.triggerElement, p);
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
			p.value && (document.addEventListener("pointerup", b), zr(p.value).forEach((e) => e.setAttribute("tabindex", "-1"))), lt(window, "scroll", (e) => {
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
}), Vr = /* @__PURE__ */ n({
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
		let n = nt(e, t), { forwardRef: a } = st(), o = Fr();
		return (t, s) => (r(), E(x(at), { present: e.forceMount || x(o).open.value }, {
			default: i(() => [f(Br, k(x(n), {
				ref: x(a),
				onPointerenter: s[0] ||= (e) => x(Rr)(x(o).onOpen)(e)
			}), {
				default: i(() => [d(t.$slots, "default")]),
				_: 3
			}, 16)]),
			_: 3
		}, 8, ["present"]));
	}
}), Hr = /* @__PURE__ */ n({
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
}), Ur = /* @__PURE__ */ n({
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
		let { forwardRef: t, currentElement: n } = st(), a = Fr();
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
				onPointerenter: c[0] ||= (e) => x(Rr)(x(a).onOpen)(e),
				onPointerleave: c[1] ||= (e) => x(Rr)(o)(e),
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
}), Wr = [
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
		types: Object.keys(Ie)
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
function Gr(e, t) {
	let n = G("task_type", e);
	return n === e && t ? t : n;
}
function Kr(e, t = [], n = "") {
	let r = new Map(e.map((e) => [e.value, e])), i = /* @__PURE__ */ new Set([
		...Object.keys(ce.task_type),
		...Object.keys(Ie),
		...r.keys(),
		...t
	]);
	i.delete("");
	let a = n.trim().toLowerCase(), o = new Set(Wr.flatMap((e) => e.types)), s = {
		key: "other",
		label: "其他类型",
		types: [...i].filter((e) => !o.has(e))
	};
	return [...Wr, s].map(({ key: e, label: t, types: n }) => ({
		key: e,
		label: t,
		options: n.filter((e) => i.has(e)).map((e) => {
			let t = r.get(e);
			return {
				value: e,
				label: Gr(e, t?.label),
				count: t?.count
			};
		}).filter((e) => `${t} ${e.label} ${e.value}`.toLowerCase().includes(a))
	})).filter((e) => e.options.length);
}
// src/features/tasks/filterDefinitions.ts
var qr = [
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
function Jr(e, t) {
	return e.fields.some((e) => !!t[e]);
}
function Yr(e, t, n) {
	if (e.kind === "date-range") {
		let e = t.created_from, n = t.created_to;
		return e && n ? `创建日期 ${e} 至 ${n}` : e ? `创建日期自 ${e}` : n ? `创建日期截至 ${n}` : "";
	}
	let r = t[e.fields[0]];
	if (!r || e.kind !== "select") return r;
	let i = e.group || "", a = n[i] || [];
	return e.key === "type" ? Xr(r).map((e) => Gr(e, a.find((t) => t.value === e)?.label)).join("、") : a.find((e) => e.value === r)?.label || r.split(",").map((e) => {
		let t = e.trim();
		return a.find((e) => e.value === t)?.label || G(i, t);
	}).join("、");
}
function Xr(e) {
	return [...new Set(e.split(",").map((e) => e.trim()).filter(Boolean))];
}
function Zr(e, t) {
	let n = { ...t };
	for (let t of e.fields) n[t] = "";
	return n;
}
// src/features/tasks/TaskTypeFilter.vue?vue&type=script&setup=true&lang.ts
var Qr = {
	key: 0,
	class: "tc-type-categories",
	role: "group",
	"aria-label": "任务分类"
}, $r = ["aria-pressed", "onClick"], ei = ["aria-label"], ti = { class: "tc-type-results" }, ni = {
	key: 0,
	role: "status"
}, ri = ["aria-label"], ii = { class: "tc-type-heading" }, ai = ["onClick"], oi = { class: "tc-type-options" }, si = ["title"], ci = ["value"], li = { class: "tc-filter-option-label" }, ui = {
	key: 0,
	class: "tc-filter-option-count"
}, di = { class: "tc-filter-footer" }, fi = { role: "status" }, pi = ["disabled"], mi = /*#__PURE__*/ F(/* @__PURE__ */ n({
	__name: "TaskTypeFilter",
	props: {
		value: {},
		facets: {}
	},
	emits: ["apply"],
	setup(e, { emit: t }) {
		let n = e, i = t, c = j(() => Xr(n.value)), l = I([]), u = I(""), d = j(() => !u.value.trim()), f = j(() => Kr(n.facets, [...c.value, ...l.value], u.value)), p = I(""), m = j(() => f.value.find((e) => e.key === p.value) || f.value[0]), h = j(() => d.value && m.value ? [m.value] : f.value);
		a(c, (e) => {
			l.value = [...e], p.value = Kr(n.facets, e).find((t) => t.options.some((t) => t.value === e[0]))?.key || "";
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
			}, null, 512), [[M, u.value]]),
			D("div", { class: L(["tc-type-body", { "is-searching": !d.value }]) }, [d.value ? (r(), R("div", Qr, [(r(!0), R(S, null, s(f.value, (e) => (r(), R("button", {
				key: e.key,
				type: "button",
				"aria-pressed": e.key === m.value?.key,
				onClick: (t) => p.value = e.key
			}, [z(N(e.label) + " ", 1), g(e.options) ? (r(), R("span", {
				key: 0,
				"aria-label": `已选 ${g(e.options)} 项`
			}, N(g(e.options)), 9, ei)) : _("", !0)], 8, $r))), 128))])) : _("", !0), D("div", ti, [h.value.length ? _("", !0) : (r(), R("p", ni, "没有匹配的任务类型")), (r(!0), R(S, null, s(h.value, (e) => (r(), R("section", {
				key: e.key,
				"aria-label": e.label
			}, [D("div", ii, [D("h3", null, N(e.label), 1), d.value ? (r(), R("button", {
				key: 0,
				class: "ui-link",
				type: "button",
				onClick: (t) => v(e.options)
			}, N(g(e.options) === e.options.length ? "取消全选本组" : "全选本组"), 9, ai)) : _("", !0)]), D("div", oi, [(r(!0), R(S, null, s(e.options, (e) => (r(), R("label", {
				key: e.value,
				class: "tc-filter-option",
				title: e.value
			}, [
				o(D("input", {
					"onUpdate:modelValue": t[1] ||= (e) => l.value = e,
					type: "checkbox",
					value: e.value
				}, null, 8, ci), [[O, l.value]]),
				D("span", li, N(e.label), 1),
				e.count == null ? _("", !0) : (r(), R("span", ui, N(e.count), 1))
			], 8, si))), 128))])], 8, ri))), 128))])], 2),
			D("div", di, [
				D("span", fi, N(l.value.length ? `已选 ${l.value.length} 种类型` : "全部类型"), 1),
				D("button", {
					type: "button",
					disabled: !l.value.length,
					onClick: t[2] ||= (e) => l.value = []
				}, "清空选择", 8, pi),
				t[4] ||= D("button", { type: "submit" }, "应用筛选", -1)
			])
		], 32));
	}
}), [["__scopeId", "data-v-760fb92d"]]), hi = {
	key: 0,
	class: "tc-filter-field"
}, gi = ["for"], _i = [
	"id",
	"value",
	"inputmode",
	"placeholder"
], vi = ["aria-label"], yi = ["aria-label"], bi = ["name", "checked"], xi = { class: "tc-filter-option-label" }, Si = [
	"name",
	"value",
	"checked",
	"onChange",
	"onClick"
], Ci = { class: "tc-filter-option-label" }, wi = {
	key: 0,
	class: "tc-filter-option-count"
}, Ti = {
	key: 1,
	class: "tc-filter-hint"
}, Ei = {
	key: 2,
	class: "tc-filter-date-range"
}, Di = { class: "tc-filter-field" }, Oi = ["for"], ki = ["id", "value"], Ai = { class: "tc-filter-field" }, ji = ["for"], Mi = ["id", "value"], Ni = { class: "tc-filter-footer" }, Pi = ["disabled"], Fi = /* @__PURE__ */ n({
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
				...Object.keys(ce[e] || {}),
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
				text: e === "status" && p[t] || r.get(t)?.label || (t.includes(",") ? Yr(n.column, {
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
			i("update:modelValue", Zr(n.column, n.modelValue)), i("done");
		}
		return (t, n) => e.column.key === "type" ? (r(), E(mi, {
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
		}, [e.column.kind === "search" ? (r(), R("div", hi, [D("label", { for: `${x(c)}-search` }, N(e.column.key === "task_id" ? "任务 ID" : e.column.label), 9, gi), D("input", {
			id: `${x(c)}-search`,
			value: d.value,
			type: "search",
			inputmode: e.column.key === "task_id" ? "numeric" : void 0,
			placeholder: e.column.placeholder,
			onInput: n[1] ||= (e) => v(u.value, e.target.value)
		}, null, 40, _i)])) : e.column.kind === "select" ? (r(), R(S, { key: 1 }, [m.value.length > 8 ? o((r(), R("input", {
			key: 0,
			"onUpdate:modelValue": n[2] ||= (e) => l.value = e,
			type: "search",
			class: "list-filter-search",
			"aria-label": `搜索${e.column.label}选项`,
			placeholder: "筛选选项...",
			autocomplete: "off"
		}, null, 8, vi)), [[M, l.value]]) : _("", !0), D("div", {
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
			}, null, 40, bi), D("span", xi, N(f[e.column.group || ""] || "全部"), 1)], 2)),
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
				}, null, 40, Si),
				D("span", Ci, N(e.text), 1),
				e.count == null ? _("", !0) : (r(), R("span", wi, N(e.count), 1))
			], 2))), 128)),
			g.value.length ? _("", !0) : (r(), R("p", Ti, "没有匹配的选项"))
		], 8, yi)], 64)) : (r(), R("div", Ei, [
			n[8] ||= D("p", { class: "tc-filter-hint" }, "按创建日期筛选任务。", -1),
			D("div", Di, [D("label", { for: `${x(c)}-from` }, "创建日期起", 8, Oi), D("input", {
				id: `${x(c)}-from`,
				value: e.modelValue.created_from,
				type: "date",
				onInput: n[5] ||= (e) => v("created_from", e.target.value)
			}, null, 40, ki)]),
			D("div", Ai, [D("label", { for: `${x(c)}-to` }, "创建日期止", 8, ji), D("input", {
				id: `${x(c)}-to`,
				value: e.modelValue.created_to,
				type: "date",
				onInput: n[6] ||= (e) => v("created_to", e.target.value)
			}, null, 40, Mi)])
		])), D("div", Ni, [D("button", {
			type: "button",
			class: "ui-link",
			disabled: !x(Jr)(e.column, e.modelValue),
			onClick: b
		}, "清除此列", 8, Pi), n[9] ||= D("button", {
			type: "submit",
			class: "ui-button"
		}, "完成", -1)])], 32));
	}
}), Ii = { class: "tc-mobile-filters" }, Li = { class: "tc-filter-column-picker" }, Ri = ["value"], zi = /* @__PURE__ */ n({
	__name: "TaskFilters",
	props: {
		modelValue: {},
		facets: {},
		open: { type: Boolean }
	},
	emits: ["update:modelValue", "update:open"],
	setup(e, { emit: t }) {
		let n = e, a = t, c = I(qr[0].key), l = j(() => qr.find((e) => e.key === c.value)), u = j(() => qr.filter((e) => Jr(e, n.modelValue)).length);
		return (t, n) => (r(), R("div", Ii, [f(He, {
			label: "任务条件",
			wide: c.value === "type",
			"trigger-label": u.value ? `筛选（${u.value}）` : "筛选",
			active: u.value > 0,
			open: e.open,
			"onUpdate:open": n[3] ||= (e) => a("update:open", e)
		}, {
			default: i(() => [D("label", Li, [n[4] ||= z("筛选列", -1), o(D("select", { "onUpdate:modelValue": n[0] ||= (e) => c.value = e }, [(r(!0), R(S, null, s(x(qr), (t) => (r(), R("option", {
				key: t.key,
				value: t.key
			}, N(t.label) + N(x(Jr)(t, e.modelValue) ? " · 已筛选" : ""), 9, Ri))), 128))], 512), [[v, c.value]])]), (r(), E(Fi, {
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
}), Bi = /* @__PURE__ */ n({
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
			active: x(Jr)(e.column, e.modelValue),
			summary: x(Yr)(e.column, e.modelValue, e.facets),
			open: e.open,
			"onUpdate:open": a[2] ||= (e) => n("update:open", e)
		}, {
			default: i(() => [f(Fi, {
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
}), Vi = /* @__PURE__ */ new Set([
	"failed",
	"attention_required",
	"request_unknown",
	"manual_reconcile",
	"password_confirmation_pending"
]), Hi = /* @__PURE__ */ new Set([
	"running",
	"waiting",
	"stopping",
	"cancelling",
	"settling"
]), Ui = /* @__PURE__ */ new Set([
	"cancelled",
	"stopped",
	"interrupted"
]), Wi = {
	email_verification_pending: "待验证或补全",
	credential_pending_confirmation: "凭证待核验"
};
function Gi(e, t, n) {
	let r = `${e === "status" ? "执行状态" : "目标状态"}：${G(e, t)}${t ? `（${t}）` : ""}`;
	return n && n !== t ? `${r} · 原始状态：${n}` : r;
}
function Ki(e) {
	return e.next_actions?.some((e) => e.action === "await_child") ? "等待子任务" : "等待中";
}
function qi(e) {
	let t = String(e.status || ""), n = String(e.target_status || ""), r = {
		label: G("status", t),
		tone: K(t),
		title: Gi("status", t, e.internal_status)
	};
	e.debug_pause ? (r.label = "已暂停", r.tone = "warning", r.secondary = "等待结束调试", r.title = `调试暂停 · ${r.title}`) : ["queued", "pending"].includes(t) ? (r.label = "排队中", r.tone = "warning", r.secondary = H(e) || void 0) : Hi.has(t) ? (r.label = "进行中", t === "waiting" && (r.secondary = H(e) || Ki(e)), ["stopping", "cancelling"].includes(t) && (r.secondary = "停止中"), t === "settling" && (r.secondary = "收尾中")) : t === "success" ? r.label = "已完成" : t === "partial_success" ? r.label = "部分完成" : Vi.has(t) ? (r.label = "失败", r.tone = "danger") : Ui.has(t) && (r.label = "已停止");
	let i = !e.debug_pause && (Vi.has(n) && Vi.has(t) || n === "completed" && t === "success" || n === "in_progress" && Hi.has(t) || n === "pending" && [
		"queued",
		"pending",
		"waiting"
	].includes(t) || n === "cancelled" && ["cancelled", "stopped"].includes(t));
	return {
		execution: r,
		target: !n || i ? null : {
			label: Wi[n] || G("target_status", n),
			tone: K(n),
			title: Gi("target_status", n, e.internal_target_status)
		}
	};
}
// src/features/tasks/resultSummary.ts
var Q = (e, t = "neutral", n) => ({
	label: e,
	...n ? { secondary: n } : {},
	tone: t
}), Ji = (e) => Array.isArray(e) ? e.map(U) : [], $ = (e) => String(e || "").toLowerCase(), Yi = /* @__PURE__ */ new Set([
	"unknown",
	"request_unknown",
	"attention_required",
	"manual_reconcile",
	"unconfirmed",
	"password_confirmation_pending",
	"credential_pending_confirmation"
]), Xi = /* @__PURE__ */ new Set([
	"failed",
	"error",
	"deactivated"
]);
function Zi(e) {
	return e.response === "not_received" || ["confirmed_failure", "unconfirmed"].includes(e.business_result) || e.local_result === "save_failed";
}
function Qi(e) {
	return Ji(e.account_promotions).some((e) => e.plan && e.kind) || [
		"plus_promo_kind",
		"plus_promo_eligible",
		"plus_trial_eligible",
		"plus_discount_eligible",
		"plus_promo_discount_percentage",
		"plus_trial_discount_percentage"
	].some((t) => e[t] != null);
}
function $i(e) {
	let t = U(e.result_summary), n = e.diagnostic_state === "ready" ? e.diagnostic : null;
	return e.status === "success" && !e.error_message && !e.error_code && !e.error_info && !Yi.has($(e.internal_status)) && !Yi.has($(t.status)) && !Xi.has($(t.status)) && ![
		"not_created",
		"email_verification_pending",
		"credential_pending_confirmation",
		"in_progress",
		"deactivated",
		"account_deactivated"
	].includes($(e.target_status)) && (!n || !n.primary && !n.issues.length && !n.actions.some(Zi));
}
function ea(e) {
	let t = U(e.result_summary), n = {
		...e,
		error_message: void 0,
		error_info: void 0,
		error_code: void 0
	};
	if (e.task_type === "plan_check") {
		let r = Array.isArray(t.plan_check_countries) && !t.plan_check_countries.length, i = r ? [] : Ji(t.plan_check_country_results).filter((e) => e.country), a = i.filter((e) => Qi(U(e.result))), o = typeof (t.current_plan_type || t.plan_type) == "string" ? String(t.current_plan_type || t.plan_type) : "", s = Qi(t) || a.length ? [W({
			...n,
			result_summary: {
				...t,
				current_plan_type: o,
				plan_check_country_results: a
			}
		})] : [
			o ? `套餐 ${o}` : "",
			...Ji(t.country_failures).map((e) => e.country && e.summary ? `${e.country}：${e.summary}` : ""),
			!r && Array.isArray(t.failed_countries) && t.failed_countries.length ? `失败国家：${t.failed_countries.map((e) => typeof e == "string" ? e : String(U(e).country || "")).filter(Boolean).join("、")}` : ""
		].filter(Boolean);
		if (i.length !== a.length && (Qi(t) || a.length)) {
			let e = oa(n, "查询失败");
			s[0] = [[
				o ? `套餐 ${o}` : "",
				e.label,
				e.secondary
			].filter(Boolean).join(" · "), ...s[0].split("\n").slice(1)].join("\n");
		}
		for (let t of i.filter((e) => !Qi(U(e.result)))) {
			let n = U(t.result), r = Object.keys(n).length > 0 && !!t.last_success_at, i = t.status !== "success" && r || ["queued", "running"].includes(String(e.status)), a = [`${String(t.country).toUpperCase()}${i ? "（历史）" : ""}`], o = n.current_plan_type || n.plan_type;
			a.push((t.status === "success" || r) && typeof o == "string" ? `套餐 ${o}` : G("status", t.status)), (t.error || t.http_status) && a.push(`本次查询${t.status === "cancelled" ? "取消" : "失败"}: ${t.error || `HTTP ${t.http_status}`}`), t.checked_at && a.push(`查询于 ${Be(t.checked_at)}`), r && i && a.push(`显示上次成功快照；上次成功查询: ${Be(t.last_success_at)}`), s.push(a.join("\n"));
		}
		return s;
	}
	if (e.task_type === "extract_link") {
		let e = $(t.extraction_status), r = $(t.payment_status);
		if (e || r || typeof t.has_link == "boolean" || t.link_type) return [W(n)];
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
		let r = n.flatMap(([e, n, r]) => typeof t[e] == "number" && Number.isSafeInteger(t[e]) && Number(t[e]) >= 0 ? [`${n} ${t[e]}${r}`] : []), i = Array.isArray(t.reasons) ? Ji(t.reasons) : Object.entries(U(t.reasons)).map(([e, t]) => ({
			code: e,
			count: t
		}));
		for (let { code: e, count: t } of i) {
			if (typeof e != "string" || !/^[a-z0-9_.-]{1,100}$/i.test(e) || typeof t != "number" || !Number.isSafeInteger(t) || t <= 0) continue;
			let n = Z({ cause_code: e });
			r.push(`${n === Z() ? e : n} ${t}`);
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
		}[$(t.inspection_outcome)];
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
	}[e]} ${t[e]}`] : []) : e.task_type === "email_change" && t.email_change_confirmed === !0 && typeof U(t.post_change_live_check).accepted == "boolean" || e.task_type === "codex_retry" && t.ok === !0 && [
		"success",
		"failed",
		"cancelled"
	].includes($(U(t.sub2api_sync).status)) || e.task_type === "codex_token_refresh" && t.ok === !0 && t.sub2_sync === "failed" ? [W(n)] : e.task_type === "sub2api_manual_upload" && t.uploaded === !0 && (e.status !== "success" || t.ok === !1) ? ["上传已完成，回写待确认"] : [];
}
function ta(e) {
	let t = ea(e), n = e.diagnostic;
	e.diagnostic_state === "ready" && n && (n.primary || n.issues.length || n.actions.some(Zi) || !$i(e)) && t.push(...[n.primary, ...n.issues].flatMap((e) => e ? [le(e.reason_code)] : []), ...ae(n));
	let r = e.error_info;
	return (r?.summary || r?.cause_summary || e.error_message) && t.push(V(r, e.error_message)), t.push(...[
		e.error_message,
		e.error_code,
		r?.display_code,
		r?.cause_display_code,
		r?.code,
		r?.cause_code
	].filter((e) => typeof e == "string" && !!e)), e.diagnostic_state === "stale" && (t.length || !$i(e)) && t.push("诊断已过期，来源已变化，待重新核对"), [...new Set(t.filter(Boolean))];
}
function na(e) {
	let t = e.error_info;
	if (!t) return !1;
	for (let e of ["cause_code", "code"]) {
		let n = $(t[e]).trim();
		if (n) {
			if (Yi.has(n) || ["unknown.unclassified", "task.pending"].includes(n) || /(?:_receipt_missing|_failure_diagnostics_missing|_evidence_missing|_unconfirmed|_request_unknown|\.confirmation|\.safety)$/.test(n)) return !1;
			if (Z({ [e]: n }) !== Z()) return !0;
		}
	}
	return !1;
}
var ra = {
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
}, ia = {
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
function aa(e, t) {
	let n = U(e.result_summary), r = $(e.status), i = $(n.extraction_status), a = $(n.payment_status);
	return ["succeeded", "success"].includes(i) || !i && n.ok === !0 && n.has_link === !0 ? ["failed", "error"].includes(a) ? Q("提链成功", "danger", "支付失败") : [
		"succeeded",
		"success",
		"paid"
	].includes(a) ? Q("提链成功", "success", "支付成功") : Yi.has(a) ? Q("提链成功", "warning", "支付待确认") : [
		"pending",
		"pending_payment",
		"processing"
	].includes(a) || n.mode === "manual_payment" && a === "not_started" ? Q("提链成功", "warning", n.mode === "manual_payment" ? "待手动支付" : "支付处理中") : [
		"cancelled",
		"stopped",
		"interrupted"
	].includes(r) ? Q("提链成功", "warning", "后续已中断") : Yi.has(r) || Yi.has($(e.internal_status)) ? Q("提链成功", "warning", "后续待确认") : ["failed", "partial_success"].includes(r) ? Q("提链成功", "danger", "后续失败") : Q("提链成功", "success") : Xi.has(i) || na(e) ? Q(t, "danger") : Yi.has(i) ? Q("提链待确认", "warning") : ["pending", "queued"].includes(i) ? Q("等待提链", "warning") : i === "running" ? Q("提链中", "active") : r === "cancelled" ? Q("已取消") : ["stopped", "interrupted"].includes(r) ? Q("执行已中断", "warning") : Yi.has(r) || Yi.has($(e.internal_status)) ? Q("提链待确认", "warning") : e.error_message || e.error_info || n.ok === !1 || r === "failed" ? Q(t, "danger") : n.ok === !0 ? Q("提链流程完成", "success") : Q("提链结果缺失", "warning");
}
function oa(e, t) {
	let n = U(e.result_summary), r = $(e.status), i = Array.isArray(n.plan_check_countries) && n.plan_check_countries.length === 0, a = i ? [] : Ji(n.plan_check_country_results).filter((e) => e.country), o = a.length ? a.filter((e) => e.status === "success").length : Number(n.country_success_count || 0), s = a.length ? a.filter((e) => ["failed", "cancelled"].includes($(e.status))).length : !i && Array.isArray(n.failed_countries) ? n.failed_countries.length : 0, c = a.length || (i ? 0 : Number(n.country_total_count || 0)), l = a.length ? a.flatMap((e) => {
		let t = e.status === "success", n = U(e.result);
		return !t && !e.last_success_at ? [] : Ji(n.account_promotions).map((e) => ({
			...e,
			stale: !t || e.stale === !0
		}));
	}) : Ji(n.account_promotions), u = l.some((e) => e.stale === !0) || a.some((e) => e.status !== "success" && e.last_success_at && Object.keys(U(e.result)).length > 0);
	if (s > 0 && o > 0 || !i && n.plan_check_partial === !0) return Q("部分失败", "warning", u ? "含历史数据" : void 0);
	if (c > 0 && s >= c) return u ? Q("查询失败", "danger", "含历史数据") : Q(t, "danger");
	if (na(e)) return Q(t, "danger");
	if (Yi.has(r) || Yi.has($(e.internal_status)) || Yi.has($(n.status))) return Q("查询待确认", "warning", u ? "含历史数据" : void 0);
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
	let n = pe(e);
	if (n) return n;
	let r = U(e.result_summary), i = $(e.status), a = e.task_type, o = t && [...t].length <= 10 ? t : "执行异常";
	if (e.debug_pause) return Q("调试已暂停", "warning");
	if (["queued", "pending"].includes(i)) {
		let t = e.admission_wait_reasons?.[0]?.code || e.admission_wait_reason || "";
		return Q(ra[String(t)] || "等待执行", "warning");
	}
	if (i === "waiting") {
		let t = e.admission_wait_reasons?.[0]?.code || e.admission_wait_reason || "";
		return Q(ra[String(t)] || Ki(e), "warning");
	}
	if (i === "running") return Q("执行中", "active");
	if (["stopping", "cancelling"].includes(i)) return Q("正在停止", "warning");
	if (i === "settling") return Q("正在收尾", "active");
	if (a === "extract_link") return aa(e, o);
	if (a === "email_change" && r.email_change_confirmed === !0) return Q("邮箱已换绑", "success", U(r.post_change_live_check).accepted ? "刷新已排队" : "刷新待处理");
	if (a === "codex_retry" && r.ok === !0) {
		let e = $(U(r.sub2api_sync).status);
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
	if (a === "plan_check") return oa(e, o);
	if (i === "cancelled") return Q("已取消");
	if (["stopped", "interrupted"].includes(i)) return Q("执行已中断", "warning");
	if (na(e)) return Q(o, "danger");
	if (Yi.has(i) || Yi.has($(e.internal_status)) || Yi.has($(r.status))) return Q("结果待确认", "warning");
	if (["deactivated", "account_deactivated"].includes($(e.target_status)) || i === "deactivated") return Q("账号已停用", "danger");
	let s = a === "sub2api_scan" || a === "c2a_scan";
	if (e.error_message || e.error_info || Xi.has(i) || !s && r.ok === !1) return Q(o, "danger");
	if (i === "partial_success") return Q("部分完成", "warning");
	if (s) return i === "success" ? Q(a === "c2a_scan" && r.continuation_only === !0 ? "接续检查完成" : ia[a], "success") : Q("扫描未完成", "warning");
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
	return a === "deactivation_mail" && typeof r.detected == "boolean" ? Q(r.detected ? "发现封号邮件" : "未见封号邮件", r.detected ? "warning" : "neutral") : a === "live_check" && r.ok === !0 ? Q("账号正常", "success") : a === "token_refresh" && r.ok === !0 ? Q("令牌已刷新", "success") : a === "account_inspection_batch" && Number(r.failed_count) > 0 ? Q("巡检已完成", "warning", "存在失败") : i === "success" || r.ok === !0 ? Q(ia[a] || "任务已完成", "success") : Q("结果未记录");
}
function ca(e, t = "执行异常") {
	let n = $i(e), r = sa(e.diagnostic_state === "stale" && n ? {
		...e,
		diagnostic_state: "legacy",
		diagnostic: null
	} : e, t);
	return n && r.tone === "success" && !ea(e).length ? Q("成功", "success") : r;
}
// src/features/tasks/TaskResultCell.vue?vue&type=script&setup=true&lang.ts
var la = ["aria-describedby"], ua = /*#__PURE__*/ F(/* @__PURE__ */ n({
	__name: "TaskResultCell",
	props: { task: {} },
	setup(e) {
		let t = e, n = h(), a = j(() => ca(t.task, Z(t.task.error_info))), o = j(() => ta(t.task));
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
		return (e, t) => o.value.length ? (r(), E(x(Lr), {
			key: 0,
			"open-delay": 150,
			"close-delay": 150,
			"enable-touch": ""
		}, {
			default: i(({ open: e }) => [f(x(Ur), { "as-child": "" }, {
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
				])], 40, la)]),
				_: 2
			}, 1024), f(x(Hr), null, {
				default: i(() => [f(x(Vr), {
					id: x(n),
					class: "tc-result-popover list-result-details",
					role: "tooltip",
					side: "top",
					align: "start",
					"side-offset": 6,
					"collision-padding": 12,
					"hide-when-detached": ""
				}, {
					default: i(() => [(r(!0), R(S, null, s(o.value, (e, t) => (r(), R("p", { key: t }, N(e), 1))), 128))]),
					_: 1
				}, 8, ["id"])]),
				_: 1
			})]),
			_: 1
		})) : (r(), E(Ve, {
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
			...qi(e)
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
			return xe(e) || e.current_stage_label || G("stage", e.current_stage);
		}
		function w(e) {
			return [
				e.current_stage_label || G("stage", e.current_stage),
				xe(e),
				ue(e.duration_ms)
			].filter(Boolean).join(" · ");
		}
		function O(e) {
			return String(e.bulk_batch_id || U(e.bulk_context).batch_id || "");
		}
		function ee(e) {
			return String(e.bulk_round_id || U(e.bulk_context).round_id || "");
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
			}, null, 40, pa)) : (r(), R(S, { key: 1 }, [i < d.length - 1 && x(qr)[i - 1] ? (r(), E(Bi, {
				key: 0,
				column: x(qr)[i - 1],
				"model-value": e.filters,
				facets: e.facets,
				open: e.openFilter === x(qr)[i - 1].key,
				"onUpdate:modelValue": n[1] ||= (e) => o("update:filters", e),
				"onUpdate:open": (e) => o("update:openFilter", e ? x(qr)[i - 1].key : null)
			}, null, 8, [
				"column",
				"model-value",
				"facets",
				"open",
				"onUpdate:open"
			])) : (r(), R(S, { key: 1 }, [z(N(t), 1)], 64)), i < d.length - 1 ? (r(), E(Ge, {
				key: 2,
				label: t,
				onStart: (e) => x(h)(i, e),
				onNudge: (e) => x(g)(i, e)
			}, null, 8, [
				"label",
				"onStart",
				"onNudge"
			])) : _("", !0)], 64))], 10, fa)), 64))])]),
			D("tbody", null, [(r(!0), R(S, null, s(u.value, ({ task: t, execution: n, target: a }) => (r(), R("tr", {
				key: t.id,
				class: L({ "is-selected": e.selected.has(t.id) })
			}, [
				D("td", ma, [D("input", {
					type: "checkbox",
					checked: e.selected.has(t.id),
					"aria-label": `选择任务 #${t.id}`,
					onChange: (e) => o("select", t.id, e.target.checked)
				}, null, 40, ha)]),
				D("td", ga, [D("button", {
					type: "button",
					class: "ui-link tc-task-id",
					onClick: (e) => o("detail", t.id)
				}, "#" + N(t.id), 9, _a)]),
				D("td", va, [f(Ve, { text: x(G)("task_type", t.task_type) }, null, 8, ["text"])]),
				D("td", ya, [y(t) || b(t) ? (r(), E(Ve, {
					key: 0,
					text: y(t) || "—",
					secondary: b(t) || void 0
				}, {
					default: i(() => [y(t) ? (r(), R("strong", ba, N(y(t)), 1)) : (r(), R("span", xa, "—"))]),
					_: 2
				}, 1032, ["text", "secondary"])) : (r(), R("span", Sa, "—"))]),
				D("td", Ca, [D("span", {
					class: L(["ui-badge tc-badge", `ui-badge--${n.tone}`]),
					title: n.title
				}, N(n.label), 11, wa), n.secondary ? (r(), R("span", {
					key: 0,
					class: "tc-subline tc-cell-line",
					title: n.secondary
				}, N(n.secondary), 9, Ta)) : _("", !0)]),
				D("td", Ea, [a ? (r(), R("span", {
					key: 0,
					class: L(["ui-badge tc-badge", `ui-badge--${a.tone}`]),
					title: a.title
				}, N(a.label), 11, Da)) : (r(), R("span", Oa, "—"))]),
				D("td", ka, [f(Ve, {
					text: t.batch_title || t.batch_uuid || (O(t) ? "查看批次" : "单任务"),
					secondary: x(G)("trigger", t.trigger)
				}, {
					default: i(() => [O(t) ? (r(), R("button", {
						key: 0,
						type: "button",
						class: "ui-link",
						onClick: (e) => o("batch", O(t), ee(t))
					}, N(t.batch_title || t.batch_uuid || "查看批次"), 9, Aa)) : (r(), R(S, { key: 1 }, [z(N(t.batch_title || t.batch_uuid || "单任务"), 1)], 64))]),
					_: 2
				}, 1032, ["text", "secondary"])]),
				D("td", ja, [f(Ve, {
					text: `${t.run_count || 0} 次`,
					secondary: `最近 #${t.last_run_no || "—"}`
				}, null, 8, ["text", "secondary"])]),
				D("td", Ma, [f(Ve, {
					text: C(t),
					secondary: x(ue)(t.duration_ms),
					title: w(t),
					tone: x(xe)(t) ? "danger" : "neutral"
				}, null, 8, [
					"text",
					"secondary",
					"title",
					"tone"
				])]),
				D("td", Na, [f(Ve, {
					text: x(Be)(t.created_at),
					secondary: x(Be)(t.completed_at)
				}, null, 8, ["text", "secondary"])]),
				D("td", Pa, [f(ua, { task: t }, null, 8, ["task"])]),
				D("td", Fa, [D("div", Ia, [
					D("button", {
						type: "button",
						class: "ui-link",
						onClick: (e) => o("detail", t.id)
					}, "详情", 8, La),
					x(se)(t) ? (r(), R("button", {
						key: 0,
						type: "button",
						class: "ui-link",
						disabled: e.busy,
						onClick: (e) => o("action", t, "retry")
					}, "重跑", 8, Ra)) : _("", !0),
					x(fe)(t) ? (r(), R("button", {
						key: 1,
						type: "button",
						class: "ui-link ui-link--danger",
						disabled: e.busy,
						onClick: (e) => o("action", t, "terminate")
					}, N(t.status === "queued" ? "取消" : "终止"), 9, za)) : _("", !0),
					x(de)(t) ? _("", !0) : (r(), R("button", {
						key: 2,
						type: "button",
						class: "ui-link ui-link--danger",
						disabled: e.busy,
						onClick: (e) => o("action", t, "delete")
					}, "删除", 8, Ba))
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
		], 4)], 8, da));
	}
});
// src/features/tasks/useTaskList.ts
function Ha() {
	let n = e(B()), r = I(1), i = I(20), o = I(0), s = I([]), c = I({}), l = I(/* @__PURE__ */ new Set()), d = I(!1), f = I(""), p = I(!1), m = j(() => Math.max(1, Math.ceil(o.value / i.value))), h = 0, g = null, _, v, y = 0, b = 0, x = "", S = "", C = "", w = !1, T = /* @__PURE__ */ new Set([
		"task_id",
		"target",
		"batch",
		"result"
	]), E, D = () => JSON.stringify({ ...n }), O = (e = D()) => w && (x !== e || Date.now() - b >= 3e4);
	function ee(e = 0, n = !1) {
		clearTimeout(v);
		let r = ++y, i = () => {
			r === y && p.value && !document.hidden && A({ background: n });
		};
		e ? v = setTimeout(i, e) : t(i);
	}
	let k = () => {
		clearTimeout(_), p.value && !document.hidden && (_ = setTimeout(() => void A({ background: !0 }), 5e3));
	};
	async function A(e = {}) {
		clearTimeout(_), clearTimeout(v), ++y;
		let t = {
			...n,
			page: r.value,
			page_size: i.value
		}, a = JSON.stringify(t), u = D(), p = !!(e.metadata || O(u)), w = ++h;
		g?.abort(), g = new AbortController(), d.value = !e.background || C !== a;
		try {
			let e = await re.list({
				...t,
				include_facets: +!!p,
				include_batches: 0
			}, g.signal);
			if (w !== h) return;
			if (o.value = Number(e.total || 0), r.value > m.value) {
				r.value = m.value;
				return;
			}
			let n = a + (e.revision || JSON.stringify(e.items));
			if (S !== n) {
				s.value = e.items || [], S = n;
				let t = new Set(s.value.map((e) => e.id));
				l.value = new Set([...l.value].filter((e) => t.has(e)));
			}
			e.facets && (c.value = e.facets), p && (b = Date.now(), x = u), C = a, f.value = "";
		} catch (e) {
			w === h && !pt(e) && (f.value = e instanceof Error ? e.message : "任务列表加载失败");
		} finally {
			w === h && (d.value = !1, g = null, !p && O() ? ee(0, !0) : k());
		}
	}
	function te(e) {
		e !== p.value && (p.value = e, clearTimeout(_), clearTimeout(v), e && !document.hidden ? ee(0, !0) : (++y, g?.abort(), ++h, d.value = !1));
	}
	function M(e) {
		e !== w && (w = e, !g && O() && p.value && !document.hidden && ee(0, !0));
	}
	function N(e, t = !0) {
		Object.assign(n, t ? {
			...B(),
			...e
		} : e), r.value = 1, l.value = /* @__PURE__ */ new Set();
	}
	function P(e, t) {
		let n = new Set(l.value);
		t ? n.add(e) : n.delete(e), l.value = n;
	}
	function ne(e) {
		l.value = new Set(e ? s.value.map((e) => e.id) : []);
	}
	a(() => ({
		...n,
		page: r.value,
		page_size: i.value
	}), (e, t) => {
		l.value = /* @__PURE__ */ new Set(), clearTimeout(_);
		let i = Object.keys(n).filter((n) => e[n] !== t[n]);
		if (i.length && (c.value = {}, x = "", E = i.every((e) => T.has(e)) && e.page_size === t.page_size ? 260 : 0, r.value !== 1)) {
			r.value = 1;
			return;
		}
		let a = E ?? 0;
		E = void 0, ++h, g?.abort(), ee(a);
	});
	let F = () => {
		clearTimeout(_), document.hidden ? (++y, clearTimeout(v), g?.abort(), ++h, d.value = !1) : p.value && ee(0, !0);
	};
	return document.addEventListener("visibilitychange", F), u(() => {
		++h, ++y, g?.abort(), clearTimeout(_), clearTimeout(v), document.removeEventListener("visibilitychange", F);
	}), {
		filters: n,
		page: r,
		size: i,
		pages: m,
		total: o,
		items: s,
		facets: c,
		selected: l,
		loading: d,
		error: f,
		visible: p,
		refresh: A,
		setVisible: te,
		setFacetsVisible: M,
		applyFilters: N,
		toggle: P,
		togglePage: ne
	};
}
// src/features/tasks/TaskCenter.vue?vue&type=script&setup=true&lang.ts
var Ua = {
	class: "tc-root",
	"aria-label": "统一任务中心"
}, Wa = { class: "ui-list tc-workspace" }, Ga = {
	class: "ui-list-count tc-count",
	role: "status"
}, Ka = {
	class: "tc-target-search",
	role: "search"
}, qa = ["value", "onKeydown"], Ja = {
	key: 0,
	class: "tc-selection",
	role: "status"
}, Ya = {
	key: 1,
	class: "tc-bulk-actions",
	role: "group",
	"aria-label": "选中任务批量操作"
}, Xa = ["disabled", "onClick"], Za = ["disabled"], Qa = ["role"], $a = {
	key: 1,
	class: "tc-skipped-feedback"
}, eo = /* @__PURE__ */ n({
	__name: "TaskCenter",
	props: { notify: { type: Function } },
	emits: ["batch", "changed"],
	setup(e, { expose: n, emit: c }) {
		let l = e, u = c, d = Ha(), { filters: p, page: m, size: h, pages: v, total: y, items: C, facets: w, selected: T, loading: E, error: O, visible: k } = d, te = I(null), M = I(null), P = I(!1), F = I(null), z = I(null), B = I(p.target || ""), V;
		a(() => p.target, (e) => {
			clearTimeout(V), B.value = e || "";
		}), ee(() => clearTimeout(V)), a(F, (e) => {
			d.setFacetsVisible(e === "mobile" || qr.some((t) => t.key === e && t.kind === "select"));
		});
		let ae = j(() => qr.filter((e) => Jr(e, p))), oe = j(() => !!p.team_id), se = j(() => {
			let e = ae.value.map((e) => {
				let t = `${e.label}：${Yr(e, p, w.value)}`, n = e.key === "type" ? Xr(p.type).length : 0;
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
		}), H = I([]), ce = j(() => C.value.filter((e) => T.value.has(e.id))), le = j(() => Object.fromEntries([
			"retry",
			"cancel",
			"terminate",
			"delete"
		].map((e) => [e, ce.value.filter((t) => Se(t, e)).length]))), W = {
			retry: "重跑",
			cancel: "取消排队",
			terminate: "终止运行",
			delete: "删除"
		};
		function ue(e) {
			Object.assign(p, e);
		}
		function fe(e) {
			clearTimeout(V);
			let t = e.trim();
			t !== (p.target || "") && ue({
				...p,
				target: t
			});
		}
		function G(e) {
			B.value = e, clearTimeout(V), V = setTimeout(() => fe(e), 250);
		}
		function K() {
			clearTimeout(V), B.value = "", fe(""), z.value?.focus();
		}
		function q(e) {
			if (e === "team_id") {
				ue({
					...p,
					team_id: ""
				});
				return;
			}
			let t = qr.find((t) => t.key === e);
			t && ue(Zr(t, p));
		}
		function J() {
			p.team_id && window.TeamsPage?.navigate?.({
				view: "detail",
				team_id: p.team_id,
				section: "invitations"
			});
		}
		function pe(e, t, n) {
			te.value?.open(e, t, n);
		}
		async function me(e = {}) {
			e.filters && (e.taskId || te.value?.close?.(), d.applyFilters(e.filters)), e.taskId && (await t(), pe(e.taskId, e.runId, e.stepId));
		}
		function Y(e) {
			e || (F.value = null), d.setVisible(e);
		}
		function he() {
			te.value?.close();
		}
		async function X(e = {}) {
			k.value && await d.refresh(e);
		}
		function ge() {
			X(), u("changed");
		}
		async function _e(e, t) {
			if (!P.value && !(t === "delete" && de(e))) {
				if (t !== "retry") {
					let n = t === "delete" ? `确定删除任务 #${e.id}？\n\n任务会从任务中心隐藏，历史审计记录仍会保留。` : e.status === "queued" ? `确定取消排队中的任务 #${e.id}？` : `确定终止任务 #${e.id}？\n\n任务会立即收口，已发出的远端请求证据会保留。`;
					if (!window.confirm(n)) return;
				}
				P.value = !0, H.value = [];
				try {
					let n = await re.action(e.id, t), r = U(n.data || n), i = t === "retry" ? r.round_id || r.bulk_round_id ? "重跑已受理，已创建所属批次的新轮次" : "任务已重新入队" : t === "delete" ? "任务已删除" : n.state === "cancelled" ? "任务已取消" : "任务已终止，原请求证据已保留";
					ft(i, void 0, l.notify), T.value.delete(e.id), await X(), u("changed");
				} catch (e) {
					ft(`${W[t]}失败：${e instanceof Error ? e.message : String(e)}`, void 0, l.notify);
				} finally {
					P.value = !1;
				}
			}
		}
		async function ve(e) {
			if (P.value) return;
			let t = ce.value.filter((t) => Se(t, e));
			if (!t.length) return;
			let n = e === "retry" ? "原任务记录和运行日志会保留，废号或无重跑来源的任务会跳过。" : e === "cancel" ? "只取消尚未开始的排队任务。" : e === "delete" ? "任务会从任务中心隐藏，历史审计记录仍会保留。" : "运行中的任务会立即收口，已发出的远端请求证据会保留。";
			if (window.confirm(`确定${W[e]}选中的 ${t.length} 个任务吗？\n\n${n}`)) {
				P.value = !0, H.value = [];
				try {
					let n = t.map((e) => e.id), r = e === "terminate" ? await re.bulk(e, n, { onAccepted: (e) => {
						ft(`终止请求已受理，正在等待结果（命令 ${e.command_id}）`, void 0, l.notify);
					} }) : await re.bulk(e, n), i = Array.isArray(r.accepted) ? r.accepted : [];
					H.value = (r.skipped || []).map((e) => ({
						id: e.task_id,
						message: e.error || e.message || "操作未接受"
					}));
					let a = Number(r.accepted_count ?? i.length), o = "";
					if (e === "cancel") {
						let e = i.filter((e) => e.state === "cancelled").length, t = i.filter((e) => e.state === "cancelling").length;
						o = `已取消 ${e} 个，取消中 ${t} 个${a - e - t > 0 ? `，已受理 ${a - e - t} 个` : ""}`;
					} else o = `已${W[e]} ${a} 个`;
					let s = new Set(i.map((e) => String(e.task_id)));
					T.value = new Set([...T.value].filter((e) => !s.has(String(e)))), H.value.length && (o += `，跳过 ${H.value.length} 个`), ft(o, void 0, l.notify), await X(), u("changed");
				} catch (t) {
					ft(t instanceof ie ? t.message : `${W[e]}失败：${t instanceof Error ? t.message : String(t)}`, void 0, l.notify);
				} finally {
					P.value = !1;
				}
			}
		}
		return n({
			open: me,
			refresh: X,
			closeDetail: he,
			setVisible: Y
		}), (e, t) => (r(), R(S, null, [o(D("section", Ua, [D("div", Wa, [
			f(dt, { filtered: ae.value.length > 0 || oe.value }, {
				actions: i(() => [
					x(p).team_id ? (r(), R("button", {
						key: 0,
						type: "button",
						class: "ui-button",
						onClick: J
					}, "返回该 Team")) : _("", !0),
					f(zi, {
						"model-value": x(p),
						facets: x(w),
						open: F.value === "mobile",
						"onUpdate:modelValue": ue,
						"onUpdate:open": t[2] ||= (e) => F.value = e ? "mobile" : null
					}, null, 8, [
						"model-value",
						"facets",
						"open"
					]),
					ae.value.length || oe.value ? (r(), R("button", {
						key: 1,
						type: "button",
						class: "ui-link",
						onClick: t[3] ||= (e) => x(d).applyFilters({})
					}, "清除筛选")) : _("", !0),
					D("button", {
						type: "button",
						class: "ui-link",
						onClick: t[4] ||= (e) => M.value?.resetColumns()
					}, "恢复列宽"),
					D("button", {
						id: "btnRefreshTasksV2",
						type: "button",
						class: "ui-button ui-refresh-button",
						disabled: x(E),
						onClick: t[5] ||= (e) => x(d).refresh()
					}, N(x(E) ? "刷新中…" : "刷新"), 9, Za)
				]),
				default: i(() => [
					D("span", Ga, N(x(y).toLocaleString()) + " 个任务", 1),
					D("div", Ka, [D("input", {
						ref_key: "targetInput",
						ref: z,
						type: "search",
						value: B.value,
						placeholder: "搜索目标邮箱 / 账号...",
						"aria-label": "搜索任务目标",
						autocomplete: "off",
						onInput: t[0] ||= (e) => G(e.target.value),
						onKeydown: [t[1] ||= b(A((e) => fe(B.value), ["prevent"]), ["enter"]), b(A(K, ["prevent"]), ["esc"])]
					}, null, 40, qa), B.value ? (r(), R("button", {
						key: 0,
						type: "button",
						class: "tc-target-search__clear",
						"aria-label": "清空目标搜索",
						title: "清空目标搜索",
						onClick: K
					}, "×")) : _("", !0)]),
					ce.value.length ? (r(), R("span", Ja, "已选 " + N(ce.value.length) + " 项", 1)) : _("", !0),
					ce.value.length ? (r(), R("div", Ya, [(r(), R(S, null, s([
						"retry",
						"cancel",
						"terminate",
						"delete"
					], (e) => D("button", {
						key: e,
						type: "button",
						class: L(["ui-button", { "ui-button--danger": e === "delete" || e === "terminate" }]),
						disabled: P.value || !le.value[e],
						onClick: (t) => ve(e)
					}, N(W[e]) + N(le.value[e] ? `（${le.value[e]}）` : ""), 11, Xa)), 64))])) : _("", !0),
					f(Ue, {
						items: se.value,
						onRemove: q
					}, null, 8, ["items"])
				]),
				_: 1
			}, 8, ["filtered"]),
			x(O) && x(C).length || H.value.length ? (r(), R("div", {
				key: 0,
				class: L(["ui-list-feedback tc-feedback", { "is-error": x(O) && x(C).length }]),
				role: x(O) && x(C).length ? "alert" : "status"
			}, [x(O) && x(C).length ? (r(), R(S, { key: 0 }, [D("span", null, N(x(O)), 1), D("button", {
				type: "button",
				class: "ui-link",
				onClick: t[6] ||= (e) => x(d).refresh()
			}, "重试")], 64)) : _("", !0), H.value.length ? (r(), R("div", $a, [D("details", null, [t[13] ||= D("summary", null, "查看跳过原因", -1), D("ul", null, [(r(!0), R(S, null, s(H.value, (e) => (r(), R("li", { key: e.id }, "#" + N(e.id) + "：" + N(e.message), 1))), 128))])]), D("button", {
				type: "button",
				class: "ui-link tc-feedback-dismiss",
				"aria-label": "关闭跳过原因",
				onClick: t[7] ||= (e) => H.value = []
			}, "关闭")])) : _("", !0)], 10, Qa)) : _("", !0),
			f(Va, {
				ref_key: "table",
				ref: M,
				filters: x(p),
				facets: x(w),
				"open-filter": F.value,
				"onUpdate:openFilter": t[8] ||= (e) => F.value = e,
				"onUpdate:filters": ue,
				items: x(C),
				selected: x(T),
				loading: x(E),
				error: x(O),
				busy: P.value,
				onSelect: x(d).toggle,
				onSelectPage: x(d).togglePage,
				onDetail: pe,
				onAction: _e,
				onBatch: t[9] ||= (e, t) => u("batch", e, t),
				onRetry: t[10] ||= (e) => x(d).refresh()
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
				"onUpdate:page": t[11] ||= (e) => g(m) ? m.value = e : null,
				size: x(h),
				"onUpdate:size": t[12] ||= (e) => g(h) ? h.value = e : null,
				pages: x(v),
				total: x(y),
				busy: x(E)
			}, null, 8, [
				"page",
				"size",
				"pages",
				"total",
				"busy"
			])
		])], 512), [[ne, x(k)]]), f(Dr, {
			ref_key: "detail",
			ref: te,
			onRefresh: ge
		}, null, 512)], 64));
	}
});
// src/main.ts
function to(e, t = {}) {
	return te(eo, t).mount(e);
}
export { to as mountTaskCenter };
