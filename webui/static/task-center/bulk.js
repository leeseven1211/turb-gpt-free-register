import { $ as e, A as t, C as n, E as r, F as i, G as a, H as o, K as s, L as c, M as l, R as u, S as d, T as f, Z as p, _ as m, a as h, c as g, d as _, dt as v, et as y, f as b, ft as x, g as S, h as C, it as w, j as T, k as E, l as D, lt as O, m as k, n as A, nt as j, o as M, r as N, s as P, st as F, t as I, ut as L, v as R, x as z } from "./_plugin-vue_export-helper-CBsH_ZoE.js";
import { n as B, r as V, t as ee } from "./ListFilterSummary-BLlZK2hr.js";
import { t as H } from "./TableState-CxHYH8ID.js";
import { c as te, i as U, l as W, o as ne, r as re, s as ie, t as G } from "./queryAdapter-CmYvpGYq.js";
import { t as K } from "./errorLabels-v-c8-umr.js";
import { _ as ae, c as q, d as oe, f as J, g as se, h as Y, l as ce, m as X, o as le, p as ue, s as de, u as fe, v as pe, y as me } from "./PopoverTrigger-CpyrxAhR.js";
import { t as he } from "./useNativeDialog-BgHdu813.js";
// ../../../../../code/personal/gpt/turb-gpt-free-register/frontend/node_modules/reka-ui/dist/Dialog/DialogRoot.js
var [ge, _e] = /*#__PURE__*/ me("DialogRoot"), ve = /* @__PURE__ */ n({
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
		}), i = y(), a = y(), { modal: o, unmountOnHide: s } = w(n);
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
			open: F(r),
			close: () => r.value = !1
		});
	}
}), ye = /* @__PURE__ */ n({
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
		return (r, o) => (i(), S(F(ce), E(t, {
			type: e.as === "button" ? "button" : void 0,
			onClick: o[0] ||= (e) => F(n).onOpenChange(!1)
		}), {
			default: a(() => [u(r.$slots, "default")]),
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
var we = /* @__PURE__ */ n({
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
		let n = e, r = t, o = ge(), { forwardRef: s, currentElement: c } = X();
		return o.titleId ||= oe(void 0, "reka-dialog-title"), o.descriptionId ||= oe(void 0, "reka-dialog-description"), l(() => {
			o.contentElement = c, pe() !== document.body && (o.triggerElement.value = pe());
		}), (t, c) => (i(), S(F(de), {
			"as-child": "",
			loop: "",
			trapped: n.trapFocus,
			present: n.present,
			onMountAutoFocus: c[5] ||= (e) => r("openAutoFocus", e),
			onUnmountAutoFocus: c[6] ||= (e) => r("closeAutoFocus", e)
		}, {
			default: a(() => [d(F(q), E({
				id: F(o).contentId,
				ref: F(s),
				as: e.as,
				"as-child": e.asChild,
				present: n.present,
				"disable-outside-pointer-events": e.disableOutsidePointerEvents,
				role: "dialog",
				"aria-describedby": F(o).descriptionId,
				"aria-labelledby": F(o).titleId,
				"data-state": F(Ce)(F(o).open.value)
			}, t.$attrs, {
				onDismiss: c[0] ||= (e) => F(o).onOpenChange(!1),
				onEscapeKeyDown: c[1] ||= (e) => r("escapeKeyDown", e),
				onFocusOutside: c[2] ||= (e) => r("focusOutside", e),
				onInteractOutside: c[3] ||= (e) => r("interactOutside", e),
				onPointerDownOutside: c[4] ||= (e) => r("pointerDownOutside", e)
			}), {
				default: a(() => [u(t.$slots, "default")]),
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
}), Te = /* @__PURE__ */ n({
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
		let n = e, r = t, s = ge(), c = Y(r), { forwardRef: l, currentElement: d } = X(), f = k(() => n.present ? d.value : void 0);
		J(f);
		let p = k(() => {
			let { present: e, ...t } = n;
			return t;
		});
		return o(() => n.present, (e, t) => {
			!e && t && s.triggerElement.value?.focus();
		}), (t, r) => (i(), S(we, E({
			...p.value,
			...F(c)
		}, {
			ref: F(l),
			present: e.present,
			"trap-focus": F(s).open.value,
			"disable-outside-pointer-events": n.disableOutsidePointerEvents,
			onCloseAutoFocus: r[0] ||= (e) => {
				e.defaultPrevented || (e.preventDefault(), F(s).triggerElement.value?.focus());
			},
			onPointerDownOutside: r[1] ||= (e) => {
				let t = e.detail.originalEvent, n = t.button === 0 && t.ctrlKey === !0;
				(t.button === 2 || n) && e.preventDefault();
			},
			onFocusOutside: r[2] ||= (e) => {
				e.preventDefault();
			}
		}), {
			default: a(() => [u(t.$slots, "default")]),
			_: 3
		}, 16, [
			"present",
			"trap-focus",
			"disable-outside-pointer-events"
		]));
	}
}), Ee = /* @__PURE__ */ n({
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
		let n = e, r = Y(t);
		X();
		let s = ge(), c = y(!1), l = y(!1), d = k(() => {
			let { present: e, ...t } = n;
			return t;
		});
		return o(() => n.present, (e, t) => {
			!e && t && (c.value || s.triggerElement.value?.focus(), c.value = !1, l.value = !1);
		}), (t, n) => (i(), S(we, E({
			...d.value,
			...F(r)
		}, {
			present: e.present,
			"trap-focus": !1,
			"disable-outside-pointer-events": !1,
			onCloseAutoFocus: n[0] ||= (e) => {
				e.defaultPrevented || (c.value || F(s).triggerElement.value?.focus(), e.preventDefault()), c.value = !1, l.value = !1;
			},
			onInteractOutside: n[1] ||= (e) => {
				e.defaultPrevented || (c.value = !0, e.detail.originalEvent.type === "pointerdown" && (l.value = !0));
				let t = e.target;
				F(s).triggerElement.value?.contains(t) && e.preventDefault(), e.detail.originalEvent.type === "focusin" && l.value && e.preventDefault();
			}
		}), {
			default: a(() => [u(t.$slots, "default")]),
			_: 3
		}, 16, ["present"]));
	}
}), De = /* @__PURE__ */ n({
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
		let n = e, r = t, o = ge(), c = Y(r), { forwardRef: l } = X(), d = k(() => n.forceMount || !o.unmountOnHide.value);
		return (t, r) => (i(), S(F(fe), {
			present: F(o).open.value,
			"force-mount": d.value
		}, {
			default: a(({ present: r }) => [F(o).modal.value ? s((i(), S(Te, E({
				key: 0,
				ref: F(l),
				present: !d.value || r
			}, {
				...n,
				...F(c),
				...t.$attrs
			}), {
				default: a(() => [u(t.$slots, "default")]),
				_: 3
			}, 16, ["present"])), [[P, e.forceMount || F(o).unmountOnHide.value || r]]) : s((i(), S(Ee, E({
				key: 1,
				ref: F(l),
				present: !d.value || r
			}, {
				...n,
				...F(c),
				...t.$attrs
			}), {
				default: a(() => [u(t.$slots, "default")]),
				_: 3
			}, 16, ["present"])), [[P, e.forceMount || F(o).unmountOnHide.value || r]])]),
			_: 3
		}, 8, ["present", "force-mount"]));
	}
}), Oe = /* @__PURE__ */ n({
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
		return (e, r) => (i(), S(F(ce), E(t, { id: F(n).descriptionId }), {
			default: a(() => [u(e.$slots, "default")]),
			_: 3
		}, 16, ["id"]));
	}
}), ke = /* @__PURE__ */ n({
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
		let t = e, n = ge(), r = se(t.present);
		return o(() => t.present, (e) => r.value = e), X(), (t, r) => (i(), S(F(ce), {
			as: e.as,
			"as-child": e.asChild,
			"data-state": F(n).open.value ? "open" : "closed",
			style: { "pointer-events": "auto" },
			onPointerdown: r[0] ||= D(() => {}, [
				"left",
				"self",
				"prevent"
			])
		}, {
			default: a(() => [u(t.$slots, "default")]),
			_: 3
		}, 8, [
			"as",
			"as-child",
			"data-state"
		]));
	}
}), Ae = /* @__PURE__ */ n({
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
		let t = e, n = ge(), { forwardRef: r } = X(), o = k(() => t.forceMount || !n.unmountOnHide.value);
		return (t, c) => F(n)?.modal.value ? (i(), S(F(fe), {
			key: 0,
			present: F(n).open.value,
			"force-mount": o.value
		}, {
			default: a(({ present: i }) => [s(d(ke, E(t.$attrs, {
				ref: F(r),
				as: e.as,
				"as-child": e.asChild,
				present: !o.value || i
			}), {
				default: a(() => [u(t.$slots, "default")]),
				_: 3
			}, 16, [
				"as",
				"as-child",
				"present"
			]), [[P, e.forceMount || F(n).unmountOnHide.value || i]])]),
			_: 3
		}, 8, ["present", "force-mount"])) : m("v-if", !0);
	}
}), je = /* @__PURE__ */ n({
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
		return (e, n) => (i(), S(F(le), L(f(t)), {
			default: a(() => [u(e.$slots, "default")]),
			_: 3
		}, 16));
	}
}), Me = /* @__PURE__ */ n({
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
		return X(), (e, r) => (i(), S(F(ce), E(t, { id: F(n).titleId }), {
			default: a(() => [u(e.$slots, "default")]),
			_: 3
		}, 16, ["id"]));
	}
}), [Ne, Pe] = /*#__PURE__*/ me("AlertDialogContent"), Fe = /* @__PURE__ */ n({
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
		let r = e, o = Y(n);
		X();
		let s = y();
		return Pe({ onCancelElementChange: (e) => {
			s.value = e;
		} }), (e, n) => (i(), S(F(De), E({
			...r,
			...F(o)
		}, {
			role: "alertdialog",
			onPointerDownOutside: n[0] ||= D(() => {}, ["prevent"]),
			onInteractOutside: n[1] ||= D(() => {}, ["prevent"]),
			onOpenAutoFocus: n[2] ||= () => {
				t(() => {
					s.value?.focus({ preventScroll: !0 });
				});
			}
		}), {
			default: a(() => [u(e.$slots, "default")]),
			_: 3
		}, 16));
	}
}), Ie = /* @__PURE__ */ n({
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
		let t = e, n = Ne(), { forwardRef: r, currentElement: o } = X();
		return l(() => {
			n.onCancelElementChange(o.value);
		}), (e, n) => (i(), S(F(ye), E(t, { ref: F(r) }), {
			default: a(() => [u(e.$slots, "default")]),
			_: 3
		}, 16));
	}
}), Le = /* @__PURE__ */ n({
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
		return X(), (e, n) => (i(), S(F(Oe), L(f(t)), {
			default: a(() => [u(e.$slots, "default")]),
			_: 3
		}, 16));
	}
}), Re = /* @__PURE__ */ n({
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
		return X(), (e, n) => (i(), S(F(Ae), L(f(t)), {
			default: a(() => [u(e.$slots, "default")]),
			_: 3
		}, 16));
	}
}), ze = /* @__PURE__ */ n({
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
		return (e, n) => (i(), S(F(le), L(f(t)), {
			default: a(() => [u(e.$slots, "default")]),
			_: 3
		}, 16));
	}
}), Be = /* @__PURE__ */ n({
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
		let n = ue(e, t);
		return X(), (e, t) => (i(), S(F(ve), E(F(n), { modal: !0 }), {
			default: a((t) => [u(e.$slots, "default", L(f(t)))]),
			_: 3
		}, 16));
	}
}), Ve = /* @__PURE__ */ n({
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
		return X(), (e, n) => (i(), S(F(Me), L(f(t)), {
			default: a(() => [u(e.$slots, "default")]),
			_: 3
		}, 16));
	}
}), He = ["aria-label", "aria-busy"], Ue = { class: "cursor-pagination__layout" }, We = {
	class: "cursor-pagination__count",
	"aria-live": "polite"
}, Ge = { class: "cursor-pagination__actions" }, Ke = ["disabled"], qe = ["disabled"], Je = ["disabled"], Ye = /*#__PURE__*/ I(/* @__PURE__ */ n({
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
		let n = e, r = t;
		function a() {
			!n.busy && n.hasPrevious && r("previous");
		}
		function o() {
			!n.busy && n.nextCursor && r("next");
		}
		function s() {
			!n.busy && n.hasCursor && r("first");
		}
		return (t, n) => (i(), R("nav", {
			class: "cursor-pagination",
			"aria-label": e.label,
			"aria-busy": e.busy
		}, [C("div", Ue, [C("span", We, "本页 " + x(e.itemCount) + " 个", 1), C("div", Ge, [
			e.hasCursor ? (i(), R("button", {
				key: 0,
				type: "button",
				class: "cursor-pagination__first",
				"data-cursor-first": "",
				disabled: e.busy,
				onClick: s
			}, "返回首页", 8, Ke)) : m("", !0),
			C("button", {
				type: "button",
				"data-cursor-previous": "",
				disabled: e.busy || !e.hasPrevious,
				onClick: a
			}, "上一页", 8, qe),
			C("button", {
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
function rt(t, n) {
	let r = j(et(t())), i = j(null), a = j([]), s = k(() => a.value.length > 0), c = y(!1), l = y(!1), u = y(""), d = !1, f, m;
	function h() {
		f?.abort(), f = void 0, m = void 0, l.value = !1;
	}
	function g(e) {
		return e.cursor === r.value.cursor && $e.every((t) => e[t] === r.value[t]) ? !1 : (h(), r.value = e, i.value = null, u.value = "", !0);
	}
	function _(e = !1, a) {
		if (d || !c.value || t().view !== "list") return Promise.resolve();
		if (m) return e || (l.value = !0), m;
		let o = new AbortController();
		return f = o, l.value = !e || !i.value, m = (async () => {
			try {
				let t = await n.api.request(`/batches?${nt(r.value)}`, {
					method: "GET",
					signal: o.signal
				});
				if (o.signal.aborted || a && !a()) return;
				let s = i.value, c = Qe(t);
				i.value = c, u.value = "", e && s && (s.items.length !== c.items.length || s.items.some((e, t) => e.id !== c.items[t]?.id)) && n.callbacks.notify?.("批次列表已更新");
			} catch (e) {
				if (o.signal.aborted || e instanceof Error && e.name === "AbortError") return;
				u.value = e instanceof Error ? e.message : "读取批次失败，请重试", e instanceof Error && "status" in e && e.status === 401 && !u.value.includes("登录") && (u.value += "，请重新登录后返回");
			}
		})().finally(() => {
			f === o && (f = void 0, m = void 0, l.value = !1);
		}), m;
	}
	function v(e) {
		return g(et({
			...r.value,
			...e
		})), n.callbacks.updateNavigation(e), _();
	}
	function b(e) {
		return a.value = [], v({
			...e,
			cursor: ""
		});
	}
	function x() {
		if (!c.value || l.value || !i.value?.nextCursor) return;
		let e = i.value.nextCursor;
		return a.value = [...a.value, r.value.cursor || ""], v({ cursor: e });
	}
	function S() {
		let e = a.value;
		if (c.value && !l.value && e.length) return a.value = e.slice(0, -1), v({ cursor: e[e.length - 1] });
	}
	function C() {
		if (c.value && !l.value && r.value.cursor) return a.value = [], v({ cursor: "" });
	}
	function w(e) {
		c.value = e, e || h();
	}
	return o(t, (e) => {
		e.view === "list" ? g(et(e)) && (a.value = [], c.value && _()) : h();
	}, { deep: !0 }), p(() => {
		d = !0, h();
	}), {
		navigation: e(r),
		items: k(() => i.value?.items ?? []),
		summary: k(() => i.value?.summary ?? {}),
		nextCursor: k(() => i.value?.nextCursor ?? null),
		loading: e(l),
		visible: e(c),
		error: e(u),
		hasPrevious: s,
		stale: k(() => !i.value),
		refresh: _,
		setVisible: w,
		applyFilters: b,
		next: x,
		previous: S,
		first: C,
		resetFilters: () => b({
			q: "",
			operation: "",
			state: "",
			created_from: "",
			created_to: ""
		})
	};
}
// src/features/bulk/BulkList.vue?vue&type=script&setup=true&lang.ts
var it = ["aria-busy"], at = ["data-bulk-stat", "title"], ot = { class: "bl-kpi-value" }, st = ["title"], ct = { key: 0 }, lt = ["title"], ut = ["aria-label"], dt = {
	key: 1,
	class: "ui-list-toolbar bl-toolbar"
}, ft = { class: "ui-list-toolbar__main bl-toolbar-main" }, pt = { class: "ui-list-toolbar__actions" }, mt = {
	key: 2,
	class: "ui-list-feedback is-error bl-error",
	role: "alert"
}, ht = ["disabled"], gt = ["disabled"], _t = ["disabled"], vt = { class: "ui-table ui-table--sticky-end bl-table" }, yt = { class: "bl-col-name" }, bt = { class: "list-filter-actions" }, xt = { class: "list-filter-options" }, St = { class: "list-filter-option" }, Ct = ["checked"], wt = [
	"value",
	"checked",
	"onChange"
], Tt = { class: "list-filter-options" }, Et = { class: "list-filter-option" }, Dt = ["checked"], Ot = [
	"value",
	"checked",
	"onChange"
], kt = { class: "bl-filter-fields" }, At = ["value"], jt = ["value"], Mt = { class: "list-filter-actions" }, Nt = ["data-bulk-row"], Pt = { class: "bl-col-name" }, Ft = [
	"disabled",
	"title",
	"onClick"
], It = ["title"], Lt = { "data-bulk-progress": "" }, Rt = { class: "bl-progress-copy" }, zt = [
	"value",
	"max",
	"aria-label"
], Bt = {
	key: 1,
	class: "bl-secondary"
}, Vt = { class: "bl-results" }, Ht = ["disabled", "onClick"], Ut = ["disabled", "onClick"], Wt = { class: "bl-date" }, Gt = ["disabled", "onClick"], Kt = /*#__PURE__*/ I(/* @__PURE__ */ n({
	__name: "BulkList",
	props: {
		navigation: {},
		deps: {}
	},
	setup(e, { expose: t }) {
		let n = e, r = rt(() => n.navigation, n.deps), { navigation: l, items: u, summary: f, nextCursor: p, loading: h, visible: g, error: b, hasPrevious: w, stale: T } = r, E = y(null), A = y(""), j = y(), N = {
			plan_check: "查询套餐",
			token_refresh: "刷新 AT",
			password_setup: "补密码",
			twofa_setup: "补 2FA",
			codex_retry: "补 Codex",
			account_completion: "组合补全"
		}, P = (e) => e === "active" || e === "settling" ? "active" : [
			"paused",
			"cancel_requested",
			"stop_requested"
		].includes(e) ? "warning" : "neutral", I = {
			active: "执行中",
			paused: "已暂停",
			cancel_requested: "取消中",
			stop_requested: "停止中",
			ended: "已结束"
		}, L = {
			...I,
			settling: "汇总中",
			completed: "已完成",
			preparing: "准备中"
		}, B = [
			"success",
			"partial_success",
			"failed",
			"not_executed",
			"cancelled"
		], te = [
			"attention_required",
			"request_unknown",
			"manual_reconcile",
			"unknown",
			"unconfirmed"
		];
		function U(e) {
			return e && typeof e == "object" && !Array.isArray(e) ? e : {};
		}
		function W(e) {
			return typeof e == "number" && Number.isFinite(e) && e >= 0 ? e : null;
		}
		function ne(e, t = "—") {
			return e == null || e === "" ? t : String(e);
		}
		let re = k(() => u.value.map((e) => {
			let t = U(e.summary ?? e.counts), r = {};
			for (let [e, n] of Object.entries(t)) W(n) !== null && (r[e] = n);
			let i = W(e.target_count), a = i === 0 || Object.keys(r).length > 0;
			for (let e of te) e in r && (r.failed = (r.failed || 0) + r[e], delete r[e]);
			let o = U(e.control), s = U(e.operation), c = o.paused ?? e.is_paused ? "paused" : ne(o.state ?? e.control_state ?? e.state, "preparing"), l = ne(s.key ?? e.operation_key ?? e.action_key), u = e.id, d = a ? B.reduce((e, t) => e + (r[t] || 0), 0) : null, f = i === null || d === null ? null : i === 0 ? 0 : Math.min(100, Math.round(100 * d / i));
			return {
				id: u,
				name: ne(e.name ?? e.title, `批次 #${u}`),
				operation: N[l] || l,
				state: c,
				status: L[c] || c,
				counts: r,
				known: a,
				done: d,
				total: i,
				percent: f,
				createdAt: n.deps.callbacks.formatDateTime(e.created_at)
			};
		})), ie = k(() => {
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
		function G(e, t) {
			return (100 * e / t).toFixed(1);
		}
		let K = k(() => {
			let e = W(f.value.total_batches), t = W(f.value.paused_batches), n = W(f.value.ended_batches), r = ie.value;
			return [
				{
					key: "total_batches",
					label: "批次总数",
					value: e,
					unit: "批",
					tone: "neutral",
					detail: q.value.length ? "当前筛选" : "全部批次"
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
					detail: n !== null && e ? `占 ${G(n, e)}%` : ""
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
					detail: r.failed !== null && r.total ? `占 ${G(r.failed, r.total)}%` : ""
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
		}), ae = k(() => {
			let { success: e, partial: t, failed: n, total: r } = ie.value;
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
		}), q = k(() => {
			let e = l.value;
			return [
				["q", e.q ? `批次：${e.q}` : ""],
				["operation", e.operation ? `操作：${N[e.operation] || e.operation}` : ""],
				["state", e.state ? `状态：${I[e.state] || e.state}` : ""],
				["date", e.created_from || e.created_to ? `创建日期：${e.created_from || "不限"} 至 ${e.created_to || "不限"}` : ""]
			].filter(([, e]) => e).map(([e, t]) => ({
				key: e,
				label: t,
				removeLabel: `移除${t}`
			}));
		});
		o(() => l.value.q, (e) => {
			A.value = e || "";
		}, { immediate: !0 }), o(() => n.navigation.view, () => {
			E.value = null;
		});
		function oe(e) {
			e === "date" ? r.applyFilters({
				created_from: "",
				created_to: ""
			}) : r.applyFilters({ [e]: "" });
		}
		function J(e, t) {
			r.applyFilters({ [e]: t });
		}
		function se() {
			r.applyFilters({ q: A.value.trim() }), E.value = null;
		}
		function Y(e, t) {
			g.value && !T.value && n.deps.callbacks.navigate("detail", {
				batch_id: e,
				...t ? { result_state: t } : {}
			});
		}
		function ce(e) {
			g.value && !T.value && n.deps.callbacks.navigate("detail", { batch_id: e }, !0);
		}
		function X() {
			let e = window.getSelection();
			return T.value || !(e?.toString() && j.value?.contains(e.anchorNode));
		}
		async function le(e = !1) {
			X() && await r.refresh(e, X);
		}
		function ue(e) {
			e || (E.value = null), r.setVisible(e);
		}
		return t({
			refresh: le,
			setVisible: ue
		}), (t, n) => (i(), R("section", {
			class: "ui-list bl-root",
			"aria-label": "批次列表",
			"aria-busy": F(h)
		}, [
			K.value.length ? (i(), R("div", {
				key: 0,
				class: "bl-kpis",
				style: v({ "--bl-kpi-count": K.value.length }),
				"aria-label": "当前筛选范围的全部批次统计",
				title: "统计覆盖当前筛选范围的全部批次；同一账号在不同批次分别计数，批次内取账号当前结果。"
			}, [(i(!0), R(_, null, c(K.value, (e) => (i(), R("div", {
				key: e.key,
				class: O(["bl-kpi", `is-${e.tone}`]),
				"data-bulk-stat": e.key,
				title: e.key === "success_rate" ? "成功率 = 成功 ÷（成功 + 部分成功 + 失败），不含待执行、取消和未执行。" : void 0
			}, [
				C("span", null, x(e.label), 1),
				C("div", ot, [C("strong", { title: e.display }, [z(x(e.display), 1), e.value === null ? m("", !0) : (i(), R("small", ct, x(e.unit), 1))], 8, st), e.detail ? (i(), R("span", {
					key: 0,
					class: "bl-kpi-detail",
					title: e.detail
				}, x(e.detail), 9, lt)) : m("", !0)]),
				e.key === "success_rate" && ae.value.length ? (i(), R("span", {
					key: 0,
					class: "bl-kpi-rail",
					role: "img",
					"aria-label": ae.value.map((e) => `${e.label} ${e.value}`).join("，")
				}, [(i(!0), R(_, null, c(ae.value, (e) => (i(), R("i", {
					key: e.key,
					class: O(`is-${e.key}`),
					style: v({ width: e.width }),
					"aria-hidden": "true"
				}, null, 6))), 128))], 8, ut)) : m("", !0)
			], 10, at))), 128))], 4)) : m("", !0),
			q.value.length ? (i(), R("div", dt, [C("div", ft, [d(ee, {
				items: q.value,
				onRemove: oe
			}, null, 8, ["items"])]), C("div", pt, [C("button", {
				type: "button",
				class: "ui-link",
				onClick: n[0] ||= (...e) => F(r).resetFilters && F(r).resetFilters(...e)
			}, "清除筛选")])])) : m("", !0),
			F(b) ? (i(), R("div", mt, [
				C("span", null, x(F(b)), 1),
				C("button", {
					type: "button",
					class: "ui-link",
					disabled: F(h),
					onClick: n[1] ||= (e) => F(r).refresh()
				}, "重试", 8, ht),
				F(T) && F(l).cursor ? (i(), R("button", {
					key: 0,
					class: "ui-link",
					type: "button",
					disabled: F(h),
					onClick: n[2] ||= (...e) => F(r).first && F(r).first(...e)
				}, " 返回首页", 8, gt)) : m("", !0),
				F(T) && F(w) ? (i(), R("button", {
					key: 1,
					class: "ui-link",
					type: "button",
					disabled: F(h),
					onClick: n[3] ||= (...e) => F(r).previous && F(r).previous(...e)
				}, " 上一页 ", 8, _t)) : m("", !0)
			])) : m("", !0),
			C("div", {
				ref_key: "tableHost",
				ref: j,
				class: "ui-table-scroll bl-table-wrap",
				tabindex: "0",
				role: "region",
				"aria-label": "批次列表内容"
			}, [C("table", vt, [C("thead", null, [C("tr", null, [
				C("th", yt, [d(V, {
					label: "批次名称或编号",
					"trigger-label": "批次",
					active: !!F(l).q,
					summary: F(l).q,
					open: E.value === "q",
					"onUpdate:open": n[6] ||= (e) => E.value = e ? "q" : null
				}, {
					default: a(() => [C("form", {
						class: "bl-filter-fields",
						onSubmit: D(se, ["prevent"])
					}, [C("label", null, [n[16] ||= z("名称或批次号", -1), s(C("input", {
						"onUpdate:modelValue": n[4] ||= (e) => A.value = e,
						type: "search",
						placeholder: "搜索批次名称或编号",
						autocomplete: "off"
					}, null, 512), [[M, A.value]])]), C("div", bt, [C("button", {
						type: "button",
						onClick: n[5] ||= (e) => oe("q")
					}, "清除此列"), n[17] ||= C("button", {
						class: "list-filter-primary",
						type: "submit"
					}, "查询", -1)])], 32)]),
					_: 1
				}, 8, [
					"active",
					"summary",
					"open"
				])]),
				C("th", null, [d(V, {
					label: "操作类型",
					active: !!F(l).operation,
					summary: N[F(l).operation || ""] || F(l).operation,
					open: E.value === "operation",
					"onUpdate:open": n[8] ||= (e) => E.value = e ? "operation" : null
				}, {
					default: a(() => [C("fieldset", xt, [
						n[19] ||= C("legend", { class: "ui-sr-only" }, "操作类型", -1),
						C("label", St, [C("input", {
							type: "radio",
							name: "bulk-list-operation",
							value: "",
							checked: !F(l).operation,
							onChange: n[7] ||= (e) => J("operation", "")
						}, null, 40, Ct), n[18] ||= z("全部操作", -1)]),
						(i(), R(_, null, c(N, (e, t) => C("label", {
							class: "list-filter-option",
							key: t
						}, [C("input", {
							type: "radio",
							name: "bulk-list-operation",
							value: t,
							checked: F(l).operation === t,
							onChange: (e) => J("operation", t)
						}, null, 40, wt), z(x(e), 1)])), 64))
					])]),
					_: 1
				}, 8, [
					"active",
					"summary",
					"open"
				])]),
				C("th", null, [d(V, {
					label: "状态",
					active: !!F(l).state,
					summary: I[F(l).state || ""] || F(l).state,
					open: E.value === "state",
					"onUpdate:open": n[10] ||= (e) => E.value = e ? "state" : null
				}, {
					default: a(() => [C("fieldset", Tt, [
						n[21] ||= C("legend", { class: "ui-sr-only" }, "运行状态", -1),
						C("label", Et, [C("input", {
							type: "radio",
							name: "bulk-list-state",
							value: "",
							checked: !F(l).state,
							onChange: n[9] ||= (e) => J("state", "")
						}, null, 40, Dt), n[20] ||= z("全部状态", -1)]),
						(i(), R(_, null, c(I, (e, t) => C("label", {
							class: "list-filter-option",
							key: t
						}, [C("input", {
							type: "radio",
							name: "bulk-list-state",
							value: t,
							checked: F(l).state === t,
							onChange: (e) => J("state", t)
						}, null, 40, Ot), z(x(e), 1)])), 64))
					])]),
					_: 1
				}, 8, [
					"active",
					"summary",
					"open"
				])]),
				n[24] ||= C("th", null, "完成进度", -1),
				n[25] ||= C("th", null, "当前结果", -1),
				C("th", null, [d(V, {
					label: "创建时间",
					active: !!(F(l).created_from || F(l).created_to),
					summary: `${F(l).created_from || "不限"} 至 ${F(l).created_to || "不限"}`,
					open: E.value === "date",
					"onUpdate:open": n[14] ||= (e) => E.value = e ? "date" : null
				}, {
					default: a(() => [C("div", kt, [
						C("label", null, [n[22] ||= z("开始日期", -1), C("input", {
							type: "date",
							value: F(l).created_from,
							onChange: n[11] ||= (e) => J("created_from", e.target.value)
						}, null, 40, At)]),
						C("label", null, [n[23] ||= z("截止日期", -1), C("input", {
							type: "date",
							value: F(l).created_to,
							onChange: n[12] ||= (e) => J("created_to", e.target.value)
						}, null, 40, jt)]),
						C("div", Mt, [C("button", {
							type: "button",
							onClick: n[13] ||= (e) => oe("date")
						}, "清除此列")])
					])]),
					_: 1
				}, 8, [
					"active",
					"summary",
					"open"
				])]),
				n[26] ||= C("th", null, "操作", -1)
			])]), C("tbody", null, [(i(!0), R(_, null, c(re.value, (e) => (i(), R("tr", {
				key: e.id,
				"data-bulk-row": e.id
			}, [
				C("td", Pt, [C("button", {
					type: "button",
					class: "ui-link bl-name",
					"data-bulk-open": "",
					disabled: F(T),
					title: e.name,
					onClick: (t) => Y(e.id)
				}, x(e.name), 9, Ft), C("span", {
					class: "bl-secondary",
					title: `批次 #${e.id}`
				}, "#" + x(e.id), 9, It)]),
				C("td", null, x(e.operation), 1),
				C("td", null, [C("span", { class: O(["ui-badge bl-status", `ui-badge--${P(e.state)}`]) }, x(e.status), 3)]),
				C("td", Lt, [e.total !== null && e.done !== null ? (i(), R(_, { key: 0 }, [C("span", Rt, [z(x(e.done) + " / " + x(e.total) + " ", 1), C("span", null, x(e.percent) + "%", 1)]), C("progress", {
					value: e.done,
					max: Math.max(1, e.total),
					"aria-label": `已结束 ${e.done} 个，共 ${e.total} 个`
				}, null, 8, zt)], 64)) : (i(), R("span", Bt, x(e.total === null ? "名单准备中" : "结果待汇总"), 1))]),
				C("td", null, [C("div", Vt, [C("button", {
					type: "button",
					class: "bl-result is-success",
					"data-bulk-result": "success",
					disabled: F(T) || !e.counts.success,
					onClick: (t) => Y(e.id, "success")
				}, " 成功 " + x(e.known ? e.counts.success || 0 : "—"), 9, Ht), C("button", {
					type: "button",
					class: "bl-result is-failed",
					"data-bulk-result": "failed",
					disabled: F(T) || !e.counts.failed,
					onClick: (t) => Y(e.id, "failed")
				}, " 失败 " + x(e.known ? e.counts.failed || 0 : "—"), 9, Ut)])]),
				C("td", Wt, x(e.createdAt), 1),
				C("td", null, [C("button", {
					type: "button",
					class: "ui-link",
					"data-bulk-report": "",
					disabled: F(T),
					onClick: (t) => ce(e.id)
				}, " 查看报告 ", 8, Gt)])
			], 8, Nt))), 128)), re.value.length ? m("", !0) : (i(), S(H, {
				key: 0,
				colspan: 7,
				loading: F(h),
				error: F(b) ? " " : "",
				"loading-title": "正在加载批次…",
				"error-title": "暂时无法读取批次",
				title: q.value.length ? "没有匹配的批次" : "还没有批次",
				text: "选择操作和账号范围，即可集中执行与追踪结果。"
			}, {
				default: a(() => [!F(h) && !F(b) ? (i(), R("button", {
					key: 0,
					type: "button",
					class: "ui-button ui-button--primary",
					"data-bulk-create": "",
					onClick: n[15] ||= (t) => e.deps.callbacks.navigate("create")
				}, "新建批次")) : m("", !0)]),
				_: 1
			}, 8, [
				"loading",
				"error",
				"title"
			]))])])], 512),
			F(T) ? m("", !0) : (i(), S(Ye, {
				key: 3,
				"has-previous": F(w),
				"next-cursor": F(p),
				"item-count": F(u).length,
				"has-cursor": !!F(l).cursor,
				busy: F(h),
				label: "批次分页",
				onPrevious: F(r).previous,
				onNext: F(r).next,
				onFirst: F(r).first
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
}), [["__scopeId", "data-v-304c5aa8"]]), qt = class extends Error {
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
function Jt(e = fetch) {
	return { async request(t, n = {}) {
		if (!t.startsWith("/") || t.startsWith("//")) throw Error("批量接口路径无效");
		let r = await e("/api/bulk" + t, {
			credentials: "same-origin",
			...n
		}), i = r.headers?.get("content-type");
		if (i && !i.includes("application/json")) throw new qt(r.status === 401 || r.redirected ? "登录已失效，请重新登录后返回。" : "服务返回了非 JSON 响应", r.status);
		let a = await r.json().catch(() => null), o = a && typeof a == "object" && !Array.isArray(a) ? a : {};
		if (!r.ok || o.ok === !1) {
			let e = o.error && typeof o.error == "object" && !Array.isArray(o.error) ? o.error : o, t = (e) => e && typeof e == "object" && !Array.isArray(e) ? e : {};
			throw new qt(String(e.message || (typeof o.error == "string" ? o.error : "") || `请求失败（HTTP ${r.status}）`), r.status, String(e.code || o.code || ""), t(e.details || o.details), typeof e.field == "string" ? e.field : null, t(e.fields || o.fields), typeof o.request_id == "string" ? o.request_id : void 0, typeof e.retryable == "boolean" ? e.retryable : void 0);
		}
		if (typeof a != "object" || !a || Array.isArray(a) || o.ok === !0 && (!o.data || typeof o.data != "object" || Array.isArray(o.data))) throw new qt("服务返回了无效 JSON 响应", r.status);
		return o.data ?? o;
	} };
}
// src/features/bulk/useBulkCreate.ts
var Yt = "turb_bulk_draft_v1", Xt = "turb_bulk_selection_v1", Zt = (e) => JSON.parse(JSON.stringify(e)), Qt = (e) => e && typeof e == "object" && !Array.isArray(e) ? e : {};
function $t(e) {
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
	}, r = y(t()), i = y(null), a = y(null), o = y({}), s = y(null), c = y(!1), l = y(!1), u = y(!1), d = y(""), f = y(""), m = y(""), h = y(0), g = /* @__PURE__ */ new Map(), _ = /* @__PURE__ */ new Set(), v = 0, b = !1, x = !0, S = !1, C = null, w = null, T = null, E = null, D, O = k(() => a.value?.operations || []), A = k(() => O.value.find((e) => e.key === r.value.operation_key)), j = k(() => String(A.value?.effective_settings?.config_revision ?? A.value?.config_revision ?? a.value?.config_revision ?? "")), M = k(() => i.value?.state || i.value?.status || ""), N = k(() => M.value === "preparing"), P = k(() => Number(a.value?.limits?.concurrency_max) || 128), F = k(() => {
		h.value;
		try {
			return e.intents.pending();
		} catch {
			return null;
		}
	}), I = k(() => F.value?.length ?? 1), L = k(() => M.value === "ready" ? Number(i.value?.target_count ?? i.value?.total_count) : r.value.source?.kind === "ids" ? r.value.source.ids.length : r.value.source ? null : s.value), R = k(() => {
		let { source: e, query: t } = r.value;
		if (e?.kind === "ids") return `已选 ${e.ids.length} 个账号`;
		if (e?.kind === "batch_targets") return `批次 #${e.batch_id} 的固定名单`;
		let n = [];
		return t.plus_scope !== "all" && n.push(G(t.archived, t.plus_scope)), t.filters.email && n.push(`邮箱含「${t.filters.email}」`), n.join("，") || "按当前筛选";
	}), z = k(() => l.value ? "正在固定账号范围…" : M.value === "ready" ? "账号范围已固定" : L.value === 0 ? "没有匹配账号" : "匹配账号数量"), B = k(() => l.value ? "正在准备本批次，请稍候" : M.value === "ready" ? "将使用这份固定名单创建批次" : L.value === 0 ? "请调整账号筛选条件" : r.value.source?.kind === "batch_targets" ? "创建时沿用原批次固定名单" : r.value.source?.kind === "ids" ? "将使用已选账号创建批次" : s.value == null ? "正在统计，创建时会核对最终数量" : `当前条件匹配 ${s.value} 个账号，将全部执行`), V = k(() => A.value?.availability?.available === !1 ? `当前设置不可用：${A.value.availability.reason || Qt(A.value.availability).reason_code || "请检查配置"}。请到配置页调整。` : "");
	function ee() {
		try {
			e.storage.setItem(Yt, JSON.stringify(r.value));
		} catch {}
	}
	function H() {
		try {
			i.value ? e.storage.setItem(Xt, JSON.stringify(i.value)) : e.storage.removeItem(Xt);
		} catch {}
	}
	function te(e) {
		return [e?.request_parameters, e?.parameters].some((e) => Object.keys(e || {}).some((e) => e !== "timezone_offset_min" || r.value.operation_key !== "plan_check"));
	}
	function W(n) {
		let r = Qt(n), i = e.adapter.normalize(Qt(r.query)), a = r.source && typeof r.source == "object" ? Zt(r.source) : null;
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
		let n = W(e);
		r.value = n.draft;
		let a = Qt(t);
		i.value = typeof a.id == "string" ? Zt(a) : null, (n.limited || te(i.value)) && (i.value = null), ee(), H();
	}
	re(n(Yt), n(Xt));
	function K() {
		d.value = "", f.value = "", m.value = "";
	}
	function ae(e, t = "") {
		let n = e;
		return t + (n.message || String(e)) + (n.code ? `（${n.code}）` : "") + (n.status === 401 ? "，请重新登录后返回，草稿与请求身份已保留。" : "");
	}
	function q(t, n = "") {
		let r = t, i = ae(t, n);
		r.field ? (d.value = i, f.value = r.field) : (d.value = "", f.value = "", e.callbacks.notify(i));
	}
	let oe = (e) => Qt(e).name === "AbortError";
	function J(e) {
		x = e, e || (clearTimeout(D), _.forEach((e) => e.abort()));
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
		b || (a.value = t, O.value.some((e) => e.key === r.value.operation_key) || (r.value.operation_key = O.value[0]?.key || "", i.value = null, H(), ee()));
	}
	async function ce() {
		if (!x || b) return;
		let t = v, n = JSON.stringify(e.adapter.normalize(r.value.query)), i = g.get(n);
		if (i && e.now() - i.at < 3e4) {
			o.value = i.facets, s.value = i.matched;
			return;
		}
		s.value = null;
		let a = await se(`/query-facets?query=${encodeURIComponent(n)}`), c = Qt(a.facets || a), l = a.matched == null ? null : Number(a.matched);
		g.set(n, {
			facets: c,
			matched: l,
			at: e.now()
		}), g.size > 10 && g.delete(g.keys().next().value), !b && t === v && n === JSON.stringify(e.adapter.normalize(r.value.query)) && (o.value = c, s.value = l);
	}
	function X() {
		if (clearTimeout(D), !x) return;
		let e = v;
		D = setTimeout(() => {
			ce().catch((t) => {
				!oe(t) && !b && e === v && q(t, "筛选选项更新失败：");
			});
		}, 350);
	}
	function le() {
		v++, E = null, l.value = !1, i.value = null, H();
	}
	function ue(e) {
		le(), clearTimeout(D), re(Zt(e), null), s.value = null, K(), S && X();
	}
	function de(e, t) {
		l.value || (e === "name" ? r.value.name = String(t) : r.value.max_concurrency = Number(t), ee());
	}
	function fe(e) {
		l.value || r.value.operation_key === e || (r.value.operation_key = e, le(), K(), ee());
	}
	function pe(t) {
		if (l.value) return;
		let n = e.adapter.normalize({
			...t,
			limit: null
		});
		JSON.stringify(n) !== JSON.stringify(r.value.query) && (r.value.query = n, s.value = null, le(), K(), ee(), X());
	}
	function me(e, t) {
		let n = Zt(r.value.query);
		[
			"q",
			"archived",
			"date_from",
			"date_to",
			"plan"
		].includes(e) ? Object.assign(n, { [e]: t }) : Object.assign(n.filters, { [e]: t }), pe(n);
	}
	function he(e) {
		e === "plus_scope" ? pe({
			...r.value.query,
			plus_scope: "all"
		}) : e === "date" ? pe({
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
		l.value || (r.value.source = null, r.value.query = e.adapter.normalize(), s.value = null, le(), K(), ee(), X());
	}
	function _e(t, n) {
		return e.callbacks.facetLabel?.(t, n) || n;
	}
	function ve(e) {
		let t = U.find((t) => t.key === e);
		if (!t || t.kind !== "enum") return [];
		let n = a.value?.query_schema?.fields, i = Array.isArray(n) ? n.map(Qt).find((t) => t.key === e) : void 0, s = i?.options ?? i?.enum ?? i?.values, c = o.value[e], l = e === "promotion" ? c ?? [] : c ?? (Array.isArray(s) ? s : []), u = e !== "promotion" && c == null && Array.isArray(s), d = e === "promotion" ? { promotion: l.map((e) => {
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
		return ne(r.value.query, d, t, _e);
	}
	function ye(e) {
		return ve(e).flatMap((e) => e.options);
	}
	let be = k(() => {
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
		let e = A.value?.parameter_schema;
		return e?.timezone_offset_min || Qt(e?.properties).timezone_offset_min ? { timezone_offset_min: (/* @__PURE__ */ new Date()).getTimezoneOffset() } : {};
	}
	async function Se() {
		if (!i.value || !x || b) return;
		let e = Z(i.value.id), t = v, n = await se(`/selections/${encodeURIComponent(e)}?page_size=1`);
		b || t !== v || i.value?.id !== e || (i.value = {
			...i.value,
			...n
		}, H());
	}
	async function Ce() {
		if (x && !b) {
			if (C) return C;
			if (!S) return c.value = !0, C = (async () => {
				try {
					if (await Y(), b || !x) return;
					let e = v;
					try {
						await ce();
					} catch (t) {
						if (oe(t)) return;
						e === v && q(t, "筛选选项读取失败：");
					}
					!b && e === v && i.value && await Se(), S = !0;
				} catch (e) {
					!oe(e) && !b && q(e, "读取配置失败：");
				} finally {
					c.value = !1, C = null;
				}
			})(), C;
		}
	}
	async function we(t, n) {
		if (oe(t) || b || n !== v) return;
		E = null, l.value = !1;
		let r = t;
		if (r.code === "selection_consumed" && r.details?.existing_batch_id) K(), m.value = String(r.details.existing_batch_id), e.callbacks.notify(`${ae(t, "创建失败：")}，批次 #${m.value}`);
		else if (["config_revision_changed", "selection_settings_mismatch"].includes(r.code)) {
			i.value = null, H(), d.value = "", f.value = "";
			try {
				await Y(!0);
			} catch (e) {
				q(e, "配置读取失败：");
			}
			!b && n === v && e.callbacks.notify("配置已更新，请重新创建批次。");
		} else r.code === "selection_expired" && (i.value = null, H()), q(t, "创建失败：");
	}
	async function Te() {
		let t = E;
		if (!t || t.epoch !== v || T === v || b || !x) return;
		let n = v;
		T = n;
		try {
			if (M.value === "preparing") return;
			let a = i.value;
			if (!a || M.value !== "ready") throw new qt(a?.error?.message || a?.error_detail?.message || "账号范围准备失败，请重试", 0, a?.error_code || "selection_preparation_failed");
			if (Number(a.target_count ?? a.total_count) <= 0) throw new qt("没有匹配账号，请调整筛选条件", 0, "selection_empty");
			let o = A.value;
			if (!o) throw new qt("没有可用的批量操作", 0, "operation_unavailable");
			let s = {
				name: r.value.name,
				selection_id: Z(a.id),
				selection_revision: a.selection_revision,
				operation: {
					key: o.key,
					version: o.version || 1
				},
				expected_config_revision: a.config_revision || j.value,
				parameters: a.request_parameters || xe(),
				execution: {
					max_concurrency: Number(r.value.max_concurrency),
					start_paused: t.paused
				}
			}, c = await e.intents.submit("create", "/batches", s), u = Z(c.id || c.batch_id);
			if (b || n !== v) {
				e.callbacks.notify(`原批次 #${u} 已创建${t.paused ? "并暂停" : ""}`);
				return;
			}
			i.value = null, H(), E = null, l.value = !1, e.callbacks.notify(x ? t.paused ? "批次已创建并暂停，可在详情继续执行" : "批次已受理，正在后台提交目标" : `原批次 #${u} 已创建${t.paused ? "并暂停" : ""}`), x && e.callbacks.navigate("detail", { batch_id: u });
		} catch (e) {
			await we(e, n);
		} finally {
			h.value++, T === n && (T = null);
		}
	}
	async function Ee(t = !1) {
		if (l.value || u.value || b || !x) return;
		K();
		let n = Number(r.value.max_concurrency);
		if (!Number.isInteger(n) || n < 1 || n > P.value) {
			q(new qt(`本批并发上限需为 1–${P.value} 的整数`, 0, "invalid_concurrency", {}, "max_concurrency"));
			return;
		}
		if (r.value.name.length > 120) {
			q(new qt("批次名称最多 120 个字符", 0, "invalid_name", {}, "name"));
			return;
		}
		if (!A.value) {
			q(new qt("请先读取可用的批量操作", 0, "operation_unavailable"));
			return;
		}
		te(i.value) && (i.value = null, H());
		let a = v;
		E = {
			epoch: a,
			paused: t
		}, l.value = !0;
		try {
			if (!["ready", "preparing"].includes(M.value)) {
				let t = A.value, n = {
					operation: {
						key: t.key,
						version: t.version || 1
					},
					source: Zt(r.value.source || {
						kind: "query",
						query: e.adapter.normalize({
							...r.value.query,
							limit: null
						})
					}),
					parameters: xe(),
					expected_config_revision: j.value
				}, o = await e.intents.submit("selection", "/selections", n);
				if (b || a !== v) return;
				i.value = {
					...o,
					request_parameters: n.parameters,
					config_revision: n.expected_config_revision
				}, H(), ee();
			}
			M.value === "preparing" && await Se(), !b && a === v && await Te();
		} catch (e) {
			await we(e, a);
		} finally {
			h.value++;
		}
	}
	async function De(e = !1) {
		if (b || !x) return;
		if (w?.epoch === v) return w.promise;
		let t = v, n = (async () => {
			let n = !S;
			if (n && await Ce(), !b && x && S && t === v) try {
				e && await Y(!0), n || (i.value ? await Se() : await ce()), t === v && await Te();
			} catch (e) {
				!oe(e) && t === v && (E ? await we(e, t) : q(e, "读取账号范围失败："));
			}
		})();
		w = {
			epoch: t,
			promise: n
		};
		try {
			await n;
		} finally {
			w?.promise === n && (w = null);
		}
	}
	function Oe(n, r) {
		let i = Qt(n.source), a = Qt(n.operation), o = e.adapter.normalize(i.kind === "query" ? Qt(i.query) : {}), s = {
			...t(),
			operation_key: String(a.key || "plan_check"),
			query: o,
			source: i.kind === "query" ? null : i
		};
		le(), re(s, {
			...r,
			request_parameters: Qt(n.parameters),
			config_revision: n.expected_config_revision
		});
	}
	async function ke(t) {
		if (u.value || l.value || b) return;
		u.value = !0, K();
		let n = v;
		try {
			let r = Xe(e.intents, t);
			if (!r) return;
			let a = await e.intents.recover(r);
			if (b || n !== v || !x) {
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
			u.value = !1, h.value++;
		}
	}
	return p(() => {
		b = !0, v++, clearTimeout(D), _.forEach((e) => e.abort()), _.clear(), E = null;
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
		existingBatchId: m,
		operations: O,
		operation: A,
		configRevision: j,
		selectionState: M,
		needsRefresh: N,
		concurrencyMax: P,
		pendingCount: I,
		pendingReceipts: F,
		count: L,
		scopeLabel: R,
		summary: z,
		hint: B,
		availabilityWarning: V,
		chips: be,
		accountFilters: U,
		filterOptionGroups: ve,
		initialize: Ce,
		refresh: De,
		recover: ke,
		restoreSelectionRequest: Oe,
		loadFacets: ce,
		applySeed: ue,
		setVisible: J,
		setDraftField: de,
		setOperation: fe,
		setQueryField: me,
		clearFilter: he,
		clearFilters: ge,
		filterOptions: ye,
		createBatch: Ee,
		clearError: K
	};
}
// src/features/bulk/bulkReportPresentation.ts
var en = {
	plan_check: "查套餐",
	token_refresh: "刷新 AT",
	password_setup: "补密码",
	twofa_setup: "补 2FA",
	codex_retry: "补 Codex",
	account_completion: "组合补全"
}, Q = (e) => typeof e == "object" && e && !Array.isArray(e) ? e : {}, tn = (e) => Array.isArray(e) ? e.map(Q) : [], nn = (e) => en[String(e)] || String(e || "—");
function rn(e) {
	if (typeof e != "number" && (typeof e != "string" || !e.trim())) return null;
	let t = Number(e);
	return Number.isFinite(t) && t >= 0 ? t : null;
}
var $ = (e) => rn(e) === null ? "—" : Math.floor(Number(e)).toLocaleString("zh-CN");
function an(e) {
	let t = rn(e);
	if (t === null) return "—";
	if (t < 60) return `${t === 0 ? "0" : t < 1 ? t.toFixed(2) : t.toFixed(1).replace(/\.0$/, "")} 秒`;
	let n = Math.round(t), r = Math.floor(n / 3600), i = Math.floor(n % 3600 / 60), a = n % 60;
	return [
		r ? `${r} 小时` : "",
		i ? `${i} 分` : "",
		a ? `${a} 秒` : ""
	].filter(Boolean).join(" ") || "0 秒";
}
function on(e) {
	let t = Q(e.view);
	if (t.kind !== "round") return "当前结果 · 每个账号取最近一轮";
	let n = rn(t.round_no);
	return n === null || !Number.isSafeInteger(n) || n < 1 ? "所选轮次 · 固定名单" : n === 1 ? "首轮名单" : `重跑 ${n - 1} · 固定名单`;
}
var sn = {
	free: "Free",
	plus: "Plus",
	pro: "Pro",
	team: "Team",
	business: "Business",
	enterprise: "Enterprise",
	go: "Go",
	unknown: "尚未确认"
}, cn = {
	free_trial: "免费试用",
	half_price: "半价优惠",
	discount: "折扣优惠",
	other_discount: "其他折扣",
	other_promo: "其他优惠"
};
function ln(e, t, n) {
	let r = typeof t == "string" ? t : "";
	return Object.hasOwn(e, r) ? e[r] : r || n;
}
var un = (e) => ln(sn, e, "尚未确认"), dn = (e) => ln(cn, e, "其他优惠");
function fn(e, t) {
	return `${Math.max(0, Math.min(100, t > 0 ? (rn(e) || 0) / t * 100 : 0))}%`;
}
var pn = {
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
	...cn
})) pn[`account.plus_offer.${e}`] = `优惠 · ${t}`;
for (let [e, t] of Object.entries({
	unchanged: "优惠未变化",
	new_offer: "新增优惠",
	offer_removed: "优惠消失",
	changed: "优惠变化",
	not_comparable: "历史条件不可比较"
})) pn[`account.comparison.${e}`] = t;
for (let [e, t] of Object.entries({
	password: "密码",
	twofa: "2FA",
	codex: "Codex",
	access_token: "AT",
	plan_check: "套餐"
})) pn[`step.${e}.confirmed`] = `${t} · 已完成`, pn[`step.${e}.pending`] = `${t} · 待完成`;
function mn(e) {
	let t = { ...Q(e) };
	Object.hasOwn(t, "account.token_refresh.unconfirmed") && (t["account.token_refresh.failed"] = (rn(t["account.token_refresh.failed"]) || 0) + (rn(t["account.token_refresh.unconfirmed"]) || 0), delete t["account.token_refresh.unconfirmed"]);
	let n = /* @__PURE__ */ new Map();
	function r(e, t = "", i = 0) {
		if (!(i > 3)) for (let [a, o] of Object.entries(e)) {
			if ([
				"schema",
				"schema_version",
				"version",
				"updated_at"
			].includes(a)) continue;
			let e = ln(pn, a, a), s = t ? `${t} · ${e}` : e;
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
var hn = {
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
}, gn = [
	"attention_required",
	"request_unknown",
	"manual_reconcile",
	"unknown",
	"unconfirmed"
], _n = (e) => "is-" + (gn.includes(String(e)) ? "failed" : String(e || "preparing")), vn = (e) => {
	let t = _n(e).slice(3);
	return t === "success" ? "success" : t === "failed" ? "danger" : [
		"attention_required",
		"partial_success",
		"paused"
	].includes(t) ? "warning" : [
		"running",
		"active",
		"preparing"
	].includes(t) ? "active" : "neutral";
}, yn = (e) => hn[gn.includes(String(e)) ? "failed" : String(e)] || String(e || "—"), bn = (e) => String(Q(e?.operation).key || e?.operation_key || e?.action_key || "");
function xn(e) {
	let t = {};
	for (let [n, r] of Object.entries(Q(e))) {
		let e = gn.includes(n) ? "failed" : n;
		t[e] = (t[e] || 0) + (rn(r) || 0);
	}
	return t;
}
var Sn = (e) => Z(e.canonical_target_id || e.target_id || e.id);
function Cn(e) {
	return e == null || e === "" ? null : Z(e);
}
function wn(e) {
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
		let t = [`查询${yn(e.query_outcome)}`];
		return e.account_plan_type && t.push(`套餐 ${e.account_plan_type}`), e.confirmed_no_offer ? t.push("本次确认无优惠") : e.plus_offer_kind && e.plus_offer_kind !== "unknown" && t.push(dn(e.plus_offer_kind)), e.comparison && e.comparison !== "not_comparable" && t.push({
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
function Tn(e) {
	let t = Q(e.result), n = Q(t.result || e.result_summary || t), r = Q(e.reason || t.reason || e.error || e.error_info), i = Q(e.display_snapshot || e.display), a = Q(e.execution), o = tn(e.owned_runs)[0] || {}, s = Sn(e), c = Cn(e.account_id || i.account_id || i.id || e.entity_id) || s, l = String(i.email || e.email || `账号 #${c}`), u = String(n.summary || n.message || e.result_label || e.summary_text || wn(n) || "等待本轮结果"), d = String(r.summary || r.cause_summary || r.label || r.message || e.reason_label || e.reason_code || r.code || ""), f = [r.summary || r.cause_summary || r.message || e.error_message || d, r.display_code || r.code || e.reason_code].filter(Boolean).join("\n"), p = String(e.stage_label || e.current_stage_label || e.stage || "").trim(), m = Object.entries(Q(n.capabilities)).map(([e, t]) => `${nn(e)}：${yn(Q(t).state || Q(t).status)}`).join("\n"), h = e.state || e.outcome || e.status;
	return {
		id: s,
		accountId: c,
		account: l,
		summary: u,
		summaryShort: En(n, h, u),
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
		state: yn(h),
		stateKey: h,
		taskId: Cn(e.task_id || e.owned_task_id || a.task_id || o.task_id),
		runId: Cn(e.owned_run_id || e.run_id || a.run_id || o.run_id),
		blockerTaskId: Cn(e.blocker_task_id)
	};
}
function En(e, t, n) {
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
	let r = yn(t);
	return [...r].length <= 10 && r !== "—" ? r : "结果见详情";
}
// src/features/bulk/BulkReceiptRecovery.vue?vue&type=script&setup=true&lang.ts
var Dn = {
	key: 0,
	class: "bulk-notice bulk-recovery",
	"data-bulk-recovery": ""
}, On = { role: "status" }, kn = ["value", "disabled"], An = ["value"], jn = ["disabled"], Mn = { key: 1 }, Nn = /*#__PURE__*/ I(/* @__PURE__ */ n({
	__name: "BulkReceiptRecovery",
	props: {
		pending: {},
		disabled: { type: Boolean },
		recovering: { type: Boolean }
	},
	emits: ["recover"],
	setup(e, { emit: t }) {
		let n = e, r = t, a = y(""), o = k(() => n.pending?.find((e) => e.storageKey === a.value) ?? n.pending?.[0]), s = k(() => {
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
				return `固定名单 · ${nn(Q(t.operation).key)} · ${e}`;
			}
			let i = e.match(/^\/batches\/(\d+)\/(control|rounds)$/);
			if (!i) return e;
			let a = n.round_id ?? Q(t.scope).round_id, o = [`批次 #${i[1]}`, a && `轮次 #${a}`];
			if (i[2] === "control") return [...o, l[String(t.action)] || t.action].filter(Boolean).join(" · ");
			let s = Array.isArray(r.target_ids) ? u(r.target_ids) : "", c = Array.isArray(r.states) ? r.states.map(yn).join("、") : "", d = Array.isArray(r.reason_codes) ? r.reason_codes.join("、") : "";
			return [
				...o,
				"重跑",
				s,
				c,
				d
			].filter(Boolean).join(" · ");
		}
		return (t, n) => e.pending === null || e.pending.length ? (i(), R("div", Dn, [
			C("span", On, x(e.pending === null ? "暂时无法读取待找回的请求。" : `有 ${e.pending.length} 个请求未收到回执，草稿已保留。`), 1),
			e.pending && e.pending.length > 1 ? (i(), R("select", {
				key: 0,
				"aria-label": "待找回的请求",
				value: o.value?.storageKey,
				disabled: e.disabled,
				onChange: n[0] ||= (e) => a.value = e.target.value
			}, [(i(!0), R(_, null, c(e.pending, (e, t) => (i(), R("option", {
				key: e.storageKey,
				value: e.storageKey
			}, x(t + 1) + ". " + x(d(e)), 9, An))), 128))], 40, kn)) : m("", !0),
			C("button", {
				type: "button",
				class: "jobs-tb-btn",
				disabled: e.disabled,
				onClick: n[1] ||= (e) => r("recover", o.value)
			}, x(e.recovering ? "正在找回…" : "找回原请求"), 9, jn),
			e.pending && e.pending.length > 1 && s.value.length > 3 ? (i(), R("details", Mn, [C("summary", null, "查看所选请求的完整名单（" + x(s.value.length) + " 个）", 1), C("p", null, x(s.value.map((e) => `#${e}`).join("、")), 1)])) : m("", !0)
		])) : m("", !0);
	}
}), [["__scopeId", "data-v-dbf3d4c9"]]), Pn = {
	key: 0,
	class: "bulk-empty",
	role: "status"
}, Fn = ["aria-busy"], In = { class: "bulk-create-main" }, Ln = { class: "bulk-card bulk-create-card" }, Rn = { class: "bulk-step-head" }, zn = {
	class: "bulk-operation-grid",
	role: "radiogroup",
	"aria-label": "批量操作"
}, Bn = ["title"], Vn = [
	"value",
	"checked",
	"disabled",
	"onChange"
], Hn = {
	viewBox: "0 0 24 24",
	fill: "none",
	stroke: "currentColor",
	"stroke-width": "1.6",
	"stroke-linecap": "round",
	"stroke-linejoin": "round",
	"aria-hidden": "true"
}, Un = ["d"], Wn = { class: "bulk-card bulk-create-card" }, Gn = {
	key: 0,
	class: "bulk-error bulk-operation-warning",
	"data-bulk-operation-warning": ""
}, Kn = { class: "bulk-batch-fields" }, qn = { class: "bulk-field bulk-name-field" }, Jn = [
	"value",
	"disabled",
	"aria-invalid",
	"aria-describedby"
], Yn = { class: "bulk-field" }, Xn = [
	"max",
	"value",
	"disabled",
	"aria-invalid",
	"aria-describedby"
], Zn = {
	class: "bulk-card bulk-create-card",
	"data-bulk-account-scope": ""
}, Qn = { class: "bulk-step-head" }, $n = ["disabled"], er = {
	key: 0,
	class: "bulk-source-banner"
}, tr = ["disabled"], nr = { "data-bulk-filters": "" }, rr = { class: "bulk-query-top" }, ir = { class: "bulk-field bulk-query-search" }, ar = ["value", "disabled"], or = ["open"], sr = { class: "bulk-filter-popover-panel" }, cr = { class: "bulk-filter-popover-heading" }, lr = { class: "bulk-field" }, ur = ["value", "disabled"], dr = { class: "bulk-field" }, fr = ["value", "disabled"], pr = ["open"], mr = { class: "bulk-filter-popover-panel" }, hr = { class: "bulk-filter-popover-heading" }, gr = { class: "bulk-field" }, _r = ["value", "disabled"], vr = { class: "bulk-field" }, yr = ["value", "disabled"], br = {
	class: "bulk-column-filters",
	"aria-label": "账号列筛选"
}, xr = ["data-filter-field", "open"], Sr = ["onClick"], Cr = {
	key: 0,
	"data-filter-count": ""
}, wr = { class: "bulk-filter-popover-panel" }, Tr = { class: "bulk-filter-popover-heading" }, Er = ["aria-label"], Dr = {
	key: 0,
	class: "bulk-field"
}, Or = [
	"data-query-filter",
	"value",
	"disabled",
	"onInput"
], kr = {
	key: 1,
	class: "bulk-filter-options"
}, Ar = {
	key: 0,
	class: "bulk-filter-group-title"
}, jr = [
	"data-query-filter",
	"value",
	"checked",
	"disabled",
	"onChange"
], Mr = { key: 0 }, Nr = {
	key: 0,
	class: "bulk-muted"
}, Pr = {
	class: "bulk-query-chips",
	"data-query-chips": "",
	"aria-label": "已选账号条件"
}, Fr = [
	"data-clear-query",
	"aria-label",
	"disabled",
	"onClick"
], Ir = {
	key: 0,
	class: "bulk-filter-empty"
}, Lr = { class: "bulk-card bulk-create-side" }, Rr = { class: "bulk-side-sticky" }, zr = { class: "bulk-side-heading" }, Br = { "data-bulk-create-summary": "" }, Vr = {
	class: "bulk-side-big",
	"data-bulk-side-count": "",
	role: "status",
	"aria-live": "polite",
	"aria-atomic": "true"
}, Hr = {
	class: "bulk-side-hint",
	"data-bulk-create-hint": ""
}, Ur = { class: "bulk-side-meta" }, Wr = { "data-bulk-side-operation": "" }, Gr = { "data-bulk-side-scope": "" }, Kr = { "data-bulk-side-concurrency": "" }, qr = {
	key: 0,
	class: "bulk-side-warning",
	"data-bulk-side-warning": ""
}, Jr = {
	key: 1,
	id: "bulkCreateError",
	class: "bulk-error",
	"data-bulk-action-error": "",
	role: "alert"
}, Yr = { class: "bulk-side-actions" }, Xr = ["disabled"], Zr = ["disabled"], Qr = /*#__PURE__*/ I(/* @__PURE__ */ n({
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
		let r = e, a = $t(r.deps), { draft: u, loading: f, creating: p, recovering: h, error: v, errorField: b, existingBatchId: S, operations: w, operation: T, concurrencyMax: E, pendingReceipts: A, count: j, scopeLabel: M, summary: N, hint: I, availabilityWarning: L, chips: B, needsRefresh: V } = a, ee = y(), H = y(""), U = k(() => p.value || h.value), ne = a.accountFilters.filter((e) => !["email", "date"].includes(e.key)), re = {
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
			n ? r.add(t) : r.delete(t), a.setQueryField(e, [...r]);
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
		return o(() => r.seed, (e) => {
			e && a.applySeed(e);
		}, { immediate: !0 }), o(() => r.visible, (e) => {
			a.setVisible(e), e || (H.value = "");
		}, { immediate: !0 }), o(b, async (e) => {
			e && (await t(), Array.from(ee.value?.querySelectorAll("[name],[data-query],[data-query-filter]") || []).find((t) => (t.name || t.dataset.query || t.dataset.queryFilter) === e)?.focus({ preventScroll: !0 }));
		}), l(() => {
			r.visible && a.initialize();
		}), n({
			refresh: a.refresh,
			recover: a.recover,
			restoreSelectionRequest: a.restoreSelectionRequest,
			setVisible: a.setVisible,
			needsRefresh: V
		}), (t, n) => F(f) && !F(w).length ? (i(), R("div", Pn, "正在读取操作和筛选配置…")) : (i(), R("form", {
			key: 1,
			ref_key: "form",
			ref: ee,
			"data-bulk-create-form": "",
			class: "bulk-create-form",
			novalidate: "",
			"aria-busy": U.value,
			onSubmit: n[17] ||= D((e) => F(a).createBatch(), ["prevent"]),
			onKeydown: n[18] ||= g((e) => ae(e), ["esc"])
		}, [C("div", In, [
			C("section", Ln, [C("div", Rn, [
				n[19] ||= C("span", { class: "bulk-step-no" }, "1", -1),
				n[20] ||= C("div", null, [C("h3", null, "选择操作"), C("p", { class: "bulk-section-note" }, "本次要对账号做什么")], -1),
				C("button", {
					type: "button",
					class: "bulk-link",
					"data-bulk-action": "list",
					onClick: n[0] ||= (t) => e.deps.callbacks.navigate("list")
				}, "← 返回批次列表")
			]), C("div", zn, [(i(!0), R(_, null, c(F(w), (e) => (i(), R("label", {
				key: e.key,
				class: "bulk-operation",
				title: e.availability?.available === !1 ? e.availability.reason || "当前不可用" : ""
			}, [
				C("input", {
					type: "radio",
					name: "operation_key",
					value: e.key,
					checked: F(u).operation_key === e.key,
					disabled: U.value,
					required: "",
					onChange: (t) => F(a).setOperation(e.key)
				}, null, 40, Vn),
				(i(), R("svg", Hn, [C("path", { d: ie[e.key] || ie.account_completion }, null, 8, Un)])),
				C("span", null, [C("strong", null, x(e.label || e.key), 1), C("small", null, x(re[e.key] || "批量账号操作"), 1)]),
				n[21] ||= C("span", {
					class: "bulk-operation-check",
					"aria-hidden": "true"
				}, "✓", -1)
			], 8, Bn))), 128))])]),
			C("section", Wn, [
				n[24] ||= C("div", { class: "bulk-step-head" }, [C("span", { class: "bulk-step-no" }, "2"), C("div", null, [C("h3", null, "批次设置")])], -1),
				F(L) ? (i(), R("p", Gn, x(F(L)), 1)) : m("", !0),
				C("div", Kn, [C("label", qn, [n[22] ||= z("批次名称", -1), C("input", {
					name: "name",
					maxlength: "120",
					value: F(u).name,
					placeholder: "留空自动命名",
					disabled: U.value,
					"aria-invalid": F(b) === "name" || void 0,
					"aria-describedby": F(b) === "name" ? "bulkCreateError" : void 0,
					onInput: n[1] ||= (e) => F(a).setDraftField("name", G(e))
				}, null, 40, Jn)]), C("label", Yn, [n[23] ||= z("本批并发上限", -1), C("input", {
					name: "max_concurrency",
					type: "number",
					min: "1",
					max: F(E),
					step: "1",
					value: F(u).max_concurrency,
					required: "",
					disabled: U.value,
					"aria-invalid": F(b) === "max_concurrency" || void 0,
					"aria-describedby": F(b) === "max_concurrency" ? "bulkCreateError" : void 0,
					onInput: n[2] ||= (e) => F(a).setDraftField("max_concurrency", G(e))
				}, null, 40, Xn)])])
			]),
			C("section", Zn, [
				C("div", Qn, [
					n[25] ||= C("span", { class: "bulk-step-no" }, "3", -1),
					n[26] ||= C("div", null, [C("h3", null, "账号范围"), C("p", { class: "bulk-section-note" }, "与账号列表使用同一套筛选")], -1),
					C("button", {
						type: "button",
						class: "bulk-link",
						"data-bulk-action": "clear-filters",
						disabled: U.value,
						onClick: n[3] ||= (...e) => F(a).clearFilters && F(a).clearFilters(...e)
					}, "清空条件", 8, $n)
				]),
				F(u).source ? (i(), R("div", er, [C("span", null, x(F(u).source.kind === "ids" ? "使用已选账号" : `沿用批次 #${F(u).source.batch_id} 的账号名单`), 1), C("button", {
					type: "button",
					class: "bulk-link",
					"data-bulk-action": "use-query",
					disabled: U.value,
					onClick: n[4] ||= (...e) => F(a).clearFilters && F(a).clearFilters(...e)
				}, "改为按条件筛选", 8, tr)])) : m("", !0),
				s(C("div", nr, [
					C("div", rr, [
						C("label", ir, [n[27] ||= C("span", { class: "bulk-sr-only" }, "邮箱或姓名", -1), C("input", {
							"data-query": "email",
							type: "search",
							value: F(u).query.filters.email,
							autocomplete: "off",
							placeholder: "搜索邮箱或姓名",
							disabled: U.value,
							onInput: n[5] ||= (e) => F(a).setQueryField("email", G(e))
						}, null, 40, ar)]),
						C("details", {
							class: "bulk-filter-popover",
							"data-filter-dates": "",
							open: H.value === "date",
							onFocusout: oe
						}, [C("summary", { onClick: n[6] ||= D((e) => q("date", e), ["prevent"]) }, [...n[28] ||= [z("创建日期", -1), C("svg", {
							viewBox: "0 0 16 16",
							"aria-hidden": "true"
						}, [C("path", { d: "m4 6 4 4 4-4" })], -1)]]), C("div", sr, [
							C("div", cr, [n[29] ||= C("strong", null, "创建日期", -1), C("button", {
								type: "button",
								"aria-label": "关闭创建日期筛选",
								onClick: n[7] ||= (e) => ae(e)
							}, "完成")]),
							C("label", lr, [n[30] ||= z("创建日期从", -1), C("input", {
								"data-query": "date_from",
								type: "date",
								value: F(u).query.date_from,
								disabled: U.value,
								onInput: n[8] ||= (e) => F(a).setQueryField("date_from", G(e))
							}, null, 40, ur)]),
							C("label", dr, [n[31] ||= z("创建日期至（含当天）", -1), C("input", {
								"data-query": "date_to",
								type: "date",
								value: F(u).query.date_to,
								disabled: U.value,
								onInput: n[9] ||= (e) => F(a).setQueryField("date_to", G(e))
							}, null, 40, fr)])
						])], 40, or),
						C("details", {
							class: "bulk-filter-popover",
							open: H.value === "more",
							onFocusout: oe
						}, [C("summary", { onClick: n[10] ||= D((e) => q("more", e), ["prevent"]) }, [...n[32] ||= [z("更多查询", -1), C("svg", {
							viewBox: "0 0 16 16",
							"aria-hidden": "true"
						}, [C("path", { d: "m4 6 4 4 4-4" })], -1)]]), C("div", mr, [
							C("div", hr, [n[33] ||= C("strong", null, "更多查询", -1), C("button", {
								type: "button",
								"aria-label": "关闭更多查询筛选",
								onClick: n[11] ||= (e) => ae(e)
							}, "完成")]),
							C("label", gr, [n[34] ||= z("高级搜索", -1), C("input", {
								"data-query": "q",
								type: "search",
								value: F(u).query.q,
								placeholder: "如：协议 jp",
								autocomplete: "off",
								disabled: U.value,
								onInput: n[12] ||= (e) => F(a).setQueryField("q", G(e))
							}, null, 40, _r)]),
							C("label", vr, [n[36] ||= z("归档范围", -1), C("select", {
								"data-query": "archived",
								value: F(u).query.archived,
								disabled: U.value,
								onChange: n[13] ||= (e) => F(a).setQueryField("archived", G(e))
							}, [...n[35] ||= [
								C("option", { value: "0" }, "未归档", -1),
								C("option", { value: "only" }, "仅归档", -1),
								C("option", { value: "all" }, "全部", -1)
							]], 40, yr)])
						])], 40, pr)
					]),
					C("div", br, [(i(!0), R(_, null, c(F(ne), (e) => (i(), R("details", {
						key: e.key,
						class: O(["bulk-filter-popover", { "has-value": e.kind === "text" ? !!F(W)(F(u).query, e.key) : !!F(te)(F(u).query, e.key).length }]),
						"data-filter-field": e.key,
						open: H.value === e.key,
						onFocusout: oe
					}, [C("summary", { onClick: D((t) => q(e.key, t), ["prevent"]) }, [
						z(x(e.label), 1),
						e.kind === "enum" && F(te)(F(u).query, e.key).length ? (i(), R("span", Cr, x(F(te)(F(u).query, e.key).length), 1)) : m("", !0),
						n[37] ||= C("svg", {
							viewBox: "0 0 16 16",
							"aria-hidden": "true"
						}, [C("path", { d: "m4 6 4 4 4-4" })], -1)
					], 8, Sr), C("div", wr, [C("div", Tr, [C("strong", null, x(e.label), 1), C("button", {
						type: "button",
						"aria-label": `关闭${e.label}筛选`,
						onClick: n[14] ||= (e) => ae(e)
					}, "完成", 8, Er)]), e.kind === "text" ? (i(), R("label", Dr, [z(x(e.label), 1), C("input", {
						"data-query-filter": e.key,
						value: F(W)(F(u).query, e.key),
						inputmode: "numeric",
						placeholder: "输入账号 ID",
						disabled: U.value,
						onInput: (t) => F(a).setQueryField(e.key, G(t))
					}, null, 40, Or)])) : (i(), R("div", kr, [(i(!0), R(_, null, c(F(a).filterOptionGroups(e.key), (t) => (i(), R(_, { key: t.key }, [t.label ? (i(), R("p", Ar, x(t.label), 1)) : m("", !0), (i(!0), R(_, null, c(t.options, (t) => (i(), R("label", { key: t.value }, [
						C("input", {
							type: "checkbox",
							"data-query-filter": e.key,
							value: t.value,
							checked: F(te)(F(u).query, e.key).includes(t.value),
							disabled: U.value,
							onChange: (n) => K(e.key, t.value, n.target.checked)
						}, null, 40, jr),
						C("span", null, x(t.label), 1),
						e.key === "promotion" && t.count !== null && t.count !== void 0 ? (i(), R("small", Mr, x(t.count), 1)) : m("", !0)
					]))), 128))], 64))), 128)), F(a).filterOptions(e.key).length ? m("", !0) : (i(), R("span", Nr, "暂无可用选项"))]))])], 42, xr))), 128))]),
					C("div", Pr, [(i(!0), R(_, null, c(F(B), (e) => (i(), R("button", {
						key: e.key,
						type: "button",
						class: "bulk-filter-chip",
						"data-clear-query": e.key,
						"aria-label": e.removeLabel,
						disabled: U.value,
						onClick: (t) => F(a).clearFilter(e.key)
					}, [z(x(e.label), 1), n[38] ||= C("span", { "aria-hidden": "true" }, "×", -1)], 8, Fr))), 128)), F(B).length ? m("", !0) : (i(), R("span", Ir, "全部未归档账号"))])
				], 512), [[P, !F(u).source]])
			])
		]), C("aside", Lr, [C("div", Rr, [
			C("div", zr, [C("div", null, [n[39] ||= C("span", { class: "bulk-side-kicker" }, "执行摘要", -1), C("strong", Br, x(F(N)), 1)])]),
			C("div", Vr, x(F(j) == null ? F(u).source ? "创建时确认" : "匹配中" : `${F(j)} 个`), 1),
			C("p", Hr, x(F(I)), 1),
			C("dl", Ur, [
				C("div", null, [n[40] ||= C("dt", null, "操作", -1), C("dd", Wr, x(F(T)?.label || F(u).operation_key), 1)]),
				C("div", null, [n[41] ||= C("dt", null, "范围", -1), C("dd", Gr, x(F(M)), 1)]),
				C("div", null, [n[42] ||= C("dt", null, "本批并发", -1), C("dd", Kr, x(F(u).max_concurrency), 1)])
			]),
			F(j) != null && F(j) >= 200 ? (i(), R("p", qr, "本批将处理 " + x(F(j)) + " 个账号。", 1)) : m("", !0),
			F(v) ? (i(), R("p", Jr, x(F(v)), 1)) : m("", !0),
			F(S) ? (i(), R("button", {
				key: 2,
				type: "button",
				class: "bulk-link",
				onClick: n[15] ||= (t) => e.deps.callbacks.navigate("detail", { batch_id: F(S) })
			}, "查看批次 #" + x(F(S)), 1)) : m("", !0),
			d(Nn, {
				pending: F(A),
				disabled: U.value,
				recovering: F(h),
				onRecover: F(a).recover
			}, null, 8, [
				"pending",
				"disabled",
				"recovering",
				"onRecover"
			]),
			C("div", Yr, [C("button", {
				type: "submit",
				class: "jobs-tb-btn jobs-tb-btn--primary",
				"data-bulk-submit": "",
				disabled: U.value || F(j) === 0 || !F(w).length
			}, x(F(p) ? "正在创建批次…" : "创建并执行"), 9, Xr), C("button", {
				type: "button",
				class: "jobs-tb-btn",
				"data-bulk-action": "create-paused",
				disabled: U.value || F(j) === 0 || !F(w).length,
				onClick: n[16] ||= (e) => F(a).createBatch(!0)
			}, x(F(p) ? "正在创建批次…" : "创建并暂停"), 9, Zr)]),
			n[43] ||= C("p", { class: "bulk-side-foot" }, "提交时固定账号范围，暂停后可继续原批次", -1)
		])])], 40, Fn));
	}
}), [["__scopeId", "data-v-0233587d"]]), $r = [
	"failed",
	"partial_success",
	"not_executed",
	"cancelled"
];
function ei(e, t, n = e().view === "detail") {
	let r = y({ ...e() }), i = y(n), a = j(null), s = j(null), c = j(null), l = j([]), u = y(null), d = y(/* @__PURE__ */ new Set()), f = y([]), m = y(null), h = y(!1), g = y(!1), _ = y(!1), v = y(!1), b = y(!1), x = y(!1), S = y(""), C = y(""), w = y(""), T = j(null), E = !1, D = 0, O = !1, A, M = null, N = "", P = null, F = "", I = null, L = "", R = /* @__PURE__ */ new Map(), z = () => `${r.value.batch_id || ""}:${r.value.round_id || ""}`, B = () => `${z()}:${r.value.result_state || ""}`, V = () => `${B()}:${r.value.cursor || ""}`;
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
		return !E && R.get(e) === t && !t.controller.signal.aborted;
	}
	function te(...e) {
		for (let t of e) R.get(t)?.controller.abort(), R.delete(t);
		e.includes("detail") && (M = null, N = ""), e.includes("targets") && (P = null, F = ""), e.includes("report") && (I = null, L = "");
	}
	function U() {
		let e = new URLSearchParams({ view: r.value.round_id ? "round" : "current" });
		return r.value.round_id && e.set("round_id", Z(r.value.round_id)), e;
	}
	function W(e = "") {
		return `/batches/${Z(r.value.batch_id)}${e}`;
	}
	function ne(e) {
		return e instanceof Error ? e.message : String(e);
	}
	function re(e) {
		let t = new Map(l.value.map((e) => [Z(e.id), e]));
		if (Array.isArray(e)) for (let n of e) {
			let e = Q(n);
			t.set(Z(e.id), e);
		}
		l.value = [...t.values()].sort((e, t) => Number(t.round_no) - Number(e.round_no));
	}
	let ie = k(() => xn(a.value?.summary || a.value?.counts)), G = k(() => Q(a.value?.control)), K = k(() => G.value.revision ?? a.value?.control_revision), ae = k(() => ["ended", "completed"].includes(String(G.value.state || a.value?.control_state))), q = k(() => !!(G.value.paused || a.value?.is_paused)), oe = k(() => f.value.length > 0), J = k(() => s.value?.page?.has_more && s.value.page.next_cursor || null), se = k(() => i.value && r.value.view === "detail" && (!ae.value || !!m.value || !!G.value.pending)), Y = k(() => Object.hasOwn(en, bn(a.value)));
	function ce(e) {
		return !a.value || x.value || T.value || ae.value || G.value.pending ? !0 : e === "pause" ? q.value : e === "resume" ? !q.value : Q(a.value.capabilities || Q(a.value.operation).capabilities)[e] === !1;
	}
	function X(e = !1) {
		if (!i.value || r.value.view !== "detail") return Promise.resolve();
		let n = V();
		if (P && F === n) return e || (_.value = !0), P;
		let a = ee("targets");
		_.value = !e || !s.value, e || (C.value = "");
		let o = (async () => {
			try {
				let e = U();
				e.set("page_size", "50"), r.value.cursor && e.set("cursor", r.value.cursor), r.value.result_state && e.set("state[]", r.value.result_state);
				let n = await t.api.request(`${W("/targets")}?${e}`, { signal: a.controller.signal });
				if (H("targets", a)) {
					C.value = "";
					for (let e of n.items) Sn(e);
					s.value = n;
				}
			} catch (e) {
				H("targets", a) && (C.value = ne(e));
			} finally {
				H("targets", a) && (_.value = !1);
			}
		})();
		return P = o, F = n, o.finally(() => {
			P === o && (P = null, F = "");
		});
	}
	function le(e = !1, n = !e && !!c.value) {
		if (!i.value || r.value.view !== "detail" || !h.value || !Y.value) return Promise.resolve();
		let o = z();
		if (I && L === o) return n || (v.value = !0), I;
		let s = ae.value || Q(a.value?.selected_round).state === "completed", l = s && c.value?.phase === "completed" && c.value.summary_revision === a.value?.summary_revision && A === K.value;
		if (!e && (l || !s && (c.value || w.value) && t.now() - D < 1e4)) return Promise.resolve();
		let u = ee("report"), d = K.value, f = a.value?.summary_revision;
		v.value = !n || !c.value;
		let p = !1, m, g;
		return m = (async () => {
			try {
				let e = await t.api.request(`${W("/report")}?${U()}`, { signal: u.controller.signal });
				if (!H("report", u)) return;
				c.value = e, w.value = "", A = d, p = (ae.value || Q(a.value?.selected_round).state === "completed") && (f !== a.value?.summary_revision || d !== K.value);
			} catch (e) {
				H("report", u) && (w.value = ne(e));
			} finally {
				H("report", u) && (v.value = !1, D = t.now());
			}
			p && (I === g && (I = null, L = ""), le(!1, !0));
		})(), g = m.finally(() => {
			I === g && (I = null, L = "");
		}), I = g, L = o, g;
	}
	function ue() {
		return !i.value || r.value.view !== "detail" || !Y.value ? Promise.resolve() : (h.value = !0, le(!!w.value));
	}
	function de() {
		h.value = !1, te("report"), v.value = !1;
	}
	function fe(e = !1) {
		if (E || !i.value || r.value.view !== "detail" || !r.value.batch_id) return Promise.resolve();
		let t = e || !a.value;
		if (M && N === z()) return t && (g.value = !0), M;
		N = z();
		let n = pe(e).finally(() => {
			M === n && (M = null, N = "");
		});
		return M = n, n;
	}
	async function pe(e = !1) {
		if (E || !i.value || r.value.view !== "detail" || !r.value.batch_id) return;
		let n = e || !a.value, o = ee("detail");
		g.value = n, e && (S.value = "");
		try {
			let n = await t.api.request(`${W()}?${U()}`, { signal: o.controller.signal });
			if (!H("detail", o)) return;
			S.value = "";
			let r = a.value?.summary_revision;
			if (a.value = n, re(n.rounds_head), n.selected_round && re([n.selected_round]), O || (u.value = typeof n.rounds_next_cursor == "string" ? n.rounds_next_cursor : null), m.value) {
				let e = l.value.find((e) => e.id === m.value);
				if (e && e.state !== "preparing") {
					if (m.value = null, e.state === "failed") {
						let n = e.preparation_error_code;
						t.callbacks.notify(`重跑名单准备失败${n ? `（${n}）` : ""}。`);
					} else e.completion_reason === "cancelled_before_freeze" ? t.callbacks.notify("重跑准备已取消，当前结果归属不变。") : t.callbacks.notify("重跑名单已固定，可以切换查看新轮次。");
				}
			}
			le(e, !e && !!c.value), (e || !s.value || r !== n.summary_revision) && await X(!e);
		} catch (e) {
			H("detail", o) && (S.value = ne(e));
		} finally {
			H("detail", o) && (g.value = !1);
		}
	}
	async function me() {
		if (!i.value || r.value.view !== "detail" || !u.value || b.value) return;
		let e = ee("rounds");
		b.value = !0;
		try {
			let n = new URLSearchParams({
				page_size: "20",
				cursor: u.value
			}), r = await t.api.request(`${W("/rounds")}?${n}`, { signal: e.controller.signal });
			H("rounds", e) && (re(r.items), u.value = r.page.has_more && r.page.next_cursor || null, O = !0);
		} catch (n) {
			if (H("rounds", e)) {
				let e = ne(n);
				t.callbacks.notify(/失败|错误/.test(e) ? e : `加载更多轮次失败：${e}`);
			}
		} finally {
			H("rounds", e) && (b.value = !1);
		}
	}
	function he(e, n = !1) {
		n || (f.value = []), r.value = {
			...r.value,
			...e
		}, t.callbacks.updateNavigation(e);
	}
	async function ge() {
		J.value && !_.value && (f.value.push(r.value.cursor || ""), he({ cursor: J.value }, !0));
	}
	async function _e() {
		oe.value && !_.value && he({ cursor: f.value.pop() || "" }, !0);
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
		let n = new Set(d.value);
		t ? n.add(Z(e)) : n.delete(e), d.value = n;
	}
	function Se(e) {
		for (let t of s.value?.items || []) xe(Sn(t), e);
	}
	function Ce() {
		d.value = /* @__PURE__ */ new Set();
	}
	function we(e) {
		return (e === "unsuccessful" ? $r : [e]).reduce((e, t) => e + (ie.value[t] || 0), 0);
	}
	function Te() {
		T.value = null;
	}
	async function Ee(e) {
		if (!(x.value || E || !i.value || r.value.view !== "detail" || e.navigationKey !== V())) {
			x.value = !0, T.value = null;
			try {
				let n = await t.intents.submit(e.intentScope, e.path, e.body);
				if (t.callbacks.notify(e.kind === "retry" ? "重跑已受理，正在按固定时点的结果准备新轮次。" : "控制请求已受理，正在读取批次最新状态。"), E || e.navigationKey !== V()) return;
				e.kind === "retry" && (m.value = Z(n.round_id || n.id), Ce()), await fe(!0);
			} catch (n) {
				if (!E && e.navigationKey === V()) {
					let r = ne(n);
					t.callbacks.notify(/失败|错误/.test(r) ? r : `${e.kind === "retry" ? "重跑失败" : "操作失败"}：${r}`);
					let i = Q(n).code;
					["control_revision_conflict", "control_revision_changed"].includes(String(i)) && await fe(!0);
				}
			} finally {
				x.value = !1;
			}
		}
	}
	async function De() {
		let e = T.value;
		e && await Ee(e);
	}
	async function Oe(e) {
		if (!a.value || x.value || T.value) return;
		let t = e === "selected";
		if (!t && e !== "unsuccessful" && !$r.includes(e)) return;
		let n = t ? [...d.value] : [], i = t ? n.length : we(e);
		if (!i) return;
		let o = Z(r.value.batch_id), s = r.value.round_id ? Z(r.value.round_id) : null, c = {
			title: "确认重跑",
			description: `将在当前批次下新建一轮，重跑 ${i} 个账号；不会覆盖历史轮次。`,
			label: `重跑 ${i} 个`,
			count: i,
			scopeLabel: s ? "当前轮" : "当前结果",
			path: `/batches/${o}/rounds`,
			intentScope: `retry:${o}`,
			navigationKey: V(),
			kind: "retry",
			body: {
				source: {
					view: s ? "round" : "current",
					round_id: s,
					observed_summary_revision: a.value.summary_revision,
					observed_target_count: i
				},
				selection: t ? {
					kind: "targets",
					target_ids: n
				} : {
					kind: "result_filter",
					states: e === "unsuccessful" ? [...$r] : [e]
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
		let t = ["pause", "resume"].includes(e), n = e === "request_stop", i = Z(r.value.batch_id), o = r.value.round_id ? Z(r.value.round_id) : null, s = (n ? ["running", "waiting"] : [
			"pending_submit",
			"waiting_account",
			"queued",
			"waiting"
		]).reduce((e, t) => e + (ie.value[t] || 0), 0), c = {
			title: n ? "停止正在执行" : "取消排队账号",
			description: n ? "已开始执行的账号会收到协作停止请求，正在收尾的步骤会完成，不会立即强制中断。" : "尚未开始的目标会取消；已开始账号链的必要步骤会继续收尾。",
			label: n ? "停止执行" : "取消排队",
			count: s,
			scopeLabel: !t && o ? "当前轮" : "整个批次",
			path: `/batches/${i}/control`,
			intentScope: `control:${i}:${e}`,
			navigationKey: V(),
			kind: "control",
			body: {
				action: e,
				expected_control_revision: G.value.revision ?? a.value?.control_revision,
				scope: !t && o ? {
					kind: "round",
					round_id: o
				} : { kind: "batch" }
			}
		};
		t ? await Ee(c) : T.value = c;
	}
	function Ae(e) {
		if (!a.value) return;
		let n = Q(a.value.selection_summary).query || a.value.query_spec || Q(a.value.selection).query_spec;
		(e || n) && t.callbacks.copyBatch?.(n || {}, e ? {
			kind: "batch_targets",
			batch_id: Z(r.value.batch_id),
			selection: { kind: "all" }
		} : null, bn(a.value));
	}
	function je(e) {
		i.value = e, e || (te("detail", "targets", "report", "rounds"), g.value = !1, _.value = !1, v.value = !1, b.value = !1, T.value = null);
	}
	return o(e, (e) => {
		JSON.stringify(e) !== JSON.stringify(r.value) && (f.value = [], r.value = { ...e });
	}, {
		deep: !0,
		flush: "sync"
	}), o(() => r.value.view, (e) => {
		e !== "detail" && (de(), je(!1));
	}, { flush: "sync" }), o(() => [
		z(),
		B(),
		r.value.cursor || "",
		r.value.batch_id
	], (e, t) => {
		T.value = null, !t || e[0] !== t[0] ? (e[3] !== t?.[3] && (h.value = !1), te("detail", "targets", "report", "rounds"), a.value = null, s.value = null, c.value = null, l.value = [], u.value = null, O = !1, D = 0, A = void 0, S.value = "", w.value = "", C.value = "", g.value = !1, _.value = !1, v.value = !1, b.value = !1, Ce(), f.value = [], m.value = null, fe()) : (e[1] !== t[1] && (Ce(), f.value = []), s.value = null, X());
	}, {
		immediate: !0,
		flush: "sync"
	}), p(() => {
		E = !0, te("detail", "targets", "report", "rounds"), T.value = null;
	}), {
		navigation: r,
		detail: a,
		targets: s,
		report: c,
		reportOpen: h,
		rounds: l,
		roundsCursor: u,
		selected: d,
		pendingRound: m,
		loading: g,
		targetsLoading: _,
		reportLoading: v,
		roundsLoading: b,
		writing: x,
		error: S,
		targetError: C,
		reportError: w,
		confirmation: T,
		counts: ie,
		ended: ae,
		paused: q,
		needsPolling: se,
		hasReport: Y,
		hasPrevious: oe,
		nextCursor: J,
		controlDisabled: ce,
		refresh: fe,
		loadTargets: X,
		openReport: ue,
		closeReport: de,
		refreshReport: le,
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
var ti = {
	key: 0,
	class: "bulk-business-groups"
}, ni = { class: "bulk-business-heading" }, ri = { class: "bulk-business-metrics" }, ii = {
	key: 1,
	class: "bulk-report-empty"
}, ai = /* @__PURE__ */ n({
	__name: "BulkBusinessStats",
	props: {
		metrics: {},
		groups: {}
	},
	setup(e) {
		let t = e, n = k(() => t.groups ?? mn(t.metrics));
		return (e, t) => n.value.length ? (i(), R("div", ti, [(i(!0), R(_, null, c(n.value, (e) => (i(), R("section", {
			key: e.title,
			class: "bulk-business-group"
		}, [C("header", ni, [C("h4", null, x(e.title), 1), C("span", null, x(e.title === "国家查询项" ? "项" : "账号数"), 1)]), C("dl", ri, [(i(!0), R(_, null, c(e.items, (e) => (i(), R("div", { key: e.title }, [C("dt", null, x(e.title), 1), C("dd", null, x(F($)(e.value)), 1)]))), 128))])]))), 128))])) : (i(), R("p", ii, "暂无已确认的功能统计。"));
	}
}), oi = ["aria-label"], si = { role: "status" }, ci = {
	key: 1,
	class: "bulk-plan-report",
	"aria-labelledby": "bulkPlanReportTitle"
}, li = { class: "bulk-report-header" }, ui = { class: "bulk-report-heading-line" }, di = { id: "bulkPlanReportTitle" }, fi = { class: "bulk-report-updated" }, pi = {
	key: 0,
	class: "bulk-report-sync",
	role: "status"
}, mi = { class: "bulk-report-outcomes" }, hi = { class: "bulk-report-outcome-note" }, gi = { class: "bulk-report-execution" }, _i = { "aria-label": "账号执行耗时" }, vi = { class: "bulk-report-section-head" }, yi = { class: "bulk-report-durations" }, bi = { class: "is-average" }, xi = { class: "bulk-report-note" }, Si = {
	key: 0,
	"aria-label": "AT 检查与自动刷新"
}, Ci = { class: "bulk-report-at-causes" }, wi = { class: "bulk-report-at-results" }, Ti = { class: "bulk-report-note" }, Ei = {
	key: 1,
	"aria-label": "功能统计"
}, Di = {
	key: 1,
	class: "bulk-report-distributions"
}, Oi = {
	class: "bulk-report-offers",
	"aria-label": "优惠结果"
}, ki = { class: "bulk-report-offer-totals" }, Ai = { class: "bulk-report-offer-list" }, ji = { class: "bulk-report-offer-line" }, Mi = {
	class: "bulk-report-rail",
	"aria-hidden": "true"
}, Ni = { class: "bulk-report-kind-list" }, Pi = {
	key: 0,
	class: "bulk-report-empty"
}, Fi = {
	class: "bulk-report-plans",
	"aria-label": "当前订阅套餐"
}, Ii = { class: "bulk-report-plan-list" }, Li = {
	key: 0,
	class: "bulk-report-empty"
}, Ri = {
	key: 2,
	class: "bulk-business-details"
}, zi = /* @__PURE__ */ n({
	__name: "BulkReport",
	props: {
		report: {},
		formatDateTime: { type: Function }
	},
	setup(e) {
		let t = e, n = k(() => Object.hasOwn(en, String(t.report.operation_key))), r = k(() => Q(t.report.totals)), a = k(() => Q(t.report.duration)), o = k(() => Q(t.report.at_refresh)), s = k(() => Q(t.report.offers)), l = k(() => t.report.phase === "completed"), u = k(() => t.report.operation_key === "plan_check"), f = k(() => tn(t.report.plans).sort((e, t) => e.plan === "unknown" ? 1 : t.plan === "unknown" ? -1 : (rn(t.accounts) || 0) - (rn(e.accounts) || 0))), p = k(() => tn(s.value.by_plan).sort((e, t) => (rn(t.accounts) || 0) - (rn(e.accounts) || 0) || un(e.plan).localeCompare(un(t.plan)))), h = k(() => Math.max(0, ...f.value.map((e) => rn(e.accounts) || 0))), g = k(() => Math.max(0, ...p.value.map((e) => rn(e.accounts) || 0))), y = k(() => mn(t.report.business_summary)), b = [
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
		], S = [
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
		return (t, E) => n.value && e.report.population_ready === !1 ? (i(), R("section", {
			key: 0,
			class: "bulk-plan-report bulk-report-placeholder",
			"aria-label": F(nn)(e.report.operation_key) + "报告"
		}, [C("h3", null, x(F(nn)(e.report.operation_key)) + "报告", 1), C("p", si, x(F(on)(e.report)) + " · " + x(e.report.phase === "preparing" ? "账号名单准备中，固定后生成报告。" : "该轮名单未固定，无法生成账号统计。"), 1)], 8, oi)) : n.value ? (i(), R("section", ci, [
			C("header", li, [C("div", null, [C("div", ui, [C("h3", di, x(F(nn)(e.report.operation_key)) + x(l.value ? "完成报告" : "实时报告"), 1), C("span", { class: O(["bulk-report-phase", { "is-completed": l.value }]) }, x(l.value ? "已完成" : e.report.phase === "preparing" ? "名单准备中" : "统计更新中"), 3)]), C("p", null, x(F(on)(e.report)) + " · " + x(F($)(r.value.accounts)) + " 个账号", 1)]), C("span", fi, "更新于 " + x(e.formatDateTime(e.report.generated_at)), 1)]),
			F(Q)(e.report.projection).state && F(Q)(e.report.projection).state !== "current" ? (i(), R("p", pi, x(F(Q)(e.report.projection).state === "failed" ? "结果汇总暂时失败，以下统计尚未收齐，请稍后刷新。" : "执行结果正在汇总，以下统计尚未收齐。"), 1)) : m("", !0),
			C("dl", mi, [(i(), R(_, null, c(b, ([e, t, n]) => C("div", {
				key: t,
				class: O(["bulk-report-metric", n])
			}, [C("dt", null, x(e), 1), C("dd", null, [z(x(F($)(r.value[t])), 1), E[0] ||= C("span", null, "个", -1)])], 2)), 64))]),
			C("div", hi, [
				C("span", null, "已结束 " + x(F($)(r.value.completed)) + " / " + x(F($)(r.value.accounts)) + " 个", 1),
				C("span", null, "未执行 " + x(F($)(r.value.not_executed)) + " 个", 1),
				C("span", null, "已取消 " + x(F($)(r.value.cancelled)) + " 个", 1)
			]),
			C("div", gi, [C("section", _i, [
				C("div", vi, [E[1] ||= C("h4", null, "账号执行耗时", -1), C("span", null, "已结束样本 " + x(F($)(a.value.sample_count)) + " 个", 1)]),
				C("dl", yi, [
					C("div", bi, [E[2] ||= C("dt", null, "平均耗时", -1), C("dd", null, x(F(an)(a.value.avg_seconds)), 1)]),
					C("div", null, [E[3] ||= C("dt", null, "最快", -1), C("dd", null, x(F(an)(a.value.min_seconds)), 1)]),
					C("div", null, [E[4] ||= C("dt", null, "最慢", -1), C("dd", null, x(F(an)(a.value.max_seconds)), 1)])
				]),
				C("p", xi, [z(" 从账号开始执行到结束，" + x(u.value ? "含自动刷新及链内等待" : "含链内等待") + "，不含开始前排队。", 1), (F(rn)(a.value.missing_count) || 0) > 0 ? (i(), R(_, { key: 0 }, [z(x(F($)(a.value.missing_count)) + " 个已结束账号缺少有效耗时，未计入均值。", 1)], 64)) : F(rn)(a.value.sample_count) === 0 ? (i(), R(_, { key: 1 }, [z(" 暂无有效耗时样本。")], 64)) : m("", !0)])
			]), u.value ? (i(), R("section", Si, [
				E[8] ||= C("div", { class: "bulk-report-section-head" }, [C("h4", null, "AT 检查与自动刷新"), C("span", null, "按账号去重")], -1),
				C("dl", Ci, [(i(), R(_, null, c(S, ([e, t]) => C("div", {
					key: t,
					class: "bulk-report-minor"
				}, [C("dt", null, x(e), 1), C("dd", null, [z(x(F($)(o.value[t])), 1), E[5] ||= C("span", null, "个", -1)])])), 64))]),
				C("dl", wi, [(i(), R(_, null, c(w, ([e, t, n]) => C("div", {
					key: t,
					class: O(["bulk-report-minor", n])
				}, [C("dt", null, x(e), 1), C("dd", null, [z(x(F($)(o.value[t])), 1), E[6] ||= C("span", null, "个", -1)])], 2)), 64))]),
				C("p", Ti, [
					F(rn)(o.value.not_needed_accounts) === null ? m("", !0) : (i(), R(_, { key: 0 }, [z("未触发刷新 " + x(F($)(o.value.not_needed_accounts)) + " 个 · ", 1)], 64)),
					z("刷新状态待确认 " + x(F($)(o.value.unknown_accounts)) + " 个", 1),
					F(rn)(o.value.not_executed_accounts) === null ? m("", !0) : (i(), R(_, { key: 1 }, [z(" · 未开始执行 " + x(F($)(o.value.not_executed_accounts)) + " 个", 1)], 64)),
					E[7] ||= z("。待确认含执行中尚无结果及历史证据缺失；触发原因可能重叠，远端拒绝不等于本地过期。 ", -1)
				])
			])) : (i(), R("section", Ei, [E[9] ||= C("div", { class: "bulk-report-section-head" }, [C("h4", null, "功能统计"), C("span", null, "当前查看范围")], -1), d(ai, { groups: y.value }, null, 8, ["groups"])]))]),
			u.value ? (i(), R("div", Di, [C("section", Oi, [
				E[13] ||= C("div", { class: "bulk-report-section-head" }, [C("div", null, [C("h4", null, "优惠结果"), C("p", null, "统计本次查到的可用优惠，按账号去重")])], -1),
				C("dl", ki, [(i(), R(_, null, c(T, ([e, t, n]) => C("div", {
					key: t,
					class: O(["bulk-report-metric", { "is-accent": t === "with_offer_accounts" }])
				}, [
					C("dt", null, x(e), 1),
					C("dd", null, [z(x(F($)(s.value[t])), 1), E[10] ||= C("span", null, "个", -1)]),
					C("small", null, x(n), 1)
				], 2)), 64))]),
				C("div", Ai, [(i(!0), R(_, null, c(p.value, (e) => (i(), R("div", {
					key: String(e.plan),
					class: "bulk-report-offer-row"
				}, [
					C("div", ji, [C("strong", null, x(F(un)(e.plan)), 1), C("span", null, [C("b", null, x(F($)(e.accounts)), 1), E[11] ||= z(" 个账号", -1)])]),
					C("span", Mi, [C("span", { style: v({ width: F(fn)(e.accounts, g.value) }) }, null, 4)]),
					C("dl", Ni, [(i(!0), R(_, null, c(F(tn)(e.kinds), (e) => (i(), R("div", { key: String(e.kind) }, [C("dt", null, x(F(dn)(e.kind)), 1), C("dd", null, [z(x(F($)(e.accounts)), 1), E[12] ||= C("span", null, "个", -1)])]))), 128))])
				]))), 128)), p.value.length ? m("", !0) : (i(), R("p", Pi, x(F(rn)(s.value.with_offer_accounts) === 0 ? "本次尚未查到可用优惠。" : "暂无优惠套餐明细。"), 1))]),
				E[14] ||= C("p", { class: "bulk-report-note" }, "同一账号可符合多个套餐或优惠，分项数量可能重叠。", -1)
			]), C("section", Fi, [
				E[16] ||= C("div", { class: "bulk-report-section-head" }, [C("div", null, [C("h4", null, "当前订阅套餐"), C("p", null, "本次查询确认的套餐状态")])], -1),
				C("dl", Ii, [(i(!0), R(_, null, c(f.value, (e) => (i(), R("div", {
					key: String(e.plan),
					class: O({ "is-unknown": e.plan === "unknown" })
				}, [C("dt", null, x(F(un)(e.plan)), 1), C("dd", null, [C("span", null, [z(x(F($)(e.accounts)), 1), E[15] ||= C("small", null, "个", -1)]), C("span", {
					class: O(["bulk-report-rail", { "is-muted": e.plan === "unknown" }]),
					"aria-hidden": "true"
				}, [C("span", { style: v({ width: F(fn)(e.accounts, h.value) }) }, null, 4)], 2)])], 2))), 128)), f.value.length ? m("", !0) : (i(), R("div", Li, "暂无套餐结果。"))]),
				E[17] ||= C("p", { class: "bulk-report-note" }, "“尚未确认”包含待完成、失败或缺少套餐记录的账号。", -1)
			])])) : m("", !0),
			u.value && y.value.length ? (i(), R("details", Ri, [E[18] ||= C("summary", null, [z("更多查询统计"), C("span", null, "展开查看")], -1), d(ai, { groups: y.value }, null, 8, ["groups"])])) : m("", !0)
		])) : m("", !0);
	}
}), Bi = ["aria-label"], Vi = {
	key: 0,
	role: "status"
}, Hi = {
	key: 2,
	class: "bulk-report-load-error"
}, Ui = {
	class: "bulk-error",
	role: "alert"
}, Wi = ["disabled"], Gi = /* @__PURE__ */ n({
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
		let t = e, n = k(() => Object.hasOwn(en, t.operationKey)), r = k(() => `${en[t.operationKey]}报告`);
		return (t, a) => n.value ? (i(), R(_, { key: 0 }, [e.report && e.report.operation_key === e.operationKey ? (i(), S(zi, {
			key: 0,
			report: e.report,
			"format-date-time": e.formatDateTime
		}, null, 8, ["report", "format-date-time"])) : (i(), R("section", {
			key: 1,
			class: "bulk-plan-report bulk-report-placeholder",
			"aria-label": r.value
		}, [C("h3", null, x(r.value), 1), e.error ? m("", !0) : (i(), R("p", Vi, "正在汇总本次执行结果…"))], 8, Bi)), e.error ? (i(), R("div", Hi, [C("p", Ui, x(e.error), 1), C("button", {
			type: "button",
			class: "jobs-tb-btn",
			"data-bulk-action": "report-refresh",
			disabled: e.loading,
			onClick: a[0] ||= D((t) => e.onRetry(), ["stop"])
		}, " 重新读取报告 ", 8, Wi)])) : m("", !0)], 64)) : m("", !0);
	}
}), Ki = ["aria-busy"], qi = {
	key: 0,
	class: "ui-list-feedback is-error bulk-error",
	role: "alert"
}, Ji = {
	class: "ui-table-scroll bulk-target-scroll",
	role: "region",
	"aria-label": "账号明细内容",
	tabindex: "0"
}, Yi = { class: "ui-table ui-table--sticky-end bulk-table bulk-target-table" }, Xi = { class: "ui-col-check" }, Zi = [
	"disabled",
	"checked",
	"indeterminate"
], Qi = { class: "bulk-target-filter" }, $i = ["checked"], ea = [
	"value",
	"checked",
	"onChange"
], ta = ["data-bulk-row-target"], na = {
	class: "ui-col-check bulk-target-check",
	"data-label": "选择"
}, ra = [
	"data-bulk-target",
	"aria-label",
	"checked",
	"onChange"
], ia = {
	class: "bulk-target-id",
	"data-label": "ID"
}, aa = ["aria-label", "onClick"], oa = {
	class: "bulk-target-account",
	"data-label": "账号"
}, sa = ["title", "onClick"], ca = {
	class: "bulk-target-state",
	"data-label": "结果 / 阶段"
}, la = { class: "bulk-target-status-line" }, ua = ["onClick"], da = {
	class: "bulk-target-summary",
	"data-label": "结果摘要"
}, fa = [
	"title",
	"aria-label",
	"onClick"
], pa = {
	class: "bulk-target-reason",
	"data-label": "错误分类"
}, ma = ["title", "onClick"], ha = {
	class: "bulk-target-actions",
	"data-label": "操作"
}, ga = { class: "bulk-target-action-line" }, _a = ["onClick"], va = { key: 1 }, ya = ["onClick"], ba = {
	key: 0,
	class: "bulk-vue-result-details"
}, xa = /* @__PURE__ */ n({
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
		let r = e, s = n, u = y(null), f = j(r.items), p = k(() => f.value.map(Tn)), h = k(() => p.value.filter((e) => r.selected.has(e.id)).length), g = y(!1), v = k(() => [.../* @__PURE__ */ new Set([...r.resultStates, ...r.resultState ? [r.resultState] : []])]);
		function b(e) {
			g.value = !1, s("filter", e);
		}
		function w() {
			let e = window.getSelection();
			return !!(e?.toString() && e.anchorNode && u.value?.contains(e.anchorNode));
		}
		function E() {
			w() || (f.value = r.items);
		}
		o(() => r.items, (e) => {
			w() && e.length || (f.value = e);
		}), o(() => r.scope, () => {
			f.value = r.items;
		}), l(() => document.addEventListener("selectionchange", E)), T(() => document.removeEventListener("selectionchange", E));
		let D = y(!1), A = j(null), M = null;
		function N(e, t) {
			A.value = { ...e }, M = t.currentTarget, D.value = !0;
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
		function I() {
			D.value = !1, g.value = !1;
		}
		function L(e) {
			return e.target.checked;
		}
		function ee(e, t = null) {
			r.openTask(e, t);
		}
		return t({ close: I }), (t, n) => (i(), R(_, null, [C("div", {
			ref_key: "host",
			ref: u,
			class: "bulk-targets",
			"aria-busy": e.loading
		}, [e.error ? (i(), R("div", qi, [z(x(e.error) + " ", 1), C("button", {
			type: "button",
			class: "ui-link",
			onClick: n[0] ||= (e) => s("retry")
		}, "重试读取明细")])) : m("", !0), C("div", Ji, [C("table", Yi, [C("thead", null, [C("tr", null, [
			C("th", Xi, [C("input", {
				type: "checkbox",
				"data-select-page": "",
				"aria-label": "选择当前页目标",
				disabled: !p.value.length,
				checked: p.value.length > 0 && h.value === p.value.length,
				indeterminate: h.value > 0 && h.value < p.value.length,
				onChange: n[1] ||= (e) => s("selectPage", L(e))
			}, null, 40, Zi)]),
			n[8] ||= C("th", null, "ID", -1),
			n[9] ||= C("th", null, "账号", -1),
			C("th", null, [e.resultStates.length ? (i(), S(V, {
				key: 0,
				label: "结果状态",
				"trigger-label": "结果 / 阶段",
				active: !!e.resultState,
				summary: F(yn)(e.resultState),
				open: g.value,
				"onUpdate:open": n[3] ||= (e) => g.value = e
			}, {
				default: a(() => [C("fieldset", Qi, [
					n[7] ||= C("legend", { class: "ui-sr-only" }, "结果状态", -1),
					C("label", null, [
						C("input", {
							type: "radio",
							name: "bulk-target-state",
							value: "",
							checked: !e.resultState,
							onChange: n[2] ||= (e) => b("")
						}, null, 40, $i),
						n[6] ||= C("span", null, "全部", -1),
						C("strong", null, x(F($)(e.resultTotal)), 1)
					]),
					(i(!0), R(_, null, c(v.value, (t) => (i(), R("label", { key: t }, [
						C("input", {
							type: "radio",
							name: "bulk-target-state",
							value: t,
							checked: e.resultState === t,
							onChange: (e) => b(t)
						}, null, 40, ea),
						C("span", null, x(F(yn)(t)), 1),
						C("strong", null, x(e.resultCounts[t] || 0), 1)
					]))), 128))
				])]),
				_: 1
			}, 8, [
				"active",
				"summary",
				"open"
			])) : (i(), R(_, { key: 1 }, [z("结果 / 阶段")], 64))]),
			n[10] ||= C("th", null, "结果摘要", -1),
			n[11] ||= C("th", null, "错误分类", -1),
			n[12] ||= C("th", null, "操作", -1)
		])]), C("tbody", null, [(i(!0), R(_, null, c(p.value, (t) => (i(), R("tr", {
			key: t.id,
			"data-bulk-row-target": t.id
		}, [
			C("td", na, [C("input", {
				type: "checkbox",
				"data-bulk-target": t.id,
				"aria-label": "选择账号 " + t.account,
				checked: e.selected.has(t.id),
				onChange: (e) => s("toggle", t.id, L(e))
			}, null, 40, ra)]),
			C("td", ia, [C("button", {
				type: "button",
				class: "bulk-cell-detail",
				"aria-label": "查看完整账号 ID：" + t.accountId,
				onClick: (e) => N(t, e)
			}, "#" + x(t.accountId), 9, aa)]),
			C("td", oa, [C("button", {
				type: "button",
				class: "bulk-cell-detail",
				title: t.account,
				onClick: (e) => N(t, e)
			}, x(t.account), 9, sa)]),
			C("td", ca, [C("div", la, [C("span", { class: O(["ui-badge bulk-badge", `ui-badge--${F(vn)(t.stateKey)}`]) }, x(t.state), 3), t.stage && !["—", "-"].includes(t.stage) ? (i(), R("button", {
				key: 0,
				type: "button",
				class: "bulk-cell-detail bulk-target-stage",
				onClick: (e) => N(t, e)
			}, x(t.stage), 9, ua)) : m("", !0)])]),
			C("td", da, [d(B, {
				text: t.summaryShort,
				title: t.summary
			}, {
				default: a(() => [C("button", {
					type: "button",
					class: "bulk-cell-detail",
					"data-result-detail": "",
					title: t.summary,
					"aria-label": "查看完整结果摘要：" + t.summary,
					onClick: (e) => N(t, e)
				}, x(t.summaryShort), 9, fa)]),
				_: 2
			}, 1032, ["text", "title"])]),
			C("td", pa, [t.reason ? (i(), S(B, {
				key: 0,
				text: t.reasonShort,
				title: t.reason
			}, {
				default: a(() => [C("button", {
					type: "button",
					class: "bulk-cell-detail",
					title: t.reason,
					onClick: (e) => N(t, e)
				}, x(t.reasonShort), 9, ma)]),
				_: 2
			}, 1032, ["text", "title"])) : (i(), R(_, { key: 1 }, [z("—")], 64))]),
			C("td", ha, [C("div", ga, [t.taskId ? (i(), R("button", {
				key: 0,
				type: "button",
				class: "ui-link",
				"data-owned-task": "",
				onClick: (e) => ee(t.taskId, t.runId)
			}, "查看执行", 8, _a)) : (i(), R("span", va, "尚未创建执行")), t.blockerTaskId ? (i(), R("button", {
				key: 2,
				type: "button",
				class: "ui-link",
				"data-blocker-task": "",
				title: "查看占用任务（其他执行）",
				onClick: (e) => ee(t.blockerTaskId)
			}, "查看占用", 8, ya)) : m("", !0)])])
		], 8, ta))), 128)), p.value.length ? m("", !0) : (i(), S(H, {
			key: 0,
			colspan: 7,
			loading: e.loading,
			"loading-title": "正在读取账号明细…",
			title: "当前条件下没有目标",
			text: "更改结果筛选不会改变本批固定名单。"
		}, null, 8, ["loading"]))])])])], 8, Ki), d(F(ve), {
			open: D.value,
			"onUpdate:open": n[5] ||= (e) => D.value = e
		}, {
			default: a(() => [d(F(je), null, {
				default: a(() => [d(F(Ae), { class: "bulk-vue-overlay" }), d(F(De), {
					class: "bulk-vue-dialog",
					onEscapeKeyDown: n[4] ||= (e) => {
						e.preventDefault(), I();
					},
					onCloseAutoFocus: P
				}, {
					default: a(() => [
						d(F(Me), null, {
							default: a(() => [...n[13] ||= [z("账号执行详情", -1)]]),
							_: 1
						}),
						d(F(Oe), null, {
							default: a(() => [z(x(A.value?.account) + " · 账号 #" + x(A.value?.accountId), 1)]),
							_: 1
						}),
						A.value ? (i(), R("dl", ba, [
							n[16] ||= C("dt", null, "结果 / 阶段", -1),
							C("dd", null, x(A.value.state) + " · " + x(A.value.stage || "—"), 1),
							n[17] ||= C("dt", null, "结果摘要", -1),
							C("dd", null, x(A.value.summary), 1),
							A.value.capabilities ? (i(), R(_, { key: 0 }, [n[14] ||= C("dt", null, "能力结果", -1), C("dd", null, x(A.value.capabilities), 1)], 64)) : m("", !0),
							n[18] ||= C("dt", null, "错误分类 / 错误码", -1),
							C("dd", null, x(A.value.reasonContent || "—"), 1),
							n[19] ||= C("dt", null, "所属执行", -1),
							C("dd", null, x(A.value.taskId ? "任务 #" + A.value.taskId : "尚未创建执行") + x(A.value.runId ? " · 运行 #" + A.value.runId : ""), 1),
							A.value.blockerTaskId ? (i(), R(_, { key: 1 }, [n[15] ||= C("dt", null, "占用任务（其他执行）", -1), C("dd", null, "#" + x(A.value.blockerTaskId), 1)], 64)) : m("", !0)
						])) : m("", !0),
						d(F(ye), {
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
}), Sa = ["aria-busy"], Ca = {
	key: 0,
	class: "bulk-error",
	role: "alert"
}, wa = {
	key: 1,
	class: "bulk-card bulk-overview"
}, Ta = { class: "bulk-detail-toolbar" }, Ea = { class: "bulk-detail-meta" }, Da = { class: "bulk-settings bulk-detail-settings" }, Oa = {
	key: 0,
	class: "bulk-projection-note"
}, ka = { class: "bulk-actions" }, Aa = { class: "bulk-round-picker" }, ja = ["value"], Ma = ["value"], Na = ["value"], Pa = ["disabled"], Fa = ["disabled"], Ia = { class: "bulk-control-strip" }, La = { class: "bulk-control-copy" }, Ra = { class: "bulk-view-note" }, za = { key: 0 }, Ba = { key: 1 }, Va = { key: 2 }, Ha = { key: 3 }, Ua = {
	key: 0,
	class: "bulk-view-note"
}, Wa = {
	class: "bulk-actions",
	role: "group",
	"aria-label": "运行控制"
}, Ga = [
	"data-bulk-action",
	"disabled",
	"onClick"
], Ka = { class: "bulk-summary-grid" }, qa = { class: "bulk-summary-item" }, Ja = { class: "bulk-summary-item" }, Ya = { class: "bulk-summary-item is-success" }, Xa = { class: "bulk-summary-item is-warning" }, Za = { class: "bulk-card bulk-results-card" }, Qa = { class: "bulk-results-heading" }, $a = ["disabled"], eo = { class: "bulk-retry-toolbar" }, to = ["value"], no = ["disabled"], ro = ["disabled"], io = {
	key: 0,
	class: "bulk-notice",
	role: "status"
}, ao = {
	class: "bulk-target-count-row",
	"data-bulk-target-count-row": ""
}, oo = {
	class: "bulk-target-count",
	role: "status"
}, so = { class: "bulk-report-dialog-heading" }, co = { id: "bulkReportDialogTitle" }, lo = { id: "bulkReportDialogDescription" }, uo = { class: "bulk-actions" }, fo = ["disabled"], po = ["aria-busy"], mo = { class: "bulk-vue-dialog-actions" }, ho = /*#__PURE__*/ I(/* @__PURE__ */ n({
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
		let l = e, u = r, f = ei(() => l.navigation, l.deps, l.visible ?? l.navigation.view === "detail"), { navigation: p, detail: g, targets: v, report: w, reportOpen: T, rounds: E, roundsCursor: A, selected: j, pendingRound: M, loading: N, targetsLoading: P, reportLoading: I, roundsLoading: L, writing: B, error: V, targetError: H, reportError: te, confirmation: U, counts: W, ended: ne, paused: re, hasReport: ie, hasPrevious: G, nextCursor: K } = f, ae = k(() => g.value?.name || g.value?.title || "批次详情"), q = y(null), oe = y(), J = y("failed"), se = y(l.visible ?? l.navigation.view === "detail"), Y = k(() => T.value && se.value && p.value.view === "detail");
		he(oe, () => Y.value, () => se.value && p.value.view === "detail");
		let ce = k(() => [
			"success",
			"partial_success",
			"failed",
			"not_executed",
			"cancelled"
		].reduce((e, t) => e + (W.value[t] || 0), 0)), X = k(() => [
			"pending_submit",
			"waiting_account",
			"queued",
			"running",
			"waiting"
		].reduce((e, t) => e + (W.value[t] || 0), 0)), le = k(() => E.value.find((e) => e.id === p.value.round_id)), ue = k(() => !!(Q(g.value?.selection_summary).query || g.value?.query_spec || Q(g.value?.selection).query_spec)), de = [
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
		], fe = k(() => p.value.result_state ? [{
			key: "result_state",
			label: `结果状态：${yn(p.value.result_state)}`,
			title: `结果状态：${yn(p.value.result_state)}`,
			removeLabel: "清除结果状态筛选"
		}] : []), pe = [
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
		function be(e) {
			e.preventDefault();
			let n = ge;
			ge = null, t(() => {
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
			f.closeReport(), await t(), u("reportClose");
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
		return o(() => l.visible, (e) => {
			e !== void 0 && we(e);
		}, { flush: "sync" }), o(() => [
			p.value.batch_id,
			p.value.round_id,
			p.value.result_state,
			p.value.view
		], () => {
			q.value?.close(), ge = null;
		}), n({
			batchName: ae,
			error: V,
			refresh: f.refresh,
			showReport: xe,
			setVisible: we,
			needsRefresh: f.needsPolling
		}), (t, n) => (i(), R("div", {
			class: "bulk-detail-owner",
			"aria-busy": F(N)
		}, [
			F(V) ? (i(), R("p", Ca, [z(x(F(V)) + " ", 1), C("button", {
				type: "button",
				class: "bulk-link",
				onClick: n[0] ||= (e) => F(f).refresh(!0)
			}, "重试读取批次")])) : m("", !0),
			F(g) ? (i(), R("section", wa, [
				C("div", Ta, [C("div", Ea, [
					C("span", { class: O(["ui-badge bulk-badge", `ui-badge--${F(vn)(F(re) ? "paused" : F(Q)(F(g).control).state || F(g).control_state || F(g).state)}`]) }, x(F(yn)(F(re) ? "paused" : F(Q)(F(g).control).state || F(g).control_state || F(g).state)), 3),
					C("span", null, x(F(nn)(F(bn)(F(g)))), 1),
					C("span", null, "创建于 " + x(e.deps.callbacks.formatDateTime(F(g).created_at)), 1),
					C("details", Da, [n[17] ||= C("summary", null, "范围与设置", -1), C("dl", null, [
						n[14] ||= C("dt", null, "名单生成", -1),
						C("dd", null, x(e.deps.callbacks.formatDateTime(F(Q)(F(g).selection_summary).selection_at || F(g).selection_at)), 1),
						n[15] ||= C("dt", null, "配置版本", -1),
						C("dd", null, x(F(Q)(F(g).effective_settings).config_revision || F(g).config_revision || "—"), 1),
						n[16] ||= C("dt", null, "结果更新", -1),
						C("dd", null, x(e.deps.callbacks.formatDateTime(F(g).projected_at)), 1)
					])]),
					F(Q)(F(g).projection).state && F(Q)(F(g).projection).state !== "current" ? (i(), R("span", Oa, "汇总同步中")) : m("", !0)
				]), C("div", ka, [
					C("label", Aa, [n[19] ||= C("span", { class: "bulk-sr-only" }, "结果视图", -1), C("select", {
						value: F(p).round_id || "current",
						"aria-label": "结果视图",
						onChange: n[1] ||= (e) => F(f).setRound(e.target.value)
					}, [
						n[18] ||= C("option", { value: "current" }, "当前结果", -1),
						(i(!0), R(_, null, c(F(E), (e) => (i(), R("option", {
							key: String(e.id),
							value: String(e.id)
						}, x(Number(e.round_no) === 1 ? "首轮" : "重跑 " + (Number(e.round_no) - 1)) + " · " + x(F(yn)(e.state)) + " · " + x(e.target_count == null ? "准备中" : F($)(e.target_count) + " 个"), 9, Ma))), 128)),
						F(p).round_id && !le.value ? (i(), R("option", {
							key: 0,
							value: F(p).round_id
						}, "所选轮次 #" + x(F(p).round_id), 9, Na)) : m("", !0)
					], 40, ja)]),
					C("button", {
						type: "button",
						class: "jobs-tb-btn",
						"data-bulk-action": "more-rounds",
						disabled: !F(A) || F(L),
						onClick: n[2] ||= (...e) => F(f).moreRounds && F(f).moreRounds(...e)
					}, "更多轮次", 8, Pa),
					F(ie) ? (i(), R("button", {
						key: 0,
						type: "button",
						class: "jobs-tb-btn",
						"data-bulk-action": "view-report",
						onClick: xe
					}, "查看报告")) : m("", !0),
					C("button", {
						type: "button",
						class: "jobs-tb-btn",
						"data-bulk-action": "copy-targets",
						onClick: n[3] ||= (e) => F(f).copyBatch(!0)
					}, "同一名单再次执行"),
					C("button", {
						type: "button",
						class: "jobs-tb-btn",
						"data-bulk-action": "copy-query",
						disabled: !ue.value,
						onClick: n[4] ||= (e) => F(f).copyBatch(!1)
					}, "复制条件新建", 8, Fa)
				])]),
				C("div", Ia, [C("div", La, [C("p", Ra, [
					C("strong", null, "已结束 " + x(F($)(ce.value)) + " / " + x(F($)(F(g).target_count)) + " 个", 1),
					!F(ne) && !F(re) ? (i(), R("span", za, x(F($)(X.value)) + " 个进行中", 1)) : m("", !0),
					le.value?.completion_reason === "cancelled_before_freeze" ? (i(), R("span", Ba, "本轮在名单生成前取消，当前结果未改变。")) : F(p).round_id ? (i(), R("span", Va, "仅展示该轮名单及执行结果。")) : (i(), R("span", Ha, "每个账号保留最近一轮结果"))
				]), F(re) && !F(ne) ? (i(), R("p", Ua, "未开始的账号等待继续，已开始的账号继续收尾。")) : m("", !0)]), C("div", Wa, [(i(), R(_, null, c(me, ([e, t, n]) => C("button", {
					key: e,
					type: "button",
					class: O(["jobs-tb-btn", { "jobs-tb-btn--danger": ["cancel", "stop"].includes(n) }]),
					"data-bulk-action": n,
					disabled: F(f).controlDisabled(e),
					onClick: (t) => ye(e, t)
				}, x(t), 11, Ga)), 64))])]),
				C("div", Ka, [
					C("div", qa, [n[20] ||= C("span", null, "账号总数", -1), C("strong", null, x(F($)(F(g).target_count)), 1)]),
					C("div", Ja, [n[21] ||= C("span", null, "进行中", -1), C("strong", null, x(X.value), 1)]),
					C("div", Ya, [n[22] ||= C("span", null, "成功", -1), C("strong", null, x(F(W).success || 0), 1)]),
					C("div", Xa, [n[23] ||= C("span", null, "未成功", -1), C("strong", null, x(F(f).retryCount("unsuccessful")), 1)])
				]),
				d(ai, { metrics: F(g).business_summary || F(g).metrics }, null, 8, ["metrics"])
			])) : m("", !0),
			C("section", Za, [
				C("div", Qa, [C("h3", null, [
					n[24] ||= z("账号明细 ", -1),
					C("span", null, x(F(j).size ? "已选 " + F(j).size + " 个（可跨页）" : ""), 1),
					C("button", {
						type: "button",
						class: "bulk-link",
						disabled: !F(j).size,
						onClick: n[5] ||= (...e) => F(f).clearSelection && F(f).clearSelection(...e)
					}, "清空选择", 8, $a)
				]), C("div", eo, [
					s(C("select", {
						"onUpdate:modelValue": n[6] ||= (e) => J.value = e,
						"aria-label": "重跑范围"
					}, [(i(), R(_, null, c(pe, ([e, t]) => C("option", {
						key: e,
						value: e
					}, x(t), 9, to)), 64))], 512), [[h, J.value]]),
					C("button", {
						type: "button",
						class: "jobs-tb-btn jobs-tb-btn--primary",
						"data-bulk-action": "retry",
						disabled: F(B) || !!F(U) || !F(f).retryCount(J.value),
						onClick: n[7] ||= (e) => ve(J.value, e)
					}, "重跑" + x(pe.find((e) => e[0] === J.value)?.[1]) + " (" + x(F(f).retryCount(J.value)) + ")", 9, no),
					C("button", {
						type: "button",
						class: "jobs-tb-btn",
						"data-bulk-action": "retry-selected",
						disabled: F(B) || !!F(U) || !F(j).size,
						onClick: n[8] ||= (e) => ve("selected", e)
					}, "重跑勾选" + x(F(j).size ? " (" + F(j).size + ")" : ""), 9, ro)
				])]),
				F(M) ? (i(), R("p", io, "新轮次 #" + x(F(M)) + " 正在准备名单。", 1)) : m("", !0),
				C("div", ao, [C("span", oo, "共 " + x(F($)(F(g)?.target_count)) + " 个账号 · 当前页 " + x(F(v)?.items.length || 0) + " 个", 1), d(ee, {
					items: fe.value,
					onRemove: n[9] ||= (e) => F(f).setFilter("")
				}, null, 8, ["items"])]),
				d(xa, {
					ref_key: "targetTable",
					ref: q,
					scope: [
						F(p).batch_id,
						F(p).round_id,
						F(p).result_state,
						F(p).cursor
					].join(":"),
					items: F(v)?.items || [],
					selected: F(j),
					loading: F(P) || F(N) && !F(g),
					error: F(H),
					"result-state": F(p).result_state || "",
					"result-counts": F(W),
					"result-total": F(g)?.target_count,
					"result-states": de,
					"open-task": e.deps.callbacks.openTask,
					onFilter: F(f).setFilter,
					onToggle: F(f).toggleTarget,
					onSelectPage: F(f).selectPage,
					onRetry: F(f).loadTargets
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
					"has-previous": F(G),
					"next-cursor": F(K),
					"item-count": F(v)?.items.length || 0,
					"has-cursor": !!F(p).cursor,
					busy: F(P),
					label: "账号明细分页",
					onNext: F(f).next,
					onPrevious: F(f).previous,
					onFirst: F(f).first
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
			(i(), S(b, { to: "body" }, [C("dialog", {
				ref_key: "reportDialog",
				ref: oe,
				class: "bulk-page bulk-report-dialog",
				"data-bulk-report-dialog": "",
				"aria-labelledby": "bulkReportDialogTitle",
				"aria-describedby": "bulkReportDialogDescription",
				onCancel: D(Se, ["prevent"]),
				onClick: Ce
			}, [C("header", so, [C("div", null, [C("h2", co, x(F(nn)(F(bn)(F(g)))) + "报告", 1), C("p", lo, x(ae.value) + " · 批次 #" + x(F(p).batch_id) + " · " + x(F(p).round_id ? "所选轮次" : "当前结果"), 1)]), C("div", uo, [C("button", {
				type: "button",
				class: "jobs-tb-btn",
				"data-bulk-report-close": "",
				"aria-label": "关闭批次报告",
				onClick: Se
			}, [...n[25] ||= [z("关闭 ", -1), C("span", { "aria-hidden": "true" }, "×", -1)]]), C("button", {
				type: "button",
				class: "jobs-tb-btn",
				disabled: F(I),
				"data-bulk-action": "report-refresh",
				onClick: n[10] ||= (e) => F(f).refreshReport(!0)
			}, "刷新报告", 8, fo)])]), F(T) ? (i(), R("section", {
				key: 0,
				"data-bulk-plan-report": "",
				class: "bulk-report-dialog-body",
				role: "region",
				"aria-label": "批次报告",
				"aria-busy": F(I)
			}, [d(Gi, {
				"operation-key": F(bn)(F(g)),
				report: F(w),
				error: F(te) ? "读取报告失败：" + F(te) : "",
				"format-date-time": e.deps.callbacks.formatDateTime,
				"on-retry": () => F(f).refreshReport(!0),
				loading: F(I)
			}, null, 8, [
				"operation-key",
				"report",
				"error",
				"format-date-time",
				"on-retry",
				"loading"
			])], 8, po)) : m("", !0)], 544)])),
			d(F(Be), {
				open: !!F(U),
				"onUpdate:open": n[13] ||= (e) => {
					e || F(f).cancelConfirmation();
				}
			}, {
				default: a(() => [d(F(ze), null, {
					default: a(() => [d(F(Re), { class: "bulk-vue-overlay" }), d(F(Fe), {
						class: "bulk-vue-dialog",
						onEscapeKeyDown: n[12] ||= (e) => {
							e.preventDefault(), F(f).cancelConfirmation();
						},
						onCloseAutoFocus: be
					}, {
						default: a(() => [
							d(F(Ve), null, {
								default: a(() => [z(x(F(U)?.title), 1)]),
								_: 1
							}),
							d(F(Le), null, {
								default: a(() => [z(x(F(U)?.description), 1)]),
								_: 1
							}),
							C("p", null, "范围：" + x(F(U)?.scopeLabel) + " · 预计账号：" + x(F(U)?.count) + " 个", 1),
							C("div", mo, [d(F(Ie), {
								class: "jobs-tb-btn",
								"data-confirm-cancel": "",
								onClick: F(f).cancelConfirmation
							}, {
								default: a(() => [...n[26] ||= [z("返回", -1)]]),
								_: 1
							}, 8, ["onClick"]), C("button", {
								type: "button",
								class: "jobs-tb-btn jobs-tb-btn--danger",
								"data-confirm-submit": "",
								onClick: n[11] ||= (...e) => F(f).confirm && F(f).confirm(...e)
							}, x(F(U)?.label), 1)])
						]),
						_: 1
					})]),
					_: 1
				})]),
				_: 1
			}, 8, ["open"])
		], 8, Sa));
	}
}), [["__scopeId", "data-v-a1c823bd"]]), go = [
	"batch_id",
	"round_id",
	"result_state",
	"cursor",
	"q",
	"operation",
	"state",
	"created_from",
	"created_to"
], _o = /* @__PURE__ */ new Set([
	"attention_required",
	"request_unknown",
	"manual_reconcile",
	"unknown",
	"unconfirmed"
]);
function vo(e = {}) {
	let t = [
		"list",
		"create",
		"detail"
	].includes(e.view || "") ? e.view : "list", n = {
		tab: "bulk",
		view: t
	};
	for (let t of go) typeof e[t] == "string" && e[t] && (n[t] = e[t]);
	if (t === "detail") {
		if (!/^[1-9]\d*$/.test(n.batch_id || "")) return {
			tab: "bulk",
			view: "list"
		};
		(n.q || e.reason_code) && (delete n.q, delete n.cursor), n.result_state && _o.has(n.result_state) && (n.result_state = "failed");
	}
	return n;
}
// src/features/bulk/BulkPageShell.vue?vue&type=script&setup=true&lang.ts
var yo = ["data-bulk-view"], bo = { class: "bulk-page-heading" }, xo = { "data-bulk-title": "" }, So = {
	key: 0,
	class: "bulk-heading-id"
}, Co = { class: "bulk-actions" }, wo = ["aria-current"], To = { "data-bulk-content": "" }, Eo = /*#__PURE__*/ I(/* @__PURE__ */ n({
	__name: "BulkPageShell",
	props: {
		deps: {},
		initialNavigation: {}
	},
	setup(e, { expose: n }) {
		let r = e, a = j(vo(r.initialNavigation)), c = j(null), u = k(() => c.value ?? a.value), f = j(a.value.view === "list" ? { ...a.value } : {
			tab: "bulk",
			view: "list"
		}), p = y(!1), h = y(!1), g = y(!1), _ = y(0), v = j(null), b = y(null), w = y(null), E = y(null), D = !1, A = 0, M = 0, N = !1, F, I = null, L = "", B = k(() => p.value && h.value), V = {
			...r.deps.callbacks,
			navigate: (e, t, n) => {
				Y(e, t, n);
			},
			updateNavigation: (e) => {
				le(e);
			},
			notify: (e) => {
				_.value++, r.deps.callbacks.notify(e);
			},
			copyBatch: (e, t, n) => {
				ue(e, t, n);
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
		}, te = {
			...r.deps,
			intents: ee,
			callbacks: V
		}, U = {
			api: r.deps.api,
			intents: ee,
			callbacks: V,
			now: r.deps.now
		}, W = k(() => {
			_.value;
			try {
				return r.deps.intents.pending();
			} catch {
				return [];
			}
		}), ne = k(() => B.value ? c.value && E.value?.needsRefresh ? 2e3 : a.value.view === "list" ? 7e3 : a.value.view === "create" ? w.value?.needsRefresh ? 2e3 : 0 : E.value?.needsRefresh ? 2e3 : 0 : 0), re = k(() => a.value.view === "detail" ? E.value?.batchName || "批次详情" : a.value.view === "create" ? "新建批次" : "批量任务");
		function ie() {
			h.value = !document.hidden && (r.deps.isVisible?.() ?? !0), B.value || (c.value = null), N !== B.value && (M++, N = B.value), b.value?.setVisible(B.value && a.value.view === "list"), w.value?.setVisible(B.value && a.value.view === "create"), E.value?.setVisible(B.value && (a.value.view === "detail" || !!c.value));
		}
		function G() {
			clearTimeout(F), F = void 0, !D && ne.value && (F = setTimeout(() => {
				F = void 0, ie(), B.value && K(!1);
			}, ne.value));
		}
		async function K(e = !0) {
			if (await t(), D || (ie(), !B.value)) return;
			let n = JSON.stringify([
				a.value,
				c.value,
				M
			]);
			if (I && L === n) return I;
			let r = (async () => {
				try {
					a.value.view === "list" ? await b.value?.refresh(!e) : a.value.view === "create" ? await w.value?.refresh(e) : await E.value?.refresh(e), c.value && await E.value?.refresh(e);
				} finally {
					_.value++;
				}
			})();
			I = r, L = n;
			try {
				await r;
			} finally {
				I === r && (I = null, L = ""), G();
			}
		}
		async function ae() {
			p.value = !0, await K(!1);
		}
		async function q() {
			await t(), B.value && a.value.view === "detail" && await E.value?.showReport();
		}
		function oe(e) {
			p.value = e, ie(), G();
		}
		function J() {
			return { ...a.value };
		}
		function se(e) {
			a.value.view === "list" && (f.value = { ...a.value }), A++, a.value = vo(e), a.value.view === "list" && (f.value = { ...a.value }), c.value = null;
		}
		async function Y(e, n = {}, i = !1) {
			if (i && e === "detail") {
				let i = ++A;
				if (c.value = vo({
					tab: "bulk",
					view: e,
					...n
				}), p.value = !0, await t(), ie(), await E.value?.refresh(!1), D || i !== A || !B.value || !c.value) return;
				if (E.value?.error) {
					let e = E.value.error;
					r.deps.callbacks.notify(/失败|错误/.test(e) ? e : `打开报告失败：${e}`), ce();
					return;
				}
				await E.value?.showReport(), G();
			} else se({
				tab: "bulk",
				view: e,
				...n
			}), p.value = !0, r.deps.onNavigation(J(), "push"), await K(!1);
		}
		function ce() {
			c.value && (A++, c.value = null, ie(), G());
		}
		async function X() {
			await Y("list", f.value);
		}
		async function le(e) {
			ce(), A++, a.value = vo({
				...a.value,
				...e
			}), r.deps.onNavigation(J(), Object.keys(e).every((e) => e === "cursor") ? "replace" : "push"), await t(), G();
		}
		async function ue(e, t, n = "plan_check", i = "") {
			let a = JSON.parse(JSON.stringify({
				query: e,
				source: t
			}));
			v.value = {
				name: String(i || ""),
				operation_key: n,
				query: r.deps.adapter.normalize({
					...a.query,
					limit: null
				}),
				source: a.source,
				parameters: {},
				max_concurrency: 10
			}, await Y("create");
		}
		async function de(e = !1, t = "plan_check", n) {
			if (!n) {
				V.notify("账号范围未就绪，请返回账号页重试");
				return;
			}
			let r = e ? n.ids.map((e) => Z(typeof e == "number" && Number.isSafeInteger(e) ? String(e) : e)) : [];
			e && !r.length ? V.notify("请先选择账号") : await ue(n.query, e ? {
				kind: "ids",
				entity: "account",
				ids: r
			} : null, t, n.name);
		}
		async function fe() {
			await ue(r.deps.adapter.normalize(), null);
		}
		async function pe(e, n) {
			await t(), w.value?.restoreSelectionRequest(e, n);
		}
		async function me(e) {
			if (g.value) return;
			g.value = !0;
			let t = A;
			try {
				let n = Xe(r.deps.intents, e);
				if (!n) return;
				let i = await r.deps.intents.recover(n);
				if (D || t !== A || !B.value) {
					let e = i.id || i.batch_id || i.round_id;
					V.notify(n.path === "/batches" ? `原批次 #${Z(e)} 已创建` : `原请求回执已找回${e ? "，编号 #" + String(e) : ""}。`);
					return;
				}
				if (n.path === "/selections") v.value = null, await pe(n.body, i), await Y("create"), V.notify("已找回原账号范围，新批次使用配置页已保存的设置。");
				else if (n.path === "/batches") {
					try {
						r.deps.storage.removeItem("turb_bulk_selection_v1");
					} catch {}
					await Y("detail", { batch_id: Z(i.id || i.batch_id) });
				} else {
					let e = n.path.match(/^\/batches\/([1-9]\d*)\//);
					e && await Y("detail", { batch_id: e[1] }), V.notify("原请求回执已找回。");
				}
			} catch (e) {
				let t = e instanceof Error ? e.message : String(e);
				r.deps.callbacks.notify(/失败|错误/.test(t) ? t : `找回请求失败：${t}`);
			} finally {
				g.value = !1, _.value++;
			}
		}
		function he() {
			let e = B.value;
			ie(), !e && B.value ? K(!1) : G();
		}
		return o(ne, G, { flush: "post" }), l(() => {
			ie(), document.addEventListener("visibilitychange", he);
		}), T(() => {
			D = !0, clearTimeout(F), document.removeEventListener("visibilitychange", he);
		}), n({
			activate: ae,
			setVisible: oe,
			refresh: K,
			showReport: q,
			navigationState: J,
			restoreNavigation: se,
			navigate: Y,
			fromAccounts: de,
			recover: me,
			restoreSelectionRequest: pe
		}), (e, t) => (i(), R("div", {
			class: "bulk-page bulk-page-shell",
			"data-bulk-vue": "",
			"data-bulk-view": a.value.view
		}, [
			C("header", bo, [C("h2", xo, [z(x(re.value) + " ", 1), a.value.view === "detail" ? (i(), R("span", So, "#" + x(a.value.batch_id), 1)) : m("", !0)]), C("div", Co, [
				a.value.view === "list" ? m("", !0) : (i(), R("button", {
					key: 0,
					type: "button",
					class: "jobs-tb-btn",
					"data-bulk-action": "back-list",
					onClick: t[0] ||= (e) => a.value.view === "detail" ? X() : Y("list")
				}, "批次列表")),
				C("button", {
					type: "button",
					class: "jobs-tb-btn",
					"data-bulk-action": "refresh",
					onClick: t[1] ||= (e) => K(!0)
				}, "刷新"),
				C("button", {
					type: "button",
					class: O(["jobs-tb-btn", a.value.view === "create" ? "is-current" : "jobs-tb-btn--primary"]),
					"aria-current": a.value.view === "create" ? "page" : void 0,
					"data-bulk-action": "new",
					onClick: fe
				}, "新建批次", 10, wo)
			])]),
			a.value.view === "create" ? m("", !0) : (i(), S(Nn, {
				key: 0,
				pending: W.value,
				disabled: g.value,
				recovering: g.value,
				onRecover: me
			}, null, 8, [
				"pending",
				"disabled",
				"recovering"
			])),
			C("div", To, [
				s(d(Kt, {
					ref_key: "list",
					ref: b,
					navigation: a.value,
					deps: H
				}, null, 8, ["navigation"]), [[P, a.value.view === "list"]]),
				s(d(Qr, {
					ref_key: "create",
					ref: w,
					navigation: a.value,
					deps: te,
					seed: v.value,
					visible: B.value && a.value.view === "create"
				}, null, 8, [
					"navigation",
					"seed",
					"visible"
				]), [[P, a.value.view === "create"]]),
				s(d(ho, {
					ref_key: "detail",
					ref: E,
					navigation: u.value,
					deps: U,
					visible: B.value && (a.value.view === "detail" || !!c.value),
					onReportClose: ce
				}, null, 8, ["navigation", "visible"]), [[P, a.value.view === "detail"]])
			])
		], 8, yo));
	}
}), [["__scopeId", "data-v-c4ed22c2"]]), Do = "turb_bulk_intent:", Oo = /* @__PURE__ */ new Set([
	400,
	403,
	404,
	409,
	410,
	422,
	429
]);
function ko(e) {
	return typeof e == "object" && !!e && !Array.isArray(e);
}
function Ao(e) {
	let t = { ...e };
	if (ko(e.source)) {
		let { observed_summary_revision: n, observed_target_count: r, ...i } = e.source;
		t.source = i;
	}
	if (ko(e.selection)) {
		let n = { ...e.selection }, r = n.kind === "targets" ? ["target_ids"] : ["states", "reason_codes"];
		for (let e of r) {
			let t = n[e];
			Array.isArray(t) && (n[e] = [...new Set(t)].sort());
		}
		t.selection = n;
	}
	return JSON.stringify(t, (e, t) => ko(t) ? Object.fromEntries(Object.keys(t).sort().map((e) => [e, t[e]])) : t);
}
function jo(e, t, n) {
	let r = /* @__PURE__ */ new Map();
	function i(e, t) {
		if (!t) return null;
		let n = JSON.parse(t);
		if (typeof n.key != "string" || typeof n.signature != "string") throw Error("未决请求记录无效，请先检查原回执");
		let r = JSON.parse(n.signature);
		if (typeof r.path != "string" || !ko(r.body)) throw Error("未决请求内容无效，请先检查原回执");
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
			if (!r?.startsWith(Do) || e && r !== e && !r.startsWith(e + ":")) continue;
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
			if (u.signature !== l) throw new qt("上一请求未收到回执，请先找回原请求，再提交新内容。", 0, "request_receipt_pending");
			return u.promise;
		}
		let d = i(a, t.getItem(a));
		if (d && d.signature !== l) throw new qt("上一请求未收到回执，请先找回原请求，再提交新内容。", 0, "request_receipt_pending");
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
			if (Oo.has(Number(e?.status))) try {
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
		let i = Do + e;
		if (!/^retry:\d+$/.test(e)) return o(i, t, r);
		let c = Ao(r);
		for (let e of a(i)) if (e.path === t && Ao(e.body) === c) return s(e);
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
function Mo(e, t) {
	e.replaceChildren();
	function n(t) {
		N(r(Gi, { ...t }), e);
	}
	return n(t), {
		setView: n,
		destroy() {
			N(null, e);
		}
	};
}
// src/bulk.ts
var No = /* @__PURE__ */ new WeakMap();
function Po(e, t) {
	let n = No.get(e);
	if (n) return n;
	let r = Fo(e, t);
	return No.set(e, r), r;
}
function Fo(e, t) {
	let n = Jt(), r = {
		get length() {
			return window.sessionStorage.length;
		},
		key: (e) => window.sessionStorage.key(e),
		getItem: (e) => window.sessionStorage.getItem(e),
		setItem: (e, t) => window.sessionStorage.setItem(e, t),
		removeItem: (e) => window.sessionStorage.removeItem(e)
	}, i = jo(n, r, () => globalThis.crypto?.randomUUID?.() || `bulk-${Date.now()}-${Math.random().toString(36).slice(2)}`), a = A(Eo, {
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
			a.unmount(), No.delete(e);
		}
	});
}
function Io(e, i) {
	let a = j(i.view), o = j(), s = A(n({ setup: () => () => r(Kt, {
		ref: o,
		navigation: a.value,
		deps: {
			api: Jt(),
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
export { Po as mountBulk, Io as mountBulkList, Mo as mountBulkReport };
