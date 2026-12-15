import { C as e, F as t, K as n, L as r, R as i, _ as a, d as o, ft as s, g as c, h as l, ht as u, t as d, v as f, x as p } from "./_plugin-vue_export-helper-BjR0h-zT.js";
import { t as m } from "./ChoiceSurface-qEdZMeq6.js";
// src/components/FilterPopover.vue?vue&type=script&setup=true&lang.ts
var h = [
	"data-active",
	"aria-label",
	"title"
], g = { class: "tc-column-filter-label" }, _ = ["aria-label"], v = {
	key: 0,
	class: "tc-filter-popover-heading list-filter-popover__heading"
}, y = ["aria-label"], b = /*#__PURE__*/ d(/* @__PURE__ */ e({
	__name: "FilterPopover",
	props: {
		label: {},
		triggerLabel: {},
		active: { type: Boolean },
		summary: {},
		open: { type: Boolean },
		wide: { type: Boolean },
		sheet: {
			type: Boolean,
			default: !0
		},
		skipRestore: { type: Boolean },
		doneOnTop: { type: Boolean }
	},
	emits: ["update:open"],
	setup(e, { emit: r }) {
		let o = r;
		return (r, d) => (t(), c(m, {
			open: e.open,
			label: `筛选${e.label}`,
			sheet: e.sheet,
			"close-label": e.doneOnTop ? "完成" : "关闭",
			"onUpdate:open": d[1] ||= (e) => o("update:open", e),
			onCloseAutoFocus: d[2] ||= (t) => {
				e.skipRestore && t.preventDefault();
			},
			onEscapeKeyDown: d[3] ||= (e) => {
				e.preventDefault(), o("update:open", !1);
			}
		}, {
			trigger: n(() => [i(r.$slots, "trigger", {}, () => [l("button", {
				type: "button",
				class: s(["tc-column-filter-trigger", { "is-active": e.active }]),
				"data-active": e.active ? "" : void 0,
				"aria-label": `筛选${e.label}`,
				title: e.active ? `${e.label}：${e.summary || "已筛选"}` : `筛选${e.label}`
			}, [l("span", g, u(e.triggerLabel || e.label), 1), d[4] ||= l("svg", {
				class: "tc-column-filter-icon",
				viewBox: "0 0 16 16",
				width: "14",
				height: "14",
				fill: "none",
				"aria-hidden": "true",
				focusable: "false"
			}, [l("path", {
				d: "M2 3h12L9.5 8.3V13l-3-1.5V8.3L2 3Z",
				stroke: "currentColor",
				"stroke-width": "1.4",
				"stroke-linejoin": "round"
			})], -1)], 10, h)], !0)]),
			default: n(({ mobile: n }) => [l("div", {
				class: s(["tc-filter-popover list-filter-popover", { "list-filter-popover--wide": e.wide }]),
				"aria-label": `筛选${e.label}`
			}, [
				n ? a("", !0) : (t(), f("div", v, " 筛选" + u(e.label), 1)),
				i(r.$slots, "default", {}, void 0, !0),
				n ? a("", !0) : (t(), f("button", {
					key: 1,
					type: "button",
					class: "tc-filter-popover-close list-filter-popover__close",
					"aria-label": `关闭${e.label}筛选`,
					title: "关闭筛选",
					onClick: d[0] ||= (e) => o("update:open", !1)
				}, [...d[5] ||= [l("svg", {
					viewBox: "0 0 16 16",
					width: "16",
					height: "16",
					fill: "none",
					"aria-hidden": "true",
					focusable: "false"
				}, [l("path", {
					d: "m4 4 8 8M12 4l-8 8",
					stroke: "currentColor",
					"stroke-width": "1.5",
					"stroke-linecap": "round"
				})], -1)]], 8, y))
			], 10, _)]),
			_: 3
		}, 8, [
			"open",
			"label",
			"sheet",
			"close-label"
		]));
	}
}), [["__scopeId", "data-v-fa90deb9"]]), x = ["title"], S = {
	key: 0,
	class: "list-cell-secondary"
}, C = /*#__PURE__*/ d(/* @__PURE__ */ e({
	__name: "ListCell",
	props: {
		text: {},
		secondary: {},
		title: {},
		tone: { default: "neutral" }
	},
	setup(e) {
		return (n, r) => (t(), f("div", {
			class: s(["list-cell", `list-cell--${e.tone}`]),
			title: e.title ?? [e.text, e.secondary].filter(Boolean).join(" · ")
		}, [l("div", { class: s(["list-cell-primary", { "list-cell-single": !!e.secondary }]) }, [i(n.$slots, "default", {}, () => [p(u(e.text), 1)], !0)], 2), e.secondary ? (t(), f("div", S, u(e.secondary), 1)) : a("", !0)], 10, x));
	}
}), [["__scopeId", "data-v-945d5a24"]]), w = ["aria-label"], T = [
	"aria-label",
	"title",
	"onClick"
], E = /*#__PURE__*/ d(/* @__PURE__ */ e({
	__name: "ListFilterSummary",
	props: {
		items: {},
		label: { default: "已应用筛选" }
	},
	emits: ["remove"],
	setup(e, { emit: n }) {
		let i = n;
		return (n, s) => e.items.length ? (t(), f("div", {
			key: 0,
			class: "list-filter-summary",
			role: "group",
			"aria-label": e.label
		}, [(t(!0), f(o, null, r(e.items, (e) => (t(), f("button", {
			key: e.key,
			type: "button",
			class: "list-filter-chip",
			"aria-label": e.removeLabel,
			title: e.title || e.label,
			onClick: (t) => i("remove", e.key)
		}, [l("span", null, u(e.label), 1), s[0] ||= l("span", { "aria-hidden": "true" }, "×", -1)], 8, T))), 128))], 8, w)) : a("", !0);
	}
}), [["__scopeId", "data-v-53076c4f"]]);
export { C as n, b as r, E as t };
