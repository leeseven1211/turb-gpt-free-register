import { $ as e, C as t, F as n, H as r, K as i, L as a, M as o, S as s, _ as c, a as l, d as u, dt as d, g as f, h as p, i as m, j as h, l as g, lt as _, m as v, mt as y, n as b, o as x, pt as S, s as C, tt as w, v as T, w as E, x as D } from "./_plugin-vue_export-helper-DEroNXrJ.js";
import { n as O, r as k } from "./client-B5R_MNgP.js";
import { t as A } from "./errorLabels-BBfo7YJe.js";
import { C as j, M as ee, S as M, T as N, V as P, a as F, b as I, c as L, g as R, n as z, r as B, s as V, t as H, v as te, x as U, y as W } from "./DiagnosticPanel-CCgEiDfn.js";
import { n as G, t as ne } from "./time-DOD6oyhP.js";
import { t as re } from "./useNativeDialog-DfoB6vAx.js";
import { a as K, r as ie } from "./taskIds-BlchWwUp.js";
import { t as ae } from "./toast-T1KNFB7d.js";
// src/features/registration/RegistrationProgress.vue?vue&type=script&setup=true&lang.ts
var q = { class: "registration-progress" }, J = {
	key: 1,
	class: "registration-stage-heading"
}, Y = { key: 0 }, X = [
	"title",
	"aria-pressed",
	"onClick"
], Z = { class: "registration-step-title" }, Q = {
	key: 0,
	class: "registration-step-mark",
	"aria-hidden": "true"
}, oe = {
	key: 1,
	class: "registration-step-mark",
	"aria-hidden": "true"
}, se = {
	key: 2,
	class: "registration-step-dot is-pulse",
	"aria-hidden": "true"
}, ce = {
	key: 3,
	class: "registration-step-dot is-warning",
	"aria-hidden": "true"
}, le = {
	key: 4,
	class: "registration-step-dot is-muted",
	"aria-hidden": "true"
}, ue = { class: "registration-step-name" }, de = { class: "registration-step-meta" }, fe = { class: "registration-step-state" }, pe = { "data-registration-step-duration": "" }, me = {
	key: 0,
	class: "registration-step-pause"
}, he = {
	key: 1,
	class: "registration-step-dep"
}, ge = ["aria-label", "onClick"], _e = ["data-tone"], ve = {
	class: "registration-stage-selected-info",
	"aria-live": "polite"
}, ye = { class: "registration-stage-selected-head" }, be = { class: "registration-stage-selected-state" }, xe = { key: 0 }, Se = { key: 1 }, Ce = { class: "registration-batch-actions registration-stage-selected-actions" }, we = ["aria-label"], Te = {
	key: 4,
	class: "registration-step-note"
}, Ee = {
	key: 5,
	class: "registration-relations-details"
}, De = { class: "registration-relations-list" }, Oe = { class: "registration-relations-head" }, ke = { class: "registration-relations-state" }, Ae = { class: "registration-dialog-title" }, je = ["data-tone"], Me = { class: "registration-dialog-body" }, Ne = {
	key: 0,
	class: "registration-dialog-pause"
}, Pe = /* @__PURE__ */ t({
	__name: "RegistrationProgress",
	props: {
		job: {},
		active: { type: Boolean },
		inline: { type: Boolean },
		focusFailure: { type: Boolean }
	},
	emits: ["log", "child"],
	setup(e, { emit: t }) {
		let r = e, i = t, o = v(() => r.job?.progress?.diagnostic_state ? r.job.progress : r.job), l = v(() => {
			let e = [
				r.job?.progress,
				r.job?.progress_snapshot,
				r.job?.progress_v2
			].find((e) => Array.isArray(e?.main_steps))?.main_steps || Object.entries(r.job?.progress_steps || {}).map(([e, t]) => ({
				id: e,
				...t
			}));
			return L(e.map((e, t) => ({
				...e,
				id: String(e.id || e.step_id || e.key || `step-${t + 1}`),
				label: e.label || e.name || e.id || e.step_id
			})));
		}), m = w(), h = w(), b = w(), x = v(() => {
			if (!r.inline) return;
			if (b.value) return l.value.find((e) => U(e) === b.value);
			if (!r.focusFailure) return;
			let e = String(R(r.job?.progress?.failure).step_id || "");
			return l.value.find((t) => U(t) === e) || l.value.find((e) => j(e) === "failed");
		});
		function C(e) {
			r.inline ? b.value = U(e) : i("log", U(e));
		}
		re(h, () => !!m.value && r.active, () => r.active);
		let E = (e) => ee(I(e)), D = v(() => {
			let e = l.value.length;
			return e <= 1 ? 1 : e === 2 ? 2 : e === 3 || e === 6 ? 3 : e === 4 || e === 7 || e === 8 ? 4 : 5;
		});
		function O(e) {
			let t = [];
			return e.depends_on?.length && t.push("前置：" + e.depends_on.map((e) => {
				let t = l.value.find((t) => t.id === e || U(t) === e);
				return t ? M(t) : e;
			}).join("、")), e.execution?.condition?.label && t.push("条件：" + e.execution.condition.label), e.execution?.parallel_group && t.push("并行：" + e.execution.parallel_group), t.join(" · ");
		}
		function k(e) {
			let t = h.value;
			if (!t || e.target !== t) return;
			let n = t.getBoundingClientRect();
			(e.clientX < n.left || e.clientX > n.right || e.clientY < n.top || e.clientY > n.bottom) && (m.value = void 0);
		}
		function A(e) {
			let t = R(e.debug_pause);
			return t.state === "paused" ? `调试暂停 · 等待结束调试${t.paused_at ? ` · 暂停于 ${G(t.paused_at)}` : " · 暂停时间未记录"}${t.hold_until ? ` · 保留至 ${G(t.hold_until)}` : ""}` : "";
		}
		function N(e) {
			let t = e.attempts || [], n = e.children || [], i = (e) => e.raw_stage_label || n.find((t) => t.id === e.raw_stage)?.label || e.raw_stage || "阶段", a = [...new Set(t.map(i))];
			return [
				`${M(e)} · ${V(e)}`,
				A(e),
				e.reason || e.message || "",
				`开始：${G(e.started_at)}`,
				`结束：${G(e.completed_at)}`,
				`耗时：${E(e)}`,
				a.length ? `已记录阶段：${a.join("、")}` : "",
				n.length ? `子步骤（${n.length}）` : "",
				...n.map((e) => `${M(e)} · ${V(e)} · ${E(e)}${e.reason || e.message ? `\n${e.reason || e.message}` : ""}`),
				t.length ? `阶段事件（${t.length} 条）` : "",
				...t.map((e, t) => `${t + 1}. ${i(e)} · ${te(e.display_status || e.state)}${e.created_at ? ` · ${G(e.created_at)}` : e.event_time_known === !1 ? " · 发生时间未记录" : ""}${e.message ? `\n${e.message}` : ""}`),
				r.inline ? "点击步骤查看阶段摘要" : "点击步骤查看对应日志"
			].filter(Boolean).join("\n");
		}
		return (t, r) => (n(), T("div", q, [
			["ready", "stale"].includes(o.value?.diagnostic_state) ? (n(), f(H, {
				key: 0,
				diagnostic: o.value.diagnostic,
				state: o.value.diagnostic_state,
				revision: o.value.diagnostic_revision,
				raw: e.job.error_message,
				onChild: r[0] ||= (e, t) => i("child", e, t)
			}, null, 8, [
				"diagnostic",
				"state",
				"revision",
				"raw"
			])) : c("", !0),
			l.value.length ? (n(), T("div", J, [e.inline ? (n(), T("h3", Y, "执行阶段")) : c("", !0), r[6] ||= p("p", { class: "registration-step-note" }, "按首次记录排列，不代表固定执行顺序", -1)])) : c("", !0),
			l.value.length ? (n(), T("ul", {
				key: 2,
				class: d(["registration-steps", `is-count-${l.value.length === 1 ? "1" : l.value.length === 2 ? "2" : "many"}`]),
				style: S({ "--reg-step-cols": D.value }),
				"aria-label": "注册执行阶段，排列不代表固定顺序"
			}, [(n(!0), T(u, null, a(l.value, (t) => (n(), T("li", {
				key: _(U)(t),
				class: d([`is-${_(j)(t)}`, { "is-inspected": x.value === t }])
			}, [p("button", {
				type: "button",
				title: N(t),
				"aria-pressed": e.inline ? x.value === t : void 0,
				onClick: (e) => C(t)
			}, [
				p("strong", Z, [_(j)(t) === "success" || _(j)(t) === "recovered" ? (n(), T("span", Q, "✓")) : [
					"failed",
					"request_unknown",
					"manual_reconcile",
					"password_confirmation_pending"
				].includes(_(j)(t)) ? (n(), T("span", oe, "!")) : [
					"running",
					"active",
					"queued",
					"waiting",
					"awaiting_confirmation"
				].includes(_(j)(t)) ? (n(), T("span", se)) : [
					"stopped",
					"interrupted",
					"debug_paused",
					"attention_required",
					"partial_success",
					"unconfirmed",
					"record_incomplete",
					"deferred"
				].includes(_(j)(t)) ? (n(), T("span", ce)) : (n(), T("span", le)), p("span", ue, y(_(M)(t)), 1)]),
				p("span", de, [p("small", fe, y(_(V)(t)), 1), p("small", pe, "耗时 " + y(E(t)), 1)]),
				(n(!0), T(u, null, a(_(F)(t), (e) => (n(), T("small", {
					key: e,
					class: "registration-step-marker"
				}, y(e), 1))), 128)),
				A(t) ? (n(), T("small", me, y(A(t)), 1)) : c("", !0),
				O(t) ? (n(), T("span", he, y(O(t)), 1)) : c("", !0)
			], 8, X), e.inline ? c("", !0) : (n(), T("button", {
				key: 0,
				type: "button",
				"aria-label": `查看${_(M)(t)}的关系与证据`,
				onClick: (e) => m.value = t
			}, "详情", 8, ge))], 2))), 128))], 6)) : c("", !0),
			x.value ? (n(), T("div", {
				key: 3,
				class: "registration-stage-selected",
				"data-tone": _(j)(x.value)
			}, [p("div", ve, [p("div", ye, [p("strong", null, y(_(M)(x.value)), 1), p("span", be, " · " + y(_(V)(x.value)), 1)]), x.value.reason || x.value.message ? (n(), T("p", xe, y(x.value.reason || x.value.message), 1)) : e.focusFailure && _(U)(x.value) === _(R)(e.job.progress?.failure).step_id && _(R)(e.job.progress?.failure).message ? (n(), T("p", Se, y(_(R)(e.job.progress?.failure).message), 1)) : c("", !0)]), p("div", Ce, [p("button", {
				type: "button",
				class: "registration-stage-btn-detail",
				"aria-label": `查看${_(M)(x.value)}的关系与证据`,
				onClick: r[1] ||= (e) => m.value = x.value
			}, "阶段详情", 8, we), p("button", {
				type: "button",
				class: "registration-stage-btn-log",
				onClick: r[2] ||= (e) => i("log", _(U)(x.value))
			}, "阶段日志")])], 8, _e)) : l.value.length ? c("", !0) : (n(), T("p", Te, "暂无阶段记录，可查看任务日志。")),
			l.value.length ? (n(), T("details", Ee, [r[7] ||= p("summary", null, "依赖与执行记录", -1), p("div", De, [(n(!0), T(u, null, a(l.value, (e) => (n(), T("div", {
				key: _(U)(e),
				class: "registration-relations-item"
			}, [p("div", Oe, [p("strong", null, y(_(M)(e)), 1), p("span", ke, y(_(V)(e)), 1)]), s(B, {
				step: e,
				siblings: l.value
			}, null, 8, ["step", "siblings"])]))), 128))])])) : c("", !0),
			p("dialog", {
				ref_key: "dialog",
				ref: h,
				class: "registration-dialog registration-step-dialog",
				"aria-label": "注册步骤关系与证据",
				onCancel: r[4] ||= g((e) => m.value = void 0, ["prevent"]),
				onClose: r[5] ||= (e) => m.value = void 0,
				onClick: k
			}, [p("header", null, [p("div", Ae, [p("h3", null, y(m.value ? _(M)(m.value) : "步骤详情"), 1), m.value ? (n(), T("span", {
				key: 0,
				class: "registration-dialog-pill",
				"data-tone": _(j)(m.value)
			}, y(_(V)(m.value)), 9, je)) : c("", !0)]), p("button", {
				type: "button",
				class: "ui-button registration-dialog-close",
				onClick: r[3] ||= (e) => m.value = void 0
			}, "关闭")]), p("div", Me, [m.value && A(m.value) ? (n(), T("p", Ne, y(A(m.value)), 1)) : c("", !0), m.value ? (n(), f(z, {
				key: 1,
				step: m.value,
				siblings: l.value
			}, null, 8, ["step", "siblings"])) : c("", !0)])], 544)
		]));
	}
}), Fe = ["aria-busy"], Ie = { class: "registration-batch-header" }, Le = { class: "registration-batch-title" }, Re = ["data-tone"], ze = {
	key: 1,
	class: "registration-hint"
}, Be = {
	key: 0,
	class: "registration-hint registration-batch-meta"
}, Ve = { key: 0 }, He = { key: 1 }, Ue = {
	key: 0,
	class: "registration-batch-actions"
}, We = ["value"], Ge = ["value"], Ke = ["disabled"], qe = ["disabled"], Je = ["disabled"], Ye = {
	key: 0,
	class: "registration-batch-notice",
	role: "alert"
}, Xe = {
	key: 1,
	class: "registration-batch-notice"
}, Ze = {
	class: "registration-batch-meter",
	"aria-hidden": "true"
}, Qe = ["data-tone"], $e = {
	class: "registration-batch-filters",
	role: "group",
	"aria-label": "按批次任务状态筛选"
}, et = [
	"data-batch-filter",
	"aria-pressed",
	"onClick"
], tt = ["data-tone"], nt = ["data-tone"], rt = { class: "registration-batch-row" }, it = { class: "registration-batch-identity" }, at = { class: "registration-batch-result" }, ot = ["data-tone"], st = { key: 0 }, ct = {
	key: 0,
	class: "registration-batch-timing"
}, lt = { key: 0 }, ut = { class: "registration-batch-dates" }, dt = { key: 0 }, ft = ["datetime", "title"], pt = { key: 1 }, mt = ["datetime", "title"], ht = { class: "registration-batch-actions registration-batch-row-actions" }, gt = [
	"aria-label",
	"aria-expanded",
	"aria-controls",
	"onClick"
], _t = ["aria-label", "onClick"], vt = ["disabled", "onClick"], yt = [
	"id",
	"hidden",
	"data-progress-state"
], bt = {
	key: 0,
	class: "registration-step-note",
	role: "alert"
}, xt = ["onClick"], St = {
	key: 1,
	class: "registration-step-note",
	role: "status"
}, Ct = { key: 0 }, wt = { class: "registration-diagnostic-code" }, Tt = { key: 1 }, Et = { class: "registration-attempt-head" }, Dt = {
	key: 0,
	class: "registration-diagnostic-code"
}, Ot = { key: 1 }, kt = { class: "registration-attempt-head" }, At = {
	key: 0,
	class: "registration-diagnostic-code"
}, jt = { key: 1 }, Mt = {
	key: 0,
	class: "registration-batch-notice"
}, Nt = {
	class: "registration-batch-footer registration-hint",
	"aria-live": "polite"
}, Pt = /* @__PURE__ */ t({
	__name: "RegistrationBatchPanel",
	props: {
		batch: {},
		batches: {},
		batchId: {},
		refreshGeneration: {},
		active: { type: Boolean },
		loading: { type: Boolean },
		error: {},
		actions: {},
		mutating: { type: Boolean },
		statusLabel: { type: Function },
		sourceLabel: { type: Function },
		driverLabel: { type: Function },
		readProgress: { type: Function }
	},
	emits: [
		"select",
		"refresh",
		"batchAction",
		"retry",
		"log",
		"child"
	],
	setup(e, { emit: t }) {
		let i = e, o = t, l = [
			{
				key: "all",
				label: "全部"
			},
			{
				key: "success",
				label: "成功"
			},
			{
				key: "failed",
				label: "失败"
			},
			{
				key: "running",
				label: "运行"
			},
			{
				key: "queued",
				label: "排队"
			},
			{
				key: "other",
				label: "其他"
			}
		], d = w("all"), f = w(null), m = w(!1), g = v(() => i.batch?.items || []), b = v(() => i.batch && !i.batches.some((e) => String(e.batch_id) === String(i.batch?.batch_id)) ? [i.batch, ...i.batches] : i.batches), x = (e) => e.display_status || e.status || "";
		function C(e) {
			let t = x(e);
			return t === "success" || t === "failed" ? t : ["running", "stopping"].includes(t) ? "running" : [
				"pending",
				"queued",
				"waiting"
			].includes(t) ? "queued" : "other";
		}
		let E = v(() => {
			let e = {
				all: g.value.length,
				success: 0,
				failed: 0,
				running: 0,
				queued: 0,
				other: 0
			};
			for (let t of g.value) e[C(t)]++;
			return e;
		}), k = v(() => l.filter((e) => e.key !== "other" || E.value.other || d.value === "other")), j = v(() => d.value === "all" ? g.value : g.value.filter((e) => C(e) === d.value)), M = v(() => j.value.find((e) => String(e.id) === f.value)), F = w(), I = w(""), L, z = v(() => {
			let e = E.value;
			return e.all ? e.running ? {
				label: "运行中",
				tone: "running"
			} : e.queued ? {
				label: "排队中",
				tone: "queued"
			} : e.failed ? {
				label: e.failed === e.all ? "失败" : "部分失败",
				tone: "failed"
			} : e.success === e.all ? {
				label: "已完成",
				tone: "success"
			} : {
				label: "已结束",
				tone: "other"
			} : {
				label: "暂无任务",
				tone: "other"
			};
		}), B = (e, t, n) => {
			let r = (t ? Date.parse(N(t)) : n ?? NaN) - Date.parse(N(e));
			return Number.isFinite(r) && r >= 0 ? ee(r) : "";
		}, V = v(() => B(i.batch?.started_at, i.batch?.completed_at)), H = (e) => e.toLocaleString("zh-CN"), te = (e) => R(R(e.progress).failure), U = v(() => {
			let e = Date.now();
			return j.value.map((t) => {
				let n = C(t), r = n === "running";
				return {
					job: t,
					tone: n,
					result: K(t, n),
					identity: [
						`#${t.id}`,
						t.email_source && i.sourceLabel(t.email_source),
						t.registration_driver && i.driverLabel(t.registration_driver),
						typeof t.retry_count == "number" && `人工重试 ${t.retry_count} 次`
					].filter(Boolean).join(" · "),
					elapsed: B(t.started_at, t.completed_at, r ? e : void 0),
					started: re(t.started_at),
					completed: re(t.completed_at)
				};
			});
		});
		function re(e) {
			if (!e || !Number.isFinite(Date.parse(e))) return null;
			let { text: t, secondary: n } = ne(e);
			return {
				label: n ? `${t.slice(5)} ${n}` : t,
				full: n ? `${t} ${n}` : t
			};
		}
		function K(e, t) {
			let n = P({
				...e,
				task_type: "registration"
			});
			if (n) return [n.label, n.secondary].filter(Boolean).join(" · ");
			if (t === "failed" || x(e) === "partial_success") {
				let t = e.error_info ? A(R(e.error_info)) : "", n = N(te(e).label);
				return t && t !== "执行异常" ? t : n && Array.from(n).length <= 10 ? n : t || "执行异常";
			}
			return t === "running" || t === "queued" ? N(R(R(e.progress).current).label) : "";
		}
		function ie(e) {
			return e.debug_state === "paused" ? "调试暂停" : i.statusLabel(e.display_status || x(e));
		}
		function ae(e) {
			if (e && typeof e == "object") return !0;
			if (typeof e != "string") return !1;
			let t = e.trim();
			return t.startsWith("{") && t.endsWith("}") || t.startsWith("[") && t.endsWith("]") || t.length > 140 || t.includes("\n");
		}
		function q(e) {
			if (e == null) return "";
			if (typeof e == "object") try {
				return JSON.stringify(e, null, 2);
			} catch {
				return String(e);
			}
			let t = String(e), n = t.trim();
			if (n.startsWith("{") && n.endsWith("}") || n.startsWith("[") && n.endsWith("]")) try {
				return JSON.stringify(JSON.parse(n), null, 2);
			} catch {
				return t;
			}
			return t;
		}
		function J(e) {
			let t = e.status_counts || {}, n = Number(t.running || 0) + Number(t.stopping || 0), r = Number(t.pending || 0), i = e.created_at ? G(e.created_at).replace(/:\d{2}$/, "") : String(e.batch_id), a = Number(t.partial_success || 0);
			return `${i} · ${n || r ? `运行 ${n} / 等待 ${r}` : [
				`成功 ${t.success || 0}`,
				...a ? [`部分 ${a}`] : [],
				`失败 ${t.failed || 0}`
			].join(" / ")}`;
		}
		function Y(e) {
			d.value = e, f.value = null, m.value = !1, e === "failed" && j.value.length === 1 && (f.value = String(j.value[0].id), m.value = !0);
		}
		function X(e) {
			let t = String(e.id);
			f.value = f.value === t ? null : t, m.value = f.value !== null && C(e) === "failed";
		}
		function Z() {
			L?.abort(), L = void 0, F.value = void 0, I.value = "";
		}
		let Q = (e) => String(e?.operation_run_id ?? "");
		async function oe(e) {
			if (L || !i.active) return;
			let t = new AbortController();
			L = t, I.value = "";
			try {
				let n = await i.readProgress(e.id, t.signal);
				if (t.signal.aborted) return;
				if (!n.ok || !n.job || String(n.job.id) !== String(e.id) || !Array.isArray(R(n.job.progress).main_steps)) throw Error("阶段详情读取失败，请重试");
				if (Q(e) && Q(e) !== Q(n.job)) throw Error("当前执行已更新，请刷新批次后重试");
				F.value = n.job;
			} catch (e) {
				!t.signal.aborted && !O(e) && (I.value = e instanceof Error ? e.message : "阶段详情读取失败，请重试");
			} finally {
				L === t && (L = void 0);
			}
		}
		return r(() => i.batchId, () => Y("all")), r([
			() => i.active,
			() => i.batchId,
			M,
			() => i.refreshGeneration
		], ([e, t, n, r], [, a, o, s]) => {
			if (!e || !n) {
				Z(), e && i.batch && f.value !== null && (f.value = null, m.value = !1);
				return;
			}
			let c = t !== a || String(n.id) !== String(o?.id) || Q(n) !== Q(o) || x(n) !== (o && x(o)), l = r !== s;
			(c || l) && Z(), (c || l || !F.value && !I.value || C(n) === "running") && oe(n);
		}), h(Z), (t, r) => (n(), T("section", {
			class: "registration-batch",
			"aria-labelledby": "registration-batch-title",
			"aria-busy": e.loading
		}, [
			p("header", Ie, [p("div", null, [p("div", Le, [
				r[6] ||= p("h2", { id: "registration-batch-title" }, "任务批次进度", -1),
				e.batch ? (n(), T("span", {
					key: 0,
					class: "registration-state",
					"data-tone": z.value.tone
				}, y(z.value.label), 9, Re)) : c("", !0),
				e.batch?.projection_delayed ? (n(), T("span", ze, "进度同步中")) : c("", !0)
			]), e.batch ? (n(), T("p", Be, [
				p("span", null, y(H(e.batch.total ?? E.value.all)) + " 个任务", 1),
				e.batch.workers ? (n(), T("span", Ve, "并发 " + y(e.batch.workers), 1)) : c("", !0),
				V.value ? (n(), T("span", He, "批次耗时 " + y(V.value), 1)) : c("", !0)
			])) : c("", !0)]), b.value.length ? (n(), T("div", Ue, [
				p("select", {
					value: e.batchId,
					"aria-label": "选择任务批次",
					onChange: r[0] ||= (e) => o("select", e.target.value)
				}, [(n(!0), T(u, null, a(b.value, (e) => (n(), T("option", {
					key: String(e.batch_id),
					value: String(e.batch_id)
				}, y(J(e)), 9, Ge))), 128))], 40, We),
				e.actions.stopBatch ? (n(), T("button", {
					key: 0,
					type: "button",
					disabled: e.mutating,
					onClick: r[1] ||= (e) => o("batchAction", "stopBatch")
				}, "停止运行", 8, Ke)) : c("", !0),
				e.actions.cancelBatch ? (n(), T("button", {
					key: 1,
					type: "button",
					disabled: e.mutating,
					onClick: r[2] ||= (e) => o("batchAction", "cancelBatch")
				}, "取消排队", 8, qe)) : c("", !0),
				e.actions.retryBatch ? (n(), T("button", {
					key: 2,
					type: "button",
					disabled: e.mutating,
					onClick: r[3] ||= (e) => o("batchAction", "retryBatch")
				}, "重跑失败", 8, Je)) : c("", !0)
			])) : c("", !0)]),
			e.error ? (n(), T("div", Ye, [D(y(e.error) + " ", 1), p("button", {
				type: "button",
				onClick: r[4] ||= (e) => o("refresh")
			}, "刷新批次")])) : !e.batch || !g.value.length ? (n(), T("p", Xe, y(e.loading ? "正在读取任务批次…" : "暂无注册任务批次"), 1)) : c("", !0),
			e.batch && E.value.all ? (n(), T(u, { key: 2 }, [
				p("div", Ze, [(n(!0), T(u, null, a(k.value.slice(1), (e) => (n(), T("span", {
					key: e.key,
					"data-tone": e.key,
					style: S({ flexGrow: E.value[e.key] })
				}, null, 12, Qe))), 128))]),
				p("div", $e, [(n(!0), T(u, null, a(k.value, (e) => (n(), T("button", {
					key: e.key,
					type: "button",
					"data-batch-filter": e.key,
					"aria-pressed": d.value === e.key,
					onClick: (t) => Y(e.key)
				}, [e.key === "all" ? c("", !0) : (n(), T("span", {
					key: 0,
					class: "registration-status-dot",
					"data-tone": e.key,
					"aria-hidden": "true"
				}, null, 8, tt)), D(y(e.label) + " " + y(H(E.value[e.key])), 1)], 8, et))), 128))]),
				(n(!0), T(u, null, a(U.value, ({ job: t, tone: i, result: l, identity: d, elapsed: h, started: g, completed: v }) => (n(), T("article", {
					key: String(t.id),
					class: "registration-batch-card",
					"data-tone": i
				}, [p("div", rt, [
					p("div", it, [p("strong", null, y(t.email || ([
						"pending",
						"queued",
						"waiting"
					].includes(x(t)) ? "等待执行…" : "准备邮箱中…")), 1), p("small", null, y(d), 1)]),
					p("div", at, [p("span", {
						class: "registration-state",
						"data-tone": i
					}, y(ie(t)), 9, ot), l ? (n(), T("small", st, y(l), 1)) : c("", !0)]),
					h || g || v ? (n(), T("div", ct, [h ? (n(), T("strong", lt, "运行耗时 " + y(h), 1)) : c("", !0), p("div", ut, [g ? (n(), T("small", dt, [r[7] ||= D("开始 ", -1), p("time", {
						datetime: t.started_at || void 0,
						title: g.full
					}, y(g.label), 9, ft)])) : c("", !0), v ? (n(), T("small", pt, [r[8] ||= D("结束 ", -1), p("time", {
						datetime: t.completed_at || void 0,
						title: v.full
					}, y(v.label), 9, mt)])) : c("", !0)])])) : c("", !0),
					p("div", ht, [
						p("button", {
							type: "button",
							"aria-label": `查看阶段 · ${t.email || `任务 #${t.id}`}`,
							"aria-expanded": f.value === String(t.id),
							"aria-controls": `registration-stages-${t.id}`,
							onClick: (e) => X(t)
						}, "阶段", 8, gt),
						p("button", {
							type: "button",
							"aria-label": `查看日志 · ${t.email || `任务 #${t.id}`}`,
							onClick: (e) => o("log", t.id)
						}, "日志", 8, _t),
						t.retryable ? (n(), T("button", {
							key: 0,
							type: "button",
							disabled: e.mutating,
							onClick: (e) => o("retry", t)
						}, y(t.retry_label || "重试"), 9, vt)) : c("", !0)
					])
				]), p("div", {
					id: `registration-stages-${t.id}`,
					class: "registration-batch-evidence",
					hidden: f.value !== String(t.id),
					"data-progress-state": f.value === String(t.id) ? I.value ? "error" : F.value ? "ready" : "loading" : void 0
				}, [f.value === String(t.id) ? (n(), T(u, { key: 0 }, [I.value ? (n(), T("p", bt, [D(y(I.value) + " ", 1), p("button", {
					type: "button",
					onClick: (e) => oe(t)
				}, "重试读取", 8, xt)])) : F.value ? c("", !0) : (n(), T("p", St, "正在读取阶段详情…")), F.value ? (n(), T(u, { key: 2 }, [
					s(Pe, {
						job: F.value,
						active: e.active,
						inline: "",
						"focus-failure": m.value,
						onLog: (e) => o("log", t.id, e),
						onChild: r[5] ||= (e, t) => o("child", e, t)
					}, null, 8, [
						"job",
						"active",
						"focus-failure",
						"onLog"
					]),
					F.value.error_message ? (n(), T("details", Ct, [r[9] ||= p("summary", null, "原始错误摘要", -1), p("pre", wt, y(q(F.value.error_message)), 1)])) : c("", !0),
					_(W)(F.value.attempts).length || _(W)(F.value.route_attempts).length ? (n(), T("details", Tt, [
						r[10] ||= p("summary", null, "尝试与线路记录", -1),
						(n(!0), T(u, null, a(_(W)(F.value.attempts), (t) => (n(), T("div", {
							key: _(N)(t.id || t.attempt_id),
							class: "registration-attempt-item"
						}, [p("span", Et, y(e.statusLabel(t.status)), 1), ae(t.error_message) ? (n(), T("pre", Dt, y(q(t.error_message)), 1)) : (n(), T("p", Ot, y(t.error_message || "已记录"), 1))]))), 128)),
						(n(!0), T(u, null, a(_(W)(F.value.route_attempts), (t) => (n(), T("div", {
							key: _(N)(t.route_attempt_no),
							class: "registration-attempt-item"
						}, [p("span", kt, "线路尝试 " + y(t.route_attempt_no || 1), 1), ae(t.retry_reason) ? (n(), T("pre", At, y(q(t.retry_reason)), 1)) : (n(), T("p", jt, y(t.retry_reason || e.statusLabel(t.status)), 1))]))), 128))
					])) : c("", !0)
				], 64)) : c("", !0)], 64)) : c("", !0)], 8, yt)], 8, nt))), 128)),
				j.value.length ? c("", !0) : (n(), T("p", Mt, "没有符合条件的任务")),
				p("p", Nt, "显示 " + y(H(j.value.length)) + " 条任务", 1)
			], 64)) : c("", !0)
		], 8, Fe));
	}
}), $ = (e, t = {}) => k(e, t, ie), Ft = (e) => ({
	method: "POST",
	headers: { "Content-Type": "application/json" },
	body: JSON.stringify(e ?? {})
});
function It() {
	return {
		metadata: (e) => $("/api/email-sources", { signal: e }),
		summary: (e) => $("/api/summary", { signal: e }),
		jobs: (e, t) => $(`/api/jobs?${new URLSearchParams(Object.entries(e).map(([e, t]) => [e, String(t)]))}`, { signal: t }),
		progress: (e, t) => $(`/api/jobs/${encodeURIComponent(String(e))}/progress`, { signal: t }),
		create: (e, t) => $("/api/jobs", {
			...Ft(e),
			signal: t
		}),
		action: (e, t = {}, n) => $(e, {
			...Ft(t),
			signal: n
		}),
		log: (e, t) => $(`/api/jobs/${encodeURIComponent(String(e))}/log`, { signal: t }),
		debug: (e, t) => $(`/api/jobs/${encodeURIComponent(String(e))}/debug?limit=300`, { signal: t }),
		diagnostics: (e, t) => $(`/api/jobs/${encodeURIComponent(String(e))}/diagnostics?limit=100`, { signal: t }),
		compare: (e, t) => $(`/api/jobs/${encodeURIComponent(String(e))}/debug/compare`, { signal: t })
	};
}
// src/features/registration/useRegistration.ts
var Lt = [
	"pending",
	"queued",
	"waiting"
], Rt = ["running", "stopping"], zt = [...Lt, ...Rt], Bt = [
	"success",
	"partial_success",
	"failed",
	"stopped",
	"cancelled",
	"interrupted",
	"request_unknown",
	"manual_reconcile",
	"attention_required",
	"password_confirmation_pending",
	"unsupported",
	"deactivated"
], Vt = [
	"failed",
	"partial_success",
	"interrupted",
	"request_unknown",
	"manual_reconcile",
	"attention_required"
], Ht = 1e4, Ut = () => ({
	page: 1,
	page_size: 20,
	status: "",
	id: "",
	email: "",
	email_source: "",
	proxy: "",
	error: "",
	date_from: "",
	date_to: ""
}), Wt = (e) => e instanceof Error ? e.message : "请求失败", Gt = (e) => e == null ? "" : String(e).trim(), Kt = (e) => encodeURIComponent(String(K(e))), qt = () => ({
	id: null,
	job: null,
	log: "",
	debug: null,
	diagnostics: null,
	loading: !1,
	error: "",
	comparison: null,
	compareError: "",
	comparing: !1
});
function Jt(t) {
	let n = t.api || It(), r = w(!!t.visible), i = w(!document.hidden), a = !1, o = v(() => r.value && i.value && !a), s = e({
		jobs: [],
		total: 0,
		batch: null,
		batches: [],
		meta: null,
		summary: null,
		view: t.view || "launch",
		loading: !1,
		error: "",
		query: Ut(),
		batchId: "",
		batchRefreshGeneration: 0,
		statusCounts: {},
		facets: {},
		creating: !1,
		pendingActions: {},
		lastCreate: null,
		lastAction: null,
		detail: qt(),
		metaError: ""
	}), c = v(() => s.creating), l = v(() => {
		let e = s.meta?.capabilities?.features?.register;
		return s.metaError ? s.metaError : s.meta ? e?.enabled === !0 ? "" : String(e?.reason || "注册资格未确认，请刷新后重试") : s.metaError || "注册资格未确认，请刷新后重试";
	}), u = (e, n) => ae(e, n, t.notify), d = 0, f = 0, p = 0, m = 0, g = 0, _ = "", y, b, x, S = !1, C, T, D, k, A, j = "", ee = 0, M = 0, N = !0, P, F = /* @__PURE__ */ new Map(), I = 0, L = !1, R = () => !a && i.value && s.detail.id !== null, z = (e, t) => R() && e === g && String(s.detail.id) === String(t);
	function B() {
		d++, C?.controller.abort(), C = void 0, s.loading = !1;
	}
	function V() {
		B(), p++, T?.controller.abort(), T = void 0, m++, D?.controller.abort(), D = void 0;
	}
	function H() {
		window.clearInterval(y), window.clearInterval(b), y = b = void 0;
	}
	function te() {
		if (!o.value || I > 0) return !1;
		if (s.view === "tasks") return !0;
		let e = s.batch;
		return !e || String(e.batch_id) !== s.batchId || e.projection_delayed || L ? !0 : zt.some((t) => Number(e.status_counts?.[t] || 0) > 0) || e.items.some((e) => zt.includes(String(e.status || "")));
	}
	function U(e) {
		for (let t of Object.keys(Ut())) {
			let n = e[t];
			if (n !== void 0) {
				if (t === "page" || t === "page_size") {
					let e = Number(n);
					Number.isSafeInteger(e) && e > 0 && (s.query[t] = t === "page_size" ? Math.min(e, 500) : e);
				} else s.query[t] = String(n);
			}
		}
		if (e.progress_batch_id !== void 0) {
			let t = Gt(e.progress_batch_id);
			t !== s.batchId && (s.batchId = t, s.batch = null);
		}
	}
	function W(e = {}, t = !1) {
		if (U(e), !o.value || e.automatic && !te()) return Promise.resolve();
		let r = JSON.stringify({
			view: s.view,
			batchId: s.batchId,
			...s.query
		});
		if ((e.automatic || e.coalesce) && C?.signature === r) return C.promise;
		C?.controller.abort();
		let i = ++d, a = new AbortController(), c = s.view;
		e.automatic || f++;
		let l = f, u = !(!e.automatic && !t || _ !== r);
		s.loading = !u, !e.automatic && !t && (s.error = "");
		let p = () => o.value && i === d && c === s.view, m = (async () => {
			try {
				for (let t = 0; t < 2; t++) {
					let i = {
						paged: 1,
						...s.query,
						view: c === "tasks" ? "table" : "batch",
						progress_batch_id: s.batchId,
						refresh_generation: l
					};
					(c === "launch" || e.automatic) && (i.progress_detail = 0), c === "tasks" && e.automatic && j === r && Date.now() - ee < 3e4 && (i.include_facets = 0);
					let o = await n.jobs(i, a.signal);
					if (!p()) return;
					if (Object.prototype.hasOwnProperty.call(o, "status_counts") && (s.statusCounts = o.status_counts || {}), c === "launch") {
						s.batches = o.progress_batches || [];
						let e = o.progress_batch || null;
						if (!e && s.batchId) {
							let e = Gt(s.batches[0]?.batch_id);
							if (e !== s.batchId && (s.batchId = e, s.batch = null, e && !t)) continue;
						}
						!s.batchId && e?.batch_id && (s.batchId = Gt(e.batch_id)), s.batch = e, s.batchRefreshGeneration = l;
					} else {
						s.total = Math.max(0, Number(o.total ?? o.items?.length ?? 0) || 0), Object.prototype.hasOwnProperty.call(o, "facets") && (s.facets = o.facets || {}, j = r, ee = Date.now());
						let e = Math.max(1, Math.ceil(s.total / s.query.page_size));
						if (s.query.page > e) {
							if (s.query.page = e, !t) continue;
							throw Error("列表范围已变化，请刷新后重试");
						}
						s.jobs = o.items || [];
					}
					s.error = "", L = !1, _ = JSON.stringify({
						view: c,
						batchId: s.batchId,
						...s.query
					});
					return;
				}
			} catch (e) {
				p() && !O(e) && (s.error = Wt(e));
			} finally {
				i === d && (s.loading = !1, C = void 0);
			}
		})();
		return C = {
			version: i,
			signature: r,
			promise: m,
			controller: a
		}, m;
	}
	function G(e) {
		return W({ progress_batch_id: Gt(e) });
	}
	function ne(e, t) {
		return n.progress(K(e), t);
	}
	function re(e) {
		return W({
			...e,
			page: e.page ?? 1
		});
	}
	function ie(e) {
		return W({ page: e });
	}
	function q(e) {
		return W({
			page: 1,
			page_size: e
		});
	}
	function J(e) {
		s.summary = e;
	}
	function Y(e) {
		s.summary = {
			...s.summary || {},
			email_supply: e || {}
		};
	}
	function X() {
		if (!o.value) return Promise.resolve();
		T?.controller.abort();
		let e = ++p, t = new AbortController(), r = (async () => {
			try {
				let r = await n.summary(t.signal);
				e === p && o.value && J(r);
			} catch (t) {
				e === p && o.value && !O(t) && Y({
					status: "error",
					reason: "本地库存读取失败，请稍后重试"
				});
			} finally {
				e === p && (T = void 0);
			}
		})();
		return T = {
			version: e,
			promise: r,
			controller: t
		}, r;
	}
	function Z(e = !1) {
		if (D) return D.promise;
		if (e && (N = !0), !o.value || !N && s.meta && Date.now() - M < Ht) return Promise.resolve();
		let t = ++m, r = new AbortController(), i = (async () => {
			try {
				let e = await n.metadata(r.signal);
				if (t !== m || !o.value) return;
				s.meta = {
					...e,
					sources: Array.isArray(e.sources) ? e.sources : []
				}, s.metaError = "", M = Date.now(), N = !1;
			} catch (e) {
				if (t === m && o.value && !O(e)) {
					let t = Wt(e);
					s.metaError = /[\u3400-\u9fff]/.test(t) ? t : `邮箱来源读取失败，请稍后重试${t ? `（${t}）` : ""}`;
				}
			} finally {
				t === m && (D = void 0);
			}
		})();
		return D = {
			version: t,
			promise: i,
			controller: r
		}, i;
	}
	function Q(e = !1) {
		H(), o.value && (Z(e), W({ coalesce: !0 }, !0), X(), y = window.setInterval(() => {
			W({ automatic: !0 });
		}, 5e3), b = window.setInterval(() => {
			T || X(), Z(!0);
		}, 1e4));
	}
	function oe(e) {
		r.value !== e && (r.value = e, e ? Q(!0) : (H(), V()));
	}
	function se(e) {
		["launch", "tasks"].includes(e) && s.view !== e && (s.view = e, B(), W({ coalesce: !0 }));
	}
	function ce(e, t = "已受理") {
		let n = e.message || e.warning || (e.started_count == null ? e.deleted_count == null ? e.cancelled == null ? t : `已取消 ${e.cancelled} 个排队任务` : `已删除 ${e.deleted_count} 个任务` : `已提交 ${e.started_count} 个失败任务重跑`), r = Array.isArray(e.skipped) ? e.skipped.length : 0, i = e.ok === !1 ? "error" : r ? "warning" : "success";
		u(String(n) + (r ? `，跳过 ${r} 个` : ""), { tone: i });
	}
	function le(e) {
		let t = Gt(e.jobs?.[0]?.batch_id || e.job?.batch_id || e.batch_id);
		t && t !== s.batchId && (s.batchId = t, s.batch = null);
	}
	function ue(e, t = {}) {
		let r = JSON.stringify([e, t]), i = F.get(r);
		if (i) return i;
		s.pendingActions[r] = !0, I += 1, V();
		let a = (async () => {
			try {
				let r = await n.action(e, t);
				return s.lastAction = r, le(r), L = !0, ce(r), /\/delete(?:-bulk)?$/.test(e) && s.detail.id !== null && (Array.isArray(r.deleted) ? r.deleted : r.deleted === !0 ? [e.split("/").at(-2)] : []).some((e) => String(e) === String(s.detail.id)) && ve(), W(), s.detail.id !== null && ge(), r;
			} catch (e) {
				throw u(Wt(e), { tone: "error" }), e;
			} finally {
				--I, F.delete(r), delete s.pendingActions[r];
			}
		})();
		return F.set(r, a), a;
	}
	function de(e) {
		if (P) return P;
		if (l.value) {
			let e = l.value;
			return u(e), Promise.reject(Error(e));
		}
		return !Number.isSafeInteger(e.count) || e.count < 1 || !Number.isSafeInteger(e.workers) || e.workers < 1 ? Promise.reject(/* @__PURE__ */ Error("注册数量与并发线程数必须为有效的正整数")) : (s.creating = !0, P = (async () => {
			try {
				let t = await n.create({ ...e });
				return s.lastCreate = t, le(t), ce(t, `已提交 ${t.submitted || 0} 个任务`), W(), t;
			} catch (e) {
				throw u(Wt(e), { tone: "error" }), e;
			} finally {
				s.creating = !1, P = void 0;
			}
		})(), P);
	}
	function fe(e) {
		let t = s.batch?.items || [], n = (e) => String(e.display_status || e.status || "");
		return e === "stopBatch" ? t.filter((e) => Rt.includes(n(e))) : e === "cancelBatch" ? t.filter((e) => Lt.includes(n(e))) : t.filter((e) => {
			let t = String(e.status || "");
			return t === "cancelled" || t === "stopped" ? !1 : Vt.includes(n(e)) && e.retryable;
		});
	}
	let pe = v(() => ({
		stopBatch: !!s.batchId && fe("stopBatch").length > 0,
		cancelBatch: !!s.batchId && fe("cancelBatch").length > 0,
		retryBatch: fe("retryBatch").length > 0
	}));
	async function me(e, n, r = [], i = !1) {
		let a = e === "stopBatch" || e === "cancelBatch" || e === "retryBatch" ? fe(e) : [], o = e === "retryBulk" || e === "deleteBulk" ? r.map((e) => K(e)) : a.map((e) => K(e.id));
		if ([
			"stopBatch",
			"cancelBatch",
			"retryBatch",
			"retryBulk",
			"deleteBulk"
		].includes(e) && !o.length) return u("当前没有可操作的任务"), null;
		if (["stopBatch", "cancelBatch"].includes(e) && !s.batchId) return null;
		if (e === "retry" && !n?.retryable) return u("该任务当前不可重试"), null;
		if ([
			"stop",
			"delete",
			"retry"
		].includes(e) && !n) throw Error("任务不存在");
		let c = {
			cancelAll: "取消所有排队任务",
			stopBatch: `停止当前批次的 ${o.length} 个运行中任务`,
			cancelBatch: `取消当前批次的 ${o.length} 个排队任务`,
			retryBatch: `重跑当前批次的 ${o.length} 个失败任务`,
			stop: `停止任务 #${n?.id}`,
			delete: `删除任务 #${n?.id} 与对应日志`,
			retry: `${n?.retry_label || "重试"}任务 #${n?.id}`,
			deleteBulk: `删除选中的 ${o.length} 个任务与对应日志`,
			retryBulk: `重试选中的 ${o.length} 个任务`
		}, l = e === "retry" && n?.retry_action === "codex" ? "仅补跑 Codex 授权" : e === "retry" && n?.retry_action === "twofa" ? "重新登录检查并补齐 Authenticator 2FA" : e === "retry" && n?.retry_action === "registration_resume" ? "使用已保存账号密码继续邮箱验证" : "有原邮箱则复用，没有原邮箱则重新领取；已创建账号的任务按缺失步骤补跑，不能重试的由后端校验", d = e === "retry" || e === "retryBulk" || e === "retryBatch" ? `\n${l}。原任务记录和日志会保留。` : e === "stop" || e === "stopBatch" ? "\n任务会在当前步骤检查点退出。" : e === "cancelAll" || e === "cancelBatch" ? "\n运行中的任务不受影响。" : "", f = encodeURIComponent(s.batchId), p = n ? Kt(n.id) : "";
		return await (t.confirm ? t.confirm(`确定${c[e]}吗？${d}`) : window.confirm(`确定${c[e]}吗？${d}`)) ? ue(...{
			cancelAll: ["/api/jobs/cancel-pending", {}],
			stopBatch: [`/api/jobs/batches/${f}/stop`, {}],
			cancelBatch: [`/api/jobs/batches/${f}/cancel`, {}],
			retryBatch: ["/api/jobs/retry-bulk", {
				job_ids: o,
				debug_enabled: i
			}],
			stop: [`/api/jobs/${p}/stop`, {}],
			delete: [`/api/jobs/${p}/delete`, {}],
			retry: [`/api/jobs/${p}/retry`, { debug_enabled: i }],
			deleteBulk: ["/api/jobs/delete-bulk", { job_ids: o }],
			retryBulk: ["/api/jobs/retry-bulk", {
				job_ids: o,
				debug_enabled: i
			}]
		}[e]) : null;
	}
	function he() {
		g++, k?.abort(), A?.abort(), k = A = void 0, window.clearTimeout(x), x = void 0, s.detail.loading = !1, s.detail.comparing = !1;
	}
	async function ge(e = S, t = !1) {
		if (!R()) return;
		k?.abort(), window.clearTimeout(x);
		let r = s.detail.id, i = ++g, a = new AbortController();
		k = a, e || (s.detail.loading = !0), t && (s.detail.error = "");
		let o = () => z(i, r);
		try {
			let e = await n.log(r, a.signal);
			if (!o()) return;
			s.detail.job = e.job || null, s.detail.log = String(e.log || "");
			let t = await n.debug(r, a.signal);
			if (!o()) return;
			if (s.detail.debug = t?.enabled ? t : null, t?.enabled) s.detail.diagnostics = null;
			else {
				let e = await n.diagnostics(r, a.signal);
				if (!o()) return;
				s.detail.diagnostics = e;
			}
			S = !0, s.detail.error = "";
		} catch (e) {
			o() && !O(e) && (s.detail.error = Wt(e));
		} finally {
			o() && (s.detail.loading = !1, Bt.includes(String(s.detail.job?.status || "")) || (x = window.setTimeout(() => void ge(), 2e3)));
		}
	}
	function _e(e, n) {
		let r = K(e), i = [...s.jobs, ...s.batch?.items || []].find((e) => String(e.id) === String(r));
		i?.operation_task_id && t.openTask ? t.openTask(i.operation_task_id, i.operation_run_id || null, n || null) : (he(), S = !1, s.detail = {
			...qt(),
			id: r
		}, ge(!1, !0));
	}
	function ve() {
		he(), S = !1, s.detail = qt();
	}
	async function ye(e) {
		let t = K(e);
		if (!z(g, t)) return null;
		A?.abort();
		let r = new AbortController();
		A = r;
		let i = () => R() && A === r && !r.signal.aborted && String(s.detail.id) === String(t);
		s.detail.comparing = !0, s.detail.compareError = "";
		try {
			let e = await n.compare(t, r.signal);
			return i() ? (s.detail.comparison = e, e) : null;
		} catch (e) {
			if (i() && !O(e)) throw s.detail.compareError = Wt(e), e;
			return null;
		} finally {
			i() && (s.detail.comparing = !1, A = void 0);
		}
	}
	function be() {
		i.value = !document.hidden, i.value ? (Q(!0), s.detail.id !== null && ge()) : (H(), V(), he());
	}
	function xe() {
		a = !0, H(), V(), he(), document.removeEventListener("visibilitychange", be);
	}
	return document.addEventListener("visibilitychange", be), E() && h(xe), {
		state: s,
		active: o,
		creating: c,
		registrationUnavailable: l,
		ensureMeta: Z,
		load: W,
		loadSummary: X,
		renderEmailSupply: Y,
		applySummary: J,
		setVisible: oe,
		setView: se,
		setBatch: G,
		updateQuery: re,
		setPage: ie,
		setSize: q,
		shouldPollJobs: te,
		create: de,
		action: ue,
		executeAction: me,
		compare: ye,
		openLog: _e,
		refreshDetail: ge,
		closeDetail: ve,
		notify: u,
		terminalStatuses: Bt,
		activeStatuses: zt,
		batchActions: pe,
		readBatchProgress: ne,
		dispose: xe
	};
}
// src/features/registration/RegistrationPage.vue?vue&type=script&setup=true&lang.ts
var Yt = ["data-view"], Xt = { class: "registration-launch" }, Zt = {
	class: "registration-summary",
	"aria-label": "注册与本地邮箱概览"
}, Qt = {
	class: "registration-launch-panel",
	"aria-labelledby": "registration-launch-title"
}, $t = { class: "registration-launcher" }, en = ["disabled", "aria-describedby"], tn = ["value"], nn = { class: "registration-debug" }, rn = ["disabled", "title"], an = { class: "registration-hint registration-hint-bar" }, on = {
	id: "registrationEmailSupplyHint",
	class: "registration-supply-note"
}, sn = { class: "registration-dialog-title" }, cn = { id: "registration-log-title" }, ln = ["title"], un = { class: "registration-dialog-body" }, dn = {
	key: 0,
	class: "registration-dialog-status"
}, fn = {
	key: 1,
	class: "registration-dialog-error",
	role: "alert"
}, pn = { class: "registration-dialog-log" }, mn = {
	key: 3,
	class: "registration-dialog-section"
}, hn = { class: "registration-dialog-actions" }, gn = ["disabled"], _n = ["href"], vn = { key: 0 }, yn = {
	key: 1,
	class: "registration-dialog-error",
	role: "alert"
}, bn = {
	key: 4,
	class: "registration-dialog-section"
}, xn = ["href"], Sn = { class: "registration-dialog-details" }, Cn = /* @__PURE__ */ t({
	__name: "RegistrationPage",
	props: { deps: {} },
	setup(e, { expose: t }) {
		let s = e, h = Jt({
			...s.deps,
			view: "launch"
		}), { state: b } = h, S = w();
		re(S, () => b.detail.id !== null, () => h.active.value);
		let E = w(1), O = w(3), k = w(""), A = w(!1), j = v(() => b.view === "launch"), ee = v(() => b.statusCounts.active ?? [
			"pending",
			"running",
			"stopping"
		].reduce((e, t) => e + Number((Object.keys(b.statusCounts).length ? b.statusCounts : b.batch?.status_counts || {})[t] || 0), 0)), M = v(() => !!b.meta?.manual_mode), N = w(!1), P = v(() => {
			let e = new Map((b.meta?.sources || []).map((e) => [String(e.value), {
				value: String(e.value),
				label: e.label || String(e.value)
			}])), t = b.facets.email_source;
			for (let n of Array.isArray(t) ? t : []) {
				let t = String(typeof n == "object" ? n.value : n);
				e.has(t) || e.set(t, {
					value: t,
					label: typeof n == "object" && n.label || t
				});
			}
			return [...e.values()];
		}), F = v(() => M.value ? [{
			value: "manual",
			label: "手动配置邮箱"
		}] : b.meta?.sources?.filter((e) => e.enabled === !0) || []), I = v(() => b.metaError || b.meta && (h.registrationUnavailable.value || (F.value.length ? "" : "没有可用的邮箱来源。请先导入本地邮箱，再重新选择。")) || ""), L = v(() => I.value || b.metaError || (b.meta ? M.value ? "使用手动配置的邮箱来源。" : k.value ? "" : "请选择本批使用的邮箱来源。" : "正在读取邮箱来源…")), R = v(() => b.summary?.email_supply || {}), z = (e) => {
			let t = R.value[e];
			return Number.isInteger(t) && Number(t) >= 0 ? t : R.value.status === "error" ? "读取失败" : "未知";
		}, B = v(() => `仅统计本地库存；用完后请手动导入；邮箱由 Email Butler 等邮箱服务准备${R.value.reason ? `；${R.value.reason}` : ""}`), V = v(() => [
			{
				label: "已注册",
				value: b.summary?.accounts ?? "—"
			},
			{
				label: "本地邮箱总数",
				value: z("total")
			},
			{
				label: "本地可用",
				value: z("available")
			},
			{
				label: "本地已用",
				value: z("used")
			},
			{
				label: "本地失败",
				value: z("failed")
			}
		]), te = (e) => b.meta?.registration_drivers?.find((t) => String(t.value) === String(e))?.label || {
			protocol: "本地优化 Protocol（历史）",
			protocol_oss: "开源 Protocol（历史）",
			protocol_oss_2: "开源protocol-2",
			sentinel_rs: "Rust sentinel-rs",
			roxy: "本地 Roxy",
			roxy_oss: "开源 Roxy（历史）"
		}[String(e || "")] || String(e || "未知"), U = (e) => P.value.find((t) => String(t.value) === String(e))?.label || String(e || "-"), W = (e) => ({
			pending: "排队中",
			queued: "排队中",
			waiting: "等待中",
			running: "运行中",
			stopping: "停止中",
			success: "成功",
			failed: "失败",
			partial_success: "部分成功",
			cancelled: "已取消",
			stopped: "已停止",
			interrupted: "执行中断",
			request_unknown: "失败",
			manual_reconcile: "失败",
			attention_required: "失败",
			unsupported: "不支持",
			deactivated: "已停用",
			debug_paused: "调试暂停",
			password_confirmation_pending: "失败·密码响应缺失"
		})[String(e)] || String(e || "等待中");
		function G(e) {
			let t = String(e?.debug_state === "paused" ? "debug_paused" : e?.display_status || e?.status || "");
			return t === "success" ? "success" : [
				"partial_success",
				"debug_paused",
				"stopping"
			].includes(t) ? "warning" : [
				"running",
				"pending",
				"queued",
				"waiting"
			].includes(t) ? "active" : [
				"failed",
				"interrupted",
				"request_unknown",
				"manual_reconcile",
				"attention_required",
				"unsupported",
				"deactivated",
				"password_confirmation_pending"
			].includes(t) ? "danger" : "neutral";
		}
		let ne = async (e) => s.deps.confirm ? await s.deps.confirm(e) : window.confirm(e);
		function K(e) {
			h.setVisible(e);
		}
		function ie(e) {
			h.setView(e === "tasks" ? "launch" : e);
		}
		function ae(e) {
			let t = S.value;
			if (!t || e.target !== t) return;
			let n = t.getBoundingClientRect();
			(e.clientX < n.left || e.clientX > n.right || e.clientY < n.top || e.clientY > n.bottom) && h.closeDetail();
		}
		async function q() {
			if (b.creating || N.value) return;
			if (I.value) {
				h.notify(I.value);
				return;
			}
			let e = Number(E.value), t = Number(O.value);
			if (!Number.isSafeInteger(e) || e < 1) {
				h.notify("注册数量必须为有效的正整数");
				return;
			}
			if (!Number.isSafeInteger(t) || t < 1) {
				h.notify("并发线程数必须为有效的正整数");
				return;
			}
			if (!F.value.some((e) => e.value === k.value)) {
				h.notify("请选择本次注册使用的邮箱来源");
				return;
			}
			let n = {
				count: e,
				workers: t,
				email_source: k.value,
				debug_enabled: A.value
			};
			N.value = !0;
			try {
				if (ee.value > 0 && !await ne(`当前任务表里已有 ${ee.value} 个任务在跑或排队，这次会再加 ${e} 个，确定继续？`)) return;
				let t = await h.create(n);
				Number.isSafeInteger(t?.workers) && t.workers > 0 && (O.value = t.workers);
			} catch {} finally {
				N.value = !1;
			}
		}
		async function J(e, t) {
			try {
				await h.executeAction(e, t, [], A.value);
			} catch {}
		}
		function Y(e) {
			h.setBatch(e);
		}
		async function X() {
			if (b.detail.id != null) try {
				await h.compare(b.detail.id);
			} catch {}
		}
		return t({
			create: h.create,
			runAction: h.executeAction,
			setBatch: h.setBatch,
			loadSources: () => h.ensureMeta(!0),
			load: h.load,
			ensureMeta: h.ensureMeta,
			setVisible: K,
			setView: ie,
			loadSummary: h.loadSummary,
			renderEmailSupply: h.renderEmailSupply,
			applySummary: h.applySummary,
			action: h.action,
			openLog: h.openLog,
			closeDetail: h.closeDetail
		}), r([M, F], () => {
			M.value ? k.value = "manual" : F.value.some((e) => e.value === k.value) || (k.value = "");
		}, { immediate: !0 }), o(() => {
			h.ensureMeta();
		}), (t, r) => (n(), T("div", {
			class: "registration-vue-page",
			"data-view": _(b).view
		}, [i(p("section", Xt, [
			p("dl", Zt, [(n(!0), T(u, null, a(V.value, (e) => (n(), T("div", { key: e.label }, [p("dt", null, y(e.label), 1), p("dd", null, y(typeof e.value == "number" ? e.value.toLocaleString("zh-CN") : e.value), 1)]))), 128))]),
			p("section", Qt, [r[19] ||= p("h2", { id: "registration-launch-title" }, "新建注册批次", -1), p("form", {
				novalidate: "",
				onSubmit: g(q, ["prevent"])
			}, [p("div", $t, [
				p("label", null, [r[15] ||= D("邮箱来源 ", -1), i(p("select", {
					"onUpdate:modelValue": r[0] ||= (e) => k.value = e,
					disabled: !_(b).meta || M.value || !F.value.length,
					"aria-describedby": L.value ? "registration-launch-hint registrationEmailSupplyHint" : "registrationEmailSupplyHint"
				}, [r[14] ||= p("option", { value: "" }, "请选择本次邮箱来源", -1), (n(!0), T(u, null, a(F.value, (e) => (n(), T("option", {
					key: String(e.value),
					value: String(e.value)
				}, y(e.label || e.value), 9, tn))), 128))], 8, en), [[l, k.value]])]),
				p("label", null, [r[16] ||= D("注册数量", -1), i(p("input", {
					"onUpdate:modelValue": r[1] ||= (e) => E.value = e,
					min: "1",
					type: "number",
					inputmode: "numeric"
				}, null, 512), [[
					x,
					E.value,
					void 0,
					{ number: !0 }
				]])]),
				p("label", null, [r[17] ||= D("并发线程", -1), i(p("input", {
					"onUpdate:modelValue": r[2] ||= (e) => O.value = e,
					min: "1",
					step: "1",
					type: "number",
					inputmode: "numeric"
				}, null, 512), [[
					x,
					O.value,
					void 0,
					{ number: !0 }
				]])]),
				p("label", nn, [i(p("input", {
					"onUpdate:modelValue": r[3] ||= (e) => A.value = e,
					type: "checkbox"
				}, null, 512), [[m, A.value]]), r[18] ||= D(" 调试模式", -1)]),
				p("button", {
					type: "submit",
					class: "registration-start",
					disabled: _(b).creating || N.value || !k.value || !!I.value,
					title: I.value || void 0
				}, y(_(b).creating ? "提交中…" : "开始注册"), 9, rn)
			]), p("p", an, [
				L.value ? (n(), T("span", {
					key: 0,
					id: "registration-launch-hint",
					class: d(["registration-hint-badge", { "registration-warning": I.value }]),
					role: "status"
				}, y(L.value), 3)) : c("", !0),
				_(b).metaError ? (n(), T("button", {
					key: 1,
					type: "button",
					class: "ui-link",
					"data-registration-source-retry": "",
					onClick: r[4] ||= (e) => _(h).ensureMeta(!0)
				}, "重试")) : c("", !0),
				p("span", on, y(B.value), 1)
			])], 32)]),
			j.value ? (n(), f(Pt, {
				key: 0,
				batch: _(b).batch,
				batches: _(b).batches,
				"batch-id": _(b).batchId,
				"refresh-generation": _(b).batchRefreshGeneration,
				active: _(h).active.value,
				loading: _(b).loading,
				error: _(b).error,
				actions: _(h).batchActions.value,
				mutating: Object.keys(_(b).pendingActions).length > 0,
				"status-label": W,
				"source-label": U,
				"driver-label": te,
				"read-progress": _(h).readBatchProgress,
				onSelect: Y,
				onRefresh: r[5] ||= (e) => _(h).load(),
				onBatchAction: r[6] ||= (e) => J(e),
				onRetry: r[7] ||= (e) => J("retry", e),
				onLog: _(h).openLog,
				onChild: r[8] ||= (t, n) => e.deps.openTask?.(t, n)
			}, null, 8, [
				"batch",
				"batches",
				"batch-id",
				"refresh-generation",
				"active",
				"loading",
				"error",
				"actions",
				"mutating",
				"read-progress",
				"onLog"
			])) : c("", !0)
		], 512), [[C, j.value]]), p("dialog", {
			ref_key: "logDialog",
			ref: S,
			class: "registration-dialog registration-log-dialog",
			"aria-labelledby": "registration-log-title",
			onCancel: r[12] ||= g((...e) => _(h).closeDetail && _(h).closeDetail(...e), ["prevent"]),
			onClose: r[13] ||= (...e) => _(h).closeDetail && _(h).closeDetail(...e),
			onClick: ae
		}, [p("header", null, [p("div", sn, [p("h2", cn, "任务 #" + y(_(b).detail.id) + " 日志", 1), _(b).detail.job ? (n(), T(u, { key: 0 }, [_(b).detail.job.email ? (n(), T("span", {
			key: 0,
			class: "registration-dialog-email",
			title: String(_(b).detail.job.email)
		}, y(_(b).detail.job.email), 9, ln)) : c("", !0), p("span", { class: d(["ui-badge registration-status-badge", `ui-badge--${G(_(b).detail.job)}`]) }, y(W(_(b).detail.job.debug_state === "paused" ? "debug_paused" : _(b).detail.job.display_status || _(b).detail.job.status)), 3)], 64)) : c("", !0)]), p("button", {
			type: "button",
			class: "ui-button registration-dialog-close",
			onClick: r[9] ||= (...e) => _(h).closeDetail && _(h).closeDetail(...e)
		}, "关闭")]), p("div", un, [
			_(b).detail.loading ? (n(), T("p", dn, "加载中…")) : c("", !0),
			_(b).detail.error ? (n(), T("p", fn, y(_(b).detail.error), 1)) : c("", !0),
			["ready", "stale"].includes(_(b).detail.job?.diagnostic_state) ? (n(), f(H, {
				key: 2,
				diagnostic: _(b).detail.job.diagnostic,
				state: _(b).detail.job.diagnostic_state,
				revision: _(b).detail.job.diagnostic_revision,
				raw: _(b).detail.job.error_message,
				onChild: r[10] ||= (t, n) => e.deps.openTask?.(t, n)
			}, null, 8, [
				"diagnostic",
				"state",
				"revision",
				"raw"
			])) : c("", !0),
			p("pre", pn, y(_(b).detail.log || "（暂无日志）"), 1),
			_(b).detail.debug?.enabled ? (n(), T("div", mn, [
				r[20] ||= p("strong", null, "网络调试", -1),
				p("div", hn, [
					p("button", {
						type: "button",
						class: "ui-button",
						disabled: _(b).detail.comparing,
						onClick: X
					}, "与同批成功任务对比", 8, gn),
					p("a", {
						class: "ui-link",
						href: `/api/jobs/${_(b).detail.id}/debug/har`,
						download: ""
					}, "下载脱敏 HAR", 8, _n),
					p("button", {
						type: "button",
						class: "ui-button ui-button--primary",
						onClick: r[11] ||= (e) => _(h).action(`/api/jobs/${_(b).detail.id}/debug/release`, { action: "finish" })
					}, "结束调试并收口")
				]),
				_(b).detail.comparison ? (n(), T("pre", vn, y(typeof _(b).detail.comparison == "object" ? JSON.stringify(_(b).detail.comparison, null, 2) : _(b).detail.comparison), 1)) : c("", !0),
				_(b).detail.compareError ? (n(), T("p", yn, y(_(b).detail.compareError), 1)) : c("", !0)
			])) : c("", !0),
			_(b).detail.diagnostics?.captured ? (n(), T("div", bn, [
				r[22] ||= p("strong", null, "失败诊断", -1),
				_(b).detail.diagnostics.screenshot_url ? (n(), T("a", {
					key: 0,
					class: "ui-link",
					href: String(_(b).detail.diagnostics.screenshot_url),
					target: "_blank",
					rel: "noopener"
				}, "打开失败截图", 8, xn)) : c("", !0),
				p("details", Sn, [r[21] ||= p("summary", null, "完整诊断证据", -1), p("pre", null, y(typeof _(b).detail.diagnostics == "object" ? JSON.stringify(_(b).detail.diagnostics, null, 2) : _(b).detail.diagnostics), 1)])
			])) : c("", !0)
		])], 544)], 8, Yt));
	}
});
// src/registration.ts
function wn(e, t = {}) {
	let n = b(Cn, { deps: {
		...t,
		api: t.api || It()
	} }), r = n.mount(e);
	return {
		load: r.load,
		ensureMeta: r.ensureMeta,
		loadSources: r.loadSources,
		setBatch: r.setBatch,
		create: r.create,
		runAction: r.runAction,
		setVisible: r.setVisible,
		setView: r.setView,
		loadSummary: r.loadSummary,
		renderEmailSupply: r.renderEmailSupply,
		applySummary: r.applySummary,
		action: r.action,
		openLog: r.openLog,
		closeDetail: r.closeDetail,
		destroy: () => n.unmount()
	};
}
export { wn as mountRegistration };
