import { $ as e, A as t, C as n, E as r, F as i, K as a, L as o, M as s, R as c, S as l, T as u, U as d, _ as f, a as p, at as m, c as h, d as g, f as _, ft as v, g as y, h as b, ht as x, j as S, k as C, l as w, m as T, mt as E, n as D, nt as O, o as k, pt as A, q as j, r as M, s as N, st as P, t as F, tt as I, ut as L, v as R, x as z } from "./_plugin-vue_export-helper-BjR0h-zT.js";
import { n as B, t as V } from "./usePageScroll-LtKp46lw.js";
import { n as H, r as U, t as W } from "./ListFilterSummary-3Ygd-SvC.js";
import { t as ee } from "./FilterRadio-CFw_LniE.js";
import { t as te } from "./useAbortableRequest-D161P9N1.js";
import { c as ne, i as re, l as ie, o as ae, r as oe, s as se, t as ce, u as le } from "./queryAdapter-BozLQLX7.js";
import { n as ue, t as de } from "./errorLabels-ByRHv-Dk.js";
import { D as fe, O as pe, S as me, b as he, d as ge, f as _e, g as ve, h as ye, l as be, m as xe, p as Se, u as Ce, v as G, y as we } from "./ChoiceSurface-qEdZMeq6.js";
import { t as Te } from "./useNativeDialog-CEe8I01x.js";
import { t as Ee } from "./useVisibilityGate-DALiip42.js";
// node_modules/reka-ui/dist/Dialog/DialogRoot.js
var [De, Oe] = /*#__PURE__*/ pe("DialogRoot"), ke = /* @__PURE__ */ n({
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
		let n = e, r = me(n, "open", t, {
			defaultValue: n.defaultOpen,
			passive: n.open === void 0
		}), i = O(), a = O(), { modal: o, unmountOnHide: s } = P(n);
		return Oe({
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
		}), (e, t) => c(e.$slots, "default", {
			open: L(r),
			close: () => r.value = !1
		});
	}
}), Ae = /* @__PURE__ */ n({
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
		G();
		let n = De();
		return (r, o) => (i(), y(L(_e), C(t, {
			type: e.as === "button" ? "button" : void 0,
			onClick: o[0] ||= (e) => L(n).onOpenChange(!1)
		}), {
			default: a(() => [c(r.$slots, "default")]),
			_: 3
		}, 16, ["type"]));
	}
}), je = ["Enter", " "], Me = [
	"ArrowDown",
	"PageUp",
	"Home"
], Ne = [
	"ArrowUp",
	"PageDown",
	"End"
];
[...Me, ...Ne], [...je], [...je];
function Pe(e) {
	return e ? "open" : "closed";
}
// node_modules/reka-ui/dist/Dialog/DialogContentImpl.js
var Fe = /* @__PURE__ */ n({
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
		let n = e, r = t, o = De(), { forwardRef: u, currentElement: d } = G();
		return o.titleId ||= xe(void 0, "reka-dialog-title"), o.descriptionId ||= xe(void 0, "reka-dialog-description"), s(() => {
			o.contentElement = d, fe() !== document.body && (o.triggerElement.value = fe());
		}), (t, s) => (i(), y(L(Ce), {
			"as-child": "",
			loop: "",
			trapped: n.trapFocus,
			present: n.present,
			onMountAutoFocus: s[5] ||= (e) => r("openAutoFocus", e),
			onUnmountAutoFocus: s[6] ||= (e) => r("closeAutoFocus", e)
		}, {
			default: a(() => [l(L(ge), C({
				id: L(o).contentId,
				ref: L(u),
				as: e.as,
				"as-child": e.asChild,
				present: n.present,
				"disable-outside-pointer-events": e.disableOutsidePointerEvents,
				role: "dialog",
				"aria-describedby": L(o).descriptionId,
				"aria-labelledby": L(o).titleId,
				"data-state": L(Pe)(L(o).open.value)
			}, t.$attrs, {
				onDismiss: s[0] ||= (e) => L(o).onOpenChange(!1),
				onEscapeKeyDown: s[1] ||= (e) => r("escapeKeyDown", e),
				onFocusOutside: s[2] ||= (e) => r("focusOutside", e),
				onInteractOutside: s[3] ||= (e) => r("interactOutside", e),
				onPointerDownOutside: s[4] ||= (e) => r("pointerDownOutside", e)
			}), {
				default: a(() => [c(t.$slots, "default")]),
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
}), Ie = /* @__PURE__ */ n({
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
		let n = e, r = t, o = De(), s = we(r), { forwardRef: l, currentElement: u } = G(), f = T(() => n.present ? u.value : void 0);
		ye(f);
		let p = T(() => {
			let { present: e, ...t } = n;
			return t;
		});
		return d(() => n.present, (e, t) => {
			!e && t && o.triggerElement.value?.focus();
		}), (t, r) => (i(), y(Fe, C({
			...p.value,
			...L(s)
		}, {
			ref: L(l),
			present: e.present,
			"trap-focus": L(o).open.value,
			"disable-outside-pointer-events": n.disableOutsidePointerEvents,
			onCloseAutoFocus: r[0] ||= (e) => {
				e.defaultPrevented || (e.preventDefault(), L(o).triggerElement.value?.focus());
			},
			onPointerDownOutside: r[1] ||= (e) => {
				let t = e.detail.originalEvent, n = t.button === 0 && t.ctrlKey === !0;
				(t.button === 2 || n) && e.preventDefault();
			},
			onFocusOutside: r[2] ||= (e) => {
				e.preventDefault();
			}
		}), {
			default: a(() => [c(t.$slots, "default")]),
			_: 3
		}, 16, [
			"present",
			"trap-focus",
			"disable-outside-pointer-events"
		]));
	}
}), Le = /* @__PURE__ */ n({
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
		let n = e, r = we(t);
		G();
		let o = De(), s = O(!1), l = O(!1), u = T(() => {
			let { present: e, ...t } = n;
			return t;
		});
		return d(() => n.present, (e, t) => {
			!e && t && (s.value || o.triggerElement.value?.focus(), s.value = !1, l.value = !1);
		}), (t, n) => (i(), y(Fe, C({
			...u.value,
			...L(r)
		}, {
			present: e.present,
			"trap-focus": !1,
			"disable-outside-pointer-events": !1,
			onCloseAutoFocus: n[0] ||= (e) => {
				e.defaultPrevented || (s.value || L(o).triggerElement.value?.focus(), e.preventDefault()), s.value = !1, l.value = !1;
			},
			onInteractOutside: n[1] ||= (e) => {
				e.defaultPrevented || (s.value = !0, e.detail.originalEvent.type === "pointerdown" && (l.value = !0));
				let t = e.target;
				L(o).triggerElement.value?.contains(t) && e.preventDefault(), e.detail.originalEvent.type === "focusin" && l.value && e.preventDefault();
			}
		}), {
			default: a(() => [c(t.$slots, "default")]),
			_: 3
		}, 16, ["present"]));
	}
}), Re = /* @__PURE__ */ n({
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
		let n = e, r = t, o = De(), s = we(r), { forwardRef: l } = G(), u = T(() => n.forceMount || !o.unmountOnHide.value);
		return (t, r) => (i(), y(L(Se), {
			present: L(o).open.value,
			"force-mount": u.value
		}, {
			default: a(({ present: r }) => [L(o).modal.value ? j((i(), y(Ie, C({
				key: 0,
				ref: L(l),
				present: !u.value || r
			}, {
				...n,
				...L(s),
				...t.$attrs
			}), {
				default: a(() => [c(t.$slots, "default")]),
				_: 3
			}, 16, ["present"])), [[N, e.forceMount || L(o).unmountOnHide.value || r]]) : j((i(), y(Le, C({
				key: 1,
				ref: L(l),
				present: !u.value || r
			}, {
				...n,
				...L(s),
				...t.$attrs
			}), {
				default: a(() => [c(t.$slots, "default")]),
				_: 3
			}, 16, ["present"])), [[N, e.forceMount || L(o).unmountOnHide.value || r]])]),
			_: 3
		}, 8, ["present", "force-mount"]));
	}
}), ze = /* @__PURE__ */ n({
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
		G();
		let n = De();
		return (e, r) => (i(), y(L(_e), C(t, { id: L(n).descriptionId }), {
			default: a(() => [c(e.$slots, "default")]),
			_: 3
		}, 16, ["id"]));
	}
}), Be = /* @__PURE__ */ n({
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
		let t = e, n = De(), r = he(t.present);
		return d(() => t.present, (e) => r.value = e), G(), (t, r) => (i(), y(L(_e), {
			as: e.as,
			"as-child": e.asChild,
			"data-state": L(n).open.value ? "open" : "closed",
			style: { "pointer-events": "auto" },
			onPointerdown: r[0] ||= w(() => {}, [
				"left",
				"self",
				"prevent"
			])
		}, {
			default: a(() => [c(t.$slots, "default")]),
			_: 3
		}, 8, [
			"as",
			"as-child",
			"data-state"
		]));
	}
}), Ve = /* @__PURE__ */ n({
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
		let t = e, n = De(), { forwardRef: r } = G(), o = T(() => t.forceMount || !n.unmountOnHide.value);
		return (t, s) => L(n)?.modal.value ? (i(), y(L(Se), {
			key: 0,
			present: L(n).open.value,
			"force-mount": o.value
		}, {
			default: a(({ present: i }) => [j(l(Be, C(t.$attrs, {
				ref: L(r),
				as: e.as,
				"as-child": e.asChild,
				present: !o.value || i
			}), {
				default: a(() => [c(t.$slots, "default")]),
				_: 3
			}, 16, [
				"as",
				"as-child",
				"present"
			]), [[N, e.forceMount || L(n).unmountOnHide.value || i]])]),
			_: 3
		}, 8, ["present", "force-mount"])) : f("v-if", !0);
	}
}), He = /* @__PURE__ */ n({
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
		return (e, n) => (i(), y(L(be), A(u(t)), {
			default: a(() => [c(e.$slots, "default")]),
			_: 3
		}, 16));
	}
}), Ue = /* @__PURE__ */ n({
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
		let t = e, n = De();
		return G(), (e, r) => (i(), y(L(_e), C(t, { id: L(n).titleId }), {
			default: a(() => [c(e.$slots, "default")]),
			_: 3
		}, 16, ["id"]));
	}
}), [We, Ge] = /*#__PURE__*/ pe("AlertDialogContent"), Ke = /* @__PURE__ */ n({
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
	setup(e, { emit: n }) {
		let r = e, o = we(n);
		G();
		let s = O();
		return Ge({ onCancelElementChange: (e) => {
			s.value = e;
		} }), (e, n) => (i(), y(L(Re), C({
			...r,
			...L(o)
		}, {
			role: "alertdialog",
			onPointerDownOutside: n[0] ||= w(() => {}, ["prevent"]),
			onInteractOutside: n[1] ||= w(() => {}, ["prevent"]),
			onOpenAutoFocus: n[2] ||= () => {
				t(() => {
					s.value?.focus({ preventScroll: !0 });
				});
			}
		}), {
			default: a(() => [c(e.$slots, "default")]),
			_: 3
		}, 16));
	}
}), qe = /* @__PURE__ */ n({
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
		let t = e, n = We(), { forwardRef: r, currentElement: o } = G();
		return s(() => {
			n.onCancelElementChange(o.value);
		}), (e, n) => (i(), y(L(Ae), C(t, { ref: L(r) }), {
			default: a(() => [c(e.$slots, "default")]),
			_: 3
		}, 16));
	}
}), Je = /* @__PURE__ */ n({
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
		return G(), (e, n) => (i(), y(L(ze), A(u(t)), {
			default: a(() => [c(e.$slots, "default")]),
			_: 3
		}, 16));
	}
}), Ye = /* @__PURE__ */ n({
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
		return G(), (e, n) => (i(), y(L(Ve), A(u(t)), {
			default: a(() => [c(e.$slots, "default")]),
			_: 3
		}, 16));
	}
}), Xe = /* @__PURE__ */ n({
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
		return (e, n) => (i(), y(L(be), A(u(t)), {
			default: a(() => [c(e.$slots, "default")]),
			_: 3
		}, 16));
	}
}), Ze = /* @__PURE__ */ n({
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
		let n = ve(e, t);
		return G(), (e, t) => (i(), y(L(ke), C(L(n), { modal: !0 }), {
			default: a((t) => [c(e.$slots, "default", A(u(t)))]),
			_: 3
		}, 16));
	}
}), Qe = /* @__PURE__ */ n({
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
		return G(), (e, n) => (i(), y(L(Ue), A(u(t)), {
			default: a(() => [c(e.$slots, "default")]),
			_: 3
		}, 16));
	}
}), $e = ["aria-label", "aria-busy"], et = { class: "cursor-pagination__layout" }, tt = {
	class: "cursor-pagination__count",
	"aria-live": "polite"
}, nt = { class: "cursor-pagination__actions" }, rt = ["disabled"], it = ["disabled"], at = ["disabled"], ot = /*#__PURE__*/ F(/* @__PURE__ */ n({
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
		let { pager: n, toStart: r } = V(), a = e, o = t;
		function s() {
			!a.busy && a.hasPrevious && (r(), o("previous"));
		}
		function c() {
			!a.busy && a.nextCursor && (r(), o("next"));
		}
		function l() {
			!a.busy && a.hasCursor && (r(), o("first"));
		}
		return (t, r) => (i(), R("nav", {
			ref_key: "pager",
			ref: n,
			class: "cursor-pagination",
			"aria-label": e.label,
			"aria-busy": e.busy
		}, [b("div", et, [b("span", tt, "本页 " + x(e.itemCount) + " 个", 1), b("div", nt, [
			e.hasCursor ? (i(), R("button", {
				key: 0,
				type: "button",
				class: "cursor-pagination__first",
				"data-cursor-first": "",
				disabled: e.busy,
				onClick: l
			}, " 返回首页 ", 8, rt)) : f("", !0),
			b("button", {
				type: "button",
				"data-cursor-previous": "",
				disabled: e.busy || !e.hasPrevious,
				onClick: s
			}, " 上一页 ", 8, it),
			b("button", {
				type: "button",
				"data-cursor-next": "",
				disabled: e.busy || !e.nextCursor,
				onClick: c
			}, "下一页", 8, at)
		])])], 8, $e));
	}
}), [["__scopeId", "data-v-a639c87b"]]), st = {
	plan_check: "查询套餐",
	token_refresh: "刷新 AT",
	password_setup: "补密码",
	twofa_setup: "补 2FA",
	codex_retry: "补 Codex",
	account_completion: "组合补全"
}, ct = (e) => e === "active" || e === "settling" ? "active" : [
	"paused",
	"cancel_requested",
	"stop_requested"
].includes(e) ? "warning" : "neutral", lt = {
	active: "执行中",
	paused: "已暂停",
	cancel_requested: "取消中",
	stop_requested: "停止中",
	ended: "已结束"
}, ut = {
	...lt,
	settling: "汇总中",
	completed: "已完成",
	preparing: "准备中"
}, dt = [
	"success",
	"partial_success",
	"failed",
	"not_executed",
	"cancelled"
], ft = [
	"attention_required",
	"request_unknown",
	"manual_reconcile",
	"unknown",
	"unconfirmed"
];
function pt(e) {
	return e && typeof e == "object" && !Array.isArray(e) ? e : {};
}
function K(e) {
	return typeof e == "number" && Number.isFinite(e) && e >= 0 ? e : null;
}
function mt(e, t = "—") {
	return e == null || e === "" ? t : String(e);
}
function ht(e, t) {
	return e.map((e) => {
		let n = pt(e.summary ?? e.counts), r = {};
		for (let [e, t] of Object.entries(n)) K(t) !== null && (r[e] = t);
		let i = K(e.target_count), a = i === 0 || Object.keys(r).length > 0;
		for (let e of ft) e in r && (r.failed = (r.failed || 0) + r[e], delete r[e]);
		let o = pt(e.control), s = pt(e.operation), c = o.paused ?? e.is_paused ? "paused" : mt(o.state ?? e.control_state ?? e.state, "preparing"), l = mt(s.key ?? e.operation_key ?? e.action_key), u = e.id, d = a ? dt.reduce((e, t) => e + (r[t] || 0), 0) : null, f = i === null || d === null ? null : i === 0 ? 0 : Math.min(100, Math.round(100 * d / i));
		return {
			id: u,
			name: mt(e.name ?? e.title, `批次 #${u}`),
			operation: st[l] || l,
			state: c,
			status: ut[c] || c,
			counts: r,
			known: a,
			done: d,
			total: i,
			percent: f,
			createdAt: t(e.created_at)
		};
	});
}
function gt(e) {
	let t = K(e.success_targets), n = K(e.partial_success_targets), r = K(e.failed_targets), i = K(e.attention_targets);
	i !== null && r !== null && (r += i);
	let a = t !== null && n !== null && r !== null ? t + n + r : null;
	return {
		success: t,
		partial: n,
		failed: r,
		total: a
	};
}
function _t(e, t) {
	return (100 * e / t).toFixed(1);
}
function vt(e, t) {
	let n = K(e.total_batches), r = K(e.paused_batches), i = K(e.ended_batches), a = gt(e);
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
			value: K(e.active_batches),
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
			detail: i !== null && n ? `占 ${_t(i, n)}%` : ""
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
			detail: a.failed !== null && a.total ? `占 ${_t(a.failed, a.total)}%` : ""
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
function yt(e) {
	let { success: t, partial: n, failed: r, total: i } = gt(e);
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
function bt(e) {
	return [
		["q", e.q ? `批次：${e.q}` : ""],
		["operation", e.operation ? `操作：${st[e.operation] || e.operation}` : ""],
		["state", e.state ? `状态：${lt[e.state] || e.state}` : ""],
		["date", e.created_from || e.created_to ? `创建日期：${e.created_from || "不限"} 至 ${e.created_to || "不限"}` : ""]
	].filter(([, e]) => e).map(([e, t]) => ({
		key: e,
		label: t,
		removeLabel: `移除${t}`
	}));
}
// src/features/bulk/BulkListFilters.vue?vue&type=script&setup=true&lang.ts
var xt = { class: "bl-col-name" }, St = { class: "list-filter-actions" }, Ct = ["disabled"], wt = { class: "list-filter-options" }, Tt = { class: "list-filter-actions" }, Et = ["disabled"], Dt = { class: "list-filter-options" }, Ot = { class: "list-filter-actions" }, kt = ["disabled"], At = { class: "bl-filter-fields" }, jt = ["value"], Mt = ["value"], Nt = { class: "list-filter-actions" }, Pt = ["disabled"], Ft = /*#__PURE__*/ F(/* @__PURE__ */ n({
	__name: "BulkListFilters",
	props: {
		navigation: {},
		view: {}
	},
	emits: ["apply", "remove"],
	setup(e, { expose: t, emit: n }) {
		let r = e, s = n, c = O(null), u = O("");
		d(() => r.navigation.q, (e) => {
			u.value = e || "";
		}, { immediate: !0 }), d(() => r.view, () => {
			c.value = null;
		});
		function f(e) {
			c.value = null, e === "q" && (u.value = "", !r.navigation.q) || s("remove", e);
		}
		function p(e, t) {
			s("apply", { [e]: t });
		}
		function m() {
			s("apply", { q: u.value.trim() }), c.value = null;
		}
		return t({ close: () => {
			c.value = null;
		} }), (t, n) => (i(), R(g, null, [
			b("th", xt, [l(U, {
				label: "批次名称或编号",
				"trigger-label": "批次",
				active: !!e.navigation.q,
				summary: e.navigation.q,
				open: c.value === "q",
				"onUpdate:open": n[2] ||= (e) => c.value = e ? "q" : null
			}, {
				default: a(() => [b("form", {
					class: "bl-filter-fields",
					onSubmit: w(m, ["prevent"])
				}, [b("label", null, [n[24] ||= z("名称或批次号", -1), j(b("input", {
					"onUpdate:modelValue": n[0] ||= (e) => u.value = e,
					type: "search",
					placeholder: "搜索批次名称或编号",
					autocomplete: "off"
				}, null, 512), [[k, u.value]])]), b("div", St, [b("button", {
					type: "button",
					disabled: !e.navigation.q && !u.value,
					onClick: n[1] ||= (e) => f("q")
				}, " 清除此列", 8, Ct), n[25] ||= b("button", {
					class: "list-filter-primary",
					type: "submit"
				}, "完成", -1)])], 32)]),
				_: 1
			}, 8, [
				"active",
				"summary",
				"open"
			])]),
			b("th", null, [l(U, {
				label: "操作类型",
				active: !!e.navigation.operation,
				summary: L(st)[e.navigation.operation || ""] || e.navigation.operation,
				open: c.value === "operation",
				"onUpdate:open": n[9] ||= (e) => c.value = e ? "operation" : null
			}, {
				default: a(() => [b("fieldset", wt, [
					n[26] ||= b("legend", { class: "ui-sr-only" }, "操作类型", -1),
					l(ee, {
						name: "bulk-list-operation",
						value: "",
						label: "全部操作",
						checked: !e.navigation.operation,
						onChange: n[3] ||= (e) => p("operation", e),
						onDone: n[4] ||= (e) => c.value = null
					}, null, 8, ["checked"]),
					(i(!0), R(g, null, o(L(st), (t, r) => (i(), y(ee, {
						key: r,
						name: "bulk-list-operation",
						value: r,
						label: t,
						checked: e.navigation.operation === r,
						onChange: n[5] ||= (e) => p("operation", e),
						onDone: n[6] ||= (e) => c.value = null
					}, null, 8, [
						"value",
						"label",
						"checked"
					]))), 128))
				]), b("div", Tt, [b("button", {
					type: "button",
					disabled: !e.navigation.operation,
					onClick: n[7] ||= (e) => f("operation")
				}, " 清除此列 ", 8, Et), b("button", {
					type: "button",
					class: "list-filter-primary",
					onClick: n[8] ||= (e) => c.value = null
				}, "完成")])]),
				_: 1
			}, 8, [
				"active",
				"summary",
				"open"
			])]),
			b("th", null, [l(U, {
				label: "状态",
				active: !!e.navigation.state,
				summary: L(lt)[e.navigation.state || ""] || e.navigation.state,
				open: c.value === "state",
				"onUpdate:open": n[16] ||= (e) => c.value = e ? "state" : null
			}, {
				default: a(() => [b("fieldset", Dt, [
					n[27] ||= b("legend", { class: "ui-sr-only" }, "运行状态", -1),
					l(ee, {
						name: "bulk-list-state",
						value: "",
						label: "全部状态",
						checked: !e.navigation.state,
						onChange: n[10] ||= (e) => p("state", e),
						onDone: n[11] ||= (e) => c.value = null
					}, null, 8, ["checked"]),
					(i(!0), R(g, null, o(L(lt), (t, r) => (i(), y(ee, {
						key: r,
						name: "bulk-list-state",
						value: r,
						label: t,
						checked: e.navigation.state === r,
						onChange: n[12] ||= (e) => p("state", e),
						onDone: n[13] ||= (e) => c.value = null
					}, null, 8, [
						"value",
						"label",
						"checked"
					]))), 128))
				]), b("div", Ot, [b("button", {
					type: "button",
					disabled: !e.navigation.state,
					onClick: n[14] ||= (e) => f("state")
				}, "清除此列", 8, kt), b("button", {
					type: "button",
					class: "list-filter-primary",
					onClick: n[15] ||= (e) => c.value = null
				}, "完成")])]),
				_: 1
			}, 8, [
				"active",
				"summary",
				"open"
			])]),
			n[30] ||= b("th", null, "完成进度", -1),
			n[31] ||= b("th", null, "当前结果", -1),
			b("th", null, [l(U, {
				label: "创建时间",
				active: !!(e.navigation.created_from || e.navigation.created_to),
				summary: `${e.navigation.created_from || "不限"} 至 ${e.navigation.created_to || "不限"}`,
				open: c.value === "date",
				"onUpdate:open": n[23] ||= (e) => c.value = e ? "date" : null
			}, {
				default: a(() => [b("div", At, [
					b("label", null, [n[28] ||= z("开始日期", -1), b("input", {
						type: "date",
						value: e.navigation.created_from,
						onChange: n[17] ||= (e) => p("created_from", e.target.value),
						onKeydown: n[18] ||= h(w((e) => c.value = null, ["prevent"]), ["enter"])
					}, null, 40, jt)]),
					b("label", null, [n[29] ||= z("截止日期", -1), b("input", {
						type: "date",
						value: e.navigation.created_to,
						onChange: n[19] ||= (e) => p("created_to", e.target.value),
						onKeydown: n[20] ||= h(w((e) => c.value = null, ["prevent"]), ["enter"])
					}, null, 40, Mt)]),
					b("div", Nt, [b("button", {
						type: "button",
						disabled: !(e.navigation.created_from || e.navigation.created_to),
						onClick: n[21] ||= (e) => f("date")
					}, " 清除此列", 8, Pt), b("button", {
						type: "button",
						class: "list-filter-primary",
						onClick: n[22] ||= (e) => c.value = null
					}, "完成")])
				])]),
				_: 1
			}, 8, [
				"active",
				"summary",
				"open"
			])]),
			n[32] ||= b("th", null, "操作", -1)
		], 64));
	}
}), [["__scopeId", "data-v-11aac903"]]), It = { class: "ui-table ui-table--sticky-end bl-table" }, Lt = ["data-bulk-row"], Rt = { class: "bl-col-name" }, zt = [
	"disabled",
	"title",
	"onClick"
], Bt = ["title"], Vt = { "data-bulk-progress": "" }, Ht = { class: "bl-progress-copy" }, Ut = [
	"value",
	"max",
	"aria-label"
], Wt = {
	key: 1,
	class: "bl-secondary"
}, Gt = { class: "bl-results" }, Kt = ["disabled", "onClick"], qt = ["disabled", "onClick"], Jt = { class: "bl-date" }, Yt = ["disabled", "onClick"], Xt = /*#__PURE__*/ F(/* @__PURE__ */ n({
	__name: "BulkListTable",
	props: {
		rows: {},
		stale: { type: Boolean },
		loading: { type: Boolean },
		error: {},
		filtered: { type: Boolean }
	},
	emits: ["open", "report"],
	setup(e, { emit: t }) {
		let n = t;
		return (t, r) => (i(), R("table", It, [b("thead", null, [b("tr", null, [c(t.$slots, "default", {}, void 0, !0)])]), b("tbody", null, [(i(!0), R(g, null, o(e.rows, (t) => (i(), R("tr", {
			key: t.id,
			"data-bulk-row": t.id
		}, [
			b("td", Rt, [b("button", {
				type: "button",
				class: "ui-link bl-name",
				"data-bulk-open": "",
				disabled: e.stale,
				title: t.name,
				onClick: (e) => n("open", t.id)
			}, x(t.name), 9, zt), b("span", {
				class: "bl-secondary",
				title: `批次 #${t.id}`
			}, "#" + x(t.id), 9, Bt)]),
			b("td", null, x(t.operation), 1),
			b("td", null, [b("span", { class: v(["ui-badge bl-status", `ui-badge--${L(ct)(t.state)}`]) }, x(t.status), 3)]),
			b("td", Vt, [t.total !== null && t.done !== null ? (i(), R(g, { key: 0 }, [b("span", Ht, [z(x(t.done) + " / " + x(t.total) + " ", 1), b("span", null, x(t.percent) + "%", 1)]), b("progress", {
				value: t.done,
				max: Math.max(1, t.total),
				"aria-label": `已结束 ${t.done} 个，共 ${t.total} 个`
			}, null, 8, Ut)], 64)) : (i(), R("span", Wt, x(t.total === null ? "名单准备中" : "结果待汇总"), 1))]),
			b("td", null, [b("div", Gt, [b("button", {
				type: "button",
				class: "bl-result is-success",
				"data-bulk-result": "success",
				disabled: e.stale || !t.counts.success,
				onClick: (e) => n("open", t.id, "success")
			}, " 成功 " + x(t.known ? t.counts.success || 0 : "—"), 9, Kt), b("button", {
				type: "button",
				class: "bl-result is-failed",
				"data-bulk-result": "failed",
				disabled: e.stale || !t.counts.failed,
				onClick: (e) => n("open", t.id, "failed")
			}, " 失败 " + x(t.known ? t.counts.failed || 0 : "—"), 9, qt)])]),
			b("td", Jt, x(t.createdAt), 1),
			b("td", null, [b("button", {
				type: "button",
				class: "ui-link",
				"data-bulk-report": "",
				disabled: e.stale,
				onClick: (e) => n("report", t.id)
			}, " 查看报告 ", 8, Yt)])
		], 8, Lt))), 128)), e.rows.length ? f("", !0) : (i(), y(B, {
			key: 0,
			colspan: 7,
			loading: e.loading,
			error: e.error ? " " : "",
			"loading-title": "正在加载批次…",
			"error-title": "暂时无法读取批次",
			title: e.filtered ? "没有匹配的批次" : "还没有批次",
			text: "选择操作和账号范围，即可集中执行与追踪结果。"
		}, null, 8, [
			"loading",
			"error",
			"title"
		]))])]));
	}
}), [["__scopeId", "data-v-61b91336"]]);
// src/api/bulkList.ts
function Zt(e, t) {
	let n = /* @__PURE__ */ new Date(`${e}T00:00:00`), [r, i, a] = e.split("-").map(Number);
	if (!/^\d{4}-\d{2}-\d{2}$/.test(e) || n.getFullYear() !== r || n.getMonth() + 1 !== i || n.getDate() !== a) throw Error("创建日期无效，请调整筛选条件");
	return t && n.setDate(n.getDate() + 1), n.toISOString();
}
function Qt(e) {
	let t = new URLSearchParams({ page_size: "20" });
	return e.cursor && t.set("cursor", e.cursor), e.q && t.set("q", e.q), e.operation && t.set("operation_key[]", e.operation), e.state && t.set("control_state[]", e.state), e.created_from && t.set("created_from", Zt(e.created_from, !1)), e.created_to && t.set("created_before", Zt(e.created_to, !0)), t;
}
function $t(e, t, n) {
	return e.request(`/batches?${Qt(t)}`, {
		method: "GET",
		signal: n
	});
}
function en(e) {
	if (!e || typeof e != "object" || Array.isArray(e)) throw Error("批次列表响应格式无效");
	return e;
}
function tn(e) {
	let t = en(e);
	if (!Array.isArray(t.items)) throw Error("批次列表响应格式无效");
	let n = t.items.map((e) => {
		let t = en(e), n = Number.isSafeInteger(t.id) ? String(t.id) : t.id;
		if (typeof n != "string" || !/^[1-9]\d*$/.test(n)) throw Error("批次编号无效");
		return {
			...t,
			id: n
		};
	}), r = t.next_cursor ?? (t.page == null ? null : en(t.page).next_cursor);
	if (r != null && typeof r != "string") throw Error("批次分页响应格式无效");
	return {
		items: n,
		summary: t.summary == null ? {} : en(t.summary),
		nextCursor: r || null
	};
}
// src/features/bulk/useBulkList.ts
var nn = [
	"q",
	"operation",
	"state",
	"created_from",
	"created_to"
];
function rn(e) {
	let t = {
		tab: "bulk",
		view: "list",
		cursor: e.cursor || ""
	};
	for (let n of nn) t[n] = e[n] || "";
	return t;
}
function an(t, n) {
	let r = m(rn(t())), i = m(null), a = m([]), o = T(() => a.value.length > 0), s = O(!1), c = O(!1), l = O(""), u = !1, f = te(), p;
	function h() {
		f.cancel(), p = void 0, c.value = !1;
	}
	function g(e) {
		return e.cursor === r.value.cursor && nn.every((t) => e[t] === r.value[t]) ? !1 : (h(), r.value = e, i.value = null, l.value = "", !0);
	}
	function _(e = !1, a) {
		if (u || !s.value || t().view !== "list") return Promise.resolve();
		if (p) return e || (c.value = !0), p;
		let o = f.start();
		return c.value = !e || !i.value, p = (async () => {
			try {
				let t = await $t(n.api, r.value, o.signal);
				if (!o.isCurrent() || o.signal.aborted || a && !a()) return;
				let s = i.value, c = tn(t);
				i.value = c, l.value = "", e && s && (s.items.length !== c.items.length || s.items.some((e, t) => e.id !== c.items[t]?.id)) && n.callbacks.notify?.("批次列表已更新");
			} catch (e) {
				if (!o.isCurrent() || o.signal.aborted || e instanceof Error && e.name === "AbortError") return;
				l.value = e instanceof Error ? e.message : "读取批次失败，请重试", e instanceof Error && "status" in e && e.status === 401 && !l.value.includes("登录") && (l.value += "，请重新登录后返回");
			}
		})().finally(() => {
			o.isCurrent() && (o.finish(), p = void 0, c.value = !1);
		}), p;
	}
	function v(e) {
		return g(rn({
			...r.value,
			...e
		})), n.callbacks.updateNavigation(e), _();
	}
	function y(e) {
		return a.value = [], v({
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
		if (!s.value || c.value || !i.value?.nextCursor) return;
		let e = i.value.nextCursor;
		return a.value = [...a.value, r.value.cursor || ""], v({ cursor: e });
	}
	function S() {
		let e = a.value;
		if (s.value && !c.value && e.length) return a.value = e.slice(0, -1), v({ cursor: e[e.length - 1] });
	}
	function C() {
		if (s.value && !c.value && r.value.cursor) return a.value = [], v({ cursor: "" });
	}
	function w(e) {
		s.value = e, e || h();
	}
	return d(t, (e) => {
		e.view === "list" ? g(rn(e)) && (a.value = [], s.value && _()) : h();
	}, { deep: !0 }), e(() => {
		u = !0, h();
	}), {
		navigation: I(r),
		items: T(() => i.value?.items ?? []),
		summary: T(() => i.value?.summary ?? {}),
		nextCursor: T(() => i.value?.nextCursor ?? null),
		loading: I(c),
		visible: I(s),
		error: I(l),
		hasPrevious: o,
		stale: T(() => !i.value),
		refresh: _,
		setVisible: w,
		applyFilters: y,
		removeFilter: b,
		next: x,
		previous: S,
		first: C,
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
var on = ["aria-busy"], sn = ["data-bulk-stat", "title"], cn = { class: "bl-kpi-value" }, ln = ["title"], un = { key: 0 }, dn = ["title"], fn = ["aria-label"], pn = { class: "ui-list-toolbar bl-toolbar" }, mn = { class: "ui-list-toolbar__main bl-toolbar-main" }, hn = {
	key: 0,
	class: "ui-list-count"
}, gn = {
	key: 0,
	class: "ui-list-toolbar__actions"
}, _n = ["disabled"], vn = {
	key: 1,
	class: "ui-list-feedback is-error bl-error",
	role: "alert"
}, yn = ["disabled"], bn = ["disabled"], xn = ["disabled"], Sn = /*#__PURE__*/ F(/* @__PURE__ */ n({
	__name: "BulkList",
	props: {
		navigation: {},
		deps: {}
	},
	setup(e, { expose: t }) {
		let n = e, r = an(() => n.navigation, n.deps), { navigation: s, items: c, summary: u, nextCursor: d, loading: p, visible: m, error: h, hasPrevious: _, stale: S } = r, C = O(), w = O(), D = T(() => ht(c.value, (e) => n.deps.callbacks.formatDateTime(e))), k = T(() => bt(s.value)), A = T(() => vt(u.value, k.value.length > 0)), j = T(() => yt(u.value));
		function M(e, t) {
			m.value && !S.value && n.deps.callbacks.navigate("detail", {
				batch_id: e,
				...t ? { result_state: t } : {}
			});
		}
		function N(e) {
			m.value && !S.value && n.deps.callbacks.navigate("detail", { batch_id: e }, !0);
		}
		function P() {
			let e = window.getSelection();
			return S.value || !(e?.toString() && w.value?.contains(e.anchorNode));
		}
		async function F(e = !1) {
			P() && await r.refresh(e, P);
		}
		function I(e) {
			e || C.value?.close(), r.setVisible(e);
		}
		return t({
			refresh: F,
			setVisible: I
		}), (t, m) => (i(), R("section", {
			class: "ui-list bl-root",
			"aria-label": "批次列表",
			"aria-busy": L(p)
		}, [
			A.value.length ? (i(), R("div", {
				key: 0,
				class: "bl-kpis",
				style: E({ "--bl-kpi-count": A.value.length }),
				"aria-label": "当前筛选范围的全部批次统计",
				title: "统计覆盖当前筛选范围的全部批次；同一账号在不同批次分别计数，批次内取账号当前结果。"
			}, [(i(!0), R(g, null, o(A.value, (e) => (i(), R("div", {
				key: e.key,
				class: v(["bl-kpi", `is-${e.tone}`]),
				"data-bulk-stat": e.key,
				title: e.key === "success_rate" ? "成功率 = 成功 ÷（成功 + 部分成功 + 失败），不含待执行、取消和未执行。" : void 0
			}, [
				b("span", null, x(e.label), 1),
				b("div", cn, [b("strong", { title: e.display }, [z(x(e.display), 1), e.value === null ? f("", !0) : (i(), R("small", un, x(e.unit), 1))], 8, ln), e.detail ? (i(), R("span", {
					key: 0,
					class: "bl-kpi-detail",
					title: e.detail
				}, x(e.detail), 9, dn)) : f("", !0)]),
				e.key === "success_rate" && j.value.length ? (i(), R("span", {
					key: 0,
					class: "bl-kpi-rail",
					role: "img",
					"aria-label": j.value.map((e) => `${e.label} ${e.value}`).join("，")
				}, [(i(!0), R(g, null, o(j.value, (e) => (i(), R("i", {
					key: e.key,
					class: v(`is-${e.key}`),
					style: E({ width: e.width }),
					"aria-hidden": "true"
				}, null, 6))), 128))], 8, fn)) : f("", !0)
			], 10, sn))), 128))], 4)) : f("", !0),
			b("div", pn, [b("div", mn, [L(u).total_batches == null ? f("", !0) : (i(), R("span", hn, x(Number(L(u).total_batches).toLocaleString("zh-CN")) + " 批", 1)), l(W, {
				items: k.value,
				onRemove: L(r).removeFilter
			}, null, 8, ["items", "onRemove"])]), n.navigation.view === "list" ? (i(), R("div", gn, [
				k.value.length ? (i(), R("button", {
					key: 0,
					type: "button",
					class: "ui-link",
					onClick: m[0] ||= (...e) => L(r).resetFilters && L(r).resetFilters(...e)
				}, "清除筛选")) : f("", !0),
				b("button", {
					type: "button",
					class: "ui-button ui-refresh-button",
					"data-bulk-action": "refresh",
					disabled: L(p),
					onClick: m[1] ||= (e) => L(r).refresh()
				}, x(L(p) ? "刷新中…" : "刷新"), 9, _n),
				b("button", {
					type: "button",
					class: "ui-button ui-button--primary",
					"data-bulk-action": "new",
					"data-bulk-create": "",
					onClick: m[2] ||= (t) => e.deps.callbacks.navigate("create")
				}, " 新建批次 ")
			])) : f("", !0)]),
			L(h) ? (i(), R("div", vn, [
				b("span", null, x(L(h)), 1),
				b("button", {
					type: "button",
					class: "ui-link",
					disabled: L(p),
					onClick: m[3] ||= (e) => L(r).refresh()
				}, " 重试", 8, yn),
				L(S) && L(s).cursor ? (i(), R("button", {
					key: 0,
					class: "ui-link",
					type: "button",
					disabled: L(p),
					onClick: m[4] ||= (...e) => L(r).first && L(r).first(...e)
				}, " 返回首页", 8, bn)) : f("", !0),
				L(S) && L(_) ? (i(), R("button", {
					key: 1,
					class: "ui-link",
					type: "button",
					disabled: L(p),
					onClick: m[5] ||= (...e) => L(r).previous && L(r).previous(...e)
				}, " 上一页 ", 8, xn)) : f("", !0)
			])) : f("", !0),
			b("div", {
				ref_key: "tableHost",
				ref: w,
				class: "ui-table-scroll bl-table-wrap",
				tabindex: "0",
				role: "region",
				"aria-label": "批次列表内容"
			}, [l(Xt, {
				rows: D.value,
				stale: L(S),
				loading: L(p),
				error: L(h),
				filtered: !!k.value.length,
				onOpen: M,
				onReport: N
			}, {
				default: a(() => [l(Ft, {
					ref_key: "filters",
					ref: C,
					navigation: L(s),
					view: n.navigation.view,
					onApply: L(r).applyFilters,
					onRemove: L(r).removeFilter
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
			L(S) ? f("", !0) : (i(), y(ot, {
				key: 2,
				"has-previous": L(_),
				"next-cursor": L(d),
				"item-count": L(c).length,
				"has-cursor": !!L(s).cursor,
				busy: L(p),
				label: "批次分页",
				onPrevious: L(r).previous,
				onNext: L(r).next,
				onFirst: L(r).first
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
		], 8, on));
	}
}), [["__scopeId", "data-v-6a0bb180"]]), Cn = "turb_bulk_draft_v1", wn = "turb_bulk_selection_v1", Tn = "原筛选条件已停用，请调整或清空条件后再创建批次。", En = (e) => JSON.parse(JSON.stringify(e)), q = (e) => e && typeof e == "object" && !Array.isArray(e) ? e : {}, Dn = (e) => q(e).name === "AbortError";
function On(e) {
	return {
		name: "",
		operation_key: "plan_check",
		query: e.normalize(),
		source: null,
		parameters: {},
		max_concurrency: 10
	};
}
function kn(e, t) {
	let n = q(t), r = e.normalize(q(n.query)), i = n.source && typeof n.source == "object" ? En(n.source) : null, a = !i && !!(n.limit || r.limit), o = Object.entries(q(q(n.query).filters)).some(([e, t]) => !Object.hasOwn(r.filters, e) && (Array.isArray(t) ? t.length > 0 : !!t)), s = !i && (o || n.requiresScopeReview === !0);
	return {
		limited: a,
		draft: {
			...On(e),
			name: String(n.name || ""),
			operation_key: String(n.operation_key || "plan_check"),
			query: e.normalize({
				...r,
				limit: null
			}),
			...s ? { requiresScopeReview: !0 } : {},
			source: i,
			parameters: {},
			max_concurrency: Number(n.max_concurrency ?? 10)
		}
	};
}
function An(e, t) {
	return [e?.request_parameters, e?.parameters].some((e) => Object.keys(e || {}).some((e) => e !== "timezone_offset_min" || t !== "plan_check"));
}
function jn(e, t = "") {
	let n = e;
	return t + (n.message || String(e)) + (n.code ? `（${n.code}）` : "") + (n.status === 401 ? "，请重新登录后返回，草稿与请求身份已保留。" : "");
}
function Mn(e) {
	let { source: t, query: n } = e;
	if (t?.kind === "ids") return `已选 ${t.ids.length} 个账号`;
	if (t?.kind === "batch_targets") return `批次 #${t.batch_id} 的固定名单`;
	let r = [];
	return n.plus_scope !== "all" && r.push(ce(n.archived, n.plus_scope)), n.filters.email && r.push(`邮箱含「${n.filters.email}」`), r.join("，") || "按当前筛选";
}
function Nn(e, t, n) {
	return e ? "正在固定账号范围…" : t === "ready" ? "账号范围已固定" : n === 0 ? "没有匹配账号" : "匹配账号数量";
}
function Pn(e, t, n, r, i) {
	return e ? "正在准备本批次，请稍候" : t === "ready" ? "将使用这份固定名单创建批次" : n === 0 ? "请调整账号筛选条件" : r?.kind === "batch_targets" ? "创建时沿用原批次固定名单" : r?.kind === "ids" ? "将使用已选账号创建批次" : i == null ? "正在统计，创建时会核对最终数量" : `当前条件匹配 ${i} 个账号，将全部执行`;
}
function Fn(e) {
	return e?.availability?.available === !1 ? `当前设置不可用：${e.availability.reason || q(e.availability).reason_code || "请检查配置"}。请到配置页调整。` : "";
}
function In(e, t, n, r, i) {
	let a = re.find((t) => t.key === e);
	if (!a || a.kind !== "enum") return [];
	let o = t?.query_schema?.fields, s = Array.isArray(o) ? o.map(q).find((t) => t.key === e) : void 0, c = s?.options ?? s?.enum ?? s?.values, l = n[e], u = e === "promotion" ? l ?? [] : l ?? (Array.isArray(c) ? c : []), d = e !== "promotion" && l == null && Array.isArray(c), f = (e) => {
		let t = typeof e == "object" && e ? e : { value: String(e) };
		return {
			...t,
			value: String(t.value),
			count: t.count == null ? +!!d : Number(t.count)
		};
	}, p = e === "promotion" ? { promotion: u.map(f) } : { [e]: u.map(f) };
	return ae(r, p, a, i);
}
function Ln(e, t, n) {
	let r = se(e, t, n);
	return e.q && r.push({
		key: "q",
		label: `搜索：${e.q}`,
		removeLabel: "清除高级搜索",
		title: e.q
	}), e.archived !== "0" && r.push({
		key: "archived",
		label: e.archived === "only" ? "仅归档账号" : "含归档账号",
		removeLabel: "清除归档筛选",
		title: ""
	}), e.plus_scope !== "all" && r.push({
		key: "plus_scope",
		label: e.plus_scope === "plus" ? "仅 Plus 账号" : "不含 Plus 账号",
		removeLabel: "清除 Plus 账号范围",
		title: ""
	}), r;
}
// src/features/bulk/useBulkCreateDraft.ts
function Rn(e) {
	let { deps: t, draft: n, selection: r, catalog: i, facets: a, matched: o, creating: s, operation: c, selectionState: l, runtime: u } = e;
	function d() {
		try {
			t.storage.setItem(Cn, JSON.stringify(n.value));
		} catch {}
	}
	function f() {
		try {
			r.value ? t.storage.setItem(wn, JSON.stringify(r.value)) : t.storage.removeItem(wn);
		} catch {}
	}
	function p(e, i) {
		let a = kn(t.adapter, e);
		n.value = a.draft;
		let o = q(i);
		r.value = typeof o.id == "string" ? En(o) : null, (a.limited || An(r.value, n.value.operation_key)) && (r.value = null), d(), f();
	}
	function m() {
		u.epoch++, u.pendingCreation = null, s.value = !1, r.value = null, f();
	}
	function h(t) {
		m(), e.clearFacetTimer(), p(En(t), null), o.value = null, e.clearError(), e.isInitialized() && e.scheduleFacets();
	}
	function g(e, t) {
		s.value || (e === "name" ? n.value.name = String(t) : n.value.max_concurrency = Number(t), d());
	}
	function _(t) {
		s.value || n.value.operation_key === t || (n.value.operation_key = t, m(), e.clearError(), d());
	}
	function v(r) {
		if (s.value) return;
		let i = t.adapter.normalize({
			...r,
			limit: null
		});
		JSON.stringify(i) !== JSON.stringify(n.value.query) && (n.value.query = i, delete n.value.requiresScopeReview, o.value = null, m(), e.clearError(), d(), e.scheduleFacets());
	}
	function y(e, t) {
		let r = En(n.value.query);
		[
			"q",
			"archived",
			"date_from",
			"date_to",
			"plan"
		].includes(e) ? Object.assign(r, { [e]: t }) : Object.assign(r.filters, { [e]: t }), v(r);
	}
	function b(e) {
		e === "plus_scope" ? v({
			...n.value.query,
			plus_scope: "all"
		}) : e === "date" ? v({
			...n.value.query,
			date_from: "",
			date_to: ""
		}) : y(e, e === "archived" ? "0" : [
			"q",
			"email",
			"id"
		].includes(e) ? "" : []);
	}
	function x() {
		s.value || (n.value.source = null, n.value.query = t.adapter.normalize(), delete n.value.requiresScopeReview, o.value = null, m(), e.clearError(), d(), e.scheduleFacets());
	}
	function S(e, n) {
		return t.callbacks.facetLabel?.(e, n) || n;
	}
	function C(e) {
		return In(e, i.value, a.value, n.value.query, S);
	}
	function w(e) {
		return C(e).flatMap((e) => e.options);
	}
	function E() {
		let e = c.value?.parameter_schema;
		return e?.timezone_offset_min || q(e?.properties).timezone_offset_min ? { timezone_offset_min: (/* @__PURE__ */ new Date()).getTimezoneOffset() } : {};
	}
	let D = T(() => n.value.requiresScopeReview && !["ready", "preparing"].includes(l.value)), O = T(() => D.value ? 0 : l.value === "ready" ? Number(r.value?.target_count ?? r.value?.total_count) : n.value.source?.kind === "ids" ? n.value.source.ids.length : n.value.source ? null : o.value);
	return {
		count: O,
		scopeLabel: T(() => D.value ? "待重新选择" : Mn(n.value)),
		summary: T(() => D.value ? "需重新选择账号范围" : Nn(s.value, l.value, O.value)),
		hint: T(() => D.value ? Tn : Pn(s.value, l.value, O.value, n.value.source, o.value)),
		availabilityWarning: T(() => Fn(c.value)),
		chips: T(() => Ln(n.value.query, S, a.value)),
		saveDraft: d,
		saveSelection: f,
		restoreDraft: p,
		invalidate: m,
		applySeed: h,
		setDraftField: g,
		setOperation: _,
		setQueryField: y,
		clearFilter: b,
		clearFilters: x,
		filterOptionGroups: C,
		filterOptions: w,
		parameters: E
	};
}
// src/api/bulkCreateRead.ts
function zn(e) {
	return `/query-facets?query=${encodeURIComponent(e)}`;
}
function Bn(e) {
	return `/selections/${encodeURIComponent(e)}?page_size=1`;
}
// src/api/bulk.ts
function J(e) {
	if (typeof e != "string" || !/^[1-9]\d*$/.test(e)) throw Error("任务标识无效");
	return e;
}
var Y = class extends Error {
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
function Vn(e = fetch) {
	return { async request(t, n = {}) {
		if (!t.startsWith("/") || t.startsWith("//")) throw Error("批量接口路径无效");
		let r = await e("/api/bulk" + t, {
			credentials: "same-origin",
			...n
		}), i = r.headers?.get("content-type");
		if (i && !i.includes("application/json")) throw new Y(r.status === 401 || r.redirected ? "登录已失效，请重新登录后返回。" : "服务返回了非 JSON 响应", r.status);
		let a = await r.json().catch(() => null), o = a && typeof a == "object" && !Array.isArray(a) ? a : {};
		if (!r.ok || o.ok === !1) {
			let e = o.error && typeof o.error == "object" && !Array.isArray(o.error) ? o.error : o, t = (e) => e && typeof e == "object" && !Array.isArray(e) ? e : {};
			throw new Y(String(e.message || (typeof o.error == "string" ? o.error : "") || `请求失败（HTTP ${r.status}）`), r.status, String(e.code || o.code || ""), t(e.details || o.details), typeof e.field == "string" ? e.field : null, t(e.fields || o.fields), typeof o.request_id == "string" ? o.request_id : void 0, typeof e.retryable == "boolean" ? e.retryable : void 0);
		}
		if (typeof a != "object" || !a || Array.isArray(a) || o.ok === !0 && (!o.data || typeof o.data != "object" || Array.isArray(o.data))) throw new Y("服务返回了无效 JSON 响应", r.status);
		return o.data ?? o;
	} };
}
// src/features/bulk/contracts.ts
function Hn(e, t) {
	let n = e.pending();
	return t ? n.find((e) => e.storageKey === t.storageKey && e.key === t.key) : n[0];
}
// src/features/bulk/useBulkCreateReads.ts
function Un(e) {
	let { deps: t, draft: n, selection: r, catalog: i, facets: a, matched: o, loading: s, operations: c, runtime: l } = e, u = /* @__PURE__ */ new Map(), d = /* @__PURE__ */ new Set(), f = !0, p = !1, m = null, h;
	function g() {
		clearTimeout(h);
	}
	function _(e) {
		f = e, e || (clearTimeout(h), d.forEach((e) => e.abort()));
	}
	async function v(e) {
		let n = new AbortController();
		d.add(n);
		try {
			let r = await t.api.request(e, { signal: n.signal });
			if (n.signal.aborted) throw new DOMException("读取已取消", "AbortError");
			return r;
		} finally {
			d.delete(n);
		}
	}
	async function y(t = !1) {
		if (i.value && !t) return;
		let a = await v("/catalog");
		l.disposed || (i.value = a, c.value.some((e) => e.key === n.value.operation_key) || (n.value.operation_key = c.value[0]?.key || "", r.value = null, e.saveSelection(), e.saveDraft()));
	}
	async function b() {
		if (!f || l.disposed) return;
		let e = l.epoch, r = JSON.stringify(t.adapter.normalize(n.value.query)), i = u.get(r);
		if (i && t.now() - i.at < 3e4) {
			a.value = i.facets, o.value = i.matched;
			return;
		}
		o.value = null;
		let s = await v(zn(r)), c = q(s.facets || s), d = s.matched == null ? null : Number(s.matched);
		u.set(r, {
			facets: c,
			matched: d,
			at: t.now()
		}), u.size > 10 && u.delete(u.keys().next().value), !l.disposed && e === l.epoch && r === JSON.stringify(t.adapter.normalize(n.value.query)) && (a.value = c, o.value = d);
	}
	function x() {
		if (clearTimeout(h), !f) return;
		let t = l.epoch;
		h = setTimeout(() => {
			b().catch((n) => {
				!Dn(n) && !l.disposed && t === l.epoch && e.report(n, "筛选选项更新失败：");
			});
		}, 350);
	}
	async function S() {
		if (!r.value || !f || l.disposed) return;
		let t = J(r.value.id), n = l.epoch, i = await v(Bn(t));
		l.disposed || n !== l.epoch || r.value?.id !== t || (r.value = {
			...r.value,
			...i
		}, e.saveSelection());
	}
	async function C() {
		if (f && !l.disposed) {
			if (m) return m;
			if (!p) return s.value = !0, m = (async () => {
				try {
					if (await y(), l.disposed || !f) return;
					let t = l.epoch;
					try {
						await b();
					} catch (n) {
						if (Dn(n)) return;
						t === l.epoch && e.report(n, "筛选选项读取失败：");
					}
					!l.disposed && t === l.epoch && r.value && await S(), p = !0;
				} catch (t) {
					!Dn(t) && !l.disposed && e.report(t, "读取配置失败：");
				} finally {
					s.value = !1, m = null;
				}
			})(), m;
		}
	}
	function w() {
		clearTimeout(h), d.forEach((e) => e.abort()), d.clear();
	}
	return {
		isVisible: () => f,
		isInitialized: () => p,
		setVisible: _,
		clearFacetTimer: g,
		loadCatalog: y,
		loadFacets: b,
		scheduleFacets: x,
		pollSelection: S,
		initialize: C,
		dispose: w
	};
}
// src/features/bulk/useBulkCreateRecovery.ts
function Wn(e) {
	let { deps: t, selection: n, creating: r, recovering: i, pendingRevision: a, runtime: o } = e;
	function s(n, r) {
		let i = q(n.source), a = q(n.operation), o = i.kind === "query" ? q(i.query) : {}, s = {
			...On(t.adapter),
			operation_key: String(a.key || "plan_check"),
			query: o,
			source: i.kind === "query" ? null : i
		};
		e.invalidate(), e.restoreDraft(s, {
			...r,
			request_parameters: q(n.parameters),
			config_revision: n.expected_config_revision
		});
	}
	async function c(c) {
		if (i.value || r.value || o.disposed) return;
		i.value = !0, e.clearError();
		let l = o.epoch;
		try {
			let r = Hn(t.intents, c);
			if (!r) return;
			let i = await t.intents.recover(r);
			if (o.disposed || l !== o.epoch || !e.isVisible()) {
				t.callbacks.notify(r.path === "/batches" ? `原批次 #${J(i.id || i.batch_id)} 已创建` : "原请求回执已找回，当前草稿保留。");
				return;
			}
			if (r.path === "/selections") s(r.body, i), t.callbacks.navigate("create"), t.callbacks.notify("已找回原账号范围，新批次使用配置页已保存的设置。");
			else if (r.path === "/batches") n.value = null, e.saveSelection(), t.callbacks.navigate("detail", { batch_id: J(i.id || i.batch_id) });
			else {
				let e = r.path.match(/^\/batches\/(\d+)\//);
				e && t.callbacks.navigate("detail", { batch_id: J(e[1]) }), t.callbacks.notify("原请求回执已找回。");
			}
		} catch (t) {
			e.report(t, "找回请求失败：");
		} finally {
			i.value = !1, a.value++;
		}
	}
	return {
		restoreSelectionRequest: s,
		recover: c
	};
}
// src/features/bulk/useBulkCreateSubmit.ts
function Gn(e) {
	let { deps: t, draft: n, selection: r, creating: i, recovering: a, error: o, errorField: s, existingBatchId: c, pendingRevision: l, operation: u, configRevision: d, selectionState: f, concurrencyMax: p, runtime: m } = e, h = null, g = null;
	async function _(n, a) {
		if (Dn(n) || m.disposed || a !== m.epoch) return;
		m.pendingCreation = null, i.value = !1;
		let l = n;
		if (l.code === "selection_consumed" && l.details?.existing_batch_id) e.clearError(), c.value = String(l.details.existing_batch_id), t.callbacks.notify(`${jn(n, "创建失败：")}，批次 #${c.value}`);
		else if (["config_revision_changed", "selection_settings_mismatch"].includes(l.code)) {
			r.value = null, e.saveSelection(), o.value = "", s.value = "";
			try {
				await e.loadCatalog(!0);
			} catch (t) {
				e.report(t, "配置读取失败：");
			}
			!m.disposed && a === m.epoch && t.callbacks.notify("配置已更新，请重新创建批次。");
		} else l.code === "selection_expired" && (r.value = null, e.saveSelection()), e.report(n, "创建失败：");
	}
	async function v() {
		let a = m.pendingCreation;
		if (!a || a.epoch !== m.epoch || g === m.epoch || m.disposed || !e.isVisible()) return;
		let o = m.epoch;
		g = o;
		try {
			if (f.value === "preparing") return;
			let s = r.value;
			if (!s || f.value !== "ready") throw new Y(s?.error?.message || s?.error_detail?.message || "账号范围准备失败，请重试", 0, s?.error_code || "selection_preparation_failed");
			if (Number(s.target_count ?? s.total_count) <= 0) throw new Y("没有匹配账号，请调整筛选条件", 0, "selection_empty");
			let c = u.value;
			if (!c) throw new Y("没有可用的批量操作", 0, "operation_unavailable");
			let l = {
				name: n.value.name,
				selection_id: J(s.id),
				selection_revision: s.selection_revision,
				operation: {
					key: c.key,
					version: c.version || 1
				},
				expected_config_revision: s.config_revision || d.value,
				parameters: s.request_parameters || e.parameters(),
				execution: {
					max_concurrency: Number(n.value.max_concurrency),
					start_paused: a.paused
				}
			}, p = await t.intents.submit("create", "/batches", l), h = J(p.id || p.batch_id);
			if (m.disposed || o !== m.epoch) {
				t.callbacks.notify(`原批次 #${h} 已创建${a.paused ? "并暂停" : ""}`);
				return;
			}
			r.value = null, e.saveSelection(), m.pendingCreation = null, i.value = !1;
			let g = e.isVisible();
			t.callbacks.notify(g ? a.paused ? "批次已创建并暂停，可在详情继续执行" : "批次已受理，正在后台提交目标" : `原批次 #${h} 已创建${a.paused ? "并暂停" : ""}`), g && t.callbacks.navigate("detail", { batch_id: h });
		} catch (e) {
			await _(e, o);
		} finally {
			l.value++, g === o && (g = null);
		}
	}
	async function y(o = !1) {
		if (i.value || a.value || m.disposed || !e.isVisible()) return;
		e.clearError();
		let s = Number(n.value.max_concurrency);
		if (!Number.isInteger(s) || s < 1 || s > p.value) {
			e.report(new Y(`本批并发上限需为 1–${p.value} 的整数`, 0, "invalid_concurrency", {}, "max_concurrency"));
			return;
		}
		if (n.value.name.length > 120) {
			e.report(new Y("批次名称最多 120 个字符", 0, "invalid_name", {}, "name"));
			return;
		}
		if (!u.value) {
			e.report(new Y("请先读取可用的批量操作", 0, "operation_unavailable"));
			return;
		}
		An(r.value, n.value.operation_key) && (r.value = null, e.saveSelection());
		let c = m.epoch;
		m.pendingCreation = {
			epoch: c,
			paused: o
		}, i.value = !0;
		try {
			if (!["ready", "preparing"].includes(f.value)) {
				if (n.value.requiresScopeReview) throw new Y(Tn, 0, "query_invalid");
				let i = u.value, a = {
					operation: {
						key: i.key,
						version: i.version || 1
					},
					source: En(n.value.source || {
						kind: "query",
						query: t.adapter.normalize({
							...n.value.query,
							limit: null
						})
					}),
					parameters: e.parameters(),
					expected_config_revision: d.value
				}, o = await t.intents.submit("selection", "/selections", a);
				if (m.disposed || c !== m.epoch) return;
				r.value = {
					...o,
					request_parameters: a.parameters,
					config_revision: a.expected_config_revision
				}, e.saveSelection(), e.saveDraft();
			}
			f.value === "preparing" && await e.pollSelection(), !m.disposed && c === m.epoch && await v();
		} catch (e) {
			await _(e, c);
		} finally {
			l.value++;
		}
	}
	async function b(t = !1) {
		if (m.disposed || !e.isVisible()) return;
		if (h?.epoch === m.epoch) return h.promise;
		let n = m.epoch, i = (async () => {
			let i = !e.isInitialized();
			if (i && await e.initialize(), !m.disposed && e.isVisible() && e.isInitialized() && n === m.epoch) try {
				t && await e.loadCatalog(!0), i || (r.value ? await e.pollSelection() : await e.loadFacets()), n === m.epoch && await v();
			} catch (t) {
				!Dn(t) && n === m.epoch && (m.pendingCreation ? await _(t, n) : e.report(t, "读取账号范围失败："));
			}
		})();
		h = {
			epoch: n,
			promise: i
		};
		try {
			await i;
		} finally {
			h?.promise === i && (h = null);
		}
	}
	return {
		createBatch: y,
		refresh: b
	};
}
// src/features/bulk/useBulkCreate.ts
function Kn(t) {
	let n = (e) => {
		try {
			return JSON.parse(t.storage.getItem(e) || "null");
		} catch {
			return null;
		}
	}, r = O(On(t.adapter)), i = O(null), a = O(null), o = O({}), s = O(null), c = O(!1), l = O(!1), u = O(!1), d = O(""), f = O(""), p = O(""), m = O(0), h = {
		epoch: 0,
		disposed: !1,
		pendingCreation: null
	}, g = T(() => a.value?.operations || []), _ = T(() => g.value.find((e) => e.key === r.value.operation_key)), v = T(() => String(_.value?.effective_settings?.config_revision ?? _.value?.config_revision ?? a.value?.config_revision ?? "")), y = T(() => i.value?.state || i.value?.status || ""), b = T(() => y.value === "preparing"), x = T(() => Number(a.value?.limits?.concurrency_max) || 128), S = T(() => {
		m.value;
		try {
			return t.intents.pending();
		} catch {
			return null;
		}
	}), C = T(() => S.value?.length ?? 1);
	function w() {
		d.value = "", f.value = "", p.value = "";
	}
	function E(e, n = "") {
		let r = e, i = jn(e, n);
		r.field ? (d.value = i, f.value = r.field) : (d.value = "", f.value = "", t.callbacks.notify(i));
	}
	let D = {}, k = Un({
		deps: t,
		draft: r,
		selection: i,
		catalog: a,
		facets: o,
		matched: s,
		loading: c,
		operations: g,
		runtime: h,
		saveDraft: () => D.current?.saveDraft(),
		saveSelection: () => D.current?.saveSelection(),
		report: E
	}), A = Rn({
		deps: t,
		draft: r,
		selection: i,
		catalog: a,
		facets: o,
		matched: s,
		creating: l,
		operation: _,
		selectionState: y,
		runtime: h,
		clearError: w,
		clearFacetTimer: k.clearFacetTimer,
		scheduleFacets: k.scheduleFacets,
		isInitialized: k.isInitialized
	});
	D.current = A, A.restoreDraft(n(Cn), n(wn));
	let j = Gn({
		deps: t,
		draft: r,
		selection: i,
		creating: l,
		recovering: u,
		error: d,
		errorField: f,
		existingBatchId: p,
		pendingRevision: m,
		operation: _,
		configRevision: v,
		selectionState: y,
		concurrencyMax: x,
		runtime: h,
		clearError: w,
		report: E,
		saveDraft: A.saveDraft,
		saveSelection: A.saveSelection,
		parameters: A.parameters,
		isVisible: k.isVisible,
		isInitialized: k.isInitialized,
		initialize: k.initialize,
		loadCatalog: k.loadCatalog,
		loadFacets: k.loadFacets,
		pollSelection: k.pollSelection
	}), M = Wn({
		deps: t,
		selection: i,
		creating: l,
		recovering: u,
		pendingRevision: m,
		runtime: h,
		clearError: w,
		report: E,
		saveSelection: A.saveSelection,
		restoreDraft: A.restoreDraft,
		invalidate: A.invalidate,
		isVisible: k.isVisible
	});
	return e(() => {
		h.disposed = !0, h.epoch++, k.dispose(), h.pendingCreation = null;
	}), {
		draft: r,
		selection: i,
		catalog: a,
		facets: o,
		matched: s,
		loading: c,
		creating: l,
		recovering: u,
		error: d,
		errorField: f,
		existingBatchId: p,
		operations: g,
		operation: _,
		configRevision: v,
		selectionState: y,
		needsRefresh: b,
		concurrencyMax: x,
		pendingCount: C,
		pendingReceipts: S,
		count: A.count,
		scopeLabel: A.scopeLabel,
		summary: A.summary,
		hint: A.hint,
		availabilityWarning: A.availabilityWarning,
		chips: A.chips,
		accountFilters: re,
		filterOptionGroups: A.filterOptionGroups,
		initialize: k.initialize,
		refresh: j.refresh,
		recover: M.recover,
		restoreSelectionRequest: M.restoreSelectionRequest,
		loadFacets: k.loadFacets,
		applySeed: A.applySeed,
		setVisible: k.setVisible,
		setDraftField: A.setDraftField,
		setOperation: A.setOperation,
		setQueryField: A.setQueryField,
		clearFilter: A.clearFilter,
		clearFilters: A.clearFilters,
		filterOptions: A.filterOptions,
		createBatch: j.createBatch,
		clearError: w
	};
}
// src/features/bulk/BulkScopeFilter.vue?vue&type=script&setup=true&lang.ts
var qn = [
	"data-filter-field",
	"disabled",
	"aria-label"
], Jn = {
	key: 0,
	"data-filter-count": ""
}, Yn = ["data-scope-panel"], Xn = /*#__PURE__*/ F(/* @__PURE__ */ n({
	__name: "BulkScopeFilter",
	props: {
		field: {},
		label: {},
		current: {},
		disabled: { type: Boolean },
		count: {},
		active: { type: Boolean }
	},
	emits: ["update:current"],
	setup(e, { emit: t }) {
		let n = e, r = t;
		function o(e) {
			e && !n.disabled ? r("update:current", n.field) : !e && n.current === n.field && r("update:current", "");
		}
		return (t, n) => (i(), y(U, {
			sheet: "",
			"done-on-top": "",
			"skip-restore": !!e.current && e.current !== e.field,
			label: e.label,
			open: e.current === e.field,
			"onUpdate:open": o
		}, {
			trigger: a(() => [b("button", {
				type: "button",
				class: v(["bulk-scope-trigger", { "has-value": e.count || e.active }]),
				"data-filter-field": e.field,
				disabled: e.disabled,
				"aria-label": `筛选${e.label}`
			}, [
				z(x(e.label), 1),
				e.count ? (i(), R("span", Jn, x(e.count), 1)) : f("", !0),
				n[0] ||= b("svg", {
					viewBox: "0 0 16 16",
					"aria-hidden": "true"
				}, [b("path", { d: "m4 6 4 4 4-4" })], -1)
			], 10, qn)]),
			default: a(() => [b("div", {
				class: "bulk-scope-fields",
				"data-scope-panel": e.field
			}, [c(t.$slots, "default", {}, void 0, !0)], 8, Yn)]),
			_: 3
		}, 8, [
			"skip-restore",
			"label",
			"open"
		]));
	}
}), [["__scopeId", "data-v-c9c46b26"]]), Zn = { class: "bulk-card bulk-create-card" }, Qn = { class: "bulk-step-head" }, $n = {
	class: "bulk-operation-grid",
	role: "radiogroup",
	"aria-label": "批量操作"
}, er = ["title"], tr = [
	"value",
	"checked",
	"disabled",
	"onChange"
], nr = {
	viewBox: "0 0 24 24",
	fill: "none",
	stroke: "currentColor",
	"stroke-width": "1.6",
	"stroke-linecap": "round",
	"stroke-linejoin": "round",
	"aria-hidden": "true"
}, rr = ["d"], ir = /* @__PURE__ */ n({
	__name: "BulkCreateOperationStep",
	props: {
		operations: {},
		selectedKey: {},
		disabled: { type: Boolean }
	},
	emits: ["select", "backToList"],
	setup(e, { emit: t }) {
		let n = t, r = {
			plan_check: "套餐与优惠",
			token_refresh: "获取最新访问令牌",
			password_setup: "补充登录密码",
			twofa_setup: "启用验证器",
			codex_retry: "获取授权凭证",
			account_completion: "完成已配置的项目"
		}, a = {
			plan_check: "M4 5h16v14H4z M4 10h16 M8 14h3",
			token_refresh: "M20 7v5h-5 M4 17v-5h5 M6 8a7 7 0 0 1 12-2l2 2 M4 16l2 2a7 7 0 0 0 12-2",
			password_setup: "M8 11V7a4 4 0 0 1 8 0v4 M6 11h12v10H6z M12 15v2",
			twofa_setup: "M12 3l8 4v5c0 5-8 9-8 9s-8-4-8-9V7z M8 12l3 3 5-6",
			codex_retry: "M8 7l-5 5 5 5 M16 7l5 5-5 5 M14 4l-4 16",
			account_completion: "M9 5h11 M9 12h11 M9 19h11 M3 5h1 M3 12h1 M3 19h1"
		};
		return (t, s) => (i(), R("section", Zn, [b("div", Qn, [
			s[1] ||= b("span", { class: "bulk-step-no" }, "1", -1),
			s[2] ||= b("div", null, [b("h3", null, "选择操作"), b("p", { class: "bulk-section-note" }, "本次要对账号做什么")], -1),
			b("button", {
				type: "button",
				class: "bulk-link",
				"data-bulk-action": "list",
				onClick: s[0] ||= (e) => n("backToList")
			}, " ← 返回批次列表 ")
		]), b("div", $n, [(i(!0), R(g, null, o(e.operations, (t) => (i(), R("label", {
			key: t.key,
			class: "bulk-operation",
			title: t.availability?.available === !1 ? t.availability.reason || "当前不可用" : ""
		}, [
			b("input", {
				type: "radio",
				name: "operation_key",
				value: t.key,
				checked: e.selectedKey === t.key,
				disabled: e.disabled,
				required: "",
				onChange: (e) => n("select", t.key)
			}, null, 40, tr),
			(i(), R("svg", nr, [b("path", { d: a[t.key] || a.account_completion }, null, 8, rr)])),
			b("span", null, [b("strong", null, x(t.label || t.key), 1), b("small", null, x(r[t.key] || "批量账号操作"), 1)]),
			s[3] ||= b("span", {
				class: "bulk-operation-check",
				"aria-hidden": "true"
			}, "✓", -1)
		], 8, er))), 128))])]));
	}
}), ar = { class: "bulk-card bulk-create-card" }, or = {
	key: 0,
	class: "bulk-error bulk-operation-warning",
	"data-bulk-operation-warning": ""
}, sr = { class: "bulk-batch-fields" }, cr = { class: "bulk-field bulk-name-field" }, lr = [
	"value",
	"disabled",
	"aria-invalid",
	"aria-describedby"
], ur = { class: "bulk-field" }, dr = [
	"max",
	"value",
	"disabled",
	"aria-invalid",
	"aria-describedby"
], fr = /* @__PURE__ */ n({
	__name: "BulkCreateSettingsStep",
	props: {
		availabilityWarning: {},
		name: {},
		maxConcurrency: {},
		concurrencyMax: {},
		disabled: { type: Boolean },
		errorField: {}
	},
	emits: ["updateField"],
	setup(e, { emit: t }) {
		let n = t;
		function r(e) {
			return e.target.value;
		}
		return (t, a) => (i(), R("section", ar, [
			a[4] ||= b("div", { class: "bulk-step-head" }, [b("span", { class: "bulk-step-no" }, "2"), b("div", null, [b("h3", null, "批次设置")])], -1),
			e.availabilityWarning ? (i(), R("p", or, x(e.availabilityWarning), 1)) : f("", !0),
			b("div", sr, [b("label", cr, [a[2] ||= z("批次名称", -1), b("input", {
				name: "name",
				maxlength: "120",
				value: e.name,
				placeholder: "留空自动命名",
				disabled: e.disabled,
				"aria-invalid": e.errorField === "name" || void 0,
				"aria-describedby": e.errorField === "name" ? "bulkCreateError" : void 0,
				onInput: a[0] ||= (e) => n("updateField", "name", r(e))
			}, null, 40, lr)]), b("label", ur, [a[3] ||= z("本批并发上限", -1), b("input", {
				name: "max_concurrency",
				type: "number",
				min: "1",
				max: e.concurrencyMax,
				step: "1",
				value: e.maxConcurrency,
				required: "",
				disabled: e.disabled,
				"aria-invalid": e.errorField === "max_concurrency" || void 0,
				"aria-describedby": e.errorField === "max_concurrency" ? "bulkCreateError" : void 0,
				onInput: a[1] ||= (e) => n("updateField", "max_concurrency", r(e))
			}, null, 40, dr)])])
		]));
	}
}), pr = { class: "bulk-query-top" }, mr = { class: "bulk-field bulk-query-search" }, hr = ["value", "disabled"], gr = { class: "bulk-field" }, _r = ["value", "disabled"], vr = { class: "bulk-field" }, yr = ["value", "disabled"], br = { class: "bulk-field" }, xr = ["value", "disabled"], Sr = { class: "bulk-field" }, Cr = ["value", "disabled"], wr = /* @__PURE__ */ n({
	__name: "BulkCreateQueryTop",
	props: {
		query: {},
		disabled: { type: Boolean },
		openFilter: {}
	},
	emits: ["update:openFilter", "queryField"],
	setup(e, { emit: t }) {
		let n = t;
		function r(e) {
			return e.target.value;
		}
		return (t, o) => (i(), R("div", pr, [
			b("label", mr, [o[7] ||= b("span", { class: "bulk-sr-only" }, "邮箱或姓名", -1), b("input", {
				"data-query": "email",
				type: "search",
				value: e.query.filters.email,
				autocomplete: "off",
				placeholder: "搜索邮箱或姓名",
				disabled: e.disabled,
				onInput: o[0] ||= (e) => n("queryField", "email", r(e))
			}, null, 40, hr)]),
			l(Xn, {
				field: "date",
				label: "创建日期",
				current: e.openFilter,
				disabled: e.disabled,
				active: !!(e.query.date_from || e.query.date_to),
				"onUpdate:current": o[3] ||= (e) => n("update:openFilter", e)
			}, {
				default: a(() => [b("label", gr, [o[8] ||= z("创建日期从 ", -1), b("input", {
					"data-query": "date_from",
					type: "date",
					value: e.query.date_from,
					disabled: e.disabled,
					onInput: o[1] ||= (e) => n("queryField", "date_from", r(e))
				}, null, 40, _r)]), b("label", vr, [o[9] ||= z("创建日期至（含当天） ", -1), b("input", {
					"data-query": "date_to",
					type: "date",
					value: e.query.date_to,
					disabled: e.disabled,
					onInput: o[2] ||= (e) => n("queryField", "date_to", r(e))
				}, null, 40, yr)])]),
				_: 1
			}, 8, [
				"current",
				"disabled",
				"active"
			]),
			l(Xn, {
				field: "more",
				label: "更多查询",
				current: e.openFilter,
				disabled: e.disabled,
				active: !!e.query.q || e.query.archived !== "0",
				"onUpdate:current": o[6] ||= (e) => n("update:openFilter", e)
			}, {
				default: a(() => [b("label", br, [o[10] ||= z("高级搜索 ", -1), b("input", {
					"data-query": "q",
					type: "search",
					value: e.query.q,
					placeholder: "如：协议 jp",
					autocomplete: "off",
					disabled: e.disabled,
					onInput: o[4] ||= (e) => n("queryField", "q", r(e))
				}, null, 40, xr)]), b("label", Sr, [o[12] ||= z("归档范围 ", -1), b("select", {
					"data-query": "archived",
					value: e.query.archived,
					disabled: e.disabled,
					onChange: o[5] ||= (e) => n("queryField", "archived", r(e))
				}, [...o[11] ||= [
					b("option", { value: "0" }, "未归档", -1),
					b("option", { value: "only" }, "仅归档", -1),
					b("option", { value: "all" }, "全部", -1)
				]], 40, Cr)])]),
				_: 1
			}, 8, [
				"current",
				"disabled",
				"active"
			])
		]));
	}
}), Tr = {
	plan_check: "查套餐",
	token_refresh: "刷新 AT",
	password_setup: "补密码",
	twofa_setup: "补 2FA",
	codex_retry: "补 Codex",
	account_completion: "组合补全"
}, X = (e) => typeof e == "object" && e && !Array.isArray(e) ? e : {}, Er = (e) => Array.isArray(e) ? e.map(X) : [], Dr = (e) => Tr[String(e)] || String(e || "—");
function Z(e) {
	if (typeof e != "number" && (typeof e != "string" || !e.trim())) return null;
	let t = Number(e);
	return Number.isFinite(t) && t >= 0 ? t : null;
}
var Q = (e) => Z(e) === null ? "—" : Math.floor(Number(e)).toLocaleString("zh-CN");
function Or(e) {
	let t = Z(e);
	if (t === null) return "—";
	if (t < 60) return `${t === 0 ? "0" : t < 1 ? t.toFixed(2) : t.toFixed(1).replace(/\.0$/, "")} 秒`;
	let n = Math.round(t), r = Math.floor(n / 3600), i = Math.floor(n % 3600 / 60), a = n % 60;
	return [
		r ? `${r} 小时` : "",
		i ? `${i} 分` : "",
		a ? `${a} 秒` : ""
	].filter(Boolean).join(" ") || "0 秒";
}
function kr(e) {
	let t = X(e.view);
	if (t.kind !== "round") return "当前结果 · 每个账号取最近一轮";
	let n = Z(t.round_no);
	return n === null || !Number.isSafeInteger(n) || n < 1 ? "所选轮次 · 固定名单" : n === 1 ? "首轮名单" : `重跑 ${n - 1} · 固定名单`;
}
var Ar = {
	free: "Free",
	plus: "Plus",
	pro: "Pro",
	team: "Team",
	business: "Business",
	enterprise: "Enterprise",
	go: "Go",
	unknown: "尚未确认"
}, jr = {
	free_trial: "免费试用",
	half_price: "半价优惠",
	discount: "折扣优惠",
	other_discount: "其他折扣",
	other_promo: "其他优惠"
};
function Mr(e, t, n) {
	let r = typeof t == "string" ? t : "";
	return Object.hasOwn(e, r) ? e[r] : r || n;
}
var Nr = (e) => Mr(Ar, e, "尚未确认"), Pr = (e) => Mr(jr, e, "其他优惠");
function Fr(e, t) {
	return `${Math.max(0, Math.min(100, t > 0 ? (Z(e) || 0) / t * 100 : 0))}%`;
}
var Ir = {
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
	...jr
})) Ir[`account.plus_offer.${e}`] = `优惠 · ${t}`;
for (let [e, t] of Object.entries({
	unchanged: "优惠未变化",
	new_offer: "新增优惠",
	offer_removed: "优惠消失",
	changed: "优惠变化",
	not_comparable: "历史条件不可比较"
})) Ir[`account.comparison.${e}`] = t;
for (let [e, t] of Object.entries({
	password: "密码",
	twofa: "2FA",
	codex: "Codex",
	access_token: "AT",
	plan_check: "套餐"
})) Ir[`step.${e}.confirmed`] = `${t} · 已完成`, Ir[`step.${e}.pending`] = `${t} · 待完成`;
function Lr(e) {
	let t = { ...X(e) };
	Object.hasOwn(t, "account.token_refresh.unconfirmed") && (t["account.token_refresh.failed"] = (Z(t["account.token_refresh.failed"]) || 0) + (Z(t["account.token_refresh.unconfirmed"]) || 0), delete t["account.token_refresh.unconfirmed"]);
	let n = /* @__PURE__ */ new Map();
	function r(e, t = "", i = 0) {
		if (!(i > 3)) for (let [a, o] of Object.entries(e)) {
			if ([
				"schema",
				"schema_version",
				"version",
				"updated_at"
			].includes(a)) continue;
			let e = Mr(Ir, a, a), s = t ? `${t} · ${e}` : e;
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
			} else o && typeof o == "object" && r(X(o), s, i + 1);
		}
	}
	return r(t), [...n.values()];
}
// src/features/bulk/bulkDetailPresentation.ts
var Rr = {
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
}, zr = [
	"attention_required",
	"request_unknown",
	"manual_reconcile",
	"unknown",
	"unconfirmed"
], Br = (e) => "is-" + (zr.includes(String(e)) ? "failed" : String(e || "preparing")), Vr = (e) => {
	let t = Br(e).slice(3);
	return t === "success" ? "success" : t === "failed" ? "danger" : [
		"attention_required",
		"partial_success",
		"paused"
	].includes(t) ? "warning" : [
		"running",
		"active",
		"preparing"
	].includes(t) ? "active" : "neutral";
}, $ = (e) => Rr[zr.includes(String(e)) ? "failed" : String(e)] || String(e || "—"), Hr = (e) => String(X(e?.operation).key || e?.operation_key || e?.action_key || "");
function Ur(e) {
	let t = {};
	for (let [n, r] of Object.entries(X(e))) {
		let e = zr.includes(n) ? "failed" : n;
		t[e] = (t[e] || 0) + (Z(r) || 0);
	}
	return t;
}
var Wr = (e) => J(e.canonical_target_id || e.target_id || e.id);
function Gr(e) {
	return e == null || e === "" ? null : J(e);
}
function Kr(e) {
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
		let t = [`查询${$(e.query_outcome)}`];
		return e.account_plan_type && t.push(`套餐 ${e.account_plan_type}`), e.confirmed_no_offer ? t.push("本次确认无优惠") : e.plus_offer_kind && e.plus_offer_kind !== "unknown" && t.push(Pr(e.plus_offer_kind)), e.comparison && e.comparison !== "not_comparable" && t.push({
			unchanged: "优惠未变化",
			new_offer: "新增优惠",
			offer_removed: "优惠消失",
			changed: "优惠变化"
		}[String(e.comparison)] || "优惠变化"), Array.isArray(e.countries_requested) && e.countries_requested.length && t.push(`国家项成功 ${Q(e.country_success_count)} / ${e.countries_requested.length}`), t.join(" · ");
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
function qr(e) {
	let t = X(e.result), n = X(t.result || e.result_summary || t), r = X(e.reason || t.reason || e.error || e.error_info), i = X(e.display_snapshot || e.display), a = X(e.execution), o = Er(e.owned_runs)[0] || {}, s = Wr(e), c = Gr(e.account_id || i.account_id || i.id || e.entity_id) || s, l = String(i.email || e.email || `账号 #${c}`), u = String(n.summary || n.message || e.result_label || e.summary_text || Kr(n) || "等待本轮结果"), d = String(r.summary || r.cause_summary || r.label || r.message || e.reason_label || e.reason_code || r.code || ""), f = [r.summary || r.cause_summary || r.message || e.error_message || d, r.display_code || r.code || e.reason_code].filter(Boolean).join("\n"), p = String(e.stage_label || e.current_stage_label || e.stage || "").trim(), m = Object.entries(X(n.capabilities)).map(([e, t]) => `${Dr(e)}：${$(X(t).state || X(t).status)}`).join("\n"), h = e.state || e.outcome || e.status;
	return {
		id: s,
		accountId: c,
		account: l,
		summary: u,
		summaryShort: Jr(n, h, u),
		reason: d,
		reasonShort: d ? de({
			...r,
			code: r.code || e.reason_code
		}) === "执行异常" && [...d].length <= 10 ? d : de({
			...r,
			code: r.code || e.reason_code
		}) : "",
		reasonContent: f,
		stage: p,
		capabilities: m,
		state: $(h),
		stateKey: h,
		taskId: Gr(e.task_id || e.owned_task_id || a.task_id || o.task_id),
		runId: Gr(e.owned_run_id || e.run_id || a.run_id || o.run_id),
		blockerTaskId: Gr(e.blocker_task_id)
	};
}
function Jr(e, t, n) {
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
	let r = $(t);
	return [...r].length <= 10 && r !== "—" ? r : "结果见详情";
}
// src/features/bulk/BulkReceiptRecovery.vue?vue&type=script&setup=true&lang.ts
var Yr = {
	key: 0,
	class: "bulk-notice bulk-recovery",
	"data-bulk-recovery": ""
}, Xr = { role: "status" }, Zr = ["value", "disabled"], Qr = ["value"], $r = ["disabled"], ei = { key: 1 }, ti = /*#__PURE__*/ F(/* @__PURE__ */ n({
	__name: "BulkReceiptRecovery",
	props: {
		pending: {},
		disabled: { type: Boolean },
		recovering: { type: Boolean }
	},
	emits: ["recover"],
	setup(e, { emit: t }) {
		let n = e, r = t, a = O(""), s = T(() => n.pending?.find((e) => e.storageKey === a.value) ?? n.pending?.[0]), c = T(() => {
			let e = s.value?.body, t = X(e?.selection).target_ids ?? X(e?.source).ids;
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
			let n = X(t.source), r = X(t.selection);
			if (e === "/batches") return [
				"创建批次",
				t.name,
				t.selection_id && `名单 #${t.selection_id}`
			].filter(Boolean).join(" · ");
			if (e === "/selections") {
				let e = Array.isArray(n.ids) ? u(n.ids) : n.batch_id ? `批次 #${n.batch_id}` : "按筛选条件";
				return `固定名单 · ${Dr(X(t.operation).key)} · ${e}`;
			}
			let i = e.match(/^\/batches\/(\d+)\/(control|rounds)$/);
			if (!i) return e;
			let a = n.round_id ?? X(t.scope).round_id, o = [`批次 #${i[1]}`, a && `轮次 #${a}`];
			if (i[2] === "control") return [...o, l[String(t.action)] || t.action].filter(Boolean).join(" · ");
			let s = Array.isArray(r.target_ids) ? u(r.target_ids) : "", c = Array.isArray(r.states) ? r.states.map($).join("、") : "", d = Array.isArray(r.reason_codes) ? r.reason_codes.join("、") : "";
			return [
				...o,
				"重跑",
				s,
				c,
				d
			].filter(Boolean).join(" · ");
		}
		return (t, n) => e.pending === null || e.pending.length ? (i(), R("div", Yr, [
			b("span", Xr, x(e.pending === null ? "暂时无法读取待找回的请求。" : `有 ${e.pending.length} 个请求未收到回执，草稿已保留。`), 1),
			e.pending && e.pending.length > 1 ? (i(), R("select", {
				key: 0,
				"aria-label": "待找回的请求",
				value: s.value?.storageKey,
				disabled: e.disabled,
				onChange: n[0] ||= (e) => a.value = e.target.value
			}, [(i(!0), R(g, null, o(e.pending, (e, t) => (i(), R("option", {
				key: e.storageKey,
				value: e.storageKey
			}, x(t + 1) + ". " + x(d(e)), 9, Qr))), 128))], 40, Zr)) : f("", !0),
			b("button", {
				type: "button",
				class: "jobs-tb-btn",
				disabled: e.disabled,
				onClick: n[1] ||= (e) => r("recover", s.value)
			}, x(e.recovering ? "正在找回…" : "找回原请求"), 9, $r),
			e.pending && e.pending.length > 1 && c.value.length > 3 ? (i(), R("details", ei, [b("summary", null, "查看所选请求的完整名单（" + x(c.value.length) + " 个）", 1), b("p", null, x(c.value.map((e) => `#${e}`).join("、")), 1)])) : f("", !0)
		])) : f("", !0);
	}
}), [["__scopeId", "data-v-d28fd697"]]), ni = { class: "bulk-card bulk-create-side" }, ri = { class: "bulk-side-sticky" }, ii = { class: "bulk-side-heading" }, ai = { "data-bulk-create-summary": "" }, oi = {
	class: "bulk-side-big",
	"data-bulk-side-count": "",
	role: "status",
	"aria-live": "polite",
	"aria-atomic": "true"
}, si = {
	class: "bulk-side-hint",
	"data-bulk-create-hint": ""
}, ci = { class: "bulk-side-meta" }, li = { "data-bulk-side-operation": "" }, ui = { "data-bulk-side-scope": "" }, di = { "data-bulk-side-concurrency": "" }, fi = {
	key: 0,
	class: "bulk-side-warning",
	"data-bulk-side-warning": ""
}, pi = {
	key: 1,
	id: "bulkCreateError",
	class: "bulk-error",
	"data-bulk-action-error": "",
	role: "alert"
}, mi = { class: "bulk-side-actions" }, hi = ["disabled"], gi = ["disabled"], _i = /* @__PURE__ */ n({
	__name: "BulkCreateSidePanel",
	props: {
		summary: {},
		count: {},
		hasSource: { type: Boolean },
		hint: {},
		operationLabel: {},
		scopeLabel: {},
		maxConcurrency: {},
		error: {},
		existingBatchId: {},
		pendingReceipts: {},
		disabled: { type: Boolean },
		recovering: { type: Boolean },
		creating: { type: Boolean },
		operationsCount: {}
	},
	emits: [
		"viewExistingBatch",
		"recover",
		"createPaused"
	],
	setup(e, { emit: t }) {
		let n = t;
		return (t, r) => (i(), R("aside", ni, [b("div", ri, [
			b("div", ii, [b("div", null, [r[3] ||= b("span", { class: "bulk-side-kicker" }, "执行摘要", -1), b("strong", ai, x(e.summary), 1)])]),
			b("div", oi, x(e.count == null ? e.hasSource ? "创建时确认" : "匹配中" : `${e.count} 个`), 1),
			b("p", si, x(e.hint), 1),
			b("dl", ci, [
				b("div", null, [r[4] ||= b("dt", null, "操作", -1), b("dd", li, x(e.operationLabel), 1)]),
				b("div", null, [r[5] ||= b("dt", null, "范围", -1), b("dd", ui, x(e.scopeLabel), 1)]),
				b("div", null, [r[6] ||= b("dt", null, "本批并发", -1), b("dd", di, x(e.maxConcurrency), 1)])
			]),
			e.count != null && e.count >= 200 ? (i(), R("p", fi, " 本批将处理 " + x(e.count) + " 个账号。 ", 1)) : f("", !0),
			e.error ? (i(), R("p", pi, x(e.error), 1)) : f("", !0),
			e.existingBatchId ? (i(), R("button", {
				key: 2,
				type: "button",
				class: "bulk-link",
				onClick: r[0] ||= (t) => n("viewExistingBatch", e.existingBatchId)
			}, " 查看批次 #" + x(e.existingBatchId), 1)) : f("", !0),
			l(ti, {
				pending: e.pendingReceipts,
				disabled: e.disabled,
				recovering: e.recovering,
				onRecover: r[1] ||= (e) => n("recover", e)
			}, null, 8, [
				"pending",
				"disabled",
				"recovering"
			]),
			b("div", mi, [b("button", {
				type: "submit",
				class: "jobs-tb-btn jobs-tb-btn--primary",
				"data-bulk-submit": "",
				disabled: e.disabled || e.count === 0 || !e.operationsCount
			}, x(e.creating ? "正在创建批次…" : "创建并执行"), 9, hi), b("button", {
				type: "button",
				class: "jobs-tb-btn",
				"data-bulk-action": "create-paused",
				disabled: e.disabled || e.count === 0 || !e.operationsCount,
				onClick: r[2] ||= (e) => n("createPaused")
			}, x(e.creating ? "正在创建批次…" : "创建并暂停"), 9, gi)]),
			r[7] ||= b("p", { class: "bulk-side-foot" }, "提交时固定账号范围，暂停后可继续原批次", -1)
		])]));
	}
}), vi = {
	key: 0,
	class: "bulk-empty",
	role: "status"
}, yi = ["aria-busy"], bi = { class: "bulk-create-main" }, xi = {
	class: "bulk-card bulk-create-card",
	"data-bulk-account-scope": ""
}, Si = { class: "bulk-step-head" }, Ci = ["disabled"], wi = {
	key: 0,
	class: "bulk-source-banner"
}, Ti = ["disabled"], Ei = { "data-bulk-filters": "" }, Di = {
	class: "bulk-column-filters",
	"aria-label": "账号列筛选"
}, Oi = {
	key: 0,
	class: "bulk-field"
}, ki = [
	"data-query-filter",
	"value",
	"disabled",
	"onInput"
], Ai = ["aria-label"], ji = {
	key: 0,
	class: "bulk-filter-group-title"
}, Mi = {
	key: 0,
	class: "bulk-muted"
}, Ni = {
	class: "bulk-query-chips",
	"data-query-chips": "",
	"aria-label": "已选账号条件"
}, Pi = [
	"data-clear-query",
	"aria-label",
	"disabled",
	"onClick"
], Fi = {
	key: 0,
	class: "bulk-filter-empty"
}, Ii = /*#__PURE__*/ F(/* @__PURE__ */ n({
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
	setup(e, { expose: n }) {
		let r = e, c = Kn(r.deps), { draft: u, loading: p, creating: m, recovering: h, error: _, errorField: v, existingBatchId: S, operations: C, operation: E, concurrencyMax: D, pendingReceipts: k, count: A, scopeLabel: M, summary: P, hint: F, availabilityWarning: I, chips: B, needsRefresh: V } = c, H = O(), U = O(""), W = T(() => m.value || h.value), ee = c.accountFilters.filter((e) => !["email", "date"].includes(e.key));
		function te(e) {
			return e.target.value;
		}
		function re(e, t, n) {
			let r = new Set(ne(u.value.query, e));
			n ? r.add(t) : r.delete(t), c.setQueryField(e, [...r]);
		}
		return d(() => [W.value, !!u.value.source], ([e, t]) => {
			(e || t) && (U.value = "");
		}), d(() => r.seed, (e) => {
			e && c.applySeed(e);
		}, { immediate: !0 }), d(() => r.visible, (e) => {
			c.setVisible(e), e || (U.value = "");
		}, { immediate: !0 }), d(v, async (e) => {
			e && (await t(), Array.from(H.value?.querySelectorAll("[name],[data-query],[data-query-filter]") || []).find((t) => (t.name || t.dataset.query || t.dataset.queryFilter) === e)?.focus({ preventScroll: !0 }));
		}), s(() => {
			r.visible && c.initialize();
		}), n({
			refresh: c.refresh,
			recover: c.recover,
			restoreSelectionRequest: c.restoreSelectionRequest,
			setVisible: c.setVisible,
			needsRefresh: V
		}), (t, n) => L(p) && !L(C).length ? (i(), R("div", vi, "正在读取操作和筛选配置…")) : (i(), R("form", {
			key: 1,
			ref_key: "form",
			ref: H,
			"data-bulk-create-form": "",
			class: "bulk-create-form",
			novalidate: "",
			"aria-busy": W.value,
			onSubmit: n[7] ||= w((e) => L(c).createBatch(), ["prevent"])
		}, [b("div", bi, [
			l(ir, {
				operations: L(C),
				"selected-key": L(u).operation_key,
				disabled: W.value,
				onSelect: L(c).setOperation,
				onBackToList: n[0] ||= (t) => e.deps.callbacks.navigate("list")
			}, null, 8, [
				"operations",
				"selected-key",
				"disabled",
				"onSelect"
			]),
			l(fr, {
				"availability-warning": L(I),
				name: L(u).name,
				"max-concurrency": L(u).max_concurrency,
				"concurrency-max": L(D),
				disabled: W.value,
				"error-field": L(v),
				onUpdateField: L(c).setDraftField
			}, null, 8, [
				"availability-warning",
				"name",
				"max-concurrency",
				"concurrency-max",
				"disabled",
				"error-field",
				"onUpdateField"
			]),
			b("section", xi, [
				b("div", Si, [
					n[8] ||= b("span", { class: "bulk-step-no" }, "3", -1),
					n[9] ||= b("div", null, [b("h3", null, "账号范围"), b("p", { class: "bulk-section-note" }, "与账号列表使用同一套筛选")], -1),
					b("button", {
						type: "button",
						class: "bulk-link",
						"data-bulk-action": "clear-filters",
						disabled: W.value,
						onClick: n[1] ||= (...e) => L(c).clearFilters && L(c).clearFilters(...e)
					}, " 清空条件 ", 8, Ci)
				]),
				L(u).source ? (i(), R("div", wi, [b("span", null, x(L(u).source.kind === "ids" ? "使用已选账号" : `沿用批次 #${L(u).source.batch_id} 的账号名单`), 1), b("button", {
					type: "button",
					class: "bulk-link",
					"data-bulk-action": "use-query",
					disabled: W.value,
					onClick: n[2] ||= (...e) => L(c).clearFilters && L(c).clearFilters(...e)
				}, " 改为按条件筛选 ", 8, Ti)])) : f("", !0),
				j(b("div", Ei, [
					l(wr, {
						query: L(u).query,
						disabled: W.value,
						"open-filter": U.value,
						"onUpdate:openFilter": n[3] ||= (e) => U.value = e,
						onQueryField: L(c).setQueryField
					}, null, 8, [
						"query",
						"disabled",
						"open-filter",
						"onQueryField"
					]),
					b("div", Di, [(i(!0), R(g, null, o(L(ee), (e) => (i(), y(Xn, {
						key: e.key,
						field: e.key,
						label: e.label,
						current: U.value,
						"onUpdate:current": n[4] ||= (e) => U.value = e,
						disabled: W.value,
						count: L(ne)(L(u).query, e.key).length,
						active: e.kind === "text" && !!L(ie)(L(u).query, e.key)
					}, {
						default: a(() => [e.kind === "text" ? (i(), R("label", Oi, [z(x(e.label) + " ", 1), b("input", {
							"data-query-filter": e.key,
							value: L(ie)(L(u).query, e.key),
							inputmode: "numeric",
							placeholder: "输入账号 ID",
							disabled: W.value,
							onInput: (t) => L(c).setQueryField(e.key, te(t))
						}, null, 40, ki)])) : (i(), R("div", {
							key: 1,
							class: "list-filter-options",
							role: "group",
							"aria-label": e.label
						}, [(i(!0), R(g, null, o(L(c).filterOptionGroups(e.key), (t) => (i(), R(g, { key: t.key }, [t.label ? (i(), R("p", ji, x(t.label), 1)) : f("", !0), (i(!0), R(g, null, o(t.options, (t) => (i(), y(le, {
							key: t.value,
							"query-key": e.key,
							value: t.value,
							label: t.label || t.value,
							checked: L(ne)(L(u).query, e.key).includes(t.value),
							disabled: W.value,
							count: e.key === "promotion" ? t.count : void 0,
							onChange: (n) => re(e.key, t.value, n)
						}, null, 8, [
							"query-key",
							"value",
							"label",
							"checked",
							"disabled",
							"count",
							"onChange"
						]))), 128))], 64))), 128)), L(c).filterOptions(e.key).length ? f("", !0) : (i(), R("span", Mi, "暂无可用选项"))], 8, Ai))]),
						_: 2
					}, 1032, [
						"field",
						"label",
						"current",
						"disabled",
						"count",
						"active"
					]))), 128))]),
					b("div", Ni, [(i(!0), R(g, null, o(L(B), (e) => (i(), R("button", {
						key: e.key,
						type: "button",
						class: "bulk-filter-chip",
						"data-clear-query": e.key,
						"aria-label": e.removeLabel,
						disabled: W.value,
						onClick: (t) => L(c).clearFilter(e.key)
					}, [z(x(e.label), 1), n[10] ||= b("span", { "aria-hidden": "true" }, "×", -1)], 8, Pi))), 128)), !L(B).length && !L(u).requiresScopeReview ? (i(), R("span", Fi, "全部未归档账号")) : f("", !0)])
				], 512), [[N, !L(u).source]])
			])
		]), l(_i, {
			summary: L(P),
			count: L(A),
			"has-source": !!L(u).source,
			hint: L(F),
			"operation-label": L(E)?.label || L(u).operation_key,
			"scope-label": L(M),
			"max-concurrency": L(u).max_concurrency,
			error: L(_),
			"existing-batch-id": L(S),
			"pending-receipts": L(k),
			disabled: W.value,
			recovering: L(h),
			creating: L(m),
			"operations-count": L(C).length,
			onViewExistingBatch: n[5] ||= (t) => e.deps.callbacks.navigate("detail", { batch_id: t }),
			onRecover: L(c).recover,
			onCreatePaused: n[6] ||= (e) => L(c).createBatch(!0)
		}, null, 8, [
			"summary",
			"count",
			"has-source",
			"hint",
			"operation-label",
			"scope-label",
			"max-concurrency",
			"error",
			"existing-batch-id",
			"pending-receipts",
			"disabled",
			"recovering",
			"creating",
			"operations-count",
			"onRecover"
		])], 40, yi));
	}
}), [["__scopeId", "data-v-3834aedb"]]), Li = [
	"detail",
	"targets",
	"report",
	"rounds"
];
function Ri(e) {
	let t = !1, n = new Map(Li.map((e) => [e, te()]));
	function r(e) {
		let t = n.get(e);
		return t || (t = te(), n.set(e, t)), t;
	}
	function i(e) {
		let n = r(e), i = n.start();
		return t && n.cancel(), i;
	}
	function a(e, n) {
		return !t && r(e).isCurrent(n.generation) && !n.signal.aborted;
	}
	function o(...t) {
		for (let n of t) r(n).cancel(), e(n);
	}
	function s() {
		t = !0, o(...Li);
	}
	return {
		isDisposed: () => t,
		begin: i,
		valid: a,
		abort: o,
		dispose: s
	};
}
// src/api/bulkDetail.ts
function zi(e) {
	return `/batches/${J(e)}`;
}
function Bi(e) {
	let t = new URLSearchParams({ view: e ? "round" : "current" });
	return e && t.set("round_id", J(e)), t;
}
function Vi(e, t, n) {
	return e.request(`${zi(t.batchId)}?${Bi(t.roundId)}`, { signal: n });
}
function Hi(e, t, n) {
	let r = Bi(t.roundId);
	return r.set("page_size", "50"), t.cursor && r.set("cursor", t.cursor), t.resultState && r.set("state[]", t.resultState), e.request(`${zi(t.batchId)}/targets?${r}`, { signal: n });
}
function Ui(e, t, n) {
	return e.request(`${zi(t.batchId)}/report?${Bi(t.roundId)}`, { signal: n });
}
function Wi(e, t, n, r) {
	let i = new URLSearchParams({
		page_size: "20",
		cursor: n
	});
	return e.request(`${zi(t)}/rounds?${i}`, { signal: r });
}
// src/features/bulk/bulkDetailTypes.ts
var Gi = [
	"failed",
	"partial_success",
	"not_executed",
	"cancelled"
];
function Ki(e) {
	return e instanceof Error ? e.message : String(e);
}
// src/features/bulk/useBulkDetailReport.ts
function qi(e) {
	let { deps: t, navigation: n, visible: r, detail: i, report: a, reportOpen: o, reportLoading: s, reportError: c, ended: l, controlRevision: u, hasReport: d, requests: f } = e, p = 0, m, h = null, g = "";
	function _() {
		h = null, g = "";
	}
	function v() {
		a.value = null, p = 0, m = void 0, c.value = "", s.value = !1;
	}
	function y(_ = !1, v = !_ && !!a.value) {
		if (!r.value || n.value.view !== "detail" || !o.value || !d.value) return Promise.resolve();
		let b = e.scopeKey();
		if (h && g === b) return v || (s.value = !0), h;
		let x = l.value || X(i.value?.selected_round).state === "completed", S = x && a.value?.phase === "completed" && a.value.summary_revision === i.value?.summary_revision && m === u.value;
		if (!_ && (S || !x && (a.value || c.value) && t.now() - p < 1e4)) return Promise.resolve();
		let C = f.begin("report"), w = u.value, T = i.value?.summary_revision;
		s.value = !v || !a.value;
		let E = !1, D = {}, O = (async () => {
			try {
				let { batch_id: e, round_id: r } = n.value, o = await Ui(t.api, {
					batchId: e,
					roundId: r
				}, C.signal);
				if (!f.valid("report", C)) return;
				a.value = o, c.value = "", m = w, E = (l.value || X(i.value?.selected_round).state === "completed") && (T !== i.value?.summary_revision || w !== u.value);
			} catch (e) {
				f.valid("report", C) && (c.value = Ki(e));
			} finally {
				f.valid("report", C) && (s.value = !1, p = t.now()), C.finish();
			}
			E && (h === D.promise && (h = null, g = ""), y(!1, !0));
		})().finally(() => {
			h === O && (h = null, g = "");
		});
		return D.promise = O, h = O, g = b, O;
	}
	function b() {
		return !r.value || n.value.view !== "detail" || !d.value ? Promise.resolve() : (o.value = !0, y(!!c.value));
	}
	function x() {
		o.value = !1, f.abort("report"), s.value = !1;
	}
	return {
		clearPending: _,
		resetState: v,
		refreshReport: y,
		openReport: b,
		closeReport: x
	};
}
// src/features/bulk/useBulkDetailReads.ts
function Ji(e) {
	let { deps: t, navigation: n, visible: r, detail: i, targets: a, report: o, rounds: s, roundsCursor: c, pendingRound: l, loading: u, targetsLoading: d, roundsLoading: f, error: p, targetError: m, requests: h } = e, g = !1, _ = null, v = "", y = null, b = "";
	function x(e) {
		e === "detail" && (_ = null, v = ""), e === "targets" && (y = null, b = "");
	}
	function S() {
		i.value = null, a.value = null, s.value = [], c.value = null, g = !1, p.value = "", m.value = "", u.value = !1, d.value = !1, f.value = !1, l.value = null;
	}
	function C(e) {
		let t = new Map(s.value.map((e) => [J(e.id), e]));
		if (Array.isArray(e)) for (let n of e) {
			let e = X(n);
			t.set(J(e.id), e);
		}
		s.value = [...t.values()].sort((e, t) => Number(t.round_no) - Number(e.round_no));
	}
	function w(i = !1) {
		if (!r.value || n.value.view !== "detail") return Promise.resolve();
		let o = e.navigationKey();
		if (y && b === o) return i || (d.value = !0), y;
		let s = h.begin("targets");
		d.value = !i || !a.value, i || (m.value = "");
		let c = (async () => {
			try {
				let { batch_id: e, round_id: r, cursor: i, result_state: o } = n.value, c = await Hi(t.api, {
					batchId: e,
					roundId: r,
					cursor: i,
					resultState: o
				}, s.signal);
				if (h.valid("targets", s)) {
					m.value = "";
					for (let e of c.items) Wr(e);
					a.value = c;
				}
			} catch (e) {
				h.valid("targets", s) && (m.value = Ki(e));
			} finally {
				h.valid("targets", s) && (d.value = !1), s.finish();
			}
		})();
		return y = c, b = o, c.finally(() => {
			y === c && (y = null, b = "");
		});
	}
	async function T(d = !1) {
		if (h.isDisposed() || !r.value || n.value.view !== "detail" || !n.value.batch_id) return;
		let f = d || !i.value, m = h.begin("detail");
		u.value = f, d && (p.value = "");
		try {
			let { batch_id: r, round_id: u } = n.value, f = await Vi(t.api, {
				batchId: r,
				roundId: u
			}, m.signal);
			if (!h.valid("detail", m)) return;
			p.value = "";
			let _ = i.value?.summary_revision;
			if (i.value = f, C(f.rounds_head), f.selected_round && C([f.selected_round]), g || (c.value = typeof f.rounds_next_cursor == "string" ? f.rounds_next_cursor : null), l.value) {
				let e = s.value.find((e) => e.id === l.value);
				if (e && e.state !== "preparing") {
					if (l.value = null, e.state === "failed") {
						let n = e.preparation_error_code;
						t.callbacks.notify(`重跑名单准备失败${n ? `（${n}）` : ""}。`);
					} else e.completion_reason === "cancelled_before_freeze" ? t.callbacks.notify("重跑准备已取消，当前结果归属不变。") : t.callbacks.notify("重跑名单已固定，可以切换查看新轮次。");
				}
			}
			e.refreshReport(d, !d && !!o.value), (d || !a.value || _ !== f.summary_revision) && await w(!d);
		} catch (e) {
			h.valid("detail", m) && (p.value = Ki(e));
		} finally {
			h.valid("detail", m) && (u.value = !1), m.finish();
		}
	}
	function E(t = !1) {
		if (h.isDisposed() || !r.value || n.value.view !== "detail" || !n.value.batch_id) return Promise.resolve();
		let a = t || !i.value;
		if (_ && v === e.scopeKey()) return a && (u.value = !0), _;
		v = e.scopeKey();
		let o = T(t).finally(() => {
			_ === o && (_ = null, v = "");
		});
		return _ = o, o;
	}
	async function D() {
		if (!r.value || n.value.view !== "detail" || !c.value || f.value) return;
		let e = h.begin("rounds");
		f.value = !0;
		try {
			let r = await Wi(t.api, n.value.batch_id, c.value, e.signal);
			h.valid("rounds", e) && (C(r.items), c.value = r.page.has_more && r.page.next_cursor || null, g = !0);
		} catch (n) {
			if (h.valid("rounds", e)) {
				let e = Ki(n);
				t.callbacks.notify(/失败|错误/.test(e) ? e : `加载更多轮次失败：${e}`);
			}
		} finally {
			h.valid("rounds", e) && (f.value = !1), e.finish();
		}
	}
	return {
		clearPending: x,
		resetScopeReads: S,
		loadTargets: w,
		refresh: E,
		moreRounds: D
	};
}
// src/features/bulk/useBulkDetailActions.ts
function Yi(e) {
	let { deps: t, navigation: n, visible: r, detail: i, targets: a, selected: o, previousCursors: s, pendingRound: c, targetsLoading: l, writing: u, confirmation: d, counts: f, controlState: p, ended: m, paused: h, requests: g } = e, _ = T(() => s.value.length > 0), v = T(() => a.value?.page?.has_more && a.value.page.next_cursor || null);
	function y(e) {
		return !i.value || u.value || d.value || m.value || p.value.pending ? !0 : e === "pause" ? h.value : e === "resume" ? !h.value : X(i.value.capabilities || X(i.value.operation).capabilities)[e] === !1;
	}
	function b(e, r = !1) {
		r || (s.value = []), n.value = {
			...n.value,
			...e
		}, t.callbacks.updateNavigation(e);
	}
	async function x() {
		v.value && !l.value && (s.value.push(n.value.cursor || ""), b({ cursor: v.value }, !0));
	}
	async function S() {
		_.value && !l.value && b({ cursor: s.value.pop() || "" }, !0);
	}
	async function C() {
		b({ cursor: "" });
	}
	async function w(e) {
		b({
			result_state: e,
			cursor: ""
		});
	}
	async function E(e) {
		b({
			round_id: e === "current" ? "" : J(e),
			cursor: ""
		});
	}
	function D(e, t) {
		let n = new Set(o.value);
		t ? n.add(J(e)) : n.delete(e), o.value = n;
	}
	function O(e) {
		for (let t of a.value?.items || []) D(Wr(t), e);
	}
	function k() {
		o.value = /* @__PURE__ */ new Set();
	}
	function A(e) {
		return (e === "unsuccessful" ? Gi : [e]).reduce((e, t) => e + (f.value[t] || 0), 0);
	}
	function j() {
		d.value = null;
	}
	async function M(i) {
		if (!(u.value || g.isDisposed() || !r.value || n.value.view !== "detail" || i.navigationKey !== e.navigationKey())) {
			u.value = !0, d.value = null;
			try {
				let n = await t.intents.submit(i.intentScope, i.path, i.body);
				if (t.callbacks.notify(i.kind === "retry" ? "重跑已受理，正在按固定时点的结果准备新轮次。" : "控制请求已受理，正在读取批次最新状态。"), g.isDisposed() || i.navigationKey !== e.navigationKey()) return;
				i.kind === "retry" && (c.value = J(n.round_id || n.id), k()), await e.refresh(!0);
			} catch (n) {
				if (!g.isDisposed() && i.navigationKey === e.navigationKey()) {
					let r = Ki(n);
					t.callbacks.notify(/失败|错误/.test(r) ? r : `${i.kind === "retry" ? "重跑失败" : "操作失败"}：${r}`);
					let a = X(n).code;
					["control_revision_conflict", "control_revision_changed"].includes(String(a)) && await e.refresh(!0);
				}
			} finally {
				u.value = !1;
			}
		}
	}
	async function N() {
		let e = d.value;
		e && await M(e);
	}
	async function P(t) {
		if (!i.value || u.value || d.value) return;
		let r = t === "selected";
		if (!r && t !== "unsuccessful" && !Gi.includes(t)) return;
		let a = r ? [...o.value] : [], s = r ? a.length : A(t);
		if (!s) return;
		let c = J(n.value.batch_id), l = n.value.round_id ? J(n.value.round_id) : null, f = {
			title: "确认重跑",
			description: `将在当前批次下新建一轮，重跑 ${s} 个账号；不会覆盖历史轮次。`,
			label: `重跑 ${s} 个`,
			count: s,
			scopeLabel: l ? "当前轮" : "当前结果",
			path: `/batches/${c}/rounds`,
			intentScope: `retry:${c}`,
			navigationKey: e.navigationKey(),
			kind: "retry",
			body: {
				source: {
					view: l ? "round" : "current",
					round_id: l,
					observed_summary_revision: i.value.summary_revision,
					observed_target_count: s
				},
				selection: r ? {
					kind: "targets",
					target_ids: a
				} : {
					kind: "result_filter",
					states: t === "unsuccessful" ? [...Gi] : [t]
				},
				retry_mode: "automatic"
			}
		};
		s >= 10 || t === "unsuccessful" ? d.value = f : await M(f);
	}
	async function F(t) {
		if (![
			"pause",
			"resume",
			"cancel_not_started",
			"request_stop"
		].includes(t) || y(t)) return;
		let r = ["pause", "resume"].includes(t), a = t === "request_stop", o = J(n.value.batch_id), s = n.value.round_id ? J(n.value.round_id) : null, c = (a ? ["running", "waiting"] : [
			"pending_submit",
			"waiting_account",
			"queued",
			"waiting"
		]).reduce((e, t) => e + (f.value[t] || 0), 0), l = {
			title: a ? "停止正在执行" : "取消排队账号",
			description: a ? "已开始执行的账号会收到协作停止请求，正在收尾的步骤会完成，不会立即强制中断。" : "尚未开始的目标会取消；已开始账号链的必要步骤会继续收尾。",
			label: a ? "停止执行" : "取消排队",
			count: c,
			scopeLabel: !r && s ? "当前轮" : "整个批次",
			path: `/batches/${o}/control`,
			intentScope: `control:${o}:${t}`,
			navigationKey: e.navigationKey(),
			kind: "control",
			body: {
				action: t,
				expected_control_revision: p.value.revision ?? i.value?.control_revision,
				scope: !r && s ? {
					kind: "round",
					round_id: s
				} : { kind: "batch" }
			}
		};
		r ? await M(l) : d.value = l;
	}
	function I(e) {
		if (!i.value) return;
		let r = X(i.value.selection_summary).query || i.value.query_spec || X(i.value.selection).query_spec;
		(e || r) && t.callbacks.copyBatch?.(r || {}, e ? {
			kind: "batch_targets",
			batch_id: J(n.value.batch_id),
			selection: { kind: "all" }
		} : null, Hr(i.value));
	}
	return {
		hasPrevious: _,
		nextCursor: v,
		controlDisabled: y,
		next: x,
		previous: S,
		first: C,
		setFilter: w,
		setRound: E,
		toggleTarget: D,
		selectPage: O,
		clearSelection: k,
		retryCount: A,
		retry: P,
		control: F,
		confirm: N,
		cancelConfirmation: j,
		copyBatch: I
	};
}
// src/features/bulk/useBulkDetail.ts
function Xi(t, n, r = t().view === "detail") {
	let i = O({ ...t() }), a = O(r), o = m(null), s = m(null), c = m(null), l = m([]), u = O(null), f = O(/* @__PURE__ */ new Set()), p = O([]), h = O(null), g = O(!1), _ = O(!1), v = O(!1), y = O(!1), b = O(!1), x = O(!1), S = O(""), C = O(""), w = O(""), E = m(null), D = () => `${i.value.batch_id || ""}:${i.value.round_id || ""}`, k = () => `${D()}:${i.value.result_state || ""}`, A = () => `${k()}:${i.value.cursor || ""}`, j = T(() => Ur(o.value?.summary || o.value?.counts)), M = T(() => X(o.value?.control)), N = T(() => M.value.revision ?? o.value?.control_revision), P = T(() => ["ended", "completed"].includes(String(M.value.state || o.value?.control_state))), F = T(() => !!(M.value.paused || o.value?.is_paused)), I = T(() => a.value && i.value.view === "detail" && (!P.value || !!h.value || !!M.value.pending)), L = T(() => Object.hasOwn(Tr, Hr(o.value))), R = {}, z = Ri((e) => {
		R.reads?.clearPending(e), e === "report" && R.report?.clearPending();
	}), B = qi({
		deps: n,
		navigation: i,
		visible: a,
		detail: o,
		report: c,
		reportOpen: g,
		reportLoading: y,
		reportError: w,
		ended: P,
		controlRevision: N,
		hasReport: L,
		scopeKey: D,
		requests: z
	});
	R.report = B;
	let V = Ji({
		deps: n,
		navigation: i,
		visible: a,
		detail: o,
		targets: s,
		report: c,
		rounds: l,
		roundsCursor: u,
		pendingRound: h,
		loading: _,
		targetsLoading: v,
		roundsLoading: b,
		error: S,
		targetError: C,
		scopeKey: D,
		navigationKey: A,
		requests: z,
		refreshReport: B.refreshReport
	});
	R.reads = V;
	let H = Yi({
		deps: n,
		navigation: i,
		visible: a,
		detail: o,
		targets: s,
		selected: f,
		previousCursors: p,
		pendingRound: h,
		targetsLoading: v,
		writing: x,
		confirmation: E,
		counts: j,
		controlState: M,
		ended: P,
		paused: F,
		navigationKey: A,
		requests: z,
		refresh: V.refresh
	});
	function U(e) {
		a.value = e, e || (z.abort("detail", "targets", "report", "rounds"), _.value = !1, v.value = !1, y.value = !1, b.value = !1, E.value = null);
	}
	return d(t, (e) => {
		JSON.stringify(e) !== JSON.stringify(i.value) && (p.value = [], i.value = { ...e });
	}, {
		deep: !0,
		flush: "sync"
	}), d(() => i.value.view, (e) => {
		e !== "detail" && (B.closeReport(), U(!1));
	}, { flush: "sync" }), d(() => [
		D(),
		k(),
		i.value.cursor || "",
		i.value.batch_id
	], (e, t) => {
		E.value = null, !t || e[0] !== t[0] ? (e[3] !== t?.[3] && (g.value = !1), z.abort("detail", "targets", "report", "rounds"), V.resetScopeReads(), B.resetState(), H.clearSelection(), p.value = [], V.refresh()) : (e[1] !== t[1] && (H.clearSelection(), p.value = []), s.value = null, V.loadTargets());
	}, {
		immediate: !0,
		flush: "sync"
	}), e(() => {
		z.dispose(), E.value = null;
	}), {
		navigation: i,
		detail: o,
		targets: s,
		report: c,
		reportOpen: g,
		rounds: l,
		roundsCursor: u,
		selected: f,
		pendingRound: h,
		loading: _,
		targetsLoading: v,
		reportLoading: y,
		roundsLoading: b,
		writing: x,
		error: S,
		targetError: C,
		reportError: w,
		confirmation: E,
		counts: j,
		ended: P,
		paused: F,
		needsPolling: I,
		hasReport: L,
		hasPrevious: H.hasPrevious,
		nextCursor: H.nextCursor,
		controlDisabled: H.controlDisabled,
		refresh: V.refresh,
		loadTargets: V.loadTargets,
		openReport: B.openReport,
		closeReport: B.closeReport,
		refreshReport: B.refreshReport,
		moreRounds: V.moreRounds,
		next: H.next,
		previous: H.previous,
		first: H.first,
		setFilter: H.setFilter,
		setRound: H.setRound,
		toggleTarget: H.toggleTarget,
		selectPage: H.selectPage,
		clearSelection: H.clearSelection,
		retryCount: H.retryCount,
		retry: H.retry,
		control: H.control,
		confirm: H.confirm,
		cancelConfirmation: H.cancelConfirmation,
		copyBatch: H.copyBatch,
		setVisible: U
	};
}
// src/features/bulk/BulkTargetDetailDialog.vue?vue&type=script&setup=true&lang.ts
var Zi = {
	key: 0,
	class: "bulk-vue-result-details"
}, Qi = /* @__PURE__ */ n({
	__name: "BulkTargetDetailDialog",
	props: {
		open: { type: Boolean },
		row: {},
		trigger: {}
	},
	emits: [
		"update:open",
		"close",
		"clearTrigger"
	],
	setup(e, { emit: t }) {
		let n = e, r = t;
		function o(e) {
			e.preventDefault();
			let t = n.trigger;
			if (r("clearTrigger"), !t?.isConnected || t.hasAttribute("disabled") || t.closest("[hidden],[inert]")) return;
			let i = t;
			for (; i;) {
				if (getComputedStyle(i).display === "none" || getComputedStyle(i).visibility === "hidden") return;
				i = i.parentElement;
			}
			t.focus({ preventScroll: !0 });
		}
		return (t, n) => (i(), y(L(ke), {
			open: e.open,
			"onUpdate:open": n[1] ||= (e) => r("update:open", e)
		}, {
			default: a(() => [l(L(He), null, {
				default: a(() => [l(L(Ve), { class: "bulk-vue-overlay" }), l(L(Re), {
					class: "bulk-vue-dialog",
					onEscapeKeyDown: n[0] ||= (e) => {
						e.preventDefault(), r("close");
					},
					onCloseAutoFocus: o
				}, {
					default: a(() => [
						l(L(Ue), null, {
							default: a(() => [...n[2] ||= [z("账号执行详情", -1)]]),
							_: 1
						}),
						l(L(ze), null, {
							default: a(() => [z(x(e.row?.account) + " · 账号 #" + x(e.row?.accountId), 1)]),
							_: 1
						}),
						e.row ? (i(), R("dl", Zi, [
							n[5] ||= b("dt", null, "结果 / 阶段", -1),
							b("dd", null, x(e.row.state) + " · " + x(e.row.stage || "—"), 1),
							n[6] ||= b("dt", null, "结果摘要", -1),
							b("dd", null, x(e.row.summary), 1),
							e.row.capabilities ? (i(), R(g, { key: 0 }, [n[3] ||= b("dt", null, "能力结果", -1), b("dd", null, x(e.row.capabilities), 1)], 64)) : f("", !0),
							n[7] ||= b("dt", null, "错误分类 / 错误码", -1),
							b("dd", null, x(e.row.reasonContent || "—"), 1),
							n[8] ||= b("dt", null, "所属执行", -1),
							b("dd", null, x(e.row.taskId ? "任务 #" + e.row.taskId : "尚未创建执行") + x(e.row.runId ? " · 运行 #" + e.row.runId : ""), 1),
							e.row.blockerTaskId ? (i(), R(g, { key: 1 }, [n[4] ||= b("dt", null, "占用任务（其他执行）", -1), b("dd", null, "#" + x(e.row.blockerTaskId), 1)], 64)) : f("", !0)
						])) : f("", !0),
						l(L(Ae), {
							class: "jobs-tb-btn",
							"data-close-detail": ""
						}, {
							default: a(() => [...n[9] ||= [z("关闭", -1)]]),
							_: 1
						})
					]),
					_: 1
				})]),
				_: 1
			})]),
			_: 1
		}, 8, ["open"]));
	}
}), $i = ["aria-busy"], ea = {
	key: 0,
	class: "ui-list-feedback is-error bulk-error",
	role: "alert"
}, ta = {
	class: "ui-table-scroll bulk-target-scroll",
	role: "region",
	"aria-label": "账号明细内容",
	tabindex: "0"
}, na = { class: "ui-table ui-table--sticky-end bulk-table bulk-target-table" }, ra = { class: "ui-col-check" }, ia = [
	"disabled",
	"checked",
	"indeterminate"
], aa = { class: "list-filter-options bulk-target-filter" }, oa = { class: "list-filter-actions" }, sa = ["disabled"], ca = ["data-bulk-row-target"], la = {
	class: "ui-col-check bulk-target-check",
	"data-label": "选择"
}, ua = [
	"data-bulk-target",
	"aria-label",
	"checked",
	"onChange"
], da = {
	class: "bulk-target-id",
	"data-label": "ID"
}, fa = ["aria-label", "onClick"], pa = {
	class: "bulk-target-account",
	"data-label": "账号"
}, ma = ["title", "onClick"], ha = {
	class: "bulk-target-state",
	"data-label": "结果 / 阶段"
}, ga = { class: "bulk-target-status-line" }, _a = ["onClick"], va = {
	class: "bulk-target-summary",
	"data-label": "结果摘要"
}, ya = [
	"title",
	"aria-label",
	"onClick"
], ba = {
	class: "bulk-target-reason",
	"data-label": "错误分类"
}, xa = ["title", "onClick"], Sa = {
	class: "bulk-target-actions",
	"data-label": "操作"
}, Ca = { class: "bulk-target-action-line" }, wa = ["onClick"], Ta = { key: 1 }, Ea = ["onClick"], Da = /* @__PURE__ */ n({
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
		let r = e, c = n, u = O(null), p = m(r.items), h = T(() => p.value.map(qr)), _ = T(() => h.value.filter((e) => r.selected.has(e.id)).length), C = O(!1), w = T(() => [.../* @__PURE__ */ new Set([...r.resultStates, ...r.resultState ? [r.resultState] : []])]);
		function E(e) {
			C.value = !1, c("filter", e);
		}
		function D() {
			let e = window.getSelection();
			return !!(e?.toString() && e.anchorNode && u.value?.contains(e.anchorNode));
		}
		function k() {
			D() || (p.value = r.items);
		}
		d(() => r.items, (e) => {
			D() && e.length || (p.value = e);
		}), d(() => r.scope, () => {
			p.value = r.items;
		}), s(() => document.addEventListener("selectionchange", k)), S(() => document.removeEventListener("selectionchange", k));
		let A = O(!1), j = m(null), M = m(null);
		function N(e, t) {
			j.value = { ...e }, M.value = t.currentTarget, A.value = !0;
		}
		function P() {
			A.value = !1, C.value = !1;
		}
		function F(e) {
			return e.target.checked;
		}
		function I(e, t = null) {
			r.openTask(e, t);
		}
		return t({ close: P }), (t, n) => (i(), R(g, null, [b("div", {
			ref_key: "host",
			ref: u,
			class: "bulk-targets",
			"aria-busy": e.loading
		}, [e.error ? (i(), R("div", ea, [z(x(e.error) + " ", 1), b("button", {
			type: "button",
			class: "ui-link",
			onClick: n[0] ||= (e) => c("retry")
		}, "重试读取明细")])) : f("", !0), b("div", ta, [b("table", na, [b("thead", null, [b("tr", null, [
			b("th", ra, [b("input", {
				type: "checkbox",
				"data-select-page": "",
				"aria-label": "选择当前页目标",
				disabled: !h.value.length,
				checked: h.value.length > 0 && _.value === h.value.length,
				indeterminate: _.value > 0 && _.value < h.value.length,
				onChange: n[1] ||= (e) => c("selectPage", F(e))
			}, null, 40, ia)]),
			n[8] ||= b("th", null, "ID", -1),
			n[9] ||= b("th", null, "账号", -1),
			b("th", null, [e.resultStates.length ? (i(), y(U, {
				key: 0,
				label: "结果状态",
				"trigger-label": "结果 / 阶段",
				active: !!e.resultState,
				summary: L($)(e.resultState),
				open: C.value,
				"onUpdate:open": n[4] ||= (e) => C.value = e
			}, {
				default: a(() => [b("fieldset", aa, [
					n[7] ||= b("legend", { class: "ui-sr-only" }, "结果状态", -1),
					l(ee, {
						name: "bulk-target-state",
						value: "",
						label: "全部",
						count: L(Q)(e.resultTotal),
						checked: !e.resultState,
						onChange: E
					}, null, 8, ["count", "checked"]),
					(i(!0), R(g, null, o(w.value, (t) => (i(), y(ee, {
						key: t,
						name: "bulk-target-state",
						value: t,
						label: L($)(t),
						count: e.resultCounts[t] || 0,
						checked: e.resultState === t,
						onChange: E
					}, null, 8, [
						"value",
						"label",
						"count",
						"checked"
					]))), 128))
				]), b("div", oa, [b("button", {
					type: "button",
					disabled: !e.resultState,
					onClick: n[2] ||= (e) => E("")
				}, "清除此列", 8, sa), b("button", {
					type: "button",
					class: "list-filter-primary",
					onClick: n[3] ||= (e) => C.value = !1
				}, "完成")])]),
				_: 1
			}, 8, [
				"active",
				"summary",
				"open"
			])) : (i(), R(g, { key: 1 }, [z("结果 / 阶段")], 64))]),
			n[10] ||= b("th", null, "结果摘要", -1),
			n[11] ||= b("th", null, "错误分类", -1),
			n[12] ||= b("th", null, "操作", -1)
		])]), b("tbody", null, [(i(!0), R(g, null, o(h.value, (t) => (i(), R("tr", {
			key: t.id,
			"data-bulk-row-target": t.id
		}, [
			b("td", la, [b("input", {
				type: "checkbox",
				"data-bulk-target": t.id,
				"aria-label": "选择账号 " + t.account,
				checked: e.selected.has(t.id),
				onChange: (e) => c("toggle", t.id, F(e))
			}, null, 40, ua)]),
			b("td", da, [b("button", {
				type: "button",
				class: "bulk-cell-detail",
				"aria-label": "查看完整账号 ID：" + t.accountId,
				onClick: (e) => N(t, e)
			}, " #" + x(t.accountId), 9, fa)]),
			b("td", pa, [b("button", {
				type: "button",
				class: "bulk-cell-detail",
				title: t.account,
				onClick: (e) => N(t, e)
			}, x(t.account), 9, ma)]),
			b("td", ha, [b("div", ga, [b("span", { class: v(["ui-badge bulk-badge", `ui-badge--${L(Vr)(t.stateKey)}`]) }, x(t.state), 3), t.stage && !["—", "-"].includes(t.stage) ? (i(), R("button", {
				key: 0,
				type: "button",
				class: "bulk-cell-detail bulk-target-stage",
				onClick: (e) => N(t, e)
			}, x(t.stage), 9, _a)) : f("", !0)])]),
			b("td", va, [l(H, {
				text: t.summaryShort,
				title: t.summary
			}, {
				default: a(() => [b("button", {
					type: "button",
					class: "bulk-cell-detail",
					"data-result-detail": "",
					title: t.summary,
					"aria-label": "查看完整结果摘要：" + t.summary,
					onClick: (e) => N(t, e)
				}, x(t.summaryShort), 9, ya)]),
				_: 2
			}, 1032, ["text", "title"])]),
			b("td", ba, [t.reason ? (i(), y(H, {
				key: 0,
				text: t.reasonShort,
				title: t.reason
			}, {
				default: a(() => [b("button", {
					type: "button",
					class: "bulk-cell-detail",
					title: t.reason,
					onClick: (e) => N(t, e)
				}, x(t.reasonShort), 9, xa)]),
				_: 2
			}, 1032, ["text", "title"])) : (i(), R(g, { key: 1 }, [z("—")], 64))]),
			b("td", Sa, [b("div", Ca, [t.taskId ? (i(), R("button", {
				key: 0,
				type: "button",
				class: "ui-link",
				"data-owned-task": "",
				onClick: (e) => I(t.taskId, t.runId)
			}, " 查看执行", 8, wa)) : (i(), R("span", Ta, "尚未创建执行")), t.blockerTaskId ? (i(), R("button", {
				key: 2,
				type: "button",
				class: "ui-link",
				"data-blocker-task": "",
				title: "查看占用任务（其他执行）",
				onClick: (e) => I(t.blockerTaskId)
			}, " 查看占用 ", 8, Ea)) : f("", !0)])])
		], 8, ca))), 128)), h.value.length ? f("", !0) : (i(), y(B, {
			key: 0,
			colspan: 7,
			loading: e.loading,
			"loading-title": "正在读取账号明细…",
			title: "当前条件下没有目标",
			text: "更改结果筛选不会改变本批固定名单。"
		}, null, 8, ["loading"]))])])])], 8, $i), l(Qi, {
			open: A.value,
			"onUpdate:open": n[5] ||= (e) => A.value = e,
			row: j.value,
			trigger: M.value,
			onClose: P,
			onClearTrigger: n[6] ||= (e) => M.value = null
		}, null, 8, [
			"open",
			"row",
			"trigger"
		])], 64));
	}
}), Oa = {
	key: 0,
	class: "bulk-business-groups"
}, ka = { class: "bulk-business-heading" }, Aa = { class: "bulk-business-metrics" }, ja = {
	key: 1,
	class: "bulk-report-empty"
}, Ma = /* @__PURE__ */ n({
	__name: "BulkBusinessStats",
	props: {
		metrics: {},
		groups: {}
	},
	setup(e) {
		let t = e, n = T(() => t.groups ?? Lr(t.metrics));
		return (e, t) => n.value.length ? (i(), R("div", Oa, [(i(!0), R(g, null, o(n.value, (e) => (i(), R("section", {
			key: e.title,
			class: "bulk-business-group"
		}, [b("header", ka, [b("h4", null, x(e.title), 1), b("span", null, x(e.title === "国家查询项" ? "项" : "账号数"), 1)]), b("dl", Aa, [(i(!0), R(g, null, o(e.items, (e) => (i(), R("div", { key: e.title }, [b("dt", null, x(e.title), 1), b("dd", null, x(L(Q)(e.value)), 1)]))), 128))])]))), 128))])) : (i(), R("p", ja, "暂无已确认的功能统计。"));
	}
}), Na = { class: "bulk-card bulk-overview" }, Pa = { class: "bulk-detail-toolbar" }, Fa = { class: "bulk-detail-meta" }, Ia = { class: "bulk-settings bulk-detail-settings" }, La = {
	key: 0,
	class: "bulk-projection-note"
}, Ra = { class: "bulk-actions" }, za = { class: "bulk-round-picker" }, Ba = ["value"], Va = ["value"], Ha = ["value"], Ua = ["disabled"], Wa = ["disabled"], Ga = { class: "bulk-control-strip" }, Ka = { class: "bulk-control-copy" }, qa = { class: "bulk-view-note" }, Ja = { key: 0 }, Ya = { key: 1 }, Xa = { key: 2 }, Za = { key: 3 }, Qa = {
	key: 0,
	class: "bulk-view-note"
}, $a = {
	key: 0,
	class: "bulk-actions",
	role: "group",
	"aria-label": "运行控制"
}, eo = [
	"data-bulk-action",
	"disabled",
	"onClick"
], to = { class: "bulk-summary-grid" }, no = { class: "bulk-summary-item" }, ro = { class: "bulk-summary-item" }, io = { class: "bulk-summary-item is-success" }, ao = { class: "bulk-summary-item is-warning" }, oo = /* @__PURE__ */ n({
	__name: "BulkDetailOverview",
	props: {
		detail: {},
		rounds: {},
		roundsCursor: {},
		roundsLoading: { type: Boolean },
		roundId: {},
		paused: { type: Boolean },
		ended: { type: Boolean },
		hasReport: { type: Boolean },
		counts: {},
		unsuccessfulCount: {},
		formatDateTime: { type: Function },
		controlDisabled: { type: Function }
	},
	emits: [
		"setRound",
		"moreRounds",
		"showReport",
		"copyBatch",
		"control"
	],
	setup(e, { emit: t }) {
		let n = e, r = t, a = [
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
		], s = T(() => [
			"success",
			"partial_success",
			"failed",
			"not_executed",
			"cancelled"
		].reduce((e, t) => e + (n.counts[t] || 0), 0)), c = T(() => [
			"pending_submit",
			"waiting_account",
			"queued",
			"running",
			"waiting"
		].reduce((e, t) => e + (n.counts[t] || 0), 0)), u = T(() => n.rounds.find((e) => e.id === n.roundId)), d = T(() => !!(X(n.detail.selection_summary).query || n.detail.query_spec || X(n.detail.selection).query_spec));
		return (t, n) => (i(), R("section", Na, [
			b("div", Pa, [b("div", Fa, [
				b("span", { class: v(["ui-badge bulk-badge", `ui-badge--${L(Vr)(e.paused ? "paused" : L(X)(e.detail.control).state || e.detail.control_state || e.detail.state)}`]) }, x(L($)(e.paused ? "paused" : L(X)(e.detail.control).state || e.detail.control_state || e.detail.state)), 3),
				b("span", null, x(L(Dr)(L(Hr)(e.detail))), 1),
				b("span", null, "创建于 " + x(e.formatDateTime(e.detail.created_at)), 1),
				b("details", Ia, [n[8] ||= b("summary", null, "范围与设置", -1), b("dl", null, [
					n[5] ||= b("dt", null, "名单生成", -1),
					b("dd", null, x(e.formatDateTime(L(X)(e.detail.selection_summary).selection_at || e.detail.selection_at)), 1),
					n[6] ||= b("dt", null, "配置版本", -1),
					b("dd", null, x(L(X)(e.detail.effective_settings).config_revision || e.detail.config_revision || "—"), 1),
					n[7] ||= b("dt", null, "结果更新", -1),
					b("dd", null, x(e.formatDateTime(e.detail.projected_at)), 1)
				])]),
				L(X)(e.detail.projection).state && L(X)(e.detail.projection).state !== "current" ? (i(), R("span", La, "汇总同步中")) : f("", !0)
			]), b("div", Ra, [
				b("label", za, [n[10] ||= b("span", { class: "bulk-sr-only" }, "结果视图", -1), b("select", {
					value: e.roundId || "current",
					"aria-label": "结果视图",
					onChange: n[0] ||= (e) => r("setRound", e.target.value)
				}, [
					n[9] ||= b("option", { value: "current" }, "当前结果", -1),
					(i(!0), R(g, null, o(e.rounds, (e) => (i(), R("option", {
						key: String(e.id),
						value: String(e.id)
					}, x(Number(e.round_no) === 1 ? "首轮" : "重跑 " + (Number(e.round_no) - 1)) + " · " + x(L($)(e.state)) + " · " + x(e.target_count == null ? "准备中" : L(Q)(e.target_count) + " 个"), 9, Va))), 128)),
					e.roundId && !u.value ? (i(), R("option", {
						key: 0,
						value: e.roundId
					}, "所选轮次 #" + x(e.roundId), 9, Ha)) : f("", !0)
				], 40, Ba)]),
				b("button", {
					type: "button",
					class: "jobs-tb-btn",
					"data-bulk-action": "more-rounds",
					disabled: !e.roundsCursor || e.roundsLoading,
					onClick: n[1] ||= (e) => r("moreRounds")
				}, " 更多轮次 ", 8, Ua),
				e.hasReport ? (i(), R("button", {
					key: 0,
					type: "button",
					class: "jobs-tb-btn",
					"data-bulk-action": "view-report",
					onClick: n[2] ||= (e) => r("showReport")
				}, " 查看报告 ")) : f("", !0),
				b("button", {
					type: "button",
					class: "jobs-tb-btn",
					"data-bulk-action": "copy-targets",
					onClick: n[3] ||= (e) => r("copyBatch", !0)
				}, " 同一名单再次执行 "),
				b("button", {
					type: "button",
					class: "jobs-tb-btn",
					"data-bulk-action": "copy-query",
					disabled: !d.value,
					onClick: n[4] ||= (e) => r("copyBatch", !1)
				}, " 复制条件新建 ", 8, Wa)
			])]),
			b("div", Ga, [b("div", Ka, [b("p", qa, [
				b("strong", null, "已结束 " + x(L(Q)(s.value)) + " / " + x(L(Q)(e.detail.target_count)) + " 个", 1),
				!e.ended && !e.paused ? (i(), R("span", Ja, x(L(Q)(c.value)) + " 个进行中", 1)) : f("", !0),
				u.value?.completion_reason === "cancelled_before_freeze" ? (i(), R("span", Ya, "本轮在名单生成前取消，当前结果未改变。")) : e.roundId ? (i(), R("span", Xa, "仅展示该轮名单及执行结果。")) : (i(), R("span", Za, "每个账号保留最近一轮结果"))
			]), e.paused && !e.ended ? (i(), R("p", Qa, "未开始的账号等待继续，已开始的账号继续收尾。")) : f("", !0)]), e.ended ? f("", !0) : (i(), R("div", $a, [(i(), R(g, null, o(a, ([t, n, a]) => (i(), R(g, { key: t }, [!(t === "pause" && e.paused) && (t !== "resume" || e.paused) ? (i(), R("button", {
				key: 0,
				type: "button",
				class: v(["jobs-tb-btn", { "jobs-tb-btn--danger": ["cancel", "stop"].includes(a) }]),
				"data-bulk-action": a,
				disabled: e.controlDisabled(t),
				onClick: (e) => r("control", t, e)
			}, x(n), 11, eo)) : f("", !0)], 64))), 64))]))]),
			b("div", to, [
				b("div", no, [n[11] ||= b("span", null, "账号总数", -1), b("strong", null, x(L(Q)(e.detail.target_count)), 1)]),
				b("div", ro, [n[12] ||= b("span", null, "进行中", -1), b("strong", null, x(c.value), 1)]),
				b("div", io, [n[13] ||= b("span", null, "成功", -1), b("strong", null, x(e.counts.success || 0), 1)]),
				b("div", ao, [n[14] ||= b("span", null, "未成功", -1), b("strong", null, x(e.unsuccessfulCount), 1)])
			]),
			l(Ma, { metrics: e.detail.business_summary || e.detail.metrics }, null, 8, ["metrics"])
		]));
	}
}), so = ["aria-label"], co = { role: "status" }, lo = {
	key: 1,
	class: "bulk-plan-report",
	"aria-labelledby": "bulkPlanReportTitle"
}, uo = { class: "bulk-report-header" }, fo = { class: "bulk-report-heading-line" }, po = { id: "bulkPlanReportTitle" }, mo = { class: "bulk-report-updated" }, ho = {
	key: 0,
	class: "bulk-report-sync",
	role: "status"
}, go = { class: "bulk-report-outcomes" }, _o = { class: "bulk-report-outcome-note" }, vo = { class: "bulk-report-execution" }, yo = { "aria-label": "账号执行耗时" }, bo = { class: "bulk-report-section-head" }, xo = { class: "bulk-report-durations" }, So = { class: "is-average" }, Co = { class: "bulk-report-note" }, wo = {
	key: 0,
	"aria-label": "AT 检查与自动刷新"
}, To = { class: "bulk-report-at-causes" }, Eo = { class: "bulk-report-at-results" }, Do = { class: "bulk-report-note" }, Oo = {
	key: 1,
	"aria-label": "功能统计"
}, ko = {
	key: 1,
	class: "bulk-report-distributions"
}, Ao = {
	class: "bulk-report-offers",
	"aria-label": "优惠结果"
}, jo = { class: "bulk-report-offer-totals" }, Mo = { class: "bulk-report-offer-list" }, No = { class: "bulk-report-offer-line" }, Po = {
	class: "bulk-report-rail",
	"aria-hidden": "true"
}, Fo = { class: "bulk-report-kind-list" }, Io = {
	key: 0,
	class: "bulk-report-empty"
}, Lo = {
	class: "bulk-report-plans",
	"aria-label": "当前订阅套餐"
}, Ro = { class: "bulk-report-plan-list" }, zo = {
	key: 0,
	class: "bulk-report-empty"
}, Bo = {
	key: 2,
	class: "bulk-business-details"
}, Vo = /* @__PURE__ */ n({
	__name: "BulkReport",
	props: {
		report: {},
		formatDateTime: { type: Function }
	},
	setup(e) {
		let t = e, n = T(() => Object.hasOwn(Tr, String(t.report.operation_key))), r = T(() => X(t.report.totals)), a = T(() => X(t.report.duration)), s = T(() => X(t.report.at_refresh)), c = T(() => X(t.report.offers)), u = T(() => t.report.phase === "completed"), d = T(() => t.report.operation_key === "plan_check"), p = T(() => Er(t.report.plans).sort((e, t) => e.plan === "unknown" ? 1 : t.plan === "unknown" ? -1 : (Z(t.accounts) || 0) - (Z(e.accounts) || 0))), m = T(() => Er(c.value.by_plan).sort((e, t) => (Z(t.accounts) || 0) - (Z(e.accounts) || 0) || Nr(e.plan).localeCompare(Nr(t.plan)))), h = T(() => Math.max(0, ...p.value.map((e) => Z(e.accounts) || 0))), _ = T(() => Math.max(0, ...m.value.map((e) => Z(e.accounts) || 0))), y = T(() => Lr(t.report.business_summary)), S = [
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
		], C = [
			["AT 过期", "expired_accounts"],
			["远端拒绝 AT", "invalid_accounts"],
			["缺少 AT", "missing_token_accounts"]
		], w = [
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
		], D = [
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
		return (t, T) => n.value && e.report.population_ready === !1 ? (i(), R("section", {
			key: 0,
			class: "bulk-plan-report bulk-report-placeholder",
			"aria-label": L(Dr)(e.report.operation_key) + "报告"
		}, [b("h3", null, x(L(Dr)(e.report.operation_key)) + "报告", 1), b("p", co, x(L(kr)(e.report)) + " · " + x(e.report.phase === "preparing" ? "账号名单准备中，固定后生成报告。" : "该轮名单未固定，无法生成账号统计。"), 1)], 8, so)) : n.value ? (i(), R("section", lo, [
			b("header", uo, [b("div", null, [b("div", fo, [b("h3", po, x(L(Dr)(e.report.operation_key)) + x(u.value ? "完成报告" : "实时报告"), 1), b("span", { class: v(["bulk-report-phase", { "is-completed": u.value }]) }, x(u.value ? "已完成" : e.report.phase === "preparing" ? "名单准备中" : "统计更新中"), 3)]), b("p", null, x(L(kr)(e.report)) + " · " + x(L(Q)(r.value.accounts)) + " 个账号", 1)]), b("span", mo, "更新于 " + x(e.formatDateTime(e.report.generated_at)), 1)]),
			L(X)(e.report.projection).state && L(X)(e.report.projection).state !== "current" ? (i(), R("p", ho, x(L(X)(e.report.projection).state === "failed" ? "结果汇总暂时失败，以下统计尚未收齐，请稍后刷新。" : "执行结果正在汇总，以下统计尚未收齐。"), 1)) : f("", !0),
			b("dl", go, [(i(), R(g, null, o(S, ([e, t, n]) => b("div", {
				key: t,
				class: v(["bulk-report-metric", n])
			}, [b("dt", null, x(e), 1), b("dd", null, [z(x(L(Q)(r.value[t])), 1), T[0] ||= b("span", null, "个", -1)])], 2)), 64))]),
			b("div", _o, [
				b("span", null, "已结束 " + x(L(Q)(r.value.completed)) + " / " + x(L(Q)(r.value.accounts)) + " 个", 1),
				b("span", null, "未执行 " + x(L(Q)(r.value.not_executed)) + " 个", 1),
				b("span", null, "已取消 " + x(L(Q)(r.value.cancelled)) + " 个", 1)
			]),
			b("div", vo, [b("section", yo, [
				b("div", bo, [T[1] ||= b("h4", null, "账号执行耗时", -1), b("span", null, "已结束样本 " + x(L(Q)(a.value.sample_count)) + " 个", 1)]),
				b("dl", xo, [
					b("div", So, [T[2] ||= b("dt", null, "平均耗时", -1), b("dd", null, x(L(Or)(a.value.avg_seconds)), 1)]),
					b("div", null, [T[3] ||= b("dt", null, "最快", -1), b("dd", null, x(L(Or)(a.value.min_seconds)), 1)]),
					b("div", null, [T[4] ||= b("dt", null, "最慢", -1), b("dd", null, x(L(Or)(a.value.max_seconds)), 1)])
				]),
				b("p", Co, [z(" 从账号开始执行到结束，" + x(d.value ? "含自动刷新及链内等待" : "含链内等待") + "，不含开始前排队。", 1), (L(Z)(a.value.missing_count) || 0) > 0 ? (i(), R(g, { key: 0 }, [z(x(L(Q)(a.value.missing_count)) + " 个已结束账号缺少有效耗时，未计入均值。", 1)], 64)) : L(Z)(a.value.sample_count) === 0 ? (i(), R(g, { key: 1 }, [z(" 暂无有效耗时样本。")], 64)) : f("", !0)])
			]), d.value ? (i(), R("section", wo, [
				T[8] ||= b("div", { class: "bulk-report-section-head" }, [b("h4", null, "AT 检查与自动刷新"), b("span", null, "按账号去重")], -1),
				b("dl", To, [(i(), R(g, null, o(C, ([e, t]) => b("div", {
					key: t,
					class: "bulk-report-minor"
				}, [b("dt", null, x(e), 1), b("dd", null, [z(x(L(Q)(s.value[t])), 1), T[5] ||= b("span", null, "个", -1)])])), 64))]),
				b("dl", Eo, [(i(), R(g, null, o(w, ([e, t, n]) => b("div", {
					key: t,
					class: v(["bulk-report-minor", n])
				}, [b("dt", null, x(e), 1), b("dd", null, [z(x(L(Q)(s.value[t])), 1), T[6] ||= b("span", null, "个", -1)])], 2)), 64))]),
				b("p", Do, [
					L(Z)(s.value.not_needed_accounts) === null ? f("", !0) : (i(), R(g, { key: 0 }, [z("未触发刷新 " + x(L(Q)(s.value.not_needed_accounts)) + " 个 · ", 1)], 64)),
					z("刷新状态待确认 " + x(L(Q)(s.value.unknown_accounts)) + " 个", 1),
					L(Z)(s.value.not_executed_accounts) === null ? f("", !0) : (i(), R(g, { key: 1 }, [z(" · 未开始执行 " + x(L(Q)(s.value.not_executed_accounts)) + " 个", 1)], 64)),
					T[7] ||= z("。待确认含执行中尚无结果及历史证据缺失；触发原因可能重叠，远端拒绝不等于本地过期。 ", -1)
				])
			])) : (i(), R("section", Oo, [T[9] ||= b("div", { class: "bulk-report-section-head" }, [b("h4", null, "功能统计"), b("span", null, "当前查看范围")], -1), l(Ma, { groups: y.value }, null, 8, ["groups"])]))]),
			d.value ? (i(), R("div", ko, [b("section", Ao, [
				T[13] ||= b("div", { class: "bulk-report-section-head" }, [b("div", null, [b("h4", null, "优惠结果"), b("p", null, "统计本次查到的可用优惠，按账号去重")])], -1),
				b("dl", jo, [(i(), R(g, null, o(D, ([e, t, n]) => b("div", {
					key: t,
					class: v(["bulk-report-metric", { "is-accent": t === "with_offer_accounts" }])
				}, [
					b("dt", null, x(e), 1),
					b("dd", null, [z(x(L(Q)(c.value[t])), 1), T[10] ||= b("span", null, "个", -1)]),
					b("small", null, x(n), 1)
				], 2)), 64))]),
				b("div", Mo, [(i(!0), R(g, null, o(m.value, (e) => (i(), R("div", {
					key: String(e.plan),
					class: "bulk-report-offer-row"
				}, [
					b("div", No, [b("strong", null, x(L(Nr)(e.plan)), 1), b("span", null, [b("b", null, x(L(Q)(e.accounts)), 1), T[11] ||= z(" 个账号", -1)])]),
					b("span", Po, [b("span", { style: E({ width: L(Fr)(e.accounts, _.value) }) }, null, 4)]),
					b("dl", Fo, [(i(!0), R(g, null, o(L(Er)(e.kinds), (e) => (i(), R("div", { key: String(e.kind) }, [b("dt", null, x(L(Pr)(e.kind)), 1), b("dd", null, [z(x(L(Q)(e.accounts)), 1), T[12] ||= b("span", null, "个", -1)])]))), 128))])
				]))), 128)), m.value.length ? f("", !0) : (i(), R("p", Io, x(L(Z)(c.value.with_offer_accounts) === 0 ? "本次尚未查到可用优惠。" : "暂无优惠套餐明细。"), 1))]),
				T[14] ||= b("p", { class: "bulk-report-note" }, "同一账号可符合多个套餐或优惠，分项数量可能重叠。", -1)
			]), b("section", Lo, [
				T[16] ||= b("div", { class: "bulk-report-section-head" }, [b("div", null, [b("h4", null, "当前订阅套餐"), b("p", null, "本次查询确认的套餐状态")])], -1),
				b("dl", Ro, [(i(!0), R(g, null, o(p.value, (e) => (i(), R("div", {
					key: String(e.plan),
					class: v({ "is-unknown": e.plan === "unknown" })
				}, [b("dt", null, x(L(Nr)(e.plan)), 1), b("dd", null, [b("span", null, [z(x(L(Q)(e.accounts)), 1), T[15] ||= b("small", null, "个", -1)]), b("span", {
					class: v(["bulk-report-rail", { "is-muted": e.plan === "unknown" }]),
					"aria-hidden": "true"
				}, [b("span", { style: E({ width: L(Fr)(e.accounts, h.value) }) }, null, 4)], 2)])], 2))), 128)), p.value.length ? f("", !0) : (i(), R("div", zo, "暂无套餐结果。"))]),
				T[17] ||= b("p", { class: "bulk-report-note" }, "“尚未确认”包含待完成、失败或缺少套餐记录的账号。", -1)
			])])) : f("", !0),
			d.value && y.value.length ? (i(), R("details", Bo, [T[18] ||= b("summary", null, [z("更多查询统计"), b("span", null, "展开查看")], -1), l(Ma, { groups: y.value }, null, 8, ["groups"])])) : f("", !0)
		])) : f("", !0);
	}
}), Ho = ["aria-label"], Uo = {
	key: 0,
	role: "status"
}, Wo = {
	key: 2,
	class: "bulk-report-load-error"
}, Go = {
	class: "bulk-error",
	role: "alert"
}, Ko = ["disabled"], qo = /* @__PURE__ */ n({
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
		let t = e, n = T(() => Object.hasOwn(Tr, t.operationKey)), r = T(() => `${Tr[t.operationKey]}报告`);
		return (t, a) => n.value ? (i(), R(g, { key: 0 }, [e.report && e.report.operation_key === e.operationKey ? (i(), y(Vo, {
			key: 0,
			report: e.report,
			"format-date-time": e.formatDateTime
		}, null, 8, ["report", "format-date-time"])) : (i(), R("section", {
			key: 1,
			class: "bulk-plan-report bulk-report-placeholder",
			"aria-label": r.value
		}, [b("h3", null, x(r.value), 1), e.error ? f("", !0) : (i(), R("p", Uo, "正在汇总本次执行结果…"))], 8, Ho)), e.error ? (i(), R("div", Wo, [b("p", Go, x(e.error), 1), b("button", {
			type: "button",
			class: "jobs-tb-btn",
			"data-bulk-action": "report-refresh",
			disabled: e.loading,
			onClick: a[0] ||= w((t) => e.onRetry(), ["stop"])
		}, " 重新读取报告 ", 8, Ko)])) : f("", !0)], 64)) : f("", !0);
	}
}), Jo = { class: "bulk-report-dialog-heading" }, Yo = { id: "bulkReportDialogTitle" }, Xo = { id: "bulkReportDialogDescription" }, Zo = { class: "bulk-actions" }, Qo = ["disabled"], $o = ["aria-busy"], es = /*#__PURE__*/ F(/* @__PURE__ */ n({
	__name: "BulkDetailReportDialog",
	props: {
		open: { type: Boolean },
		reportOpen: { type: Boolean },
		canRestoreFocus: { type: Boolean },
		operationKey: {},
		batchName: {},
		batchId: {},
		roundId: {},
		report: {},
		reportError: {},
		reportLoading: { type: Boolean },
		formatDateTime: { type: Function }
	},
	emits: ["close", "refresh"],
	setup(e, { emit: t }) {
		let n = e, r = t, a = O();
		Te(a, () => n.open, () => n.canRestoreFocus);
		function o(e) {
			let t = a.value;
			if (!t || e.target !== t) return;
			let n = t.getBoundingClientRect();
			(e.clientX < n.left || e.clientX > n.right || e.clientY < n.top || e.clientY > n.bottom) && r("close");
		}
		return (t, n) => (i(), y(_, { to: "body" }, [b("dialog", {
			ref_key: "reportDialog",
			ref: a,
			class: "bulk-page bulk-report-dialog",
			"data-bulk-report-dialog": "",
			"aria-labelledby": "bulkReportDialogTitle",
			"aria-describedby": "bulkReportDialogDescription",
			onCancel: n[2] ||= w((e) => r("close"), ["prevent"]),
			onClick: o
		}, [b("header", Jo, [b("div", null, [b("h2", Yo, x(L(Dr)(e.operationKey)) + "报告", 1), b("p", Xo, x(e.batchName) + " · 批次 #" + x(e.batchId) + " · " + x(e.roundId ? "所选轮次" : "当前结果"), 1)]), b("div", Zo, [b("button", {
			type: "button",
			class: "jobs-tb-btn",
			"data-bulk-report-close": "",
			"aria-label": "关闭批次报告",
			onClick: n[0] ||= (e) => r("close")
		}, [...n[3] ||= [z(" 关闭 ", -1), b("span", { "aria-hidden": "true" }, "×", -1)]]), b("button", {
			type: "button",
			class: "jobs-tb-btn",
			disabled: e.reportLoading,
			"data-bulk-action": "report-refresh",
			onClick: n[1] ||= (e) => r("refresh")
		}, " 刷新报告 ", 8, Qo)])]), e.reportOpen ? (i(), R("section", {
			key: 0,
			"data-bulk-plan-report": "",
			class: "bulk-report-dialog-body",
			role: "region",
			"aria-label": "批次报告",
			"aria-busy": e.reportLoading
		}, [l(qo, {
			"operation-key": e.operationKey,
			report: e.report,
			error: e.reportError ? "读取报告失败：" + e.reportError : "",
			"format-date-time": e.formatDateTime,
			"on-retry": () => r("refresh"),
			loading: e.reportLoading
		}, null, 8, [
			"operation-key",
			"report",
			"error",
			"format-date-time",
			"on-retry",
			"loading"
		])], 8, $o)) : f("", !0)], 544)]));
	}
}), [["__scopeId", "data-v-5e2e6ef1"]]), ts = { class: "bulk-vue-dialog-actions" }, ns = /* @__PURE__ */ n({
	__name: "BulkDetailConfirmDialog",
	props: { confirmation: {} },
	emits: [
		"cancel",
		"confirm",
		"closeAutoFocus"
	],
	setup(e, { emit: t }) {
		let n = t;
		return (t, r) => (i(), y(L(Ze), {
			open: !!e.confirmation,
			"onUpdate:open": r[4] ||= (e) => {
				e || n("cancel");
			}
		}, {
			default: a(() => [l(L(Xe), null, {
				default: a(() => [l(L(Ye), { class: "bulk-vue-overlay" }), l(L(Ke), {
					class: "bulk-vue-dialog",
					onEscapeKeyDown: r[2] ||= (e) => {
						e.preventDefault(), n("cancel");
					},
					onCloseAutoFocus: r[3] ||= (e) => n("closeAutoFocus", e)
				}, {
					default: a(() => [
						l(L(Qe), null, {
							default: a(() => [z(x(e.confirmation?.title), 1)]),
							_: 1
						}),
						l(L(Je), null, {
							default: a(() => [z(x(e.confirmation?.description), 1)]),
							_: 1
						}),
						b("p", null, "范围：" + x(e.confirmation?.scopeLabel) + " · 预计账号：" + x(e.confirmation?.count) + " 个", 1),
						b("div", ts, [l(L(qe), {
							class: "jobs-tb-btn",
							"data-confirm-cancel": "",
							onClick: r[0] ||= (e) => n("cancel")
						}, {
							default: a(() => [...r[5] ||= [z("返回", -1)]]),
							_: 1
						}), b("button", {
							type: "button",
							class: "jobs-tb-btn jobs-tb-btn--danger",
							"data-confirm-submit": "",
							onClick: r[1] ||= (e) => n("confirm")
						}, x(e.confirmation?.label), 1)])
					]),
					_: 1
				})]),
				_: 1
			})]),
			_: 1
		}, 8, ["open"]));
	}
}), rs = ["aria-busy"], is = {
	key: 0,
	class: "bulk-error",
	role: "alert"
}, as = { class: "bulk-card bulk-results-card" }, os = { class: "bulk-results-heading" }, ss = ["disabled"], cs = { class: "bulk-retry-toolbar" }, ls = ["value"], us = ["disabled"], ds = ["disabled"], fs = {
	key: 0,
	class: "bulk-notice",
	role: "status"
}, ps = {
	class: "bulk-target-count-row",
	"data-bulk-target-count-row": ""
}, ms = {
	class: "bulk-target-count",
	role: "status"
}, hs = /*#__PURE__*/ F(/* @__PURE__ */ n({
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
	setup(e, { expose: n, emit: r }) {
		let a = e, s = r, c = Xi(() => a.navigation, a.deps, a.visible ?? a.navigation.view === "detail"), { navigation: u, detail: m, targets: h, report: _, reportOpen: v, rounds: S, roundsCursor: C, selected: w, pendingRound: E, loading: D, targetsLoading: k, reportLoading: A, roundsLoading: M, writing: N, error: P, targetError: F, reportError: I, confirmation: B, counts: V, ended: H, paused: U, hasReport: ee, hasPrevious: te, nextCursor: ne } = c, re = T(() => String(m.value?.name || m.value?.title || "批次详情")), ie = O(null), ae = O("failed"), oe = O(a.visible ?? a.navigation.view === "detail");
		oe.value && ue().catch(() => {});
		let se = T(() => v.value && oe.value && u.value.view === "detail"), ce = [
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
		], le = T(() => u.value.result_state ? [{
			key: "result_state",
			label: `结果状态：${$(u.value.result_state)}`,
			title: `结果状态：${$(u.value.result_state)}`,
			removeLabel: "清除结果状态筛选"
		}] : []), de = [
			["failed", "失败"],
			["partial_success", "部分成功"],
			["not_executed", "未执行"],
			["cancelled", "已取消"],
			["unsuccessful", "全部未成功"]
		], fe = null;
		function pe(e) {
			fe = e.currentTarget;
		}
		async function me(e, t) {
			pe(t), await c.retry(e);
		}
		async function he(e, t) {
			pe(t), await c.control(e);
		}
		function ge(e) {
			e.preventDefault();
			let n = fe;
			fe = null, t(() => {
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
		function _e() {
			return c.openReport();
		}
		async function ve() {
			c.closeReport(), await t(), s("reportClose");
		}
		function ye(e) {
			oe.value = e, e && ue().catch(() => {}), c.setVisible(e), e || (ie.value?.close(), fe = null);
		}
		return d(() => a.visible, (e) => {
			e !== void 0 && ye(e);
		}, { flush: "sync" }), d(() => [
			u.value.batch_id,
			u.value.round_id,
			u.value.result_state,
			u.value.view
		], () => {
			ie.value?.close(), fe = null;
		}), n({
			batchName: re,
			error: P,
			refresh: c.refresh,
			showReport: _e,
			setVisible: ye,
			needsRefresh: c.needsPolling
		}), (t, n) => (i(), R("div", {
			class: "bulk-detail-owner",
			"aria-busy": L(D)
		}, [
			L(P) ? (i(), R("p", is, [z(x(L(P)) + " ", 1), b("button", {
				type: "button",
				class: "bulk-link",
				onClick: n[0] ||= (e) => L(c).refresh(!0)
			}, "重试读取批次")])) : f("", !0),
			L(m) ? (i(), y(oo, {
				key: 1,
				detail: L(m),
				rounds: L(S),
				"rounds-cursor": L(C),
				"rounds-loading": L(M),
				"round-id": L(u).round_id,
				paused: L(U),
				ended: L(H),
				"has-report": L(ee),
				counts: L(V),
				"unsuccessful-count": L(c).retryCount("unsuccessful"),
				"format-date-time": e.deps.callbacks.formatDateTime,
				"control-disabled": L(c).controlDisabled,
				onSetRound: L(c).setRound,
				onMoreRounds: L(c).moreRounds,
				onShowReport: _e,
				onCopyBatch: L(c).copyBatch,
				onControl: he
			}, null, 8, [
				"detail",
				"rounds",
				"rounds-cursor",
				"rounds-loading",
				"round-id",
				"paused",
				"ended",
				"has-report",
				"counts",
				"unsuccessful-count",
				"format-date-time",
				"control-disabled",
				"onSetRound",
				"onMoreRounds",
				"onCopyBatch"
			])) : f("", !0),
			b("section", as, [
				b("div", os, [b("h3", null, [
					n[7] ||= z(" 账号明细 ", -1),
					b("span", null, x(L(w).size ? "已选 " + L(w).size + " 个（可跨页）" : ""), 1),
					b("button", {
						type: "button",
						class: "bulk-link",
						disabled: !L(w).size,
						onClick: n[1] ||= (...e) => L(c).clearSelection && L(c).clearSelection(...e)
					}, " 清空选择 ", 8, ss)
				]), b("div", cs, [
					j(b("select", {
						"onUpdate:modelValue": n[2] ||= (e) => ae.value = e,
						"aria-label": "重跑范围"
					}, [(i(), R(g, null, o(de, ([e, t]) => b("option", {
						key: e,
						value: e
					}, x(t), 9, ls)), 64))], 512), [[p, ae.value]]),
					b("button", {
						type: "button",
						class: "jobs-tb-btn jobs-tb-btn--primary",
						"data-bulk-action": "retry",
						disabled: L(N) || !!L(B) || !L(c).retryCount(ae.value),
						onClick: n[3] ||= (e) => me(ae.value, e)
					}, " 重跑" + x(de.find((e) => e[0] === ae.value)?.[1]) + " (" + x(L(c).retryCount(ae.value)) + ")", 9, us),
					b("button", {
						type: "button",
						class: "jobs-tb-btn",
						"data-bulk-action": "retry-selected",
						disabled: L(N) || !!L(B) || !L(w).size,
						onClick: n[4] ||= (e) => me("selected", e)
					}, " 重跑勾选" + x(L(w).size ? " (" + L(w).size + ")" : ""), 9, ds)
				])]),
				L(E) ? (i(), R("p", fs, "新轮次 #" + x(L(E)) + " 正在准备名单。", 1)) : f("", !0),
				b("div", ps, [b("span", ms, "共 " + x(L(Q)(L(m)?.target_count)) + " 个账号 · 当前页 " + x(L(h)?.items.length || 0) + " 个", 1), l(W, {
					items: le.value,
					onRemove: n[5] ||= (e) => L(c).setFilter("")
				}, null, 8, ["items"])]),
				l(Da, {
					ref_key: "targetTable",
					ref: ie,
					scope: [
						L(u).batch_id,
						L(u).round_id,
						L(u).result_state,
						L(u).cursor
					].join(":"),
					items: L(h)?.items || [],
					selected: L(w),
					loading: L(k) || L(D) && !L(m),
					error: L(F),
					"result-state": L(u).result_state || "",
					"result-counts": L(V),
					"result-total": L(m)?.target_count,
					"result-states": ce,
					"open-task": e.deps.callbacks.openTask,
					onFilter: L(c).setFilter,
					onToggle: L(c).toggleTarget,
					onSelectPage: L(c).selectPage,
					onRetry: L(c).loadTargets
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
				l(ot, {
					"has-previous": L(te),
					"next-cursor": L(ne),
					"item-count": L(h)?.items.length || 0,
					"has-cursor": !!L(u).cursor,
					busy: L(k),
					label: "账号明细分页",
					onNext: L(c).next,
					onPrevious: L(c).previous,
					onFirst: L(c).first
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
			l(es, {
				open: se.value,
				"report-open": L(v),
				"can-restore-focus": oe.value && L(u).view === "detail",
				"operation-key": L(Hr)(L(m)),
				"batch-name": re.value,
				"batch-id": L(u).batch_id,
				"round-id": L(u).round_id,
				report: L(_),
				"report-error": L(I),
				"report-loading": L(A),
				"format-date-time": e.deps.callbacks.formatDateTime,
				onClose: ve,
				onRefresh: n[6] ||= (e) => L(c).refreshReport(!0)
			}, null, 8, [
				"open",
				"report-open",
				"can-restore-focus",
				"operation-key",
				"batch-name",
				"batch-id",
				"round-id",
				"report",
				"report-error",
				"report-loading",
				"format-date-time"
			]),
			l(ns, {
				confirmation: L(B),
				onCancel: L(c).cancelConfirmation,
				onConfirm: L(c).confirm,
				onCloseAutoFocus: ge
			}, null, 8, [
				"confirmation",
				"onCancel",
				"onConfirm"
			])
		], 8, rs));
	}
}), [["__scopeId", "data-v-d1d81a1a"]]), gs = [
	"batch_id",
	"round_id",
	"result_state",
	"cursor",
	"q",
	"operation",
	"state",
	"created_from",
	"created_to"
], _s = /* @__PURE__ */ new Set([
	"attention_required",
	"request_unknown",
	"manual_reconcile",
	"unknown",
	"unconfirmed"
]);
function vs(e = {}) {
	let t = [
		"list",
		"create",
		"detail"
	].includes(e.view || "") ? e.view : "list", n = {
		tab: "bulk",
		view: t
	};
	for (let t of gs) typeof e[t] == "string" && e[t] && (n[t] = e[t]);
	if (t === "detail") {
		if (!/^[1-9]\d*$/.test(n.batch_id || "")) return {
			tab: "bulk",
			view: "list"
		};
		(n.q || e.reason_code) && (delete n.q, delete n.cursor), n.result_state && _s.has(n.result_state) && (n.result_state = "failed");
	}
	return n;
}
// src/features/bulk/useBulkShellNavigation.ts
function ys(e) {
	let { deps: n, list: r, create: i, detail: a, pendingRevision: o } = e, c = m(vs(e.initialNavigation)), l = m(null), u = T(() => l.value ?? c.value), f = m(c.value.view === "list" ? { ...c.value } : {
		tab: "bulk",
		view: "list"
	}), p = O(!1), h = O(!1), g = Ee(() => !0), _ = !1, v = !1, y = 0, b = 0, x = !1, C, w = null, E = "", D = T(() => p.value && h.value && g.value), k = T(() => D.value ? l.value && a.value?.needsRefresh ? 2e3 : c.value.view === "list" ? 7e3 : c.value.view === "create" ? i.value?.needsRefresh ? 2e3 : 0 : a.value?.needsRefresh ? 2e3 : 0 : 0);
	function A() {
		h.value = n.isVisible?.() ?? !0, D.value || (l.value = null), x !== D.value && (b++, x = D.value), r.value?.setVisible(D.value && c.value.view === "list"), i.value?.setVisible(D.value && c.value.view === "create"), a.value?.setVisible(D.value && (c.value.view === "detail" || !!l.value));
	}
	function j() {
		clearTimeout(C), C = void 0, !v && k.value && (C = setTimeout(() => {
			C = void 0, A(), D.value && M(!1);
		}, k.value));
	}
	async function M(e = !0) {
		if (await t(), v || (A(), !D.value)) return;
		let n = JSON.stringify([
			c.value,
			l.value,
			b
		]);
		if (w && E === n) return w;
		let s = (async () => {
			try {
				c.value.view === "list" ? await r.value?.refresh(!e) : c.value.view === "create" ? await i.value?.refresh(e) : await a.value?.refresh(e), l.value && await a.value?.refresh(e);
			} finally {
				o.value++;
			}
		})();
		w = s, E = n;
		try {
			await s;
		} finally {
			w === s && (w = null, E = ""), j();
		}
	}
	async function N() {
		p.value = !0, await M(!1);
	}
	async function P() {
		await t(), D.value && c.value.view === "detail" && await a.value?.showReport();
	}
	function F(e) {
		p.value = e, A(), j();
	}
	function I() {
		return { ...c.value };
	}
	function L(e) {
		c.value.view === "list" && (f.value = { ...c.value }), y++, c.value = vs(e), c.value.view === "list" && (f.value = { ...c.value }), l.value = null;
	}
	function R() {
		l.value && (y++, l.value = null, A(), j());
	}
	async function z(e, r = {}, i = !1) {
		if (i && e === "detail") {
			let i = ++y;
			if (l.value = vs({
				tab: "bulk",
				view: e,
				...r
			}), p.value = !0, await t(), A(), await a.value?.refresh(!1), v || i !== y || !D.value || !l.value) return;
			if (a.value?.error) {
				let e = a.value.error;
				n.callbacks.notify(/失败|错误/.test(e) ? e : `打开报告失败：${e}`), R();
				return;
			}
			await a.value?.showReport(), j();
			return;
		}
		let o = e === "list" && c.value.view !== "list" && !Object.keys(r).length, s = o && c.value.view === "create" ? "replace" : "push";
		L(o ? f.value : {
			tab: "bulk",
			view: e,
			...r
		}), p.value = !0, n.onNavigation(I(), s), await M(!1);
	}
	async function B(e) {
		R(), y++, c.value = vs({
			...c.value,
			...e
		}), n.onNavigation(I(), Object.keys(e).every((e) => e === "cursor") ? "replace" : "push"), await t(), j();
	}
	function V() {
		let e = x;
		A(), !e && D.value ? M(!1) : j();
	}
	return d(k, j, { flush: "post" }), d(g, () => {
		_ && !v && V();
	}, { flush: "sync" }), s(() => {
		_ = !0, A();
	}), S(() => {
		v = !0, clearTimeout(C);
	}), {
		navigation: c,
		reportNavigation: l,
		detailNavigation: u,
		visible: D,
		epoch: () => y,
		isDisposed: () => v,
		refresh: M,
		activate: N,
		showReport: P,
		setVisible: F,
		navigationState: I,
		restoreNavigation: L,
		navigate: z,
		closeListReport: R,
		updateNavigation: B
	};
}
// src/features/bulk/useBulkShellRecovery.ts
function bs(e) {
	let { deps: n, visible: r, create: i, pendingRevision: a, epoch: o, isDisposed: s, navigate: c, notify: l } = e, u = O(!1), d = m(null), f = T(() => {
		a.value;
		try {
			return n.intents.pending();
		} catch {
			return [];
		}
	});
	async function p(e, t, n = "plan_check", r = "") {
		let i = JSON.parse(JSON.stringify({
			query: e,
			source: t
		}));
		d.value = {
			name: String(r || ""),
			operation_key: n,
			query: {
				...i.query,
				limit: null
			},
			source: i.source,
			parameters: {},
			max_concurrency: 10
		}, await c("create");
	}
	async function h(e = !1, t = "plan_check", n) {
		if (!n) {
			l("账号范围未就绪，请返回账号页重试");
			return;
		}
		let r = e ? n.ids.map((e) => J(typeof e == "number" && Number.isSafeInteger(e) ? String(e) : e)) : [];
		e && !r.length ? l("请先选择账号") : await p(n.query, e ? {
			kind: "ids",
			entity: "account",
			ids: r
		} : null, t, n.name);
	}
	async function g() {
		await p(n.adapter.normalize(), null);
	}
	async function _(e, n) {
		await t(), i.value?.restoreSelectionRequest(e, n);
	}
	async function v(e) {
		if (u.value) return;
		u.value = !0;
		let t = o();
		try {
			let i = Hn(n.intents, e);
			if (!i) return;
			let a = await n.intents.recover(i);
			if (s() || t !== o() || !r.value) {
				let e = a.id || a.batch_id || a.round_id;
				l(i.path === "/batches" ? `原批次 #${J(e)} 已创建` : `原请求回执已找回${e ? "，编号 #" + String(e) : ""}。`);
				return;
			}
			if (i.path === "/selections") d.value = null, await _(i.body, a), await c("create"), l("已找回原账号范围，新批次使用配置页已保存的设置。");
			else if (i.path === "/batches") {
				try {
					n.storage.removeItem("turb_bulk_selection_v1");
				} catch {}
				await c("detail", { batch_id: J(a.id || a.batch_id) });
			} else {
				let e = i.path.match(/^\/batches\/([1-9]\d*)\//);
				e && await c("detail", { batch_id: e[1] }), l("原请求回执已找回。");
			}
		} catch (e) {
			let t = e instanceof Error ? e.message : String(e);
			n.callbacks.notify(/失败|错误/.test(t) ? t : `找回请求失败：${t}`);
		} finally {
			u.value = !1, a.value++;
		}
	}
	return {
		seed: d,
		recovering: u,
		pending: f,
		openDraft: p,
		fromAccounts: h,
		newBatch: g,
		restoreSelectionRequest: _,
		recover: v
	};
}
// src/features/bulk/BulkPageShell.vue?vue&type=script&setup=true&lang.ts
var xs = ["data-bulk-view"], Ss = { class: "bulk-page-heading" }, Cs = { "data-bulk-title": "" }, ws = {
	key: 0,
	class: "bulk-heading-id"
}, Ts = {
	key: 0,
	class: "bulk-actions"
}, Es = ["aria-current"], Ds = { "data-bulk-content": "" }, Os = /*#__PURE__*/ F(/* @__PURE__ */ n({
	__name: "BulkPageShell",
	props: {
		deps: {},
		initialNavigation: {}
	},
	setup(e, { expose: t }) {
		let n = e, r = O(0), a = O(null), o = O(null), s = O(null), c = ys({
			initialNavigation: n.initialNavigation,
			deps: n.deps,
			list: a,
			create: o,
			detail: s,
			pendingRevision: r
		}), { navigation: u, reportNavigation: d, detailNavigation: p, visible: m } = c;
		function h(e) {
			r.value++, n.deps.callbacks.notify(e);
		}
		let g = bs({
			deps: n.deps,
			visible: m,
			create: o,
			pendingRevision: r,
			epoch: c.epoch,
			isDisposed: c.isDisposed,
			navigate: c.navigate,
			notify: h
		}), { seed: _, recovering: S, pending: C } = g, w = {
			...n.deps.callbacks,
			navigate: (e, t, n) => {
				c.navigate(e, t, n);
			},
			updateNavigation: (e) => {
				c.updateNavigation(e);
			},
			notify: h,
			copyBatch: (e, t, n) => {
				g.openDraft(e, t, n);
			}
		}, E = {
			pending: () => (r.value, n.deps.intents.pending()),
			submit: async (e, t, i) => {
				try {
					return await n.deps.intents.submit(e, t, i);
				} finally {
					r.value++;
				}
			},
			recover: async (e) => {
				try {
					return await n.deps.intents.recover(e);
				} finally {
					r.value++;
				}
			}
		}, D = {
			api: n.deps.api,
			callbacks: w
		}, k = {
			...n.deps,
			intents: E,
			callbacks: w
		}, A = {
			api: n.deps.api,
			intents: E,
			callbacks: w,
			now: n.deps.now
		}, M = T(() => u.value.view === "detail" ? s.value?.batchName || "批次详情" : u.value.view === "create" ? "新建批次" : "批量任务");
		return t({
			activate: c.activate,
			setVisible: c.setVisible,
			refresh: c.refresh,
			showReport: c.showReport,
			navigationState: c.navigationState,
			restoreNavigation: c.restoreNavigation,
			navigate: c.navigate,
			fromAccounts: g.fromAccounts,
			recover: g.recover,
			restoreSelectionRequest: g.restoreSelectionRequest
		}), (e, t) => (i(), R("div", {
			class: "bulk-page bulk-page-shell",
			"data-bulk-vue": "",
			"data-bulk-view": L(u).view
		}, [
			b("header", Ss, [b("h2", Cs, [z(x(M.value) + " ", 1), L(u).view === "detail" ? (i(), R("span", ws, "#" + x(L(u).batch_id), 1)) : f("", !0)]), L(u).view === "list" ? f("", !0) : (i(), R("div", Ts, [
				b("button", {
					type: "button",
					class: "jobs-tb-btn",
					"data-bulk-action": "back-list",
					onClick: t[0] ||= (e) => L(c).navigate("list")
				}, " 批次列表 "),
				b("button", {
					type: "button",
					class: "jobs-tb-btn",
					"data-bulk-action": "refresh",
					onClick: t[1] ||= (e) => L(c).refresh(!0)
				}, " 刷新 "),
				b("button", {
					type: "button",
					class: v(["jobs-tb-btn", L(u).view === "create" ? "is-current" : "jobs-tb-btn--primary"]),
					"aria-current": L(u).view === "create" ? "page" : void 0,
					"data-bulk-action": "new",
					onClick: t[2] ||= (...e) => L(g).newBatch && L(g).newBatch(...e)
				}, " 新建批次 ", 10, Es)
			]))]),
			L(u).view === "create" ? f("", !0) : (i(), y(ti, {
				key: 0,
				pending: L(C),
				disabled: L(S),
				recovering: L(S),
				onRecover: L(g).recover
			}, null, 8, [
				"pending",
				"disabled",
				"recovering",
				"onRecover"
			])),
			b("div", Ds, [
				j(l(Sn, {
					ref_key: "list",
					ref: a,
					navigation: L(u),
					deps: D
				}, null, 8, ["navigation"]), [[N, L(u).view === "list"]]),
				j(l(Ii, {
					ref_key: "create",
					ref: o,
					navigation: L(u),
					deps: k,
					seed: L(_),
					visible: L(m) && L(u).view === "create"
				}, null, 8, [
					"navigation",
					"seed",
					"visible"
				]), [[N, L(u).view === "create"]]),
				j(l(hs, {
					ref_key: "detail",
					ref: s,
					navigation: L(p),
					deps: A,
					visible: L(m) && (L(u).view === "detail" || !!L(d)),
					onReportClose: L(c).closeListReport
				}, null, 8, [
					"navigation",
					"visible",
					"onReportClose"
				]), [[N, L(u).view === "detail"]])
			])
		], 8, xs));
	}
}), [["__scopeId", "data-v-38de1e85"]]), ks = "turb_bulk_intent:", As = /* @__PURE__ */ new Set([
	400,
	403,
	404,
	409,
	410,
	422,
	429
]);
function js(e) {
	return typeof e == "object" && !!e && !Array.isArray(e);
}
function Ms(e) {
	let t = { ...e };
	if (js(e.source)) {
		let { observed_summary_revision: n, observed_target_count: r, ...i } = e.source;
		t.source = i;
	}
	if (js(e.selection)) {
		let n = { ...e.selection }, r = n.kind === "targets" ? ["target_ids"] : ["states", "reason_codes"];
		for (let e of r) {
			let t = n[e];
			Array.isArray(t) && (n[e] = [...new Set(t)].sort());
		}
		t.selection = n;
	}
	return JSON.stringify(t, (e, t) => js(t) ? Object.fromEntries(Object.keys(t).sort().map((e) => [e, t[e]])) : t);
}
function Ns(e, t, n) {
	let r = /* @__PURE__ */ new Map();
	function i(e, t) {
		if (!t) return null;
		let n = JSON.parse(t);
		if (typeof n.key != "string" || typeof n.signature != "string") throw Error("未决请求记录无效，请先检查原回执");
		let r = JSON.parse(n.signature);
		if (typeof r.path != "string" || !js(r.body)) throw Error("未决请求内容无效，请先检查原回执");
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
			if (!r?.startsWith(ks) || e && r !== e && !r.startsWith(e + ":")) continue;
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
			if (u.signature !== l) throw new Y("上一请求未收到回执，请先找回原请求，再提交新内容。", 0, "request_receipt_pending");
			return u.promise;
		}
		let d = i(a, t.getItem(a));
		if (d && d.signature !== l) throw new Y("上一请求未收到回执，请先找回原请求，再提交新内容。", 0, "request_receipt_pending");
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
			if (As.has(Number(e?.status))) try {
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
		let i = ks + e;
		if (!/^retry:\d+$/.test(e)) return o(i, t, r);
		let c = Ms(r);
		for (let e of a(i)) if (e.path === t && Ms(e.body) === c) return s(e);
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
function Ps(e, t) {
	e.replaceChildren();
	function n(t) {
		M(r(qo, { ...t }), e);
	}
	return n(t), {
		setView: n,
		destroy() {
			M(null, e);
		}
	};
}
// src/bulk.ts
var Fs = /* @__PURE__ */ new WeakMap();
function Is(e, t) {
	let n = Fs.get(e);
	if (n) return n;
	let r = Ls(e, t);
	return Fs.set(e, r), r;
}
function Ls(e, t) {
	let n = Vn(), r = {
		get length() {
			return window.sessionStorage.length;
		},
		key: (e) => window.sessionStorage.key(e),
		getItem: (e) => window.sessionStorage.getItem(e),
		setItem: (e, t) => window.sessionStorage.setItem(e, t),
		removeItem: (e) => window.sessionStorage.removeItem(e)
	}, i = Ns(n, r, () => globalThis.crypto?.randomUUID?.() || `bulk-${Date.now()}-${Math.random().toString(36).slice(2)}`), a = D(Os, {
		initialNavigation: t.navigation,
		deps: {
			api: n,
			intents: i,
			storage: r,
			adapter: oe(t.query),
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
			a.unmount(), Fs.delete(e);
		}
	});
}
function Rs(e, i) {
	let a = m(i.view), o = m(), s = D(n({ setup: () => () => r(Sn, {
		ref: o,
		navigation: a.value,
		deps: {
			api: Vn(),
			callbacks: i.callbacks
		}
	}) }));
	return s.mount(e), {
		setView(e) {
			a.value = e;
		},
		setVisible(e) {
			o.value?.setVisible(e), e && t(() => o.value?.refresh());
		},
		refresh(e = !1) {
			return o.value?.refresh(e);
		},
		destroy() {
			s.unmount();
		}
	};
}
export { Is as mountBulk, Rs as mountBulkList, Ps as mountBulkReport };
