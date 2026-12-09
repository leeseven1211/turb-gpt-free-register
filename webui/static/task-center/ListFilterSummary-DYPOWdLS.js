import { C as e, F as t, G as n, L as r, R as i, S as a, _ as o, d as s, dt as c, g as l, h as u, lt as d, mt as f, t as p, v as m, x as h } from "./_plugin-vue_export-helper-DEroNXrJ.js";
import { a as g, f as _, i as v, n as y, r as b, t as x, v as S } from "./PopoverTrigger-CyZVnFyy.js";
// ../../../../../code/personal/gpt/turb-gpt-free-register/frontend/node_modules/reka-ui/dist/Popover/PopoverClose.js
var C = /* @__PURE__ */ e({
	__name: "PopoverClose",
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
		let r = e;
		S();
		let a = g();
		return (o, s) => (t(), l(d(_), {
			type: e.as === "button" ? "button" : void 0,
			as: e.as,
			"as-child": r.asChild,
			onClick: s[0] ||= (e) => d(a).onOpenChange(!1)
		}, {
			default: n(() => [i(o.$slots, "default")]),
			_: 3
		}, 8, [
			"type",
			"as",
			"as-child"
		]));
	}
}), w = [
	"data-active",
	"aria-label",
	"title"
], T = { class: "tc-column-filter-label" }, E = { class: "tc-filter-popover-heading list-filter-popover__heading" }, D = /*#__PURE__*/ p(/* @__PURE__ */ e({
	__name: "FilterPopover",
	props: {
		label: {},
		triggerLabel: {},
		active: { type: Boolean },
		summary: {},
		open: { type: Boolean },
		wide: { type: Boolean }
	},
	emits: ["update:open"],
	setup(e, { emit: r }) {
		let o = r;
		return (r, s) => (t(), l(d(v), {
			open: e.open,
			modal: !1,
			"onUpdate:open": s[1] ||= (e) => o("update:open", e)
		}, {
			default: n(() => [a(d(x), { "as-child": "" }, {
				default: n(() => [u("button", {
					type: "button",
					class: c(["tc-column-filter-trigger", { "is-active": e.active }]),
					"data-active": e.active ? "" : void 0,
					"aria-label": `筛选${e.label}`,
					title: e.active ? `${e.label}：${e.summary || "已筛选"}` : `筛选${e.label}`
				}, [u("span", T, f(e.triggerLabel || e.label), 1), s[2] ||= u("svg", {
					class: "tc-column-filter-icon",
					viewBox: "0 0 16 16",
					width: "14",
					height: "14",
					fill: "none",
					"aria-hidden": "true",
					focusable: "false"
				}, [u("path", {
					d: "M2 3h12L9.5 8.3V13l-3-1.5V8.3L2 3Z",
					stroke: "currentColor",
					"stroke-width": "1.4",
					"stroke-linejoin": "round"
				})], -1)], 10, w)]),
				_: 1
			}), a(d(y), null, {
				default: n(() => [a(d(b), {
					class: c(["tc-filter-popover list-filter-popover", { "list-filter-popover--wide": e.wide }]),
					"aria-label": `筛选${e.label}`,
					side: "bottom",
					align: "start",
					"side-offset": 6,
					"collision-padding": 10,
					"hide-when-detached": "",
					onEscapeKeyDown: s[0] ||= (e) => {
						e.preventDefault(), o("update:open", !1);
					}
				}, {
					default: n(() => [
						u("div", E, "筛选" + f(e.label), 1),
						i(r.$slots, "default", {}, void 0, !0),
						a(d(C), {
							class: "tc-filter-popover-close list-filter-popover__close",
							"aria-label": `关闭${e.label}筛选`,
							title: "关闭筛选"
						}, {
							default: n(() => [...s[3] ||= [u("svg", {
								viewBox: "0 0 16 16",
								width: "16",
								height: "16",
								fill: "none",
								"aria-hidden": "true",
								focusable: "false"
							}, [u("path", {
								d: "m4 4 8 8M12 4l-8 8",
								stroke: "currentColor",
								"stroke-width": "1.5",
								"stroke-linecap": "round"
							})], -1)]]),
							_: 1
						}, 8, ["aria-label"])
					]),
					_: 3
				}, 8, ["class", "aria-label"])]),
				_: 3
			})]),
			_: 3
		}, 8, ["open"]));
	}
}), [["__scopeId", "data-v-854ebabd"]]), O = ["title"], k = {
	key: 0,
	class: "list-cell-secondary"
}, A = /*#__PURE__*/ p(/* @__PURE__ */ e({
	__name: "ListCell",
	props: {
		text: {},
		secondary: {},
		title: {},
		tone: { default: "neutral" }
	},
	setup(e) {
		return (n, r) => (t(), m("div", {
			class: c(["list-cell", `list-cell--${e.tone}`]),
			title: e.title ?? [e.text, e.secondary].filter(Boolean).join(" · ")
		}, [u("div", { class: c(["list-cell-primary", { "list-cell-single": !!e.secondary }]) }, [i(n.$slots, "default", {}, () => [h(f(e.text), 1)], !0)], 2), e.secondary ? (t(), m("div", k, f(e.secondary), 1)) : o("", !0)], 10, O));
	}
}), [["__scopeId", "data-v-5767b82c"]]), j = ["aria-label"], M = [
	"aria-label",
	"title",
	"onClick"
], N = /*#__PURE__*/ p(/* @__PURE__ */ e({
	__name: "ListFilterSummary",
	props: {
		items: {},
		label: { default: "已应用筛选" }
	},
	emits: ["remove"],
	setup(e, { emit: n }) {
		let i = n;
		return (n, a) => e.items.length ? (t(), m("div", {
			key: 0,
			class: "list-filter-summary",
			role: "group",
			"aria-label": e.label
		}, [(t(!0), m(s, null, r(e.items, (e) => (t(), m("button", {
			key: e.key,
			type: "button",
			class: "list-filter-chip",
			"aria-label": e.removeLabel,
			title: e.title || e.label,
			onClick: (t) => i("remove", e.key)
		}, [u("span", null, f(e.label), 1), a[0] ||= u("span", { "aria-hidden": "true" }, "×", -1)], 8, M))), 128))], 8, j)) : o("", !0);
	}
}), [["__scopeId", "data-v-9c3f6cac"]]);
export { A as n, D as r, N as t };
