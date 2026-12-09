var e = {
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
				"expired",
				"invalid_401",
				"invalid_403",
				"invalid_other",
				"none"
			],
			labels: {
				has: "正常",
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
function t(t, n) {
	let r = e.fields[t], i = r.type === "text" ? { kind: "text" } : {
		kind: "enum",
		group: r.group,
		order: r.order
	};
	return {
		key: t,
		label: r.label,
		...i,
		...n
	};
}
var n = [
	t("id", {
		label: "ID",
		placeholder: "#"
	}),
	t("email", { placeholder: "邮箱或姓名" }),
	t("source"),
	t("registration_driver"),
	t("token"),
	t("account_status"),
	t("password", { label: "账号密码" }),
	{
		key: "plan",
		label: "套餐",
		kind: "enum",
		group: "plan"
	},
	t("quota"),
	t("promotion"),
	t("totp"),
	t("risk"),
	t("codex"),
	{
		key: "date",
		label: "创建 / 更新",
		kind: "date-range"
	},
	t("email_status")
], r = Object.fromEntries(Object.values(e.fields).map((e) => [e.group, e.labels]));
function i(e, t, n) {
	let i = e(t, n);
	if (i && i !== n) return i;
	let a = r[t];
	return a && Object.hasOwn(a, n) ? a[n] : n;
}
function a(e, t) {
	return t === "plan" ? e.plan : t === "id" || t === "email" || t === "date" ? [] : e.filters[t] || [];
}
function o(e, t) {
	return t === "date_from" || t === "date_to" ? e[t] : t === "id" || t === "email" ? e.filters[t] : "";
}
function s(e, t) {
	return t.kind === "date-range" ? !!(e.date_from || e.date_to) : t.kind === "text" ? !!o(e, t.key) : a(e, t.key).length > 0;
}
var c = {
	team: "Team",
	plus: "Plus",
	go: "Go",
	status: "状态",
	legacy: "兼容条件"
}, l = [
	"team",
	"plus",
	"go",
	"status",
	"legacy"
], u = e.promotion.status_order, d = new Set(e.promotion.legacy_values), f = new Set(u), p = new RegExp(e.promotion.pattern, "i");
function m(e, t) {
	let n = e[t];
	return Array.isArray(n) ? n : [];
}
function h(e, t, n = "") {
	if (t && Object.hasOwn(c, t)) return t;
	if (f.has(e)) return "status";
	if (p.test(e)) {
		let e = n.toLowerCase();
		if (/^team(?:\s|·|：|:)/.test(e)) return "team";
		if (/^plus(?:\s|·|：|:)/.test(e)) return "plus";
		if (/^go(?:\s|·|：|:)/.test(e)) return "go";
	}
	return "legacy";
}
function g(e, t = !1) {
	return p.test(e) ? t ? "已选优惠（信息暂不可用）" : "优惠信息暂不可用" : e;
}
function _(e, t, n = !1) {
	let r = String(e.value);
	return e.label ? String(e.label) : p.test(r) ? g(r, n) : i(t, "promotion", r);
}
function v(e, t) {
	let n = String(e.label || "").toLowerCase(), r = /免费|free(?:\s+trial)?/.test(n), i = /半价|五折|half[\s-]*price|50\s*%/.test(n), a = n.match(/(\d+(?:\.\d+)?)\s*%/), o = a ? Number(a[1]) : i ? 50 : r ? 100 : null, s = n.match(/(\d+(?:\.\d+)?)\s*(个?月|周|天|年|months?|weeks?|days?|years?)/), c = s ? Number(s[1]) : Infinity, l = s?.[2] || "", u = l.includes("年") || l.includes("year") ? c * 365 : l.includes("月") || l.includes("month") ? c * 30 : l.includes("周") || l.includes("week") ? c * 7 : (l.includes("天") || l.includes("day"), c);
	return [
		r ? 0 : o === null ? 2 : 1,
		o === null ? 0 : -o,
		u,
		n,
		t
	];
}
function y(e, t, n) {
	let r = new Set(a(e, "promotion")), i = m(t, "promotion"), o = i.some((e) => p.test(String(e.value || ""))), s = /* @__PURE__ */ new Map();
	for (let e of i) {
		let t = String(e.value || "");
		if (!t || t !== "all_none" && !(Number(e.count || 0) > 0) && !r.has(t)) continue;
		let i = _(e, n, r.has(t));
		s.set(t, {
			...e,
			value: t,
			count: e.count == null ? 0 : Number(e.count),
			group: h(t, e.group, i),
			label: i
		});
	}
	s.has("all_none") || s.set("all_none", {
		value: "all_none",
		count: 0,
		group: "status",
		label: _({ value: "all_none" }, n)
	});
	for (let e of r) if (!s.has(e)) {
		let t = _({ value: e }, n, !0);
		s.set(e, {
			value: e,
			count: 0,
			group: h(e, void 0, t),
			label: t
		});
	}
	return [...s.values()].filter((e) => p.test(e.value) || !o || r.has(e.value) || e.group !== "legacy" && !d.has(e.value));
}
function b(e, t, n, r) {
	let o = a(e, n.key), s = n.kind === "enum" ? m(t, n.key) : [];
	if (n.key === "promotion") {
		let n = /* @__PURE__ */ new Map();
		for (let i of y(e, t, r)) {
			let e = h(i.value, i.group), t = n.get(e) || [];
			t.push({
				...i,
				group: e
			}), n.set(e, t);
		}
		for (let e of n.values()) {
			let t = e[0]?.group || "legacy";
			e.sort((n, r) => {
				if (t === "status") {
					let e = u.indexOf(n.value), t = u.indexOf(r.value);
					return (e < 0 ? u.length : e) - (t < 0 ? u.length : t);
				}
				if (t === "team" || t === "plus" || t === "go") {
					let t = v(n, e.indexOf(n)), i = v(r, e.indexOf(r));
					for (let e = 0; e < t.length; e++) if (t[e] !== i[e]) return t[e] < i[e] ? -1 : 1;
				}
				return 0;
			});
		}
		return l.filter((e) => n.has(e)).map((e) => ({
			key: e,
			label: c[e],
			options: n.get(e)
		}));
	}
	let d = s.filter((e) => e.value && (Number(e.count || 0) > 0 || o.includes(e.value))).map((e) => ({ ...e }));
	for (let e of o) d.some((t) => t.value === e) || d.push({
		value: e,
		count: 0
	});
	let f = n.order || [];
	d.sort((e, t) => {
		let n = f.indexOf(e.value), r = f.indexOf(t.value);
		return (n < 0 ? f.length : n) - (r < 0 ? f.length : r);
	});
	let p = n.group || n.key;
	return d.length ? [{
		key: p,
		label: "",
		options: d.map((e) => ({
			...e,
			label: e.label || i(r, p, e.value)
		}))
	}] : [];
}
function x(e, t, r) {
	return n.flatMap((n) => {
		let s = "";
		s = n.kind === "date-range" ? e.date_from && e.date_to ? `${e.date_from} 至 ${e.date_to}` : e.date_from ? `自 ${e.date_from}` : e.date_to ? `截至 ${e.date_to}` : "" : n.kind === "text" ? o(e, n.key) : a(e, n.key).map((e) => {
			let a = r && m(r, n.key).find((t) => t.value === e);
			return a?.label ? a.label : n.key === "promotion" && p.test(e) ? g(e, !0) : i(t, n.group || n.key, e);
		}).join("、");
		let c = `${n.label}：${s}`;
		return s ? [{
			key: n.key,
			label: c,
			title: c,
			removeLabel: `清除${n.label}筛选`
		}] : [];
	});
}
// src/features/accounts/queryAdapter.ts
function S(e) {
	return {
		viewScope: (t) => e.viewScope(t),
		normalize: (t) => e.normalize(t),
		fromLegacy: (t) => e.fromLegacy(t),
		toLegacy: (t, n) => e.toLegacy(t, n)
	};
}
function C(e, t = "all", n = "all") {
	return {
		archived: e,
		...t === "all" ? {} : { plus_scope: t },
		...n === "all" ? {} : { team_scope: n }
	};
}
function w(e, t = "all", n = "all") {
	let r = [];
	n === "team" && r.push("Team"), t === "plus" && r.push("Plus");
	let i = r.length ? `${r.join(" 成员中的 ")} 账号` : "账号", a = e === "all" ? r.length ? "" : "全部" : e === "only" ? "已归档" : "未归档", o = [];
	e === "all" && r.length && o.push("含已归档");
	let s = [];
	t === "non_plus" && s.push("Plus"), n === "non_team" && s.push("Team 成员"), s.length && o.push(`不含 ${s.join(" 和 ")}`);
	let c = a && r.length ? `${a} ${i}` : `${a}${i}`;
	return o.length ? `${c}（${o.join("，")}）` : c;
}
export { s as a, a as c, n as i, o as l, C as n, b as o, S as r, x as s, w as t };
