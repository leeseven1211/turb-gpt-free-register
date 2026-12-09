import { $ as e, A as t, C as n, F as r, G as i, H as a, K as o, L as s, M as c, N as l, Q as u, R as d, S as f, T as p, U as m, V as h, Z as g, _, a as v, c as y, d as b, dt as x, f as S, ft as C, g as w, h as T, i as E, it as D, j as ee, k as O, l as te, lt as k, m as A, mt as j, n as ne, o as M, ot as re, pt as N, s as ie, t as P, tt as F, v as I, x as L } from "./_plugin-vue_export-helper-DEroNXrJ.js";
import { n as ae, t as R } from "./tasks-CZxXcv3L.js";
import { t as z } from "./bulkMutations-3wwPI3-H.js";
import { A as B, B as oe, C as se, D as ce, E as V, F as le, H as ue, I as H, L as U, M as de, N as fe, O as pe, P as W, R as G, S as K, T as q, V as me, _ as he, a as J, b as ge, c as Y, d as _e, f as ve, g as ye, h as be, i as xe, j as Se, k as Ce, l as we, m as Te, n as Ee, o as De, p as Oe, r as ke, s as Ae, t as je, u as Me, v as Ne, w as Pe, x as Fe, y as Ie, z as Le } from "./DiagnosticPanel-D4pJ7RA2.js";
import { a as Re, i as ze, n as Be } from "./taskIds-BlchWwUp.js";
import { t as X } from "./errorLabels-nnxk_UP6.js";
import { n as Ve } from "./time-DOD6oyhP.js";
import { n as He, r as Ue, t as We } from "./ListFilterSummary-DYPOWdLS.js";
import { n as Ge, t as Ke } from "./ColumnResizer-a0P1Gypo.js";
import { t as qe } from "./TableState-0Tih13KL.js";
import { C as Je, E as Ye, O as Xe, S as Ze, T as Qe, _ as $e, c as et, d as tt, f as nt, g as rt, l as it, o as at, p as ot, s as st, v as ct, w as lt, x as ut } from "./PopoverTrigger-CyZVnFyy.js";
import { t as dt } from "./ListPagination-JnIXFJcm.js";
import { t as ft } from "./ListToolbar-BhIFtclu.js";
import { t as pt } from "./toast-T1KNFB7d.js";
import { n as mt } from "./client-B5R_MNgP.js";
// src/features/tasks/detail/useTaskDetail.ts
var ht = (e) => e instanceof Error ? e.message : "读取失败，请重试";
function gt(e = ae, t = () => {}) {
	let n = F(!1), r = F(!0), i = F(null), o = F(null), s = D(null), c = D(null), l = D([]), d = D([]), f = F("events"), p = F(null), m = F(""), h = F(""), g = F(""), _ = F(""), v = F(!1), y = F(!1), b = F(!1), x = F(null), S = F(null), C = F("tail"), w = F("tail"), T = F(!1), E = F(!1), ee = F(!1), O = F(!1), te = F(!0), k = F(null), j = F(null), ne = F(null), M = F(""), re = A(() => s.value?.runs || []), N = A(() => re.value.find((e) => ze(e.id, o.value))), ie = 0, P = 0, I = 0, L = 0, R = !1, z = !1, B = !1, oe = !1, se = null, ce = null, V = null, le = null, ue = null, H, U = new AbortController(), de = !1;
	function pe() {
		H !== void 0 && clearTimeout(H), H = void 0;
	}
	function W() {
		ie += 1, U.abort(), U = new AbortController(), ue = null, R = z = !1, B = oe = !1, se = ce = null, v.value = y.value = b.value = !1, pe();
	}
	let G = (e) => e === ie && n.value, K = () => n.value && r.value && !!i.value;
	function q() {
		pe(), K() && (!s.value || fe(s.value)) && (H = setTimeout(() => void ye(!0), 2e3));
	}
	function me() {
		P += 1, I += 1, R = z = !1, B = oe = !1, se = ce = null, V = le = null, y.value = b.value = !1, c.value = null, h.value = g.value = _.value = "", l.value = [], d.value = [], x.value = S.value = null, T.value = E.value = ee.value = O.value = !1, C.value = w.value = "tail", te.value = !0, k.value = j.value = null, ne.value = null;
	}
	function he(t = "incremental", n = !1) {
		if (!K() || !o.value || !i.value) return;
		if (t === "incremental" && R) return B ? (n || (y.value = !0), se || Promise.resolve()) : void 0;
		if (t === "incremental" && C.value === "start" && E.value || t === "next" && !E.value) return;
		let r = ie, a = ++P, s = t === "tail" || t === "start" || x.value === null, c = {
			limit: 500,
			...t === "start" ? { after_id: 0 } : t !== "tail" && x.value !== null ? { after_id: x.value } : {}
		};
		return R = !0, B = n, n || (y.value = !0), se = (async () => {
			try {
				let n = await e.events(i.value, o.value, c, U.signal);
				if (!G(r) || a !== P) return;
				l.value = s ? n.items : be(l.value, n.items), x.value = n.next_after_id, V = o.value, (t === "tail" || t === "start") && (C.value = t), s && C.value === "tail" ? (T.value = n.has_more, E.value = !1) : (E.value = n.has_more, C.value === "start" && (T.value = !1)), g.value = "";
			} catch (e) {
				G(r) && a === P && (g.value = ht(e));
			} finally {
				G(r) && a === P && (R = !1, B = !1, se = null, y.value = !1);
			}
		})(), se;
	}
	function J(t = "incremental", n = !1) {
		if (!K() || !o.value || !i.value) return;
		if (t === "incremental" && z) return oe ? (n || (b.value = !0), ce || Promise.resolve()) : void 0;
		if (t === "incremental" && O.value || t === "previous" && (!ee.value || k.value === null) || t === "next" && !O.value) return;
		let r = ie, a = ++I, s = t === "tail" || t === "start" || S.value === null, c = {
			limit: 500,
			...p.value ? { stage: p.value } : {},
			...M.value ? { q: M.value } : {},
			...t === "previous" ? { before: k.value } : t === "start" ? { cursor: 0 } : t !== "tail" && S.value !== null ? { cursor: S.value } : {}
		};
		return z = !0, oe = n, n || (b.value = !0), ce = (async () => {
			try {
				let n = await e.logs(i.value, o.value, c, U.signal);
				if (!G(r) || a !== I) return;
				d.value = s ? n.items : t === "previous" ? [...n.items, ...d.value] : [...d.value, ...n.items], t !== "previous" && (S.value = n.end_cursor ?? n.next_cursor), (s || t === "previous") && (k.value = n.start_cursor ?? (t === "start" ? 0 : null)), j.value = n.size ?? null, ne.value = n.unavailable_reason ?? null, le = o.value, (t === "tail" || t === "start") && (w.value = t), t !== "previous" && (O.value = n.has_after ?? n.has_more), (s || t === "previous") && (ee.value = n.has_before ?? (w.value === "tail" && n.available)), te.value = n.available, _.value = "";
			} catch (e) {
				G(r) && a === I && (_.value = ht(e));
			} finally {
				G(r) && a === I && (z = !1, oe = !1, ce = null, b.value = !1);
			}
		})(), ce;
	}
	function ge() {
		I += 1, z = oe = !1, ce = null, b.value = !1, d.value = [], S.value = k.value = null, ee.value = O.value = !1, le = null;
	}
	function Y(e) {
		return M.value = e.trim(), ge(), J("tail");
	}
	a(p, () => {
		ge(), f.value === "logs" && K() && J("tail");
	});
	async function _e(t) {
		if (i.value && o.value) try {
			let n = await e.progress(i.value, o.value, U.signal);
			if (!G(t)) return;
			c.value = n.progress, h.value = "";
		} catch (e) {
			G(t) && (h.value = ht(e));
		}
	}
	function ve() {
		return ye(!1);
	}
	function ye(e) {
		if (!K() || !i.value) return Promise.resolve();
		if (e && s.value || (v.value = !0), ue) return ue;
		let t = ie, n = ++L;
		return ue = xe(t, n, e).finally(() => {
			G(t) && n === L && (ue = null, v.value = !1, q());
		}), ue;
	}
	async function xe(n, r, a) {
		if (i.value) {
			pe();
			try {
				let c = await e.detail(i.value, U.signal);
				if (!G(n) || r !== L) return;
				s.value = c.task;
				let l = c.task.runs || [];
				if (o.value && !l.some((e) => ze(e.id, o.value))) {
					me(), m.value = `所选运行 #${o.value} 不存在或已不可用，请选择其他运行。`;
					return;
				}
				let u = o.value || c.task.last_run_id || l.at(-1)?.id || null, d = l.some((e) => ze(e.id, u)) ? u : l.at(-1)?.id || null;
				if (d !== o.value && (me(), o.value = d), m.value = "", o.value) {
					let e = a && ze(V, o.value), t = a && ze(le, o.value);
					await Promise.allSettled([
						_e(n),
						he("incremental", e),
						...f.value === "logs" ? [J("incremental", t)] : []
					]);
				}
				if (!G(n)) return;
				!fe(c.task) && !de && (de = !0, t());
			} catch (e) {
				G(n) && (m.value = ht(e));
			}
		}
	}
	function Se(e, t, r) {
		return W(), n.value = !0, i.value = Re(e), o.value = Be(t), s.value = null, m.value = "", f.value = "events", M.value = "", p.value = r || null, de = !1, me(), ve();
	}
	function Ce() {
		n.value = !1, W();
	}
	function we(e) {
		if (e = Re(e), !ze(e, o.value)) return W(), o.value = e, p.value = null, me(), ve();
	}
	function Te(e) {
		if (f.value = e, e === "logs") return J();
	}
	function Ee(e) {
		r.value !== e && (r.value = e, e ? n.value && ye(!0) : W());
	}
	return u(Ce), {
		opened: n,
		taskId: i,
		runId: o,
		task: s,
		runs: re,
		selectedRun: N,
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
		logsEarlier: ee,
		logsMore: O,
		logsAvailable: te,
		logStartCursor: k,
		logSize: j,
		logUnavailableReason: ne,
		logSearch: M,
		searchLogs: Y,
		open: Se,
		close: Ce,
		selectRun: we,
		selectTab: Te,
		setVisible: Ee,
		refresh: ve,
		loadEvents: he,
		loadLogs: J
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
		let n = e, i = t, a = A(() => n.failure && _e(n.failure) ? n.failure : null), o = A(() => n.suppressInferredFailure && a.value ? null : n.failure), c = (e) => q(e).replace(/\s+/g, " ").trim(), l = A(() => {
			let e = a.value, t = n.execution;
			if (!n.suppressInferredFailure || !e || !t) return !1;
			let r = c(e.message), i = c(t.error_message), o = c(e.error_info?.display_code || e.error_info?.code), s = c(t.error_info?.display_code || t.error_info?.code);
			if (!(/^SYS-DIAG-/i.test(s) || /_diagnostics_missing$/.test(s)) || !o || o !== s) return !1;
			let l = c(e.error_info?.cause_summary || e.error_info?.summary), u = c(t.error_info?.cause_summary || t.error_info?.summary);
			return l && u && l !== u ? !1 : !i || !!r && i === r;
		}), u = A(() => l.value ? null : n.execution), d = A(() => !!(u.value?.error_message || u.value?.error_info)), f = A(() => (o.value?.country_failures || []).filter((e) => q(e.country).trim())), p = A(() => {
			let e = o.value;
			return e ? f.value.length && !e.error_info?.auto_refresh_at_failed ? `${f.value.length} 个国家查询失败，展开查看具体原因` : ve(e) : "";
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
		}), g = A(() => d.value ? B(u.value?.error_info, u.value?.error_message) : ""), v = A(() => {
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
		return (t, n) => e.execution?.diagnostic_state === "ready" || e.execution?.diagnostic_state === "stale" ? (r(), w(je, {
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
		])) : o.value || d.value ? (r(), I("details", _t, [
			T("summary", null, [
				o.value ? (r(), I("strong", vt, j(k(_e)(o.value) ? "历史失败位置" : "失败位置") + "：" + j(h.value), 1)) : (r(), I("strong", yt, "执行失败")),
				T("span", null, j(p.value || g.value), 1),
				o.value && d.value && !v.value ? (r(), I("span", bt, "执行错误：" + j(g.value), 1)) : _("", !0),
				u.value?.error_info?.display_code ? (r(), I("small", xt, j(u.value.error_info.display_code), 1)) : _("", !0)
			]),
			f.value.length ? (r(), I("ul", St, [(r(!0), I(b, null, s(f.value, (e, t) => (r(), I("li", { key: t }, j(e.country) + "：" + j(e.summary || "诊断记录不完整"), 1))), 128))])) : _("", !0),
			o.value?.event_id ? (r(), I("p", Ct, "关联事件 " + j(o.value.event_id), 1)) : _("", !0),
			o.value?.reconcile_required || ["request_unknown", "attention_required"].includes(k(q)(e.status)) ? (r(), I("p", wt, "原请求证据已保留")) : _("", !0),
			T("pre", null, j(JSON.stringify(y.value, null, 2)), 1)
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
				e.task_id != null && e.task_id !== "" && (t = Re(e.task_id));
			} catch {}
			let n = null;
			try {
				n = Be(e.run_id);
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
		].includes(q(e.status).toLowerCase())) ? l.value : o.value === "running" || o.value === "queued" || o.value === "pending" ? "执行中" : Ne(o.value)), d = A(() => Ne(o.value));
		function f(e) {
			return q(e.label).trim() || (e.task_type === "team_invite" ? "发送邀请" : e.task_type === "team_accept" ? "成员认证、接受邀请与保存" : W("task_type", e.task_type));
		}
		function p(e) {
			let t = q(e.current_stage_label).trim();
			if (t) return t;
			let n = q(e.current_stage).trim();
			return n ? W("stage", n) : "—";
		}
		function m(e) {
			if (e.duration_ms != null && Number.isFinite(Number(e.duration_ms))) return de(e.duration_ms);
			let t = Date.parse(q(e.started_at)), n = Date.parse(q(e.completed_at));
			return Number.isFinite(t) && Number.isFinite(n) && n >= t ? de(n - t) : "—";
		}
		function h(e) {
			let t = ye(e.error_info), n = Object.keys(t).length ? X(t) : "", r = q(e.error_message).trim();
			return n && n !== "原因未分类" ? [n, r].filter(Boolean).join(" · ") : r;
		}
		function g(e) {
			return e.available !== !1 && e.task_id != null && e.run_id != null;
		}
		function v(e) {
			return g(e) ? Ne(e.status) : "记录不可用";
		}
		function y(e) {
			e.available !== !1 && e.task_id != null && e.run_id != null && i("child", e.task_id, e.run_id);
		}
		return (e, t) => (r(), I("div", Et, [T("div", Dt, [T("strong", null, j(u.value), 1), T("small", null, "整体状态：" + j(d.value), 1)]), !a.value.length && !c.value ? (r(), I("p", Ot, "等待子任务创建")) : !a.value.length && o.value === "success" ? (r(), I("p", kt, "本次无独立子任务")) : a.value.length ? (r(), I("ul", jt, [(r(!0), I(b, null, s(a.value, (e, n) => (r(), I("li", {
			key: `${String(e.task_type || "child")}:${String(e.task_id ?? "missing-task")}:${String(e.run_id ?? "missing-run")}:${n}`,
			class: x(["tc-team-child-task", `tc-team-child-task--${g(e) ? k(G)(e.status) : "neutral"}`])
		}, [
			T("div", Mt, [T("strong", null, j(f(e)), 1), T("span", Nt, [L(j(e.task_id == null ? "任务编号缺失" : `任务 #${e.task_id}`), 1), e.run_id == null ? (r(), I(b, { key: 1 }, [L(" · 运行编号缺失")], 64)) : (r(), I(b, { key: 0 }, [L(" · 运行 #" + j(e.run_id), 1)], 64))])]),
			T("span", { class: x(["tc-team-child-task__status", `tc-team-child-task__status--${g(e) ? k(G)(e.status) : "neutral"}`]) }, j(v(e)), 3),
			T("dl", Pt, [
				T("div", null, [t[0] ||= T("dt", null, "当前阶段", -1), T("dd", null, j(p(e)), 1)]),
				T("div", null, [t[1] ||= T("dt", null, "耗时", -1), T("dd", null, j(m(e)), 1)]),
				h(e) ? (r(), I("div", Ft, [t[2] ||= T("dt", null, "失败原因", -1), T("dd", null, j(h(e)), 1)])) : _("", !0)
			]),
			T("button", {
				type: "button",
				disabled: !g(e),
				title: g(e) ? "查看详情" : "子任务记录不可用",
				"aria-label": g(e) ? `查看${f(e)}详情` : "子任务记录不可用",
				onClick: (t) => y(e)
			}, "查看详情", 8, It),
			g(e) ? _("", !0) : (r(), I("small", Lt, "子任务记录不可用"))
		], 2))), 128))])) : (r(), I("p", At, "本次未创建独立子任务"))]));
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
		let i = e, o = n, c = A(() => i.taskType === "team_join" || ["team_member_roles", "team_member_leave"].includes(i.taskType || "") && i.progress?.outcome?.is_coordinator === !0), l = A(() => i.progress?.main_steps || []), u = A(() => Y(i.progress?.main_steps)), d = A(() => {
			let e = u.value.length;
			return e <= 1 ? 1 : e === 2 ? 2 : e === 3 ? 3 : e === 4 ? 4 : e === 5 ? 5 : e === 6 ? 3 : e <= 8 ? 4 : 5;
		}), p = F(null), m = A(() => l.value.find((e) => Fe(e) === p.value)), h = F(), g = null, v = A(() => Ie(i.progress?.outcome?.child_tasks).flatMap((e) => {
			try {
				return [{
					...e,
					task_id: Re(e.task_id),
					run_id: Be(e.run_id),
					task_type: e.task_type,
					status: e.status
				}];
			} catch {
				return [];
			}
		})), y = A(() => i.progress?.outcome?.child_tasks || []), S = A(() => y.value.some((e) => e.available === !0 && e.task_id != null && e.run_id != null)), C = A(() => {
			let e = ye(i.progress?.debug_pause);
			if (e.state === "paused") return `调试暂停 · 等待结束调试${e.paused_at ? ` · ${Ve(q(e.paused_at))}` : ""}`;
			let t = i.progress?.current;
			if (!t) return "执行阶段";
			let n = t, r = l.value.find((e) => Fe(e) === q(n.step_id)), a = r ? K(r) : "", o = q(n.label || n.step_id), s = q(n.state).toLowerCase();
			if (s === "success" || s === "skipped") {
				let e = q(n.next_label);
				return e ? `当前：已完成${o} · 正在进入${e}` : `当前：已完成${o} · 正在进入下一阶段`;
			}
			let c = q(n.child_label);
			if (a && c && a !== c) return `当前：${a} · ${c}`;
			let u = c && c !== o ? ` · ${c}` : "";
			return `当前：${o || "执行中"}${u}`;
		}), E = A(() => i.progress?.source === "legacy_derived" ? "历史记录还原" : i.progress?.source === "insufficient_evidence" ? "无细分阶段记录" : "按实际执行顺序与依赖排列");
		function D(e) {
			return [
				K(e),
				Ae(e),
				...J(e),
				...De(e).filter((e) => e.label === "过程记录").map((e) => e.value),
				e.reason || e.message,
				"点击筛选事件和日志"
			].filter(Boolean).join(" · ");
		}
		function O(e) {
			return Fe(e) === i.filter || !!(i.filter && e.raw_stages?.includes(i.filter));
		}
		async function ne(e) {
			g = document.activeElement instanceof HTMLElement ? document.activeElement : null, p.value = Fe(e), await t(), h.value?.open || h.value?.showModal();
		}
		function M() {
			h.value?.close(), p.value = null, g?.isConnected && g.focus({ preventScroll: !0 }), g = null;
		}
		function re(e) {
			let t = h.value?.querySelector(".tc-step-dialog-body");
			!t || e.ctrlKey || e.shiftKey || !e.deltaY || t.contains(e.target) || t.scrollHeight <= t.clientHeight || (e.preventDefault(), t.scrollTop += e.deltaY * (e.deltaMode === 1 ? 16 : e.deltaMode === 2 ? t.clientHeight : 1));
		}
		return a(() => [i.context, i.active], M), ee(() => h.value?.close()), (t, n) => e.progress ? (r(), I("section", zt, [
			c.value ? (r(), w(Rt, {
				key: 0,
				children: y.value,
				"parent-status": e.progress.outcome.status,
				onChild: n[0] ||= (e, t) => o("child", e, t)
			}, null, 8, ["children", "parent-status"])) : (r(), I(b, { key: 1 }, [
				T("div", Bt, [T("strong", null, j(C.value), 1), T("small", null, j(E.value), 1)]),
				u.value.length ? (r(), I("ul", {
					key: 0,
					class: "tc-progress-track",
					"data-step-count": u.value.length,
					style: N({ "--tc-step-cols": String(d.value) }),
					"aria-label": "执行阶段，排列不代表固定顺序"
				}, [(r(!0), I(b, null, s(u.value, (e) => (r(), I("li", {
					key: k(Fe)(e),
					class: x([
						"tc-step",
						`tc-step--${k(se)(e)}`,
						{ "tc-step--selected": O(e) }
					])
				}, [T("button", {
					type: "button",
					class: "tc-step-select",
					"aria-pressed": O(e),
					title: D(e),
					onClick: (t) => o("filter", O(e) ? null : k(Fe)(e))
				}, [
					n[4] ||= T("span", {
						class: "tc-step-dot",
						"aria-hidden": "true"
					}, null, -1),
					T("strong", null, j(k(K)(e)), 1),
					T("span", Ut, [
						L(j(k(Ae)(e)), 1),
						k(ge)(e) == null ? _("", !0) : (r(), I("small", Wt, " · " + j(k(de)(k(ge)(e))), 1)),
						(r(!0), I(b, null, s(k(J)(e), (e) => (r(), I("small", { key: e }, " · " + j(e), 1))), 128))
					]),
					k(xe)(e, l.value).length ? (r(), I("span", Gt, [(r(!0), I(b, null, s(k(xe)(e, l.value), (e) => (r(), I("em", {
						key: e,
						class: "tc-step-dep-chip"
					}, j(e), 1))), 128))])) : _("", !0)
				], 8, Ht), T("button", {
					type: "button",
					class: "tc-step-inspect",
					"aria-label": `查看${k(K)(e)}的时间、阶段事件与子步骤`,
					title: "查看阶段关系与证据",
					"aria-haspopup": "dialog",
					onClick: (t) => ne(e)
				}, [...n[5] ||= [T("svg", {
					viewBox: "0 0 16 16",
					width: "14",
					height: "14",
					"aria-hidden": "true"
				}, [T("circle", {
					cx: "8",
					cy: "8",
					r: "5.5",
					fill: "none",
					stroke: "currentColor"
				}), T("path", {
					d: "M8 7v4M8 4.5v1",
					stroke: "currentColor",
					"stroke-width": "1.5"
				})], -1)]], 8, Kt)], 2))), 128))], 12, Vt)) : (r(), I("p", qt, "此运行没有完整步骤快照，可继续查看事件、日志和诊断资源。")),
				l.value.length ? (r(), I("details", Jt, [T("summary", null, [n[6] ||= T("span", { class: "tc-flow-relations__title" }, "依赖与完整阶段记录", -1), T("span", Yt, j(l.value.length) + " 个阶段", 1)]), T("div", Xt, [T("p", Zt, j(e.progress.structure?.parallelism === "explicit" ? "并行分组来自执行记录；依赖关系单独显示。" : "已记录的阶段按首次出现时间排列；未记录的并行关系不作推断。"), 1), T("div", Qt, [(r(!0), I(b, null, s(l.value, (e) => (r(), I("div", {
					key: k(Fe)(e),
					class: "tc-flow-relation"
				}, [T("div", $t, [T("strong", null, j(k(K)(e)), 1), T("span", en, j(k(Ae)(e)), 1)]), f(ke, {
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
				"suppress-inferred-failure": c.value && S.value,
				onChild: n[1] ||= (e, t) => o("child", e, t)
			}, null, 8, [
				"failure",
				"execution",
				"status",
				"suppress-inferred-failure"
			]),
			!c.value && v.value.length ? (r(), I("div", tn, [n[7] ||= T("strong", null, "独立子任务", -1), (r(!0), I(b, null, s(v.value, (e) => (r(), I("button", {
				key: e.task_id,
				type: "button",
				onClick: (t) => o("child", e.task_id, e.run_id)
			}, j(k(W)("task_type", k(q)(e.task_type))) + " #" + j(e.task_id) + " · " + j(k(Ne)(e.status)), 9, nn))), 128))])) : _("", !0),
			T("dialog", {
				ref_key: "inspector",
				ref: h,
				class: "tc-step-dialog",
				"aria-labelledby": "tc-step-title",
				onCancel: te(M, ["prevent"]),
				onClose: n[2] ||= (e) => p.value = null,
				onWheel: te(re, ["stop"]),
				onClick: n[3] ||= (e) => {
					e.target === h.value && M();
				}
			}, [T("header", null, [T("h3", rn, j(m.value ? k(K)(m.value) : "步骤详情"), 1), T("button", {
				type: "button",
				autofocus: "",
				onClick: M
			}, "关闭")]), T("div", an, [m.value ? (r(), w(Ee, {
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
		let l = i, u = gt(void 0, () => l("refresh")), { opened: d, taskId: p, runId: m, task: h, runs: g, selectedRun: v, progress: y, events: C, logs: E, tab: D, stepFilter: O, error: ne, progressError: re, eventsError: N, logsError: P, loading: R, eventsLoading: z, logsLoading: B, eventsMode: oe, logsMode: se, eventsEarlier: ce, eventsMore: le, logsEarlier: ue, logsMore: H, logsAvailable: U, logStartCursor: fe, logSize: pe, logUnavailableReason: me, logSearch: J } = u, ge = F(), Y = F(), _e = F(0), ve = F("text"), be = F(""), xe = Intl.DateTimeFormat().resolvedOptions().timeZone, Se = [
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
		], Ce = A(() => y.value?.main_steps || []), Ee = A(() => Ce.value.find((e) => Fe(e) === O.value || !!(O.value && e.raw_stages?.includes(O.value)))), De = A(() => he(C.value.filter((e) => Oe(e, O.value, Ce.value)))), ke = A(() => E.value), Ae = (e) => p.value && m.value ? ae.logDownloadUrl(p.value, m.value, e, {
			stage: O.value || void 0,
			q: J.value || void 0
		}) : "", je = A(() => ({
			not_configured: "此运行没有保存日志文件",
			file_missing: "日志文件已不存在，历史内容可能未采集或已被清理",
			path_rejected: "日志文件路径不可用",
			read_failed: "日志文件暂时无法读取",
			incomplete_last_line: "日志文件末尾有尚未完整保存的记录；其余完整内容可正常阅读"
		})[me.value || ""] || "当前 Run 没有可用运行日志，可查看事件时间线"), Ie = A(() => De.value.map((e) => {
			let t = Me(e), n = Te(e.detail);
			return {
				event: e,
				state: t,
				timestamp: Ve(e.created_at),
				stageLabel: e.stage_label || W("stage", e.stage),
				association: Xe(e),
				stateLabel: t ? Ne(t) : "记录",
				detailJson: n ? JSON.stringify(n, null, 2) : null
			};
		})), Le = /* @__PURE__ */ new WeakMap(), Re = 0, Be = A(() => ke.value.map((e) => {
			Le.has(e) || Le.set(e, ++Re);
			let t = Te(e.fields);
			return {
				item: e,
				key: Le.get(e),
				timestamp: e.ts ? Ve(e.ts) : "时间缺失",
				detailJson: t ? JSON.stringify(t, null, 2) : null,
				rawJson: JSON.stringify(e, null, 2)
			};
		})), X = A(() => m.value ? v.value : h.value), He = A(() => h.value?.email_snapshot || h.value?.email || (h.value?.account_id ? `账号 #${h.value.account_id}` : h.value?.target_id || "执行记录与诊断")), Ue = A(() => (h.value?.resources || []).filter((e) => !m.value || ze(e.run_id, m.value))), We = A(() => v.value?.debug_artifacts), Ge = A(() => ye(v.value?.debug_pause || y.value?.debug_pause)), Ke = null, qe = !1, Je = 0, Ye = () => JSON.stringify([
			p.value,
			m.value,
			D.value,
			O.value,
			J.value
		]);
		function Xe(e) {
			let t = ye(e.detail), n = q(e.main_step_id || t.main_step_id), r = q(e.raw_stage || t.raw_stage || e.stage), i = Ce.value.filter((e) => n ? Fe(e) === n : e.raw_stages?.includes(r));
			if (i.length !== 1) {
				let t = q(e.event_id || e.id);
				if (t) {
					let e = Ce.value.filter((e) => Pe(e.event_ids).includes(t));
					e.length === 1 && (i = e);
				}
			}
			if (i.length !== 1 && (r === "nested_live_check" || (r === "remote_request" || r === "reconcile") && q(t.action) === "token_refresh")) {
				let e = Ce.value.find((e) => Fe(e) === "refresh_token") || Ce.value.find((e) => Fe(e) === "access_token") || Ce.value.find((e) => Fe(e) === "authenticate");
				if (e) return K(e);
			}
			return i.length !== 1 && (r === "queued" || q(e.event_type).startsWith("run.")) ? "运行状态" : i.length === 1 ? K(i[0]) : "未关联步骤";
		}
		function Ze() {
			d.value && (Je += 1, qe = !1, u.close(), Ke?.isConnected && Ke.focus({ preventScroll: !0 }), Ke = null, l("close"));
		}
		function Qe() {
			ge.value?.close(), Ze();
		}
		async function $e(e, n, r) {
			d.value || (Ke = document.activeElement instanceof HTMLElement ? document.activeElement : null), _e.value = 0, u.setVisible(!document.hidden);
			let i = u.open(e, n, r);
			return await t(), !ge.value?.open && d.value && ge.value?.showModal(), i;
		}
		function et(e) {
			e || (Je += 1, qe = !1), u.setVisible(e);
		}
		function tt() {
			et(!document.hidden);
		}
		function nt(e) {
			_e.value = 0, u.selectRun(e.target.value);
		}
		async function rt(e) {
			_e.value = 0, await u.selectTab(e), await t(), Y.value && (Y.value.scrollTop = 0);
		}
		function it(e) {
			if (![
				"ArrowLeft",
				"ArrowRight",
				"Home",
				"End"
			].includes(e.key)) return;
			let t = Se.findIndex((e) => e.id === D.value), n = e.key === "Home" ? 0 : e.key === "End" ? Se.length - 1 : (t + (e.key === "ArrowRight" ? 1 : -1) + Se.length) % Se.length;
			e.preventDefault(), rt(Se[n].id), e.currentTarget.querySelector(`[data-detail-tab="${Se[n].id}"]`)?.focus();
		}
		async function at(e) {
			let n = ++Je, r = Ye();
			qe = !0;
			let i = Y.value?.scrollHeight || 0, a = Y.value?.scrollTop || 0;
			D.value === "events" && e !== "previous" ? await u.loadEvents(e) : await u.loadLogs(e), await t(), n === Je && r === Ye() && (Y.value && e === "previous" ? Y.value.scrollTop = a + Y.value.scrollHeight - i : Y.value && e !== "next" && (Y.value.scrollTop = e === "tail" ? Y.value.scrollHeight : 0), _e.value = 0, qe = !1);
		}
		function ot() {
			Y.value && (Y.value.scrollTop = Y.value.scrollHeight), _e.value = 0;
		}
		function st(e) {
			let t = Y.value;
			ge.value && ge.value.scrollHeight > ge.value.clientHeight + 1 || e.defaultPrevented || e.target instanceof Element && e.target.closest(".tc-step-dialog") || !t || e.ctrlKey || e.shiftKey || t.contains(e.target) || !e.deltaY || t.scrollHeight <= t.clientHeight || (e.preventDefault(), t.scrollTop += e.deltaY * (e.deltaMode === 1 ? 16 : e.deltaMode === 2 ? t.clientHeight : 1));
		}
		return a([C, E], async ([e, n], [r, i]) => {
			if (qe) return;
			let a = Y.value, o = !a || a.scrollTop + a.clientHeight >= a.scrollHeight - 40, s = D.value === "events" ? e.length - r.length : D.value === "logs" ? n.length - i.length : 0;
			s <= 0 || (await t(), o ? ot() : _e.value += s);
		}), a([
			p,
			m,
			D,
			O,
			J
		], () => {
			Je += 1, qe = !1;
		}), a(J, (e) => {
			be.value = e;
		}), a(O, () => {
			_e.value = 0, Y.value && (Y.value.scrollTop = 0);
		}), c(() => {
			tt(), document.addEventListener("visibilitychange", tt);
		}), ee(() => {
			Je += 1, document.removeEventListener("visibilitychange", tt), ge.value?.close();
		}), n({
			open: $e,
			close: Qe,
			setVisible: et
		}), (e, t) => (r(), w(S, { to: "body" }, [T("dialog", {
			ref_key: "dialog",
			ref: ge,
			class: "tc-detail-dialog",
			"aria-labelledby": "tc-detail-title",
			onCancel: te(Qe, ["prevent"]),
			onClose: Ze,
			onWheel: st
		}, [
			T("header", sn, [
				T("h2", cn, [L("任务 #" + j(k(p)) + " ", 1), k(h) ? (r(), I("span", ln, j(k(W)("task_type", k(h).task_type)), 1)) : _("", !0)]),
				T("span", {
					class: "tc-detail-target",
					title: String(He.value),
					tabindex: "0"
				}, j(He.value), 9, un),
				X.value ? (r(), I("div", {
					key: 0,
					class: x(["tc-detail-status", `tc-detail-status--${k(G)(X.value.status)}`])
				}, [T("strong", null, j(k(W)("status", X.value.status)), 1), T("span", null, "耗时 " + j(k(de)(X.value.duration_ms)), 1)], 2)) : _("", !0),
				k(h) ? (r(), I("label", dn, [t[16] ||= T("span", null, "运行", -1), T("select", {
					value: k(m) || "",
					"aria-label": "选择执行实例",
					disabled: k(g).length < 2 && (!k(m) || !!k(v)),
					onChange: nt
				}, [k(m) && !k(v) ? (r(), I("option", {
					key: 0,
					value: k(m),
					disabled: ""
				}, "运行 #" + j(k(m)) + " 不可用", 9, pn)) : k(g).length ? _("", !0) : (r(), I("option", mn, "暂无运行")), (r(!0), I(b, null, s(k(g), (e) => (r(), I("option", {
					key: e.id,
					value: e.id
				}, "第 " + j(e.run_no || "—") + " 次 · " + j(k(W)("status", e.status)), 9, hn))), 128))], 40, fn)])) : _("", !0),
				T("div", gn, [T("button", {
					type: "button",
					class: "ui-refresh-button",
					disabled: k(R),
					onClick: t[0] ||= (...e) => k(u).refresh && k(u).refresh(...e)
				}, j(k(R) ? "刷新中…" : "刷新"), 9, _n), T("button", {
					type: "button",
					autofocus: "",
					"aria-label": "关闭任务详情",
					onClick: Qe
				}, "关闭")])
			]),
			k(ne) ? (r(), I("div", vn, [
				L("读取任务失败：" + j(k(ne)), 1),
				k(h) ? (r(), I("span", yn, "。保留上次已读取的记录。")) : _("", !0),
				T("button", {
					type: "button",
					disabled: k(R),
					onClick: t[1] ||= (...e) => k(u).refresh && k(u).refresh(...e)
				}, "重试", 8, bn)
			])) : _("", !0),
			k(R) && !k(h) ? (r(), I("div", xn, "正在读取任务详情…")) : _("", !0),
			k(h) ? (r(), I(b, { key: 2 }, [
				X.value?.status === "queued" ? (r(), I("p", Sn, j(k(V)(X.value)), 1)) : _("", !0),
				Ge.value.state === "paused" ? (r(), I("p", Cn, [t[17] ||= L("调试暂停，等待结束调试。", -1), Ge.value.hold_until ? (r(), I(b, { key: 0 }, [L("保留至 " + j(k(Ve)(Ge.value.hold_until)) + "。", 1)], 64)) : _("", !0)])) : _("", !0),
				k(y) ? _("", !0) : (r(), w(Tt, {
					key: 2,
					execution: X.value,
					status: X.value?.status,
					onChild: $e
				}, null, 8, ["execution", "status"])),
				f(on, {
					progress: k(y),
					"task-type": k(h)?.task_type,
					execution: X.value,
					filter: k(O),
					active: k(d),
					context: `${k(p)}:${k(m)}`,
					onFilter: t[2] ||= (e) => O.value = e,
					onChild: $e
				}, null, 8, [
					"progress",
					"task-type",
					"execution",
					"filter",
					"active",
					"context"
				]),
				k(re) ? (r(), I("p", wn, [L("进度读取失败：" + j(k(re)), 1), k(y) ? (r(), I(b, { key: 0 }, [L("；保留上次快照")], 64)) : _("", !0)])) : _("", !0),
				T("div", Tn, [
					T("div", {
						class: "tc-detail-tabs",
						role: "tablist",
						"aria-label": "任务详情视图",
						onKeydown: it
					}, [(r(), I(b, null, s(Se, (e) => T("button", {
						id: `tc-detail-tab-${e.id}`,
						key: e.id,
						type: "button",
						role: "tab",
						"data-detail-tab": e.id,
						"aria-selected": k(D) === e.id,
						"aria-controls": `tc-detail-panel-${e.id}`,
						tabindex: k(D) === e.id ? 0 : -1,
						onClick: (t) => rt(e.id)
					}, j(e.label), 9, En)), 64))], 32),
					T("div", { class: x(["tc-detail-filter", { "is-active": !!k(O) }]) }, [T("span", null, [t[18] ||= L("当前查看：", -1), T("strong", null, j(Ee.value ? k(K)(Ee.value) : k(O) || "全流程"), 1)]), k(O) ? (r(), I("button", {
						key: 0,
						type: "button",
						onClick: t[3] ||= (e) => O.value = null
					}, "清除步骤筛选")) : _("", !0)], 2),
					k(D) === "artifacts" ? _("", !0) : (r(), I("div", Dn, [T("button", {
						type: "button",
						"aria-pressed": (k(D) === "events" ? k(oe) : k(se)) === "start",
						disabled: k(z) || k(B) || !k(m),
						onClick: t[4] ||= (e) => at("start")
					}, "从头加载", 8, On), T("button", {
						type: "button",
						"aria-pressed": (k(D) === "events" ? k(oe) : k(se)) === "tail",
						disabled: k(z) || k(B) || !k(m),
						onClick: t[5] ||= (e) => at("tail")
					}, "最近记录", 8, kn)]))
				]),
				T("div", {
					ref_key: "scroller",
					ref: Y,
					class: "tc-detail-content"
				}, [
					o(T("section", An, [
						k(N) ? (r(), I("p", jn, [L("事件读取失败：" + j(k(N)), 1), T("button", {
							type: "button",
							disabled: k(z),
							onClick: t[6] ||= (e) => k(u).loadEvents()
						}, "重试", 8, Mn)])) : _("", !0),
						k(ce) ? (r(), I("p", Nn, "当前展示最近记录；更早历史可通过“从头加载”读取。")) : _("", !0),
						De.value.length ? _("", !0) : (r(), I("div", Pn, j(k(z) ? "正在读取事件…" : k(O) ? "当前步骤暂无关联事件" : "此运行暂无事件"), 1)),
						(r(!0), I(b, null, s(Ie.value, (e) => (r(), I("article", {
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
							T("div", Fn, [
								T("time", null, j(e.timestamp), 1),
								T("span", {
									class: "tc-event-level",
									"data-level": (e.event.level || "INFO").toUpperCase()
								}, j(e.event.level || "INFO"), 9, In),
								T("strong", Ln, j(e.stageLabel), 1),
								e.association ? (r(), I("span", Rn, j(e.association), 1)) : _("", !0),
								T("span", {
									class: "tc-event-state",
									"data-state": e.state || "info"
								}, j(e.stateLabel), 9, zn),
								T("small", Bn, "事件 " + j(e.event.event_id || e.event.id), 1)
							]),
							T("p", null, j(e.event.message || "—"), 1),
							e.detailJson ? (r(), I("details", Vn, [t[19] ||= T("summary", null, "技术详情", -1), T("pre", null, j(e.detailJson), 1)])) : _("", !0)
						], 2))), 128)),
						k(le) ? (r(), I("button", {
							key: 3,
							class: "tc-load-more",
							type: "button",
							disabled: k(z),
							onClick: t[7] ||= (e) => at("next")
						}, j(k(z) ? "正在读取…" : "继续加载后续事件"), 9, Hn)) : _("", !0)
					], 512), [[ie, k(D) === "events"]]),
					o(T("section", Un, [
						k(P) ? (r(), I("p", Wn, [L("日志读取失败：" + j(k(P)), 1), T("button", {
							type: "button",
							disabled: k(B),
							onClick: t[8] ||= (e) => k(u).loadLogs()
						}, "重试", 8, Gn)])) : _("", !0),
						T("div", Kn, [T("form", {
							class: "tc-log-search",
							role: "search",
							onSubmit: t[11] ||= te((e) => k(u).searchLogs(be.value), ["prevent"])
						}, [
							o(T("input", {
								"onUpdate:modelValue": t[9] ||= (e) => be.value = e,
								type: "search",
								"aria-label": "搜索本次运行完整日志",
								maxlength: "1000",
								placeholder: "搜索本次运行全部已保存日志",
								disabled: !k(U)
							}, null, 8, qn), [[M, be.value]]),
							T("button", {
								type: "submit",
								disabled: k(B) || !k(U)
							}, "搜索全文", 8, Jn),
							k(J) ? (r(), I("button", {
								key: 0,
								type: "button",
								disabled: k(B),
								onClick: t[10] ||= (e) => k(u).searchLogs("")
							}, "清除搜索", 8, Yn)) : _("", !0)
						], 32), T("div", Xn, [
							T("button", {
								type: "button",
								"aria-pressed": ve.value === "text",
								onClick: t[12] ||= (e) => ve.value = "text"
							}, "文本", 8, Zn),
							T("button", {
								type: "button",
								"aria-label": "查看原始日志记录",
								"aria-pressed": ve.value === "raw",
								onClick: t[13] ||= (e) => ve.value = "raw"
							}, "原始记录", 8, Qn),
							k(U) && k(m) && !k(me) ? (r(), I("a", {
								key: 0,
								href: Ae("text"),
								download: ""
							}, "下载文本", 8, $n)) : _("", !0),
							k(U) && k(m) && !k(me) ? (r(), I("a", {
								key: 1,
								href: Ae("jsonl"),
								download: ""
							}, "下载 JSONL", 8, er)) : _("", !0),
							k(U) && k(me) ? (r(), I("small", tr, "末条记录保存完整后可下载")) : _("", !0)
						])]),
						k(U) ? (r(), I("p", nr, [
							L("已加载 " + j(k(E).length) + " 条", 1),
							k(pe) == null ? _("", !0) : (r(), I(b, { key: 0 }, [L(" · 文件 " + j((k(pe) / 1024).toFixed(1)) + " KB", 1)], 64)),
							k(fe) == null ? _("", !0) : (r(), I(b, { key: 1 }, [L(" · 起始字节 " + j(k(fe)), 1)], 64)),
							t[20] ||= L("。", -1),
							k(J) || k(O) ? (r(), I(b, { key: 2 }, [L("当前条件覆盖本次运行全部已保存日志。")], 64)) : (r(), I(b, { key: 3 }, [L("下载可获取本次运行全部已保存内容。")], 64))
						])) : _("", !0),
						k(U) && k(me) ? (r(), I("p", rr, j(je.value), 1)) : _("", !0),
						k(ue) && k(fe) != null ? (r(), I("button", {
							key: 3,
							class: "tc-load-more",
							type: "button",
							disabled: k(B),
							onClick: t[14] ||= (e) => at("previous")
						}, "加载更早日志", 8, ir)) : k(ue) ? (r(), I("p", ar, "当前为最近记录；更早内容可从头加载。")) : _("", !0),
						ke.value.length ? _("", !0) : (r(), I("div", or, j(k(B) ? "正在读取运行日志…" : k(U) ? k(J) || k(O) ? "本次运行全部已保存日志中没有匹配记录" : "此运行暂无日志" : je.value), 1)),
						(r(!0), I(b, null, s(Be.value, (e) => (r(), I("article", {
							key: e.key,
							class: "tc-log-line",
							"data-level": (e.item.level || "INFO").toUpperCase()
						}, [
							T("div", cr, [
								T("time", null, j(e.timestamp), 1),
								T("strong", {
									class: "tc-log-level",
									"data-level": (e.item.level || "INFO").toUpperCase()
								}, j(e.item.level || "INFO"), 9, lr),
								T("span", ur, j(e.item.stage_label || e.item.stage || "未关联步骤"), 1),
								e.item.parts && e.item.parts > 1 ? (r(), I("small", dr, "长内容 " + j(e.item.part) + "/" + j(e.item.parts), 1)) : _("", !0)
							]),
							ve.value === "raw" ? (r(), I("pre", fr, j(e.rawJson), 1)) : (r(), I("pre", pr, j(e.item.message), 1)),
							e.item.truncations?.length ? (r(), I("p", mr, "部分技术字段保存时受到大小限制，请查看原始记录中的截断说明。")) : _("", !0),
							ve.value === "text" && e.detailJson ? (r(), I("details", hr, [t[21] ||= T("summary", null, "技术详情", -1), T("pre", null, j(e.detailJson), 1)])) : _("", !0)
						], 8, sr))), 128)),
						k(H) ? (r(), I("button", {
							key: 6,
							class: "tc-load-more",
							type: "button",
							disabled: k(B),
							onClick: t[15] ||= (e) => at("next")
						}, j(k(B) ? "正在读取…" : "继续加载后续日志"), 9, gr)) : _("", !0)
					], 512), [[ie, k(D) === "logs"]]),
					o(T("section", _r, [
						We.value?.available ? (r(), I("article", vr, [
							t[22] ||= T("h3", null, "Roxy 刷新调试", -1),
							T("p", null, j(We.value.state === "recording" ? "正在抓包" : "诊断已保存") + " · 请求 " + j(k(ye)(We.value.summary).request_count || 0) + " 条", 1),
							k(v)?.result_summary?.debug_browser_kept === !0 ? (r(), I("p", yr, "失败窗口已保留，可在 Roxy 中查看。")) : _("", !0),
							T("div", br, [
								k(we)(We.value.har_url) ? (r(), I("a", {
									key: 0,
									href: k(we)(We.value.har_url),
									download: ""
								}, "下载 HAR", 8, xr)) : _("", !0),
								k(we)(We.value.page_state_url) ? (r(), I("a", {
									key: 1,
									href: k(we)(We.value.page_state_url),
									download: ""
								}, "下载页面现场", 8, Sr)) : _("", !0),
								k(we)(We.value.screenshot_url) ? (r(), I("a", {
									key: 2,
									href: k(we)(We.value.screenshot_url),
									target: "_blank",
									rel: "noopener"
								}, "查看失败截图", 8, Cr)) : _("", !0)
							])
						])) : _("", !0),
						(r(!0), I(b, null, s(Ue.value, (e, t) => (r(), I("article", {
							key: k(q)(e.id) || t,
							class: "tc-artifact"
						}, [
							T("h3", null, j(e.resource_type || "运行资源"), 1),
							T("p", null, j(e.provider || e.state || "—"), 1),
							T("small", null, j(k(Ve)(e.acquired_at || e.created_at)), 1)
						]))), 128)),
						!We.value?.available && !Ue.value.length ? (r(), I("div", wr, "当前 Run 没有诊断资源或产物")) : _("", !0),
						X.value?.result_summary ? (r(), I("details", Tr, [t[23] ||= T("summary", null, "执行结果字段", -1), T("pre", null, j(JSON.stringify(X.value.result_summary, null, 2)), 1)])) : _("", !0)
					], 512), [[ie, k(D) === "artifacts"]])
				], 512),
				T("footer", Er, [T("small", null, "时间按浏览器时区显示 · " + j(k(xe)), 1), _e.value && k(D) !== "artifacts" ? (r(), I("button", {
					key: 0,
					type: "button",
					onClick: ot
				}, "有 " + j(_e.value) + " 条新记录，回到底部", 1)) : k(R) || k(z) || k(B) ? (r(), I("small", Dr, "正在同步记录…")) : _("", !0)])
			], 64)) : _("", !0)
		], 544)]));
	}
});
// ../../../../../code/personal/gpt/turb-gpt-free-register/frontend/node_modules/reka-ui/dist/shared/useGraceArea.js
function kr(e, t) {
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
var [Ir, Lr] = /*#__PURE__*/ Xe("HoverCardRoot"), Rr = /* @__PURE__ */ n({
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
		let n = e, a = t, { openDelay: o, closeDelay: s, enableTouch: c } = re(n);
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
		}), (e, t) => (r(), w(k(et), null, {
			default: i(() => [d(e.$slots, "default", { open: k(l) })]),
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
		let a = e, o = n, s = $e(a), { forwardRef: u, currentElement: p } = ct(), h = Ir(), { isPointerInTransit: g, onPointerExit: _ } = kr(h.triggerElement, p);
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
			p.value && (document.addEventListener("pointerup", b), Br(p.value).forEach((e) => e.setAttribute("tabindex", "-1"))), ut(window, "scroll", (e) => {
				e.target?.contains(h.triggerElement.value) && h.onDismiss();
			}, { capture: !0 });
		}), l(() => {
			document.removeEventListener("pointerup", b), h.hasSelectionRef.value = !1, h.isPointerDownOnContentRef.value = !1;
		}), (e, t) => (r(), w(k(tt), {
			"as-child": "",
			"disable-outside-pointer-events": !1,
			onEscapeKeyDown: t[1] ||= (e) => o("escapeKeyDown", e),
			onPointerDownOutside: t[2] ||= (e) => o("pointerDownOutside", e),
			onFocusOutside: t[3] ||= te((e) => o("focusOutside", e), ["prevent"]),
			onDismiss: k(h).onDismiss
		}, {
			default: i(() => [f(k(at), O({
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
		let n = rt(e, t), { forwardRef: a } = ct(), o = Ir();
		return (t, s) => (r(), w(k(ot), { present: e.forceMount || k(o).open.value }, {
			default: i(() => [f(Vr, O(k(n), {
				ref: k(a),
				onPointerenter: s[0] ||= (e) => k(zr)(k(o).onOpen)(e)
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
		return (e, n) => (r(), w(k(it), C(p(t)), {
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
		let { forwardRef: t, currentElement: n } = ct(), a = Ir();
		a.triggerElement = n;
		function o() {
			setTimeout(() => {
				!a.isPointerInTransitRef.value && !a.open.value && a.onClose();
			}, 0);
		}
		function s(e) {
			a.enableTouch.value && e.pointerType === "touch" && (a.open.value ? a.onDismiss() : a.onOpenChange(!0));
		}
		return (n, c) => (r(), w(k(st), {
			"as-child": "",
			reference: e.reference
		}, {
			default: i(() => [f(k(nt), {
				ref: k(t),
				"as-child": e.asChild,
				as: e.as,
				"data-state": k(a).open.value ? "open" : "closed",
				"data-grace-area-trigger": "",
				onPointerenter: c[0] ||= (e) => k(zr)(k(a).onOpen)(e),
				onPointerleave: c[1] ||= (e) => k(zr)(o)(e),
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
		types: Object.keys(Le)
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
	let n = W("task_type", e);
	return n === e && t ? t : n;
}
function qr(e, t = [], n = "") {
	let r = new Map(e.map((e) => [e.value, e])), i = /* @__PURE__ */ new Set([
		...Object.keys(le.task_type),
		...Object.keys(Le),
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
		return a.find((e) => e.value === t)?.label || W(i, t);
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
}, fi = { class: "tc-filter-footer" }, pi = { role: "status" }, mi = ["disabled"], hi = /*#__PURE__*/ P(/* @__PURE__ */ n({
	__name: "TaskTypeFilter",
	props: {
		value: {},
		facets: {}
	},
	emits: ["apply"],
	setup(e, { emit: t }) {
		let n = e, i = t, c = A(() => Zr(n.value)), l = F([]), u = F(""), d = A(() => !u.value.trim()), f = A(() => qr(n.facets, [...c.value, ...l.value], u.value)), p = F(""), m = A(() => f.value.find((e) => e.key === p.value) || f.value[0]), h = A(() => d.value && m.value ? [m.value] : f.value);
		a(c, (e) => {
			l.value = [...e], p.value = qr(n.facets, e).find((t) => t.options.some((t) => t.value === e[0]))?.key || "";
		}, { immediate: !0 });
		function g(e) {
			return e.filter((e) => l.value.includes(e.value)).length;
		}
		function v(e) {
			let t = e.map((e) => e.value);
			l.value = g(e) === e.length ? l.value.filter((e) => !t.includes(e)) : [.../* @__PURE__ */ new Set([...l.value, ...t])];
		}
		return (e, t) => (r(), I("form", {
			class: "tc-type-filter",
			onSubmit: t[3] ||= te((e) => i("apply", l.value.join(",")), ["prevent"])
		}, [
			o(T("input", {
				"onUpdate:modelValue": t[0] ||= (e) => u.value = e,
				"aria-label": "搜索任务类型",
				placeholder: "搜索类型名称或代码",
				type: "search",
				autocomplete: "off"
			}, null, 512), [[M, u.value]]),
			T("div", { class: x(["tc-type-body", { "is-searching": !d.value }]) }, [d.value ? (r(), I("div", $r, [(r(!0), I(b, null, s(f.value, (e) => (r(), I("button", {
				key: e.key,
				type: "button",
				"aria-pressed": e.key === m.value?.key,
				onClick: (t) => p.value = e.key
			}, [L(j(e.label) + " ", 1), g(e.options) ? (r(), I("span", {
				key: 0,
				"aria-label": `已选 ${g(e.options)} 项`
			}, j(g(e.options)), 9, ti)) : _("", !0)], 8, ei))), 128))])) : _("", !0), T("div", ni, [h.value.length ? _("", !0) : (r(), I("p", ri, "没有匹配的任务类型")), (r(!0), I(b, null, s(h.value, (e) => (r(), I("section", {
				key: e.key,
				"aria-label": e.label
			}, [T("div", ai, [T("h3", null, j(e.label), 1), d.value ? (r(), I("button", {
				key: 0,
				class: "ui-link",
				type: "button",
				onClick: (t) => v(e.options)
			}, j(g(e.options) === e.options.length ? "取消全选本组" : "全选本组"), 9, oi)) : _("", !0)]), T("div", si, [(r(!0), I(b, null, s(e.options, (e) => (r(), I("label", {
				key: e.value,
				class: "tc-filter-option",
				title: e.value
			}, [
				o(T("input", {
					"onUpdate:modelValue": t[1] ||= (e) => l.value = e,
					type: "checkbox",
					value: e.value
				}, null, 8, li), [[E, l.value]]),
				T("span", ui, j(e.label), 1),
				e.count == null ? _("", !0) : (r(), I("span", di, j(e.count), 1))
			], 8, ci))), 128))])], 8, ii))), 128))])], 2),
			T("div", fi, [
				T("span", pi, j(l.value.length ? `已选 ${l.value.length} 种类型` : "全部类型"), 1),
				T("button", {
					type: "button",
					disabled: !l.value.length,
					onClick: t[2] ||= (e) => l.value = []
				}, "清空选择", 8, mi),
				t[4] ||= T("button", { type: "submit" }, "应用筛选", -1)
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
				...Object.keys(le[e] || {}),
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
		function S() {
			i("update:modelValue", Qr(n.column, n.modelValue)), i("done");
		}
		return (t, n) => e.column.key === "type" ? (r(), w(hi, {
			key: 0,
			value: e.modelValue.type,
			facets: e.facets.task_type || [],
			onApply: n[0] ||= (e) => {
				v("type", e), i("done");
			}
		}, null, 8, ["value", "facets"])) : (r(), I("form", {
			key: 1,
			class: "tc-filter-fields",
			onSubmit: n[7] ||= te((e) => i("done"), ["prevent"])
		}, [e.column.kind === "search" ? (r(), I("div", gi, [T("label", { for: `${k(c)}-search` }, j(e.column.key === "task_id" ? "任务 ID" : e.column.label), 9, _i), T("input", {
			id: `${k(c)}-search`,
			value: d.value,
			type: "search",
			inputmode: e.column.key === "task_id" ? "numeric" : void 0,
			placeholder: e.column.placeholder,
			onInput: n[1] ||= (e) => v(u.value, e.target.value)
		}, null, 40, vi)])) : e.column.kind === "select" ? (r(), I(b, { key: 1 }, [m.value.length > 8 ? o((r(), I("input", {
			key: 0,
			"onUpdate:modelValue": n[2] ||= (e) => l.value = e,
			type: "search",
			class: "list-filter-search",
			"aria-label": `搜索${e.column.label}选项`,
			placeholder: "筛选选项...",
			autocomplete: "off"
		}, null, 8, yi)), [[M, l.value]]) : _("", !0), T("div", {
			class: "tc-filter-options",
			role: "radiogroup",
			"aria-label": e.column.label
		}, [
			l.value.trim() ? _("", !0) : (r(), I("label", {
				key: 0,
				class: x(["tc-filter-option", { "is-selected": !d.value }])
			}, [T("input", {
				type: "radio",
				name: k(c),
				value: "",
				checked: !d.value,
				onChange: n[3] ||= (e) => v(u.value, ""),
				onClick: n[4] ||= (e) => y("", e)
			}, null, 40, xi), T("span", Si, j(f[e.column.group || ""] || "全部"), 1)], 2)),
			(r(!0), I(b, null, s(g.value, (e) => (r(), I("label", {
				key: e.value,
				class: x(["tc-filter-option", { "is-selected": d.value === e.value }])
			}, [
				T("input", {
					type: "radio",
					name: k(c),
					value: e.value,
					checked: d.value === e.value,
					onChange: (t) => v(u.value, e.value),
					onClick: (t) => y(e.value, t)
				}, null, 40, Ci),
				T("span", wi, j(e.text), 1),
				e.count == null ? _("", !0) : (r(), I("span", Ti, j(e.count), 1))
			], 2))), 128)),
			g.value.length ? _("", !0) : (r(), I("p", Ei, "没有匹配的选项"))
		], 8, bi)], 64)) : (r(), I("div", Di, [
			n[8] ||= T("p", { class: "tc-filter-hint" }, "按创建日期筛选任务。", -1),
			T("div", Oi, [T("label", { for: `${k(c)}-from` }, "创建日期起", 8, ki), T("input", {
				id: `${k(c)}-from`,
				value: e.modelValue.created_from,
				type: "date",
				onInput: n[5] ||= (e) => v("created_from", e.target.value)
			}, null, 40, Ai)]),
			T("div", ji, [T("label", { for: `${k(c)}-to` }, "创建日期止", 8, Mi), T("input", {
				id: `${k(c)}-to`,
				value: e.modelValue.created_to,
				type: "date",
				onInput: n[6] ||= (e) => v("created_to", e.target.value)
			}, null, 40, Ni)])
		])), T("div", Pi, [T("button", {
			type: "button",
			class: "ui-link",
			disabled: !k(Yr)(e.column, e.modelValue),
			onClick: S
		}, "清除此列", 8, Fi), n[9] ||= T("button", {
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
		let n = e, a = t, c = F(Jr[0].key), l = A(() => Jr.find((e) => e.key === c.value)), u = A(() => Jr.filter((e) => Yr(e, n.modelValue)).length);
		return (t, n) => (r(), I("div", Li, [f(Ue, {
			label: "任务条件",
			wide: c.value === "type",
			"trigger-label": u.value ? `筛选（${u.value}）` : "筛选",
			active: u.value > 0,
			open: e.open,
			"onUpdate:open": n[3] ||= (e) => a("update:open", e)
		}, {
			default: i(() => [T("label", Ri, [n[4] ||= L("筛选列", -1), o(T("select", { "onUpdate:modelValue": n[0] ||= (e) => c.value = e }, [(r(!0), I(b, null, s(k(Jr), (t) => (r(), I("option", {
				key: t.key,
				value: t.key
			}, j(t.label) + j(k(Yr)(t, e.modelValue) ? " · 已筛选" : ""), 9, zi))), 128))], 512), [[v, c.value]])]), (r(), w(Ii, {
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
		return (t, a) => (r(), w(Ue, {
			label: e.column.label,
			wide: e.column.key === "type",
			active: k(Yr)(e.column, e.modelValue),
			summary: k(Xr)(e.column, e.modelValue, e.facets),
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
	let r = `${e === "status" ? "执行状态" : "目标状态"}：${W(e, t)}${t ? `（${t}）` : ""}`;
	return n && n !== t ? `${r} · 原始状态：${n}` : r;
}
function qi(e) {
	return e.next_actions?.some((e) => e.action === "await_child") ? "等待子任务" : "等待中";
}
function Ji(e) {
	let t = String(e.status || ""), n = String(e.target_status || ""), r = {
		label: W("status", t),
		tone: G(t),
		title: Ki("status", t, e.internal_status)
	};
	e.debug_pause ? (r.label = "已暂停", r.tone = "warning", r.secondary = "等待结束调试", r.title = `调试暂停 · ${r.title}`) : ["queued", "pending"].includes(t) ? (r.label = "排队中", r.tone = "warning", r.secondary = V(e) || void 0) : Ui.has(t) ? (r.label = "进行中", t === "waiting" && (r.secondary = V(e) || qi(e)), ["stopping", "cancelling"].includes(t) && (r.secondary = "停止中"), t === "settling" && (r.secondary = "收尾中")) : t === "success" ? r.label = "已完成" : t === "partial_success" ? r.label = "部分完成" : Hi.has(t) ? (r.label = "失败", r.tone = "danger") : Wi.has(t) && (r.label = "已停止");
	let i = !e.debug_pause && (Hi.has(n) && Hi.has(t) || n === "completed" && t === "success" || n === "in_progress" && Ui.has(t) || n === "pending" && [
		"queued",
		"pending",
		"waiting"
	].includes(t) || n === "cancelled" && ["cancelled", "stopped"].includes(t));
	return {
		execution: r,
		target: !n || i ? null : {
			label: Gi[n] || W("target_status", n),
			tone: G(n),
			title: Ki("target_status", n, e.internal_target_status)
		}
	};
}
// src/features/tasks/resultSummary.ts
var Z = (e, t = "neutral", n) => ({
	label: e,
	...n ? { secondary: n } : {},
	tone: t
}), Yi = (e) => Array.isArray(e) ? e.map(H) : [], Q = (e) => String(e || "").toLowerCase(), $ = /* @__PURE__ */ new Set([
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
	return Yi(e.account_promotions).some((e) => e.plan && e.kind) || [
		"plus_promo_kind",
		"plus_promo_eligible",
		"plus_trial_eligible",
		"plus_discount_eligible",
		"plus_promo_discount_percentage",
		"plus_trial_discount_percentage"
	].some((t) => e[t] != null);
}
function $i(e) {
	let t = H(e.result_summary), n = e.diagnostic_state === "ready" ? e.diagnostic : null;
	return e.status === "success" && !e.error_message && !e.error_code && !e.error_info && !$.has(Q(e.internal_status)) && !$.has(Q(t.status)) && !Xi.has(Q(t.status)) && ![
		"not_created",
		"email_verification_pending",
		"credential_pending_confirmation",
		"in_progress",
		"deactivated",
		"account_deactivated"
	].includes(Q(e.target_status)) && (!n || !n.primary && !n.issues.length && !n.actions.some(Zi));
}
function ea(e) {
	let t = H(e.result_summary), n = {
		...e,
		error_message: void 0,
		error_info: void 0,
		error_code: void 0
	};
	if (e.task_type === "plan_check") {
		let r = Array.isArray(t.plan_check_countries) && !t.plan_check_countries.length, i = r ? [] : Yi(t.plan_check_country_results).filter((e) => e.country), a = i.filter((e) => Qi(H(e.result))), o = typeof (t.current_plan_type || t.plan_type) == "string" ? String(t.current_plan_type || t.plan_type) : "", s = Qi(t) || a.length ? [U({
			...n,
			result_summary: {
				...t,
				current_plan_type: o,
				plan_check_country_results: a
			}
		})] : [
			o ? `套餐 ${o}` : "",
			...Yi(t.country_failures).map((e) => e.country && e.summary ? `${e.country}：${e.summary}` : ""),
			!r && Array.isArray(t.failed_countries) && t.failed_countries.length ? `失败国家：${t.failed_countries.map((e) => typeof e == "string" ? e : String(H(e).country || "")).filter(Boolean).join("、")}` : ""
		].filter(Boolean);
		if (i.length !== a.length && (Qi(t) || a.length)) {
			let e = oa(n, "查询失败");
			s[0] = [[
				o ? `套餐 ${o}` : "",
				e.label,
				e.secondary
			].filter(Boolean).join(" · "), ...s[0].split("\n").slice(1)].join("\n");
		}
		for (let t of i.filter((e) => !Qi(H(e.result)))) {
			let n = H(t.result), r = Object.keys(n).length > 0 && !!t.last_success_at, i = t.status !== "success" && r || ["queued", "running"].includes(String(e.status)), a = [`${String(t.country).toUpperCase()}${i ? "（历史）" : ""}`], o = n.current_plan_type || n.plan_type;
			a.push((t.status === "success" || r) && typeof o == "string" ? `套餐 ${o}` : W("status", t.status)), (t.error || t.http_status) && a.push(`本次查询${t.status === "cancelled" ? "取消" : "失败"}: ${t.error || `HTTP ${t.http_status}`}`), t.checked_at && a.push(`查询于 ${Ve(t.checked_at)}`), r && i && a.push(`显示上次成功快照；上次成功查询: ${Ve(t.last_success_at)}`), s.push(a.join("\n"));
		}
		return s;
	}
	if (e.task_type === "extract_link") {
		let e = Q(t.extraction_status), r = Q(t.payment_status);
		if (e || r || typeof t.has_link == "boolean" || t.link_type) return [U(n)];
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
		let r = n.flatMap(([e, n, r]) => typeof t[e] == "number" && Number.isSafeInteger(t[e]) && Number(t[e]) >= 0 ? [`${n} ${t[e]}${r}`] : []), i = Array.isArray(t.reasons) ? Yi(t.reasons) : Object.entries(H(t.reasons)).map(([e, t]) => ({
			code: e,
			count: t
		}));
		for (let { code: e, count: t } of i) {
			if (typeof e != "string" || !/^[a-z0-9_.-]{1,100}$/i.test(e) || typeof t != "number" || !Number.isSafeInteger(t) || t <= 0) continue;
			let n = X({ cause_code: e });
			r.push(`${n === X() ? e : n} ${t}`);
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
	}[e]} ${t[e]}`] : []) : e.task_type === "email_change" && t.email_change_confirmed === !0 && typeof H(t.post_change_live_check).accepted == "boolean" || e.task_type === "codex_retry" && t.ok === !0 && [
		"success",
		"failed",
		"cancelled"
	].includes(Q(H(t.sub2api_sync).status)) || e.task_type === "codex_token_refresh" && t.ok === !0 && t.sub2_sync === "failed" ? [U(n)] : e.task_type === "sub2api_manual_upload" && t.uploaded === !0 && (e.status !== "success" || t.ok === !1) ? ["上传已完成，回写待确认"] : [];
}
function ta(e) {
	let t = ea(e), n = e.diagnostic;
	e.diagnostic_state === "ready" && n && (n.primary || n.issues.length || n.actions.some(Zi) || !$i(e)) && t.push(...[n.primary, ...n.issues].flatMap((e) => e ? [ue(e.reason_code)] : []), ...oe(n));
	let r = e.error_info;
	return (r?.summary || r?.cause_summary || e.error_message) && t.push(B(r, e.error_message)), t.push(...[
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
		let n = Q(t[e]).trim();
		if (n) {
			if ($.has(n) || ["unknown.unclassified", "task.pending"].includes(n) || /(?:_receipt_missing|_failure_diagnostics_missing|_evidence_missing|_unconfirmed|_request_unknown|\.confirmation|\.safety)$/.test(n)) return !1;
			if (X({ [e]: n }) !== X()) return !0;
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
	let n = H(e.result_summary), r = Q(e.status), i = Q(n.extraction_status), a = Q(n.payment_status);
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
	].includes(r) ? Z("提链成功", "warning", "后续已中断") : $.has(r) || $.has(Q(e.internal_status)) ? Z("提链成功", "warning", "后续待确认") : ["failed", "partial_success"].includes(r) ? Z("提链成功", "danger", "后续失败") : Z("提链成功", "success") : Xi.has(i) || na(e) ? Z(t, "danger") : $.has(i) ? Z("提链待确认", "warning") : ["pending", "queued"].includes(i) ? Z("等待提链", "warning") : i === "running" ? Z("提链中", "active") : r === "cancelled" ? Z("已取消") : ["stopped", "interrupted"].includes(r) ? Z("执行已中断", "warning") : $.has(r) || $.has(Q(e.internal_status)) ? Z("提链待确认", "warning") : e.error_message || e.error_info || n.ok === !1 || r === "failed" ? Z(t, "danger") : n.ok === !0 ? Z("提链流程完成", "success") : Z("提链结果缺失", "warning");
}
function oa(e, t) {
	let n = H(e.result_summary), r = Q(e.status), i = Array.isArray(n.plan_check_countries) && n.plan_check_countries.length === 0, a = i ? [] : Yi(n.plan_check_country_results).filter((e) => e.country), o = a.length ? a.filter((e) => e.status === "success").length : Number(n.country_success_count || 0), s = a.length ? a.filter((e) => ["failed", "cancelled"].includes(Q(e.status))).length : !i && Array.isArray(n.failed_countries) ? n.failed_countries.length : 0, c = a.length || (i ? 0 : Number(n.country_total_count || 0)), l = a.length ? a.flatMap((e) => {
		let t = e.status === "success", n = H(e.result);
		return !t && !e.last_success_at ? [] : Yi(n.account_promotions).map((e) => ({
			...e,
			stale: !t || e.stale === !0
		}));
	}) : Yi(n.account_promotions), u = l.some((e) => e.stale === !0) || a.some((e) => e.status !== "success" && e.last_success_at && Object.keys(H(e.result)).length > 0);
	if (s > 0 && o > 0 || !i && n.plan_check_partial === !0) return Z("部分失败", "warning", u ? "含历史数据" : void 0);
	if (c > 0 && s >= c) return u ? Z("查询失败", "danger", "含历史数据") : Z(t, "danger");
	if (na(e)) return Z(t, "danger");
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
function sa(e, t) {
	let n = me(e);
	if (n) return n;
	let r = H(e.result_summary), i = Q(e.status), a = e.task_type, o = t && [...t].length <= 10 ? t : "执行异常";
	if (e.debug_pause) return Z("调试已暂停", "warning");
	if (["queued", "pending"].includes(i)) {
		let t = e.admission_wait_reasons?.[0]?.code || e.admission_wait_reason || "";
		return Z(ra[String(t)] || "等待执行", "warning");
	}
	if (i === "waiting") {
		let t = e.admission_wait_reasons?.[0]?.code || e.admission_wait_reason || "";
		return Z(ra[String(t)] || qi(e), "warning");
	}
	if (i === "running") return Z("执行中", "active");
	if (["stopping", "cancelling"].includes(i)) return Z("正在停止", "warning");
	if (i === "settling") return Z("正在收尾", "active");
	if (a === "extract_link") return aa(e, o);
	if (a === "email_change" && r.email_change_confirmed === !0) return Z("邮箱已换绑", "success", H(r.post_change_live_check).accepted ? "刷新已排队" : "刷新待处理");
	if (a === "codex_retry" && r.ok === !0) {
		let e = Q(H(r.sub2api_sync).status);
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
	if (a === "plan_check") return oa(e, o);
	if (i === "cancelled") return Z("已取消");
	if (["stopped", "interrupted"].includes(i)) return Z("执行已中断", "warning");
	if (na(e)) return Z(o, "danger");
	if ($.has(i) || $.has(Q(e.internal_status)) || $.has(Q(r.status))) return Z("结果待确认", "warning");
	if (["deactivated", "account_deactivated"].includes(Q(e.target_status)) || i === "deactivated") return Z("账号已停用", "danger");
	let s = a === "sub2api_scan" || a === "c2a_scan";
	if (e.error_message || e.error_info || Xi.has(i) || !s && r.ok === !1) return Z(o, "danger");
	if (i === "partial_success") return Z("部分完成", "warning");
	if (s) return i === "success" ? Z(a === "c2a_scan" && r.continuation_only === !0 ? "接续检查完成" : ia[a], "success") : Z("扫描未完成", "warning");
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
	return a === "deactivation_mail" && typeof r.detected == "boolean" ? Z(r.detected ? "发现封号邮件" : "未见封号邮件", r.detected ? "warning" : "neutral") : a === "live_check" && r.ok === !0 ? Z("账号正常", "success") : a === "token_refresh" && r.ok === !0 ? Z("令牌已刷新", "success") : a === "account_inspection_batch" && Number(r.failed_count) > 0 ? Z("巡检已完成", "warning", "存在失败") : i === "success" || r.ok === !0 ? Z(ia[a] || "任务已完成", "success") : Z("结果未记录");
}
function ca(e, t = "执行异常") {
	let n = $i(e), r = sa(e.diagnostic_state === "stale" && n ? {
		...e,
		diagnostic_state: "legacy",
		diagnostic: null
	} : e, t);
	return n && r.tone === "success" && !ea(e).length ? Z("成功", "success") : r;
}
// src/features/tasks/TaskResultCell.vue?vue&type=script&setup=true&lang.ts
var la = ["aria-describedby"], ua = /*#__PURE__*/ P(/* @__PURE__ */ n({
	__name: "TaskResultCell",
	props: { task: {} },
	setup(e) {
		let t = e, n = h(), a = A(() => ca(t.task, X(t.task.error_info))), o = A(() => ta(t.task));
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
		return (e, t) => o.value.length ? (r(), w(k(Rr), {
			key: 0,
			"open-delay": 150,
			"close-delay": 150,
			"enable-touch": ""
		}, {
			default: i(({ open: e }) => [f(k(Wr), { "as-child": "" }, {
				default: i(() => [T("button", {
					type: "button",
					class: "tc-result-trigger",
					"aria-describedby": e ? k(n) : void 0,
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
				])], 40, la)]),
				_: 2
			}, 1024), f(k(Ur), null, {
				default: i(() => [f(k(Hr), {
					id: k(n),
					class: "tc-result-popover list-result-details",
					role: "tooltip",
					side: "top",
					align: "start",
					"side-offset": 6,
					"collision-padding": 12,
					"hide-when-detached": ""
				}, {
					default: i(() => [(r(!0), I(b, null, s(o.value, (e, t) => (r(), I("p", { key: t }, j(e), 1))), 128))]),
					_: 1
				}, 8, ["id"])]),
				_: 1
			})]),
			_: 1
		})) : (r(), w(He, {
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
		filters: { default: R },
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
		function S(e) {
			return String(e.email_snapshot || e.email || "").trim();
		}
		function C(e) {
			return Se(e) || e.current_stage_label || W("stage", e.current_stage);
		}
		function E(e) {
			return [
				e.current_stage_label || W("stage", e.current_stage),
				Se(e),
				de(e.duration_ms)
			].filter(Boolean).join(" · ");
		}
		function D(e) {
			return String(e.bulk_batch_id || H(e.bulk_context).batch_id || "");
		}
		function ee(e) {
			return String(e.bulk_round_id || H(e.bulk_context).round_id || "");
		}
		return t({ resetColumns: v }), (t, n) => (r(), I("div", {
			class: "ui-table-scroll tc-table-scroll",
			tabindex: "0",
			"aria-label": "任务列表，可横向滚动",
			"aria-busy": e.loading
		}, [T("table", {
			class: "ui-table ui-table--sticky-end ui-table--cards tc-table",
			style: N({ "--ui-table-width": `${k(m).reduce((e, t) => e + t, 0)}px` })
		}, [
			n[3] ||= T("caption", { class: "ui-sr-only" }, "任务中心列表，选择任务可批量操作", -1),
			T("colgroup", null, [(r(!0), I(b, null, s(k(m), (e, t) => (r(), I("col", {
				key: t,
				style: N({ width: `${e}px` })
			}, null, 4))), 128))]),
			T("thead", null, [T("tr", null, [(r(), I(b, null, s(d, (t, i) => T("th", {
				key: t,
				scope: "col",
				class: x({ "ui-col-check": i === 0 }),
				title: t === "创建 / 完成" ? `时间按 ${k(p)} 显示` : void 0
			}, [i === 0 ? (r(), I("input", {
				key: 0,
				type: "checkbox",
				"aria-label": "全选当前页任务",
				checked: c.value,
				indeterminate: l.value,
				disabled: !e.items.length,
				onChange: n[0] ||= (e) => o("selectPage", e.target.checked)
			}, null, 40, pa)) : (r(), I(b, { key: 1 }, [i < d.length - 1 && k(Jr)[i - 1] ? (r(), w(Vi, {
				key: 0,
				column: k(Jr)[i - 1],
				"model-value": e.filters,
				facets: e.facets,
				open: e.openFilter === k(Jr)[i - 1].key,
				"onUpdate:modelValue": n[1] ||= (e) => o("update:filters", e),
				"onUpdate:open": (e) => o("update:openFilter", e ? k(Jr)[i - 1].key : null)
			}, null, 8, [
				"column",
				"model-value",
				"facets",
				"open",
				"onUpdate:open"
			])) : (r(), I(b, { key: 1 }, [L(j(t), 1)], 64)), i < d.length - 1 ? (r(), w(Ke, {
				key: 2,
				label: t,
				onStart: (e) => k(h)(i, e),
				onNudge: (e) => k(g)(i, e)
			}, null, 8, [
				"label",
				"onStart",
				"onNudge"
			])) : _("", !0)], 64))], 10, fa)), 64))])]),
			T("tbody", null, [(r(!0), I(b, null, s(u.value, ({ task: t, execution: n, target: a }) => (r(), I("tr", {
				key: t.id,
				class: x({ "is-selected": e.selected.has(t.id) })
			}, [
				T("td", ma, [T("input", {
					type: "checkbox",
					checked: e.selected.has(t.id),
					"aria-label": `选择任务 #${t.id}`,
					onChange: (e) => o("select", t.id, e.target.checked)
				}, null, 40, ha)]),
				T("td", ga, [T("button", {
					type: "button",
					class: "ui-link tc-task-id",
					onClick: (e) => o("detail", t.id)
				}, "#" + j(t.id), 9, _a)]),
				T("td", va, [f(He, { text: k(W)("task_type", t.task_type) }, null, 8, ["text"])]),
				T("td", ya, [y(t) || S(t) ? (r(), w(He, {
					key: 0,
					text: y(t) || "—",
					secondary: S(t) || void 0
				}, {
					default: i(() => [y(t) ? (r(), I("strong", ba, j(y(t)), 1)) : (r(), I("span", xa, "—"))]),
					_: 2
				}, 1032, ["text", "secondary"])) : (r(), I("span", Sa, "—"))]),
				T("td", Ca, [T("span", {
					class: x(["ui-badge tc-badge", `ui-badge--${n.tone}`]),
					title: n.title
				}, j(n.label), 11, wa), n.secondary ? (r(), I("span", {
					key: 0,
					class: "tc-subline tc-cell-line",
					title: n.secondary
				}, j(n.secondary), 9, Ta)) : _("", !0)]),
				T("td", Ea, [a ? (r(), I("span", {
					key: 0,
					class: x(["ui-badge tc-badge", `ui-badge--${a.tone}`]),
					title: a.title
				}, j(a.label), 11, Da)) : (r(), I("span", Oa, "—"))]),
				T("td", ka, [f(He, {
					text: t.batch_title || t.batch_uuid || (D(t) ? "查看批次" : "单任务"),
					secondary: k(W)("trigger", t.trigger)
				}, {
					default: i(() => [D(t) ? (r(), I("button", {
						key: 0,
						type: "button",
						class: "ui-link",
						onClick: (e) => o("batch", D(t), ee(t))
					}, j(t.batch_title || t.batch_uuid || "查看批次"), 9, Aa)) : (r(), I(b, { key: 1 }, [L(j(t.batch_title || t.batch_uuid || "单任务"), 1)], 64))]),
					_: 2
				}, 1032, ["text", "secondary"])]),
				T("td", ja, [f(He, {
					text: `${t.run_count || 0} 次`,
					secondary: `最近 #${t.last_run_no || "—"}`
				}, null, 8, ["text", "secondary"])]),
				T("td", Ma, [f(He, {
					text: C(t),
					secondary: k(de)(t.duration_ms),
					title: E(t),
					tone: k(Se)(t) ? "danger" : "neutral"
				}, null, 8, [
					"text",
					"secondary",
					"title",
					"tone"
				])]),
				T("td", Na, [f(He, {
					text: k(Ve)(t.created_at),
					secondary: k(Ve)(t.completed_at)
				}, null, 8, ["text", "secondary"])]),
				T("td", Pa, [f(ua, { task: t }, null, 8, ["task"])]),
				T("td", Fa, [T("div", Ia, [
					T("button", {
						type: "button",
						class: "ui-link",
						onClick: (e) => o("detail", t.id)
					}, "详情", 8, La),
					k(ce)(t) ? (r(), I("button", {
						key: 0,
						type: "button",
						class: "ui-link",
						disabled: e.busy,
						onClick: (e) => o("action", t, "retry")
					}, "重跑", 8, Ra)) : _("", !0),
					k(pe)(t) ? (r(), I("button", {
						key: 1,
						type: "button",
						class: "ui-link ui-link--danger",
						disabled: e.busy,
						onClick: (e) => o("action", t, "terminate")
					}, j(t.status === "queued" ? "取消" : "终止"), 9, za)) : _("", !0),
					k(fe)(t) ? _("", !0) : (r(), I("button", {
						key: 2,
						type: "button",
						class: "ui-link ui-link--danger",
						disabled: e.busy,
						onClick: (e) => o("action", t, "delete")
					}, "删除", 8, Ba))
				])])
			], 2))), 128)), e.items.length ? _("", !0) : (r(), w(qe, {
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
	let n = e(R()), r = F(1), i = F(20), o = F(0), s = F([]), c = F({}), l = F(/* @__PURE__ */ new Set()), d = F(!1), f = F(""), p = F(!1), m = A(() => Math.max(1, Math.ceil(o.value / i.value))), h = 0, g = null, _, v, y = 0, b = 0, x = "", S = "", C = "", w = !1, T = /* @__PURE__ */ new Set([
		"task_id",
		"target",
		"batch",
		"result"
	]), E, D = () => JSON.stringify({ ...n }), ee = (e = D()) => w && (x !== e || Date.now() - b >= 3e4);
	function O(e = 0, n = !1) {
		clearTimeout(v);
		let r = ++y, i = () => {
			r === y && p.value && !document.hidden && k({ background: n });
		};
		e ? v = setTimeout(i, e) : t(i);
	}
	let te = () => {
		clearTimeout(_), p.value && !document.hidden && (_ = setTimeout(() => void k({ background: !0 }), 5e3));
	};
	async function k(e = {}) {
		clearTimeout(_), clearTimeout(v), ++y;
		let t = {
			...n,
			page: r.value,
			page_size: i.value
		}, a = JSON.stringify(t), u = D(), p = !!(e.metadata || ee(u)), w = ++h;
		g?.abort(), g = new AbortController(), d.value = !e.background || C !== a;
		try {
			let e = await ae.list({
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
			w === h && !mt(e) && (f.value = e instanceof Error ? e.message : "任务列表加载失败");
		} finally {
			w === h && (d.value = !1, g = null, !p && ee() ? O(0, !0) : te());
		}
	}
	function j(e) {
		e !== p.value && (p.value = e, clearTimeout(_), clearTimeout(v), e && !document.hidden ? O(0, !0) : (++y, g?.abort(), ++h, d.value = !1));
	}
	function ne(e) {
		e !== w && (w = e, !g && ee() && p.value && !document.hidden && O(0, !0));
	}
	function M(e, t = !0) {
		Object.assign(n, t ? {
			...R(),
			...e
		} : e), r.value = 1, l.value = /* @__PURE__ */ new Set();
	}
	function re(e, t) {
		let n = new Set(l.value);
		t ? n.add(e) : n.delete(e), l.value = n;
	}
	function N(e) {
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
		E = void 0, ++h, g?.abort(), O(a);
	});
	let ie = () => {
		clearTimeout(_), document.hidden ? (++y, clearTimeout(v), g?.abort(), ++h, d.value = !1) : p.value && O(0, !0);
	};
	return document.addEventListener("visibilitychange", ie), u(() => {
		++h, ++y, g?.abort(), clearTimeout(_), clearTimeout(v), document.removeEventListener("visibilitychange", ie);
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
		refresh: k,
		setVisible: j,
		setFacetsVisible: ne,
		applyFilters: M,
		toggle: re,
		togglePage: N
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
		let l = e, u = c, d = Ha(), { filters: p, page: m, size: h, pages: v, total: S, items: C, facets: w, selected: E, loading: D, error: O, visible: ne } = d, M = F(null), re = F(null), N = F(!1), P = F(null), L = F(null), R = F(p.target || ""), B;
		a(() => p.target, (e) => {
			clearTimeout(B), R.value = e || "";
		}), ee(() => clearTimeout(B)), a(P, (e) => {
			d.setFacetsVisible(e === "mobile" || Jr.some((t) => t.key === e && t.kind === "select"));
		});
		let oe = A(() => Jr.filter((e) => Yr(e, p))), se = A(() => !!p.team_id), ce = A(() => {
			let e = oe.value.map((e) => {
				let t = `${e.label}：${Xr(e, p, w.value)}`, n = e.key === "type" ? Zr(p.type).length : 0;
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
		}), V = F([]), le = A(() => C.value.filter((e) => E.value.has(e.id))), ue = A(() => Object.fromEntries([
			"retry",
			"cancel",
			"terminate",
			"delete"
		].map((e) => [e, le.value.filter((t) => Ce(t, e)).length]))), U = {
			retry: "重跑",
			cancel: "取消排队",
			terminate: "终止运行",
			delete: "删除"
		};
		function de(e) {
			Object.assign(p, e);
		}
		function pe(e) {
			clearTimeout(B);
			let t = e.trim();
			t !== (p.target || "") && de({
				...p,
				target: t
			});
		}
		function W(e) {
			R.value = e, clearTimeout(B), B = setTimeout(() => pe(e), 250);
		}
		function G() {
			clearTimeout(B), R.value = "", pe(""), L.value?.focus();
		}
		function K(e) {
			if (e === "team_id") {
				de({
					...p,
					team_id: ""
				});
				return;
			}
			let t = Jr.find((t) => t.key === e);
			t && de(Qr(t, p));
		}
		function q() {
			p.team_id && window.TeamsPage?.navigate?.({
				view: "detail",
				team_id: p.team_id,
				section: "invitations"
			});
		}
		function me(e, t, n) {
			M.value?.open(e, t, n);
		}
		async function he(e = {}) {
			e.filters && (e.taskId || M.value?.close?.(), d.applyFilters(e.filters)), e.taskId && (await t(), me(e.taskId, e.runId, e.stepId));
		}
		function J(e) {
			e || (P.value = null), d.setVisible(e);
		}
		function ge() {
			M.value?.close();
		}
		async function Y(e = {}) {
			ne.value && await d.refresh(e);
		}
		function _e() {
			Y(), u("changed");
		}
		async function ve(e, t) {
			if (!N.value && !(t === "delete" && fe(e))) {
				if (t !== "retry") {
					let n = t === "delete" ? `确定删除任务 #${e.id}？\n\n任务会从任务中心隐藏，历史审计记录仍会保留。` : e.status === "queued" ? `确定取消排队中的任务 #${e.id}？` : `确定终止任务 #${e.id}？\n\n任务会立即收口，已发出的远端请求证据会保留。`;
					if (!window.confirm(n)) return;
				}
				N.value = !0, V.value = [];
				try {
					let n = await ae.action(e.id, t), r = H(n.data || n), i = t === "retry" ? r.round_id || r.bulk_round_id ? "重跑已受理，已创建所属批次的新轮次" : "任务已重新入队" : t === "delete" ? "任务已删除" : n.state === "cancelled" ? "任务已取消" : "任务已终止，原请求证据已保留";
					pt(i, void 0, l.notify), E.value.delete(e.id), await Y(), u("changed");
				} catch (e) {
					pt(`${U[t]}失败：${e instanceof Error ? e.message : String(e)}`, void 0, l.notify);
				} finally {
					N.value = !1;
				}
			}
		}
		async function ye(e) {
			if (N.value) return;
			let t = le.value.filter((t) => Ce(t, e));
			if (!t.length) return;
			let n = e === "retry" ? "原任务记录和运行日志会保留，废号或无重跑来源的任务会跳过。" : e === "cancel" ? "只取消尚未开始的排队任务。" : e === "delete" ? "任务会从任务中心隐藏，历史审计记录仍会保留。" : "运行中的任务会立即收口，已发出的远端请求证据会保留。";
			if (window.confirm(`确定${U[e]}选中的 ${t.length} 个任务吗？\n\n${n}`)) {
				N.value = !0, V.value = [];
				try {
					let n = t.map((e) => e.id), r = e === "terminate" ? await ae.bulk(e, n, { onAccepted: (e) => {
						pt(`终止请求已受理，正在等待结果（命令 ${e.command_id}）`, void 0, l.notify);
					} }) : await ae.bulk(e, n), i = Array.isArray(r.accepted) ? r.accepted : [];
					V.value = (r.skipped || []).map((e) => ({
						id: e.task_id,
						message: e.error || e.message || "操作未接受"
					}));
					let a = Number(r.accepted_count ?? i.length), o = "";
					if (e === "cancel") {
						let e = i.filter((e) => e.state === "cancelled").length, t = i.filter((e) => e.state === "cancelling").length;
						o = `已取消 ${e} 个，取消中 ${t} 个${a - e - t > 0 ? `，已受理 ${a - e - t} 个` : ""}`;
					} else o = `已${U[e]} ${a} 个`;
					let s = new Set(i.map((e) => String(e.task_id)));
					E.value = new Set([...E.value].filter((e) => !s.has(String(e)))), V.value.length && (o += `，跳过 ${V.value.length} 个`), pt(o, void 0, l.notify), await Y(), u("changed");
				} catch (t) {
					pt(t instanceof z ? t.message : `${U[e]}失败：${t instanceof Error ? t.message : String(t)}`, void 0, l.notify);
				} finally {
					N.value = !1;
				}
			}
		}
		return n({
			open: he,
			refresh: Y,
			closeDetail: ge,
			setVisible: J
		}), (e, t) => (r(), I(b, null, [o(T("section", Ua, [T("div", Wa, [
			f(ft, { filtered: oe.value.length > 0 || se.value }, {
				actions: i(() => [
					k(p).team_id ? (r(), I("button", {
						key: 0,
						type: "button",
						class: "ui-button",
						onClick: q
					}, "返回该 Team")) : _("", !0),
					f(Bi, {
						"model-value": k(p),
						facets: k(w),
						open: P.value === "mobile",
						"onUpdate:modelValue": de,
						"onUpdate:open": t[2] ||= (e) => P.value = e ? "mobile" : null
					}, null, 8, [
						"model-value",
						"facets",
						"open"
					]),
					oe.value.length || se.value ? (r(), I("button", {
						key: 1,
						type: "button",
						class: "ui-link",
						onClick: t[3] ||= (e) => k(d).applyFilters({})
					}, "清除筛选")) : _("", !0),
					T("button", {
						type: "button",
						class: "ui-link",
						onClick: t[4] ||= (e) => re.value?.resetColumns()
					}, "恢复列宽"),
					T("button", {
						id: "btnRefreshTasksV2",
						type: "button",
						class: "ui-button ui-refresh-button",
						disabled: k(D),
						onClick: t[5] ||= (e) => k(d).refresh()
					}, j(k(D) ? "刷新中…" : "刷新"), 9, Za)
				]),
				default: i(() => [
					T("span", Ga, j(k(S).toLocaleString()) + " 个任务", 1),
					T("div", Ka, [T("input", {
						ref_key: "targetInput",
						ref: L,
						type: "search",
						value: R.value,
						placeholder: "搜索目标邮箱 / 账号...",
						"aria-label": "搜索任务目标",
						autocomplete: "off",
						onInput: t[0] ||= (e) => W(e.target.value),
						onKeydown: [t[1] ||= y(te((e) => pe(R.value), ["prevent"]), ["enter"]), y(te(G, ["prevent"]), ["esc"])]
					}, null, 40, qa), R.value ? (r(), I("button", {
						key: 0,
						type: "button",
						class: "tc-target-search__clear",
						"aria-label": "清空目标搜索",
						title: "清空目标搜索",
						onClick: G
					}, "×")) : _("", !0)]),
					le.value.length ? (r(), I("span", Ja, "已选 " + j(le.value.length) + " 项", 1)) : _("", !0),
					le.value.length ? (r(), I("div", Ya, [(r(), I(b, null, s([
						"retry",
						"cancel",
						"terminate",
						"delete"
					], (e) => T("button", {
						key: e,
						type: "button",
						class: x(["ui-button", { "ui-button--danger": e === "delete" || e === "terminate" }]),
						disabled: N.value || !ue.value[e],
						onClick: (t) => ye(e)
					}, j(U[e]) + j(ue.value[e] ? `（${ue.value[e]}）` : ""), 11, Xa)), 64))])) : _("", !0),
					f(We, {
						items: ce.value,
						onRemove: K
					}, null, 8, ["items"])
				]),
				_: 1
			}, 8, ["filtered"]),
			k(O) && k(C).length || V.value.length ? (r(), I("div", {
				key: 0,
				class: x(["ui-list-feedback tc-feedback", { "is-error": k(O) && k(C).length }]),
				role: k(O) && k(C).length ? "alert" : "status"
			}, [k(O) && k(C).length ? (r(), I(b, { key: 0 }, [T("span", null, j(k(O)), 1), T("button", {
				type: "button",
				class: "ui-link",
				onClick: t[6] ||= (e) => k(d).refresh()
			}, "重试")], 64)) : _("", !0), V.value.length ? (r(), I("div", $a, [T("details", null, [t[13] ||= T("summary", null, "查看跳过原因", -1), T("ul", null, [(r(!0), I(b, null, s(V.value, (e) => (r(), I("li", { key: e.id }, "#" + j(e.id) + "：" + j(e.message), 1))), 128))])]), T("button", {
				type: "button",
				class: "ui-link tc-feedback-dismiss",
				"aria-label": "关闭跳过原因",
				onClick: t[7] ||= (e) => V.value = []
			}, "关闭")])) : _("", !0)], 10, Qa)) : _("", !0),
			f(Va, {
				ref_key: "table",
				ref: re,
				filters: k(p),
				facets: k(w),
				"open-filter": P.value,
				"onUpdate:openFilter": t[8] ||= (e) => P.value = e,
				"onUpdate:filters": de,
				items: k(C),
				selected: k(E),
				loading: k(D),
				error: k(O),
				busy: N.value,
				onSelect: k(d).toggle,
				onSelectPage: k(d).togglePage,
				onDetail: me,
				onAction: ve,
				onBatch: t[9] ||= (e, t) => u("batch", e, t),
				onRetry: t[10] ||= (e) => k(d).refresh()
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
				page: k(m),
				"onUpdate:page": t[11] ||= (e) => g(m) ? m.value = e : null,
				size: k(h),
				"onUpdate:size": t[12] ||= (e) => g(h) ? h.value = e : null,
				pages: k(v),
				total: k(S),
				busy: k(D)
			}, null, 8, [
				"page",
				"size",
				"pages",
				"total",
				"busy"
			])
		])], 512), [[ie, k(ne)]]), f(Or, {
			ref_key: "detail",
			ref: M,
			onRefresh: _e
		}, null, 512)], 64));
	}
});
// src/main.ts
function to(e, t = {}) {
	return ne(eo, t).mount(e);
}
export { to as mountTaskCenter };
