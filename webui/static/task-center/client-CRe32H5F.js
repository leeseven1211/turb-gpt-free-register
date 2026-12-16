// src/api/client.ts
var e = class extends Error {
	status;
	code;
	unavailableFeature;
	constructor(e, t, n = "", r = "") {
		super(e), this.status = t, this.code = n, this.unavailableFeature = r, this.name = "ApiError";
	}
}, t = (e) => e && typeof e == "object" && !Array.isArray(e) ? e : null;
async function n(n, r = {}, i) {
	let a = await fetch(n, {
		credentials: "same-origin",
		...r
	});
	if (!(a.headers.get("content-type") || "").includes("application/json")) throw new e(a.redirected || a.status === 401 ? "登录已失效，请重新登录后刷新。" : `服务返回了非 JSON 响应（HTTP ${a.status}）`, a.status);
	let o = i ? i(await a.text()) : await a.json(), s = t(o);
	if (!a.ok || s?.ok === !1) {
		let n = s?.error, r = t(n), i = a.status === 503 && s?.ok === !1 && typeof s.feature == "string" ? s.feature : "", o = typeof n == "string" ? n : typeof r?.message == "string" && r.message ? r.message : typeof s?.message == "string" && s.message ? s.message : `请求失败（HTTP ${a.status}）`, c = typeof r?.code == "string" && r.code ? r.code : typeof s?.error_code == "string" && s.error_code ? s.error_code : typeof s?.code == "string" ? s.code : "";
		throw new e(o, a.status, c, i);
	}
	return o;
}
function r(e) {
	return e instanceof Error && e.name === "AbortError";
}
export { r as n, n as r, e as t };
