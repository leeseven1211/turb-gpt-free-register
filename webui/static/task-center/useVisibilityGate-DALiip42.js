import { $ as e, m as t, nt as n } from "./_plugin-vue_export-helper-BjR0h-zT.js";
// src/shared/useVisibilityGate.ts
function r(r) {
	let i = typeof document > "u" ? null : document, a = n(!i?.hidden), o = () => {
		a.value = !i?.hidden;
	};
	return i?.addEventListener("visibilitychange", o), e(() => i?.removeEventListener("visibilitychange", o)), t(() => r() && a.value);
}
export { r as t };
