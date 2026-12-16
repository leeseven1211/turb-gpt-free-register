import { $ as e, A as t, C as n, F as r, K as i, L as a, M as o, R as s, S as c, U as l, _ as u, a as d, at as f, c as p, d as m, ft as h, g, h as _, ht as v, i as y, j as b, l as x, m as S, n as C, nt as w, o as T, q as E, s as D, ut as O, v as k, x as A } from "./_plugin-vue_export-helper-BjR0h-zT.js";
import { t as j } from "./ListPagination-tUD_RcyW.js";
import { n as M } from "./usePageScroll-LtKp46lw.js";
import { r as N } from "./client-CRe32H5F.js";
// src/features/sales/salesPresentation.ts
function P(e) {
	return e.error_code === "shop_auth_invalid" ? "商户授权已失效，请更新 Token 后检查连接，再重新同步。" : e.error_message || `同步失败（${e.error_code}）`;
}
function F(e) {
	return e ? new Date(e).toLocaleString("zh-CN", { hour12: !1 }) : "尚未成功同步";
}
function I(e) {
	return {
		sync: "同步店铺",
		list: "上架商品",
		sales_sync: "销售同步"
	}[e] || e || "销售任务";
}
function L(e) {
	return {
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
	}[e] || e || "待确认";
}
function R(e) {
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
function z(e) {
	let t = e && typeof e == "object" ? e : {}, n = t.result_summary;
	return n && typeof n == "object" && !Array.isArray(n) && Array.isArray(n.items) ? n.items : Array.isArray(n) ? n : Array.isArray(t.items) ? t.items : [];
}
// src/features/sales/SalesBanners.vue?vue&type=script&setup=true&lang.ts
var B = {
	key: 0,
	class: "ui-list-feedback is-error sales-meta-error",
	"data-sales-meta-error": "",
	role: "alert"
}, V = ["disabled"], H = {
	key: 1,
	class: "ui-list-feedback is-error sales-receipt-banner",
	"data-sales-batch-receipts": "",
	role: "alert"
}, ee = { class: "sales-receipt-head" }, te = { class: "sales-receipt-list" }, ne = ["data-shop-sync-error"], re = /* @__PURE__ */ n({
	__name: "SalesBanners",
	props: {
		metaError: {},
		metaLoading: { type: Boolean },
		batchReceipts: {},
		syncErrors: {}
	},
	emits: ["retryMeta", "dismissReceipts"],
	setup(e, { emit: t }) {
		let n = t;
		return (t, i) => (r(), k(m, null, [
			e.metaError ? (r(), k("div", B, [_("span", null, v(e.metaError), 1), _("button", {
				type: "button",
				class: "ui-link",
				disabled: e.metaLoading,
				onClick: i[0] ||= (e) => n("retryMeta")
			}, "重试", 8, V)])) : u("", !0),
			e.batchReceipts.length ? (r(), k("div", H, [_("div", ee, [i[2] ||= _("span", null, "以下条目处理失败，已保留勾选以便重试。", -1), _("button", {
				type: "button",
				class: "ui-link",
				"data-dismiss-receipts": "",
				onClick: i[1] ||= (e) => n("dismissReceipts")
			}, " 关闭 ")]), _("ul", te, [(r(!0), k(m, null, a(e.batchReceipts, (e) => (r(), k("li", { key: e.id }, [
				A(" #" + v(e.id) + " · " + v(e.status) + " ", 1),
				e.error_code ? (r(), k(m, { key: 0 }, [A(" · " + v(e.error_code), 1)], 64)) : u("", !0),
				e.message ? (r(), k(m, { key: 1 }, [A("：" + v(e.message), 1)], 64)) : u("", !0)
			]))), 128))])])) : u("", !0),
			(r(!0), k(m, null, a(e.syncErrors, (e) => (r(), k("div", {
				key: e.id,
				class: "sales-sync-error",
				"data-shop-sync-error": e.id,
				role: "alert"
			}, [_("strong", null, v(e.name) + "：" + v(O(P)(e)), 1), _("span", null, "上次成功同步：" + v(O(F)(e.last_synced_at)) + "；列表保留上次确认的数据。", 1)], 8, ne))), 128))
		], 64));
	}
}), U = {
	class: "sales-dialog",
	role: "dialog",
	"aria-modal": "true",
	"aria-labelledby": "salesAddTitle"
}, W = { class: "sales-dialog-body" }, G = ["value"], K = ["value"], q = ["value"], J = ["disabled"], Y = /* @__PURE__ */ n({
	__name: "SalesAddDialog",
	props: {
		sources: {},
		sourceId: {},
		accountIds: {},
		busy: { type: Boolean }
	},
	emits: [
		"update:sourceId",
		"update:accountIds",
		"submit",
		"close"
	],
	setup(e, { emit: t }) {
		let n = t;
		return (t, i) => (r(), k("section", U, [
			_("header", null, [i[5] ||= _("div", null, [_("h2", { id: "salesAddTitle" }, "加入待售"), _("p", null, "只读取所选来源的账号摘要，不显示密码、Token 或完整交付材料。")], -1), _("button", {
				type: "button",
				class: "ui-button",
				onClick: i[0] ||= (e) => n("close")
			}, "关闭")]),
			_("div", W, [_("label", null, [i[6] ||= A(" 账号来源 ", -1), _("select", {
				value: e.sourceId,
				onChange: i[1] ||= (e) => n("update:sourceId", e.target.value)
			}, [(r(!0), k(m, null, a(e.sources, (e) => (r(), k("option", {
				key: e.id,
				value: e.id
			}, v(e.name), 9, K))), 128))], 40, G)]), _("label", null, [i[7] ||= A(" 账号 ID ", -1), _("input", {
				value: e.accountIds,
				inputmode: "numeric",
				placeholder: "例如 1024,1025",
				onInput: i[2] ||= (e) => n("update:accountIds", e.target.value)
			}, null, 40, q)])]),
			_("footer", null, [_("button", {
				type: "button",
				class: "ui-button",
				onClick: i[3] ||= (e) => n("close")
			}, "取消"), _("button", {
				type: "button",
				class: "ui-button ui-button--primary",
				disabled: e.busy,
				onClick: i[4] ||= (e) => n("submit")
			}, v(e.busy ? "加入中…" : "加入待售"), 9, J)])
		]));
	}
}), X = {
	class: "sales-dialog sales-dialog--wide",
	role: "dialog",
	"aria-modal": "true",
	"aria-labelledby": "salesEventsTitle"
}, ie = { class: "sales-dialog-body sales-events" }, ae = {
	key: 0,
	class: "sales-empty"
}, oe = {
	key: 1,
	class: "sales-notice sales-notice--warning",
	role: "alert"
}, se = {
	key: 2,
	class: "sales-empty"
}, ce = { class: "sales-event-head" }, le = {
	key: 0,
	class: "sales-event-changes"
}, ue = {
	key: 1,
	class: "sales-event-raw"
}, de = /* @__PURE__ */ n({
	__name: "SalesEventsDialog",
	props: {
		item: {},
		events: {},
		loading: { type: Boolean },
		error: {}
	},
	emits: ["retry", "close"],
	setup(e, { emit: t }) {
		let n = t;
		return (t, i) => (r(), k("section", X, [_("header", null, [_("div", null, [i[2] ||= _("h2", { id: "salesEventsTitle" }, "条目历史", -1), _("p", null, v(e.item?.email) + " · 销售条目 #" + v(e.item?.id), 1)]), _("button", {
			type: "button",
			class: "ui-button",
			onClick: i[0] ||= (e) => n("close")
		}, "关闭")]), _("div", ie, [e.loading ? (r(), k("p", ae, "正在读取条目历史…")) : e.error ? (r(), k("p", oe, [A(v(e.error) + " ", 1), _("button", {
			type: "button",
			class: "ui-link",
			onClick: i[1] ||= (e) => n("retry")
		}, "重试")])) : e.events.length ? u("", !0) : (r(), k("p", se, "暂无变更记录。")), (r(!0), k(m, null, a(e.events, (e) => (r(), k("article", { key: e.id }, [
			_("div", ce, [_("strong", null, v(e.event), 1), _("time", null, v(O(F)(e.created_at)), 1)]),
			e.changes && Object.keys(e.changes).length ? (r(), k("dl", le, [(r(!0), k(m, null, a(e.changes, (e, t) => (r(), k("div", { key: String(t) }, [_("dt", null, v(t), 1), _("dd", null, v(typeof e == "object" && e ? JSON.stringify(e) : String(e ?? "—")), 1)]))), 128))])) : u("", !0),
			e.changes && Object.keys(e.changes).length ? (r(), k("details", ue, [i[3] ||= _("summary", null, "原始变更数据", -1), _("pre", null, v(JSON.stringify(e.changes, null, 2)), 1)])) : u("", !0)
		]))), 128))])]));
	}
}), fe = {
	class: "sales-dialog sales-dialog--wide",
	role: "dialog",
	"aria-modal": "true",
	"aria-labelledby": "salesJobsTitle"
}, pe = ["disabled"], me = { class: "sales-dialog-body sales-jobs" }, he = {
	key: 0,
	class: "sales-empty"
}, ge = {
	key: 1,
	class: "sales-notice sales-notice--warning",
	role: "alert"
}, _e = {
	key: 2,
	class: "sales-empty"
}, ve = { key: 0 }, ye = { key: 1 }, be = { key: 2 }, xe = ["onClick"], Se = /* @__PURE__ */ n({
	__name: "SalesJobsDialog",
	props: {
		jobs: {},
		loading: { type: Boolean },
		error: {}
	},
	emits: [
		"refresh",
		"close",
		"openTask"
	],
	setup(e, { emit: t }) {
		let n = t;
		function i(e) {
			let t = e && typeof e == "object" ? e : {}, r = String(t.task_id || ""), i = t.run_id == null ? void 0 : String(t.run_id);
			(r || i) && n("openTask", r, i);
		}
		return (t, o) => (r(), k("section", fe, [_("header", null, [
			o[3] ||= _("div", null, [_("h2", { id: "salesJobsTitle" }, "任务回执"), _("p", null, "销售同步与上架任务按逐项结果展示，未知结果仍可重试。")], -1),
			_("button", {
				type: "button",
				class: "ui-button",
				disabled: e.loading,
				onClick: o[0] ||= (e) => n("refresh")
			}, "刷新回执", 8, pe),
			_("button", {
				type: "button",
				class: "ui-button",
				onClick: o[1] ||= (e) => n("close")
			}, "关闭")
		]), _("div", me, [e.loading ? (r(), k("p", he, "正在读取任务回执…")) : e.error ? (r(), k("p", ge, [A(v(e.error) + " ", 1), _("button", {
			type: "button",
			class: "ui-link",
			onClick: o[2] ||= (e) => n("refresh")
		}, "重试")])) : e.jobs.length ? u("", !0) : (r(), k("p", _e, "暂无销售任务。")), (r(!0), k(m, null, a(e.jobs, (e) => (r(), k("article", { key: String(e.id) }, [
			_("strong", null, v(O(I)(e.action)) + " · " + v(O(L)(e.status)), 1),
			_("span", null, [A(" 任务 " + v(e.task_id || e.id) + " ", 1), e.error_code ? (r(), k(m, { key: 0 }, [A(" · " + v(e.error_code), 1)], 64)) : u("", !0)]),
			e.error_message ? (r(), k("small", ve, v(e.error_message), 1)) : u("", !0),
			e.result_summary ? (r(), k("pre", ye, v(O(R)(e.result_summary)), 1)) : u("", !0),
			O(z)(e).length ? (r(), k("ul", be, [(r(!0), k(m, null, a(O(z)(e), (t, n) => (r(), k("li", { key: `${String(e.id)}-${n}` }, [A(" #" + v(t.id ?? "—") + " · " + v(O(L)(String(t.status || ""))) + " · " + v(t.error_code || "完成") + " ", 1), t.message ? (r(), k(m, { key: 0 }, [A("：" + v(t.message), 1)], 64)) : u("", !0)]))), 128))])) : u("", !0),
			e.task_id || e.run_id ? (r(), k("button", {
				key: 3,
				type: "button",
				class: "ui-link",
				onClick: (t) => i(e)
			}, " 查看任务详情 ", 8, xe)) : u("", !0)
		]))), 128))])]));
	}
}), Ce = {
	class: "sales-dialog",
	role: "dialog",
	"aria-modal": "true",
	"aria-labelledby": "salesListingTitle"
}, we = { class: "sales-dialog-body" }, Te = ["value"], Ee = ["value"], De = {
	key: 0,
	class: "sales-notice sales-notice--warning"
}, Oe = ["value"], ke = ["value", "disabled"], Ae = ["disabled"], je = /* @__PURE__ */ n({
	__name: "SalesListingDialog",
	props: {
		selectedCount: {},
		shops: {},
		products: {},
		shopId: {},
		productId: {},
		executorId: {},
		busy: { type: Boolean }
	},
	emits: [
		"update:shopId",
		"update:productId",
		"submit",
		"close"
	],
	setup(e, { emit: t }) {
		let n = e, i = t, o = S(() => {
			let e = n.shops.find((e) => e.id === n.shopId);
			return e && e.owner_id !== n.executorId ? `当前执行端为 ${n.executorId}，店铺绑定 ${e.owner_id}；提交后由后端校验执行端权限。` : "";
		});
		function s(e) {
			let t = e.target.value;
			i("update:shopId", t === "" ? null : Number(t));
		}
		function c(e) {
			let t = e.target.value;
			i("update:productId", t === "" ? null : Number(t));
		}
		return (t, n) => (r(), k("section", Ce, [
			_("header", null, [_("div", null, [n[3] ||= _("h2", { id: "salesListingTitle" }, "选择店铺商品", -1), _("p", null, "将 " + v(e.selectedCount) + " 个销售条目提交为持久上架任务。", 1)]), _("button", {
				type: "button",
				class: "ui-button",
				onClick: n[0] ||= (e) => i("close")
			}, "关闭")]),
			_("div", we, [
				_("label", null, [n[5] ||= A(" 店铺 ", -1), _("select", {
					value: e.shopId ?? "",
					onChange: s
				}, [n[4] ||= _("option", { value: "" }, "请选择", -1), (r(!0), k(m, null, a(e.shops, (e) => (r(), k("option", {
					key: e.id,
					value: e.id
				}, v(e.name), 9, Ee))), 128))], 40, Te)]),
				o.value ? (r(), k("p", De, v(o.value), 1)) : u("", !0),
				_("label", null, [n[7] ||= A(" 商品 ", -1), _("select", {
					value: e.productId ?? "",
					onChange: c
				}, [n[6] ||= _("option", { value: "" }, "请选择", -1), (r(!0), k(m, null, a(e.products, (e) => (r(), k("option", {
					key: e.id,
					value: e.id,
					disabled: e.status === "unavailable"
				}, v(e.name) + " · " + v(e.goods_key), 9, ke))), 128))], 40, Oe)])
			]),
			_("footer", null, [_("button", {
				type: "button",
				class: "ui-button",
				onClick: n[1] ||= (e) => i("close")
			}, "取消"), _("button", {
				type: "button",
				class: "ui-button ui-button--primary",
				"data-listing-submit": "",
				disabled: e.busy,
				onClick: n[2] ||= (e) => i("submit")
			}, v(e.busy ? "提交中…" : "提交上架"), 9, Ae)])
		]));
	}
}), Me = { class: "sales-config-list" }, Ne = {
	key: 0,
	class: "sales-error"
}, Pe = { class: "sales-config-actions" }, Fe = ["disabled", "onClick"], Ie = ["disabled", "onClick"], Le = [
	"data-delete-shop",
	"disabled",
	"onClick"
], Re = ["aria-labelledby"], ze = ["id"], Be = {
	key: 0,
	class: "sales-error",
	role: "alert"
}, Ve = { class: "sales-config-actions" }, He = ["disabled"], Ue = ["disabled"], We = {
	key: 0,
	class: "sales-empty"
}, Ge = { class: "sales-form-grid" }, Ke = { class: "sales-check" }, qe = ["disabled"], Je = /* @__PURE__ */ n({
	__name: "SalesShopsTab",
	props: {
		api: {},
		shops: {},
		executorId: {},
		deleteBusy: { type: Boolean },
		notify: { type: Function }
	},
	emits: [
		"update:deleteBusy",
		"metaChanged",
		"shopDeleted"
	],
	setup(e, { emit: t }) {
		let n = e, i = t, o = w(null), s = w(null), c = w(""), l = w(d());
		function d() {
			return {
				name: "",
				platform: "liandong",
				base_url: "https://wzyp.cn",
				token_env: "",
				enabled: !1,
				owner_id: n.executorId,
				sync_interval: 60
			};
		}
		function f(e) {
			o.value = e.id, l.value = { ...e };
		}
		function p() {
			o.value = null, l.value = d();
		}
		function h(e) {
			s.value = e, c.value = "";
		}
		async function g(e) {
			try {
				let t = await n.api.checkShop(e);
				n.notify(`连接成功，已读取 ${t.product_count} 个商品。`), i("metaChanged");
			} catch (e) {
				n.notify(e instanceof Error ? e.message : "店铺连接检查失败，请重试。");
			}
		}
		async function b() {
			let e = s.value;
			if (e && !n.deleteBusy) {
				i("update:deleteBusy", !0), c.value = "";
				try {
					let t = await n.api.deleteShop(e.id);
					o.value === e.id && p(), s.value = null, n.notify(t.archived ? "店铺已移除，销售历史已保留。" : "店铺已删除。"), i("shopDeleted", e.id);
				} catch (e) {
					c.value = e instanceof Error ? e.message : "店铺删除失败，请重试。";
				} finally {
					i("update:deleteBusy", !1);
				}
			}
		}
		async function x() {
			if (!l.value.name) {
				n.notify("请填写店铺名称。");
				return;
			}
			let e = l.value, t = {
				id: o.value || e.id,
				name: e.name,
				platform: e.platform || "liandong",
				base_url: e.base_url || "https://wzyp.cn",
				token_env: e.token_env || "",
				enabled: e.enabled === !0,
				owner_id: e.owner_id || n.executorId,
				sync_interval: Number(e.sync_interval ?? 60)
			};
			try {
				await n.api.saveShop(t), n.notify("店铺已保存。"), i("metaChanged"), p();
			} catch (e) {
				n.notify(e instanceof Error ? e.message : "店铺保存失败，请重试。");
			}
		}
		return (t, n) => (r(), k(m, null, [_("div", Me, [(r(!0), k(m, null, a(e.shops, (t) => (r(), k("article", { key: t.id }, [
			_("strong", null, v(t.name), 1),
			_("span", null, v(t.platform) + " · " + v(t.enabled ? "已启用" : "未启用") + " · " + v(t.token_env || "未配置环境变量") + " · Token " + v(t.token_configured ? "已配置" : "缺失"), 1),
			t.error_code ? (r(), k("span", Ne, v(O(P)(t)), 1)) : u("", !0),
			_("span", null, "上次成功同步：" + v(O(F)(t.last_synced_at)), 1),
			_("div", Pe, [
				_("button", {
					type: "button",
					class: "ui-link",
					disabled: e.deleteBusy,
					onClick: (e) => f(t)
				}, "编辑", 8, Fe),
				_("button", {
					type: "button",
					class: "ui-link",
					disabled: e.deleteBusy,
					onClick: (e) => g(t.id)
				}, " 检查连接 ", 8, Ie),
				_("button", {
					type: "button",
					class: "ui-link sales-delete-action",
					"data-delete-shop": t.id,
					disabled: e.deleteBusy,
					onClick: (e) => h(t)
				}, " 删除 ", 8, Le)
			]),
			s.value?.id === t.id ? (r(), k("div", {
				key: 1,
				class: "sales-delete-confirm",
				role: "alertdialog",
				"aria-labelledby": `deleteShopTitle-${t.id}`
			}, [
				_("strong", { id: `deleteShopTitle-${t.id}` }, "删除店铺“" + v(t.name) + "”？", 9, ze),
				n[7] ||= _("p", null, " 空店铺将直接删除；已有销售记录的店铺会移出列表并停止同步，历史记录继续保留。店铺平台上的商品和库存不会被删除。 ", -1),
				c.value ? (r(), k("p", Be, v(c.value), 1)) : u("", !0),
				_("div", Ve, [_("button", {
					type: "button",
					class: "ui-button",
					"data-cancel-delete-shop": "",
					disabled: e.deleteBusy,
					onClick: n[0] ||= (e) => {
						s.value = null, c.value = "";
					}
				}, " 取消 ", 8, He), _("button", {
					type: "button",
					class: "ui-button sales-delete-action",
					"data-confirm-delete-shop": "",
					disabled: e.deleteBusy,
					onClick: b
				}, v(e.deleteBusy ? "删除中…" : "确认删除"), 9, Ue)])
			], 8, Re)) : u("", !0)
		]))), 128)), e.shops.length ? u("", !0) : (r(), k("p", We, "还没有店铺配置。"))]), _("div", Ge, [
			_("label", null, [n[8] ||= A("店铺名称", -1), E(_("input", { "onUpdate:modelValue": n[1] ||= (e) => l.value.name = e }, null, 512), [[T, l.value.name]])]),
			_("label", null, [n[9] ||= A("Token 环境变量", -1), E(_("input", {
				"onUpdate:modelValue": n[2] ||= (e) => l.value.token_env = e,
				placeholder: "LIANDONG_TOKEN"
			}, null, 512), [[T, l.value.token_env]])]),
			_("label", null, [n[10] ||= A("基础地址", -1), E(_("input", { "onUpdate:modelValue": n[3] ||= (e) => l.value.base_url = e }, null, 512), [[T, l.value.base_url]])]),
			_("label", null, [n[11] ||= A("执行端", -1), E(_("input", { "onUpdate:modelValue": n[4] ||= (e) => l.value.owner_id = e }, null, 512), [[T, l.value.owner_id]])]),
			_("label", null, [n[12] ||= A(" 同步周期（秒） ", -1), E(_("input", {
				"onUpdate:modelValue": n[5] ||= (e) => l.value.sync_interval = e,
				type: "number",
				min: "1",
				step: "1"
			}, null, 512), [[
				T,
				l.value.sync_interval,
				void 0,
				{ number: !0 }
			]])]),
			_("label", Ke, [E(_("input", {
				"onUpdate:modelValue": n[6] ||= (e) => l.value.enabled = e,
				type: "checkbox"
			}, null, 512), [[y, l.value.enabled]]), n[13] ||= A("启用店铺", -1)]),
			_("button", {
				type: "button",
				class: "ui-button ui-button--primary",
				disabled: e.deleteBusy,
				onClick: x
			}, v(o.value ? "保存修改" : "保存店铺"), 9, qe),
			o.value ? (r(), k("button", {
				key: 0,
				type: "button",
				class: "ui-link",
				onClick: p
			}, "新建店铺")) : u("", !0)
		])], 64));
	}
}), Ye = { class: "sales-config-list" }, Xe = ["onClick"], Ze = { class: "sales-form-grid" }, Qe = ["disabled"], $e = { class: "sales-check" }, et = /* @__PURE__ */ n({
	__name: "SalesSourcesTab",
	props: {
		api: {},
		sources: {},
		notify: { type: Function }
	},
	emits: ["metaChanged"],
	setup(e, { emit: t }) {
		let n = e, i = t, o = w(null), s = w(c());
		function c() {
			return {
				id: "",
				name: "",
				kind: "remote",
				base_url: "",
				auth_env: "",
				enabled: !0
			};
		}
		function l(e) {
			o.value = e.id, s.value = { ...e };
		}
		function f() {
			o.value = null, s.value = c();
		}
		async function p() {
			if (!s.value.id || !s.value.name) {
				n.notify("请填写来源 ID 和名称。");
				return;
			}
			let e = s.value, t = {
				id: o.value || e.id,
				name: e.name,
				kind: e.kind,
				base_url: e.base_url || "",
				auth_env: e.auth_env || "",
				enabled: e.enabled !== !1
			};
			try {
				await n.api.saveSource(t), n.notify("来源已保存。"), i("metaChanged"), f();
			} catch (e) {
				n.notify(e instanceof Error ? e.message : "来源保存失败，请重试。");
			}
		}
		return (t, n) => (r(), k(m, null, [_("div", Ye, [(r(!0), k(m, null, a(e.sources, (e) => (r(), k("article", { key: e.id }, [
			_("strong", null, v(e.name), 1),
			_("span", null, v(e.id) + " · " + v(e.kind === "remote" ? "远端" : "本地") + " · " + v(e.enabled ? "已启用" : "未启用") + " · Auth " + v(e.auth_configured ? "已配置" : "缺失"), 1),
			_("button", {
				type: "button",
				class: "ui-link",
				onClick: (t) => l(e)
			}, "编辑", 8, Xe)
		]))), 128))]), _("div", Ze, [
			_("label", null, [n[6] ||= A(" 来源 ID ", -1), E(_("input", {
				"onUpdate:modelValue": n[0] ||= (e) => s.value.id = e,
				placeholder: "oracle",
				disabled: !!o.value
			}, null, 8, Qe), [[T, s.value.id]])]),
			_("label", null, [n[7] ||= A("来源名称", -1), E(_("input", { "onUpdate:modelValue": n[1] ||= (e) => s.value.name = e }, null, 512), [[T, s.value.name]])]),
			_("label", null, [n[8] ||= A("基础地址", -1), E(_("input", { "onUpdate:modelValue": n[2] ||= (e) => s.value.base_url = e }, null, 512), [[T, s.value.base_url]])]),
			_("label", null, [n[9] ||= A("Auth 环境变量", -1), E(_("input", {
				"onUpdate:modelValue": n[3] ||= (e) => s.value.auth_env = e,
				placeholder: "ORACLE_SALES_AUTH"
			}, null, 512), [[T, s.value.auth_env]])]),
			_("label", null, [n[11] ||= A(" 来源类型 ", -1), E(_("select", { "onUpdate:modelValue": n[4] ||= (e) => s.value.kind = e }, [...n[10] ||= [_("option", { value: "local" }, "本地", -1), _("option", { value: "remote" }, "远端", -1)]], 512), [[d, s.value.kind]])]),
			_("label", $e, [E(_("input", {
				"onUpdate:modelValue": n[5] ||= (e) => s.value.enabled = e,
				type: "checkbox"
			}, null, 512), [[y, s.value.enabled]]), n[12] ||= A("启用来源", -1)]),
			_("button", {
				type: "button",
				class: "ui-button ui-button--primary",
				onClick: p
			}, v(o.value ? "保存修改" : "保存来源"), 1),
			o.value ? (r(), k("button", {
				key: 0,
				type: "button",
				class: "ui-link",
				onClick: f
			}, "新建来源")) : u("", !0)
		])], 64));
	}
}), tt = {
	class: "sales-dialog sales-dialog--wide",
	role: "dialog",
	"aria-modal": "true",
	"aria-labelledby": "salesManagementTitle"
}, nt = { class: "sales-management-tabs" }, rt = { class: "sales-dialog-body sales-management" }, it = /* @__PURE__ */ n({
	__name: "SalesManagementDialog",
	props: {
		api: {},
		tab: {},
		shops: {},
		sources: {},
		executorId: {},
		deleteBusy: { type: Boolean },
		notify: { type: Function }
	},
	emits: [
		"update:tab",
		"update:deleteBusy",
		"metaChanged",
		"shopDeleted",
		"close"
	],
	setup(e, { emit: t }) {
		let n = t;
		return (t, i) => (r(), k("section", tt, [
			_("header", null, [i[7] ||= _("div", null, [_("h2", { id: "salesManagementTitle" }, "店铺与来源"), _("p", null, "这里只保存环境变量名称，不保存或展示真实 Token、授权码和交付资料。")], -1), _("button", {
				type: "button",
				class: "ui-button",
				onClick: i[0] ||= (e) => n("close")
			}, "关闭")]),
			_("div", nt, [_("button", {
				type: "button",
				class: h({ "is-active": e.tab === "shops" }),
				onClick: i[1] ||= (e) => n("update:tab", "shops")
			}, " 店铺 ", 2), _("button", {
				type: "button",
				class: h({ "is-active": e.tab === "sources" }),
				onClick: i[2] ||= (e) => n("update:tab", "sources")
			}, " 账号来源 ", 2)]),
			_("div", rt, [e.tab === "shops" ? (r(), g(Je, {
				key: 0,
				api: e.api,
				shops: e.shops,
				"executor-id": e.executorId,
				"delete-busy": e.deleteBusy,
				notify: e.notify,
				"onUpdate:deleteBusy": i[3] ||= (e) => n("update:deleteBusy", e),
				onMetaChanged: i[4] ||= (e) => n("metaChanged"),
				onShopDeleted: i[5] ||= (e) => n("shopDeleted", e)
			}, null, 8, [
				"api",
				"shops",
				"executor-id",
				"delete-busy",
				"notify"
			])) : (r(), g(et, {
				key: 1,
				api: e.api,
				sources: e.sources,
				notify: e.notify,
				onMetaChanged: i[6] ||= (e) => n("metaChanged")
			}, null, 8, [
				"api",
				"sources",
				"notify"
			]))])
		]));
	}
}), at = ["aria-busy"], ot = { class: "sales-dialog-body" }, st = {
	key: 0,
	class: "sales-notice sales-notice--warning",
	role: "alert"
}, ct = ["disabled"], lt = ["disabled"], ut = /* @__PURE__ */ n({
	__name: "SalesReleaseDialog",
	props: {
		count: {},
		busy: { type: Boolean },
		error: {}
	},
	emits: ["cancel", "confirm"],
	setup(e, { emit: t }) {
		let n = t;
		return (t, i) => (r(), k("section", {
			class: "sales-dialog",
			role: "alertdialog",
			"aria-modal": "true",
			"aria-labelledby": "salesReleaseTitle",
			"aria-describedby": "salesReleaseImpact",
			"aria-busy": e.busy
		}, [
			_("header", null, [_("div", null, [i[2] ||= _("h2", { id: "salesReleaseTitle" }, "移出贩卖区", -1), _("p", null, "将 " + v(e.count) + " 个销售条目移出贩卖区。", 1)])]),
			_("div", ot, [i[3] ||= _("div", { id: "salesReleaseImpact" }, " 源账号、销售历史和原归档状态会保留。有关联库存的条目请先撤回平台库存。同店有活动销售任务时，请等任务结束再操作。已有成交或订单的条目无法移出。 ", -1), e.error ? (r(), k("div", st, v(e.error), 1)) : u("", !0)]),
			_("footer", null, [_("button", {
				type: "button",
				class: "ui-button",
				"data-cancel-release": "",
				disabled: e.busy,
				onClick: i[0] ||= (e) => n("cancel")
			}, " 取消 ", 8, ct), _("button", {
				type: "button",
				class: "ui-button ui-button--primary",
				"data-confirm-release": "",
				disabled: e.busy,
				onClick: i[1] ||= (e) => n("confirm")
			}, v(e.busy ? "移出中…" : "确认移出"), 9, lt)])
		], 8, at));
	}
}), dt = /* @__PURE__ */ n({
	__name: "SalesDialogHost",
	props: {
		api: {},
		executorId: {},
		selectedCount: {},
		listingProductId: {},
		addSourceId: {},
		dialogs: {},
		meta: {},
		notify: { type: Function }
	},
	emits: [
		"update:listingProductId",
		"update:addSourceId",
		"shopDeleted",
		"openTask"
	],
	setup(e, { expose: t, emit: n }) {
		let i = n, a = w(null);
		return t({ root: a }), (t, n) => e.dialogs.dialogOpen.value ? (r(), k("div", {
			key: 0,
			ref_key: "root",
			ref: a,
			class: "sales-modal-backdrop",
			onClick: n[5] ||= x((...t) => e.dialogs.closeDialogs && e.dialogs.closeDialogs(...t), ["self"])
		}, [e.dialogs.releaseIds.value ? (r(), g(ut, {
			key: 0,
			count: e.dialogs.releaseIds.value.length,
			busy: e.dialogs.releaseBusy.value,
			error: e.dialogs.releaseError.value,
			onCancel: e.dialogs.closeDialogs,
			onConfirm: e.dialogs.submitRelease
		}, null, 8, [
			"count",
			"busy",
			"error",
			"onCancel",
			"onConfirm"
		])) : e.dialogs.listingOpen.value ? (r(), g(je, {
			key: 1,
			"selected-count": e.selectedCount,
			shops: e.meta.shops.value,
			products: e.meta.products.value,
			"shop-id": e.dialogs.listingShopId.value,
			"product-id": e.listingProductId,
			"executor-id": e.executorId,
			busy: e.dialogs.listingBusy.value,
			"onUpdate:shopId": e.dialogs.onListingShopChange,
			"onUpdate:productId": n[0] ||= (e) => i("update:listingProductId", e),
			onSubmit: e.dialogs.submitListing,
			onClose: e.dialogs.closeDialogs
		}, null, 8, [
			"selected-count",
			"shops",
			"products",
			"shop-id",
			"product-id",
			"executor-id",
			"busy",
			"onUpdate:shopId",
			"onSubmit",
			"onClose"
		])) : e.dialogs.addOpen.value ? (r(), g(Y, {
			key: 2,
			sources: e.meta.sources.value,
			"source-id": e.addSourceId,
			"account-ids": e.dialogs.addAccountIds.value,
			busy: e.dialogs.addBusy.value,
			"onUpdate:sourceId": n[1] ||= (e) => i("update:addSourceId", e),
			"onUpdate:accountIds": e.dialogs.setAddAccountIds,
			onSubmit: e.dialogs.submitAdd,
			onClose: e.dialogs.closeDialogs
		}, null, 8, [
			"sources",
			"source-id",
			"account-ids",
			"busy",
			"onUpdate:accountIds",
			"onSubmit",
			"onClose"
		])) : e.dialogs.managementOpen.value ? (r(), g(it, {
			key: 3,
			tab: e.dialogs.managementTab.value,
			"delete-busy": e.dialogs.deleteBusy.value,
			api: e.api,
			shops: e.meta.shops.value,
			sources: e.meta.sources.value,
			"executor-id": e.executorId,
			notify: e.notify,
			"onUpdate:tab": e.dialogs.setManagementTab,
			"onUpdate:deleteBusy": e.dialogs.setDeleteBusy,
			onMetaChanged: e.meta.loadMeta,
			onShopDeleted: n[2] ||= (e) => i("shopDeleted", e),
			onClose: e.dialogs.closeDialogs
		}, null, 8, [
			"tab",
			"delete-busy",
			"api",
			"shops",
			"sources",
			"executor-id",
			"notify",
			"onUpdate:tab",
			"onUpdate:deleteBusy",
			"onMetaChanged",
			"onClose"
		])) : e.dialogs.jobsOpen.value ? (r(), g(Se, {
			key: 4,
			jobs: e.dialogs.jobs.value,
			loading: e.dialogs.jobsLoading.value,
			error: e.dialogs.jobsError.value,
			onRefresh: e.dialogs.openJobs,
			onClose: e.dialogs.closeDialogs,
			onOpenTask: n[3] ||= (e, t) => i("openTask", e, t)
		}, null, 8, [
			"jobs",
			"loading",
			"error",
			"onRefresh",
			"onClose"
		])) : (r(), g(de, {
			key: 5,
			item: e.dialogs.eventsItem.value,
			events: e.dialogs.events.value,
			loading: e.dialogs.eventsLoading.value,
			error: e.dialogs.eventsError.value,
			onRetry: n[4] ||= (t) => e.dialogs.eventsItem.value && e.dialogs.openEvents(e.dialogs.eventsItem.value),
			onClose: e.dialogs.closeDialogs
		}, null, 8, [
			"item",
			"events",
			"loading",
			"error",
			"onClose"
		]))], 512)) : u("", !0);
	}
}), ft = { class: "sales-tabs-bar" }, pt = {
	class: "sales-tabs",
	role: "tablist",
	"aria-label": "销售状态"
}, mt = [
	"data-status",
	"aria-selected",
	"onClick"
], ht = { class: "ui-list-toolbar sales-toolbar" }, gt = { class: "ui-list-toolbar__main" }, _t = { class: "ui-list-count" }, vt = ["value"], yt = ["value"], bt = /* @__PURE__ */ n({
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
		], c = S({
			get: () => n.query,
			set: (e) => i("update:query", e)
		}), l = S({
			get: () => n.sourceId,
			set: (e) => i("update:sourceId", e)
		}), u = S({
			get: () => n.shopId,
			set: (e) => i("update:shopId", e)
		});
		return (t, n) => (r(), k(m, null, [_("div", ft, [_("div", pt, [(r(), k(m, null, a(o, ([t, n, r]) => _("button", {
			key: r,
			type: "button",
			role: "tab",
			"data-status": r,
			"aria-selected": e.status === t,
			class: h({ "is-active": e.status === t }),
			onClick: (e) => i("status", t)
		}, [A(v(n), 1), _("span", null, v(e.counts[r]), 1)], 10, mt)), 64))]), s(t.$slots, "head-actions")]), _("div", ht, [_("div", gt, [
			_("span", _t, v(e.total.toLocaleString()) + " 条", 1),
			E(_("input", {
				"onUpdate:modelValue": n[0] ||= (e) => c.value = e,
				class: "sales-search",
				type: "search",
				placeholder: "搜索邮箱、订单号或商品",
				"aria-label": "搜索销售条目",
				onKeyup: n[1] ||= p((e) => i("search"), ["enter"])
			}, null, 544), [[T, c.value]]),
			E(_("select", {
				"onUpdate:modelValue": n[2] ||= (e) => l.value = e,
				"aria-label": "账号来源"
			}, [n[4] ||= _("option", { value: "" }, "全部来源", -1), (r(!0), k(m, null, a(e.sources, (e) => (r(), k("option", {
				key: e.id,
				value: e.id
			}, v(e.name), 9, vt))), 128))], 512), [[d, l.value]]),
			E(_("select", {
				"onUpdate:modelValue": n[3] ||= (e) => u.value = e,
				"aria-label": "店铺"
			}, [n[5] ||= _("option", { value: null }, "全部店铺", -1), (r(!0), k(m, null, a(e.shops, (e) => (r(), k("option", {
				key: e.id,
				value: e.id
			}, v(e.name), 9, yt))), 128))], 512), [[d, u.value]]),
			s(t.$slots, "bulk-actions")
		]), s(t.$slots, "actions")])], 64));
	}
}), xt = { class: "ui-table-scroll" }, St = { class: "ui-table ui-table--sticky-end sales-table" }, Ct = { class: "ui-col-check" }, wt = ["checked", "indeterminate"], Tt = { class: "ui-col-check" }, Et = [
	"data-item-check",
	"checked",
	"aria-label",
	"onChange"
], Dt = {
	key: 0,
	class: "sales-error"
}, Ot = { key: 0 }, kt = {
	key: 0,
	class: "sales-warning"
}, At = {
	key: 1,
	class: "sales-muted"
}, jt = { class: "sales-row-actions" }, Mt = ["onClick"], Nt = ["data-release-item", "onClick"], Pt = /* @__PURE__ */ n({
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
		let n = e, i = t, o = S(() => n.selected.size), s = S(() => n.items.length > 0 && n.items.every((e) => n.selected.has(e.id))), c = (e) => ({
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
		}[e.sync_status] || "待确认", d = (e, t) => e == null ? "—" : `${e.toFixed(2)} ${t}`, f = (e) => d(e.order_amount ?? (e.order_ref ? null : e.price ?? (e.status === "sold" ? null : e.product_price)), e.currency), p = (e) => e.order_amount == null ? e.order_ref ? "订单金额待补全" : e.price == null ? e.status === "sold" ? "售出金额未记录" : e.product_price == null ? "尚未产生订单" : "商品价 · 尚未售出" : "标记价格" : "订单实付", y = (e) => e === "sold" ? "success" : e === "listed" ? "active" : "neutral";
		return (t, n) => (r(), k("div", xt, [_("table", St, [_("thead", null, [_("tr", null, [
			_("th", Ct, [_("input", {
				type: "checkbox",
				checked: s.value,
				indeterminate: o.value > 0 && !s.value,
				"aria-label": "选择当前页",
				onChange: n[0] ||= (e) => i("selectPage", e.target.checked)
			}, null, 40, wt)]),
			n[2] ||= _("th", null, "账号与来源", -1),
			n[3] ||= _("th", null, "销售状态", -1),
			n[4] ||= _("th", null, "店铺 / 商品", -1),
			n[5] ||= _("th", null, "订单与金额", -1),
			n[6] ||= _("th", null, "同步与归档", -1),
			n[7] ||= _("th", null, "操作", -1)
		])]), _("tbody", null, [e.loading || e.error || !e.items.length ? (r(), g(M, {
			key: 0,
			colspan: 7,
			loading: e.loading,
			error: e.error,
			title: "暂无销售条目",
			text: "可从账号列表批量加入待售，或调整筛选条件。",
			"retry-label": "重试",
			onRetry: n[1] ||= (e) => i("retry")
		}, null, 8, ["loading", "error"])) : (r(!0), k(m, { key: 1 }, a(e.items, (t) => (r(), k("tr", {
			key: t.id,
			class: h({ "is-selected": e.selected.has(t.id) })
		}, [
			_("td", Tt, [_("input", {
				"data-item-check": t.id,
				type: "checkbox",
				checked: e.selected.has(t.id),
				"aria-label": `选择销售条目 ${t.id}`,
				onChange: (e) => i("select", t.id, e.target.checked)
			}, null, 40, Et)]),
			_("td", null, [_("strong", null, v(t.email), 1), _("small", null, v(t.source_id) + " · 账号 #" + v(t.account_id) + " · " + v(t.plan || "套餐未记录"), 1)]),
			_("td", null, [_("span", { class: h(["ui-badge", `ui-badge--${y(t.status)}`]) }, v(c(t.status)), 3), t.error_message ? (r(), k("small", Dt, v(t.error_message), 1)) : u("", !0)]),
			_("td", null, [_("strong", null, v(t.shop_name || "未上架"), 1), _("small", null, v(t.product_name || "尚未选择商品"), 1)]),
			_("td", null, [
				_("strong", null, v(f(t)), 1),
				_("small", null, v(p(t)), 1),
				t.order_ref ? (r(), k("small", Ot, v(t.order_ref), 1)) : u("", !0)
			]),
			_("td", null, [
				_("span", { class: h(["ui-badge", t.sync_status === "failed" ? "ui-badge--danger" : t.sync_status === "running" ? "ui-badge--active" : ""]) }, v(l(t)), 3),
				t.archive_pending ? (r(), k("small", kt, "归档待办")) : u("", !0),
				t.archived ? (r(), k("small", At, "来源已归档")) : u("", !0)
			]),
			_("td", null, [_("div", jt, [_("button", {
				type: "button",
				class: "ui-link",
				onClick: (e) => i("history", t)
			}, "历史", 8, Mt), _("button", {
				type: "button",
				class: "ui-link",
				"data-release-item": t.id,
				onClick: (e) => i("release", t.id, e)
			}, " 移出贩卖区 ", 8, Nt)])])
		], 2))), 128))])])]));
	}
});
// src/features/sales/useSalesDialogs.ts
function Ft(e) {
	let n = w(!1), r = w(!1), i = w("shops"), a = w(!1), o = w([]), s = w(!1), c = w(""), l = w(!1), u = w([]), d = w(null), f = w(!1), p = w(""), m = w(null), h = w(!1), g = w(null), _ = w(!1), v = w(""), y = w(!1), b = w(""), x = w(!1), C = w(!1), T = w(null), E = 0, D = 0, O = S(() => !!g.value || n.value || r.value || a.value || l.value || y.value);
	async function k() {
		await new Promise((e) => requestAnimationFrame(e)), e.dialog.value?.querySelector("button,input,select")?.focus();
	}
	function A() {
		if (C.value || _.value) return;
		let i = T.value;
		g.value ? (g.value = null, v.value = "", t(() => {
			(i?.isConnected ? i : e.workspace.value?.querySelector("[data-sales-refresh]"))?.focus({ preventScroll: !0 });
		})) : i?.focus({ preventScroll: !0 }), n.value = !1, r.value = !1, a.value = !1, l.value = !1, y.value = !1, E++, D++, T.value = null;
	}
	function j() {
		e.selectedIds.value.size ? (T.value = document.activeElement, n.value = !0, m.value = e.shops.value.find((e) => e.enabled)?.id || e.shops.value[0]?.id || null, m.value != null && e.loadProducts(m.value), k()) : e.notify("请先选择待售条目。");
	}
	function M(t) {
		m.value = t, e.loadProducts(t);
	}
	async function N() {
		if (m.value == null || e.listingProductId.value == null) e.notify("请选择店铺和商品。");
		else {
			h.value = !0;
			try {
				let t = await e.api.listItems({
					shop_id: m.value,
					product_id: e.listingProductId.value,
					item_ids: [...e.selectedIds.value],
					request_key: globalThis.crypto?.randomUUID?.() || `sales-${Date.now()}`
				});
				e.clearSelection(), n.value = !1, e.notify(`上架任务已受理：${t.task_id}`), await e.refreshList();
			} catch (t) {
				e.notify(t instanceof Error ? t.message : "上架任务提交失败，请重试。");
			} finally {
				h.value = !1;
			}
		}
	}
	function P(e, t) {
		e.length && !O.value && (T.value = t.currentTarget, g.value = [...e], v.value = "", k());
	}
	async function F() {
		if (g.value && !_.value) {
			_.value = !0, v.value = "";
			try {
				await e.releaseItems(g.value);
			} catch (e) {
				v.value = e instanceof TypeError ? "网络请求失败，请重试。" : e instanceof Error ? e.message : "移出请求失败，请重试。";
				return;
			} finally {
				_.value = !1;
			}
			A();
		}
	}
	async function I() {
		let t = b.value.split(/[,\s，]+/).map((e) => Number(e)).filter((e) => Number.isSafeInteger(e) && e > 0);
		if (!e.addSourceId.value || !t.length) e.notify("请输入账号 ID，并选择账号来源。");
		else {
			x.value = !0;
			try {
				let n = await e.api.addItems({
					source_id: e.addSourceId.value,
					account_ids: [...new Set(t)]
				});
				y.value = !1, b.value = "", e.notify(n.failed_count ? `已加入 ${n.success_count} 个，失败 ${n.failed_count} 个` : `已加入 ${n.success_count} 个`), await e.refreshList();
			} catch (t) {
				e.notify(t instanceof Error ? t.message : "加入待售失败，请重试。");
			} finally {
				x.value = !1;
			}
		}
	}
	async function L() {
		T.value = document.activeElement, a.value = !0, o.value = [], c.value = "", s.value = !0;
		let t = ++E;
		try {
			let n = await e.api.jobs();
			t === E && (o.value = n.jobs);
		} catch (e) {
			t === E && (c.value = e instanceof Error ? e.message : "任务回执加载失败，请重试。");
		} finally {
			t === E && (s.value = !1);
		}
		k();
	}
	async function R(t) {
		T.value = document.activeElement, d.value = t, l.value = !0, u.value = [], p.value = "", f.value = !0;
		let n = ++D;
		try {
			let r = await e.api.events(t.id);
			n === D && (u.value = r.events);
		} catch (e) {
			n === D && (p.value = e instanceof Error ? e.message : "历史记录加载失败，请重试。");
		} finally {
			n === D && (f.value = !1);
		}
		k();
	}
	function z() {
		E++, D++;
	}
	function B(e) {
		b.value = e;
	}
	function V(e) {
		i.value = e;
	}
	function H(e) {
		C.value = e;
	}
	return {
		listingOpen: n,
		managementOpen: r,
		managementTab: i,
		jobsOpen: a,
		jobs: o,
		jobsLoading: s,
		jobsError: c,
		eventsOpen: l,
		events: u,
		eventsItem: d,
		eventsLoading: f,
		eventsError: p,
		listingShopId: m,
		listingBusy: h,
		releaseIds: g,
		releaseBusy: _,
		releaseError: v,
		addOpen: y,
		addAccountIds: b,
		addBusy: x,
		deleteBusy: C,
		dialogOpen: O,
		focusDialog: k,
		closeDialogs: A,
		openListing: j,
		onListingShopChange: M,
		submitListing: N,
		openRelease: P,
		submitRelease: F,
		submitAdd: I,
		openJobs: L,
		openEvents: R,
		resetDialogGenerations: z,
		setAddAccountIds: B,
		setManagementTab: V,
		setDeleteBusy: H
	};
}
// src/api/salesListRead.ts
function Z(e, t) {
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
function It(t, n = () => {}, r = () => {}) {
	let i = f([]), a = w(0), o = w(1), s = w(20), c = w(""), l = w(null), u = w(""), d = w(""), p = w(""), m = w({
		all: 0,
		for_sale: 0,
		listed: 0,
		sold: 0
	}), h = w(/* @__PURE__ */ new Set()), g = w(!1), _ = w(""), v = w(!1), y = S(() => Math.max(1, Math.ceil(a.value / s.value))), b = 0, x = 0;
	function C() {
		h.value = /* @__PURE__ */ new Set();
	}
	function T() {
		let e = ++x;
		return b++, g.value = v.value, _.value = "", Promise.resolve().then(() => {
			if (e === x && v.value) return M();
		});
	}
	function E(e) {
		p.value = e;
	}
	function D() {
		return d.value !== p.value && C(), d.value = p.value, o.value = 1, T();
	}
	function O() {
		return o.value = 1, C(), T();
	}
	function k(e) {
		if (u.value !== e) return u.value = e, O();
	}
	function A(e) {
		if (l.value !== e) return l.value = e, O();
	}
	function j(e) {
		l.value === e && (l.value = null, o.value = 1, C(), b++, x++, g.value = !1);
	}
	async function M() {
		x++, await N(!0);
	}
	async function N(e) {
		if (!v.value) return;
		let n = ++b;
		g.value = !0, _.value = "";
		try {
			let r = await Z(t, {
				page: o.value,
				pageSize: s.value,
				filters: {
					status: c.value,
					shopId: l.value,
					sourceId: u.value,
					q: d.value
				}
			});
			if (n !== b) return;
			if (a.value = r.total, m.value = r.counts, o.value > y.value) {
				o.value = y.value, e ? await N(!1) : (i.value = [], _.value = "列表数据持续变化，页码已调整，请刷新后重试。");
				return;
			}
			i.value = r.items;
		} catch (e) {
			if (n !== b) return;
			_.value = e instanceof Error ? e.message : "销售列表加载失败，请稍后重试。";
		} finally {
			n === b && (g.value = !1);
		}
	}
	function P(e) {
		if (c.value !== e) return c.value = e, O();
	}
	function F(e, t) {
		let n = new Set(h.value);
		(t === void 0 ? n.has(e) : !t) ? n.delete(e) : n.add(e), h.value = n;
	}
	function I(e) {
		let t = new Set(h.value);
		i.value.forEach((n) => e ? t.add(n.id) : t.delete(n.id)), h.value = t;
	}
	async function L(e) {
		let i = [...h.value];
		if (!i.length) n("请先选择销售条目");
		else try {
			let a = await t.changeStatus({
				item_ids: i,
				status: e
			}), o = new Set(a.items.filter((e) => e.status === "failed" || e.error_code).map((e) => e.id));
			h.value = new Set(i.filter((e) => o.has(e))), r(a.items), a.failed_count ? n(`已完成 ${a.success_count} 项，失败 ${a.failed_count} 项`) : n(`已更新 ${a.success_count} 项`), await M();
		} catch (e) {
			n(e instanceof Error ? e.message : "批量修改状态失败，请稍后重试。");
		}
	}
	async function R(e) {
		let i = await t.releaseItems({ item_ids: e }), a = new Set(h.value);
		for (let e of i.items) e.status === "released" && !e.error_code ? a.delete(e.id) : a.add(e.id);
		h.value = a, r(i.items);
		let o = `已移出贩卖区 ${i.released_count} 项`;
		n(i.failed_count ? `${o}，失败 ${i.failed_count} 项` : o), await M();
	}
	function z(e) {
		let t = Math.min(y.value, Math.max(1, e));
		t !== o.value && (o.value = t, T());
	}
	function B(e) {
		e !== s.value && (s.value = e, o.value = 1, T());
	}
	function V(e) {
		v.value !== e && (v.value = e, e ? M() : (b++, x++, g.value = !1));
	}
	return e(() => V(!1)), {
		items: i,
		total: a,
		page: o,
		pageSize: s,
		status: c,
		shopId: l,
		sourceId: u,
		query: d,
		queryDraft: p,
		counts: m,
		pages: y,
		selected: h,
		loading: g,
		error: _,
		visible: v,
		refresh: M,
		setVisible: V,
		setStatus: P,
		toggle: F,
		togglePage: I,
		clearSelection: C,
		changeStatus: L,
		releaseItems: R,
		setPage: z,
		setSize: B,
		setQuery: E,
		setSource: k,
		setShop: A,
		search: D,
		applyFilters: O,
		clearShopFilter: j
	};
}
// src/features/sales/useSalesMeta.ts
function Lt(e) {
	let t = w([]), n = w([]), r = w([]), i = w(!1), a = w(""), o = w(!1), s = 0, c = S(() => n.value.filter((t) => t.error_code && (e.shopFilterId.value == null || e.shopFilterId.value === t.id)));
	async function l() {
		let r = ++s;
		i.value = !0, a.value = "";
		try {
			let [i, a] = await Promise.all([e.api.sources(), e.api.shops()]);
			if (r !== s || !e.visible.value) return;
			t.value = i.sources, n.value = a.shops, !e.addSourceId.value && t.value[0] && (e.addSourceId.value = t.value[0].id), o.value = !0;
		} catch (t) {
			r === s && e.visible.value && (a.value = t instanceof Error ? t.message : "销售配置加载失败，请重试。");
		} finally {
			r === s && (i.value = !1);
		}
	}
	async function u(t) {
		if (r.value = [], e.listingProductId.value = null, t != null) try {
			r.value = (await e.api.products(t)).products;
		} catch (t) {
			e.notify(t instanceof Error ? t.message : "商品加载失败，请重试。");
		}
	}
	function d() {
		s++;
	}
	return {
		sources: t,
		shops: n,
		products: r,
		metaLoading: i,
		metaError: a,
		metaLoaded: o,
		syncErrors: c,
		loadMeta: l,
		loadProducts: u,
		resetMetaGeneration: d
	};
}
// src/features/sales/SalesPage.vue?vue&type=script&setup=true&lang.ts
var Rt = {
	class: "sales-page",
	"aria-label": "贩卖区"
}, zt = ["inert"], Bt = { class: "sales-head-actions" }, Vt = {
	key: 0,
	class: "sales-bulk-actions",
	role: "group",
	"aria-label": "选中销售条目批量操作"
}, Ht = {
	class: "sales-selection",
	role: "status"
}, Ut = { class: "ui-list-toolbar__actions" }, Wt = ["disabled"], Gt = ["disabled"], Kt = /* @__PURE__ */ n({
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
	setup(e, { expose: t }) {
		let n = e, a = n.notify || ((e) => {}), s = w(n.initialVisible), d = w([]), f = w("local"), p = w(null), m = w(null), h = S(() => m.value?.root ?? null), g = w(null), y = It(n.api, (e) => a(e), (e) => {
			d.value = e.filter((e) => e.status === "failed" || !!e.error_code);
		}), x = Lt({
			api: n.api,
			visible: s,
			shopFilterId: y.shopId,
			addSourceId: f,
			listingProductId: p,
			notify: a
		}), C = Ft({
			api: n.api,
			shops: x.shops,
			selectedIds: y.selected,
			clearSelection: y.clearSelection,
			refreshList: y.refresh,
			releaseItems: y.releaseItems,
			loadProducts: x.loadProducts,
			listingProductId: p,
			addSourceId: f,
			notify: a,
			workspace: g,
			dialog: h
		}), T = S(() => y.selected.value.size);
		async function A() {
			await Promise.all([x.loadMeta(), y.refresh()]);
		}
		function M(e) {
			s.value = e, y.setVisible(e);
		}
		async function N() {
			if (y.shopId.value == null) a("请先选择店铺。");
			else try {
				let e = await n.api.syncShop(y.shopId.value, globalThis.crypto?.randomUUID?.() || `sync-${Date.now()}`);
				a(`同步任务已受理：${e.task_id}`), await x.loadMeta(), await y.refresh();
			} catch (e) {
				a(e instanceof Error ? e.message : "同步任务提交失败，请重试。");
			}
		}
		function P(e) {
			C.listingShopId.value === e && (C.listingShopId.value = null, x.products.value = [], p.value = null), y.clearShopFilter(e), A();
		}
		function F(e) {
			e.key === "Escape" && C.dialogOpen.value && (e.preventDefault(), C.closeDialogs());
		}
		return l(() => y.shopId.value, (e) => {
			e != null && x.loadProducts(e);
		}), o(() => {
			document.addEventListener("keydown", F), s.value && (y.setVisible(!0), x.loadMeta());
		}), l(s, (e) => {
			e && !x.metaLoaded.value && x.loadMeta(), e || (x.resetMetaGeneration(), C.resetDialogGenerations());
		}), b(() => document.removeEventListener("keydown", F)), t({
			setVisible: M,
			refresh: () => Promise.all([y.refresh(), x.loadMeta()]),
			addAccounts: (e, t) => {
				f.value = e, C.addAccountIds.value = t.join(","), C.addOpen.value = !0, C.focusDialog();
			},
			closeDialogs: C.closeDialogs
		}), (t, o) => E((r(), k("section", Rt, [_("div", {
			ref_key: "workspace",
			ref: g,
			class: "ui-list sales-workspace",
			inert: !!O(C).releaseIds.value
		}, [
			c(bt, {
				total: O(y).total.value,
				status: O(y).status.value,
				counts: O(y).counts.value,
				query: O(y).queryDraft.value,
				"source-id": O(y).sourceId.value,
				"shop-id": O(y).shopId.value,
				sources: O(x).sources.value,
				shops: O(x).shops.value,
				onStatus: O(y).setStatus,
				"onUpdate:query": O(y).setQuery,
				"onUpdate:sourceId": O(y).setSource,
				"onUpdate:shopId": O(y).setShop,
				onSearch: O(y).search
			}, {
				"head-actions": i(() => [_("div", Bt, [
					_("button", {
						type: "button",
						class: "ui-button ui-button--primary",
						"data-open-add": "",
						onClick: o[0] ||= (e) => {
							O(C).addOpen.value = !0, O(C).focusDialog();
						}
					}, " 加入待售 "),
					_("button", {
						type: "button",
						class: "ui-button",
						"data-open-management": "",
						onClick: o[1] ||= (e) => {
							O(C).managementOpen.value = !0, O(C).managementTab.value = "shops", O(C).focusDialog();
						}
					}, " 店铺与来源 "),
					_("button", {
						type: "button",
						class: "ui-button",
						"data-open-jobs": "",
						onClick: o[2] ||= (...e) => O(C).openJobs && O(C).openJobs(...e)
					}, "任务回执")
				])]),
				"bulk-actions": i(() => [T.value ? (r(), k("div", Vt, [
					_("span", Ht, "已选 " + v(T.value) + " 项", 1),
					_("button", {
						type: "button",
						class: "ui-button",
						"data-open-listing": "",
						onClick: o[3] ||= (...e) => O(C).openListing && O(C).openListing(...e)
					}, " 选择商品上架 "),
					_("button", {
						type: "button",
						class: "ui-button",
						"data-bulk-status": "listed",
						onClick: o[4] ||= (e) => O(y).changeStatus("listed")
					}, " 标记已上架 "),
					_("button", {
						type: "button",
						class: "ui-button",
						"data-bulk-status": "sold",
						onClick: o[5] ||= (e) => O(y).changeStatus("sold")
					}, " 标记已售出 "),
					_("button", {
						type: "button",
						class: "ui-button",
						"data-bulk-status": "for_sale",
						onClick: o[6] ||= (e) => O(y).changeStatus("for_sale")
					}, " 撤销售出 "),
					_("button", {
						type: "button",
						class: "ui-button",
						"data-bulk-release": "",
						onClick: o[7] ||= (e) => O(C).openRelease([...O(y).selected.value], e)
					}, " 移出贩卖区 ")
				])) : u("", !0)]),
				actions: i(() => [_("div", Ut, [_("button", {
					type: "button",
					class: "ui-button ui-refresh-button",
					"data-sales-refresh": "",
					disabled: O(y).loading.value,
					onClick: A
				}, v(O(y).loading.value ? "刷新中…" : "刷新"), 9, Wt), _("button", {
					type: "button",
					class: "ui-button",
					disabled: O(y).shopId.value == null,
					onClick: N
				}, " 立即同步 ", 8, Gt)])]),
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
			c(re, {
				"meta-error": O(x).metaError.value,
				"meta-loading": O(x).metaLoading.value,
				"batch-receipts": d.value,
				"sync-errors": O(x).syncErrors.value,
				onRetryMeta: O(x).loadMeta,
				onDismissReceipts: o[8] ||= (e) => d.value = []
			}, null, 8, [
				"meta-error",
				"meta-loading",
				"batch-receipts",
				"sync-errors",
				"onRetryMeta"
			]),
			c(Pt, {
				items: O(y).items.value,
				selected: O(y).selected.value,
				loading: O(y).loading.value,
				error: O(y).error.value,
				onSelect: O(y).toggle,
				onSelectPage: O(y).togglePage,
				onHistory: O(C).openEvents,
				onRelease: o[9] ||= (e, t) => O(C).openRelease([e], t),
				onRetry: O(y).refresh
			}, null, 8, [
				"items",
				"selected",
				"loading",
				"error",
				"onSelect",
				"onSelectPage",
				"onHistory",
				"onRetry"
			]),
			c(j, {
				page: O(y).page.value,
				size: O(y).pageSize.value,
				pages: O(y).pages.value,
				total: O(y).total.value,
				busy: O(y).loading.value,
				"page-sizes": [
					20,
					50,
					100
				],
				label: "销售条目分页",
				"onUpdate:page": O(y).setPage,
				"onUpdate:size": O(y).setSize
			}, null, 8, [
				"page",
				"size",
				"pages",
				"total",
				"busy",
				"onUpdate:page",
				"onUpdate:size"
			])
		], 8, zt), c(dt, {
			ref_key: "dialogHost",
			ref: m,
			api: e.api,
			"executor-id": n.executorId,
			"selected-count": T.value,
			"listing-product-id": p.value,
			"add-source-id": f.value,
			dialogs: O(C),
			meta: O(x),
			notify: O(a),
			"onUpdate:listingProductId": o[10] ||= (e) => p.value = e,
			"onUpdate:addSourceId": o[11] ||= (e) => f.value = e,
			onShopDeleted: P,
			onOpenTask: o[12] ||= (e, t) => n.openTask?.(e, t)
		}, null, 8, [
			"api",
			"executor-id",
			"selected-count",
			"listing-product-id",
			"add-source-id",
			"dialogs",
			"meta",
			"notify"
		])], 512)), [[D, s.value]]);
	}
});
// src/api/sales.ts
function qt(e) {
	if (!e || typeof e != "object" || Array.isArray(e)) throw Error("销售接口返回格式无效");
	return e;
}
function Q(e, t) {
	let n = qt(e);
	if (n.ok !== !0) throw Error(typeof n.error == "string" ? n.error : "销售接口返回失败");
	if (t && !Array.isArray(n[t])) throw Error("销售接口返回格式无效");
	return n;
}
function $(e) {
	return {
		method: "POST",
		headers: { "Content-Type": "application/json" },
		body: JSON.stringify(e)
	};
}
function Jt(e = N) {
	return {
		async list(t) {
			return Q(await e(`/api/sales/items?${new URLSearchParams(Object.entries(t).filter(([, e]) => e != null && e !== "").map(([e, t]) => [e, String(t)]))}`));
		},
		async sources() {
			return Q(await e("/api/sales/sources"), "sources");
		},
		async shops() {
			return Q(await e("/api/sales/shops"), "shops");
		},
		async products(t) {
			return Q(await e(`/api/sales/shops/${encodeURIComponent(t)}/products`), "products");
		},
		async addItems(t) {
			return Q(await e("/api/sales/items/add", $(t)), "items");
		},
		async changeStatus(t) {
			return Q(await e("/api/sales/items/status", $(t)), "items");
		},
		async releaseItems(t) {
			return Q(await e("/api/sales/items/release", $(t)), "items");
		},
		async listItems(t) {
			return Q(await e("/api/sales/list", $(t)));
		},
		async checkShop(t) {
			return Q(await e(`/api/sales/shops/${encodeURIComponent(t)}/check`, $({})));
		},
		async syncShop(t, n) {
			return Q(await e(`/api/sales/shops/${encodeURIComponent(t)}/sync`, $(n ? { request_key: n } : {})));
		},
		async jobs() {
			return Q(await e("/api/sales/jobs"), "jobs");
		},
		async events(t) {
			return Q(await e(`/api/sales/items/${encodeURIComponent(t)}/events`), "events");
		},
		async saveSource(t) {
			return Q(await e("/api/sales/sources", $(t)));
		},
		async saveShop(t) {
			return Q(await e("/api/sales/shops", $(t)));
		},
		async deleteShop(t) {
			return Q(await e(`/api/sales/shops/${encodeURIComponent(t)}`, { method: "DELETE" }));
		}
	};
}
// src/sales.ts
function Yt(e, t = {}) {
	let n = C(Kt, {
		api: t.api || Jt(),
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
export { Yt as mountSales };
