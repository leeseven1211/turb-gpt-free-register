// src/shared/pagination.ts
function e(e, t) {
	return Math.max(1, Math.ceil(e / t));
}
function t(t, n, r) {
	return Math.max(1, Math.min(t, e(n, r)));
}
export { e as n, t };
