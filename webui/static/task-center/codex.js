import { $ as e, A as t, C as n, F as r, K as i, L as a, S as o, U as s, V as c, _ as l, c as u, d, et as f, ft as p, g as m, h, ht as g, k as _, l as v, m as y, mt as b, n as x, nt as S, q as C, s as w, ut as T, v as E, x as D } from "./_plugin-vue_export-helper-BjR0h-zT.js";
import { n as O, r as k, t as A } from "./ListFilterSummary-3Ygd-SvC.js";
import { t as j } from "./ListPagination-tUD_RcyW.js";
import { t as M } from "./MobileListTools-Cp-udG4g.js";
import { n as N, t as P } from "./ColumnResizer-CQJ5BWt2.js";
import { n as F } from "./usePageScroll-LtKp46lw.js";
import { t as I } from "./time-DOD6oyhP.js";
import { t as L } from "./FilterRadio-CFw_LniE.js";
import { a as R, i as z, n as B, r as V } from "./ChoiceSurface-qEdZMeq6.js";
import { n as H, r as U, t as W } from "./client-B5R_MNgP.js";
import { n as G, r as ee } from "./taskIds-BlchWwUp.js";
import { a as te, i as ne, n as re, t as ie } from "./bulkMutations-3wwPI3-H.js";
import { t as ae } from "./dialogService-B_vw-SQL.js";
import { n as oe, t as se } from "./pagination-Zv8HJD-5.js";
import { t as ce } from "./useAbortableRequest-D161P9N1.js";
import { t as le } from "./useVisibilityGate-DALiip42.js";
// src/features/codex/filterDefinitions.ts
var K = [
	{
		key: "q",
		label: "邮箱 / 文件",
		fields: ["q"],
		kind: "text",
		placeholder: "邮箱、文件名或 Sub2API ID"
	},
	{
		key: "plan",
		label: "Plan",
		fields: ["plan"],
		kind: "enum"
	},
	{
		key: "status",
		label: "状态",
		fields: ["status"],
		kind: "enum"
	},
	{
		key: "oauth_status",
		label: "OAuth 状态",
		fields: ["oauth_status"],
		kind: "enum"
	},
	{
		key: "account_id",
		label: "Account ID",
		fields: ["account_id"],
		kind: "text",
		placeholder: "输入 Account ID"
	},
	{
		key: "sub2api_id",
		label: "Sub2API ID",
		fields: ["sub2api_id"],
		kind: "text",
		placeholder: "输入 Sub2API ID"
	},
	{
		key: "date",
		label: "更新时间",
		fields: ["date_from", "date_to"],
		kind: "date-range"
	},
	{
		key: "expired_date",
		label: "过期时间",
		fields: ["expired_date"],
		kind: "date"
	}
], ue = {
	status: {
		exported: "已导出",
		unexported: "未导出",
		archived: "已归档"
	},
	oauth_status: {
		valid: "有效",
		expiring: "即将过期",
		expired: "已过期",
		missing: "缺少令牌",
		unknown: "未知",
		deactivated: "账号停用"
	}
};
function q(e, t) {
	return e === "plan" ? t === "unqueried" ? "未查询" : t ? t.charAt(0).toUpperCase() + t.slice(1) : "-" : ue[e]?.[t] || t || "-";
}
function de(e, t) {
	return K.flatMap((n) => {
		let r = e[n.fields[0]];
		if (n.kind === "date-range") {
			let t = e.date_from, n = e.date_to;
			r = t && n ? `${t} 至 ${n}` : t ? `自 ${t}` : n ? `截至 ${n}` : "";
		} else n.kind === "enum" && r && (r = t[n.key]?.find((e) => e.value === r)?.label || q(n.key, r));
		if (!r) return [];
		let i = `${n.label}：${r}`;
		return [{
			key: n.key,
			label: i,
			title: i,
			removeLabel: `清除${n.label}筛选`
		}];
	});
}
function fe(e, t) {
	let n = { ...e };
	for (let e of K.find((e) => e.key === t)?.fields || []) n[e] = "";
	return n;
}
// src/features/codex/CodexFilters.vue?vue&type=script&setup=true&lang.ts
var pe = { class: "cx-filter-fields" }, me = {
	key: 0,
	class: "cx-filter-field"
}, he = {
	class: "list-filter-options",
	role: "radiogroup",
	"aria-label": "选择筛选列"
}, ge = ["data-filter-value"], _e = [
	"name",
	"value",
	"checked",
	"onChange"
], ve = {
	key: 1,
	class: "list-filter-options"
}, ye = { class: "cx-sr-only" }, be = [
	"type",
	"aria-label",
	"value",
	"placeholder",
	"onInput"
], xe = { class: "list-filter-actions" }, Se = /* @__PURE__ */ n({
	__name: "CodexFilters",
	props: {
		modelValue: {},
		facets: {},
		open: { type: Boolean },
		column: {}
	},
	emits: ["update:modelValue", "update:open"],
	setup(e, { emit: t }) {
		let n = e, s = t, f = S("q"), _ = c();
		function b(e) {
			f.value = e;
		}
		let x = y(() => n.column || K.find((e) => e.key === f.value) || K[0]), C = y(() => n.column ? n.column.fields.some((e) => !!n.modelValue[e]) : Object.values(n.modelValue).some(Boolean)), w = y(() => de(n.modelValue, n.facets).find((e) => e.key === x.value.key)?.label || ""), O = y(() => {
			let e = x.value.fields[0], t = (n.facets[x.value.key] || []).filter((e) => x.value.key !== "status" || e.value !== "archived"), r = n.modelValue[e], i = t.filter((e) => Number(e.count) > 0 || e.value === r).map((e) => ({
				...e,
				label: e.label || q(x.value.key, e.value)
			}));
			return r && !i.some((e) => e.value === r) && i.unshift({
				value: r,
				label: q(x.value.key, r),
				count: 0
			}), i;
		});
		function A(e, t) {
			s("update:modelValue", {
				...n.modelValue,
				[e]: t
			});
		}
		function j() {
			s("update:modelValue", fe(n.modelValue, x.value.key)), s("update:open", !1);
		}
		return (t, n) => (r(), E("div", { class: p({ "cx-all-filters": !e.column }) }, [o(k, {
			label: e.column?.label || "凭证",
			"trigger-label": e.column ? void 0 : "筛选",
			active: C.value,
			summary: w.value,
			open: e.open,
			"onUpdate:open": n[6] ||= (e) => s("update:open", e)
		}, {
			default: i(() => [h("div", pe, [
				e.column ? l("", !0) : (r(), E("div", me, [n[7] ||= D(" 筛选列 ", -1), h("div", he, [(r(!0), E(d, null, a(T(K), (e) => (r(), E("label", {
					key: e.key,
					class: "list-filter-option",
					"data-filter-value": e.key
				}, [h("input", {
					type: "radio",
					name: `${T(_)}-column`,
					value: e.key,
					checked: f.value === e.key,
					onChange: (t) => b(e.key)
				}, null, 40, _e), h("span", null, g(e.label), 1)], 8, ge))), 128))])])),
				x.value.kind === "enum" ? (r(), E("fieldset", ve, [
					h("legend", ye, g(x.value.label), 1),
					o(L, {
						name: T(_),
						value: "",
						label: "全部",
						checked: !e.modelValue[x.value.fields[0]],
						onChange: n[0] ||= (e) => A(x.value.fields[0], e),
						onDone: n[1] ||= (e) => s("update:open", !1)
					}, null, 8, ["name", "checked"]),
					(r(!0), E(d, null, a(O.value, (t) => (r(), m(L, {
						key: t.value,
						name: T(_),
						value: t.value,
						label: t.label || t.value,
						count: t.count,
						checked: e.modelValue[x.value.fields[0]] === t.value,
						onChange: n[2] ||= (e) => A(x.value.fields[0], e),
						onDone: n[3] ||= (e) => s("update:open", !1)
					}, null, 8, [
						"name",
						"value",
						"label",
						"count",
						"checked"
					]))), 128))
				])) : (r(!0), E(d, { key: 2 }, a(x.value.fields, (t, i) => (r(), E("label", {
					key: t,
					class: "cx-filter-field"
				}, [D(g(x.value.kind === "date-range" ? i ? "截止日期" : "开始日期" : x.value.label) + " ", 1), h("input", {
					type: x.value.kind === "text" ? "text" : "date",
					"aria-label": x.value.kind === "date-range" ? i ? "截止日期" : "开始日期" : x.value.label,
					value: e.modelValue[t],
					placeholder: x.value.placeholder,
					autocomplete: "off",
					onInput: (e) => A(t, e.target.value),
					onKeydown: n[4] ||= u(v((e) => s("update:open", !1), ["prevent"]), ["enter"])
				}, null, 40, be)]))), 128)),
				h("div", xe, [h("button", {
					type: "button",
					onClick: j
				}, "清除此列"), h("button", {
					type: "button",
					class: "list-filter-primary",
					onClick: n[5] ||= (e) => s("update:open", !1)
				}, "完成")])
			])]),
			_: 1
		}, 8, [
			"label",
			"trigger-label",
			"active",
			"summary",
			"open"
		])], 2));
	}
}), Ce = ["aria-label", "disabled"], we = {
	class: "cx-menu-actions",
	role: "group",
	"aria-label": "凭证操作"
}, Te = ["data-codex-download", "disabled"], Ee = ["data-codex-reauthorize", "disabled"], De = ["data-codex-download-cpa", "disabled"], Oe = ["data-codex-refresh-token", "disabled"], ke = ["data-codex-upload-sub2", "disabled"], Ae = ["data-codex-reset", "disabled"], je = [
	"data-codex-archive",
	"data-archived",
	"disabled"
], Me = ["data-codex-delete", "disabled"], Ne = /* @__PURE__ */ n({
	__name: "CodexRowMenu",
	props: {
		row: {},
		open: { type: Boolean },
		busy: { type: Boolean }
	},
	emits: ["update:open", "action"],
	setup(e, { emit: t }) {
		let n = t;
		return (t, a) => (r(), m(T(R), {
			open: e.open,
			modal: !1,
			"onUpdate:open": a[8] ||= (e) => n("update:open", e)
		}, {
			default: i(() => [o(T(B), { "as-child": "" }, {
				default: i(() => [h("button", {
					type: "button",
					class: "ui-link",
					"aria-label": `更多操作 ${e.row.filename}`,
					disabled: e.busy
				}, " 更多 ", 8, Ce)]),
				_: 1
			}), o(T(V), null, {
				default: i(() => [o(T(z), {
					class: "cx-row-menu",
					"aria-label": `${e.row.email || e.row.filename} 的凭证详情与操作`,
					side: "bottom",
					align: "end",
					"side-offset": 6,
					"collision-padding": 10,
					"hide-when-detached": ""
				}, {
					default: i(() => [h("div", we, [
						h("button", {
							type: "button",
							"data-codex-download": e.row.filename,
							disabled: e.busy,
							onClick: a[0] ||= (t) => n("action", "download", e.row)
						}, " 下载凭证 ", 8, Te),
						h("button", {
							type: "button",
							"data-codex-reauthorize": e.row.filename,
							disabled: e.busy,
							onClick: a[1] ||= (t) => n("action", "reauthorize", e.row)
						}, " 重跑授权 ", 8, Ee),
						h("button", {
							type: "button",
							"data-codex-download-cpa": e.row.filename,
							disabled: e.busy,
							onClick: a[2] ||= (t) => n("action", "downloadCpa", e.row)
						}, " 从 CPA 下载 ", 8, De),
						h("button", {
							type: "button",
							"data-codex-refresh-token": e.row.filename,
							disabled: e.busy,
							onClick: a[3] ||= (t) => n("action", "refreshToken", e.row)
						}, " 刷新 OAuth Token ", 8, Oe),
						h("button", {
							type: "button",
							"data-codex-upload-sub2": e.row.filename,
							disabled: e.busy,
							onClick: a[4] ||= (t) => n("action", "uploadSub2", e.row)
						}, " 上传 sub2api ", 8, ke),
						Number(e.row.exported_count || 0) > 0 ? (r(), E("button", {
							key: 0,
							type: "button",
							"data-codex-reset": e.row.filename,
							disabled: e.busy,
							onClick: a[5] ||= (t) => n("action", "reset", e.row)
						}, " 重置标记 ", 8, Ae)) : l("", !0),
						h("button", {
							type: "button",
							"data-codex-archive": e.row.filename,
							"data-archived": e.row.archived ? "0" : "1",
							disabled: e.busy,
							onClick: a[6] ||= (t) => n("action", "archive", e.row)
						}, g(e.row.archived ? "恢复" : "归档"), 9, je),
						h("button", {
							type: "button",
							class: "cx-danger",
							"data-codex-delete": e.row.filename,
							disabled: e.busy,
							onClick: a[7] ||= (t) => n("action", "delete", e.row)
						}, " 删除凭证 ", 8, Me)
					])]),
					_: 1
				}, 8, ["aria-label"])]),
				_: 1
			})]),
			_: 1
		}, 8, ["open"]));
	}
}), Pe = {
	key: "workspace_name",
	label: "空间名称"
}, J = [
	K[0],
	Pe,
	...K.slice(1)
], Fe = "gpt_console_table_widths_codex", Ie = "gpt_console_table_total_codex", Y = [
	42,
	228,
	78,
	98,
	98,
	168,
	96,
	134,
	134,
	138
], Le = 160, Re = J.indexOf(Pe) + 1;
function ze(e) {
	return [
		...e.slice(0, Re),
		Le,
		...e.slice(Re)
	];
}
function Be() {
	try {
		let e = JSON.parse(localStorage.getItem(Fe) || "null");
		if (!Array.isArray(e) || e.length !== Y.length || !e.every((e) => typeof e == "number" && Number.isFinite(e) && e > 0)) return;
		let t = Number(localStorage.getItem(Ie)), n = Number.isFinite(t) && t > 0 ? t : Y.reduce((e, t) => e + t, 0), r = e.reduce((e, t) => e + t, 0), i = e.map((e) => e / r * n);
		if (i.every((e) => Number.isFinite(e) && e > 0)) return ze(i);
	} catch {}
}
function Ve() {
	let e = N({
		defaults: ze(Y),
		storageKey: Fe,
		totalStorageKey: Ie,
		min: 28,
		max: 2e3
	}), t = Be();
	return t && (e.widths.value = t), e;
}
// src/features/codex/presentation.ts
function He(e) {
	let t = Number(e.exported_count || 0), n = Number(e.sub2_uploaded_count || 0);
	if (n > 0) {
		let r = [`Sub2API 已上传 ${n} 次，最近 ${e.sub2_uploaded_at || "-"}`];
		return t > 0 && r.push(`导出记录 ${t} 次，最近 ${e.exported_at || "-"}`), {
			label: "已导出",
			title: r.join("；"),
			tone: "success"
		};
	}
	let r = e.exported === !0 || t > 0, i = e.sub2api_account_id != null && String(e.sub2api_account_id).trim() !== "";
	return r && t <= 0 && i ? {
		label: "已关联",
		title: `Sub2API ID ${e.sub2api_account_id} 已有关联记录，本地下载 0 次`,
		tone: "success"
	} : r ? {
		label: "已导出",
		title: `导出 ${t} 次，最近 ${e.exported_at || "-"}`,
		tone: "success"
	} : {
		label: "未导出",
		title: "没有本地导出或 Sub2API 关联记录",
		tone: "neutral"
	};
}
function Ue(e) {
	let t = String(e.oauth_status || "unknown"), n = String(e.sub2_sync_error || "").startsWith("sub2api_remote_deleted:"), r = Number(e.sub2api_http_status), i = e.oauth_seconds_left == null ? NaN : Number(e.oauth_seconds_left), a = Number.isFinite(i) ? `${i < 0 ? "已过期" : "剩余"} ${Math.floor(Math.abs(i) / 86400)}天${Math.floor(Math.abs(i) % 86400 / 3600)}小时` : "", o = [
		r ? `Sub2API HTTP ${r}` : "",
		e.oauth_expires_at ? `过期：${e.oauth_expires_at}` : "",
		a,
		e.oauth_refreshable ? "存在 refresh_token，可尝试自动刷新" : "缺少 refresh_token",
		n ? "远端已删除，关联已解除；手动上传成功后可恢复同步" : Number(e.sub2_uploaded_count || 0) > 0 ? "已纳入 sub2 自动同步" : "未记录 sub2 自动同步",
		e.oauth_refresh_error ? `最近刷新失败：${e.oauth_refresh_error}` : "",
		!n && e.sub2_sync_error ? `sub2 同步失败：${e.sub2_sync_error}` : ""
	].filter(Boolean).join("；"), s = (e, t) => ({
		label: e,
		title: o,
		tone: t
	});
	return t === "deactivated" ? s("账号停用", "danger") : r === 401 ? s("401 失效", "danger") : e.oauth_reauth_required ? s("需重授权", "danger") : t === "valid" ? s("有效", "success") : t === "expiring" ? s("即将过期", "warning") : t === "expired" ? s(e.oauth_refreshable ? "已过期" : "已过期·需重授权", "danger") : t === "missing" ? s("缺少令牌", "danger") : s("未知", "neutral");
}
function We(e) {
	let t = String(e || "").toLowerCase();
	return t === "plus" ? "active" : t === "pro" ? "warning" : t === "team" ? "success" : "neutral";
}
// src/features/codex/CodexTable.vue?vue&type=script&setup=true&lang.ts
var Ge = ["aria-busy"], Ke = {
	scope: "col",
	class: "ui-col-check"
}, qe = [
	"checked",
	"indeterminate",
	"disabled"
], Je = { key: 1 }, Ye = {
	class: "ui-col-check cx-check",
	"data-label": "选择"
}, Xe = [
	"aria-label",
	"checked",
	"disabled",
	"onChange"
], Ze = {
	class: "cx-identity",
	"data-label": "邮箱 / 文件"
}, Qe = ["title"], $e = {
	class: "cx-workspace-name",
	"data-label": "空间名称"
}, et = {
	class: "cx-extra",
	"data-label": "Plan"
}, tt = {
	class: "cx-extra",
	"data-label": "凭证状态"
}, nt = {
	class: "cx-extra",
	"data-label": "OAuth 状态"
}, rt = {
	class: "cx-extra cx-account-id",
	"data-label": "Account ID"
}, it = {
	class: "cx-extra",
	"data-label": "Sub2API ID"
}, at = {
	class: "cx-extra ui-time",
	"data-label": "更新时间"
}, ot = {
	class: "cx-extra ui-time",
	"data-label": "过期时间"
}, st = {
	class: "cx-actions",
	"data-label": "操作"
}, ct = { class: "ui-row-actions cx-row-actions" }, lt = [
	"data-codex-download",
	"disabled",
	"onClick"
], ut = /* @__PURE__ */ n({
	__name: "CodexTable",
	props: {
		items: {},
		selected: {},
		filters: {},
		facets: {},
		loading: { type: Boolean },
		error: {},
		busy: { type: Boolean },
		visible: { type: Boolean },
		openFilter: {}
	},
	emits: [
		"select",
		"selectPage",
		"action",
		"retry",
		"update:filters",
		"update:openFilter"
	],
	setup(e, { expose: t, emit: n }) {
		let c = e, u = n, { widths: f, total: v, resize: x, resizeWithKeyboard: C, resetColumns: w } = Ve(), k = y(() => c.items.length > 0 && c.items.every((e) => c.selected.has(e.filename))), A = y(() => !k.value && c.items.some((e) => c.selected.has(e.filename))), j = y(() => {
			let e = /* @__PURE__ */ new Map();
			return c.items.map((t) => {
				let n = JSON.stringify([t.filename, t.sub2api_account_id ?? null]), r = e.get(n) ?? 0;
				return e.set(n, r + 1), {
					row: t,
					key: JSON.stringify([n, r]),
					credential: He(t),
					oauth: Ue(t)
				};
			});
		}), N = S(null);
		s(() => c.visible, (e) => {
			e || (N.value = null);
		}), s(() => c.items, () => {
			N.value = null;
		});
		function L(e, t) {
			t ? N.value = e : N.value === e && (N.value = null);
		}
		function R(e, t) {
			c.busy || (N.value = null, u("action", e, t));
		}
		function z(e) {
			return e == null || e === "" ? "—" : String(e);
		}
		return t({ resetColumns: w }), (t, n) => (r(), E(d, null, [o(M, {
			container: "",
			label: "全选当前页 Codex 凭证",
			checked: k.value,
			indeterminate: A.value,
			disabled: !e.items.length || e.busy,
			onChange: n[0] ||= (e) => u("selectPage", e)
		}, null, 8, [
			"checked",
			"indeterminate",
			"disabled"
		]), h("div", {
			"data-list-scroll": "",
			class: "ui-table-scroll cx-table-scroll",
			tabindex: "0",
			"aria-label": "Codex 凭证列表，可横向滚动",
			"aria-busy": e.loading
		}, [h("table", {
			class: "ui-table ui-table--sticky-end cx-table",
			style: b({ "--ui-table-width": `${T(v)}px` })
		}, [
			n[5] ||= h("caption", { class: "ui-sr-only" }, " Codex 凭证，支持跨页选择 ", -1),
			h("colgroup", null, [(r(!0), E(d, null, a(T(f), (e, t) => (r(), E("col", {
				key: t,
				style: b({ width: `${e}px` })
			}, null, 4))), 128))]),
			h("thead", null, [h("tr", null, [
				h("th", Ke, [h("input", {
					type: "checkbox",
					"aria-label": "全选当前页 Codex 凭证",
					checked: k.value,
					indeterminate: A.value,
					disabled: !e.items.length || e.busy,
					onChange: n[1] ||= (e) => u("selectPage", e.target.checked)
				}, null, 40, qe)]),
				(r(!0), E(d, null, a(T(J), (t, i) => (r(), E("th", {
					key: t.key,
					scope: "col"
				}, ["fields" in t ? (r(), m(Se, {
					key: 0,
					column: t,
					"model-value": e.filters,
					facets: e.facets,
					open: e.visible && e.openFilter === t.key,
					"onUpdate:modelValue": n[2] ||= (e) => u("update:filters", e),
					"onUpdate:open": (e) => u("update:openFilter", e ? t.key : null)
				}, null, 8, [
					"column",
					"model-value",
					"facets",
					"open",
					"onUpdate:open"
				])) : (r(), E("span", Je, g(t.label), 1)), o(P, {
					label: t.label,
					onStart: (e) => T(x)(i + 1, e),
					onNudge: (e) => T(C)(i + 1, e)
				}, null, 8, [
					"label",
					"onStart",
					"onNudge"
				])]))), 128)),
				n[4] ||= h("th", { scope: "col" }, "操作", -1)
			])]),
			h("tbody", null, [(r(!0), E(d, null, a(j.value, ({ row: t, key: n, credential: a, oauth: s }) => (r(), E("tr", {
				key: n,
				class: p({ "is-selected": e.selected.has(t.filename) })
			}, [
				h("td", Ye, [h("input", {
					type: "checkbox",
					"aria-label": `选择凭证 ${t.filename}`,
					checked: e.selected.has(t.filename),
					disabled: e.busy,
					onChange: (e) => u("select", t.filename, e.target.checked)
				}, null, 40, Xe)]),
				h("td", Ze, [o(O, {
					text: t.email || t.filename,
					secondary: t.email ? t.filename : void 0,
					title: `${t.email || ""} · 文件：${t.filename}${t.archived ? " · 已归档" : ""}`
				}, null, 8, [
					"text",
					"secondary",
					"title"
				]), h("div", {
					class: "cx-mobile-summary",
					title: [
						z(t.plan),
						a.title,
						s.title
					].join("；")
				}, g([
					z(t.plan),
					a.label,
					s.label
				].join(" · ")), 9, Qe)]),
				h("td", $e, [o(O, { text: z(t.workspace_name) }, null, 8, ["text"])]),
				h("td", et, [o(O, { text: z(t.plan) }, {
					default: i(() => [t.plan ? (r(), E("span", {
						key: 0,
						class: p(["ui-badge cx-badge", `ui-badge--${T(We)(t.plan)}`])
					}, g(t.plan), 3)) : (r(), E(d, { key: 1 }, [D("—")], 64))]),
					_: 2
				}, 1032, ["text"])]),
				h("td", tt, [o(O, {
					text: a.label,
					title: a.title,
					tone: a.tone
				}, {
					default: i(() => [h("span", { class: p(["ui-badge cx-badge", `ui-badge--${a.tone}`]) }, g(a.label), 3)]),
					_: 2
				}, 1032, [
					"text",
					"title",
					"tone"
				])]),
				h("td", nt, [o(O, {
					text: s.label,
					title: s.title,
					tone: s.tone
				}, {
					default: i(() => [h("span", { class: p(["ui-badge cx-badge", `ui-badge--${s.tone}`]) }, g(s.label), 3)]),
					_: 2
				}, 1032, [
					"text",
					"title",
					"tone"
				])]),
				h("td", rt, [o(O, {
					text: z(t.account_id),
					title: t.account_id ? String(t.account_id) : void 0
				}, null, 8, ["text", "title"])]),
				h("td", it, [o(O, { text: z(t.sub2api_account_id) }, null, 8, ["text"])]),
				h("td", at, [o(O, _({ ref_for: !0 }, T(I)(t.mtime), { title: z(t.mtime) }), null, 16, ["title"])]),
				h("td", ot, [o(O, _({ ref_for: !0 }, T(I)(t.expired), { title: z(t.expired) }), null, 16, ["title"])]),
				h("td", st, [h("div", ct, [h("button", {
					type: "button",
					class: "ui-link cx-direct-download",
					"data-codex-download": t.filename,
					disabled: e.busy,
					onClick: (e) => R("download", t)
				}, " 下载凭证 ", 8, lt), o(Ne, {
					row: t,
					open: e.visible && N.value === n,
					busy: e.busy,
					"onUpdate:open": (e) => L(n, e),
					onAction: R
				}, null, 8, [
					"row",
					"open",
					"busy",
					"onUpdate:open"
				])])])
			], 2))), 128)), e.items.length ? l("", !0) : (r(), m(F, {
				key: 0,
				colspan: T(J).length + 2,
				loading: e.loading,
				error: e.error,
				"loading-title": "正在加载授权凭证",
				"loading-text": "正在同步 OAuth 与导出状态",
				"error-title": "凭证列表加载失败",
				title: "没有匹配的凭证",
				text: "可调整筛选条件，或清除全部筛选。",
				"retry-label": "重新加载",
				onRetry: n[3] ||= (e) => u("retry")
			}, null, 8, [
				"colspan",
				"loading",
				"error"
			]))])
		], 4)], 8, Ge)], 64));
	}
});
// src/api/codex.ts
function dt() {
	return {
		q: "",
		plan: "",
		status: "",
		oauth_status: "",
		account_id: "",
		sub2api_id: "",
		date_from: "",
		date_to: "",
		expired_date: ""
	};
}
function X(e, t, n) {
	return U(`/api/codex/${e}`, {
		method: "POST",
		headers: { "Content-Type": "application/json" },
		body: JSON.stringify(t)
	}, n);
}
async function Z(e, t, n) {
	return ne(await te(re, `/api/codex/${e}`, t, n), "codex", e === "delete-bulk" ? "delete" : "update");
}
function Q(e) {
	return e && typeof e == "object" && !Array.isArray(e) ? e : {};
}
function ft(e) {
	let t = ee(e), n = Q(t), r = Q(n.error), i = [typeof n.error == "string" ? n.error : r.message, n.message].some((e) => typeof e == "string" && e.trim());
	if (n.ok !== !1 || i || !Array.isArray(n.skipped)) return t;
	let a = n.skipped.map(Q).filter((e) => typeof e.reason == "string" && !!e.reason.trim()), o = a.map((e) => {
		let t = e.reason.trim();
		if (e.reason_code !== "account_busy") return t;
		try {
			let n = G(e.task_id);
			return n ? `${t}（占用任务 #${n}）` : t;
		} catch {
			return t;
		}
	});
	return o.length ? {
		...n,
		error: {
			...r,
			message: o.join("；"),
			code: r.code || n.error_code || n.code || a.find((e) => e.reason_code)?.reason_code || ""
		}
	} : t;
}
function pt(e, t) {
	let n = /filename\*=UTF-8''([^;]+)/i.exec(e)?.[1], r = /filename=(?:"([^"]+)"|([^;]+))/i.exec(e), i = r?.[1] || r?.[2]?.trim() || t;
	if (n) try {
		i = decodeURIComponent(n.trim());
	} catch {}
	return i.replace(/[\\/]/g, "_").replace(/./g, (e) => e.charCodeAt(0) < 32 || e.charCodeAt(0) === 127 ? "_" : e) || t;
}
function mt(e, t) {
	let n = e.error, r = typeof n == "string" ? n : Q(n).message, i = Array.isArray(e.errors) ? e.errors.slice(0, 3).map((e) => {
		let t = Q(e);
		return typeof t.filename == "string" && typeof t.error == "string" ? `${t.filename}: ${t.error}` : "";
	}).filter(Boolean) : [];
	return new W((typeof r == "string" ? r : `下载失败（HTTP ${t}）`) + (i.length ? `；${i.join("；")}` : ""), t, typeof Q(n).code == "string" ? String(Q(n).code) : typeof e.error_code == "string" ? e.error_code : "");
}
async function ht(e, t, n, r, i) {
	let a = await fetch(e, {
		credentials: "same-origin",
		...i ? {
			method: "POST",
			headers: { "Content-Type": "application/json" },
			body: JSON.stringify(i)
		} : {}
	});
	if (a.status === 401 || a.redirected) throw new W("登录已失效，请重新登录后刷新。", a.status);
	let o = (a.headers.get("Content-Type") || "").toLowerCase(), s = a.headers.get("Content-Disposition") || "", c = await a.blob();
	if (!c.size) throw new W("下载返回空文件。", a.status);
	let l = {};
	if (o.includes("application/json")) {
		try {
			let e = JSON.parse(await c.text());
			if (!e || typeof e != "object" || Array.isArray(e)) throw Error("invalid");
			l = Q(e);
		} catch {
			throw new W("下载返回无效 JSON。", a.status);
		}
		if (!a.ok || l.ok === !1 || l.error) throw mt(l, a.status);
	} else if (!a.ok) throw new W(`下载失败（HTTP ${a.status}）`, a.status);
	if (!/attachment/i.test(s)) throw new W("服务返回了非下载附件，请刷新后重试。", a.status);
	if (r === "zip" ? !o.includes("application/zip") : !o.includes("application/json")) throw new W("服务返回了非下载内容，请刷新后重试。", a.status);
	let u = r === "single" ? n : [], d = 0;
	if (r === "bulk") {
		if (!Array.isArray(l.credentials) || typeof l.count != "number") throw new W("下载返回无效的批量凭证附件。", a.status);
		u = Array.isArray(l.credentials) ? l.credentials.map((e) => Q(e).filename).filter((e) => typeof e == "string" && n.includes(e)) : [], d = Array.isArray(l.errors) ? l.errors.length : 0;
	}
	return {
		blob: c,
		filename: pt(s, t),
		acknowledged: u,
		failed: d
	};
}
var $ = {
	list(e, t) {
		let n = new URLSearchParams({
			paged: "1",
			page: String(e.page),
			page_size: String(e.size),
			archived: e.archived ? "only" : "0"
		});
		for (let [t, r] of Object.entries(e.filters)) r !== "" && n.set(t, r);
		return U(`/api/codex?${n}`, { signal: t });
	},
	archive: (e, t) => X("archive", {
		filename: e,
		archived: t
	}),
	archiveBulk: (e, t, n) => Z("archive-bulk", {
		filenames: e,
		archived: t
	}, n),
	delete: (e) => X("delete", { filename: e }),
	deleteBulk: (e, t) => Z("delete-bulk", { filenames: e }, t),
	reset: (e) => X("reset-export", { filename: e }),
	resetBulk: (e, t) => Z("reset-export-bulk", { filenames: e }, t),
	refreshToken: (e) => X("refresh-token-bulk", { filenames: e }),
	reauthorize: (e) => X("retry-bulk", { filenames: e }, ft),
	uploadSub2: (e) => X("upload-sub2-bulk", { filenames: e }),
	download: (e, t = !1) => ht(`/api/codex/${t ? "download-from-cpa" : "download"}/${encodeURIComponent(e)}`, t ? e.replace(/-cpa-callback\.json$/i, "-free.json") : e, [e], "single"),
	downloadBulk: (e, t = !1) => ht(`/api/codex/${t ? "download-bulk-from-cpa" : "download-bulk"}`, t ? "codex-cpa-bulk.zip" : "codex-bulk.json", e, t ? "zip" : "bulk", { filenames: e })
}, gt = /* @__PURE__ */ new Set([
	"download",
	"downloadCpa",
	"archive",
	"delete",
	"reset"
]), _t = /* @__PURE__ */ new Set([
	"refreshToken",
	"reauthorize",
	"uploadSub2"
]), vt = {
	download: "下载",
	downloadCpa: "从 CPA 下载",
	downloadBulk: "批量下载",
	downloadBulkCpa: "从 CPA 批量下载",
	archive: "归档",
	archiveBulk: "归档",
	delete: "删除",
	deleteBulk: "批量删除",
	reset: "重置",
	refreshToken: "刷新 OAuth Token",
	reauthorize: "重跑 Codex 授权",
	uploadSub2: "上传 sub2api"
};
function yt(e) {
	return e instanceof Error ? e.message : "请求失败，请稍后重试。";
}
function bt(e = []) {
	return e.filter((e) => e.accepted !== !1).map((e) => e.filename).filter((e) => typeof e == "string" && !!e);
}
function xt(e) {
	let t = URL.createObjectURL(e.blob), n = document.createElement("a");
	n.href = t, n.download = e.filename;
	let r = () => {
		URL.revokeObjectURL(t), n.remove();
	};
	try {
		document.body.appendChild(n), n.click();
	} catch (e) {
		throw r(), e;
	}
	setTimeout(r, 800);
}
function St(e, t, n, r, i) {
	let a = t.length;
	switch (e) {
		case "archiveBulk": return `${n ? "归档" : "恢复"}选中的 ${a} 个 Codex 授权凭证？`;
		case "delete": return `确定删除 Codex 凭证？\n\n${t[0]}\n\n会删除数据库中的凭证及导出状态。此操作不可撤销。`;
		case "deleteBulk": return `确定删除选中的 ${a} 个 Codex 凭证吗？\n\n会删除数据库中的凭证及导出状态。此操作不可撤销。`;
		case "reset": return `把 ${t[0]} 标记重置为未导出？`;
		case "downloadBulk": return `选中 ${a} 个凭证，打包到一个 JSON 文件下载。\n\n⚠ 这个聚合格式 CPA 不能直接读，主要用于备份/迁移。\n要给 CPA 用请用每行的"下载 JSON"单个下载。\n\n继续？`;
		case "downloadBulkCpa": return `选中 ${a} 个本地记录，将按邮箱到 CPA auth-files 查找并下载真实 Codex JSON。\n\n下载结果会打包成 ZIP，解压后每个 JSON 可直接放入 CPA auth-dir。\n如 CPA 中找不到对应邮箱，会在 zip 的 manifest.json 记录错误。\n\n继续？`;
		case "uploadSub2": return `把选中的 ${a} 个 Codex OAuth 凭证上传到 sub2api？\n\n同名账号将按 sub2api 的导入策略更新。`;
		case "reauthorize": return `确定为选中的 ${a} 个账号重新执行 Codex OAuth 授权吗？\n\n按实际验证要求使用邮箱 OTP。手机接码仅在开关开启且遇到手机验证时使用；关闭后遇到手机验证会报错退出。\n\n账号操作公共并发：${r.callbacks.operationWorkers()}\n\n授权成功后会更新本地 Codex 凭证；若“授权后自动上传并启用 sub2api”开关开启，将自动上传并恢复调度；关闭时需在成功后手工点击“上传 sub2api”。`;
		case "refreshToken": {
			let e = [...r.items.value, ...i ? [i] : []].some((e) => t.includes(e.filename) && Number(e.exported_count || 0) > 0 && Number(e.sub2_uploaded_count || 0) === 0);
			return `使用 refresh_token 刷新选中的 ${a} 个 Codex OAuth 凭证？\n\n这个操作不发邮箱验证码、不用接码短信。刷新成功后，本地凭证会更新；已记录为上传过 sub2api 的凭证也会自动同步。` + (e ? "\n\n⚠ 检测到旧版“已导出”记录，无法区分当时是下载还是上传 sub2api。如果这些凭证正在 sub2api 使用，建议先取消并点一次“上传 sub2api”，建立自动同步记录。" : "");
		}
		default: return "";
	}
}
function Ct(e) {
	let t = S(!1), n = S(""), r = S(!1), { callbacks: i } = e, a = (e) => i.confirm ? i.confirm(e) : ae(e);
	function o(t, n) {
		let r = new Set(e.selected.value), i = new Set(n);
		for (let e of t) i.has(e) && r.delete(e);
		e.selected.value = r;
	}
	async function s() {
		try {
			await e.refresh();
		} catch (e) {
			n.value = `操作已完成，但列表刷新失败：${yt(e)}`, i.notify(n.value);
		}
	}
	async function c(c, l, u) {
		if (t.value) return;
		let d = [...new Set((l ?? [...e.selected.value]).filter((e) => !!e))];
		if (!d.length) return;
		t.value = !0, n.value = "";
		let f = !(u?.archived ?? e.archived.value);
		try {
			let t = gt.has(c) ? 1 : _t.has(c) ? 500 : 1e3;
			if (d.length > t) throw Error(`单次最多 ${t} 个凭证，请调整选择后重试。`);
			let n = St(c, d, f, e, u);
			if (n && !await a(n)) return;
			let l = d[0];
			switch (c) {
				case "download":
				case "downloadCpa":
				case "downloadBulk":
				case "downloadBulkCpa": {
					let e = c === "downloadBulk" || c === "downloadBulkCpa", t = c === "downloadCpa" || c === "downloadBulkCpa", n = e ? await $.downloadBulk(d, t) : await $.download(l, t);
					xt(n), e && o(n.acknowledged, d), i.notify(e ? t ? "已从 CPA 下载 ZIP，成功与失败详情见 manifest.json" : n.acknowledged.length ? `已打包下载 ${n.acknowledged.length} 个${n.failed ? `，${n.failed} 个失败` : ""}` : "成功 0 个，已下载错误清单" : t ? "已从 CPA 下载" : "已下载 JSON"), await s();
					break;
				}
				case "archive":
				case "archiveBulk": {
					let e = c === "archive" ? await $.archive(l, f) : await $.archiveBulk(d, f, { onAccepted: (e) => i.notify(`批量命令已受理，正在执行（命令 ${e.command_id}）`) });
					o(c === "archive" ? e.filename ? [e.filename] : [] : (e.updated || []).map((e) => e.filename), d), i.notify(c === "archive" ? f ? "已归档" : "已恢复" : `${f ? "归档" : "恢复"}成功 ${e.updated_count || 0} 个${e.skipped?.length ? `，未完成 ${e.skipped.length} 个` : ""}`), await s();
					break;
				}
				case "delete":
				case "deleteBulk": {
					let e = c === "delete" ? await $.delete(l) : await $.deleteBulk(d, { onAccepted: (e) => i.notify(`批量命令已受理，正在执行（命令 ${e.command_id}）`) });
					o(typeof e.deleted == "string" ? [e.deleted] : e.deleted || [], d);
					let t = e.skipped?.length || 0;
					i.notify(c === "delete" ? "Codex 凭证已删除" : `已删除 ${e.deleted_count || 0} 个${t ? `，跳过 ${t} 个` : ""}`), await s();
					break;
				}
				case "reset":
					await $.reset(l), i.notify("已重置"), await s();
					break;
				case "refreshToken":
				case "reauthorize": {
					let e = c === "refreshToken" ? await $.refreshToken(d) : await $.reauthorize(d);
					o(bt(e.started), d);
					let t = e.skipped?.length || 0;
					i.notify(t ? `已开始${c === "refreshToken" ? "刷新" : "重跑"} ${e.started_count || 0} 个，跳过 ${t} 个` : e.message || `已开始${c === "refreshToken" ? "刷新 OAuth Token" : "重跑 Codex 授权"}`), i.openTasks(c === "refreshToken" ? "codex_token_refresh" : "codex_retry");
					break;
				}
				case "uploadSub2": {
					let e = await $.uploadSub2(d), t = (e.failed_count || 0) + (e.skipped_count || 0);
					if (o(bt(e.accepted ? e.queued : e.uploaded), d), e.accepted) {
						let n = (e.queued || []).some((e) => e.accepted && Number(e.task_id));
						i.notify(`手动上传已入队 ${e.queued_count || 0} 个${t ? `，${t} 个未入队` : ""}${n ? "，可点击“查看上传进度”查看最终结果" : ""}`), r.value ||= n;
					} else i.notify(t ? `已上传 ${e.uploaded_count || 0} 个，${t} 个未完成` : `已上传 ${e.uploaded_count || 0} 个到 sub2api`), await s();
					break;
				}
			}
		} catch (e) {
			n.value = e instanceof ie ? e.message : `${vt[c]}失败: ${yt(e)}`, i.notify(n.value);
		} finally {
			t.value = !1;
		}
	}
	return {
		busy: t,
		error: n,
		uploadProgress: r,
		run: c,
		showProgress: () => i.openTasks()
	};
}
// src/features/codex/useCodexList.ts
function wt() {
	let n = f(dt()), r = S([]), i = S({}), a = S(0), o = S(1), c = S(20), l = S(!1), u = S(/* @__PURE__ */ new Set()), d = S(!1), p = S(""), m = S(!1), h = le(() => m.value), g = ce(), _ = y(() => oe(a.value, c.value)), v = /* @__PURE__ */ new Set([
		"q",
		"account_id",
		"sub2api_id"
	]), b = 0, x = !1, C;
	function w() {
		++b, clearTimeout(C), C = void 0, g.cancel(), d.value = !1;
	}
	function T() {
		return !x && h.value;
	}
	function E(e = 0) {
		w();
		let n = b;
		if (!T()) return;
		let r = () => {
			n === b && T() && O();
		};
		e ? C = setTimeout(r, e) : t(r);
	}
	function D(e) {
		let t = { ...e };
		for (let r of [
			"plan",
			"status",
			"oauth_status"
		]) {
			let i = (e[r] || []).filter((e) => e.value && (r !== "status" || e.value !== "archived")), a = n[r];
			t[r] = a && !i.some((e) => e.value === a) ? [...i, {
				value: a,
				count: 0
			}] : i;
		}
		return t;
	}
	async function O() {
		if (w(), !T()) return;
		let e = g.start();
		d.value = !0;
		try {
			for (let t = 0; t < 2; t++) {
				let s = {
					page: o.value,
					size: c.value,
					archived: l.value,
					filters: { ...n }
				}, u = await $.list(s, e.signal);
				if (!e.isCurrent() || !T()) return;
				let d = Number(u.total);
				if (a.value = Number.isFinite(d) ? Math.max(0, Math.floor(d)) : 0, o.value > _.value) {
					if (o.value = _.value, !t) continue;
					r.value = [], p.value = "列表范围已变化，请刷新后重试";
					return;
				}
				r.value = u.accounts || [], i.value = D(u.facets || {}), p.value = "";
				return;
			}
		} catch (t) {
			e.isCurrent() && !H(t) && (p.value = t instanceof Error ? t.message : "Codex 凭证加载失败");
		} finally {
			e.isCurrent() && (e.finish(), d.value = !1);
		}
	}
	function k(e) {
		x || e === m.value || (m.value = e, e || w());
	}
	function A(e) {
		x || e === l.value || (l.value = e, u.value = /* @__PURE__ */ new Set(), r.value = [], i.value = {}, a.value = 0, o.value = 1, p.value = "", E());
	}
	function j(e) {
		if (x || !Number.isFinite(e)) return;
		let t = se(Math.floor(e), a.value, c.value);
		t !== o.value && (o.value = t, E());
	}
	function M(e) {
		if (x || !Number.isFinite(e) || e < 1) return;
		let t = Math.min(500, Math.floor(e));
		t !== c.value && (c.value = t, o.value = 1, E());
	}
	function N(e) {
		if (x) return;
		let t = Object.keys(n).filter((t) => e[t] !== void 0 && e[t] !== n[t]);
		if (!t.length) return;
		for (let r of t) n[r] = e[r];
		o.value = 1;
		let r = t.every((e) => v.has(e));
		r || (u.value = /* @__PURE__ */ new Set()), E(r ? 250 : 0);
	}
	function P() {
		x || (Object.assign(n, dt()), u.value = /* @__PURE__ */ new Set(), o.value = 1, E());
	}
	function F(e) {
		N(fe(n, e));
	}
	function I(e, t) {
		let n = new Set(u.value);
		t ? n.add(e) : n.delete(e), u.value = n;
	}
	function L(e) {
		let t = new Set(u.value);
		for (let n of r.value) e ? t.add(n.filename) : t.delete(n.filename);
		u.value = t;
	}
	return s(h, (e) => {
		x || (e ? E() : w());
	}, { flush: "sync" }), e(() => {
		x = !0, w();
	}), {
		filters: n,
		items: r,
		facets: i,
		total: a,
		page: o,
		size: c,
		pages: _,
		archived: l,
		selected: u,
		loading: d,
		error: p,
		visible: m,
		refresh: O,
		setVisible: k,
		setArchived: A,
		setPage: j,
		setSize: M,
		updateFilters: N,
		resetFilters: P,
		removeFilter: F,
		toggle: I,
		togglePage: L
	};
}
// src/features/codex/CodexCredentials.vue?vue&type=script&setup=true&lang.ts
var Tt = {
	class: "cx-root",
	"aria-label": "Codex 授权"
}, Et = { class: "ui-list cx-workspace" }, Dt = {
	id: "codexToolbarV2",
	class: "ui-list-toolbar cx-toolbar"
}, Ot = { class: "ui-list-toolbar__main cx-toolbar-main" }, kt = {
	class: "ui-list-count cx-count",
	role: "status"
}, At = { key: 0 }, jt = {
	key: 0,
	id: "codexSelectedHintV2",
	class: "cx-selected",
	role: "status"
}, Mt = {
	key: 1,
	class: "cx-bulk-actions",
	role: "group",
	"aria-label": "选中凭证批量操作"
}, Nt = [
	"id",
	"title",
	"disabled",
	"onClick"
], Pt = { class: "ui-list-toolbar__actions cx-toolbar-utilities" }, Ft = ["disabled"], It = {
	key: 0,
	class: "ui-list-feedback is-error cx-feedback",
	role: "alert"
}, Lt = /* @__PURE__ */ n({
	__name: "CodexCredentials",
	props: { callbacks: {} },
	setup(e, { expose: t }) {
		let n = e, i = wt(), { items: c, facets: u, total: f, page: m, size: _, pages: v, archived: b, selected: x, loading: O, error: k, visible: M, filters: N } = i, P = Ct({
			selected: x,
			items: c,
			archived: b,
			refresh: i.refresh,
			callbacks: n.callbacks
		}), { busy: F, uploadProgress: I } = P, L = S(), R = S(null), z = le(() => !0), B = y(() => de(N, u.value)), V = [
			{
				kind: "refreshToken",
				id: "btnCodexRefreshTokenBulkV2",
				label: "刷新 OAuth Token",
				title: "使用 refresh_token 刷新选中凭证，不需要邮箱验证码或短信"
			},
			{
				kind: "reauthorize",
				id: "btnCodexReauthorizeBulkV2",
				label: "重跑 Codex 授权",
				title: "重新执行 Codex OAuth 授权；按实际验证要求使用邮箱 OTP 和手机接码"
			},
			{
				kind: "downloadBulk",
				id: "btnCodexDownloadBulkV2",
				label: "下载凭证",
				title: "从数据库读取选中凭证，打包成一个 JSON 文件下载"
			},
			{
				kind: "downloadBulkCpa",
				id: "btnCodexDownloadBulkCpaV2",
				label: "从 CPA 下载",
				title: "从 CPA 下载真实 Codex JSON，打包为 ZIP"
			},
			{
				kind: "uploadSub2",
				id: "btnCodexUploadSub2V2",
				label: "上传 sub2api",
				title: "把选中的本地 Codex OAuth 凭证上传到 sub2api"
			},
			{
				kind: "archiveBulk",
				id: "btnCodexArchiveBulkV2",
				label: "归档选中",
				title: "归档或恢复选中的 Codex 凭证"
			},
			{
				kind: "deleteBulk",
				id: "btnCodexDeleteBulkV2",
				label: "删除选中",
				title: "删除数据库中选中的 Codex 凭证及导出状态",
				danger: !0
			}
		];
		function H(e) {
			e || (R.value = null), i.setVisible(e);
		}
		function U(e) {
			R.value = null, i.setArchived(e);
		}
		async function W() {
			await i.refresh();
		}
		function G(e, t) {
			P.run(e, [t.filename], t);
		}
		return s(z, (e) => {
			e || (R.value = null);
		}, { flush: "sync" }), t({
			refresh: W,
			setVisible: H,
			setArchived: U
		}), (e, t) => C((r(), E("section", Tt, [h("div", Et, [
			h("div", Dt, [h("div", Ot, [
				h("span", kt, [D(g(T(f).toLocaleString()) + " 个凭证", 1), T(b) ? (r(), E("span", At, " · 已归档")) : l("", !0)]),
				T(x).size ? (r(), E("span", jt, "已选 " + g(T(x).size) + " 项", 1)) : l("", !0),
				T(x).size ? (r(), E("div", Mt, [(r(), E(d, null, a(V, (e) => h("button", {
					id: e.id,
					key: e.kind,
					type: "button",
					class: p(["ui-button", { "ui-button--danger": e.danger }]),
					title: e.title,
					disabled: T(F),
					onClick: (t) => T(P).run(e.kind)
				}, g(e.kind === "archiveBulk" && T(b) ? "恢复选中" : e.label), 11, Nt)), 64))])) : l("", !0),
				o(A, {
					items: B.value,
					onRemove: T(i).removeFilter
				}, null, 8, ["items", "onRemove"])
			]), h("div", Pt, [
				o(Se, {
					"model-value": T(N),
					facets: T(u),
					open: T(z) && R.value === "all",
					"onUpdate:modelValue": T(i).updateFilters,
					"onUpdate:open": t[0] ||= (e) => R.value = e ? "all" : null
				}, null, 8, [
					"model-value",
					"facets",
					"open",
					"onUpdate:modelValue"
				]),
				B.value.length ? (r(), E("button", {
					key: 0,
					id: "btnResetCodexFiltersV2",
					type: "button",
					class: "ui-link",
					onClick: t[1] ||= (...e) => T(i).resetFilters && T(i).resetFilters(...e)
				}, " 清除筛选")) : l("", !0),
				T(I) ? (r(), E("button", {
					key: 1,
					id: "btnCodexUploadProgressV2",
					type: "button",
					class: "ui-button",
					onClick: t[2] ||= (...e) => T(P).showProgress && T(P).showProgress(...e)
				}, " 查看上传进度")) : l("", !0),
				h("button", {
					id: "btnResetCodexColumnsV2",
					type: "button",
					class: "ui-link cx-reset-columns",
					title: "恢复 Codex 列表默认列宽",
					onClick: t[3] ||= (e) => L.value?.resetColumns()
				}, " 恢复列宽"),
				h("button", {
					id: "btnRefreshCodexV2",
					type: "button",
					class: "ui-button ui-refresh-button",
					disabled: T(O),
					onClick: W
				}, g(T(O) ? "刷新中…" : "刷新"), 9, Ft)
			])]),
			T(k) && T(c).length ? (r(), E("div", It, [h("span", null, g(T(k)), 1), h("button", {
				type: "button",
				class: "ui-link",
				onClick: W
			}, "重试")])) : l("", !0),
			o(ut, {
				ref_key: "table",
				ref: L,
				items: T(c),
				selected: T(x),
				filters: T(N),
				facets: T(u),
				loading: T(O),
				error: T(k),
				busy: T(F),
				visible: T(M) && T(z),
				"open-filter": R.value,
				"onUpdate:openFilter": t[4] ||= (e) => R.value = e,
				"onUpdate:filters": T(i).updateFilters,
				onSelect: T(i).toggle,
				onSelectPage: T(i).togglePage,
				onAction: G,
				onRetry: W
			}, null, 8, [
				"items",
				"selected",
				"filters",
				"facets",
				"loading",
				"error",
				"busy",
				"visible",
				"open-filter",
				"onUpdate:filters",
				"onSelect",
				"onSelectPage"
			]),
			o(j, {
				page: T(m),
				size: T(_),
				pages: T(v),
				total: T(f),
				busy: T(O),
				"page-sizes": [
					10,
					20,
					30,
					50,
					100
				],
				label: "Codex 凭证分页",
				"onUpdate:page": T(i).setPage,
				"onUpdate:size": T(i).setSize
			}, null, 8, [
				"page",
				"size",
				"pages",
				"total",
				"busy",
				"onUpdate:page",
				"onUpdate:size"
			])
		])], 512)), [[w, T(M)]]);
	}
});
// src/codex.ts
function Rt(e, t) {
	return x(Lt, { callbacks: t }).mount(e);
}
export { Rt as mountCodexCredentials };
