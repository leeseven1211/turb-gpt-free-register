import { C as e, F as t, H as n, K as r, L as i, M as a, S as o, _ as s, a as c, c as l, d as u, et as d, ft as f, g as p, h as m, i as h, j as ee, l as te, lt as g, m as _, n as ne, nt as v, o as y, s as re, st as b, v as x, x as S } from "./_plugin-vue_export-helper-BSZsFlS8.js";
import { t as ie } from "./ListPagination-DkDYBtdx.js";
import { t as ae } from "./TableState-DIqc-308.js";
import { r as oe } from "./client-B5R_MNgP.js";
// src/features/sales/useSalesList.ts
function se(e, t = () => {}, n = () => {}) {
	let r = v([]), i = d(0), a = d(1), o = d(20), s = d(""), c = d(null), l = d(""), u = d(""), f = d({
		all: 0,
		for_sale: 0,
		listed: 0,
		sold: 0
	}), p = d(/* @__PURE__ */ new Set()), m = d(!1), h = d(""), ee = d(!1), te = _(() => Math.max(1, Math.ceil(i.value / o.value))), g = 0;
	function ne() {
		p.value = /* @__PURE__ */ new Set();
	}
	async function y() {
		if (!ee.value) return;
		let t = ++g;
		m.value = !0, h.value = "";
		try {
			let n = {
				page: a.value,
				page_size: o.value,
				status: s.value,
				shop_id: c.value,
				source_id: l.value,
				q: u.value
			}, d = await e.list(n);
			if (t !== g) return;
			r.value = d.items, i.value = d.total, f.value = d.counts;
		} catch (e) {
			if (t !== g) return;
			h.value = e instanceof Error ? e.message : "销售列表加载失败，请稍后重试。";
		} finally {
			t === g && (m.value = !1);
		}
	}
	function re(e) {
		s.value !== e && (s.value = e, a.value = 1, ne(), y());
	}
	function b(e, t) {
		let n = new Set(p.value);
		(t === void 0 ? n.has(e) : !t) ? n.delete(e) : n.add(e), p.value = n;
	}
	function x(e) {
		let t = new Set(p.value);
		r.value.forEach((n) => e ? t.add(n.id) : t.delete(n.id)), p.value = t;
	}
	async function S(r) {
		let i = [...p.value];
		if (!i.length) t("请先选择销售条目");
		else try {
			let a = await e.changeStatus({
				item_ids: i,
				status: r
			}), o = new Set(a.items.filter((e) => e.status === "failed" || e.error_code).map((e) => e.id));
			p.value = new Set(i.filter((e) => o.has(e))), n(a.items), a.failed_count ? t(`已完成 ${a.success_count} 项，失败 ${a.failed_count} 项`) : t(`已更新 ${a.success_count} 项`), await y();
		} catch (e) {
			t(e instanceof Error ? e.message : "批量修改状态失败，请稍后重试。");
		}
	}
	function ie(e) {
		let t = Math.min(te.value, Math.max(1, e));
		t !== a.value && (a.value = t, y());
	}
	function ae(e) {
		e !== o.value && (o.value = e, a.value = 1, y());
	}
	function oe(e) {
		ee.value = e, e ? y() : (g++, m.value = !1);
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
		counts: f,
		pages: te,
		selected: p,
		loading: m,
		error: h,
		visible: ee,
		refresh: y,
		setVisible: oe,
		setStatus: re,
		toggle: b,
		togglePage: x,
		clearSelection: ne,
		changeStatus: S,
		setPage: ie,
		setSize: ae
	};
}
// src/features/sales/SalesPage.vue?vue&type=script&setup=true&lang.ts
var ce = {
	class: "sales-page",
	"aria-label": "贩卖区"
}, le = { class: "ui-list sales-workspace" }, ue = { class: "sales-head" }, de = { class: "sales-head-actions" }, fe = {
	class: "sales-tabs",
	role: "tablist",
	"aria-label": "销售状态"
}, pe = [
	"data-status",
	"aria-selected",
	"onClick"
], me = { class: "ui-list-toolbar sales-toolbar" }, he = { class: "ui-list-toolbar__main" }, ge = { class: "ui-list-count" }, _e = {
	key: 0,
	class: "sales-selection",
	role: "status"
}, ve = ["value"], ye = ["value"], be = { class: "ui-list-toolbar__actions" }, xe = ["disabled"], Se = ["disabled"], Ce = ["disabled"], we = ["disabled"], Te = ["disabled"], Ee = ["disabled"], De = {
	key: 0,
	class: "ui-list-feedback is-error sales-meta-error",
	"data-sales-meta-error": "",
	role: "alert"
}, Oe = ["disabled"], ke = {
	key: 1,
	class: "ui-list-feedback is-error sales-receipt-banner",
	"data-sales-batch-receipts": "",
	role: "alert"
}, Ae = { class: "sales-receipt-head" }, je = { class: "sales-receipt-list" }, Me = ["data-shop-sync-error"], Ne = {
	key: 2,
	class: "sales-loading",
	"aria-live": "polite"
}, Pe = { class: "ui-table-scroll" }, Fe = { class: "ui-table ui-table--sticky-end sales-table" }, Ie = { class: "ui-col-check" }, Le = ["checked", "indeterminate"], Re = { class: "ui-col-check" }, ze = [
	"data-item-check",
	"checked",
	"aria-label",
	"onChange"
], Be = {
	key: 0,
	class: "sales-error"
}, Ve = { key: 0 }, He = {
	key: 0,
	class: "sales-warning"
}, Ue = {
	key: 1,
	class: "sales-muted"
}, We = ["onClick"], Ge = {
	key: 0,
	class: "sales-dialog",
	role: "dialog",
	"aria-modal": "true",
	"aria-labelledby": "salesListingTitle"
}, Ke = { class: "sales-dialog-body" }, qe = ["value"], Je = {
	key: 0,
	class: "sales-notice sales-notice--warning"
}, Ye = ["value", "disabled"], Xe = ["disabled"], Ze = {
	key: 1,
	class: "sales-dialog",
	role: "dialog",
	"aria-modal": "true",
	"aria-labelledby": "salesAddTitle"
}, Qe = { class: "sales-dialog-body" }, $e = ["value"], et = ["disabled"], tt = {
	key: 2,
	class: "sales-dialog sales-dialog--wide",
	role: "dialog",
	"aria-modal": "true",
	"aria-labelledby": "salesManagementTitle"
}, nt = { class: "sales-management-tabs" }, rt = { class: "sales-dialog-body sales-management" }, it = { class: "sales-config-list" }, at = {
	key: 0,
	class: "sales-error"
}, ot = { class: "sales-config-actions" }, st = ["disabled", "onClick"], ct = ["disabled", "onClick"], lt = [
	"data-delete-shop",
	"disabled",
	"onClick"
], ut = ["aria-labelledby"], dt = ["id"], ft = {
	key: 0,
	class: "sales-error",
	role: "alert"
}, pt = { class: "sales-config-actions" }, mt = ["disabled"], ht = ["disabled"], gt = {
	key: 0,
	class: "sales-empty"
}, _t = { class: "sales-form-grid" }, vt = { class: "sales-check" }, yt = ["disabled"], bt = { class: "sales-config-list" }, xt = ["onClick"], St = { class: "sales-form-grid" }, Ct = ["disabled"], wt = { class: "sales-check" }, Tt = {
	key: 3,
	class: "sales-dialog sales-dialog--wide",
	role: "dialog",
	"aria-modal": "true",
	"aria-labelledby": "salesJobsTitle"
}, Et = ["disabled"], Dt = { class: "sales-dialog-body sales-jobs" }, Ot = {
	key: 0,
	class: "sales-empty"
}, kt = {
	key: 1,
	class: "sales-notice sales-notice--warning",
	role: "alert"
}, At = {
	key: 2,
	class: "sales-empty"
}, jt = { key: 0 }, Mt = { key: 1 }, Nt = { key: 2 }, Pt = ["onClick"], Ft = {
	key: 4,
	class: "sales-dialog sales-dialog--wide",
	role: "dialog",
	"aria-modal": "true",
	"aria-labelledby": "salesEventsTitle"
}, It = { class: "sales-dialog-body sales-events" }, Lt = {
	key: 0,
	class: "sales-empty"
}, Rt = {
	key: 1,
	class: "sales-notice sales-notice--warning",
	role: "alert"
}, zt = {
	key: 2,
	class: "sales-empty"
}, C = /* @__PURE__ */ e({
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
	setup(e, { expose: ne }) {
		let v = e, oe = v.notify || ((e) => {}), C = d([]), w = d([]), T = d([]), E = d(!1), D = d(""), Bt = d(!1), O = d(v.initialVisible), k = d(!1), A = d(!1), j = d("shops"), M = d(!1), Vt = d([]), Ht = d(!1), Ut = d(""), Wt = d(!1), Gt = d([]), Kt = d(null), qt = d(!1), Jt = d(""), Yt = d([]), N = d(null), P = d(null), Xt = d(!1), F = d(!1), I = d("local"), L = d(""), Zt = d(!1), R = d({
			id: "",
			name: "",
			kind: "remote",
			base_url: "",
			auth_env: "",
			enabled: !0
		}), z = d({
			name: "",
			platform: "liandong",
			base_url: "https://wzyp.cn",
			token_env: "",
			enabled: !1,
			owner_id: v.executorId,
			sync_interval: 60
		}), B = d(null), V = d(null), H = d(null), U = d(!1), W = d(""), Qt = d(null), G = d(null), $t = [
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
		], en = (e) => ({
			for_sale: "待售",
			listed: "已上架",
			sold: "已售出"
		})[e] || e || "全部", tn = (e) => e.sync_status === "idle" ? e.listed_at ? "已同步" : e.status === "for_sale" ? "未上架" : "手工标记" : {
			pending: "等待上架",
			running: "同步中",
			success: "已同步",
			failed: "同步失败",
			paused: "已暂停",
			unknown: "待确认"
		}[e.sync_status] || "待确认", nn = (e, t) => e == null ? "—" : `${e.toFixed(2)} ${t}`, rn = (e) => nn(e.order_amount ?? (e.order_ref ? null : e.price ?? (e.status === "sold" ? null : e.product_price)), e.currency), an = (e) => e.order_amount == null ? e.order_ref ? "订单金额待补全" : e.price == null ? e.status === "sold" ? "售出金额未记录" : e.product_price == null ? "尚未产生订单" : "商品价 · 尚未售出" : "标记价格" : "订单实付", on = _(() => w.value.filter((e) => e.error_code && (q.shopId.value == null || q.shopId.value === e.id))), sn = (e) => e.error_code === "shop_auth_invalid" ? "商户授权已失效，请更新 Token 后检查连接，再重新同步。" : e.error_message || `同步失败（${e.error_code}）`, cn = (e) => e ? new Date(e).toLocaleString("zh-CN", { hour12: !1 }) : "尚未成功同步", ln = (e) => e === "sold" ? "success" : e === "listed" ? "active" : "neutral";
		_(() => q.items.value.filter((e) => q.selected.value.has(e.id)));
		let un = _(() => {
			let e = w.value.find((e) => e.id === N.value);
			return e && e.owner_id !== v.executorId ? `当前执行端为 ${v.executorId}，店铺绑定 ${e.owner_id}；提交后由后端校验执行端权限。` : "";
		});
		function K(e) {
			oe(e);
		}
		let q = se(v.api, (e) => K(e), (e) => {
			Yt.value = e.filter((e) => e.status === "failed" || !!e.error_code);
		}), J = _(() => q.selected.value.size), dn = _(() => q.items.value.length > 0 && q.items.value.every((e) => q.selected.value.has(e.id))), fn = 0, Y = 0, X = 0;
		async function Z() {
			let e = ++fn;
			E.value = !0, D.value = "";
			try {
				let [t, n] = await Promise.all([v.api.sources(), v.api.shops()]);
				if (e !== fn || !O.value) return;
				C.value = t.sources, w.value = n.shops, !I.value && C.value[0] && (I.value = C.value[0].id), Bt.value = !0;
			} catch (t) {
				e === fn && O.value && (D.value = t instanceof Error ? t.message : "销售配置加载失败，请重试。");
			} finally {
				e === fn && (E.value = !1);
			}
		}
		async function pn(e) {
			if (T.value = [], P.value = null, e != null) try {
				T.value = (await v.api.products(e)).products;
			} catch (e) {
				K(e instanceof Error ? e.message : "商品加载失败，请重试。");
			}
		}
		async function mn() {
			await Promise.all([Z(), q.refresh()]);
		}
		function hn(e) {
			O.value = e, q.setVisible(e);
		}
		function gn(e) {
			q.togglePage(e.target.checked);
		}
		function _n(e, t) {
			q.toggle(e, t.target.checked);
		}
		function vn() {
			J.value ? (G.value = document.activeElement, k.value = !0, N.value = w.value.find((e) => e.enabled)?.id || w.value[0]?.id || null, N.value != null && pn(N.value), Q()) : K("请先选择待售条目。");
		}
		async function yn() {
			if (N.value == null || P.value == null) K("请选择店铺和商品。");
			else {
				Xt.value = !0;
				try {
					let e = await v.api.listItems({
						shop_id: N.value,
						product_id: P.value,
						item_ids: [...q.selected.value],
						request_key: globalThis.crypto?.randomUUID?.() || `sales-${Date.now()}`
					});
					q.clearSelection(), k.value = !1, K(`上架任务已受理：${e.task_id}`), await q.refresh();
				} catch (e) {
					K(e instanceof Error ? e.message : "上架任务提交失败，请重试。");
				} finally {
					Xt.value = !1;
				}
			}
		}
		async function bn() {
			let e = L.value.split(/[,\s，]+/).map((e) => Number(e)).filter((e) => Number.isSafeInteger(e) && e > 0);
			if (!I.value || !e.length) K("请输入账号 ID，并选择账号来源。");
			else {
				Zt.value = !0;
				try {
					let t = await v.api.addItems({
						source_id: I.value,
						account_ids: [...new Set(e)]
					});
					F.value = !1, L.value = "", K(t.failed_count ? `已加入 ${t.success_count} 个，失败 ${t.failed_count} 个` : `已加入 ${t.success_count} 个`), await q.refresh();
				} catch (e) {
					K(e instanceof Error ? e.message : "加入待售失败，请重试。");
				} finally {
					Zt.value = !1;
				}
			}
		}
		async function xn() {
			if (q.shopId.value == null) K("请先选择店铺。");
			else try {
				K(`同步任务已受理：${(await v.api.syncShop(q.shopId.value, globalThis.crypto?.randomUUID?.() || `sync-${Date.now()}`)).task_id}`), await Z(), await q.refresh();
			} catch (e) {
				K(e instanceof Error ? e.message : "同步任务提交失败，请重试。");
			}
		}
		async function Sn(e) {
			try {
				K(`连接成功，已读取 ${(await v.api.checkShop(e)).product_count} 个商品。`), await Z();
			} catch (e) {
				K(e instanceof Error ? e.message : "店铺连接检查失败，请重试。");
			}
		}
		async function Cn() {
			G.value = document.activeElement, M.value = !0, Vt.value = [], Ut.value = "", Ht.value = !0;
			let e = ++Y;
			try {
				let t = await v.api.jobs();
				e === Y && (Vt.value = t.jobs);
			} catch (t) {
				e === Y && (Ut.value = t instanceof Error ? t.message : "任务回执加载失败，请重试。");
			} finally {
				e === Y && (Ht.value = !1);
			}
			Q();
		}
		async function wn(e) {
			G.value = document.activeElement, Kt.value = e, Wt.value = !0, Gt.value = [], Jt.value = "", qt.value = !0;
			let t = ++X;
			try {
				let n = await v.api.events(e.id);
				t === X && (Gt.value = n.events);
			} catch (e) {
				t === X && (Jt.value = e instanceof Error ? e.message : "历史记录加载失败，请重试。");
			} finally {
				t === X && (qt.value = !1);
			}
			Q();
		}
		function Tn(e) {
			B.value = e.id, z.value = { ...e };
		}
		function En() {
			B.value = null, z.value = {
				name: "",
				platform: "liandong",
				base_url: "https://wzyp.cn",
				token_env: "",
				enabled: !1,
				owner_id: v.executorId,
				sync_interval: 60
			};
		}
		function Dn(e) {
			H.value = e, W.value = "";
		}
		async function On() {
			let e = H.value;
			if (e && !U.value) {
				U.value = !0, W.value = "";
				try {
					let t = await v.api.deleteShop(e.id);
					B.value === e.id && En(), N.value === e.id && (N.value = null, T.value = [], P.value = null), q.shopId.value === e.id && (q.shopId.value = null, q.page.value = 1, q.clearSelection()), H.value = null, K(t.archived ? "店铺已移除，销售历史已保留。" : "店铺已删除。"), await Promise.all([Z(), q.refresh()]);
				} catch (e) {
					W.value = e instanceof Error ? e.message : "店铺删除失败，请重试。";
				} finally {
					U.value = !1;
				}
			}
		}
		function kn(e) {
			V.value = e.id, R.value = { ...e };
		}
		async function An() {
			if (!R.value.id || !R.value.name) {
				K("请填写来源 ID 和名称。");
				return;
			}
			let e = R.value, t = {
				id: V.value || e.id,
				name: e.name,
				kind: e.kind,
				base_url: e.base_url || "",
				auth_env: e.auth_env || "",
				enabled: e.enabled !== !1
			};
			try {
				await v.api.saveSource(t), K("来源已保存。"), await Z(), V.value = null, R.value = {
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
		async function jn() {
			if (!z.value.name) {
				K("请填写店铺名称。");
				return;
			}
			let e = z.value, t = {
				id: B.value || e.id,
				name: e.name,
				platform: e.platform || "liandong",
				base_url: e.base_url || "https://wzyp.cn",
				token_env: e.token_env || "",
				enabled: e.enabled === !0,
				owner_id: e.owner_id || v.executorId,
				sync_interval: Number(e.sync_interval ?? 60)
			};
			try {
				await v.api.saveShop(t), K("店铺已保存。"), await Z(), B.value = null, z.value = {
					name: "",
					platform: "liandong",
					base_url: "https://wzyp.cn",
					token_env: "",
					enabled: !1,
					owner_id: v.executorId,
					sync_interval: 60
				};
			} catch (e) {
				K(e instanceof Error ? e.message : "店铺保存失败，请重试。");
			}
		}
		async function Q() {
			await new Promise((e) => requestAnimationFrame(e)), Qt.value?.querySelector("button,input,select")?.focus();
		}
		function $() {
			U.value || (k.value = !1, A.value = !1, M.value = !1, Wt.value = !1, F.value = !1, H.value = null, W.value = "", Y++, X++, G.value?.focus?.({ preventScroll: !0 }), G.value = null);
		}
		function Mn(e) {
			e.key === "Escape" && (k.value || A.value || M.value || Wt.value || F.value) && (e.preventDefault(), $());
		}
		let Nn = (e) => ({
			sync: "同步店铺",
			list: "上架商品",
			sales_sync: "销售同步"
		})[e] || e || "销售任务", Pn = (e) => ({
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
		function Fn(e) {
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
		function In(e) {
			let t = e && typeof e == "object" ? e : {}, n = t.result_summary;
			return n && typeof n == "object" && !Array.isArray(n) && Array.isArray(n.items) ? n.items : Array.isArray(n) ? n : Array.isArray(t.items) ? t.items : [];
		}
		function Ln(e) {
			let t = e && typeof e == "object" ? e : {}, n = String(t.task_id || ""), r = t.run_id == null ? void 0 : String(t.run_id);
			(n || r) && v.openTask?.(n, r);
		}
		return n(() => q.shopId.value, (e) => {
			e != null && pn(e);
		}), n(() => q.query.value, () => {
			q.clearSelection(), q.page.value = 1;
		}), a(() => {
			document.addEventListener("keydown", Mn), O.value && (q.setVisible(!0), Z());
		}), n(O, (e) => {
			e && !Bt.value && Z(), e || (fn++, Y++, X++);
		}), ee(() => document.removeEventListener("keydown", Mn)), ne({
			setVisible: hn,
			refresh: () => Promise.all([q.refresh(), Z()]),
			addAccounts: (e, t) => {
				I.value = e, L.value = t.join(","), F.value = !0, Q();
			},
			closeDialogs: $
		}), (e, n) => r((t(), x("section", ce, [m("div", le, [
			m("header", ue, [n[34] ||= m("div", null, [m("h1", null, "贩卖区"), m("p", null, "管理账号销售条目、店铺商品和同步回执")], -1), m("div", de, [
				m("button", {
					type: "button",
					class: "ui-button",
					"data-open-add": "",
					onClick: n[0] ||= (e) => {
						F.value = !0, Q();
					}
				}, "加入待售"),
				m("button", {
					type: "button",
					class: "ui-button",
					"data-open-management": "",
					onClick: n[1] ||= (e) => {
						A.value = !0, j.value = "shops", Q();
					}
				}, "店铺与来源"),
				m("button", {
					type: "button",
					class: "ui-button",
					"data-open-jobs": "",
					onClick: Cn
				}, "任务回执")
			])]),
			m("div", fe, [(t(), x(u, null, i($t, ([e, t, n]) => m("button", {
				key: n,
				type: "button",
				role: "tab",
				"data-status": n,
				"aria-selected": b(q).status.value === e,
				class: g({ "is-active": b(q).status.value === e }),
				onClick: (t) => b(q).setStatus(e)
			}, [S(f(t), 1), m("span", null, f(b(q).counts.value[n]), 1)], 10, pe)), 64))]),
			m("div", me, [m("div", he, [
				m("span", ge, f(b(q).total.value.toLocaleString()) + " 条", 1),
				J.value ? (t(), x("span", _e, "已选 " + f(J.value) + " 项", 1)) : s("", !0),
				r(m("input", {
					"onUpdate:modelValue": n[2] ||= (e) => b(q).query.value = e,
					class: "sales-search",
					type: "search",
					placeholder: "搜索邮箱、订单号或商品",
					"aria-label": "搜索销售条目",
					onKeyup: n[3] ||= l((e) => {
						b(q).page.value = 1, b(q).refresh();
					}, ["enter"])
				}, null, 544), [[y, b(q).query.value]]),
				r(m("select", {
					"onUpdate:modelValue": n[4] ||= (e) => b(q).sourceId.value = e,
					"aria-label": "账号来源",
					onChange: n[5] ||= (e) => {
						b(q).page.value = 1, b(q).clearSelection(), b(q).refresh();
					}
				}, [n[35] ||= m("option", { value: "" }, "全部来源", -1), (t(!0), x(u, null, i(C.value, (e) => (t(), x("option", {
					key: e.id,
					value: e.id
				}, f(e.name), 9, ve))), 128))], 544), [[c, b(q).sourceId.value]]),
				r(m("select", {
					"onUpdate:modelValue": n[6] ||= (e) => b(q).shopId.value = e,
					"aria-label": "店铺",
					onChange: n[7] ||= (e) => {
						b(q).page.value = 1, b(q).clearSelection(), b(q).refresh();
					}
				}, [n[36] ||= m("option", { value: null }, "全部店铺", -1), (t(!0), x(u, null, i(w.value, (e) => (t(), x("option", {
					key: e.id,
					value: e.id
				}, f(e.name), 9, ye))), 128))], 544), [[c, b(q).shopId.value]])
			]), m("div", be, [
				m("button", {
					type: "button",
					class: "ui-button",
					disabled: !J.value,
					"data-open-listing": "",
					onClick: vn
				}, "选择商品上架", 8, xe),
				m("button", {
					type: "button",
					class: "ui-button",
					disabled: !J.value,
					"data-bulk-status": "listed",
					onClick: n[8] ||= (e) => b(q).changeStatus("listed")
				}, "标记已上架", 8, Se),
				m("button", {
					type: "button",
					class: "ui-button",
					disabled: !J.value,
					"data-bulk-status": "sold",
					onClick: n[9] ||= (e) => b(q).changeStatus("sold")
				}, "标记已售出", 8, Ce),
				m("button", {
					type: "button",
					class: "ui-button",
					disabled: !J.value,
					"data-bulk-status": "for_sale",
					onClick: n[10] ||= (e) => b(q).changeStatus("for_sale")
				}, "撤销售出", 8, we),
				m("button", {
					type: "button",
					class: "ui-button",
					disabled: b(q).loading.value,
					onClick: mn
				}, "刷新", 8, Te),
				m("button", {
					type: "button",
					class: "ui-button",
					disabled: b(q).shopId.value == null,
					onClick: xn
				}, "立即同步", 8, Ee)
			])]),
			D.value ? (t(), x("div", De, [m("span", null, f(D.value), 1), m("button", {
				type: "button",
				class: "ui-link",
				disabled: E.value,
				onClick: Z
			}, "重试", 8, Oe)])) : s("", !0),
			Yt.value.length ? (t(), x("div", ke, [m("div", Ae, [n[37] ||= m("span", null, "部分条目状态更新失败（已保留勾选以便重试）：", -1), m("button", {
				type: "button",
				class: "ui-link",
				"data-dismiss-receipts": "",
				onClick: n[11] ||= (e) => Yt.value = []
			}, "关闭")]), m("ul", je, [(t(!0), x(u, null, i(Yt.value, (e) => (t(), x("li", { key: e.id }, [
				S("#" + f(e.id) + " · " + f(e.status), 1),
				e.error_code ? (t(), x(u, { key: 0 }, [S(" · " + f(e.error_code), 1)], 64)) : s("", !0),
				e.message ? (t(), x(u, { key: 1 }, [S("：" + f(e.message), 1)], 64)) : s("", !0)
			]))), 128))])])) : s("", !0),
			(t(!0), x(u, null, i(on.value, (e) => (t(), x("div", {
				key: e.id,
				class: "sales-sync-error",
				"data-shop-sync-error": e.id,
				role: "alert"
			}, [m("strong", null, f(e.name) + "：" + f(sn(e)), 1), m("span", null, "上次成功同步：" + f(cn(e.last_synced_at)) + "；列表保留上次确认的数据。", 1)], 8, Me))), 128)),
			b(q).loading.value ? (t(), x("div", Ne, "正在加载销售条目…")) : s("", !0),
			m("div", Pe, [m("table", Fe, [m("thead", null, [m("tr", null, [
				m("th", Ie, [m("input", {
					type: "checkbox",
					checked: dn.value,
					indeterminate: J.value > 0 && !dn.value,
					"aria-label": "选择当前页",
					onChange: gn
				}, null, 40, Le)]),
				n[38] ||= m("th", null, "账号与来源", -1),
				n[39] ||= m("th", null, "销售状态", -1),
				n[40] ||= m("th", null, "店铺 / 商品", -1),
				n[41] ||= m("th", null, "订单与金额", -1),
				n[42] ||= m("th", null, "同步与归档", -1),
				n[43] ||= m("th", null, "操作", -1)
			])]), m("tbody", null, [b(q).loading.value || b(q).error.value || !b(q).items.value.length ? (t(), p(ae, {
				key: 0,
				colspan: 7,
				loading: b(q).loading.value,
				error: b(q).error.value,
				title: "暂无销售条目",
				text: "可从账号列表批量加入待售，或调整筛选条件。",
				"retry-label": "重试",
				onRetry: b(q).refresh
			}, null, 8, [
				"loading",
				"error",
				"onRetry"
			])) : (t(!0), x(u, { key: 1 }, i(b(q).items.value, (e) => (t(), x("tr", {
				key: e.id,
				class: g({ "is-selected": b(q).selected.value.has(e.id) })
			}, [
				m("td", Re, [m("input", {
					"data-item-check": e.id,
					type: "checkbox",
					checked: b(q).selected.value.has(e.id),
					"aria-label": `选择销售条目 ${e.id}`,
					onChange: (t) => _n(e.id, t)
				}, null, 40, ze)]),
				m("td", null, [m("strong", null, f(e.email), 1), m("small", null, f(e.source_id) + " · 账号 #" + f(e.account_id) + " · " + f(e.plan || "套餐未记录"), 1)]),
				m("td", null, [m("span", { class: g(["ui-badge", `ui-badge--${ln(e.status)}`]) }, f(en(e.status)), 3), e.error_message ? (t(), x("small", Be, f(e.error_message), 1)) : s("", !0)]),
				m("td", null, [m("strong", null, f(e.shop_name || "未上架"), 1), m("small", null, f(e.product_name || "尚未选择商品"), 1)]),
				m("td", null, [
					m("strong", null, f(rn(e)), 1),
					m("small", null, f(an(e)), 1),
					e.order_ref ? (t(), x("small", Ve, f(e.order_ref), 1)) : s("", !0)
				]),
				m("td", null, [
					m("span", { class: g(["ui-badge", e.sync_status === "failed" ? "ui-badge--danger" : e.sync_status === "running" ? "ui-badge--active" : ""]) }, f(tn(e)), 3),
					e.archive_pending ? (t(), x("small", He, "归档待办")) : s("", !0),
					e.archived ? (t(), x("small", Ue, "来源已归档")) : s("", !0)
				]),
				m("td", null, [m("button", {
					type: "button",
					class: "ui-link",
					onClick: (t) => wn(e)
				}, "历史", 8, We)])
			], 2))), 128))])])]),
			o(ie, {
				page: b(q).page.value,
				size: b(q).pageSize.value,
				pages: b(q).pages.value,
				total: b(q).total.value,
				busy: b(q).loading.value,
				"page-sizes": [
					20,
					50,
					100
				],
				label: "销售条目分页",
				"onUpdate:page": b(q).setPage,
				"onUpdate:size": b(q).setSize
			}, null, 8, [
				"page",
				"size",
				"pages",
				"total",
				"busy",
				"onUpdate:page",
				"onUpdate:size"
			])
		]), k.value || F.value || A.value || M.value || Wt.value ? (t(), x("div", {
			key: 0,
			ref_key: "dialog",
			ref: Qt,
			class: "sales-modal-backdrop",
			onClick: te($, ["self"])
		}, [k.value ? (t(), x("section", Ge, [
			m("header", null, [m("div", null, [n[44] ||= m("h2", { id: "salesListingTitle" }, "选择店铺商品", -1), m("p", null, "将 " + f(J.value) + " 个销售条目提交为持久上架任务。", 1)]), m("button", {
				type: "button",
				class: "ui-button",
				onClick: $
			}, "关闭")]),
			m("div", Ke, [
				m("label", null, [n[46] ||= S("店铺", -1), r(m("select", {
					"onUpdate:modelValue": n[12] ||= (e) => N.value = e,
					onChange: n[13] ||= (e) => pn(N.value)
				}, [n[45] ||= m("option", { value: null }, "请选择", -1), (t(!0), x(u, null, i(w.value, (e) => (t(), x("option", {
					key: e.id,
					value: e.id
				}, f(e.name), 9, qe))), 128))], 544), [[c, N.value]])]),
				un.value ? (t(), x("p", Je, f(un.value), 1)) : s("", !0),
				m("label", null, [n[48] ||= S("商品", -1), r(m("select", { "onUpdate:modelValue": n[14] ||= (e) => P.value = e }, [n[47] ||= m("option", { value: null }, "请选择", -1), (t(!0), x(u, null, i(T.value, (e) => (t(), x("option", {
					key: e.id,
					value: e.id,
					disabled: e.status === "unavailable"
				}, f(e.name) + " · " + f(e.goods_key), 9, Ye))), 128))], 512), [[c, P.value]])])
			]),
			m("footer", null, [m("button", {
				type: "button",
				class: "ui-button",
				onClick: $
			}, "取消"), m("button", {
				type: "button",
				class: "ui-button ui-button--primary",
				"data-listing-submit": "",
				disabled: Xt.value,
				onClick: yn
			}, f(Xt.value ? "提交中…" : "提交上架"), 9, Xe)])
		])) : F.value ? (t(), x("section", Ze, [
			m("header", null, [n[49] ||= m("div", null, [m("h2", { id: "salesAddTitle" }, "加入待售"), m("p", null, "只读取所选来源的账号摘要，不显示密码、Token 或完整交付材料。")], -1), m("button", {
				type: "button",
				class: "ui-button",
				onClick: $
			}, "关闭")]),
			m("div", Qe, [m("label", null, [n[50] ||= S("账号来源", -1), r(m("select", { "onUpdate:modelValue": n[15] ||= (e) => I.value = e }, [(t(!0), x(u, null, i(C.value, (e) => (t(), x("option", {
				key: e.id,
				value: e.id
			}, f(e.name), 9, $e))), 128))], 512), [[c, I.value]])]), m("label", null, [n[51] ||= S("账号 ID", -1), r(m("input", {
				"onUpdate:modelValue": n[16] ||= (e) => L.value = e,
				inputmode: "numeric",
				placeholder: "例如 1024,1025"
			}, null, 512), [[y, L.value]])])]),
			m("footer", null, [m("button", {
				type: "button",
				class: "ui-button",
				onClick: $
			}, "取消"), m("button", {
				type: "button",
				class: "ui-button ui-button--primary",
				disabled: Zt.value,
				onClick: bn
			}, f(Zt.value ? "加入中…" : "加入待售"), 9, et)])
		])) : A.value ? (t(), x("section", tt, [
			m("header", null, [n[52] ||= m("div", null, [m("h2", { id: "salesManagementTitle" }, "店铺与来源"), m("p", null, "这里只保存环境变量名称，不保存或展示真实 Token、授权码和交付资料。")], -1), m("button", {
				type: "button",
				class: "ui-button",
				onClick: $
			}, "关闭")]),
			m("div", nt, [m("button", {
				type: "button",
				class: g({ "is-active": j.value === "shops" }),
				onClick: n[17] ||= (e) => j.value = "shops"
			}, "店铺", 2), m("button", {
				type: "button",
				class: g({ "is-active": j.value === "sources" }),
				onClick: n[18] ||= (e) => j.value = "sources"
			}, "账号来源", 2)]),
			m("div", rt, [j.value === "shops" ? (t(), x(u, { key: 0 }, [m("div", it, [(t(!0), x(u, null, i(w.value, (e) => (t(), x("article", { key: e.id }, [
				m("strong", null, f(e.name), 1),
				m("span", null, f(e.platform) + " · " + f(e.enabled ? "已启用" : "未启用") + " · " + f(e.token_env || "未配置环境变量") + " · Token " + f(e.token_configured ? "已配置" : "缺失"), 1),
				e.error_code ? (t(), x("span", at, f(sn(e)), 1)) : s("", !0),
				m("span", null, "上次成功同步：" + f(cn(e.last_synced_at)), 1),
				m("div", ot, [
					m("button", {
						type: "button",
						class: "ui-link",
						disabled: U.value,
						onClick: (t) => Tn(e)
					}, "编辑", 8, st),
					m("button", {
						type: "button",
						class: "ui-link",
						disabled: U.value,
						onClick: (t) => Sn(e.id)
					}, "检查连接", 8, ct),
					m("button", {
						type: "button",
						class: "ui-link sales-delete-action",
						"data-delete-shop": e.id,
						disabled: U.value,
						onClick: (t) => Dn(e)
					}, "删除", 8, lt)
				]),
				H.value?.id === e.id ? (t(), x("div", {
					key: 1,
					class: "sales-delete-confirm",
					role: "alertdialog",
					"aria-labelledby": `deleteShopTitle-${e.id}`
				}, [
					m("strong", { id: `deleteShopTitle-${e.id}` }, "删除店铺“" + f(e.name) + "”？", 9, dt),
					n[53] ||= m("p", null, "空店铺将直接删除；已有销售记录的店铺会移出列表并停止同步，历史记录继续保留。店铺平台上的商品和库存不会被删除。", -1),
					W.value ? (t(), x("p", ft, f(W.value), 1)) : s("", !0),
					m("div", pt, [m("button", {
						type: "button",
						class: "ui-button",
						"data-cancel-delete-shop": "",
						disabled: U.value,
						onClick: n[19] ||= (e) => {
							H.value = null, W.value = "";
						}
					}, "取消", 8, mt), m("button", {
						type: "button",
						class: "ui-button sales-delete-action",
						"data-confirm-delete-shop": "",
						disabled: U.value,
						onClick: On
					}, f(U.value ? "删除中…" : "确认删除"), 9, ht)])
				], 8, ut)) : s("", !0)
			]))), 128)), w.value.length ? s("", !0) : (t(), x("p", gt, "还没有店铺配置。"))]), m("div", _t, [
				m("label", null, [n[54] ||= S("店铺名称", -1), r(m("input", { "onUpdate:modelValue": n[20] ||= (e) => z.value.name = e }, null, 512), [[y, z.value.name]])]),
				m("label", null, [n[55] ||= S("Token 环境变量", -1), r(m("input", {
					"onUpdate:modelValue": n[21] ||= (e) => z.value.token_env = e,
					placeholder: "LIANDONG_TOKEN"
				}, null, 512), [[y, z.value.token_env]])]),
				m("label", null, [n[56] ||= S("基础地址", -1), r(m("input", { "onUpdate:modelValue": n[22] ||= (e) => z.value.base_url = e }, null, 512), [[y, z.value.base_url]])]),
				m("label", null, [n[57] ||= S("执行端", -1), r(m("input", { "onUpdate:modelValue": n[23] ||= (e) => z.value.owner_id = e }, null, 512), [[y, z.value.owner_id]])]),
				m("label", null, [n[58] ||= S("同步周期（秒）", -1), r(m("input", {
					"onUpdate:modelValue": n[24] ||= (e) => z.value.sync_interval = e,
					type: "number",
					min: "1",
					step: "1"
				}, null, 512), [[
					y,
					z.value.sync_interval,
					void 0,
					{ number: !0 }
				]])]),
				m("label", vt, [r(m("input", {
					"onUpdate:modelValue": n[25] ||= (e) => z.value.enabled = e,
					type: "checkbox"
				}, null, 512), [[h, z.value.enabled]]), n[59] ||= S("启用店铺", -1)]),
				m("button", {
					type: "button",
					class: "ui-button ui-button--primary",
					disabled: U.value,
					onClick: jn
				}, f(B.value ? "保存修改" : "保存店铺"), 9, yt),
				B.value ? (t(), x("button", {
					key: 0,
					type: "button",
					class: "ui-link",
					onClick: En
				}, "新建店铺")) : s("", !0)
			])], 64)) : (t(), x(u, { key: 1 }, [m("div", bt, [(t(!0), x(u, null, i(C.value, (e) => (t(), x("article", { key: e.id }, [
				m("strong", null, f(e.name), 1),
				m("span", null, f(e.id) + " · " + f(e.kind === "remote" ? "远端" : "本地") + " · " + f(e.enabled ? "已启用" : "未启用") + " · Auth " + f(e.auth_configured ? "已配置" : "缺失"), 1),
				m("button", {
					type: "button",
					class: "ui-link",
					onClick: (t) => kn(e)
				}, "编辑", 8, xt)
			]))), 128))]), m("div", St, [
				m("label", null, [n[60] ||= S("来源 ID", -1), r(m("input", {
					"onUpdate:modelValue": n[26] ||= (e) => R.value.id = e,
					placeholder: "oracle",
					disabled: !!V.value
				}, null, 8, Ct), [[y, R.value.id]])]),
				m("label", null, [n[61] ||= S("来源名称", -1), r(m("input", { "onUpdate:modelValue": n[27] ||= (e) => R.value.name = e }, null, 512), [[y, R.value.name]])]),
				m("label", null, [n[62] ||= S("基础地址", -1), r(m("input", { "onUpdate:modelValue": n[28] ||= (e) => R.value.base_url = e }, null, 512), [[y, R.value.base_url]])]),
				m("label", null, [n[63] ||= S("Auth 环境变量", -1), r(m("input", {
					"onUpdate:modelValue": n[29] ||= (e) => R.value.auth_env = e,
					placeholder: "ORACLE_SALES_AUTH"
				}, null, 512), [[y, R.value.auth_env]])]),
				m("label", null, [n[65] ||= S("来源类型", -1), r(m("select", { "onUpdate:modelValue": n[30] ||= (e) => R.value.kind = e }, [...n[64] ||= [m("option", { value: "local" }, "本地", -1), m("option", { value: "remote" }, "远端", -1)]], 512), [[c, R.value.kind]])]),
				m("label", wt, [r(m("input", {
					"onUpdate:modelValue": n[31] ||= (e) => R.value.enabled = e,
					type: "checkbox"
				}, null, 512), [[h, R.value.enabled]]), n[66] ||= S("启用来源", -1)]),
				m("button", {
					type: "button",
					class: "ui-button ui-button--primary",
					onClick: An
				}, f(V.value ? "保存修改" : "保存来源"), 1),
				V.value ? (t(), x("button", {
					key: 0,
					type: "button",
					class: "ui-link",
					onClick: n[32] ||= (e) => {
						V.value = null, R.value = {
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
		])) : M.value ? (t(), x("section", Tt, [m("header", null, [
			n[67] ||= m("div", null, [m("h2", { id: "salesJobsTitle" }, "任务回执"), m("p", null, "销售同步与上架任务按逐项结果展示，未知结果仍可重试。")], -1),
			m("button", {
				type: "button",
				class: "ui-button",
				disabled: Ht.value,
				onClick: Cn
			}, "刷新回执", 8, Et),
			m("button", {
				type: "button",
				class: "ui-button",
				onClick: $
			}, "关闭")
		]), m("div", Dt, [Ht.value ? (t(), x("p", Ot, "正在读取任务回执…")) : Ut.value ? (t(), x("p", kt, [S(f(Ut.value) + " ", 1), m("button", {
			type: "button",
			class: "ui-link",
			onClick: Cn
		}, "重试")])) : Vt.value.length ? s("", !0) : (t(), x("p", At, "暂无销售任务。")), (t(!0), x(u, null, i(Vt.value, (e) => (t(), x("article", { key: String(e.id) }, [
			m("strong", null, f(Nn(e.action)) + " · " + f(Pn(e.status)), 1),
			m("span", null, [S("任务 " + f(e.task_id || e.id), 1), e.error_code ? (t(), x(u, { key: 0 }, [S(" · " + f(e.error_code), 1)], 64)) : s("", !0)]),
			e.error_message ? (t(), x("small", jt, f(e.error_message), 1)) : s("", !0),
			e.result_summary ? (t(), x("pre", Mt, f(Fn(e.result_summary)), 1)) : s("", !0),
			In(e).length ? (t(), x("ul", Nt, [(t(!0), x(u, null, i(In(e), (n, r) => (t(), x("li", { key: `${String(e.id)}-${r}` }, [S("#" + f(n.id ?? "—") + " · " + f(Pn(String(n.status || ""))) + " · " + f(n.error_code || "完成"), 1), n.message ? (t(), x(u, { key: 0 }, [S("：" + f(n.message), 1)], 64)) : s("", !0)]))), 128))])) : s("", !0),
			e.task_id || e.run_id ? (t(), x("button", {
				key: 3,
				type: "button",
				class: "ui-link",
				onClick: (t) => Ln(e)
			}, "查看任务详情", 8, Pt)) : s("", !0)
		]))), 128))])])) : (t(), x("section", Ft, [m("header", null, [m("div", null, [n[68] ||= m("h2", { id: "salesEventsTitle" }, "条目历史", -1), m("p", null, f(Kt.value?.email) + " · 销售条目 #" + f(Kt.value?.id), 1)]), m("button", {
			type: "button",
			class: "ui-button",
			onClick: $
		}, "关闭")]), m("div", It, [qt.value ? (t(), x("p", Lt, "正在读取条目历史…")) : Jt.value ? (t(), x("p", Rt, [S(f(Jt.value) + " ", 1), m("button", {
			type: "button",
			class: "ui-link",
			onClick: n[33] ||= (e) => Kt.value && wn(Kt.value)
		}, "重试")])) : Gt.value.length ? s("", !0) : (t(), x("p", zt, "暂无变更记录。")), (t(!0), x(u, null, i(Gt.value, (e) => (t(), x("article", { key: e.id }, [
			m("strong", null, f(e.event), 1),
			m("time", null, f(e.created_at), 1),
			m("pre", null, f(JSON.stringify(e.changes, null, 2)), 1)
		]))), 128))])]))], 512)) : s("", !0)], 512)), [[re, O.value]]);
	}
});
// src/api/sales.ts
function w(e) {
	if (!e || typeof e != "object" || Array.isArray(e)) throw Error("销售接口返回格式无效");
	return e;
}
function T(e, t) {
	let n = w(e);
	if (n.ok !== !0) throw Error(typeof n.error == "string" ? n.error : "销售接口返回失败");
	if (t && !Array.isArray(n[t])) throw Error("销售接口返回格式无效");
	return n;
}
function E(e) {
	return {
		method: "POST",
		headers: { "Content-Type": "application/json" },
		body: JSON.stringify(e)
	};
}
function D(e = oe) {
	return {
		async list(t) {
			return T(await e(`/api/sales/items?${new URLSearchParams(Object.entries(t).filter(([, e]) => e != null && e !== "").map(([e, t]) => [e, String(t)]))}`));
		},
		async sources() {
			return T(await e("/api/sales/sources"), "sources");
		},
		async shops() {
			return T(await e("/api/sales/shops"), "shops");
		},
		async products(t) {
			return T(await e(`/api/sales/shops/${encodeURIComponent(t)}/products`), "products");
		},
		async addItems(t) {
			return T(await e("/api/sales/items/add", E(t)), "items");
		},
		async changeStatus(t) {
			return T(await e("/api/sales/items/status", E(t)), "items");
		},
		async listItems(t) {
			return T(await e("/api/sales/list", E(t)));
		},
		async checkShop(t) {
			return T(await e(`/api/sales/shops/${encodeURIComponent(t)}/check`, E({})));
		},
		async syncShop(t, n) {
			return T(await e(`/api/sales/shops/${encodeURIComponent(t)}/sync`, E(n ? { request_key: n } : {})));
		},
		async jobs() {
			return T(await e("/api/sales/jobs"), "jobs");
		},
		async events(t) {
			return T(await e(`/api/sales/items/${encodeURIComponent(t)}/events`), "events");
		},
		async saveSource(t) {
			return T(await e("/api/sales/sources", E(t)));
		},
		async saveShop(t) {
			return T(await e("/api/sales/shops", E(t)));
		},
		async deleteShop(t) {
			return T(await e(`/api/sales/shops/${encodeURIComponent(t)}`, { method: "DELETE" }));
		}
	};
}
// src/sales.ts
function Bt(e, t = {}) {
	let n = ne(C, {
		api: t.api || D(),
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
export { Bt as mountSales };
