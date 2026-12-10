import { C as e, F as t, H as n, K as r, L as i, M as a, S as o, _ as s, b as c, d as l, dt as u, h as d, j as f, lt as p, m, mt as h, n as g, o as _, pt as v, t as y, tt as b, v as x, x as S } from "./_plugin-vue_export-helper-DEroNXrJ.js";
import { r as C, t as w } from "./client-B5R_MNgP.js";
// src/features/dashboard/useDashboard.ts
var ee = 2e4;
function T(e) {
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
function E(e, t = {}) {
	let r = b(null), i = b({}), o = b(null), s = b(!1), c = b(""), l = b(null), u = b({ recentDataDays: 3 }), d = b(null), p = b(""), h = b(!1), g = b(""), _ = b(null), v = b(!!t.visible), y = b(!1), x, S, C, w, T, E = "", D = !1, O = !1, k = 0, A = 0, j = { recentDataDays: 3 }, M = (e) => e.recentDataDays === void 0 ? JSON.stringify([
		"custom",
		e.from || "",
		e.to || ""
	]) : JSON.stringify(["recent", e.recentDataDays]);
	function N(t) {
		if (O || !v.value || document.hidden || !e.registrationDaily) return Promise.resolve();
		let n = t === void 0 ? j : { ...t }, r = M(n);
		if (T && E === r) return T;
		j = n, u.value = n;
		let i = ++A;
		C?.abort(), C = new AbortController(), s.value = !0, c.value = "";
		let a = C.signal, f = (async () => {
			try {
				let t = await e.registrationDaily?.(n, a);
				if (i !== A || !v.value || document.hidden) return;
				if (!t || t.ok === !1) throw Error(t?.message || "每日注册统计读取失败");
				o.value = t, d.value = {
					from: typeof t.date_from == "string" ? t.date_from : void 0,
					to: typeof t.date_to == "string" ? t.date_to : void 0,
					...n.recentDataDays === void 0 ? {} : { recentDataDays: n.recentDataDays }
				}, p.value = r, l.value = typeof t.updated_at == "string" ? t.updated_at : (/* @__PURE__ */ new Date()).toISOString();
			} catch (e) {
				i === A && !String(e?.name || "").includes("Abort") && (c.value = e?.message || "每日注册统计读取失败");
			} finally {
				i === A && (s.value = !1, T = void 0);
			}
		})();
		return T = f, E = r, f;
	}
	function P(e) {
		O || v.value === !!e || (v.value = !!e, k++, A++, S?.abort(), C?.abort(), w = void 0, T = void 0, D = !1, v.value ? (F(), I(!0)) : (x && window.clearInterval(x), x = void 0, h.value = !1, s.value = !1, E = ""));
	}
	function F() {
		x && window.clearInterval(x), x = window.setInterval(() => void I(!0), ee);
	}
	function I(n = !1) {
		if (O || !v.value || document.hidden) return Promise.resolve();
		let a = n && y.value;
		if (w) return !a && D && (h.value = !0), w;
		N();
		let o = ++k;
		S?.abort(), S = new AbortController(), D = !0, a || (h.value = !0), n || (g.value = "");
		let s = S.signal, c = () => o === k && v.value && !document.hidden, l = (async () => {
			try {
				let n = await e.dashboard(s);
				if (!c()) return;
				r.value = n, y.value = !0, g.value = "", _.value = Date.now(), t.onReady?.();
			} catch (e) {
				c() && !String(e?.name || "").includes("Abort") && (g.value = e?.message || "总览加载失败");
			} finally {
				o === k && (D = !1, h.value = !1);
			}
		})(), u = (async () => {
			try {
				let n = await e.capabilities(s);
				if (!c() || n == null) return;
				i.value = n || {}, t.onCapabilities?.(i.value);
			} catch {}
		})(), d = Promise.allSettled([l, u]).then(() => {
			o === k && (w = void 0);
		});
		return w = d, d;
	}
	let te = () => {
		!document.hidden && v.value ? I(!0) : (k++, A++, S?.abort(), C?.abort(), w = void 0, T = void 0, E = "", D = !1, h.value = !1, s.value = !1);
	};
	a(() => {
		document.addEventListener("visibilitychange", te), v.value && (F(), I());
	}), f(() => {
		O = !0, v.value = !1, k++, A++, w = void 0, T = void 0, E = "", D = !1, h.value = !1, s.value = !1, document.removeEventListener("visibilitychange", te), S?.abort(), C?.abort(), x && window.clearInterval(x), x = void 0;
	}), n(() => t.visible, (e) => P(!!e));
	let L = m(() => !!r.value);
	return {
		data: r,
		caps: i,
		daily: o,
		dailyLoading: s,
		dailyError: c,
		dailyUpdatedAt: l,
		dailyRequestedRange: u,
		dailyDisplayedRange: d,
		dailyScopeCurrent: m(() => !o.value || !u.value || M(u.value) === p.value),
		loading: h,
		error: g,
		updatedAt: _,
		visible: v,
		hasData: L,
		load: I,
		loadDaily: N,
		setVisible: P
	};
}
// src/features/dashboard/DailyRegistrationStats.vue?vue&type=script&setup=true&lang.ts
var D = {
	class: "daily-stats",
	"aria-labelledby": "daily-registration-title"
}, O = { class: "daily-stats-head" }, k = { class: "daily-stats-meta" }, A = { "data-daily-range": "" }, j = {
	class: "daily-stats-controls",
	role: "group",
	"aria-label": "统计日期范围"
}, M = [
	"data-daily-range-3",
	"data-daily-range-7",
	"data-daily-range-30",
	"aria-pressed",
	"onClick"
], N = ["aria-pressed"], P = {
	key: 0,
	class: "daily-stats-error",
	"data-daily-error": "",
	role: "alert"
}, F = ["disabled"], I = {
	key: 1,
	class: "daily-stats-stale",
	"data-daily-stale": "",
	role: "status"
}, te = {
	key: 2,
	class: "daily-stats-loading",
	"aria-live": "polite"
}, L = {
	key: 0,
	class: "daily-chart-card"
}, R = { class: "daily-section-heading" }, ne = { class: "daily-chart-note" }, re = { key: 0 }, ie = { key: 1 }, ae = { key: 2 }, oe = { key: 3 }, z = { key: 4 }, se = {
	key: 0,
	class: "daily-legend",
	"aria-label": "图例"
}, ce = { key: 0 }, B = {
	class: "daily-chart-axis daily-chart-axis--left",
	"data-daily-axis": ""
}, le = { "aria-hidden": "true" }, V = { class: "daily-chart-scroll" }, ue = {
	class: "daily-chart-grid",
	"aria-hidden": "true"
}, H = {
	key: 0,
	class: "daily-share-overlay",
	"aria-hidden": "true"
}, de = {
	viewBox: "0 0 100 100",
	preserveAspectRatio: "none"
}, fe = ["points"], U = ["points"], pe = ["data-daily-share-point", "title"], W = [
	"data-daily-bar",
	"aria-label",
	"title",
	"aria-pressed",
	"tabindex",
	"onClick",
	"onFocus",
	"onKeydown"
], G = { class: "daily-bar-head" }, me = { "data-daily-account-total": "" }, he = {
	key: 0,
	class: "is-empty"
}, ge = {
	key: 1,
	"data-daily-share-label": ""
}, K = {
	key: 2,
	class: "is-pending"
}, _e = {
	class: "daily-quantity-track",
	"aria-hidden": "true"
}, ve = ["data-daily-segment"], ye = { class: "daily-date-label" }, be = {
	key: 0,
	class: "daily-chart-axis daily-chart-axis--right",
	"data-daily-share-axis": ""
}, xe = { "aria-hidden": "true" }, Se = {
	key: 0,
	class: "daily-scroll-hint"
}, Ce = {
	key: 1,
	class: "daily-stats-empty"
}, q = {
	key: 2,
	class: "daily-stats-summary",
	"data-daily-summary": ""
}, we = { key: 0 }, Te = { key: 1 }, J = /*#__PURE__*/ y(/* @__PURE__ */ e({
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
		function Ee(e, t) {
			if (!e || typeof e != "object" || t === null || t < 0) return null;
			let n = e, r = E.map((e) => J(n[e.key]));
			return r.some((e) => e === null || e < 0) || r.reduce((e, t) => e + (t ?? 0), 0) !== t ? null : E.map((e, t) => ({
				...e,
				count: r[t]
			}));
		}
		function De(e) {
			return Ee(e.promotion_presence, J(e.accounts_total));
		}
		function Oe(e) {
			return Math.max(0, Math.min(100, (e ?? 0) / Ne.value * 100));
		}
		function ke(e) {
			let t = [`${e.row.date}，账号总数 ${Y(e.total)}`];
			return e.segments.length ? (t.push(...e.segments.map((e) => `${e.label} ${Y(e.count)} 个，占比 ${X(e.percent)}`)), t.push(`优惠占比 ${X(e.share)}`)) : t.push("优惠数据待查"), t.push("点击选择日期"), t.join("，");
		}
		function Ae(e) {
			let t = J(e.accounts_total);
			return t !== null && t > 0;
		}
		let Z = m(() => g.value.filter(Ae).map((e, t) => {
			let n = J(e.accounts_total), r = De(e), i = r && n !== null && n > 0 ? r.map((e) => ({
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
		}), Q = m(() => Ie.value.length > 0), ze = m(() => g.value.length - Z.value.length), $ = m(() => {
			let e = a.state.data?.summary;
			if (!e) return null;
			let t = J(e.accounts_total), n = Ee(e.promotion_presence, t), r = n?.find((e) => e.key === "eligible")?.count ?? null;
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
		}, { immediate: !0 }), (n, a) => (t(), x("section", D, [
			d("header", O, [d("div", null, [a[3] ||= d("h2", { id: "daily-registration-title" }, "每日账号注册与优惠", -1), d("p", null, "北京时间 · " + h(w.value) + " · 包含归档账号", 1)]), d("div", k, [d("span", A, h(C.value), 1), d("span", null, h(ee.value), 1)])]),
			d("div", j, [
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
				}, "最近 " + h(e) + " 个有数据日", 11, M)), 64)),
				d("button", {
					type: "button",
					"data-daily-range-custom": "",
					class: u({ active: o.value === "custom" }),
					"aria-pressed": o.value === "custom",
					onClick: Ue
				}, "自定义", 10, N),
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
			e.state.error ? (t(), x("div", P, [d("span", null, h(T.value), 1), d("button", {
				type: "button",
				"data-daily-retry": "",
				disabled: e.state.loading,
				onClick: a[2] ||= (t) => e.state.load()
			}, "重试", 8, F)])) : s("", !0),
			e.state.data && !e.state.scopeCurrent ? (t(), x("div", I, h(e.state.loading ? "正在读取新日期范围，当前仍显示上一成功范围。" : "新日期范围读取失败，当前仍显示上一成功范围，请重试。"), 1)) : s("", !0),
			e.state.loading && !e.state.data ? (t(), x("div", te, "正在读取每日账号与优惠统计…")) : e.state.data ? (t(), x(l, { key: 3 }, [Z.value.length ? (t(), x("div", L, [
				d("div", R, [d("div", null, [a[7] ||= d("h3", { id: "daily-combined-title" }, "每日账号数与优惠占比", -1), d("p", ne, [
					d("span", null, [a[6] ||= S("柱形：账号数", -1), Re.value.length ? (t(), x(l, { key: 0 }, [S("（按优惠拆分）")], 64)) : s("", !0)]),
					Q.value ? (t(), x("span", re, "柱顶：账号数 / 优惠占比")) : (t(), x("span", ie, "柱顶：账号数")),
					Q.value ? (t(), x("span", ae, "折线：优惠占比")) : s("", !0),
					Q.value ? (t(), x("span", oe, "占比 = 有优惠 ÷ 总账号")) : s("", !0),
					ze.value > 0 ? (t(), x("span", z, "仅显示有账号的日期")) : s("", !0)
				])]), Re.value.length || Q.value ? (t(), x("div", se, [(t(!0), x(l, null, i(Re.value, (e) => (t(), x("span", { key: e.key }, [d("i", { style: v({ background: e.color }) }, null, 4), S(h(e.label), 1)]))), 128)), Q.value ? (t(), x("span", ce, [...a[8] ||= [d("i", { class: "is-line" }, null, -1), S("优惠占比", -1)]])) : s("", !0)])) : s("", !0)]),
				d("div", {
					class: u(["daily-combo-chart", { "has-share": Q.value }]),
					role: "group",
					"aria-label": "每日账号数与优惠占比组合图"
				}, [
					d("div", B, [a[9] ||= d("span", null, "账号数", -1), d("div", le, [(t(!0), x(l, null, i(Pe.value, (e) => (t(), x("span", {
						key: e,
						"data-daily-axis-tick": ""
					}, h(Y(e)), 1))), 128))])]),
					d("div", V, [d("div", {
						class: "daily-quantity-plot",
						style: v({
							gridTemplateColumns: `repeat(${Z.value.length},minmax(76px,1fr))`,
							minWidth: `${Z.value.length * 80}px`
						})
					}, [
						d("div", ue, [(t(!0), x(l, null, i(Pe.value, (e) => (t(), x("i", { key: e }))), 128))]),
						Q.value ? (t(), x("div", H, [(t(), x("svg", de, [(t(!0), x(l, null, i(Le.value, (e, n) => (t(), x(l, { key: n }, [d("polyline", {
							class: "daily-share-line-halo",
							points: e,
							"vector-effect": "non-scaling-stroke"
						}, null, 8, fe), d("polyline", {
							class: "daily-share-line",
							points: e,
							"vector-effect": "non-scaling-stroke"
						}, null, 8, U)], 64))), 128))])), (t(!0), x(l, null, i(Ie.value, (e) => (t(), x("i", {
							key: e.date,
							"data-daily-share-point": e.date,
							class: "daily-share-dot",
							style: v({
								left: `${e.left}%`,
								top: `${e.top}%`
							}),
							title: `${e.date} 有优惠 ${X(e.share)}`
						}, null, 12, pe))), 128))])) : s("", !0),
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
							d("span", G, [d("strong", me, h(Y(e.total)), 1), e.total === 0 ? (t(), x("em", he, "无账号")) : e.share === null ? (t(), x("em", K, "待确认")) : (t(), x("em", ge, h(X(e.share)), 1))]),
							d("span", _e, [e.segments.length ? (t(), x("span", {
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
							}, null, 12, ve))), 128))], 4)) : (t(), x("span", {
								key: 1,
								class: "daily-stack daily-stack--neutral",
								"data-daily-quantity": "",
								"data-daily-neutral": "",
								style: v({ height: `${Oe(e.total)}%` })
							}, null, 4))]),
							d("span", ye, h(e.row.date.slice(5)), 1)
						], 42, W))), 128))
					], 4)]),
					Q.value ? (t(), x("div", be, [a[10] ||= d("span", null, "优惠占比", -1), d("div", xe, [(t(), x(l, null, i(Fe, (e) => d("span", { key: e }, h(e) + "%", 1)), 64))])])) : s("", !0)
				], 2),
				Z.value.length > 3 ? (t(), x("p", Se, "左右滑动查看全部日期")) : s("", !0)
			])) : (t(), x("p", Ce, "所选日期暂无账号统计。")), $.value ? (t(), x("div", q, [a[11] ||= d("strong", null, "区间汇总", -1), $.value.values ? (t(), x("span", we, "账号 " + h(Y($.value.total)) + " · 有优惠 " + h(Y($.value.values[0]?.count)) + "（" + h(X($.value.share)) + "） · 无优惠 " + h(Y($.value.values[1]?.count)) + " · 待确认 " + h(Y($.value.values[2]?.count)), 1)) : (t(), x("span", Te, "账号 " + h(Y($.value.total)) + " · 优惠数据待查", 1))])) : s("", !0)], 64)) : s("", !0)
		]));
	}
}), [["__scopeId", "data-v-fa55d09b"]]), Y = { class: "ov-section-head" }, X = { class: "ov-section-actions" }, Ee = { class: "ov-updated" }, De = ["disabled"], Oe = {
	key: 0,
	class: "ov-error",
	role: "alert"
}, ke = {
	key: 1,
	class: "ov-alerts",
	"aria-label": "需要关注"
}, Ae = ["onClick"], Z = {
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
}, Le = { class: "ov-card-head" }, Re = { class: "ov-figure" }, Q = { class: "ov-mini-grid ov-mini-grid--3" }, ze = {
	key: 0,
	class: "ov-bars"
}, $ = { class: "ov-bar-label" }, Be = {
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
	class: "ov-card ov-card--plans",
	"data-overview-card": "plans",
	style: {
		"--accent": "#8b5cf6",
		"--accent-soft": "#f3edff"
	}
}, ot = { class: "ov-card-head" }, st = { class: "ov-figure ov-figure--small" }, ct = { class: "ov-bars" }, lt = { class: "ov-bar-label" }, ut = { class: "ov-bar" }, dt = {
	key: 1,
	class: "ov-empty"
}, ft = {
	class: "ov-card ov-card--proxy",
	"data-overview-card": "proxy",
	style: {
		"--accent": "#0e9aa7",
		"--accent-soft": "#e6f6f7"
	}
}, pt = { class: "ov-card-head" }, mt = { class: "ov-figure" }, ht = { class: "ov-chip" }, gt = {
	key: 0,
	class: "ov-lease-list"
}, _t = {
	key: 1,
	class: "ov-empty"
}, vt = {
	key: 2,
	class: "ov-foot"
}, yt = {
	class: "ov-card ov-card--jobs",
	"data-overview-card": "jobs",
	style: {
		"--accent": "#475569",
		"--accent-soft": "#eef1f5"
	}
}, bt = { class: "ov-card-head" }, xt = { class: "ov-task-columns" }, St = { class: "ov-task-block" }, Ct = { class: "ov-mini-grid ov-mini-grid--3" }, wt = { class: "ov-task-block" }, Tt = { class: "ov-mini-grid ov-mini-grid--3" }, Et = { class: "is-ok" }, Dt = { class: "is-warn" }, Ot = { class: "is-danger" }, kt = { class: "ov-task-block ov-task-block--wide" }, At = {
	key: 0,
	class: "ov-stack",
	"aria-hidden": "true"
}, jt = {
	key: 1,
	class: "ov-stack ov-stack--empty",
	"aria-hidden": "true"
}, Mt = { class: "ov-stack-legend" }, Nt = {
	key: 0,
	class: "ov-stack-empty-text"
}, Pt = {
	key: 0,
	class: "ov-foot"
}, Ft = /*#__PURE__*/ y(/* @__PURE__ */ e({
	__name: "DashboardPage",
	props: {
		api: {},
		deps: {}
	},
	setup(e, { expose: n }) {
		let r = e, f = E(r.api, r.deps), { data: g, caps: _, daily: y, dailyLoading: C, dailyError: w, dailyUpdatedAt: ee, dailyRequestedRange: D, dailyDisplayedRange: O, dailyScopeCurrent: k, loading: A, error: j, updatedAt: M } = f, N = b(!1);
		a(() => {
			N.value = !0;
		});
		let P = (e) => new Intl.NumberFormat("zh-CN").format(Number(e || 0)), F = (e) => Number(e || 0), I = (e, t) => {
			let n = F(t);
			return n > 0 ? Math.max(0, Math.min(100, Math.round(F(e) / n * 100))) : 0;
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
		})[e] || e, L = m(() => g.value?.accounts || {}), R = m(() => g.value?.email?.supply || {}), ne = m(() => (Array.isArray(R.value?.sources) ? R.value.sources : Array.isArray(g.value?.email?.sources) ? g.value.email.sources : []).filter((e) => e?.kind === "local_pool")), re = m(() => ne.value.filter((e) => F(e.total) > 0 || F(e.available) > 0)), ie = m(() => Math.max(0, ne.value.length - re.value.length)), ae = m(() => R.value?.status === "error" ? "读取失败" : F(R.value?.available)), oe = m(() => R.value?.status === "error" ? "—" : P(ae.value)), z = m(() => F(R.value?.total)), se = m(() => F(R.value?.used)), ce = m(() => F(R.value?.failed) + F(R.value?.disabled)), B = m(() => R.value?.status === "error" ? "danger" : z.value > 0 && F(R.value?.available) === 0 ? "warn" : F(R.value?.available) > 0 ? "ok" : "idle"), le = m(() => R.value?.status === "error" ? "读取失败" : z.value === 0 ? "未配置" : F(R.value?.available) === 0 ? "库存耗尽" : "库存正常"), V = m(() => g.value?.codex || {}), ue = m(() => F(V.value.pending) > 0 ? "warn" : F(V.value.total) > 0 ? "ok" : "idle"), H = m(() => Object.entries(L.value?.plans || {}).map(([e, t]) => ({
			key: e,
			label: te(e),
			count: F(t)
		})).sort((e, t) => t.count - e.count)), de = m(() => Math.max(1, ...H.value.map((e) => e.count))), fe = m(() => H.value.reduce((e, t) => e + t.count, 0)), U = m(() => g.value?.jobs || {}), pe = m(() => _.value?.features?.register?.enabled === !1), W = m(() => ({ ...U.value?.counts || {} })), G = m(() => ({ ...U.value?.today_counts || {} })), me = m(() => F(W.value.pending) + F(W.value.running) + F(W.value.stopping));
		m(() => F(G.value.success) + F(G.value.partial_success) + F(G.value.failed));
		let he = m(() => [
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
		].filter((e) => e.value > 0)), ge = m(() => me.value > 0 ? "active" : F(G.value.failed) > 0 ? "warn" : "idle"), K = m(() => g.value?.proxy || {}), _e = m(() => Array.isArray(K.value.leases) ? K.value.leases.slice(0, 3) : []), ve = m(() => Math.max(0, F(K.value.active_leases) - _e.value.length)), ye = m(() => _.value?.proxy?.registration?.enabled === !1), be = m(() => F(K.value.active_leases) > 0 ? "ok" : "idle"), xe = m(() => [
			{
				id: "email",
				label: "邮箱",
				value: oe.value,
				badge: R.value?.status === "error" ? "读取失败" : F(R.value?.available) === 0 ? "库存耗尽" : `${oe.value} 可用`,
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
				tone: ue.value,
				tab: "codex"
			},
			{
				id: "plans",
				label: "套餐",
				value: P(H.value.length),
				badge: `${P(H.value.length)} 类`,
				hint: `${P(fe.value)} 个已归类`,
				tone: "ok",
				tab: "accounts"
			},
			{
				id: "proxy",
				label: "代理",
				value: P(K.value.active_leases),
				badge: F(K.value.active_leases) > 0 ? `${P(K.value.active_leases)} 出口` : T(K.value.platform),
				hint: T(K.value.platform),
				tone: be.value,
				tab: "proxy-traffic"
			},
			{
				id: "jobs",
				label: "任务",
				value: P(me.value),
				badge: me.value > 0 ? `运行 ${P(me.value)}` : F(G.value.failed) > 0 ? `异常 ${P(G.value.failed)}` : "空闲",
				hint: `累计 ${P(U.value.total)}`,
				tone: ge.value,
				tab: "tasks"
			}
		]), Se = m(() => {
			let e = [];
			return R.value?.status === "error" ? e.push({
				tone: "danger",
				text: "邮箱池统计读取失败，暂时无法判断可用库存。",
				tab: "outlook",
				label: "检查邮箱池"
			}) : z.value > 0 && F(R.value?.available) === 0 && e.push({
				tone: "warning",
				text: `邮箱池已用完（已用 ${P(se.value)} / 邮箱总量 ${P(z.value)}），新的注册任务取不到邮箱。`,
				tab: "outlook",
				label: "添加邮箱库存"
			}), e.slice(0, 2);
		}), Ce = m(() => M.value ? `数据更新 ${new Date(M.value).toLocaleTimeString("zh-CN", { hour12: !1 })}` : A.value ? "正在读取…" : "尚未读取"), q = (e) => r.deps.onNavigate?.(e), we = m(() => ({
			data: y.value,
			loading: C.value,
			error: w.value,
			updatedAt: ee.value,
			requestedRange: D.value,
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
			d("div", Y, [d("div", X, [d("span", Ee, [n[8] ||= d("i", { "aria-hidden": "true" }, null, -1), S(h(Ce.value), 1)]), d("button", {
				type: "button",
				class: "ov-refresh ui-refresh-button",
				disabled: p(A),
				onClick: n[0] ||= (e) => p(f).load()
			}, [n[9] ||= d("svg", {
				viewBox: "0 0 24 24",
				"aria-hidden": "true"
			}, [d("path", { d: "M20 11a8 8 0 1 0-2.3 6.7" }), d("path", { d: "M20 4v7h-7" })], -1), S(" " + h(p(A) ? "刷新中" : "刷新"), 1)], 8, De)])]),
			p(j) ? (t(), x("div", Oe, [d("div", null, [n[10] ||= d("strong", null, "总览加载失败", -1), d("span", null, h(p(j)), 1)]), d("button", {
				type: "button",
				onClick: n[1] ||= (e) => p(f).load()
			}, "重试")])) : s("", !0),
			Se.value.length ? (t(), x("section", ke, [(t(!0), x(l, null, i(Se.value, (e) => (t(), x("article", {
				key: e.text,
				class: u(["ov-alert", `is-${e.tone}`])
			}, [
				n[11] ||= d("svg", {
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
					onClick: (t) => q(e.tab)
				}, h(e.label), 9, Ae)
			], 2))), 128))])) : s("", !0),
			!p(g) && p(A) ? (t(), x("section", Z, [...n[12] ||= [d("div", { class: "ov-skeleton-pulse" }, null, -1), d("div", { class: "ov-skeleton-grid" }, [
				d("i"),
				d("i"),
				d("i"),
				d("i")
			], -1)]])) : s("", !0),
			p(g) ? (t(), x("nav", je, [(t(!0), x(l, null, i(xe.value, (e) => (t(), x("button", {
				key: e.id,
				type: "button",
				class: u(["ov-pulse-item", [`is-${e.tone}`, { "is-zero": e.value === "0" }]]),
				title: `${e.label} · ${e.hint}`,
				onClick: (t) => q(e.tab)
			}, [d("span", Ne, [n[13] ||= d("i", { "aria-hidden": "true" }, null, -1), S(h(e.label), 1)]), d("span", Pe, [d("strong", null, h(e.badge), 1)])], 10, Me))), 128))])) : s("", !0),
			o(J, { state: we.value }, null, 8, ["state"]),
			p(g) ? (t(), x("div", Fe, [
				d("article", Ie, [
					d("header", Le, [n[15] ||= c("<div class=\"ov-card-title\" data-v-d1a3080e><span class=\"ov-icon\" data-v-d1a3080e><svg viewBox=\"0 0 24 24\" aria-hidden=\"true\" data-v-d1a3080e><rect x=\"3\" y=\"5\" width=\"18\" height=\"14\" rx=\"2\" data-v-d1a3080e></rect><path d=\"m3 7 9 6 9-6\" data-v-d1a3080e></path></svg></span><div data-v-d1a3080e><h3 data-v-d1a3080e>邮箱池</h3><p data-v-d1a3080e>本地库存与来源</p></div></div>", 1), d("button", {
						type: "button",
						class: "ov-link",
						"data-overview-action": "email",
						onClick: n[2] ||= (e) => q("outlook")
					}, [...n[14] ||= [S("管理", -1), d("svg", {
						viewBox: "0 0 24 24",
						"aria-hidden": "true"
					}, [d("path", { d: "m9 6 6 6-6 6" })], -1)]])]),
					d("div", Re, [
						d("strong", { class: u({ "is-danger": B.value === "warn" }) }, h(oe.value), 3),
						n[16] ||= d("span", null, "可用", -1),
						B.value === "ok" ? s("", !0) : (t(), x("em", {
							key: 0,
							class: u(["ov-chip", `is-${B.value}`])
						}, h(le.value), 3))
					]),
					d("div", Q, [
						d("div", null, [n[17] ||= d("span", null, "邮箱总量", -1), d("strong", null, h(P(z.value)), 1)]),
						d("div", null, [n[18] ||= d("span", null, "已使用", -1), d("strong", null, h(P(se.value)), 1)]),
						d("div", null, [n[19] ||= d("span", null, "停用 / 失败", -1), d("strong", null, h(P(ce.value)), 1)])
					]),
					re.value.length ? (t(), x("ul", ze, [(t(!0), x(l, null, i(re.value, (e) => (t(), x("li", { key: e.source }, [d("div", $, [d("span", null, h(e.label), 1), d("small", null, h(F(e.available) === 0 ? "已用尽" : `可用 ${P(e.available)}`) + " / " + h(P(e.total)), 1)]), d("div", { class: u(["ov-bar", { "is-spent": F(e.available) === 0 && F(e.total) > 0 }]) }, [d("i", { style: v({ width: I(e.available, e.total) + "%" }) }, null, 4)], 2)]))), 128))])) : (t(), x("p", Be, "还没有可统计的邮箱库存。")),
					ie.value ? (t(), x("p", Ve, "另有 " + h(ie.value) + " 个来源暂无库存 · 仅统计本地库存", 1)) : (t(), x("p", He, "仅统计本地库存，用完后需手动导入"))
				]),
				d("article", Ue, [
					d("header", We, [n[21] ||= c("<div class=\"ov-card-title\" data-v-d1a3080e><span class=\"ov-icon\" data-v-d1a3080e><svg viewBox=\"0 0 24 24\" aria-hidden=\"true\" data-v-d1a3080e><path d=\"M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2\" data-v-d1a3080e></path><circle cx=\"9\" cy=\"7\" r=\"4\" data-v-d1a3080e></circle><path d=\"M22 21v-2a4 4 0 0 0-3-3.9\" data-v-d1a3080e></path></svg></span><div data-v-d1a3080e><h3 data-v-d1a3080e>账号</h3><p data-v-d1a3080e>账号资产</p></div></div>", 1), d("button", {
						type: "button",
						class: "ov-link",
						"data-overview-action": "accounts",
						onClick: n[3] ||= (e) => q("accounts")
					}, [...n[20] ||= [S("管理", -1), d("svg", {
						viewBox: "0 0 24 24",
						"aria-hidden": "true"
					}, [d("path", { d: "m9 6 6 6-6 6" })], -1)]])]),
					d("div", Ge, [d("strong", null, h(P(L.value.active)), 1), n[22] ||= d("span", null, "活跃账号", -1)]),
					d("div", Ke, [d("i", {
						class: "is-active",
						style: v({ width: I(L.value.active, L.value.total) + "%" })
					}, null, 4), d("i", {
						class: "is-idle",
						style: v({ width: I(L.value.archived, L.value.total) + "%" })
					}, null, 4)]),
					d("div", qe, [d("span", null, [n[23] ||= d("i", { style: { background: "#5b5ce2" } }, null, -1), S("活跃 " + h(P(L.value.active)), 1)]), d("span", null, [n[24] ||= d("i", { style: { background: "#d7dbe5" } }, null, -1), S("归档 " + h(P(L.value.archived)), 1)])]),
					d("div", Je, [d("div", null, [n[25] ||= d("span", null, "账号总数", -1), d("strong", null, h(P(L.value.total)), 1)]), d("div", null, [n[26] ||= d("span", null, "Codex 就绪", -1), d("strong", null, h(P(L.value.codex_ready)), 1)])]),
					d("div", Ye, [
						n[27] ||= d("span", null, "Codex 就绪率", -1),
						d("div", Xe, [d("i", { style: v({ width: I(L.value.codex_ready, L.value.active) + "%" }) }, null, 4)]),
						d("strong", null, h(I(L.value.codex_ready, L.value.active)) + "%", 1)
					])
				]),
				d("article", Ze, [
					d("header", Qe, [n[29] ||= c("<div class=\"ov-card-title\" data-v-d1a3080e><span class=\"ov-icon\" data-v-d1a3080e><svg viewBox=\"0 0 24 24\" aria-hidden=\"true\" data-v-d1a3080e><rect x=\"3\" y=\"11\" width=\"18\" height=\"10\" rx=\"2\" data-v-d1a3080e></rect><path d=\"M7 11V7a5 5 0 0 1 10 0v4\" data-v-d1a3080e></path></svg></span><div data-v-d1a3080e><h3 data-v-d1a3080e>Codex</h3><p data-v-d1a3080e>授权凭证</p></div></div>", 1), d("button", {
						type: "button",
						class: "ov-link",
						"data-overview-action": "codex",
						onClick: n[4] ||= (e) => q("codex")
					}, [...n[28] ||= [S("查看", -1), d("svg", {
						viewBox: "0 0 24 24",
						"aria-hidden": "true"
					}, [d("path", { d: "m9 6 6 6-6 6" })], -1)]])]),
					d("div", $e, [
						d("strong", null, h(P(V.value.total)), 1),
						n[30] ||= d("span", null, "已导出凭证", -1),
						ue.value === "warn" ? (t(), x("em", et, "待导出")) : s("", !0)
					]),
					d("div", tt, [n[31] ||= d("span", null, "导出进度", -1), d("small", null, h(P(V.value.exported)) + " / " + h(P(V.value.total)), 1)]),
					d("div", nt, [d("i", { style: v({ width: I(V.value.exported, V.value.total) + "%" }) }, null, 4)]),
					d("div", rt, [
						d("div", null, [n[32] ||= d("span", null, "已导出", -1), d("strong", null, h(P(V.value.exported)), 1)]),
						d("div", null, [n[33] ||= d("span", null, "待导出", -1), d("strong", null, h(P(V.value.pending)), 1)]),
						d("div", null, [n[34] ||= d("span", null, "账号就绪", -1), d("strong", null, h(P(L.value.codex_ready)), 1)])
					]),
					d("p", it, "账号 Codex 就绪 " + h(P(L.value.codex_ready)) + " · 覆盖 " + h(I(L.value.codex_ready, L.value.active)) + "% 活跃账号", 1)
				]),
				d("article", at, [d("header", ot, [n[36] ||= c("<div class=\"ov-card-title\" data-v-d1a3080e><span class=\"ov-icon\" data-v-d1a3080e><svg viewBox=\"0 0 24 24\" aria-hidden=\"true\" data-v-d1a3080e><path d=\"M12 2 2 7l10 5 10-5-10-5Z\" data-v-d1a3080e></path><path d=\"m2 12 10 5 10-5\" data-v-d1a3080e></path><path d=\"m2 17 10 5 10-5\" data-v-d1a3080e></path></svg></span><div data-v-d1a3080e><h3 data-v-d1a3080e>套餐</h3><p data-v-d1a3080e>账号套餐分布</p></div></div>", 1), d("button", {
					type: "button",
					class: "ov-link",
					"data-overview-action": "plans",
					onClick: n[5] ||= (e) => q("accounts")
				}, [...n[35] ||= [S("账号", -1), d("svg", {
					viewBox: "0 0 24 24",
					"aria-hidden": "true"
				}, [d("path", { d: "m9 6 6 6-6 6" })], -1)]])]), H.value.length ? (t(), x(l, { key: 0 }, [d("div", st, [d("strong", null, h(P(H.value.length)), 1), d("span", null, "种套餐 · " + h(P(fe.value)) + " 个账号", 1)]), d("ul", ct, [(t(!0), x(l, null, i(H.value, (e) => (t(), x("li", { key: e.key }, [d("div", lt, [d("span", null, h(e.label), 1), d("small", null, h(P(e.count)) + " · " + h(I(e.count, fe.value)) + "%", 1)]), d("div", ut, [d("i", { style: v({ width: Math.max(4, Math.round(e.count / de.value * 100)) + "%" }) }, null, 4)])]))), 128))])], 64)) : (t(), x("p", dt, "还没有可用的套餐数据。"))]),
				d("article", ft, [
					d("header", pt, [n[38] ||= c("<div class=\"ov-card-title\" data-v-d1a3080e><span class=\"ov-icon\" data-v-d1a3080e><svg viewBox=\"0 0 24 24\" aria-hidden=\"true\" data-v-d1a3080e><circle cx=\"12\" cy=\"12\" r=\"9\" data-v-d1a3080e></circle><path d=\"M3 12h18\" data-v-d1a3080e></path><path d=\"M12 3c2.4 2.5 3.7 5.5 3.7 9s-1.3 6.5-3.7 9c-2.4-2.5-3.7-5.5-3.7-9S9.6 5.5 12 3Z\" data-v-d1a3080e></path></svg></span><div data-v-d1a3080e><h3 data-v-d1a3080e>代理</h3><p data-v-d1a3080e>网络出口</p></div></div>", 1), d("button", {
						type: "button",
						class: "ov-link",
						"data-overview-action": "proxy",
						onClick: n[6] ||= (e) => q("proxy-traffic")
					}, [...n[37] ||= [S("查看", -1), d("svg", {
						viewBox: "0 0 24 24",
						"aria-hidden": "true"
					}, [d("path", { d: "m9 6 6 6-6 6" })], -1)]])]),
					d("div", mt, [
						d("strong", null, h(P(K.value.active_leases)), 1),
						n[39] ||= d("span", null, "活跃出口", -1),
						d("em", ht, h(p(T)(K.value.platform)), 1)
					]),
					_e.value.length ? (t(), x("ul", gt, [(t(!0), x(l, null, i(_e.value, (e, r) => (t(), x("li", { key: r }, [
						n[40] ||= d("i", { "aria-hidden": "true" }, null, -1),
						d("span", null, h(e.endpoint || e.exit_ip || "活跃出口"), 1),
						d("small", null, h(e.region || e.provider || ""), 1)
					]))), 128))])) : (t(), x("p", _t, h(ye.value ? "注册代理未启用，当前没有活跃租约。" : `当前没有活跃的代理租约，新任务会走 ${p(T)(K.value.platform)}。`), 1)),
					_e.value.length ? (t(), x("p", vt, [S(h(ye.value ? "注册代理未启用，已有租约仍保留" : `代理平台 ${p(T)(K.value.platform)}`), 1), ve.value ? (t(), x(l, { key: 0 }, [S(" · 另有 " + h(ve.value) + " 个活跃出口", 1)], 64)) : s("", !0)])) : s("", !0)
				]),
				d("article", yt, [
					d("header", bt, [n[42] ||= c("<div class=\"ov-card-title\" data-v-d1a3080e><span class=\"ov-icon\" data-v-d1a3080e><svg viewBox=\"0 0 24 24\" aria-hidden=\"true\" data-v-d1a3080e><path d=\"M9 5h11\" data-v-d1a3080e></path><path d=\"M9 12h11\" data-v-d1a3080e></path><path d=\"M9 19h11\" data-v-d1a3080e></path><circle cx=\"4\" cy=\"5\" r=\"1\" data-v-d1a3080e></circle><circle cx=\"4\" cy=\"12\" r=\"1\" data-v-d1a3080e></circle><circle cx=\"4\" cy=\"19\" r=\"1\" data-v-d1a3080e></circle></svg></span><div data-v-d1a3080e><h3 data-v-d1a3080e>任务</h3><p data-v-d1a3080e>注册流水线与队列</p></div></div>", 1), d("button", {
						type: "button",
						class: "ov-link",
						"data-overview-action": "jobs",
						onClick: n[7] ||= (e) => q("tasks")
					}, [...n[41] ||= [S("任务中心", -1), d("svg", {
						viewBox: "0 0 24 24",
						"aria-hidden": "true"
					}, [d("path", { d: "m9 6 6 6-6 6" })], -1)]])]),
					d("div", xt, [
						d("section", St, [n[46] ||= d("h4", null, "当前队列", -1), d("div", Ct, [
							d("div", null, [n[43] ||= d("span", null, "运行中", -1), d("strong", null, h(P(W.value.running)), 1)]),
							d("div", null, [n[44] ||= d("span", null, "待处理", -1), d("strong", null, h(P(W.value.pending)), 1)]),
							d("div", null, [n[45] ||= d("span", null, "停止中", -1), d("strong", null, h(P(W.value.stopping)), 1)])
						])]),
						d("section", wt, [d("h4", null, [n[47] ||= S("今日结果 ", -1), d("small", null, h(U.value.today), 1)]), d("div", Tt, [
							d("div", null, [n[48] ||= d("span", null, "成功", -1), d("strong", Et, h(P(G.value.success)), 1)]),
							d("div", null, [n[49] ||= d("span", null, "部分成功", -1), d("strong", Dt, h(P(G.value.partial_success)), 1)]),
							d("div", null, [n[50] ||= d("span", null, "失败", -1), d("strong", Ot, h(P(G.value.failed)), 1)])
						])]),
						d("section", kt, [
							d("h4", null, [n[51] ||= S("累计结果 ", -1), d("small", null, h(P(U.value.total)) + " 个任务", 1)]),
							he.value.length ? (t(), x("div", At, [(t(!0), x(l, null, i(he.value, (e) => (t(), x("i", {
								key: e.key,
								style: v({
									width: e.value / Math.max(1, U.value.total) * 100 + "%",
									background: e.color
								})
							}, null, 4))), 128))])) : (t(), x("div", jt)),
							d("div", Mt, [(t(!0), x(l, null, i(he.value, (e) => (t(), x("span", { key: e.key }, [d("i", { style: v({ background: e.color }) }, null, 4), S(h(e.label) + " " + h(P(e.value)), 1)]))), 128)), he.value.length ? s("", !0) : (t(), x("span", Nt, "暂无累计结果"))])
						])
					]),
					pe.value ? (t(), x("p", Pt, "注册功能未启用，历史任务仍可查看。")) : s("", !0)
				])
			])) : s("", !0)
		], 2));
	}
}), [["__scopeId", "data-v-d1a3080e"]]);
// src/api/dashboard.ts
async function It(e, t) {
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
function Lt(e = (e, t) => C(e, t), t) {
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
			let i = await It(r, e);
			if (typeof i != "object" || !i || !("ok" in i) || i.ok !== !0) throw new w("能力检查返回无效数据", 200);
			return i;
		}
	};
}
// src/dashboard.ts
function Rt(e, t = {}) {
	let n = g(Ft, {
		api: t.api || Lt(void 0, t.pendingCapabilities),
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
export { Rt as mountDashboard };
