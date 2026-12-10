import { A as e, C as t, F as n, G as r, H as i, K as a, L as o, M as s, R as c, S as l, _ as u, a as d, c as f, d as p, dt as m, g as h, h as g, i as _, it as v, j as y, l as b, lt as x, m as S, mt as C, n as w, o as T, s as ee, tt as E, v as D, x as O } from "./_plugin-vue_export-helper-DEroNXrJ.js";
import { t as te } from "./ListPagination-JnIXFJcm.js";
import { t as k } from "./TableState-0Tih13KL.js";
import { r as ne } from "./client-B5R_MNgP.js";
// src/features/sales/SalesFilters.vue?vue&type=script&setup=true&lang.ts
var re = { class: "sales-tabs-bar" }, ie = {
	class: "sales-tabs",
	role: "tablist",
	"aria-label": "销售状态"
}, A = [
	"data-status",
	"aria-selected",
	"onClick"
], j = { class: "ui-list-toolbar sales-toolbar" }, M = { class: "ui-list-toolbar__main" }, N = { class: "ui-list-count" }, ae = ["value"], oe = ["value"], se = /* @__PURE__ */ t({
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
		"search",
		"apply"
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
		], l = S({
			get: () => r.query,
			set: (e) => i("update:query", e)
		}), u = S({
			get: () => r.sourceId,
			set: (e) => i("update:sourceId", e)
		}), h = S({
			get: () => r.shopId,
			set: (e) => i("update:shopId", e)
		});
		return (t, r) => (n(), D(p, null, [g("div", re, [g("div", ie, [(n(), D(p, null, o(s, ([t, n, r]) => g("button", {
			key: r,
			type: "button",
			role: "tab",
			"data-status": r,
			"aria-selected": e.status === t,
			class: m({ "is-active": e.status === t }),
			onClick: (e) => i("status", t)
		}, [O(C(n), 1), g("span", null, C(e.counts[r]), 1)], 10, A)), 64))]), c(t.$slots, "head-actions")]), g("div", j, [g("div", M, [
			g("span", N, C(e.total.toLocaleString()) + " 条", 1),
			a(g("input", {
				"onUpdate:modelValue": r[0] ||= (e) => l.value = e,
				class: "sales-search",
				type: "search",
				placeholder: "搜索邮箱、订单号或商品",
				"aria-label": "搜索销售条目",
				onKeyup: r[1] ||= f((e) => i("search"), ["enter"])
			}, null, 544), [[T, l.value]]),
			a(g("select", {
				"onUpdate:modelValue": r[2] ||= (e) => u.value = e,
				"aria-label": "账号来源",
				onChange: r[3] ||= (e) => i("apply")
			}, [r[6] ||= g("option", { value: "" }, "全部来源", -1), (n(!0), D(p, null, o(e.sources, (e) => (n(), D("option", {
				key: e.id,
				value: e.id
			}, C(e.name), 9, ae))), 128))], 544), [[d, u.value]]),
			a(g("select", {
				"onUpdate:modelValue": r[4] ||= (e) => h.value = e,
				"aria-label": "店铺",
				onChange: r[5] ||= (e) => i("apply")
			}, [r[7] ||= g("option", { value: null }, "全部店铺", -1), (n(!0), D(p, null, o(e.shops, (e) => (n(), D("option", {
				key: e.id,
				value: e.id
			}, C(e.name), 9, oe))), 128))], 544), [[d, h.value]]),
			c(t.$slots, "bulk-actions")
		]), c(t.$slots, "actions")])], 64));
	}
}), ce = { class: "ui-table-scroll" }, le = { class: "ui-table ui-table--sticky-end sales-table" }, ue = { class: "ui-col-check" }, de = ["checked", "indeterminate"], fe = { class: "ui-col-check" }, pe = [
	"data-item-check",
	"checked",
	"aria-label",
	"onChange"
], me = {
	key: 0,
	class: "sales-error"
}, he = { key: 0 }, P = {
	key: 0,
	class: "sales-warning"
}, F = {
	key: 1,
	class: "sales-muted"
}, ge = { class: "sales-row-actions" }, I = ["onClick"], L = ["data-release-item", "onClick"], _e = /* @__PURE__ */ t({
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
		let r = e, i = t, a = S(() => r.selected.size), s = S(() => r.items.length > 0 && r.items.every((e) => r.selected.has(e.id))), c = (e) => ({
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
		}[e.sync_status] || "待确认", d = (e, t) => e == null ? "—" : `${e.toFixed(2)} ${t}`, f = (e) => d(e.order_amount ?? (e.order_ref ? null : e.price ?? (e.status === "sold" ? null : e.product_price)), e.currency), _ = (e) => e.order_amount == null ? e.order_ref ? "订单金额待补全" : e.price == null ? e.status === "sold" ? "售出金额未记录" : e.product_price == null ? "尚未产生订单" : "商品价 · 尚未售出" : "标记价格" : "订单实付", v = (e) => e === "sold" ? "success" : e === "listed" ? "active" : "neutral";
		return (t, r) => (n(), D("div", ce, [g("table", le, [g("thead", null, [g("tr", null, [
			g("th", ue, [g("input", {
				type: "checkbox",
				checked: s.value,
				indeterminate: a.value > 0 && !s.value,
				"aria-label": "选择当前页",
				onChange: r[0] ||= (e) => i("selectPage", e.target.checked)
			}, null, 40, de)]),
			r[2] ||= g("th", null, "账号与来源", -1),
			r[3] ||= g("th", null, "销售状态", -1),
			r[4] ||= g("th", null, "店铺 / 商品", -1),
			r[5] ||= g("th", null, "订单与金额", -1),
			r[6] ||= g("th", null, "同步与归档", -1),
			r[7] ||= g("th", null, "操作", -1)
		])]), g("tbody", null, [e.loading || e.error || !e.items.length ? (n(), h(k, {
			key: 0,
			colspan: 7,
			loading: e.loading,
			error: e.error,
			title: "暂无销售条目",
			text: "可从账号列表批量加入待售，或调整筛选条件。",
			"retry-label": "重试",
			onRetry: r[1] ||= (e) => i("retry")
		}, null, 8, ["loading", "error"])) : (n(!0), D(p, { key: 1 }, o(e.items, (t) => (n(), D("tr", {
			key: t.id,
			class: m({ "is-selected": e.selected.has(t.id) })
		}, [
			g("td", fe, [g("input", {
				"data-item-check": t.id,
				type: "checkbox",
				checked: e.selected.has(t.id),
				"aria-label": `选择销售条目 ${t.id}`,
				onChange: (e) => i("select", t.id, e.target.checked)
			}, null, 40, pe)]),
			g("td", null, [g("strong", null, C(t.email), 1), g("small", null, C(t.source_id) + " · 账号 #" + C(t.account_id) + " · " + C(t.plan || "套餐未记录"), 1)]),
			g("td", null, [g("span", { class: m(["ui-badge", `ui-badge--${v(t.status)}`]) }, C(c(t.status)), 3), t.error_message ? (n(), D("small", me, C(t.error_message), 1)) : u("", !0)]),
			g("td", null, [g("strong", null, C(t.shop_name || "未上架"), 1), g("small", null, C(t.product_name || "尚未选择商品"), 1)]),
			g("td", null, [
				g("strong", null, C(f(t)), 1),
				g("small", null, C(_(t)), 1),
				t.order_ref ? (n(), D("small", he, C(t.order_ref), 1)) : u("", !0)
			]),
			g("td", null, [
				g("span", { class: m(["ui-badge", t.sync_status === "failed" ? "ui-badge--danger" : t.sync_status === "running" ? "ui-badge--active" : ""]) }, C(l(t)), 3),
				t.archive_pending ? (n(), D("small", P, "归档待办")) : u("", !0),
				t.archived ? (n(), D("small", F, "来源已归档")) : u("", !0)
			]),
			g("td", null, [g("div", ge, [g("button", {
				type: "button",
				class: "ui-link",
				onClick: (e) => i("history", t)
			}, "历史", 8, I), g("button", {
				type: "button",
				class: "ui-link",
				"data-release-item": t.id,
				onClick: (e) => i("release", t.id, e)
			}, "移出贩卖区", 8, L)])])
		], 2))), 128))])])]));
	}
});
// src/features/sales/useSalesList.ts
function ve(e, t = () => {}, n = () => {}) {
	let r = v([]), a = E(0), o = E(1), s = E(20), c = E(""), l = E(null), u = E(""), d = E(""), f = E({
		all: 0,
		for_sale: 0,
		listed: 0,
		sold: 0
	}), p = E(/* @__PURE__ */ new Set()), m = E(!1), h = E(""), g = E(!1), _ = S(() => Math.max(1, Math.ceil(a.value / s.value))), y = 0;
	function b() {
		p.value = /* @__PURE__ */ new Set();
	}
	i(d, () => {
		b(), o.value = 1;
	});
	function x(e) {
		d.value = e;
	}
	function C(e) {
		u.value = e;
	}
	function w(e) {
		l.value = e;
	}
	function T() {
		return o.value = 1, O();
	}
	function ee() {
		return o.value = 1, b(), O();
	}
	function D(e) {
		l.value === e && (l.value = null, o.value = 1, b());
	}
	async function O() {
		if (!g.value) return;
		let t = ++y;
		m.value = !0, h.value = "";
		try {
			let n = {
				page: o.value,
				page_size: s.value,
				status: c.value,
				shop_id: l.value,
				source_id: u.value,
				q: d.value
			}, i = await e.list(n);
			if (t !== y) return;
			if (a.value = i.total, f.value = i.counts, o.value > _.value) {
				o.value = _.value, await O();
				return;
			}
			r.value = i.items;
		} catch (e) {
			if (t !== y) return;
			h.value = e instanceof Error ? e.message : "销售列表加载失败，请稍后重试。";
		} finally {
			t === y && (m.value = !1);
		}
	}
	function te(e) {
		c.value !== e && (c.value = e, o.value = 1, b(), O());
	}
	function k(e, t) {
		let n = new Set(p.value);
		(t === void 0 ? n.has(e) : !t) ? n.delete(e) : n.add(e), p.value = n;
	}
	function ne(e) {
		let t = new Set(p.value);
		r.value.forEach((n) => e ? t.add(n.id) : t.delete(n.id)), p.value = t;
	}
	async function re(r) {
		let i = [...p.value];
		if (!i.length) t("请先选择销售条目");
		else try {
			let a = await e.changeStatus({
				item_ids: i,
				status: r
			}), o = new Set(a.items.filter((e) => e.status === "failed" || e.error_code).map((e) => e.id));
			p.value = new Set(i.filter((e) => o.has(e))), n(a.items), a.failed_count ? t(`已完成 ${a.success_count} 项，失败 ${a.failed_count} 项`) : t(`已更新 ${a.success_count} 项`), await O();
		} catch (e) {
			t(e instanceof Error ? e.message : "批量修改状态失败，请稍后重试。");
		}
	}
	async function ie(r) {
		let i = await e.releaseItems({ item_ids: r }), a = new Set(p.value);
		for (let e of i.items) e.status === "released" && !e.error_code ? a.delete(e.id) : a.add(e.id);
		p.value = a, n(i.items);
		let o = `已移出贩卖区 ${i.released_count} 项`;
		t(i.failed_count ? `${o}，失败 ${i.failed_count} 项` : o), await O();
	}
	function A(e) {
		let t = Math.min(_.value, Math.max(1, e));
		t !== o.value && (o.value = t, O());
	}
	function j(e) {
		e !== s.value && (s.value = e, o.value = 1, O());
	}
	function M(e) {
		g.value = e, e ? O() : (y++, m.value = !1);
	}
	return {
		items: r,
		total: a,
		page: o,
		pageSize: s,
		status: c,
		shopId: l,
		sourceId: u,
		query: d,
		counts: f,
		pages: _,
		selected: p,
		loading: m,
		error: h,
		visible: g,
		refresh: O,
		setVisible: M,
		setStatus: te,
		toggle: k,
		togglePage: ne,
		clearSelection: b,
		changeStatus: re,
		releaseItems: ie,
		setPage: A,
		setSize: j,
		setQuery: x,
		setSource: C,
		setShop: w,
		search: T,
		applyFilters: ee,
		clearShopFilter: D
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
}, R = /* @__PURE__ */ t({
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
		let f = t, h = f.notify || ((e) => {}), v = E([]), w = E([]), k = E([]), ne = E(!1), re = E(""), ie = E(!1), A = E(f.initialVisible), j = E(!1), M = E(!1), N = E("shops"), ae = E(!1), oe = E([]), ce = E(!1), le = E(""), ue = E(!1), de = E([]), fe = E(null), pe = E(!1), me = E(""), he = E([]), P = E(null), F = E(null), ge = E(!1), I = E(null), L = E(!1), R = E(""), z = E(!1), B = E("local"), V = E(""), It = E(!1), H = E({
			id: "",
			name: "",
			kind: "remote",
			base_url: "",
			auth_env: "",
			enabled: !0
		}), U = E({
			name: "",
			platform: "liandong",
			base_url: "https://wzyp.cn",
			token_env: "",
			enabled: !1,
			owner_id: f.executorId,
			sync_interval: 60
		}), W = E(null), G = E(null), Lt = E(null), K = E(!1), q = E(""), Rt = E(null), J = E(null), zt = E(null), Bt = S(() => w.value.filter((e) => e.error_code && (X.shopId.value == null || X.shopId.value === e.id))), Vt = (e) => e.error_code === "shop_auth_invalid" ? "商户授权已失效，请更新 Token 后检查连接，再重新同步。" : e.error_message || `同步失败（${e.error_code}）`, Ht = (e) => e ? new Date(e).toLocaleString("zh-CN", { hour12: !1 }) : "尚未成功同步";
		S(() => X.items.value.filter((e) => X.selected.value.has(e.id)));
		let Ut = S(() => {
			let e = w.value.find((e) => e.id === P.value);
			return e && e.owner_id !== f.executorId ? `当前执行端为 ${f.executorId}，店铺绑定 ${e.owner_id}；提交后由后端校验执行端权限。` : "";
		});
		function Y(e) {
			h(e);
		}
		let X = ve(f.api, (e) => Y(e), (e) => {
			he.value = e.filter((e) => e.status === "failed" || !!e.error_code);
		}), Wt = S(() => X.selected.value.size), Gt = S(() => !!I.value || j.value || M.value || ae.value || ue.value || z.value), Kt = 0, qt = 0, Jt = 0;
		async function Z() {
			let e = ++Kt;
			ne.value = !0, re.value = "";
			try {
				let [t, n] = await Promise.all([f.api.sources(), f.api.shops()]);
				if (e !== Kt || !A.value) return;
				v.value = t.sources, w.value = n.shops, !B.value && v.value[0] && (B.value = v.value[0].id), ie.value = !0;
			} catch (t) {
				e === Kt && A.value && (re.value = t instanceof Error ? t.message : "销售配置加载失败，请重试。");
			} finally {
				e === Kt && (ne.value = !1);
			}
		}
		async function Yt(e) {
			if (k.value = [], F.value = null, e != null) try {
				k.value = (await f.api.products(e)).products;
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
			Wt.value ? (J.value = document.activeElement, j.value = !0, P.value = w.value.find((e) => e.enabled)?.id || w.value[0]?.id || null, P.value != null && Yt(P.value), Q()) : Y("请先选择待售条目。");
		}
		async function $t() {
			if (P.value == null || F.value == null) Y("请选择店铺和商品。");
			else {
				ge.value = !0;
				try {
					let e = await f.api.listItems({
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
			let e = V.value.split(/[,\s，]+/).map((e) => Number(e)).filter((e) => Number.isSafeInteger(e) && e > 0);
			if (!B.value || !e.length) Y("请输入账号 ID，并选择账号来源。");
			else {
				It.value = !0;
				try {
					let t = await f.api.addItems({
						source_id: B.value,
						account_ids: [...new Set(e)]
					});
					z.value = !1, V.value = "", Y(t.failed_count ? `已加入 ${t.success_count} 个，失败 ${t.failed_count} 个` : `已加入 ${t.success_count} 个`), await X.refresh();
				} catch (e) {
					Y(e instanceof Error ? e.message : "加入待售失败，请重试。");
				} finally {
					It.value = !1;
				}
			}
		}
		async function rn() {
			if (X.shopId.value == null) Y("请先选择店铺。");
			else try {
				Y(`同步任务已受理：${(await f.api.syncShop(X.shopId.value, globalThis.crypto?.randomUUID?.() || `sync-${Date.now()}`)).task_id}`), await Z(), await X.refresh();
			} catch (e) {
				Y(e instanceof Error ? e.message : "同步任务提交失败，请重试。");
			}
		}
		async function an(e) {
			try {
				Y(`连接成功，已读取 ${(await f.api.checkShop(e)).product_count} 个商品。`), await Z();
			} catch (e) {
				Y(e instanceof Error ? e.message : "店铺连接检查失败，请重试。");
			}
		}
		async function on() {
			J.value = document.activeElement, ae.value = !0, oe.value = [], le.value = "", ce.value = !0;
			let e = ++qt;
			try {
				let t = await f.api.jobs();
				e === qt && (oe.value = t.jobs);
			} catch (t) {
				e === qt && (le.value = t instanceof Error ? t.message : "任务回执加载失败，请重试。");
			} finally {
				e === qt && (ce.value = !1);
			}
			Q();
		}
		async function sn(e) {
			J.value = document.activeElement, fe.value = e, ue.value = !0, de.value = [], me.value = "", pe.value = !0;
			let t = ++Jt;
			try {
				let n = await f.api.events(e.id);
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
				owner_id: f.executorId,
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
					let t = await f.api.deleteShop(e.id);
					W.value === e.id && ln(), P.value === e.id && (P.value = null, k.value = [], F.value = null), X.clearShopFilter(e.id), Lt.value = null, Y(t.archived ? "店铺已移除，销售历史已保留。" : "店铺已删除。"), await Promise.all([Z(), X.refresh()]);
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
				await f.api.saveSource(t), Y("来源已保存。"), await Z(), G.value = null, H.value = {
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
				owner_id: e.owner_id || f.executorId,
				sync_interval: Number(e.sync_interval ?? 60)
			};
			try {
				await f.api.saveShop(t), Y("店铺已保存。"), await Z(), W.value = null, U.value = {
					name: "",
					platform: "liandong",
					base_url: "https://wzyp.cn",
					token_env: "",
					enabled: !1,
					owner_id: f.executorId,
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
			let t = J.value;
			I.value ? (I.value = null, R.value = "", e(() => {
				(t?.isConnected ? t : zt.value?.querySelector("[data-sales-refresh]"))?.focus({ preventScroll: !0 });
			})) : t?.focus({ preventScroll: !0 }), j.value = !1, M.value = !1, ae.value = !1, ue.value = !1, z.value = !1, Lt.value = null, q.value = "", qt++, Jt++, J.value = null;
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
			(n || r) && f.openTask?.(n, r);
		}
		return i(() => X.shopId.value, (e) => {
			e != null && Yt(e);
		}), s(() => {
			document.addEventListener("keydown", hn), A.value && (X.setVisible(!0), Z());
		}), i(A, (e) => {
			e && !ie.value && Z(), e || (Kt++, qt++, Jt++);
		}), y(() => document.removeEventListener("keydown", hn)), c({
			setVisible: Zt,
			refresh: () => Promise.all([X.refresh(), Z()]),
			addAccounts: (e, t) => {
				B.value = e, V.value = t.join(","), z.value = !0, Q();
			},
			closeDialogs: $
		}), (e, t) => a((n(), D("section", ye, [g("div", {
			ref_key: "workspace",
			ref: zt,
			class: "ui-list sales-workspace",
			inert: !!I.value
		}, [
			l(se, {
				total: x(X).total.value,
				status: x(X).status.value,
				counts: x(X).counts.value,
				query: x(X).query.value,
				"source-id": x(X).sourceId.value,
				"shop-id": x(X).shopId.value,
				sources: v.value,
				shops: w.value,
				onStatus: x(X).setStatus,
				"onUpdate:query": x(X).setQuery,
				"onUpdate:sourceId": x(X).setSource,
				"onUpdate:shopId": x(X).setShop,
				onSearch: x(X).search,
				onApply: x(X).applyFilters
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
							M.value = !0, N.value = "shops", Q();
						}
					}, "店铺与来源"),
					g("button", {
						type: "button",
						class: "ui-button",
						"data-open-jobs": "",
						onClick: on
					}, "任务回执")
				])]),
				"bulk-actions": r(() => [Wt.value ? (n(), D("div", Se, [
					g("span", Ce, "已选 " + C(Wt.value) + " 项", 1),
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
						onClick: t[2] ||= (e) => x(X).changeStatus("listed")
					}, "标记已上架"),
					g("button", {
						type: "button",
						class: "ui-button",
						"data-bulk-status": "sold",
						onClick: t[3] ||= (e) => x(X).changeStatus("sold")
					}, "标记已售出"),
					g("button", {
						type: "button",
						class: "ui-button",
						"data-bulk-status": "for_sale",
						onClick: t[4] ||= (e) => x(X).changeStatus("for_sale")
					}, "撤销售出"),
					g("button", {
						type: "button",
						class: "ui-button",
						"data-bulk-release": "",
						onClick: t[5] ||= (e) => en([...x(X).selected.value], e)
					}, "移出贩卖区")
				])) : u("", !0)]),
				actions: r(() => [g("div", we, [g("button", {
					type: "button",
					class: "ui-button ui-refresh-button",
					"data-sales-refresh": "",
					disabled: x(X).loading.value,
					onClick: Xt
				}, C(x(X).loading.value ? "刷新中…" : "刷新"), 9, Te), g("button", {
					type: "button",
					class: "ui-button",
					disabled: x(X).shopId.value == null,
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
				"onSearch",
				"onApply"
			]),
			re.value ? (n(), D("div", De, [g("span", null, C(re.value), 1), g("button", {
				type: "button",
				class: "ui-link",
				disabled: ne.value,
				onClick: Z
			}, "重试", 8, Oe)])) : u("", !0),
			he.value.length ? (n(), D("div", ke, [g("div", Ae, [t[30] ||= g("span", null, "以下条目处理失败，已保留勾选以便重试。", -1), g("button", {
				type: "button",
				class: "ui-link",
				"data-dismiss-receipts": "",
				onClick: t[6] ||= (e) => he.value = []
			}, "关闭")]), g("ul", je, [(n(!0), D(p, null, o(he.value, (e) => (n(), D("li", { key: e.id }, [
				O("#" + C(e.id) + " · " + C(e.status), 1),
				e.error_code ? (n(), D(p, { key: 0 }, [O(" · " + C(e.error_code), 1)], 64)) : u("", !0),
				e.message ? (n(), D(p, { key: 1 }, [O("：" + C(e.message), 1)], 64)) : u("", !0)
			]))), 128))])])) : u("", !0),
			(n(!0), D(p, null, o(Bt.value, (e) => (n(), D("div", {
				key: e.id,
				class: "sales-sync-error",
				"data-shop-sync-error": e.id,
				role: "alert"
			}, [g("strong", null, C(e.name) + "：" + C(Vt(e)), 1), g("span", null, "上次成功同步：" + C(Ht(e.last_synced_at)) + "；列表保留上次确认的数据。", 1)], 8, Me))), 128)),
			l(_e, {
				items: x(X).items.value,
				selected: x(X).selected.value,
				loading: x(X).loading.value,
				error: x(X).error.value,
				onSelect: x(X).toggle,
				onSelectPage: x(X).togglePage,
				onHistory: sn,
				onRelease: t[7] ||= (e, t) => en([e], t),
				onRetry: x(X).refresh
			}, null, 8, [
				"items",
				"selected",
				"loading",
				"error",
				"onSelect",
				"onSelectPage",
				"onRetry"
			]),
			l(te, {
				page: x(X).page.value,
				size: x(X).pageSize.value,
				pages: x(X).pages.value,
				total: x(X).total.value,
				busy: x(X).loading.value,
				"page-sizes": [
					20,
					50,
					100
				],
				label: "销售条目分页",
				"onUpdate:page": x(X).setPage,
				"onUpdate:size": x(X).setSize
			}, null, 8, [
				"page",
				"size",
				"pages",
				"total",
				"busy",
				"onUpdate:page",
				"onUpdate:size"
			])
		], 8, be), Gt.value ? (n(), D("div", {
			key: 0,
			ref_key: "dialog",
			ref: Rt,
			class: "sales-modal-backdrop",
			onClick: b($, ["self"])
		}, [I.value ? (n(), D("section", {
			key: 0,
			class: "sales-dialog",
			role: "alertdialog",
			"aria-modal": "true",
			"aria-labelledby": "salesReleaseTitle",
			"aria-describedby": "salesReleaseImpact",
			"aria-busy": L.value
		}, [
			g("header", null, [g("div", null, [t[31] ||= g("h2", { id: "salesReleaseTitle" }, "移出贩卖区", -1), g("p", null, "将 " + C(I.value.length) + " 个销售条目移出贩卖区。", 1)])]),
			g("div", Pe, [t[32] ||= g("div", { id: "salesReleaseImpact" }, "源账号、销售历史和原归档状态会保留。有关联库存的条目请先撤回平台库存。同店有活动销售任务时，请等任务结束再操作。已有成交或订单的条目无法移出。", -1), R.value ? (n(), D("div", Fe, C(R.value), 1)) : u("", !0)]),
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
			}, C(L.value ? "移出中…" : "确认移出"), 9, Le)])
		], 8, Ne)) : j.value ? (n(), D("section", Re, [
			g("header", null, [g("div", null, [t[33] ||= g("h2", { id: "salesListingTitle" }, "选择店铺商品", -1), g("p", null, "将 " + C(Wt.value) + " 个销售条目提交为持久上架任务。", 1)]), g("button", {
				type: "button",
				class: "ui-button",
				onClick: $
			}, "关闭")]),
			g("div", ze, [
				g("label", null, [t[35] ||= O("店铺", -1), a(g("select", {
					"onUpdate:modelValue": t[8] ||= (e) => P.value = e,
					onChange: t[9] ||= (e) => Yt(P.value)
				}, [t[34] ||= g("option", { value: null }, "请选择", -1), (n(!0), D(p, null, o(w.value, (e) => (n(), D("option", {
					key: e.id,
					value: e.id
				}, C(e.name), 9, Be))), 128))], 544), [[d, P.value]])]),
				Ut.value ? (n(), D("p", Ve, C(Ut.value), 1)) : u("", !0),
				g("label", null, [t[37] ||= O("商品", -1), a(g("select", { "onUpdate:modelValue": t[10] ||= (e) => F.value = e }, [t[36] ||= g("option", { value: null }, "请选择", -1), (n(!0), D(p, null, o(k.value, (e) => (n(), D("option", {
					key: e.id,
					value: e.id,
					disabled: e.status === "unavailable"
				}, C(e.name) + " · " + C(e.goods_key), 9, He))), 128))], 512), [[d, F.value]])])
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
			}, C(ge.value ? "提交中…" : "提交上架"), 9, Ue)])
		])) : z.value ? (n(), D("section", We, [
			g("header", null, [t[38] ||= g("div", null, [g("h2", { id: "salesAddTitle" }, "加入待售"), g("p", null, "只读取所选来源的账号摘要，不显示密码、Token 或完整交付材料。")], -1), g("button", {
				type: "button",
				class: "ui-button",
				onClick: $
			}, "关闭")]),
			g("div", Ge, [g("label", null, [t[39] ||= O("账号来源", -1), a(g("select", { "onUpdate:modelValue": t[11] ||= (e) => B.value = e }, [(n(!0), D(p, null, o(v.value, (e) => (n(), D("option", {
				key: e.id,
				value: e.id
			}, C(e.name), 9, Ke))), 128))], 512), [[d, B.value]])]), g("label", null, [t[40] ||= O("账号 ID", -1), a(g("input", {
				"onUpdate:modelValue": t[12] ||= (e) => V.value = e,
				inputmode: "numeric",
				placeholder: "例如 1024,1025"
			}, null, 512), [[T, V.value]])])]),
			g("footer", null, [g("button", {
				type: "button",
				class: "ui-button",
				onClick: $
			}, "取消"), g("button", {
				type: "button",
				class: "ui-button ui-button--primary",
				disabled: It.value,
				onClick: nn
			}, C(It.value ? "加入中…" : "加入待售"), 9, qe)])
		])) : M.value ? (n(), D("section", Je, [
			g("header", null, [t[41] ||= g("div", null, [g("h2", { id: "salesManagementTitle" }, "店铺与来源"), g("p", null, "这里只保存环境变量名称，不保存或展示真实 Token、授权码和交付资料。")], -1), g("button", {
				type: "button",
				class: "ui-button",
				onClick: $
			}, "关闭")]),
			g("div", Ye, [g("button", {
				type: "button",
				class: m({ "is-active": N.value === "shops" }),
				onClick: t[13] ||= (e) => N.value = "shops"
			}, "店铺", 2), g("button", {
				type: "button",
				class: m({ "is-active": N.value === "sources" }),
				onClick: t[14] ||= (e) => N.value = "sources"
			}, "账号来源", 2)]),
			g("div", Xe, [N.value === "shops" ? (n(), D(p, { key: 0 }, [g("div", Ze, [(n(!0), D(p, null, o(w.value, (e) => (n(), D("article", { key: e.id }, [
				g("strong", null, C(e.name), 1),
				g("span", null, C(e.platform) + " · " + C(e.enabled ? "已启用" : "未启用") + " · " + C(e.token_env || "未配置环境变量") + " · Token " + C(e.token_configured ? "已配置" : "缺失"), 1),
				e.error_code ? (n(), D("span", Qe, C(Vt(e)), 1)) : u("", !0),
				g("span", null, "上次成功同步：" + C(Ht(e.last_synced_at)), 1),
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
				Lt.value?.id === e.id ? (n(), D("div", {
					key: 1,
					class: "sales-delete-confirm",
					role: "alertdialog",
					"aria-labelledby": `deleteShopTitle-${e.id}`
				}, [
					g("strong", { id: `deleteShopTitle-${e.id}` }, "删除店铺“" + C(e.name) + "”？", 9, it),
					t[42] ||= g("p", null, "空店铺将直接删除；已有销售记录的店铺会移出列表并停止同步，历史记录继续保留。店铺平台上的商品和库存不会被删除。", -1),
					q.value ? (n(), D("p", at, C(q.value), 1)) : u("", !0),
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
					}, C(K.value ? "删除中…" : "确认删除"), 9, ct)])
				], 8, rt)) : u("", !0)
			]))), 128)), w.value.length ? u("", !0) : (n(), D("p", lt, "还没有店铺配置。"))]), g("div", ut, [
				g("label", null, [t[43] ||= O("店铺名称", -1), a(g("input", { "onUpdate:modelValue": t[16] ||= (e) => U.value.name = e }, null, 512), [[T, U.value.name]])]),
				g("label", null, [t[44] ||= O("Token 环境变量", -1), a(g("input", {
					"onUpdate:modelValue": t[17] ||= (e) => U.value.token_env = e,
					placeholder: "LIANDONG_TOKEN"
				}, null, 512), [[T, U.value.token_env]])]),
				g("label", null, [t[45] ||= O("基础地址", -1), a(g("input", { "onUpdate:modelValue": t[18] ||= (e) => U.value.base_url = e }, null, 512), [[T, U.value.base_url]])]),
				g("label", null, [t[46] ||= O("执行端", -1), a(g("input", { "onUpdate:modelValue": t[19] ||= (e) => U.value.owner_id = e }, null, 512), [[T, U.value.owner_id]])]),
				g("label", null, [t[47] ||= O("同步周期（秒）", -1), a(g("input", {
					"onUpdate:modelValue": t[20] ||= (e) => U.value.sync_interval = e,
					type: "number",
					min: "1",
					step: "1"
				}, null, 512), [[
					T,
					U.value.sync_interval,
					void 0,
					{ number: !0 }
				]])]),
				g("label", dt, [a(g("input", {
					"onUpdate:modelValue": t[21] ||= (e) => U.value.enabled = e,
					type: "checkbox"
				}, null, 512), [[_, U.value.enabled]]), t[48] ||= O("启用店铺", -1)]),
				g("button", {
					type: "button",
					class: "ui-button ui-button--primary",
					disabled: K.value,
					onClick: mn
				}, C(W.value ? "保存修改" : "保存店铺"), 9, ft),
				W.value ? (n(), D("button", {
					key: 0,
					type: "button",
					class: "ui-link",
					onClick: ln
				}, "新建店铺")) : u("", !0)
			])], 64)) : (n(), D(p, { key: 1 }, [g("div", pt, [(n(!0), D(p, null, o(v.value, (e) => (n(), D("article", { key: e.id }, [
				g("strong", null, C(e.name), 1),
				g("span", null, C(e.id) + " · " + C(e.kind === "remote" ? "远端" : "本地") + " · " + C(e.enabled ? "已启用" : "未启用") + " · Auth " + C(e.auth_configured ? "已配置" : "缺失"), 1),
				g("button", {
					type: "button",
					class: "ui-link",
					onClick: (t) => fn(e)
				}, "编辑", 8, mt)
			]))), 128))]), g("div", ht, [
				g("label", null, [t[49] ||= O("来源 ID", -1), a(g("input", {
					"onUpdate:modelValue": t[22] ||= (e) => H.value.id = e,
					placeholder: "oracle",
					disabled: !!G.value
				}, null, 8, gt), [[T, H.value.id]])]),
				g("label", null, [t[50] ||= O("来源名称", -1), a(g("input", { "onUpdate:modelValue": t[23] ||= (e) => H.value.name = e }, null, 512), [[T, H.value.name]])]),
				g("label", null, [t[51] ||= O("基础地址", -1), a(g("input", { "onUpdate:modelValue": t[24] ||= (e) => H.value.base_url = e }, null, 512), [[T, H.value.base_url]])]),
				g("label", null, [t[52] ||= O("Auth 环境变量", -1), a(g("input", {
					"onUpdate:modelValue": t[25] ||= (e) => H.value.auth_env = e,
					placeholder: "ORACLE_SALES_AUTH"
				}, null, 512), [[T, H.value.auth_env]])]),
				g("label", null, [t[54] ||= O("来源类型", -1), a(g("select", { "onUpdate:modelValue": t[26] ||= (e) => H.value.kind = e }, [...t[53] ||= [g("option", { value: "local" }, "本地", -1), g("option", { value: "remote" }, "远端", -1)]], 512), [[d, H.value.kind]])]),
				g("label", _t, [a(g("input", {
					"onUpdate:modelValue": t[27] ||= (e) => H.value.enabled = e,
					type: "checkbox"
				}, null, 512), [[_, H.value.enabled]]), t[55] ||= O("启用来源", -1)]),
				g("button", {
					type: "button",
					class: "ui-button ui-button--primary",
					onClick: pn
				}, C(G.value ? "保存修改" : "保存来源"), 1),
				G.value ? (n(), D("button", {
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
		])) : ae.value ? (n(), D("section", vt, [g("header", null, [
			t[56] ||= g("div", null, [g("h2", { id: "salesJobsTitle" }, "任务回执"), g("p", null, "销售同步与上架任务按逐项结果展示，未知结果仍可重试。")], -1),
			g("button", {
				type: "button",
				class: "ui-button",
				disabled: ce.value,
				onClick: on
			}, "刷新回执", 8, yt),
			g("button", {
				type: "button",
				class: "ui-button",
				onClick: $
			}, "关闭")
		]), g("div", bt, [ce.value ? (n(), D("p", xt, "正在读取任务回执…")) : le.value ? (n(), D("p", St, [O(C(le.value) + " ", 1), g("button", {
			type: "button",
			class: "ui-link",
			onClick: on
		}, "重试")])) : oe.value.length ? u("", !0) : (n(), D("p", Ct, "暂无销售任务。")), (n(!0), D(p, null, o(oe.value, (e) => (n(), D("article", { key: String(e.id) }, [
			g("strong", null, C(gn(e.action)) + " · " + C(_n(e.status)), 1),
			g("span", null, [O("任务 " + C(e.task_id || e.id), 1), e.error_code ? (n(), D(p, { key: 0 }, [O(" · " + C(e.error_code), 1)], 64)) : u("", !0)]),
			e.error_message ? (n(), D("small", wt, C(e.error_message), 1)) : u("", !0),
			e.result_summary ? (n(), D("pre", Tt, C(vn(e.result_summary)), 1)) : u("", !0),
			yn(e).length ? (n(), D("ul", Et, [(n(!0), D(p, null, o(yn(e), (t, r) => (n(), D("li", { key: `${String(e.id)}-${r}` }, [O("#" + C(t.id ?? "—") + " · " + C(_n(String(t.status || ""))) + " · " + C(t.error_code || "完成"), 1), t.message ? (n(), D(p, { key: 0 }, [O("：" + C(t.message), 1)], 64)) : u("", !0)]))), 128))])) : u("", !0),
			e.task_id || e.run_id ? (n(), D("button", {
				key: 3,
				type: "button",
				class: "ui-link",
				onClick: (t) => bn(e)
			}, "查看任务详情", 8, Dt)) : u("", !0)
		]))), 128))])])) : (n(), D("section", Ot, [g("header", null, [g("div", null, [t[57] ||= g("h2", { id: "salesEventsTitle" }, "条目历史", -1), g("p", null, C(fe.value?.email) + " · 销售条目 #" + C(fe.value?.id), 1)]), g("button", {
			type: "button",
			class: "ui-button",
			onClick: $
		}, "关闭")]), g("div", kt, [pe.value ? (n(), D("p", At, "正在读取条目历史…")) : me.value ? (n(), D("p", jt, [O(C(me.value) + " ", 1), g("button", {
			type: "button",
			class: "ui-link",
			onClick: t[29] ||= (e) => fe.value && sn(fe.value)
		}, "重试")])) : de.value.length ? u("", !0) : (n(), D("p", Mt, "暂无变更记录。")), (n(!0), D(p, null, o(de.value, (e) => (n(), D("article", { key: e.id }, [
			g("div", Nt, [g("strong", null, C(e.event), 1), g("time", null, C(Ht(e.created_at)), 1)]),
			e.changes && Object.keys(e.changes).length ? (n(), D("dl", Pt, [(n(!0), D(p, null, o(e.changes, (e, t) => (n(), D("div", { key: String(t) }, [g("dt", null, C(t), 1), g("dd", null, C(typeof e == "object" && e ? JSON.stringify(e) : String(e ?? "—")), 1)]))), 128))])) : u("", !0),
			e.changes && Object.keys(e.changes).length ? (n(), D("details", Ft, [t[58] ||= g("summary", null, "原始变更数据", -1), g("pre", null, C(JSON.stringify(e.changes, null, 2)), 1)])) : u("", !0)
		]))), 128))])]))], 512)) : u("", !0)], 512)), [[ee, A.value]]);
	}
});
// src/api/sales.ts
function z(e) {
	if (!e || typeof e != "object" || Array.isArray(e)) throw Error("销售接口返回格式无效");
	return e;
}
function B(e, t) {
	let n = z(e);
	if (n.ok !== !0) throw Error(typeof n.error == "string" ? n.error : "销售接口返回失败");
	if (t && !Array.isArray(n[t])) throw Error("销售接口返回格式无效");
	return n;
}
function V(e) {
	return {
		method: "POST",
		headers: { "Content-Type": "application/json" },
		body: JSON.stringify(e)
	};
}
function It(e = ne) {
	return {
		async list(t) {
			return B(await e(`/api/sales/items?${new URLSearchParams(Object.entries(t).filter(([, e]) => e != null && e !== "").map(([e, t]) => [e, String(t)]))}`));
		},
		async sources() {
			return B(await e("/api/sales/sources"), "sources");
		},
		async shops() {
			return B(await e("/api/sales/shops"), "shops");
		},
		async products(t) {
			return B(await e(`/api/sales/shops/${encodeURIComponent(t)}/products`), "products");
		},
		async addItems(t) {
			return B(await e("/api/sales/items/add", V(t)), "items");
		},
		async changeStatus(t) {
			return B(await e("/api/sales/items/status", V(t)), "items");
		},
		async releaseItems(t) {
			return B(await e("/api/sales/items/release", V(t)), "items");
		},
		async listItems(t) {
			return B(await e("/api/sales/list", V(t)));
		},
		async checkShop(t) {
			return B(await e(`/api/sales/shops/${encodeURIComponent(t)}/check`, V({})));
		},
		async syncShop(t, n) {
			return B(await e(`/api/sales/shops/${encodeURIComponent(t)}/sync`, V(n ? { request_key: n } : {})));
		},
		async jobs() {
			return B(await e("/api/sales/jobs"), "jobs");
		},
		async events(t) {
			return B(await e(`/api/sales/items/${encodeURIComponent(t)}/events`), "events");
		},
		async saveSource(t) {
			return B(await e("/api/sales/sources", V(t)));
		},
		async saveShop(t) {
			return B(await e("/api/sales/shops", V(t)));
		},
		async deleteShop(t) {
			return B(await e(`/api/sales/shops/${encodeURIComponent(t)}`, { method: "DELETE" }));
		}
	};
}
// src/sales.ts
function H(e, t = {}) {
	let n = w(R, {
		api: t.api || It(),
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
export { H as mountSales };
