import { A as e, C as t, E as n, F as r, G as i, H as a, K as o, L as s, M as c, Q as l, R as u, S as d, T as f, _ as p, a as m, c as h, d as g, dt as _, et as v, f as y, ft as b, g as x, h as S, it as C, j as w, k as T, l as E, lt as D, m as O, mt as k, n as A, o as j, ot as M, pt as N, r as P, s as F, t as I, tt as L, v as R, x as z } from "./_plugin-vue_export-helper-DEroNXrJ.js";
import { n as B, r as V, t as H } from "./ListFilterSummary-DYPOWdLS.js";
import { t as U } from "./TableState-0Tih13KL.js";
import { c as ee, i as W, l as te, o as G, r as ne, s as re, t as K } from "./queryAdapter-BgV5cgZC.js";
import { t as q } from "./errorLabels-BBfo7YJe.js";
import { D as ie, O as J, S as ae, b as oe, d as se, f as Y, g as ce, h as le, l as ue, m as de, p as fe, u as pe, v as X, y as me } from "./PopoverTrigger-CyZVnFyy.js";
import { t as he } from "./useNativeDialog-DfoB6vAx.js";
// ../../../../../code/personal/gpt/turb-gpt-free-register/frontend/node_modules/reka-ui/dist/Dialog/DialogRoot.js
var [ge, _e] = /*#__PURE__*/ J("DialogRoot"), ve = /* @__PURE__ */ t({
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
		let n = e, r = ae(n, "open", t, {
			defaultValue: n.defaultOpen,
			passive: n.open === void 0
		}), i = L(), a = L(), { modal: o, unmountOnHide: s } = M(n);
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
			open: D(r),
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
		return (a, o) => (r(), x(D(Y), T(t, {
			type: e.as === "button" ? "button" : void 0,
			onClick: o[0] ||= (e) => D(n).onOpenChange(!1)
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
			o.contentElement = l, ie() !== document.body && (o.triggerElement.value = ie());
		}), (t, c) => (r(), x(D(pe), {
			"as-child": "",
			loop: "",
			trapped: n.trapFocus,
			present: n.present,
			onMountAutoFocus: c[5] ||= (e) => a("openAutoFocus", e),
			onUnmountAutoFocus: c[6] ||= (e) => a("closeAutoFocus", e)
		}, {
			default: i(() => [d(D(se), T({
				id: D(o).contentId,
				ref: D(s),
				as: e.as,
				"as-child": e.asChild,
				present: n.present,
				"disable-outside-pointer-events": e.disableOutsidePointerEvents,
				role: "dialog",
				"aria-describedby": D(o).descriptionId,
				"aria-labelledby": D(o).titleId,
				"data-state": D(Ce)(D(o).open.value)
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
		}), (t, a) => (r(), x(we, T({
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
		let s = ge(), c = L(!1), l = L(!1), d = O(() => {
			let { present: e, ...t } = n;
			return t;
		});
		return a(() => n.present, (e, t) => {
			!e && t && (c.value || s.triggerElement.value?.focus(), c.value = !1, l.value = !1);
		}), (t, n) => (r(), x(we, T({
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
		return (t, a) => (r(), x(D(fe), {
			present: D(s).open.value,
			"force-mount": d.value
		}, {
			default: i(({ present: a }) => [D(s).modal.value ? o((r(), x(Te, T({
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
			}, 16, ["present"])), [[F, e.forceMount || D(s).unmountOnHide.value || a]]) : o((r(), x(Ee, T({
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
		return (e, a) => (r(), x(D(Y), T(t, { id: D(n).descriptionId }), {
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
		let t = e, n = ge(), o = oe(t.present);
		return a(() => t.present, (e) => o.value = e), X(), (t, a) => (r(), x(D(Y), {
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
		return (t, c) => D(n)?.modal.value ? (r(), x(D(fe), {
			key: 0,
			present: D(n).open.value,
			"force-mount": s.value
		}, {
			default: i(({ present: r }) => [o(d(ke, T(t.$attrs, {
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
		return (e, n) => (r(), x(D(ue), b(f(t)), {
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
		return X(), (e, a) => (r(), x(D(Y), T(t, { id: D(n).titleId }), {
			default: i(() => [u(e.$slots, "default")]),
			_: 3
		}, 16, ["id"]));
	}
}), [Ne, Pe] = /*#__PURE__*/ J("AlertDialogContent"), Fe = /* @__PURE__ */ t({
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
		let s = L();
		return Pe({ onCancelElementChange: (e) => {
			s.value = e;
		} }), (t, n) => (r(), x(D(De), T({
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
		}), (e, n) => (r(), x(D(ye), T(t, { ref: D(a) }), {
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
		return X(), (e, n) => (r(), x(D(Oe), b(f(t)), {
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
		return X(), (e, n) => (r(), x(D(Ae), b(f(t)), {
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
		return (e, n) => (r(), x(D(ue), b(f(t)), {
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
		return X(), (e, t) => (r(), x(D(ve), T(D(n), { modal: !0 }), {
			default: i((t) => [u(e.$slots, "default", b(f(t)))]),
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
		return X(), (e, n) => (r(), x(D(Me), b(f(t)), {
			default: i(() => [u(e.$slots, "default")]),
			_: 3
		}, 16));
	}
}), He = ["aria-label", "aria-busy"], Ue = { class: "cursor-pagination__layout" }, We = {
	class: "cursor-pagination__count",
	"aria-live": "polite"
}, Ge = { class: "cursor-pagination__actions" }, Ke = ["disabled"], qe = ["disabled"], Je = ["disabled"], Ye = /*#__PURE__*/ I(/* @__PURE__ */ t({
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
		}, [S("div", Ue, [S("span", We, "本页 " + k(e.itemCount) + " 个", 1), S("div", Ge, [
			e.hasCursor ? (r(), R("button", {
				key: 0,
				type: "button",
				class: "cursor-pagination__first",
				"data-cursor-first": "",
				disabled: e.busy,
				onClick: s
			}, "返回首页", 8, Ke)) : p("", !0),
			S("button", {
				type: "button",
				"data-cursor-previous": "",
				disabled: e.busy || !e.hasPrevious,
				onClick: a
			}, "上一页", 8, qe),
			S("button", {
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
	let n = C(et(e())), r = C(null), i = C([]), o = O(() => i.value.length > 0), s = L(!1), c = L(!1), u = L(""), d = !1, f, p;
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
	function y(e) {
		return i.value = [], _({
			...e,
			cursor: ""
		});
	}
	function b() {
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
	function w(e) {
		s.value = e, e || m();
	}
	return a(e, (e) => {
		e.view === "list" ? h(et(e)) && (i.value = [], s.value && g()) : m();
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
		setVisible: w,
		applyFilters: y,
		next: b,
		previous: x,
		first: S,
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
}, Yt = { class: "bl-results" }, Xt = ["disabled", "onClick"], Zt = ["disabled", "onClick"], Qt = { class: "bl-date" }, $t = ["disabled", "onClick"], en = /*#__PURE__*/ I(/* @__PURE__ */ t({
	__name: "BulkList",
	props: {
		navigation: {},
		deps: {}
	},
	setup(e, { expose: t }) {
		let n = e, c = rt(() => n.navigation, n.deps), { navigation: l, items: u, summary: f, nextCursor: m, loading: v, visible: y, error: b, hasPrevious: C, stale: w } = c, T = L(null), A = L(""), M = L(), P = {
			plan_check: "查询套餐",
			token_refresh: "刷新 AT",
			password_setup: "补密码",
			twofa_setup: "补 2FA",
			codex_retry: "补 Codex",
			account_completion: "组合补全"
		}, F = (e) => e === "active" || e === "settling" ? "active" : [
			"paused",
			"cancel_requested",
			"stop_requested"
		].includes(e) ? "warning" : "neutral", I = {
			active: "执行中",
			paused: "已暂停",
			cancel_requested: "取消中",
			stop_requested: "停止中",
			ended: "已结束"
		}, B = {
			...I,
			settling: "汇总中",
			completed: "已完成",
			preparing: "准备中"
		}, ee = [
			"success",
			"partial_success",
			"failed",
			"not_executed",
			"cancelled"
		], W = [
			"attention_required",
			"request_unknown",
			"manual_reconcile",
			"unknown",
			"unconfirmed"
		];
		function te(e) {
			return e && typeof e == "object" && !Array.isArray(e) ? e : {};
		}
		function G(e) {
			return typeof e == "number" && Number.isFinite(e) && e >= 0 ? e : null;
		}
		function ne(e, t = "—") {
			return e == null || e === "" ? t : String(e);
		}
		let re = O(() => u.value.map((e) => {
			let t = te(e.summary ?? e.counts), r = {};
			for (let [e, n] of Object.entries(t)) G(n) !== null && (r[e] = n);
			let i = G(e.target_count), a = i === 0 || Object.keys(r).length > 0;
			for (let e of W) e in r && (r.failed = (r.failed || 0) + r[e], delete r[e]);
			let o = te(e.control), s = te(e.operation), c = o.paused ?? e.is_paused ? "paused" : ne(o.state ?? e.control_state ?? e.state, "preparing"), l = ne(s.key ?? e.operation_key ?? e.action_key), u = e.id, d = a ? ee.reduce((e, t) => e + (r[t] || 0), 0) : null, f = i === null || d === null ? null : i === 0 ? 0 : Math.min(100, Math.round(100 * d / i));
			return {
				id: u,
				name: ne(e.name ?? e.title, `批次 #${u}`),
				operation: P[l] || l,
				state: c,
				status: B[c] || c,
				counts: r,
				known: a,
				done: d,
				total: i,
				percent: f,
				createdAt: n.deps.callbacks.formatDateTime(e.created_at)
			};
		})), K = O(() => {
			let e = G(f.value.success_targets), t = G(f.value.partial_success_targets), n = G(f.value.failed_targets), r = G(f.value.attention_targets);
			r !== null && n !== null && (n += r);
			let i = e !== null && t !== null && n !== null ? e + t + n : null;
			return {
				success: e,
				partial: t,
				failed: n,
				total: i
			};
		});
		function q(e, t) {
			return (100 * e / t).toFixed(1);
		}
		let ie = O(() => {
			let e = G(f.value.total_batches), t = G(f.value.paused_batches), n = G(f.value.ended_batches), r = K.value;
			return [
				{
					key: "total_batches",
					label: "批次总数",
					value: e,
					unit: "批",
					tone: "neutral",
					detail: ae.value.length ? "当前筛选" : "全部批次"
				},
				{
					key: "active_batches",
					label: "执行中",
					value: G(f.value.active_batches),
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
					detail: n !== null && e ? `占 ${q(n, e)}%` : ""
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
					detail: r.failed !== null && r.total ? `占 ${q(r.failed, r.total)}%` : ""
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
		}), J = O(() => {
			let { success: e, partial: t, failed: n, total: r } = K.value;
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
		}), ae = O(() => {
			let e = l.value;
			return [
				["q", e.q ? `批次：${e.q}` : ""],
				["operation", e.operation ? `操作：${P[e.operation] || e.operation}` : ""],
				["state", e.state ? `状态：${I[e.state] || e.state}` : ""],
				["date", e.created_from || e.created_to ? `创建日期：${e.created_from || "不限"} 至 ${e.created_to || "不限"}` : ""]
			].filter(([, e]) => e).map(([e, t]) => ({
				key: e,
				label: t,
				removeLabel: `移除${t}`
			}));
		});
		a(() => l.value.q, (e) => {
			A.value = e || "";
		}, { immediate: !0 }), a(() => n.navigation.view, () => {
			T.value = null;
		});
		function oe(e) {
			e === "date" ? c.applyFilters({
				created_from: "",
				created_to: ""
			}) : c.applyFilters({ [e]: "" });
		}
		function se(e, t) {
			c.applyFilters({ [e]: t });
		}
		function Y(e, t, n) {
			n.detail <= 0 || (se(e, t), T.value = null);
		}
		function ce() {
			c.applyFilters({ q: A.value.trim() }), T.value = null;
		}
		function le(e, t) {
			y.value && !w.value && n.deps.callbacks.navigate("detail", {
				batch_id: e,
				...t ? { result_state: t } : {}
			});
		}
		function ue(e) {
			y.value && !w.value && n.deps.callbacks.navigate("detail", { batch_id: e }, !0);
		}
		function de() {
			let e = window.getSelection();
			return w.value || !(e?.toString() && M.value?.contains(e.anchorNode));
		}
		async function fe(e = !1) {
			de() && await c.refresh(e, de);
		}
		function pe(e) {
			e || (T.value = null), c.setVisible(e);
		}
		return t({
			refresh: fe,
			setVisible: pe
		}), (t, n) => (r(), R("section", {
			class: "ui-list bl-root",
			"aria-label": "批次列表",
			"aria-busy": D(v)
		}, [
			ie.value.length ? (r(), R("div", {
				key: 0,
				class: "bl-kpis",
				style: N({ "--bl-kpi-count": ie.value.length }),
				"aria-label": "当前筛选范围的全部批次统计",
				title: "统计覆盖当前筛选范围的全部批次；同一账号在不同批次分别计数，批次内取账号当前结果。"
			}, [(r(!0), R(g, null, s(ie.value, (e) => (r(), R("div", {
				key: e.key,
				class: _(["bl-kpi", `is-${e.tone}`]),
				"data-bulk-stat": e.key,
				title: e.key === "success_rate" ? "成功率 = 成功 ÷（成功 + 部分成功 + 失败），不含待执行、取消和未执行。" : void 0
			}, [
				S("span", null, k(e.label), 1),
				S("div", ot, [S("strong", { title: e.display }, [z(k(e.display), 1), e.value === null ? p("", !0) : (r(), R("small", ct, k(e.unit), 1))], 8, st), e.detail ? (r(), R("span", {
					key: 0,
					class: "bl-kpi-detail",
					title: e.detail
				}, k(e.detail), 9, lt)) : p("", !0)]),
				e.key === "success_rate" && J.value.length ? (r(), R("span", {
					key: 0,
					class: "bl-kpi-rail",
					role: "img",
					"aria-label": J.value.map((e) => `${e.label} ${e.value}`).join("，")
				}, [(r(!0), R(g, null, s(J.value, (e) => (r(), R("i", {
					key: e.key,
					class: _(`is-${e.key}`),
					style: N({ width: e.width }),
					"aria-hidden": "true"
				}, null, 6))), 128))], 8, ut)) : p("", !0)
			], 10, at))), 128))], 4)) : p("", !0),
			S("div", dt, [S("div", ft, [D(f).total_batches == null ? p("", !0) : (r(), R("span", pt, k(Number(D(f).total_batches).toLocaleString("zh-CN")) + " 批", 1)), d(H, {
				items: ae.value,
				onRemove: oe
			}, null, 8, ["items"])]), S("div", mt, [
				ae.value.length ? (r(), R("button", {
					key: 0,
					type: "button",
					class: "ui-link",
					onClick: n[0] ||= (...e) => D(c).resetFilters && D(c).resetFilters(...e)
				}, "清除筛选")) : p("", !0),
				S("button", {
					type: "button",
					class: "ui-button ui-refresh-button",
					disabled: D(v),
					onClick: n[1] ||= (e) => D(c).refresh()
				}, k(D(v) ? "刷新中…" : "刷新"), 9, ht),
				S("button", {
					type: "button",
					class: "ui-button ui-button--primary",
					onClick: n[2] ||= (t) => e.deps.callbacks.navigate("create")
				}, "新建批次")
			])]),
			D(b) ? (r(), R("div", gt, [
				S("span", null, k(D(b)), 1),
				S("button", {
					type: "button",
					class: "ui-link",
					disabled: D(v),
					onClick: n[3] ||= (e) => D(c).refresh()
				}, "重试", 8, _t),
				D(w) && D(l).cursor ? (r(), R("button", {
					key: 0,
					class: "ui-link",
					type: "button",
					disabled: D(v),
					onClick: n[4] ||= (...e) => D(c).first && D(c).first(...e)
				}, " 返回首页", 8, vt)) : p("", !0),
				D(w) && D(C) ? (r(), R("button", {
					key: 1,
					class: "ui-link",
					type: "button",
					disabled: D(v),
					onClick: n[5] ||= (...e) => D(c).previous && D(c).previous(...e)
				}, " 上一页 ", 8, yt)) : p("", !0)
			])) : p("", !0),
			S("div", {
				ref_key: "tableHost",
				ref: M,
				class: "ui-table-scroll bl-table-wrap",
				tabindex: "0",
				role: "region",
				"aria-label": "批次列表内容"
			}, [S("table", bt, [S("thead", null, [S("tr", null, [
				S("th", xt, [d(V, {
					label: "批次名称或编号",
					"trigger-label": "批次",
					active: !!D(l).q,
					summary: D(l).q,
					open: T.value === "q",
					"onUpdate:open": n[8] ||= (e) => T.value = e ? "q" : null
				}, {
					default: i(() => [S("form", {
						class: "bl-filter-fields",
						onSubmit: E(ce, ["prevent"])
					}, [S("label", null, [n[27] ||= z("名称或批次号", -1), o(S("input", {
						"onUpdate:modelValue": n[6] ||= (e) => A.value = e,
						type: "search",
						placeholder: "搜索批次名称或编号",
						autocomplete: "off"
					}, null, 512), [[j, A.value]])]), S("div", St, [S("button", {
						type: "button",
						disabled: !D(l).q && !A.value,
						onClick: n[7] ||= (e) => {
							oe("q"), T.value = null;
						}
					}, "清除此列", 8, Ct), n[28] ||= S("button", {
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
					active: !!D(l).operation,
					summary: P[D(l).operation || ""] || D(l).operation,
					open: T.value === "operation",
					"onUpdate:open": n[13] ||= (e) => T.value = e ? "operation" : null
				}, {
					default: i(() => [S("fieldset", wt, [
						n[30] ||= S("legend", { class: "ui-sr-only" }, "操作类型", -1),
						S("label", Tt, [S("input", {
							type: "radio",
							name: "bulk-list-operation",
							value: "",
							checked: !D(l).operation,
							onChange: n[9] ||= (e) => se("operation", ""),
							onClick: n[10] ||= (e) => Y("operation", "", e)
						}, null, 40, Et), n[29] ||= z("全部操作", -1)]),
						(r(), R(g, null, s(P, (e, t) => S("label", {
							class: "list-filter-option",
							key: t
						}, [S("input", {
							type: "radio",
							name: "bulk-list-operation",
							value: t,
							checked: D(l).operation === t,
							onChange: (e) => se("operation", t),
							onClick: (e) => Y("operation", t, e)
						}, null, 40, Dt), z(k(e), 1)])), 64))
					]), S("div", Ot, [S("button", {
						type: "button",
						disabled: !D(l).operation,
						onClick: n[11] ||= (e) => {
							oe("operation"), T.value = null;
						}
					}, "清除此列", 8, kt), S("button", {
						type: "button",
						class: "list-filter-primary",
						onClick: n[12] ||= (e) => T.value = null
					}, "完成")])]),
					_: 1
				}, 8, [
					"active",
					"summary",
					"open"
				])]),
				S("th", null, [d(V, {
					label: "状态",
					active: !!D(l).state,
					summary: I[D(l).state || ""] || D(l).state,
					open: T.value === "state",
					"onUpdate:open": n[18] ||= (e) => T.value = e ? "state" : null
				}, {
					default: i(() => [S("fieldset", At, [
						n[32] ||= S("legend", { class: "ui-sr-only" }, "运行状态", -1),
						S("label", jt, [S("input", {
							type: "radio",
							name: "bulk-list-state",
							value: "",
							checked: !D(l).state,
							onChange: n[14] ||= (e) => se("state", ""),
							onClick: n[15] ||= (e) => Y("state", "", e)
						}, null, 40, Mt), n[31] ||= z("全部状态", -1)]),
						(r(), R(g, null, s(I, (e, t) => S("label", {
							class: "list-filter-option",
							key: t
						}, [S("input", {
							type: "radio",
							name: "bulk-list-state",
							value: t,
							checked: D(l).state === t,
							onChange: (e) => se("state", t),
							onClick: (e) => Y("state", t, e)
						}, null, 40, Nt), z(k(e), 1)])), 64))
					]), S("div", Pt, [S("button", {
						type: "button",
						disabled: !D(l).state,
						onClick: n[16] ||= (e) => {
							oe("state"), T.value = null;
						}
					}, "清除此列", 8, Ft), S("button", {
						type: "button",
						class: "list-filter-primary",
						onClick: n[17] ||= (e) => T.value = null
					}, "完成")])]),
					_: 1
				}, 8, [
					"active",
					"summary",
					"open"
				])]),
				n[35] ||= S("th", null, "完成进度", -1),
				n[36] ||= S("th", null, "当前结果", -1),
				S("th", null, [d(V, {
					label: "创建时间",
					active: !!(D(l).created_from || D(l).created_to),
					summary: `${D(l).created_from || "不限"} 至 ${D(l).created_to || "不限"}`,
					open: T.value === "date",
					"onUpdate:open": n[25] ||= (e) => T.value = e ? "date" : null
				}, {
					default: i(() => [S("div", It, [
						S("label", null, [n[33] ||= z("开始日期", -1), S("input", {
							type: "date",
							value: D(l).created_from,
							onChange: n[19] ||= (e) => se("created_from", e.target.value),
							onKeydown: n[20] ||= h(E((e) => T.value = null, ["prevent"]), ["enter"])
						}, null, 40, Lt)]),
						S("label", null, [n[34] ||= z("截止日期", -1), S("input", {
							type: "date",
							value: D(l).created_to,
							onChange: n[21] ||= (e) => se("created_to", e.target.value),
							onKeydown: n[22] ||= h(E((e) => T.value = null, ["prevent"]), ["enter"])
						}, null, 40, Rt)]),
						S("div", zt, [S("button", {
							type: "button",
							disabled: !(D(l).created_from || D(l).created_to),
							onClick: n[23] ||= (e) => {
								oe("date"), T.value = null;
							}
						}, "清除此列", 8, Bt), S("button", {
							type: "button",
							class: "list-filter-primary",
							onClick: n[24] ||= (e) => T.value = null
						}, "完成")])
					])]),
					_: 1
				}, 8, [
					"active",
					"summary",
					"open"
				])]),
				n[37] ||= S("th", null, "操作", -1)
			])]), S("tbody", null, [(r(!0), R(g, null, s(re.value, (e) => (r(), R("tr", {
				key: e.id,
				"data-bulk-row": e.id
			}, [
				S("td", Ht, [S("button", {
					type: "button",
					class: "ui-link bl-name",
					"data-bulk-open": "",
					disabled: D(w),
					title: e.name,
					onClick: (t) => le(e.id)
				}, k(e.name), 9, Ut), S("span", {
					class: "bl-secondary",
					title: `批次 #${e.id}`
				}, "#" + k(e.id), 9, Wt)]),
				S("td", null, k(e.operation), 1),
				S("td", null, [S("span", { class: _(["ui-badge bl-status", `ui-badge--${F(e.state)}`]) }, k(e.status), 3)]),
				S("td", Gt, [e.total !== null && e.done !== null ? (r(), R(g, { key: 0 }, [S("span", Kt, [z(k(e.done) + " / " + k(e.total) + " ", 1), S("span", null, k(e.percent) + "%", 1)]), S("progress", {
					value: e.done,
					max: Math.max(1, e.total),
					"aria-label": `已结束 ${e.done} 个，共 ${e.total} 个`
				}, null, 8, qt)], 64)) : (r(), R("span", Jt, k(e.total === null ? "名单准备中" : "结果待汇总"), 1))]),
				S("td", null, [S("div", Yt, [S("button", {
					type: "button",
					class: "bl-result is-success",
					"data-bulk-result": "success",
					disabled: D(w) || !e.counts.success,
					onClick: (t) => le(e.id, "success")
				}, " 成功 " + k(e.known ? e.counts.success || 0 : "—"), 9, Xt), S("button", {
					type: "button",
					class: "bl-result is-failed",
					"data-bulk-result": "failed",
					disabled: D(w) || !e.counts.failed,
					onClick: (t) => le(e.id, "failed")
				}, " 失败 " + k(e.known ? e.counts.failed || 0 : "—"), 9, Zt)])]),
				S("td", Qt, k(e.createdAt), 1),
				S("td", null, [S("button", {
					type: "button",
					class: "ui-link",
					"data-bulk-report": "",
					disabled: D(w),
					onClick: (t) => ue(e.id)
				}, " 查看报告 ", 8, $t)])
			], 8, Vt))), 128)), re.value.length ? p("", !0) : (r(), x(U, {
				key: 0,
				colspan: 7,
				loading: D(v),
				error: D(b) ? " " : "",
				"loading-title": "正在加载批次…",
				"error-title": "暂时无法读取批次",
				title: ae.value.length ? "没有匹配的批次" : "还没有批次",
				text: "选择操作和账号范围，即可集中执行与追踪结果。"
			}, {
				default: i(() => [!D(v) && !D(b) ? (r(), R("button", {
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
			D(w) ? p("", !0) : (r(), x(Ye, {
				key: 2,
				"has-previous": D(C),
				"next-cursor": D(m),
				"item-count": D(u).length,
				"has-cursor": !!D(l).cursor,
				busy: D(v),
				label: "批次分页",
				onPrevious: D(c).previous,
				onNext: D(c).next,
				onFirst: D(c).first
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
		return t.plus_scope !== "all" && n.push(K(t.archived, t.plus_scope)), t.filters.email && n.push(`邮箱含「${t.filters.email}」`), n.join("，") || "按当前筛选";
	}), z = O(() => u.value ? "正在固定账号范围…" : j.value === "ready" ? "账号范围已固定" : I.value === 0 ? "没有匹配账号" : "匹配账号数量"), B = O(() => u.value ? "正在准备本批次，请稍候" : j.value === "ready" ? "将使用这份固定名单创建批次" : I.value === 0 ? "请调整账号筛选条件" : r.value.source?.kind === "batch_targets" ? "创建时沿用原批次固定名单" : r.value.source?.kind === "ids" ? "将使用已选账号创建批次" : s.value == null ? "正在统计，创建时会核对最终数量" : `当前条件匹配 ${s.value} 个账号，将全部执行`), V = O(() => k.value?.availability?.available === !1 ? `当前设置不可用：${k.value.availability.reason || sn(k.value.availability).reason_code || "请检查配置"}。请到配置页调整。` : "");
	function H() {
		try {
			e.storage.setItem(rn, JSON.stringify(r.value));
		} catch {}
	}
	function U() {
		try {
			i.value ? e.storage.setItem(an, JSON.stringify(i.value)) : e.storage.removeItem(an);
		} catch {}
	}
	function ee(e) {
		return [e?.request_parameters, e?.parameters].some((e) => Object.keys(e || {}).some((e) => e !== "timezone_offset_min" || r.value.operation_key !== "plan_check"));
	}
	function te(n) {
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
	function ne(e, t) {
		let n = te(e);
		r.value = n.draft;
		let a = sn(t);
		i.value = typeof a.id == "string" ? on(a) : null, (n.limited || ee(i.value)) && (i.value = null), H(), U();
	}
	ne(n(rn), n(an));
	function q() {
		f.value = "", p.value = "", m.value = "";
	}
	function ie(e, t = "") {
		let n = e;
		return t + (n.message || String(e)) + (n.code ? `（${n.code}）` : "") + (n.status === 401 ? "，请重新登录后返回，草稿与请求身份已保留。" : "");
	}
	function J(t, n = "") {
		let r = t, i = ie(t, n);
		r.field ? (f.value = i, p.value = r.field) : (f.value = "", p.value = "", e.callbacks.notify(i));
	}
	let ae = (e) => sn(e).name === "AbortError";
	function oe(e) {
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
		y || (a.value = t, D.value.some((e) => e.key === r.value.operation_key) || (r.value.operation_key = D.value[0]?.key || "", i.value = null, U(), H()));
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
				!ae(t) && !y && e === v && J(t, "筛选选项更新失败：");
			});
		}, 350);
	}
	function ue() {
		v++, T = null, u.value = !1, i.value = null, U();
	}
	function de(e) {
		ue(), clearTimeout(E), ne(on(e), null), s.value = null, q(), x && le();
	}
	function fe(e, t) {
		u.value || (e === "name" ? r.value.name = String(t) : r.value.max_concurrency = Number(t), H());
	}
	function pe(e) {
		u.value || r.value.operation_key === e || (r.value.operation_key = e, ue(), q(), H());
	}
	function X(t) {
		if (u.value) return;
		let n = e.adapter.normalize({
			...t,
			limit: null
		});
		JSON.stringify(n) !== JSON.stringify(r.value.query) && (r.value.query = n, s.value = null, ue(), q(), H(), le());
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
		u.value || (r.value.source = null, r.value.query = e.adapter.normalize(), s.value = null, ue(), q(), H(), le());
	}
	function _e(t, n) {
		return e.callbacks.facetLabel?.(t, n) || n;
	}
	function ve(e) {
		let t = W.find((t) => t.key === e);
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
		return G(r.value.query, d, t, _e);
	}
	function ye(e) {
		return ve(e).flatMap((e) => e.options);
	}
	let be = O(() => {
		let e = r.value.query, t = re(e, _e, o.value);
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
		}, U());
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
						if (ae(t)) return;
						e === v && J(t, "筛选选项读取失败：");
					}
					!y && e === v && i.value && await Se(), x = !0;
				} catch (e) {
					!ae(e) && !y && J(e, "读取配置失败：");
				} finally {
					c.value = !1, S = null;
				}
			})(), S;
		}
	}
	async function we(t, n) {
		if (ae(t) || y || n !== v) return;
		T = null, u.value = !1;
		let r = t;
		if (r.code === "selection_consumed" && r.details?.existing_batch_id) q(), m.value = String(r.details.existing_batch_id), e.callbacks.notify(`${ie(t, "创建失败：")}，批次 #${m.value}`);
		else if (["config_revision_changed", "selection_settings_mismatch"].includes(r.code)) {
			i.value = null, U(), f.value = "", p.value = "";
			try {
				await Y(!0);
			} catch (e) {
				J(e, "配置读取失败：");
			}
			!y && n === v && e.callbacks.notify("配置已更新，请重新创建批次。");
		} else r.code === "selection_expired" && (i.value = null, U()), J(t, "创建失败：");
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
			i.value = null, U(), T = null, u.value = !1, e.callbacks.notify(b ? t.paused ? "批次已创建并暂停，可在详情继续执行" : "批次已受理，正在后台提交目标" : `原批次 #${l} 已创建${t.paused ? "并暂停" : ""}`), b && e.callbacks.navigate("detail", { batch_id: l });
		} catch (e) {
			await we(e, n);
		} finally {
			h.value++, w === n && (w = null);
		}
	}
	async function Ee(t = !1) {
		if (u.value || d.value || y || !b) return;
		q();
		let n = Number(r.value.max_concurrency);
		if (!Number.isInteger(n) || n < 1 || n > N.value) {
			J(new tn(`本批并发上限需为 1–${N.value} 的整数`, 0, "invalid_concurrency", {}, "max_concurrency"));
			return;
		}
		if (r.value.name.length > 120) {
			J(new tn("批次名称最多 120 个字符", 0, "invalid_name", {}, "name"));
			return;
		}
		if (!k.value) {
			J(new tn("请先读取可用的批量操作", 0, "operation_unavailable"));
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
				}, U(), H();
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
				!ae(e) && t === v && (T ? await we(e, t) : J(e, "读取账号范围失败："));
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
		ue(), ne(s, {
			...r,
			request_parameters: sn(n.parameters),
			config_revision: n.expected_config_revision
		});
	}
	async function ke(t) {
		if (d.value || u.value || y) return;
		d.value = !0, q();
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
			else if (r.path === "/batches") i.value = null, U(), e.callbacks.navigate("detail", { batch_id: Z(a.id || a.batch_id) });
			else {
				let t = r.path.match(/^\/batches\/(\d+)\//);
				t && e.callbacks.navigate("detail", { batch_id: Z(t[1]) }), e.callbacks.notify("原请求回执已找回。");
			}
		} catch (e) {
			J(e, "找回请求失败：");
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
		chips: be,
		accountFilters: W,
		filterOptionGroups: ve,
		initialize: Ce,
		refresh: De,
		recover: ke,
		restoreSelectionRequest: Oe,
		loadFacets: ce,
		applySeed: de,
		setVisible: oe,
		setDraftField: fe,
		setOperation: pe,
		setQueryField: me,
		clearFilter: he,
		clearFilters: ge,
		filterOptions: ye,
		createBatch: Ee,
		clearError: q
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
		reasonShort: d ? q({
			...r,
			code: r.code || e.reason_code
		}) === "执行异常" && [...d].length <= 10 ? d : q({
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
}, In = { role: "status" }, Ln = ["value", "disabled"], Rn = ["value"], zn = ["disabled"], Bn = { key: 1 }, Vn = /*#__PURE__*/ I(/* @__PURE__ */ t({
	__name: "BulkReceiptRecovery",
	props: {
		pending: {},
		disabled: { type: Boolean },
		recovering: { type: Boolean }
	},
	emits: ["recover"],
	setup(e, { emit: t }) {
		let n = e, i = t, a = L(""), o = O(() => n.pending?.find((e) => e.storageKey === a.value) ?? n.pending?.[0]), c = O(() => {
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
		return (t, n) => e.pending === null || e.pending.length ? (r(), R("div", Fn, [
			S("span", In, k(e.pending === null ? "暂时无法读取待找回的请求。" : `有 ${e.pending.length} 个请求未收到回执，草稿已保留。`), 1),
			e.pending && e.pending.length > 1 ? (r(), R("select", {
				key: 0,
				"aria-label": "待找回的请求",
				value: o.value?.storageKey,
				disabled: e.disabled,
				onChange: n[0] ||= (e) => a.value = e.target.value
			}, [(r(!0), R(g, null, s(e.pending, (e, t) => (r(), R("option", {
				key: e.storageKey,
				value: e.storageKey
			}, k(t + 1) + ". " + k(d(e)), 9, Rn))), 128))], 40, Ln)) : p("", !0),
			S("button", {
				type: "button",
				class: "jobs-tb-btn",
				disabled: e.disabled,
				onClick: n[1] ||= (e) => i("recover", o.value)
			}, k(e.recovering ? "正在找回…" : "找回原请求"), 9, zn),
			e.pending && e.pending.length > 1 && c.value.length > 3 ? (r(), R("details", Bn, [S("summary", null, "查看所选请求的完整名单（" + k(c.value.length) + " 个）", 1), S("p", null, k(c.value.map((e) => `#${e}`).join("、")), 1)])) : p("", !0)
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
}, ri = { class: "bulk-side-actions" }, ii = ["disabled"], ai = ["disabled"], oi = /*#__PURE__*/ I(/* @__PURE__ */ t({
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
		let i = t, l = cn(i.deps), { draft: u, loading: f, creating: m, recovering: v, error: y, errorField: b, existingBatchId: x, operations: C, operation: w, concurrencyMax: T, pendingReceipts: A, count: j, scopeLabel: M, summary: N, hint: P, availabilityWarning: I, chips: B, needsRefresh: V } = l, H = L(), U = L(""), W = O(() => m.value || v.value), G = l.accountFilters.filter((e) => !["email", "date"].includes(e.key)), ne = {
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
		function q(e, t, n) {
			let r = new Set(ee(u.value.query, e));
			n ? r.add(t) : r.delete(t), l.setQueryField(e, [...r]);
		}
		function ie(e) {
			let t = (e?.target)?.closest("details");
			U.value = "", (t?.querySelector("summary"))?.focus();
		}
		function J(e, t) {
			if (W.value) return;
			if (U.value === e) {
				U.value = "";
				return;
			}
			let n = t.currentTarget, r = n.nextElementSibling, i = n.getBoundingClientRect().left, a = Math.min(250, window.innerWidth - 48), o = Math.max(10, document.querySelector("main")?.getBoundingClientRect().left ?? 0), s = Math.max(o, Math.min(i, document.documentElement.clientWidth - a - 10));
			r.style.setProperty("--bulk-filter-offset", `${s - i}px`), U.value = e;
		}
		function ae(e) {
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
		}), (e, n) => D(f) && !D(C).length ? (r(), R("div", Hn, "正在读取操作和筛选配置…")) : (r(), R("form", {
			key: 1,
			ref_key: "form",
			ref: H,
			"data-bulk-create-form": "",
			class: "bulk-create-form",
			novalidate: "",
			"aria-busy": W.value,
			onSubmit: n[17] ||= E((e) => D(l).createBatch(), ["prevent"]),
			onKeydown: n[18] ||= h((e) => ie(e), ["esc"])
		}, [S("div", Wn, [
			S("section", Gn, [S("div", Kn, [
				n[19] ||= S("span", { class: "bulk-step-no" }, "1", -1),
				n[20] ||= S("div", null, [S("h3", null, "选择操作"), S("p", { class: "bulk-section-note" }, "本次要对账号做什么")], -1),
				S("button", {
					type: "button",
					class: "bulk-link",
					"data-bulk-action": "list",
					onClick: n[0] ||= (e) => t.deps.callbacks.navigate("list")
				}, "← 返回批次列表")
			]), S("div", qn, [(r(!0), R(g, null, s(D(C), (e) => (r(), R("label", {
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
				}, null, 40, Yn),
				(r(), R("svg", Xn, [S("path", { d: re[e.key] || re.account_completion }, null, 8, Zn)])),
				S("span", null, [S("strong", null, k(e.label || e.key), 1), S("small", null, k(ne[e.key] || "批量账号操作"), 1)]),
				n[21] ||= S("span", {
					class: "bulk-operation-check",
					"aria-hidden": "true"
				}, "✓", -1)
			], 8, Jn))), 128))])]),
			S("section", Qn, [
				n[24] ||= S("div", { class: "bulk-step-head" }, [S("span", { class: "bulk-step-no" }, "2"), S("div", null, [S("h3", null, "批次设置")])], -1),
				D(I) ? (r(), R("p", $n, k(D(I)), 1)) : p("", !0),
				S("div", er, [S("label", tr, [n[22] ||= z("批次名称", -1), S("input", {
					name: "name",
					maxlength: "120",
					value: D(u).name,
					placeholder: "留空自动命名",
					disabled: W.value,
					"aria-invalid": D(b) === "name" || void 0,
					"aria-describedby": D(b) === "name" ? "bulkCreateError" : void 0,
					onInput: n[1] ||= (e) => D(l).setDraftField("name", K(e))
				}, null, 40, nr)]), S("label", rr, [n[23] ||= z("本批并发上限", -1), S("input", {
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
					onInput: n[2] ||= (e) => D(l).setDraftField("max_concurrency", K(e))
				}, null, 40, ir)])])
			]),
			S("section", ar, [
				S("div", or, [
					n[25] ||= S("span", { class: "bulk-step-no" }, "3", -1),
					n[26] ||= S("div", null, [S("h3", null, "账号范围"), S("p", { class: "bulk-section-note" }, "与账号列表使用同一套筛选")], -1),
					S("button", {
						type: "button",
						class: "bulk-link",
						"data-bulk-action": "clear-filters",
						disabled: W.value,
						onClick: n[3] ||= (...e) => D(l).clearFilters && D(l).clearFilters(...e)
					}, "清空条件", 8, sr)
				]),
				D(u).source ? (r(), R("div", cr, [S("span", null, k(D(u).source.kind === "ids" ? "使用已选账号" : `沿用批次 #${D(u).source.batch_id} 的账号名单`), 1), S("button", {
					type: "button",
					class: "bulk-link",
					"data-bulk-action": "use-query",
					disabled: W.value,
					onClick: n[4] ||= (...e) => D(l).clearFilters && D(l).clearFilters(...e)
				}, "改为按条件筛选", 8, lr)])) : p("", !0),
				o(S("div", ur, [
					S("div", dr, [
						S("label", fr, [n[27] ||= S("span", { class: "bulk-sr-only" }, "邮箱或姓名", -1), S("input", {
							"data-query": "email",
							type: "search",
							value: D(u).query.filters.email,
							autocomplete: "off",
							placeholder: "搜索邮箱或姓名",
							disabled: W.value,
							onInput: n[5] ||= (e) => D(l).setQueryField("email", K(e))
						}, null, 40, pr)]),
						S("details", {
							class: "bulk-filter-popover",
							"data-filter-dates": "",
							open: U.value === "date",
							onFocusout: ae
						}, [S("summary", { onClick: n[6] ||= E((e) => J("date", e), ["prevent"]) }, [...n[28] ||= [z("创建日期", -1), S("svg", {
							viewBox: "0 0 16 16",
							"aria-hidden": "true"
						}, [S("path", { d: "m4 6 4 4 4-4" })], -1)]]), S("div", hr, [
							S("div", gr, [n[29] ||= S("strong", null, "创建日期", -1), S("button", {
								type: "button",
								"aria-label": "关闭创建日期筛选",
								onClick: n[7] ||= (e) => ie(e)
							}, "完成")]),
							S("label", _r, [n[30] ||= z("创建日期从", -1), S("input", {
								"data-query": "date_from",
								type: "date",
								value: D(u).query.date_from,
								disabled: W.value,
								onInput: n[8] ||= (e) => D(l).setQueryField("date_from", K(e))
							}, null, 40, vr)]),
							S("label", yr, [n[31] ||= z("创建日期至（含当天）", -1), S("input", {
								"data-query": "date_to",
								type: "date",
								value: D(u).query.date_to,
								disabled: W.value,
								onInput: n[9] ||= (e) => D(l).setQueryField("date_to", K(e))
							}, null, 40, br)])
						])], 40, mr),
						S("details", {
							class: "bulk-filter-popover",
							open: U.value === "more",
							onFocusout: ae
						}, [S("summary", { onClick: n[10] ||= E((e) => J("more", e), ["prevent"]) }, [...n[32] ||= [z("更多查询", -1), S("svg", {
							viewBox: "0 0 16 16",
							"aria-hidden": "true"
						}, [S("path", { d: "m4 6 4 4 4-4" })], -1)]]), S("div", Sr, [
							S("div", Cr, [n[33] ||= S("strong", null, "更多查询", -1), S("button", {
								type: "button",
								"aria-label": "关闭更多查询筛选",
								onClick: n[11] ||= (e) => ie(e)
							}, "完成")]),
							S("label", wr, [n[34] ||= z("高级搜索", -1), S("input", {
								"data-query": "q",
								type: "search",
								value: D(u).query.q,
								placeholder: "如：协议 jp",
								autocomplete: "off",
								disabled: W.value,
								onInput: n[12] ||= (e) => D(l).setQueryField("q", K(e))
							}, null, 40, Tr)]),
							S("label", Er, [n[36] ||= z("归档范围", -1), S("select", {
								"data-query": "archived",
								value: D(u).query.archived,
								disabled: W.value,
								onChange: n[13] ||= (e) => D(l).setQueryField("archived", K(e))
							}, [...n[35] ||= [
								S("option", { value: "0" }, "未归档", -1),
								S("option", { value: "only" }, "仅归档", -1),
								S("option", { value: "all" }, "全部", -1)
							]], 40, Dr)])
						])], 40, xr)
					]),
					S("div", Or, [(r(!0), R(g, null, s(D(G), (e) => (r(), R("details", {
						key: e.key,
						class: _(["bulk-filter-popover", { "has-value": e.kind === "text" ? !!D(te)(D(u).query, e.key) : !!D(ee)(D(u).query, e.key).length }]),
						"data-filter-field": e.key,
						open: U.value === e.key,
						onFocusout: ae
					}, [S("summary", { onClick: E((t) => J(e.key, t), ["prevent"]) }, [
						z(k(e.label), 1),
						e.kind === "enum" && D(ee)(D(u).query, e.key).length ? (r(), R("span", jr, k(D(ee)(D(u).query, e.key).length), 1)) : p("", !0),
						n[37] ||= S("svg", {
							viewBox: "0 0 16 16",
							"aria-hidden": "true"
						}, [S("path", { d: "m4 6 4 4 4-4" })], -1)
					], 8, Ar), S("div", Mr, [S("div", Nr, [S("strong", null, k(e.label), 1), S("button", {
						type: "button",
						"aria-label": `关闭${e.label}筛选`,
						onClick: n[14] ||= (e) => ie(e)
					}, "完成", 8, Pr)]), e.kind === "text" ? (r(), R("label", Fr, [z(k(e.label), 1), S("input", {
						"data-query-filter": e.key,
						value: D(te)(D(u).query, e.key),
						inputmode: "numeric",
						placeholder: "输入账号 ID",
						disabled: W.value,
						onInput: (t) => D(l).setQueryField(e.key, K(t))
					}, null, 40, Ir)])) : (r(), R("div", Lr, [(r(!0), R(g, null, s(D(l).filterOptionGroups(e.key), (t) => (r(), R(g, { key: t.key }, [t.label ? (r(), R("p", Rr, k(t.label), 1)) : p("", !0), (r(!0), R(g, null, s(t.options, (t) => (r(), R("label", { key: t.value }, [
						S("input", {
							type: "checkbox",
							"data-query-filter": e.key,
							value: t.value,
							checked: D(ee)(D(u).query, e.key).includes(t.value),
							disabled: W.value,
							onChange: (n) => q(e.key, t.value, n.target.checked)
						}, null, 40, zr),
						S("span", null, k(t.label), 1),
						e.key === "promotion" && t.count !== null && t.count !== void 0 ? (r(), R("small", Br, k(t.count), 1)) : p("", !0)
					]))), 128))], 64))), 128)), D(l).filterOptions(e.key).length ? p("", !0) : (r(), R("span", Vr, "暂无可用选项"))]))])], 42, kr))), 128))]),
					S("div", Hr, [(r(!0), R(g, null, s(D(B), (e) => (r(), R("button", {
						key: e.key,
						type: "button",
						class: "bulk-filter-chip",
						"data-clear-query": e.key,
						"aria-label": e.removeLabel,
						disabled: W.value,
						onClick: (t) => D(l).clearFilter(e.key)
					}, [z(k(e.label), 1), n[38] ||= S("span", { "aria-hidden": "true" }, "×", -1)], 8, Ur))), 128)), D(B).length ? p("", !0) : (r(), R("span", Wr, "全部未归档账号"))])
				], 512), [[F, !D(u).source]])
			])
		]), S("aside", Gr, [S("div", Kr, [
			S("div", qr, [S("div", null, [n[39] ||= S("span", { class: "bulk-side-kicker" }, "执行摘要", -1), S("strong", Jr, k(D(N)), 1)])]),
			S("div", Yr, k(D(j) == null ? D(u).source ? "创建时确认" : "匹配中" : `${D(j)} 个`), 1),
			S("p", Xr, k(D(P)), 1),
			S("dl", Zr, [
				S("div", null, [n[40] ||= S("dt", null, "操作", -1), S("dd", Qr, k(D(w)?.label || D(u).operation_key), 1)]),
				S("div", null, [n[41] ||= S("dt", null, "范围", -1), S("dd", $r, k(D(M)), 1)]),
				S("div", null, [n[42] ||= S("dt", null, "本批并发", -1), S("dd", ei, k(D(u).max_concurrency), 1)])
			]),
			D(j) != null && D(j) >= 200 ? (r(), R("p", ti, "本批将处理 " + k(D(j)) + " 个账号。", 1)) : p("", !0),
			D(y) ? (r(), R("p", ni, k(D(y)), 1)) : p("", !0),
			D(x) ? (r(), R("button", {
				key: 2,
				type: "button",
				class: "bulk-link",
				onClick: n[15] ||= (e) => t.deps.callbacks.navigate("detail", { batch_id: D(x) })
			}, "查看批次 #" + k(D(x)), 1)) : p("", !0),
			d(Vn, {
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
			S("div", ri, [S("button", {
				type: "submit",
				class: "jobs-tb-btn jobs-tb-btn--primary",
				"data-bulk-submit": "",
				disabled: W.value || D(j) === 0 || !D(C).length
			}, k(D(m) ? "正在创建批次…" : "创建并执行"), 9, ii), S("button", {
				type: "button",
				class: "jobs-tb-btn",
				"data-bulk-action": "create-paused",
				disabled: W.value || D(j) === 0 || !D(C).length,
				onClick: n[16] ||= (e) => D(l).createBatch(!0)
			}, k(D(m) ? "正在创建批次…" : "创建并暂停"), 9, ai)]),
			n[43] ||= S("p", { class: "bulk-side-foot" }, "提交时固定账号范围，暂停后可继续原批次", -1)
		])])], 40, Un));
	}
}), [["__scopeId", "data-v-0233587d"]]), si = [
	"failed",
	"partial_success",
	"not_executed",
	"cancelled"
];
function ci(e, t, n = e().view === "detail") {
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
		return r.value.round_id && e.set("round_id", Z(r.value.round_id)), e;
	}
	function te(e = "") {
		return `/batches/${Z(r.value.batch_id)}${e}`;
	}
	function G(e) {
		return e instanceof Error ? e.message : String(e);
	}
	function ne(e) {
		let t = new Map(u.value.map((e) => [Z(e.id), e]));
		if (Array.isArray(e)) for (let n of e) {
			let e = Q(n);
			t.set(Z(e.id), e);
		}
		u.value = [...t.values()].sort((e, t) => Number(t.round_no) - Number(e.round_no));
	}
	let re = O(() => kn(o.value?.summary || o.value?.counts)), K = O(() => Q(o.value?.control)), q = O(() => K.value.revision ?? o.value?.control_revision), ie = O(() => ["ended", "completed"].includes(String(K.value.state || o.value?.control_state))), J = O(() => !!(K.value.paused || o.value?.is_paused)), ae = O(() => p.value.length > 0), oe = O(() => s.value?.page?.has_more && s.value.page.next_cursor || null), se = O(() => i.value && r.value.view === "detail" && (!ie.value || !!m.value || !!K.value.pending)), Y = O(() => Object.hasOwn(ln, On(o.value)));
	function ce(e) {
		return !o.value || b.value || T.value || ie.value || K.value.pending ? !0 : e === "pause" ? J.value : e === "resume" ? !J.value : Q(o.value.capabilities || Q(o.value.operation).capabilities)[e] === !1;
	}
	function le(e = !1) {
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
					for (let e of n.items) An(e);
					s.value = n;
				}
			} catch (e) {
				U("targets", a) && (S.value = G(e));
			} finally {
				U("targets", a) && (_.value = !1);
			}
		})();
		return N = o, P = n, o.finally(() => {
			N === o && (N = null, P = "");
		});
	}
	function ue(e = !1, n = !e && !!c.value) {
		if (!i.value || r.value.view !== "detail" || !h.value || !Y.value) return Promise.resolve();
		let a = z();
		if (F && I === a) return n || (v.value = !0), F;
		let s = ie.value || Q(o.value?.selected_round).state === "completed", l = s && c.value?.phase === "completed" && c.value.summary_revision === o.value?.summary_revision && A === q.value;
		if (!e && (l || !s && (c.value || w.value) && t.now() - D < 1e4)) return Promise.resolve();
		let u = H("report"), d = q.value, f = o.value?.summary_revision;
		v.value = !n || !c.value;
		let p = !1, m, g;
		return m = (async () => {
			try {
				let e = await t.api.request(`${te("/report")}?${W()}`, { signal: u.controller.signal });
				if (!U("report", u)) return;
				c.value = e, w.value = "", A = d, p = (ie.value || Q(o.value?.selected_round).state === "completed") && (f !== o.value?.summary_revision || d !== q.value);
			} catch (e) {
				U("report", u) && (w.value = G(e));
			} finally {
				U("report", u) && (v.value = !1, D = t.now());
			}
			p && (F === g && (F = null, I = ""), ue(!1, !0));
		})(), g = m.finally(() => {
			F === g && (F = null, I = "");
		}), F = g, I = a, g;
	}
	function de() {
		return !i.value || r.value.view !== "detail" || !Y.value ? Promise.resolve() : (h.value = !0, ue(!!w.value));
	}
	function fe() {
		h.value = !1, ee("report"), v.value = !1;
	}
	function pe(e = !1) {
		if (E || !i.value || r.value.view !== "detail" || !r.value.batch_id) return Promise.resolve();
		let t = e || !o.value;
		if (j && M === z()) return t && (g.value = !0), j;
		M = z();
		let n = X(e).finally(() => {
			j === n && (j = null, M = "");
		});
		return j = n, n;
	}
	async function X(e = !1) {
		if (E || !i.value || r.value.view !== "detail" || !r.value.batch_id) return;
		let n = e || !o.value, a = H("detail");
		g.value = n, e && (x.value = "");
		try {
			let n = await t.api.request(`${te()}?${W()}`, { signal: a.controller.signal });
			if (!U("detail", a)) return;
			x.value = "";
			let r = o.value?.summary_revision;
			if (o.value = n, ne(n.rounds_head), n.selected_round && ne([n.selected_round]), k || (d.value = typeof n.rounds_next_cursor == "string" ? n.rounds_next_cursor : null), m.value) {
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
			U("detail", a) && (x.value = G(e));
		} finally {
			U("detail", a) && (g.value = !1);
		}
	}
	async function me() {
		if (!i.value || r.value.view !== "detail" || !d.value || y.value) return;
		let e = H("rounds");
		y.value = !0;
		try {
			let n = new URLSearchParams({
				page_size: "20",
				cursor: d.value
			}), r = await t.api.request(`${te("/rounds")}?${n}`, { signal: e.controller.signal });
			U("rounds", e) && (ne(r.items), d.value = r.page.has_more && r.page.next_cursor || null, k = !0);
		} catch (n) {
			if (U("rounds", e)) {
				let e = G(n);
				t.callbacks.notify(/失败|错误/.test(e) ? e : `加载更多轮次失败：${e}`);
			}
		} finally {
			U("rounds", e) && (y.value = !1);
		}
	}
	function he(e, n = !1) {
		n || (p.value = []), r.value = {
			...r.value,
			...e
		}, t.callbacks.updateNavigation(e);
	}
	async function ge() {
		oe.value && !_.value && (p.value.push(r.value.cursor || ""), he({ cursor: oe.value }, !0));
	}
	async function _e() {
		ae.value && !_.value && he({ cursor: p.value.pop() || "" }, !0);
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
		return (e === "unsuccessful" ? si : [e]).reduce((e, t) => e + (re.value[t] || 0), 0);
	}
	function Te() {
		T.value = null;
	}
	async function Ee(e) {
		if (!(b.value || E || !i.value || r.value.view !== "detail" || e.navigationKey !== V())) {
			b.value = !0, T.value = null;
			try {
				let n = await t.intents.submit(e.intentScope, e.path, e.body);
				if (t.callbacks.notify(e.kind === "retry" ? "重跑已受理，正在按固定时点的结果准备新轮次。" : "控制请求已受理，正在读取批次最新状态。"), E || e.navigationKey !== V()) return;
				e.kind === "retry" && (m.value = Z(n.round_id || n.id), Ce()), await pe(!0);
			} catch (n) {
				if (!E && e.navigationKey === V()) {
					let r = G(n);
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
		let e = T.value;
		e && await Ee(e);
	}
	async function Oe(e) {
		if (!o.value || b.value || T.value) return;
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
					states: e === "unsuccessful" ? [...si] : [e]
				},
				retry_mode: "automatic"
			}
		};
		i >= 10 || e === "unsuccessful" ? T.value = c : await Ee(c);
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
		]).reduce((e, t) => e + (re.value[t] || 0), 0), c = {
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
				expected_control_revision: K.value.revision ?? o.value?.control_revision,
				scope: !t && a ? {
					kind: "round",
					round_id: a
				} : { kind: "batch" }
			}
		};
		t ? await Ee(c) : T.value = c;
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
		i.value = e, e || (ee("detail", "targets", "report", "rounds"), g.value = !1, _.value = !1, v.value = !1, y.value = !1, T.value = null);
	}
	return a(e, (e) => {
		JSON.stringify(e) !== JSON.stringify(r.value) && (p.value = [], r.value = { ...e });
	}, {
		deep: !0,
		flush: "sync"
	}), a(() => r.value.view, (e) => {
		e !== "detail" && (fe(), je(!1));
	}, { flush: "sync" }), a(() => [
		z(),
		B(),
		r.value.cursor || "",
		r.value.batch_id
	], (e, t) => {
		T.value = null, !t || e[0] !== t[0] ? (e[3] !== t?.[3] && (h.value = !1), ee("detail", "targets", "report", "rounds"), o.value = null, s.value = null, c.value = null, u.value = [], d.value = null, k = !1, D = 0, A = void 0, x.value = "", w.value = "", S.value = "", g.value = !1, _.value = !1, v.value = !1, y.value = !1, Ce(), p.value = [], m.value = null, pe()) : (e[1] !== t[1] && (Ce(), p.value = []), s.value = null, le());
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
		counts: re,
		ended: ie,
		paused: J,
		needsPolling: se,
		hasReport: Y,
		hasPrevious: ae,
		nextCursor: oe,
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
		return (e, t) => n.value.length ? (r(), R("div", li, [(r(!0), R(g, null, s(n.value, (e) => (r(), R("section", {
			key: e.title,
			class: "bulk-business-group"
		}, [S("header", ui, [S("h4", null, k(e.title), 1), S("span", null, k(e.title === "国家查询项" ? "项" : "账号数"), 1)]), S("dl", di, [(r(!0), R(g, null, s(e.items, (e) => (r(), R("div", { key: e.title }, [S("dt", null, k(e.title), 1), S("dd", null, k(D($)(e.value)), 1)]))), 128))])]))), 128))])) : (r(), R("p", fi, "暂无已确认的功能统计。"));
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
		let t = e, n = O(() => Object.hasOwn(ln, String(t.report.operation_key))), i = O(() => Q(t.report.totals)), a = O(() => Q(t.report.duration)), o = O(() => Q(t.report.at_refresh)), c = O(() => Q(t.report.offers)), l = O(() => t.report.phase === "completed"), u = O(() => t.report.operation_key === "plan_check"), f = O(() => un(t.report.plans).sort((e, t) => e.plan === "unknown" ? 1 : t.plan === "unknown" ? -1 : (fn(t.accounts) || 0) - (fn(e.accounts) || 0))), m = O(() => un(c.value.by_plan).sort((e, t) => (fn(t.accounts) || 0) - (fn(e.accounts) || 0) || vn(e.plan).localeCompare(vn(t.plan)))), h = O(() => Math.max(0, ...f.value.map((e) => fn(e.accounts) || 0))), v = O(() => Math.max(0, ...m.value.map((e) => fn(e.accounts) || 0))), y = O(() => Sn(t.report.business_summary)), b = [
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
			"aria-label": D(dn)(e.report.operation_key) + "报告"
		}, [S("h3", null, k(D(dn)(e.report.operation_key)) + "报告", 1), S("p", hi, k(D(mn)(e.report)) + " · " + k(e.report.phase === "preparing" ? "账号名单准备中，固定后生成报告。" : "该轮名单未固定，无法生成账号统计。"), 1)], 8, mi)) : n.value ? (r(), R("section", gi, [
			S("header", _i, [S("div", null, [S("div", vi, [S("h3", yi, k(D(dn)(e.report.operation_key)) + k(l.value ? "完成报告" : "实时报告"), 1), S("span", { class: _(["bulk-report-phase", { "is-completed": l.value }]) }, k(l.value ? "已完成" : e.report.phase === "preparing" ? "名单准备中" : "统计更新中"), 3)]), S("p", null, k(D(mn)(e.report)) + " · " + k(D($)(i.value.accounts)) + " 个账号", 1)]), S("span", bi, "更新于 " + k(e.formatDateTime(e.report.generated_at)), 1)]),
			D(Q)(e.report.projection).state && D(Q)(e.report.projection).state !== "current" ? (r(), R("p", xi, k(D(Q)(e.report.projection).state === "failed" ? "结果汇总暂时失败，以下统计尚未收齐，请稍后刷新。" : "执行结果正在汇总，以下统计尚未收齐。"), 1)) : p("", !0),
			S("dl", Si, [(r(), R(g, null, s(b, ([e, t, n]) => S("div", {
				key: t,
				class: _(["bulk-report-metric", n])
			}, [S("dt", null, k(e), 1), S("dd", null, [z(k(D($)(i.value[t])), 1), T[0] ||= S("span", null, "个", -1)])], 2)), 64))]),
			S("div", Ci, [
				S("span", null, "已结束 " + k(D($)(i.value.completed)) + " / " + k(D($)(i.value.accounts)) + " 个", 1),
				S("span", null, "未执行 " + k(D($)(i.value.not_executed)) + " 个", 1),
				S("span", null, "已取消 " + k(D($)(i.value.cancelled)) + " 个", 1)
			]),
			S("div", wi, [S("section", Ti, [
				S("div", Ei, [T[1] ||= S("h4", null, "账号执行耗时", -1), S("span", null, "已结束样本 " + k(D($)(a.value.sample_count)) + " 个", 1)]),
				S("dl", Di, [
					S("div", Oi, [T[2] ||= S("dt", null, "平均耗时", -1), S("dd", null, k(D(pn)(a.value.avg_seconds)), 1)]),
					S("div", null, [T[3] ||= S("dt", null, "最快", -1), S("dd", null, k(D(pn)(a.value.min_seconds)), 1)]),
					S("div", null, [T[4] ||= S("dt", null, "最慢", -1), S("dd", null, k(D(pn)(a.value.max_seconds)), 1)])
				]),
				S("p", ki, [z(" 从账号开始执行到结束，" + k(u.value ? "含自动刷新及链内等待" : "含链内等待") + "，不含开始前排队。", 1), (D(fn)(a.value.missing_count) || 0) > 0 ? (r(), R(g, { key: 0 }, [z(k(D($)(a.value.missing_count)) + " 个已结束账号缺少有效耗时，未计入均值。", 1)], 64)) : D(fn)(a.value.sample_count) === 0 ? (r(), R(g, { key: 1 }, [z(" 暂无有效耗时样本。")], 64)) : p("", !0)])
			]), u.value ? (r(), R("section", Ai, [
				T[8] ||= S("div", { class: "bulk-report-section-head" }, [S("h4", null, "AT 检查与自动刷新"), S("span", null, "按账号去重")], -1),
				S("dl", ji, [(r(), R(g, null, s(x, ([e, t]) => S("div", {
					key: t,
					class: "bulk-report-minor"
				}, [S("dt", null, k(e), 1), S("dd", null, [z(k(D($)(o.value[t])), 1), T[5] ||= S("span", null, "个", -1)])])), 64))]),
				S("dl", Mi, [(r(), R(g, null, s(C, ([e, t, n]) => S("div", {
					key: t,
					class: _(["bulk-report-minor", n])
				}, [S("dt", null, k(e), 1), S("dd", null, [z(k(D($)(o.value[t])), 1), T[6] ||= S("span", null, "个", -1)])], 2)), 64))]),
				S("p", Ni, [
					D(fn)(o.value.not_needed_accounts) === null ? p("", !0) : (r(), R(g, { key: 0 }, [z("未触发刷新 " + k(D($)(o.value.not_needed_accounts)) + " 个 · ", 1)], 64)),
					z("刷新状态待确认 " + k(D($)(o.value.unknown_accounts)) + " 个", 1),
					D(fn)(o.value.not_executed_accounts) === null ? p("", !0) : (r(), R(g, { key: 1 }, [z(" · 未开始执行 " + k(D($)(o.value.not_executed_accounts)) + " 个", 1)], 64)),
					T[7] ||= z("。待确认含执行中尚无结果及历史证据缺失；触发原因可能重叠，远端拒绝不等于本地过期。 ", -1)
				])
			])) : (r(), R("section", Pi, [T[9] ||= S("div", { class: "bulk-report-section-head" }, [S("h4", null, "功能统计"), S("span", null, "当前查看范围")], -1), d(pi, { groups: y.value }, null, 8, ["groups"])]))]),
			u.value ? (r(), R("div", Fi, [S("section", Ii, [
				T[13] ||= S("div", { class: "bulk-report-section-head" }, [S("div", null, [S("h4", null, "优惠结果"), S("p", null, "统计本次查到的可用优惠，按账号去重")])], -1),
				S("dl", Li, [(r(), R(g, null, s(w, ([e, t, n]) => S("div", {
					key: t,
					class: _(["bulk-report-metric", { "is-accent": t === "with_offer_accounts" }])
				}, [
					S("dt", null, k(e), 1),
					S("dd", null, [z(k(D($)(c.value[t])), 1), T[10] ||= S("span", null, "个", -1)]),
					S("small", null, k(n), 1)
				], 2)), 64))]),
				S("div", Ri, [(r(!0), R(g, null, s(m.value, (e) => (r(), R("div", {
					key: String(e.plan),
					class: "bulk-report-offer-row"
				}, [
					S("div", zi, [S("strong", null, k(D(vn)(e.plan)), 1), S("span", null, [S("b", null, k(D($)(e.accounts)), 1), T[11] ||= z(" 个账号", -1)])]),
					S("span", Bi, [S("span", { style: N({ width: D(bn)(e.accounts, v.value) }) }, null, 4)]),
					S("dl", Vi, [(r(!0), R(g, null, s(D(un)(e.kinds), (e) => (r(), R("div", { key: String(e.kind) }, [S("dt", null, k(D(yn)(e.kind)), 1), S("dd", null, [z(k(D($)(e.accounts)), 1), T[12] ||= S("span", null, "个", -1)])]))), 128))])
				]))), 128)), m.value.length ? p("", !0) : (r(), R("p", Hi, k(D(fn)(c.value.with_offer_accounts) === 0 ? "本次尚未查到可用优惠。" : "暂无优惠套餐明细。"), 1))]),
				T[14] ||= S("p", { class: "bulk-report-note" }, "同一账号可符合多个套餐或优惠，分项数量可能重叠。", -1)
			]), S("section", Ui, [
				T[16] ||= S("div", { class: "bulk-report-section-head" }, [S("div", null, [S("h4", null, "当前订阅套餐"), S("p", null, "本次查询确认的套餐状态")])], -1),
				S("dl", Wi, [(r(!0), R(g, null, s(f.value, (e) => (r(), R("div", {
					key: String(e.plan),
					class: _({ "is-unknown": e.plan === "unknown" })
				}, [S("dt", null, k(D(vn)(e.plan)), 1), S("dd", null, [S("span", null, [z(k(D($)(e.accounts)), 1), T[15] ||= S("small", null, "个", -1)]), S("span", {
					class: _(["bulk-report-rail", { "is-muted": e.plan === "unknown" }]),
					"aria-hidden": "true"
				}, [S("span", { style: N({ width: D(bn)(e.accounts, h.value) }) }, null, 4)], 2)])], 2))), 128)), f.value.length ? p("", !0) : (r(), R("div", Gi, "暂无套餐结果。"))]),
				T[17] ||= S("p", { class: "bulk-report-note" }, "“尚未确认”包含待完成、失败或缺少套餐记录的账号。", -1)
			])])) : p("", !0),
			u.value && y.value.length ? (r(), R("details", Ki, [T[18] ||= S("summary", null, [z("更多查询统计"), S("span", null, "展开查看")], -1), d(pi, { groups: y.value }, null, 8, ["groups"])])) : p("", !0)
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
		return (t, a) => n.value ? (r(), R(g, { key: 0 }, [e.report && e.report.operation_key === e.operationKey ? (r(), x(qi, {
			key: 0,
			report: e.report,
			"format-date-time": e.formatDateTime
		}, null, 8, ["report", "format-date-time"])) : (r(), R("section", {
			key: 1,
			class: "bulk-plan-report bulk-report-placeholder",
			"aria-label": i.value
		}, [S("h3", null, k(i.value), 1), e.error ? p("", !0) : (r(), R("p", Yi, "正在汇总本次执行结果…"))], 8, Ji)), e.error ? (r(), R("div", Xi, [S("p", Zi, k(e.error), 1), S("button", {
			type: "button",
			class: "jobs-tb-btn",
			"data-bulk-action": "report-refresh",
			disabled: e.loading,
			onClick: a[0] ||= E((t) => e.onRetry(), ["stop"])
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
		let o = e, l = n, u = L(null), f = C(o.items), m = O(() => f.value.map(Nn)), h = O(() => m.value.filter((e) => o.selected.has(e.id)).length), v = L(!1), y = O(() => [.../* @__PURE__ */ new Set([...o.resultStates, ...o.resultState ? [o.resultState] : []])]);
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
		}, [e.error ? (r(), R("div", ta, [z(k(e.error) + " ", 1), S("button", {
			type: "button",
			class: "ui-link",
			onClick: n[0] ||= (e) => l("retry")
		}, "重试读取明细")])) : p("", !0), S("div", na, [S("table", ra, [S("thead", null, [S("tr", null, [
			S("th", ia, [S("input", {
				type: "checkbox",
				"data-select-page": "",
				"aria-label": "选择当前页目标",
				disabled: !m.value.length,
				checked: m.value.length > 0 && h.value === m.value.length,
				indeterminate: h.value > 0 && h.value < m.value.length,
				onChange: n[1] ||= (e) => l("selectPage", H(e))
			}, null, 40, aa)]),
			n[11] ||= S("th", null, "ID", -1),
			n[12] ||= S("th", null, "账号", -1),
			S("th", null, [e.resultStates.length ? (r(), x(V, {
				key: 0,
				label: "结果状态",
				"trigger-label": "结果 / 阶段",
				active: !!e.resultState,
				summary: D(Dn)(e.resultState),
				open: v.value,
				"onUpdate:open": n[6] ||= (e) => v.value = e
			}, {
				default: i(() => [S("fieldset", oa, [
					n[10] ||= S("legend", { class: "ui-sr-only" }, "结果状态", -1),
					S("label", sa, [
						S("input", {
							type: "radio",
							name: "bulk-target-state",
							value: "",
							checked: !e.resultState,
							onChange: n[2] ||= (e) => b(""),
							onClick: n[3] ||= (e) => T("", e)
						}, null, 40, ca),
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
						}, null, 40, la),
						S("span", null, k(D(Dn)(t)), 1),
						S("strong", null, k(e.resultCounts[t] || 0), 1)
					]))), 128))
				]), S("div", ua, [S("button", {
					type: "button",
					disabled: !e.resultState,
					onClick: n[4] ||= (e) => b("")
				}, "清除此列", 8, da), S("button", {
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
			S("td", pa, [S("input", {
				type: "checkbox",
				"data-bulk-target": t.id,
				"aria-label": "选择账号 " + t.account,
				checked: e.selected.has(t.id),
				onChange: (e) => l("toggle", t.id, H(e))
			}, null, 40, ma)]),
			S("td", ha, [S("button", {
				type: "button",
				class: "bulk-cell-detail",
				"aria-label": "查看完整账号 ID：" + t.accountId,
				onClick: (e) => P(t, e)
			}, "#" + k(t.accountId), 9, ga)]),
			S("td", _a, [S("button", {
				type: "button",
				class: "bulk-cell-detail",
				title: t.account,
				onClick: (e) => P(t, e)
			}, k(t.account), 9, va)]),
			S("td", ya, [S("div", ba, [S("span", { class: _(["ui-badge bulk-badge", `ui-badge--${D(En)(t.stateKey)}`]) }, k(t.state), 3), t.stage && !["—", "-"].includes(t.stage) ? (r(), R("button", {
				key: 0,
				type: "button",
				class: "bulk-cell-detail bulk-target-stage",
				onClick: (e) => P(t, e)
			}, k(t.stage), 9, xa)) : p("", !0)])]),
			S("td", Sa, [d(B, {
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
				}, k(t.summaryShort), 9, Ca)]),
				_: 2
			}, 1032, ["text", "title"])]),
			S("td", wa, [t.reason ? (r(), x(B, {
				key: 0,
				text: t.reasonShort,
				title: t.reason
			}, {
				default: i(() => [S("button", {
					type: "button",
					class: "bulk-cell-detail",
					title: t.reason,
					onClick: (e) => P(t, e)
				}, k(t.reasonShort), 9, Ta)]),
				_: 2
			}, 1032, ["text", "title"])) : (r(), R(g, { key: 1 }, [z("—")], 64))]),
			S("td", Ea, [S("div", Da, [t.taskId ? (r(), R("button", {
				key: 0,
				type: "button",
				class: "ui-link",
				"data-owned-task": "",
				onClick: (e) => ee(t.taskId, t.runId)
			}, "查看执行", 8, Oa)) : (r(), R("span", ka, "尚未创建执行")), t.blockerTaskId ? (r(), R("button", {
				key: 2,
				type: "button",
				class: "ui-link",
				"data-blocker-task": "",
				title: "查看占用任务（其他执行）",
				onClick: (e) => ee(t.blockerTaskId)
			}, "查看占用", 8, Aa)) : p("", !0)])])
		], 8, fa))), 128)), m.value.length ? p("", !0) : (r(), x(U, {
			key: 0,
			colspan: 7,
			loading: e.loading,
			"loading-title": "正在读取账号明细…",
			title: "当前条件下没有目标",
			text: "更改结果筛选不会改变本批固定名单。"
		}, null, 8, ["loading"]))])])])], 8, ea), d(D(ve), {
			open: j.value,
			"onUpdate:open": n[8] ||= (e) => j.value = e
		}, {
			default: i(() => [d(D(je), null, {
				default: i(() => [d(D(Ae), { class: "bulk-vue-overlay" }), d(D(De), {
					class: "bulk-vue-dialog",
					onEscapeKeyDown: n[7] ||= (e) => {
						e.preventDefault(), I();
					},
					onCloseAutoFocus: F
				}, {
					default: i(() => [
						d(D(Me), null, {
							default: i(() => [...n[16] ||= [z("账号执行详情", -1)]]),
							_: 1
						}),
						d(D(Oe), null, {
							default: i(() => [z(k(M.value?.account) + " · 账号 #" + k(M.value?.accountId), 1)]),
							_: 1
						}),
						M.value ? (r(), R("dl", ja, [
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
						d(D(ye), {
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
}, yo = { class: "bulk-report-dialog-heading" }, bo = { id: "bulkReportDialogTitle" }, xo = { id: "bulkReportDialogDescription" }, So = { class: "bulk-actions" }, Co = ["disabled"], wo = ["aria-busy"], To = { class: "bulk-vue-dialog-actions" }, Eo = /*#__PURE__*/ I(/* @__PURE__ */ t({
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
		let l = t, u = c, f = ci(() => l.navigation, l.deps, l.visible ?? l.navigation.view === "detail"), { navigation: h, detail: v, targets: b, report: C, reportOpen: w, rounds: T, roundsCursor: A, selected: j, pendingRound: M, loading: N, targetsLoading: P, reportLoading: F, roundsLoading: I, writing: B, error: V, targetError: U, reportError: ee, confirmation: W, counts: te, ended: G, paused: ne, hasReport: re, hasPrevious: K, nextCursor: q } = f, ie = O(() => v.value?.name || v.value?.title || "批次详情"), J = L(null), ae = L(), oe = L("failed"), se = L(l.visible ?? l.navigation.view === "detail"), Y = O(() => w.value && se.value && h.value.view === "detail");
		he(ae, () => Y.value, () => se.value && h.value.view === "detail");
		let ce = O(() => [
			"success",
			"partial_success",
			"failed",
			"not_executed",
			"cancelled"
		].reduce((e, t) => e + (te.value[t] || 0), 0)), le = O(() => [
			"pending_submit",
			"waiting_account",
			"queued",
			"running",
			"waiting"
		].reduce((e, t) => e + (te.value[t] || 0), 0)), ue = O(() => T.value.find((e) => e.id === h.value.round_id)), de = O(() => !!(Q(v.value?.selection_summary).query || v.value?.query_spec || Q(v.value?.selection).query_spec)), fe = [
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
			let t = ae.value;
			if (!t || e.target !== t) return;
			let n = t.getBoundingClientRect();
			(e.clientX < n.left || e.clientX > n.right || e.clientY < n.top || e.clientY > n.bottom) && Se();
		}
		function we(e) {
			se.value = e, f.setVisible(e), e || (J.value?.close(), ge = null);
		}
		return a(() => l.visible, (e) => {
			e !== void 0 && we(e);
		}, { flush: "sync" }), a(() => [
			h.value.batch_id,
			h.value.round_id,
			h.value.result_state,
			h.value.view
		], () => {
			J.value?.close(), ge = null;
		}), n({
			batchName: ie,
			error: V,
			refresh: f.refresh,
			showReport: xe,
			setVisible: we,
			needsRefresh: f.needsPolling
		}), (e, n) => (r(), R("div", {
			class: "bulk-detail-owner",
			"aria-busy": D(N)
		}, [
			D(V) ? (r(), R("p", Pa, [z(k(D(V)) + " ", 1), S("button", {
				type: "button",
				class: "bulk-link",
				onClick: n[0] ||= (e) => D(f).refresh(!0)
			}, "重试读取批次")])) : p("", !0),
			D(v) ? (r(), R("section", Fa, [
				S("div", Ia, [S("div", La, [
					S("span", { class: _(["ui-badge bulk-badge", `ui-badge--${D(En)(D(ne) ? "paused" : D(Q)(D(v).control).state || D(v).control_state || D(v).state)}`]) }, k(D(Dn)(D(ne) ? "paused" : D(Q)(D(v).control).state || D(v).control_state || D(v).state)), 3),
					S("span", null, k(D(dn)(D(On)(D(v)))), 1),
					S("span", null, "创建于 " + k(t.deps.callbacks.formatDateTime(D(v).created_at)), 1),
					S("details", Ra, [n[17] ||= S("summary", null, "范围与设置", -1), S("dl", null, [
						n[14] ||= S("dt", null, "名单生成", -1),
						S("dd", null, k(t.deps.callbacks.formatDateTime(D(Q)(D(v).selection_summary).selection_at || D(v).selection_at)), 1),
						n[15] ||= S("dt", null, "配置版本", -1),
						S("dd", null, k(D(Q)(D(v).effective_settings).config_revision || D(v).config_revision || "—"), 1),
						n[16] ||= S("dt", null, "结果更新", -1),
						S("dd", null, k(t.deps.callbacks.formatDateTime(D(v).projected_at)), 1)
					])]),
					D(Q)(D(v).projection).state && D(Q)(D(v).projection).state !== "current" ? (r(), R("span", za, "汇总同步中")) : p("", !0)
				]), S("div", Ba, [
					S("label", Va, [n[19] ||= S("span", { class: "bulk-sr-only" }, "结果视图", -1), S("select", {
						value: D(h).round_id || "current",
						"aria-label": "结果视图",
						onChange: n[1] ||= (e) => D(f).setRound(e.target.value)
					}, [
						n[18] ||= S("option", { value: "current" }, "当前结果", -1),
						(r(!0), R(g, null, s(D(T), (e) => (r(), R("option", {
							key: String(e.id),
							value: String(e.id)
						}, k(Number(e.round_no) === 1 ? "首轮" : "重跑 " + (Number(e.round_no) - 1)) + " · " + k(D(Dn)(e.state)) + " · " + k(e.target_count == null ? "准备中" : D($)(e.target_count) + " 个"), 9, Ua))), 128)),
						D(h).round_id && !ue.value ? (r(), R("option", {
							key: 0,
							value: D(h).round_id
						}, "所选轮次 #" + k(D(h).round_id), 9, Wa)) : p("", !0)
					], 40, Ha)]),
					S("button", {
						type: "button",
						class: "jobs-tb-btn",
						"data-bulk-action": "more-rounds",
						disabled: !D(A) || D(I),
						onClick: n[2] ||= (...e) => D(f).moreRounds && D(f).moreRounds(...e)
					}, "更多轮次", 8, Ga),
					D(re) ? (r(), R("button", {
						key: 0,
						type: "button",
						class: "jobs-tb-btn",
						"data-bulk-action": "view-report",
						onClick: xe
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
						disabled: !de.value,
						onClick: n[4] ||= (e) => D(f).copyBatch(!1)
					}, "复制条件新建", 8, Ka)
				])]),
				S("div", qa, [S("div", Ja, [S("p", Ya, [
					S("strong", null, "已结束 " + k(D($)(ce.value)) + " / " + k(D($)(D(v).target_count)) + " 个", 1),
					!D(G) && !D(ne) ? (r(), R("span", Xa, k(D($)(le.value)) + " 个进行中", 1)) : p("", !0),
					ue.value?.completion_reason === "cancelled_before_freeze" ? (r(), R("span", Za, "本轮在名单生成前取消，当前结果未改变。")) : D(h).round_id ? (r(), R("span", Qa, "仅展示该轮名单及执行结果。")) : (r(), R("span", $a, "每个账号保留最近一轮结果"))
				]), D(ne) && !D(G) ? (r(), R("p", eo, "未开始的账号等待继续，已开始的账号继续收尾。")) : p("", !0)]), D(G) ? p("", !0) : (r(), R("div", to, [(r(), R(g, null, s(me, ([e, t, n]) => (r(), R(g, { key: e }, [!(e === "pause" && D(ne)) && (e !== "resume" || D(ne)) ? (r(), R("button", {
					key: 0,
					type: "button",
					class: _(["jobs-tb-btn", { "jobs-tb-btn--danger": ["cancel", "stop"].includes(n) }]),
					"data-bulk-action": n,
					disabled: D(f).controlDisabled(e),
					onClick: (t) => ye(e, t)
				}, k(t), 11, no)) : p("", !0)], 64))), 64))]))]),
				S("div", ro, [
					S("div", io, [n[20] ||= S("span", null, "账号总数", -1), S("strong", null, k(D($)(D(v).target_count)), 1)]),
					S("div", ao, [n[21] ||= S("span", null, "进行中", -1), S("strong", null, k(le.value), 1)]),
					S("div", oo, [n[22] ||= S("span", null, "成功", -1), S("strong", null, k(D(te).success || 0), 1)]),
					S("div", so, [n[23] ||= S("span", null, "未成功", -1), S("strong", null, k(D(f).retryCount("unsuccessful")), 1)])
				]),
				d(pi, { metrics: D(v).business_summary || D(v).metrics }, null, 8, ["metrics"])
			])) : p("", !0),
			S("section", co, [
				S("div", lo, [S("h3", null, [
					n[24] ||= z("账号明细 ", -1),
					S("span", null, k(D(j).size ? "已选 " + D(j).size + " 个（可跨页）" : ""), 1),
					S("button", {
						type: "button",
						class: "bulk-link",
						disabled: !D(j).size,
						onClick: n[5] ||= (...e) => D(f).clearSelection && D(f).clearSelection(...e)
					}, "清空选择", 8, uo)
				]), S("div", fo, [
					o(S("select", {
						"onUpdate:modelValue": n[6] ||= (e) => oe.value = e,
						"aria-label": "重跑范围"
					}, [(r(), R(g, null, s(X, ([e, t]) => S("option", {
						key: e,
						value: e
					}, k(t), 9, po)), 64))], 512), [[m, oe.value]]),
					S("button", {
						type: "button",
						class: "jobs-tb-btn jobs-tb-btn--primary",
						"data-bulk-action": "retry",
						disabled: D(B) || !!D(W) || !D(f).retryCount(oe.value),
						onClick: n[7] ||= (e) => ve(oe.value, e)
					}, "重跑" + k(X.find((e) => e[0] === oe.value)?.[1]) + " (" + k(D(f).retryCount(oe.value)) + ")", 9, mo),
					S("button", {
						type: "button",
						class: "jobs-tb-btn",
						"data-bulk-action": "retry-selected",
						disabled: D(B) || !!D(W) || !D(j).size,
						onClick: n[8] ||= (e) => ve("selected", e)
					}, "重跑勾选" + k(D(j).size ? " (" + D(j).size + ")" : ""), 9, ho)
				])]),
				D(M) ? (r(), R("p", go, "新轮次 #" + k(D(M)) + " 正在准备名单。", 1)) : p("", !0),
				S("div", _o, [S("span", vo, "共 " + k(D($)(D(v)?.target_count)) + " 个账号 · 当前页 " + k(D(b)?.items.length || 0) + " 个", 1), d(H, {
					items: pe.value,
					onRemove: n[9] ||= (e) => D(f).setFilter("")
				}, null, 8, ["items"])]),
				d(Ma, {
					ref_key: "targetTable",
					ref: J,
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
					"result-states": fe,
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
				d(Ye, {
					"has-previous": D(K),
					"next-cursor": D(q),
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
				ref: ae,
				class: "bulk-page bulk-report-dialog",
				"data-bulk-report-dialog": "",
				"aria-labelledby": "bulkReportDialogTitle",
				"aria-describedby": "bulkReportDialogDescription",
				onCancel: E(Se, ["prevent"]),
				onClick: Ce
			}, [S("header", yo, [S("div", null, [S("h2", bo, k(D(dn)(D(On)(D(v)))) + "报告", 1), S("p", xo, k(ie.value) + " · 批次 #" + k(D(h).batch_id) + " · " + k(D(h).round_id ? "所选轮次" : "当前结果"), 1)]), S("div", So, [S("button", {
				type: "button",
				class: "jobs-tb-btn",
				"data-bulk-report-close": "",
				"aria-label": "关闭批次报告",
				onClick: Se
			}, [...n[25] ||= [z("关闭 ", -1), S("span", { "aria-hidden": "true" }, "×", -1)]]), S("button", {
				type: "button",
				class: "jobs-tb-btn",
				disabled: D(F),
				"data-bulk-action": "report-refresh",
				onClick: n[10] ||= (e) => D(f).refreshReport(!0)
			}, "刷新报告", 8, Co)])]), D(w) ? (r(), R("section", {
				key: 0,
				"data-bulk-plan-report": "",
				class: "bulk-report-dialog-body",
				role: "region",
				"aria-label": "批次报告",
				"aria-busy": D(F)
			}, [d($i, {
				"operation-key": D(On)(D(v)),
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
			])], 8, wo)) : p("", !0)], 544)])),
			d(D(Be), {
				open: !!D(W),
				"onUpdate:open": n[13] ||= (e) => {
					e || D(f).cancelConfirmation();
				}
			}, {
				default: i(() => [d(D(ze), null, {
					default: i(() => [d(D(Re), { class: "bulk-vue-overlay" }), d(D(Fe), {
						class: "bulk-vue-dialog",
						onEscapeKeyDown: n[12] ||= (e) => {
							e.preventDefault(), D(f).cancelConfirmation();
						},
						onCloseAutoFocus: be
					}, {
						default: i(() => [
							d(D(Ve), null, {
								default: i(() => [z(k(D(W)?.title), 1)]),
								_: 1
							}),
							d(D(Le), null, {
								default: i(() => [z(k(D(W)?.description), 1)]),
								_: 1
							}),
							S("p", null, "范围：" + k(D(W)?.scopeLabel) + " · 预计账号：" + k(D(W)?.count) + " 个", 1),
							S("div", To, [d(D(Ie), {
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
}, Po = { class: "bulk-actions" }, Fo = ["aria-current"], Io = { "data-bulk-content": "" }, Lo = /*#__PURE__*/ I(/* @__PURE__ */ t({
	__name: "BulkPageShell",
	props: {
		deps: {},
		initialNavigation: {}
	},
	setup(t, { expose: n }) {
		let i = t, s = C(ko(i.initialNavigation)), l = C(null), u = O(() => l.value ?? s.value), f = C(s.value.view === "list" ? { ...s.value } : {
			tab: "bulk",
			view: "list"
		}), m = L(!1), h = L(!1), g = L(!1), v = L(0), y = C(null), b = L(null), T = L(null), E = L(null), D = !1, A = 0, j = 0, M = !1, N, P = null, I = "", B = O(() => m.value && h.value), V = {
			...i.deps.callbacks,
			navigate: (e, t, n) => {
				Y(e, t, n);
			},
			updateNavigation: (e) => {
				ue(e);
			},
			notify: (e) => {
				v.value++, i.deps.callbacks.notify(e);
			},
			copyBatch: (e, t, n) => {
				de(e, t, n);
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
		}), G = O(() => B.value ? l.value && E.value?.needsRefresh ? 2e3 : s.value.view === "list" ? 7e3 : s.value.view === "create" ? T.value?.needsRefresh ? 2e3 : 0 : E.value?.needsRefresh ? 2e3 : 0 : 0), ne = O(() => s.value.view === "detail" ? E.value?.batchName || "批次详情" : s.value.view === "create" ? "新建批次" : "批量任务");
		function re() {
			h.value = !document.hidden && (i.deps.isVisible?.() ?? !0), B.value || (l.value = null), M !== B.value && (j++, M = B.value), b.value?.setVisible(B.value && s.value.view === "list"), T.value?.setVisible(B.value && s.value.view === "create"), E.value?.setVisible(B.value && (s.value.view === "detail" || !!l.value));
		}
		function K() {
			clearTimeout(N), N = void 0, !D && G.value && (N = setTimeout(() => {
				N = void 0, re(), B.value && q(!1);
			}, G.value));
		}
		async function q(t = !0) {
			if (await e(), D || (re(), !B.value)) return;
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
				P === r && (P = null, I = ""), K();
			}
		}
		async function ie() {
			m.value = !0, await q(!1);
		}
		async function J() {
			await e(), B.value && s.value.view === "detail" && await E.value?.showReport();
		}
		function ae(e) {
			m.value = e, re(), K();
		}
		function oe() {
			return { ...s.value };
		}
		function se(e) {
			s.value.view === "list" && (f.value = { ...s.value }), A++, s.value = ko(e), s.value.view === "list" && (f.value = { ...s.value }), l.value = null;
		}
		async function Y(t, n = {}, r = !1) {
			if (r && t === "detail") {
				let r = ++A;
				if (l.value = ko({
					tab: "bulk",
					view: t,
					...n
				}), m.value = !0, await e(), re(), await E.value?.refresh(!1), D || r !== A || !B.value || !l.value) return;
				if (E.value?.error) {
					let e = E.value.error;
					i.deps.callbacks.notify(/失败|错误/.test(e) ? e : `打开报告失败：${e}`), ce();
					return;
				}
				await E.value?.showReport(), K();
			} else se({
				tab: "bulk",
				view: t,
				...n
			}), m.value = !0, i.deps.onNavigation(oe(), "push"), await q(!1);
		}
		function ce() {
			l.value && (A++, l.value = null, re(), K());
		}
		async function le() {
			await Y("list", f.value);
		}
		async function ue(t) {
			ce(), A++, s.value = ko({
				...s.value,
				...t
			}), i.deps.onNavigation(oe(), Object.keys(t).every((e) => e === "cursor") ? "replace" : "push"), await e(), K();
		}
		async function de(e, t, n = "plan_check", r = "") {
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
			}, await Y("create");
		}
		async function fe(e = !1, t = "plan_check", n) {
			if (!n) {
				V.notify("账号范围未就绪，请返回账号页重试");
				return;
			}
			let r = e ? n.ids.map((e) => Z(typeof e == "number" && Number.isSafeInteger(e) ? String(e) : e)) : [];
			e && !r.length ? V.notify("请先选择账号") : await de(n.query, e ? {
				kind: "ids",
				entity: "account",
				ids: r
			} : null, t, n.name);
		}
		async function pe() {
			await de(i.deps.adapter.normalize(), null);
		}
		async function X(t, n) {
			await e(), T.value?.restoreSelectionRequest(t, n);
		}
		async function me(e) {
			if (g.value) return;
			g.value = !0;
			let t = A;
			try {
				let n = Xe(i.deps.intents, e);
				if (!n) return;
				let r = await i.deps.intents.recover(n);
				if (D || t !== A || !B.value) {
					let e = r.id || r.batch_id || r.round_id;
					V.notify(n.path === "/batches" ? `原批次 #${Z(e)} 已创建` : `原请求回执已找回${e ? "，编号 #" + String(e) : ""}。`);
					return;
				}
				if (n.path === "/selections") y.value = null, await X(n.body, r), await Y("create"), V.notify("已找回原账号范围，新批次使用配置页已保存的设置。");
				else if (n.path === "/batches") {
					try {
						i.deps.storage.removeItem("turb_bulk_selection_v1");
					} catch {}
					await Y("detail", { batch_id: Z(r.id || r.batch_id) });
				} else {
					let e = n.path.match(/^\/batches\/([1-9]\d*)\//);
					e && await Y("detail", { batch_id: e[1] }), V.notify("原请求回执已找回。");
				}
			} catch (e) {
				let t = e instanceof Error ? e.message : String(e);
				i.deps.callbacks.notify(/失败|错误/.test(t) ? t : `找回请求失败：${t}`);
			} finally {
				g.value = !1, v.value++;
			}
		}
		function he() {
			let e = B.value;
			re(), !e && B.value ? q(!1) : K();
		}
		return a(G, K, { flush: "post" }), c(() => {
			re(), document.addEventListener("visibilitychange", he);
		}), w(() => {
			D = !0, clearTimeout(N), document.removeEventListener("visibilitychange", he);
		}), n({
			activate: ie,
			setVisible: ae,
			refresh: q,
			showReport: J,
			navigationState: oe,
			restoreNavigation: se,
			navigate: Y,
			fromAccounts: fe,
			recover: me,
			restoreSelectionRequest: X
		}), (e, t) => (r(), R("div", {
			class: "bulk-page bulk-page-shell",
			"data-bulk-vue": "",
			"data-bulk-view": s.value.view
		}, [
			S("header", jo, [S("h2", Mo, [z(k(ne.value) + " ", 1), s.value.view === "detail" ? (r(), R("span", No, "#" + k(s.value.batch_id), 1)) : p("", !0)]), S("div", Po, [
				s.value.view === "list" ? p("", !0) : (r(), R("button", {
					key: 0,
					type: "button",
					class: "jobs-tb-btn",
					"data-bulk-action": "back-list",
					onClick: t[0] ||= (e) => s.value.view === "detail" ? le() : Y("list")
				}, "批次列表")),
				S("button", {
					type: "button",
					class: "jobs-tb-btn",
					"data-bulk-action": "refresh",
					onClick: t[1] ||= (e) => q(!0)
				}, "刷新"),
				S("button", {
					type: "button",
					class: _(["jobs-tb-btn", s.value.view === "create" ? "is-current" : "jobs-tb-btn--primary"]),
					"aria-current": s.value.view === "create" ? "page" : void 0,
					"data-bulk-action": "new",
					onClick: pe
				}, "新建批次", 10, Fo)
			])]),
			s.value.view === "create" ? p("", !0) : (r(), x(Vn, {
				key: 0,
				pending: te.value,
				disabled: g.value,
				recovering: g.value,
				onRecover: me
			}, null, 8, [
				"pending",
				"disabled",
				"recovering"
			])),
			S("div", Io, [
				o(d(en, {
					ref_key: "list",
					ref: b,
					navigation: s.value,
					deps: U
				}, null, 8, ["navigation"]), [[F, s.value.view === "list"]]),
				o(d(oi, {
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
				o(d(Eo, {
					ref_key: "detail",
					ref: E,
					navigation: u.value,
					deps: W,
					visible: B.value && (s.value.view === "detail" || !!l.value),
					onReportClose: ce
				}, null, 8, ["navigation", "visible"]), [[F, s.value.view === "detail"]])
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
		P(n($i, { ...t }), e);
	}
	return r(t), {
		setView: r,
		destroy() {
			P(null, e);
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
	}, i = Ho(n, r, () => globalThis.crypto?.randomUUID?.() || `bulk-${Date.now()}-${Math.random().toString(36).slice(2)}`), a = A(Lo, {
		initialNavigation: t.navigation,
		deps: {
			api: n,
			intents: i,
			storage: r,
			adapter: ne(t.query),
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
	let a = C(i.view), o = C(), s = A(t({ setup: () => () => n(en, {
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
