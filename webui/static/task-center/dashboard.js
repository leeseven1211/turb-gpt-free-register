import { C as e, F as t, H as n, K as r, L as i, M as a, S as o, _ as s, b as c, d as l, dt as u, et as d, ft as f, h as p, j as m, lt as h, m as g, n as _, o as ee, st as v, t as y, v as b, x } from "./_plugin-vue_export-helper-BSZsFlS8.js";
import { r as S, t as C } from "./client-B5R_MNgP.js";
// src/features/dashboard/useDashboard.ts
var te = 2e4, w = (e) => Number(e || 0);
function T(e) {
	return !e || typeof e != "object" || e.ok !== !0 ? null : {
		today_extracted: w(e.today_extracted),
		today_plus_confirmed: w(e.today_plus_confirmed),
		awaiting_payment: w(e.awaiting_payment),
		processing: w(e.processing),
		all: w(e.all),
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
	let r = d(null), i = d(null), o = d({}), s = d(null), c = d(!1), l = d(""), u = d(null), f = d(null), p = d(null), h = d(!1), _ = d(""), ee = d(null), v = d(!!t.visible), y = d(!1), b, x, S, C, w, E = "", D = !1, O = !1, k = 0, A = 0, j = {};
	function ne(t, n) {
		if (O || !v.value || document.hidden || !e.registrationDaily) return Promise.resolve();
		let r = t !== void 0 || n !== void 0, i = r ? t || void 0 : j.from, a = r ? n || void 0 : j.to, o = JSON.stringify([i || "", a || ""]);
		if (w && E === o) return w;
		j = {
			from: i,
			to: a
		}, r && (f.value = {
			from: i,
			to: a
		});
		let d = ++A;
		S?.abort(), S = new AbortController(), c.value = !0, l.value = "";
		let m = S.signal, h = (async () => {
			try {
				let t = await e.registrationDaily?.(i, a, m);
				if (d !== A || !v.value || document.hidden) return;
				if (!t || t.ok === !1) throw Error(t?.message || "每日注册统计读取失败");
				s.value = t, p.value = {
					from: typeof t.date_from == "string" ? t.date_from : i,
					to: typeof t.date_to == "string" ? t.date_to : a
				}, u.value = typeof t.updated_at == "string" ? t.updated_at : (/* @__PURE__ */ new Date()).toISOString();
			} catch (e) {
				d === A && !String(e?.name || "").includes("Abort") && (l.value = e?.message || "每日注册统计读取失败");
			} finally {
				d === A && (c.value = !1, w = void 0);
			}
		})();
		return w = h, E = o, h;
	}
	function re(e) {
		O || v.value === !!e || (v.value = !!e, k++, A++, x?.abort(), S?.abort(), C = void 0, w = void 0, D = !1, v.value ? (M(), N(!0)) : (b && window.clearInterval(b), b = void 0, h.value = !1, c.value = !1, E = ""));
	}
	function M() {
		b && window.clearInterval(b), b = window.setInterval(() => void N(!0), te);
	}
	function N(n = !1) {
		if (O || !v.value || document.hidden) return Promise.resolve();
		let a = n && y.value;
		if (C) return !a && D && (h.value = !0), C;
		ne(j.from, j.to);
		let s = ++k;
		x?.abort(), x = new AbortController(), D = !0, a || (h.value = !0), n || (_.value = "");
		let c = x.signal, l = () => s === k && v.value && !document.hidden, u = (async () => {
			try {
				let n = await e.dashboard(c);
				if (!l()) return;
				r.value = n, y.value = !0, _.value = "", ee.value = Date.now(), t.onReady?.();
			} catch (e) {
				l() && !String(e?.name || "").includes("Abort") && (_.value = e?.message || "总览加载失败", t.notify?.(`总览加载失败：${_.value}`));
			} finally {
				s === k && (D = !1, h.value = !1);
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
				l() && (i.value = T(t));
			} catch {
				l() && (i.value = null);
			}
		})(), p = Promise.allSettled([
			u,
			d,
			f
		]).then(() => {
			s === k && (C = void 0);
		});
		return C = p, p;
	}
	let P = () => {
		!document.hidden && v.value ? N(!0) : (k++, A++, x?.abort(), S?.abort(), C = void 0, w = void 0, E = "", D = !1, h.value = !1, c.value = !1);
	};
	a(() => {
		document.addEventListener("visibilitychange", P), v.value && (M(), N());
	}), m(() => {
		O = !0, v.value = !1, k++, A++, C = void 0, w = void 0, E = "", D = !1, h.value = !1, c.value = !1, document.removeEventListener("visibilitychange", P), x?.abort(), S?.abort(), b && window.clearInterval(b), b = void 0;
	}), n(() => t.visible, (e) => re(!!e));
	let ie = g(() => !!r.value);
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
		updatedAt: ee,
		visible: v,
		hasData: ie,
		load: N,
		loadDaily: ne,
		setVisible: re
	};
}
// src/features/dashboard/DailyRegistrationStats.vue?vue&type=script&setup=true&lang.ts
var O = {
	class: "daily-stats",
	"aria-labelledby": "daily-registration-title"
}, k = { class: "daily-stats-head" }, A = { class: "daily-stats-meta" }, j = { "data-daily-range": "" }, ne = {
	class: "daily-stats-controls",
	role: "group",
	"aria-label": "统计日期范围"
}, re = [
	"data-daily-range-3",
	"data-daily-range-7",
	"data-daily-range-30",
	"aria-pressed",
	"onClick"
], M = ["aria-pressed"], N = {
	key: 0,
	class: "daily-stats-error",
	"data-daily-error": "",
	role: "alert"
}, P = ["disabled"], ie = {
	key: 1,
	class: "daily-stats-stale",
	"data-daily-stale": "",
	role: "status"
}, F = {
	key: 2,
	class: "daily-stats-loading",
	"aria-live": "polite"
}, I = {
	key: 0,
	class: "daily-chart-card"
}, ae = { class: "daily-section-heading" }, oe = { class: "daily-chart-note" }, se = { key: 0 }, ce = { key: 1 }, le = {
	key: 0,
	class: "daily-legend",
	"aria-label": "图例"
}, L = { key: 0 }, ue = {
	class: "daily-chart-axis daily-chart-axis--left",
	"data-daily-axis": ""
}, de = { "aria-hidden": "true" }, R = { class: "daily-chart-scroll" }, fe = {
	class: "daily-chart-grid",
	"aria-hidden": "true"
}, z = {
	key: 0,
	class: "daily-share-overlay",
	"aria-hidden": "true"
}, pe = {
	viewBox: "0 0 100 100",
	preserveAspectRatio: "none"
}, B = ["points"], me = ["points"], he = ["data-daily-share-point", "title"], V = [
	"data-daily-bar",
	"aria-label",
	"title",
	"aria-pressed",
	"tabindex",
	"onClick",
	"onFocus",
	"onKeydown"
], ge = { class: "daily-bar-head" }, H = { "data-daily-account-total": "" }, U = {
	key: 0,
	class: "is-empty"
}, W = {
	key: 1,
	"data-daily-share-label": ""
}, G = {
	key: 2,
	class: "is-pending"
}, _e = {
	class: "daily-quantity-track",
	"aria-hidden": "true"
}, K = ["data-daily-segment"], q = { class: "daily-date-label" }, ve = {
	key: 0,
	class: "daily-chart-axis daily-chart-axis--right",
	"data-daily-share-axis": ""
}, ye = { "aria-hidden": "true" }, be = {
	key: 0,
	class: "daily-scroll-hint"
}, J = {
	key: 1,
	class: "daily-stats-empty"
}, xe = {
	key: 2,
	class: "daily-stats-summary",
	"data-daily-summary": ""
}, Se = { key: 0 }, Ce = { key: 1 }, Y = /*#__PURE__*/ y(/* @__PURE__ */ e({
	__name: "DailyRegistrationStats",
	props: { state: {} },
	setup(e) {
		let a = e, o = d("3"), c = d(""), m = d(""), _ = d(""), v = g(() => Array.isArray(a.state.data?.rows) ? a.state.data.rows : []), y = g(() => ({
			from: a.state.data?.date_from || v.value[0]?.date || "",
			to: a.state.data?.date_to || v.value[v.value.length - 1]?.date || ""
		})), S = g(() => y.value.from && y.value.to ? `${y.value.from} 至 ${y.value.to}` : "日期范围待返回"), C = g(() => a.state.data?.cohort_basis_label || "按账号首次入库日期统计"), te = g(() => a.state.updatedAt ? `更新于 ${new Date(a.state.updatedAt).toLocaleString("zh-CN", {
			month: "2-digit",
			day: "2-digit",
			hour: "2-digit",
			minute: "2-digit",
			hour12: !1,
			timeZone: "Asia/Shanghai"
		})}` : a.state.loading ? "正在读取…" : "尚未读取"), w = g(() => a.state.error && a.state.data ? `${a.state.error}，当前仍显示上次成功的统计。` : a.state.error), T = [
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
		function Y(e) {
			return e === null ? "—" : e > 0 && e < .01 ? "<0.01%" : `${new Intl.NumberFormat("zh-CN", { maximumFractionDigits: 2 }).format(e)}%`;
		}
		function we(e, t) {
			if (!e || typeof e != "object" || t === null || t < 0) return null;
			let n = e, r = T.map((e) => E(n[e.key]));
			return r.some((e) => e === null || e < 0) || r.reduce((e, t) => e + (t ?? 0), 0) !== t ? null : T.map((e, t) => ({
				...e,
				count: r[t]
			}));
		}
		function Te(e) {
			return we(e.promotion_presence, E(e.accounts_total));
		}
		function Ee(e) {
			return Math.max(0, Math.min(100, (e ?? 0) / je.value * 100));
		}
		function De(e) {
			let t = [`${e.row.date}，账号总数 ${D(e.total)}`];
			return e.segments.length ? (t.push(...e.segments.map((e) => `${e.label} ${D(e.count)} 个，占比 ${Y(e.percent)}`)), t.push(`优惠占比 ${Y(e.share)}`)) : t.push("优惠数据待查"), t.push("点击选择日期"), t.join("，");
		}
		function Oe(e) {
			let t = E(e.accounts_total);
			return t !== null && t > 0;
		}
		let X = g(() => v.value.filter(Oe).map((e, t) => {
			let n = E(e.accounts_total), r = Te(e), i = r && n !== null && n > 0 ? r.map((e) => ({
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
		})), ke = g(() => Math.max(0, ...X.value.map((e) => e.total ?? 0))), Ae = g(() => Math.max(1, Math.ceil(ke.value / 4))), je = g(() => Ae.value * 4), Me = g(() => [
			4,
			3,
			2,
			1,
			0
		].map((e) => e * Ae.value)), Ne = [
			100,
			75,
			50,
			25,
			0
		], Pe = g(() => X.value.flatMap((e) => e.share === null || !X.value.length ? [] : [{
			date: e.row.date,
			share: e.share,
			left: (e.index + .5) / X.value.length * 100,
			top: 100 - e.share
		}])), Fe = g(() => {
			let e = [], t = [];
			for (let n of X.value) n.share === null || !X.value.length ? (t.length && e.push(t), t = []) : t.push({
				left: (n.index + .5) / X.value.length * 100,
				top: 100 - n.share
			});
			return t.length && e.push(t), e.filter((e) => e.length > 1).map((e) => e.map((e) => `${e.left},${e.top}`).join(" "));
		}), Ie = g(() => {
			let e = /* @__PURE__ */ new Map();
			for (let t of X.value) for (let n of t.segments) e.set(n.key, (e.get(n.key) || 0) + n.count);
			return T.filter((t) => (e.get(t.key) || 0) > 0);
		}), Z = g(() => Pe.value.length > 0), Le = g(() => v.value.length - X.value.length), Q = g(() => {
			let e = a.state.data?.summary;
			if (!e) return null;
			let t = E(e.accounts_total), n = we(e.promotion_presence, t), r = n?.find((e) => e.key === "eligible")?.count ?? null;
			return {
				total: t,
				values: n,
				share: r !== null && t ? r / t * 100 : null
			};
		});
		function Re(e) {
			_.value = e;
		}
		function ze(e, t) {
			let n = X.value, r = t;
			if (e.key === "ArrowRight") r = Math.min(n.length - 1, t + 1);
			else if (e.key === "ArrowLeft") r = Math.max(0, t - 1);
			else if (e.key === "Home") r = 0;
			else if (e.key === "End") r = n.length - 1;
			else return;
			e.preventDefault();
			let i = n[r]?.row;
			if (!i) return;
			Re(i.date);
			let a = e.currentTarget.parentElement?.querySelectorAll("[data-daily-bar]");
			a?.[r]?.focus({ preventScroll: !0 }), a?.[r]?.scrollIntoView?.({
				block: "nearest",
				inline: "nearest"
			});
		}
		function Be(e, t) {
			let n = /* @__PURE__ */ new Date(`${e}T00:00:00Z`);
			return n.setUTCDate(n.getUTCDate() + t), n.toISOString().slice(0, 10);
		}
		function Ve() {
			let e = new Intl.DateTimeFormat("en-US", {
				timeZone: "Asia/Shanghai",
				year: "numeric",
				month: "2-digit",
				day: "2-digit"
			}).formatToParts(/* @__PURE__ */ new Date()), t = Object.fromEntries(e.filter((e) => e.type !== "literal").map((e) => [e.type, e.value]));
			return `${t.year}-${t.month}-${t.day}`;
		}
		function He(e) {
			o.value = e;
			let t = Ve();
			a.state.load(Be(t, -(Number(e) - 1)), t);
		}
		function Ue() {
			o.value = "custom", c.value = a.state.displayedRange?.from || y.value.from, m.value = a.state.displayedRange?.to || y.value.to;
		}
		function We() {
			o.value === "custom" && c.value && m.value && c.value <= m.value && a.state.load(c.value, m.value);
		}
		return n(X, (e) => {
			e.some((e) => e.row.date === _.value) || (_.value = e[0]?.row.date || "");
		}, { immediate: !0 }), (n, a) => (t(), b("section", O, [
			p("header", k, [p("div", null, [a[3] ||= p("h2", { id: "daily-registration-title" }, "每日账号注册与优惠", -1), p("p", null, "北京时间 · " + f(C.value) + " · 包含归档账号", 1)]), p("div", A, [p("span", j, f(S.value), 1), p("span", null, f(te.value), 1)])]),
			p("div", ne, [
				(t(), b(l, null, i([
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
					onClick: (t) => He(e)
				}, "近 " + f(e) + " 天", 11, re)), 64)),
				p("button", {
					type: "button",
					"data-daily-range-custom": "",
					class: h({ active: o.value === "custom" }),
					"aria-pressed": o.value === "custom",
					onClick: Ue
				}, "自定义", 10, M),
				o.value === "custom" ? (t(), b(l, { key: 0 }, [p("label", null, [a[4] ||= x("开始日期", -1), r(p("input", {
					"onUpdate:modelValue": a[0] ||= (e) => c.value = e,
					"aria-label": "开始日期",
					type: "date",
					onChange: We
				}, null, 544), [[ee, c.value]])]), p("label", null, [a[5] ||= x("结束日期", -1), r(p("input", {
					"onUpdate:modelValue": a[1] ||= (e) => m.value = e,
					"aria-label": "结束日期",
					type: "date",
					onChange: We
				}, null, 544), [[ee, m.value]])])], 64)) : s("", !0)
			]),
			e.state.error ? (t(), b("div", N, [p("span", null, f(w.value), 1), p("button", {
				type: "button",
				"data-daily-retry": "",
				disabled: e.state.loading,
				onClick: a[2] ||= (t) => e.state.load()
			}, "重试", 8, P)])) : s("", !0),
			e.state.data && !e.state.scopeCurrent ? (t(), b("div", ie, f(e.state.loading ? "正在读取新日期范围，当前仍显示上一成功范围。" : "新日期范围读取失败，当前仍显示上一成功范围，请重试。"), 1)) : s("", !0),
			e.state.loading && !e.state.data ? (t(), b("div", F, "正在读取每日账号与优惠统计…")) : e.state.data ? (t(), b(l, { key: 3 }, [X.value.length ? (t(), b("div", I, [
				p("div", ae, [p("div", null, [a[9] ||= p("h3", { id: "daily-combined-title" }, "每日账号数与优惠占比", -1), p("p", oe, [
					a[6] ||= p("span", null, "柱形：账号数（按优惠拆分）", -1),
					a[7] ||= p("span", null, "柱顶：账号数 / 优惠占比", -1),
					Z.value ? (t(), b("span", se, "折线：优惠占比")) : s("", !0),
					a[8] ||= p("span", null, "占比 = 有优惠 ÷ 总账号", -1),
					Le.value > 0 ? (t(), b("span", ce, "仅显示有账号的日期")) : s("", !0)
				])]), Ie.value.length || Z.value ? (t(), b("div", le, [(t(!0), b(l, null, i(Ie.value, (e) => (t(), b("span", { key: e.key }, [p("i", { style: u({ background: e.color }) }, null, 4), x(f(e.label), 1)]))), 128)), Z.value ? (t(), b("span", L, [...a[10] ||= [p("i", { class: "is-line" }, null, -1), x("优惠占比", -1)]])) : s("", !0)])) : s("", !0)]),
				p("div", {
					class: h(["daily-combo-chart", { "has-share": Z.value }]),
					role: "group",
					"aria-label": "每日账号数与优惠占比组合图"
				}, [
					p("div", ue, [a[11] ||= p("span", null, "账号数", -1), p("div", de, [(t(!0), b(l, null, i(Me.value, (e) => (t(), b("span", {
						key: e,
						"data-daily-axis-tick": ""
					}, f(D(e)), 1))), 128))])]),
					p("div", R, [p("div", {
						class: "daily-quantity-plot",
						style: u({
							gridTemplateColumns: `repeat(${v.value.length},minmax(76px,1fr))`,
							minWidth: `${v.value.length * 80}px`
						})
					}, [
						p("div", fe, [(t(!0), b(l, null, i(Me.value, (e) => (t(), b("i", { key: e }))), 128))]),
						Z.value ? (t(), b("div", z, [(t(), b("svg", pe, [(t(!0), b(l, null, i(Fe.value, (e, n) => (t(), b(l, { key: n }, [p("polyline", {
							class: "daily-share-line-halo",
							points: e,
							"vector-effect": "non-scaling-stroke"
						}, null, 8, B), p("polyline", {
							class: "daily-share-line",
							points: e,
							"vector-effect": "non-scaling-stroke"
						}, null, 8, me)], 64))), 128))])), (t(!0), b(l, null, i(Pe.value, (e) => (t(), b("i", {
							key: e.date,
							"data-daily-share-point": e.date,
							class: "daily-share-dot",
							style: u({
								left: `${e.left}%`,
								top: `${e.top}%`
							}),
							title: `${e.date} 有优惠 ${Y(e.share)}`
						}, null, 12, he))), 128))])) : s("", !0),
						(t(!0), b(l, null, i(X.value, (e, n) => (t(), b("button", {
							key: e.row.date,
							type: "button",
							class: h(["daily-bar-column", {
								selected: e.row.date === _.value,
								"is-empty": e.total === 0
							}]),
							"data-daily-bar": e.row.date,
							"aria-label": De(e),
							title: De(e),
							"aria-pressed": e.row.date === _.value,
							tabindex: e.row.date === _.value ? 0 : -1,
							onClick: (t) => Re(e.row.date),
							onFocus: (t) => Re(e.row.date),
							onKeydown: (e) => ze(e, n)
						}, [
							p("span", ge, [p("strong", H, f(D(e.total)), 1), e.total === 0 ? (t(), b("em", U, "无账号")) : e.share === null ? (t(), b("em", G, "待确认")) : (t(), b("em", W, f(Y(e.share)), 1))]),
							p("span", _e, [e.segments.length ? (t(), b("span", {
								key: 0,
								class: "daily-stack",
								"data-daily-quantity": "",
								style: u({ height: `${Ee(e.total)}%` })
							}, [(t(!0), b(l, null, i(e.segments.filter((e) => e.count > 0), (e) => (t(), b("i", {
								key: e.key,
								"data-daily-segment": e.key,
								style: u({
									height: `${e.percent}%`,
									backgroundColor: e.color
								})
							}, null, 12, K))), 128))], 4)) : (t(), b("span", {
								key: 1,
								class: "daily-stack daily-stack--neutral",
								"data-daily-quantity": "",
								"data-daily-neutral": "",
								style: u({ height: `${Ee(e.total)}%` })
							}, null, 4))]),
							p("span", q, f(e.row.date.slice(5)), 1)
						], 42, V))), 128))
					], 4)]),
					Z.value ? (t(), b("div", ve, [a[12] ||= p("span", null, "优惠占比", -1), p("div", ye, [(t(), b(l, null, i(Ne, (e) => p("span", { key: e }, f(e) + "%", 1)), 64))])])) : s("", !0)
				], 2),
				X.value.length > 3 ? (t(), b("p", be, "左右滑动查看全部日期")) : s("", !0)
			])) : (t(), b("p", J, "所选日期暂无账号统计。")), Q.value ? (t(), b("div", xe, [a[13] ||= p("strong", null, "区间汇总", -1), Q.value.values ? (t(), b("span", Se, "账号 " + f(D(Q.value.total)) + " · 有优惠 " + f(D(Q.value.values[0]?.count)) + "（" + f(Y(Q.value.share)) + "） · 无优惠 " + f(D(Q.value.values[1]?.count)) + " · 待确认 " + f(D(Q.value.values[2]?.count)), 1)) : (t(), b("span", Ce, "账号 " + f(D(Q.value.total)) + " · 优惠数据待查", 1))])) : s("", !0)], 64)) : s("", !0)
		]));
	}
}), [["__scopeId", "data-v-005ff653"]]), we = { class: "ov-section-head" }, Te = { class: "ov-section-actions" }, Ee = { class: "ov-updated" }, De = ["disabled"], Oe = {
	key: 0,
	class: "ov-error",
	role: "alert"
}, X = {
	key: 1,
	class: "ov-alerts",
	"aria-label": "需要关注"
}, ke = ["onClick"], Ae = {
	key: 2,
	class: "ov-skeleton",
	"aria-label": "正在读取总览"
}, je = {
	key: 3,
	class: "ov-pulse",
	"aria-label": "服务脉搏"
}, Me = ["title", "onClick"], Ne = { class: "ov-pulse-top" }, Pe = { class: "ov-pulse-badge" }, Fe = {
	key: 4,
	class: "ov-grid"
}, Ie = {
	class: "ov-card ov-card--email",
	"data-overview-card": "email",
	style: {
		"--accent": "#1f9d75",
		"--accent-soft": "#e7f6f0"
	}
}, Z = { class: "ov-card-head" }, Le = { class: "ov-figure" }, Q = { class: "ov-mini-grid ov-mini-grid--3" }, Re = {
	key: 0,
	class: "ov-bars"
}, ze = { class: "ov-bar-label" }, Be = {
	key: 1,
	class: "ov-empty"
}, Ve = {
	key: 2,
	class: "ov-foot"
}, He = {
	key: 3,
	class: "ov-foot"
}, Ue = {
	class: "ov-card ov-card--accounts",
	"data-overview-card": "accounts",
	style: {
		"--accent": "#5b5ce2",
		"--accent-soft": "#eeeefe"
	}
}, We = { class: "ov-card-head" }, Ge = { class: "ov-figure" }, Ke = {
	class: "ov-split",
	"aria-hidden": "true"
}, qe = { class: "ov-legend" }, Je = { class: "ov-mini-grid ov-mini-grid--2" }, Ye = { class: "ov-meter" }, Xe = { class: "ov-bar" }, Ze = {
	class: "ov-card ov-card--codex",
	"data-overview-card": "codex",
	style: {
		"--accent": "#377dff",
		"--accent-soft": "#e9f1ff"
	}
}, Qe = { class: "ov-card-head" }, $e = { class: "ov-figure" }, et = {
	key: 0,
	class: "ov-chip is-warn"
}, tt = { class: "ov-bar-label" }, nt = { class: "ov-bar ov-bar--thick" }, rt = { class: "ov-mini-grid ov-mini-grid--3" }, it = { class: "ov-foot" }, at = {
	class: "ov-card ov-card--extract",
	"data-overview-card": "extract",
	style: {
		"--accent": "#d97706",
		"--accent-soft": "#fdf3e3"
	}
}, ot = { class: "ov-card-head" }, st = { class: "ov-figure" }, ct = {
	key: 0,
	class: "ov-mini-grid ov-mini-grid--3"
}, lt = {
	key: 1,
	class: "ov-empty"
}, ut = { class: "ov-foot" }, dt = {
	class: "ov-card ov-card--plans",
	"data-overview-card": "plans",
	style: {
		"--accent": "#8b5cf6",
		"--accent-soft": "#f3edff"
	}
}, ft = { class: "ov-card-head" }, pt = { class: "ov-figure ov-figure--small" }, mt = { class: "ov-bars" }, ht = { class: "ov-bar-label" }, gt = { class: "ov-bar" }, _t = {
	key: 1,
	class: "ov-empty"
}, vt = {
	class: "ov-card ov-card--proxy",
	"data-overview-card": "proxy",
	style: {
		"--accent": "#0e9aa7",
		"--accent-soft": "#e6f6f7"
	}
}, yt = { class: "ov-card-head" }, bt = { class: "ov-figure" }, xt = { class: "ov-chip" }, St = {
	key: 0,
	class: "ov-lease-list"
}, Ct = {
	key: 1,
	class: "ov-empty"
}, wt = {
	key: 2,
	class: "ov-foot"
}, Tt = {
	class: "ov-card ov-card--jobs",
	"data-overview-card": "jobs",
	style: {
		"--accent": "#475569",
		"--accent-soft": "#eef1f5"
	}
}, Et = { class: "ov-card-head" }, Dt = { class: "ov-task-columns" }, Ot = { class: "ov-task-block" }, kt = { class: "ov-mini-grid ov-mini-grid--3" }, At = { class: "ov-task-block" }, jt = { class: "ov-mini-grid ov-mini-grid--3" }, Mt = { class: "is-ok" }, Nt = { class: "is-warn" }, Pt = { class: "is-danger" }, Ft = { class: "ov-task-block ov-task-block--wide" }, It = {
	key: 0,
	class: "ov-stack",
	"aria-hidden": "true"
}, Lt = {
	key: 1,
	class: "ov-stack ov-stack--empty",
	"aria-hidden": "true"
}, Rt = { class: "ov-stack-legend" }, zt = {
	key: 0,
	class: "ov-stack-empty-text"
}, Bt = {
	key: 0,
	class: "ov-foot"
}, Vt = /*#__PURE__*/ y(/* @__PURE__ */ e({
	__name: "DashboardPage",
	props: {
		api: {},
		deps: {}
	},
	setup(e, { expose: n }) {
		let r = e, m = D(r.api, r.deps), { data: _, extract: ee, caps: y, daily: S, dailyLoading: C, dailyError: te, dailyUpdatedAt: w, dailyRequestedRange: T, dailyDisplayedRange: O, dailyScopeCurrent: k, loading: A, error: j, updatedAt: ne } = m, re = d(!1);
		a(() => {
			re.value = !0;
		});
		let M = (e) => new Intl.NumberFormat("zh-CN").format(Number(e || 0)), N = (e) => Number(e || 0), P = (e, t) => {
			let n = N(t);
			return n > 0 ? Math.max(0, Math.min(100, Math.round(N(e) / n * 100))) : 0;
		}, ie = (e) => ({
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
		})[e] || e, F = g(() => _.value?.accounts || {}), I = g(() => _.value?.email?.supply || {}), ae = g(() => (Array.isArray(I.value?.sources) ? I.value.sources : Array.isArray(_.value?.email?.sources) ? _.value.email.sources : []).filter((e) => e?.kind === "local_pool")), oe = g(() => ae.value.filter((e) => N(e.total) > 0 || N(e.available) > 0)), se = g(() => Math.max(0, ae.value.length - oe.value.length)), ce = g(() => I.value?.status === "error" ? "读取失败" : N(I.value?.available)), le = g(() => I.value?.status === "error" ? "—" : M(ce.value)), L = g(() => N(I.value?.total)), ue = g(() => N(I.value?.used)), de = g(() => N(I.value?.failed) + N(I.value?.disabled)), R = g(() => I.value?.status === "error" ? "danger" : L.value > 0 && N(I.value?.available) === 0 ? "warn" : N(I.value?.available) > 0 ? "ok" : "idle"), fe = g(() => I.value?.status === "error" ? "读取失败" : L.value === 0 ? "未配置" : N(I.value?.available) === 0 ? "库存耗尽" : "库存正常"), z = g(() => _.value?.codex || {}), pe = g(() => N(z.value.pending) > 0 ? "warn" : N(z.value.total) > 0 ? "ok" : "idle"), B = g(() => Object.entries(F.value?.plans || {}).map(([e, t]) => ({
			key: e,
			label: ie(e),
			count: N(t)
		})).sort((e, t) => t.count - e.count)), me = g(() => Math.max(1, ...B.value.map((e) => e.count))), he = g(() => B.value.reduce((e, t) => e + t.count, 0)), V = g(() => _.value?.jobs || {}), ge = g(() => y.value?.features?.register?.enabled === !1), H = g(() => ({ ...V.value?.counts || {} })), U = g(() => ({ ...V.value?.today_counts || {} })), W = g(() => N(H.value.pending) + N(H.value.running) + N(H.value.stopping));
		g(() => N(U.value.success) + N(U.value.partial_success) + N(U.value.failed));
		let G = g(() => [
			{
				key: "success",
				label: "成功",
				value: N(H.value.success),
				color: "#1f9d75"
			},
			{
				key: "partial_success",
				label: "部分成功",
				value: N(H.value.partial_success),
				color: "#d99a2b"
			},
			{
				key: "failed",
				label: "失败",
				value: N(H.value.failed),
				color: "#d9534f"
			},
			{
				key: "cancelled",
				label: "停止/取消",
				value: N(H.value.stopped) + N(H.value.cancelled),
				color: "#98a2b3"
			}
		].filter((e) => e.value > 0)), _e = g(() => W.value > 0 ? "active" : N(U.value.failed) > 0 ? "warn" : "idle"), K = g(() => _.value?.proxy || {}), q = g(() => Array.isArray(K.value.leases) ? K.value.leases.slice(0, 3) : []), ve = g(() => Math.max(0, N(K.value.active_leases) - q.value.length)), ye = g(() => y.value?.proxy?.registration?.enabled === !1), be = g(() => N(K.value.active_leases) > 0 ? "ok" : "idle"), J = g(() => ee.value || {}), xe = g(() => N(J.value.processing) > 0 ? "active" : "idle"), Se = g(() => N(J.value.all) === 0 && N(J.value.today_extracted) === 0 && N(J.value.processing) === 0 && N(J.value.awaiting_payment) === 0), Ce = g(() => [
			{
				id: "email",
				label: "邮箱",
				value: le.value,
				badge: I.value?.status === "error" ? "读取失败" : N(I.value?.available) === 0 ? "库存耗尽" : `${le.value} 可用`,
				hint: N(I.value?.available) === 0 ? "库存耗尽" : `邮箱总量 ${M(L.value)}`,
				tone: R.value,
				tab: "outlook"
			},
			{
				id: "accounts",
				label: "账号",
				value: M(F.value.active),
				badge: `${M(F.value.active)} 活跃`,
				hint: `归档 ${M(F.value.archived)}`,
				tone: "ok",
				tab: "accounts"
			},
			{
				id: "codex",
				label: "Codex",
				value: M(z.value.total),
				badge: N(z.value.pending) > 0 ? `待导 ${M(z.value.pending)}` : `${M(z.value.total)} 凭证`,
				hint: `待导出 ${M(z.value.pending)}`,
				tone: pe.value,
				tab: "codex"
			},
			{
				id: "plans",
				label: "套餐",
				value: M(B.value.length),
				badge: `${M(B.value.length)} 类`,
				hint: `${M(he.value)} 个已归类`,
				tone: "ok",
				tab: "accounts"
			},
			{
				id: "extract",
				label: "提炼",
				value: M(J.value.today_extracted),
				badge: N(J.value.processing) > 0 ? `进行 ${M(J.value.processing)}` : `今日 ${M(J.value.today_extracted)}`,
				hint: "今日已提炼",
				tone: xe.value,
				tab: "extract-workbench"
			},
			{
				id: "proxy",
				label: "代理",
				value: M(K.value.active_leases),
				badge: N(K.value.active_leases) > 0 ? `${M(K.value.active_leases)} 出口` : E(K.value.platform),
				hint: E(K.value.platform),
				tone: be.value,
				tab: "proxy-traffic"
			},
			{
				id: "jobs",
				label: "任务",
				value: M(W.value),
				badge: W.value > 0 ? `运行 ${M(W.value)}` : N(U.value.failed) > 0 ? `异常 ${M(U.value.failed)}` : "空闲",
				hint: `累计 ${M(V.value.total)}`,
				tone: _e.value,
				tab: "tasks"
			}
		]), Vt = g(() => {
			let e = [];
			return I.value?.status === "error" ? e.push({
				tone: "danger",
				text: "邮箱池统计读取失败，暂时无法判断可用库存。",
				tab: "outlook",
				label: "检查邮箱池"
			}) : L.value > 0 && N(I.value?.available) === 0 && e.push({
				tone: "warning",
				text: `邮箱池已用完（已用 ${M(ue.value)} / 邮箱总量 ${M(L.value)}），新的注册任务取不到邮箱。`,
				tab: "outlook",
				label: "添加邮箱库存"
			}), e.slice(0, 2);
		}), Ht = g(() => ne.value ? `数据更新 ${new Date(ne.value).toLocaleTimeString("zh-CN", { hour12: !1 })}` : A.value ? "正在读取…" : "尚未读取"), $ = (e) => r.deps.onNavigate?.(e), Ut = g(() => ({
			data: S.value,
			loading: C.value,
			error: te.value,
			updatedAt: w.value,
			requestedRange: T.value,
			displayedRange: O.value,
			scopeCurrent: k.value,
			load: m.loadDaily
		}));
		return n({
			load: m.load,
			setVisible: m.setVisible,
			openCustomizer: () => {},
			closeCustomizer: () => {},
			resetLayout: () => {}
		}), (e, n) => (t(), b("div", { class: h(["ov-page", { "is-mounted": re.value }]) }, [
			p("div", we, [n[11] ||= p("div", { class: "ov-section-title" }, [p("h2", null, "服务脉搏"), p("p", null, "邮箱 · 账号 · Codex · 套餐 · 提炼 · 代理 · 任务")], -1), p("div", Te, [p("span", Ee, [n[9] ||= p("i", { "aria-hidden": "true" }, null, -1), x(f(Ht.value), 1)]), p("button", {
				type: "button",
				class: "ov-refresh ui-refresh-button",
				disabled: v(A),
				onClick: n[0] ||= (e) => v(m).load()
			}, [n[10] ||= p("svg", {
				viewBox: "0 0 24 24",
				"aria-hidden": "true"
			}, [p("path", { d: "M20 11a8 8 0 1 0-2.3 6.7" }), p("path", { d: "M20 4v7h-7" })], -1), x(" " + f(v(A) ? "刷新中" : "刷新"), 1)], 8, De)])]),
			v(j) ? (t(), b("div", Oe, [p("div", null, [n[12] ||= p("strong", null, "总览加载失败", -1), p("span", null, f(v(j)), 1)]), p("button", {
				type: "button",
				onClick: n[1] ||= (e) => v(m).load()
			}, "重试")])) : s("", !0),
			Vt.value.length ? (t(), b("section", X, [(t(!0), b(l, null, i(Vt.value, (e) => (t(), b("article", {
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
					onClick: (t) => $(e.tab)
				}, f(e.label), 9, ke)
			], 2))), 128))])) : s("", !0),
			!v(_) && v(A) ? (t(), b("section", Ae, [...n[14] ||= [p("div", { class: "ov-skeleton-pulse" }, null, -1), p("div", { class: "ov-skeleton-grid" }, [
				p("i"),
				p("i"),
				p("i"),
				p("i")
			], -1)]])) : s("", !0),
			v(_) ? (t(), b("nav", je, [(t(!0), b(l, null, i(Ce.value, (e) => (t(), b("button", {
				key: e.id,
				type: "button",
				class: h(["ov-pulse-item", [`is-${e.tone}`, { "is-zero": e.value === "0" }]]),
				title: `${e.label} · ${e.hint}`,
				onClick: (t) => $(e.tab)
			}, [p("span", Ne, [n[15] ||= p("i", { "aria-hidden": "true" }, null, -1), x(f(e.label), 1)]), p("span", Pe, [p("strong", null, f(e.badge), 1)])], 10, Me))), 128))])) : s("", !0),
			o(Y, { state: Ut.value }, null, 8, ["state"]),
			v(_) ? (t(), b("div", Fe, [
				p("article", Ie, [
					p("header", Z, [n[17] ||= c("<div class=\"ov-card-title\" data-v-0fbfb63f><span class=\"ov-icon\" data-v-0fbfb63f><svg viewBox=\"0 0 24 24\" aria-hidden=\"true\" data-v-0fbfb63f><rect x=\"3\" y=\"5\" width=\"18\" height=\"14\" rx=\"2\" data-v-0fbfb63f></rect><path d=\"m3 7 9 6 9-6\" data-v-0fbfb63f></path></svg></span><div data-v-0fbfb63f><h3 data-v-0fbfb63f>邮箱池</h3><p data-v-0fbfb63f>本地库存与来源</p></div></div>", 1), p("button", {
						type: "button",
						class: "ov-link",
						"data-overview-action": "email",
						onClick: n[2] ||= (e) => $("outlook")
					}, [...n[16] ||= [x("管理", -1), p("svg", {
						viewBox: "0 0 24 24",
						"aria-hidden": "true"
					}, [p("path", { d: "m9 6 6 6-6 6" })], -1)]])]),
					p("div", Le, [
						p("strong", { class: h({ "is-danger": R.value === "warn" }) }, f(le.value), 3),
						n[18] ||= p("span", null, "可用", -1),
						R.value === "ok" ? s("", !0) : (t(), b("em", {
							key: 0,
							class: h(["ov-chip", `is-${R.value}`])
						}, f(fe.value), 3))
					]),
					p("div", Q, [
						p("div", null, [n[19] ||= p("span", null, "邮箱总量", -1), p("strong", null, f(M(L.value)), 1)]),
						p("div", null, [n[20] ||= p("span", null, "已使用", -1), p("strong", null, f(M(ue.value)), 1)]),
						p("div", null, [n[21] ||= p("span", null, "停用 / 失败", -1), p("strong", null, f(M(de.value)), 1)])
					]),
					oe.value.length ? (t(), b("ul", Re, [(t(!0), b(l, null, i(oe.value, (e) => (t(), b("li", { key: e.source }, [p("div", ze, [p("span", null, f(e.label), 1), p("small", null, f(N(e.available) === 0 ? "已用尽" : `可用 ${M(e.available)}`) + " / " + f(M(e.total)), 1)]), p("div", { class: h(["ov-bar", { "is-spent": N(e.available) === 0 && N(e.total) > 0 }]) }, [p("i", { style: u({ width: P(e.available, e.total) + "%" }) }, null, 4)], 2)]))), 128))])) : (t(), b("p", Be, "还没有可统计的邮箱库存。")),
					se.value ? (t(), b("p", Ve, "另有 " + f(se.value) + " 个来源暂无库存 · 仅统计本地库存", 1)) : (t(), b("p", He, "仅统计本地库存，用完后需手动导入"))
				]),
				p("article", Ue, [
					p("header", We, [n[23] ||= c("<div class=\"ov-card-title\" data-v-0fbfb63f><span class=\"ov-icon\" data-v-0fbfb63f><svg viewBox=\"0 0 24 24\" aria-hidden=\"true\" data-v-0fbfb63f><path d=\"M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2\" data-v-0fbfb63f></path><circle cx=\"9\" cy=\"7\" r=\"4\" data-v-0fbfb63f></circle><path d=\"M22 21v-2a4 4 0 0 0-3-3.9\" data-v-0fbfb63f></path></svg></span><div data-v-0fbfb63f><h3 data-v-0fbfb63f>账号</h3><p data-v-0fbfb63f>账号资产</p></div></div>", 1), p("button", {
						type: "button",
						class: "ov-link",
						"data-overview-action": "accounts",
						onClick: n[3] ||= (e) => $("accounts")
					}, [...n[22] ||= [x("管理", -1), p("svg", {
						viewBox: "0 0 24 24",
						"aria-hidden": "true"
					}, [p("path", { d: "m9 6 6 6-6 6" })], -1)]])]),
					p("div", Ge, [p("strong", null, f(M(F.value.active)), 1), n[24] ||= p("span", null, "活跃账号", -1)]),
					p("div", Ke, [p("i", {
						class: "is-active",
						style: u({ width: P(F.value.active, F.value.total) + "%" })
					}, null, 4), p("i", {
						class: "is-idle",
						style: u({ width: P(F.value.archived, F.value.total) + "%" })
					}, null, 4)]),
					p("div", qe, [p("span", null, [n[25] ||= p("i", { style: { background: "#5b5ce2" } }, null, -1), x("活跃 " + f(M(F.value.active)), 1)]), p("span", null, [n[26] ||= p("i", { style: { background: "#d7dbe5" } }, null, -1), x("归档 " + f(M(F.value.archived)), 1)])]),
					p("div", Je, [p("div", null, [n[27] ||= p("span", null, "账号总数", -1), p("strong", null, f(M(F.value.total)), 1)]), p("div", null, [n[28] ||= p("span", null, "Codex 就绪", -1), p("strong", null, f(M(F.value.codex_ready)), 1)])]),
					p("div", Ye, [
						n[29] ||= p("span", null, "Codex 就绪率", -1),
						p("div", Xe, [p("i", { style: u({ width: P(F.value.codex_ready, F.value.active) + "%" }) }, null, 4)]),
						p("strong", null, f(P(F.value.codex_ready, F.value.active)) + "%", 1)
					])
				]),
				p("article", Ze, [
					p("header", Qe, [n[31] ||= c("<div class=\"ov-card-title\" data-v-0fbfb63f><span class=\"ov-icon\" data-v-0fbfb63f><svg viewBox=\"0 0 24 24\" aria-hidden=\"true\" data-v-0fbfb63f><rect x=\"3\" y=\"11\" width=\"18\" height=\"10\" rx=\"2\" data-v-0fbfb63f></rect><path d=\"M7 11V7a5 5 0 0 1 10 0v4\" data-v-0fbfb63f></path></svg></span><div data-v-0fbfb63f><h3 data-v-0fbfb63f>Codex</h3><p data-v-0fbfb63f>授权凭证</p></div></div>", 1), p("button", {
						type: "button",
						class: "ov-link",
						"data-overview-action": "codex",
						onClick: n[4] ||= (e) => $("codex")
					}, [...n[30] ||= [x("查看", -1), p("svg", {
						viewBox: "0 0 24 24",
						"aria-hidden": "true"
					}, [p("path", { d: "m9 6 6 6-6 6" })], -1)]])]),
					p("div", $e, [
						p("strong", null, f(M(z.value.total)), 1),
						n[32] ||= p("span", null, "已导出凭证", -1),
						pe.value === "warn" ? (t(), b("em", et, "待导出")) : s("", !0)
					]),
					p("div", tt, [n[33] ||= p("span", null, "导出进度", -1), p("small", null, f(M(z.value.exported)) + " / " + f(M(z.value.total)), 1)]),
					p("div", nt, [p("i", { style: u({ width: P(z.value.exported, z.value.total) + "%" }) }, null, 4)]),
					p("div", rt, [
						p("div", null, [n[34] ||= p("span", null, "已导出", -1), p("strong", null, f(M(z.value.exported)), 1)]),
						p("div", null, [n[35] ||= p("span", null, "待导出", -1), p("strong", null, f(M(z.value.pending)), 1)]),
						p("div", null, [n[36] ||= p("span", null, "账号就绪", -1), p("strong", null, f(M(F.value.codex_ready)), 1)])
					]),
					p("p", it, "账号 Codex 就绪 " + f(M(F.value.codex_ready)) + " · 覆盖 " + f(P(F.value.codex_ready, F.value.active)) + "% 活跃账号", 1)
				]),
				p("article", at, [
					p("header", ot, [n[38] ||= c("<div class=\"ov-card-title\" data-v-0fbfb63f><span class=\"ov-icon\" data-v-0fbfb63f><svg viewBox=\"0 0 24 24\" aria-hidden=\"true\" data-v-0fbfb63f><path d=\"m12 3 1.9 5.1L19 10l-5.1 1.9L12 17l-1.9-5.1L5 10l5.1-1.9L12 3Z\" data-v-0fbfb63f></path><path d=\"M19 15.5 20 18l2.5 1-2.5 1L19 22l-1-2-2.5-1 2.5-1 1-2.5Z\" data-v-0fbfb63f></path></svg></span><div data-v-0fbfb63f><h3 data-v-0fbfb63f>提炼</h3><p data-v-0fbfb63f>提链工作台</p></div></div>", 1), p("button", {
						type: "button",
						class: "ov-link",
						"data-overview-action": "extract",
						onClick: n[5] ||= (e) => $("extract-workbench")
					}, [...n[37] ||= [x("工作台", -1), p("svg", {
						viewBox: "0 0 24 24",
						"aria-hidden": "true"
					}, [p("path", { d: "m9 6 6 6-6 6" })], -1)]])]),
					p("div", st, [
						p("strong", null, f(M(J.value.today_extracted)), 1),
						n[39] ||= p("span", null, "今日已提炼", -1),
						p("em", { class: h(["ov-chip", `is-${xe.value}`]) }, f(xe.value === "idle" ? "空闲" : "处理中"), 3)
					]),
					Se.value ? s("", !0) : (t(), b("div", ct, [
						p("div", null, [n[40] ||= p("span", null, "Plus 已确认", -1), p("strong", null, f(M(J.value.today_plus_confirmed)), 1)]),
						p("div", null, [n[41] ||= p("span", null, "处理中", -1), p("strong", null, f(M(J.value.processing)), 1)]),
						p("div", null, [n[42] ||= p("span", null, "待支付", -1), p("strong", null, f(M(J.value.awaiting_payment)), 1)])
					])),
					Se.value ? (t(), b("p", lt, "今日还没有提炼任务，进入工作台即可发起。")) : s("", !0),
					p("p", ut, f(Se.value ? "提链工作台空闲" : `累计 ${M(J.value.all)} 个提炼任务`), 1)
				]),
				p("article", dt, [p("header", ft, [n[44] ||= c("<div class=\"ov-card-title\" data-v-0fbfb63f><span class=\"ov-icon\" data-v-0fbfb63f><svg viewBox=\"0 0 24 24\" aria-hidden=\"true\" data-v-0fbfb63f><path d=\"M12 2 2 7l10 5 10-5-10-5Z\" data-v-0fbfb63f></path><path d=\"m2 12 10 5 10-5\" data-v-0fbfb63f></path><path d=\"m2 17 10 5 10-5\" data-v-0fbfb63f></path></svg></span><div data-v-0fbfb63f><h3 data-v-0fbfb63f>套餐</h3><p data-v-0fbfb63f>账号套餐分布</p></div></div>", 1), p("button", {
					type: "button",
					class: "ov-link",
					"data-overview-action": "plans",
					onClick: n[6] ||= (e) => $("accounts")
				}, [...n[43] ||= [x("账号", -1), p("svg", {
					viewBox: "0 0 24 24",
					"aria-hidden": "true"
				}, [p("path", { d: "m9 6 6 6-6 6" })], -1)]])]), B.value.length ? (t(), b(l, { key: 0 }, [p("div", pt, [p("strong", null, f(M(B.value.length)), 1), p("span", null, "种套餐 · " + f(M(he.value)) + " 个账号", 1)]), p("ul", mt, [(t(!0), b(l, null, i(B.value, (e) => (t(), b("li", { key: e.key }, [p("div", ht, [p("span", null, f(e.label), 1), p("small", null, f(M(e.count)) + " · " + f(P(e.count, he.value)) + "%", 1)]), p("div", gt, [p("i", { style: u({ width: Math.max(4, Math.round(e.count / me.value * 100)) + "%" }) }, null, 4)])]))), 128))])], 64)) : (t(), b("p", _t, "还没有可用的套餐数据。"))]),
				p("article", vt, [
					p("header", yt, [n[46] ||= c("<div class=\"ov-card-title\" data-v-0fbfb63f><span class=\"ov-icon\" data-v-0fbfb63f><svg viewBox=\"0 0 24 24\" aria-hidden=\"true\" data-v-0fbfb63f><circle cx=\"12\" cy=\"12\" r=\"9\" data-v-0fbfb63f></circle><path d=\"M3 12h18\" data-v-0fbfb63f></path><path d=\"M12 3c2.4 2.5 3.7 5.5 3.7 9s-1.3 6.5-3.7 9c-2.4-2.5-3.7-5.5-3.7-9S9.6 5.5 12 3Z\" data-v-0fbfb63f></path></svg></span><div data-v-0fbfb63f><h3 data-v-0fbfb63f>代理</h3><p data-v-0fbfb63f>网络出口</p></div></div>", 1), p("button", {
						type: "button",
						class: "ov-link",
						"data-overview-action": "proxy",
						onClick: n[7] ||= (e) => $("proxy-traffic")
					}, [...n[45] ||= [x("查看", -1), p("svg", {
						viewBox: "0 0 24 24",
						"aria-hidden": "true"
					}, [p("path", { d: "m9 6 6 6-6 6" })], -1)]])]),
					p("div", bt, [
						p("strong", null, f(M(K.value.active_leases)), 1),
						n[47] ||= p("span", null, "活跃出口", -1),
						p("em", xt, f(v(E)(K.value.platform)), 1)
					]),
					q.value.length ? (t(), b("ul", St, [(t(!0), b(l, null, i(q.value, (e, r) => (t(), b("li", { key: r }, [
						n[48] ||= p("i", { "aria-hidden": "true" }, null, -1),
						p("span", null, f(e.endpoint || e.exit_ip || "活跃出口"), 1),
						p("small", null, f(e.region || e.provider || ""), 1)
					]))), 128))])) : (t(), b("p", Ct, f(ye.value ? "注册代理未启用，当前没有活跃租约。" : `当前没有活跃的代理租约，新任务会走 ${v(E)(K.value.platform)}。`), 1)),
					q.value.length ? (t(), b("p", wt, [x(f(ye.value ? "注册代理未启用，已有租约仍保留" : `代理平台 ${v(E)(K.value.platform)}`), 1), ve.value ? (t(), b(l, { key: 0 }, [x(" · 另有 " + f(ve.value) + " 个活跃出口", 1)], 64)) : s("", !0)])) : s("", !0)
				]),
				p("article", Tt, [
					p("header", Et, [n[50] ||= c("<div class=\"ov-card-title\" data-v-0fbfb63f><span class=\"ov-icon\" data-v-0fbfb63f><svg viewBox=\"0 0 24 24\" aria-hidden=\"true\" data-v-0fbfb63f><path d=\"M9 5h11\" data-v-0fbfb63f></path><path d=\"M9 12h11\" data-v-0fbfb63f></path><path d=\"M9 19h11\" data-v-0fbfb63f></path><circle cx=\"4\" cy=\"5\" r=\"1\" data-v-0fbfb63f></circle><circle cx=\"4\" cy=\"12\" r=\"1\" data-v-0fbfb63f></circle><circle cx=\"4\" cy=\"19\" r=\"1\" data-v-0fbfb63f></circle></svg></span><div data-v-0fbfb63f><h3 data-v-0fbfb63f>任务</h3><p data-v-0fbfb63f>注册流水线与队列</p></div></div>", 1), p("button", {
						type: "button",
						class: "ov-link",
						"data-overview-action": "jobs",
						onClick: n[8] ||= (e) => $("tasks")
					}, [...n[49] ||= [x("任务中心", -1), p("svg", {
						viewBox: "0 0 24 24",
						"aria-hidden": "true"
					}, [p("path", { d: "m9 6 6 6-6 6" })], -1)]])]),
					p("div", Dt, [
						p("section", Ot, [n[54] ||= p("h4", null, "当前队列", -1), p("div", kt, [
							p("div", null, [n[51] ||= p("span", null, "运行中", -1), p("strong", null, f(M(H.value.running)), 1)]),
							p("div", null, [n[52] ||= p("span", null, "待处理", -1), p("strong", null, f(M(H.value.pending)), 1)]),
							p("div", null, [n[53] ||= p("span", null, "停止中", -1), p("strong", null, f(M(H.value.stopping)), 1)])
						])]),
						p("section", At, [p("h4", null, [n[55] ||= x("今日结果 ", -1), p("small", null, f(V.value.today), 1)]), p("div", jt, [
							p("div", null, [n[56] ||= p("span", null, "成功", -1), p("strong", Mt, f(M(U.value.success)), 1)]),
							p("div", null, [n[57] ||= p("span", null, "部分成功", -1), p("strong", Nt, f(M(U.value.partial_success)), 1)]),
							p("div", null, [n[58] ||= p("span", null, "失败", -1), p("strong", Pt, f(M(U.value.failed)), 1)])
						])]),
						p("section", Ft, [
							p("h4", null, [n[59] ||= x("累计结果 ", -1), p("small", null, f(M(V.value.total)) + " 个任务", 1)]),
							G.value.length ? (t(), b("div", It, [(t(!0), b(l, null, i(G.value, (e) => (t(), b("i", {
								key: e.key,
								style: u({
									width: e.value / Math.max(1, V.value.total) * 100 + "%",
									background: e.color
								})
							}, null, 4))), 128))])) : (t(), b("div", Lt)),
							p("div", Rt, [(t(!0), b(l, null, i(G.value, (e) => (t(), b("span", { key: e.key }, [p("i", { style: u({ background: e.color }) }, null, 4), x(f(e.label) + " " + f(M(e.value)), 1)]))), 128)), G.value.length ? s("", !0) : (t(), b("span", zt, "暂无累计结果"))])
						])
					]),
					ge.value ? (t(), b("p", Bt, "注册功能未启用，历史任务仍可查看。")) : s("", !0)
				])
			])) : s("", !0)
		], 2));
	}
}), [["__scopeId", "data-v-0fbfb63f"]]);
// src/api/dashboard.ts
async function Ht(e, t) {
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
function $(e = (e, t) => S(e, t), t) {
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
			let i = await Ht(r, e);
			if (typeof i != "object" || !i || !("ok" in i) || i.ok !== !0) throw new C("能力检查返回无效数据", 200);
			return i;
		}
	};
}
// src/dashboard.ts
function Ut(e, t = {}) {
	let n = _(Vt, {
		api: t.api || $(void 0, t.pendingCapabilities),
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
export { Ut as mountDashboard };
