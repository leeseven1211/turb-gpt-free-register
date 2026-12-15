import { $ as e, Z as t } from "./_plugin-vue_export-helper-BjR0h-zT.js";
// src/shared/useAbortableRequest.ts
function n() {
	let n = 0, r;
	function i() {
		n += 1;
		let e = r;
		r = void 0, e?.abort();
	}
	function a(e) {
		e === n && (r = void 0);
	}
	function o(e) {
		return e === n;
	}
	function s() {
		i();
		let e = n, t = new AbortController();
		return r = t, {
			generation: e,
			signal: t.signal,
			isCurrent: () => o(e),
			finish: () => a(e)
		};
	}
	return t() && e(i), {
		start: s,
		cancel: i,
		finish: a,
		isCurrent: o,
		active: () => !(!r || r.signal.aborted)
	};
}
export { n as t };
