import { $ as e, A as t, C as n, F as r, G as i, H as a, K as o, L as s, Q as c, S as l, V as u, _ as d, c as f, d as p, dt as m, g as h, h as g, j as _, k as v, l as y, lt as b, m as x, mt as S, n as C, pt as w, s as T, tt as E, v as D, x as O } from "./_plugin-vue_export-helper-DEroNXrJ.js";
import { n as k, r as A, t as j } from "./ListFilterSummary-DYPOWdLS.js";
import { t as M } from "./ListPagination-JnIXFJcm.js";
import { i as N, n as P, r as F, t as I } from "./PopoverTrigger-CyZVnFyy.js";
import { n as L, t as R } from "./ColumnResizer-a0P1Gypo.js";
import { t as z } from "./TableState-0Tih13KL.js";
import { t as B } from "./time-DOD6oyhP.js";
import { n as V, r as H, t as U } from "./client-B5R_MNgP.js";
import { n as W, r as ee } from "./taskIds-BlchWwUp.js";
import { a as G, i as te, n as ne, t as re } from "./bulkMutations-3wwPI3-H.js";
import { n as ie, t as ae } from "./pagination-Zv8HJD-5.js";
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
], oe = {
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
	return e === "plan" ? t === "unqueried" ? "未查询" : t ? t.charAt(0).toUpperCase() + t.slice(1) : "-" : oe[e]?.[t] || t || "-";
}
function se(e, t) {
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
function ce(e, t) {
	let n = { ...e };
	for (let e of K.find((e) => e.key === t)?.fields || []) n[e] = "";
	return n;
}
// src/features/codex/CodexFilters.vue?vue&type=script&setup=true&lang.ts
var le = { class: "cx-filter-fields" }, ue = {
	key: 0,
	class: "cx-filter-field"
}, de = {
	class: "list-filter-options",
	role: "radiogroup",
	"aria-label": "选择筛选列"
}, fe = ["data-filter-value"], pe = [
	"name",
	"value",
	"checked",
	"onChange"
], me = {
	key: 1,
	class: "list-filter-options"
}, he = { class: "cx-sr-only" }, ge = { class: "list-filter-option" }, _e = ["name", "checked"], ve = [
	"name",
	"value",
	"checked",
	"onChange",
	"onClick"
], ye = [
	"type",
	"aria-label",
	"value",
	"placeholder",
	"onInput"
], be = { class: "list-filter-actions" }, xe = /* @__PURE__ */ n({
	__name: "CodexFilters",
	props: {
		modelValue: {},
		facets: {},
		open: { type: Boolean },
		column: {}
	},
	emits: ["update:modelValue", "update:open"],
	setup(e, { emit: t }) {
		let n = e, a = t, o = E("q"), c = u();
		function h(e) {
			o.value = e;
		}
		let _ = x(() => n.column || K.find((e) => e.key === o.value) || K[0]), v = x(() => n.column ? n.column.fields.some((e) => !!n.modelValue[e]) : Object.values(n.modelValue).some(Boolean)), C = x(() => se(n.modelValue, n.facets).find((e) => e.key === _.value.key)?.label || ""), w = x(() => {
			let e = _.value.fields[0], t = (n.facets[_.value.key] || []).filter((e) => _.value.key !== "status" || e.value !== "archived"), r = n.modelValue[e], i = t.filter((e) => Number(e.count) > 0 || e.value === r).map((e) => ({
				...e,
				label: e.label || q(_.value.key, e.value)
			}));
			return r && !i.some((e) => e.value === r) && i.unshift({
				value: r,
				label: q(_.value.key, r),
				count: 0
			}), i;
		});
		function T(e, t) {
			a("update:modelValue", {
				...n.modelValue,
				[e]: t
			});
		}
		function k() {
			a("update:modelValue", ce(n.modelValue, _.value.key)), a("update:open", !1);
		}
		function j(e, t, n) {
			e.detail <= 0 || (T(t, n), a("update:open", !1));
		}
		return (t, n) => (r(), D("div", { class: m({ "cx-all-filters": !e.column }) }, [l(A, {
			label: e.column?.label || "凭证",
			"trigger-label": e.column ? void 0 : "筛选",
			active: v.value,
			summary: C.value,
			open: e.open,
			"onUpdate:open": n[4] ||= (e) => a("update:open", e)
		}, {
			default: i(() => [g("div", le, [
				e.column ? d("", !0) : (r(), D("div", ue, [n[5] ||= O("筛选列", -1), g("div", de, [(r(!0), D(p, null, s(b(K), (e) => (r(), D("label", {
					key: e.key,
					class: "list-filter-option",
					"data-filter-value": e.key
				}, [g("input", {
					type: "radio",
					name: `${b(c)}-column`,
					value: e.key,
					checked: o.value === e.key,
					onChange: (t) => h(e.key)
				}, null, 40, pe), g("span", null, S(e.label), 1)], 8, fe))), 128))])])),
				_.value.kind === "enum" ? (r(), D("fieldset", me, [
					g("legend", he, S(_.value.label), 1),
					g("label", ge, [g("input", {
						type: "radio",
						name: b(c),
						value: "",
						checked: !e.modelValue[_.value.fields[0]],
						onChange: n[0] ||= (e) => T(_.value.fields[0], ""),
						onClick: n[1] ||= (e) => j(e, _.value.fields[0], "")
					}, null, 40, _e), n[6] ||= g("span", null, "全部", -1)]),
					(r(!0), D(p, null, s(w.value, (t) => (r(), D("label", {
						class: "list-filter-option",
						key: t.value
					}, [
						g("input", {
							type: "radio",
							name: b(c),
							value: t.value,
							checked: e.modelValue[_.value.fields[0]] === t.value,
							onChange: (e) => T(_.value.fields[0], t.value),
							onClick: (e) => j(e, _.value.fields[0], t.value)
						}, null, 40, ve),
						g("span", null, S(t.label), 1),
						g("small", null, S(t.count), 1)
					]))), 128))
				])) : (r(!0), D(p, { key: 2 }, s(_.value.fields, (t, i) => (r(), D("label", {
					key: t,
					class: "cx-filter-field"
				}, [O(S(_.value.kind === "date-range" ? i ? "截止日期" : "开始日期" : _.value.label) + " ", 1), g("input", {
					type: _.value.kind === "text" ? "text" : "date",
					"aria-label": _.value.kind === "date-range" ? i ? "截止日期" : "开始日期" : _.value.label,
					value: e.modelValue[t],
					placeholder: _.value.placeholder,
					autocomplete: "off",
					onInput: (e) => T(t, e.target.value),
					onKeydown: n[2] ||= f(y((e) => a("update:open", !1), ["prevent"]), ["enter"])
				}, null, 40, ye)]))), 128)),
				g("div", be, [g("button", {
					type: "button",
					onClick: k
				}, "清除此列"), g("button", {
					type: "button",
					class: "list-filter-primary",
					onClick: n[3] ||= (e) => a("update:open", !1)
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
}), Se = {
	key: "workspace_name",
	label: "空间名称"
}, J = [
	K[0],
	Se,
	...K.slice(1)
], Ce = "gpt_console_table_widths_codex", we = "gpt_console_table_total_codex", Y = [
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
], Te = 160, Ee = J.indexOf(Se) + 1;
function De(e) {
	return [
		...e.slice(0, Ee),
		Te,
		...e.slice(Ee)
	];
}
function Oe() {
	try {
		let e = JSON.parse(localStorage.getItem(Ce) || "null");
		if (!Array.isArray(e) || e.length !== Y.length || !e.every((e) => typeof e == "number" && Number.isFinite(e) && e > 0)) return;
		let t = Number(localStorage.getItem(we)), n = Number.isFinite(t) && t > 0 ? t : Y.reduce((e, t) => e + t, 0), r = e.reduce((e, t) => e + t, 0), i = e.map((e) => e / r * n);
		if (i.every((e) => Number.isFinite(e) && e > 0)) return De(i);
	} catch {}
}
function ke() {
	let e = L({
		defaults: De(Y),
		storageKey: Ce,
		totalStorageKey: we,
		min: 28,
		max: 2e3
	}), t = Oe();
	return t && (e.widths.value = t), e;
}
// src/features/codex/presentation.ts
function Ae(e) {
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
function je(e) {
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
function Me(e) {
	let t = String(e || "").toLowerCase();
	return t === "plus" ? "active" : t === "pro" ? "warning" : t === "team" ? "success" : "neutral";
}
// src/features/codex/CodexTable.vue?vue&type=script&setup=true&lang.ts
var Ne = ["aria-busy"], Pe = {
	scope: "col",
	class: "ui-col-check"
}, Fe = [
	"checked",
	"indeterminate",
	"disabled"
], Ie = { key: 1 }, Le = {
	class: "ui-col-check cx-check",
	"data-label": "选择"
}, Re = [
	"aria-label",
	"checked",
	"disabled",
	"onChange"
], ze = {
	class: "cx-identity",
	"data-label": "邮箱 / 文件"
}, Be = ["title"], Ve = {
	class: "cx-workspace-name",
	"data-label": "空间名称"
}, He = {
	class: "cx-extra",
	"data-label": "Plan"
}, Ue = {
	class: "cx-extra",
	"data-label": "凭证状态"
}, We = {
	class: "cx-extra",
	"data-label": "OAuth 状态"
}, Ge = {
	class: "cx-extra cx-account-id",
	"data-label": "Account ID"
}, Ke = {
	class: "cx-extra",
	"data-label": "Sub2API ID"
}, qe = {
	class: "cx-extra ui-time",
	"data-label": "更新时间"
}, Je = {
	class: "cx-extra ui-time",
	"data-label": "过期时间"
}, Ye = {
	class: "cx-actions",
	"data-label": "操作"
}, Xe = { class: "ui-row-actions cx-row-actions" }, Ze = [
	"data-codex-download",
	"disabled",
	"onClick"
], Qe = ["aria-label", "disabled"], $e = {
	class: "cx-menu-actions",
	role: "group",
	"aria-label": "凭证操作"
}, et = [
	"data-codex-download",
	"disabled",
	"onClick"
], tt = [
	"data-codex-reauthorize",
	"disabled",
	"onClick"
], nt = [
	"data-codex-download-cpa",
	"disabled",
	"onClick"
], rt = [
	"data-codex-refresh-token",
	"disabled",
	"onClick"
], it = [
	"data-codex-upload-sub2",
	"disabled",
	"onClick"
], at = [
	"data-codex-reset",
	"disabled",
	"onClick"
], ot = [
	"data-codex-archive",
	"data-archived",
	"disabled",
	"onClick"
], st = [
	"data-codex-delete",
	"disabled",
	"onClick"
], ct = /* @__PURE__ */ n({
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
		let o = e, c = n, { widths: u, total: f, resize: _, resizeWithKeyboard: y, resetColumns: C } = ke(), T = x(() => o.items.length > 0 && o.items.every((e) => o.selected.has(e.filename))), A = x(() => !T.value && o.items.some((e) => o.selected.has(e.filename))), j = x(() => {
			let e = /* @__PURE__ */ new Map();
			return o.items.map((t) => {
				let n = JSON.stringify([t.filename, t.sub2api_account_id ?? null]), r = e.get(n) ?? 0;
				return e.set(n, r + 1), {
					row: t,
					key: JSON.stringify([n, r]),
					credential: Ae(t),
					oauth: je(t)
				};
			});
		}), M = E(null);
		a(() => o.visible, (e) => {
			e || (M.value = null);
		}), a(() => o.items, () => {
			M.value = null;
		});
		function L(e, t) {
			t ? M.value = e : M.value === e && (M.value = null);
		}
		function V(e, t) {
			o.busy || (M.value = null, c("action", e, t));
		}
		function H(e) {
			return e == null || e === "" ? "—" : String(e);
		}
		return t({ resetColumns: C }), (t, n) => (r(), D("div", {
			class: "ui-table-scroll cx-table-scroll",
			tabindex: "0",
			"aria-label": "Codex 凭证列表，可横向滚动",
			"aria-busy": e.loading
		}, [g("table", {
			class: "ui-table ui-table--sticky-end cx-table",
			style: w({ "--ui-table-width": `${b(f)}px` })
		}, [
			n[4] ||= g("caption", { class: "ui-sr-only" }, "Codex 凭证，支持跨页选择", -1),
			g("colgroup", null, [(r(!0), D(p, null, s(b(u), (e, t) => (r(), D("col", {
				key: t,
				style: w({ width: `${e}px` })
			}, null, 4))), 128))]),
			g("thead", null, [g("tr", null, [
				g("th", Pe, [g("input", {
					type: "checkbox",
					"aria-label": "全选当前页 Codex 凭证",
					checked: T.value,
					indeterminate: A.value,
					disabled: !e.items.length || e.busy,
					onChange: n[0] ||= (e) => c("selectPage", e.target.checked)
				}, null, 40, Fe)]),
				(r(!0), D(p, null, s(b(J), (t, i) => (r(), D("th", {
					key: t.key,
					scope: "col"
				}, ["fields" in t ? (r(), h(xe, {
					key: 0,
					column: t,
					"model-value": e.filters,
					facets: e.facets,
					open: e.visible && e.openFilter === t.key,
					"onUpdate:modelValue": n[1] ||= (e) => c("update:filters", e),
					"onUpdate:open": (e) => c("update:openFilter", e ? t.key : null)
				}, null, 8, [
					"column",
					"model-value",
					"facets",
					"open",
					"onUpdate:open"
				])) : (r(), D("span", Ie, S(t.label), 1)), l(R, {
					label: t.label,
					onStart: (e) => b(_)(i + 1, e),
					onNudge: (e) => b(y)(i + 1, e)
				}, null, 8, [
					"label",
					"onStart",
					"onNudge"
				])]))), 128)),
				n[3] ||= g("th", { scope: "col" }, "操作", -1)
			])]),
			g("tbody", null, [(r(!0), D(p, null, s(j.value, ({ row: t, key: n, credential: a, oauth: o }) => (r(), D("tr", {
				key: n,
				class: m({ "is-selected": e.selected.has(t.filename) })
			}, [
				g("td", Le, [g("input", {
					type: "checkbox",
					"aria-label": `选择凭证 ${t.filename}`,
					checked: e.selected.has(t.filename),
					disabled: e.busy,
					onChange: (e) => c("select", t.filename, e.target.checked)
				}, null, 40, Re)]),
				g("td", ze, [l(k, {
					text: t.email || t.filename,
					secondary: t.email ? t.filename : void 0,
					title: `${t.email || ""} · 文件：${t.filename}${t.archived ? " · 已归档" : ""}`
				}, null, 8, [
					"text",
					"secondary",
					"title"
				]), g("div", {
					class: "cx-mobile-summary",
					title: [
						H(t.plan),
						a.title,
						o.title
					].join("；")
				}, S([
					H(t.plan),
					a.label,
					o.label
				].join(" · ")), 9, Be)]),
				g("td", Ve, [l(k, { text: H(t.workspace_name) }, null, 8, ["text"])]),
				g("td", He, [l(k, { text: H(t.plan) }, {
					default: i(() => [t.plan ? (r(), D("span", {
						key: 0,
						class: m(["ui-badge cx-badge", `ui-badge--${b(Me)(t.plan)}`])
					}, S(t.plan), 3)) : (r(), D(p, { key: 1 }, [O("—")], 64))]),
					_: 2
				}, 1032, ["text"])]),
				g("td", Ue, [l(k, {
					text: a.label,
					title: a.title,
					tone: a.tone
				}, {
					default: i(() => [g("span", { class: m(["ui-badge cx-badge", `ui-badge--${a.tone}`]) }, S(a.label), 3)]),
					_: 2
				}, 1032, [
					"text",
					"title",
					"tone"
				])]),
				g("td", We, [l(k, {
					text: o.label,
					title: o.title,
					tone: o.tone
				}, {
					default: i(() => [g("span", { class: m(["ui-badge cx-badge", `ui-badge--${o.tone}`]) }, S(o.label), 3)]),
					_: 2
				}, 1032, [
					"text",
					"title",
					"tone"
				])]),
				g("td", Ge, [l(k, {
					text: H(t.account_id),
					title: t.account_id ? String(t.account_id) : void 0
				}, null, 8, ["text", "title"])]),
				g("td", Ke, [l(k, { text: H(t.sub2api_account_id) }, null, 8, ["text"])]),
				g("td", qe, [l(k, v({ ref_for: !0 }, b(B)(t.mtime), { title: H(t.mtime) }), null, 16, ["title"])]),
				g("td", Je, [l(k, v({ ref_for: !0 }, b(B)(t.expired), { title: H(t.expired) }), null, 16, ["title"])]),
				g("td", Ye, [g("div", Xe, [g("button", {
					type: "button",
					class: "ui-link cx-direct-download",
					"data-codex-download": t.filename,
					disabled: e.busy,
					onClick: (e) => V("download", t)
				}, "下载凭证", 8, Ze), l(b(N), {
					open: e.visible && M.value === n,
					modal: !1,
					"onUpdate:open": (e) => L(n, e)
				}, {
					default: i(() => [l(b(I), { "as-child": "" }, {
						default: i(() => [g("button", {
							type: "button",
							class: "ui-link",
							"aria-label": `更多操作 ${t.filename}`,
							disabled: e.busy
						}, "更多", 8, Qe)]),
						_: 2
					}, 1024), l(b(P), null, {
						default: i(() => [l(b(F), {
							class: "cx-row-menu",
							"aria-label": `${t.email || t.filename} 的凭证详情与操作`,
							side: "bottom",
							align: "end",
							"side-offset": 6,
							"collision-padding": 10,
							"hide-when-detached": ""
						}, {
							default: i(() => [g("div", $e, [
								g("button", {
									type: "button",
									"data-codex-download": t.filename,
									disabled: e.busy,
									onClick: (e) => V("download", t)
								}, "下载凭证", 8, et),
								g("button", {
									type: "button",
									"data-codex-reauthorize": t.filename,
									disabled: e.busy,
									onClick: (e) => V("reauthorize", t)
								}, "重跑授权", 8, tt),
								g("button", {
									type: "button",
									"data-codex-download-cpa": t.filename,
									disabled: e.busy,
									onClick: (e) => V("downloadCpa", t)
								}, "从 CPA 下载", 8, nt),
								g("button", {
									type: "button",
									"data-codex-refresh-token": t.filename,
									disabled: e.busy,
									onClick: (e) => V("refreshToken", t)
								}, "刷新 OAuth Token", 8, rt),
								g("button", {
									type: "button",
									"data-codex-upload-sub2": t.filename,
									disabled: e.busy,
									onClick: (e) => V("uploadSub2", t)
								}, "上传 sub2api", 8, it),
								Number(t.exported_count || 0) > 0 ? (r(), D("button", {
									key: 0,
									type: "button",
									"data-codex-reset": t.filename,
									disabled: e.busy,
									onClick: (e) => V("reset", t)
								}, "重置标记", 8, at)) : d("", !0),
								g("button", {
									type: "button",
									"data-codex-archive": t.filename,
									"data-archived": t.archived ? "0" : "1",
									disabled: e.busy,
									onClick: (e) => V("archive", t)
								}, S(t.archived ? "恢复" : "归档"), 9, ot),
								g("button", {
									type: "button",
									class: "cx-danger",
									"data-codex-delete": t.filename,
									disabled: e.busy,
									onClick: (e) => V("delete", t)
								}, "删除凭证", 8, st)
							])]),
							_: 2
						}, 1032, ["aria-label"])]),
						_: 2
					}, 1024)]),
					_: 2
				}, 1032, ["open", "onUpdate:open"])])])
			], 2))), 128)), e.items.length ? d("", !0) : (r(), h(z, {
				key: 0,
				colspan: b(J).length + 2,
				loading: e.loading,
				error: e.error,
				"loading-title": "正在加载授权凭证",
				"loading-text": "正在同步 OAuth 与导出状态",
				"error-title": "凭证列表加载失败",
				title: "没有匹配的凭证",
				text: "可调整筛选条件，或清除全部筛选。",
				"retry-label": "重新加载",
				onRetry: n[2] ||= (e) => c("retry")
			}, null, 8, [
				"colspan",
				"loading",
				"error"
			]))])
		], 4)], 8, Ne));
	}
});
// src/api/codex.ts
function lt() {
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
	return H(`/api/codex/${e}`, {
		method: "POST",
		headers: { "Content-Type": "application/json" },
		body: JSON.stringify(t)
	}, n);
}
async function Z(e, t, n) {
	return te(await G(ne, `/api/codex/${e}`, t, n), "codex", e === "delete-bulk" ? "delete" : "update");
}
function Q(e) {
	return e && typeof e == "object" && !Array.isArray(e) ? e : {};
}
function ut(e) {
	let t = ee(e), n = Q(t), r = Q(n.error), i = [typeof n.error == "string" ? n.error : r.message, n.message].some((e) => typeof e == "string" && e.trim());
	if (n.ok !== !1 || i || !Array.isArray(n.skipped)) return t;
	let a = n.skipped.map(Q).filter((e) => typeof e.reason == "string" && !!e.reason.trim()), o = a.map((e) => {
		let t = e.reason.trim();
		if (e.reason_code !== "account_busy") return t;
		try {
			let n = W(e.task_id);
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
function dt(e, t) {
	let n = /filename\*=UTF-8''([^;]+)/i.exec(e)?.[1], r = /filename=(?:"([^"]+)"|([^;]+))/i.exec(e), i = r?.[1] || r?.[2]?.trim() || t;
	if (n) try {
		i = decodeURIComponent(n.trim());
	} catch {}
	return i.replace(/[\\/\x00-\x1f\x7f]/g, "_") || t;
}
function ft(e, t) {
	let n = e.error, r = typeof n == "string" ? n : Q(n).message, i = Array.isArray(e.errors) ? e.errors.slice(0, 3).map((e) => {
		let t = Q(e);
		return typeof t.filename == "string" && typeof t.error == "string" ? `${t.filename}: ${t.error}` : "";
	}).filter(Boolean) : [];
	return new U((typeof r == "string" ? r : `下载失败（HTTP ${t}）`) + (i.length ? `；${i.join("；")}` : ""), t, typeof Q(n).code == "string" ? String(Q(n).code) : typeof e.error_code == "string" ? e.error_code : "");
}
async function pt(e, t, n, r, i) {
	let a = await fetch(e, {
		credentials: "same-origin",
		...i ? {
			method: "POST",
			headers: { "Content-Type": "application/json" },
			body: JSON.stringify(i)
		} : {}
	});
	if (a.status === 401 || a.redirected) throw new U("登录已失效，请重新登录后刷新。", a.status);
	let o = (a.headers.get("Content-Type") || "").toLowerCase(), s = a.headers.get("Content-Disposition") || "", c = await a.blob();
	if (!c.size) throw new U("下载返回空文件。", a.status);
	let l = {};
	if (o.includes("application/json")) {
		try {
			let e = JSON.parse(await c.text());
			if (!e || typeof e != "object" || Array.isArray(e)) throw Error("invalid");
			l = Q(e);
		} catch {
			throw new U("下载返回无效 JSON。", a.status);
		}
		if (!a.ok || l.ok === !1 || l.error) throw ft(l, a.status);
	} else if (!a.ok) throw new U(`下载失败（HTTP ${a.status}）`, a.status);
	if (!/attachment/i.test(s)) throw new U("服务返回了非下载附件，请刷新后重试。", a.status);
	if (r === "zip" ? !o.includes("application/zip") : !o.includes("application/json")) throw new U("服务返回了非下载内容，请刷新后重试。", a.status);
	let u = r === "single" ? n : [], d = 0;
	if (r === "bulk") {
		if (!Array.isArray(l.credentials) || typeof l.count != "number") throw new U("下载返回无效的批量凭证附件。", a.status);
		u = Array.isArray(l.credentials) ? l.credentials.map((e) => Q(e).filename).filter((e) => typeof e == "string" && n.includes(e)) : [], d = Array.isArray(l.errors) ? l.errors.length : 0;
	}
	return {
		blob: c,
		filename: dt(s, t),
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
		return H(`/api/codex?${n}`, { signal: t });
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
	reauthorize: (e) => X("retry-bulk", { filenames: e }, ut),
	uploadSub2: (e) => X("upload-sub2-bulk", { filenames: e }),
	download: (e, t = !1) => pt(`/api/codex/${t ? "download-from-cpa" : "download"}/${encodeURIComponent(e)}`, t ? e.replace(/-cpa-callback\.json$/i, "-free.json") : e, [e], "single"),
	downloadBulk: (e, t = !1) => pt(`/api/codex/${t ? "download-bulk-from-cpa" : "download-bulk"}`, t ? "codex-cpa-bulk.zip" : "codex-bulk.json", e, t ? "zip" : "bulk", { filenames: e })
}, mt = /* @__PURE__ */ new Set([
	"download",
	"downloadCpa",
	"archive",
	"delete",
	"reset"
]), ht = /* @__PURE__ */ new Set([
	"refreshToken",
	"reauthorize",
	"uploadSub2"
]), gt = {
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
function _t(e) {
	return e instanceof Error ? e.message : "请求失败，请稍后重试。";
}
function vt(e = []) {
	return e.filter((e) => e.accepted !== !1).map((e) => e.filename).filter((e) => typeof e == "string" && !!e);
}
function yt(e) {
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
function bt(e, t, n, r, i) {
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
function xt(e) {
	let t = E(!1), n = E(""), r = E(!1), { callbacks: i } = e;
	function a(t, n) {
		let r = new Set(e.selected.value), i = new Set(n);
		for (let e of t) i.has(e) && r.delete(e);
		e.selected.value = r;
	}
	async function o() {
		try {
			await e.refresh();
		} catch (e) {
			n.value = `操作已完成，但列表刷新失败：${_t(e)}`, i.notify(n.value);
		}
	}
	async function s(s, c, l) {
		if (t.value) return;
		let u = [...new Set((c ?? [...e.selected.value]).filter((e) => !!e))];
		if (!u.length) return;
		t.value = !0, n.value = "";
		let d = !(l?.archived ?? e.archived.value);
		try {
			let t = mt.has(s) ? 1 : ht.has(s) ? 500 : 1e3;
			if (u.length > t) throw Error(`单次最多 ${t} 个凭证，请调整选择后重试。`);
			let n = bt(s, u, d, e, l);
			if (n && !await i.confirm(n)) return;
			let c = u[0];
			switch (s) {
				case "download":
				case "downloadCpa":
				case "downloadBulk":
				case "downloadBulkCpa": {
					let e = s === "downloadBulk" || s === "downloadBulkCpa", t = s === "downloadCpa" || s === "downloadBulkCpa", n = e ? await $.downloadBulk(u, t) : await $.download(c, t);
					yt(n), e && a(n.acknowledged, u), i.notify(e ? t ? "已从 CPA 下载 ZIP，成功与失败详情见 manifest.json" : n.acknowledged.length ? `已打包下载 ${n.acknowledged.length} 个${n.failed ? `，${n.failed} 个失败` : ""}` : "成功 0 个，已下载错误清单" : t ? "已从 CPA 下载" : "已下载 JSON"), await o();
					break;
				}
				case "archive":
				case "archiveBulk": {
					let e = s === "archive" ? await $.archive(c, d) : await $.archiveBulk(u, d, { onAccepted: (e) => i.notify(`批量命令已受理，正在执行（命令 ${e.command_id}）`) });
					a(s === "archive" ? e.filename ? [e.filename] : [] : (e.updated || []).map((e) => e.filename), u), i.notify(s === "archive" ? d ? "已归档" : "已恢复" : `${d ? "归档" : "恢复"}成功 ${e.updated_count || 0} 个${e.skipped?.length ? `，未完成 ${e.skipped.length} 个` : ""}`), await o();
					break;
				}
				case "delete":
				case "deleteBulk": {
					let e = s === "delete" ? await $.delete(c) : await $.deleteBulk(u, { onAccepted: (e) => i.notify(`批量命令已受理，正在执行（命令 ${e.command_id}）`) });
					a(typeof e.deleted == "string" ? [e.deleted] : e.deleted || [], u);
					let t = e.skipped?.length || 0;
					i.notify(s === "delete" ? "Codex 凭证已删除" : `已删除 ${e.deleted_count || 0} 个${t ? `，跳过 ${t} 个` : ""}`), await o();
					break;
				}
				case "reset":
					await $.reset(c), i.notify("已重置"), await o();
					break;
				case "refreshToken":
				case "reauthorize": {
					let e = s === "refreshToken" ? await $.refreshToken(u) : await $.reauthorize(u);
					a(vt(e.started), u);
					let t = e.skipped?.length || 0;
					i.notify(t ? `已开始${s === "refreshToken" ? "刷新" : "重跑"} ${e.started_count || 0} 个，跳过 ${t} 个` : e.message || `已开始${s === "refreshToken" ? "刷新 OAuth Token" : "重跑 Codex 授权"}`), i.openTasks(s === "refreshToken" ? "codex_token_refresh" : "codex_retry");
					break;
				}
				case "uploadSub2": {
					let e = await $.uploadSub2(u), t = (e.failed_count || 0) + (e.skipped_count || 0);
					if (a(vt(e.accepted ? e.queued : e.uploaded), u), e.accepted) {
						let n = (e.queued || []).some((e) => e.accepted && Number(e.task_id));
						i.notify(`手动上传已入队 ${e.queued_count || 0} 个${t ? `，${t} 个未入队` : ""}${n ? "，可点击“查看上传进度”查看最终结果" : ""}`), r.value ||= n;
					} else i.notify(t ? `已上传 ${e.uploaded_count || 0} 个，${t} 个未完成` : `已上传 ${e.uploaded_count || 0} 个到 sub2api`), await o();
					break;
				}
			}
		} catch (e) {
			n.value = e instanceof re ? e.message : `${gt[s]}失败: ${_t(e)}`, i.notify(n.value);
		} finally {
			t.value = !1;
		}
	}
	return {
		busy: t,
		error: n,
		uploadProgress: r,
		run: s,
		showProgress: () => i.openTasks()
	};
}
// src/features/codex/useCodexList.ts
function St() {
	let n = e(lt()), r = E([]), i = E({}), a = E(0), o = E(1), s = E(20), l = E(!1), u = E(/* @__PURE__ */ new Set()), d = E(!1), f = E(""), p = E(!1), m = x(() => ie(a.value, s.value)), h = /* @__PURE__ */ new Set([
		"q",
		"account_id",
		"sub2api_id"
	]), g = 0, _ = 0, v = !1, y = null, b;
	function S() {
		++g, ++_, clearTimeout(b), b = void 0, y?.abort(), y = null, d.value = !1;
	}
	function C() {
		return !v && p.value && !document.hidden;
	}
	function w(e = 0) {
		S();
		let n = _;
		if (!C()) return;
		let r = () => {
			n === _ && C() && D();
		};
		e ? b = setTimeout(r, e) : t(r);
	}
	function T(e) {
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
	async function D() {
		if (S(), !C()) return;
		let e = g, t = new AbortController();
		y = t, d.value = !0;
		try {
			for (let c = 0; c < 2; c++) {
				let u = {
					page: o.value,
					size: s.value,
					archived: l.value,
					filters: { ...n }
				}, d = await $.list(u, t.signal);
				if (e !== g || !C()) return;
				let p = Number(d.total);
				if (a.value = Number.isFinite(p) ? Math.max(0, Math.floor(p)) : 0, o.value > m.value) {
					if (o.value = m.value, !c) continue;
					r.value = [], f.value = "列表范围已变化，请刷新后重试";
					return;
				}
				r.value = d.accounts || [], i.value = T(d.facets || {}), f.value = "";
				return;
			}
		} catch (t) {
			e === g && !V(t) && (f.value = t instanceof Error ? t.message : "Codex 凭证加载失败");
		} finally {
			e === g && (d.value = !1, y = null);
		}
	}
	function O(e) {
		v || e === p.value || (p.value = e, e ? w() : S());
	}
	function k(e) {
		v || e === l.value || (l.value = e, u.value = /* @__PURE__ */ new Set(), r.value = [], i.value = {}, a.value = 0, o.value = 1, f.value = "", w());
	}
	function A(e) {
		if (v || !Number.isFinite(e)) return;
		let t = ae(Math.floor(e), a.value, s.value);
		t !== o.value && (o.value = t, w());
	}
	function j(e) {
		if (v || !Number.isFinite(e) || e < 1) return;
		let t = Math.min(500, Math.floor(e));
		t !== s.value && (s.value = t, o.value = 1, w());
	}
	function M(e) {
		if (v) return;
		let t = Object.keys(n).filter((t) => e[t] !== void 0 && e[t] !== n[t]);
		if (!t.length) return;
		for (let r of t) n[r] = e[r];
		o.value = 1;
		let r = t.every((e) => h.has(e));
		r || (u.value = /* @__PURE__ */ new Set()), w(r ? 250 : 0);
	}
	function N() {
		v || (Object.assign(n, lt()), u.value = /* @__PURE__ */ new Set(), o.value = 1, w());
	}
	function P(e) {
		M(ce(n, e));
	}
	function F(e, t) {
		let n = new Set(u.value);
		t ? n.add(e) : n.delete(e), u.value = n;
	}
	function I(e) {
		let t = new Set(u.value);
		for (let n of r.value) e ? t.add(n.filename) : t.delete(n.filename);
		u.value = t;
	}
	let L = () => {
		document.hidden ? S() : p.value && w();
	};
	return document.addEventListener("visibilitychange", L), c(() => {
		v = !0, S(), document.removeEventListener("visibilitychange", L);
	}), {
		filters: n,
		items: r,
		facets: i,
		total: a,
		page: o,
		size: s,
		pages: m,
		archived: l,
		selected: u,
		loading: d,
		error: f,
		visible: p,
		refresh: D,
		setVisible: O,
		setArchived: k,
		setPage: A,
		setSize: j,
		updateFilters: M,
		resetFilters: N,
		removeFilter: P,
		toggle: F,
		togglePage: I
	};
}
// src/features/codex/CodexCredentials.vue?vue&type=script&setup=true&lang.ts
var Ct = {
	class: "cx-root",
	"aria-label": "Codex 授权"
}, wt = { class: "ui-list cx-workspace" }, Tt = {
	id: "codexToolbarV2",
	class: "ui-list-toolbar cx-toolbar"
}, Et = { class: "ui-list-toolbar__main cx-toolbar-main" }, Dt = {
	class: "ui-list-count cx-count",
	role: "status"
}, Ot = { key: 0 }, kt = {
	key: 0,
	id: "codexSelectedHintV2",
	class: "cx-selected",
	role: "status"
}, At = {
	key: 1,
	class: "cx-bulk-actions",
	role: "group",
	"aria-label": "选中凭证批量操作"
}, jt = [
	"id",
	"title",
	"disabled",
	"onClick"
], Mt = { class: "ui-list-toolbar__actions cx-toolbar-utilities" }, Nt = ["disabled"], Pt = {
	key: 0,
	class: "ui-list-feedback is-error cx-feedback",
	role: "alert"
}, Ft = /* @__PURE__ */ n({
	__name: "CodexCredentials",
	props: { callbacks: {} },
	setup(e, { expose: t }) {
		let n = e, i = St(), { items: a, facets: c, total: u, page: f, size: h, pages: v, archived: y, selected: C, loading: w, error: k, visible: A, filters: N } = i, P = xt({
			selected: C,
			items: a,
			archived: y,
			refresh: i.refresh,
			callbacks: n.callbacks
		}), { busy: F, uploadProgress: I } = P, L = E(), R = E(null), z = E(!document.hidden), B = x(() => se(N, c.value)), V = [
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
		function ee(e, t) {
			P.run(e, [t.filename], t);
		}
		let G = () => {
			z.value = !document.hidden, document.hidden && (R.value = null);
		};
		return document.addEventListener("visibilitychange", G), _(() => document.removeEventListener("visibilitychange", G)), t({
			refresh: W,
			setVisible: H,
			setArchived: U
		}), (e, t) => o((r(), D("section", Ct, [g("div", wt, [
			g("div", Tt, [g("div", Et, [
				g("span", Dt, [O(S(b(u).toLocaleString()) + " 个凭证", 1), b(y) ? (r(), D("span", Ot, " · 已归档")) : d("", !0)]),
				b(C).size ? (r(), D("span", kt, "已选 " + S(b(C).size) + " 项", 1)) : d("", !0),
				b(C).size ? (r(), D("div", At, [(r(), D(p, null, s(V, (e) => g("button", {
					id: e.id,
					key: e.kind,
					type: "button",
					class: m(["ui-button", { "ui-button--danger": e.danger }]),
					title: e.title,
					disabled: b(F),
					onClick: (t) => b(P).run(e.kind)
				}, S(e.kind === "archiveBulk" && b(y) ? "恢复选中" : e.label), 11, jt)), 64))])) : d("", !0),
				l(j, {
					items: B.value,
					onRemove: b(i).removeFilter
				}, null, 8, ["items", "onRemove"])
			]), g("div", Mt, [
				l(xe, {
					"model-value": b(N),
					facets: b(c),
					open: z.value && R.value === "all",
					"onUpdate:modelValue": b(i).updateFilters,
					"onUpdate:open": t[0] ||= (e) => R.value = e ? "all" : null
				}, null, 8, [
					"model-value",
					"facets",
					"open",
					"onUpdate:modelValue"
				]),
				B.value.length ? (r(), D("button", {
					key: 0,
					id: "btnResetCodexFiltersV2",
					type: "button",
					class: "ui-link",
					onClick: t[1] ||= (...e) => b(i).resetFilters && b(i).resetFilters(...e)
				}, "清除筛选")) : d("", !0),
				b(I) ? (r(), D("button", {
					key: 1,
					id: "btnCodexUploadProgressV2",
					type: "button",
					class: "ui-button",
					onClick: t[2] ||= (...e) => b(P).showProgress && b(P).showProgress(...e)
				}, "查看上传进度")) : d("", !0),
				g("button", {
					id: "btnResetCodexColumnsV2",
					type: "button",
					class: "ui-link cx-reset-columns",
					title: "恢复 Codex 列表默认列宽",
					onClick: t[3] ||= (e) => L.value?.resetColumns()
				}, "恢复列宽"),
				g("button", {
					id: "btnRefreshCodexV2",
					type: "button",
					class: "ui-button ui-refresh-button",
					disabled: b(w),
					onClick: W
				}, S(b(w) ? "刷新中…" : "刷新"), 9, Nt)
			])]),
			b(k) && b(a).length ? (r(), D("div", Pt, [g("span", null, S(b(k)), 1), g("button", {
				type: "button",
				class: "ui-link",
				onClick: W
			}, "重试")])) : d("", !0),
			l(ct, {
				ref_key: "table",
				ref: L,
				items: b(a),
				selected: b(C),
				filters: b(N),
				facets: b(c),
				loading: b(w),
				error: b(k),
				busy: b(F),
				visible: b(A) && z.value,
				"open-filter": R.value,
				"onUpdate:openFilter": t[4] ||= (e) => R.value = e,
				"onUpdate:filters": b(i).updateFilters,
				onSelect: b(i).toggle,
				onSelectPage: b(i).togglePage,
				onAction: ee,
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
			l(M, {
				page: b(f),
				size: b(h),
				pages: b(v),
				total: b(u),
				busy: b(w),
				"page-sizes": [
					10,
					20,
					30,
					50,
					100
				],
				label: "Codex 凭证分页",
				"onUpdate:page": b(i).setPage,
				"onUpdate:size": b(i).setSize
			}, null, 8, [
				"page",
				"size",
				"pages",
				"total",
				"busy",
				"onUpdate:page",
				"onUpdate:size"
			])
		])], 512)), [[T, b(A)]]);
	}
});
// src/codex.ts
function It(e, t) {
	return C(Ft, { callbacks: t }).mount(e);
}
export { It as mountCodexCredentials };
