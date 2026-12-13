import { $ as e, C as t, F as n, c as r, l as i, m as a, nt as o, v as s } from "./_plugin-vue_export-helper-BjR0h-zT.js";
import "./usePageScroll-LtKp46lw.js";
// src/shared/useColumnWidths.ts
function c(t) {
	let n = o([...t.defaults]), r = a(() => n.value.reduce((e, t) => e + t, 0));
	try {
		let e = JSON.parse(localStorage.getItem(t.storageKey) || "null");
		if (Array.isArray(e) && e.length === t.defaults.length && e.every((e) => typeof e == "number" && Number.isFinite(e) && e > 0)) {
			if (t.totalStorageKey) {
				let i = Number(localStorage.getItem(t.totalStorageKey)), a = Number.isFinite(i) && i > 0 ? i : r.value, o = e.reduce((e, t) => e + t, 0), s = e.map((e) => e / o * a);
				s.every((e) => Number.isFinite(e) && e > 0) && (n.value = s);
			} else e.every((e) => e >= (t.savedMin ?? t.min) && e <= t.max) && (n.value = e);
		}
	} catch {}
	let i;
	function s() {
		try {
			let e = t.totalStorageKey ? n.value.map((e) => Number((e / r.value * 100).toFixed(t.ratioPrecision ?? 4))) : n.value;
			localStorage.setItem(t.storageKey, JSON.stringify(e)), t.totalStorageKey && localStorage.setItem(t.totalStorageKey, String(Number(r.value.toFixed(t.totalPrecision ?? 0)))), t.onPersist?.();
		} catch {}
	}
	function c(e, r) {
		n.value[e] != null && Number.isFinite(r) && (n.value[e] = Math.max(t.min, Math.min(t.max, n.value[e] + r)), s());
	}
	function l(e, r) {
		if (n.value[e] == null) return;
		i?.();
		let a = n.value[e], o = r.clientX, c = (r) => {
			n.value[e] = Math.max(t.min, Math.min(t.max, a + r.clientX - o));
		}, l = () => {
			i?.(), s();
		};
		i = () => {
			document.removeEventListener("pointermove", c), document.removeEventListener("pointerup", l), document.removeEventListener("pointercancel", l), i = void 0;
		}, document.addEventListener("pointermove", c), document.addEventListener("pointerup", l, { once: !0 }), document.addEventListener("pointercancel", l, { once: !0 });
	}
	function u() {
		i?.(), n.value = [...t.defaults];
		try {
			localStorage.removeItem(t.storageKey), t.totalStorageKey && localStorage.removeItem(t.totalStorageKey), t.onReset?.();
		} catch {}
	}
	return e(() => i?.()), {
		widths: n,
		total: r,
		resize: l,
		resizeWithKeyboard: c,
		resetColumns: u
	};
}
// src/components/ColumnResizer.vue?vue&type=script&setup=true&lang.ts
var l = ["aria-label"], u = /* @__PURE__ */ t({
	__name: "ColumnResizer",
	props: { label: {} },
	emits: ["start", "nudge"],
	setup(e, { emit: t }) {
		let a = t;
		return (t, o) => (n(), s("button", {
			type: "button",
			class: "ui-table__resize",
			"aria-label": `调整${e.label}列宽，方向键调整`,
			onPointerdown: o[0] ||= i((e) => a("start", e), ["prevent"]),
			onKeydown: [o[1] ||= r(i((e) => a("nudge", -10), ["prevent"]), ["left"]), o[2] ||= r(i((e) => a("nudge", 10), ["prevent"]), ["right"])]
		}, null, 40, l));
	}
});
export { c as n, u as t };
