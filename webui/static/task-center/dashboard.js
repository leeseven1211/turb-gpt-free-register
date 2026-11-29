import { C as e, F as t, H as n, K as r, L as i, M as a, S as o, _ as s, b as c, d as l, dt as u, et as d, ft as f, h as p, j as m, lt as h, m as g, n as _, o as ee, st as v, t as y, v as b, x } from "./_plugin-vue_export-helper-BSZsFlS8.js";
import { r as S, t as C } from "./client-B5R_MNgP.js";
// src/features/dashboard/useDashboard.ts
var te = 2e4, w = (e) => Number(e || 0);
function ne(e) {
	return !e || typeof e != "object" || e.ok !== !0 ? null : {
		today_extracted: w(e.today_extracted),
		today_plus_confirmed: w(e.today_plus_confirmed),
		awaiting_payment: w(e.awaiting_payment),
		processing: w(e.processing),
		all: w(e.all),
		providers: Array.isArray(e.providers) ? e.providers.filter((e) => e && typeof e == "object") : []
	};
}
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
	let r = d(null), i = d(null), o = d({}), s = d(null), c = d(!1), l = d(""), u = d(null), f = d(null), p = d(null), h = d(!1), _ = d(""), ee = d(null), v = d(!!t.visible), y = d(!1), b, x, S, C, w, T = "", E = !1, D = !1, O = 0, k = 0, A = {};
	function j(t, n) {
		if (D || !v.value || document.hidden || !e.registrationDaily) return Promise.resolve();
		let r = t !== void 0 || n !== void 0, i = r ? t || void 0 : A.from, a = r ? n || void 0 : A.to, o = JSON.stringify([i || "", a || ""]);
		if (w && T === o) return w;
		A = {
			from: i,
			to: a
		}, r && (f.value = {
			from: i,
			to: a
		});
		let d = ++k;
		S?.abort(), S = new AbortController(), c.value = !0, l.value = "";
		let m = S.signal, h = (async () => {
			try {
				let t = await e.registrationDaily?.(i, a, m);
				if (d !== k || !v.value || document.hidden) return;
				if (!t || t.ok === !1) throw Error(t?.message || "每日注册统计读取失败");
				s.value = t, p.value = {
					from: typeof t.date_from == "string" ? t.date_from : i,
					to: typeof t.date_to == "string" ? t.date_to : a
				}, u.value = typeof t.updated_at == "string" ? t.updated_at : (/* @__PURE__ */ new Date()).toISOString();
			} catch (e) {
				d === k && !String(e?.name || "").includes("Abort") && (l.value = e?.message || "每日注册统计读取失败");
			} finally {
				d === k && (c.value = !1, w = void 0);
			}
		})();
		return w = h, T = o, h;
	}
	function M(e) {
		D || v.value === !!e || (v.value = !!e, O++, k++, x?.abort(), S?.abort(), C = void 0, w = void 0, E = !1, v.value ? (N(), P(!0)) : (b && window.clearInterval(b), b = void 0, h.value = !1, c.value = !1, T = ""));
	}
	function N() {
		b && window.clearInterval(b), b = window.setInterval(() => void P(!0), te);
	}
	function P(n = !1) {
		if (D || !v.value || document.hidden) return Promise.resolve();
		let a = n && y.value;
		if (C) return !a && E && (h.value = !0), C;
		j(A.from, A.to);
		let s = ++O;
		x?.abort(), x = new AbortController(), E = !0, a || (h.value = !0), n || (_.value = "");
		let c = x.signal, l = () => s === O && v.value && !document.hidden, u = (async () => {
			try {
				let n = await e.dashboard(c);
				if (!l()) return;
				r.value = n, y.value = !0, _.value = "", ee.value = Date.now(), t.onReady?.();
			} catch (e) {
				l() && !String(e?.name || "").includes("Abort") && (_.value = e?.message || "总览加载失败", t.notify?.(`总览加载失败：${_.value}`));
			} finally {
				s === O && (E = !1, h.value = !1);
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
				l() && (i.value = ne(t));
			} catch {
				l() && (i.value = null);
			}
		})(), p = Promise.allSettled([
			u,
			d,
			f
		]).then(() => {
			s === O && (C = void 0);
		});
		return C = p, p;
	}
	let F = () => {
		!document.hidden && v.value ? P(!0) : (O++, k++, x?.abort(), S?.abort(), C = void 0, w = void 0, T = "", E = !1, h.value = !1, c.value = !1);
	};
	a(() => {
		document.addEventListener("visibilitychange", F), v.value && (N(), P());
	}), m(() => {
		D = !0, v.value = !1, O++, k++, C = void 0, w = void 0, T = "", E = !1, h.value = !1, c.value = !1, document.removeEventListener("visibilitychange", F), x?.abort(), S?.abort(), b && window.clearInterval(b), b = void 0;
	}), n(() => t.visible, (e) => M(!!e));
	let re = g(() => !!r.value);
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
		hasData: re,
		load: P,
		loadDaily: j,
		setVisible: M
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
}, F = ["disabled"], re = {
	key: 1,
	class: "daily-stats-stale",
	"data-daily-stale": "",
	role: "status"
}, I = {
	key: 2,
	class: "daily-stats-loading",
	"aria-live": "polite"
}, L = {
	key: 0,
	class: "daily-chart-card"
}, ie = {
	class: "daily-combo-chart",
	role: "group",
	"aria-label": "每日账号数与优惠占比组合图"
}, ae = {
	class: "daily-chart-axis daily-chart-axis--left",
	"data-daily-axis": ""
}, oe = { "aria-hidden": "true" }, se = { class: "daily-chart-scroll" }, ce = {
	class: "daily-chart-grid",
	"aria-hidden": "true"
}, R = {
	class: "daily-share-overlay",
	"aria-hidden": "true"
}, le = {
	viewBox: "0 0 100 100",
	preserveAspectRatio: "none"
}, ue = ["points"], de = ["points"], fe = ["data-daily-share-point", "title"], z = [
	"data-daily-bar",
	"aria-label",
	"title",
	"aria-pressed",
	"tabindex",
	"onClick",
	"onFocus",
	"onKeydown"
], pe = { class: "daily-bar-head" }, B = { "data-daily-account-total": "" }, me = {
	key: 0,
	class: "is-empty"
}, he = {
	key: 1,
	"data-daily-share-label": ""
}, V = {
	key: 2,
	class: "is-pending"
}, ge = {
	class: "daily-quantity-track",
	"aria-hidden": "true"
}, H = ["data-daily-segment"], U = { class: "daily-date-label" }, W = {
	class: "daily-chart-axis daily-chart-axis--right",
	"data-daily-share-axis": ""
}, G = { "aria-hidden": "true" }, _e = {
	key: 0,
	class: "daily-scroll-hint"
}, K = {
	key: 1,
	class: "daily-stats-empty"
}, q = {
	key: 2,
	class: "daily-stats-summary",
	"data-daily-summary": ""
}, ve = { key: 0 }, ye = { key: 1 }, J = /*#__PURE__*/ y(/* @__PURE__ */ e({
	__name: "DailyRegistrationStats",
	props: { state: {} },
	setup(e) {
		let a = e, o = d("3"), m = d(""), _ = d(""), v = d(""), y = g(() => Array.isArray(a.state.data?.rows) ? a.state.data.rows : []), S = g(() => ({
			from: a.state.data?.date_from || y.value[0]?.date || "",
			to: a.state.data?.date_to || y.value[y.value.length - 1]?.date || ""
		})), C = g(() => S.value.from && S.value.to ? `${S.value.from} 至 ${S.value.to}` : "日期范围待返回"), te = g(() => a.state.data?.cohort_basis_label || "按账号首次入库日期统计"), w = g(() => a.state.updatedAt ? `更新于 ${new Date(a.state.updatedAt).toLocaleString("zh-CN", {
			month: "2-digit",
			day: "2-digit",
			hour: "2-digit",
			minute: "2-digit",
			hour12: !1,
			timeZone: "Asia/Shanghai"
		})}` : a.state.loading ? "正在读取…" : "尚未读取"), ne = g(() => a.state.error && a.state.data ? `${a.state.error}，当前仍显示上次成功的统计。` : a.state.error), T = [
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
		function J(e) {
			let t = E(e);
			return t === null ? "—" : new Intl.NumberFormat("zh-CN").format(t);
		}
		function Y(e) {
			return e === null ? "—" : e > 0 && e < .01 ? "<0.01%" : `${new Intl.NumberFormat("zh-CN", { maximumFractionDigits: 2 }).format(e)}%`;
		}
		function be(e, t) {
			if (!e || typeof e != "object" || t === null || t < 0) return null;
			let n = e, r = T.map((e) => E(n[e.key]));
			return r.some((e) => e === null || e < 0) || r.reduce((e, t) => e + (t ?? 0), 0) !== t ? null : T.map((e, t) => ({
				...e,
				count: r[t]
			}));
		}
		function xe(e) {
			return be(e.promotion_presence, E(e.accounts_total));
		}
		function Se(e) {
			return Math.max(0, Math.min(100, (e ?? 0) / Ee.value * 100));
		}
		function Ce(e) {
			let t = [`${e.row.date}，账号总数 ${J(e.total)}`];
			return e.segments.length ? (t.push(...e.segments.map((e) => `${e.label} ${J(e.count)} 个，占比 ${Y(e.percent)}`)), t.push(`优惠占比 ${Y(e.share)}`)) : t.push("优惠数据待查"), t.push("点击选择日期"), t.join("，");
		}
		let X = g(() => y.value.map((e, t) => {
			let n = E(e.accounts_total), r = xe(e), i = r && n !== null && n > 0 ? r.map((e) => ({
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
		})), we = g(() => Math.max(0, ...X.value.map((e) => e.total ?? 0))), Te = g(() => Math.max(1, Math.ceil(we.value / 4))), Ee = g(() => Te.value * 4), De = g(() => [
			4,
			3,
			2,
			1,
			0
		].map((e) => e * Te.value)), Oe = [
			100,
			75,
			50,
			25,
			0
		], ke = g(() => X.value.flatMap((e) => e.share === null || !X.value.length ? [] : [{
			date: e.row.date,
			share: e.share,
			left: (e.index + .5) / X.value.length * 100,
			top: 100 - e.share
		}])), Ae = g(() => {
			let e = [], t = [];
			for (let n of X.value) n.share === null || !X.value.length ? (t.length && e.push(t), t = []) : t.push({
				left: (n.index + .5) / X.value.length * 100,
				top: 100 - n.share
			});
			return t.length && e.push(t), e.filter((e) => e.length > 1).map((e) => e.map((e) => `${e.left},${e.top}`).join(" "));
		}), Z = g(() => {
			let e = a.state.data?.summary;
			if (!e) return null;
			let t = E(e.accounts_total), n = be(e.promotion_presence, t), r = n?.find((e) => e.key === "eligible")?.count ?? null;
			return {
				total: t,
				values: n,
				share: r !== null && t ? r / t * 100 : null
			};
		});
		function je(e) {
			v.value = e;
		}
		function Me(e, t) {
			let n = t;
			if (e.key === "ArrowRight") n = Math.min(y.value.length - 1, t + 1);
			else if (e.key === "ArrowLeft") n = Math.max(0, t - 1);
			else if (e.key === "Home") n = 0;
			else if (e.key === "End") n = y.value.length - 1;
			else return;
			e.preventDefault();
			let r = y.value[n];
			if (!r) return;
			je(r.date);
			let i = e.currentTarget.parentElement?.querySelectorAll("[data-daily-bar]");
			i?.[n]?.focus({ preventScroll: !0 }), i?.[n]?.scrollIntoView?.({
				block: "nearest",
				inline: "nearest"
			});
		}
		function Ne(e, t) {
			let n = /* @__PURE__ */ new Date(`${e}T00:00:00Z`);
			return n.setUTCDate(n.getUTCDate() + t), n.toISOString().slice(0, 10);
		}
		function Pe() {
			let e = new Intl.DateTimeFormat("en-US", {
				timeZone: "Asia/Shanghai",
				year: "numeric",
				month: "2-digit",
				day: "2-digit"
			}).formatToParts(/* @__PURE__ */ new Date()), t = Object.fromEntries(e.filter((e) => e.type !== "literal").map((e) => [e.type, e.value]));
			return `${t.year}-${t.month}-${t.day}`;
		}
		function Fe(e) {
			o.value = e;
			let t = Pe();
			a.state.load(Ne(t, -(Number(e) - 1)), t);
		}
		function Ie() {
			o.value = "custom", m.value = a.state.displayedRange?.from || S.value.from, _.value = a.state.displayedRange?.to || S.value.to;
		}
		function Le() {
			o.value === "custom" && m.value && _.value && m.value <= _.value && a.state.load(m.value, _.value);
		}
		return n(y, (e) => {
			e.some((e) => e.date === v.value) || (v.value = e[0]?.date || "");
		}, { immediate: !0 }), (n, a) => (t(), b("section", D, [
			p("header", O, [p("div", null, [a[3] ||= p("h2", { id: "daily-registration-title" }, "每日账号注册与优惠", -1), p("p", null, "北京时间 · " + f(te.value) + " · 包含归档账号", 1)]), p("div", k, [p("span", A, f(C.value), 1), p("span", null, f(w.value), 1)])]),
			p("div", j, [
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
					onClick: (t) => Fe(e)
				}, "近 " + f(e) + " 天", 11, M)), 64)),
				p("button", {
					type: "button",
					"data-daily-range-custom": "",
					class: h({ active: o.value === "custom" }),
					"aria-pressed": o.value === "custom",
					onClick: Ie
				}, "自定义", 10, N),
				o.value === "custom" ? (t(), b(l, { key: 0 }, [p("label", null, [a[4] ||= x("开始日期", -1), r(p("input", {
					"onUpdate:modelValue": a[0] ||= (e) => m.value = e,
					"aria-label": "开始日期",
					type: "date",
					onChange: Le
				}, null, 544), [[ee, m.value]])]), p("label", null, [a[5] ||= x("结束日期", -1), r(p("input", {
					"onUpdate:modelValue": a[1] ||= (e) => _.value = e,
					"aria-label": "结束日期",
					type: "date",
					onChange: Le
				}, null, 544), [[ee, _.value]])])], 64)) : s("", !0)
			]),
			e.state.error ? (t(), b("div", P, [p("span", null, f(ne.value), 1), p("button", {
				type: "button",
				"data-daily-retry": "",
				disabled: e.state.loading,
				onClick: a[2] ||= (t) => e.state.load()
			}, "重试", 8, F)])) : s("", !0),
			e.state.data && !e.state.scopeCurrent ? (t(), b("div", re, f(e.state.loading ? "正在读取新日期范围，当前仍显示上一成功范围。" : "新日期范围读取失败，当前仍显示上一成功范围，请重试。"), 1)) : s("", !0),
			e.state.loading && !e.state.data ? (t(), b("div", I, "正在读取每日账号与优惠统计…")) : e.state.data ? (t(), b(l, { key: 3 }, [y.value.length ? (t(), b("div", L, [
				a[8] ||= c("<div class=\"daily-section-heading\" data-v-75748c7b><div data-v-75748c7b><h3 id=\"daily-combined-title\" data-v-75748c7b>每日账号数与优惠占比</h3><p class=\"daily-chart-note\" data-v-75748c7b><span data-v-75748c7b>柱形：账号数（按优惠拆分）</span><span data-v-75748c7b>柱顶：账号数 / 优惠占比</span><span data-v-75748c7b>折线：优惠占比</span><span data-v-75748c7b>占比 = 有优惠 ÷ 总账号</span></p></div><div class=\"daily-legend\" aria-label=\"图例\" data-v-75748c7b><span data-v-75748c7b><i style=\"background:#5b5ce2;\" data-v-75748c7b></i>有优惠</span><span data-v-75748c7b><i style=\"background:#a2aabc;\" data-v-75748c7b></i>无优惠</span><span data-v-75748c7b><i style=\"background:#dbaf52;\" data-v-75748c7b></i>待确认</span><span data-v-75748c7b><i class=\"is-line\" data-v-75748c7b></i>优惠占比</span></div></div>", 1),
				p("div", ie, [
					p("div", ae, [a[6] ||= p("span", null, "账号数", -1), p("div", oe, [(t(!0), b(l, null, i(De.value, (e) => (t(), b("span", {
						key: e,
						"data-daily-axis-tick": ""
					}, f(J(e)), 1))), 128))])]),
					p("div", se, [p("div", {
						class: "daily-quantity-plot",
						style: u({
							gridTemplateColumns: `repeat(${y.value.length},minmax(76px,1fr))`,
							minWidth: `${y.value.length * 80}px`
						})
					}, [
						p("div", ce, [(t(!0), b(l, null, i(De.value, (e) => (t(), b("i", { key: e }))), 128))]),
						p("div", R, [(t(), b("svg", le, [(t(!0), b(l, null, i(Ae.value, (e, n) => (t(), b(l, { key: n }, [p("polyline", {
							class: "daily-share-line-halo",
							points: e,
							"vector-effect": "non-scaling-stroke"
						}, null, 8, ue), p("polyline", {
							class: "daily-share-line",
							points: e,
							"vector-effect": "non-scaling-stroke"
						}, null, 8, de)], 64))), 128))])), (t(!0), b(l, null, i(ke.value, (e) => (t(), b("i", {
							key: e.date,
							"data-daily-share-point": e.date,
							class: "daily-share-dot",
							style: u({
								left: `${e.left}%`,
								top: `${e.top}%`
							}),
							title: `${e.date} 有优惠 ${Y(e.share)}`
						}, null, 12, fe))), 128))]),
						(t(!0), b(l, null, i(X.value, (e, n) => (t(), b("button", {
							key: e.row.date,
							type: "button",
							class: h(["daily-bar-column", {
								selected: e.row.date === v.value,
								"is-empty": e.total === 0
							}]),
							"data-daily-bar": e.row.date,
							"aria-label": Ce(e),
							title: Ce(e),
							"aria-pressed": e.row.date === v.value,
							tabindex: e.row.date === v.value ? 0 : -1,
							onClick: (t) => je(e.row.date),
							onFocus: (t) => je(e.row.date),
							onKeydown: (e) => Me(e, n)
						}, [
							p("span", pe, [p("strong", B, f(J(e.total)), 1), e.total === 0 ? (t(), b("em", me, "无账号")) : e.share === null ? (t(), b("em", V, "待确认")) : (t(), b("em", he, f(Y(e.share)), 1))]),
							p("span", ge, [e.segments.length ? (t(), b("span", {
								key: 0,
								class: "daily-stack",
								"data-daily-quantity": "",
								style: u({ height: `${Se(e.total)}%` })
							}, [(t(!0), b(l, null, i(e.segments.filter((e) => e.count > 0), (e) => (t(), b("i", {
								key: e.key,
								"data-daily-segment": e.key,
								style: u({
									height: `${e.percent}%`,
									backgroundColor: e.color
								})
							}, null, 12, H))), 128))], 4)) : (t(), b("span", {
								key: 1,
								class: "daily-stack daily-stack--neutral",
								"data-daily-quantity": "",
								"data-daily-neutral": "",
								style: u({ height: `${Se(e.total)}%` })
							}, null, 4))]),
							p("span", U, f(e.row.date.slice(5)), 1)
						], 42, z))), 128))
					], 4)]),
					p("div", W, [a[7] ||= p("span", null, "优惠占比", -1), p("div", G, [(t(), b(l, null, i(Oe, (e) => p("span", { key: e }, f(e) + "%", 1)), 64))])])
				]),
				y.value.length > 3 ? (t(), b("p", _e, "左右滑动查看全部日期")) : s("", !0)
			])) : (t(), b("p", K, "所选日期暂无账号统计。")), Z.value ? (t(), b("div", q, [a[9] ||= p("strong", null, "区间汇总", -1), Z.value.values ? (t(), b("span", ve, "账号 " + f(J(Z.value.total)) + " · 有优惠 " + f(J(Z.value.values[0]?.count)) + "（" + f(Y(Z.value.share)) + "） · 无优惠 " + f(J(Z.value.values[1]?.count)) + " · 待确认 " + f(J(Z.value.values[2]?.count)), 1)) : (t(), b("span", ye, "账号 " + f(J(Z.value.total)) + " · 优惠数据待查", 1))])) : s("", !0)], 64)) : s("", !0)
		]));
	}
}), [["__scopeId", "data-v-75748c7b"]]), Y = { class: "ov-section-head" }, be = { class: "ov-section-actions" }, xe = { class: "ov-updated" }, Se = ["disabled"], Ce = {
	key: 0,
	class: "ov-error",
	role: "alert"
}, X = {
	key: 1,
	class: "ov-alerts",
	"aria-label": "需要关注"
}, we = ["onClick"], Te = {
	key: 2,
	class: "ov-skeleton",
	"aria-label": "正在读取总览"
}, Ee = {
	key: 3,
	class: "ov-pulse",
	"aria-label": "服务脉搏"
}, De = ["title", "onClick"], Oe = { class: "ov-pulse-top" }, ke = { class: "ov-pulse-badge" }, Ae = {
	key: 4,
	class: "ov-grid"
}, Z = {
	class: "ov-card ov-card--email",
	"data-overview-card": "email",
	style: {
		"--accent": "#1f9d75",
		"--accent-soft": "#e7f6f0"
	}
}, je = { class: "ov-card-head" }, Me = { class: "ov-figure" }, Ne = { class: "ov-mini-grid ov-mini-grid--3" }, Pe = {
	key: 0,
	class: "ov-bars"
}, Fe = { class: "ov-bar-label" }, Ie = {
	key: 1,
	class: "ov-empty"
}, Le = {
	key: 2,
	class: "ov-foot"
}, Re = {
	key: 3,
	class: "ov-foot"
}, ze = {
	class: "ov-card ov-card--accounts",
	"data-overview-card": "accounts",
	style: {
		"--accent": "#5b5ce2",
		"--accent-soft": "#eeeefe"
	}
}, Be = { class: "ov-card-head" }, Ve = { class: "ov-figure" }, He = {
	class: "ov-split",
	"aria-hidden": "true"
}, Ue = { class: "ov-legend" }, We = { class: "ov-mini-grid ov-mini-grid--2" }, Ge = { class: "ov-meter" }, Ke = { class: "ov-bar" }, qe = {
	class: "ov-card ov-card--codex",
	"data-overview-card": "codex",
	style: {
		"--accent": "#377dff",
		"--accent-soft": "#e9f1ff"
	}
}, Je = { class: "ov-card-head" }, Ye = { class: "ov-figure" }, Xe = {
	key: 0,
	class: "ov-chip is-warn"
}, Ze = { class: "ov-bar-label" }, Qe = { class: "ov-bar ov-bar--thick" }, $e = { class: "ov-mini-grid ov-mini-grid--3" }, et = { class: "ov-foot" }, tt = {
	class: "ov-card ov-card--extract",
	"data-overview-card": "extract",
	style: {
		"--accent": "#d97706",
		"--accent-soft": "#fdf3e3"
	}
}, nt = { class: "ov-card-head" }, rt = { class: "ov-figure" }, it = {
	key: 0,
	class: "ov-mini-grid ov-mini-grid--3"
}, at = {
	key: 1,
	class: "ov-empty"
}, ot = { class: "ov-foot" }, st = {
	class: "ov-card ov-card--plans",
	"data-overview-card": "plans",
	style: {
		"--accent": "#8b5cf6",
		"--accent-soft": "#f3edff"
	}
}, ct = { class: "ov-card-head" }, lt = { class: "ov-figure ov-figure--small" }, ut = { class: "ov-bars" }, dt = { class: "ov-bar-label" }, ft = { class: "ov-bar" }, pt = {
	key: 1,
	class: "ov-empty"
}, mt = {
	class: "ov-card ov-card--proxy",
	"data-overview-card": "proxy",
	style: {
		"--accent": "#0e9aa7",
		"--accent-soft": "#e6f6f7"
	}
}, ht = { class: "ov-card-head" }, gt = { class: "ov-figure" }, _t = { class: "ov-chip" }, vt = {
	key: 0,
	class: "ov-lease-list"
}, yt = {
	key: 1,
	class: "ov-empty"
}, bt = {
	key: 2,
	class: "ov-foot"
}, xt = {
	class: "ov-card ov-card--jobs",
	"data-overview-card": "jobs",
	style: {
		"--accent": "#475569",
		"--accent-soft": "#eef1f5"
	}
}, St = { class: "ov-card-head" }, Ct = { class: "ov-task-columns" }, wt = { class: "ov-task-block" }, Tt = { class: "ov-mini-grid ov-mini-grid--3" }, Et = { class: "ov-task-block" }, Dt = { class: "ov-mini-grid ov-mini-grid--3" }, Ot = { class: "is-ok" }, kt = { class: "is-warn" }, At = { class: "is-danger" }, jt = { class: "ov-task-block ov-task-block--wide" }, Mt = {
	key: 0,
	class: "ov-stack",
	"aria-hidden": "true"
}, Nt = {
	key: 1,
	class: "ov-stack ov-stack--empty",
	"aria-hidden": "true"
}, Pt = { class: "ov-stack-legend" }, Ft = {
	key: 0,
	class: "ov-stack-empty-text"
}, It = {
	key: 0,
	class: "ov-foot"
}, Lt = /*#__PURE__*/ y(/* @__PURE__ */ e({
	__name: "DashboardPage",
	props: {
		api: {},
		deps: {}
	},
	setup(e, { expose: n }) {
		let r = e, m = E(r.api, r.deps), { data: _, extract: ee, caps: y, daily: S, dailyLoading: C, dailyError: te, dailyUpdatedAt: w, dailyRequestedRange: ne, dailyDisplayedRange: D, dailyScopeCurrent: O, loading: k, error: A, updatedAt: j } = m, M = d(!1);
		a(() => {
			M.value = !0;
		});
		let N = (e) => new Intl.NumberFormat("zh-CN").format(Number(e || 0)), P = (e) => Number(e || 0), F = (e, t) => {
			let n = P(t);
			return n > 0 ? Math.max(0, Math.min(100, Math.round(P(e) / n * 100))) : 0;
		}, re = (e) => ({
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
		})[e] || e, I = g(() => _.value?.accounts || {}), L = g(() => _.value?.email?.supply || {}), ie = g(() => (Array.isArray(L.value?.sources) ? L.value.sources : Array.isArray(_.value?.email?.sources) ? _.value.email.sources : []).filter((e) => e?.kind === "local_pool")), ae = g(() => ie.value.filter((e) => P(e.total) > 0 || P(e.available) > 0)), oe = g(() => Math.max(0, ie.value.length - ae.value.length)), se = g(() => L.value?.status === "error" ? "读取失败" : P(L.value?.available)), ce = g(() => L.value?.status === "error" ? "—" : N(se.value)), R = g(() => P(L.value?.total)), le = g(() => P(L.value?.used)), ue = g(() => P(L.value?.failed) + P(L.value?.disabled)), de = g(() => L.value?.status === "error" ? "danger" : R.value > 0 && P(L.value?.available) === 0 ? "warn" : P(L.value?.available) > 0 ? "ok" : "idle"), fe = g(() => L.value?.status === "error" ? "读取失败" : R.value === 0 ? "未配置" : P(L.value?.available) === 0 ? "库存耗尽" : "库存正常"), z = g(() => _.value?.codex || {}), pe = g(() => P(z.value.pending) > 0 ? "warn" : P(z.value.total) > 0 ? "ok" : "idle"), B = g(() => Object.entries(I.value?.plans || {}).map(([e, t]) => ({
			key: e,
			label: re(e),
			count: P(t)
		})).sort((e, t) => t.count - e.count)), me = g(() => Math.max(1, ...B.value.map((e) => e.count))), he = g(() => B.value.reduce((e, t) => e + t.count, 0)), V = g(() => _.value?.jobs || {}), ge = g(() => y.value?.features?.register?.enabled === !1), H = g(() => ({ ...V.value?.counts || {} })), U = g(() => ({ ...V.value?.today_counts || {} })), W = g(() => P(H.value.pending) + P(H.value.running) + P(H.value.stopping));
		g(() => P(U.value.success) + P(U.value.partial_success) + P(U.value.failed));
		let G = g(() => [
			{
				key: "success",
				label: "成功",
				value: P(H.value.success),
				color: "#1f9d75"
			},
			{
				key: "partial_success",
				label: "部分成功",
				value: P(H.value.partial_success),
				color: "#d99a2b"
			},
			{
				key: "failed",
				label: "失败",
				value: P(H.value.failed),
				color: "#d9534f"
			},
			{
				key: "cancelled",
				label: "停止/取消",
				value: P(H.value.stopped) + P(H.value.cancelled),
				color: "#98a2b3"
			}
		].filter((e) => e.value > 0)), _e = g(() => W.value > 0 ? "active" : P(U.value.failed) > 0 ? "warn" : "idle"), K = g(() => _.value?.proxy || {}), q = g(() => Array.isArray(K.value.leases) ? K.value.leases.slice(0, 3) : []), ve = g(() => Math.max(0, P(K.value.active_leases) - q.value.length)), ye = g(() => y.value?.proxy?.registration?.enabled === !1), Lt = g(() => P(K.value.active_leases) > 0 ? "ok" : "idle"), Q = g(() => ee.value || {}), Rt = g(() => P(Q.value.processing) > 0 ? "active" : "idle"), zt = g(() => P(Q.value.all) === 0 && P(Q.value.today_extracted) === 0 && P(Q.value.processing) === 0 && P(Q.value.awaiting_payment) === 0), Bt = g(() => [
			{
				id: "email",
				label: "邮箱",
				value: ce.value,
				badge: L.value?.status === "error" ? "读取失败" : P(L.value?.available) === 0 ? "库存耗尽" : `${ce.value} 可用`,
				hint: P(L.value?.available) === 0 ? "库存耗尽" : `邮箱总量 ${N(R.value)}`,
				tone: de.value,
				tab: "outlook"
			},
			{
				id: "accounts",
				label: "账号",
				value: N(I.value.active),
				badge: `${N(I.value.active)} 活跃`,
				hint: `归档 ${N(I.value.archived)}`,
				tone: "ok",
				tab: "accounts"
			},
			{
				id: "codex",
				label: "Codex",
				value: N(z.value.total),
				badge: P(z.value.pending) > 0 ? `待导 ${N(z.value.pending)}` : `${N(z.value.total)} 凭证`,
				hint: `待导出 ${N(z.value.pending)}`,
				tone: pe.value,
				tab: "codex"
			},
			{
				id: "plans",
				label: "套餐",
				value: N(B.value.length),
				badge: `${N(B.value.length)} 类`,
				hint: `${N(he.value)} 个已归类`,
				tone: "ok",
				tab: "accounts"
			},
			{
				id: "extract",
				label: "提炼",
				value: N(Q.value.today_extracted),
				badge: P(Q.value.processing) > 0 ? `进行 ${N(Q.value.processing)}` : `今日 ${N(Q.value.today_extracted)}`,
				hint: "今日已提炼",
				tone: Rt.value,
				tab: "extract-workbench"
			},
			{
				id: "proxy",
				label: "代理",
				value: N(K.value.active_leases),
				badge: P(K.value.active_leases) > 0 ? `${N(K.value.active_leases)} 出口` : T(K.value.platform),
				hint: T(K.value.platform),
				tone: Lt.value,
				tab: "proxy-traffic"
			},
			{
				id: "jobs",
				label: "任务",
				value: N(W.value),
				badge: W.value > 0 ? `运行 ${N(W.value)}` : P(U.value.failed) > 0 ? `异常 ${N(U.value.failed)}` : "空闲",
				hint: `累计 ${N(V.value.total)}`,
				tone: _e.value,
				tab: "tasks"
			}
		]), Vt = g(() => {
			let e = [];
			return L.value?.status === "error" ? e.push({
				tone: "danger",
				text: "邮箱池统计读取失败，暂时无法判断可用库存。",
				tab: "outlook",
				label: "检查邮箱池"
			}) : R.value > 0 && P(L.value?.available) === 0 && e.push({
				tone: "warning",
				text: `邮箱池已用完（已用 ${N(le.value)} / 邮箱总量 ${N(R.value)}），新的注册任务取不到邮箱。`,
				tab: "outlook",
				label: "添加邮箱库存"
			}), e.slice(0, 2);
		}), Ht = g(() => j.value ? `数据更新 ${new Date(j.value).toLocaleTimeString("zh-CN", { hour12: !1 })}` : k.value ? "正在读取…" : "尚未读取"), $ = (e) => r.deps.onNavigate?.(e), Ut = g(() => ({
			data: S.value,
			loading: C.value,
			error: te.value,
			updatedAt: w.value,
			requestedRange: ne.value,
			displayedRange: D.value,
			scopeCurrent: O.value,
			load: m.loadDaily
		}));
		return n({
			load: m.load,
			setVisible: m.setVisible,
			openCustomizer: () => {},
			closeCustomizer: () => {},
			resetLayout: () => {}
		}), (e, n) => (t(), b("div", { class: h(["ov-page", { "is-mounted": M.value }]) }, [
			p("div", Y, [n[11] ||= p("div", { class: "ov-section-title" }, [p("h2", null, "服务脉搏"), p("p", null, "邮箱 · 账号 · Codex · 套餐 · 提炼 · 代理 · 任务")], -1), p("div", be, [p("span", xe, [n[9] ||= p("i", { "aria-hidden": "true" }, null, -1), x(f(Ht.value), 1)]), p("button", {
				type: "button",
				class: "ov-refresh ui-refresh-button",
				disabled: v(k),
				onClick: n[0] ||= (e) => v(m).load()
			}, [n[10] ||= p("svg", {
				viewBox: "0 0 24 24",
				"aria-hidden": "true"
			}, [p("path", { d: "M20 11a8 8 0 1 0-2.3 6.7" }), p("path", { d: "M20 4v7h-7" })], -1), x(" " + f(v(k) ? "刷新中" : "刷新"), 1)], 8, Se)])]),
			v(A) ? (t(), b("div", Ce, [p("div", null, [n[12] ||= p("strong", null, "总览加载失败", -1), p("span", null, f(v(A)), 1)]), p("button", {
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
				}, f(e.label), 9, we)
			], 2))), 128))])) : s("", !0),
			!v(_) && v(k) ? (t(), b("section", Te, [...n[14] ||= [p("div", { class: "ov-skeleton-pulse" }, null, -1), p("div", { class: "ov-skeleton-grid" }, [
				p("i"),
				p("i"),
				p("i"),
				p("i")
			], -1)]])) : s("", !0),
			v(_) ? (t(), b("nav", Ee, [(t(!0), b(l, null, i(Bt.value, (e) => (t(), b("button", {
				key: e.id,
				type: "button",
				class: h(["ov-pulse-item", [`is-${e.tone}`, { "is-zero": e.value === "0" }]]),
				title: `${e.label} · ${e.hint}`,
				onClick: (t) => $(e.tab)
			}, [p("span", Oe, [n[15] ||= p("i", { "aria-hidden": "true" }, null, -1), x(f(e.label), 1)]), p("span", ke, [p("strong", null, f(e.badge), 1)])], 10, De))), 128))])) : s("", !0),
			o(J, { state: Ut.value }, null, 8, ["state"]),
			v(_) ? (t(), b("div", Ae, [
				p("article", Z, [
					p("header", je, [n[17] ||= c("<div class=\"ov-card-title\" data-v-0fbfb63f><span class=\"ov-icon\" data-v-0fbfb63f><svg viewBox=\"0 0 24 24\" aria-hidden=\"true\" data-v-0fbfb63f><rect x=\"3\" y=\"5\" width=\"18\" height=\"14\" rx=\"2\" data-v-0fbfb63f></rect><path d=\"m3 7 9 6 9-6\" data-v-0fbfb63f></path></svg></span><div data-v-0fbfb63f><h3 data-v-0fbfb63f>邮箱池</h3><p data-v-0fbfb63f>本地库存与来源</p></div></div>", 1), p("button", {
						type: "button",
						class: "ov-link",
						"data-overview-action": "email",
						onClick: n[2] ||= (e) => $("outlook")
					}, [...n[16] ||= [x("管理", -1), p("svg", {
						viewBox: "0 0 24 24",
						"aria-hidden": "true"
					}, [p("path", { d: "m9 6 6 6-6 6" })], -1)]])]),
					p("div", Me, [
						p("strong", { class: h({ "is-danger": de.value === "warn" }) }, f(ce.value), 3),
						n[18] ||= p("span", null, "可用", -1),
						de.value === "ok" ? s("", !0) : (t(), b("em", {
							key: 0,
							class: h(["ov-chip", `is-${de.value}`])
						}, f(fe.value), 3))
					]),
					p("div", Ne, [
						p("div", null, [n[19] ||= p("span", null, "邮箱总量", -1), p("strong", null, f(N(R.value)), 1)]),
						p("div", null, [n[20] ||= p("span", null, "已使用", -1), p("strong", null, f(N(le.value)), 1)]),
						p("div", null, [n[21] ||= p("span", null, "停用 / 失败", -1), p("strong", null, f(N(ue.value)), 1)])
					]),
					ae.value.length ? (t(), b("ul", Pe, [(t(!0), b(l, null, i(ae.value, (e) => (t(), b("li", { key: e.source }, [p("div", Fe, [p("span", null, f(e.label), 1), p("small", null, f(P(e.available) === 0 ? "已用尽" : `可用 ${N(e.available)}`) + " / " + f(N(e.total)), 1)]), p("div", { class: h(["ov-bar", { "is-spent": P(e.available) === 0 && P(e.total) > 0 }]) }, [p("i", { style: u({ width: F(e.available, e.total) + "%" }) }, null, 4)], 2)]))), 128))])) : (t(), b("p", Ie, "还没有可统计的邮箱库存。")),
					oe.value ? (t(), b("p", Le, "另有 " + f(oe.value) + " 个来源暂无库存 · 仅统计本地库存", 1)) : (t(), b("p", Re, "仅统计本地库存，用完后需手动导入"))
				]),
				p("article", ze, [
					p("header", Be, [n[23] ||= c("<div class=\"ov-card-title\" data-v-0fbfb63f><span class=\"ov-icon\" data-v-0fbfb63f><svg viewBox=\"0 0 24 24\" aria-hidden=\"true\" data-v-0fbfb63f><path d=\"M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2\" data-v-0fbfb63f></path><circle cx=\"9\" cy=\"7\" r=\"4\" data-v-0fbfb63f></circle><path d=\"M22 21v-2a4 4 0 0 0-3-3.9\" data-v-0fbfb63f></path></svg></span><div data-v-0fbfb63f><h3 data-v-0fbfb63f>账号</h3><p data-v-0fbfb63f>账号资产</p></div></div>", 1), p("button", {
						type: "button",
						class: "ov-link",
						"data-overview-action": "accounts",
						onClick: n[3] ||= (e) => $("accounts")
					}, [...n[22] ||= [x("管理", -1), p("svg", {
						viewBox: "0 0 24 24",
						"aria-hidden": "true"
					}, [p("path", { d: "m9 6 6 6-6 6" })], -1)]])]),
					p("div", Ve, [p("strong", null, f(N(I.value.active)), 1), n[24] ||= p("span", null, "活跃账号", -1)]),
					p("div", He, [p("i", {
						class: "is-active",
						style: u({ width: F(I.value.active, I.value.total) + "%" })
					}, null, 4), p("i", {
						class: "is-idle",
						style: u({ width: F(I.value.archived, I.value.total) + "%" })
					}, null, 4)]),
					p("div", Ue, [p("span", null, [n[25] ||= p("i", { style: { background: "#5b5ce2" } }, null, -1), x("活跃 " + f(N(I.value.active)), 1)]), p("span", null, [n[26] ||= p("i", { style: { background: "#d7dbe5" } }, null, -1), x("归档 " + f(N(I.value.archived)), 1)])]),
					p("div", We, [p("div", null, [n[27] ||= p("span", null, "账号总数", -1), p("strong", null, f(N(I.value.total)), 1)]), p("div", null, [n[28] ||= p("span", null, "Codex 就绪", -1), p("strong", null, f(N(I.value.codex_ready)), 1)])]),
					p("div", Ge, [
						n[29] ||= p("span", null, "Codex 就绪率", -1),
						p("div", Ke, [p("i", { style: u({ width: F(I.value.codex_ready, I.value.active) + "%" }) }, null, 4)]),
						p("strong", null, f(F(I.value.codex_ready, I.value.active)) + "%", 1)
					])
				]),
				p("article", qe, [
					p("header", Je, [n[31] ||= c("<div class=\"ov-card-title\" data-v-0fbfb63f><span class=\"ov-icon\" data-v-0fbfb63f><svg viewBox=\"0 0 24 24\" aria-hidden=\"true\" data-v-0fbfb63f><rect x=\"3\" y=\"11\" width=\"18\" height=\"10\" rx=\"2\" data-v-0fbfb63f></rect><path d=\"M7 11V7a5 5 0 0 1 10 0v4\" data-v-0fbfb63f></path></svg></span><div data-v-0fbfb63f><h3 data-v-0fbfb63f>Codex</h3><p data-v-0fbfb63f>授权凭证</p></div></div>", 1), p("button", {
						type: "button",
						class: "ov-link",
						"data-overview-action": "codex",
						onClick: n[4] ||= (e) => $("codex")
					}, [...n[30] ||= [x("查看", -1), p("svg", {
						viewBox: "0 0 24 24",
						"aria-hidden": "true"
					}, [p("path", { d: "m9 6 6 6-6 6" })], -1)]])]),
					p("div", Ye, [
						p("strong", null, f(N(z.value.total)), 1),
						n[32] ||= p("span", null, "已导出凭证", -1),
						pe.value === "warn" ? (t(), b("em", Xe, "待导出")) : s("", !0)
					]),
					p("div", Ze, [n[33] ||= p("span", null, "导出进度", -1), p("small", null, f(N(z.value.exported)) + " / " + f(N(z.value.total)), 1)]),
					p("div", Qe, [p("i", { style: u({ width: F(z.value.exported, z.value.total) + "%" }) }, null, 4)]),
					p("div", $e, [
						p("div", null, [n[34] ||= p("span", null, "已导出", -1), p("strong", null, f(N(z.value.exported)), 1)]),
						p("div", null, [n[35] ||= p("span", null, "待导出", -1), p("strong", null, f(N(z.value.pending)), 1)]),
						p("div", null, [n[36] ||= p("span", null, "账号就绪", -1), p("strong", null, f(N(I.value.codex_ready)), 1)])
					]),
					p("p", et, "账号 Codex 就绪 " + f(N(I.value.codex_ready)) + " · 覆盖 " + f(F(I.value.codex_ready, I.value.active)) + "% 活跃账号", 1)
				]),
				p("article", tt, [
					p("header", nt, [n[38] ||= c("<div class=\"ov-card-title\" data-v-0fbfb63f><span class=\"ov-icon\" data-v-0fbfb63f><svg viewBox=\"0 0 24 24\" aria-hidden=\"true\" data-v-0fbfb63f><path d=\"m12 3 1.9 5.1L19 10l-5.1 1.9L12 17l-1.9-5.1L5 10l5.1-1.9L12 3Z\" data-v-0fbfb63f></path><path d=\"M19 15.5 20 18l2.5 1-2.5 1L19 22l-1-2-2.5-1 2.5-1 1-2.5Z\" data-v-0fbfb63f></path></svg></span><div data-v-0fbfb63f><h3 data-v-0fbfb63f>提炼</h3><p data-v-0fbfb63f>提链工作台</p></div></div>", 1), p("button", {
						type: "button",
						class: "ov-link",
						"data-overview-action": "extract",
						onClick: n[5] ||= (e) => $("extract-workbench")
					}, [...n[37] ||= [x("工作台", -1), p("svg", {
						viewBox: "0 0 24 24",
						"aria-hidden": "true"
					}, [p("path", { d: "m9 6 6 6-6 6" })], -1)]])]),
					p("div", rt, [
						p("strong", null, f(N(Q.value.today_extracted)), 1),
						n[39] ||= p("span", null, "今日已提炼", -1),
						p("em", { class: h(["ov-chip", `is-${Rt.value}`]) }, f(Rt.value === "idle" ? "空闲" : "处理中"), 3)
					]),
					zt.value ? s("", !0) : (t(), b("div", it, [
						p("div", null, [n[40] ||= p("span", null, "Plus 已确认", -1), p("strong", null, f(N(Q.value.today_plus_confirmed)), 1)]),
						p("div", null, [n[41] ||= p("span", null, "处理中", -1), p("strong", null, f(N(Q.value.processing)), 1)]),
						p("div", null, [n[42] ||= p("span", null, "待支付", -1), p("strong", null, f(N(Q.value.awaiting_payment)), 1)])
					])),
					zt.value ? (t(), b("p", at, "今日还没有提炼任务，进入工作台即可发起。")) : s("", !0),
					p("p", ot, f(zt.value ? "提链工作台空闲" : `累计 ${N(Q.value.all)} 个提炼任务`), 1)
				]),
				p("article", st, [p("header", ct, [n[44] ||= c("<div class=\"ov-card-title\" data-v-0fbfb63f><span class=\"ov-icon\" data-v-0fbfb63f><svg viewBox=\"0 0 24 24\" aria-hidden=\"true\" data-v-0fbfb63f><path d=\"M12 2 2 7l10 5 10-5-10-5Z\" data-v-0fbfb63f></path><path d=\"m2 12 10 5 10-5\" data-v-0fbfb63f></path><path d=\"m2 17 10 5 10-5\" data-v-0fbfb63f></path></svg></span><div data-v-0fbfb63f><h3 data-v-0fbfb63f>套餐</h3><p data-v-0fbfb63f>账号套餐分布</p></div></div>", 1), p("button", {
					type: "button",
					class: "ov-link",
					"data-overview-action": "plans",
					onClick: n[6] ||= (e) => $("accounts")
				}, [...n[43] ||= [x("账号", -1), p("svg", {
					viewBox: "0 0 24 24",
					"aria-hidden": "true"
				}, [p("path", { d: "m9 6 6 6-6 6" })], -1)]])]), B.value.length ? (t(), b(l, { key: 0 }, [p("div", lt, [p("strong", null, f(N(B.value.length)), 1), p("span", null, "种套餐 · " + f(N(he.value)) + " 个账号", 1)]), p("ul", ut, [(t(!0), b(l, null, i(B.value, (e) => (t(), b("li", { key: e.key }, [p("div", dt, [p("span", null, f(e.label), 1), p("small", null, f(N(e.count)) + " · " + f(F(e.count, he.value)) + "%", 1)]), p("div", ft, [p("i", { style: u({ width: Math.max(4, Math.round(e.count / me.value * 100)) + "%" }) }, null, 4)])]))), 128))])], 64)) : (t(), b("p", pt, "还没有可用的套餐数据。"))]),
				p("article", mt, [
					p("header", ht, [n[46] ||= c("<div class=\"ov-card-title\" data-v-0fbfb63f><span class=\"ov-icon\" data-v-0fbfb63f><svg viewBox=\"0 0 24 24\" aria-hidden=\"true\" data-v-0fbfb63f><circle cx=\"12\" cy=\"12\" r=\"9\" data-v-0fbfb63f></circle><path d=\"M3 12h18\" data-v-0fbfb63f></path><path d=\"M12 3c2.4 2.5 3.7 5.5 3.7 9s-1.3 6.5-3.7 9c-2.4-2.5-3.7-5.5-3.7-9S9.6 5.5 12 3Z\" data-v-0fbfb63f></path></svg></span><div data-v-0fbfb63f><h3 data-v-0fbfb63f>代理</h3><p data-v-0fbfb63f>网络出口</p></div></div>", 1), p("button", {
						type: "button",
						class: "ov-link",
						"data-overview-action": "proxy",
						onClick: n[7] ||= (e) => $("proxy-traffic")
					}, [...n[45] ||= [x("查看", -1), p("svg", {
						viewBox: "0 0 24 24",
						"aria-hidden": "true"
					}, [p("path", { d: "m9 6 6 6-6 6" })], -1)]])]),
					p("div", gt, [
						p("strong", null, f(N(K.value.active_leases)), 1),
						n[47] ||= p("span", null, "活跃出口", -1),
						p("em", _t, f(v(T)(K.value.platform)), 1)
					]),
					q.value.length ? (t(), b("ul", vt, [(t(!0), b(l, null, i(q.value, (e, r) => (t(), b("li", { key: r }, [
						n[48] ||= p("i", { "aria-hidden": "true" }, null, -1),
						p("span", null, f(e.endpoint || e.exit_ip || "活跃出口"), 1),
						p("small", null, f(e.region || e.provider || ""), 1)
					]))), 128))])) : (t(), b("p", yt, f(ye.value ? "注册代理未启用，当前没有活跃租约。" : `当前没有活跃的代理租约，新任务会走 ${v(T)(K.value.platform)}。`), 1)),
					q.value.length ? (t(), b("p", bt, [x(f(ye.value ? "注册代理未启用，已有租约仍保留" : `代理平台 ${v(T)(K.value.platform)}`), 1), ve.value ? (t(), b(l, { key: 0 }, [x(" · 另有 " + f(ve.value) + " 个活跃出口", 1)], 64)) : s("", !0)])) : s("", !0)
				]),
				p("article", xt, [
					p("header", St, [n[50] ||= c("<div class=\"ov-card-title\" data-v-0fbfb63f><span class=\"ov-icon\" data-v-0fbfb63f><svg viewBox=\"0 0 24 24\" aria-hidden=\"true\" data-v-0fbfb63f><path d=\"M9 5h11\" data-v-0fbfb63f></path><path d=\"M9 12h11\" data-v-0fbfb63f></path><path d=\"M9 19h11\" data-v-0fbfb63f></path><circle cx=\"4\" cy=\"5\" r=\"1\" data-v-0fbfb63f></circle><circle cx=\"4\" cy=\"12\" r=\"1\" data-v-0fbfb63f></circle><circle cx=\"4\" cy=\"19\" r=\"1\" data-v-0fbfb63f></circle></svg></span><div data-v-0fbfb63f><h3 data-v-0fbfb63f>任务</h3><p data-v-0fbfb63f>注册流水线与队列</p></div></div>", 1), p("button", {
						type: "button",
						class: "ov-link",
						"data-overview-action": "jobs",
						onClick: n[8] ||= (e) => $("tasks")
					}, [...n[49] ||= [x("任务中心", -1), p("svg", {
						viewBox: "0 0 24 24",
						"aria-hidden": "true"
					}, [p("path", { d: "m9 6 6 6-6 6" })], -1)]])]),
					p("div", Ct, [
						p("section", wt, [n[54] ||= p("h4", null, "当前队列", -1), p("div", Tt, [
							p("div", null, [n[51] ||= p("span", null, "运行中", -1), p("strong", null, f(N(H.value.running)), 1)]),
							p("div", null, [n[52] ||= p("span", null, "待处理", -1), p("strong", null, f(N(H.value.pending)), 1)]),
							p("div", null, [n[53] ||= p("span", null, "停止中", -1), p("strong", null, f(N(H.value.stopping)), 1)])
						])]),
						p("section", Et, [p("h4", null, [n[55] ||= x("今日结果 ", -1), p("small", null, f(V.value.today), 1)]), p("div", Dt, [
							p("div", null, [n[56] ||= p("span", null, "成功", -1), p("strong", Ot, f(N(U.value.success)), 1)]),
							p("div", null, [n[57] ||= p("span", null, "部分成功", -1), p("strong", kt, f(N(U.value.partial_success)), 1)]),
							p("div", null, [n[58] ||= p("span", null, "失败", -1), p("strong", At, f(N(U.value.failed)), 1)])
						])]),
						p("section", jt, [
							p("h4", null, [n[59] ||= x("累计结果 ", -1), p("small", null, f(N(V.value.total)) + " 个任务", 1)]),
							G.value.length ? (t(), b("div", Mt, [(t(!0), b(l, null, i(G.value, (e) => (t(), b("i", {
								key: e.key,
								style: u({
									width: e.value / Math.max(1, V.value.total) * 100 + "%",
									background: e.color
								})
							}, null, 4))), 128))])) : (t(), b("div", Nt)),
							p("div", Pt, [(t(!0), b(l, null, i(G.value, (e) => (t(), b("span", { key: e.key }, [p("i", { style: u({ background: e.color }) }, null, 4), x(f(e.label) + " " + f(N(e.value)), 1)]))), 128)), G.value.length ? s("", !0) : (t(), b("span", Ft, "暂无累计结果"))])
						])
					]),
					ge.value ? (t(), b("p", It, "注册功能未启用，历史任务仍可查看。")) : s("", !0)
				])
			])) : s("", !0)
		], 2));
	}
}), [["__scopeId", "data-v-0fbfb63f"]]);
// src/api/dashboard.ts
async function Q(e, t) {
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
function Rt(e = (e, t) => S(e, t), t) {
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
			let i = await Q(r, e);
			if (typeof i != "object" || !i || !("ok" in i) || i.ok !== !0) throw new C("能力检查返回无效数据", 200);
			return i;
		}
	};
}
// src/dashboard.ts
function zt(e, t = {}) {
	let n = _(Lt, {
		api: t.api || Rt(void 0, t.pendingCapabilities),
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
export { zt as mountDashboard };
