import { $ as e, A as t, C as n, E as r, F as i, G as a, H as o, K as s, L as c, M as l, R as u, S as d, T as f, Z as p, _ as m, a as h, c as g, d as _, dt as v, et as y, f as b, ft as x, g as S, h as C, it as w, j as T, k as E, l as D, lt as O, m as k, n as A, nt as j, o as M, r as N, s as ee, st as P, t as F, ut as I, v as L, x as R } from "./_plugin-vue_export-helper-CBsH_ZoE.js";
import { _ as z, b as te, c as B, d as V, f as H, g as U, h as ne, l as W, m as G, n as K, p as re, r as q, t as J, u as Y, v as ie, x as ae, y as oe } from "./ListFilterSummary-DwGug9cc.js";
import { t as se } from "./TableState-CxHYH8ID.js";
import { a as ce, i as le, n as ue, o as de, s as fe, t as pe } from "./queryAdapter-DOc4xJ_Q.js";
import { t as me } from "./errorLabels-DD_9Zgl1.js";
import { t as he } from "./useNativeDialog-BgHdu813.js";
// ../../../../../code/personal/gpt/turb-gpt-free-register/frontend/node_modules/reka-ui/dist/Dialog/DialogRoot.js
var [ge, _e] = /*#__PURE__*/ ae("DialogRoot"), ve = /* @__PURE__ */ n({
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
			open: P(r),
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
		U();
		let n = ge();
		return (r, o) => (i(), S(P(V), E(t, {
			type: e.as === "button" ? "button" : void 0,
			onClick: o[0] ||= (e) => P(n).onOpenChange(!1)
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
		let n = e, r = t, o = ge(), { forwardRef: s, currentElement: c } = U();
		return o.titleId ||= re(void 0, "reka-dialog-title"), o.descriptionId ||= re(void 0, "reka-dialog-description"), l(() => {
			o.contentElement = c, te() !== document.body && (o.triggerElement.value = te());
		}), (t, c) => (i(), S(P(W), {
			"as-child": "",
			loop: "",
			trapped: n.trapFocus,
			present: n.present,
			onMountAutoFocus: c[5] ||= (e) => r("openAutoFocus", e),
			onUnmountAutoFocus: c[6] ||= (e) => r("closeAutoFocus", e)
		}, {
			default: a(() => [d(P(Y), E({
				id: P(o).contentId,
				ref: P(s),
				as: e.as,
				"as-child": e.asChild,
				present: n.present,
				"disable-outside-pointer-events": e.disableOutsidePointerEvents,
				role: "dialog",
				"aria-describedby": P(o).descriptionId,
				"aria-labelledby": P(o).titleId,
				"data-state": P(Ce)(P(o).open.value)
			}, t.$attrs, {
				onDismiss: c[0] ||= (e) => P(o).onOpenChange(!1),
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
		let n = e, r = t, s = ge(), c = z(r), { forwardRef: l, currentElement: d } = U(), f = k(() => n.present ? d.value : void 0);
		G(f);
		let p = k(() => {
			let { present: e, ...t } = n;
			return t;
		});
		return o(() => n.present, (e, t) => {
			!e && t && s.triggerElement.value?.focus();
		}), (t, r) => (i(), S(we, E({
			...p.value,
			...P(c)
		}, {
			ref: P(l),
			present: e.present,
			"trap-focus": P(s).open.value,
			"disable-outside-pointer-events": n.disableOutsidePointerEvents,
			onCloseAutoFocus: r[0] ||= (e) => {
				e.defaultPrevented || (e.preventDefault(), P(s).triggerElement.value?.focus());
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
		let n = e, r = z(t);
		U();
		let s = ge(), c = y(!1), l = y(!1), d = k(() => {
			let { present: e, ...t } = n;
			return t;
		});
		return o(() => n.present, (e, t) => {
			!e && t && (c.value || s.triggerElement.value?.focus(), c.value = !1, l.value = !1);
		}), (t, n) => (i(), S(we, E({
			...d.value,
			...P(r)
		}, {
			present: e.present,
			"trap-focus": !1,
			"disable-outside-pointer-events": !1,
			onCloseAutoFocus: n[0] ||= (e) => {
				e.defaultPrevented || (c.value || P(s).triggerElement.value?.focus(), e.preventDefault()), c.value = !1, l.value = !1;
			},
			onInteractOutside: n[1] ||= (e) => {
				e.defaultPrevented || (c.value = !0, e.detail.originalEvent.type === "pointerdown" && (l.value = !0));
				let t = e.target;
				P(s).triggerElement.value?.contains(t) && e.preventDefault(), e.detail.originalEvent.type === "focusin" && l.value && e.preventDefault();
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
		let n = e, r = t, o = ge(), c = z(r), { forwardRef: l } = U(), d = k(() => n.forceMount || !o.unmountOnHide.value);
		return (t, r) => (i(), S(P(H), {
			present: P(o).open.value,
			"force-mount": d.value
		}, {
			default: a(({ present: r }) => [P(o).modal.value ? s((i(), S(Te, E({
				key: 0,
				ref: P(l),
				present: !d.value || r
			}, {
				...n,
				...P(c),
				...t.$attrs
			}), {
				default: a(() => [u(t.$slots, "default")]),
				_: 3
			}, 16, ["present"])), [[ee, e.forceMount || P(o).unmountOnHide.value || r]]) : s((i(), S(Ee, E({
				key: 1,
				ref: P(l),
				present: !d.value || r
			}, {
				...n,
				...P(c),
				...t.$attrs
			}), {
				default: a(() => [u(t.$slots, "default")]),
				_: 3
			}, 16, ["present"])), [[ee, e.forceMount || P(o).unmountOnHide.value || r]])]),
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
		U();
		let n = ge();
		return (e, r) => (i(), S(P(V), E(t, { id: P(n).descriptionId }), {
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
		let t = e, n = ge(), r = ie(t.present);
		return o(() => t.present, (e) => r.value = e), U(), (t, r) => (i(), S(P(V), {
			as: e.as,
			"as-child": e.asChild,
			"data-state": P(n).open.value ? "open" : "closed",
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
		let t = e, n = ge(), { forwardRef: r } = U(), o = k(() => t.forceMount || !n.unmountOnHide.value);
		return (t, c) => P(n)?.modal.value ? (i(), S(P(H), {
			key: 0,
			present: P(n).open.value,
			"force-mount": o.value
		}, {
			default: a(({ present: i }) => [s(d(ke, E(t.$attrs, {
				ref: P(r),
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
			]), [[ee, e.forceMount || P(n).unmountOnHide.value || i]])]),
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
		return (e, n) => (i(), S(P(B), I(f(t)), {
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
		return U(), (e, r) => (i(), S(P(V), E(t, { id: P(n).titleId }), {
			default: a(() => [u(e.$slots, "default")]),
			_: 3
		}, 16, ["id"]));
	}
}), [Ne, Pe] = /*#__PURE__*/ ae("AlertDialogContent"), Fe = /* @__PURE__ */ n({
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
		let r = e, o = z(n);
		U();
		let s = y();
		return Pe({ onCancelElementChange: (e) => {
			s.value = e;
		} }), (e, n) => (i(), S(P(De), E({
			...r,
			...P(o)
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
		let t = e, n = Ne(), { forwardRef: r, currentElement: o } = U();
		return l(() => {
			n.onCancelElementChange(o.value);
		}), (e, n) => (i(), S(P(ye), E(t, { ref: P(r) }), {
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
		return U(), (e, n) => (i(), S(P(Oe), I(f(t)), {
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
		return U(), (e, n) => (i(), S(P(Ae), I(f(t)), {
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
		return (e, n) => (i(), S(P(B), I(f(t)), {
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
		let n = ne(e, t);
		return U(), (e, t) => (i(), S(P(ve), E(P(n), { modal: !0 }), {
			default: a((t) => [u(e.$slots, "default", I(f(t)))]),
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
		return U(), (e, n) => (i(), S(P(Me), I(f(t)), {
			default: a(() => [u(e.$slots, "default")]),
			_: 3
		}, 16));
	}
}), He = ["aria-label", "aria-busy"], Ue = { class: "cursor-pagination__layout" }, We = {
	class: "cursor-pagination__count",
	"aria-live": "polite"
}, Ge = { class: "cursor-pagination__actions" }, Ke = ["disabled"], qe = ["disabled"], Je = ["disabled"], Ye = /*#__PURE__*/ F(/* @__PURE__ */ n({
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
		return (t, n) => (i(), L("nav", {
			class: "cursor-pagination",
			"aria-label": e.label,
			"aria-busy": e.busy
		}, [C("div", Ue, [C("span", We, "本页 " + x(e.itemCount) + " 个", 1), C("div", Ge, [
			e.hasCursor ? (i(), L("button", {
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
function X(e) {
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
}, Vt = { class: "bl-results" }, Ht = ["disabled", "onClick"], Ut = ["disabled", "onClick"], Wt = { class: "bl-date" }, Gt = ["disabled", "onClick"], Kt = /*#__PURE__*/ F(/* @__PURE__ */ n({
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
		}, ee = (e) => e === "active" || e === "settling" ? "active" : [
			"paused",
			"cancel_requested",
			"stop_requested"
		].includes(e) ? "warning" : "neutral", F = {
			active: "执行中",
			paused: "已暂停",
			cancel_requested: "取消中",
			stop_requested: "停止中",
			ended: "已结束"
		}, I = {
			...F,
			settling: "汇总中",
			completed: "已完成",
			preparing: "准备中"
		}, z = [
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
		function B(e) {
			return e && typeof e == "object" && !Array.isArray(e) ? e : {};
		}
		function V(e) {
			return typeof e == "number" && Number.isFinite(e) && e >= 0 ? e : null;
		}
		function H(e, t = "—") {
			return e == null || e === "" ? t : String(e);
		}
		let U = k(() => u.value.map((e) => {
			let t = B(e.summary ?? e.counts), r = {};
			for (let [e, n] of Object.entries(t)) V(n) !== null && (r[e] = n);
			let i = V(e.target_count), a = i === 0 || Object.keys(r).length > 0;
			for (let e of te) e in r && (r.failed = (r.failed || 0) + r[e], delete r[e]);
			let o = B(e.control), s = B(e.operation), c = o.paused ?? e.is_paused ? "paused" : H(o.state ?? e.control_state ?? e.state, "preparing"), l = H(s.key ?? e.operation_key ?? e.action_key), u = e.id, d = a ? z.reduce((e, t) => e + (r[t] || 0), 0) : null, f = i === null || d === null ? null : i === 0 ? 0 : Math.min(100, Math.round(100 * d / i));
			return {
				id: u,
				name: H(e.name ?? e.title, `批次 #${u}`),
				operation: N[l] || l,
				state: c,
				status: I[c] || c,
				counts: r,
				known: a,
				done: d,
				total: i,
				percent: f,
				createdAt: n.deps.callbacks.formatDateTime(e.created_at)
			};
		})), ne = k(() => {
			let e = V(f.value.success_targets), t = V(f.value.partial_success_targets), n = V(f.value.failed_targets), r = V(f.value.attention_targets);
			r !== null && n !== null && (n += r);
			let i = e !== null && t !== null && n !== null ? e + t + n : null;
			return {
				success: e,
				partial: t,
				failed: n,
				total: i
			};
		});
		function W(e, t) {
			return (100 * e / t).toFixed(1);
		}
		let G = k(() => {
			let e = V(f.value.total_batches), t = V(f.value.paused_batches), n = V(f.value.ended_batches), r = ne.value;
			return [
				{
					key: "total_batches",
					label: "批次总数",
					value: e,
					unit: "批",
					tone: "neutral",
					detail: re.value.length ? "当前筛选" : "全部批次"
				},
				{
					key: "active_batches",
					label: "执行中",
					value: V(f.value.active_batches),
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
					detail: n !== null && e ? `占 ${W(n, e)}%` : ""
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
					detail: r.failed !== null && r.total ? `占 ${W(r.failed, r.total)}%` : ""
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
		}), K = k(() => {
			let { success: e, partial: t, failed: n, total: r } = ne.value;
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
		}), re = k(() => {
			let e = l.value;
			return [
				["q", e.q ? `批次：${e.q}` : ""],
				["operation", e.operation ? `操作：${N[e.operation] || e.operation}` : ""],
				["state", e.state ? `状态：${F[e.state] || e.state}` : ""],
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
		function Y(e) {
			e === "date" ? r.applyFilters({
				created_from: "",
				created_to: ""
			}) : r.applyFilters({ [e]: "" });
		}
		function ie(e, t) {
			r.applyFilters({ [e]: t });
		}
		function ae() {
			r.applyFilters({ q: A.value.trim() }), E.value = null;
		}
		function oe(e, t) {
			g.value && !T.value && n.deps.callbacks.navigate("detail", {
				batch_id: e,
				...t ? { result_state: t } : {}
			});
		}
		function ce(e) {
			g.value && !T.value && n.deps.callbacks.navigate("detail", { batch_id: e }, !0);
		}
		function le() {
			let e = window.getSelection();
			return T.value || !(e?.toString() && j.value?.contains(e.anchorNode));
		}
		async function ue(e = !1) {
			le() && await r.refresh(e, le);
		}
		function de(e) {
			e || (E.value = null), r.setVisible(e);
		}
		return t({
			refresh: ue,
			setVisible: de
		}), (t, n) => (i(), L("section", {
			class: "ui-list bl-root",
			"aria-label": "批次列表",
			"aria-busy": P(h)
		}, [
			G.value.length ? (i(), L("div", {
				key: 0,
				class: "bl-kpis",
				style: v({ "--bl-kpi-count": G.value.length }),
				"aria-label": "当前筛选范围的全部批次统计",
				title: "统计覆盖当前筛选范围的全部批次；同一账号在不同批次分别计数，批次内取账号当前结果。"
			}, [(i(!0), L(_, null, c(G.value, (e) => (i(), L("div", {
				key: e.key,
				class: O(["bl-kpi", `is-${e.tone}`]),
				"data-bulk-stat": e.key,
				title: e.key === "success_rate" ? "成功率 = 成功 ÷（成功 + 部分成功 + 失败），不含待执行、取消和未执行。" : void 0
			}, [
				C("span", null, x(e.label), 1),
				C("div", ot, [C("strong", { title: e.display }, [R(x(e.display), 1), e.value === null ? m("", !0) : (i(), L("small", ct, x(e.unit), 1))], 8, st), e.detail ? (i(), L("span", {
					key: 0,
					class: "bl-kpi-detail",
					title: e.detail
				}, x(e.detail), 9, lt)) : m("", !0)]),
				e.key === "success_rate" && K.value.length ? (i(), L("span", {
					key: 0,
					class: "bl-kpi-rail",
					role: "img",
					"aria-label": K.value.map((e) => `${e.label} ${e.value}`).join("，")
				}, [(i(!0), L(_, null, c(K.value, (e) => (i(), L("i", {
					key: e.key,
					class: O(`is-${e.key}`),
					style: v({ width: e.width }),
					"aria-hidden": "true"
				}, null, 6))), 128))], 8, ut)) : m("", !0)
			], 10, at))), 128))], 4)) : m("", !0),
			re.value.length ? (i(), L("div", dt, [C("div", ft, [d(J, {
				items: re.value,
				onRemove: Y
			}, null, 8, ["items"])]), C("div", pt, [C("button", {
				type: "button",
				class: "ui-link",
				onClick: n[0] ||= (...e) => P(r).resetFilters && P(r).resetFilters(...e)
			}, "清除筛选")])])) : m("", !0),
			P(b) ? (i(), L("div", mt, [
				C("span", null, x(P(b)), 1),
				C("button", {
					type: "button",
					class: "ui-link",
					disabled: P(h),
					onClick: n[1] ||= (e) => P(r).refresh()
				}, "重试", 8, ht),
				P(T) && P(l).cursor ? (i(), L("button", {
					key: 0,
					class: "ui-link",
					type: "button",
					disabled: P(h),
					onClick: n[2] ||= (...e) => P(r).first && P(r).first(...e)
				}, " 返回首页", 8, gt)) : m("", !0),
				P(T) && P(w) ? (i(), L("button", {
					key: 1,
					class: "ui-link",
					type: "button",
					disabled: P(h),
					onClick: n[3] ||= (...e) => P(r).previous && P(r).previous(...e)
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
				C("th", yt, [d(q, {
					label: "批次名称或编号",
					"trigger-label": "批次",
					active: !!P(l).q,
					summary: P(l).q,
					open: E.value === "q",
					"onUpdate:open": n[6] ||= (e) => E.value = e ? "q" : null
				}, {
					default: a(() => [C("form", {
						class: "bl-filter-fields",
						onSubmit: D(ae, ["prevent"])
					}, [C("label", null, [n[16] ||= R("名称或批次号", -1), s(C("input", {
						"onUpdate:modelValue": n[4] ||= (e) => A.value = e,
						type: "search",
						placeholder: "搜索批次名称或编号",
						autocomplete: "off"
					}, null, 512), [[M, A.value]])]), C("div", bt, [C("button", {
						type: "button",
						onClick: n[5] ||= (e) => Y("q")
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
				C("th", null, [d(q, {
					label: "操作类型",
					active: !!P(l).operation,
					summary: N[P(l).operation || ""] || P(l).operation,
					open: E.value === "operation",
					"onUpdate:open": n[8] ||= (e) => E.value = e ? "operation" : null
				}, {
					default: a(() => [C("fieldset", xt, [
						n[19] ||= C("legend", { class: "ui-sr-only" }, "操作类型", -1),
						C("label", St, [C("input", {
							type: "radio",
							name: "bulk-list-operation",
							value: "",
							checked: !P(l).operation,
							onChange: n[7] ||= (e) => ie("operation", "")
						}, null, 40, Ct), n[18] ||= R("全部操作", -1)]),
						(i(), L(_, null, c(N, (e, t) => C("label", {
							class: "list-filter-option",
							key: t
						}, [C("input", {
							type: "radio",
							name: "bulk-list-operation",
							value: t,
							checked: P(l).operation === t,
							onChange: (e) => ie("operation", t)
						}, null, 40, wt), R(x(e), 1)])), 64))
					])]),
					_: 1
				}, 8, [
					"active",
					"summary",
					"open"
				])]),
				C("th", null, [d(q, {
					label: "状态",
					active: !!P(l).state,
					summary: F[P(l).state || ""] || P(l).state,
					open: E.value === "state",
					"onUpdate:open": n[10] ||= (e) => E.value = e ? "state" : null
				}, {
					default: a(() => [C("fieldset", Tt, [
						n[21] ||= C("legend", { class: "ui-sr-only" }, "运行状态", -1),
						C("label", Et, [C("input", {
							type: "radio",
							name: "bulk-list-state",
							value: "",
							checked: !P(l).state,
							onChange: n[9] ||= (e) => ie("state", "")
						}, null, 40, Dt), n[20] ||= R("全部状态", -1)]),
						(i(), L(_, null, c(F, (e, t) => C("label", {
							class: "list-filter-option",
							key: t
						}, [C("input", {
							type: "radio",
							name: "bulk-list-state",
							value: t,
							checked: P(l).state === t,
							onChange: (e) => ie("state", t)
						}, null, 40, Ot), R(x(e), 1)])), 64))
					])]),
					_: 1
				}, 8, [
					"active",
					"summary",
					"open"
				])]),
				n[24] ||= C("th", null, "完成进度", -1),
				n[25] ||= C("th", null, "当前结果", -1),
				C("th", null, [d(q, {
					label: "创建时间",
					active: !!(P(l).created_from || P(l).created_to),
					summary: `${P(l).created_from || "不限"} 至 ${P(l).created_to || "不限"}`,
					open: E.value === "date",
					"onUpdate:open": n[14] ||= (e) => E.value = e ? "date" : null
				}, {
					default: a(() => [C("div", kt, [
						C("label", null, [n[22] ||= R("开始日期", -1), C("input", {
							type: "date",
							value: P(l).created_from,
							onChange: n[11] ||= (e) => ie("created_from", e.target.value)
						}, null, 40, At)]),
						C("label", null, [n[23] ||= R("截止日期", -1), C("input", {
							type: "date",
							value: P(l).created_to,
							onChange: n[12] ||= (e) => ie("created_to", e.target.value)
						}, null, 40, jt)]),
						C("div", Mt, [C("button", {
							type: "button",
							onClick: n[13] ||= (e) => Y("date")
						}, "清除此列")])
					])]),
					_: 1
				}, 8, [
					"active",
					"summary",
					"open"
				])]),
				n[26] ||= C("th", null, "操作", -1)
			])]), C("tbody", null, [(i(!0), L(_, null, c(U.value, (e) => (i(), L("tr", {
				key: e.id,
				"data-bulk-row": e.id
			}, [
				C("td", Pt, [C("button", {
					type: "button",
					class: "ui-link bl-name",
					"data-bulk-open": "",
					disabled: P(T),
					title: e.name,
					onClick: (t) => oe(e.id)
				}, x(e.name), 9, Ft), C("span", {
					class: "bl-secondary",
					title: `批次 #${e.id}`
				}, "#" + x(e.id), 9, It)]),
				C("td", null, x(e.operation), 1),
				C("td", null, [C("span", { class: O(["ui-badge bl-status", `ui-badge--${ee(e.state)}`]) }, x(e.status), 3)]),
				C("td", Lt, [e.total !== null && e.done !== null ? (i(), L(_, { key: 0 }, [C("span", Rt, [R(x(e.done) + " / " + x(e.total) + " ", 1), C("span", null, x(e.percent) + "%", 1)]), C("progress", {
					value: e.done,
					max: Math.max(1, e.total),
					"aria-label": `已结束 ${e.done} 个，共 ${e.total} 个`
				}, null, 8, zt)], 64)) : (i(), L("span", Bt, x(e.total === null ? "名单准备中" : "结果待汇总"), 1))]),
				C("td", null, [C("div", Vt, [C("button", {
					type: "button",
					class: "bl-result is-success",
					"data-bulk-result": "success",
					disabled: P(T) || !e.counts.success,
					onClick: (t) => oe(e.id, "success")
				}, " 成功 " + x(e.known ? e.counts.success || 0 : "—"), 9, Ht), C("button", {
					type: "button",
					class: "bl-result is-failed",
					"data-bulk-result": "failed",
					disabled: P(T) || !e.counts.failed,
					onClick: (t) => oe(e.id, "failed")
				}, " 失败 " + x(e.known ? e.counts.failed || 0 : "—"), 9, Ut)])]),
				C("td", Wt, x(e.createdAt), 1),
				C("td", null, [C("button", {
					type: "button",
					class: "ui-link",
					"data-bulk-report": "",
					disabled: P(T),
					onClick: (t) => ce(e.id)
				}, " 查看报告 ", 8, Gt)])
			], 8, Nt))), 128)), U.value.length ? m("", !0) : (i(), S(se, {
				key: 0,
				colspan: 7,
				loading: P(h),
				error: P(b) ? " " : "",
				"loading-title": "正在加载批次…",
				"error-title": "暂时无法读取批次",
				title: re.value.length ? "没有匹配的批次" : "还没有批次",
				text: "选择操作和账号范围，即可集中执行与追踪结果。"
			}, {
				default: a(() => [!P(h) && !P(b) ? (i(), L("button", {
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
			P(T) ? m("", !0) : (i(), S(Ye, {
				key: 3,
				"has-previous": P(w),
				"next-cursor": P(p),
				"item-count": P(u).length,
				"has-cursor": !!P(l).cursor,
				busy: P(h),
				label: "批次分页",
				onPrevious: P(r).previous,
				onNext: P(r).next,
				onFirst: P(r).first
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
		max_concurrency: 3
	}), n = (t) => {
		try {
			return JSON.parse(e.storage.getItem(t) || "null");
		} catch {
			return null;
		}
	}, r = y(t()), i = y(null), a = y(null), o = y({}), s = y(null), c = y(!1), l = y(!1), u = y(!1), d = y(""), f = y(""), m = y(""), h = y(0), g = /* @__PURE__ */ new Map(), _ = /* @__PURE__ */ new Set(), v = 0, b = !1, x = !0, S = !1, C = null, w = null, T = null, E = null, D, O = k(() => a.value?.operations || []), A = k(() => O.value.find((e) => e.key === r.value.operation_key)), j = k(() => String(A.value?.effective_settings?.config_revision ?? A.value?.config_revision ?? a.value?.config_revision ?? "")), M = k(() => i.value?.state || i.value?.status || ""), N = k(() => M.value === "preparing"), ee = k(() => Number(a.value?.limits?.concurrency_max) || 128), P = k(() => {
		h.value;
		try {
			return e.intents.pending();
		} catch {
			return null;
		}
	}), F = k(() => P.value?.length ?? 1), I = k(() => M.value === "ready" ? Number(i.value?.target_count ?? i.value?.total_count) : r.value.source?.kind === "ids" ? r.value.source.ids.length : r.value.source ? null : s.value), L = k(() => r.value.source?.kind === "ids" ? `已选 ${r.value.source.ids.length} 个账号` : r.value.source?.kind === "batch_targets" ? `批次 #${r.value.source.batch_id} 的固定名单` : r.value.query.filters.email ? `邮箱含「${r.value.query.filters.email}」` : "按当前筛选"), R = k(() => l.value ? "正在固定账号范围…" : M.value === "ready" ? "账号范围已固定" : I.value === 0 ? "没有匹配账号" : "匹配账号数量"), z = k(() => l.value ? "正在准备本批次，请稍候" : M.value === "ready" ? "将使用这份固定名单创建批次" : I.value === 0 ? "请调整账号筛选条件" : r.value.source?.kind === "batch_targets" ? "创建时沿用原批次固定名单" : r.value.source?.kind === "ids" ? "将使用已选账号创建批次" : s.value == null ? "正在统计，创建时会核对最终数量" : `当前条件匹配 ${s.value} 个账号，将全部执行`), te = k(() => A.value?.availability?.available === !1 ? `当前设置不可用：${A.value.availability.reason || Qt(A.value.availability).reason_code || "请检查配置"}。请到配置页调整。` : "");
	function B() {
		try {
			e.storage.setItem(Yt, JSON.stringify(r.value));
		} catch {}
	}
	function V() {
		try {
			i.value ? e.storage.setItem(Xt, JSON.stringify(i.value)) : e.storage.removeItem(Xt);
		} catch {}
	}
	function H(e) {
		return [e?.request_parameters, e?.parameters].some((e) => Object.keys(e || {}).some((e) => e !== "timezone_offset_min" || r.value.operation_key !== "plan_check"));
	}
	function U(n) {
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
				max_concurrency: Number(r.max_concurrency ?? 3)
			}
		};
	}
	function ne(e, t) {
		let n = U(e);
		r.value = n.draft;
		let a = Qt(t);
		i.value = typeof a.id == "string" ? Zt(a) : null, (n.limited || H(i.value)) && (i.value = null), B(), V();
	}
	ne(n(Yt), n(Xt));
	function W() {
		d.value = "", f.value = "", m.value = "";
	}
	function G(e, t = "") {
		let n = e;
		d.value = t + (n.message || String(e)) + (n.code ? `（${n.code}）` : "") + (n.status === 401 ? "，请重新登录后返回，草稿与请求身份已保留。" : ""), f.value = n.field || "";
	}
	let K = (e) => Qt(e).name === "AbortError";
	function re(e) {
		x = e, e || (clearTimeout(D), _.forEach((e) => e.abort()));
	}
	async function q(t) {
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
		let t = await q("/catalog");
		b || (a.value = t, O.value.some((e) => e.key === r.value.operation_key) || (r.value.operation_key = O.value[0]?.key || "", i.value = null, V(), B()));
	}
	async function Y() {
		if (!x || b) return;
		let t = v, n = JSON.stringify(e.adapter.normalize(r.value.query)), i = g.get(n);
		if (i && e.now() - i.at < 3e4) {
			o.value = i.facets, s.value = i.matched;
			return;
		}
		s.value = null;
		let a = await q(`/query-facets?query=${encodeURIComponent(n)}`), c = Qt(a.facets || a), l = a.matched == null ? null : Number(a.matched);
		g.set(n, {
			facets: c,
			matched: l,
			at: e.now()
		}), g.size > 10 && g.delete(g.keys().next().value), !b && t === v && n === JSON.stringify(e.adapter.normalize(r.value.query)) && (o.value = c, s.value = l);
	}
	function ie() {
		if (clearTimeout(D), !x) return;
		let e = v;
		D = setTimeout(() => {
			Y().catch((t) => {
				!K(t) && !b && e === v && G(t, "筛选选项更新失败：");
			});
		}, 350);
	}
	function ae() {
		v++, E = null, l.value = !1, i.value = null, V();
	}
	function oe(e) {
		ae(), clearTimeout(D), ne(Zt(e), null), s.value = null, W(), S && ie();
	}
	function se(e, t) {
		l.value || (e === "name" ? r.value.name = String(t) : r.value.max_concurrency = Number(t), B());
	}
	function de(e) {
		l.value || r.value.operation_key === e || (r.value.operation_key = e, ae(), W(), B());
	}
	function fe(t) {
		if (l.value) return;
		let n = e.adapter.normalize({
			...t,
			limit: null
		});
		JSON.stringify(n) !== JSON.stringify(r.value.query) && (r.value.query = n, s.value = null, ae(), W(), B(), ie());
	}
	function pe(e, t) {
		let n = Zt(r.value.query);
		[
			"q",
			"archived",
			"date_from",
			"date_to",
			"plan"
		].includes(e) ? Object.assign(n, { [e]: t }) : Object.assign(n.filters, { [e]: t }), fe(n);
	}
	function me(e) {
		e === "date" ? fe({
			...r.value.query,
			date_from: "",
			date_to: ""
		}) : pe(e, e === "archived" ? "0" : [
			"q",
			"email",
			"id"
		].includes(e) ? "" : []);
	}
	function he() {
		l.value || (r.value.source = null, r.value.query = e.adapter.normalize(), s.value = null, ae(), W(), B(), ie());
	}
	function ge(t, n) {
		return e.callbacks.facetLabel?.(t, n) || n;
	}
	function _e(e) {
		let t = ue.find((t) => t.key === e);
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
		return le(r.value.query, d, t, ge);
	}
	function ve(e) {
		return _e(e).flatMap((e) => e.options);
	}
	let ye = k(() => [
		...ce(r.value.query, ge, o.value),
		...r.value.query.q ? [{
			key: "q",
			label: `搜索：${r.value.query.q}`,
			removeLabel: "清除高级搜索",
			title: r.value.query.q
		}] : [],
		...r.value.query.archived === "0" ? [] : [{
			key: "archived",
			label: r.value.query.archived === "only" ? "仅归档账号" : "含归档账号",
			removeLabel: "清除归档筛选",
			title: ""
		}]
	]);
	function be() {
		let e = A.value?.parameter_schema;
		return e?.timezone_offset_min || Qt(e?.properties).timezone_offset_min ? { timezone_offset_min: (/* @__PURE__ */ new Date()).getTimezoneOffset() } : {};
	}
	async function xe() {
		if (!i.value || !x || b) return;
		let e = X(i.value.id), t = v, n = await q(`/selections/${encodeURIComponent(e)}?page_size=1`);
		b || t !== v || i.value?.id !== e || (i.value = {
			...i.value,
			...n
		}, V());
	}
	async function Se() {
		if (x && !b) {
			if (C) return C;
			if (!S) return c.value = !0, C = (async () => {
				try {
					if (await J(), b || !x) return;
					let e = v;
					try {
						await Y();
					} catch (t) {
						if (K(t)) return;
						e === v && G(t, "筛选选项读取失败：");
					}
					!b && e === v && i.value && await xe(), S = !0;
				} catch (e) {
					!K(e) && !b && G(e, "读取配置失败：");
				} finally {
					c.value = !1, C = null;
				}
			})(), C;
		}
	}
	async function Ce(t, n) {
		if (K(t) || b || n !== v) return;
		E = null, l.value = !1, G(t, "创建失败：");
		let r = t;
		if (["config_revision_changed", "selection_settings_mismatch"].includes(r.code)) {
			i.value = null, V();
			try {
				await J(!0);
			} catch (e) {
				G(e, "配置读取失败：");
			}
			!b && n === v && e.callbacks.notify("配置已更新，请重新创建批次。");
		} else r.code === "selection_consumed" && r.details?.existing_batch_id ? (m.value = String(r.details.existing_batch_id), e.callbacks.notify(`该范围已用于批次 #${m.value}`)) : r.code === "selection_expired" && (i.value = null, V());
	}
	async function we() {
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
				selection_id: X(a.id),
				selection_revision: a.selection_revision,
				operation: {
					key: o.key,
					version: o.version || 1
				},
				expected_config_revision: a.config_revision || j.value,
				parameters: a.request_parameters || be(),
				execution: {
					max_concurrency: Number(r.value.max_concurrency),
					start_paused: t.paused
				}
			}, c = await e.intents.submit("create", "/batches", s), u = X(c.id || c.batch_id);
			if (b || n !== v) {
				e.callbacks.notify(`原批次 #${u} 已创建${t.paused ? "并暂停" : ""}`);
				return;
			}
			i.value = null, V(), E = null, l.value = !1, e.callbacks.notify(x ? t.paused ? "批次已创建并暂停，可在详情继续执行" : "批次已受理，正在后台提交目标" : `原批次 #${u} 已创建${t.paused ? "并暂停" : ""}`), x && e.callbacks.navigate("detail", { batch_id: u });
		} catch (e) {
			await Ce(e, n);
		} finally {
			h.value++, T === n && (T = null);
		}
	}
	async function Te(t = !1) {
		if (l.value || u.value || b || !x) return;
		W();
		let n = Number(r.value.max_concurrency);
		if (!Number.isInteger(n) || n < 1 || n > ee.value) {
			G(new qt(`本批并发上限需为 1–${ee.value} 的整数`, 0, "invalid_concurrency", {}, "max_concurrency"));
			return;
		}
		if (r.value.name.length > 120) {
			G(new qt("批次名称最多 120 个字符", 0, "invalid_name", {}, "name"));
			return;
		}
		if (!A.value) {
			G(new qt("请先读取可用的批量操作", 0, "operation_unavailable"));
			return;
		}
		H(i.value) && (i.value = null, V());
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
					parameters: be(),
					expected_config_revision: j.value
				}, o = await e.intents.submit("selection", "/selections", n);
				if (b || a !== v) return;
				i.value = {
					...o,
					request_parameters: n.parameters,
					config_revision: n.expected_config_revision
				}, V(), B();
			}
			M.value === "preparing" && await xe(), !b && a === v && await we();
		} catch (e) {
			await Ce(e, a);
		} finally {
			h.value++;
		}
	}
	async function Ee(e = !1) {
		if (b || !x) return;
		if (w?.epoch === v) return w.promise;
		let t = v, n = (async () => {
			let n = !S;
			if (n && await Se(), !b && x && S && t === v) try {
				e && await J(!0), n || (i.value ? await xe() : await Y()), t === v && await we();
			} catch (e) {
				!K(e) && t === v && (E ? await Ce(e, t) : G(e, "读取账号范围失败："));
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
	function De(n, r) {
		let i = Qt(n.source), a = Qt(n.operation), o = e.adapter.normalize(i.kind === "query" ? Qt(i.query) : {}), s = {
			...t(),
			operation_key: String(a.key || "plan_check"),
			query: o,
			source: i.kind === "query" ? null : i
		};
		ae(), ne(s, {
			...r,
			request_parameters: Qt(n.parameters),
			config_revision: n.expected_config_revision
		});
	}
	async function Oe(t) {
		if (u.value || l.value || b) return;
		u.value = !0, W();
		let n = v;
		try {
			let r = Xe(e.intents, t);
			if (!r) return;
			let a = await e.intents.recover(r);
			if (b || n !== v || !x) {
				e.callbacks.notify(r.path === "/batches" ? `原批次 #${X(a.id || a.batch_id)} 已创建` : "原请求回执已找回，当前草稿保留。");
				return;
			}
			if (r.path === "/selections") De(r.body, a), e.callbacks.navigate("create"), e.callbacks.notify("已找回原账号范围，新批次使用配置页已保存的设置。");
			else if (r.path === "/batches") i.value = null, V(), e.callbacks.navigate("detail", { batch_id: X(a.id || a.batch_id) });
			else {
				let t = r.path.match(/^\/batches\/(\d+)\//);
				t && e.callbacks.navigate("detail", { batch_id: X(t[1]) }), e.callbacks.notify("原请求回执已找回。");
			}
		} catch (e) {
			G(e, "找回请求失败：");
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
		concurrencyMax: ee,
		pendingCount: F,
		pendingReceipts: P,
		count: I,
		scopeLabel: L,
		summary: R,
		hint: z,
		availabilityWarning: te,
		chips: ye,
		accountFilters: ue,
		filterOptionGroups: _e,
		initialize: Se,
		refresh: Ee,
		recover: Oe,
		restoreSelectionRequest: De,
		loadFacets: Y,
		applySeed: oe,
		setVisible: re,
		setDraftField: se,
		setOperation: de,
		setQueryField: pe,
		clearFilter: me,
		clearFilters: he,
		filterOptions: ve,
		createBatch: Te,
		clearError: W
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
}, Z = (e) => typeof e == "object" && e && !Array.isArray(e) ? e : {}, tn = (e) => Array.isArray(e) ? e.map(Z) : [], nn = (e) => en[String(e)] || String(e || "—");
function Q(e) {
	if (typeof e != "number" && (typeof e != "string" || !e.trim())) return null;
	let t = Number(e);
	return Number.isFinite(t) && t >= 0 ? t : null;
}
var $ = (e) => Q(e) === null ? "—" : Math.floor(Number(e)).toLocaleString("zh-CN");
function rn(e) {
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
function an(e) {
	let t = Z(e.view);
	if (t.kind !== "round") return "当前结果 · 每个账号取最近一轮";
	let n = Q(t.round_no);
	return n === null || !Number.isSafeInteger(n) || n < 1 ? "所选轮次 · 固定名单" : n === 1 ? "首轮名单" : `重跑 ${n - 1} · 固定名单`;
}
var on = {
	free: "Free",
	plus: "Plus",
	pro: "Pro",
	team: "Team",
	business: "Business",
	enterprise: "Enterprise",
	go: "Go",
	unknown: "尚未确认"
}, sn = {
	free_trial: "免费试用",
	half_price: "半价优惠",
	discount: "折扣优惠",
	other_discount: "其他折扣",
	other_promo: "其他优惠"
};
function cn(e, t, n) {
	let r = typeof t == "string" ? t : "";
	return Object.hasOwn(e, r) ? e[r] : r || n;
}
var ln = (e) => cn(on, e, "尚未确认"), un = (e) => cn(sn, e, "其他优惠");
function dn(e, t) {
	return `${Math.max(0, Math.min(100, t > 0 ? (Q(e) || 0) / t * 100 : 0))}%`;
}
var fn = {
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
	...sn
})) fn[`account.plus_offer.${e}`] = `优惠 · ${t}`;
for (let [e, t] of Object.entries({
	unchanged: "优惠未变化",
	new_offer: "新增优惠",
	offer_removed: "优惠消失",
	changed: "优惠变化",
	not_comparable: "历史条件不可比较"
})) fn[`account.comparison.${e}`] = t;
for (let [e, t] of Object.entries({
	password: "密码",
	twofa: "2FA",
	codex: "Codex",
	access_token: "AT",
	plan_check: "套餐"
})) fn[`step.${e}.confirmed`] = `${t} · 已完成`, fn[`step.${e}.pending`] = `${t} · 待完成`;
function pn(e) {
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
			let e = cn(fn, a, a), s = t ? `${t} · ${e}` : e;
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
var mn = {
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
}, hn = [
	"attention_required",
	"request_unknown",
	"manual_reconcile",
	"unknown",
	"unconfirmed"
], gn = (e) => "is-" + (hn.includes(String(e)) ? "failed" : String(e || "preparing")), _n = (e) => {
	let t = gn(e).slice(3);
	return t === "success" ? "success" : t === "failed" ? "danger" : [
		"attention_required",
		"partial_success",
		"paused"
	].includes(t) ? "warning" : [
		"running",
		"active",
		"preparing"
	].includes(t) ? "active" : "neutral";
}, vn = (e) => mn[hn.includes(String(e)) ? "failed" : String(e)] || String(e || "—"), yn = (e) => String(Z(e?.operation).key || e?.operation_key || e?.action_key || "");
function bn(e) {
	let t = {};
	for (let [n, r] of Object.entries(Z(e))) {
		let e = hn.includes(n) ? "failed" : n;
		t[e] = (t[e] || 0) + (Q(r) || 0);
	}
	return t;
}
var xn = (e) => X(e.canonical_target_id || e.target_id || e.id);
function Sn(e) {
	return e == null || e === "" ? null : X(e);
}
function Cn(e) {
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
		let t = [`查询${vn(e.query_outcome)}`];
		return e.account_plan_type && t.push(`套餐 ${e.account_plan_type}`), e.confirmed_no_offer ? t.push("本次确认无优惠") : e.plus_offer_kind && e.plus_offer_kind !== "unknown" && t.push(un(e.plus_offer_kind)), e.comparison && e.comparison !== "not_comparable" && t.push({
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
function wn(e) {
	let t = Z(e.result), n = Z(t.result || e.result_summary || t), r = Z(e.reason || t.reason || e.error || e.error_info), i = Z(e.display_snapshot || e.display), a = Z(e.execution), o = tn(e.owned_runs)[0] || {}, s = xn(e), c = Sn(e.account_id || i.account_id || i.id || e.entity_id) || s, l = String(i.email || e.email || `账号 #${c}`), u = String(n.summary || n.message || e.result_label || e.summary_text || Cn(n) || "等待本轮结果"), d = String(r.summary || r.cause_summary || r.label || r.message || e.reason_label || e.reason_code || r.code || ""), f = [r.summary || r.cause_summary || r.message || e.error_message || d, r.display_code || r.code || e.reason_code].filter(Boolean).join("\n"), p = String(e.stage_label || e.current_stage_label || e.stage || "").trim(), m = Object.entries(Z(n.capabilities)).map(([e, t]) => `${nn(e)}：${vn(Z(t).state || Z(t).status)}`).join("\n"), h = e.state || e.outcome || e.status;
	return {
		id: s,
		accountId: c,
		account: l,
		summary: u,
		summaryShort: Tn(n, h, u),
		reason: d,
		reasonShort: d ? me({
			...r,
			code: r.code || e.reason_code
		}) === "执行异常" && [...d].length <= 10 ? d : me({
			...r,
			code: r.code || e.reason_code
		}) : "",
		reasonContent: f,
		stage: p,
		capabilities: m,
		state: vn(h),
		stateKey: h,
		taskId: Sn(e.task_id || e.owned_task_id || a.task_id || o.task_id),
		runId: Sn(e.owned_run_id || e.run_id || a.run_id || o.run_id),
		blockerTaskId: Sn(e.blocker_task_id)
	};
}
function Tn(e, t, n) {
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
	let r = vn(t);
	return [...r].length <= 10 && r !== "—" ? r : "结果见详情";
}
// src/features/bulk/BulkReceiptRecovery.vue?vue&type=script&setup=true&lang.ts
var En = {
	key: 0,
	class: "bulk-notice bulk-recovery",
	"data-bulk-recovery": ""
}, Dn = { role: "status" }, On = ["value", "disabled"], kn = ["value"], An = ["disabled"], jn = { key: 1 }, Mn = /*#__PURE__*/ F(/* @__PURE__ */ n({
	__name: "BulkReceiptRecovery",
	props: {
		pending: {},
		disabled: { type: Boolean },
		recovering: { type: Boolean }
	},
	emits: ["recover"],
	setup(e, { emit: t }) {
		let n = e, r = t, a = y(""), o = k(() => n.pending?.find((e) => e.storageKey === a.value) ?? n.pending?.[0]), s = k(() => {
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
				return `固定名单 · ${nn(Z(t.operation).key)} · ${e}`;
			}
			let i = e.match(/^\/batches\/(\d+)\/(control|rounds)$/);
			if (!i) return e;
			let a = n.round_id ?? Z(t.scope).round_id, o = [`批次 #${i[1]}`, a && `轮次 #${a}`];
			if (i[2] === "control") return [...o, l[String(t.action)] || t.action].filter(Boolean).join(" · ");
			let s = Array.isArray(r.target_ids) ? u(r.target_ids) : "", c = Array.isArray(r.states) ? r.states.map(vn).join("、") : "", d = Array.isArray(r.reason_codes) ? r.reason_codes.join("、") : "";
			return [
				...o,
				"重跑",
				s,
				c,
				d
			].filter(Boolean).join(" · ");
		}
		return (t, n) => e.pending === null || e.pending.length ? (i(), L("div", En, [
			C("span", Dn, x(e.pending === null ? "暂时无法读取待找回的请求。" : `有 ${e.pending.length} 个请求未收到回执，草稿已保留。`), 1),
			e.pending && e.pending.length > 1 ? (i(), L("select", {
				key: 0,
				"aria-label": "待找回的请求",
				value: o.value?.storageKey,
				disabled: e.disabled,
				onChange: n[0] ||= (e) => a.value = e.target.value
			}, [(i(!0), L(_, null, c(e.pending, (e, t) => (i(), L("option", {
				key: e.storageKey,
				value: e.storageKey
			}, x(t + 1) + ". " + x(d(e)), 9, kn))), 128))], 40, On)) : m("", !0),
			C("button", {
				type: "button",
				class: "jobs-tb-btn",
				disabled: e.disabled,
				onClick: n[1] ||= (e) => r("recover", o.value)
			}, x(e.recovering ? "正在找回…" : "找回原请求"), 9, An),
			e.pending && e.pending.length > 1 && s.value.length > 3 ? (i(), L("details", jn, [C("summary", null, "查看所选请求的完整名单（" + x(s.value.length) + " 个）", 1), C("p", null, x(s.value.map((e) => `#${e}`).join("、")), 1)])) : m("", !0)
		])) : m("", !0);
	}
}), [["__scopeId", "data-v-dbf3d4c9"]]), Nn = {
	key: 0,
	class: "bulk-empty",
	role: "status"
}, Pn = ["aria-busy"], Fn = { class: "bulk-create-main" }, In = { class: "bulk-card bulk-create-card" }, Ln = { class: "bulk-step-head" }, Rn = {
	class: "bulk-operation-grid",
	role: "radiogroup",
	"aria-label": "批量操作"
}, zn = ["title"], Bn = [
	"value",
	"checked",
	"disabled",
	"onChange"
], Vn = {
	viewBox: "0 0 24 24",
	fill: "none",
	stroke: "currentColor",
	"stroke-width": "1.6",
	"stroke-linecap": "round",
	"stroke-linejoin": "round",
	"aria-hidden": "true"
}, Hn = ["d"], Un = { class: "bulk-card bulk-create-card" }, Wn = {
	key: 0,
	class: "bulk-error bulk-operation-warning",
	"data-bulk-operation-warning": ""
}, Gn = { class: "bulk-batch-fields" }, Kn = { class: "bulk-field bulk-name-field" }, qn = [
	"value",
	"disabled",
	"aria-invalid",
	"aria-describedby"
], Jn = { class: "bulk-field" }, Yn = [
	"max",
	"value",
	"disabled",
	"aria-invalid",
	"aria-describedby"
], Xn = {
	class: "bulk-card bulk-create-card",
	"data-bulk-account-scope": ""
}, Zn = { class: "bulk-step-head" }, Qn = ["disabled"], $n = {
	key: 0,
	class: "bulk-source-banner"
}, er = ["disabled"], tr = { "data-bulk-filters": "" }, nr = { class: "bulk-query-top" }, rr = { class: "bulk-field bulk-query-search" }, ir = ["value", "disabled"], ar = ["open"], or = { class: "bulk-filter-popover-panel" }, sr = { class: "bulk-filter-popover-heading" }, cr = { class: "bulk-field" }, lr = ["value", "disabled"], ur = { class: "bulk-field" }, dr = ["value", "disabled"], fr = ["open"], pr = { class: "bulk-filter-popover-panel" }, mr = { class: "bulk-filter-popover-heading" }, hr = { class: "bulk-field" }, gr = ["value", "disabled"], _r = { class: "bulk-field" }, vr = ["value", "disabled"], yr = {
	class: "bulk-column-filters",
	"aria-label": "账号列筛选"
}, br = ["data-filter-field", "open"], xr = ["onClick"], Sr = {
	key: 0,
	"data-filter-count": ""
}, Cr = { class: "bulk-filter-popover-panel" }, wr = { class: "bulk-filter-popover-heading" }, Tr = ["aria-label"], Er = {
	key: 0,
	class: "bulk-field"
}, Dr = [
	"data-query-filter",
	"value",
	"disabled",
	"onInput"
], Or = {
	key: 1,
	class: "bulk-filter-options"
}, kr = {
	key: 0,
	class: "bulk-filter-group-title"
}, Ar = [
	"data-query-filter",
	"value",
	"checked",
	"disabled",
	"onChange"
], jr = { key: 0 }, Mr = {
	key: 0,
	class: "bulk-muted"
}, Nr = {
	class: "bulk-query-chips",
	"data-query-chips": "",
	"aria-label": "已选账号条件"
}, Pr = [
	"data-clear-query",
	"aria-label",
	"disabled",
	"onClick"
], Fr = {
	key: 0,
	class: "bulk-filter-empty"
}, Ir = { class: "bulk-card bulk-create-side" }, Lr = { class: "bulk-side-sticky" }, Rr = { class: "bulk-side-heading" }, zr = { "data-bulk-create-summary": "" }, Br = {
	class: "bulk-side-big",
	"data-bulk-side-count": "",
	role: "status",
	"aria-live": "polite",
	"aria-atomic": "true"
}, Vr = {
	class: "bulk-side-hint",
	"data-bulk-create-hint": ""
}, Hr = { class: "bulk-side-meta" }, Ur = { "data-bulk-side-operation": "" }, Wr = { "data-bulk-side-scope": "" }, Gr = { "data-bulk-side-concurrency": "" }, Kr = {
	key: 0,
	class: "bulk-side-warning",
	"data-bulk-side-warning": ""
}, qr = {
	key: 1,
	id: "bulkCreateError",
	class: "bulk-error",
	"data-bulk-action-error": "",
	role: "alert"
}, Jr = { class: "bulk-side-actions" }, Yr = ["disabled"], Xr = ["disabled"], Zr = /*#__PURE__*/ F(/* @__PURE__ */ n({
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
		let r = e, a = $t(r.deps), { draft: u, loading: f, creating: p, recovering: h, error: v, errorField: b, existingBatchId: S, operations: w, operation: T, concurrencyMax: E, pendingReceipts: A, count: j, scopeLabel: M, summary: N, hint: F, availabilityWarning: I, chips: z, needsRefresh: te } = a, B = y(), V = y(""), H = k(() => p.value || h.value), U = a.accountFilters.filter((e) => !["email", "date"].includes(e.key)), ne = {
			plan_check: "套餐与优惠",
			token_refresh: "获取最新访问令牌",
			password_setup: "补充登录密码",
			twofa_setup: "启用验证器",
			codex_retry: "获取授权凭证",
			account_completion: "完成已配置的项目"
		}, W = {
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
			let r = new Set(de(u.value.query, e));
			n ? r.add(t) : r.delete(t), a.setQueryField(e, [...r]);
		}
		function re(e) {
			let t = (e?.target)?.closest("details");
			V.value = "", (t?.querySelector("summary"))?.focus();
		}
		function q(e, t) {
			if (H.value) return;
			if (V.value === e) {
				V.value = "";
				return;
			}
			let n = t.currentTarget, r = n.nextElementSibling, i = n.getBoundingClientRect().left, a = Math.min(250, window.innerWidth - 48), o = Math.max(10, document.querySelector("main")?.getBoundingClientRect().left ?? 0), s = Math.max(o, Math.min(i, document.documentElement.clientWidth - a - 10));
			r.style.setProperty("--bulk-filter-offset", `${s - i}px`), V.value = e;
		}
		function J(e) {
			let t = e.target.closest("details");
			t && !t.contains(e.relatedTarget) && (V.value = "");
		}
		return o(() => r.seed, (e) => {
			e && a.applySeed(e);
		}, { immediate: !0 }), o(() => r.visible, (e) => {
			a.setVisible(e), e || (V.value = "");
		}, { immediate: !0 }), o(b, async (e) => {
			e && (await t(), Array.from(B.value?.querySelectorAll("[name],[data-query],[data-query-filter]") || []).find((t) => (t.name || t.dataset.query || t.dataset.queryFilter) === e)?.focus({ preventScroll: !0 }));
		}), l(() => {
			r.visible && a.initialize();
		}), n({
			refresh: a.refresh,
			recover: a.recover,
			restoreSelectionRequest: a.restoreSelectionRequest,
			setVisible: a.setVisible,
			needsRefresh: te
		}), (t, n) => P(f) && !P(w).length ? (i(), L("div", Nn, "正在读取操作和筛选配置…")) : (i(), L("form", {
			key: 1,
			ref_key: "form",
			ref: B,
			"data-bulk-create-form": "",
			class: "bulk-create-form",
			novalidate: "",
			"aria-busy": H.value,
			onSubmit: n[17] ||= D((e) => P(a).createBatch(), ["prevent"]),
			onKeydown: n[18] ||= g((e) => re(e), ["esc"])
		}, [C("div", Fn, [
			C("section", In, [C("div", Ln, [
				n[19] ||= C("span", { class: "bulk-step-no" }, "1", -1),
				n[20] ||= C("div", null, [C("h3", null, "选择操作"), C("p", { class: "bulk-section-note" }, "本次要对账号做什么")], -1),
				C("button", {
					type: "button",
					class: "bulk-link",
					"data-bulk-action": "list",
					onClick: n[0] ||= (t) => e.deps.callbacks.navigate("list")
				}, "← 返回批次列表")
			]), C("div", Rn, [(i(!0), L(_, null, c(P(w), (e) => (i(), L("label", {
				key: e.key,
				class: "bulk-operation",
				title: e.availability?.available === !1 ? e.availability.reason || "当前不可用" : ""
			}, [
				C("input", {
					type: "radio",
					name: "operation_key",
					value: e.key,
					checked: P(u).operation_key === e.key,
					disabled: H.value,
					required: "",
					onChange: (t) => P(a).setOperation(e.key)
				}, null, 40, Bn),
				(i(), L("svg", Vn, [C("path", { d: W[e.key] || W.account_completion }, null, 8, Hn)])),
				C("span", null, [C("strong", null, x(e.label || e.key), 1), C("small", null, x(ne[e.key] || "批量账号操作"), 1)]),
				n[21] ||= C("span", {
					class: "bulk-operation-check",
					"aria-hidden": "true"
				}, "✓", -1)
			], 8, zn))), 128))])]),
			C("section", Un, [
				n[24] ||= C("div", { class: "bulk-step-head" }, [C("span", { class: "bulk-step-no" }, "2"), C("div", null, [C("h3", null, "批次设置")])], -1),
				P(I) ? (i(), L("p", Wn, x(P(I)), 1)) : m("", !0),
				C("div", Gn, [C("label", Kn, [n[22] ||= R("批次名称", -1), C("input", {
					name: "name",
					maxlength: "120",
					value: P(u).name,
					placeholder: "留空自动命名",
					disabled: H.value,
					"aria-invalid": P(b) === "name" || void 0,
					"aria-describedby": P(b) === "name" ? "bulkCreateError" : void 0,
					onInput: n[1] ||= (e) => P(a).setDraftField("name", G(e))
				}, null, 40, qn)]), C("label", Jn, [n[23] ||= R("本批并发上限", -1), C("input", {
					name: "max_concurrency",
					type: "number",
					min: "1",
					max: P(E),
					step: "1",
					value: P(u).max_concurrency,
					required: "",
					disabled: H.value,
					"aria-invalid": P(b) === "max_concurrency" || void 0,
					"aria-describedby": P(b) === "max_concurrency" ? "bulkCreateError" : void 0,
					onInput: n[2] ||= (e) => P(a).setDraftField("max_concurrency", G(e))
				}, null, 40, Yn)])])
			]),
			C("section", Xn, [
				C("div", Zn, [
					n[25] ||= C("span", { class: "bulk-step-no" }, "3", -1),
					n[26] ||= C("div", null, [C("h3", null, "账号范围"), C("p", { class: "bulk-section-note" }, "与账号列表使用同一套筛选")], -1),
					C("button", {
						type: "button",
						class: "bulk-link",
						"data-bulk-action": "clear-filters",
						disabled: H.value,
						onClick: n[3] ||= (...e) => P(a).clearFilters && P(a).clearFilters(...e)
					}, "清空条件", 8, Qn)
				]),
				P(u).source ? (i(), L("div", $n, [C("span", null, x(P(u).source.kind === "ids" ? "使用已选账号" : `沿用批次 #${P(u).source.batch_id} 的账号名单`), 1), C("button", {
					type: "button",
					class: "bulk-link",
					"data-bulk-action": "use-query",
					disabled: H.value,
					onClick: n[4] ||= (...e) => P(a).clearFilters && P(a).clearFilters(...e)
				}, "改为按条件筛选", 8, er)])) : m("", !0),
				s(C("div", tr, [
					C("div", nr, [
						C("label", rr, [n[27] ||= C("span", { class: "bulk-sr-only" }, "邮箱或姓名", -1), C("input", {
							"data-query": "email",
							type: "search",
							value: P(u).query.filters.email,
							autocomplete: "off",
							placeholder: "搜索邮箱或姓名",
							disabled: H.value,
							onInput: n[5] ||= (e) => P(a).setQueryField("email", G(e))
						}, null, 40, ir)]),
						C("details", {
							class: "bulk-filter-popover",
							"data-filter-dates": "",
							open: V.value === "date",
							onFocusout: J
						}, [C("summary", { onClick: n[6] ||= D((e) => q("date", e), ["prevent"]) }, [...n[28] ||= [R("创建日期", -1), C("svg", {
							viewBox: "0 0 16 16",
							"aria-hidden": "true"
						}, [C("path", { d: "m4 6 4 4 4-4" })], -1)]]), C("div", or, [
							C("div", sr, [n[29] ||= C("strong", null, "创建日期", -1), C("button", {
								type: "button",
								"aria-label": "关闭创建日期筛选",
								onClick: n[7] ||= (e) => re(e)
							}, "完成")]),
							C("label", cr, [n[30] ||= R("创建日期从", -1), C("input", {
								"data-query": "date_from",
								type: "date",
								value: P(u).query.date_from,
								disabled: H.value,
								onInput: n[8] ||= (e) => P(a).setQueryField("date_from", G(e))
							}, null, 40, lr)]),
							C("label", ur, [n[31] ||= R("创建日期至（含当天）", -1), C("input", {
								"data-query": "date_to",
								type: "date",
								value: P(u).query.date_to,
								disabled: H.value,
								onInput: n[9] ||= (e) => P(a).setQueryField("date_to", G(e))
							}, null, 40, dr)])
						])], 40, ar),
						C("details", {
							class: "bulk-filter-popover",
							open: V.value === "more",
							onFocusout: J
						}, [C("summary", { onClick: n[10] ||= D((e) => q("more", e), ["prevent"]) }, [...n[32] ||= [R("更多查询", -1), C("svg", {
							viewBox: "0 0 16 16",
							"aria-hidden": "true"
						}, [C("path", { d: "m4 6 4 4 4-4" })], -1)]]), C("div", pr, [
							C("div", mr, [n[33] ||= C("strong", null, "更多查询", -1), C("button", {
								type: "button",
								"aria-label": "关闭更多查询筛选",
								onClick: n[11] ||= (e) => re(e)
							}, "完成")]),
							C("label", hr, [n[34] ||= R("高级搜索", -1), C("input", {
								"data-query": "q",
								type: "search",
								value: P(u).query.q,
								placeholder: "如：协议 jp",
								autocomplete: "off",
								disabled: H.value,
								onInput: n[12] ||= (e) => P(a).setQueryField("q", G(e))
							}, null, 40, gr)]),
							C("label", _r, [n[36] ||= R("归档范围", -1), C("select", {
								"data-query": "archived",
								value: P(u).query.archived,
								disabled: H.value,
								onChange: n[13] ||= (e) => P(a).setQueryField("archived", G(e))
							}, [...n[35] ||= [
								C("option", { value: "0" }, "未归档", -1),
								C("option", { value: "only" }, "仅归档", -1),
								C("option", { value: "all" }, "全部", -1)
							]], 40, vr)])
						])], 40, fr)
					]),
					C("div", yr, [(i(!0), L(_, null, c(P(U), (e) => (i(), L("details", {
						key: e.key,
						class: O(["bulk-filter-popover", { "has-value": e.kind === "text" ? !!P(fe)(P(u).query, e.key) : !!P(de)(P(u).query, e.key).length }]),
						"data-filter-field": e.key,
						open: V.value === e.key,
						onFocusout: J
					}, [C("summary", { onClick: D((t) => q(e.key, t), ["prevent"]) }, [
						R(x(e.label), 1),
						e.kind === "enum" && P(de)(P(u).query, e.key).length ? (i(), L("span", Sr, x(P(de)(P(u).query, e.key).length), 1)) : m("", !0),
						n[37] ||= C("svg", {
							viewBox: "0 0 16 16",
							"aria-hidden": "true"
						}, [C("path", { d: "m4 6 4 4 4-4" })], -1)
					], 8, xr), C("div", Cr, [C("div", wr, [C("strong", null, x(e.label), 1), C("button", {
						type: "button",
						"aria-label": `关闭${e.label}筛选`,
						onClick: n[14] ||= (e) => re(e)
					}, "完成", 8, Tr)]), e.kind === "text" ? (i(), L("label", Er, [R(x(e.label), 1), C("input", {
						"data-query-filter": e.key,
						value: P(fe)(P(u).query, e.key),
						inputmode: "numeric",
						placeholder: "输入账号 ID",
						disabled: H.value,
						onInput: (t) => P(a).setQueryField(e.key, G(t))
					}, null, 40, Dr)])) : (i(), L("div", Or, [(i(!0), L(_, null, c(P(a).filterOptionGroups(e.key), (t) => (i(), L(_, { key: t.key }, [t.label ? (i(), L("p", kr, x(t.label), 1)) : m("", !0), (i(!0), L(_, null, c(t.options, (t) => (i(), L("label", { key: t.value }, [
						C("input", {
							type: "checkbox",
							"data-query-filter": e.key,
							value: t.value,
							checked: P(de)(P(u).query, e.key).includes(t.value),
							disabled: H.value,
							onChange: (n) => K(e.key, t.value, n.target.checked)
						}, null, 40, Ar),
						C("span", null, x(t.label), 1),
						e.key === "promotion" && t.count !== null && t.count !== void 0 ? (i(), L("small", jr, x(t.count), 1)) : m("", !0)
					]))), 128))], 64))), 128)), P(a).filterOptions(e.key).length ? m("", !0) : (i(), L("span", Mr, "暂无可用选项"))]))])], 42, br))), 128))]),
					C("div", Nr, [(i(!0), L(_, null, c(P(z), (e) => (i(), L("button", {
						key: e.key,
						type: "button",
						class: "bulk-filter-chip",
						"data-clear-query": e.key,
						"aria-label": e.removeLabel,
						disabled: H.value,
						onClick: (t) => P(a).clearFilter(e.key)
					}, [R(x(e.label), 1), n[38] ||= C("span", { "aria-hidden": "true" }, "×", -1)], 8, Pr))), 128)), P(z).length ? m("", !0) : (i(), L("span", Fr, "全部未归档账号"))])
				], 512), [[ee, !P(u).source]])
			])
		]), C("aside", Ir, [C("div", Lr, [
			C("div", Rr, [C("div", null, [n[39] ||= C("span", { class: "bulk-side-kicker" }, "执行摘要", -1), C("strong", zr, x(P(N)), 1)])]),
			C("div", Br, x(P(j) == null ? P(u).source ? "创建时确认" : "匹配中" : `${P(j)} 个`), 1),
			C("p", Vr, x(P(F)), 1),
			C("dl", Hr, [
				C("div", null, [n[40] ||= C("dt", null, "操作", -1), C("dd", Ur, x(P(T)?.label || P(u).operation_key), 1)]),
				C("div", null, [n[41] ||= C("dt", null, "范围", -1), C("dd", Wr, x(P(M)), 1)]),
				C("div", null, [n[42] ||= C("dt", null, "本批并发", -1), C("dd", Gr, x(P(u).max_concurrency), 1)])
			]),
			P(j) != null && P(j) >= 200 ? (i(), L("p", Kr, "本批将处理 " + x(P(j)) + " 个账号。", 1)) : m("", !0),
			P(v) ? (i(), L("p", qr, [R(x(P(v)), 1), P(S) ? (i(), L("button", {
				key: 0,
				type: "button",
				class: "bulk-link",
				onClick: n[15] ||= (t) => e.deps.callbacks.navigate("detail", { batch_id: P(S) })
			}, "查看批次 #" + x(P(S)), 1)) : m("", !0)])) : m("", !0),
			d(Mn, {
				pending: P(A),
				disabled: H.value,
				recovering: P(h),
				onRecover: P(a).recover
			}, null, 8, [
				"pending",
				"disabled",
				"recovering",
				"onRecover"
			]),
			C("div", Jr, [C("button", {
				type: "submit",
				class: "jobs-tb-btn jobs-tb-btn--primary",
				"data-bulk-submit": "",
				disabled: H.value || P(j) === 0 || !P(w).length
			}, x(P(p) ? "正在创建批次…" : "创建并执行"), 9, Yr), C("button", {
				type: "button",
				class: "jobs-tb-btn",
				"data-bulk-action": "create-paused",
				disabled: H.value || P(j) === 0 || !P(w).length,
				onClick: n[16] ||= (e) => P(a).createBatch(!0)
			}, x(P(p) ? "正在创建批次…" : "创建并暂停"), 9, Xr)]),
			n[43] ||= C("p", { class: "bulk-side-foot" }, "提交时固定账号范围，暂停后可继续原批次", -1)
		])])], 40, Pn));
	}
}), [["__scopeId", "data-v-1b943ce2"]]), Qr = [
	"failed",
	"partial_success",
	"not_executed",
	"cancelled"
];
function $r(e, t, n = e().view === "detail") {
	let r = y({ ...e() }), i = y(n), a = j(null), s = j(null), c = j(null), l = j([]), u = y(null), d = y(/* @__PURE__ */ new Set()), f = y([]), m = y(null), h = y(!1), g = y(!1), _ = y(!1), v = y(!1), b = y(!1), x = y(!1), S = y(""), C = y(""), w = y(""), T = y(""), E = j(null), D = !1, O = 0, A = !1, M, N = null, ee = "", P = null, F = "", I = null, L = "", R = /* @__PURE__ */ new Map(), z = () => `${r.value.batch_id || ""}:${r.value.round_id || ""}`, te = () => `${z()}:${r.value.result_state || ""}`, B = () => `${te()}:${r.value.cursor || ""}`;
	function V(e) {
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
		e.includes("detail") && (N = null, ee = ""), e.includes("targets") && (P = null, F = ""), e.includes("report") && (I = null, L = "");
	}
	function ne() {
		let e = new URLSearchParams({ view: r.value.round_id ? "round" : "current" });
		return r.value.round_id && e.set("round_id", X(r.value.round_id)), e;
	}
	function W(e = "") {
		return `/batches/${X(r.value.batch_id)}${e}`;
	}
	function G(e) {
		return e instanceof Error ? e.message : String(e);
	}
	function K(e) {
		let t = new Map(l.value.map((e) => [X(e.id), e]));
		if (Array.isArray(e)) for (let n of e) {
			let e = Z(n);
			t.set(X(e.id), e);
		}
		l.value = [...t.values()].sort((e, t) => Number(t.round_no) - Number(e.round_no));
	}
	let re = k(() => bn(a.value?.summary || a.value?.counts)), q = k(() => Z(a.value?.control)), J = k(() => q.value.revision ?? a.value?.control_revision), Y = k(() => ["ended", "completed"].includes(String(q.value.state || a.value?.control_state))), ie = k(() => !!(q.value.paused || a.value?.is_paused)), ae = k(() => f.value.length > 0), oe = k(() => s.value?.page?.has_more && s.value.page.next_cursor || null), se = k(() => i.value && r.value.view === "detail" && (!Y.value || !!m.value || !!q.value.pending)), ce = k(() => Object.hasOwn(en, yn(a.value)));
	function le(e) {
		return !a.value || x.value || E.value || Y.value || q.value.pending ? !0 : e === "pause" ? ie.value : e === "resume" ? !ie.value : Z(a.value.capabilities || Z(a.value.operation).capabilities)[e] === !1;
	}
	function ue(e = !1) {
		if (!i.value || r.value.view !== "detail") return Promise.resolve();
		let n = B();
		if (P && F === n) return e || (_.value = !0), P;
		let a = V("targets");
		_.value = !e || !s.value, e || (C.value = "");
		let o = (async () => {
			try {
				let e = ne();
				e.set("page_size", "50"), r.value.cursor && e.set("cursor", r.value.cursor), r.value.result_state && e.set("state[]", r.value.result_state);
				let n = await t.api.request(`${W("/targets")}?${e}`, { signal: a.controller.signal });
				if (H("targets", a)) {
					C.value = "";
					for (let e of n.items) xn(e);
					s.value = n;
				}
			} catch (e) {
				H("targets", a) && (C.value = G(e));
			} finally {
				H("targets", a) && (_.value = !1);
			}
		})();
		return P = o, F = n, o.finally(() => {
			P === o && (P = null, F = "");
		});
	}
	function de(e = !1, n = !e && !!c.value) {
		if (!i.value || r.value.view !== "detail" || !h.value || !ce.value) return Promise.resolve();
		let o = z();
		if (I && L === o) return n || (v.value = !0), I;
		let s = Y.value || Z(a.value?.selected_round).state === "completed", l = s && c.value?.phase === "completed" && c.value.summary_revision === a.value?.summary_revision && M === J.value;
		if (!e && (l || !s && (c.value || w.value) && t.now() - O < 1e4)) return Promise.resolve();
		let u = V("report"), d = J.value, f = a.value?.summary_revision;
		v.value = !n || !c.value;
		let p = !1, m, g;
		return m = (async () => {
			try {
				let e = await t.api.request(`${W("/report")}?${ne()}`, { signal: u.controller.signal });
				if (!H("report", u)) return;
				c.value = e, w.value = "", M = d, p = (Y.value || Z(a.value?.selected_round).state === "completed") && (f !== a.value?.summary_revision || d !== J.value);
			} catch (e) {
				H("report", u) && (w.value = G(e));
			} finally {
				H("report", u) && (v.value = !1, O = t.now());
			}
			p && (I === g && (I = null, L = ""), de(!1, !0));
		})(), g = m.finally(() => {
			I === g && (I = null, L = "");
		}), I = g, L = o, g;
	}
	function fe() {
		return !i.value || r.value.view !== "detail" || !ce.value ? Promise.resolve() : (h.value = !0, de(!!w.value));
	}
	function pe() {
		h.value = !1, U("report"), v.value = !1;
	}
	function me(e = !1) {
		if (D || !i.value || r.value.view !== "detail" || !r.value.batch_id) return Promise.resolve();
		let t = e || !a.value;
		if (N && ee === z()) return t && (g.value = !0), N;
		ee = z();
		let n = he(e).finally(() => {
			N === n && (N = null, ee = "");
		});
		return N = n, n;
	}
	async function he(e = !1) {
		if (D || !i.value || r.value.view !== "detail" || !r.value.batch_id) return;
		let n = e || !a.value, o = V("detail");
		g.value = n, e && (S.value = "");
		try {
			let n = await t.api.request(`${W()}?${ne()}`, { signal: o.controller.signal });
			if (!H("detail", o)) return;
			S.value = "";
			let r = a.value?.summary_revision;
			if (a.value = n, K(n.rounds_head), n.selected_round && K([n.selected_round]), A || (u.value = typeof n.rounds_next_cursor == "string" ? n.rounds_next_cursor : null), m.value) {
				let e = l.value.find((e) => e.id === m.value);
				if (e && e.state !== "preparing") {
					if (m.value = null, e.state === "failed") {
						let n = e.preparation_error_code;
						t.callbacks.notify(`重跑名单准备失败${n ? `（${n}）` : ""}。`);
					} else e.completion_reason === "cancelled_before_freeze" ? t.callbacks.notify("重跑准备已取消，当前结果归属不变。") : t.callbacks.notify("重跑名单已固定，可以切换查看新轮次。");
				}
			}
			de(e, !e && !!c.value), (e || !s.value || r !== n.summary_revision) && await ue(!e);
		} catch (e) {
			H("detail", o) && (S.value = G(e));
		} finally {
			H("detail", o) && (g.value = !1);
		}
	}
	async function ge() {
		if (!i.value || r.value.view !== "detail" || !u.value || b.value) return;
		let e = V("rounds");
		b.value = !0;
		try {
			let n = new URLSearchParams({
				page_size: "20",
				cursor: u.value
			}), r = await t.api.request(`${W("/rounds")}?${n}`, { signal: e.controller.signal });
			H("rounds", e) && (K(r.items), u.value = r.page.has_more && r.page.next_cursor || null, A = !0);
		} catch (t) {
			H("rounds", e) && (T.value = G(t));
		} finally {
			H("rounds", e) && (b.value = !1);
		}
	}
	function _e(e, n = !1) {
		n || (f.value = []), r.value = {
			...r.value,
			...e
		}, t.callbacks.updateNavigation(e);
	}
	async function ve() {
		oe.value && !_.value && (f.value.push(r.value.cursor || ""), _e({ cursor: oe.value }, !0));
	}
	async function ye() {
		ae.value && !_.value && _e({ cursor: f.value.pop() || "" }, !0);
	}
	async function be() {
		_e({ cursor: "" });
	}
	async function xe(e) {
		_e({
			result_state: e,
			cursor: ""
		});
	}
	async function Se(e) {
		_e({
			round_id: e === "current" ? "" : X(e),
			cursor: ""
		});
	}
	function Ce(e, t) {
		let n = new Set(d.value);
		t ? n.add(X(e)) : n.delete(e), d.value = n;
	}
	function we(e) {
		for (let t of s.value?.items || []) Ce(xn(t), e);
	}
	function Te() {
		d.value = /* @__PURE__ */ new Set();
	}
	function Ee(e) {
		return (e === "unsuccessful" ? Qr : [e]).reduce((e, t) => e + (re.value[t] || 0), 0);
	}
	function De() {
		E.value = null;
	}
	async function Oe(e) {
		if (!(x.value || D || !i.value || r.value.view !== "detail" || e.navigationKey !== B())) {
			x.value = !0, T.value = "", E.value = null;
			try {
				let n = await t.intents.submit(e.intentScope, e.path, e.body);
				if (t.callbacks.notify(e.kind === "retry" ? "重跑已受理，正在按固定时点的结果准备新轮次。" : "控制请求已受理，正在读取批次最新状态。"), D || e.navigationKey !== B()) return;
				e.kind === "retry" && (m.value = X(n.round_id || n.id), Te()), await me(!0);
			} catch (t) {
				if (!D && e.navigationKey === B()) {
					T.value = G(t);
					let e = Z(t).code;
					["control_revision_conflict", "control_revision_changed"].includes(String(e)) && await me(!0);
				}
			} finally {
				x.value = !1;
			}
		}
	}
	async function ke() {
		let e = E.value;
		e && await Oe(e);
	}
	async function Ae(e) {
		if (!a.value || x.value || E.value) return;
		let t = e === "selected";
		if (!t && e !== "unsuccessful" && !Qr.includes(e)) return;
		let n = t ? [...d.value] : [], i = t ? n.length : Ee(e);
		if (!i) return;
		let o = X(r.value.batch_id), s = r.value.round_id ? X(r.value.round_id) : null, c = {
			title: "确认重跑",
			description: `将在当前批次下新建一轮，重跑 ${i} 个账号；不会覆盖历史轮次。`,
			label: `重跑 ${i} 个`,
			count: i,
			scopeLabel: s ? "当前轮" : "当前结果",
			path: `/batches/${o}/rounds`,
			intentScope: `retry:${o}`,
			navigationKey: B(),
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
					states: e === "unsuccessful" ? [...Qr] : [e]
				},
				retry_mode: "automatic"
			}
		};
		i >= 10 || e === "unsuccessful" ? E.value = c : await Oe(c);
	}
	async function je(e) {
		if (![
			"pause",
			"resume",
			"cancel_not_started",
			"request_stop"
		].includes(e) || le(e)) return;
		let t = ["pause", "resume"].includes(e), n = e === "request_stop", i = X(r.value.batch_id), o = r.value.round_id ? X(r.value.round_id) : null, s = (n ? ["running", "waiting"] : [
			"pending_submit",
			"waiting_account",
			"queued",
			"waiting"
		]).reduce((e, t) => e + (re.value[t] || 0), 0), c = {
			title: n ? "停止正在执行" : "取消排队账号",
			description: n ? "已开始执行的账号会收到协作停止请求，正在收尾的步骤会完成，不会立即强制中断。" : "尚未开始的目标会取消；已开始账号链的必要步骤会继续收尾。",
			label: n ? "停止执行" : "取消排队",
			count: s,
			scopeLabel: !t && o ? "当前轮" : "整个批次",
			path: `/batches/${i}/control`,
			intentScope: `control:${i}:${e}`,
			navigationKey: B(),
			kind: "control",
			body: {
				action: e,
				expected_control_revision: q.value.revision ?? a.value?.control_revision,
				scope: !t && o ? {
					kind: "round",
					round_id: o
				} : { kind: "batch" }
			}
		};
		t ? await Oe(c) : E.value = c;
	}
	function Me(e) {
		if (!a.value) return;
		let n = Z(a.value.selection_summary).query || a.value.query_spec || Z(a.value.selection).query_spec;
		(e || n) && t.callbacks.copyBatch?.(n || {}, e ? {
			kind: "batch_targets",
			batch_id: X(r.value.batch_id),
			selection: { kind: "all" }
		} : null, yn(a.value));
	}
	function Ne(e) {
		i.value = e, e || (U("detail", "targets", "report", "rounds"), g.value = !1, _.value = !1, v.value = !1, b.value = !1, E.value = null);
	}
	return o(e, (e) => {
		JSON.stringify(e) !== JSON.stringify(r.value) && (f.value = [], r.value = { ...e });
	}, {
		deep: !0,
		flush: "sync"
	}), o(() => r.value.view, (e) => {
		e !== "detail" && (pe(), Ne(!1));
	}, { flush: "sync" }), o(() => [
		z(),
		te(),
		r.value.cursor || "",
		r.value.batch_id
	], (e, t) => {
		E.value = null, T.value = "", !t || e[0] !== t[0] ? (e[3] !== t?.[3] && (h.value = !1), U("detail", "targets", "report", "rounds"), a.value = null, s.value = null, c.value = null, l.value = [], u.value = null, A = !1, O = 0, M = void 0, S.value = "", w.value = "", C.value = "", g.value = !1, _.value = !1, v.value = !1, b.value = !1, Te(), f.value = [], m.value = null, me()) : (e[1] !== t[1] && (Te(), f.value = []), s.value = null, ue());
	}, {
		immediate: !0,
		flush: "sync"
	}), p(() => {
		D = !0, U("detail", "targets", "report", "rounds"), E.value = null;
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
		actionError: T,
		confirmation: E,
		counts: re,
		ended: Y,
		paused: ie,
		needsPolling: se,
		hasReport: ce,
		hasPrevious: ae,
		nextCursor: oe,
		controlDisabled: le,
		refresh: me,
		loadTargets: ue,
		openReport: fe,
		closeReport: pe,
		refreshReport: de,
		moreRounds: ge,
		next: ve,
		previous: ye,
		first: be,
		setFilter: xe,
		setRound: Se,
		toggleTarget: Ce,
		selectPage: we,
		clearSelection: Te,
		retryCount: Ee,
		retry: Ae,
		control: je,
		confirm: ke,
		cancelConfirmation: De,
		copyBatch: Me,
		setVisible: Ne
	};
}
// src/features/bulk/BulkBusinessStats.vue?vue&type=script&setup=true&lang.ts
var ei = {
	key: 0,
	class: "bulk-business-groups"
}, ti = { class: "bulk-business-heading" }, ni = { class: "bulk-business-metrics" }, ri = {
	key: 1,
	class: "bulk-report-empty"
}, ii = /* @__PURE__ */ n({
	__name: "BulkBusinessStats",
	props: {
		metrics: {},
		groups: {}
	},
	setup(e) {
		let t = e, n = k(() => t.groups ?? pn(t.metrics));
		return (e, t) => n.value.length ? (i(), L("div", ei, [(i(!0), L(_, null, c(n.value, (e) => (i(), L("section", {
			key: e.title,
			class: "bulk-business-group"
		}, [C("header", ti, [C("h4", null, x(e.title), 1), C("span", null, x(e.title === "国家查询项" ? "项" : "账号数"), 1)]), C("dl", ni, [(i(!0), L(_, null, c(e.items, (e) => (i(), L("div", { key: e.title }, [C("dt", null, x(e.title), 1), C("dd", null, x(P($)(e.value)), 1)]))), 128))])]))), 128))])) : (i(), L("p", ri, "暂无已确认的功能统计。"));
	}
}), ai = ["aria-label"], oi = { role: "status" }, si = {
	key: 1,
	class: "bulk-plan-report",
	"aria-labelledby": "bulkPlanReportTitle"
}, ci = { class: "bulk-report-header" }, li = { class: "bulk-report-heading-line" }, ui = { id: "bulkPlanReportTitle" }, di = { class: "bulk-report-updated" }, fi = {
	key: 0,
	class: "bulk-report-sync",
	role: "status"
}, pi = { class: "bulk-report-outcomes" }, mi = { class: "bulk-report-outcome-note" }, hi = { class: "bulk-report-execution" }, gi = { "aria-label": "账号执行耗时" }, _i = { class: "bulk-report-section-head" }, vi = { class: "bulk-report-durations" }, yi = { class: "is-average" }, bi = { class: "bulk-report-note" }, xi = {
	key: 0,
	"aria-label": "AT 检查与自动刷新"
}, Si = { class: "bulk-report-at-causes" }, Ci = { class: "bulk-report-at-results" }, wi = { class: "bulk-report-note" }, Ti = {
	key: 1,
	"aria-label": "功能统计"
}, Ei = {
	key: 1,
	class: "bulk-report-distributions"
}, Di = {
	class: "bulk-report-offers",
	"aria-label": "优惠结果"
}, Oi = { class: "bulk-report-offer-totals" }, ki = { class: "bulk-report-offer-list" }, Ai = { class: "bulk-report-offer-line" }, ji = {
	class: "bulk-report-rail",
	"aria-hidden": "true"
}, Mi = { class: "bulk-report-kind-list" }, Ni = {
	key: 0,
	class: "bulk-report-empty"
}, Pi = {
	class: "bulk-report-plans",
	"aria-label": "当前订阅套餐"
}, Fi = { class: "bulk-report-plan-list" }, Ii = {
	key: 0,
	class: "bulk-report-empty"
}, Li = {
	key: 2,
	class: "bulk-business-details"
}, Ri = /* @__PURE__ */ n({
	__name: "BulkReport",
	props: {
		report: {},
		formatDateTime: { type: Function }
	},
	setup(e) {
		let t = e, n = k(() => Object.hasOwn(en, String(t.report.operation_key))), r = k(() => Z(t.report.totals)), a = k(() => Z(t.report.duration)), o = k(() => Z(t.report.at_refresh)), s = k(() => Z(t.report.offers)), l = k(() => t.report.phase === "completed"), u = k(() => t.report.operation_key === "plan_check"), f = k(() => tn(t.report.plans).sort((e, t) => e.plan === "unknown" ? 1 : t.plan === "unknown" ? -1 : (Q(t.accounts) || 0) - (Q(e.accounts) || 0))), p = k(() => tn(s.value.by_plan).sort((e, t) => (Q(t.accounts) || 0) - (Q(e.accounts) || 0) || ln(e.plan).localeCompare(ln(t.plan)))), h = k(() => Math.max(0, ...f.value.map((e) => Q(e.accounts) || 0))), g = k(() => Math.max(0, ...p.value.map((e) => Q(e.accounts) || 0))), y = k(() => pn(t.report.business_summary)), b = [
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
		return (t, E) => n.value && e.report.population_ready === !1 ? (i(), L("section", {
			key: 0,
			class: "bulk-plan-report bulk-report-placeholder",
			"aria-label": P(nn)(e.report.operation_key) + "报告"
		}, [C("h3", null, x(P(nn)(e.report.operation_key)) + "报告", 1), C("p", oi, x(P(an)(e.report)) + " · " + x(e.report.phase === "preparing" ? "账号名单准备中，固定后生成报告。" : "该轮名单未固定，无法生成账号统计。"), 1)], 8, ai)) : n.value ? (i(), L("section", si, [
			C("header", ci, [C("div", null, [C("div", li, [C("h3", ui, x(P(nn)(e.report.operation_key)) + x(l.value ? "完成报告" : "实时报告"), 1), C("span", { class: O(["bulk-report-phase", { "is-completed": l.value }]) }, x(l.value ? "已完成" : e.report.phase === "preparing" ? "名单准备中" : "统计更新中"), 3)]), C("p", null, x(P(an)(e.report)) + " · " + x(P($)(r.value.accounts)) + " 个账号", 1)]), C("span", di, "更新于 " + x(e.formatDateTime(e.report.generated_at)), 1)]),
			P(Z)(e.report.projection).state && P(Z)(e.report.projection).state !== "current" ? (i(), L("p", fi, x(P(Z)(e.report.projection).state === "failed" ? "结果汇总暂时失败，以下统计尚未收齐，请稍后刷新。" : "执行结果正在汇总，以下统计尚未收齐。"), 1)) : m("", !0),
			C("dl", pi, [(i(), L(_, null, c(b, ([e, t, n]) => C("div", {
				key: t,
				class: O(["bulk-report-metric", n])
			}, [C("dt", null, x(e), 1), C("dd", null, [R(x(P($)(r.value[t])), 1), E[0] ||= C("span", null, "个", -1)])], 2)), 64))]),
			C("div", mi, [
				C("span", null, "已结束 " + x(P($)(r.value.completed)) + " / " + x(P($)(r.value.accounts)) + " 个", 1),
				C("span", null, "未执行 " + x(P($)(r.value.not_executed)) + " 个", 1),
				C("span", null, "已取消 " + x(P($)(r.value.cancelled)) + " 个", 1)
			]),
			C("div", hi, [C("section", gi, [
				C("div", _i, [E[1] ||= C("h4", null, "账号执行耗时", -1), C("span", null, "已结束样本 " + x(P($)(a.value.sample_count)) + " 个", 1)]),
				C("dl", vi, [
					C("div", yi, [E[2] ||= C("dt", null, "平均耗时", -1), C("dd", null, x(P(rn)(a.value.avg_seconds)), 1)]),
					C("div", null, [E[3] ||= C("dt", null, "最快", -1), C("dd", null, x(P(rn)(a.value.min_seconds)), 1)]),
					C("div", null, [E[4] ||= C("dt", null, "最慢", -1), C("dd", null, x(P(rn)(a.value.max_seconds)), 1)])
				]),
				C("p", bi, [R(" 从账号开始执行到结束，" + x(u.value ? "含自动刷新及链内等待" : "含链内等待") + "，不含开始前排队。", 1), (P(Q)(a.value.missing_count) || 0) > 0 ? (i(), L(_, { key: 0 }, [R(x(P($)(a.value.missing_count)) + " 个已结束账号缺少有效耗时，未计入均值。", 1)], 64)) : P(Q)(a.value.sample_count) === 0 ? (i(), L(_, { key: 1 }, [R(" 暂无有效耗时样本。")], 64)) : m("", !0)])
			]), u.value ? (i(), L("section", xi, [
				E[8] ||= C("div", { class: "bulk-report-section-head" }, [C("h4", null, "AT 检查与自动刷新"), C("span", null, "按账号去重")], -1),
				C("dl", Si, [(i(), L(_, null, c(S, ([e, t]) => C("div", {
					key: t,
					class: "bulk-report-minor"
				}, [C("dt", null, x(e), 1), C("dd", null, [R(x(P($)(o.value[t])), 1), E[5] ||= C("span", null, "个", -1)])])), 64))]),
				C("dl", Ci, [(i(), L(_, null, c(w, ([e, t, n]) => C("div", {
					key: t,
					class: O(["bulk-report-minor", n])
				}, [C("dt", null, x(e), 1), C("dd", null, [R(x(P($)(o.value[t])), 1), E[6] ||= C("span", null, "个", -1)])], 2)), 64))]),
				C("p", wi, [
					P(Q)(o.value.not_needed_accounts) === null ? m("", !0) : (i(), L(_, { key: 0 }, [R("未触发刷新 " + x(P($)(o.value.not_needed_accounts)) + " 个 · ", 1)], 64)),
					R("刷新状态待确认 " + x(P($)(o.value.unknown_accounts)) + " 个", 1),
					P(Q)(o.value.not_executed_accounts) === null ? m("", !0) : (i(), L(_, { key: 1 }, [R(" · 未开始执行 " + x(P($)(o.value.not_executed_accounts)) + " 个", 1)], 64)),
					E[7] ||= R("。待确认含执行中尚无结果及历史证据缺失；触发原因可能重叠，远端拒绝不等于本地过期。 ", -1)
				])
			])) : (i(), L("section", Ti, [E[9] ||= C("div", { class: "bulk-report-section-head" }, [C("h4", null, "功能统计"), C("span", null, "当前查看范围")], -1), d(ii, { groups: y.value }, null, 8, ["groups"])]))]),
			u.value ? (i(), L("div", Ei, [C("section", Di, [
				E[13] ||= C("div", { class: "bulk-report-section-head" }, [C("div", null, [C("h4", null, "优惠结果"), C("p", null, "统计本次查到的可用优惠，按账号去重")])], -1),
				C("dl", Oi, [(i(), L(_, null, c(T, ([e, t, n]) => C("div", {
					key: t,
					class: O(["bulk-report-metric", { "is-accent": t === "with_offer_accounts" }])
				}, [
					C("dt", null, x(e), 1),
					C("dd", null, [R(x(P($)(s.value[t])), 1), E[10] ||= C("span", null, "个", -1)]),
					C("small", null, x(n), 1)
				], 2)), 64))]),
				C("div", ki, [(i(!0), L(_, null, c(p.value, (e) => (i(), L("div", {
					key: String(e.plan),
					class: "bulk-report-offer-row"
				}, [
					C("div", Ai, [C("strong", null, x(P(ln)(e.plan)), 1), C("span", null, [C("b", null, x(P($)(e.accounts)), 1), E[11] ||= R(" 个账号", -1)])]),
					C("span", ji, [C("span", { style: v({ width: P(dn)(e.accounts, g.value) }) }, null, 4)]),
					C("dl", Mi, [(i(!0), L(_, null, c(P(tn)(e.kinds), (e) => (i(), L("div", { key: String(e.kind) }, [C("dt", null, x(P(un)(e.kind)), 1), C("dd", null, [R(x(P($)(e.accounts)), 1), E[12] ||= C("span", null, "个", -1)])]))), 128))])
				]))), 128)), p.value.length ? m("", !0) : (i(), L("p", Ni, x(P(Q)(s.value.with_offer_accounts) === 0 ? "本次尚未查到可用优惠。" : "暂无优惠套餐明细。"), 1))]),
				E[14] ||= C("p", { class: "bulk-report-note" }, "同一账号可符合多个套餐或优惠，分项数量可能重叠。", -1)
			]), C("section", Pi, [
				E[16] ||= C("div", { class: "bulk-report-section-head" }, [C("div", null, [C("h4", null, "当前订阅套餐"), C("p", null, "本次查询确认的套餐状态")])], -1),
				C("dl", Fi, [(i(!0), L(_, null, c(f.value, (e) => (i(), L("div", {
					key: String(e.plan),
					class: O({ "is-unknown": e.plan === "unknown" })
				}, [C("dt", null, x(P(ln)(e.plan)), 1), C("dd", null, [C("span", null, [R(x(P($)(e.accounts)), 1), E[15] ||= C("small", null, "个", -1)]), C("span", {
					class: O(["bulk-report-rail", { "is-muted": e.plan === "unknown" }]),
					"aria-hidden": "true"
				}, [C("span", { style: v({ width: P(dn)(e.accounts, h.value) }) }, null, 4)], 2)])], 2))), 128)), f.value.length ? m("", !0) : (i(), L("div", Ii, "暂无套餐结果。"))]),
				E[17] ||= C("p", { class: "bulk-report-note" }, "“尚未确认”包含待完成、失败或缺少套餐记录的账号。", -1)
			])])) : m("", !0),
			u.value && y.value.length ? (i(), L("details", Li, [E[18] ||= C("summary", null, [R("更多查询统计"), C("span", null, "展开查看")], -1), d(ii, { groups: y.value }, null, 8, ["groups"])])) : m("", !0)
		])) : m("", !0);
	}
}), zi = ["aria-label"], Bi = {
	key: 0,
	role: "status"
}, Vi = {
	key: 2,
	class: "bulk-report-load-error"
}, Hi = {
	class: "bulk-error",
	role: "alert"
}, Ui = ["disabled"], Wi = /* @__PURE__ */ n({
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
		return (t, a) => n.value ? (i(), L(_, { key: 0 }, [e.report && e.report.operation_key === e.operationKey ? (i(), S(Ri, {
			key: 0,
			report: e.report,
			"format-date-time": e.formatDateTime
		}, null, 8, ["report", "format-date-time"])) : (i(), L("section", {
			key: 1,
			class: "bulk-plan-report bulk-report-placeholder",
			"aria-label": r.value
		}, [C("h3", null, x(r.value), 1), e.error ? m("", !0) : (i(), L("p", Bi, "正在汇总本次执行结果…"))], 8, zi)), e.error ? (i(), L("div", Vi, [C("p", Hi, x(e.error), 1), C("button", {
			type: "button",
			class: "jobs-tb-btn",
			"data-bulk-action": "report-refresh",
			disabled: e.loading,
			onClick: a[0] ||= D((t) => e.onRetry(), ["stop"])
		}, " 重新读取报告 ", 8, Ui)])) : m("", !0)], 64)) : m("", !0);
	}
}), Gi = ["aria-busy"], Ki = {
	key: 0,
	class: "ui-list-feedback is-error bulk-error",
	role: "alert"
}, qi = {
	class: "ui-table-scroll bulk-target-scroll",
	role: "region",
	"aria-label": "账号明细内容",
	tabindex: "0"
}, Ji = { class: "ui-table ui-table--sticky-end bulk-table bulk-target-table" }, Yi = { class: "ui-col-check" }, Xi = [
	"disabled",
	"checked",
	"indeterminate"
], Zi = { class: "bulk-target-filter" }, Qi = ["checked"], $i = [
	"value",
	"checked",
	"onChange"
], ea = ["data-bulk-row-target"], ta = {
	class: "ui-col-check bulk-target-check",
	"data-label": "选择"
}, na = [
	"data-bulk-target",
	"aria-label",
	"checked",
	"onChange"
], ra = {
	class: "bulk-target-id",
	"data-label": "ID"
}, ia = ["aria-label", "onClick"], aa = {
	class: "bulk-target-account",
	"data-label": "账号"
}, oa = ["title", "onClick"], sa = {
	class: "bulk-target-state",
	"data-label": "结果 / 阶段"
}, ca = { class: "bulk-target-status-line" }, la = ["onClick"], ua = {
	class: "bulk-target-summary",
	"data-label": "结果摘要"
}, da = [
	"title",
	"aria-label",
	"onClick"
], fa = {
	class: "bulk-target-reason",
	"data-label": "错误分类"
}, pa = ["title", "onClick"], ma = {
	class: "bulk-target-actions",
	"data-label": "操作"
}, ha = { class: "bulk-target-action-line" }, ga = ["onClick"], _a = { key: 1 }, va = ["onClick"], ya = {
	key: 0,
	class: "bulk-vue-result-details"
}, ba = /* @__PURE__ */ n({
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
		let r = e, s = n, u = y(null), f = j(r.items), p = k(() => f.value.map(wn)), h = k(() => p.value.filter((e) => r.selected.has(e.id)).length), g = y(!1), v = k(() => [.../* @__PURE__ */ new Set([...r.resultStates, ...r.resultState ? [r.resultState] : []])]);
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
		function ee(e) {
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
			D.value = !1, g.value = !1;
		}
		function I(e) {
			return e.target.checked;
		}
		function z(e, t = null) {
			r.openTask(e, t);
		}
		return t({ close: F }), (t, n) => (i(), L(_, null, [C("div", {
			ref_key: "host",
			ref: u,
			class: "bulk-targets",
			"aria-busy": e.loading
		}, [e.error ? (i(), L("div", Ki, [R(x(e.error) + " ", 1), C("button", {
			type: "button",
			class: "ui-link",
			onClick: n[0] ||= (e) => s("retry")
		}, "重试读取明细")])) : m("", !0), C("div", qi, [C("table", Ji, [C("thead", null, [C("tr", null, [
			C("th", Yi, [C("input", {
				type: "checkbox",
				"data-select-page": "",
				"aria-label": "选择当前页目标",
				disabled: !p.value.length,
				checked: p.value.length > 0 && h.value === p.value.length,
				indeterminate: h.value > 0 && h.value < p.value.length,
				onChange: n[1] ||= (e) => s("selectPage", I(e))
			}, null, 40, Xi)]),
			n[8] ||= C("th", null, "ID", -1),
			n[9] ||= C("th", null, "账号", -1),
			C("th", null, [e.resultStates.length ? (i(), S(q, {
				key: 0,
				label: "结果状态",
				"trigger-label": "结果 / 阶段",
				active: !!e.resultState,
				summary: P(vn)(e.resultState),
				open: g.value,
				"onUpdate:open": n[3] ||= (e) => g.value = e
			}, {
				default: a(() => [C("fieldset", Zi, [
					n[7] ||= C("legend", { class: "ui-sr-only" }, "结果状态", -1),
					C("label", null, [
						C("input", {
							type: "radio",
							name: "bulk-target-state",
							value: "",
							checked: !e.resultState,
							onChange: n[2] ||= (e) => b("")
						}, null, 40, Qi),
						n[6] ||= C("span", null, "全部", -1),
						C("strong", null, x(P($)(e.resultTotal)), 1)
					]),
					(i(!0), L(_, null, c(v.value, (t) => (i(), L("label", { key: t }, [
						C("input", {
							type: "radio",
							name: "bulk-target-state",
							value: t,
							checked: e.resultState === t,
							onChange: (e) => b(t)
						}, null, 40, $i),
						C("span", null, x(P(vn)(t)), 1),
						C("strong", null, x(e.resultCounts[t] || 0), 1)
					]))), 128))
				])]),
				_: 1
			}, 8, [
				"active",
				"summary",
				"open"
			])) : (i(), L(_, { key: 1 }, [R("结果 / 阶段")], 64))]),
			n[10] ||= C("th", null, "结果摘要", -1),
			n[11] ||= C("th", null, "错误分类", -1),
			n[12] ||= C("th", null, "操作", -1)
		])]), C("tbody", null, [(i(!0), L(_, null, c(p.value, (t) => (i(), L("tr", {
			key: t.id,
			"data-bulk-row-target": t.id
		}, [
			C("td", ta, [C("input", {
				type: "checkbox",
				"data-bulk-target": t.id,
				"aria-label": "选择账号 " + t.account,
				checked: e.selected.has(t.id),
				onChange: (e) => s("toggle", t.id, I(e))
			}, null, 40, na)]),
			C("td", ra, [C("button", {
				type: "button",
				class: "bulk-cell-detail",
				"aria-label": "查看完整账号 ID：" + t.accountId,
				onClick: (e) => N(t, e)
			}, "#" + x(t.accountId), 9, ia)]),
			C("td", aa, [C("button", {
				type: "button",
				class: "bulk-cell-detail",
				title: t.account,
				onClick: (e) => N(t, e)
			}, x(t.account), 9, oa)]),
			C("td", sa, [C("div", ca, [C("span", { class: O(["ui-badge bulk-badge", `ui-badge--${P(_n)(t.stateKey)}`]) }, x(t.state), 3), t.stage && !["—", "-"].includes(t.stage) ? (i(), L("button", {
				key: 0,
				type: "button",
				class: "bulk-cell-detail bulk-target-stage",
				onClick: (e) => N(t, e)
			}, x(t.stage), 9, la)) : m("", !0)])]),
			C("td", ua, [d(K, {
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
				}, x(t.summaryShort), 9, da)]),
				_: 2
			}, 1032, ["text", "title"])]),
			C("td", fa, [t.reason ? (i(), S(K, {
				key: 0,
				text: t.reasonShort,
				title: t.reason
			}, {
				default: a(() => [C("button", {
					type: "button",
					class: "bulk-cell-detail",
					title: t.reason,
					onClick: (e) => N(t, e)
				}, x(t.reasonShort), 9, pa)]),
				_: 2
			}, 1032, ["text", "title"])) : (i(), L(_, { key: 1 }, [R("—")], 64))]),
			C("td", ma, [C("div", ha, [t.taskId ? (i(), L("button", {
				key: 0,
				type: "button",
				class: "ui-link",
				"data-owned-task": "",
				onClick: (e) => z(t.taskId, t.runId)
			}, "查看执行", 8, ga)) : (i(), L("span", _a, "尚未创建执行")), t.blockerTaskId ? (i(), L("button", {
				key: 2,
				type: "button",
				class: "ui-link",
				"data-blocker-task": "",
				title: "查看占用任务（其他执行）",
				onClick: (e) => z(t.blockerTaskId)
			}, "查看占用", 8, va)) : m("", !0)])])
		], 8, ea))), 128)), p.value.length ? m("", !0) : (i(), S(se, {
			key: 0,
			colspan: 7,
			loading: e.loading,
			"loading-title": "正在读取账号明细…",
			title: "当前条件下没有目标",
			text: "更改结果筛选不会改变本批固定名单。"
		}, null, 8, ["loading"]))])])])], 8, Gi), d(P(ve), {
			open: D.value,
			"onUpdate:open": n[5] ||= (e) => D.value = e
		}, {
			default: a(() => [d(P(je), null, {
				default: a(() => [d(P(Ae), { class: "bulk-vue-overlay" }), d(P(De), {
					class: "bulk-vue-dialog",
					onEscapeKeyDown: n[4] ||= (e) => {
						e.preventDefault(), F();
					},
					onCloseAutoFocus: ee
				}, {
					default: a(() => [
						d(P(Me), null, {
							default: a(() => [...n[13] ||= [R("账号执行详情", -1)]]),
							_: 1
						}),
						d(P(Oe), null, {
							default: a(() => [R(x(A.value?.account) + " · 账号 #" + x(A.value?.accountId), 1)]),
							_: 1
						}),
						A.value ? (i(), L("dl", ya, [
							n[16] ||= C("dt", null, "结果 / 阶段", -1),
							C("dd", null, x(A.value.state) + " · " + x(A.value.stage || "—"), 1),
							n[17] ||= C("dt", null, "结果摘要", -1),
							C("dd", null, x(A.value.summary), 1),
							A.value.capabilities ? (i(), L(_, { key: 0 }, [n[14] ||= C("dt", null, "能力结果", -1), C("dd", null, x(A.value.capabilities), 1)], 64)) : m("", !0),
							n[18] ||= C("dt", null, "错误分类 / 错误码", -1),
							C("dd", null, x(A.value.reasonContent || "—"), 1),
							n[19] ||= C("dt", null, "所属执行", -1),
							C("dd", null, x(A.value.taskId ? "任务 #" + A.value.taskId : "尚未创建执行") + x(A.value.runId ? " · 运行 #" + A.value.runId : ""), 1),
							A.value.blockerTaskId ? (i(), L(_, { key: 1 }, [n[15] ||= C("dt", null, "占用任务（其他执行）", -1), C("dd", null, "#" + x(A.value.blockerTaskId), 1)], 64)) : m("", !0)
						])) : m("", !0),
						d(P(ye), {
							class: "jobs-tb-btn",
							"data-close-detail": ""
						}, {
							default: a(() => [...n[20] ||= [R("关闭", -1)]]),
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
}), xa = ["aria-busy"], Sa = {
	key: 0,
	class: "bulk-error",
	role: "alert"
}, Ca = {
	key: 1,
	class: "bulk-card bulk-overview"
}, wa = { class: "bulk-detail-toolbar" }, Ta = { class: "bulk-detail-meta" }, Ea = { class: "bulk-settings bulk-detail-settings" }, Da = {
	key: 0,
	class: "bulk-projection-note"
}, Oa = { class: "bulk-actions" }, ka = { class: "bulk-round-picker" }, Aa = ["value"], ja = ["value"], Ma = ["value"], Na = ["disabled"], Pa = ["disabled"], Fa = { class: "bulk-control-strip" }, Ia = { class: "bulk-control-copy" }, La = { class: "bulk-view-note" }, Ra = { key: 0 }, za = { key: 1 }, Ba = { key: 2 }, Va = { key: 3 }, Ha = {
	key: 0,
	class: "bulk-view-note"
}, Ua = {
	class: "bulk-actions",
	role: "group",
	"aria-label": "运行控制"
}, Wa = [
	"data-bulk-action",
	"disabled",
	"onClick"
], Ga = { class: "bulk-summary-grid" }, Ka = { class: "bulk-summary-item" }, qa = { class: "bulk-summary-item" }, Ja = { class: "bulk-summary-item is-success" }, Ya = { class: "bulk-summary-item is-warning" }, Xa = { class: "bulk-card bulk-results-card" }, Za = { class: "bulk-results-heading" }, Qa = ["disabled"], $a = { class: "bulk-retry-toolbar" }, eo = ["value"], to = ["disabled"], no = ["disabled"], ro = {
	key: 0,
	class: "bulk-error",
	role: "alert"
}, io = {
	key: 1,
	class: "bulk-notice",
	role: "status"
}, ao = {
	class: "bulk-target-count-row",
	"data-bulk-target-count-row": ""
}, oo = {
	class: "bulk-target-count",
	role: "status"
}, so = { class: "bulk-report-dialog-heading" }, co = { id: "bulkReportDialogTitle" }, lo = { id: "bulkReportDialogDescription" }, uo = { class: "bulk-actions" }, fo = ["disabled"], po = ["aria-busy"], mo = { class: "bulk-vue-dialog-actions" }, ho = /*#__PURE__*/ F(/* @__PURE__ */ n({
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
		let l = e, u = r, f = $r(() => l.navigation, l.deps, l.visible ?? l.navigation.view === "detail"), { navigation: p, detail: g, targets: v, report: w, reportOpen: T, rounds: E, roundsCursor: A, selected: j, pendingRound: M, loading: N, targetsLoading: ee, reportLoading: F, roundsLoading: I, writing: z, error: te, targetError: B, reportError: V, actionError: H, confirmation: U, counts: ne, ended: W, paused: G, hasReport: K, hasPrevious: re, nextCursor: q } = f, Y = k(() => g.value?.name || g.value?.title || "批次详情"), ie = y(null), ae = y(), oe = y("failed"), se = y(l.visible ?? l.navigation.view === "detail"), ce = k(() => T.value && se.value && p.value.view === "detail");
		he(ae, () => ce.value, () => se.value && p.value.view === "detail");
		let le = k(() => [
			"success",
			"partial_success",
			"failed",
			"not_executed",
			"cancelled"
		].reduce((e, t) => e + (ne.value[t] || 0), 0)), ue = k(() => [
			"pending_submit",
			"waiting_account",
			"queued",
			"running",
			"waiting"
		].reduce((e, t) => e + (ne.value[t] || 0), 0)), de = k(() => E.value.find((e) => e.id === p.value.round_id)), fe = k(() => !!(Z(g.value?.selection_summary).query || g.value?.query_spec || Z(g.value?.selection).query_spec)), pe = [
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
		], me = k(() => p.value.result_state ? [{
			key: "result_state",
			label: `结果状态：${vn(p.value.result_state)}`,
			title: `结果状态：${vn(p.value.result_state)}`,
			removeLabel: "清除结果状态筛选"
		}] : []), ge = [
			["failed", "失败"],
			["partial_success", "部分成功"],
			["not_executed", "未执行"],
			["cancelled", "已取消"],
			["unsuccessful", "全部未成功"]
		], _e = [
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
		], ve = null;
		function ye(e) {
			ve = e.currentTarget;
		}
		async function be(e, t) {
			ye(t), await f.retry(e);
		}
		async function xe(e, t) {
			ye(t), await f.control(e);
		}
		function Se(e) {
			e.preventDefault();
			let n = ve;
			ve = null, t(() => {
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
		function Ce() {
			return f.openReport();
		}
		async function we() {
			f.closeReport(), await t(), u("reportClose");
		}
		function Te(e) {
			let t = ae.value;
			if (!t || e.target !== t) return;
			let n = t.getBoundingClientRect();
			(e.clientX < n.left || e.clientX > n.right || e.clientY < n.top || e.clientY > n.bottom) && we();
		}
		function Ee(e) {
			se.value = e, f.setVisible(e), e || (ie.value?.close(), ve = null);
		}
		return o(() => l.visible, (e) => {
			e !== void 0 && Ee(e);
		}, { flush: "sync" }), o(() => [
			p.value.batch_id,
			p.value.round_id,
			p.value.result_state,
			p.value.view
		], () => {
			ie.value?.close(), ve = null;
		}), n({
			batchName: Y,
			error: te,
			refresh: f.refresh,
			showReport: Ce,
			setVisible: Ee,
			needsRefresh: f.needsPolling
		}), (t, n) => (i(), L("div", {
			class: "bulk-detail-owner",
			"aria-busy": P(N)
		}, [
			P(te) ? (i(), L("p", Sa, [R(x(P(te)) + " ", 1), C("button", {
				type: "button",
				class: "bulk-link",
				onClick: n[0] ||= (e) => P(f).refresh(!0)
			}, "重试读取批次")])) : m("", !0),
			P(g) ? (i(), L("section", Ca, [
				C("div", wa, [C("div", Ta, [
					C("span", { class: O(["ui-badge bulk-badge", `ui-badge--${P(_n)(P(G) ? "paused" : P(Z)(P(g).control).state || P(g).control_state || P(g).state)}`]) }, x(P(vn)(P(G) ? "paused" : P(Z)(P(g).control).state || P(g).control_state || P(g).state)), 3),
					C("span", null, x(P(nn)(P(yn)(P(g)))), 1),
					C("span", null, "创建于 " + x(e.deps.callbacks.formatDateTime(P(g).created_at)), 1),
					C("details", Ea, [n[17] ||= C("summary", null, "范围与设置", -1), C("dl", null, [
						n[14] ||= C("dt", null, "名单生成", -1),
						C("dd", null, x(e.deps.callbacks.formatDateTime(P(Z)(P(g).selection_summary).selection_at || P(g).selection_at)), 1),
						n[15] ||= C("dt", null, "配置版本", -1),
						C("dd", null, x(P(Z)(P(g).effective_settings).config_revision || P(g).config_revision || "—"), 1),
						n[16] ||= C("dt", null, "结果更新", -1),
						C("dd", null, x(e.deps.callbacks.formatDateTime(P(g).projected_at)), 1)
					])]),
					P(Z)(P(g).projection).state && P(Z)(P(g).projection).state !== "current" ? (i(), L("span", Da, "汇总同步中")) : m("", !0)
				]), C("div", Oa, [
					C("label", ka, [n[19] ||= C("span", { class: "bulk-sr-only" }, "结果视图", -1), C("select", {
						value: P(p).round_id || "current",
						"aria-label": "结果视图",
						onChange: n[1] ||= (e) => P(f).setRound(e.target.value)
					}, [
						n[18] ||= C("option", { value: "current" }, "当前结果", -1),
						(i(!0), L(_, null, c(P(E), (e) => (i(), L("option", {
							key: String(e.id),
							value: String(e.id)
						}, x(Number(e.round_no) === 1 ? "首轮" : "重跑 " + (Number(e.round_no) - 1)) + " · " + x(P(vn)(e.state)) + " · " + x(e.target_count == null ? "准备中" : P($)(e.target_count) + " 个"), 9, ja))), 128)),
						P(p).round_id && !de.value ? (i(), L("option", {
							key: 0,
							value: P(p).round_id
						}, "所选轮次 #" + x(P(p).round_id), 9, Ma)) : m("", !0)
					], 40, Aa)]),
					C("button", {
						type: "button",
						class: "jobs-tb-btn",
						"data-bulk-action": "more-rounds",
						disabled: !P(A) || P(I),
						onClick: n[2] ||= (...e) => P(f).moreRounds && P(f).moreRounds(...e)
					}, "更多轮次", 8, Na),
					P(K) ? (i(), L("button", {
						key: 0,
						type: "button",
						class: "jobs-tb-btn",
						"data-bulk-action": "view-report",
						onClick: Ce
					}, "查看报告")) : m("", !0),
					C("button", {
						type: "button",
						class: "jobs-tb-btn",
						"data-bulk-action": "copy-targets",
						onClick: n[3] ||= (e) => P(f).copyBatch(!0)
					}, "同一名单再次执行"),
					C("button", {
						type: "button",
						class: "jobs-tb-btn",
						"data-bulk-action": "copy-query",
						disabled: !fe.value,
						onClick: n[4] ||= (e) => P(f).copyBatch(!1)
					}, "复制条件新建", 8, Pa)
				])]),
				C("div", Fa, [C("div", Ia, [C("p", La, [
					C("strong", null, "已结束 " + x(P($)(le.value)) + " / " + x(P($)(P(g).target_count)) + " 个", 1),
					!P(W) && !P(G) ? (i(), L("span", Ra, x(P($)(ue.value)) + " 个进行中", 1)) : m("", !0),
					de.value?.completion_reason === "cancelled_before_freeze" ? (i(), L("span", za, "本轮在名单生成前取消，当前结果未改变。")) : P(p).round_id ? (i(), L("span", Ba, "仅展示该轮名单及执行结果。")) : (i(), L("span", Va, "每个账号保留最近一轮结果"))
				]), P(G) && !P(W) ? (i(), L("p", Ha, "未开始的账号等待继续，已开始的账号继续收尾。")) : m("", !0)]), C("div", Ua, [(i(), L(_, null, c(_e, ([e, t, n]) => C("button", {
					key: e,
					type: "button",
					class: O(["jobs-tb-btn", { "jobs-tb-btn--danger": ["cancel", "stop"].includes(n) }]),
					"data-bulk-action": n,
					disabled: P(f).controlDisabled(e),
					onClick: (t) => xe(e, t)
				}, x(t), 11, Wa)), 64))])]),
				C("div", Ga, [
					C("div", Ka, [n[20] ||= C("span", null, "账号总数", -1), C("strong", null, x(P($)(P(g).target_count)), 1)]),
					C("div", qa, [n[21] ||= C("span", null, "进行中", -1), C("strong", null, x(ue.value), 1)]),
					C("div", Ja, [n[22] ||= C("span", null, "成功", -1), C("strong", null, x(P(ne).success || 0), 1)]),
					C("div", Ya, [n[23] ||= C("span", null, "未成功", -1), C("strong", null, x(P(f).retryCount("unsuccessful")), 1)])
				]),
				d(ii, { metrics: P(g).business_summary || P(g).metrics }, null, 8, ["metrics"])
			])) : m("", !0),
			C("section", Xa, [
				C("div", Za, [C("h3", null, [
					n[24] ||= R("账号明细 ", -1),
					C("span", null, x(P(j).size ? "已选 " + P(j).size + " 个（可跨页）" : ""), 1),
					C("button", {
						type: "button",
						class: "bulk-link",
						disabled: !P(j).size,
						onClick: n[5] ||= (...e) => P(f).clearSelection && P(f).clearSelection(...e)
					}, "清空选择", 8, Qa)
				]), C("div", $a, [
					s(C("select", {
						"onUpdate:modelValue": n[6] ||= (e) => oe.value = e,
						"aria-label": "重跑范围"
					}, [(i(), L(_, null, c(ge, ([e, t]) => C("option", {
						key: e,
						value: e
					}, x(t), 9, eo)), 64))], 512), [[h, oe.value]]),
					C("button", {
						type: "button",
						class: "jobs-tb-btn jobs-tb-btn--primary",
						"data-bulk-action": "retry",
						disabled: P(z) || !!P(U) || !P(f).retryCount(oe.value),
						onClick: n[7] ||= (e) => be(oe.value, e)
					}, "重跑" + x(ge.find((e) => e[0] === oe.value)?.[1]) + " (" + x(P(f).retryCount(oe.value)) + ")", 9, to),
					C("button", {
						type: "button",
						class: "jobs-tb-btn",
						"data-bulk-action": "retry-selected",
						disabled: P(z) || !!P(U) || !P(j).size,
						onClick: n[8] ||= (e) => be("selected", e)
					}, "重跑勾选" + x(P(j).size ? " (" + P(j).size + ")" : ""), 9, no)
				])]),
				P(H) ? (i(), L("p", ro, x(P(H)), 1)) : m("", !0),
				P(M) ? (i(), L("p", io, "重跑已受理，正在准备新轮次 #" + x(P(M)) + "。", 1)) : m("", !0),
				C("div", ao, [C("span", oo, "共 " + x(P($)(P(g)?.target_count)) + " 个账号 · 当前页 " + x(P(v)?.items.length || 0) + " 个", 1), d(J, {
					items: me.value,
					onRemove: n[9] ||= (e) => P(f).setFilter("")
				}, null, 8, ["items"])]),
				d(ba, {
					ref_key: "targetTable",
					ref: ie,
					scope: [
						P(p).batch_id,
						P(p).round_id,
						P(p).result_state,
						P(p).cursor
					].join(":"),
					items: P(v)?.items || [],
					selected: P(j),
					loading: P(ee) || P(N) && !P(g),
					error: P(B),
					"result-state": P(p).result_state || "",
					"result-counts": P(ne),
					"result-total": P(g)?.target_count,
					"result-states": pe,
					"open-task": e.deps.callbacks.openTask,
					onFilter: P(f).setFilter,
					onToggle: P(f).toggleTarget,
					onSelectPage: P(f).selectPage,
					onRetry: P(f).loadTargets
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
					"has-previous": P(re),
					"next-cursor": P(q),
					"item-count": P(v)?.items.length || 0,
					"has-cursor": !!P(p).cursor,
					busy: P(ee),
					label: "账号明细分页",
					onNext: P(f).next,
					onPrevious: P(f).previous,
					onFirst: P(f).first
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
				ref: ae,
				class: "bulk-page bulk-report-dialog",
				"data-bulk-report-dialog": "",
				"aria-labelledby": "bulkReportDialogTitle",
				"aria-describedby": "bulkReportDialogDescription",
				onCancel: D(we, ["prevent"]),
				onClick: Te
			}, [C("header", so, [C("div", null, [C("h2", co, x(P(nn)(P(yn)(P(g)))) + "报告", 1), C("p", lo, x(Y.value) + " · 批次 #" + x(P(p).batch_id) + " · " + x(P(p).round_id ? "所选轮次" : "当前结果"), 1)]), C("div", uo, [C("button", {
				type: "button",
				class: "jobs-tb-btn",
				"data-bulk-report-close": "",
				"aria-label": "关闭批次报告",
				onClick: we
			}, [...n[25] ||= [R("关闭 ", -1), C("span", { "aria-hidden": "true" }, "×", -1)]]), C("button", {
				type: "button",
				class: "jobs-tb-btn",
				disabled: P(F),
				"data-bulk-action": "report-refresh",
				onClick: n[10] ||= (e) => P(f).refreshReport(!0)
			}, "刷新报告", 8, fo)])]), P(T) ? (i(), L("section", {
				key: 0,
				"data-bulk-plan-report": "",
				class: "bulk-report-dialog-body",
				role: "region",
				"aria-label": "批次报告",
				"aria-busy": P(F)
			}, [d(Wi, {
				"operation-key": P(yn)(P(g)),
				report: P(w),
				error: P(V) ? "读取报告失败：" + P(V) : "",
				"format-date-time": e.deps.callbacks.formatDateTime,
				"on-retry": () => P(f).refreshReport(!0),
				loading: P(F)
			}, null, 8, [
				"operation-key",
				"report",
				"error",
				"format-date-time",
				"on-retry",
				"loading"
			])], 8, po)) : m("", !0)], 544)])),
			d(P(Be), {
				open: !!P(U),
				"onUpdate:open": n[13] ||= (e) => {
					e || P(f).cancelConfirmation();
				}
			}, {
				default: a(() => [d(P(ze), null, {
					default: a(() => [d(P(Re), { class: "bulk-vue-overlay" }), d(P(Fe), {
						class: "bulk-vue-dialog",
						onEscapeKeyDown: n[12] ||= (e) => {
							e.preventDefault(), P(f).cancelConfirmation();
						},
						onCloseAutoFocus: Se
					}, {
						default: a(() => [
							d(P(Ve), null, {
								default: a(() => [R(x(P(U)?.title), 1)]),
								_: 1
							}),
							d(P(Le), null, {
								default: a(() => [R(x(P(U)?.description), 1)]),
								_: 1
							}),
							C("p", null, "范围：" + x(P(U)?.scopeLabel) + " · 预计账号：" + x(P(U)?.count) + " 个", 1),
							C("div", mo, [d(P(Ie), {
								class: "jobs-tb-btn",
								"data-confirm-cancel": "",
								onClick: P(f).cancelConfirmation
							}, {
								default: a(() => [...n[26] ||= [R("返回", -1)]]),
								_: 1
							}, 8, ["onClick"]), C("button", {
								type: "button",
								class: "jobs-tb-btn jobs-tb-btn--danger",
								"data-confirm-submit": "",
								onClick: n[11] ||= (...e) => P(f).confirm && P(f).confirm(...e)
							}, x(P(U)?.label), 1)])
						]),
						_: 1
					})]),
					_: 1
				})]),
				_: 1
			}, 8, ["open"])
		], 8, xa));
	}
}), [["__scopeId", "data-v-72550a36"]]), go = [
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
}, Co = { class: "bulk-actions" }, wo = ["aria-current"], To = {
	key: 0,
	class: "bulk-error",
	"data-bulk-error": "",
	role: "alert"
}, Eo = {
	key: 1,
	class: "bulk-notice",
	"data-bulk-notice": "",
	role: "status"
}, Do = { "data-bulk-content": "" }, Oo = /*#__PURE__*/ F(/* @__PURE__ */ n({
	__name: "BulkPageShell",
	props: {
		deps: {},
		initialNavigation: {}
	},
	setup(e, { expose: n }) {
		let r = e, a = j(vo(r.initialNavigation)), c = j(null), u = k(() => c.value ?? a.value), f = j(a.value.view === "list" ? { ...a.value } : {
			tab: "bulk",
			view: "list"
		}), p = y(!1), h = y(!1), g = y(""), _ = y(""), v = y(!1), b = y(0), w = j(null), E = y(null), D = y(null), A = y(null), M = !1, N = 0, P = 0, F = !1, I, z = null, te = "", B = k(() => p.value && h.value), V = {
			...r.deps.callbacks,
			navigate: (e, t, n) => {
				le(e, t, n);
			},
			updateNavigation: (e) => {
				fe(e);
			},
			notify: (e) => {
				_.value = e, b.value++, r.deps.callbacks.notify(e);
			},
			copyBatch: (e, t, n) => {
				pe(e, t, n);
			}
		}, H = {
			pending: () => (b.value, r.deps.intents.pending()),
			submit: async (e, t, n) => {
				try {
					return await r.deps.intents.submit(e, t, n);
				} finally {
					b.value++;
				}
			},
			recover: async (e) => {
				try {
					return await r.deps.intents.recover(e);
				} finally {
					b.value++;
				}
			}
		}, U = {
			api: r.deps.api,
			callbacks: V
		}, ne = {
			...r.deps,
			intents: H,
			callbacks: V
		}, W = {
			api: r.deps.api,
			intents: H,
			callbacks: V,
			now: r.deps.now
		}, G = k(() => {
			b.value;
			try {
				return r.deps.intents.pending();
			} catch {
				return [];
			}
		}), K = k(() => B.value ? c.value && A.value?.needsRefresh ? 2e3 : a.value.view === "list" ? 7e3 : a.value.view === "create" ? D.value?.needsRefresh ? 2e3 : 0 : A.value?.needsRefresh ? 2e3 : 0 : 0), re = k(() => a.value.view === "detail" ? A.value?.batchName || "批次详情" : a.value.view === "create" ? "新建批次" : "批量任务");
		function q() {
			h.value = !document.hidden && (r.deps.isVisible?.() ?? !0), B.value || (c.value = null), F !== B.value && (P++, F = B.value), E.value?.setVisible(B.value && a.value.view === "list"), D.value?.setVisible(B.value && a.value.view === "create"), A.value?.setVisible(B.value && (a.value.view === "detail" || !!c.value));
		}
		function J() {
			clearTimeout(I), I = void 0, !M && K.value && (I = setTimeout(() => {
				I = void 0, q(), B.value && Y(!1);
			}, K.value));
		}
		async function Y(e = !0) {
			if (await t(), M || (q(), !B.value)) return;
			let n = JSON.stringify([
				a.value,
				c.value,
				P
			]);
			if (z && te === n) return z;
			let r = (async () => {
				try {
					a.value.view === "list" ? await E.value?.refresh(!e) : a.value.view === "create" ? await D.value?.refresh(e) : await A.value?.refresh(e), c.value && await A.value?.refresh(e);
				} finally {
					b.value++;
				}
			})();
			z = r, te = n;
			try {
				await r;
			} finally {
				z === r && (z = null, te = ""), J();
			}
		}
		async function ie() {
			p.value = !0, await Y(!1);
		}
		async function ae() {
			await t(), B.value && a.value.view === "detail" && await A.value?.showReport();
		}
		function oe(e) {
			p.value = e, q(), J();
		}
		function se() {
			return { ...a.value };
		}
		function ce(e) {
			a.value.view === "list" && (f.value = { ...a.value }), N++, a.value = vo(e), a.value.view === "list" && (f.value = { ...a.value }), g.value = "", _.value = "", c.value = null;
		}
		async function le(e, n = {}, i = !1) {
			if (i && e === "detail") {
				let r = ++N;
				if (c.value = vo({
					tab: "bulk",
					view: e,
					...n
				}), g.value = "", p.value = !0, await t(), q(), await A.value?.refresh(!1), M || r !== N || !B.value || !c.value) return;
				if (A.value?.error) {
					g.value = A.value.error, ue();
					return;
				}
				await A.value?.showReport(), J();
			} else ce({
				tab: "bulk",
				view: e,
				...n
			}), p.value = !0, r.deps.onNavigation(se(), "push"), await Y(!1);
		}
		function ue() {
			c.value && (N++, c.value = null, q(), J());
		}
		async function de() {
			await le("list", f.value);
		}
		async function fe(e) {
			ue(), N++, a.value = vo({
				...a.value,
				...e
			}), r.deps.onNavigation(se(), Object.keys(e).every((e) => e === "cursor") ? "replace" : "push"), await t(), J();
		}
		async function pe(e, t, n = "plan_check", i = "") {
			let a = JSON.parse(JSON.stringify({
				query: e,
				source: t
			}));
			w.value = {
				name: String(i || ""),
				operation_key: n,
				query: r.deps.adapter.normalize({
					...a.query,
					limit: null
				}),
				source: a.source,
				parameters: {},
				max_concurrency: 3
			}, await le("create");
		}
		async function me(e = !1, t = "plan_check", n) {
			if (!n) {
				V.notify("账号范围未就绪，请返回账号页重试");
				return;
			}
			let r = e ? n.ids.map((e) => X(typeof e == "number" && Number.isSafeInteger(e) ? String(e) : e)) : [];
			e && !r.length ? V.notify("请先选择账号") : await pe(n.query, e ? {
				kind: "ids",
				entity: "account",
				ids: r
			} : null, t, n.name);
		}
		async function he() {
			await pe(r.deps.adapter.normalize(), null);
		}
		async function ge(e, n) {
			await t(), D.value?.restoreSelectionRequest(e, n);
		}
		async function _e(e) {
			if (v.value) return;
			v.value = !0, g.value = "";
			let t = N;
			try {
				let n = Xe(r.deps.intents, e);
				if (!n) return;
				let i = await r.deps.intents.recover(n);
				if (M || t !== N || !B.value) {
					let e = i.id || i.batch_id || i.round_id;
					V.notify(n.path === "/batches" ? `原批次 #${X(e)} 已创建` : `原请求回执已找回${e ? "，编号 #" + String(e) : ""}。`);
					return;
				}
				if (n.path === "/selections") w.value = null, await ge(n.body, i), await le("create"), V.notify("已找回原账号范围，新批次使用配置页已保存的设置。");
				else if (n.path === "/batches") {
					try {
						r.deps.storage.removeItem("turb_bulk_selection_v1");
					} catch {}
					await le("detail", { batch_id: X(i.id || i.batch_id) });
				} else {
					let e = n.path.match(/^\/batches\/([1-9]\d*)\//);
					e && await le("detail", { batch_id: e[1] }), V.notify("原请求回执已找回。");
				}
			} catch (e) {
				g.value = e instanceof Error ? e.message : String(e);
			} finally {
				v.value = !1, b.value++;
			}
		}
		function ve() {
			let e = B.value;
			q(), !e && B.value ? Y(!1) : J();
		}
		return o(K, J, { flush: "post" }), l(() => {
			q(), document.addEventListener("visibilitychange", ve);
		}), T(() => {
			M = !0, clearTimeout(I), document.removeEventListener("visibilitychange", ve);
		}), n({
			activate: ie,
			setVisible: oe,
			refresh: Y,
			showReport: ae,
			navigationState: se,
			restoreNavigation: ce,
			navigate: le,
			fromAccounts: me,
			recover: _e,
			restoreSelectionRequest: ge
		}), (e, t) => (i(), L("div", {
			class: "bulk-page bulk-page-shell",
			"data-bulk-vue": "",
			"data-bulk-view": a.value.view
		}, [
			C("header", bo, [C("h2", xo, [R(x(re.value) + " ", 1), a.value.view === "detail" ? (i(), L("span", So, "#" + x(a.value.batch_id), 1)) : m("", !0)]), C("div", Co, [
				a.value.view === "list" ? m("", !0) : (i(), L("button", {
					key: 0,
					type: "button",
					class: "jobs-tb-btn",
					"data-bulk-action": "back-list",
					onClick: t[0] ||= (e) => a.value.view === "detail" ? de() : le("list")
				}, "批次列表")),
				C("button", {
					type: "button",
					class: "jobs-tb-btn",
					"data-bulk-action": "refresh",
					onClick: t[1] ||= (e) => Y(!0)
				}, "刷新"),
				C("button", {
					type: "button",
					class: O(["jobs-tb-btn", a.value.view === "create" ? "is-current" : "jobs-tb-btn--primary"]),
					"aria-current": a.value.view === "create" ? "page" : void 0,
					"data-bulk-action": "new",
					onClick: he
				}, "新建批次", 10, wo)
			])]),
			g.value ? (i(), L("p", To, x(g.value), 1)) : m("", !0),
			_.value ? (i(), L("p", Eo, x(_.value), 1)) : m("", !0),
			a.value.view === "create" ? m("", !0) : (i(), S(Mn, {
				key: 2,
				pending: G.value,
				disabled: v.value,
				recovering: v.value,
				onRecover: _e
			}, null, 8, [
				"pending",
				"disabled",
				"recovering"
			])),
			C("div", Do, [
				s(d(Kt, {
					ref_key: "list",
					ref: E,
					navigation: a.value,
					deps: U
				}, null, 8, ["navigation"]), [[ee, a.value.view === "list"]]),
				s(d(Zr, {
					ref_key: "create",
					ref: D,
					navigation: a.value,
					deps: ne,
					seed: w.value,
					visible: B.value && a.value.view === "create"
				}, null, 8, [
					"navigation",
					"seed",
					"visible"
				]), [[ee, a.value.view === "create"]]),
				s(d(ho, {
					ref_key: "detail",
					ref: A,
					navigation: u.value,
					deps: W,
					visible: B.value && (a.value.view === "detail" || !!c.value),
					onReportClose: ue
				}, null, 8, ["navigation", "visible"]), [[ee, a.value.view === "detail"]])
			])
		], 8, yo));
	}
}), [["__scopeId", "data-v-7a749349"]]), ko = "turb_bulk_intent:", Ao = /* @__PURE__ */ new Set([
	400,
	403,
	404,
	409,
	410,
	422,
	429
]);
function jo(e) {
	return typeof e == "object" && !!e && !Array.isArray(e);
}
function Mo(e) {
	let t = { ...e };
	if (jo(e.source)) {
		let { observed_summary_revision: n, observed_target_count: r, ...i } = e.source;
		t.source = i;
	}
	if (jo(e.selection)) {
		let n = { ...e.selection }, r = n.kind === "targets" ? ["target_ids"] : ["states", "reason_codes"];
		for (let e of r) {
			let t = n[e];
			Array.isArray(t) && (n[e] = [...new Set(t)].sort());
		}
		t.selection = n;
	}
	return JSON.stringify(t, (e, t) => jo(t) ? Object.fromEntries(Object.keys(t).sort().map((e) => [e, t[e]])) : t);
}
function No(e, t, n) {
	let r = /* @__PURE__ */ new Map();
	function i(e, t) {
		if (!t) return null;
		let n = JSON.parse(t);
		if (typeof n.key != "string" || typeof n.signature != "string") throw Error("未决请求记录无效，请先检查原回执");
		let r = JSON.parse(n.signature);
		if (typeof r.path != "string" || !jo(r.body)) throw Error("未决请求内容无效，请先检查原回执");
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
			if (!r?.startsWith(ko) || e && r !== e && !r.startsWith(e + ":")) continue;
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
			if (Ao.has(Number(e?.status))) try {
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
		let i = ko + e;
		if (!/^retry:\d+$/.test(e)) return o(i, t, r);
		let c = Mo(r);
		for (let e of a(i)) if (e.path === t && Mo(e.body) === c) return s(e);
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
function Po(e, t) {
	e.replaceChildren();
	function n(t) {
		N(r(Wi, { ...t }), e);
	}
	return n(t), {
		setView: n,
		destroy() {
			N(null, e);
		}
	};
}
// src/bulk.ts
var Fo = /* @__PURE__ */ new WeakMap();
function Io(e, t) {
	let n = Fo.get(e);
	if (n) return n;
	let r = Lo(e, t);
	return Fo.set(e, r), r;
}
function Lo(e, t) {
	let n = Jt(), r = {
		get length() {
			return window.sessionStorage.length;
		},
		key: (e) => window.sessionStorage.key(e),
		getItem: (e) => window.sessionStorage.getItem(e),
		setItem: (e, t) => window.sessionStorage.setItem(e, t),
		removeItem: (e) => window.sessionStorage.removeItem(e)
	}, i = No(n, r, () => globalThis.crypto?.randomUUID?.() || `bulk-${Date.now()}-${Math.random().toString(36).slice(2)}`), a = A(Oo, {
		initialNavigation: t.navigation,
		deps: {
			api: n,
			intents: i,
			storage: r,
			adapter: pe(t.query),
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
			a.unmount(), Fo.delete(e);
		}
	});
}
function Ro(e, i) {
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
export { Io as mountBulk, Ro as mountBulkList, Po as mountBulkReport };
