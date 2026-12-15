import { C as e, F as t, _ as n, h as r, ht as i, v as a } from "./_plugin-vue_export-helper-BjR0h-zT.js";
var o = {
	fields: {
		id: {
			label: "账号 ID",
			type: "text",
			values: [],
			enum_source: "facets",
			group: "id",
			order: [],
			labels: {}
		},
		email: {
			label: "邮箱 / 姓名",
			type: "text",
			values: [],
			enum_source: "facets",
			group: "email",
			order: [],
			labels: {}
		},
		source: {
			label: "来源",
			type: "multi",
			values: [],
			enum_source: "facets",
			group: "source",
			order: [],
			labels: {
				outlook: "Outlook",
				generic_api: "通用 API",
				cloudflare_domain: "域名邮箱",
				cloudflare_temp: "Cloudflare 临时邮箱",
				icloud_hide: "iCloud 隐藏邮箱",
				email_butler: "Email Butler",
				manual_import: "手动导入",
				gptmail: "GPTMail",
				mailnest: "MailNest",
				remail: "Remail",
				cloudmail: "CloudMail",
				mailcode: "域名邮箱 MailCode",
				xigua: "西瓜邮箱"
			}
		},
		registration_driver: {
			label: "注册驱动",
			type: "multi",
			values: [
				"roxy",
				"roxy_oss",
				"protocol",
				"protocol_oss",
				"protocol_oss_2",
				"sentinel_rs",
				"cloakbrowser",
				"unknown"
			],
			enum_source: "static",
			group: "registration_driver",
			order: [
				"roxy",
				"roxy_oss",
				"protocol",
				"protocol_oss",
				"protocol_oss_2",
				"sentinel_rs",
				"cloakbrowser",
				"unknown"
			],
			labels: {
				roxy: "roxy",
				roxy_oss: "roxy-public",
				protocol: "proto-local",
				protocol_oss: "proto-public",
				protocol_oss_2: "proto-sso",
				sentinel_rs: "Rust sentinel-rs",
				cloakbrowser: "CloakBrowser（历史）",
				unknown: "未记录"
			}
		},
		token: {
			label: "Token",
			type: "multi",
			values: [
				"has",
				"unverified",
				"none",
				"expired",
				"invalid_401",
				"invalid_403",
				"invalid_other"
			],
			enum_source: "static",
			group: "account_token",
			order: [
				"has",
				"unverified",
				"expired",
				"invalid_401",
				"invalid_403",
				"invalid_other",
				"none"
			],
			labels: {
				has: "正常",
				unverified: "待验证",
				none: "无 Token",
				expired: "过期",
				invalid_401: "失效 · 401",
				invalid_403: "失效 · 403",
				invalid_other: "失效 · 其他"
			}
		},
		password: {
			label: "密码",
			type: "multi",
			values: [
				"has",
				"none",
				"change_required"
			],
			enum_source: "static",
			group: "password",
			order: [
				"change_required",
				"has",
				"none"
			],
			labels: {
				has: "本地已保存",
				none: "本地未保存",
				change_required: "需要修改密码"
			}
		},
		promotion: {
			label: "套餐优惠",
			type: "multi",
			values: [
				"free_trial",
				"half_price",
				"other_discount",
				"other_promo",
				"all_none",
				"none",
				"unknown",
				"pending",
				"failed",
				"not_applicable",
				"plus_100",
				"plus_50",
				"plus_other",
				"go_100",
				"go_50",
				"go_other",
				"plus_50_1m",
				"plus_50_2m",
				"plus_50_3m",
				"team_eligible"
			],
			enum_source: "facets",
			group: "promotion",
			order: [],
			labels: {
				free_trial: "免费试用",
				half_price: "半价优惠",
				other_discount: "其他折扣",
				other_promo: "其他优惠",
				all_none: "无优惠",
				none: "Plus 无优惠",
				unknown: "历史 Plus 待复查",
				pending: "待查询 / 查询中",
				failed: "查询失败",
				not_applicable: "不适用",
				plus_100: "Plus 免费试用",
				plus_50: "Plus 半价优惠",
				plus_other: "Plus 其他折扣",
				go_100: "Go 免费试用",
				go_50: "Go 半价优惠",
				go_other: "Go 其他折扣",
				plus_50_1m: "Plus 一个月半价",
				plus_50_2m: "Plus 二个月半价",
				plus_50_3m: "Plus 三个月半价",
				team_eligible: "Team 优惠",
				discount: "折扣优惠"
			}
		},
		totp: {
			label: "2FA",
			type: "multi",
			values: ["enabled", "disabled"],
			enum_source: "static",
			group: "totp",
			order: [],
			labels: {
				enabled: "已启用",
				disabled: "未启用"
			}
		},
		codex: {
			label: "Codex",
			type: "multi",
			values: [],
			enum_source: "facets",
			group: "codex",
			order: [],
			labels: {
				success: "已通过",
				retrying: "进行中",
				failed: "失败",
				stopped: "已停止",
				deactivated: "已停用",
				skipped: "已跳过",
				missing: "缺失"
			}
		},
		account_status: {
			label: "账号状态",
			type: "multi",
			values: [],
			enum_source: "facets",
			group: "account_status",
			order: ["active", "deactivated"],
			labels: {
				active: "未废号",
				deactivated: "已废号",
				unknown: "未查活"
			}
		},
		email_status: {
			label: "邮箱状态",
			type: "multi",
			values: ["invalid", "unmarked"],
			enum_source: "static",
			group: "email_status",
			order: ["invalid", "unmarked"],
			labels: {
				invalid: "邮箱失效",
				unmarked: "未标记失效"
			}
		},
		quota: {
			label: "额度",
			type: "multi",
			values: [],
			enum_source: "facets",
			group: "quota",
			order: [],
			labels: {
				five_hour: "5H",
				daily: "DAY",
				weekly: "WEEKLY",
				monthly: "MONTH",
				custom: "CUSTOM",
				other: "其他额度窗口",
				pending: "查询中",
				failed: "查询失败",
				empty: "未返回窗口",
				unqueried: "未查询"
			}
		}
	},
	promotion: {
		pattern: "^offer_v1_[0-9a-f]{32}$",
		status_order: [
			"all_none",
			"none",
			"unknown",
			"pending",
			"failed",
			"not_applicable"
		],
		legacy_values: [
			"free_trial",
			"half_price",
			"other_discount",
			"other_promo",
			"plus_100",
			"plus_50",
			"plus_other",
			"go_100",
			"go_50",
			"go_other",
			"plus_50_1m",
			"plus_50_2m",
			"plus_50_3m",
			"team_eligible",
			"discount"
		]
	}
}, s = { class: "list-filter-option" }, c = [
	"value",
	"checked",
	"disabled",
	"data-query-filter"
], l = { key: 0 }, u = /* @__PURE__ */ e({
	__name: "FilterCheckbox",
	props: {
		value: {},
		label: {},
		count: {},
		checked: { type: Boolean },
		disabled: { type: Boolean },
		queryKey: {}
	},
	emits: ["change"],
	setup(e, { emit: o }) {
		let u = o;
		return (o, d) => (t(), a("label", s, [
			r("input", {
				type: "checkbox",
				value: e.value,
				checked: e.checked,
				disabled: e.disabled,
				"data-query-filter": e.queryKey,
				onChange: d[0] ||= (e) => u("change", e.target.checked)
			}, null, 40, c),
			r("span", null, i(e.label), 1),
			e.count == null ? n("", !0) : (t(), a("small", l, i(e.count), 1))
		]));
	}
}), d = {
	team: "Team",
	plus: "Plus",
	go: "Go",
	status: "状态",
	legacy: "兼容条件"
}, f = [
	"team",
	"plus",
	"go",
	"status",
	"legacy"
], p = o.promotion.status_order, m = new Set(o.promotion.legacy_values), h = new Set(p), g = new RegExp(o.promotion.pattern, "i");
function _(e, t) {
	let n = e[t];
	return Array.isArray(n) ? n : [];
}
function v(e, t, n = "") {
	if (t && Object.hasOwn(d, t)) return t;
	if (h.has(e)) return "status";
	if (g.test(e)) {
		let e = n.toLowerCase();
		if (/^team(?:\s|·|：|:)/.test(e)) return "team";
		if (/^plus(?:\s|·|：|:)/.test(e)) return "plus";
		if (/^go(?:\s|·|：|:)/.test(e)) return "go";
	}
	return "legacy";
}
function y(e, t = !1) {
	return g.test(e) ? t ? "已选优惠（信息暂不可用）" : "优惠信息暂不可用" : e;
}
function b(e, t, n = !1) {
	let r = String(e.value);
	return e.label ? String(e.label) : g.test(r) ? y(r, n) : t("promotion", r);
}
function x(e, t) {
	let n = String(e.label || "").toLowerCase(), r = /免费|free(?:\s+trial)?/.test(n), i = /半价|五折|half[\s-]*price|50\s*%/.test(n), a = n.match(/(\d+(?:\.\d+)?)\s*%/), o = a ? Number(a[1]) : i ? 50 : r ? 100 : null, s = n.match(/(\d+(?:\.\d+)?)\s*(个?月|周|天|年|months?|weeks?|days?|years?)/), c = s ? Number(s[1]) : Infinity, l = s?.[2] || "", u = l.includes("年") || l.includes("year") ? c * 365 : l.includes("月") || l.includes("month") ? c * 30 : l.includes("周") || l.includes("week") ? c * 7 : (l.includes("天") || l.includes("day"), c);
	return [
		r ? 0 : o === null ? 2 : 1,
		o === null ? 0 : -o,
		u,
		n,
		t
	];
}
function S(e, t, n) {
	let r = new Set(e), i = _(t, "promotion"), a = i.some((e) => g.test(String(e.value || ""))), o = /* @__PURE__ */ new Map();
	for (let e of i) {
		let t = String(e.value || "");
		if (!t || t !== "all_none" && !(Number(e.count || 0) > 0) && !r.has(t)) continue;
		let i = b(e, n, r.has(t));
		o.set(t, {
			...e,
			value: t,
			count: e.count == null ? 0 : Number(e.count),
			group: v(t, e.group, i),
			label: i
		});
	}
	o.has("all_none") || o.set("all_none", {
		value: "all_none",
		count: 0,
		group: "status",
		label: b({ value: "all_none" }, n)
	});
	for (let e of r) if (!o.has(e)) {
		let t = b({ value: e }, n, !0);
		o.set(e, {
			value: e,
			count: 0,
			group: v(e, void 0, t),
			label: t
		});
	}
	return [...o.values()].filter((e) => g.test(e.value) || !a || r.has(e.value) || e.group !== "legacy" && !m.has(e.value));
}
function C(e, t, n) {
	let r = /* @__PURE__ */ new Map();
	for (let i of S(e, t, n)) {
		let e = v(i.value, i.group), t = r.get(e) || [];
		t.push({
			...i,
			group: e
		}), r.set(e, t);
	}
	for (let e of r.values()) {
		let t = e[0]?.group || "legacy";
		e.sort((n, r) => {
			if (t === "status") {
				let e = p.indexOf(n.value), t = p.indexOf(r.value);
				return (e < 0 ? p.length : e) - (t < 0 ? p.length : t);
			}
			if (t === "team" || t === "plus" || t === "go") {
				let t = x(n, e.indexOf(n)), i = x(r, e.indexOf(r));
				for (let e = 0; e < t.length; e++) if (t[e] !== i[e]) return t[e] < i[e] ? -1 : 1;
			}
			return 0;
		});
	}
	return f.filter((e) => r.has(e)).map((e) => ({
		key: e,
		label: d[e],
		options: r.get(e)
	}));
}
// src/features/accounts/filterDefinitions.ts
function w(e, t) {
	let n = o.fields[e], r = n.type === "text" ? { kind: "text" } : {
		kind: "enum",
		group: n.group,
		order: n.order
	};
	return {
		key: e,
		label: n.label,
		...r,
		...t
	};
}
var T = [
	w("id", {
		label: "ID",
		placeholder: "#"
	}),
	w("email", { placeholder: "邮箱或姓名" }),
	w("source"),
	w("registration_driver"),
	w("token"),
	w("account_status"),
	w("password", { label: "账号密码" }),
	{
		key: "plan",
		label: "套餐",
		kind: "enum",
		group: "plan"
	},
	w("quota"),
	w("promotion"),
	w("totp"),
	w("codex"),
	{
		key: "date",
		label: "创建 / 更新",
		kind: "date-range"
	},
	w("email_status")
], E = Object.fromEntries(Object.values(o.fields).map((e) => [e.group, e.labels]));
function D(e, t, n) {
	let r = e(t, n);
	if (r && r !== n) return r;
	let i = E[t];
	return i && Object.hasOwn(i, n) ? i[n] : n;
}
function O(e, t) {
	return t === "plan" ? e.plan : t === "id" || t === "email" || t === "date" ? [] : e.filters[t] || [];
}
function k(e, t) {
	return t === "date_from" || t === "date_to" ? e[t] : t === "id" || t === "email" ? e.filters[t] : "";
}
function A(e, t) {
	return t.kind === "date-range" ? !!(e.date_from || e.date_to) : t.kind === "text" ? !!k(e, t.key) : O(e, t.key).length > 0;
}
function j(e, t, n, r) {
	let i = O(e, n.key);
	if (n.key === "promotion") return C(i, t, (e, t) => D(r, e, t));
	let a = (n.kind === "enum" ? _(t, n.key) : []).filter((e) => e.value && (Number(e.count || 0) > 0 || i.includes(e.value))).map((e) => ({ ...e }));
	for (let e of i) a.some((t) => t.value === e) || a.push({
		value: e,
		count: 0
	});
	let o = n.order || [];
	a.sort((e, t) => {
		let n = o.indexOf(e.value), r = o.indexOf(t.value);
		return (n < 0 ? o.length : n) - (r < 0 ? o.length : r);
	});
	let s = n.group || n.key;
	return a.length ? [{
		key: s,
		label: "",
		options: a.map((e) => ({
			...e,
			label: e.label || D(r, s, e.value)
		}))
	}] : [];
}
function M(e, t, n) {
	return T.flatMap((r) => {
		let i;
		i = r.kind === "date-range" ? e.date_from && e.date_to ? `${e.date_from} 至 ${e.date_to}` : e.date_from ? `自 ${e.date_from}` : e.date_to ? `截至 ${e.date_to}` : "" : r.kind === "text" ? k(e, r.key) : O(e, r.key).map((e) => {
			let i = n && _(n, r.key).find((t) => t.value === e);
			return i?.label ? i.label : r.key === "promotion" && g.test(e) ? y(e, !0) : D(t, r.group || r.key, e);
		}).join("、");
		let a = `${r.label}：${i}`;
		return i ? [{
			key: r.key,
			label: a,
			title: a,
			removeLabel: `清除${r.label}筛选`
		}] : [];
	});
}
// src/features/accounts/queryAdapter.ts
function N(e) {
	return {
		viewScope: (t) => e.viewScope(t),
		normalize: (t) => e.normalize(t),
		fromLegacy: (t) => e.fromLegacy(t),
		toLegacy: (t, n) => e.toLegacy(t, n)
	};
}
function P(e, t = "all", n = "all") {
	return {
		archived: e,
		...t === "all" ? {} : { plus_scope: t },
		...n === "all" ? {} : { team_scope: n }
	};
}
function F(e, t = "all", n = "all") {
	let r = [];
	n === "team" && r.push("Team"), t === "plus" && r.push("Plus");
	let i = r.length ? `${r.join(" 成员中的 ")} 账号` : "账号", a = e === "all" ? r.length ? "" : "全部" : e === "only" ? "已归档" : "未归档", o = [];
	e === "all" && r.length && o.push("含已归档");
	let s = [];
	t === "non_plus" && s.push("Plus"), n === "non_team" && s.push("Team 成员"), s.length && o.push(`不含 ${s.join(" 和 ")}`);
	let c = a && r.length ? `${a} ${i}` : `${a}${i}`;
	return o.length ? `${c}（${o.join("，")}）` : c;
}
export { A as a, O as c, o as d, T as i, k as l, P as n, j as o, N as r, M as s, F as t, u };
