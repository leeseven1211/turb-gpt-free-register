import { C as e, F as t, H as n, K as r, L as i, M as a, S as o, _ as s, b as c, ct as l, d as u, ft as d, h as f, j as p, m, n as h, o as g, pt as _, t as v, tt as y, ut as b, v as x, x as S } from "./_plugin-vue_export-helper-Di6Ipbtt.js";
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
	let r = y(null), i = y(null), o = y({}), s = y(null), c = y(!1), l = y(""), u = y(null), d = y(null), f = y(null), h = y(!1), g = y(""), _ = y(null), v = y(!!t.visible), b = y(!1), x, S, C, w, T, D = "", O = !1, k = !1, A = 0, j = 0, M = {};
	function te(t, n) {
		if (k || !v.value || document.hidden || !e.registrationDaily) return Promise.resolve();
		let r = t !== void 0 || n !== void 0, i = r ? t || void 0 : M.from, a = r ? n || void 0 : M.to, o = JSON.stringify([i || "", a || ""]);
		if (T && D === o) return T;
		M = {
			from: i,
			to: a
		}, r && (d.value = {
			from: i,
			to: a
		});
		let p = ++j;
		C?.abort(), C = new AbortController(), c.value = !0, l.value = "";
		let m = C.signal, h = (async () => {
			try {
				let t = await e.registrationDaily?.(i, a, m);
				if (p !== j || !v.value || document.hidden) return;
				if (!t || t.ok === !1) throw Error(t?.message || "每日注册统计读取失败");
				s.value = t, f.value = {
					from: typeof t.date_from == "string" ? t.date_from : i,
					to: typeof t.date_to == "string" ? t.date_to : a
				}, u.value = typeof t.updated_at == "string" ? t.updated_at : (/* @__PURE__ */ new Date()).toISOString();
			} catch (e) {
				p === j && !String(e?.name || "").includes("Abort") && (l.value = e?.message || "每日注册统计读取失败");
			} finally {
				p === j && (c.value = !1, T = void 0);
			}
		})();
		return T = h, D = o, h;
	}
	function N(e) {
		k || v.value === !!e || (v.value = !!e, A++, j++, S?.abort(), C?.abort(), w = void 0, T = void 0, O = !1, v.value ? (P(), F(!0)) : (x && window.clearInterval(x), x = void 0, h.value = !1, c.value = !1, D = ""));
	}
	function P() {
		x && window.clearInterval(x), x = window.setInterval(() => void F(!0), ee);
	}
	function F(n = !1) {
		if (k || !v.value || document.hidden) return Promise.resolve();
		let a = n && b.value;
		if (w) return !a && O && (h.value = !0), w;
		te(M.from, M.to);
		let s = ++A;
		S?.abort(), S = new AbortController(), O = !0, a || (h.value = !0), n || (g.value = "");
		let c = S.signal, l = () => s === A && v.value && !document.hidden, u = (async () => {
			try {
				let n = await e.dashboard(c);
				if (!l()) return;
				r.value = n, b.value = !0, g.value = "", _.value = Date.now(), t.onReady?.();
			} catch (e) {
				l() && !String(e?.name || "").includes("Abort") && (g.value = e?.message || "总览加载失败");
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
	let I = () => {
		!document.hidden && v.value ? F(!0) : (A++, j++, S?.abort(), C?.abort(), w = void 0, T = void 0, D = "", O = !1, h.value = !1, c.value = !1);
	};
	a(() => {
		document.addEventListener("visibilitychange", I), v.value && (P(), F());
	}), p(() => {
		k = !0, v.value = !1, A++, j++, w = void 0, T = void 0, D = "", O = !1, h.value = !1, c.value = !1, document.removeEventListener("visibilitychange", I), S?.abort(), C?.abort(), x && window.clearInterval(x), x = void 0;
	}), n(() => t.visible, (e) => N(!!e));
	let ne = m(() => !!r.value);
	return {
		data: r,
		extract: i,
		caps: o,
		daily: s,
		dailyLoading: c,
		dailyError: l,
		dailyUpdatedAt: u,
		dailyRequestedRange: d,
		dailyDisplayedRange: f,
		dailyScopeCurrent: m(() => !s.value || !d.value || d.value.from === f.value?.from && d.value.to === f.value?.to),
		loading: h,
		error: g,
		updatedAt: _,
		visible: v,
		hasData: ne,
		load: F,
		loadDaily: te,
		setVisible: N
	};
}
// src/features/dashboard/DailyRegistrationStats.vue?vue&type=script&setup=true&lang.ts
var k = {
	class: "daily-stats",
	"aria-labelledby": "daily-registration-title"
}, A = { class: "daily-stats-head" }, j = { class: "daily-stats-meta" }, M = { "data-daily-range": "" }, te = {
	class: "daily-stats-controls",
	role: "group",
	"aria-label": "统计日期范围"
}, N = [
	"data-daily-range-3",
	"data-daily-range-7",
	"data-daily-range-30",
	"aria-pressed",
	"onClick"
], P = ["aria-pressed"], F = {
	key: 0,
	class: "daily-stats-error",
	"data-daily-error": "",
	role: "alert"
}, I = ["disabled"], ne = {
	key: 1,
	class: "daily-stats-stale",
	"data-daily-stale": "",
	role: "status"
}, L = {
	key: 2,
	class: "daily-stats-loading",
	"aria-live": "polite"
}, R = {
	key: 0,
	class: "daily-chart-card"
}, re = { class: "daily-section-heading" }, ie = { class: "daily-chart-note" }, ae = { key: 0 }, oe = { key: 1 }, se = { key: 2 }, z = { key: 3 }, ce = { key: 4 }, le = {
	key: 0,
	class: "daily-legend",
	"aria-label": "图例"
}, B = { key: 0 }, ue = {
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
}, Te = { key: 0 }, Y = { key: 1 }, X = /*#__PURE__*/ v(/* @__PURE__ */ e({
	__name: "DailyRegistrationStats",
	props: { state: {} },
	setup(e) {
		let a = e, o = y("3"), c = y(""), l = y(""), p = y(""), h = m(() => Array.isArray(a.state.data?.rows) ? a.state.data.rows : []), v = m(() => ({
			from: a.state.data?.date_from || h.value[0]?.date || "",
			to: a.state.data?.date_to || h.value[h.value.length - 1]?.date || ""
		})), C = m(() => v.value.from && v.value.to ? `${v.value.from} 至 ${v.value.to}` : "日期范围待返回"), w = m(() => a.state.data?.cohort_basis_label || "按账号首次入库日期统计"), ee = m(() => a.state.updatedAt ? `更新于 ${new Date(a.state.updatedAt).toLocaleString("zh-CN", {
			month: "2-digit",
			day: "2-digit",
			hour: "2-digit",
			minute: "2-digit",
			hour12: !1,
			timeZone: "Asia/Shanghai"
		})}` : a.state.loading ? "正在读取…" : "尚未读取"), T = m(() => a.state.error && a.state.data ? `${a.state.error}，当前仍显示上次成功的统计。` : a.state.error), E = [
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
		let Z = m(() => h.value.filter(Ae).map((e, t) => {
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
		})), je = m(() => Math.max(0, ...Z.value.map((e) => e.total ?? 0))), Me = m(() => Math.max(1, Math.ceil(je.value / 4))), Ne = m(() => Me.value * 4), Pe = m(() => [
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
		], Ie = m(() => Z.value.flatMap((e) => e.share === null || !Z.value.length ? [] : [{
			date: e.row.date,
			share: e.share,
			left: (e.index + .5) / Z.value.length * 100,
			top: 100 - e.share
		}])), Le = m(() => {
			let e = [], t = [];
			for (let n of Z.value) n.share === null || !Z.value.length ? (t.length && e.push(t), t = []) : t.push({
				left: (n.index + .5) / Z.value.length * 100,
				top: 100 - n.share
			});
			return t.length && e.push(t), e.filter((e) => e.length > 1).map((e) => e.map((e) => `${e.left},${e.top}`).join(" "));
		}), Re = m(() => {
			let e = /* @__PURE__ */ new Map();
			for (let t of Z.value) for (let n of t.segments) e.set(n.key, (e.get(n.key) || 0) + n.count);
			return E.filter((t) => (e.get(t.key) || 0) > 0);
		}), Q = m(() => Ie.value.length > 0), ze = m(() => h.value.length - Z.value.length), $ = m(() => {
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
			p.value = e;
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
			o.value = "custom", c.value = a.state.displayedRange?.from || v.value.from, l.value = a.state.displayedRange?.to || v.value.to;
		}
		function Ke() {
			o.value === "custom" && c.value && l.value && c.value <= l.value && a.state.load(c.value, l.value);
		}
		return n(Z, (e) => {
			e.some((e) => e.row.date === p.value) || (p.value = e[0]?.row.date || "");
		}, { immediate: !0 }), (n, a) => (t(), x("section", k, [
			f("header", A, [f("div", null, [a[3] ||= f("h2", { id: "daily-registration-title" }, "每日账号注册与优惠", -1), f("p", null, "北京时间 · " + _(w.value) + " · 包含归档账号", 1)]), f("div", j, [f("span", M, _(C.value), 1), f("span", null, _(ee.value), 1)])]),
			f("div", te, [
				(t(), x(u, null, i([
					"3",
					"7",
					"30"
				], (e) => f("button", {
					key: e,
					type: "button",
					"data-daily-range-3": e === "3" ? "" : void 0,
					"data-daily-range-7": e === "7" ? "" : void 0,
					"data-daily-range-30": e === "30" ? "" : void 0,
					class: b({ active: o.value === e }),
					"aria-pressed": o.value === e,
					onClick: (t) => We(e)
				}, "近 " + _(e) + " 天", 11, N)), 64)),
				f("button", {
					type: "button",
					"data-daily-range-custom": "",
					class: b({ active: o.value === "custom" }),
					"aria-pressed": o.value === "custom",
					onClick: Ge
				}, "自定义", 10, P),
				o.value === "custom" ? (t(), x(u, { key: 0 }, [f("label", null, [a[4] ||= S("开始日期", -1), r(f("input", {
					"onUpdate:modelValue": a[0] ||= (e) => c.value = e,
					"aria-label": "开始日期",
					type: "date",
					onChange: Ke
				}, null, 544), [[g, c.value]])]), f("label", null, [a[5] ||= S("结束日期", -1), r(f("input", {
					"onUpdate:modelValue": a[1] ||= (e) => l.value = e,
					"aria-label": "结束日期",
					type: "date",
					onChange: Ke
				}, null, 544), [[g, l.value]])])], 64)) : s("", !0)
			]),
			e.state.error ? (t(), x("div", F, [f("span", null, _(T.value), 1), f("button", {
				type: "button",
				"data-daily-retry": "",
				disabled: e.state.loading,
				onClick: a[2] ||= (t) => e.state.load()
			}, "重试", 8, I)])) : s("", !0),
			e.state.data && !e.state.scopeCurrent ? (t(), x("div", ne, _(e.state.loading ? "正在读取新日期范围，当前仍显示上一成功范围。" : "新日期范围读取失败，当前仍显示上一成功范围，请重试。"), 1)) : s("", !0),
			e.state.loading && !e.state.data ? (t(), x("div", L, "正在读取每日账号与优惠统计…")) : e.state.data ? (t(), x(u, { key: 3 }, [Z.value.length ? (t(), x("div", R, [
				f("div", re, [f("div", null, [a[7] ||= f("h3", { id: "daily-combined-title" }, "每日账号数与优惠占比", -1), f("p", ie, [
					f("span", null, [a[6] ||= S("柱形：账号数", -1), Re.value.length ? (t(), x(u, { key: 0 }, [S("（按优惠拆分）")], 64)) : s("", !0)]),
					Q.value ? (t(), x("span", ae, "柱顶：账号数 / 优惠占比")) : (t(), x("span", oe, "柱顶：账号数")),
					Q.value ? (t(), x("span", se, "折线：优惠占比")) : s("", !0),
					Q.value ? (t(), x("span", z, "占比 = 有优惠 ÷ 总账号")) : s("", !0),
					ze.value > 0 ? (t(), x("span", ce, "仅显示有账号的日期")) : s("", !0)
				])]), Re.value.length || Q.value ? (t(), x("div", le, [(t(!0), x(u, null, i(Re.value, (e) => (t(), x("span", { key: e.key }, [f("i", { style: d({ background: e.color }) }, null, 4), S(_(e.label), 1)]))), 128)), Q.value ? (t(), x("span", B, [...a[8] ||= [f("i", { class: "is-line" }, null, -1), S("优惠占比", -1)]])) : s("", !0)])) : s("", !0)]),
				f("div", {
					class: b(["daily-combo-chart", { "has-share": Q.value }]),
					role: "group",
					"aria-label": "每日账号数与优惠占比组合图"
				}, [
					f("div", ue, [a[9] ||= f("span", null, "账号数", -1), f("div", V, [(t(!0), x(u, null, i(Pe.value, (e) => (t(), x("span", {
						key: e,
						"data-daily-axis-tick": ""
					}, _(O(e)), 1))), 128))])]),
					f("div", de, [f("div", {
						class: "daily-quantity-plot",
						style: d({
							gridTemplateColumns: `repeat(${Z.value.length},minmax(76px,1fr))`,
							minWidth: `${Z.value.length * 80}px`
						})
					}, [
						f("div", H, [(t(!0), x(u, null, i(Pe.value, (e) => (t(), x("i", { key: e }))), 128))]),
						Q.value ? (t(), x("div", fe, [(t(), x("svg", pe, [(t(!0), x(u, null, i(Le.value, (e, n) => (t(), x(u, { key: n }, [f("polyline", {
							class: "daily-share-line-halo",
							points: e,
							"vector-effect": "non-scaling-stroke"
						}, null, 8, U), f("polyline", {
							class: "daily-share-line",
							points: e,
							"vector-effect": "non-scaling-stroke"
						}, null, 8, me)], 64))), 128))])), (t(!0), x(u, null, i(Ie.value, (e) => (t(), x("i", {
							key: e.date,
							"data-daily-share-point": e.date,
							class: "daily-share-dot",
							style: d({
								left: `${e.left}%`,
								top: `${e.top}%`
							}),
							title: `${e.date} 有优惠 ${X(e.share)}`
						}, null, 12, W))), 128))])) : s("", !0),
						(t(!0), x(u, null, i(Z.value, (e, n) => (t(), x("button", {
							key: e.row.date,
							type: "button",
							class: b(["daily-bar-column", {
								selected: e.row.date === p.value,
								"is-empty": e.total === 0
							}]),
							"data-daily-bar": e.row.date,
							"aria-label": ke(e),
							title: ke(e),
							"aria-pressed": e.row.date === p.value,
							tabindex: e.row.date === p.value ? 0 : -1,
							onClick: (t) => Be(e.row.date),
							onFocus: (t) => Be(e.row.date),
							onKeydown: (e) => Ve(e, n)
						}, [
							f("span", he, [f("strong", ge, _(O(e.total)), 1), e.total === 0 ? (t(), x("em", _e, "无账号")) : e.share === null ? (t(), x("em", q, "待确认")) : (t(), x("em", K, _(X(e.share)), 1))]),
							f("span", ve, [e.segments.length ? (t(), x("span", {
								key: 0,
								class: "daily-stack",
								"data-daily-quantity": "",
								style: d({ height: `${Oe(e.total)}%` })
							}, [(t(!0), x(u, null, i(e.segments.filter((e) => e.count > 0), (e) => (t(), x("i", {
								key: e.key,
								"data-daily-segment": e.key,
								style: d({
									height: `${e.percent}%`,
									backgroundColor: e.color
								})
							}, null, 12, ye))), 128))], 4)) : (t(), x("span", {
								key: 1,
								class: "daily-stack daily-stack--neutral",
								"data-daily-quantity": "",
								"data-daily-neutral": "",
								style: d({ height: `${Oe(e.total)}%` })
							}, null, 4))]),
							f("span", be, _(e.row.date.slice(5)), 1)
						], 42, G))), 128))
					], 4)]),
					Q.value ? (t(), x("div", J, [a[10] ||= f("span", null, "优惠占比", -1), f("div", xe, [(t(), x(u, null, i(Fe, (e) => f("span", { key: e }, _(e) + "%", 1)), 64))])])) : s("", !0)
				], 2),
				Z.value.length > 3 ? (t(), x("p", Se, "左右滑动查看全部日期")) : s("", !0)
			])) : (t(), x("p", Ce, "所选日期暂无账号统计。")), $.value ? (t(), x("div", we, [a[11] ||= f("strong", null, "区间汇总", -1), $.value.values ? (t(), x("span", Te, "账号 " + _(O($.value.total)) + " · 有优惠 " + _(O($.value.values[0]?.count)) + "（" + _(X($.value.share)) + "） · 无优惠 " + _(O($.value.values[1]?.count)) + " · 待确认 " + _(O($.value.values[2]?.count)), 1)) : (t(), x("span", Y, "账号 " + _(O($.value.total)) + " · 优惠数据待查", 1))])) : s("", !0)], 64)) : s("", !0)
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
}, Ut = /*#__PURE__*/ v(/* @__PURE__ */ e({
	__name: "DashboardPage",
	props: {
		api: {},
		deps: {}
	},
	setup(e, { expose: n }) {
		let r = e, p = O(r.api, r.deps), { data: h, extract: g, caps: v, daily: C, dailyLoading: w, dailyError: ee, dailyUpdatedAt: T, dailyRequestedRange: E, dailyDisplayedRange: k, dailyScopeCurrent: A, loading: j, error: M, updatedAt: te } = p, N = y(!1);
		a(() => {
			N.value = !0;
		});
		let P = (e) => new Intl.NumberFormat("zh-CN").format(Number(e || 0)), F = (e) => Number(e || 0), I = (e, t) => {
			let n = F(t);
			return n > 0 ? Math.max(0, Math.min(100, Math.round(F(e) / n * 100))) : 0;
		}, ne = (e) => ({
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
		})[e] || e, L = m(() => h.value?.accounts || {}), R = m(() => h.value?.email?.supply || {}), re = m(() => (Array.isArray(R.value?.sources) ? R.value.sources : Array.isArray(h.value?.email?.sources) ? h.value.email.sources : []).filter((e) => e?.kind === "local_pool")), ie = m(() => re.value.filter((e) => F(e.total) > 0 || F(e.available) > 0)), ae = m(() => Math.max(0, re.value.length - ie.value.length)), oe = m(() => R.value?.status === "error" ? "读取失败" : F(R.value?.available)), se = m(() => R.value?.status === "error" ? "—" : P(oe.value)), z = m(() => F(R.value?.total)), ce = m(() => F(R.value?.used)), le = m(() => F(R.value?.failed) + F(R.value?.disabled)), B = m(() => R.value?.status === "error" ? "danger" : z.value > 0 && F(R.value?.available) === 0 ? "warn" : F(R.value?.available) > 0 ? "ok" : "idle"), ue = m(() => R.value?.status === "error" ? "读取失败" : z.value === 0 ? "未配置" : F(R.value?.available) === 0 ? "库存耗尽" : "库存正常"), V = m(() => h.value?.codex || {}), de = m(() => F(V.value.pending) > 0 ? "warn" : F(V.value.total) > 0 ? "ok" : "idle"), H = m(() => Object.entries(L.value?.plans || {}).map(([e, t]) => ({
			key: e,
			label: ne(e),
			count: F(t)
		})).sort((e, t) => t.count - e.count)), fe = m(() => Math.max(1, ...H.value.map((e) => e.count))), pe = m(() => H.value.reduce((e, t) => e + t.count, 0)), U = m(() => h.value?.jobs || {}), me = m(() => v.value?.features?.register?.enabled === !1), W = m(() => ({ ...U.value?.counts || {} })), G = m(() => ({ ...U.value?.today_counts || {} })), he = m(() => F(W.value.pending) + F(W.value.running) + F(W.value.stopping));
		m(() => F(G.value.success) + F(G.value.partial_success) + F(G.value.failed));
		let ge = m(() => [
			{
				key: "success",
				label: "成功",
				value: F(W.value.success),
				color: "#1f9d75"
			},
			{
				key: "partial_success",
				label: "部分成功",
				value: F(W.value.partial_success),
				color: "#d99a2b"
			},
			{
				key: "failed",
				label: "失败",
				value: F(W.value.failed),
				color: "#d9534f"
			},
			{
				key: "cancelled",
				label: "停止/取消",
				value: F(W.value.stopped) + F(W.value.cancelled),
				color: "#98a2b3"
			}
		].filter((e) => e.value > 0)), _e = m(() => he.value > 0 ? "active" : F(G.value.failed) > 0 ? "warn" : "idle"), K = m(() => h.value?.proxy || {}), q = m(() => Array.isArray(K.value.leases) ? K.value.leases.slice(0, 3) : []), ve = m(() => Math.max(0, F(K.value.active_leases) - q.value.length)), ye = m(() => v.value?.proxy?.registration?.enabled === !1), be = m(() => F(K.value.active_leases) > 0 ? "ok" : "idle"), J = m(() => g.value || {}), xe = m(() => F(J.value.processing) > 0 ? "active" : "idle"), Se = m(() => F(J.value.all) === 0 && F(J.value.today_extracted) === 0 && F(J.value.processing) === 0 && F(J.value.awaiting_payment) === 0), Ce = m(() => [
			{
				id: "email",
				label: "邮箱",
				value: se.value,
				badge: R.value?.status === "error" ? "读取失败" : F(R.value?.available) === 0 ? "库存耗尽" : `${se.value} 可用`,
				hint: F(R.value?.available) === 0 ? "库存耗尽" : `邮箱总量 ${P(z.value)}`,
				tone: B.value,
				tab: "outlook"
			},
			{
				id: "accounts",
				label: "账号",
				value: P(L.value.active),
				badge: `${P(L.value.active)} 活跃`,
				hint: `归档 ${P(L.value.archived)}`,
				tone: "ok",
				tab: "accounts"
			},
			{
				id: "codex",
				label: "Codex",
				value: P(V.value.total),
				badge: F(V.value.pending) > 0 ? `待导 ${P(V.value.pending)}` : `${P(V.value.total)} 凭证`,
				hint: `待导出 ${P(V.value.pending)}`,
				tone: de.value,
				tab: "codex"
			},
			{
				id: "plans",
				label: "套餐",
				value: P(H.value.length),
				badge: `${P(H.value.length)} 类`,
				hint: `${P(pe.value)} 个已归类`,
				tone: "ok",
				tab: "accounts"
			},
			{
				id: "extract",
				label: "提炼",
				value: P(J.value.today_extracted),
				badge: F(J.value.processing) > 0 ? `进行 ${P(J.value.processing)}` : `今日 ${P(J.value.today_extracted)}`,
				hint: "今日已提炼",
				tone: xe.value,
				tab: "extract-workbench"
			},
			{
				id: "proxy",
				label: "代理",
				value: P(K.value.active_leases),
				badge: F(K.value.active_leases) > 0 ? `${P(K.value.active_leases)} 出口` : D(K.value.platform),
				hint: D(K.value.platform),
				tone: be.value,
				tab: "proxy-traffic"
			},
			{
				id: "jobs",
				label: "任务",
				value: P(he.value),
				badge: he.value > 0 ? `运行 ${P(he.value)}` : F(G.value.failed) > 0 ? `异常 ${P(G.value.failed)}` : "空闲",
				hint: `累计 ${P(U.value.total)}`,
				tone: _e.value,
				tab: "tasks"
			}
		]), we = m(() => {
			let e = [];
			return R.value?.status === "error" ? e.push({
				tone: "danger",
				text: "邮箱池统计读取失败，暂时无法判断可用库存。",
				tab: "outlook",
				label: "检查邮箱池"
			}) : z.value > 0 && F(R.value?.available) === 0 && e.push({
				tone: "warning",
				text: `邮箱池已用完（已用 ${P(ce.value)} / 邮箱总量 ${P(z.value)}），新的注册任务取不到邮箱。`,
				tab: "outlook",
				label: "添加邮箱库存"
			}), e.slice(0, 2);
		}), Te = m(() => te.value ? `数据更新 ${new Date(te.value).toLocaleTimeString("zh-CN", { hour12: !1 })}` : j.value ? "正在读取…" : "尚未读取"), Y = (e) => r.deps.onNavigate?.(e), Ut = m(() => ({
			data: C.value,
			loading: w.value,
			error: ee.value,
			updatedAt: T.value,
			requestedRange: E.value,
			displayedRange: k.value,
			scopeCurrent: A.value,
			load: p.loadDaily
		}));
		return n({
			load: p.load,
			setVisible: p.setVisible,
			openCustomizer: () => {},
			closeCustomizer: () => {},
			resetLayout: () => {}
		}), (e, n) => (t(), x("div", { class: b(["ov-page", { "is-mounted": N.value }]) }, [
			f("div", Ee, [f("div", De, [f("span", Oe, [n[9] ||= f("i", { "aria-hidden": "true" }, null, -1), S(_(Te.value), 1)]), f("button", {
				type: "button",
				class: "ov-refresh ui-refresh-button",
				disabled: l(j),
				onClick: n[0] ||= (e) => l(p).load()
			}, [n[10] ||= f("svg", {
				viewBox: "0 0 24 24",
				"aria-hidden": "true"
			}, [f("path", { d: "M20 11a8 8 0 1 0-2.3 6.7" }), f("path", { d: "M20 4v7h-7" })], -1), S(" " + _(l(j) ? "刷新中" : "刷新"), 1)], 8, ke)])]),
			l(M) ? (t(), x("div", Ae, [f("div", null, [n[11] ||= f("strong", null, "总览加载失败", -1), f("span", null, _(l(M)), 1)]), f("button", {
				type: "button",
				onClick: n[1] ||= (e) => l(p).load()
			}, "重试")])) : s("", !0),
			we.value.length ? (t(), x("section", Z, [(t(!0), x(u, null, i(we.value, (e) => (t(), x("article", {
				key: e.text,
				class: b(["ov-alert", `is-${e.tone}`])
			}, [
				n[12] ||= f("svg", {
					viewBox: "0 0 24 24",
					"aria-hidden": "true"
				}, [
					f("path", { d: "M12 9v4" }),
					f("path", { d: "M12 17h.01" }),
					f("path", { d: "M10.3 3.9 1.8 18a2 2 0 0 0 1.7 3h17a2 2 0 0 0 1.7-3L13.7 3.9a2 2 0 0 0-3.4 0Z" })
				], -1),
				f("p", null, _(e.text), 1),
				f("button", {
					type: "button",
					onClick: (t) => Y(e.tab)
				}, _(e.label), 9, je)
			], 2))), 128))])) : s("", !0),
			!l(h) && l(j) ? (t(), x("section", Me, [...n[13] ||= [f("div", { class: "ov-skeleton-pulse" }, null, -1), f("div", { class: "ov-skeleton-grid" }, [
				f("i"),
				f("i"),
				f("i"),
				f("i")
			], -1)]])) : s("", !0),
			l(h) ? (t(), x("nav", Ne, [(t(!0), x(u, null, i(Ce.value, (e) => (t(), x("button", {
				key: e.id,
				type: "button",
				class: b(["ov-pulse-item", [`is-${e.tone}`, { "is-zero": e.value === "0" }]]),
				title: `${e.label} · ${e.hint}`,
				onClick: (t) => Y(e.tab)
			}, [f("span", Fe, [n[14] ||= f("i", { "aria-hidden": "true" }, null, -1), S(_(e.label), 1)]), f("span", Ie, [f("strong", null, _(e.badge), 1)])], 10, Pe))), 128))])) : s("", !0),
			o(X, { state: Ut.value }, null, 8, ["state"]),
			l(h) ? (t(), x("div", Le, [
				f("article", Re, [
					f("header", Q, [n[16] ||= c("<div class=\"ov-card-title\" data-v-d6627a67><span class=\"ov-icon\" data-v-d6627a67><svg viewBox=\"0 0 24 24\" aria-hidden=\"true\" data-v-d6627a67><rect x=\"3\" y=\"5\" width=\"18\" height=\"14\" rx=\"2\" data-v-d6627a67></rect><path d=\"m3 7 9 6 9-6\" data-v-d6627a67></path></svg></span><div data-v-d6627a67><h3 data-v-d6627a67>邮箱池</h3><p data-v-d6627a67>本地库存与来源</p></div></div>", 1), f("button", {
						type: "button",
						class: "ov-link",
						"data-overview-action": "email",
						onClick: n[2] ||= (e) => Y("outlook")
					}, [...n[15] ||= [S("管理", -1), f("svg", {
						viewBox: "0 0 24 24",
						"aria-hidden": "true"
					}, [f("path", { d: "m9 6 6 6-6 6" })], -1)]])]),
					f("div", ze, [
						f("strong", { class: b({ "is-danger": B.value === "warn" }) }, _(se.value), 3),
						n[17] ||= f("span", null, "可用", -1),
						B.value === "ok" ? s("", !0) : (t(), x("em", {
							key: 0,
							class: b(["ov-chip", `is-${B.value}`])
						}, _(ue.value), 3))
					]),
					f("div", $, [
						f("div", null, [n[18] ||= f("span", null, "邮箱总量", -1), f("strong", null, _(P(z.value)), 1)]),
						f("div", null, [n[19] ||= f("span", null, "已使用", -1), f("strong", null, _(P(ce.value)), 1)]),
						f("div", null, [n[20] ||= f("span", null, "停用 / 失败", -1), f("strong", null, _(P(le.value)), 1)])
					]),
					ie.value.length ? (t(), x("ul", Be, [(t(!0), x(u, null, i(ie.value, (e) => (t(), x("li", { key: e.source }, [f("div", Ve, [f("span", null, _(e.label), 1), f("small", null, _(F(e.available) === 0 ? "已用尽" : `可用 ${P(e.available)}`) + " / " + _(P(e.total)), 1)]), f("div", { class: b(["ov-bar", { "is-spent": F(e.available) === 0 && F(e.total) > 0 }]) }, [f("i", { style: d({ width: I(e.available, e.total) + "%" }) }, null, 4)], 2)]))), 128))])) : (t(), x("p", He, "还没有可统计的邮箱库存。")),
					ae.value ? (t(), x("p", Ue, "另有 " + _(ae.value) + " 个来源暂无库存 · 仅统计本地库存", 1)) : (t(), x("p", We, "仅统计本地库存，用完后需手动导入"))
				]),
				f("article", Ge, [
					f("header", Ke, [n[22] ||= c("<div class=\"ov-card-title\" data-v-d6627a67><span class=\"ov-icon\" data-v-d6627a67><svg viewBox=\"0 0 24 24\" aria-hidden=\"true\" data-v-d6627a67><path d=\"M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2\" data-v-d6627a67></path><circle cx=\"9\" cy=\"7\" r=\"4\" data-v-d6627a67></circle><path d=\"M22 21v-2a4 4 0 0 0-3-3.9\" data-v-d6627a67></path></svg></span><div data-v-d6627a67><h3 data-v-d6627a67>账号</h3><p data-v-d6627a67>账号资产</p></div></div>", 1), f("button", {
						type: "button",
						class: "ov-link",
						"data-overview-action": "accounts",
						onClick: n[3] ||= (e) => Y("accounts")
					}, [...n[21] ||= [S("管理", -1), f("svg", {
						viewBox: "0 0 24 24",
						"aria-hidden": "true"
					}, [f("path", { d: "m9 6 6 6-6 6" })], -1)]])]),
					f("div", qe, [f("strong", null, _(P(L.value.active)), 1), n[23] ||= f("span", null, "活跃账号", -1)]),
					f("div", Je, [f("i", {
						class: "is-active",
						style: d({ width: I(L.value.active, L.value.total) + "%" })
					}, null, 4), f("i", {
						class: "is-idle",
						style: d({ width: I(L.value.archived, L.value.total) + "%" })
					}, null, 4)]),
					f("div", Ye, [f("span", null, [n[24] ||= f("i", { style: { background: "#5b5ce2" } }, null, -1), S("活跃 " + _(P(L.value.active)), 1)]), f("span", null, [n[25] ||= f("i", { style: { background: "#d7dbe5" } }, null, -1), S("归档 " + _(P(L.value.archived)), 1)])]),
					f("div", Xe, [f("div", null, [n[26] ||= f("span", null, "账号总数", -1), f("strong", null, _(P(L.value.total)), 1)]), f("div", null, [n[27] ||= f("span", null, "Codex 就绪", -1), f("strong", null, _(P(L.value.codex_ready)), 1)])]),
					f("div", Ze, [
						n[28] ||= f("span", null, "Codex 就绪率", -1),
						f("div", Qe, [f("i", { style: d({ width: I(L.value.codex_ready, L.value.active) + "%" }) }, null, 4)]),
						f("strong", null, _(I(L.value.codex_ready, L.value.active)) + "%", 1)
					])
				]),
				f("article", $e, [
					f("header", et, [n[30] ||= c("<div class=\"ov-card-title\" data-v-d6627a67><span class=\"ov-icon\" data-v-d6627a67><svg viewBox=\"0 0 24 24\" aria-hidden=\"true\" data-v-d6627a67><rect x=\"3\" y=\"11\" width=\"18\" height=\"10\" rx=\"2\" data-v-d6627a67></rect><path d=\"M7 11V7a5 5 0 0 1 10 0v4\" data-v-d6627a67></path></svg></span><div data-v-d6627a67><h3 data-v-d6627a67>Codex</h3><p data-v-d6627a67>授权凭证</p></div></div>", 1), f("button", {
						type: "button",
						class: "ov-link",
						"data-overview-action": "codex",
						onClick: n[4] ||= (e) => Y("codex")
					}, [...n[29] ||= [S("查看", -1), f("svg", {
						viewBox: "0 0 24 24",
						"aria-hidden": "true"
					}, [f("path", { d: "m9 6 6 6-6 6" })], -1)]])]),
					f("div", tt, [
						f("strong", null, _(P(V.value.total)), 1),
						n[31] ||= f("span", null, "已导出凭证", -1),
						de.value === "warn" ? (t(), x("em", nt, "待导出")) : s("", !0)
					]),
					f("div", rt, [n[32] ||= f("span", null, "导出进度", -1), f("small", null, _(P(V.value.exported)) + " / " + _(P(V.value.total)), 1)]),
					f("div", it, [f("i", { style: d({ width: I(V.value.exported, V.value.total) + "%" }) }, null, 4)]),
					f("div", at, [
						f("div", null, [n[33] ||= f("span", null, "已导出", -1), f("strong", null, _(P(V.value.exported)), 1)]),
						f("div", null, [n[34] ||= f("span", null, "待导出", -1), f("strong", null, _(P(V.value.pending)), 1)]),
						f("div", null, [n[35] ||= f("span", null, "账号就绪", -1), f("strong", null, _(P(L.value.codex_ready)), 1)])
					]),
					f("p", ot, "账号 Codex 就绪 " + _(P(L.value.codex_ready)) + " · 覆盖 " + _(I(L.value.codex_ready, L.value.active)) + "% 活跃账号", 1)
				]),
				f("article", st, [
					f("header", ct, [n[37] ||= c("<div class=\"ov-card-title\" data-v-d6627a67><span class=\"ov-icon\" data-v-d6627a67><svg viewBox=\"0 0 24 24\" aria-hidden=\"true\" data-v-d6627a67><path d=\"m12 3 1.9 5.1L19 10l-5.1 1.9L12 17l-1.9-5.1L5 10l5.1-1.9L12 3Z\" data-v-d6627a67></path><path d=\"M19 15.5 20 18l2.5 1-2.5 1L19 22l-1-2-2.5-1 2.5-1 1-2.5Z\" data-v-d6627a67></path></svg></span><div data-v-d6627a67><h3 data-v-d6627a67>提炼</h3><p data-v-d6627a67>提链工作台</p></div></div>", 1), f("button", {
						type: "button",
						class: "ov-link",
						"data-overview-action": "extract",
						onClick: n[5] ||= (e) => Y("extract-workbench")
					}, [...n[36] ||= [S("工作台", -1), f("svg", {
						viewBox: "0 0 24 24",
						"aria-hidden": "true"
					}, [f("path", { d: "m9 6 6 6-6 6" })], -1)]])]),
					f("div", lt, [
						f("strong", null, _(P(J.value.today_extracted)), 1),
						n[38] ||= f("span", null, "今日已提炼", -1),
						f("em", { class: b(["ov-chip", `is-${xe.value}`]) }, _(xe.value === "idle" ? "空闲" : "处理中"), 3)
					]),
					Se.value ? s("", !0) : (t(), x("div", ut, [
						f("div", null, [n[39] ||= f("span", null, "Plus 已确认", -1), f("strong", null, _(P(J.value.today_plus_confirmed)), 1)]),
						f("div", null, [n[40] ||= f("span", null, "处理中", -1), f("strong", null, _(P(J.value.processing)), 1)]),
						f("div", null, [n[41] ||= f("span", null, "待支付", -1), f("strong", null, _(P(J.value.awaiting_payment)), 1)])
					])),
					Se.value ? (t(), x("p", dt, "今日还没有提炼任务，进入工作台即可发起。")) : s("", !0),
					f("p", ft, _(Se.value ? "提链工作台空闲" : `累计 ${P(J.value.all)} 个提炼任务`), 1)
				]),
				f("article", pt, [f("header", mt, [n[43] ||= c("<div class=\"ov-card-title\" data-v-d6627a67><span class=\"ov-icon\" data-v-d6627a67><svg viewBox=\"0 0 24 24\" aria-hidden=\"true\" data-v-d6627a67><path d=\"M12 2 2 7l10 5 10-5-10-5Z\" data-v-d6627a67></path><path d=\"m2 12 10 5 10-5\" data-v-d6627a67></path><path d=\"m2 17 10 5 10-5\" data-v-d6627a67></path></svg></span><div data-v-d6627a67><h3 data-v-d6627a67>套餐</h3><p data-v-d6627a67>账号套餐分布</p></div></div>", 1), f("button", {
					type: "button",
					class: "ov-link",
					"data-overview-action": "plans",
					onClick: n[6] ||= (e) => Y("accounts")
				}, [...n[42] ||= [S("账号", -1), f("svg", {
					viewBox: "0 0 24 24",
					"aria-hidden": "true"
				}, [f("path", { d: "m9 6 6 6-6 6" })], -1)]])]), H.value.length ? (t(), x(u, { key: 0 }, [f("div", ht, [f("strong", null, _(P(H.value.length)), 1), f("span", null, "种套餐 · " + _(P(pe.value)) + " 个账号", 1)]), f("ul", gt, [(t(!0), x(u, null, i(H.value, (e) => (t(), x("li", { key: e.key }, [f("div", _t, [f("span", null, _(e.label), 1), f("small", null, _(P(e.count)) + " · " + _(I(e.count, pe.value)) + "%", 1)]), f("div", vt, [f("i", { style: d({ width: Math.max(4, Math.round(e.count / fe.value * 100)) + "%" }) }, null, 4)])]))), 128))])], 64)) : (t(), x("p", yt, "还没有可用的套餐数据。"))]),
				f("article", bt, [
					f("header", xt, [n[45] ||= c("<div class=\"ov-card-title\" data-v-d6627a67><span class=\"ov-icon\" data-v-d6627a67><svg viewBox=\"0 0 24 24\" aria-hidden=\"true\" data-v-d6627a67><circle cx=\"12\" cy=\"12\" r=\"9\" data-v-d6627a67></circle><path d=\"M3 12h18\" data-v-d6627a67></path><path d=\"M12 3c2.4 2.5 3.7 5.5 3.7 9s-1.3 6.5-3.7 9c-2.4-2.5-3.7-5.5-3.7-9S9.6 5.5 12 3Z\" data-v-d6627a67></path></svg></span><div data-v-d6627a67><h3 data-v-d6627a67>代理</h3><p data-v-d6627a67>网络出口</p></div></div>", 1), f("button", {
						type: "button",
						class: "ov-link",
						"data-overview-action": "proxy",
						onClick: n[7] ||= (e) => Y("proxy-traffic")
					}, [...n[44] ||= [S("查看", -1), f("svg", {
						viewBox: "0 0 24 24",
						"aria-hidden": "true"
					}, [f("path", { d: "m9 6 6 6-6 6" })], -1)]])]),
					f("div", St, [
						f("strong", null, _(P(K.value.active_leases)), 1),
						n[46] ||= f("span", null, "活跃出口", -1),
						f("em", Ct, _(l(D)(K.value.platform)), 1)
					]),
					q.value.length ? (t(), x("ul", wt, [(t(!0), x(u, null, i(q.value, (e, r) => (t(), x("li", { key: r }, [
						n[47] ||= f("i", { "aria-hidden": "true" }, null, -1),
						f("span", null, _(e.endpoint || e.exit_ip || "活跃出口"), 1),
						f("small", null, _(e.region || e.provider || ""), 1)
					]))), 128))])) : (t(), x("p", Tt, _(ye.value ? "注册代理未启用，当前没有活跃租约。" : `当前没有活跃的代理租约，新任务会走 ${l(D)(K.value.platform)}。`), 1)),
					q.value.length ? (t(), x("p", Et, [S(_(ye.value ? "注册代理未启用，已有租约仍保留" : `代理平台 ${l(D)(K.value.platform)}`), 1), ve.value ? (t(), x(u, { key: 0 }, [S(" · 另有 " + _(ve.value) + " 个活跃出口", 1)], 64)) : s("", !0)])) : s("", !0)
				]),
				f("article", Dt, [
					f("header", Ot, [n[49] ||= c("<div class=\"ov-card-title\" data-v-d6627a67><span class=\"ov-icon\" data-v-d6627a67><svg viewBox=\"0 0 24 24\" aria-hidden=\"true\" data-v-d6627a67><path d=\"M9 5h11\" data-v-d6627a67></path><path d=\"M9 12h11\" data-v-d6627a67></path><path d=\"M9 19h11\" data-v-d6627a67></path><circle cx=\"4\" cy=\"5\" r=\"1\" data-v-d6627a67></circle><circle cx=\"4\" cy=\"12\" r=\"1\" data-v-d6627a67></circle><circle cx=\"4\" cy=\"19\" r=\"1\" data-v-d6627a67></circle></svg></span><div data-v-d6627a67><h3 data-v-d6627a67>任务</h3><p data-v-d6627a67>注册流水线与队列</p></div></div>", 1), f("button", {
						type: "button",
						class: "ov-link",
						"data-overview-action": "jobs",
						onClick: n[8] ||= (e) => Y("tasks")
					}, [...n[48] ||= [S("任务中心", -1), f("svg", {
						viewBox: "0 0 24 24",
						"aria-hidden": "true"
					}, [f("path", { d: "m9 6 6 6-6 6" })], -1)]])]),
					f("div", kt, [
						f("section", At, [n[53] ||= f("h4", null, "当前队列", -1), f("div", jt, [
							f("div", null, [n[50] ||= f("span", null, "运行中", -1), f("strong", null, _(P(W.value.running)), 1)]),
							f("div", null, [n[51] ||= f("span", null, "待处理", -1), f("strong", null, _(P(W.value.pending)), 1)]),
							f("div", null, [n[52] ||= f("span", null, "停止中", -1), f("strong", null, _(P(W.value.stopping)), 1)])
						])]),
						f("section", Mt, [f("h4", null, [n[54] ||= S("今日结果 ", -1), f("small", null, _(U.value.today), 1)]), f("div", Nt, [
							f("div", null, [n[55] ||= f("span", null, "成功", -1), f("strong", Pt, _(P(G.value.success)), 1)]),
							f("div", null, [n[56] ||= f("span", null, "部分成功", -1), f("strong", Ft, _(P(G.value.partial_success)), 1)]),
							f("div", null, [n[57] ||= f("span", null, "失败", -1), f("strong", It, _(P(G.value.failed)), 1)])
						])]),
						f("section", Lt, [
							f("h4", null, [n[58] ||= S("累计结果 ", -1), f("small", null, _(P(U.value.total)) + " 个任务", 1)]),
							ge.value.length ? (t(), x("div", Rt, [(t(!0), x(u, null, i(ge.value, (e) => (t(), x("i", {
								key: e.key,
								style: d({
									width: e.value / Math.max(1, U.value.total) * 100 + "%",
									background: e.color
								})
							}, null, 4))), 128))])) : (t(), x("div", zt)),
							f("div", Bt, [(t(!0), x(u, null, i(ge.value, (e) => (t(), x("span", { key: e.key }, [f("i", { style: d({ background: e.color }) }, null, 4), S(_(e.label) + " " + _(P(e.value)), 1)]))), 128)), ge.value.length ? s("", !0) : (t(), x("span", Vt, "暂无累计结果"))])
						])
					]),
					me.value ? (t(), x("p", Ht, "注册功能未启用，历史任务仍可查看。")) : s("", !0)
				])
			])) : s("", !0)
		], 2));
	}
}), [["__scopeId", "data-v-d6627a67"]]);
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
	let n = h(Ut, {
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
