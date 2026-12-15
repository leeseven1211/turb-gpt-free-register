import { C as e, F as t, L as n, M as r, S as i, U as a, _ as o, b as s, d as c, ft as l, g as u, h as d, ht as f, j as p, k as m, m as h, mt as g, n as _, nt as v, o as y, q as b, t as x, ut as S, v as C, x as w } from "./_plugin-vue_export-helper-BjR0h-zT.js";
import { t as T } from "./useAbortableRequest-D161P9N1.js";
import { t as E } from "./useVisibilityGate-DALiip42.js";
import { r as D, t as O } from "./client-B5R_MNgP.js";
// src/features/dashboard/useDashboard.ts
var k = 2e4;
function A(e) {
	let t = String(e || "").trim();
	return {
		"1024proxy": "1024Proxy",
		"711proxy": "711Proxy",
		manual: "手动代理池",
		1024: "1024Proxy",
		pool: "静态代理池",
		none: "直连",
		direct: "直连"
	}[t.toLowerCase()] || t || "未配置";
}
function j(e, t = {}) {
	let n = v(null), i = v({}), o = v(null), s = v(!1), c = v(""), l = v(null), u = v({ recentDataDays: 3 }), d = v(null), f = v(""), m = v(!1), g = v(""), _ = v(null), y = v(!!t.visible), b = E(() => y.value), x = v(!1), S = T(), C = T(), w, D, O, A = "", j = !1, M = !1, N = !1, P = { recentDataDays: 3 }, F = (e) => e.recentDataDays === void 0 ? JSON.stringify([
		"custom",
		e.from || "",
		e.to || ""
	]) : JSON.stringify(["recent", e.recentDataDays]);
	function I(t) {
		if (N || !b.value || !e.registrationDaily) return Promise.resolve();
		let n = t === void 0 ? P : { ...t }, r = F(n);
		if (O && A === r) return O;
		P = n, u.value = n;
		let i = C.start();
		s.value = !0, c.value = "";
		let a = () => !N && i.isCurrent() && b.value, p = (async () => {
			try {
				let t = await e.registrationDaily?.(n, i.signal);
				if (!a()) return;
				if (!t || t.ok === !1) throw Error(t?.message || "每日注册统计读取失败");
				o.value = t, d.value = {
					from: typeof t.date_from == "string" ? t.date_from : void 0,
					to: typeof t.date_to == "string" ? t.date_to : void 0,
					...n.recentDataDays === void 0 ? {} : { recentDataDays: n.recentDataDays }
				}, f.value = r, l.value = typeof t.updated_at == "string" ? t.updated_at : (/* @__PURE__ */ new Date()).toISOString();
			} catch (e) {
				!N && i.isCurrent() && !String(e?.name || "").includes("Abort") && (c.value = e?.message || "每日注册统计读取失败");
			} finally {
				i.finish(), i.isCurrent() && (s.value = !1, O = void 0);
			}
		})();
		return O = p, A = r, p;
	}
	function L() {
		w && window.clearInterval(w), w = void 0;
	}
	function R() {
		S.cancel(), C.cancel(), D = void 0, O = void 0, A = "", j = !1, m.value = !1, s.value = !1, L();
	}
	function z(e) {
		N || y.value === !!e || (y.value = !!e);
	}
	function B() {
		L(), w = window.setInterval(() => void V(!0), k);
	}
	function V(r = !1) {
		if (N || !b.value) return Promise.resolve();
		let a = r && x.value;
		if (D) return !a && j && (m.value = !0), D;
		I();
		let o = S.start();
		j = !0, a || (m.value = !0), r || (g.value = "");
		let s = () => !N && o.isCurrent() && b.value, c = (async () => {
			try {
				let r = await e.dashboard(o.signal);
				if (!s()) return;
				n.value = r, x.value = !0, g.value = "", _.value = Date.now(), t.onReady?.();
			} catch (e) {
				s() && !String(e?.name || "").includes("Abort") && (g.value = e?.message || "总览加载失败");
			} finally {
				o.isCurrent() && (j = !1, m.value = !1);
			}
		})(), l = (async () => {
			try {
				let n = await e.capabilities(o.signal);
				if (!s() || n == null) return;
				i.value = n || {}, t.onCapabilities?.(i.value);
			} catch {}
		})(), u = Promise.allSettled([c, l]).then(() => {
			o.finish(), o.isCurrent() && (D = void 0);
		});
		return D = u, u;
	}
	let H = a(b, (e) => {
		M && !N && (e ? (B(), V(!0)) : R());
	}, { flush: "sync" });
	r(() => {
		M = !0, b.value && (B(), V());
	}), p(() => {
		N = !0, H(), y.value = !1, R();
	}), a(() => t.visible, (e) => z(!!e));
	let U = h(() => !!n.value);
	return {
		data: n,
		caps: i,
		daily: o,
		dailyLoading: s,
		dailyError: c,
		dailyUpdatedAt: l,
		dailyRequestedRange: u,
		dailyDisplayedRange: d,
		dailyScopeCurrent: h(() => !o.value || !u.value || F(u.value) === f.value),
		loading: m,
		error: g,
		updatedAt: _,
		visible: y,
		hasData: U,
		load: V,
		loadDaily: I,
		setVisible: z
	};
}
// src/features/dashboard/dashboardViewModel.ts
var M = (e) => new Intl.NumberFormat("zh-CN").format(Number(e || 0)), N = (e) => Number(e || 0), P = (e, t) => {
	let n = N(t);
	return n > 0 ? Math.max(0, Math.min(100, Math.round(N(e) / n * 100))) : 0;
}, F = {
	free: "Free",
	free_trial_eligible: "Free · 试用资格",
	free_half_price_eligible: "Free · 半价资格",
	free_discount_eligible: "Free · 折扣资格",
	free_promo_unknown: "Free · 优惠待查",
	plus: "Plus",
	pro: "Pro",
	team: "Team",
	go: "Go",
	unknown: "未检测"
};
function I(e, t) {
	let n = e?.accounts || {}, r = e?.email?.supply || {}, i = (Array.isArray(r?.sources) ? r.sources : Array.isArray(e?.email?.sources) ? e.email.sources : []).filter((e) => e?.kind === "local_pool"), a = i.filter((e) => N(e.total) > 0 || N(e.available) > 0), o = Math.max(0, i.length - a.length), s = r?.status === "error" ? "读取失败" : N(r?.available), c = r?.status === "error" ? "—" : M(s), l = N(r?.total), u = N(r?.used), d = N(r?.failed) + N(r?.disabled), f = r?.status === "error" ? "danger" : l > 0 && N(r?.available) === 0 ? "warn" : N(r?.available) > 0 ? "ok" : "idle", p = r?.status === "error" ? "读取失败" : l === 0 ? "未配置" : N(r?.available) === 0 ? "库存耗尽" : "库存正常", m = e?.codex || {}, h = N(m.pending) > 0 ? "warn" : N(m.total) > 0 ? "ok" : "idle", g = Object.entries(n?.plans || {}).map(([e, t]) => ({
		key: e,
		label: F[e] || e,
		count: N(t)
	})).sort((e, t) => t.count - e.count), _ = Math.max(1, ...g.map((e) => e.count)), v = g.reduce((e, t) => e + t.count, 0), y = e?.jobs || {}, b = t?.features?.register?.enabled === !1, x = { ...y?.counts || {} }, S = { ...y?.today_counts || {} }, C = N(x.pending) + N(x.running) + N(x.stopping), w = N(S.success) + N(S.partial_success) + N(S.failed), T = [
		{
			key: "success",
			label: "成功",
			value: N(x.success),
			color: "#1f9d75"
		},
		{
			key: "partial_success",
			label: "部分成功",
			value: N(x.partial_success),
			color: "#d99a2b"
		},
		{
			key: "failed",
			label: "失败",
			value: N(x.failed),
			color: "#d9534f"
		},
		{
			key: "cancelled",
			label: "停止/取消",
			value: N(x.stopped) + N(x.cancelled),
			color: "#98a2b3"
		}
	].filter((e) => e.value > 0), E = C > 0 ? "active" : N(S.failed) > 0 ? "warn" : "idle", D = e?.proxy || {}, O = Array.isArray(D.leases) ? D.leases.slice(0, 3) : [], k = Math.max(0, N(D.active_leases) - O.length), j = t?.proxy?.registration?.enabled === !1, P = N(D.active_leases) > 0 ? "ok" : "idle", I = [
		{
			id: "email",
			label: "邮箱",
			value: c,
			badge: r?.status === "error" ? "读取失败" : N(r?.available) === 0 ? "库存耗尽" : `${c} 可用`,
			hint: N(r?.available) === 0 ? "库存耗尽" : `邮箱总量 ${M(l)}`,
			tone: f,
			tab: "outlook"
		},
		{
			id: "accounts",
			label: "账号",
			value: M(n.active),
			badge: `${M(n.active)} 活跃`,
			hint: `归档 ${M(n.archived)}`,
			tone: "ok",
			tab: "accounts"
		},
		{
			id: "codex",
			label: "Codex",
			value: M(m.total),
			badge: N(m.pending) > 0 ? `待导 ${M(m.pending)}` : `${M(m.total)} 凭证`,
			hint: `待导出 ${M(m.pending)}`,
			tone: h,
			tab: "codex"
		},
		{
			id: "plans",
			label: "套餐",
			value: M(g.length),
			badge: `${M(g.length)} 类`,
			hint: `${M(v)} 个已归类`,
			tone: "ok",
			tab: "accounts"
		},
		{
			id: "proxy",
			label: "代理",
			value: M(D.active_leases),
			badge: N(D.active_leases) > 0 ? `${M(D.active_leases)} 出口` : A(D.platform),
			hint: A(D.platform),
			tone: P,
			tab: "proxy-traffic"
		},
		{
			id: "jobs",
			label: "任务",
			value: M(C),
			badge: C > 0 ? `运行 ${M(C)}` : N(S.failed) > 0 ? `异常 ${M(S.failed)}` : "空闲",
			hint: `累计 ${M(y.total)}`,
			tone: E,
			tab: "tasks"
		}
	], L = [];
	return r?.status === "error" ? L.push({
		tone: "danger",
		text: "邮箱池统计读取失败，暂时无法判断可用库存。",
		tab: "outlook",
		label: "检查邮箱池"
	}) : l > 0 && N(r?.available) === 0 && L.push({
		tone: "warning",
		text: `邮箱池已用完（已用 ${M(u)} / 邮箱总量 ${M(l)}），新的注册任务取不到邮箱。`,
		tab: "outlook",
		label: "添加邮箱库存"
	}), {
		emailCard: {
			emailSources: a,
			emailIdle: o,
			emailNumber: c,
			emailTotal: l,
			emailUsed: u,
			emailBroken: d,
			emailTone: f,
			emailChip: p
		},
		inventoryCards: {
			accounts: n,
			codex: m,
			codexTone: h,
			plans: g,
			planMax: _,
			planTotal: v,
			proxy: D,
			leases: O,
			remainingLeases: k,
			registrationProxyDisabled: j
		},
		jobsCard: {
			jobs: y,
			registrationDisabled: b,
			jobCounts: x,
			todayCounts: S,
			todayTotal: w,
			cumulative: T
		},
		pulse: I,
		alerts: L.slice(0, 2)
	};
}
// src/features/dashboard/DashboardEmailCard.vue?vue&type=script&setup=true&lang.ts
var L = {
	class: "ov-card ov-card--email",
	"data-overview-card": "email",
	style: {
		"--accent": "#1f9d75",
		"--accent-soft": "#e7f6f0"
	}
}, R = { class: "ov-card-head" }, z = { class: "ov-figure" }, B = { class: "ov-mini-grid ov-mini-grid--3" }, V = {
	key: 0,
	class: "ov-bars"
}, H = { class: "ov-bar-label" }, U = {
	key: 1,
	class: "ov-empty"
}, ee = {
	key: 2,
	class: "ov-foot"
}, te = {
	key: 3,
	class: "ov-foot"
}, ne = /*#__PURE__*/ x(/* @__PURE__ */ e({
	__name: "DashboardEmailCard",
	props: {
		emailSources: {},
		emailIdle: {},
		emailNumber: {},
		emailTotal: {},
		emailUsed: {},
		emailBroken: {},
		emailTone: {},
		emailChip: {}
	},
	emits: ["navigate"],
	setup(e, { emit: r }) {
		let i = r, a = (e) => i("navigate", e);
		return (r, i) => (t(), C("article", L, [
			d("header", R, [i[2] ||= s("<div class=\"ov-card-title\" data-v-3c3e7f54><span class=\"ov-icon\" data-v-3c3e7f54><svg viewBox=\"0 0 24 24\" aria-hidden=\"true\" data-v-3c3e7f54><rect x=\"3\" y=\"5\" width=\"18\" height=\"14\" rx=\"2\" data-v-3c3e7f54></rect><path d=\"m3 7 9 6 9-6\" data-v-3c3e7f54></path></svg></span><div data-v-3c3e7f54><h3 data-v-3c3e7f54>邮箱池</h3><p data-v-3c3e7f54>本地库存与来源</p></div></div>", 1), d("button", {
				type: "button",
				class: "ov-link",
				"data-overview-action": "email",
				onClick: i[0] ||= (e) => a("outlook")
			}, [...i[1] ||= [w(" 管理", -1), d("svg", {
				viewBox: "0 0 24 24",
				"aria-hidden": "true"
			}, [d("path", { d: "m9 6 6 6-6 6" })], -1)]])]),
			d("div", z, [
				d("strong", { class: l({ "is-danger": e.emailTone === "warn" }) }, f(e.emailNumber), 3),
				i[3] ||= d("span", null, "可用", -1),
				e.emailTone === "ok" ? o("", !0) : (t(), C("em", {
					key: 0,
					class: l(["ov-chip", `is-${e.emailTone}`])
				}, f(e.emailChip), 3))
			]),
			d("div", B, [
				d("div", null, [i[4] ||= d("span", null, "邮箱总量", -1), d("strong", null, f(S(M)(e.emailTotal)), 1)]),
				d("div", null, [i[5] ||= d("span", null, "已使用", -1), d("strong", null, f(S(M)(e.emailUsed)), 1)]),
				d("div", null, [i[6] ||= d("span", null, "停用 / 失败", -1), d("strong", null, f(S(M)(e.emailBroken)), 1)])
			]),
			e.emailSources.length ? (t(), C("ul", V, [(t(!0), C(c, null, n(e.emailSources, (e) => (t(), C("li", { key: e.source }, [d("div", H, [d("span", null, f(e.label), 1), d("small", null, f(S(N)(e.available) === 0 ? "已用尽" : `可用 ${S(M)(e.available)}`) + " / " + f(S(M)(e.total)), 1)]), d("div", { class: l(["ov-bar", { "is-spent": S(N)(e.available) === 0 && S(N)(e.total) > 0 }]) }, [d("i", { style: g({ width: S(P)(e.available, e.total) + "%" }) }, null, 4)], 2)]))), 128))])) : (t(), C("p", U, "还没有可统计的邮箱库存。")),
			e.emailIdle ? (t(), C("p", ee, "另有 " + f(e.emailIdle) + " 个来源暂无库存 · 仅统计本地库存", 1)) : (t(), C("p", te, "仅统计本地库存，用完后需手动导入"))
		]));
	}
}), [["__scopeId", "data-v-3c3e7f54"]]), re = {
	class: "ov-card ov-card--accounts",
	"data-overview-card": "accounts",
	style: {
		"--accent": "#5b5ce2",
		"--accent-soft": "#eeeefe"
	}
}, ie = { class: "ov-card-head" }, ae = { class: "ov-figure" }, oe = {
	class: "ov-split",
	"aria-hidden": "true"
}, se = { class: "ov-legend" }, W = { class: "ov-mini-grid ov-mini-grid--2" }, G = { class: "ov-meter" }, K = { class: "ov-bar" }, ce = {
	class: "ov-card ov-card--codex",
	"data-overview-card": "codex",
	style: {
		"--accent": "#377dff",
		"--accent-soft": "#e9f1ff"
	}
}, le = { class: "ov-card-head" }, ue = { class: "ov-figure" }, de = {
	key: 0,
	class: "ov-chip is-warn"
}, fe = { class: "ov-bar-label" }, pe = { class: "ov-bar ov-bar--thick" }, me = { class: "ov-mini-grid ov-mini-grid--3" }, he = { class: "ov-foot" }, ge = {
	class: "ov-card ov-card--plans",
	"data-overview-card": "plans",
	style: {
		"--accent": "#8b5cf6",
		"--accent-soft": "#f3edff"
	}
}, _e = { class: "ov-card-head" }, ve = { class: "ov-figure ov-figure--small" }, ye = { class: "ov-bars" }, be = { class: "ov-bar-label" }, xe = { class: "ov-bar" }, Se = {
	key: 1,
	class: "ov-empty"
}, Ce = {
	class: "ov-card ov-card--proxy",
	"data-overview-card": "proxy",
	style: {
		"--accent": "#0e9aa7",
		"--accent-soft": "#e6f6f7"
	}
}, we = { class: "ov-card-head" }, Te = { class: "ov-figure" }, Ee = { class: "ov-chip" }, De = {
	key: 0,
	class: "ov-lease-list"
}, Oe = {
	key: 1,
	class: "ov-empty"
}, ke = {
	key: 2,
	class: "ov-foot"
}, Ae = /*#__PURE__*/ x(/* @__PURE__ */ e({
	__name: "DashboardInventoryCards",
	props: {
		accounts: {},
		codex: {},
		codexTone: {},
		plans: {},
		planMax: {},
		planTotal: {},
		proxy: {},
		leases: {},
		remainingLeases: {},
		registrationProxyDisabled: { type: Boolean }
	},
	emits: ["navigate"],
	setup(e, { emit: r }) {
		let i = r, a = (e) => i("navigate", e);
		return (r, i) => (t(), C(c, null, [
			d("article", re, [
				d("header", ie, [i[5] ||= s("<div class=\"ov-card-title\" data-v-0ece22bb><span class=\"ov-icon\" data-v-0ece22bb><svg viewBox=\"0 0 24 24\" aria-hidden=\"true\" data-v-0ece22bb><path d=\"M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2\" data-v-0ece22bb></path><circle cx=\"9\" cy=\"7\" r=\"4\" data-v-0ece22bb></circle><path d=\"M22 21v-2a4 4 0 0 0-3-3.9\" data-v-0ece22bb></path></svg></span><div data-v-0ece22bb><h3 data-v-0ece22bb>账号</h3><p data-v-0ece22bb>账号资产</p></div></div>", 1), d("button", {
					type: "button",
					class: "ov-link",
					"data-overview-action": "accounts",
					onClick: i[0] ||= (e) => a("accounts")
				}, [...i[4] ||= [w(" 管理", -1), d("svg", {
					viewBox: "0 0 24 24",
					"aria-hidden": "true"
				}, [d("path", { d: "m9 6 6 6-6 6" })], -1)]])]),
				d("div", ae, [d("strong", null, f(S(M)(e.accounts.active)), 1), i[6] ||= d("span", null, "活跃账号", -1)]),
				d("div", oe, [d("i", {
					class: "is-active",
					style: g({ width: S(P)(e.accounts.active, e.accounts.total) + "%" })
				}, null, 4), d("i", {
					class: "is-idle",
					style: g({ width: S(P)(e.accounts.archived, e.accounts.total) + "%" })
				}, null, 4)]),
				d("div", se, [d("span", null, [i[7] ||= d("i", { style: { background: "#5b5ce2" } }, null, -1), w("活跃 " + f(S(M)(e.accounts.active)), 1)]), d("span", null, [i[8] ||= d("i", { style: { background: "#d7dbe5" } }, null, -1), w("归档 " + f(S(M)(e.accounts.archived)), 1)])]),
				d("div", W, [d("div", null, [i[9] ||= d("span", null, "账号总数", -1), d("strong", null, f(S(M)(e.accounts.total)), 1)]), d("div", null, [i[10] ||= d("span", null, "Codex 就绪", -1), d("strong", null, f(S(M)(e.accounts.codex_ready)), 1)])]),
				d("div", G, [
					i[11] ||= d("span", null, "Codex 就绪率", -1),
					d("div", K, [d("i", { style: g({ width: S(P)(e.accounts.codex_ready, e.accounts.active) + "%" }) }, null, 4)]),
					d("strong", null, f(S(P)(e.accounts.codex_ready, e.accounts.active)) + "%", 1)
				])
			]),
			d("article", ce, [
				d("header", le, [i[13] ||= s("<div class=\"ov-card-title\" data-v-0ece22bb><span class=\"ov-icon\" data-v-0ece22bb><svg viewBox=\"0 0 24 24\" aria-hidden=\"true\" data-v-0ece22bb><rect x=\"3\" y=\"11\" width=\"18\" height=\"10\" rx=\"2\" data-v-0ece22bb></rect><path d=\"M7 11V7a5 5 0 0 1 10 0v4\" data-v-0ece22bb></path></svg></span><div data-v-0ece22bb><h3 data-v-0ece22bb>Codex</h3><p data-v-0ece22bb>授权凭证</p></div></div>", 1), d("button", {
					type: "button",
					class: "ov-link",
					"data-overview-action": "codex",
					onClick: i[1] ||= (e) => a("codex")
				}, [...i[12] ||= [w(" 查看", -1), d("svg", {
					viewBox: "0 0 24 24",
					"aria-hidden": "true"
				}, [d("path", { d: "m9 6 6 6-6 6" })], -1)]])]),
				d("div", ue, [
					d("strong", null, f(S(M)(e.codex.total)), 1),
					i[14] ||= d("span", null, "已导出凭证", -1),
					e.codexTone === "warn" ? (t(), C("em", de, "待导出")) : o("", !0)
				]),
				d("div", fe, [i[15] ||= d("span", null, "导出进度", -1), d("small", null, f(S(M)(e.codex.exported)) + " / " + f(S(M)(e.codex.total)), 1)]),
				d("div", pe, [d("i", { style: g({ width: S(P)(e.codex.exported, e.codex.total) + "%" }) }, null, 4)]),
				d("div", me, [
					d("div", null, [i[16] ||= d("span", null, "已导出", -1), d("strong", null, f(S(M)(e.codex.exported)), 1)]),
					d("div", null, [i[17] ||= d("span", null, "待导出", -1), d("strong", null, f(S(M)(e.codex.pending)), 1)]),
					d("div", null, [i[18] ||= d("span", null, "账号就绪", -1), d("strong", null, f(S(M)(e.accounts.codex_ready)), 1)])
				]),
				d("p", he, " 账号 Codex 就绪 " + f(S(M)(e.accounts.codex_ready)) + " · 覆盖 " + f(S(P)(e.accounts.codex_ready, e.accounts.active)) + "% 活跃账号 ", 1)
			]),
			d("article", ge, [d("header", _e, [i[20] ||= s("<div class=\"ov-card-title\" data-v-0ece22bb><span class=\"ov-icon\" data-v-0ece22bb><svg viewBox=\"0 0 24 24\" aria-hidden=\"true\" data-v-0ece22bb><path d=\"M12 2 2 7l10 5 10-5-10-5Z\" data-v-0ece22bb></path><path d=\"m2 12 10 5 10-5\" data-v-0ece22bb></path><path d=\"m2 17 10 5 10-5\" data-v-0ece22bb></path></svg></span><div data-v-0ece22bb><h3 data-v-0ece22bb>套餐</h3><p data-v-0ece22bb>账号套餐分布</p></div></div>", 1), d("button", {
				type: "button",
				class: "ov-link",
				"data-overview-action": "plans",
				onClick: i[2] ||= (e) => a("accounts")
			}, [...i[19] ||= [w(" 账号", -1), d("svg", {
				viewBox: "0 0 24 24",
				"aria-hidden": "true"
			}, [d("path", { d: "m9 6 6 6-6 6" })], -1)]])]), e.plans.length ? (t(), C(c, { key: 0 }, [d("div", ve, [d("strong", null, f(S(M)(e.plans.length)), 1), d("span", null, "种套餐 · " + f(S(M)(e.planTotal)) + " 个账号", 1)]), d("ul", ye, [(t(!0), C(c, null, n(e.plans, (n) => (t(), C("li", { key: n.key }, [d("div", be, [d("span", null, f(n.label), 1), d("small", null, f(S(M)(n.count)) + " · " + f(S(P)(n.count, e.planTotal)) + "%", 1)]), d("div", xe, [d("i", { style: g({ width: Math.max(4, Math.round(n.count / e.planMax * 100)) + "%" }) }, null, 4)])]))), 128))])], 64)) : (t(), C("p", Se, "还没有可用的套餐数据。"))]),
			d("article", Ce, [
				d("header", we, [i[22] ||= s("<div class=\"ov-card-title\" data-v-0ece22bb><span class=\"ov-icon\" data-v-0ece22bb><svg viewBox=\"0 0 24 24\" aria-hidden=\"true\" data-v-0ece22bb><circle cx=\"12\" cy=\"12\" r=\"9\" data-v-0ece22bb></circle><path d=\"M3 12h18\" data-v-0ece22bb></path><path d=\"M12 3c2.4 2.5 3.7 5.5 3.7 9s-1.3 6.5-3.7 9c-2.4-2.5-3.7-5.5-3.7-9S9.6 5.5 12 3Z\" data-v-0ece22bb></path></svg></span><div data-v-0ece22bb><h3 data-v-0ece22bb>代理</h3><p data-v-0ece22bb>网络出口</p></div></div>", 1), d("button", {
					type: "button",
					class: "ov-link",
					"data-overview-action": "proxy",
					onClick: i[3] ||= (e) => a("proxy-traffic")
				}, [...i[21] ||= [w(" 查看", -1), d("svg", {
					viewBox: "0 0 24 24",
					"aria-hidden": "true"
				}, [d("path", { d: "m9 6 6 6-6 6" })], -1)]])]),
				d("div", Te, [
					d("strong", null, f(S(M)(e.proxy.active_leases)), 1),
					i[23] ||= d("span", null, "活跃出口", -1),
					d("em", Ee, f(S(A)(e.proxy.platform)), 1)
				]),
				e.leases.length ? (t(), C("ul", De, [(t(!0), C(c, null, n(e.leases, (e, n) => (t(), C("li", { key: n }, [
					i[24] ||= d("i", { "aria-hidden": "true" }, null, -1),
					d("span", null, f(e.endpoint || e.exit_ip || "活跃出口"), 1),
					d("small", null, f(e.region || e.provider || ""), 1)
				]))), 128))])) : (t(), C("p", Oe, f(e.registrationProxyDisabled ? "注册代理未启用，当前没有活跃租约。" : `当前没有活跃的代理租约，新任务会走 ${S(A)(e.proxy.platform)}。`), 1)),
				e.leases.length ? (t(), C("p", ke, [w(f(e.registrationProxyDisabled ? "注册代理未启用，已有租约仍保留" : `代理平台 ${S(A)(e.proxy.platform)}`), 1), e.remainingLeases ? (t(), C(c, { key: 0 }, [w(" · 另有 " + f(e.remainingLeases) + " 个活跃出口", 1)], 64)) : o("", !0)])) : o("", !0)
			])
		], 64));
	}
}), [["__scopeId", "data-v-0ece22bb"]]), je = {
	class: "ov-card ov-card--jobs",
	"data-overview-card": "jobs",
	style: {
		"--accent": "#475569",
		"--accent-soft": "#eef1f5"
	}
}, Me = { class: "ov-card-head" }, Ne = { class: "ov-task-columns" }, Pe = { class: "ov-task-block" }, Fe = { class: "ov-mini-grid ov-mini-grid--3" }, Ie = { class: "ov-task-block" }, Le = { class: "ov-mini-grid ov-mini-grid--3" }, Re = { class: "is-ok" }, ze = { class: "is-warn" }, Be = { class: "is-danger" }, Ve = { class: "ov-task-block ov-task-block--wide" }, He = {
	key: 0,
	class: "ov-stack",
	"aria-hidden": "true"
}, Ue = {
	key: 1,
	class: "ov-stack ov-stack--empty",
	"aria-hidden": "true"
}, We = { class: "ov-stack-legend" }, Ge = {
	key: 0,
	class: "ov-stack-empty-text"
}, Ke = {
	key: 0,
	class: "ov-foot"
}, qe = /*#__PURE__*/ x(/* @__PURE__ */ e({
	__name: "DashboardJobsCard",
	props: {
		jobs: {},
		registrationDisabled: { type: Boolean },
		jobCounts: {},
		todayCounts: {},
		todayTotal: {},
		cumulative: {}
	},
	emits: ["navigate"],
	setup(e, { emit: r }) {
		let i = r, a = (e) => i("navigate", e);
		return (r, i) => (t(), C("article", je, [
			d("header", Me, [i[2] ||= s("<div class=\"ov-card-title\" data-v-9ebdedce><span class=\"ov-icon\" data-v-9ebdedce><svg viewBox=\"0 0 24 24\" aria-hidden=\"true\" data-v-9ebdedce><path d=\"M9 5h11\" data-v-9ebdedce></path><path d=\"M9 12h11\" data-v-9ebdedce></path><path d=\"M9 19h11\" data-v-9ebdedce></path><circle cx=\"4\" cy=\"5\" r=\"1\" data-v-9ebdedce></circle><circle cx=\"4\" cy=\"12\" r=\"1\" data-v-9ebdedce></circle><circle cx=\"4\" cy=\"19\" r=\"1\" data-v-9ebdedce></circle></svg></span><div data-v-9ebdedce><h3 data-v-9ebdedce>任务</h3><p data-v-9ebdedce>注册流水线与队列</p></div></div>", 1), d("button", {
				type: "button",
				class: "ov-link",
				"data-overview-action": "jobs",
				onClick: i[0] ||= (e) => a("tasks")
			}, [...i[1] ||= [w(" 任务中心", -1), d("svg", {
				viewBox: "0 0 24 24",
				"aria-hidden": "true"
			}, [d("path", { d: "m9 6 6 6-6 6" })], -1)]])]),
			d("div", Ne, [
				d("section", Pe, [i[6] ||= d("h4", null, "当前队列", -1), d("div", Fe, [
					d("div", null, [i[3] ||= d("span", null, "运行中", -1), d("strong", null, f(S(M)(e.jobCounts.running)), 1)]),
					d("div", null, [i[4] ||= d("span", null, "待处理", -1), d("strong", null, f(S(M)(e.jobCounts.pending)), 1)]),
					d("div", null, [i[5] ||= d("span", null, "停止中", -1), d("strong", null, f(S(M)(e.jobCounts.stopping)), 1)])
				])]),
				d("section", Ie, [d("h4", null, [i[7] ||= w(" 今日结果 ", -1), d("small", null, f(e.jobs.today), 1)]), d("div", Le, [
					d("div", null, [i[8] ||= d("span", null, "成功", -1), d("strong", Re, f(S(M)(e.todayCounts.success)), 1)]),
					d("div", null, [i[9] ||= d("span", null, "部分成功", -1), d("strong", ze, f(S(M)(e.todayCounts.partial_success)), 1)]),
					d("div", null, [i[10] ||= d("span", null, "失败", -1), d("strong", Be, f(S(M)(e.todayCounts.failed)), 1)])
				])]),
				d("section", Ve, [
					d("h4", null, [i[11] ||= w(" 累计结果 ", -1), d("small", null, f(S(M)(e.jobs.total)) + " 个任务", 1)]),
					e.cumulative.length ? (t(), C("div", He, [(t(!0), C(c, null, n(e.cumulative, (n) => (t(), C("i", {
						key: n.key,
						style: g({
							width: n.value / Math.max(1, e.jobs.total) * 100 + "%",
							background: n.color
						})
					}, null, 4))), 128))])) : (t(), C("div", Ue)),
					d("div", We, [(t(!0), C(c, null, n(e.cumulative, (e) => (t(), C("span", { key: e.key }, [d("i", { style: g({ background: e.color }) }, null, 4), w(f(e.label) + " " + f(S(M)(e.value)), 1)]))), 128)), e.cumulative.length ? o("", !0) : (t(), C("span", Ge, "暂无累计结果"))])
				])
			]),
			e.registrationDisabled ? (t(), C("p", Ke, "注册功能未启用，历史任务仍可查看。")) : o("", !0)
		]));
	}
}), [["__scopeId", "data-v-9ebdedce"]]), q = [
	{
		key: "eligible",
		label: "有优惠",
		color: "#5b5ce2"
	},
	{
		key: "none",
		label: "无优惠",
		color: "#8b95a7"
	},
	{
		key: "unknown",
		label: "待确认",
		color: "#c9a45c"
	}
], Je = [
	100,
	75,
	50,
	25,
	0
];
function J(e) {
	if (e == null) return null;
	let t = Number(e);
	return Number.isFinite(t) ? t : null;
}
function Y(e) {
	let t = J(e);
	return t === null ? "—" : new Intl.NumberFormat("zh-CN").format(t);
}
function X(e) {
	return e === null ? "—" : e > 0 && e < .01 ? "<0.01%" : `${new Intl.NumberFormat("zh-CN", { maximumFractionDigits: 2 }).format(e)}%`;
}
function Z(e, t) {
	if (!e || typeof e != "object" || t === null || t < 0) return null;
	let n = e, r = q.map((e) => J(n[e.key]));
	return r.some((e) => e === null || e < 0) || r.reduce((e, t) => e + (t ?? 0), 0) !== t ? null : q.map((e, t) => ({
		...e,
		count: r[t]
	}));
}
function Ye(e) {
	return e.filter((e) => {
		let t = J(e.accounts_total);
		return t !== null && t > 0;
	}).map((e, t) => {
		let n = J(e.accounts_total), r = Z(e.promotion_presence, n), i = r && n !== null && n > 0 ? r.map((e) => ({
			...e,
			percent: e.count / n * 100
		})) : [], a = i.find((e) => e.key === "eligible")?.count ?? null;
		return {
			row: e,
			index: t,
			total: n,
			segments: i,
			share: a !== null && n ? a / n * 100 : null
		};
	});
}
function Xe(e) {
	let t = Math.max(0, ...e.map((e) => e.total ?? 0)), n = Math.max(1, Math.ceil(t / 4));
	return {
		axisMax: n * 4,
		axisTicks: [
			4,
			3,
			2,
			1,
			0
		].map((e) => e * n)
	};
}
function Ze(e) {
	return e.flatMap((t) => t.share === null || !e.length ? [] : [{
		date: t.row.date,
		share: t.share,
		left: (t.index + .5) / e.length * 100,
		top: 100 - t.share
	}]);
}
function Qe(e) {
	let t = [], n = [];
	for (let r of e) r.share === null || !e.length ? (n.length && t.push(n), n = []) : n.push({
		left: (r.index + .5) / e.length * 100,
		top: 100 - r.share
	});
	return n.length && t.push(n), t.filter((e) => e.length > 1).map((e) => e.map((e) => `${e.left},${e.top}`).join(" "));
}
function $e(e) {
	let t = /* @__PURE__ */ new Map();
	for (let n of e) for (let e of n.segments) t.set(e.key, (t.get(e.key) || 0) + e.count);
	return q.filter((e) => (t.get(e.key) || 0) > 0);
}
function Q(e) {
	let t = [`${e.row.date}，账号总数 ${Y(e.total)}`];
	return e.segments.length ? (t.push(...e.segments.map((e) => `${e.label} ${Y(e.count)} 个，占比 ${X(e.percent)}`)), t.push(`优惠占比 ${X(e.share)}`)) : t.push("优惠数据待查"), t.push("点击选择日期"), t.join("，");
}
function et(e) {
	let t = e?.summary;
	if (!t) return null;
	let n = J(t.accounts_total), r = Z(t.promotion_presence, n), i = r?.find((e) => e.key === "eligible")?.count ?? null;
	return {
		total: n,
		values: r,
		share: i !== null && n ? i / n * 100 : null
	};
}
// src/features/dashboard/DailyRegistrationChart.vue?vue&type=script&setup=true&lang.ts
var tt = { class: "daily-chart-card" }, nt = { class: "daily-section-heading" }, rt = { class: "daily-chart-note" }, it = { key: 0 }, at = { key: 1 }, ot = { key: 2 }, st = { key: 3 }, ct = { key: 4 }, lt = {
	key: 0,
	class: "daily-legend",
	"aria-label": "图例"
}, ut = { key: 0 }, dt = {
	class: "daily-chart-axis daily-chart-axis--left",
	"data-daily-axis": ""
}, ft = { "aria-hidden": "true" }, pt = { class: "daily-chart-scroll" }, mt = {
	class: "daily-chart-grid",
	"aria-hidden": "true"
}, ht = {
	key: 0,
	class: "daily-share-overlay",
	"aria-hidden": "true"
}, gt = {
	viewBox: "0 0 100 100",
	preserveAspectRatio: "none"
}, _t = ["points"], vt = ["points"], yt = ["data-daily-share-point", "title"], bt = [
	"data-daily-bar",
	"aria-label",
	"title",
	"aria-pressed",
	"tabindex",
	"onClick",
	"onFocus",
	"onKeydown"
], xt = { class: "daily-bar-head" }, St = { "data-daily-account-total": "" }, Ct = {
	key: 0,
	class: "is-empty"
}, wt = {
	key: 1,
	"data-daily-share-label": ""
}, Tt = {
	key: 2,
	class: "is-pending"
}, Et = {
	class: "daily-quantity-track",
	"aria-hidden": "true"
}, Dt = ["data-daily-segment"], Ot = { class: "daily-date-label" }, kt = {
	key: 0,
	class: "daily-chart-axis daily-chart-axis--right",
	"data-daily-share-axis": ""
}, At = { "aria-hidden": "true" }, jt = {
	key: 0,
	class: "daily-scroll-hint"
}, Mt = /*#__PURE__*/ x(/* @__PURE__ */ e({
	__name: "DailyRegistrationChart",
	props: {
		chartRows: {},
		hiddenDataDays: {},
		selectedDate: {}
	},
	emits: ["select"],
	setup(e, { emit: r }) {
		let i = e, a = r, s = h(() => Xe(i.chartRows)), u = h(() => s.value.axisMax), p = h(() => s.value.axisTicks), m = h(() => Ze(i.chartRows)), _ = h(() => Qe(i.chartRows)), v = h(() => $e(i.chartRows)), y = h(() => m.value.length > 0);
		function b(e) {
			return Math.max(0, Math.min(100, (e ?? 0) / u.value * 100));
		}
		function x(e, t) {
			let n = i.chartRows, r;
			if (e.key === "ArrowRight") r = Math.min(n.length - 1, t + 1);
			else if (e.key === "ArrowLeft") r = Math.max(0, t - 1);
			else if (e.key === "Home") r = 0;
			else if (e.key === "End") r = n.length - 1;
			else return;
			e.preventDefault();
			let o = n[r]?.row;
			if (!o) return;
			a("select", o.date);
			let s = e.currentTarget.parentElement?.querySelectorAll("[data-daily-bar]");
			s?.[r]?.focus({ preventScroll: !0 }), s?.[r]?.scrollIntoView?.({
				block: "nearest",
				inline: "nearest"
			});
		}
		return (r, i) => (t(), C("div", tt, [
			d("div", nt, [d("div", null, [i[1] ||= d("h3", { id: "daily-combined-title" }, "每日账号数与优惠占比", -1), d("p", rt, [
				d("span", null, [i[0] ||= w("柱形：账号数", -1), v.value.length ? (t(), C(c, { key: 0 }, [w("（按优惠拆分）")], 64)) : o("", !0)]),
				y.value ? (t(), C("span", it, "柱顶：账号数 / 优惠占比")) : (t(), C("span", at, "柱顶：账号数")),
				y.value ? (t(), C("span", ot, "折线：优惠占比")) : o("", !0),
				y.value ? (t(), C("span", st, "占比 = 有优惠 ÷ 总账号")) : o("", !0),
				e.hiddenDataDays > 0 ? (t(), C("span", ct, "仅显示有账号的日期")) : o("", !0)
			])]), v.value.length || y.value ? (t(), C("div", lt, [(t(!0), C(c, null, n(v.value, (e) => (t(), C("span", { key: e.key }, [d("i", { style: g({ background: e.color }) }, null, 4), w(f(e.label), 1)]))), 128)), y.value ? (t(), C("span", ut, [...i[2] ||= [d("i", { class: "is-line" }, null, -1), w("优惠占比", -1)]])) : o("", !0)])) : o("", !0)]),
			d("div", {
				class: l(["daily-combo-chart", { "has-share": y.value }]),
				role: "group",
				"aria-label": "每日账号数与优惠占比组合图"
			}, [
				d("div", dt, [i[3] ||= d("span", null, "账号数", -1), d("div", ft, [(t(!0), C(c, null, n(p.value, (e) => (t(), C("span", {
					key: e,
					"data-daily-axis-tick": ""
				}, f(S(Y)(e)), 1))), 128))])]),
				d("div", pt, [d("div", {
					class: "daily-quantity-plot",
					style: g({
						gridTemplateColumns: `repeat(${e.chartRows.length},minmax(80px,1fr))`,
						minWidth: `${e.chartRows.length * 80}px`
					})
				}, [
					d("div", mt, [(t(!0), C(c, null, n(p.value, (e) => (t(), C("i", { key: e }))), 128))]),
					y.value ? (t(), C("div", ht, [(t(), C("svg", gt, [(t(!0), C(c, null, n(_.value, (e, n) => (t(), C(c, { key: n }, [d("polyline", {
						class: "daily-share-line-halo",
						points: e,
						"vector-effect": "non-scaling-stroke"
					}, null, 8, _t), d("polyline", {
						class: "daily-share-line",
						points: e,
						"vector-effect": "non-scaling-stroke"
					}, null, 8, vt)], 64))), 128))])), (t(!0), C(c, null, n(m.value, (e) => (t(), C("i", {
						key: e.date,
						"data-daily-share-point": e.date,
						class: "daily-share-dot",
						style: g({
							left: `${e.left}%`,
							top: `${e.top}%`
						}),
						title: `${e.date} 有优惠 ${S(X)(e.share)}`
					}, null, 12, yt))), 128))])) : o("", !0),
					(t(!0), C(c, null, n(e.chartRows, (r, i) => (t(), C("button", {
						key: r.row.date,
						type: "button",
						class: l(["daily-bar-column", {
							selected: r.row.date === e.selectedDate,
							"is-empty": r.total === 0
						}]),
						"data-daily-bar": r.row.date,
						"aria-label": S(Q)(r),
						title: S(Q)(r),
						"aria-pressed": r.row.date === e.selectedDate,
						tabindex: r.row.date === e.selectedDate ? 0 : -1,
						onClick: (e) => a("select", r.row.date),
						onFocus: (e) => a("select", r.row.date),
						onKeydown: (e) => x(e, i)
					}, [
						d("span", xt, [d("strong", St, f(S(Y)(r.total)), 1), r.total === 0 ? (t(), C("em", Ct, "无账号")) : r.share === null ? (t(), C("em", Tt, "待确认")) : (t(), C("em", wt, f(S(X)(r.share)), 1))]),
						d("span", Et, [r.segments.length ? (t(), C("span", {
							key: 0,
							class: "daily-stack",
							"data-daily-quantity": "",
							style: g({ height: `${b(r.total)}%` })
						}, [(t(!0), C(c, null, n(r.segments.filter((e) => e.count > 0), (e) => (t(), C("i", {
							key: e.key,
							"data-daily-segment": e.key,
							style: g({
								height: `${e.percent}%`,
								backgroundColor: e.color
							})
						}, null, 12, Dt))), 128))], 4)) : (t(), C("span", {
							key: 1,
							class: "daily-stack daily-stack--neutral",
							"data-daily-quantity": "",
							"data-daily-neutral": "",
							style: g({ height: `${b(r.total)}%` })
						}, null, 4))]),
						d("span", Ot, f(r.row.date.slice(5)), 1)
					], 42, bt))), 128))
				], 4)]),
				y.value ? (t(), C("div", kt, [i[4] ||= d("span", null, "优惠占比", -1), d("div", At, [(t(!0), C(c, null, n(S(Je), (e) => (t(), C("span", { key: e }, f(e) + "%", 1))), 128))])])) : o("", !0)
			], 2),
			e.chartRows.length > 3 ? (t(), C("p", jt, "左右滑动查看全部日期")) : o("", !0)
		]));
	}
}), [["__scopeId", "data-v-42c109d7"]]), Nt = {
	class: "daily-stats",
	"aria-labelledby": "daily-registration-title"
}, Pt = { class: "daily-stats-head" }, Ft = { class: "daily-stats-meta" }, It = { "data-daily-range": "" }, Lt = {
	class: "daily-stats-controls",
	role: "group",
	"aria-label": "统计日期范围"
}, Rt = [
	"data-daily-range-3",
	"data-daily-range-7",
	"data-daily-range-30",
	"aria-pressed",
	"onClick"
], zt = ["aria-pressed"], Bt = {
	key: 0,
	class: "daily-stats-error",
	"data-daily-error": "",
	role: "alert"
}, Vt = ["disabled"], Ht = {
	key: 1,
	class: "daily-stats-stale",
	"data-daily-stale": "",
	role: "status"
}, Ut = {
	key: 2,
	class: "daily-stats-loading",
	"aria-live": "polite"
}, Wt = {
	key: 1,
	class: "daily-stats-empty"
}, Gt = {
	key: 2,
	class: "daily-stats-summary",
	"data-daily-summary": ""
}, Kt = { key: 0 }, qt = { key: 1 }, $ = /*#__PURE__*/ x(/* @__PURE__ */ e({
	__name: "DailyRegistrationStats",
	props: { state: {} },
	setup(e) {
		let r = e, i = v(r.state.requestedRange ? r.state.requestedRange.recentDataDays === void 0 ? "custom" : String(r.state.requestedRange.recentDataDays) : r.state.data?.recent_data_days ? String(r.state.data.recent_data_days) : "3"), s = v(""), p = v(""), m = v(""), g = h(() => Array.isArray(r.state.data?.rows) ? r.state.data.rows : []), _ = h(() => Ye(g.value)), x = h(() => g.value.length - _.value.length), T = h(() => ({
			from: r.state.data?.date_from || g.value[0]?.date || "",
			to: r.state.data?.date_to || g.value[g.value.length - 1]?.date || ""
		})), E = h(() => {
			if (!T.value.from || !T.value.to) return r.state.data ? "暂无有账号数据的日期" : "日期范围待返回";
			let e = `${T.value.from} 至 ${T.value.to}`;
			return r.state.data?.recent_data_days ? `${e} · 实际 ${r.state.data.data_day_count ?? _.value.length} 个有数据日` : e;
		}), D = h(() => r.state.data?.cohort_basis_label || "按账号首次入库日期统计"), O = h(() => r.state.updatedAt ? `更新于 ${new Date(r.state.updatedAt).toLocaleString("zh-CN", {
			month: "2-digit",
			day: "2-digit",
			hour: "2-digit",
			minute: "2-digit",
			hour12: !1,
			timeZone: "Asia/Shanghai"
		})}` : r.state.loading ? "正在读取…" : "尚未读取"), k = h(() => r.state.error && r.state.data ? `${r.state.error}，当前仍显示上次成功的统计。` : r.state.error), A = h(() => et(r.state.data));
		function j(e) {
			m.value = e;
		}
		function M(e) {
			i.value = e, r.state.load({ recentDataDays: Number(e) });
		}
		function N() {
			i.value = "custom", s.value = r.state.displayedRange?.from || T.value.from, p.value = r.state.displayedRange?.to || T.value.to;
		}
		function P() {
			i.value === "custom" && s.value && p.value && s.value <= p.value && r.state.load({
				from: s.value,
				to: p.value
			});
		}
		return a(() => r.state.requestedRange, (e) => {
			e && (i.value = e.recentDataDays === void 0 ? "custom" : String(e.recentDataDays));
		}), a(_, (e) => {
			e.some((e) => e.row.date === m.value) || (m.value = e[0]?.row.date || "");
		}, { immediate: !0 }), (r, a) => (t(), C("section", Nt, [
			d("header", Pt, [d("div", null, [a[3] ||= d("h2", { id: "daily-registration-title" }, "每日账号注册与优惠", -1), d("p", null, "北京时间 · " + f(D.value) + " · 包含归档账号", 1)]), d("div", Ft, [d("span", It, f(E.value), 1), d("span", null, f(O.value), 1)])]),
			d("div", Lt, [
				(t(), C(c, null, n([
					"3",
					"7",
					"30"
				], (e) => d("button", {
					key: e,
					type: "button",
					"data-daily-range-3": e === "3" ? "" : void 0,
					"data-daily-range-7": e === "7" ? "" : void 0,
					"data-daily-range-30": e === "30" ? "" : void 0,
					class: l({ active: i.value === e }),
					"aria-pressed": i.value === e,
					onClick: (t) => M(e)
				}, " 最近 " + f(e) + " 个有数据日 ", 11, Rt)), 64)),
				d("button", {
					type: "button",
					"data-daily-range-custom": "",
					class: l({ active: i.value === "custom" }),
					"aria-pressed": i.value === "custom",
					onClick: N
				}, " 自定义 ", 10, zt),
				i.value === "custom" ? (t(), C(c, { key: 0 }, [d("label", null, [a[4] ||= w("开始日期", -1), b(d("input", {
					"onUpdate:modelValue": a[0] ||= (e) => s.value = e,
					"aria-label": "开始日期",
					type: "date",
					onChange: P
				}, null, 544), [[y, s.value]])]), d("label", null, [a[5] ||= w("结束日期", -1), b(d("input", {
					"onUpdate:modelValue": a[1] ||= (e) => p.value = e,
					"aria-label": "结束日期",
					type: "date",
					onChange: P
				}, null, 544), [[y, p.value]])])], 64)) : o("", !0)
			]),
			e.state.error ? (t(), C("div", Bt, [d("span", null, f(k.value), 1), d("button", {
				type: "button",
				"data-daily-retry": "",
				disabled: e.state.loading,
				onClick: a[2] ||= (t) => e.state.load()
			}, " 重试 ", 8, Vt)])) : o("", !0),
			e.state.data && !e.state.scopeCurrent ? (t(), C("div", Ht, f(e.state.loading ? "正在读取新日期范围，当前仍显示上一成功范围。" : "新日期范围读取失败，当前仍显示上一成功范围，请重试。"), 1)) : o("", !0),
			e.state.loading && !e.state.data ? (t(), C("div", Ut, " 正在读取每日账号与优惠统计… ")) : e.state.data ? (t(), C(c, { key: 3 }, [_.value.length ? (t(), u(Mt, {
				key: 0,
				"chart-rows": _.value,
				"hidden-data-days": x.value,
				"selected-date": m.value,
				onSelect: j
			}, null, 8, [
				"chart-rows",
				"hidden-data-days",
				"selected-date"
			])) : (t(), C("p", Wt, "所选日期暂无账号统计。")), A.value ? (t(), C("div", Gt, [a[6] ||= d("strong", null, "区间汇总", -1), A.value.values ? (t(), C("span", Kt, "账号 " + f(S(Y)(A.value.total)) + " · 有优惠 " + f(S(Y)(A.value.values[0]?.count)) + "（" + f(S(X)(A.value.share)) + "） · 无优惠 " + f(S(Y)(A.value.values[1]?.count)) + " · 待确认 " + f(S(Y)(A.value.values[2]?.count)), 1)) : (t(), C("span", qt, "账号 " + f(S(Y)(A.value.total)) + " · 优惠数据待查", 1))])) : o("", !0)], 64)) : o("", !0)
		]));
	}
}), [["__scopeId", "data-v-2188b78c"]]), Jt = { class: "ov-section-head" }, Yt = { class: "ov-section-actions" }, Xt = { class: "ov-updated" }, Zt = ["disabled"], Qt = {
	key: 0,
	class: "ov-error",
	role: "alert"
}, $t = {
	key: 1,
	class: "ov-alerts",
	"aria-label": "需要关注"
}, en = ["onClick"], tn = {
	key: 2,
	class: "ov-skeleton",
	"aria-label": "正在读取总览"
}, nn = {
	key: 3,
	class: "ov-pulse",
	"aria-label": "服务脉搏"
}, rn = ["title", "onClick"], an = { class: "ov-pulse-top" }, on = { class: "ov-pulse-badge" }, sn = {
	key: 4,
	class: "ov-grid"
}, cn = /*#__PURE__*/ x(/* @__PURE__ */ e({
	__name: "DashboardPage",
	props: {
		api: {},
		deps: {}
	},
	setup(e, { expose: a }) {
		let s = e, u = j(s.api, s.deps), { data: p, caps: g, daily: _, dailyLoading: y, dailyError: b, dailyUpdatedAt: x, dailyRequestedRange: T, dailyDisplayedRange: E, dailyScopeCurrent: D, loading: O, error: k, updatedAt: A } = u, M = v(!1);
		r(() => {
			M.value = !0;
		});
		let N = h(() => I(p.value, g.value)), P = h(() => A.value ? `数据更新 ${new Date(A.value).toLocaleTimeString("zh-CN", { hour12: !1 })}` : O.value ? "正在读取…" : "尚未读取"), F = (e) => s.deps.onNavigate?.(e), L = h(() => ({
			data: _.value,
			loading: y.value,
			error: b.value,
			updatedAt: x.value,
			requestedRange: T.value,
			displayedRange: E.value,
			scopeCurrent: D.value,
			load: u.loadDaily
		}));
		return a({
			load: u.load,
			setVisible: u.setVisible,
			openCustomizer: () => {},
			closeCustomizer: () => {},
			resetLayout: () => {}
		}), (e, r) => (t(), C("div", { class: l(["ov-page", { "is-mounted": M.value }]) }, [
			d("div", Jt, [d("div", Yt, [d("span", Xt, [r[2] ||= d("i", { "aria-hidden": "true" }, null, -1), w(f(P.value), 1)]), d("button", {
				type: "button",
				class: "ov-refresh ui-refresh-button",
				disabled: S(O),
				onClick: r[0] ||= (e) => S(u).load()
			}, [r[3] ||= d("svg", {
				viewBox: "0 0 24 24",
				"aria-hidden": "true"
			}, [d("path", { d: "M20 11a8 8 0 1 0-2.3 6.7" }), d("path", { d: "M20 4v7h-7" })], -1), w(" " + f(S(O) ? "刷新中" : "刷新"), 1)], 8, Zt)])]),
			S(k) ? (t(), C("div", Qt, [d("div", null, [r[4] ||= d("strong", null, "总览加载失败", -1), d("span", null, f(S(k)), 1)]), d("button", {
				type: "button",
				onClick: r[1] ||= (e) => S(u).load()
			}, "重试")])) : o("", !0),
			N.value.alerts.length ? (t(), C("section", $t, [(t(!0), C(c, null, n(N.value.alerts, (e) => (t(), C("article", {
				key: e.text,
				class: l(["ov-alert", `is-${e.tone}`])
			}, [
				r[5] ||= d("svg", {
					viewBox: "0 0 24 24",
					"aria-hidden": "true"
				}, [
					d("path", { d: "M12 9v4" }),
					d("path", { d: "M12 17h.01" }),
					d("path", { d: "M10.3 3.9 1.8 18a2 2 0 0 0 1.7 3h17a2 2 0 0 0 1.7-3L13.7 3.9a2 2 0 0 0-3.4 0Z" })
				], -1),
				d("p", null, f(e.text), 1),
				d("button", {
					type: "button",
					onClick: (t) => F(e.tab)
				}, f(e.label), 9, en)
			], 2))), 128))])) : o("", !0),
			!S(p) && S(O) ? (t(), C("section", tn, [...r[6] ||= [d("div", { class: "ov-skeleton-pulse" }, null, -1), d("div", { class: "ov-skeleton-grid" }, [
				d("i"),
				d("i"),
				d("i"),
				d("i")
			], -1)]])) : o("", !0),
			S(p) ? (t(), C("nav", nn, [(t(!0), C(c, null, n(N.value.pulse, (e) => (t(), C("button", {
				key: e.id,
				type: "button",
				class: l(["ov-pulse-item", [`is-${e.tone}`, { "is-zero": e.value === "0" }]]),
				title: `${e.label} · ${e.hint}`,
				onClick: (t) => F(e.tab)
			}, [d("span", an, [r[7] ||= d("i", { "aria-hidden": "true" }, null, -1), w(f(e.label), 1)]), d("span", on, [d("strong", null, f(e.badge), 1)])], 10, rn))), 128))])) : o("", !0),
			i($, { state: L.value }, null, 8, ["state"]),
			S(p) ? (t(), C("div", sn, [
				i(ne, m(N.value.emailCard, { onNavigate: F }), null, 16),
				i(Ae, m(N.value.inventoryCards, { onNavigate: F }), null, 16),
				i(qe, m(N.value.jobsCard, { onNavigate: F }), null, 16)
			])) : o("", !0)
		], 2));
	}
}), [["__scopeId", "data-v-82cc9749"]]);
// src/api/dashboard.ts
async function ln(e, t) {
	if (!t) return e;
	t.throwIfAborted();
	let n, r = new Promise((e, r) => {
		n = () => r(t.reason), t.addEventListener("abort", n, { once: !0 });
	});
	try {
		return await Promise.race([e, r]);
	} finally {
		t.removeEventListener("abort", n);
	}
}
function un(e = (e, t) => D(e, t), t) {
	let n = (t, n) => e(t, n ? { signal: n } : void 0);
	return {
		dashboard: (e) => n("/api/dashboard", e),
		registrationDaily: (e, t) => {
			let r = new URLSearchParams();
			e?.recentDataDays === void 0 ? (e?.from && r.set("date_from", e.from), e?.to && r.set("date_to", e.to)) : r.set("recent_data_days", String(e.recentDataDays));
			let i = r.toString() ? `?${r.toString()}` : "";
			return n(`/api/dashboard/registration-daily${i}`, t);
		},
		async capabilities(e) {
			let r = t?.();
			if (!r) return n("/api/capabilities", e);
			let i = await ln(r, e);
			if (typeof i != "object" || !i || !("ok" in i) || i.ok !== !0) throw new O("能力检查返回无效数据", 200);
			return i;
		}
	};
}
// src/dashboard.ts
function dn(e, t = {}) {
	let n = _(cn, {
		api: t.api || un(void 0, t.pendingCapabilities),
		deps: t
	}), r = n.mount(e);
	return {
		setVisible: r.setVisible,
		load: r.load,
		openCustomizer: r.openCustomizer,
		closeCustomizer: r.closeCustomizer,
		resetLayout: r.resetLayout,
		destroy: () => n.unmount()
	};
}
export { dn as mountDashboard };
