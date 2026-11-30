import { A as e, C as t, F as n, G as r, H as i, K as a, L as o, M as s, Q as c, S as l, V as u, X as d, Z as f, _ as p, a as m, c as h, d as g, dt as _, et as v, f as y, ft as b, g as x, h as S, i as C, j as ee, k as w, l as T, lt as E, m as D, n as O, nt as k, o as A, s as te, st as j, t as M, v as N, x as P } from "./_plugin-vue_export-helper-CBsH_ZoE.js";
import { n as F, r as I, t as ne } from "./client-B5R_MNgP.js";
import { a as L, i as R, n as re, r as z } from "./taskIds-BlchWwUp.js";
import { a as B, n as V, t as ie } from "./bulkMutations-3wwPI3-H.js";
import { A as H, C as U, D as ae, E as oe, F as se, I as W, L as ce, M as G, N as K, O as le, P as q, S as ue, T as J, _ as Y, a as de, b as fe, c as pe, d as me, f as he, g as ge, h as _e, i as X, j as ve, k as ye, l as be, m as xe, n as Se, o as Ce, p as we, r as Z, s as Te, t as Ee, u as De, v as Oe, w as ke, x as Ae, y as je } from "./StepEvidence-DXyLTI1s.js";
import { n as Me } from "./time-DOD6oyhP.js";
import { t as Ne } from "./errorLabels-DD_9Zgl1.js";
import { n as Pe, r as Fe, t as Ie } from "./ListFilterSummary-DwGug9cc.js";
import { n as Le, t as Re } from "./ColumnResizer-XOclQup1.js";
import { t as ze } from "./TableState-CxHYH8ID.js";
import { t as Be } from "./ListResult-JHNNs3JY.js";
import { t as Ve } from "./ListPagination-CSFkV2Gz.js";
import { t as He } from "./ListToolbar-B8ViQxj1.js";
// src/api/tasks.ts
var Ue = (e, t = {}) => I(e, t, z);
function We() {
	return {
		task_id: "",
		type: "",
		target: "",
		status: "",
		target_status: "",
		batch: "",
		run_count: "",
		stage: "",
		created_from: "",
		created_to: "",
		result: "",
		team_id: ""
	};
}
function Ge(e) {
	return new URLSearchParams(Object.entries(e).filter(([, e]) => e !== void 0 && e !== "").map(([e, t]) => [e, String(t)])).toString();
}
async function Ke(e, t, n) {
	let r = `turb_operation_intent:${e}:${JSON.stringify({
		path: t,
		body: n || null
	})}`, i = null, a = !1, o = `turb_operation_intent:${e}`;
	try {
		i = sessionStorage.getItem(r);
		let e = JSON.parse(sessionStorage.getItem(o) || "null");
		e?.key && e.signature === JSON.stringify({
			url: t,
			body: n || null
		}) && (i ||= String(e.key), a = !0);
	} catch {}
	i ||= globalThis.crypto?.randomUUID?.() || `operation-${Date.now()}-${Math.random().toString(36).slice(2)}`;
	try {
		sessionStorage.setItem(r, i);
	} catch {}
	let s = () => {
		try {
			sessionStorage.removeItem(r), a && sessionStorage.removeItem(o);
		} catch {}
	};
	try {
		let e = await Ue(t, {
			method: "POST",
			headers: {
				"Idempotency-Key": i,
				...n ? { "Content-Type": "application/json" } : {}
			},
			...n ? { body: qe(t, n) } : {}
		});
		return s(), e;
	} catch (e) {
		throw e instanceof ne && [
			400,
			403,
			404,
			409,
			410,
			422,
			429
		].includes(e.status) && s(), e;
	}
}
function qe(e, t) {
	if (e !== "/api/operations/bulk") return JSON.stringify(t);
	let { task_ids: n, ...r } = t;
	if (!Array.isArray(n)) return JSON.stringify(t);
	let i = JSON.stringify(r).slice(0, -1);
	return `${i}${i.length > 1 ? "," : ""}"task_ids":[${n.map((e) => String(L(e))).join(",")}]}`;
}
async function Je(e, t = {}) {
	let n = await B((t, n) => n?.method === "POST" ? V(t, {
		...n,
		body: qe(t, {
			action: "terminate",
			task_ids: e
		})
	}) : V(t, n), "/api/operations/bulk", {
		action: "terminate",
		task_ids: e
	}, t);
	if (!Array.isArray(n.items)) return n;
	let r = n.items.filter((e) => e.status === "updated").map((e) => ({
		task_id: L(e.key),
		state: String(e.data?.state || "stopped"),
		message: String(e.data?.message || "")
	})), i = n.items.filter((e) => e.status !== "updated").map((e) => ({
		task_id: L(e.key),
		error: e.reason || "操作未接受"
	}));
	return {
		...n,
		ok: !0,
		accepted: r,
		accepted_count: r.length,
		skipped: i,
		skipped_count: i.length
	};
}
var Ye = {
	list: (e, t) => Ue(`/api/operations?${Ge(e)}`, { signal: t }),
	detail: (e, t) => Ue(`/api/operations/${L(e)}?include_events=0`, { signal: t }),
	progress: (e, t, n) => Ue(`/api/operations/${L(e)}/runs/${L(t)}/progress`, { signal: n }),
	events: (e, t, n = {}, r) => Ue(`/api/operations/${L(e)}/runs/${L(t)}/events?${Ge({
		limit: 500,
		...n
	})}`, { signal: r }),
	logs: (e, t, n = {}, r) => Ue(`/api/operations/${L(e)}/runs/${L(t)}/logs?${Ge({
		limit: 500,
		...n
	})}`, { signal: r }),
	action: (e, t) => t === "retry" ? Ke(`retry:${L(e)}`, `/api/operations/${L(e)}/retry`) : Ue(`/api/operations/${L(e)}/${t}`, { method: "POST" }),
	bulk: (e, t, n) => e === "terminate" ? Je(t, n) : e === "retry" ? Ke("bulk:retry", "/api/operations/bulk", {
		action: e,
		task_ids: t
	}) : Ue("/api/operations/bulk", {
		method: "POST",
		headers: { "Content-Type": "application/json" },
		body: qe("/api/operations/bulk", {
			action: e,
			task_ids: t
		})
	})
}, Xe = (e) => e instanceof Error ? e.message : "读取失败，请重试";
function Ze(e = Ye, t = () => {}) {
	let n = v(!1), r = v(!0), i = v(null), a = v(null), o = k(null), s = k(null), c = k([]), l = k([]), u = v("events"), d = v(null), p = v(""), m = v(""), h = v(""), g = v(""), _ = v(!1), y = v(!1), b = v(!1), x = v(null), S = v(null), C = v("tail"), ee = v("tail"), w = v(!1), T = v(!1), E = v(!1), O = v(!1), A = v(!0), te = D(() => o.value?.runs || []), j = D(() => te.value.find((e) => R(e.id, a.value))), M = 0, N = 0, P = 0, F = 0, I = !1, ne = !1, z = !1, B = !1, V = null, ie = null, H = null, U = null, ae = null, oe, se = new AbortController(), W = !1;
	function ce() {
		oe !== void 0 && clearTimeout(oe), oe = void 0;
	}
	function G() {
		M += 1, se.abort(), se = new AbortController(), ae = null, I = ne = !1, z = B = !1, V = ie = null, _.value = y.value = b.value = !1, ce();
	}
	let K = (e) => e === M && n.value, le = () => n.value && r.value && !!i.value;
	function q() {
		ce(), le() && (!o.value || ve(o.value)) && (oe = setTimeout(() => void pe(!0), 2e3));
	}
	function ue() {
		N += 1, P += 1, I = ne = !1, z = B = !1, V = ie = null, H = U = null, y.value = b.value = !1, s.value = null, m.value = h.value = g.value = "", c.value = [], l.value = [], x.value = S.value = null, w.value = T.value = E.value = O.value = !1, C.value = ee.value = "tail", A.value = !0;
	}
	function J(t = "incremental", n = !1) {
		if (!le() || !a.value || !i.value) return;
		if (t === "incremental" && I) return z ? (n || (y.value = !0), V || Promise.resolve()) : void 0;
		if (t === "incremental" && C.value === "start" && T.value || t === "next" && !T.value) return;
		let r = M, o = ++N, s = t === "tail" || t === "start" || x.value === null, l = {
			limit: 500,
			...t === "start" ? { after_id: 0 } : t !== "tail" && x.value !== null ? { after_id: x.value } : {}
		};
		return I = !0, z = n, n || (y.value = !0), V = (async () => {
			try {
				let n = await e.events(i.value, a.value, l, se.signal);
				if (!K(r) || o !== N) return;
				c.value = s ? n.items : we(c.value, n.items), x.value = n.next_after_id, H = a.value, (t === "tail" || t === "start") && (C.value = t), s && C.value === "tail" ? (w.value = n.has_more, T.value = !1) : (T.value = n.has_more, C.value === "start" && (w.value = !1)), h.value = "";
			} catch (e) {
				K(r) && o === N && (h.value = Xe(e));
			} finally {
				K(r) && o === N && (I = !1, z = !1, V = null, y.value = !1);
			}
		})(), V;
	}
	function Y(t = "incremental", n = !1) {
		if (!le() || !a.value || !i.value) return;
		if (t === "incremental" && ne) return B ? (n || (b.value = !0), ie || Promise.resolve()) : void 0;
		if (t === "incremental" && ee.value === "start" && O.value || t === "next" && !O.value) return;
		let r = M, o = ++P, s = t === "tail" || t === "start" || S.value === null, c = {
			limit: 500,
			...t === "start" ? { cursor: 0 } : t !== "tail" && S.value !== null ? { cursor: S.value } : {}
		};
		return ne = !0, B = n, n || (b.value = !0), ie = (async () => {
			try {
				let n = await e.logs(i.value, a.value, c, se.signal);
				if (!K(r) || o !== P) return;
				l.value = s ? n.items : [...l.value, ...n.items], S.value = n.next_cursor, U = a.value, (t === "tail" || t === "start") && (ee.value = t), O.value = n.has_more, E.value = ee.value === "tail" && n.available, A.value = n.available, g.value = "";
			} catch (e) {
				K(r) && o === P && (g.value = Xe(e));
			} finally {
				K(r) && o === P && (ne = !1, B = !1, ie = null, b.value = !1);
			}
		})(), ie;
	}
	async function de(t) {
		if (i.value && a.value) try {
			let n = await e.progress(i.value, a.value, se.signal);
			if (!K(t)) return;
			s.value = n.progress, m.value = "";
		} catch (e) {
			K(t) && (m.value = Xe(e));
		}
	}
	function fe() {
		return pe(!1);
	}
	function pe(e) {
		if (!le() || !i.value) return Promise.resolve();
		if (e && o.value || (_.value = !0), ae) return ae;
		let t = M, n = ++F;
		return ae = me(t, n, e).finally(() => {
			K(t) && n === F && (ae = null, _.value = !1, q());
		}), ae;
	}
	async function me(n, r, s) {
		if (i.value) {
			ce();
			try {
				let c = await e.detail(i.value, se.signal);
				if (!K(n) || r !== F) return;
				o.value = c.task;
				let l = c.task.runs || [];
				if (a.value && !l.some((e) => R(e.id, a.value))) {
					ue(), p.value = `所选运行 #${a.value} 不存在或已不可用，请选择其他运行。`;
					return;
				}
				let d = a.value || c.task.last_run_id || l.at(-1)?.id || null, f = l.some((e) => R(e.id, d)) ? d : l.at(-1)?.id || null;
				if (f !== a.value && (ue(), a.value = f), p.value = "", a.value) {
					let e = s && R(H, a.value), t = s && R(U, a.value);
					await Promise.allSettled([
						de(n),
						J("incremental", e),
						...u.value === "logs" ? [Y("incremental", t)] : []
					]);
				}
				if (!K(n)) return;
				!ve(c.task) && !W && (W = !0, t());
			} catch (e) {
				K(n) && (p.value = Xe(e));
			}
		}
	}
	function he(e, t, r) {
		return G(), n.value = !0, i.value = L(e), a.value = re(t), o.value = null, p.value = "", u.value = "events", d.value = r || null, W = !1, ue(), fe();
	}
	function ge() {
		n.value = !1, G();
	}
	function _e(e) {
		if (e = L(e), !R(e, a.value)) return G(), a.value = e, d.value = null, ue(), fe();
	}
	function X(e) {
		if (u.value = e, e === "logs") return Y();
	}
	function ye(e) {
		r.value !== e && (r.value = e, e ? n.value && pe(!0) : G());
	}
	return f(ge), {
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
		open: he,
		close: ge,
		selectRun: _e,
		selectTab: X,
		setVisible: ye,
		refresh: fe,
		loadEvents: J,
		loadLogs: Y
	};
}
// src/features/tasks/detail/TaskFailure.vue?vue&type=script&setup=true&lang.ts
var Qe = {
	key: 0,
	class: "tc-progress-failure tc-task-failure"
}, $e = { key: 0 }, et = { key: 1 }, tt = {
	key: 2,
	class: "tc-failure-secondary"
}, nt = { key: 3 }, rt = { key: 0 }, it = { key: 1 }, at = { key: 2 }, ot = /* @__PURE__ */ t({
	__name: "TaskFailure",
	props: {
		failure: {},
		execution: {},
		status: {}
	},
	setup(e) {
		let t = e, r = D(() => !!(t.execution?.error_message || t.execution?.error_info)), i = D(() => (t.failure?.country_failures || []).filter((e) => U(e.country).trim())), a = D(() => {
			let e = t.failure;
			return e ? i.value.length && !e.error_info?.auto_refresh_at_failed ? `${i.value.length} 个国家查询失败，展开查看具体原因` : De(e) : "";
		}), s = [
			"unknown",
			"complete",
			"result",
			"event",
			"queued"
		], c = D(() => {
			let e = t.failure;
			if (!e) return "";
			let n = e.stage?.replace(/_result$/, ""), r = e.error_info?.stage?.replace(/_result$/, ""), i = e.error_info?.auto_refresh_at_failed === !0, a = r === "preflight" && !!e.step_id && e.step_id !== "preflight";
			if (!i && !a && r && !s.includes(r) && r !== n) return G("stage", r);
			let o = e.label ? G("stage", e.label) || e.label : e.step_id ? G("stage", e.step_id) : "阶段记录缺失", c = i ? n && !s.includes(n) && n !== "refresh_token" ? n : r : n, l = c && !s.includes(c) && !(i && [
				"refresh_token",
				"plan_check",
				"plan_request",
				"extract_link",
				"extraction"
			].includes(c)) ? G("stage", c) : "";
			return l && l !== o ? `${o} · ${l}` : o;
		}), l = D(() => r.value ? le(t.execution?.error_info, t.execution?.error_message) : ""), u = D(() => {
			if (!t.failure || !r.value) return !1;
			let e = (e) => U(e).replace(/\s+/g, " ").trim(), n = t.failure, i = n.error_info, a = t.execution?.error_info, o = e(n.message), s = e(t.execution?.error_message);
			if (o && s && o !== s) return !1;
			if (i?.cause_summary && a?.cause_summary) return e(i.cause_summary) === e(a.cause_summary);
			if (o && s) return o === s;
			let c = e(i?.cause_summary || i?.summary || n.message);
			return !!c && c === e(a?.cause_summary || a?.summary || t.execution?.error_message);
		}), d = D(() => ({
			...t.failure ? { failure: t.failure } : {},
			...r.value ? { execution: {
				error_message: t.execution?.error_message,
				error_info: t.execution?.error_info
			} } : {}
		}));
		return (t, s) => e.failure || r.value ? (n(), N("details", Qe, [
			S("summary", null, [
				e.failure ? (n(), N("strong", $e, b(j(be)(e.failure) ? "历史失败位置" : "失败位置") + "：" + b(c.value), 1)) : (n(), N("strong", et, "执行失败")),
				S("span", null, b(a.value || l.value), 1),
				e.failure && r.value && !u.value ? (n(), N("span", tt, "执行错误：" + b(l.value), 1)) : p("", !0),
				e.execution?.error_info?.display_code ? (n(), N("small", nt, b(e.execution.error_info.display_code), 1)) : p("", !0)
			]),
			i.value.length ? (n(), N("ul", rt, [(n(!0), N(g, null, o(i.value, (e, t) => (n(), N("li", { key: t }, b(e.country) + "：" + b(e.summary || "诊断记录不完整"), 1))), 128))])) : p("", !0),
			e.failure?.event_id ? (n(), N("p", it, "关联事件 " + b(e.failure.event_id), 1)) : p("", !0),
			e.failure?.reconcile_required || ["request_unknown", "attention_required"].includes(j(U)(e.status)) ? (n(), N("p", at, "原请求证据已保留")) : p("", !0),
			S("pre", null, b(JSON.stringify(d.value, null, 2)), 1)
		])) : p("", !0);
	}
}), st = {
	class: "tc-team-child-tasks",
	"aria-label": "Team 子任务执行列表"
}, ct = { class: "tc-team-child-tasks__heading" }, lt = {
	key: 0,
	class: "tc-detail-muted"
}, ut = {
	key: 1,
	class: "tc-detail-muted"
}, dt = {
	key: 2,
	class: "tc-detail-muted"
}, ft = {
	key: 3,
	class: "tc-team-child-task-list"
}, pt = { class: "tc-team-child-task__main" }, mt = { class: "tc-team-child-task__id" }, ht = { class: "tc-team-child-task__facts" }, gt = { key: 0 }, _t = [
	"disabled",
	"title",
	"aria-label",
	"onClick"
], vt = {
	key: 0,
	class: "tc-team-child-task__unavailable"
}, yt = /* @__PURE__ */ t({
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
				e.task_id != null && e.task_id !== "" && (t = L(e.task_id));
			} catch {}
			let n = null;
			try {
				n = re(e.run_id);
			} catch {}
			return {
				...e,
				task_id: t,
				run_id: n
			};
		})), s = D(() => U(r.parentStatus).toLowerCase()), c = D(() => [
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
			].includes(U(e.status).toLowerCase())), t = U(e?.current_stage).toLowerCase();
			return e?.task_type === "team_invite" || t === "invite" ? "等待发送邀请" : e?.task_type === "team_accept" || [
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
		].includes(U(e.status).toLowerCase())) ? l.value : s.value === "running" || s.value === "queued" || s.value === "pending" ? "执行中" : ge(s.value)), d = D(() => ge(s.value));
		function f(e) {
			return e === "team_invite" ? "发送邀请" : e === "team_accept" ? "成员认证、接受邀请与保存" : G("task_type", e);
		}
		function m(e) {
			let t = U(e.current_stage_label).trim();
			if (t) return t;
			let n = U(e.current_stage).trim();
			return n ? G("stage", n) : "—";
		}
		function h(e) {
			if (e.duration_ms != null && Number.isFinite(Number(e.duration_ms))) return H(e.duration_ms);
			let t = Date.parse(U(e.started_at)), n = Date.parse(U(e.completed_at));
			return Number.isFinite(t) && Number.isFinite(n) && n >= t ? H(n - t) : "—";
		}
		function _(e) {
			let t = xe(e.error_info), n = Object.keys(t).length ? Ne(t) : "", r = U(e.error_message).trim();
			return n && n !== "原因未分类" ? [n, r].filter(Boolean).join(" · ") : r;
		}
		function v(e) {
			return e.available !== !1 && e.task_id != null && e.run_id != null;
		}
		function y(e) {
			return v(e) ? ge(e.status) : "记录不可用";
		}
		function x(e) {
			e.available !== !1 && e.task_id != null && e.run_id != null && i("child", e.task_id, e.run_id);
		}
		return (e, t) => (n(), N("div", st, [S("div", ct, [S("strong", null, b(u.value), 1), S("small", null, "整体状态：" + b(d.value), 1)]), !a.value.length && !c.value ? (n(), N("p", lt, "等待子任务创建")) : !a.value.length && s.value === "success" ? (n(), N("p", ut, "本次无独立子任务")) : a.value.length ? (n(), N("ul", ft, [(n(!0), N(g, null, o(a.value, (e, r) => (n(), N("li", {
			key: `${String(e.task_type || "child")}:${String(e.task_id ?? "missing-task")}:${String(e.run_id ?? "missing-run")}:${r}`,
			class: E(["tc-team-child-task", `tc-team-child-task--${v(e) ? j(W)(e.status) : "neutral"}`])
		}, [
			S("div", pt, [S("strong", null, b(f(e.task_type)), 1), S("span", mt, [P(b(e.task_id == null ? "任务编号缺失" : `任务 #${e.task_id}`), 1), e.run_id == null ? (n(), N(g, { key: 1 }, [P(" · 运行编号缺失")], 64)) : (n(), N(g, { key: 0 }, [P(" · 运行 #" + b(e.run_id), 1)], 64))])]),
			S("span", { class: E(["tc-team-child-task__status", `tc-team-child-task__status--${v(e) ? j(W)(e.status) : "neutral"}`]) }, b(y(e)), 3),
			S("dl", ht, [
				S("div", null, [t[0] ||= S("dt", null, "当前阶段", -1), S("dd", null, b(m(e)), 1)]),
				S("div", null, [t[1] ||= S("dt", null, "耗时", -1), S("dd", null, b(h(e)), 1)]),
				_(e) ? (n(), N("div", gt, [t[2] ||= S("dt", null, "失败原因", -1), S("dd", null, b(_(e)), 1)])) : p("", !0)
			]),
			S("button", {
				type: "button",
				disabled: !v(e),
				title: v(e) ? "查看详情" : "子任务记录不可用",
				"aria-label": v(e) ? `查看${f(e.task_type)}详情` : "子任务记录不可用",
				onClick: (t) => x(e)
			}, "查看详情", 8, _t),
			v(e) ? p("", !0) : (n(), N("small", vt, "子任务记录不可用"))
		], 2))), 128))])) : (n(), N("p", dt, "本次未创建独立子任务"))]));
	}
}), bt = {
	key: 0,
	class: "tc-progress",
	"aria-label": "执行进度"
}, xt = { class: "tc-progress-heading" }, St = ["data-step-count"], Ct = [
	"aria-pressed",
	"title",
	"onClick"
], wt = { class: "tc-step-meta" }, Tt = { key: 0 }, Et = {
	key: 0,
	class: "tc-step-deps"
}, Dt = ["aria-label", "onClick"], Ot = {
	key: 1,
	class: "tc-detail-muted"
}, kt = {
	key: 2,
	class: "tc-flow-relations"
}, At = { class: "tc-flow-relations__count" }, jt = { class: "tc-flow-relations__panel" }, Mt = { class: "tc-flow-relations__hint" }, Nt = { class: "tc-flow-relations__grid" }, Pt = { class: "tc-flow-relation__head" }, Ft = { class: "tc-flow-relation__status" }, It = {
	key: 2,
	class: "tc-child-tasks"
}, Lt = ["onClick"], Rt = { id: "tc-step-title" }, zt = { class: "tc-step-dialog-body" }, Bt = /* @__PURE__ */ t({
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
		let a = t, s = r, c = D(() => a.taskType === "team_join"), u = D(() => a.progress?.main_steps || []), d = D(() => Ce(a.progress?.main_steps)), f = D(() => {
			let e = d.value.length;
			return e <= 1 ? 1 : e === 2 ? 2 : e === 3 ? 3 : e === 4 ? 4 : e === 5 ? 5 : e === 6 ? 3 : e <= 8 ? 4 : 5;
		}), m = v(null), h = D(() => u.value.find((e) => je(e) === m.value)), y = v(), C = null, w = D(() => Y(a.progress?.outcome?.child_tasks).flatMap((e) => {
			try {
				return [{
					...e,
					task_id: L(e.task_id),
					run_id: re(e.run_id),
					task_type: e.task_type,
					status: e.status
				}];
			} catch {
				return [];
			}
		})), O = D(() => a.progress?.outcome?.child_tasks || []), k = D(() => {
			let e = xe(a.progress?.debug_pause);
			if (e.state === "paused") return `调试暂停 · 等待结束调试${e.paused_at ? ` · ${Me(U(e.paused_at))}` : ""}`;
			let t = a.progress?.current;
			if (!t) return "执行阶段";
			let n = t, r = U(n.label || n.step_id), i = U(n.state).toLowerCase();
			if (i === "success" || i === "skipped") {
				let e = U(n.next_label);
				return e ? `当前：已完成${r} · 正在进入${e}` : `当前：已完成${r} · 正在进入下一阶段`;
			}
			let o = U(n.child_label);
			return `当前：${r || "执行中"}${o ? ` · ${o}` : ""}`;
		}), A = D(() => a.progress?.source === "legacy_derived" ? "历史记录还原" : a.progress?.source === "insufficient_evidence" ? "无细分阶段记录" : "按实际执行顺序与依赖排列");
		function te(e) {
			return [
				fe(e),
				de(e),
				...X(e),
				e.reason || e.message,
				"点击筛选事件和日志"
			].filter(Boolean).join(" · ");
		}
		function M(e) {
			return je(e) === a.filter || !!(a.filter && e.raw_stages?.includes(a.filter));
		}
		async function F(t) {
			C = document.activeElement instanceof HTMLElement ? document.activeElement : null, m.value = je(t), await e(), y.value?.open || y.value?.showModal();
		}
		function I() {
			y.value?.close(), m.value = null, C?.isConnected && C.focus({ preventScroll: !0 }), C = null;
		}
		function ne(e) {
			let t = y.value?.querySelector(".tc-step-dialog-body");
			!t || e.ctrlKey || e.shiftKey || !e.deltaY || t.contains(e.target) || t.scrollHeight <= t.clientHeight || (e.preventDefault(), t.scrollTop += e.deltaY * (e.deltaMode === 1 ? 16 : e.deltaMode === 2 ? t.clientHeight : 1));
		}
		return i(() => [a.context, a.active], I), ee(() => y.value?.close()), (e, r) => t.progress ? (n(), N("section", bt, [
			c.value ? (n(), x(yt, {
				key: 0,
				children: O.value,
				"parent-status": t.progress.outcome.status,
				onChild: r[0] ||= (e, t) => s("child", e, t)
			}, null, 8, ["children", "parent-status"])) : (n(), N(g, { key: 1 }, [
				S("div", xt, [S("strong", null, b(k.value), 1), S("small", null, b(A.value), 1)]),
				d.value.length ? (n(), N("ul", {
					key: 0,
					class: "tc-progress-track",
					"data-step-count": d.value.length,
					style: _({ "--tc-step-cols": String(f.value) }),
					"aria-label": "执行阶段，排列不代表固定顺序"
				}, [(n(!0), N(g, null, o(d.value, (e) => (n(), N("li", {
					key: j(je)(e),
					class: E([
						"tc-step",
						`tc-step--${j(Ae)(e)}`,
						{ "tc-step--selected": M(e) }
					])
				}, [S("button", {
					type: "button",
					class: "tc-step-select",
					"aria-pressed": M(e),
					title: te(e),
					onClick: (t) => s("filter", M(e) ? null : j(je)(e))
				}, [
					r[3] ||= S("span", {
						class: "tc-step-dot",
						"aria-hidden": "true"
					}, null, -1),
					S("strong", null, b(j(fe)(e)), 1),
					S("span", wt, [
						P(b(j(de)(e)), 1),
						j(Oe)(e) == null ? p("", !0) : (n(), N("small", Tt, " · " + b(j(H)(j(Oe)(e))), 1)),
						(n(!0), N(g, null, o(j(X)(e), (e) => (n(), N("small", { key: e }, " · " + b(e), 1))), 128))
					]),
					j(Z)(e, u.value).length ? (n(), N("span", Et, [(n(!0), N(g, null, o(j(Z)(e, u.value), (e) => (n(), N("em", {
						key: e,
						class: "tc-step-dep-chip"
					}, b(e), 1))), 128))])) : p("", !0)
				], 8, Ct), S("button", {
					type: "button",
					class: "tc-step-inspect",
					"aria-label": `查看${j(fe)(e)}的时间、阶段事件与子步骤`,
					title: "查看阶段关系与证据",
					"aria-haspopup": "dialog",
					onClick: (t) => F(e)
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
				})], -1)]], 8, Dt)], 2))), 128))], 12, St)) : (n(), N("p", Ot, "此运行没有完整步骤快照，可继续查看事件、日志和诊断资源。")),
				u.value.length ? (n(), N("details", kt, [S("summary", null, [r[5] ||= S("span", { class: "tc-flow-relations__title" }, "依赖与完整阶段记录", -1), S("span", At, b(u.value.length) + " 个阶段", 1)]), S("div", jt, [S("p", Mt, b(t.progress.structure?.parallelism === "explicit" ? "并行分组来自执行记录；依赖关系单独显示。" : "已记录的阶段按首次出现时间排列；未记录的并行关系不作推断。"), 1), S("div", Nt, [(n(!0), N(g, null, o(u.value, (e) => (n(), N("div", {
					key: j(je)(e),
					class: "tc-flow-relation"
				}, [S("div", Pt, [S("strong", null, b(j(fe)(e)), 1), S("span", Ft, b(j(de)(e)), 1)]), l(Se, {
					step: e,
					siblings: u.value
				}, null, 8, ["step", "siblings"])]))), 128))])])])) : p("", !0)
			], 64)),
			l(ot, {
				failure: t.progress.failure,
				execution: t.execution,
				status: t.progress.outcome.status
			}, null, 8, [
				"failure",
				"execution",
				"status"
			]),
			!c.value && w.value.length ? (n(), N("div", It, [r[6] ||= S("strong", null, "独立子任务", -1), (n(!0), N(g, null, o(w.value, (e) => (n(), N("button", {
				key: e.task_id,
				type: "button",
				onClick: (t) => s("child", e.task_id, e.run_id)
			}, b(j(G)("task_type", j(U)(e.task_type))) + " #" + b(e.task_id) + " · " + b(j(ge)(e.status)), 9, Lt))), 128))])) : p("", !0),
			S("dialog", {
				ref_key: "inspector",
				ref: y,
				class: "tc-step-dialog",
				"aria-labelledby": "tc-step-title",
				onCancel: T(I, ["prevent"]),
				onClose: r[1] ||= (e) => m.value = null,
				onWheel: T(ne, ["stop"]),
				onClick: r[2] ||= (e) => {
					e.target === y.value && I();
				}
			}, [S("header", null, [S("h3", Rt, b(h.value ? j(fe)(h.value) : "步骤详情"), 1), S("button", {
				type: "button",
				autofocus: "",
				onClick: I
			}, "关闭")]), S("div", zt, [h.value ? (n(), x(Ee, {
				key: 0,
				step: h.value,
				siblings: u.value
			}, null, 8, ["step", "siblings"])) : p("", !0)])], 544)
		])) : p("", !0);
	}
}), Vt = { class: "tc-detail-header" }, Ht = { id: "tc-detail-title" }, Ut = { key: 0 }, Wt = ["title"], Gt = {
	key: 1,
	class: "tc-detail-run"
}, Kt = ["value", "disabled"], qt = ["value"], Jt = {
	key: 1,
	value: ""
}, Yt = ["value"], Xt = { class: "tc-detail-header-actions" }, Zt = ["disabled"], Qt = {
	key: 0,
	class: "tc-detail-error",
	role: "alert"
}, $t = { key: 0 }, en = ["disabled"], tn = {
	key: 1,
	class: "tc-detail-empty",
	role: "status"
}, nn = {
	key: 0,
	class: "tc-detail-notice"
}, rn = {
	key: 1,
	class: "tc-detail-notice"
}, an = {
	key: 3,
	class: "tc-detail-error",
	role: "status"
}, on = { class: "tc-detail-view-toolbar" }, sn = [
	"id",
	"data-detail-tab",
	"aria-selected",
	"aria-controls",
	"tabindex",
	"onClick"
], cn = {
	key: 0,
	class: "tc-detail-read-toolbar"
}, ln = ["aria-pressed", "disabled"], un = ["aria-pressed", "disabled"], dn = {
	id: "tc-detail-panel-events",
	role: "tabpanel",
	"aria-labelledby": "tc-detail-tab-events",
	tabindex: "0"
}, fn = {
	key: 0,
	class: "tc-detail-error",
	role: "alert"
}, pn = ["disabled"], mn = {
	key: 1,
	class: "tc-detail-notice"
}, hn = {
	key: 2,
	class: "tc-detail-empty",
	role: "status"
}, gn = { class: "tc-event-meta" }, _n = ["data-level"], vn = { class: "tc-event-stage" }, yn = {
	key: 0,
	class: "tc-event-step"
}, bn = ["data-state"], xn = { class: "tc-event-id" }, Sn = {
	key: 0,
	class: "tc-technical"
}, Cn = ["disabled"], wn = {
	id: "tc-detail-panel-logs",
	role: "tabpanel",
	"aria-labelledby": "tc-detail-tab-logs",
	tabindex: "0"
}, Tn = {
	key: 0,
	class: "tc-detail-error",
	role: "alert"
}, En = ["disabled"], Dn = {
	key: 1,
	class: "tc-detail-notice"
}, On = {
	key: 2,
	class: "tc-detail-empty",
	role: "status"
}, kn = ["data-level"], An = { class: "tc-event-meta" }, jn = ["data-level"], Mn = { class: "tc-log-stage" }, Nn = {
	key: 0,
	class: "tc-technical"
}, Pn = ["disabled"], Fn = {
	id: "tc-detail-panel-artifacts",
	role: "tabpanel",
	"aria-labelledby": "tc-detail-tab-artifacts",
	tabindex: "0"
}, In = {
	key: 0,
	class: "tc-artifact"
}, Ln = { key: 0 }, Rn = { class: "tc-artifact-links" }, zn = ["href"], Bn = ["href"], Vn = ["href"], Hn = {
	key: 1,
	class: "tc-detail-empty"
}, Un = {
	key: 2,
	class: "tc-technical"
}, Wn = { class: "tc-detail-footer" }, Gn = {
	key: 1,
	role: "status"
}, Kn = /* @__PURE__ */ t({
	__name: "TaskDetail",
	emits: ["close", "refresh"],
	setup(t, { expose: r, emit: c }) {
		let u = c, d = Ze(void 0, () => u("refresh")), { opened: f, taskId: m, runId: h, task: _, runs: C, selectedRun: w, progress: O, events: k, logs: A, tab: M, stepFilter: F, error: I, progressError: ne, eventsError: L, logsError: re, loading: z, eventsLoading: B, logsLoading: V, eventsMode: ie, logsMode: ae, eventsEarlier: oe, eventsMore: se, logsEarlier: ce, logsMore: K, logsAvailable: le } = d, q = v(), J = v(), Y = v(0), de = Intl.DateTimeFormat().resolvedOptions().timeZone, X = [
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
		], ve = D(() => O.value?.main_steps || []), ye = D(() => ve.value.find((e) => je(e) === F.value || !!(F.value && e.raw_stages?.includes(F.value)))), be = D(() => _e(k.value.filter((e) => me(e, F.value, ve.value)))), Se = D(() => A.value.filter((e) => me(e, F.value, ve.value, !0))), Ce = D(() => be.value.map((e) => {
			let t = pe(e), n = he(e.detail);
			return {
				event: e,
				state: t,
				timestamp: Me(e.created_at),
				stageLabel: e.stage_label || G("stage", e.stage),
				association: Fe(e),
				stateLabel: t ? ge(t) : "记录",
				detailJson: n ? JSON.stringify(n, null, 2) : null
			};
		})), we = D(() => Se.value.map((e) => {
			let t = he(e.fields);
			return {
				item: e,
				timestamp: e.ts ? Me(e.ts) : "时间缺失",
				detailJson: t ? JSON.stringify(t, null, 2) : null
			};
		})), Z = D(() => h.value ? w.value : _.value), Ee = D(() => _.value?.email_snapshot || _.value?.email || (_.value?.account_id ? `账号 #${_.value.account_id}` : _.value?.target_id || "执行记录与诊断")), De = D(() => (_.value?.resources || []).filter((e) => !h.value || R(e.run_id, h.value))), Oe = D(() => w.value?.debug_artifacts), Ae = D(() => xe(w.value?.debug_pause || O.value?.debug_pause)), Ne = null, Pe = !1;
		function Fe(e) {
			let t = xe(e.detail), n = U(e.main_step_id || t.main_step_id), r = U(e.raw_stage || t.raw_stage || e.stage), i = ve.value.filter((e) => n ? je(e) === n : e.raw_stages?.includes(r));
			if (i.length !== 1) {
				let t = U(e.event_id || e.id);
				if (t) {
					let e = ve.value.filter((e) => ue(e.event_ids).includes(t));
					e.length === 1 && (i = e);
				}
			}
			if (i.length !== 1 && (r === "nested_live_check" || (r === "remote_request" || r === "reconcile") && U(t.action) === "token_refresh")) {
				let e = ve.value.find((e) => je(e) === "refresh_token") || ve.value.find((e) => je(e) === "access_token") || ve.value.find((e) => je(e) === "authenticate");
				if (e) return fe(e);
			}
			return i.length !== 1 && (r === "queued" || U(e.event_type).startsWith("run.")) ? "运行状态" : i.length === 1 ? fe(i[0]) : "未关联步骤";
		}
		function Ie() {
			f.value && (d.close(), Ne?.isConnected && Ne.focus({ preventScroll: !0 }), Ne = null, u("close"));
		}
		function Le() {
			q.value?.close(), Ie();
		}
		async function Re(t, n, r) {
			f.value || (Ne = document.activeElement instanceof HTMLElement ? document.activeElement : null), Y.value = 0, d.setVisible(!document.hidden);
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
			Y.value = 0, d.selectRun(e.target.value);
		}
		async function He(t) {
			Y.value = 0, await d.selectTab(t), await e(), J.value && (J.value.scrollTop = 0);
		}
		function Ue(e) {
			if (![
				"ArrowLeft",
				"ArrowRight",
				"Home",
				"End"
			].includes(e.key)) return;
			let t = X.findIndex((e) => e.id === M.value), n = e.key === "Home" ? 0 : e.key === "End" ? X.length - 1 : (t + (e.key === "ArrowRight" ? 1 : -1) + X.length) % X.length;
			e.preventDefault(), He(X[n].id), e.currentTarget.querySelector(`[data-detail-tab="${X[n].id}"]`)?.focus();
		}
		async function We(t) {
			Pe = !0, M.value === "events" ? await d.loadEvents(t) : await d.loadLogs(t), await e(), J.value && t !== "next" && (J.value.scrollTop = t === "tail" ? J.value.scrollHeight : 0), Y.value = 0, Pe = !1;
		}
		function Ge() {
			J.value && (J.value.scrollTop = J.value.scrollHeight), Y.value = 0;
		}
		function Ke(e) {
			let t = J.value;
			q.value && q.value.scrollHeight > q.value.clientHeight + 1 || e.defaultPrevented || e.target instanceof Element && e.target.closest(".tc-step-dialog") || !t || e.ctrlKey || e.shiftKey || t.contains(e.target) || !e.deltaY || t.scrollHeight <= t.clientHeight || (e.preventDefault(), t.scrollTop += e.deltaY * (e.deltaMode === 1 ? 16 : e.deltaMode === 2 ? t.clientHeight : 1));
		}
		return i([k, A], async ([t, n], [r, i]) => {
			if (Pe) return;
			let a = J.value, o = !a || a.scrollTop + a.clientHeight >= a.scrollHeight - 40, s = M.value === "events" ? t.length - r.length : M.value === "logs" ? n.length - i.length : 0;
			s <= 0 || (await e(), o ? Ge() : Y.value += s);
		}), i(F, () => {
			Y.value = 0, J.value && (J.value.scrollTop = 0);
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
			onWheel: Ke
		}, [
			S("header", Vt, [
				S("h2", Ht, [P("任务 #" + b(j(m)) + " ", 1), j(_) ? (n(), N("span", Ut, b(j(G)("task_type", j(_).task_type)), 1)) : p("", !0)]),
				S("span", {
					class: "tc-detail-target",
					title: String(Ee.value),
					tabindex: "0"
				}, b(Ee.value), 9, Wt),
				Z.value ? (n(), N("div", {
					key: 0,
					class: E(["tc-detail-status", `tc-detail-status--${j(W)(Z.value.status)}`])
				}, [S("strong", null, b(j(G)("status", Z.value.status)), 1), S("span", null, "耗时 " + b(j(H)(Z.value.duration_ms)), 1)], 2)) : p("", !0),
				j(_) ? (n(), N("label", Gt, [t[10] ||= S("span", null, "运行", -1), S("select", {
					value: j(h) || "",
					"aria-label": "选择执行实例",
					disabled: j(C).length < 2 && (!j(h) || !!j(w)),
					onChange: Ve
				}, [j(h) && !j(w) ? (n(), N("option", {
					key: 0,
					value: j(h),
					disabled: ""
				}, "运行 #" + b(j(h)) + " 不可用", 9, qt)) : j(C).length ? p("", !0) : (n(), N("option", Jt, "暂无运行")), (n(!0), N(g, null, o(j(C), (e) => (n(), N("option", {
					key: e.id,
					value: e.id
				}, "第 " + b(e.run_no || "—") + " 次 · " + b(j(G)("status", e.status)), 9, Yt))), 128))], 40, Kt)])) : p("", !0),
				S("div", Xt, [S("button", {
					type: "button",
					class: "ui-refresh-button",
					disabled: j(z),
					onClick: t[0] ||= (...e) => j(d).refresh && j(d).refresh(...e)
				}, b(j(z) ? "刷新中…" : "刷新"), 9, Zt), S("button", {
					type: "button",
					autofocus: "",
					"aria-label": "关闭任务详情",
					onClick: Le
				}, "关闭")])
			]),
			j(I) ? (n(), N("div", Qt, [
				P("读取任务失败：" + b(j(I)), 1),
				j(_) ? (n(), N("span", $t, "。保留上次已读取的记录。")) : p("", !0),
				S("button", {
					type: "button",
					disabled: j(z),
					onClick: t[1] ||= (...e) => j(d).refresh && j(d).refresh(...e)
				}, "重试", 8, en)
			])) : p("", !0),
			j(z) && !j(_) ? (n(), N("div", tn, "正在读取任务详情…")) : p("", !0),
			j(_) ? (n(), N(g, { key: 2 }, [
				Z.value?.status === "queued" ? (n(), N("p", nn, b(j(ke)(Z.value)), 1)) : p("", !0),
				Ae.value.state === "paused" ? (n(), N("p", rn, [t[11] ||= P("调试暂停，等待结束调试。", -1), Ae.value.hold_until ? (n(), N(g, { key: 0 }, [P("保留至 " + b(j(Me)(Ae.value.hold_until)) + "。", 1)], 64)) : p("", !0)])) : p("", !0),
				j(O) ? p("", !0) : (n(), x(ot, {
					key: 2,
					execution: Z.value,
					status: Z.value?.status
				}, null, 8, ["execution", "status"])),
				l(Bt, {
					progress: j(O),
					"task-type": j(_)?.task_type,
					execution: Z.value,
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
				j(ne) ? (n(), N("p", an, [P("进度读取失败：" + b(j(ne)), 1), j(O) ? (n(), N(g, { key: 0 }, [P("；保留上次快照")], 64)) : p("", !0)])) : p("", !0),
				S("div", on, [
					S("div", {
						class: "tc-detail-tabs",
						role: "tablist",
						"aria-label": "任务详情视图",
						onKeydown: Ue
					}, [(n(), N(g, null, o(X, (e) => S("button", {
						id: `tc-detail-tab-${e.id}`,
						key: e.id,
						type: "button",
						role: "tab",
						"data-detail-tab": e.id,
						"aria-selected": j(M) === e.id,
						"aria-controls": `tc-detail-panel-${e.id}`,
						tabindex: j(M) === e.id ? 0 : -1,
						onClick: (t) => He(e.id)
					}, b(e.label), 9, sn)), 64))], 32),
					S("div", { class: E(["tc-detail-filter", { "is-active": !!j(F) }]) }, [S("span", null, [t[12] ||= P("当前查看：", -1), S("strong", null, b(ye.value ? j(fe)(ye.value) : j(F) || "全流程"), 1)]), j(F) ? (n(), N("button", {
						key: 0,
						type: "button",
						onClick: t[3] ||= (e) => F.value = null
					}, "清除步骤筛选")) : p("", !0)], 2),
					j(M) === "artifacts" ? p("", !0) : (n(), N("div", cn, [S("button", {
						type: "button",
						"aria-pressed": (j(M) === "events" ? j(ie) : j(ae)) === "start",
						disabled: j(B) || j(V) || !j(h),
						onClick: t[4] ||= (e) => We("start")
					}, "从头加载", 8, ln), S("button", {
						type: "button",
						"aria-pressed": (j(M) === "events" ? j(ie) : j(ae)) === "tail",
						disabled: j(B) || j(V) || !j(h),
						onClick: t[5] ||= (e) => We("tail")
					}, "最近记录", 8, un)]))
				]),
				S("div", {
					ref_key: "scroller",
					ref: J,
					class: "tc-detail-content"
				}, [
					a(S("section", dn, [
						j(L) ? (n(), N("p", fn, [P("事件读取失败：" + b(j(L)), 1), S("button", {
							type: "button",
							disabled: j(B),
							onClick: t[6] ||= (e) => j(d).loadEvents()
						}, "重试", 8, pn)])) : p("", !0),
						j(oe) ? (n(), N("p", mn, "当前展示最近记录；更早历史可通过“从头加载”读取。")) : p("", !0),
						be.value.length ? p("", !0) : (n(), N("div", hn, b(j(B) ? "正在读取事件…" : j(F) ? "当前步骤暂无关联事件" : "此运行暂无事件"), 1)),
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
							S("div", gn, [
								S("time", null, b(e.timestamp), 1),
								S("span", {
									class: "tc-event-level",
									"data-level": (e.event.level || "INFO").toUpperCase()
								}, b(e.event.level || "INFO"), 9, _n),
								S("strong", vn, b(e.stageLabel), 1),
								e.association ? (n(), N("span", yn, b(e.association), 1)) : p("", !0),
								S("span", {
									class: "tc-event-state",
									"data-state": e.state || "info"
								}, b(e.stateLabel), 9, bn),
								S("small", xn, "事件 " + b(e.event.event_id || e.event.id), 1)
							]),
							S("p", null, b(e.event.message || "—"), 1),
							e.detailJson ? (n(), N("details", Sn, [t[13] ||= S("summary", null, "技术详情", -1), S("pre", null, b(e.detailJson), 1)])) : p("", !0)
						], 2))), 128)),
						j(se) ? (n(), N("button", {
							key: 3,
							class: "tc-load-more",
							type: "button",
							disabled: j(B),
							onClick: t[7] ||= (e) => We("next")
						}, b(j(B) ? "正在读取…" : "继续加载后续事件"), 9, Cn)) : p("", !0)
					], 512), [[te, j(M) === "events"]]),
					a(S("section", wn, [
						j(re) ? (n(), N("p", Tn, [P("日志读取失败：" + b(j(re)), 1), S("button", {
							type: "button",
							disabled: j(V),
							onClick: t[8] ||= (e) => j(d).loadLogs()
						}, "重试", 8, En)])) : p("", !0),
						j(ce) ? (n(), N("p", Dn, "正在查看文件尾部；“从头加载”将按顺序分页读取。")) : p("", !0),
						Se.value.length ? p("", !0) : (n(), N("div", On, b(j(V) ? "正在读取运行日志…" : j(le) ? j(F) ? "当前步骤暂无关联运行日志" : "此运行暂无日志" : "当前 Run 暂无技术日志，历史任务可能只有事件时间线"), 1)),
						(n(!0), N(g, null, o(we.value, (e, r) => (n(), N("article", {
							key: `${e.item.event_uuid || e.item.event_id || ""}:${e.item.ts}:${r}`,
							class: "tc-log-line",
							"data-level": (e.item.level || "INFO").toUpperCase()
						}, [
							S("div", An, [
								S("time", null, b(e.timestamp), 1),
								S("strong", {
									class: "tc-log-level",
									"data-level": (e.item.level || "INFO").toUpperCase()
								}, b(e.item.level || "INFO"), 9, jn),
								S("span", Mn, b(e.item.stage_label || e.item.stage || "未关联步骤"), 1)
							]),
							S("p", null, b(e.item.message), 1),
							e.detailJson ? (n(), N("details", Nn, [t[14] ||= S("summary", null, "技术详情", -1), S("pre", null, b(e.detailJson), 1)])) : p("", !0)
						], 8, kn))), 128)),
						j(K) ? (n(), N("button", {
							key: 3,
							class: "tc-load-more",
							type: "button",
							disabled: j(V),
							onClick: t[9] ||= (e) => We("next")
						}, b(j(V) ? "正在读取…" : "继续加载后续日志"), 9, Pn)) : p("", !0)
					], 512), [[te, j(M) === "logs"]]),
					a(S("section", Fn, [
						Oe.value?.available ? (n(), N("article", In, [
							t[15] ||= S("h3", null, "Roxy 刷新调试", -1),
							S("p", null, b(Oe.value.state === "recording" ? "正在抓包" : "诊断已保存") + " · 请求 " + b(j(xe)(Oe.value.summary).request_count || 0) + " 条", 1),
							j(w)?.result_summary?.debug_browser_kept === !0 ? (n(), N("p", Ln, "失败窗口已保留，可在 Roxy 中查看。")) : p("", !0),
							S("div", Rn, [
								j(Te)(Oe.value.har_url) ? (n(), N("a", {
									key: 0,
									href: j(Te)(Oe.value.har_url),
									download: ""
								}, "下载 HAR", 8, zn)) : p("", !0),
								j(Te)(Oe.value.page_state_url) ? (n(), N("a", {
									key: 1,
									href: j(Te)(Oe.value.page_state_url),
									download: ""
								}, "下载页面现场", 8, Bn)) : p("", !0),
								j(Te)(Oe.value.screenshot_url) ? (n(), N("a", {
									key: 2,
									href: j(Te)(Oe.value.screenshot_url),
									target: "_blank",
									rel: "noopener"
								}, "查看失败截图", 8, Vn)) : p("", !0)
							])
						])) : p("", !0),
						(n(!0), N(g, null, o(De.value, (e, t) => (n(), N("article", {
							key: j(U)(e.id) || t,
							class: "tc-artifact"
						}, [
							S("h3", null, b(e.resource_type || "运行资源"), 1),
							S("p", null, b(e.provider || e.state || "—"), 1),
							S("small", null, b(j(Me)(e.acquired_at || e.created_at)), 1)
						]))), 128)),
						!Oe.value?.available && !De.value.length ? (n(), N("div", Hn, "当前 Run 没有诊断资源或产物")) : p("", !0),
						Z.value?.result_summary ? (n(), N("details", Un, [t[16] ||= S("summary", null, "执行结果字段", -1), S("pre", null, b(JSON.stringify(Z.value.result_summary, null, 2)), 1)])) : p("", !0)
					], 512), [[te, j(M) === "artifacts"]])
				], 512),
				S("footer", Wn, [S("small", null, "时间按浏览器时区显示 · " + b(j(de)), 1), Y.value && j(M) !== "artifacts" ? (n(), N("button", {
					key: 0,
					type: "button",
					onClick: Ge
				}, "有 " + b(Y.value) + " 条新记录，回到底部", 1)) : j(z) || j(B) || j(V) ? (n(), N("small", Gn, "正在同步记录…")) : p("", !0)])
			], 64)) : p("", !0)
		], 544)]));
	}
}), qn = [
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
		types: Object.keys(ce)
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
function Jn(e, t) {
	let n = G("task_type", e);
	return n === e && t ? t : n;
}
function Yn(e, t = [], n = "") {
	let r = new Map(e.map((e) => [e.value, e])), i = /* @__PURE__ */ new Set([
		...Object.keys(K.task_type),
		...Object.keys(ce),
		...r.keys(),
		...t
	]);
	i.delete("");
	let a = n.trim().toLowerCase(), o = new Set(qn.flatMap((e) => e.types)), s = {
		key: "other",
		label: "其他类型",
		types: [...i].filter((e) => !o.has(e))
	};
	return [...qn, s].map(({ key: e, label: t, types: n }) => ({
		key: e,
		label: t,
		options: n.filter((e) => i.has(e)).map((e) => {
			let t = r.get(e);
			return {
				value: e,
				label: Jn(e, t?.label),
				count: t?.count
			};
		}).filter((e) => `${t} ${e.label} ${e.value}`.toLowerCase().includes(a))
	})).filter((e) => e.options.length);
}
// src/features/tasks/filterDefinitions.ts
var Xn = [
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
function Zn(e, t) {
	return e.fields.some((e) => !!t[e]);
}
function Qn(e, t, n) {
	if (e.kind === "date-range") {
		let e = t.created_from, n = t.created_to;
		return e && n ? `创建日期 ${e} 至 ${n}` : e ? `创建日期自 ${e}` : n ? `创建日期截至 ${n}` : "";
	}
	let r = t[e.fields[0]];
	if (!r || e.kind !== "select") return r;
	let i = e.group || "", a = n[i] || [];
	return e.key === "type" ? $n(r).map((e) => Jn(e, a.find((t) => t.value === e)?.label)).join("、") : a.find((e) => e.value === r)?.label || r.split(",").map((e) => {
		let t = e.trim();
		return a.find((e) => e.value === t)?.label || G(i, t);
	}).join("、");
}
function $n(e) {
	return [...new Set(e.split(",").map((e) => e.trim()).filter(Boolean))];
}
function er(e, t) {
	let n = { ...t };
	for (let t of e.fields) n[t] = "";
	return n;
}
// src/features/tasks/TaskTypeFilter.vue?vue&type=script&setup=true&lang.ts
var tr = {
	key: 0,
	class: "tc-type-categories",
	role: "group",
	"aria-label": "任务分类"
}, nr = ["aria-pressed", "onClick"], rr = ["aria-label"], ir = { class: "tc-type-results" }, ar = {
	key: 0,
	role: "status"
}, or = ["aria-label"], sr = { class: "tc-type-heading" }, cr = ["onClick"], lr = { class: "tc-type-options" }, ur = ["title"], dr = ["value"], fr = { class: "tc-filter-option-label" }, pr = {
	key: 0,
	class: "tc-filter-option-count"
}, mr = { class: "tc-filter-footer" }, hr = { role: "status" }, gr = ["disabled"], _r = /*#__PURE__*/ M(/* @__PURE__ */ t({
	__name: "TaskTypeFilter",
	props: {
		value: {},
		facets: {}
	},
	emits: ["apply"],
	setup(e, { emit: t }) {
		let r = e, s = t, c = D(() => $n(r.value)), l = v([]), u = v(""), d = D(() => !u.value.trim()), f = D(() => Yn(r.facets, [...c.value, ...l.value], u.value)), m = v(""), h = D(() => f.value.find((e) => e.key === m.value) || f.value[0]), _ = D(() => d.value && h.value ? [h.value] : f.value);
		i(c, (e) => {
			l.value = [...e], m.value = Yn(r.facets, e).find((t) => t.options.some((t) => t.value === e[0]))?.key || "";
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
			S("div", { class: E(["tc-type-body", { "is-searching": !d.value }]) }, [d.value ? (n(), N("div", tr, [(n(!0), N(g, null, o(f.value, (e) => (n(), N("button", {
				key: e.key,
				type: "button",
				"aria-pressed": e.key === h.value?.key,
				onClick: (t) => m.value = e.key
			}, [P(b(e.label) + " ", 1), y(e.options) ? (n(), N("span", {
				key: 0,
				"aria-label": `已选 ${y(e.options)} 项`
			}, b(y(e.options)), 9, rr)) : p("", !0)], 8, nr))), 128))])) : p("", !0), S("div", ir, [_.value.length ? p("", !0) : (n(), N("p", ar, "没有匹配的任务类型")), (n(!0), N(g, null, o(_.value, (e) => (n(), N("section", {
				key: e.key,
				"aria-label": e.label
			}, [S("div", sr, [S("h3", null, b(e.label), 1), d.value ? (n(), N("button", {
				key: 0,
				class: "ui-link",
				type: "button",
				onClick: (t) => x(e.options)
			}, b(y(e.options) === e.options.length ? "取消全选本组" : "全选本组"), 9, cr)) : p("", !0)]), S("div", lr, [(n(!0), N(g, null, o(e.options, (e) => (n(), N("label", {
				key: e.value,
				class: "tc-filter-option",
				title: e.value
			}, [
				a(S("input", {
					"onUpdate:modelValue": t[1] ||= (e) => l.value = e,
					type: "checkbox",
					value: e.value
				}, null, 8, dr), [[C, l.value]]),
				S("span", fr, b(e.label), 1),
				e.count == null ? p("", !0) : (n(), N("span", pr, b(e.count), 1))
			], 8, ur))), 128))])], 8, or))), 128))])], 2),
			S("div", mr, [
				S("span", hr, b(l.value.length ? `已选 ${l.value.length} 种类型` : "全部类型"), 1),
				S("button", {
					type: "button",
					disabled: !l.value.length,
					onClick: t[2] ||= (e) => l.value = []
				}, "清空选择", 8, gr),
				t[4] ||= S("button", { type: "submit" }, "应用筛选", -1)
			])
		], 32));
	}
}), [["__scopeId", "data-v-760fb92d"]]), vr = {
	key: 0,
	class: "tc-filter-field"
}, yr = ["for"], br = [
	"id",
	"value",
	"inputmode",
	"placeholder"
], xr = ["aria-label"], Sr = ["name", "checked"], Cr = { class: "tc-filter-option-label" }, wr = [
	"name",
	"value",
	"checked",
	"onChange",
	"onClick"
], Tr = { class: "tc-filter-option-label" }, Er = {
	key: 0,
	class: "tc-filter-option-count"
}, Dr = {
	key: 2,
	class: "tc-filter-date-range"
}, Or = { class: "tc-filter-field" }, kr = ["for"], Ar = ["id", "value"], jr = { class: "tc-filter-field" }, Mr = ["for"], Nr = ["id", "value"], Pr = { class: "tc-filter-footer" }, Fr = ["disabled"], Ir = /* @__PURE__ */ t({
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
				...Object.keys(K[e] || {}),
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
				text: e === "status" && d[t] || n.get(t)?.label || (t.includes(",") ? Qn(r.column, {
					...r.modelValue,
					[s.value]: t
				}, r.facets) : G(e, t)),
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
			i("update:modelValue", er(r.column, r.modelValue)), i("done");
		}
		return (t, r) => e.column.key === "type" ? (n(), x(_r, {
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
		}, [e.column.kind === "search" ? (n(), N("div", vr, [S("label", { for: `${j(a)}-search` }, b(e.column.key === "task_id" ? "任务 ID" : e.column.label), 9, yr), S("input", {
			id: `${j(a)}-search`,
			value: c.value,
			type: "search",
			inputmode: e.column.key === "task_id" ? "numeric" : void 0,
			placeholder: e.column.placeholder,
			onInput: r[1] ||= (e) => m(s.value, e.target.value)
		}, null, 40, br)])) : e.column.kind === "select" ? (n(), N("div", {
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
		}, null, 40, Sr), S("span", Cr, b(l[e.column.group || ""] || "全部"), 1)], 2), (n(!0), N(g, null, o(f.value, (e) => (n(), N("label", {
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
			}, null, 40, wr),
			S("span", Tr, b(e.text), 1),
			e.count == null ? p("", !0) : (n(), N("span", Er, b(e.count), 1))
		], 2))), 128))], 8, xr)) : (n(), N("div", Dr, [
			r[7] ||= S("p", { class: "tc-filter-hint" }, "按创建日期筛选任务。", -1),
			S("div", Or, [S("label", { for: `${j(a)}-from` }, "创建日期起", 8, kr), S("input", {
				id: `${j(a)}-from`,
				value: e.modelValue.created_from,
				type: "date",
				onInput: r[4] ||= (e) => m("created_from", e.target.value)
			}, null, 40, Ar)]),
			S("div", jr, [S("label", { for: `${j(a)}-to` }, "创建日期止", 8, Mr), S("input", {
				id: `${j(a)}-to`,
				value: e.modelValue.created_to,
				type: "date",
				onInput: r[5] ||= (e) => m("created_to", e.target.value)
			}, null, 40, Nr)])
		])), S("div", Pr, [S("button", {
			type: "button",
			class: "ui-link",
			disabled: !j(Zn)(e.column, e.modelValue),
			onClick: _
		}, "清除此列", 8, Fr), r[8] ||= S("button", {
			type: "submit",
			class: "ui-button"
		}, "完成", -1)])], 32));
	}
}), Lr = { class: "tc-mobile-filters" }, Rr = { class: "tc-filter-column-picker" }, zr = ["value"], Br = /* @__PURE__ */ t({
	__name: "TaskFilters",
	props: {
		modelValue: {},
		facets: {},
		open: { type: Boolean }
	},
	emits: ["update:modelValue", "update:open"],
	setup(e, { emit: t }) {
		let i = e, s = t, c = v(Xn[0].key), u = D(() => Xn.find((e) => e.key === c.value)), d = D(() => Xn.filter((e) => Zn(e, i.modelValue)).length);
		return (t, i) => (n(), N("div", Lr, [l(Fe, {
			label: "任务条件",
			wide: c.value === "type",
			"trigger-label": d.value ? `筛选（${d.value}）` : "筛选",
			active: d.value > 0,
			open: e.open,
			"onUpdate:open": i[3] ||= (e) => s("update:open", e)
		}, {
			default: r(() => [S("label", Rr, [i[4] ||= P("筛选列", -1), a(S("select", { "onUpdate:modelValue": i[0] ||= (e) => c.value = e }, [(n(!0), N(g, null, o(j(Xn), (t) => (n(), N("option", {
				key: t.key,
				value: t.key
			}, b(t.label) + b(j(Zn)(t, e.modelValue) ? " · 已筛选" : ""), 9, zr))), 128))], 512), [[m, c.value]])]), (n(), x(Ir, {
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
}), Vr = /* @__PURE__ */ t({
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
			active: j(Zn)(e.column, e.modelValue),
			summary: j(Qn)(e.column, e.modelValue, e.facets),
			open: e.open,
			"onUpdate:open": a[2] ||= (e) => i("update:open", e)
		}, {
			default: r(() => [l(Ir, {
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
}), Hr = /* @__PURE__ */ new Set([
	"failed",
	"attention_required",
	"request_unknown",
	"manual_reconcile",
	"password_confirmation_pending"
]), Ur = /* @__PURE__ */ new Set([
	"running",
	"waiting",
	"stopping",
	"cancelling",
	"settling"
]), Wr = /* @__PURE__ */ new Set([
	"cancelled",
	"stopped",
	"interrupted"
]), Gr = {
	email_verification_pending: "待验证或补全",
	credential_pending_confirmation: "凭证待核验"
};
function Kr(e, t, n) {
	let r = `${e === "status" ? "执行状态" : "目标状态"}：${G(e, t)}${t ? `（${t}）` : ""}`;
	return n && n !== t ? `${r} · 原始状态：${n}` : r;
}
function qr(e) {
	return e.next_actions?.some((e) => e.action === "await_child") ? "等待子任务" : "等待中";
}
function Jr(e) {
	let t = String(e.status || ""), n = String(e.target_status || ""), r = {
		label: G("status", t),
		tone: W(t),
		title: Kr("status", t, e.internal_status)
	};
	e.debug_pause ? (r.label = "已暂停", r.tone = "warning", r.secondary = "等待结束调试", r.title = `调试暂停 · ${r.title}`) : ["queued", "pending"].includes(t) ? (r.label = "排队中", r.tone = "warning", r.secondary = ke(e) || void 0) : Ur.has(t) ? (r.label = "进行中", t === "waiting" && (r.secondary = ke(e) || qr(e)), ["stopping", "cancelling"].includes(t) && (r.secondary = "停止中"), t === "settling" && (r.secondary = "收尾中")) : t === "success" ? r.label = "已完成" : t === "partial_success" ? r.label = "部分完成" : Hr.has(t) ? (r.label = "失败", r.tone = "danger") : Wr.has(t) && (r.label = "已停止");
	let i = !e.debug_pause && (Hr.has(n) && Hr.has(t) || n === "completed" && t === "success" || n === "in_progress" && Ur.has(t) || n === "pending" && [
		"queued",
		"pending",
		"waiting"
	].includes(t) || n === "cancelled" && ["cancelled", "stopped"].includes(t));
	return {
		execution: r,
		target: !n || i ? null : {
			label: Gr[n] || G("target_status", n),
			tone: W(n),
			title: Kr("target_status", n, e.internal_target_status)
		}
	};
}
// src/features/tasks/resultSummary.ts
var Q = (e, t = "neutral", n) => ({
	label: e,
	...n ? { secondary: n } : {},
	tone: t
}), Yr = (e) => Array.isArray(e) ? e.map(q) : [], $ = (e) => String(e || "").toLowerCase(), Xr = /* @__PURE__ */ new Set([
	"unknown",
	"request_unknown",
	"attention_required",
	"manual_reconcile",
	"unconfirmed",
	"password_confirmation_pending",
	"credential_pending_confirmation"
]), Zr = /* @__PURE__ */ new Set([
	"failed",
	"error",
	"deactivated"
]);
function Qr(e) {
	let t = e.error_info;
	if (!t) return !1;
	for (let e of ["cause_code", "code"]) {
		let n = $(t[e]).trim();
		if (n) {
			if (Xr.has(n) || ["unknown.unclassified", "task.pending"].includes(n) || /(?:_receipt_missing|_failure_diagnostics_missing|_evidence_missing|_unconfirmed|_request_unknown|\.confirmation|\.safety)$/.test(n)) return !1;
			if (Ne({ [e]: n }) !== Ne()) return !0;
		}
	}
	return !1;
}
var $r = {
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
}, ei = {
	registration: "注册完成",
	registration_resume: "续注册完成",
	twofa_retry: "验证配置完成",
	account_setup_retry: "账号配置完成",
	password_setup: "密码已补齐",
	password_change: "密码已修改",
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
function ti(e, t) {
	let n = q(e.result_summary), r = $(e.status), i = $(n.extraction_status), a = $(n.payment_status);
	return ["succeeded", "success"].includes(i) || !i && n.ok === !0 && n.has_link === !0 ? ["failed", "error"].includes(a) ? Q("提链成功", "danger", "支付失败") : [
		"succeeded",
		"success",
		"paid"
	].includes(a) ? Q("提链成功", "success", "支付成功") : Xr.has(a) ? Q("提链成功", "warning", "支付待确认") : [
		"pending",
		"pending_payment",
		"processing"
	].includes(a) || n.mode === "manual_payment" && a === "not_started" ? Q("提链成功", "warning", n.mode === "manual_payment" ? "待手动支付" : "支付处理中") : [
		"cancelled",
		"stopped",
		"interrupted"
	].includes(r) ? Q("提链成功", "warning", "后续已中断") : Xr.has(r) || Xr.has($(e.internal_status)) ? Q("提链成功", "warning", "后续待确认") : ["failed", "partial_success"].includes(r) ? Q("提链成功", "danger", "后续失败") : Q("提链成功", "success") : Zr.has(i) || Qr(e) ? Q(t, "danger") : Xr.has(i) ? Q("提链待确认", "warning") : ["pending", "queued"].includes(i) ? Q("等待提链", "warning") : i === "running" ? Q("提链中", "active") : r === "cancelled" ? Q("已取消") : ["stopped", "interrupted"].includes(r) ? Q("执行已中断", "warning") : Xr.has(r) || Xr.has($(e.internal_status)) ? Q("提链待确认", "warning") : e.error_message || e.error_info || n.ok === !1 || r === "failed" ? Q(t, "danger") : n.ok === !0 ? Q("提链流程完成", "success") : Q("提链结果缺失", "warning");
}
function ni(e, t) {
	let n = q(e.result_summary), r = $(e.status), i = Array.isArray(n.plan_check_countries) && n.plan_check_countries.length === 0, a = i ? [] : Yr(n.plan_check_country_results).filter((e) => e.country), o = a.length ? a.filter((e) => e.status === "success").length : Number(n.country_success_count || 0), s = a.length ? a.filter((e) => ["failed", "cancelled"].includes($(e.status))).length : !i && Array.isArray(n.failed_countries) ? n.failed_countries.length : 0, c = a.length || (i ? 0 : Number(n.country_total_count || 0)), l = a.length ? a.flatMap((e) => {
		let t = e.status === "success", n = q(e.result);
		return !t && !e.last_success_at ? [] : Yr(n.account_promotions).map((e) => ({
			...e,
			stale: !t || e.stale === !0
		}));
	}) : Yr(n.account_promotions), u = l.some((e) => e.stale === !0) || a.some((e) => e.status !== "success" && e.last_success_at && Object.keys(q(e.result)).length > 0);
	if (s > 0 && o > 0 || !i && n.plan_check_partial === !0) return Q("部分失败", "warning", u ? "含历史数据" : void 0);
	if (c > 0 && s >= c) return u ? Q("查询失败", "danger", "含历史数据") : Q(t, "danger");
	if (Qr(e)) return Q(t, "danger");
	if (Xr.has(r) || Xr.has($(e.internal_status)) || Xr.has($(n.status))) return Q("查询待确认", "warning", u ? "含历史数据" : void 0);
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
function ri(e, t = "执行异常") {
	let n = q(e.result_summary), r = $(e.status), i = e.task_type, a = t && [...t].length <= 10 ? t : "执行异常";
	if (e.debug_pause) return Q("调试已暂停", "warning");
	if (["queued", "pending"].includes(r)) {
		let t = e.admission_wait_reasons?.[0]?.code || e.admission_wait_reason || "";
		return Q($r[String(t)] || "等待执行", "warning");
	}
	if (r === "waiting") {
		let t = e.admission_wait_reasons?.[0]?.code || e.admission_wait_reason || "";
		return Q($r[String(t)] || qr(e), "warning");
	}
	if (r === "running") return Q("执行中", "active");
	if (["stopping", "cancelling"].includes(r)) return Q("正在停止", "warning");
	if (r === "settling") return Q("正在收尾", "active");
	if (i === "extract_link") return ti(e, a);
	if (i === "email_change" && n.email_change_confirmed === !0) return Q("邮箱已换绑", "success", q(n.post_change_live_check).accepted ? "刷新已排队" : "刷新待处理");
	if (i === "codex_retry" && n.ok === !0) {
		let e = $(q(n.sub2api_sync).status);
		return e === "failed" ? Q("授权成功", "warning", "同步失败") : e === "cancelled" ? Q("授权成功", "warning", "同步已停止") : e === "success" ? Q("授权成功", "success", "同步已完成") : Q("授权成功", "success", n.credential_confirmed === !0 ? "凭证已确认" : void 0);
	}
	if (i === "codex_token_refresh" && n.ok === !0) return Q("令牌已刷新", n.sub2_sync === "failed" ? "warning" : "success", n.sub2_sync === "failed" ? "同步失败" : void 0);
	if (i === "sub2api_manual_upload" && n.uploaded === !0 && (r !== "success" || n.ok === !1)) return Q("上传已完成", "warning", "回写待确认");
	if (i === "sub2api_sync" && n.superseded === !0) return Q("新凭证已接续");
	if (i === "account_inspection") {
		if (n.inspection_outcome === "deactivated_skipped") return Q("已废账号跳过");
		if (n.inspection_outcome === "deleted_skipped") return Q("已删账号跳过");
		if (n.inspection_outcome === "valid") return Q("令牌本地有效", "success");
		if (n.inspection_outcome === "refreshed") return Q("令牌已刷新", n.plan_ok === !1 ? "warning" : "success", n.plan_ok === !1 ? "查套餐失败" : void 0);
	}
	if (i === "plan_check") return ni(e, a);
	if (r === "cancelled") return Q("已取消");
	if (["stopped", "interrupted"].includes(r)) return Q("执行已中断", "warning");
	if (Qr(e)) return Q(a, "danger");
	if (Xr.has(r) || Xr.has($(e.internal_status)) || Xr.has($(n.status))) return Q("结果待确认", "warning");
	if (["deactivated", "account_deactivated"].includes($(e.target_status)) || r === "deactivated") return Q("账号已停用", "danger");
	let o = i === "sub2api_scan" || i === "c2a_scan";
	if (e.error_message || e.error_info || Zr.has(r) || !o && n.ok === !1) return Q(a, "danger");
	if (r === "partial_success") return Q("部分完成", "warning");
	if (o) return r === "success" ? Q(i === "c2a_scan" && n.continuation_only === !0 ? "接续检查完成" : ei[i], "success") : Q("扫描未完成", "warning");
	if (i === "registration" || i === "registration_resume") {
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
	return i === "deactivation_mail" && typeof n.detected == "boolean" ? Q(n.detected ? "发现封号邮件" : "未见封号邮件", n.detected ? "warning" : "neutral") : i === "live_check" && n.ok === !0 ? Q("账号正常", "success") : i === "token_refresh" && n.ok === !0 ? Q("令牌已刷新", "success") : i === "account_inspection_batch" && Number(n.failed_count) > 0 ? Q("巡检已完成", "warning", "存在失败") : r === "success" || n.ok === !0 ? Q(ei[i] || "任务已完成", "success") : Q("结果未记录");
}
// src/features/tasks/TaskResultCell.vue
var ii = /* @__PURE__ */ t({
	__name: "TaskResultCell",
	props: { task: {} },
	setup(e) {
		let t = e, i = D(() => ri(t.task, Ne(t.task.error_info))), a = D(() => [...new Set([
			se(t.task),
			t.task.error_info?.display_code,
			t.task.error_info?.cause_display_code,
			t.task.error_info || t.task.error_message ? le(t.task.error_info, t.task.error_message) : "",
			t.task.error_message,
			t.task.error_code,
			t.task.error_info?.code,
			t.task.error_info?.cause_code
		].filter((e) => !!e))]);
		return (e, t) => (n(), x(Be, w(i.value, { title: a.value.join("\n") }), {
			details: r(() => [(n(!0), N(g, null, o(a.value, (e, t) => (n(), N("p", { key: t }, b(e), 1))), 128))]),
			_: 1
		}, 16, ["title"]));
	}
}), ai = ["aria-busy"], oi = [
	"checked",
	"indeterminate",
	"disabled"
], si = {
	"data-label": "选择",
	class: "ui-col-check"
}, ci = [
	"checked",
	"aria-label",
	"onChange"
], li = { "data-label": "ID" }, ui = ["onClick"], di = { "data-label": "类型" }, fi = { "data-label": "目标" }, pi = { key: 0 }, mi = {
	key: 1,
	class: "tc-muted-placeholder"
}, hi = {
	key: 1,
	class: "tc-muted-placeholder",
	"aria-label": "无目标"
}, gi = { "data-label": "执行状态" }, _i = ["title"], vi = ["title"], yi = { "data-label": "目标状态" }, bi = ["title"], xi = {
	key: 1,
	class: "tc-cell-line tc-muted-placeholder",
	"aria-label": "无额外目标状态"
}, Si = { "data-label": "批次 / 触发" }, Ci = ["onClick"], wi = { "data-label": "运行次数" }, Ti = { "data-label": "当前步骤" }, Ei = {
	"data-label": "创建 / 完成",
	class: "ui-time"
}, Di = { "data-label": "结果 / 错误" }, Oi = { "data-label": "操作" }, ki = { class: "ui-row-actions tc-row-actions" }, Ai = ["onClick"], ji = ["disabled", "onClick"], Mi = ["disabled", "onClick"], Ni = ["disabled", "onClick"], Pi = /* @__PURE__ */ t({
	__name: "TaskTable",
	props: {
		items: {},
		selected: {},
		loading: { type: Boolean },
		error: {},
		busy: { type: Boolean },
		filters: { default: We },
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
			...Jr(e)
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
			return ye(e) || e.current_stage_label || G("stage", e.current_stage);
		}
		function T(e) {
			return [
				e.current_stage_label || G("stage", e.current_stage),
				ye(e),
				H(e.duration_ms)
			].filter(Boolean).join(" · ");
		}
		function O(e) {
			return String(e.bulk_batch_id || q(e.bulk_context).batch_id || "");
		}
		function k(e) {
			return String(e.bulk_round_id || q(e.bulk_context).round_id || "");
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
			}, null, 40, oi)) : (n(), N(g, { key: 1 }, [j(Xn)[r - 1] ? (n(), x(Vr, {
				key: 0,
				column: j(Xn)[r - 1],
				"model-value": e.filters,
				facets: e.facets,
				open: e.openFilter === j(Xn)[r - 1].key,
				"onUpdate:modelValue": i[1] ||= (e) => s("update:filters", e),
				"onUpdate:open": (e) => s("update:openFilter", e ? j(Xn)[r - 1].key : null)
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
				S("td", si, [S("input", {
					type: "checkbox",
					checked: e.selected.has(t.id),
					"aria-label": `选择任务 #${t.id}`,
					onChange: (e) => s("select", t.id, e.target.checked)
				}, null, 40, ci)]),
				S("td", li, [S("button", {
					type: "button",
					class: "ui-link tc-task-id",
					onClick: (e) => s("detail", t.id)
				}, "#" + b(t.id), 9, ui)]),
				S("td", di, [l(Pe, { text: j(G)("task_type", t.task_type) }, null, 8, ["text"])]),
				S("td", fi, [C(t) || ee(t) ? (n(), x(Pe, {
					key: 0,
					text: C(t) || "—",
					secondary: ee(t) || void 0
				}, {
					default: r(() => [C(t) ? (n(), N("strong", pi, b(C(t)), 1)) : (n(), N("span", mi, "—"))]),
					_: 2
				}, 1032, ["text", "secondary"])) : (n(), N("span", hi, "—"))]),
				S("td", gi, [S("span", {
					class: E(["ui-badge tc-badge", `ui-badge--${i.tone}`]),
					title: i.title
				}, b(i.label), 11, _i), i.secondary ? (n(), N("span", {
					key: 0,
					class: "tc-subline tc-cell-line",
					title: i.secondary
				}, b(i.secondary), 9, vi)) : p("", !0)]),
				S("td", yi, [a ? (n(), N("span", {
					key: 0,
					class: E(["ui-badge tc-badge", `ui-badge--${a.tone}`]),
					title: a.title
				}, b(a.label), 11, bi)) : (n(), N("span", xi, "—"))]),
				S("td", Si, [l(Pe, {
					text: t.batch_title || t.batch_uuid || (O(t) ? "查看批次" : "单任务"),
					secondary: j(G)("trigger", t.trigger)
				}, {
					default: r(() => [O(t) ? (n(), N("button", {
						key: 0,
						type: "button",
						class: "ui-link",
						onClick: (e) => s("batch", O(t), k(t))
					}, b(t.batch_title || t.batch_uuid || "查看批次"), 9, Ci)) : (n(), N(g, { key: 1 }, [P(b(t.batch_title || t.batch_uuid || "单任务"), 1)], 64))]),
					_: 2
				}, 1032, ["text", "secondary"])]),
				S("td", wi, [l(Pe, {
					text: `${t.run_count || 0} 次`,
					secondary: `最近 #${t.last_run_no || "—"}`
				}, null, 8, ["text", "secondary"])]),
				S("td", Ti, [l(Pe, {
					text: w(t),
					secondary: j(H)(t.duration_ms),
					title: T(t),
					tone: j(ye)(t) ? "danger" : "neutral"
				}, null, 8, [
					"text",
					"secondary",
					"title",
					"tone"
				])]),
				S("td", Ei, [l(Pe, {
					text: j(Me)(t.created_at),
					secondary: j(Me)(t.completed_at)
				}, null, 8, ["text", "secondary"])]),
				S("td", Di, [l(ii, { task: t }, null, 8, ["task"])]),
				S("td", Oi, [S("div", ki, [
					S("button", {
						type: "button",
						class: "ui-link",
						onClick: (e) => s("detail", t.id)
					}, "详情", 8, Ai),
					j(J)(t) ? (n(), N("button", {
						key: 0,
						type: "button",
						class: "ui-link",
						disabled: e.busy,
						onClick: (e) => s("action", t, "retry")
					}, "重跑", 8, ji)) : p("", !0),
					j(oe)(t) ? (n(), N("button", {
						key: 1,
						type: "button",
						class: "ui-link ui-link--danger",
						disabled: e.busy,
						onClick: (e) => s("action", t, "terminate")
					}, b(t.status === "queued" ? "取消" : "终止"), 9, Mi)) : p("", !0),
					j(ve)(t) ? p("", !0) : (n(), N("button", {
						key: 2,
						type: "button",
						class: "ui-link ui-link--danger",
						disabled: e.busy,
						onClick: (e) => s("action", t, "delete")
					}, "删除", 8, Ni))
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
		], 4)], 8, ai));
	}
});
// src/features/tasks/useTaskList.ts
function Fi() {
	let t = c(We()), n = v(1), r = v(20), a = v(0), o = v([]), s = v({}), l = v(/* @__PURE__ */ new Set()), u = v(!1), d = v(""), p = v(!1), m = D(() => Math.max(1, Math.ceil(a.value / r.value))), h = 0, g = null, _, y, b = 0, x = 0, S = "", C = "", ee = "", w = !1, T = /* @__PURE__ */ new Set([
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
			let e = await Ye.list({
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
			v === h && !F(e) && (d.value = e instanceof Error ? e.message : "任务列表加载失败");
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
			...We(),
			...e
		} : e), n.value = 1, l.value = /* @__PURE__ */ new Set();
	}
	function I(e, t) {
		let n = new Set(l.value);
		t ? n.add(e) : n.delete(e), l.value = n;
	}
	function ne(e) {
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
	let L = () => {
		clearTimeout(_), document.hidden ? (++b, clearTimeout(y), g?.abort(), ++h, u.value = !1) : p.value && A(0, !0);
	};
	return document.addEventListener("visibilitychange", L), f(() => {
		++h, ++b, g?.abort(), clearTimeout(_), clearTimeout(y), document.removeEventListener("visibilitychange", L);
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
		togglePage: ne
	};
}
// src/features/tasks/TaskCenter.vue?vue&type=script&setup=true&lang.ts
var Ii = {
	class: "tc-root",
	"aria-label": "统一任务中心"
}, Li = { class: "ui-list tc-workspace" }, Ri = {
	class: "ui-list-count tc-count",
	role: "status"
}, zi = {
	class: "tc-target-search",
	role: "search"
}, Bi = ["value", "onKeydown"], Vi = {
	key: 0,
	class: "tc-selection",
	role: "status"
}, Hi = {
	key: 1,
	class: "tc-bulk-actions",
	role: "group",
	"aria-label": "选中任务批量操作"
}, Ui = ["disabled", "onClick"], Wi = ["title"], Gi = ["disabled"], Ki = ["role"], qi = { key: 1 }, Ji = /* @__PURE__ */ t({
	__name: "TaskCenter",
	emits: ["batch", "changed"],
	setup(t, { expose: s, emit: c }) {
		let u = c, f = Fi(), { filters: m, page: _, size: y, pages: x, total: C, items: w, facets: O, selected: k, loading: A, error: M, visible: F } = f, I = v(null), ne = v(null), L = v(!1), R = v(""), re = v(""), z = v(null), B = v(null), V = v(m.target || ""), H;
		i(() => m.target, (e) => {
			clearTimeout(H), V.value = e || "";
		}), ee(() => clearTimeout(H)), i(z, (e) => {
			f.setFacetsVisible(e === "mobile" || Xn.some((t) => t.key === e && t.kind === "select"));
		});
		let U = D(() => Xn.filter((e) => Zn(e, m))), oe = D(() => !!m.team_id), se = D(() => {
			let e = U.value.map((e) => {
				let t = `${e.label}：${Qn(e, m, O.value)}`, n = e.key === "type" ? $n(m.type).length : 0;
				return {
					key: e.key,
					label: n > 2 ? `类型：已选 ${n} 种` : t,
					title: t,
					removeLabel: `清除${e.label}筛选`
				};
			});
			if (m.team_id) {
				let t = `Team：#${m.team_id}`;
				e.push({
					key: "team_id",
					label: t,
					title: t,
					removeLabel: "清除 Team 筛选"
				});
			}
			return e;
		}), W = v([]), ce = D(() => w.value.filter((e) => k.value.has(e.id))), G = D(() => Object.fromEntries([
			"retry",
			"cancel",
			"terminate",
			"delete"
		].map((e) => [e, ce.value.filter((t) => ae(t, e)).length]))), K = {
			retry: "重跑",
			cancel: "取消排队",
			terminate: "终止运行",
			delete: "删除"
		}, le = Intl.DateTimeFormat().resolvedOptions().timeZone;
		function ue(e) {
			Object.assign(m, e);
		}
		function J(e) {
			clearTimeout(H);
			let t = e.trim();
			t !== (m.target || "") && ue({
				...m,
				target: t
			});
		}
		function Y(e) {
			V.value = e, clearTimeout(H), H = setTimeout(() => J(e), 250);
		}
		function de() {
			clearTimeout(H), V.value = "", J(""), B.value?.focus();
		}
		function fe(e) {
			if (e === "team_id") {
				ue({
					...m,
					team_id: ""
				});
				return;
			}
			let t = Xn.find((t) => t.key === e);
			t && ue(er(t, m));
		}
		function pe() {
			m.team_id && window.TeamsPage?.navigate?.({
				view: "detail",
				team_id: m.team_id,
				section: "invitations"
			});
		}
		function me(e, t, n) {
			I.value?.open(e, t, n);
		}
		async function he(t = {}) {
			t.filters && (t.taskId || I.value?.close?.(), f.applyFilters(t.filters)), t.taskId && (await e(), me(t.taskId, t.runId, t.stepId));
		}
		function ge(e) {
			e || (z.value = null), f.setVisible(e);
		}
		function _e() {
			I.value?.close();
		}
		async function X(e = {}) {
			F.value && await f.refresh(e);
		}
		function ye() {
			X(), u("changed");
		}
		async function be(e, t) {
			if (!L.value && !(t === "delete" && ve(e))) {
				if (t !== "retry") {
					let n = t === "delete" ? `确定删除任务 #${e.id}？\n\n任务会从任务中心隐藏，历史审计记录仍会保留。` : e.status === "queued" ? `确定取消排队中的任务 #${e.id}？` : `确定终止任务 #${e.id}？\n\n任务会立即收口，已发出的远端请求证据会保留。`;
					if (!window.confirm(n)) return;
				}
				L.value = !0, re.value = "", W.value = [], R.value = "";
				try {
					let n = await Ye.action(e.id, t), r = q(n.data || n);
					R.value = t === "retry" ? r.round_id || r.bulk_round_id ? "重跑已受理，已创建所属批次的新轮次" : "任务已重新入队" : t === "delete" ? "任务已删除" : n.state === "cancelled" ? "任务已取消" : "任务已终止，原请求证据已保留", k.value.delete(e.id), await X(), u("changed");
				} catch (e) {
					re.value = `${K[t]}失败：${e instanceof Error ? e.message : String(e)}`;
				} finally {
					L.value = !1;
				}
			}
		}
		async function xe(e) {
			if (L.value) return;
			let t = ce.value.filter((t) => ae(t, e));
			if (!t.length) return;
			let n = e === "retry" ? "原任务记录和运行日志会保留，废号或无重跑来源的任务会跳过。" : e === "cancel" ? "只取消尚未开始的排队任务。" : e === "delete" ? "任务会从任务中心隐藏，历史审计记录仍会保留。" : "运行中的任务会立即收口，已发出的远端请求证据会保留。";
			if (window.confirm(`确定${K[e]}选中的 ${t.length} 个任务吗？\n\n${n}`)) {
				L.value = !0, re.value = "", R.value = "", W.value = [];
				try {
					let n = t.map((e) => e.id), r = e === "terminate" ? await Ye.bulk(e, n, { onAccepted: (e) => {
						R.value = `终止请求已受理，正在等待结果（命令 ${e.command_id}）`;
					} }) : await Ye.bulk(e, n), i = Array.isArray(r.accepted) ? r.accepted : [];
					W.value = (r.skipped || []).map((e) => ({
						id: e.task_id,
						message: e.error || e.message || "操作未接受"
					}));
					let a = Number(r.accepted_count ?? i.length);
					if (e === "cancel") {
						let e = i.filter((e) => e.state === "cancelled").length, t = i.filter((e) => e.state === "cancelling").length;
						R.value = `已取消 ${e} 个，取消中 ${t} 个${a - e - t > 0 ? `，已受理 ${a - e - t} 个` : ""}`;
					} else R.value = `已${K[e]} ${a} 个`;
					let o = new Set(i.map((e) => String(e.task_id)));
					k.value = new Set([...k.value].filter((e) => !o.has(String(e)))), W.value.length && (R.value += `，跳过 ${W.value.length} 个`), await X(), u("changed");
				} catch (t) {
					re.value = t instanceof ie ? t.message : `${K[e]}失败：${t instanceof Error ? t.message : String(t)}`;
				} finally {
					L.value = !1;
				}
			}
		}
		return s({
			open: he,
			refresh: X,
			closeDetail: _e,
			setVisible: ge
		}), (e, t) => (n(), N(g, null, [a(S("section", Ii, [S("div", Li, [
			l(He, { filtered: U.value.length > 0 || oe.value }, {
				actions: r(() => [
					j(m).team_id ? (n(), N("button", {
						key: 0,
						type: "button",
						class: "ui-button",
						onClick: pe
					}, "返回该 Team")) : p("", !0),
					l(Br, {
						"model-value": j(m),
						facets: j(O),
						open: z.value === "mobile",
						"onUpdate:modelValue": ue,
						"onUpdate:open": t[2] ||= (e) => z.value = e ? "mobile" : null
					}, null, 8, [
						"model-value",
						"facets",
						"open"
					]),
					U.value.length || oe.value ? (n(), N("button", {
						key: 1,
						type: "button",
						class: "ui-link",
						onClick: t[3] ||= (e) => j(f).applyFilters({})
					}, "清除全部筛选")) : p("", !0),
					S("span", {
						class: "tc-timezone",
						title: j(le)
					}, "时间按 " + b(j(le)) + " 显示", 9, Wi),
					S("button", {
						type: "button",
						class: "ui-link",
						onClick: t[4] ||= (e) => ne.value?.resetColumns()
					}, "恢复列宽"),
					S("button", {
						id: "btnRefreshTasksV2",
						type: "button",
						class: "ui-button ui-refresh-button",
						disabled: j(A),
						onClick: t[5] ||= (e) => j(f).refresh()
					}, b(j(A) ? "刷新中…" : "刷新"), 9, Gi)
				]),
				default: r(() => [
					S("span", Ri, b(j(C).toLocaleString()) + " 个任务", 1),
					S("div", zi, [S("input", {
						ref_key: "targetInput",
						ref: B,
						type: "search",
						value: V.value,
						placeholder: "搜索目标邮箱 / 账号...",
						"aria-label": "搜索任务目标",
						autocomplete: "off",
						onInput: t[0] ||= (e) => Y(e.target.value),
						onKeydown: [t[1] ||= h(T((e) => J(V.value), ["prevent"]), ["enter"]), h(T(de, ["prevent"]), ["esc"])]
					}, null, 40, Bi), V.value ? (n(), N("button", {
						key: 0,
						type: "button",
						class: "tc-target-search__clear",
						"aria-label": "清空目标搜索",
						title: "清空目标搜索",
						onClick: de
					}, "×")) : p("", !0)]),
					ce.value.length ? (n(), N("span", Vi, "已选 " + b(ce.value.length) + " 项", 1)) : p("", !0),
					ce.value.length ? (n(), N("div", Hi, [(n(), N(g, null, o([
						"retry",
						"cancel",
						"terminate",
						"delete"
					], (e) => S("button", {
						key: e,
						type: "button",
						class: E(["ui-button", { "ui-button--danger": e === "delete" || e === "terminate" }]),
						disabled: L.value || !G.value[e],
						onClick: (t) => xe(e)
					}, b(K[e]) + b(G.value[e] ? `（${G.value[e]}）` : ""), 11, Ui)), 64))])) : p("", !0),
					l(Ie, {
						items: se.value,
						onRemove: fe
					}, null, 8, ["items"])
				]),
				_: 1
			}, 8, ["filtered"]),
			R.value || re.value || j(M) && j(w).length ? (n(), N("div", {
				key: 0,
				class: E(["ui-list-feedback tc-feedback", { "is-error": re.value || j(M) }]),
				role: re.value || j(M) ? "alert" : "status"
			}, [
				P(b(re.value || j(M) || R.value), 1),
				j(M) ? (n(), N("button", {
					key: 0,
					type: "button",
					class: "ui-link",
					onClick: t[6] ||= (e) => j(f).refresh()
				}, "重试")) : p("", !0),
				W.value.length ? (n(), N("details", qi, [t[12] ||= S("summary", null, "查看跳过原因", -1), S("ul", null, [(n(!0), N(g, null, o(W.value, (e) => (n(), N("li", { key: e.id }, "#" + b(e.id) + "：" + b(e.message), 1))), 128))])])) : p("", !0)
			], 10, Ki)) : p("", !0),
			l(Pi, {
				ref_key: "table",
				ref: ne,
				filters: j(m),
				facets: j(O),
				"open-filter": z.value,
				"onUpdate:openFilter": t[7] ||= (e) => z.value = e,
				"onUpdate:filters": ue,
				items: j(w),
				selected: j(k),
				loading: j(A),
				error: j(M),
				busy: L.value,
				onSelect: j(f).toggle,
				onSelectPage: j(f).togglePage,
				onDetail: me,
				onAction: be,
				onBatch: t[8] ||= (e, t) => u("batch", e, t),
				onRetry: t[9] ||= (e) => j(f).refresh()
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
				page: j(_),
				"onUpdate:page": t[10] ||= (e) => d(_) ? _.value = e : null,
				size: j(y),
				"onUpdate:size": t[11] ||= (e) => d(y) ? y.value = e : null,
				pages: j(x),
				total: j(C),
				busy: j(A)
			}, null, 8, [
				"page",
				"size",
				"pages",
				"total",
				"busy"
			])
		])], 512), [[te, j(F)]]), l(Kn, {
			ref_key: "detail",
			ref: I,
			onRefresh: ye
		}, null, 512)], 64));
	}
});
// src/main.ts
function Yi(e, t = {}) {
	return O(Ji, t).mount(e);
}
export { Yi as mountTaskCenter };
