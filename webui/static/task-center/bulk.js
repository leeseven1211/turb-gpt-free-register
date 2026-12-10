import { A as e, C as t, E as n, F as r, G as i, H as a, K as o, L as s, M as c, Q as l, R as u, S as d, T as f, _ as p, a as m, c as h, d as g, dt as _, et as v, f as y, ft as b, g as x, h as S, it as C, j as w, k as T, l as E, lt as D, m as O, mt as k, n as A, o as j, ot as M, pt as N, r as P, s as F, t as I, tt as L, v as R, x as z } from "./_plugin-vue_export-helper-DEroNXrJ.js";
import { n as B, r as V, t as H } from "./ListFilterSummary-DYPOWdLS.js";
import { t as U } from "./TableState-0Tih13KL.js";
import { c as ee, i as W, l as te, o as ne, r as re, s as ie, t as G } from "./queryAdapter-BgV5cgZC.js";
import { t as K } from "./errorLabels-BBfo7YJe.js";
import { D as ae, O as q, S as oe, b as se, d as ce, f as J, g as le, h as ue, l as de, m as fe, p as pe, u as me, v as Y, y as he } from "./PopoverTrigger-CyZVnFyy.js";
import { t as ge } from "./useNativeDialog-DfoB6vAx.js";
// ../../../../../code/personal/gpt/turb-gpt-free-register/frontend/node_modules/reka-ui/dist/Dialog/DialogRoot.js
var [_e, ve] = /*#__PURE__*/ q("DialogRoot"), ye = /* @__PURE__ */ t({
	inheritAttrs: !1,
	__name: "DialogRoot",
	props: {
		open: {
			type: Boolean,
			required: !1,
			default: void 0
		},
		defaultOpen: {
			type: Boolean,
			required: !1,
			default: !1
		},
		modal: {
			type: Boolean,
			required: !1,
			default: !0
		},
		unmountOnHide: {
			type: Boolean,
			required: !1,
			default: !0
		}
	},
	emits: ["update:open"],
	setup(e, { emit: t }) {
		let n = e, r = oe(n, "open", t, {
			defaultValue: n.defaultOpen,
			passive: n.open === void 0
		}), i = L(), a = L(), { modal: o, unmountOnHide: s } = M(n);
		return ve({
			open: r,
			modal: o,
			unmountOnHide: s,
			openModal: () => {
				r.value = !0;
			},
			onOpenChange: (e) => {
				r.value = e;
			},
			onOpenToggle: () => {
				r.value = !r.value;
			},
			contentId: "",
			titleId: "",
			descriptionId: "",
			triggerElement: i,
			contentElement: a
		}), (e, t) => u(e.$slots, "default", {
			open: D(r),
			close: () => r.value = !1
		});
	}
}), be = /* @__PURE__ */ t({
	__name: "DialogClose",
	props: {
		asChild: {
			type: Boolean,
			required: !1
		},
		as: {
			type: null,
			required: !1,
			default: "button"
		}
	},
	setup(e) {
		let t = e;
		Y();
		let n = _e();
		return (a, o) => (r(), x(D(J), T(t, {
			type: e.as === "button" ? "button" : void 0,
			onClick: o[0] ||= (e) => D(n).onOpenChange(!1)
		}), {
			default: i(() => [u(a.$slots, "default")]),
			_: 3
		}, 16, ["type"]));
	}
}), xe = ["Enter", " "], Se = [
	"ArrowDown",
	"PageUp",
	"Home"
], Ce = [
	"ArrowUp",
	"PageDown",
	"End"
];
[...Se, ...Ce], [...xe], [...xe];
function we(e) {
	return e ? "open" : "closed";
}
// ../../../../../code/personal/gpt/turb-gpt-free-register/frontend/node_modules/reka-ui/dist/Dialog/DialogContentImpl.js
var Te = /* @__PURE__ */ t({
	__name: "DialogContentImpl",
	props: {
		forceMount: {
			type: Boolean,
			required: !1
		},
		trapFocus: {
			type: Boolean,
			required: !1
		},
		disableOutsidePointerEvents: {
			type: Boolean,
			required: !1
		},
		asChild: {
			type: Boolean,
			required: !1
		},
		as: {
			type: null,
			required: !1
		},
		present: {
			type: Boolean,
			required: !1
		}
	},
	emits: [
		"escapeKeyDown",
		"pointerDownOutside",
		"focusOutside",
		"interactOutside",
		"openAutoFocus",
		"closeAutoFocus"
	],
	setup(e, { emit: t }) {
		let n = e, a = t, o = _e(), { forwardRef: s, currentElement: l } = Y();
		return o.titleId ||= fe(void 0, "reka-dialog-title"), o.descriptionId ||= fe(void 0, "reka-dialog-description"), c(() => {
			o.contentElement = l, ae() !== document.body && (o.triggerElement.value = ae());
		}), (t, c) => (r(), x(D(me), {
			"as-child": "",
			loop: "",
			trapped: n.trapFocus,
			present: n.present,
			onMountAutoFocus: c[5] ||= (e) => a("openAutoFocus", e),
			onUnmountAutoFocus: c[6] ||= (e) => a("closeAutoFocus", e)
		}, {
			default: i(() => [d(D(ce), T({
				id: D(o).contentId,
				ref: D(s),
				as: e.as,
				"as-child": e.asChild,
				present: n.present,
				"disable-outside-pointer-events": e.disableOutsidePointerEvents,
				role: "dialog",
				"aria-describedby": D(o).descriptionId,
				"aria-labelledby": D(o).titleId,
				"data-state": D(we)(D(o).open.value)
			}, t.$attrs, {
				onDismiss: c[0] ||= (e) => D(o).onOpenChange(!1),
				onEscapeKeyDown: c[1] ||= (e) => a("escapeKeyDown", e),
				onFocusOutside: c[2] ||= (e) => a("focusOutside", e),
				onInteractOutside: c[3] ||= (e) => a("interactOutside", e),
				onPointerDownOutside: c[4] ||= (e) => a("pointerDownOutside", e)
			}), {
				default: i(() => [u(t.$slots, "default")]),
				_: 3
			}, 16, [
				"id",
				"as",
				"as-child",
				"present",
				"disable-outside-pointer-events",
				"aria-describedby",
				"aria-labelledby",
				"data-state"
			])]),
			_: 3
		}, 8, ["trapped", "present"]));
	}
}), Ee = /* @__PURE__ */ t({
	__name: "DialogContentModal",
	props: {
		forceMount: {
			type: Boolean,
			required: !1
		},
		trapFocus: {
			type: Boolean,
			required: !1
		},
		disableOutsidePointerEvents: {
			type: Boolean,
			required: !1,
			default: !0
		},
		asChild: {
			type: Boolean,
			required: !1
		},
		as: {
			type: null,
			required: !1
		},
		present: {
			type: Boolean,
			required: !0
		}
	},
	emits: [
		"escapeKeyDown",
		"pointerDownOutside",
		"focusOutside",
		"interactOutside",
		"openAutoFocus",
		"closeAutoFocus"
	],
	setup(e, { emit: t }) {
		let n = e, o = t, s = _e(), c = he(o), { forwardRef: l, currentElement: d } = Y(), f = O(() => n.present ? d.value : void 0);
		ue(f);
		let p = O(() => {
			let { present: e, ...t } = n;
			return t;
		});
		return a(() => n.present, (e, t) => {
			!e && t && s.triggerElement.value?.focus();
		}), (t, a) => (r(), x(Te, T({
			...p.value,
			...D(c)
		}, {
			ref: D(l),
			present: e.present,
			"trap-focus": D(s).open.value,
			"disable-outside-pointer-events": n.disableOutsidePointerEvents,
			onCloseAutoFocus: a[0] ||= (e) => {
				e.defaultPrevented || (e.preventDefault(), D(s).triggerElement.value?.focus());
			},
			onPointerDownOutside: a[1] ||= (e) => {
				let t = e.detail.originalEvent, n = t.button === 0 && t.ctrlKey === !0;
				(t.button === 2 || n) && e.preventDefault();
			},
			onFocusOutside: a[2] ||= (e) => {
				e.preventDefault();
			}
		}), {
			default: i(() => [u(t.$slots, "default")]),
			_: 3
		}, 16, [
			"present",
			"trap-focus",
			"disable-outside-pointer-events"
		]));
	}
}), De = /* @__PURE__ */ t({
	__name: "DialogContentNonModal",
	props: {
		forceMount: {
			type: Boolean,
			required: !1
		},
		trapFocus: {
			type: Boolean,
			required: !1
		},
		disableOutsidePointerEvents: {
			type: Boolean,
			required: !1
		},
		asChild: {
			type: Boolean,
			required: !1
		},
		as: {
			type: null,
			required: !1
		},
		present: {
			type: Boolean,
			required: !0
		}
	},
	emits: [
		"escapeKeyDown",
		"pointerDownOutside",
		"focusOutside",
		"interactOutside",
		"openAutoFocus",
		"closeAutoFocus"
	],
	setup(e, { emit: t }) {
		let n = e, o = he(t);
		Y();
		let s = _e(), c = L(!1), l = L(!1), d = O(() => {
			let { present: e, ...t } = n;
			return t;
		});
		return a(() => n.present, (e, t) => {
			!e && t && (c.value || s.triggerElement.value?.focus(), c.value = !1, l.value = !1);
		}), (t, n) => (r(), x(Te, T({
			...d.value,
			...D(o)
		}, {
			present: e.present,
			"trap-focus": !1,
			"disable-outside-pointer-events": !1,
			onCloseAutoFocus: n[0] ||= (e) => {
				e.defaultPrevented || (c.value || D(s).triggerElement.value?.focus(), e.preventDefault()), c.value = !1, l.value = !1;
			},
			onInteractOutside: n[1] ||= (e) => {
				e.defaultPrevented || (c.value = !0, e.detail.originalEvent.type === "pointerdown" && (l.value = !0));
				let t = e.target;
				D(s).triggerElement.value?.contains(t) && e.preventDefault(), e.detail.originalEvent.type === "focusin" && l.value && e.preventDefault();
			}
		}), {
			default: i(() => [u(t.$slots, "default")]),
			_: 3
		}, 16, ["present"]));
	}
}), Oe = /* @__PURE__ */ t({
	__name: "DialogContent",
	props: {
		forceMount: {
			type: Boolean,
			required: !1
		},
		disableOutsidePointerEvents: {
			type: Boolean,
			required: !1,
			default: void 0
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
		"interactOutside",
		"openAutoFocus",
		"closeAutoFocus"
	],
	setup(e, { emit: t }) {
		let n = e, a = t, s = _e(), c = he(a), { forwardRef: l } = Y(), d = O(() => n.forceMount || !s.unmountOnHide.value);
		return (t, a) => (r(), x(D(pe), {
			present: D(s).open.value,
			"force-mount": d.value
		}, {
			default: i(({ present: a }) => [D(s).modal.value ? o((r(), x(Ee, T({
				key: 0,
				ref: D(l),
				present: !d.value || a
			}, {
				...n,
				...D(c),
				...t.$attrs
			}), {
				default: i(() => [u(t.$slots, "default")]),
				_: 3
			}, 16, ["present"])), [[F, e.forceMount || D(s).unmountOnHide.value || a]]) : o((r(), x(De, T({
				key: 1,
				ref: D(l),
				present: !d.value || a
			}, {
				...n,
				...D(c),
				...t.$attrs
			}), {
				default: i(() => [u(t.$slots, "default")]),
				_: 3
			}, 16, ["present"])), [[F, e.forceMount || D(s).unmountOnHide.value || a]])]),
			_: 3
		}, 8, ["present", "force-mount"]));
	}
}), ke = /* @__PURE__ */ t({
	__name: "DialogDescription",
	props: {
		asChild: {
			type: Boolean,
			required: !1
		},
		as: {
			type: null,
			required: !1,
			default: "p"
		}
	},
	setup(e) {
		let t = e;
		Y();
		let n = _e();
		return (e, a) => (r(), x(D(J), T(t, { id: D(n).descriptionId }), {
			default: i(() => [u(e.$slots, "default")]),
			_: 3
		}, 16, ["id"]));
	}
}), Ae = /* @__PURE__ */ t({
	__name: "DialogOverlayImpl",
	props: {
		asChild: {
			type: Boolean,
			required: !1
		},
		as: {
			type: null,
			required: !1
		},
		present: {
			type: Boolean,
			required: !1,
			default: !0
		}
	},
	setup(e) {
		let t = e, n = _e(), o = se(t.present);
		return a(() => t.present, (e) => o.value = e), Y(), (t, a) => (r(), x(D(J), {
			as: e.as,
			"as-child": e.asChild,
			"data-state": D(n).open.value ? "open" : "closed",
			style: { "pointer-events": "auto" },
			onPointerdown: a[0] ||= E(() => {}, [
				"left",
				"self",
				"prevent"
			])
		}, {
			default: i(() => [u(t.$slots, "default")]),
			_: 3
		}, 8, [
			"as",
			"as-child",
			"data-state"
		]));
	}
}), je = /* @__PURE__ */ t({
	__name: "DialogOverlay",
	props: {
		forceMount: {
			type: Boolean,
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
	setup(e) {
		let t = e, n = _e(), { forwardRef: a } = Y(), s = O(() => t.forceMount || !n.unmountOnHide.value);
		return (t, c) => D(n)?.modal.value ? (r(), x(D(pe), {
			key: 0,
			present: D(n).open.value,
			"force-mount": s.value
		}, {
			default: i(({ present: r }) => [o(d(Ae, T(t.$attrs, {
				ref: D(a),
				as: e.as,
				"as-child": e.asChild,
				present: !s.value || r
			}), {
				default: i(() => [u(t.$slots, "default")]),
				_: 3
			}, 16, [
				"as",
				"as-child",
				"present"
			]), [[F, e.forceMount || D(n).unmountOnHide.value || r]])]),
			_: 3
		}, 8, ["present", "force-mount"])) : p("v-if", !0);
	}
}), Me = /* @__PURE__ */ t({
	__name: "DialogPortal",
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
		return (e, n) => (r(), x(D(de), b(f(t)), {
			default: i(() => [u(e.$slots, "default")]),
			_: 3
		}, 16));
	}
}), Ne = /* @__PURE__ */ t({
	__name: "DialogTitle",
	props: {
		asChild: {
			type: Boolean,
			required: !1
		},
		as: {
			type: null,
			required: !1,
			default: "h2"
		}
	},
	setup(e) {
		let t = e, n = _e();
		return Y(), (e, a) => (r(), x(D(J), T(t, { id: D(n).titleId }), {
			default: i(() => [u(e.$slots, "default")]),
			_: 3
		}, 16, ["id"]));
	}
}), [Pe, Fe] = /*#__PURE__*/ q("AlertDialogContent"), Ie = /* @__PURE__ */ t({
	__name: "AlertDialogContent",
	props: {
		forceMount: {
			type: Boolean,
			required: !1
		},
		disableOutsidePointerEvents: {
			type: Boolean,
			required: !1,
			default: void 0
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
		"interactOutside",
		"openAutoFocus",
		"closeAutoFocus"
	],
	setup(t, { emit: n }) {
		let a = t, o = he(n);
		Y();
		let s = L();
		return Fe({ onCancelElementChange: (e) => {
			s.value = e;
		} }), (t, n) => (r(), x(D(Oe), T({
			...a,
			...D(o)
		}, {
			role: "alertdialog",
			onPointerDownOutside: n[0] ||= E(() => {}, ["prevent"]),
			onInteractOutside: n[1] ||= E(() => {}, ["prevent"]),
			onOpenAutoFocus: n[2] ||= () => {
				e(() => {
					s.value?.focus({ preventScroll: !0 });
				});
			}
		}), {
			default: i(() => [u(t.$slots, "default")]),
			_: 3
		}, 16));
	}
}), Le = /* @__PURE__ */ t({
	__name: "AlertDialogCancel",
	props: {
		asChild: {
			type: Boolean,
			required: !1
		},
		as: {
			type: null,
			required: !1,
			default: "button"
		}
	},
	setup(e) {
		let t = e, n = Pe(), { forwardRef: a, currentElement: o } = Y();
		return c(() => {
			n.onCancelElementChange(o.value);
		}), (e, n) => (r(), x(D(be), T(t, { ref: D(a) }), {
			default: i(() => [u(e.$slots, "default")]),
			_: 3
		}, 16));
	}
}), Re = /* @__PURE__ */ t({
	__name: "AlertDialogDescription",
	props: {
		asChild: {
			type: Boolean,
			required: !1
		},
		as: {
			type: null,
			required: !1,
			default: "p"
		}
	},
	setup(e) {
		let t = e;
		return Y(), (e, n) => (r(), x(D(ke), b(f(t)), {
			default: i(() => [u(e.$slots, "default")]),
			_: 3
		}, 16));
	}
}), ze = /* @__PURE__ */ t({
	__name: "AlertDialogOverlay",
	props: {
		forceMount: {
			type: Boolean,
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
	setup(e) {
		let t = e;
		return Y(), (e, n) => (r(), x(D(je), b(f(t)), {
			default: i(() => [u(e.$slots, "default")]),
			_: 3
		}, 16));
	}
}), Be = /* @__PURE__ */ t({
	__name: "AlertDialogPortal",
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
		return (e, n) => (r(), x(D(de), b(f(t)), {
			default: i(() => [u(e.$slots, "default")]),
			_: 3
		}, 16));
	}
}), Ve = /* @__PURE__ */ t({
	__name: "AlertDialogRoot",
	props: {
		open: {
			type: Boolean,
			required: !1
		},
		defaultOpen: {
			type: Boolean,
			required: !1
		},
		unmountOnHide: {
			type: Boolean,
			required: !1
		}
	},
	emits: ["update:open"],
	setup(e, { emit: t }) {
		let n = le(e, t);
		return Y(), (e, t) => (r(), x(D(ye), T(D(n), { modal: !0 }), {
			default: i((t) => [u(e.$slots, "default", b(f(t)))]),
			_: 3
		}, 16));
	}
}), He = /* @__PURE__ */ t({
	__name: "AlertDialogTitle",
	props: {
		asChild: {
			type: Boolean,
			required: !1
		},
		as: {
			type: null,
			required: !1,
			default: "h2"
		}
	},
	setup(e) {
		let t = e;
		return Y(), (e, n) => (r(), x(D(Ne), b(f(t)), {
			default: i(() => [u(e.$slots, "default")]),
			_: 3
		}, 16));
	}
}), Ue = ["aria-label", "aria-busy"], We = { class: "cursor-pagination__layout" }, Ge = {
	class: "cursor-pagination__count",
	"aria-live": "polite"
}, Ke = { class: "cursor-pagination__actions" }, qe = ["disabled"], Je = ["disabled"], Ye = ["disabled"], Xe = /*#__PURE__*/ I(/* @__PURE__ */ t({
	__name: "CursorPagination",
	props: {
		hasPrevious: { type: Boolean },
		nextCursor: {},
		itemCount: {},
		hasCursor: {
			type: Boolean,
			default: !1
		},
		busy: {
			type: Boolean,
			default: !1
		},
		label: { default: "列表分页" }
	},
	emits: [
		"previous",
		"next",
		"first"
	],
	setup(e, { emit: t }) {
		let n = e, i = t;
		function a() {
			!n.busy && n.hasPrevious && i("previous");
		}
		function o() {
			!n.busy && n.nextCursor && i("next");
		}
		function s() {
			!n.busy && n.hasCursor && i("first");
		}
		return (t, n) => (r(), R("nav", {
			class: "cursor-pagination",
			"aria-label": e.label,
			"aria-busy": e.busy
		}, [S("div", We, [S("span", Ge, "本页 " + k(e.itemCount) + " 个", 1), S("div", Ke, [
			e.hasCursor ? (r(), R("button", {
				key: 0,
				type: "button",
				class: "cursor-pagination__first",
				"data-cursor-first": "",
				disabled: e.busy,
				onClick: s
			}, "返回首页", 8, qe)) : p("", !0),
			S("button", {
				type: "button",
				"data-cursor-previous": "",
				disabled: e.busy || !e.hasPrevious,
				onClick: a
			}, "上一页", 8, Je),
			S("button", {
				type: "button",
				"data-cursor-next": "",
				disabled: e.busy || !e.nextCursor,
				onClick: o
			}, "下一页", 8, Ye)
		])])], 8, Ue));
	}
}), [["__scopeId", "data-v-07618f56"]]), Ze = {
	plan_check: "查询套餐",
	token_refresh: "刷新 AT",
	password_setup: "补密码",
	twofa_setup: "补 2FA",
	codex_retry: "补 Codex",
	account_completion: "组合补全"
}, Qe = (e) => e === "active" || e === "settling" ? "active" : [
	"paused",
	"cancel_requested",
	"stop_requested"
].includes(e) ? "warning" : "neutral", $e = {
	active: "执行中",
	paused: "已暂停",
	cancel_requested: "取消中",
	stop_requested: "停止中",
	ended: "已结束"
}, et = {
	...$e,
	settling: "汇总中",
	completed: "已完成",
	preparing: "准备中"
}, tt = [
	"success",
	"partial_success",
	"failed",
	"not_executed",
	"cancelled"
], nt = [
	"attention_required",
	"request_unknown",
	"manual_reconcile",
	"unknown",
	"unconfirmed"
];
function rt(e) {
	return e && typeof e == "object" && !Array.isArray(e) ? e : {};
}
function it(e) {
	return typeof e == "number" && Number.isFinite(e) && e >= 0 ? e : null;
}
function at(e, t = "—") {
	return e == null || e === "" ? t : String(e);
}
function ot(e, t) {
	return e.map((e) => {
		let n = rt(e.summary ?? e.counts), r = {};
		for (let [e, t] of Object.entries(n)) it(t) !== null && (r[e] = t);
		let i = it(e.target_count), a = i === 0 || Object.keys(r).length > 0;
		for (let e of nt) e in r && (r.failed = (r.failed || 0) + r[e], delete r[e]);
		let o = rt(e.control), s = rt(e.operation), c = o.paused ?? e.is_paused ? "paused" : at(o.state ?? e.control_state ?? e.state, "preparing"), l = at(s.key ?? e.operation_key ?? e.action_key), u = e.id, d = a ? tt.reduce((e, t) => e + (r[t] || 0), 0) : null, f = i === null || d === null ? null : i === 0 ? 0 : Math.min(100, Math.round(100 * d / i));
		return {
			id: u,
			name: at(e.name ?? e.title, `批次 #${u}`),
			operation: Ze[l] || l,
			state: c,
			status: et[c] || c,
			counts: r,
			known: a,
			done: d,
			total: i,
			percent: f,
			createdAt: t(e.created_at)
		};
	});
}
function st(e) {
	let t = it(e.success_targets), n = it(e.partial_success_targets), r = it(e.failed_targets), i = it(e.attention_targets);
	i !== null && r !== null && (r += i);
	let a = t !== null && n !== null && r !== null ? t + n + r : null;
	return {
		success: t,
		partial: n,
		failed: r,
		total: a
	};
}
function ct(e, t) {
	return (100 * e / t).toFixed(1);
}
function lt(e, t) {
	let n = it(e.total_batches), r = it(e.paused_batches), i = it(e.ended_batches), a = st(e);
	return [
		{
			key: "total_batches",
			label: "批次总数",
			value: n,
			unit: "批",
			tone: "neutral",
			detail: t ? "当前筛选" : "全部批次"
		},
		{
			key: "active_batches",
			label: "执行中",
			value: it(e.active_batches),
			unit: "批",
			tone: "active",
			detail: r === null ? "" : `已暂停 ${r.toLocaleString("zh-CN")}`
		},
		{
			key: "ended_batches",
			label: "已结束",
			value: i,
			unit: "批",
			tone: "neutral",
			detail: i !== null && n ? `占 ${ct(i, n)}%` : ""
		},
		{
			key: "success_targets",
			label: "成功账号",
			value: a.success,
			unit: "个",
			tone: "success",
			detail: a.partial === null ? "" : `部分成功 ${a.partial.toLocaleString("zh-CN")}`
		},
		{
			key: "failed_targets",
			label: "失败账号",
			value: a.failed,
			unit: "个",
			tone: "warning",
			detail: a.failed !== null && a.total ? `占 ${ct(a.failed, a.total)}%` : ""
		},
		{
			key: "success_rate",
			label: "成功率",
			value: a.total && a.success !== null ? 100 * a.success / a.total : null,
			unit: "%",
			tone: "success",
			detail: "",
			available: a.total !== null
		}
	].filter((e) => e.value !== null || e.available).map((e) => ({
		...e,
		display: e.value === null ? "—" : e.key === "success_rate" ? e.value.toFixed(1) : e.value.toLocaleString("zh-CN")
	}));
}
function ut(e) {
	let { success: t, partial: n, failed: r, total: i } = st(e);
	return i ? [
		{
			key: "success",
			label: "成功",
			value: t
		},
		{
			key: "partial",
			label: "部分成功",
			value: n
		},
		{
			key: "failed",
			label: "失败",
			value: r
		}
	].map((e) => ({
		...e,
		width: `${100 * e.value / i}%`
	})) : [];
}
function dt(e) {
	return [
		["q", e.q ? `批次：${e.q}` : ""],
		["operation", e.operation ? `操作：${Ze[e.operation] || e.operation}` : ""],
		["state", e.state ? `状态：${$e[e.state] || e.state}` : ""],
		["date", e.created_from || e.created_to ? `创建日期：${e.created_from || "不限"} 至 ${e.created_to || "不限"}` : ""]
	].filter(([, e]) => e).map(([e, t]) => ({
		key: e,
		label: t,
		removeLabel: `移除${t}`
	}));
}
// src/features/bulk/BulkListFilters.vue?vue&type=script&setup=true&lang.ts
var ft = { class: "bl-col-name" }, pt = { class: "list-filter-actions" }, mt = ["disabled"], ht = { class: "list-filter-options" }, gt = { class: "list-filter-option" }, _t = ["checked"], vt = [
	"value",
	"checked",
	"onChange",
	"onClick"
], yt = { class: "list-filter-actions" }, bt = ["disabled"], xt = { class: "list-filter-options" }, St = { class: "list-filter-option" }, Ct = ["checked"], wt = [
	"value",
	"checked",
	"onChange",
	"onClick"
], Tt = { class: "list-filter-actions" }, Et = ["disabled"], Dt = { class: "bl-filter-fields" }, Ot = ["value"], kt = ["value"], At = { class: "list-filter-actions" }, jt = ["disabled"], Mt = /*#__PURE__*/ I(/* @__PURE__ */ t({
	__name: "BulkListFilters",
	props: {
		navigation: {},
		view: {}
	},
	emits: ["apply", "remove"],
	setup(e, { expose: t, emit: n }) {
		let c = e, l = n, u = L(null), f = L("");
		a(() => c.navigation.q, (e) => {
			f.value = e || "";
		}, { immediate: !0 }), a(() => c.view, () => {
			u.value = null;
		});
		function p(e) {
			l("remove", e);
		}
		function m(e, t) {
			l("apply", { [e]: t });
		}
		function _(e, t, n) {
			n.detail <= 0 || (m(e, t), u.value = null);
		}
		function v() {
			l("apply", { q: f.value.trim() }), u.value = null;
		}
		return t({ close: () => {
			u.value = null;
		} }), (t, n) => (r(), R(g, null, [
			S("th", ft, [d(V, {
				label: "批次名称或编号",
				"trigger-label": "批次",
				active: !!e.navigation.q,
				summary: e.navigation.q,
				open: u.value === "q",
				"onUpdate:open": n[2] ||= (e) => u.value = e ? "q" : null
			}, {
				default: i(() => [S("form", {
					class: "bl-filter-fields",
					onSubmit: E(v, ["prevent"])
				}, [S("label", null, [n[20] ||= z("名称或批次号", -1), o(S("input", {
					"onUpdate:modelValue": n[0] ||= (e) => f.value = e,
					type: "search",
					placeholder: "搜索批次名称或编号",
					autocomplete: "off"
				}, null, 512), [[j, f.value]])]), S("div", pt, [S("button", {
					type: "button",
					disabled: !e.navigation.q && !f.value,
					onClick: n[1] ||= (e) => {
						p("q"), u.value = null;
					}
				}, "清除此列", 8, mt), n[21] ||= S("button", {
					class: "list-filter-primary",
					type: "submit"
				}, "完成", -1)])], 32)]),
				_: 1
			}, 8, [
				"active",
				"summary",
				"open"
			])]),
			S("th", null, [d(V, {
				label: "操作类型",
				active: !!e.navigation.operation,
				summary: D(Ze)[e.navigation.operation || ""] || e.navigation.operation,
				open: u.value === "operation",
				"onUpdate:open": n[7] ||= (e) => u.value = e ? "operation" : null
			}, {
				default: i(() => [S("fieldset", ht, [
					n[23] ||= S("legend", { class: "ui-sr-only" }, "操作类型", -1),
					S("label", gt, [S("input", {
						type: "radio",
						name: "bulk-list-operation",
						value: "",
						checked: !e.navigation.operation,
						onChange: n[3] ||= (e) => m("operation", ""),
						onClick: n[4] ||= (e) => _("operation", "", e)
					}, null, 40, _t), n[22] ||= z("全部操作", -1)]),
					(r(!0), R(g, null, s(D(Ze), (t, n) => (r(), R("label", {
						class: "list-filter-option",
						key: n
					}, [S("input", {
						type: "radio",
						name: "bulk-list-operation",
						value: n,
						checked: e.navigation.operation === n,
						onChange: (e) => m("operation", n),
						onClick: (e) => _("operation", n, e)
					}, null, 40, vt), z(k(t), 1)]))), 128))
				]), S("div", yt, [S("button", {
					type: "button",
					disabled: !e.navigation.operation,
					onClick: n[5] ||= (e) => {
						p("operation"), u.value = null;
					}
				}, "清除此列", 8, bt), S("button", {
					type: "button",
					class: "list-filter-primary",
					onClick: n[6] ||= (e) => u.value = null
				}, "完成")])]),
				_: 1
			}, 8, [
				"active",
				"summary",
				"open"
			])]),
			S("th", null, [d(V, {
				label: "状态",
				active: !!e.navigation.state,
				summary: D($e)[e.navigation.state || ""] || e.navigation.state,
				open: u.value === "state",
				"onUpdate:open": n[12] ||= (e) => u.value = e ? "state" : null
			}, {
				default: i(() => [S("fieldset", xt, [
					n[25] ||= S("legend", { class: "ui-sr-only" }, "运行状态", -1),
					S("label", St, [S("input", {
						type: "radio",
						name: "bulk-list-state",
						value: "",
						checked: !e.navigation.state,
						onChange: n[8] ||= (e) => m("state", ""),
						onClick: n[9] ||= (e) => _("state", "", e)
					}, null, 40, Ct), n[24] ||= z("全部状态", -1)]),
					(r(!0), R(g, null, s(D($e), (t, n) => (r(), R("label", {
						class: "list-filter-option",
						key: n
					}, [S("input", {
						type: "radio",
						name: "bulk-list-state",
						value: n,
						checked: e.navigation.state === n,
						onChange: (e) => m("state", n),
						onClick: (e) => _("state", n, e)
					}, null, 40, wt), z(k(t), 1)]))), 128))
				]), S("div", Tt, [S("button", {
					type: "button",
					disabled: !e.navigation.state,
					onClick: n[10] ||= (e) => {
						p("state"), u.value = null;
					}
				}, "清除此列", 8, Et), S("button", {
					type: "button",
					class: "list-filter-primary",
					onClick: n[11] ||= (e) => u.value = null
				}, "完成")])]),
				_: 1
			}, 8, [
				"active",
				"summary",
				"open"
			])]),
			n[28] ||= S("th", null, "完成进度", -1),
			n[29] ||= S("th", null, "当前结果", -1),
			S("th", null, [d(V, {
				label: "创建时间",
				active: !!(e.navigation.created_from || e.navigation.created_to),
				summary: `${e.navigation.created_from || "不限"} 至 ${e.navigation.created_to || "不限"}`,
				open: u.value === "date",
				"onUpdate:open": n[19] ||= (e) => u.value = e ? "date" : null
			}, {
				default: i(() => [S("div", Dt, [
					S("label", null, [n[26] ||= z("开始日期", -1), S("input", {
						type: "date",
						value: e.navigation.created_from,
						onChange: n[13] ||= (e) => m("created_from", e.target.value),
						onKeydown: n[14] ||= h(E((e) => u.value = null, ["prevent"]), ["enter"])
					}, null, 40, Ot)]),
					S("label", null, [n[27] ||= z("截止日期", -1), S("input", {
						type: "date",
						value: e.navigation.created_to,
						onChange: n[15] ||= (e) => m("created_to", e.target.value),
						onKeydown: n[16] ||= h(E((e) => u.value = null, ["prevent"]), ["enter"])
					}, null, 40, kt)]),
					S("div", At, [S("button", {
						type: "button",
						disabled: !(e.navigation.created_from || e.navigation.created_to),
						onClick: n[17] ||= (e) => {
							p("date"), u.value = null;
						}
					}, "清除此列", 8, jt), S("button", {
						type: "button",
						class: "list-filter-primary",
						onClick: n[18] ||= (e) => u.value = null
					}, "完成")])
				])]),
				_: 1
			}, 8, [
				"active",
				"summary",
				"open"
			])]),
			n[30] ||= S("th", null, "操作", -1)
		], 64));
	}
}), [["__scopeId", "data-v-1c777e54"]]), Nt = { class: "ui-table ui-table--sticky-end bl-table" }, Pt = ["data-bulk-row"], Ft = { class: "bl-col-name" }, It = [
	"disabled",
	"title",
	"onClick"
], Lt = ["title"], Rt = { "data-bulk-progress": "" }, zt = { class: "bl-progress-copy" }, Bt = [
	"value",
	"max",
	"aria-label"
], Vt = {
	key: 1,
	class: "bl-secondary"
}, Ht = { class: "bl-results" }, Ut = ["disabled", "onClick"], Wt = ["disabled", "onClick"], Gt = { class: "bl-date" }, Kt = ["disabled", "onClick"], qt = /*#__PURE__*/ I(/* @__PURE__ */ t({
	__name: "BulkListTable",
	props: {
		rows: {},
		stale: { type: Boolean },
		loading: { type: Boolean },
		error: {},
		filtered: { type: Boolean }
	},
	emits: [
		"open",
		"report",
		"create"
	],
	setup(e, { emit: t }) {
		let n = t;
		return (t, a) => (r(), R("table", Nt, [S("thead", null, [S("tr", null, [u(t.$slots, "default", {}, void 0, !0)])]), S("tbody", null, [(r(!0), R(g, null, s(e.rows, (t) => (r(), R("tr", {
			key: t.id,
			"data-bulk-row": t.id
		}, [
			S("td", Ft, [S("button", {
				type: "button",
				class: "ui-link bl-name",
				"data-bulk-open": "",
				disabled: e.stale,
				title: t.name,
				onClick: (e) => n("open", t.id)
			}, k(t.name), 9, It), S("span", {
				class: "bl-secondary",
				title: `批次 #${t.id}`
			}, "#" + k(t.id), 9, Lt)]),
			S("td", null, k(t.operation), 1),
			S("td", null, [S("span", { class: _(["ui-badge bl-status", `ui-badge--${D(Qe)(t.state)}`]) }, k(t.status), 3)]),
			S("td", Rt, [t.total !== null && t.done !== null ? (r(), R(g, { key: 0 }, [S("span", zt, [z(k(t.done) + " / " + k(t.total) + " ", 1), S("span", null, k(t.percent) + "%", 1)]), S("progress", {
				value: t.done,
				max: Math.max(1, t.total),
				"aria-label": `已结束 ${t.done} 个，共 ${t.total} 个`
			}, null, 8, Bt)], 64)) : (r(), R("span", Vt, k(t.total === null ? "名单准备中" : "结果待汇总"), 1))]),
			S("td", null, [S("div", Ht, [S("button", {
				type: "button",
				class: "bl-result is-success",
				"data-bulk-result": "success",
				disabled: e.stale || !t.counts.success,
				onClick: (e) => n("open", t.id, "success")
			}, " 成功 " + k(t.known ? t.counts.success || 0 : "—"), 9, Ut), S("button", {
				type: "button",
				class: "bl-result is-failed",
				"data-bulk-result": "failed",
				disabled: e.stale || !t.counts.failed,
				onClick: (e) => n("open", t.id, "failed")
			}, " 失败 " + k(t.known ? t.counts.failed || 0 : "—"), 9, Wt)])]),
			S("td", Gt, k(t.createdAt), 1),
			S("td", null, [S("button", {
				type: "button",
				class: "ui-link",
				"data-bulk-report": "",
				disabled: e.stale,
				onClick: (e) => n("report", t.id)
			}, " 查看报告 ", 8, Kt)])
		], 8, Pt))), 128)), e.rows.length ? p("", !0) : (r(), x(U, {
			key: 0,
			colspan: 7,
			loading: e.loading,
			error: e.error ? " " : "",
			"loading-title": "正在加载批次…",
			"error-title": "暂时无法读取批次",
			title: e.filtered ? "没有匹配的批次" : "还没有批次",
			text: "选择操作和账号范围，即可集中执行与追踪结果。"
		}, {
			default: i(() => [!e.loading && !e.error ? (r(), R("button", {
				key: 0,
				type: "button",
				class: "ui-button ui-button--primary",
				"data-bulk-create": "",
				onClick: a[0] ||= (e) => n("create")
			}, "新建批次")) : p("", !0)]),
			_: 1
		}, 8, [
			"loading",
			"error",
			"title"
		]))])]));
	}
}), [["__scopeId", "data-v-7bfe8bdb"]]);
// src/api/bulkList.ts
function Jt(e, t) {
	let n = /* @__PURE__ */ new Date(`${e}T00:00:00`), [r, i, a] = e.split("-").map(Number);
	if (!/^\d{4}-\d{2}-\d{2}$/.test(e) || n.getFullYear() !== r || n.getMonth() + 1 !== i || n.getDate() !== a) throw Error("创建日期无效，请调整筛选条件");
	return t && n.setDate(n.getDate() + 1), n.toISOString();
}
function Yt(e) {
	let t = new URLSearchParams({ page_size: "20" });
	return e.cursor && t.set("cursor", e.cursor), e.q && t.set("q", e.q), e.operation && t.set("operation_key[]", e.operation), e.state && t.set("control_state[]", e.state), e.created_from && t.set("created_from", Jt(e.created_from, !1)), e.created_to && t.set("created_before", Jt(e.created_to, !0)), t;
}
function Xt(e, t, n) {
	return e.request(`/batches?${Yt(t)}`, {
		method: "GET",
		signal: n
	});
}
function Zt(e) {
	if (!e || typeof e != "object" || Array.isArray(e)) throw Error("批次列表响应格式无效");
	return e;
}
function Qt(e) {
	let t = Zt(e);
	if (!Array.isArray(t.items)) throw Error("批次列表响应格式无效");
	let n = t.items.map((e) => {
		let t = Zt(e), n = Number.isSafeInteger(t.id) ? String(t.id) : t.id;
		if (typeof n != "string" || !/^[1-9]\d*$/.test(n)) throw Error("批次编号无效");
		return {
			...t,
			id: n
		};
	}), r = t.next_cursor ?? (t.page == null ? null : Zt(t.page).next_cursor);
	if (r != null && typeof r != "string") throw Error("批次分页响应格式无效");
	return {
		items: n,
		summary: t.summary == null ? {} : Zt(t.summary),
		nextCursor: r || null
	};
}
// src/features/bulk/useBulkList.ts
var $t = [
	"q",
	"operation",
	"state",
	"created_from",
	"created_to"
];
function en(e) {
	let t = {
		tab: "bulk",
		view: "list",
		cursor: e.cursor || ""
	};
	for (let n of $t) t[n] = e[n] || "";
	return t;
}
function tn(e, t) {
	let n = C(en(e())), r = C(null), i = C([]), o = O(() => i.value.length > 0), s = L(!1), c = L(!1), u = L(""), d = !1, f, p;
	function m() {
		f?.abort(), f = void 0, p = void 0, c.value = !1;
	}
	function h(e) {
		return e.cursor === n.value.cursor && $t.every((t) => e[t] === n.value[t]) ? !1 : (m(), n.value = e, r.value = null, u.value = "", !0);
	}
	function g(i = !1, a) {
		if (d || !s.value || e().view !== "list") return Promise.resolve();
		if (p) return i || (c.value = !0), p;
		let o = new AbortController();
		return f = o, c.value = !i || !r.value, p = (async () => {
			try {
				let e = await Xt(t.api, n.value, o.signal);
				if (o.signal.aborted || a && !a()) return;
				let s = r.value, c = Qt(e);
				r.value = c, u.value = "", i && s && (s.items.length !== c.items.length || s.items.some((e, t) => e.id !== c.items[t]?.id)) && t.callbacks.notify?.("批次列表已更新");
			} catch (e) {
				if (o.signal.aborted || e instanceof Error && e.name === "AbortError") return;
				u.value = e instanceof Error ? e.message : "读取批次失败，请重试", e instanceof Error && "status" in e && e.status === 401 && !u.value.includes("登录") && (u.value += "，请重新登录后返回");
			}
		})().finally(() => {
			f === o && (f = void 0, p = void 0, c.value = !1);
		}), p;
	}
	function _(e) {
		return h(en({
			...n.value,
			...e
		})), t.callbacks.updateNavigation(e), g();
	}
	function y(e) {
		return i.value = [], _({
			...e,
			cursor: ""
		});
	}
	function b(e) {
		return y(e === "date" ? {
			created_from: "",
			created_to: ""
		} : { [e]: "" });
	}
	function x() {
		if (!s.value || c.value || !r.value?.nextCursor) return;
		let e = r.value.nextCursor;
		return i.value = [...i.value, n.value.cursor || ""], _({ cursor: e });
	}
	function S() {
		let e = i.value;
		if (s.value && !c.value && e.length) return i.value = e.slice(0, -1), _({ cursor: e[e.length - 1] });
	}
	function w() {
		if (s.value && !c.value && n.value.cursor) return i.value = [], _({ cursor: "" });
	}
	function T(e) {
		s.value = e, e || m();
	}
	return a(e, (e) => {
		e.view === "list" ? h(en(e)) && (i.value = [], s.value && g()) : m();
	}, { deep: !0 }), l(() => {
		d = !0, m();
	}), {
		navigation: v(n),
		items: O(() => r.value?.items ?? []),
		summary: O(() => r.value?.summary ?? {}),
		nextCursor: O(() => r.value?.nextCursor ?? null),
		loading: v(c),
		visible: v(s),
		error: v(u),
		hasPrevious: o,
		stale: O(() => !r.value),
		refresh: g,
		setVisible: T,
		applyFilters: y,
		removeFilter: b,
		next: x,
		previous: S,
		first: w,
		resetFilters: () => y({
			q: "",
			operation: "",
			state: "",
			created_from: "",
			created_to: ""
		})
	};
}
// src/features/bulk/BulkList.vue?vue&type=script&setup=true&lang.ts
var nn = ["aria-busy"], rn = ["data-bulk-stat", "title"], an = { class: "bl-kpi-value" }, on = ["title"], sn = { key: 0 }, cn = ["title"], ln = ["aria-label"], un = { class: "ui-list-toolbar bl-toolbar" }, dn = { class: "ui-list-toolbar__main bl-toolbar-main" }, fn = {
	key: 0,
	class: "ui-list-count"
}, pn = { class: "ui-list-toolbar__actions" }, mn = ["disabled"], hn = {
	key: 1,
	class: "ui-list-feedback is-error bl-error",
	role: "alert"
}, gn = ["disabled"], _n = ["disabled"], vn = ["disabled"], yn = /*#__PURE__*/ I(/* @__PURE__ */ t({
	__name: "BulkList",
	props: {
		navigation: {},
		deps: {}
	},
	setup(e, { expose: t }) {
		let n = e, a = tn(() => n.navigation, n.deps), { navigation: o, items: c, summary: l, nextCursor: u, loading: f, visible: m, error: h, hasPrevious: v, stale: y } = a, b = L(), C = L(), w = O(() => ot(c.value, (e) => n.deps.callbacks.formatDateTime(e))), T = O(() => dt(o.value)), E = O(() => lt(l.value, T.value.length > 0)), A = O(() => ut(l.value));
		function j(e, t) {
			m.value && !y.value && n.deps.callbacks.navigate("detail", {
				batch_id: e,
				...t ? { result_state: t } : {}
			});
		}
		function M(e) {
			m.value && !y.value && n.deps.callbacks.navigate("detail", { batch_id: e }, !0);
		}
		function P() {
			let e = window.getSelection();
			return y.value || !(e?.toString() && C.value?.contains(e.anchorNode));
		}
		async function F(e = !1) {
			P() && await a.refresh(e, P);
		}
		function I(e) {
			e || b.value?.close(), a.setVisible(e);
		}
		return t({
			refresh: F,
			setVisible: I
		}), (t, m) => (r(), R("section", {
			class: "ui-list bl-root",
			"aria-label": "批次列表",
			"aria-busy": D(f)
		}, [
			E.value.length ? (r(), R("div", {
				key: 0,
				class: "bl-kpis",
				style: N({ "--bl-kpi-count": E.value.length }),
				"aria-label": "当前筛选范围的全部批次统计",
				title: "统计覆盖当前筛选范围的全部批次；同一账号在不同批次分别计数，批次内取账号当前结果。"
			}, [(r(!0), R(g, null, s(E.value, (e) => (r(), R("div", {
				key: e.key,
				class: _(["bl-kpi", `is-${e.tone}`]),
				"data-bulk-stat": e.key,
				title: e.key === "success_rate" ? "成功率 = 成功 ÷（成功 + 部分成功 + 失败），不含待执行、取消和未执行。" : void 0
			}, [
				S("span", null, k(e.label), 1),
				S("div", an, [S("strong", { title: e.display }, [z(k(e.display), 1), e.value === null ? p("", !0) : (r(), R("small", sn, k(e.unit), 1))], 8, on), e.detail ? (r(), R("span", {
					key: 0,
					class: "bl-kpi-detail",
					title: e.detail
				}, k(e.detail), 9, cn)) : p("", !0)]),
				e.key === "success_rate" && A.value.length ? (r(), R("span", {
					key: 0,
					class: "bl-kpi-rail",
					role: "img",
					"aria-label": A.value.map((e) => `${e.label} ${e.value}`).join("，")
				}, [(r(!0), R(g, null, s(A.value, (e) => (r(), R("i", {
					key: e.key,
					class: _(`is-${e.key}`),
					style: N({ width: e.width }),
					"aria-hidden": "true"
				}, null, 6))), 128))], 8, ln)) : p("", !0)
			], 10, rn))), 128))], 4)) : p("", !0),
			S("div", un, [S("div", dn, [D(l).total_batches == null ? p("", !0) : (r(), R("span", fn, k(Number(D(l).total_batches).toLocaleString("zh-CN")) + " 批", 1)), d(H, {
				items: T.value,
				onRemove: D(a).removeFilter
			}, null, 8, ["items", "onRemove"])]), S("div", pn, [
				T.value.length ? (r(), R("button", {
					key: 0,
					type: "button",
					class: "ui-link",
					onClick: m[0] ||= (...e) => D(a).resetFilters && D(a).resetFilters(...e)
				}, "清除筛选")) : p("", !0),
				S("button", {
					type: "button",
					class: "ui-button ui-refresh-button",
					disabled: D(f),
					onClick: m[1] ||= (e) => D(a).refresh()
				}, k(D(f) ? "刷新中…" : "刷新"), 9, mn),
				S("button", {
					type: "button",
					class: "ui-button ui-button--primary",
					onClick: m[2] ||= (t) => e.deps.callbacks.navigate("create")
				}, "新建批次")
			])]),
			D(h) ? (r(), R("div", hn, [
				S("span", null, k(D(h)), 1),
				S("button", {
					type: "button",
					class: "ui-link",
					disabled: D(f),
					onClick: m[3] ||= (e) => D(a).refresh()
				}, "重试", 8, gn),
				D(y) && D(o).cursor ? (r(), R("button", {
					key: 0,
					class: "ui-link",
					type: "button",
					disabled: D(f),
					onClick: m[4] ||= (...e) => D(a).first && D(a).first(...e)
				}, " 返回首页", 8, _n)) : p("", !0),
				D(y) && D(v) ? (r(), R("button", {
					key: 1,
					class: "ui-link",
					type: "button",
					disabled: D(f),
					onClick: m[5] ||= (...e) => D(a).previous && D(a).previous(...e)
				}, " 上一页 ", 8, vn)) : p("", !0)
			])) : p("", !0),
			S("div", {
				ref_key: "tableHost",
				ref: C,
				class: "ui-table-scroll bl-table-wrap",
				tabindex: "0",
				role: "region",
				"aria-label": "批次列表内容"
			}, [d(qt, {
				rows: w.value,
				stale: D(y),
				loading: D(f),
				error: D(h),
				filtered: !!T.value.length,
				onOpen: j,
				onReport: M,
				onCreate: m[6] ||= (t) => e.deps.callbacks.navigate("create")
			}, {
				default: i(() => [d(Mt, {
					ref_key: "filters",
					ref: b,
					navigation: D(o),
					view: n.navigation.view,
					onApply: D(a).applyFilters,
					onRemove: D(a).removeFilter
				}, null, 8, [
					"navigation",
					"view",
					"onApply",
					"onRemove"
				])]),
				_: 1
			}, 8, [
				"rows",
				"stale",
				"loading",
				"error",
				"filtered"
			])], 512),
			D(y) ? p("", !0) : (r(), x(Xe, {
				key: 2,
				"has-previous": D(v),
				"next-cursor": D(u),
				"item-count": D(c).length,
				"has-cursor": !!D(o).cursor,
				busy: D(f),
				label: "批次分页",
				onPrevious: D(a).previous,
				onNext: D(a).next,
				onFirst: D(a).first
			}, null, 8, [
				"has-previous",
				"next-cursor",
				"item-count",
				"has-cursor",
				"busy",
				"onPrevious",
				"onNext",
				"onFirst"
			]))
		], 8, nn));
	}
}), [["__scopeId", "data-v-6eaf034f"]]), bn = class extends Error {
	status;
	code;
	details;
	field;
	fields;
	requestId;
	retryable;
	constructor(e, t, n = "", r = {}, i = null, a = {}, o, s) {
		super(e), this.status = t, this.code = n, this.details = r, this.field = i, this.fields = a, this.requestId = o, this.retryable = s, this.name = "BulkApiError";
	}
};
function xn(e = fetch) {
	return { async request(t, n = {}) {
		if (!t.startsWith("/") || t.startsWith("//")) throw Error("批量接口路径无效");
		let r = await e("/api/bulk" + t, {
			credentials: "same-origin",
			...n
		}), i = r.headers?.get("content-type");
		if (i && !i.includes("application/json")) throw new bn(r.status === 401 || r.redirected ? "登录已失效，请重新登录后返回。" : "服务返回了非 JSON 响应", r.status);
		let a = await r.json().catch(() => null), o = a && typeof a == "object" && !Array.isArray(a) ? a : {};
		if (!r.ok || o.ok === !1) {
			let e = o.error && typeof o.error == "object" && !Array.isArray(o.error) ? o.error : o, t = (e) => e && typeof e == "object" && !Array.isArray(e) ? e : {};
			throw new bn(String(e.message || (typeof o.error == "string" ? o.error : "") || `请求失败（HTTP ${r.status}）`), r.status, String(e.code || o.code || ""), t(e.details || o.details), typeof e.field == "string" ? e.field : null, t(e.fields || o.fields), typeof o.request_id == "string" ? o.request_id : void 0, typeof e.retryable == "boolean" ? e.retryable : void 0);
		}
		if (typeof a != "object" || !a || Array.isArray(a) || o.ok === !0 && (!o.data || typeof o.data != "object" || Array.isArray(o.data))) throw new bn("服务返回了无效 JSON 响应", r.status);
		return o.data ?? o;
	} };
}
// src/features/bulk/contracts.ts
function Sn(e, t) {
	let n = e.pending();
	return t ? n.find((e) => e.storageKey === t.storageKey && e.key === t.key) : n[0];
}
function X(e) {
	if (typeof e != "string" || !/^[1-9]\d*$/.test(e)) throw Error("任务标识无效");
	return e;
}
// src/features/bulk/useBulkCreate.ts
var Cn = "turb_bulk_draft_v1", wn = "turb_bulk_selection_v1", Tn = (e) => JSON.parse(JSON.stringify(e)), En = (e) => e && typeof e == "object" && !Array.isArray(e) ? e : {};
function Dn(e) {
	let t = () => ({
		name: "",
		operation_key: "plan_check",
		query: e.adapter.normalize(),
		source: null,
		parameters: {},
		max_concurrency: 10
	}), n = (t) => {
		try {
			return JSON.parse(e.storage.getItem(t) || "null");
		} catch {
			return null;
		}
	}, r = L(t()), i = L(null), a = L(null), o = L({}), s = L(null), c = L(!1), u = L(!1), d = L(!1), f = L(""), p = L(""), m = L(""), h = L(0), g = /* @__PURE__ */ new Map(), _ = /* @__PURE__ */ new Set(), v = 0, y = !1, b = !0, x = !1, S = null, C = null, w = null, T = null, E, D = O(() => a.value?.operations || []), k = O(() => D.value.find((e) => e.key === r.value.operation_key)), A = O(() => String(k.value?.effective_settings?.config_revision ?? k.value?.config_revision ?? a.value?.config_revision ?? "")), j = O(() => i.value?.state || i.value?.status || ""), M = O(() => j.value === "preparing"), N = O(() => Number(a.value?.limits?.concurrency_max) || 128), P = O(() => {
		h.value;
		try {
			return e.intents.pending();
		} catch {
			return null;
		}
	}), F = O(() => P.value?.length ?? 1), I = O(() => j.value === "ready" ? Number(i.value?.target_count ?? i.value?.total_count) : r.value.source?.kind === "ids" ? r.value.source.ids.length : r.value.source ? null : s.value), R = O(() => {
		let { source: e, query: t } = r.value;
		if (e?.kind === "ids") return `已选 ${e.ids.length} 个账号`;
		if (e?.kind === "batch_targets") return `批次 #${e.batch_id} 的固定名单`;
		let n = [];
		return t.plus_scope !== "all" && n.push(G(t.archived, t.plus_scope)), t.filters.email && n.push(`邮箱含「${t.filters.email}」`), n.join("，") || "按当前筛选";
	}), z = O(() => u.value ? "正在固定账号范围…" : j.value === "ready" ? "账号范围已固定" : I.value === 0 ? "没有匹配账号" : "匹配账号数量"), B = O(() => u.value ? "正在准备本批次，请稍候" : j.value === "ready" ? "将使用这份固定名单创建批次" : I.value === 0 ? "请调整账号筛选条件" : r.value.source?.kind === "batch_targets" ? "创建时沿用原批次固定名单" : r.value.source?.kind === "ids" ? "将使用已选账号创建批次" : s.value == null ? "正在统计，创建时会核对最终数量" : `当前条件匹配 ${s.value} 个账号，将全部执行`), V = O(() => k.value?.availability?.available === !1 ? `当前设置不可用：${k.value.availability.reason || En(k.value.availability).reason_code || "请检查配置"}。请到配置页调整。` : "");
	function H() {
		try {
			e.storage.setItem(Cn, JSON.stringify(r.value));
		} catch {}
	}
	function U() {
		try {
			i.value ? e.storage.setItem(wn, JSON.stringify(i.value)) : e.storage.removeItem(wn);
		} catch {}
	}
	function ee(e) {
		return [e?.request_parameters, e?.parameters].some((e) => Object.keys(e || {}).some((e) => e !== "timezone_offset_min" || r.value.operation_key !== "plan_check"));
	}
	function te(n) {
		let r = En(n), i = e.adapter.normalize(En(r.query)), a = r.source && typeof r.source == "object" ? Tn(r.source) : null;
		return {
			limited: !a && !!(r.limit || i.limit),
			draft: {
				...t(),
				name: String(r.name || ""),
				operation_key: String(r.operation_key || "plan_check"),
				query: e.adapter.normalize({
					...i,
					limit: null
				}),
				source: a,
				parameters: {},
				max_concurrency: Number(r.max_concurrency ?? 10)
			}
		};
	}
	function re(e, t) {
		let n = te(e);
		r.value = n.draft;
		let a = En(t);
		i.value = typeof a.id == "string" ? Tn(a) : null, (n.limited || ee(i.value)) && (i.value = null), H(), U();
	}
	re(n(Cn), n(wn));
	function K() {
		f.value = "", p.value = "", m.value = "";
	}
	function ae(e, t = "") {
		let n = e;
		return t + (n.message || String(e)) + (n.code ? `（${n.code}）` : "") + (n.status === 401 ? "，请重新登录后返回，草稿与请求身份已保留。" : "");
	}
	function q(t, n = "") {
		let r = t, i = ae(t, n);
		r.field ? (f.value = i, p.value = r.field) : (f.value = "", p.value = "", e.callbacks.notify(i));
	}
	let oe = (e) => En(e).name === "AbortError";
	function se(e) {
		b = e, e || (clearTimeout(E), _.forEach((e) => e.abort()));
	}
	async function ce(t) {
		let n = new AbortController();
		_.add(n);
		try {
			let r = await e.api.request(t, { signal: n.signal });
			if (n.signal.aborted) throw new DOMException("读取已取消", "AbortError");
			return r;
		} finally {
			_.delete(n);
		}
	}
	async function J(e = !1) {
		if (a.value && !e) return;
		let t = await ce("/catalog");
		y || (a.value = t, D.value.some((e) => e.key === r.value.operation_key) || (r.value.operation_key = D.value[0]?.key || "", i.value = null, U(), H()));
	}
	async function le() {
		if (!b || y) return;
		let t = v, n = JSON.stringify(e.adapter.normalize(r.value.query)), i = g.get(n);
		if (i && e.now() - i.at < 3e4) {
			o.value = i.facets, s.value = i.matched;
			return;
		}
		s.value = null;
		let a = await ce(`/query-facets?query=${encodeURIComponent(n)}`), c = En(a.facets || a), l = a.matched == null ? null : Number(a.matched);
		g.set(n, {
			facets: c,
			matched: l,
			at: e.now()
		}), g.size > 10 && g.delete(g.keys().next().value), !y && t === v && n === JSON.stringify(e.adapter.normalize(r.value.query)) && (o.value = c, s.value = l);
	}
	function ue() {
		if (clearTimeout(E), !b) return;
		let e = v;
		E = setTimeout(() => {
			le().catch((t) => {
				!oe(t) && !y && e === v && q(t, "筛选选项更新失败：");
			});
		}, 350);
	}
	function de() {
		v++, T = null, u.value = !1, i.value = null, U();
	}
	function fe(e) {
		de(), clearTimeout(E), re(Tn(e), null), s.value = null, K(), x && ue();
	}
	function pe(e, t) {
		u.value || (e === "name" ? r.value.name = String(t) : r.value.max_concurrency = Number(t), H());
	}
	function me(e) {
		u.value || r.value.operation_key === e || (r.value.operation_key = e, de(), K(), H());
	}
	function Y(t) {
		if (u.value) return;
		let n = e.adapter.normalize({
			...t,
			limit: null
		});
		JSON.stringify(n) !== JSON.stringify(r.value.query) && (r.value.query = n, s.value = null, de(), K(), H(), ue());
	}
	function he(e, t) {
		let n = Tn(r.value.query);
		[
			"q",
			"archived",
			"date_from",
			"date_to",
			"plan"
		].includes(e) ? Object.assign(n, { [e]: t }) : Object.assign(n.filters, { [e]: t }), Y(n);
	}
	function ge(e) {
		e === "plus_scope" ? Y({
			...r.value.query,
			plus_scope: "all"
		}) : e === "date" ? Y({
			...r.value.query,
			date_from: "",
			date_to: ""
		}) : he(e, e === "archived" ? "0" : [
			"q",
			"email",
			"id"
		].includes(e) ? "" : []);
	}
	function _e() {
		u.value || (r.value.source = null, r.value.query = e.adapter.normalize(), s.value = null, de(), K(), H(), ue());
	}
	function ve(t, n) {
		return e.callbacks.facetLabel?.(t, n) || n;
	}
	function ye(e) {
		let t = W.find((t) => t.key === e);
		if (!t || t.kind !== "enum") return [];
		let n = a.value?.query_schema?.fields, i = Array.isArray(n) ? n.map(En).find((t) => t.key === e) : void 0, s = i?.options ?? i?.enum ?? i?.values, c = o.value[e], l = e === "promotion" ? c ?? [] : c ?? (Array.isArray(s) ? s : []), u = e !== "promotion" && c == null && Array.isArray(s), d = e === "promotion" ? { promotion: l.map((e) => {
			let t = typeof e == "object" && e ? e : { value: String(e) };
			return {
				...t,
				value: String(t.value),
				count: t.count == null ? +!!u : Number(t.count)
			};
		}) } : { [e]: l.map((e) => {
			let t = typeof e == "object" && e ? e : { value: String(e) };
			return {
				...t,
				value: String(t.value),
				count: t.count == null ? +!!u : Number(t.count)
			};
		}) };
		return ne(r.value.query, d, t, ve);
	}
	function be(e) {
		return ye(e).flatMap((e) => e.options);
	}
	let xe = O(() => {
		let e = r.value.query, t = ie(e, ve, o.value);
		return e.q && t.push({
			key: "q",
			label: `搜索：${e.q}`,
			removeLabel: "清除高级搜索",
			title: e.q
		}), e.archived !== "0" && t.push({
			key: "archived",
			label: e.archived === "only" ? "仅归档账号" : "含归档账号",
			removeLabel: "清除归档筛选",
			title: ""
		}), e.plus_scope !== "all" && t.push({
			key: "plus_scope",
			label: e.plus_scope === "plus" ? "仅 Plus 账号" : "不含 Plus 账号",
			removeLabel: "清除 Plus 账号范围",
			title: ""
		}), t;
	});
	function Se() {
		let e = k.value?.parameter_schema;
		return e?.timezone_offset_min || En(e?.properties).timezone_offset_min ? { timezone_offset_min: (/* @__PURE__ */ new Date()).getTimezoneOffset() } : {};
	}
	async function Ce() {
		if (!i.value || !b || y) return;
		let e = X(i.value.id), t = v, n = await ce(`/selections/${encodeURIComponent(e)}?page_size=1`);
		y || t !== v || i.value?.id !== e || (i.value = {
			...i.value,
			...n
		}, U());
	}
	async function we() {
		if (b && !y) {
			if (S) return S;
			if (!x) return c.value = !0, S = (async () => {
				try {
					if (await J(), y || !b) return;
					let e = v;
					try {
						await le();
					} catch (t) {
						if (oe(t)) return;
						e === v && q(t, "筛选选项读取失败：");
					}
					!y && e === v && i.value && await Ce(), x = !0;
				} catch (e) {
					!oe(e) && !y && q(e, "读取配置失败：");
				} finally {
					c.value = !1, S = null;
				}
			})(), S;
		}
	}
	async function Te(t, n) {
		if (oe(t) || y || n !== v) return;
		T = null, u.value = !1;
		let r = t;
		if (r.code === "selection_consumed" && r.details?.existing_batch_id) K(), m.value = String(r.details.existing_batch_id), e.callbacks.notify(`${ae(t, "创建失败：")}，批次 #${m.value}`);
		else if (["config_revision_changed", "selection_settings_mismatch"].includes(r.code)) {
			i.value = null, U(), f.value = "", p.value = "";
			try {
				await J(!0);
			} catch (e) {
				q(e, "配置读取失败：");
			}
			!y && n === v && e.callbacks.notify("配置已更新，请重新创建批次。");
		} else r.code === "selection_expired" && (i.value = null, U()), q(t, "创建失败：");
	}
	async function Ee() {
		let t = T;
		if (!t || t.epoch !== v || w === v || y || !b) return;
		let n = v;
		w = n;
		try {
			if (j.value === "preparing") return;
			let a = i.value;
			if (!a || j.value !== "ready") throw new bn(a?.error?.message || a?.error_detail?.message || "账号范围准备失败，请重试", 0, a?.error_code || "selection_preparation_failed");
			if (Number(a.target_count ?? a.total_count) <= 0) throw new bn("没有匹配账号，请调整筛选条件", 0, "selection_empty");
			let o = k.value;
			if (!o) throw new bn("没有可用的批量操作", 0, "operation_unavailable");
			let s = {
				name: r.value.name,
				selection_id: X(a.id),
				selection_revision: a.selection_revision,
				operation: {
					key: o.key,
					version: o.version || 1
				},
				expected_config_revision: a.config_revision || A.value,
				parameters: a.request_parameters || Se(),
				execution: {
					max_concurrency: Number(r.value.max_concurrency),
					start_paused: t.paused
				}
			}, c = await e.intents.submit("create", "/batches", s), l = X(c.id || c.batch_id);
			if (y || n !== v) {
				e.callbacks.notify(`原批次 #${l} 已创建${t.paused ? "并暂停" : ""}`);
				return;
			}
			i.value = null, U(), T = null, u.value = !1, e.callbacks.notify(b ? t.paused ? "批次已创建并暂停，可在详情继续执行" : "批次已受理，正在后台提交目标" : `原批次 #${l} 已创建${t.paused ? "并暂停" : ""}`), b && e.callbacks.navigate("detail", { batch_id: l });
		} catch (e) {
			await Te(e, n);
		} finally {
			h.value++, w === n && (w = null);
		}
	}
	async function De(t = !1) {
		if (u.value || d.value || y || !b) return;
		K();
		let n = Number(r.value.max_concurrency);
		if (!Number.isInteger(n) || n < 1 || n > N.value) {
			q(new bn(`本批并发上限需为 1–${N.value} 的整数`, 0, "invalid_concurrency", {}, "max_concurrency"));
			return;
		}
		if (r.value.name.length > 120) {
			q(new bn("批次名称最多 120 个字符", 0, "invalid_name", {}, "name"));
			return;
		}
		if (!k.value) {
			q(new bn("请先读取可用的批量操作", 0, "operation_unavailable"));
			return;
		}
		ee(i.value) && (i.value = null, U());
		let a = v;
		T = {
			epoch: a,
			paused: t
		}, u.value = !0;
		try {
			if (!["ready", "preparing"].includes(j.value)) {
				let t = k.value, n = {
					operation: {
						key: t.key,
						version: t.version || 1
					},
					source: Tn(r.value.source || {
						kind: "query",
						query: e.adapter.normalize({
							...r.value.query,
							limit: null
						})
					}),
					parameters: Se(),
					expected_config_revision: A.value
				}, o = await e.intents.submit("selection", "/selections", n);
				if (y || a !== v) return;
				i.value = {
					...o,
					request_parameters: n.parameters,
					config_revision: n.expected_config_revision
				}, U(), H();
			}
			j.value === "preparing" && await Ce(), !y && a === v && await Ee();
		} catch (e) {
			await Te(e, a);
		} finally {
			h.value++;
		}
	}
	async function Oe(e = !1) {
		if (y || !b) return;
		if (C?.epoch === v) return C.promise;
		let t = v, n = (async () => {
			let n = !x;
			if (n && await we(), !y && b && x && t === v) try {
				e && await J(!0), n || (i.value ? await Ce() : await le()), t === v && await Ee();
			} catch (e) {
				!oe(e) && t === v && (T ? await Te(e, t) : q(e, "读取账号范围失败："));
			}
		})();
		C = {
			epoch: t,
			promise: n
		};
		try {
			await n;
		} finally {
			C?.promise === n && (C = null);
		}
	}
	function ke(n, r) {
		let i = En(n.source), a = En(n.operation), o = e.adapter.normalize(i.kind === "query" ? En(i.query) : {}), s = {
			...t(),
			operation_key: String(a.key || "plan_check"),
			query: o,
			source: i.kind === "query" ? null : i
		};
		de(), re(s, {
			...r,
			request_parameters: En(n.parameters),
			config_revision: n.expected_config_revision
		});
	}
	async function Ae(t) {
		if (d.value || u.value || y) return;
		d.value = !0, K();
		let n = v;
		try {
			let r = Sn(e.intents, t);
			if (!r) return;
			let a = await e.intents.recover(r);
			if (y || n !== v || !b) {
				e.callbacks.notify(r.path === "/batches" ? `原批次 #${X(a.id || a.batch_id)} 已创建` : "原请求回执已找回，当前草稿保留。");
				return;
			}
			if (r.path === "/selections") ke(r.body, a), e.callbacks.navigate("create"), e.callbacks.notify("已找回原账号范围，新批次使用配置页已保存的设置。");
			else if (r.path === "/batches") i.value = null, U(), e.callbacks.navigate("detail", { batch_id: X(a.id || a.batch_id) });
			else {
				let t = r.path.match(/^\/batches\/(\d+)\//);
				t && e.callbacks.navigate("detail", { batch_id: X(t[1]) }), e.callbacks.notify("原请求回执已找回。");
			}
		} catch (e) {
			q(e, "找回请求失败：");
		} finally {
			d.value = !1, h.value++;
		}
	}
	return l(() => {
		y = !0, v++, clearTimeout(E), _.forEach((e) => e.abort()), _.clear(), T = null;
	}), {
		draft: r,
		selection: i,
		catalog: a,
		facets: o,
		matched: s,
		loading: c,
		creating: u,
		recovering: d,
		error: f,
		errorField: p,
		existingBatchId: m,
		operations: D,
		operation: k,
		configRevision: A,
		selectionState: j,
		needsRefresh: M,
		concurrencyMax: N,
		pendingCount: F,
		pendingReceipts: P,
		count: I,
		scopeLabel: R,
		summary: z,
		hint: B,
		availabilityWarning: V,
		chips: xe,
		accountFilters: W,
		filterOptionGroups: ye,
		initialize: we,
		refresh: Oe,
		recover: Ae,
		restoreSelectionRequest: ke,
		loadFacets: le,
		applySeed: fe,
		setVisible: se,
		setDraftField: pe,
		setOperation: me,
		setQueryField: he,
		clearFilter: ge,
		clearFilters: _e,
		filterOptions: be,
		createBatch: De,
		clearError: K
	};
}
// src/features/bulk/bulkReportPresentation.ts
var On = {
	plan_check: "查套餐",
	token_refresh: "刷新 AT",
	password_setup: "补密码",
	twofa_setup: "补 2FA",
	codex_retry: "补 Codex",
	account_completion: "组合补全"
}, Z = (e) => typeof e == "object" && e && !Array.isArray(e) ? e : {}, kn = (e) => Array.isArray(e) ? e.map(Z) : [], An = (e) => On[String(e)] || String(e || "—");
function Q(e) {
	if (typeof e != "number" && (typeof e != "string" || !e.trim())) return null;
	let t = Number(e);
	return Number.isFinite(t) && t >= 0 ? t : null;
}
var $ = (e) => Q(e) === null ? "—" : Math.floor(Number(e)).toLocaleString("zh-CN");
function jn(e) {
	let t = Q(e);
	if (t === null) return "—";
	if (t < 60) return `${t === 0 ? "0" : t < 1 ? t.toFixed(2) : t.toFixed(1).replace(/\.0$/, "")} 秒`;
	let n = Math.round(t), r = Math.floor(n / 3600), i = Math.floor(n % 3600 / 60), a = n % 60;
	return [
		r ? `${r} 小时` : "",
		i ? `${i} 分` : "",
		a ? `${a} 秒` : ""
	].filter(Boolean).join(" ") || "0 秒";
}
function Mn(e) {
	let t = Z(e.view);
	if (t.kind !== "round") return "当前结果 · 每个账号取最近一轮";
	let n = Q(t.round_no);
	return n === null || !Number.isSafeInteger(n) || n < 1 ? "所选轮次 · 固定名单" : n === 1 ? "首轮名单" : `重跑 ${n - 1} · 固定名单`;
}
var Nn = {
	free: "Free",
	plus: "Plus",
	pro: "Pro",
	team: "Team",
	business: "Business",
	enterprise: "Enterprise",
	go: "Go",
	unknown: "尚未确认"
}, Pn = {
	free_trial: "免费试用",
	half_price: "半价优惠",
	discount: "折扣优惠",
	other_discount: "其他折扣",
	other_promo: "其他优惠"
};
function Fn(e, t, n) {
	let r = typeof t == "string" ? t : "";
	return Object.hasOwn(e, r) ? e[r] : r || n;
}
var In = (e) => Fn(Nn, e, "尚未确认"), Ln = (e) => Fn(Pn, e, "其他优惠");
function Rn(e, t) {
	return `${Math.max(0, Math.min(100, t > 0 ? (Q(e) || 0) / t * 100 : 0))}%`;
}
var zn = {
	"account.confirmed_no_offer": "本次确认无优惠",
	"account.plan.free": "套餐 · Free",
	"account.plan.plus": "套餐 · Plus",
	"account.plan.pro": "套餐 · Pro",
	"account.plan.team": "套餐 · Team",
	"account.plan.go": "套餐 · Go",
	confirmed_no_offer_accounts: "本次确认无优惠",
	no_offer: "无优惠",
	free_trial: "免费试用",
	half_price: "半价优惠",
	other_discount: "其他折扣",
	success: "成功",
	failed: "失败",
	partial_success: "部分成功",
	confirmed: "已确认",
	newly_set: "新设置",
	already_set: "验证已有密码",
	newly_enabled: "新启用",
	already_satisfied: "原本已满足",
	usable_credential: "可用凭证",
	credential_pending_confirmation: "凭证缺失",
	confirmed_accounts: "已确认账号",
	country_success: "查询成功",
	country_failed: "查询失败",
	"country_query.success": "国家项查询成功",
	"country_query.failed": "国家项查询失败",
	plan: "套餐",
	plans: "套餐分布",
	promotion: "优惠",
	promotions: "优惠分布",
	countries: "国家项",
	password: "密码",
	twofa: "2FA",
	codex: "Codex",
	access_token: "AT",
	plan_check: "套餐查询",
	free: "Free",
	plus: "Plus",
	team: "Team",
	pro: "Pro",
	unknown: "记录缺失",
	none: "无优惠",
	not_executed: "未执行",
	attention_required: "失败",
	pending: "待执行",
	"account.password_setup.confirmed": "密码已确认",
	"account.twofa_setup.confirmed": "2FA 已确认",
	"account.codex.credential_confirmed": "Codex 凭证已确认",
	"account.token_refresh.confirmed": "AT 刷新成功",
	"account.token_refresh.failed": "AT 刷新失败"
};
for (let [e, t] of Object.entries({
	none: "无优惠",
	...Pn
})) zn[`account.plus_offer.${e}`] = `优惠 · ${t}`;
for (let [e, t] of Object.entries({
	unchanged: "优惠未变化",
	new_offer: "新增优惠",
	offer_removed: "优惠消失",
	changed: "优惠变化",
	not_comparable: "历史条件不可比较"
})) zn[`account.comparison.${e}`] = t;
for (let [e, t] of Object.entries({
	password: "密码",
	twofa: "2FA",
	codex: "Codex",
	access_token: "AT",
	plan_check: "套餐"
})) zn[`step.${e}.confirmed`] = `${t} · 已完成`, zn[`step.${e}.pending`] = `${t} · 待完成`;
function Bn(e) {
	let t = { ...Z(e) };
	Object.hasOwn(t, "account.token_refresh.unconfirmed") && (t["account.token_refresh.failed"] = (Q(t["account.token_refresh.failed"]) || 0) + (Q(t["account.token_refresh.unconfirmed"]) || 0), delete t["account.token_refresh.unconfirmed"]);
	let n = /* @__PURE__ */ new Map();
	function r(e, t = "", i = 0) {
		if (!(i > 3)) for (let [a, o] of Object.entries(e)) {
			if ([
				"schema",
				"schema_version",
				"version",
				"updated_at"
			].includes(a)) continue;
			let e = Fn(zn, a, a), s = t ? `${t} · ${e}` : e;
			if (typeof o == "number") {
				let e = a.startsWith("country_query.") || a.startsWith("country_") ? "国家查询项" : a.startsWith("account.plan.") ? "套餐分布" : a.startsWith("account.plus_offer.") || a.startsWith("account.comparison.") || a === "account.confirmed_no_offer" ? "优惠结果" : a.startsWith("step.") ? "补全项目" : "执行结果";
				n.has(e) || n.set(e, {
					title: e,
					items: []
				}), n.get(e).items.push({
					title: s,
					value: o,
					unit: e === "国家查询项" ? "项" : "个"
				});
			} else o && typeof o == "object" && r(Z(o), s, i + 1);
		}
	}
	return r(t), [...n.values()];
}
// src/features/bulk/bulkDetailPresentation.ts
var Vn = {
	pending_submit: "待提交",
	waiting_account: "等待账号",
	queued: "排队中",
	running: "执行中",
	waiting: "等待外部结果",
	success: "成功",
	partial_success: "部分成功",
	failed: "失败",
	not_executed: "未执行",
	not_executable: "材料或状态不满足",
	unassessed: "等待预检",
	cancelled: "已取消",
	preparing: "准备中",
	ready: "已固定",
	expired: "已过期",
	consumed: "已创建",
	active: "批次执行中",
	settling: "汇总中",
	completed: "已完成",
	ended: "已结束",
	paused: "已暂停",
	cancel_requested: "取消中",
	stop_requested: "停止中",
	pending: "待执行",
	confirmed: "已确认"
}, Hn = [
	"attention_required",
	"request_unknown",
	"manual_reconcile",
	"unknown",
	"unconfirmed"
], Un = (e) => "is-" + (Hn.includes(String(e)) ? "failed" : String(e || "preparing")), Wn = (e) => {
	let t = Un(e).slice(3);
	return t === "success" ? "success" : t === "failed" ? "danger" : [
		"attention_required",
		"partial_success",
		"paused"
	].includes(t) ? "warning" : [
		"running",
		"active",
		"preparing"
	].includes(t) ? "active" : "neutral";
}, Gn = (e) => Vn[Hn.includes(String(e)) ? "failed" : String(e)] || String(e || "—"), Kn = (e) => String(Z(e?.operation).key || e?.operation_key || e?.action_key || "");
function qn(e) {
	let t = {};
	for (let [n, r] of Object.entries(Z(e))) {
		let e = Hn.includes(n) ? "failed" : n;
		t[e] = (t[e] || 0) + (Q(r) || 0);
	}
	return t;
}
var Jn = (e) => X(e.canonical_target_id || e.target_id || e.id);
function Yn(e) {
	return e == null || e === "" ? null : X(e);
}
function Xn(e) {
	if (e.refresh_outcome) return {
		pending: "等待本轮 AT 刷新",
		success: "本轮 AT 刷新成功",
		failed: "本轮 AT 刷新失败",
		unconfirmed: "本轮 AT 刷新失败",
		not_executed: "本轮未执行 AT 刷新"
	}[String(e.refresh_outcome)] || "本轮 AT 刷新失败";
	if (e.query_outcome) {
		if (e.query_outcome === "pending") return "等待本轮查询结果";
		if (e.query_outcome === "not_executed") return "本轮未执行";
		let t = [`查询${Gn(e.query_outcome)}`];
		return e.account_plan_type && t.push(`套餐 ${e.account_plan_type}`), e.confirmed_no_offer ? t.push("本次确认无优惠") : e.plus_offer_kind && e.plus_offer_kind !== "unknown" && t.push(Ln(e.plus_offer_kind)), e.comparison && e.comparison !== "not_comparable" && t.push({
			unchanged: "优惠未变化",
			new_offer: "新增优惠",
			offer_removed: "优惠消失",
			changed: "优惠变化"
		}[String(e.comparison)] || "优惠变化"), Array.isArray(e.countries_requested) && e.countries_requested.length && t.push(`国家项成功 ${$(e.country_success_count)} / ${e.countries_requested.length}`), t.join(" · ");
	}
	if (e.confirmation) return e.confirmation === "confirmed" ? "已确认 · 变更方式未记录" : e.confirmation === "not_executed" ? "未执行" : e.confirmation === "pending" ? "等待本轮设置结果" : "设置失败";
	if (e.credential_confirmation) return e.credential_confirmation === "confirmed" ? "本轮可用凭证已确认" : e.credential_confirmation === "pending" ? "等待本轮授权结果" : e.existing_asset_preserved ? "本轮授权失败 · 已有可用凭证保留" : "本轮授权失败 · 未取得有效凭证";
	if (e.required_steps) {
		let t = {
			password: "密码",
			twofa: "2FA",
			codex: "Codex",
			access_token: "AT",
			plan_check: "套餐"
		}, n = (e) => Array.isArray(e) ? e.map((e) => t[String(e)] || String(e)).join("、") : "";
		return `已完成 ${n(e.completed_steps) || "暂无"}${n(e.pending_steps) ? `；待完成 ${n(e.pending_steps)}` : ""}`;
	}
	return "";
}
function Zn(e) {
	let t = Z(e.result), n = Z(t.result || e.result_summary || t), r = Z(e.reason || t.reason || e.error || e.error_info), i = Z(e.display_snapshot || e.display), a = Z(e.execution), o = kn(e.owned_runs)[0] || {}, s = Jn(e), c = Yn(e.account_id || i.account_id || i.id || e.entity_id) || s, l = String(i.email || e.email || `账号 #${c}`), u = String(n.summary || n.message || e.result_label || e.summary_text || Xn(n) || "等待本轮结果"), d = String(r.summary || r.cause_summary || r.label || r.message || e.reason_label || e.reason_code || r.code || ""), f = [r.summary || r.cause_summary || r.message || e.error_message || d, r.display_code || r.code || e.reason_code].filter(Boolean).join("\n"), p = String(e.stage_label || e.current_stage_label || e.stage || "").trim(), m = Object.entries(Z(n.capabilities)).map(([e, t]) => `${An(e)}：${Gn(Z(t).state || Z(t).status)}`).join("\n"), h = e.state || e.outcome || e.status;
	return {
		id: s,
		accountId: c,
		account: l,
		summary: u,
		summaryShort: Qn(n, h, u),
		reason: d,
		reasonShort: d ? K({
			...r,
			code: r.code || e.reason_code
		}) === "执行异常" && [...d].length <= 10 ? d : K({
			...r,
			code: r.code || e.reason_code
		}) : "",
		reasonContent: f,
		stage: p,
		capabilities: m,
		state: Gn(h),
		stateKey: h,
		taskId: Yn(e.task_id || e.owned_task_id || a.task_id || o.task_id),
		runId: Yn(e.owned_run_id || e.run_id || a.run_id || o.run_id),
		blockerTaskId: Yn(e.blocker_task_id)
	};
}
function Qn(e, t, n) {
	if ([...n].length <= 10) return n;
	if (e.refresh_outcome) return {
		success: "AT刷新成功",
		pending: "等待AT刷新",
		not_executed: "本轮未执行"
	}[String(e.refresh_outcome)] || "AT刷新失败";
	if (e.query_outcome) return {
		success: e.confirmed_no_offer ? "本次无优惠" : "套餐已查询",
		pending: "等待套餐查询",
		not_executed: "本轮未执行",
		partial_success: "部分查询失败"
	}[String(e.query_outcome)] || "套餐查询失败";
	if (e.confirmation) return {
		confirmed: "设置已确认",
		pending: "等待设置结果",
		not_executed: "本轮未执行"
	}[String(e.confirmation)] || "设置失败";
	if (e.credential_confirmation) return {
		confirmed: "凭证已确认",
		pending: "等待授权结果"
	}[String(e.credential_confirmation)] || (e.existing_asset_preserved ? "授权失败已保留" : "授权失败");
	if (Array.isArray(e.required_steps)) return "补全结果见详情";
	let r = Gn(t);
	return [...r].length <= 10 && r !== "—" ? r : "结果见详情";
}
// src/features/bulk/BulkReceiptRecovery.vue?vue&type=script&setup=true&lang.ts
var $n = {
	key: 0,
	class: "bulk-notice bulk-recovery",
	"data-bulk-recovery": ""
}, er = { role: "status" }, tr = ["value", "disabled"], nr = ["value"], rr = ["disabled"], ir = { key: 1 }, ar = /*#__PURE__*/ I(/* @__PURE__ */ t({
	__name: "BulkReceiptRecovery",
	props: {
		pending: {},
		disabled: { type: Boolean },
		recovering: { type: Boolean }
	},
	emits: ["recover"],
	setup(e, { emit: t }) {
		let n = e, i = t, a = L(""), o = O(() => n.pending?.find((e) => e.storageKey === a.value) ?? n.pending?.[0]), c = O(() => {
			let e = o.value?.body, t = Z(e?.selection).target_ids ?? Z(e?.source).ids;
			return Array.isArray(t) ? t : [];
		}), l = {
			pause: "暂停",
			resume: "继续",
			cancel_not_started: "取消排队",
			request_stop: "停止执行"
		};
		function u(e) {
			let t = e.slice(0, 3).map((e) => `#${e}`).join("、");
			return e.length > 3 ? `${t} 等 ${e.length} 个目标` : t;
		}
		function d({ path: e, body: t }) {
			let n = Z(t.source), r = Z(t.selection);
			if (e === "/batches") return [
				"创建批次",
				t.name,
				t.selection_id && `名单 #${t.selection_id}`
			].filter(Boolean).join(" · ");
			if (e === "/selections") {
				let e = Array.isArray(n.ids) ? u(n.ids) : n.batch_id ? `批次 #${n.batch_id}` : "按筛选条件";
				return `固定名单 · ${An(Z(t.operation).key)} · ${e}`;
			}
			let i = e.match(/^\/batches\/(\d+)\/(control|rounds)$/);
			if (!i) return e;
			let a = n.round_id ?? Z(t.scope).round_id, o = [`批次 #${i[1]}`, a && `轮次 #${a}`];
			if (i[2] === "control") return [...o, l[String(t.action)] || t.action].filter(Boolean).join(" · ");
			let s = Array.isArray(r.target_ids) ? u(r.target_ids) : "", c = Array.isArray(r.states) ? r.states.map(Gn).join("、") : "", d = Array.isArray(r.reason_codes) ? r.reason_codes.join("、") : "";
			return [
				...o,
				"重跑",
				s,
				c,
				d
			].filter(Boolean).join(" · ");
		}
		return (t, n) => e.pending === null || e.pending.length ? (r(), R("div", $n, [
			S("span", er, k(e.pending === null ? "暂时无法读取待找回的请求。" : `有 ${e.pending.length} 个请求未收到回执，草稿已保留。`), 1),
			e.pending && e.pending.length > 1 ? (r(), R("select", {
				key: 0,
				"aria-label": "待找回的请求",
				value: o.value?.storageKey,
				disabled: e.disabled,
				onChange: n[0] ||= (e) => a.value = e.target.value
			}, [(r(!0), R(g, null, s(e.pending, (e, t) => (r(), R("option", {
				key: e.storageKey,
				value: e.storageKey
			}, k(t + 1) + ". " + k(d(e)), 9, nr))), 128))], 40, tr)) : p("", !0),
			S("button", {
				type: "button",
				class: "jobs-tb-btn",
				disabled: e.disabled,
				onClick: n[1] ||= (e) => i("recover", o.value)
			}, k(e.recovering ? "正在找回…" : "找回原请求"), 9, rr),
			e.pending && e.pending.length > 1 && c.value.length > 3 ? (r(), R("details", ir, [S("summary", null, "查看所选请求的完整名单（" + k(c.value.length) + " 个）", 1), S("p", null, k(c.value.map((e) => `#${e}`).join("、")), 1)])) : p("", !0)
		])) : p("", !0);
	}
}), [["__scopeId", "data-v-dbf3d4c9"]]), or = {
	key: 0,
	class: "bulk-empty",
	role: "status"
}, sr = ["aria-busy"], cr = { class: "bulk-create-main" }, lr = { class: "bulk-card bulk-create-card" }, ur = { class: "bulk-step-head" }, dr = {
	class: "bulk-operation-grid",
	role: "radiogroup",
	"aria-label": "批量操作"
}, fr = ["title"], pr = [
	"value",
	"checked",
	"disabled",
	"onChange"
], mr = {
	viewBox: "0 0 24 24",
	fill: "none",
	stroke: "currentColor",
	"stroke-width": "1.6",
	"stroke-linecap": "round",
	"stroke-linejoin": "round",
	"aria-hidden": "true"
}, hr = ["d"], gr = { class: "bulk-card bulk-create-card" }, _r = {
	key: 0,
	class: "bulk-error bulk-operation-warning",
	"data-bulk-operation-warning": ""
}, vr = { class: "bulk-batch-fields" }, yr = { class: "bulk-field bulk-name-field" }, br = [
	"value",
	"disabled",
	"aria-invalid",
	"aria-describedby"
], xr = { class: "bulk-field" }, Sr = [
	"max",
	"value",
	"disabled",
	"aria-invalid",
	"aria-describedby"
], Cr = {
	class: "bulk-card bulk-create-card",
	"data-bulk-account-scope": ""
}, wr = { class: "bulk-step-head" }, Tr = ["disabled"], Er = {
	key: 0,
	class: "bulk-source-banner"
}, Dr = ["disabled"], Or = { "data-bulk-filters": "" }, kr = { class: "bulk-query-top" }, Ar = { class: "bulk-field bulk-query-search" }, jr = ["value", "disabled"], Mr = ["open"], Nr = { class: "bulk-filter-popover-panel" }, Pr = { class: "bulk-filter-popover-heading" }, Fr = { class: "bulk-field" }, Ir = ["value", "disabled"], Lr = { class: "bulk-field" }, Rr = ["value", "disabled"], zr = ["open"], Br = { class: "bulk-filter-popover-panel" }, Vr = { class: "bulk-filter-popover-heading" }, Hr = { class: "bulk-field" }, Ur = ["value", "disabled"], Wr = { class: "bulk-field" }, Gr = ["value", "disabled"], Kr = {
	class: "bulk-column-filters",
	"aria-label": "账号列筛选"
}, qr = ["data-filter-field", "open"], Jr = ["onClick"], Yr = {
	key: 0,
	"data-filter-count": ""
}, Xr = { class: "bulk-filter-popover-panel" }, Zr = { class: "bulk-filter-popover-heading" }, Qr = ["aria-label"], $r = {
	key: 0,
	class: "bulk-field"
}, ei = [
	"data-query-filter",
	"value",
	"disabled",
	"onInput"
], ti = {
	key: 1,
	class: "bulk-filter-options"
}, ni = {
	key: 0,
	class: "bulk-filter-group-title"
}, ri = [
	"data-query-filter",
	"value",
	"checked",
	"disabled",
	"onChange"
], ii = { key: 0 }, ai = {
	key: 0,
	class: "bulk-muted"
}, oi = {
	class: "bulk-query-chips",
	"data-query-chips": "",
	"aria-label": "已选账号条件"
}, si = [
	"data-clear-query",
	"aria-label",
	"disabled",
	"onClick"
], ci = {
	key: 0,
	class: "bulk-filter-empty"
}, li = { class: "bulk-card bulk-create-side" }, ui = { class: "bulk-side-sticky" }, di = { class: "bulk-side-heading" }, fi = { "data-bulk-create-summary": "" }, pi = {
	class: "bulk-side-big",
	"data-bulk-side-count": "",
	role: "status",
	"aria-live": "polite",
	"aria-atomic": "true"
}, mi = {
	class: "bulk-side-hint",
	"data-bulk-create-hint": ""
}, hi = { class: "bulk-side-meta" }, gi = { "data-bulk-side-operation": "" }, _i = { "data-bulk-side-scope": "" }, vi = { "data-bulk-side-concurrency": "" }, yi = {
	key: 0,
	class: "bulk-side-warning",
	"data-bulk-side-warning": ""
}, bi = {
	key: 1,
	id: "bulkCreateError",
	class: "bulk-error",
	"data-bulk-action-error": "",
	role: "alert"
}, xi = { class: "bulk-side-actions" }, Si = ["disabled"], Ci = ["disabled"], wi = /*#__PURE__*/ I(/* @__PURE__ */ t({
	__name: "BulkCreate",
	props: {
		navigation: {},
		deps: {},
		seed: {},
		visible: {
			type: Boolean,
			default: !0
		}
	},
	setup(t, { expose: n }) {
		let i = t, l = Dn(i.deps), { draft: u, loading: f, creating: m, recovering: v, error: y, errorField: b, existingBatchId: x, operations: C, operation: w, concurrencyMax: T, pendingReceipts: A, count: j, scopeLabel: M, summary: N, hint: P, availabilityWarning: I, chips: B, needsRefresh: V } = l, H = L(), U = L(""), W = O(() => m.value || v.value), ne = l.accountFilters.filter((e) => !["email", "date"].includes(e.key)), re = {
			plan_check: "套餐与优惠",
			token_refresh: "获取最新访问令牌",
			password_setup: "补充登录密码",
			twofa_setup: "启用验证器",
			codex_retry: "获取授权凭证",
			account_completion: "完成已配置的项目"
		}, ie = {
			plan_check: "M4 5h16v14H4z M4 10h16 M8 14h3",
			token_refresh: "M20 7v5h-5 M4 17v-5h5 M6 8a7 7 0 0 1 12-2l2 2 M4 16l2 2a7 7 0 0 0 12-2",
			password_setup: "M8 11V7a4 4 0 0 1 8 0v4 M6 11h12v10H6z M12 15v2",
			twofa_setup: "M12 3l8 4v5c0 5-8 9-8 9s-8-4-8-9V7z M8 12l3 3 5-6",
			codex_retry: "M8 7l-5 5 5 5 M16 7l5 5-5 5 M14 4l-4 16",
			account_completion: "M9 5h11 M9 12h11 M9 19h11 M3 5h1 M3 12h1 M3 19h1"
		};
		function G(e) {
			return e.target.value;
		}
		function K(e, t, n) {
			let r = new Set(ee(u.value.query, e));
			n ? r.add(t) : r.delete(t), l.setQueryField(e, [...r]);
		}
		function ae(e) {
			let t = (e?.target)?.closest("details");
			U.value = "", (t?.querySelector("summary"))?.focus();
		}
		function q(e, t) {
			if (W.value) return;
			if (U.value === e) {
				U.value = "";
				return;
			}
			let n = t.currentTarget, r = n.nextElementSibling, i = n.getBoundingClientRect().left, a = Math.min(250, window.innerWidth - 48), o = Math.max(10, document.querySelector("main")?.getBoundingClientRect().left ?? 0), s = Math.max(o, Math.min(i, document.documentElement.clientWidth - a - 10));
			r.style.setProperty("--bulk-filter-offset", `${s - i}px`), U.value = e;
		}
		function oe(e) {
			let t = e.target.closest("details");
			t && !t.contains(e.relatedTarget) && (U.value = "");
		}
		return a(() => i.seed, (e) => {
			e && l.applySeed(e);
		}, { immediate: !0 }), a(() => i.visible, (e) => {
			l.setVisible(e), e || (U.value = "");
		}, { immediate: !0 }), a(b, async (t) => {
			t && (await e(), Array.from(H.value?.querySelectorAll("[name],[data-query],[data-query-filter]") || []).find((e) => (e.name || e.dataset.query || e.dataset.queryFilter) === t)?.focus({ preventScroll: !0 }));
		}), c(() => {
			i.visible && l.initialize();
		}), n({
			refresh: l.refresh,
			recover: l.recover,
			restoreSelectionRequest: l.restoreSelectionRequest,
			setVisible: l.setVisible,
			needsRefresh: V
		}), (e, n) => D(f) && !D(C).length ? (r(), R("div", or, "正在读取操作和筛选配置…")) : (r(), R("form", {
			key: 1,
			ref_key: "form",
			ref: H,
			"data-bulk-create-form": "",
			class: "bulk-create-form",
			novalidate: "",
			"aria-busy": W.value,
			onSubmit: n[17] ||= E((e) => D(l).createBatch(), ["prevent"]),
			onKeydown: n[18] ||= h((e) => ae(e), ["esc"])
		}, [S("div", cr, [
			S("section", lr, [S("div", ur, [
				n[19] ||= S("span", { class: "bulk-step-no" }, "1", -1),
				n[20] ||= S("div", null, [S("h3", null, "选择操作"), S("p", { class: "bulk-section-note" }, "本次要对账号做什么")], -1),
				S("button", {
					type: "button",
					class: "bulk-link",
					"data-bulk-action": "list",
					onClick: n[0] ||= (e) => t.deps.callbacks.navigate("list")
				}, "← 返回批次列表")
			]), S("div", dr, [(r(!0), R(g, null, s(D(C), (e) => (r(), R("label", {
				key: e.key,
				class: "bulk-operation",
				title: e.availability?.available === !1 ? e.availability.reason || "当前不可用" : ""
			}, [
				S("input", {
					type: "radio",
					name: "operation_key",
					value: e.key,
					checked: D(u).operation_key === e.key,
					disabled: W.value,
					required: "",
					onChange: (t) => D(l).setOperation(e.key)
				}, null, 40, pr),
				(r(), R("svg", mr, [S("path", { d: ie[e.key] || ie.account_completion }, null, 8, hr)])),
				S("span", null, [S("strong", null, k(e.label || e.key), 1), S("small", null, k(re[e.key] || "批量账号操作"), 1)]),
				n[21] ||= S("span", {
					class: "bulk-operation-check",
					"aria-hidden": "true"
				}, "✓", -1)
			], 8, fr))), 128))])]),
			S("section", gr, [
				n[24] ||= S("div", { class: "bulk-step-head" }, [S("span", { class: "bulk-step-no" }, "2"), S("div", null, [S("h3", null, "批次设置")])], -1),
				D(I) ? (r(), R("p", _r, k(D(I)), 1)) : p("", !0),
				S("div", vr, [S("label", yr, [n[22] ||= z("批次名称", -1), S("input", {
					name: "name",
					maxlength: "120",
					value: D(u).name,
					placeholder: "留空自动命名",
					disabled: W.value,
					"aria-invalid": D(b) === "name" || void 0,
					"aria-describedby": D(b) === "name" ? "bulkCreateError" : void 0,
					onInput: n[1] ||= (e) => D(l).setDraftField("name", G(e))
				}, null, 40, br)]), S("label", xr, [n[23] ||= z("本批并发上限", -1), S("input", {
					name: "max_concurrency",
					type: "number",
					min: "1",
					max: D(T),
					step: "1",
					value: D(u).max_concurrency,
					required: "",
					disabled: W.value,
					"aria-invalid": D(b) === "max_concurrency" || void 0,
					"aria-describedby": D(b) === "max_concurrency" ? "bulkCreateError" : void 0,
					onInput: n[2] ||= (e) => D(l).setDraftField("max_concurrency", G(e))
				}, null, 40, Sr)])])
			]),
			S("section", Cr, [
				S("div", wr, [
					n[25] ||= S("span", { class: "bulk-step-no" }, "3", -1),
					n[26] ||= S("div", null, [S("h3", null, "账号范围"), S("p", { class: "bulk-section-note" }, "与账号列表使用同一套筛选")], -1),
					S("button", {
						type: "button",
						class: "bulk-link",
						"data-bulk-action": "clear-filters",
						disabled: W.value,
						onClick: n[3] ||= (...e) => D(l).clearFilters && D(l).clearFilters(...e)
					}, "清空条件", 8, Tr)
				]),
				D(u).source ? (r(), R("div", Er, [S("span", null, k(D(u).source.kind === "ids" ? "使用已选账号" : `沿用批次 #${D(u).source.batch_id} 的账号名单`), 1), S("button", {
					type: "button",
					class: "bulk-link",
					"data-bulk-action": "use-query",
					disabled: W.value,
					onClick: n[4] ||= (...e) => D(l).clearFilters && D(l).clearFilters(...e)
				}, "改为按条件筛选", 8, Dr)])) : p("", !0),
				o(S("div", Or, [
					S("div", kr, [
						S("label", Ar, [n[27] ||= S("span", { class: "bulk-sr-only" }, "邮箱或姓名", -1), S("input", {
							"data-query": "email",
							type: "search",
							value: D(u).query.filters.email,
							autocomplete: "off",
							placeholder: "搜索邮箱或姓名",
							disabled: W.value,
							onInput: n[5] ||= (e) => D(l).setQueryField("email", G(e))
						}, null, 40, jr)]),
						S("details", {
							class: "bulk-filter-popover",
							"data-filter-dates": "",
							open: U.value === "date",
							onFocusout: oe
						}, [S("summary", { onClick: n[6] ||= E((e) => q("date", e), ["prevent"]) }, [...n[28] ||= [z("创建日期", -1), S("svg", {
							viewBox: "0 0 16 16",
							"aria-hidden": "true"
						}, [S("path", { d: "m4 6 4 4 4-4" })], -1)]]), S("div", Nr, [
							S("div", Pr, [n[29] ||= S("strong", null, "创建日期", -1), S("button", {
								type: "button",
								"aria-label": "关闭创建日期筛选",
								onClick: n[7] ||= (e) => ae(e)
							}, "完成")]),
							S("label", Fr, [n[30] ||= z("创建日期从", -1), S("input", {
								"data-query": "date_from",
								type: "date",
								value: D(u).query.date_from,
								disabled: W.value,
								onInput: n[8] ||= (e) => D(l).setQueryField("date_from", G(e))
							}, null, 40, Ir)]),
							S("label", Lr, [n[31] ||= z("创建日期至（含当天）", -1), S("input", {
								"data-query": "date_to",
								type: "date",
								value: D(u).query.date_to,
								disabled: W.value,
								onInput: n[9] ||= (e) => D(l).setQueryField("date_to", G(e))
							}, null, 40, Rr)])
						])], 40, Mr),
						S("details", {
							class: "bulk-filter-popover",
							open: U.value === "more",
							onFocusout: oe
						}, [S("summary", { onClick: n[10] ||= E((e) => q("more", e), ["prevent"]) }, [...n[32] ||= [z("更多查询", -1), S("svg", {
							viewBox: "0 0 16 16",
							"aria-hidden": "true"
						}, [S("path", { d: "m4 6 4 4 4-4" })], -1)]]), S("div", Br, [
							S("div", Vr, [n[33] ||= S("strong", null, "更多查询", -1), S("button", {
								type: "button",
								"aria-label": "关闭更多查询筛选",
								onClick: n[11] ||= (e) => ae(e)
							}, "完成")]),
							S("label", Hr, [n[34] ||= z("高级搜索", -1), S("input", {
								"data-query": "q",
								type: "search",
								value: D(u).query.q,
								placeholder: "如：协议 jp",
								autocomplete: "off",
								disabled: W.value,
								onInput: n[12] ||= (e) => D(l).setQueryField("q", G(e))
							}, null, 40, Ur)]),
							S("label", Wr, [n[36] ||= z("归档范围", -1), S("select", {
								"data-query": "archived",
								value: D(u).query.archived,
								disabled: W.value,
								onChange: n[13] ||= (e) => D(l).setQueryField("archived", G(e))
							}, [...n[35] ||= [
								S("option", { value: "0" }, "未归档", -1),
								S("option", { value: "only" }, "仅归档", -1),
								S("option", { value: "all" }, "全部", -1)
							]], 40, Gr)])
						])], 40, zr)
					]),
					S("div", Kr, [(r(!0), R(g, null, s(D(ne), (e) => (r(), R("details", {
						key: e.key,
						class: _(["bulk-filter-popover", { "has-value": e.kind === "text" ? !!D(te)(D(u).query, e.key) : !!D(ee)(D(u).query, e.key).length }]),
						"data-filter-field": e.key,
						open: U.value === e.key,
						onFocusout: oe
					}, [S("summary", { onClick: E((t) => q(e.key, t), ["prevent"]) }, [
						z(k(e.label), 1),
						e.kind === "enum" && D(ee)(D(u).query, e.key).length ? (r(), R("span", Yr, k(D(ee)(D(u).query, e.key).length), 1)) : p("", !0),
						n[37] ||= S("svg", {
							viewBox: "0 0 16 16",
							"aria-hidden": "true"
						}, [S("path", { d: "m4 6 4 4 4-4" })], -1)
					], 8, Jr), S("div", Xr, [S("div", Zr, [S("strong", null, k(e.label), 1), S("button", {
						type: "button",
						"aria-label": `关闭${e.label}筛选`,
						onClick: n[14] ||= (e) => ae(e)
					}, "完成", 8, Qr)]), e.kind === "text" ? (r(), R("label", $r, [z(k(e.label), 1), S("input", {
						"data-query-filter": e.key,
						value: D(te)(D(u).query, e.key),
						inputmode: "numeric",
						placeholder: "输入账号 ID",
						disabled: W.value,
						onInput: (t) => D(l).setQueryField(e.key, G(t))
					}, null, 40, ei)])) : (r(), R("div", ti, [(r(!0), R(g, null, s(D(l).filterOptionGroups(e.key), (t) => (r(), R(g, { key: t.key }, [t.label ? (r(), R("p", ni, k(t.label), 1)) : p("", !0), (r(!0), R(g, null, s(t.options, (t) => (r(), R("label", { key: t.value }, [
						S("input", {
							type: "checkbox",
							"data-query-filter": e.key,
							value: t.value,
							checked: D(ee)(D(u).query, e.key).includes(t.value),
							disabled: W.value,
							onChange: (n) => K(e.key, t.value, n.target.checked)
						}, null, 40, ri),
						S("span", null, k(t.label), 1),
						e.key === "promotion" && t.count !== null && t.count !== void 0 ? (r(), R("small", ii, k(t.count), 1)) : p("", !0)
					]))), 128))], 64))), 128)), D(l).filterOptions(e.key).length ? p("", !0) : (r(), R("span", ai, "暂无可用选项"))]))])], 42, qr))), 128))]),
					S("div", oi, [(r(!0), R(g, null, s(D(B), (e) => (r(), R("button", {
						key: e.key,
						type: "button",
						class: "bulk-filter-chip",
						"data-clear-query": e.key,
						"aria-label": e.removeLabel,
						disabled: W.value,
						onClick: (t) => D(l).clearFilter(e.key)
					}, [z(k(e.label), 1), n[38] ||= S("span", { "aria-hidden": "true" }, "×", -1)], 8, si))), 128)), D(B).length ? p("", !0) : (r(), R("span", ci, "全部未归档账号"))])
				], 512), [[F, !D(u).source]])
			])
		]), S("aside", li, [S("div", ui, [
			S("div", di, [S("div", null, [n[39] ||= S("span", { class: "bulk-side-kicker" }, "执行摘要", -1), S("strong", fi, k(D(N)), 1)])]),
			S("div", pi, k(D(j) == null ? D(u).source ? "创建时确认" : "匹配中" : `${D(j)} 个`), 1),
			S("p", mi, k(D(P)), 1),
			S("dl", hi, [
				S("div", null, [n[40] ||= S("dt", null, "操作", -1), S("dd", gi, k(D(w)?.label || D(u).operation_key), 1)]),
				S("div", null, [n[41] ||= S("dt", null, "范围", -1), S("dd", _i, k(D(M)), 1)]),
				S("div", null, [n[42] ||= S("dt", null, "本批并发", -1), S("dd", vi, k(D(u).max_concurrency), 1)])
			]),
			D(j) != null && D(j) >= 200 ? (r(), R("p", yi, "本批将处理 " + k(D(j)) + " 个账号。", 1)) : p("", !0),
			D(y) ? (r(), R("p", bi, k(D(y)), 1)) : p("", !0),
			D(x) ? (r(), R("button", {
				key: 2,
				type: "button",
				class: "bulk-link",
				onClick: n[15] ||= (e) => t.deps.callbacks.navigate("detail", { batch_id: D(x) })
			}, "查看批次 #" + k(D(x)), 1)) : p("", !0),
			d(ar, {
				pending: D(A),
				disabled: W.value,
				recovering: D(v),
				onRecover: D(l).recover
			}, null, 8, [
				"pending",
				"disabled",
				"recovering",
				"onRecover"
			]),
			S("div", xi, [S("button", {
				type: "submit",
				class: "jobs-tb-btn jobs-tb-btn--primary",
				"data-bulk-submit": "",
				disabled: W.value || D(j) === 0 || !D(C).length
			}, k(D(m) ? "正在创建批次…" : "创建并执行"), 9, Si), S("button", {
				type: "button",
				class: "jobs-tb-btn",
				"data-bulk-action": "create-paused",
				disabled: W.value || D(j) === 0 || !D(C).length,
				onClick: n[16] ||= (e) => D(l).createBatch(!0)
			}, k(D(m) ? "正在创建批次…" : "创建并暂停"), 9, Ci)]),
			n[43] ||= S("p", { class: "bulk-side-foot" }, "提交时固定账号范围，暂停后可继续原批次", -1)
		])])], 40, sr));
	}
}), [["__scopeId", "data-v-0233587d"]]), Ti = [
	"failed",
	"partial_success",
	"not_executed",
	"cancelled"
];
function Ei(e, t, n = e().view === "detail") {
	let r = L({ ...e() }), i = L(n), o = C(null), s = C(null), c = C(null), u = C([]), d = L(null), f = L(/* @__PURE__ */ new Set()), p = L([]), m = L(null), h = L(!1), g = L(!1), _ = L(!1), v = L(!1), y = L(!1), b = L(!1), x = L(""), S = L(""), w = L(""), T = C(null), E = !1, D = 0, k = !1, A, j = null, M = "", N = null, P = "", F = null, I = "", R = /* @__PURE__ */ new Map(), z = () => `${r.value.batch_id || ""}:${r.value.round_id || ""}`, B = () => `${z()}:${r.value.result_state || ""}`, V = () => `${B()}:${r.value.cursor || ""}`;
	function H(e) {
		let t = R.get(e);
		t?.controller.abort();
		let n = {
			generation: (t?.generation || 0) + 1,
			controller: new AbortController()
		};
		return R.set(e, n), n;
	}
	function U(e, t) {
		return !E && R.get(e) === t && !t.controller.signal.aborted;
	}
	function ee(...e) {
		for (let t of e) R.get(t)?.controller.abort(), R.delete(t);
		e.includes("detail") && (j = null, M = ""), e.includes("targets") && (N = null, P = ""), e.includes("report") && (F = null, I = "");
	}
	function W() {
		let e = new URLSearchParams({ view: r.value.round_id ? "round" : "current" });
		return r.value.round_id && e.set("round_id", X(r.value.round_id)), e;
	}
	function te(e = "") {
		return `/batches/${X(r.value.batch_id)}${e}`;
	}
	function ne(e) {
		return e instanceof Error ? e.message : String(e);
	}
	function re(e) {
		let t = new Map(u.value.map((e) => [X(e.id), e]));
		if (Array.isArray(e)) for (let n of e) {
			let e = Z(n);
			t.set(X(e.id), e);
		}
		u.value = [...t.values()].sort((e, t) => Number(t.round_no) - Number(e.round_no));
	}
	let ie = O(() => qn(o.value?.summary || o.value?.counts)), G = O(() => Z(o.value?.control)), K = O(() => G.value.revision ?? o.value?.control_revision), ae = O(() => ["ended", "completed"].includes(String(G.value.state || o.value?.control_state))), q = O(() => !!(G.value.paused || o.value?.is_paused)), oe = O(() => p.value.length > 0), se = O(() => s.value?.page?.has_more && s.value.page.next_cursor || null), ce = O(() => i.value && r.value.view === "detail" && (!ae.value || !!m.value || !!G.value.pending)), J = O(() => Object.hasOwn(On, Kn(o.value)));
	function le(e) {
		return !o.value || b.value || T.value || ae.value || G.value.pending ? !0 : e === "pause" ? q.value : e === "resume" ? !q.value : Z(o.value.capabilities || Z(o.value.operation).capabilities)[e] === !1;
	}
	function ue(e = !1) {
		if (!i.value || r.value.view !== "detail") return Promise.resolve();
		let n = V();
		if (N && P === n) return e || (_.value = !0), N;
		let a = H("targets");
		_.value = !e || !s.value, e || (S.value = "");
		let o = (async () => {
			try {
				let e = W();
				e.set("page_size", "50"), r.value.cursor && e.set("cursor", r.value.cursor), r.value.result_state && e.set("state[]", r.value.result_state);
				let n = await t.api.request(`${te("/targets")}?${e}`, { signal: a.controller.signal });
				if (U("targets", a)) {
					S.value = "";
					for (let e of n.items) Jn(e);
					s.value = n;
				}
			} catch (e) {
				U("targets", a) && (S.value = ne(e));
			} finally {
				U("targets", a) && (_.value = !1);
			}
		})();
		return N = o, P = n, o.finally(() => {
			N === o && (N = null, P = "");
		});
	}
	function de(e = !1, n = !e && !!c.value) {
		if (!i.value || r.value.view !== "detail" || !h.value || !J.value) return Promise.resolve();
		let a = z();
		if (F && I === a) return n || (v.value = !0), F;
		let s = ae.value || Z(o.value?.selected_round).state === "completed", l = s && c.value?.phase === "completed" && c.value.summary_revision === o.value?.summary_revision && A === K.value;
		if (!e && (l || !s && (c.value || w.value) && t.now() - D < 1e4)) return Promise.resolve();
		let u = H("report"), d = K.value, f = o.value?.summary_revision;
		v.value = !n || !c.value;
		let p = !1, m, g;
		return m = (async () => {
			try {
				let e = await t.api.request(`${te("/report")}?${W()}`, { signal: u.controller.signal });
				if (!U("report", u)) return;
				c.value = e, w.value = "", A = d, p = (ae.value || Z(o.value?.selected_round).state === "completed") && (f !== o.value?.summary_revision || d !== K.value);
			} catch (e) {
				U("report", u) && (w.value = ne(e));
			} finally {
				U("report", u) && (v.value = !1, D = t.now());
			}
			p && (F === g && (F = null, I = ""), de(!1, !0));
		})(), g = m.finally(() => {
			F === g && (F = null, I = "");
		}), F = g, I = a, g;
	}
	function fe() {
		return !i.value || r.value.view !== "detail" || !J.value ? Promise.resolve() : (h.value = !0, de(!!w.value));
	}
	function pe() {
		h.value = !1, ee("report"), v.value = !1;
	}
	function me(e = !1) {
		if (E || !i.value || r.value.view !== "detail" || !r.value.batch_id) return Promise.resolve();
		let t = e || !o.value;
		if (j && M === z()) return t && (g.value = !0), j;
		M = z();
		let n = Y(e).finally(() => {
			j === n && (j = null, M = "");
		});
		return j = n, n;
	}
	async function Y(e = !1) {
		if (E || !i.value || r.value.view !== "detail" || !r.value.batch_id) return;
		let n = e || !o.value, a = H("detail");
		g.value = n, e && (x.value = "");
		try {
			let n = await t.api.request(`${te()}?${W()}`, { signal: a.controller.signal });
			if (!U("detail", a)) return;
			x.value = "";
			let r = o.value?.summary_revision;
			if (o.value = n, re(n.rounds_head), n.selected_round && re([n.selected_round]), k || (d.value = typeof n.rounds_next_cursor == "string" ? n.rounds_next_cursor : null), m.value) {
				let e = u.value.find((e) => e.id === m.value);
				if (e && e.state !== "preparing") {
					if (m.value = null, e.state === "failed") {
						let n = e.preparation_error_code;
						t.callbacks.notify(`重跑名单准备失败${n ? `（${n}）` : ""}。`);
					} else e.completion_reason === "cancelled_before_freeze" ? t.callbacks.notify("重跑准备已取消，当前结果归属不变。") : t.callbacks.notify("重跑名单已固定，可以切换查看新轮次。");
				}
			}
			de(e, !e && !!c.value), (e || !s.value || r !== n.summary_revision) && await ue(!e);
		} catch (e) {
			U("detail", a) && (x.value = ne(e));
		} finally {
			U("detail", a) && (g.value = !1);
		}
	}
	async function he() {
		if (!i.value || r.value.view !== "detail" || !d.value || y.value) return;
		let e = H("rounds");
		y.value = !0;
		try {
			let n = new URLSearchParams({
				page_size: "20",
				cursor: d.value
			}), r = await t.api.request(`${te("/rounds")}?${n}`, { signal: e.controller.signal });
			U("rounds", e) && (re(r.items), d.value = r.page.has_more && r.page.next_cursor || null, k = !0);
		} catch (n) {
			if (U("rounds", e)) {
				let e = ne(n);
				t.callbacks.notify(/失败|错误/.test(e) ? e : `加载更多轮次失败：${e}`);
			}
		} finally {
			U("rounds", e) && (y.value = !1);
		}
	}
	function ge(e, n = !1) {
		n || (p.value = []), r.value = {
			...r.value,
			...e
		}, t.callbacks.updateNavigation(e);
	}
	async function _e() {
		se.value && !_.value && (p.value.push(r.value.cursor || ""), ge({ cursor: se.value }, !0));
	}
	async function ve() {
		oe.value && !_.value && ge({ cursor: p.value.pop() || "" }, !0);
	}
	async function ye() {
		ge({ cursor: "" });
	}
	async function be(e) {
		ge({
			result_state: e,
			cursor: ""
		});
	}
	async function xe(e) {
		ge({
			round_id: e === "current" ? "" : X(e),
			cursor: ""
		});
	}
	function Se(e, t) {
		let n = new Set(f.value);
		t ? n.add(X(e)) : n.delete(e), f.value = n;
	}
	function Ce(e) {
		for (let t of s.value?.items || []) Se(Jn(t), e);
	}
	function we() {
		f.value = /* @__PURE__ */ new Set();
	}
	function Te(e) {
		return (e === "unsuccessful" ? Ti : [e]).reduce((e, t) => e + (ie.value[t] || 0), 0);
	}
	function Ee() {
		T.value = null;
	}
	async function De(e) {
		if (!(b.value || E || !i.value || r.value.view !== "detail" || e.navigationKey !== V())) {
			b.value = !0, T.value = null;
			try {
				let n = await t.intents.submit(e.intentScope, e.path, e.body);
				if (t.callbacks.notify(e.kind === "retry" ? "重跑已受理，正在按固定时点的结果准备新轮次。" : "控制请求已受理，正在读取批次最新状态。"), E || e.navigationKey !== V()) return;
				e.kind === "retry" && (m.value = X(n.round_id || n.id), we()), await me(!0);
			} catch (n) {
				if (!E && e.navigationKey === V()) {
					let r = ne(n);
					t.callbacks.notify(/失败|错误/.test(r) ? r : `${e.kind === "retry" ? "重跑失败" : "操作失败"}：${r}`);
					let i = Z(n).code;
					["control_revision_conflict", "control_revision_changed"].includes(String(i)) && await me(!0);
				}
			} finally {
				b.value = !1;
			}
		}
	}
	async function Oe() {
		let e = T.value;
		e && await De(e);
	}
	async function ke(e) {
		if (!o.value || b.value || T.value) return;
		let t = e === "selected";
		if (!t && e !== "unsuccessful" && !Ti.includes(e)) return;
		let n = t ? [...f.value] : [], i = t ? n.length : Te(e);
		if (!i) return;
		let a = X(r.value.batch_id), s = r.value.round_id ? X(r.value.round_id) : null, c = {
			title: "确认重跑",
			description: `将在当前批次下新建一轮，重跑 ${i} 个账号；不会覆盖历史轮次。`,
			label: `重跑 ${i} 个`,
			count: i,
			scopeLabel: s ? "当前轮" : "当前结果",
			path: `/batches/${a}/rounds`,
			intentScope: `retry:${a}`,
			navigationKey: V(),
			kind: "retry",
			body: {
				source: {
					view: s ? "round" : "current",
					round_id: s,
					observed_summary_revision: o.value.summary_revision,
					observed_target_count: i
				},
				selection: t ? {
					kind: "targets",
					target_ids: n
				} : {
					kind: "result_filter",
					states: e === "unsuccessful" ? [...Ti] : [e]
				},
				retry_mode: "automatic"
			}
		};
		i >= 10 || e === "unsuccessful" ? T.value = c : await De(c);
	}
	async function Ae(e) {
		if (![
			"pause",
			"resume",
			"cancel_not_started",
			"request_stop"
		].includes(e) || le(e)) return;
		let t = ["pause", "resume"].includes(e), n = e === "request_stop", i = X(r.value.batch_id), a = r.value.round_id ? X(r.value.round_id) : null, s = (n ? ["running", "waiting"] : [
			"pending_submit",
			"waiting_account",
			"queued",
			"waiting"
		]).reduce((e, t) => e + (ie.value[t] || 0), 0), c = {
			title: n ? "停止正在执行" : "取消排队账号",
			description: n ? "已开始执行的账号会收到协作停止请求，正在收尾的步骤会完成，不会立即强制中断。" : "尚未开始的目标会取消；已开始账号链的必要步骤会继续收尾。",
			label: n ? "停止执行" : "取消排队",
			count: s,
			scopeLabel: !t && a ? "当前轮" : "整个批次",
			path: `/batches/${i}/control`,
			intentScope: `control:${i}:${e}`,
			navigationKey: V(),
			kind: "control",
			body: {
				action: e,
				expected_control_revision: G.value.revision ?? o.value?.control_revision,
				scope: !t && a ? {
					kind: "round",
					round_id: a
				} : { kind: "batch" }
			}
		};
		t ? await De(c) : T.value = c;
	}
	function je(e) {
		if (!o.value) return;
		let n = Z(o.value.selection_summary).query || o.value.query_spec || Z(o.value.selection).query_spec;
		(e || n) && t.callbacks.copyBatch?.(n || {}, e ? {
			kind: "batch_targets",
			batch_id: X(r.value.batch_id),
			selection: { kind: "all" }
		} : null, Kn(o.value));
	}
	function Me(e) {
		i.value = e, e || (ee("detail", "targets", "report", "rounds"), g.value = !1, _.value = !1, v.value = !1, y.value = !1, T.value = null);
	}
	return a(e, (e) => {
		JSON.stringify(e) !== JSON.stringify(r.value) && (p.value = [], r.value = { ...e });
	}, {
		deep: !0,
		flush: "sync"
	}), a(() => r.value.view, (e) => {
		e !== "detail" && (pe(), Me(!1));
	}, { flush: "sync" }), a(() => [
		z(),
		B(),
		r.value.cursor || "",
		r.value.batch_id
	], (e, t) => {
		T.value = null, !t || e[0] !== t[0] ? (e[3] !== t?.[3] && (h.value = !1), ee("detail", "targets", "report", "rounds"), o.value = null, s.value = null, c.value = null, u.value = [], d.value = null, k = !1, D = 0, A = void 0, x.value = "", w.value = "", S.value = "", g.value = !1, _.value = !1, v.value = !1, y.value = !1, we(), p.value = [], m.value = null, me()) : (e[1] !== t[1] && (we(), p.value = []), s.value = null, ue());
	}, {
		immediate: !0,
		flush: "sync"
	}), l(() => {
		E = !0, ee("detail", "targets", "report", "rounds"), T.value = null;
	}), {
		navigation: r,
		detail: o,
		targets: s,
		report: c,
		reportOpen: h,
		rounds: u,
		roundsCursor: d,
		selected: f,
		pendingRound: m,
		loading: g,
		targetsLoading: _,
		reportLoading: v,
		roundsLoading: y,
		writing: b,
		error: x,
		targetError: S,
		reportError: w,
		confirmation: T,
		counts: ie,
		ended: ae,
		paused: q,
		needsPolling: ce,
		hasReport: J,
		hasPrevious: oe,
		nextCursor: se,
		controlDisabled: le,
		refresh: me,
		loadTargets: ue,
		openReport: fe,
		closeReport: pe,
		refreshReport: de,
		moreRounds: he,
		next: _e,
		previous: ve,
		first: ye,
		setFilter: be,
		setRound: xe,
		toggleTarget: Se,
		selectPage: Ce,
		clearSelection: we,
		retryCount: Te,
		retry: ke,
		control: Ae,
		confirm: Oe,
		cancelConfirmation: Ee,
		copyBatch: je,
		setVisible: Me
	};
}
// src/features/bulk/BulkBusinessStats.vue?vue&type=script&setup=true&lang.ts
var Di = {
	key: 0,
	class: "bulk-business-groups"
}, Oi = { class: "bulk-business-heading" }, ki = { class: "bulk-business-metrics" }, Ai = {
	key: 1,
	class: "bulk-report-empty"
}, ji = /* @__PURE__ */ t({
	__name: "BulkBusinessStats",
	props: {
		metrics: {},
		groups: {}
	},
	setup(e) {
		let t = e, n = O(() => t.groups ?? Bn(t.metrics));
		return (e, t) => n.value.length ? (r(), R("div", Di, [(r(!0), R(g, null, s(n.value, (e) => (r(), R("section", {
			key: e.title,
			class: "bulk-business-group"
		}, [S("header", Oi, [S("h4", null, k(e.title), 1), S("span", null, k(e.title === "国家查询项" ? "项" : "账号数"), 1)]), S("dl", ki, [(r(!0), R(g, null, s(e.items, (e) => (r(), R("div", { key: e.title }, [S("dt", null, k(e.title), 1), S("dd", null, k(D($)(e.value)), 1)]))), 128))])]))), 128))])) : (r(), R("p", Ai, "暂无已确认的功能统计。"));
	}
}), Mi = ["aria-label"], Ni = { role: "status" }, Pi = {
	key: 1,
	class: "bulk-plan-report",
	"aria-labelledby": "bulkPlanReportTitle"
}, Fi = { class: "bulk-report-header" }, Ii = { class: "bulk-report-heading-line" }, Li = { id: "bulkPlanReportTitle" }, Ri = { class: "bulk-report-updated" }, zi = {
	key: 0,
	class: "bulk-report-sync",
	role: "status"
}, Bi = { class: "bulk-report-outcomes" }, Vi = { class: "bulk-report-outcome-note" }, Hi = { class: "bulk-report-execution" }, Ui = { "aria-label": "账号执行耗时" }, Wi = { class: "bulk-report-section-head" }, Gi = { class: "bulk-report-durations" }, Ki = { class: "is-average" }, qi = { class: "bulk-report-note" }, Ji = {
	key: 0,
	"aria-label": "AT 检查与自动刷新"
}, Yi = { class: "bulk-report-at-causes" }, Xi = { class: "bulk-report-at-results" }, Zi = { class: "bulk-report-note" }, Qi = {
	key: 1,
	"aria-label": "功能统计"
}, $i = {
	key: 1,
	class: "bulk-report-distributions"
}, ea = {
	class: "bulk-report-offers",
	"aria-label": "优惠结果"
}, ta = { class: "bulk-report-offer-totals" }, na = { class: "bulk-report-offer-list" }, ra = { class: "bulk-report-offer-line" }, ia = {
	class: "bulk-report-rail",
	"aria-hidden": "true"
}, aa = { class: "bulk-report-kind-list" }, oa = {
	key: 0,
	class: "bulk-report-empty"
}, sa = {
	class: "bulk-report-plans",
	"aria-label": "当前订阅套餐"
}, ca = { class: "bulk-report-plan-list" }, la = {
	key: 0,
	class: "bulk-report-empty"
}, ua = {
	key: 2,
	class: "bulk-business-details"
}, da = /* @__PURE__ */ t({
	__name: "BulkReport",
	props: {
		report: {},
		formatDateTime: { type: Function }
	},
	setup(e) {
		let t = e, n = O(() => Object.hasOwn(On, String(t.report.operation_key))), i = O(() => Z(t.report.totals)), a = O(() => Z(t.report.duration)), o = O(() => Z(t.report.at_refresh)), c = O(() => Z(t.report.offers)), l = O(() => t.report.phase === "completed"), u = O(() => t.report.operation_key === "plan_check"), f = O(() => kn(t.report.plans).sort((e, t) => e.plan === "unknown" ? 1 : t.plan === "unknown" ? -1 : (Q(t.accounts) || 0) - (Q(e.accounts) || 0))), m = O(() => kn(c.value.by_plan).sort((e, t) => (Q(t.accounts) || 0) - (Q(e.accounts) || 0) || In(e.plan).localeCompare(In(t.plan)))), h = O(() => Math.max(0, ...f.value.map((e) => Q(e.accounts) || 0))), v = O(() => Math.max(0, ...m.value.map((e) => Q(e.accounts) || 0))), y = O(() => Bn(t.report.business_summary)), b = [
			[
				"成功",
				"success",
				"is-success"
			],
			[
				"失败",
				"failed",
				"is-danger"
			],
			[
				"部分成功",
				"partial_success",
				"is-warning"
			],
			[
				"待完成",
				"active",
				""
			]
		], x = [
			["AT 过期", "expired_accounts"],
			["远端拒绝 AT", "invalid_accounts"],
			["缺少 AT", "missing_token_accounts"]
		], C = [
			[
				"尝试刷新",
				"attempted_accounts",
				""
			],
			[
				"刷新成功",
				"succeeded_accounts",
				"is-success"
			],
			[
				"刷新失败",
				"failed_accounts",
				"is-danger"
			],
			[
				"刷新中",
				"pending_accounts",
				""
			]
		], w = [
			[
				"有优惠账号",
				"with_offer_accounts",
				"多个国家只算一个账号"
			],
			[
				"确认无优惠",
				"confirmed_no_offer_accounts",
				"完整查询成功且无优惠"
			],
			[
				"优惠待确认",
				"unknown_accounts",
				"含待完成、未执行或缺少结果"
			]
		];
		return (t, T) => n.value && e.report.population_ready === !1 ? (r(), R("section", {
			key: 0,
			class: "bulk-plan-report bulk-report-placeholder",
			"aria-label": D(An)(e.report.operation_key) + "报告"
		}, [S("h3", null, k(D(An)(e.report.operation_key)) + "报告", 1), S("p", Ni, k(D(Mn)(e.report)) + " · " + k(e.report.phase === "preparing" ? "账号名单准备中，固定后生成报告。" : "该轮名单未固定，无法生成账号统计。"), 1)], 8, Mi)) : n.value ? (r(), R("section", Pi, [
			S("header", Fi, [S("div", null, [S("div", Ii, [S("h3", Li, k(D(An)(e.report.operation_key)) + k(l.value ? "完成报告" : "实时报告"), 1), S("span", { class: _(["bulk-report-phase", { "is-completed": l.value }]) }, k(l.value ? "已完成" : e.report.phase === "preparing" ? "名单准备中" : "统计更新中"), 3)]), S("p", null, k(D(Mn)(e.report)) + " · " + k(D($)(i.value.accounts)) + " 个账号", 1)]), S("span", Ri, "更新于 " + k(e.formatDateTime(e.report.generated_at)), 1)]),
			D(Z)(e.report.projection).state && D(Z)(e.report.projection).state !== "current" ? (r(), R("p", zi, k(D(Z)(e.report.projection).state === "failed" ? "结果汇总暂时失败，以下统计尚未收齐，请稍后刷新。" : "执行结果正在汇总，以下统计尚未收齐。"), 1)) : p("", !0),
			S("dl", Bi, [(r(), R(g, null, s(b, ([e, t, n]) => S("div", {
				key: t,
				class: _(["bulk-report-metric", n])
			}, [S("dt", null, k(e), 1), S("dd", null, [z(k(D($)(i.value[t])), 1), T[0] ||= S("span", null, "个", -1)])], 2)), 64))]),
			S("div", Vi, [
				S("span", null, "已结束 " + k(D($)(i.value.completed)) + " / " + k(D($)(i.value.accounts)) + " 个", 1),
				S("span", null, "未执行 " + k(D($)(i.value.not_executed)) + " 个", 1),
				S("span", null, "已取消 " + k(D($)(i.value.cancelled)) + " 个", 1)
			]),
			S("div", Hi, [S("section", Ui, [
				S("div", Wi, [T[1] ||= S("h4", null, "账号执行耗时", -1), S("span", null, "已结束样本 " + k(D($)(a.value.sample_count)) + " 个", 1)]),
				S("dl", Gi, [
					S("div", Ki, [T[2] ||= S("dt", null, "平均耗时", -1), S("dd", null, k(D(jn)(a.value.avg_seconds)), 1)]),
					S("div", null, [T[3] ||= S("dt", null, "最快", -1), S("dd", null, k(D(jn)(a.value.min_seconds)), 1)]),
					S("div", null, [T[4] ||= S("dt", null, "最慢", -1), S("dd", null, k(D(jn)(a.value.max_seconds)), 1)])
				]),
				S("p", qi, [z(" 从账号开始执行到结束，" + k(u.value ? "含自动刷新及链内等待" : "含链内等待") + "，不含开始前排队。", 1), (D(Q)(a.value.missing_count) || 0) > 0 ? (r(), R(g, { key: 0 }, [z(k(D($)(a.value.missing_count)) + " 个已结束账号缺少有效耗时，未计入均值。", 1)], 64)) : D(Q)(a.value.sample_count) === 0 ? (r(), R(g, { key: 1 }, [z(" 暂无有效耗时样本。")], 64)) : p("", !0)])
			]), u.value ? (r(), R("section", Ji, [
				T[8] ||= S("div", { class: "bulk-report-section-head" }, [S("h4", null, "AT 检查与自动刷新"), S("span", null, "按账号去重")], -1),
				S("dl", Yi, [(r(), R(g, null, s(x, ([e, t]) => S("div", {
					key: t,
					class: "bulk-report-minor"
				}, [S("dt", null, k(e), 1), S("dd", null, [z(k(D($)(o.value[t])), 1), T[5] ||= S("span", null, "个", -1)])])), 64))]),
				S("dl", Xi, [(r(), R(g, null, s(C, ([e, t, n]) => S("div", {
					key: t,
					class: _(["bulk-report-minor", n])
				}, [S("dt", null, k(e), 1), S("dd", null, [z(k(D($)(o.value[t])), 1), T[6] ||= S("span", null, "个", -1)])], 2)), 64))]),
				S("p", Zi, [
					D(Q)(o.value.not_needed_accounts) === null ? p("", !0) : (r(), R(g, { key: 0 }, [z("未触发刷新 " + k(D($)(o.value.not_needed_accounts)) + " 个 · ", 1)], 64)),
					z("刷新状态待确认 " + k(D($)(o.value.unknown_accounts)) + " 个", 1),
					D(Q)(o.value.not_executed_accounts) === null ? p("", !0) : (r(), R(g, { key: 1 }, [z(" · 未开始执行 " + k(D($)(o.value.not_executed_accounts)) + " 个", 1)], 64)),
					T[7] ||= z("。待确认含执行中尚无结果及历史证据缺失；触发原因可能重叠，远端拒绝不等于本地过期。 ", -1)
				])
			])) : (r(), R("section", Qi, [T[9] ||= S("div", { class: "bulk-report-section-head" }, [S("h4", null, "功能统计"), S("span", null, "当前查看范围")], -1), d(ji, { groups: y.value }, null, 8, ["groups"])]))]),
			u.value ? (r(), R("div", $i, [S("section", ea, [
				T[13] ||= S("div", { class: "bulk-report-section-head" }, [S("div", null, [S("h4", null, "优惠结果"), S("p", null, "统计本次查到的可用优惠，按账号去重")])], -1),
				S("dl", ta, [(r(), R(g, null, s(w, ([e, t, n]) => S("div", {
					key: t,
					class: _(["bulk-report-metric", { "is-accent": t === "with_offer_accounts" }])
				}, [
					S("dt", null, k(e), 1),
					S("dd", null, [z(k(D($)(c.value[t])), 1), T[10] ||= S("span", null, "个", -1)]),
					S("small", null, k(n), 1)
				], 2)), 64))]),
				S("div", na, [(r(!0), R(g, null, s(m.value, (e) => (r(), R("div", {
					key: String(e.plan),
					class: "bulk-report-offer-row"
				}, [
					S("div", ra, [S("strong", null, k(D(In)(e.plan)), 1), S("span", null, [S("b", null, k(D($)(e.accounts)), 1), T[11] ||= z(" 个账号", -1)])]),
					S("span", ia, [S("span", { style: N({ width: D(Rn)(e.accounts, v.value) }) }, null, 4)]),
					S("dl", aa, [(r(!0), R(g, null, s(D(kn)(e.kinds), (e) => (r(), R("div", { key: String(e.kind) }, [S("dt", null, k(D(Ln)(e.kind)), 1), S("dd", null, [z(k(D($)(e.accounts)), 1), T[12] ||= S("span", null, "个", -1)])]))), 128))])
				]))), 128)), m.value.length ? p("", !0) : (r(), R("p", oa, k(D(Q)(c.value.with_offer_accounts) === 0 ? "本次尚未查到可用优惠。" : "暂无优惠套餐明细。"), 1))]),
				T[14] ||= S("p", { class: "bulk-report-note" }, "同一账号可符合多个套餐或优惠，分项数量可能重叠。", -1)
			]), S("section", sa, [
				T[16] ||= S("div", { class: "bulk-report-section-head" }, [S("div", null, [S("h4", null, "当前订阅套餐"), S("p", null, "本次查询确认的套餐状态")])], -1),
				S("dl", ca, [(r(!0), R(g, null, s(f.value, (e) => (r(), R("div", {
					key: String(e.plan),
					class: _({ "is-unknown": e.plan === "unknown" })
				}, [S("dt", null, k(D(In)(e.plan)), 1), S("dd", null, [S("span", null, [z(k(D($)(e.accounts)), 1), T[15] ||= S("small", null, "个", -1)]), S("span", {
					class: _(["bulk-report-rail", { "is-muted": e.plan === "unknown" }]),
					"aria-hidden": "true"
				}, [S("span", { style: N({ width: D(Rn)(e.accounts, h.value) }) }, null, 4)], 2)])], 2))), 128)), f.value.length ? p("", !0) : (r(), R("div", la, "暂无套餐结果。"))]),
				T[17] ||= S("p", { class: "bulk-report-note" }, "“尚未确认”包含待完成、失败或缺少套餐记录的账号。", -1)
			])])) : p("", !0),
			u.value && y.value.length ? (r(), R("details", ua, [T[18] ||= S("summary", null, [z("更多查询统计"), S("span", null, "展开查看")], -1), d(ji, { groups: y.value }, null, 8, ["groups"])])) : p("", !0)
		])) : p("", !0);
	}
}), fa = ["aria-label"], pa = {
	key: 0,
	role: "status"
}, ma = {
	key: 2,
	class: "bulk-report-load-error"
}, ha = {
	class: "bulk-error",
	role: "alert"
}, ga = ["disabled"], _a = /* @__PURE__ */ t({
	__name: "BulkReportView",
	props: {
		operationKey: {},
		report: {},
		error: {},
		loading: { type: Boolean },
		formatDateTime: { type: Function },
		onRetry: { type: Function }
	},
	setup(e) {
		let t = e, n = O(() => Object.hasOwn(On, t.operationKey)), i = O(() => `${On[t.operationKey]}报告`);
		return (t, a) => n.value ? (r(), R(g, { key: 0 }, [e.report && e.report.operation_key === e.operationKey ? (r(), x(da, {
			key: 0,
			report: e.report,
			"format-date-time": e.formatDateTime
		}, null, 8, ["report", "format-date-time"])) : (r(), R("section", {
			key: 1,
			class: "bulk-plan-report bulk-report-placeholder",
			"aria-label": i.value
		}, [S("h3", null, k(i.value), 1), e.error ? p("", !0) : (r(), R("p", pa, "正在汇总本次执行结果…"))], 8, fa)), e.error ? (r(), R("div", ma, [S("p", ha, k(e.error), 1), S("button", {
			type: "button",
			class: "jobs-tb-btn",
			"data-bulk-action": "report-refresh",
			disabled: e.loading,
			onClick: a[0] ||= E((t) => e.onRetry(), ["stop"])
		}, " 重新读取报告 ", 8, ga)])) : p("", !0)], 64)) : p("", !0);
	}
}), va = ["aria-busy"], ya = {
	key: 0,
	class: "ui-list-feedback is-error bulk-error",
	role: "alert"
}, ba = {
	class: "ui-table-scroll bulk-target-scroll",
	role: "region",
	"aria-label": "账号明细内容",
	tabindex: "0"
}, xa = { class: "ui-table ui-table--sticky-end bulk-table bulk-target-table" }, Sa = { class: "ui-col-check" }, Ca = [
	"disabled",
	"checked",
	"indeterminate"
], wa = { class: "list-filter-options bulk-target-filter" }, Ta = { class: "list-filter-option" }, Ea = ["checked"], Da = [
	"value",
	"checked",
	"onChange",
	"onClick"
], Oa = { class: "list-filter-actions" }, ka = ["disabled"], Aa = ["data-bulk-row-target"], ja = {
	class: "ui-col-check bulk-target-check",
	"data-label": "选择"
}, Ma = [
	"data-bulk-target",
	"aria-label",
	"checked",
	"onChange"
], Na = {
	class: "bulk-target-id",
	"data-label": "ID"
}, Pa = ["aria-label", "onClick"], Fa = {
	class: "bulk-target-account",
	"data-label": "账号"
}, Ia = ["title", "onClick"], La = {
	class: "bulk-target-state",
	"data-label": "结果 / 阶段"
}, Ra = { class: "bulk-target-status-line" }, za = ["onClick"], Ba = {
	class: "bulk-target-summary",
	"data-label": "结果摘要"
}, Va = [
	"title",
	"aria-label",
	"onClick"
], Ha = {
	class: "bulk-target-reason",
	"data-label": "错误分类"
}, Ua = ["title", "onClick"], Wa = {
	class: "bulk-target-actions",
	"data-label": "操作"
}, Ga = { class: "bulk-target-action-line" }, Ka = ["onClick"], qa = { key: 1 }, Ja = ["onClick"], Ya = {
	key: 0,
	class: "bulk-vue-result-details"
}, Xa = /* @__PURE__ */ t({
	__name: "BulkTargets",
	props: {
		items: {},
		selected: {},
		loading: { type: Boolean },
		error: {},
		scope: {},
		resultState: { default: "" },
		resultCounts: { default: () => ({}) },
		resultTotal: {},
		resultStates: { default: () => [] },
		openTask: {}
	},
	emits: [
		"toggle",
		"selectPage",
		"retry",
		"filter"
	],
	setup(e, { expose: t, emit: n }) {
		let o = e, l = n, u = L(null), f = C(o.items), m = O(() => f.value.map(Zn)), h = O(() => m.value.filter((e) => o.selected.has(e.id)).length), v = L(!1), y = O(() => [.../* @__PURE__ */ new Set([...o.resultStates, ...o.resultState ? [o.resultState] : []])]);
		function b(e) {
			v.value = !1, l("filter", e);
		}
		function T(e, t) {
			t.detail <= 0 || b(e);
		}
		function E() {
			let e = window.getSelection();
			return !!(e?.toString() && e.anchorNode && u.value?.contains(e.anchorNode));
		}
		function A() {
			E() || (f.value = o.items);
		}
		a(() => o.items, (e) => {
			E() && e.length || (f.value = e);
		}), a(() => o.scope, () => {
			f.value = o.items;
		}), c(() => document.addEventListener("selectionchange", A)), w(() => document.removeEventListener("selectionchange", A));
		let j = L(!1), M = C(null), N = null;
		function P(e, t) {
			M.value = { ...e }, N = t.currentTarget, j.value = !0;
		}
		function F(e) {
			e.preventDefault();
			let t = N;
			if (N = null, !t?.isConnected || t.hasAttribute("disabled") || t.closest("[hidden],[inert]")) return;
			let n = t;
			for (; n;) {
				if (getComputedStyle(n).display === "none" || getComputedStyle(n).visibility === "hidden") return;
				n = n.parentElement;
			}
			t.focus({ preventScroll: !0 });
		}
		function I() {
			j.value = !1, v.value = !1;
		}
		function H(e) {
			return e.target.checked;
		}
		function ee(e, t = null) {
			o.openTask(e, t);
		}
		return t({ close: I }), (t, n) => (r(), R(g, null, [S("div", {
			ref_key: "host",
			ref: u,
			class: "bulk-targets",
			"aria-busy": e.loading
		}, [e.error ? (r(), R("div", ya, [z(k(e.error) + " ", 1), S("button", {
			type: "button",
			class: "ui-link",
			onClick: n[0] ||= (e) => l("retry")
		}, "重试读取明细")])) : p("", !0), S("div", ba, [S("table", xa, [S("thead", null, [S("tr", null, [
			S("th", Sa, [S("input", {
				type: "checkbox",
				"data-select-page": "",
				"aria-label": "选择当前页目标",
				disabled: !m.value.length,
				checked: m.value.length > 0 && h.value === m.value.length,
				indeterminate: h.value > 0 && h.value < m.value.length,
				onChange: n[1] ||= (e) => l("selectPage", H(e))
			}, null, 40, Ca)]),
			n[11] ||= S("th", null, "ID", -1),
			n[12] ||= S("th", null, "账号", -1),
			S("th", null, [e.resultStates.length ? (r(), x(V, {
				key: 0,
				label: "结果状态",
				"trigger-label": "结果 / 阶段",
				active: !!e.resultState,
				summary: D(Gn)(e.resultState),
				open: v.value,
				"onUpdate:open": n[6] ||= (e) => v.value = e
			}, {
				default: i(() => [S("fieldset", wa, [
					n[10] ||= S("legend", { class: "ui-sr-only" }, "结果状态", -1),
					S("label", Ta, [
						S("input", {
							type: "radio",
							name: "bulk-target-state",
							value: "",
							checked: !e.resultState,
							onChange: n[2] ||= (e) => b(""),
							onClick: n[3] ||= (e) => T("", e)
						}, null, 40, Ea),
						n[9] ||= S("span", null, "全部", -1),
						S("strong", null, k(D($)(e.resultTotal)), 1)
					]),
					(r(!0), R(g, null, s(y.value, (t) => (r(), R("label", {
						key: t,
						class: "list-filter-option"
					}, [
						S("input", {
							type: "radio",
							name: "bulk-target-state",
							value: t,
							checked: e.resultState === t,
							onChange: (e) => b(t),
							onClick: (e) => T(t, e)
						}, null, 40, Da),
						S("span", null, k(D(Gn)(t)), 1),
						S("strong", null, k(e.resultCounts[t] || 0), 1)
					]))), 128))
				]), S("div", Oa, [S("button", {
					type: "button",
					disabled: !e.resultState,
					onClick: n[4] ||= (e) => b("")
				}, "清除此列", 8, ka), S("button", {
					type: "button",
					class: "list-filter-primary",
					onClick: n[5] ||= (e) => v.value = !1
				}, "完成")])]),
				_: 1
			}, 8, [
				"active",
				"summary",
				"open"
			])) : (r(), R(g, { key: 1 }, [z("结果 / 阶段")], 64))]),
			n[13] ||= S("th", null, "结果摘要", -1),
			n[14] ||= S("th", null, "错误分类", -1),
			n[15] ||= S("th", null, "操作", -1)
		])]), S("tbody", null, [(r(!0), R(g, null, s(m.value, (t) => (r(), R("tr", {
			key: t.id,
			"data-bulk-row-target": t.id
		}, [
			S("td", ja, [S("input", {
				type: "checkbox",
				"data-bulk-target": t.id,
				"aria-label": "选择账号 " + t.account,
				checked: e.selected.has(t.id),
				onChange: (e) => l("toggle", t.id, H(e))
			}, null, 40, Ma)]),
			S("td", Na, [S("button", {
				type: "button",
				class: "bulk-cell-detail",
				"aria-label": "查看完整账号 ID：" + t.accountId,
				onClick: (e) => P(t, e)
			}, "#" + k(t.accountId), 9, Pa)]),
			S("td", Fa, [S("button", {
				type: "button",
				class: "bulk-cell-detail",
				title: t.account,
				onClick: (e) => P(t, e)
			}, k(t.account), 9, Ia)]),
			S("td", La, [S("div", Ra, [S("span", { class: _(["ui-badge bulk-badge", `ui-badge--${D(Wn)(t.stateKey)}`]) }, k(t.state), 3), t.stage && !["—", "-"].includes(t.stage) ? (r(), R("button", {
				key: 0,
				type: "button",
				class: "bulk-cell-detail bulk-target-stage",
				onClick: (e) => P(t, e)
			}, k(t.stage), 9, za)) : p("", !0)])]),
			S("td", Ba, [d(B, {
				text: t.summaryShort,
				title: t.summary
			}, {
				default: i(() => [S("button", {
					type: "button",
					class: "bulk-cell-detail",
					"data-result-detail": "",
					title: t.summary,
					"aria-label": "查看完整结果摘要：" + t.summary,
					onClick: (e) => P(t, e)
				}, k(t.summaryShort), 9, Va)]),
				_: 2
			}, 1032, ["text", "title"])]),
			S("td", Ha, [t.reason ? (r(), x(B, {
				key: 0,
				text: t.reasonShort,
				title: t.reason
			}, {
				default: i(() => [S("button", {
					type: "button",
					class: "bulk-cell-detail",
					title: t.reason,
					onClick: (e) => P(t, e)
				}, k(t.reasonShort), 9, Ua)]),
				_: 2
			}, 1032, ["text", "title"])) : (r(), R(g, { key: 1 }, [z("—")], 64))]),
			S("td", Wa, [S("div", Ga, [t.taskId ? (r(), R("button", {
				key: 0,
				type: "button",
				class: "ui-link",
				"data-owned-task": "",
				onClick: (e) => ee(t.taskId, t.runId)
			}, "查看执行", 8, Ka)) : (r(), R("span", qa, "尚未创建执行")), t.blockerTaskId ? (r(), R("button", {
				key: 2,
				type: "button",
				class: "ui-link",
				"data-blocker-task": "",
				title: "查看占用任务（其他执行）",
				onClick: (e) => ee(t.blockerTaskId)
			}, "查看占用", 8, Ja)) : p("", !0)])])
		], 8, Aa))), 128)), m.value.length ? p("", !0) : (r(), x(U, {
			key: 0,
			colspan: 7,
			loading: e.loading,
			"loading-title": "正在读取账号明细…",
			title: "当前条件下没有目标",
			text: "更改结果筛选不会改变本批固定名单。"
		}, null, 8, ["loading"]))])])])], 8, va), d(D(ye), {
			open: j.value,
			"onUpdate:open": n[8] ||= (e) => j.value = e
		}, {
			default: i(() => [d(D(Me), null, {
				default: i(() => [d(D(je), { class: "bulk-vue-overlay" }), d(D(Oe), {
					class: "bulk-vue-dialog",
					onEscapeKeyDown: n[7] ||= (e) => {
						e.preventDefault(), I();
					},
					onCloseAutoFocus: F
				}, {
					default: i(() => [
						d(D(Ne), null, {
							default: i(() => [...n[16] ||= [z("账号执行详情", -1)]]),
							_: 1
						}),
						d(D(ke), null, {
							default: i(() => [z(k(M.value?.account) + " · 账号 #" + k(M.value?.accountId), 1)]),
							_: 1
						}),
						M.value ? (r(), R("dl", Ya, [
							n[19] ||= S("dt", null, "结果 / 阶段", -1),
							S("dd", null, k(M.value.state) + " · " + k(M.value.stage || "—"), 1),
							n[20] ||= S("dt", null, "结果摘要", -1),
							S("dd", null, k(M.value.summary), 1),
							M.value.capabilities ? (r(), R(g, { key: 0 }, [n[17] ||= S("dt", null, "能力结果", -1), S("dd", null, k(M.value.capabilities), 1)], 64)) : p("", !0),
							n[21] ||= S("dt", null, "错误分类 / 错误码", -1),
							S("dd", null, k(M.value.reasonContent || "—"), 1),
							n[22] ||= S("dt", null, "所属执行", -1),
							S("dd", null, k(M.value.taskId ? "任务 #" + M.value.taskId : "尚未创建执行") + k(M.value.runId ? " · 运行 #" + M.value.runId : ""), 1),
							M.value.blockerTaskId ? (r(), R(g, { key: 1 }, [n[18] ||= S("dt", null, "占用任务（其他执行）", -1), S("dd", null, "#" + k(M.value.blockerTaskId), 1)], 64)) : p("", !0)
						])) : p("", !0),
						d(D(be), {
							class: "jobs-tb-btn",
							"data-close-detail": ""
						}, {
							default: i(() => [...n[23] ||= [z("关闭", -1)]]),
							_: 1
						})
					]),
					_: 1
				})]),
				_: 1
			})]),
			_: 1
		}, 8, ["open"])], 64));
	}
}), Za = ["aria-busy"], Qa = {
	key: 0,
	class: "bulk-error",
	role: "alert"
}, $a = {
	key: 1,
	class: "bulk-card bulk-overview"
}, eo = { class: "bulk-detail-toolbar" }, to = { class: "bulk-detail-meta" }, no = { class: "bulk-settings bulk-detail-settings" }, ro = {
	key: 0,
	class: "bulk-projection-note"
}, io = { class: "bulk-actions" }, ao = { class: "bulk-round-picker" }, oo = ["value"], so = ["value"], co = ["value"], lo = ["disabled"], uo = ["disabled"], fo = { class: "bulk-control-strip" }, po = { class: "bulk-control-copy" }, mo = { class: "bulk-view-note" }, ho = { key: 0 }, go = { key: 1 }, _o = { key: 2 }, vo = { key: 3 }, yo = {
	key: 0,
	class: "bulk-view-note"
}, bo = {
	key: 0,
	class: "bulk-actions",
	role: "group",
	"aria-label": "运行控制"
}, xo = [
	"data-bulk-action",
	"disabled",
	"onClick"
], So = { class: "bulk-summary-grid" }, Co = { class: "bulk-summary-item" }, wo = { class: "bulk-summary-item" }, To = { class: "bulk-summary-item is-success" }, Eo = { class: "bulk-summary-item is-warning" }, Do = { class: "bulk-card bulk-results-card" }, Oo = { class: "bulk-results-heading" }, ko = ["disabled"], Ao = { class: "bulk-retry-toolbar" }, jo = ["value"], Mo = ["disabled"], No = ["disabled"], Po = {
	key: 0,
	class: "bulk-notice",
	role: "status"
}, Fo = {
	class: "bulk-target-count-row",
	"data-bulk-target-count-row": ""
}, Io = {
	class: "bulk-target-count",
	role: "status"
}, Lo = { class: "bulk-report-dialog-heading" }, Ro = { id: "bulkReportDialogTitle" }, zo = { id: "bulkReportDialogDescription" }, Bo = { class: "bulk-actions" }, Vo = ["disabled"], Ho = ["aria-busy"], Uo = { class: "bulk-vue-dialog-actions" }, Wo = /*#__PURE__*/ I(/* @__PURE__ */ t({
	__name: "BulkDetail",
	props: {
		navigation: {},
		deps: {},
		visible: {
			type: Boolean,
			default: void 0
		}
	},
	emits: ["reportClose"],
	setup(t, { expose: n, emit: c }) {
		let l = t, u = c, f = Ei(() => l.navigation, l.deps, l.visible ?? l.navigation.view === "detail"), { navigation: h, detail: v, targets: b, report: C, reportOpen: w, rounds: T, roundsCursor: A, selected: j, pendingRound: M, loading: N, targetsLoading: P, reportLoading: F, roundsLoading: I, writing: B, error: V, targetError: U, reportError: ee, confirmation: W, counts: te, ended: ne, paused: re, hasReport: ie, hasPrevious: G, nextCursor: K } = f, ae = O(() => v.value?.name || v.value?.title || "批次详情"), q = L(null), oe = L(), se = L("failed"), ce = L(l.visible ?? l.navigation.view === "detail"), J = O(() => w.value && ce.value && h.value.view === "detail");
		ge(oe, () => J.value, () => ce.value && h.value.view === "detail");
		let le = O(() => [
			"success",
			"partial_success",
			"failed",
			"not_executed",
			"cancelled"
		].reduce((e, t) => e + (te.value[t] || 0), 0)), ue = O(() => [
			"pending_submit",
			"waiting_account",
			"queued",
			"running",
			"waiting"
		].reduce((e, t) => e + (te.value[t] || 0), 0)), de = O(() => T.value.find((e) => e.id === h.value.round_id)), fe = O(() => !!(Z(v.value?.selection_summary).query || v.value?.query_spec || Z(v.value?.selection).query_spec)), pe = [
			"running",
			"queued",
			"success",
			"failed",
			"partial_success",
			"pending_submit",
			"waiting_account",
			"waiting",
			"not_executed",
			"cancelled"
		], me = O(() => h.value.result_state ? [{
			key: "result_state",
			label: `结果状态：${Gn(h.value.result_state)}`,
			title: `结果状态：${Gn(h.value.result_state)}`,
			removeLabel: "清除结果状态筛选"
		}] : []), Y = [
			["failed", "失败"],
			["partial_success", "部分成功"],
			["not_executed", "未执行"],
			["cancelled", "已取消"],
			["unsuccessful", "全部未成功"]
		], he = [
			[
				"pause",
				"暂停批次",
				"pause"
			],
			[
				"resume",
				"继续批次",
				"resume"
			],
			[
				"cancel_not_started",
				"取消排队账号",
				"cancel"
			],
			[
				"request_stop",
				"停止正在执行",
				"stop"
			]
		], _e = null;
		function ve(e) {
			_e = e.currentTarget;
		}
		async function ye(e, t) {
			ve(t), await f.retry(e);
		}
		async function be(e, t) {
			ve(t), await f.control(e);
		}
		function xe(t) {
			t.preventDefault();
			let n = _e;
			_e = null, e(() => {
				if (n?.isConnected && !n.hasAttribute("disabled") && !n.closest("[hidden],[inert]")) {
					let e = n;
					for (; e;) {
						if (getComputedStyle(e).display === "none" || getComputedStyle(e).visibility === "hidden") return;
						e = e.parentElement;
					}
					n.focus({ preventScroll: !0 });
				}
			});
		}
		function Se() {
			return f.openReport();
		}
		async function Ce() {
			f.closeReport(), await e(), u("reportClose");
		}
		function we(e) {
			let t = oe.value;
			if (!t || e.target !== t) return;
			let n = t.getBoundingClientRect();
			(e.clientX < n.left || e.clientX > n.right || e.clientY < n.top || e.clientY > n.bottom) && Ce();
		}
		function Te(e) {
			ce.value = e, f.setVisible(e), e || (q.value?.close(), _e = null);
		}
		return a(() => l.visible, (e) => {
			e !== void 0 && Te(e);
		}, { flush: "sync" }), a(() => [
			h.value.batch_id,
			h.value.round_id,
			h.value.result_state,
			h.value.view
		], () => {
			q.value?.close(), _e = null;
		}), n({
			batchName: ae,
			error: V,
			refresh: f.refresh,
			showReport: Se,
			setVisible: Te,
			needsRefresh: f.needsPolling
		}), (e, n) => (r(), R("div", {
			class: "bulk-detail-owner",
			"aria-busy": D(N)
		}, [
			D(V) ? (r(), R("p", Qa, [z(k(D(V)) + " ", 1), S("button", {
				type: "button",
				class: "bulk-link",
				onClick: n[0] ||= (e) => D(f).refresh(!0)
			}, "重试读取批次")])) : p("", !0),
			D(v) ? (r(), R("section", $a, [
				S("div", eo, [S("div", to, [
					S("span", { class: _(["ui-badge bulk-badge", `ui-badge--${D(Wn)(D(re) ? "paused" : D(Z)(D(v).control).state || D(v).control_state || D(v).state)}`]) }, k(D(Gn)(D(re) ? "paused" : D(Z)(D(v).control).state || D(v).control_state || D(v).state)), 3),
					S("span", null, k(D(An)(D(Kn)(D(v)))), 1),
					S("span", null, "创建于 " + k(t.deps.callbacks.formatDateTime(D(v).created_at)), 1),
					S("details", no, [n[17] ||= S("summary", null, "范围与设置", -1), S("dl", null, [
						n[14] ||= S("dt", null, "名单生成", -1),
						S("dd", null, k(t.deps.callbacks.formatDateTime(D(Z)(D(v).selection_summary).selection_at || D(v).selection_at)), 1),
						n[15] ||= S("dt", null, "配置版本", -1),
						S("dd", null, k(D(Z)(D(v).effective_settings).config_revision || D(v).config_revision || "—"), 1),
						n[16] ||= S("dt", null, "结果更新", -1),
						S("dd", null, k(t.deps.callbacks.formatDateTime(D(v).projected_at)), 1)
					])]),
					D(Z)(D(v).projection).state && D(Z)(D(v).projection).state !== "current" ? (r(), R("span", ro, "汇总同步中")) : p("", !0)
				]), S("div", io, [
					S("label", ao, [n[19] ||= S("span", { class: "bulk-sr-only" }, "结果视图", -1), S("select", {
						value: D(h).round_id || "current",
						"aria-label": "结果视图",
						onChange: n[1] ||= (e) => D(f).setRound(e.target.value)
					}, [
						n[18] ||= S("option", { value: "current" }, "当前结果", -1),
						(r(!0), R(g, null, s(D(T), (e) => (r(), R("option", {
							key: String(e.id),
							value: String(e.id)
						}, k(Number(e.round_no) === 1 ? "首轮" : "重跑 " + (Number(e.round_no) - 1)) + " · " + k(D(Gn)(e.state)) + " · " + k(e.target_count == null ? "准备中" : D($)(e.target_count) + " 个"), 9, so))), 128)),
						D(h).round_id && !de.value ? (r(), R("option", {
							key: 0,
							value: D(h).round_id
						}, "所选轮次 #" + k(D(h).round_id), 9, co)) : p("", !0)
					], 40, oo)]),
					S("button", {
						type: "button",
						class: "jobs-tb-btn",
						"data-bulk-action": "more-rounds",
						disabled: !D(A) || D(I),
						onClick: n[2] ||= (...e) => D(f).moreRounds && D(f).moreRounds(...e)
					}, "更多轮次", 8, lo),
					D(ie) ? (r(), R("button", {
						key: 0,
						type: "button",
						class: "jobs-tb-btn",
						"data-bulk-action": "view-report",
						onClick: Se
					}, "查看报告")) : p("", !0),
					S("button", {
						type: "button",
						class: "jobs-tb-btn",
						"data-bulk-action": "copy-targets",
						onClick: n[3] ||= (e) => D(f).copyBatch(!0)
					}, "同一名单再次执行"),
					S("button", {
						type: "button",
						class: "jobs-tb-btn",
						"data-bulk-action": "copy-query",
						disabled: !fe.value,
						onClick: n[4] ||= (e) => D(f).copyBatch(!1)
					}, "复制条件新建", 8, uo)
				])]),
				S("div", fo, [S("div", po, [S("p", mo, [
					S("strong", null, "已结束 " + k(D($)(le.value)) + " / " + k(D($)(D(v).target_count)) + " 个", 1),
					!D(ne) && !D(re) ? (r(), R("span", ho, k(D($)(ue.value)) + " 个进行中", 1)) : p("", !0),
					de.value?.completion_reason === "cancelled_before_freeze" ? (r(), R("span", go, "本轮在名单生成前取消，当前结果未改变。")) : D(h).round_id ? (r(), R("span", _o, "仅展示该轮名单及执行结果。")) : (r(), R("span", vo, "每个账号保留最近一轮结果"))
				]), D(re) && !D(ne) ? (r(), R("p", yo, "未开始的账号等待继续，已开始的账号继续收尾。")) : p("", !0)]), D(ne) ? p("", !0) : (r(), R("div", bo, [(r(), R(g, null, s(he, ([e, t, n]) => (r(), R(g, { key: e }, [!(e === "pause" && D(re)) && (e !== "resume" || D(re)) ? (r(), R("button", {
					key: 0,
					type: "button",
					class: _(["jobs-tb-btn", { "jobs-tb-btn--danger": ["cancel", "stop"].includes(n) }]),
					"data-bulk-action": n,
					disabled: D(f).controlDisabled(e),
					onClick: (t) => be(e, t)
				}, k(t), 11, xo)) : p("", !0)], 64))), 64))]))]),
				S("div", So, [
					S("div", Co, [n[20] ||= S("span", null, "账号总数", -1), S("strong", null, k(D($)(D(v).target_count)), 1)]),
					S("div", wo, [n[21] ||= S("span", null, "进行中", -1), S("strong", null, k(ue.value), 1)]),
					S("div", To, [n[22] ||= S("span", null, "成功", -1), S("strong", null, k(D(te).success || 0), 1)]),
					S("div", Eo, [n[23] ||= S("span", null, "未成功", -1), S("strong", null, k(D(f).retryCount("unsuccessful")), 1)])
				]),
				d(ji, { metrics: D(v).business_summary || D(v).metrics }, null, 8, ["metrics"])
			])) : p("", !0),
			S("section", Do, [
				S("div", Oo, [S("h3", null, [
					n[24] ||= z("账号明细 ", -1),
					S("span", null, k(D(j).size ? "已选 " + D(j).size + " 个（可跨页）" : ""), 1),
					S("button", {
						type: "button",
						class: "bulk-link",
						disabled: !D(j).size,
						onClick: n[5] ||= (...e) => D(f).clearSelection && D(f).clearSelection(...e)
					}, "清空选择", 8, ko)
				]), S("div", Ao, [
					o(S("select", {
						"onUpdate:modelValue": n[6] ||= (e) => se.value = e,
						"aria-label": "重跑范围"
					}, [(r(), R(g, null, s(Y, ([e, t]) => S("option", {
						key: e,
						value: e
					}, k(t), 9, jo)), 64))], 512), [[m, se.value]]),
					S("button", {
						type: "button",
						class: "jobs-tb-btn jobs-tb-btn--primary",
						"data-bulk-action": "retry",
						disabled: D(B) || !!D(W) || !D(f).retryCount(se.value),
						onClick: n[7] ||= (e) => ye(se.value, e)
					}, "重跑" + k(Y.find((e) => e[0] === se.value)?.[1]) + " (" + k(D(f).retryCount(se.value)) + ")", 9, Mo),
					S("button", {
						type: "button",
						class: "jobs-tb-btn",
						"data-bulk-action": "retry-selected",
						disabled: D(B) || !!D(W) || !D(j).size,
						onClick: n[8] ||= (e) => ye("selected", e)
					}, "重跑勾选" + k(D(j).size ? " (" + D(j).size + ")" : ""), 9, No)
				])]),
				D(M) ? (r(), R("p", Po, "新轮次 #" + k(D(M)) + " 正在准备名单。", 1)) : p("", !0),
				S("div", Fo, [S("span", Io, "共 " + k(D($)(D(v)?.target_count)) + " 个账号 · 当前页 " + k(D(b)?.items.length || 0) + " 个", 1), d(H, {
					items: me.value,
					onRemove: n[9] ||= (e) => D(f).setFilter("")
				}, null, 8, ["items"])]),
				d(Xa, {
					ref_key: "targetTable",
					ref: q,
					scope: [
						D(h).batch_id,
						D(h).round_id,
						D(h).result_state,
						D(h).cursor
					].join(":"),
					items: D(b)?.items || [],
					selected: D(j),
					loading: D(P) || D(N) && !D(v),
					error: D(U),
					"result-state": D(h).result_state || "",
					"result-counts": D(te),
					"result-total": D(v)?.target_count,
					"result-states": pe,
					"open-task": t.deps.callbacks.openTask,
					onFilter: D(f).setFilter,
					onToggle: D(f).toggleTarget,
					onSelectPage: D(f).selectPage,
					onRetry: D(f).loadTargets
				}, null, 8, [
					"scope",
					"items",
					"selected",
					"loading",
					"error",
					"result-state",
					"result-counts",
					"result-total",
					"open-task",
					"onFilter",
					"onToggle",
					"onSelectPage",
					"onRetry"
				]),
				d(Xe, {
					"has-previous": D(G),
					"next-cursor": D(K),
					"item-count": D(b)?.items.length || 0,
					"has-cursor": !!D(h).cursor,
					busy: D(P),
					label: "账号明细分页",
					onNext: D(f).next,
					onPrevious: D(f).previous,
					onFirst: D(f).first
				}, null, 8, [
					"has-previous",
					"next-cursor",
					"item-count",
					"has-cursor",
					"busy",
					"onNext",
					"onPrevious",
					"onFirst"
				])
			]),
			(r(), x(y, { to: "body" }, [S("dialog", {
				ref_key: "reportDialog",
				ref: oe,
				class: "bulk-page bulk-report-dialog",
				"data-bulk-report-dialog": "",
				"aria-labelledby": "bulkReportDialogTitle",
				"aria-describedby": "bulkReportDialogDescription",
				onCancel: E(Ce, ["prevent"]),
				onClick: we
			}, [S("header", Lo, [S("div", null, [S("h2", Ro, k(D(An)(D(Kn)(D(v)))) + "报告", 1), S("p", zo, k(ae.value) + " · 批次 #" + k(D(h).batch_id) + " · " + k(D(h).round_id ? "所选轮次" : "当前结果"), 1)]), S("div", Bo, [S("button", {
				type: "button",
				class: "jobs-tb-btn",
				"data-bulk-report-close": "",
				"aria-label": "关闭批次报告",
				onClick: Ce
			}, [...n[25] ||= [z("关闭 ", -1), S("span", { "aria-hidden": "true" }, "×", -1)]]), S("button", {
				type: "button",
				class: "jobs-tb-btn",
				disabled: D(F),
				"data-bulk-action": "report-refresh",
				onClick: n[10] ||= (e) => D(f).refreshReport(!0)
			}, "刷新报告", 8, Vo)])]), D(w) ? (r(), R("section", {
				key: 0,
				"data-bulk-plan-report": "",
				class: "bulk-report-dialog-body",
				role: "region",
				"aria-label": "批次报告",
				"aria-busy": D(F)
			}, [d(_a, {
				"operation-key": D(Kn)(D(v)),
				report: D(C),
				error: D(ee) ? "读取报告失败：" + D(ee) : "",
				"format-date-time": t.deps.callbacks.formatDateTime,
				"on-retry": () => D(f).refreshReport(!0),
				loading: D(F)
			}, null, 8, [
				"operation-key",
				"report",
				"error",
				"format-date-time",
				"on-retry",
				"loading"
			])], 8, Ho)) : p("", !0)], 544)])),
			d(D(Ve), {
				open: !!D(W),
				"onUpdate:open": n[13] ||= (e) => {
					e || D(f).cancelConfirmation();
				}
			}, {
				default: i(() => [d(D(Be), null, {
					default: i(() => [d(D(ze), { class: "bulk-vue-overlay" }), d(D(Ie), {
						class: "bulk-vue-dialog",
						onEscapeKeyDown: n[12] ||= (e) => {
							e.preventDefault(), D(f).cancelConfirmation();
						},
						onCloseAutoFocus: xe
					}, {
						default: i(() => [
							d(D(He), null, {
								default: i(() => [z(k(D(W)?.title), 1)]),
								_: 1
							}),
							d(D(Re), null, {
								default: i(() => [z(k(D(W)?.description), 1)]),
								_: 1
							}),
							S("p", null, "范围：" + k(D(W)?.scopeLabel) + " · 预计账号：" + k(D(W)?.count) + " 个", 1),
							S("div", Uo, [d(D(Le), {
								class: "jobs-tb-btn",
								"data-confirm-cancel": "",
								onClick: D(f).cancelConfirmation
							}, {
								default: i(() => [...n[26] ||= [z("返回", -1)]]),
								_: 1
							}, 8, ["onClick"]), S("button", {
								type: "button",
								class: "jobs-tb-btn jobs-tb-btn--danger",
								"data-confirm-submit": "",
								onClick: n[11] ||= (...e) => D(f).confirm && D(f).confirm(...e)
							}, k(D(W)?.label), 1)])
						]),
						_: 1
					})]),
					_: 1
				})]),
				_: 1
			}, 8, ["open"])
		], 8, Za));
	}
}), [["__scopeId", "data-v-7b4557b3"]]), Go = [
	"batch_id",
	"round_id",
	"result_state",
	"cursor",
	"q",
	"operation",
	"state",
	"created_from",
	"created_to"
], Ko = /* @__PURE__ */ new Set([
	"attention_required",
	"request_unknown",
	"manual_reconcile",
	"unknown",
	"unconfirmed"
]);
function qo(e = {}) {
	let t = [
		"list",
		"create",
		"detail"
	].includes(e.view || "") ? e.view : "list", n = {
		tab: "bulk",
		view: t
	};
	for (let t of Go) typeof e[t] == "string" && e[t] && (n[t] = e[t]);
	if (t === "detail") {
		if (!/^[1-9]\d*$/.test(n.batch_id || "")) return {
			tab: "bulk",
			view: "list"
		};
		(n.q || e.reason_code) && (delete n.q, delete n.cursor), n.result_state && Ko.has(n.result_state) && (n.result_state = "failed");
	}
	return n;
}
// src/features/bulk/BulkPageShell.vue?vue&type=script&setup=true&lang.ts
var Jo = ["data-bulk-view"], Yo = { class: "bulk-page-heading" }, Xo = { "data-bulk-title": "" }, Zo = {
	key: 0,
	class: "bulk-heading-id"
}, Qo = { class: "bulk-actions" }, $o = ["aria-current"], es = { "data-bulk-content": "" }, ts = /*#__PURE__*/ I(/* @__PURE__ */ t({
	__name: "BulkPageShell",
	props: {
		deps: {},
		initialNavigation: {}
	},
	setup(t, { expose: n }) {
		let i = t, s = C(qo(i.initialNavigation)), l = C(null), u = O(() => l.value ?? s.value), f = C(s.value.view === "list" ? { ...s.value } : {
			tab: "bulk",
			view: "list"
		}), m = L(!1), h = L(!1), g = L(!1), v = L(0), y = C(null), b = L(null), T = L(null), E = L(null), D = !1, A = 0, j = 0, M = !1, N, P = null, I = "", B = O(() => m.value && h.value), V = {
			...i.deps.callbacks,
			navigate: (e, t, n) => {
				J(e, t, n);
			},
			updateNavigation: (e) => {
				de(e);
			},
			notify: (e) => {
				v.value++, i.deps.callbacks.notify(e);
			},
			copyBatch: (e, t, n) => {
				fe(e, t, n);
			}
		}, H = {
			pending: () => (v.value, i.deps.intents.pending()),
			submit: async (e, t, n) => {
				try {
					return await i.deps.intents.submit(e, t, n);
				} finally {
					v.value++;
				}
			},
			recover: async (e) => {
				try {
					return await i.deps.intents.recover(e);
				} finally {
					v.value++;
				}
			}
		}, U = {
			api: i.deps.api,
			callbacks: V
		}, ee = {
			...i.deps,
			intents: H,
			callbacks: V
		}, W = {
			api: i.deps.api,
			intents: H,
			callbacks: V,
			now: i.deps.now
		}, te = O(() => {
			v.value;
			try {
				return i.deps.intents.pending();
			} catch {
				return [];
			}
		}), ne = O(() => B.value ? l.value && E.value?.needsRefresh ? 2e3 : s.value.view === "list" ? 7e3 : s.value.view === "create" ? T.value?.needsRefresh ? 2e3 : 0 : E.value?.needsRefresh ? 2e3 : 0 : 0), re = O(() => s.value.view === "detail" ? E.value?.batchName || "批次详情" : s.value.view === "create" ? "新建批次" : "批量任务");
		function ie() {
			h.value = !document.hidden && (i.deps.isVisible?.() ?? !0), B.value || (l.value = null), M !== B.value && (j++, M = B.value), b.value?.setVisible(B.value && s.value.view === "list"), T.value?.setVisible(B.value && s.value.view === "create"), E.value?.setVisible(B.value && (s.value.view === "detail" || !!l.value));
		}
		function G() {
			clearTimeout(N), N = void 0, !D && ne.value && (N = setTimeout(() => {
				N = void 0, ie(), B.value && K(!1);
			}, ne.value));
		}
		async function K(t = !0) {
			if (await e(), D || (ie(), !B.value)) return;
			let n = JSON.stringify([
				s.value,
				l.value,
				j
			]);
			if (P && I === n) return P;
			let r = (async () => {
				try {
					s.value.view === "list" ? await b.value?.refresh(!t) : s.value.view === "create" ? await T.value?.refresh(t) : await E.value?.refresh(t), l.value && await E.value?.refresh(t);
				} finally {
					v.value++;
				}
			})();
			P = r, I = n;
			try {
				await r;
			} finally {
				P === r && (P = null, I = ""), G();
			}
		}
		async function ae() {
			m.value = !0, await K(!1);
		}
		async function q() {
			await e(), B.value && s.value.view === "detail" && await E.value?.showReport();
		}
		function oe(e) {
			m.value = e, ie(), G();
		}
		function se() {
			return { ...s.value };
		}
		function ce(e) {
			s.value.view === "list" && (f.value = { ...s.value }), A++, s.value = qo(e), s.value.view === "list" && (f.value = { ...s.value }), l.value = null;
		}
		async function J(t, n = {}, r = !1) {
			if (r && t === "detail") {
				let r = ++A;
				if (l.value = qo({
					tab: "bulk",
					view: t,
					...n
				}), m.value = !0, await e(), ie(), await E.value?.refresh(!1), D || r !== A || !B.value || !l.value) return;
				if (E.value?.error) {
					let e = E.value.error;
					i.deps.callbacks.notify(/失败|错误/.test(e) ? e : `打开报告失败：${e}`), le();
					return;
				}
				await E.value?.showReport(), G();
			} else ce({
				tab: "bulk",
				view: t,
				...n
			}), m.value = !0, i.deps.onNavigation(se(), "push"), await K(!1);
		}
		function le() {
			l.value && (A++, l.value = null, ie(), G());
		}
		async function ue() {
			await J("list", f.value);
		}
		async function de(t) {
			le(), A++, s.value = qo({
				...s.value,
				...t
			}), i.deps.onNavigation(se(), Object.keys(t).every((e) => e === "cursor") ? "replace" : "push"), await e(), G();
		}
		async function fe(e, t, n = "plan_check", r = "") {
			let a = JSON.parse(JSON.stringify({
				query: e,
				source: t
			}));
			y.value = {
				name: String(r || ""),
				operation_key: n,
				query: i.deps.adapter.normalize({
					...a.query,
					limit: null
				}),
				source: a.source,
				parameters: {},
				max_concurrency: 10
			}, await J("create");
		}
		async function pe(e = !1, t = "plan_check", n) {
			if (!n) {
				V.notify("账号范围未就绪，请返回账号页重试");
				return;
			}
			let r = e ? n.ids.map((e) => X(typeof e == "number" && Number.isSafeInteger(e) ? String(e) : e)) : [];
			e && !r.length ? V.notify("请先选择账号") : await fe(n.query, e ? {
				kind: "ids",
				entity: "account",
				ids: r
			} : null, t, n.name);
		}
		async function me() {
			await fe(i.deps.adapter.normalize(), null);
		}
		async function Y(t, n) {
			await e(), T.value?.restoreSelectionRequest(t, n);
		}
		async function he(e) {
			if (g.value) return;
			g.value = !0;
			let t = A;
			try {
				let n = Sn(i.deps.intents, e);
				if (!n) return;
				let r = await i.deps.intents.recover(n);
				if (D || t !== A || !B.value) {
					let e = r.id || r.batch_id || r.round_id;
					V.notify(n.path === "/batches" ? `原批次 #${X(e)} 已创建` : `原请求回执已找回${e ? "，编号 #" + String(e) : ""}。`);
					return;
				}
				if (n.path === "/selections") y.value = null, await Y(n.body, r), await J("create"), V.notify("已找回原账号范围，新批次使用配置页已保存的设置。");
				else if (n.path === "/batches") {
					try {
						i.deps.storage.removeItem("turb_bulk_selection_v1");
					} catch {}
					await J("detail", { batch_id: X(r.id || r.batch_id) });
				} else {
					let e = n.path.match(/^\/batches\/([1-9]\d*)\//);
					e && await J("detail", { batch_id: e[1] }), V.notify("原请求回执已找回。");
				}
			} catch (e) {
				let t = e instanceof Error ? e.message : String(e);
				i.deps.callbacks.notify(/失败|错误/.test(t) ? t : `找回请求失败：${t}`);
			} finally {
				g.value = !1, v.value++;
			}
		}
		function ge() {
			let e = B.value;
			ie(), !e && B.value ? K(!1) : G();
		}
		return a(ne, G, { flush: "post" }), c(() => {
			ie(), document.addEventListener("visibilitychange", ge);
		}), w(() => {
			D = !0, clearTimeout(N), document.removeEventListener("visibilitychange", ge);
		}), n({
			activate: ae,
			setVisible: oe,
			refresh: K,
			showReport: q,
			navigationState: se,
			restoreNavigation: ce,
			navigate: J,
			fromAccounts: pe,
			recover: he,
			restoreSelectionRequest: Y
		}), (e, t) => (r(), R("div", {
			class: "bulk-page bulk-page-shell",
			"data-bulk-vue": "",
			"data-bulk-view": s.value.view
		}, [
			S("header", Yo, [S("h2", Xo, [z(k(re.value) + " ", 1), s.value.view === "detail" ? (r(), R("span", Zo, "#" + k(s.value.batch_id), 1)) : p("", !0)]), S("div", Qo, [
				s.value.view === "list" ? p("", !0) : (r(), R("button", {
					key: 0,
					type: "button",
					class: "jobs-tb-btn",
					"data-bulk-action": "back-list",
					onClick: t[0] ||= (e) => s.value.view === "detail" ? ue() : J("list")
				}, "批次列表")),
				S("button", {
					type: "button",
					class: "jobs-tb-btn",
					"data-bulk-action": "refresh",
					onClick: t[1] ||= (e) => K(!0)
				}, "刷新"),
				S("button", {
					type: "button",
					class: _(["jobs-tb-btn", s.value.view === "create" ? "is-current" : "jobs-tb-btn--primary"]),
					"aria-current": s.value.view === "create" ? "page" : void 0,
					"data-bulk-action": "new",
					onClick: me
				}, "新建批次", 10, $o)
			])]),
			s.value.view === "create" ? p("", !0) : (r(), x(ar, {
				key: 0,
				pending: te.value,
				disabled: g.value,
				recovering: g.value,
				onRecover: he
			}, null, 8, [
				"pending",
				"disabled",
				"recovering"
			])),
			S("div", es, [
				o(d(yn, {
					ref_key: "list",
					ref: b,
					navigation: s.value,
					deps: U
				}, null, 8, ["navigation"]), [[F, s.value.view === "list"]]),
				o(d(wi, {
					ref_key: "create",
					ref: T,
					navigation: s.value,
					deps: ee,
					seed: y.value,
					visible: B.value && s.value.view === "create"
				}, null, 8, [
					"navigation",
					"seed",
					"visible"
				]), [[F, s.value.view === "create"]]),
				o(d(Wo, {
					ref_key: "detail",
					ref: E,
					navigation: u.value,
					deps: W,
					visible: B.value && (s.value.view === "detail" || !!l.value),
					onReportClose: le
				}, null, 8, ["navigation", "visible"]), [[F, s.value.view === "detail"]])
			])
		], 8, Jo));
	}
}), [["__scopeId", "data-v-c4ed22c2"]]), ns = "turb_bulk_intent:", rs = /* @__PURE__ */ new Set([
	400,
	403,
	404,
	409,
	410,
	422,
	429
]);
function is(e) {
	return typeof e == "object" && !!e && !Array.isArray(e);
}
function as(e) {
	let t = { ...e };
	if (is(e.source)) {
		let { observed_summary_revision: n, observed_target_count: r, ...i } = e.source;
		t.source = i;
	}
	if (is(e.selection)) {
		let n = { ...e.selection }, r = n.kind === "targets" ? ["target_ids"] : ["states", "reason_codes"];
		for (let e of r) {
			let t = n[e];
			Array.isArray(t) && (n[e] = [...new Set(t)].sort());
		}
		t.selection = n;
	}
	return JSON.stringify(t, (e, t) => is(t) ? Object.fromEntries(Object.keys(t).sort().map((e) => [e, t[e]])) : t);
}
function os(e, t, n) {
	let r = /* @__PURE__ */ new Map();
	function i(e, t) {
		if (!t) return null;
		let n = JSON.parse(t);
		if (typeof n.key != "string" || typeof n.signature != "string") throw Error("未决请求记录无效，请先检查原回执");
		let r = JSON.parse(n.signature);
		if (typeof r.path != "string" || !is(r.body)) throw Error("未决请求内容无效，请先检查原回执");
		return {
			storageKey: e,
			key: n.key,
			signature: n.signature,
			path: r.path,
			body: r.body
		};
	}
	function* a(e) {
		for (let n = 0; n < t.length; n++) {
			let r = t.key(n);
			if (!r?.startsWith(ns) || e && r !== e && !r.startsWith(e + ":")) continue;
			let a = t.getItem(r), o;
			try {
				o = i(r, a);
			} catch {
				continue;
			}
			o && (yield o);
		}
	}
	async function o(a, o, s, c) {
		let l = JSON.stringify({
			path: o,
			body: s
		}), u = r.get(a);
		if (u) {
			if (u.signature !== l) throw new bn("上一请求未收到回执，请先找回原请求，再提交新内容。", 0, "request_receipt_pending");
			return u.promise;
		}
		let d = i(a, t.getItem(a));
		if (d && d.signature !== l) throw new bn("上一请求未收到回执，请先找回原请求，再提交新内容。", 0, "request_receipt_pending");
		let f = d?.key || c || n();
		t.setItem(a, JSON.stringify({
			key: f,
			signature: l
		}));
		let p = e.request(o, {
			method: "POST",
			headers: {
				"Content-Type": "application/json",
				"Idempotency-Key": f
			},
			body: JSON.stringify(s)
		}).then((e) => {
			try {
				t.removeItem(a);
			} catch {}
			return e;
		}, (e) => {
			if (rs.has(Number(e?.status))) try {
				t.removeItem(a);
			} catch {}
			throw e;
		}).finally(() => r.delete(a));
		return r.set(a, {
			signature: l,
			promise: p
		}), p;
	}
	function s(e) {
		return o(e.storageKey, e.path, e.body, e.key);
	}
	async function c(e, t, r) {
		let i = ns + e;
		if (!/^retry:\d+$/.test(e)) return o(i, t, r);
		let c = as(r);
		for (let e of a(i)) if (e.path === t && as(e.body) === c) return s(e);
		let l = n();
		return o(`${i}:${l}`, t, r, l);
	}
	return {
		submit: c,
		recover: s,
		pending: () => [...a()]
	};
}
// src/features/bulk/mountBulkReport.ts
function ss(e, t) {
	e.replaceChildren();
	function r(t) {
		P(n(_a, { ...t }), e);
	}
	return r(t), {
		setView: r,
		destroy() {
			P(null, e);
		}
	};
}
// src/bulk.ts
var cs = /* @__PURE__ */ new WeakMap();
function ls(e, t) {
	let n = cs.get(e);
	if (n) return n;
	let r = us(e, t);
	return cs.set(e, r), r;
}
function us(e, t) {
	let n = xn(), r = {
		get length() {
			return window.sessionStorage.length;
		},
		key: (e) => window.sessionStorage.key(e),
		getItem: (e) => window.sessionStorage.getItem(e),
		setItem: (e, t) => window.sessionStorage.setItem(e, t),
		removeItem: (e) => window.sessionStorage.removeItem(e)
	}, i = os(n, r, () => globalThis.crypto?.randomUUID?.() || `bulk-${Date.now()}-${Math.random().toString(36).slice(2)}`), a = A(ts, {
		initialNavigation: t.navigation,
		deps: {
			api: n,
			intents: i,
			storage: r,
			adapter: re(t.query),
			callbacks: t.callbacks,
			onNavigation: t.onNavigation,
			isVisible: t.isVisible,
			now: Date.now
		}
	}), o = a.mount(e);
	return Object.assign(o, {
		request: n.request,
		intent: i.submit,
		destroy() {
			a.unmount(), cs.delete(e);
		}
	});
}
function ds(r, i) {
	let a = C(i.view), o = C(), s = A(t({ setup: () => () => n(yn, {
		ref: o,
		navigation: a.value,
		deps: {
			api: xn(),
			callbacks: i.callbacks
		}
	}) }));
	return s.mount(r), {
		setView(e) {
			a.value = e;
		},
		setVisible(t) {
			o.value?.setVisible(t), t && e(() => o.value?.refresh());
		},
		refresh(e = !1) {
			return o.value?.refresh(e);
		},
		destroy() {
			s.unmount();
		}
	};
}
export { ls as mountBulk, ds as mountBulkList, ss as mountBulkReport };
