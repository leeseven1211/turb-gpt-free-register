import { $ as e, C as t, F as n, L as r, M as i, S as a, U as o, X as s, Z as c, _ as l, a as u, d, et as f, ft as p, g as m, h, ht as g, i as _, j as v, l as y, m as b, mt as x, n as S, nt as C, o as w, q as T, ut as E, v as D, w as O, x as k } from "./_plugin-vue_export-helper-BjR0h-zT.js";
import { t as ee } from "./dialogService-B_vw-SQL.js";
import { n as A, t as j } from "./errorLabels-ByRHv-Dk.js";
import { C as M, I as N, S as P, T as F, a as I, b as L, c as R, g as z, k as B, n as te, r as ne, s as V, t as re, v as ie, x as H, y as U } from "./DiagnosticPanel-DSJaBXhv.js";
import { t as ae } from "./useNativeDialog-CEe8I01x.js";
import { n as W, t as oe } from "./time-DOD6oyhP.js";
import { n as G, r as se } from "./client-CRe32H5F.js";
import { t as K } from "./useAbortableRequest-D161P9N1.js";
import { t as ce } from "./toast-T1KNFB7d.js";
import { t as le } from "./useVisibilityGate-DALiip42.js";
import { a as q, r as ue } from "./taskIds-BlchWwUp.js";
// src/features/registration/registrationProgressPresentation.ts
function de(e) {
	let t = [
		e?.progress,
		e?.progress_snapshot,
		e?.progress_v2
	].map(z).find((e) => Array.isArray(e.main_steps)), n = Array.isArray(t?.main_steps) ? t.main_steps.map(z) : Object.entries(z(e?.progress_steps)).map(([e, t]) => ({
		id: e,
		...z(t)
	}));
	return R(n.map((e, t) => {
		let n = String(e.id || e.step_id || e.key || `step-${t + 1}`);
		return {
			...e,
			id: n,
			label: String(e.label || e.name || e.id || e.step_id || n),
			state: String(e.state || "pending")
		};
	}));
}
function fe(e) {
	return e <= 1 ? 1 : e === 2 ? 2 : e === 3 || e === 6 ? 3 : e === 4 || e === 7 || e === 8 ? 4 : 5;
}
var pe = (e) => N(L(e));
function me(e, t) {
	let n = [];
	return e.depends_on?.length && n.push("前置：" + e.depends_on.map((e) => {
		let n = t.find((t) => t.id === e || t.id === e || (t.step_id || t.id) === e);
		return n ? P(n) : e;
	}).join("、")), e.execution?.condition?.label && n.push("条件：" + e.execution.condition.label), e.execution?.parallel_group && n.push("并行：" + e.execution.parallel_group), n.join(" · ");
}
function J(e) {
	let t = z(e.debug_pause);
	return t.state === "paused" ? `调试暂停 · 等待结束调试${t.paused_at ? ` · 暂停于 ${W(t.paused_at)}` : " · 暂停时间未记录"}${t.hold_until ? ` · 保留至 ${W(t.hold_until)}` : ""}` : "";
}
function he(e, t) {
	let n = Array.isArray(e.attempts) ? e.attempts.map(z) : [], r = e.children || [], i = (e) => String(e.raw_stage_label || r.find((t) => t.id === e.raw_stage)?.label || e.raw_stage || "阶段"), a = [...new Set(n.map(i))];
	return [
		`${P(e)} · ${V(e)}`,
		J(e),
		e.reason || e.message || "",
		`开始：${W(e.started_at)}`,
		`结束：${W(e.completed_at)}`,
		`耗时：${pe(e)}`,
		a.length ? `已记录阶段：${a.join("、")}` : "",
		r.length ? `子步骤（${r.length}）` : "",
		...r.map((e) => `${P(e)} · ${V(e)} · ${pe(e)}${e.reason || e.message ? `\n${e.reason || e.message}` : ""}`),
		n.length ? `阶段事件（${n.length} 条）` : "",
		...n.map((e, t) => `${t + 1}. ${i(e)} · ${ie(e.display_status || e.state)}${e.created_at ? ` · ${W(e.created_at)}` : e.event_time_known === !1 ? " · 发生时间未记录" : ""}${e.message ? `\n${String(e.message)}` : ""}`),
		t ? "点击步骤查看阶段摘要" : "点击步骤查看对应日志"
	].filter(Boolean).join("\n");
}
// src/features/registration/RegistrationStepDialog.vue?vue&type=script&setup=true&lang.ts
var ge = { class: "registration-dialog-title" }, _e = ["data-tone"], ve = { class: "registration-dialog-body" }, ye = {
	key: 0,
	class: "registration-dialog-pause"
}, be = /* @__PURE__ */ t({
	__name: "RegistrationStepDialog",
	props: {
		step: {},
		steps: {},
		active: { type: Boolean }
	},
	emits: ["close"],
	setup(e, { emit: t }) {
		let r = e, i = t, a = C();
		ae(a, () => !!r.step && r.active, () => r.active);
		function o(e) {
			let t = a.value;
			if (!t || e.target !== t) return;
			let n = t.getBoundingClientRect();
			(e.clientX < n.left || e.clientX > n.right || e.clientY < n.top || e.clientY > n.bottom) && i("close");
		}
		return (t, r) => (n(), D("dialog", {
			ref_key: "dialog",
			ref: a,
			class: "registration-dialog registration-step-dialog",
			"aria-label": "注册步骤关系与证据",
			onCancel: r[1] ||= y((e) => i("close"), ["prevent"]),
			onClose: r[2] ||= (e) => i("close"),
			onClick: o
		}, [h("header", null, [h("div", ge, [h("h3", null, g(e.step ? E(P)(e.step) : "步骤详情"), 1), e.step ? (n(), D("span", {
			key: 0,
			class: "registration-dialog-pill",
			"data-tone": E(M)(e.step)
		}, g(E(V)(e.step)), 9, _e)) : l("", !0)]), h("button", {
			type: "button",
			class: "ui-button registration-dialog-close",
			onClick: r[0] ||= (e) => i("close")
		}, "关闭")]), h("div", ve, [e.step && E(J)(e.step) ? (n(), D("p", ye, g(E(J)(e.step)), 1)) : l("", !0), e.step ? (n(), m(te, {
			key: 1,
			step: e.step,
			siblings: e.steps
		}, null, 8, ["step", "siblings"])) : l("", !0)])], 544));
	}
}), xe = { class: "registration-progress" }, Se = {
	key: 1,
	class: "registration-stage-heading"
}, Ce = { key: 0 }, we = [
	"title",
	"aria-pressed",
	"onClick"
], Te = { class: "registration-step-title" }, Ee = {
	key: 0,
	class: "registration-step-mark",
	"aria-hidden": "true"
}, De = {
	key: 1,
	class: "registration-step-mark",
	"aria-hidden": "true"
}, Oe = {
	key: 2,
	class: "registration-step-dot is-pulse",
	"aria-hidden": "true"
}, ke = {
	key: 3,
	class: "registration-step-dot is-warning",
	"aria-hidden": "true"
}, Ae = {
	key: 4,
	class: "registration-step-dot is-muted",
	"aria-hidden": "true"
}, je = { class: "registration-step-name" }, Me = { class: "registration-step-meta" }, Ne = { class: "registration-step-state" }, Pe = { "data-registration-step-duration": "" }, Fe = {
	key: 0,
	class: "registration-step-pause"
}, Ie = {
	key: 1,
	class: "registration-step-dep"
}, Le = ["aria-label", "onClick"], Re = ["data-tone"], ze = {
	class: "registration-stage-selected-info",
	"aria-live": "polite"
}, Be = { class: "registration-stage-selected-head" }, Ve = { class: "registration-stage-selected-state" }, He = { key: 0 }, Ue = { key: 1 }, We = { class: "registration-batch-actions registration-stage-selected-actions" }, Ge = ["aria-label"], Ke = {
	key: 4,
	class: "registration-step-note"
}, qe = {
	key: 5,
	class: "registration-relations-details"
}, Je = { class: "registration-relations-list" }, Ye = { class: "registration-relations-head" }, Xe = { class: "registration-relations-state" }, Ze = /* @__PURE__ */ t({
	__name: "RegistrationProgress",
	props: {
		job: {},
		active: { type: Boolean },
		inline: { type: Boolean },
		focusFailure: { type: Boolean }
	},
	emits: ["log", "child"],
	setup(e, { emit: t }) {
		let i = e, o = t, s = b(() => {
			let e = z(i.job?.progress);
			return typeof e.diagnostic_state == "string" ? {
				diagnostic_state: e.diagnostic_state,
				diagnostic: e.diagnostic ?? null,
				diagnostic_revision: typeof e.diagnostic_revision == "number" ? e.diagnostic_revision : void 0
			} : {
				diagnostic_state: i.job?.diagnostic_state,
				diagnostic: i.job?.diagnostic ?? null,
				diagnostic_revision: i.job?.diagnostic_revision
			};
		}), c = b(() => de(i.job)), u = C(), f = C(), _ = b(() => {
			if (!i.inline) return;
			if (f.value) return c.value.find((e) => H(e) === f.value);
			if (!i.focusFailure) return;
			let e = String(z(z(i.job?.progress).failure).step_id || "");
			return c.value.find((t) => H(t) === e) || c.value.find((e) => M(e) === "failed");
		});
		function v(e) {
			i.inline ? f.value = H(e) : o("log", H(e));
		}
		let y = b(() => fe(c.value.length)), S = (e) => me(e, c.value), w = (e) => he(e, !!i.inline);
		return (t, i) => (n(), D("div", xe, [
			s.value.diagnostic_state === "ready" || s.value.diagnostic_state === "stale" ? (n(), m(re, {
				key: 0,
				diagnostic: s.value.diagnostic,
				state: s.value.diagnostic_state,
				revision: s.value.diagnostic_revision,
				raw: e.job.error_message,
				onChild: i[0] ||= (e, t) => o("child", e, t)
			}, null, 8, [
				"diagnostic",
				"state",
				"revision",
				"raw"
			])) : l("", !0),
			c.value.length ? (n(), D("div", Se, [e.inline ? (n(), D("h3", Ce, "执行阶段")) : l("", !0), i[4] ||= h("p", { class: "registration-step-note" }, "按首次记录排列，不代表固定执行顺序", -1)])) : l("", !0),
			c.value.length ? (n(), D("ul", {
				key: 2,
				class: p(["registration-steps", `is-count-${c.value.length === 1 ? "1" : c.value.length === 2 ? "2" : "many"}`]),
				style: x({ "--reg-step-cols": y.value }),
				"aria-label": "注册执行阶段，排列不代表固定顺序"
			}, [(n(!0), D(d, null, r(c.value, (t) => (n(), D("li", {
				key: E(H)(t),
				class: p([`is-${E(M)(t)}`, { "is-inspected": _.value === t }])
			}, [h("button", {
				type: "button",
				title: w(t),
				"aria-pressed": e.inline ? _.value === t : void 0,
				onClick: (e) => v(t)
			}, [
				h("strong", Te, [E(M)(t) === "success" || E(M)(t) === "recovered" ? (n(), D("span", Ee, "✓")) : [
					"failed",
					"request_unknown",
					"manual_reconcile",
					"password_confirmation_pending"
				].includes(E(M)(t)) ? (n(), D("span", De, "!")) : [
					"running",
					"active",
					"queued",
					"waiting",
					"awaiting_confirmation"
				].includes(E(M)(t)) ? (n(), D("span", Oe)) : [
					"stopped",
					"interrupted",
					"debug_paused",
					"attention_required",
					"partial_success",
					"unconfirmed",
					"record_incomplete",
					"deferred"
				].includes(E(M)(t)) ? (n(), D("span", ke)) : (n(), D("span", Ae)), h("span", je, g(E(P)(t)), 1)]),
				h("span", Me, [h("small", Ne, g(E(V)(t)), 1), h("small", Pe, "耗时 " + g(E(pe)(t)), 1)]),
				(n(!0), D(d, null, r(E(I)(t), (e) => (n(), D("small", {
					key: e,
					class: "registration-step-marker"
				}, g(e), 1))), 128)),
				E(J)(t) ? (n(), D("small", Fe, g(E(J)(t)), 1)) : l("", !0),
				S(t) ? (n(), D("span", Ie, g(S(t)), 1)) : l("", !0)
			], 8, we), e.inline ? l("", !0) : (n(), D("button", {
				key: 0,
				type: "button",
				"aria-label": `查看${E(P)(t)}的关系与证据`,
				onClick: (e) => u.value = t
			}, " 详情 ", 8, Le))], 2))), 128))], 6)) : l("", !0),
			_.value ? (n(), D("div", {
				key: 3,
				class: "registration-stage-selected",
				"data-tone": E(M)(_.value)
			}, [h("div", ze, [h("div", Be, [h("strong", null, g(E(P)(_.value)), 1), h("span", Ve, " · " + g(E(V)(_.value)), 1)]), _.value.reason || _.value.message ? (n(), D("p", He, g(_.value.reason || _.value.message), 1)) : e.focusFailure && E(H)(_.value) === E(z)(E(z)(e.job.progress).failure).step_id && E(z)(E(z)(e.job.progress).failure).message ? (n(), D("p", Ue, g(E(z)(E(z)(e.job.progress).failure).message), 1)) : l("", !0)]), h("div", We, [h("button", {
				type: "button",
				class: "registration-stage-btn-detail",
				"aria-label": `查看${E(P)(_.value)}的关系与证据`,
				onClick: i[1] ||= (e) => u.value = _.value
			}, " 阶段详情 ", 8, Ge), h("button", {
				type: "button",
				class: "registration-stage-btn-log",
				onClick: i[2] ||= (e) => o("log", E(H)(_.value))
			}, " 阶段日志 ")])], 8, Re)) : c.value.length ? l("", !0) : (n(), D("p", Ke, "暂无阶段记录，可查看任务日志。")),
			c.value.length ? (n(), D("details", qe, [i[5] ||= h("summary", null, "依赖与执行记录", -1), h("div", Je, [(n(!0), D(d, null, r(c.value, (e) => (n(), D("div", {
				key: E(H)(e),
				class: "registration-relations-item"
			}, [h("div", Ye, [h("strong", null, g(E(P)(e)), 1), h("span", Xe, g(E(V)(e)), 1)]), a(ne, {
				step: e,
				siblings: c.value
			}, null, 8, ["step", "siblings"])]))), 128))])])) : l("", !0),
			a(be, {
				step: u.value,
				steps: c.value,
				active: e.active,
				onClose: i[3] ||= (e) => u.value = void 0
			}, null, 8, [
				"step",
				"steps",
				"active"
			])
		]));
	}
}), Qe = [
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
], Y = (e) => e.display_status || e.status || "";
function X(e) {
	let t = Y(e);
	return t === "success" || t === "failed" ? t : ["running", "stopping"].includes(t) ? "running" : [
		"pending",
		"queued",
		"waiting"
	].includes(t) ? "queued" : "other";
}
var $e = (e, t, n) => {
	let r = (t ? Date.parse(F(t)) : n ?? NaN) - Date.parse(F(e));
	return Number.isFinite(r) && r >= 0 ? N(r) : "";
}, et = (e) => e.toLocaleString("zh-CN"), tt = (e) => z(z(e.progress).failure);
function nt(e) {
	if (!e || !Number.isFinite(Date.parse(e))) return null;
	let { text: t, secondary: n } = oe(e);
	return {
		label: n ? `${t.slice(5)} ${n}` : t,
		full: n ? `${t} ${n}` : t
	};
}
function rt(e, t) {
	let n = B({
		...e,
		task_type: "registration"
	});
	if (n) return [n.label, n.secondary].filter(Boolean).join(" · ");
	if (t === "failed" || Y(e) === "partial_success") {
		let t = e.error_info ? j(z(e.error_info)) : "", n = F(tt(e).label);
		return t && t !== "执行异常" ? t : n && Array.from(n).length <= 10 ? n : t || "执行异常";
	}
	return t === "running" || t === "queued" ? F(z(z(e.progress).current).label) : "";
}
function it(e) {
	if (e && typeof e == "object") return !0;
	if (typeof e != "string") return !1;
	let t = e.trim();
	return t.startsWith("{") && t.endsWith("}") || t.startsWith("[") && t.endsWith("]") || t.length > 140 || t.includes("\n");
}
function at(e) {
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
function ot(e) {
	let t = e.status_counts || {}, n = Number(t.running || 0) + Number(t.stopping || 0), r = Number(t.pending || 0), i = e.created_at ? W(e.created_at).replace(/:\d{2}$/, "") : String(e.batch_id), a = Number(t.partial_success || 0);
	return `${i} · ${n || r ? `运行 ${n} / 等待 ${r}` : [
		`成功 ${t.success || 0}`,
		...a ? [`部分 ${a}`] : [],
		`失败 ${t.failed || 0}`
	].join(" / ")}`;
}
// src/features/registration/RegistrationBatchHeader.vue?vue&type=script&setup=true&lang.ts
var st = { class: "registration-batch-header" }, ct = { class: "registration-batch-title" }, lt = ["data-tone"], ut = {
	key: 1,
	class: "registration-hint"
}, dt = {
	key: 0,
	class: "registration-hint registration-batch-meta"
}, ft = { key: 0 }, pt = { key: 1 }, mt = {
	key: 0,
	class: "registration-batch-actions"
}, ht = ["value"], gt = ["value"], _t = ["disabled"], vt = ["disabled"], yt = ["disabled"], bt = /* @__PURE__ */ t({
	__name: "RegistrationBatchHeader",
	props: {
		batch: {},
		batchId: {},
		batchOptions: {},
		batchStatus: {},
		batchDuration: {},
		counts: {},
		actions: {},
		mutating: { type: Boolean }
	},
	emits: ["select", "batchAction"],
	setup(e, { emit: t }) {
		let i = t;
		return (t, a) => (n(), D("header", st, [h("div", null, [h("div", ct, [
			a[4] ||= h("h2", { id: "registration-batch-title" }, "任务批次进度", -1),
			e.batch ? (n(), D("span", {
				key: 0,
				class: "registration-state",
				"data-tone": e.batchStatus.tone
			}, g(e.batchStatus.label), 9, lt)) : l("", !0),
			e.batch?.projection_delayed ? (n(), D("span", ut, "进度同步中")) : l("", !0)
		]), e.batch ? (n(), D("p", dt, [
			h("span", null, g(E(et)(e.batch.total ?? e.counts.all)) + " 个任务", 1),
			e.batch.workers ? (n(), D("span", ft, "并发 " + g(e.batch.workers), 1)) : l("", !0),
			e.batchDuration ? (n(), D("span", pt, "批次耗时 " + g(e.batchDuration), 1)) : l("", !0)
		])) : l("", !0)]), e.batchOptions.length ? (n(), D("div", mt, [
			h("select", {
				value: e.batchId,
				"aria-label": "选择任务批次",
				onChange: a[0] ||= (e) => i("select", e.target.value)
			}, [(n(!0), D(d, null, r(e.batchOptions, (e) => (n(), D("option", {
				key: String(e.batch_id),
				value: String(e.batch_id)
			}, g(E(ot)(e)), 9, gt))), 128))], 40, ht),
			e.actions.stopBatch ? (n(), D("button", {
				key: 0,
				type: "button",
				disabled: e.mutating,
				onClick: a[1] ||= (e) => i("batchAction", "stopBatch")
			}, " 停止运行 ", 8, _t)) : l("", !0),
			e.actions.cancelBatch ? (n(), D("button", {
				key: 1,
				type: "button",
				disabled: e.mutating,
				onClick: a[2] ||= (e) => i("batchAction", "cancelBatch")
			}, " 取消排队 ", 8, vt)) : l("", !0),
			e.actions.retryBatch ? (n(), D("button", {
				key: 2,
				type: "button",
				disabled: e.mutating,
				onClick: a[3] ||= (e) => i("batchAction", "retryBatch")
			}, " 重跑失败 ", 8, yt)) : l("", !0)
		])) : l("", !0)]));
	}
}), xt = {
	class: "registration-batch-meter",
	"aria-hidden": "true"
}, St = ["data-tone"], Ct = {
	class: "registration-batch-filters",
	role: "group",
	"aria-label": "按批次任务状态筛选"
}, wt = [
	"data-batch-filter",
	"aria-pressed",
	"onClick"
], Tt = ["data-tone"], Et = /* @__PURE__ */ t({
	__name: "RegistrationBatchStats",
	props: {
		displayedFilters: {},
		counts: {},
		filter: {}
	},
	emits: ["filter"],
	setup(e, { emit: t }) {
		let i = t;
		return (t, a) => (n(), D(d, null, [h("div", xt, [(n(!0), D(d, null, r(e.displayedFilters.slice(1), (t) => (n(), D("span", {
			key: t.key,
			"data-tone": t.key,
			style: x({ flexGrow: e.counts[t.key] })
		}, null, 12, St))), 128))]), h("div", Ct, [(n(!0), D(d, null, r(e.displayedFilters, (t) => (n(), D("button", {
			key: t.key,
			type: "button",
			"data-batch-filter": t.key,
			"aria-pressed": e.filter === t.key,
			onClick: (e) => i("filter", t.key)
		}, [t.key === "all" ? l("", !0) : (n(), D("span", {
			key: 0,
			class: "registration-status-dot",
			"data-tone": t.key,
			"aria-hidden": "true"
		}, null, 8, Tt)), k(g(t.label) + " " + g(E(et)(e.counts[t.key])), 1)], 8, wt))), 128))])], 64));
	}
});
// src/features/registration/useRegistrationBatchPanel.ts
function Dt(e) {
	let t = C("all"), n = C(null), r = C(!1), i = b(() => e.batch?.items || []), a = b(() => e.batch && !e.batches.some((t) => String(t.batch_id) === String(e.batch?.batch_id)) ? [e.batch, ...e.batches] : e.batches), s = b(() => {
		let e = {
			all: i.value.length,
			success: 0,
			failed: 0,
			running: 0,
			queued: 0,
			other: 0
		};
		for (let t of i.value) e[X(t)]++;
		return e;
	}), c = b(() => Qe.filter((e) => e.key !== "other" || s.value.other || t.value === "other")), l = b(() => t.value === "all" ? i.value : i.value.filter((e) => X(e) === t.value)), u = b(() => l.value.find((e) => String(e.id) === n.value)), d = C(), f = C(""), p = K(), m = b(() => {
		let e = s.value;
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
	}), h = b(() => $e(e.batch?.started_at, e.batch?.completed_at)), g = b(() => {
		let t = Date.now();
		return l.value.map((n) => {
			let r = X(n), i = r === "running";
			return {
				job: n,
				tone: r,
				result: rt(n, r),
				identity: [
					`#${n.id}`,
					n.email_source && e.sourceLabel(n.email_source),
					n.registration_driver && e.driverLabel(n.registration_driver),
					typeof n.retry_count == "number" && `人工重试 ${n.retry_count} 次`
				].filter(Boolean).join(" · "),
				elapsed: $e(n.started_at, n.completed_at, i ? t : void 0),
				started: nt(n.started_at),
				completed: nt(n.completed_at)
			};
		});
	});
	function _(t) {
		return t.debug_state === "paused" ? "调试暂停" : e.statusLabel(t.display_status || Y(t));
	}
	function y(e) {
		t.value = e, n.value = null, r.value = !1, e === "failed" && l.value.length === 1 && (n.value = String(l.value[0].id), r.value = !0);
	}
	function x(e) {
		let t = String(e.id);
		n.value = n.value === t ? null : t, r.value = n.value !== null && X(e) === "failed";
	}
	function S() {
		p.cancel(), d.value = void 0, f.value = "";
	}
	let w = (e) => String(e?.operation_run_id ?? "");
	async function T(t) {
		if (p.active() || !e.active) return;
		let n = p.start();
		f.value = "";
		try {
			let r = await e.readProgress(t.id, n.signal);
			if (!n.isCurrent() || n.signal.aborted) return;
			if (!r.ok || !r.job || String(r.job.id) !== String(t.id) || !Array.isArray(z(r.job.progress).main_steps)) throw Error("阶段详情读取失败，请重试");
			if (w(t) && w(t) !== w(r.job)) throw Error("当前执行已更新，请刷新批次后重试");
			d.value = r.job;
		} catch (e) {
			n.isCurrent() && !n.signal.aborted && !G(e) && (f.value = e instanceof Error ? e.message : "阶段详情读取失败，请重试");
		} finally {
			n.finish();
		}
	}
	return o(() => e.batchId, () => y("all")), o([
		() => e.active,
		() => e.batchId,
		u,
		() => e.refreshGeneration
	], ([t, i, a, o], [, s, c, l]) => {
		if (!t || !a) {
			S(), t && e.batch && n.value !== null && (n.value = null, r.value = !1);
			return;
		}
		let u = i !== s || String(a.id) !== String(c?.id) || w(a) !== w(c) || Y(a) !== (c && Y(c)), p = o !== l;
		(u || p) && S(), (u || p || !d.value && !f.value || X(a) === "running") && T(a);
	}), v(S), {
		filter: t,
		expandedId: n,
		focusFailure: r,
		rows: i,
		batchOptions: a,
		counts: s,
		displayedFilters: c,
		displayedRows: l,
		progressJob: d,
		progressError: f,
		batchStatus: m,
		batchDuration: h,
		rowSummaries: g,
		rowStatus: _,
		setFilter: y,
		toggleDetails: x,
		loadProgress: T
	};
}
// src/features/registration/RegistrationBatchPanel.vue?vue&type=script&setup=true&lang.ts
var Ot = ["aria-busy"], kt = {
	key: 0,
	class: "registration-batch-notice",
	role: "alert"
}, At = {
	key: 1,
	class: "registration-batch-notice"
}, jt = ["data-tone"], Mt = { class: "registration-batch-row" }, Nt = { class: "registration-batch-identity" }, Pt = { class: "registration-batch-result" }, Ft = ["data-tone"], It = { key: 0 }, Lt = {
	key: 0,
	class: "registration-batch-timing"
}, Rt = { key: 0 }, zt = { class: "registration-batch-dates" }, Bt = { key: 0 }, Vt = ["datetime", "title"], Ht = { key: 1 }, Ut = ["datetime", "title"], Wt = { class: "registration-batch-actions registration-batch-row-actions" }, Gt = [
	"aria-label",
	"aria-expanded",
	"aria-controls",
	"onClick"
], Kt = ["aria-label", "onClick"], qt = ["disabled", "onClick"], Jt = [
	"id",
	"hidden",
	"data-progress-state"
], Yt = {
	key: 0,
	class: "registration-step-note",
	role: "alert"
}, Xt = ["onClick"], Zt = {
	key: 1,
	class: "registration-step-note",
	role: "status"
}, Qt = { key: 0 }, $t = { class: "registration-diagnostic-code" }, en = { key: 1 }, tn = { class: "registration-attempt-head" }, nn = {
	key: 0,
	class: "registration-diagnostic-code"
}, rn = { key: 1 }, an = { class: "registration-attempt-head" }, on = {
	key: 0,
	class: "registration-diagnostic-code"
}, sn = { key: 1 }, cn = {
	key: 0,
	class: "registration-batch-notice"
}, ln = {
	class: "registration-batch-footer registration-hint",
	"aria-live": "polite"
}, un = /* @__PURE__ */ t({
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
		let i = e, o = t, { filter: s, expandedId: c, focusFailure: u, rows: f, batchOptions: p, counts: m, displayedFilters: _, displayedRows: v, progressJob: y, progressError: b, batchStatus: x, batchDuration: S, rowSummaries: C, rowStatus: w, setFilter: T, toggleDetails: O, loadProgress: ee } = Dt(i);
		return (t, i) => (n(), D("section", {
			class: "registration-batch",
			"aria-labelledby": "registration-batch-title",
			"aria-busy": e.loading
		}, [
			a(bt, {
				batch: e.batch,
				"batch-id": e.batchId,
				"batch-options": E(p),
				"batch-status": E(x),
				"batch-duration": E(S),
				counts: E(m),
				actions: e.actions,
				mutating: e.mutating,
				onSelect: i[0] ||= (e) => o("select", e),
				onBatchAction: i[1] ||= (e) => o("batchAction", e)
			}, null, 8, [
				"batch",
				"batch-id",
				"batch-options",
				"batch-status",
				"batch-duration",
				"counts",
				"actions",
				"mutating"
			]),
			e.error ? (n(), D("div", kt, [k(g(e.error) + " ", 1), h("button", {
				type: "button",
				onClick: i[2] ||= (e) => o("refresh")
			}, "刷新批次")])) : !e.batch || !E(f).length ? (n(), D("p", At, g(e.loading ? "正在读取任务批次…" : "暂无注册任务批次"), 1)) : l("", !0),
			e.batch && E(m).all ? (n(), D(d, { key: 2 }, [
				a(Et, {
					"displayed-filters": E(_),
					counts: E(m),
					filter: E(s),
					onFilter: E(T)
				}, null, 8, [
					"displayed-filters",
					"counts",
					"filter",
					"onFilter"
				]),
				(n(!0), D(d, null, r(E(C), ({ job: t, tone: s, result: f, identity: p, elapsed: m, started: _, completed: v }) => (n(), D("article", {
					key: String(t.id),
					class: "registration-batch-card",
					"data-tone": s
				}, [h("div", Mt, [
					h("div", Nt, [h("strong", null, g(t.email || ([
						"pending",
						"queued",
						"waiting"
					].includes(E(Y)(t)) ? "等待执行…" : "准备邮箱中…")), 1), h("small", null, g(p), 1)]),
					h("div", Pt, [h("span", {
						class: "registration-state",
						"data-tone": s
					}, g(E(w)(t)), 9, Ft), f ? (n(), D("small", It, g(f), 1)) : l("", !0)]),
					m || _ || v ? (n(), D("div", Lt, [m ? (n(), D("strong", Rt, "运行耗时 " + g(m), 1)) : l("", !0), h("div", zt, [_ ? (n(), D("small", Bt, [i[4] ||= k("开始 ", -1), h("time", {
						datetime: t.started_at || void 0,
						title: _.full
					}, g(_.label), 9, Vt)])) : l("", !0), v ? (n(), D("small", Ht, [i[5] ||= k("结束 ", -1), h("time", {
						datetime: t.completed_at || void 0,
						title: v.full
					}, g(v.label), 9, Ut)])) : l("", !0)])])) : l("", !0),
					h("div", Wt, [
						h("button", {
							type: "button",
							"aria-label": `查看阶段 · ${t.email || `任务 #${t.id}`}`,
							"aria-expanded": E(c) === String(t.id),
							"aria-controls": `registration-stages-${t.id}`,
							onClick: (e) => E(O)(t)
						}, " 阶段 ", 8, Gt),
						h("button", {
							type: "button",
							"aria-label": `查看日志 · ${t.email || `任务 #${t.id}`}`,
							onClick: (e) => o("log", t.id)
						}, " 日志 ", 8, Kt),
						t.retryable ? (n(), D("button", {
							key: 0,
							type: "button",
							disabled: e.mutating,
							onClick: (e) => o("retry", t)
						}, g(t.retry_label || "重试"), 9, qt)) : l("", !0)
					])
				]), h("div", {
					id: `registration-stages-${t.id}`,
					class: "registration-batch-evidence",
					hidden: E(c) !== String(t.id),
					"data-progress-state": E(c) === String(t.id) ? E(b) ? "error" : E(y) ? "ready" : "loading" : void 0
				}, [E(c) === String(t.id) ? (n(), D(d, { key: 0 }, [E(b) ? (n(), D("p", Yt, [k(g(E(b)) + " ", 1), h("button", {
					type: "button",
					onClick: (e) => E(ee)(t)
				}, "重试读取", 8, Xt)])) : E(y) ? l("", !0) : (n(), D("p", Zt, "正在读取阶段详情…")), E(y) ? (n(), D(d, { key: 2 }, [
					a(Ze, {
						job: E(y),
						active: e.active,
						inline: "",
						"focus-failure": E(u),
						onLog: (e) => o("log", t.id, e),
						onChild: i[3] ||= (e, t) => o("child", e, t)
					}, null, 8, [
						"job",
						"active",
						"focus-failure",
						"onLog"
					]),
					E(y).error_message ? (n(), D("details", Qt, [i[6] ||= h("summary", null, "原始错误摘要", -1), h("pre", $t, g(E(at)(E(y).error_message)), 1)])) : l("", !0),
					E(U)(E(y).attempts).length || E(U)(E(y).route_attempts).length ? (n(), D("details", en, [
						i[7] ||= h("summary", null, "尝试与线路记录", -1),
						(n(!0), D(d, null, r(E(U)(E(y).attempts), (t) => (n(), D("div", {
							key: E(F)(t.id || t.attempt_id),
							class: "registration-attempt-item"
						}, [h("span", tn, g(e.statusLabel(t.status)), 1), E(it)(t.error_message) ? (n(), D("pre", nn, g(E(at)(t.error_message)), 1)) : (n(), D("p", rn, g(t.error_message || "已记录"), 1))]))), 128)),
						(n(!0), D(d, null, r(E(U)(E(y).route_attempts), (t) => (n(), D("div", {
							key: E(F)(t.route_attempt_no),
							class: "registration-attempt-item"
						}, [h("span", an, "线路尝试 " + g(t.route_attempt_no || 1), 1), E(it)(t.retry_reason) ? (n(), D("pre", on, g(E(at)(t.retry_reason)), 1)) : (n(), D("p", sn, g(t.retry_reason || e.statusLabel(t.status)), 1))]))), 128))
					])) : l("", !0)
				], 64)) : l("", !0)], 64)) : l("", !0)], 8, Jt)], 8, jt))), 128)),
				E(v).length ? l("", !0) : (n(), D("p", cn, "没有符合条件的任务")),
				h("p", ln, " 显示 " + g(E(et)(E(v).length)) + " 条任务 ", 1)
			], 64)) : l("", !0)
		], 8, Ot));
	}
}), dn = { class: "registration-dialog-title" }, fn = { id: "registration-log-title" }, pn = ["title"], mn = { class: "registration-dialog-body" }, hn = {
	key: 0,
	class: "registration-dialog-status"
}, gn = {
	key: 1,
	class: "registration-dialog-error",
	role: "alert"
}, _n = { class: "registration-dialog-log" }, vn = {
	key: 3,
	class: "registration-dialog-section"
}, yn = { class: "registration-dialog-actions" }, bn = ["disabled"], xn = ["href"], Sn = { key: 0 }, Cn = {
	key: 1,
	class: "registration-dialog-error",
	role: "alert"
}, wn = {
	key: 4,
	class: "registration-dialog-section"
}, Tn = ["href"], En = { class: "registration-dialog-details" }, Dn = /* @__PURE__ */ t({
	__name: "RegistrationLogDialog",
	props: {
		detail: {},
		active: { type: Boolean },
		statusLabel: { type: Function },
		statusTone: { type: Function }
	},
	emits: [
		"close",
		"compare",
		"releaseDebug",
		"child"
	],
	setup(e, { emit: t }) {
		let r = e, i = t, a = C();
		ae(a, () => r.detail.id !== null, () => r.active);
		function o(e) {
			let t = a.value;
			if (!t || e.target !== t) return;
			let n = t.getBoundingClientRect();
			(e.clientX < n.left || e.clientX > n.right || e.clientY < n.top || e.clientY > n.bottom) && i("close");
		}
		return (t, r) => (n(), D("dialog", {
			ref_key: "logDialog",
			ref: a,
			class: "registration-dialog registration-log-dialog",
			"aria-labelledby": "registration-log-title",
			onCancel: r[4] ||= y((e) => i("close"), ["prevent"]),
			onClose: r[5] ||= (e) => i("close"),
			onClick: o
		}, [h("header", null, [h("div", dn, [h("h2", fn, "任务 #" + g(e.detail.id) + " 日志", 1), e.detail.job ? (n(), D(d, { key: 0 }, [e.detail.job.email ? (n(), D("span", {
			key: 0,
			class: "registration-dialog-email",
			title: String(e.detail.job.email)
		}, g(e.detail.job.email), 9, pn)) : l("", !0), h("span", { class: p(["ui-badge registration-status-badge", `ui-badge--${e.statusTone(e.detail.job)}`]) }, g(e.statusLabel(e.detail.job.debug_state === "paused" ? "debug_paused" : e.detail.job.display_status || e.detail.job.status)), 3)], 64)) : l("", !0)]), h("button", {
			type: "button",
			class: "ui-button registration-dialog-close",
			onClick: r[0] ||= (e) => i("close")
		}, "关闭")]), h("div", mn, [
			e.detail.loading ? (n(), D("p", hn, "加载中…")) : l("", !0),
			e.detail.error ? (n(), D("p", gn, g(e.detail.error), 1)) : l("", !0),
			e.detail.job && (e.detail.job.diagnostic_state === "ready" || e.detail.job.diagnostic_state === "stale") ? (n(), m(re, {
				key: 2,
				diagnostic: e.detail.job.diagnostic,
				state: e.detail.job.diagnostic_state,
				revision: e.detail.job.diagnostic_revision,
				raw: e.detail.job.error_message,
				onChild: r[1] ||= (e, t) => i("child", e, t)
			}, null, 8, [
				"diagnostic",
				"state",
				"revision",
				"raw"
			])) : l("", !0),
			h("pre", _n, g(e.detail.log || "（暂无日志）"), 1),
			e.detail.debug?.enabled ? (n(), D("div", vn, [
				r[6] ||= h("strong", null, "网络调试", -1),
				h("div", yn, [
					h("button", {
						type: "button",
						class: "ui-button",
						disabled: e.detail.comparing,
						onClick: r[2] ||= (e) => i("compare")
					}, " 与同批成功任务对比 ", 8, bn),
					h("a", {
						class: "ui-link",
						href: `/api/jobs/${e.detail.id}/debug/har`,
						download: ""
					}, "下载脱敏 HAR", 8, xn),
					h("button", {
						type: "button",
						class: "ui-button ui-button--primary",
						onClick: r[3] ||= (e) => i("releaseDebug")
					}, " 结束调试并收口 ")
				]),
				e.detail.comparison ? (n(), D("pre", Sn, g(typeof e.detail.comparison == "object" ? JSON.stringify(e.detail.comparison, null, 2) : e.detail.comparison), 1)) : l("", !0),
				e.detail.compareError ? (n(), D("p", Cn, g(e.detail.compareError), 1)) : l("", !0)
			])) : l("", !0),
			e.detail.diagnostics?.captured ? (n(), D("div", wn, [
				r[8] ||= h("strong", null, "失败诊断", -1),
				e.detail.diagnostics.screenshot_url ? (n(), D("a", {
					key: 0,
					class: "ui-link",
					href: String(e.detail.diagnostics.screenshot_url),
					target: "_blank",
					rel: "noopener"
				}, "打开失败截图", 8, Tn)) : l("", !0),
				h("details", En, [r[7] ||= h("summary", null, "完整诊断证据", -1), h("pre", null, g(typeof e.detail.diagnostics == "object" ? JSON.stringify(e.detail.diagnostics, null, 2) : e.detail.diagnostics), 1)])
			])) : l("", !0)
		])], 544));
	}
});
// src/features/registration/registrationPagePresentation.ts
function On(e, t) {
	if (e.active !== void 0) return e.active;
	let n = Object.keys(e).length ? e : t?.status_counts || {};
	return [
		"pending",
		"running",
		"stopping"
	].reduce((e, t) => e + Number(n[t] || 0), 0);
}
function Z(e, t) {
	let n = e[t];
	return Number.isInteger(n) && Number(n) >= 0 ? Number(n) : e.status === "error" ? "读取失败" : "未知";
}
function kn(e) {
	return `仅统计本地库存；用完后请手动导入；邮箱由 Email Butler 等邮箱服务准备${e.reason ? `；${e.reason}` : ""}`;
}
function An(e, t) {
	return [
		{
			label: "已注册",
			value: e?.accounts ?? "—"
		},
		{
			label: "本地邮箱总数",
			value: Z(t, "total")
		},
		{
			label: "本地可用",
			value: Z(t, "available")
		},
		{
			label: "本地已用",
			value: Z(t, "used")
		},
		{
			label: "本地失败",
			value: Z(t, "failed")
		}
	];
}
var jn = {
	protocol: "本地优化 Protocol（历史）",
	protocol_oss: "开源 Protocol（历史）",
	protocol_oss_2: "开源protocol-2",
	sentinel_rs: "Rust sentinel-rs",
	roxy: "本地 Roxy",
	roxy_oss: "开源 Roxy（历史）"
};
function Mn(e, t) {
	return e?.registration_drivers?.find((e) => String(e.value) === String(t))?.label || jn[String(t || "")] || String(t || "未知");
}
var Nn = {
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
};
function Pn(e) {
	return Nn[String(e)] || String(e || "等待中");
}
var Fn = [
	"failed",
	"interrupted",
	"request_unknown",
	"manual_reconcile",
	"attention_required",
	"unsupported",
	"deactivated",
	"password_confirmation_pending"
];
function In(e) {
	let t = e && typeof e == "object" ? e : null, n = String(t?.debug_state === "paused" ? "debug_paused" : t?.display_status || t?.status || "");
	return n === "success" ? "success" : [
		"partial_success",
		"debug_paused",
		"stopping"
	].includes(n) ? "warning" : [
		"running",
		"pending",
		"queued",
		"waiting"
	].includes(n) ? "active" : Fn.includes(n) ? "danger" : "neutral";
}
// src/api/registration.ts
var Q = (e, t = {}) => se(e, t, ue), Ln = (e) => ({
	method: "POST",
	headers: { "Content-Type": "application/json" },
	body: JSON.stringify(e ?? {})
});
function Rn() {
	return {
		metadata: (e) => Q("/api/email-sources", { signal: e }),
		summary: (e) => Q("/api/summary", { signal: e }),
		jobs: ({ batchId: e, refreshGeneration: t }, n) => Q(`/api/jobs?${new URLSearchParams({
			view: "batch",
			progress_batch_id: e,
			refresh_generation: String(t),
			progress_detail: "0"
		})}`, { signal: n }),
		progress: (e, t) => Q(`/api/jobs/${encodeURIComponent(String(e))}/progress`, { signal: t }),
		create: (e, t) => Q("/api/jobs", {
			...Ln(e),
			signal: t
		}),
		action: (e, t = {}, n) => Q(e, {
			...Ln(t),
			signal: n
		}),
		log: (e, t) => Q(`/api/jobs/${encodeURIComponent(String(e))}/log`, { signal: t }),
		debug: (e, t) => Q(`/api/jobs/${encodeURIComponent(String(e))}/debug?limit=300`, { signal: t }),
		diagnostics: (e, t) => Q(`/api/jobs/${encodeURIComponent(String(e))}/diagnostics?limit=100`, { signal: t }),
		compare: (e, t) => Q(`/api/jobs/${encodeURIComponent(String(e))}/debug/compare`, { signal: t })
	};
}
// src/features/registration/registrationState.ts
var zn = [
	"pending",
	"queued",
	"waiting"
], Bn = ["running", "stopping"], Vn = [...zn, ...Bn], Hn = [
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
], Un = [
	"failed",
	"partial_success",
	"interrupted",
	"request_unknown",
	"manual_reconcile",
	"attention_required"
], $ = (e) => e instanceof Error ? e.message : "请求失败", Wn = (e) => e == null ? "" : String(e).trim(), Gn = () => ({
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
// src/features/registration/useRegistrationBatch.ts
function Kn({ api: e, state: t, active: n, mutations: r }) {
	let i = K(), a = 0, o, s;
	function c() {
		i.cancel(), s = void 0, t.loading = !1;
	}
	function l() {
		if (!n.value || r.hold > 0) return !1;
		let e = t.batch;
		return !e || String(e.batch_id) !== t.batchId || e.projection_delayed || r.refreshPending ? !0 : Vn.some((t) => Number(e.status_counts?.[t] || 0) > 0) || e.items.some((e) => Vn.includes(String(e.status || "")));
	}
	function u(c = {}, u = !1) {
		if (c.progress_batch_id !== void 0) {
			let e = Wn(c.progress_batch_id);
			e !== t.batchId && (t.batchId = e, t.batch = null);
		}
		if (!n.value || c.automatic && !l()) return Promise.resolve();
		let d = t.batchId;
		if ((c.automatic || c.coalesce) && i.active() && s?.batchId === d) return s.promise;
		let f = i.start();
		c.automatic || a++;
		let p = a;
		t.loading = !c.automatic && !u || o !== d, !c.automatic && !u && (t.error = "");
		let m = () => n.value && f.isCurrent(), h = (async () => {
			try {
				for (let n = 0; n < 2; n++) {
					let i = await e.jobs({
						batchId: t.batchId,
						refreshGeneration: p
					}, f.signal);
					if (!m()) return;
					Object.prototype.hasOwnProperty.call(i, "status_counts") && (t.statusCounts = i.status_counts || {}), t.batches = i.progress_batches || [];
					let a = i.progress_batch || null;
					if (!a && t.batchId) {
						let e = Wn(t.batches[0]?.batch_id);
						if (e !== t.batchId && (t.batchId = e, t.batch = null, e && !n)) continue;
					}
					!t.batchId && a?.batch_id && (t.batchId = Wn(a.batch_id)), t.batch = a, t.batchRefreshGeneration = p, t.error = "", r.refreshPending = !1, o = t.batchId;
					return;
				}
			} catch (e) {
				m() && !G(e) && (t.error = $(e));
			} finally {
				f.finish(), f.isCurrent() && (t.loading = !1, s = void 0);
			}
		})();
		return s = {
			batchId: d,
			promise: h
		}, h;
	}
	function d(e) {
		return u({ progress_batch_id: e });
	}
	function f(t, n) {
		return e.progress(q(t), n);
	}
	return {
		invalidateJobs: c,
		load: u,
		setBatch: d,
		readBatchProgress: f
	};
}
// src/features/registration/useRegistrationDetail.ts
function qn({ api: e, deps: t, state: n, docVisible: r, isDisposed: i }) {
	let a = K(), o = K(), s, c = !1, l = () => !i() && r.value && n.detail.id !== null, u = (e, t) => l() && t() && String(n.detail.id) === String(e);
	function d() {
		a.cancel(), o.cancel(), window.clearTimeout(s), s = void 0, n.detail.loading = !1, n.detail.comparing = !1;
	}
	async function f(t = c, r = !1) {
		if (!l()) return;
		window.clearTimeout(s);
		let i = n.detail.id, o = a.start();
		t || (n.detail.loading = !0), r && (n.detail.error = "");
		let d = () => u(i, o.isCurrent);
		try {
			let t = await e.log(i, o.signal);
			if (!d()) return;
			n.detail.job = t.job || null, n.detail.log = String(t.log || "");
			let r = await e.debug(i, o.signal);
			if (!d()) return;
			if (n.detail.debug = r?.enabled ? r : null, r?.enabled) n.detail.diagnostics = null;
			else {
				let t = await e.diagnostics(i, o.signal);
				if (!d()) return;
				n.detail.diagnostics = t;
			}
			c = !0, n.detail.error = "";
		} catch (e) {
			d() && !G(e) && (n.detail.error = $(e));
		} finally {
			o.finish(), d() && (n.detail.loading = !1, Hn.includes(String(n.detail.job?.status || "")) || (s = window.setTimeout(() => void f(), 2e3)));
		}
	}
	function p(e, r) {
		let i = q(e), a = n.batch?.items?.find((e) => String(e.id) === String(i));
		a?.operation_task_id && t.openTask ? t.openTask(a.operation_task_id, a.operation_run_id || null, r || null) : (d(), c = !1, n.detail = {
			...Gn(),
			id: i
		}, f(!1, !0));
	}
	function m() {
		d(), c = !1, n.detail = Gn();
	}
	async function h(t) {
		let r = q(t);
		if (!l() || String(n.detail.id) !== String(r)) return null;
		let i = o.start(), a = () => u(r, i.isCurrent);
		n.detail.comparing = !0, n.detail.compareError = "";
		try {
			let t = await e.compare(r, i.signal);
			return a() ? (n.detail.comparison = t, t) : null;
		} catch (e) {
			if (a() && !G(e)) throw n.detail.compareError = $(e), e;
			return null;
		} finally {
			i.finish(), a() && (n.detail.comparing = !1);
		}
	}
	return {
		invalidateDetail: d,
		refreshDetail: f,
		openLog: p,
		closeDetail: m,
		compare: h
	};
}
// src/features/registration/registrationActions.ts
var Jn = (e) => encodeURIComponent(String(q(e)));
function Yn({ api: e, deps: t, state: n, registrationUnavailable: r, mutations: i, notify: a, invalidatePageReads: o, load: s, closeDetail: c, refreshDetail: l }) {
	let u, d = /* @__PURE__ */ new Map();
	function f(e, t = "已受理") {
		let n = e.message || e.warning || (e.started_count == null ? e.deleted_count == null ? e.cancelled == null ? t : `已取消 ${e.cancelled} 个排队任务` : `已删除 ${e.deleted_count} 个任务` : `已提交 ${e.started_count} 个失败任务重跑`), r = Array.isArray(e.skipped) ? e.skipped.length : 0, i = e.ok === !1 ? "error" : r ? "warning" : "success";
		a(String(n) + (r ? `，跳过 ${r} 个` : ""), { tone: i });
	}
	function p(e) {
		let t = Wn(e.jobs?.[0]?.batch_id || e.job?.batch_id || e.batch_id);
		t && t !== n.batchId && (n.batchId = t, n.batch = null);
	}
	function m(t, r = {}) {
		let u = JSON.stringify([t, r]), m = d.get(u);
		if (m) return m;
		n.pendingActions[u] = !0, i.hold += 1, o();
		let h = (async () => {
			try {
				let a = await e.action(t, r);
				return p(a), i.refreshPending = !0, f(a), /\/delete(?:-bulk)?$/.test(t) && n.detail.id !== null && (Array.isArray(a.deleted) ? a.deleted : a.deleted === !0 ? [t.split("/").at(-2)] : []).some((e) => String(e) === String(n.detail.id)) && c(), s(), n.detail.id !== null && l(), a;
			} catch (e) {
				throw a($(e), { tone: "error" }), e;
			} finally {
				--i.hold, d.delete(u), delete n.pendingActions[u];
			}
		})();
		return d.set(u, h), h;
	}
	function h(t) {
		if (u) return u;
		if (r.value) {
			let e = r.value;
			return a(e), Promise.reject(Error(e));
		}
		return !Number.isSafeInteger(t.count) || t.count < 1 || !Number.isSafeInteger(t.workers) || t.workers < 1 ? Promise.reject(/* @__PURE__ */ Error("注册数量与并发线程数必须为有效的正整数")) : (n.creating = !0, u = (async () => {
			try {
				let n = await e.create({ ...t });
				return p(n), f(n, `已提交 ${n.submitted || 0} 个任务`), s(), n;
			} catch (e) {
				throw a($(e), { tone: "error" }), e;
			} finally {
				n.creating = !1, u = void 0;
			}
		})(), u);
	}
	function g(e) {
		let t = n.batch?.items || [], r = (e) => String(e.display_status || e.status || "");
		return e === "stopBatch" ? t.filter((e) => Bn.includes(r(e))) : e === "cancelBatch" ? t.filter((e) => zn.includes(r(e))) : t.filter((e) => {
			let t = String(e.status || "");
			return t === "cancelled" || t === "stopped" ? !1 : Un.includes(r(e)) && e.retryable;
		});
	}
	let _ = b(() => ({
		stopBatch: !!n.batchId && g("stopBatch").length > 0,
		cancelBatch: !!n.batchId && g("cancelBatch").length > 0,
		retryBatch: g("retryBatch").length > 0
	}));
	async function v(e, r, i = [], o = !1) {
		let s = e === "stopBatch" || e === "cancelBatch" || e === "retryBatch" ? g(e) : [], c = e === "retryBulk" || e === "deleteBulk" ? i.map((e) => q(e)) : s.map((e) => q(e.id));
		if ([
			"stopBatch",
			"cancelBatch",
			"retryBatch",
			"retryBulk",
			"deleteBulk"
		].includes(e) && !c.length) return a("当前没有可操作的任务"), null;
		if (["stopBatch", "cancelBatch"].includes(e) && !n.batchId) return null;
		if (e === "retry" && !r?.retryable) return a("该任务当前不可重试"), null;
		if ([
			"stop",
			"delete",
			"retry"
		].includes(e) && !r) throw Error("任务不存在");
		let l = {
			cancelAll: "取消所有排队任务",
			stopBatch: `停止当前批次的 ${c.length} 个运行中任务`,
			cancelBatch: `取消当前批次的 ${c.length} 个排队任务`,
			retryBatch: `重跑当前批次的 ${c.length} 个失败任务`,
			stop: `停止任务 #${r?.id}`,
			delete: `删除任务 #${r?.id} 与对应日志`,
			retry: `${r?.retry_label || "重试"}任务 #${r?.id}`,
			deleteBulk: `删除选中的 ${c.length} 个任务与对应日志`,
			retryBulk: `重试选中的 ${c.length} 个任务`
		}, u = e === "retry" && r?.retry_action === "codex" ? "仅补跑 Codex 授权" : e === "retry" && r?.retry_action === "twofa" ? "重新登录检查并补齐 Authenticator 2FA" : e === "retry" && r?.retry_action === "registration_resume" ? "使用已保存账号密码继续邮箱验证" : "有原邮箱则复用，没有原邮箱则重新领取；已创建账号的任务按缺失步骤补跑，不能重试的由后端校验", d = e === "retry" || e === "retryBulk" || e === "retryBatch" ? `\n${u}。原任务记录和日志会保留。` : e === "stop" || e === "stopBatch" ? "\n任务会在当前步骤检查点退出。" : e === "cancelAll" || e === "cancelBatch" ? "\n运行中的任务不受影响。" : "", f = encodeURIComponent(n.batchId), p = r ? Jn(r.id) : "";
		return await (t.confirm ?? ee)(`确定${l[e]}吗？${d}`) ? m(...{
			cancelAll: ["/api/jobs/cancel-pending", {}],
			stopBatch: [`/api/jobs/batches/${f}/stop`, {}],
			cancelBatch: [`/api/jobs/batches/${f}/cancel`, {}],
			retryBatch: ["/api/jobs/retry-bulk", {
				job_ids: c,
				debug_enabled: o
			}],
			stop: [`/api/jobs/${p}/stop`, {}],
			delete: [`/api/jobs/${p}/delete`, {}],
			retry: [`/api/jobs/${p}/retry`, { debug_enabled: o }],
			deleteBulk: ["/api/jobs/delete-bulk", { job_ids: c }],
			retryBulk: ["/api/jobs/retry-bulk", {
				job_ids: c,
				debug_enabled: o
			}]
		}[e]) : null;
	}
	return {
		create: h,
		action: m,
		executeAction: v,
		batchActions: _
	};
}
// src/features/registration/useRegistration.ts
var Xn = 1e4;
function Zn(t) {
	let n = O(), r = c(), i = s(), a = i.run(() => {
		let e = t.api || Rn(), n = C(!!t.visible), r = C(!1), a = le(() => !0), s = b(() => n.value && a.value && !r.value), c = f({
			batch: null,
			batches: [],
			meta: null,
			summary: null,
			loading: !1,
			error: "",
			batchId: "",
			batchRefreshGeneration: 0,
			statusCounts: {},
			creating: !1,
			pendingActions: {},
			detail: Gn(),
			metaError: ""
		}), l = b(() => {
			let e = c.meta?.capabilities?.features?.register;
			return c.metaError ? c.metaError : c.meta ? e?.enabled === !0 ? "" : String(e?.reason || "注册资格未确认，请刷新后重试") : c.metaError || "注册资格未确认，请刷新后重试";
		}), u = (e, n) => ce(e, n, t.notify), d = K(), p = K(), m, h, g, _ = 0, v = !0, y = {
			hold: 0,
			refreshPending: !1
		}, { invalidateJobs: x, load: S, setBatch: w, readBatchProgress: T } = Kn({
			api: e,
			state: c,
			active: s,
			mutations: y
		}), { invalidateDetail: E, refreshDetail: D, openLog: O, closeDetail: k, compare: ee } = qn({
			api: e,
			deps: t,
			state: c,
			docVisible: a,
			isDisposed: () => r.value
		});
		function A() {
			x(), d.cancel(), p.cancel(), g = void 0;
		}
		let { create: j, action: M, executeAction: N, batchActions: P } = Yn({
			api: e,
			deps: t,
			state: c,
			registrationUnavailable: l,
			mutations: y,
			notify: u,
			invalidatePageReads: A,
			load: S,
			closeDetail: k,
			refreshDetail: D
		});
		function F() {
			window.clearInterval(m), window.clearInterval(h), m = h = void 0;
		}
		function I(e) {
			c.summary = e;
		}
		function L(e) {
			c.summary = {
				...c.summary || {},
				email_supply: e || {}
			};
		}
		function R() {
			if (!s.value) return Promise.resolve();
			let t = d.start();
			return (async () => {
				try {
					let n = await e.summary(t.signal);
					t.isCurrent() && s.value && I(n);
				} catch (e) {
					t.isCurrent() && s.value && !G(e) && L({
						status: "error",
						reason: "本地库存读取失败，请稍后重试"
					});
				} finally {
					t.finish();
				}
			})();
		}
		function z(t = !1) {
			if (p.active() && g) return g;
			if (t && (v = !0), !s.value || !v && c.meta && Date.now() - _ < Xn) return Promise.resolve();
			let n = p.start(), r = (async () => {
				try {
					let t = await e.metadata(n.signal);
					if (!n.isCurrent() || !s.value) return;
					c.meta = {
						...t,
						sources: Array.isArray(t.sources) ? t.sources : []
					}, c.metaError = "", _ = Date.now(), v = !1;
				} catch (e) {
					if (n.isCurrent() && s.value && !G(e)) {
						let t = $(e);
						c.metaError = /[\u3400-\u9fff]/.test(t) ? t : `邮箱来源读取失败，请稍后重试${t ? `（${t}）` : ""}`;
					}
				} finally {
					n.finish(), n.isCurrent() && (g = void 0);
				}
			})();
			return g = r, r;
		}
		function B(e = !1) {
			F(), s.value && (z(e), S({ coalesce: !0 }, !0), R(), m = window.setInterval(() => {
				S({ automatic: !0 });
			}, 5e3), h = window.setInterval(() => {
				d.active() || R(), z(!0);
			}, 1e4));
		}
		function te(e) {
			n.value !== e && (n.value = e, e ? B(!0) : (F(), A()));
		}
		o(a, (e) => {
			r.value || (e ? (B(!0), c.detail.id !== null && D()) : (F(), A(), E()));
		}, { flush: "sync" });
		function ne() {
			r.value || (r.value = !0, F(), A(), E(), i.stop());
		}
		return {
			state: c,
			active: s,
			registrationUnavailable: l,
			ensureMeta: z,
			load: S,
			loadSummary: R,
			renderEmailSupply: L,
			applySummary: I,
			setVisible: te,
			setBatch: w,
			create: j,
			action: M,
			executeAction: N,
			compare: ee,
			openLog: O,
			closeDetail: k,
			notify: u,
			batchActions: P,
			readBatchProgress: T,
			dispose: ne
		};
	});
	return n ? v(a.dispose) : r && e(a.dispose), a;
}
// src/features/registration/RegistrationPage.vue?vue&type=script&setup=true&lang.ts
var Qn = {
	class: "registration-vue-page",
	"data-view": "launch"
}, $n = { class: "registration-launch" }, er = {
	class: "registration-summary",
	"aria-label": "注册与本地邮箱概览"
}, tr = {
	class: "registration-launch-panel",
	"aria-labelledby": "registration-launch-title"
}, nr = { class: "registration-launcher" }, rr = ["disabled", "aria-describedby"], ir = ["value"], ar = { class: "registration-debug" }, or = ["disabled", "title"], sr = { class: "registration-hint registration-hint-bar" }, cr = {
	id: "registrationEmailSupplyHint",
	class: "registration-supply-note"
}, lr = /* @__PURE__ */ t({
	__name: "RegistrationPage",
	props: { deps: {} },
	setup(e, { expose: t }) {
		let s = e, c = Zn(s.deps), { state: f } = c, m = C(1), v = C(3), x = C(""), S = C(!1), O = b(() => On(f.statusCounts, f.batch)), j = b(() => !!f.meta?.manual_mode), M = C(!1), N = b(() => new Map((f.meta?.sources || []).map((e) => [String(e.value), e.label || String(e.value)]))), P = b(() => j.value ? [{
			value: "manual",
			label: "手动配置邮箱"
		}] : f.meta?.sources?.filter((e) => e.enabled === !0) || []), F = b(() => f.metaError || f.meta && (c.registrationUnavailable.value || (P.value.length ? "" : "没有可用的邮箱来源。请先导入本地邮箱，再重新选择。")) || ""), I = b(() => F.value || f.metaError || (f.meta ? j.value ? "使用手动配置的邮箱来源。" : x.value ? "" : "请选择本批使用的邮箱来源。" : "正在读取邮箱来源…")), L = b(() => f.summary?.email_supply || {}), R = b(() => kn(L.value)), z = b(() => An(f.summary, L.value)), B = (e) => Mn(f.meta, e), te = (e) => N.value.get(String(e)) || String(e || "-"), ne = async (e) => s.deps.confirm ? await s.deps.confirm(e) : await ee(e);
		function V(e) {
			c.setVisible(e);
		}
		async function re() {
			if (f.creating || M.value) return;
			if (F.value) {
				c.notify(F.value);
				return;
			}
			let e = Number(m.value), t = Number(v.value);
			if (!Number.isSafeInteger(e) || e < 1) {
				c.notify("注册数量必须为有效的正整数");
				return;
			}
			if (!Number.isSafeInteger(t) || t < 1) {
				c.notify("并发线程数必须为有效的正整数");
				return;
			}
			if (!P.value.some((e) => e.value === x.value)) {
				c.notify("请选择本次注册使用的邮箱来源");
				return;
			}
			let n = {
				count: e,
				workers: t,
				email_source: x.value,
				debug_enabled: S.value
			};
			M.value = !0;
			try {
				if (O.value > 0 && !await ne(`当前任务表里已有 ${O.value} 个任务在跑或排队，这次会再加 ${e} 个，确定继续？`)) return;
				let t = await c.create(n);
				typeof t?.workers == "number" && Number.isSafeInteger(t.workers) && t.workers > 0 && (v.value = t.workers);
			} catch {} finally {
				M.value = !1;
			}
		}
		async function ie(e, t) {
			try {
				await c.executeAction(e, t, [], S.value);
			} catch {}
		}
		function H(e) {
			c.setBatch(e);
		}
		async function U() {
			if (f.detail.id != null) try {
				await c.compare(f.detail.id);
			} catch {}
		}
		function ae() {
			f.detail.id != null && c.action(`/api/jobs/${f.detail.id}/debug/release`, { action: "finish" });
		}
		return t({
			create: c.create,
			runAction: c.executeAction,
			setBatch: c.setBatch,
			loadSources: () => c.ensureMeta(!0),
			load: c.load,
			ensureMeta: c.ensureMeta,
			setVisible: V,
			loadSummary: c.loadSummary,
			renderEmailSupply: c.renderEmailSupply,
			applySummary: c.applySummary,
			action: c.action,
			openLog: c.openLog,
			closeDetail: c.closeDetail
		}), o([j, P], () => {
			j.value ? x.value = "manual" : P.value.some((e) => e.value === x.value) || (x.value = "");
		}, { immediate: !0 }), i(() => {
			c.ensureMeta(), A().catch(() => {});
		}), (t, i) => (n(), D("div", Qn, [h("section", $n, [
			h("dl", er, [(n(!0), D(d, null, r(z.value, (e) => (n(), D("div", { key: e.label }, [h("dt", null, g(e.label), 1), h("dd", null, g(typeof e.value == "number" ? e.value.toLocaleString("zh-CN") : e.value), 1)]))), 128))]),
			h("section", tr, [i[15] ||= h("h2", { id: "registration-launch-title" }, "新建注册批次", -1), h("form", {
				novalidate: "",
				onSubmit: y(re, ["prevent"])
			}, [h("div", nr, [
				h("label", null, [i[11] ||= k("邮箱来源 ", -1), T(h("select", {
					"onUpdate:modelValue": i[0] ||= (e) => x.value = e,
					disabled: !E(f).meta || j.value || !P.value.length,
					"aria-describedby": I.value ? "registration-launch-hint registrationEmailSupplyHint" : "registrationEmailSupplyHint"
				}, [i[10] ||= h("option", { value: "" }, "请选择本次邮箱来源", -1), (n(!0), D(d, null, r(P.value, (e) => (n(), D("option", {
					key: String(e.value),
					value: String(e.value)
				}, g(e.label || e.value), 9, ir))), 128))], 8, rr), [[u, x.value]])]),
				h("label", null, [i[12] ||= k("注册数量", -1), T(h("input", {
					"onUpdate:modelValue": i[1] ||= (e) => m.value = e,
					min: "1",
					type: "number",
					inputmode: "numeric"
				}, null, 512), [[
					w,
					m.value,
					void 0,
					{ number: !0 }
				]])]),
				h("label", null, [i[13] ||= k("并发线程", -1), T(h("input", {
					"onUpdate:modelValue": i[2] ||= (e) => v.value = e,
					min: "1",
					step: "1",
					type: "number",
					inputmode: "numeric"
				}, null, 512), [[
					w,
					v.value,
					void 0,
					{ number: !0 }
				]])]),
				h("label", ar, [T(h("input", {
					"onUpdate:modelValue": i[3] ||= (e) => S.value = e,
					type: "checkbox"
				}, null, 512), [[_, S.value]]), i[14] ||= k(" 调试模式", -1)]),
				h("button", {
					type: "submit",
					class: "registration-start",
					disabled: E(f).creating || M.value || !x.value || !!F.value,
					title: F.value || void 0
				}, g(E(f).creating ? "提交中…" : "开始注册"), 9, or)
			]), h("p", sr, [
				I.value ? (n(), D("span", {
					key: 0,
					id: "registration-launch-hint",
					class: p(["registration-hint-badge", { "registration-warning": F.value }]),
					role: "status"
				}, g(I.value), 3)) : l("", !0),
				E(f).metaError ? (n(), D("button", {
					key: 1,
					type: "button",
					class: "ui-link",
					"data-registration-source-retry": "",
					onClick: i[4] ||= (e) => E(c).ensureMeta(!0)
				}, " 重试 ")) : l("", !0),
				h("span", cr, g(R.value), 1)
			])], 32)]),
			a(un, {
				batch: E(f).batch,
				batches: E(f).batches,
				"batch-id": E(f).batchId,
				"refresh-generation": E(f).batchRefreshGeneration,
				active: E(c).active.value,
				loading: E(f).loading,
				error: E(f).error,
				actions: E(c).batchActions.value,
				mutating: Object.keys(E(f).pendingActions).length > 0,
				"status-label": E(Pn),
				"source-label": te,
				"driver-label": B,
				"read-progress": E(c).readBatchProgress,
				onSelect: H,
				onRefresh: i[5] ||= (e) => E(c).load(),
				onBatchAction: i[6] ||= (e) => ie(e),
				onRetry: i[7] ||= (e) => ie("retry", e),
				onLog: E(c).openLog,
				onChild: i[8] ||= (t, n) => e.deps.openTask?.(t, n)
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
				"status-label",
				"read-progress",
				"onLog"
			])
		]), a(Dn, {
			detail: E(f).detail,
			active: E(c).active.value,
			"status-label": E(Pn),
			"status-tone": E(In),
			onClose: E(c).closeDetail,
			onCompare: U,
			onReleaseDebug: ae,
			onChild: i[9] ||= (t, n) => e.deps.openTask?.(t, n)
		}, null, 8, [
			"detail",
			"active",
			"status-label",
			"status-tone",
			"onClose"
		])]));
	}
});
// src/registration.ts
function ur(e, t = {}) {
	let n = S(lr, { deps: {
		...t,
		api: t.api || Rn()
	} }), r = n.mount(e);
	return {
		load: r.load,
		ensureMeta: r.ensureMeta,
		loadSources: r.loadSources,
		setBatch: r.setBatch,
		create: r.create,
		runAction: r.runAction,
		setVisible: r.setVisible,
		loadSummary: r.loadSummary,
		renderEmailSupply: r.renderEmailSupply,
		applySummary: r.applySummary,
		action: r.action,
		openLog: r.openLog,
		closeDetail: r.closeDetail,
		destroy: () => n.unmount()
	};
}
export { ur as mountRegistration };
