import { C as e, F as t, H as n, K as r, L as i, M as a, S as o, _ as s, b as c, d as l, dt as u, et as d, ft as f, h as p, j as m, lt as h, m as g, n as _, o as v, st as y, t as b, v as x, x as S } from "./_plugin-vue_export-helper-CBsH_ZoE.js";
import { r as C, t as w } from "./client-B5R_MNgP.js";
// src/features/dashboard/useDashboard.ts
var ee = 2e4, T = (e) => Number(e || 0);
function E(e) {
	return !e || typeof e != "object" || e.ok !== !0 ? null : {
		today_extracted: T(e.today_extracted),
		today_plus_confirmed: T(e.today_plus_confirmed),
		awaiting_payment: T(e.awaiting_payment),
		processing: T(e.processing),
		all: T(e.all),
		providers: Array.isArray(e.providers) ? e.providers.filter((e) => e && typeof e == "object") : []
	};
}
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
	let r = d(null), i = d(null), o = d({}), s = d(null), c = d(!1), l = d(""), u = d(null), f = d(null), p = d(null), h = d(!1), _ = d(""), v = d(null), y = d(!!t.visible), b = d(!1), x, S, C, w, T, D = "", O = !1, k = !1, A = 0, j = 0, M = {};
	function N(t, n) {
		if (k || !y.value || document.hidden || !e.registrationDaily) return Promise.resolve();
		let r = t !== void 0 || n !== void 0, i = r ? t || void 0 : M.from, a = r ? n || void 0 : M.to, o = JSON.stringify([i || "", a || ""]);
		if (T && D === o) return T;
		M = {
			from: i,
			to: a
		}, r && (f.value = {
			from: i,
			to: a
		});
		let d = ++j;
		C?.abort(), C = new AbortController(), c.value = !0, l.value = "";
		let m = C.signal, h = (async () => {
			try {
				let t = await e.registrationDaily?.(i, a, m);
				if (d !== j || !y.value || document.hidden) return;
				if (!t || t.ok === !1) throw Error(t?.message || "每日注册统计读取失败");
				s.value = t, p.value = {
					from: typeof t.date_from == "string" ? t.date_from : i,
					to: typeof t.date_to == "string" ? t.date_to : a
				}, u.value = typeof t.updated_at == "string" ? t.updated_at : (/* @__PURE__ */ new Date()).toISOString();
			} catch (e) {
				d === j && !String(e?.name || "").includes("Abort") && (l.value = e?.message || "每日注册统计读取失败");
			} finally {
				d === j && (c.value = !1, T = void 0);
			}
		})();
		return T = h, D = o, h;
	}
	function P(e) {
		k || y.value === !!e || (y.value = !!e, A++, j++, S?.abort(), C?.abort(), w = void 0, T = void 0, O = !1, y.value ? (F(), I(!0)) : (x && window.clearInterval(x), x = void 0, h.value = !1, c.value = !1, D = ""));
	}
	function F() {
		x && window.clearInterval(x), x = window.setInterval(() => void I(!0), ee);
	}
	function I(n = !1) {
		if (k || !y.value || document.hidden) return Promise.resolve();
		let a = n && b.value;
		if (w) return !a && O && (h.value = !0), w;
		N(M.from, M.to);
		let s = ++A;
		S?.abort(), S = new AbortController(), O = !0, a || (h.value = !0), n || (_.value = "");
		let c = S.signal, l = () => s === A && y.value && !document.hidden, u = (async () => {
			try {
				let n = await e.dashboard(c);
				if (!l()) return;
				r.value = n, b.value = !0, _.value = "", v.value = Date.now(), t.onReady?.();
			} catch (e) {
				l() && !String(e?.name || "").includes("Abort") && (_.value = e?.message || "总览加载失败", t.notify?.(`总览加载失败：${_.value}`));
			} finally {
				s === A && (O = !1, h.value = !1);
			}
		})(), d = (async () => {
			try {
				let n = await e.capabilities(c);
				if (!l() || n == null) return;
				o.value = n || {}, t.onCapabilities?.(o.value);
			} catch {}
		})(), f = (async () => {
			try {
				let t = await e.extractSummary?.(c);
				l() && (i.value = E(t));
			} catch {
				l() && (i.value = null);
			}
		})(), p = Promise.allSettled([
			u,
			d,
			f
		]).then(() => {
			s === A && (w = void 0);
		});
		return w = p, p;
	}
	let L = () => {
		!document.hidden && y.value ? I(!0) : (A++, j++, S?.abort(), C?.abort(), w = void 0, T = void 0, D = "", O = !1, h.value = !1, c.value = !1);
	};
	a(() => {
		document.addEventListener("visibilitychange", L), y.value && (F(), I());
	}), m(() => {
		k = !0, y.value = !1, A++, j++, w = void 0, T = void 0, D = "", O = !1, h.value = !1, c.value = !1, document.removeEventListener("visibilitychange", L), S?.abort(), C?.abort(), x && window.clearInterval(x), x = void 0;
	}), n(() => t.visible, (e) => P(!!e));
	let te = g(() => !!r.value);
	return {
		data: r,
		extract: i,
		caps: o,
		daily: s,
		dailyLoading: c,
		dailyError: l,
		dailyUpdatedAt: u,
		dailyRequestedRange: f,
		dailyDisplayedRange: p,
		dailyScopeCurrent: g(() => !s.value || !f.value || f.value.from === p.value?.from && f.value.to === p.value?.to),
		loading: h,
		error: _,
		updatedAt: v,
		visible: y,
		hasData: te,
		load: I,
		loadDaily: N,
		setVisible: P
	};
}
// src/features/dashboard/DailyRegistrationStats.vue?vue&type=script&setup=true&lang.ts
var k = {
	class: "daily-stats",
	"aria-labelledby": "daily-registration-title"
}, A = { class: "daily-stats-head" }, j = { class: "daily-stats-meta" }, M = { "data-daily-range": "" }, N = {
	class: "daily-stats-controls",
	role: "group",
	"aria-label": "统计日期范围"
}, P = [
	"data-daily-range-3",
	"data-daily-range-7",
	"data-daily-range-30",
	"aria-pressed",
	"onClick"
], F = ["aria-pressed"], I = {
	key: 0,
	class: "daily-stats-error",
	"data-daily-error": "",
	role: "alert"
}, L = ["disabled"], te = {
	key: 1,
	class: "daily-stats-stale",
	"data-daily-stale": "",
	role: "status"
}, R = {
	key: 2,
	class: "daily-stats-loading",
	"aria-live": "polite"
}, z = {
	key: 0,
	class: "daily-chart-card"
}, ne = { class: "daily-section-heading" }, re = { class: "daily-chart-note" }, ie = { key: 0 }, ae = { key: 1 }, oe = { key: 2 }, B = { key: 3 }, se = { key: 4 }, ce = {
	key: 0,
	class: "daily-legend",
	"aria-label": "图例"
}, le = { key: 0 }, ue = {
	class: "daily-chart-axis daily-chart-axis--left",
	"data-daily-axis": ""
}, V = { "aria-hidden": "true" }, de = { class: "daily-chart-scroll" }, H = {
	class: "daily-chart-grid",
	"aria-hidden": "true"
}, fe = {
	key: 0,
	class: "daily-share-overlay",
	"aria-hidden": "true"
}, pe = {
	viewBox: "0 0 100 100",
	preserveAspectRatio: "none"
}, U = ["points"], me = ["points"], W = ["data-daily-share-point", "title"], G = [
	"data-daily-bar",
	"aria-label",
	"title",
	"aria-pressed",
	"tabindex",
	"onClick",
	"onFocus",
	"onKeydown"
], he = { class: "daily-bar-head" }, ge = { "data-daily-account-total": "" }, _e = {
	key: 0,
	class: "is-empty"
}, K = {
	key: 1,
	"data-daily-share-label": ""
}, q = {
	key: 2,
	class: "is-pending"
}, ve = {
	class: "daily-quantity-track",
	"aria-hidden": "true"
}, ye = ["data-daily-segment"], be = { class: "daily-date-label" }, J = {
	key: 0,
	class: "daily-chart-axis daily-chart-axis--right",
	"data-daily-share-axis": ""
}, xe = { "aria-hidden": "true" }, Se = {
	key: 0,
	class: "daily-scroll-hint"
}, Ce = {
	key: 1,
	class: "daily-stats-empty"
}, we = {
	key: 2,
	class: "daily-stats-summary",
	"data-daily-summary": ""
}, Te = { key: 0 }, Y = { key: 1 }, X = /*#__PURE__*/ b(/* @__PURE__ */ e({
	__name: "DailyRegistrationStats",
	props: { state: {} },
	setup(e) {
		let a = e, o = d("3"), c = d(""), m = d(""), _ = d(""), y = g(() => Array.isArray(a.state.data?.rows) ? a.state.data.rows : []), b = g(() => ({
			from: a.state.data?.date_from || y.value[0]?.date || "",
			to: a.state.data?.date_to || y.value[y.value.length - 1]?.date || ""
		})), C = g(() => b.value.from && b.value.to ? `${b.value.from} 至 ${b.value.to}` : "日期范围待返回"), w = g(() => a.state.data?.cohort_basis_label || "按账号首次入库日期统计"), ee = g(() => a.state.updatedAt ? `更新于 ${new Date(a.state.updatedAt).toLocaleString("zh-CN", {
			month: "2-digit",
			day: "2-digit",
			hour: "2-digit",
			minute: "2-digit",
			hour12: !1,
			timeZone: "Asia/Shanghai"
		})}` : a.state.loading ? "正在读取…" : "尚未读取"), T = g(() => a.state.error && a.state.data ? `${a.state.error}，当前仍显示上次成功的统计。` : a.state.error), E = [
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
		function D(e) {
			if (e == null) return null;
			let t = Number(e);
			return Number.isFinite(t) ? t : null;
		}
		function O(e) {
			let t = D(e);
			return t === null ? "—" : new Intl.NumberFormat("zh-CN").format(t);
		}
		function X(e) {
			return e === null ? "—" : e > 0 && e < .01 ? "<0.01%" : `${new Intl.NumberFormat("zh-CN", { maximumFractionDigits: 2 }).format(e)}%`;
		}
		function Ee(e, t) {
			if (!e || typeof e != "object" || t === null || t < 0) return null;
			let n = e, r = E.map((e) => D(n[e.key]));
			return r.some((e) => e === null || e < 0) || r.reduce((e, t) => e + (t ?? 0), 0) !== t ? null : E.map((e, t) => ({
				...e,
				count: r[t]
			}));
		}
		function De(e) {
			return Ee(e.promotion_presence, D(e.accounts_total));
		}
		function Oe(e) {
			return Math.max(0, Math.min(100, (e ?? 0) / Ne.value * 100));
		}
		function ke(e) {
			let t = [`${e.row.date}，账号总数 ${O(e.total)}`];
			return e.segments.length ? (t.push(...e.segments.map((e) => `${e.label} ${O(e.count)} 个，占比 ${X(e.percent)}`)), t.push(`优惠占比 ${X(e.share)}`)) : t.push("优惠数据待查"), t.push("点击选择日期"), t.join("，");
		}
		function Ae(e) {
			let t = D(e.accounts_total);
			return t !== null && t > 0;
		}
		let Z = g(() => y.value.filter(Ae).map((e, t) => {
			let n = D(e.accounts_total), r = De(e), i = r && n !== null && n > 0 ? r.map((e) => ({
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
		})), je = g(() => Math.max(0, ...Z.value.map((e) => e.total ?? 0))), Me = g(() => Math.max(1, Math.ceil(je.value / 4))), Ne = g(() => Me.value * 4), Pe = g(() => [
			4,
			3,
			2,
			1,
			0
		].map((e) => e * Me.value)), Fe = [
			100,
			75,
			50,
			25,
			0
		], Ie = g(() => Z.value.flatMap((e) => e.share === null || !Z.value.length ? [] : [{
			date: e.row.date,
			share: e.share,
			left: (e.index + .5) / Z.value.length * 100,
			top: 100 - e.share
		}])), Le = g(() => {
			let e = [], t = [];
			for (let n of Z.value) n.share === null || !Z.value.length ? (t.length && e.push(t), t = []) : t.push({
				left: (n.index + .5) / Z.value.length * 100,
				top: 100 - n.share
			});
			return t.length && e.push(t), e.filter((e) => e.length > 1).map((e) => e.map((e) => `${e.left},${e.top}`).join(" "));
		}), Re = g(() => {
			let e = /* @__PURE__ */ new Map();
			for (let t of Z.value) for (let n of t.segments) e.set(n.key, (e.get(n.key) || 0) + n.count);
			return E.filter((t) => (e.get(t.key) || 0) > 0);
		}), Q = g(() => Ie.value.length > 0), ze = g(() => y.value.length - Z.value.length), $ = g(() => {
			let e = a.state.data?.summary;
			if (!e) return null;
			let t = D(e.accounts_total), n = Ee(e.promotion_presence, t), r = n?.find((e) => e.key === "eligible")?.count ?? null;
			return {
				total: t,
				values: n,
				share: r !== null && t ? r / t * 100 : null
			};
		});
		function Be(e) {
			_.value = e;
		}
		function Ve(e, t) {
			let n = Z.value, r = t;
			if (e.key === "ArrowRight") r = Math.min(n.length - 1, t + 1);
			else if (e.key === "ArrowLeft") r = Math.max(0, t - 1);
			else if (e.key === "Home") r = 0;
			else if (e.key === "End") r = n.length - 1;
			else return;
			e.preventDefault();
			let i = n[r]?.row;
			if (!i) return;
			Be(i.date);
			let a = e.currentTarget.parentElement?.querySelectorAll("[data-daily-bar]");
			a?.[r]?.focus({ preventScroll: !0 }), a?.[r]?.scrollIntoView?.({
				block: "nearest",
				inline: "nearest"
			});
		}
		function He(e, t) {
			let n = /* @__PURE__ */ new Date(`${e}T00:00:00Z`);
			return n.setUTCDate(n.getUTCDate() + t), n.toISOString().slice(0, 10);
		}
		function Ue() {
			let e = new Intl.DateTimeFormat("en-US", {
				timeZone: "Asia/Shanghai",
				year: "numeric",
				month: "2-digit",
				day: "2-digit"
			}).formatToParts(/* @__PURE__ */ new Date()), t = Object.fromEntries(e.filter((e) => e.type !== "literal").map((e) => [e.type, e.value]));
			return `${t.year}-${t.month}-${t.day}`;
		}
		function We(e) {
			o.value = e;
			let t = Ue();
			a.state.load(He(t, -(Number(e) - 1)), t);
		}
		function Ge() {
			o.value = "custom", c.value = a.state.displayedRange?.from || b.value.from, m.value = a.state.displayedRange?.to || b.value.to;
		}
		function Ke() {
			o.value === "custom" && c.value && m.value && c.value <= m.value && a.state.load(c.value, m.value);
		}
		return n(Z, (e) => {
			e.some((e) => e.row.date === _.value) || (_.value = e[0]?.row.date || "");
		}, { immediate: !0 }), (n, a) => (t(), x("section", k, [
			p("header", A, [p("div", null, [a[3] ||= p("h2", { id: "daily-registration-title" }, "每日账号注册与优惠", -1), p("p", null, "北京时间 · " + f(w.value) + " · 包含归档账号", 1)]), p("div", j, [p("span", M, f(C.value), 1), p("span", null, f(ee.value), 1)])]),
			p("div", N, [
				(t(), x(l, null, i([
					"3",
					"7",
					"30"
				], (e) => p("button", {
					key: e,
					type: "button",
					"data-daily-range-3": e === "3" ? "" : void 0,
					"data-daily-range-7": e === "7" ? "" : void 0,
					"data-daily-range-30": e === "30" ? "" : void 0,
					class: h({ active: o.value === e }),
					"aria-pressed": o.value === e,
					onClick: (t) => We(e)
				}, "近 " + f(e) + " 天", 11, P)), 64)),
				p("button", {
					type: "button",
					"data-daily-range-custom": "",
					class: h({ active: o.value === "custom" }),
					"aria-pressed": o.value === "custom",
					onClick: Ge
				}, "自定义", 10, F),
				o.value === "custom" ? (t(), x(l, { key: 0 }, [p("label", null, [a[4] ||= S("开始日期", -1), r(p("input", {
					"onUpdate:modelValue": a[0] ||= (e) => c.value = e,
					"aria-label": "开始日期",
					type: "date",
					onChange: Ke
				}, null, 544), [[v, c.value]])]), p("label", null, [a[5] ||= S("结束日期", -1), r(p("input", {
					"onUpdate:modelValue": a[1] ||= (e) => m.value = e,
					"aria-label": "结束日期",
					type: "date",
					onChange: Ke
				}, null, 544), [[v, m.value]])])], 64)) : s("", !0)
			]),
			e.state.error ? (t(), x("div", I, [p("span", null, f(T.value), 1), p("button", {
				type: "button",
				"data-daily-retry": "",
				disabled: e.state.loading,
				onClick: a[2] ||= (t) => e.state.load()
			}, "重试", 8, L)])) : s("", !0),
			e.state.data && !e.state.scopeCurrent ? (t(), x("div", te, f(e.state.loading ? "正在读取新日期范围，当前仍显示上一成功范围。" : "新日期范围读取失败，当前仍显示上一成功范围，请重试。"), 1)) : s("", !0),
			e.state.loading && !e.state.data ? (t(), x("div", R, "正在读取每日账号与优惠统计…")) : e.state.data ? (t(), x(l, { key: 3 }, [Z.value.length ? (t(), x("div", z, [
				p("div", ne, [p("div", null, [a[7] ||= p("h3", { id: "daily-combined-title" }, "每日账号数与优惠占比", -1), p("p", re, [
					p("span", null, [a[6] ||= S("柱形：账号数", -1), Re.value.length ? (t(), x(l, { key: 0 }, [S("（按优惠拆分）")], 64)) : s("", !0)]),
					Q.value ? (t(), x("span", ie, "柱顶：账号数 / 优惠占比")) : (t(), x("span", ae, "柱顶：账号数")),
					Q.value ? (t(), x("span", oe, "折线：优惠占比")) : s("", !0),
					Q.value ? (t(), x("span", B, "占比 = 有优惠 ÷ 总账号")) : s("", !0),
					ze.value > 0 ? (t(), x("span", se, "仅显示有账号的日期")) : s("", !0)
				])]), Re.value.length || Q.value ? (t(), x("div", ce, [(t(!0), x(l, null, i(Re.value, (e) => (t(), x("span", { key: e.key }, [p("i", { style: u({ background: e.color }) }, null, 4), S(f(e.label), 1)]))), 128)), Q.value ? (t(), x("span", le, [...a[8] ||= [p("i", { class: "is-line" }, null, -1), S("优惠占比", -1)]])) : s("", !0)])) : s("", !0)]),
				p("div", {
					class: h(["daily-combo-chart", { "has-share": Q.value }]),
					role: "group",
					"aria-label": "每日账号数与优惠占比组合图"
				}, [
					p("div", ue, [a[9] ||= p("span", null, "账号数", -1), p("div", V, [(t(!0), x(l, null, i(Pe.value, (e) => (t(), x("span", {
						key: e,
						"data-daily-axis-tick": ""
					}, f(O(e)), 1))), 128))])]),
					p("div", de, [p("div", {
						class: "daily-quantity-plot",
						style: u({
							gridTemplateColumns: `repeat(${Z.value.length},minmax(76px,1fr))`,
							minWidth: `${Z.value.length * 80}px`
						})
					}, [
						p("div", H, [(t(!0), x(l, null, i(Pe.value, (e) => (t(), x("i", { key: e }))), 128))]),
						Q.value ? (t(), x("div", fe, [(t(), x("svg", pe, [(t(!0), x(l, null, i(Le.value, (e, n) => (t(), x(l, { key: n }, [p("polyline", {
							class: "daily-share-line-halo",
							points: e,
							"vector-effect": "non-scaling-stroke"
						}, null, 8, U), p("polyline", {
							class: "daily-share-line",
							points: e,
							"vector-effect": "non-scaling-stroke"
						}, null, 8, me)], 64))), 128))])), (t(!0), x(l, null, i(Ie.value, (e) => (t(), x("i", {
							key: e.date,
							"data-daily-share-point": e.date,
							class: "daily-share-dot",
							style: u({
								left: `${e.left}%`,
								top: `${e.top}%`
							}),
							title: `${e.date} 有优惠 ${X(e.share)}`
						}, null, 12, W))), 128))])) : s("", !0),
						(t(!0), x(l, null, i(Z.value, (e, n) => (t(), x("button", {
							key: e.row.date,
							type: "button",
							class: h(["daily-bar-column", {
								selected: e.row.date === _.value,
								"is-empty": e.total === 0
							}]),
							"data-daily-bar": e.row.date,
							"aria-label": ke(e),
							title: ke(e),
							"aria-pressed": e.row.date === _.value,
							tabindex: e.row.date === _.value ? 0 : -1,
							onClick: (t) => Be(e.row.date),
							onFocus: (t) => Be(e.row.date),
							onKeydown: (e) => Ve(e, n)
						}, [
							p("span", he, [p("strong", ge, f(O(e.total)), 1), e.total === 0 ? (t(), x("em", _e, "无账号")) : e.share === null ? (t(), x("em", q, "待确认")) : (t(), x("em", K, f(X(e.share)), 1))]),
							p("span", ve, [e.segments.length ? (t(), x("span", {
								key: 0,
								class: "daily-stack",
								"data-daily-quantity": "",
								style: u({ height: `${Oe(e.total)}%` })
							}, [(t(!0), x(l, null, i(e.segments.filter((e) => e.count > 0), (e) => (t(), x("i", {
								key: e.key,
								"data-daily-segment": e.key,
								style: u({
									height: `${e.percent}%`,
									backgroundColor: e.color
								})
							}, null, 12, ye))), 128))], 4)) : (t(), x("span", {
								key: 1,
								class: "daily-stack daily-stack--neutral",
								"data-daily-quantity": "",
								"data-daily-neutral": "",
								style: u({ height: `${Oe(e.total)}%` })
							}, null, 4))]),
							p("span", be, f(e.row.date.slice(5)), 1)
						], 42, G))), 128))
					], 4)]),
					Q.value ? (t(), x("div", J, [a[10] ||= p("span", null, "优惠占比", -1), p("div", xe, [(t(), x(l, null, i(Fe, (e) => p("span", { key: e }, f(e) + "%", 1)), 64))])])) : s("", !0)
				], 2),
				Z.value.length > 3 ? (t(), x("p", Se, "左右滑动查看全部日期")) : s("", !0)
			])) : (t(), x("p", Ce, "所选日期暂无账号统计。")), $.value ? (t(), x("div", we, [a[11] ||= p("strong", null, "区间汇总", -1), $.value.values ? (t(), x("span", Te, "账号 " + f(O($.value.total)) + " · 有优惠 " + f(O($.value.values[0]?.count)) + "（" + f(X($.value.share)) + "） · 无优惠 " + f(O($.value.values[1]?.count)) + " · 待确认 " + f(O($.value.values[2]?.count)), 1)) : (t(), x("span", Y, "账号 " + f(O($.value.total)) + " · 优惠数据待查", 1))])) : s("", !0)], 64)) : s("", !0)
		]));
	}
}), [["__scopeId", "data-v-e0267035"]]), Ee = { class: "ov-section-head" }, De = { class: "ov-section-actions" }, Oe = { class: "ov-updated" }, ke = ["disabled"], Ae = {
	key: 0,
	class: "ov-error",
	role: "alert"
}, Z = {
	key: 1,
	class: "ov-alerts",
	"aria-label": "需要关注"
}, je = ["onClick"], Me = {
	key: 2,
	class: "ov-skeleton",
	"aria-label": "正在读取总览"
}, Ne = {
	key: 3,
	class: "ov-pulse",
	"aria-label": "服务脉搏"
}, Pe = ["title", "onClick"], Fe = { class: "ov-pulse-top" }, Ie = { class: "ov-pulse-badge" }, Le = {
	key: 4,
	class: "ov-grid"
}, Re = {
	class: "ov-card ov-card--email",
	"data-overview-card": "email",
	style: {
		"--accent": "#1f9d75",
		"--accent-soft": "#e7f6f0"
	}
}, Q = { class: "ov-card-head" }, ze = { class: "ov-figure" }, $ = { class: "ov-mini-grid ov-mini-grid--3" }, Be = {
	key: 0,
	class: "ov-bars"
}, Ve = { class: "ov-bar-label" }, He = {
	key: 1,
	class: "ov-empty"
}, Ue = {
	key: 2,
	class: "ov-foot"
}, We = {
	key: 3,
	class: "ov-foot"
}, Ge = {
	class: "ov-card ov-card--accounts",
	"data-overview-card": "accounts",
	style: {
		"--accent": "#5b5ce2",
		"--accent-soft": "#eeeefe"
	}
}, Ke = { class: "ov-card-head" }, qe = { class: "ov-figure" }, Je = {
	class: "ov-split",
	"aria-hidden": "true"
}, Ye = { class: "ov-legend" }, Xe = { class: "ov-mini-grid ov-mini-grid--2" }, Ze = { class: "ov-meter" }, Qe = { class: "ov-bar" }, $e = {
	class: "ov-card ov-card--codex",
	"data-overview-card": "codex",
	style: {
		"--accent": "#377dff",
		"--accent-soft": "#e9f1ff"
	}
}, et = { class: "ov-card-head" }, tt = { class: "ov-figure" }, nt = {
	key: 0,
	class: "ov-chip is-warn"
}, rt = { class: "ov-bar-label" }, it = { class: "ov-bar ov-bar--thick" }, at = { class: "ov-mini-grid ov-mini-grid--3" }, ot = { class: "ov-foot" }, st = {
	class: "ov-card ov-card--extract",
	"data-overview-card": "extract",
	style: {
		"--accent": "#d97706",
		"--accent-soft": "#fdf3e3"
	}
}, ct = { class: "ov-card-head" }, lt = { class: "ov-figure" }, ut = {
	key: 0,
	class: "ov-mini-grid ov-mini-grid--3"
}, dt = {
	key: 1,
	class: "ov-empty"
}, ft = { class: "ov-foot" }, pt = {
	class: "ov-card ov-card--plans",
	"data-overview-card": "plans",
	style: {
		"--accent": "#8b5cf6",
		"--accent-soft": "#f3edff"
	}
}, mt = { class: "ov-card-head" }, ht = { class: "ov-figure ov-figure--small" }, gt = { class: "ov-bars" }, _t = { class: "ov-bar-label" }, vt = { class: "ov-bar" }, yt = {
	key: 1,
	class: "ov-empty"
}, bt = {
	class: "ov-card ov-card--proxy",
	"data-overview-card": "proxy",
	style: {
		"--accent": "#0e9aa7",
		"--accent-soft": "#e6f6f7"
	}
}, xt = { class: "ov-card-head" }, St = { class: "ov-figure" }, Ct = { class: "ov-chip" }, wt = {
	key: 0,
	class: "ov-lease-list"
}, Tt = {
	key: 1,
	class: "ov-empty"
}, Et = {
	key: 2,
	class: "ov-foot"
}, Dt = {
	class: "ov-card ov-card--jobs",
	"data-overview-card": "jobs",
	style: {
		"--accent": "#475569",
		"--accent-soft": "#eef1f5"
	}
}, Ot = { class: "ov-card-head" }, kt = { class: "ov-task-columns" }, At = { class: "ov-task-block" }, jt = { class: "ov-mini-grid ov-mini-grid--3" }, Mt = { class: "ov-task-block" }, Nt = { class: "ov-mini-grid ov-mini-grid--3" }, Pt = { class: "is-ok" }, Ft = { class: "is-warn" }, It = { class: "is-danger" }, Lt = { class: "ov-task-block ov-task-block--wide" }, Rt = {
	key: 0,
	class: "ov-stack",
	"aria-hidden": "true"
}, zt = {
	key: 1,
	class: "ov-stack ov-stack--empty",
	"aria-hidden": "true"
}, Bt = { class: "ov-stack-legend" }, Vt = {
	key: 0,
	class: "ov-stack-empty-text"
}, Ht = {
	key: 0,
	class: "ov-foot"
}, Ut = /*#__PURE__*/ b(/* @__PURE__ */ e({
	__name: "DashboardPage",
	props: {
		api: {},
		deps: {}
	},
	setup(e, { expose: n }) {
		let r = e, m = O(r.api, r.deps), { data: _, extract: v, caps: b, daily: C, dailyLoading: w, dailyError: ee, dailyUpdatedAt: T, dailyRequestedRange: E, dailyDisplayedRange: k, dailyScopeCurrent: A, loading: j, error: M, updatedAt: N } = m, P = d(!1);
		a(() => {
			P.value = !0;
		});
		let F = (e) => new Intl.NumberFormat("zh-CN").format(Number(e || 0)), I = (e) => Number(e || 0), L = (e, t) => {
			let n = I(t);
			return n > 0 ? Math.max(0, Math.min(100, Math.round(I(e) / n * 100))) : 0;
		}, te = (e) => ({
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
		})[e] || e, R = g(() => _.value?.accounts || {}), z = g(() => _.value?.email?.supply || {}), ne = g(() => (Array.isArray(z.value?.sources) ? z.value.sources : Array.isArray(_.value?.email?.sources) ? _.value.email.sources : []).filter((e) => e?.kind === "local_pool")), re = g(() => ne.value.filter((e) => I(e.total) > 0 || I(e.available) > 0)), ie = g(() => Math.max(0, ne.value.length - re.value.length)), ae = g(() => z.value?.status === "error" ? "读取失败" : I(z.value?.available)), oe = g(() => z.value?.status === "error" ? "—" : F(ae.value)), B = g(() => I(z.value?.total)), se = g(() => I(z.value?.used)), ce = g(() => I(z.value?.failed) + I(z.value?.disabled)), le = g(() => z.value?.status === "error" ? "danger" : B.value > 0 && I(z.value?.available) === 0 ? "warn" : I(z.value?.available) > 0 ? "ok" : "idle"), ue = g(() => z.value?.status === "error" ? "读取失败" : B.value === 0 ? "未配置" : I(z.value?.available) === 0 ? "库存耗尽" : "库存正常"), V = g(() => _.value?.codex || {}), de = g(() => I(V.value.pending) > 0 ? "warn" : I(V.value.total) > 0 ? "ok" : "idle"), H = g(() => Object.entries(R.value?.plans || {}).map(([e, t]) => ({
			key: e,
			label: te(e),
			count: I(t)
		})).sort((e, t) => t.count - e.count)), fe = g(() => Math.max(1, ...H.value.map((e) => e.count))), pe = g(() => H.value.reduce((e, t) => e + t.count, 0)), U = g(() => _.value?.jobs || {}), me = g(() => b.value?.features?.register?.enabled === !1), W = g(() => ({ ...U.value?.counts || {} })), G = g(() => ({ ...U.value?.today_counts || {} })), he = g(() => I(W.value.pending) + I(W.value.running) + I(W.value.stopping));
		g(() => I(G.value.success) + I(G.value.partial_success) + I(G.value.failed));
		let ge = g(() => [
			{
				key: "success",
				label: "成功",
				value: I(W.value.success),
				color: "#1f9d75"
			},
			{
				key: "partial_success",
				label: "部分成功",
				value: I(W.value.partial_success),
				color: "#d99a2b"
			},
			{
				key: "failed",
				label: "失败",
				value: I(W.value.failed),
				color: "#d9534f"
			},
			{
				key: "cancelled",
				label: "停止/取消",
				value: I(W.value.stopped) + I(W.value.cancelled),
				color: "#98a2b3"
			}
		].filter((e) => e.value > 0)), _e = g(() => he.value > 0 ? "active" : I(G.value.failed) > 0 ? "warn" : "idle"), K = g(() => _.value?.proxy || {}), q = g(() => Array.isArray(K.value.leases) ? K.value.leases.slice(0, 3) : []), ve = g(() => Math.max(0, I(K.value.active_leases) - q.value.length)), ye = g(() => b.value?.proxy?.registration?.enabled === !1), be = g(() => I(K.value.active_leases) > 0 ? "ok" : "idle"), J = g(() => v.value || {}), xe = g(() => I(J.value.processing) > 0 ? "active" : "idle"), Se = g(() => I(J.value.all) === 0 && I(J.value.today_extracted) === 0 && I(J.value.processing) === 0 && I(J.value.awaiting_payment) === 0), Ce = g(() => [
			{
				id: "email",
				label: "邮箱",
				value: oe.value,
				badge: z.value?.status === "error" ? "读取失败" : I(z.value?.available) === 0 ? "库存耗尽" : `${oe.value} 可用`,
				hint: I(z.value?.available) === 0 ? "库存耗尽" : `邮箱总量 ${F(B.value)}`,
				tone: le.value,
				tab: "outlook"
			},
			{
				id: "accounts",
				label: "账号",
				value: F(R.value.active),
				badge: `${F(R.value.active)} 活跃`,
				hint: `归档 ${F(R.value.archived)}`,
				tone: "ok",
				tab: "accounts"
			},
			{
				id: "codex",
				label: "Codex",
				value: F(V.value.total),
				badge: I(V.value.pending) > 0 ? `待导 ${F(V.value.pending)}` : `${F(V.value.total)} 凭证`,
				hint: `待导出 ${F(V.value.pending)}`,
				tone: de.value,
				tab: "codex"
			},
			{
				id: "plans",
				label: "套餐",
				value: F(H.value.length),
				badge: `${F(H.value.length)} 类`,
				hint: `${F(pe.value)} 个已归类`,
				tone: "ok",
				tab: "accounts"
			},
			{
				id: "extract",
				label: "提炼",
				value: F(J.value.today_extracted),
				badge: I(J.value.processing) > 0 ? `进行 ${F(J.value.processing)}` : `今日 ${F(J.value.today_extracted)}`,
				hint: "今日已提炼",
				tone: xe.value,
				tab: "extract-workbench"
			},
			{
				id: "proxy",
				label: "代理",
				value: F(K.value.active_leases),
				badge: I(K.value.active_leases) > 0 ? `${F(K.value.active_leases)} 出口` : D(K.value.platform),
				hint: D(K.value.platform),
				tone: be.value,
				tab: "proxy-traffic"
			},
			{
				id: "jobs",
				label: "任务",
				value: F(he.value),
				badge: he.value > 0 ? `运行 ${F(he.value)}` : I(G.value.failed) > 0 ? `异常 ${F(G.value.failed)}` : "空闲",
				hint: `累计 ${F(U.value.total)}`,
				tone: _e.value,
				tab: "tasks"
			}
		]), we = g(() => {
			let e = [];
			return z.value?.status === "error" ? e.push({
				tone: "danger",
				text: "邮箱池统计读取失败，暂时无法判断可用库存。",
				tab: "outlook",
				label: "检查邮箱池"
			}) : B.value > 0 && I(z.value?.available) === 0 && e.push({
				tone: "warning",
				text: `邮箱池已用完（已用 ${F(se.value)} / 邮箱总量 ${F(B.value)}），新的注册任务取不到邮箱。`,
				tab: "outlook",
				label: "添加邮箱库存"
			}), e.slice(0, 2);
		}), Te = g(() => N.value ? `数据更新 ${new Date(N.value).toLocaleTimeString("zh-CN", { hour12: !1 })}` : j.value ? "正在读取…" : "尚未读取"), Y = (e) => r.deps.onNavigate?.(e), Ut = g(() => ({
			data: C.value,
			loading: w.value,
			error: ee.value,
			updatedAt: T.value,
			requestedRange: E.value,
			displayedRange: k.value,
			scopeCurrent: A.value,
			load: m.loadDaily
		}));
		return n({
			load: m.load,
			setVisible: m.setVisible,
			openCustomizer: () => {},
			closeCustomizer: () => {},
			resetLayout: () => {}
		}), (e, n) => (t(), x("div", { class: h(["ov-page", { "is-mounted": P.value }]) }, [
			p("div", Ee, [n[11] ||= p("div", { class: "ov-section-title" }, [p("h2", null, "服务脉搏"), p("p", null, "邮箱 · 账号 · Codex · 套餐 · 提炼 · 代理 · 任务")], -1), p("div", De, [p("span", Oe, [n[9] ||= p("i", { "aria-hidden": "true" }, null, -1), S(f(Te.value), 1)]), p("button", {
				type: "button",
				class: "ov-refresh ui-refresh-button",
				disabled: y(j),
				onClick: n[0] ||= (e) => y(m).load()
			}, [n[10] ||= p("svg", {
				viewBox: "0 0 24 24",
				"aria-hidden": "true"
			}, [p("path", { d: "M20 11a8 8 0 1 0-2.3 6.7" }), p("path", { d: "M20 4v7h-7" })], -1), S(" " + f(y(j) ? "刷新中" : "刷新"), 1)], 8, ke)])]),
			y(M) ? (t(), x("div", Ae, [p("div", null, [n[12] ||= p("strong", null, "总览加载失败", -1), p("span", null, f(y(M)), 1)]), p("button", {
				type: "button",
				onClick: n[1] ||= (e) => y(m).load()
			}, "重试")])) : s("", !0),
			we.value.length ? (t(), x("section", Z, [(t(!0), x(l, null, i(we.value, (e) => (t(), x("article", {
				key: e.text,
				class: h(["ov-alert", `is-${e.tone}`])
			}, [
				n[13] ||= p("svg", {
					viewBox: "0 0 24 24",
					"aria-hidden": "true"
				}, [
					p("path", { d: "M12 9v4" }),
					p("path", { d: "M12 17h.01" }),
					p("path", { d: "M10.3 3.9 1.8 18a2 2 0 0 0 1.7 3h17a2 2 0 0 0 1.7-3L13.7 3.9a2 2 0 0 0-3.4 0Z" })
				], -1),
				p("p", null, f(e.text), 1),
				p("button", {
					type: "button",
					onClick: (t) => Y(e.tab)
				}, f(e.label), 9, je)
			], 2))), 128))])) : s("", !0),
			!y(_) && y(j) ? (t(), x("section", Me, [...n[14] ||= [p("div", { class: "ov-skeleton-pulse" }, null, -1), p("div", { class: "ov-skeleton-grid" }, [
				p("i"),
				p("i"),
				p("i"),
				p("i")
			], -1)]])) : s("", !0),
			y(_) ? (t(), x("nav", Ne, [(t(!0), x(l, null, i(Ce.value, (e) => (t(), x("button", {
				key: e.id,
				type: "button",
				class: h(["ov-pulse-item", [`is-${e.tone}`, { "is-zero": e.value === "0" }]]),
				title: `${e.label} · ${e.hint}`,
				onClick: (t) => Y(e.tab)
			}, [p("span", Fe, [n[15] ||= p("i", { "aria-hidden": "true" }, null, -1), S(f(e.label), 1)]), p("span", Ie, [p("strong", null, f(e.badge), 1)])], 10, Pe))), 128))])) : s("", !0),
			o(X, { state: Ut.value }, null, 8, ["state"]),
			y(_) ? (t(), x("div", Le, [
				p("article", Re, [
					p("header", Q, [n[17] ||= c("<div class=\"ov-card-title\" data-v-0fbfb63f><span class=\"ov-icon\" data-v-0fbfb63f><svg viewBox=\"0 0 24 24\" aria-hidden=\"true\" data-v-0fbfb63f><rect x=\"3\" y=\"5\" width=\"18\" height=\"14\" rx=\"2\" data-v-0fbfb63f></rect><path d=\"m3 7 9 6 9-6\" data-v-0fbfb63f></path></svg></span><div data-v-0fbfb63f><h3 data-v-0fbfb63f>邮箱池</h3><p data-v-0fbfb63f>本地库存与来源</p></div></div>", 1), p("button", {
						type: "button",
						class: "ov-link",
						"data-overview-action": "email",
						onClick: n[2] ||= (e) => Y("outlook")
					}, [...n[16] ||= [S("管理", -1), p("svg", {
						viewBox: "0 0 24 24",
						"aria-hidden": "true"
					}, [p("path", { d: "m9 6 6 6-6 6" })], -1)]])]),
					p("div", ze, [
						p("strong", { class: h({ "is-danger": le.value === "warn" }) }, f(oe.value), 3),
						n[18] ||= p("span", null, "可用", -1),
						le.value === "ok" ? s("", !0) : (t(), x("em", {
							key: 0,
							class: h(["ov-chip", `is-${le.value}`])
						}, f(ue.value), 3))
					]),
					p("div", $, [
						p("div", null, [n[19] ||= p("span", null, "邮箱总量", -1), p("strong", null, f(F(B.value)), 1)]),
						p("div", null, [n[20] ||= p("span", null, "已使用", -1), p("strong", null, f(F(se.value)), 1)]),
						p("div", null, [n[21] ||= p("span", null, "停用 / 失败", -1), p("strong", null, f(F(ce.value)), 1)])
					]),
					re.value.length ? (t(), x("ul", Be, [(t(!0), x(l, null, i(re.value, (e) => (t(), x("li", { key: e.source }, [p("div", Ve, [p("span", null, f(e.label), 1), p("small", null, f(I(e.available) === 0 ? "已用尽" : `可用 ${F(e.available)}`) + " / " + f(F(e.total)), 1)]), p("div", { class: h(["ov-bar", { "is-spent": I(e.available) === 0 && I(e.total) > 0 }]) }, [p("i", { style: u({ width: L(e.available, e.total) + "%" }) }, null, 4)], 2)]))), 128))])) : (t(), x("p", He, "还没有可统计的邮箱库存。")),
					ie.value ? (t(), x("p", Ue, "另有 " + f(ie.value) + " 个来源暂无库存 · 仅统计本地库存", 1)) : (t(), x("p", We, "仅统计本地库存，用完后需手动导入"))
				]),
				p("article", Ge, [
					p("header", Ke, [n[23] ||= c("<div class=\"ov-card-title\" data-v-0fbfb63f><span class=\"ov-icon\" data-v-0fbfb63f><svg viewBox=\"0 0 24 24\" aria-hidden=\"true\" data-v-0fbfb63f><path d=\"M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2\" data-v-0fbfb63f></path><circle cx=\"9\" cy=\"7\" r=\"4\" data-v-0fbfb63f></circle><path d=\"M22 21v-2a4 4 0 0 0-3-3.9\" data-v-0fbfb63f></path></svg></span><div data-v-0fbfb63f><h3 data-v-0fbfb63f>账号</h3><p data-v-0fbfb63f>账号资产</p></div></div>", 1), p("button", {
						type: "button",
						class: "ov-link",
						"data-overview-action": "accounts",
						onClick: n[3] ||= (e) => Y("accounts")
					}, [...n[22] ||= [S("管理", -1), p("svg", {
						viewBox: "0 0 24 24",
						"aria-hidden": "true"
					}, [p("path", { d: "m9 6 6 6-6 6" })], -1)]])]),
					p("div", qe, [p("strong", null, f(F(R.value.active)), 1), n[24] ||= p("span", null, "活跃账号", -1)]),
					p("div", Je, [p("i", {
						class: "is-active",
						style: u({ width: L(R.value.active, R.value.total) + "%" })
					}, null, 4), p("i", {
						class: "is-idle",
						style: u({ width: L(R.value.archived, R.value.total) + "%" })
					}, null, 4)]),
					p("div", Ye, [p("span", null, [n[25] ||= p("i", { style: { background: "#5b5ce2" } }, null, -1), S("活跃 " + f(F(R.value.active)), 1)]), p("span", null, [n[26] ||= p("i", { style: { background: "#d7dbe5" } }, null, -1), S("归档 " + f(F(R.value.archived)), 1)])]),
					p("div", Xe, [p("div", null, [n[27] ||= p("span", null, "账号总数", -1), p("strong", null, f(F(R.value.total)), 1)]), p("div", null, [n[28] ||= p("span", null, "Codex 就绪", -1), p("strong", null, f(F(R.value.codex_ready)), 1)])]),
					p("div", Ze, [
						n[29] ||= p("span", null, "Codex 就绪率", -1),
						p("div", Qe, [p("i", { style: u({ width: L(R.value.codex_ready, R.value.active) + "%" }) }, null, 4)]),
						p("strong", null, f(L(R.value.codex_ready, R.value.active)) + "%", 1)
					])
				]),
				p("article", $e, [
					p("header", et, [n[31] ||= c("<div class=\"ov-card-title\" data-v-0fbfb63f><span class=\"ov-icon\" data-v-0fbfb63f><svg viewBox=\"0 0 24 24\" aria-hidden=\"true\" data-v-0fbfb63f><rect x=\"3\" y=\"11\" width=\"18\" height=\"10\" rx=\"2\" data-v-0fbfb63f></rect><path d=\"M7 11V7a5 5 0 0 1 10 0v4\" data-v-0fbfb63f></path></svg></span><div data-v-0fbfb63f><h3 data-v-0fbfb63f>Codex</h3><p data-v-0fbfb63f>授权凭证</p></div></div>", 1), p("button", {
						type: "button",
						class: "ov-link",
						"data-overview-action": "codex",
						onClick: n[4] ||= (e) => Y("codex")
					}, [...n[30] ||= [S("查看", -1), p("svg", {
						viewBox: "0 0 24 24",
						"aria-hidden": "true"
					}, [p("path", { d: "m9 6 6 6-6 6" })], -1)]])]),
					p("div", tt, [
						p("strong", null, f(F(V.value.total)), 1),
						n[32] ||= p("span", null, "已导出凭证", -1),
						de.value === "warn" ? (t(), x("em", nt, "待导出")) : s("", !0)
					]),
					p("div", rt, [n[33] ||= p("span", null, "导出进度", -1), p("small", null, f(F(V.value.exported)) + " / " + f(F(V.value.total)), 1)]),
					p("div", it, [p("i", { style: u({ width: L(V.value.exported, V.value.total) + "%" }) }, null, 4)]),
					p("div", at, [
						p("div", null, [n[34] ||= p("span", null, "已导出", -1), p("strong", null, f(F(V.value.exported)), 1)]),
						p("div", null, [n[35] ||= p("span", null, "待导出", -1), p("strong", null, f(F(V.value.pending)), 1)]),
						p("div", null, [n[36] ||= p("span", null, "账号就绪", -1), p("strong", null, f(F(R.value.codex_ready)), 1)])
					]),
					p("p", ot, "账号 Codex 就绪 " + f(F(R.value.codex_ready)) + " · 覆盖 " + f(L(R.value.codex_ready, R.value.active)) + "% 活跃账号", 1)
				]),
				p("article", st, [
					p("header", ct, [n[38] ||= c("<div class=\"ov-card-title\" data-v-0fbfb63f><span class=\"ov-icon\" data-v-0fbfb63f><svg viewBox=\"0 0 24 24\" aria-hidden=\"true\" data-v-0fbfb63f><path d=\"m12 3 1.9 5.1L19 10l-5.1 1.9L12 17l-1.9-5.1L5 10l5.1-1.9L12 3Z\" data-v-0fbfb63f></path><path d=\"M19 15.5 20 18l2.5 1-2.5 1L19 22l-1-2-2.5-1 2.5-1 1-2.5Z\" data-v-0fbfb63f></path></svg></span><div data-v-0fbfb63f><h3 data-v-0fbfb63f>提炼</h3><p data-v-0fbfb63f>提链工作台</p></div></div>", 1), p("button", {
						type: "button",
						class: "ov-link",
						"data-overview-action": "extract",
						onClick: n[5] ||= (e) => Y("extract-workbench")
					}, [...n[37] ||= [S("工作台", -1), p("svg", {
						viewBox: "0 0 24 24",
						"aria-hidden": "true"
					}, [p("path", { d: "m9 6 6 6-6 6" })], -1)]])]),
					p("div", lt, [
						p("strong", null, f(F(J.value.today_extracted)), 1),
						n[39] ||= p("span", null, "今日已提炼", -1),
						p("em", { class: h(["ov-chip", `is-${xe.value}`]) }, f(xe.value === "idle" ? "空闲" : "处理中"), 3)
					]),
					Se.value ? s("", !0) : (t(), x("div", ut, [
						p("div", null, [n[40] ||= p("span", null, "Plus 已确认", -1), p("strong", null, f(F(J.value.today_plus_confirmed)), 1)]),
						p("div", null, [n[41] ||= p("span", null, "处理中", -1), p("strong", null, f(F(J.value.processing)), 1)]),
						p("div", null, [n[42] ||= p("span", null, "待支付", -1), p("strong", null, f(F(J.value.awaiting_payment)), 1)])
					])),
					Se.value ? (t(), x("p", dt, "今日还没有提炼任务，进入工作台即可发起。")) : s("", !0),
					p("p", ft, f(Se.value ? "提链工作台空闲" : `累计 ${F(J.value.all)} 个提炼任务`), 1)
				]),
				p("article", pt, [p("header", mt, [n[44] ||= c("<div class=\"ov-card-title\" data-v-0fbfb63f><span class=\"ov-icon\" data-v-0fbfb63f><svg viewBox=\"0 0 24 24\" aria-hidden=\"true\" data-v-0fbfb63f><path d=\"M12 2 2 7l10 5 10-5-10-5Z\" data-v-0fbfb63f></path><path d=\"m2 12 10 5 10-5\" data-v-0fbfb63f></path><path d=\"m2 17 10 5 10-5\" data-v-0fbfb63f></path></svg></span><div data-v-0fbfb63f><h3 data-v-0fbfb63f>套餐</h3><p data-v-0fbfb63f>账号套餐分布</p></div></div>", 1), p("button", {
					type: "button",
					class: "ov-link",
					"data-overview-action": "plans",
					onClick: n[6] ||= (e) => Y("accounts")
				}, [...n[43] ||= [S("账号", -1), p("svg", {
					viewBox: "0 0 24 24",
					"aria-hidden": "true"
				}, [p("path", { d: "m9 6 6 6-6 6" })], -1)]])]), H.value.length ? (t(), x(l, { key: 0 }, [p("div", ht, [p("strong", null, f(F(H.value.length)), 1), p("span", null, "种套餐 · " + f(F(pe.value)) + " 个账号", 1)]), p("ul", gt, [(t(!0), x(l, null, i(H.value, (e) => (t(), x("li", { key: e.key }, [p("div", _t, [p("span", null, f(e.label), 1), p("small", null, f(F(e.count)) + " · " + f(L(e.count, pe.value)) + "%", 1)]), p("div", vt, [p("i", { style: u({ width: Math.max(4, Math.round(e.count / fe.value * 100)) + "%" }) }, null, 4)])]))), 128))])], 64)) : (t(), x("p", yt, "还没有可用的套餐数据。"))]),
				p("article", bt, [
					p("header", xt, [n[46] ||= c("<div class=\"ov-card-title\" data-v-0fbfb63f><span class=\"ov-icon\" data-v-0fbfb63f><svg viewBox=\"0 0 24 24\" aria-hidden=\"true\" data-v-0fbfb63f><circle cx=\"12\" cy=\"12\" r=\"9\" data-v-0fbfb63f></circle><path d=\"M3 12h18\" data-v-0fbfb63f></path><path d=\"M12 3c2.4 2.5 3.7 5.5 3.7 9s-1.3 6.5-3.7 9c-2.4-2.5-3.7-5.5-3.7-9S9.6 5.5 12 3Z\" data-v-0fbfb63f></path></svg></span><div data-v-0fbfb63f><h3 data-v-0fbfb63f>代理</h3><p data-v-0fbfb63f>网络出口</p></div></div>", 1), p("button", {
						type: "button",
						class: "ov-link",
						"data-overview-action": "proxy",
						onClick: n[7] ||= (e) => Y("proxy-traffic")
					}, [...n[45] ||= [S("查看", -1), p("svg", {
						viewBox: "0 0 24 24",
						"aria-hidden": "true"
					}, [p("path", { d: "m9 6 6 6-6 6" })], -1)]])]),
					p("div", St, [
						p("strong", null, f(F(K.value.active_leases)), 1),
						n[47] ||= p("span", null, "活跃出口", -1),
						p("em", Ct, f(y(D)(K.value.platform)), 1)
					]),
					q.value.length ? (t(), x("ul", wt, [(t(!0), x(l, null, i(q.value, (e, r) => (t(), x("li", { key: r }, [
						n[48] ||= p("i", { "aria-hidden": "true" }, null, -1),
						p("span", null, f(e.endpoint || e.exit_ip || "活跃出口"), 1),
						p("small", null, f(e.region || e.provider || ""), 1)
					]))), 128))])) : (t(), x("p", Tt, f(ye.value ? "注册代理未启用，当前没有活跃租约。" : `当前没有活跃的代理租约，新任务会走 ${y(D)(K.value.platform)}。`), 1)),
					q.value.length ? (t(), x("p", Et, [S(f(ye.value ? "注册代理未启用，已有租约仍保留" : `代理平台 ${y(D)(K.value.platform)}`), 1), ve.value ? (t(), x(l, { key: 0 }, [S(" · 另有 " + f(ve.value) + " 个活跃出口", 1)], 64)) : s("", !0)])) : s("", !0)
				]),
				p("article", Dt, [
					p("header", Ot, [n[50] ||= c("<div class=\"ov-card-title\" data-v-0fbfb63f><span class=\"ov-icon\" data-v-0fbfb63f><svg viewBox=\"0 0 24 24\" aria-hidden=\"true\" data-v-0fbfb63f><path d=\"M9 5h11\" data-v-0fbfb63f></path><path d=\"M9 12h11\" data-v-0fbfb63f></path><path d=\"M9 19h11\" data-v-0fbfb63f></path><circle cx=\"4\" cy=\"5\" r=\"1\" data-v-0fbfb63f></circle><circle cx=\"4\" cy=\"12\" r=\"1\" data-v-0fbfb63f></circle><circle cx=\"4\" cy=\"19\" r=\"1\" data-v-0fbfb63f></circle></svg></span><div data-v-0fbfb63f><h3 data-v-0fbfb63f>任务</h3><p data-v-0fbfb63f>注册流水线与队列</p></div></div>", 1), p("button", {
						type: "button",
						class: "ov-link",
						"data-overview-action": "jobs",
						onClick: n[8] ||= (e) => Y("tasks")
					}, [...n[49] ||= [S("任务中心", -1), p("svg", {
						viewBox: "0 0 24 24",
						"aria-hidden": "true"
					}, [p("path", { d: "m9 6 6 6-6 6" })], -1)]])]),
					p("div", kt, [
						p("section", At, [n[54] ||= p("h4", null, "当前队列", -1), p("div", jt, [
							p("div", null, [n[51] ||= p("span", null, "运行中", -1), p("strong", null, f(F(W.value.running)), 1)]),
							p("div", null, [n[52] ||= p("span", null, "待处理", -1), p("strong", null, f(F(W.value.pending)), 1)]),
							p("div", null, [n[53] ||= p("span", null, "停止中", -1), p("strong", null, f(F(W.value.stopping)), 1)])
						])]),
						p("section", Mt, [p("h4", null, [n[55] ||= S("今日结果 ", -1), p("small", null, f(U.value.today), 1)]), p("div", Nt, [
							p("div", null, [n[56] ||= p("span", null, "成功", -1), p("strong", Pt, f(F(G.value.success)), 1)]),
							p("div", null, [n[57] ||= p("span", null, "部分成功", -1), p("strong", Ft, f(F(G.value.partial_success)), 1)]),
							p("div", null, [n[58] ||= p("span", null, "失败", -1), p("strong", It, f(F(G.value.failed)), 1)])
						])]),
						p("section", Lt, [
							p("h4", null, [n[59] ||= S("累计结果 ", -1), p("small", null, f(F(U.value.total)) + " 个任务", 1)]),
							ge.value.length ? (t(), x("div", Rt, [(t(!0), x(l, null, i(ge.value, (e) => (t(), x("i", {
								key: e.key,
								style: u({
									width: e.value / Math.max(1, U.value.total) * 100 + "%",
									background: e.color
								})
							}, null, 4))), 128))])) : (t(), x("div", zt)),
							p("div", Bt, [(t(!0), x(l, null, i(ge.value, (e) => (t(), x("span", { key: e.key }, [p("i", { style: u({ background: e.color }) }, null, 4), S(f(e.label) + " " + f(F(e.value)), 1)]))), 128)), ge.value.length ? s("", !0) : (t(), x("span", Vt, "暂无累计结果"))])
						])
					]),
					me.value ? (t(), x("p", Ht, "注册功能未启用，历史任务仍可查看。")) : s("", !0)
				])
			])) : s("", !0)
		], 2));
	}
}), [["__scopeId", "data-v-0fbfb63f"]]);
// src/api/dashboard.ts
async function Wt(e, t) {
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
function Gt(e = (e, t) => C(e, t), t) {
	let n = (t, n) => e(t, n ? { signal: n } : void 0);
	return {
		dashboard: (e) => n("/api/dashboard", e),
		extractSummary: (e) => n("/api/extract-workbench/summary", e),
		registrationDaily: (e, t, r) => {
			let i = new URLSearchParams();
			e && i.set("date_from", e), t && i.set("date_to", t);
			let a = i.toString() ? `?${i.toString()}` : "";
			return n(`/api/dashboard/registration-daily${a}`, r);
		},
		async capabilities(e) {
			let r = t?.();
			if (!r) return n("/api/capabilities", e);
			let i = await Wt(r, e);
			if (typeof i != "object" || !i || !("ok" in i) || i.ok !== !0) throw new w("能力检查返回无效数据", 200);
			return i;
		}
	};
}
// src/dashboard.ts
function Kt(e, t = {}) {
	let n = _(Ut, {
		api: t.api || Gt(void 0, t.pendingCapabilities),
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
export { Kt as mountDashboard };
