import { $ as e, A as t, C as n, F as r, K as i, L as a, S as o, U as s, V as c, _ as l, c as u, d, et as f, ft as p, g as m, h, ht as g, j as _, k as v, l as y, m as b, mt as x, n as S, nt as C, q as w, s as T, ut as E, v as D, x as O } from "./_plugin-vue_export-helper-BjR0h-zT.js";
import { n as k, r as A, t as j } from "./ListFilterSummary-8Ot7gR5M.js";
import { t as M } from "./ListPagination-BPrxmoJH.js";
import { a as N, i as P, n as F, r as I } from "./ChoiceSurface-B-5fEs9P.js";
import { t as L } from "./MobileListTools-BoCZQrpr.js";
import { n as R, t as z } from "./ColumnResizer-CQJ5BWt2.js";
import { n as B } from "./usePageScroll-LtKp46lw.js";
import { t as ee } from "./time-DOD6oyhP.js";
import { t as V } from "./FilterRadio-CFw_LniE.js";
import { n as H, r as U, t as W } from "./client-B5R_MNgP.js";
import { n as G, r as te } from "./taskIds-BbeylhNy.js";
import { a as ne, i as re, n as ie, t as ae } from "./bulkMutations-BfKWkyU9.js";
import { n as oe, t as se } from "./pagination-Zv8HJD-5.js";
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
], ce = {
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
	return e === "plan" ? t === "unqueried" ? "未查询" : t ? t.charAt(0).toUpperCase() + t.slice(1) : "-" : ce[e]?.[t] || t || "-";
}
function le(e, t) {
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
function ue(e, t) {
	let n = { ...e };
	for (let e of K.find((e) => e.key === t)?.fields || []) n[e] = "";
	return n;
}
// src/features/codex/CodexFilters.vue?vue&type=script&setup=true&lang.ts
var de = { class: "cx-filter-fields" }, fe = {
	key: 0,
	class: "cx-filter-field"
}, pe = {
	class: "list-filter-options",
	role: "radiogroup",
	"aria-label": "选择筛选列"
}, me = ["data-filter-value"], he = [
	"name",
	"value",
	"checked",
	"onChange"
], ge = {
	key: 1,
	class: "list-filter-options"
}, _e = { class: "cx-sr-only" }, ve = [
	"type",
	"aria-label",
	"value",
	"placeholder",
	"onInput"
], ye = { class: "list-filter-actions" }, be = /* @__PURE__ */ n({
	__name: "CodexFilters",
	props: {
		modelValue: {},
		facets: {},
		open: { type: Boolean },
		column: {}
	},
	emits: ["update:modelValue", "update:open"],
	setup(e, { emit: t }) {
		let n = e, s = t, f = C("q"), _ = c();
		function v(e) {
			f.value = e;
		}
		let x = b(() => n.column || K.find((e) => e.key === f.value) || K[0]), S = b(() => n.column ? n.column.fields.some((e) => !!n.modelValue[e]) : Object.values(n.modelValue).some(Boolean)), w = b(() => le(n.modelValue, n.facets).find((e) => e.key === x.value.key)?.label || ""), T = b(() => {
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
		function k(e, t) {
			s("update:modelValue", {
				...n.modelValue,
				[e]: t
			});
		}
		function j() {
			s("update:modelValue", ue(n.modelValue, x.value.key)), s("update:open", !1);
		}
		return (t, n) => (r(), D("div", { class: p({ "cx-all-filters": !e.column }) }, [o(A, {
			label: e.column?.label || "凭证",
			"trigger-label": e.column ? void 0 : "筛选",
			active: S.value,
			summary: w.value,
			open: e.open,
			"onUpdate:open": n[6] ||= (e) => s("update:open", e)
		}, {
			default: i(() => [h("div", de, [
				e.column ? l("", !0) : (r(), D("div", fe, [n[7] ||= O("筛选列", -1), h("div", pe, [(r(!0), D(d, null, a(E(K), (e) => (r(), D("label", {
					key: e.key,
					class: "list-filter-option",
					"data-filter-value": e.key
				}, [h("input", {
					type: "radio",
					name: `${E(_)}-column`,
					value: e.key,
					checked: f.value === e.key,
					onChange: (t) => v(e.key)
				}, null, 40, he), h("span", null, g(e.label), 1)], 8, me))), 128))])])),
				x.value.kind === "enum" ? (r(), D("fieldset", ge, [
					h("legend", _e, g(x.value.label), 1),
					o(V, {
						name: E(_),
						value: "",
						label: "全部",
						checked: !e.modelValue[x.value.fields[0]],
						onChange: n[0] ||= (e) => k(x.value.fields[0], e),
						onDone: n[1] ||= (e) => s("update:open", !1)
					}, null, 8, ["name", "checked"]),
					(r(!0), D(d, null, a(T.value, (t) => (r(), m(V, {
						key: t.value,
						name: E(_),
						value: t.value,
						label: t.label || t.value,
						count: t.count,
						checked: e.modelValue[x.value.fields[0]] === t.value,
						onChange: n[2] ||= (e) => k(x.value.fields[0], e),
						onDone: n[3] ||= (e) => s("update:open", !1)
					}, null, 8, [
						"name",
						"value",
						"label",
						"count",
						"checked"
					]))), 128))
				])) : (r(!0), D(d, { key: 2 }, a(x.value.fields, (t, i) => (r(), D("label", {
					key: t,
					class: "cx-filter-field"
				}, [O(g(x.value.kind === "date-range" ? i ? "截止日期" : "开始日期" : x.value.label) + " ", 1), h("input", {
					type: x.value.kind === "text" ? "text" : "date",
					"aria-label": x.value.kind === "date-range" ? i ? "截止日期" : "开始日期" : x.value.label,
					value: e.modelValue[t],
					placeholder: x.value.placeholder,
					autocomplete: "off",
					onInput: (e) => k(t, e.target.value),
					onKeydown: n[4] ||= u(y((e) => s("update:open", !1), ["prevent"]), ["enter"])
				}, null, 40, ve)]))), 128)),
				h("div", ye, [h("button", {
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
}), xe = {
	key: "workspace_name",
	label: "空间名称"
}, J = [
	K[0],
	xe,
	...K.slice(1)
], Se = "gpt_console_table_widths_codex", Ce = "gpt_console_table_total_codex", Y = [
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
], we = 160, Te = J.indexOf(xe) + 1;
function Ee(e) {
	return [
		...e.slice(0, Te),
		we,
		...e.slice(Te)
	];
}
function De() {
	try {
		let e = JSON.parse(localStorage.getItem(Se) || "null");
		if (!Array.isArray(e) || e.length !== Y.length || !e.every((e) => typeof e == "number" && Number.isFinite(e) && e > 0)) return;
		let t = Number(localStorage.getItem(Ce)), n = Number.isFinite(t) && t > 0 ? t : Y.reduce((e, t) => e + t, 0), r = e.reduce((e, t) => e + t, 0), i = e.map((e) => e / r * n);
		if (i.every((e) => Number.isFinite(e) && e > 0)) return Ee(i);
	} catch {}
}
function Oe() {
	let e = R({
		defaults: Ee(Y),
		storageKey: Se,
		totalStorageKey: Ce,
		min: 28,
		max: 2e3
	}), t = De();
	return t && (e.widths.value = t), e;
}
// src/features/codex/presentation.ts
function ke(e) {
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
function Ae(e) {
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
function je(e) {
	let t = String(e || "").toLowerCase();
	return t === "plus" ? "active" : t === "pro" ? "warning" : t === "team" ? "success" : "neutral";
}
// src/features/codex/CodexTable.vue?vue&type=script&setup=true&lang.ts
var Me = ["aria-busy"], Ne = {
	scope: "col",
	class: "ui-col-check"
}, Pe = [
	"checked",
	"indeterminate",
	"disabled"
], Fe = { key: 1 }, Ie = {
	class: "ui-col-check cx-check",
	"data-label": "选择"
}, Le = [
	"aria-label",
	"checked",
	"disabled",
	"onChange"
], Re = {
	class: "cx-identity",
	"data-label": "邮箱 / 文件"
}, ze = ["title"], Be = {
	class: "cx-workspace-name",
	"data-label": "空间名称"
}, Ve = {
	class: "cx-extra",
	"data-label": "Plan"
}, He = {
	class: "cx-extra",
	"data-label": "凭证状态"
}, Ue = {
	class: "cx-extra",
	"data-label": "OAuth 状态"
}, We = {
	class: "cx-extra cx-account-id",
	"data-label": "Account ID"
}, Ge = {
	class: "cx-extra",
	"data-label": "Sub2API ID"
}, Ke = {
	class: "cx-extra ui-time",
	"data-label": "更新时间"
}, qe = {
	class: "cx-extra ui-time",
	"data-label": "过期时间"
}, Je = {
	class: "cx-actions",
	"data-label": "操作"
}, Ye = { class: "ui-row-actions cx-row-actions" }, Xe = [
	"data-codex-download",
	"disabled",
	"onClick"
], Ze = ["aria-label", "disabled"], Qe = {
	class: "cx-menu-actions",
	role: "group",
	"aria-label": "凭证操作"
}, $e = [
	"data-codex-download",
	"disabled",
	"onClick"
], et = [
	"data-codex-reauthorize",
	"disabled",
	"onClick"
], tt = [
	"data-codex-download-cpa",
	"disabled",
	"onClick"
], nt = [
	"data-codex-refresh-token",
	"disabled",
	"onClick"
], rt = [
	"data-codex-upload-sub2",
	"disabled",
	"onClick"
], it = [
	"data-codex-reset",
	"disabled",
	"onClick"
], at = [
	"data-codex-archive",
	"data-archived",
	"disabled",
	"onClick"
], ot = [
	"data-codex-delete",
	"disabled",
	"onClick"
], st = /* @__PURE__ */ n({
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
		let c = e, u = n, { widths: f, total: _, resize: y, resizeWithKeyboard: S, resetColumns: w } = Oe(), T = b(() => c.items.length > 0 && c.items.every((e) => c.selected.has(e.filename))), A = b(() => !T.value && c.items.some((e) => c.selected.has(e.filename))), j = b(() => {
			let e = /* @__PURE__ */ new Map();
			return c.items.map((t) => {
				let n = JSON.stringify([t.filename, t.sub2api_account_id ?? null]), r = e.get(n) ?? 0;
				return e.set(n, r + 1), {
					row: t,
					key: JSON.stringify([n, r]),
					credential: ke(t),
					oauth: Ae(t)
				};
			});
		}), M = C(null);
		s(() => c.visible, (e) => {
			e || (M.value = null);
		}), s(() => c.items, () => {
			M.value = null;
		});
		function R(e, t) {
			t ? M.value = e : M.value === e && (M.value = null);
		}
		function V(e, t) {
			c.busy || (M.value = null, u("action", e, t));
		}
		function H(e) {
			return e == null || e === "" ? "—" : String(e);
		}
		return t({ resetColumns: w }), (t, n) => (r(), D(d, null, [o(L, {
			container: "",
			label: "全选当前页 Codex 凭证",
			checked: T.value,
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
			style: x({ "--ui-table-width": `${E(_)}px` })
		}, [
			n[5] ||= h("caption", { class: "ui-sr-only" }, "Codex 凭证，支持跨页选择", -1),
			h("colgroup", null, [(r(!0), D(d, null, a(E(f), (e, t) => (r(), D("col", {
				key: t,
				style: x({ width: `${e}px` })
			}, null, 4))), 128))]),
			h("thead", null, [h("tr", null, [
				h("th", Ne, [h("input", {
					type: "checkbox",
					"aria-label": "全选当前页 Codex 凭证",
					checked: T.value,
					indeterminate: A.value,
					disabled: !e.items.length || e.busy,
					onChange: n[1] ||= (e) => u("selectPage", e.target.checked)
				}, null, 40, Pe)]),
				(r(!0), D(d, null, a(E(J), (t, i) => (r(), D("th", {
					key: t.key,
					scope: "col"
				}, ["fields" in t ? (r(), m(be, {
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
				])) : (r(), D("span", Fe, g(t.label), 1)), o(z, {
					label: t.label,
					onStart: (e) => E(y)(i + 1, e),
					onNudge: (e) => E(S)(i + 1, e)
				}, null, 8, [
					"label",
					"onStart",
					"onNudge"
				])]))), 128)),
				n[4] ||= h("th", { scope: "col" }, "操作", -1)
			])]),
			h("tbody", null, [(r(!0), D(d, null, a(j.value, ({ row: t, key: n, credential: a, oauth: s }) => (r(), D("tr", {
				key: n,
				class: p({ "is-selected": e.selected.has(t.filename) })
			}, [
				h("td", Ie, [h("input", {
					type: "checkbox",
					"aria-label": `选择凭证 ${t.filename}`,
					checked: e.selected.has(t.filename),
					disabled: e.busy,
					onChange: (e) => u("select", t.filename, e.target.checked)
				}, null, 40, Le)]),
				h("td", Re, [o(k, {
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
						H(t.plan),
						a.title,
						s.title
					].join("；")
				}, g([
					H(t.plan),
					a.label,
					s.label
				].join(" · ")), 9, ze)]),
				h("td", Be, [o(k, { text: H(t.workspace_name) }, null, 8, ["text"])]),
				h("td", Ve, [o(k, { text: H(t.plan) }, {
					default: i(() => [t.plan ? (r(), D("span", {
						key: 0,
						class: p(["ui-badge cx-badge", `ui-badge--${E(je)(t.plan)}`])
					}, g(t.plan), 3)) : (r(), D(d, { key: 1 }, [O("—")], 64))]),
					_: 2
				}, 1032, ["text"])]),
				h("td", He, [o(k, {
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
				h("td", Ue, [o(k, {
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
				h("td", We, [o(k, {
					text: H(t.account_id),
					title: t.account_id ? String(t.account_id) : void 0
				}, null, 8, ["text", "title"])]),
				h("td", Ge, [o(k, { text: H(t.sub2api_account_id) }, null, 8, ["text"])]),
				h("td", Ke, [o(k, v({ ref_for: !0 }, E(ee)(t.mtime), { title: H(t.mtime) }), null, 16, ["title"])]),
				h("td", qe, [o(k, v({ ref_for: !0 }, E(ee)(t.expired), { title: H(t.expired) }), null, 16, ["title"])]),
				h("td", Je, [h("div", Ye, [h("button", {
					type: "button",
					class: "ui-link cx-direct-download",
					"data-codex-download": t.filename,
					disabled: e.busy,
					onClick: (e) => V("download", t)
				}, "下载凭证", 8, Xe), o(E(N), {
					open: e.visible && M.value === n,
					modal: !1,
					"onUpdate:open": (e) => R(n, e)
				}, {
					default: i(() => [o(E(F), { "as-child": "" }, {
						default: i(() => [h("button", {
							type: "button",
							class: "ui-link",
							"aria-label": `更多操作 ${t.filename}`,
							disabled: e.busy
						}, "更多", 8, Ze)]),
						_: 2
					}, 1024), o(E(I), null, {
						default: i(() => [o(E(P), {
							class: "cx-row-menu",
							"aria-label": `${t.email || t.filename} 的凭证详情与操作`,
							side: "bottom",
							align: "end",
							"side-offset": 6,
							"collision-padding": 10,
							"hide-when-detached": ""
						}, {
							default: i(() => [h("div", Qe, [
								h("button", {
									type: "button",
									"data-codex-download": t.filename,
									disabled: e.busy,
									onClick: (e) => V("download", t)
								}, "下载凭证", 8, $e),
								h("button", {
									type: "button",
									"data-codex-reauthorize": t.filename,
									disabled: e.busy,
									onClick: (e) => V("reauthorize", t)
								}, "重跑授权", 8, et),
								h("button", {
									type: "button",
									"data-codex-download-cpa": t.filename,
									disabled: e.busy,
									onClick: (e) => V("downloadCpa", t)
								}, "从 CPA 下载", 8, tt),
								h("button", {
									type: "button",
									"data-codex-refresh-token": t.filename,
									disabled: e.busy,
									onClick: (e) => V("refreshToken", t)
								}, "刷新 OAuth Token", 8, nt),
								h("button", {
									type: "button",
									"data-codex-upload-sub2": t.filename,
									disabled: e.busy,
									onClick: (e) => V("uploadSub2", t)
								}, "上传 sub2api", 8, rt),
								Number(t.exported_count || 0) > 0 ? (r(), D("button", {
									key: 0,
									type: "button",
									"data-codex-reset": t.filename,
									disabled: e.busy,
									onClick: (e) => V("reset", t)
								}, "重置标记", 8, it)) : l("", !0),
								h("button", {
									type: "button",
									"data-codex-archive": t.filename,
									"data-archived": t.archived ? "0" : "1",
									disabled: e.busy,
									onClick: (e) => V("archive", t)
								}, g(t.archived ? "恢复" : "归档"), 9, at),
								h("button", {
									type: "button",
									class: "cx-danger",
									"data-codex-delete": t.filename,
									disabled: e.busy,
									onClick: (e) => V("delete", t)
								}, "删除凭证", 8, ot)
							])]),
							_: 2
						}, 1032, ["aria-label"])]),
						_: 2
					}, 1024)]),
					_: 2
				}, 1032, ["open", "onUpdate:open"])])])
			], 2))), 128)), e.items.length ? l("", !0) : (r(), m(B, {
				key: 0,
				colspan: E(J).length + 2,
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
		], 4)], 8, Me)], 64));
	}
});
// src/api/codex.ts
function ct() {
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
	return re(await ne(ie, `/api/codex/${e}`, t, n), "codex", e === "delete-bulk" ? "delete" : "update");
}
function Q(e) {
	return e && typeof e == "object" && !Array.isArray(e) ? e : {};
}
function lt(e) {
	let t = te(e), n = Q(t), r = Q(n.error), i = [typeof n.error == "string" ? n.error : r.message, n.message].some((e) => typeof e == "string" && e.trim());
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
function ut(e, t) {
	let n = /filename\*=UTF-8''([^;]+)/i.exec(e)?.[1], r = /filename=(?:"([^"]+)"|([^;]+))/i.exec(e), i = r?.[1] || r?.[2]?.trim() || t;
	if (n) try {
		i = decodeURIComponent(n.trim());
	} catch {}
	return i.replace(/[\\/\x00-\x1f\x7f]/g, "_") || t;
}
function dt(e, t) {
	let n = e.error, r = typeof n == "string" ? n : Q(n).message, i = Array.isArray(e.errors) ? e.errors.slice(0, 3).map((e) => {
		let t = Q(e);
		return typeof t.filename == "string" && typeof t.error == "string" ? `${t.filename}: ${t.error}` : "";
	}).filter(Boolean) : [];
	return new W((typeof r == "string" ? r : `下载失败（HTTP ${t}）`) + (i.length ? `；${i.join("；")}` : ""), t, typeof Q(n).code == "string" ? String(Q(n).code) : typeof e.error_code == "string" ? e.error_code : "");
}
async function ft(e, t, n, r, i) {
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
		if (!a.ok || l.ok === !1 || l.error) throw dt(l, a.status);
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
		filename: ut(s, t),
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
	reauthorize: (e) => X("retry-bulk", { filenames: e }, lt),
	uploadSub2: (e) => X("upload-sub2-bulk", { filenames: e }),
	download: (e, t = !1) => ft(`/api/codex/${t ? "download-from-cpa" : "download"}/${encodeURIComponent(e)}`, t ? e.replace(/-cpa-callback\.json$/i, "-free.json") : e, [e], "single"),
	downloadBulk: (e, t = !1) => ft(`/api/codex/${t ? "download-bulk-from-cpa" : "download-bulk"}`, t ? "codex-cpa-bulk.zip" : "codex-bulk.json", e, t ? "zip" : "bulk", { filenames: e })
}, pt = /* @__PURE__ */ new Set([
	"download",
	"downloadCpa",
	"archive",
	"delete",
	"reset"
]), mt = /* @__PURE__ */ new Set([
	"refreshToken",
	"reauthorize",
	"uploadSub2"
]), ht = {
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
function gt(e) {
	return e instanceof Error ? e.message : "请求失败，请稍后重试。";
}
function _t(e = []) {
	return e.filter((e) => e.accepted !== !1).map((e) => e.filename).filter((e) => typeof e == "string" && !!e);
}
function vt(e) {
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
function yt(e, t, n, r, i) {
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
function bt(e) {
	let t = C(!1), n = C(""), r = C(!1), { callbacks: i } = e;
	function a(t, n) {
		let r = new Set(e.selected.value), i = new Set(n);
		for (let e of t) i.has(e) && r.delete(e);
		e.selected.value = r;
	}
	async function o() {
		try {
			await e.refresh();
		} catch (e) {
			n.value = `操作已完成，但列表刷新失败：${gt(e)}`, i.notify(n.value);
		}
	}
	async function s(s, c, l) {
		if (t.value) return;
		let u = [...new Set((c ?? [...e.selected.value]).filter((e) => !!e))];
		if (!u.length) return;
		t.value = !0, n.value = "";
		let d = !(l?.archived ?? e.archived.value);
		try {
			let t = pt.has(s) ? 1 : mt.has(s) ? 500 : 1e3;
			if (u.length > t) throw Error(`单次最多 ${t} 个凭证，请调整选择后重试。`);
			let n = yt(s, u, d, e, l);
			if (n && !await i.confirm(n)) return;
			let c = u[0];
			switch (s) {
				case "download":
				case "downloadCpa":
				case "downloadBulk":
				case "downloadBulkCpa": {
					let e = s === "downloadBulk" || s === "downloadBulkCpa", t = s === "downloadCpa" || s === "downloadBulkCpa", n = e ? await $.downloadBulk(u, t) : await $.download(c, t);
					vt(n), e && a(n.acknowledged, u), i.notify(e ? t ? "已从 CPA 下载 ZIP，成功与失败详情见 manifest.json" : n.acknowledged.length ? `已打包下载 ${n.acknowledged.length} 个${n.failed ? `，${n.failed} 个失败` : ""}` : "成功 0 个，已下载错误清单" : t ? "已从 CPA 下载" : "已下载 JSON"), await o();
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
					a(_t(e.started), u);
					let t = e.skipped?.length || 0;
					i.notify(t ? `已开始${s === "refreshToken" ? "刷新" : "重跑"} ${e.started_count || 0} 个，跳过 ${t} 个` : e.message || `已开始${s === "refreshToken" ? "刷新 OAuth Token" : "重跑 Codex 授权"}`), i.openTasks(s === "refreshToken" ? "codex_token_refresh" : "codex_retry");
					break;
				}
				case "uploadSub2": {
					let e = await $.uploadSub2(u), t = (e.failed_count || 0) + (e.skipped_count || 0);
					if (a(_t(e.accepted ? e.queued : e.uploaded), u), e.accepted) {
						let n = (e.queued || []).some((e) => e.accepted && Number(e.task_id));
						i.notify(`手动上传已入队 ${e.queued_count || 0} 个${t ? `，${t} 个未入队` : ""}${n ? "，可点击“查看上传进度”查看最终结果" : ""}`), r.value ||= n;
					} else i.notify(t ? `已上传 ${e.uploaded_count || 0} 个，${t} 个未完成` : `已上传 ${e.uploaded_count || 0} 个到 sub2api`), await o();
					break;
				}
			}
		} catch (e) {
			n.value = e instanceof ae ? e.message : `${ht[s]}失败: ${gt(e)}`, i.notify(n.value);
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
function xt() {
	let n = f(ct()), r = C([]), i = C({}), a = C(0), o = C(1), s = C(20), c = C(!1), l = C(/* @__PURE__ */ new Set()), u = C(!1), d = C(""), p = C(!1), m = b(() => oe(a.value, s.value)), h = /* @__PURE__ */ new Set([
		"q",
		"account_id",
		"sub2api_id"
	]), g = 0, _ = 0, v = !1, y = null, x;
	function S() {
		++g, ++_, clearTimeout(x), x = void 0, y?.abort(), y = null, u.value = !1;
	}
	function w() {
		return !v && p.value && !document.hidden;
	}
	function T(e = 0) {
		S();
		let n = _;
		if (!w()) return;
		let r = () => {
			n === _ && w() && D();
		};
		e ? x = setTimeout(r, e) : t(r);
	}
	function E(e) {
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
		if (S(), !w()) return;
		let e = g, t = new AbortController();
		y = t, u.value = !0;
		try {
			for (let l = 0; l < 2; l++) {
				let u = {
					page: o.value,
					size: s.value,
					archived: c.value,
					filters: { ...n }
				}, f = await $.list(u, t.signal);
				if (e !== g || !w()) return;
				let p = Number(f.total);
				if (a.value = Number.isFinite(p) ? Math.max(0, Math.floor(p)) : 0, o.value > m.value) {
					if (o.value = m.value, !l) continue;
					r.value = [], d.value = "列表范围已变化，请刷新后重试";
					return;
				}
				r.value = f.accounts || [], i.value = E(f.facets || {}), d.value = "";
				return;
			}
		} catch (t) {
			e === g && !H(t) && (d.value = t instanceof Error ? t.message : "Codex 凭证加载失败");
		} finally {
			e === g && (u.value = !1, y = null);
		}
	}
	function O(e) {
		v || e === p.value || (p.value = e, e ? T() : S());
	}
	function k(e) {
		v || e === c.value || (c.value = e, l.value = /* @__PURE__ */ new Set(), r.value = [], i.value = {}, a.value = 0, o.value = 1, d.value = "", T());
	}
	function A(e) {
		if (v || !Number.isFinite(e)) return;
		let t = se(Math.floor(e), a.value, s.value);
		t !== o.value && (o.value = t, T());
	}
	function j(e) {
		if (v || !Number.isFinite(e) || e < 1) return;
		let t = Math.min(500, Math.floor(e));
		t !== s.value && (s.value = t, o.value = 1, T());
	}
	function M(e) {
		if (v) return;
		let t = Object.keys(n).filter((t) => e[t] !== void 0 && e[t] !== n[t]);
		if (!t.length) return;
		for (let r of t) n[r] = e[r];
		o.value = 1;
		let r = t.every((e) => h.has(e));
		r || (l.value = /* @__PURE__ */ new Set()), T(r ? 250 : 0);
	}
	function N() {
		v || (Object.assign(n, ct()), l.value = /* @__PURE__ */ new Set(), o.value = 1, T());
	}
	function P(e) {
		M(ue(n, e));
	}
	function F(e, t) {
		let n = new Set(l.value);
		t ? n.add(e) : n.delete(e), l.value = n;
	}
	function I(e) {
		let t = new Set(l.value);
		for (let n of r.value) e ? t.add(n.filename) : t.delete(n.filename);
		l.value = t;
	}
	let L = () => {
		document.hidden ? S() : p.value && T();
	};
	return document.addEventListener("visibilitychange", L), e(() => {
		v = !0, S(), document.removeEventListener("visibilitychange", L);
	}), {
		filters: n,
		items: r,
		facets: i,
		total: a,
		page: o,
		size: s,
		pages: m,
		archived: c,
		selected: l,
		loading: u,
		error: d,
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
var St = {
	class: "cx-root",
	"aria-label": "Codex 授权"
}, Ct = { class: "ui-list cx-workspace" }, wt = {
	id: "codexToolbarV2",
	class: "ui-list-toolbar cx-toolbar"
}, Tt = { class: "ui-list-toolbar__main cx-toolbar-main" }, Et = {
	class: "ui-list-count cx-count",
	role: "status"
}, Dt = { key: 0 }, Ot = {
	key: 0,
	id: "codexSelectedHintV2",
	class: "cx-selected",
	role: "status"
}, kt = {
	key: 1,
	class: "cx-bulk-actions",
	role: "group",
	"aria-label": "选中凭证批量操作"
}, At = [
	"id",
	"title",
	"disabled",
	"onClick"
], jt = { class: "ui-list-toolbar__actions cx-toolbar-utilities" }, Mt = ["disabled"], Nt = {
	key: 0,
	class: "ui-list-feedback is-error cx-feedback",
	role: "alert"
}, Pt = /* @__PURE__ */ n({
	__name: "CodexCredentials",
	props: { callbacks: {} },
	setup(e, { expose: t }) {
		let n = e, i = xt(), { items: s, facets: c, total: u, page: f, size: m, pages: v, archived: y, selected: x, loading: S, error: k, visible: A, filters: N } = i, P = bt({
			selected: x,
			items: s,
			archived: y,
			refresh: i.refresh,
			callbacks: n.callbacks
		}), { busy: F, uploadProgress: I } = P, L = C(), R = C(null), z = C(!document.hidden), B = b(() => le(N, c.value)), ee = [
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
		function V(e) {
			e || (R.value = null), i.setVisible(e);
		}
		function H(e) {
			R.value = null, i.setArchived(e);
		}
		async function U() {
			await i.refresh();
		}
		function W(e, t) {
			P.run(e, [t.filename], t);
		}
		let G = () => {
			z.value = !document.hidden, document.hidden && (R.value = null);
		};
		return document.addEventListener("visibilitychange", G), _(() => document.removeEventListener("visibilitychange", G)), t({
			refresh: U,
			setVisible: V,
			setArchived: H
		}), (e, t) => w((r(), D("section", St, [h("div", Ct, [
			h("div", wt, [h("div", Tt, [
				h("span", Et, [O(g(E(u).toLocaleString()) + " 个凭证", 1), E(y) ? (r(), D("span", Dt, " · 已归档")) : l("", !0)]),
				E(x).size ? (r(), D("span", Ot, "已选 " + g(E(x).size) + " 项", 1)) : l("", !0),
				E(x).size ? (r(), D("div", kt, [(r(), D(d, null, a(ee, (e) => h("button", {
					id: e.id,
					key: e.kind,
					type: "button",
					class: p(["ui-button", { "ui-button--danger": e.danger }]),
					title: e.title,
					disabled: E(F),
					onClick: (t) => E(P).run(e.kind)
				}, g(e.kind === "archiveBulk" && E(y) ? "恢复选中" : e.label), 11, At)), 64))])) : l("", !0),
				o(j, {
					items: B.value,
					onRemove: E(i).removeFilter
				}, null, 8, ["items", "onRemove"])
			]), h("div", jt, [
				o(be, {
					"model-value": E(N),
					facets: E(c),
					open: z.value && R.value === "all",
					"onUpdate:modelValue": E(i).updateFilters,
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
					onClick: t[1] ||= (...e) => E(i).resetFilters && E(i).resetFilters(...e)
				}, "清除筛选")) : l("", !0),
				E(I) ? (r(), D("button", {
					key: 1,
					id: "btnCodexUploadProgressV2",
					type: "button",
					class: "ui-button",
					onClick: t[2] ||= (...e) => E(P).showProgress && E(P).showProgress(...e)
				}, "查看上传进度")) : l("", !0),
				h("button", {
					id: "btnResetCodexColumnsV2",
					type: "button",
					class: "ui-link cx-reset-columns",
					title: "恢复 Codex 列表默认列宽",
					onClick: t[3] ||= (e) => L.value?.resetColumns()
				}, "恢复列宽"),
				h("button", {
					id: "btnRefreshCodexV2",
					type: "button",
					class: "ui-button ui-refresh-button",
					disabled: E(S),
					onClick: U
				}, g(E(S) ? "刷新中…" : "刷新"), 9, Mt)
			])]),
			E(k) && E(s).length ? (r(), D("div", Nt, [h("span", null, g(E(k)), 1), h("button", {
				type: "button",
				class: "ui-link",
				onClick: U
			}, "重试")])) : l("", !0),
			o(st, {
				ref_key: "table",
				ref: L,
				items: E(s),
				selected: E(x),
				filters: E(N),
				facets: E(c),
				loading: E(S),
				error: E(k),
				busy: E(F),
				visible: E(A) && z.value,
				"open-filter": R.value,
				"onUpdate:openFilter": t[4] ||= (e) => R.value = e,
				"onUpdate:filters": E(i).updateFilters,
				onSelect: E(i).toggle,
				onSelectPage: E(i).togglePage,
				onAction: W,
				onRetry: U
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
			o(M, {
				page: E(f),
				size: E(m),
				pages: E(v),
				total: E(u),
				busy: E(S),
				"page-sizes": [
					10,
					20,
					30,
					50,
					100
				],
				label: "Codex 凭证分页",
				"onUpdate:page": E(i).setPage,
				"onUpdate:size": E(i).setSize
			}, null, 8, [
				"page",
				"size",
				"pages",
				"total",
				"busy",
				"onUpdate:page",
				"onUpdate:size"
			])
		])], 512)), [[T, E(A)]]);
	}
});
// src/codex.ts
function Ft(e, t) {
	return S(Pt, { callbacks: t }).mount(e);
}
export { Ft as mountCodexCredentials };
