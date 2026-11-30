import { A as e, C as t, F as n, G as r, H as i, K as a, L as o, M as s, Q as c, S as l, V as u, X as d, Z as f, _ as p, a as m, c as h, d as g, dt as _, et as v, f as y, ft as b, g as x, h as S, i as C, j as ee, k as w, l as T, lt as E, m as D, n as O, nt as k, o as A, s as te, st as j, t as M, v as N, x as P } from "./_plugin-vue_export-helper-CBsH_ZoE.js";
import { n as F, r as I, t as ne } from "./client-B5R_MNgP.js";
import { a as L, i as R, n as re, r as z } from "./taskIds-BlchWwUp.js";
import { a as B, n as V, t as ie } from "./bulkMutations-3wwPI3-H.js";
import { A as H, C as U, D as ae, E as oe, F as se, I as ce, L as le, M as W, N as G, O as ue, P as K, S as de, T as q, _ as J, a as fe, b as pe, c as me, d as he, f as ge, g as _e, h as ve, i as Y, j as ye, k as be, l as xe, m as Se, n as Ce, o as we, p as Te, r as X, s as Ee, t as De, u as Oe, v as ke, w as Ae, x as je, y as Me } from "./StepEvidence-DXyLTI1s.js";
import { n as Ne } from "./time-DOD6oyhP.js";
import { n as Pe, r as Fe, t as Ie } from "./ListFilterSummary-DwGug9cc.js";
import { n as Le, t as Re } from "./ColumnResizer-XOclQup1.js";
import { t as ze } from "./TableState-CxHYH8ID.js";
import { t as Be } from "./ListResult-JHNNs3JY.js";
import { t as Ve } from "./errorLabels-DD_9Zgl1.js";
import { t as He } from "./ListPagination-CSFkV2Gz.js";
import { t as Ue } from "./ListToolbar-B8ViQxj1.js";
// src/api/tasks.ts
var We = (e, t = {}) => I(e, t, z);
function Ge() {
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
function Ke(e) {
	return new URLSearchParams(Object.entries(e).filter(([, e]) => e !== void 0 && e !== "").map(([e, t]) => [e, String(t)])).toString();
}
async function qe(e, t, n) {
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
		let e = await We(t, {
			method: "POST",
			headers: {
				"Idempotency-Key": i,
				...n ? { "Content-Type": "application/json" } : {}
			},
			...n ? { body: Je(t, n) } : {}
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
function Je(e, t) {
	if (e !== "/api/operations/bulk") return JSON.stringify(t);
	let { task_ids: n, ...r } = t;
	if (!Array.isArray(n)) return JSON.stringify(t);
	let i = JSON.stringify(r).slice(0, -1);
	return `${i}${i.length > 1 ? "," : ""}"task_ids":[${n.map((e) => String(L(e))).join(",")}]}`;
}
async function Ye(e, t = {}) {
	let n = await B((t, n) => n?.method === "POST" ? V(t, {
		...n,
		body: Je(t, {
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
var Xe = {
	list: (e, t) => We(`/api/operations?${Ke(e)}`, { signal: t }),
	detail: (e, t) => We(`/api/operations/${L(e)}?include_events=0`, { signal: t }),
	progress: (e, t, n) => We(`/api/operations/${L(e)}/runs/${L(t)}/progress`, { signal: n }),
	events: (e, t, n = {}, r) => We(`/api/operations/${L(e)}/runs/${L(t)}/events?${Ke({
		limit: 500,
		...n
	})}`, { signal: r }),
	logs: (e, t, n = {}, r) => We(`/api/operations/${L(e)}/runs/${L(t)}/logs?${Ke({
		limit: 500,
		...n
	})}`, { signal: r }),
	action: (e, t) => t === "retry" ? qe(`retry:${L(e)}`, `/api/operations/${L(e)}/retry`) : We(`/api/operations/${L(e)}/${t}`, { method: "POST" }),
	bulk: (e, t, n) => e === "terminate" ? Ye(t, n) : e === "retry" ? qe("bulk:retry", "/api/operations/bulk", {
		action: e,
		task_ids: t
	}) : We("/api/operations/bulk", {
		method: "POST",
		headers: { "Content-Type": "application/json" },
		body: Je("/api/operations/bulk", {
			action: e,
			task_ids: t
		})
	})
}, Ze = (e) => e instanceof Error ? e.message : "读取失败，请重试";
function Qe(e = Xe, t = () => {}) {
	let n = v(!1), r = v(!0), i = v(null), a = v(null), o = k(null), s = k(null), c = k([]), l = k([]), u = v("events"), d = v(null), p = v(""), m = v(""), h = v(""), g = v(""), _ = v(!1), y = v(!1), b = v(!1), x = v(null), S = v(null), C = v("tail"), ee = v("tail"), w = v(!1), T = v(!1), E = v(!1), O = v(!1), A = v(!0), te = D(() => o.value?.runs || []), j = D(() => te.value.find((e) => R(e.id, a.value))), M = 0, N = 0, P = 0, F = 0, I = !1, ne = !1, z = !1, B = !1, V = null, ie = null, H = null, U = null, ae = null, oe, se = new AbortController(), ce = !1;
	function le() {
		oe !== void 0 && clearTimeout(oe), oe = void 0;
	}
	function W() {
		M += 1, se.abort(), se = new AbortController(), ae = null, I = ne = !1, z = B = !1, V = ie = null, _.value = y.value = b.value = !1, le();
	}
	let G = (e) => e === M && n.value, ue = () => n.value && r.value && !!i.value;
	function K() {
		le(), ue() && (!o.value || ye(o.value)) && (oe = setTimeout(() => void me(!0), 2e3));
	}
	function de() {
		N += 1, P += 1, I = ne = !1, z = B = !1, V = ie = null, H = U = null, y.value = b.value = !1, s.value = null, m.value = h.value = g.value = "", c.value = [], l.value = [], x.value = S.value = null, w.value = T.value = E.value = O.value = !1, C.value = ee.value = "tail", A.value = !0;
	}
	function q(t = "incremental", n = !1) {
		if (!ue() || !a.value || !i.value) return;
		if (t === "incremental" && I) return z ? (n || (y.value = !0), V || Promise.resolve()) : void 0;
		if (t === "incremental" && C.value === "start" && T.value || t === "next" && !T.value) return;
		let r = M, o = ++N, s = t === "tail" || t === "start" || x.value === null, l = {
			limit: 500,
			...t === "start" ? { after_id: 0 } : t !== "tail" && x.value !== null ? { after_id: x.value } : {}
		};
		return I = !0, z = n, n || (y.value = !0), V = (async () => {
			try {
				let n = await e.events(i.value, a.value, l, se.signal);
				if (!G(r) || o !== N) return;
				c.value = s ? n.items : Te(c.value, n.items), x.value = n.next_after_id, H = a.value, (t === "tail" || t === "start") && (C.value = t), s && C.value === "tail" ? (w.value = n.has_more, T.value = !1) : (T.value = n.has_more, C.value === "start" && (w.value = !1)), h.value = "";
			} catch (e) {
				G(r) && o === N && (h.value = Ze(e));
			} finally {
				G(r) && o === N && (I = !1, z = !1, V = null, y.value = !1);
			}
		})(), V;
	}
	function J(t = "incremental", n = !1) {
		if (!ue() || !a.value || !i.value) return;
		if (t === "incremental" && ne) return B ? (n || (b.value = !0), ie || Promise.resolve()) : void 0;
		if (t === "incremental" && ee.value === "start" && O.value || t === "next" && !O.value) return;
		let r = M, o = ++P, s = t === "tail" || t === "start" || S.value === null, c = {
			limit: 500,
			...t === "start" ? { cursor: 0 } : t !== "tail" && S.value !== null ? { cursor: S.value } : {}
		};
		return ne = !0, B = n, n || (b.value = !0), ie = (async () => {
			try {
				let n = await e.logs(i.value, a.value, c, se.signal);
				if (!G(r) || o !== P) return;
				l.value = s ? n.items : [...l.value, ...n.items], S.value = n.next_cursor, U = a.value, (t === "tail" || t === "start") && (ee.value = t), O.value = n.has_more, E.value = ee.value === "tail" && n.available, A.value = n.available, g.value = "";
			} catch (e) {
				G(r) && o === P && (g.value = Ze(e));
			} finally {
				G(r) && o === P && (ne = !1, B = !1, ie = null, b.value = !1);
			}
		})(), ie;
	}
	async function fe(t) {
		if (i.value && a.value) try {
			let n = await e.progress(i.value, a.value, se.signal);
			if (!G(t)) return;
			s.value = n.progress, m.value = "";
		} catch (e) {
			G(t) && (m.value = Ze(e));
		}
	}
	function pe() {
		return me(!1);
	}
	function me(e) {
		if (!ue() || !i.value) return Promise.resolve();
		if (e && o.value || (_.value = !0), ae) return ae;
		let t = M, n = ++F;
		return ae = he(t, n, e).finally(() => {
			G(t) && n === F && (ae = null, _.value = !1, K());
		}), ae;
	}
	async function he(n, r, s) {
		if (i.value) {
			le();
			try {
				let c = await e.detail(i.value, se.signal);
				if (!G(n) || r !== F) return;
				o.value = c.task;
				let l = c.task.runs || [];
				if (a.value && !l.some((e) => R(e.id, a.value))) {
					de(), p.value = `所选运行 #${a.value} 不存在或已不可用，请选择其他运行。`;
					return;
				}
				let d = a.value || c.task.last_run_id || l.at(-1)?.id || null, f = l.some((e) => R(e.id, d)) ? d : l.at(-1)?.id || null;
				if (f !== a.value && (de(), a.value = f), p.value = "", a.value) {
					let e = s && R(H, a.value), t = s && R(U, a.value);
					await Promise.allSettled([
						fe(n),
						q("incremental", e),
						...u.value === "logs" ? [J("incremental", t)] : []
					]);
				}
				if (!G(n)) return;
				!ye(c.task) && !ce && (ce = !0, t());
			} catch (e) {
				G(n) && (p.value = Ze(e));
			}
		}
	}
	function ge(e, t, r) {
		return W(), n.value = !0, i.value = L(e), a.value = re(t), o.value = null, p.value = "", u.value = "events", d.value = r || null, ce = !1, de(), pe();
	}
	function _e() {
		n.value = !1, W();
	}
	function ve(e) {
		if (e = L(e), !R(e, a.value)) return W(), a.value = e, d.value = null, de(), pe();
	}
	function Y(e) {
		if (u.value = e, e === "logs") return J();
	}
	function be(e) {
		r.value !== e && (r.value = e, e ? n.value && me(!0) : W());
	}
	return f(_e), {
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
		open: ge,
		close: _e,
		selectRun: ve,
		selectTab: Y,
		setVisible: be,
		refresh: pe,
		loadEvents: q,
		loadLogs: J
	};
}
// src/features/tasks/detail/TaskFailure.vue?vue&type=script&setup=true&lang.ts
var $e = {
	key: 0,
	class: "tc-progress-failure tc-task-failure"
}, et = { key: 0 }, tt = { key: 1 }, nt = {
	key: 2,
	class: "tc-failure-secondary"
}, rt = { key: 3 }, it = { key: 0 }, at = { key: 1 }, ot = { key: 2 }, st = /* @__PURE__ */ t({
	__name: "TaskFailure",
	props: {
		failure: {},
		execution: {},
		status: {}
	},
	setup(e) {
		let t = e, r = D(() => !!(t.execution?.error_message || t.execution?.error_info)), i = D(() => (t.failure?.country_failures || []).filter((e) => U(e.country).trim())), a = D(() => {
			let e = t.failure;
			return e ? i.value.length && !e.error_info?.auto_refresh_at_failed ? `${i.value.length} 个国家查询失败，展开查看具体原因` : Oe(e) : "";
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
			if (!i && !a && r && !s.includes(r) && r !== n) return W("stage", r);
			let o = e.label ? W("stage", e.label) || e.label : e.step_id ? W("stage", e.step_id) : "阶段记录缺失", c = i ? n && !s.includes(n) && n !== "refresh_token" ? n : r : n, l = c && !s.includes(c) && !(i && [
				"refresh_token",
				"plan_check",
				"plan_request",
				"extract_link",
				"extraction"
			].includes(c)) ? W("stage", c) : "";
			return l && l !== o ? `${o} · ${l}` : o;
		}), l = D(() => r.value ? ue(t.execution?.error_info, t.execution?.error_message) : ""), u = D(() => {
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
		return (t, s) => e.failure || r.value ? (n(), N("details", $e, [
			S("summary", null, [
				e.failure ? (n(), N("strong", et, b(j(xe)(e.failure) ? "历史失败位置" : "失败位置") + "：" + b(c.value), 1)) : (n(), N("strong", tt, "执行失败")),
				S("span", null, b(a.value || l.value), 1),
				e.failure && r.value && !u.value ? (n(), N("span", nt, "执行错误：" + b(l.value), 1)) : p("", !0),
				e.execution?.error_info?.display_code ? (n(), N("small", rt, b(e.execution.error_info.display_code), 1)) : p("", !0)
			]),
			i.value.length ? (n(), N("ul", it, [(n(!0), N(g, null, o(i.value, (e, t) => (n(), N("li", { key: t }, b(e.country) + "：" + b(e.summary || "诊断记录不完整"), 1))), 128))])) : p("", !0),
			e.failure?.event_id ? (n(), N("p", at, "关联事件 " + b(e.failure.event_id), 1)) : p("", !0),
			e.failure?.reconcile_required || ["request_unknown", "attention_required"].includes(j(U)(e.status)) ? (n(), N("p", ot, "原请求证据已保留")) : p("", !0),
			S("pre", null, b(JSON.stringify(d.value, null, 2)), 1)
		])) : p("", !0);
	}
}), ct = {
	key: 0,
	class: "tc-progress",
	"aria-label": "执行进度"
}, lt = { class: "tc-progress-heading" }, ut = ["data-step-count"], dt = [
	"aria-pressed",
	"title",
	"onClick"
], ft = { class: "tc-step-meta" }, pt = { key: 0 }, mt = {
	key: 0,
	class: "tc-step-deps"
}, ht = ["aria-label", "onClick"], gt = {
	key: 1,
	class: "tc-detail-muted"
}, _t = {
	key: 2,
	class: "tc-flow-relations"
}, vt = { class: "tc-flow-relations__count" }, yt = { class: "tc-flow-relations__panel" }, bt = { class: "tc-flow-relations__hint" }, xt = { class: "tc-flow-relations__grid" }, St = { class: "tc-flow-relation__head" }, Ct = { class: "tc-flow-relation__status" }, wt = {
	key: 3,
	class: "tc-child-tasks"
}, Tt = ["onClick"], Et = { id: "tc-step-title" }, Dt = { class: "tc-step-dialog-body" }, Ot = /* @__PURE__ */ t({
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
		let a = t, s = r, c = D(() => a.progress?.main_steps || []), u = D(() => we(a.progress?.main_steps)), d = D(() => {
			let e = u.value.length;
			return e <= 1 ? 1 : e === 2 ? 2 : e === 3 ? 3 : e === 4 ? 4 : e === 5 ? 5 : e === 6 ? 3 : e <= 8 ? 4 : 5;
		}), f = v(null), m = D(() => c.value.find((e) => Me(e) === f.value)), h = v(), y = null, C = D(() => J(a.progress?.outcome?.child_tasks).flatMap((e) => {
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
		})), w = D(() => {
			let e = Se(a.progress?.debug_pause);
			if (e.state === "paused") return `调试暂停 · 等待结束调试${e.paused_at ? ` · ${Ne(U(e.paused_at))}` : ""}`;
			let t = a.progress?.current;
			if (!t) return "执行阶段";
			let n = t, r = U(n.label || n.step_id), i = U(n.state).toLowerCase();
			if (i === "success" || i === "skipped") {
				let e = U(n.next_label);
				return e ? `当前：已完成${r} · 正在进入${e}` : `当前：已完成${r} · 正在进入下一阶段`;
			}
			let o = U(n.child_label);
			return `当前：${r || "执行中"}${o ? ` · ${o}` : ""}`;
		}), O = D(() => a.progress?.source === "legacy_derived" ? "历史记录还原" : a.progress?.source === "insufficient_evidence" ? "无细分阶段记录" : "按实际执行顺序与依赖排列");
		function k(e) {
			return [
				pe(e),
				fe(e),
				...Y(e),
				e.reason || e.message,
				"点击筛选事件和日志"
			].filter(Boolean).join(" · ");
		}
		function A(e) {
			return Me(e) === a.filter || !!(a.filter && e.raw_stages?.includes(a.filter));
		}
		async function te(t) {
			y = document.activeElement instanceof HTMLElement ? document.activeElement : null, f.value = Me(t), await e(), h.value?.open || h.value?.showModal();
		}
		function M() {
			h.value?.close(), f.value = null, y?.isConnected && y.focus({ preventScroll: !0 }), y = null;
		}
		function F(e) {
			let t = h.value?.querySelector(".tc-step-dialog-body");
			!t || e.ctrlKey || e.shiftKey || !e.deltaY || t.contains(e.target) || t.scrollHeight <= t.clientHeight || (e.preventDefault(), t.scrollTop += e.deltaY * (e.deltaMode === 1 ? 16 : e.deltaMode === 2 ? t.clientHeight : 1));
		}
		return i(() => [a.context, a.active], M), ee(() => h.value?.close()), (e, r) => t.progress ? (n(), N("section", ct, [
			S("div", lt, [S("strong", null, b(w.value), 1), S("small", null, b(O.value), 1)]),
			u.value.length ? (n(), N("ul", {
				key: 0,
				class: "tc-progress-track",
				"data-step-count": u.value.length,
				style: _({ "--tc-step-cols": String(d.value) }),
				"aria-label": "执行阶段，排列不代表固定顺序"
			}, [(n(!0), N(g, null, o(u.value, (e) => (n(), N("li", {
				key: j(Me)(e),
				class: E([
					"tc-step",
					`tc-step--${j(je)(e)}`,
					{ "tc-step--selected": A(e) }
				])
			}, [S("button", {
				type: "button",
				class: "tc-step-select",
				"aria-pressed": A(e),
				title: k(e),
				onClick: (t) => s("filter", A(e) ? null : j(Me)(e))
			}, [
				r[2] ||= S("span", {
					class: "tc-step-dot",
					"aria-hidden": "true"
				}, null, -1),
				S("strong", null, b(j(pe)(e)), 1),
				S("span", ft, [
					P(b(j(fe)(e)), 1),
					j(ke)(e) == null ? p("", !0) : (n(), N("small", pt, " · " + b(j(H)(j(ke)(e))), 1)),
					(n(!0), N(g, null, o(j(Y)(e), (e) => (n(), N("small", { key: e }, " · " + b(e), 1))), 128))
				]),
				j(X)(e, c.value).length ? (n(), N("span", mt, [(n(!0), N(g, null, o(j(X)(e, c.value), (e) => (n(), N("em", {
					key: e,
					class: "tc-step-dep-chip"
				}, b(e), 1))), 128))])) : p("", !0)
			], 8, dt), S("button", {
				type: "button",
				class: "tc-step-inspect",
				"aria-label": `查看${j(pe)(e)}的时间、阶段事件与子步骤`,
				title: "查看阶段关系与证据",
				"aria-haspopup": "dialog",
				onClick: (t) => te(e)
			}, [...r[3] ||= [S("svg", {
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
			})], -1)]], 8, ht)], 2))), 128))], 12, ut)) : (n(), N("p", gt, "此运行没有完整步骤快照，可继续查看事件、日志和诊断资源。")),
			c.value.length ? (n(), N("details", _t, [S("summary", null, [r[4] ||= S("span", { class: "tc-flow-relations__title" }, "依赖与完整阶段记录", -1), S("span", vt, b(c.value.length) + " 个阶段", 1)]), S("div", yt, [S("p", bt, b(t.progress.structure?.parallelism === "explicit" ? "并行分组来自执行记录；依赖关系单独显示。" : "已记录的阶段按首次出现时间排列；未记录的并行关系不作推断。"), 1), S("div", xt, [(n(!0), N(g, null, o(c.value, (e) => (n(), N("div", {
				key: j(Me)(e),
				class: "tc-flow-relation"
			}, [S("div", St, [S("strong", null, b(j(pe)(e)), 1), S("span", Ct, b(j(fe)(e)), 1)]), l(Ce, {
				step: e,
				siblings: c.value
			}, null, 8, ["step", "siblings"])]))), 128))])])])) : p("", !0),
			l(st, {
				failure: t.progress.failure,
				execution: t.execution,
				status: t.progress.outcome.status
			}, null, 8, [
				"failure",
				"execution",
				"status"
			]),
			C.value.length ? (n(), N("div", wt, [r[5] ||= S("strong", null, "独立子任务", -1), (n(!0), N(g, null, o(C.value, (e) => (n(), N("button", {
				key: e.task_id,
				type: "button",
				onClick: (t) => s("child", e.task_id, e.run_id)
			}, b(j(W)("task_type", j(U)(e.task_type))) + " #" + b(e.task_id) + " · " + b(j(_e)(e.status)), 9, Tt))), 128))])) : p("", !0),
			S("dialog", {
				ref_key: "inspector",
				ref: h,
				class: "tc-step-dialog",
				"aria-labelledby": "tc-step-title",
				onCancel: T(M, ["prevent"]),
				onClose: r[0] ||= (e) => f.value = null,
				onWheel: T(F, ["stop"]),
				onClick: r[1] ||= (e) => {
					e.target === h.value && M();
				}
			}, [S("header", null, [S("h3", Et, b(m.value ? j(pe)(m.value) : "步骤详情"), 1), S("button", {
				type: "button",
				autofocus: "",
				onClick: M
			}, "关闭")]), S("div", Dt, [m.value ? (n(), x(De, {
				key: 0,
				step: m.value,
				siblings: c.value
			}, null, 8, ["step", "siblings"])) : p("", !0)])], 544)
		])) : p("", !0);
	}
}), kt = { class: "tc-detail-header" }, At = { id: "tc-detail-title" }, jt = { key: 0 }, Mt = ["title"], Nt = {
	key: 1,
	class: "tc-detail-run"
}, Pt = ["value", "disabled"], Ft = ["value"], It = {
	key: 1,
	value: ""
}, Lt = ["value"], Rt = { class: "tc-detail-header-actions" }, zt = ["disabled"], Bt = {
	key: 0,
	class: "tc-detail-error",
	role: "alert"
}, Vt = { key: 0 }, Ht = ["disabled"], Ut = {
	key: 1,
	class: "tc-detail-empty",
	role: "status"
}, Wt = {
	key: 0,
	class: "tc-detail-notice"
}, Gt = {
	key: 1,
	class: "tc-detail-notice"
}, Kt = {
	key: 3,
	class: "tc-detail-error",
	role: "status"
}, qt = { class: "tc-detail-view-toolbar" }, Jt = [
	"id",
	"data-detail-tab",
	"aria-selected",
	"aria-controls",
	"tabindex",
	"onClick"
], Yt = {
	key: 0,
	class: "tc-detail-read-toolbar"
}, Xt = ["aria-pressed", "disabled"], Zt = ["aria-pressed", "disabled"], Qt = {
	id: "tc-detail-panel-events",
	role: "tabpanel",
	"aria-labelledby": "tc-detail-tab-events",
	tabindex: "0"
}, $t = {
	key: 0,
	class: "tc-detail-error",
	role: "alert"
}, en = ["disabled"], tn = {
	key: 1,
	class: "tc-detail-notice"
}, nn = {
	key: 2,
	class: "tc-detail-empty",
	role: "status"
}, rn = { class: "tc-event-meta" }, an = ["data-level"], on = { class: "tc-event-stage" }, sn = {
	key: 0,
	class: "tc-event-step"
}, cn = ["data-state"], ln = { class: "tc-event-id" }, un = {
	key: 0,
	class: "tc-technical"
}, dn = ["disabled"], fn = {
	id: "tc-detail-panel-logs",
	role: "tabpanel",
	"aria-labelledby": "tc-detail-tab-logs",
	tabindex: "0"
}, pn = {
	key: 0,
	class: "tc-detail-error",
	role: "alert"
}, mn = ["disabled"], hn = {
	key: 1,
	class: "tc-detail-notice"
}, gn = {
	key: 2,
	class: "tc-detail-empty",
	role: "status"
}, _n = ["data-level"], vn = { class: "tc-event-meta" }, yn = ["data-level"], bn = { class: "tc-log-stage" }, xn = {
	key: 0,
	class: "tc-technical"
}, Sn = ["disabled"], Cn = {
	id: "tc-detail-panel-artifacts",
	role: "tabpanel",
	"aria-labelledby": "tc-detail-tab-artifacts",
	tabindex: "0"
}, wn = {
	key: 0,
	class: "tc-artifact"
}, Tn = { key: 0 }, En = { class: "tc-artifact-links" }, Dn = ["href"], On = ["href"], kn = ["href"], An = {
	key: 1,
	class: "tc-detail-empty"
}, jn = {
	key: 2,
	class: "tc-technical"
}, Mn = { class: "tc-detail-footer" }, Nn = {
	key: 1,
	role: "status"
}, Pn = /* @__PURE__ */ t({
	__name: "TaskDetail",
	emits: ["close", "refresh"],
	setup(t, { expose: r, emit: c }) {
		let u = c, d = Qe(void 0, () => u("refresh")), { opened: f, taskId: m, runId: h, task: _, runs: C, selectedRun: w, progress: O, events: k, logs: A, tab: M, stepFilter: F, error: I, progressError: ne, eventsError: L, logsError: re, loading: z, eventsLoading: B, logsLoading: V, eventsMode: ie, logsMode: ae, eventsEarlier: oe, eventsMore: se, logsEarlier: le, logsMore: G, logsAvailable: ue } = d, K = v(), q = v(), J = v(0), fe = Intl.DateTimeFormat().resolvedOptions().timeZone, Y = [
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
		], ye = D(() => O.value?.main_steps || []), be = D(() => ye.value.find((e) => Me(e) === F.value || !!(F.value && e.raw_stages?.includes(F.value)))), xe = D(() => ve(k.value.filter((e) => he(e, F.value, ye.value)))), Ce = D(() => A.value.filter((e) => he(e, F.value, ye.value, !0))), we = D(() => xe.value.map((e) => {
			let t = me(e), n = ge(e.detail);
			return {
				event: e,
				state: t,
				timestamp: Ne(e.created_at),
				stageLabel: e.stage_label || W("stage", e.stage),
				association: Ie(e),
				stateLabel: t ? _e(t) : "记录",
				detailJson: n ? JSON.stringify(n, null, 2) : null
			};
		})), Te = D(() => Ce.value.map((e) => {
			let t = ge(e.fields);
			return {
				item: e,
				timestamp: e.ts ? Ne(e.ts) : "时间缺失",
				detailJson: t ? JSON.stringify(t, null, 2) : null
			};
		})), X = D(() => h.value ? w.value : _.value), De = D(() => _.value?.email_snapshot || _.value?.email || (_.value?.account_id ? `账号 #${_.value.account_id}` : _.value?.target_id || "执行记录与诊断")), Oe = D(() => (_.value?.resources || []).filter((e) => !h.value || R(e.run_id, h.value))), ke = D(() => w.value?.debug_artifacts), je = D(() => Se(w.value?.debug_pause || O.value?.debug_pause)), Pe = null, Fe = !1;
		function Ie(e) {
			let t = Se(e.detail), n = U(e.main_step_id || t.main_step_id), r = U(e.raw_stage || t.raw_stage || e.stage), i = ye.value.filter((e) => n ? Me(e) === n : e.raw_stages?.includes(r));
			if (i.length !== 1) {
				let t = U(e.event_id || e.id);
				if (t) {
					let e = ye.value.filter((e) => de(e.event_ids).includes(t));
					e.length === 1 && (i = e);
				}
			}
			if (i.length !== 1 && (r === "nested_live_check" || (r === "remote_request" || r === "reconcile") && U(t.action) === "token_refresh")) {
				let e = ye.value.find((e) => Me(e) === "refresh_token") || ye.value.find((e) => Me(e) === "access_token") || ye.value.find((e) => Me(e) === "authenticate");
				if (e) return pe(e);
			}
			return i.length !== 1 && (r === "queued" || U(e.event_type).startsWith("run.")) ? "运行状态" : i.length === 1 ? pe(i[0]) : "未关联步骤";
		}
		function Le() {
			f.value && (d.close(), Pe?.isConnected && Pe.focus({ preventScroll: !0 }), Pe = null, u("close"));
		}
		function Re() {
			K.value?.close(), Le();
		}
		async function ze(t, n, r) {
			f.value || (Pe = document.activeElement instanceof HTMLElement ? document.activeElement : null), J.value = 0, d.setVisible(!document.hidden);
			let i = d.open(t, n, r);
			return await e(), !K.value?.open && f.value && K.value?.showModal(), i;
		}
		function Be(e) {
			d.setVisible(e);
		}
		function Ve() {
			Be(!document.hidden);
		}
		function He(e) {
			J.value = 0, d.selectRun(e.target.value);
		}
		async function Ue(t) {
			J.value = 0, await d.selectTab(t), await e(), q.value && (q.value.scrollTop = 0);
		}
		function We(e) {
			if (![
				"ArrowLeft",
				"ArrowRight",
				"Home",
				"End"
			].includes(e.key)) return;
			let t = Y.findIndex((e) => e.id === M.value), n = e.key === "Home" ? 0 : e.key === "End" ? Y.length - 1 : (t + (e.key === "ArrowRight" ? 1 : -1) + Y.length) % Y.length;
			e.preventDefault(), Ue(Y[n].id), e.currentTarget.querySelector(`[data-detail-tab="${Y[n].id}"]`)?.focus();
		}
		async function Ge(t) {
			Fe = !0, M.value === "events" ? await d.loadEvents(t) : await d.loadLogs(t), await e(), q.value && t !== "next" && (q.value.scrollTop = t === "tail" ? q.value.scrollHeight : 0), J.value = 0, Fe = !1;
		}
		function Ke() {
			q.value && (q.value.scrollTop = q.value.scrollHeight), J.value = 0;
		}
		function qe(e) {
			let t = q.value;
			K.value && K.value.scrollHeight > K.value.clientHeight + 1 || e.defaultPrevented || e.target instanceof Element && e.target.closest(".tc-step-dialog") || !t || e.ctrlKey || e.shiftKey || t.contains(e.target) || !e.deltaY || t.scrollHeight <= t.clientHeight || (e.preventDefault(), t.scrollTop += e.deltaY * (e.deltaMode === 1 ? 16 : e.deltaMode === 2 ? t.clientHeight : 1));
		}
		return i([k, A], async ([t, n], [r, i]) => {
			if (Fe) return;
			let a = q.value, o = !a || a.scrollTop + a.clientHeight >= a.scrollHeight - 40, s = M.value === "events" ? t.length - r.length : M.value === "logs" ? n.length - i.length : 0;
			s <= 0 || (await e(), o ? Ke() : J.value += s);
		}), i(F, () => {
			J.value = 0, q.value && (q.value.scrollTop = 0);
		}), s(() => {
			Ve(), document.addEventListener("visibilitychange", Ve);
		}), ee(() => {
			document.removeEventListener("visibilitychange", Ve), K.value?.close();
		}), r({
			open: ze,
			close: Re,
			setVisible: Be
		}), (e, t) => (n(), x(y, { to: "body" }, [S("dialog", {
			ref_key: "dialog",
			ref: K,
			class: "tc-detail-dialog",
			"aria-labelledby": "tc-detail-title",
			onCancel: T(Re, ["prevent"]),
			onClose: Le,
			onWheel: qe
		}, [
			S("header", kt, [
				S("h2", At, [P("任务 #" + b(j(m)) + " ", 1), j(_) ? (n(), N("span", jt, b(j(W)("task_type", j(_).task_type)), 1)) : p("", !0)]),
				S("span", {
					class: "tc-detail-target",
					title: String(De.value),
					tabindex: "0"
				}, b(De.value), 9, Mt),
				X.value ? (n(), N("div", {
					key: 0,
					class: E(["tc-detail-status", `tc-detail-status--${j(ce)(X.value.status)}`])
				}, [S("strong", null, b(j(W)("status", X.value.status)), 1), S("span", null, "耗时 " + b(j(H)(X.value.duration_ms)), 1)], 2)) : p("", !0),
				j(_) ? (n(), N("label", Nt, [t[10] ||= S("span", null, "运行", -1), S("select", {
					value: j(h) || "",
					"aria-label": "选择执行实例",
					disabled: j(C).length < 2 && (!j(h) || !!j(w)),
					onChange: He
				}, [j(h) && !j(w) ? (n(), N("option", {
					key: 0,
					value: j(h),
					disabled: ""
				}, "运行 #" + b(j(h)) + " 不可用", 9, Ft)) : j(C).length ? p("", !0) : (n(), N("option", It, "暂无运行")), (n(!0), N(g, null, o(j(C), (e) => (n(), N("option", {
					key: e.id,
					value: e.id
				}, "第 " + b(e.run_no || "—") + " 次 · " + b(j(W)("status", e.status)), 9, Lt))), 128))], 40, Pt)])) : p("", !0),
				S("div", Rt, [S("button", {
					type: "button",
					class: "ui-refresh-button",
					disabled: j(z),
					onClick: t[0] ||= (...e) => j(d).refresh && j(d).refresh(...e)
				}, b(j(z) ? "刷新中…" : "刷新"), 9, zt), S("button", {
					type: "button",
					autofocus: "",
					"aria-label": "关闭任务详情",
					onClick: Re
				}, "关闭")])
			]),
			j(I) ? (n(), N("div", Bt, [
				P("读取任务失败：" + b(j(I)), 1),
				j(_) ? (n(), N("span", Vt, "。保留上次已读取的记录。")) : p("", !0),
				S("button", {
					type: "button",
					disabled: j(z),
					onClick: t[1] ||= (...e) => j(d).refresh && j(d).refresh(...e)
				}, "重试", 8, Ht)
			])) : p("", !0),
			j(z) && !j(_) ? (n(), N("div", Ut, "正在读取任务详情…")) : p("", !0),
			j(_) ? (n(), N(g, { key: 2 }, [
				X.value?.status === "queued" ? (n(), N("p", Wt, b(j(Ae)(X.value)), 1)) : p("", !0),
				je.value.state === "paused" ? (n(), N("p", Gt, [t[11] ||= P("调试暂停，等待结束调试。", -1), je.value.hold_until ? (n(), N(g, { key: 0 }, [P("保留至 " + b(j(Ne)(je.value.hold_until)) + "。", 1)], 64)) : p("", !0)])) : p("", !0),
				j(O) ? p("", !0) : (n(), x(st, {
					key: 2,
					execution: X.value,
					status: X.value?.status
				}, null, 8, ["execution", "status"])),
				l(Ot, {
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
				j(ne) ? (n(), N("p", Kt, [P("进度读取失败：" + b(j(ne)), 1), j(O) ? (n(), N(g, { key: 0 }, [P("；保留上次快照")], 64)) : p("", !0)])) : p("", !0),
				S("div", qt, [
					S("div", {
						class: "tc-detail-tabs",
						role: "tablist",
						"aria-label": "任务详情视图",
						onKeydown: We
					}, [(n(), N(g, null, o(Y, (e) => S("button", {
						id: `tc-detail-tab-${e.id}`,
						key: e.id,
						type: "button",
						role: "tab",
						"data-detail-tab": e.id,
						"aria-selected": j(M) === e.id,
						"aria-controls": `tc-detail-panel-${e.id}`,
						tabindex: j(M) === e.id ? 0 : -1,
						onClick: (t) => Ue(e.id)
					}, b(e.label), 9, Jt)), 64))], 32),
					S("div", { class: E(["tc-detail-filter", { "is-active": !!j(F) }]) }, [S("span", null, [t[12] ||= P("当前查看：", -1), S("strong", null, b(be.value ? j(pe)(be.value) : j(F) || "全流程"), 1)]), j(F) ? (n(), N("button", {
						key: 0,
						type: "button",
						onClick: t[3] ||= (e) => F.value = null
					}, "清除步骤筛选")) : p("", !0)], 2),
					j(M) === "artifacts" ? p("", !0) : (n(), N("div", Yt, [S("button", {
						type: "button",
						"aria-pressed": (j(M) === "events" ? j(ie) : j(ae)) === "start",
						disabled: j(B) || j(V) || !j(h),
						onClick: t[4] ||= (e) => Ge("start")
					}, "从头加载", 8, Xt), S("button", {
						type: "button",
						"aria-pressed": (j(M) === "events" ? j(ie) : j(ae)) === "tail",
						disabled: j(B) || j(V) || !j(h),
						onClick: t[5] ||= (e) => Ge("tail")
					}, "最近记录", 8, Zt)]))
				]),
				S("div", {
					ref_key: "scroller",
					ref: q,
					class: "tc-detail-content"
				}, [
					a(S("section", Qt, [
						j(L) ? (n(), N("p", $t, [P("事件读取失败：" + b(j(L)), 1), S("button", {
							type: "button",
							disabled: j(B),
							onClick: t[6] ||= (e) => j(d).loadEvents()
						}, "重试", 8, en)])) : p("", !0),
						j(oe) ? (n(), N("p", tn, "当前展示最近记录；更早历史可通过“从头加载”读取。")) : p("", !0),
						xe.value.length ? p("", !0) : (n(), N("div", nn, b(j(B) ? "正在读取事件…" : j(F) ? "当前步骤暂无关联事件" : "此运行暂无事件"), 1)),
						(n(!0), N(g, null, o(we.value, (e) => (n(), N("article", {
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
							S("div", rn, [
								S("time", null, b(e.timestamp), 1),
								S("span", {
									class: "tc-event-level",
									"data-level": (e.event.level || "INFO").toUpperCase()
								}, b(e.event.level || "INFO"), 9, an),
								S("strong", on, b(e.stageLabel), 1),
								e.association ? (n(), N("span", sn, b(e.association), 1)) : p("", !0),
								S("span", {
									class: "tc-event-state",
									"data-state": e.state || "info"
								}, b(e.stateLabel), 9, cn),
								S("small", ln, "事件 " + b(e.event.event_id || e.event.id), 1)
							]),
							S("p", null, b(e.event.message || "—"), 1),
							e.detailJson ? (n(), N("details", un, [t[13] ||= S("summary", null, "技术详情", -1), S("pre", null, b(e.detailJson), 1)])) : p("", !0)
						], 2))), 128)),
						j(se) ? (n(), N("button", {
							key: 3,
							class: "tc-load-more",
							type: "button",
							disabled: j(B),
							onClick: t[7] ||= (e) => Ge("next")
						}, b(j(B) ? "正在读取…" : "继续加载后续事件"), 9, dn)) : p("", !0)
					], 512), [[te, j(M) === "events"]]),
					a(S("section", fn, [
						j(re) ? (n(), N("p", pn, [P("日志读取失败：" + b(j(re)), 1), S("button", {
							type: "button",
							disabled: j(V),
							onClick: t[8] ||= (e) => j(d).loadLogs()
						}, "重试", 8, mn)])) : p("", !0),
						j(le) ? (n(), N("p", hn, "正在查看文件尾部；“从头加载”将按顺序分页读取。")) : p("", !0),
						Ce.value.length ? p("", !0) : (n(), N("div", gn, b(j(V) ? "正在读取运行日志…" : j(ue) ? j(F) ? "当前步骤暂无关联运行日志" : "此运行暂无日志" : "当前 Run 暂无技术日志，历史任务可能只有事件时间线"), 1)),
						(n(!0), N(g, null, o(Te.value, (e, r) => (n(), N("article", {
							key: `${e.item.event_uuid || e.item.event_id || ""}:${e.item.ts}:${r}`,
							class: "tc-log-line",
							"data-level": (e.item.level || "INFO").toUpperCase()
						}, [
							S("div", vn, [
								S("time", null, b(e.timestamp), 1),
								S("strong", {
									class: "tc-log-level",
									"data-level": (e.item.level || "INFO").toUpperCase()
								}, b(e.item.level || "INFO"), 9, yn),
								S("span", bn, b(e.item.stage_label || e.item.stage || "未关联步骤"), 1)
							]),
							S("p", null, b(e.item.message), 1),
							e.detailJson ? (n(), N("details", xn, [t[14] ||= S("summary", null, "技术详情", -1), S("pre", null, b(e.detailJson), 1)])) : p("", !0)
						], 8, _n))), 128)),
						j(G) ? (n(), N("button", {
							key: 3,
							class: "tc-load-more",
							type: "button",
							disabled: j(V),
							onClick: t[9] ||= (e) => Ge("next")
						}, b(j(V) ? "正在读取…" : "继续加载后续日志"), 9, Sn)) : p("", !0)
					], 512), [[te, j(M) === "logs"]]),
					a(S("section", Cn, [
						ke.value?.available ? (n(), N("article", wn, [
							t[15] ||= S("h3", null, "Roxy 刷新调试", -1),
							S("p", null, b(ke.value.state === "recording" ? "正在抓包" : "诊断已保存") + " · 请求 " + b(j(Se)(ke.value.summary).request_count || 0) + " 条", 1),
							j(w)?.result_summary?.debug_browser_kept === !0 ? (n(), N("p", Tn, "失败窗口已保留，可在 Roxy 中查看。")) : p("", !0),
							S("div", En, [
								j(Ee)(ke.value.har_url) ? (n(), N("a", {
									key: 0,
									href: j(Ee)(ke.value.har_url),
									download: ""
								}, "下载 HAR", 8, Dn)) : p("", !0),
								j(Ee)(ke.value.page_state_url) ? (n(), N("a", {
									key: 1,
									href: j(Ee)(ke.value.page_state_url),
									download: ""
								}, "下载页面现场", 8, On)) : p("", !0),
								j(Ee)(ke.value.screenshot_url) ? (n(), N("a", {
									key: 2,
									href: j(Ee)(ke.value.screenshot_url),
									target: "_blank",
									rel: "noopener"
								}, "查看失败截图", 8, kn)) : p("", !0)
							])
						])) : p("", !0),
						(n(!0), N(g, null, o(Oe.value, (e, t) => (n(), N("article", {
							key: j(U)(e.id) || t,
							class: "tc-artifact"
						}, [
							S("h3", null, b(e.resource_type || "运行资源"), 1),
							S("p", null, b(e.provider || e.state || "—"), 1),
							S("small", null, b(j(Ne)(e.acquired_at || e.created_at)), 1)
						]))), 128)),
						!ke.value?.available && !Oe.value.length ? (n(), N("div", An, "当前 Run 没有诊断资源或产物")) : p("", !0),
						X.value?.result_summary ? (n(), N("details", jn, [t[16] ||= S("summary", null, "执行结果字段", -1), S("pre", null, b(JSON.stringify(X.value.result_summary, null, 2)), 1)])) : p("", !0)
					], 512), [[te, j(M) === "artifacts"]])
				], 512),
				S("footer", Mn, [S("small", null, "时间按浏览器时区显示 · " + b(j(fe)), 1), J.value && j(M) !== "artifacts" ? (n(), N("button", {
					key: 0,
					type: "button",
					onClick: Ke
				}, "有 " + b(J.value) + " 条新记录，回到底部", 1)) : j(z) || j(B) || j(V) ? (n(), N("small", Nn, "正在同步记录…")) : p("", !0)])
			], 64)) : p("", !0)
		], 544)]));
	}
}), Fn = [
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
function In(e, t) {
	let n = W("task_type", e);
	return n === e && t ? t : n;
}
function Ln(e, t = [], n = "") {
	let r = new Map(e.map((e) => [e.value, e])), i = /* @__PURE__ */ new Set([
		...Object.keys(G.task_type),
		...Object.keys(le),
		...r.keys(),
		...t
	]);
	i.delete("");
	let a = n.trim().toLowerCase(), o = new Set(Fn.flatMap((e) => e.types)), s = {
		key: "other",
		label: "其他类型",
		types: [...i].filter((e) => !o.has(e))
	};
	return [...Fn, s].map(({ key: e, label: t, types: n }) => ({
		key: e,
		label: t,
		options: n.filter((e) => i.has(e)).map((e) => {
			let t = r.get(e);
			return {
				value: e,
				label: In(e, t?.label),
				count: t?.count
			};
		}).filter((e) => `${t} ${e.label} ${e.value}`.toLowerCase().includes(a))
	})).filter((e) => e.options.length);
}
// src/features/tasks/filterDefinitions.ts
var Rn = [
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
function zn(e, t) {
	return e.fields.some((e) => !!t[e]);
}
function Bn(e, t, n) {
	if (e.kind === "date-range") {
		let e = t.created_from, n = t.created_to;
		return e && n ? `创建日期 ${e} 至 ${n}` : e ? `创建日期自 ${e}` : n ? `创建日期截至 ${n}` : "";
	}
	let r = t[e.fields[0]];
	if (!r || e.kind !== "select") return r;
	let i = e.group || "", a = n[i] || [];
	return e.key === "type" ? Vn(r).map((e) => In(e, a.find((t) => t.value === e)?.label)).join("、") : a.find((e) => e.value === r)?.label || r.split(",").map((e) => {
		let t = e.trim();
		return a.find((e) => e.value === t)?.label || W(i, t);
	}).join("、");
}
function Vn(e) {
	return [...new Set(e.split(",").map((e) => e.trim()).filter(Boolean))];
}
function Hn(e, t) {
	let n = { ...t };
	for (let t of e.fields) n[t] = "";
	return n;
}
// src/features/tasks/TaskTypeFilter.vue?vue&type=script&setup=true&lang.ts
var Un = {
	key: 0,
	class: "tc-type-categories",
	role: "group",
	"aria-label": "任务分类"
}, Wn = ["aria-pressed", "onClick"], Gn = ["aria-label"], Kn = { class: "tc-type-results" }, qn = {
	key: 0,
	role: "status"
}, Jn = ["aria-label"], Yn = { class: "tc-type-heading" }, Xn = ["onClick"], Zn = { class: "tc-type-options" }, Qn = ["title"], $n = ["value"], er = { class: "tc-filter-option-label" }, tr = {
	key: 0,
	class: "tc-filter-option-count"
}, nr = { class: "tc-filter-footer" }, rr = { role: "status" }, ir = ["disabled"], ar = /*#__PURE__*/ M(/* @__PURE__ */ t({
	__name: "TaskTypeFilter",
	props: {
		value: {},
		facets: {}
	},
	emits: ["apply"],
	setup(e, { emit: t }) {
		let r = e, s = t, c = D(() => Vn(r.value)), l = v([]), u = v(""), d = D(() => !u.value.trim()), f = D(() => Ln(r.facets, [...c.value, ...l.value], u.value)), m = v(""), h = D(() => f.value.find((e) => e.key === m.value) || f.value[0]), _ = D(() => d.value && h.value ? [h.value] : f.value);
		i(c, (e) => {
			l.value = [...e], m.value = Ln(r.facets, e).find((t) => t.options.some((t) => t.value === e[0]))?.key || "";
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
			S("div", { class: E(["tc-type-body", { "is-searching": !d.value }]) }, [d.value ? (n(), N("div", Un, [(n(!0), N(g, null, o(f.value, (e) => (n(), N("button", {
				key: e.key,
				type: "button",
				"aria-pressed": e.key === h.value?.key,
				onClick: (t) => m.value = e.key
			}, [P(b(e.label) + " ", 1), y(e.options) ? (n(), N("span", {
				key: 0,
				"aria-label": `已选 ${y(e.options)} 项`
			}, b(y(e.options)), 9, Gn)) : p("", !0)], 8, Wn))), 128))])) : p("", !0), S("div", Kn, [_.value.length ? p("", !0) : (n(), N("p", qn, "没有匹配的任务类型")), (n(!0), N(g, null, o(_.value, (e) => (n(), N("section", {
				key: e.key,
				"aria-label": e.label
			}, [S("div", Yn, [S("h3", null, b(e.label), 1), d.value ? (n(), N("button", {
				key: 0,
				class: "ui-link",
				type: "button",
				onClick: (t) => x(e.options)
			}, b(y(e.options) === e.options.length ? "取消全选本组" : "全选本组"), 9, Xn)) : p("", !0)]), S("div", Zn, [(n(!0), N(g, null, o(e.options, (e) => (n(), N("label", {
				key: e.value,
				class: "tc-filter-option",
				title: e.value
			}, [
				a(S("input", {
					"onUpdate:modelValue": t[1] ||= (e) => l.value = e,
					type: "checkbox",
					value: e.value
				}, null, 8, $n), [[C, l.value]]),
				S("span", er, b(e.label), 1),
				e.count == null ? p("", !0) : (n(), N("span", tr, b(e.count), 1))
			], 8, Qn))), 128))])], 8, Jn))), 128))])], 2),
			S("div", nr, [
				S("span", rr, b(l.value.length ? `已选 ${l.value.length} 种类型` : "全部类型"), 1),
				S("button", {
					type: "button",
					disabled: !l.value.length,
					onClick: t[2] ||= (e) => l.value = []
				}, "清空选择", 8, ir),
				t[4] ||= S("button", { type: "submit" }, "应用筛选", -1)
			])
		], 32));
	}
}), [["__scopeId", "data-v-760fb92d"]]), or = {
	key: 0,
	class: "tc-filter-field"
}, sr = ["for"], cr = [
	"id",
	"value",
	"inputmode",
	"placeholder"
], lr = ["aria-label"], ur = ["name", "checked"], dr = { class: "tc-filter-option-label" }, fr = [
	"name",
	"value",
	"checked",
	"onChange",
	"onClick"
], pr = { class: "tc-filter-option-label" }, mr = {
	key: 0,
	class: "tc-filter-option-count"
}, hr = {
	key: 2,
	class: "tc-filter-date-range"
}, gr = { class: "tc-filter-field" }, _r = ["for"], vr = ["id", "value"], yr = { class: "tc-filter-field" }, br = ["for"], xr = ["id", "value"], Sr = { class: "tc-filter-footer" }, Cr = ["disabled"], wr = /* @__PURE__ */ t({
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
				...Object.keys(G[e] || {}),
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
				text: e === "status" && d[t] || n.get(t)?.label || (t.includes(",") ? Bn(r.column, {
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
			i("update:modelValue", Hn(r.column, r.modelValue)), i("done");
		}
		return (t, r) => e.column.key === "type" ? (n(), x(ar, {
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
		}, [e.column.kind === "search" ? (n(), N("div", or, [S("label", { for: `${j(a)}-search` }, b(e.column.key === "task_id" ? "任务 ID" : e.column.label), 9, sr), S("input", {
			id: `${j(a)}-search`,
			value: c.value,
			type: "search",
			inputmode: e.column.key === "task_id" ? "numeric" : void 0,
			placeholder: e.column.placeholder,
			onInput: r[1] ||= (e) => m(s.value, e.target.value)
		}, null, 40, cr)])) : e.column.kind === "select" ? (n(), N("div", {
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
		}, null, 40, ur), S("span", dr, b(l[e.column.group || ""] || "全部"), 1)], 2), (n(!0), N(g, null, o(f.value, (e) => (n(), N("label", {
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
			}, null, 40, fr),
			S("span", pr, b(e.text), 1),
			e.count == null ? p("", !0) : (n(), N("span", mr, b(e.count), 1))
		], 2))), 128))], 8, lr)) : (n(), N("div", hr, [
			r[7] ||= S("p", { class: "tc-filter-hint" }, "按创建日期筛选任务。", -1),
			S("div", gr, [S("label", { for: `${j(a)}-from` }, "创建日期起", 8, _r), S("input", {
				id: `${j(a)}-from`,
				value: e.modelValue.created_from,
				type: "date",
				onInput: r[4] ||= (e) => m("created_from", e.target.value)
			}, null, 40, vr)]),
			S("div", yr, [S("label", { for: `${j(a)}-to` }, "创建日期止", 8, br), S("input", {
				id: `${j(a)}-to`,
				value: e.modelValue.created_to,
				type: "date",
				onInput: r[5] ||= (e) => m("created_to", e.target.value)
			}, null, 40, xr)])
		])), S("div", Sr, [S("button", {
			type: "button",
			class: "ui-link",
			disabled: !j(zn)(e.column, e.modelValue),
			onClick: _
		}, "清除此列", 8, Cr), r[8] ||= S("button", {
			type: "submit",
			class: "ui-button"
		}, "完成", -1)])], 32));
	}
}), Tr = { class: "tc-mobile-filters" }, Er = { class: "tc-filter-column-picker" }, Dr = ["value"], Or = /* @__PURE__ */ t({
	__name: "TaskFilters",
	props: {
		modelValue: {},
		facets: {},
		open: { type: Boolean }
	},
	emits: ["update:modelValue", "update:open"],
	setup(e, { emit: t }) {
		let i = e, s = t, c = v(Rn[0].key), u = D(() => Rn.find((e) => e.key === c.value)), d = D(() => Rn.filter((e) => zn(e, i.modelValue)).length);
		return (t, i) => (n(), N("div", Tr, [l(Fe, {
			label: "任务条件",
			wide: c.value === "type",
			"trigger-label": d.value ? `筛选（${d.value}）` : "筛选",
			active: d.value > 0,
			open: e.open,
			"onUpdate:open": i[3] ||= (e) => s("update:open", e)
		}, {
			default: r(() => [S("label", Er, [i[4] ||= P("筛选列", -1), a(S("select", { "onUpdate:modelValue": i[0] ||= (e) => c.value = e }, [(n(!0), N(g, null, o(j(Rn), (t) => (n(), N("option", {
				key: t.key,
				value: t.key
			}, b(t.label) + b(j(zn)(t, e.modelValue) ? " · 已筛选" : ""), 9, Dr))), 128))], 512), [[m, c.value]])]), (n(), x(wr, {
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
}), kr = /* @__PURE__ */ t({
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
			active: j(zn)(e.column, e.modelValue),
			summary: j(Bn)(e.column, e.modelValue, e.facets),
			open: e.open,
			"onUpdate:open": a[2] ||= (e) => i("update:open", e)
		}, {
			default: r(() => [l(wr, {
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
}), Ar = /* @__PURE__ */ new Set([
	"failed",
	"attention_required",
	"request_unknown",
	"manual_reconcile",
	"password_confirmation_pending"
]), jr = /* @__PURE__ */ new Set([
	"running",
	"waiting",
	"stopping",
	"cancelling",
	"settling"
]), Mr = /* @__PURE__ */ new Set([
	"cancelled",
	"stopped",
	"interrupted"
]), Nr = {
	email_verification_pending: "待验证或补全",
	credential_pending_confirmation: "凭证待核验"
};
function Pr(e, t, n) {
	let r = `${e === "status" ? "执行状态" : "目标状态"}：${W(e, t)}${t ? `（${t}）` : ""}`;
	return n && n !== t ? `${r} · 原始状态：${n}` : r;
}
function Fr(e) {
	return e.next_actions?.some((e) => e.action === "await_child") ? "等待子任务" : "等待中";
}
function Ir(e) {
	let t = String(e.status || ""), n = String(e.target_status || ""), r = {
		label: W("status", t),
		tone: ce(t),
		title: Pr("status", t, e.internal_status)
	};
	e.debug_pause ? (r.label = "已暂停", r.tone = "warning", r.secondary = "等待结束调试", r.title = `调试暂停 · ${r.title}`) : ["queued", "pending"].includes(t) ? (r.label = "排队中", r.tone = "warning", r.secondary = Ae(e) || void 0) : jr.has(t) ? (r.label = "进行中", t === "waiting" && (r.secondary = Ae(e) || Fr(e)), ["stopping", "cancelling"].includes(t) && (r.secondary = "停止中"), t === "settling" && (r.secondary = "收尾中")) : t === "success" ? r.label = "已完成" : t === "partial_success" ? r.label = "部分完成" : Ar.has(t) ? (r.label = "失败", r.tone = "danger") : Mr.has(t) && (r.label = "已停止");
	let i = !e.debug_pause && (Ar.has(n) && Ar.has(t) || n === "completed" && t === "success" || n === "in_progress" && jr.has(t) || n === "pending" && [
		"queued",
		"pending",
		"waiting"
	].includes(t) || n === "cancelled" && ["cancelled", "stopped"].includes(t));
	return {
		execution: r,
		target: !n || i ? null : {
			label: Nr[n] || W("target_status", n),
			tone: ce(n),
			title: Pr("target_status", n, e.internal_target_status)
		}
	};
}
// src/features/tasks/resultSummary.ts
var Z = (e, t = "neutral", n) => ({
	label: e,
	...n ? { secondary: n } : {},
	tone: t
}), Lr = (e) => Array.isArray(e) ? e.map(K) : [], Q = (e) => String(e || "").toLowerCase(), $ = /* @__PURE__ */ new Set([
	"unknown",
	"request_unknown",
	"attention_required",
	"manual_reconcile",
	"unconfirmed",
	"password_confirmation_pending",
	"credential_pending_confirmation"
]), Rr = /* @__PURE__ */ new Set([
	"failed",
	"error",
	"deactivated"
]);
function zr(e) {
	let t = e.error_info;
	if (!t) return !1;
	for (let e of ["cause_code", "code"]) {
		let n = Q(t[e]).trim();
		if (n) {
			if ($.has(n) || ["unknown.unclassified", "task.pending"].includes(n) || /(?:_receipt_missing|_failure_diagnostics_missing|_evidence_missing|_unconfirmed|_request_unknown|\.confirmation|\.safety)$/.test(n)) return !1;
			if (Ve({ [e]: n }) !== Ve()) return !0;
		}
	}
	return !1;
}
var Br = {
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
}, Vr = {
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
function Hr(e, t) {
	let n = K(e.result_summary), r = Q(e.status), i = Q(n.extraction_status), a = Q(n.payment_status);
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
	].includes(r) ? Z("提链成功", "warning", "后续已中断") : $.has(r) || $.has(Q(e.internal_status)) ? Z("提链成功", "warning", "后续待确认") : ["failed", "partial_success"].includes(r) ? Z("提链成功", "danger", "后续失败") : Z("提链成功", "success") : Rr.has(i) || zr(e) ? Z(t, "danger") : $.has(i) ? Z("提链待确认", "warning") : ["pending", "queued"].includes(i) ? Z("等待提链", "warning") : i === "running" ? Z("提链中", "active") : r === "cancelled" ? Z("已取消") : ["stopped", "interrupted"].includes(r) ? Z("执行已中断", "warning") : $.has(r) || $.has(Q(e.internal_status)) ? Z("提链待确认", "warning") : e.error_message || e.error_info || n.ok === !1 || r === "failed" ? Z(t, "danger") : n.ok === !0 ? Z("提链流程完成", "success") : Z("提链结果缺失", "warning");
}
function Ur(e, t) {
	let n = K(e.result_summary), r = Q(e.status), i = Array.isArray(n.plan_check_countries) && n.plan_check_countries.length === 0, a = i ? [] : Lr(n.plan_check_country_results).filter((e) => e.country), o = a.length ? a.filter((e) => e.status === "success").length : Number(n.country_success_count || 0), s = a.length ? a.filter((e) => ["failed", "cancelled"].includes(Q(e.status))).length : !i && Array.isArray(n.failed_countries) ? n.failed_countries.length : 0, c = a.length || (i ? 0 : Number(n.country_total_count || 0)), l = a.length ? a.flatMap((e) => {
		let t = e.status === "success", n = K(e.result);
		return !t && !e.last_success_at ? [] : Lr(n.account_promotions).map((e) => ({
			...e,
			stale: !t || e.stale === !0
		}));
	}) : Lr(n.account_promotions), u = l.some((e) => e.stale === !0) || a.some((e) => e.status !== "success" && e.last_success_at && Object.keys(K(e.result)).length > 0);
	if (s > 0 && o > 0 || !i && n.plan_check_partial === !0) return Z("部分失败", "warning", u ? "含历史数据" : void 0);
	if (c > 0 && s >= c) return u ? Z("查询失败", "danger", "含历史数据") : Z(t, "danger");
	if (zr(e)) return Z(t, "danger");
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
function Wr(e, t = "执行异常") {
	let n = K(e.result_summary), r = Q(e.status), i = e.task_type, a = t && [...t].length <= 10 ? t : "执行异常";
	if (e.debug_pause) return Z("调试已暂停", "warning");
	if (["queued", "pending"].includes(r)) {
		let t = e.admission_wait_reasons?.[0]?.code || e.admission_wait_reason || "";
		return Z(Br[String(t)] || "等待执行", "warning");
	}
	if (r === "waiting") {
		let t = e.admission_wait_reasons?.[0]?.code || e.admission_wait_reason || "";
		return Z(Br[String(t)] || Fr(e), "warning");
	}
	if (r === "running") return Z("执行中", "active");
	if (["stopping", "cancelling"].includes(r)) return Z("正在停止", "warning");
	if (r === "settling") return Z("正在收尾", "active");
	if (i === "extract_link") return Hr(e, a);
	if (i === "email_change" && n.email_change_confirmed === !0) return Z("邮箱已换绑", "success", K(n.post_change_live_check).accepted ? "刷新已排队" : "刷新待处理");
	if (i === "codex_retry" && n.ok === !0) {
		let e = Q(K(n.sub2api_sync).status);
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
	if (i === "plan_check") return Ur(e, a);
	if (r === "cancelled") return Z("已取消");
	if (["stopped", "interrupted"].includes(r)) return Z("执行已中断", "warning");
	if (zr(e)) return Z(a, "danger");
	if ($.has(r) || $.has(Q(e.internal_status)) || $.has(Q(n.status))) return Z("结果待确认", "warning");
	if (["deactivated", "account_deactivated"].includes(Q(e.target_status)) || r === "deactivated") return Z("账号已停用", "danger");
	let o = i === "sub2api_scan" || i === "c2a_scan";
	if (e.error_message || e.error_info || Rr.has(r) || !o && n.ok === !1) return Z(a, "danger");
	if (r === "partial_success") return Z("部分完成", "warning");
	if (o) return r === "success" ? Z(i === "c2a_scan" && n.continuation_only === !0 ? "接续检查完成" : Vr[i], "success") : Z("扫描未完成", "warning");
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
	return i === "deactivation_mail" && typeof n.detected == "boolean" ? Z(n.detected ? "发现封号邮件" : "未见封号邮件", n.detected ? "warning" : "neutral") : i === "live_check" && n.ok === !0 ? Z("账号正常", "success") : i === "token_refresh" && n.ok === !0 ? Z("令牌已刷新", "success") : i === "account_inspection_batch" && Number(n.failed_count) > 0 ? Z("巡检已完成", "warning", "存在失败") : r === "success" || n.ok === !0 ? Z(Vr[i] || "任务已完成", "success") : Z("结果未记录");
}
// src/features/tasks/TaskResultCell.vue
var Gr = /* @__PURE__ */ t({
	__name: "TaskResultCell",
	props: { task: {} },
	setup(e) {
		let t = e, i = D(() => Wr(t.task, Ve(t.task.error_info))), a = D(() => [...new Set([
			se(t.task),
			t.task.error_info?.display_code,
			t.task.error_info?.cause_display_code,
			t.task.error_info || t.task.error_message ? ue(t.task.error_info, t.task.error_message) : "",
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
}), Kr = ["aria-busy"], qr = [
	"checked",
	"indeterminate",
	"disabled"
], Jr = {
	"data-label": "选择",
	class: "ui-col-check"
}, Yr = [
	"checked",
	"aria-label",
	"onChange"
], Xr = { "data-label": "ID" }, Zr = ["onClick"], Qr = { "data-label": "类型" }, $r = { "data-label": "目标" }, ei = { key: 0 }, ti = {
	key: 1,
	class: "tc-muted-placeholder"
}, ni = {
	key: 1,
	class: "tc-muted-placeholder",
	"aria-label": "无目标"
}, ri = { "data-label": "执行状态" }, ii = ["title"], ai = ["title"], oi = { "data-label": "目标状态" }, si = ["title"], ci = {
	key: 1,
	class: "tc-cell-line tc-muted-placeholder",
	"aria-label": "无额外目标状态"
}, li = { "data-label": "批次 / 触发" }, ui = ["onClick"], di = { "data-label": "运行次数" }, fi = { "data-label": "当前步骤" }, pi = {
	"data-label": "创建 / 完成",
	class: "ui-time"
}, mi = { "data-label": "结果 / 错误" }, hi = { "data-label": "操作" }, gi = { class: "ui-row-actions tc-row-actions" }, _i = ["onClick"], vi = ["disabled", "onClick"], yi = ["disabled", "onClick"], bi = ["disabled", "onClick"], xi = /* @__PURE__ */ t({
	__name: "TaskTable",
	props: {
		items: {},
		selected: {},
		loading: { type: Boolean },
		error: {},
		busy: { type: Boolean },
		filters: { default: Ge },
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
			...Ir(e)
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
			return be(e) || e.current_stage_label || W("stage", e.current_stage);
		}
		function T(e) {
			return [
				e.current_stage_label || W("stage", e.current_stage),
				be(e),
				H(e.duration_ms)
			].filter(Boolean).join(" · ");
		}
		function O(e) {
			return String(e.bulk_batch_id || K(e.bulk_context).batch_id || "");
		}
		function k(e) {
			return String(e.bulk_round_id || K(e.bulk_context).round_id || "");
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
			}, null, 40, qr)) : (n(), N(g, { key: 1 }, [j(Rn)[r - 1] ? (n(), x(kr, {
				key: 0,
				column: j(Rn)[r - 1],
				"model-value": e.filters,
				facets: e.facets,
				open: e.openFilter === j(Rn)[r - 1].key,
				"onUpdate:modelValue": i[1] ||= (e) => s("update:filters", e),
				"onUpdate:open": (e) => s("update:openFilter", e ? j(Rn)[r - 1].key : null)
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
				S("td", Jr, [S("input", {
					type: "checkbox",
					checked: e.selected.has(t.id),
					"aria-label": `选择任务 #${t.id}`,
					onChange: (e) => s("select", t.id, e.target.checked)
				}, null, 40, Yr)]),
				S("td", Xr, [S("button", {
					type: "button",
					class: "ui-link tc-task-id",
					onClick: (e) => s("detail", t.id)
				}, "#" + b(t.id), 9, Zr)]),
				S("td", Qr, [l(Pe, { text: j(W)("task_type", t.task_type) }, null, 8, ["text"])]),
				S("td", $r, [C(t) || ee(t) ? (n(), x(Pe, {
					key: 0,
					text: C(t) || "—",
					secondary: ee(t) || void 0
				}, {
					default: r(() => [C(t) ? (n(), N("strong", ei, b(C(t)), 1)) : (n(), N("span", ti, "—"))]),
					_: 2
				}, 1032, ["text", "secondary"])) : (n(), N("span", ni, "—"))]),
				S("td", ri, [S("span", {
					class: E(["ui-badge tc-badge", `ui-badge--${i.tone}`]),
					title: i.title
				}, b(i.label), 11, ii), i.secondary ? (n(), N("span", {
					key: 0,
					class: "tc-subline tc-cell-line",
					title: i.secondary
				}, b(i.secondary), 9, ai)) : p("", !0)]),
				S("td", oi, [a ? (n(), N("span", {
					key: 0,
					class: E(["ui-badge tc-badge", `ui-badge--${a.tone}`]),
					title: a.title
				}, b(a.label), 11, si)) : (n(), N("span", ci, "—"))]),
				S("td", li, [l(Pe, {
					text: t.batch_title || t.batch_uuid || (O(t) ? "查看批次" : "单任务"),
					secondary: j(W)("trigger", t.trigger)
				}, {
					default: r(() => [O(t) ? (n(), N("button", {
						key: 0,
						type: "button",
						class: "ui-link",
						onClick: (e) => s("batch", O(t), k(t))
					}, b(t.batch_title || t.batch_uuid || "查看批次"), 9, ui)) : (n(), N(g, { key: 1 }, [P(b(t.batch_title || t.batch_uuid || "单任务"), 1)], 64))]),
					_: 2
				}, 1032, ["text", "secondary"])]),
				S("td", di, [l(Pe, {
					text: `${t.run_count || 0} 次`,
					secondary: `最近 #${t.last_run_no || "—"}`
				}, null, 8, ["text", "secondary"])]),
				S("td", fi, [l(Pe, {
					text: w(t),
					secondary: j(H)(t.duration_ms),
					title: T(t),
					tone: j(be)(t) ? "danger" : "neutral"
				}, null, 8, [
					"text",
					"secondary",
					"title",
					"tone"
				])]),
				S("td", pi, [l(Pe, {
					text: j(Ne)(t.created_at),
					secondary: j(Ne)(t.completed_at)
				}, null, 8, ["text", "secondary"])]),
				S("td", mi, [l(Gr, { task: t }, null, 8, ["task"])]),
				S("td", hi, [S("div", gi, [
					S("button", {
						type: "button",
						class: "ui-link",
						onClick: (e) => s("detail", t.id)
					}, "详情", 8, _i),
					j(q)(t) ? (n(), N("button", {
						key: 0,
						type: "button",
						class: "ui-link",
						disabled: e.busy,
						onClick: (e) => s("action", t, "retry")
					}, "重跑", 8, vi)) : p("", !0),
					j(oe)(t) ? (n(), N("button", {
						key: 1,
						type: "button",
						class: "ui-link ui-link--danger",
						disabled: e.busy,
						onClick: (e) => s("action", t, "terminate")
					}, b(t.status === "queued" ? "取消" : "终止"), 9, yi)) : p("", !0),
					j(ye)(t) ? p("", !0) : (n(), N("button", {
						key: 2,
						type: "button",
						class: "ui-link ui-link--danger",
						disabled: e.busy,
						onClick: (e) => s("action", t, "delete")
					}, "删除", 8, bi))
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
		], 4)], 8, Kr));
	}
});
// src/features/tasks/useTaskList.ts
function Si() {
	let t = c(Ge()), n = v(1), r = v(20), a = v(0), o = v([]), s = v({}), l = v(/* @__PURE__ */ new Set()), u = v(!1), d = v(""), p = v(!1), m = D(() => Math.max(1, Math.ceil(a.value / r.value))), h = 0, g = null, _, y, b = 0, x = 0, S = "", C = "", ee = "", w = !1, T = /* @__PURE__ */ new Set([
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
			let e = await Xe.list({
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
			...Ge(),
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
var Ci = {
	class: "tc-root",
	"aria-label": "统一任务中心"
}, wi = { class: "ui-list tc-workspace" }, Ti = {
	class: "ui-list-count tc-count",
	role: "status"
}, Ei = {
	class: "tc-target-search",
	role: "search"
}, Di = ["value", "onKeydown"], Oi = {
	key: 0,
	class: "tc-selection",
	role: "status"
}, ki = {
	key: 1,
	class: "tc-bulk-actions",
	role: "group",
	"aria-label": "选中任务批量操作"
}, Ai = ["disabled", "onClick"], ji = ["title"], Mi = ["disabled"], Ni = ["role"], Pi = { key: 1 }, Fi = /* @__PURE__ */ t({
	__name: "TaskCenter",
	emits: ["batch", "changed"],
	setup(t, { expose: s, emit: c }) {
		let u = c, f = Si(), { filters: m, page: _, size: y, pages: x, total: C, items: w, facets: O, selected: k, loading: A, error: M, visible: F } = f, I = v(null), ne = v(null), L = v(!1), R = v(""), re = v(""), z = v(null), B = v(null), V = v(m.target || ""), H;
		i(() => m.target, (e) => {
			clearTimeout(H), V.value = e || "";
		}), ee(() => clearTimeout(H)), i(z, (e) => {
			f.setFacetsVisible(e === "mobile" || Rn.some((t) => t.key === e && t.kind === "select"));
		});
		let U = D(() => Rn.filter((e) => zn(e, m))), oe = D(() => !!m.team_id), se = D(() => {
			let e = U.value.map((e) => {
				let t = `${e.label}：${Bn(e, m, O.value)}`, n = e.key === "type" ? Vn(m.type).length : 0;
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
		}), ce = v([]), le = D(() => w.value.filter((e) => k.value.has(e.id))), W = D(() => Object.fromEntries([
			"retry",
			"cancel",
			"terminate",
			"delete"
		].map((e) => [e, le.value.filter((t) => ae(t, e)).length]))), G = {
			retry: "重跑",
			cancel: "取消排队",
			terminate: "终止运行",
			delete: "删除"
		}, ue = Intl.DateTimeFormat().resolvedOptions().timeZone;
		function de(e) {
			Object.assign(m, e);
		}
		function q(e) {
			clearTimeout(H);
			let t = e.trim();
			t !== (m.target || "") && de({
				...m,
				target: t
			});
		}
		function J(e) {
			V.value = e, clearTimeout(H), H = setTimeout(() => q(e), 250);
		}
		function fe() {
			clearTimeout(H), V.value = "", q(""), B.value?.focus();
		}
		function pe(e) {
			if (e === "team_id") {
				de({
					...m,
					team_id: ""
				});
				return;
			}
			let t = Rn.find((t) => t.key === e);
			t && de(Hn(t, m));
		}
		function me() {
			m.team_id && window.TeamsPage?.navigate?.({
				view: "detail",
				team_id: m.team_id,
				section: "invitations"
			});
		}
		function he(e, t, n) {
			I.value?.open(e, t, n);
		}
		async function ge(t = {}) {
			t.filters && (t.taskId || I.value?.close?.(), f.applyFilters(t.filters)), t.taskId && (await e(), he(t.taskId, t.runId, t.stepId));
		}
		function _e(e) {
			e || (z.value = null), f.setVisible(e);
		}
		function ve() {
			I.value?.close();
		}
		async function Y(e = {}) {
			F.value && await f.refresh(e);
		}
		function be() {
			Y(), u("changed");
		}
		async function xe(e, t) {
			if (!L.value && !(t === "delete" && ye(e))) {
				if (t !== "retry") {
					let n = t === "delete" ? `确定删除任务 #${e.id}？\n\n任务会从任务中心隐藏，历史审计记录仍会保留。` : e.status === "queued" ? `确定取消排队中的任务 #${e.id}？` : `确定终止任务 #${e.id}？\n\n任务会立即收口，已发出的远端请求证据会保留。`;
					if (!window.confirm(n)) return;
				}
				L.value = !0, re.value = "", ce.value = [], R.value = "";
				try {
					let n = await Xe.action(e.id, t), r = K(n.data || n);
					R.value = t === "retry" ? r.round_id || r.bulk_round_id ? "重跑已受理，已创建所属批次的新轮次" : "任务已重新入队" : t === "delete" ? "任务已删除" : n.state === "cancelled" ? "任务已取消" : "任务已终止，原请求证据已保留", k.value.delete(e.id), await Y(), u("changed");
				} catch (e) {
					re.value = `${G[t]}失败：${e instanceof Error ? e.message : String(e)}`;
				} finally {
					L.value = !1;
				}
			}
		}
		async function Se(e) {
			if (L.value) return;
			let t = le.value.filter((t) => ae(t, e));
			if (!t.length) return;
			let n = e === "retry" ? "原任务记录和运行日志会保留，废号或无重跑来源的任务会跳过。" : e === "cancel" ? "只取消尚未开始的排队任务。" : e === "delete" ? "任务会从任务中心隐藏，历史审计记录仍会保留。" : "运行中的任务会立即收口，已发出的远端请求证据会保留。";
			if (window.confirm(`确定${G[e]}选中的 ${t.length} 个任务吗？\n\n${n}`)) {
				L.value = !0, re.value = "", R.value = "", ce.value = [];
				try {
					let n = t.map((e) => e.id), r = e === "terminate" ? await Xe.bulk(e, n, { onAccepted: (e) => {
						R.value = `终止请求已受理，正在等待结果（命令 ${e.command_id}）`;
					} }) : await Xe.bulk(e, n), i = Array.isArray(r.accepted) ? r.accepted : [];
					ce.value = (r.skipped || []).map((e) => ({
						id: e.task_id,
						message: e.error || e.message || "操作未接受"
					}));
					let a = Number(r.accepted_count ?? i.length);
					if (e === "cancel") {
						let e = i.filter((e) => e.state === "cancelled").length, t = i.filter((e) => e.state === "cancelling").length;
						R.value = `已取消 ${e} 个，取消中 ${t} 个${a - e - t > 0 ? `，已受理 ${a - e - t} 个` : ""}`;
					} else R.value = `已${G[e]} ${a} 个`;
					let o = new Set(i.map((e) => String(e.task_id)));
					k.value = new Set([...k.value].filter((e) => !o.has(String(e)))), ce.value.length && (R.value += `，跳过 ${ce.value.length} 个`), await Y(), u("changed");
				} catch (t) {
					re.value = t instanceof ie ? t.message : `${G[e]}失败：${t instanceof Error ? t.message : String(t)}`;
				} finally {
					L.value = !1;
				}
			}
		}
		return s({
			open: ge,
			refresh: Y,
			closeDetail: ve,
			setVisible: _e
		}), (e, t) => (n(), N(g, null, [a(S("section", Ci, [S("div", wi, [
			l(Ue, { filtered: U.value.length > 0 || oe.value }, {
				actions: r(() => [
					j(m).team_id ? (n(), N("button", {
						key: 0,
						type: "button",
						class: "ui-button",
						onClick: me
					}, "返回该 Team")) : p("", !0),
					l(Or, {
						"model-value": j(m),
						facets: j(O),
						open: z.value === "mobile",
						"onUpdate:modelValue": de,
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
						title: j(ue)
					}, "时间按 " + b(j(ue)) + " 显示", 9, ji),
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
					}, b(j(A) ? "刷新中…" : "刷新"), 9, Mi)
				]),
				default: r(() => [
					S("span", Ti, b(j(C).toLocaleString()) + " 个任务", 1),
					S("div", Ei, [S("input", {
						ref_key: "targetInput",
						ref: B,
						type: "search",
						value: V.value,
						placeholder: "搜索目标邮箱 / 账号...",
						"aria-label": "搜索任务目标",
						autocomplete: "off",
						onInput: t[0] ||= (e) => J(e.target.value),
						onKeydown: [t[1] ||= h(T((e) => q(V.value), ["prevent"]), ["enter"]), h(T(fe, ["prevent"]), ["esc"])]
					}, null, 40, Di), V.value ? (n(), N("button", {
						key: 0,
						type: "button",
						class: "tc-target-search__clear",
						"aria-label": "清空目标搜索",
						title: "清空目标搜索",
						onClick: fe
					}, "×")) : p("", !0)]),
					le.value.length ? (n(), N("span", Oi, "已选 " + b(le.value.length) + " 项", 1)) : p("", !0),
					le.value.length ? (n(), N("div", ki, [(n(), N(g, null, o([
						"retry",
						"cancel",
						"terminate",
						"delete"
					], (e) => S("button", {
						key: e,
						type: "button",
						class: E(["ui-button", { "ui-button--danger": e === "delete" || e === "terminate" }]),
						disabled: L.value || !W.value[e],
						onClick: (t) => Se(e)
					}, b(G[e]) + b(W.value[e] ? `（${W.value[e]}）` : ""), 11, Ai)), 64))])) : p("", !0),
					l(Ie, {
						items: se.value,
						onRemove: pe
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
				ce.value.length ? (n(), N("details", Pi, [t[12] ||= S("summary", null, "查看跳过原因", -1), S("ul", null, [(n(!0), N(g, null, o(ce.value, (e) => (n(), N("li", { key: e.id }, "#" + b(e.id) + "：" + b(e.message), 1))), 128))])])) : p("", !0)
			], 10, Ni)) : p("", !0),
			l(xi, {
				ref_key: "table",
				ref: ne,
				filters: j(m),
				facets: j(O),
				"open-filter": z.value,
				"onUpdate:openFilter": t[7] ||= (e) => z.value = e,
				"onUpdate:filters": de,
				items: j(w),
				selected: j(k),
				loading: j(A),
				error: j(M),
				busy: L.value,
				onSelect: j(f).toggle,
				onSelectPage: j(f).togglePage,
				onDetail: he,
				onAction: xe,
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
			l(He, {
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
		])], 512), [[te, j(F)]]), l(Pn, {
			ref_key: "detail",
			ref: I,
			onRefresh: be
		}, null, 512)], 64));
	}
});
// src/main.ts
function Ii(e, t = {}) {
	return O(Fi, t).mount(e);
}
export { Ii as mountTaskCenter };
