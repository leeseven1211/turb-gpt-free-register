import { $ as e, B as t, C as n, F as r, G as i, H as a, K as o, L as s, R as c, S as l, Z as u, _ as d, c as f, d as p, dt as m, g as h, h as g, j as _, k as v, l as y, lt as b, m as x, mt as S, n as C, pt as w, s as T, tt as E, v as D, x as O } from "./_plugin-vue_export-helper-PNBfOiF6.js";
import { n as k, r as A, t as j } from "./client-B5R_MNgP.js";
import { n as M, t as N } from "./pagination-Zv8HJD-5.js";
import { a as P, i as F, r as I, t as L } from "./bulkMutations-3wwPI3-H.js";
import { n as R, r as ee, t as z } from "./ListFilterSummary-BtR7cY40.js";
import { t as B } from "./ListResult-BaaoJ6Xw.js";
import { t as V } from "./ListPagination-DOgERT3m.js";
import { n as te, t as H } from "./time-DOD6oyhP.js";
import { n as U, t as W } from "./ColumnResizer-DEmdA7xP.js";
import { t as ne } from "./TableState-CvomNGls.js";
import { t as re } from "./ListToolbar-ls-JFm5z.js";
import { i as ie, n as ae, r as oe, t as se } from "./PopoverTrigger-BpiHNojf.js";
import { t as ce } from "./useNativeDialog-B9Yd_dZw.js";
import { r as le } from "./taskIds-BlchWwUp.js";
// src/features/email/presentation.ts
var G = {
	all: "全部邮箱池",
	outlook: "Outlook",
	generic_api: "通用 API",
	cloudflare_domain: "域名邮箱",
	icloud_hide: "iCloud 隐藏邮箱",
	email_butler: "Butler 本地邮箱"
}, K = {
	available: "可用",
	used: "已用",
	pending_sync: "导入处理中",
	tombstone: "本地已删除",
	replaced: "换绑后邮箱",
	failed: "失败",
	disabled: "已停用"
}, q = {
	available: "待领取",
	pending_sync: "导入处理中",
	tombstone: "本地已删除",
	used_unbound: "已领取未确认",
	bound: "已绑定账号",
	replaced: "已换绑旧邮箱",
	account_deleted: "历史账号已删除",
	registered_unbound: "历史注册无本地账号",
	failed: "失败",
	disabled: "已停用"
}, J = {
	available: "历史未领取",
	disabled: "已停用",
	reserved: "归属已保留",
	used: "已绑定账号",
	replaced: "换绑后地址",
	retired: "历史停用"
}, Y = (e) => ({
	source: e.source,
	email: e.email
}), X = (e) => `${e.source}|${e.email}`, Z = (e) => e instanceof Error ? e.message : String(e);
function Q(e, t = 10) {
	let n = Array.from(e);
	return n.length > t ? n.slice(0, t - 1).join("") + "…" : e;
}
function ue(e) {
	let t = e.resource_meta || {};
	if (e.source === "outlook") {
		let e = [
			["password", "密码"],
			["client_id", "Client ID"],
			["refresh_token", "Refresh Token"]
		];
		return {
			text: `${e.filter(([e]) => t[e]).length}/3 已配置`,
			detail: e.map(([e, n]) => `${n}：${t[e] ? "已配置" : "缺少"}`).join("；")
		};
	}
	return e.source === "generic_api" ? {
		text: t.code_url ? "取码地址已配置" : "缺少取码地址",
		detail: "地址仅在按需复制时读取"
	} : e.source === "icloud_hide" ? {
		text: "Apple 别名",
		detail: e.remote_active === !0 ? "远程已激活" : e.remote_active === !1 ? "远程未激活" : "远程状态未知"
	} : e.source === "email_butler" ? {
		text: "Butler 收码连接",
		detail: "使用导入时保存的收码设置"
	} : {
		text: "运行时配置",
		detail: "由来源服务管理"
	};
}
function de(e) {
	return [e.registered_account_id ? `账号 #${e.registered_account_id}` : "", e.root_task_id ? `任务 #${e.root_task_id}` : ""].filter(Boolean).join(" · ") || (["available", "disabled"].includes(e.state || "") ? "尚未领取" : "历史归属");
}
function fe(e) {
	return {
		service_fact_sync_pending: "导入处理中",
		registration_confirmed: "注册成功保护",
		registration_result_unverified: "注册结果未确认",
		local_email_conflict: "邮箱占用冲突",
		lease_expired: "租约已到期",
		lease_released: "租约已退还",
		lease_revoked: "租约已收回",
		lease_not_found: "原租约缺失",
		request_unknown: "回执未确认",
		request_timeout: "请求超时",
		transport_error: "连接异常"
	}[e.error_code || e.reason_code || e.disabled_reason_code || ""] || (e.service_sync_error ? "处理异常" : e.note ? "备注记录" : e.disabled_reason ? "停用原因" : "—");
}
// src/features/email/readScope.ts
function pe(e, t) {
	let n = !1, r = !1, i = 0, a, o, s = () => n && !document.hidden && !r;
	function c() {
		i++, a?.abort(), a = void 0, clearTimeout(o), o = void 0, e.loading = !1;
	}
	async function l() {
		if (c(), !s()) return;
		let n = i;
		a = new AbortController();
		let r = a.signal, o = () => n === i && s();
		e.loading = !0;
		try {
			await t(r, o), o() && (e.error = "");
		} catch (t) {
			o() && !k(t) && (e.error = Z(t));
		} finally {
			o() && (e.loading = !1, a = void 0);
		}
	}
	function u(e = 0) {
		if (c(), !s()) return;
		let t = i, n = () => {
			t === i && s() && l();
		};
		e ? o = setTimeout(n, e) : queueMicrotask(n);
	}
	return {
		refresh: l,
		schedule: u,
		invalidate: c,
		setActive(e) {
			e === n || r || (n = e, e ? l() : c());
		},
		dispose() {
			r = !0, c();
		},
		eligible: s
	};
}
// src/features/email/useEmailInventory.ts
function me(t, n) {
	let r = e({
		items: [],
		parents: [],
		total: 0,
		page: 1,
		size: 20,
		filters: {
			source: "all",
			q: "",
			status: "",
			used_date: "",
			usage: ""
		},
		facets: {},
		selected: /* @__PURE__ */ new Map(),
		loading: !1,
		error: "",
		summaryError: "",
		busy: !1,
		pendingCommandId: ""
	}), i, a = pe(r, async (e, n) => {
		for (let i = 0; i < 2; i++) {
			let a = await t.inventory({
				page: r.page,
				size: r.size,
				...r.filters
			}, e);
			if (!n()) return;
			r.total = Math.max(0, Number(a.total) || 0);
			let o = M(r.total, r.size);
			if (r.page > o) {
				if (r.page = o, !i) continue;
				throw Error("列表范围已变化，请刷新后重试");
			}
			r.items = a.items || [], r.facets = a.facets || {};
			break;
		}
		try {
			let i = await t.derivationSummary(e);
			n() && (r.parents = i.parents || [], r.summaryError = "");
		} catch (e) {
			n() && !(e instanceof Error && e.name === "AbortError") && (r.summaryError = `子地址历史读取失败：${Z(e)}`);
		}
	});
	function o(e) {
		let t = Object.keys(e).filter((t) => e[t] !== r.filters[t]);
		t.length && (Object.assign(r.filters, e), r.page = 1, t.some((e) => e !== "q") && r.selected.clear(), a.schedule(t.every((e) => e === "q") ? 250 : 0));
	}
	function s(e, t) {
		t ? r.selected.set(X(e), Y(e)) : r.selected.delete(X(e));
	}
	function c(e) {
		for (let t of r.items) s(t, e);
	}
	async function l() {
		try {
			await n.onInventoryChanged();
		} catch (e) {
			n.notify(`显示刷新失败：${Z(e)}`, { tone: "warning" });
		}
		await a.refresh();
	}
	async function u(e) {
		if (!r.busy) {
			r.busy = !0;
			try {
				await e();
			} catch (e) {
				if (e instanceof Error && e.name === "AbortError") return;
				e instanceof L ? n.notify(e.message, { tone: "warning" }) : n.notify(`操作失败：${Z(e)}`, { tone: "error" });
			} finally {
				r.busy = !1, r.pendingCommandId = "";
			}
		}
	}
	let d = { onAccepted: (e) => {
		r.pendingCommandId = String(e.command_id);
	} };
	function f(e, t = [], r = 0) {
		let i = t.map((e) => `${e.email}：${e.reason || "未返回具体原因"}`);
		r && i.unshift(`其中 ${r} 个已保留原租约`), n.notify(`${e}${t.length ? `，跳过 ${t.length} 个` : ""}`, {
			tone: t.length ? "warning" : "success",
			details: i.join("\n")
		});
	}
	async function p() {
		let e = Array.from(r.selected.values(), Y), i = r.filters.source;
		e.length && !r.busy && await u(async () => {
			if (!await n.confirm(`确定从本地邮箱池移除选中的 ${e.length} 个邮箱吗？\n\n仅本地移除，不抹历史；存在本地址账号或换绑账号时会跳过；已用、未知或有成功历史的地址保留租约；母子地址分别判断，保留必要收码资料。`)) return;
			let a = await t.bulkDelete({
				items: e,
				source: i
			}, d);
			r.pendingCommandId = "";
			let o = Array.isArray(a.deleted) ? a.deleted : [], s = new Set(e.map(X)), c = new Set(o.map(X).filter((e) => s.has(e)));
			for (let e of c) r.selected.delete(e);
			c.size && (r.items = r.items.filter((e) => !c.has(X(e))), r.total = Math.max(0, r.total - c.size));
			let u = a.lease_retained_count ?? o.filter((e) => e.sync?.lease_retained).length;
			f(`已删除 ${a.deleted_count ?? c.size} 个`, a.skipped, u), await l();
		});
	}
	async function m(e) {
		let i = Array.from(r.selected.values(), Y), a = r.filters.source;
		if (!i.length || r.busy) return;
		let o = {
			available: "未使用/可用",
			disabled: "停用",
			failed: "失败"
		}[e] || e;
		await u(async () => {
			if (!await n.confirm(`确定把选中的 ${i.length} 个邮箱标记为${o}吗？`)) return;
			let s = await t.bulkStatus({
				items: i,
				status: e,
				source: a,
				note: `批量标记${o}`
			}, d);
			r.pendingCommandId = "";
			let c = Array.isArray(s.updated) ? s.updated : [];
			for (let e of c) i.some((t) => X(t) === X(e)) && r.selected.delete(X(e));
			f(`已更新 ${s.updated_count ?? c.length} 个`, s.skipped), await l();
		});
	}
	async function h(e, i) {
		let a = Y(e);
		await u(async () => {
			if (i === "delete") {
				if (!await n.confirm(`确定从本地邮箱池移除 ${a.email}？\n\n仅本地移除，不抹历史；存在本地址账号或换绑账号时会跳过；已用、未知或有成功历史的地址保留租约；母子地址分别判断，保留必要收码资料。`)) return;
				let e = await t.delete(a);
				e.deleted ? (r.selected.delete(X(a)), r.items = r.items.filter((e) => X(e) !== X(a)), r.total = Math.max(0, r.total - 1), n.notify(e.sync?.message || "本地已移除，保留使用历史", { tone: "success" }), await l()) : n.notify(e.reason ? `未能移除：${e.reason}` : "邮箱未能移除", { tone: "warning" });
			} else {
				if (["replaced", "pending_sync"].includes(e.status || "")) return;
				let r = {
					available: "手动恢复可用",
					disabled: "手动停用",
					failed: "手动标记失败"
				};
				if (!r[i]) return;
				await t.status({
					...a,
					status: i,
					note: r[i]
				}), n.notify(`状态已更新：${a.email}`, {
					tone: "success",
					details: r[i]
				}), await l();
			}
		});
	}
	async function g(e) {
		let r = Y(e);
		await u(async () => {
			i = new AbortController();
			let e = i.signal, a = await t.secret(r, e);
			if (!e.aborted) {
				if (!a.value) throw Error("对应内容为空");
				await n.clipboard(a.value), n.notify("已复制");
			}
		});
	}
	async function _() {
		let e = r.items.map(Y);
		e.length && await u(async () => {
			i = new AbortController();
			let r = i.signal, a = await t.secrets(e, r);
			if (r.aborted) return;
			let o = (a.values || []).map((e) => e.value).filter(Boolean);
			if (!o.length) throw Error("当前页没有可复制内容");
			await n.clipboard(o.join("\n")), f(`已复制 ${o.length} 个邮箱素材`, a.skipped);
		});
	}
	return {
		state: r,
		refresh: a.refresh,
		setActive(e) {
			e || i?.abort(), a.setActive(e);
		},
		dispose() {
			i?.abort(), a.dispose();
		},
		updateFilters: o,
		toggle: s,
		togglePage: c,
		bulkDelete: p,
		bulkStatus: m,
		rowAction: h,
		copyRow: g,
		copyPage: _,
		resetFilters() {
			Object.assign(r.filters, {
				source: "all",
				q: "",
				status: "",
				used_date: "",
				usage: ""
			}), r.selected.clear(), r.page = 1, a.schedule();
		},
		setPage(e) {
			Number.isSafeInteger(e) && (r.page = N(e, r.total, r.size), a.schedule());
		},
		setSize(e) {
			!Number.isSafeInteger(e) || e < 1 || e > 500 || (r.size = e, r.page = 1, a.schedule());
		},
		async refreshDerivationSummary() {
			a.eligible() && await a.refresh();
		}
	};
}
// src/features/email/useEmailHistory.ts
var he = () => ({
	source: "all",
	parent_id: "",
	q: "",
	parent_q: "",
	state: "",
	related_q: "",
	created_from: "",
	created_to: ""
});
function ge(t, n) {
	let r = e({
		items: [],
		total: 0,
		page: 1,
		size: 50,
		filters: he(),
		parentEmail: "",
		selected: /* @__PURE__ */ new Map(),
		loading: !1,
		error: ""
	}), i = pe(r, async (e, n) => {
		for (let i = 0; i < 2; i++) {
			let a = await t.history({
				page: r.page,
				size: r.size,
				...r.filters
			}, e);
			if (!n()) return;
			r.total = Math.max(0, Number(a.total) || 0);
			let o = M(r.total, r.size);
			if (r.page > o) {
				if (r.page = o, !i) continue;
				throw Error("列表范围已变化，请刷新后重试");
			}
			r.items = a.items || [];
			for (let e of r.items) r.selected.has(String(e.id)) && r.selected.set(String(e.id), { ...e });
			return;
		}
	});
	function a(e) {
		Object.entries(e).every(([e, t]) => t === r.filters[e]) || (e.source !== void 0 && e.source !== r.filters.source && (r.filters.parent_id = "", r.parentEmail = ""), Object.assign(r.filters, e), r.page = 1, r.selected.clear(), i.schedule(Object.keys(e).every((e) => [
			"q",
			"parent_q",
			"related_q"
		].includes(e)) ? 250 : 0));
	}
	function o(e, t) {
		t ? r.selected.set(String(e.id), { ...e }) : r.selected.delete(String(e.id));
	}
	return {
		state: r,
		refresh: i.refresh,
		setActive: i.setActive,
		dispose: i.dispose,
		updateFilters: a,
		toggle: o,
		togglePage(e) {
			for (let t of r.items) o(t, e);
		},
		resetFilters() {
			Object.assign(r.filters, he()), r.parentEmail = "", r.selected.clear(), r.page = 1, i.schedule();
		},
		scopeParent(e) {
			Object.assign(r.filters, he(), {
				source: e.source,
				parent_id: String(e.id)
			}), r.parentEmail = e.email, r.selected.clear(), r.page = 1, i.schedule();
		},
		clearParent() {
			r.filters.parent_id = "", r.parentEmail = "", r.selected.clear(), r.page = 1, i.schedule();
		},
		setPage(e) {
			Number.isSafeInteger(e) && (r.page = N(e, r.total, r.size), i.schedule());
		},
		setSize(e) {
			!Number.isSafeInteger(e) || e < 1 || e > 100 || (r.size = e, r.page = 1, i.schedule());
		},
		async copy() {
			let e = r.selected.size ? Array.from(r.selected.values()) : r.items;
			if (!e.length) n.notify("当前没有可复制的子邮箱");
			else try {
				await n.clipboard(e.map((e) => e.email).filter(Boolean).join("\n")), n.notify(`已复制 ${e.length} 条历史子邮箱`);
			} catch (e) {
				n.notify(`复制失败：${Z(e)}`);
			}
		}
	};
}
// src/features/email/useLocalImport.ts
var _e = {
	outlook: {
		label: "Outlook 邮箱池",
		placeholder: "email----password----clientId----refreshToken",
		hint: "每行一条，支持 ---- 和 ==== 分隔符；多余字段不会写入邮箱池。"
	},
	generic_api: {
		label: "通用 API 取码邮箱",
		placeholder: "email----取码地址----2026-12-01T12:00:00+08:00",
		hint: "第三字段可填写带时区的 ISO8601 有效期，每行有效期优先于批次值；旧两段格式仍支持。"
	},
	email_butler: {
		label: "Butler 已租用邮箱",
		placeholder: "owned@icloud.com\nowned@outlook.com",
		hint: "每行一个已在 Butler 长期租用的完整邮箱地址；手动导入仅恢复本人原租约。需要补充新邮箱时使用“从 Butler 导入”。"
	}
};
function ve(t, n) {
	let r = e({
		open: !1,
		source: "outlook",
		text: "",
		expiresAt: "",
		preview: null,
		loading: !1,
		busy: !1,
		error: ""
	}), i = !1, a = !1, o = 0, s, c = "";
	function l() {
		return {
			source: r.source,
			text: r.text,
			...r.source === "generic_api" && r.expiresAt.trim() ? { expires_at: r.expiresAt.trim() } : {}
		};
	}
	function u() {
		o++, s?.abort(), s = void 0, r.loading = !1, r.preview = null, c = "";
	}
	function d(e) {
		Object.assign(r, e), u(), r.error = "";
	}
	async function f() {
		let e = l(), n = JSON.stringify(e);
		if (u(), !i || document.hidden || !r.open || a) return null;
		if (!e.text.trim()) return r.error = "请粘贴邮箱资源", null;
		let d = o;
		s = new AbortController(), r.loading = !0, r.error = "";
		try {
			let a = await t.localPreview(e, s.signal);
			return d !== o || !i || document.hidden || !r.open || n !== JSON.stringify(l()) ? null : (r.preview = a, c = n, a);
		} catch (e) {
			return d === o && !k(e) && (r.error = Z(e)), null;
		} finally {
			d === o && (r.loading = !1);
		}
	}
	async function p() {
		if (r.busy || !r.text.trim()) return;
		let e = l(), i = JSON.stringify(e);
		r.busy = !0, r.error = "";
		try {
			let a = r.preview && c === i ? r.preview : await f();
			if (!a || i !== JSON.stringify(l())) return;
			if (!Number(a.new || 0)) {
				r.error = "没有可新增的邮箱资源，请修改内容后重新预览。";
				return;
			}
			let o = await t.localImport(e);
			JSON.stringify(l()) === i && (r.text = "", u());
			let s = o.skipped || 0, d = `邮箱导入：已接收 ${o.accepted_count ?? o.inserted ?? 0} 个，跳过 ${s} 个`, p = [`解析 ${o.parsed || 0} 行，导入处理中 ${o.pending_sync_count || 0} 个，无效 ${o.invalid || 0} 行，忽略多余字段 ${o.extra_fields || 0} 个`, ...(o.invalid_rows || []).map((e) => `第 ${e.line} 行：${e.reason}`)], m = !!(s || o.invalid || o.extra_fields);
			n.notify(d, {
				tone: m ? "warning" : "success",
				details: p.join("\n")
			});
			try {
				await n.onInventoryChanged();
			} catch (e) {
				n.notify("邮箱库存显示刷新失败", {
					tone: "warning",
					details: Z(e)
				});
			}
		} catch (e) {
			let t = e instanceof j && e.status >= 400 && e.status < 500;
			n.notify(t ? "导入被拒绝" : "导入结果未确认", {
				tone: "error",
				details: `${Z(e)}。${t ? "已保留原素材。" : "已保留原素材，请先核对库存。系统不会自动重复提交。"}`
			});
		} finally {
			r.busy = !1;
		}
	}
	return {
		state: r,
		update: d,
		preview: f,
		submit: p,
		open(e = "outlook") {
			r.open = !0, _e[e] && r.source !== e && d({ source: e });
		},
		close() {
			r.open = !1, u();
		},
		setActive(e) {
			i = e, e || u();
		},
		dispose() {
			a = !0, u();
		}
	};
}
// src/features/email/butlerLabels.ts
var ye = [
	{
		value: "icloud_hme",
		label: "iCloud 隐藏邮箱"
	},
	{
		value: "outlook_graph",
		label: "Outlook / Hotmail"
	},
	{
		value: "cloudflare",
		label: "Cloudflare"
	},
	{
		value: "mailcom",
		label: "mail.com"
	},
	{
		value: "auto",
		label: "全部来源"
	}
], be = {
	source_unavailable: "来源不可用",
	active_same_service: "OpenAI 已租用",
	other_service_exclusive: "其他服务占用",
	history_blocked: "历史占用限制",
	cooldown: "冷却中"
}, xe = {
	global_capacity: "等待全局业务空位",
	type_capacity: "等待邮箱导入空位",
	batch_capacity: "等待当前导入批次空位",
	fairness_turn: "等待其他类型或批次轮转",
	scheduler_store_unavailable: "等待数据库恢复后继续准入",
	concurrency_policy_migration_required: "等待保存部署并发策略",
	concurrency_policy_invalid: "等待修正并发策略",
	concurrency_policy_missing: "等待补齐邮箱导入并发策略"
}, Se = {
	local_email_conflict: "本地已有或被其他任务占用",
	handoff_rejected: "Butler 拒绝交接",
	handoff_unconfirmed: "Butler 交接请求未收到回执，可继续原批次恢复",
	import_interrupted: "服务重启导致中断，可继续原批次",
	original_route_unavailable: "原 Butler 连接或收件配置不可用",
	fixed_route_unavailable: "原固定收件配置不可用",
	butler_remote_unavailable: "无法连接 Butler，稍后可继续原批次",
	handoff_contract_unsupported: "Butler 消费身份或交接能力不匹配",
	import_storage_unavailable: "本地数据库暂时不可用，可继续原批次",
	import_internal_error: "本地导入处理异常，可继续原批次",
	handoff_timeout: "Butler 响应超时，可继续原批次核实",
	permission_denied: "当前 Key 缺少操作权限，请检查 Butler 授权",
	service_not_allowed: "当前 Key 无权使用 OpenAI 服务",
	no_inventory: "Butler 当前没有符合条件的可租邮箱",
	lease_expired: "原租约已到期，请核对原租约",
	lease_released: "原租约已退租，不能重新随机分配替代地址",
	lease_revoked: "原租约已被收回，请核对 Butler 租约记录",
	lease_not_found: "未找到本人原租约，请检查迁移映射",
	idempotency_conflict: "原请求编号与内容冲突，已保留原意图",
	idempotency_result_expired: "原请求回执已过期，须核对原租约后恢复",
	request_unknown: "Butler 请求未收到回执，继续原批次恢复同一请求",
	request_timeout: "Butler 请求超时，继续原批次恢复同一请求",
	transport_error: "Butler 连接异常，继续原批次恢复同一请求",
	butler_availability_invalid: "Butler 可用数量响应无效",
	butler_filter_unsupported: "当前 API 仅支持邮箱来源和数量",
	handoff_rate_limited: "Butler 请求受限，稍后可继续原批次",
	handoff_remote_unavailable: "Butler 服务暂时不可用，可继续原批次",
	handoff_identity_mismatch: "Butler 回执与原邮箱身份不一致，可继续原批次核实",
	handoff_response_invalid: "Butler 回执缺失、重复或格式无效，可继续原批次核实",
	inventory_batch_invalid: "Butler 批量请求格式无效",
	inventory_import_item_invalid: "Butler 原邮箱交接参数无效",
	inventory_policy_forbidden: "Butler 消费策略不允许交接此邮箱",
	inventory_client_required: "Butler 未返回有效的消费客户端身份",
	icloud_identity_not_found: "Butler 未找到原完整邮箱身份",
	inventory_candidate_unavailable: "Butler 原邮箱库存当前不可交接",
	acquisition_owner_mismatch: "Butler 原交接归属不一致",
	acquisition_identity_mismatch: "Butler 原交接对应的邮箱身份不一致",
	icloud_identity_unavailable: "Butler 原邮箱身份当前不可用",
	inventory_storage_unavailable: "Butler 数据库暂时不可用，可继续原批次"
}, Ce = "turb.butler-import.v1", we = (e) => [
	"completed",
	"succeeded",
	"done"
].includes(e || ""), Te = (e) => [
	"pending",
	"queued",
	"running",
	"processing"
].includes(e || ""), Ee = (e) => JSON.stringify([
	e.updated_at,
	e.status,
	e.imported,
	e.pending,
	e.submitting,
	e.unknown,
	e.failed,
	e.error_code,
	e.blocked_by
]);
function De(t, n, r) {
	let i = e({
		open: !1,
		filters: {
			provider: "icloud_hme",
			count: 10
		},
		providers: [...ye],
		preview: null,
		request: null,
		batch: null,
		busy: !1,
		polling: !1,
		previewing: !1,
		error: "",
		storageError: !1,
		resumePending: null
	}), a = !1, o = !1, s = 0, c = 0, l, u, d, f, p, m = null, h = -1, g = 0, _ = null, v = r.now || Date.now, y = () => a && !document.hidden && !o;
	try {
		let e = JSON.parse(r.storage.getItem("turb.butler-import.v1") || "null");
		e && typeof e.request_id == "string" && typeof e.preview_token == "string" && (i.request = {
			request_id: e.request_id,
			preview_token: e.preview_token,
			filters: e.filters
		}, e.filters && typeof e.filters.provider == "string" && Number.isSafeInteger(e.filters.count) && (i.filters = {
			provider: e.filters.provider,
			count: e.filters.count
		}), typeof e.batch_id == "string" && e.batch_id && (i.batch = {
			batch_id: e.batch_id,
			status: typeof e.batch_status == "string" ? e.batch_status : "running"
		}, e.batch_status !== "cancelled" && typeof e.resume_revision == "string" && (i.resumePending = e.resume_revision)));
	} catch {
		i.storageError = !0, i.error = "无法读取浏览器中的导入记录；请先恢复浏览器存储后再导入。";
	}
	function b() {
		i.request && r.storage.setItem(Ce, JSON.stringify({
			...i.request,
			...i.batch ? {
				batch_id: i.batch.batch_id,
				batch_status: i.batch.status
			} : {},
			...i.resumePending ? { resume_revision: i.resumePending } : {}
		}));
	}
	function S() {
		s++, l?.abort(), d?.abort(), clearTimeout(f), i.preview = null, i.previewing = !1;
	}
	function C() {
		S(), c++, u?.abort(), u = void 0, m = null, i.polling = !1, clearTimeout(p);
	}
	let w = x(() => Te(i.batch?.status)), T = x(() => i.batch?.status === "cancelled" || !!i.batch && !i.batch.can_retry && !Number(i.batch.unknown || i.batch.internal_unknown_count || 0) && [
		"completed",
		"succeeded",
		"done",
		"partial",
		"partial_success",
		"failed",
		"rejected"
	].includes(i.batch.status)), E = x(() => !!i.request && !i.busy && !i.polling && i.batch?.status !== "cancelled" && !w.value && !i.resumePending && (!i.batch || i.batch.can_retry === !0)), D = x(() => !!i.batch && i.batch.can_cancel !== !1 && i.batch.status !== "cancelled" && !we(i.batch.status)), O = x(() => {
		if (i.resumePending) return "正在恢复原批次";
		let e = i.batch;
		return e ? {
			pending: "等待导入",
			queued: "等待导入",
			running: "正在导入",
			processing: "正在导入",
			partial: e.can_retry ? "部分完成，可继续原批次" : "本批次已结束（部分失败）",
			partial_success: e.can_retry ? "部分成功，可继续原批次" : "本批次已结束（部分成功）",
			completed: "导入完成",
			succeeded: "导入完成",
			done: "导入完成",
			failed: "导入失败",
			rejected: "导入未开始",
			unknown: "导入失败",
			cancelled: "本批次已终止"
		}[e.status] || "状态记录缺失" : i.busy ? "正在提交导入" : "导入请求响应缺失";
	}), A = x(() => {
		let e = i.batch;
		if (!e) return "可以关闭窗口，已保存原请求；重新打开后可恢复结果。";
		let t = [e.status === "cancelled" ? "已停止后续导入。已导入邮箱、原租约和失败记录均保留；已发出的请求仍会保存结果。" : w.value || i.resumePending ? "可以关闭窗口，导入会在后台继续；刷新页面也能恢复。" : e.can_retry ? "可继续原批次处理剩余邮箱，已导入的邮箱会保留。" : "已导入的邮箱已加入本地库存，可以关闭窗口或新建导入。"];
		for (let n of e.blocked_by || []) t.push(xe[n] || `等待准入（${n}）`);
		e.error_code && t.push(`${Se[e.error_code] || "批次异常"}（${e.error_code}）`);
		for (let [n, r] of Object.entries(e.error_counts || {})) t.push(`${Se[n] || "处理异常"}（${n}）：${r} 个`);
		return e.internal_unknown_count && t.push(`原请求仍有 ${e.internal_unknown_count} 个待核实回执，保留原批次恢复；内部状态：${e.internal_status || "未记录"}。`), t.join("\n");
	}), M = x(() => {
		let e = i.preview;
		if (!e) return "";
		let t = Object.entries(be).filter(([t]) => Number.isSafeInteger(e.availability_buckets?.[t]) && Number(e.availability_buckets?.[t]) > 0).map(([t, n]) => `${n} ${e.availability_buckets[t]} 个`);
		return `当前可用 ${Number(e.available || 0)} 个 · 本次可导入 ${Number(e.selected || 0)} 个。${t.length ? `${Number.isSafeInteger(e.resource_total) ? `当前查询范围 ${e.resource_total} 个` : "当前查询范围"}：${t.join(" · ")}。` : ""}Butler“未租用”不等于可用于 OpenAI。查询不占用库存；确认后由 Butler 分配地址，导入时再核对本地占用。`;
	});
	function N() {
		clearTimeout(p), y() && i.batch && i.batch.status !== "cancelled" && (w.value || i.resumePending) && (p = setTimeout(() => void V(), 2e3));
	}
	function P() {
		let e = Number(i.batch?.imported || 0);
		!e || e === h || _ || w.value && h >= 0 && v() - g < 15e3 || (_ = Promise.resolve().then(() => n.onInventoryChanged()).then(() => {
			h = e;
		}, (e) => {
			i.error = `邮箱已导入，但显示未完全刷新：${Z(e)}`;
		}).finally(() => {
			_ = null, g = v(), !w.value && Number(i.batch?.imported || 0) !== e && P();
		}));
	}
	function F(e) {
		if (!e.batch?.batch_id) throw Error("服务端未返回导入批次");
		if (i.batch && i.batch.batch_id !== e.batch.batch_id) throw Error("服务端返回了不同批次，保留原批次恢复原请求");
		let t = i.batch?.status === "cancelled";
		try {
			let n = JSON.parse(r.storage.getItem("turb.butler-import.v1") || "null");
			t ||= n?.batch_id === e.batch.batch_id && n.batch_status === "cancelled";
		} catch {}
		let n = t ? {
			...e.batch,
			status: "cancelled",
			can_retry: !1,
			can_cancel: !1
		} : e.batch;
		i.resumePending && (Te(n.status) || Ee(n) !== i.resumePending) && (i.resumePending = null), i.batch = n, n.status === "cancelled" && (i.resumePending = null, c++, u?.abort(), i.polling = !1, clearTimeout(p));
		try {
			b();
		} catch {
			i.error = "原请求已保存，批次编号暂未写入浏览器；重开后将恢复原请求。";
		}
		P();
	}
	async function I() {
		if (!y() || !i.open || i.request || i.busy) return;
		let e = { ...i.filters };
		if (S(), i.error = "", !ye.some((t) => t.value === e.provider)) {
			i.error = "请选择支持的邮箱来源";
			return;
		}
		if (!Number.isSafeInteger(e.count) || e.count < 1) {
			i.error = "数量须为大于0的整数";
			return;
		}
		let n = s;
		l = new AbortController(), i.previewing = !0;
		try {
			let r = await t.butlerPreview(e, l.signal);
			if (n !== s || !y() || !i.open || JSON.stringify(e) !== JSON.stringify(i.filters)) return;
			if (!r.preview_token) throw Error("可用数量查询未返回有效结果，请刷新数量");
			i.preview = {
				...r,
				filters: e
			}, r.selected || (i.error = "当前没有可用于 OpenAI 的邮箱，请在 Butler 按目标服务核对来源状态、历史占用和冷却限制后刷新数量。");
		} catch (e) {
			n === s && !k(e) && (i.error = `查询可用数量失败：${Z(e)}`);
		} finally {
			n === s && (i.previewing = !1);
		}
	}
	function L(e) {
		i.request || (Object.assign(i.filters, e), S(), i.error = "", y() && i.open && (f = setTimeout(() => void I(), 400)));
	}
	async function R() {
		if (i.open = !0, i.storageError) return;
		if (i.batch) {
			await V();
			return;
		}
		if (i.request) {
			i.error = "上次导入未收到响应，请重试原请求恢复结果。";
			return;
		}
		if (!y()) return;
		d = new AbortController();
		let e = s;
		try {
			let n = await t.options(d.signal);
			if (e !== s || !y() || !i.open) return;
			n.providers?.length && (i.providers = n.providers);
		} catch (t) {
			e === s && !k(t) && (i.error = `读取导入选项失败：${Z(t)}`);
		}
		e === s && await I();
	}
	function ee() {
		i.open = !1, S();
	}
	async function z() {
		if (i.busy || i.polling || !i.request || i.batch?.status === "cancelled" || i.batch && !i.batch.can_retry) return;
		let e = {
			request_id: i.request.request_id,
			preview_token: i.request.preview_token
		}, n = i.batch;
		i.busy = !0, i.error = "";
		try {
			let r = await (n ? t.retryBatch(n.batch_id, e) : t.createBatch(e));
			n && (i.resumePending = Ee(n)), F(r);
		} catch (e) {
			if (!i.batch && e instanceof j && [
				"import_preview_not_found",
				"import_preview_expired",
				"import_preview_empty",
				"import_snapshot_conflict"
			].includes(e.code)) try {
				r.storage.removeItem(Ce), i.request = null, S(), i.error = `导入尚未开始：${Z(e)}。请重新预览。`;
			} catch {
				i.error = "导入尚未开始，但原记录暂未清除；请恢复浏览器存储后重试原请求。";
			}
			else i.error = `导入请求失败：${Z(e)}。请${i.batch ? "继续原批次" : "重试原请求"}恢复，已保留原编号。`;
		} finally {
			i.busy = !1, N();
		}
	}
	async function B() {
		if (!(i.busy || i.request || !i.preview || i.preview.selected < 1)) {
			if (JSON.stringify(i.filters) !== JSON.stringify(i.preview.filters)) S(), i.error = "筛选已变化，请刷新可用数量。";
			else {
				try {
					if (i.storageError) throw Error("storage");
					i.request = {
						request_id: (r.uuid || (() => crypto.randomUUID()))(),
						preview_token: i.preview.preview_token,
						filters: { ...i.filters }
					}, b();
				} catch {
					i.request = null, i.error = "无法保存导入请求，请启用浏览器本地存储后重试。";
					return;
				}
				await z();
			}
		}
	}
	async function V() {
		if (m) return m;
		if (!y() || !i.batch || i.busy) return;
		clearTimeout(p);
		let e = ++c, n = i.batch.batch_id;
		u = new AbortController(), i.polling = !0;
		let r = (async () => {
			try {
				let r = await t.batch(n, u.signal);
				if (e !== c || !y() || i.batch?.batch_id !== n) return;
				i.error = "", F(r);
			} catch (t) {
				e === c && !k(t) && (i.error = `暂时无法读取原批次：${Z(t)}。请重开此窗口恢复查看。`);
			} finally {
				e === c && (i.polling = !1, m = null, N());
			}
		})();
		m = r, await r;
	}
	async function te() {
		if (i.busy || !D.value || !i.batch) return;
		let e = i.batch.batch_id;
		i.busy = !0, i.error = "";
		try {
			let n = await t.cancelBatch(e);
			if (F(n), n.batch.status !== "cancelled" && !we(n.batch.status)) throw Error("服务端未返回终止回执");
			c++, u?.abort(), m = null, i.polling = !1;
		} catch (e) {
			i.error = `终止请求失败：${Z(e)}。已保留原批次，请重试终止或查看原批次状态。`;
		} finally {
			i.busy = !1, N();
		}
	}
	async function H() {
		if (!(!T.value || i.busy || i.polling)) {
			try {
				r.storage.removeItem(Ce);
			} catch {
				i.error = "无法清除上次导入记录，请恢复浏览器存储后重试。";
				return;
			}
			C(), i.request = null, i.batch = null, i.resumePending = null, i.error = "", h = -1, g = 0, await I();
		}
	}
	function U(e) {
		if (e.key === "turb.butler-import.v1" && e.newValue && i.batch) try {
			let t = JSON.parse(e.newValue);
			if (t.batch_id !== i.batch.batch_id || t.batch_status !== "cancelled") return;
			c++, u?.abort(), m = null, clearTimeout(p), i.polling = !1, i.resumePending = null, i.batch = {
				...i.batch,
				status: "cancelled",
				can_retry: !1,
				can_cancel: !1
			};
		} catch {}
	}
	return window.addEventListener("storage", U), {
		state: i,
		isRunning: w,
		canReset: T,
		canRetry: E,
		canCancel: D,
		batchTitle: O,
		batchDetails: A,
		availability: M,
		open: R,
		close: ee,
		preview: I,
		changeFilters: L,
		apply: B,
		retry: z,
		poll: V,
		cancel: te,
		reset: H,
		setActive(e) {
			o || e === a || (a = e, e ? i.batch ? V() : i.open && !i.request && R() : C());
		},
		dispose() {
			o = !0, C(), window.removeEventListener("storage", U);
		}
	};
}
// src/features/email/EmailOverview.vue?vue&type=script&setup=true&lang.ts
var Oe = ["aria-busy"], ke = { class: "em-heading" }, Ae = { class: "em-actions" }, je = ["aria-expanded"], Me = ["disabled"], Ne = {
	key: 0,
	class: "em-error",
	role: "alert"
}, Pe = { class: "em-source-cards" }, Fe = { class: "em-source-title" }, Ie = { class: "em-source-number" }, Le = { key: 0 }, Re = {
	key: 1,
	role: "status"
}, ze = { class: "em-import-prompt" }, Be = { class: "em-actions" }, Ve = /* @__PURE__ */ n({
	__name: "EmailOverview",
	props: {
		sources: {},
		expanded: { type: Boolean },
		loading: { type: Boolean },
		error: {},
		butlerLabel: {}
	},
	emits: [
		"refresh",
		"expand",
		"source",
		"localImport",
		"butlerImport"
	],
	setup(e, { emit: n }) {
		let a = e, o = n, c = (e) => e === !0 || e === "true", l = (e) => e.kind === "local_pool" || (e.default_visible === void 0 ? c(e.enabled) || c(e.dependency) : c(e.default_visible)), u = x(() => a.sources.filter((e) => !l(e)).length), f = x(() => a.expanded ? a.sources : a.sources.filter(l)), _ = (e) => e.kind !== "on_demand" && !!G[e.source] && e.source !== "all";
		function v(e) {
			return e.kind === "local_pool" ? "本地库存" : c(e.enabled) ? "已启用" : c(e.dependency) ? "收码依赖" : c(e.history_available) || Number(e.total) > 0 ? "历史/已停用" : "未启用";
		}
		return (n, a) => (r(), D("section", {
			class: "em-overview",
			"aria-label": "邮箱资源平台",
			"aria-busy": e.loading
		}, [
			g("div", ke, [a[5] ||= g("p", { class: "em-heading-note" }, "仅从本地库存领取邮箱，用完后请从 Butler 或其他来源手动导入。", -1), g("div", Ae, [u.value ? (r(), D("button", {
				key: 0,
				class: "em-button",
				"aria-expanded": e.expanded,
				onClick: a[0] ||= (e) => o("expand")
			}, S(e.expanded ? "隐藏未启用" : `显示未启用（${u.value}）`), 9, je)) : d("", !0), g("button", {
				class: "em-button ui-refresh-button",
				disabled: e.loading,
				onClick: a[1] ||= (e) => o("refresh")
			}, S(e.loading ? "刷新中…" : "刷新资源"), 9, Me)])]),
			e.error ? (r(), D("p", Ne, [O(S(e.error) + " ", 1), g("button", {
				class: "em-button",
				onClick: a[2] ||= (e) => o("refresh")
			}, "重试")])) : d("", !0),
			g("div", Pe, [(r(!0), D(p, null, s(f.value, (e) => (r(), h(t(_(e) ? "button" : "article"), {
				key: e.source,
				type: _(e) ? "button" : void 0,
				class: m(["em-source-card", { "is-clickable": _(e) }]),
				onClick: (t) => _(e) && o("source", e.source)
			}, {
				default: i(() => [
					g("div", Fe, [g("strong", null, S(e.label || b(G)[e.source] || e.source), 1), g("span", null, S(v(e)), 1)]),
					g("strong", Ie, S(e.kind === "on_demand" ? "按需" : e.available ?? 0), 1),
					g("p", null, S(e.kind === "on_demand" ? "运行时领取 / 创建" : `总数 ${e.total || 0} · 已用 ${e.used || 0} · 失败 ${e.failed || 0} · 停用 ${e.disabled || 0}`), 1),
					e.dependency_reason ? (r(), D("small", Le, S(e.dependency_reason), 1)) : d("", !0)
				]),
				_: 2
			}, 1032, [
				"type",
				"class",
				"onClick"
			]))), 128))]),
			f.value.length ? d("", !0) : (r(), D("p", Re, S(e.loading ? "正在加载邮箱资源…" : "暂无已启用邮箱服务，可显示未启用的服务。"), 1)),
			g("section", ze, [a[6] ||= g("div", null, [
				g("span", null, "Email Butler"),
				g("h3", null, "手动补充本地库存"),
				g("p", null, "从 Butler 选择 iCloud HME 母邮箱或子邮箱导入，也可粘贴已有完整地址。注册任务仅领取本地库存。")
			], -1), g("div", Be, [g("button", {
				class: "em-button em-primary",
				"data-butler-opener": "",
				onClick: a[3] ||= (e) => o("butlerImport")
			}, S(e.butlerLabel), 1), g("button", {
				class: "em-button",
				onClick: a[4] ||= (e) => o("localImport")
			}, "粘贴导入")])])
		], 8, Oe));
	}
}), He = {
	key: 0,
	class: "em-filter-field"
}, Ue = ["aria-label"], We = ["data-filter-value"], Ge = [
	"name",
	"value",
	"checked"
], Ke = ["data-filter-value"], qe = [
	"name",
	"value",
	"checked",
	"onChange",
	"onClick"
], Je = { key: 0 }, Ye = {
	key: 1,
	class: "em-filter-field"
}, Xe = [
	"aria-label",
	"type",
	"value"
], Ze = {
	key: 2,
	class: "em-filter-field"
}, Qe = ["aria-label", "value"], $e = { class: "list-filter-actions" }, et = ["disabled"], $ = /* @__PURE__ */ n({
	__name: "EmailColumnFilter",
	props: {
		label: {},
		value: {},
		active: { type: Boolean },
		type: {},
		endValue: {},
		emptyValue: {},
		options: {}
	},
	emits: ["change", "end"],
	setup(e, { emit: t }) {
		let n = e, o = t, c = E(!1);
		a(() => n.active, (e) => {
			e || (c.value = !1);
		});
		let l = x(() => n.value !== (n.emptyValue || "") || !!n.endValue), m = x(() => (n.options || []).filter((e) => e.count === void 0 || e.count > 0 || e.value === n.value)), _ = !1;
		function v(e) {
			_ = !1, o("change", e.target.value);
		}
		function b(e) {
			_ || o("change", e.target.value);
		}
		function C(e, t) {
			t.detail <= 0 || (o("change", e), c.value = !1);
		}
		function w() {
			o("change", n.emptyValue || ""), n.type === "range" && o("end", ""), c.value = !1;
		}
		return (t, n) => (r(), h(ee, {
			label: e.label,
			active: l.value,
			summary: [e.value, e.endValue].filter(Boolean).join(" 至 "),
			open: c.value,
			"onUpdate:open": n[7] ||= (e) => c.value = e
		}, {
			default: i(() => [
				e.options ? (r(), D("div", He, [O(S(e.label) + " ", 1), g("div", {
					class: "list-filter-options",
					role: "radiogroup",
					"aria-label": e.label
				}, [g("label", {
					class: "list-filter-option",
					"data-filter-value": e.emptyValue || ""
				}, [g("input", {
					type: "radio",
					name: `filter-${e.label}`,
					value: e.emptyValue || "",
					checked: !e.value || e.value === (e.emptyValue || ""),
					onChange: n[0] ||= (t) => o("change", e.emptyValue || ""),
					onClick: n[1] ||= (t) => C(e.emptyValue || "", t)
				}, null, 40, Ge), n[8] ||= g("span", null, "全部", -1)], 8, We), (r(!0), D(p, null, s(m.value, (t) => (r(), D("label", {
					key: t.value,
					class: "list-filter-option",
					"data-filter-value": t.value
				}, [
					g("input", {
						type: "radio",
						name: `filter-${e.label}`,
						value: t.value,
						checked: e.value === t.value,
						onChange: (e) => o("change", t.value),
						onClick: (e) => C(t.value, e)
					}, null, 40, qe),
					g("span", null, S(t.label), 1),
					t.count === void 0 ? d("", !0) : (r(), D("small", Je, S(t.count), 1))
				], 8, Ke))), 128))], 8, Ue)])) : (r(), D("label", Ye, [O(S(e.label) + " ", 1), g("input", {
					"aria-label": e.label,
					type: e.type === "date" || e.type === "range" ? "date" : "search",
					multiple: !1,
					value: e.value,
					onCompositionstart: n[2] ||= (e) => u(_) ? _.value = !0 : _ = !0,
					onCompositionend: v,
					onInput: b,
					onKeydown: n[3] ||= f(y((e) => c.value = !1, ["prevent"]), ["enter"])
				}, null, 40, Xe)])),
				e.type === "range" ? (r(), D("label", Ze, [n[9] ||= O("结束日期", -1), g("input", {
					type: "date",
					"aria-label": `${e.label}结束`,
					value: e.endValue,
					onInput: n[4] ||= (e) => o("end", e.target.value),
					onKeydown: n[5] ||= f(y((e) => c.value = !1, ["prevent"]), ["enter"])
				}, null, 40, Qe)])) : d("", !0),
				g("div", $e, [g("button", {
					type: "button",
					disabled: !l.value,
					onClick: w
				}, "清除此列", 8, et), g("button", {
					type: "button",
					class: "list-filter-primary",
					onClick: n[6] ||= (e) => c.value = !1
				}, "完成")])
			]),
			_: 1
		}, 8, [
			"label",
			"active",
			"summary",
			"open"
		]));
	}
}), tt = ["aria-busy"], nt = {
	key: 0,
	class: "ui-list-count"
}, rt = {
	key: 1,
	class: "ui-list-count",
	role: "status"
}, it = {
	key: 2,
	class: "em-bulk-actions",
	role: "group",
	"aria-label": "选中邮箱批量操作"
}, at = ["disabled"], ot = ["disabled"], st = ["disabled"], ct = ["disabled"], lt = ["disabled"], ut = ["disabled"], dt = {
	key: 0,
	class: "ui-list-feedback is-error",
	role: "alert"
}, ft = {
	key: 1,
	class: "ui-list-feedback is-error",
	role: "alert"
}, pt = { class: "ui-col-check" }, mt = [
	"checked",
	"indeterminate",
	"disabled"
], ht = { class: "ui-col-check" }, gt = [
	"aria-label",
	"checked",
	"onChange"
], _t = [
	"aria-label",
	"title",
	"onClick"
], vt = { class: "em-source" }, yt = { class: "ui-row-actions em-row-actions" }, bt = ["disabled", "onClick"], xt = ["disabled", "onClick"], St = ["disabled", "aria-label"], Ct = ["disabled", "onClick"], wt = /* @__PURE__ */ n({
	__name: "EmailInventory",
	props: {
		owner: {},
		active: { type: Boolean },
		butlerLabel: {}
	},
	emits: [
		"localImport",
		"butlerImport",
		"parent"
	],
	setup(e, { emit: t }) {
		let n = e, o = t, c = n.owner.state, u = E(), f = E(null);
		a(() => n.active, (e) => {
			e || (f.value = null);
		});
		let _ = !1;
		a([
			() => c.page,
			() => c.size,
			() => Object.values(c.filters)
		], () => {
			_ = !0;
		}), a(() => c.items, () => {
			_ && u.value && (u.value.scrollTop = 0, _ = !1);
		}, { flush: "post" });
		let C = U({
			defaults: [
				40,
				228,
				112,
				104,
				120,
				160,
				140,
				164,
				228
			],
			storageKey: "gpt_console_table_widths_outlook",
			totalStorageKey: "gpt_console_table_total_outlook",
			min: 28,
			max: 2e4
		}), T = x(() => c.items.filter((e) => c.selected.has(X(e))).length), k = x(() => Object.entries(c.filters).filter(([e, t]) => t && (e !== "source" || t !== "all")).map(([e, t]) => ({
			key: e,
			label: `${{
				q: "邮箱",
				source: "类型",
				status: "状态",
				used_date: "最近使用日期",
				usage: "使用情况"
			}[e]}：${e === "source" ? G[t] || t : e === "status" ? K[t] || t : e === "usage" && q[t] || t}`,
			removeLabel: `移除${e}筛选`
		}))), A = x(() => Object.entries(G).filter(([e]) => e !== "all").map(([e, t]) => ({
			value: e,
			label: t,
			count: c.facets.source ? c.facets.source.find((t) => t.value === e)?.count ?? 0 : void 0
		}))), j = x(() => [.../* @__PURE__ */ new Set([
			...Object.keys(K),
			...(c.facets.status || []).map((e) => e.value),
			c.filters.status
		])].filter(Boolean).map((e) => ({
			value: e,
			label: K[e] || e,
			count: c.facets.status ? c.facets.status.find((t) => t.value === e)?.count ?? 0 : void 0
		}))), M = [
			{
				value: "bound",
				label: q.bound
			},
			{
				value: "replaced",
				label: q.replaced
			},
			{
				value: "used_unbound",
				label: q.used_unbound
			},
			{
				value: "account_deleted",
				label: q.account_deleted
			},
			{
				value: "registered_unbound",
				label: q.registered_unbound
			}
		], N = (e) => c.parents.find((t) => t.source === e.source && String(t.parent_id) === String(e.id) && Number(t.child_count) > 0), P = (e) => e.service_sync_error || e.note || e.disabled_reason || "", F = {
			available: "恢复可用",
			disabled: "停用",
			failed: "标失败"
		};
		function I(e) {
			return {
				available: "success",
				used: "active",
				pending_sync: "warning",
				replaced: "warning",
				failed: "danger"
			}[e || ""] || "neutral";
		}
		function L(e) {
			return {
				available: "success",
				used_unbound: "active",
				bound: "active",
				pending_sync: "warning",
				replaced: "warning",
				failed: "danger"
			}[e || ""] || "neutral";
		}
		function ee(e) {
			let t = ue(e).text;
			return t.includes("缺少") ? "danger" : t.includes("已配置") ? "success" : "neutral";
		}
		function ce(e) {
			return e.registered_account_id == null || !["bound", "replaced"].includes(e.usage_state || "") ? "" : e.usage_state === "replaced" ? `旧址关联 · 账号 #${e.registered_account_id}` : `账号 #${e.registered_account_id}`;
		}
		function le(e) {
			return {
				outlook: "#377dff",
				generic_api: "#7c5cf0",
				cloudflare_domain: "#e08a1e",
				icloud_hide: "#0e9aa7",
				email_butler: "#1f9d75"
			}[e] || "#98a2b3";
		}
		function J(e) {
			return Object.entries(F).filter(([t]) => t !== e.status);
		}
		function Y(e, t) {
			f.value = null, n.owner.rowAction(e, t);
		}
		function Z(e) {
			n.owner.updateFilters({ [e]: e === "source" ? "all" : "" });
		}
		function Q(e) {
			return e.last_activity_at || e.used_at || e.updated_at || e.created_at;
		}
		function de(e) {
			return `${e.used_at ? "最近使用" : e.last_activity_at ? "最近更新" : "导入时间"}：${te(Q(e))}${e.synced_at ? `\n同步：${te(e.synced_at)}` : ""}`;
		}
		return (t, n) => (r(), D("section", {
			class: "ui-list em-list em-inventory",
			"aria-label": "邮箱池",
			"aria-busy": b(c).loading
		}, [
			l(re, {
				class: "em-toolbar",
				filtered: k.value.length > 0
			}, {
				actions: i(() => [
					k.value.length ? (r(), D("button", {
						key: 0,
						class: "ui-link",
						onClick: n[4] ||= (t) => e.owner.resetFilters()
					}, "清除筛选")) : d("", !0),
					g("button", {
						class: "ui-button",
						disabled: b(c).busy || !b(c).items.length,
						onClick: n[5] ||= (t) => e.owner.copyPage()
					}, "复制当前页", 8, lt),
					g("button", {
						class: "ui-button",
						"data-butler-opener": "",
						onClick: n[6] ||= (e) => o("butlerImport")
					}, S(e.butlerLabel), 1),
					g("button", {
						class: "ui-button ui-button--primary",
						onClick: n[7] ||= (e) => o("localImport")
					}, "导入邮箱"),
					g("button", {
						class: "ui-link",
						onClick: n[8] ||= (...e) => b(C).resetColumns && b(C).resetColumns(...e)
					}, "恢复列宽"),
					g("button", {
						class: "ui-button ui-refresh-button",
						disabled: b(c).loading,
						onClick: n[9] ||= (t) => e.owner.refresh()
					}, S(b(c).loading ? "刷新中…" : "刷新"), 9, ut)
				]),
				default: i(() => [
					b(c).selected.size ? (r(), D("span", nt, "已选 " + S(b(c).selected.size) + " 个邮箱", 1)) : d("", !0),
					b(c).pendingCommandId ? (r(), D("span", rt, "正在执行批量命令（命令 " + S(b(c).pendingCommandId) + "）", 1)) : d("", !0),
					b(c).selected.size ? (r(), D("div", it, [
						g("button", {
							class: "ui-button",
							disabled: b(c).busy,
							onClick: n[0] ||= (t) => e.owner.bulkStatus("available")
						}, "标记未使用", 8, at),
						g("button", {
							class: "ui-button",
							disabled: b(c).busy,
							onClick: n[1] ||= (t) => e.owner.bulkStatus("disabled")
						}, "停用选中", 8, ot),
						g("button", {
							class: "ui-button",
							disabled: b(c).busy,
							onClick: n[2] ||= (t) => e.owner.bulkStatus("failed")
						}, "标失败", 8, st),
						g("button", {
							class: "ui-button ui-button--danger",
							disabled: b(c).busy,
							onClick: n[3] ||= (t) => e.owner.bulkDelete()
						}, "删除选中", 8, ct)
					])) : d("", !0),
					l(z, {
						items: k.value,
						onRemove: Z
					}, null, 8, ["items"])
				]),
				_: 1
			}, 8, ["filtered"]),
			b(c).error ? (r(), D("div", dt, [O(S(b(c).error) + " ", 1), g("button", {
				class: "ui-link",
				onClick: n[10] ||= (t) => e.owner.refresh()
			}, "重试")])) : d("", !0),
			b(c).summaryError ? (r(), D("div", ft, [O(S(b(c).summaryError) + " ", 1), g("button", {
				class: "ui-link",
				onClick: n[11] ||= (t) => e.owner.refreshDerivationSummary()
			}, "重试")])) : d("", !0),
			g("div", {
				ref_key: "tableViewport",
				ref: u,
				class: "ui-table-scroll em-table-wrap",
				role: "region",
				tabindex: "0",
				"aria-label": "邮箱列表，可滚动",
				onScroll: n[37] ||= (e) => f.value = null
			}, [g("table", {
				class: "ui-table ui-table--sticky-end em-table",
				style: w({ "--ui-table-width": `${b(C).total.value}px` })
			}, [
				g("colgroup", null, [(r(!0), D(p, null, s(b(C).widths.value, (e, t) => (r(), D("col", {
					key: t,
					style: w({ width: `${e}px` })
				}, null, 4))), 128))]),
				g("thead", null, [g("tr", null, [
					g("th", pt, [g("input", {
						type: "checkbox",
						"aria-label": "全选当前页邮箱资源",
						checked: !!b(c).items.length && T.value === b(c).items.length,
						indeterminate: T.value > 0 && T.value < b(c).items.length,
						disabled: !b(c).items.length,
						onChange: n[12] ||= (t) => e.owner.togglePage(t.target.checked)
					}, null, 40, mt), l(W, {
						label: "选择",
						onStart: n[13] ||= (e) => b(C).resize(0, e),
						onNudge: n[14] ||= (e) => b(C).resizeWithKeyboard(0, e)
					})]),
					g("th", null, [l($, {
						label: "邮箱",
						value: b(c).filters.q,
						active: e.active,
						onChange: n[15] ||= (t) => e.owner.updateFilters({ q: t })
					}, null, 8, ["value", "active"]), l(W, {
						label: "邮箱",
						onStart: n[16] ||= (e) => b(C).resize(1, e),
						onNudge: n[17] ||= (e) => b(C).resizeWithKeyboard(1, e)
					})]),
					g("th", null, [l($, {
						label: "类型",
						value: b(c).filters.source,
						"empty-value": "all",
						options: A.value,
						active: e.active,
						onChange: n[18] ||= (t) => e.owner.updateFilters({ source: t })
					}, null, 8, [
						"value",
						"options",
						"active"
					]), l(W, {
						label: "类型",
						onStart: n[19] ||= (e) => b(C).resize(2, e),
						onNudge: n[20] ||= (e) => b(C).resizeWithKeyboard(2, e)
					})]),
					g("th", null, [l($, {
						label: "状态",
						value: b(c).filters.status,
						options: j.value,
						active: e.active,
						onChange: n[21] ||= (t) => e.owner.updateFilters({ status: t })
					}, null, 8, [
						"value",
						"options",
						"active"
					]), l(W, {
						label: "状态",
						onStart: n[22] ||= (e) => b(C).resize(3, e),
						onNudge: n[23] ||= (e) => b(C).resizeWithKeyboard(3, e)
					})]),
					g("th", null, [l($, {
						label: "使用情况",
						value: b(c).filters.usage,
						options: M,
						active: e.active,
						onChange: n[24] ||= (t) => e.owner.updateFilters({ usage: t })
					}, null, 8, ["value", "active"]), l(W, {
						label: "使用情况",
						onStart: n[25] ||= (e) => b(C).resize(4, e),
						onNudge: n[26] ||= (e) => b(C).resizeWithKeyboard(4, e)
					})]),
					g("th", null, [n[38] ||= O("凭证配置", -1), l(W, {
						label: "凭证配置",
						onStart: n[27] ||= (e) => b(C).resize(5, e),
						onNudge: n[28] ||= (e) => b(C).resizeWithKeyboard(5, e)
					})]),
					g("th", null, [l($, {
						label: "最近活动",
						type: "date",
						value: b(c).filters.used_date,
						active: e.active,
						onChange: n[29] ||= (t) => e.owner.updateFilters({ used_date: t })
					}, null, 8, ["value", "active"]), l(W, {
						label: "最近活动",
						onStart: n[30] ||= (e) => b(C).resize(6, e),
						onNudge: n[31] ||= (e) => b(C).resizeWithKeyboard(6, e)
					})]),
					g("th", null, [n[39] ||= O("备注 / 原因", -1), l(W, {
						label: "备注 / 原因",
						onStart: n[32] ||= (e) => b(C).resize(7, e),
						onNudge: n[33] ||= (e) => b(C).resizeWithKeyboard(7, e)
					})]),
					g("th", null, [n[40] ||= O("操作", -1), l(W, {
						label: "操作",
						onStart: n[34] ||= (e) => b(C).resize(8, e),
						onNudge: n[35] ||= (e) => b(C).resizeWithKeyboard(8, e)
					})])
				])]),
				g("tbody", null, [(r(!0), D(p, null, s(b(c).items, (t) => (r(), D("tr", {
					key: b(X)(t),
					class: m({ "is-selected": b(c).selected.has(b(X)(t)) })
				}, [
					g("td", ht, [g("input", {
						type: "checkbox",
						"aria-label": `选择邮箱 ${t.email}`,
						checked: b(c).selected.has(b(X)(t)),
						onChange: (n) => e.owner.toggle(t, n.target.checked)
					}, null, 40, gt)]),
					g("td", null, [N(t) ? (r(), D("button", {
						key: 0,
						class: "em-cell-button",
						"aria-label": `查看 ${t.email} 的历史子地址`,
						title: [
							t.email,
							t.remote_label,
							`历史子地址 ${N(t)?.child_count} 个`
						].filter(Boolean).join(" · "),
						onClick: (e) => o("parent", t)
					}, [l(R, {
						text: t.email,
						secondary: `查看历史 · ${N(t)?.child_count} 个`
					}, null, 8, ["text", "secondary"])], 8, _t)) : (r(), h(R, {
						key: 1,
						text: t.email,
						secondary: t.remote_label || void 0
					}, null, 8, ["text", "secondary"]))]),
					g("td", null, [l(R, { text: b(G)[t.source] || t.source }, {
						default: i(() => [g("span", vt, [g("i", {
							style: w({ background: le(t.source) }),
							"aria-hidden": "true"
						}, null, 4), O(S(b(G)[t.source] || t.source), 1)])]),
						_: 2
					}, 1032, ["text"])]),
					g("td", null, [l(R, { text: b(K)[t.status || ""] || t.status || "状态记录缺失" }, {
						default: i(() => [g("span", { class: m(["em-tone", `is-${I(t.status)}`]) }, [n[41] ||= g("i", { "aria-hidden": "true" }, null, -1), O(S(b(K)[t.status || ""] || t.status || "状态记录缺失"), 1)], 2)]),
						_: 2
					}, 1032, ["text"])]),
					g("td", null, [t.usage_detail ? (r(), h(B, {
						key: 0,
						"data-email-usage-detail": t.usage_state,
						label: b(q)[t.usage_state || t.status || ""] || t.usage_state || t.status || "状态记录缺失",
						secondary: ce(t),
						title: t.usage_detail,
						tone: L(t.usage_state || t.status)
					}, {
						details: i(() => [O(S(t.usage_detail), 1)]),
						_: 2
					}, 1032, [
						"data-email-usage-detail",
						"label",
						"secondary",
						"title",
						"tone"
					])) : (r(), h(R, {
						key: 1,
						text: b(q)[t.usage_state || t.status || ""] || t.usage_state || t.status || "状态记录缺失",
						secondary: ce(t)
					}, {
						default: i(() => [g("span", { class: m(["em-tone", `is-${L(t.usage_state || t.status)}`]) }, [n[42] ||= g("i", { "aria-hidden": "true" }, null, -1), O(S(b(q)[t.usage_state || t.status || ""] || t.usage_state || t.status || "状态记录缺失"), 1)], 2)]),
						_: 2
					}, 1032, ["text", "secondary"]))]),
					g("td", null, [l(B, {
						label: b(ue)(t).text,
						title: b(ue)(t).detail,
						tone: ee(t)
					}, {
						details: i(() => [O(S(b(ue)(t).detail), 1)]),
						_: 2
					}, 1032, [
						"label",
						"title",
						"tone"
					])]),
					g("td", null, [l(B, v({ ref_for: !0 }, {
						label: b(H)(Q(t)).text,
						secondary: b(H)(Q(t)).secondary
					}, { title: de(t) }), {
						details: i(() => [O(S(de(t)), 1)]),
						_: 2
					}, 1040, ["title"])]),
					g("td", null, [P(t) ? (r(), h(B, {
						key: 0,
						"data-email-note": "",
						label: b(fe)(t),
						title: P(t),
						tone: t.service_sync_error ? "danger" : "neutral"
					}, {
						details: i(() => [O(S(P(t)), 1)]),
						_: 2
					}, 1032, [
						"label",
						"title",
						"tone"
					])) : (r(), h(R, {
						key: 1,
						text: "—"
					}))]),
					g("td", null, [g("div", yt, [
						g("button", {
							class: "ui-link",
							disabled: b(c).busy,
							onClick: (n) => e.owner.copyRow(t)
						}, "复制素材", 8, bt),
						g("button", {
							class: "ui-link ui-link--danger",
							disabled: b(c).busy,
							onClick: (n) => e.owner.rowAction(t, "delete")
						}, "删除", 8, xt),
						["replaced", "pending_sync"].includes(t.status || "") ? d("", !0) : (r(), h(b(ie), {
							key: 0,
							open: f.value === b(X)(t),
							modal: !1,
							"onUpdate:open": (e) => f.value = e ? b(X)(t) : null
						}, {
							default: i(() => [l(b(se), { "as-child": "" }, {
								default: i(() => [g("button", {
									type: "button",
									class: "ui-link",
									disabled: b(c).busy,
									"aria-label": `更多邮箱操作 ${t.email}`
								}, "更多", 8, St)]),
								_: 2
							}, 1024), l(b(ae), null, {
								default: i(() => [l(b(oe), {
									class: "em-row-menu",
									"aria-label": `${t.email} 的更多操作`,
									side: "bottom",
									align: "end",
									"side-offset": 6,
									"collision-padding": 10,
									"hide-when-detached": "",
									onOpenAutoFocus: n[36] ||= y(() => {}, ["prevent"])
								}, {
									default: i(() => [(r(!0), D(p, null, s(J(t), ([e, n]) => (r(), D("button", {
										key: e,
										type: "button",
										class: m({ "is-danger": e === "failed" }),
										disabled: b(c).busy,
										onClick: (n) => Y(t, e)
									}, S(n), 11, Ct))), 128))]),
									_: 2
								}, 1032, ["aria-label"])]),
								_: 2
							}, 1024)]),
							_: 2
						}, 1032, ["open", "onUpdate:open"]))
					])])
				], 2))), 128)), b(c).items.length ? d("", !0) : (r(), h(ne, {
					key: 0,
					colspan: 9,
					loading: b(c).loading,
					error: b(c).error ? " " : "",
					"loading-title": "正在加载邮箱资源…",
					"error-title": "邮箱资源加载失败",
					title: "暂无邮箱资源",
					text: "调整筛选条件或导入新的邮箱资源。"
				}, null, 8, ["loading", "error"]))])
			], 4)], 544),
			l(V, {
				compact: "",
				page: b(c).page,
				size: b(c).size,
				total: b(c).total,
				busy: b(c).loading,
				"page-sizes": [
					10,
					20,
					30,
					50,
					100
				],
				label: "邮箱资源分页",
				"onUpdate:page": e.owner.setPage,
				"onUpdate:size": e.owner.setSize
			}, null, 8, [
				"page",
				"size",
				"total",
				"busy",
				"onUpdate:page",
				"onUpdate:size"
			])
		], 8, tt));
	}
}), Tt = {
	class: "ui-table-scroll",
	tabindex: "0",
	"aria-label": "历史子邮箱列表，可横向滚动"
}, Et = { class: "ui-col-check" }, Dt = [
	"aria-label",
	"checked",
	"onChange"
], Ot = { class: "em-source" }, kt = /* @__PURE__ */ n({
	__name: "EmailHistoryTable",
	props: {
		items: {},
		selected: {},
		columnWidths: {},
		tableWidth: {},
		loading: { type: Boolean },
		error: {}
	},
	emits: ["toggle"],
	setup(e, { emit: t }) {
		let n = t;
		function a(e) {
			return {
				available: "success",
				reserved: "active",
				used: "active",
				replaced: "warning",
				retired: "neutral",
				disabled: "neutral"
			}[e || ""] || "neutral";
		}
		function o(e) {
			return {
				outlook: "#377dff",
				generic_api: "#7c5cf0",
				cloudflare_domain: "#e08a1e",
				icloud_hide: "#0e9aa7",
				email_butler: "#1f9d75"
			}[e] || "#98a2b3";
		}
		return (t, u) => (r(), D("div", Tt, [g("table", {
			class: "ui-table em-table",
			style: w({ "--ui-table-width": `${e.tableWidth}px` })
		}, [
			g("colgroup", null, [(r(!0), D(p, null, s(e.columnWidths, (e, t) => (r(), D("col", {
				key: t,
				style: w({ width: `${e}px` })
			}, null, 4))), 128))]),
			g("thead", null, [g("tr", null, [c(t.$slots, "header")])]),
			g("tbody", null, [(r(!0), D(p, null, s(e.items, (t) => (r(), D("tr", {
				key: String(t.id),
				class: m({ "is-selected": e.selected.has(String(t.id)) })
			}, [
				g("td", Et, [g("input", {
					type: "checkbox",
					"aria-label": `选择历史子邮箱 ${t.email}`,
					checked: e.selected.has(String(t.id)),
					onChange: (e) => n("toggle", t, e.target.checked)
				}, null, 40, Dt)]),
				g("td", null, [l(R, { text: t.email }, null, 8, ["text"])]),
				g("td", null, [l(R, {
					text: t.parent_email || "—",
					secondary: `母资源 #${t.parent_id || "—"}`
				}, null, 8, ["text", "secondary"])]),
				g("td", null, [l(R, { text: b(G)[t.source] || t.source }, {
					default: i(() => [g("span", Ot, [g("i", {
						style: w({ background: o(t.source) }),
						"aria-hidden": "true"
					}, null, 4), O(" " + S(b(G)[t.source] || t.source), 1)])]),
					_: 2
				}, 1032, ["text"])]),
				g("td", null, [l(R, { text: b(J)[t.state || ""] || t.state || "状态记录缺失" }, {
					default: i(() => [g("span", { class: m(["em-tone", `is-${a(t.state)}`]) }, [u[0] ||= g("i", { "aria-hidden": "true" }, null, -1), O(" " + S(b(J)[t.state || ""] || t.state || "状态记录缺失"), 1)], 2)]),
					_: 2
				}, 1032, ["text"])]),
				g("td", null, [l(R, { text: b(de)(t) }, null, 8, ["text"])]),
				g("td", null, [l(R, v({ ref_for: !0 }, b(H)(t.created_at)), null, 16)])
			], 2))), 128)), e.items.length ? d("", !0) : (r(), h(ne, {
				key: 0,
				colspan: 7,
				loading: e.loading,
				error: e.error ? " " : "",
				"loading-title": "正在读取历史子邮箱…",
				"error-title": "子邮箱历史加载失败",
				title: "当前筛选下没有历史子地址",
				text: "请从 Email Butler 等来源手动准备邮箱，再导入本地库存。"
			}, null, 8, ["loading", "error"]))])
		], 4)]));
	}
}), At = ["aria-busy"], jt = { class: "ui-list-count" }, Mt = ["disabled"], Nt = {
	key: 0,
	class: "ui-list-feedback is-error",
	role: "alert"
}, Pt = { class: "ui-col-check" }, Ft = [
	"checked",
	"indeterminate",
	"disabled"
], It = /* @__PURE__ */ n({
	__name: "EmailHistory",
	props: {
		owner: {},
		active: { type: Boolean }
	},
	setup(e) {
		let t = e, n = t.owner.state, a = U({
			defaults: [
				40,
				248,
				224,
				112,
				120,
				172,
				140
			],
			storageKey: "gpt_console_table_widths_derivations",
			totalStorageKey: "gpt_console_table_total_derivations",
			min: 28,
			max: 2e4
		}), o = x(() => n.items.filter((e) => n.selected.has(String(e.id))).length), s = [{
			value: "icloud_hide",
			label: "iCloud 隐藏邮箱"
		}, {
			value: "outlook",
			label: "Outlook"
		}], c = Object.entries(J).map(([e, t]) => ({
			value: e,
			label: t
		})), u = x(() => Object.entries(n.filters).filter(([e, t]) => t && (e !== "source" || t !== "all")).map(([e, t]) => ({
			key: e,
			label: `${{
				source: "来源",
				parent_id: "母邮箱",
				q: "子邮箱",
				parent_q: "母邮箱搜索",
				state: "状态",
				related_q: "关联账号/任务",
				created_from: "生成开始",
				created_to: "生成结束"
			}[e]}：${e === "source" ? G[t] || t : e === "state" ? J[t] || t : e === "parent_id" ? n.parentEmail || `#${t}` : t}`,
			removeLabel: `移除${e}筛选`
		})));
		function f(e) {
			e === "parent_id" ? t.owner.clearParent() : t.owner.updateFilters({ [e]: e === "source" ? "all" : "" });
		}
		return (t, p) => (r(), D("section", {
			class: "ui-list em-list",
			"aria-label": "历史子邮箱",
			"aria-busy": b(n).loading
		}, [
			p[27] ||= g("p", { class: "ui-list-note" }, "子邮箱由你手动准备并导入本地库存；此处可查看、筛选和复制已有记录，Turb 不会自动生成。", -1),
			l(re, {
				"data-email-count-row": "",
				filtered: u.value.length > 0
			}, {
				actions: i(() => [
					u.value.length ? (r(), D("button", {
						key: 0,
						class: "ui-link",
						onClick: p[0] ||= (t) => e.owner.resetFilters()
					}, "清除筛选")) : d("", !0),
					g("button", {
						class: "ui-button",
						disabled: !b(n).items.length && !b(n).selected.size,
						onClick: p[1] ||= (t) => e.owner.copy()
					}, S(b(n).selected.size ? "复制选中" : "复制当前页"), 9, Mt),
					g("button", {
						class: "ui-link",
						onClick: p[2] ||= (...e) => b(a).resetColumns && b(a).resetColumns(...e)
					}, "恢复列宽")
				]),
				default: i(() => [
					g("span", jt, [O(S(b(n).total) + " 条历史记录", 1), g("small", null, "当前页 " + S(b(n).items.length) + " 条" + S(b(n).selected.size ? ` · 已选 ${b(n).selected.size}` : ""), 1)]),
					p[26] ||= g("span", { class: "ui-badge" }, "只读", -1),
					l(z, {
						items: u.value,
						onRemove: f
					}, null, 8, ["items"])
				]),
				_: 1
			}, 8, ["filtered"]),
			b(n).error ? (r(), D("div", Nt, [O(S(b(n).error) + " ", 1), g("button", {
				class: "ui-link",
				onClick: p[3] ||= (t) => e.owner.refresh()
			}, "重试")])) : d("", !0),
			l(kt, {
				items: b(n).items,
				selected: b(n).selected,
				"column-widths": b(a).widths.value,
				"table-width": b(a).total.value,
				loading: b(n).loading,
				error: b(n).error,
				onToggle: e.owner.toggle
			}, {
				header: i(() => [
					g("th", Pt, [g("input", {
						type: "checkbox",
						"aria-label": "全选当前页子邮箱",
						checked: !!b(n).items.length && o.value === b(n).items.length,
						indeterminate: o.value > 0 && o.value < b(n).items.length,
						disabled: !b(n).items.length,
						onChange: p[4] ||= (t) => e.owner.togglePage(t.target.checked)
					}, null, 40, Ft), l(W, {
						label: "选择",
						onStart: p[5] ||= (e) => b(a).resize(0, e),
						onNudge: p[6] ||= (e) => b(a).resizeWithKeyboard(0, e)
					})]),
					g("th", null, [l($, {
						label: "子邮箱",
						value: b(n).filters.q,
						active: e.active,
						onChange: p[7] ||= (t) => e.owner.updateFilters({ q: t })
					}, null, 8, ["value", "active"]), l(W, {
						label: "子邮箱",
						onStart: p[8] ||= (e) => b(a).resize(1, e),
						onNudge: p[9] ||= (e) => b(a).resizeWithKeyboard(1, e)
					})]),
					g("th", null, [l($, {
						label: "母邮箱",
						value: b(n).filters.parent_q,
						active: e.active,
						onChange: p[10] ||= (t) => e.owner.updateFilters({ parent_q: t })
					}, null, 8, ["value", "active"]), l(W, {
						label: "母邮箱",
						onStart: p[11] ||= (e) => b(a).resize(2, e),
						onNudge: p[12] ||= (e) => b(a).resizeWithKeyboard(2, e)
					})]),
					g("th", null, [l($, {
						label: "来源",
						value: b(n).filters.source,
						"empty-value": "all",
						options: s,
						active: e.active,
						onChange: p[13] ||= (t) => e.owner.updateFilters({ source: t })
					}, null, 8, ["value", "active"]), l(W, {
						label: "来源",
						onStart: p[14] ||= (e) => b(a).resize(3, e),
						onNudge: p[15] ||= (e) => b(a).resizeWithKeyboard(3, e)
					})]),
					g("th", null, [l($, {
						label: "状态",
						value: b(n).filters.state,
						options: b(c),
						active: e.active,
						onChange: p[16] ||= (t) => e.owner.updateFilters({ state: t })
					}, null, 8, [
						"value",
						"options",
						"active"
					]), l(W, {
						label: "状态",
						onStart: p[17] ||= (e) => b(a).resize(4, e),
						onNudge: p[18] ||= (e) => b(a).resizeWithKeyboard(4, e)
					})]),
					g("th", null, [l($, {
						label: "关联账号 / 任务",
						value: b(n).filters.related_q,
						active: e.active,
						onChange: p[19] ||= (t) => e.owner.updateFilters({ related_q: t })
					}, null, 8, ["value", "active"]), l(W, {
						label: "关联账号 / 任务",
						onStart: p[20] ||= (e) => b(a).resize(5, e),
						onNudge: p[21] ||= (e) => b(a).resizeWithKeyboard(5, e)
					})]),
					g("th", null, [l($, {
						label: "生成时间",
						type: "range",
						value: b(n).filters.created_from,
						"end-value": b(n).filters.created_to,
						active: e.active,
						onChange: p[22] ||= (t) => e.owner.updateFilters({ created_from: t }),
						onEnd: p[23] ||= (t) => e.owner.updateFilters({ created_to: t })
					}, null, 8, [
						"value",
						"end-value",
						"active"
					]), l(W, {
						label: "生成时间",
						onStart: p[24] ||= (e) => b(a).resize(6, e),
						onNudge: p[25] ||= (e) => b(a).resizeWithKeyboard(6, e)
					})])
				]),
				_: 1
			}, 8, [
				"items",
				"selected",
				"column-widths",
				"table-width",
				"loading",
				"error",
				"onToggle"
			]),
			l(V, {
				page: b(n).page,
				size: b(n).size,
				total: b(n).total,
				busy: b(n).loading,
				"page-sizes": [
					20,
					50,
					100
				],
				label: "历史子邮箱分页",
				"onUpdate:page": e.owner.setPage,
				"onUpdate:size": e.owner.setSize
			}, null, 8, [
				"page",
				"size",
				"total",
				"busy",
				"onUpdate:page",
				"onUpdate:size"
			])
		], 8, At));
	}
}), Lt = ["aria-busy"], Rt = { class: "em-dialog-head" }, zt = { class: "em-dialog-body" }, Bt = {
	key: 0,
	class: "em-error",
	role: "alert"
}, Vt = { class: "em-field" }, Ht = ["value", "disabled"], Ut = ["value"], Wt = { class: "em-field" }, Gt = [
	"value",
	"placeholder",
	"disabled"
], Kt = { class: "em-help" }, qt = {
	key: 1,
	class: "em-field"
}, Jt = ["value", "disabled"], Yt = {
	key: 2,
	class: "em-preview",
	"aria-label": "导入前检查"
}, Xt = { class: "em-stats" }, Zt = { key: 0 }, Qt = { key: 1 }, $t = { class: "em-dialog-foot" }, en = ["disabled"], tn = ["disabled"], nn = /* @__PURE__ */ n({
	__name: "EmailLocalImport",
	props: {
		owner: {},
		active: { type: Boolean }
	},
	setup(e) {
		let t = e, n = t.owner.state, i = E();
		return ce(i, () => n.open, () => t.active), (t, a) => (r(), D("dialog", {
			ref_key: "dialog",
			ref: i,
			class: "em-dialog",
			"data-email-local-import": "",
			"aria-labelledby": "emailLocalImportTitle",
			"aria-busy": b(n).busy || b(n).loading,
			onCancel: a[7] ||= y((t) => e.owner.close(), ["prevent"]),
			onClick: a[8] ||= (t) => t.target === i.value && e.owner.close()
		}, [
			g("div", Rt, [a[9] ||= g("div", null, [g("h3", { id: "emailLocalImportTitle" }, "导入邮箱资源"), g("p", null, "手动补充本地库存；Outlook 和通用 API 保留原格式，Butler 类型每行粘贴一个完整 iCloud HME 地址。")], -1), g("button", {
				class: "em-button",
				"aria-label": "关闭邮箱导入",
				onClick: a[0] ||= (t) => e.owner.close()
			}, "关闭")]),
			g("div", zt, [
				b(n).error ? (r(), D("p", Bt, S(b(n).error), 1)) : d("", !0),
				g("label", Vt, [a[10] ||= O("导入类型", -1), g("select", {
					"aria-label": "导入类型",
					value: b(n).source,
					disabled: b(n).busy,
					onChange: a[1] ||= (t) => e.owner.update({ source: t.target.value })
				}, [(r(!0), D(p, null, s(b(_e), (e, t) => (r(), D("option", {
					key: t,
					value: t
				}, S(e.label), 9, Ut))), 128))], 40, Ht)]),
				a[16] ||= g("p", { class: "em-help" }, "注册任务只领取本地可用库存；Butler 导入会交接原地址，不自动生成邮箱。", -1),
				g("label", Wt, [a[11] ||= O("邮箱资源", -1), g("textarea", {
					"aria-label": "邮箱资源",
					value: b(n).text,
					placeholder: b(_e)[b(n).source].placeholder,
					disabled: b(n).busy,
					onInput: a[2] ||= (t) => e.owner.update({ text: t.target.value })
				}, null, 40, Gt)]),
				g("p", Kt, S(b(_e)[b(n).source].hint), 1),
				b(n).source === "generic_api" ? (r(), D("label", qt, [
					a[12] ||= O("批次有效期（可选）", -1),
					g("input", {
						"aria-label": "批次有效期",
						type: "text",
						value: b(n).expiresAt,
						disabled: b(n).busy,
						placeholder: "2026-12-01T12:00:00+08:00",
						onInput: a[3] ||= (t) => e.owner.update({ expiresAt: t.target.value })
					}, null, 40, Jt),
					a[13] ||= g("small", null, "只补充未在第三字段填写有效期的通用 API 邮箱；留空保留旧两段格式，不会推算有效期。", -1)
				])) : d("", !0),
				b(n).preview ? (r(), D("section", Yt, [
					a[15] ||= g("strong", null, "导入前检查", -1),
					g("div", Xt, [(r(!0), D(p, null, s([
						["输入行数", b(n).preview.total_lines],
						["可解析", b(n).preview.valid],
						["可新增", b(n).preview.new],
						["已存在", b(n).preview.existing],
						["输入重复", b(n).preview.duplicate_in_input],
						["无效行", b(n).preview.invalid]
					], (e) => (r(), D("div", { key: String(e[0]) }, [g("strong", null, S(e[1] || 0), 1), g("span", null, S(e[0]), 1)]))), 128))]),
					b(n).preview.extra_fields ? (r(), D("p", Zt, "检测到 " + S(b(n).preview.extra_fields) + " 个多余字段，导入时会忽略。", 1)) : d("", !0),
					b(n).preview.invalid_rows?.length ? (r(), D("details", Qt, [a[14] ||= g("summary", null, "无效行详情", -1), (r(!0), D(p, null, s(b(n).preview.invalid_rows, (e) => (r(), D("p", { key: e.line }, "第 " + S(e.line) + " 行：" + S(e.reason), 1))), 128))])) : d("", !0)
				])) : d("", !0)
			]),
			g("div", $t, [
				g("button", {
					class: "em-button",
					onClick: a[4] ||= (t) => e.owner.close()
				}, "取消"),
				g("button", {
					class: "em-button",
					disabled: b(n).loading || b(n).busy,
					onClick: a[5] ||= (t) => e.owner.preview()
				}, S(b(n).loading ? "解析中…" : "解析预览"), 9, en),
				g("button", {
					class: "em-button em-primary",
					"data-local-submit": "",
					disabled: b(n).busy || b(n).loading || !b(n).text.trim() || !!b(n).preview && !b(n).preview.new,
					onClick: a[6] ||= (t) => e.owner.submit()
				}, S(b(n).busy ? "正在导入…" : "导入到邮箱池"), 9, tn)
			])
		], 40, Lt));
	}
}), rn = ["aria-busy"], an = { class: "em-dialog-head" }, on = { id: "emailButlerImportDescription" }, sn = { class: "em-dialog-body" }, cn = {
	key: 0,
	class: "em-dialog-fields"
}, ln = { class: "em-field" }, un = ["value", "disabled"], dn = ["value"], fn = { class: "em-field" }, pn = ["value", "disabled"], mn = {
	key: 1,
	class: "em-error",
	role: "alert"
}, hn = {
	key: 2,
	role: "status",
	"aria-live": "polite"
}, gn = {
	key: 3,
	class: "em-preview",
	"aria-label": "Butler 导入结果"
}, _n = ["max", "value"], vn = { class: "em-stats" }, yn = {
	role: "status",
	"aria-live": "polite"
}, bn = { class: "em-help em-preserve-lines" }, xn = { key: 1 }, Sn = { key: 2 }, Cn = { key: 3 }, wn = { class: "em-dialog-foot" }, Tn = ["disabled"], En = ["disabled"], Dn = ["disabled"], On = ["disabled"], kn = /* @__PURE__ */ n({
	__name: "EmailButlerImport",
	props: {
		owner: {},
		active: { type: Boolean }
	},
	setup(e) {
		let t = e, n = t.owner.state, a = E();
		ce(a, () => n.open, () => t.active);
		let o = x(() => Number(n.batch?.imported || 0) + Number(n.batch?.skipped || 0) + Number(n.batch?.failed || 0) + Number(n.batch?.unknown || 0)), c = x(() => t.active && !!n.request && !n.open && ![
			"completed",
			"succeeded",
			"done",
			"cancelled"
		].includes(n.batch?.status || ""));
		return (t, u) => (r(), D(p, null, [c.value ? (r(), D("button", {
			key: 0,
			class: "em-recovery em-button",
			"aria-label": "查看 Butler 导入进度",
			onClick: u[0] ||= (t) => e.owner.open()
		}, S(b(n).batch ? `Butler 导入${e.owner.isRunning.value ? "中" : "结果"} · 已导入 ${b(n).batch.imported || 0} / ${b(n).batch.total || 0} · 查看进度` : "Butler 导入请求响应缺失 · 查看进度"), 1)) : d("", !0), g("dialog", {
			ref_key: "dialog",
			ref: a,
			class: "em-dialog",
			"data-email-butler-import": "",
			"aria-labelledby": "emailButlerImportTitle",
			"aria-describedby": "emailButlerImportDescription",
			"aria-busy": b(n).busy || b(n).polling,
			onCancel: u[10] ||= y((t) => e.owner.close(), ["prevent"]),
			onClick: u[11] ||= (t) => t.target === a.value && e.owner.close()
		}, [
			g("div", an, [g("div", null, [u[12] ||= g("h3", { id: "emailButlerImportTitle" }, "从 Butler 导入邮箱", -1), g("p", on, S(b(n).request ? "导入进度会自动保存，可随时关闭窗口。" : "从 Butler 分配长期租用的邮箱，加入本地库存后使用。"), 1)]), g("button", {
				class: "em-button",
				"aria-label": "关闭 Butler 导入窗口",
				onClick: u[1] ||= (t) => e.owner.close()
			}, "关闭")]),
			g("div", sn, [
				b(n).request ? d("", !0) : (r(), D("div", cn, [
					g("label", ln, [u[13] ||= O("邮箱类型", -1), g("select", {
						"aria-label": "Butler 邮箱类型",
						value: b(n).filters.provider,
						disabled: b(n).storageError || b(n).busy,
						onChange: u[2] ||= (t) => e.owner.changeFilters({ provider: t.target.value })
					}, [(r(!0), D(p, null, s(b(n).providers, (e) => (r(), D("option", {
						key: e.value,
						value: e.value
					}, S(e.label), 9, dn))), 128))], 40, un)]),
					g("label", fn, [u[14] ||= O("导入数量", -1), g("input", {
						"aria-label": "Butler 导入数量",
						type: "number",
						min: "1",
						step: "1",
						inputmode: "numeric",
						value: b(n).filters.count,
						disabled: b(n).storageError || b(n).busy,
						onInput: u[3] ||= (t) => e.owner.changeFilters({ count: Number(t.target.value) })
					}, null, 40, pn)]),
					u[15] ||= g("p", { class: "em-help" }, "不足时按预览可用数量导入，确认后由 Butler 分配完整地址。", -1)
				])),
				b(n).error ? (r(), D("p", mn, S(b(n).error), 1)) : d("", !0),
				b(n).request ? d("", !0) : (r(), D("p", hn, S(b(n).previewing ? "正在查询当前可用数量…" : e.owner.availability.value), 1)),
				b(n).request ? (r(), D("section", gn, [
					g("h4", null, S(e.owner.batchTitle.value), 1),
					b(n).batch ? (r(), D(p, { key: 0 }, [
						g("progress", {
							max: Math.max(Number(b(n).batch.total || 0), 1),
							value: Math.min(o.value, Number(b(n).batch.total || 0)),
							"aria-label": "邮箱导入进度"
						}, null, 8, _n),
						g("div", vn, [(r(!0), D(p, null, s([
							["已导入", b(n).batch.imported],
							["待处理", b(n).batch.pending],
							["租用中", b(n).batch.submitting],
							["已跳过", b(n).batch.skipped],
							["失败", Number(b(n).batch.failed || 0) + Number(b(n).batch.unknown || 0)]
						], (e) => (r(), D("div", { key: String(e[0]) }, [g("strong", null, S(e[1] || 0), 1), g("span", null, S(e[0]), 1)]))), 128))]),
						g("p", yn, "已处理 " + S(o.value) + " / " + S(b(n).batch.total || 0) + " 个，本次请求 " + S(b(n).batch.requested || 0) + " 个。", 1)
					], 64)) : d("", !0),
					l(B, {
						label: b(Q)(e.owner.batchTitle.value),
						title: e.owner.batchDetails.value,
						tone: b(n).batch?.status === "cancelled" ? "neutral" : b(n).batch?.failed ? "warning" : "active"
					}, {
						details: i(() => [O(S(e.owner.batchDetails.value), 1)]),
						_: 1
					}, 8, [
						"label",
						"title",
						"tone"
					]),
					g("p", bn, S(b(n).batch?.status === "cancelled" ? "已停止后续导入，原结果与租约保留。" : e.owner.isRunning.value || b(n).resumePending ? "可以关闭窗口，导入会在后台继续。" : b(n).batch?.can_retry ? "可继续原批次处理剩余邮箱，已导入的邮箱会保留。" : "已保存原导入记录。"), 1),
					b(n).request.filters ? (r(), D("small", xn, "来源：" + S(b(ye).find((e) => e.value === b(n).request?.filters?.provider)?.label || b(n).request.filters.provider) + " · 原请求数量 " + S(b(n).request.filters.count), 1)) : d("", !0),
					b(n).batch ? (r(), D("small", Sn, "批次：" + S(b(n).batch.batch_id), 1)) : d("", !0),
					b(n).request ? (r(), D("small", Cn, "原请求：" + S(b(n).request.request_id), 1)) : d("", !0)
				])) : d("", !0)
			]),
			g("div", wn, [
				g("button", {
					class: "em-button",
					onClick: u[4] ||= (t) => e.owner.close()
				}, S(e.owner.isRunning.value || b(n).resumePending ? "关闭，后台继续" : "关闭"), 1),
				e.owner.canCancel.value ? (r(), D("button", {
					key: 0,
					class: "em-button em-danger",
					disabled: b(n).busy,
					onClick: u[5] ||= (t) => e.owner.cancel()
				}, S(b(n).busy ? "正在终止…" : "终止批次"), 9, Tn)) : d("", !0),
				e.owner.canReset.value ? (r(), D("button", {
					key: 1,
					class: "em-button",
					disabled: b(n).busy || b(n).polling,
					onClick: u[6] ||= (t) => e.owner.reset()
				}, "新建导入", 8, En)) : d("", !0),
				b(n).request ? e.owner.canRetry.value ? (r(), D("button", {
					key: 3,
					class: "em-button em-primary",
					onClick: u[9] ||= (t) => e.owner.retry()
				}, S(b(n).batch ? "继续原批次" : "重试原请求"), 1)) : d("", !0) : (r(), D(p, { key: 2 }, [g("button", {
					class: "em-button",
					disabled: b(n).busy || b(n).previewing || b(n).storageError,
					onClick: u[7] ||= (t) => e.owner.preview()
				}, "刷新可用数量", 8, Dn), g("button", {
					class: "em-button em-primary",
					disabled: b(n).busy || b(n).previewing || b(n).storageError || !b(n).preview?.selected,
					onClick: u[8] ||= (t) => e.owner.apply()
				}, S(b(n).preview?.selected ? `开始导入 ${b(n).preview.selected} 个` : "开始导入"), 9, On)], 64))
			])
		], 40, rn)], 64));
	}
}), An = { class: "em-page" }, jn = /* @__PURE__ */ n({
	__name: "EmailPageShell",
	props: {
		api: {},
		deps: {},
		initialView: {},
		initialVisible: { type: Boolean }
	},
	setup(t, { expose: n }) {
		let i = t, a = E(i.initialView || "overview"), s = E(i.initialVisible || !1), c = E(!document.hidden), u = e({
			sources: [],
			expanded: !1,
			loading: !1,
			error: ""
		}), d = pe(u, async (e, t) => {
			let n = await i.api.overview(e);
			t() && (u.sources = n.email?.supply?.sources || n.email?.sources || []);
		}), f = me(i.api, i.deps), p = ge(i.api, i.deps), m = {
			...i.deps,
			async onInventoryChanged() {
				f.refresh(), p.refresh(), d.refresh(), await i.deps.onInventoryChanged();
			}
		}, h = ve(i.api, m), g = De(i.api, m, { storage: {
			getItem: (e) => localStorage.getItem(e),
			setItem: (e, t) => localStorage.setItem(e, t),
			removeItem: (e) => localStorage.removeItem(e)
		} }), v = x(() => g.state.request ? g.isRunning.value ? `Butler 导入中 · ${g.state.batch?.imported || 0}/${g.state.batch?.total || 0}` : "查看 Butler 导入" : "从 Butler 导入");
		function y() {
			let e = s.value && c.value;
			d.setActive(e && a.value === "overview"), f.setActive(e && a.value === "list"), p.setActive(e && a.value === "derivations"), h.setActive(e), g.setActive(e);
		}
		function S() {
			h.close(), g.close();
		}
		function C(e) {
			[
				"overview",
				"list",
				"derivations"
			].includes(e) && a.value !== e && (a.value = e, S(), y());
		}
		function w(e) {
			s.value !== e && (s.value = e, e || S(), y());
		}
		function O(e) {
			e.id && (p.scopeParent({
				source: e.source,
				id: e.id,
				email: e.email
			}), i.deps.onNavigate("derivations"));
		}
		function k(e) {
			f.updateFilters({ source: e }), i.deps.onNavigate("list");
		}
		async function A(e) {
			h.open(e || ([
				"outlook",
				"generic_api",
				"email_butler"
			].includes(f.state.filters.source) ? f.state.filters.source : "outlook"));
		}
		async function j() {
			await g.open();
		}
		function M() {
			c.value = !document.hidden, y();
		}
		return document.addEventListener("visibilitychange", M), y(), _(() => {
			document.removeEventListener("visibilitychange", M), d.dispose(), f.dispose(), p.dispose(), h.dispose(), g.dispose();
		}), n({
			setView: C,
			setVisible: w,
			refreshOverview: d.refresh,
			refreshInventory: f.refresh,
			refreshHistory: p.refresh,
			refreshDerivationSummary: f.refreshDerivationSummary,
			openImport: A,
			openButlerImport: j,
			closeDialogs: S
		}), (e, t) => (r(), D("div", An, [
			o(l(Ve, {
				sources: u.sources,
				expanded: u.expanded,
				loading: u.loading,
				error: u.error,
				"butler-label": v.value,
				onRefresh: t[0] ||= (e) => b(d).refresh(),
				onExpand: t[1] ||= (e) => u.expanded = !u.expanded,
				onSource: k,
				onLocalImport: t[2] ||= (e) => A("email_butler"),
				onButlerImport: j
			}, null, 8, [
				"sources",
				"expanded",
				"loading",
				"error",
				"butler-label"
			]), [[T, a.value === "overview"]]),
			o(l(wt, {
				owner: b(f),
				active: s.value && c.value && a.value === "list",
				"butler-label": v.value,
				onLocalImport: t[3] ||= (e) => A(),
				onButlerImport: j,
				onParent: O
			}, null, 8, [
				"owner",
				"active",
				"butler-label"
			]), [[T, a.value === "list"]]),
			o(l(It, {
				owner: b(p),
				active: s.value && c.value && a.value === "derivations"
			}, null, 8, ["owner", "active"]), [[T, a.value === "derivations"]]),
			l(nn, {
				owner: b(h),
				active: s.value && c.value
			}, null, 8, ["owner", "active"]),
			l(kn, {
				owner: b(g),
				active: s.value && c.value
			}, null, 8, ["owner", "active"])
		]));
	}
});
// src/api/email.ts
function Mn(e = (e, t) => A(e, t, e.startsWith("/api/bulk-mutations/") || e === "/api/outlook/status-bulk" || e === "/api/outlook/delete-bulk" ? I : le)) {
	let t = (t, n) => e(t, { signal: n }), n = (t, n, r) => e(t, {
		method: "POST",
		headers: { "Content-Type": "application/json" },
		body: JSON.stringify(n),
		...r ? { signal: r } : {}
	});
	return {
		overview: (e) => t("/api/dashboard", e),
		inventory: (e, n) => {
			let { size: r, ...i } = e;
			return t(`/api/outlook?${new URLSearchParams({
				paged: "1",
				page: String(i.page),
				page_size: String(r),
				source: i.source,
				q: i.q,
				status: i.status,
				used_date: i.used_date,
				usage: String(i.usage || "")
			})}`, n);
		},
		derivationSummary: (e) => t("/api/email-derivation/summary?source=all", e),
		history: (e, n) => {
			let { size: r, page: i, ...a } = e, o = new URLSearchParams({
				page: String(i),
				page_size: String(r)
			});
			for (let [e, t] of Object.entries(a)) t && o.set(e, t);
			return t(`/api/email-derivation/allocations?${o}`, n);
		},
		secret: (e, n) => t(`/api/outlook/secret?${new URLSearchParams({
			...e,
			field: "copy_line"
		})}`, n),
		secrets: (e, t) => n("/api/outlook/secret-bulk", {
			items: e,
			field: "copy_line"
		}, t),
		status: (e) => n("/api/outlook/status", e),
		bulkStatus: async (t, n) => F(await P(e, "/api/outlook/status-bulk", t, n), "email", "update"),
		delete: (e) => n("/api/outlook/delete", e),
		bulkDelete: async (t, n) => F(await P(e, "/api/outlook/delete-bulk", t, n), "email", "delete"),
		localPreview: (e, t) => n("/api/outlook/import-preview", e, t),
		localImport: (e) => n("/api/outlook/import", e),
		options: (e) => t("/api/email-butler/import-options", e),
		butlerPreview: (e, t) => n("/api/email-butler/import-preview", e, t),
		createBatch: (e) => n("/api/email-butler/imports", e),
		batch: (e, n) => t(`/api/email-butler/imports/${encodeURIComponent(e)}`, n),
		retryBatch: (e, t) => n(`/api/email-butler/imports/${encodeURIComponent(e)}/retry`, t),
		cancelBatch: (t) => e(`/api/email-butler/imports/${encodeURIComponent(t)}/cancel`, { method: "POST" })
	};
}
// src/email.ts
function Nn(e, t) {
	let n = C(jn, {
		api: Mn(),
		deps: t,
		initialView: t.view || "overview",
		initialVisible: t.visible || !1
	}), r = n.mount(e);
	return {
		setView: r.setView,
		setVisible: r.setVisible,
		refreshOverview: r.refreshOverview,
		refreshInventory: r.refreshInventory,
		refreshHistory: r.refreshHistory,
		refreshDerivationSummary: r.refreshDerivationSummary,
		openImport: r.openImport,
		openButlerImport: r.openButlerImport,
		closeDialogs: r.closeDialogs,
		destroy: () => n.unmount()
	};
}
export { Nn as mountEmail };
