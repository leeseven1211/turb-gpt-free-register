import { C as e, F as t, H as n, K as r, L as i, M as a, S as o, _ as s, b as c, d as l, dt as u, h as d, j as f, k as p, lt as m, m as h, mt as g, n as _, o as v, pt as y, t as b, tt as x, v as S, x as C } from "./_plugin-vue_export-helper-DEroNXrJ.js";
import { r as w, t as T } from "./client-B5R_MNgP.js";
// src/features/dashboard/useDashboard.ts
var E = 2e4;
function D(e) {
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
function O(e, t = {}) {
	let r = x(null), i = x({}), o = x(null), s = x(!1), c = x(""), l = x(null), u = x({ recentDataDays: 3 }), d = x(null), p = x(""), m = x(!1), g = x(""), _ = x(null), v = x(!!t.visible), y = x(!1), b, S, C, w, T, D = "", O = !1, k = !1, A = 0, j = 0, M = { recentDataDays: 3 }, N = (e) => e.recentDataDays === void 0 ? JSON.stringify([
		"custom",
		e.from || "",
		e.to || ""
	]) : JSON.stringify(["recent", e.recentDataDays]);
	function P(t) {
		if (k || !v.value || document.hidden || !e.registrationDaily) return Promise.resolve();
		let n = t === void 0 ? M : { ...t }, r = N(n);
		if (T && D === r) return T;
		M = n, u.value = n;
		let i = ++j;
		C?.abort(), C = new AbortController(), s.value = !0, c.value = "";
		let a = C.signal, f = (async () => {
			try {
				let t = await e.registrationDaily?.(n, a);
				if (i !== j || !v.value || document.hidden) return;
				if (!t || t.ok === !1) throw Error(t?.message || "每日注册统计读取失败");
				o.value = t, d.value = {
					from: typeof t.date_from == "string" ? t.date_from : void 0,
					to: typeof t.date_to == "string" ? t.date_to : void 0,
					...n.recentDataDays === void 0 ? {} : { recentDataDays: n.recentDataDays }
				}, p.value = r, l.value = typeof t.updated_at == "string" ? t.updated_at : (/* @__PURE__ */ new Date()).toISOString();
			} catch (e) {
				i === j && !String(e?.name || "").includes("Abort") && (c.value = e?.message || "每日注册统计读取失败");
			} finally {
				i === j && (s.value = !1, T = void 0);
			}
		})();
		return T = f, D = r, f;
	}
	function F(e) {
		k || v.value === !!e || (v.value = !!e, A++, j++, S?.abort(), C?.abort(), w = void 0, T = void 0, O = !1, v.value ? (I(), L(!0)) : (b && window.clearInterval(b), b = void 0, m.value = !1, s.value = !1, D = ""));
	}
	function I() {
		b && window.clearInterval(b), b = window.setInterval(() => void L(!0), E);
	}
	function L(n = !1) {
		if (k || !v.value || document.hidden) return Promise.resolve();
		let a = n && y.value;
		if (w) return !a && O && (m.value = !0), w;
		P();
		let o = ++A;
		S?.abort(), S = new AbortController(), O = !0, a || (m.value = !0), n || (g.value = "");
		let s = S.signal, c = () => o === A && v.value && !document.hidden, l = (async () => {
			try {
				let n = await e.dashboard(s);
				if (!c()) return;
				r.value = n, y.value = !0, g.value = "", _.value = Date.now(), t.onReady?.();
			} catch (e) {
				c() && !String(e?.name || "").includes("Abort") && (g.value = e?.message || "总览加载失败");
			} finally {
				o === A && (O = !1, m.value = !1);
			}
		})(), u = (async () => {
			try {
				let n = await e.capabilities(s);
				if (!c() || n == null) return;
				i.value = n || {}, t.onCapabilities?.(i.value);
			} catch {}
		})(), d = Promise.allSettled([l, u]).then(() => {
			o === A && (w = void 0);
		});
		return w = d, d;
	}
	let R = () => {
		!document.hidden && v.value ? L(!0) : (A++, j++, S?.abort(), C?.abort(), w = void 0, T = void 0, D = "", O = !1, m.value = !1, s.value = !1);
	};
	a(() => {
		document.addEventListener("visibilitychange", R), v.value && (I(), L());
	}), f(() => {
		k = !0, v.value = !1, A++, j++, w = void 0, T = void 0, D = "", O = !1, m.value = !1, s.value = !1, document.removeEventListener("visibilitychange", R), S?.abort(), C?.abort(), b && window.clearInterval(b), b = void 0;
	}), n(() => t.visible, (e) => F(!!e));
	let z = h(() => !!r.value);
	return {
		data: r,
		caps: i,
		daily: o,
		dailyLoading: s,
		dailyError: c,
		dailyUpdatedAt: l,
		dailyRequestedRange: u,
		dailyDisplayedRange: d,
		dailyScopeCurrent: h(() => !o.value || !u.value || N(u.value) === p.value),
		loading: m,
		error: g,
		updatedAt: _,
		visible: v,
		hasData: z,
		load: L,
		loadDaily: P,
		setVisible: F
	};
}
// src/features/dashboard/dashboardViewModel.ts
var k = (e) => new Intl.NumberFormat("zh-CN").format(Number(e || 0)), A = (e) => Number(e || 0), j = (e, t) => {
	let n = A(t);
	return n > 0 ? Math.max(0, Math.min(100, Math.round(A(e) / n * 100))) : 0;
}, M = {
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
function N(e, t) {
	let n = e?.accounts || {}, r = e?.email?.supply || {}, i = (Array.isArray(r?.sources) ? r.sources : Array.isArray(e?.email?.sources) ? e.email.sources : []).filter((e) => e?.kind === "local_pool"), a = i.filter((e) => A(e.total) > 0 || A(e.available) > 0), o = Math.max(0, i.length - a.length), s = r?.status === "error" ? "读取失败" : A(r?.available), c = r?.status === "error" ? "—" : k(s), l = A(r?.total), u = A(r?.used), d = A(r?.failed) + A(r?.disabled), f = r?.status === "error" ? "danger" : l > 0 && A(r?.available) === 0 ? "warn" : A(r?.available) > 0 ? "ok" : "idle", p = r?.status === "error" ? "读取失败" : l === 0 ? "未配置" : A(r?.available) === 0 ? "库存耗尽" : "库存正常", m = e?.codex || {}, h = A(m.pending) > 0 ? "warn" : A(m.total) > 0 ? "ok" : "idle", g = Object.entries(n?.plans || {}).map(([e, t]) => ({
		key: e,
		label: M[e] || e,
		count: A(t)
	})).sort((e, t) => t.count - e.count), _ = Math.max(1, ...g.map((e) => e.count)), v = g.reduce((e, t) => e + t.count, 0), y = e?.jobs || {}, b = t?.features?.register?.enabled === !1, x = { ...y?.counts || {} }, S = { ...y?.today_counts || {} }, C = A(x.pending) + A(x.running) + A(x.stopping), w = A(S.success) + A(S.partial_success) + A(S.failed), T = [
		{
			key: "success",
			label: "成功",
			value: A(x.success),
			color: "#1f9d75"
		},
		{
			key: "partial_success",
			label: "部分成功",
			value: A(x.partial_success),
			color: "#d99a2b"
		},
		{
			key: "failed",
			label: "失败",
			value: A(x.failed),
			color: "#d9534f"
		},
		{
			key: "cancelled",
			label: "停止/取消",
			value: A(x.stopped) + A(x.cancelled),
			color: "#98a2b3"
		}
	].filter((e) => e.value > 0), E = C > 0 ? "active" : A(S.failed) > 0 ? "warn" : "idle", O = e?.proxy || {}, j = Array.isArray(O.leases) ? O.leases.slice(0, 3) : [], N = Math.max(0, A(O.active_leases) - j.length), P = t?.proxy?.registration?.enabled === !1, F = A(O.active_leases) > 0 ? "ok" : "idle", I = [
		{
			id: "email",
			label: "邮箱",
			value: c,
			badge: r?.status === "error" ? "读取失败" : A(r?.available) === 0 ? "库存耗尽" : `${c} 可用`,
			hint: A(r?.available) === 0 ? "库存耗尽" : `邮箱总量 ${k(l)}`,
			tone: f,
			tab: "outlook"
		},
		{
			id: "accounts",
			label: "账号",
			value: k(n.active),
			badge: `${k(n.active)} 活跃`,
			hint: `归档 ${k(n.archived)}`,
			tone: "ok",
			tab: "accounts"
		},
		{
			id: "codex",
			label: "Codex",
			value: k(m.total),
			badge: A(m.pending) > 0 ? `待导 ${k(m.pending)}` : `${k(m.total)} 凭证`,
			hint: `待导出 ${k(m.pending)}`,
			tone: h,
			tab: "codex"
		},
		{
			id: "plans",
			label: "套餐",
			value: k(g.length),
			badge: `${k(g.length)} 类`,
			hint: `${k(v)} 个已归类`,
			tone: "ok",
			tab: "accounts"
		},
		{
			id: "proxy",
			label: "代理",
			value: k(O.active_leases),
			badge: A(O.active_leases) > 0 ? `${k(O.active_leases)} 出口` : D(O.platform),
			hint: D(O.platform),
			tone: F,
			tab: "proxy-traffic"
		},
		{
			id: "jobs",
			label: "任务",
			value: k(C),
			badge: C > 0 ? `运行 ${k(C)}` : A(S.failed) > 0 ? `异常 ${k(S.failed)}` : "空闲",
			hint: `累计 ${k(y.total)}`,
			tone: E,
			tab: "tasks"
		}
	], L = [];
	return r?.status === "error" ? L.push({
		tone: "danger",
		text: "邮箱池统计读取失败，暂时无法判断可用库存。",
		tab: "outlook",
		label: "检查邮箱池"
	}) : l > 0 && A(r?.available) === 0 && L.push({
		tone: "warning",
		text: `邮箱池已用完（已用 ${k(u)} / 邮箱总量 ${k(l)}），新的注册任务取不到邮箱。`,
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
			proxy: O,
			leases: j,
			remainingLeases: N,
			registrationProxyDisabled: P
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
var P = {
	class: "ov-card ov-card--email",
	"data-overview-card": "email",
	style: {
		"--accent": "#1f9d75",
		"--accent-soft": "#e7f6f0"
	}
}, F = { class: "ov-card-head" }, I = { class: "ov-figure" }, L = { class: "ov-mini-grid ov-mini-grid--3" }, R = {
	key: 0,
	class: "ov-bars"
}, z = { class: "ov-bar-label" }, B = {
	key: 1,
	class: "ov-empty"
}, V = {
	key: 2,
	class: "ov-foot"
}, H = {
	key: 3,
	class: "ov-foot"
}, U = /*#__PURE__*/ b(/* @__PURE__ */ e({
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
	setup(e, { emit: n }) {
		let r = n, a = (e) => r("navigate", e);
		return (n, r) => (t(), S("article", P, [
			d("header", F, [r[2] ||= c("<div class=\"ov-card-title\" data-v-245b9765><span class=\"ov-icon\" data-v-245b9765><svg viewBox=\"0 0 24 24\" aria-hidden=\"true\" data-v-245b9765><rect x=\"3\" y=\"5\" width=\"18\" height=\"14\" rx=\"2\" data-v-245b9765></rect><path d=\"m3 7 9 6 9-6\" data-v-245b9765></path></svg></span><div data-v-245b9765><h3 data-v-245b9765>邮箱池</h3><p data-v-245b9765>本地库存与来源</p></div></div>", 1), d("button", {
				type: "button",
				class: "ov-link",
				"data-overview-action": "email",
				onClick: r[0] ||= (e) => a("outlook")
			}, [...r[1] ||= [C("管理", -1), d("svg", {
				viewBox: "0 0 24 24",
				"aria-hidden": "true"
			}, [d("path", { d: "m9 6 6 6-6 6" })], -1)]])]),
			d("div", I, [
				d("strong", { class: u({ "is-danger": e.emailTone === "warn" }) }, g(e.emailNumber), 3),
				r[3] ||= d("span", null, "可用", -1),
				e.emailTone === "ok" ? s("", !0) : (t(), S("em", {
					key: 0,
					class: u(["ov-chip", `is-${e.emailTone}`])
				}, g(e.emailChip), 3))
			]),
			d("div", L, [
				d("div", null, [r[4] ||= d("span", null, "邮箱总量", -1), d("strong", null, g(m(k)(e.emailTotal)), 1)]),
				d("div", null, [r[5] ||= d("span", null, "已使用", -1), d("strong", null, g(m(k)(e.emailUsed)), 1)]),
				d("div", null, [r[6] ||= d("span", null, "停用 / 失败", -1), d("strong", null, g(m(k)(e.emailBroken)), 1)])
			]),
			e.emailSources.length ? (t(), S("ul", R, [(t(!0), S(l, null, i(e.emailSources, (e) => (t(), S("li", { key: e.source }, [d("div", z, [d("span", null, g(e.label), 1), d("small", null, g(m(A)(e.available) === 0 ? "已用尽" : `可用 ${m(k)(e.available)}`) + " / " + g(m(k)(e.total)), 1)]), d("div", { class: u(["ov-bar", { "is-spent": m(A)(e.available) === 0 && m(A)(e.total) > 0 }]) }, [d("i", { style: y({ width: m(j)(e.available, e.total) + "%" }) }, null, 4)], 2)]))), 128))])) : (t(), S("p", B, "还没有可统计的邮箱库存。")),
			e.emailIdle ? (t(), S("p", V, "另有 " + g(e.emailIdle) + " 个来源暂无库存 · 仅统计本地库存", 1)) : (t(), S("p", H, "仅统计本地库存，用完后需手动导入"))
		]));
	}
}), [["__scopeId", "data-v-245b9765"]]), W = {
	class: "ov-card ov-card--accounts",
	"data-overview-card": "accounts",
	style: {
		"--accent": "#5b5ce2",
		"--accent-soft": "#eeeefe"
	}
}, G = { class: "ov-card-head" }, K = { class: "ov-figure" }, q = {
	class: "ov-split",
	"aria-hidden": "true"
}, J = { class: "ov-legend" }, Y = { class: "ov-mini-grid ov-mini-grid--2" }, X = { class: "ov-meter" }, Z = { class: "ov-bar" }, Q = {
	class: "ov-card ov-card--codex",
	"data-overview-card": "codex",
	style: {
		"--accent": "#377dff",
		"--accent-soft": "#e9f1ff"
	}
}, ee = { class: "ov-card-head" }, te = { class: "ov-figure" }, ne = {
	key: 0,
	class: "ov-chip is-warn"
}, re = { class: "ov-bar-label" }, ie = { class: "ov-bar ov-bar--thick" }, ae = { class: "ov-mini-grid ov-mini-grid--3" }, oe = { class: "ov-foot" }, se = {
	class: "ov-card ov-card--plans",
	"data-overview-card": "plans",
	style: {
		"--accent": "#8b5cf6",
		"--accent-soft": "#f3edff"
	}
}, ce = { class: "ov-card-head" }, le = { class: "ov-figure ov-figure--small" }, ue = { class: "ov-bars" }, de = { class: "ov-bar-label" }, fe = { class: "ov-bar" }, pe = {
	key: 1,
	class: "ov-empty"
}, me = {
	class: "ov-card ov-card--proxy",
	"data-overview-card": "proxy",
	style: {
		"--accent": "#0e9aa7",
		"--accent-soft": "#e6f6f7"
	}
}, he = { class: "ov-card-head" }, ge = { class: "ov-figure" }, _e = { class: "ov-chip" }, ve = {
	key: 0,
	class: "ov-lease-list"
}, ye = {
	key: 1,
	class: "ov-empty"
}, be = {
	key: 2,
	class: "ov-foot"
}, xe = /*#__PURE__*/ b(/* @__PURE__ */ e({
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
	setup(e, { emit: n }) {
		let r = n, a = (e) => r("navigate", e);
		return (n, r) => (t(), S(l, null, [
			d("article", W, [
				d("header", G, [r[5] ||= c("<div class=\"ov-card-title\" data-v-fca2ce24><span class=\"ov-icon\" data-v-fca2ce24><svg viewBox=\"0 0 24 24\" aria-hidden=\"true\" data-v-fca2ce24><path d=\"M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2\" data-v-fca2ce24></path><circle cx=\"9\" cy=\"7\" r=\"4\" data-v-fca2ce24></circle><path d=\"M22 21v-2a4 4 0 0 0-3-3.9\" data-v-fca2ce24></path></svg></span><div data-v-fca2ce24><h3 data-v-fca2ce24>账号</h3><p data-v-fca2ce24>账号资产</p></div></div>", 1), d("button", {
					type: "button",
					class: "ov-link",
					"data-overview-action": "accounts",
					onClick: r[0] ||= (e) => a("accounts")
				}, [...r[4] ||= [C("管理", -1), d("svg", {
					viewBox: "0 0 24 24",
					"aria-hidden": "true"
				}, [d("path", { d: "m9 6 6 6-6 6" })], -1)]])]),
				d("div", K, [d("strong", null, g(m(k)(e.accounts.active)), 1), r[6] ||= d("span", null, "活跃账号", -1)]),
				d("div", q, [d("i", {
					class: "is-active",
					style: y({ width: m(j)(e.accounts.active, e.accounts.total) + "%" })
				}, null, 4), d("i", {
					class: "is-idle",
					style: y({ width: m(j)(e.accounts.archived, e.accounts.total) + "%" })
				}, null, 4)]),
				d("div", J, [d("span", null, [r[7] ||= d("i", { style: { background: "#5b5ce2" } }, null, -1), C("活跃 " + g(m(k)(e.accounts.active)), 1)]), d("span", null, [r[8] ||= d("i", { style: { background: "#d7dbe5" } }, null, -1), C("归档 " + g(m(k)(e.accounts.archived)), 1)])]),
				d("div", Y, [d("div", null, [r[9] ||= d("span", null, "账号总数", -1), d("strong", null, g(m(k)(e.accounts.total)), 1)]), d("div", null, [r[10] ||= d("span", null, "Codex 就绪", -1), d("strong", null, g(m(k)(e.accounts.codex_ready)), 1)])]),
				d("div", X, [
					r[11] ||= d("span", null, "Codex 就绪率", -1),
					d("div", Z, [d("i", { style: y({ width: m(j)(e.accounts.codex_ready, e.accounts.active) + "%" }) }, null, 4)]),
					d("strong", null, g(m(j)(e.accounts.codex_ready, e.accounts.active)) + "%", 1)
				])
			]),
			d("article", Q, [
				d("header", ee, [r[13] ||= c("<div class=\"ov-card-title\" data-v-fca2ce24><span class=\"ov-icon\" data-v-fca2ce24><svg viewBox=\"0 0 24 24\" aria-hidden=\"true\" data-v-fca2ce24><rect x=\"3\" y=\"11\" width=\"18\" height=\"10\" rx=\"2\" data-v-fca2ce24></rect><path d=\"M7 11V7a5 5 0 0 1 10 0v4\" data-v-fca2ce24></path></svg></span><div data-v-fca2ce24><h3 data-v-fca2ce24>Codex</h3><p data-v-fca2ce24>授权凭证</p></div></div>", 1), d("button", {
					type: "button",
					class: "ov-link",
					"data-overview-action": "codex",
					onClick: r[1] ||= (e) => a("codex")
				}, [...r[12] ||= [C("查看", -1), d("svg", {
					viewBox: "0 0 24 24",
					"aria-hidden": "true"
				}, [d("path", { d: "m9 6 6 6-6 6" })], -1)]])]),
				d("div", te, [
					d("strong", null, g(m(k)(e.codex.total)), 1),
					r[14] ||= d("span", null, "已导出凭证", -1),
					e.codexTone === "warn" ? (t(), S("em", ne, "待导出")) : s("", !0)
				]),
				d("div", re, [r[15] ||= d("span", null, "导出进度", -1), d("small", null, g(m(k)(e.codex.exported)) + " / " + g(m(k)(e.codex.total)), 1)]),
				d("div", ie, [d("i", { style: y({ width: m(j)(e.codex.exported, e.codex.total) + "%" }) }, null, 4)]),
				d("div", ae, [
					d("div", null, [r[16] ||= d("span", null, "已导出", -1), d("strong", null, g(m(k)(e.codex.exported)), 1)]),
					d("div", null, [r[17] ||= d("span", null, "待导出", -1), d("strong", null, g(m(k)(e.codex.pending)), 1)]),
					d("div", null, [r[18] ||= d("span", null, "账号就绪", -1), d("strong", null, g(m(k)(e.accounts.codex_ready)), 1)])
				]),
				d("p", oe, "账号 Codex 就绪 " + g(m(k)(e.accounts.codex_ready)) + " · 覆盖 " + g(m(j)(e.accounts.codex_ready, e.accounts.active)) + "% 活跃账号", 1)
			]),
			d("article", se, [d("header", ce, [r[20] ||= c("<div class=\"ov-card-title\" data-v-fca2ce24><span class=\"ov-icon\" data-v-fca2ce24><svg viewBox=\"0 0 24 24\" aria-hidden=\"true\" data-v-fca2ce24><path d=\"M12 2 2 7l10 5 10-5-10-5Z\" data-v-fca2ce24></path><path d=\"m2 12 10 5 10-5\" data-v-fca2ce24></path><path d=\"m2 17 10 5 10-5\" data-v-fca2ce24></path></svg></span><div data-v-fca2ce24><h3 data-v-fca2ce24>套餐</h3><p data-v-fca2ce24>账号套餐分布</p></div></div>", 1), d("button", {
				type: "button",
				class: "ov-link",
				"data-overview-action": "plans",
				onClick: r[2] ||= (e) => a("accounts")
			}, [...r[19] ||= [C("账号", -1), d("svg", {
				viewBox: "0 0 24 24",
				"aria-hidden": "true"
			}, [d("path", { d: "m9 6 6 6-6 6" })], -1)]])]), e.plans.length ? (t(), S(l, { key: 0 }, [d("div", le, [d("strong", null, g(m(k)(e.plans.length)), 1), d("span", null, "种套餐 · " + g(m(k)(e.planTotal)) + " 个账号", 1)]), d("ul", ue, [(t(!0), S(l, null, i(e.plans, (n) => (t(), S("li", { key: n.key }, [d("div", de, [d("span", null, g(n.label), 1), d("small", null, g(m(k)(n.count)) + " · " + g(m(j)(n.count, e.planTotal)) + "%", 1)]), d("div", fe, [d("i", { style: y({ width: Math.max(4, Math.round(n.count / e.planMax * 100)) + "%" }) }, null, 4)])]))), 128))])], 64)) : (t(), S("p", pe, "还没有可用的套餐数据。"))]),
			d("article", me, [
				d("header", he, [r[22] ||= c("<div class=\"ov-card-title\" data-v-fca2ce24><span class=\"ov-icon\" data-v-fca2ce24><svg viewBox=\"0 0 24 24\" aria-hidden=\"true\" data-v-fca2ce24><circle cx=\"12\" cy=\"12\" r=\"9\" data-v-fca2ce24></circle><path d=\"M3 12h18\" data-v-fca2ce24></path><path d=\"M12 3c2.4 2.5 3.7 5.5 3.7 9s-1.3 6.5-3.7 9c-2.4-2.5-3.7-5.5-3.7-9S9.6 5.5 12 3Z\" data-v-fca2ce24></path></svg></span><div data-v-fca2ce24><h3 data-v-fca2ce24>代理</h3><p data-v-fca2ce24>网络出口</p></div></div>", 1), d("button", {
					type: "button",
					class: "ov-link",
					"data-overview-action": "proxy",
					onClick: r[3] ||= (e) => a("proxy-traffic")
				}, [...r[21] ||= [C("查看", -1), d("svg", {
					viewBox: "0 0 24 24",
					"aria-hidden": "true"
				}, [d("path", { d: "m9 6 6 6-6 6" })], -1)]])]),
				d("div", ge, [
					d("strong", null, g(m(k)(e.proxy.active_leases)), 1),
					r[23] ||= d("span", null, "活跃出口", -1),
					d("em", _e, g(m(D)(e.proxy.platform)), 1)
				]),
				e.leases.length ? (t(), S("ul", ve, [(t(!0), S(l, null, i(e.leases, (e, n) => (t(), S("li", { key: n }, [
					r[24] ||= d("i", { "aria-hidden": "true" }, null, -1),
					d("span", null, g(e.endpoint || e.exit_ip || "活跃出口"), 1),
					d("small", null, g(e.region || e.provider || ""), 1)
				]))), 128))])) : (t(), S("p", ye, g(e.registrationProxyDisabled ? "注册代理未启用，当前没有活跃租约。" : `当前没有活跃的代理租约，新任务会走 ${m(D)(e.proxy.platform)}。`), 1)),
				e.leases.length ? (t(), S("p", be, [C(g(e.registrationProxyDisabled ? "注册代理未启用，已有租约仍保留" : `代理平台 ${m(D)(e.proxy.platform)}`), 1), e.remainingLeases ? (t(), S(l, { key: 0 }, [C(" · 另有 " + g(e.remainingLeases) + " 个活跃出口", 1)], 64)) : s("", !0)])) : s("", !0)
			])
		], 64));
	}
}), [["__scopeId", "data-v-fca2ce24"]]), Se = {
	class: "ov-card ov-card--jobs",
	"data-overview-card": "jobs",
	style: {
		"--accent": "#475569",
		"--accent-soft": "#eef1f5"
	}
}, Ce = { class: "ov-card-head" }, we = { class: "ov-task-columns" }, Te = { class: "ov-task-block" }, Ee = { class: "ov-mini-grid ov-mini-grid--3" }, De = { class: "ov-task-block" }, Oe = { class: "ov-mini-grid ov-mini-grid--3" }, ke = { class: "is-ok" }, Ae = { class: "is-warn" }, je = { class: "is-danger" }, Me = { class: "ov-task-block ov-task-block--wide" }, Ne = {
	key: 0,
	class: "ov-stack",
	"aria-hidden": "true"
}, Pe = {
	key: 1,
	class: "ov-stack ov-stack--empty",
	"aria-hidden": "true"
}, Fe = { class: "ov-stack-legend" }, Ie = {
	key: 0,
	class: "ov-stack-empty-text"
}, Le = {
	key: 0,
	class: "ov-foot"
}, Re = /*#__PURE__*/ b(/* @__PURE__ */ e({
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
	setup(e, { emit: n }) {
		let r = n, a = (e) => r("navigate", e);
		return (n, r) => (t(), S("article", Se, [
			d("header", Ce, [r[2] ||= c("<div class=\"ov-card-title\" data-v-4dd3d9bd><span class=\"ov-icon\" data-v-4dd3d9bd><svg viewBox=\"0 0 24 24\" aria-hidden=\"true\" data-v-4dd3d9bd><path d=\"M9 5h11\" data-v-4dd3d9bd></path><path d=\"M9 12h11\" data-v-4dd3d9bd></path><path d=\"M9 19h11\" data-v-4dd3d9bd></path><circle cx=\"4\" cy=\"5\" r=\"1\" data-v-4dd3d9bd></circle><circle cx=\"4\" cy=\"12\" r=\"1\" data-v-4dd3d9bd></circle><circle cx=\"4\" cy=\"19\" r=\"1\" data-v-4dd3d9bd></circle></svg></span><div data-v-4dd3d9bd><h3 data-v-4dd3d9bd>任务</h3><p data-v-4dd3d9bd>注册流水线与队列</p></div></div>", 1), d("button", {
				type: "button",
				class: "ov-link",
				"data-overview-action": "jobs",
				onClick: r[0] ||= (e) => a("tasks")
			}, [...r[1] ||= [C("任务中心", -1), d("svg", {
				viewBox: "0 0 24 24",
				"aria-hidden": "true"
			}, [d("path", { d: "m9 6 6 6-6 6" })], -1)]])]),
			d("div", we, [
				d("section", Te, [r[6] ||= d("h4", null, "当前队列", -1), d("div", Ee, [
					d("div", null, [r[3] ||= d("span", null, "运行中", -1), d("strong", null, g(m(k)(e.jobCounts.running)), 1)]),
					d("div", null, [r[4] ||= d("span", null, "待处理", -1), d("strong", null, g(m(k)(e.jobCounts.pending)), 1)]),
					d("div", null, [r[5] ||= d("span", null, "停止中", -1), d("strong", null, g(m(k)(e.jobCounts.stopping)), 1)])
				])]),
				d("section", De, [d("h4", null, [r[7] ||= C("今日结果 ", -1), d("small", null, g(e.jobs.today), 1)]), d("div", Oe, [
					d("div", null, [r[8] ||= d("span", null, "成功", -1), d("strong", ke, g(m(k)(e.todayCounts.success)), 1)]),
					d("div", null, [r[9] ||= d("span", null, "部分成功", -1), d("strong", Ae, g(m(k)(e.todayCounts.partial_success)), 1)]),
					d("div", null, [r[10] ||= d("span", null, "失败", -1), d("strong", je, g(m(k)(e.todayCounts.failed)), 1)])
				])]),
				d("section", Me, [
					d("h4", null, [r[11] ||= C("累计结果 ", -1), d("small", null, g(m(k)(e.jobs.total)) + " 个任务", 1)]),
					e.cumulative.length ? (t(), S("div", Ne, [(t(!0), S(l, null, i(e.cumulative, (n) => (t(), S("i", {
						key: n.key,
						style: y({
							width: n.value / Math.max(1, e.jobs.total) * 100 + "%",
							background: n.color
						})
					}, null, 4))), 128))])) : (t(), S("div", Pe)),
					d("div", Fe, [(t(!0), S(l, null, i(e.cumulative, (e) => (t(), S("span", { key: e.key }, [d("i", { style: y({ background: e.color }) }, null, 4), C(g(e.label) + " " + g(m(k)(e.value)), 1)]))), 128)), e.cumulative.length ? s("", !0) : (t(), S("span", Ie, "暂无累计结果"))])
				])
			]),
			e.registrationDisabled ? (t(), S("p", Le, "注册功能未启用，历史任务仍可查看。")) : s("", !0)
		]));
	}
}), [["__scopeId", "data-v-4dd3d9bd"]]), ze = {
	class: "daily-stats",
	"aria-labelledby": "daily-registration-title"
}, Be = { class: "daily-stats-head" }, Ve = { class: "daily-stats-meta" }, He = { "data-daily-range": "" }, Ue = {
	class: "daily-stats-controls",
	role: "group",
	"aria-label": "统计日期范围"
}, We = [
	"data-daily-range-3",
	"data-daily-range-7",
	"data-daily-range-30",
	"aria-pressed",
	"onClick"
], Ge = ["aria-pressed"], Ke = {
	key: 0,
	class: "daily-stats-error",
	"data-daily-error": "",
	role: "alert"
}, qe = ["disabled"], Je = {
	key: 1,
	class: "daily-stats-stale",
	"data-daily-stale": "",
	role: "status"
}, Ye = {
	key: 2,
	class: "daily-stats-loading",
	"aria-live": "polite"
}, Xe = {
	key: 0,
	class: "daily-chart-card"
}, Ze = { class: "daily-section-heading" }, Qe = { class: "daily-chart-note" }, $e = { key: 0 }, et = { key: 1 }, tt = { key: 2 }, nt = { key: 3 }, rt = { key: 4 }, it = {
	key: 0,
	class: "daily-legend",
	"aria-label": "图例"
}, at = { key: 0 }, ot = {
	class: "daily-chart-axis daily-chart-axis--left",
	"data-daily-axis": ""
}, st = { "aria-hidden": "true" }, ct = { class: "daily-chart-scroll" }, lt = {
	class: "daily-chart-grid",
	"aria-hidden": "true"
}, ut = {
	key: 0,
	class: "daily-share-overlay",
	"aria-hidden": "true"
}, dt = {
	viewBox: "0 0 100 100",
	preserveAspectRatio: "none"
}, ft = ["points"], pt = ["points"], mt = ["data-daily-share-point", "title"], ht = [
	"data-daily-bar",
	"aria-label",
	"title",
	"aria-pressed",
	"tabindex",
	"onClick",
	"onFocus",
	"onKeydown"
], gt = { class: "daily-bar-head" }, _t = { "data-daily-account-total": "" }, vt = {
	key: 0,
	class: "is-empty"
}, yt = {
	key: 1,
	"data-daily-share-label": ""
}, bt = {
	key: 2,
	class: "is-pending"
}, xt = {
	class: "daily-quantity-track",
	"aria-hidden": "true"
}, St = ["data-daily-segment"], Ct = { class: "daily-date-label" }, wt = {
	key: 0,
	class: "daily-chart-axis daily-chart-axis--right",
	"data-daily-share-axis": ""
}, Tt = { "aria-hidden": "true" }, Et = {
	key: 0,
	class: "daily-scroll-hint"
}, Dt = {
	key: 1,
	class: "daily-stats-empty"
}, Ot = {
	key: 2,
	class: "daily-stats-summary",
	"data-daily-summary": ""
}, kt = { key: 0 }, At = { key: 1 }, jt = /*#__PURE__*/ b(/* @__PURE__ */ e({
	__name: "DailyRegistrationStats",
	props: { state: {} },
	setup(e) {
		let a = e, o = x(a.state.requestedRange ? a.state.requestedRange.recentDataDays === void 0 ? "custom" : String(a.state.requestedRange.recentDataDays) : a.state.data?.recent_data_days ? String(a.state.data.recent_data_days) : "3"), c = x(""), f = x(""), p = x(""), m = h(() => Array.isArray(a.state.data?.rows) ? a.state.data.rows : []), _ = h(() => ({
			from: a.state.data?.date_from || m.value[0]?.date || "",
			to: a.state.data?.date_to || m.value[m.value.length - 1]?.date || ""
		})), b = h(() => {
			if (!_.value.from || !_.value.to) return a.state.data ? "暂无有账号数据的日期" : "日期范围待返回";
			let e = `${_.value.from} 至 ${_.value.to}`;
			return a.state.data?.recent_data_days ? `${e} · 实际 ${a.state.data.data_day_count ?? I.value.length} 个有数据日` : e;
		}), w = h(() => a.state.data?.cohort_basis_label || "按账号首次入库日期统计"), T = h(() => a.state.updatedAt ? `更新于 ${new Date(a.state.updatedAt).toLocaleString("zh-CN", {
			month: "2-digit",
			day: "2-digit",
			hour: "2-digit",
			minute: "2-digit",
			hour12: !1,
			timeZone: "Asia/Shanghai"
		})}` : a.state.loading ? "正在读取…" : "尚未读取"), E = h(() => a.state.error && a.state.data ? `${a.state.error}，当前仍显示上次成功的统计。` : a.state.error), D = [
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
		];
		function O(e) {
			if (e == null) return null;
			let t = Number(e);
			return Number.isFinite(t) ? t : null;
		}
		function k(e) {
			let t = O(e);
			return t === null ? "—" : new Intl.NumberFormat("zh-CN").format(t);
		}
		function A(e) {
			return e === null ? "—" : e > 0 && e < .01 ? "<0.01%" : `${new Intl.NumberFormat("zh-CN", { maximumFractionDigits: 2 }).format(e)}%`;
		}
		function j(e, t) {
			if (!e || typeof e != "object" || t === null || t < 0) return null;
			let n = e, r = D.map((e) => O(n[e.key]));
			return r.some((e) => e === null || e < 0) || r.reduce((e, t) => e + (t ?? 0), 0) !== t ? null : D.map((e, t) => ({
				...e,
				count: r[t]
			}));
		}
		function M(e) {
			return j(e.promotion_presence, O(e.accounts_total));
		}
		function N(e) {
			return Math.max(0, Math.min(100, (e ?? 0) / z.value * 100));
		}
		function P(e) {
			let t = [`${e.row.date}，账号总数 ${k(e.total)}`];
			return e.segments.length ? (t.push(...e.segments.map((e) => `${e.label} ${k(e.count)} 个，占比 ${A(e.percent)}`)), t.push(`优惠占比 ${A(e.share)}`)) : t.push("优惠数据待查"), t.push("点击选择日期"), t.join("，");
		}
		function F(e) {
			let t = O(e.accounts_total);
			return t !== null && t > 0;
		}
		let I = h(() => m.value.filter(F).map((e, t) => {
			let n = O(e.accounts_total), r = M(e), i = r && n !== null && n > 0 ? r.map((e) => ({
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
		})), L = h(() => Math.max(0, ...I.value.map((e) => e.total ?? 0))), R = h(() => Math.max(1, Math.ceil(L.value / 4))), z = h(() => R.value * 4), B = h(() => [
			4,
			3,
			2,
			1,
			0
		].map((e) => e * R.value)), V = [
			100,
			75,
			50,
			25,
			0
		], H = h(() => I.value.flatMap((e) => e.share === null || !I.value.length ? [] : [{
			date: e.row.date,
			share: e.share,
			left: (e.index + .5) / I.value.length * 100,
			top: 100 - e.share
		}])), U = h(() => {
			let e = [], t = [];
			for (let n of I.value) n.share === null || !I.value.length ? (t.length && e.push(t), t = []) : t.push({
				left: (n.index + .5) / I.value.length * 100,
				top: 100 - n.share
			});
			return t.length && e.push(t), e.filter((e) => e.length > 1).map((e) => e.map((e) => `${e.left},${e.top}`).join(" "));
		}), W = h(() => {
			let e = /* @__PURE__ */ new Map();
			for (let t of I.value) for (let n of t.segments) e.set(n.key, (e.get(n.key) || 0) + n.count);
			return D.filter((t) => (e.get(t.key) || 0) > 0);
		}), G = h(() => H.value.length > 0), K = h(() => m.value.length - I.value.length), q = h(() => {
			let e = a.state.data?.summary;
			if (!e) return null;
			let t = O(e.accounts_total), n = j(e.promotion_presence, t), r = n?.find((e) => e.key === "eligible")?.count ?? null;
			return {
				total: t,
				values: n,
				share: r !== null && t ? r / t * 100 : null
			};
		});
		function J(e) {
			p.value = e;
		}
		function Y(e, t) {
			let n = I.value, r = t;
			if (e.key === "ArrowRight") r = Math.min(n.length - 1, t + 1);
			else if (e.key === "ArrowLeft") r = Math.max(0, t - 1);
			else if (e.key === "Home") r = 0;
			else if (e.key === "End") r = n.length - 1;
			else return;
			e.preventDefault();
			let i = n[r]?.row;
			if (!i) return;
			J(i.date);
			let a = e.currentTarget.parentElement?.querySelectorAll("[data-daily-bar]");
			a?.[r]?.focus({ preventScroll: !0 }), a?.[r]?.scrollIntoView?.({
				block: "nearest",
				inline: "nearest"
			});
		}
		function X(e) {
			o.value = e, a.state.load({ recentDataDays: Number(e) });
		}
		function Z() {
			o.value = "custom", c.value = a.state.displayedRange?.from || _.value.from, f.value = a.state.displayedRange?.to || _.value.to;
		}
		function Q() {
			o.value === "custom" && c.value && f.value && c.value <= f.value && a.state.load({
				from: c.value,
				to: f.value
			});
		}
		return n(() => a.state.requestedRange, (e) => {
			e && (o.value = e.recentDataDays === void 0 ? "custom" : String(e.recentDataDays));
		}), n(I, (e) => {
			e.some((e) => e.row.date === p.value) || (p.value = e[0]?.row.date || "");
		}, { immediate: !0 }), (n, a) => (t(), S("section", ze, [
			d("header", Be, [d("div", null, [a[3] ||= d("h2", { id: "daily-registration-title" }, "每日账号注册与优惠", -1), d("p", null, "北京时间 · " + g(w.value) + " · 包含归档账号", 1)]), d("div", Ve, [d("span", He, g(b.value), 1), d("span", null, g(T.value), 1)])]),
			d("div", Ue, [
				(t(), S(l, null, i([
					"3",
					"7",
					"30"
				], (e) => d("button", {
					key: e,
					type: "button",
					"data-daily-range-3": e === "3" ? "" : void 0,
					"data-daily-range-7": e === "7" ? "" : void 0,
					"data-daily-range-30": e === "30" ? "" : void 0,
					class: u({ active: o.value === e }),
					"aria-pressed": o.value === e,
					onClick: (t) => X(e)
				}, "最近 " + g(e) + " 个有数据日", 11, We)), 64)),
				d("button", {
					type: "button",
					"data-daily-range-custom": "",
					class: u({ active: o.value === "custom" }),
					"aria-pressed": o.value === "custom",
					onClick: Z
				}, "自定义", 10, Ge),
				o.value === "custom" ? (t(), S(l, { key: 0 }, [d("label", null, [a[4] ||= C("开始日期", -1), r(d("input", {
					"onUpdate:modelValue": a[0] ||= (e) => c.value = e,
					"aria-label": "开始日期",
					type: "date",
					onChange: Q
				}, null, 544), [[v, c.value]])]), d("label", null, [a[5] ||= C("结束日期", -1), r(d("input", {
					"onUpdate:modelValue": a[1] ||= (e) => f.value = e,
					"aria-label": "结束日期",
					type: "date",
					onChange: Q
				}, null, 544), [[v, f.value]])])], 64)) : s("", !0)
			]),
			e.state.error ? (t(), S("div", Ke, [d("span", null, g(E.value), 1), d("button", {
				type: "button",
				"data-daily-retry": "",
				disabled: e.state.loading,
				onClick: a[2] ||= (t) => e.state.load()
			}, "重试", 8, qe)])) : s("", !0),
			e.state.data && !e.state.scopeCurrent ? (t(), S("div", Je, g(e.state.loading ? "正在读取新日期范围，当前仍显示上一成功范围。" : "新日期范围读取失败，当前仍显示上一成功范围，请重试。"), 1)) : s("", !0),
			e.state.loading && !e.state.data ? (t(), S("div", Ye, "正在读取每日账号与优惠统计…")) : e.state.data ? (t(), S(l, { key: 3 }, [I.value.length ? (t(), S("div", Xe, [
				d("div", Ze, [d("div", null, [a[7] ||= d("h3", { id: "daily-combined-title" }, "每日账号数与优惠占比", -1), d("p", Qe, [
					d("span", null, [a[6] ||= C("柱形：账号数", -1), W.value.length ? (t(), S(l, { key: 0 }, [C("（按优惠拆分）")], 64)) : s("", !0)]),
					G.value ? (t(), S("span", $e, "柱顶：账号数 / 优惠占比")) : (t(), S("span", et, "柱顶：账号数")),
					G.value ? (t(), S("span", tt, "折线：优惠占比")) : s("", !0),
					G.value ? (t(), S("span", nt, "占比 = 有优惠 ÷ 总账号")) : s("", !0),
					K.value > 0 ? (t(), S("span", rt, "仅显示有账号的日期")) : s("", !0)
				])]), W.value.length || G.value ? (t(), S("div", it, [(t(!0), S(l, null, i(W.value, (e) => (t(), S("span", { key: e.key }, [d("i", { style: y({ background: e.color }) }, null, 4), C(g(e.label), 1)]))), 128)), G.value ? (t(), S("span", at, [...a[8] ||= [d("i", { class: "is-line" }, null, -1), C("优惠占比", -1)]])) : s("", !0)])) : s("", !0)]),
				d("div", {
					class: u(["daily-combo-chart", { "has-share": G.value }]),
					role: "group",
					"aria-label": "每日账号数与优惠占比组合图"
				}, [
					d("div", ot, [a[9] ||= d("span", null, "账号数", -1), d("div", st, [(t(!0), S(l, null, i(B.value, (e) => (t(), S("span", {
						key: e,
						"data-daily-axis-tick": ""
					}, g(k(e)), 1))), 128))])]),
					d("div", ct, [d("div", {
						class: "daily-quantity-plot",
						style: y({
							gridTemplateColumns: `repeat(${I.value.length},minmax(76px,1fr))`,
							minWidth: `${I.value.length * 80}px`
						})
					}, [
						d("div", lt, [(t(!0), S(l, null, i(B.value, (e) => (t(), S("i", { key: e }))), 128))]),
						G.value ? (t(), S("div", ut, [(t(), S("svg", dt, [(t(!0), S(l, null, i(U.value, (e, n) => (t(), S(l, { key: n }, [d("polyline", {
							class: "daily-share-line-halo",
							points: e,
							"vector-effect": "non-scaling-stroke"
						}, null, 8, ft), d("polyline", {
							class: "daily-share-line",
							points: e,
							"vector-effect": "non-scaling-stroke"
						}, null, 8, pt)], 64))), 128))])), (t(!0), S(l, null, i(H.value, (e) => (t(), S("i", {
							key: e.date,
							"data-daily-share-point": e.date,
							class: "daily-share-dot",
							style: y({
								left: `${e.left}%`,
								top: `${e.top}%`
							}),
							title: `${e.date} 有优惠 ${A(e.share)}`
						}, null, 12, mt))), 128))])) : s("", !0),
						(t(!0), S(l, null, i(I.value, (e, n) => (t(), S("button", {
							key: e.row.date,
							type: "button",
							class: u(["daily-bar-column", {
								selected: e.row.date === p.value,
								"is-empty": e.total === 0
							}]),
							"data-daily-bar": e.row.date,
							"aria-label": P(e),
							title: P(e),
							"aria-pressed": e.row.date === p.value,
							tabindex: e.row.date === p.value ? 0 : -1,
							onClick: (t) => J(e.row.date),
							onFocus: (t) => J(e.row.date),
							onKeydown: (e) => Y(e, n)
						}, [
							d("span", gt, [d("strong", _t, g(k(e.total)), 1), e.total === 0 ? (t(), S("em", vt, "无账号")) : e.share === null ? (t(), S("em", bt, "待确认")) : (t(), S("em", yt, g(A(e.share)), 1))]),
							d("span", xt, [e.segments.length ? (t(), S("span", {
								key: 0,
								class: "daily-stack",
								"data-daily-quantity": "",
								style: y({ height: `${N(e.total)}%` })
							}, [(t(!0), S(l, null, i(e.segments.filter((e) => e.count > 0), (e) => (t(), S("i", {
								key: e.key,
								"data-daily-segment": e.key,
								style: y({
									height: `${e.percent}%`,
									backgroundColor: e.color
								})
							}, null, 12, St))), 128))], 4)) : (t(), S("span", {
								key: 1,
								class: "daily-stack daily-stack--neutral",
								"data-daily-quantity": "",
								"data-daily-neutral": "",
								style: y({ height: `${N(e.total)}%` })
							}, null, 4))]),
							d("span", Ct, g(e.row.date.slice(5)), 1)
						], 42, ht))), 128))
					], 4)]),
					G.value ? (t(), S("div", wt, [a[10] ||= d("span", null, "优惠占比", -1), d("div", Tt, [(t(), S(l, null, i(V, (e) => d("span", { key: e }, g(e) + "%", 1)), 64))])])) : s("", !0)
				], 2),
				I.value.length > 3 ? (t(), S("p", Et, "左右滑动查看全部日期")) : s("", !0)
			])) : (t(), S("p", Dt, "所选日期暂无账号统计。")), q.value ? (t(), S("div", Ot, [a[11] ||= d("strong", null, "区间汇总", -1), q.value.values ? (t(), S("span", kt, "账号 " + g(k(q.value.total)) + " · 有优惠 " + g(k(q.value.values[0]?.count)) + "（" + g(A(q.value.share)) + "） · 无优惠 " + g(k(q.value.values[1]?.count)) + " · 待确认 " + g(k(q.value.values[2]?.count)), 1)) : (t(), S("span", At, "账号 " + g(k(q.value.total)) + " · 优惠数据待查", 1))])) : s("", !0)], 64)) : s("", !0)
		]));
	}
}), [["__scopeId", "data-v-fa55d09b"]]), Mt = { class: "ov-section-head" }, Nt = { class: "ov-section-actions" }, $ = { class: "ov-updated" }, Pt = ["disabled"], Ft = {
	key: 0,
	class: "ov-error",
	role: "alert"
}, It = {
	key: 1,
	class: "ov-alerts",
	"aria-label": "需要关注"
}, Lt = ["onClick"], Rt = {
	key: 2,
	class: "ov-skeleton",
	"aria-label": "正在读取总览"
}, zt = {
	key: 3,
	class: "ov-pulse",
	"aria-label": "服务脉搏"
}, Bt = ["title", "onClick"], Vt = { class: "ov-pulse-top" }, Ht = { class: "ov-pulse-badge" }, Ut = {
	key: 4,
	class: "ov-grid"
}, Wt = /*#__PURE__*/ b(/* @__PURE__ */ e({
	__name: "DashboardPage",
	props: {
		api: {},
		deps: {}
	},
	setup(e, { expose: n }) {
		let r = e, c = O(r.api, r.deps), { data: f, caps: _, daily: v, dailyLoading: y, dailyError: b, dailyUpdatedAt: w, dailyRequestedRange: T, dailyDisplayedRange: E, dailyScopeCurrent: D, loading: k, error: A, updatedAt: j } = c, M = x(!1);
		a(() => {
			M.value = !0;
		});
		let P = h(() => N(f.value, _.value)), F = h(() => j.value ? `数据更新 ${new Date(j.value).toLocaleTimeString("zh-CN", { hour12: !1 })}` : k.value ? "正在读取…" : "尚未读取"), I = (e) => r.deps.onNavigate?.(e), L = h(() => ({
			data: v.value,
			loading: y.value,
			error: b.value,
			updatedAt: w.value,
			requestedRange: T.value,
			displayedRange: E.value,
			scopeCurrent: D.value,
			load: c.loadDaily
		}));
		return n({
			load: c.load,
			setVisible: c.setVisible,
			openCustomizer: () => {},
			closeCustomizer: () => {},
			resetLayout: () => {}
		}), (e, n) => (t(), S("div", { class: u(["ov-page", { "is-mounted": M.value }]) }, [
			d("div", Mt, [d("div", Nt, [d("span", $, [n[2] ||= d("i", { "aria-hidden": "true" }, null, -1), C(g(F.value), 1)]), d("button", {
				type: "button",
				class: "ov-refresh ui-refresh-button",
				disabled: m(k),
				onClick: n[0] ||= (e) => m(c).load()
			}, [n[3] ||= d("svg", {
				viewBox: "0 0 24 24",
				"aria-hidden": "true"
			}, [d("path", { d: "M20 11a8 8 0 1 0-2.3 6.7" }), d("path", { d: "M20 4v7h-7" })], -1), C(" " + g(m(k) ? "刷新中" : "刷新"), 1)], 8, Pt)])]),
			m(A) ? (t(), S("div", Ft, [d("div", null, [n[4] ||= d("strong", null, "总览加载失败", -1), d("span", null, g(m(A)), 1)]), d("button", {
				type: "button",
				onClick: n[1] ||= (e) => m(c).load()
			}, "重试")])) : s("", !0),
			P.value.alerts.length ? (t(), S("section", It, [(t(!0), S(l, null, i(P.value.alerts, (e) => (t(), S("article", {
				key: e.text,
				class: u(["ov-alert", `is-${e.tone}`])
			}, [
				n[5] ||= d("svg", {
					viewBox: "0 0 24 24",
					"aria-hidden": "true"
				}, [
					d("path", { d: "M12 9v4" }),
					d("path", { d: "M12 17h.01" }),
					d("path", { d: "M10.3 3.9 1.8 18a2 2 0 0 0 1.7 3h17a2 2 0 0 0 1.7-3L13.7 3.9a2 2 0 0 0-3.4 0Z" })
				], -1),
				d("p", null, g(e.text), 1),
				d("button", {
					type: "button",
					onClick: (t) => I(e.tab)
				}, g(e.label), 9, Lt)
			], 2))), 128))])) : s("", !0),
			!m(f) && m(k) ? (t(), S("section", Rt, [...n[6] ||= [d("div", { class: "ov-skeleton-pulse" }, null, -1), d("div", { class: "ov-skeleton-grid" }, [
				d("i"),
				d("i"),
				d("i"),
				d("i")
			], -1)]])) : s("", !0),
			m(f) ? (t(), S("nav", zt, [(t(!0), S(l, null, i(P.value.pulse, (e) => (t(), S("button", {
				key: e.id,
				type: "button",
				class: u(["ov-pulse-item", [`is-${e.tone}`, { "is-zero": e.value === "0" }]]),
				title: `${e.label} · ${e.hint}`,
				onClick: (t) => I(e.tab)
			}, [d("span", Vt, [n[7] ||= d("i", { "aria-hidden": "true" }, null, -1), C(g(e.label), 1)]), d("span", Ht, [d("strong", null, g(e.badge), 1)])], 10, Bt))), 128))])) : s("", !0),
			o(jt, { state: L.value }, null, 8, ["state"]),
			m(f) ? (t(), S("div", Ut, [
				o(U, p(P.value.emailCard, { onNavigate: I }), null, 16),
				o(xe, p(P.value.inventoryCards, { onNavigate: I }), null, 16),
				o(Re, p(P.value.jobsCard, { onNavigate: I }), null, 16)
			])) : s("", !0)
		], 2));
	}
}), [["__scopeId", "data-v-bfe70266"]]);
// src/api/dashboard.ts
async function Gt(e, t) {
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
function Kt(e = (e, t) => w(e, t), t) {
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
			let i = await Gt(r, e);
			if (typeof i != "object" || !i || !("ok" in i) || i.ok !== !0) throw new T("能力检查返回无效数据", 200);
			return i;
		}
	};
}
// src/dashboard.ts
function qt(e, t = {}) {
	let n = _(Wt, {
		api: t.api || Kt(void 0, t.pendingCapabilities),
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
export { qt as mountDashboard };
