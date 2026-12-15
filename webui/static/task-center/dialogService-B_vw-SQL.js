import { A as e, C as t, F as n, U as r, _ as i, ft as a, h as o, ht as s, j as c, l, n as u, nt as d, o as f, q as p, tt as m, ut as h, v as g } from "./_plugin-vue_export-helper-BjR0h-zT.js";
import { t as _ } from "./useNativeDialog-CEe8I01x.js";
// src/shared/dialogState.ts
var v = d(null), y = [], b = 0, x = 0, S = !1;
function C() {
	S || (S = !0, queueMicrotask(() => {
		S = !1, !v.value && y.length > 0 && (v.value = y.shift() ?? null);
	}));
}
function w(e) {
	let t = {
		...e,
		id: ++b
	};
	v.value ? y.push(t) : v.value = t;
}
function T(e) {
	let t = v.value;
	t && (v.value = null, t.resolve(t.kind !== "prompt" || String(e ?? t.value)), C());
}
function E() {
	let e = v.value;
	e && (v.value = null, e.resolve(e.kind === "prompt" && null), C());
}
function D() {
	return m(v);
}
function O() {
	return x > 0;
}
function k() {
	x += 1;
	let e = !1;
	return () => {
		e || (e = !0, x = Math.max(0, x - 1));
	};
}
// src/shared/AppConfirmDialog.vue?vue&type=script&setup=true&lang.ts
var A = ["aria-labelledby", "aria-describedby"], j = { class: "app-confirm-dialog__header" }, M = {
	id: "appConfirmDialogTitle",
	class: "app-confirm-dialog__title"
}, N = {
	id: "appConfirmDialogMessage",
	class: "app-confirm-dialog__message"
}, P = {
	key: 0,
	class: "app-confirm-dialog__field"
}, F = ["aria-label", "placeholder"], I = { class: "app-confirm-dialog__actions" }, L = /* @__PURE__ */ t({
	__name: "AppConfirmDialog",
	setup(t) {
		let u = D(), m = d(), v = d(), y = d(""), b = k();
		_(m, () => u.value !== null, () => !0), r(() => u.value?.id, async () => {
			let t = u.value;
			t ? (y.value = t.value, t.kind === "prompt" && (await e(), v.value?.focus(), v.value?.select())) : y.value = "";
		}, {
			flush: "post",
			immediate: !0
		});
		function x(e) {
			let t = m.value;
			if (!t || e.target !== t) return;
			let n = t.getBoundingClientRect();
			(e.clientX < n.left || e.clientX > n.right || e.clientY < n.top || e.clientY > n.bottom) && E();
		}
		function S() {
			u.value && T(u.value.kind === "prompt" ? y.value : void 0);
		}
		return c(() => {
			b();
		}), (e, t) => (n(), g("dialog", {
			ref_key: "dialog",
			ref: m,
			class: a(["app-confirm-dialog", { "is-danger": h(u)?.tone === "danger" }]),
			"data-app-confirm-dialog": "",
			role: "alertdialog",
			"aria-modal": "true",
			"aria-labelledby": h(u) ? "appConfirmDialogTitle" : void 0,
			"aria-describedby": h(u) ? "appConfirmDialogMessage" : void 0,
			onCancel: t[2] ||= l((...e) => h(E) && h(E)(...e), ["prevent"]),
			onClick: x
		}, [h(u) ? (n(), g("form", {
			key: 0,
			class: "app-confirm-dialog__form",
			onSubmit: l(S, ["prevent"])
		}, [
			o("header", j, [o("h2", M, s(h(u).title), 1)]),
			o("p", N, s(h(u).message), 1),
			h(u).kind === "prompt" ? (n(), g("div", P, [p(o("input", {
				ref_key: "inputEl",
				ref: v,
				"onUpdate:modelValue": t[0] ||= (e) => y.value = e,
				type: "text",
				class: "app-confirm-dialog__input",
				"data-app-confirm-input": "",
				"aria-label": h(u).inputLabel,
				placeholder: h(u).placeholder
			}, null, 8, F), [[f, y.value]])])) : i("", !0),
			o("footer", I, [o("button", {
				type: "button",
				class: "app-confirm-dialog__btn",
				"data-app-confirm-cancel": "",
				onClick: t[1] ||= (...e) => h(E) && h(E)(...e)
			}, s(h(u).cancelLabel), 1), o("button", {
				type: "submit",
				class: a(["app-confirm-dialog__btn app-confirm-dialog__btn--confirm", { "is-danger": h(u).tone === "danger" }]),
				"data-app-confirm-submit": ""
			}, s(h(u).confirmLabel), 3)])
		], 32)) : i("", !0)], 42, A));
	}
}), R = /删除|终止|移除|撤销|覆盖|清空|禁用/;
function z(e, t) {
	return t || (R.test(e) ? "danger" : "default");
}
function B() {
	if (typeof document > "u" || O()) return;
	let e = document.createElement("div");
	e.setAttribute("data-app-dialog-host", ""), document.body.appendChild(e), u(L).mount(e);
}
function V(e) {
	let t = typeof e == "string" ? { message: e } : e;
	return B(), new Promise((e) => {
		w({
			kind: "confirm",
			title: t.title || "确认操作",
			message: t.message,
			confirmLabel: t.confirmLabel || "确定",
			cancelLabel: t.cancelLabel || "取消",
			tone: z(t.message, t.tone),
			placeholder: "",
			inputLabel: "",
			value: "",
			resolve: (t) => e(!!t)
		});
	});
}
function H(e, t = "") {
	let n = typeof e == "string" ? {
		message: e,
		initialValue: t
	} : e, r = n.initialValue ?? t;
	return B(), new Promise((e) => {
		w({
			kind: "prompt",
			title: n.title || "请输入内容",
			message: n.message,
			confirmLabel: n.confirmLabel || "确定",
			cancelLabel: n.cancelLabel || "取消",
			tone: z(n.message, n.tone),
			placeholder: n.placeholder || "",
			inputLabel: n.inputLabel || n.message,
			value: r,
			resolve: (t) => e(typeof t == "string" ? t : null)
		});
	});
}
export { H as n, V as t };
