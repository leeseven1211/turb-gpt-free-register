import { A as e, C as t, F as n, H as r, K as i, L as a, M as o, S as s, _ as c, a as l, c as ee, d as u, dt as d, g as f, h as p, i as m, it as te, j as ne, l as h, lt as g, m as _, mt as v, n as y, o as b, s as re, tt as x, v as S, x as C } from "./_plugin-vue_export-helper-DEroNXrJ.js";
import { t as ie } from "./ListPagination-JnIXFJcm.js";
import { t as ae } from "./TableState-0Tih13KL.js";
import { r as oe } from "./client-B5R_MNgP.js";
// src/features/sales/useSalesList.ts
function se(e, t = () => {}, n = () => {}) {
	let r = te([]), i = x(0), a = x(1), o = x(20), s = x(""), c = x(null), l = x(""), ee = x(""), u = x({
		all: 0,
		for_sale: 0,
		listed: 0,
		sold: 0
	}), d = x(/* @__PURE__ */ new Set()), f = x(!1), p = x(""), m = x(!1), ne = _(() => Math.max(1, Math.ceil(i.value / o.value))), h = 0;
	function g() {
		d.value = /* @__PURE__ */ new Set();
	}
	async function v() {
		if (!m.value) return;
		let t = ++h;
		f.value = !0, p.value = "";
		try {
			let n = {
				page: a.value,
				page_size: o.value,
				status: s.value,
				shop_id: c.value,
				source_id: l.value,
				q: ee.value
			}, d = await e.list(n);
			if (t !== h) return;
			if (i.value = d.total, u.value = d.counts, a.value > ne.value) {
				a.value = ne.value, await v();
				return;
			}
			r.value = d.items;
		} catch (e) {
			if (t !== h) return;
			p.value = e instanceof Error ? e.message : "销售列表加载失败，请稍后重试。";
		} finally {
			t === h && (f.value = !1);
		}
	}
	function y(e) {
		s.value !== e && (s.value = e, a.value = 1, g(), v());
	}
	function b(e, t) {
		let n = new Set(d.value);
		(t === void 0 ? n.has(e) : !t) ? n.delete(e) : n.add(e), d.value = n;
	}
	function re(e) {
		let t = new Set(d.value);
		r.value.forEach((n) => e ? t.add(n.id) : t.delete(n.id)), d.value = t;
	}
	async function S(r) {
		let i = [...d.value];
		if (!i.length) t("请先选择销售条目");
		else try {
			let a = await e.changeStatus({
				item_ids: i,
				status: r
			}), o = new Set(a.items.filter((e) => e.status === "failed" || e.error_code).map((e) => e.id));
			d.value = new Set(i.filter((e) => o.has(e))), n(a.items), a.failed_count ? t(`已完成 ${a.success_count} 项，失败 ${a.failed_count} 项`) : t(`已更新 ${a.success_count} 项`), await v();
		} catch (e) {
			t(e instanceof Error ? e.message : "批量修改状态失败，请稍后重试。");
		}
	}
	async function C(r) {
		let i = await e.releaseItems({ item_ids: r }), a = new Set(d.value);
		for (let e of i.items) e.status === "released" && !e.error_code ? a.delete(e.id) : a.add(e.id);
		d.value = a, n(i.items);
		let o = `已移出贩卖区 ${i.released_count} 项`;
		t(i.failed_count ? `${o}，失败 ${i.failed_count} 项` : o), await v();
	}
	function ie(e) {
		let t = Math.min(ne.value, Math.max(1, e));
		t !== a.value && (a.value = t, v());
	}
	function ae(e) {
		e !== o.value && (o.value = e, a.value = 1, v());
	}
	function oe(e) {
		m.value = e, e ? v() : (h++, f.value = !1);
	}
	return {
		items: r,
		total: i,
		page: a,
		pageSize: o,
		status: s,
		shopId: c,
		sourceId: l,
		query: ee,
		counts: u,
		pages: ne,
		selected: d,
		loading: f,
		error: p,
		visible: m,
		refresh: v,
		setVisible: oe,
		setStatus: y,
		toggle: b,
		togglePage: re,
		clearSelection: g,
		changeStatus: S,
		releaseItems: C,
		setPage: ie,
		setSize: ae
	};
}
// src/features/sales/SalesPage.vue?vue&type=script&setup=true&lang.ts
var ce = {
	class: "sales-page",
	"aria-label": "贩卖区"
}, le = ["inert"], ue = { class: "sales-tabs-bar" }, de = {
	class: "sales-tabs",
	role: "tablist",
	"aria-label": "销售状态"
}, fe = [
	"data-status",
	"aria-selected",
	"onClick"
], pe = { class: "sales-head-actions" }, me = { class: "ui-list-toolbar sales-toolbar" }, he = { class: "ui-list-toolbar__main" }, ge = { class: "ui-list-count" }, _e = ["value"], ve = ["value"], ye = {
	key: 0,
	class: "sales-bulk-actions",
	role: "group",
	"aria-label": "选中销售条目批量操作"
}, be = {
	class: "sales-selection",
	role: "status"
}, xe = { class: "ui-list-toolbar__actions" }, Se = ["disabled"], Ce = ["disabled"], we = {
	key: 0,
	class: "ui-list-feedback is-error sales-meta-error",
	"data-sales-meta-error": "",
	role: "alert"
}, Te = ["disabled"], Ee = {
	key: 1,
	class: "ui-list-feedback is-error sales-receipt-banner",
	"data-sales-batch-receipts": "",
	role: "alert"
}, De = { class: "sales-receipt-head" }, Oe = { class: "sales-receipt-list" }, ke = ["data-shop-sync-error"], Ae = { class: "ui-table-scroll" }, je = { class: "ui-table ui-table--sticky-end sales-table" }, Me = { class: "ui-col-check" }, Ne = ["checked", "indeterminate"], Pe = { class: "ui-col-check" }, Fe = [
	"data-item-check",
	"checked",
	"aria-label",
	"onChange"
], Ie = {
	key: 0,
	class: "sales-error"
}, Le = { key: 0 }, Re = {
	key: 0,
	class: "sales-warning"
}, ze = {
	key: 1,
	class: "sales-muted"
}, Be = { class: "sales-row-actions" }, Ve = ["onClick"], He = ["data-release-item", "onClick"], Ue = ["aria-busy"], We = { class: "sales-dialog-body" }, Ge = {
	key: 0,
	class: "sales-notice sales-notice--warning",
	role: "alert"
}, Ke = ["disabled"], qe = ["disabled"], Je = {
	key: 1,
	class: "sales-dialog",
	role: "dialog",
	"aria-modal": "true",
	"aria-labelledby": "salesListingTitle"
}, Ye = { class: "sales-dialog-body" }, Xe = ["value"], Ze = {
	key: 0,
	class: "sales-notice sales-notice--warning"
}, Qe = ["value", "disabled"], $e = ["disabled"], et = {
	key: 2,
	class: "sales-dialog",
	role: "dialog",
	"aria-modal": "true",
	"aria-labelledby": "salesAddTitle"
}, tt = { class: "sales-dialog-body" }, nt = ["value"], rt = ["disabled"], it = {
	key: 3,
	class: "sales-dialog sales-dialog--wide",
	role: "dialog",
	"aria-modal": "true",
	"aria-labelledby": "salesManagementTitle"
}, at = { class: "sales-management-tabs" }, ot = { class: "sales-dialog-body sales-management" }, st = { class: "sales-config-list" }, ct = {
	key: 0,
	class: "sales-error"
}, lt = { class: "sales-config-actions" }, ut = ["disabled", "onClick"], dt = ["disabled", "onClick"], ft = [
	"data-delete-shop",
	"disabled",
	"onClick"
], pt = ["aria-labelledby"], mt = ["id"], ht = {
	key: 0,
	class: "sales-error",
	role: "alert"
}, gt = { class: "sales-config-actions" }, _t = ["disabled"], vt = ["disabled"], yt = {
	key: 0,
	class: "sales-empty"
}, bt = { class: "sales-form-grid" }, xt = { class: "sales-check" }, St = ["disabled"], Ct = { class: "sales-config-list" }, wt = ["onClick"], Tt = { class: "sales-form-grid" }, Et = ["disabled"], Dt = { class: "sales-check" }, Ot = {
	key: 4,
	class: "sales-dialog sales-dialog--wide",
	role: "dialog",
	"aria-modal": "true",
	"aria-labelledby": "salesJobsTitle"
}, kt = ["disabled"], At = { class: "sales-dialog-body sales-jobs" }, jt = {
	key: 0,
	class: "sales-empty"
}, Mt = {
	key: 1,
	class: "sales-notice sales-notice--warning",
	role: "alert"
}, Nt = {
	key: 2,
	class: "sales-empty"
}, Pt = { key: 0 }, Ft = { key: 1 }, It = { key: 2 }, Lt = ["onClick"], Rt = {
	key: 5,
	class: "sales-dialog sales-dialog--wide",
	role: "dialog",
	"aria-modal": "true",
	"aria-labelledby": "salesEventsTitle"
}, zt = { class: "sales-dialog-body sales-events" }, Bt = {
	key: 0,
	class: "sales-empty"
}, Vt = {
	key: 1,
	class: "sales-notice sales-notice--warning",
	role: "alert"
}, Ht = {
	key: 2,
	class: "sales-empty"
}, Ut = { class: "sales-event-head" }, Wt = {
	key: 0,
	class: "sales-event-changes"
}, Gt = {
	key: 1,
	class: "sales-event-raw"
}, w = /* @__PURE__ */ t({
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
	setup(t, { expose: te }) {
		let y = t, oe = y.notify || ((e) => {}), w = x([]), T = x([]), E = x([]), D = x(!1), O = x(""), Kt = x(!1), k = x(y.initialVisible), qt = x(!1), Jt = x(!1), A = x("shops"), Yt = x(!1), Xt = x([]), Zt = x(!1), Qt = x(""), $t = x(!1), en = x([]), tn = x(null), nn = x(!1), rn = x(""), an = x([]), j = x(null), M = x(null), on = x(!1), N = x(null), P = x(!1), F = x(""), I = x(!1), L = x("local"), R = x(""), sn = x(!1), z = x({
			id: "",
			name: "",
			kind: "remote",
			base_url: "",
			auth_env: "",
			enabled: !0
		}), B = x({
			name: "",
			platform: "liandong",
			base_url: "https://wzyp.cn",
			token_env: "",
			enabled: !1,
			owner_id: y.executorId,
			sync_interval: 60
		}), V = x(null), H = x(null), U = x(null), W = x(!1), G = x(""), cn = x(null), K = x(null), ln = x(null), un = [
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
		], dn = (e) => ({
			for_sale: "待售",
			listed: "已上架",
			sold: "已售出"
		})[e] || e || "全部", fn = (e) => e.sync_status === "idle" ? e.listed_at ? "已同步" : e.status === "for_sale" ? "未上架" : "手工标记" : {
			pending: "等待上架",
			running: "同步中",
			success: "已同步",
			failed: "同步失败",
			paused: "已暂停",
			unknown: "待确认"
		}[e.sync_status] || "待确认", pn = (e, t) => e == null ? "—" : `${e.toFixed(2)} ${t}`, mn = (e) => pn(e.order_amount ?? (e.order_ref ? null : e.price ?? (e.status === "sold" ? null : e.product_price)), e.currency), hn = (e) => e.order_amount == null ? e.order_ref ? "订单金额待补全" : e.price == null ? e.status === "sold" ? "售出金额未记录" : e.product_price == null ? "尚未产生订单" : "商品价 · 尚未售出" : "标记价格" : "订单实付", gn = _(() => T.value.filter((e) => e.error_code && (J.shopId.value == null || J.shopId.value === e.id))), _n = (e) => e.error_code === "shop_auth_invalid" ? "商户授权已失效，请更新 Token 后检查连接，再重新同步。" : e.error_message || `同步失败（${e.error_code}）`, vn = (e) => e ? new Date(e).toLocaleString("zh-CN", { hour12: !1 }) : "尚未成功同步", yn = (e) => e === "sold" ? "success" : e === "listed" ? "active" : "neutral";
		_(() => J.items.value.filter((e) => J.selected.value.has(e.id)));
		let bn = _(() => {
			let e = T.value.find((e) => e.id === j.value);
			return e && e.owner_id !== y.executorId ? `当前执行端为 ${y.executorId}，店铺绑定 ${e.owner_id}；提交后由后端校验执行端权限。` : "";
		});
		function q(e) {
			oe(e);
		}
		let J = se(y.api, (e) => q(e), (e) => {
			an.value = e.filter((e) => e.status === "failed" || !!e.error_code);
		}), xn = _(() => J.selected.value.size), Sn = _(() => J.items.value.length > 0 && J.items.value.every((e) => J.selected.value.has(e.id))), Cn = _(() => !!N.value || qt.value || Jt.value || Yt.value || $t.value || I.value), wn = 0, Y = 0, X = 0;
		async function Z() {
			let e = ++wn;
			D.value = !0, O.value = "";
			try {
				let [t, n] = await Promise.all([y.api.sources(), y.api.shops()]);
				if (e !== wn || !k.value) return;
				w.value = t.sources, T.value = n.shops, !L.value && w.value[0] && (L.value = w.value[0].id), Kt.value = !0;
			} catch (t) {
				e === wn && k.value && (O.value = t instanceof Error ? t.message : "销售配置加载失败，请重试。");
			} finally {
				e === wn && (D.value = !1);
			}
		}
		async function Tn(e) {
			if (E.value = [], M.value = null, e != null) try {
				E.value = (await y.api.products(e)).products;
			} catch (e) {
				q(e instanceof Error ? e.message : "商品加载失败，请重试。");
			}
		}
		async function En() {
			await Promise.all([Z(), J.refresh()]);
		}
		function Dn(e) {
			k.value = e, J.setVisible(e);
		}
		function On(e) {
			J.togglePage(e.target.checked);
		}
		function kn(e, t) {
			J.toggle(e, t.target.checked);
		}
		function An() {
			xn.value ? (K.value = document.activeElement, qt.value = !0, j.value = T.value.find((e) => e.enabled)?.id || T.value[0]?.id || null, j.value != null && Tn(j.value), Q()) : q("请先选择待售条目。");
		}
		async function jn() {
			if (j.value == null || M.value == null) q("请选择店铺和商品。");
			else {
				on.value = !0;
				try {
					let e = await y.api.listItems({
						shop_id: j.value,
						product_id: M.value,
						item_ids: [...J.selected.value],
						request_key: globalThis.crypto?.randomUUID?.() || `sales-${Date.now()}`
					});
					J.clearSelection(), qt.value = !1, q(`上架任务已受理：${e.task_id}`), await J.refresh();
				} catch (e) {
					q(e instanceof Error ? e.message : "上架任务提交失败，请重试。");
				} finally {
					on.value = !1;
				}
			}
		}
		function Mn(e, t) {
			e.length && !Cn.value && (K.value = t.currentTarget, N.value = [...e], F.value = "", Q());
		}
		async function Nn() {
			if (N.value && !P.value) {
				P.value = !0, F.value = "";
				try {
					await J.releaseItems(N.value);
				} catch (e) {
					F.value = e instanceof TypeError ? "网络请求失败，请重试。" : e instanceof Error ? e.message : "移出请求失败，请重试。";
					return;
				} finally {
					P.value = !1;
				}
				$();
			}
		}
		async function Pn() {
			let e = R.value.split(/[,\s，]+/).map((e) => Number(e)).filter((e) => Number.isSafeInteger(e) && e > 0);
			if (!L.value || !e.length) q("请输入账号 ID，并选择账号来源。");
			else {
				sn.value = !0;
				try {
					let t = await y.api.addItems({
						source_id: L.value,
						account_ids: [...new Set(e)]
					});
					I.value = !1, R.value = "", q(t.failed_count ? `已加入 ${t.success_count} 个，失败 ${t.failed_count} 个` : `已加入 ${t.success_count} 个`), await J.refresh();
				} catch (e) {
					q(e instanceof Error ? e.message : "加入待售失败，请重试。");
				} finally {
					sn.value = !1;
				}
			}
		}
		async function Fn() {
			if (J.shopId.value == null) q("请先选择店铺。");
			else try {
				q(`同步任务已受理：${(await y.api.syncShop(J.shopId.value, globalThis.crypto?.randomUUID?.() || `sync-${Date.now()}`)).task_id}`), await Z(), await J.refresh();
			} catch (e) {
				q(e instanceof Error ? e.message : "同步任务提交失败，请重试。");
			}
		}
		async function In(e) {
			try {
				q(`连接成功，已读取 ${(await y.api.checkShop(e)).product_count} 个商品。`), await Z();
			} catch (e) {
				q(e instanceof Error ? e.message : "店铺连接检查失败，请重试。");
			}
		}
		async function Ln() {
			K.value = document.activeElement, Yt.value = !0, Xt.value = [], Qt.value = "", Zt.value = !0;
			let e = ++Y;
			try {
				let t = await y.api.jobs();
				e === Y && (Xt.value = t.jobs);
			} catch (t) {
				e === Y && (Qt.value = t instanceof Error ? t.message : "任务回执加载失败，请重试。");
			} finally {
				e === Y && (Zt.value = !1);
			}
			Q();
		}
		async function Rn(e) {
			K.value = document.activeElement, tn.value = e, $t.value = !0, en.value = [], rn.value = "", nn.value = !0;
			let t = ++X;
			try {
				let n = await y.api.events(e.id);
				t === X && (en.value = n.events);
			} catch (e) {
				t === X && (rn.value = e instanceof Error ? e.message : "历史记录加载失败，请重试。");
			} finally {
				t === X && (nn.value = !1);
			}
			Q();
		}
		function zn(e) {
			V.value = e.id, B.value = { ...e };
		}
		function Bn() {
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
		function Vn(e) {
			U.value = e, G.value = "";
		}
		async function Hn() {
			let e = U.value;
			if (e && !W.value) {
				W.value = !0, G.value = "";
				try {
					let t = await y.api.deleteShop(e.id);
					V.value === e.id && Bn(), j.value === e.id && (j.value = null, E.value = [], M.value = null), J.shopId.value === e.id && (J.shopId.value = null, J.page.value = 1, J.clearSelection()), U.value = null, q(t.archived ? "店铺已移除，销售历史已保留。" : "店铺已删除。"), await Promise.all([Z(), J.refresh()]);
				} catch (e) {
					G.value = e instanceof Error ? e.message : "店铺删除失败，请重试。";
				} finally {
					W.value = !1;
				}
			}
		}
		function Un(e) {
			H.value = e.id, z.value = { ...e };
		}
		async function Wn() {
			if (!z.value.id || !z.value.name) {
				q("请填写来源 ID 和名称。");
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
				await y.api.saveSource(t), q("来源已保存。"), await Z(), H.value = null, z.value = {
					id: "",
					name: "",
					kind: "remote",
					base_url: "",
					auth_env: "",
					enabled: !0
				};
			} catch (e) {
				q(e instanceof Error ? e.message : "来源保存失败，请重试。");
			}
		}
		async function Gn() {
			if (!B.value.name) {
				q("请填写店铺名称。");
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
				await y.api.saveShop(t), q("店铺已保存。"), await Z(), V.value = null, B.value = {
					name: "",
					platform: "liandong",
					base_url: "https://wzyp.cn",
					token_env: "",
					enabled: !1,
					owner_id: y.executorId,
					sync_interval: 60
				};
			} catch (e) {
				q(e instanceof Error ? e.message : "店铺保存失败，请重试。");
			}
		}
		async function Q() {
			await new Promise((e) => requestAnimationFrame(e)), cn.value?.querySelector("button,input,select")?.focus();
		}
		function $() {
			if (W.value || P.value) return;
			let t = K.value;
			N.value ? (N.value = null, F.value = "", e(() => {
				(t?.isConnected ? t : ln.value?.querySelector("[data-sales-refresh]"))?.focus({ preventScroll: !0 });
			})) : t?.focus({ preventScroll: !0 }), qt.value = !1, Jt.value = !1, Yt.value = !1, $t.value = !1, I.value = !1, U.value = null, G.value = "", Y++, X++, K.value = null;
		}
		function Kn(e) {
			e.key === "Escape" && Cn.value && (e.preventDefault(), $());
		}
		let qn = (e) => ({
			sync: "同步店铺",
			list: "上架商品",
			sales_sync: "销售同步"
		})[e] || e || "销售任务", Jn = (e) => ({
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
		function Yn(e) {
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
		function Xn(e) {
			let t = e && typeof e == "object" ? e : {}, n = t.result_summary;
			return n && typeof n == "object" && !Array.isArray(n) && Array.isArray(n.items) ? n.items : Array.isArray(n) ? n : Array.isArray(t.items) ? t.items : [];
		}
		function Zn(e) {
			let t = e && typeof e == "object" ? e : {}, n = String(t.task_id || ""), r = t.run_id == null ? void 0 : String(t.run_id);
			(n || r) && y.openTask?.(n, r);
		}
		return r(() => J.shopId.value, (e) => {
			e != null && Tn(e);
		}), r(() => J.query.value, () => {
			J.clearSelection(), J.page.value = 1;
		}), o(() => {
			document.addEventListener("keydown", Kn), k.value && (J.setVisible(!0), Z());
		}), r(k, (e) => {
			e && !Kt.value && Z(), e || (wn++, Y++, X++);
		}), ne(() => document.removeEventListener("keydown", Kn)), te({
			setVisible: Dn,
			refresh: () => Promise.all([J.refresh(), Z()]),
			addAccounts: (e, t) => {
				L.value = e, R.value = t.join(","), I.value = !0, Q();
			},
			closeDialogs: $
		}), (e, t) => i((n(), S("section", ce, [p("div", {
			ref_key: "workspace",
			ref: ln,
			class: "ui-list sales-workspace",
			inert: !!N.value
		}, [
			p("div", ue, [p("div", de, [(n(), S(u, null, a(un, ([e, t, n]) => p("button", {
				key: n,
				type: "button",
				role: "tab",
				"data-status": n,
				"aria-selected": g(J).status.value === e,
				class: d({ "is-active": g(J).status.value === e }),
				onClick: (t) => g(J).setStatus(e)
			}, [C(v(t), 1), p("span", null, v(g(J).counts.value[n]), 1)], 10, fe)), 64))]), p("div", pe, [
				p("button", {
					type: "button",
					class: "ui-button ui-button--primary",
					"data-open-add": "",
					onClick: t[0] ||= (e) => {
						I.value = !0, Q();
					}
				}, "加入待售"),
				p("button", {
					type: "button",
					class: "ui-button",
					"data-open-management": "",
					onClick: t[1] ||= (e) => {
						Jt.value = !0, A.value = "shops", Q();
					}
				}, "店铺与来源"),
				p("button", {
					type: "button",
					class: "ui-button",
					"data-open-jobs": "",
					onClick: Ln
				}, "任务回执")
			])]),
			p("div", me, [p("div", he, [
				p("span", ge, v(g(J).total.value.toLocaleString()) + " 条", 1),
				i(p("input", {
					"onUpdate:modelValue": t[2] ||= (e) => g(J).query.value = e,
					class: "sales-search",
					type: "search",
					placeholder: "搜索邮箱、订单号或商品",
					"aria-label": "搜索销售条目",
					onKeyup: t[3] ||= ee((e) => {
						g(J).page.value = 1, g(J).refresh();
					}, ["enter"])
				}, null, 544), [[b, g(J).query.value]]),
				i(p("select", {
					"onUpdate:modelValue": t[4] ||= (e) => g(J).sourceId.value = e,
					"aria-label": "账号来源",
					onChange: t[5] ||= (e) => {
						g(J).page.value = 1, g(J).clearSelection(), g(J).refresh();
					}
				}, [t[35] ||= p("option", { value: "" }, "全部来源", -1), (n(!0), S(u, null, a(w.value, (e) => (n(), S("option", {
					key: e.id,
					value: e.id
				}, v(e.name), 9, _e))), 128))], 544), [[l, g(J).sourceId.value]]),
				i(p("select", {
					"onUpdate:modelValue": t[6] ||= (e) => g(J).shopId.value = e,
					"aria-label": "店铺",
					onChange: t[7] ||= (e) => {
						g(J).page.value = 1, g(J).clearSelection(), g(J).refresh();
					}
				}, [t[36] ||= p("option", { value: null }, "全部店铺", -1), (n(!0), S(u, null, a(T.value, (e) => (n(), S("option", {
					key: e.id,
					value: e.id
				}, v(e.name), 9, ve))), 128))], 544), [[l, g(J).shopId.value]]),
				xn.value ? (n(), S("div", ye, [
					p("span", be, "已选 " + v(xn.value) + " 项", 1),
					p("button", {
						type: "button",
						class: "ui-button",
						"data-open-listing": "",
						onClick: An
					}, "选择商品上架"),
					p("button", {
						type: "button",
						class: "ui-button",
						"data-bulk-status": "listed",
						onClick: t[8] ||= (e) => g(J).changeStatus("listed")
					}, "标记已上架"),
					p("button", {
						type: "button",
						class: "ui-button",
						"data-bulk-status": "sold",
						onClick: t[9] ||= (e) => g(J).changeStatus("sold")
					}, "标记已售出"),
					p("button", {
						type: "button",
						class: "ui-button",
						"data-bulk-status": "for_sale",
						onClick: t[10] ||= (e) => g(J).changeStatus("for_sale")
					}, "撤销售出"),
					p("button", {
						type: "button",
						class: "ui-button",
						"data-bulk-release": "",
						onClick: t[11] ||= (e) => Mn([...g(J).selected.value], e)
					}, "移出贩卖区")
				])) : c("", !0)
			]), p("div", xe, [p("button", {
				type: "button",
				class: "ui-button ui-refresh-button",
				"data-sales-refresh": "",
				disabled: g(J).loading.value,
				onClick: En
			}, v(g(J).loading.value ? "刷新中…" : "刷新"), 9, Se), p("button", {
				type: "button",
				class: "ui-button",
				disabled: g(J).shopId.value == null,
				onClick: Fn
			}, "立即同步", 8, Ce)])]),
			O.value ? (n(), S("div", we, [p("span", null, v(O.value), 1), p("button", {
				type: "button",
				class: "ui-link",
				disabled: D.value,
				onClick: Z
			}, "重试", 8, Te)])) : c("", !0),
			an.value.length ? (n(), S("div", Ee, [p("div", De, [t[37] ||= p("span", null, "以下条目处理失败，已保留勾选以便重试。", -1), p("button", {
				type: "button",
				class: "ui-link",
				"data-dismiss-receipts": "",
				onClick: t[12] ||= (e) => an.value = []
			}, "关闭")]), p("ul", Oe, [(n(!0), S(u, null, a(an.value, (e) => (n(), S("li", { key: e.id }, [
				C("#" + v(e.id) + " · " + v(e.status), 1),
				e.error_code ? (n(), S(u, { key: 0 }, [C(" · " + v(e.error_code), 1)], 64)) : c("", !0),
				e.message ? (n(), S(u, { key: 1 }, [C("：" + v(e.message), 1)], 64)) : c("", !0)
			]))), 128))])])) : c("", !0),
			(n(!0), S(u, null, a(gn.value, (e) => (n(), S("div", {
				key: e.id,
				class: "sales-sync-error",
				"data-shop-sync-error": e.id,
				role: "alert"
			}, [p("strong", null, v(e.name) + "：" + v(_n(e)), 1), p("span", null, "上次成功同步：" + v(vn(e.last_synced_at)) + "；列表保留上次确认的数据。", 1)], 8, ke))), 128)),
			p("div", Ae, [p("table", je, [p("thead", null, [p("tr", null, [
				p("th", Me, [p("input", {
					type: "checkbox",
					checked: Sn.value,
					indeterminate: xn.value > 0 && !Sn.value,
					"aria-label": "选择当前页",
					onChange: On
				}, null, 40, Ne)]),
				t[38] ||= p("th", null, "账号与来源", -1),
				t[39] ||= p("th", null, "销售状态", -1),
				t[40] ||= p("th", null, "店铺 / 商品", -1),
				t[41] ||= p("th", null, "订单与金额", -1),
				t[42] ||= p("th", null, "同步与归档", -1),
				t[43] ||= p("th", null, "操作", -1)
			])]), p("tbody", null, [g(J).loading.value || g(J).error.value || !g(J).items.value.length ? (n(), f(ae, {
				key: 0,
				colspan: 7,
				loading: g(J).loading.value,
				error: g(J).error.value,
				title: "暂无销售条目",
				text: "可从账号列表批量加入待售，或调整筛选条件。",
				"retry-label": "重试",
				onRetry: g(J).refresh
			}, null, 8, [
				"loading",
				"error",
				"onRetry"
			])) : (n(!0), S(u, { key: 1 }, a(g(J).items.value, (e) => (n(), S("tr", {
				key: e.id,
				class: d({ "is-selected": g(J).selected.value.has(e.id) })
			}, [
				p("td", Pe, [p("input", {
					"data-item-check": e.id,
					type: "checkbox",
					checked: g(J).selected.value.has(e.id),
					"aria-label": `选择销售条目 ${e.id}`,
					onChange: (t) => kn(e.id, t)
				}, null, 40, Fe)]),
				p("td", null, [p("strong", null, v(e.email), 1), p("small", null, v(e.source_id) + " · 账号 #" + v(e.account_id) + " · " + v(e.plan || "套餐未记录"), 1)]),
				p("td", null, [p("span", { class: d(["ui-badge", `ui-badge--${yn(e.status)}`]) }, v(dn(e.status)), 3), e.error_message ? (n(), S("small", Ie, v(e.error_message), 1)) : c("", !0)]),
				p("td", null, [p("strong", null, v(e.shop_name || "未上架"), 1), p("small", null, v(e.product_name || "尚未选择商品"), 1)]),
				p("td", null, [
					p("strong", null, v(mn(e)), 1),
					p("small", null, v(hn(e)), 1),
					e.order_ref ? (n(), S("small", Le, v(e.order_ref), 1)) : c("", !0)
				]),
				p("td", null, [
					p("span", { class: d(["ui-badge", e.sync_status === "failed" ? "ui-badge--danger" : e.sync_status === "running" ? "ui-badge--active" : ""]) }, v(fn(e)), 3),
					e.archive_pending ? (n(), S("small", Re, "归档待办")) : c("", !0),
					e.archived ? (n(), S("small", ze, "来源已归档")) : c("", !0)
				]),
				p("td", null, [p("div", Be, [p("button", {
					type: "button",
					class: "ui-link",
					onClick: (t) => Rn(e)
				}, "历史", 8, Ve), p("button", {
					type: "button",
					class: "ui-link",
					"data-release-item": e.id,
					onClick: (t) => Mn([e.id], t)
				}, "移出贩卖区", 8, He)])])
			], 2))), 128))])])]),
			s(ie, {
				page: g(J).page.value,
				size: g(J).pageSize.value,
				pages: g(J).pages.value,
				total: g(J).total.value,
				busy: g(J).loading.value,
				"page-sizes": [
					20,
					50,
					100
				],
				label: "销售条目分页",
				"onUpdate:page": g(J).setPage,
				"onUpdate:size": g(J).setSize
			}, null, 8, [
				"page",
				"size",
				"pages",
				"total",
				"busy",
				"onUpdate:page",
				"onUpdate:size"
			])
		], 8, le), Cn.value ? (n(), S("div", {
			key: 0,
			ref_key: "dialog",
			ref: cn,
			class: "sales-modal-backdrop",
			onClick: h($, ["self"])
		}, [N.value ? (n(), S("section", {
			key: 0,
			class: "sales-dialog",
			role: "alertdialog",
			"aria-modal": "true",
			"aria-labelledby": "salesReleaseTitle",
			"aria-describedby": "salesReleaseImpact",
			"aria-busy": P.value
		}, [
			p("header", null, [p("div", null, [t[44] ||= p("h2", { id: "salesReleaseTitle" }, "移出贩卖区", -1), p("p", null, "将 " + v(N.value.length) + " 个销售条目移出贩卖区。", 1)])]),
			p("div", We, [t[45] ||= p("div", { id: "salesReleaseImpact" }, "源账号、销售历史和原归档状态会保留。有关联库存的条目请先撤回平台库存。同店有活动销售任务时，请等任务结束再操作。已有成交或订单的条目无法移出。", -1), F.value ? (n(), S("div", Ge, v(F.value), 1)) : c("", !0)]),
			p("footer", null, [p("button", {
				type: "button",
				class: "ui-button",
				"data-cancel-release": "",
				disabled: P.value,
				onClick: $
			}, "取消", 8, Ke), p("button", {
				type: "button",
				class: "ui-button ui-button--primary",
				"data-confirm-release": "",
				disabled: P.value,
				onClick: Nn
			}, v(P.value ? "移出中…" : "确认移出"), 9, qe)])
		], 8, Ue)) : qt.value ? (n(), S("section", Je, [
			p("header", null, [p("div", null, [t[46] ||= p("h2", { id: "salesListingTitle" }, "选择店铺商品", -1), p("p", null, "将 " + v(xn.value) + " 个销售条目提交为持久上架任务。", 1)]), p("button", {
				type: "button",
				class: "ui-button",
				onClick: $
			}, "关闭")]),
			p("div", Ye, [
				p("label", null, [t[48] ||= C("店铺", -1), i(p("select", {
					"onUpdate:modelValue": t[13] ||= (e) => j.value = e,
					onChange: t[14] ||= (e) => Tn(j.value)
				}, [t[47] ||= p("option", { value: null }, "请选择", -1), (n(!0), S(u, null, a(T.value, (e) => (n(), S("option", {
					key: e.id,
					value: e.id
				}, v(e.name), 9, Xe))), 128))], 544), [[l, j.value]])]),
				bn.value ? (n(), S("p", Ze, v(bn.value), 1)) : c("", !0),
				p("label", null, [t[50] ||= C("商品", -1), i(p("select", { "onUpdate:modelValue": t[15] ||= (e) => M.value = e }, [t[49] ||= p("option", { value: null }, "请选择", -1), (n(!0), S(u, null, a(E.value, (e) => (n(), S("option", {
					key: e.id,
					value: e.id,
					disabled: e.status === "unavailable"
				}, v(e.name) + " · " + v(e.goods_key), 9, Qe))), 128))], 512), [[l, M.value]])])
			]),
			p("footer", null, [p("button", {
				type: "button",
				class: "ui-button",
				onClick: $
			}, "取消"), p("button", {
				type: "button",
				class: "ui-button ui-button--primary",
				"data-listing-submit": "",
				disabled: on.value,
				onClick: jn
			}, v(on.value ? "提交中…" : "提交上架"), 9, $e)])
		])) : I.value ? (n(), S("section", et, [
			p("header", null, [t[51] ||= p("div", null, [p("h2", { id: "salesAddTitle" }, "加入待售"), p("p", null, "只读取所选来源的账号摘要，不显示密码、Token 或完整交付材料。")], -1), p("button", {
				type: "button",
				class: "ui-button",
				onClick: $
			}, "关闭")]),
			p("div", tt, [p("label", null, [t[52] ||= C("账号来源", -1), i(p("select", { "onUpdate:modelValue": t[16] ||= (e) => L.value = e }, [(n(!0), S(u, null, a(w.value, (e) => (n(), S("option", {
				key: e.id,
				value: e.id
			}, v(e.name), 9, nt))), 128))], 512), [[l, L.value]])]), p("label", null, [t[53] ||= C("账号 ID", -1), i(p("input", {
				"onUpdate:modelValue": t[17] ||= (e) => R.value = e,
				inputmode: "numeric",
				placeholder: "例如 1024,1025"
			}, null, 512), [[b, R.value]])])]),
			p("footer", null, [p("button", {
				type: "button",
				class: "ui-button",
				onClick: $
			}, "取消"), p("button", {
				type: "button",
				class: "ui-button ui-button--primary",
				disabled: sn.value,
				onClick: Pn
			}, v(sn.value ? "加入中…" : "加入待售"), 9, rt)])
		])) : Jt.value ? (n(), S("section", it, [
			p("header", null, [t[54] ||= p("div", null, [p("h2", { id: "salesManagementTitle" }, "店铺与来源"), p("p", null, "这里只保存环境变量名称，不保存或展示真实 Token、授权码和交付资料。")], -1), p("button", {
				type: "button",
				class: "ui-button",
				onClick: $
			}, "关闭")]),
			p("div", at, [p("button", {
				type: "button",
				class: d({ "is-active": A.value === "shops" }),
				onClick: t[18] ||= (e) => A.value = "shops"
			}, "店铺", 2), p("button", {
				type: "button",
				class: d({ "is-active": A.value === "sources" }),
				onClick: t[19] ||= (e) => A.value = "sources"
			}, "账号来源", 2)]),
			p("div", ot, [A.value === "shops" ? (n(), S(u, { key: 0 }, [p("div", st, [(n(!0), S(u, null, a(T.value, (e) => (n(), S("article", { key: e.id }, [
				p("strong", null, v(e.name), 1),
				p("span", null, v(e.platform) + " · " + v(e.enabled ? "已启用" : "未启用") + " · " + v(e.token_env || "未配置环境变量") + " · Token " + v(e.token_configured ? "已配置" : "缺失"), 1),
				e.error_code ? (n(), S("span", ct, v(_n(e)), 1)) : c("", !0),
				p("span", null, "上次成功同步：" + v(vn(e.last_synced_at)), 1),
				p("div", lt, [
					p("button", {
						type: "button",
						class: "ui-link",
						disabled: W.value,
						onClick: (t) => zn(e)
					}, "编辑", 8, ut),
					p("button", {
						type: "button",
						class: "ui-link",
						disabled: W.value,
						onClick: (t) => In(e.id)
					}, "检查连接", 8, dt),
					p("button", {
						type: "button",
						class: "ui-link sales-delete-action",
						"data-delete-shop": e.id,
						disabled: W.value,
						onClick: (t) => Vn(e)
					}, "删除", 8, ft)
				]),
				U.value?.id === e.id ? (n(), S("div", {
					key: 1,
					class: "sales-delete-confirm",
					role: "alertdialog",
					"aria-labelledby": `deleteShopTitle-${e.id}`
				}, [
					p("strong", { id: `deleteShopTitle-${e.id}` }, "删除店铺“" + v(e.name) + "”？", 9, mt),
					t[55] ||= p("p", null, "空店铺将直接删除；已有销售记录的店铺会移出列表并停止同步，历史记录继续保留。店铺平台上的商品和库存不会被删除。", -1),
					G.value ? (n(), S("p", ht, v(G.value), 1)) : c("", !0),
					p("div", gt, [p("button", {
						type: "button",
						class: "ui-button",
						"data-cancel-delete-shop": "",
						disabled: W.value,
						onClick: t[20] ||= (e) => {
							U.value = null, G.value = "";
						}
					}, "取消", 8, _t), p("button", {
						type: "button",
						class: "ui-button sales-delete-action",
						"data-confirm-delete-shop": "",
						disabled: W.value,
						onClick: Hn
					}, v(W.value ? "删除中…" : "确认删除"), 9, vt)])
				], 8, pt)) : c("", !0)
			]))), 128)), T.value.length ? c("", !0) : (n(), S("p", yt, "还没有店铺配置。"))]), p("div", bt, [
				p("label", null, [t[56] ||= C("店铺名称", -1), i(p("input", { "onUpdate:modelValue": t[21] ||= (e) => B.value.name = e }, null, 512), [[b, B.value.name]])]),
				p("label", null, [t[57] ||= C("Token 环境变量", -1), i(p("input", {
					"onUpdate:modelValue": t[22] ||= (e) => B.value.token_env = e,
					placeholder: "LIANDONG_TOKEN"
				}, null, 512), [[b, B.value.token_env]])]),
				p("label", null, [t[58] ||= C("基础地址", -1), i(p("input", { "onUpdate:modelValue": t[23] ||= (e) => B.value.base_url = e }, null, 512), [[b, B.value.base_url]])]),
				p("label", null, [t[59] ||= C("执行端", -1), i(p("input", { "onUpdate:modelValue": t[24] ||= (e) => B.value.owner_id = e }, null, 512), [[b, B.value.owner_id]])]),
				p("label", null, [t[60] ||= C("同步周期（秒）", -1), i(p("input", {
					"onUpdate:modelValue": t[25] ||= (e) => B.value.sync_interval = e,
					type: "number",
					min: "1",
					step: "1"
				}, null, 512), [[
					b,
					B.value.sync_interval,
					void 0,
					{ number: !0 }
				]])]),
				p("label", xt, [i(p("input", {
					"onUpdate:modelValue": t[26] ||= (e) => B.value.enabled = e,
					type: "checkbox"
				}, null, 512), [[m, B.value.enabled]]), t[61] ||= C("启用店铺", -1)]),
				p("button", {
					type: "button",
					class: "ui-button ui-button--primary",
					disabled: W.value,
					onClick: Gn
				}, v(V.value ? "保存修改" : "保存店铺"), 9, St),
				V.value ? (n(), S("button", {
					key: 0,
					type: "button",
					class: "ui-link",
					onClick: Bn
				}, "新建店铺")) : c("", !0)
			])], 64)) : (n(), S(u, { key: 1 }, [p("div", Ct, [(n(!0), S(u, null, a(w.value, (e) => (n(), S("article", { key: e.id }, [
				p("strong", null, v(e.name), 1),
				p("span", null, v(e.id) + " · " + v(e.kind === "remote" ? "远端" : "本地") + " · " + v(e.enabled ? "已启用" : "未启用") + " · Auth " + v(e.auth_configured ? "已配置" : "缺失"), 1),
				p("button", {
					type: "button",
					class: "ui-link",
					onClick: (t) => Un(e)
				}, "编辑", 8, wt)
			]))), 128))]), p("div", Tt, [
				p("label", null, [t[62] ||= C("来源 ID", -1), i(p("input", {
					"onUpdate:modelValue": t[27] ||= (e) => z.value.id = e,
					placeholder: "oracle",
					disabled: !!H.value
				}, null, 8, Et), [[b, z.value.id]])]),
				p("label", null, [t[63] ||= C("来源名称", -1), i(p("input", { "onUpdate:modelValue": t[28] ||= (e) => z.value.name = e }, null, 512), [[b, z.value.name]])]),
				p("label", null, [t[64] ||= C("基础地址", -1), i(p("input", { "onUpdate:modelValue": t[29] ||= (e) => z.value.base_url = e }, null, 512), [[b, z.value.base_url]])]),
				p("label", null, [t[65] ||= C("Auth 环境变量", -1), i(p("input", {
					"onUpdate:modelValue": t[30] ||= (e) => z.value.auth_env = e,
					placeholder: "ORACLE_SALES_AUTH"
				}, null, 512), [[b, z.value.auth_env]])]),
				p("label", null, [t[67] ||= C("来源类型", -1), i(p("select", { "onUpdate:modelValue": t[31] ||= (e) => z.value.kind = e }, [...t[66] ||= [p("option", { value: "local" }, "本地", -1), p("option", { value: "remote" }, "远端", -1)]], 512), [[l, z.value.kind]])]),
				p("label", Dt, [i(p("input", {
					"onUpdate:modelValue": t[32] ||= (e) => z.value.enabled = e,
					type: "checkbox"
				}, null, 512), [[m, z.value.enabled]]), t[68] ||= C("启用来源", -1)]),
				p("button", {
					type: "button",
					class: "ui-button ui-button--primary",
					onClick: Wn
				}, v(H.value ? "保存修改" : "保存来源"), 1),
				H.value ? (n(), S("button", {
					key: 0,
					type: "button",
					class: "ui-link",
					onClick: t[33] ||= (e) => {
						H.value = null, z.value = {
							id: "",
							name: "",
							kind: "remote",
							base_url: "",
							auth_env: "",
							enabled: !0
						};
					}
				}, "新建来源")) : c("", !0)
			])], 64))])
		])) : Yt.value ? (n(), S("section", Ot, [p("header", null, [
			t[69] ||= p("div", null, [p("h2", { id: "salesJobsTitle" }, "任务回执"), p("p", null, "销售同步与上架任务按逐项结果展示，未知结果仍可重试。")], -1),
			p("button", {
				type: "button",
				class: "ui-button",
				disabled: Zt.value,
				onClick: Ln
			}, "刷新回执", 8, kt),
			p("button", {
				type: "button",
				class: "ui-button",
				onClick: $
			}, "关闭")
		]), p("div", At, [Zt.value ? (n(), S("p", jt, "正在读取任务回执…")) : Qt.value ? (n(), S("p", Mt, [C(v(Qt.value) + " ", 1), p("button", {
			type: "button",
			class: "ui-link",
			onClick: Ln
		}, "重试")])) : Xt.value.length ? c("", !0) : (n(), S("p", Nt, "暂无销售任务。")), (n(!0), S(u, null, a(Xt.value, (e) => (n(), S("article", { key: String(e.id) }, [
			p("strong", null, v(qn(e.action)) + " · " + v(Jn(e.status)), 1),
			p("span", null, [C("任务 " + v(e.task_id || e.id), 1), e.error_code ? (n(), S(u, { key: 0 }, [C(" · " + v(e.error_code), 1)], 64)) : c("", !0)]),
			e.error_message ? (n(), S("small", Pt, v(e.error_message), 1)) : c("", !0),
			e.result_summary ? (n(), S("pre", Ft, v(Yn(e.result_summary)), 1)) : c("", !0),
			Xn(e).length ? (n(), S("ul", It, [(n(!0), S(u, null, a(Xn(e), (t, r) => (n(), S("li", { key: `${String(e.id)}-${r}` }, [C("#" + v(t.id ?? "—") + " · " + v(Jn(String(t.status || ""))) + " · " + v(t.error_code || "完成"), 1), t.message ? (n(), S(u, { key: 0 }, [C("：" + v(t.message), 1)], 64)) : c("", !0)]))), 128))])) : c("", !0),
			e.task_id || e.run_id ? (n(), S("button", {
				key: 3,
				type: "button",
				class: "ui-link",
				onClick: (t) => Zn(e)
			}, "查看任务详情", 8, Lt)) : c("", !0)
		]))), 128))])])) : (n(), S("section", Rt, [p("header", null, [p("div", null, [t[70] ||= p("h2", { id: "salesEventsTitle" }, "条目历史", -1), p("p", null, v(tn.value?.email) + " · 销售条目 #" + v(tn.value?.id), 1)]), p("button", {
			type: "button",
			class: "ui-button",
			onClick: $
		}, "关闭")]), p("div", zt, [nn.value ? (n(), S("p", Bt, "正在读取条目历史…")) : rn.value ? (n(), S("p", Vt, [C(v(rn.value) + " ", 1), p("button", {
			type: "button",
			class: "ui-link",
			onClick: t[34] ||= (e) => tn.value && Rn(tn.value)
		}, "重试")])) : en.value.length ? c("", !0) : (n(), S("p", Ht, "暂无变更记录。")), (n(!0), S(u, null, a(en.value, (e) => (n(), S("article", { key: e.id }, [
			p("div", Ut, [p("strong", null, v(e.event), 1), p("time", null, v(vn(e.created_at)), 1)]),
			e.changes && Object.keys(e.changes).length ? (n(), S("dl", Wt, [(n(!0), S(u, null, a(e.changes, (e, t) => (n(), S("div", { key: String(t) }, [p("dt", null, v(t), 1), p("dd", null, v(typeof e == "object" && e ? JSON.stringify(e) : String(e ?? "—")), 1)]))), 128))])) : c("", !0),
			e.changes && Object.keys(e.changes).length ? (n(), S("details", Gt, [t[71] ||= p("summary", null, "原始变更数据", -1), p("pre", null, v(JSON.stringify(e.changes, null, 2)), 1)])) : c("", !0)
		]))), 128))])]))], 512)) : c("", !0)], 512)), [[re, k.value]]);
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
function O(e = oe) {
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
		async releaseItems(t) {
			return E(await e("/api/sales/items/release", D(t)), "items");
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
function Kt(e, t = {}) {
	let n = y(w, {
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
export { Kt as mountSales };
