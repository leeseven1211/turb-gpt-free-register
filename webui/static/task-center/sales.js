import { A as e, C as t, F as n, H as r, K as i, L as a, M as o, S as s, _ as c, a as l, c as ee, ct as u, d, g as f, h as p, i as m, j as h, l as g, m as _, n as te, o as v, pt as y, rt as b, s as ne, tt as x, ut as S, v as C, x as w } from "./_plugin-vue_export-helper-Hz__jxBW.js";
import { t as re } from "./ListPagination-ByHm9pcR.js";
import { t as ie } from "./TableState-s-z3Xbs6.js";
import { r as ae } from "./client-B5R_MNgP.js";
// src/features/sales/useSalesList.ts
function oe(e, t = () => {}, n = () => {}) {
	let r = b([]), i = x(0), a = x(1), o = x(20), s = x(""), c = x(null), l = x(""), ee = x(""), u = x({
		all: 0,
		for_sale: 0,
		listed: 0,
		sold: 0
	}), d = x(/* @__PURE__ */ new Set()), f = x(!1), p = x(""), m = x(!1), h = _(() => Math.max(1, Math.ceil(i.value / o.value))), g = 0;
	function te() {
		d.value = /* @__PURE__ */ new Set();
	}
	async function v() {
		if (!m.value) return;
		let t = ++g;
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
			if (t !== g) return;
			if (i.value = d.total, u.value = d.counts, a.value > h.value) {
				a.value = h.value, await v();
				return;
			}
			r.value = d.items;
		} catch (e) {
			if (t !== g) return;
			p.value = e instanceof Error ? e.message : "销售列表加载失败，请稍后重试。";
		} finally {
			t === g && (f.value = !1);
		}
	}
	function y(e) {
		s.value !== e && (s.value = e, a.value = 1, te(), v());
	}
	function ne(e, t) {
		let n = new Set(d.value);
		(t === void 0 ? n.has(e) : !t) ? n.delete(e) : n.add(e), d.value = n;
	}
	function S(e) {
		let t = new Set(d.value);
		r.value.forEach((n) => e ? t.add(n.id) : t.delete(n.id)), d.value = t;
	}
	async function C(r) {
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
	async function w(r) {
		let i = await e.releaseItems({ item_ids: r }), a = new Set(d.value);
		for (let e of i.items) e.status === "released" && !e.error_code ? a.delete(e.id) : a.add(e.id);
		d.value = a, n(i.items);
		let o = `已移出贩卖区 ${i.released_count} 项`;
		t(i.failed_count ? `${o}，失败 ${i.failed_count} 项` : o), await v();
	}
	function re(e) {
		let t = Math.min(h.value, Math.max(1, e));
		t !== a.value && (a.value = t, v());
	}
	function ie(e) {
		e !== o.value && (o.value = e, a.value = 1, v());
	}
	function ae(e) {
		m.value = e, e ? v() : (g++, f.value = !1);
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
		pages: h,
		selected: d,
		loading: f,
		error: p,
		visible: m,
		refresh: v,
		setVisible: ae,
		setStatus: y,
		toggle: ne,
		togglePage: S,
		clearSelection: te,
		changeStatus: C,
		releaseItems: w,
		setPage: re,
		setSize: ie
	};
}
// src/features/sales/SalesPage.vue?vue&type=script&setup=true&lang.ts
var se = {
	class: "sales-page",
	"aria-label": "贩卖区"
}, ce = ["inert"], le = { class: "sales-tabs-bar" }, ue = {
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
}, ze = { class: "sales-row-actions" }, Be = ["onClick"], Ve = ["data-release-item", "onClick"], He = ["aria-busy"], Ue = { class: "sales-dialog-body" }, We = {
	key: 0,
	class: "sales-notice sales-notice--warning",
	role: "alert"
}, Ge = ["disabled"], Ke = ["disabled"], qe = {
	key: 1,
	class: "sales-dialog",
	role: "dialog",
	"aria-modal": "true",
	"aria-labelledby": "salesListingTitle"
}, Je = { class: "sales-dialog-body" }, Ye = ["value"], Xe = {
	key: 0,
	class: "sales-notice sales-notice--warning"
}, Ze = ["value", "disabled"], Qe = ["disabled"], $e = {
	key: 2,
	class: "sales-dialog",
	role: "dialog",
	"aria-modal": "true",
	"aria-labelledby": "salesAddTitle"
}, et = { class: "sales-dialog-body" }, tt = ["value"], nt = ["disabled"], rt = {
	key: 3,
	class: "sales-dialog sales-dialog--wide",
	role: "dialog",
	"aria-modal": "true",
	"aria-labelledby": "salesManagementTitle"
}, it = { class: "sales-management-tabs" }, at = { class: "sales-dialog-body sales-management" }, ot = { class: "sales-config-list" }, st = {
	key: 0,
	class: "sales-error"
}, ct = { class: "sales-config-actions" }, lt = ["disabled", "onClick"], ut = ["disabled", "onClick"], dt = [
	"data-delete-shop",
	"disabled",
	"onClick"
], ft = ["aria-labelledby"], pt = ["id"], mt = {
	key: 0,
	class: "sales-error",
	role: "alert"
}, ht = { class: "sales-config-actions" }, gt = ["disabled"], _t = ["disabled"], vt = {
	key: 0,
	class: "sales-empty"
}, yt = { class: "sales-form-grid" }, bt = { class: "sales-check" }, xt = ["disabled"], St = { class: "sales-config-list" }, Ct = ["onClick"], wt = { class: "sales-form-grid" }, Tt = ["disabled"], Et = { class: "sales-check" }, Dt = {
	key: 4,
	class: "sales-dialog sales-dialog--wide",
	role: "dialog",
	"aria-modal": "true",
	"aria-labelledby": "salesJobsTitle"
}, Ot = ["disabled"], kt = { class: "sales-dialog-body sales-jobs" }, At = {
	key: 0,
	class: "sales-empty"
}, jt = {
	key: 1,
	class: "sales-notice sales-notice--warning",
	role: "alert"
}, Mt = {
	key: 2,
	class: "sales-empty"
}, Nt = { key: 0 }, Pt = { key: 1 }, Ft = { key: 2 }, It = ["onClick"], Lt = {
	key: 5,
	class: "sales-dialog sales-dialog--wide",
	role: "dialog",
	"aria-modal": "true",
	"aria-labelledby": "salesEventsTitle"
}, Rt = { class: "sales-dialog-body sales-events" }, zt = {
	key: 0,
	class: "sales-empty"
}, Bt = {
	key: 1,
	class: "sales-notice sales-notice--warning",
	role: "alert"
}, Vt = {
	key: 2,
	class: "sales-empty"
}, Ht = { class: "sales-event-head" }, Ut = {
	key: 0,
	class: "sales-event-changes"
}, Wt = {
	key: 1,
	class: "sales-event-raw"
}, T = /* @__PURE__ */ t({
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
		let b = t, ae = b.notify || ((e) => {}), T = x([]), E = x([]), D = x([]), O = x(!1), Gt = x(""), Kt = x(!1), k = x(b.initialVisible), qt = x(!1), Jt = x(!1), A = x("shops"), Yt = x(!1), Xt = x([]), Zt = x(!1), Qt = x(""), $t = x(!1), en = x([]), tn = x(null), nn = x(!1), rn = x(""), an = x([]), j = x(null), M = x(null), on = x(!1), N = x(null), P = x(!1), F = x(""), I = x(!1), L = x("local"), R = x(""), sn = x(!1), z = x({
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
			owner_id: b.executorId,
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
		}[e.sync_status] || "待确认", pn = (e, t) => e == null ? "—" : `${e.toFixed(2)} ${t}`, mn = (e) => pn(e.order_amount ?? (e.order_ref ? null : e.price ?? (e.status === "sold" ? null : e.product_price)), e.currency), hn = (e) => e.order_amount == null ? e.order_ref ? "订单金额待补全" : e.price == null ? e.status === "sold" ? "售出金额未记录" : e.product_price == null ? "尚未产生订单" : "商品价 · 尚未售出" : "标记价格" : "订单实付", gn = _(() => E.value.filter((e) => e.error_code && (J.shopId.value == null || J.shopId.value === e.id))), _n = (e) => e.error_code === "shop_auth_invalid" ? "商户授权已失效，请更新 Token 后检查连接，再重新同步。" : e.error_message || `同步失败（${e.error_code}）`, vn = (e) => e ? new Date(e).toLocaleString("zh-CN", { hour12: !1 }) : "尚未成功同步", yn = (e) => e === "sold" ? "success" : e === "listed" ? "active" : "neutral";
		_(() => J.items.value.filter((e) => J.selected.value.has(e.id)));
		let bn = _(() => {
			let e = E.value.find((e) => e.id === j.value);
			return e && e.owner_id !== b.executorId ? `当前执行端为 ${b.executorId}，店铺绑定 ${e.owner_id}；提交后由后端校验执行端权限。` : "";
		});
		function q(e) {
			ae(e);
		}
		let J = oe(b.api, (e) => q(e), (e) => {
			an.value = e.filter((e) => e.status === "failed" || !!e.error_code);
		}), xn = _(() => J.selected.value.size), Sn = _(() => J.items.value.length > 0 && J.items.value.every((e) => J.selected.value.has(e.id))), Cn = _(() => !!N.value || qt.value || Jt.value || Yt.value || $t.value || I.value), wn = 0, Y = 0, X = 0;
		async function Z() {
			let e = ++wn;
			O.value = !0, Gt.value = "";
			try {
				let [t, n] = await Promise.all([b.api.sources(), b.api.shops()]);
				if (e !== wn || !k.value) return;
				T.value = t.sources, E.value = n.shops, !L.value && T.value[0] && (L.value = T.value[0].id), Kt.value = !0;
			} catch (t) {
				e === wn && k.value && (Gt.value = t instanceof Error ? t.message : "销售配置加载失败，请重试。");
			} finally {
				e === wn && (O.value = !1);
			}
		}
		async function Tn(e) {
			if (D.value = [], M.value = null, e != null) try {
				D.value = (await b.api.products(e)).products;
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
			xn.value ? (K.value = document.activeElement, qt.value = !0, j.value = E.value.find((e) => e.enabled)?.id || E.value[0]?.id || null, j.value != null && Tn(j.value), Q()) : q("请先选择待售条目。");
		}
		async function jn() {
			if (j.value == null || M.value == null) q("请选择店铺和商品。");
			else {
				on.value = !0;
				try {
					let e = await b.api.listItems({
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
					let t = await b.api.addItems({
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
				q(`同步任务已受理：${(await b.api.syncShop(J.shopId.value, globalThis.crypto?.randomUUID?.() || `sync-${Date.now()}`)).task_id}`), await Z(), await J.refresh();
			} catch (e) {
				q(e instanceof Error ? e.message : "同步任务提交失败，请重试。");
			}
		}
		async function In(e) {
			try {
				q(`连接成功，已读取 ${(await b.api.checkShop(e)).product_count} 个商品。`), await Z();
			} catch (e) {
				q(e instanceof Error ? e.message : "店铺连接检查失败，请重试。");
			}
		}
		async function Ln() {
			K.value = document.activeElement, Yt.value = !0, Xt.value = [], Qt.value = "", Zt.value = !0;
			let e = ++Y;
			try {
				let t = await b.api.jobs();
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
				let n = await b.api.events(e.id);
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
				owner_id: b.executorId,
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
					let t = await b.api.deleteShop(e.id);
					V.value === e.id && Bn(), j.value === e.id && (j.value = null, D.value = [], M.value = null), J.shopId.value === e.id && (J.shopId.value = null, J.page.value = 1, J.clearSelection()), U.value = null, q(t.archived ? "店铺已移除，销售历史已保留。" : "店铺已删除。"), await Promise.all([Z(), J.refresh()]);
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
				await b.api.saveSource(t), q("来源已保存。"), await Z(), H.value = null, z.value = {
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
				owner_id: e.owner_id || b.executorId,
				sync_interval: Number(e.sync_interval ?? 60)
			};
			try {
				await b.api.saveShop(t), q("店铺已保存。"), await Z(), V.value = null, B.value = {
					name: "",
					platform: "liandong",
					base_url: "https://wzyp.cn",
					token_env: "",
					enabled: !1,
					owner_id: b.executorId,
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
			(n || r) && b.openTask?.(n, r);
		}
		return r(() => J.shopId.value, (e) => {
			e != null && Tn(e);
		}), r(() => J.query.value, () => {
			J.clearSelection(), J.page.value = 1;
		}), o(() => {
			document.addEventListener("keydown", Kn), k.value && (J.setVisible(!0), Z());
		}), r(k, (e) => {
			e && !Kt.value && Z(), e || (wn++, Y++, X++);
		}), h(() => document.removeEventListener("keydown", Kn)), te({
			setVisible: Dn,
			refresh: () => Promise.all([J.refresh(), Z()]),
			addAccounts: (e, t) => {
				L.value = e, R.value = t.join(","), I.value = !0, Q();
			},
			closeDialogs: $
		}), (e, t) => i((n(), C("section", se, [p("div", {
			ref_key: "workspace",
			ref: ln,
			class: "ui-list sales-workspace",
			inert: !!N.value
		}, [
			p("div", le, [p("div", ue, [(n(), C(d, null, a(un, ([e, t, n]) => p("button", {
				key: n,
				type: "button",
				role: "tab",
				"data-status": n,
				"aria-selected": u(J).status.value === e,
				class: S({ "is-active": u(J).status.value === e }),
				onClick: (t) => u(J).setStatus(e)
			}, [w(y(t), 1), p("span", null, y(u(J).counts.value[n]), 1)], 10, de)), 64))]), p("div", fe, [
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
			p("div", pe, [p("div", me, [
				p("span", he, y(u(J).total.value.toLocaleString()) + " 条", 1),
				i(p("input", {
					"onUpdate:modelValue": t[2] ||= (e) => u(J).query.value = e,
					class: "sales-search",
					type: "search",
					placeholder: "搜索邮箱、订单号或商品",
					"aria-label": "搜索销售条目",
					onKeyup: t[3] ||= ee((e) => {
						u(J).page.value = 1, u(J).refresh();
					}, ["enter"])
				}, null, 544), [[v, u(J).query.value]]),
				i(p("select", {
					"onUpdate:modelValue": t[4] ||= (e) => u(J).sourceId.value = e,
					"aria-label": "账号来源",
					onChange: t[5] ||= (e) => {
						u(J).page.value = 1, u(J).clearSelection(), u(J).refresh();
					}
				}, [t[35] ||= p("option", { value: "" }, "全部来源", -1), (n(!0), C(d, null, a(T.value, (e) => (n(), C("option", {
					key: e.id,
					value: e.id
				}, y(e.name), 9, ge))), 128))], 544), [[l, u(J).sourceId.value]]),
				i(p("select", {
					"onUpdate:modelValue": t[6] ||= (e) => u(J).shopId.value = e,
					"aria-label": "店铺",
					onChange: t[7] ||= (e) => {
						u(J).page.value = 1, u(J).clearSelection(), u(J).refresh();
					}
				}, [t[36] ||= p("option", { value: null }, "全部店铺", -1), (n(!0), C(d, null, a(E.value, (e) => (n(), C("option", {
					key: e.id,
					value: e.id
				}, y(e.name), 9, _e))), 128))], 544), [[l, u(J).shopId.value]]),
				xn.value ? (n(), C("div", ve, [
					p("span", ye, "已选 " + y(xn.value) + " 项", 1),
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
						onClick: t[8] ||= (e) => u(J).changeStatus("listed")
					}, "标记已上架"),
					p("button", {
						type: "button",
						class: "ui-button",
						"data-bulk-status": "sold",
						onClick: t[9] ||= (e) => u(J).changeStatus("sold")
					}, "标记已售出"),
					p("button", {
						type: "button",
						class: "ui-button",
						"data-bulk-status": "for_sale",
						onClick: t[10] ||= (e) => u(J).changeStatus("for_sale")
					}, "撤销售出"),
					p("button", {
						type: "button",
						class: "ui-button",
						"data-bulk-release": "",
						onClick: t[11] ||= (e) => Mn([...u(J).selected.value], e)
					}, "移出贩卖区")
				])) : c("", !0)
			]), p("div", be, [p("button", {
				type: "button",
				class: "ui-button ui-refresh-button",
				"data-sales-refresh": "",
				disabled: u(J).loading.value,
				onClick: En
			}, y(u(J).loading.value ? "刷新中…" : "刷新"), 9, xe), p("button", {
				type: "button",
				class: "ui-button",
				disabled: u(J).shopId.value == null,
				onClick: Fn
			}, "立即同步", 8, Se)])]),
			Gt.value ? (n(), C("div", Ce, [p("span", null, y(Gt.value), 1), p("button", {
				type: "button",
				class: "ui-link",
				disabled: O.value,
				onClick: Z
			}, "重试", 8, we)])) : c("", !0),
			an.value.length ? (n(), C("div", Te, [p("div", Ee, [t[37] ||= p("span", null, "以下条目处理失败，已保留勾选以便重试。", -1), p("button", {
				type: "button",
				class: "ui-link",
				"data-dismiss-receipts": "",
				onClick: t[12] ||= (e) => an.value = []
			}, "关闭")]), p("ul", De, [(n(!0), C(d, null, a(an.value, (e) => (n(), C("li", { key: e.id }, [
				w("#" + y(e.id) + " · " + y(e.status), 1),
				e.error_code ? (n(), C(d, { key: 0 }, [w(" · " + y(e.error_code), 1)], 64)) : c("", !0),
				e.message ? (n(), C(d, { key: 1 }, [w("：" + y(e.message), 1)], 64)) : c("", !0)
			]))), 128))])])) : c("", !0),
			(n(!0), C(d, null, a(gn.value, (e) => (n(), C("div", {
				key: e.id,
				class: "sales-sync-error",
				"data-shop-sync-error": e.id,
				role: "alert"
			}, [p("strong", null, y(e.name) + "：" + y(_n(e)), 1), p("span", null, "上次成功同步：" + y(vn(e.last_synced_at)) + "；列表保留上次确认的数据。", 1)], 8, Oe))), 128)),
			p("div", ke, [p("table", Ae, [p("thead", null, [p("tr", null, [
				p("th", je, [p("input", {
					type: "checkbox",
					checked: Sn.value,
					indeterminate: xn.value > 0 && !Sn.value,
					"aria-label": "选择当前页",
					onChange: On
				}, null, 40, Me)]),
				t[38] ||= p("th", null, "账号与来源", -1),
				t[39] ||= p("th", null, "销售状态", -1),
				t[40] ||= p("th", null, "店铺 / 商品", -1),
				t[41] ||= p("th", null, "订单与金额", -1),
				t[42] ||= p("th", null, "同步与归档", -1),
				t[43] ||= p("th", null, "操作", -1)
			])]), p("tbody", null, [u(J).loading.value || u(J).error.value || !u(J).items.value.length ? (n(), f(ie, {
				key: 0,
				colspan: 7,
				loading: u(J).loading.value,
				error: u(J).error.value,
				title: "暂无销售条目",
				text: "可从账号列表批量加入待售，或调整筛选条件。",
				"retry-label": "重试",
				onRetry: u(J).refresh
			}, null, 8, [
				"loading",
				"error",
				"onRetry"
			])) : (n(!0), C(d, { key: 1 }, a(u(J).items.value, (e) => (n(), C("tr", {
				key: e.id,
				class: S({ "is-selected": u(J).selected.value.has(e.id) })
			}, [
				p("td", Ne, [p("input", {
					"data-item-check": e.id,
					type: "checkbox",
					checked: u(J).selected.value.has(e.id),
					"aria-label": `选择销售条目 ${e.id}`,
					onChange: (t) => kn(e.id, t)
				}, null, 40, Pe)]),
				p("td", null, [p("strong", null, y(e.email), 1), p("small", null, y(e.source_id) + " · 账号 #" + y(e.account_id) + " · " + y(e.plan || "套餐未记录"), 1)]),
				p("td", null, [p("span", { class: S(["ui-badge", `ui-badge--${yn(e.status)}`]) }, y(dn(e.status)), 3), e.error_message ? (n(), C("small", Fe, y(e.error_message), 1)) : c("", !0)]),
				p("td", null, [p("strong", null, y(e.shop_name || "未上架"), 1), p("small", null, y(e.product_name || "尚未选择商品"), 1)]),
				p("td", null, [
					p("strong", null, y(mn(e)), 1),
					p("small", null, y(hn(e)), 1),
					e.order_ref ? (n(), C("small", Ie, y(e.order_ref), 1)) : c("", !0)
				]),
				p("td", null, [
					p("span", { class: S(["ui-badge", e.sync_status === "failed" ? "ui-badge--danger" : e.sync_status === "running" ? "ui-badge--active" : ""]) }, y(fn(e)), 3),
					e.archive_pending ? (n(), C("small", Le, "归档待办")) : c("", !0),
					e.archived ? (n(), C("small", Re, "来源已归档")) : c("", !0)
				]),
				p("td", null, [p("div", ze, [p("button", {
					type: "button",
					class: "ui-link",
					onClick: (t) => Rn(e)
				}, "历史", 8, Be), p("button", {
					type: "button",
					class: "ui-link",
					"data-release-item": e.id,
					onClick: (t) => Mn([e.id], t)
				}, "移出贩卖区", 8, Ve)])])
			], 2))), 128))])])]),
			s(re, {
				page: u(J).page.value,
				size: u(J).pageSize.value,
				pages: u(J).pages.value,
				total: u(J).total.value,
				busy: u(J).loading.value,
				"page-sizes": [
					20,
					50,
					100
				],
				label: "销售条目分页",
				"onUpdate:page": u(J).setPage,
				"onUpdate:size": u(J).setSize
			}, null, 8, [
				"page",
				"size",
				"pages",
				"total",
				"busy",
				"onUpdate:page",
				"onUpdate:size"
			])
		], 8, ce), Cn.value ? (n(), C("div", {
			key: 0,
			ref_key: "dialog",
			ref: cn,
			class: "sales-modal-backdrop",
			onClick: g($, ["self"])
		}, [N.value ? (n(), C("section", {
			key: 0,
			class: "sales-dialog",
			role: "alertdialog",
			"aria-modal": "true",
			"aria-labelledby": "salesReleaseTitle",
			"aria-describedby": "salesReleaseImpact",
			"aria-busy": P.value
		}, [
			p("header", null, [p("div", null, [t[44] ||= p("h2", { id: "salesReleaseTitle" }, "移出贩卖区", -1), p("p", null, "将 " + y(N.value.length) + " 个销售条目移出贩卖区。", 1)])]),
			p("div", Ue, [t[45] ||= p("div", { id: "salesReleaseImpact" }, "源账号、销售历史和原归档状态会保留。有关联库存的条目请先撤回平台库存。同店有活动销售任务时，请等任务结束再操作。已有成交或订单的条目无法移出。", -1), F.value ? (n(), C("div", We, y(F.value), 1)) : c("", !0)]),
			p("footer", null, [p("button", {
				type: "button",
				class: "ui-button",
				"data-cancel-release": "",
				disabled: P.value,
				onClick: $
			}, "取消", 8, Ge), p("button", {
				type: "button",
				class: "ui-button ui-button--primary",
				"data-confirm-release": "",
				disabled: P.value,
				onClick: Nn
			}, y(P.value ? "移出中…" : "确认移出"), 9, Ke)])
		], 8, He)) : qt.value ? (n(), C("section", qe, [
			p("header", null, [p("div", null, [t[46] ||= p("h2", { id: "salesListingTitle" }, "选择店铺商品", -1), p("p", null, "将 " + y(xn.value) + " 个销售条目提交为持久上架任务。", 1)]), p("button", {
				type: "button",
				class: "ui-button",
				onClick: $
			}, "关闭")]),
			p("div", Je, [
				p("label", null, [t[48] ||= w("店铺", -1), i(p("select", {
					"onUpdate:modelValue": t[13] ||= (e) => j.value = e,
					onChange: t[14] ||= (e) => Tn(j.value)
				}, [t[47] ||= p("option", { value: null }, "请选择", -1), (n(!0), C(d, null, a(E.value, (e) => (n(), C("option", {
					key: e.id,
					value: e.id
				}, y(e.name), 9, Ye))), 128))], 544), [[l, j.value]])]),
				bn.value ? (n(), C("p", Xe, y(bn.value), 1)) : c("", !0),
				p("label", null, [t[50] ||= w("商品", -1), i(p("select", { "onUpdate:modelValue": t[15] ||= (e) => M.value = e }, [t[49] ||= p("option", { value: null }, "请选择", -1), (n(!0), C(d, null, a(D.value, (e) => (n(), C("option", {
					key: e.id,
					value: e.id,
					disabled: e.status === "unavailable"
				}, y(e.name) + " · " + y(e.goods_key), 9, Ze))), 128))], 512), [[l, M.value]])])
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
			}, y(on.value ? "提交中…" : "提交上架"), 9, Qe)])
		])) : I.value ? (n(), C("section", $e, [
			p("header", null, [t[51] ||= p("div", null, [p("h2", { id: "salesAddTitle" }, "加入待售"), p("p", null, "只读取所选来源的账号摘要，不显示密码、Token 或完整交付材料。")], -1), p("button", {
				type: "button",
				class: "ui-button",
				onClick: $
			}, "关闭")]),
			p("div", et, [p("label", null, [t[52] ||= w("账号来源", -1), i(p("select", { "onUpdate:modelValue": t[16] ||= (e) => L.value = e }, [(n(!0), C(d, null, a(T.value, (e) => (n(), C("option", {
				key: e.id,
				value: e.id
			}, y(e.name), 9, tt))), 128))], 512), [[l, L.value]])]), p("label", null, [t[53] ||= w("账号 ID", -1), i(p("input", {
				"onUpdate:modelValue": t[17] ||= (e) => R.value = e,
				inputmode: "numeric",
				placeholder: "例如 1024,1025"
			}, null, 512), [[v, R.value]])])]),
			p("footer", null, [p("button", {
				type: "button",
				class: "ui-button",
				onClick: $
			}, "取消"), p("button", {
				type: "button",
				class: "ui-button ui-button--primary",
				disabled: sn.value,
				onClick: Pn
			}, y(sn.value ? "加入中…" : "加入待售"), 9, nt)])
		])) : Jt.value ? (n(), C("section", rt, [
			p("header", null, [t[54] ||= p("div", null, [p("h2", { id: "salesManagementTitle" }, "店铺与来源"), p("p", null, "这里只保存环境变量名称，不保存或展示真实 Token、授权码和交付资料。")], -1), p("button", {
				type: "button",
				class: "ui-button",
				onClick: $
			}, "关闭")]),
			p("div", it, [p("button", {
				type: "button",
				class: S({ "is-active": A.value === "shops" }),
				onClick: t[18] ||= (e) => A.value = "shops"
			}, "店铺", 2), p("button", {
				type: "button",
				class: S({ "is-active": A.value === "sources" }),
				onClick: t[19] ||= (e) => A.value = "sources"
			}, "账号来源", 2)]),
			p("div", at, [A.value === "shops" ? (n(), C(d, { key: 0 }, [p("div", ot, [(n(!0), C(d, null, a(E.value, (e) => (n(), C("article", { key: e.id }, [
				p("strong", null, y(e.name), 1),
				p("span", null, y(e.platform) + " · " + y(e.enabled ? "已启用" : "未启用") + " · " + y(e.token_env || "未配置环境变量") + " · Token " + y(e.token_configured ? "已配置" : "缺失"), 1),
				e.error_code ? (n(), C("span", st, y(_n(e)), 1)) : c("", !0),
				p("span", null, "上次成功同步：" + y(vn(e.last_synced_at)), 1),
				p("div", ct, [
					p("button", {
						type: "button",
						class: "ui-link",
						disabled: W.value,
						onClick: (t) => zn(e)
					}, "编辑", 8, lt),
					p("button", {
						type: "button",
						class: "ui-link",
						disabled: W.value,
						onClick: (t) => In(e.id)
					}, "检查连接", 8, ut),
					p("button", {
						type: "button",
						class: "ui-link sales-delete-action",
						"data-delete-shop": e.id,
						disabled: W.value,
						onClick: (t) => Vn(e)
					}, "删除", 8, dt)
				]),
				U.value?.id === e.id ? (n(), C("div", {
					key: 1,
					class: "sales-delete-confirm",
					role: "alertdialog",
					"aria-labelledby": `deleteShopTitle-${e.id}`
				}, [
					p("strong", { id: `deleteShopTitle-${e.id}` }, "删除店铺“" + y(e.name) + "”？", 9, pt),
					t[55] ||= p("p", null, "空店铺将直接删除；已有销售记录的店铺会移出列表并停止同步，历史记录继续保留。店铺平台上的商品和库存不会被删除。", -1),
					G.value ? (n(), C("p", mt, y(G.value), 1)) : c("", !0),
					p("div", ht, [p("button", {
						type: "button",
						class: "ui-button",
						"data-cancel-delete-shop": "",
						disabled: W.value,
						onClick: t[20] ||= (e) => {
							U.value = null, G.value = "";
						}
					}, "取消", 8, gt), p("button", {
						type: "button",
						class: "ui-button sales-delete-action",
						"data-confirm-delete-shop": "",
						disabled: W.value,
						onClick: Hn
					}, y(W.value ? "删除中…" : "确认删除"), 9, _t)])
				], 8, ft)) : c("", !0)
			]))), 128)), E.value.length ? c("", !0) : (n(), C("p", vt, "还没有店铺配置。"))]), p("div", yt, [
				p("label", null, [t[56] ||= w("店铺名称", -1), i(p("input", { "onUpdate:modelValue": t[21] ||= (e) => B.value.name = e }, null, 512), [[v, B.value.name]])]),
				p("label", null, [t[57] ||= w("Token 环境变量", -1), i(p("input", {
					"onUpdate:modelValue": t[22] ||= (e) => B.value.token_env = e,
					placeholder: "LIANDONG_TOKEN"
				}, null, 512), [[v, B.value.token_env]])]),
				p("label", null, [t[58] ||= w("基础地址", -1), i(p("input", { "onUpdate:modelValue": t[23] ||= (e) => B.value.base_url = e }, null, 512), [[v, B.value.base_url]])]),
				p("label", null, [t[59] ||= w("执行端", -1), i(p("input", { "onUpdate:modelValue": t[24] ||= (e) => B.value.owner_id = e }, null, 512), [[v, B.value.owner_id]])]),
				p("label", null, [t[60] ||= w("同步周期（秒）", -1), i(p("input", {
					"onUpdate:modelValue": t[25] ||= (e) => B.value.sync_interval = e,
					type: "number",
					min: "1",
					step: "1"
				}, null, 512), [[
					v,
					B.value.sync_interval,
					void 0,
					{ number: !0 }
				]])]),
				p("label", bt, [i(p("input", {
					"onUpdate:modelValue": t[26] ||= (e) => B.value.enabled = e,
					type: "checkbox"
				}, null, 512), [[m, B.value.enabled]]), t[61] ||= w("启用店铺", -1)]),
				p("button", {
					type: "button",
					class: "ui-button ui-button--primary",
					disabled: W.value,
					onClick: Gn
				}, y(V.value ? "保存修改" : "保存店铺"), 9, xt),
				V.value ? (n(), C("button", {
					key: 0,
					type: "button",
					class: "ui-link",
					onClick: Bn
				}, "新建店铺")) : c("", !0)
			])], 64)) : (n(), C(d, { key: 1 }, [p("div", St, [(n(!0), C(d, null, a(T.value, (e) => (n(), C("article", { key: e.id }, [
				p("strong", null, y(e.name), 1),
				p("span", null, y(e.id) + " · " + y(e.kind === "remote" ? "远端" : "本地") + " · " + y(e.enabled ? "已启用" : "未启用") + " · Auth " + y(e.auth_configured ? "已配置" : "缺失"), 1),
				p("button", {
					type: "button",
					class: "ui-link",
					onClick: (t) => Un(e)
				}, "编辑", 8, Ct)
			]))), 128))]), p("div", wt, [
				p("label", null, [t[62] ||= w("来源 ID", -1), i(p("input", {
					"onUpdate:modelValue": t[27] ||= (e) => z.value.id = e,
					placeholder: "oracle",
					disabled: !!H.value
				}, null, 8, Tt), [[v, z.value.id]])]),
				p("label", null, [t[63] ||= w("来源名称", -1), i(p("input", { "onUpdate:modelValue": t[28] ||= (e) => z.value.name = e }, null, 512), [[v, z.value.name]])]),
				p("label", null, [t[64] ||= w("基础地址", -1), i(p("input", { "onUpdate:modelValue": t[29] ||= (e) => z.value.base_url = e }, null, 512), [[v, z.value.base_url]])]),
				p("label", null, [t[65] ||= w("Auth 环境变量", -1), i(p("input", {
					"onUpdate:modelValue": t[30] ||= (e) => z.value.auth_env = e,
					placeholder: "ORACLE_SALES_AUTH"
				}, null, 512), [[v, z.value.auth_env]])]),
				p("label", null, [t[67] ||= w("来源类型", -1), i(p("select", { "onUpdate:modelValue": t[31] ||= (e) => z.value.kind = e }, [...t[66] ||= [p("option", { value: "local" }, "本地", -1), p("option", { value: "remote" }, "远端", -1)]], 512), [[l, z.value.kind]])]),
				p("label", Et, [i(p("input", {
					"onUpdate:modelValue": t[32] ||= (e) => z.value.enabled = e,
					type: "checkbox"
				}, null, 512), [[m, z.value.enabled]]), t[68] ||= w("启用来源", -1)]),
				p("button", {
					type: "button",
					class: "ui-button ui-button--primary",
					onClick: Wn
				}, y(H.value ? "保存修改" : "保存来源"), 1),
				H.value ? (n(), C("button", {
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
		])) : Yt.value ? (n(), C("section", Dt, [p("header", null, [
			t[69] ||= p("div", null, [p("h2", { id: "salesJobsTitle" }, "任务回执"), p("p", null, "销售同步与上架任务按逐项结果展示，未知结果仍可重试。")], -1),
			p("button", {
				type: "button",
				class: "ui-button",
				disabled: Zt.value,
				onClick: Ln
			}, "刷新回执", 8, Ot),
			p("button", {
				type: "button",
				class: "ui-button",
				onClick: $
			}, "关闭")
		]), p("div", kt, [Zt.value ? (n(), C("p", At, "正在读取任务回执…")) : Qt.value ? (n(), C("p", jt, [w(y(Qt.value) + " ", 1), p("button", {
			type: "button",
			class: "ui-link",
			onClick: Ln
		}, "重试")])) : Xt.value.length ? c("", !0) : (n(), C("p", Mt, "暂无销售任务。")), (n(!0), C(d, null, a(Xt.value, (e) => (n(), C("article", { key: String(e.id) }, [
			p("strong", null, y(qn(e.action)) + " · " + y(Jn(e.status)), 1),
			p("span", null, [w("任务 " + y(e.task_id || e.id), 1), e.error_code ? (n(), C(d, { key: 0 }, [w(" · " + y(e.error_code), 1)], 64)) : c("", !0)]),
			e.error_message ? (n(), C("small", Nt, y(e.error_message), 1)) : c("", !0),
			e.result_summary ? (n(), C("pre", Pt, y(Yn(e.result_summary)), 1)) : c("", !0),
			Xn(e).length ? (n(), C("ul", Ft, [(n(!0), C(d, null, a(Xn(e), (t, r) => (n(), C("li", { key: `${String(e.id)}-${r}` }, [w("#" + y(t.id ?? "—") + " · " + y(Jn(String(t.status || ""))) + " · " + y(t.error_code || "完成"), 1), t.message ? (n(), C(d, { key: 0 }, [w("：" + y(t.message), 1)], 64)) : c("", !0)]))), 128))])) : c("", !0),
			e.task_id || e.run_id ? (n(), C("button", {
				key: 3,
				type: "button",
				class: "ui-link",
				onClick: (t) => Zn(e)
			}, "查看任务详情", 8, It)) : c("", !0)
		]))), 128))])])) : (n(), C("section", Lt, [p("header", null, [p("div", null, [t[70] ||= p("h2", { id: "salesEventsTitle" }, "条目历史", -1), p("p", null, y(tn.value?.email) + " · 销售条目 #" + y(tn.value?.id), 1)]), p("button", {
			type: "button",
			class: "ui-button",
			onClick: $
		}, "关闭")]), p("div", Rt, [nn.value ? (n(), C("p", zt, "正在读取条目历史…")) : rn.value ? (n(), C("p", Bt, [w(y(rn.value) + " ", 1), p("button", {
			type: "button",
			class: "ui-link",
			onClick: t[34] ||= (e) => tn.value && Rn(tn.value)
		}, "重试")])) : en.value.length ? c("", !0) : (n(), C("p", Vt, "暂无变更记录。")), (n(!0), C(d, null, a(en.value, (e) => (n(), C("article", { key: e.id }, [
			p("div", Ht, [p("strong", null, y(e.event), 1), p("time", null, y(vn(e.created_at)), 1)]),
			e.changes && Object.keys(e.changes).length ? (n(), C("dl", Ut, [(n(!0), C(d, null, a(e.changes, (e, t) => (n(), C("div", { key: String(t) }, [p("dt", null, y(t), 1), p("dd", null, y(typeof e == "object" && e ? JSON.stringify(e) : String(e ?? "—")), 1)]))), 128))])) : c("", !0),
			e.changes && Object.keys(e.changes).length ? (n(), C("details", Wt, [t[71] ||= p("summary", null, "原始变更数据", -1), p("pre", null, y(JSON.stringify(e.changes, null, 2)), 1)])) : c("", !0)
		]))), 128))])]))], 512)) : c("", !0)], 512)), [[ne, k.value]]);
	}
});
// src/api/sales.ts
function E(e) {
	if (!e || typeof e != "object" || Array.isArray(e)) throw Error("销售接口返回格式无效");
	return e;
}
function D(e, t) {
	let n = E(e);
	if (n.ok !== !0) throw Error(typeof n.error == "string" ? n.error : "销售接口返回失败");
	if (t && !Array.isArray(n[t])) throw Error("销售接口返回格式无效");
	return n;
}
function O(e) {
	return {
		method: "POST",
		headers: { "Content-Type": "application/json" },
		body: JSON.stringify(e)
	};
}
function Gt(e = ae) {
	return {
		async list(t) {
			return D(await e(`/api/sales/items?${new URLSearchParams(Object.entries(t).filter(([, e]) => e != null && e !== "").map(([e, t]) => [e, String(t)]))}`));
		},
		async sources() {
			return D(await e("/api/sales/sources"), "sources");
		},
		async shops() {
			return D(await e("/api/sales/shops"), "shops");
		},
		async products(t) {
			return D(await e(`/api/sales/shops/${encodeURIComponent(t)}/products`), "products");
		},
		async addItems(t) {
			return D(await e("/api/sales/items/add", O(t)), "items");
		},
		async changeStatus(t) {
			return D(await e("/api/sales/items/status", O(t)), "items");
		},
		async releaseItems(t) {
			return D(await e("/api/sales/items/release", O(t)), "items");
		},
		async listItems(t) {
			return D(await e("/api/sales/list", O(t)));
		},
		async checkShop(t) {
			return D(await e(`/api/sales/shops/${encodeURIComponent(t)}/check`, O({})));
		},
		async syncShop(t, n) {
			return D(await e(`/api/sales/shops/${encodeURIComponent(t)}/sync`, O(n ? { request_key: n } : {})));
		},
		async jobs() {
			return D(await e("/api/sales/jobs"), "jobs");
		},
		async events(t) {
			return D(await e(`/api/sales/items/${encodeURIComponent(t)}/events`), "events");
		},
		async saveSource(t) {
			return D(await e("/api/sales/sources", O(t)));
		},
		async saveShop(t) {
			return D(await e("/api/sales/shops", O(t)));
		},
		async deleteShop(t) {
			return D(await e(`/api/sales/shops/${encodeURIComponent(t)}`, { method: "DELETE" }));
		}
	};
}
// src/sales.ts
function Kt(e, t = {}) {
	let n = te(T, {
		api: t.api || Gt(),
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
