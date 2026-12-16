import { $ as e, A as t, C as n, E as r, F as i, K as a, L as o, M as s, R as c, S as l, T as u, U as d, _ as f, a as p, at as m, c as h, d as g, f as _, ft as v, g as y, h as b, ht as x, j as S, k as C, l as w, m as T, mt as E, n as D, nt as O, o as k, pt as A, q as j, r as M, s as N, st as P, t as F, tt as I, ut as L, v as R, x as z } from "./_plugin-vue_export-helper-BjR0h-zT.js";
import { n as B, t as V } from "./usePageScroll-LtKp46lw.js";
import { n as ee, r as H, t as U } from "./ListFilterSummary-8Ot7gR5M.js";
import { t as W } from "./FilterRadio-CFw_LniE.js";
import { c as te, i as ne, l as G, o as re, r as K, s as ie, t as ae, u as q } from "./queryAdapter-swZz7aFT.js";
import { t as oe } from "./errorLabels-Rst1YDPb.js";
import { D as J, O as se, S as ce, b as le, d as ue, f as de, g as fe, h as pe, l as me, m as he, p as ge, u as _e, v as Y, y as ve } from "./ChoiceSurface-B-5fEs9P.js";
import { t as ye } from "./useNativeDialog-dX46RJjf.js";
// node_modules/reka-ui/dist/Dialog/DialogRoot.js
var [be, xe] = /*#__PURE__*/ se("DialogRoot"), Se = /* @__PURE__ */ n({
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
		let n = e, r = ce(n, "open", t, {
			defaultValue: n.defaultOpen,
			passive: n.open === void 0
		}), i = O(), a = O(), { modal: o, unmountOnHide: s } = P(n);
		return xe({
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
}), Ce = /* @__PURE__ */ n({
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
		let n = be();
		return (r, o) => (i(), y(L(de), C(t, {
			type: e.as === "button" ? "button" : void 0,
			onClick: o[0] ||= (e) => L(n).onOpenChange(!1)
		}), {
			default: a(() => [c(r.$slots, "default")]),
			_: 3
		}, 16, ["type"]));
	}
}), we = ["Enter", " "], Te = [
	"ArrowDown",
	"PageUp",
	"Home"
], Ee = [
	"ArrowUp",
	"PageDown",
	"End"
];
[...Te, ...Ee], [...we], [...we];
function De(e) {
	return e ? "open" : "closed";
}
// node_modules/reka-ui/dist/Dialog/DialogContentImpl.js
var Oe = /* @__PURE__ */ n({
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
		let n = e, r = t, o = be(), { forwardRef: u, currentElement: d } = Y();
		return o.titleId ||= he(void 0, "reka-dialog-title"), o.descriptionId ||= he(void 0, "reka-dialog-description"), s(() => {
			o.contentElement = d, J() !== document.body && (o.triggerElement.value = J());
		}), (t, s) => (i(), y(L(_e), {
			"as-child": "",
			loop: "",
			trapped: n.trapFocus,
			present: n.present,
			onMountAutoFocus: s[5] ||= (e) => r("openAutoFocus", e),
			onUnmountAutoFocus: s[6] ||= (e) => r("closeAutoFocus", e)
		}, {
			default: a(() => [l(L(ue), C({
				id: L(o).contentId,
				ref: L(u),
				as: e.as,
				"as-child": e.asChild,
				present: n.present,
				"disable-outside-pointer-events": e.disableOutsidePointerEvents,
				role: "dialog",
				"aria-describedby": L(o).descriptionId,
				"aria-labelledby": L(o).titleId,
				"data-state": L(De)(L(o).open.value)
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
}), ke = /* @__PURE__ */ n({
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
		let n = e, r = t, o = be(), s = ve(r), { forwardRef: l, currentElement: u } = Y(), f = T(() => n.present ? u.value : void 0);
		pe(f);
		let p = T(() => {
			let { present: e, ...t } = n;
			return t;
		});
		return d(() => n.present, (e, t) => {
			!e && t && o.triggerElement.value?.focus();
		}), (t, r) => (i(), y(Oe, C({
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
}), Ae = /* @__PURE__ */ n({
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
		let n = e, r = ve(t);
		Y();
		let o = be(), s = O(!1), l = O(!1), u = T(() => {
			let { present: e, ...t } = n;
			return t;
		});
		return d(() => n.present, (e, t) => {
			!e && t && (s.value || o.triggerElement.value?.focus(), s.value = !1, l.value = !1);
		}), (t, n) => (i(), y(Oe, C({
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
}), je = /* @__PURE__ */ n({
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
		let n = e, r = t, o = be(), s = ve(r), { forwardRef: l } = Y(), u = T(() => n.forceMount || !o.unmountOnHide.value);
		return (t, r) => (i(), y(L(ge), {
			present: L(o).open.value,
			"force-mount": u.value
		}, {
			default: a(({ present: r }) => [L(o).modal.value ? j((i(), y(ke, C({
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
			}, 16, ["present"])), [[N, e.forceMount || L(o).unmountOnHide.value || r]]) : j((i(), y(Ae, C({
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
}), Me = /* @__PURE__ */ n({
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
		let n = be();
		return (e, r) => (i(), y(L(de), C(t, { id: L(n).descriptionId }), {
			default: a(() => [c(e.$slots, "default")]),
			_: 3
		}, 16, ["id"]));
	}
}), Ne = /* @__PURE__ */ n({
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
		let t = e, n = be(), r = le(t.present);
		return d(() => t.present, (e) => r.value = e), Y(), (t, r) => (i(), y(L(de), {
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
}), Pe = /* @__PURE__ */ n({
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
		let t = e, n = be(), { forwardRef: r } = Y(), o = T(() => t.forceMount || !n.unmountOnHide.value);
		return (t, s) => L(n)?.modal.value ? (i(), y(L(ge), {
			key: 0,
			present: L(n).open.value,
			"force-mount": o.value
		}, {
			default: a(({ present: i }) => [j(l(Ne, C(t.$attrs, {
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
}), Fe = /* @__PURE__ */ n({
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
		return (e, n) => (i(), y(L(me), A(u(t)), {
			default: a(() => [c(e.$slots, "default")]),
			_: 3
		}, 16));
	}
}), Ie = /* @__PURE__ */ n({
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
		let t = e, n = be();
		return Y(), (e, r) => (i(), y(L(de), C(t, { id: L(n).titleId }), {
			default: a(() => [c(e.$slots, "default")]),
			_: 3
		}, 16, ["id"]));
	}
}), [Le, Re] = /*#__PURE__*/ se("AlertDialogContent"), ze = /* @__PURE__ */ n({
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
		let r = e, o = ve(n);
		Y();
		let s = O();
		return Re({ onCancelElementChange: (e) => {
			s.value = e;
		} }), (e, n) => (i(), y(L(je), C({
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
}), Be = /* @__PURE__ */ n({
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
		let t = e, n = Le(), { forwardRef: r, currentElement: o } = Y();
		return s(() => {
			n.onCancelElementChange(o.value);
		}), (e, n) => (i(), y(L(Ce), C(t, { ref: L(r) }), {
			default: a(() => [c(e.$slots, "default")]),
			_: 3
		}, 16));
	}
}), Ve = /* @__PURE__ */ n({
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
		return Y(), (e, n) => (i(), y(L(Me), A(u(t)), {
			default: a(() => [c(e.$slots, "default")]),
			_: 3
		}, 16));
	}
}), He = /* @__PURE__ */ n({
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
		return Y(), (e, n) => (i(), y(L(Pe), A(u(t)), {
			default: a(() => [c(e.$slots, "default")]),
			_: 3
		}, 16));
	}
}), Ue = /* @__PURE__ */ n({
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
		return (e, n) => (i(), y(L(me), A(u(t)), {
			default: a(() => [c(e.$slots, "default")]),
			_: 3
		}, 16));
	}
}), We = /* @__PURE__ */ n({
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
		let n = fe(e, t);
		return Y(), (e, t) => (i(), y(L(Se), C(L(n), { modal: !0 }), {
			default: a((t) => [c(e.$slots, "default", A(u(t)))]),
			_: 3
		}, 16));
	}
}), Ge = /* @__PURE__ */ n({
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
		return Y(), (e, n) => (i(), y(L(Ie), A(u(t)), {
			default: a(() => [c(e.$slots, "default")]),
			_: 3
		}, 16));
	}
}), Ke = ["aria-label", "aria-busy"], qe = { class: "cursor-pagination__layout" }, Je = {
	class: "cursor-pagination__count",
	"aria-live": "polite"
}, Ye = { class: "cursor-pagination__actions" }, Xe = ["disabled"], Ze = ["disabled"], Qe = ["disabled"], $e = /*#__PURE__*/ F(/* @__PURE__ */ n({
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
		}, [b("div", qe, [b("span", Je, "本页 " + x(e.itemCount) + " 个", 1), b("div", Ye, [
			e.hasCursor ? (i(), R("button", {
				key: 0,
				type: "button",
				class: "cursor-pagination__first",
				"data-cursor-first": "",
				disabled: e.busy,
				onClick: l
			}, "返回首页", 8, Xe)) : f("", !0),
			b("button", {
				type: "button",
				"data-cursor-previous": "",
				disabled: e.busy || !e.hasPrevious,
				onClick: s
			}, "上一页", 8, Ze),
			b("button", {
				type: "button",
				"data-cursor-next": "",
				disabled: e.busy || !e.nextCursor,
				onClick: c
			}, "下一页", 8, Qe)
		])])], 8, Ke));
	}
}), [["__scopeId", "data-v-7f440b95"]]), et = {
	plan_check: "查询套餐",
	token_refresh: "刷新 AT",
	password_setup: "补密码",
	twofa_setup: "补 2FA",
	codex_retry: "补 Codex",
	account_completion: "组合补全"
}, tt = (e) => e === "active" || e === "settling" ? "active" : [
	"paused",
	"cancel_requested",
	"stop_requested"
].includes(e) ? "warning" : "neutral", nt = {
	active: "执行中",
	paused: "已暂停",
	cancel_requested: "取消中",
	stop_requested: "停止中",
	ended: "已结束"
}, rt = {
	...nt,
	settling: "汇总中",
	completed: "已完成",
	preparing: "准备中"
}, it = [
	"success",
	"partial_success",
	"failed",
	"not_executed",
	"cancelled"
], at = [
	"attention_required",
	"request_unknown",
	"manual_reconcile",
	"unknown",
	"unconfirmed"
];
function ot(e) {
	return e && typeof e == "object" && !Array.isArray(e) ? e : {};
}
function st(e) {
	return typeof e == "number" && Number.isFinite(e) && e >= 0 ? e : null;
}
function ct(e, t = "—") {
	return e == null || e === "" ? t : String(e);
}
function lt(e, t) {
	return e.map((e) => {
		let n = ot(e.summary ?? e.counts), r = {};
		for (let [e, t] of Object.entries(n)) st(t) !== null && (r[e] = t);
		let i = st(e.target_count), a = i === 0 || Object.keys(r).length > 0;
		for (let e of at) e in r && (r.failed = (r.failed || 0) + r[e], delete r[e]);
		let o = ot(e.control), s = ot(e.operation), c = o.paused ?? e.is_paused ? "paused" : ct(o.state ?? e.control_state ?? e.state, "preparing"), l = ct(s.key ?? e.operation_key ?? e.action_key), u = e.id, d = a ? it.reduce((e, t) => e + (r[t] || 0), 0) : null, f = i === null || d === null ? null : i === 0 ? 0 : Math.min(100, Math.round(100 * d / i));
		return {
			id: u,
			name: ct(e.name ?? e.title, `批次 #${u}`),
			operation: et[l] || l,
			state: c,
			status: rt[c] || c,
			counts: r,
			known: a,
			done: d,
			total: i,
			percent: f,
			createdAt: t(e.created_at)
		};
	});
}
function ut(e) {
	let t = st(e.success_targets), n = st(e.partial_success_targets), r = st(e.failed_targets), i = st(e.attention_targets);
	i !== null && r !== null && (r += i);
	let a = t !== null && n !== null && r !== null ? t + n + r : null;
	return {
		success: t,
		partial: n,
		failed: r,
		total: a
	};
}
function dt(e, t) {
	return (100 * e / t).toFixed(1);
}
function ft(e, t) {
	let n = st(e.total_batches), r = st(e.paused_batches), i = st(e.ended_batches), a = ut(e);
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
			value: st(e.active_batches),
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
			detail: i !== null && n ? `占 ${dt(i, n)}%` : ""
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
			detail: a.failed !== null && a.total ? `占 ${dt(a.failed, a.total)}%` : ""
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
function pt(e) {
	let { success: t, partial: n, failed: r, total: i } = ut(e);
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
function mt(e) {
	return [
		["q", e.q ? `批次：${e.q}` : ""],
		["operation", e.operation ? `操作：${et[e.operation] || e.operation}` : ""],
		["state", e.state ? `状态：${nt[e.state] || e.state}` : ""],
		["date", e.created_from || e.created_to ? `创建日期：${e.created_from || "不限"} 至 ${e.created_to || "不限"}` : ""]
	].filter(([, e]) => e).map(([e, t]) => ({
		key: e,
		label: t,
		removeLabel: `移除${t}`
	}));
}
// src/features/bulk/BulkListFilters.vue?vue&type=script&setup=true&lang.ts
var ht = { class: "bl-col-name" }, gt = { class: "list-filter-actions" }, _t = ["disabled"], vt = { class: "list-filter-options" }, yt = { class: "list-filter-actions" }, bt = ["disabled"], xt = { class: "list-filter-options" }, St = { class: "list-filter-actions" }, Ct = ["disabled"], wt = { class: "bl-filter-fields" }, Tt = ["value"], Et = ["value"], Dt = { class: "list-filter-actions" }, Ot = ["disabled"], kt = /*#__PURE__*/ F(/* @__PURE__ */ n({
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
			b("th", ht, [l(H, {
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
				}, null, 512), [[k, u.value]])]), b("div", gt, [b("button", {
					type: "button",
					disabled: !e.navigation.q && !u.value,
					onClick: n[1] ||= (e) => f("q")
				}, "清除此列", 8, _t), n[25] ||= b("button", {
					class: "list-filter-primary",
					type: "submit"
				}, "完成", -1)])], 32)]),
				_: 1
			}, 8, [
				"active",
				"summary",
				"open"
			])]),
			b("th", null, [l(H, {
				label: "操作类型",
				active: !!e.navigation.operation,
				summary: L(et)[e.navigation.operation || ""] || e.navigation.operation,
				open: c.value === "operation",
				"onUpdate:open": n[9] ||= (e) => c.value = e ? "operation" : null
			}, {
				default: a(() => [b("fieldset", vt, [
					n[26] ||= b("legend", { class: "ui-sr-only" }, "操作类型", -1),
					l(W, {
						name: "bulk-list-operation",
						value: "",
						label: "全部操作",
						checked: !e.navigation.operation,
						onChange: n[3] ||= (e) => p("operation", e),
						onDone: n[4] ||= (e) => c.value = null
					}, null, 8, ["checked"]),
					(i(!0), R(g, null, o(L(et), (t, r) => (i(), y(W, {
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
				]), b("div", yt, [b("button", {
					type: "button",
					disabled: !e.navigation.operation,
					onClick: n[7] ||= (e) => f("operation")
				}, "清除此列", 8, bt), b("button", {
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
			b("th", null, [l(H, {
				label: "状态",
				active: !!e.navigation.state,
				summary: L(nt)[e.navigation.state || ""] || e.navigation.state,
				open: c.value === "state",
				"onUpdate:open": n[16] ||= (e) => c.value = e ? "state" : null
			}, {
				default: a(() => [b("fieldset", xt, [
					n[27] ||= b("legend", { class: "ui-sr-only" }, "运行状态", -1),
					l(W, {
						name: "bulk-list-state",
						value: "",
						label: "全部状态",
						checked: !e.navigation.state,
						onChange: n[10] ||= (e) => p("state", e),
						onDone: n[11] ||= (e) => c.value = null
					}, null, 8, ["checked"]),
					(i(!0), R(g, null, o(L(nt), (t, r) => (i(), y(W, {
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
				]), b("div", St, [b("button", {
					type: "button",
					disabled: !e.navigation.state,
					onClick: n[14] ||= (e) => f("state")
				}, "清除此列", 8, Ct), b("button", {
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
			b("th", null, [l(H, {
				label: "创建时间",
				active: !!(e.navigation.created_from || e.navigation.created_to),
				summary: `${e.navigation.created_from || "不限"} 至 ${e.navigation.created_to || "不限"}`,
				open: c.value === "date",
				"onUpdate:open": n[23] ||= (e) => c.value = e ? "date" : null
			}, {
				default: a(() => [b("div", wt, [
					b("label", null, [n[28] ||= z("开始日期", -1), b("input", {
						type: "date",
						value: e.navigation.created_from,
						onChange: n[17] ||= (e) => p("created_from", e.target.value),
						onKeydown: n[18] ||= h(w((e) => c.value = null, ["prevent"]), ["enter"])
					}, null, 40, Tt)]),
					b("label", null, [n[29] ||= z("截止日期", -1), b("input", {
						type: "date",
						value: e.navigation.created_to,
						onChange: n[19] ||= (e) => p("created_to", e.target.value),
						onKeydown: n[20] ||= h(w((e) => c.value = null, ["prevent"]), ["enter"])
					}, null, 40, Et)]),
					b("div", Dt, [b("button", {
						type: "button",
						disabled: !(e.navigation.created_from || e.navigation.created_to),
						onClick: n[21] ||= (e) => f("date")
					}, "清除此列", 8, Ot), b("button", {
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
}), [["__scopeId", "data-v-3d7ab418"]]), At = { class: "ui-table ui-table--sticky-end bl-table" }, jt = ["data-bulk-row"], Mt = { class: "bl-col-name" }, Nt = [
	"disabled",
	"title",
	"onClick"
], Pt = ["title"], Ft = { "data-bulk-progress": "" }, It = { class: "bl-progress-copy" }, Lt = [
	"value",
	"max",
	"aria-label"
], Rt = {
	key: 1,
	class: "bl-secondary"
}, zt = { class: "bl-results" }, Bt = ["disabled", "onClick"], Vt = ["disabled", "onClick"], Ht = { class: "bl-date" }, Ut = ["disabled", "onClick"], Wt = /*#__PURE__*/ F(/* @__PURE__ */ n({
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
		return (t, r) => (i(), R("table", At, [b("thead", null, [b("tr", null, [c(t.$slots, "default", {}, void 0, !0)])]), b("tbody", null, [(i(!0), R(g, null, o(e.rows, (t) => (i(), R("tr", {
			key: t.id,
			"data-bulk-row": t.id
		}, [
			b("td", Mt, [b("button", {
				type: "button",
				class: "ui-link bl-name",
				"data-bulk-open": "",
				disabled: e.stale,
				title: t.name,
				onClick: (e) => n("open", t.id)
			}, x(t.name), 9, Nt), b("span", {
				class: "bl-secondary",
				title: `批次 #${t.id}`
			}, "#" + x(t.id), 9, Pt)]),
			b("td", null, x(t.operation), 1),
			b("td", null, [b("span", { class: v(["ui-badge bl-status", `ui-badge--${L(tt)(t.state)}`]) }, x(t.status), 3)]),
			b("td", Ft, [t.total !== null && t.done !== null ? (i(), R(g, { key: 0 }, [b("span", It, [z(x(t.done) + " / " + x(t.total) + " ", 1), b("span", null, x(t.percent) + "%", 1)]), b("progress", {
				value: t.done,
				max: Math.max(1, t.total),
				"aria-label": `已结束 ${t.done} 个，共 ${t.total} 个`
			}, null, 8, Lt)], 64)) : (i(), R("span", Rt, x(t.total === null ? "名单准备中" : "结果待汇总"), 1))]),
			b("td", null, [b("div", zt, [b("button", {
				type: "button",
				class: "bl-result is-success",
				"data-bulk-result": "success",
				disabled: e.stale || !t.counts.success,
				onClick: (e) => n("open", t.id, "success")
			}, " 成功 " + x(t.known ? t.counts.success || 0 : "—"), 9, Bt), b("button", {
				type: "button",
				class: "bl-result is-failed",
				"data-bulk-result": "failed",
				disabled: e.stale || !t.counts.failed,
				onClick: (e) => n("open", t.id, "failed")
			}, " 失败 " + x(t.known ? t.counts.failed || 0 : "—"), 9, Vt)])]),
			b("td", Ht, x(t.createdAt), 1),
			b("td", null, [b("button", {
				type: "button",
				class: "ui-link",
				"data-bulk-report": "",
				disabled: e.stale,
				onClick: (e) => n("report", t.id)
			}, " 查看报告 ", 8, Ut)])
		], 8, jt))), 128)), e.rows.length ? f("", !0) : (i(), y(B, {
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
}), [["__scopeId", "data-v-c866425e"]]);
// src/api/bulkList.ts
function Gt(e, t) {
	let n = /* @__PURE__ */ new Date(`${e}T00:00:00`), [r, i, a] = e.split("-").map(Number);
	if (!/^\d{4}-\d{2}-\d{2}$/.test(e) || n.getFullYear() !== r || n.getMonth() + 1 !== i || n.getDate() !== a) throw Error("创建日期无效，请调整筛选条件");
	return t && n.setDate(n.getDate() + 1), n.toISOString();
}
function Kt(e) {
	let t = new URLSearchParams({ page_size: "20" });
	return e.cursor && t.set("cursor", e.cursor), e.q && t.set("q", e.q), e.operation && t.set("operation_key[]", e.operation), e.state && t.set("control_state[]", e.state), e.created_from && t.set("created_from", Gt(e.created_from, !1)), e.created_to && t.set("created_before", Gt(e.created_to, !0)), t;
}
function qt(e, t, n) {
	return e.request(`/batches?${Kt(t)}`, {
		method: "GET",
		signal: n
	});
}
function Jt(e) {
	if (!e || typeof e != "object" || Array.isArray(e)) throw Error("批次列表响应格式无效");
	return e;
}
function Yt(e) {
	let t = Jt(e);
	if (!Array.isArray(t.items)) throw Error("批次列表响应格式无效");
	let n = t.items.map((e) => {
		let t = Jt(e), n = Number.isSafeInteger(t.id) ? String(t.id) : t.id;
		if (typeof n != "string" || !/^[1-9]\d*$/.test(n)) throw Error("批次编号无效");
		return {
			...t,
			id: n
		};
	}), r = t.next_cursor ?? (t.page == null ? null : Jt(t.page).next_cursor);
	if (r != null && typeof r != "string") throw Error("批次分页响应格式无效");
	return {
		items: n,
		summary: t.summary == null ? {} : Jt(t.summary),
		nextCursor: r || null
	};
}
// src/features/bulk/useBulkList.ts
var Xt = [
	"q",
	"operation",
	"state",
	"created_from",
	"created_to"
];
function Zt(e) {
	let t = {
		tab: "bulk",
		view: "list",
		cursor: e.cursor || ""
	};
	for (let n of Xt) t[n] = e[n] || "";
	return t;
}
function Qt(t, n) {
	let r = m(Zt(t())), i = m(null), a = m([]), o = T(() => a.value.length > 0), s = O(!1), c = O(!1), l = O(""), u = !1, f, p;
	function h() {
		f?.abort(), f = void 0, p = void 0, c.value = !1;
	}
	function g(e) {
		return e.cursor === r.value.cursor && Xt.every((t) => e[t] === r.value[t]) ? !1 : (h(), r.value = e, i.value = null, l.value = "", !0);
	}
	function _(e = !1, a) {
		if (u || !s.value || t().view !== "list") return Promise.resolve();
		if (p) return e || (c.value = !0), p;
		let o = new AbortController();
		return f = o, c.value = !e || !i.value, p = (async () => {
			try {
				let t = await qt(n.api, r.value, o.signal);
				if (o.signal.aborted || a && !a()) return;
				let s = i.value, c = Yt(t);
				i.value = c, l.value = "", e && s && (s.items.length !== c.items.length || s.items.some((e, t) => e.id !== c.items[t]?.id)) && n.callbacks.notify?.("批次列表已更新");
			} catch (e) {
				if (o.signal.aborted || e instanceof Error && e.name === "AbortError") return;
				l.value = e instanceof Error ? e.message : "读取批次失败，请重试", e instanceof Error && "status" in e && e.status === 401 && !l.value.includes("登录") && (l.value += "，请重新登录后返回");
			}
		})().finally(() => {
			f === o && (f = void 0, p = void 0, c.value = !1);
		}), p;
	}
	function v(e) {
		return g(Zt({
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
		e.view === "list" ? g(Zt(e)) && (a.value = [], s.value && _()) : h();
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
var $t = ["aria-busy"], en = ["data-bulk-stat", "title"], tn = { class: "bl-kpi-value" }, nn = ["title"], rn = { key: 0 }, an = ["title"], on = ["aria-label"], sn = { class: "ui-list-toolbar bl-toolbar" }, cn = { class: "ui-list-toolbar__main bl-toolbar-main" }, ln = {
	key: 0,
	class: "ui-list-count"
}, un = {
	key: 0,
	class: "ui-list-toolbar__actions"
}, dn = ["disabled"], fn = {
	key: 1,
	class: "ui-list-feedback is-error bl-error",
	role: "alert"
}, pn = ["disabled"], mn = ["disabled"], hn = ["disabled"], gn = /*#__PURE__*/ F(/* @__PURE__ */ n({
	__name: "BulkList",
	props: {
		navigation: {},
		deps: {}
	},
	setup(e, { expose: t }) {
		let n = e, r = Qt(() => n.navigation, n.deps), { navigation: s, items: c, summary: u, nextCursor: d, loading: p, visible: m, error: h, hasPrevious: _, stale: S } = r, C = O(), w = O(), D = T(() => lt(c.value, (e) => n.deps.callbacks.formatDateTime(e))), k = T(() => mt(s.value)), A = T(() => ft(u.value, k.value.length > 0)), j = T(() => pt(u.value));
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
				b("div", tn, [b("strong", { title: e.display }, [z(x(e.display), 1), e.value === null ? f("", !0) : (i(), R("small", rn, x(e.unit), 1))], 8, nn), e.detail ? (i(), R("span", {
					key: 0,
					class: "bl-kpi-detail",
					title: e.detail
				}, x(e.detail), 9, an)) : f("", !0)]),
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
				}, null, 6))), 128))], 8, on)) : f("", !0)
			], 10, en))), 128))], 4)) : f("", !0),
			b("div", sn, [b("div", cn, [L(u).total_batches == null ? f("", !0) : (i(), R("span", ln, x(Number(L(u).total_batches).toLocaleString("zh-CN")) + " 批", 1)), l(U, {
				items: k.value,
				onRemove: L(r).removeFilter
			}, null, 8, ["items", "onRemove"])]), n.navigation.view === "list" ? (i(), R("div", un, [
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
				}, x(L(p) ? "刷新中…" : "刷新"), 9, dn),
				b("button", {
					type: "button",
					class: "ui-button ui-button--primary",
					"data-bulk-action": "new",
					"data-bulk-create": "",
					onClick: m[2] ||= (t) => e.deps.callbacks.navigate("create")
				}, "新建批次")
			])) : f("", !0)]),
			L(h) ? (i(), R("div", fn, [
				b("span", null, x(L(h)), 1),
				b("button", {
					type: "button",
					class: "ui-link",
					disabled: L(p),
					onClick: m[3] ||= (e) => L(r).refresh()
				}, "重试", 8, pn),
				L(S) && L(s).cursor ? (i(), R("button", {
					key: 0,
					class: "ui-link",
					type: "button",
					disabled: L(p),
					onClick: m[4] ||= (...e) => L(r).first && L(r).first(...e)
				}, " 返回首页", 8, mn)) : f("", !0),
				L(S) && L(_) ? (i(), R("button", {
					key: 1,
					class: "ui-link",
					type: "button",
					disabled: L(p),
					onClick: m[5] ||= (...e) => L(r).previous && L(r).previous(...e)
				}, " 上一页 ", 8, hn)) : f("", !0)
			])) : f("", !0),
			b("div", {
				ref_key: "tableHost",
				ref: w,
				class: "ui-table-scroll bl-table-wrap",
				tabindex: "0",
				role: "region",
				"aria-label": "批次列表内容"
			}, [l(Wt, {
				rows: D.value,
				stale: L(S),
				loading: L(p),
				error: L(h),
				filtered: !!k.value.length,
				onOpen: M,
				onReport: N
			}, {
				default: a(() => [l(kt, {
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
			L(S) ? f("", !0) : (i(), y($e, {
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
		], 8, $t));
	}
}), [["__scopeId", "data-v-1e4b1ced"]]);
// src/api/bulk.ts
function X(e) {
	if (typeof e != "string" || !/^[1-9]\d*$/.test(e)) throw Error("任务标识无效");
	return e;
}
var _n = class extends Error {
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
function vn(e = fetch) {
	return { async request(t, n = {}) {
		if (!t.startsWith("/") || t.startsWith("//")) throw Error("批量接口路径无效");
		let r = await e("/api/bulk" + t, {
			credentials: "same-origin",
			...n
		}), i = r.headers?.get("content-type");
		if (i && !i.includes("application/json")) throw new _n(r.status === 401 || r.redirected ? "登录已失效，请重新登录后返回。" : "服务返回了非 JSON 响应", r.status);
		let a = await r.json().catch(() => null), o = a && typeof a == "object" && !Array.isArray(a) ? a : {};
		if (!r.ok || o.ok === !1) {
			let e = o.error && typeof o.error == "object" && !Array.isArray(o.error) ? o.error : o, t = (e) => e && typeof e == "object" && !Array.isArray(e) ? e : {};
			throw new _n(String(e.message || (typeof o.error == "string" ? o.error : "") || `请求失败（HTTP ${r.status}）`), r.status, String(e.code || o.code || ""), t(e.details || o.details), typeof e.field == "string" ? e.field : null, t(e.fields || o.fields), typeof o.request_id == "string" ? o.request_id : void 0, typeof e.retryable == "boolean" ? e.retryable : void 0);
		}
		if (typeof a != "object" || !a || Array.isArray(a) || o.ok === !0 && (!o.data || typeof o.data != "object" || Array.isArray(o.data))) throw new _n("服务返回了无效 JSON 响应", r.status);
		return o.data ?? o;
	} };
}
// src/api/bulkCreateRead.ts
function yn(e) {
	return `/query-facets?query=${encodeURIComponent(e)}`;
}
function bn(e) {
	return `/selections/${encodeURIComponent(e)}?page_size=1`;
}
// src/features/bulk/contracts.ts
function xn(e, t) {
	let n = e.pending();
	return t ? n.find((e) => e.storageKey === t.storageKey && e.key === t.key) : n[0];
}
// src/features/bulk/useBulkCreate.ts
var Sn = "turb_bulk_draft_v1", Cn = "turb_bulk_selection_v1", wn = (e) => JSON.parse(JSON.stringify(e)), Tn = (e) => e && typeof e == "object" && !Array.isArray(e) ? e : {};
function En(t) {
	let n = () => ({
		name: "",
		operation_key: "plan_check",
		query: t.adapter.normalize(),
		source: null,
		parameters: {},
		max_concurrency: 10
	}), r = (e) => {
		try {
			return JSON.parse(t.storage.getItem(e) || "null");
		} catch {
			return null;
		}
	}, i = O(n()), a = O(null), o = O(null), s = O({}), c = O(null), l = O(!1), u = O(!1), d = O(!1), f = O(""), p = O(""), m = O(""), h = O(0), g = /* @__PURE__ */ new Map(), _ = /* @__PURE__ */ new Set(), v = 0, y = !1, b = !0, x = !1, S = null, C = null, w = null, E = null, D, k = T(() => o.value?.operations || []), A = T(() => k.value.find((e) => e.key === i.value.operation_key)), j = T(() => String(A.value?.effective_settings?.config_revision ?? A.value?.config_revision ?? o.value?.config_revision ?? "")), M = T(() => a.value?.state || a.value?.status || ""), N = T(() => M.value === "preparing"), P = T(() => Number(o.value?.limits?.concurrency_max) || 128), F = T(() => {
		h.value;
		try {
			return t.intents.pending();
		} catch {
			return null;
		}
	}), I = T(() => F.value?.length ?? 1), L = "原筛选条件已停用，请调整或清空条件后再创建批次。", R = T(() => i.value.requiresScopeReview && !["ready", "preparing"].includes(M.value)), z = T(() => R.value ? 0 : M.value === "ready" ? Number(a.value?.target_count ?? a.value?.total_count) : i.value.source?.kind === "ids" ? i.value.source.ids.length : i.value.source ? null : c.value), B = T(() => {
		if (R.value) return "待重新选择";
		let { source: e, query: t } = i.value;
		if (e?.kind === "ids") return `已选 ${e.ids.length} 个账号`;
		if (e?.kind === "batch_targets") return `批次 #${e.batch_id} 的固定名单`;
		let n = [];
		return t.plus_scope !== "all" && n.push(ae(t.archived, t.plus_scope)), t.filters.email && n.push(`邮箱含「${t.filters.email}」`), n.join("，") || "按当前筛选";
	}), V = T(() => R.value ? "需重新选择账号范围" : u.value ? "正在固定账号范围…" : M.value === "ready" ? "账号范围已固定" : z.value === 0 ? "没有匹配账号" : "匹配账号数量"), ee = T(() => R.value ? L : u.value ? "正在准备本批次，请稍候" : M.value === "ready" ? "将使用这份固定名单创建批次" : z.value === 0 ? "请调整账号筛选条件" : i.value.source?.kind === "batch_targets" ? "创建时沿用原批次固定名单" : i.value.source?.kind === "ids" ? "将使用已选账号创建批次" : c.value == null ? "正在统计，创建时会核对最终数量" : `当前条件匹配 ${c.value} 个账号，将全部执行`), H = T(() => A.value?.availability?.available === !1 ? `当前设置不可用：${A.value.availability.reason || Tn(A.value.availability).reason_code || "请检查配置"}。请到配置页调整。` : "");
	function U() {
		try {
			t.storage.setItem(Sn, JSON.stringify(i.value));
		} catch {}
	}
	function W() {
		try {
			a.value ? t.storage.setItem(Cn, JSON.stringify(a.value)) : t.storage.removeItem(Cn);
		} catch {}
	}
	function te(e) {
		return [e?.request_parameters, e?.parameters].some((e) => Object.keys(e || {}).some((e) => e !== "timezone_offset_min" || i.value.operation_key !== "plan_check"));
	}
	function G(e) {
		let r = Tn(e), i = t.adapter.normalize(Tn(r.query)), a = r.source && typeof r.source == "object" ? wn(r.source) : null, o = !a && !!(r.limit || i.limit), s = Object.entries(Tn(Tn(r.query).filters)).some(([e, t]) => !Object.hasOwn(i.filters, e) && (Array.isArray(t) ? t.length > 0 : !!t)), c = !a && (s || r.requiresScopeReview === !0);
		return {
			limited: o,
			draft: {
				...n(),
				name: String(r.name || ""),
				operation_key: String(r.operation_key || "plan_check"),
				query: t.adapter.normalize({
					...i,
					limit: null
				}),
				...c ? { requiresScopeReview: !0 } : {},
				source: a,
				parameters: {},
				max_concurrency: Number(r.max_concurrency ?? 10)
			}
		};
	}
	function K(e, t) {
		let n = G(e);
		i.value = n.draft;
		let r = Tn(t);
		a.value = typeof r.id == "string" ? wn(r) : null, (n.limited || te(a.value)) && (a.value = null), U(), W();
	}
	K(r(Sn), r(Cn));
	function q() {
		f.value = "", p.value = "", m.value = "";
	}
	function oe(e, t = "") {
		let n = e;
		return t + (n.message || String(e)) + (n.code ? `（${n.code}）` : "") + (n.status === 401 ? "，请重新登录后返回，草稿与请求身份已保留。" : "");
	}
	function J(e, n = "") {
		let r = e, i = oe(e, n);
		r.field ? (f.value = i, p.value = r.field) : (f.value = "", p.value = "", t.callbacks.notify(i));
	}
	let se = (e) => Tn(e).name === "AbortError";
	function ce(e) {
		b = e, e || (clearTimeout(D), _.forEach((e) => e.abort()));
	}
	async function le(e) {
		let n = new AbortController();
		_.add(n);
		try {
			let r = await t.api.request(e, { signal: n.signal });
			if (n.signal.aborted) throw new DOMException("读取已取消", "AbortError");
			return r;
		} finally {
			_.delete(n);
		}
	}
	async function ue(e = !1) {
		if (o.value && !e) return;
		let t = await le("/catalog");
		y || (o.value = t, k.value.some((e) => e.key === i.value.operation_key) || (i.value.operation_key = k.value[0]?.key || "", a.value = null, W(), U()));
	}
	async function de() {
		if (!b || y) return;
		let e = v, n = JSON.stringify(t.adapter.normalize(i.value.query)), r = g.get(n);
		if (r && t.now() - r.at < 3e4) {
			s.value = r.facets, c.value = r.matched;
			return;
		}
		c.value = null;
		let a = await le(yn(n)), o = Tn(a.facets || a), l = a.matched == null ? null : Number(a.matched);
		g.set(n, {
			facets: o,
			matched: l,
			at: t.now()
		}), g.size > 10 && g.delete(g.keys().next().value), !y && e === v && n === JSON.stringify(t.adapter.normalize(i.value.query)) && (s.value = o, c.value = l);
	}
	function fe() {
		if (clearTimeout(D), !b) return;
		let e = v;
		D = setTimeout(() => {
			de().catch((t) => {
				!se(t) && !y && e === v && J(t, "筛选选项更新失败：");
			});
		}, 350);
	}
	function pe() {
		v++, E = null, u.value = !1, a.value = null, W();
	}
	function me(e) {
		pe(), clearTimeout(D), K(wn(e), null), c.value = null, q(), x && fe();
	}
	function he(e, t) {
		u.value || (e === "name" ? i.value.name = String(t) : i.value.max_concurrency = Number(t), U());
	}
	function ge(e) {
		u.value || i.value.operation_key === e || (i.value.operation_key = e, pe(), q(), U());
	}
	function _e(e) {
		if (u.value) return;
		let n = t.adapter.normalize({
			...e,
			limit: null
		});
		JSON.stringify(n) !== JSON.stringify(i.value.query) && (i.value.query = n, delete i.value.requiresScopeReview, c.value = null, pe(), q(), U(), fe());
	}
	function Y(e, t) {
		let n = wn(i.value.query);
		[
			"q",
			"archived",
			"date_from",
			"date_to",
			"plan"
		].includes(e) ? Object.assign(n, { [e]: t }) : Object.assign(n.filters, { [e]: t }), _e(n);
	}
	function ve(e) {
		e === "plus_scope" ? _e({
			...i.value.query,
			plus_scope: "all"
		}) : e === "date" ? _e({
			...i.value.query,
			date_from: "",
			date_to: ""
		}) : Y(e, e === "archived" ? "0" : [
			"q",
			"email",
			"id"
		].includes(e) ? "" : []);
	}
	function ye() {
		u.value || (i.value.source = null, i.value.query = t.adapter.normalize(), delete i.value.requiresScopeReview, c.value = null, pe(), q(), U(), fe());
	}
	function be(e, n) {
		return t.callbacks.facetLabel?.(e, n) || n;
	}
	function xe(e) {
		let t = ne.find((t) => t.key === e);
		if (!t || t.kind !== "enum") return [];
		let n = o.value?.query_schema?.fields, r = Array.isArray(n) ? n.map(Tn).find((t) => t.key === e) : void 0, a = r?.options ?? r?.enum ?? r?.values, c = s.value[e], l = e === "promotion" ? c ?? [] : c ?? (Array.isArray(a) ? a : []), u = e !== "promotion" && c == null && Array.isArray(a), d = e === "promotion" ? { promotion: l.map((e) => {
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
		return re(i.value.query, d, t, be);
	}
	function Se(e) {
		return xe(e).flatMap((e) => e.options);
	}
	let Ce = T(() => {
		let e = i.value.query, t = ie(e, be, s.value);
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
	function we() {
		let e = A.value?.parameter_schema;
		return e?.timezone_offset_min || Tn(e?.properties).timezone_offset_min ? { timezone_offset_min: (/* @__PURE__ */ new Date()).getTimezoneOffset() } : {};
	}
	async function Te() {
		if (!a.value || !b || y) return;
		let e = X(a.value.id), t = v, n = await le(bn(e));
		y || t !== v || a.value?.id !== e || (a.value = {
			...a.value,
			...n
		}, W());
	}
	async function Ee() {
		if (b && !y) {
			if (S) return S;
			if (!x) return l.value = !0, S = (async () => {
				try {
					if (await ue(), y || !b) return;
					let e = v;
					try {
						await de();
					} catch (t) {
						if (se(t)) return;
						e === v && J(t, "筛选选项读取失败：");
					}
					!y && e === v && a.value && await Te(), x = !0;
				} catch (e) {
					!se(e) && !y && J(e, "读取配置失败：");
				} finally {
					l.value = !1, S = null;
				}
			})(), S;
		}
	}
	async function De(e, n) {
		if (se(e) || y || n !== v) return;
		E = null, u.value = !1;
		let r = e;
		if (r.code === "selection_consumed" && r.details?.existing_batch_id) q(), m.value = String(r.details.existing_batch_id), t.callbacks.notify(`${oe(e, "创建失败：")}，批次 #${m.value}`);
		else if (["config_revision_changed", "selection_settings_mismatch"].includes(r.code)) {
			a.value = null, W(), f.value = "", p.value = "";
			try {
				await ue(!0);
			} catch (e) {
				J(e, "配置读取失败：");
			}
			!y && n === v && t.callbacks.notify("配置已更新，请重新创建批次。");
		} else r.code === "selection_expired" && (a.value = null, W()), J(e, "创建失败：");
	}
	async function Oe() {
		let e = E;
		if (!e || e.epoch !== v || w === v || y || !b) return;
		let n = v;
		w = n;
		try {
			if (M.value === "preparing") return;
			let r = a.value;
			if (!r || M.value !== "ready") throw new _n(r?.error?.message || r?.error_detail?.message || "账号范围准备失败，请重试", 0, r?.error_code || "selection_preparation_failed");
			if (Number(r.target_count ?? r.total_count) <= 0) throw new _n("没有匹配账号，请调整筛选条件", 0, "selection_empty");
			let o = A.value;
			if (!o) throw new _n("没有可用的批量操作", 0, "operation_unavailable");
			let s = {
				name: i.value.name,
				selection_id: X(r.id),
				selection_revision: r.selection_revision,
				operation: {
					key: o.key,
					version: o.version || 1
				},
				expected_config_revision: r.config_revision || j.value,
				parameters: r.request_parameters || we(),
				execution: {
					max_concurrency: Number(i.value.max_concurrency),
					start_paused: e.paused
				}
			}, c = await t.intents.submit("create", "/batches", s), l = X(c.id || c.batch_id);
			if (y || n !== v) {
				t.callbacks.notify(`原批次 #${l} 已创建${e.paused ? "并暂停" : ""}`);
				return;
			}
			a.value = null, W(), E = null, u.value = !1, t.callbacks.notify(b ? e.paused ? "批次已创建并暂停，可在详情继续执行" : "批次已受理，正在后台提交目标" : `原批次 #${l} 已创建${e.paused ? "并暂停" : ""}`), b && t.callbacks.navigate("detail", { batch_id: l });
		} catch (e) {
			await De(e, n);
		} finally {
			h.value++, w === n && (w = null);
		}
	}
	async function ke(e = !1) {
		if (u.value || d.value || y || !b) return;
		q();
		let n = Number(i.value.max_concurrency);
		if (!Number.isInteger(n) || n < 1 || n > P.value) {
			J(new _n(`本批并发上限需为 1–${P.value} 的整数`, 0, "invalid_concurrency", {}, "max_concurrency"));
			return;
		}
		if (i.value.name.length > 120) {
			J(new _n("批次名称最多 120 个字符", 0, "invalid_name", {}, "name"));
			return;
		}
		if (!A.value) {
			J(new _n("请先读取可用的批量操作", 0, "operation_unavailable"));
			return;
		}
		te(a.value) && (a.value = null, W());
		let r = v;
		E = {
			epoch: r,
			paused: e
		}, u.value = !0;
		try {
			if (!["ready", "preparing"].includes(M.value)) {
				if (i.value.requiresScopeReview) throw new _n(L, 0, "query_invalid");
				let e = A.value, n = {
					operation: {
						key: e.key,
						version: e.version || 1
					},
					source: wn(i.value.source || {
						kind: "query",
						query: t.adapter.normalize({
							...i.value.query,
							limit: null
						})
					}),
					parameters: we(),
					expected_config_revision: j.value
				}, o = await t.intents.submit("selection", "/selections", n);
				if (y || r !== v) return;
				a.value = {
					...o,
					request_parameters: n.parameters,
					config_revision: n.expected_config_revision
				}, W(), U();
			}
			M.value === "preparing" && await Te(), !y && r === v && await Oe();
		} catch (e) {
			await De(e, r);
		} finally {
			h.value++;
		}
	}
	async function Ae(e = !1) {
		if (y || !b) return;
		if (C?.epoch === v) return C.promise;
		let t = v, n = (async () => {
			let n = !x;
			if (n && await Ee(), !y && b && x && t === v) try {
				e && await ue(!0), n || (a.value ? await Te() : await de()), t === v && await Oe();
			} catch (e) {
				!se(e) && t === v && (E ? await De(e, t) : J(e, "读取账号范围失败："));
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
	function je(e, t) {
		let r = Tn(e.source), i = Tn(e.operation), a = r.kind === "query" ? Tn(r.query) : {}, o = {
			...n(),
			operation_key: String(i.key || "plan_check"),
			query: a,
			source: r.kind === "query" ? null : r
		};
		pe(), K(o, {
			...t,
			request_parameters: Tn(e.parameters),
			config_revision: e.expected_config_revision
		});
	}
	async function Me(e) {
		if (d.value || u.value || y) return;
		d.value = !0, q();
		let n = v;
		try {
			let r = xn(t.intents, e);
			if (!r) return;
			let i = await t.intents.recover(r);
			if (y || n !== v || !b) {
				t.callbacks.notify(r.path === "/batches" ? `原批次 #${X(i.id || i.batch_id)} 已创建` : "原请求回执已找回，当前草稿保留。");
				return;
			}
			if (r.path === "/selections") je(r.body, i), t.callbacks.navigate("create"), t.callbacks.notify("已找回原账号范围，新批次使用配置页已保存的设置。");
			else if (r.path === "/batches") a.value = null, W(), t.callbacks.navigate("detail", { batch_id: X(i.id || i.batch_id) });
			else {
				let e = r.path.match(/^\/batches\/(\d+)\//);
				e && t.callbacks.navigate("detail", { batch_id: X(e[1]) }), t.callbacks.notify("原请求回执已找回。");
			}
		} catch (e) {
			J(e, "找回请求失败：");
		} finally {
			d.value = !1, h.value++;
		}
	}
	return e(() => {
		y = !0, v++, clearTimeout(D), _.forEach((e) => e.abort()), _.clear(), E = null;
	}), {
		draft: i,
		selection: a,
		catalog: o,
		facets: s,
		matched: c,
		loading: l,
		creating: u,
		recovering: d,
		error: f,
		errorField: p,
		existingBatchId: m,
		operations: k,
		operation: A,
		configRevision: j,
		selectionState: M,
		needsRefresh: N,
		concurrencyMax: P,
		pendingCount: I,
		pendingReceipts: F,
		count: z,
		scopeLabel: B,
		summary: V,
		hint: ee,
		availabilityWarning: H,
		chips: Ce,
		accountFilters: ne,
		filterOptionGroups: xe,
		initialize: Ee,
		refresh: Ae,
		recover: Me,
		restoreSelectionRequest: je,
		loadFacets: de,
		applySeed: me,
		setVisible: ce,
		setDraftField: he,
		setOperation: ge,
		setQueryField: Y,
		clearFilter: ve,
		clearFilters: ye,
		filterOptions: Se,
		createBatch: ke,
		clearError: q
	};
}
// src/features/bulk/BulkScopeFilter.vue?vue&type=script&setup=true&lang.ts
var Dn = [
	"data-filter-field",
	"disabled",
	"aria-label"
], On = {
	key: 0,
	"data-filter-count": ""
}, kn = ["data-scope-panel"], An = /*#__PURE__*/ F(/* @__PURE__ */ n({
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
		return (t, n) => (i(), y(H, {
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
				e.count ? (i(), R("span", On, x(e.count), 1)) : f("", !0),
				n[0] ||= b("svg", {
					viewBox: "0 0 16 16",
					"aria-hidden": "true"
				}, [b("path", { d: "m4 6 4 4 4-4" })], -1)
			], 10, Dn)]),
			default: a(() => [b("div", {
				class: "bulk-scope-fields",
				"data-scope-panel": e.field
			}, [c(t.$slots, "default", {}, void 0, !0)], 8, kn)]),
			_: 3
		}, 8, [
			"skip-restore",
			"label",
			"open"
		]));
	}
}), [["__scopeId", "data-v-380b3484"]]), jn = {
	plan_check: "查套餐",
	token_refresh: "刷新 AT",
	password_setup: "补密码",
	twofa_setup: "补 2FA",
	codex_retry: "补 Codex",
	account_completion: "组合补全"
}, Z = (e) => typeof e == "object" && e && !Array.isArray(e) ? e : {}, Mn = (e) => Array.isArray(e) ? e.map(Z) : [], Nn = (e) => jn[String(e)] || String(e || "—");
function Q(e) {
	if (typeof e != "number" && (typeof e != "string" || !e.trim())) return null;
	let t = Number(e);
	return Number.isFinite(t) && t >= 0 ? t : null;
}
var $ = (e) => Q(e) === null ? "—" : Math.floor(Number(e)).toLocaleString("zh-CN");
function Pn(e) {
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
function Fn(e) {
	let t = Z(e.view);
	if (t.kind !== "round") return "当前结果 · 每个账号取最近一轮";
	let n = Q(t.round_no);
	return n === null || !Number.isSafeInteger(n) || n < 1 ? "所选轮次 · 固定名单" : n === 1 ? "首轮名单" : `重跑 ${n - 1} · 固定名单`;
}
var In = {
	free: "Free",
	plus: "Plus",
	pro: "Pro",
	team: "Team",
	business: "Business",
	enterprise: "Enterprise",
	go: "Go",
	unknown: "尚未确认"
}, Ln = {
	free_trial: "免费试用",
	half_price: "半价优惠",
	discount: "折扣优惠",
	other_discount: "其他折扣",
	other_promo: "其他优惠"
};
function Rn(e, t, n) {
	let r = typeof t == "string" ? t : "";
	return Object.hasOwn(e, r) ? e[r] : r || n;
}
var zn = (e) => Rn(In, e, "尚未确认"), Bn = (e) => Rn(Ln, e, "其他优惠");
function Vn(e, t) {
	return `${Math.max(0, Math.min(100, t > 0 ? (Q(e) || 0) / t * 100 : 0))}%`;
}
var Hn = {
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
	...Ln
})) Hn[`account.plus_offer.${e}`] = `优惠 · ${t}`;
for (let [e, t] of Object.entries({
	unchanged: "优惠未变化",
	new_offer: "新增优惠",
	offer_removed: "优惠消失",
	changed: "优惠变化",
	not_comparable: "历史条件不可比较"
})) Hn[`account.comparison.${e}`] = t;
for (let [e, t] of Object.entries({
	password: "密码",
	twofa: "2FA",
	codex: "Codex",
	access_token: "AT",
	plan_check: "套餐"
})) Hn[`step.${e}.confirmed`] = `${t} · 已完成`, Hn[`step.${e}.pending`] = `${t} · 待完成`;
function Un(e) {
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
			let e = Rn(Hn, a, a), s = t ? `${t} · ${e}` : e;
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
var Wn = {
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
}, Gn = [
	"attention_required",
	"request_unknown",
	"manual_reconcile",
	"unknown",
	"unconfirmed"
], Kn = (e) => "is-" + (Gn.includes(String(e)) ? "failed" : String(e || "preparing")), qn = (e) => {
	let t = Kn(e).slice(3);
	return t === "success" ? "success" : t === "failed" ? "danger" : [
		"attention_required",
		"partial_success",
		"paused"
	].includes(t) ? "warning" : [
		"running",
		"active",
		"preparing"
	].includes(t) ? "active" : "neutral";
}, Jn = (e) => Wn[Gn.includes(String(e)) ? "failed" : String(e)] || String(e || "—"), Yn = (e) => String(Z(e?.operation).key || e?.operation_key || e?.action_key || "");
function Xn(e) {
	let t = {};
	for (let [n, r] of Object.entries(Z(e))) {
		let e = Gn.includes(n) ? "failed" : n;
		t[e] = (t[e] || 0) + (Q(r) || 0);
	}
	return t;
}
var Zn = (e) => X(e.canonical_target_id || e.target_id || e.id);
function Qn(e) {
	return e == null || e === "" ? null : X(e);
}
function $n(e) {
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
		let t = [`查询${Jn(e.query_outcome)}`];
		return e.account_plan_type && t.push(`套餐 ${e.account_plan_type}`), e.confirmed_no_offer ? t.push("本次确认无优惠") : e.plus_offer_kind && e.plus_offer_kind !== "unknown" && t.push(Bn(e.plus_offer_kind)), e.comparison && e.comparison !== "not_comparable" && t.push({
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
function er(e) {
	let t = Z(e.result), n = Z(t.result || e.result_summary || t), r = Z(e.reason || t.reason || e.error || e.error_info), i = Z(e.display_snapshot || e.display), a = Z(e.execution), o = Mn(e.owned_runs)[0] || {}, s = Zn(e), c = Qn(e.account_id || i.account_id || i.id || e.entity_id) || s, l = String(i.email || e.email || `账号 #${c}`), u = String(n.summary || n.message || e.result_label || e.summary_text || $n(n) || "等待本轮结果"), d = String(r.summary || r.cause_summary || r.label || r.message || e.reason_label || e.reason_code || r.code || ""), f = [r.summary || r.cause_summary || r.message || e.error_message || d, r.display_code || r.code || e.reason_code].filter(Boolean).join("\n"), p = String(e.stage_label || e.current_stage_label || e.stage || "").trim(), m = Object.entries(Z(n.capabilities)).map(([e, t]) => `${Nn(e)}：${Jn(Z(t).state || Z(t).status)}`).join("\n"), h = e.state || e.outcome || e.status;
	return {
		id: s,
		accountId: c,
		account: l,
		summary: u,
		summaryShort: tr(n, h, u),
		reason: d,
		reasonShort: d ? oe({
			...r,
			code: r.code || e.reason_code
		}) === "执行异常" && [...d].length <= 10 ? d : oe({
			...r,
			code: r.code || e.reason_code
		}) : "",
		reasonContent: f,
		stage: p,
		capabilities: m,
		state: Jn(h),
		stateKey: h,
		taskId: Qn(e.task_id || e.owned_task_id || a.task_id || o.task_id),
		runId: Qn(e.owned_run_id || e.run_id || a.run_id || o.run_id),
		blockerTaskId: Qn(e.blocker_task_id)
	};
}
function tr(e, t, n) {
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
	let r = Jn(t);
	return [...r].length <= 10 && r !== "—" ? r : "结果见详情";
}
// src/features/bulk/BulkReceiptRecovery.vue?vue&type=script&setup=true&lang.ts
var nr = {
	key: 0,
	class: "bulk-notice bulk-recovery",
	"data-bulk-recovery": ""
}, rr = { role: "status" }, ir = ["value", "disabled"], ar = ["value"], or = ["disabled"], sr = { key: 1 }, cr = /*#__PURE__*/ F(/* @__PURE__ */ n({
	__name: "BulkReceiptRecovery",
	props: {
		pending: {},
		disabled: { type: Boolean },
		recovering: { type: Boolean }
	},
	emits: ["recover"],
	setup(e, { emit: t }) {
		let n = e, r = t, a = O(""), s = T(() => n.pending?.find((e) => e.storageKey === a.value) ?? n.pending?.[0]), c = T(() => {
			let e = s.value?.body, t = Z(e?.selection).target_ids ?? Z(e?.source).ids;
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
				return `固定名单 · ${Nn(Z(t.operation).key)} · ${e}`;
			}
			let i = e.match(/^\/batches\/(\d+)\/(control|rounds)$/);
			if (!i) return e;
			let a = n.round_id ?? Z(t.scope).round_id, o = [`批次 #${i[1]}`, a && `轮次 #${a}`];
			if (i[2] === "control") return [...o, l[String(t.action)] || t.action].filter(Boolean).join(" · ");
			let s = Array.isArray(r.target_ids) ? u(r.target_ids) : "", c = Array.isArray(r.states) ? r.states.map(Jn).join("、") : "", d = Array.isArray(r.reason_codes) ? r.reason_codes.join("、") : "";
			return [
				...o,
				"重跑",
				s,
				c,
				d
			].filter(Boolean).join(" · ");
		}
		return (t, n) => e.pending === null || e.pending.length ? (i(), R("div", nr, [
			b("span", rr, x(e.pending === null ? "暂时无法读取待找回的请求。" : `有 ${e.pending.length} 个请求未收到回执，草稿已保留。`), 1),
			e.pending && e.pending.length > 1 ? (i(), R("select", {
				key: 0,
				"aria-label": "待找回的请求",
				value: s.value?.storageKey,
				disabled: e.disabled,
				onChange: n[0] ||= (e) => a.value = e.target.value
			}, [(i(!0), R(g, null, o(e.pending, (e, t) => (i(), R("option", {
				key: e.storageKey,
				value: e.storageKey
			}, x(t + 1) + ". " + x(d(e)), 9, ar))), 128))], 40, ir)) : f("", !0),
			b("button", {
				type: "button",
				class: "jobs-tb-btn",
				disabled: e.disabled,
				onClick: n[1] ||= (e) => r("recover", s.value)
			}, x(e.recovering ? "正在找回…" : "找回原请求"), 9, or),
			e.pending && e.pending.length > 1 && c.value.length > 3 ? (i(), R("details", sr, [b("summary", null, "查看所选请求的完整名单（" + x(c.value.length) + " 个）", 1), b("p", null, x(c.value.map((e) => `#${e}`).join("、")), 1)])) : f("", !0)
		])) : f("", !0);
	}
}), [["__scopeId", "data-v-dbf3d4c9"]]), lr = {
	key: 0,
	class: "bulk-empty",
	role: "status"
}, ur = ["aria-busy"], dr = { class: "bulk-create-main" }, fr = { class: "bulk-card bulk-create-card" }, pr = { class: "bulk-step-head" }, mr = {
	class: "bulk-operation-grid",
	role: "radiogroup",
	"aria-label": "批量操作"
}, hr = ["title"], gr = [
	"value",
	"checked",
	"disabled",
	"onChange"
], _r = {
	viewBox: "0 0 24 24",
	fill: "none",
	stroke: "currentColor",
	"stroke-width": "1.6",
	"stroke-linecap": "round",
	"stroke-linejoin": "round",
	"aria-hidden": "true"
}, vr = ["d"], yr = { class: "bulk-card bulk-create-card" }, br = {
	key: 0,
	class: "bulk-error bulk-operation-warning",
	"data-bulk-operation-warning": ""
}, xr = { class: "bulk-batch-fields" }, Sr = { class: "bulk-field bulk-name-field" }, Cr = [
	"value",
	"disabled",
	"aria-invalid",
	"aria-describedby"
], wr = { class: "bulk-field" }, Tr = [
	"max",
	"value",
	"disabled",
	"aria-invalid",
	"aria-describedby"
], Er = {
	class: "bulk-card bulk-create-card",
	"data-bulk-account-scope": ""
}, Dr = { class: "bulk-step-head" }, Or = ["disabled"], kr = {
	key: 0,
	class: "bulk-source-banner"
}, Ar = ["disabled"], jr = { "data-bulk-filters": "" }, Mr = { class: "bulk-query-top" }, Nr = { class: "bulk-field bulk-query-search" }, Pr = ["value", "disabled"], Fr = { class: "bulk-field" }, Ir = ["value", "disabled"], Lr = { class: "bulk-field" }, Rr = ["value", "disabled"], zr = { class: "bulk-field" }, Br = ["value", "disabled"], Vr = { class: "bulk-field" }, Hr = ["value", "disabled"], Ur = {
	class: "bulk-column-filters",
	"aria-label": "账号列筛选"
}, Wr = {
	key: 0,
	class: "bulk-field"
}, Gr = [
	"data-query-filter",
	"value",
	"disabled",
	"onInput"
], Kr = ["aria-label"], qr = {
	key: 0,
	class: "bulk-filter-group-title"
}, Jr = {
	key: 0,
	class: "bulk-muted"
}, Yr = {
	class: "bulk-query-chips",
	"data-query-chips": "",
	"aria-label": "已选账号条件"
}, Xr = [
	"data-clear-query",
	"aria-label",
	"disabled",
	"onClick"
], Zr = {
	key: 0,
	class: "bulk-filter-empty"
}, Qr = { class: "bulk-card bulk-create-side" }, $r = { class: "bulk-side-sticky" }, ei = { class: "bulk-side-heading" }, ti = { "data-bulk-create-summary": "" }, ni = {
	class: "bulk-side-big",
	"data-bulk-side-count": "",
	role: "status",
	"aria-live": "polite",
	"aria-atomic": "true"
}, ri = {
	class: "bulk-side-hint",
	"data-bulk-create-hint": ""
}, ii = { class: "bulk-side-meta" }, ai = { "data-bulk-side-operation": "" }, oi = { "data-bulk-side-scope": "" }, si = { "data-bulk-side-concurrency": "" }, ci = {
	key: 0,
	class: "bulk-side-warning",
	"data-bulk-side-warning": ""
}, li = {
	key: 1,
	id: "bulkCreateError",
	class: "bulk-error",
	"data-bulk-action-error": "",
	role: "alert"
}, ui = { class: "bulk-side-actions" }, di = ["disabled"], fi = ["disabled"], pi = /*#__PURE__*/ F(/* @__PURE__ */ n({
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
		let r = e, c = En(r.deps), { draft: u, loading: p, creating: m, recovering: h, error: _, errorField: v, existingBatchId: S, operations: C, operation: E, concurrencyMax: D, pendingReceipts: k, count: A, scopeLabel: M, summary: P, hint: F, availabilityWarning: I, chips: B, needsRefresh: V } = c, ee = O(), H = O(""), U = T(() => m.value || h.value), W = c.accountFilters.filter((e) => !["email", "date"].includes(e.key)), ne = {
			plan_check: "套餐与优惠",
			token_refresh: "获取最新访问令牌",
			password_setup: "补充登录密码",
			twofa_setup: "启用验证器",
			codex_retry: "获取授权凭证",
			account_completion: "完成已配置的项目"
		}, re = {
			plan_check: "M4 5h16v14H4z M4 10h16 M8 14h3",
			token_refresh: "M20 7v5h-5 M4 17v-5h5 M6 8a7 7 0 0 1 12-2l2 2 M4 16l2 2a7 7 0 0 0 12-2",
			password_setup: "M8 11V7a4 4 0 0 1 8 0v4 M6 11h12v10H6z M12 15v2",
			twofa_setup: "M12 3l8 4v5c0 5-8 9-8 9s-8-4-8-9V7z M8 12l3 3 5-6",
			codex_retry: "M8 7l-5 5 5 5 M16 7l5 5-5 5 M14 4l-4 16",
			account_completion: "M9 5h11 M9 12h11 M9 19h11 M3 5h1 M3 12h1 M3 19h1"
		};
		function K(e) {
			return e.target.value;
		}
		function ie(e, t, n) {
			let r = new Set(te(u.value.query, e));
			n ? r.add(t) : r.delete(t), c.setQueryField(e, [...r]);
		}
		return d(() => [U.value, !!u.value.source], ([e, t]) => {
			(e || t) && (H.value = "");
		}), d(() => r.seed, (e) => {
			e && c.applySeed(e);
		}, { immediate: !0 }), d(() => r.visible, (e) => {
			c.setVisible(e), e || (H.value = "");
		}, { immediate: !0 }), d(v, async (e) => {
			e && (await t(), Array.from(ee.value?.querySelectorAll("[name],[data-query],[data-query-filter]") || []).find((t) => (t.name || t.dataset.query || t.dataset.queryFilter) === e)?.focus({ preventScroll: !0 }));
		}), s(() => {
			r.visible && c.initialize();
		}), n({
			refresh: c.refresh,
			recover: c.recover,
			restoreSelectionRequest: c.restoreSelectionRequest,
			setVisible: c.setVisible,
			needsRefresh: V
		}), (t, n) => L(p) && !L(C).length ? (i(), R("div", lr, "正在读取操作和筛选配置…")) : (i(), R("form", {
			key: 1,
			ref_key: "form",
			ref: ee,
			"data-bulk-create-form": "",
			class: "bulk-create-form",
			novalidate: "",
			"aria-busy": U.value,
			onSubmit: n[15] ||= w((e) => L(c).createBatch(), ["prevent"])
		}, [b("div", dr, [
			b("section", fr, [b("div", pr, [
				n[16] ||= b("span", { class: "bulk-step-no" }, "1", -1),
				n[17] ||= b("div", null, [b("h3", null, "选择操作"), b("p", { class: "bulk-section-note" }, "本次要对账号做什么")], -1),
				b("button", {
					type: "button",
					class: "bulk-link",
					"data-bulk-action": "list",
					onClick: n[0] ||= (t) => e.deps.callbacks.navigate("list")
				}, "← 返回批次列表")
			]), b("div", mr, [(i(!0), R(g, null, o(L(C), (e) => (i(), R("label", {
				key: e.key,
				class: "bulk-operation",
				title: e.availability?.available === !1 ? e.availability.reason || "当前不可用" : ""
			}, [
				b("input", {
					type: "radio",
					name: "operation_key",
					value: e.key,
					checked: L(u).operation_key === e.key,
					disabled: U.value,
					required: "",
					onChange: (t) => L(c).setOperation(e.key)
				}, null, 40, gr),
				(i(), R("svg", _r, [b("path", { d: re[e.key] || re.account_completion }, null, 8, vr)])),
				b("span", null, [b("strong", null, x(e.label || e.key), 1), b("small", null, x(ne[e.key] || "批量账号操作"), 1)]),
				n[18] ||= b("span", {
					class: "bulk-operation-check",
					"aria-hidden": "true"
				}, "✓", -1)
			], 8, hr))), 128))])]),
			b("section", yr, [
				n[21] ||= b("div", { class: "bulk-step-head" }, [b("span", { class: "bulk-step-no" }, "2"), b("div", null, [b("h3", null, "批次设置")])], -1),
				L(I) ? (i(), R("p", br, x(L(I)), 1)) : f("", !0),
				b("div", xr, [b("label", Sr, [n[19] ||= z("批次名称", -1), b("input", {
					name: "name",
					maxlength: "120",
					value: L(u).name,
					placeholder: "留空自动命名",
					disabled: U.value,
					"aria-invalid": L(v) === "name" || void 0,
					"aria-describedby": L(v) === "name" ? "bulkCreateError" : void 0,
					onInput: n[1] ||= (e) => L(c).setDraftField("name", K(e))
				}, null, 40, Cr)]), b("label", wr, [n[20] ||= z("本批并发上限", -1), b("input", {
					name: "max_concurrency",
					type: "number",
					min: "1",
					max: L(D),
					step: "1",
					value: L(u).max_concurrency,
					required: "",
					disabled: U.value,
					"aria-invalid": L(v) === "max_concurrency" || void 0,
					"aria-describedby": L(v) === "max_concurrency" ? "bulkCreateError" : void 0,
					onInput: n[2] ||= (e) => L(c).setDraftField("max_concurrency", K(e))
				}, null, 40, Tr)])])
			]),
			b("section", Er, [
				b("div", Dr, [
					n[22] ||= b("span", { class: "bulk-step-no" }, "3", -1),
					n[23] ||= b("div", null, [b("h3", null, "账号范围"), b("p", { class: "bulk-section-note" }, "与账号列表使用同一套筛选")], -1),
					b("button", {
						type: "button",
						class: "bulk-link",
						"data-bulk-action": "clear-filters",
						disabled: U.value,
						onClick: n[3] ||= (...e) => L(c).clearFilters && L(c).clearFilters(...e)
					}, "清空条件", 8, Or)
				]),
				L(u).source ? (i(), R("div", kr, [b("span", null, x(L(u).source.kind === "ids" ? "使用已选账号" : `沿用批次 #${L(u).source.batch_id} 的账号名单`), 1), b("button", {
					type: "button",
					class: "bulk-link",
					"data-bulk-action": "use-query",
					disabled: U.value,
					onClick: n[4] ||= (...e) => L(c).clearFilters && L(c).clearFilters(...e)
				}, "改为按条件筛选", 8, Ar)])) : f("", !0),
				j(b("div", jr, [
					b("div", Mr, [
						b("label", Nr, [n[24] ||= b("span", { class: "bulk-sr-only" }, "邮箱或姓名", -1), b("input", {
							"data-query": "email",
							type: "search",
							value: L(u).query.filters.email,
							autocomplete: "off",
							placeholder: "搜索邮箱或姓名",
							disabled: U.value,
							onInput: n[5] ||= (e) => L(c).setQueryField("email", K(e))
						}, null, 40, Pr)]),
						l(An, {
							field: "date",
							label: "创建日期",
							current: H.value,
							"onUpdate:current": n[8] ||= (e) => H.value = e,
							disabled: U.value,
							active: !!(L(u).query.date_from || L(u).query.date_to)
						}, {
							default: a(() => [b("label", Fr, [n[25] ||= z("创建日期从 ", -1), b("input", {
								"data-query": "date_from",
								type: "date",
								value: L(u).query.date_from,
								disabled: U.value,
								onInput: n[6] ||= (e) => L(c).setQueryField("date_from", K(e))
							}, null, 40, Ir)]), b("label", Lr, [n[26] ||= z("创建日期至（含当天） ", -1), b("input", {
								"data-query": "date_to",
								type: "date",
								value: L(u).query.date_to,
								disabled: U.value,
								onInput: n[7] ||= (e) => L(c).setQueryField("date_to", K(e))
							}, null, 40, Rr)])]),
							_: 1
						}, 8, [
							"current",
							"disabled",
							"active"
						]),
						l(An, {
							field: "more",
							label: "更多查询",
							current: H.value,
							"onUpdate:current": n[11] ||= (e) => H.value = e,
							disabled: U.value,
							active: !!L(u).query.q || L(u).query.archived !== "0"
						}, {
							default: a(() => [b("label", zr, [n[27] ||= z("高级搜索 ", -1), b("input", {
								"data-query": "q",
								type: "search",
								value: L(u).query.q,
								placeholder: "如：协议 jp",
								autocomplete: "off",
								disabled: U.value,
								onInput: n[9] ||= (e) => L(c).setQueryField("q", K(e))
							}, null, 40, Br)]), b("label", Vr, [n[29] ||= z("归档范围 ", -1), b("select", {
								"data-query": "archived",
								value: L(u).query.archived,
								disabled: U.value,
								onChange: n[10] ||= (e) => L(c).setQueryField("archived", K(e))
							}, [...n[28] ||= [
								b("option", { value: "0" }, "未归档", -1),
								b("option", { value: "only" }, "仅归档", -1),
								b("option", { value: "all" }, "全部", -1)
							]], 40, Hr)])]),
							_: 1
						}, 8, [
							"current",
							"disabled",
							"active"
						])
					]),
					b("div", Ur, [(i(!0), R(g, null, o(L(W), (e) => (i(), y(An, {
						key: e.key,
						field: e.key,
						label: e.label,
						current: H.value,
						"onUpdate:current": n[12] ||= (e) => H.value = e,
						disabled: U.value,
						count: L(te)(L(u).query, e.key).length,
						active: e.kind === "text" && !!L(G)(L(u).query, e.key)
					}, {
						default: a(() => [e.kind === "text" ? (i(), R("label", Wr, [z(x(e.label) + " ", 1), b("input", {
							"data-query-filter": e.key,
							value: L(G)(L(u).query, e.key),
							inputmode: "numeric",
							placeholder: "输入账号 ID",
							disabled: U.value,
							onInput: (t) => L(c).setQueryField(e.key, K(t))
						}, null, 40, Gr)])) : (i(), R("div", {
							key: 1,
							class: "list-filter-options",
							role: "group",
							"aria-label": e.label
						}, [(i(!0), R(g, null, o(L(c).filterOptionGroups(e.key), (t) => (i(), R(g, { key: t.key }, [t.label ? (i(), R("p", qr, x(t.label), 1)) : f("", !0), (i(!0), R(g, null, o(t.options, (t) => (i(), y(q, {
							key: t.value,
							"query-key": e.key,
							value: t.value,
							label: t.label || t.value,
							checked: L(te)(L(u).query, e.key).includes(t.value),
							disabled: U.value,
							count: e.key === "promotion" ? t.count : void 0,
							onChange: (n) => ie(e.key, t.value, n)
						}, null, 8, [
							"query-key",
							"value",
							"label",
							"checked",
							"disabled",
							"count",
							"onChange"
						]))), 128))], 64))), 128)), L(c).filterOptions(e.key).length ? f("", !0) : (i(), R("span", Jr, "暂无可用选项"))], 8, Kr))]),
						_: 2
					}, 1032, [
						"field",
						"label",
						"current",
						"disabled",
						"count",
						"active"
					]))), 128))]),
					b("div", Yr, [(i(!0), R(g, null, o(L(B), (e) => (i(), R("button", {
						key: e.key,
						type: "button",
						class: "bulk-filter-chip",
						"data-clear-query": e.key,
						"aria-label": e.removeLabel,
						disabled: U.value,
						onClick: (t) => L(c).clearFilter(e.key)
					}, [z(x(e.label), 1), n[30] ||= b("span", { "aria-hidden": "true" }, "×", -1)], 8, Xr))), 128)), !L(B).length && !L(u).requiresScopeReview ? (i(), R("span", Zr, "全部未归档账号")) : f("", !0)])
				], 512), [[N, !L(u).source]])
			])
		]), b("aside", Qr, [b("div", $r, [
			b("div", ei, [b("div", null, [n[31] ||= b("span", { class: "bulk-side-kicker" }, "执行摘要", -1), b("strong", ti, x(L(P)), 1)])]),
			b("div", ni, x(L(A) == null ? L(u).source ? "创建时确认" : "匹配中" : `${L(A)} 个`), 1),
			b("p", ri, x(L(F)), 1),
			b("dl", ii, [
				b("div", null, [n[32] ||= b("dt", null, "操作", -1), b("dd", ai, x(L(E)?.label || L(u).operation_key), 1)]),
				b("div", null, [n[33] ||= b("dt", null, "范围", -1), b("dd", oi, x(L(M)), 1)]),
				b("div", null, [n[34] ||= b("dt", null, "本批并发", -1), b("dd", si, x(L(u).max_concurrency), 1)])
			]),
			L(A) != null && L(A) >= 200 ? (i(), R("p", ci, "本批将处理 " + x(L(A)) + " 个账号。", 1)) : f("", !0),
			L(_) ? (i(), R("p", li, x(L(_)), 1)) : f("", !0),
			L(S) ? (i(), R("button", {
				key: 2,
				type: "button",
				class: "bulk-link",
				onClick: n[13] ||= (t) => e.deps.callbacks.navigate("detail", { batch_id: L(S) })
			}, "查看批次 #" + x(L(S)), 1)) : f("", !0),
			l(cr, {
				pending: L(k),
				disabled: U.value,
				recovering: L(h),
				onRecover: L(c).recover
			}, null, 8, [
				"pending",
				"disabled",
				"recovering",
				"onRecover"
			]),
			b("div", ui, [b("button", {
				type: "submit",
				class: "jobs-tb-btn jobs-tb-btn--primary",
				"data-bulk-submit": "",
				disabled: U.value || L(A) === 0 || !L(C).length
			}, x(L(m) ? "正在创建批次…" : "创建并执行"), 9, di), b("button", {
				type: "button",
				class: "jobs-tb-btn",
				"data-bulk-action": "create-paused",
				disabled: U.value || L(A) === 0 || !L(C).length,
				onClick: n[14] ||= (e) => L(c).createBatch(!0)
			}, x(L(m) ? "正在创建批次…" : "创建并暂停"), 9, fi)]),
			n[35] ||= b("p", { class: "bulk-side-foot" }, "提交时固定账号范围，暂停后可继续原批次", -1)
		])])], 40, ur));
	}
}), [["__scopeId", "data-v-4144284a"]]);
// src/api/bulkDetail.ts
function mi(e) {
	return `/batches/${X(e)}`;
}
function hi(e) {
	let t = new URLSearchParams({ view: e ? "round" : "current" });
	return e && t.set("round_id", X(e)), t;
}
function gi(e, t, n) {
	return e.request(`${mi(t.batchId)}?${hi(t.roundId)}`, { signal: n });
}
function _i(e, t, n) {
	let r = hi(t.roundId);
	return r.set("page_size", "50"), t.cursor && r.set("cursor", t.cursor), t.resultState && r.set("state[]", t.resultState), e.request(`${mi(t.batchId)}/targets?${r}`, { signal: n });
}
function vi(e, t, n) {
	return e.request(`${mi(t.batchId)}/report?${hi(t.roundId)}`, { signal: n });
}
function yi(e, t, n, r) {
	let i = new URLSearchParams({
		page_size: "20",
		cursor: n
	});
	return e.request(`${mi(t)}/rounds?${i}`, { signal: r });
}
// src/features/bulk/useBulkDetail.ts
var bi = [
	"failed",
	"partial_success",
	"not_executed",
	"cancelled"
];
function xi(t, n, r = t().view === "detail") {
	let i = O({ ...t() }), a = O(r), o = m(null), s = m(null), c = m(null), l = m([]), u = O(null), f = O(/* @__PURE__ */ new Set()), p = O([]), h = O(null), g = O(!1), _ = O(!1), v = O(!1), y = O(!1), b = O(!1), x = O(!1), S = O(""), C = O(""), w = O(""), E = m(null), D = !1, k = 0, A = !1, j, M = null, N = "", P = null, F = "", I = null, L = "", R = /* @__PURE__ */ new Map(), z = () => `${i.value.batch_id || ""}:${i.value.round_id || ""}`, B = () => `${z()}:${i.value.result_state || ""}`, V = () => `${B()}:${i.value.cursor || ""}`;
	function ee(e) {
		let t = R.get(e);
		t?.controller.abort();
		let n = {
			generation: (t?.generation || 0) + 1,
			controller: new AbortController()
		};
		return R.set(e, n), n;
	}
	function H(e, t) {
		return !D && R.get(e) === t && !t.controller.signal.aborted;
	}
	function U(...e) {
		for (let t of e) R.get(t)?.controller.abort(), R.delete(t);
		e.includes("detail") && (M = null, N = ""), e.includes("targets") && (P = null, F = ""), e.includes("report") && (I = null, L = "");
	}
	function W(e) {
		return e instanceof Error ? e.message : String(e);
	}
	function te(e) {
		let t = new Map(l.value.map((e) => [X(e.id), e]));
		if (Array.isArray(e)) for (let n of e) {
			let e = Z(n);
			t.set(X(e.id), e);
		}
		l.value = [...t.values()].sort((e, t) => Number(t.round_no) - Number(e.round_no));
	}
	let ne = T(() => Xn(o.value?.summary || o.value?.counts)), G = T(() => Z(o.value?.control)), re = T(() => G.value.revision ?? o.value?.control_revision), K = T(() => ["ended", "completed"].includes(String(G.value.state || o.value?.control_state))), ie = T(() => !!(G.value.paused || o.value?.is_paused)), ae = T(() => p.value.length > 0), q = T(() => s.value?.page?.has_more && s.value.page.next_cursor || null), oe = T(() => a.value && i.value.view === "detail" && (!K.value || !!h.value || !!G.value.pending)), J = T(() => Object.hasOwn(jn, Yn(o.value)));
	function se(e) {
		return !o.value || x.value || E.value || K.value || G.value.pending ? !0 : e === "pause" ? ie.value : e === "resume" ? !ie.value : Z(o.value.capabilities || Z(o.value.operation).capabilities)[e] === !1;
	}
	function ce(e = !1) {
		if (!a.value || i.value.view !== "detail") return Promise.resolve();
		let t = V();
		if (P && F === t) return e || (v.value = !0), P;
		let r = ee("targets");
		v.value = !e || !s.value, e || (C.value = "");
		let o = (async () => {
			try {
				let { batch_id: e, round_id: t, cursor: a, result_state: o } = i.value, c = await _i(n.api, {
					batchId: e,
					roundId: t,
					cursor: a,
					resultState: o
				}, r.controller.signal);
				if (H("targets", r)) {
					C.value = "";
					for (let e of c.items) Zn(e);
					s.value = c;
				}
			} catch (e) {
				H("targets", r) && (C.value = W(e));
			} finally {
				H("targets", r) && (v.value = !1);
			}
		})();
		return P = o, F = t, o.finally(() => {
			P === o && (P = null, F = "");
		});
	}
	function le(e = !1, t = !e && !!c.value) {
		if (!a.value || i.value.view !== "detail" || !g.value || !J.value) return Promise.resolve();
		let r = z();
		if (I && L === r) return t || (y.value = !0), I;
		let s = K.value || Z(o.value?.selected_round).state === "completed", l = s && c.value?.phase === "completed" && c.value.summary_revision === o.value?.summary_revision && j === re.value;
		if (!e && (l || !s && (c.value || w.value) && n.now() - k < 1e4)) return Promise.resolve();
		let u = ee("report"), d = re.value, f = o.value?.summary_revision;
		y.value = !t || !c.value;
		let p = !1, m, h;
		return m = (async () => {
			try {
				let { batch_id: e, round_id: t } = i.value, r = await vi(n.api, {
					batchId: e,
					roundId: t
				}, u.controller.signal);
				if (!H("report", u)) return;
				c.value = r, w.value = "", j = d, p = (K.value || Z(o.value?.selected_round).state === "completed") && (f !== o.value?.summary_revision || d !== re.value);
			} catch (e) {
				H("report", u) && (w.value = W(e));
			} finally {
				H("report", u) && (y.value = !1, k = n.now());
			}
			p && (I === h && (I = null, L = ""), le(!1, !0));
		})(), h = m.finally(() => {
			I === h && (I = null, L = "");
		}), I = h, L = r, h;
	}
	function ue() {
		return !a.value || i.value.view !== "detail" || !J.value ? Promise.resolve() : (g.value = !0, le(!!w.value));
	}
	function de() {
		g.value = !1, U("report"), y.value = !1;
	}
	function fe(e = !1) {
		if (D || !a.value || i.value.view !== "detail" || !i.value.batch_id) return Promise.resolve();
		let t = e || !o.value;
		if (M && N === z()) return t && (_.value = !0), M;
		N = z();
		let n = pe(e).finally(() => {
			M === n && (M = null, N = "");
		});
		return M = n, n;
	}
	async function pe(e = !1) {
		if (D || !a.value || i.value.view !== "detail" || !i.value.batch_id) return;
		let t = e || !o.value, r = ee("detail");
		_.value = t, e && (S.value = "");
		try {
			let { batch_id: t, round_id: a } = i.value, d = await gi(n.api, {
				batchId: t,
				roundId: a
			}, r.controller.signal);
			if (!H("detail", r)) return;
			S.value = "";
			let f = o.value?.summary_revision;
			if (o.value = d, te(d.rounds_head), d.selected_round && te([d.selected_round]), A || (u.value = typeof d.rounds_next_cursor == "string" ? d.rounds_next_cursor : null), h.value) {
				let e = l.value.find((e) => e.id === h.value);
				if (e && e.state !== "preparing") {
					if (h.value = null, e.state === "failed") {
						let t = e.preparation_error_code;
						n.callbacks.notify(`重跑名单准备失败${t ? `（${t}）` : ""}。`);
					} else e.completion_reason === "cancelled_before_freeze" ? n.callbacks.notify("重跑准备已取消，当前结果归属不变。") : n.callbacks.notify("重跑名单已固定，可以切换查看新轮次。");
				}
			}
			le(e, !e && !!c.value), (e || !s.value || f !== d.summary_revision) && await ce(!e);
		} catch (e) {
			H("detail", r) && (S.value = W(e));
		} finally {
			H("detail", r) && (_.value = !1);
		}
	}
	async function me() {
		if (!a.value || i.value.view !== "detail" || !u.value || b.value) return;
		let e = ee("rounds");
		b.value = !0;
		try {
			let t = await yi(n.api, i.value.batch_id, u.value, e.controller.signal);
			H("rounds", e) && (te(t.items), u.value = t.page.has_more && t.page.next_cursor || null, A = !0);
		} catch (t) {
			if (H("rounds", e)) {
				let e = W(t);
				n.callbacks.notify(/失败|错误/.test(e) ? e : `加载更多轮次失败：${e}`);
			}
		} finally {
			H("rounds", e) && (b.value = !1);
		}
	}
	function he(e, t = !1) {
		t || (p.value = []), i.value = {
			...i.value,
			...e
		}, n.callbacks.updateNavigation(e);
	}
	async function ge() {
		q.value && !v.value && (p.value.push(i.value.cursor || ""), he({ cursor: q.value }, !0));
	}
	async function _e() {
		ae.value && !v.value && he({ cursor: p.value.pop() || "" }, !0);
	}
	async function Y() {
		he({ cursor: "" });
	}
	async function ve(e) {
		he({
			result_state: e,
			cursor: ""
		});
	}
	async function ye(e) {
		he({
			round_id: e === "current" ? "" : X(e),
			cursor: ""
		});
	}
	function be(e, t) {
		let n = new Set(f.value);
		t ? n.add(X(e)) : n.delete(e), f.value = n;
	}
	function xe(e) {
		for (let t of s.value?.items || []) be(Zn(t), e);
	}
	function Se() {
		f.value = /* @__PURE__ */ new Set();
	}
	function Ce(e) {
		return (e === "unsuccessful" ? bi : [e]).reduce((e, t) => e + (ne.value[t] || 0), 0);
	}
	function we() {
		E.value = null;
	}
	async function Te(e) {
		if (!(x.value || D || !a.value || i.value.view !== "detail" || e.navigationKey !== V())) {
			x.value = !0, E.value = null;
			try {
				let t = await n.intents.submit(e.intentScope, e.path, e.body);
				if (n.callbacks.notify(e.kind === "retry" ? "重跑已受理，正在按固定时点的结果准备新轮次。" : "控制请求已受理，正在读取批次最新状态。"), D || e.navigationKey !== V()) return;
				e.kind === "retry" && (h.value = X(t.round_id || t.id), Se()), await fe(!0);
			} catch (t) {
				if (!D && e.navigationKey === V()) {
					let r = W(t);
					n.callbacks.notify(/失败|错误/.test(r) ? r : `${e.kind === "retry" ? "重跑失败" : "操作失败"}：${r}`);
					let i = Z(t).code;
					["control_revision_conflict", "control_revision_changed"].includes(String(i)) && await fe(!0);
				}
			} finally {
				x.value = !1;
			}
		}
	}
	async function Ee() {
		let e = E.value;
		e && await Te(e);
	}
	async function De(e) {
		if (!o.value || x.value || E.value) return;
		let t = e === "selected";
		if (!t && e !== "unsuccessful" && !bi.includes(e)) return;
		let n = t ? [...f.value] : [], r = t ? n.length : Ce(e);
		if (!r) return;
		let a = X(i.value.batch_id), s = i.value.round_id ? X(i.value.round_id) : null, c = {
			title: "确认重跑",
			description: `将在当前批次下新建一轮，重跑 ${r} 个账号；不会覆盖历史轮次。`,
			label: `重跑 ${r} 个`,
			count: r,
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
					observed_target_count: r
				},
				selection: t ? {
					kind: "targets",
					target_ids: n
				} : {
					kind: "result_filter",
					states: e === "unsuccessful" ? [...bi] : [e]
				},
				retry_mode: "automatic"
			}
		};
		r >= 10 || e === "unsuccessful" ? E.value = c : await Te(c);
	}
	async function Oe(e) {
		if (![
			"pause",
			"resume",
			"cancel_not_started",
			"request_stop"
		].includes(e) || se(e)) return;
		let t = ["pause", "resume"].includes(e), n = e === "request_stop", r = X(i.value.batch_id), a = i.value.round_id ? X(i.value.round_id) : null, s = (n ? ["running", "waiting"] : [
			"pending_submit",
			"waiting_account",
			"queued",
			"waiting"
		]).reduce((e, t) => e + (ne.value[t] || 0), 0), c = {
			title: n ? "停止正在执行" : "取消排队账号",
			description: n ? "已开始执行的账号会收到协作停止请求，正在收尾的步骤会完成，不会立即强制中断。" : "尚未开始的目标会取消；已开始账号链的必要步骤会继续收尾。",
			label: n ? "停止执行" : "取消排队",
			count: s,
			scopeLabel: !t && a ? "当前轮" : "整个批次",
			path: `/batches/${r}/control`,
			intentScope: `control:${r}:${e}`,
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
		t ? await Te(c) : E.value = c;
	}
	function ke(e) {
		if (!o.value) return;
		let t = Z(o.value.selection_summary).query || o.value.query_spec || Z(o.value.selection).query_spec;
		(e || t) && n.callbacks.copyBatch?.(t || {}, e ? {
			kind: "batch_targets",
			batch_id: X(i.value.batch_id),
			selection: { kind: "all" }
		} : null, Yn(o.value));
	}
	function Ae(e) {
		a.value = e, e || (U("detail", "targets", "report", "rounds"), _.value = !1, v.value = !1, y.value = !1, b.value = !1, E.value = null);
	}
	return d(t, (e) => {
		JSON.stringify(e) !== JSON.stringify(i.value) && (p.value = [], i.value = { ...e });
	}, {
		deep: !0,
		flush: "sync"
	}), d(() => i.value.view, (e) => {
		e !== "detail" && (de(), Ae(!1));
	}, { flush: "sync" }), d(() => [
		z(),
		B(),
		i.value.cursor || "",
		i.value.batch_id
	], (e, t) => {
		E.value = null, !t || e[0] !== t[0] ? (e[3] !== t?.[3] && (g.value = !1), U("detail", "targets", "report", "rounds"), o.value = null, s.value = null, c.value = null, l.value = [], u.value = null, A = !1, k = 0, j = void 0, S.value = "", w.value = "", C.value = "", _.value = !1, v.value = !1, y.value = !1, b.value = !1, Se(), p.value = [], h.value = null, fe()) : (e[1] !== t[1] && (Se(), p.value = []), s.value = null, ce());
	}, {
		immediate: !0,
		flush: "sync"
	}), e(() => {
		D = !0, U("detail", "targets", "report", "rounds"), E.value = null;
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
		counts: ne,
		ended: K,
		paused: ie,
		needsPolling: oe,
		hasReport: J,
		hasPrevious: ae,
		nextCursor: q,
		controlDisabled: se,
		refresh: fe,
		loadTargets: ce,
		openReport: ue,
		closeReport: de,
		refreshReport: le,
		moreRounds: me,
		next: ge,
		previous: _e,
		first: Y,
		setFilter: ve,
		setRound: ye,
		toggleTarget: be,
		selectPage: xe,
		clearSelection: Se,
		retryCount: Ce,
		retry: De,
		control: Oe,
		confirm: Ee,
		cancelConfirmation: we,
		copyBatch: ke,
		setVisible: Ae
	};
}
// src/features/bulk/BulkBusinessStats.vue?vue&type=script&setup=true&lang.ts
var Si = {
	key: 0,
	class: "bulk-business-groups"
}, Ci = { class: "bulk-business-heading" }, wi = { class: "bulk-business-metrics" }, Ti = {
	key: 1,
	class: "bulk-report-empty"
}, Ei = /* @__PURE__ */ n({
	__name: "BulkBusinessStats",
	props: {
		metrics: {},
		groups: {}
	},
	setup(e) {
		let t = e, n = T(() => t.groups ?? Un(t.metrics));
		return (e, t) => n.value.length ? (i(), R("div", Si, [(i(!0), R(g, null, o(n.value, (e) => (i(), R("section", {
			key: e.title,
			class: "bulk-business-group"
		}, [b("header", Ci, [b("h4", null, x(e.title), 1), b("span", null, x(e.title === "国家查询项" ? "项" : "账号数"), 1)]), b("dl", wi, [(i(!0), R(g, null, o(e.items, (e) => (i(), R("div", { key: e.title }, [b("dt", null, x(e.title), 1), b("dd", null, x(L($)(e.value)), 1)]))), 128))])]))), 128))])) : (i(), R("p", Ti, "暂无已确认的功能统计。"));
	}
}), Di = ["aria-label"], Oi = { role: "status" }, ki = {
	key: 1,
	class: "bulk-plan-report",
	"aria-labelledby": "bulkPlanReportTitle"
}, Ai = { class: "bulk-report-header" }, ji = { class: "bulk-report-heading-line" }, Mi = { id: "bulkPlanReportTitle" }, Ni = { class: "bulk-report-updated" }, Pi = {
	key: 0,
	class: "bulk-report-sync",
	role: "status"
}, Fi = { class: "bulk-report-outcomes" }, Ii = { class: "bulk-report-outcome-note" }, Li = { class: "bulk-report-execution" }, Ri = { "aria-label": "账号执行耗时" }, zi = { class: "bulk-report-section-head" }, Bi = { class: "bulk-report-durations" }, Vi = { class: "is-average" }, Hi = { class: "bulk-report-note" }, Ui = {
	key: 0,
	"aria-label": "AT 检查与自动刷新"
}, Wi = { class: "bulk-report-at-causes" }, Gi = { class: "bulk-report-at-results" }, Ki = { class: "bulk-report-note" }, qi = {
	key: 1,
	"aria-label": "功能统计"
}, Ji = {
	key: 1,
	class: "bulk-report-distributions"
}, Yi = {
	class: "bulk-report-offers",
	"aria-label": "优惠结果"
}, Xi = { class: "bulk-report-offer-totals" }, Zi = { class: "bulk-report-offer-list" }, Qi = { class: "bulk-report-offer-line" }, $i = {
	class: "bulk-report-rail",
	"aria-hidden": "true"
}, ea = { class: "bulk-report-kind-list" }, ta = {
	key: 0,
	class: "bulk-report-empty"
}, na = {
	class: "bulk-report-plans",
	"aria-label": "当前订阅套餐"
}, ra = { class: "bulk-report-plan-list" }, ia = {
	key: 0,
	class: "bulk-report-empty"
}, aa = {
	key: 2,
	class: "bulk-business-details"
}, oa = /* @__PURE__ */ n({
	__name: "BulkReport",
	props: {
		report: {},
		formatDateTime: { type: Function }
	},
	setup(e) {
		let t = e, n = T(() => Object.hasOwn(jn, String(t.report.operation_key))), r = T(() => Z(t.report.totals)), a = T(() => Z(t.report.duration)), s = T(() => Z(t.report.at_refresh)), c = T(() => Z(t.report.offers)), u = T(() => t.report.phase === "completed"), d = T(() => t.report.operation_key === "plan_check"), p = T(() => Mn(t.report.plans).sort((e, t) => e.plan === "unknown" ? 1 : t.plan === "unknown" ? -1 : (Q(t.accounts) || 0) - (Q(e.accounts) || 0))), m = T(() => Mn(c.value.by_plan).sort((e, t) => (Q(t.accounts) || 0) - (Q(e.accounts) || 0) || zn(e.plan).localeCompare(zn(t.plan)))), h = T(() => Math.max(0, ...p.value.map((e) => Q(e.accounts) || 0))), _ = T(() => Math.max(0, ...m.value.map((e) => Q(e.accounts) || 0))), y = T(() => Un(t.report.business_summary)), S = [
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
			"aria-label": L(Nn)(e.report.operation_key) + "报告"
		}, [b("h3", null, x(L(Nn)(e.report.operation_key)) + "报告", 1), b("p", Oi, x(L(Fn)(e.report)) + " · " + x(e.report.phase === "preparing" ? "账号名单准备中，固定后生成报告。" : "该轮名单未固定，无法生成账号统计。"), 1)], 8, Di)) : n.value ? (i(), R("section", ki, [
			b("header", Ai, [b("div", null, [b("div", ji, [b("h3", Mi, x(L(Nn)(e.report.operation_key)) + x(u.value ? "完成报告" : "实时报告"), 1), b("span", { class: v(["bulk-report-phase", { "is-completed": u.value }]) }, x(u.value ? "已完成" : e.report.phase === "preparing" ? "名单准备中" : "统计更新中"), 3)]), b("p", null, x(L(Fn)(e.report)) + " · " + x(L($)(r.value.accounts)) + " 个账号", 1)]), b("span", Ni, "更新于 " + x(e.formatDateTime(e.report.generated_at)), 1)]),
			L(Z)(e.report.projection).state && L(Z)(e.report.projection).state !== "current" ? (i(), R("p", Pi, x(L(Z)(e.report.projection).state === "failed" ? "结果汇总暂时失败，以下统计尚未收齐，请稍后刷新。" : "执行结果正在汇总，以下统计尚未收齐。"), 1)) : f("", !0),
			b("dl", Fi, [(i(), R(g, null, o(S, ([e, t, n]) => b("div", {
				key: t,
				class: v(["bulk-report-metric", n])
			}, [b("dt", null, x(e), 1), b("dd", null, [z(x(L($)(r.value[t])), 1), T[0] ||= b("span", null, "个", -1)])], 2)), 64))]),
			b("div", Ii, [
				b("span", null, "已结束 " + x(L($)(r.value.completed)) + " / " + x(L($)(r.value.accounts)) + " 个", 1),
				b("span", null, "未执行 " + x(L($)(r.value.not_executed)) + " 个", 1),
				b("span", null, "已取消 " + x(L($)(r.value.cancelled)) + " 个", 1)
			]),
			b("div", Li, [b("section", Ri, [
				b("div", zi, [T[1] ||= b("h4", null, "账号执行耗时", -1), b("span", null, "已结束样本 " + x(L($)(a.value.sample_count)) + " 个", 1)]),
				b("dl", Bi, [
					b("div", Vi, [T[2] ||= b("dt", null, "平均耗时", -1), b("dd", null, x(L(Pn)(a.value.avg_seconds)), 1)]),
					b("div", null, [T[3] ||= b("dt", null, "最快", -1), b("dd", null, x(L(Pn)(a.value.min_seconds)), 1)]),
					b("div", null, [T[4] ||= b("dt", null, "最慢", -1), b("dd", null, x(L(Pn)(a.value.max_seconds)), 1)])
				]),
				b("p", Hi, [z(" 从账号开始执行到结束，" + x(d.value ? "含自动刷新及链内等待" : "含链内等待") + "，不含开始前排队。", 1), (L(Q)(a.value.missing_count) || 0) > 0 ? (i(), R(g, { key: 0 }, [z(x(L($)(a.value.missing_count)) + " 个已结束账号缺少有效耗时，未计入均值。", 1)], 64)) : L(Q)(a.value.sample_count) === 0 ? (i(), R(g, { key: 1 }, [z(" 暂无有效耗时样本。")], 64)) : f("", !0)])
			]), d.value ? (i(), R("section", Ui, [
				T[8] ||= b("div", { class: "bulk-report-section-head" }, [b("h4", null, "AT 检查与自动刷新"), b("span", null, "按账号去重")], -1),
				b("dl", Wi, [(i(), R(g, null, o(C, ([e, t]) => b("div", {
					key: t,
					class: "bulk-report-minor"
				}, [b("dt", null, x(e), 1), b("dd", null, [z(x(L($)(s.value[t])), 1), T[5] ||= b("span", null, "个", -1)])])), 64))]),
				b("dl", Gi, [(i(), R(g, null, o(w, ([e, t, n]) => b("div", {
					key: t,
					class: v(["bulk-report-minor", n])
				}, [b("dt", null, x(e), 1), b("dd", null, [z(x(L($)(s.value[t])), 1), T[6] ||= b("span", null, "个", -1)])], 2)), 64))]),
				b("p", Ki, [
					L(Q)(s.value.not_needed_accounts) === null ? f("", !0) : (i(), R(g, { key: 0 }, [z("未触发刷新 " + x(L($)(s.value.not_needed_accounts)) + " 个 · ", 1)], 64)),
					z("刷新状态待确认 " + x(L($)(s.value.unknown_accounts)) + " 个", 1),
					L(Q)(s.value.not_executed_accounts) === null ? f("", !0) : (i(), R(g, { key: 1 }, [z(" · 未开始执行 " + x(L($)(s.value.not_executed_accounts)) + " 个", 1)], 64)),
					T[7] ||= z("。待确认含执行中尚无结果及历史证据缺失；触发原因可能重叠，远端拒绝不等于本地过期。 ", -1)
				])
			])) : (i(), R("section", qi, [T[9] ||= b("div", { class: "bulk-report-section-head" }, [b("h4", null, "功能统计"), b("span", null, "当前查看范围")], -1), l(Ei, { groups: y.value }, null, 8, ["groups"])]))]),
			d.value ? (i(), R("div", Ji, [b("section", Yi, [
				T[13] ||= b("div", { class: "bulk-report-section-head" }, [b("div", null, [b("h4", null, "优惠结果"), b("p", null, "统计本次查到的可用优惠，按账号去重")])], -1),
				b("dl", Xi, [(i(), R(g, null, o(D, ([e, t, n]) => b("div", {
					key: t,
					class: v(["bulk-report-metric", { "is-accent": t === "with_offer_accounts" }])
				}, [
					b("dt", null, x(e), 1),
					b("dd", null, [z(x(L($)(c.value[t])), 1), T[10] ||= b("span", null, "个", -1)]),
					b("small", null, x(n), 1)
				], 2)), 64))]),
				b("div", Zi, [(i(!0), R(g, null, o(m.value, (e) => (i(), R("div", {
					key: String(e.plan),
					class: "bulk-report-offer-row"
				}, [
					b("div", Qi, [b("strong", null, x(L(zn)(e.plan)), 1), b("span", null, [b("b", null, x(L($)(e.accounts)), 1), T[11] ||= z(" 个账号", -1)])]),
					b("span", $i, [b("span", { style: E({ width: L(Vn)(e.accounts, _.value) }) }, null, 4)]),
					b("dl", ea, [(i(!0), R(g, null, o(L(Mn)(e.kinds), (e) => (i(), R("div", { key: String(e.kind) }, [b("dt", null, x(L(Bn)(e.kind)), 1), b("dd", null, [z(x(L($)(e.accounts)), 1), T[12] ||= b("span", null, "个", -1)])]))), 128))])
				]))), 128)), m.value.length ? f("", !0) : (i(), R("p", ta, x(L(Q)(c.value.with_offer_accounts) === 0 ? "本次尚未查到可用优惠。" : "暂无优惠套餐明细。"), 1))]),
				T[14] ||= b("p", { class: "bulk-report-note" }, "同一账号可符合多个套餐或优惠，分项数量可能重叠。", -1)
			]), b("section", na, [
				T[16] ||= b("div", { class: "bulk-report-section-head" }, [b("div", null, [b("h4", null, "当前订阅套餐"), b("p", null, "本次查询确认的套餐状态")])], -1),
				b("dl", ra, [(i(!0), R(g, null, o(p.value, (e) => (i(), R("div", {
					key: String(e.plan),
					class: v({ "is-unknown": e.plan === "unknown" })
				}, [b("dt", null, x(L(zn)(e.plan)), 1), b("dd", null, [b("span", null, [z(x(L($)(e.accounts)), 1), T[15] ||= b("small", null, "个", -1)]), b("span", {
					class: v(["bulk-report-rail", { "is-muted": e.plan === "unknown" }]),
					"aria-hidden": "true"
				}, [b("span", { style: E({ width: L(Vn)(e.accounts, h.value) }) }, null, 4)], 2)])], 2))), 128)), p.value.length ? f("", !0) : (i(), R("div", ia, "暂无套餐结果。"))]),
				T[17] ||= b("p", { class: "bulk-report-note" }, "“尚未确认”包含待完成、失败或缺少套餐记录的账号。", -1)
			])])) : f("", !0),
			d.value && y.value.length ? (i(), R("details", aa, [T[18] ||= b("summary", null, [z("更多查询统计"), b("span", null, "展开查看")], -1), l(Ei, { groups: y.value }, null, 8, ["groups"])])) : f("", !0)
		])) : f("", !0);
	}
}), sa = ["aria-label"], ca = {
	key: 0,
	role: "status"
}, la = {
	key: 2,
	class: "bulk-report-load-error"
}, ua = {
	class: "bulk-error",
	role: "alert"
}, da = ["disabled"], fa = /* @__PURE__ */ n({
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
		let t = e, n = T(() => Object.hasOwn(jn, t.operationKey)), r = T(() => `${jn[t.operationKey]}报告`);
		return (t, a) => n.value ? (i(), R(g, { key: 0 }, [e.report && e.report.operation_key === e.operationKey ? (i(), y(oa, {
			key: 0,
			report: e.report,
			"format-date-time": e.formatDateTime
		}, null, 8, ["report", "format-date-time"])) : (i(), R("section", {
			key: 1,
			class: "bulk-plan-report bulk-report-placeholder",
			"aria-label": r.value
		}, [b("h3", null, x(r.value), 1), e.error ? f("", !0) : (i(), R("p", ca, "正在汇总本次执行结果…"))], 8, sa)), e.error ? (i(), R("div", la, [b("p", ua, x(e.error), 1), b("button", {
			type: "button",
			class: "jobs-tb-btn",
			"data-bulk-action": "report-refresh",
			disabled: e.loading,
			onClick: a[0] ||= w((t) => e.onRetry(), ["stop"])
		}, " 重新读取报告 ", 8, da)])) : f("", !0)], 64)) : f("", !0);
	}
}), pa = ["aria-busy"], ma = {
	key: 0,
	class: "ui-list-feedback is-error bulk-error",
	role: "alert"
}, ha = {
	class: "ui-table-scroll bulk-target-scroll",
	role: "region",
	"aria-label": "账号明细内容",
	tabindex: "0"
}, ga = { class: "ui-table ui-table--sticky-end bulk-table bulk-target-table" }, _a = { class: "ui-col-check" }, va = [
	"disabled",
	"checked",
	"indeterminate"
], ya = { class: "list-filter-options bulk-target-filter" }, ba = { class: "list-filter-actions" }, xa = ["disabled"], Sa = ["data-bulk-row-target"], Ca = {
	class: "ui-col-check bulk-target-check",
	"data-label": "选择"
}, wa = [
	"data-bulk-target",
	"aria-label",
	"checked",
	"onChange"
], Ta = {
	class: "bulk-target-id",
	"data-label": "ID"
}, Ea = ["aria-label", "onClick"], Da = {
	class: "bulk-target-account",
	"data-label": "账号"
}, Oa = ["title", "onClick"], ka = {
	class: "bulk-target-state",
	"data-label": "结果 / 阶段"
}, Aa = { class: "bulk-target-status-line" }, ja = ["onClick"], Ma = {
	class: "bulk-target-summary",
	"data-label": "结果摘要"
}, Na = [
	"title",
	"aria-label",
	"onClick"
], Pa = {
	class: "bulk-target-reason",
	"data-label": "错误分类"
}, Fa = ["title", "onClick"], Ia = {
	class: "bulk-target-actions",
	"data-label": "操作"
}, La = { class: "bulk-target-action-line" }, Ra = ["onClick"], za = { key: 1 }, Ba = ["onClick"], Va = {
	key: 0,
	class: "bulk-vue-result-details"
}, Ha = /* @__PURE__ */ n({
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
		let r = e, c = n, u = O(null), p = m(r.items), h = T(() => p.value.map(er)), _ = T(() => h.value.filter((e) => r.selected.has(e.id)).length), C = O(!1), w = T(() => [.../* @__PURE__ */ new Set([...r.resultStates, ...r.resultState ? [r.resultState] : []])]);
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
		let A = O(!1), j = m(null), M = null;
		function N(e, t) {
			j.value = { ...e }, M = t.currentTarget, A.value = !0;
		}
		function P(e) {
			e.preventDefault();
			let t = M;
			if (M = null, !t?.isConnected || t.hasAttribute("disabled") || t.closest("[hidden],[inert]")) return;
			let n = t;
			for (; n;) {
				if (getComputedStyle(n).display === "none" || getComputedStyle(n).visibility === "hidden") return;
				n = n.parentElement;
			}
			t.focus({ preventScroll: !0 });
		}
		function F() {
			A.value = !1, C.value = !1;
		}
		function I(e) {
			return e.target.checked;
		}
		function V(e, t = null) {
			r.openTask(e, t);
		}
		return t({ close: F }), (t, n) => (i(), R(g, null, [b("div", {
			ref_key: "host",
			ref: u,
			class: "bulk-targets",
			"aria-busy": e.loading
		}, [e.error ? (i(), R("div", ma, [z(x(e.error) + " ", 1), b("button", {
			type: "button",
			class: "ui-link",
			onClick: n[0] ||= (e) => c("retry")
		}, "重试读取明细")])) : f("", !0), b("div", ha, [b("table", ga, [b("thead", null, [b("tr", null, [
			b("th", _a, [b("input", {
				type: "checkbox",
				"data-select-page": "",
				"aria-label": "选择当前页目标",
				disabled: !h.value.length,
				checked: h.value.length > 0 && _.value === h.value.length,
				indeterminate: _.value > 0 && _.value < h.value.length,
				onChange: n[1] ||= (e) => c("selectPage", I(e))
			}, null, 40, va)]),
			n[8] ||= b("th", null, "ID", -1),
			n[9] ||= b("th", null, "账号", -1),
			b("th", null, [e.resultStates.length ? (i(), y(H, {
				key: 0,
				label: "结果状态",
				"trigger-label": "结果 / 阶段",
				active: !!e.resultState,
				summary: L(Jn)(e.resultState),
				open: C.value,
				"onUpdate:open": n[4] ||= (e) => C.value = e
			}, {
				default: a(() => [b("fieldset", ya, [
					n[7] ||= b("legend", { class: "ui-sr-only" }, "结果状态", -1),
					l(W, {
						name: "bulk-target-state",
						value: "",
						label: "全部",
						count: L($)(e.resultTotal),
						checked: !e.resultState,
						onChange: E
					}, null, 8, ["count", "checked"]),
					(i(!0), R(g, null, o(w.value, (t) => (i(), y(W, {
						key: t,
						name: "bulk-target-state",
						value: t,
						label: L(Jn)(t),
						count: e.resultCounts[t] || 0,
						checked: e.resultState === t,
						onChange: E
					}, null, 8, [
						"value",
						"label",
						"count",
						"checked"
					]))), 128))
				]), b("div", ba, [b("button", {
					type: "button",
					disabled: !e.resultState,
					onClick: n[2] ||= (e) => E("")
				}, "清除此列", 8, xa), b("button", {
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
			b("td", Ca, [b("input", {
				type: "checkbox",
				"data-bulk-target": t.id,
				"aria-label": "选择账号 " + t.account,
				checked: e.selected.has(t.id),
				onChange: (e) => c("toggle", t.id, I(e))
			}, null, 40, wa)]),
			b("td", Ta, [b("button", {
				type: "button",
				class: "bulk-cell-detail",
				"aria-label": "查看完整账号 ID：" + t.accountId,
				onClick: (e) => N(t, e)
			}, "#" + x(t.accountId), 9, Ea)]),
			b("td", Da, [b("button", {
				type: "button",
				class: "bulk-cell-detail",
				title: t.account,
				onClick: (e) => N(t, e)
			}, x(t.account), 9, Oa)]),
			b("td", ka, [b("div", Aa, [b("span", { class: v(["ui-badge bulk-badge", `ui-badge--${L(qn)(t.stateKey)}`]) }, x(t.state), 3), t.stage && !["—", "-"].includes(t.stage) ? (i(), R("button", {
				key: 0,
				type: "button",
				class: "bulk-cell-detail bulk-target-stage",
				onClick: (e) => N(t, e)
			}, x(t.stage), 9, ja)) : f("", !0)])]),
			b("td", Ma, [l(ee, {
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
				}, x(t.summaryShort), 9, Na)]),
				_: 2
			}, 1032, ["text", "title"])]),
			b("td", Pa, [t.reason ? (i(), y(ee, {
				key: 0,
				text: t.reasonShort,
				title: t.reason
			}, {
				default: a(() => [b("button", {
					type: "button",
					class: "bulk-cell-detail",
					title: t.reason,
					onClick: (e) => N(t, e)
				}, x(t.reasonShort), 9, Fa)]),
				_: 2
			}, 1032, ["text", "title"])) : (i(), R(g, { key: 1 }, [z("—")], 64))]),
			b("td", Ia, [b("div", La, [t.taskId ? (i(), R("button", {
				key: 0,
				type: "button",
				class: "ui-link",
				"data-owned-task": "",
				onClick: (e) => V(t.taskId, t.runId)
			}, "查看执行", 8, Ra)) : (i(), R("span", za, "尚未创建执行")), t.blockerTaskId ? (i(), R("button", {
				key: 2,
				type: "button",
				class: "ui-link",
				"data-blocker-task": "",
				title: "查看占用任务（其他执行）",
				onClick: (e) => V(t.blockerTaskId)
			}, "查看占用", 8, Ba)) : f("", !0)])])
		], 8, Sa))), 128)), h.value.length ? f("", !0) : (i(), y(B, {
			key: 0,
			colspan: 7,
			loading: e.loading,
			"loading-title": "正在读取账号明细…",
			title: "当前条件下没有目标",
			text: "更改结果筛选不会改变本批固定名单。"
		}, null, 8, ["loading"]))])])])], 8, pa), l(L(Se), {
			open: A.value,
			"onUpdate:open": n[6] ||= (e) => A.value = e
		}, {
			default: a(() => [l(L(Fe), null, {
				default: a(() => [l(L(Pe), { class: "bulk-vue-overlay" }), l(L(je), {
					class: "bulk-vue-dialog",
					onEscapeKeyDown: n[5] ||= (e) => {
						e.preventDefault(), F();
					},
					onCloseAutoFocus: P
				}, {
					default: a(() => [
						l(L(Ie), null, {
							default: a(() => [...n[13] ||= [z("账号执行详情", -1)]]),
							_: 1
						}),
						l(L(Me), null, {
							default: a(() => [z(x(j.value?.account) + " · 账号 #" + x(j.value?.accountId), 1)]),
							_: 1
						}),
						j.value ? (i(), R("dl", Va, [
							n[16] ||= b("dt", null, "结果 / 阶段", -1),
							b("dd", null, x(j.value.state) + " · " + x(j.value.stage || "—"), 1),
							n[17] ||= b("dt", null, "结果摘要", -1),
							b("dd", null, x(j.value.summary), 1),
							j.value.capabilities ? (i(), R(g, { key: 0 }, [n[14] ||= b("dt", null, "能力结果", -1), b("dd", null, x(j.value.capabilities), 1)], 64)) : f("", !0),
							n[18] ||= b("dt", null, "错误分类 / 错误码", -1),
							b("dd", null, x(j.value.reasonContent || "—"), 1),
							n[19] ||= b("dt", null, "所属执行", -1),
							b("dd", null, x(j.value.taskId ? "任务 #" + j.value.taskId : "尚未创建执行") + x(j.value.runId ? " · 运行 #" + j.value.runId : ""), 1),
							j.value.blockerTaskId ? (i(), R(g, { key: 1 }, [n[15] ||= b("dt", null, "占用任务（其他执行）", -1), b("dd", null, "#" + x(j.value.blockerTaskId), 1)], 64)) : f("", !0)
						])) : f("", !0),
						l(L(Ce), {
							class: "jobs-tb-btn",
							"data-close-detail": ""
						}, {
							default: a(() => [...n[20] ||= [z("关闭", -1)]]),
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
}), Ua = ["aria-busy"], Wa = {
	key: 0,
	class: "bulk-error",
	role: "alert"
}, Ga = {
	key: 1,
	class: "bulk-card bulk-overview"
}, Ka = { class: "bulk-detail-toolbar" }, qa = { class: "bulk-detail-meta" }, Ja = { class: "bulk-settings bulk-detail-settings" }, Ya = {
	key: 0,
	class: "bulk-projection-note"
}, Xa = { class: "bulk-actions" }, Za = { class: "bulk-round-picker" }, Qa = ["value"], $a = ["value"], eo = ["value"], to = ["disabled"], no = ["disabled"], ro = { class: "bulk-control-strip" }, io = { class: "bulk-control-copy" }, ao = { class: "bulk-view-note" }, oo = { key: 0 }, so = { key: 1 }, co = { key: 2 }, lo = { key: 3 }, uo = {
	key: 0,
	class: "bulk-view-note"
}, fo = {
	key: 0,
	class: "bulk-actions",
	role: "group",
	"aria-label": "运行控制"
}, po = [
	"data-bulk-action",
	"disabled",
	"onClick"
], mo = { class: "bulk-summary-grid" }, ho = { class: "bulk-summary-item" }, go = { class: "bulk-summary-item" }, _o = { class: "bulk-summary-item is-success" }, vo = { class: "bulk-summary-item is-warning" }, yo = { class: "bulk-card bulk-results-card" }, bo = { class: "bulk-results-heading" }, xo = ["disabled"], So = { class: "bulk-retry-toolbar" }, Co = ["value"], wo = ["disabled"], To = ["disabled"], Eo = {
	key: 0,
	class: "bulk-notice",
	role: "status"
}, Do = {
	class: "bulk-target-count-row",
	"data-bulk-target-count-row": ""
}, Oo = {
	class: "bulk-target-count",
	role: "status"
}, ko = { class: "bulk-report-dialog-heading" }, Ao = { id: "bulkReportDialogTitle" }, jo = { id: "bulkReportDialogDescription" }, Mo = { class: "bulk-actions" }, No = ["disabled"], Po = ["aria-busy"], Fo = { class: "bulk-vue-dialog-actions" }, Io = /*#__PURE__*/ F(/* @__PURE__ */ n({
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
		let s = e, c = r, u = xi(() => s.navigation, s.deps, s.visible ?? s.navigation.view === "detail"), { navigation: m, detail: h, targets: S, report: C, reportOpen: E, rounds: D, roundsCursor: k, selected: A, pendingRound: M, loading: N, targetsLoading: P, reportLoading: F, roundsLoading: I, writing: B, error: V, targetError: ee, reportError: H, confirmation: W, counts: te, ended: ne, paused: G, hasReport: re, hasPrevious: K, nextCursor: ie } = u, ae = T(() => h.value?.name || h.value?.title || "批次详情"), q = O(null), oe = O(), J = O("failed"), se = O(s.visible ?? s.navigation.view === "detail"), ce = T(() => E.value && se.value && m.value.view === "detail");
		ye(oe, () => ce.value, () => se.value && m.value.view === "detail");
		let le = T(() => [
			"success",
			"partial_success",
			"failed",
			"not_executed",
			"cancelled"
		].reduce((e, t) => e + (te.value[t] || 0), 0)), ue = T(() => [
			"pending_submit",
			"waiting_account",
			"queued",
			"running",
			"waiting"
		].reduce((e, t) => e + (te.value[t] || 0), 0)), de = T(() => D.value.find((e) => e.id === m.value.round_id)), fe = T(() => !!(Z(h.value?.selection_summary).query || h.value?.query_spec || Z(h.value?.selection).query_spec)), pe = [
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
		], me = T(() => m.value.result_state ? [{
			key: "result_state",
			label: `结果状态：${Jn(m.value.result_state)}`,
			title: `结果状态：${Jn(m.value.result_state)}`,
			removeLabel: "清除结果状态筛选"
		}] : []), he = [
			["failed", "失败"],
			["partial_success", "部分成功"],
			["not_executed", "未执行"],
			["cancelled", "已取消"],
			["unsuccessful", "全部未成功"]
		], ge = [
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
		function Y(e) {
			_e = e.currentTarget;
		}
		async function ve(e, t) {
			Y(t), await u.retry(e);
		}
		async function be(e, t) {
			Y(t), await u.control(e);
		}
		function xe(e) {
			e.preventDefault();
			let n = _e;
			_e = null, t(() => {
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
			return u.openReport();
		}
		async function Ce() {
			u.closeReport(), await t(), c("reportClose");
		}
		function we(e) {
			let t = oe.value;
			if (!t || e.target !== t) return;
			let n = t.getBoundingClientRect();
			(e.clientX < n.left || e.clientX > n.right || e.clientY < n.top || e.clientY > n.bottom) && Ce();
		}
		function Te(e) {
			se.value = e, u.setVisible(e), e || (q.value?.close(), _e = null);
		}
		return d(() => s.visible, (e) => {
			e !== void 0 && Te(e);
		}, { flush: "sync" }), d(() => [
			m.value.batch_id,
			m.value.round_id,
			m.value.result_state,
			m.value.view
		], () => {
			q.value?.close(), _e = null;
		}), n({
			batchName: ae,
			error: V,
			refresh: u.refresh,
			showReport: Se,
			setVisible: Te,
			needsRefresh: u.needsPolling
		}), (t, n) => (i(), R("div", {
			class: "bulk-detail-owner",
			"aria-busy": L(N)
		}, [
			L(V) ? (i(), R("p", Wa, [z(x(L(V)) + " ", 1), b("button", {
				type: "button",
				class: "bulk-link",
				onClick: n[0] ||= (e) => L(u).refresh(!0)
			}, "重试读取批次")])) : f("", !0),
			L(h) ? (i(), R("section", Ga, [
				b("div", Ka, [b("div", qa, [
					b("span", { class: v(["ui-badge bulk-badge", `ui-badge--${L(qn)(L(G) ? "paused" : L(Z)(L(h).control).state || L(h).control_state || L(h).state)}`]) }, x(L(Jn)(L(G) ? "paused" : L(Z)(L(h).control).state || L(h).control_state || L(h).state)), 3),
					b("span", null, x(L(Nn)(L(Yn)(L(h)))), 1),
					b("span", null, "创建于 " + x(e.deps.callbacks.formatDateTime(L(h).created_at)), 1),
					b("details", Ja, [n[17] ||= b("summary", null, "范围与设置", -1), b("dl", null, [
						n[14] ||= b("dt", null, "名单生成", -1),
						b("dd", null, x(e.deps.callbacks.formatDateTime(L(Z)(L(h).selection_summary).selection_at || L(h).selection_at)), 1),
						n[15] ||= b("dt", null, "配置版本", -1),
						b("dd", null, x(L(Z)(L(h).effective_settings).config_revision || L(h).config_revision || "—"), 1),
						n[16] ||= b("dt", null, "结果更新", -1),
						b("dd", null, x(e.deps.callbacks.formatDateTime(L(h).projected_at)), 1)
					])]),
					L(Z)(L(h).projection).state && L(Z)(L(h).projection).state !== "current" ? (i(), R("span", Ya, "汇总同步中")) : f("", !0)
				]), b("div", Xa, [
					b("label", Za, [n[19] ||= b("span", { class: "bulk-sr-only" }, "结果视图", -1), b("select", {
						value: L(m).round_id || "current",
						"aria-label": "结果视图",
						onChange: n[1] ||= (e) => L(u).setRound(e.target.value)
					}, [
						n[18] ||= b("option", { value: "current" }, "当前结果", -1),
						(i(!0), R(g, null, o(L(D), (e) => (i(), R("option", {
							key: String(e.id),
							value: String(e.id)
						}, x(Number(e.round_no) === 1 ? "首轮" : "重跑 " + (Number(e.round_no) - 1)) + " · " + x(L(Jn)(e.state)) + " · " + x(e.target_count == null ? "准备中" : L($)(e.target_count) + " 个"), 9, $a))), 128)),
						L(m).round_id && !de.value ? (i(), R("option", {
							key: 0,
							value: L(m).round_id
						}, "所选轮次 #" + x(L(m).round_id), 9, eo)) : f("", !0)
					], 40, Qa)]),
					b("button", {
						type: "button",
						class: "jobs-tb-btn",
						"data-bulk-action": "more-rounds",
						disabled: !L(k) || L(I),
						onClick: n[2] ||= (...e) => L(u).moreRounds && L(u).moreRounds(...e)
					}, "更多轮次", 8, to),
					L(re) ? (i(), R("button", {
						key: 0,
						type: "button",
						class: "jobs-tb-btn",
						"data-bulk-action": "view-report",
						onClick: Se
					}, "查看报告")) : f("", !0),
					b("button", {
						type: "button",
						class: "jobs-tb-btn",
						"data-bulk-action": "copy-targets",
						onClick: n[3] ||= (e) => L(u).copyBatch(!0)
					}, "同一名单再次执行"),
					b("button", {
						type: "button",
						class: "jobs-tb-btn",
						"data-bulk-action": "copy-query",
						disabled: !fe.value,
						onClick: n[4] ||= (e) => L(u).copyBatch(!1)
					}, "复制条件新建", 8, no)
				])]),
				b("div", ro, [b("div", io, [b("p", ao, [
					b("strong", null, "已结束 " + x(L($)(le.value)) + " / " + x(L($)(L(h).target_count)) + " 个", 1),
					!L(ne) && !L(G) ? (i(), R("span", oo, x(L($)(ue.value)) + " 个进行中", 1)) : f("", !0),
					de.value?.completion_reason === "cancelled_before_freeze" ? (i(), R("span", so, "本轮在名单生成前取消，当前结果未改变。")) : L(m).round_id ? (i(), R("span", co, "仅展示该轮名单及执行结果。")) : (i(), R("span", lo, "每个账号保留最近一轮结果"))
				]), L(G) && !L(ne) ? (i(), R("p", uo, "未开始的账号等待继续，已开始的账号继续收尾。")) : f("", !0)]), L(ne) ? f("", !0) : (i(), R("div", fo, [(i(), R(g, null, o(ge, ([e, t, n]) => (i(), R(g, { key: e }, [!(e === "pause" && L(G)) && (e !== "resume" || L(G)) ? (i(), R("button", {
					key: 0,
					type: "button",
					class: v(["jobs-tb-btn", { "jobs-tb-btn--danger": ["cancel", "stop"].includes(n) }]),
					"data-bulk-action": n,
					disabled: L(u).controlDisabled(e),
					onClick: (t) => be(e, t)
				}, x(t), 11, po)) : f("", !0)], 64))), 64))]))]),
				b("div", mo, [
					b("div", ho, [n[20] ||= b("span", null, "账号总数", -1), b("strong", null, x(L($)(L(h).target_count)), 1)]),
					b("div", go, [n[21] ||= b("span", null, "进行中", -1), b("strong", null, x(ue.value), 1)]),
					b("div", _o, [n[22] ||= b("span", null, "成功", -1), b("strong", null, x(L(te).success || 0), 1)]),
					b("div", vo, [n[23] ||= b("span", null, "未成功", -1), b("strong", null, x(L(u).retryCount("unsuccessful")), 1)])
				]),
				l(Ei, { metrics: L(h).business_summary || L(h).metrics }, null, 8, ["metrics"])
			])) : f("", !0),
			b("section", yo, [
				b("div", bo, [b("h3", null, [
					n[24] ||= z("账号明细 ", -1),
					b("span", null, x(L(A).size ? "已选 " + L(A).size + " 个（可跨页）" : ""), 1),
					b("button", {
						type: "button",
						class: "bulk-link",
						disabled: !L(A).size,
						onClick: n[5] ||= (...e) => L(u).clearSelection && L(u).clearSelection(...e)
					}, "清空选择", 8, xo)
				]), b("div", So, [
					j(b("select", {
						"onUpdate:modelValue": n[6] ||= (e) => J.value = e,
						"aria-label": "重跑范围"
					}, [(i(), R(g, null, o(he, ([e, t]) => b("option", {
						key: e,
						value: e
					}, x(t), 9, Co)), 64))], 512), [[p, J.value]]),
					b("button", {
						type: "button",
						class: "jobs-tb-btn jobs-tb-btn--primary",
						"data-bulk-action": "retry",
						disabled: L(B) || !!L(W) || !L(u).retryCount(J.value),
						onClick: n[7] ||= (e) => ve(J.value, e)
					}, "重跑" + x(he.find((e) => e[0] === J.value)?.[1]) + " (" + x(L(u).retryCount(J.value)) + ")", 9, wo),
					b("button", {
						type: "button",
						class: "jobs-tb-btn",
						"data-bulk-action": "retry-selected",
						disabled: L(B) || !!L(W) || !L(A).size,
						onClick: n[8] ||= (e) => ve("selected", e)
					}, "重跑勾选" + x(L(A).size ? " (" + L(A).size + ")" : ""), 9, To)
				])]),
				L(M) ? (i(), R("p", Eo, "新轮次 #" + x(L(M)) + " 正在准备名单。", 1)) : f("", !0),
				b("div", Do, [b("span", Oo, "共 " + x(L($)(L(h)?.target_count)) + " 个账号 · 当前页 " + x(L(S)?.items.length || 0) + " 个", 1), l(U, {
					items: me.value,
					onRemove: n[9] ||= (e) => L(u).setFilter("")
				}, null, 8, ["items"])]),
				l(Ha, {
					ref_key: "targetTable",
					ref: q,
					scope: [
						L(m).batch_id,
						L(m).round_id,
						L(m).result_state,
						L(m).cursor
					].join(":"),
					items: L(S)?.items || [],
					selected: L(A),
					loading: L(P) || L(N) && !L(h),
					error: L(ee),
					"result-state": L(m).result_state || "",
					"result-counts": L(te),
					"result-total": L(h)?.target_count,
					"result-states": pe,
					"open-task": e.deps.callbacks.openTask,
					onFilter: L(u).setFilter,
					onToggle: L(u).toggleTarget,
					onSelectPage: L(u).selectPage,
					onRetry: L(u).loadTargets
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
				l($e, {
					"has-previous": L(K),
					"next-cursor": L(ie),
					"item-count": L(S)?.items.length || 0,
					"has-cursor": !!L(m).cursor,
					busy: L(P),
					label: "账号明细分页",
					onNext: L(u).next,
					onPrevious: L(u).previous,
					onFirst: L(u).first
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
			(i(), y(_, { to: "body" }, [b("dialog", {
				ref_key: "reportDialog",
				ref: oe,
				class: "bulk-page bulk-report-dialog",
				"data-bulk-report-dialog": "",
				"aria-labelledby": "bulkReportDialogTitle",
				"aria-describedby": "bulkReportDialogDescription",
				onCancel: w(Ce, ["prevent"]),
				onClick: we
			}, [b("header", ko, [b("div", null, [b("h2", Ao, x(L(Nn)(L(Yn)(L(h)))) + "报告", 1), b("p", jo, x(ae.value) + " · 批次 #" + x(L(m).batch_id) + " · " + x(L(m).round_id ? "所选轮次" : "当前结果"), 1)]), b("div", Mo, [b("button", {
				type: "button",
				class: "jobs-tb-btn",
				"data-bulk-report-close": "",
				"aria-label": "关闭批次报告",
				onClick: Ce
			}, [...n[25] ||= [z("关闭 ", -1), b("span", { "aria-hidden": "true" }, "×", -1)]]), b("button", {
				type: "button",
				class: "jobs-tb-btn",
				disabled: L(F),
				"data-bulk-action": "report-refresh",
				onClick: n[10] ||= (e) => L(u).refreshReport(!0)
			}, "刷新报告", 8, No)])]), L(E) ? (i(), R("section", {
				key: 0,
				"data-bulk-plan-report": "",
				class: "bulk-report-dialog-body",
				role: "region",
				"aria-label": "批次报告",
				"aria-busy": L(F)
			}, [l(fa, {
				"operation-key": L(Yn)(L(h)),
				report: L(C),
				error: L(H) ? "读取报告失败：" + L(H) : "",
				"format-date-time": e.deps.callbacks.formatDateTime,
				"on-retry": () => L(u).refreshReport(!0),
				loading: L(F)
			}, null, 8, [
				"operation-key",
				"report",
				"error",
				"format-date-time",
				"on-retry",
				"loading"
			])], 8, Po)) : f("", !0)], 544)])),
			l(L(We), {
				open: !!L(W),
				"onUpdate:open": n[13] ||= (e) => {
					e || L(u).cancelConfirmation();
				}
			}, {
				default: a(() => [l(L(Ue), null, {
					default: a(() => [l(L(He), { class: "bulk-vue-overlay" }), l(L(ze), {
						class: "bulk-vue-dialog",
						onEscapeKeyDown: n[12] ||= (e) => {
							e.preventDefault(), L(u).cancelConfirmation();
						},
						onCloseAutoFocus: xe
					}, {
						default: a(() => [
							l(L(Ge), null, {
								default: a(() => [z(x(L(W)?.title), 1)]),
								_: 1
							}),
							l(L(Ve), null, {
								default: a(() => [z(x(L(W)?.description), 1)]),
								_: 1
							}),
							b("p", null, "范围：" + x(L(W)?.scopeLabel) + " · 预计账号：" + x(L(W)?.count) + " 个", 1),
							b("div", Fo, [l(L(Be), {
								class: "jobs-tb-btn",
								"data-confirm-cancel": "",
								onClick: L(u).cancelConfirmation
							}, {
								default: a(() => [...n[26] ||= [z("返回", -1)]]),
								_: 1
							}, 8, ["onClick"]), b("button", {
								type: "button",
								class: "jobs-tb-btn jobs-tb-btn--danger",
								"data-confirm-submit": "",
								onClick: n[11] ||= (...e) => L(u).confirm && L(u).confirm(...e)
							}, x(L(W)?.label), 1)])
						]),
						_: 1
					})]),
					_: 1
				})]),
				_: 1
			}, 8, ["open"])
		], 8, Ua));
	}
}), [["__scopeId", "data-v-7b4557b3"]]), Lo = [
	"batch_id",
	"round_id",
	"result_state",
	"cursor",
	"q",
	"operation",
	"state",
	"created_from",
	"created_to"
], Ro = /* @__PURE__ */ new Set([
	"attention_required",
	"request_unknown",
	"manual_reconcile",
	"unknown",
	"unconfirmed"
]);
function zo(e = {}) {
	let t = [
		"list",
		"create",
		"detail"
	].includes(e.view || "") ? e.view : "list", n = {
		tab: "bulk",
		view: t
	};
	for (let t of Lo) typeof e[t] == "string" && e[t] && (n[t] = e[t]);
	if (t === "detail") {
		if (!/^[1-9]\d*$/.test(n.batch_id || "")) return {
			tab: "bulk",
			view: "list"
		};
		(n.q || e.reason_code) && (delete n.q, delete n.cursor), n.result_state && Ro.has(n.result_state) && (n.result_state = "failed");
	}
	return n;
}
// src/features/bulk/BulkPageShell.vue?vue&type=script&setup=true&lang.ts
var Bo = ["data-bulk-view"], Vo = { class: "bulk-page-heading" }, Ho = { "data-bulk-title": "" }, Uo = {
	key: 0,
	class: "bulk-heading-id"
}, Wo = {
	key: 0,
	class: "bulk-actions"
}, Go = ["aria-current"], Ko = { "data-bulk-content": "" }, qo = /*#__PURE__*/ F(/* @__PURE__ */ n({
	__name: "BulkPageShell",
	props: {
		deps: {},
		initialNavigation: {}
	},
	setup(e, { expose: n }) {
		let r = e, a = m(zo(r.initialNavigation)), o = m(null), c = T(() => o.value ?? a.value), u = m(a.value.view === "list" ? { ...a.value } : {
			tab: "bulk",
			view: "list"
		}), p = O(!1), h = O(!1), g = O(!1), _ = O(0), C = m(null), w = O(null), E = O(null), D = O(null), k = !1, A = 0, M = 0, P = !1, F, I = null, L = "", B = T(() => p.value && h.value), V = {
			...r.deps.callbacks,
			navigate: (e, t, n) => {
				ce(e, t, n);
			},
			updateNavigation: (e) => {
				ue(e);
			},
			notify: (e) => {
				_.value++, r.deps.callbacks.notify(e);
			},
			copyBatch: (e, t, n) => {
				de(e, t, n);
			}
		}, ee = {
			pending: () => (_.value, r.deps.intents.pending()),
			submit: async (e, t, n) => {
				try {
					return await r.deps.intents.submit(e, t, n);
				} finally {
					_.value++;
				}
			},
			recover: async (e) => {
				try {
					return await r.deps.intents.recover(e);
				} finally {
					_.value++;
				}
			}
		}, H = {
			api: r.deps.api,
			callbacks: V
		}, U = {
			...r.deps,
			intents: ee,
			callbacks: V
		}, W = {
			api: r.deps.api,
			intents: ee,
			callbacks: V,
			now: r.deps.now
		}, te = T(() => {
			_.value;
			try {
				return r.deps.intents.pending();
			} catch {
				return [];
			}
		}), ne = T(() => B.value ? o.value && D.value?.needsRefresh ? 2e3 : a.value.view === "list" ? 7e3 : a.value.view === "create" ? E.value?.needsRefresh ? 2e3 : 0 : D.value?.needsRefresh ? 2e3 : 0 : 0), G = T(() => a.value.view === "detail" ? D.value?.batchName || "批次详情" : a.value.view === "create" ? "新建批次" : "批量任务");
		function re() {
			h.value = !document.hidden && (r.deps.isVisible?.() ?? !0), B.value || (o.value = null), P !== B.value && (M++, P = B.value), w.value?.setVisible(B.value && a.value.view === "list"), E.value?.setVisible(B.value && a.value.view === "create"), D.value?.setVisible(B.value && (a.value.view === "detail" || !!o.value));
		}
		function K() {
			clearTimeout(F), F = void 0, !k && ne.value && (F = setTimeout(() => {
				F = void 0, re(), B.value && ie(!1);
			}, ne.value));
		}
		async function ie(e = !0) {
			if (await t(), k || (re(), !B.value)) return;
			let n = JSON.stringify([
				a.value,
				o.value,
				M
			]);
			if (I && L === n) return I;
			let r = (async () => {
				try {
					a.value.view === "list" ? await w.value?.refresh(!e) : a.value.view === "create" ? await E.value?.refresh(e) : await D.value?.refresh(e), o.value && await D.value?.refresh(e);
				} finally {
					_.value++;
				}
			})();
			I = r, L = n;
			try {
				await r;
			} finally {
				I === r && (I = null, L = ""), K();
			}
		}
		async function ae() {
			p.value = !0, await ie(!1);
		}
		async function q() {
			await t(), B.value && a.value.view === "detail" && await D.value?.showReport();
		}
		function oe(e) {
			p.value = e, re(), K();
		}
		function J() {
			return { ...a.value };
		}
		function se(e) {
			a.value.view === "list" && (u.value = { ...a.value }), A++, a.value = zo(e), a.value.view === "list" && (u.value = { ...a.value }), o.value = null;
		}
		async function ce(e, n = {}, i = !1) {
			if (i && e === "detail") {
				let i = ++A;
				if (o.value = zo({
					tab: "bulk",
					view: e,
					...n
				}), p.value = !0, await t(), re(), await D.value?.refresh(!1), k || i !== A || !B.value || !o.value) return;
				if (D.value?.error) {
					let e = D.value.error;
					r.deps.callbacks.notify(/失败|错误/.test(e) ? e : `打开报告失败：${e}`), le();
					return;
				}
				await D.value?.showReport(), K();
				return;
			}
			let s = e === "list" && a.value.view !== "list" && !Object.keys(n).length, c = s && a.value.view === "create" ? "replace" : "push";
			se(s ? u.value : {
				tab: "bulk",
				view: e,
				...n
			}), p.value = !0, r.deps.onNavigation(J(), c), await ie(!1);
		}
		function le() {
			o.value && (A++, o.value = null, re(), K());
		}
		async function ue(e) {
			le(), A++, a.value = zo({
				...a.value,
				...e
			}), r.deps.onNavigation(J(), Object.keys(e).every((e) => e === "cursor") ? "replace" : "push"), await t(), K();
		}
		async function de(e, t, n = "plan_check", r = "") {
			let i = JSON.parse(JSON.stringify({
				query: e,
				source: t
			}));
			C.value = {
				name: String(r || ""),
				operation_key: n,
				query: {
					...i.query,
					limit: null
				},
				source: i.source,
				parameters: {},
				max_concurrency: 10
			}, await ce("create");
		}
		async function fe(e = !1, t = "plan_check", n) {
			if (!n) {
				V.notify("账号范围未就绪，请返回账号页重试");
				return;
			}
			let r = e ? n.ids.map((e) => X(typeof e == "number" && Number.isSafeInteger(e) ? String(e) : e)) : [];
			e && !r.length ? V.notify("请先选择账号") : await de(n.query, e ? {
				kind: "ids",
				entity: "account",
				ids: r
			} : null, t, n.name);
		}
		async function pe() {
			await de(r.deps.adapter.normalize(), null);
		}
		async function me(e, n) {
			await t(), E.value?.restoreSelectionRequest(e, n);
		}
		async function he(e) {
			if (g.value) return;
			g.value = !0;
			let t = A;
			try {
				let n = xn(r.deps.intents, e);
				if (!n) return;
				let i = await r.deps.intents.recover(n);
				if (k || t !== A || !B.value) {
					let e = i.id || i.batch_id || i.round_id;
					V.notify(n.path === "/batches" ? `原批次 #${X(e)} 已创建` : `原请求回执已找回${e ? "，编号 #" + String(e) : ""}。`);
					return;
				}
				if (n.path === "/selections") C.value = null, await me(n.body, i), await ce("create"), V.notify("已找回原账号范围，新批次使用配置页已保存的设置。");
				else if (n.path === "/batches") {
					try {
						r.deps.storage.removeItem("turb_bulk_selection_v1");
					} catch {}
					await ce("detail", { batch_id: X(i.id || i.batch_id) });
				} else {
					let e = n.path.match(/^\/batches\/([1-9]\d*)\//);
					e && await ce("detail", { batch_id: e[1] }), V.notify("原请求回执已找回。");
				}
			} catch (e) {
				let t = e instanceof Error ? e.message : String(e);
				r.deps.callbacks.notify(/失败|错误/.test(t) ? t : `找回请求失败：${t}`);
			} finally {
				g.value = !1, _.value++;
			}
		}
		function ge() {
			let e = B.value;
			re(), !e && B.value ? ie(!1) : K();
		}
		return d(ne, K, { flush: "post" }), s(() => {
			re(), document.addEventListener("visibilitychange", ge);
		}), S(() => {
			k = !0, clearTimeout(F), document.removeEventListener("visibilitychange", ge);
		}), n({
			activate: ae,
			setVisible: oe,
			refresh: ie,
			showReport: q,
			navigationState: J,
			restoreNavigation: se,
			navigate: ce,
			fromAccounts: fe,
			recover: he,
			restoreSelectionRequest: me
		}), (e, t) => (i(), R("div", {
			class: "bulk-page bulk-page-shell",
			"data-bulk-vue": "",
			"data-bulk-view": a.value.view
		}, [
			b("header", Vo, [b("h2", Ho, [z(x(G.value) + " ", 1), a.value.view === "detail" ? (i(), R("span", Uo, "#" + x(a.value.batch_id), 1)) : f("", !0)]), a.value.view === "list" ? f("", !0) : (i(), R("div", Wo, [
				b("button", {
					type: "button",
					class: "jobs-tb-btn",
					"data-bulk-action": "back-list",
					onClick: t[0] ||= (e) => ce("list")
				}, "批次列表"),
				b("button", {
					type: "button",
					class: "jobs-tb-btn",
					"data-bulk-action": "refresh",
					onClick: t[1] ||= (e) => ie(!0)
				}, "刷新"),
				b("button", {
					type: "button",
					class: v(["jobs-tb-btn", a.value.view === "create" ? "is-current" : "jobs-tb-btn--primary"]),
					"aria-current": a.value.view === "create" ? "page" : void 0,
					"data-bulk-action": "new",
					onClick: pe
				}, "新建批次", 10, Go)
			]))]),
			a.value.view === "create" ? f("", !0) : (i(), y(cr, {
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
			b("div", Ko, [
				j(l(gn, {
					ref_key: "list",
					ref: w,
					navigation: a.value,
					deps: H
				}, null, 8, ["navigation"]), [[N, a.value.view === "list"]]),
				j(l(pi, {
					ref_key: "create",
					ref: E,
					navigation: a.value,
					deps: U,
					seed: C.value,
					visible: B.value && a.value.view === "create"
				}, null, 8, [
					"navigation",
					"seed",
					"visible"
				]), [[N, a.value.view === "create"]]),
				j(l(Io, {
					ref_key: "detail",
					ref: D,
					navigation: c.value,
					deps: W,
					visible: B.value && (a.value.view === "detail" || !!o.value),
					onReportClose: le
				}, null, 8, ["navigation", "visible"]), [[N, a.value.view === "detail"]])
			])
		], 8, Bo));
	}
}), [["__scopeId", "data-v-460cc17b"]]), Jo = "turb_bulk_intent:", Yo = /* @__PURE__ */ new Set([
	400,
	403,
	404,
	409,
	410,
	422,
	429
]);
function Xo(e) {
	return typeof e == "object" && !!e && !Array.isArray(e);
}
function Zo(e) {
	let t = { ...e };
	if (Xo(e.source)) {
		let { observed_summary_revision: n, observed_target_count: r, ...i } = e.source;
		t.source = i;
	}
	if (Xo(e.selection)) {
		let n = { ...e.selection }, r = n.kind === "targets" ? ["target_ids"] : ["states", "reason_codes"];
		for (let e of r) {
			let t = n[e];
			Array.isArray(t) && (n[e] = [...new Set(t)].sort());
		}
		t.selection = n;
	}
	return JSON.stringify(t, (e, t) => Xo(t) ? Object.fromEntries(Object.keys(t).sort().map((e) => [e, t[e]])) : t);
}
function Qo(e, t, n) {
	let r = /* @__PURE__ */ new Map();
	function i(e, t) {
		if (!t) return null;
		let n = JSON.parse(t);
		if (typeof n.key != "string" || typeof n.signature != "string") throw Error("未决请求记录无效，请先检查原回执");
		let r = JSON.parse(n.signature);
		if (typeof r.path != "string" || !Xo(r.body)) throw Error("未决请求内容无效，请先检查原回执");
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
			if (!r?.startsWith(Jo) || e && r !== e && !r.startsWith(e + ":")) continue;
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
			if (u.signature !== l) throw new _n("上一请求未收到回执，请先找回原请求，再提交新内容。", 0, "request_receipt_pending");
			return u.promise;
		}
		let d = i(a, t.getItem(a));
		if (d && d.signature !== l) throw new _n("上一请求未收到回执，请先找回原请求，再提交新内容。", 0, "request_receipt_pending");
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
			if (Yo.has(Number(e?.status))) try {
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
		let i = Jo + e;
		if (!/^retry:\d+$/.test(e)) return o(i, t, r);
		let c = Zo(r);
		for (let e of a(i)) if (e.path === t && Zo(e.body) === c) return s(e);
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
function $o(e, t) {
	e.replaceChildren();
	function n(t) {
		M(r(fa, { ...t }), e);
	}
	return n(t), {
		setView: n,
		destroy() {
			M(null, e);
		}
	};
}
// src/bulk.ts
var es = /* @__PURE__ */ new WeakMap();
function ts(e, t) {
	let n = es.get(e);
	if (n) return n;
	let r = ns(e, t);
	return es.set(e, r), r;
}
function ns(e, t) {
	let n = vn(), r = {
		get length() {
			return window.sessionStorage.length;
		},
		key: (e) => window.sessionStorage.key(e),
		getItem: (e) => window.sessionStorage.getItem(e),
		setItem: (e, t) => window.sessionStorage.setItem(e, t),
		removeItem: (e) => window.sessionStorage.removeItem(e)
	}, i = Qo(n, r, () => globalThis.crypto?.randomUUID?.() || `bulk-${Date.now()}-${Math.random().toString(36).slice(2)}`), a = D(qo, {
		initialNavigation: t.navigation,
		deps: {
			api: n,
			intents: i,
			storage: r,
			adapter: K(t.query),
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
			a.unmount(), es.delete(e);
		}
	});
}
function rs(e, i) {
	let a = m(i.view), o = m(), s = D(n({ setup: () => () => r(gn, {
		ref: o,
		navigation: a.value,
		deps: {
			api: vn(),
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
export { ts as mountBulk, rs as mountBulkList, $o as mountBulkReport };
