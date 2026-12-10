import { $ as e, A as t, C as n, F as r, G as i, H as a, K as o, L as s, M as c, N as l, Q as u, R as d, S as f, T as p, U as m, V as h, _ as g, a as _, c as v, d as y, dt as b, f as x, ft as S, g as C, h as w, i as ee, it as T, j as E, k as D, l as O, lt as k, m as A, mt as j, n as M, o as te, ot as N, pt as ne, s as re, t as P, tt as F, v as I, x as L } from "./_plugin-vue_export-helper-DEroNXrJ.js";
import { A as R, B as z, C as B, D as V, E as ie, F as ae, H, I as U, L as oe, M as W, N as se, O as ce, P as G, R as le, S as K, T as q, V as J, _ as ue, a as de, b as fe, c as pe, d as Y, f as me, g as he, h as X, i as ge, j as _e, k as ve, l as ye, m as be, n as xe, o as Se, p as Ce, r as we, s as Te, t as Ee, u as De, v as Oe, w as ke, x as Ae, y as je, z as Me } from "./DiagnosticPanel-CCgEiDfn.js";
import { n as Ne } from "./time-DOD6oyhP.js";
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
// src/features/tasks/detail/useTaskDetail.ts
var pt = (e) => e instanceof Error ? e.message : "读取失败，请重试";
function mt(e = Pe, t = () => {}) {
	let n = F(!1), r = F(!0), i = F(null), o = F(null), s = T(null), c = T(null), l = T([]), d = T([]), f = F("events"), p = F(null), m = F(""), h = F(""), g = F(""), _ = F(""), v = F(!1), y = F(!1), b = F(!1), x = F(null), S = F(null), C = F("tail"), w = F("tail"), ee = F(!1), E = F(!1), D = F(!1), O = F(!1), k = F(!0), j = F(null), M = F(null), te = F(null), N = F(""), ne = A(() => s.value?.runs || []), re = A(() => ne.value.find((e) => Le(e.id, o.value))), P = 0, I = 0, L = 0, R = 0, z = !1, B = !1, V = !1, ie = !1, ae = null, H = null, U = null, oe = null, W = null, ce, G = new AbortController(), le = !1;
	function K() {
		ce !== void 0 && clearTimeout(ce), ce = void 0;
	}
	function q() {
		P += 1, G.abort(), G = new AbortController(), W = null, z = B = !1, V = ie = !1, ae = H = null, v.value = y.value = b.value = !1, K();
	}
	let J = (e) => e === P && n.value, ue = () => n.value && r.value && !!i.value;
	function de() {
		K(), ue() && (!s.value || se(s.value)) && (ce = setTimeout(() => void ve(!0), 2e3));
	}
	function fe() {
		I += 1, L += 1, z = B = !1, V = ie = !1, ae = H = null, U = oe = null, y.value = b.value = !1, c.value = null, h.value = g.value = _.value = "", l.value = [], d.value = [], x.value = S.value = null, ee.value = E.value = D.value = O.value = !1, C.value = w.value = "tail", k.value = !0, j.value = M.value = null, te.value = null;
	}
	function pe(t = "incremental", n = !1) {
		if (!ue() || !o.value || !i.value) return;
		if (t === "incremental" && z) return V ? (n || (y.value = !0), ae || Promise.resolve()) : void 0;
		if (t === "incremental" && C.value === "start" && E.value || t === "next" && !E.value) return;
		let r = P, a = ++I, s = t === "tail" || t === "start" || x.value === null, c = {
			limit: 500,
			...t === "start" ? { after_id: 0 } : t !== "tail" && x.value !== null ? { after_id: x.value } : {}
		};
		return z = !0, V = n, n || (y.value = !0), ae = (async () => {
			try {
				let n = await e.events(i.value, o.value, c, G.signal);
				if (!J(r) || a !== I) return;
				l.value = s ? n.items : X(l.value, n.items), x.value = n.next_after_id, U = o.value, (t === "tail" || t === "start") && (C.value = t), s && C.value === "tail" ? (ee.value = n.has_more, E.value = !1) : (E.value = n.has_more, C.value === "start" && (ee.value = !1)), g.value = "";
			} catch (e) {
				J(r) && a === I && (g.value = pt(e));
			} finally {
				J(r) && a === I && (z = !1, V = !1, ae = null, y.value = !1);
			}
		})(), ae;
	}
	function Y(t = "incremental", n = !1) {
		if (!ue() || !o.value || !i.value) return;
		if (t === "incremental" && B) return ie ? (n || (b.value = !0), H || Promise.resolve()) : void 0;
		if (t === "incremental" && O.value || t === "previous" && (!D.value || j.value === null) || t === "next" && !O.value) return;
		let r = P, a = ++L, s = t === "tail" || t === "start" || S.value === null, c = {
			limit: 500,
			...p.value ? { stage: p.value } : {},
			...N.value ? { q: N.value } : {},
			...t === "previous" ? { before: j.value } : t === "start" ? { cursor: 0 } : t !== "tail" && S.value !== null ? { cursor: S.value } : {}
		};
		return B = !0, ie = n, n || (b.value = !0), H = (async () => {
			try {
				let n = await e.logs(i.value, o.value, c, G.signal);
				if (!J(r) || a !== L) return;
				d.value = s ? n.items : t === "previous" ? [...n.items, ...d.value] : [...d.value, ...n.items], t !== "previous" && (S.value = n.end_cursor ?? n.next_cursor), (s || t === "previous") && (j.value = n.start_cursor ?? (t === "start" ? 0 : null)), M.value = n.size ?? null, te.value = n.unavailable_reason ?? null, oe = o.value, (t === "tail" || t === "start") && (w.value = t), t !== "previous" && (O.value = n.has_after ?? n.has_more), (s || t === "previous") && (D.value = n.has_before ?? (w.value === "tail" && n.available)), k.value = n.available, _.value = "";
			} catch (e) {
				J(r) && a === L && (_.value = pt(e));
			} finally {
				J(r) && a === L && (B = !1, ie = !1, H = null, b.value = !1);
			}
		})(), H;
	}
	function me() {
		L += 1, B = ie = !1, H = null, b.value = !1, d.value = [], S.value = j.value = null, D.value = O.value = !1, oe = null;
	}
	function he(e) {
		return N.value = e.trim(), me(), Y("tail");
	}
	a(p, () => {
		me(), f.value === "logs" && ue() && Y("tail");
	});
	async function ge(t) {
		if (i.value && o.value) try {
			let n = await e.progress(i.value, o.value, G.signal);
			if (!J(t)) return;
			c.value = n.progress, h.value = "";
		} catch (e) {
			J(t) && (h.value = pt(e));
		}
	}
	function _e() {
		return ve(!1);
	}
	function ve(e) {
		if (!ue() || !i.value) return Promise.resolve();
		if (e && s.value || (v.value = !0), W) return W;
		let t = P, n = ++R;
		return W = ye(t, n, e).finally(() => {
			J(t) && n === R && (W = null, v.value = !1, de());
		}), W;
	}
	async function ye(n, r, a) {
		if (i.value) {
			K();
			try {
				let c = await e.detail(i.value, G.signal);
				if (!J(n) || r !== R) return;
				s.value = c.task;
				let l = c.task.runs || [];
				if (o.value && !l.some((e) => Le(e.id, o.value))) {
					fe(), m.value = `所选运行 #${o.value} 不存在或已不可用，请选择其他运行。`;
					return;
				}
				let u = o.value || c.task.last_run_id || l.at(-1)?.id || null, d = l.some((e) => Le(e.id, u)) ? u : l.at(-1)?.id || null;
				if (d !== o.value && (fe(), o.value = d), m.value = "", o.value) {
					let e = a && Le(U, o.value), t = a && Le(oe, o.value);
					await Promise.allSettled([
						ge(n),
						pe("incremental", e),
						...f.value === "logs" ? [Y("incremental", t)] : []
					]);
				}
				if (!J(n)) return;
				!se(c.task) && !le && (le = !0, t());
			} catch (e) {
				J(n) && (m.value = pt(e));
			}
		}
	}
	function be(e, t, r) {
		return q(), n.value = !0, i.value = Ie(e), o.value = Re(t), s.value = null, m.value = "", f.value = "events", N.value = "", p.value = r || null, le = !1, fe(), _e();
	}
	function xe() {
		n.value = !1, q();
	}
	function Se(e) {
		if (e = Ie(e), !Le(e, o.value)) return q(), o.value = e, p.value = null, fe(), _e();
	}
	function Ce(e) {
		if (f.value = e, e === "logs") return Y();
	}
	function we(e) {
		r.value !== e && (r.value = e, e ? n.value && ve(!0) : q());
	}
	return u(xe), {
		opened: n,
		taskId: i,
		runId: o,
		task: s,
		runs: ne,
		selectedRun: re,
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
		eventsEarlier: ee,
		eventsMore: E,
		logsEarlier: D,
		logsMore: O,
		logsAvailable: k,
		logStartCursor: j,
		logSize: M,
		logUnavailableReason: te,
		logSearch: N,
		searchLogs: he,
		open: be,
		close: xe,
		selectRun: Se,
		selectTab: Ce,
		setVisible: we,
		refresh: _e,
		loadEvents: pe,
		loadLogs: Y
	};
}
// src/features/tasks/detail/TaskFailure.vue?vue&type=script&setup=true&lang.ts
var ht = {
	key: 1,
	class: "tc-progress-failure tc-task-failure"
}, gt = { key: 0 }, _t = { key: 1 }, vt = {
	key: 2,
	class: "tc-failure-secondary"
}, yt = { key: 3 }, bt = { key: 0 }, xt = { key: 1 }, St = { key: 2 }, Ct = /* @__PURE__ */ n({
	__name: "TaskFailure",
	props: {
		failure: {},
		execution: {},
		status: {},
		suppressInferredFailure: { type: Boolean }
	},
	emits: ["child"],
	setup(e, { emit: t }) {
		let n = e, i = t, a = A(() => n.failure && Y(n.failure) ? n.failure : null), o = A(() => n.suppressInferredFailure && a.value ? null : n.failure), c = (e) => q(e).replace(/\s+/g, " ").trim(), l = A(() => {
			let e = a.value, t = n.execution;
			if (!n.suppressInferredFailure || !e || !t) return !1;
			let r = c(e.message), i = c(t.error_message), o = c(e.error_info?.display_code || e.error_info?.code), s = c(t.error_info?.display_code || t.error_info?.code);
			if (!(/^SYS-DIAG-/i.test(s) || /_diagnostics_missing$/.test(s)) || !o || o !== s) return !1;
			let l = c(e.error_info?.cause_summary || e.error_info?.summary), u = c(t.error_info?.cause_summary || t.error_info?.summary);
			return l && u && l !== u ? !1 : !i || !!r && i === r;
		}), u = A(() => l.value ? null : n.execution), d = A(() => !!(u.value?.error_message || u.value?.error_info)), f = A(() => (o.value?.country_failures || []).filter((e) => q(e.country).trim())), p = A(() => {
			let e = o.value;
			return e ? f.value.length && !e.error_info?.auto_refresh_at_failed ? `${f.value.length} 个国家查询失败，展开查看具体原因` : me(e) : "";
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
			if (!r && !i && n && !m.includes(n) && n !== t) return G("stage", n);
			let a = e.label ? G("stage", e.label) || e.label : e.step_id ? G("stage", e.step_id) : "阶段记录缺失", s = r ? t && !m.includes(t) && t !== "refresh_token" ? t : n : t, c = s && !m.includes(s) && !(r && [
				"refresh_token",
				"plan_check",
				"plan_request"
			].includes(s)) ? G("stage", s) : "";
			return c && c !== a ? `${a} · ${c}` : a;
		}), _ = A(() => d.value ? R(u.value?.error_info, u.value?.error_message) : ""), v = A(() => {
			if (!o.value || !d.value) return !1;
			let e = o.value, t = e.error_info, r = u.value?.error_info, i = c(e.message), a = c(u.value?.error_message);
			if (i && a && i !== a) return !1;
			if (t?.cause_summary && r?.cause_summary) return c(t.cause_summary) === c(r.cause_summary);
			if (i && a) return i === a;
			let s = c(t?.cause_summary || t?.summary || e.message);
			return !!s && s === c(r?.cause_summary || r?.summary || n.execution?.error_message);
		}), b = A(() => ({
			...o.value ? { failure: o.value } : {},
			...d.value ? { execution: {
				error_message: u.value?.error_message,
				error_info: u.value?.error_info
			} } : {}
		}));
		return (t, n) => e.execution?.diagnostic_state === "ready" || e.execution?.diagnostic_state === "stale" ? (r(), C(Ee, {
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
		])) : o.value || d.value ? (r(), I("details", ht, [
			w("summary", null, [
				o.value ? (r(), I("strong", gt, j(k(Y)(o.value) ? "历史失败位置" : "失败位置") + "：" + j(h.value), 1)) : (r(), I("strong", _t, "执行失败")),
				w("span", null, j(p.value || _.value), 1),
				o.value && d.value && !v.value ? (r(), I("span", vt, "执行错误：" + j(_.value), 1)) : g("", !0),
				u.value?.error_info?.display_code ? (r(), I("small", yt, j(u.value.error_info.display_code), 1)) : g("", !0)
			]),
			f.value.length ? (r(), I("ul", bt, [(r(!0), I(y, null, s(f.value, (e, t) => (r(), I("li", { key: t }, j(e.country) + "：" + j(e.summary || "诊断记录不完整"), 1))), 128))])) : g("", !0),
			o.value?.event_id ? (r(), I("p", xt, "关联事件 " + j(o.value.event_id), 1)) : g("", !0),
			o.value?.reconcile_required || ["request_unknown", "attention_required"].includes(k(q)(e.status)) ? (r(), I("p", St, "原请求证据已保留")) : g("", !0),
			w("pre", null, j(JSON.stringify(b.value, null, 2)), 1)
		])) : g("", !0);
	}
}), wt = {
	class: "tc-team-child-tasks",
	"aria-label": "Team 子任务执行列表"
}, Tt = { class: "tc-team-child-tasks__heading" }, Et = {
	key: 0,
	class: "tc-detail-muted"
}, Dt = {
	key: 1,
	class: "tc-detail-muted"
}, Ot = {
	key: 2,
	class: "tc-detail-muted"
}, kt = {
	key: 3,
	class: "tc-team-child-task-list"
}, At = { class: "tc-team-child-task__main" }, jt = { class: "tc-team-child-task__id" }, Mt = { class: "tc-team-child-task__facts" }, Nt = { key: 0 }, Pt = [
	"disabled",
	"title",
	"aria-label",
	"onClick"
], Ft = {
	key: 0,
	class: "tc-team-child-task__unavailable"
}, It = /* @__PURE__ */ n({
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
		})), o = A(() => q(n.parentStatus).toLowerCase()), c = A(() => [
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
			].includes(q(e.status).toLowerCase())), t = q(e?.current_stage).toLowerCase();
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
		].includes(q(e.status).toLowerCase())) ? l.value : o.value === "running" || o.value === "queued" || o.value === "pending" ? "执行中" : Oe(o.value)), d = A(() => Oe(o.value));
		function f(e) {
			return q(e.label).trim() || (e.task_type === "team_invite" ? "发送邀请" : e.task_type === "team_accept" ? "成员认证、接受邀请与保存" : G("task_type", e.task_type));
		}
		function p(e) {
			let t = q(e.current_stage_label).trim();
			if (t) return t;
			let n = q(e.current_stage).trim();
			return n ? G("stage", n) : "—";
		}
		function m(e) {
			if (e.duration_ms != null && Number.isFinite(Number(e.duration_ms))) return W(e.duration_ms);
			let t = Date.parse(q(e.started_at)), n = Date.parse(q(e.completed_at));
			return Number.isFinite(t) && Number.isFinite(n) && n >= t ? W(n - t) : "—";
		}
		function h(e) {
			let t = he(e.error_info), n = Object.keys(t).length ? ze(t) : "", r = q(e.error_message).trim();
			return n && n !== "原因未分类" ? [n, r].filter(Boolean).join(" · ") : r;
		}
		function _(e) {
			return e.available !== !1 && e.task_id != null && e.run_id != null;
		}
		function v(e) {
			return _(e) ? Oe(e.status) : "记录不可用";
		}
		function x(e) {
			e.available !== !1 && e.task_id != null && e.run_id != null && i("child", e.task_id, e.run_id);
		}
		return (e, t) => (r(), I("div", wt, [w("div", Tt, [w("strong", null, j(u.value), 1), w("small", null, "整体状态：" + j(d.value), 1)]), !a.value.length && !c.value ? (r(), I("p", Et, "等待子任务创建")) : !a.value.length && o.value === "success" ? (r(), I("p", Dt, "本次无独立子任务")) : a.value.length ? (r(), I("ul", kt, [(r(!0), I(y, null, s(a.value, (e, n) => (r(), I("li", {
			key: `${String(e.task_type || "child")}:${String(e.task_id ?? "missing-task")}:${String(e.run_id ?? "missing-run")}:${n}`,
			class: b(["tc-team-child-task", `tc-team-child-task--${_(e) ? k(le)(e.status) : "neutral"}`])
		}, [
			w("div", At, [w("strong", null, j(f(e)), 1), w("span", jt, [L(j(e.task_id == null ? "任务编号缺失" : `任务 #${e.task_id}`), 1), e.run_id == null ? (r(), I(y, { key: 1 }, [L(" · 运行编号缺失")], 64)) : (r(), I(y, { key: 0 }, [L(" · 运行 #" + j(e.run_id), 1)], 64))])]),
			w("span", { class: b(["tc-team-child-task__status", `tc-team-child-task__status--${_(e) ? k(le)(e.status) : "neutral"}`]) }, j(v(e)), 3),
			w("dl", Mt, [
				w("div", null, [t[0] ||= w("dt", null, "当前阶段", -1), w("dd", null, j(p(e)), 1)]),
				w("div", null, [t[1] ||= w("dt", null, "耗时", -1), w("dd", null, j(m(e)), 1)]),
				h(e) ? (r(), I("div", Nt, [t[2] ||= w("dt", null, "失败原因", -1), w("dd", null, j(h(e)), 1)])) : g("", !0)
			]),
			w("button", {
				type: "button",
				disabled: !_(e),
				title: _(e) ? "查看详情" : "子任务记录不可用",
				"aria-label": _(e) ? `查看${f(e)}详情` : "子任务记录不可用",
				onClick: (t) => x(e)
			}, "查看详情", 8, Pt),
			_(e) ? g("", !0) : (r(), I("small", Ft, "子任务记录不可用"))
		], 2))), 128))])) : (r(), I("p", Ot, "本次未创建独立子任务"))]));
	}
}), Lt = {
	key: 0,
	class: "tc-progress",
	"aria-label": "执行进度"
}, Rt = { class: "tc-progress-heading" }, zt = ["data-step-count"], Bt = [
	"aria-pressed",
	"title",
	"onClick"
], Vt = { class: "tc-step-meta" }, Ht = { key: 0 }, Ut = {
	key: 0,
	class: "tc-step-deps"
}, Wt = ["aria-label", "onClick"], Gt = {
	key: 1,
	class: "tc-detail-muted"
}, Kt = {
	key: 2,
	class: "tc-flow-relations"
}, qt = { class: "tc-flow-relations__count" }, Jt = { class: "tc-flow-relations__panel" }, Yt = { class: "tc-flow-relations__hint" }, Xt = { class: "tc-flow-relations__grid" }, Zt = { class: "tc-flow-relation__head" }, Qt = { class: "tc-flow-relation__status" }, $t = {
	key: 2,
	class: "tc-child-tasks"
}, en = ["onClick"], tn = { id: "tc-step-title" }, nn = { class: "tc-step-dialog-body" }, rn = /* @__PURE__ */ n({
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
		let i = e, o = n, c = A(() => i.taskType === "team_join" || ["team_member_roles", "team_member_leave"].includes(i.taskType || "") && i.progress?.outcome?.is_coordinator === !0), l = A(() => i.progress?.main_steps || []), u = A(() => pe(i.progress?.main_steps)), d = A(() => {
			let e = u.value.length;
			return e <= 1 ? 1 : e === 2 ? 2 : e === 3 ? 3 : e === 4 ? 4 : e === 5 ? 5 : e === 6 ? 3 : e <= 8 ? 4 : 5;
		}), p = F(null), m = A(() => l.value.find((e) => Ae(e) === p.value)), h = F(), _ = null, v = A(() => je(i.progress?.outcome?.child_tasks).flatMap((e) => {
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
		})), x = A(() => i.progress?.outcome?.child_tasks || []), S = A(() => x.value.some((e) => e.available === !0 && e.task_id != null && e.run_id != null)), ee = A(() => {
			let e = he(i.progress?.debug_pause);
			if (e.state === "paused") return `调试暂停 · 等待结束调试${e.paused_at ? ` · ${Ne(q(e.paused_at))}` : ""}`;
			let t = i.progress?.current;
			if (!t) return "执行阶段";
			let n = t, r = l.value.find((e) => Ae(e) === q(n.step_id)), a = r ? K(r) : "", o = q(n.label || n.step_id), s = q(n.state).toLowerCase();
			if (s === "success" || s === "skipped") {
				let e = q(n.next_label);
				return e ? `当前：已完成${o} · 正在进入${e}` : `当前：已完成${o} · 正在进入下一阶段`;
			}
			let c = q(n.child_label);
			if (a && c && a !== c) return `当前：${a} · ${c}`;
			let u = c && c !== o ? ` · ${c}` : "";
			return `当前：${o || "执行中"}${u}`;
		}), T = A(() => i.progress?.source === "legacy_derived" ? "历史记录还原" : i.progress?.source === "insufficient_evidence" ? "无细分阶段记录" : "按实际执行顺序与依赖排列");
		function D(e) {
			return [
				K(e),
				Te(e),
				...de(e),
				...Se(e).filter((e) => e.label === "过程记录").map((e) => e.value),
				e.reason || e.message,
				"点击筛选事件和日志"
			].filter(Boolean).join(" · ");
		}
		function M(e) {
			return Ae(e) === i.filter || !!(i.filter && e.raw_stages?.includes(i.filter));
		}
		async function te(e) {
			_ = document.activeElement instanceof HTMLElement ? document.activeElement : null, p.value = Ae(e), await t(), h.value?.open || h.value?.showModal();
		}
		function N() {
			h.value?.close(), p.value = null, _?.isConnected && _.focus({ preventScroll: !0 }), _ = null;
		}
		function re(e) {
			let t = h.value?.querySelector(".tc-step-dialog-body");
			!t || e.ctrlKey || e.shiftKey || !e.deltaY || t.contains(e.target) || t.scrollHeight <= t.clientHeight || (e.preventDefault(), t.scrollTop += e.deltaY * (e.deltaMode === 1 ? 16 : e.deltaMode === 2 ? t.clientHeight : 1));
		}
		return a(() => [i.context, i.active], N), E(() => h.value?.close()), (t, n) => e.progress ? (r(), I("section", Lt, [
			c.value ? (r(), C(It, {
				key: 0,
				children: x.value,
				"parent-status": e.progress.outcome.status,
				onChild: n[0] ||= (e, t) => o("child", e, t)
			}, null, 8, ["children", "parent-status"])) : (r(), I(y, { key: 1 }, [
				w("div", Rt, [w("strong", null, j(ee.value), 1), w("small", null, j(T.value), 1)]),
				u.value.length ? (r(), I("ul", {
					key: 0,
					class: "tc-progress-track",
					"data-step-count": u.value.length,
					style: ne({ "--tc-step-cols": String(d.value) }),
					"aria-label": "执行阶段，排列不代表固定顺序"
				}, [(r(!0), I(y, null, s(u.value, (e) => (r(), I("li", {
					key: k(Ae)(e),
					class: b([
						"tc-step",
						`tc-step--${k(B)(e)}`,
						{ "tc-step--selected": M(e) }
					])
				}, [w("button", {
					type: "button",
					class: "tc-step-select",
					"aria-pressed": M(e),
					title: D(e),
					onClick: (t) => o("filter", M(e) ? null : k(Ae)(e))
				}, [
					n[4] ||= w("span", {
						class: "tc-step-dot",
						"aria-hidden": "true"
					}, null, -1),
					w("strong", null, j(k(K)(e)), 1),
					w("span", Vt, [
						L(j(k(Te)(e)), 1),
						k(fe)(e) == null ? g("", !0) : (r(), I("small", Ht, " · " + j(k(W)(k(fe)(e))), 1)),
						(r(!0), I(y, null, s(k(de)(e), (e) => (r(), I("small", { key: e }, " · " + j(e), 1))), 128))
					]),
					k(ge)(e, l.value).length ? (r(), I("span", Ut, [(r(!0), I(y, null, s(k(ge)(e, l.value), (e) => (r(), I("em", {
						key: e,
						class: "tc-step-dep-chip"
					}, j(e), 1))), 128))])) : g("", !0)
				], 8, Bt), w("button", {
					type: "button",
					class: "tc-step-inspect",
					"aria-label": `查看${k(K)(e)}的时间、阶段事件与子步骤`,
					title: "查看阶段关系与证据",
					"aria-haspopup": "dialog",
					onClick: (t) => te(e)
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
				})], -1)]], 8, Wt)], 2))), 128))], 12, zt)) : (r(), I("p", Gt, "此运行没有完整步骤快照，可继续查看事件、日志和诊断资源。")),
				l.value.length ? (r(), I("details", Kt, [w("summary", null, [n[6] ||= w("span", { class: "tc-flow-relations__title" }, "依赖与完整阶段记录", -1), w("span", qt, j(l.value.length) + " 个阶段", 1)]), w("div", Jt, [w("p", Yt, j(e.progress.structure?.parallelism === "explicit" ? "并行分组来自执行记录；依赖关系单独显示。" : "已记录的阶段按首次出现时间排列；未记录的并行关系不作推断。"), 1), w("div", Xt, [(r(!0), I(y, null, s(l.value, (e) => (r(), I("div", {
					key: k(Ae)(e),
					class: "tc-flow-relation"
				}, [w("div", Zt, [w("strong", null, j(k(K)(e)), 1), w("span", Qt, j(k(Te)(e)), 1)]), f(we, {
					step: e,
					siblings: l.value
				}, null, 8, ["step", "siblings"])]))), 128))])])])) : g("", !0)
			], 64)),
			f(Ct, {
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
			!c.value && v.value.length ? (r(), I("div", $t, [n[7] ||= w("strong", null, "独立子任务", -1), (r(!0), I(y, null, s(v.value, (e) => (r(), I("button", {
				key: e.task_id,
				type: "button",
				onClick: (t) => o("child", e.task_id, e.run_id)
			}, j(k(G)("task_type", k(q)(e.task_type))) + " #" + j(e.task_id) + " · " + j(k(Oe)(e.status)), 9, en))), 128))])) : g("", !0),
			w("dialog", {
				ref_key: "inspector",
				ref: h,
				class: "tc-step-dialog",
				"aria-labelledby": "tc-step-title",
				onCancel: O(N, ["prevent"]),
				onClose: n[2] ||= (e) => p.value = null,
				onWheel: O(re, ["stop"]),
				onClick: n[3] ||= (e) => {
					e.target === h.value && N();
				}
			}, [w("header", null, [w("h3", tn, j(m.value ? k(K)(m.value) : "步骤详情"), 1), w("button", {
				type: "button",
				autofocus: "",
				onClick: N
			}, "关闭")]), w("div", nn, [m.value ? (r(), C(xe, {
				key: 0,
				step: m.value,
				siblings: l.value
			}, null, 8, ["step", "siblings"])) : g("", !0)])], 544)
		])) : g("", !0);
	}
}), an = { class: "tc-detail-header" }, on = { id: "tc-detail-title" }, sn = { key: 0 }, cn = ["title"], ln = {
	key: 1,
	class: "tc-detail-run"
}, un = ["value", "disabled"], dn = ["value"], fn = {
	key: 1,
	value: ""
}, pn = ["value"], mn = { class: "tc-detail-header-actions" }, hn = ["disabled"], gn = {
	key: 0,
	class: "tc-detail-error",
	role: "alert"
}, _n = { key: 0 }, vn = ["disabled"], yn = {
	key: 1,
	class: "tc-detail-empty",
	role: "status"
}, bn = {
	key: 0,
	class: "tc-detail-notice"
}, xn = {
	key: 1,
	class: "tc-detail-notice"
}, Sn = {
	key: 3,
	class: "tc-detail-error",
	role: "status"
}, Cn = { class: "tc-detail-view-toolbar" }, wn = [
	"id",
	"data-detail-tab",
	"aria-selected",
	"aria-controls",
	"tabindex",
	"onClick"
], Tn = {
	key: 0,
	class: "tc-detail-read-toolbar"
}, En = ["aria-pressed", "disabled"], Dn = ["aria-pressed", "disabled"], On = {
	id: "tc-detail-panel-events",
	role: "tabpanel",
	"aria-labelledby": "tc-detail-tab-events",
	tabindex: "0"
}, kn = {
	key: 0,
	class: "tc-detail-error",
	role: "alert"
}, An = ["disabled"], jn = {
	key: 1,
	class: "tc-detail-notice"
}, Mn = {
	key: 2,
	class: "tc-detail-empty",
	role: "status"
}, Nn = { class: "tc-event-meta" }, Pn = ["data-level"], Fn = { class: "tc-event-stage" }, In = {
	key: 0,
	class: "tc-event-step"
}, Ln = ["data-state"], Rn = { class: "tc-event-id" }, zn = {
	key: 0,
	class: "tc-technical"
}, Bn = ["disabled"], Vn = {
	id: "tc-detail-panel-logs",
	role: "tabpanel",
	"aria-labelledby": "tc-detail-tab-logs",
	tabindex: "0"
}, Hn = {
	key: 0,
	class: "tc-detail-error",
	role: "alert"
}, Un = ["disabled"], Wn = { class: "tc-log-toolbar" }, Gn = ["disabled"], Kn = ["disabled"], qn = ["disabled"], Jn = {
	class: "tc-log-view",
	role: "group",
	"aria-label": "日志显示方式"
}, Yn = ["aria-pressed"], Xn = ["aria-pressed"], Zn = ["href"], Qn = ["href"], $n = { key: 2 }, er = {
	key: 1,
	class: "tc-detail-notice"
}, tr = {
	key: 2,
	class: "tc-detail-notice",
	role: "status"
}, nr = ["disabled"], rr = {
	key: 4,
	class: "tc-detail-notice"
}, ir = {
	key: 5,
	class: "tc-detail-empty",
	role: "status"
}, ar = ["data-level"], or = { class: "tc-event-meta" }, sr = ["data-level"], cr = { class: "tc-log-stage" }, lr = { key: 0 }, ur = {
	key: 0,
	class: "tc-log-raw"
}, dr = {
	key: 1,
	class: "tc-log-message"
}, fr = {
	key: 2,
	class: "tc-log-truncation"
}, pr = {
	key: 3,
	class: "tc-technical"
}, mr = ["disabled"], hr = {
	id: "tc-detail-panel-artifacts",
	role: "tabpanel",
	"aria-labelledby": "tc-detail-tab-artifacts",
	tabindex: "0"
}, gr = {
	key: 0,
	class: "tc-artifact"
}, _r = { key: 0 }, vr = { class: "tc-artifact-links" }, yr = ["href"], br = ["href"], xr = ["href"], Sr = {
	key: 1,
	class: "tc-detail-empty"
}, Cr = {
	key: 2,
	class: "tc-technical"
}, wr = { class: "tc-detail-footer" }, Tr = {
	key: 1,
	role: "status"
}, Er = /* @__PURE__ */ n({
	__name: "TaskDetail",
	emits: ["close", "refresh"],
	setup(e, { expose: n, emit: i }) {
		let l = i, u = mt(void 0, () => l("refresh")), { opened: d, taskId: p, runId: m, task: h, runs: _, selectedRun: v, progress: S, events: ee, logs: T, tab: D, stepFilter: M, error: N, progressError: ne, eventsError: P, logsError: R, loading: z, eventsLoading: B, logsLoading: V, eventsMode: ae, logsMode: H, eventsEarlier: U, eventsMore: oe, logsEarlier: se, logsMore: ce, logsAvailable: J, logStartCursor: de, logSize: fe, logUnavailableReason: pe, logSearch: Y } = u, me = F(), X = F(), ge = F(0), _e = F("text"), ve = F(""), xe = Intl.DateTimeFormat().resolvedOptions().timeZone, Se = [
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
		], we = A(() => S.value?.main_steps || []), Te = A(() => we.value.find((e) => Ae(e) === M.value || !!(M.value && e.raw_stages?.includes(M.value)))), Ee = A(() => ue(ee.value.filter((e) => Ce(e, M.value, we.value)))), je = A(() => T.value), Me = (e) => p.value && m.value ? Pe.logDownloadUrl(p.value, m.value, e, {
			stage: M.value || void 0,
			q: Y.value || void 0
		}) : "", Fe = A(() => ({
			not_configured: "此运行没有保存日志文件",
			file_missing: "日志文件已不存在，历史内容可能未采集或已被清理",
			path_rejected: "日志文件路径不可用",
			read_failed: "日志文件暂时无法读取",
			incomplete_last_line: "日志文件末尾有尚未完整保存的记录；其余完整内容可正常阅读"
		})[pe.value || ""] || "当前 Run 没有可用运行日志，可查看事件时间线"), Ie = A(() => Ee.value.map((e) => {
			let t = De(e), n = be(e.detail);
			return {
				event: e,
				state: t,
				timestamp: Ne(e.created_at),
				stageLabel: e.stage_label || G("stage", e.stage),
				association: Ye(e),
				stateLabel: t ? Oe(t) : "记录",
				detailJson: n ? JSON.stringify(n, null, 2) : null
			};
		})), Re = /* @__PURE__ */ new WeakMap(), ze = 0, Be = A(() => je.value.map((e) => {
			Re.has(e) || Re.set(e, ++ze);
			let t = be(e.fields);
			return {
				item: e,
				key: Re.get(e),
				timestamp: e.ts ? Ne(e.ts) : "时间缺失",
				detailJson: t ? JSON.stringify(t, null, 2) : null,
				rawJson: JSON.stringify(e, null, 2)
			};
		})), Z = A(() => m.value ? v.value : h.value), Ve = A(() => h.value?.email_snapshot || h.value?.email || (h.value?.account_id ? `账号 #${h.value.account_id}` : h.value?.target_id || "执行记录与诊断")), He = A(() => (h.value?.resources || []).filter((e) => !m.value || Le(e.run_id, m.value))), Ue = A(() => v.value?.debug_artifacts), We = A(() => he(v.value?.debug_pause || S.value?.debug_pause)), Ge = null, Ke = !1, qe = 0, Je = () => JSON.stringify([
			p.value,
			m.value,
			D.value,
			M.value,
			Y.value
		]);
		function Ye(e) {
			let t = he(e.detail), n = q(e.main_step_id || t.main_step_id), r = q(e.raw_stage || t.raw_stage || e.stage), i = we.value.filter((e) => n ? Ae(e) === n : e.raw_stages?.includes(r));
			if (i.length !== 1) {
				let t = q(e.event_id || e.id);
				if (t) {
					let e = we.value.filter((e) => ke(e.event_ids).includes(t));
					e.length === 1 && (i = e);
				}
			}
			if (i.length !== 1 && (r === "nested_live_check" || (r === "remote_request" || r === "reconcile") && q(t.action) === "token_refresh")) {
				let e = we.value.find((e) => Ae(e) === "refresh_token") || we.value.find((e) => Ae(e) === "access_token") || we.value.find((e) => Ae(e) === "authenticate");
				if (e) return K(e);
			}
			return i.length !== 1 && (r === "queued" || q(e.event_type).startsWith("run.")) ? "运行状态" : i.length === 1 ? K(i[0]) : "未关联步骤";
		}
		function Xe() {
			d.value && (qe += 1, Ke = !1, u.close(), Ge?.isConnected && Ge.focus({ preventScroll: !0 }), Ge = null, l("close"));
		}
		function Ze() {
			me.value?.close(), Xe();
		}
		async function Qe(e, n, r) {
			d.value || (Ge = document.activeElement instanceof HTMLElement ? document.activeElement : null), ge.value = 0, u.setVisible(!document.hidden);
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
			let t = Se.findIndex((e) => e.id === D.value), n = e.key === "Home" ? 0 : e.key === "End" ? Se.length - 1 : (t + (e.key === "ArrowRight" ? 1 : -1) + Se.length) % Se.length;
			e.preventDefault(), nt(Se[n].id), e.currentTarget.querySelector(`[data-detail-tab="${Se[n].id}"]`)?.focus();
		}
		async function it(e) {
			let n = ++qe, r = Je();
			Ke = !0;
			let i = X.value?.scrollHeight || 0, a = X.value?.scrollTop || 0;
			D.value === "events" && e !== "previous" ? await u.loadEvents(e) : await u.loadLogs(e), await t(), n === qe && r === Je() && (X.value && e === "previous" ? X.value.scrollTop = a + X.value.scrollHeight - i : X.value && e !== "next" && (X.value.scrollTop = e === "tail" ? X.value.scrollHeight : 0), ge.value = 0, Ke = !1);
		}
		function at() {
			X.value && (X.value.scrollTop = X.value.scrollHeight), ge.value = 0;
		}
		function ot(e) {
			let t = X.value;
			me.value && me.value.scrollHeight > me.value.clientHeight + 1 || e.defaultPrevented || e.target instanceof Element && e.target.closest(".tc-step-dialog") || !t || e.ctrlKey || e.shiftKey || t.contains(e.target) || !e.deltaY || t.scrollHeight <= t.clientHeight || (e.preventDefault(), t.scrollTop += e.deltaY * (e.deltaMode === 1 ? 16 : e.deltaMode === 2 ? t.clientHeight : 1));
		}
		return a([ee, T], async ([e, n], [r, i]) => {
			if (Ke) return;
			let a = X.value, o = !a || a.scrollTop + a.clientHeight >= a.scrollHeight - 40, s = D.value === "events" ? e.length - r.length : D.value === "logs" ? n.length - i.length : 0;
			s <= 0 || (await t(), o ? at() : ge.value += s);
		}), a([
			p,
			m,
			D,
			M,
			Y
		], () => {
			qe += 1, Ke = !1;
		}), a(Y, (e) => {
			ve.value = e;
		}), a(M, () => {
			ge.value = 0, X.value && (X.value.scrollTop = 0);
		}), c(() => {
			et(), document.addEventListener("visibilitychange", et);
		}), E(() => {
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
			onCancel: O(Ze, ["prevent"]),
			onClose: Xe,
			onWheel: ot
		}, [
			w("header", an, [
				w("h2", on, [L("任务 #" + j(k(p)) + " ", 1), k(h) ? (r(), I("span", sn, j(k(G)("task_type", k(h).task_type)), 1)) : g("", !0)]),
				w("span", {
					class: "tc-detail-target",
					title: String(Ve.value),
					tabindex: "0"
				}, j(Ve.value), 9, cn),
				Z.value ? (r(), I("div", {
					key: 0,
					class: b(["tc-detail-status", `tc-detail-status--${k(le)(Z.value.status)}`])
				}, [w("strong", null, j(k(G)("status", Z.value.status)), 1), w("span", null, "耗时 " + j(k(W)(Z.value.duration_ms)), 1)], 2)) : g("", !0),
				k(h) ? (r(), I("label", ln, [t[16] ||= w("span", null, "运行", -1), w("select", {
					value: k(m) || "",
					"aria-label": "选择执行实例",
					disabled: k(_).length < 2 && (!k(m) || !!k(v)),
					onChange: tt
				}, [k(m) && !k(v) ? (r(), I("option", {
					key: 0,
					value: k(m),
					disabled: ""
				}, "运行 #" + j(k(m)) + " 不可用", 9, dn)) : k(_).length ? g("", !0) : (r(), I("option", fn, "暂无运行")), (r(!0), I(y, null, s(k(_), (e) => (r(), I("option", {
					key: e.id,
					value: e.id
				}, "第 " + j(e.run_no || "—") + " 次 · " + j(k(G)("status", e.status)), 9, pn))), 128))], 40, un)])) : g("", !0),
				w("div", mn, [w("button", {
					type: "button",
					class: "ui-refresh-button",
					disabled: k(z),
					onClick: t[0] ||= (...e) => k(u).refresh && k(u).refresh(...e)
				}, j(k(z) ? "刷新中…" : "刷新"), 9, hn), w("button", {
					type: "button",
					autofocus: "",
					"aria-label": "关闭任务详情",
					onClick: Ze
				}, "关闭")])
			]),
			k(N) ? (r(), I("div", gn, [
				L("读取任务失败：" + j(k(N)), 1),
				k(h) ? (r(), I("span", _n, "。保留上次已读取的记录。")) : g("", !0),
				w("button", {
					type: "button",
					disabled: k(z),
					onClick: t[1] ||= (...e) => k(u).refresh && k(u).refresh(...e)
				}, "重试", 8, vn)
			])) : g("", !0),
			k(z) && !k(h) ? (r(), I("div", yn, "正在读取任务详情…")) : g("", !0),
			k(h) ? (r(), I(y, { key: 2 }, [
				Z.value?.status === "queued" ? (r(), I("p", bn, j(k(ie)(Z.value)), 1)) : g("", !0),
				We.value.state === "paused" ? (r(), I("p", xn, [t[17] ||= L("调试暂停，等待结束调试。", -1), We.value.hold_until ? (r(), I(y, { key: 0 }, [L("保留至 " + j(k(Ne)(We.value.hold_until)) + "。", 1)], 64)) : g("", !0)])) : g("", !0),
				k(S) ? g("", !0) : (r(), C(Ct, {
					key: 2,
					execution: Z.value,
					status: Z.value?.status,
					onChild: Qe
				}, null, 8, ["execution", "status"])),
				f(rn, {
					progress: k(S),
					"task-type": k(h)?.task_type,
					execution: Z.value,
					filter: k(M),
					active: k(d),
					context: `${k(p)}:${k(m)}`,
					onFilter: t[2] ||= (e) => M.value = e,
					onChild: Qe
				}, null, 8, [
					"progress",
					"task-type",
					"execution",
					"filter",
					"active",
					"context"
				]),
				k(ne) ? (r(), I("p", Sn, [L("进度读取失败：" + j(k(ne)), 1), k(S) ? (r(), I(y, { key: 0 }, [L("；保留上次快照")], 64)) : g("", !0)])) : g("", !0),
				w("div", Cn, [
					w("div", {
						class: "tc-detail-tabs",
						role: "tablist",
						"aria-label": "任务详情视图",
						onKeydown: rt
					}, [(r(), I(y, null, s(Se, (e) => w("button", {
						id: `tc-detail-tab-${e.id}`,
						key: e.id,
						type: "button",
						role: "tab",
						"data-detail-tab": e.id,
						"aria-selected": k(D) === e.id,
						"aria-controls": `tc-detail-panel-${e.id}`,
						tabindex: k(D) === e.id ? 0 : -1,
						onClick: (t) => nt(e.id)
					}, j(e.label), 9, wn)), 64))], 32),
					w("div", { class: b(["tc-detail-filter", { "is-active": !!k(M) }]) }, [w("span", null, [t[18] ||= L("当前查看：", -1), w("strong", null, j(Te.value ? k(K)(Te.value) : k(M) || "全流程"), 1)]), k(M) ? (r(), I("button", {
						key: 0,
						type: "button",
						onClick: t[3] ||= (e) => M.value = null
					}, "清除步骤筛选")) : g("", !0)], 2),
					k(D) === "artifacts" ? g("", !0) : (r(), I("div", Tn, [w("button", {
						type: "button",
						"aria-pressed": (k(D) === "events" ? k(ae) : k(H)) === "start",
						disabled: k(B) || k(V) || !k(m),
						onClick: t[4] ||= (e) => it("start")
					}, "从头加载", 8, En), w("button", {
						type: "button",
						"aria-pressed": (k(D) === "events" ? k(ae) : k(H)) === "tail",
						disabled: k(B) || k(V) || !k(m),
						onClick: t[5] ||= (e) => it("tail")
					}, "最近记录", 8, Dn)]))
				]),
				w("div", {
					ref_key: "scroller",
					ref: X,
					class: "tc-detail-content"
				}, [
					o(w("section", On, [
						k(P) ? (r(), I("p", kn, [L("事件读取失败：" + j(k(P)), 1), w("button", {
							type: "button",
							disabled: k(B),
							onClick: t[6] ||= (e) => k(u).loadEvents()
						}, "重试", 8, An)])) : g("", !0),
						k(U) ? (r(), I("p", jn, "当前展示最近记录；更早历史可通过“从头加载”读取。")) : g("", !0),
						Ee.value.length ? g("", !0) : (r(), I("div", Mn, j(k(B) ? "正在读取事件…" : k(M) ? "当前步骤暂无关联事件" : "此运行暂无事件"), 1)),
						(r(!0), I(y, null, s(Ie.value, (e) => (r(), I("article", {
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
							w("div", Nn, [
								w("time", null, j(e.timestamp), 1),
								w("span", {
									class: "tc-event-level",
									"data-level": (e.event.level || "INFO").toUpperCase()
								}, j(e.event.level || "INFO"), 9, Pn),
								w("strong", Fn, j(e.stageLabel), 1),
								e.association ? (r(), I("span", In, j(e.association), 1)) : g("", !0),
								w("span", {
									class: "tc-event-state",
									"data-state": e.state || "info"
								}, j(e.stateLabel), 9, Ln),
								w("small", Rn, "事件 " + j(e.event.event_id || e.event.id), 1)
							]),
							w("p", null, j(e.event.message || "—"), 1),
							e.detailJson ? (r(), I("details", zn, [t[19] ||= w("summary", null, "技术详情", -1), w("pre", null, j(e.detailJson), 1)])) : g("", !0)
						], 2))), 128)),
						k(oe) ? (r(), I("button", {
							key: 3,
							class: "tc-load-more",
							type: "button",
							disabled: k(B),
							onClick: t[7] ||= (e) => it("next")
						}, j(k(B) ? "正在读取…" : "继续加载后续事件"), 9, Bn)) : g("", !0)
					], 512), [[re, k(D) === "events"]]),
					o(w("section", Vn, [
						k(R) ? (r(), I("p", Hn, [L("日志读取失败：" + j(k(R)), 1), w("button", {
							type: "button",
							disabled: k(V),
							onClick: t[8] ||= (e) => k(u).loadLogs()
						}, "重试", 8, Un)])) : g("", !0),
						w("div", Wn, [w("form", {
							class: "tc-log-search",
							role: "search",
							onSubmit: t[11] ||= O((e) => k(u).searchLogs(ve.value), ["prevent"])
						}, [
							o(w("input", {
								"onUpdate:modelValue": t[9] ||= (e) => ve.value = e,
								type: "search",
								"aria-label": "搜索本次运行完整日志",
								maxlength: "1000",
								placeholder: "搜索本次运行全部已保存日志",
								disabled: !k(J)
							}, null, 8, Gn), [[te, ve.value]]),
							w("button", {
								type: "submit",
								disabled: k(V) || !k(J)
							}, "搜索全文", 8, Kn),
							k(Y) ? (r(), I("button", {
								key: 0,
								type: "button",
								disabled: k(V),
								onClick: t[10] ||= (e) => k(u).searchLogs("")
							}, "清除搜索", 8, qn)) : g("", !0)
						], 32), w("div", Jn, [
							w("button", {
								type: "button",
								"aria-pressed": _e.value === "text",
								onClick: t[12] ||= (e) => _e.value = "text"
							}, "文本", 8, Yn),
							w("button", {
								type: "button",
								"aria-label": "查看原始日志记录",
								"aria-pressed": _e.value === "raw",
								onClick: t[13] ||= (e) => _e.value = "raw"
							}, "原始记录", 8, Xn),
							k(J) && k(m) && !k(pe) ? (r(), I("a", {
								key: 0,
								href: Me("text"),
								download: ""
							}, "下载文本", 8, Zn)) : g("", !0),
							k(J) && k(m) && !k(pe) ? (r(), I("a", {
								key: 1,
								href: Me("jsonl"),
								download: ""
							}, "下载 JSONL", 8, Qn)) : g("", !0),
							k(J) && k(pe) ? (r(), I("small", $n, "末条记录保存完整后可下载")) : g("", !0)
						])]),
						k(J) ? (r(), I("p", er, [
							L("已加载 " + j(k(T).length) + " 条", 1),
							k(fe) == null ? g("", !0) : (r(), I(y, { key: 0 }, [L(" · 文件 " + j((k(fe) / 1024).toFixed(1)) + " KB", 1)], 64)),
							k(de) == null ? g("", !0) : (r(), I(y, { key: 1 }, [L(" · 起始字节 " + j(k(de)), 1)], 64)),
							t[20] ||= L("。", -1),
							k(Y) || k(M) ? (r(), I(y, { key: 2 }, [L("当前条件覆盖本次运行全部已保存日志。")], 64)) : (r(), I(y, { key: 3 }, [L("下载可获取本次运行全部已保存内容。")], 64))
						])) : g("", !0),
						k(J) && k(pe) ? (r(), I("p", tr, j(Fe.value), 1)) : g("", !0),
						k(se) && k(de) != null ? (r(), I("button", {
							key: 3,
							class: "tc-load-more",
							type: "button",
							disabled: k(V),
							onClick: t[14] ||= (e) => it("previous")
						}, "加载更早日志", 8, nr)) : k(se) ? (r(), I("p", rr, "当前为最近记录；更早内容可从头加载。")) : g("", !0),
						je.value.length ? g("", !0) : (r(), I("div", ir, j(k(V) ? "正在读取运行日志…" : k(J) ? k(Y) || k(M) ? "本次运行全部已保存日志中没有匹配记录" : "此运行暂无日志" : Fe.value), 1)),
						(r(!0), I(y, null, s(Be.value, (e) => (r(), I("article", {
							key: e.key,
							class: "tc-log-line",
							"data-level": (e.item.level || "INFO").toUpperCase()
						}, [
							w("div", or, [
								w("time", null, j(e.timestamp), 1),
								w("strong", {
									class: "tc-log-level",
									"data-level": (e.item.level || "INFO").toUpperCase()
								}, j(e.item.level || "INFO"), 9, sr),
								w("span", cr, j(e.item.stage_label || e.item.stage || "未关联步骤"), 1),
								e.item.parts && e.item.parts > 1 ? (r(), I("small", lr, "长内容 " + j(e.item.part) + "/" + j(e.item.parts), 1)) : g("", !0)
							]),
							_e.value === "raw" ? (r(), I("pre", ur, j(e.rawJson), 1)) : (r(), I("pre", dr, j(e.item.message), 1)),
							e.item.truncations?.length ? (r(), I("p", fr, "部分技术字段保存时受到大小限制，请查看原始记录中的截断说明。")) : g("", !0),
							_e.value === "text" && e.detailJson ? (r(), I("details", pr, [t[21] ||= w("summary", null, "技术详情", -1), w("pre", null, j(e.detailJson), 1)])) : g("", !0)
						], 8, ar))), 128)),
						k(ce) ? (r(), I("button", {
							key: 6,
							class: "tc-load-more",
							type: "button",
							disabled: k(V),
							onClick: t[15] ||= (e) => it("next")
						}, j(k(V) ? "正在读取…" : "继续加载后续日志"), 9, mr)) : g("", !0)
					], 512), [[re, k(D) === "logs"]]),
					o(w("section", hr, [
						Ue.value?.available ? (r(), I("article", gr, [
							t[22] ||= w("h3", null, "Roxy 刷新调试", -1),
							w("p", null, j(Ue.value.state === "recording" ? "正在抓包" : "诊断已保存") + " · 请求 " + j(k(he)(Ue.value.summary).request_count || 0) + " 条", 1),
							k(v)?.result_summary?.debug_browser_kept === !0 ? (r(), I("p", _r, "失败窗口已保留，可在 Roxy 中查看。")) : g("", !0),
							w("div", vr, [
								k(ye)(Ue.value.har_url) ? (r(), I("a", {
									key: 0,
									href: k(ye)(Ue.value.har_url),
									download: ""
								}, "下载 HAR", 8, yr)) : g("", !0),
								k(ye)(Ue.value.page_state_url) ? (r(), I("a", {
									key: 1,
									href: k(ye)(Ue.value.page_state_url),
									download: ""
								}, "下载页面现场", 8, br)) : g("", !0),
								k(ye)(Ue.value.screenshot_url) ? (r(), I("a", {
									key: 2,
									href: k(ye)(Ue.value.screenshot_url),
									target: "_blank",
									rel: "noopener"
								}, "查看失败截图", 8, xr)) : g("", !0)
							])
						])) : g("", !0),
						(r(!0), I(y, null, s(He.value, (e, t) => (r(), I("article", {
							key: k(q)(e.id) || t,
							class: "tc-artifact"
						}, [
							w("h3", null, j(e.resource_type || "运行资源"), 1),
							w("p", null, j(e.provider || e.state || "—"), 1),
							w("small", null, j(k(Ne)(e.acquired_at || e.created_at)), 1)
						]))), 128)),
						!Ue.value?.available && !He.value.length ? (r(), I("div", Sr, "当前 Run 没有诊断资源或产物")) : g("", !0),
						Z.value?.result_summary ? (r(), I("details", Cr, [t[23] ||= w("summary", null, "执行结果字段", -1), w("pre", null, j(JSON.stringify(Z.value.result_summary, null, 2)), 1)])) : g("", !0)
					], 512), [[re, k(D) === "artifacts"]])
				], 512),
				w("footer", wr, [w("small", null, "时间按浏览器时区显示 · " + j(k(xe)), 1), ge.value && k(D) !== "artifacts" ? (r(), I("button", {
					key: 0,
					type: "button",
					onClick: at
				}, "有 " + j(ge.value) + " 条新记录，回到底部", 1)) : k(z) || k(B) || k(V) ? (r(), I("small", Tr, "正在同步记录…")) : g("", !0)])
			], 64)) : g("", !0)
		], 544)]));
	}
});
// ../../../../../code/personal/gpt/turb-gpt-free-register/frontend/node_modules/reka-ui/dist/shared/useGraceArea.js
function Dr(e, t) {
	let n = ot(!1, 300);
	Ke(() => {
		n.value = !1;
	});
	let r = F(null), i = Ge();
	function a() {
		r.value = null, n.value = !1;
	}
	function o(e, t) {
		if (!t) return;
		let i = e.currentTarget, a = {
			x: e.clientX,
			y: e.clientY
		}, o = kr(a, Or(a, i.getBoundingClientRect()), 1), s = Ar(t.getBoundingClientRect()), c = Mr([...o, ...s]);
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
				}, c = e.value?.contains(o) || t.value?.contains(o), l = !jr(s, r.value), u = !!o.closest("[data-grace-area-trigger]");
				c ? a() : (l || u) && (a(), i.trigger());
			}, s = e.value?.ownerDocument;
			s?.addEventListener("pointermove", o), n(() => s?.removeEventListener("pointermove", o));
		}
	}), {
		isPointerInTransit: n,
		onPointerExit: i.on
	};
}
function Or(e, t) {
	let n = Math.abs(t.top - e.y), r = Math.abs(t.bottom - e.y), i = Math.abs(t.right - e.x), a = Math.abs(t.left - e.x);
	switch (Math.min(n, r, i, a)) {
		case a: return "left";
		case i: return "right";
		case n: return "top";
		case r: return "bottom";
		default: throw Error("unreachable");
	}
}
function kr(e, t, n = 5) {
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
function Ar(e) {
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
function jr(e, t) {
	let { x: n, y: r } = e, i = !1;
	for (let e = 0, a = t.length - 1; e < t.length; a = e++) {
		let o = t[e].x, s = t[e].y, c = t[a].x, l = t[a].y;
		s > r != l > r && n < (c - o) * (r - s) / (l - s) + o && (i = !i);
	}
	return i;
}
function Mr(e) {
	let t = e.slice();
	return t.sort((e, t) => e.x < t.x ? -1 : e.x > t.x ? 1 : e.y < t.y ? -1 : +(e.y > t.y)), Nr(t);
}
function Nr(e) {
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
var [Pr, Fr] = /*#__PURE__*/ qe("HoverCardRoot"), Ir = /* @__PURE__ */ n({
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
		let n = e, a = t, { openDelay: o, closeDelay: s, enableTouch: c } = N(n);
		at();
		let l = Je(n, "open", a, {
			defaultValue: n.defaultOpen,
			passive: n.open === void 0
		}), u = F(0), f = F(0), p = F(!1), m = F(!1), h = F(!1), g = F();
		function _() {
			clearTimeout(f.value), u.value = window.setTimeout(() => l.value = !0, o.value);
		}
		function v() {
			clearTimeout(u.value), !p.value && !m.value && (f.value = window.setTimeout(() => l.value = !1, s.value));
		}
		function y() {
			clearTimeout(u.value), l.value = !1;
		}
		return Fr({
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
		}), (e, t) => (r(), C(k(Ze), null, {
			default: i(() => [d(e.$slots, "default", { open: k(l) })]),
			_: 3
		}));
	}
});
// ../../../../../code/personal/gpt/turb-gpt-free-register/frontend/node_modules/reka-ui/dist/HoverCard/utils.js
function Lr(e) {
	return (t) => t.pointerType === "touch" ? void 0 : e();
}
function Rr(e) {
	let t = [], n = document.createTreeWalker(e, NodeFilter.SHOW_ELEMENT, { acceptNode: (e) => e.tabIndex >= 0 ? NodeFilter.FILTER_ACCEPT : NodeFilter.FILTER_SKIP });
	for (; n.nextNode();) t.push(n.currentNode);
	return t;
}
// ../../../../../code/personal/gpt/turb-gpt-free-register/frontend/node_modules/reka-ui/dist/HoverCard/HoverCardContentImpl.js
var zr = /* @__PURE__ */ n({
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
		let a = e, o = n, s = Xe(a), { forwardRef: u, currentElement: p } = at(), h = Pr(), { isPointerInTransit: g, onPointerExit: _ } = Dr(h.triggerElement, p);
		Ye(h.isPointerInTransitRef, g, { direction: "rtl" }), _(() => {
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
			p.value && (document.addEventListener("pointerup", b), Rr(p.value).forEach((e) => e.setAttribute("tabindex", "-1"))), st(window, "scroll", (e) => {
				e.target?.contains(h.triggerElement.value) && h.onDismiss();
			}, { capture: !0 });
		}), l(() => {
			document.removeEventListener("pointerup", b), h.hasSelectionRef.value = !1, h.isPointerDownOnContentRef.value = !1;
		}), (e, t) => (r(), C(k(Qe), {
			"as-child": "",
			"disable-outside-pointer-events": !1,
			onEscapeKeyDown: t[1] ||= (e) => o("escapeKeyDown", e),
			onPointerDownOutside: t[2] ||= (e) => o("pointerDownOutside", e),
			onFocusOutside: t[3] ||= O((e) => o("focusOutside", e), ["prevent"]),
			onDismiss: k(h).onDismiss
		}, {
			default: i(() => [f(k(nt), D({
				...k(s),
				...e.$attrs
			}, {
				ref: k(u),
				"data-state": k(h).open.value ? "open" : "closed",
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
					e.currentTarget.contains(e.target) && (v.value = !0), k(h).hasSelectionRef.value = !1, k(h).isPointerDownOnContentRef.value = !0;
				}
			}), {
				default: i(() => [d(e.$slots, "default")]),
				_: 3
			}, 16, ["data-state", "style"])]),
			_: 3
		}, 8, ["onDismiss"]));
	}
}), Br = /* @__PURE__ */ n({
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
		let n = et(e, t), { forwardRef: a } = at(), o = Pr();
		return (t, s) => (r(), C(k(rt), { present: e.forceMount || k(o).open.value }, {
			default: i(() => [f(zr, D(k(n), {
				ref: k(a),
				onPointerenter: s[0] ||= (e) => k(Lr)(k(o).onOpen)(e)
			}), {
				default: i(() => [d(t.$slots, "default")]),
				_: 3
			}, 16)]),
			_: 3
		}, 8, ["present"]));
	}
}), Vr = /* @__PURE__ */ n({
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
		return (e, n) => (r(), C(k(tt), S(p(t)), {
			default: i(() => [d(e.$slots, "default")]),
			_: 3
		}, 16));
	}
}), Hr = /* @__PURE__ */ n({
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
		let { forwardRef: t, currentElement: n } = at(), a = Pr();
		a.triggerElement = n;
		function o() {
			setTimeout(() => {
				!a.isPointerInTransitRef.value && !a.open.value && a.onClose();
			}, 0);
		}
		function s(e) {
			a.enableTouch.value && e.pointerType === "touch" && (a.open.value ? a.onDismiss() : a.onOpenChange(!0));
		}
		return (n, c) => (r(), C(k(it), {
			"as-child": "",
			reference: e.reference
		}, {
			default: i(() => [f(k($e), {
				ref: k(t),
				"as-child": e.asChild,
				as: e.as,
				"data-state": k(a).open.value ? "open" : "closed",
				"data-grace-area-trigger": "",
				onPointerenter: c[0] ||= (e) => k(Lr)(k(a).onOpen)(e),
				onPointerleave: c[1] ||= (e) => k(Lr)(o)(e),
				onPointerup: s,
				onFocus: c[2] ||= (e) => k(a).onOpen(),
				onBlur: c[3] ||= (e) => k(a).onClose()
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
}), Ur = [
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
		types: Object.keys(Me)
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
function Wr(e, t) {
	let n = G("task_type", e);
	return n === e && t ? t : n;
}
function Gr(e, t = [], n = "") {
	let r = new Map(e.map((e) => [e.value, e])), i = /* @__PURE__ */ new Set([
		...Object.keys(ae.task_type),
		...Object.keys(Me),
		...r.keys(),
		...t
	]);
	i.delete("");
	let a = n.trim().toLowerCase(), o = new Set(Ur.flatMap((e) => e.types)), s = {
		key: "other",
		label: "其他类型",
		types: [...i].filter((e) => !o.has(e))
	};
	return [...Ur, s].map(({ key: e, label: t, types: n }) => ({
		key: e,
		label: t,
		options: n.filter((e) => i.has(e)).map((e) => {
			let t = r.get(e);
			return {
				value: e,
				label: Wr(e, t?.label),
				count: t?.count
			};
		}).filter((e) => `${t} ${e.label} ${e.value}`.toLowerCase().includes(a))
	})).filter((e) => e.options.length);
}
// src/features/tasks/filterDefinitions.ts
var Kr = [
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
function qr(e, t) {
	return e.fields.some((e) => !!t[e]);
}
function Jr(e, t, n) {
	if (e.kind === "date-range") {
		let e = t.created_from, n = t.created_to;
		return e && n ? `创建日期 ${e} 至 ${n}` : e ? `创建日期自 ${e}` : n ? `创建日期截至 ${n}` : "";
	}
	let r = t[e.fields[0]];
	if (!r || e.kind !== "select") return r;
	let i = e.group || "", a = n[i] || [];
	return e.key === "type" ? Yr(r).map((e) => Wr(e, a.find((t) => t.value === e)?.label)).join("、") : a.find((e) => e.value === r)?.label || r.split(",").map((e) => {
		let t = e.trim();
		return a.find((e) => e.value === t)?.label || G(i, t);
	}).join("、");
}
function Yr(e) {
	return [...new Set(e.split(",").map((e) => e.trim()).filter(Boolean))];
}
function Xr(e, t) {
	let n = { ...t };
	for (let t of e.fields) n[t] = "";
	return n;
}
// src/features/tasks/TaskTypeFilter.vue?vue&type=script&setup=true&lang.ts
var Zr = {
	key: 0,
	class: "tc-type-categories",
	role: "group",
	"aria-label": "任务分类"
}, Qr = ["aria-pressed", "onClick"], $r = ["aria-label"], ei = { class: "tc-type-results" }, ti = {
	key: 0,
	role: "status"
}, ni = ["aria-label"], ri = { class: "tc-type-heading" }, ii = ["onClick"], ai = { class: "tc-type-options" }, oi = ["title"], si = ["value"], ci = { class: "tc-filter-option-label" }, li = {
	key: 0,
	class: "tc-filter-option-count"
}, ui = { class: "tc-filter-footer" }, di = { role: "status" }, fi = ["disabled"], pi = /*#__PURE__*/ P(/* @__PURE__ */ n({
	__name: "TaskTypeFilter",
	props: {
		value: {},
		facets: {}
	},
	emits: ["apply"],
	setup(e, { emit: t }) {
		let n = e, i = t, c = A(() => Yr(n.value)), l = F([]), u = F(""), d = A(() => !u.value.trim()), f = A(() => Gr(n.facets, [...c.value, ...l.value], u.value)), p = F(""), m = A(() => f.value.find((e) => e.key === p.value) || f.value[0]), h = A(() => d.value && m.value ? [m.value] : f.value);
		a(c, (e) => {
			l.value = [...e], p.value = Gr(n.facets, e).find((t) => t.options.some((t) => t.value === e[0]))?.key || "";
		}, { immediate: !0 });
		function _(e) {
			return e.filter((e) => l.value.includes(e.value)).length;
		}
		function v(e) {
			let t = e.map((e) => e.value);
			l.value = _(e) === e.length ? l.value.filter((e) => !t.includes(e)) : [.../* @__PURE__ */ new Set([...l.value, ...t])];
		}
		return (e, t) => (r(), I("form", {
			class: "tc-type-filter",
			onSubmit: t[3] ||= O((e) => i("apply", l.value.join(",")), ["prevent"])
		}, [
			o(w("input", {
				"onUpdate:modelValue": t[0] ||= (e) => u.value = e,
				"aria-label": "搜索任务类型",
				placeholder: "搜索类型名称或代码",
				type: "search",
				autocomplete: "off"
			}, null, 512), [[te, u.value]]),
			w("div", { class: b(["tc-type-body", { "is-searching": !d.value }]) }, [d.value ? (r(), I("div", Zr, [(r(!0), I(y, null, s(f.value, (e) => (r(), I("button", {
				key: e.key,
				type: "button",
				"aria-pressed": e.key === m.value?.key,
				onClick: (t) => p.value = e.key
			}, [L(j(e.label) + " ", 1), _(e.options) ? (r(), I("span", {
				key: 0,
				"aria-label": `已选 ${_(e.options)} 项`
			}, j(_(e.options)), 9, $r)) : g("", !0)], 8, Qr))), 128))])) : g("", !0), w("div", ei, [h.value.length ? g("", !0) : (r(), I("p", ti, "没有匹配的任务类型")), (r(!0), I(y, null, s(h.value, (e) => (r(), I("section", {
				key: e.key,
				"aria-label": e.label
			}, [w("div", ri, [w("h3", null, j(e.label), 1), d.value ? (r(), I("button", {
				key: 0,
				class: "ui-link",
				type: "button",
				onClick: (t) => v(e.options)
			}, j(_(e.options) === e.options.length ? "取消全选本组" : "全选本组"), 9, ii)) : g("", !0)]), w("div", ai, [(r(!0), I(y, null, s(e.options, (e) => (r(), I("label", {
				key: e.value,
				class: "tc-filter-option",
				title: e.value
			}, [
				o(w("input", {
					"onUpdate:modelValue": t[1] ||= (e) => l.value = e,
					type: "checkbox",
					value: e.value
				}, null, 8, si), [[ee, l.value]]),
				w("span", ci, j(e.label), 1),
				e.count == null ? g("", !0) : (r(), I("span", li, j(e.count), 1))
			], 8, oi))), 128))])], 8, ni))), 128))])], 2),
			w("div", ui, [
				w("span", di, j(l.value.length ? `已选 ${l.value.length} 种类型` : "全部类型"), 1),
				w("button", {
					type: "button",
					disabled: !l.value.length,
					onClick: t[2] ||= (e) => l.value = []
				}, "清空选择", 8, fi),
				t[4] ||= w("button", { type: "submit" }, "应用筛选", -1)
			])
		], 32));
	}
}), [["__scopeId", "data-v-760fb92d"]]), mi = {
	key: 0,
	class: "tc-filter-field"
}, hi = ["for"], gi = [
	"id",
	"value",
	"inputmode",
	"placeholder"
], _i = ["aria-label"], vi = ["aria-label"], yi = ["name", "checked"], bi = { class: "tc-filter-option-label" }, xi = [
	"name",
	"value",
	"checked",
	"onChange",
	"onClick"
], Si = { class: "tc-filter-option-label" }, Ci = {
	key: 0,
	class: "tc-filter-option-count"
}, wi = {
	key: 1,
	class: "tc-filter-hint"
}, Ti = {
	key: 2,
	class: "tc-filter-date-range"
}, Ei = { class: "tc-filter-field" }, Di = ["for"], Oi = ["id", "value"], ki = { class: "tc-filter-field" }, Ai = ["for"], ji = ["id", "value"], Mi = { class: "tc-filter-footer" }, Ni = ["disabled"], Pi = /* @__PURE__ */ n({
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
				...Object.keys(ae[e] || {}),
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
				text: e === "status" && p[t] || r.get(t)?.label || (t.includes(",") ? Jr(n.column, {
					...n.modelValue,
					[u.value]: t
				}, n.facets) : G(e, t)),
				count: r.get(t)?.count
			}));
		}), _ = A(() => {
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
			i("update:modelValue", Xr(n.column, n.modelValue)), i("done");
		}
		return (t, n) => e.column.key === "type" ? (r(), C(pi, {
			key: 0,
			value: e.modelValue.type,
			facets: e.facets.task_type || [],
			onApply: n[0] ||= (e) => {
				v("type", e), i("done");
			}
		}, null, 8, ["value", "facets"])) : (r(), I("form", {
			key: 1,
			class: "tc-filter-fields",
			onSubmit: n[7] ||= O((e) => i("done"), ["prevent"])
		}, [e.column.kind === "search" ? (r(), I("div", mi, [w("label", { for: `${k(c)}-search` }, j(e.column.key === "task_id" ? "任务 ID" : e.column.label), 9, hi), w("input", {
			id: `${k(c)}-search`,
			value: d.value,
			type: "search",
			inputmode: e.column.key === "task_id" ? "numeric" : void 0,
			placeholder: e.column.placeholder,
			onInput: n[1] ||= (e) => v(u.value, e.target.value)
		}, null, 40, gi)])) : e.column.kind === "select" ? (r(), I(y, { key: 1 }, [m.value.length > 8 ? o((r(), I("input", {
			key: 0,
			"onUpdate:modelValue": n[2] ||= (e) => l.value = e,
			type: "search",
			class: "list-filter-search",
			"aria-label": `搜索${e.column.label}选项`,
			placeholder: "筛选选项...",
			autocomplete: "off"
		}, null, 8, _i)), [[te, l.value]]) : g("", !0), w("div", {
			class: "tc-filter-options",
			role: "radiogroup",
			"aria-label": e.column.label
		}, [
			l.value.trim() ? g("", !0) : (r(), I("label", {
				key: 0,
				class: b(["tc-filter-option", { "is-selected": !d.value }])
			}, [w("input", {
				type: "radio",
				name: k(c),
				value: "",
				checked: !d.value,
				onChange: n[3] ||= (e) => v(u.value, ""),
				onClick: n[4] ||= (e) => x("", e)
			}, null, 40, yi), w("span", bi, j(f[e.column.group || ""] || "全部"), 1)], 2)),
			(r(!0), I(y, null, s(_.value, (e) => (r(), I("label", {
				key: e.value,
				class: b(["tc-filter-option", { "is-selected": d.value === e.value }])
			}, [
				w("input", {
					type: "radio",
					name: k(c),
					value: e.value,
					checked: d.value === e.value,
					onChange: (t) => v(u.value, e.value),
					onClick: (t) => x(e.value, t)
				}, null, 40, xi),
				w("span", Si, j(e.text), 1),
				e.count == null ? g("", !0) : (r(), I("span", Ci, j(e.count), 1))
			], 2))), 128)),
			_.value.length ? g("", !0) : (r(), I("p", wi, "没有匹配的选项"))
		], 8, vi)], 64)) : (r(), I("div", Ti, [
			n[8] ||= w("p", { class: "tc-filter-hint" }, "按创建日期筛选任务。", -1),
			w("div", Ei, [w("label", { for: `${k(c)}-from` }, "创建日期起", 8, Di), w("input", {
				id: `${k(c)}-from`,
				value: e.modelValue.created_from,
				type: "date",
				onInput: n[5] ||= (e) => v("created_from", e.target.value)
			}, null, 40, Oi)]),
			w("div", ki, [w("label", { for: `${k(c)}-to` }, "创建日期止", 8, Ai), w("input", {
				id: `${k(c)}-to`,
				value: e.modelValue.created_to,
				type: "date",
				onInput: n[6] ||= (e) => v("created_to", e.target.value)
			}, null, 40, ji)])
		])), w("div", Mi, [w("button", {
			type: "button",
			class: "ui-link",
			disabled: !k(qr)(e.column, e.modelValue),
			onClick: S
		}, "清除此列", 8, Ni), n[9] ||= w("button", {
			type: "submit",
			class: "ui-button"
		}, "完成", -1)])], 32));
	}
}), Fi = { class: "tc-mobile-filters" }, Ii = { class: "tc-filter-column-picker" }, Li = ["value"], Ri = /* @__PURE__ */ n({
	__name: "TaskFilters",
	props: {
		modelValue: {},
		facets: {},
		open: { type: Boolean }
	},
	emits: ["update:modelValue", "update:open"],
	setup(e, { emit: t }) {
		let n = e, a = t, c = F(Kr[0].key), l = A(() => Kr.find((e) => e.key === c.value)), u = A(() => Kr.filter((e) => qr(e, n.modelValue)).length);
		return (t, n) => (r(), I("div", Fi, [f(Z, {
			label: "任务条件",
			wide: c.value === "type",
			"trigger-label": u.value ? `筛选（${u.value}）` : "筛选",
			active: u.value > 0,
			open: e.open,
			"onUpdate:open": n[3] ||= (e) => a("update:open", e)
		}, {
			default: i(() => [w("label", Ii, [n[4] ||= L("筛选列", -1), o(w("select", { "onUpdate:modelValue": n[0] ||= (e) => c.value = e }, [(r(!0), I(y, null, s(k(Kr), (t) => (r(), I("option", {
				key: t.key,
				value: t.key
			}, j(t.label) + j(k(qr)(t, e.modelValue) ? " · 已筛选" : ""), 9, Li))), 128))], 512), [[_, c.value]])]), (r(), C(Pi, {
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
}), zi = /* @__PURE__ */ n({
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
			active: k(qr)(e.column, e.modelValue),
			summary: k(Jr)(e.column, e.modelValue, e.facets),
			open: e.open,
			"onUpdate:open": a[2] ||= (e) => n("update:open", e)
		}, {
			default: i(() => [f(Pi, {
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
}), Bi = /* @__PURE__ */ new Set([
	"failed",
	"attention_required",
	"request_unknown",
	"manual_reconcile",
	"password_confirmation_pending"
]), Vi = /* @__PURE__ */ new Set([
	"running",
	"waiting",
	"stopping",
	"cancelling",
	"settling"
]), Hi = /* @__PURE__ */ new Set([
	"cancelled",
	"stopped",
	"interrupted"
]), Ui = {
	email_verification_pending: "待验证或补全",
	credential_pending_confirmation: "凭证待核验"
};
function Wi(e, t, n) {
	let r = `${e === "status" ? "执行状态" : "目标状态"}：${G(e, t)}${t ? `（${t}）` : ""}`;
	return n && n !== t ? `${r} · 原始状态：${n}` : r;
}
function Gi(e) {
	return e.next_actions?.some((e) => e.action === "await_child") ? "等待子任务" : "等待中";
}
function Ki(e) {
	let t = String(e.status || ""), n = String(e.target_status || ""), r = {
		label: G("status", t),
		tone: le(t),
		title: Wi("status", t, e.internal_status)
	};
	e.debug_pause ? (r.label = "已暂停", r.tone = "warning", r.secondary = "等待结束调试", r.title = `调试暂停 · ${r.title}`) : ["queued", "pending"].includes(t) ? (r.label = "排队中", r.tone = "warning", r.secondary = ie(e) || void 0) : Vi.has(t) ? (r.label = "进行中", t === "waiting" && (r.secondary = ie(e) || Gi(e)), ["stopping", "cancelling"].includes(t) && (r.secondary = "停止中"), t === "settling" && (r.secondary = "收尾中")) : t === "success" ? r.label = "已完成" : t === "partial_success" ? r.label = "部分完成" : Bi.has(t) ? (r.label = "失败", r.tone = "danger") : Hi.has(t) && (r.label = "已停止");
	let i = !e.debug_pause && (Bi.has(n) && Bi.has(t) || n === "completed" && t === "success" || n === "in_progress" && Vi.has(t) || n === "pending" && [
		"queued",
		"pending",
		"waiting"
	].includes(t) || n === "cancelled" && ["cancelled", "stopped"].includes(t));
	return {
		execution: r,
		target: !n || i ? null : {
			label: Ui[n] || G("target_status", n),
			tone: le(n),
			title: Wi("target_status", n, e.internal_target_status)
		}
	};
}
// src/features/tasks/resultSummary.ts
var Q = (e, t = "neutral", n) => ({
	label: e,
	...n ? { secondary: n } : {},
	tone: t
}), qi = (e) => Array.isArray(e) ? e.map(U) : [], $ = (e) => String(e || "").toLowerCase(), Ji = /* @__PURE__ */ new Set([
	"unknown",
	"request_unknown",
	"attention_required",
	"manual_reconcile",
	"unconfirmed",
	"password_confirmation_pending",
	"credential_pending_confirmation"
]), Yi = /* @__PURE__ */ new Set([
	"failed",
	"error",
	"deactivated"
]);
function Xi(e) {
	return e.response === "not_received" || ["confirmed_failure", "unconfirmed"].includes(e.business_result) || e.local_result === "save_failed";
}
function Zi(e) {
	return qi(e.account_promotions).some((e) => e.plan && e.kind) || [
		"plus_promo_kind",
		"plus_promo_eligible",
		"plus_trial_eligible",
		"plus_discount_eligible",
		"plus_promo_discount_percentage",
		"plus_trial_discount_percentage"
	].some((t) => e[t] != null);
}
function Qi(e) {
	let t = U(e.result_summary), n = e.diagnostic_state === "ready" ? e.diagnostic : null;
	return e.status === "success" && !e.error_message && !e.error_code && !e.error_info && !Ji.has($(e.internal_status)) && !Ji.has($(t.status)) && !Yi.has($(t.status)) && ![
		"not_created",
		"email_verification_pending",
		"credential_pending_confirmation",
		"in_progress",
		"deactivated",
		"account_deactivated"
	].includes($(e.target_status)) && (!n || !n.primary && !n.issues.length && !n.actions.some(Xi));
}
function $i(e) {
	let t = U(e.result_summary), n = {
		...e,
		error_message: void 0,
		error_info: void 0,
		error_code: void 0
	};
	if (e.task_type === "plan_check") {
		let r = Array.isArray(t.plan_check_countries) && !t.plan_check_countries.length, i = r ? [] : qi(t.plan_check_country_results).filter((e) => e.country), a = i.filter((e) => Zi(U(e.result))), o = typeof (t.current_plan_type || t.plan_type) == "string" ? String(t.current_plan_type || t.plan_type) : "", s = Zi(t) || a.length ? [oe({
			...n,
			result_summary: {
				...t,
				current_plan_type: o,
				plan_check_country_results: a
			}
		})] : [
			o ? `套餐 ${o}` : "",
			...qi(t.country_failures).map((e) => e.country && e.summary ? `${e.country}：${e.summary}` : ""),
			!r && Array.isArray(t.failed_countries) && t.failed_countries.length ? `失败国家：${t.failed_countries.map((e) => typeof e == "string" ? e : String(U(e).country || "")).filter(Boolean).join("、")}` : ""
		].filter(Boolean);
		if (i.length !== a.length && (Zi(t) || a.length)) {
			let e = ia(n, "查询失败");
			s[0] = [[
				o ? `套餐 ${o}` : "",
				e.label,
				e.secondary
			].filter(Boolean).join(" · "), ...s[0].split("\n").slice(1)].join("\n");
		}
		for (let t of i.filter((e) => !Zi(U(e.result)))) {
			let n = U(t.result), r = Object.keys(n).length > 0 && !!t.last_success_at, i = t.status !== "success" && r || ["queued", "running"].includes(String(e.status)), a = [`${String(t.country).toUpperCase()}${i ? "（历史）" : ""}`], o = n.current_plan_type || n.plan_type;
			a.push((t.status === "success" || r) && typeof o == "string" ? `套餐 ${o}` : G("status", t.status)), (t.error || t.http_status) && a.push(`本次查询${t.status === "cancelled" ? "取消" : "失败"}: ${t.error || `HTTP ${t.http_status}`}`), t.checked_at && a.push(`查询于 ${Ne(t.checked_at)}`), r && i && a.push(`显示上次成功快照；上次成功查询: ${Ne(t.last_success_at)}`), s.push(a.join("\n"));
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
		let r = n.flatMap(([e, n, r]) => typeof t[e] == "number" && Number.isSafeInteger(t[e]) && Number(t[e]) >= 0 ? [`${n} ${t[e]}${r}`] : []), i = Array.isArray(t.reasons) ? qi(t.reasons) : Object.entries(U(t.reasons)).map(([e, t]) => ({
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
	return e.task_type === "deactivation_mail" && typeof t.detected == "boolean" ? [t.detected ? "发现封号邮件" : "未发现封号邮件"] : e.task_type === "email_change" && t.email_change_confirmed === !0 && typeof U(t.post_change_live_check).accepted == "boolean" || e.task_type === "codex_retry" && t.ok === !0 && [
		"success",
		"failed",
		"cancelled"
	].includes($(U(t.sub2api_sync).status)) || e.task_type === "codex_token_refresh" && t.ok === !0 && t.sub2_sync === "failed" ? [oe(n)] : e.task_type === "sub2api_manual_upload" && t.uploaded === !0 && (e.status !== "success" || t.ok === !1) ? ["上传已完成，回写待确认"] : [];
}
function ea(e) {
	let t = $i(e), n = e.diagnostic;
	e.diagnostic_state === "ready" && n && (n.primary || n.issues.length || n.actions.some(Xi) || !Qi(e)) && t.push(...[n.primary, ...n.issues].flatMap((e) => e ? [H(e.reason_code)] : []), ...z(n));
	let r = e.error_info;
	return (r?.summary || r?.cause_summary || e.error_message) && t.push(R(r, e.error_message)), t.push(...[
		e.error_message,
		e.error_code,
		r?.display_code,
		r?.cause_display_code,
		r?.code,
		r?.cause_code
	].filter((e) => typeof e == "string" && !!e)), e.diagnostic_state === "stale" && (t.length || !Qi(e)) && t.push("诊断已过期，来源已变化，待重新核对"), [...new Set(t.filter(Boolean))];
}
function ta(e) {
	let t = e.error_info;
	if (!t) return !1;
	for (let e of ["cause_code", "code"]) {
		let n = $(t[e]).trim();
		if (n) {
			if (Ji.has(n) || ["unknown.unclassified", "task.pending"].includes(n) || /(?:_receipt_missing|_failure_diagnostics_missing|_evidence_missing|_unconfirmed|_request_unknown|\.confirmation|\.safety)$/.test(n)) return !1;
			if (ze({ [e]: n }) !== ze()) return !0;
		}
	}
	return !1;
}
var na = {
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
}, ra = {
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
function ia(e, t) {
	let n = U(e.result_summary), r = $(e.status), i = Array.isArray(n.plan_check_countries) && n.plan_check_countries.length === 0, a = i ? [] : qi(n.plan_check_country_results).filter((e) => e.country), o = a.length ? a.filter((e) => e.status === "success").length : Number(n.country_success_count || 0), s = a.length ? a.filter((e) => ["failed", "cancelled"].includes($(e.status))).length : !i && Array.isArray(n.failed_countries) ? n.failed_countries.length : 0, c = a.length || (i ? 0 : Number(n.country_total_count || 0)), l = a.length ? a.flatMap((e) => {
		let t = e.status === "success", n = U(e.result);
		return !t && !e.last_success_at ? [] : qi(n.account_promotions).map((e) => ({
			...e,
			stale: !t || e.stale === !0
		}));
	}) : qi(n.account_promotions), u = l.some((e) => e.stale === !0) || a.some((e) => e.status !== "success" && e.last_success_at && Object.keys(U(e.result)).length > 0);
	if (s > 0 && o > 0 || !i && n.plan_check_partial === !0) return Q("部分失败", "warning", u ? "含历史数据" : void 0);
	if (c > 0 && s >= c) return u ? Q("查询失败", "danger", "含历史数据") : Q(t, "danger");
	if (ta(e)) return Q(t, "danger");
	if (Ji.has(r) || Ji.has($(e.internal_status)) || Ji.has($(n.status))) return Q("查询待确认", "warning", u ? "含历史数据" : void 0);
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
function aa(e, t) {
	let n = J(e);
	if (n) return n;
	let r = U(e.result_summary), i = $(e.status), a = e.task_type, o = t && [...t].length <= 10 ? t : "执行异常";
	if (e.debug_pause) return Q("调试已暂停", "warning");
	if (["queued", "pending"].includes(i)) {
		let t = e.admission_wait_reasons?.[0]?.code || e.admission_wait_reason || "";
		return Q(na[String(t)] || "等待执行", "warning");
	}
	if (i === "waiting") {
		let t = e.admission_wait_reasons?.[0]?.code || e.admission_wait_reason || "";
		return Q(na[String(t)] || Gi(e), "warning");
	}
	if (i === "running") return Q("执行中", "active");
	if (["stopping", "cancelling"].includes(i)) return Q("正在停止", "warning");
	if (i === "settling") return Q("正在收尾", "active");
	if (a === "email_change" && r.email_change_confirmed === !0) return Q("邮箱已换绑", "success", U(r.post_change_live_check).accepted ? "刷新已排队" : "刷新待处理");
	if (a === "codex_retry" && r.ok === !0) {
		let e = $(U(r.sub2api_sync).status);
		return e === "failed" ? Q("授权成功", "warning", "同步失败") : e === "cancelled" ? Q("授权成功", "warning", "同步已停止") : e === "success" ? Q("授权成功", "success", "同步已完成") : Q("授权成功", "success", r.credential_confirmed === !0 ? "凭证已确认" : void 0);
	}
	if (a === "codex_token_refresh" && r.ok === !0) return Q("令牌已刷新", r.sub2_sync === "failed" ? "warning" : "success", r.sub2_sync === "failed" ? "同步失败" : void 0);
	if (a === "sub2api_manual_upload" && r.uploaded === !0 && (i !== "success" || r.ok === !1)) return Q("上传已完成", "warning", "回写待确认");
	if (a === "sub2api_sync" && r.superseded === !0) return Q("新凭证已接续");
	if (a === "plan_check") return ia(e, o);
	if (i === "cancelled") return Q("已取消");
	if (["stopped", "interrupted"].includes(i)) return Q("执行已中断", "warning");
	if (ta(e)) return Q(o, "danger");
	if (Ji.has(i) || Ji.has($(e.internal_status)) || Ji.has($(r.status))) return Q("结果待确认", "warning");
	if (["deactivated", "account_deactivated"].includes($(e.target_status)) || i === "deactivated") return Q("账号已停用", "danger");
	let s = a === "sub2api_scan" || a === "c2a_scan";
	if (e.error_message || e.error_info || Yi.has(i) || !s && r.ok === !1) return Q(o, "danger");
	if (i === "partial_success") return Q("部分完成", "warning");
	if (s) return i === "success" ? Q(a === "c2a_scan" && r.continuation_only === !0 ? "接续检查完成" : ra[a], "success") : Q("扫描未完成", "warning");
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
	return a === "deactivation_mail" && typeof r.detected == "boolean" ? Q(r.detected ? "发现封号邮件" : "未见封号邮件", r.detected ? "warning" : "neutral") : a === "live_check" && r.ok === !0 ? Q("账号正常", "success") : a === "token_refresh" && r.ok === !0 ? Q("令牌已刷新", "success") : i === "success" || r.ok === !0 ? Q(ra[a] || "任务已完成", "success") : Q("结果未记录");
}
function oa(e, t = "执行异常") {
	let n = Qi(e), r = aa(e.diagnostic_state === "stale" && n ? {
		...e,
		diagnostic_state: "legacy",
		diagnostic: null
	} : e, t);
	return n && r.tone === "success" && !$i(e).length ? Q("成功", "success") : r;
}
// src/features/tasks/TaskResultCell.vue?vue&type=script&setup=true&lang.ts
var sa = ["aria-describedby"], ca = /*#__PURE__*/ P(/* @__PURE__ */ n({
	__name: "TaskResultCell",
	props: { task: {} },
	setup(e) {
		let t = e, n = h(), a = A(() => oa(t.task, ze(t.task.error_info))), o = A(() => ea(t.task));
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
		return (e, t) => o.value.length ? (r(), C(k(Ir), {
			key: 0,
			"open-delay": 150,
			"close-delay": 150,
			"enable-touch": ""
		}, {
			default: i(({ open: e }) => [f(k(Hr), { "as-child": "" }, {
				default: i(() => [w("button", {
					type: "button",
					class: "tc-result-trigger",
					"aria-describedby": e ? k(n) : void 0,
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
				])], 40, sa)]),
				_: 2
			}, 1024), f(k(Vr), null, {
				default: i(() => [f(k(Br), {
					id: k(n),
					class: "tc-result-popover list-result-details",
					role: "tooltip",
					side: "top",
					align: "start",
					"side-offset": 6,
					"collision-padding": 12,
					"hide-when-detached": ""
				}, {
					default: i(() => [(r(!0), I(y, null, s(o.value, (e, t) => (r(), I("p", { key: t }, j(e), 1))), 128))]),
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
}), [["__scopeId", "data-v-88cbc233"]]), la = ["aria-busy"], ua = ["title"], da = [
	"checked",
	"indeterminate",
	"disabled"
], fa = {
	"data-label": "选择",
	class: "ui-col-check"
}, pa = [
	"checked",
	"aria-label",
	"onChange"
], ma = { "data-label": "ID" }, ha = ["onClick"], ga = { "data-label": "类型" }, _a = { "data-label": "目标" }, va = { key: 0 }, ya = {
	key: 1,
	class: "tc-muted-placeholder"
}, ba = {
	key: 1,
	class: "tc-muted-placeholder",
	"aria-label": "无目标"
}, xa = { "data-label": "执行状态" }, Sa = ["title"], Ca = ["title"], wa = { "data-label": "目标状态" }, Ta = ["title"], Ea = {
	key: 1,
	class: "tc-cell-line tc-muted-placeholder",
	"aria-label": "无额外目标状态"
}, Da = { "data-label": "批次 / 触发" }, Oa = ["onClick"], ka = { "data-label": "运行次数" }, Aa = { "data-label": "当前步骤" }, ja = {
	"data-label": "创建 / 完成",
	class: "ui-time"
}, Ma = { "data-label": "结果 / 错误" }, Na = { "data-label": "操作" }, Pa = { class: "ui-row-actions tc-row-actions" }, Fa = ["onClick"], Ia = ["disabled", "onClick"], La = ["disabled", "onClick"], Ra = ["disabled", "onClick"], za = /* @__PURE__ */ n({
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
		let a = e, o = n, c = A(() => a.items.length > 0 && a.items.every((e) => a.selected.has(e.id))), l = A(() => !c.value && a.items.some((e) => a.selected.has(e.id))), u = A(() => a.items.map((e) => ({
			task: e,
			...Ki(e)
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
		function ee(e) {
			return _e(e) || e.current_stage_label || G("stage", e.current_stage);
		}
		function T(e) {
			return [
				e.current_stage_label || G("stage", e.current_stage),
				_e(e),
				W(e.duration_ms)
			].filter(Boolean).join(" · ");
		}
		function E(e) {
			return String(e.bulk_batch_id || U(e.bulk_context).batch_id || "");
		}
		function D(e) {
			return String(e.bulk_round_id || U(e.bulk_context).round_id || "");
		}
		return t({ resetColumns: v }), (t, n) => (r(), I("div", {
			class: "ui-table-scroll tc-table-scroll",
			tabindex: "0",
			"aria-label": "任务列表，可横向滚动",
			"aria-busy": e.loading
		}, [w("table", {
			class: "ui-table ui-table--sticky-end ui-table--cards tc-table",
			style: ne({ "--ui-table-width": `${k(m).reduce((e, t) => e + t, 0)}px` })
		}, [
			n[3] ||= w("caption", { class: "ui-sr-only" }, "任务中心列表，选择任务可批量操作", -1),
			w("colgroup", null, [(r(!0), I(y, null, s(k(m), (e, t) => (r(), I("col", {
				key: t,
				style: ne({ width: `${e}px` })
			}, null, 4))), 128))]),
			w("thead", null, [w("tr", null, [(r(), I(y, null, s(d, (t, i) => w("th", {
				key: t,
				scope: "col",
				class: b({ "ui-col-check": i === 0 }),
				title: t === "创建 / 完成" ? `时间按 ${k(p)} 显示` : void 0
			}, [i === 0 ? (r(), I("input", {
				key: 0,
				type: "checkbox",
				"aria-label": "全选当前页任务",
				checked: c.value,
				indeterminate: l.value,
				disabled: !e.items.length,
				onChange: n[0] ||= (e) => o("selectPage", e.target.checked)
			}, null, 40, da)) : (r(), I(y, { key: 1 }, [i < d.length - 1 && k(Kr)[i - 1] ? (r(), C(zi, {
				key: 0,
				column: k(Kr)[i - 1],
				"model-value": e.filters,
				facets: e.facets,
				open: e.openFilter === k(Kr)[i - 1].key,
				"onUpdate:modelValue": n[1] ||= (e) => o("update:filters", e),
				"onUpdate:open": (e) => o("update:openFilter", e ? k(Kr)[i - 1].key : null)
			}, null, 8, [
				"column",
				"model-value",
				"facets",
				"open",
				"onUpdate:open"
			])) : (r(), I(y, { key: 1 }, [L(j(t), 1)], 64)), i < d.length - 1 ? (r(), C(Ue, {
				key: 2,
				label: t,
				onStart: (e) => k(h)(i, e),
				onNudge: (e) => k(_)(i, e)
			}, null, 8, [
				"label",
				"onStart",
				"onNudge"
			])) : g("", !0)], 64))], 10, ua)), 64))])]),
			w("tbody", null, [(r(!0), I(y, null, s(u.value, ({ task: t, execution: n, target: a }) => (r(), I("tr", {
				key: t.id,
				class: b({ "is-selected": e.selected.has(t.id) })
			}, [
				w("td", fa, [w("input", {
					type: "checkbox",
					checked: e.selected.has(t.id),
					"aria-label": `选择任务 #${t.id}`,
					onChange: (e) => o("select", t.id, e.target.checked)
				}, null, 40, pa)]),
				w("td", ma, [w("button", {
					type: "button",
					class: "ui-link tc-task-id",
					onClick: (e) => o("detail", t.id)
				}, "#" + j(t.id), 9, ha)]),
				w("td", ga, [f(Be, { text: k(G)("task_type", t.task_type) }, null, 8, ["text"])]),
				w("td", _a, [x(t) || S(t) ? (r(), C(Be, {
					key: 0,
					text: x(t) || "—",
					secondary: S(t) || void 0
				}, {
					default: i(() => [x(t) ? (r(), I("strong", va, j(x(t)), 1)) : (r(), I("span", ya, "—"))]),
					_: 2
				}, 1032, ["text", "secondary"])) : (r(), I("span", ba, "—"))]),
				w("td", xa, [w("span", {
					class: b(["ui-badge tc-badge", `ui-badge--${n.tone}`]),
					title: n.title
				}, j(n.label), 11, Sa), n.secondary ? (r(), I("span", {
					key: 0,
					class: "tc-subline tc-cell-line",
					title: n.secondary
				}, j(n.secondary), 9, Ca)) : g("", !0)]),
				w("td", wa, [a ? (r(), I("span", {
					key: 0,
					class: b(["ui-badge tc-badge", `ui-badge--${a.tone}`]),
					title: a.title
				}, j(a.label), 11, Ta)) : (r(), I("span", Ea, "—"))]),
				w("td", Da, [f(Be, {
					text: t.batch_title || t.batch_uuid || (E(t) ? "查看批次" : "单任务"),
					secondary: k(G)("trigger", t.trigger)
				}, {
					default: i(() => [E(t) ? (r(), I("button", {
						key: 0,
						type: "button",
						class: "ui-link",
						onClick: (e) => o("batch", E(t), D(t))
					}, j(t.batch_title || t.batch_uuid || "查看批次"), 9, Oa)) : (r(), I(y, { key: 1 }, [L(j(t.batch_title || t.batch_uuid || "单任务"), 1)], 64))]),
					_: 2
				}, 1032, ["text", "secondary"])]),
				w("td", ka, [f(Be, {
					text: `${t.run_count || 0} 次`,
					secondary: `最近 #${t.last_run_no || "—"}`
				}, null, 8, ["text", "secondary"])]),
				w("td", Aa, [f(Be, {
					text: ee(t),
					secondary: k(W)(t.duration_ms),
					title: T(t),
					tone: k(_e)(t) ? "danger" : "neutral"
				}, null, 8, [
					"text",
					"secondary",
					"title",
					"tone"
				])]),
				w("td", ja, [f(Be, {
					text: k(Ne)(t.created_at),
					secondary: k(Ne)(t.completed_at)
				}, null, 8, ["text", "secondary"])]),
				w("td", Ma, [f(ca, { task: t }, null, 8, ["task"])]),
				w("td", Na, [w("div", Pa, [
					w("button", {
						type: "button",
						class: "ui-link",
						onClick: (e) => o("detail", t.id)
					}, "详情", 8, Fa),
					k(V)(t) ? (r(), I("button", {
						key: 0,
						type: "button",
						class: "ui-link",
						disabled: e.busy,
						onClick: (e) => o("action", t, "retry")
					}, "重跑", 8, Ia)) : g("", !0),
					k(ce)(t) ? (r(), I("button", {
						key: 1,
						type: "button",
						class: "ui-link ui-link--danger",
						disabled: e.busy,
						onClick: (e) => o("action", t, "terminate")
					}, j(t.status === "queued" ? "取消" : "终止"), 9, La)) : g("", !0),
					k(se)(t) ? g("", !0) : (r(), I("button", {
						key: 2,
						type: "button",
						class: "ui-link ui-link--danger",
						disabled: e.busy,
						onClick: (e) => o("action", t, "delete")
					}, "删除", 8, Ra))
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
		], 4)], 8, la));
	}
});
// src/features/tasks/useTaskList.ts
function Ba() {
	let n = e(Fe()), r = F(1), i = F(20), o = F(0), s = F([]), c = F({}), l = F(/* @__PURE__ */ new Set()), d = F(!1), f = F(""), p = F(!1), m = F(n.target || ""), h, g = A(() => Math.max(1, Math.ceil(o.value / i.value))), _ = A(() => Kr.filter((e) => qr(e, n))), v = A(() => !!n.team_id), y = A(() => {
		let e = _.value.map((e) => {
			let t = `${e.label}：${Jr(e, n, c.value)}`, r = e.key === "type" ? Yr(n.type).length : 0;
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
	}), b = 0, x = null, S, C, w = 0, ee = 0, T = "", E = "", D = "", O = !1, k = /* @__PURE__ */ new Set([
		"task_id",
		"target",
		"batch",
		"result"
	]), j, M = () => JSON.stringify({ ...n }), te = (e = M()) => O && (T !== e || Date.now() - ee >= 3e4);
	function N(e = 0, n = !1) {
		clearTimeout(C);
		let r = ++w, i = () => {
			r === w && p.value && !document.hidden && re({ background: n });
		};
		e ? C = setTimeout(i, e) : t(i);
	}
	let ne = () => {
		clearTimeout(S), p.value && !document.hidden && (S = setTimeout(() => void re({ background: !0 }), 5e3));
	};
	async function re(e = {}) {
		clearTimeout(S), clearTimeout(C), ++w;
		let t = {
			...n,
			page: r.value,
			page_size: i.value
		}, a = JSON.stringify(t), u = M(), p = !!(e.metadata || te(u)), m = ++b;
		x?.abort(), x = new AbortController(), d.value = !e.background || D !== a;
		try {
			let e = await Pe.list({
				...t,
				include_facets: +!!p,
				include_batches: 0
			}, x.signal);
			if (m !== b) return;
			if (o.value = Number(e.total || 0), r.value > g.value) {
				r.value = g.value;
				return;
			}
			let n = a + (e.revision || JSON.stringify(e.items));
			if (E !== n) {
				s.value = e.items || [], E = n;
				let t = new Set(s.value.map((e) => e.id));
				l.value = new Set([...l.value].filter((e) => t.has(e)));
			}
			e.facets && (c.value = e.facets), p && (ee = Date.now(), T = u), D = a, f.value = "";
		} catch (e) {
			m === b && !dt(e) && (f.value = e instanceof Error ? e.message : "任务列表加载失败");
		} finally {
			m === b && (d.value = !1, x = null, !p && te() ? N(0, !0) : ne());
		}
	}
	function P(e) {
		e !== p.value && (p.value = e, clearTimeout(S), clearTimeout(C), e && !document.hidden ? N(0, !0) : (++w, x?.abort(), ++b, d.value = !1));
	}
	function I(e) {
		e !== O && (O = e, !x && te() && p.value && !document.hidden && N(0, !0));
	}
	function L(e, t = !0) {
		Object.assign(n, t ? {
			...Fe(),
			...e
		} : e), r.value = 1, l.value = /* @__PURE__ */ new Set();
	}
	function R(e) {
		Object.assign(n, e);
	}
	function z(e) {
		clearTimeout(h);
		let t = e.trim();
		t !== (n.target || "") && R({
			...n,
			target: t
		});
	}
	function B(e) {
		m.value = e, clearTimeout(h), h = setTimeout(() => z(e), 250);
	}
	function V() {
		clearTimeout(h), m.value = "", z("");
	}
	function ie(e) {
		if (e === "team_id") {
			R({
				...n,
				team_id: ""
			});
			return;
		}
		let t = Kr.find((t) => t.key === e);
		t && R(Xr(t, n));
	}
	function ae(e) {
		r.value = e;
	}
	function H(e) {
		i.value = e;
	}
	function U(e, t) {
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
		l.value = /* @__PURE__ */ new Set(), clearTimeout(S);
		let i = Object.keys(n).filter((n) => e[n] !== t[n]);
		if (i.length && (c.value = {}, T = "", j = i.every((e) => k.has(e)) && e.page_size === t.page_size ? 260 : 0, r.value !== 1)) {
			r.value = 1;
			return;
		}
		let a = j ?? 0;
		j = void 0, ++b, x?.abort(), N(a);
	}), a(() => n.target, (e) => {
		clearTimeout(h), m.value = e || "";
	});
	let W = () => {
		clearTimeout(S), document.hidden ? (++w, clearTimeout(C), x?.abort(), ++b, d.value = !1) : p.value && N(0, !0);
	};
	return document.addEventListener("visibilitychange", W), u(() => {
		++b, ++w, x?.abort(), clearTimeout(S), clearTimeout(C), clearTimeout(h), document.removeEventListener("visibilitychange", W);
	}), {
		filters: n,
		page: r,
		size: i,
		pages: g,
		total: o,
		items: s,
		facets: c,
		selected: l,
		loading: d,
		error: f,
		visible: p,
		targetDraft: m,
		activeFilters: _,
		hasTeamFilter: v,
		filterChips: y,
		refresh: re,
		setVisible: P,
		setFacetsVisible: I,
		applyFilters: L,
		updateFilters: R,
		removeFilter: ie,
		setPage: ae,
		setSize: H,
		onTargetInput: B,
		commitTarget: z,
		clearTargetSearch: V,
		toggle: U,
		togglePage: oe
	};
}
// src/features/tasks/useTaskActions.ts
function Va({ list: e, refresh: t, changed: n, notify: r }) {
	let { items: i, selected: a } = e, o = F(!1), s = F([]), c = A(() => i.value.filter((e) => a.value.has(e.id))), l = A(() => Object.fromEntries([
		"retry",
		"cancel",
		"terminate",
		"delete"
	].map((e) => [e, c.value.filter((t) => ve(t, e)).length]))), u = {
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
				let o = await Pe.action(e.id, i), s = U(o.data || o);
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
		let i = c.value.filter((t) => ve(t, e));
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
var Ha = {
	class: "tc-root",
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
	setup(e, { expose: n, emit: c }) {
		let l = e, u = c, d = Ba(), { filters: p, page: m, size: h, pages: _, total: x, items: S, facets: C, selected: ee, loading: T, error: E, visible: D, targetDraft: A, activeFilters: M, hasTeamFilter: te, filterChips: N } = d, ne = F(null), P = F(null), { busy: L, skipped: R, selectedRows: z, counts: B, labels: V, action: ie, bulk: ae } = Va({
			list: d,
			refresh: K,
			changed: () => u("changed"),
			notify: (e) => ut(e, void 0, l.notify)
		}), H = F(null), U = F(null);
		a(H, (e) => {
			d.setFacetsVisible(e === "mobile" || Kr.some((t) => t.key === e && t.kind === "select"));
		});
		function oe() {
			d.clearTargetSearch(), U.value?.focus();
		}
		function W() {
			p.team_id && window.TeamsPage?.navigate?.({
				view: "detail",
				team_id: p.team_id,
				section: "invitations"
			});
		}
		function se(e, t, n) {
			ne.value?.open(e, t, n);
		}
		async function ce(e = {}) {
			e.filters && (e.taskId || ne.value?.close?.(), d.applyFilters(e.filters)), e.taskId && (await t(), se(e.taskId, e.runId, e.stepId));
		}
		function G(e) {
			e || (H.value = null), d.setVisible(e);
		}
		function le() {
			ne.value?.close();
		}
		async function K(e = {}) {
			D.value && await d.refresh(e);
		}
		function q() {
			K(), u("changed");
		}
		return n({
			open: ce,
			refresh: K,
			closeDetail: le,
			setVisible: G
		}), (e, t) => (r(), I(y, null, [o(w("section", Ha, [w("div", Ua, [
			f(lt, { filtered: k(M).length > 0 || k(te) }, {
				actions: i(() => [
					k(p).team_id ? (r(), I("button", {
						key: 0,
						type: "button",
						class: "ui-button",
						onClick: W
					}, "返回该 Team")) : g("", !0),
					f(Ri, {
						"model-value": k(p),
						facets: k(C),
						open: H.value === "mobile",
						"onUpdate:modelValue": k(d).updateFilters,
						"onUpdate:open": t[2] ||= (e) => H.value = e ? "mobile" : null
					}, null, 8, [
						"model-value",
						"facets",
						"open",
						"onUpdate:modelValue"
					]),
					k(M).length || k(te) ? (r(), I("button", {
						key: 1,
						type: "button",
						class: "ui-link",
						onClick: t[3] ||= (e) => k(d).applyFilters({})
					}, "清除筛选")) : g("", !0),
					w("button", {
						type: "button",
						class: "ui-link",
						onClick: t[4] ||= (e) => P.value?.resetColumns()
					}, "恢复列宽"),
					w("button", {
						id: "btnRefreshTasksV2",
						type: "button",
						class: "ui-button ui-refresh-button",
						disabled: k(T),
						onClick: t[5] ||= (e) => k(d).refresh()
					}, j(k(T) ? "刷新中…" : "刷新"), 9, Xa)
				]),
				default: i(() => [
					w("span", Wa, j(k(x).toLocaleString()) + " 个任务", 1),
					w("div", Ga, [w("input", {
						ref_key: "targetInput",
						ref: U,
						type: "search",
						value: k(A),
						placeholder: "搜索目标邮箱 / 账号...",
						"aria-label": "搜索任务目标",
						autocomplete: "off",
						onInput: t[0] ||= (e) => k(d).onTargetInput(e.target.value),
						onKeydown: [t[1] ||= v(O((e) => k(d).commitTarget(k(A)), ["prevent"]), ["enter"]), v(O(oe, ["prevent"]), ["esc"])]
					}, null, 40, Ka), k(A) ? (r(), I("button", {
						key: 0,
						type: "button",
						class: "tc-target-search__clear",
						"aria-label": "清空目标搜索",
						title: "清空目标搜索",
						onClick: oe
					}, "×")) : g("", !0)]),
					k(z).length ? (r(), I("span", qa, "已选 " + j(k(z).length) + " 项", 1)) : g("", !0),
					k(z).length ? (r(), I("div", Ja, [(r(), I(y, null, s([
						"retry",
						"cancel",
						"terminate",
						"delete"
					], (e) => w("button", {
						key: e,
						type: "button",
						class: b(["ui-button", { "ui-button--danger": e === "delete" || e === "terminate" }]),
						disabled: k(L) || !k(B)[e],
						onClick: (t) => k(ae)(e)
					}, j(k(V)[e]) + j(k(B)[e] ? `（${k(B)[e]}）` : ""), 11, Ya)), 64))])) : g("", !0),
					f(Ve, {
						items: k(N),
						onRemove: k(d).removeFilter
					}, null, 8, ["items", "onRemove"])
				]),
				_: 1
			}, 8, ["filtered"]),
			k(E) && k(S).length || k(R).length ? (r(), I("div", {
				key: 0,
				class: b(["ui-list-feedback tc-feedback", { "is-error": k(E) && k(S).length }]),
				role: k(E) && k(S).length ? "alert" : "status"
			}, [k(E) && k(S).length ? (r(), I(y, { key: 0 }, [w("span", null, j(k(E)), 1), w("button", {
				type: "button",
				class: "ui-link",
				onClick: t[6] ||= (e) => k(d).refresh()
			}, "重试")], 64)) : g("", !0), k(R).length ? (r(), I("div", Qa, [w("details", null, [t[11] ||= w("summary", null, "查看跳过原因", -1), w("ul", null, [(r(!0), I(y, null, s(k(R), (e) => (r(), I("li", { key: e.id }, "#" + j(e.id) + "：" + j(e.message), 1))), 128))])]), w("button", {
				type: "button",
				class: "ui-link tc-feedback-dismiss",
				"aria-label": "关闭跳过原因",
				onClick: t[7] ||= (e) => R.value = []
			}, "关闭")])) : g("", !0)], 10, Za)) : g("", !0),
			f(za, {
				ref_key: "table",
				ref: P,
				filters: k(p),
				facets: k(C),
				"open-filter": H.value,
				"onUpdate:openFilter": t[8] ||= (e) => H.value = e,
				"onUpdate:filters": k(d).updateFilters,
				items: k(S),
				selected: k(ee),
				loading: k(T),
				error: k(E),
				busy: k(L),
				onSelect: k(d).toggle,
				onSelectPage: k(d).togglePage,
				onDetail: se,
				onAction: k(ie),
				onBatch: t[9] ||= (e, t) => u("batch", e, t),
				onRetry: t[10] ||= (e) => k(d).refresh()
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
				page: k(m),
				size: k(h),
				"onUpdate:page": k(d).setPage,
				"onUpdate:size": k(d).setSize,
				pages: k(_),
				total: k(x),
				busy: k(T)
			}, null, 8, [
				"page",
				"size",
				"onUpdate:page",
				"onUpdate:size",
				"pages",
				"total",
				"busy"
			])
		])], 512), [[re, k(D)]]), f(Er, {
			ref_key: "detail",
			ref: ne,
			onRefresh: q
		}, null, 512)], 64));
	}
});
// src/main.ts
function eo(e, t = {}) {
	return M($a, t).mount(e);
}
export { eo as mountTaskCenter };
