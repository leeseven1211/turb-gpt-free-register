import { C as e, F as t, H as n, K as r, L as i, M as a, S as o, _ as s, b as c, d as l, dt as u, h as d, j as f, lt as p, m, mt as h, n as g, o as _, pt as v, t as y, tt as b, v as x, x as S } from "./_plugin-vue_export-helper-DEroNXrJ.js";
import { r as C, t as w } from "./client-B5R_MNgP.js";
// src/features/dashboard/useDashboard.ts
var ee = 2e4, T = (e) => Number(e || 0);
function te(e) {
	return !e || typeof e != "object" || e.ok !== !0 ? null : {
		today_extracted: T(e.today_extracted),
		today_plus_confirmed: T(e.today_plus_confirmed),
		awaiting_payment: T(e.awaiting_payment),
		processing: T(e.processing),
		all: T(e.all),
		providers: Array.isArray(e.providers) ? e.providers.filter((e) => e && typeof e == "object") : []
	};
}
function E(e) {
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
function D(e, t = {}) {
	let r = b(null), i = b(null), o = b({}), s = b(null), c = b(!1), l = b(""), u = b(null), d = b({ recentDataDays: 3 }), p = b(null), h = b(""), g = b(!1), _ = b(""), v = b(null), y = b(!!t.visible), x = b(!1), S, C, w, T, E, D = "", O = !1, k = !1, A = 0, j = 0, M = { recentDataDays: 3 }, N = (e) => e.recentDataDays === void 0 ? JSON.stringify([
		"custom",
		e.from || "",
		e.to || ""
	]) : JSON.stringify(["recent", e.recentDataDays]);
	function P(t) {
		if (k || !y.value || document.hidden || !e.registrationDaily) return Promise.resolve();
		let n = t === void 0 ? M : { ...t }, r = N(n);
		if (E && D === r) return E;
		M = n, d.value = n;
		let i = ++j;
		w?.abort(), w = new AbortController(), c.value = !0, l.value = "";
		let a = w.signal, o = (async () => {
			try {
				let t = await e.registrationDaily?.(n, a);
				if (i !== j || !y.value || document.hidden) return;
				if (!t || t.ok === !1) throw Error(t?.message || "每日注册统计读取失败");
				s.value = t, p.value = {
					from: typeof t.date_from == "string" ? t.date_from : void 0,
					to: typeof t.date_to == "string" ? t.date_to : void 0,
					...n.recentDataDays === void 0 ? {} : { recentDataDays: n.recentDataDays }
				}, h.value = r, u.value = typeof t.updated_at == "string" ? t.updated_at : (/* @__PURE__ */ new Date()).toISOString();
			} catch (e) {
				i === j && !String(e?.name || "").includes("Abort") && (l.value = e?.message || "每日注册统计读取失败");
			} finally {
				i === j && (c.value = !1, E = void 0);
			}
		})();
		return E = o, D = r, o;
	}
	function F(e) {
		k || y.value === !!e || (y.value = !!e, A++, j++, C?.abort(), w?.abort(), T = void 0, E = void 0, O = !1, y.value ? (I(), L(!0)) : (S && window.clearInterval(S), S = void 0, g.value = !1, c.value = !1, D = ""));
	}
	function I() {
		S && window.clearInterval(S), S = window.setInterval(() => void L(!0), ee);
	}
	function L(n = !1) {
		if (k || !y.value || document.hidden) return Promise.resolve();
		let a = n && x.value;
		if (T) return !a && O && (g.value = !0), T;
		P();
		let s = ++A;
		C?.abort(), C = new AbortController(), O = !0, a || (g.value = !0), n || (_.value = "");
		let c = C.signal, l = () => s === A && y.value && !document.hidden, u = (async () => {
			try {
				let n = await e.dashboard(c);
				if (!l()) return;
				r.value = n, x.value = !0, _.value = "", v.value = Date.now(), t.onReady?.();
			} catch (e) {
				l() && !String(e?.name || "").includes("Abort") && (_.value = e?.message || "总览加载失败");
			} finally {
				s === A && (O = !1, g.value = !1);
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
				l() && (i.value = te(t));
			} catch {
				l() && (i.value = null);
			}
		})(), p = Promise.allSettled([
			u,
			d,
			f
		]).then(() => {
			s === A && (T = void 0);
		});
		return T = p, p;
	}
	let R = () => {
		!document.hidden && y.value ? L(!0) : (A++, j++, C?.abort(), w?.abort(), T = void 0, E = void 0, D = "", O = !1, g.value = !1, c.value = !1);
	};
	a(() => {
		document.addEventListener("visibilitychange", R), y.value && (I(), L());
	}), f(() => {
		k = !0, y.value = !1, A++, j++, T = void 0, E = void 0, D = "", O = !1, g.value = !1, c.value = !1, document.removeEventListener("visibilitychange", R), C?.abort(), w?.abort(), S && window.clearInterval(S), S = void 0;
	}), n(() => t.visible, (e) => F(!!e));
	let z = m(() => !!r.value);
	return {
		data: r,
		extract: i,
		caps: o,
		daily: s,
		dailyLoading: c,
		dailyError: l,
		dailyUpdatedAt: u,
		dailyRequestedRange: d,
		dailyDisplayedRange: p,
		dailyScopeCurrent: m(() => !s.value || !d.value || N(d.value) === h.value),
		loading: g,
		error: _,
		updatedAt: v,
		visible: y,
		hasData: z,
		load: L,
		loadDaily: P,
		setVisible: F
	};
}
// src/features/dashboard/DailyRegistrationStats.vue?vue&type=script&setup=true&lang.ts
var O = {
	class: "daily-stats",
	"aria-labelledby": "daily-registration-title"
}, k = { class: "daily-stats-head" }, A = { class: "daily-stats-meta" }, j = { "data-daily-range": "" }, M = {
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
}, I = ["disabled"], L = {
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
}, V = { key: 0 }, le = {
	class: "daily-chart-axis daily-chart-axis--left",
	"data-daily-axis": ""
}, H = { "aria-hidden": "true" }, ue = { class: "daily-chart-scroll" }, U = {
	class: "daily-chart-grid",
	"aria-hidden": "true"
}, de = {
	key: 0,
	class: "daily-share-overlay",
	"aria-hidden": "true"
}, fe = {
	viewBox: "0 0 100 100",
	preserveAspectRatio: "none"
}, W = ["points"], pe = ["points"], G = ["data-daily-share-point", "title"], K = [
	"data-daily-bar",
	"aria-label",
	"title",
	"aria-pressed",
	"tabindex",
	"onClick",
	"onFocus",
	"onKeydown"
], me = { class: "daily-bar-head" }, he = { "data-daily-account-total": "" }, ge = {
	key: 0,
	class: "is-empty"
}, q = {
	key: 1,
	"data-daily-share-label": ""
}, _e = {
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
}, Te = { key: 0 }, Y = { key: 1 }, X = /*#__PURE__*/ y(/* @__PURE__ */ e({
	__name: "DailyRegistrationStats",
	props: { state: {} },
	setup(e) {
		let a = e, o = b(a.state.requestedRange ? a.state.requestedRange.recentDataDays === void 0 ? "custom" : String(a.state.requestedRange.recentDataDays) : a.state.data?.recent_data_days ? String(a.state.data.recent_data_days) : "3"), c = b(""), f = b(""), p = b(""), g = m(() => Array.isArray(a.state.data?.rows) ? a.state.data.rows : []), y = m(() => ({
			from: a.state.data?.date_from || g.value[0]?.date || "",
			to: a.state.data?.date_to || g.value[g.value.length - 1]?.date || ""
		})), C = m(() => {
			if (!y.value.from || !y.value.to) return a.state.data ? "暂无有账号数据的日期" : "日期范围待返回";
			let e = `${y.value.from} 至 ${y.value.to}`;
			return a.state.data?.recent_data_days ? `${e} · 实际 ${a.state.data.data_day_count ?? Z.value.length} 个有数据日` : e;
		}), w = m(() => a.state.data?.cohort_basis_label || "按账号首次入库日期统计"), ee = m(() => a.state.updatedAt ? `更新于 ${new Date(a.state.updatedAt).toLocaleString("zh-CN", {
			month: "2-digit",
			day: "2-digit",
			hour: "2-digit",
			minute: "2-digit",
			hour12: !1,
			timeZone: "Asia/Shanghai"
		})}` : a.state.loading ? "正在读取…" : "尚未读取"), T = m(() => a.state.error && a.state.data ? `${a.state.error}，当前仍显示上次成功的统计。` : a.state.error), te = [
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
		function E(e) {
			if (e == null) return null;
			let t = Number(e);
			return Number.isFinite(t) ? t : null;
		}
		function D(e) {
			let t = E(e);
			return t === null ? "—" : new Intl.NumberFormat("zh-CN").format(t);
		}
		function X(e) {
			return e === null ? "—" : e > 0 && e < .01 ? "<0.01%" : `${new Intl.NumberFormat("zh-CN", { maximumFractionDigits: 2 }).format(e)}%`;
		}
		function Ee(e, t) {
			if (!e || typeof e != "object" || t === null || t < 0) return null;
			let n = e, r = te.map((e) => E(n[e.key]));
			return r.some((e) => e === null || e < 0) || r.reduce((e, t) => e + (t ?? 0), 0) !== t ? null : te.map((e, t) => ({
				...e,
				count: r[t]
			}));
		}
		function De(e) {
			return Ee(e.promotion_presence, E(e.accounts_total));
		}
		function Oe(e) {
			return Math.max(0, Math.min(100, (e ?? 0) / Ne.value * 100));
		}
		function ke(e) {
			let t = [`${e.row.date}，账号总数 ${D(e.total)}`];
			return e.segments.length ? (t.push(...e.segments.map((e) => `${e.label} ${D(e.count)} 个，占比 ${X(e.percent)}`)), t.push(`优惠占比 ${X(e.share)}`)) : t.push("优惠数据待查"), t.push("点击选择日期"), t.join("，");
		}
		function Ae(e) {
			let t = E(e.accounts_total);
			return t !== null && t > 0;
		}
		let Z = m(() => g.value.filter(Ae).map((e, t) => {
			let n = E(e.accounts_total), r = De(e), i = r && n !== null && n > 0 ? r.map((e) => ({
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
			return te.filter((t) => (e.get(t.key) || 0) > 0);
		}), Q = m(() => Ie.value.length > 0), ze = m(() => g.value.length - Z.value.length), $ = m(() => {
			let e = a.state.data?.summary;
			if (!e) return null;
			let t = E(e.accounts_total), n = Ee(e.promotion_presence, t), r = n?.find((e) => e.key === "eligible")?.count ?? null;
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
		function He(e) {
			o.value = e, a.state.load({ recentDataDays: Number(e) });
		}
		function Ue() {
			o.value = "custom", c.value = a.state.displayedRange?.from || y.value.from, f.value = a.state.displayedRange?.to || y.value.to;
		}
		function We() {
			o.value === "custom" && c.value && f.value && c.value <= f.value && a.state.load({
				from: c.value,
				to: f.value
			});
		}
		return n(() => a.state.requestedRange, (e) => {
			e && (o.value = e.recentDataDays === void 0 ? "custom" : String(e.recentDataDays));
		}), n(Z, (e) => {
			e.some((e) => e.row.date === p.value) || (p.value = e[0]?.row.date || "");
		}, { immediate: !0 }), (n, a) => (t(), x("section", O, [
			d("header", k, [d("div", null, [a[3] ||= d("h2", { id: "daily-registration-title" }, "每日账号注册与优惠", -1), d("p", null, "北京时间 · " + h(w.value) + " · 包含归档账号", 1)]), d("div", A, [d("span", j, h(C.value), 1), d("span", null, h(ee.value), 1)])]),
			d("div", M, [
				(t(), x(l, null, i([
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
					onClick: (t) => He(e)
				}, "最近 " + h(e) + " 个有数据日", 11, N)), 64)),
				d("button", {
					type: "button",
					"data-daily-range-custom": "",
					class: u({ active: o.value === "custom" }),
					"aria-pressed": o.value === "custom",
					onClick: Ue
				}, "自定义", 10, P),
				o.value === "custom" ? (t(), x(l, { key: 0 }, [d("label", null, [a[4] ||= S("开始日期", -1), r(d("input", {
					"onUpdate:modelValue": a[0] ||= (e) => c.value = e,
					"aria-label": "开始日期",
					type: "date",
					onChange: We
				}, null, 544), [[_, c.value]])]), d("label", null, [a[5] ||= S("结束日期", -1), r(d("input", {
					"onUpdate:modelValue": a[1] ||= (e) => f.value = e,
					"aria-label": "结束日期",
					type: "date",
					onChange: We
				}, null, 544), [[_, f.value]])])], 64)) : s("", !0)
			]),
			e.state.error ? (t(), x("div", F, [d("span", null, h(T.value), 1), d("button", {
				type: "button",
				"data-daily-retry": "",
				disabled: e.state.loading,
				onClick: a[2] ||= (t) => e.state.load()
			}, "重试", 8, I)])) : s("", !0),
			e.state.data && !e.state.scopeCurrent ? (t(), x("div", L, h(e.state.loading ? "正在读取新日期范围，当前仍显示上一成功范围。" : "新日期范围读取失败，当前仍显示上一成功范围，请重试。"), 1)) : s("", !0),
			e.state.loading && !e.state.data ? (t(), x("div", R, "正在读取每日账号与优惠统计…")) : e.state.data ? (t(), x(l, { key: 3 }, [Z.value.length ? (t(), x("div", z, [
				d("div", ne, [d("div", null, [a[7] ||= d("h3", { id: "daily-combined-title" }, "每日账号数与优惠占比", -1), d("p", re, [
					d("span", null, [a[6] ||= S("柱形：账号数", -1), Re.value.length ? (t(), x(l, { key: 0 }, [S("（按优惠拆分）")], 64)) : s("", !0)]),
					Q.value ? (t(), x("span", ie, "柱顶：账号数 / 优惠占比")) : (t(), x("span", ae, "柱顶：账号数")),
					Q.value ? (t(), x("span", oe, "折线：优惠占比")) : s("", !0),
					Q.value ? (t(), x("span", B, "占比 = 有优惠 ÷ 总账号")) : s("", !0),
					ze.value > 0 ? (t(), x("span", se, "仅显示有账号的日期")) : s("", !0)
				])]), Re.value.length || Q.value ? (t(), x("div", ce, [(t(!0), x(l, null, i(Re.value, (e) => (t(), x("span", { key: e.key }, [d("i", { style: v({ background: e.color }) }, null, 4), S(h(e.label), 1)]))), 128)), Q.value ? (t(), x("span", V, [...a[8] ||= [d("i", { class: "is-line" }, null, -1), S("优惠占比", -1)]])) : s("", !0)])) : s("", !0)]),
				d("div", {
					class: u(["daily-combo-chart", { "has-share": Q.value }]),
					role: "group",
					"aria-label": "每日账号数与优惠占比组合图"
				}, [
					d("div", le, [a[9] ||= d("span", null, "账号数", -1), d("div", H, [(t(!0), x(l, null, i(Pe.value, (e) => (t(), x("span", {
						key: e,
						"data-daily-axis-tick": ""
					}, h(D(e)), 1))), 128))])]),
					d("div", ue, [d("div", {
						class: "daily-quantity-plot",
						style: v({
							gridTemplateColumns: `repeat(${Z.value.length},minmax(76px,1fr))`,
							minWidth: `${Z.value.length * 80}px`
						})
					}, [
						d("div", U, [(t(!0), x(l, null, i(Pe.value, (e) => (t(), x("i", { key: e }))), 128))]),
						Q.value ? (t(), x("div", de, [(t(), x("svg", fe, [(t(!0), x(l, null, i(Le.value, (e, n) => (t(), x(l, { key: n }, [d("polyline", {
							class: "daily-share-line-halo",
							points: e,
							"vector-effect": "non-scaling-stroke"
						}, null, 8, W), d("polyline", {
							class: "daily-share-line",
							points: e,
							"vector-effect": "non-scaling-stroke"
						}, null, 8, pe)], 64))), 128))])), (t(!0), x(l, null, i(Ie.value, (e) => (t(), x("i", {
							key: e.date,
							"data-daily-share-point": e.date,
							class: "daily-share-dot",
							style: v({
								left: `${e.left}%`,
								top: `${e.top}%`
							}),
							title: `${e.date} 有优惠 ${X(e.share)}`
						}, null, 12, G))), 128))])) : s("", !0),
						(t(!0), x(l, null, i(Z.value, (e, n) => (t(), x("button", {
							key: e.row.date,
							type: "button",
							class: u(["daily-bar-column", {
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
							d("span", me, [d("strong", he, h(D(e.total)), 1), e.total === 0 ? (t(), x("em", ge, "无账号")) : e.share === null ? (t(), x("em", _e, "待确认")) : (t(), x("em", q, h(X(e.share)), 1))]),
							d("span", ve, [e.segments.length ? (t(), x("span", {
								key: 0,
								class: "daily-stack",
								"data-daily-quantity": "",
								style: v({ height: `${Oe(e.total)}%` })
							}, [(t(!0), x(l, null, i(e.segments.filter((e) => e.count > 0), (e) => (t(), x("i", {
								key: e.key,
								"data-daily-segment": e.key,
								style: v({
									height: `${e.percent}%`,
									backgroundColor: e.color
								})
							}, null, 12, ye))), 128))], 4)) : (t(), x("span", {
								key: 1,
								class: "daily-stack daily-stack--neutral",
								"data-daily-quantity": "",
								"data-daily-neutral": "",
								style: v({ height: `${Oe(e.total)}%` })
							}, null, 4))]),
							d("span", be, h(e.row.date.slice(5)), 1)
						], 42, K))), 128))
					], 4)]),
					Q.value ? (t(), x("div", J, [a[10] ||= d("span", null, "优惠占比", -1), d("div", xe, [(t(), x(l, null, i(Fe, (e) => d("span", { key: e }, h(e) + "%", 1)), 64))])])) : s("", !0)
				], 2),
				Z.value.length > 3 ? (t(), x("p", Se, "左右滑动查看全部日期")) : s("", !0)
			])) : (t(), x("p", Ce, "所选日期暂无账号统计。")), $.value ? (t(), x("div", we, [a[11] ||= d("strong", null, "区间汇总", -1), $.value.values ? (t(), x("span", Te, "账号 " + h(D($.value.total)) + " · 有优惠 " + h(D($.value.values[0]?.count)) + "（" + h(X($.value.share)) + "） · 无优惠 " + h(D($.value.values[1]?.count)) + " · 待确认 " + h(D($.value.values[2]?.count)), 1)) : (t(), x("span", Y, "账号 " + h(D($.value.total)) + " · 优惠数据待查", 1))])) : s("", !0)], 64)) : s("", !0)
		]));
	}
}), [["__scopeId", "data-v-fa55d09b"]]), Ee = { class: "ov-section-head" }, De = { class: "ov-section-actions" }, Oe = { class: "ov-updated" }, ke = ["disabled"], Ae = {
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
}, Ut = /*#__PURE__*/ y(/* @__PURE__ */ e({
	__name: "DashboardPage",
	props: {
		api: {},
		deps: {}
	},
	setup(e, { expose: n }) {
		let r = e, f = D(r.api, r.deps), { data: g, extract: _, caps: y, daily: C, dailyLoading: w, dailyError: ee, dailyUpdatedAt: T, dailyRequestedRange: te, dailyDisplayedRange: O, dailyScopeCurrent: k, loading: A, error: j, updatedAt: M } = f, N = b(!1);
		a(() => {
			N.value = !0;
		});
		let P = (e) => new Intl.NumberFormat("zh-CN").format(Number(e || 0)), F = (e) => Number(e || 0), I = (e, t) => {
			let n = F(t);
			return n > 0 ? Math.max(0, Math.min(100, Math.round(F(e) / n * 100))) : 0;
		}, L = (e) => ({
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
		})[e] || e, R = m(() => g.value?.accounts || {}), z = m(() => g.value?.email?.supply || {}), ne = m(() => (Array.isArray(z.value?.sources) ? z.value.sources : Array.isArray(g.value?.email?.sources) ? g.value.email.sources : []).filter((e) => e?.kind === "local_pool")), re = m(() => ne.value.filter((e) => F(e.total) > 0 || F(e.available) > 0)), ie = m(() => Math.max(0, ne.value.length - re.value.length)), ae = m(() => z.value?.status === "error" ? "读取失败" : F(z.value?.available)), oe = m(() => z.value?.status === "error" ? "—" : P(ae.value)), B = m(() => F(z.value?.total)), se = m(() => F(z.value?.used)), ce = m(() => F(z.value?.failed) + F(z.value?.disabled)), V = m(() => z.value?.status === "error" ? "danger" : B.value > 0 && F(z.value?.available) === 0 ? "warn" : F(z.value?.available) > 0 ? "ok" : "idle"), le = m(() => z.value?.status === "error" ? "读取失败" : B.value === 0 ? "未配置" : F(z.value?.available) === 0 ? "库存耗尽" : "库存正常"), H = m(() => g.value?.codex || {}), ue = m(() => F(H.value.pending) > 0 ? "warn" : F(H.value.total) > 0 ? "ok" : "idle"), U = m(() => Object.entries(R.value?.plans || {}).map(([e, t]) => ({
			key: e,
			label: L(e),
			count: F(t)
		})).sort((e, t) => t.count - e.count)), de = m(() => Math.max(1, ...U.value.map((e) => e.count))), fe = m(() => U.value.reduce((e, t) => e + t.count, 0)), W = m(() => g.value?.jobs || {}), pe = m(() => y.value?.features?.register?.enabled === !1), G = m(() => ({ ...W.value?.counts || {} })), K = m(() => ({ ...W.value?.today_counts || {} })), me = m(() => F(G.value.pending) + F(G.value.running) + F(G.value.stopping));
		m(() => F(K.value.success) + F(K.value.partial_success) + F(K.value.failed));
		let he = m(() => [
			{
				key: "success",
				label: "成功",
				value: F(G.value.success),
				color: "#1f9d75"
			},
			{
				key: "partial_success",
				label: "部分成功",
				value: F(G.value.partial_success),
				color: "#d99a2b"
			},
			{
				key: "failed",
				label: "失败",
				value: F(G.value.failed),
				color: "#d9534f"
			},
			{
				key: "cancelled",
				label: "停止/取消",
				value: F(G.value.stopped) + F(G.value.cancelled),
				color: "#98a2b3"
			}
		].filter((e) => e.value > 0)), ge = m(() => me.value > 0 ? "active" : F(K.value.failed) > 0 ? "warn" : "idle"), q = m(() => g.value?.proxy || {}), _e = m(() => Array.isArray(q.value.leases) ? q.value.leases.slice(0, 3) : []), ve = m(() => Math.max(0, F(q.value.active_leases) - _e.value.length)), ye = m(() => y.value?.proxy?.registration?.enabled === !1), be = m(() => F(q.value.active_leases) > 0 ? "ok" : "idle"), J = m(() => _.value || {}), xe = m(() => F(J.value.processing) > 0 ? "active" : "idle"), Se = m(() => F(J.value.all) === 0 && F(J.value.today_extracted) === 0 && F(J.value.processing) === 0 && F(J.value.awaiting_payment) === 0), Ce = m(() => [
			{
				id: "email",
				label: "邮箱",
				value: oe.value,
				badge: z.value?.status === "error" ? "读取失败" : F(z.value?.available) === 0 ? "库存耗尽" : `${oe.value} 可用`,
				hint: F(z.value?.available) === 0 ? "库存耗尽" : `邮箱总量 ${P(B.value)}`,
				tone: V.value,
				tab: "outlook"
			},
			{
				id: "accounts",
				label: "账号",
				value: P(R.value.active),
				badge: `${P(R.value.active)} 活跃`,
				hint: `归档 ${P(R.value.archived)}`,
				tone: "ok",
				tab: "accounts"
			},
			{
				id: "codex",
				label: "Codex",
				value: P(H.value.total),
				badge: F(H.value.pending) > 0 ? `待导 ${P(H.value.pending)}` : `${P(H.value.total)} 凭证`,
				hint: `待导出 ${P(H.value.pending)}`,
				tone: ue.value,
				tab: "codex"
			},
			{
				id: "plans",
				label: "套餐",
				value: P(U.value.length),
				badge: `${P(U.value.length)} 类`,
				hint: `${P(fe.value)} 个已归类`,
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
				value: P(q.value.active_leases),
				badge: F(q.value.active_leases) > 0 ? `${P(q.value.active_leases)} 出口` : E(q.value.platform),
				hint: E(q.value.platform),
				tone: be.value,
				tab: "proxy-traffic"
			},
			{
				id: "jobs",
				label: "任务",
				value: P(me.value),
				badge: me.value > 0 ? `运行 ${P(me.value)}` : F(K.value.failed) > 0 ? `异常 ${P(K.value.failed)}` : "空闲",
				hint: `累计 ${P(W.value.total)}`,
				tone: ge.value,
				tab: "tasks"
			}
		]), we = m(() => {
			let e = [];
			return z.value?.status === "error" ? e.push({
				tone: "danger",
				text: "邮箱池统计读取失败，暂时无法判断可用库存。",
				tab: "outlook",
				label: "检查邮箱池"
			}) : B.value > 0 && F(z.value?.available) === 0 && e.push({
				tone: "warning",
				text: `邮箱池已用完（已用 ${P(se.value)} / 邮箱总量 ${P(B.value)}），新的注册任务取不到邮箱。`,
				tab: "outlook",
				label: "添加邮箱库存"
			}), e.slice(0, 2);
		}), Te = m(() => M.value ? `数据更新 ${new Date(M.value).toLocaleTimeString("zh-CN", { hour12: !1 })}` : A.value ? "正在读取…" : "尚未读取"), Y = (e) => r.deps.onNavigate?.(e), Ut = m(() => ({
			data: C.value,
			loading: w.value,
			error: ee.value,
			updatedAt: T.value,
			requestedRange: te.value,
			displayedRange: O.value,
			scopeCurrent: k.value,
			load: f.loadDaily
		}));
		return n({
			load: f.load,
			setVisible: f.setVisible,
			openCustomizer: () => {},
			closeCustomizer: () => {},
			resetLayout: () => {}
		}), (e, n) => (t(), x("div", { class: u(["ov-page", { "is-mounted": N.value }]) }, [
			d("div", Ee, [d("div", De, [d("span", Oe, [n[9] ||= d("i", { "aria-hidden": "true" }, null, -1), S(h(Te.value), 1)]), d("button", {
				type: "button",
				class: "ov-refresh ui-refresh-button",
				disabled: p(A),
				onClick: n[0] ||= (e) => p(f).load()
			}, [n[10] ||= d("svg", {
				viewBox: "0 0 24 24",
				"aria-hidden": "true"
			}, [d("path", { d: "M20 11a8 8 0 1 0-2.3 6.7" }), d("path", { d: "M20 4v7h-7" })], -1), S(" " + h(p(A) ? "刷新中" : "刷新"), 1)], 8, ke)])]),
			p(j) ? (t(), x("div", Ae, [d("div", null, [n[11] ||= d("strong", null, "总览加载失败", -1), d("span", null, h(p(j)), 1)]), d("button", {
				type: "button",
				onClick: n[1] ||= (e) => p(f).load()
			}, "重试")])) : s("", !0),
			we.value.length ? (t(), x("section", Z, [(t(!0), x(l, null, i(we.value, (e) => (t(), x("article", {
				key: e.text,
				class: u(["ov-alert", `is-${e.tone}`])
			}, [
				n[12] ||= d("svg", {
					viewBox: "0 0 24 24",
					"aria-hidden": "true"
				}, [
					d("path", { d: "M12 9v4" }),
					d("path", { d: "M12 17h.01" }),
					d("path", { d: "M10.3 3.9 1.8 18a2 2 0 0 0 1.7 3h17a2 2 0 0 0 1.7-3L13.7 3.9a2 2 0 0 0-3.4 0Z" })
				], -1),
				d("p", null, h(e.text), 1),
				d("button", {
					type: "button",
					onClick: (t) => Y(e.tab)
				}, h(e.label), 9, je)
			], 2))), 128))])) : s("", !0),
			!p(g) && p(A) ? (t(), x("section", Me, [...n[13] ||= [d("div", { class: "ov-skeleton-pulse" }, null, -1), d("div", { class: "ov-skeleton-grid" }, [
				d("i"),
				d("i"),
				d("i"),
				d("i")
			], -1)]])) : s("", !0),
			p(g) ? (t(), x("nav", Ne, [(t(!0), x(l, null, i(Ce.value, (e) => (t(), x("button", {
				key: e.id,
				type: "button",
				class: u(["ov-pulse-item", [`is-${e.tone}`, { "is-zero": e.value === "0" }]]),
				title: `${e.label} · ${e.hint}`,
				onClick: (t) => Y(e.tab)
			}, [d("span", Fe, [n[14] ||= d("i", { "aria-hidden": "true" }, null, -1), S(h(e.label), 1)]), d("span", Ie, [d("strong", null, h(e.badge), 1)])], 10, Pe))), 128))])) : s("", !0),
			o(X, { state: Ut.value }, null, 8, ["state"]),
			p(g) ? (t(), x("div", Le, [
				d("article", Re, [
					d("header", Q, [n[16] ||= c("<div class=\"ov-card-title\" data-v-d6627a67><span class=\"ov-icon\" data-v-d6627a67><svg viewBox=\"0 0 24 24\" aria-hidden=\"true\" data-v-d6627a67><rect x=\"3\" y=\"5\" width=\"18\" height=\"14\" rx=\"2\" data-v-d6627a67></rect><path d=\"m3 7 9 6 9-6\" data-v-d6627a67></path></svg></span><div data-v-d6627a67><h3 data-v-d6627a67>邮箱池</h3><p data-v-d6627a67>本地库存与来源</p></div></div>", 1), d("button", {
						type: "button",
						class: "ov-link",
						"data-overview-action": "email",
						onClick: n[2] ||= (e) => Y("outlook")
					}, [...n[15] ||= [S("管理", -1), d("svg", {
						viewBox: "0 0 24 24",
						"aria-hidden": "true"
					}, [d("path", { d: "m9 6 6 6-6 6" })], -1)]])]),
					d("div", ze, [
						d("strong", { class: u({ "is-danger": V.value === "warn" }) }, h(oe.value), 3),
						n[17] ||= d("span", null, "可用", -1),
						V.value === "ok" ? s("", !0) : (t(), x("em", {
							key: 0,
							class: u(["ov-chip", `is-${V.value}`])
						}, h(le.value), 3))
					]),
					d("div", $, [
						d("div", null, [n[18] ||= d("span", null, "邮箱总量", -1), d("strong", null, h(P(B.value)), 1)]),
						d("div", null, [n[19] ||= d("span", null, "已使用", -1), d("strong", null, h(P(se.value)), 1)]),
						d("div", null, [n[20] ||= d("span", null, "停用 / 失败", -1), d("strong", null, h(P(ce.value)), 1)])
					]),
					re.value.length ? (t(), x("ul", Be, [(t(!0), x(l, null, i(re.value, (e) => (t(), x("li", { key: e.source }, [d("div", Ve, [d("span", null, h(e.label), 1), d("small", null, h(F(e.available) === 0 ? "已用尽" : `可用 ${P(e.available)}`) + " / " + h(P(e.total)), 1)]), d("div", { class: u(["ov-bar", { "is-spent": F(e.available) === 0 && F(e.total) > 0 }]) }, [d("i", { style: v({ width: I(e.available, e.total) + "%" }) }, null, 4)], 2)]))), 128))])) : (t(), x("p", He, "还没有可统计的邮箱库存。")),
					ie.value ? (t(), x("p", Ue, "另有 " + h(ie.value) + " 个来源暂无库存 · 仅统计本地库存", 1)) : (t(), x("p", We, "仅统计本地库存，用完后需手动导入"))
				]),
				d("article", Ge, [
					d("header", Ke, [n[22] ||= c("<div class=\"ov-card-title\" data-v-d6627a67><span class=\"ov-icon\" data-v-d6627a67><svg viewBox=\"0 0 24 24\" aria-hidden=\"true\" data-v-d6627a67><path d=\"M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2\" data-v-d6627a67></path><circle cx=\"9\" cy=\"7\" r=\"4\" data-v-d6627a67></circle><path d=\"M22 21v-2a4 4 0 0 0-3-3.9\" data-v-d6627a67></path></svg></span><div data-v-d6627a67><h3 data-v-d6627a67>账号</h3><p data-v-d6627a67>账号资产</p></div></div>", 1), d("button", {
						type: "button",
						class: "ov-link",
						"data-overview-action": "accounts",
						onClick: n[3] ||= (e) => Y("accounts")
					}, [...n[21] ||= [S("管理", -1), d("svg", {
						viewBox: "0 0 24 24",
						"aria-hidden": "true"
					}, [d("path", { d: "m9 6 6 6-6 6" })], -1)]])]),
					d("div", qe, [d("strong", null, h(P(R.value.active)), 1), n[23] ||= d("span", null, "活跃账号", -1)]),
					d("div", Je, [d("i", {
						class: "is-active",
						style: v({ width: I(R.value.active, R.value.total) + "%" })
					}, null, 4), d("i", {
						class: "is-idle",
						style: v({ width: I(R.value.archived, R.value.total) + "%" })
					}, null, 4)]),
					d("div", Ye, [d("span", null, [n[24] ||= d("i", { style: { background: "#5b5ce2" } }, null, -1), S("活跃 " + h(P(R.value.active)), 1)]), d("span", null, [n[25] ||= d("i", { style: { background: "#d7dbe5" } }, null, -1), S("归档 " + h(P(R.value.archived)), 1)])]),
					d("div", Xe, [d("div", null, [n[26] ||= d("span", null, "账号总数", -1), d("strong", null, h(P(R.value.total)), 1)]), d("div", null, [n[27] ||= d("span", null, "Codex 就绪", -1), d("strong", null, h(P(R.value.codex_ready)), 1)])]),
					d("div", Ze, [
						n[28] ||= d("span", null, "Codex 就绪率", -1),
						d("div", Qe, [d("i", { style: v({ width: I(R.value.codex_ready, R.value.active) + "%" }) }, null, 4)]),
						d("strong", null, h(I(R.value.codex_ready, R.value.active)) + "%", 1)
					])
				]),
				d("article", $e, [
					d("header", et, [n[30] ||= c("<div class=\"ov-card-title\" data-v-d6627a67><span class=\"ov-icon\" data-v-d6627a67><svg viewBox=\"0 0 24 24\" aria-hidden=\"true\" data-v-d6627a67><rect x=\"3\" y=\"11\" width=\"18\" height=\"10\" rx=\"2\" data-v-d6627a67></rect><path d=\"M7 11V7a5 5 0 0 1 10 0v4\" data-v-d6627a67></path></svg></span><div data-v-d6627a67><h3 data-v-d6627a67>Codex</h3><p data-v-d6627a67>授权凭证</p></div></div>", 1), d("button", {
						type: "button",
						class: "ov-link",
						"data-overview-action": "codex",
						onClick: n[4] ||= (e) => Y("codex")
					}, [...n[29] ||= [S("查看", -1), d("svg", {
						viewBox: "0 0 24 24",
						"aria-hidden": "true"
					}, [d("path", { d: "m9 6 6 6-6 6" })], -1)]])]),
					d("div", tt, [
						d("strong", null, h(P(H.value.total)), 1),
						n[31] ||= d("span", null, "已导出凭证", -1),
						ue.value === "warn" ? (t(), x("em", nt, "待导出")) : s("", !0)
					]),
					d("div", rt, [n[32] ||= d("span", null, "导出进度", -1), d("small", null, h(P(H.value.exported)) + " / " + h(P(H.value.total)), 1)]),
					d("div", it, [d("i", { style: v({ width: I(H.value.exported, H.value.total) + "%" }) }, null, 4)]),
					d("div", at, [
						d("div", null, [n[33] ||= d("span", null, "已导出", -1), d("strong", null, h(P(H.value.exported)), 1)]),
						d("div", null, [n[34] ||= d("span", null, "待导出", -1), d("strong", null, h(P(H.value.pending)), 1)]),
						d("div", null, [n[35] ||= d("span", null, "账号就绪", -1), d("strong", null, h(P(R.value.codex_ready)), 1)])
					]),
					d("p", ot, "账号 Codex 就绪 " + h(P(R.value.codex_ready)) + " · 覆盖 " + h(I(R.value.codex_ready, R.value.active)) + "% 活跃账号", 1)
				]),
				d("article", st, [
					d("header", ct, [n[37] ||= c("<div class=\"ov-card-title\" data-v-d6627a67><span class=\"ov-icon\" data-v-d6627a67><svg viewBox=\"0 0 24 24\" aria-hidden=\"true\" data-v-d6627a67><path d=\"m12 3 1.9 5.1L19 10l-5.1 1.9L12 17l-1.9-5.1L5 10l5.1-1.9L12 3Z\" data-v-d6627a67></path><path d=\"M19 15.5 20 18l2.5 1-2.5 1L19 22l-1-2-2.5-1 2.5-1 1-2.5Z\" data-v-d6627a67></path></svg></span><div data-v-d6627a67><h3 data-v-d6627a67>提炼</h3><p data-v-d6627a67>提链工作台</p></div></div>", 1), d("button", {
						type: "button",
						class: "ov-link",
						"data-overview-action": "extract",
						onClick: n[5] ||= (e) => Y("extract-workbench")
					}, [...n[36] ||= [S("工作台", -1), d("svg", {
						viewBox: "0 0 24 24",
						"aria-hidden": "true"
					}, [d("path", { d: "m9 6 6 6-6 6" })], -1)]])]),
					d("div", lt, [
						d("strong", null, h(P(J.value.today_extracted)), 1),
						n[38] ||= d("span", null, "今日已提炼", -1),
						d("em", { class: u(["ov-chip", `is-${xe.value}`]) }, h(xe.value === "idle" ? "空闲" : "处理中"), 3)
					]),
					Se.value ? s("", !0) : (t(), x("div", ut, [
						d("div", null, [n[39] ||= d("span", null, "Plus 已确认", -1), d("strong", null, h(P(J.value.today_plus_confirmed)), 1)]),
						d("div", null, [n[40] ||= d("span", null, "处理中", -1), d("strong", null, h(P(J.value.processing)), 1)]),
						d("div", null, [n[41] ||= d("span", null, "待支付", -1), d("strong", null, h(P(J.value.awaiting_payment)), 1)])
					])),
					Se.value ? (t(), x("p", dt, "今日还没有提炼任务，进入工作台即可发起。")) : s("", !0),
					d("p", ft, h(Se.value ? "提链工作台空闲" : `累计 ${P(J.value.all)} 个提炼任务`), 1)
				]),
				d("article", pt, [d("header", mt, [n[43] ||= c("<div class=\"ov-card-title\" data-v-d6627a67><span class=\"ov-icon\" data-v-d6627a67><svg viewBox=\"0 0 24 24\" aria-hidden=\"true\" data-v-d6627a67><path d=\"M12 2 2 7l10 5 10-5-10-5Z\" data-v-d6627a67></path><path d=\"m2 12 10 5 10-5\" data-v-d6627a67></path><path d=\"m2 17 10 5 10-5\" data-v-d6627a67></path></svg></span><div data-v-d6627a67><h3 data-v-d6627a67>套餐</h3><p data-v-d6627a67>账号套餐分布</p></div></div>", 1), d("button", {
					type: "button",
					class: "ov-link",
					"data-overview-action": "plans",
					onClick: n[6] ||= (e) => Y("accounts")
				}, [...n[42] ||= [S("账号", -1), d("svg", {
					viewBox: "0 0 24 24",
					"aria-hidden": "true"
				}, [d("path", { d: "m9 6 6 6-6 6" })], -1)]])]), U.value.length ? (t(), x(l, { key: 0 }, [d("div", ht, [d("strong", null, h(P(U.value.length)), 1), d("span", null, "种套餐 · " + h(P(fe.value)) + " 个账号", 1)]), d("ul", gt, [(t(!0), x(l, null, i(U.value, (e) => (t(), x("li", { key: e.key }, [d("div", _t, [d("span", null, h(e.label), 1), d("small", null, h(P(e.count)) + " · " + h(I(e.count, fe.value)) + "%", 1)]), d("div", vt, [d("i", { style: v({ width: Math.max(4, Math.round(e.count / de.value * 100)) + "%" }) }, null, 4)])]))), 128))])], 64)) : (t(), x("p", yt, "还没有可用的套餐数据。"))]),
				d("article", bt, [
					d("header", xt, [n[45] ||= c("<div class=\"ov-card-title\" data-v-d6627a67><span class=\"ov-icon\" data-v-d6627a67><svg viewBox=\"0 0 24 24\" aria-hidden=\"true\" data-v-d6627a67><circle cx=\"12\" cy=\"12\" r=\"9\" data-v-d6627a67></circle><path d=\"M3 12h18\" data-v-d6627a67></path><path d=\"M12 3c2.4 2.5 3.7 5.5 3.7 9s-1.3 6.5-3.7 9c-2.4-2.5-3.7-5.5-3.7-9S9.6 5.5 12 3Z\" data-v-d6627a67></path></svg></span><div data-v-d6627a67><h3 data-v-d6627a67>代理</h3><p data-v-d6627a67>网络出口</p></div></div>", 1), d("button", {
						type: "button",
						class: "ov-link",
						"data-overview-action": "proxy",
						onClick: n[7] ||= (e) => Y("proxy-traffic")
					}, [...n[44] ||= [S("查看", -1), d("svg", {
						viewBox: "0 0 24 24",
						"aria-hidden": "true"
					}, [d("path", { d: "m9 6 6 6-6 6" })], -1)]])]),
					d("div", St, [
						d("strong", null, h(P(q.value.active_leases)), 1),
						n[46] ||= d("span", null, "活跃出口", -1),
						d("em", Ct, h(p(E)(q.value.platform)), 1)
					]),
					_e.value.length ? (t(), x("ul", wt, [(t(!0), x(l, null, i(_e.value, (e, r) => (t(), x("li", { key: r }, [
						n[47] ||= d("i", { "aria-hidden": "true" }, null, -1),
						d("span", null, h(e.endpoint || e.exit_ip || "活跃出口"), 1),
						d("small", null, h(e.region || e.provider || ""), 1)
					]))), 128))])) : (t(), x("p", Tt, h(ye.value ? "注册代理未启用，当前没有活跃租约。" : `当前没有活跃的代理租约，新任务会走 ${p(E)(q.value.platform)}。`), 1)),
					_e.value.length ? (t(), x("p", Et, [S(h(ye.value ? "注册代理未启用，已有租约仍保留" : `代理平台 ${p(E)(q.value.platform)}`), 1), ve.value ? (t(), x(l, { key: 0 }, [S(" · 另有 " + h(ve.value) + " 个活跃出口", 1)], 64)) : s("", !0)])) : s("", !0)
				]),
				d("article", Dt, [
					d("header", Ot, [n[49] ||= c("<div class=\"ov-card-title\" data-v-d6627a67><span class=\"ov-icon\" data-v-d6627a67><svg viewBox=\"0 0 24 24\" aria-hidden=\"true\" data-v-d6627a67><path d=\"M9 5h11\" data-v-d6627a67></path><path d=\"M9 12h11\" data-v-d6627a67></path><path d=\"M9 19h11\" data-v-d6627a67></path><circle cx=\"4\" cy=\"5\" r=\"1\" data-v-d6627a67></circle><circle cx=\"4\" cy=\"12\" r=\"1\" data-v-d6627a67></circle><circle cx=\"4\" cy=\"19\" r=\"1\" data-v-d6627a67></circle></svg></span><div data-v-d6627a67><h3 data-v-d6627a67>任务</h3><p data-v-d6627a67>注册流水线与队列</p></div></div>", 1), d("button", {
						type: "button",
						class: "ov-link",
						"data-overview-action": "jobs",
						onClick: n[8] ||= (e) => Y("tasks")
					}, [...n[48] ||= [S("任务中心", -1), d("svg", {
						viewBox: "0 0 24 24",
						"aria-hidden": "true"
					}, [d("path", { d: "m9 6 6 6-6 6" })], -1)]])]),
					d("div", kt, [
						d("section", At, [n[53] ||= d("h4", null, "当前队列", -1), d("div", jt, [
							d("div", null, [n[50] ||= d("span", null, "运行中", -1), d("strong", null, h(P(G.value.running)), 1)]),
							d("div", null, [n[51] ||= d("span", null, "待处理", -1), d("strong", null, h(P(G.value.pending)), 1)]),
							d("div", null, [n[52] ||= d("span", null, "停止中", -1), d("strong", null, h(P(G.value.stopping)), 1)])
						])]),
						d("section", Mt, [d("h4", null, [n[54] ||= S("今日结果 ", -1), d("small", null, h(W.value.today), 1)]), d("div", Nt, [
							d("div", null, [n[55] ||= d("span", null, "成功", -1), d("strong", Pt, h(P(K.value.success)), 1)]),
							d("div", null, [n[56] ||= d("span", null, "部分成功", -1), d("strong", Ft, h(P(K.value.partial_success)), 1)]),
							d("div", null, [n[57] ||= d("span", null, "失败", -1), d("strong", It, h(P(K.value.failed)), 1)])
						])]),
						d("section", Lt, [
							d("h4", null, [n[58] ||= S("累计结果 ", -1), d("small", null, h(P(W.value.total)) + " 个任务", 1)]),
							he.value.length ? (t(), x("div", Rt, [(t(!0), x(l, null, i(he.value, (e) => (t(), x("i", {
								key: e.key,
								style: v({
									width: e.value / Math.max(1, W.value.total) * 100 + "%",
									background: e.color
								})
							}, null, 4))), 128))])) : (t(), x("div", zt)),
							d("div", Bt, [(t(!0), x(l, null, i(he.value, (e) => (t(), x("span", { key: e.key }, [d("i", { style: v({ background: e.color }) }, null, 4), S(h(e.label) + " " + h(P(e.value)), 1)]))), 128)), he.value.length ? s("", !0) : (t(), x("span", Vt, "暂无累计结果"))])
						])
					]),
					pe.value ? (t(), x("p", Ht, "注册功能未启用，历史任务仍可查看。")) : s("", !0)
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
		registrationDaily: (e, t) => {
			let r = new URLSearchParams();
			e?.recentDataDays === void 0 ? (e?.from && r.set("date_from", e.from), e?.to && r.set("date_to", e.to)) : r.set("recent_data_days", String(e.recentDataDays));
			let i = r.toString() ? `?${r.toString()}` : "";
			return n(`/api/dashboard/registration-daily${i}`, t);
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
	let n = g(Ut, {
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
