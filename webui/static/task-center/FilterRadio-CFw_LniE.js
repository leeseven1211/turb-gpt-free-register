import { C as e, F as t, _ as n, h as r, ht as i, v as a } from "./_plugin-vue_export-helper-BjR0h-zT.js";
// src/components/FilterRadio.vue?vue&type=script&setup=true&lang.ts
var o = ["data-filter-value"], s = [
	"name",
	"value",
	"checked"
], c = { class: "tc-filter-option-label" }, l = {
	key: 0,
	class: "tc-filter-option-count"
}, u = /* @__PURE__ */ e({
	__name: "FilterRadio",
	props: {
		name: {},
		value: {},
		checked: { type: Boolean },
		label: {},
		count: {}
	},
	emits: ["change", "done"],
	setup(e, { emit: u }) {
		let d = e, f = u, p = !1;
		function m(e) {
			e.detail <= 0 || (p = !0, f("change", d.value), f("done"), queueMicrotask(() => {
				p = !1;
			}));
		}
		function h() {
			p || f("change", d.value), p = !1;
		}
		return (u, d) => (t(), a("label", {
			class: "list-filter-option",
			"data-filter-value": e.value
		}, [
			r("input", {
				type: "radio",
				name: e.name,
				value: e.value,
				checked: e.checked,
				onClick: m,
				onChange: h
			}, null, 40, s),
			r("span", c, i(e.label), 1),
			e.count == null ? n("", !0) : (t(), a("small", l, i(e.count), 1))
		], 8, o));
	}
});
export { u as t };
