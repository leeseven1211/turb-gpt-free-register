import { C as e, F as t, _ as n, h as r, ht as i, v as a } from "./_plugin-vue_export-helper-BjR0h-zT.js";
// src/components/FilterCheckbox.vue?vue&type=script&setup=true&lang.ts
var o = { class: "list-filter-option" }, s = [
	"value",
	"checked",
	"disabled",
	"data-query-filter"
], c = { key: 0 }, l = /* @__PURE__ */ e({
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
	setup(e, { emit: l }) {
		let u = l;
		return (l, d) => (t(), a("label", o, [
			r("input", {
				type: "checkbox",
				value: e.value,
				checked: e.checked,
				disabled: e.disabled,
				"data-query-filter": e.queryKey,
				onChange: d[0] ||= (e) => u("change", e.target.checked)
			}, null, 40, s),
			r("span", null, i(e.label), 1),
			e.count == null ? n("", !0) : (t(), a("small", c, i(e.count), 1))
		]));
	}
}), u = {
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
		risk: {
			label: "封号邮件",
			type: "multi",
			values: [
				"detected",
				"clear",
				"pending"
			],
			enum_source: "static",
			group: "risk",
			order: [],
			labels: {
				detected: "已收到",
				clear: "未发现",
				pending: "待处理"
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
};
// src/features/accounts/filterDefinitions.ts
function d(e, t) {
	let n = u.fields[e], r = n.type === "text" ? { kind: "text" } : {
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
var f = [
	d("id", {
		label: "ID",
		placeholder: "#"
	}),
	d("email", { placeholder: "邮箱或姓名" }),
	d("source"),
	d("registration_driver"),
	d("token"),
	d("account_status"),
	d("password", { label: "账号密码" }),
	{
		key: "plan",
		label: "套餐",
		kind: "enum",
		group: "plan"
	},
	d("quota"),
	d("promotion"),
	d("totp"),
	d("risk"),
	d("codex"),
	{
		key: "date",
		label: "创建 / 更新",
		kind: "date-range"
	},
	d("email_status")
], p = Object.fromEntries(Object.values(u.fields).map((e) => [e.group, e.labels]));
function m(e, t, n) {
	let r = e(t, n);
	if (r && r !== n) return r;
	let i = p[t];
	return i && Object.hasOwn(i, n) ? i[n] : n;
}
function h(e, t) {
	return t === "plan" ? e.plan : t === "id" || t === "email" || t === "date" ? [] : e.filters[t] || [];
}
function g(e, t) {
	return t === "date_from" || t === "date_to" ? e[t] : t === "id" || t === "email" ? e.filters[t] : "";
}
function _(e, t) {
	return t.kind === "date-range" ? !!(e.date_from || e.date_to) : t.kind === "text" ? !!g(e, t.key) : h(e, t.key).length > 0;
}
var v = {
	team: "Team",
	plus: "Plus",
	go: "Go",
	status: "状态",
	legacy: "兼容条件"
}, y = [
	"team",
	"plus",
	"go",
	"status",
	"legacy"
], b = u.promotion.status_order, x = new Set(u.promotion.legacy_values), S = new Set(b), C = new RegExp(u.promotion.pattern, "i");
function w(e, t) {
	let n = e[t];
	return Array.isArray(n) ? n : [];
}
function T(e, t, n = "") {
	if (t && Object.hasOwn(v, t)) return t;
	if (S.has(e)) return "status";
	if (C.test(e)) {
		let e = n.toLowerCase();
		if (/^team(?:\s|·|：|:)/.test(e)) return "team";
		if (/^plus(?:\s|·|：|:)/.test(e)) return "plus";
		if (/^go(?:\s|·|：|:)/.test(e)) return "go";
	}
	return "legacy";
}
function E(e, t = !1) {
	return C.test(e) ? t ? "已选优惠（信息暂不可用）" : "优惠信息暂不可用" : e;
}
function D(e, t, n = !1) {
	let r = String(e.value);
	return e.label ? String(e.label) : C.test(r) ? E(r, n) : m(t, "promotion", r);
}
function O(e, t) {
	let n = String(e.label || "").toLowerCase(), r = /免费|free(?:\s+trial)?/.test(n), i = /半价|五折|half[\s-]*price|50\s*%/.test(n), a = n.match(/(\d+(?:\.\d+)?)\s*%/), o = a ? Number(a[1]) : i ? 50 : r ? 100 : null, s = n.match(/(\d+(?:\.\d+)?)\s*(个?月|周|天|年|months?|weeks?|days?|years?)/), c = s ? Number(s[1]) : Infinity, l = s?.[2] || "", u = l.includes("年") || l.includes("year") ? c * 365 : l.includes("月") || l.includes("month") ? c * 30 : l.includes("周") || l.includes("week") ? c * 7 : (l.includes("天") || l.includes("day"), c);
	return [
		r ? 0 : o === null ? 2 : 1,
		o === null ? 0 : -o,
		u,
		n,
		t
	];
}
function k(e, t, n) {
	let r = new Set(h(e, "promotion")), i = w(t, "promotion"), a = i.some((e) => C.test(String(e.value || ""))), o = /* @__PURE__ */ new Map();
	for (let e of i) {
		let t = String(e.value || "");
		if (!t || t !== "all_none" && !(Number(e.count || 0) > 0) && !r.has(t)) continue;
		let i = D(e, n, r.has(t));
		o.set(t, {
			...e,
			value: t,
			count: e.count == null ? 0 : Number(e.count),
			group: T(t, e.group, i),
			label: i
		});
	}
	o.has("all_none") || o.set("all_none", {
		value: "all_none",
		count: 0,
		group: "status",
		label: D({ value: "all_none" }, n)
	});
	for (let e of r) if (!o.has(e)) {
		let t = D({ value: e }, n, !0);
		o.set(e, {
			value: e,
			count: 0,
			group: T(e, void 0, t),
			label: t
		});
	}
	return [...o.values()].filter((e) => C.test(e.value) || !a || r.has(e.value) || e.group !== "legacy" && !x.has(e.value));
}
function A(e, t, n, r) {
	let i = h(e, n.key), a = n.kind === "enum" ? w(t, n.key) : [];
	if (n.key === "promotion") {
		let n = /* @__PURE__ */ new Map();
		for (let i of k(e, t, r)) {
			let e = T(i.value, i.group), t = n.get(e) || [];
			t.push({
				...i,
				group: e
			}), n.set(e, t);
		}
		for (let e of n.values()) {
			let t = e[0]?.group || "legacy";
			e.sort((n, r) => {
				if (t === "status") {
					let e = b.indexOf(n.value), t = b.indexOf(r.value);
					return (e < 0 ? b.length : e) - (t < 0 ? b.length : t);
				}
				if (t === "team" || t === "plus" || t === "go") {
					let t = O(n, e.indexOf(n)), i = O(r, e.indexOf(r));
					for (let e = 0; e < t.length; e++) if (t[e] !== i[e]) return t[e] < i[e] ? -1 : 1;
				}
				return 0;
			});
		}
		return y.filter((e) => n.has(e)).map((e) => ({
			key: e,
			label: v[e],
			options: n.get(e)
		}));
	}
	let o = a.filter((e) => e.value && (Number(e.count || 0) > 0 || i.includes(e.value))).map((e) => ({ ...e }));
	for (let e of i) o.some((t) => t.value === e) || o.push({
		value: e,
		count: 0
	});
	let s = n.order || [];
	o.sort((e, t) => {
		let n = s.indexOf(e.value), r = s.indexOf(t.value);
		return (n < 0 ? s.length : n) - (r < 0 ? s.length : r);
	});
	let c = n.group || n.key;
	return o.length ? [{
		key: c,
		label: "",
		options: o.map((e) => ({
			...e,
			label: e.label || m(r, c, e.value)
		}))
	}] : [];
}
function j(e, t, n) {
	return f.flatMap((r) => {
		let i = "";
		i = r.kind === "date-range" ? e.date_from && e.date_to ? `${e.date_from} 至 ${e.date_to}` : e.date_from ? `自 ${e.date_from}` : e.date_to ? `截至 ${e.date_to}` : "" : r.kind === "text" ? g(e, r.key) : h(e, r.key).map((e) => {
			let i = n && w(n, r.key).find((t) => t.value === e);
			return i?.label ? i.label : r.key === "promotion" && C.test(e) ? E(e, !0) : m(t, r.group || r.key, e);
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
function M(e) {
	return {
		viewScope: (t) => e.viewScope(t),
		normalize: (t) => e.normalize(t),
		fromLegacy: (t) => e.fromLegacy(t),
		toLegacy: (t, n) => e.toLegacy(t, n)
	};
}
function N(e, t = "all", n = "all") {
	return {
		archived: e,
		...t === "all" ? {} : { plus_scope: t },
		...n === "all" ? {} : { team_scope: n }
	};
}
function P(e, t = "all", n = "all") {
	let r = [];
	n === "team" && r.push("Team"), t === "plus" && r.push("Plus");
	let i = r.length ? `${r.join(" 成员中的 ")} 账号` : "账号", a = e === "all" ? r.length ? "" : "全部" : e === "only" ? "已归档" : "未归档", o = [];
	e === "all" && r.length && o.push("含已归档");
	let s = [];
	t === "non_plus" && s.push("Plus"), n === "non_team" && s.push("Team 成员"), s.length && o.push(`不含 ${s.join(" 和 ")}`);
	let c = a && r.length ? `${a} ${i}` : `${a}${i}`;
	return o.length ? `${c}（${o.join("，")}）` : c;
}
export { _ as a, h as c, f as i, g as l, N as n, A as o, M as r, j as s, P as t, l as u };
