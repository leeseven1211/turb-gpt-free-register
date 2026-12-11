import { A as e, C as t, E as n, F as r, G as i, H as a, K as o, L as s, M as c, Q as l, R as u, S as d, T as f, _ as p, a as m, c as h, d as g, dt as _, et as v, f as y, ft as b, g as x, h as S, it as C, j as ee, k as w, l as T, lt as E, m as D, mt as O, n as k, o as A, ot as j, pt as M, r as N, s as P, t as F, tt as I, v as L, x as R } from "./_plugin-vue_export-helper-PNBfOiF6.js";
import { n as z, r as B, t as V } from "./ListFilterSummary-BtR7cY40.js";
import { t as H } from "./TableState-CvomNGls.js";
import { c as te, i as U, l as ne, o as re, r as W, s as ie, t as G } from "./queryAdapter-BgV5cgZC.js";
import { t as K } from "./errorLabels-BBfo7YJe.js";
import { D as ae, O as q, S as oe, b as se, d as ce, f as J, g as le, h as ue, l as de, m as fe, p as pe, u as me, v as Y, y as he } from "./PopoverTrigger-BpiHNojf.js";
import { t as ge } from "./useNativeDialog-B9Yd_dZw.js";
// node_modules/reka-ui/dist/Dialog/DialogRoot.js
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
		}), i = I(), a = I(), { modal: o, unmountOnHide: s } = j(n);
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
			open: E(r),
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
		return (a, o) => (r(), x(E(J), w(t, {
			type: e.as === "button" ? "button" : void 0,
			onClick: o[0] ||= (e) => E(n).onOpenChange(!1)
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
// node_modules/reka-ui/dist/Dialog/DialogContentImpl.js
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
		}), (t, c) => (r(), x(E(me), {
			"as-child": "",
			loop: "",
			trapped: n.trapFocus,
			present: n.present,
			onMountAutoFocus: c[5] ||= (e) => a("openAutoFocus", e),
			onUnmountAutoFocus: c[6] ||= (e) => a("closeAutoFocus", e)
		}, {
			default: i(() => [d(E(ce), w({
				id: E(o).contentId,
				ref: E(s),
				as: e.as,
				"as-child": e.asChild,
				present: n.present,
				"disable-outside-pointer-events": e.disableOutsidePointerEvents,
				role: "dialog",
				"aria-describedby": E(o).descriptionId,
				"aria-labelledby": E(o).titleId,
				"data-state": E(we)(E(o).open.value)
			}, t.$attrs, {
				onDismiss: c[0] ||= (e) => E(o).onOpenChange(!1),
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
		let n = e, o = t, s = _e(), c = he(o), { forwardRef: l, currentElement: d } = Y(), f = D(() => n.present ? d.value : void 0);
		ue(f);
		let p = D(() => {
			let { present: e, ...t } = n;
			return t;
		});
		return a(() => n.present, (e, t) => {
			!e && t && s.triggerElement.value?.focus();
		}), (t, a) => (r(), x(Te, w({
			...p.value,
			...E(c)
		}, {
			ref: E(l),
			present: e.present,
			"trap-focus": E(s).open.value,
			"disable-outside-pointer-events": n.disableOutsidePointerEvents,
			onCloseAutoFocus: a[0] ||= (e) => {
				e.defaultPrevented || (e.preventDefault(), E(s).triggerElement.value?.focus());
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
		let s = _e(), c = I(!1), l = I(!1), d = D(() => {
			let { present: e, ...t } = n;
			return t;
		});
		return a(() => n.present, (e, t) => {
			!e && t && (c.value || s.triggerElement.value?.focus(), c.value = !1, l.value = !1);
		}), (t, n) => (r(), x(Te, w({
			...d.value,
			...E(o)
		}, {
			present: e.present,
			"trap-focus": !1,
			"disable-outside-pointer-events": !1,
			onCloseAutoFocus: n[0] ||= (e) => {
				e.defaultPrevented || (c.value || E(s).triggerElement.value?.focus(), e.preventDefault()), c.value = !1, l.value = !1;
			},
			onInteractOutside: n[1] ||= (e) => {
				e.defaultPrevented || (c.value = !0, e.detail.originalEvent.type === "pointerdown" && (l.value = !0));
				let t = e.target;
				E(s).triggerElement.value?.contains(t) && e.preventDefault(), e.detail.originalEvent.type === "focusin" && l.value && e.preventDefault();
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
		let n = e, a = t, s = _e(), c = he(a), { forwardRef: l } = Y(), d = D(() => n.forceMount || !s.unmountOnHide.value);
		return (t, a) => (r(), x(E(pe), {
			present: E(s).open.value,
			"force-mount": d.value
		}, {
			default: i(({ present: a }) => [E(s).modal.value ? o((r(), x(Ee, w({
				key: 0,
				ref: E(l),
				present: !d.value || a
			}, {
				...n,
				...E(c),
				...t.$attrs
			}), {
				default: i(() => [u(t.$slots, "default")]),
				_: 3
			}, 16, ["present"])), [[P, e.forceMount || E(s).unmountOnHide.value || a]]) : o((r(), x(De, w({
				key: 1,
				ref: E(l),
				present: !d.value || a
			}, {
				...n,
				...E(c),
				...t.$attrs
			}), {
				default: i(() => [u(t.$slots, "default")]),
				_: 3
			}, 16, ["present"])), [[P, e.forceMount || E(s).unmountOnHide.value || a]])]),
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
		return (e, a) => (r(), x(E(J), w(t, { id: E(n).descriptionId }), {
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
		return a(() => t.present, (e) => o.value = e), Y(), (t, a) => (r(), x(E(J), {
			as: e.as,
			"as-child": e.asChild,
			"data-state": E(n).open.value ? "open" : "closed",
			style: { "pointer-events": "auto" },
			onPointerdown: a[0] ||= T(() => {}, [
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
		let t = e, n = _e(), { forwardRef: a } = Y(), s = D(() => t.forceMount || !n.unmountOnHide.value);
		return (t, c) => E(n)?.modal.value ? (r(), x(E(pe), {
			key: 0,
			present: E(n).open.value,
			"force-mount": s.value
		}, {
			default: i(({ present: r }) => [o(d(Ae, w(t.$attrs, {
				ref: E(a),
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
			]), [[P, e.forceMount || E(n).unmountOnHide.value || r]])]),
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
		return (e, n) => (r(), x(E(de), b(f(t)), {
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
		return Y(), (e, a) => (r(), x(E(J), w(t, { id: E(n).titleId }), {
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
		let s = I();
		return Fe({ onCancelElementChange: (e) => {
			s.value = e;
		} }), (t, n) => (r(), x(E(Oe), w({
			...a,
			...E(o)
		}, {
			role: "alertdialog",
			onPointerDownOutside: n[0] ||= T(() => {}, ["prevent"]),
			onInteractOutside: n[1] ||= T(() => {}, ["prevent"]),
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
		}), (e, n) => (r(), x(E(be), w(t, { ref: E(a) }), {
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
		return Y(), (e, n) => (r(), x(E(ke), b(f(t)), {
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
		return Y(), (e, n) => (r(), x(E(je), b(f(t)), {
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
		return (e, n) => (r(), x(E(de), b(f(t)), {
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
		return Y(), (e, t) => (r(), x(E(ye), w(E(n), { modal: !0 }), {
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
		return Y(), (e, n) => (r(), x(E(Ne), b(f(t)), {
			default: i(() => [u(e.$slots, "default")]),
			_: 3
		}, 16));
	}
}), Ue = ["aria-label", "aria-busy"], We = { class: "cursor-pagination__layout" }, Ge = {
	class: "cursor-pagination__count",
	"aria-live": "polite"
}, Ke = { class: "cursor-pagination__actions" }, qe = ["disabled"], Je = ["disabled"], Ye = ["disabled"], Xe = /*#__PURE__*/ F(/* @__PURE__ */ t({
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
		return (t, n) => (r(), L("nav", {
			class: "cursor-pagination",
			"aria-label": e.label,
			"aria-busy": e.busy
		}, [S("div", We, [S("span", Ge, "本页 " + O(e.itemCount) + " 个", 1), S("div", Ke, [
			e.hasCursor ? (r(), L("button", {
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
], Tt = { class: "list-filter-actions" }, Et = ["disabled"], Dt = { class: "bl-filter-fields" }, Ot = ["value"], kt = ["value"], At = { class: "list-filter-actions" }, jt = ["disabled"], Mt = /*#__PURE__*/ F(/* @__PURE__ */ t({
	__name: "BulkListFilters",
	props: {
		navigation: {},
		view: {}
	},
	emits: ["apply", "remove"],
	setup(e, { expose: t, emit: n }) {
		let c = e, l = n, u = I(null), f = I("");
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
		} }), (t, n) => (r(), L(g, null, [
			S("th", ft, [d(B, {
				label: "批次名称或编号",
				"trigger-label": "批次",
				active: !!e.navigation.q,
				summary: e.navigation.q,
				open: u.value === "q",
				"onUpdate:open": n[2] ||= (e) => u.value = e ? "q" : null
			}, {
				default: i(() => [S("form", {
					class: "bl-filter-fields",
					onSubmit: T(v, ["prevent"])
				}, [S("label", null, [n[20] ||= R("名称或批次号", -1), o(S("input", {
					"onUpdate:modelValue": n[0] ||= (e) => f.value = e,
					type: "search",
					placeholder: "搜索批次名称或编号",
					autocomplete: "off"
				}, null, 512), [[A, f.value]])]), S("div", pt, [S("button", {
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
			S("th", null, [d(B, {
				label: "操作类型",
				active: !!e.navigation.operation,
				summary: E(Ze)[e.navigation.operation || ""] || e.navigation.operation,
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
					}, null, 40, _t), n[22] ||= R("全部操作", -1)]),
					(r(!0), L(g, null, s(E(Ze), (t, n) => (r(), L("label", {
						class: "list-filter-option",
						key: n
					}, [S("input", {
						type: "radio",
						name: "bulk-list-operation",
						value: n,
						checked: e.navigation.operation === n,
						onChange: (e) => m("operation", n),
						onClick: (e) => _("operation", n, e)
					}, null, 40, vt), R(O(t), 1)]))), 128))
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
			S("th", null, [d(B, {
				label: "状态",
				active: !!e.navigation.state,
				summary: E($e)[e.navigation.state || ""] || e.navigation.state,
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
					}, null, 40, Ct), n[24] ||= R("全部状态", -1)]),
					(r(!0), L(g, null, s(E($e), (t, n) => (r(), L("label", {
						class: "list-filter-option",
						key: n
					}, [S("input", {
						type: "radio",
						name: "bulk-list-state",
						value: n,
						checked: e.navigation.state === n,
						onChange: (e) => m("state", n),
						onClick: (e) => _("state", n, e)
					}, null, 40, wt), R(O(t), 1)]))), 128))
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
			S("th", null, [d(B, {
				label: "创建时间",
				active: !!(e.navigation.created_from || e.navigation.created_to),
				summary: `${e.navigation.created_from || "不限"} 至 ${e.navigation.created_to || "不限"}`,
				open: u.value === "date",
				"onUpdate:open": n[19] ||= (e) => u.value = e ? "date" : null
			}, {
				default: i(() => [S("div", Dt, [
					S("label", null, [n[26] ||= R("开始日期", -1), S("input", {
						type: "date",
						value: e.navigation.created_from,
						onChange: n[13] ||= (e) => m("created_from", e.target.value),
						onKeydown: n[14] ||= h(T((e) => u.value = null, ["prevent"]), ["enter"])
					}, null, 40, Ot)]),
					S("label", null, [n[27] ||= R("截止日期", -1), S("input", {
						type: "date",
						value: e.navigation.created_to,
						onChange: n[15] ||= (e) => m("created_to", e.target.value),
						onKeydown: n[16] ||= h(T((e) => u.value = null, ["prevent"]), ["enter"])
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
}, Ht = { class: "bl-results" }, Ut = ["disabled", "onClick"], Wt = ["disabled", "onClick"], Gt = { class: "bl-date" }, Kt = ["disabled", "onClick"], qt = /*#__PURE__*/ F(/* @__PURE__ */ t({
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
		return (t, a) => (r(), L("table", Nt, [S("thead", null, [S("tr", null, [u(t.$slots, "default", {}, void 0, !0)])]), S("tbody", null, [(r(!0), L(g, null, s(e.rows, (t) => (r(), L("tr", {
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
			}, O(t.name), 9, It), S("span", {
				class: "bl-secondary",
				title: `批次 #${t.id}`
			}, "#" + O(t.id), 9, Lt)]),
			S("td", null, O(t.operation), 1),
			S("td", null, [S("span", { class: _(["ui-badge bl-status", `ui-badge--${E(Qe)(t.state)}`]) }, O(t.status), 3)]),
			S("td", Rt, [t.total !== null && t.done !== null ? (r(), L(g, { key: 0 }, [S("span", zt, [R(O(t.done) + " / " + O(t.total) + " ", 1), S("span", null, O(t.percent) + "%", 1)]), S("progress", {
				value: t.done,
				max: Math.max(1, t.total),
				"aria-label": `已结束 ${t.done} 个，共 ${t.total} 个`
			}, null, 8, Bt)], 64)) : (r(), L("span", Vt, O(t.total === null ? "名单准备中" : "结果待汇总"), 1))]),
			S("td", null, [S("div", Ht, [S("button", {
				type: "button",
				class: "bl-result is-success",
				"data-bulk-result": "success",
				disabled: e.stale || !t.counts.success,
				onClick: (e) => n("open", t.id, "success")
			}, " 成功 " + O(t.known ? t.counts.success || 0 : "—"), 9, Ut), S("button", {
				type: "button",
				class: "bl-result is-failed",
				"data-bulk-result": "failed",
				disabled: e.stale || !t.counts.failed,
				onClick: (e) => n("open", t.id, "failed")
			}, " 失败 " + O(t.known ? t.counts.failed || 0 : "—"), 9, Wt)])]),
			S("td", Gt, O(t.createdAt), 1),
			S("td", null, [S("button", {
				type: "button",
				class: "ui-link",
				"data-bulk-report": "",
				disabled: e.stale,
				onClick: (e) => n("report", t.id)
			}, " 查看报告 ", 8, Kt)])
		], 8, Pt))), 128)), e.rows.length ? p("", !0) : (r(), x(H, {
			key: 0,
			colspan: 7,
			loading: e.loading,
			error: e.error ? " " : "",
			"loading-title": "正在加载批次…",
			"error-title": "暂时无法读取批次",
			title: e.filtered ? "没有匹配的批次" : "还没有批次",
			text: "选择操作和账号范围，即可集中执行与追踪结果。"
		}, {
			default: i(() => [!e.loading && !e.error ? (r(), L("button", {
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
	let n = C(en(e())), r = C(null), i = C([]), o = D(() => i.value.length > 0), s = I(!1), c = I(!1), u = I(""), d = !1, f, p;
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
	function ee() {
		if (s.value && !c.value && n.value.cursor) return i.value = [], _({ cursor: "" });
	}
	function w(e) {
		s.value = e, e || m();
	}
	return a(e, (e) => {
		e.view === "list" ? h(en(e)) && (i.value = [], s.value && g()) : m();
	}, { deep: !0 }), l(() => {
		d = !0, m();
	}), {
		navigation: v(n),
		items: D(() => r.value?.items ?? []),
		summary: D(() => r.value?.summary ?? {}),
		nextCursor: D(() => r.value?.nextCursor ?? null),
		loading: v(c),
		visible: v(s),
		error: v(u),
		hasPrevious: o,
		stale: D(() => !r.value),
		refresh: g,
		setVisible: w,
		applyFilters: y,
		removeFilter: b,
		next: x,
		previous: S,
		first: ee,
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
}, gn = ["disabled"], _n = ["disabled"], vn = ["disabled"], yn = /*#__PURE__*/ F(/* @__PURE__ */ t({
	__name: "BulkList",
	props: {
		navigation: {},
		deps: {}
	},
	setup(e, { expose: t }) {
		let n = e, a = tn(() => n.navigation, n.deps), { navigation: o, items: c, summary: l, nextCursor: u, loading: f, visible: m, error: h, hasPrevious: v, stale: y } = a, b = I(), C = I(), ee = D(() => ot(c.value, (e) => n.deps.callbacks.formatDateTime(e))), w = D(() => dt(o.value)), T = D(() => lt(l.value, w.value.length > 0)), k = D(() => ut(l.value));
		function A(e, t) {
			m.value && !y.value && n.deps.callbacks.navigate("detail", {
				batch_id: e,
				...t ? { result_state: t } : {}
			});
		}
		function j(e) {
			m.value && !y.value && n.deps.callbacks.navigate("detail", { batch_id: e }, !0);
		}
		function N() {
			let e = window.getSelection();
			return y.value || !(e?.toString() && C.value?.contains(e.anchorNode));
		}
		async function P(e = !1) {
			N() && await a.refresh(e, N);
		}
		function F(e) {
			e || b.value?.close(), a.setVisible(e);
		}
		return t({
			refresh: P,
			setVisible: F
		}), (t, m) => (r(), L("section", {
			class: "ui-list bl-root",
			"aria-label": "批次列表",
			"aria-busy": E(f)
		}, [
			T.value.length ? (r(), L("div", {
				key: 0,
				class: "bl-kpis",
				style: M({ "--bl-kpi-count": T.value.length }),
				"aria-label": "当前筛选范围的全部批次统计",
				title: "统计覆盖当前筛选范围的全部批次；同一账号在不同批次分别计数，批次内取账号当前结果。"
			}, [(r(!0), L(g, null, s(T.value, (e) => (r(), L("div", {
				key: e.key,
				class: _(["bl-kpi", `is-${e.tone}`]),
				"data-bulk-stat": e.key,
				title: e.key === "success_rate" ? "成功率 = 成功 ÷（成功 + 部分成功 + 失败），不含待执行、取消和未执行。" : void 0
			}, [
				S("span", null, O(e.label), 1),
				S("div", an, [S("strong", { title: e.display }, [R(O(e.display), 1), e.value === null ? p("", !0) : (r(), L("small", sn, O(e.unit), 1))], 8, on), e.detail ? (r(), L("span", {
					key: 0,
					class: "bl-kpi-detail",
					title: e.detail
				}, O(e.detail), 9, cn)) : p("", !0)]),
				e.key === "success_rate" && k.value.length ? (r(), L("span", {
					key: 0,
					class: "bl-kpi-rail",
					role: "img",
					"aria-label": k.value.map((e) => `${e.label} ${e.value}`).join("，")
				}, [(r(!0), L(g, null, s(k.value, (e) => (r(), L("i", {
					key: e.key,
					class: _(`is-${e.key}`),
					style: M({ width: e.width }),
					"aria-hidden": "true"
				}, null, 6))), 128))], 8, ln)) : p("", !0)
			], 10, rn))), 128))], 4)) : p("", !0),
			S("div", un, [S("div", dn, [E(l).total_batches == null ? p("", !0) : (r(), L("span", fn, O(Number(E(l).total_batches).toLocaleString("zh-CN")) + " 批", 1)), d(V, {
				items: w.value,
				onRemove: E(a).removeFilter
			}, null, 8, ["items", "onRemove"])]), S("div", pn, [
				w.value.length ? (r(), L("button", {
					key: 0,
					type: "button",
					class: "ui-link",
					onClick: m[0] ||= (...e) => E(a).resetFilters && E(a).resetFilters(...e)
				}, "清除筛选")) : p("", !0),
				S("button", {
					type: "button",
					class: "ui-button ui-refresh-button",
					disabled: E(f),
					onClick: m[1] ||= (e) => E(a).refresh()
				}, O(E(f) ? "刷新中…" : "刷新"), 9, mn),
				S("button", {
					type: "button",
					class: "ui-button ui-button--primary",
					onClick: m[2] ||= (t) => e.deps.callbacks.navigate("create")
				}, "新建批次")
			])]),
			E(h) ? (r(), L("div", hn, [
				S("span", null, O(E(h)), 1),
				S("button", {
					type: "button",
					class: "ui-link",
					disabled: E(f),
					onClick: m[3] ||= (e) => E(a).refresh()
				}, "重试", 8, gn),
				E(y) && E(o).cursor ? (r(), L("button", {
					key: 0,
					class: "ui-link",
					type: "button",
					disabled: E(f),
					onClick: m[4] ||= (...e) => E(a).first && E(a).first(...e)
				}, " 返回首页", 8, _n)) : p("", !0),
				E(y) && E(v) ? (r(), L("button", {
					key: 1,
					class: "ui-link",
					type: "button",
					disabled: E(f),
					onClick: m[5] ||= (...e) => E(a).previous && E(a).previous(...e)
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
				rows: ee.value,
				stale: E(y),
				loading: E(f),
				error: E(h),
				filtered: !!w.value.length,
				onOpen: A,
				onReport: j,
				onCreate: m[6] ||= (t) => e.deps.callbacks.navigate("create")
			}, {
				default: i(() => [d(Mt, {
					ref_key: "filters",
					ref: b,
					navigation: E(o),
					view: n.navigation.view,
					onApply: E(a).applyFilters,
					onRemove: E(a).removeFilter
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
			E(y) ? p("", !0) : (r(), x(Xe, {
				key: 2,
				"has-previous": E(v),
				"next-cursor": E(u),
				"item-count": E(c).length,
				"has-cursor": !!E(o).cursor,
				busy: E(f),
				label: "批次分页",
				onPrevious: E(a).previous,
				onNext: E(a).next,
				onFirst: E(a).first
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
}), [["__scopeId", "data-v-6eaf034f"]]);
// src/api/bulk.ts
function X(e) {
	if (typeof e != "string" || !/^[1-9]\d*$/.test(e)) throw Error("任务标识无效");
	return e;
}
var bn = class extends Error {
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
// src/api/bulkCreateRead.ts
function Sn(e) {
	return `/query-facets?query=${encodeURIComponent(e)}`;
}
function Cn(e) {
	return `/selections/${encodeURIComponent(e)}?page_size=1`;
}
// src/features/bulk/contracts.ts
function wn(e, t) {
	let n = e.pending();
	return t ? n.find((e) => e.storageKey === t.storageKey && e.key === t.key) : n[0];
}
// src/features/bulk/useBulkCreate.ts
var Tn = "turb_bulk_draft_v1", En = "turb_bulk_selection_v1", Dn = (e) => JSON.parse(JSON.stringify(e)), On = (e) => e && typeof e == "object" && !Array.isArray(e) ? e : {};
function kn(e) {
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
	}, r = I(t()), i = I(null), a = I(null), o = I({}), s = I(null), c = I(!1), u = I(!1), d = I(!1), f = I(""), p = I(""), m = I(""), h = I(0), g = /* @__PURE__ */ new Map(), _ = /* @__PURE__ */ new Set(), v = 0, y = !1, b = !0, x = !1, S = null, C = null, ee = null, w = null, T, E = D(() => a.value?.operations || []), O = D(() => E.value.find((e) => e.key === r.value.operation_key)), k = D(() => String(O.value?.effective_settings?.config_revision ?? O.value?.config_revision ?? a.value?.config_revision ?? "")), A = D(() => i.value?.state || i.value?.status || ""), j = D(() => A.value === "preparing"), M = D(() => Number(a.value?.limits?.concurrency_max) || 128), N = D(() => {
		h.value;
		try {
			return e.intents.pending();
		} catch {
			return null;
		}
	}), P = D(() => N.value?.length ?? 1), F = D(() => A.value === "ready" ? Number(i.value?.target_count ?? i.value?.total_count) : r.value.source?.kind === "ids" ? r.value.source.ids.length : r.value.source ? null : s.value), L = D(() => {
		let { source: e, query: t } = r.value;
		if (e?.kind === "ids") return `已选 ${e.ids.length} 个账号`;
		if (e?.kind === "batch_targets") return `批次 #${e.batch_id} 的固定名单`;
		let n = [];
		return t.plus_scope !== "all" && n.push(G(t.archived, t.plus_scope)), t.filters.email && n.push(`邮箱含「${t.filters.email}」`), n.join("，") || "按当前筛选";
	}), R = D(() => u.value ? "正在固定账号范围…" : A.value === "ready" ? "账号范围已固定" : F.value === 0 ? "没有匹配账号" : "匹配账号数量"), z = D(() => u.value ? "正在准备本批次，请稍候" : A.value === "ready" ? "将使用这份固定名单创建批次" : F.value === 0 ? "请调整账号筛选条件" : r.value.source?.kind === "batch_targets" ? "创建时沿用原批次固定名单" : r.value.source?.kind === "ids" ? "将使用已选账号创建批次" : s.value == null ? "正在统计，创建时会核对最终数量" : `当前条件匹配 ${s.value} 个账号，将全部执行`), B = D(() => O.value?.availability?.available === !1 ? `当前设置不可用：${O.value.availability.reason || On(O.value.availability).reason_code || "请检查配置"}。请到配置页调整。` : "");
	function V() {
		try {
			e.storage.setItem(Tn, JSON.stringify(r.value));
		} catch {}
	}
	function H() {
		try {
			i.value ? e.storage.setItem(En, JSON.stringify(i.value)) : e.storage.removeItem(En);
		} catch {}
	}
	function te(e) {
		return [e?.request_parameters, e?.parameters].some((e) => Object.keys(e || {}).some((e) => e !== "timezone_offset_min" || r.value.operation_key !== "plan_check"));
	}
	function ne(n) {
		let r = On(n), i = e.adapter.normalize(On(r.query)), a = r.source && typeof r.source == "object" ? Dn(r.source) : null;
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
	function W(e, t) {
		let n = ne(e);
		r.value = n.draft;
		let a = On(t);
		i.value = typeof a.id == "string" ? Dn(a) : null, (n.limited || te(i.value)) && (i.value = null), V(), H();
	}
	W(n(Tn), n(En));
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
	let oe = (e) => On(e).name === "AbortError";
	function se(e) {
		b = e, e || (clearTimeout(T), _.forEach((e) => e.abort()));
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
		y || (a.value = t, E.value.some((e) => e.key === r.value.operation_key) || (r.value.operation_key = E.value[0]?.key || "", i.value = null, H(), V()));
	}
	async function le() {
		if (!b || y) return;
		let t = v, n = JSON.stringify(e.adapter.normalize(r.value.query)), i = g.get(n);
		if (i && e.now() - i.at < 3e4) {
			o.value = i.facets, s.value = i.matched;
			return;
		}
		s.value = null;
		let a = await ce(Sn(n)), c = On(a.facets || a), l = a.matched == null ? null : Number(a.matched);
		g.set(n, {
			facets: c,
			matched: l,
			at: e.now()
		}), g.size > 10 && g.delete(g.keys().next().value), !y && t === v && n === JSON.stringify(e.adapter.normalize(r.value.query)) && (o.value = c, s.value = l);
	}
	function ue() {
		if (clearTimeout(T), !b) return;
		let e = v;
		T = setTimeout(() => {
			le().catch((t) => {
				!oe(t) && !y && e === v && q(t, "筛选选项更新失败：");
			});
		}, 350);
	}
	function de() {
		v++, w = null, u.value = !1, i.value = null, H();
	}
	function fe(e) {
		de(), clearTimeout(T), W(Dn(e), null), s.value = null, K(), x && ue();
	}
	function pe(e, t) {
		u.value || (e === "name" ? r.value.name = String(t) : r.value.max_concurrency = Number(t), V());
	}
	function me(e) {
		u.value || r.value.operation_key === e || (r.value.operation_key = e, de(), K(), V());
	}
	function Y(t) {
		if (u.value) return;
		let n = e.adapter.normalize({
			...t,
			limit: null
		});
		JSON.stringify(n) !== JSON.stringify(r.value.query) && (r.value.query = n, s.value = null, de(), K(), V(), ue());
	}
	function he(e, t) {
		let n = Dn(r.value.query);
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
		u.value || (r.value.source = null, r.value.query = e.adapter.normalize(), s.value = null, de(), K(), V(), ue());
	}
	function ve(t, n) {
		return e.callbacks.facetLabel?.(t, n) || n;
	}
	function ye(e) {
		let t = U.find((t) => t.key === e);
		if (!t || t.kind !== "enum") return [];
		let n = a.value?.query_schema?.fields, i = Array.isArray(n) ? n.map(On).find((t) => t.key === e) : void 0, s = i?.options ?? i?.enum ?? i?.values, c = o.value[e], l = e === "promotion" ? c ?? [] : c ?? (Array.isArray(s) ? s : []), u = e !== "promotion" && c == null && Array.isArray(s), d = e === "promotion" ? { promotion: l.map((e) => {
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
		return re(r.value.query, d, t, ve);
	}
	function be(e) {
		return ye(e).flatMap((e) => e.options);
	}
	let xe = D(() => {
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
		let e = O.value?.parameter_schema;
		return e?.timezone_offset_min || On(e?.properties).timezone_offset_min ? { timezone_offset_min: (/* @__PURE__ */ new Date()).getTimezoneOffset() } : {};
	}
	async function Ce() {
		if (!i.value || !b || y) return;
		let e = X(i.value.id), t = v, n = await ce(Cn(e));
		y || t !== v || i.value?.id !== e || (i.value = {
			...i.value,
			...n
		}, H());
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
		w = null, u.value = !1;
		let r = t;
		if (r.code === "selection_consumed" && r.details?.existing_batch_id) K(), m.value = String(r.details.existing_batch_id), e.callbacks.notify(`${ae(t, "创建失败：")}，批次 #${m.value}`);
		else if (["config_revision_changed", "selection_settings_mismatch"].includes(r.code)) {
			i.value = null, H(), f.value = "", p.value = "";
			try {
				await J(!0);
			} catch (e) {
				q(e, "配置读取失败：");
			}
			!y && n === v && e.callbacks.notify("配置已更新，请重新创建批次。");
		} else r.code === "selection_expired" && (i.value = null, H()), q(t, "创建失败：");
	}
	async function Ee() {
		let t = w;
		if (!t || t.epoch !== v || ee === v || y || !b) return;
		let n = v;
		ee = n;
		try {
			if (A.value === "preparing") return;
			let a = i.value;
			if (!a || A.value !== "ready") throw new bn(a?.error?.message || a?.error_detail?.message || "账号范围准备失败，请重试", 0, a?.error_code || "selection_preparation_failed");
			if (Number(a.target_count ?? a.total_count) <= 0) throw new bn("没有匹配账号，请调整筛选条件", 0, "selection_empty");
			let o = O.value;
			if (!o) throw new bn("没有可用的批量操作", 0, "operation_unavailable");
			let s = {
				name: r.value.name,
				selection_id: X(a.id),
				selection_revision: a.selection_revision,
				operation: {
					key: o.key,
					version: o.version || 1
				},
				expected_config_revision: a.config_revision || k.value,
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
			i.value = null, H(), w = null, u.value = !1, e.callbacks.notify(b ? t.paused ? "批次已创建并暂停，可在详情继续执行" : "批次已受理，正在后台提交目标" : `原批次 #${l} 已创建${t.paused ? "并暂停" : ""}`), b && e.callbacks.navigate("detail", { batch_id: l });
		} catch (e) {
			await Te(e, n);
		} finally {
			h.value++, ee === n && (ee = null);
		}
	}
	async function De(t = !1) {
		if (u.value || d.value || y || !b) return;
		K();
		let n = Number(r.value.max_concurrency);
		if (!Number.isInteger(n) || n < 1 || n > M.value) {
			q(new bn(`本批并发上限需为 1–${M.value} 的整数`, 0, "invalid_concurrency", {}, "max_concurrency"));
			return;
		}
		if (r.value.name.length > 120) {
			q(new bn("批次名称最多 120 个字符", 0, "invalid_name", {}, "name"));
			return;
		}
		if (!O.value) {
			q(new bn("请先读取可用的批量操作", 0, "operation_unavailable"));
			return;
		}
		te(i.value) && (i.value = null, H());
		let a = v;
		w = {
			epoch: a,
			paused: t
		}, u.value = !0;
		try {
			if (!["ready", "preparing"].includes(A.value)) {
				let t = O.value, n = {
					operation: {
						key: t.key,
						version: t.version || 1
					},
					source: Dn(r.value.source || {
						kind: "query",
						query: e.adapter.normalize({
							...r.value.query,
							limit: null
						})
					}),
					parameters: Se(),
					expected_config_revision: k.value
				}, o = await e.intents.submit("selection", "/selections", n);
				if (y || a !== v) return;
				i.value = {
					...o,
					request_parameters: n.parameters,
					config_revision: n.expected_config_revision
				}, H(), V();
			}
			A.value === "preparing" && await Ce(), !y && a === v && await Ee();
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
				!oe(e) && t === v && (w ? await Te(e, t) : q(e, "读取账号范围失败："));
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
		let i = On(n.source), a = On(n.operation), o = e.adapter.normalize(i.kind === "query" ? On(i.query) : {}), s = {
			...t(),
			operation_key: String(a.key || "plan_check"),
			query: o,
			source: i.kind === "query" ? null : i
		};
		de(), W(s, {
			...r,
			request_parameters: On(n.parameters),
			config_revision: n.expected_config_revision
		});
	}
	async function Ae(t) {
		if (d.value || u.value || y) return;
		d.value = !0, K();
		let n = v;
		try {
			let r = wn(e.intents, t);
			if (!r) return;
			let a = await e.intents.recover(r);
			if (y || n !== v || !b) {
				e.callbacks.notify(r.path === "/batches" ? `原批次 #${X(a.id || a.batch_id)} 已创建` : "原请求回执已找回，当前草稿保留。");
				return;
			}
			if (r.path === "/selections") ke(r.body, a), e.callbacks.navigate("create"), e.callbacks.notify("已找回原账号范围，新批次使用配置页已保存的设置。");
			else if (r.path === "/batches") i.value = null, H(), e.callbacks.navigate("detail", { batch_id: X(a.id || a.batch_id) });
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
		y = !0, v++, clearTimeout(T), _.forEach((e) => e.abort()), _.clear(), w = null;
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
		operations: E,
		operation: O,
		configRevision: k,
		selectionState: A,
		needsRefresh: j,
		concurrencyMax: M,
		pendingCount: P,
		pendingReceipts: N,
		count: F,
		scopeLabel: L,
		summary: R,
		hint: z,
		availabilityWarning: B,
		chips: xe,
		accountFilters: U,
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
var An = {
	plan_check: "查套餐",
	token_refresh: "刷新 AT",
	password_setup: "补密码",
	twofa_setup: "补 2FA",
	codex_retry: "补 Codex",
	account_completion: "组合补全"
}, Z = (e) => typeof e == "object" && e && !Array.isArray(e) ? e : {}, jn = (e) => Array.isArray(e) ? e.map(Z) : [], Mn = (e) => An[String(e)] || String(e || "—");
function Q(e) {
	if (typeof e != "number" && (typeof e != "string" || !e.trim())) return null;
	let t = Number(e);
	return Number.isFinite(t) && t >= 0 ? t : null;
}
var $ = (e) => Q(e) === null ? "—" : Math.floor(Number(e)).toLocaleString("zh-CN");
function Nn(e) {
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
function Pn(e) {
	let t = Z(e.view);
	if (t.kind !== "round") return "当前结果 · 每个账号取最近一轮";
	let n = Q(t.round_no);
	return n === null || !Number.isSafeInteger(n) || n < 1 ? "所选轮次 · 固定名单" : n === 1 ? "首轮名单" : `重跑 ${n - 1} · 固定名单`;
}
var Fn = {
	free: "Free",
	plus: "Plus",
	pro: "Pro",
	team: "Team",
	business: "Business",
	enterprise: "Enterprise",
	go: "Go",
	unknown: "尚未确认"
}, In = {
	free_trial: "免费试用",
	half_price: "半价优惠",
	discount: "折扣优惠",
	other_discount: "其他折扣",
	other_promo: "其他优惠"
};
function Ln(e, t, n) {
	let r = typeof t == "string" ? t : "";
	return Object.hasOwn(e, r) ? e[r] : r || n;
}
var Rn = (e) => Ln(Fn, e, "尚未确认"), zn = (e) => Ln(In, e, "其他优惠");
function Bn(e, t) {
	return `${Math.max(0, Math.min(100, t > 0 ? (Q(e) || 0) / t * 100 : 0))}%`;
}
var Vn = {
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
	...In
})) Vn[`account.plus_offer.${e}`] = `优惠 · ${t}`;
for (let [e, t] of Object.entries({
	unchanged: "优惠未变化",
	new_offer: "新增优惠",
	offer_removed: "优惠消失",
	changed: "优惠变化",
	not_comparable: "历史条件不可比较"
})) Vn[`account.comparison.${e}`] = t;
for (let [e, t] of Object.entries({
	password: "密码",
	twofa: "2FA",
	codex: "Codex",
	access_token: "AT",
	plan_check: "套餐"
})) Vn[`step.${e}.confirmed`] = `${t} · 已完成`, Vn[`step.${e}.pending`] = `${t} · 待完成`;
function Hn(e) {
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
			let e = Ln(Vn, a, a), s = t ? `${t} · ${e}` : e;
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
var Un = {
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
}, Wn = [
	"attention_required",
	"request_unknown",
	"manual_reconcile",
	"unknown",
	"unconfirmed"
], Gn = (e) => "is-" + (Wn.includes(String(e)) ? "failed" : String(e || "preparing")), Kn = (e) => {
	let t = Gn(e).slice(3);
	return t === "success" ? "success" : t === "failed" ? "danger" : [
		"attention_required",
		"partial_success",
		"paused"
	].includes(t) ? "warning" : [
		"running",
		"active",
		"preparing"
	].includes(t) ? "active" : "neutral";
}, qn = (e) => Un[Wn.includes(String(e)) ? "failed" : String(e)] || String(e || "—"), Jn = (e) => String(Z(e?.operation).key || e?.operation_key || e?.action_key || "");
function Yn(e) {
	let t = {};
	for (let [n, r] of Object.entries(Z(e))) {
		let e = Wn.includes(n) ? "failed" : n;
		t[e] = (t[e] || 0) + (Q(r) || 0);
	}
	return t;
}
var Xn = (e) => X(e.canonical_target_id || e.target_id || e.id);
function Zn(e) {
	return e == null || e === "" ? null : X(e);
}
function Qn(e) {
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
		let t = [`查询${qn(e.query_outcome)}`];
		return e.account_plan_type && t.push(`套餐 ${e.account_plan_type}`), e.confirmed_no_offer ? t.push("本次确认无优惠") : e.plus_offer_kind && e.plus_offer_kind !== "unknown" && t.push(zn(e.plus_offer_kind)), e.comparison && e.comparison !== "not_comparable" && t.push({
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
function $n(e) {
	let t = Z(e.result), n = Z(t.result || e.result_summary || t), r = Z(e.reason || t.reason || e.error || e.error_info), i = Z(e.display_snapshot || e.display), a = Z(e.execution), o = jn(e.owned_runs)[0] || {}, s = Xn(e), c = Zn(e.account_id || i.account_id || i.id || e.entity_id) || s, l = String(i.email || e.email || `账号 #${c}`), u = String(n.summary || n.message || e.result_label || e.summary_text || Qn(n) || "等待本轮结果"), d = String(r.summary || r.cause_summary || r.label || r.message || e.reason_label || e.reason_code || r.code || ""), f = [r.summary || r.cause_summary || r.message || e.error_message || d, r.display_code || r.code || e.reason_code].filter(Boolean).join("\n"), p = String(e.stage_label || e.current_stage_label || e.stage || "").trim(), m = Object.entries(Z(n.capabilities)).map(([e, t]) => `${Mn(e)}：${qn(Z(t).state || Z(t).status)}`).join("\n"), h = e.state || e.outcome || e.status;
	return {
		id: s,
		accountId: c,
		account: l,
		summary: u,
		summaryShort: er(n, h, u),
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
		state: qn(h),
		stateKey: h,
		taskId: Zn(e.task_id || e.owned_task_id || a.task_id || o.task_id),
		runId: Zn(e.owned_run_id || e.run_id || a.run_id || o.run_id),
		blockerTaskId: Zn(e.blocker_task_id)
	};
}
function er(e, t, n) {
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
	let r = qn(t);
	return [...r].length <= 10 && r !== "—" ? r : "结果见详情";
}
// src/features/bulk/BulkReceiptRecovery.vue?vue&type=script&setup=true&lang.ts
var tr = {
	key: 0,
	class: "bulk-notice bulk-recovery",
	"data-bulk-recovery": ""
}, nr = { role: "status" }, rr = ["value", "disabled"], ir = ["value"], ar = ["disabled"], or = { key: 1 }, sr = /*#__PURE__*/ F(/* @__PURE__ */ t({
	__name: "BulkReceiptRecovery",
	props: {
		pending: {},
		disabled: { type: Boolean },
		recovering: { type: Boolean }
	},
	emits: ["recover"],
	setup(e, { emit: t }) {
		let n = e, i = t, a = I(""), o = D(() => n.pending?.find((e) => e.storageKey === a.value) ?? n.pending?.[0]), c = D(() => {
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
				return `固定名单 · ${Mn(Z(t.operation).key)} · ${e}`;
			}
			let i = e.match(/^\/batches\/(\d+)\/(control|rounds)$/);
			if (!i) return e;
			let a = n.round_id ?? Z(t.scope).round_id, o = [`批次 #${i[1]}`, a && `轮次 #${a}`];
			if (i[2] === "control") return [...o, l[String(t.action)] || t.action].filter(Boolean).join(" · ");
			let s = Array.isArray(r.target_ids) ? u(r.target_ids) : "", c = Array.isArray(r.states) ? r.states.map(qn).join("、") : "", d = Array.isArray(r.reason_codes) ? r.reason_codes.join("、") : "";
			return [
				...o,
				"重跑",
				s,
				c,
				d
			].filter(Boolean).join(" · ");
		}
		return (t, n) => e.pending === null || e.pending.length ? (r(), L("div", tr, [
			S("span", nr, O(e.pending === null ? "暂时无法读取待找回的请求。" : `有 ${e.pending.length} 个请求未收到回执，草稿已保留。`), 1),
			e.pending && e.pending.length > 1 ? (r(), L("select", {
				key: 0,
				"aria-label": "待找回的请求",
				value: o.value?.storageKey,
				disabled: e.disabled,
				onChange: n[0] ||= (e) => a.value = e.target.value
			}, [(r(!0), L(g, null, s(e.pending, (e, t) => (r(), L("option", {
				key: e.storageKey,
				value: e.storageKey
			}, O(t + 1) + ". " + O(d(e)), 9, ir))), 128))], 40, rr)) : p("", !0),
			S("button", {
				type: "button",
				class: "jobs-tb-btn",
				disabled: e.disabled,
				onClick: n[1] ||= (e) => i("recover", o.value)
			}, O(e.recovering ? "正在找回…" : "找回原请求"), 9, ar),
			e.pending && e.pending.length > 1 && c.value.length > 3 ? (r(), L("details", or, [S("summary", null, "查看所选请求的完整名单（" + O(c.value.length) + " 个）", 1), S("p", null, O(c.value.map((e) => `#${e}`).join("、")), 1)])) : p("", !0)
		])) : p("", !0);
	}
}), [["__scopeId", "data-v-dbf3d4c9"]]), cr = {
	key: 0,
	class: "bulk-empty",
	role: "status"
}, lr = ["aria-busy"], ur = { class: "bulk-create-main" }, dr = { class: "bulk-card bulk-create-card" }, fr = { class: "bulk-step-head" }, pr = {
	class: "bulk-operation-grid",
	role: "radiogroup",
	"aria-label": "批量操作"
}, mr = ["title"], hr = [
	"value",
	"checked",
	"disabled",
	"onChange"
], gr = {
	viewBox: "0 0 24 24",
	fill: "none",
	stroke: "currentColor",
	"stroke-width": "1.6",
	"stroke-linecap": "round",
	"stroke-linejoin": "round",
	"aria-hidden": "true"
}, _r = ["d"], vr = { class: "bulk-card bulk-create-card" }, yr = {
	key: 0,
	class: "bulk-error bulk-operation-warning",
	"data-bulk-operation-warning": ""
}, br = { class: "bulk-batch-fields" }, xr = { class: "bulk-field bulk-name-field" }, Sr = [
	"value",
	"disabled",
	"aria-invalid",
	"aria-describedby"
], Cr = { class: "bulk-field" }, wr = [
	"max",
	"value",
	"disabled",
	"aria-invalid",
	"aria-describedby"
], Tr = {
	class: "bulk-card bulk-create-card",
	"data-bulk-account-scope": ""
}, Er = { class: "bulk-step-head" }, Dr = ["disabled"], Or = {
	key: 0,
	class: "bulk-source-banner"
}, kr = ["disabled"], Ar = { "data-bulk-filters": "" }, jr = { class: "bulk-query-top" }, Mr = { class: "bulk-field bulk-query-search" }, Nr = ["value", "disabled"], Pr = ["open"], Fr = { class: "bulk-filter-popover-panel" }, Ir = { class: "bulk-filter-popover-heading" }, Lr = { class: "bulk-field" }, Rr = ["value", "disabled"], zr = { class: "bulk-field" }, Br = ["value", "disabled"], Vr = ["open"], Hr = { class: "bulk-filter-popover-panel" }, Ur = { class: "bulk-filter-popover-heading" }, Wr = { class: "bulk-field" }, Gr = ["value", "disabled"], Kr = { class: "bulk-field" }, qr = ["value", "disabled"], Jr = {
	class: "bulk-column-filters",
	"aria-label": "账号列筛选"
}, Yr = ["data-filter-field", "open"], Xr = ["onClick"], Zr = {
	key: 0,
	"data-filter-count": ""
}, Qr = { class: "bulk-filter-popover-panel" }, $r = { class: "bulk-filter-popover-heading" }, ei = ["aria-label"], ti = {
	key: 0,
	class: "bulk-field"
}, ni = [
	"data-query-filter",
	"value",
	"disabled",
	"onInput"
], ri = {
	key: 1,
	class: "bulk-filter-options"
}, ii = {
	key: 0,
	class: "bulk-filter-group-title"
}, ai = [
	"data-query-filter",
	"value",
	"checked",
	"disabled",
	"onChange"
], oi = { key: 0 }, si = {
	key: 0,
	class: "bulk-muted"
}, ci = {
	class: "bulk-query-chips",
	"data-query-chips": "",
	"aria-label": "已选账号条件"
}, li = [
	"data-clear-query",
	"aria-label",
	"disabled",
	"onClick"
], ui = {
	key: 0,
	class: "bulk-filter-empty"
}, di = { class: "bulk-card bulk-create-side" }, fi = { class: "bulk-side-sticky" }, pi = { class: "bulk-side-heading" }, mi = { "data-bulk-create-summary": "" }, hi = {
	class: "bulk-side-big",
	"data-bulk-side-count": "",
	role: "status",
	"aria-live": "polite",
	"aria-atomic": "true"
}, gi = {
	class: "bulk-side-hint",
	"data-bulk-create-hint": ""
}, _i = { class: "bulk-side-meta" }, vi = { "data-bulk-side-operation": "" }, yi = { "data-bulk-side-scope": "" }, bi = { "data-bulk-side-concurrency": "" }, xi = {
	key: 0,
	class: "bulk-side-warning",
	"data-bulk-side-warning": ""
}, Si = {
	key: 1,
	id: "bulkCreateError",
	class: "bulk-error",
	"data-bulk-action-error": "",
	role: "alert"
}, Ci = { class: "bulk-side-actions" }, wi = ["disabled"], Ti = ["disabled"], Ei = /*#__PURE__*/ F(/* @__PURE__ */ t({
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
		let i = t, l = kn(i.deps), { draft: u, loading: f, creating: m, recovering: v, error: y, errorField: b, existingBatchId: x, operations: C, operation: ee, concurrencyMax: w, pendingReceipts: k, count: A, scopeLabel: j, summary: M, hint: N, availabilityWarning: F, chips: z, needsRefresh: B } = l, V = I(), H = I(""), U = D(() => m.value || v.value), re = l.accountFilters.filter((e) => !["email", "date"].includes(e.key)), W = {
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
			let r = new Set(te(u.value.query, e));
			n ? r.add(t) : r.delete(t), l.setQueryField(e, [...r]);
		}
		function ae(e) {
			let t = (e?.target)?.closest("details");
			H.value = "", (t?.querySelector("summary"))?.focus();
		}
		function q(e, t) {
			if (U.value) return;
			if (H.value === e) {
				H.value = "";
				return;
			}
			let n = t.currentTarget, r = n.nextElementSibling, i = n.getBoundingClientRect().left, a = Math.min(250, window.innerWidth - 48), o = Math.max(10, document.querySelector("main")?.getBoundingClientRect().left ?? 0), s = Math.max(o, Math.min(i, document.documentElement.clientWidth - a - 10));
			r.style.setProperty("--bulk-filter-offset", `${s - i}px`), H.value = e;
		}
		function oe(e) {
			let t = e.target.closest("details");
			t && !t.contains(e.relatedTarget) && (H.value = "");
		}
		return a(() => i.seed, (e) => {
			e && l.applySeed(e);
		}, { immediate: !0 }), a(() => i.visible, (e) => {
			l.setVisible(e), e || (H.value = "");
		}, { immediate: !0 }), a(b, async (t) => {
			t && (await e(), Array.from(V.value?.querySelectorAll("[name],[data-query],[data-query-filter]") || []).find((e) => (e.name || e.dataset.query || e.dataset.queryFilter) === t)?.focus({ preventScroll: !0 }));
		}), c(() => {
			i.visible && l.initialize();
		}), n({
			refresh: l.refresh,
			recover: l.recover,
			restoreSelectionRequest: l.restoreSelectionRequest,
			setVisible: l.setVisible,
			needsRefresh: B
		}), (e, n) => E(f) && !E(C).length ? (r(), L("div", cr, "正在读取操作和筛选配置…")) : (r(), L("form", {
			key: 1,
			ref_key: "form",
			ref: V,
			"data-bulk-create-form": "",
			class: "bulk-create-form",
			novalidate: "",
			"aria-busy": U.value,
			onSubmit: n[17] ||= T((e) => E(l).createBatch(), ["prevent"]),
			onKeydown: n[18] ||= h((e) => ae(e), ["esc"])
		}, [S("div", ur, [
			S("section", dr, [S("div", fr, [
				n[19] ||= S("span", { class: "bulk-step-no" }, "1", -1),
				n[20] ||= S("div", null, [S("h3", null, "选择操作"), S("p", { class: "bulk-section-note" }, "本次要对账号做什么")], -1),
				S("button", {
					type: "button",
					class: "bulk-link",
					"data-bulk-action": "list",
					onClick: n[0] ||= (e) => t.deps.callbacks.navigate("list")
				}, "← 返回批次列表")
			]), S("div", pr, [(r(!0), L(g, null, s(E(C), (e) => (r(), L("label", {
				key: e.key,
				class: "bulk-operation",
				title: e.availability?.available === !1 ? e.availability.reason || "当前不可用" : ""
			}, [
				S("input", {
					type: "radio",
					name: "operation_key",
					value: e.key,
					checked: E(u).operation_key === e.key,
					disabled: U.value,
					required: "",
					onChange: (t) => E(l).setOperation(e.key)
				}, null, 40, hr),
				(r(), L("svg", gr, [S("path", { d: ie[e.key] || ie.account_completion }, null, 8, _r)])),
				S("span", null, [S("strong", null, O(e.label || e.key), 1), S("small", null, O(W[e.key] || "批量账号操作"), 1)]),
				n[21] ||= S("span", {
					class: "bulk-operation-check",
					"aria-hidden": "true"
				}, "✓", -1)
			], 8, mr))), 128))])]),
			S("section", vr, [
				n[24] ||= S("div", { class: "bulk-step-head" }, [S("span", { class: "bulk-step-no" }, "2"), S("div", null, [S("h3", null, "批次设置")])], -1),
				E(F) ? (r(), L("p", yr, O(E(F)), 1)) : p("", !0),
				S("div", br, [S("label", xr, [n[22] ||= R("批次名称", -1), S("input", {
					name: "name",
					maxlength: "120",
					value: E(u).name,
					placeholder: "留空自动命名",
					disabled: U.value,
					"aria-invalid": E(b) === "name" || void 0,
					"aria-describedby": E(b) === "name" ? "bulkCreateError" : void 0,
					onInput: n[1] ||= (e) => E(l).setDraftField("name", G(e))
				}, null, 40, Sr)]), S("label", Cr, [n[23] ||= R("本批并发上限", -1), S("input", {
					name: "max_concurrency",
					type: "number",
					min: "1",
					max: E(w),
					step: "1",
					value: E(u).max_concurrency,
					required: "",
					disabled: U.value,
					"aria-invalid": E(b) === "max_concurrency" || void 0,
					"aria-describedby": E(b) === "max_concurrency" ? "bulkCreateError" : void 0,
					onInput: n[2] ||= (e) => E(l).setDraftField("max_concurrency", G(e))
				}, null, 40, wr)])])
			]),
			S("section", Tr, [
				S("div", Er, [
					n[25] ||= S("span", { class: "bulk-step-no" }, "3", -1),
					n[26] ||= S("div", null, [S("h3", null, "账号范围"), S("p", { class: "bulk-section-note" }, "与账号列表使用同一套筛选")], -1),
					S("button", {
						type: "button",
						class: "bulk-link",
						"data-bulk-action": "clear-filters",
						disabled: U.value,
						onClick: n[3] ||= (...e) => E(l).clearFilters && E(l).clearFilters(...e)
					}, "清空条件", 8, Dr)
				]),
				E(u).source ? (r(), L("div", Or, [S("span", null, O(E(u).source.kind === "ids" ? "使用已选账号" : `沿用批次 #${E(u).source.batch_id} 的账号名单`), 1), S("button", {
					type: "button",
					class: "bulk-link",
					"data-bulk-action": "use-query",
					disabled: U.value,
					onClick: n[4] ||= (...e) => E(l).clearFilters && E(l).clearFilters(...e)
				}, "改为按条件筛选", 8, kr)])) : p("", !0),
				o(S("div", Ar, [
					S("div", jr, [
						S("label", Mr, [n[27] ||= S("span", { class: "bulk-sr-only" }, "邮箱或姓名", -1), S("input", {
							"data-query": "email",
							type: "search",
							value: E(u).query.filters.email,
							autocomplete: "off",
							placeholder: "搜索邮箱或姓名",
							disabled: U.value,
							onInput: n[5] ||= (e) => E(l).setQueryField("email", G(e))
						}, null, 40, Nr)]),
						S("details", {
							class: "bulk-filter-popover",
							"data-filter-dates": "",
							open: H.value === "date",
							onFocusout: oe
						}, [S("summary", { onClick: n[6] ||= T((e) => q("date", e), ["prevent"]) }, [...n[28] ||= [R("创建日期", -1), S("svg", {
							viewBox: "0 0 16 16",
							"aria-hidden": "true"
						}, [S("path", { d: "m4 6 4 4 4-4" })], -1)]]), S("div", Fr, [
							S("div", Ir, [n[29] ||= S("strong", null, "创建日期", -1), S("button", {
								type: "button",
								"aria-label": "关闭创建日期筛选",
								onClick: n[7] ||= (e) => ae(e)
							}, "完成")]),
							S("label", Lr, [n[30] ||= R("创建日期从", -1), S("input", {
								"data-query": "date_from",
								type: "date",
								value: E(u).query.date_from,
								disabled: U.value,
								onInput: n[8] ||= (e) => E(l).setQueryField("date_from", G(e))
							}, null, 40, Rr)]),
							S("label", zr, [n[31] ||= R("创建日期至（含当天）", -1), S("input", {
								"data-query": "date_to",
								type: "date",
								value: E(u).query.date_to,
								disabled: U.value,
								onInput: n[9] ||= (e) => E(l).setQueryField("date_to", G(e))
							}, null, 40, Br)])
						])], 40, Pr),
						S("details", {
							class: "bulk-filter-popover",
							open: H.value === "more",
							onFocusout: oe
						}, [S("summary", { onClick: n[10] ||= T((e) => q("more", e), ["prevent"]) }, [...n[32] ||= [R("更多查询", -1), S("svg", {
							viewBox: "0 0 16 16",
							"aria-hidden": "true"
						}, [S("path", { d: "m4 6 4 4 4-4" })], -1)]]), S("div", Hr, [
							S("div", Ur, [n[33] ||= S("strong", null, "更多查询", -1), S("button", {
								type: "button",
								"aria-label": "关闭更多查询筛选",
								onClick: n[11] ||= (e) => ae(e)
							}, "完成")]),
							S("label", Wr, [n[34] ||= R("高级搜索", -1), S("input", {
								"data-query": "q",
								type: "search",
								value: E(u).query.q,
								placeholder: "如：协议 jp",
								autocomplete: "off",
								disabled: U.value,
								onInput: n[12] ||= (e) => E(l).setQueryField("q", G(e))
							}, null, 40, Gr)]),
							S("label", Kr, [n[36] ||= R("归档范围", -1), S("select", {
								"data-query": "archived",
								value: E(u).query.archived,
								disabled: U.value,
								onChange: n[13] ||= (e) => E(l).setQueryField("archived", G(e))
							}, [...n[35] ||= [
								S("option", { value: "0" }, "未归档", -1),
								S("option", { value: "only" }, "仅归档", -1),
								S("option", { value: "all" }, "全部", -1)
							]], 40, qr)])
						])], 40, Vr)
					]),
					S("div", Jr, [(r(!0), L(g, null, s(E(re), (e) => (r(), L("details", {
						key: e.key,
						class: _(["bulk-filter-popover", { "has-value": e.kind === "text" ? !!E(ne)(E(u).query, e.key) : !!E(te)(E(u).query, e.key).length }]),
						"data-filter-field": e.key,
						open: H.value === e.key,
						onFocusout: oe
					}, [S("summary", { onClick: T((t) => q(e.key, t), ["prevent"]) }, [
						R(O(e.label), 1),
						e.kind === "enum" && E(te)(E(u).query, e.key).length ? (r(), L("span", Zr, O(E(te)(E(u).query, e.key).length), 1)) : p("", !0),
						n[37] ||= S("svg", {
							viewBox: "0 0 16 16",
							"aria-hidden": "true"
						}, [S("path", { d: "m4 6 4 4 4-4" })], -1)
					], 8, Xr), S("div", Qr, [S("div", $r, [S("strong", null, O(e.label), 1), S("button", {
						type: "button",
						"aria-label": `关闭${e.label}筛选`,
						onClick: n[14] ||= (e) => ae(e)
					}, "完成", 8, ei)]), e.kind === "text" ? (r(), L("label", ti, [R(O(e.label), 1), S("input", {
						"data-query-filter": e.key,
						value: E(ne)(E(u).query, e.key),
						inputmode: "numeric",
						placeholder: "输入账号 ID",
						disabled: U.value,
						onInput: (t) => E(l).setQueryField(e.key, G(t))
					}, null, 40, ni)])) : (r(), L("div", ri, [(r(!0), L(g, null, s(E(l).filterOptionGroups(e.key), (t) => (r(), L(g, { key: t.key }, [t.label ? (r(), L("p", ii, O(t.label), 1)) : p("", !0), (r(!0), L(g, null, s(t.options, (t) => (r(), L("label", { key: t.value }, [
						S("input", {
							type: "checkbox",
							"data-query-filter": e.key,
							value: t.value,
							checked: E(te)(E(u).query, e.key).includes(t.value),
							disabled: U.value,
							onChange: (n) => K(e.key, t.value, n.target.checked)
						}, null, 40, ai),
						S("span", null, O(t.label), 1),
						e.key === "promotion" && t.count !== null && t.count !== void 0 ? (r(), L("small", oi, O(t.count), 1)) : p("", !0)
					]))), 128))], 64))), 128)), E(l).filterOptions(e.key).length ? p("", !0) : (r(), L("span", si, "暂无可用选项"))]))])], 42, Yr))), 128))]),
					S("div", ci, [(r(!0), L(g, null, s(E(z), (e) => (r(), L("button", {
						key: e.key,
						type: "button",
						class: "bulk-filter-chip",
						"data-clear-query": e.key,
						"aria-label": e.removeLabel,
						disabled: U.value,
						onClick: (t) => E(l).clearFilter(e.key)
					}, [R(O(e.label), 1), n[38] ||= S("span", { "aria-hidden": "true" }, "×", -1)], 8, li))), 128)), E(z).length ? p("", !0) : (r(), L("span", ui, "全部未归档账号"))])
				], 512), [[P, !E(u).source]])
			])
		]), S("aside", di, [S("div", fi, [
			S("div", pi, [S("div", null, [n[39] ||= S("span", { class: "bulk-side-kicker" }, "执行摘要", -1), S("strong", mi, O(E(M)), 1)])]),
			S("div", hi, O(E(A) == null ? E(u).source ? "创建时确认" : "匹配中" : `${E(A)} 个`), 1),
			S("p", gi, O(E(N)), 1),
			S("dl", _i, [
				S("div", null, [n[40] ||= S("dt", null, "操作", -1), S("dd", vi, O(E(ee)?.label || E(u).operation_key), 1)]),
				S("div", null, [n[41] ||= S("dt", null, "范围", -1), S("dd", yi, O(E(j)), 1)]),
				S("div", null, [n[42] ||= S("dt", null, "本批并发", -1), S("dd", bi, O(E(u).max_concurrency), 1)])
			]),
			E(A) != null && E(A) >= 200 ? (r(), L("p", xi, "本批将处理 " + O(E(A)) + " 个账号。", 1)) : p("", !0),
			E(y) ? (r(), L("p", Si, O(E(y)), 1)) : p("", !0),
			E(x) ? (r(), L("button", {
				key: 2,
				type: "button",
				class: "bulk-link",
				onClick: n[15] ||= (e) => t.deps.callbacks.navigate("detail", { batch_id: E(x) })
			}, "查看批次 #" + O(E(x)), 1)) : p("", !0),
			d(sr, {
				pending: E(k),
				disabled: U.value,
				recovering: E(v),
				onRecover: E(l).recover
			}, null, 8, [
				"pending",
				"disabled",
				"recovering",
				"onRecover"
			]),
			S("div", Ci, [S("button", {
				type: "submit",
				class: "jobs-tb-btn jobs-tb-btn--primary",
				"data-bulk-submit": "",
				disabled: U.value || E(A) === 0 || !E(C).length
			}, O(E(m) ? "正在创建批次…" : "创建并执行"), 9, wi), S("button", {
				type: "button",
				class: "jobs-tb-btn",
				"data-bulk-action": "create-paused",
				disabled: U.value || E(A) === 0 || !E(C).length,
				onClick: n[16] ||= (e) => E(l).createBatch(!0)
			}, O(E(m) ? "正在创建批次…" : "创建并暂停"), 9, Ti)]),
			n[43] ||= S("p", { class: "bulk-side-foot" }, "提交时固定账号范围，暂停后可继续原批次", -1)
		])])], 40, lr));
	}
}), [["__scopeId", "data-v-0233587d"]]);
// src/api/bulkDetail.ts
function Di(e) {
	return `/batches/${X(e)}`;
}
function Oi(e) {
	let t = new URLSearchParams({ view: e ? "round" : "current" });
	return e && t.set("round_id", X(e)), t;
}
function ki(e, t, n) {
	return e.request(`${Di(t.batchId)}?${Oi(t.roundId)}`, { signal: n });
}
function Ai(e, t, n) {
	let r = Oi(t.roundId);
	return r.set("page_size", "50"), t.cursor && r.set("cursor", t.cursor), t.resultState && r.set("state[]", t.resultState), e.request(`${Di(t.batchId)}/targets?${r}`, { signal: n });
}
function ji(e, t, n) {
	return e.request(`${Di(t.batchId)}/report?${Oi(t.roundId)}`, { signal: n });
}
function Mi(e, t, n, r) {
	let i = new URLSearchParams({
		page_size: "20",
		cursor: n
	});
	return e.request(`${Di(t)}/rounds?${i}`, { signal: r });
}
// src/features/bulk/useBulkDetail.ts
var Ni = [
	"failed",
	"partial_success",
	"not_executed",
	"cancelled"
];
function Pi(e, t, n = e().view === "detail") {
	let r = I({ ...e() }), i = I(n), o = C(null), s = C(null), c = C(null), u = C([]), d = I(null), f = I(/* @__PURE__ */ new Set()), p = I([]), m = I(null), h = I(!1), g = I(!1), _ = I(!1), v = I(!1), y = I(!1), b = I(!1), x = I(""), S = I(""), ee = I(""), w = C(null), T = !1, E = 0, O = !1, k, A = null, j = "", M = null, N = "", P = null, F = "", L = /* @__PURE__ */ new Map(), R = () => `${r.value.batch_id || ""}:${r.value.round_id || ""}`, z = () => `${R()}:${r.value.result_state || ""}`, B = () => `${z()}:${r.value.cursor || ""}`;
	function V(e) {
		let t = L.get(e);
		t?.controller.abort();
		let n = {
			generation: (t?.generation || 0) + 1,
			controller: new AbortController()
		};
		return L.set(e, n), n;
	}
	function H(e, t) {
		return !T && L.get(e) === t && !t.controller.signal.aborted;
	}
	function te(...e) {
		for (let t of e) L.get(t)?.controller.abort(), L.delete(t);
		e.includes("detail") && (A = null, j = ""), e.includes("targets") && (M = null, N = ""), e.includes("report") && (P = null, F = "");
	}
	function U(e) {
		return e instanceof Error ? e.message : String(e);
	}
	function ne(e) {
		let t = new Map(u.value.map((e) => [X(e.id), e]));
		if (Array.isArray(e)) for (let n of e) {
			let e = Z(n);
			t.set(X(e.id), e);
		}
		u.value = [...t.values()].sort((e, t) => Number(t.round_no) - Number(e.round_no));
	}
	let re = D(() => Yn(o.value?.summary || o.value?.counts)), W = D(() => Z(o.value?.control)), ie = D(() => W.value.revision ?? o.value?.control_revision), G = D(() => ["ended", "completed"].includes(String(W.value.state || o.value?.control_state))), K = D(() => !!(W.value.paused || o.value?.is_paused)), ae = D(() => p.value.length > 0), q = D(() => s.value?.page?.has_more && s.value.page.next_cursor || null), oe = D(() => i.value && r.value.view === "detail" && (!G.value || !!m.value || !!W.value.pending)), se = D(() => Object.hasOwn(An, Jn(o.value)));
	function ce(e) {
		return !o.value || b.value || w.value || G.value || W.value.pending ? !0 : e === "pause" ? K.value : e === "resume" ? !K.value : Z(o.value.capabilities || Z(o.value.operation).capabilities)[e] === !1;
	}
	function J(e = !1) {
		if (!i.value || r.value.view !== "detail") return Promise.resolve();
		let n = B();
		if (M && N === n) return e || (_.value = !0), M;
		let a = V("targets");
		_.value = !e || !s.value, e || (S.value = "");
		let o = (async () => {
			try {
				let { batch_id: e, round_id: n, cursor: i, result_state: o } = r.value, c = await Ai(t.api, {
					batchId: e,
					roundId: n,
					cursor: i,
					resultState: o
				}, a.controller.signal);
				if (H("targets", a)) {
					S.value = "";
					for (let e of c.items) Xn(e);
					s.value = c;
				}
			} catch (e) {
				H("targets", a) && (S.value = U(e));
			} finally {
				H("targets", a) && (_.value = !1);
			}
		})();
		return M = o, N = n, o.finally(() => {
			M === o && (M = null, N = "");
		});
	}
	function le(e = !1, n = !e && !!c.value) {
		if (!i.value || r.value.view !== "detail" || !h.value || !se.value) return Promise.resolve();
		let a = R();
		if (P && F === a) return n || (v.value = !0), P;
		let s = G.value || Z(o.value?.selected_round).state === "completed", l = s && c.value?.phase === "completed" && c.value.summary_revision === o.value?.summary_revision && k === ie.value;
		if (!e && (l || !s && (c.value || ee.value) && t.now() - E < 1e4)) return Promise.resolve();
		let u = V("report"), d = ie.value, f = o.value?.summary_revision;
		v.value = !n || !c.value;
		let p = !1, m, g;
		return m = (async () => {
			try {
				let { batch_id: e, round_id: n } = r.value, i = await ji(t.api, {
					batchId: e,
					roundId: n
				}, u.controller.signal);
				if (!H("report", u)) return;
				c.value = i, ee.value = "", k = d, p = (G.value || Z(o.value?.selected_round).state === "completed") && (f !== o.value?.summary_revision || d !== ie.value);
			} catch (e) {
				H("report", u) && (ee.value = U(e));
			} finally {
				H("report", u) && (v.value = !1, E = t.now());
			}
			p && (P === g && (P = null, F = ""), le(!1, !0));
		})(), g = m.finally(() => {
			P === g && (P = null, F = "");
		}), P = g, F = a, g;
	}
	function ue() {
		return !i.value || r.value.view !== "detail" || !se.value ? Promise.resolve() : (h.value = !0, le(!!ee.value));
	}
	function de() {
		h.value = !1, te("report"), v.value = !1;
	}
	function fe(e = !1) {
		if (T || !i.value || r.value.view !== "detail" || !r.value.batch_id) return Promise.resolve();
		let t = e || !o.value;
		if (A && j === R()) return t && (g.value = !0), A;
		j = R();
		let n = pe(e).finally(() => {
			A === n && (A = null, j = "");
		});
		return A = n, n;
	}
	async function pe(e = !1) {
		if (T || !i.value || r.value.view !== "detail" || !r.value.batch_id) return;
		let n = e || !o.value, a = V("detail");
		g.value = n, e && (x.value = "");
		try {
			let { batch_id: n, round_id: i } = r.value, l = await ki(t.api, {
				batchId: n,
				roundId: i
			}, a.controller.signal);
			if (!H("detail", a)) return;
			x.value = "";
			let f = o.value?.summary_revision;
			if (o.value = l, ne(l.rounds_head), l.selected_round && ne([l.selected_round]), O || (d.value = typeof l.rounds_next_cursor == "string" ? l.rounds_next_cursor : null), m.value) {
				let e = u.value.find((e) => e.id === m.value);
				if (e && e.state !== "preparing") {
					if (m.value = null, e.state === "failed") {
						let n = e.preparation_error_code;
						t.callbacks.notify(`重跑名单准备失败${n ? `（${n}）` : ""}。`);
					} else e.completion_reason === "cancelled_before_freeze" ? t.callbacks.notify("重跑准备已取消，当前结果归属不变。") : t.callbacks.notify("重跑名单已固定，可以切换查看新轮次。");
				}
			}
			le(e, !e && !!c.value), (e || !s.value || f !== l.summary_revision) && await J(!e);
		} catch (e) {
			H("detail", a) && (x.value = U(e));
		} finally {
			H("detail", a) && (g.value = !1);
		}
	}
	async function me() {
		if (!i.value || r.value.view !== "detail" || !d.value || y.value) return;
		let e = V("rounds");
		y.value = !0;
		try {
			let n = await Mi(t.api, r.value.batch_id, d.value, e.controller.signal);
			H("rounds", e) && (ne(n.items), d.value = n.page.has_more && n.page.next_cursor || null, O = !0);
		} catch (n) {
			if (H("rounds", e)) {
				let e = U(n);
				t.callbacks.notify(/失败|错误/.test(e) ? e : `加载更多轮次失败：${e}`);
			}
		} finally {
			H("rounds", e) && (y.value = !1);
		}
	}
	function Y(e, n = !1) {
		n || (p.value = []), r.value = {
			...r.value,
			...e
		}, t.callbacks.updateNavigation(e);
	}
	async function he() {
		q.value && !_.value && (p.value.push(r.value.cursor || ""), Y({ cursor: q.value }, !0));
	}
	async function ge() {
		ae.value && !_.value && Y({ cursor: p.value.pop() || "" }, !0);
	}
	async function _e() {
		Y({ cursor: "" });
	}
	async function ve(e) {
		Y({
			result_state: e,
			cursor: ""
		});
	}
	async function ye(e) {
		Y({
			round_id: e === "current" ? "" : X(e),
			cursor: ""
		});
	}
	function be(e, t) {
		let n = new Set(f.value);
		t ? n.add(X(e)) : n.delete(e), f.value = n;
	}
	function xe(e) {
		for (let t of s.value?.items || []) be(Xn(t), e);
	}
	function Se() {
		f.value = /* @__PURE__ */ new Set();
	}
	function Ce(e) {
		return (e === "unsuccessful" ? Ni : [e]).reduce((e, t) => e + (re.value[t] || 0), 0);
	}
	function we() {
		w.value = null;
	}
	async function Te(e) {
		if (!(b.value || T || !i.value || r.value.view !== "detail" || e.navigationKey !== B())) {
			b.value = !0, w.value = null;
			try {
				let n = await t.intents.submit(e.intentScope, e.path, e.body);
				if (t.callbacks.notify(e.kind === "retry" ? "重跑已受理，正在按固定时点的结果准备新轮次。" : "控制请求已受理，正在读取批次最新状态。"), T || e.navigationKey !== B()) return;
				e.kind === "retry" && (m.value = X(n.round_id || n.id), Se()), await fe(!0);
			} catch (n) {
				if (!T && e.navigationKey === B()) {
					let r = U(n);
					t.callbacks.notify(/失败|错误/.test(r) ? r : `${e.kind === "retry" ? "重跑失败" : "操作失败"}：${r}`);
					let i = Z(n).code;
					["control_revision_conflict", "control_revision_changed"].includes(String(i)) && await fe(!0);
				}
			} finally {
				b.value = !1;
			}
		}
	}
	async function Ee() {
		let e = w.value;
		e && await Te(e);
	}
	async function De(e) {
		if (!o.value || b.value || w.value) return;
		let t = e === "selected";
		if (!t && e !== "unsuccessful" && !Ni.includes(e)) return;
		let n = t ? [...f.value] : [], i = t ? n.length : Ce(e);
		if (!i) return;
		let a = X(r.value.batch_id), s = r.value.round_id ? X(r.value.round_id) : null, c = {
			title: "确认重跑",
			description: `将在当前批次下新建一轮，重跑 ${i} 个账号；不会覆盖历史轮次。`,
			label: `重跑 ${i} 个`,
			count: i,
			scopeLabel: s ? "当前轮" : "当前结果",
			path: `/batches/${a}/rounds`,
			intentScope: `retry:${a}`,
			navigationKey: B(),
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
					states: e === "unsuccessful" ? [...Ni] : [e]
				},
				retry_mode: "automatic"
			}
		};
		i >= 10 || e === "unsuccessful" ? w.value = c : await Te(c);
	}
	async function Oe(e) {
		if (![
			"pause",
			"resume",
			"cancel_not_started",
			"request_stop"
		].includes(e) || ce(e)) return;
		let t = ["pause", "resume"].includes(e), n = e === "request_stop", i = X(r.value.batch_id), a = r.value.round_id ? X(r.value.round_id) : null, s = (n ? ["running", "waiting"] : [
			"pending_submit",
			"waiting_account",
			"queued",
			"waiting"
		]).reduce((e, t) => e + (re.value[t] || 0), 0), c = {
			title: n ? "停止正在执行" : "取消排队账号",
			description: n ? "已开始执行的账号会收到协作停止请求，正在收尾的步骤会完成，不会立即强制中断。" : "尚未开始的目标会取消；已开始账号链的必要步骤会继续收尾。",
			label: n ? "停止执行" : "取消排队",
			count: s,
			scopeLabel: !t && a ? "当前轮" : "整个批次",
			path: `/batches/${i}/control`,
			intentScope: `control:${i}:${e}`,
			navigationKey: B(),
			kind: "control",
			body: {
				action: e,
				expected_control_revision: W.value.revision ?? o.value?.control_revision,
				scope: !t && a ? {
					kind: "round",
					round_id: a
				} : { kind: "batch" }
			}
		};
		t ? await Te(c) : w.value = c;
	}
	function ke(e) {
		if (!o.value) return;
		let n = Z(o.value.selection_summary).query || o.value.query_spec || Z(o.value.selection).query_spec;
		(e || n) && t.callbacks.copyBatch?.(n || {}, e ? {
			kind: "batch_targets",
			batch_id: X(r.value.batch_id),
			selection: { kind: "all" }
		} : null, Jn(o.value));
	}
	function Ae(e) {
		i.value = e, e || (te("detail", "targets", "report", "rounds"), g.value = !1, _.value = !1, v.value = !1, y.value = !1, w.value = null);
	}
	return a(e, (e) => {
		JSON.stringify(e) !== JSON.stringify(r.value) && (p.value = [], r.value = { ...e });
	}, {
		deep: !0,
		flush: "sync"
	}), a(() => r.value.view, (e) => {
		e !== "detail" && (de(), Ae(!1));
	}, { flush: "sync" }), a(() => [
		R(),
		z(),
		r.value.cursor || "",
		r.value.batch_id
	], (e, t) => {
		w.value = null, !t || e[0] !== t[0] ? (e[3] !== t?.[3] && (h.value = !1), te("detail", "targets", "report", "rounds"), o.value = null, s.value = null, c.value = null, u.value = [], d.value = null, O = !1, E = 0, k = void 0, x.value = "", ee.value = "", S.value = "", g.value = !1, _.value = !1, v.value = !1, y.value = !1, Se(), p.value = [], m.value = null, fe()) : (e[1] !== t[1] && (Se(), p.value = []), s.value = null, J());
	}, {
		immediate: !0,
		flush: "sync"
	}), l(() => {
		T = !0, te("detail", "targets", "report", "rounds"), w.value = null;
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
		reportError: ee,
		confirmation: w,
		counts: re,
		ended: G,
		paused: K,
		needsPolling: oe,
		hasReport: se,
		hasPrevious: ae,
		nextCursor: q,
		controlDisabled: ce,
		refresh: fe,
		loadTargets: J,
		openReport: ue,
		closeReport: de,
		refreshReport: le,
		moreRounds: me,
		next: he,
		previous: ge,
		first: _e,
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
var Fi = {
	key: 0,
	class: "bulk-business-groups"
}, Ii = { class: "bulk-business-heading" }, Li = { class: "bulk-business-metrics" }, Ri = {
	key: 1,
	class: "bulk-report-empty"
}, zi = /* @__PURE__ */ t({
	__name: "BulkBusinessStats",
	props: {
		metrics: {},
		groups: {}
	},
	setup(e) {
		let t = e, n = D(() => t.groups ?? Hn(t.metrics));
		return (e, t) => n.value.length ? (r(), L("div", Fi, [(r(!0), L(g, null, s(n.value, (e) => (r(), L("section", {
			key: e.title,
			class: "bulk-business-group"
		}, [S("header", Ii, [S("h4", null, O(e.title), 1), S("span", null, O(e.title === "国家查询项" ? "项" : "账号数"), 1)]), S("dl", Li, [(r(!0), L(g, null, s(e.items, (e) => (r(), L("div", { key: e.title }, [S("dt", null, O(e.title), 1), S("dd", null, O(E($)(e.value)), 1)]))), 128))])]))), 128))])) : (r(), L("p", Ri, "暂无已确认的功能统计。"));
	}
}), Bi = ["aria-label"], Vi = { role: "status" }, Hi = {
	key: 1,
	class: "bulk-plan-report",
	"aria-labelledby": "bulkPlanReportTitle"
}, Ui = { class: "bulk-report-header" }, Wi = { class: "bulk-report-heading-line" }, Gi = { id: "bulkPlanReportTitle" }, Ki = { class: "bulk-report-updated" }, qi = {
	key: 0,
	class: "bulk-report-sync",
	role: "status"
}, Ji = { class: "bulk-report-outcomes" }, Yi = { class: "bulk-report-outcome-note" }, Xi = { class: "bulk-report-execution" }, Zi = { "aria-label": "账号执行耗时" }, Qi = { class: "bulk-report-section-head" }, $i = { class: "bulk-report-durations" }, ea = { class: "is-average" }, ta = { class: "bulk-report-note" }, na = {
	key: 0,
	"aria-label": "AT 检查与自动刷新"
}, ra = { class: "bulk-report-at-causes" }, ia = { class: "bulk-report-at-results" }, aa = { class: "bulk-report-note" }, oa = {
	key: 1,
	"aria-label": "功能统计"
}, sa = {
	key: 1,
	class: "bulk-report-distributions"
}, ca = {
	class: "bulk-report-offers",
	"aria-label": "优惠结果"
}, la = { class: "bulk-report-offer-totals" }, ua = { class: "bulk-report-offer-list" }, da = { class: "bulk-report-offer-line" }, fa = {
	class: "bulk-report-rail",
	"aria-hidden": "true"
}, pa = { class: "bulk-report-kind-list" }, ma = {
	key: 0,
	class: "bulk-report-empty"
}, ha = {
	class: "bulk-report-plans",
	"aria-label": "当前订阅套餐"
}, ga = { class: "bulk-report-plan-list" }, _a = {
	key: 0,
	class: "bulk-report-empty"
}, va = {
	key: 2,
	class: "bulk-business-details"
}, ya = /* @__PURE__ */ t({
	__name: "BulkReport",
	props: {
		report: {},
		formatDateTime: { type: Function }
	},
	setup(e) {
		let t = e, n = D(() => Object.hasOwn(An, String(t.report.operation_key))), i = D(() => Z(t.report.totals)), a = D(() => Z(t.report.duration)), o = D(() => Z(t.report.at_refresh)), c = D(() => Z(t.report.offers)), l = D(() => t.report.phase === "completed"), u = D(() => t.report.operation_key === "plan_check"), f = D(() => jn(t.report.plans).sort((e, t) => e.plan === "unknown" ? 1 : t.plan === "unknown" ? -1 : (Q(t.accounts) || 0) - (Q(e.accounts) || 0))), m = D(() => jn(c.value.by_plan).sort((e, t) => (Q(t.accounts) || 0) - (Q(e.accounts) || 0) || Rn(e.plan).localeCompare(Rn(t.plan)))), h = D(() => Math.max(0, ...f.value.map((e) => Q(e.accounts) || 0))), v = D(() => Math.max(0, ...m.value.map((e) => Q(e.accounts) || 0))), y = D(() => Hn(t.report.business_summary)), b = [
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
		], ee = [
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
		return (t, w) => n.value && e.report.population_ready === !1 ? (r(), L("section", {
			key: 0,
			class: "bulk-plan-report bulk-report-placeholder",
			"aria-label": E(Mn)(e.report.operation_key) + "报告"
		}, [S("h3", null, O(E(Mn)(e.report.operation_key)) + "报告", 1), S("p", Vi, O(E(Pn)(e.report)) + " · " + O(e.report.phase === "preparing" ? "账号名单准备中，固定后生成报告。" : "该轮名单未固定，无法生成账号统计。"), 1)], 8, Bi)) : n.value ? (r(), L("section", Hi, [
			S("header", Ui, [S("div", null, [S("div", Wi, [S("h3", Gi, O(E(Mn)(e.report.operation_key)) + O(l.value ? "完成报告" : "实时报告"), 1), S("span", { class: _(["bulk-report-phase", { "is-completed": l.value }]) }, O(l.value ? "已完成" : e.report.phase === "preparing" ? "名单准备中" : "统计更新中"), 3)]), S("p", null, O(E(Pn)(e.report)) + " · " + O(E($)(i.value.accounts)) + " 个账号", 1)]), S("span", Ki, "更新于 " + O(e.formatDateTime(e.report.generated_at)), 1)]),
			E(Z)(e.report.projection).state && E(Z)(e.report.projection).state !== "current" ? (r(), L("p", qi, O(E(Z)(e.report.projection).state === "failed" ? "结果汇总暂时失败，以下统计尚未收齐，请稍后刷新。" : "执行结果正在汇总，以下统计尚未收齐。"), 1)) : p("", !0),
			S("dl", Ji, [(r(), L(g, null, s(b, ([e, t, n]) => S("div", {
				key: t,
				class: _(["bulk-report-metric", n])
			}, [S("dt", null, O(e), 1), S("dd", null, [R(O(E($)(i.value[t])), 1), w[0] ||= S("span", null, "个", -1)])], 2)), 64))]),
			S("div", Yi, [
				S("span", null, "已结束 " + O(E($)(i.value.completed)) + " / " + O(E($)(i.value.accounts)) + " 个", 1),
				S("span", null, "未执行 " + O(E($)(i.value.not_executed)) + " 个", 1),
				S("span", null, "已取消 " + O(E($)(i.value.cancelled)) + " 个", 1)
			]),
			S("div", Xi, [S("section", Zi, [
				S("div", Qi, [w[1] ||= S("h4", null, "账号执行耗时", -1), S("span", null, "已结束样本 " + O(E($)(a.value.sample_count)) + " 个", 1)]),
				S("dl", $i, [
					S("div", ea, [w[2] ||= S("dt", null, "平均耗时", -1), S("dd", null, O(E(Nn)(a.value.avg_seconds)), 1)]),
					S("div", null, [w[3] ||= S("dt", null, "最快", -1), S("dd", null, O(E(Nn)(a.value.min_seconds)), 1)]),
					S("div", null, [w[4] ||= S("dt", null, "最慢", -1), S("dd", null, O(E(Nn)(a.value.max_seconds)), 1)])
				]),
				S("p", ta, [R(" 从账号开始执行到结束，" + O(u.value ? "含自动刷新及链内等待" : "含链内等待") + "，不含开始前排队。", 1), (E(Q)(a.value.missing_count) || 0) > 0 ? (r(), L(g, { key: 0 }, [R(O(E($)(a.value.missing_count)) + " 个已结束账号缺少有效耗时，未计入均值。", 1)], 64)) : E(Q)(a.value.sample_count) === 0 ? (r(), L(g, { key: 1 }, [R(" 暂无有效耗时样本。")], 64)) : p("", !0)])
			]), u.value ? (r(), L("section", na, [
				w[8] ||= S("div", { class: "bulk-report-section-head" }, [S("h4", null, "AT 检查与自动刷新"), S("span", null, "按账号去重")], -1),
				S("dl", ra, [(r(), L(g, null, s(x, ([e, t]) => S("div", {
					key: t,
					class: "bulk-report-minor"
				}, [S("dt", null, O(e), 1), S("dd", null, [R(O(E($)(o.value[t])), 1), w[5] ||= S("span", null, "个", -1)])])), 64))]),
				S("dl", ia, [(r(), L(g, null, s(C, ([e, t, n]) => S("div", {
					key: t,
					class: _(["bulk-report-minor", n])
				}, [S("dt", null, O(e), 1), S("dd", null, [R(O(E($)(o.value[t])), 1), w[6] ||= S("span", null, "个", -1)])], 2)), 64))]),
				S("p", aa, [
					E(Q)(o.value.not_needed_accounts) === null ? p("", !0) : (r(), L(g, { key: 0 }, [R("未触发刷新 " + O(E($)(o.value.not_needed_accounts)) + " 个 · ", 1)], 64)),
					R("刷新状态待确认 " + O(E($)(o.value.unknown_accounts)) + " 个", 1),
					E(Q)(o.value.not_executed_accounts) === null ? p("", !0) : (r(), L(g, { key: 1 }, [R(" · 未开始执行 " + O(E($)(o.value.not_executed_accounts)) + " 个", 1)], 64)),
					w[7] ||= R("。待确认含执行中尚无结果及历史证据缺失；触发原因可能重叠，远端拒绝不等于本地过期。 ", -1)
				])
			])) : (r(), L("section", oa, [w[9] ||= S("div", { class: "bulk-report-section-head" }, [S("h4", null, "功能统计"), S("span", null, "当前查看范围")], -1), d(zi, { groups: y.value }, null, 8, ["groups"])]))]),
			u.value ? (r(), L("div", sa, [S("section", ca, [
				w[13] ||= S("div", { class: "bulk-report-section-head" }, [S("div", null, [S("h4", null, "优惠结果"), S("p", null, "统计本次查到的可用优惠，按账号去重")])], -1),
				S("dl", la, [(r(), L(g, null, s(ee, ([e, t, n]) => S("div", {
					key: t,
					class: _(["bulk-report-metric", { "is-accent": t === "with_offer_accounts" }])
				}, [
					S("dt", null, O(e), 1),
					S("dd", null, [R(O(E($)(c.value[t])), 1), w[10] ||= S("span", null, "个", -1)]),
					S("small", null, O(n), 1)
				], 2)), 64))]),
				S("div", ua, [(r(!0), L(g, null, s(m.value, (e) => (r(), L("div", {
					key: String(e.plan),
					class: "bulk-report-offer-row"
				}, [
					S("div", da, [S("strong", null, O(E(Rn)(e.plan)), 1), S("span", null, [S("b", null, O(E($)(e.accounts)), 1), w[11] ||= R(" 个账号", -1)])]),
					S("span", fa, [S("span", { style: M({ width: E(Bn)(e.accounts, v.value) }) }, null, 4)]),
					S("dl", pa, [(r(!0), L(g, null, s(E(jn)(e.kinds), (e) => (r(), L("div", { key: String(e.kind) }, [S("dt", null, O(E(zn)(e.kind)), 1), S("dd", null, [R(O(E($)(e.accounts)), 1), w[12] ||= S("span", null, "个", -1)])]))), 128))])
				]))), 128)), m.value.length ? p("", !0) : (r(), L("p", ma, O(E(Q)(c.value.with_offer_accounts) === 0 ? "本次尚未查到可用优惠。" : "暂无优惠套餐明细。"), 1))]),
				w[14] ||= S("p", { class: "bulk-report-note" }, "同一账号可符合多个套餐或优惠，分项数量可能重叠。", -1)
			]), S("section", ha, [
				w[16] ||= S("div", { class: "bulk-report-section-head" }, [S("div", null, [S("h4", null, "当前订阅套餐"), S("p", null, "本次查询确认的套餐状态")])], -1),
				S("dl", ga, [(r(!0), L(g, null, s(f.value, (e) => (r(), L("div", {
					key: String(e.plan),
					class: _({ "is-unknown": e.plan === "unknown" })
				}, [S("dt", null, O(E(Rn)(e.plan)), 1), S("dd", null, [S("span", null, [R(O(E($)(e.accounts)), 1), w[15] ||= S("small", null, "个", -1)]), S("span", {
					class: _(["bulk-report-rail", { "is-muted": e.plan === "unknown" }]),
					"aria-hidden": "true"
				}, [S("span", { style: M({ width: E(Bn)(e.accounts, h.value) }) }, null, 4)], 2)])], 2))), 128)), f.value.length ? p("", !0) : (r(), L("div", _a, "暂无套餐结果。"))]),
				w[17] ||= S("p", { class: "bulk-report-note" }, "“尚未确认”包含待完成、失败或缺少套餐记录的账号。", -1)
			])])) : p("", !0),
			u.value && y.value.length ? (r(), L("details", va, [w[18] ||= S("summary", null, [R("更多查询统计"), S("span", null, "展开查看")], -1), d(zi, { groups: y.value }, null, 8, ["groups"])])) : p("", !0)
		])) : p("", !0);
	}
}), ba = ["aria-label"], xa = {
	key: 0,
	role: "status"
}, Sa = {
	key: 2,
	class: "bulk-report-load-error"
}, Ca = {
	class: "bulk-error",
	role: "alert"
}, wa = ["disabled"], Ta = /* @__PURE__ */ t({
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
		let t = e, n = D(() => Object.hasOwn(An, t.operationKey)), i = D(() => `${An[t.operationKey]}报告`);
		return (t, a) => n.value ? (r(), L(g, { key: 0 }, [e.report && e.report.operation_key === e.operationKey ? (r(), x(ya, {
			key: 0,
			report: e.report,
			"format-date-time": e.formatDateTime
		}, null, 8, ["report", "format-date-time"])) : (r(), L("section", {
			key: 1,
			class: "bulk-plan-report bulk-report-placeholder",
			"aria-label": i.value
		}, [S("h3", null, O(i.value), 1), e.error ? p("", !0) : (r(), L("p", xa, "正在汇总本次执行结果…"))], 8, ba)), e.error ? (r(), L("div", Sa, [S("p", Ca, O(e.error), 1), S("button", {
			type: "button",
			class: "jobs-tb-btn",
			"data-bulk-action": "report-refresh",
			disabled: e.loading,
			onClick: a[0] ||= T((t) => e.onRetry(), ["stop"])
		}, " 重新读取报告 ", 8, wa)])) : p("", !0)], 64)) : p("", !0);
	}
}), Ea = ["aria-busy"], Da = {
	key: 0,
	class: "ui-list-feedback is-error bulk-error",
	role: "alert"
}, Oa = {
	class: "ui-table-scroll bulk-target-scroll",
	role: "region",
	"aria-label": "账号明细内容",
	tabindex: "0"
}, ka = { class: "ui-table ui-table--sticky-end bulk-table bulk-target-table" }, Aa = { class: "ui-col-check" }, ja = [
	"disabled",
	"checked",
	"indeterminate"
], Ma = { class: "list-filter-options bulk-target-filter" }, Na = { class: "list-filter-option" }, Pa = ["checked"], Fa = [
	"value",
	"checked",
	"onChange",
	"onClick"
], Ia = { class: "list-filter-actions" }, La = ["disabled"], Ra = ["data-bulk-row-target"], za = {
	class: "ui-col-check bulk-target-check",
	"data-label": "选择"
}, Ba = [
	"data-bulk-target",
	"aria-label",
	"checked",
	"onChange"
], Va = {
	class: "bulk-target-id",
	"data-label": "ID"
}, Ha = ["aria-label", "onClick"], Ua = {
	class: "bulk-target-account",
	"data-label": "账号"
}, Wa = ["title", "onClick"], Ga = {
	class: "bulk-target-state",
	"data-label": "结果 / 阶段"
}, Ka = { class: "bulk-target-status-line" }, qa = ["onClick"], Ja = {
	class: "bulk-target-summary",
	"data-label": "结果摘要"
}, Ya = [
	"title",
	"aria-label",
	"onClick"
], Xa = {
	class: "bulk-target-reason",
	"data-label": "错误分类"
}, Za = ["title", "onClick"], Qa = {
	class: "bulk-target-actions",
	"data-label": "操作"
}, $a = { class: "bulk-target-action-line" }, eo = ["onClick"], to = { key: 1 }, no = ["onClick"], ro = {
	key: 0,
	class: "bulk-vue-result-details"
}, io = /* @__PURE__ */ t({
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
		let o = e, l = n, u = I(null), f = C(o.items), m = D(() => f.value.map($n)), h = D(() => m.value.filter((e) => o.selected.has(e.id)).length), v = I(!1), y = D(() => [.../* @__PURE__ */ new Set([...o.resultStates, ...o.resultState ? [o.resultState] : []])]);
		function b(e) {
			v.value = !1, l("filter", e);
		}
		function w(e, t) {
			t.detail <= 0 || b(e);
		}
		function T() {
			let e = window.getSelection();
			return !!(e?.toString() && e.anchorNode && u.value?.contains(e.anchorNode));
		}
		function k() {
			T() || (f.value = o.items);
		}
		a(() => o.items, (e) => {
			T() && e.length || (f.value = e);
		}), a(() => o.scope, () => {
			f.value = o.items;
		}), c(() => document.addEventListener("selectionchange", k)), ee(() => document.removeEventListener("selectionchange", k));
		let A = I(!1), j = C(null), M = null;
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
			A.value = !1, v.value = !1;
		}
		function V(e) {
			return e.target.checked;
		}
		function te(e, t = null) {
			o.openTask(e, t);
		}
		return t({ close: F }), (t, n) => (r(), L(g, null, [S("div", {
			ref_key: "host",
			ref: u,
			class: "bulk-targets",
			"aria-busy": e.loading
		}, [e.error ? (r(), L("div", Da, [R(O(e.error) + " ", 1), S("button", {
			type: "button",
			class: "ui-link",
			onClick: n[0] ||= (e) => l("retry")
		}, "重试读取明细")])) : p("", !0), S("div", Oa, [S("table", ka, [S("thead", null, [S("tr", null, [
			S("th", Aa, [S("input", {
				type: "checkbox",
				"data-select-page": "",
				"aria-label": "选择当前页目标",
				disabled: !m.value.length,
				checked: m.value.length > 0 && h.value === m.value.length,
				indeterminate: h.value > 0 && h.value < m.value.length,
				onChange: n[1] ||= (e) => l("selectPage", V(e))
			}, null, 40, ja)]),
			n[11] ||= S("th", null, "ID", -1),
			n[12] ||= S("th", null, "账号", -1),
			S("th", null, [e.resultStates.length ? (r(), x(B, {
				key: 0,
				label: "结果状态",
				"trigger-label": "结果 / 阶段",
				active: !!e.resultState,
				summary: E(qn)(e.resultState),
				open: v.value,
				"onUpdate:open": n[6] ||= (e) => v.value = e
			}, {
				default: i(() => [S("fieldset", Ma, [
					n[10] ||= S("legend", { class: "ui-sr-only" }, "结果状态", -1),
					S("label", Na, [
						S("input", {
							type: "radio",
							name: "bulk-target-state",
							value: "",
							checked: !e.resultState,
							onChange: n[2] ||= (e) => b(""),
							onClick: n[3] ||= (e) => w("", e)
						}, null, 40, Pa),
						n[9] ||= S("span", null, "全部", -1),
						S("strong", null, O(E($)(e.resultTotal)), 1)
					]),
					(r(!0), L(g, null, s(y.value, (t) => (r(), L("label", {
						key: t,
						class: "list-filter-option"
					}, [
						S("input", {
							type: "radio",
							name: "bulk-target-state",
							value: t,
							checked: e.resultState === t,
							onChange: (e) => b(t),
							onClick: (e) => w(t, e)
						}, null, 40, Fa),
						S("span", null, O(E(qn)(t)), 1),
						S("strong", null, O(e.resultCounts[t] || 0), 1)
					]))), 128))
				]), S("div", Ia, [S("button", {
					type: "button",
					disabled: !e.resultState,
					onClick: n[4] ||= (e) => b("")
				}, "清除此列", 8, La), S("button", {
					type: "button",
					class: "list-filter-primary",
					onClick: n[5] ||= (e) => v.value = !1
				}, "完成")])]),
				_: 1
			}, 8, [
				"active",
				"summary",
				"open"
			])) : (r(), L(g, { key: 1 }, [R("结果 / 阶段")], 64))]),
			n[13] ||= S("th", null, "结果摘要", -1),
			n[14] ||= S("th", null, "错误分类", -1),
			n[15] ||= S("th", null, "操作", -1)
		])]), S("tbody", null, [(r(!0), L(g, null, s(m.value, (t) => (r(), L("tr", {
			key: t.id,
			"data-bulk-row-target": t.id
		}, [
			S("td", za, [S("input", {
				type: "checkbox",
				"data-bulk-target": t.id,
				"aria-label": "选择账号 " + t.account,
				checked: e.selected.has(t.id),
				onChange: (e) => l("toggle", t.id, V(e))
			}, null, 40, Ba)]),
			S("td", Va, [S("button", {
				type: "button",
				class: "bulk-cell-detail",
				"aria-label": "查看完整账号 ID：" + t.accountId,
				onClick: (e) => N(t, e)
			}, "#" + O(t.accountId), 9, Ha)]),
			S("td", Ua, [S("button", {
				type: "button",
				class: "bulk-cell-detail",
				title: t.account,
				onClick: (e) => N(t, e)
			}, O(t.account), 9, Wa)]),
			S("td", Ga, [S("div", Ka, [S("span", { class: _(["ui-badge bulk-badge", `ui-badge--${E(Kn)(t.stateKey)}`]) }, O(t.state), 3), t.stage && !["—", "-"].includes(t.stage) ? (r(), L("button", {
				key: 0,
				type: "button",
				class: "bulk-cell-detail bulk-target-stage",
				onClick: (e) => N(t, e)
			}, O(t.stage), 9, qa)) : p("", !0)])]),
			S("td", Ja, [d(z, {
				text: t.summaryShort,
				title: t.summary
			}, {
				default: i(() => [S("button", {
					type: "button",
					class: "bulk-cell-detail",
					"data-result-detail": "",
					title: t.summary,
					"aria-label": "查看完整结果摘要：" + t.summary,
					onClick: (e) => N(t, e)
				}, O(t.summaryShort), 9, Ya)]),
				_: 2
			}, 1032, ["text", "title"])]),
			S("td", Xa, [t.reason ? (r(), x(z, {
				key: 0,
				text: t.reasonShort,
				title: t.reason
			}, {
				default: i(() => [S("button", {
					type: "button",
					class: "bulk-cell-detail",
					title: t.reason,
					onClick: (e) => N(t, e)
				}, O(t.reasonShort), 9, Za)]),
				_: 2
			}, 1032, ["text", "title"])) : (r(), L(g, { key: 1 }, [R("—")], 64))]),
			S("td", Qa, [S("div", $a, [t.taskId ? (r(), L("button", {
				key: 0,
				type: "button",
				class: "ui-link",
				"data-owned-task": "",
				onClick: (e) => te(t.taskId, t.runId)
			}, "查看执行", 8, eo)) : (r(), L("span", to, "尚未创建执行")), t.blockerTaskId ? (r(), L("button", {
				key: 2,
				type: "button",
				class: "ui-link",
				"data-blocker-task": "",
				title: "查看占用任务（其他执行）",
				onClick: (e) => te(t.blockerTaskId)
			}, "查看占用", 8, no)) : p("", !0)])])
		], 8, Ra))), 128)), m.value.length ? p("", !0) : (r(), x(H, {
			key: 0,
			colspan: 7,
			loading: e.loading,
			"loading-title": "正在读取账号明细…",
			title: "当前条件下没有目标",
			text: "更改结果筛选不会改变本批固定名单。"
		}, null, 8, ["loading"]))])])])], 8, Ea), d(E(ye), {
			open: A.value,
			"onUpdate:open": n[8] ||= (e) => A.value = e
		}, {
			default: i(() => [d(E(Me), null, {
				default: i(() => [d(E(je), { class: "bulk-vue-overlay" }), d(E(Oe), {
					class: "bulk-vue-dialog",
					onEscapeKeyDown: n[7] ||= (e) => {
						e.preventDefault(), F();
					},
					onCloseAutoFocus: P
				}, {
					default: i(() => [
						d(E(Ne), null, {
							default: i(() => [...n[16] ||= [R("账号执行详情", -1)]]),
							_: 1
						}),
						d(E(ke), null, {
							default: i(() => [R(O(j.value?.account) + " · 账号 #" + O(j.value?.accountId), 1)]),
							_: 1
						}),
						j.value ? (r(), L("dl", ro, [
							n[19] ||= S("dt", null, "结果 / 阶段", -1),
							S("dd", null, O(j.value.state) + " · " + O(j.value.stage || "—"), 1),
							n[20] ||= S("dt", null, "结果摘要", -1),
							S("dd", null, O(j.value.summary), 1),
							j.value.capabilities ? (r(), L(g, { key: 0 }, [n[17] ||= S("dt", null, "能力结果", -1), S("dd", null, O(j.value.capabilities), 1)], 64)) : p("", !0),
							n[21] ||= S("dt", null, "错误分类 / 错误码", -1),
							S("dd", null, O(j.value.reasonContent || "—"), 1),
							n[22] ||= S("dt", null, "所属执行", -1),
							S("dd", null, O(j.value.taskId ? "任务 #" + j.value.taskId : "尚未创建执行") + O(j.value.runId ? " · 运行 #" + j.value.runId : ""), 1),
							j.value.blockerTaskId ? (r(), L(g, { key: 1 }, [n[18] ||= S("dt", null, "占用任务（其他执行）", -1), S("dd", null, "#" + O(j.value.blockerTaskId), 1)], 64)) : p("", !0)
						])) : p("", !0),
						d(E(be), {
							class: "jobs-tb-btn",
							"data-close-detail": ""
						}, {
							default: i(() => [...n[23] ||= [R("关闭", -1)]]),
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
}), ao = ["aria-busy"], oo = {
	key: 0,
	class: "bulk-error",
	role: "alert"
}, so = {
	key: 1,
	class: "bulk-card bulk-overview"
}, co = { class: "bulk-detail-toolbar" }, lo = { class: "bulk-detail-meta" }, uo = { class: "bulk-settings bulk-detail-settings" }, fo = {
	key: 0,
	class: "bulk-projection-note"
}, po = { class: "bulk-actions" }, mo = { class: "bulk-round-picker" }, ho = ["value"], go = ["value"], _o = ["value"], vo = ["disabled"], yo = ["disabled"], bo = { class: "bulk-control-strip" }, xo = { class: "bulk-control-copy" }, So = { class: "bulk-view-note" }, Co = { key: 0 }, wo = { key: 1 }, To = { key: 2 }, Eo = { key: 3 }, Do = {
	key: 0,
	class: "bulk-view-note"
}, Oo = {
	key: 0,
	class: "bulk-actions",
	role: "group",
	"aria-label": "运行控制"
}, ko = [
	"data-bulk-action",
	"disabled",
	"onClick"
], Ao = { class: "bulk-summary-grid" }, jo = { class: "bulk-summary-item" }, Mo = { class: "bulk-summary-item" }, No = { class: "bulk-summary-item is-success" }, Po = { class: "bulk-summary-item is-warning" }, Fo = { class: "bulk-card bulk-results-card" }, Io = { class: "bulk-results-heading" }, Lo = ["disabled"], Ro = { class: "bulk-retry-toolbar" }, zo = ["value"], Bo = ["disabled"], Vo = ["disabled"], Ho = {
	key: 0,
	class: "bulk-notice",
	role: "status"
}, Uo = {
	class: "bulk-target-count-row",
	"data-bulk-target-count-row": ""
}, Wo = {
	class: "bulk-target-count",
	role: "status"
}, Go = { class: "bulk-report-dialog-heading" }, Ko = { id: "bulkReportDialogTitle" }, qo = { id: "bulkReportDialogDescription" }, Jo = { class: "bulk-actions" }, Yo = ["disabled"], Xo = ["aria-busy"], Zo = { class: "bulk-vue-dialog-actions" }, Qo = /*#__PURE__*/ F(/* @__PURE__ */ t({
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
		let l = t, u = c, f = Pi(() => l.navigation, l.deps, l.visible ?? l.navigation.view === "detail"), { navigation: h, detail: v, targets: b, report: C, reportOpen: ee, rounds: w, roundsCursor: k, selected: A, pendingRound: j, loading: M, targetsLoading: N, reportLoading: P, roundsLoading: F, writing: z, error: B, targetError: H, reportError: te, confirmation: U, counts: ne, ended: re, paused: W, hasReport: ie, hasPrevious: G, nextCursor: K } = f, ae = D(() => v.value?.name || v.value?.title || "批次详情"), q = I(null), oe = I(), se = I("failed"), ce = I(l.visible ?? l.navigation.view === "detail"), J = D(() => ee.value && ce.value && h.value.view === "detail");
		ge(oe, () => J.value, () => ce.value && h.value.view === "detail");
		let le = D(() => [
			"success",
			"partial_success",
			"failed",
			"not_executed",
			"cancelled"
		].reduce((e, t) => e + (ne.value[t] || 0), 0)), ue = D(() => [
			"pending_submit",
			"waiting_account",
			"queued",
			"running",
			"waiting"
		].reduce((e, t) => e + (ne.value[t] || 0), 0)), de = D(() => w.value.find((e) => e.id === h.value.round_id)), fe = D(() => !!(Z(v.value?.selection_summary).query || v.value?.query_spec || Z(v.value?.selection).query_spec)), pe = [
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
		], me = D(() => h.value.result_state ? [{
			key: "result_state",
			label: `结果状态：${qn(h.value.result_state)}`,
			title: `结果状态：${qn(h.value.result_state)}`,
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
			error: B,
			refresh: f.refresh,
			showReport: Se,
			setVisible: Te,
			needsRefresh: f.needsPolling
		}), (e, n) => (r(), L("div", {
			class: "bulk-detail-owner",
			"aria-busy": E(M)
		}, [
			E(B) ? (r(), L("p", oo, [R(O(E(B)) + " ", 1), S("button", {
				type: "button",
				class: "bulk-link",
				onClick: n[0] ||= (e) => E(f).refresh(!0)
			}, "重试读取批次")])) : p("", !0),
			E(v) ? (r(), L("section", so, [
				S("div", co, [S("div", lo, [
					S("span", { class: _(["ui-badge bulk-badge", `ui-badge--${E(Kn)(E(W) ? "paused" : E(Z)(E(v).control).state || E(v).control_state || E(v).state)}`]) }, O(E(qn)(E(W) ? "paused" : E(Z)(E(v).control).state || E(v).control_state || E(v).state)), 3),
					S("span", null, O(E(Mn)(E(Jn)(E(v)))), 1),
					S("span", null, "创建于 " + O(t.deps.callbacks.formatDateTime(E(v).created_at)), 1),
					S("details", uo, [n[17] ||= S("summary", null, "范围与设置", -1), S("dl", null, [
						n[14] ||= S("dt", null, "名单生成", -1),
						S("dd", null, O(t.deps.callbacks.formatDateTime(E(Z)(E(v).selection_summary).selection_at || E(v).selection_at)), 1),
						n[15] ||= S("dt", null, "配置版本", -1),
						S("dd", null, O(E(Z)(E(v).effective_settings).config_revision || E(v).config_revision || "—"), 1),
						n[16] ||= S("dt", null, "结果更新", -1),
						S("dd", null, O(t.deps.callbacks.formatDateTime(E(v).projected_at)), 1)
					])]),
					E(Z)(E(v).projection).state && E(Z)(E(v).projection).state !== "current" ? (r(), L("span", fo, "汇总同步中")) : p("", !0)
				]), S("div", po, [
					S("label", mo, [n[19] ||= S("span", { class: "bulk-sr-only" }, "结果视图", -1), S("select", {
						value: E(h).round_id || "current",
						"aria-label": "结果视图",
						onChange: n[1] ||= (e) => E(f).setRound(e.target.value)
					}, [
						n[18] ||= S("option", { value: "current" }, "当前结果", -1),
						(r(!0), L(g, null, s(E(w), (e) => (r(), L("option", {
							key: String(e.id),
							value: String(e.id)
						}, O(Number(e.round_no) === 1 ? "首轮" : "重跑 " + (Number(e.round_no) - 1)) + " · " + O(E(qn)(e.state)) + " · " + O(e.target_count == null ? "准备中" : E($)(e.target_count) + " 个"), 9, go))), 128)),
						E(h).round_id && !de.value ? (r(), L("option", {
							key: 0,
							value: E(h).round_id
						}, "所选轮次 #" + O(E(h).round_id), 9, _o)) : p("", !0)
					], 40, ho)]),
					S("button", {
						type: "button",
						class: "jobs-tb-btn",
						"data-bulk-action": "more-rounds",
						disabled: !E(k) || E(F),
						onClick: n[2] ||= (...e) => E(f).moreRounds && E(f).moreRounds(...e)
					}, "更多轮次", 8, vo),
					E(ie) ? (r(), L("button", {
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
						onClick: n[3] ||= (e) => E(f).copyBatch(!0)
					}, "同一名单再次执行"),
					S("button", {
						type: "button",
						class: "jobs-tb-btn",
						"data-bulk-action": "copy-query",
						disabled: !fe.value,
						onClick: n[4] ||= (e) => E(f).copyBatch(!1)
					}, "复制条件新建", 8, yo)
				])]),
				S("div", bo, [S("div", xo, [S("p", So, [
					S("strong", null, "已结束 " + O(E($)(le.value)) + " / " + O(E($)(E(v).target_count)) + " 个", 1),
					!E(re) && !E(W) ? (r(), L("span", Co, O(E($)(ue.value)) + " 个进行中", 1)) : p("", !0),
					de.value?.completion_reason === "cancelled_before_freeze" ? (r(), L("span", wo, "本轮在名单生成前取消，当前结果未改变。")) : E(h).round_id ? (r(), L("span", To, "仅展示该轮名单及执行结果。")) : (r(), L("span", Eo, "每个账号保留最近一轮结果"))
				]), E(W) && !E(re) ? (r(), L("p", Do, "未开始的账号等待继续，已开始的账号继续收尾。")) : p("", !0)]), E(re) ? p("", !0) : (r(), L("div", Oo, [(r(), L(g, null, s(he, ([e, t, n]) => (r(), L(g, { key: e }, [!(e === "pause" && E(W)) && (e !== "resume" || E(W)) ? (r(), L("button", {
					key: 0,
					type: "button",
					class: _(["jobs-tb-btn", { "jobs-tb-btn--danger": ["cancel", "stop"].includes(n) }]),
					"data-bulk-action": n,
					disabled: E(f).controlDisabled(e),
					onClick: (t) => be(e, t)
				}, O(t), 11, ko)) : p("", !0)], 64))), 64))]))]),
				S("div", Ao, [
					S("div", jo, [n[20] ||= S("span", null, "账号总数", -1), S("strong", null, O(E($)(E(v).target_count)), 1)]),
					S("div", Mo, [n[21] ||= S("span", null, "进行中", -1), S("strong", null, O(ue.value), 1)]),
					S("div", No, [n[22] ||= S("span", null, "成功", -1), S("strong", null, O(E(ne).success || 0), 1)]),
					S("div", Po, [n[23] ||= S("span", null, "未成功", -1), S("strong", null, O(E(f).retryCount("unsuccessful")), 1)])
				]),
				d(zi, { metrics: E(v).business_summary || E(v).metrics }, null, 8, ["metrics"])
			])) : p("", !0),
			S("section", Fo, [
				S("div", Io, [S("h3", null, [
					n[24] ||= R("账号明细 ", -1),
					S("span", null, O(E(A).size ? "已选 " + E(A).size + " 个（可跨页）" : ""), 1),
					S("button", {
						type: "button",
						class: "bulk-link",
						disabled: !E(A).size,
						onClick: n[5] ||= (...e) => E(f).clearSelection && E(f).clearSelection(...e)
					}, "清空选择", 8, Lo)
				]), S("div", Ro, [
					o(S("select", {
						"onUpdate:modelValue": n[6] ||= (e) => se.value = e,
						"aria-label": "重跑范围"
					}, [(r(), L(g, null, s(Y, ([e, t]) => S("option", {
						key: e,
						value: e
					}, O(t), 9, zo)), 64))], 512), [[m, se.value]]),
					S("button", {
						type: "button",
						class: "jobs-tb-btn jobs-tb-btn--primary",
						"data-bulk-action": "retry",
						disabled: E(z) || !!E(U) || !E(f).retryCount(se.value),
						onClick: n[7] ||= (e) => ye(se.value, e)
					}, "重跑" + O(Y.find((e) => e[0] === se.value)?.[1]) + " (" + O(E(f).retryCount(se.value)) + ")", 9, Bo),
					S("button", {
						type: "button",
						class: "jobs-tb-btn",
						"data-bulk-action": "retry-selected",
						disabled: E(z) || !!E(U) || !E(A).size,
						onClick: n[8] ||= (e) => ye("selected", e)
					}, "重跑勾选" + O(E(A).size ? " (" + E(A).size + ")" : ""), 9, Vo)
				])]),
				E(j) ? (r(), L("p", Ho, "新轮次 #" + O(E(j)) + " 正在准备名单。", 1)) : p("", !0),
				S("div", Uo, [S("span", Wo, "共 " + O(E($)(E(v)?.target_count)) + " 个账号 · 当前页 " + O(E(b)?.items.length || 0) + " 个", 1), d(V, {
					items: me.value,
					onRemove: n[9] ||= (e) => E(f).setFilter("")
				}, null, 8, ["items"])]),
				d(io, {
					ref_key: "targetTable",
					ref: q,
					scope: [
						E(h).batch_id,
						E(h).round_id,
						E(h).result_state,
						E(h).cursor
					].join(":"),
					items: E(b)?.items || [],
					selected: E(A),
					loading: E(N) || E(M) && !E(v),
					error: E(H),
					"result-state": E(h).result_state || "",
					"result-counts": E(ne),
					"result-total": E(v)?.target_count,
					"result-states": pe,
					"open-task": t.deps.callbacks.openTask,
					onFilter: E(f).setFilter,
					onToggle: E(f).toggleTarget,
					onSelectPage: E(f).selectPage,
					onRetry: E(f).loadTargets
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
					"has-previous": E(G),
					"next-cursor": E(K),
					"item-count": E(b)?.items.length || 0,
					"has-cursor": !!E(h).cursor,
					busy: E(N),
					label: "账号明细分页",
					onNext: E(f).next,
					onPrevious: E(f).previous,
					onFirst: E(f).first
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
				onCancel: T(Ce, ["prevent"]),
				onClick: we
			}, [S("header", Go, [S("div", null, [S("h2", Ko, O(E(Mn)(E(Jn)(E(v)))) + "报告", 1), S("p", qo, O(ae.value) + " · 批次 #" + O(E(h).batch_id) + " · " + O(E(h).round_id ? "所选轮次" : "当前结果"), 1)]), S("div", Jo, [S("button", {
				type: "button",
				class: "jobs-tb-btn",
				"data-bulk-report-close": "",
				"aria-label": "关闭批次报告",
				onClick: Ce
			}, [...n[25] ||= [R("关闭 ", -1), S("span", { "aria-hidden": "true" }, "×", -1)]]), S("button", {
				type: "button",
				class: "jobs-tb-btn",
				disabled: E(P),
				"data-bulk-action": "report-refresh",
				onClick: n[10] ||= (e) => E(f).refreshReport(!0)
			}, "刷新报告", 8, Yo)])]), E(ee) ? (r(), L("section", {
				key: 0,
				"data-bulk-plan-report": "",
				class: "bulk-report-dialog-body",
				role: "region",
				"aria-label": "批次报告",
				"aria-busy": E(P)
			}, [d(Ta, {
				"operation-key": E(Jn)(E(v)),
				report: E(C),
				error: E(te) ? "读取报告失败：" + E(te) : "",
				"format-date-time": t.deps.callbacks.formatDateTime,
				"on-retry": () => E(f).refreshReport(!0),
				loading: E(P)
			}, null, 8, [
				"operation-key",
				"report",
				"error",
				"format-date-time",
				"on-retry",
				"loading"
			])], 8, Xo)) : p("", !0)], 544)])),
			d(E(Ve), {
				open: !!E(U),
				"onUpdate:open": n[13] ||= (e) => {
					e || E(f).cancelConfirmation();
				}
			}, {
				default: i(() => [d(E(Be), null, {
					default: i(() => [d(E(ze), { class: "bulk-vue-overlay" }), d(E(Ie), {
						class: "bulk-vue-dialog",
						onEscapeKeyDown: n[12] ||= (e) => {
							e.preventDefault(), E(f).cancelConfirmation();
						},
						onCloseAutoFocus: xe
					}, {
						default: i(() => [
							d(E(He), null, {
								default: i(() => [R(O(E(U)?.title), 1)]),
								_: 1
							}),
							d(E(Re), null, {
								default: i(() => [R(O(E(U)?.description), 1)]),
								_: 1
							}),
							S("p", null, "范围：" + O(E(U)?.scopeLabel) + " · 预计账号：" + O(E(U)?.count) + " 个", 1),
							S("div", Zo, [d(E(Le), {
								class: "jobs-tb-btn",
								"data-confirm-cancel": "",
								onClick: E(f).cancelConfirmation
							}, {
								default: i(() => [...n[26] ||= [R("返回", -1)]]),
								_: 1
							}, 8, ["onClick"]), S("button", {
								type: "button",
								class: "jobs-tb-btn jobs-tb-btn--danger",
								"data-confirm-submit": "",
								onClick: n[11] ||= (...e) => E(f).confirm && E(f).confirm(...e)
							}, O(E(U)?.label), 1)])
						]),
						_: 1
					})]),
					_: 1
				})]),
				_: 1
			}, 8, ["open"])
		], 8, ao));
	}
}), [["__scopeId", "data-v-7b4557b3"]]), $o = [
	"batch_id",
	"round_id",
	"result_state",
	"cursor",
	"q",
	"operation",
	"state",
	"created_from",
	"created_to"
], es = /* @__PURE__ */ new Set([
	"attention_required",
	"request_unknown",
	"manual_reconcile",
	"unknown",
	"unconfirmed"
]);
function ts(e = {}) {
	let t = [
		"list",
		"create",
		"detail"
	].includes(e.view || "") ? e.view : "list", n = {
		tab: "bulk",
		view: t
	};
	for (let t of $o) typeof e[t] == "string" && e[t] && (n[t] = e[t]);
	if (t === "detail") {
		if (!/^[1-9]\d*$/.test(n.batch_id || "")) return {
			tab: "bulk",
			view: "list"
		};
		(n.q || e.reason_code) && (delete n.q, delete n.cursor), n.result_state && es.has(n.result_state) && (n.result_state = "failed");
	}
	return n;
}
// src/features/bulk/BulkPageShell.vue?vue&type=script&setup=true&lang.ts
var ns = ["data-bulk-view"], rs = { class: "bulk-page-heading" }, is = { "data-bulk-title": "" }, as = {
	key: 0,
	class: "bulk-heading-id"
}, os = { class: "bulk-actions" }, ss = ["aria-current"], cs = { "data-bulk-content": "" }, ls = /*#__PURE__*/ F(/* @__PURE__ */ t({
	__name: "BulkPageShell",
	props: {
		deps: {},
		initialNavigation: {}
	},
	setup(t, { expose: n }) {
		let i = t, s = C(ts(i.initialNavigation)), l = C(null), u = D(() => l.value ?? s.value), f = C(s.value.view === "list" ? { ...s.value } : {
			tab: "bulk",
			view: "list"
		}), m = I(!1), h = I(!1), g = I(!1), v = I(0), y = C(null), b = I(null), w = I(null), T = I(null), E = !1, k = 0, A = 0, j = !1, M, N = null, F = "", z = D(() => m.value && h.value), B = {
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
		}, V = {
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
		}, H = {
			api: i.deps.api,
			callbacks: B
		}, te = {
			...i.deps,
			intents: V,
			callbacks: B
		}, U = {
			api: i.deps.api,
			intents: V,
			callbacks: B,
			now: i.deps.now
		}, ne = D(() => {
			v.value;
			try {
				return i.deps.intents.pending();
			} catch {
				return [];
			}
		}), re = D(() => z.value ? l.value && T.value?.needsRefresh ? 2e3 : s.value.view === "list" ? 7e3 : s.value.view === "create" ? w.value?.needsRefresh ? 2e3 : 0 : T.value?.needsRefresh ? 2e3 : 0 : 0), W = D(() => s.value.view === "detail" ? T.value?.batchName || "批次详情" : s.value.view === "create" ? "新建批次" : "批量任务");
		function ie() {
			h.value = !document.hidden && (i.deps.isVisible?.() ?? !0), z.value || (l.value = null), j !== z.value && (A++, j = z.value), b.value?.setVisible(z.value && s.value.view === "list"), w.value?.setVisible(z.value && s.value.view === "create"), T.value?.setVisible(z.value && (s.value.view === "detail" || !!l.value));
		}
		function G() {
			clearTimeout(M), M = void 0, !E && re.value && (M = setTimeout(() => {
				M = void 0, ie(), z.value && K(!1);
			}, re.value));
		}
		async function K(t = !0) {
			if (await e(), E || (ie(), !z.value)) return;
			let n = JSON.stringify([
				s.value,
				l.value,
				A
			]);
			if (N && F === n) return N;
			let r = (async () => {
				try {
					s.value.view === "list" ? await b.value?.refresh(!t) : s.value.view === "create" ? await w.value?.refresh(t) : await T.value?.refresh(t), l.value && await T.value?.refresh(t);
				} finally {
					v.value++;
				}
			})();
			N = r, F = n;
			try {
				await r;
			} finally {
				N === r && (N = null, F = ""), G();
			}
		}
		async function ae() {
			m.value = !0, await K(!1);
		}
		async function q() {
			await e(), z.value && s.value.view === "detail" && await T.value?.showReport();
		}
		function oe(e) {
			m.value = e, ie(), G();
		}
		function se() {
			return { ...s.value };
		}
		function ce(e) {
			s.value.view === "list" && (f.value = { ...s.value }), k++, s.value = ts(e), s.value.view === "list" && (f.value = { ...s.value }), l.value = null;
		}
		async function J(t, n = {}, r = !1) {
			if (r && t === "detail") {
				let r = ++k;
				if (l.value = ts({
					tab: "bulk",
					view: t,
					...n
				}), m.value = !0, await e(), ie(), await T.value?.refresh(!1), E || r !== k || !z.value || !l.value) return;
				if (T.value?.error) {
					let e = T.value.error;
					i.deps.callbacks.notify(/失败|错误/.test(e) ? e : `打开报告失败：${e}`), le();
					return;
				}
				await T.value?.showReport(), G();
			} else ce({
				tab: "bulk",
				view: t,
				...n
			}), m.value = !0, i.deps.onNavigation(se(), "push"), await K(!1);
		}
		function le() {
			l.value && (k++, l.value = null, ie(), G());
		}
		async function ue() {
			await J("list", f.value);
		}
		async function de(t) {
			le(), k++, s.value = ts({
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
				B.notify("账号范围未就绪，请返回账号页重试");
				return;
			}
			let r = e ? n.ids.map((e) => X(typeof e == "number" && Number.isSafeInteger(e) ? String(e) : e)) : [];
			e && !r.length ? B.notify("请先选择账号") : await fe(n.query, e ? {
				kind: "ids",
				entity: "account",
				ids: r
			} : null, t, n.name);
		}
		async function me() {
			await fe(i.deps.adapter.normalize(), null);
		}
		async function Y(t, n) {
			await e(), w.value?.restoreSelectionRequest(t, n);
		}
		async function he(e) {
			if (g.value) return;
			g.value = !0;
			let t = k;
			try {
				let n = wn(i.deps.intents, e);
				if (!n) return;
				let r = await i.deps.intents.recover(n);
				if (E || t !== k || !z.value) {
					let e = r.id || r.batch_id || r.round_id;
					B.notify(n.path === "/batches" ? `原批次 #${X(e)} 已创建` : `原请求回执已找回${e ? "，编号 #" + String(e) : ""}。`);
					return;
				}
				if (n.path === "/selections") y.value = null, await Y(n.body, r), await J("create"), B.notify("已找回原账号范围，新批次使用配置页已保存的设置。");
				else if (n.path === "/batches") {
					try {
						i.deps.storage.removeItem("turb_bulk_selection_v1");
					} catch {}
					await J("detail", { batch_id: X(r.id || r.batch_id) });
				} else {
					let e = n.path.match(/^\/batches\/([1-9]\d*)\//);
					e && await J("detail", { batch_id: e[1] }), B.notify("原请求回执已找回。");
				}
			} catch (e) {
				let t = e instanceof Error ? e.message : String(e);
				i.deps.callbacks.notify(/失败|错误/.test(t) ? t : `找回请求失败：${t}`);
			} finally {
				g.value = !1, v.value++;
			}
		}
		function ge() {
			let e = z.value;
			ie(), !e && z.value ? K(!1) : G();
		}
		return a(re, G, { flush: "post" }), c(() => {
			ie(), document.addEventListener("visibilitychange", ge);
		}), ee(() => {
			E = !0, clearTimeout(M), document.removeEventListener("visibilitychange", ge);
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
		}), (e, t) => (r(), L("div", {
			class: "bulk-page bulk-page-shell",
			"data-bulk-vue": "",
			"data-bulk-view": s.value.view
		}, [
			S("header", rs, [S("h2", is, [R(O(W.value) + " ", 1), s.value.view === "detail" ? (r(), L("span", as, "#" + O(s.value.batch_id), 1)) : p("", !0)]), S("div", os, [
				s.value.view === "list" ? p("", !0) : (r(), L("button", {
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
				}, "新建批次", 10, ss)
			])]),
			s.value.view === "create" ? p("", !0) : (r(), x(sr, {
				key: 0,
				pending: ne.value,
				disabled: g.value,
				recovering: g.value,
				onRecover: he
			}, null, 8, [
				"pending",
				"disabled",
				"recovering"
			])),
			S("div", cs, [
				o(d(yn, {
					ref_key: "list",
					ref: b,
					navigation: s.value,
					deps: H
				}, null, 8, ["navigation"]), [[P, s.value.view === "list"]]),
				o(d(Ei, {
					ref_key: "create",
					ref: w,
					navigation: s.value,
					deps: te,
					seed: y.value,
					visible: z.value && s.value.view === "create"
				}, null, 8, [
					"navigation",
					"seed",
					"visible"
				]), [[P, s.value.view === "create"]]),
				o(d(Qo, {
					ref_key: "detail",
					ref: T,
					navigation: u.value,
					deps: U,
					visible: z.value && (s.value.view === "detail" || !!l.value),
					onReportClose: le
				}, null, 8, ["navigation", "visible"]), [[P, s.value.view === "detail"]])
			])
		], 8, ns));
	}
}), [["__scopeId", "data-v-c4ed22c2"]]), us = "turb_bulk_intent:", ds = /* @__PURE__ */ new Set([
	400,
	403,
	404,
	409,
	410,
	422,
	429
]);
function fs(e) {
	return typeof e == "object" && !!e && !Array.isArray(e);
}
function ps(e) {
	let t = { ...e };
	if (fs(e.source)) {
		let { observed_summary_revision: n, observed_target_count: r, ...i } = e.source;
		t.source = i;
	}
	if (fs(e.selection)) {
		let n = { ...e.selection }, r = n.kind === "targets" ? ["target_ids"] : ["states", "reason_codes"];
		for (let e of r) {
			let t = n[e];
			Array.isArray(t) && (n[e] = [...new Set(t)].sort());
		}
		t.selection = n;
	}
	return JSON.stringify(t, (e, t) => fs(t) ? Object.fromEntries(Object.keys(t).sort().map((e) => [e, t[e]])) : t);
}
function ms(e, t, n) {
	let r = /* @__PURE__ */ new Map();
	function i(e, t) {
		if (!t) return null;
		let n = JSON.parse(t);
		if (typeof n.key != "string" || typeof n.signature != "string") throw Error("未决请求记录无效，请先检查原回执");
		let r = JSON.parse(n.signature);
		if (typeof r.path != "string" || !fs(r.body)) throw Error("未决请求内容无效，请先检查原回执");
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
			if (!r?.startsWith(us) || e && r !== e && !r.startsWith(e + ":")) continue;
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
			if (ds.has(Number(e?.status))) try {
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
		let i = us + e;
		if (!/^retry:\d+$/.test(e)) return o(i, t, r);
		let c = ps(r);
		for (let e of a(i)) if (e.path === t && ps(e.body) === c) return s(e);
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
function hs(e, t) {
	e.replaceChildren();
	function r(t) {
		N(n(Ta, { ...t }), e);
	}
	return r(t), {
		setView: r,
		destroy() {
			N(null, e);
		}
	};
}
// src/bulk.ts
var gs = /* @__PURE__ */ new WeakMap();
function _s(e, t) {
	let n = gs.get(e);
	if (n) return n;
	let r = vs(e, t);
	return gs.set(e, r), r;
}
function vs(e, t) {
	let n = xn(), r = {
		get length() {
			return window.sessionStorage.length;
		},
		key: (e) => window.sessionStorage.key(e),
		getItem: (e) => window.sessionStorage.getItem(e),
		setItem: (e, t) => window.sessionStorage.setItem(e, t),
		removeItem: (e) => window.sessionStorage.removeItem(e)
	}, i = ms(n, r, () => globalThis.crypto?.randomUUID?.() || `bulk-${Date.now()}-${Math.random().toString(36).slice(2)}`), a = k(ls, {
		initialNavigation: t.navigation,
		deps: {
			api: n,
			intents: i,
			storage: r,
			adapter: W(t.query),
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
			a.unmount(), gs.delete(e);
		}
	});
}
function ys(r, i) {
	let a = C(i.view), o = C(), s = k(t({ setup: () => () => n(yn, {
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
export { _s as mountBulk, ys as mountBulkList, hs as mountBulkReport };
