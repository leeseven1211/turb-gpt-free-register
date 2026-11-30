// src/shared/toast.ts
function e(e) {
	if (e) return typeof e == "string" ? { tone: e } : e;
}
function t(t, n, r) {
	let i = String(t ?? "").trim(), a = e(n);
	if (!i && !a?.title) return;
	if (typeof r == "function") {
		a ? r(i, a) : r(i);
		return;
	}
	let o = globalThis.showToast;
	typeof o == "function" && (a ? o(i, a) : o(i));
}
export { t };
