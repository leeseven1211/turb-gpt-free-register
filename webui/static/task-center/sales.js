import { A as e, C as t, F as n, G as r, H as i, K as a, L as o, M as s, Q as c, R as l, S as u, _ as d, a as f, c as ee, d as p, dt as m, g as h, h as g, i as _, it as v, j as y, l as te, lt as b, m as x, mt as S, n as ne, o as C, s as re, tt as w, v as T, x as E } from "./_plugin-vue_export-helper-PNBfOiF6.js";
import { t as ie } from "./ListPagination-DOgERT3m.js";
import { t as D } from "./TableState-CvomNGls.js";
import { r as O } from "./client-B5R_MNgP.js";
// src/features/sales/SalesFilters.vue?vue&type=script&setup=true&lang.ts
var ae = { class: "sales-tabs-bar" }, k = {
	class: "sales-tabs",
	role: "tablist",
	"aria-label": "销售状态"
}, A = [
	"data-status",
	"aria-selected",
	"onClick"
], j = { class: "ui-list-toolbar sales-toolbar" }, M = { class: "ui-list-toolbar__main" }, oe = { class: "ui-list-count" }, se = ["value"], N = ["value"], ce = /* @__PURE__ */ t({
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
		let r = e, i = t, s = [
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
		], c = x({
			get: () => r.query,
			set: (e) => i("update:query", e)
		}), u = x({
			get: () => r.sourceId,
			set: (e) => i("update:sourceId", e)
		}), d = x({
			get: () => r.shopId,
			set: (e) => i("update:shopId", e)
		});
		return (t, r) => (n(), T(p, null, [g("div", ae, [g("div", k, [(n(), T(p, null, o(s, ([t, n, r]) => g("button", {
			key: r,
			type: "button",
			role: "tab",
			"data-status": r,
			"aria-selected": e.status === t,
			class: m({ "is-active": e.status === t }),
			onClick: (e) => i("status", t)
		}, [E(S(n), 1), g("span", null, S(e.counts[r]), 1)], 10, A)), 64))]), l(t.$slots, "head-actions")]), g("div", j, [g("div", M, [
			g("span", oe, S(e.total.toLocaleString()) + " 条", 1),
			a(g("input", {
				"onUpdate:modelValue": r[0] ||= (e) => c.value = e,
				class: "sales-search",
				type: "search",
				placeholder: "搜索邮箱、订单号或商品",
				"aria-label": "搜索销售条目",
				onKeyup: r[1] ||= ee((e) => i("search"), ["enter"])
			}, null, 544), [[C, c.value]]),
			a(g("select", {
				"onUpdate:modelValue": r[2] ||= (e) => u.value = e,
				"aria-label": "账号来源"
			}, [r[4] ||= g("option", { value: "" }, "全部来源", -1), (n(!0), T(p, null, o(e.sources, (e) => (n(), T("option", {
				key: e.id,
				value: e.id
			}, S(e.name), 9, se))), 128))], 512), [[f, u.value]]),
			a(g("select", {
				"onUpdate:modelValue": r[3] ||= (e) => d.value = e,
				"aria-label": "店铺"
			}, [r[5] ||= g("option", { value: null }, "全部店铺", -1), (n(!0), T(p, null, o(e.shops, (e) => (n(), T("option", {
				key: e.id,
				value: e.id
			}, S(e.name), 9, N))), 128))], 512), [[f, d.value]]),
			l(t.$slots, "bulk-actions")
		]), l(t.$slots, "actions")])], 64));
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
}, I = { class: "sales-row-actions" }, L = ["onClick"], R = ["data-release-item", "onClick"], _e = /* @__PURE__ */ t({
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
		let r = e, i = t, a = x(() => r.selected.size), s = x(() => r.items.length > 0 && r.items.every((e) => r.selected.has(e.id))), c = (e) => ({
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
		}[e.sync_status] || "待确认", u = (e, t) => e == null ? "—" : `${e.toFixed(2)} ${t}`, f = (e) => u(e.order_amount ?? (e.order_ref ? null : e.price ?? (e.status === "sold" ? null : e.product_price)), e.currency), ee = (e) => e.order_amount == null ? e.order_ref ? "订单金额待补全" : e.price == null ? e.status === "sold" ? "售出金额未记录" : e.product_price == null ? "尚未产生订单" : "商品价 · 尚未售出" : "标记价格" : "订单实付", _ = (e) => e === "sold" ? "success" : e === "listed" ? "active" : "neutral";
		return (t, r) => (n(), T("div", le, [g("table", ue, [g("thead", null, [g("tr", null, [
			g("th", de, [g("input", {
				type: "checkbox",
				checked: s.value,
				indeterminate: a.value > 0 && !s.value,
				"aria-label": "选择当前页",
				onChange: r[0] ||= (e) => i("selectPage", e.target.checked)
			}, null, 40, fe)]),
			r[2] ||= g("th", null, "账号与来源", -1),
			r[3] ||= g("th", null, "销售状态", -1),
			r[4] ||= g("th", null, "店铺 / 商品", -1),
			r[5] ||= g("th", null, "订单与金额", -1),
			r[6] ||= g("th", null, "同步与归档", -1),
			r[7] ||= g("th", null, "操作", -1)
		])]), g("tbody", null, [e.loading || e.error || !e.items.length ? (n(), h(D, {
			key: 0,
			colspan: 7,
			loading: e.loading,
			error: e.error,
			title: "暂无销售条目",
			text: "可从账号列表批量加入待售，或调整筛选条件。",
			"retry-label": "重试",
			onRetry: r[1] ||= (e) => i("retry")
		}, null, 8, ["loading", "error"])) : (n(!0), T(p, { key: 1 }, o(e.items, (t) => (n(), T("tr", {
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
			g("td", null, [g("strong", null, S(t.email), 1), g("small", null, S(t.source_id) + " · 账号 #" + S(t.account_id) + " · " + S(t.plan || "套餐未记录"), 1)]),
			g("td", null, [g("span", { class: m(["ui-badge", `ui-badge--${_(t.status)}`]) }, S(c(t.status)), 3), t.error_message ? (n(), T("small", he, S(t.error_message), 1)) : d("", !0)]),
			g("td", null, [g("strong", null, S(t.shop_name || "未上架"), 1), g("small", null, S(t.product_name || "尚未选择商品"), 1)]),
			g("td", null, [
				g("strong", null, S(f(t)), 1),
				g("small", null, S(ee(t)), 1),
				t.order_ref ? (n(), T("small", P, S(t.order_ref), 1)) : d("", !0)
			]),
			g("td", null, [
				g("span", { class: m(["ui-badge", t.sync_status === "failed" ? "ui-badge--danger" : t.sync_status === "running" ? "ui-badge--active" : ""]) }, S(l(t)), 3),
				t.archive_pending ? (n(), T("small", F, "归档待办")) : d("", !0),
				t.archived ? (n(), T("small", ge, "来源已归档")) : d("", !0)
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
function ve(e, t = () => {}, n = () => {}) {
	let r = v([]), i = w(0), a = w(1), o = w(20), s = w(""), l = w(null), u = w(""), d = w(""), f = w(""), ee = w({
		all: 0,
		for_sale: 0,
		listed: 0,
		sold: 0
	}), p = w(/* @__PURE__ */ new Set()), m = w(!1), h = w(""), g = w(!1), _ = x(() => Math.max(1, Math.ceil(i.value / o.value))), y = 0, te = 0;
	function b() {
		p.value = /* @__PURE__ */ new Set();
	}
	function S() {
		let e = ++te;
		return y++, m.value = g.value, h.value = "", Promise.resolve().then(() => {
			if (e === te && g.value) return D();
		});
	}
	function ne(e) {
		f.value = e;
	}
	function C() {
		return d.value !== f.value && b(), d.value = f.value, a.value = 1, S();
	}
	function re() {
		return a.value = 1, b(), S();
	}
	function T(e) {
		if (u.value !== e) return u.value = e, re();
	}
	function E(e) {
		if (l.value !== e) return l.value = e, re();
	}
	function ie(e) {
		l.value === e && (l.value = null, a.value = 1, b(), y++, te++, m.value = !1);
	}
	async function D() {
		te++, await O(!0);
	}
	async function O(t) {
		if (!g.value) return;
		let n = ++y;
		m.value = !0, h.value = "";
		try {
			let c = await z(e, {
				page: a.value,
				pageSize: o.value,
				filters: {
					status: s.value,
					shopId: l.value,
					sourceId: u.value,
					q: d.value
				}
			});
			if (n !== y) return;
			if (i.value = c.total, ee.value = c.counts, a.value > _.value) {
				a.value = _.value, t ? await O(!1) : (r.value = [], h.value = "列表数据持续变化，页码已调整，请刷新后重试。");
				return;
			}
			r.value = c.items;
		} catch (e) {
			if (n !== y) return;
			h.value = e instanceof Error ? e.message : "销售列表加载失败，请稍后重试。";
		} finally {
			n === y && (m.value = !1);
		}
	}
	function ae(e) {
		if (s.value !== e) return s.value = e, re();
	}
	function k(e, t) {
		let n = new Set(p.value);
		(t === void 0 ? n.has(e) : !t) ? n.delete(e) : n.add(e), p.value = n;
	}
	function A(e) {
		let t = new Set(p.value);
		r.value.forEach((n) => e ? t.add(n.id) : t.delete(n.id)), p.value = t;
	}
	async function j(r) {
		let i = [...p.value];
		if (!i.length) t("请先选择销售条目");
		else try {
			let a = await e.changeStatus({
				item_ids: i,
				status: r
			}), o = new Set(a.items.filter((e) => e.status === "failed" || e.error_code).map((e) => e.id));
			p.value = new Set(i.filter((e) => o.has(e))), n(a.items), a.failed_count ? t(`已完成 ${a.success_count} 项，失败 ${a.failed_count} 项`) : t(`已更新 ${a.success_count} 项`), await D();
		} catch (e) {
			t(e instanceof Error ? e.message : "批量修改状态失败，请稍后重试。");
		}
	}
	async function M(r) {
		let i = await e.releaseItems({ item_ids: r }), a = new Set(p.value);
		for (let e of i.items) e.status === "released" && !e.error_code ? a.delete(e.id) : a.add(e.id);
		p.value = a, n(i.items);
		let o = `已移出贩卖区 ${i.released_count} 项`;
		t(i.failed_count ? `${o}，失败 ${i.failed_count} 项` : o), await D();
	}
	function oe(e) {
		let t = Math.min(_.value, Math.max(1, e));
		t !== a.value && (a.value = t, S());
	}
	function se(e) {
		e !== o.value && (o.value = e, a.value = 1, S());
	}
	function N(e) {
		g.value !== e && (g.value = e, e ? D() : (y++, te++, m.value = !1));
	}
	return c(() => N(!1)), {
		items: r,
		total: i,
		page: a,
		pageSize: o,
		status: s,
		shopId: l,
		sourceId: u,
		query: d,
		queryDraft: f,
		counts: ee,
		pages: _,
		selected: p,
		loading: m,
		error: h,
		visible: g,
		refresh: D,
		setVisible: N,
		setStatus: ae,
		toggle: k,
		togglePage: A,
		clearSelection: b,
		changeStatus: j,
		releaseItems: M,
		setPage: oe,
		setSize: se,
		setQuery: ne,
		setSource: T,
		setShop: E,
		search: C,
		applyFilters: re,
		clearShopFilter: ie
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
}, B = /* @__PURE__ */ t({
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
	setup(t, { expose: c }) {
		let l = t, ee = l.notify || ((e) => {}), h = w([]), v = w([]), ne = w([]), D = w(!1), O = w(""), ae = w(!1), k = w(l.initialVisible), A = w(!1), j = w(!1), M = w("shops"), oe = w(!1), se = w([]), N = w(!1), le = w(""), ue = w(!1), de = w([]), fe = w(null), pe = w(!1), me = w(""), he = w([]), P = w(null), F = w(null), ge = w(!1), I = w(null), L = w(!1), R = w(""), z = w(!1), B = w("local"), V = w(""), H = w(!1), U = w({
			id: "",
			name: "",
			kind: "remote",
			base_url: "",
			auth_env: "",
			enabled: !0
		}), W = w({
			name: "",
			platform: "liandong",
			base_url: "https://wzyp.cn",
			token_env: "",
			enabled: !1,
			owner_id: l.executorId,
			sync_interval: 60
		}), G = w(null), K = w(null), It = w(null), q = w(!1), J = w(""), Lt = w(null), Rt = w(null), zt = w(null), Bt = x(() => v.value.filter((e) => e.error_code && (X.shopId.value == null || X.shopId.value === e.id))), Vt = (e) => e.error_code === "shop_auth_invalid" ? "商户授权已失效，请更新 Token 后检查连接，再重新同步。" : e.error_message || `同步失败（${e.error_code}）`, Ht = (e) => e ? new Date(e).toLocaleString("zh-CN", { hour12: !1 }) : "尚未成功同步";
		x(() => X.items.value.filter((e) => X.selected.value.has(e.id)));
		let Ut = x(() => {
			let e = v.value.find((e) => e.id === P.value);
			return e && e.owner_id !== l.executorId ? `当前执行端为 ${l.executorId}，店铺绑定 ${e.owner_id}；提交后由后端校验执行端权限。` : "";
		});
		function Y(e) {
			ee(e);
		}
		let X = ve(l.api, (e) => Y(e), (e) => {
			he.value = e.filter((e) => e.status === "failed" || !!e.error_code);
		}), Wt = x(() => X.selected.value.size), Gt = x(() => !!I.value || A.value || j.value || oe.value || ue.value || z.value), Kt = 0, qt = 0, Jt = 0;
		async function Z() {
			let e = ++Kt;
			D.value = !0, O.value = "";
			try {
				let [t, n] = await Promise.all([l.api.sources(), l.api.shops()]);
				if (e !== Kt || !k.value) return;
				h.value = t.sources, v.value = n.shops, !B.value && h.value[0] && (B.value = h.value[0].id), ae.value = !0;
			} catch (t) {
				e === Kt && k.value && (O.value = t instanceof Error ? t.message : "销售配置加载失败，请重试。");
			} finally {
				e === Kt && (D.value = !1);
			}
		}
		async function Yt(e) {
			if (ne.value = [], F.value = null, e != null) try {
				ne.value = (await l.api.products(e)).products;
			} catch (e) {
				Y(e instanceof Error ? e.message : "商品加载失败，请重试。");
			}
		}
		async function Xt() {
			await Promise.all([Z(), X.refresh()]);
		}
		function Zt(e) {
			k.value = e, X.setVisible(e);
		}
		function Qt() {
			Wt.value ? (Rt.value = document.activeElement, A.value = !0, P.value = v.value.find((e) => e.enabled)?.id || v.value[0]?.id || null, P.value != null && Yt(P.value), Q()) : Y("请先选择待售条目。");
		}
		async function $t() {
			if (P.value == null || F.value == null) Y("请选择店铺和商品。");
			else {
				ge.value = !0;
				try {
					let e = await l.api.listItems({
						shop_id: P.value,
						product_id: F.value,
						item_ids: [...X.selected.value],
						request_key: globalThis.crypto?.randomUUID?.() || `sales-${Date.now()}`
					});
					X.clearSelection(), A.value = !1, Y(`上架任务已受理：${e.task_id}`), await X.refresh();
				} catch (e) {
					Y(e instanceof Error ? e.message : "上架任务提交失败，请重试。");
				} finally {
					ge.value = !1;
				}
			}
		}
		function en(e, t) {
			e.length && !Gt.value && (Rt.value = t.currentTarget, I.value = [...e], R.value = "", Q());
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
			let e = V.value.split(/[,\s，]+/).map((e) => Number(e)).filter((e) => Number.isSafeInteger(e) && e > 0);
			if (!B.value || !e.length) Y("请输入账号 ID，并选择账号来源。");
			else {
				H.value = !0;
				try {
					let t = await l.api.addItems({
						source_id: B.value,
						account_ids: [...new Set(e)]
					});
					z.value = !1, V.value = "", Y(t.failed_count ? `已加入 ${t.success_count} 个，失败 ${t.failed_count} 个` : `已加入 ${t.success_count} 个`), await X.refresh();
				} catch (e) {
					Y(e instanceof Error ? e.message : "加入待售失败，请重试。");
				} finally {
					H.value = !1;
				}
			}
		}
		async function rn() {
			if (X.shopId.value == null) Y("请先选择店铺。");
			else try {
				Y(`同步任务已受理：${(await l.api.syncShop(X.shopId.value, globalThis.crypto?.randomUUID?.() || `sync-${Date.now()}`)).task_id}`), await Z(), await X.refresh();
			} catch (e) {
				Y(e instanceof Error ? e.message : "同步任务提交失败，请重试。");
			}
		}
		async function an(e) {
			try {
				Y(`连接成功，已读取 ${(await l.api.checkShop(e)).product_count} 个商品。`), await Z();
			} catch (e) {
				Y(e instanceof Error ? e.message : "店铺连接检查失败，请重试。");
			}
		}
		async function on() {
			Rt.value = document.activeElement, oe.value = !0, se.value = [], le.value = "", N.value = !0;
			let e = ++qt;
			try {
				let t = await l.api.jobs();
				e === qt && (se.value = t.jobs);
			} catch (t) {
				e === qt && (le.value = t instanceof Error ? t.message : "任务回执加载失败，请重试。");
			} finally {
				e === qt && (N.value = !1);
			}
			Q();
		}
		async function sn(e) {
			Rt.value = document.activeElement, fe.value = e, ue.value = !0, de.value = [], me.value = "", pe.value = !0;
			let t = ++Jt;
			try {
				let n = await l.api.events(e.id);
				t === Jt && (de.value = n.events);
			} catch (e) {
				t === Jt && (me.value = e instanceof Error ? e.message : "历史记录加载失败，请重试。");
			} finally {
				t === Jt && (pe.value = !1);
			}
			Q();
		}
		function cn(e) {
			G.value = e.id, W.value = { ...e };
		}
		function ln() {
			G.value = null, W.value = {
				name: "",
				platform: "liandong",
				base_url: "https://wzyp.cn",
				token_env: "",
				enabled: !1,
				owner_id: l.executorId,
				sync_interval: 60
			};
		}
		function un(e) {
			It.value = e, J.value = "";
		}
		async function dn() {
			let e = It.value;
			if (e && !q.value) {
				q.value = !0, J.value = "";
				try {
					let t = await l.api.deleteShop(e.id);
					G.value === e.id && ln(), P.value === e.id && (P.value = null, ne.value = [], F.value = null), X.clearShopFilter(e.id), It.value = null, Y(t.archived ? "店铺已移除，销售历史已保留。" : "店铺已删除。"), await Promise.all([Z(), X.refresh()]);
				} catch (e) {
					J.value = e instanceof Error ? e.message : "店铺删除失败，请重试。";
				} finally {
					q.value = !1;
				}
			}
		}
		function fn(e) {
			K.value = e.id, U.value = { ...e };
		}
		async function pn() {
			if (!U.value.id || !U.value.name) {
				Y("请填写来源 ID 和名称。");
				return;
			}
			let e = U.value, t = {
				id: K.value || e.id,
				name: e.name,
				kind: e.kind,
				base_url: e.base_url || "",
				auth_env: e.auth_env || "",
				enabled: e.enabled !== !1
			};
			try {
				await l.api.saveSource(t), Y("来源已保存。"), await Z(), K.value = null, U.value = {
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
			if (!W.value.name) {
				Y("请填写店铺名称。");
				return;
			}
			let e = W.value, t = {
				id: G.value || e.id,
				name: e.name,
				platform: e.platform || "liandong",
				base_url: e.base_url || "https://wzyp.cn",
				token_env: e.token_env || "",
				enabled: e.enabled === !0,
				owner_id: e.owner_id || l.executorId,
				sync_interval: Number(e.sync_interval ?? 60)
			};
			try {
				await l.api.saveShop(t), Y("店铺已保存。"), await Z(), G.value = null, W.value = {
					name: "",
					platform: "liandong",
					base_url: "https://wzyp.cn",
					token_env: "",
					enabled: !1,
					owner_id: l.executorId,
					sync_interval: 60
				};
			} catch (e) {
				Y(e instanceof Error ? e.message : "店铺保存失败，请重试。");
			}
		}
		async function Q() {
			await new Promise((e) => requestAnimationFrame(e)), Lt.value?.querySelector("button,input,select")?.focus();
		}
		function $() {
			if (q.value || L.value) return;
			let t = Rt.value;
			I.value ? (I.value = null, R.value = "", e(() => {
				(t?.isConnected ? t : zt.value?.querySelector("[data-sales-refresh]"))?.focus({ preventScroll: !0 });
			})) : t?.focus({ preventScroll: !0 }), A.value = !1, j.value = !1, oe.value = !1, ue.value = !1, z.value = !1, It.value = null, J.value = "", qt++, Jt++, Rt.value = null;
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
			(n || r) && l.openTask?.(n, r);
		}
		return i(() => X.shopId.value, (e) => {
			e != null && Yt(e);
		}), s(() => {
			document.addEventListener("keydown", hn), k.value && (X.setVisible(!0), Z());
		}), i(k, (e) => {
			e && !ae.value && Z(), e || (Kt++, qt++, Jt++);
		}), y(() => document.removeEventListener("keydown", hn)), c({
			setVisible: Zt,
			refresh: () => Promise.all([X.refresh(), Z()]),
			addAccounts: (e, t) => {
				B.value = e, V.value = t.join(","), z.value = !0, Q();
			},
			closeDialogs: $
		}), (e, t) => a((n(), T("section", ye, [g("div", {
			ref_key: "workspace",
			ref: zt,
			class: "ui-list sales-workspace",
			inert: !!I.value
		}, [
			u(ce, {
				total: b(X).total.value,
				status: b(X).status.value,
				counts: b(X).counts.value,
				query: b(X).queryDraft.value,
				"source-id": b(X).sourceId.value,
				"shop-id": b(X).shopId.value,
				sources: h.value,
				shops: v.value,
				onStatus: b(X).setStatus,
				"onUpdate:query": b(X).setQuery,
				"onUpdate:sourceId": b(X).setSource,
				"onUpdate:shopId": b(X).setShop,
				onSearch: b(X).search
			}, {
				"head-actions": r(() => [g("div", xe, [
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
							j.value = !0, M.value = "shops", Q();
						}
					}, "店铺与来源"),
					g("button", {
						type: "button",
						class: "ui-button",
						"data-open-jobs": "",
						onClick: on
					}, "任务回执")
				])]),
				"bulk-actions": r(() => [Wt.value ? (n(), T("div", Se, [
					g("span", Ce, "已选 " + S(Wt.value) + " 项", 1),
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
						onClick: t[2] ||= (e) => b(X).changeStatus("listed")
					}, "标记已上架"),
					g("button", {
						type: "button",
						class: "ui-button",
						"data-bulk-status": "sold",
						onClick: t[3] ||= (e) => b(X).changeStatus("sold")
					}, "标记已售出"),
					g("button", {
						type: "button",
						class: "ui-button",
						"data-bulk-status": "for_sale",
						onClick: t[4] ||= (e) => b(X).changeStatus("for_sale")
					}, "撤销售出"),
					g("button", {
						type: "button",
						class: "ui-button",
						"data-bulk-release": "",
						onClick: t[5] ||= (e) => en([...b(X).selected.value], e)
					}, "移出贩卖区")
				])) : d("", !0)]),
				actions: r(() => [g("div", we, [g("button", {
					type: "button",
					class: "ui-button ui-refresh-button",
					"data-sales-refresh": "",
					disabled: b(X).loading.value,
					onClick: Xt
				}, S(b(X).loading.value ? "刷新中…" : "刷新"), 9, Te), g("button", {
					type: "button",
					class: "ui-button",
					disabled: b(X).shopId.value == null,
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
			O.value ? (n(), T("div", De, [g("span", null, S(O.value), 1), g("button", {
				type: "button",
				class: "ui-link",
				disabled: D.value,
				onClick: Z
			}, "重试", 8, Oe)])) : d("", !0),
			he.value.length ? (n(), T("div", ke, [g("div", Ae, [t[30] ||= g("span", null, "以下条目处理失败，已保留勾选以便重试。", -1), g("button", {
				type: "button",
				class: "ui-link",
				"data-dismiss-receipts": "",
				onClick: t[6] ||= (e) => he.value = []
			}, "关闭")]), g("ul", je, [(n(!0), T(p, null, o(he.value, (e) => (n(), T("li", { key: e.id }, [
				E("#" + S(e.id) + " · " + S(e.status), 1),
				e.error_code ? (n(), T(p, { key: 0 }, [E(" · " + S(e.error_code), 1)], 64)) : d("", !0),
				e.message ? (n(), T(p, { key: 1 }, [E("：" + S(e.message), 1)], 64)) : d("", !0)
			]))), 128))])])) : d("", !0),
			(n(!0), T(p, null, o(Bt.value, (e) => (n(), T("div", {
				key: e.id,
				class: "sales-sync-error",
				"data-shop-sync-error": e.id,
				role: "alert"
			}, [g("strong", null, S(e.name) + "：" + S(Vt(e)), 1), g("span", null, "上次成功同步：" + S(Ht(e.last_synced_at)) + "；列表保留上次确认的数据。", 1)], 8, Me))), 128)),
			u(_e, {
				items: b(X).items.value,
				selected: b(X).selected.value,
				loading: b(X).loading.value,
				error: b(X).error.value,
				onSelect: b(X).toggle,
				onSelectPage: b(X).togglePage,
				onHistory: sn,
				onRelease: t[7] ||= (e, t) => en([e], t),
				onRetry: b(X).refresh
			}, null, 8, [
				"items",
				"selected",
				"loading",
				"error",
				"onSelect",
				"onSelectPage",
				"onRetry"
			]),
			u(ie, {
				page: b(X).page.value,
				size: b(X).pageSize.value,
				pages: b(X).pages.value,
				total: b(X).total.value,
				busy: b(X).loading.value,
				"page-sizes": [
					20,
					50,
					100
				],
				label: "销售条目分页",
				"onUpdate:page": b(X).setPage,
				"onUpdate:size": b(X).setSize
			}, null, 8, [
				"page",
				"size",
				"pages",
				"total",
				"busy",
				"onUpdate:page",
				"onUpdate:size"
			])
		], 8, be), Gt.value ? (n(), T("div", {
			key: 0,
			ref_key: "dialog",
			ref: Lt,
			class: "sales-modal-backdrop",
			onClick: te($, ["self"])
		}, [I.value ? (n(), T("section", {
			key: 0,
			class: "sales-dialog",
			role: "alertdialog",
			"aria-modal": "true",
			"aria-labelledby": "salesReleaseTitle",
			"aria-describedby": "salesReleaseImpact",
			"aria-busy": L.value
		}, [
			g("header", null, [g("div", null, [t[31] ||= g("h2", { id: "salesReleaseTitle" }, "移出贩卖区", -1), g("p", null, "将 " + S(I.value.length) + " 个销售条目移出贩卖区。", 1)])]),
			g("div", Pe, [t[32] ||= g("div", { id: "salesReleaseImpact" }, "源账号、销售历史和原归档状态会保留。有关联库存的条目请先撤回平台库存。同店有活动销售任务时，请等任务结束再操作。已有成交或订单的条目无法移出。", -1), R.value ? (n(), T("div", Fe, S(R.value), 1)) : d("", !0)]),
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
			}, S(L.value ? "移出中…" : "确认移出"), 9, Le)])
		], 8, Ne)) : A.value ? (n(), T("section", Re, [
			g("header", null, [g("div", null, [t[33] ||= g("h2", { id: "salesListingTitle" }, "选择店铺商品", -1), g("p", null, "将 " + S(Wt.value) + " 个销售条目提交为持久上架任务。", 1)]), g("button", {
				type: "button",
				class: "ui-button",
				onClick: $
			}, "关闭")]),
			g("div", ze, [
				g("label", null, [t[35] ||= E("店铺", -1), a(g("select", {
					"onUpdate:modelValue": t[8] ||= (e) => P.value = e,
					onChange: t[9] ||= (e) => Yt(P.value)
				}, [t[34] ||= g("option", { value: null }, "请选择", -1), (n(!0), T(p, null, o(v.value, (e) => (n(), T("option", {
					key: e.id,
					value: e.id
				}, S(e.name), 9, Be))), 128))], 544), [[f, P.value]])]),
				Ut.value ? (n(), T("p", Ve, S(Ut.value), 1)) : d("", !0),
				g("label", null, [t[37] ||= E("商品", -1), a(g("select", { "onUpdate:modelValue": t[10] ||= (e) => F.value = e }, [t[36] ||= g("option", { value: null }, "请选择", -1), (n(!0), T(p, null, o(ne.value, (e) => (n(), T("option", {
					key: e.id,
					value: e.id,
					disabled: e.status === "unavailable"
				}, S(e.name) + " · " + S(e.goods_key), 9, He))), 128))], 512), [[f, F.value]])])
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
			}, S(ge.value ? "提交中…" : "提交上架"), 9, Ue)])
		])) : z.value ? (n(), T("section", We, [
			g("header", null, [t[38] ||= g("div", null, [g("h2", { id: "salesAddTitle" }, "加入待售"), g("p", null, "只读取所选来源的账号摘要，不显示密码、Token 或完整交付材料。")], -1), g("button", {
				type: "button",
				class: "ui-button",
				onClick: $
			}, "关闭")]),
			g("div", Ge, [g("label", null, [t[39] ||= E("账号来源", -1), a(g("select", { "onUpdate:modelValue": t[11] ||= (e) => B.value = e }, [(n(!0), T(p, null, o(h.value, (e) => (n(), T("option", {
				key: e.id,
				value: e.id
			}, S(e.name), 9, Ke))), 128))], 512), [[f, B.value]])]), g("label", null, [t[40] ||= E("账号 ID", -1), a(g("input", {
				"onUpdate:modelValue": t[12] ||= (e) => V.value = e,
				inputmode: "numeric",
				placeholder: "例如 1024,1025"
			}, null, 512), [[C, V.value]])])]),
			g("footer", null, [g("button", {
				type: "button",
				class: "ui-button",
				onClick: $
			}, "取消"), g("button", {
				type: "button",
				class: "ui-button ui-button--primary",
				disabled: H.value,
				onClick: nn
			}, S(H.value ? "加入中…" : "加入待售"), 9, qe)])
		])) : j.value ? (n(), T("section", Je, [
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
			g("div", Xe, [M.value === "shops" ? (n(), T(p, { key: 0 }, [g("div", Ze, [(n(!0), T(p, null, o(v.value, (e) => (n(), T("article", { key: e.id }, [
				g("strong", null, S(e.name), 1),
				g("span", null, S(e.platform) + " · " + S(e.enabled ? "已启用" : "未启用") + " · " + S(e.token_env || "未配置环境变量") + " · Token " + S(e.token_configured ? "已配置" : "缺失"), 1),
				e.error_code ? (n(), T("span", Qe, S(Vt(e)), 1)) : d("", !0),
				g("span", null, "上次成功同步：" + S(Ht(e.last_synced_at)), 1),
				g("div", $e, [
					g("button", {
						type: "button",
						class: "ui-link",
						disabled: q.value,
						onClick: (t) => cn(e)
					}, "编辑", 8, et),
					g("button", {
						type: "button",
						class: "ui-link",
						disabled: q.value,
						onClick: (t) => an(e.id)
					}, "检查连接", 8, tt),
					g("button", {
						type: "button",
						class: "ui-link sales-delete-action",
						"data-delete-shop": e.id,
						disabled: q.value,
						onClick: (t) => un(e)
					}, "删除", 8, nt)
				]),
				It.value?.id === e.id ? (n(), T("div", {
					key: 1,
					class: "sales-delete-confirm",
					role: "alertdialog",
					"aria-labelledby": `deleteShopTitle-${e.id}`
				}, [
					g("strong", { id: `deleteShopTitle-${e.id}` }, "删除店铺“" + S(e.name) + "”？", 9, it),
					t[42] ||= g("p", null, "空店铺将直接删除；已有销售记录的店铺会移出列表并停止同步，历史记录继续保留。店铺平台上的商品和库存不会被删除。", -1),
					J.value ? (n(), T("p", at, S(J.value), 1)) : d("", !0),
					g("div", ot, [g("button", {
						type: "button",
						class: "ui-button",
						"data-cancel-delete-shop": "",
						disabled: q.value,
						onClick: t[15] ||= (e) => {
							It.value = null, J.value = "";
						}
					}, "取消", 8, st), g("button", {
						type: "button",
						class: "ui-button sales-delete-action",
						"data-confirm-delete-shop": "",
						disabled: q.value,
						onClick: dn
					}, S(q.value ? "删除中…" : "确认删除"), 9, ct)])
				], 8, rt)) : d("", !0)
			]))), 128)), v.value.length ? d("", !0) : (n(), T("p", lt, "还没有店铺配置。"))]), g("div", ut, [
				g("label", null, [t[43] ||= E("店铺名称", -1), a(g("input", { "onUpdate:modelValue": t[16] ||= (e) => W.value.name = e }, null, 512), [[C, W.value.name]])]),
				g("label", null, [t[44] ||= E("Token 环境变量", -1), a(g("input", {
					"onUpdate:modelValue": t[17] ||= (e) => W.value.token_env = e,
					placeholder: "LIANDONG_TOKEN"
				}, null, 512), [[C, W.value.token_env]])]),
				g("label", null, [t[45] ||= E("基础地址", -1), a(g("input", { "onUpdate:modelValue": t[18] ||= (e) => W.value.base_url = e }, null, 512), [[C, W.value.base_url]])]),
				g("label", null, [t[46] ||= E("执行端", -1), a(g("input", { "onUpdate:modelValue": t[19] ||= (e) => W.value.owner_id = e }, null, 512), [[C, W.value.owner_id]])]),
				g("label", null, [t[47] ||= E("同步周期（秒）", -1), a(g("input", {
					"onUpdate:modelValue": t[20] ||= (e) => W.value.sync_interval = e,
					type: "number",
					min: "1",
					step: "1"
				}, null, 512), [[
					C,
					W.value.sync_interval,
					void 0,
					{ number: !0 }
				]])]),
				g("label", dt, [a(g("input", {
					"onUpdate:modelValue": t[21] ||= (e) => W.value.enabled = e,
					type: "checkbox"
				}, null, 512), [[_, W.value.enabled]]), t[48] ||= E("启用店铺", -1)]),
				g("button", {
					type: "button",
					class: "ui-button ui-button--primary",
					disabled: q.value,
					onClick: mn
				}, S(G.value ? "保存修改" : "保存店铺"), 9, ft),
				G.value ? (n(), T("button", {
					key: 0,
					type: "button",
					class: "ui-link",
					onClick: ln
				}, "新建店铺")) : d("", !0)
			])], 64)) : (n(), T(p, { key: 1 }, [g("div", pt, [(n(!0), T(p, null, o(h.value, (e) => (n(), T("article", { key: e.id }, [
				g("strong", null, S(e.name), 1),
				g("span", null, S(e.id) + " · " + S(e.kind === "remote" ? "远端" : "本地") + " · " + S(e.enabled ? "已启用" : "未启用") + " · Auth " + S(e.auth_configured ? "已配置" : "缺失"), 1),
				g("button", {
					type: "button",
					class: "ui-link",
					onClick: (t) => fn(e)
				}, "编辑", 8, mt)
			]))), 128))]), g("div", ht, [
				g("label", null, [t[49] ||= E("来源 ID", -1), a(g("input", {
					"onUpdate:modelValue": t[22] ||= (e) => U.value.id = e,
					placeholder: "oracle",
					disabled: !!K.value
				}, null, 8, gt), [[C, U.value.id]])]),
				g("label", null, [t[50] ||= E("来源名称", -1), a(g("input", { "onUpdate:modelValue": t[23] ||= (e) => U.value.name = e }, null, 512), [[C, U.value.name]])]),
				g("label", null, [t[51] ||= E("基础地址", -1), a(g("input", { "onUpdate:modelValue": t[24] ||= (e) => U.value.base_url = e }, null, 512), [[C, U.value.base_url]])]),
				g("label", null, [t[52] ||= E("Auth 环境变量", -1), a(g("input", {
					"onUpdate:modelValue": t[25] ||= (e) => U.value.auth_env = e,
					placeholder: "ORACLE_SALES_AUTH"
				}, null, 512), [[C, U.value.auth_env]])]),
				g("label", null, [t[54] ||= E("来源类型", -1), a(g("select", { "onUpdate:modelValue": t[26] ||= (e) => U.value.kind = e }, [...t[53] ||= [g("option", { value: "local" }, "本地", -1), g("option", { value: "remote" }, "远端", -1)]], 512), [[f, U.value.kind]])]),
				g("label", _t, [a(g("input", {
					"onUpdate:modelValue": t[27] ||= (e) => U.value.enabled = e,
					type: "checkbox"
				}, null, 512), [[_, U.value.enabled]]), t[55] ||= E("启用来源", -1)]),
				g("button", {
					type: "button",
					class: "ui-button ui-button--primary",
					onClick: pn
				}, S(K.value ? "保存修改" : "保存来源"), 1),
				K.value ? (n(), T("button", {
					key: 0,
					type: "button",
					class: "ui-link",
					onClick: t[28] ||= (e) => {
						K.value = null, U.value = {
							id: "",
							name: "",
							kind: "remote",
							base_url: "",
							auth_env: "",
							enabled: !0
						};
					}
				}, "新建来源")) : d("", !0)
			])], 64))])
		])) : oe.value ? (n(), T("section", vt, [g("header", null, [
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
		]), g("div", bt, [N.value ? (n(), T("p", xt, "正在读取任务回执…")) : le.value ? (n(), T("p", St, [E(S(le.value) + " ", 1), g("button", {
			type: "button",
			class: "ui-link",
			onClick: on
		}, "重试")])) : se.value.length ? d("", !0) : (n(), T("p", Ct, "暂无销售任务。")), (n(!0), T(p, null, o(se.value, (e) => (n(), T("article", { key: String(e.id) }, [
			g("strong", null, S(gn(e.action)) + " · " + S(_n(e.status)), 1),
			g("span", null, [E("任务 " + S(e.task_id || e.id), 1), e.error_code ? (n(), T(p, { key: 0 }, [E(" · " + S(e.error_code), 1)], 64)) : d("", !0)]),
			e.error_message ? (n(), T("small", wt, S(e.error_message), 1)) : d("", !0),
			e.result_summary ? (n(), T("pre", Tt, S(vn(e.result_summary)), 1)) : d("", !0),
			yn(e).length ? (n(), T("ul", Et, [(n(!0), T(p, null, o(yn(e), (t, r) => (n(), T("li", { key: `${String(e.id)}-${r}` }, [E("#" + S(t.id ?? "—") + " · " + S(_n(String(t.status || ""))) + " · " + S(t.error_code || "完成"), 1), t.message ? (n(), T(p, { key: 0 }, [E("：" + S(t.message), 1)], 64)) : d("", !0)]))), 128))])) : d("", !0),
			e.task_id || e.run_id ? (n(), T("button", {
				key: 3,
				type: "button",
				class: "ui-link",
				onClick: (t) => bn(e)
			}, "查看任务详情", 8, Dt)) : d("", !0)
		]))), 128))])])) : (n(), T("section", Ot, [g("header", null, [g("div", null, [t[57] ||= g("h2", { id: "salesEventsTitle" }, "条目历史", -1), g("p", null, S(fe.value?.email) + " · 销售条目 #" + S(fe.value?.id), 1)]), g("button", {
			type: "button",
			class: "ui-button",
			onClick: $
		}, "关闭")]), g("div", kt, [pe.value ? (n(), T("p", At, "正在读取条目历史…")) : me.value ? (n(), T("p", jt, [E(S(me.value) + " ", 1), g("button", {
			type: "button",
			class: "ui-link",
			onClick: t[29] ||= (e) => fe.value && sn(fe.value)
		}, "重试")])) : de.value.length ? d("", !0) : (n(), T("p", Mt, "暂无变更记录。")), (n(!0), T(p, null, o(de.value, (e) => (n(), T("article", { key: e.id }, [
			g("div", Nt, [g("strong", null, S(e.event), 1), g("time", null, S(Ht(e.created_at)), 1)]),
			e.changes && Object.keys(e.changes).length ? (n(), T("dl", Pt, [(n(!0), T(p, null, o(e.changes, (e, t) => (n(), T("div", { key: String(t) }, [g("dt", null, S(t), 1), g("dd", null, S(typeof e == "object" && e ? JSON.stringify(e) : String(e ?? "—")), 1)]))), 128))])) : d("", !0),
			e.changes && Object.keys(e.changes).length ? (n(), T("details", Ft, [t[58] ||= g("summary", null, "原始变更数据", -1), g("pre", null, S(JSON.stringify(e.changes, null, 2)), 1)])) : d("", !0)
		]))), 128))])]))], 512)) : d("", !0)], 512)), [[re, k.value]]);
	}
});
// src/api/sales.ts
function V(e) {
	if (!e || typeof e != "object" || Array.isArray(e)) throw Error("销售接口返回格式无效");
	return e;
}
function H(e, t) {
	let n = V(e);
	if (n.ok !== !0) throw Error(typeof n.error == "string" ? n.error : "销售接口返回失败");
	if (t && !Array.isArray(n[t])) throw Error("销售接口返回格式无效");
	return n;
}
function U(e) {
	return {
		method: "POST",
		headers: { "Content-Type": "application/json" },
		body: JSON.stringify(e)
	};
}
function W(e = O) {
	return {
		async list(t) {
			return H(await e(`/api/sales/items?${new URLSearchParams(Object.entries(t).filter(([, e]) => e != null && e !== "").map(([e, t]) => [e, String(t)]))}`));
		},
		async sources() {
			return H(await e("/api/sales/sources"), "sources");
		},
		async shops() {
			return H(await e("/api/sales/shops"), "shops");
		},
		async products(t) {
			return H(await e(`/api/sales/shops/${encodeURIComponent(t)}/products`), "products");
		},
		async addItems(t) {
			return H(await e("/api/sales/items/add", U(t)), "items");
		},
		async changeStatus(t) {
			return H(await e("/api/sales/items/status", U(t)), "items");
		},
		async releaseItems(t) {
			return H(await e("/api/sales/items/release", U(t)), "items");
		},
		async listItems(t) {
			return H(await e("/api/sales/list", U(t)));
		},
		async checkShop(t) {
			return H(await e(`/api/sales/shops/${encodeURIComponent(t)}/check`, U({})));
		},
		async syncShop(t, n) {
			return H(await e(`/api/sales/shops/${encodeURIComponent(t)}/sync`, U(n ? { request_key: n } : {})));
		},
		async jobs() {
			return H(await e("/api/sales/jobs"), "jobs");
		},
		async events(t) {
			return H(await e(`/api/sales/items/${encodeURIComponent(t)}/events`), "events");
		},
		async saveSource(t) {
			return H(await e("/api/sales/sources", U(t)));
		},
		async saveShop(t) {
			return H(await e("/api/sales/shops", U(t)));
		},
		async deleteShop(t) {
			return H(await e(`/api/sales/shops/${encodeURIComponent(t)}`, { method: "DELETE" }));
		}
	};
}
// src/sales.ts
function G(e, t = {}) {
	let n = ne(B, {
		api: t.api || W(),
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
export { G as mountSales };
