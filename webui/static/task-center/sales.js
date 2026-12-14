import { $ as e, A as t, C as n, F as r, K as i, L as a, M as o, R as s, S as c, U as l, _ as u, a as d, at as ee, c as f, d as p, ft as m, g as h, h as g, ht as _, i as v, j as y, l as te, m as b, n as x, nt as S, o as C, q as w, s as ne, ut as T, v as E, x as D } from "./_plugin-vue_export-helper-BjR0h-zT.js";
import { t as re } from "./ListPagination-BPrxmoJH.js";
import { n as O } from "./usePageScroll-LtKp46lw.js";
import { r as k } from "./client-B5R_MNgP.js";
// src/features/sales/SalesFilters.vue?vue&type=script&setup=true&lang.ts
var ie = { class: "sales-tabs-bar" }, A = {
	class: "sales-tabs",
	role: "tablist",
	"aria-label": "销售状态"
}, j = [
	"data-status",
	"aria-selected",
	"onClick"
], ae = { class: "ui-list-toolbar sales-toolbar" }, M = { class: "ui-list-toolbar__main" }, oe = { class: "ui-list-count" }, se = ["value"], N = ["value"], ce = /* @__PURE__ */ n({
	__name: "SalesFilters",
	props: {
		total: {},
		status: {},
		counts: {},
		query: {},
		sourceId: {},
		shopId: {},
		sources: {},
		shops: {}
	},
	emits: [
		"status",
		"update:query",
		"update:sourceId",
		"update:shopId",
		"search"
	],
	setup(e, { emit: t }) {
		let n = e, i = t, o = [
			[
				"",
				"全部",
				"all"
			],
			[
				"for_sale",
				"待售",
				"for_sale"
			],
			[
				"listed",
				"已上架",
				"listed"
			],
			[
				"sold",
				"已售出",
				"sold"
			]
		], c = b({
			get: () => n.query,
			set: (e) => i("update:query", e)
		}), l = b({
			get: () => n.sourceId,
			set: (e) => i("update:sourceId", e)
		}), u = b({
			get: () => n.shopId,
			set: (e) => i("update:shopId", e)
		});
		return (t, n) => (r(), E(p, null, [g("div", ie, [g("div", A, [(r(), E(p, null, a(o, ([t, n, r]) => g("button", {
			key: r,
			type: "button",
			role: "tab",
			"data-status": r,
			"aria-selected": e.status === t,
			class: m({ "is-active": e.status === t }),
			onClick: (e) => i("status", t)
		}, [D(_(n), 1), g("span", null, _(e.counts[r]), 1)], 10, j)), 64))]), s(t.$slots, "head-actions")]), g("div", ae, [g("div", M, [
			g("span", oe, _(e.total.toLocaleString()) + " 条", 1),
			w(g("input", {
				"onUpdate:modelValue": n[0] ||= (e) => c.value = e,
				class: "sales-search",
				type: "search",
				placeholder: "搜索邮箱、订单号或商品",
				"aria-label": "搜索销售条目",
				onKeyup: n[1] ||= f((e) => i("search"), ["enter"])
			}, null, 544), [[C, c.value]]),
			w(g("select", {
				"onUpdate:modelValue": n[2] ||= (e) => l.value = e,
				"aria-label": "账号来源"
			}, [n[4] ||= g("option", { value: "" }, "全部来源", -1), (r(!0), E(p, null, a(e.sources, (e) => (r(), E("option", {
				key: e.id,
				value: e.id
			}, _(e.name), 9, se))), 128))], 512), [[d, l.value]]),
			w(g("select", {
				"onUpdate:modelValue": n[3] ||= (e) => u.value = e,
				"aria-label": "店铺"
			}, [n[5] ||= g("option", { value: null }, "全部店铺", -1), (r(!0), E(p, null, a(e.shops, (e) => (r(), E("option", {
				key: e.id,
				value: e.id
			}, _(e.name), 9, N))), 128))], 512), [[d, u.value]]),
			s(t.$slots, "bulk-actions")
		]), s(t.$slots, "actions")])], 64));
	}
}), le = { class: "ui-table-scroll" }, ue = { class: "ui-table ui-table--sticky-end sales-table" }, de = { class: "ui-col-check" }, fe = ["checked", "indeterminate"], pe = { class: "ui-col-check" }, me = [
	"data-item-check",
	"checked",
	"aria-label",
	"onChange"
], he = {
	key: 0,
	class: "sales-error"
}, P = { key: 0 }, F = {
	key: 0,
	class: "sales-warning"
}, ge = {
	key: 1,
	class: "sales-muted"
}, I = { class: "sales-row-actions" }, L = ["onClick"], R = ["data-release-item", "onClick"], _e = /* @__PURE__ */ n({
	__name: "SalesTable",
	props: {
		items: {},
		selected: {},
		loading: { type: Boolean },
		error: {}
	},
	emits: [
		"select",
		"selectPage",
		"history",
		"release",
		"retry"
	],
	setup(e, { emit: t }) {
		let n = e, i = t, o = b(() => n.selected.size), s = b(() => n.items.length > 0 && n.items.every((e) => n.selected.has(e.id))), c = (e) => ({
			for_sale: "待售",
			listed: "已上架",
			sold: "已售出"
		})[e] || e || "全部", l = (e) => e.sync_status === "idle" ? e.listed_at ? "已同步" : e.status === "for_sale" ? "未上架" : "手工标记" : {
			pending: "等待上架",
			running: "同步中",
			success: "已同步",
			failed: "同步失败",
			paused: "已暂停",
			unknown: "待确认"
		}[e.sync_status] || "待确认", d = (e, t) => e == null ? "—" : `${e.toFixed(2)} ${t}`, ee = (e) => d(e.order_amount ?? (e.order_ref ? null : e.price ?? (e.status === "sold" ? null : e.product_price)), e.currency), f = (e) => e.order_amount == null ? e.order_ref ? "订单金额待补全" : e.price == null ? e.status === "sold" ? "售出金额未记录" : e.product_price == null ? "尚未产生订单" : "商品价 · 尚未售出" : "标记价格" : "订单实付", v = (e) => e === "sold" ? "success" : e === "listed" ? "active" : "neutral";
		return (t, n) => (r(), E("div", le, [g("table", ue, [g("thead", null, [g("tr", null, [
			g("th", de, [g("input", {
				type: "checkbox",
				checked: s.value,
				indeterminate: o.value > 0 && !s.value,
				"aria-label": "选择当前页",
				onChange: n[0] ||= (e) => i("selectPage", e.target.checked)
			}, null, 40, fe)]),
			n[2] ||= g("th", null, "账号与来源", -1),
			n[3] ||= g("th", null, "销售状态", -1),
			n[4] ||= g("th", null, "店铺 / 商品", -1),
			n[5] ||= g("th", null, "订单与金额", -1),
			n[6] ||= g("th", null, "同步与归档", -1),
			n[7] ||= g("th", null, "操作", -1)
		])]), g("tbody", null, [e.loading || e.error || !e.items.length ? (r(), h(O, {
			key: 0,
			colspan: 7,
			loading: e.loading,
			error: e.error,
			title: "暂无销售条目",
			text: "可从账号列表批量加入待售，或调整筛选条件。",
			"retry-label": "重试",
			onRetry: n[1] ||= (e) => i("retry")
		}, null, 8, ["loading", "error"])) : (r(!0), E(p, { key: 1 }, a(e.items, (t) => (r(), E("tr", {
			key: t.id,
			class: m({ "is-selected": e.selected.has(t.id) })
		}, [
			g("td", pe, [g("input", {
				"data-item-check": t.id,
				type: "checkbox",
				checked: e.selected.has(t.id),
				"aria-label": `选择销售条目 ${t.id}`,
				onChange: (e) => i("select", t.id, e.target.checked)
			}, null, 40, me)]),
			g("td", null, [g("strong", null, _(t.email), 1), g("small", null, _(t.source_id) + " · 账号 #" + _(t.account_id) + " · " + _(t.plan || "套餐未记录"), 1)]),
			g("td", null, [g("span", { class: m(["ui-badge", `ui-badge--${v(t.status)}`]) }, _(c(t.status)), 3), t.error_message ? (r(), E("small", he, _(t.error_message), 1)) : u("", !0)]),
			g("td", null, [g("strong", null, _(t.shop_name || "未上架"), 1), g("small", null, _(t.product_name || "尚未选择商品"), 1)]),
			g("td", null, [
				g("strong", null, _(ee(t)), 1),
				g("small", null, _(f(t)), 1),
				t.order_ref ? (r(), E("small", P, _(t.order_ref), 1)) : u("", !0)
			]),
			g("td", null, [
				g("span", { class: m(["ui-badge", t.sync_status === "failed" ? "ui-badge--danger" : t.sync_status === "running" ? "ui-badge--active" : ""]) }, _(l(t)), 3),
				t.archive_pending ? (r(), E("small", F, "归档待办")) : u("", !0),
				t.archived ? (r(), E("small", ge, "来源已归档")) : u("", !0)
			]),
			g("td", null, [g("div", I, [g("button", {
				type: "button",
				class: "ui-link",
				onClick: (e) => i("history", t)
			}, "历史", 8, L), g("button", {
				type: "button",
				class: "ui-link",
				"data-release-item": t.id,
				onClick: (e) => i("release", t.id, e)
			}, "移出贩卖区", 8, R)])])
		], 2))), 128))])])]));
	}
});
// src/api/salesListRead.ts
function z(e, t) {
	let { status: n, shopId: r, sourceId: i, q: a } = t.filters;
	return e.list({
		page: t.page,
		page_size: t.pageSize,
		status: n,
		shop_id: r,
		source_id: i,
		q: a
	});
}
// src/features/sales/useSalesList.ts
function ve(t, n = () => {}, r = () => {}) {
	let i = ee([]), a = S(0), o = S(1), s = S(20), c = S(""), l = S(null), u = S(""), d = S(""), f = S(""), p = S({
		all: 0,
		for_sale: 0,
		listed: 0,
		sold: 0
	}), m = S(/* @__PURE__ */ new Set()), h = S(!1), g = S(""), _ = S(!1), v = b(() => Math.max(1, Math.ceil(a.value / s.value))), y = 0, te = 0;
	function x() {
		m.value = /* @__PURE__ */ new Set();
	}
	function C() {
		let e = ++te;
		return y++, h.value = _.value, g.value = "", Promise.resolve().then(() => {
			if (e === te && _.value) return O();
		});
	}
	function w(e) {
		f.value = e;
	}
	function ne() {
		return d.value !== f.value && x(), d.value = f.value, o.value = 1, C();
	}
	function T() {
		return o.value = 1, x(), C();
	}
	function E(e) {
		if (u.value !== e) return u.value = e, T();
	}
	function D(e) {
		if (l.value !== e) return l.value = e, T();
	}
	function re(e) {
		l.value === e && (l.value = null, o.value = 1, x(), y++, te++, h.value = !1);
	}
	async function O() {
		te++, await k(!0);
	}
	async function k(e) {
		if (!_.value) return;
		let n = ++y;
		h.value = !0, g.value = "";
		try {
			let r = await z(t, {
				page: o.value,
				pageSize: s.value,
				filters: {
					status: c.value,
					shopId: l.value,
					sourceId: u.value,
					q: d.value
				}
			});
			if (n !== y) return;
			if (a.value = r.total, p.value = r.counts, o.value > v.value) {
				o.value = v.value, e ? await k(!1) : (i.value = [], g.value = "列表数据持续变化，页码已调整，请刷新后重试。");
				return;
			}
			i.value = r.items;
		} catch (e) {
			if (n !== y) return;
			g.value = e instanceof Error ? e.message : "销售列表加载失败，请稍后重试。";
		} finally {
			n === y && (h.value = !1);
		}
	}
	function ie(e) {
		if (c.value !== e) return c.value = e, T();
	}
	function A(e, t) {
		let n = new Set(m.value);
		(t === void 0 ? n.has(e) : !t) ? n.delete(e) : n.add(e), m.value = n;
	}
	function j(e) {
		let t = new Set(m.value);
		i.value.forEach((n) => e ? t.add(n.id) : t.delete(n.id)), m.value = t;
	}
	async function ae(e) {
		let i = [...m.value];
		if (!i.length) n("请先选择销售条目");
		else try {
			let a = await t.changeStatus({
				item_ids: i,
				status: e
			}), o = new Set(a.items.filter((e) => e.status === "failed" || e.error_code).map((e) => e.id));
			m.value = new Set(i.filter((e) => o.has(e))), r(a.items), a.failed_count ? n(`已完成 ${a.success_count} 项，失败 ${a.failed_count} 项`) : n(`已更新 ${a.success_count} 项`), await O();
		} catch (e) {
			n(e instanceof Error ? e.message : "批量修改状态失败，请稍后重试。");
		}
	}
	async function M(e) {
		let i = await t.releaseItems({ item_ids: e }), a = new Set(m.value);
		for (let e of i.items) e.status === "released" && !e.error_code ? a.delete(e.id) : a.add(e.id);
		m.value = a, r(i.items);
		let o = `已移出贩卖区 ${i.released_count} 项`;
		n(i.failed_count ? `${o}，失败 ${i.failed_count} 项` : o), await O();
	}
	function oe(e) {
		let t = Math.min(v.value, Math.max(1, e));
		t !== o.value && (o.value = t, C());
	}
	function se(e) {
		e !== s.value && (s.value = e, o.value = 1, C());
	}
	function N(e) {
		_.value !== e && (_.value = e, e ? O() : (y++, te++, h.value = !1));
	}
	return e(() => N(!1)), {
		items: i,
		total: a,
		page: o,
		pageSize: s,
		status: c,
		shopId: l,
		sourceId: u,
		query: d,
		queryDraft: f,
		counts: p,
		pages: v,
		selected: m,
		loading: h,
		error: g,
		visible: _,
		refresh: O,
		setVisible: N,
		setStatus: ie,
		toggle: A,
		togglePage: j,
		clearSelection: x,
		changeStatus: ae,
		releaseItems: M,
		setPage: oe,
		setSize: se,
		setQuery: w,
		setSource: E,
		setShop: D,
		search: ne,
		applyFilters: T,
		clearShopFilter: re
	};
}
// src/features/sales/SalesPage.vue?vue&type=script&setup=true&lang.ts
var ye = {
	class: "sales-page",
	"aria-label": "贩卖区"
}, be = ["inert"], xe = { class: "sales-head-actions" }, Se = {
	key: 0,
	class: "sales-bulk-actions",
	role: "group",
	"aria-label": "选中销售条目批量操作"
}, Ce = {
	class: "sales-selection",
	role: "status"
}, we = { class: "ui-list-toolbar__actions" }, Te = ["disabled"], Ee = ["disabled"], De = {
	key: 0,
	class: "ui-list-feedback is-error sales-meta-error",
	"data-sales-meta-error": "",
	role: "alert"
}, Oe = ["disabled"], ke = {
	key: 1,
	class: "ui-list-feedback is-error sales-receipt-banner",
	"data-sales-batch-receipts": "",
	role: "alert"
}, Ae = { class: "sales-receipt-head" }, je = { class: "sales-receipt-list" }, Me = ["data-shop-sync-error"], Ne = ["aria-busy"], Pe = { class: "sales-dialog-body" }, Fe = {
	key: 0,
	class: "sales-notice sales-notice--warning",
	role: "alert"
}, Ie = ["disabled"], Le = ["disabled"], Re = {
	key: 1,
	class: "sales-dialog",
	role: "dialog",
	"aria-modal": "true",
	"aria-labelledby": "salesListingTitle"
}, ze = { class: "sales-dialog-body" }, Be = ["value"], Ve = {
	key: 0,
	class: "sales-notice sales-notice--warning"
}, He = ["value", "disabled"], Ue = ["disabled"], We = {
	key: 2,
	class: "sales-dialog",
	role: "dialog",
	"aria-modal": "true",
	"aria-labelledby": "salesAddTitle"
}, Ge = { class: "sales-dialog-body" }, Ke = ["value"], qe = ["disabled"], Je = {
	key: 3,
	class: "sales-dialog sales-dialog--wide",
	role: "dialog",
	"aria-modal": "true",
	"aria-labelledby": "salesManagementTitle"
}, Ye = { class: "sales-management-tabs" }, Xe = { class: "sales-dialog-body sales-management" }, Ze = { class: "sales-config-list" }, Qe = {
	key: 0,
	class: "sales-error"
}, $e = { class: "sales-config-actions" }, et = ["disabled", "onClick"], tt = ["disabled", "onClick"], nt = [
	"data-delete-shop",
	"disabled",
	"onClick"
], rt = ["aria-labelledby"], it = ["id"], at = {
	key: 0,
	class: "sales-error",
	role: "alert"
}, ot = { class: "sales-config-actions" }, st = ["disabled"], ct = ["disabled"], lt = {
	key: 0,
	class: "sales-empty"
}, ut = { class: "sales-form-grid" }, dt = { class: "sales-check" }, ft = ["disabled"], pt = { class: "sales-config-list" }, mt = ["onClick"], ht = { class: "sales-form-grid" }, gt = ["disabled"], _t = { class: "sales-check" }, vt = {
	key: 4,
	class: "sales-dialog sales-dialog--wide",
	role: "dialog",
	"aria-modal": "true",
	"aria-labelledby": "salesJobsTitle"
}, yt = ["disabled"], bt = { class: "sales-dialog-body sales-jobs" }, xt = {
	key: 0,
	class: "sales-empty"
}, St = {
	key: 1,
	class: "sales-notice sales-notice--warning",
	role: "alert"
}, Ct = {
	key: 2,
	class: "sales-empty"
}, wt = { key: 0 }, Tt = { key: 1 }, Et = { key: 2 }, Dt = ["onClick"], Ot = {
	key: 5,
	class: "sales-dialog sales-dialog--wide",
	role: "dialog",
	"aria-modal": "true",
	"aria-labelledby": "salesEventsTitle"
}, kt = { class: "sales-dialog-body sales-events" }, At = {
	key: 0,
	class: "sales-empty"
}, jt = {
	key: 1,
	class: "sales-notice sales-notice--warning",
	role: "alert"
}, Mt = {
	key: 2,
	class: "sales-empty"
}, Nt = { class: "sales-event-head" }, Pt = {
	key: 0,
	class: "sales-event-changes"
}, Ft = {
	key: 1,
	class: "sales-event-raw"
}, B = /* @__PURE__ */ n({
	__name: "SalesPage",
	props: {
		api: {},
		initialVisible: {
			type: Boolean,
			default: !0
		},
		notify: {},
		executorId: { default: "local" },
		openTask: {}
	},
	setup(e, { expose: n }) {
		let s = e, ee = s.notify || ((e) => {}), f = S([]), h = S([]), x = S([]), O = S(!1), k = S(""), ie = S(!1), A = S(s.initialVisible), j = S(!1), ae = S(!1), M = S("shops"), oe = S(!1), se = S([]), N = S(!1), le = S(""), ue = S(!1), de = S([]), fe = S(null), pe = S(!1), me = S(""), he = S([]), P = S(null), F = S(null), ge = S(!1), I = S(null), L = S(!1), R = S(""), z = S(!1), B = S("local"), It = S(""), V = S(!1), H = S({
			id: "",
			name: "",
			kind: "remote",
			base_url: "",
			auth_env: "",
			enabled: !0
		}), U = S({
			name: "",
			platform: "liandong",
			base_url: "https://wzyp.cn",
			token_env: "",
			enabled: !1,
			owner_id: s.executorId,
			sync_interval: 60
		}), W = S(null), G = S(null), Lt = S(null), K = S(!1), q = S(""), Rt = S(null), J = S(null), zt = S(null), Bt = b(() => h.value.filter((e) => e.error_code && (X.shopId.value == null || X.shopId.value === e.id))), Vt = (e) => e.error_code === "shop_auth_invalid" ? "商户授权已失效，请更新 Token 后检查连接，再重新同步。" : e.error_message || `同步失败（${e.error_code}）`, Ht = (e) => e ? new Date(e).toLocaleString("zh-CN", { hour12: !1 }) : "尚未成功同步";
		b(() => X.items.value.filter((e) => X.selected.value.has(e.id)));
		let Ut = b(() => {
			let e = h.value.find((e) => e.id === P.value);
			return e && e.owner_id !== s.executorId ? `当前执行端为 ${s.executorId}，店铺绑定 ${e.owner_id}；提交后由后端校验执行端权限。` : "";
		});
		function Y(e) {
			ee(e);
		}
		let X = ve(s.api, (e) => Y(e), (e) => {
			he.value = e.filter((e) => e.status === "failed" || !!e.error_code);
		}), Wt = b(() => X.selected.value.size), Gt = b(() => !!I.value || j.value || ae.value || oe.value || ue.value || z.value), Kt = 0, qt = 0, Jt = 0;
		async function Z() {
			let e = ++Kt;
			O.value = !0, k.value = "";
			try {
				let [t, n] = await Promise.all([s.api.sources(), s.api.shops()]);
				if (e !== Kt || !A.value) return;
				f.value = t.sources, h.value = n.shops, !B.value && f.value[0] && (B.value = f.value[0].id), ie.value = !0;
			} catch (t) {
				e === Kt && A.value && (k.value = t instanceof Error ? t.message : "销售配置加载失败，请重试。");
			} finally {
				e === Kt && (O.value = !1);
			}
		}
		async function Yt(e) {
			if (x.value = [], F.value = null, e != null) try {
				x.value = (await s.api.products(e)).products;
			} catch (e) {
				Y(e instanceof Error ? e.message : "商品加载失败，请重试。");
			}
		}
		async function Xt() {
			await Promise.all([Z(), X.refresh()]);
		}
		function Zt(e) {
			A.value = e, X.setVisible(e);
		}
		function Qt() {
			Wt.value ? (J.value = document.activeElement, j.value = !0, P.value = h.value.find((e) => e.enabled)?.id || h.value[0]?.id || null, P.value != null && Yt(P.value), Q()) : Y("请先选择待售条目。");
		}
		async function $t() {
			if (P.value == null || F.value == null) Y("请选择店铺和商品。");
			else {
				ge.value = !0;
				try {
					let e = await s.api.listItems({
						shop_id: P.value,
						product_id: F.value,
						item_ids: [...X.selected.value],
						request_key: globalThis.crypto?.randomUUID?.() || `sales-${Date.now()}`
					});
					X.clearSelection(), j.value = !1, Y(`上架任务已受理：${e.task_id}`), await X.refresh();
				} catch (e) {
					Y(e instanceof Error ? e.message : "上架任务提交失败，请重试。");
				} finally {
					ge.value = !1;
				}
			}
		}
		function en(e, t) {
			e.length && !Gt.value && (J.value = t.currentTarget, I.value = [...e], R.value = "", Q());
		}
		async function tn() {
			if (I.value && !L.value) {
				L.value = !0, R.value = "";
				try {
					await X.releaseItems(I.value);
				} catch (e) {
					R.value = e instanceof TypeError ? "网络请求失败，请重试。" : e instanceof Error ? e.message : "移出请求失败，请重试。";
					return;
				} finally {
					L.value = !1;
				}
				$();
			}
		}
		async function nn() {
			let e = It.value.split(/[,\s，]+/).map((e) => Number(e)).filter((e) => Number.isSafeInteger(e) && e > 0);
			if (!B.value || !e.length) Y("请输入账号 ID，并选择账号来源。");
			else {
				V.value = !0;
				try {
					let t = await s.api.addItems({
						source_id: B.value,
						account_ids: [...new Set(e)]
					});
					z.value = !1, It.value = "", Y(t.failed_count ? `已加入 ${t.success_count} 个，失败 ${t.failed_count} 个` : `已加入 ${t.success_count} 个`), await X.refresh();
				} catch (e) {
					Y(e instanceof Error ? e.message : "加入待售失败，请重试。");
				} finally {
					V.value = !1;
				}
			}
		}
		async function rn() {
			if (X.shopId.value == null) Y("请先选择店铺。");
			else try {
				Y(`同步任务已受理：${(await s.api.syncShop(X.shopId.value, globalThis.crypto?.randomUUID?.() || `sync-${Date.now()}`)).task_id}`), await Z(), await X.refresh();
			} catch (e) {
				Y(e instanceof Error ? e.message : "同步任务提交失败，请重试。");
			}
		}
		async function an(e) {
			try {
				Y(`连接成功，已读取 ${(await s.api.checkShop(e)).product_count} 个商品。`), await Z();
			} catch (e) {
				Y(e instanceof Error ? e.message : "店铺连接检查失败，请重试。");
			}
		}
		async function on() {
			J.value = document.activeElement, oe.value = !0, se.value = [], le.value = "", N.value = !0;
			let e = ++qt;
			try {
				let t = await s.api.jobs();
				e === qt && (se.value = t.jobs);
			} catch (t) {
				e === qt && (le.value = t instanceof Error ? t.message : "任务回执加载失败，请重试。");
			} finally {
				e === qt && (N.value = !1);
			}
			Q();
		}
		async function sn(e) {
			J.value = document.activeElement, fe.value = e, ue.value = !0, de.value = [], me.value = "", pe.value = !0;
			let t = ++Jt;
			try {
				let n = await s.api.events(e.id);
				t === Jt && (de.value = n.events);
			} catch (e) {
				t === Jt && (me.value = e instanceof Error ? e.message : "历史记录加载失败，请重试。");
			} finally {
				t === Jt && (pe.value = !1);
			}
			Q();
		}
		function cn(e) {
			W.value = e.id, U.value = { ...e };
		}
		function ln() {
			W.value = null, U.value = {
				name: "",
				platform: "liandong",
				base_url: "https://wzyp.cn",
				token_env: "",
				enabled: !1,
				owner_id: s.executorId,
				sync_interval: 60
			};
		}
		function un(e) {
			Lt.value = e, q.value = "";
		}
		async function dn() {
			let e = Lt.value;
			if (e && !K.value) {
				K.value = !0, q.value = "";
				try {
					let t = await s.api.deleteShop(e.id);
					W.value === e.id && ln(), P.value === e.id && (P.value = null, x.value = [], F.value = null), X.clearShopFilter(e.id), Lt.value = null, Y(t.archived ? "店铺已移除，销售历史已保留。" : "店铺已删除。"), await Promise.all([Z(), X.refresh()]);
				} catch (e) {
					q.value = e instanceof Error ? e.message : "店铺删除失败，请重试。";
				} finally {
					K.value = !1;
				}
			}
		}
		function fn(e) {
			G.value = e.id, H.value = { ...e };
		}
		async function pn() {
			if (!H.value.id || !H.value.name) {
				Y("请填写来源 ID 和名称。");
				return;
			}
			let e = H.value, t = {
				id: G.value || e.id,
				name: e.name,
				kind: e.kind,
				base_url: e.base_url || "",
				auth_env: e.auth_env || "",
				enabled: e.enabled !== !1
			};
			try {
				await s.api.saveSource(t), Y("来源已保存。"), await Z(), G.value = null, H.value = {
					id: "",
					name: "",
					kind: "remote",
					base_url: "",
					auth_env: "",
					enabled: !0
				};
			} catch (e) {
				Y(e instanceof Error ? e.message : "来源保存失败，请重试。");
			}
		}
		async function mn() {
			if (!U.value.name) {
				Y("请填写店铺名称。");
				return;
			}
			let e = U.value, t = {
				id: W.value || e.id,
				name: e.name,
				platform: e.platform || "liandong",
				base_url: e.base_url || "https://wzyp.cn",
				token_env: e.token_env || "",
				enabled: e.enabled === !0,
				owner_id: e.owner_id || s.executorId,
				sync_interval: Number(e.sync_interval ?? 60)
			};
			try {
				await s.api.saveShop(t), Y("店铺已保存。"), await Z(), W.value = null, U.value = {
					name: "",
					platform: "liandong",
					base_url: "https://wzyp.cn",
					token_env: "",
					enabled: !1,
					owner_id: s.executorId,
					sync_interval: 60
				};
			} catch (e) {
				Y(e instanceof Error ? e.message : "店铺保存失败，请重试。");
			}
		}
		async function Q() {
			await new Promise((e) => requestAnimationFrame(e)), Rt.value?.querySelector("button,input,select")?.focus();
		}
		function $() {
			if (K.value || L.value) return;
			let e = J.value;
			I.value ? (I.value = null, R.value = "", t(() => {
				(e?.isConnected ? e : zt.value?.querySelector("[data-sales-refresh]"))?.focus({ preventScroll: !0 });
			})) : e?.focus({ preventScroll: !0 }), j.value = !1, ae.value = !1, oe.value = !1, ue.value = !1, z.value = !1, Lt.value = null, q.value = "", qt++, Jt++, J.value = null;
		}
		function hn(e) {
			e.key === "Escape" && Gt.value && (e.preventDefault(), $());
		}
		let gn = (e) => ({
			sync: "同步店铺",
			list: "上架商品",
			sales_sync: "销售同步"
		})[e] || e || "销售任务", _n = (e) => ({
			queued: "排队中",
			waiting: "等待中",
			running: "执行中",
			settling: "收口中",
			success: "已完成",
			completed: "已完成",
			failed: "失败",
			partial_success: "部分成功",
			interrupted: "已中断",
			cancelling: "停止中",
			cancelled: "已取消",
			stopped: "已停止",
			for_sale: "待售",
			listed: "已上架",
			sold: "已售出",
			archived: "已归档"
		})[e] || e || "待确认";
		function vn(e) {
			let t = e && typeof e == "object" && !Array.isArray(e) ? e : {}, n = Array.isArray(t.items) ? t.items : [], r = (e) => typeof t[e] == "number" && Number.isFinite(t[e]) ? Number(t[e]) : null, i = r("total") ?? n.length, a = r("success_count") ?? n.filter((e) => [
				"success",
				"completed",
				"listed",
				"sold",
				"archived"
			].includes(String(e.status || ""))).length, o = r("failed_count") ?? n.filter((e) => !!e.error_code || ["failed", "error"].includes(String(e.status || ""))).length, s = r("archived_count"), c = r("archive_failed_count"), l = [
				`共 ${i} 项`,
				`成功 ${a} 项`,
				`失败 ${o} 项`
			];
			return (s != null || c != null) && l.push(`已归档 ${s ?? 0} 项`, `归档失败 ${c ?? 0} 项`), l.join("，");
		}
		function yn(e) {
			let t = e && typeof e == "object" ? e : {}, n = t.result_summary;
			return n && typeof n == "object" && !Array.isArray(n) && Array.isArray(n.items) ? n.items : Array.isArray(n) ? n : Array.isArray(t.items) ? t.items : [];
		}
		function bn(e) {
			let t = e && typeof e == "object" ? e : {}, n = String(t.task_id || ""), r = t.run_id == null ? void 0 : String(t.run_id);
			(n || r) && s.openTask?.(n, r);
		}
		return l(() => X.shopId.value, (e) => {
			e != null && Yt(e);
		}), o(() => {
			document.addEventListener("keydown", hn), A.value && (X.setVisible(!0), Z());
		}), l(A, (e) => {
			e && !ie.value && Z(), e || (Kt++, qt++, Jt++);
		}), y(() => document.removeEventListener("keydown", hn)), n({
			setVisible: Zt,
			refresh: () => Promise.all([X.refresh(), Z()]),
			addAccounts: (e, t) => {
				B.value = e, It.value = t.join(","), z.value = !0, Q();
			},
			closeDialogs: $
		}), (e, t) => w((r(), E("section", ye, [g("div", {
			ref_key: "workspace",
			ref: zt,
			class: "ui-list sales-workspace",
			inert: !!I.value
		}, [
			c(ce, {
				total: T(X).total.value,
				status: T(X).status.value,
				counts: T(X).counts.value,
				query: T(X).queryDraft.value,
				"source-id": T(X).sourceId.value,
				"shop-id": T(X).shopId.value,
				sources: f.value,
				shops: h.value,
				onStatus: T(X).setStatus,
				"onUpdate:query": T(X).setQuery,
				"onUpdate:sourceId": T(X).setSource,
				"onUpdate:shopId": T(X).setShop,
				onSearch: T(X).search
			}, {
				"head-actions": i(() => [g("div", xe, [
					g("button", {
						type: "button",
						class: "ui-button ui-button--primary",
						"data-open-add": "",
						onClick: t[0] ||= (e) => {
							z.value = !0, Q();
						}
					}, "加入待售"),
					g("button", {
						type: "button",
						class: "ui-button",
						"data-open-management": "",
						onClick: t[1] ||= (e) => {
							ae.value = !0, M.value = "shops", Q();
						}
					}, "店铺与来源"),
					g("button", {
						type: "button",
						class: "ui-button",
						"data-open-jobs": "",
						onClick: on
					}, "任务回执")
				])]),
				"bulk-actions": i(() => [Wt.value ? (r(), E("div", Se, [
					g("span", Ce, "已选 " + _(Wt.value) + " 项", 1),
					g("button", {
						type: "button",
						class: "ui-button",
						"data-open-listing": "",
						onClick: Qt
					}, "选择商品上架"),
					g("button", {
						type: "button",
						class: "ui-button",
						"data-bulk-status": "listed",
						onClick: t[2] ||= (e) => T(X).changeStatus("listed")
					}, "标记已上架"),
					g("button", {
						type: "button",
						class: "ui-button",
						"data-bulk-status": "sold",
						onClick: t[3] ||= (e) => T(X).changeStatus("sold")
					}, "标记已售出"),
					g("button", {
						type: "button",
						class: "ui-button",
						"data-bulk-status": "for_sale",
						onClick: t[4] ||= (e) => T(X).changeStatus("for_sale")
					}, "撤销售出"),
					g("button", {
						type: "button",
						class: "ui-button",
						"data-bulk-release": "",
						onClick: t[5] ||= (e) => en([...T(X).selected.value], e)
					}, "移出贩卖区")
				])) : u("", !0)]),
				actions: i(() => [g("div", we, [g("button", {
					type: "button",
					class: "ui-button ui-refresh-button",
					"data-sales-refresh": "",
					disabled: T(X).loading.value,
					onClick: Xt
				}, _(T(X).loading.value ? "刷新中…" : "刷新"), 9, Te), g("button", {
					type: "button",
					class: "ui-button",
					disabled: T(X).shopId.value == null,
					onClick: rn
				}, "立即同步", 8, Ee)])]),
				_: 1
			}, 8, [
				"total",
				"status",
				"counts",
				"query",
				"source-id",
				"shop-id",
				"sources",
				"shops",
				"onStatus",
				"onUpdate:query",
				"onUpdate:sourceId",
				"onUpdate:shopId",
				"onSearch"
			]),
			k.value ? (r(), E("div", De, [g("span", null, _(k.value), 1), g("button", {
				type: "button",
				class: "ui-link",
				disabled: O.value,
				onClick: Z
			}, "重试", 8, Oe)])) : u("", !0),
			he.value.length ? (r(), E("div", ke, [g("div", Ae, [t[30] ||= g("span", null, "以下条目处理失败，已保留勾选以便重试。", -1), g("button", {
				type: "button",
				class: "ui-link",
				"data-dismiss-receipts": "",
				onClick: t[6] ||= (e) => he.value = []
			}, "关闭")]), g("ul", je, [(r(!0), E(p, null, a(he.value, (e) => (r(), E("li", { key: e.id }, [
				D("#" + _(e.id) + " · " + _(e.status), 1),
				e.error_code ? (r(), E(p, { key: 0 }, [D(" · " + _(e.error_code), 1)], 64)) : u("", !0),
				e.message ? (r(), E(p, { key: 1 }, [D("：" + _(e.message), 1)], 64)) : u("", !0)
			]))), 128))])])) : u("", !0),
			(r(!0), E(p, null, a(Bt.value, (e) => (r(), E("div", {
				key: e.id,
				class: "sales-sync-error",
				"data-shop-sync-error": e.id,
				role: "alert"
			}, [g("strong", null, _(e.name) + "：" + _(Vt(e)), 1), g("span", null, "上次成功同步：" + _(Ht(e.last_synced_at)) + "；列表保留上次确认的数据。", 1)], 8, Me))), 128)),
			c(_e, {
				items: T(X).items.value,
				selected: T(X).selected.value,
				loading: T(X).loading.value,
				error: T(X).error.value,
				onSelect: T(X).toggle,
				onSelectPage: T(X).togglePage,
				onHistory: sn,
				onRelease: t[7] ||= (e, t) => en([e], t),
				onRetry: T(X).refresh
			}, null, 8, [
				"items",
				"selected",
				"loading",
				"error",
				"onSelect",
				"onSelectPage",
				"onRetry"
			]),
			c(re, {
				page: T(X).page.value,
				size: T(X).pageSize.value,
				pages: T(X).pages.value,
				total: T(X).total.value,
				busy: T(X).loading.value,
				"page-sizes": [
					20,
					50,
					100
				],
				label: "销售条目分页",
				"onUpdate:page": T(X).setPage,
				"onUpdate:size": T(X).setSize
			}, null, 8, [
				"page",
				"size",
				"pages",
				"total",
				"busy",
				"onUpdate:page",
				"onUpdate:size"
			])
		], 8, be), Gt.value ? (r(), E("div", {
			key: 0,
			ref_key: "dialog",
			ref: Rt,
			class: "sales-modal-backdrop",
			onClick: te($, ["self"])
		}, [I.value ? (r(), E("section", {
			key: 0,
			class: "sales-dialog",
			role: "alertdialog",
			"aria-modal": "true",
			"aria-labelledby": "salesReleaseTitle",
			"aria-describedby": "salesReleaseImpact",
			"aria-busy": L.value
		}, [
			g("header", null, [g("div", null, [t[31] ||= g("h2", { id: "salesReleaseTitle" }, "移出贩卖区", -1), g("p", null, "将 " + _(I.value.length) + " 个销售条目移出贩卖区。", 1)])]),
			g("div", Pe, [t[32] ||= g("div", { id: "salesReleaseImpact" }, "源账号、销售历史和原归档状态会保留。有关联库存的条目请先撤回平台库存。同店有活动销售任务时，请等任务结束再操作。已有成交或订单的条目无法移出。", -1), R.value ? (r(), E("div", Fe, _(R.value), 1)) : u("", !0)]),
			g("footer", null, [g("button", {
				type: "button",
				class: "ui-button",
				"data-cancel-release": "",
				disabled: L.value,
				onClick: $
			}, "取消", 8, Ie), g("button", {
				type: "button",
				class: "ui-button ui-button--primary",
				"data-confirm-release": "",
				disabled: L.value,
				onClick: tn
			}, _(L.value ? "移出中…" : "确认移出"), 9, Le)])
		], 8, Ne)) : j.value ? (r(), E("section", Re, [
			g("header", null, [g("div", null, [t[33] ||= g("h2", { id: "salesListingTitle" }, "选择店铺商品", -1), g("p", null, "将 " + _(Wt.value) + " 个销售条目提交为持久上架任务。", 1)]), g("button", {
				type: "button",
				class: "ui-button",
				onClick: $
			}, "关闭")]),
			g("div", ze, [
				g("label", null, [t[35] ||= D("店铺", -1), w(g("select", {
					"onUpdate:modelValue": t[8] ||= (e) => P.value = e,
					onChange: t[9] ||= (e) => Yt(P.value)
				}, [t[34] ||= g("option", { value: null }, "请选择", -1), (r(!0), E(p, null, a(h.value, (e) => (r(), E("option", {
					key: e.id,
					value: e.id
				}, _(e.name), 9, Be))), 128))], 544), [[d, P.value]])]),
				Ut.value ? (r(), E("p", Ve, _(Ut.value), 1)) : u("", !0),
				g("label", null, [t[37] ||= D("商品", -1), w(g("select", { "onUpdate:modelValue": t[10] ||= (e) => F.value = e }, [t[36] ||= g("option", { value: null }, "请选择", -1), (r(!0), E(p, null, a(x.value, (e) => (r(), E("option", {
					key: e.id,
					value: e.id,
					disabled: e.status === "unavailable"
				}, _(e.name) + " · " + _(e.goods_key), 9, He))), 128))], 512), [[d, F.value]])])
			]),
			g("footer", null, [g("button", {
				type: "button",
				class: "ui-button",
				onClick: $
			}, "取消"), g("button", {
				type: "button",
				class: "ui-button ui-button--primary",
				"data-listing-submit": "",
				disabled: ge.value,
				onClick: $t
			}, _(ge.value ? "提交中…" : "提交上架"), 9, Ue)])
		])) : z.value ? (r(), E("section", We, [
			g("header", null, [t[38] ||= g("div", null, [g("h2", { id: "salesAddTitle" }, "加入待售"), g("p", null, "只读取所选来源的账号摘要，不显示密码、Token 或完整交付材料。")], -1), g("button", {
				type: "button",
				class: "ui-button",
				onClick: $
			}, "关闭")]),
			g("div", Ge, [g("label", null, [t[39] ||= D("账号来源", -1), w(g("select", { "onUpdate:modelValue": t[11] ||= (e) => B.value = e }, [(r(!0), E(p, null, a(f.value, (e) => (r(), E("option", {
				key: e.id,
				value: e.id
			}, _(e.name), 9, Ke))), 128))], 512), [[d, B.value]])]), g("label", null, [t[40] ||= D("账号 ID", -1), w(g("input", {
				"onUpdate:modelValue": t[12] ||= (e) => It.value = e,
				inputmode: "numeric",
				placeholder: "例如 1024,1025"
			}, null, 512), [[C, It.value]])])]),
			g("footer", null, [g("button", {
				type: "button",
				class: "ui-button",
				onClick: $
			}, "取消"), g("button", {
				type: "button",
				class: "ui-button ui-button--primary",
				disabled: V.value,
				onClick: nn
			}, _(V.value ? "加入中…" : "加入待售"), 9, qe)])
		])) : ae.value ? (r(), E("section", Je, [
			g("header", null, [t[41] ||= g("div", null, [g("h2", { id: "salesManagementTitle" }, "店铺与来源"), g("p", null, "这里只保存环境变量名称，不保存或展示真实 Token、授权码和交付资料。")], -1), g("button", {
				type: "button",
				class: "ui-button",
				onClick: $
			}, "关闭")]),
			g("div", Ye, [g("button", {
				type: "button",
				class: m({ "is-active": M.value === "shops" }),
				onClick: t[13] ||= (e) => M.value = "shops"
			}, "店铺", 2), g("button", {
				type: "button",
				class: m({ "is-active": M.value === "sources" }),
				onClick: t[14] ||= (e) => M.value = "sources"
			}, "账号来源", 2)]),
			g("div", Xe, [M.value === "shops" ? (r(), E(p, { key: 0 }, [g("div", Ze, [(r(!0), E(p, null, a(h.value, (e) => (r(), E("article", { key: e.id }, [
				g("strong", null, _(e.name), 1),
				g("span", null, _(e.platform) + " · " + _(e.enabled ? "已启用" : "未启用") + " · " + _(e.token_env || "未配置环境变量") + " · Token " + _(e.token_configured ? "已配置" : "缺失"), 1),
				e.error_code ? (r(), E("span", Qe, _(Vt(e)), 1)) : u("", !0),
				g("span", null, "上次成功同步：" + _(Ht(e.last_synced_at)), 1),
				g("div", $e, [
					g("button", {
						type: "button",
						class: "ui-link",
						disabled: K.value,
						onClick: (t) => cn(e)
					}, "编辑", 8, et),
					g("button", {
						type: "button",
						class: "ui-link",
						disabled: K.value,
						onClick: (t) => an(e.id)
					}, "检查连接", 8, tt),
					g("button", {
						type: "button",
						class: "ui-link sales-delete-action",
						"data-delete-shop": e.id,
						disabled: K.value,
						onClick: (t) => un(e)
					}, "删除", 8, nt)
				]),
				Lt.value?.id === e.id ? (r(), E("div", {
					key: 1,
					class: "sales-delete-confirm",
					role: "alertdialog",
					"aria-labelledby": `deleteShopTitle-${e.id}`
				}, [
					g("strong", { id: `deleteShopTitle-${e.id}` }, "删除店铺“" + _(e.name) + "”？", 9, it),
					t[42] ||= g("p", null, "空店铺将直接删除；已有销售记录的店铺会移出列表并停止同步，历史记录继续保留。店铺平台上的商品和库存不会被删除。", -1),
					q.value ? (r(), E("p", at, _(q.value), 1)) : u("", !0),
					g("div", ot, [g("button", {
						type: "button",
						class: "ui-button",
						"data-cancel-delete-shop": "",
						disabled: K.value,
						onClick: t[15] ||= (e) => {
							Lt.value = null, q.value = "";
						}
					}, "取消", 8, st), g("button", {
						type: "button",
						class: "ui-button sales-delete-action",
						"data-confirm-delete-shop": "",
						disabled: K.value,
						onClick: dn
					}, _(K.value ? "删除中…" : "确认删除"), 9, ct)])
				], 8, rt)) : u("", !0)
			]))), 128)), h.value.length ? u("", !0) : (r(), E("p", lt, "还没有店铺配置。"))]), g("div", ut, [
				g("label", null, [t[43] ||= D("店铺名称", -1), w(g("input", { "onUpdate:modelValue": t[16] ||= (e) => U.value.name = e }, null, 512), [[C, U.value.name]])]),
				g("label", null, [t[44] ||= D("Token 环境变量", -1), w(g("input", {
					"onUpdate:modelValue": t[17] ||= (e) => U.value.token_env = e,
					placeholder: "LIANDONG_TOKEN"
				}, null, 512), [[C, U.value.token_env]])]),
				g("label", null, [t[45] ||= D("基础地址", -1), w(g("input", { "onUpdate:modelValue": t[18] ||= (e) => U.value.base_url = e }, null, 512), [[C, U.value.base_url]])]),
				g("label", null, [t[46] ||= D("执行端", -1), w(g("input", { "onUpdate:modelValue": t[19] ||= (e) => U.value.owner_id = e }, null, 512), [[C, U.value.owner_id]])]),
				g("label", null, [t[47] ||= D("同步周期（秒）", -1), w(g("input", {
					"onUpdate:modelValue": t[20] ||= (e) => U.value.sync_interval = e,
					type: "number",
					min: "1",
					step: "1"
				}, null, 512), [[
					C,
					U.value.sync_interval,
					void 0,
					{ number: !0 }
				]])]),
				g("label", dt, [w(g("input", {
					"onUpdate:modelValue": t[21] ||= (e) => U.value.enabled = e,
					type: "checkbox"
				}, null, 512), [[v, U.value.enabled]]), t[48] ||= D("启用店铺", -1)]),
				g("button", {
					type: "button",
					class: "ui-button ui-button--primary",
					disabled: K.value,
					onClick: mn
				}, _(W.value ? "保存修改" : "保存店铺"), 9, ft),
				W.value ? (r(), E("button", {
					key: 0,
					type: "button",
					class: "ui-link",
					onClick: ln
				}, "新建店铺")) : u("", !0)
			])], 64)) : (r(), E(p, { key: 1 }, [g("div", pt, [(r(!0), E(p, null, a(f.value, (e) => (r(), E("article", { key: e.id }, [
				g("strong", null, _(e.name), 1),
				g("span", null, _(e.id) + " · " + _(e.kind === "remote" ? "远端" : "本地") + " · " + _(e.enabled ? "已启用" : "未启用") + " · Auth " + _(e.auth_configured ? "已配置" : "缺失"), 1),
				g("button", {
					type: "button",
					class: "ui-link",
					onClick: (t) => fn(e)
				}, "编辑", 8, mt)
			]))), 128))]), g("div", ht, [
				g("label", null, [t[49] ||= D("来源 ID", -1), w(g("input", {
					"onUpdate:modelValue": t[22] ||= (e) => H.value.id = e,
					placeholder: "oracle",
					disabled: !!G.value
				}, null, 8, gt), [[C, H.value.id]])]),
				g("label", null, [t[50] ||= D("来源名称", -1), w(g("input", { "onUpdate:modelValue": t[23] ||= (e) => H.value.name = e }, null, 512), [[C, H.value.name]])]),
				g("label", null, [t[51] ||= D("基础地址", -1), w(g("input", { "onUpdate:modelValue": t[24] ||= (e) => H.value.base_url = e }, null, 512), [[C, H.value.base_url]])]),
				g("label", null, [t[52] ||= D("Auth 环境变量", -1), w(g("input", {
					"onUpdate:modelValue": t[25] ||= (e) => H.value.auth_env = e,
					placeholder: "ORACLE_SALES_AUTH"
				}, null, 512), [[C, H.value.auth_env]])]),
				g("label", null, [t[54] ||= D("来源类型", -1), w(g("select", { "onUpdate:modelValue": t[26] ||= (e) => H.value.kind = e }, [...t[53] ||= [g("option", { value: "local" }, "本地", -1), g("option", { value: "remote" }, "远端", -1)]], 512), [[d, H.value.kind]])]),
				g("label", _t, [w(g("input", {
					"onUpdate:modelValue": t[27] ||= (e) => H.value.enabled = e,
					type: "checkbox"
				}, null, 512), [[v, H.value.enabled]]), t[55] ||= D("启用来源", -1)]),
				g("button", {
					type: "button",
					class: "ui-button ui-button--primary",
					onClick: pn
				}, _(G.value ? "保存修改" : "保存来源"), 1),
				G.value ? (r(), E("button", {
					key: 0,
					type: "button",
					class: "ui-link",
					onClick: t[28] ||= (e) => {
						G.value = null, H.value = {
							id: "",
							name: "",
							kind: "remote",
							base_url: "",
							auth_env: "",
							enabled: !0
						};
					}
				}, "新建来源")) : u("", !0)
			])], 64))])
		])) : oe.value ? (r(), E("section", vt, [g("header", null, [
			t[56] ||= g("div", null, [g("h2", { id: "salesJobsTitle" }, "任务回执"), g("p", null, "销售同步与上架任务按逐项结果展示，未知结果仍可重试。")], -1),
			g("button", {
				type: "button",
				class: "ui-button",
				disabled: N.value,
				onClick: on
			}, "刷新回执", 8, yt),
			g("button", {
				type: "button",
				class: "ui-button",
				onClick: $
			}, "关闭")
		]), g("div", bt, [N.value ? (r(), E("p", xt, "正在读取任务回执…")) : le.value ? (r(), E("p", St, [D(_(le.value) + " ", 1), g("button", {
			type: "button",
			class: "ui-link",
			onClick: on
		}, "重试")])) : se.value.length ? u("", !0) : (r(), E("p", Ct, "暂无销售任务。")), (r(!0), E(p, null, a(se.value, (e) => (r(), E("article", { key: String(e.id) }, [
			g("strong", null, _(gn(e.action)) + " · " + _(_n(e.status)), 1),
			g("span", null, [D("任务 " + _(e.task_id || e.id), 1), e.error_code ? (r(), E(p, { key: 0 }, [D(" · " + _(e.error_code), 1)], 64)) : u("", !0)]),
			e.error_message ? (r(), E("small", wt, _(e.error_message), 1)) : u("", !0),
			e.result_summary ? (r(), E("pre", Tt, _(vn(e.result_summary)), 1)) : u("", !0),
			yn(e).length ? (r(), E("ul", Et, [(r(!0), E(p, null, a(yn(e), (t, n) => (r(), E("li", { key: `${String(e.id)}-${n}` }, [D("#" + _(t.id ?? "—") + " · " + _(_n(String(t.status || ""))) + " · " + _(t.error_code || "完成"), 1), t.message ? (r(), E(p, { key: 0 }, [D("：" + _(t.message), 1)], 64)) : u("", !0)]))), 128))])) : u("", !0),
			e.task_id || e.run_id ? (r(), E("button", {
				key: 3,
				type: "button",
				class: "ui-link",
				onClick: (t) => bn(e)
			}, "查看任务详情", 8, Dt)) : u("", !0)
		]))), 128))])])) : (r(), E("section", Ot, [g("header", null, [g("div", null, [t[57] ||= g("h2", { id: "salesEventsTitle" }, "条目历史", -1), g("p", null, _(fe.value?.email) + " · 销售条目 #" + _(fe.value?.id), 1)]), g("button", {
			type: "button",
			class: "ui-button",
			onClick: $
		}, "关闭")]), g("div", kt, [pe.value ? (r(), E("p", At, "正在读取条目历史…")) : me.value ? (r(), E("p", jt, [D(_(me.value) + " ", 1), g("button", {
			type: "button",
			class: "ui-link",
			onClick: t[29] ||= (e) => fe.value && sn(fe.value)
		}, "重试")])) : de.value.length ? u("", !0) : (r(), E("p", Mt, "暂无变更记录。")), (r(!0), E(p, null, a(de.value, (e) => (r(), E("article", { key: e.id }, [
			g("div", Nt, [g("strong", null, _(e.event), 1), g("time", null, _(Ht(e.created_at)), 1)]),
			e.changes && Object.keys(e.changes).length ? (r(), E("dl", Pt, [(r(!0), E(p, null, a(e.changes, (e, t) => (r(), E("div", { key: String(t) }, [g("dt", null, _(t), 1), g("dd", null, _(typeof e == "object" && e ? JSON.stringify(e) : String(e ?? "—")), 1)]))), 128))])) : u("", !0),
			e.changes && Object.keys(e.changes).length ? (r(), E("details", Ft, [t[58] ||= g("summary", null, "原始变更数据", -1), g("pre", null, _(JSON.stringify(e.changes, null, 2)), 1)])) : u("", !0)
		]))), 128))])]))], 512)) : u("", !0)], 512)), [[ne, A.value]]);
	}
});
// src/api/sales.ts
function It(e) {
	if (!e || typeof e != "object" || Array.isArray(e)) throw Error("销售接口返回格式无效");
	return e;
}
function V(e, t) {
	let n = It(e);
	if (n.ok !== !0) throw Error(typeof n.error == "string" ? n.error : "销售接口返回失败");
	if (t && !Array.isArray(n[t])) throw Error("销售接口返回格式无效");
	return n;
}
function H(e) {
	return {
		method: "POST",
		headers: { "Content-Type": "application/json" },
		body: JSON.stringify(e)
	};
}
function U(e = k) {
	return {
		async list(t) {
			return V(await e(`/api/sales/items?${new URLSearchParams(Object.entries(t).filter(([, e]) => e != null && e !== "").map(([e, t]) => [e, String(t)]))}`));
		},
		async sources() {
			return V(await e("/api/sales/sources"), "sources");
		},
		async shops() {
			return V(await e("/api/sales/shops"), "shops");
		},
		async products(t) {
			return V(await e(`/api/sales/shops/${encodeURIComponent(t)}/products`), "products");
		},
		async addItems(t) {
			return V(await e("/api/sales/items/add", H(t)), "items");
		},
		async changeStatus(t) {
			return V(await e("/api/sales/items/status", H(t)), "items");
		},
		async releaseItems(t) {
			return V(await e("/api/sales/items/release", H(t)), "items");
		},
		async listItems(t) {
			return V(await e("/api/sales/list", H(t)));
		},
		async checkShop(t) {
			return V(await e(`/api/sales/shops/${encodeURIComponent(t)}/check`, H({})));
		},
		async syncShop(t, n) {
			return V(await e(`/api/sales/shops/${encodeURIComponent(t)}/sync`, H(n ? { request_key: n } : {})));
		},
		async jobs() {
			return V(await e("/api/sales/jobs"), "jobs");
		},
		async events(t) {
			return V(await e(`/api/sales/items/${encodeURIComponent(t)}/events`), "events");
		},
		async saveSource(t) {
			return V(await e("/api/sales/sources", H(t)));
		},
		async saveShop(t) {
			return V(await e("/api/sales/shops", H(t)));
		},
		async deleteShop(t) {
			return V(await e(`/api/sales/shops/${encodeURIComponent(t)}`, { method: "DELETE" }));
		}
	};
}
// src/sales.ts
function W(e, t = {}) {
	let n = x(B, {
		api: t.api || U(),
		notify: t.notify,
		executorId: t.executorId,
		openTask: t.openTask,
		initialVisible: t.initialVisible
	}), r = n.mount(e);
	return {
		setVisible: (e) => r.setVisible(e),
		refresh: () => r.refresh(),
		addAccounts: (e, t) => r.addAccounts(e, t),
		closeDialogs: () => r.closeDialogs?.(),
		destroy: () => n.unmount()
	};
}
export { W as mountSales };
