import { C as e, F as t, H as n, K as r, L as i, M as a, S as o, _ as s, a as c, c as l, ct as u, d, g as f, h as p, i as m, j as ee, l as te, m as h, n as g, o as _, pt as v, rt as y, s as ne, tt as b, ut as x, v as S, x as C } from "./_plugin-vue_export-helper-Di6Ipbtt.js";
import { t as re } from "./ListPagination-CsTmungi.js";
import { t as ie } from "./TableState-Cu7jYcl_.js";
import { r as ae } from "./client-B5R_MNgP.js";
// src/features/sales/useSalesList.ts
function oe(e, t = () => {}, n = () => {}) {
	let r = y([]), i = b(0), a = b(1), o = b(20), s = b(""), c = b(null), l = b(""), u = b(""), d = b({
		all: 0,
		for_sale: 0,
		listed: 0,
		sold: 0
	}), f = b(/* @__PURE__ */ new Set()), p = b(!1), m = b(""), ee = b(!1), te = h(() => Math.max(1, Math.ceil(i.value / o.value))), g = 0;
	function _() {
		f.value = /* @__PURE__ */ new Set();
	}
	async function v() {
		if (!ee.value) return;
		let t = ++g;
		p.value = !0, m.value = "";
		try {
			let n = {
				page: a.value,
				page_size: o.value,
				status: s.value,
				shop_id: c.value,
				source_id: l.value,
				q: u.value
			}, f = await e.list(n);
			if (t !== g) return;
			r.value = f.items, i.value = f.total, d.value = f.counts;
		} catch (e) {
			if (t !== g) return;
			m.value = e instanceof Error ? e.message : "销售列表加载失败，请稍后重试。";
		} finally {
			t === g && (p.value = !1);
		}
	}
	function ne(e) {
		s.value !== e && (s.value = e, a.value = 1, _(), v());
	}
	function x(e, t) {
		let n = new Set(f.value);
		(t === void 0 ? n.has(e) : !t) ? n.delete(e) : n.add(e), f.value = n;
	}
	function S(e) {
		let t = new Set(f.value);
		r.value.forEach((n) => e ? t.add(n.id) : t.delete(n.id)), f.value = t;
	}
	async function C(r) {
		let i = [...f.value];
		if (!i.length) t("请先选择销售条目");
		else try {
			let a = await e.changeStatus({
				item_ids: i,
				status: r
			}), o = new Set(a.items.filter((e) => e.status === "failed" || e.error_code).map((e) => e.id));
			f.value = new Set(i.filter((e) => o.has(e))), n(a.items), a.failed_count ? t(`已完成 ${a.success_count} 项，失败 ${a.failed_count} 项`) : t(`已更新 ${a.success_count} 项`), await v();
		} catch (e) {
			t(e instanceof Error ? e.message : "批量修改状态失败，请稍后重试。");
		}
	}
	function re(e) {
		let t = Math.min(te.value, Math.max(1, e));
		t !== a.value && (a.value = t, v());
	}
	function ie(e) {
		e !== o.value && (o.value = e, a.value = 1, v());
	}
	function ae(e) {
		ee.value = e, e ? v() : (g++, p.value = !1);
	}
	return {
		items: r,
		total: i,
		page: a,
		pageSize: o,
		status: s,
		shopId: c,
		sourceId: l,
		query: u,
		counts: d,
		pages: te,
		selected: f,
		loading: p,
		error: m,
		visible: ee,
		refresh: v,
		setVisible: ae,
		setStatus: ne,
		toggle: x,
		togglePage: S,
		clearSelection: _,
		changeStatus: C,
		setPage: re,
		setSize: ie
	};
}
// src/features/sales/SalesPage.vue?vue&type=script&setup=true&lang.ts
var se = {
	class: "sales-page",
	"aria-label": "贩卖区"
}, ce = { class: "ui-list sales-workspace" }, le = { class: "sales-tabs-bar" }, ue = {
	class: "sales-tabs",
	role: "tablist",
	"aria-label": "销售状态"
}, de = [
	"data-status",
	"aria-selected",
	"onClick"
], fe = { class: "sales-head-actions" }, pe = { class: "ui-list-toolbar sales-toolbar" }, me = { class: "ui-list-toolbar__main" }, he = { class: "ui-list-count" }, ge = ["value"], _e = ["value"], ve = {
	key: 0,
	class: "sales-bulk-actions",
	role: "group",
	"aria-label": "选中销售条目批量操作"
}, ye = {
	class: "sales-selection",
	role: "status"
}, be = { class: "ui-list-toolbar__actions" }, xe = ["disabled"], Se = ["disabled"], Ce = {
	key: 0,
	class: "ui-list-feedback is-error sales-meta-error",
	"data-sales-meta-error": "",
	role: "alert"
}, we = ["disabled"], Te = {
	key: 1,
	class: "ui-list-feedback is-error sales-receipt-banner",
	"data-sales-batch-receipts": "",
	role: "alert"
}, Ee = { class: "sales-receipt-head" }, De = { class: "sales-receipt-list" }, Oe = ["data-shop-sync-error"], ke = { class: "ui-table-scroll" }, Ae = { class: "ui-table ui-table--sticky-end sales-table" }, je = { class: "ui-col-check" }, Me = ["checked", "indeterminate"], Ne = { class: "ui-col-check" }, Pe = [
	"data-item-check",
	"checked",
	"aria-label",
	"onChange"
], Fe = {
	key: 0,
	class: "sales-error"
}, Ie = { key: 0 }, Le = {
	key: 0,
	class: "sales-warning"
}, Re = {
	key: 1,
	class: "sales-muted"
}, ze = ["onClick"], Be = {
	key: 0,
	class: "sales-dialog",
	role: "dialog",
	"aria-modal": "true",
	"aria-labelledby": "salesListingTitle"
}, Ve = { class: "sales-dialog-body" }, He = ["value"], Ue = {
	key: 0,
	class: "sales-notice sales-notice--warning"
}, We = ["value", "disabled"], Ge = ["disabled"], Ke = {
	key: 1,
	class: "sales-dialog",
	role: "dialog",
	"aria-modal": "true",
	"aria-labelledby": "salesAddTitle"
}, qe = { class: "sales-dialog-body" }, Je = ["value"], Ye = ["disabled"], Xe = {
	key: 2,
	class: "sales-dialog sales-dialog--wide",
	role: "dialog",
	"aria-modal": "true",
	"aria-labelledby": "salesManagementTitle"
}, Ze = { class: "sales-management-tabs" }, Qe = { class: "sales-dialog-body sales-management" }, $e = { class: "sales-config-list" }, et = {
	key: 0,
	class: "sales-error"
}, tt = { class: "sales-config-actions" }, nt = ["disabled", "onClick"], rt = ["disabled", "onClick"], it = [
	"data-delete-shop",
	"disabled",
	"onClick"
], at = ["aria-labelledby"], ot = ["id"], st = {
	key: 0,
	class: "sales-error",
	role: "alert"
}, ct = { class: "sales-config-actions" }, lt = ["disabled"], ut = ["disabled"], dt = {
	key: 0,
	class: "sales-empty"
}, ft = { class: "sales-form-grid" }, pt = { class: "sales-check" }, mt = ["disabled"], ht = { class: "sales-config-list" }, gt = ["onClick"], _t = { class: "sales-form-grid" }, vt = ["disabled"], yt = { class: "sales-check" }, bt = {
	key: 3,
	class: "sales-dialog sales-dialog--wide",
	role: "dialog",
	"aria-modal": "true",
	"aria-labelledby": "salesJobsTitle"
}, xt = ["disabled"], St = { class: "sales-dialog-body sales-jobs" }, Ct = {
	key: 0,
	class: "sales-empty"
}, wt = {
	key: 1,
	class: "sales-notice sales-notice--warning",
	role: "alert"
}, Tt = {
	key: 2,
	class: "sales-empty"
}, Et = { key: 0 }, Dt = { key: 1 }, Ot = { key: 2 }, kt = ["onClick"], At = {
	key: 4,
	class: "sales-dialog sales-dialog--wide",
	role: "dialog",
	"aria-modal": "true",
	"aria-labelledby": "salesEventsTitle"
}, jt = { class: "sales-dialog-body sales-events" }, Mt = {
	key: 0,
	class: "sales-empty"
}, Nt = {
	key: 1,
	class: "sales-notice sales-notice--warning",
	role: "alert"
}, Pt = {
	key: 2,
	class: "sales-empty"
}, Ft = { class: "sales-event-head" }, It = {
	key: 0,
	class: "sales-event-changes"
}, Lt = {
	key: 1,
	class: "sales-event-raw"
}, w = /* @__PURE__ */ e({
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
	setup(e, { expose: g }) {
		let y = e, ae = y.notify || ((e) => {}), w = b([]), T = b([]), E = b([]), D = b(!1), O = b(""), Rt = b(!1), k = b(y.initialVisible), A = b(!1), j = b(!1), M = b("shops"), zt = b(!1), Bt = b([]), Vt = b(!1), Ht = b(""), Ut = b(!1), Wt = b([]), N = b(null), Gt = b(!1), Kt = b(""), qt = b([]), P = b(null), F = b(null), Jt = b(!1), I = b(!1), L = b("local"), R = b(""), Yt = b(!1), z = b({
			id: "",
			name: "",
			kind: "remote",
			base_url: "",
			auth_env: "",
			enabled: !0
		}), B = b({
			name: "",
			platform: "liandong",
			base_url: "https://wzyp.cn",
			token_env: "",
			enabled: !1,
			owner_id: y.executorId,
			sync_interval: 60
		}), V = b(null), H = b(null), U = b(null), W = b(!1), G = b(""), Xt = b(null), Zt = b(null), Qt = [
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
		], $t = (e) => ({
			for_sale: "待售",
			listed: "已上架",
			sold: "已售出"
		})[e] || e || "全部", en = (e) => e.sync_status === "idle" ? e.listed_at ? "已同步" : e.status === "for_sale" ? "未上架" : "手工标记" : {
			pending: "等待上架",
			running: "同步中",
			success: "已同步",
			failed: "同步失败",
			paused: "已暂停",
			unknown: "待确认"
		}[e.sync_status] || "待确认", tn = (e, t) => e == null ? "—" : `${e.toFixed(2)} ${t}`, nn = (e) => tn(e.order_amount ?? (e.order_ref ? null : e.price ?? (e.status === "sold" ? null : e.product_price)), e.currency), rn = (e) => e.order_amount == null ? e.order_ref ? "订单金额待补全" : e.price == null ? e.status === "sold" ? "售出金额未记录" : e.product_price == null ? "尚未产生订单" : "商品价 · 尚未售出" : "标记价格" : "订单实付", an = h(() => T.value.filter((e) => e.error_code && (q.shopId.value == null || q.shopId.value === e.id))), on = (e) => e.error_code === "shop_auth_invalid" ? "商户授权已失效，请更新 Token 后检查连接，再重新同步。" : e.error_message || `同步失败（${e.error_code}）`, sn = (e) => e ? new Date(e).toLocaleString("zh-CN", { hour12: !1 }) : "尚未成功同步", cn = (e) => e === "sold" ? "success" : e === "listed" ? "active" : "neutral";
		h(() => q.items.value.filter((e) => q.selected.value.has(e.id)));
		let ln = h(() => {
			let e = T.value.find((e) => e.id === P.value);
			return e && e.owner_id !== y.executorId ? `当前执行端为 ${y.executorId}，店铺绑定 ${e.owner_id}；提交后由后端校验执行端权限。` : "";
		});
		function K(e) {
			ae(e);
		}
		let q = oe(y.api, (e) => K(e), (e) => {
			qt.value = e.filter((e) => e.status === "failed" || !!e.error_code);
		}), J = h(() => q.selected.value.size), un = h(() => q.items.value.length > 0 && q.items.value.every((e) => q.selected.value.has(e.id))), dn = 0, Y = 0, X = 0;
		async function Z() {
			let e = ++dn;
			D.value = !0, O.value = "";
			try {
				let [t, n] = await Promise.all([y.api.sources(), y.api.shops()]);
				if (e !== dn || !k.value) return;
				w.value = t.sources, T.value = n.shops, !L.value && w.value[0] && (L.value = w.value[0].id), Rt.value = !0;
			} catch (t) {
				e === dn && k.value && (O.value = t instanceof Error ? t.message : "销售配置加载失败，请重试。");
			} finally {
				e === dn && (D.value = !1);
			}
		}
		async function fn(e) {
			if (E.value = [], F.value = null, e != null) try {
				E.value = (await y.api.products(e)).products;
			} catch (e) {
				K(e instanceof Error ? e.message : "商品加载失败，请重试。");
			}
		}
		async function pn() {
			await Promise.all([Z(), q.refresh()]);
		}
		function mn(e) {
			k.value = e, q.setVisible(e);
		}
		function hn(e) {
			q.togglePage(e.target.checked);
		}
		function gn(e, t) {
			q.toggle(e, t.target.checked);
		}
		function _n() {
			J.value ? (Zt.value = document.activeElement, A.value = !0, P.value = T.value.find((e) => e.enabled)?.id || T.value[0]?.id || null, P.value != null && fn(P.value), Q()) : K("请先选择待售条目。");
		}
		async function vn() {
			if (P.value == null || F.value == null) K("请选择店铺和商品。");
			else {
				Jt.value = !0;
				try {
					let e = await y.api.listItems({
						shop_id: P.value,
						product_id: F.value,
						item_ids: [...q.selected.value],
						request_key: globalThis.crypto?.randomUUID?.() || `sales-${Date.now()}`
					});
					q.clearSelection(), A.value = !1, K(`上架任务已受理：${e.task_id}`), await q.refresh();
				} catch (e) {
					K(e instanceof Error ? e.message : "上架任务提交失败，请重试。");
				} finally {
					Jt.value = !1;
				}
			}
		}
		async function yn() {
			let e = R.value.split(/[,\s，]+/).map((e) => Number(e)).filter((e) => Number.isSafeInteger(e) && e > 0);
			if (!L.value || !e.length) K("请输入账号 ID，并选择账号来源。");
			else {
				Yt.value = !0;
				try {
					let t = await y.api.addItems({
						source_id: L.value,
						account_ids: [...new Set(e)]
					});
					I.value = !1, R.value = "", K(t.failed_count ? `已加入 ${t.success_count} 个，失败 ${t.failed_count} 个` : `已加入 ${t.success_count} 个`), await q.refresh();
				} catch (e) {
					K(e instanceof Error ? e.message : "加入待售失败，请重试。");
				} finally {
					Yt.value = !1;
				}
			}
		}
		async function bn() {
			if (q.shopId.value == null) K("请先选择店铺。");
			else try {
				K(`同步任务已受理：${(await y.api.syncShop(q.shopId.value, globalThis.crypto?.randomUUID?.() || `sync-${Date.now()}`)).task_id}`), await Z(), await q.refresh();
			} catch (e) {
				K(e instanceof Error ? e.message : "同步任务提交失败，请重试。");
			}
		}
		async function xn(e) {
			try {
				K(`连接成功，已读取 ${(await y.api.checkShop(e)).product_count} 个商品。`), await Z();
			} catch (e) {
				K(e instanceof Error ? e.message : "店铺连接检查失败，请重试。");
			}
		}
		async function Sn() {
			Zt.value = document.activeElement, zt.value = !0, Bt.value = [], Ht.value = "", Vt.value = !0;
			let e = ++Y;
			try {
				let t = await y.api.jobs();
				e === Y && (Bt.value = t.jobs);
			} catch (t) {
				e === Y && (Ht.value = t instanceof Error ? t.message : "任务回执加载失败，请重试。");
			} finally {
				e === Y && (Vt.value = !1);
			}
			Q();
		}
		async function Cn(e) {
			Zt.value = document.activeElement, N.value = e, Ut.value = !0, Wt.value = [], Kt.value = "", Gt.value = !0;
			let t = ++X;
			try {
				let n = await y.api.events(e.id);
				t === X && (Wt.value = n.events);
			} catch (e) {
				t === X && (Kt.value = e instanceof Error ? e.message : "历史记录加载失败，请重试。");
			} finally {
				t === X && (Gt.value = !1);
			}
			Q();
		}
		function wn(e) {
			V.value = e.id, B.value = { ...e };
		}
		function Tn() {
			V.value = null, B.value = {
				name: "",
				platform: "liandong",
				base_url: "https://wzyp.cn",
				token_env: "",
				enabled: !1,
				owner_id: y.executorId,
				sync_interval: 60
			};
		}
		function En(e) {
			U.value = e, G.value = "";
		}
		async function Dn() {
			let e = U.value;
			if (e && !W.value) {
				W.value = !0, G.value = "";
				try {
					let t = await y.api.deleteShop(e.id);
					V.value === e.id && Tn(), P.value === e.id && (P.value = null, E.value = [], F.value = null), q.shopId.value === e.id && (q.shopId.value = null, q.page.value = 1, q.clearSelection()), U.value = null, K(t.archived ? "店铺已移除，销售历史已保留。" : "店铺已删除。"), await Promise.all([Z(), q.refresh()]);
				} catch (e) {
					G.value = e instanceof Error ? e.message : "店铺删除失败，请重试。";
				} finally {
					W.value = !1;
				}
			}
		}
		function On(e) {
			H.value = e.id, z.value = { ...e };
		}
		async function kn() {
			if (!z.value.id || !z.value.name) {
				K("请填写来源 ID 和名称。");
				return;
			}
			let e = z.value, t = {
				id: H.value || e.id,
				name: e.name,
				kind: e.kind,
				base_url: e.base_url || "",
				auth_env: e.auth_env || "",
				enabled: e.enabled !== !1
			};
			try {
				await y.api.saveSource(t), K("来源已保存。"), await Z(), H.value = null, z.value = {
					id: "",
					name: "",
					kind: "remote",
					base_url: "",
					auth_env: "",
					enabled: !0
				};
			} catch (e) {
				K(e instanceof Error ? e.message : "来源保存失败，请重试。");
			}
		}
		async function An() {
			if (!B.value.name) {
				K("请填写店铺名称。");
				return;
			}
			let e = B.value, t = {
				id: V.value || e.id,
				name: e.name,
				platform: e.platform || "liandong",
				base_url: e.base_url || "https://wzyp.cn",
				token_env: e.token_env || "",
				enabled: e.enabled === !0,
				owner_id: e.owner_id || y.executorId,
				sync_interval: Number(e.sync_interval ?? 60)
			};
			try {
				await y.api.saveShop(t), K("店铺已保存。"), await Z(), V.value = null, B.value = {
					name: "",
					platform: "liandong",
					base_url: "https://wzyp.cn",
					token_env: "",
					enabled: !1,
					owner_id: y.executorId,
					sync_interval: 60
				};
			} catch (e) {
				K(e instanceof Error ? e.message : "店铺保存失败，请重试。");
			}
		}
		async function Q() {
			await new Promise((e) => requestAnimationFrame(e)), Xt.value?.querySelector("button,input,select")?.focus();
		}
		function $() {
			W.value || (A.value = !1, j.value = !1, zt.value = !1, Ut.value = !1, I.value = !1, U.value = null, G.value = "", Y++, X++, Zt.value?.focus?.({ preventScroll: !0 }), Zt.value = null);
		}
		function jn(e) {
			e.key === "Escape" && (A.value || j.value || zt.value || Ut.value || I.value) && (e.preventDefault(), $());
		}
		let Mn = (e) => ({
			sync: "同步店铺",
			list: "上架商品",
			sales_sync: "销售同步"
		})[e] || e || "销售任务", Nn = (e) => ({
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
		function Pn(e) {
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
		function Fn(e) {
			let t = e && typeof e == "object" ? e : {}, n = t.result_summary;
			return n && typeof n == "object" && !Array.isArray(n) && Array.isArray(n.items) ? n.items : Array.isArray(n) ? n : Array.isArray(t.items) ? t.items : [];
		}
		function In(e) {
			let t = e && typeof e == "object" ? e : {}, n = String(t.task_id || ""), r = t.run_id == null ? void 0 : String(t.run_id);
			(n || r) && y.openTask?.(n, r);
		}
		return n(() => q.shopId.value, (e) => {
			e != null && fn(e);
		}), n(() => q.query.value, () => {
			q.clearSelection(), q.page.value = 1;
		}), a(() => {
			document.addEventListener("keydown", jn), k.value && (q.setVisible(!0), Z());
		}), n(k, (e) => {
			e && !Rt.value && Z(), e || (dn++, Y++, X++);
		}), ee(() => document.removeEventListener("keydown", jn)), g({
			setVisible: mn,
			refresh: () => Promise.all([q.refresh(), Z()]),
			addAccounts: (e, t) => {
				L.value = e, R.value = t.join(","), I.value = !0, Q();
			},
			closeDialogs: $
		}), (e, n) => r((t(), S("section", se, [p("div", ce, [
			p("div", le, [p("div", ue, [(t(), S(d, null, i(Qt, ([e, t, n]) => p("button", {
				key: n,
				type: "button",
				role: "tab",
				"data-status": n,
				"aria-selected": u(q).status.value === e,
				class: x({ "is-active": u(q).status.value === e }),
				onClick: (t) => u(q).setStatus(e)
			}, [C(v(t), 1), p("span", null, v(u(q).counts.value[n]), 1)], 10, de)), 64))]), p("div", fe, [
				p("button", {
					type: "button",
					class: "ui-button ui-button--primary",
					"data-open-add": "",
					onClick: n[0] ||= (e) => {
						I.value = !0, Q();
					}
				}, "加入待售"),
				p("button", {
					type: "button",
					class: "ui-button",
					"data-open-management": "",
					onClick: n[1] ||= (e) => {
						j.value = !0, M.value = "shops", Q();
					}
				}, "店铺与来源"),
				p("button", {
					type: "button",
					class: "ui-button",
					"data-open-jobs": "",
					onClick: Sn
				}, "任务回执")
			])]),
			p("div", pe, [p("div", me, [
				p("span", he, v(u(q).total.value.toLocaleString()) + " 条", 1),
				r(p("input", {
					"onUpdate:modelValue": n[2] ||= (e) => u(q).query.value = e,
					class: "sales-search",
					type: "search",
					placeholder: "搜索邮箱、订单号或商品",
					"aria-label": "搜索销售条目",
					onKeyup: n[3] ||= l((e) => {
						u(q).page.value = 1, u(q).refresh();
					}, ["enter"])
				}, null, 544), [[_, u(q).query.value]]),
				r(p("select", {
					"onUpdate:modelValue": n[4] ||= (e) => u(q).sourceId.value = e,
					"aria-label": "账号来源",
					onChange: n[5] ||= (e) => {
						u(q).page.value = 1, u(q).clearSelection(), u(q).refresh();
					}
				}, [n[34] ||= p("option", { value: "" }, "全部来源", -1), (t(!0), S(d, null, i(w.value, (e) => (t(), S("option", {
					key: e.id,
					value: e.id
				}, v(e.name), 9, ge))), 128))], 544), [[c, u(q).sourceId.value]]),
				r(p("select", {
					"onUpdate:modelValue": n[6] ||= (e) => u(q).shopId.value = e,
					"aria-label": "店铺",
					onChange: n[7] ||= (e) => {
						u(q).page.value = 1, u(q).clearSelection(), u(q).refresh();
					}
				}, [n[35] ||= p("option", { value: null }, "全部店铺", -1), (t(!0), S(d, null, i(T.value, (e) => (t(), S("option", {
					key: e.id,
					value: e.id
				}, v(e.name), 9, _e))), 128))], 544), [[c, u(q).shopId.value]]),
				J.value ? (t(), S("div", ve, [
					p("span", ye, "已选 " + v(J.value) + " 项", 1),
					p("button", {
						type: "button",
						class: "ui-button",
						"data-open-listing": "",
						onClick: _n
					}, "选择商品上架"),
					p("button", {
						type: "button",
						class: "ui-button",
						"data-bulk-status": "listed",
						onClick: n[8] ||= (e) => u(q).changeStatus("listed")
					}, "标记已上架"),
					p("button", {
						type: "button",
						class: "ui-button",
						"data-bulk-status": "sold",
						onClick: n[9] ||= (e) => u(q).changeStatus("sold")
					}, "标记已售出"),
					p("button", {
						type: "button",
						class: "ui-button",
						"data-bulk-status": "for_sale",
						onClick: n[10] ||= (e) => u(q).changeStatus("for_sale")
					}, "撤销售出")
				])) : s("", !0)
			]), p("div", be, [p("button", {
				type: "button",
				class: "ui-button ui-refresh-button",
				"data-sales-refresh": "",
				disabled: u(q).loading.value,
				onClick: pn
			}, v(u(q).loading.value ? "刷新中…" : "刷新"), 9, xe), p("button", {
				type: "button",
				class: "ui-button",
				disabled: u(q).shopId.value == null,
				onClick: bn
			}, "立即同步", 8, Se)])]),
			O.value ? (t(), S("div", Ce, [p("span", null, v(O.value), 1), p("button", {
				type: "button",
				class: "ui-link",
				disabled: D.value,
				onClick: Z
			}, "重试", 8, we)])) : s("", !0),
			qt.value.length ? (t(), S("div", Te, [p("div", Ee, [n[36] ||= p("span", null, "部分条目状态更新失败（已保留勾选以便重试）：", -1), p("button", {
				type: "button",
				class: "ui-link",
				"data-dismiss-receipts": "",
				onClick: n[11] ||= (e) => qt.value = []
			}, "关闭")]), p("ul", De, [(t(!0), S(d, null, i(qt.value, (e) => (t(), S("li", { key: e.id }, [
				C("#" + v(e.id) + " · " + v(e.status), 1),
				e.error_code ? (t(), S(d, { key: 0 }, [C(" · " + v(e.error_code), 1)], 64)) : s("", !0),
				e.message ? (t(), S(d, { key: 1 }, [C("：" + v(e.message), 1)], 64)) : s("", !0)
			]))), 128))])])) : s("", !0),
			(t(!0), S(d, null, i(an.value, (e) => (t(), S("div", {
				key: e.id,
				class: "sales-sync-error",
				"data-shop-sync-error": e.id,
				role: "alert"
			}, [p("strong", null, v(e.name) + "：" + v(on(e)), 1), p("span", null, "上次成功同步：" + v(sn(e.last_synced_at)) + "；列表保留上次确认的数据。", 1)], 8, Oe))), 128)),
			p("div", ke, [p("table", Ae, [p("thead", null, [p("tr", null, [
				p("th", je, [p("input", {
					type: "checkbox",
					checked: un.value,
					indeterminate: J.value > 0 && !un.value,
					"aria-label": "选择当前页",
					onChange: hn
				}, null, 40, Me)]),
				n[37] ||= p("th", null, "账号与来源", -1),
				n[38] ||= p("th", null, "销售状态", -1),
				n[39] ||= p("th", null, "店铺 / 商品", -1),
				n[40] ||= p("th", null, "订单与金额", -1),
				n[41] ||= p("th", null, "同步与归档", -1),
				n[42] ||= p("th", null, "操作", -1)
			])]), p("tbody", null, [u(q).loading.value || u(q).error.value || !u(q).items.value.length ? (t(), f(ie, {
				key: 0,
				colspan: 7,
				loading: u(q).loading.value,
				error: u(q).error.value,
				title: "暂无销售条目",
				text: "可从账号列表批量加入待售，或调整筛选条件。",
				"retry-label": "重试",
				onRetry: u(q).refresh
			}, null, 8, [
				"loading",
				"error",
				"onRetry"
			])) : (t(!0), S(d, { key: 1 }, i(u(q).items.value, (e) => (t(), S("tr", {
				key: e.id,
				class: x({ "is-selected": u(q).selected.value.has(e.id) })
			}, [
				p("td", Ne, [p("input", {
					"data-item-check": e.id,
					type: "checkbox",
					checked: u(q).selected.value.has(e.id),
					"aria-label": `选择销售条目 ${e.id}`,
					onChange: (t) => gn(e.id, t)
				}, null, 40, Pe)]),
				p("td", null, [p("strong", null, v(e.email), 1), p("small", null, v(e.source_id) + " · 账号 #" + v(e.account_id) + " · " + v(e.plan || "套餐未记录"), 1)]),
				p("td", null, [p("span", { class: x(["ui-badge", `ui-badge--${cn(e.status)}`]) }, v($t(e.status)), 3), e.error_message ? (t(), S("small", Fe, v(e.error_message), 1)) : s("", !0)]),
				p("td", null, [p("strong", null, v(e.shop_name || "未上架"), 1), p("small", null, v(e.product_name || "尚未选择商品"), 1)]),
				p("td", null, [
					p("strong", null, v(nn(e)), 1),
					p("small", null, v(rn(e)), 1),
					e.order_ref ? (t(), S("small", Ie, v(e.order_ref), 1)) : s("", !0)
				]),
				p("td", null, [
					p("span", { class: x(["ui-badge", e.sync_status === "failed" ? "ui-badge--danger" : e.sync_status === "running" ? "ui-badge--active" : ""]) }, v(en(e)), 3),
					e.archive_pending ? (t(), S("small", Le, "归档待办")) : s("", !0),
					e.archived ? (t(), S("small", Re, "来源已归档")) : s("", !0)
				]),
				p("td", null, [p("button", {
					type: "button",
					class: "ui-link",
					onClick: (t) => Cn(e)
				}, "历史", 8, ze)])
			], 2))), 128))])])]),
			o(re, {
				page: u(q).page.value,
				size: u(q).pageSize.value,
				pages: u(q).pages.value,
				total: u(q).total.value,
				busy: u(q).loading.value,
				"page-sizes": [
					20,
					50,
					100
				],
				label: "销售条目分页",
				"onUpdate:page": u(q).setPage,
				"onUpdate:size": u(q).setSize
			}, null, 8, [
				"page",
				"size",
				"pages",
				"total",
				"busy",
				"onUpdate:page",
				"onUpdate:size"
			])
		]), A.value || I.value || j.value || zt.value || Ut.value ? (t(), S("div", {
			key: 0,
			ref_key: "dialog",
			ref: Xt,
			class: "sales-modal-backdrop",
			onClick: te($, ["self"])
		}, [A.value ? (t(), S("section", Be, [
			p("header", null, [p("div", null, [n[43] ||= p("h2", { id: "salesListingTitle" }, "选择店铺商品", -1), p("p", null, "将 " + v(J.value) + " 个销售条目提交为持久上架任务。", 1)]), p("button", {
				type: "button",
				class: "ui-button",
				onClick: $
			}, "关闭")]),
			p("div", Ve, [
				p("label", null, [n[45] ||= C("店铺", -1), r(p("select", {
					"onUpdate:modelValue": n[12] ||= (e) => P.value = e,
					onChange: n[13] ||= (e) => fn(P.value)
				}, [n[44] ||= p("option", { value: null }, "请选择", -1), (t(!0), S(d, null, i(T.value, (e) => (t(), S("option", {
					key: e.id,
					value: e.id
				}, v(e.name), 9, He))), 128))], 544), [[c, P.value]])]),
				ln.value ? (t(), S("p", Ue, v(ln.value), 1)) : s("", !0),
				p("label", null, [n[47] ||= C("商品", -1), r(p("select", { "onUpdate:modelValue": n[14] ||= (e) => F.value = e }, [n[46] ||= p("option", { value: null }, "请选择", -1), (t(!0), S(d, null, i(E.value, (e) => (t(), S("option", {
					key: e.id,
					value: e.id,
					disabled: e.status === "unavailable"
				}, v(e.name) + " · " + v(e.goods_key), 9, We))), 128))], 512), [[c, F.value]])])
			]),
			p("footer", null, [p("button", {
				type: "button",
				class: "ui-button",
				onClick: $
			}, "取消"), p("button", {
				type: "button",
				class: "ui-button ui-button--primary",
				"data-listing-submit": "",
				disabled: Jt.value,
				onClick: vn
			}, v(Jt.value ? "提交中…" : "提交上架"), 9, Ge)])
		])) : I.value ? (t(), S("section", Ke, [
			p("header", null, [n[48] ||= p("div", null, [p("h2", { id: "salesAddTitle" }, "加入待售"), p("p", null, "只读取所选来源的账号摘要，不显示密码、Token 或完整交付材料。")], -1), p("button", {
				type: "button",
				class: "ui-button",
				onClick: $
			}, "关闭")]),
			p("div", qe, [p("label", null, [n[49] ||= C("账号来源", -1), r(p("select", { "onUpdate:modelValue": n[15] ||= (e) => L.value = e }, [(t(!0), S(d, null, i(w.value, (e) => (t(), S("option", {
				key: e.id,
				value: e.id
			}, v(e.name), 9, Je))), 128))], 512), [[c, L.value]])]), p("label", null, [n[50] ||= C("账号 ID", -1), r(p("input", {
				"onUpdate:modelValue": n[16] ||= (e) => R.value = e,
				inputmode: "numeric",
				placeholder: "例如 1024,1025"
			}, null, 512), [[_, R.value]])])]),
			p("footer", null, [p("button", {
				type: "button",
				class: "ui-button",
				onClick: $
			}, "取消"), p("button", {
				type: "button",
				class: "ui-button ui-button--primary",
				disabled: Yt.value,
				onClick: yn
			}, v(Yt.value ? "加入中…" : "加入待售"), 9, Ye)])
		])) : j.value ? (t(), S("section", Xe, [
			p("header", null, [n[51] ||= p("div", null, [p("h2", { id: "salesManagementTitle" }, "店铺与来源"), p("p", null, "这里只保存环境变量名称，不保存或展示真实 Token、授权码和交付资料。")], -1), p("button", {
				type: "button",
				class: "ui-button",
				onClick: $
			}, "关闭")]),
			p("div", Ze, [p("button", {
				type: "button",
				class: x({ "is-active": M.value === "shops" }),
				onClick: n[17] ||= (e) => M.value = "shops"
			}, "店铺", 2), p("button", {
				type: "button",
				class: x({ "is-active": M.value === "sources" }),
				onClick: n[18] ||= (e) => M.value = "sources"
			}, "账号来源", 2)]),
			p("div", Qe, [M.value === "shops" ? (t(), S(d, { key: 0 }, [p("div", $e, [(t(!0), S(d, null, i(T.value, (e) => (t(), S("article", { key: e.id }, [
				p("strong", null, v(e.name), 1),
				p("span", null, v(e.platform) + " · " + v(e.enabled ? "已启用" : "未启用") + " · " + v(e.token_env || "未配置环境变量") + " · Token " + v(e.token_configured ? "已配置" : "缺失"), 1),
				e.error_code ? (t(), S("span", et, v(on(e)), 1)) : s("", !0),
				p("span", null, "上次成功同步：" + v(sn(e.last_synced_at)), 1),
				p("div", tt, [
					p("button", {
						type: "button",
						class: "ui-link",
						disabled: W.value,
						onClick: (t) => wn(e)
					}, "编辑", 8, nt),
					p("button", {
						type: "button",
						class: "ui-link",
						disabled: W.value,
						onClick: (t) => xn(e.id)
					}, "检查连接", 8, rt),
					p("button", {
						type: "button",
						class: "ui-link sales-delete-action",
						"data-delete-shop": e.id,
						disabled: W.value,
						onClick: (t) => En(e)
					}, "删除", 8, it)
				]),
				U.value?.id === e.id ? (t(), S("div", {
					key: 1,
					class: "sales-delete-confirm",
					role: "alertdialog",
					"aria-labelledby": `deleteShopTitle-${e.id}`
				}, [
					p("strong", { id: `deleteShopTitle-${e.id}` }, "删除店铺“" + v(e.name) + "”？", 9, ot),
					n[52] ||= p("p", null, "空店铺将直接删除；已有销售记录的店铺会移出列表并停止同步，历史记录继续保留。店铺平台上的商品和库存不会被删除。", -1),
					G.value ? (t(), S("p", st, v(G.value), 1)) : s("", !0),
					p("div", ct, [p("button", {
						type: "button",
						class: "ui-button",
						"data-cancel-delete-shop": "",
						disabled: W.value,
						onClick: n[19] ||= (e) => {
							U.value = null, G.value = "";
						}
					}, "取消", 8, lt), p("button", {
						type: "button",
						class: "ui-button sales-delete-action",
						"data-confirm-delete-shop": "",
						disabled: W.value,
						onClick: Dn
					}, v(W.value ? "删除中…" : "确认删除"), 9, ut)])
				], 8, at)) : s("", !0)
			]))), 128)), T.value.length ? s("", !0) : (t(), S("p", dt, "还没有店铺配置。"))]), p("div", ft, [
				p("label", null, [n[53] ||= C("店铺名称", -1), r(p("input", { "onUpdate:modelValue": n[20] ||= (e) => B.value.name = e }, null, 512), [[_, B.value.name]])]),
				p("label", null, [n[54] ||= C("Token 环境变量", -1), r(p("input", {
					"onUpdate:modelValue": n[21] ||= (e) => B.value.token_env = e,
					placeholder: "LIANDONG_TOKEN"
				}, null, 512), [[_, B.value.token_env]])]),
				p("label", null, [n[55] ||= C("基础地址", -1), r(p("input", { "onUpdate:modelValue": n[22] ||= (e) => B.value.base_url = e }, null, 512), [[_, B.value.base_url]])]),
				p("label", null, [n[56] ||= C("执行端", -1), r(p("input", { "onUpdate:modelValue": n[23] ||= (e) => B.value.owner_id = e }, null, 512), [[_, B.value.owner_id]])]),
				p("label", null, [n[57] ||= C("同步周期（秒）", -1), r(p("input", {
					"onUpdate:modelValue": n[24] ||= (e) => B.value.sync_interval = e,
					type: "number",
					min: "1",
					step: "1"
				}, null, 512), [[
					_,
					B.value.sync_interval,
					void 0,
					{ number: !0 }
				]])]),
				p("label", pt, [r(p("input", {
					"onUpdate:modelValue": n[25] ||= (e) => B.value.enabled = e,
					type: "checkbox"
				}, null, 512), [[m, B.value.enabled]]), n[58] ||= C("启用店铺", -1)]),
				p("button", {
					type: "button",
					class: "ui-button ui-button--primary",
					disabled: W.value,
					onClick: An
				}, v(V.value ? "保存修改" : "保存店铺"), 9, mt),
				V.value ? (t(), S("button", {
					key: 0,
					type: "button",
					class: "ui-link",
					onClick: Tn
				}, "新建店铺")) : s("", !0)
			])], 64)) : (t(), S(d, { key: 1 }, [p("div", ht, [(t(!0), S(d, null, i(w.value, (e) => (t(), S("article", { key: e.id }, [
				p("strong", null, v(e.name), 1),
				p("span", null, v(e.id) + " · " + v(e.kind === "remote" ? "远端" : "本地") + " · " + v(e.enabled ? "已启用" : "未启用") + " · Auth " + v(e.auth_configured ? "已配置" : "缺失"), 1),
				p("button", {
					type: "button",
					class: "ui-link",
					onClick: (t) => On(e)
				}, "编辑", 8, gt)
			]))), 128))]), p("div", _t, [
				p("label", null, [n[59] ||= C("来源 ID", -1), r(p("input", {
					"onUpdate:modelValue": n[26] ||= (e) => z.value.id = e,
					placeholder: "oracle",
					disabled: !!H.value
				}, null, 8, vt), [[_, z.value.id]])]),
				p("label", null, [n[60] ||= C("来源名称", -1), r(p("input", { "onUpdate:modelValue": n[27] ||= (e) => z.value.name = e }, null, 512), [[_, z.value.name]])]),
				p("label", null, [n[61] ||= C("基础地址", -1), r(p("input", { "onUpdate:modelValue": n[28] ||= (e) => z.value.base_url = e }, null, 512), [[_, z.value.base_url]])]),
				p("label", null, [n[62] ||= C("Auth 环境变量", -1), r(p("input", {
					"onUpdate:modelValue": n[29] ||= (e) => z.value.auth_env = e,
					placeholder: "ORACLE_SALES_AUTH"
				}, null, 512), [[_, z.value.auth_env]])]),
				p("label", null, [n[64] ||= C("来源类型", -1), r(p("select", { "onUpdate:modelValue": n[30] ||= (e) => z.value.kind = e }, [...n[63] ||= [p("option", { value: "local" }, "本地", -1), p("option", { value: "remote" }, "远端", -1)]], 512), [[c, z.value.kind]])]),
				p("label", yt, [r(p("input", {
					"onUpdate:modelValue": n[31] ||= (e) => z.value.enabled = e,
					type: "checkbox"
				}, null, 512), [[m, z.value.enabled]]), n[65] ||= C("启用来源", -1)]),
				p("button", {
					type: "button",
					class: "ui-button ui-button--primary",
					onClick: kn
				}, v(H.value ? "保存修改" : "保存来源"), 1),
				H.value ? (t(), S("button", {
					key: 0,
					type: "button",
					class: "ui-link",
					onClick: n[32] ||= (e) => {
						H.value = null, z.value = {
							id: "",
							name: "",
							kind: "remote",
							base_url: "",
							auth_env: "",
							enabled: !0
						};
					}
				}, "新建来源")) : s("", !0)
			])], 64))])
		])) : zt.value ? (t(), S("section", bt, [p("header", null, [
			n[66] ||= p("div", null, [p("h2", { id: "salesJobsTitle" }, "任务回执"), p("p", null, "销售同步与上架任务按逐项结果展示，未知结果仍可重试。")], -1),
			p("button", {
				type: "button",
				class: "ui-button",
				disabled: Vt.value,
				onClick: Sn
			}, "刷新回执", 8, xt),
			p("button", {
				type: "button",
				class: "ui-button",
				onClick: $
			}, "关闭")
		]), p("div", St, [Vt.value ? (t(), S("p", Ct, "正在读取任务回执…")) : Ht.value ? (t(), S("p", wt, [C(v(Ht.value) + " ", 1), p("button", {
			type: "button",
			class: "ui-link",
			onClick: Sn
		}, "重试")])) : Bt.value.length ? s("", !0) : (t(), S("p", Tt, "暂无销售任务。")), (t(!0), S(d, null, i(Bt.value, (e) => (t(), S("article", { key: String(e.id) }, [
			p("strong", null, v(Mn(e.action)) + " · " + v(Nn(e.status)), 1),
			p("span", null, [C("任务 " + v(e.task_id || e.id), 1), e.error_code ? (t(), S(d, { key: 0 }, [C(" · " + v(e.error_code), 1)], 64)) : s("", !0)]),
			e.error_message ? (t(), S("small", Et, v(e.error_message), 1)) : s("", !0),
			e.result_summary ? (t(), S("pre", Dt, v(Pn(e.result_summary)), 1)) : s("", !0),
			Fn(e).length ? (t(), S("ul", Ot, [(t(!0), S(d, null, i(Fn(e), (n, r) => (t(), S("li", { key: `${String(e.id)}-${r}` }, [C("#" + v(n.id ?? "—") + " · " + v(Nn(String(n.status || ""))) + " · " + v(n.error_code || "完成"), 1), n.message ? (t(), S(d, { key: 0 }, [C("：" + v(n.message), 1)], 64)) : s("", !0)]))), 128))])) : s("", !0),
			e.task_id || e.run_id ? (t(), S("button", {
				key: 3,
				type: "button",
				class: "ui-link",
				onClick: (t) => In(e)
			}, "查看任务详情", 8, kt)) : s("", !0)
		]))), 128))])])) : (t(), S("section", At, [p("header", null, [p("div", null, [n[67] ||= p("h2", { id: "salesEventsTitle" }, "条目历史", -1), p("p", null, v(N.value?.email) + " · 销售条目 #" + v(N.value?.id), 1)]), p("button", {
			type: "button",
			class: "ui-button",
			onClick: $
		}, "关闭")]), p("div", jt, [Gt.value ? (t(), S("p", Mt, "正在读取条目历史…")) : Kt.value ? (t(), S("p", Nt, [C(v(Kt.value) + " ", 1), p("button", {
			type: "button",
			class: "ui-link",
			onClick: n[33] ||= (e) => N.value && Cn(N.value)
		}, "重试")])) : Wt.value.length ? s("", !0) : (t(), S("p", Pt, "暂无变更记录。")), (t(!0), S(d, null, i(Wt.value, (e) => (t(), S("article", { key: e.id }, [
			p("div", Ft, [p("strong", null, v(e.event), 1), p("time", null, v(sn(e.created_at)), 1)]),
			e.changes && Object.keys(e.changes).length ? (t(), S("dl", It, [(t(!0), S(d, null, i(e.changes, (e, n) => (t(), S("div", { key: String(n) }, [p("dt", null, v(n), 1), p("dd", null, v(typeof e == "object" && e ? JSON.stringify(e) : String(e ?? "—")), 1)]))), 128))])) : s("", !0),
			e.changes && Object.keys(e.changes).length ? (t(), S("details", Lt, [n[68] ||= p("summary", null, "原始变更数据", -1), p("pre", null, v(JSON.stringify(e.changes, null, 2)), 1)])) : s("", !0)
		]))), 128))])]))], 512)) : s("", !0)], 512)), [[ne, k.value]]);
	}
});
// src/api/sales.ts
function T(e) {
	if (!e || typeof e != "object" || Array.isArray(e)) throw Error("销售接口返回格式无效");
	return e;
}
function E(e, t) {
	let n = T(e);
	if (n.ok !== !0) throw Error(typeof n.error == "string" ? n.error : "销售接口返回失败");
	if (t && !Array.isArray(n[t])) throw Error("销售接口返回格式无效");
	return n;
}
function D(e) {
	return {
		method: "POST",
		headers: { "Content-Type": "application/json" },
		body: JSON.stringify(e)
	};
}
function O(e = ae) {
	return {
		async list(t) {
			return E(await e(`/api/sales/items?${new URLSearchParams(Object.entries(t).filter(([, e]) => e != null && e !== "").map(([e, t]) => [e, String(t)]))}`));
		},
		async sources() {
			return E(await e("/api/sales/sources"), "sources");
		},
		async shops() {
			return E(await e("/api/sales/shops"), "shops");
		},
		async products(t) {
			return E(await e(`/api/sales/shops/${encodeURIComponent(t)}/products`), "products");
		},
		async addItems(t) {
			return E(await e("/api/sales/items/add", D(t)), "items");
		},
		async changeStatus(t) {
			return E(await e("/api/sales/items/status", D(t)), "items");
		},
		async listItems(t) {
			return E(await e("/api/sales/list", D(t)));
		},
		async checkShop(t) {
			return E(await e(`/api/sales/shops/${encodeURIComponent(t)}/check`, D({})));
		},
		async syncShop(t, n) {
			return E(await e(`/api/sales/shops/${encodeURIComponent(t)}/sync`, D(n ? { request_key: n } : {})));
		},
		async jobs() {
			return E(await e("/api/sales/jobs"), "jobs");
		},
		async events(t) {
			return E(await e(`/api/sales/items/${encodeURIComponent(t)}/events`), "events");
		},
		async saveSource(t) {
			return E(await e("/api/sales/sources", D(t)));
		},
		async saveShop(t) {
			return E(await e("/api/sales/shops", D(t)));
		},
		async deleteShop(t) {
			return E(await e(`/api/sales/shops/${encodeURIComponent(t)}`, { method: "DELETE" }));
		}
	};
}
// src/sales.ts
function Rt(e, t = {}) {
	let n = g(w, {
		api: t.api || O(),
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
export { Rt as mountSales };
