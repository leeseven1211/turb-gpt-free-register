import { A as e, C as t, E as n, F as r, G as i, H as a, K as o, L as s, M as c, Q as l, R as u, S as d, T as f, _ as p, a as m, at as h, c as g, ct as _, d as v, dt as y, et as b, f as x, ft as S, g as C, h as w, j as T, k as E, l as D, m as O, n as k, o as A, pt as j, r as M, rt as N, s as ee, t as P, tt as F, ut as I, v as L, x as R } from "./_plugin-vue_export-helper-Hz__jxBW.js";
import { n as z, r as B, t as V } from "./ListFilterSummary-zBu2IL_F.js";
import { t as H } from "./TableState-s-z3Xbs6.js";
import { c as te, i as U, l as ne, o as W, r as re, s as ie, t as G } from "./queryAdapter-zpHJCEd_.js";
import { t as K } from "./errorLabels-BB7SFA-7.js";
import { D as ae, O as q, S as oe, b as J, d as se, f as Y, g as ce, h as le, l as ue, m as de, p as fe, u as pe, v as X, y as me } from "./PopoverTrigger-BeUXgIS1.js";
import { t as he } from "./useNativeDialog-CqooBh3J.js";
// ../../../../../code/personal/gpt/turb-gpt-free-register/frontend/node_modules/reka-ui/dist/Dialog/DialogRoot.js
var [ge, _e] = /*#__PURE__*/ q("DialogRoot"), ve = /* @__PURE__ */ t({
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
		}), i = F(), a = F(), { modal: o, unmountOnHide: s } = h(n);
		return _e({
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
			open: _(r),
			close: () => r.value = !1
		});
	}
}), ye = /* @__PURE__ */ t({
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
		X();
		let n = ge();
		return (a, o) => (r(), C(_(Y), E(t, {
			type: e.as === "button" ? "button" : void 0,
			onClick: o[0] ||= (e) => _(n).onOpenChange(!1)
		}), {
			default: i(() => [u(a.$slots, "default")]),
			_: 3
		}, 16, ["type"]));
	}
}), be = ["Enter", " "], xe = [
	"ArrowDown",
	"PageUp",
	"Home"
], Se = [
	"ArrowUp",
	"PageDown",
	"End"
];
[...xe, ...Se], [...be], [...be];
function Ce(e) {
	return e ? "open" : "closed";
}
// ../../../../../code/personal/gpt/turb-gpt-free-register/frontend/node_modules/reka-ui/dist/Dialog/DialogContentImpl.js
var we = /* @__PURE__ */ t({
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
		let n = e, a = t, o = ge(), { forwardRef: s, currentElement: l } = X();
		return o.titleId ||= de(void 0, "reka-dialog-title"), o.descriptionId ||= de(void 0, "reka-dialog-description"), c(() => {
			o.contentElement = l, ae() !== document.body && (o.triggerElement.value = ae());
		}), (t, c) => (r(), C(_(pe), {
			"as-child": "",
			loop: "",
			trapped: n.trapFocus,
			present: n.present,
			onMountAutoFocus: c[5] ||= (e) => a("openAutoFocus", e),
			onUnmountAutoFocus: c[6] ||= (e) => a("closeAutoFocus", e)
		}, {
			default: i(() => [d(_(se), E({
				id: _(o).contentId,
				ref: _(s),
				as: e.as,
				"as-child": e.asChild,
				present: n.present,
				"disable-outside-pointer-events": e.disableOutsidePointerEvents,
				role: "dialog",
				"aria-describedby": _(o).descriptionId,
				"aria-labelledby": _(o).titleId,
				"data-state": _(Ce)(_(o).open.value)
			}, t.$attrs, {
				onDismiss: c[0] ||= (e) => _(o).onOpenChange(!1),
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
}), Te = /* @__PURE__ */ t({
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
		let n = e, o = t, s = ge(), c = me(o), { forwardRef: l, currentElement: d } = X(), f = O(() => n.present ? d.value : void 0);
		le(f);
		let p = O(() => {
			let { present: e, ...t } = n;
			return t;
		});
		return a(() => n.present, (e, t) => {
			!e && t && s.triggerElement.value?.focus();
		}), (t, a) => (r(), C(we, E({
			...p.value,
			..._(c)
		}, {
			ref: _(l),
			present: e.present,
			"trap-focus": _(s).open.value,
			"disable-outside-pointer-events": n.disableOutsidePointerEvents,
			onCloseAutoFocus: a[0] ||= (e) => {
				e.defaultPrevented || (e.preventDefault(), _(s).triggerElement.value?.focus());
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
}), Ee = /* @__PURE__ */ t({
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
		let n = e, o = me(t);
		X();
		let s = ge(), c = F(!1), l = F(!1), d = O(() => {
			let { present: e, ...t } = n;
			return t;
		});
		return a(() => n.present, (e, t) => {
			!e && t && (c.value || s.triggerElement.value?.focus(), c.value = !1, l.value = !1);
		}), (t, n) => (r(), C(we, E({
			...d.value,
			..._(o)
		}, {
			present: e.present,
			"trap-focus": !1,
			"disable-outside-pointer-events": !1,
			onCloseAutoFocus: n[0] ||= (e) => {
				e.defaultPrevented || (c.value || _(s).triggerElement.value?.focus(), e.preventDefault()), c.value = !1, l.value = !1;
			},
			onInteractOutside: n[1] ||= (e) => {
				e.defaultPrevented || (c.value = !0, e.detail.originalEvent.type === "pointerdown" && (l.value = !0));
				let t = e.target;
				_(s).triggerElement.value?.contains(t) && e.preventDefault(), e.detail.originalEvent.type === "focusin" && l.value && e.preventDefault();
			}
		}), {
			default: i(() => [u(t.$slots, "default")]),
			_: 3
		}, 16, ["present"]));
	}
}), De = /* @__PURE__ */ t({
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
		let n = e, a = t, s = ge(), c = me(a), { forwardRef: l } = X(), d = O(() => n.forceMount || !s.unmountOnHide.value);
		return (t, a) => (r(), C(_(fe), {
			present: _(s).open.value,
			"force-mount": d.value
		}, {
			default: i(({ present: a }) => [_(s).modal.value ? o((r(), C(Te, E({
				key: 0,
				ref: _(l),
				present: !d.value || a
			}, {
				...n,
				..._(c),
				...t.$attrs
			}), {
				default: i(() => [u(t.$slots, "default")]),
				_: 3
			}, 16, ["present"])), [[ee, e.forceMount || _(s).unmountOnHide.value || a]]) : o((r(), C(Ee, E({
				key: 1,
				ref: _(l),
				present: !d.value || a
			}, {
				...n,
				..._(c),
				...t.$attrs
			}), {
				default: i(() => [u(t.$slots, "default")]),
				_: 3
			}, 16, ["present"])), [[ee, e.forceMount || _(s).unmountOnHide.value || a]])]),
			_: 3
		}, 8, ["present", "force-mount"]));
	}
}), Oe = /* @__PURE__ */ t({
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
		X();
		let n = ge();
		return (e, a) => (r(), C(_(Y), E(t, { id: _(n).descriptionId }), {
			default: i(() => [u(e.$slots, "default")]),
			_: 3
		}, 16, ["id"]));
	}
}), ke = /* @__PURE__ */ t({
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
		let t = e, n = ge(), o = J(t.present);
		return a(() => t.present, (e) => o.value = e), X(), (t, a) => (r(), C(_(Y), {
			as: e.as,
			"as-child": e.asChild,
			"data-state": _(n).open.value ? "open" : "closed",
			style: { "pointer-events": "auto" },
			onPointerdown: a[0] ||= D(() => {}, [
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
}), Ae = /* @__PURE__ */ t({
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
		let t = e, n = ge(), { forwardRef: a } = X(), s = O(() => t.forceMount || !n.unmountOnHide.value);
		return (t, c) => _(n)?.modal.value ? (r(), C(_(fe), {
			key: 0,
			present: _(n).open.value,
			"force-mount": s.value
		}, {
			default: i(({ present: r }) => [o(d(ke, E(t.$attrs, {
				ref: _(a),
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
			]), [[ee, e.forceMount || _(n).unmountOnHide.value || r]])]),
			_: 3
		}, 8, ["present", "force-mount"])) : p("v-if", !0);
	}
}), je = /* @__PURE__ */ t({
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
		return (e, n) => (r(), C(_(ue), y(f(t)), {
			default: i(() => [u(e.$slots, "default")]),
			_: 3
		}, 16));
	}
}), Me = /* @__PURE__ */ t({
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
		let t = e, n = ge();
		return X(), (e, a) => (r(), C(_(Y), E(t, { id: _(n).titleId }), {
			default: i(() => [u(e.$slots, "default")]),
			_: 3
		}, 16, ["id"]));
	}
}), [Ne, Pe] = /*#__PURE__*/ q("AlertDialogContent"), Fe = /* @__PURE__ */ t({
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
		let a = t, o = me(n);
		X();
		let s = F();
		return Pe({ onCancelElementChange: (e) => {
			s.value = e;
		} }), (t, n) => (r(), C(_(De), E({
			...a,
			..._(o)
		}, {
			role: "alertdialog",
			onPointerDownOutside: n[0] ||= D(() => {}, ["prevent"]),
			onInteractOutside: n[1] ||= D(() => {}, ["prevent"]),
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
}), Ie = /* @__PURE__ */ t({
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
		let t = e, n = Ne(), { forwardRef: a, currentElement: o } = X();
		return c(() => {
			n.onCancelElementChange(o.value);
		}), (e, n) => (r(), C(_(ye), E(t, { ref: _(a) }), {
			default: i(() => [u(e.$slots, "default")]),
			_: 3
		}, 16));
	}
}), Le = /* @__PURE__ */ t({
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
		return X(), (e, n) => (r(), C(_(Oe), y(f(t)), {
			default: i(() => [u(e.$slots, "default")]),
			_: 3
		}, 16));
	}
}), Re = /* @__PURE__ */ t({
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
		return X(), (e, n) => (r(), C(_(Ae), y(f(t)), {
			default: i(() => [u(e.$slots, "default")]),
			_: 3
		}, 16));
	}
}), ze = /* @__PURE__ */ t({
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
		return (e, n) => (r(), C(_(ue), y(f(t)), {
			default: i(() => [u(e.$slots, "default")]),
			_: 3
		}, 16));
	}
}), Be = /* @__PURE__ */ t({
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
		let n = ce(e, t);
		return X(), (e, t) => (r(), C(_(ve), E(_(n), { modal: !0 }), {
			default: i((t) => [u(e.$slots, "default", y(f(t)))]),
			_: 3
		}, 16));
	}
}), Ve = /* @__PURE__ */ t({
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
		return X(), (e, n) => (r(), C(_(Me), y(f(t)), {
			default: i(() => [u(e.$slots, "default")]),
			_: 3
		}, 16));
	}
}), He = ["aria-label", "aria-busy"], Ue = { class: "cursor-pagination__layout" }, We = {
	class: "cursor-pagination__count",
	"aria-live": "polite"
}, Ge = { class: "cursor-pagination__actions" }, Ke = ["disabled"], qe = ["disabled"], Je = ["disabled"], Ye = /*#__PURE__*/ P(/* @__PURE__ */ t({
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
		}, [w("div", Ue, [w("span", We, "本页 " + j(e.itemCount) + " 个", 1), w("div", Ge, [
			e.hasCursor ? (r(), L("button", {
				key: 0,
				type: "button",
				class: "cursor-pagination__first",
				"data-cursor-first": "",
				disabled: e.busy,
				onClick: s
			}, "返回首页", 8, Ke)) : p("", !0),
			w("button", {
				type: "button",
				"data-cursor-previous": "",
				disabled: e.busy || !e.hasPrevious,
				onClick: a
			}, "上一页", 8, qe),
			w("button", {
				type: "button",
				"data-cursor-next": "",
				disabled: e.busy || !e.nextCursor,
				onClick: o
			}, "下一页", 8, Je)
		])])], 8, He));
	}
}), [["__scopeId", "data-v-07618f56"]]);
// src/features/bulk/contracts.ts
function Xe(e, t) {
	let n = e.pending();
	return t ? n.find((e) => e.storageKey === t.storageKey && e.key === t.key) : n[0];
}
function Z(e) {
	if (typeof e != "string" || !/^[1-9]\d*$/.test(e)) throw Error("任务标识无效");
	return e;
}
function Ze(e) {
	if (!e || typeof e != "object" || Array.isArray(e)) throw Error("批次列表响应格式无效");
	return e;
}
function Qe(e) {
	let t = Ze(e);
	if (!Array.isArray(t.items)) throw Error("批次列表响应格式无效");
	let n = t.items.map((e) => {
		let t = Ze(e), n = Number.isSafeInteger(t.id) ? String(t.id) : t.id;
		if (typeof n != "string" || !/^[1-9]\d*$/.test(n)) throw Error("批次编号无效");
		return {
			...t,
			id: n
		};
	}), r = t.next_cursor ?? (t.page == null ? null : Ze(t.page).next_cursor);
	if (r != null && typeof r != "string") throw Error("批次分页响应格式无效");
	return {
		items: n,
		summary: t.summary == null ? {} : Ze(t.summary),
		nextCursor: r || null
	};
}
// src/features/bulk/useBulkList.ts
var $e = [
	"q",
	"operation",
	"state",
	"created_from",
	"created_to"
];
function et(e) {
	let t = {
		tab: "bulk",
		view: "list",
		cursor: e.cursor || ""
	};
	for (let n of $e) t[n] = e[n] || "";
	return t;
}
function tt(e, t) {
	let n = /* @__PURE__ */ new Date(`${e}T00:00:00`), [r, i, a] = e.split("-").map(Number);
	if (!/^\d{4}-\d{2}-\d{2}$/.test(e) || n.getFullYear() !== r || n.getMonth() + 1 !== i || n.getDate() !== a) throw Error("创建日期无效，请调整筛选条件");
	return t && n.setDate(n.getDate() + 1), n.toISOString();
}
function nt(e) {
	let t = new URLSearchParams({ page_size: "20" });
	return e.cursor && t.set("cursor", e.cursor), e.q && t.set("q", e.q), e.operation && t.set("operation_key[]", e.operation), e.state && t.set("control_state[]", e.state), e.created_from && t.set("created_from", tt(e.created_from, !1)), e.created_to && t.set("created_before", tt(e.created_to, !0)), t;
}
function rt(e, t) {
	let n = N(et(e())), r = N(null), i = N([]), o = O(() => i.value.length > 0), s = F(!1), c = F(!1), u = F(""), d = !1, f, p;
	function m() {
		f?.abort(), f = void 0, p = void 0, c.value = !1;
	}
	function h(e) {
		return e.cursor === n.value.cursor && $e.every((t) => e[t] === n.value[t]) ? !1 : (m(), n.value = e, r.value = null, u.value = "", !0);
	}
	function g(i = !1, a) {
		if (d || !s.value || e().view !== "list") return Promise.resolve();
		if (p) return i || (c.value = !0), p;
		let o = new AbortController();
		return f = o, c.value = !i || !r.value, p = (async () => {
			try {
				let e = await t.api.request(`/batches?${nt(n.value)}`, {
					method: "GET",
					signal: o.signal
				});
				if (o.signal.aborted || a && !a()) return;
				let s = r.value, c = Qe(e);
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
		return h(et({
			...n.value,
			...e
		})), t.callbacks.updateNavigation(e), g();
	}
	function v(e) {
		return i.value = [], _({
			...e,
			cursor: ""
		});
	}
	function y() {
		if (!s.value || c.value || !r.value?.nextCursor) return;
		let e = r.value.nextCursor;
		return i.value = [...i.value, n.value.cursor || ""], _({ cursor: e });
	}
	function x() {
		let e = i.value;
		if (s.value && !c.value && e.length) return i.value = e.slice(0, -1), _({ cursor: e[e.length - 1] });
	}
	function S() {
		if (s.value && !c.value && n.value.cursor) return i.value = [], _({ cursor: "" });
	}
	function C(e) {
		s.value = e, e || m();
	}
	return a(e, (e) => {
		e.view === "list" ? h(et(e)) && (i.value = [], s.value && g()) : m();
	}, { deep: !0 }), l(() => {
		d = !0, m();
	}), {
		navigation: b(n),
		items: O(() => r.value?.items ?? []),
		summary: O(() => r.value?.summary ?? {}),
		nextCursor: O(() => r.value?.nextCursor ?? null),
		loading: b(c),
		visible: b(s),
		error: b(u),
		hasPrevious: o,
		stale: O(() => !r.value),
		refresh: g,
		setVisible: C,
		applyFilters: v,
		next: y,
		previous: x,
		first: S,
		resetFilters: () => v({
			q: "",
			operation: "",
			state: "",
			created_from: "",
			created_to: ""
		})
	};
}
// src/features/bulk/BulkList.vue?vue&type=script&setup=true&lang.ts
var it = ["aria-busy"], at = ["data-bulk-stat", "title"], ot = { class: "bl-kpi-value" }, st = ["title"], ct = { key: 0 }, lt = ["title"], ut = ["aria-label"], dt = { class: "ui-list-toolbar bl-toolbar" }, ft = { class: "ui-list-toolbar__main bl-toolbar-main" }, pt = {
	key: 0,
	class: "ui-list-count"
}, mt = { class: "ui-list-toolbar__actions" }, ht = ["disabled"], gt = {
	key: 1,
	class: "ui-list-feedback is-error bl-error",
	role: "alert"
}, _t = ["disabled"], vt = ["disabled"], yt = ["disabled"], bt = { class: "ui-table ui-table--sticky-end bl-table" }, xt = { class: "bl-col-name" }, St = { class: "list-filter-actions" }, Ct = ["disabled"], wt = { class: "list-filter-options" }, Tt = { class: "list-filter-option" }, Et = ["checked"], Dt = [
	"value",
	"checked",
	"onChange",
	"onClick"
], Ot = { class: "list-filter-actions" }, kt = ["disabled"], At = { class: "list-filter-options" }, jt = { class: "list-filter-option" }, Mt = ["checked"], Nt = [
	"value",
	"checked",
	"onChange",
	"onClick"
], Pt = { class: "list-filter-actions" }, Ft = ["disabled"], It = { class: "bl-filter-fields" }, Lt = ["value"], Rt = ["value"], zt = { class: "list-filter-actions" }, Bt = ["disabled"], Vt = ["data-bulk-row"], Ht = { class: "bl-col-name" }, Ut = [
	"disabled",
	"title",
	"onClick"
], Wt = ["title"], Gt = { "data-bulk-progress": "" }, Kt = { class: "bl-progress-copy" }, qt = [
	"value",
	"max",
	"aria-label"
], Jt = {
	key: 1,
	class: "bl-secondary"
}, Yt = { class: "bl-results" }, Xt = ["disabled", "onClick"], Zt = ["disabled", "onClick"], Qt = { class: "bl-date" }, $t = ["disabled", "onClick"], en = /*#__PURE__*/ P(/* @__PURE__ */ t({
	__name: "BulkList",
	props: {
		navigation: {},
		deps: {}
	},
	setup(e, { expose: t }) {
		let n = e, c = rt(() => n.navigation, n.deps), { navigation: l, items: u, summary: f, nextCursor: m, loading: h, visible: y, error: b, hasPrevious: x, stale: T } = c, E = F(null), k = F(""), M = F(), N = {
			plan_check: "查询套餐",
			token_refresh: "刷新 AT",
			password_setup: "补密码",
			twofa_setup: "补 2FA",
			codex_retry: "补 Codex",
			account_completion: "组合补全"
		}, ee = (e) => e === "active" || e === "settling" ? "active" : [
			"paused",
			"cancel_requested",
			"stop_requested"
		].includes(e) ? "warning" : "neutral", P = {
			active: "执行中",
			paused: "已暂停",
			cancel_requested: "取消中",
			stop_requested: "停止中",
			ended: "已结束"
		}, z = {
			...P,
			settling: "汇总中",
			completed: "已完成",
			preparing: "准备中"
		}, te = [
			"success",
			"partial_success",
			"failed",
			"not_executed",
			"cancelled"
		], U = [
			"attention_required",
			"request_unknown",
			"manual_reconcile",
			"unknown",
			"unconfirmed"
		];
		function ne(e) {
			return e && typeof e == "object" && !Array.isArray(e) ? e : {};
		}
		function W(e) {
			return typeof e == "number" && Number.isFinite(e) && e >= 0 ? e : null;
		}
		function re(e, t = "—") {
			return e == null || e === "" ? t : String(e);
		}
		let ie = O(() => u.value.map((e) => {
			let t = ne(e.summary ?? e.counts), r = {};
			for (let [e, n] of Object.entries(t)) W(n) !== null && (r[e] = n);
			let i = W(e.target_count), a = i === 0 || Object.keys(r).length > 0;
			for (let e of U) e in r && (r.failed = (r.failed || 0) + r[e], delete r[e]);
			let o = ne(e.control), s = ne(e.operation), c = o.paused ?? e.is_paused ? "paused" : re(o.state ?? e.control_state ?? e.state, "preparing"), l = re(s.key ?? e.operation_key ?? e.action_key), u = e.id, d = a ? te.reduce((e, t) => e + (r[t] || 0), 0) : null, f = i === null || d === null ? null : i === 0 ? 0 : Math.min(100, Math.round(100 * d / i));
			return {
				id: u,
				name: re(e.name ?? e.title, `批次 #${u}`),
				operation: N[l] || l,
				state: c,
				status: z[c] || c,
				counts: r,
				known: a,
				done: d,
				total: i,
				percent: f,
				createdAt: n.deps.callbacks.formatDateTime(e.created_at)
			};
		})), G = O(() => {
			let e = W(f.value.success_targets), t = W(f.value.partial_success_targets), n = W(f.value.failed_targets), r = W(f.value.attention_targets);
			r !== null && n !== null && (n += r);
			let i = e !== null && t !== null && n !== null ? e + t + n : null;
			return {
				success: e,
				partial: t,
				failed: n,
				total: i
			};
		});
		function K(e, t) {
			return (100 * e / t).toFixed(1);
		}
		let ae = O(() => {
			let e = W(f.value.total_batches), t = W(f.value.paused_batches), n = W(f.value.ended_batches), r = G.value;
			return [
				{
					key: "total_batches",
					label: "批次总数",
					value: e,
					unit: "批",
					tone: "neutral",
					detail: oe.value.length ? "当前筛选" : "全部批次"
				},
				{
					key: "active_batches",
					label: "执行中",
					value: W(f.value.active_batches),
					unit: "批",
					tone: "active",
					detail: t === null ? "" : `已暂停 ${t.toLocaleString("zh-CN")}`
				},
				{
					key: "ended_batches",
					label: "已结束",
					value: n,
					unit: "批",
					tone: "neutral",
					detail: n !== null && e ? `占 ${K(n, e)}%` : ""
				},
				{
					key: "success_targets",
					label: "成功账号",
					value: r.success,
					unit: "个",
					tone: "success",
					detail: r.partial === null ? "" : `部分成功 ${r.partial.toLocaleString("zh-CN")}`
				},
				{
					key: "failed_targets",
					label: "失败账号",
					value: r.failed,
					unit: "个",
					tone: "warning",
					detail: r.failed !== null && r.total ? `占 ${K(r.failed, r.total)}%` : ""
				},
				{
					key: "success_rate",
					label: "成功率",
					value: r.total && r.success !== null ? 100 * r.success / r.total : null,
					unit: "%",
					tone: "success",
					detail: "",
					available: r.total !== null
				}
			].filter((e) => e.value !== null || e.available).map((e) => ({
				...e,
				display: e.value === null ? "—" : e.key === "success_rate" ? e.value.toFixed(1) : e.value.toLocaleString("zh-CN")
			}));
		}), q = O(() => {
			let { success: e, partial: t, failed: n, total: r } = G.value;
			return r ? [
				{
					key: "success",
					label: "成功",
					value: e
				},
				{
					key: "partial",
					label: "部分成功",
					value: t
				},
				{
					key: "failed",
					label: "失败",
					value: n
				}
			].map((e) => ({
				...e,
				width: `${100 * e.value / r}%`
			})) : [];
		}), oe = O(() => {
			let e = l.value;
			return [
				["q", e.q ? `批次：${e.q}` : ""],
				["operation", e.operation ? `操作：${N[e.operation] || e.operation}` : ""],
				["state", e.state ? `状态：${P[e.state] || e.state}` : ""],
				["date", e.created_from || e.created_to ? `创建日期：${e.created_from || "不限"} 至 ${e.created_to || "不限"}` : ""]
			].filter(([, e]) => e).map(([e, t]) => ({
				key: e,
				label: t,
				removeLabel: `移除${t}`
			}));
		});
		a(() => l.value.q, (e) => {
			k.value = e || "";
		}, { immediate: !0 }), a(() => n.navigation.view, () => {
			E.value = null;
		});
		function J(e) {
			e === "date" ? c.applyFilters({
				created_from: "",
				created_to: ""
			}) : c.applyFilters({ [e]: "" });
		}
		function se(e, t) {
			c.applyFilters({ [e]: t });
		}
		function Y(e, t, n) {
			n.detail <= 0 || (se(e, t), E.value = null);
		}
		function ce() {
			c.applyFilters({ q: k.value.trim() }), E.value = null;
		}
		function le(e, t) {
			y.value && !T.value && n.deps.callbacks.navigate("detail", {
				batch_id: e,
				...t ? { result_state: t } : {}
			});
		}
		function ue(e) {
			y.value && !T.value && n.deps.callbacks.navigate("detail", { batch_id: e }, !0);
		}
		function de() {
			let e = window.getSelection();
			return T.value || !(e?.toString() && M.value?.contains(e.anchorNode));
		}
		async function fe(e = !1) {
			de() && await c.refresh(e, de);
		}
		function pe(e) {
			e || (E.value = null), c.setVisible(e);
		}
		return t({
			refresh: fe,
			setVisible: pe
		}), (t, n) => (r(), L("section", {
			class: "ui-list bl-root",
			"aria-label": "批次列表",
			"aria-busy": _(h)
		}, [
			ae.value.length ? (r(), L("div", {
				key: 0,
				class: "bl-kpis",
				style: S({ "--bl-kpi-count": ae.value.length }),
				"aria-label": "当前筛选范围的全部批次统计",
				title: "统计覆盖当前筛选范围的全部批次；同一账号在不同批次分别计数，批次内取账号当前结果。"
			}, [(r(!0), L(v, null, s(ae.value, (e) => (r(), L("div", {
				key: e.key,
				class: I(["bl-kpi", `is-${e.tone}`]),
				"data-bulk-stat": e.key,
				title: e.key === "success_rate" ? "成功率 = 成功 ÷（成功 + 部分成功 + 失败），不含待执行、取消和未执行。" : void 0
			}, [
				w("span", null, j(e.label), 1),
				w("div", ot, [w("strong", { title: e.display }, [R(j(e.display), 1), e.value === null ? p("", !0) : (r(), L("small", ct, j(e.unit), 1))], 8, st), e.detail ? (r(), L("span", {
					key: 0,
					class: "bl-kpi-detail",
					title: e.detail
				}, j(e.detail), 9, lt)) : p("", !0)]),
				e.key === "success_rate" && q.value.length ? (r(), L("span", {
					key: 0,
					class: "bl-kpi-rail",
					role: "img",
					"aria-label": q.value.map((e) => `${e.label} ${e.value}`).join("，")
				}, [(r(!0), L(v, null, s(q.value, (e) => (r(), L("i", {
					key: e.key,
					class: I(`is-${e.key}`),
					style: S({ width: e.width }),
					"aria-hidden": "true"
				}, null, 6))), 128))], 8, ut)) : p("", !0)
			], 10, at))), 128))], 4)) : p("", !0),
			w("div", dt, [w("div", ft, [_(f).total_batches == null ? p("", !0) : (r(), L("span", pt, j(Number(_(f).total_batches).toLocaleString("zh-CN")) + " 批", 1)), d(V, {
				items: oe.value,
				onRemove: J
			}, null, 8, ["items"])]), w("div", mt, [
				oe.value.length ? (r(), L("button", {
					key: 0,
					type: "button",
					class: "ui-link",
					onClick: n[0] ||= (...e) => _(c).resetFilters && _(c).resetFilters(...e)
				}, "清除筛选")) : p("", !0),
				w("button", {
					type: "button",
					class: "ui-button ui-refresh-button",
					disabled: _(h),
					onClick: n[1] ||= (e) => _(c).refresh()
				}, j(_(h) ? "刷新中…" : "刷新"), 9, ht),
				w("button", {
					type: "button",
					class: "ui-button ui-button--primary",
					onClick: n[2] ||= (t) => e.deps.callbacks.navigate("create")
				}, "新建批次")
			])]),
			_(b) ? (r(), L("div", gt, [
				w("span", null, j(_(b)), 1),
				w("button", {
					type: "button",
					class: "ui-link",
					disabled: _(h),
					onClick: n[3] ||= (e) => _(c).refresh()
				}, "重试", 8, _t),
				_(T) && _(l).cursor ? (r(), L("button", {
					key: 0,
					class: "ui-link",
					type: "button",
					disabled: _(h),
					onClick: n[4] ||= (...e) => _(c).first && _(c).first(...e)
				}, " 返回首页", 8, vt)) : p("", !0),
				_(T) && _(x) ? (r(), L("button", {
					key: 1,
					class: "ui-link",
					type: "button",
					disabled: _(h),
					onClick: n[5] ||= (...e) => _(c).previous && _(c).previous(...e)
				}, " 上一页 ", 8, yt)) : p("", !0)
			])) : p("", !0),
			w("div", {
				ref_key: "tableHost",
				ref: M,
				class: "ui-table-scroll bl-table-wrap",
				tabindex: "0",
				role: "region",
				"aria-label": "批次列表内容"
			}, [w("table", bt, [w("thead", null, [w("tr", null, [
				w("th", xt, [d(B, {
					label: "批次名称或编号",
					"trigger-label": "批次",
					active: !!_(l).q,
					summary: _(l).q,
					open: E.value === "q",
					"onUpdate:open": n[8] ||= (e) => E.value = e ? "q" : null
				}, {
					default: i(() => [w("form", {
						class: "bl-filter-fields",
						onSubmit: D(ce, ["prevent"])
					}, [w("label", null, [n[27] ||= R("名称或批次号", -1), o(w("input", {
						"onUpdate:modelValue": n[6] ||= (e) => k.value = e,
						type: "search",
						placeholder: "搜索批次名称或编号",
						autocomplete: "off"
					}, null, 512), [[A, k.value]])]), w("div", St, [w("button", {
						type: "button",
						disabled: !_(l).q && !k.value,
						onClick: n[7] ||= (e) => {
							J("q"), E.value = null;
						}
					}, "清除此列", 8, Ct), n[28] ||= w("button", {
						class: "list-filter-primary",
						type: "submit"
					}, "完成", -1)])], 32)]),
					_: 1
				}, 8, [
					"active",
					"summary",
					"open"
				])]),
				w("th", null, [d(B, {
					label: "操作类型",
					active: !!_(l).operation,
					summary: N[_(l).operation || ""] || _(l).operation,
					open: E.value === "operation",
					"onUpdate:open": n[13] ||= (e) => E.value = e ? "operation" : null
				}, {
					default: i(() => [w("fieldset", wt, [
						n[30] ||= w("legend", { class: "ui-sr-only" }, "操作类型", -1),
						w("label", Tt, [w("input", {
							type: "radio",
							name: "bulk-list-operation",
							value: "",
							checked: !_(l).operation,
							onChange: n[9] ||= (e) => se("operation", ""),
							onClick: n[10] ||= (e) => Y("operation", "", e)
						}, null, 40, Et), n[29] ||= R("全部操作", -1)]),
						(r(), L(v, null, s(N, (e, t) => w("label", {
							class: "list-filter-option",
							key: t
						}, [w("input", {
							type: "radio",
							name: "bulk-list-operation",
							value: t,
							checked: _(l).operation === t,
							onChange: (e) => se("operation", t),
							onClick: (e) => Y("operation", t, e)
						}, null, 40, Dt), R(j(e), 1)])), 64))
					]), w("div", Ot, [w("button", {
						type: "button",
						disabled: !_(l).operation,
						onClick: n[11] ||= (e) => {
							J("operation"), E.value = null;
						}
					}, "清除此列", 8, kt), w("button", {
						type: "button",
						class: "list-filter-primary",
						onClick: n[12] ||= (e) => E.value = null
					}, "完成")])]),
					_: 1
				}, 8, [
					"active",
					"summary",
					"open"
				])]),
				w("th", null, [d(B, {
					label: "状态",
					active: !!_(l).state,
					summary: P[_(l).state || ""] || _(l).state,
					open: E.value === "state",
					"onUpdate:open": n[18] ||= (e) => E.value = e ? "state" : null
				}, {
					default: i(() => [w("fieldset", At, [
						n[32] ||= w("legend", { class: "ui-sr-only" }, "运行状态", -1),
						w("label", jt, [w("input", {
							type: "radio",
							name: "bulk-list-state",
							value: "",
							checked: !_(l).state,
							onChange: n[14] ||= (e) => se("state", ""),
							onClick: n[15] ||= (e) => Y("state", "", e)
						}, null, 40, Mt), n[31] ||= R("全部状态", -1)]),
						(r(), L(v, null, s(P, (e, t) => w("label", {
							class: "list-filter-option",
							key: t
						}, [w("input", {
							type: "radio",
							name: "bulk-list-state",
							value: t,
							checked: _(l).state === t,
							onChange: (e) => se("state", t),
							onClick: (e) => Y("state", t, e)
						}, null, 40, Nt), R(j(e), 1)])), 64))
					]), w("div", Pt, [w("button", {
						type: "button",
						disabled: !_(l).state,
						onClick: n[16] ||= (e) => {
							J("state"), E.value = null;
						}
					}, "清除此列", 8, Ft), w("button", {
						type: "button",
						class: "list-filter-primary",
						onClick: n[17] ||= (e) => E.value = null
					}, "完成")])]),
					_: 1
				}, 8, [
					"active",
					"summary",
					"open"
				])]),
				n[35] ||= w("th", null, "完成进度", -1),
				n[36] ||= w("th", null, "当前结果", -1),
				w("th", null, [d(B, {
					label: "创建时间",
					active: !!(_(l).created_from || _(l).created_to),
					summary: `${_(l).created_from || "不限"} 至 ${_(l).created_to || "不限"}`,
					open: E.value === "date",
					"onUpdate:open": n[25] ||= (e) => E.value = e ? "date" : null
				}, {
					default: i(() => [w("div", It, [
						w("label", null, [n[33] ||= R("开始日期", -1), w("input", {
							type: "date",
							value: _(l).created_from,
							onChange: n[19] ||= (e) => se("created_from", e.target.value),
							onKeydown: n[20] ||= g(D((e) => E.value = null, ["prevent"]), ["enter"])
						}, null, 40, Lt)]),
						w("label", null, [n[34] ||= R("截止日期", -1), w("input", {
							type: "date",
							value: _(l).created_to,
							onChange: n[21] ||= (e) => se("created_to", e.target.value),
							onKeydown: n[22] ||= g(D((e) => E.value = null, ["prevent"]), ["enter"])
						}, null, 40, Rt)]),
						w("div", zt, [w("button", {
							type: "button",
							disabled: !(_(l).created_from || _(l).created_to),
							onClick: n[23] ||= (e) => {
								J("date"), E.value = null;
							}
						}, "清除此列", 8, Bt), w("button", {
							type: "button",
							class: "list-filter-primary",
							onClick: n[24] ||= (e) => E.value = null
						}, "完成")])
					])]),
					_: 1
				}, 8, [
					"active",
					"summary",
					"open"
				])]),
				n[37] ||= w("th", null, "操作", -1)
			])]), w("tbody", null, [(r(!0), L(v, null, s(ie.value, (e) => (r(), L("tr", {
				key: e.id,
				"data-bulk-row": e.id
			}, [
				w("td", Ht, [w("button", {
					type: "button",
					class: "ui-link bl-name",
					"data-bulk-open": "",
					disabled: _(T),
					title: e.name,
					onClick: (t) => le(e.id)
				}, j(e.name), 9, Ut), w("span", {
					class: "bl-secondary",
					title: `批次 #${e.id}`
				}, "#" + j(e.id), 9, Wt)]),
				w("td", null, j(e.operation), 1),
				w("td", null, [w("span", { class: I(["ui-badge bl-status", `ui-badge--${ee(e.state)}`]) }, j(e.status), 3)]),
				w("td", Gt, [e.total !== null && e.done !== null ? (r(), L(v, { key: 0 }, [w("span", Kt, [R(j(e.done) + " / " + j(e.total) + " ", 1), w("span", null, j(e.percent) + "%", 1)]), w("progress", {
					value: e.done,
					max: Math.max(1, e.total),
					"aria-label": `已结束 ${e.done} 个，共 ${e.total} 个`
				}, null, 8, qt)], 64)) : (r(), L("span", Jt, j(e.total === null ? "名单准备中" : "结果待汇总"), 1))]),
				w("td", null, [w("div", Yt, [w("button", {
					type: "button",
					class: "bl-result is-success",
					"data-bulk-result": "success",
					disabled: _(T) || !e.counts.success,
					onClick: (t) => le(e.id, "success")
				}, " 成功 " + j(e.known ? e.counts.success || 0 : "—"), 9, Xt), w("button", {
					type: "button",
					class: "bl-result is-failed",
					"data-bulk-result": "failed",
					disabled: _(T) || !e.counts.failed,
					onClick: (t) => le(e.id, "failed")
				}, " 失败 " + j(e.known ? e.counts.failed || 0 : "—"), 9, Zt)])]),
				w("td", Qt, j(e.createdAt), 1),
				w("td", null, [w("button", {
					type: "button",
					class: "ui-link",
					"data-bulk-report": "",
					disabled: _(T),
					onClick: (t) => ue(e.id)
				}, " 查看报告 ", 8, $t)])
			], 8, Vt))), 128)), ie.value.length ? p("", !0) : (r(), C(H, {
				key: 0,
				colspan: 7,
				loading: _(h),
				error: _(b) ? " " : "",
				"loading-title": "正在加载批次…",
				"error-title": "暂时无法读取批次",
				title: oe.value.length ? "没有匹配的批次" : "还没有批次",
				text: "选择操作和账号范围，即可集中执行与追踪结果。"
			}, {
				default: i(() => [!_(h) && !_(b) ? (r(), L("button", {
					key: 0,
					type: "button",
					class: "ui-button ui-button--primary",
					"data-bulk-create": "",
					onClick: n[26] ||= (t) => e.deps.callbacks.navigate("create")
				}, "新建批次")) : p("", !0)]),
				_: 1
			}, 8, [
				"loading",
				"error",
				"title"
			]))])])], 512),
			_(T) ? p("", !0) : (r(), C(Ye, {
				key: 2,
				"has-previous": _(x),
				"next-cursor": _(m),
				"item-count": _(u).length,
				"has-cursor": !!_(l).cursor,
				busy: _(h),
				label: "批次分页",
				onPrevious: _(c).previous,
				onNext: _(c).next,
				onFirst: _(c).first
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
		], 8, it));
	}
}), [["__scopeId", "data-v-9c1d14cf"]]), tn = class extends Error {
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
function nn(e = fetch) {
	return { async request(t, n = {}) {
		if (!t.startsWith("/") || t.startsWith("//")) throw Error("批量接口路径无效");
		let r = await e("/api/bulk" + t, {
			credentials: "same-origin",
			...n
		}), i = r.headers?.get("content-type");
		if (i && !i.includes("application/json")) throw new tn(r.status === 401 || r.redirected ? "登录已失效，请重新登录后返回。" : "服务返回了非 JSON 响应", r.status);
		let a = await r.json().catch(() => null), o = a && typeof a == "object" && !Array.isArray(a) ? a : {};
		if (!r.ok || o.ok === !1) {
			let e = o.error && typeof o.error == "object" && !Array.isArray(o.error) ? o.error : o, t = (e) => e && typeof e == "object" && !Array.isArray(e) ? e : {};
			throw new tn(String(e.message || (typeof o.error == "string" ? o.error : "") || `请求失败（HTTP ${r.status}）`), r.status, String(e.code || o.code || ""), t(e.details || o.details), typeof e.field == "string" ? e.field : null, t(e.fields || o.fields), typeof o.request_id == "string" ? o.request_id : void 0, typeof e.retryable == "boolean" ? e.retryable : void 0);
		}
		if (typeof a != "object" || !a || Array.isArray(a) || o.ok === !0 && (!o.data || typeof o.data != "object" || Array.isArray(o.data))) throw new tn("服务返回了无效 JSON 响应", r.status);
		return o.data ?? o;
	} };
}
// src/features/bulk/useBulkCreate.ts
var rn = "turb_bulk_draft_v1", an = "turb_bulk_selection_v1", on = (e) => JSON.parse(JSON.stringify(e)), sn = (e) => e && typeof e == "object" && !Array.isArray(e) ? e : {};
function cn(e) {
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
	}, r = F(t()), i = F(null), a = F(null), o = F({}), s = F(null), c = F(!1), u = F(!1), d = F(!1), f = F(""), p = F(""), m = F(""), h = F(0), g = /* @__PURE__ */ new Map(), _ = /* @__PURE__ */ new Set(), v = 0, y = !1, b = !0, x = !1, S = null, C = null, w = null, T = null, E, D = O(() => a.value?.operations || []), k = O(() => D.value.find((e) => e.key === r.value.operation_key)), A = O(() => String(k.value?.effective_settings?.config_revision ?? k.value?.config_revision ?? a.value?.config_revision ?? "")), j = O(() => i.value?.state || i.value?.status || ""), M = O(() => j.value === "preparing"), N = O(() => Number(a.value?.limits?.concurrency_max) || 128), ee = O(() => {
		h.value;
		try {
			return e.intents.pending();
		} catch {
			return null;
		}
	}), P = O(() => ee.value?.length ?? 1), I = O(() => j.value === "ready" ? Number(i.value?.target_count ?? i.value?.total_count) : r.value.source?.kind === "ids" ? r.value.source.ids.length : r.value.source ? null : s.value), L = O(() => {
		let { source: e, query: t } = r.value;
		if (e?.kind === "ids") return `已选 ${e.ids.length} 个账号`;
		if (e?.kind === "batch_targets") return `批次 #${e.batch_id} 的固定名单`;
		let n = [];
		return t.plus_scope !== "all" && n.push(G(t.archived, t.plus_scope)), t.filters.email && n.push(`邮箱含「${t.filters.email}」`), n.join("，") || "按当前筛选";
	}), R = O(() => u.value ? "正在固定账号范围…" : j.value === "ready" ? "账号范围已固定" : I.value === 0 ? "没有匹配账号" : "匹配账号数量"), z = O(() => u.value ? "正在准备本批次，请稍候" : j.value === "ready" ? "将使用这份固定名单创建批次" : I.value === 0 ? "请调整账号筛选条件" : r.value.source?.kind === "batch_targets" ? "创建时沿用原批次固定名单" : r.value.source?.kind === "ids" ? "将使用已选账号创建批次" : s.value == null ? "正在统计，创建时会核对最终数量" : `当前条件匹配 ${s.value} 个账号，将全部执行`), B = O(() => k.value?.availability?.available === !1 ? `当前设置不可用：${k.value.availability.reason || sn(k.value.availability).reason_code || "请检查配置"}。请到配置页调整。` : "");
	function V() {
		try {
			e.storage.setItem(rn, JSON.stringify(r.value));
		} catch {}
	}
	function H() {
		try {
			i.value ? e.storage.setItem(an, JSON.stringify(i.value)) : e.storage.removeItem(an);
		} catch {}
	}
	function te(e) {
		return [e?.request_parameters, e?.parameters].some((e) => Object.keys(e || {}).some((e) => e !== "timezone_offset_min" || r.value.operation_key !== "plan_check"));
	}
	function ne(n) {
		let r = sn(n), i = e.adapter.normalize(sn(r.query)), a = r.source && typeof r.source == "object" ? on(r.source) : null;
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
		let n = ne(e);
		r.value = n.draft;
		let a = sn(t);
		i.value = typeof a.id == "string" ? on(a) : null, (n.limited || te(i.value)) && (i.value = null), V(), H();
	}
	re(n(rn), n(an));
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
	let oe = (e) => sn(e).name === "AbortError";
	function J(e) {
		b = e, e || (clearTimeout(E), _.forEach((e) => e.abort()));
	}
	async function se(t) {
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
	async function Y(e = !1) {
		if (a.value && !e) return;
		let t = await se("/catalog");
		y || (a.value = t, D.value.some((e) => e.key === r.value.operation_key) || (r.value.operation_key = D.value[0]?.key || "", i.value = null, H(), V()));
	}
	async function ce() {
		if (!b || y) return;
		let t = v, n = JSON.stringify(e.adapter.normalize(r.value.query)), i = g.get(n);
		if (i && e.now() - i.at < 3e4) {
			o.value = i.facets, s.value = i.matched;
			return;
		}
		s.value = null;
		let a = await se(`/query-facets?query=${encodeURIComponent(n)}`), c = sn(a.facets || a), l = a.matched == null ? null : Number(a.matched);
		g.set(n, {
			facets: c,
			matched: l,
			at: e.now()
		}), g.size > 10 && g.delete(g.keys().next().value), !y && t === v && n === JSON.stringify(e.adapter.normalize(r.value.query)) && (o.value = c, s.value = l);
	}
	function le() {
		if (clearTimeout(E), !b) return;
		let e = v;
		E = setTimeout(() => {
			ce().catch((t) => {
				!oe(t) && !y && e === v && q(t, "筛选选项更新失败：");
			});
		}, 350);
	}
	function ue() {
		v++, T = null, u.value = !1, i.value = null, H();
	}
	function de(e) {
		ue(), clearTimeout(E), re(on(e), null), s.value = null, K(), x && le();
	}
	function fe(e, t) {
		u.value || (e === "name" ? r.value.name = String(t) : r.value.max_concurrency = Number(t), V());
	}
	function pe(e) {
		u.value || r.value.operation_key === e || (r.value.operation_key = e, ue(), K(), V());
	}
	function X(t) {
		if (u.value) return;
		let n = e.adapter.normalize({
			...t,
			limit: null
		});
		JSON.stringify(n) !== JSON.stringify(r.value.query) && (r.value.query = n, s.value = null, ue(), K(), V(), le());
	}
	function me(e, t) {
		let n = on(r.value.query);
		[
			"q",
			"archived",
			"date_from",
			"date_to",
			"plan"
		].includes(e) ? Object.assign(n, { [e]: t }) : Object.assign(n.filters, { [e]: t }), X(n);
	}
	function he(e) {
		e === "plus_scope" ? X({
			...r.value.query,
			plus_scope: "all"
		}) : e === "date" ? X({
			...r.value.query,
			date_from: "",
			date_to: ""
		}) : me(e, e === "archived" ? "0" : [
			"q",
			"email",
			"id"
		].includes(e) ? "" : []);
	}
	function ge() {
		u.value || (r.value.source = null, r.value.query = e.adapter.normalize(), s.value = null, ue(), K(), V(), le());
	}
	function _e(t, n) {
		return e.callbacks.facetLabel?.(t, n) || n;
	}
	function ve(e) {
		let t = U.find((t) => t.key === e);
		if (!t || t.kind !== "enum") return [];
		let n = a.value?.query_schema?.fields, i = Array.isArray(n) ? n.map(sn).find((t) => t.key === e) : void 0, s = i?.options ?? i?.enum ?? i?.values, c = o.value[e], l = e === "promotion" ? c ?? [] : c ?? (Array.isArray(s) ? s : []), u = e !== "promotion" && c == null && Array.isArray(s), d = e === "promotion" ? { promotion: l.map((e) => {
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
		return W(r.value.query, d, t, _e);
	}
	function ye(e) {
		return ve(e).flatMap((e) => e.options);
	}
	let be = O(() => {
		let e = r.value.query, t = ie(e, _e, o.value);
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
	function xe() {
		let e = k.value?.parameter_schema;
		return e?.timezone_offset_min || sn(e?.properties).timezone_offset_min ? { timezone_offset_min: (/* @__PURE__ */ new Date()).getTimezoneOffset() } : {};
	}
	async function Se() {
		if (!i.value || !b || y) return;
		let e = Z(i.value.id), t = v, n = await se(`/selections/${encodeURIComponent(e)}?page_size=1`);
		y || t !== v || i.value?.id !== e || (i.value = {
			...i.value,
			...n
		}, H());
	}
	async function Ce() {
		if (b && !y) {
			if (S) return S;
			if (!x) return c.value = !0, S = (async () => {
				try {
					if (await Y(), y || !b) return;
					let e = v;
					try {
						await ce();
					} catch (t) {
						if (oe(t)) return;
						e === v && q(t, "筛选选项读取失败：");
					}
					!y && e === v && i.value && await Se(), x = !0;
				} catch (e) {
					!oe(e) && !y && q(e, "读取配置失败：");
				} finally {
					c.value = !1, S = null;
				}
			})(), S;
		}
	}
	async function we(t, n) {
		if (oe(t) || y || n !== v) return;
		T = null, u.value = !1;
		let r = t;
		if (r.code === "selection_consumed" && r.details?.existing_batch_id) K(), m.value = String(r.details.existing_batch_id), e.callbacks.notify(`${ae(t, "创建失败：")}，批次 #${m.value}`);
		else if (["config_revision_changed", "selection_settings_mismatch"].includes(r.code)) {
			i.value = null, H(), f.value = "", p.value = "";
			try {
				await Y(!0);
			} catch (e) {
				q(e, "配置读取失败：");
			}
			!y && n === v && e.callbacks.notify("配置已更新，请重新创建批次。");
		} else r.code === "selection_expired" && (i.value = null, H()), q(t, "创建失败：");
	}
	async function Te() {
		let t = T;
		if (!t || t.epoch !== v || w === v || y || !b) return;
		let n = v;
		w = n;
		try {
			if (j.value === "preparing") return;
			let a = i.value;
			if (!a || j.value !== "ready") throw new tn(a?.error?.message || a?.error_detail?.message || "账号范围准备失败，请重试", 0, a?.error_code || "selection_preparation_failed");
			if (Number(a.target_count ?? a.total_count) <= 0) throw new tn("没有匹配账号，请调整筛选条件", 0, "selection_empty");
			let o = k.value;
			if (!o) throw new tn("没有可用的批量操作", 0, "operation_unavailable");
			let s = {
				name: r.value.name,
				selection_id: Z(a.id),
				selection_revision: a.selection_revision,
				operation: {
					key: o.key,
					version: o.version || 1
				},
				expected_config_revision: a.config_revision || A.value,
				parameters: a.request_parameters || xe(),
				execution: {
					max_concurrency: Number(r.value.max_concurrency),
					start_paused: t.paused
				}
			}, c = await e.intents.submit("create", "/batches", s), l = Z(c.id || c.batch_id);
			if (y || n !== v) {
				e.callbacks.notify(`原批次 #${l} 已创建${t.paused ? "并暂停" : ""}`);
				return;
			}
			i.value = null, H(), T = null, u.value = !1, e.callbacks.notify(b ? t.paused ? "批次已创建并暂停，可在详情继续执行" : "批次已受理，正在后台提交目标" : `原批次 #${l} 已创建${t.paused ? "并暂停" : ""}`), b && e.callbacks.navigate("detail", { batch_id: l });
		} catch (e) {
			await we(e, n);
		} finally {
			h.value++, w === n && (w = null);
		}
	}
	async function Ee(t = !1) {
		if (u.value || d.value || y || !b) return;
		K();
		let n = Number(r.value.max_concurrency);
		if (!Number.isInteger(n) || n < 1 || n > N.value) {
			q(new tn(`本批并发上限需为 1–${N.value} 的整数`, 0, "invalid_concurrency", {}, "max_concurrency"));
			return;
		}
		if (r.value.name.length > 120) {
			q(new tn("批次名称最多 120 个字符", 0, "invalid_name", {}, "name"));
			return;
		}
		if (!k.value) {
			q(new tn("请先读取可用的批量操作", 0, "operation_unavailable"));
			return;
		}
		te(i.value) && (i.value = null, H());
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
					source: on(r.value.source || {
						kind: "query",
						query: e.adapter.normalize({
							...r.value.query,
							limit: null
						})
					}),
					parameters: xe(),
					expected_config_revision: A.value
				}, o = await e.intents.submit("selection", "/selections", n);
				if (y || a !== v) return;
				i.value = {
					...o,
					request_parameters: n.parameters,
					config_revision: n.expected_config_revision
				}, H(), V();
			}
			j.value === "preparing" && await Se(), !y && a === v && await Te();
		} catch (e) {
			await we(e, a);
		} finally {
			h.value++;
		}
	}
	async function De(e = !1) {
		if (y || !b) return;
		if (C?.epoch === v) return C.promise;
		let t = v, n = (async () => {
			let n = !x;
			if (n && await Ce(), !y && b && x && t === v) try {
				e && await Y(!0), n || (i.value ? await Se() : await ce()), t === v && await Te();
			} catch (e) {
				!oe(e) && t === v && (T ? await we(e, t) : q(e, "读取账号范围失败："));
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
	function Oe(n, r) {
		let i = sn(n.source), a = sn(n.operation), o = e.adapter.normalize(i.kind === "query" ? sn(i.query) : {}), s = {
			...t(),
			operation_key: String(a.key || "plan_check"),
			query: o,
			source: i.kind === "query" ? null : i
		};
		ue(), re(s, {
			...r,
			request_parameters: sn(n.parameters),
			config_revision: n.expected_config_revision
		});
	}
	async function ke(t) {
		if (d.value || u.value || y) return;
		d.value = !0, K();
		let n = v;
		try {
			let r = Xe(e.intents, t);
			if (!r) return;
			let a = await e.intents.recover(r);
			if (y || n !== v || !b) {
				e.callbacks.notify(r.path === "/batches" ? `原批次 #${Z(a.id || a.batch_id)} 已创建` : "原请求回执已找回，当前草稿保留。");
				return;
			}
			if (r.path === "/selections") Oe(r.body, a), e.callbacks.navigate("create"), e.callbacks.notify("已找回原账号范围，新批次使用配置页已保存的设置。");
			else if (r.path === "/batches") i.value = null, H(), e.callbacks.navigate("detail", { batch_id: Z(a.id || a.batch_id) });
			else {
				let t = r.path.match(/^\/batches\/(\d+)\//);
				t && e.callbacks.navigate("detail", { batch_id: Z(t[1]) }), e.callbacks.notify("原请求回执已找回。");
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
		pendingCount: P,
		pendingReceipts: ee,
		count: I,
		scopeLabel: L,
		summary: R,
		hint: z,
		availabilityWarning: B,
		chips: be,
		accountFilters: U,
		filterOptionGroups: ve,
		initialize: Ce,
		refresh: De,
		recover: ke,
		restoreSelectionRequest: Oe,
		loadFacets: ce,
		applySeed: de,
		setVisible: J,
		setDraftField: fe,
		setOperation: pe,
		setQueryField: me,
		clearFilter: he,
		clearFilters: ge,
		filterOptions: ye,
		createBatch: Ee,
		clearError: K
	};
}
// src/features/bulk/bulkReportPresentation.ts
var ln = {
	plan_check: "查套餐",
	token_refresh: "刷新 AT",
	password_setup: "补密码",
	twofa_setup: "补 2FA",
	codex_retry: "补 Codex",
	account_completion: "组合补全"
}, Q = (e) => typeof e == "object" && e && !Array.isArray(e) ? e : {}, un = (e) => Array.isArray(e) ? e.map(Q) : [], dn = (e) => ln[String(e)] || String(e || "—");
function fn(e) {
	if (typeof e != "number" && (typeof e != "string" || !e.trim())) return null;
	let t = Number(e);
	return Number.isFinite(t) && t >= 0 ? t : null;
}
var $ = (e) => fn(e) === null ? "—" : Math.floor(Number(e)).toLocaleString("zh-CN");
function pn(e) {
	let t = fn(e);
	if (t === null) return "—";
	if (t < 60) return `${t === 0 ? "0" : t < 1 ? t.toFixed(2) : t.toFixed(1).replace(/\.0$/, "")} 秒`;
	let n = Math.round(t), r = Math.floor(n / 3600), i = Math.floor(n % 3600 / 60), a = n % 60;
	return [
		r ? `${r} 小时` : "",
		i ? `${i} 分` : "",
		a ? `${a} 秒` : ""
	].filter(Boolean).join(" ") || "0 秒";
}
function mn(e) {
	let t = Q(e.view);
	if (t.kind !== "round") return "当前结果 · 每个账号取最近一轮";
	let n = fn(t.round_no);
	return n === null || !Number.isSafeInteger(n) || n < 1 ? "所选轮次 · 固定名单" : n === 1 ? "首轮名单" : `重跑 ${n - 1} · 固定名单`;
}
var hn = {
	free: "Free",
	plus: "Plus",
	pro: "Pro",
	team: "Team",
	business: "Business",
	enterprise: "Enterprise",
	go: "Go",
	unknown: "尚未确认"
}, gn = {
	free_trial: "免费试用",
	half_price: "半价优惠",
	discount: "折扣优惠",
	other_discount: "其他折扣",
	other_promo: "其他优惠"
};
function _n(e, t, n) {
	let r = typeof t == "string" ? t : "";
	return Object.hasOwn(e, r) ? e[r] : r || n;
}
var vn = (e) => _n(hn, e, "尚未确认"), yn = (e) => _n(gn, e, "其他优惠");
function bn(e, t) {
	return `${Math.max(0, Math.min(100, t > 0 ? (fn(e) || 0) / t * 100 : 0))}%`;
}
var xn = {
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
	...gn
})) xn[`account.plus_offer.${e}`] = `优惠 · ${t}`;
for (let [e, t] of Object.entries({
	unchanged: "优惠未变化",
	new_offer: "新增优惠",
	offer_removed: "优惠消失",
	changed: "优惠变化",
	not_comparable: "历史条件不可比较"
})) xn[`account.comparison.${e}`] = t;
for (let [e, t] of Object.entries({
	password: "密码",
	twofa: "2FA",
	codex: "Codex",
	access_token: "AT",
	plan_check: "套餐"
})) xn[`step.${e}.confirmed`] = `${t} · 已完成`, xn[`step.${e}.pending`] = `${t} · 待完成`;
function Sn(e) {
	let t = { ...Q(e) };
	Object.hasOwn(t, "account.token_refresh.unconfirmed") && (t["account.token_refresh.failed"] = (fn(t["account.token_refresh.failed"]) || 0) + (fn(t["account.token_refresh.unconfirmed"]) || 0), delete t["account.token_refresh.unconfirmed"]);
	let n = /* @__PURE__ */ new Map();
	function r(e, t = "", i = 0) {
		if (!(i > 3)) for (let [a, o] of Object.entries(e)) {
			if ([
				"schema",
				"schema_version",
				"version",
				"updated_at"
			].includes(a)) continue;
			let e = _n(xn, a, a), s = t ? `${t} · ${e}` : e;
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
			} else o && typeof o == "object" && r(Q(o), s, i + 1);
		}
	}
	return r(t), [...n.values()];
}
// src/features/bulk/bulkDetailPresentation.ts
var Cn = {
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
}, wn = [
	"attention_required",
	"request_unknown",
	"manual_reconcile",
	"unknown",
	"unconfirmed"
], Tn = (e) => "is-" + (wn.includes(String(e)) ? "failed" : String(e || "preparing")), En = (e) => {
	let t = Tn(e).slice(3);
	return t === "success" ? "success" : t === "failed" ? "danger" : [
		"attention_required",
		"partial_success",
		"paused"
	].includes(t) ? "warning" : [
		"running",
		"active",
		"preparing"
	].includes(t) ? "active" : "neutral";
}, Dn = (e) => Cn[wn.includes(String(e)) ? "failed" : String(e)] || String(e || "—"), On = (e) => String(Q(e?.operation).key || e?.operation_key || e?.action_key || "");
function kn(e) {
	let t = {};
	for (let [n, r] of Object.entries(Q(e))) {
		let e = wn.includes(n) ? "failed" : n;
		t[e] = (t[e] || 0) + (fn(r) || 0);
	}
	return t;
}
var An = (e) => Z(e.canonical_target_id || e.target_id || e.id);
function jn(e) {
	return e == null || e === "" ? null : Z(e);
}
function Mn(e) {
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
		let t = [`查询${Dn(e.query_outcome)}`];
		return e.account_plan_type && t.push(`套餐 ${e.account_plan_type}`), e.confirmed_no_offer ? t.push("本次确认无优惠") : e.plus_offer_kind && e.plus_offer_kind !== "unknown" && t.push(yn(e.plus_offer_kind)), e.comparison && e.comparison !== "not_comparable" && t.push({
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
function Nn(e) {
	let t = Q(e.result), n = Q(t.result || e.result_summary || t), r = Q(e.reason || t.reason || e.error || e.error_info), i = Q(e.display_snapshot || e.display), a = Q(e.execution), o = un(e.owned_runs)[0] || {}, s = An(e), c = jn(e.account_id || i.account_id || i.id || e.entity_id) || s, l = String(i.email || e.email || `账号 #${c}`), u = String(n.summary || n.message || e.result_label || e.summary_text || Mn(n) || "等待本轮结果"), d = String(r.summary || r.cause_summary || r.label || r.message || e.reason_label || e.reason_code || r.code || ""), f = [r.summary || r.cause_summary || r.message || e.error_message || d, r.display_code || r.code || e.reason_code].filter(Boolean).join("\n"), p = String(e.stage_label || e.current_stage_label || e.stage || "").trim(), m = Object.entries(Q(n.capabilities)).map(([e, t]) => `${dn(e)}：${Dn(Q(t).state || Q(t).status)}`).join("\n"), h = e.state || e.outcome || e.status;
	return {
		id: s,
		accountId: c,
		account: l,
		summary: u,
		summaryShort: Pn(n, h, u),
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
		state: Dn(h),
		stateKey: h,
		taskId: jn(e.task_id || e.owned_task_id || a.task_id || o.task_id),
		runId: jn(e.owned_run_id || e.run_id || a.run_id || o.run_id),
		blockerTaskId: jn(e.blocker_task_id)
	};
}
function Pn(e, t, n) {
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
	let r = Dn(t);
	return [...r].length <= 10 && r !== "—" ? r : "结果见详情";
}
// src/features/bulk/BulkReceiptRecovery.vue?vue&type=script&setup=true&lang.ts
var Fn = {
	key: 0,
	class: "bulk-notice bulk-recovery",
	"data-bulk-recovery": ""
}, In = { role: "status" }, Ln = ["value", "disabled"], Rn = ["value"], zn = ["disabled"], Bn = { key: 1 }, Vn = /*#__PURE__*/ P(/* @__PURE__ */ t({
	__name: "BulkReceiptRecovery",
	props: {
		pending: {},
		disabled: { type: Boolean },
		recovering: { type: Boolean }
	},
	emits: ["recover"],
	setup(e, { emit: t }) {
		let n = e, i = t, a = F(""), o = O(() => n.pending?.find((e) => e.storageKey === a.value) ?? n.pending?.[0]), c = O(() => {
			let e = o.value?.body, t = Q(e?.selection).target_ids ?? Q(e?.source).ids;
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
			let n = Q(t.source), r = Q(t.selection);
			if (e === "/batches") return [
				"创建批次",
				t.name,
				t.selection_id && `名单 #${t.selection_id}`
			].filter(Boolean).join(" · ");
			if (e === "/selections") {
				let e = Array.isArray(n.ids) ? u(n.ids) : n.batch_id ? `批次 #${n.batch_id}` : "按筛选条件";
				return `固定名单 · ${dn(Q(t.operation).key)} · ${e}`;
			}
			let i = e.match(/^\/batches\/(\d+)\/(control|rounds)$/);
			if (!i) return e;
			let a = n.round_id ?? Q(t.scope).round_id, o = [`批次 #${i[1]}`, a && `轮次 #${a}`];
			if (i[2] === "control") return [...o, l[String(t.action)] || t.action].filter(Boolean).join(" · ");
			let s = Array.isArray(r.target_ids) ? u(r.target_ids) : "", c = Array.isArray(r.states) ? r.states.map(Dn).join("、") : "", d = Array.isArray(r.reason_codes) ? r.reason_codes.join("、") : "";
			return [
				...o,
				"重跑",
				s,
				c,
				d
			].filter(Boolean).join(" · ");
		}
		return (t, n) => e.pending === null || e.pending.length ? (r(), L("div", Fn, [
			w("span", In, j(e.pending === null ? "暂时无法读取待找回的请求。" : `有 ${e.pending.length} 个请求未收到回执，草稿已保留。`), 1),
			e.pending && e.pending.length > 1 ? (r(), L("select", {
				key: 0,
				"aria-label": "待找回的请求",
				value: o.value?.storageKey,
				disabled: e.disabled,
				onChange: n[0] ||= (e) => a.value = e.target.value
			}, [(r(!0), L(v, null, s(e.pending, (e, t) => (r(), L("option", {
				key: e.storageKey,
				value: e.storageKey
			}, j(t + 1) + ". " + j(d(e)), 9, Rn))), 128))], 40, Ln)) : p("", !0),
			w("button", {
				type: "button",
				class: "jobs-tb-btn",
				disabled: e.disabled,
				onClick: n[1] ||= (e) => i("recover", o.value)
			}, j(e.recovering ? "正在找回…" : "找回原请求"), 9, zn),
			e.pending && e.pending.length > 1 && c.value.length > 3 ? (r(), L("details", Bn, [w("summary", null, "查看所选请求的完整名单（" + j(c.value.length) + " 个）", 1), w("p", null, j(c.value.map((e) => `#${e}`).join("、")), 1)])) : p("", !0)
		])) : p("", !0);
	}
}), [["__scopeId", "data-v-dbf3d4c9"]]), Hn = {
	key: 0,
	class: "bulk-empty",
	role: "status"
}, Un = ["aria-busy"], Wn = { class: "bulk-create-main" }, Gn = { class: "bulk-card bulk-create-card" }, Kn = { class: "bulk-step-head" }, qn = {
	class: "bulk-operation-grid",
	role: "radiogroup",
	"aria-label": "批量操作"
}, Jn = ["title"], Yn = [
	"value",
	"checked",
	"disabled",
	"onChange"
], Xn = {
	viewBox: "0 0 24 24",
	fill: "none",
	stroke: "currentColor",
	"stroke-width": "1.6",
	"stroke-linecap": "round",
	"stroke-linejoin": "round",
	"aria-hidden": "true"
}, Zn = ["d"], Qn = { class: "bulk-card bulk-create-card" }, $n = {
	key: 0,
	class: "bulk-error bulk-operation-warning",
	"data-bulk-operation-warning": ""
}, er = { class: "bulk-batch-fields" }, tr = { class: "bulk-field bulk-name-field" }, nr = [
	"value",
	"disabled",
	"aria-invalid",
	"aria-describedby"
], rr = { class: "bulk-field" }, ir = [
	"max",
	"value",
	"disabled",
	"aria-invalid",
	"aria-describedby"
], ar = {
	class: "bulk-card bulk-create-card",
	"data-bulk-account-scope": ""
}, or = { class: "bulk-step-head" }, sr = ["disabled"], cr = {
	key: 0,
	class: "bulk-source-banner"
}, lr = ["disabled"], ur = { "data-bulk-filters": "" }, dr = { class: "bulk-query-top" }, fr = { class: "bulk-field bulk-query-search" }, pr = ["value", "disabled"], mr = ["open"], hr = { class: "bulk-filter-popover-panel" }, gr = { class: "bulk-filter-popover-heading" }, _r = { class: "bulk-field" }, vr = ["value", "disabled"], yr = { class: "bulk-field" }, br = ["value", "disabled"], xr = ["open"], Sr = { class: "bulk-filter-popover-panel" }, Cr = { class: "bulk-filter-popover-heading" }, wr = { class: "bulk-field" }, Tr = ["value", "disabled"], Er = { class: "bulk-field" }, Dr = ["value", "disabled"], Or = {
	class: "bulk-column-filters",
	"aria-label": "账号列筛选"
}, kr = ["data-filter-field", "open"], Ar = ["onClick"], jr = {
	key: 0,
	"data-filter-count": ""
}, Mr = { class: "bulk-filter-popover-panel" }, Nr = { class: "bulk-filter-popover-heading" }, Pr = ["aria-label"], Fr = {
	key: 0,
	class: "bulk-field"
}, Ir = [
	"data-query-filter",
	"value",
	"disabled",
	"onInput"
], Lr = {
	key: 1,
	class: "bulk-filter-options"
}, Rr = {
	key: 0,
	class: "bulk-filter-group-title"
}, zr = [
	"data-query-filter",
	"value",
	"checked",
	"disabled",
	"onChange"
], Br = { key: 0 }, Vr = {
	key: 0,
	class: "bulk-muted"
}, Hr = {
	class: "bulk-query-chips",
	"data-query-chips": "",
	"aria-label": "已选账号条件"
}, Ur = [
	"data-clear-query",
	"aria-label",
	"disabled",
	"onClick"
], Wr = {
	key: 0,
	class: "bulk-filter-empty"
}, Gr = { class: "bulk-card bulk-create-side" }, Kr = { class: "bulk-side-sticky" }, qr = { class: "bulk-side-heading" }, Jr = { "data-bulk-create-summary": "" }, Yr = {
	class: "bulk-side-big",
	"data-bulk-side-count": "",
	role: "status",
	"aria-live": "polite",
	"aria-atomic": "true"
}, Xr = {
	class: "bulk-side-hint",
	"data-bulk-create-hint": ""
}, Zr = { class: "bulk-side-meta" }, Qr = { "data-bulk-side-operation": "" }, $r = { "data-bulk-side-scope": "" }, ei = { "data-bulk-side-concurrency": "" }, ti = {
	key: 0,
	class: "bulk-side-warning",
	"data-bulk-side-warning": ""
}, ni = {
	key: 1,
	id: "bulkCreateError",
	class: "bulk-error",
	"data-bulk-action-error": "",
	role: "alert"
}, ri = { class: "bulk-side-actions" }, ii = ["disabled"], ai = ["disabled"], oi = /*#__PURE__*/ P(/* @__PURE__ */ t({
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
		let i = t, l = cn(i.deps), { draft: u, loading: f, creating: m, recovering: h, error: y, errorField: b, existingBatchId: x, operations: S, operation: C, concurrencyMax: T, pendingReceipts: E, count: k, scopeLabel: A, summary: M, hint: N, availabilityWarning: P, chips: z, needsRefresh: B } = l, V = F(), H = F(""), U = O(() => m.value || h.value), W = l.accountFilters.filter((e) => !["email", "date"].includes(e.key)), re = {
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
		}), (e, n) => _(f) && !_(S).length ? (r(), L("div", Hn, "正在读取操作和筛选配置…")) : (r(), L("form", {
			key: 1,
			ref_key: "form",
			ref: V,
			"data-bulk-create-form": "",
			class: "bulk-create-form",
			novalidate: "",
			"aria-busy": U.value,
			onSubmit: n[17] ||= D((e) => _(l).createBatch(), ["prevent"]),
			onKeydown: n[18] ||= g((e) => ae(e), ["esc"])
		}, [w("div", Wn, [
			w("section", Gn, [w("div", Kn, [
				n[19] ||= w("span", { class: "bulk-step-no" }, "1", -1),
				n[20] ||= w("div", null, [w("h3", null, "选择操作"), w("p", { class: "bulk-section-note" }, "本次要对账号做什么")], -1),
				w("button", {
					type: "button",
					class: "bulk-link",
					"data-bulk-action": "list",
					onClick: n[0] ||= (e) => t.deps.callbacks.navigate("list")
				}, "← 返回批次列表")
			]), w("div", qn, [(r(!0), L(v, null, s(_(S), (e) => (r(), L("label", {
				key: e.key,
				class: "bulk-operation",
				title: e.availability?.available === !1 ? e.availability.reason || "当前不可用" : ""
			}, [
				w("input", {
					type: "radio",
					name: "operation_key",
					value: e.key,
					checked: _(u).operation_key === e.key,
					disabled: U.value,
					required: "",
					onChange: (t) => _(l).setOperation(e.key)
				}, null, 40, Yn),
				(r(), L("svg", Xn, [w("path", { d: ie[e.key] || ie.account_completion }, null, 8, Zn)])),
				w("span", null, [w("strong", null, j(e.label || e.key), 1), w("small", null, j(re[e.key] || "批量账号操作"), 1)]),
				n[21] ||= w("span", {
					class: "bulk-operation-check",
					"aria-hidden": "true"
				}, "✓", -1)
			], 8, Jn))), 128))])]),
			w("section", Qn, [
				n[24] ||= w("div", { class: "bulk-step-head" }, [w("span", { class: "bulk-step-no" }, "2"), w("div", null, [w("h3", null, "批次设置")])], -1),
				_(P) ? (r(), L("p", $n, j(_(P)), 1)) : p("", !0),
				w("div", er, [w("label", tr, [n[22] ||= R("批次名称", -1), w("input", {
					name: "name",
					maxlength: "120",
					value: _(u).name,
					placeholder: "留空自动命名",
					disabled: U.value,
					"aria-invalid": _(b) === "name" || void 0,
					"aria-describedby": _(b) === "name" ? "bulkCreateError" : void 0,
					onInput: n[1] ||= (e) => _(l).setDraftField("name", G(e))
				}, null, 40, nr)]), w("label", rr, [n[23] ||= R("本批并发上限", -1), w("input", {
					name: "max_concurrency",
					type: "number",
					min: "1",
					max: _(T),
					step: "1",
					value: _(u).max_concurrency,
					required: "",
					disabled: U.value,
					"aria-invalid": _(b) === "max_concurrency" || void 0,
					"aria-describedby": _(b) === "max_concurrency" ? "bulkCreateError" : void 0,
					onInput: n[2] ||= (e) => _(l).setDraftField("max_concurrency", G(e))
				}, null, 40, ir)])])
			]),
			w("section", ar, [
				w("div", or, [
					n[25] ||= w("span", { class: "bulk-step-no" }, "3", -1),
					n[26] ||= w("div", null, [w("h3", null, "账号范围"), w("p", { class: "bulk-section-note" }, "与账号列表使用同一套筛选")], -1),
					w("button", {
						type: "button",
						class: "bulk-link",
						"data-bulk-action": "clear-filters",
						disabled: U.value,
						onClick: n[3] ||= (...e) => _(l).clearFilters && _(l).clearFilters(...e)
					}, "清空条件", 8, sr)
				]),
				_(u).source ? (r(), L("div", cr, [w("span", null, j(_(u).source.kind === "ids" ? "使用已选账号" : `沿用批次 #${_(u).source.batch_id} 的账号名单`), 1), w("button", {
					type: "button",
					class: "bulk-link",
					"data-bulk-action": "use-query",
					disabled: U.value,
					onClick: n[4] ||= (...e) => _(l).clearFilters && _(l).clearFilters(...e)
				}, "改为按条件筛选", 8, lr)])) : p("", !0),
				o(w("div", ur, [
					w("div", dr, [
						w("label", fr, [n[27] ||= w("span", { class: "bulk-sr-only" }, "邮箱或姓名", -1), w("input", {
							"data-query": "email",
							type: "search",
							value: _(u).query.filters.email,
							autocomplete: "off",
							placeholder: "搜索邮箱或姓名",
							disabled: U.value,
							onInput: n[5] ||= (e) => _(l).setQueryField("email", G(e))
						}, null, 40, pr)]),
						w("details", {
							class: "bulk-filter-popover",
							"data-filter-dates": "",
							open: H.value === "date",
							onFocusout: oe
						}, [w("summary", { onClick: n[6] ||= D((e) => q("date", e), ["prevent"]) }, [...n[28] ||= [R("创建日期", -1), w("svg", {
							viewBox: "0 0 16 16",
							"aria-hidden": "true"
						}, [w("path", { d: "m4 6 4 4 4-4" })], -1)]]), w("div", hr, [
							w("div", gr, [n[29] ||= w("strong", null, "创建日期", -1), w("button", {
								type: "button",
								"aria-label": "关闭创建日期筛选",
								onClick: n[7] ||= (e) => ae(e)
							}, "完成")]),
							w("label", _r, [n[30] ||= R("创建日期从", -1), w("input", {
								"data-query": "date_from",
								type: "date",
								value: _(u).query.date_from,
								disabled: U.value,
								onInput: n[8] ||= (e) => _(l).setQueryField("date_from", G(e))
							}, null, 40, vr)]),
							w("label", yr, [n[31] ||= R("创建日期至（含当天）", -1), w("input", {
								"data-query": "date_to",
								type: "date",
								value: _(u).query.date_to,
								disabled: U.value,
								onInput: n[9] ||= (e) => _(l).setQueryField("date_to", G(e))
							}, null, 40, br)])
						])], 40, mr),
						w("details", {
							class: "bulk-filter-popover",
							open: H.value === "more",
							onFocusout: oe
						}, [w("summary", { onClick: n[10] ||= D((e) => q("more", e), ["prevent"]) }, [...n[32] ||= [R("更多查询", -1), w("svg", {
							viewBox: "0 0 16 16",
							"aria-hidden": "true"
						}, [w("path", { d: "m4 6 4 4 4-4" })], -1)]]), w("div", Sr, [
							w("div", Cr, [n[33] ||= w("strong", null, "更多查询", -1), w("button", {
								type: "button",
								"aria-label": "关闭更多查询筛选",
								onClick: n[11] ||= (e) => ae(e)
							}, "完成")]),
							w("label", wr, [n[34] ||= R("高级搜索", -1), w("input", {
								"data-query": "q",
								type: "search",
								value: _(u).query.q,
								placeholder: "如：协议 jp",
								autocomplete: "off",
								disabled: U.value,
								onInput: n[12] ||= (e) => _(l).setQueryField("q", G(e))
							}, null, 40, Tr)]),
							w("label", Er, [n[36] ||= R("归档范围", -1), w("select", {
								"data-query": "archived",
								value: _(u).query.archived,
								disabled: U.value,
								onChange: n[13] ||= (e) => _(l).setQueryField("archived", G(e))
							}, [...n[35] ||= [
								w("option", { value: "0" }, "未归档", -1),
								w("option", { value: "only" }, "仅归档", -1),
								w("option", { value: "all" }, "全部", -1)
							]], 40, Dr)])
						])], 40, xr)
					]),
					w("div", Or, [(r(!0), L(v, null, s(_(W), (e) => (r(), L("details", {
						key: e.key,
						class: I(["bulk-filter-popover", { "has-value": e.kind === "text" ? !!_(ne)(_(u).query, e.key) : !!_(te)(_(u).query, e.key).length }]),
						"data-filter-field": e.key,
						open: H.value === e.key,
						onFocusout: oe
					}, [w("summary", { onClick: D((t) => q(e.key, t), ["prevent"]) }, [
						R(j(e.label), 1),
						e.kind === "enum" && _(te)(_(u).query, e.key).length ? (r(), L("span", jr, j(_(te)(_(u).query, e.key).length), 1)) : p("", !0),
						n[37] ||= w("svg", {
							viewBox: "0 0 16 16",
							"aria-hidden": "true"
						}, [w("path", { d: "m4 6 4 4 4-4" })], -1)
					], 8, Ar), w("div", Mr, [w("div", Nr, [w("strong", null, j(e.label), 1), w("button", {
						type: "button",
						"aria-label": `关闭${e.label}筛选`,
						onClick: n[14] ||= (e) => ae(e)
					}, "完成", 8, Pr)]), e.kind === "text" ? (r(), L("label", Fr, [R(j(e.label), 1), w("input", {
						"data-query-filter": e.key,
						value: _(ne)(_(u).query, e.key),
						inputmode: "numeric",
						placeholder: "输入账号 ID",
						disabled: U.value,
						onInput: (t) => _(l).setQueryField(e.key, G(t))
					}, null, 40, Ir)])) : (r(), L("div", Lr, [(r(!0), L(v, null, s(_(l).filterOptionGroups(e.key), (t) => (r(), L(v, { key: t.key }, [t.label ? (r(), L("p", Rr, j(t.label), 1)) : p("", !0), (r(!0), L(v, null, s(t.options, (t) => (r(), L("label", { key: t.value }, [
						w("input", {
							type: "checkbox",
							"data-query-filter": e.key,
							value: t.value,
							checked: _(te)(_(u).query, e.key).includes(t.value),
							disabled: U.value,
							onChange: (n) => K(e.key, t.value, n.target.checked)
						}, null, 40, zr),
						w("span", null, j(t.label), 1),
						e.key === "promotion" && t.count !== null && t.count !== void 0 ? (r(), L("small", Br, j(t.count), 1)) : p("", !0)
					]))), 128))], 64))), 128)), _(l).filterOptions(e.key).length ? p("", !0) : (r(), L("span", Vr, "暂无可用选项"))]))])], 42, kr))), 128))]),
					w("div", Hr, [(r(!0), L(v, null, s(_(z), (e) => (r(), L("button", {
						key: e.key,
						type: "button",
						class: "bulk-filter-chip",
						"data-clear-query": e.key,
						"aria-label": e.removeLabel,
						disabled: U.value,
						onClick: (t) => _(l).clearFilter(e.key)
					}, [R(j(e.label), 1), n[38] ||= w("span", { "aria-hidden": "true" }, "×", -1)], 8, Ur))), 128)), _(z).length ? p("", !0) : (r(), L("span", Wr, "全部未归档账号"))])
				], 512), [[ee, !_(u).source]])
			])
		]), w("aside", Gr, [w("div", Kr, [
			w("div", qr, [w("div", null, [n[39] ||= w("span", { class: "bulk-side-kicker" }, "执行摘要", -1), w("strong", Jr, j(_(M)), 1)])]),
			w("div", Yr, j(_(k) == null ? _(u).source ? "创建时确认" : "匹配中" : `${_(k)} 个`), 1),
			w("p", Xr, j(_(N)), 1),
			w("dl", Zr, [
				w("div", null, [n[40] ||= w("dt", null, "操作", -1), w("dd", Qr, j(_(C)?.label || _(u).operation_key), 1)]),
				w("div", null, [n[41] ||= w("dt", null, "范围", -1), w("dd", $r, j(_(A)), 1)]),
				w("div", null, [n[42] ||= w("dt", null, "本批并发", -1), w("dd", ei, j(_(u).max_concurrency), 1)])
			]),
			_(k) != null && _(k) >= 200 ? (r(), L("p", ti, "本批将处理 " + j(_(k)) + " 个账号。", 1)) : p("", !0),
			_(y) ? (r(), L("p", ni, j(_(y)), 1)) : p("", !0),
			_(x) ? (r(), L("button", {
				key: 2,
				type: "button",
				class: "bulk-link",
				onClick: n[15] ||= (e) => t.deps.callbacks.navigate("detail", { batch_id: _(x) })
			}, "查看批次 #" + j(_(x)), 1)) : p("", !0),
			d(Vn, {
				pending: _(E),
				disabled: U.value,
				recovering: _(h),
				onRecover: _(l).recover
			}, null, 8, [
				"pending",
				"disabled",
				"recovering",
				"onRecover"
			]),
			w("div", ri, [w("button", {
				type: "submit",
				class: "jobs-tb-btn jobs-tb-btn--primary",
				"data-bulk-submit": "",
				disabled: U.value || _(k) === 0 || !_(S).length
			}, j(_(m) ? "正在创建批次…" : "创建并执行"), 9, ii), w("button", {
				type: "button",
				class: "jobs-tb-btn",
				"data-bulk-action": "create-paused",
				disabled: U.value || _(k) === 0 || !_(S).length,
				onClick: n[16] ||= (e) => _(l).createBatch(!0)
			}, j(_(m) ? "正在创建批次…" : "创建并暂停"), 9, ai)]),
			n[43] ||= w("p", { class: "bulk-side-foot" }, "提交时固定账号范围，暂停后可继续原批次", -1)
		])])], 40, Un));
	}
}), [["__scopeId", "data-v-0233587d"]]), si = [
	"failed",
	"partial_success",
	"not_executed",
	"cancelled"
];
function ci(e, t, n = e().view === "detail") {
	let r = F({ ...e() }), i = F(n), o = N(null), s = N(null), c = N(null), u = N([]), d = F(null), f = F(/* @__PURE__ */ new Set()), p = F([]), m = F(null), h = F(!1), g = F(!1), _ = F(!1), v = F(!1), y = F(!1), b = F(!1), x = F(""), S = F(""), C = F(""), w = N(null), T = !1, E = 0, D = !1, k, A = null, j = "", M = null, ee = "", P = null, I = "", L = /* @__PURE__ */ new Map(), R = () => `${r.value.batch_id || ""}:${r.value.round_id || ""}`, z = () => `${R()}:${r.value.result_state || ""}`, B = () => `${z()}:${r.value.cursor || ""}`;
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
		e.includes("detail") && (A = null, j = ""), e.includes("targets") && (M = null, ee = ""), e.includes("report") && (P = null, I = "");
	}
	function U() {
		let e = new URLSearchParams({ view: r.value.round_id ? "round" : "current" });
		return r.value.round_id && e.set("round_id", Z(r.value.round_id)), e;
	}
	function ne(e = "") {
		return `/batches/${Z(r.value.batch_id)}${e}`;
	}
	function W(e) {
		return e instanceof Error ? e.message : String(e);
	}
	function re(e) {
		let t = new Map(u.value.map((e) => [Z(e.id), e]));
		if (Array.isArray(e)) for (let n of e) {
			let e = Q(n);
			t.set(Z(e.id), e);
		}
		u.value = [...t.values()].sort((e, t) => Number(t.round_no) - Number(e.round_no));
	}
	let ie = O(() => kn(o.value?.summary || o.value?.counts)), G = O(() => Q(o.value?.control)), K = O(() => G.value.revision ?? o.value?.control_revision), ae = O(() => ["ended", "completed"].includes(String(G.value.state || o.value?.control_state))), q = O(() => !!(G.value.paused || o.value?.is_paused)), oe = O(() => p.value.length > 0), J = O(() => s.value?.page?.has_more && s.value.page.next_cursor || null), se = O(() => i.value && r.value.view === "detail" && (!ae.value || !!m.value || !!G.value.pending)), Y = O(() => Object.hasOwn(ln, On(o.value)));
	function ce(e) {
		return !o.value || b.value || w.value || ae.value || G.value.pending ? !0 : e === "pause" ? q.value : e === "resume" ? !q.value : Q(o.value.capabilities || Q(o.value.operation).capabilities)[e] === !1;
	}
	function le(e = !1) {
		if (!i.value || r.value.view !== "detail") return Promise.resolve();
		let n = B();
		if (M && ee === n) return e || (_.value = !0), M;
		let a = V("targets");
		_.value = !e || !s.value, e || (S.value = "");
		let o = (async () => {
			try {
				let e = U();
				e.set("page_size", "50"), r.value.cursor && e.set("cursor", r.value.cursor), r.value.result_state && e.set("state[]", r.value.result_state);
				let n = await t.api.request(`${ne("/targets")}?${e}`, { signal: a.controller.signal });
				if (H("targets", a)) {
					S.value = "";
					for (let e of n.items) An(e);
					s.value = n;
				}
			} catch (e) {
				H("targets", a) && (S.value = W(e));
			} finally {
				H("targets", a) && (_.value = !1);
			}
		})();
		return M = o, ee = n, o.finally(() => {
			M === o && (M = null, ee = "");
		});
	}
	function ue(e = !1, n = !e && !!c.value) {
		if (!i.value || r.value.view !== "detail" || !h.value || !Y.value) return Promise.resolve();
		let a = R();
		if (P && I === a) return n || (v.value = !0), P;
		let s = ae.value || Q(o.value?.selected_round).state === "completed", l = s && c.value?.phase === "completed" && c.value.summary_revision === o.value?.summary_revision && k === K.value;
		if (!e && (l || !s && (c.value || C.value) && t.now() - E < 1e4)) return Promise.resolve();
		let u = V("report"), d = K.value, f = o.value?.summary_revision;
		v.value = !n || !c.value;
		let p = !1, m, g;
		return m = (async () => {
			try {
				let e = await t.api.request(`${ne("/report")}?${U()}`, { signal: u.controller.signal });
				if (!H("report", u)) return;
				c.value = e, C.value = "", k = d, p = (ae.value || Q(o.value?.selected_round).state === "completed") && (f !== o.value?.summary_revision || d !== K.value);
			} catch (e) {
				H("report", u) && (C.value = W(e));
			} finally {
				H("report", u) && (v.value = !1, E = t.now());
			}
			p && (P === g && (P = null, I = ""), ue(!1, !0));
		})(), g = m.finally(() => {
			P === g && (P = null, I = "");
		}), P = g, I = a, g;
	}
	function de() {
		return !i.value || r.value.view !== "detail" || !Y.value ? Promise.resolve() : (h.value = !0, ue(!!C.value));
	}
	function fe() {
		h.value = !1, te("report"), v.value = !1;
	}
	function pe(e = !1) {
		if (T || !i.value || r.value.view !== "detail" || !r.value.batch_id) return Promise.resolve();
		let t = e || !o.value;
		if (A && j === R()) return t && (g.value = !0), A;
		j = R();
		let n = X(e).finally(() => {
			A === n && (A = null, j = "");
		});
		return A = n, n;
	}
	async function X(e = !1) {
		if (T || !i.value || r.value.view !== "detail" || !r.value.batch_id) return;
		let n = e || !o.value, a = V("detail");
		g.value = n, e && (x.value = "");
		try {
			let n = await t.api.request(`${ne()}?${U()}`, { signal: a.controller.signal });
			if (!H("detail", a)) return;
			x.value = "";
			let r = o.value?.summary_revision;
			if (o.value = n, re(n.rounds_head), n.selected_round && re([n.selected_round]), D || (d.value = typeof n.rounds_next_cursor == "string" ? n.rounds_next_cursor : null), m.value) {
				let e = u.value.find((e) => e.id === m.value);
				if (e && e.state !== "preparing") {
					if (m.value = null, e.state === "failed") {
						let n = e.preparation_error_code;
						t.callbacks.notify(`重跑名单准备失败${n ? `（${n}）` : ""}。`);
					} else e.completion_reason === "cancelled_before_freeze" ? t.callbacks.notify("重跑准备已取消，当前结果归属不变。") : t.callbacks.notify("重跑名单已固定，可以切换查看新轮次。");
				}
			}
			ue(e, !e && !!c.value), (e || !s.value || r !== n.summary_revision) && await le(!e);
		} catch (e) {
			H("detail", a) && (x.value = W(e));
		} finally {
			H("detail", a) && (g.value = !1);
		}
	}
	async function me() {
		if (!i.value || r.value.view !== "detail" || !d.value || y.value) return;
		let e = V("rounds");
		y.value = !0;
		try {
			let n = new URLSearchParams({
				page_size: "20",
				cursor: d.value
			}), r = await t.api.request(`${ne("/rounds")}?${n}`, { signal: e.controller.signal });
			H("rounds", e) && (re(r.items), d.value = r.page.has_more && r.page.next_cursor || null, D = !0);
		} catch (n) {
			if (H("rounds", e)) {
				let e = W(n);
				t.callbacks.notify(/失败|错误/.test(e) ? e : `加载更多轮次失败：${e}`);
			}
		} finally {
			H("rounds", e) && (y.value = !1);
		}
	}
	function he(e, n = !1) {
		n || (p.value = []), r.value = {
			...r.value,
			...e
		}, t.callbacks.updateNavigation(e);
	}
	async function ge() {
		J.value && !_.value && (p.value.push(r.value.cursor || ""), he({ cursor: J.value }, !0));
	}
	async function _e() {
		oe.value && !_.value && he({ cursor: p.value.pop() || "" }, !0);
	}
	async function ve() {
		he({ cursor: "" });
	}
	async function ye(e) {
		he({
			result_state: e,
			cursor: ""
		});
	}
	async function be(e) {
		he({
			round_id: e === "current" ? "" : Z(e),
			cursor: ""
		});
	}
	function xe(e, t) {
		let n = new Set(f.value);
		t ? n.add(Z(e)) : n.delete(e), f.value = n;
	}
	function Se(e) {
		for (let t of s.value?.items || []) xe(An(t), e);
	}
	function Ce() {
		f.value = /* @__PURE__ */ new Set();
	}
	function we(e) {
		return (e === "unsuccessful" ? si : [e]).reduce((e, t) => e + (ie.value[t] || 0), 0);
	}
	function Te() {
		w.value = null;
	}
	async function Ee(e) {
		if (!(b.value || T || !i.value || r.value.view !== "detail" || e.navigationKey !== B())) {
			b.value = !0, w.value = null;
			try {
				let n = await t.intents.submit(e.intentScope, e.path, e.body);
				if (t.callbacks.notify(e.kind === "retry" ? "重跑已受理，正在按固定时点的结果准备新轮次。" : "控制请求已受理，正在读取批次最新状态。"), T || e.navigationKey !== B()) return;
				e.kind === "retry" && (m.value = Z(n.round_id || n.id), Ce()), await pe(!0);
			} catch (n) {
				if (!T && e.navigationKey === B()) {
					let r = W(n);
					t.callbacks.notify(/失败|错误/.test(r) ? r : `${e.kind === "retry" ? "重跑失败" : "操作失败"}：${r}`);
					let i = Q(n).code;
					["control_revision_conflict", "control_revision_changed"].includes(String(i)) && await pe(!0);
				}
			} finally {
				b.value = !1;
			}
		}
	}
	async function De() {
		let e = w.value;
		e && await Ee(e);
	}
	async function Oe(e) {
		if (!o.value || b.value || w.value) return;
		let t = e === "selected";
		if (!t && e !== "unsuccessful" && !si.includes(e)) return;
		let n = t ? [...f.value] : [], i = t ? n.length : we(e);
		if (!i) return;
		let a = Z(r.value.batch_id), s = r.value.round_id ? Z(r.value.round_id) : null, c = {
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
					states: e === "unsuccessful" ? [...si] : [e]
				},
				retry_mode: "automatic"
			}
		};
		i >= 10 || e === "unsuccessful" ? w.value = c : await Ee(c);
	}
	async function ke(e) {
		if (![
			"pause",
			"resume",
			"cancel_not_started",
			"request_stop"
		].includes(e) || ce(e)) return;
		let t = ["pause", "resume"].includes(e), n = e === "request_stop", i = Z(r.value.batch_id), a = r.value.round_id ? Z(r.value.round_id) : null, s = (n ? ["running", "waiting"] : [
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
			navigationKey: B(),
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
		t ? await Ee(c) : w.value = c;
	}
	function Ae(e) {
		if (!o.value) return;
		let n = Q(o.value.selection_summary).query || o.value.query_spec || Q(o.value.selection).query_spec;
		(e || n) && t.callbacks.copyBatch?.(n || {}, e ? {
			kind: "batch_targets",
			batch_id: Z(r.value.batch_id),
			selection: { kind: "all" }
		} : null, On(o.value));
	}
	function je(e) {
		i.value = e, e || (te("detail", "targets", "report", "rounds"), g.value = !1, _.value = !1, v.value = !1, y.value = !1, w.value = null);
	}
	return a(e, (e) => {
		JSON.stringify(e) !== JSON.stringify(r.value) && (p.value = [], r.value = { ...e });
	}, {
		deep: !0,
		flush: "sync"
	}), a(() => r.value.view, (e) => {
		e !== "detail" && (fe(), je(!1));
	}, { flush: "sync" }), a(() => [
		R(),
		z(),
		r.value.cursor || "",
		r.value.batch_id
	], (e, t) => {
		w.value = null, !t || e[0] !== t[0] ? (e[3] !== t?.[3] && (h.value = !1), te("detail", "targets", "report", "rounds"), o.value = null, s.value = null, c.value = null, u.value = [], d.value = null, D = !1, E = 0, k = void 0, x.value = "", C.value = "", S.value = "", g.value = !1, _.value = !1, v.value = !1, y.value = !1, Ce(), p.value = [], m.value = null, pe()) : (e[1] !== t[1] && (Ce(), p.value = []), s.value = null, le());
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
		reportError: C,
		confirmation: w,
		counts: ie,
		ended: ae,
		paused: q,
		needsPolling: se,
		hasReport: Y,
		hasPrevious: oe,
		nextCursor: J,
		controlDisabled: ce,
		refresh: pe,
		loadTargets: le,
		openReport: de,
		closeReport: fe,
		refreshReport: ue,
		moreRounds: me,
		next: ge,
		previous: _e,
		first: ve,
		setFilter: ye,
		setRound: be,
		toggleTarget: xe,
		selectPage: Se,
		clearSelection: Ce,
		retryCount: we,
		retry: Oe,
		control: ke,
		confirm: De,
		cancelConfirmation: Te,
		copyBatch: Ae,
		setVisible: je
	};
}
// src/features/bulk/BulkBusinessStats.vue?vue&type=script&setup=true&lang.ts
var li = {
	key: 0,
	class: "bulk-business-groups"
}, ui = { class: "bulk-business-heading" }, di = { class: "bulk-business-metrics" }, fi = {
	key: 1,
	class: "bulk-report-empty"
}, pi = /* @__PURE__ */ t({
	__name: "BulkBusinessStats",
	props: {
		metrics: {},
		groups: {}
	},
	setup(e) {
		let t = e, n = O(() => t.groups ?? Sn(t.metrics));
		return (e, t) => n.value.length ? (r(), L("div", li, [(r(!0), L(v, null, s(n.value, (e) => (r(), L("section", {
			key: e.title,
			class: "bulk-business-group"
		}, [w("header", ui, [w("h4", null, j(e.title), 1), w("span", null, j(e.title === "国家查询项" ? "项" : "账号数"), 1)]), w("dl", di, [(r(!0), L(v, null, s(e.items, (e) => (r(), L("div", { key: e.title }, [w("dt", null, j(e.title), 1), w("dd", null, j(_($)(e.value)), 1)]))), 128))])]))), 128))])) : (r(), L("p", fi, "暂无已确认的功能统计。"));
	}
}), mi = ["aria-label"], hi = { role: "status" }, gi = {
	key: 1,
	class: "bulk-plan-report",
	"aria-labelledby": "bulkPlanReportTitle"
}, _i = { class: "bulk-report-header" }, vi = { class: "bulk-report-heading-line" }, yi = { id: "bulkPlanReportTitle" }, bi = { class: "bulk-report-updated" }, xi = {
	key: 0,
	class: "bulk-report-sync",
	role: "status"
}, Si = { class: "bulk-report-outcomes" }, Ci = { class: "bulk-report-outcome-note" }, wi = { class: "bulk-report-execution" }, Ti = { "aria-label": "账号执行耗时" }, Ei = { class: "bulk-report-section-head" }, Di = { class: "bulk-report-durations" }, Oi = { class: "is-average" }, ki = { class: "bulk-report-note" }, Ai = {
	key: 0,
	"aria-label": "AT 检查与自动刷新"
}, ji = { class: "bulk-report-at-causes" }, Mi = { class: "bulk-report-at-results" }, Ni = { class: "bulk-report-note" }, Pi = {
	key: 1,
	"aria-label": "功能统计"
}, Fi = {
	key: 1,
	class: "bulk-report-distributions"
}, Ii = {
	class: "bulk-report-offers",
	"aria-label": "优惠结果"
}, Li = { class: "bulk-report-offer-totals" }, Ri = { class: "bulk-report-offer-list" }, zi = { class: "bulk-report-offer-line" }, Bi = {
	class: "bulk-report-rail",
	"aria-hidden": "true"
}, Vi = { class: "bulk-report-kind-list" }, Hi = {
	key: 0,
	class: "bulk-report-empty"
}, Ui = {
	class: "bulk-report-plans",
	"aria-label": "当前订阅套餐"
}, Wi = { class: "bulk-report-plan-list" }, Gi = {
	key: 0,
	class: "bulk-report-empty"
}, Ki = {
	key: 2,
	class: "bulk-business-details"
}, qi = /* @__PURE__ */ t({
	__name: "BulkReport",
	props: {
		report: {},
		formatDateTime: { type: Function }
	},
	setup(e) {
		let t = e, n = O(() => Object.hasOwn(ln, String(t.report.operation_key))), i = O(() => Q(t.report.totals)), a = O(() => Q(t.report.duration)), o = O(() => Q(t.report.at_refresh)), c = O(() => Q(t.report.offers)), l = O(() => t.report.phase === "completed"), u = O(() => t.report.operation_key === "plan_check"), f = O(() => un(t.report.plans).sort((e, t) => e.plan === "unknown" ? 1 : t.plan === "unknown" ? -1 : (fn(t.accounts) || 0) - (fn(e.accounts) || 0))), m = O(() => un(c.value.by_plan).sort((e, t) => (fn(t.accounts) || 0) - (fn(e.accounts) || 0) || vn(e.plan).localeCompare(vn(t.plan)))), h = O(() => Math.max(0, ...f.value.map((e) => fn(e.accounts) || 0))), g = O(() => Math.max(0, ...m.value.map((e) => fn(e.accounts) || 0))), y = O(() => Sn(t.report.business_summary)), b = [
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
		], T = [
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
		return (t, E) => n.value && e.report.population_ready === !1 ? (r(), L("section", {
			key: 0,
			class: "bulk-plan-report bulk-report-placeholder",
			"aria-label": _(dn)(e.report.operation_key) + "报告"
		}, [w("h3", null, j(_(dn)(e.report.operation_key)) + "报告", 1), w("p", hi, j(_(mn)(e.report)) + " · " + j(e.report.phase === "preparing" ? "账号名单准备中，固定后生成报告。" : "该轮名单未固定，无法生成账号统计。"), 1)], 8, mi)) : n.value ? (r(), L("section", gi, [
			w("header", _i, [w("div", null, [w("div", vi, [w("h3", yi, j(_(dn)(e.report.operation_key)) + j(l.value ? "完成报告" : "实时报告"), 1), w("span", { class: I(["bulk-report-phase", { "is-completed": l.value }]) }, j(l.value ? "已完成" : e.report.phase === "preparing" ? "名单准备中" : "统计更新中"), 3)]), w("p", null, j(_(mn)(e.report)) + " · " + j(_($)(i.value.accounts)) + " 个账号", 1)]), w("span", bi, "更新于 " + j(e.formatDateTime(e.report.generated_at)), 1)]),
			_(Q)(e.report.projection).state && _(Q)(e.report.projection).state !== "current" ? (r(), L("p", xi, j(_(Q)(e.report.projection).state === "failed" ? "结果汇总暂时失败，以下统计尚未收齐，请稍后刷新。" : "执行结果正在汇总，以下统计尚未收齐。"), 1)) : p("", !0),
			w("dl", Si, [(r(), L(v, null, s(b, ([e, t, n]) => w("div", {
				key: t,
				class: I(["bulk-report-metric", n])
			}, [w("dt", null, j(e), 1), w("dd", null, [R(j(_($)(i.value[t])), 1), E[0] ||= w("span", null, "个", -1)])], 2)), 64))]),
			w("div", Ci, [
				w("span", null, "已结束 " + j(_($)(i.value.completed)) + " / " + j(_($)(i.value.accounts)) + " 个", 1),
				w("span", null, "未执行 " + j(_($)(i.value.not_executed)) + " 个", 1),
				w("span", null, "已取消 " + j(_($)(i.value.cancelled)) + " 个", 1)
			]),
			w("div", wi, [w("section", Ti, [
				w("div", Ei, [E[1] ||= w("h4", null, "账号执行耗时", -1), w("span", null, "已结束样本 " + j(_($)(a.value.sample_count)) + " 个", 1)]),
				w("dl", Di, [
					w("div", Oi, [E[2] ||= w("dt", null, "平均耗时", -1), w("dd", null, j(_(pn)(a.value.avg_seconds)), 1)]),
					w("div", null, [E[3] ||= w("dt", null, "最快", -1), w("dd", null, j(_(pn)(a.value.min_seconds)), 1)]),
					w("div", null, [E[4] ||= w("dt", null, "最慢", -1), w("dd", null, j(_(pn)(a.value.max_seconds)), 1)])
				]),
				w("p", ki, [R(" 从账号开始执行到结束，" + j(u.value ? "含自动刷新及链内等待" : "含链内等待") + "，不含开始前排队。", 1), (_(fn)(a.value.missing_count) || 0) > 0 ? (r(), L(v, { key: 0 }, [R(j(_($)(a.value.missing_count)) + " 个已结束账号缺少有效耗时，未计入均值。", 1)], 64)) : _(fn)(a.value.sample_count) === 0 ? (r(), L(v, { key: 1 }, [R(" 暂无有效耗时样本。")], 64)) : p("", !0)])
			]), u.value ? (r(), L("section", Ai, [
				E[8] ||= w("div", { class: "bulk-report-section-head" }, [w("h4", null, "AT 检查与自动刷新"), w("span", null, "按账号去重")], -1),
				w("dl", ji, [(r(), L(v, null, s(x, ([e, t]) => w("div", {
					key: t,
					class: "bulk-report-minor"
				}, [w("dt", null, j(e), 1), w("dd", null, [R(j(_($)(o.value[t])), 1), E[5] ||= w("span", null, "个", -1)])])), 64))]),
				w("dl", Mi, [(r(), L(v, null, s(C, ([e, t, n]) => w("div", {
					key: t,
					class: I(["bulk-report-minor", n])
				}, [w("dt", null, j(e), 1), w("dd", null, [R(j(_($)(o.value[t])), 1), E[6] ||= w("span", null, "个", -1)])], 2)), 64))]),
				w("p", Ni, [
					_(fn)(o.value.not_needed_accounts) === null ? p("", !0) : (r(), L(v, { key: 0 }, [R("未触发刷新 " + j(_($)(o.value.not_needed_accounts)) + " 个 · ", 1)], 64)),
					R("刷新状态待确认 " + j(_($)(o.value.unknown_accounts)) + " 个", 1),
					_(fn)(o.value.not_executed_accounts) === null ? p("", !0) : (r(), L(v, { key: 1 }, [R(" · 未开始执行 " + j(_($)(o.value.not_executed_accounts)) + " 个", 1)], 64)),
					E[7] ||= R("。待确认含执行中尚无结果及历史证据缺失；触发原因可能重叠，远端拒绝不等于本地过期。 ", -1)
				])
			])) : (r(), L("section", Pi, [E[9] ||= w("div", { class: "bulk-report-section-head" }, [w("h4", null, "功能统计"), w("span", null, "当前查看范围")], -1), d(pi, { groups: y.value }, null, 8, ["groups"])]))]),
			u.value ? (r(), L("div", Fi, [w("section", Ii, [
				E[13] ||= w("div", { class: "bulk-report-section-head" }, [w("div", null, [w("h4", null, "优惠结果"), w("p", null, "统计本次查到的可用优惠，按账号去重")])], -1),
				w("dl", Li, [(r(), L(v, null, s(T, ([e, t, n]) => w("div", {
					key: t,
					class: I(["bulk-report-metric", { "is-accent": t === "with_offer_accounts" }])
				}, [
					w("dt", null, j(e), 1),
					w("dd", null, [R(j(_($)(c.value[t])), 1), E[10] ||= w("span", null, "个", -1)]),
					w("small", null, j(n), 1)
				], 2)), 64))]),
				w("div", Ri, [(r(!0), L(v, null, s(m.value, (e) => (r(), L("div", {
					key: String(e.plan),
					class: "bulk-report-offer-row"
				}, [
					w("div", zi, [w("strong", null, j(_(vn)(e.plan)), 1), w("span", null, [w("b", null, j(_($)(e.accounts)), 1), E[11] ||= R(" 个账号", -1)])]),
					w("span", Bi, [w("span", { style: S({ width: _(bn)(e.accounts, g.value) }) }, null, 4)]),
					w("dl", Vi, [(r(!0), L(v, null, s(_(un)(e.kinds), (e) => (r(), L("div", { key: String(e.kind) }, [w("dt", null, j(_(yn)(e.kind)), 1), w("dd", null, [R(j(_($)(e.accounts)), 1), E[12] ||= w("span", null, "个", -1)])]))), 128))])
				]))), 128)), m.value.length ? p("", !0) : (r(), L("p", Hi, j(_(fn)(c.value.with_offer_accounts) === 0 ? "本次尚未查到可用优惠。" : "暂无优惠套餐明细。"), 1))]),
				E[14] ||= w("p", { class: "bulk-report-note" }, "同一账号可符合多个套餐或优惠，分项数量可能重叠。", -1)
			]), w("section", Ui, [
				E[16] ||= w("div", { class: "bulk-report-section-head" }, [w("div", null, [w("h4", null, "当前订阅套餐"), w("p", null, "本次查询确认的套餐状态")])], -1),
				w("dl", Wi, [(r(!0), L(v, null, s(f.value, (e) => (r(), L("div", {
					key: String(e.plan),
					class: I({ "is-unknown": e.plan === "unknown" })
				}, [w("dt", null, j(_(vn)(e.plan)), 1), w("dd", null, [w("span", null, [R(j(_($)(e.accounts)), 1), E[15] ||= w("small", null, "个", -1)]), w("span", {
					class: I(["bulk-report-rail", { "is-muted": e.plan === "unknown" }]),
					"aria-hidden": "true"
				}, [w("span", { style: S({ width: _(bn)(e.accounts, h.value) }) }, null, 4)], 2)])], 2))), 128)), f.value.length ? p("", !0) : (r(), L("div", Gi, "暂无套餐结果。"))]),
				E[17] ||= w("p", { class: "bulk-report-note" }, "“尚未确认”包含待完成、失败或缺少套餐记录的账号。", -1)
			])])) : p("", !0),
			u.value && y.value.length ? (r(), L("details", Ki, [E[18] ||= w("summary", null, [R("更多查询统计"), w("span", null, "展开查看")], -1), d(pi, { groups: y.value }, null, 8, ["groups"])])) : p("", !0)
		])) : p("", !0);
	}
}), Ji = ["aria-label"], Yi = {
	key: 0,
	role: "status"
}, Xi = {
	key: 2,
	class: "bulk-report-load-error"
}, Zi = {
	class: "bulk-error",
	role: "alert"
}, Qi = ["disabled"], $i = /* @__PURE__ */ t({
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
		let t = e, n = O(() => Object.hasOwn(ln, t.operationKey)), i = O(() => `${ln[t.operationKey]}报告`);
		return (t, a) => n.value ? (r(), L(v, { key: 0 }, [e.report && e.report.operation_key === e.operationKey ? (r(), C(qi, {
			key: 0,
			report: e.report,
			"format-date-time": e.formatDateTime
		}, null, 8, ["report", "format-date-time"])) : (r(), L("section", {
			key: 1,
			class: "bulk-plan-report bulk-report-placeholder",
			"aria-label": i.value
		}, [w("h3", null, j(i.value), 1), e.error ? p("", !0) : (r(), L("p", Yi, "正在汇总本次执行结果…"))], 8, Ji)), e.error ? (r(), L("div", Xi, [w("p", Zi, j(e.error), 1), w("button", {
			type: "button",
			class: "jobs-tb-btn",
			"data-bulk-action": "report-refresh",
			disabled: e.loading,
			onClick: a[0] ||= D((t) => e.onRetry(), ["stop"])
		}, " 重新读取报告 ", 8, Qi)])) : p("", !0)], 64)) : p("", !0);
	}
}), ea = ["aria-busy"], ta = {
	key: 0,
	class: "ui-list-feedback is-error bulk-error",
	role: "alert"
}, na = {
	class: "ui-table-scroll bulk-target-scroll",
	role: "region",
	"aria-label": "账号明细内容",
	tabindex: "0"
}, ra = { class: "ui-table ui-table--sticky-end bulk-table bulk-target-table" }, ia = { class: "ui-col-check" }, aa = [
	"disabled",
	"checked",
	"indeterminate"
], oa = { class: "list-filter-options bulk-target-filter" }, sa = { class: "list-filter-option" }, ca = ["checked"], la = [
	"value",
	"checked",
	"onChange",
	"onClick"
], ua = { class: "list-filter-actions" }, da = ["disabled"], fa = ["data-bulk-row-target"], pa = {
	class: "ui-col-check bulk-target-check",
	"data-label": "选择"
}, ma = [
	"data-bulk-target",
	"aria-label",
	"checked",
	"onChange"
], ha = {
	class: "bulk-target-id",
	"data-label": "ID"
}, ga = ["aria-label", "onClick"], _a = {
	class: "bulk-target-account",
	"data-label": "账号"
}, va = ["title", "onClick"], ya = {
	class: "bulk-target-state",
	"data-label": "结果 / 阶段"
}, ba = { class: "bulk-target-status-line" }, xa = ["onClick"], Sa = {
	class: "bulk-target-summary",
	"data-label": "结果摘要"
}, Ca = [
	"title",
	"aria-label",
	"onClick"
], wa = {
	class: "bulk-target-reason",
	"data-label": "错误分类"
}, Ta = ["title", "onClick"], Ea = {
	class: "bulk-target-actions",
	"data-label": "操作"
}, Da = { class: "bulk-target-action-line" }, Oa = ["onClick"], ka = { key: 1 }, Aa = ["onClick"], ja = {
	key: 0,
	class: "bulk-vue-result-details"
}, Ma = /* @__PURE__ */ t({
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
		let o = e, l = n, u = F(null), f = N(o.items), m = O(() => f.value.map(Nn)), h = O(() => m.value.filter((e) => o.selected.has(e.id)).length), g = F(!1), y = O(() => [.../* @__PURE__ */ new Set([...o.resultStates, ...o.resultState ? [o.resultState] : []])]);
		function b(e) {
			g.value = !1, l("filter", e);
		}
		function x(e, t) {
			t.detail <= 0 || b(e);
		}
		function S() {
			let e = window.getSelection();
			return !!(e?.toString() && e.anchorNode && u.value?.contains(e.anchorNode));
		}
		function E() {
			S() || (f.value = o.items);
		}
		a(() => o.items, (e) => {
			S() && e.length || (f.value = e);
		}), a(() => o.scope, () => {
			f.value = o.items;
		}), c(() => document.addEventListener("selectionchange", E)), T(() => document.removeEventListener("selectionchange", E));
		let D = F(!1), k = N(null), A = null;
		function M(e, t) {
			k.value = { ...e }, A = t.currentTarget, D.value = !0;
		}
		function ee(e) {
			e.preventDefault();
			let t = A;
			if (A = null, !t?.isConnected || t.hasAttribute("disabled") || t.closest("[hidden],[inert]")) return;
			let n = t;
			for (; n;) {
				if (getComputedStyle(n).display === "none" || getComputedStyle(n).visibility === "hidden") return;
				n = n.parentElement;
			}
			t.focus({ preventScroll: !0 });
		}
		function P() {
			D.value = !1, g.value = !1;
		}
		function V(e) {
			return e.target.checked;
		}
		function te(e, t = null) {
			o.openTask(e, t);
		}
		return t({ close: P }), (t, n) => (r(), L(v, null, [w("div", {
			ref_key: "host",
			ref: u,
			class: "bulk-targets",
			"aria-busy": e.loading
		}, [e.error ? (r(), L("div", ta, [R(j(e.error) + " ", 1), w("button", {
			type: "button",
			class: "ui-link",
			onClick: n[0] ||= (e) => l("retry")
		}, "重试读取明细")])) : p("", !0), w("div", na, [w("table", ra, [w("thead", null, [w("tr", null, [
			w("th", ia, [w("input", {
				type: "checkbox",
				"data-select-page": "",
				"aria-label": "选择当前页目标",
				disabled: !m.value.length,
				checked: m.value.length > 0 && h.value === m.value.length,
				indeterminate: h.value > 0 && h.value < m.value.length,
				onChange: n[1] ||= (e) => l("selectPage", V(e))
			}, null, 40, aa)]),
			n[11] ||= w("th", null, "ID", -1),
			n[12] ||= w("th", null, "账号", -1),
			w("th", null, [e.resultStates.length ? (r(), C(B, {
				key: 0,
				label: "结果状态",
				"trigger-label": "结果 / 阶段",
				active: !!e.resultState,
				summary: _(Dn)(e.resultState),
				open: g.value,
				"onUpdate:open": n[6] ||= (e) => g.value = e
			}, {
				default: i(() => [w("fieldset", oa, [
					n[10] ||= w("legend", { class: "ui-sr-only" }, "结果状态", -1),
					w("label", sa, [
						w("input", {
							type: "radio",
							name: "bulk-target-state",
							value: "",
							checked: !e.resultState,
							onChange: n[2] ||= (e) => b(""),
							onClick: n[3] ||= (e) => x("", e)
						}, null, 40, ca),
						n[9] ||= w("span", null, "全部", -1),
						w("strong", null, j(_($)(e.resultTotal)), 1)
					]),
					(r(!0), L(v, null, s(y.value, (t) => (r(), L("label", {
						key: t,
						class: "list-filter-option"
					}, [
						w("input", {
							type: "radio",
							name: "bulk-target-state",
							value: t,
							checked: e.resultState === t,
							onChange: (e) => b(t),
							onClick: (e) => x(t, e)
						}, null, 40, la),
						w("span", null, j(_(Dn)(t)), 1),
						w("strong", null, j(e.resultCounts[t] || 0), 1)
					]))), 128))
				]), w("div", ua, [w("button", {
					type: "button",
					disabled: !e.resultState,
					onClick: n[4] ||= (e) => b("")
				}, "清除此列", 8, da), w("button", {
					type: "button",
					class: "list-filter-primary",
					onClick: n[5] ||= (e) => g.value = !1
				}, "完成")])]),
				_: 1
			}, 8, [
				"active",
				"summary",
				"open"
			])) : (r(), L(v, { key: 1 }, [R("结果 / 阶段")], 64))]),
			n[13] ||= w("th", null, "结果摘要", -1),
			n[14] ||= w("th", null, "错误分类", -1),
			n[15] ||= w("th", null, "操作", -1)
		])]), w("tbody", null, [(r(!0), L(v, null, s(m.value, (t) => (r(), L("tr", {
			key: t.id,
			"data-bulk-row-target": t.id
		}, [
			w("td", pa, [w("input", {
				type: "checkbox",
				"data-bulk-target": t.id,
				"aria-label": "选择账号 " + t.account,
				checked: e.selected.has(t.id),
				onChange: (e) => l("toggle", t.id, V(e))
			}, null, 40, ma)]),
			w("td", ha, [w("button", {
				type: "button",
				class: "bulk-cell-detail",
				"aria-label": "查看完整账号 ID：" + t.accountId,
				onClick: (e) => M(t, e)
			}, "#" + j(t.accountId), 9, ga)]),
			w("td", _a, [w("button", {
				type: "button",
				class: "bulk-cell-detail",
				title: t.account,
				onClick: (e) => M(t, e)
			}, j(t.account), 9, va)]),
			w("td", ya, [w("div", ba, [w("span", { class: I(["ui-badge bulk-badge", `ui-badge--${_(En)(t.stateKey)}`]) }, j(t.state), 3), t.stage && !["—", "-"].includes(t.stage) ? (r(), L("button", {
				key: 0,
				type: "button",
				class: "bulk-cell-detail bulk-target-stage",
				onClick: (e) => M(t, e)
			}, j(t.stage), 9, xa)) : p("", !0)])]),
			w("td", Sa, [d(z, {
				text: t.summaryShort,
				title: t.summary
			}, {
				default: i(() => [w("button", {
					type: "button",
					class: "bulk-cell-detail",
					"data-result-detail": "",
					title: t.summary,
					"aria-label": "查看完整结果摘要：" + t.summary,
					onClick: (e) => M(t, e)
				}, j(t.summaryShort), 9, Ca)]),
				_: 2
			}, 1032, ["text", "title"])]),
			w("td", wa, [t.reason ? (r(), C(z, {
				key: 0,
				text: t.reasonShort,
				title: t.reason
			}, {
				default: i(() => [w("button", {
					type: "button",
					class: "bulk-cell-detail",
					title: t.reason,
					onClick: (e) => M(t, e)
				}, j(t.reasonShort), 9, Ta)]),
				_: 2
			}, 1032, ["text", "title"])) : (r(), L(v, { key: 1 }, [R("—")], 64))]),
			w("td", Ea, [w("div", Da, [t.taskId ? (r(), L("button", {
				key: 0,
				type: "button",
				class: "ui-link",
				"data-owned-task": "",
				onClick: (e) => te(t.taskId, t.runId)
			}, "查看执行", 8, Oa)) : (r(), L("span", ka, "尚未创建执行")), t.blockerTaskId ? (r(), L("button", {
				key: 2,
				type: "button",
				class: "ui-link",
				"data-blocker-task": "",
				title: "查看占用任务（其他执行）",
				onClick: (e) => te(t.blockerTaskId)
			}, "查看占用", 8, Aa)) : p("", !0)])])
		], 8, fa))), 128)), m.value.length ? p("", !0) : (r(), C(H, {
			key: 0,
			colspan: 7,
			loading: e.loading,
			"loading-title": "正在读取账号明细…",
			title: "当前条件下没有目标",
			text: "更改结果筛选不会改变本批固定名单。"
		}, null, 8, ["loading"]))])])])], 8, ea), d(_(ve), {
			open: D.value,
			"onUpdate:open": n[8] ||= (e) => D.value = e
		}, {
			default: i(() => [d(_(je), null, {
				default: i(() => [d(_(Ae), { class: "bulk-vue-overlay" }), d(_(De), {
					class: "bulk-vue-dialog",
					onEscapeKeyDown: n[7] ||= (e) => {
						e.preventDefault(), P();
					},
					onCloseAutoFocus: ee
				}, {
					default: i(() => [
						d(_(Me), null, {
							default: i(() => [...n[16] ||= [R("账号执行详情", -1)]]),
							_: 1
						}),
						d(_(Oe), null, {
							default: i(() => [R(j(k.value?.account) + " · 账号 #" + j(k.value?.accountId), 1)]),
							_: 1
						}),
						k.value ? (r(), L("dl", ja, [
							n[19] ||= w("dt", null, "结果 / 阶段", -1),
							w("dd", null, j(k.value.state) + " · " + j(k.value.stage || "—"), 1),
							n[20] ||= w("dt", null, "结果摘要", -1),
							w("dd", null, j(k.value.summary), 1),
							k.value.capabilities ? (r(), L(v, { key: 0 }, [n[17] ||= w("dt", null, "能力结果", -1), w("dd", null, j(k.value.capabilities), 1)], 64)) : p("", !0),
							n[21] ||= w("dt", null, "错误分类 / 错误码", -1),
							w("dd", null, j(k.value.reasonContent || "—"), 1),
							n[22] ||= w("dt", null, "所属执行", -1),
							w("dd", null, j(k.value.taskId ? "任务 #" + k.value.taskId : "尚未创建执行") + j(k.value.runId ? " · 运行 #" + k.value.runId : ""), 1),
							k.value.blockerTaskId ? (r(), L(v, { key: 1 }, [n[18] ||= w("dt", null, "占用任务（其他执行）", -1), w("dd", null, "#" + j(k.value.blockerTaskId), 1)], 64)) : p("", !0)
						])) : p("", !0),
						d(_(ye), {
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
}), Na = ["aria-busy"], Pa = {
	key: 0,
	class: "bulk-error",
	role: "alert"
}, Fa = {
	key: 1,
	class: "bulk-card bulk-overview"
}, Ia = { class: "bulk-detail-toolbar" }, La = { class: "bulk-detail-meta" }, Ra = { class: "bulk-settings bulk-detail-settings" }, za = {
	key: 0,
	class: "bulk-projection-note"
}, Ba = { class: "bulk-actions" }, Va = { class: "bulk-round-picker" }, Ha = ["value"], Ua = ["value"], Wa = ["value"], Ga = ["disabled"], Ka = ["disabled"], qa = { class: "bulk-control-strip" }, Ja = { class: "bulk-control-copy" }, Ya = { class: "bulk-view-note" }, Xa = { key: 0 }, Za = { key: 1 }, Qa = { key: 2 }, $a = { key: 3 }, eo = {
	key: 0,
	class: "bulk-view-note"
}, to = {
	key: 0,
	class: "bulk-actions",
	role: "group",
	"aria-label": "运行控制"
}, no = [
	"data-bulk-action",
	"disabled",
	"onClick"
], ro = { class: "bulk-summary-grid" }, io = { class: "bulk-summary-item" }, ao = { class: "bulk-summary-item" }, oo = { class: "bulk-summary-item is-success" }, so = { class: "bulk-summary-item is-warning" }, co = { class: "bulk-card bulk-results-card" }, lo = { class: "bulk-results-heading" }, uo = ["disabled"], fo = { class: "bulk-retry-toolbar" }, po = ["value"], mo = ["disabled"], ho = ["disabled"], go = {
	key: 0,
	class: "bulk-notice",
	role: "status"
}, _o = {
	class: "bulk-target-count-row",
	"data-bulk-target-count-row": ""
}, vo = {
	class: "bulk-target-count",
	role: "status"
}, yo = { class: "bulk-report-dialog-heading" }, bo = { id: "bulkReportDialogTitle" }, xo = { id: "bulkReportDialogDescription" }, So = { class: "bulk-actions" }, Co = ["disabled"], wo = ["aria-busy"], To = { class: "bulk-vue-dialog-actions" }, Eo = /*#__PURE__*/ P(/* @__PURE__ */ t({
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
		let l = t, u = c, f = ci(() => l.navigation, l.deps, l.visible ?? l.navigation.view === "detail"), { navigation: h, detail: g, targets: y, report: b, reportOpen: S, rounds: T, roundsCursor: E, selected: k, pendingRound: A, loading: M, targetsLoading: N, reportLoading: ee, roundsLoading: P, writing: z, error: B, targetError: H, reportError: te, confirmation: U, counts: ne, ended: W, paused: re, hasReport: ie, hasPrevious: G, nextCursor: K } = f, ae = O(() => g.value?.name || g.value?.title || "批次详情"), q = F(null), oe = F(), J = F("failed"), se = F(l.visible ?? l.navigation.view === "detail"), Y = O(() => S.value && se.value && h.value.view === "detail");
		he(oe, () => Y.value, () => se.value && h.value.view === "detail");
		let ce = O(() => [
			"success",
			"partial_success",
			"failed",
			"not_executed",
			"cancelled"
		].reduce((e, t) => e + (ne.value[t] || 0), 0)), le = O(() => [
			"pending_submit",
			"waiting_account",
			"queued",
			"running",
			"waiting"
		].reduce((e, t) => e + (ne.value[t] || 0), 0)), ue = O(() => T.value.find((e) => e.id === h.value.round_id)), de = O(() => !!(Q(g.value?.selection_summary).query || g.value?.query_spec || Q(g.value?.selection).query_spec)), fe = [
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
		], pe = O(() => h.value.result_state ? [{
			key: "result_state",
			label: `结果状态：${Dn(h.value.result_state)}`,
			title: `结果状态：${Dn(h.value.result_state)}`,
			removeLabel: "清除结果状态筛选"
		}] : []), X = [
			["failed", "失败"],
			["partial_success", "部分成功"],
			["not_executed", "未执行"],
			["cancelled", "已取消"],
			["unsuccessful", "全部未成功"]
		], me = [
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
		], ge = null;
		function _e(e) {
			ge = e.currentTarget;
		}
		async function ve(e, t) {
			_e(t), await f.retry(e);
		}
		async function ye(e, t) {
			_e(t), await f.control(e);
		}
		function be(t) {
			t.preventDefault();
			let n = ge;
			ge = null, e(() => {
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
		function xe() {
			return f.openReport();
		}
		async function Se() {
			f.closeReport(), await e(), u("reportClose");
		}
		function Ce(e) {
			let t = oe.value;
			if (!t || e.target !== t) return;
			let n = t.getBoundingClientRect();
			(e.clientX < n.left || e.clientX > n.right || e.clientY < n.top || e.clientY > n.bottom) && Se();
		}
		function we(e) {
			se.value = e, f.setVisible(e), e || (q.value?.close(), ge = null);
		}
		return a(() => l.visible, (e) => {
			e !== void 0 && we(e);
		}, { flush: "sync" }), a(() => [
			h.value.batch_id,
			h.value.round_id,
			h.value.result_state,
			h.value.view
		], () => {
			q.value?.close(), ge = null;
		}), n({
			batchName: ae,
			error: B,
			refresh: f.refresh,
			showReport: xe,
			setVisible: we,
			needsRefresh: f.needsPolling
		}), (e, n) => (r(), L("div", {
			class: "bulk-detail-owner",
			"aria-busy": _(M)
		}, [
			_(B) ? (r(), L("p", Pa, [R(j(_(B)) + " ", 1), w("button", {
				type: "button",
				class: "bulk-link",
				onClick: n[0] ||= (e) => _(f).refresh(!0)
			}, "重试读取批次")])) : p("", !0),
			_(g) ? (r(), L("section", Fa, [
				w("div", Ia, [w("div", La, [
					w("span", { class: I(["ui-badge bulk-badge", `ui-badge--${_(En)(_(re) ? "paused" : _(Q)(_(g).control).state || _(g).control_state || _(g).state)}`]) }, j(_(Dn)(_(re) ? "paused" : _(Q)(_(g).control).state || _(g).control_state || _(g).state)), 3),
					w("span", null, j(_(dn)(_(On)(_(g)))), 1),
					w("span", null, "创建于 " + j(t.deps.callbacks.formatDateTime(_(g).created_at)), 1),
					w("details", Ra, [n[17] ||= w("summary", null, "范围与设置", -1), w("dl", null, [
						n[14] ||= w("dt", null, "名单生成", -1),
						w("dd", null, j(t.deps.callbacks.formatDateTime(_(Q)(_(g).selection_summary).selection_at || _(g).selection_at)), 1),
						n[15] ||= w("dt", null, "配置版本", -1),
						w("dd", null, j(_(Q)(_(g).effective_settings).config_revision || _(g).config_revision || "—"), 1),
						n[16] ||= w("dt", null, "结果更新", -1),
						w("dd", null, j(t.deps.callbacks.formatDateTime(_(g).projected_at)), 1)
					])]),
					_(Q)(_(g).projection).state && _(Q)(_(g).projection).state !== "current" ? (r(), L("span", za, "汇总同步中")) : p("", !0)
				]), w("div", Ba, [
					w("label", Va, [n[19] ||= w("span", { class: "bulk-sr-only" }, "结果视图", -1), w("select", {
						value: _(h).round_id || "current",
						"aria-label": "结果视图",
						onChange: n[1] ||= (e) => _(f).setRound(e.target.value)
					}, [
						n[18] ||= w("option", { value: "current" }, "当前结果", -1),
						(r(!0), L(v, null, s(_(T), (e) => (r(), L("option", {
							key: String(e.id),
							value: String(e.id)
						}, j(Number(e.round_no) === 1 ? "首轮" : "重跑 " + (Number(e.round_no) - 1)) + " · " + j(_(Dn)(e.state)) + " · " + j(e.target_count == null ? "准备中" : _($)(e.target_count) + " 个"), 9, Ua))), 128)),
						_(h).round_id && !ue.value ? (r(), L("option", {
							key: 0,
							value: _(h).round_id
						}, "所选轮次 #" + j(_(h).round_id), 9, Wa)) : p("", !0)
					], 40, Ha)]),
					w("button", {
						type: "button",
						class: "jobs-tb-btn",
						"data-bulk-action": "more-rounds",
						disabled: !_(E) || _(P),
						onClick: n[2] ||= (...e) => _(f).moreRounds && _(f).moreRounds(...e)
					}, "更多轮次", 8, Ga),
					_(ie) ? (r(), L("button", {
						key: 0,
						type: "button",
						class: "jobs-tb-btn",
						"data-bulk-action": "view-report",
						onClick: xe
					}, "查看报告")) : p("", !0),
					w("button", {
						type: "button",
						class: "jobs-tb-btn",
						"data-bulk-action": "copy-targets",
						onClick: n[3] ||= (e) => _(f).copyBatch(!0)
					}, "同一名单再次执行"),
					w("button", {
						type: "button",
						class: "jobs-tb-btn",
						"data-bulk-action": "copy-query",
						disabled: !de.value,
						onClick: n[4] ||= (e) => _(f).copyBatch(!1)
					}, "复制条件新建", 8, Ka)
				])]),
				w("div", qa, [w("div", Ja, [w("p", Ya, [
					w("strong", null, "已结束 " + j(_($)(ce.value)) + " / " + j(_($)(_(g).target_count)) + " 个", 1),
					!_(W) && !_(re) ? (r(), L("span", Xa, j(_($)(le.value)) + " 个进行中", 1)) : p("", !0),
					ue.value?.completion_reason === "cancelled_before_freeze" ? (r(), L("span", Za, "本轮在名单生成前取消，当前结果未改变。")) : _(h).round_id ? (r(), L("span", Qa, "仅展示该轮名单及执行结果。")) : (r(), L("span", $a, "每个账号保留最近一轮结果"))
				]), _(re) && !_(W) ? (r(), L("p", eo, "未开始的账号等待继续，已开始的账号继续收尾。")) : p("", !0)]), _(W) ? p("", !0) : (r(), L("div", to, [(r(), L(v, null, s(me, ([e, t, n]) => (r(), L(v, { key: e }, [!(e === "pause" && _(re)) && (e !== "resume" || _(re)) ? (r(), L("button", {
					key: 0,
					type: "button",
					class: I(["jobs-tb-btn", { "jobs-tb-btn--danger": ["cancel", "stop"].includes(n) }]),
					"data-bulk-action": n,
					disabled: _(f).controlDisabled(e),
					onClick: (t) => ye(e, t)
				}, j(t), 11, no)) : p("", !0)], 64))), 64))]))]),
				w("div", ro, [
					w("div", io, [n[20] ||= w("span", null, "账号总数", -1), w("strong", null, j(_($)(_(g).target_count)), 1)]),
					w("div", ao, [n[21] ||= w("span", null, "进行中", -1), w("strong", null, j(le.value), 1)]),
					w("div", oo, [n[22] ||= w("span", null, "成功", -1), w("strong", null, j(_(ne).success || 0), 1)]),
					w("div", so, [n[23] ||= w("span", null, "未成功", -1), w("strong", null, j(_(f).retryCount("unsuccessful")), 1)])
				]),
				d(pi, { metrics: _(g).business_summary || _(g).metrics }, null, 8, ["metrics"])
			])) : p("", !0),
			w("section", co, [
				w("div", lo, [w("h3", null, [
					n[24] ||= R("账号明细 ", -1),
					w("span", null, j(_(k).size ? "已选 " + _(k).size + " 个（可跨页）" : ""), 1),
					w("button", {
						type: "button",
						class: "bulk-link",
						disabled: !_(k).size,
						onClick: n[5] ||= (...e) => _(f).clearSelection && _(f).clearSelection(...e)
					}, "清空选择", 8, uo)
				]), w("div", fo, [
					o(w("select", {
						"onUpdate:modelValue": n[6] ||= (e) => J.value = e,
						"aria-label": "重跑范围"
					}, [(r(), L(v, null, s(X, ([e, t]) => w("option", {
						key: e,
						value: e
					}, j(t), 9, po)), 64))], 512), [[m, J.value]]),
					w("button", {
						type: "button",
						class: "jobs-tb-btn jobs-tb-btn--primary",
						"data-bulk-action": "retry",
						disabled: _(z) || !!_(U) || !_(f).retryCount(J.value),
						onClick: n[7] ||= (e) => ve(J.value, e)
					}, "重跑" + j(X.find((e) => e[0] === J.value)?.[1]) + " (" + j(_(f).retryCount(J.value)) + ")", 9, mo),
					w("button", {
						type: "button",
						class: "jobs-tb-btn",
						"data-bulk-action": "retry-selected",
						disabled: _(z) || !!_(U) || !_(k).size,
						onClick: n[8] ||= (e) => ve("selected", e)
					}, "重跑勾选" + j(_(k).size ? " (" + _(k).size + ")" : ""), 9, ho)
				])]),
				_(A) ? (r(), L("p", go, "新轮次 #" + j(_(A)) + " 正在准备名单。", 1)) : p("", !0),
				w("div", _o, [w("span", vo, "共 " + j(_($)(_(g)?.target_count)) + " 个账号 · 当前页 " + j(_(y)?.items.length || 0) + " 个", 1), d(V, {
					items: pe.value,
					onRemove: n[9] ||= (e) => _(f).setFilter("")
				}, null, 8, ["items"])]),
				d(Ma, {
					ref_key: "targetTable",
					ref: q,
					scope: [
						_(h).batch_id,
						_(h).round_id,
						_(h).result_state,
						_(h).cursor
					].join(":"),
					items: _(y)?.items || [],
					selected: _(k),
					loading: _(N) || _(M) && !_(g),
					error: _(H),
					"result-state": _(h).result_state || "",
					"result-counts": _(ne),
					"result-total": _(g)?.target_count,
					"result-states": fe,
					"open-task": t.deps.callbacks.openTask,
					onFilter: _(f).setFilter,
					onToggle: _(f).toggleTarget,
					onSelectPage: _(f).selectPage,
					onRetry: _(f).loadTargets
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
				d(Ye, {
					"has-previous": _(G),
					"next-cursor": _(K),
					"item-count": _(y)?.items.length || 0,
					"has-cursor": !!_(h).cursor,
					busy: _(N),
					label: "账号明细分页",
					onNext: _(f).next,
					onPrevious: _(f).previous,
					onFirst: _(f).first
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
			(r(), C(x, { to: "body" }, [w("dialog", {
				ref_key: "reportDialog",
				ref: oe,
				class: "bulk-page bulk-report-dialog",
				"data-bulk-report-dialog": "",
				"aria-labelledby": "bulkReportDialogTitle",
				"aria-describedby": "bulkReportDialogDescription",
				onCancel: D(Se, ["prevent"]),
				onClick: Ce
			}, [w("header", yo, [w("div", null, [w("h2", bo, j(_(dn)(_(On)(_(g)))) + "报告", 1), w("p", xo, j(ae.value) + " · 批次 #" + j(_(h).batch_id) + " · " + j(_(h).round_id ? "所选轮次" : "当前结果"), 1)]), w("div", So, [w("button", {
				type: "button",
				class: "jobs-tb-btn",
				"data-bulk-report-close": "",
				"aria-label": "关闭批次报告",
				onClick: Se
			}, [...n[25] ||= [R("关闭 ", -1), w("span", { "aria-hidden": "true" }, "×", -1)]]), w("button", {
				type: "button",
				class: "jobs-tb-btn",
				disabled: _(ee),
				"data-bulk-action": "report-refresh",
				onClick: n[10] ||= (e) => _(f).refreshReport(!0)
			}, "刷新报告", 8, Co)])]), _(S) ? (r(), L("section", {
				key: 0,
				"data-bulk-plan-report": "",
				class: "bulk-report-dialog-body",
				role: "region",
				"aria-label": "批次报告",
				"aria-busy": _(ee)
			}, [d($i, {
				"operation-key": _(On)(_(g)),
				report: _(b),
				error: _(te) ? "读取报告失败：" + _(te) : "",
				"format-date-time": t.deps.callbacks.formatDateTime,
				"on-retry": () => _(f).refreshReport(!0),
				loading: _(ee)
			}, null, 8, [
				"operation-key",
				"report",
				"error",
				"format-date-time",
				"on-retry",
				"loading"
			])], 8, wo)) : p("", !0)], 544)])),
			d(_(Be), {
				open: !!_(U),
				"onUpdate:open": n[13] ||= (e) => {
					e || _(f).cancelConfirmation();
				}
			}, {
				default: i(() => [d(_(ze), null, {
					default: i(() => [d(_(Re), { class: "bulk-vue-overlay" }), d(_(Fe), {
						class: "bulk-vue-dialog",
						onEscapeKeyDown: n[12] ||= (e) => {
							e.preventDefault(), _(f).cancelConfirmation();
						},
						onCloseAutoFocus: be
					}, {
						default: i(() => [
							d(_(Ve), null, {
								default: i(() => [R(j(_(U)?.title), 1)]),
								_: 1
							}),
							d(_(Le), null, {
								default: i(() => [R(j(_(U)?.description), 1)]),
								_: 1
							}),
							w("p", null, "范围：" + j(_(U)?.scopeLabel) + " · 预计账号：" + j(_(U)?.count) + " 个", 1),
							w("div", To, [d(_(Ie), {
								class: "jobs-tb-btn",
								"data-confirm-cancel": "",
								onClick: _(f).cancelConfirmation
							}, {
								default: i(() => [...n[26] ||= [R("返回", -1)]]),
								_: 1
							}, 8, ["onClick"]), w("button", {
								type: "button",
								class: "jobs-tb-btn jobs-tb-btn--danger",
								"data-confirm-submit": "",
								onClick: n[11] ||= (...e) => _(f).confirm && _(f).confirm(...e)
							}, j(_(U)?.label), 1)])
						]),
						_: 1
					})]),
					_: 1
				})]),
				_: 1
			}, 8, ["open"])
		], 8, Na));
	}
}), [["__scopeId", "data-v-7b4557b3"]]), Do = [
	"batch_id",
	"round_id",
	"result_state",
	"cursor",
	"q",
	"operation",
	"state",
	"created_from",
	"created_to"
], Oo = /* @__PURE__ */ new Set([
	"attention_required",
	"request_unknown",
	"manual_reconcile",
	"unknown",
	"unconfirmed"
]);
function ko(e = {}) {
	let t = [
		"list",
		"create",
		"detail"
	].includes(e.view || "") ? e.view : "list", n = {
		tab: "bulk",
		view: t
	};
	for (let t of Do) typeof e[t] == "string" && e[t] && (n[t] = e[t]);
	if (t === "detail") {
		if (!/^[1-9]\d*$/.test(n.batch_id || "")) return {
			tab: "bulk",
			view: "list"
		};
		(n.q || e.reason_code) && (delete n.q, delete n.cursor), n.result_state && Oo.has(n.result_state) && (n.result_state = "failed");
	}
	return n;
}
// src/features/bulk/BulkPageShell.vue?vue&type=script&setup=true&lang.ts
var Ao = ["data-bulk-view"], jo = { class: "bulk-page-heading" }, Mo = { "data-bulk-title": "" }, No = {
	key: 0,
	class: "bulk-heading-id"
}, Po = { class: "bulk-actions" }, Fo = ["aria-current"], Io = { "data-bulk-content": "" }, Lo = /*#__PURE__*/ P(/* @__PURE__ */ t({
	__name: "BulkPageShell",
	props: {
		deps: {},
		initialNavigation: {}
	},
	setup(t, { expose: n }) {
		let i = t, s = N(ko(i.initialNavigation)), l = N(null), u = O(() => l.value ?? s.value), f = N(s.value.view === "list" ? { ...s.value } : {
			tab: "bulk",
			view: "list"
		}), m = F(!1), h = F(!1), g = F(!1), _ = F(0), v = N(null), y = F(null), b = F(null), x = F(null), S = !1, E = 0, D = 0, k = !1, A, M = null, P = "", z = O(() => m.value && h.value), B = {
			...i.deps.callbacks,
			navigate: (e, t, n) => {
				Y(e, t, n);
			},
			updateNavigation: (e) => {
				ue(e);
			},
			notify: (e) => {
				_.value++, i.deps.callbacks.notify(e);
			},
			copyBatch: (e, t, n) => {
				de(e, t, n);
			}
		}, V = {
			pending: () => (_.value, i.deps.intents.pending()),
			submit: async (e, t, n) => {
				try {
					return await i.deps.intents.submit(e, t, n);
				} finally {
					_.value++;
				}
			},
			recover: async (e) => {
				try {
					return await i.deps.intents.recover(e);
				} finally {
					_.value++;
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
		}, ne = O(() => {
			_.value;
			try {
				return i.deps.intents.pending();
			} catch {
				return [];
			}
		}), W = O(() => z.value ? l.value && x.value?.needsRefresh ? 2e3 : s.value.view === "list" ? 7e3 : s.value.view === "create" ? b.value?.needsRefresh ? 2e3 : 0 : x.value?.needsRefresh ? 2e3 : 0 : 0), re = O(() => s.value.view === "detail" ? x.value?.batchName || "批次详情" : s.value.view === "create" ? "新建批次" : "批量任务");
		function ie() {
			h.value = !document.hidden && (i.deps.isVisible?.() ?? !0), z.value || (l.value = null), k !== z.value && (D++, k = z.value), y.value?.setVisible(z.value && s.value.view === "list"), b.value?.setVisible(z.value && s.value.view === "create"), x.value?.setVisible(z.value && (s.value.view === "detail" || !!l.value));
		}
		function G() {
			clearTimeout(A), A = void 0, !S && W.value && (A = setTimeout(() => {
				A = void 0, ie(), z.value && K(!1);
			}, W.value));
		}
		async function K(t = !0) {
			if (await e(), S || (ie(), !z.value)) return;
			let n = JSON.stringify([
				s.value,
				l.value,
				D
			]);
			if (M && P === n) return M;
			let r = (async () => {
				try {
					s.value.view === "list" ? await y.value?.refresh(!t) : s.value.view === "create" ? await b.value?.refresh(t) : await x.value?.refresh(t), l.value && await x.value?.refresh(t);
				} finally {
					_.value++;
				}
			})();
			M = r, P = n;
			try {
				await r;
			} finally {
				M === r && (M = null, P = ""), G();
			}
		}
		async function ae() {
			m.value = !0, await K(!1);
		}
		async function q() {
			await e(), z.value && s.value.view === "detail" && await x.value?.showReport();
		}
		function oe(e) {
			m.value = e, ie(), G();
		}
		function J() {
			return { ...s.value };
		}
		function se(e) {
			s.value.view === "list" && (f.value = { ...s.value }), E++, s.value = ko(e), s.value.view === "list" && (f.value = { ...s.value }), l.value = null;
		}
		async function Y(t, n = {}, r = !1) {
			if (r && t === "detail") {
				let r = ++E;
				if (l.value = ko({
					tab: "bulk",
					view: t,
					...n
				}), m.value = !0, await e(), ie(), await x.value?.refresh(!1), S || r !== E || !z.value || !l.value) return;
				if (x.value?.error) {
					let e = x.value.error;
					i.deps.callbacks.notify(/失败|错误/.test(e) ? e : `打开报告失败：${e}`), ce();
					return;
				}
				await x.value?.showReport(), G();
			} else se({
				tab: "bulk",
				view: t,
				...n
			}), m.value = !0, i.deps.onNavigation(J(), "push"), await K(!1);
		}
		function ce() {
			l.value && (E++, l.value = null, ie(), G());
		}
		async function le() {
			await Y("list", f.value);
		}
		async function ue(t) {
			ce(), E++, s.value = ko({
				...s.value,
				...t
			}), i.deps.onNavigation(J(), Object.keys(t).every((e) => e === "cursor") ? "replace" : "push"), await e(), G();
		}
		async function de(e, t, n = "plan_check", r = "") {
			let a = JSON.parse(JSON.stringify({
				query: e,
				source: t
			}));
			v.value = {
				name: String(r || ""),
				operation_key: n,
				query: i.deps.adapter.normalize({
					...a.query,
					limit: null
				}),
				source: a.source,
				parameters: {},
				max_concurrency: 10
			}, await Y("create");
		}
		async function fe(e = !1, t = "plan_check", n) {
			if (!n) {
				B.notify("账号范围未就绪，请返回账号页重试");
				return;
			}
			let r = e ? n.ids.map((e) => Z(typeof e == "number" && Number.isSafeInteger(e) ? String(e) : e)) : [];
			e && !r.length ? B.notify("请先选择账号") : await de(n.query, e ? {
				kind: "ids",
				entity: "account",
				ids: r
			} : null, t, n.name);
		}
		async function pe() {
			await de(i.deps.adapter.normalize(), null);
		}
		async function X(t, n) {
			await e(), b.value?.restoreSelectionRequest(t, n);
		}
		async function me(e) {
			if (g.value) return;
			g.value = !0;
			let t = E;
			try {
				let n = Xe(i.deps.intents, e);
				if (!n) return;
				let r = await i.deps.intents.recover(n);
				if (S || t !== E || !z.value) {
					let e = r.id || r.batch_id || r.round_id;
					B.notify(n.path === "/batches" ? `原批次 #${Z(e)} 已创建` : `原请求回执已找回${e ? "，编号 #" + String(e) : ""}。`);
					return;
				}
				if (n.path === "/selections") v.value = null, await X(n.body, r), await Y("create"), B.notify("已找回原账号范围，新批次使用配置页已保存的设置。");
				else if (n.path === "/batches") {
					try {
						i.deps.storage.removeItem("turb_bulk_selection_v1");
					} catch {}
					await Y("detail", { batch_id: Z(r.id || r.batch_id) });
				} else {
					let e = n.path.match(/^\/batches\/([1-9]\d*)\//);
					e && await Y("detail", { batch_id: e[1] }), B.notify("原请求回执已找回。");
				}
			} catch (e) {
				let t = e instanceof Error ? e.message : String(e);
				i.deps.callbacks.notify(/失败|错误/.test(t) ? t : `找回请求失败：${t}`);
			} finally {
				g.value = !1, _.value++;
			}
		}
		function he() {
			let e = z.value;
			ie(), !e && z.value ? K(!1) : G();
		}
		return a(W, G, { flush: "post" }), c(() => {
			ie(), document.addEventListener("visibilitychange", he);
		}), T(() => {
			S = !0, clearTimeout(A), document.removeEventListener("visibilitychange", he);
		}), n({
			activate: ae,
			setVisible: oe,
			refresh: K,
			showReport: q,
			navigationState: J,
			restoreNavigation: se,
			navigate: Y,
			fromAccounts: fe,
			recover: me,
			restoreSelectionRequest: X
		}), (e, t) => (r(), L("div", {
			class: "bulk-page bulk-page-shell",
			"data-bulk-vue": "",
			"data-bulk-view": s.value.view
		}, [
			w("header", jo, [w("h2", Mo, [R(j(re.value) + " ", 1), s.value.view === "detail" ? (r(), L("span", No, "#" + j(s.value.batch_id), 1)) : p("", !0)]), w("div", Po, [
				s.value.view === "list" ? p("", !0) : (r(), L("button", {
					key: 0,
					type: "button",
					class: "jobs-tb-btn",
					"data-bulk-action": "back-list",
					onClick: t[0] ||= (e) => s.value.view === "detail" ? le() : Y("list")
				}, "批次列表")),
				w("button", {
					type: "button",
					class: "jobs-tb-btn",
					"data-bulk-action": "refresh",
					onClick: t[1] ||= (e) => K(!0)
				}, "刷新"),
				w("button", {
					type: "button",
					class: I(["jobs-tb-btn", s.value.view === "create" ? "is-current" : "jobs-tb-btn--primary"]),
					"aria-current": s.value.view === "create" ? "page" : void 0,
					"data-bulk-action": "new",
					onClick: pe
				}, "新建批次", 10, Fo)
			])]),
			s.value.view === "create" ? p("", !0) : (r(), C(Vn, {
				key: 0,
				pending: ne.value,
				disabled: g.value,
				recovering: g.value,
				onRecover: me
			}, null, 8, [
				"pending",
				"disabled",
				"recovering"
			])),
			w("div", Io, [
				o(d(en, {
					ref_key: "list",
					ref: y,
					navigation: s.value,
					deps: H
				}, null, 8, ["navigation"]), [[ee, s.value.view === "list"]]),
				o(d(oi, {
					ref_key: "create",
					ref: b,
					navigation: s.value,
					deps: te,
					seed: v.value,
					visible: z.value && s.value.view === "create"
				}, null, 8, [
					"navigation",
					"seed",
					"visible"
				]), [[ee, s.value.view === "create"]]),
				o(d(Eo, {
					ref_key: "detail",
					ref: x,
					navigation: u.value,
					deps: U,
					visible: z.value && (s.value.view === "detail" || !!l.value),
					onReportClose: ce
				}, null, 8, ["navigation", "visible"]), [[ee, s.value.view === "detail"]])
			])
		], 8, Ao));
	}
}), [["__scopeId", "data-v-c4ed22c2"]]), Ro = "turb_bulk_intent:", zo = /* @__PURE__ */ new Set([
	400,
	403,
	404,
	409,
	410,
	422,
	429
]);
function Bo(e) {
	return typeof e == "object" && !!e && !Array.isArray(e);
}
function Vo(e) {
	let t = { ...e };
	if (Bo(e.source)) {
		let { observed_summary_revision: n, observed_target_count: r, ...i } = e.source;
		t.source = i;
	}
	if (Bo(e.selection)) {
		let n = { ...e.selection }, r = n.kind === "targets" ? ["target_ids"] : ["states", "reason_codes"];
		for (let e of r) {
			let t = n[e];
			Array.isArray(t) && (n[e] = [...new Set(t)].sort());
		}
		t.selection = n;
	}
	return JSON.stringify(t, (e, t) => Bo(t) ? Object.fromEntries(Object.keys(t).sort().map((e) => [e, t[e]])) : t);
}
function Ho(e, t, n) {
	let r = /* @__PURE__ */ new Map();
	function i(e, t) {
		if (!t) return null;
		let n = JSON.parse(t);
		if (typeof n.key != "string" || typeof n.signature != "string") throw Error("未决请求记录无效，请先检查原回执");
		let r = JSON.parse(n.signature);
		if (typeof r.path != "string" || !Bo(r.body)) throw Error("未决请求内容无效，请先检查原回执");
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
			if (!r?.startsWith(Ro) || e && r !== e && !r.startsWith(e + ":")) continue;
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
			if (u.signature !== l) throw new tn("上一请求未收到回执，请先找回原请求，再提交新内容。", 0, "request_receipt_pending");
			return u.promise;
		}
		let d = i(a, t.getItem(a));
		if (d && d.signature !== l) throw new tn("上一请求未收到回执，请先找回原请求，再提交新内容。", 0, "request_receipt_pending");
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
			if (zo.has(Number(e?.status))) try {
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
		let i = Ro + e;
		if (!/^retry:\d+$/.test(e)) return o(i, t, r);
		let c = Vo(r);
		for (let e of a(i)) if (e.path === t && Vo(e.body) === c) return s(e);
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
function Uo(e, t) {
	e.replaceChildren();
	function r(t) {
		M(n($i, { ...t }), e);
	}
	return r(t), {
		setView: r,
		destroy() {
			M(null, e);
		}
	};
}
// src/bulk.ts
var Wo = /* @__PURE__ */ new WeakMap();
function Go(e, t) {
	let n = Wo.get(e);
	if (n) return n;
	let r = Ko(e, t);
	return Wo.set(e, r), r;
}
function Ko(e, t) {
	let n = nn(), r = {
		get length() {
			return window.sessionStorage.length;
		},
		key: (e) => window.sessionStorage.key(e),
		getItem: (e) => window.sessionStorage.getItem(e),
		setItem: (e, t) => window.sessionStorage.setItem(e, t),
		removeItem: (e) => window.sessionStorage.removeItem(e)
	}, i = Ho(n, r, () => globalThis.crypto?.randomUUID?.() || `bulk-${Date.now()}-${Math.random().toString(36).slice(2)}`), a = k(Lo, {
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
			a.unmount(), Wo.delete(e);
		}
	});
}
function qo(r, i) {
	let a = N(i.view), o = N(), s = k(t({ setup: () => () => n(en, {
		ref: o,
		navigation: a.value,
		deps: {
			api: nn(),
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
export { Go as mountBulk, qo as mountBulkList, Uo as mountBulkReport };
