import { C as e, F as t, R as n, _ as r, ft as i, h as a, j as o, nt as s, t as c, v as l, x as u } from "./_plugin-vue_export-helper-BjR0h-zT.js";
// src/components/MobileListTools.vue?vue&type=script&setup=true&lang.ts
var d = {
	key: 0,
	class: "mobile-list-selection"
}, f = [
	"aria-label",
	"checked",
	"indeterminate",
	"disabled"
], p = {
	key: 1,
	class: "mobile-list-filters"
}, m = /*#__PURE__*/ c(/* @__PURE__ */ e({
	__name: "MobileListTools",
	props: {
		label: {},
		checked: { type: Boolean },
		indeterminate: { type: Boolean },
		disabled: { type: Boolean },
		breakpoint: { default: 860 },
		container: { type: Boolean }
	},
	emits: ["change"],
	setup(e, { emit: c }) {
		let m = e, h = c, g = m.container ? void 0 : window.matchMedia?.(`(max-width: ${m.breakpoint}px)`), _ = s(m.container || !!g?.matches);
		function v() {
			_.value = !!g?.matches;
		}
		return g?.addEventListener?.("change", v), o(() => g?.removeEventListener?.("change", v)), (o, s) => _.value ? (t(), l("div", {
			key: 0,
			class: i(["mobile-list-tools", { "mobile-list-tools--container": e.container }])
		}, [e.label ? (t(), l("label", d, [a("input", {
			type: "checkbox",
			"aria-label": e.label,
			checked: e.checked,
			indeterminate: e.indeterminate,
			disabled: e.disabled,
			onChange: s[0] ||= (e) => h("change", e.target.checked)
		}, null, 40, f), s[1] ||= u(" 全选本页 ", -1)])) : r("", !0), o.$slots.default ? (t(), l("div", p, [n(o.$slots, "default", {}, void 0, !0)])) : r("", !0)], 2)) : r("", !0);
	}
}), [["__scopeId", "data-v-35bba41d"]]);
export { m as t };
