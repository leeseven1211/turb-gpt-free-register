import { $ as e, C as t, F as n, G as r, H as i, L as a, S as o, Z as s, _ as c, c as l, d as u, dt as d, g as f, h as p, j as m, k as h, l as g, lt as _, m as v, mt as y, n as b, pt as x, tt as S, v as C, x as w } from "./_plugin-vue_export-helper-DEroNXrJ.js";
import { n as T, t as E } from "./pagination-Zv8HJD-5.js";
import { n as D, r as O, t as k } from "./client-B5R_MNgP.js";
import { a as A, i as j, r as ee, t as M } from "./bulkMutations-3wwPI3-H.js";
import { n as N, r as P, t as F } from "./ListFilterSummary-DYPOWdLS.js";
import { t as I } from "./ListResult-V97G8jWC.js";
import { t as L } from "./ListPagination-JnIXFJcm.js";
import { n as R, t as z } from "./time-DOD6oyhP.js";
import { n as te, t as B } from "./ColumnResizer-a0P1Gypo.js";
import { t as ne } from "./TableState-0Tih13KL.js";
import { t as re } from "./ListToolbar-BhIFtclu.js";
import { i as V, n as ie, r as ae, t as oe } from "./PopoverTrigger-CyZVnFyy.js";
import { t as H } from "./useNativeDialog-DfoB6vAx.js";
import { r as se } from "./taskIds-BlchWwUp.js";
// src/features/email/presentation.ts
var U = {
	all: "全部邮箱池",
	outlook: "Outlook",
	generic_api: "通用 API",
	cloudflare_domain: "域名邮箱",
	icloud_hide: "iCloud 隐藏邮箱",
	email_butler: "Butler 本地邮箱"
}, W = {
	available: "可用",
	used: "已用",
	pending_sync: "导入处理中",
	tombstone: "本地已删除",
	replaced: "换绑后邮箱",
	failed: "失败",
	disabled: "已停用"
}, G = {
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
}, K = (e) => ({
	source: e.source,
	email: e.email
}), q = (e) => `${e.source}|${e.email}`, J = (e) => e instanceof Error ? e.message : String(e);
function ce(e, t = 10) {
	let n = Array.from(e);
	return n.length > t ? n.slice(0, t - 1).join("") + "…" : e;
}
function Y(e) {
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
function le(e) {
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
function ue(e, t) {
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
			o() && !D(t) && (e.error = J(t));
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
		}
	};
}
// src/features/email/useEmailInventory.ts
function de(t, n) {
	let r = e({
		items: [],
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
		busy: !1,
		pendingCommandId: ""
	}), i, a = ue(r, async (e, n) => {
		for (let i = 0; i < 2; i++) {
			let a = await t.inventory({
				page: r.page,
				size: r.size,
				...r.filters
			}, e);
			if (!n()) return;
			r.total = Math.max(0, Number(a.total) || 0);
			let o = T(r.total, r.size);
			if (r.page > o) {
				if (r.page = o, !i) continue;
				throw Error("列表范围已变化，请刷新后重试");
			}
			r.items = a.items || [], r.facets = a.facets || {};
			break;
		}
	});
	function o(e) {
		let t = Object.keys(e).filter((t) => e[t] !== r.filters[t]);
		t.length && (Object.assign(r.filters, e), r.page = 1, t.some((e) => e !== "q") && r.selected.clear(), a.schedule(t.every((e) => e === "q") ? 250 : 0));
	}
	function s(e, t) {
		t ? r.selected.set(q(e), K(e)) : r.selected.delete(q(e));
	}
	function c(e) {
		for (let t of r.items) s(t, e);
	}
	async function l() {
		try {
			await n.onInventoryChanged();
		} catch (e) {
			n.notify(`显示刷新失败：${J(e)}`, { tone: "warning" });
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
				e instanceof M ? n.notify(e.message, { tone: "warning" }) : n.notify(`操作失败：${J(e)}`, { tone: "error" });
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
		let e = Array.from(r.selected.values(), K), i = r.filters.source;
		e.length && !r.busy && await u(async () => {
			if (!await n.confirm(`确定从本地邮箱池移除选中的 ${e.length} 个邮箱吗？\n\n仅本地移除，不抹历史；存在本地址账号或换绑账号时会跳过；已用、未知或有成功历史的地址保留租约；母子地址分别判断，保留必要收码资料。`)) return;
			let a = await t.bulkDelete({
				items: e,
				source: i
			}, d);
			r.pendingCommandId = "";
			let o = Array.isArray(a.deleted) ? a.deleted : [], s = new Set(e.map(q)), c = new Set(o.map(q).filter((e) => s.has(e)));
			for (let e of c) r.selected.delete(e);
			c.size && (r.items = r.items.filter((e) => !c.has(q(e))), r.total = Math.max(0, r.total - c.size));
			let u = a.lease_retained_count ?? o.filter((e) => e.sync?.lease_retained).length;
			f(`已删除 ${a.deleted_count ?? c.size} 个`, a.skipped, u), await l();
		});
	}
	async function m(e) {
		let i = Array.from(r.selected.values(), K), a = r.filters.source;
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
			for (let e of c) i.some((t) => q(t) === q(e)) && r.selected.delete(q(e));
			f(`已更新 ${s.updated_count ?? c.length} 个`, s.skipped), await l();
		});
	}
	async function h(e, i) {
		let a = K(e);
		await u(async () => {
			if (i === "delete") {
				if (!await n.confirm(`确定从本地邮箱池移除 ${a.email}？\n\n仅本地移除，不抹历史；存在本地址账号或换绑账号时会跳过；已用、未知或有成功历史的地址保留租约；母子地址分别判断，保留必要收码资料。`)) return;
				let e = await t.delete(a);
				e.deleted ? (r.selected.delete(q(a)), r.items = r.items.filter((e) => q(e) !== q(a)), r.total = Math.max(0, r.total - 1), n.notify(e.sync?.message || "本地已移除，保留使用历史", { tone: "success" }), await l()) : n.notify(e.reason ? `未能移除：${e.reason}` : "邮箱未能移除", { tone: "warning" });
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
		let r = K(e);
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
		let e = r.items.map(K);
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
			Number.isSafeInteger(e) && (r.page = E(e, r.total, r.size), a.schedule());
		},
		setSize(e) {
			!Number.isSafeInteger(e) || e < 1 || e > 500 || (r.size = e, r.page = 1, a.schedule());
		}
	};
}
// src/features/email/useLocalImport.ts
var X = {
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
function Z(t, n) {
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
			return d === o && !D(e) && (r.error = J(e)), null;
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
					details: J(e)
				});
			}
		} catch (e) {
			let t = e instanceof k && e.status >= 400 && e.status < 500;
			n.notify(t ? "导入被拒绝" : "导入结果未确认", {
				tone: "error",
				details: `${J(e)}。${t ? "已保留原素材。" : "已保留原素材，请先核对库存。系统不会自动重复提交。"}`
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
			r.open = !0, X[e] && r.source !== e && d({ source: e });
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
var Q = [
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
], fe = {
	source_unavailable: "来源不可用",
	active_same_service: "OpenAI 已租用",
	other_service_exclusive: "其他服务占用",
	history_blocked: "历史占用限制",
	cooldown: "冷却中"
}, pe = {
	global_capacity: "等待全局业务空位",
	type_capacity: "等待邮箱导入空位",
	batch_capacity: "等待当前导入批次空位",
	fairness_turn: "等待其他类型或批次轮转",
	scheduler_store_unavailable: "等待数据库恢复后继续准入",
	concurrency_policy_migration_required: "等待保存部署并发策略",
	concurrency_policy_invalid: "等待修正并发策略",
	concurrency_policy_missing: "等待补齐邮箱导入并发策略"
}, me = {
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
}, he = "turb.butler-import.v1", ge = (e) => [
	"completed",
	"succeeded",
	"done"
].includes(e || ""), _e = (e) => [
	"pending",
	"queued",
	"running",
	"processing"
].includes(e || ""), ve = (e) => JSON.stringify([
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
function ye(t, n, r) {
	let i = e({
		open: !1,
		filters: {
			provider: "icloud_hme",
			count: 10
		},
		providers: [...Q],
		preview: null,
		request: null,
		batch: null,
		busy: !1,
		polling: !1,
		previewing: !1,
		error: "",
		storageError: !1,
		resumePending: null
	}), a = !1, o = !1, s = 0, c = 0, l, u, d, f, p, m = null, h = -1, g = 0, _ = null, y = r.now || Date.now, b = () => a && !document.hidden && !o;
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
	function x() {
		i.request && r.storage.setItem(he, JSON.stringify({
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
	let w = v(() => _e(i.batch?.status)), T = v(() => i.batch?.status === "cancelled" || !!i.batch && !i.batch.can_retry && !Number(i.batch.unknown || i.batch.internal_unknown_count || 0) && [
		"completed",
		"succeeded",
		"done",
		"partial",
		"partial_success",
		"failed",
		"rejected"
	].includes(i.batch.status)), E = v(() => !!i.request && !i.busy && !i.polling && i.batch?.status !== "cancelled" && !w.value && !i.resumePending && (!i.batch || i.batch.can_retry === !0)), O = v(() => !!i.batch && i.batch.can_cancel !== !1 && i.batch.status !== "cancelled" && !ge(i.batch.status)), A = v(() => {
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
	}), j = v(() => {
		let e = i.batch;
		if (!e) return "可以关闭窗口，已保存原请求；重新打开后可恢复结果。";
		let t = [e.status === "cancelled" ? "已停止后续导入。已导入邮箱、原租约和失败记录均保留；已发出的请求仍会保存结果。" : w.value || i.resumePending ? "可以关闭窗口，导入会在后台继续；刷新页面也能恢复。" : e.can_retry ? "可继续原批次处理剩余邮箱，已导入的邮箱会保留。" : "已导入的邮箱已加入本地库存，可以关闭窗口或新建导入。"];
		for (let n of e.blocked_by || []) t.push(pe[n] || `等待准入（${n}）`);
		e.error_code && t.push(`${me[e.error_code] || "批次异常"}（${e.error_code}）`);
		for (let [n, r] of Object.entries(e.error_counts || {})) t.push(`${me[n] || "处理异常"}（${n}）：${r} 个`);
		return e.internal_unknown_count && t.push(`原请求仍有 ${e.internal_unknown_count} 个待核实回执，保留原批次恢复；内部状态：${e.internal_status || "未记录"}。`), t.join("\n");
	}), ee = v(() => {
		let e = i.preview;
		if (!e) return "";
		let t = Object.entries(fe).filter(([t]) => Number.isSafeInteger(e.availability_buckets?.[t]) && Number(e.availability_buckets?.[t]) > 0).map(([t, n]) => `${n} ${e.availability_buckets[t]} 个`);
		return `当前可用 ${Number(e.available || 0)} 个 · 本次可导入 ${Number(e.selected || 0)} 个。${t.length ? `${Number.isSafeInteger(e.resource_total) ? `当前查询范围 ${e.resource_total} 个` : "当前查询范围"}：${t.join(" · ")}。` : ""}Butler“未租用”不等于可用于 OpenAI。查询不占用库存；确认后由 Butler 分配地址，导入时再核对本地占用。`;
	});
	function M() {
		clearTimeout(p), b() && i.batch && i.batch.status !== "cancelled" && (w.value || i.resumePending) && (p = setTimeout(() => void B(), 2e3));
	}
	function N() {
		let e = Number(i.batch?.imported || 0);
		!e || e === h || _ || w.value && h >= 0 && y() - g < 15e3 || (_ = Promise.resolve().then(() => n.onInventoryChanged()).then(() => {
			h = e;
		}, (e) => {
			i.error = `邮箱已导入，但显示未完全刷新：${J(e)}`;
		}).finally(() => {
			_ = null, g = y(), !w.value && Number(i.batch?.imported || 0) !== e && N();
		}));
	}
	function P(e) {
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
		i.resumePending && (_e(n.status) || ve(n) !== i.resumePending) && (i.resumePending = null), i.batch = n, n.status === "cancelled" && (i.resumePending = null, c++, u?.abort(), i.polling = !1, clearTimeout(p));
		try {
			x();
		} catch {
			i.error = "原请求已保存，批次编号暂未写入浏览器；重开后将恢复原请求。";
		}
		N();
	}
	async function F() {
		if (!b() || !i.open || i.request || i.busy) return;
		let e = { ...i.filters };
		if (S(), i.error = "", !Q.some((t) => t.value === e.provider)) {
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
			if (n !== s || !b() || !i.open || JSON.stringify(e) !== JSON.stringify(i.filters)) return;
			if (!r.preview_token) throw Error("可用数量查询未返回有效结果，请刷新数量");
			i.preview = {
				...r,
				filters: e
			}, r.selected || (i.error = "当前没有可用于 OpenAI 的邮箱，请在 Butler 按目标服务核对来源状态、历史占用和冷却限制后刷新数量。");
		} catch (e) {
			n === s && !D(e) && (i.error = `查询可用数量失败：${J(e)}`);
		} finally {
			n === s && (i.previewing = !1);
		}
	}
	function I(e) {
		i.request || (Object.assign(i.filters, e), S(), i.error = "", b() && i.open && (f = setTimeout(() => void F(), 400)));
	}
	async function L() {
		if (i.open = !0, i.storageError) return;
		if (i.batch) {
			await B();
			return;
		}
		if (i.request) {
			i.error = "上次导入未收到响应，请重试原请求恢复结果。";
			return;
		}
		if (!b()) return;
		d = new AbortController();
		let e = s;
		try {
			let n = await t.options(d.signal);
			if (e !== s || !b() || !i.open) return;
			n.providers?.length && (i.providers = n.providers);
		} catch (t) {
			e === s && !D(t) && (i.error = `读取导入选项失败：${J(t)}`);
		}
		e === s && await F();
	}
	function R() {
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
			n && (i.resumePending = ve(n)), P(r);
		} catch (e) {
			if (!i.batch && e instanceof k && [
				"import_preview_not_found",
				"import_preview_expired",
				"import_preview_empty",
				"import_snapshot_conflict"
			].includes(e.code)) try {
				r.storage.removeItem(he), i.request = null, S(), i.error = `导入尚未开始：${J(e)}。请重新预览。`;
			} catch {
				i.error = "导入尚未开始，但原记录暂未清除；请恢复浏览器存储后重试原请求。";
			}
			else i.error = `导入请求失败：${J(e)}。请${i.batch ? "继续原批次" : "重试原请求"}恢复，已保留原编号。`;
		} finally {
			i.busy = !1, M();
		}
	}
	async function te() {
		if (!(i.busy || i.request || !i.preview || i.preview.selected < 1)) {
			if (JSON.stringify(i.filters) !== JSON.stringify(i.preview.filters)) S(), i.error = "筛选已变化，请刷新可用数量。";
			else {
				try {
					if (i.storageError) throw Error("storage");
					i.request = {
						request_id: (r.uuid || (() => crypto.randomUUID()))(),
						preview_token: i.preview.preview_token,
						filters: { ...i.filters }
					}, x();
				} catch {
					i.request = null, i.error = "无法保存导入请求，请启用浏览器本地存储后重试。";
					return;
				}
				await z();
			}
		}
	}
	async function B() {
		if (m) return m;
		if (!b() || !i.batch || i.busy) return;
		clearTimeout(p);
		let e = ++c, n = i.batch.batch_id;
		u = new AbortController(), i.polling = !0;
		let r = (async () => {
			try {
				let r = await t.batch(n, u.signal);
				if (e !== c || !b() || i.batch?.batch_id !== n) return;
				i.error = "", P(r);
			} catch (t) {
				e === c && !D(t) && (i.error = `暂时无法读取原批次：${J(t)}。请重开此窗口恢复查看。`);
			} finally {
				e === c && (i.polling = !1, m = null, M());
			}
		})();
		m = r, await r;
	}
	async function ne() {
		if (i.busy || !O.value || !i.batch) return;
		let e = i.batch.batch_id;
		i.busy = !0, i.error = "";
		try {
			let n = await t.cancelBatch(e);
			if (P(n), n.batch.status !== "cancelled" && !ge(n.batch.status)) throw Error("服务端未返回终止回执");
			c++, u?.abort(), m = null, i.polling = !1;
		} catch (e) {
			i.error = `终止请求失败：${J(e)}。已保留原批次，请重试终止或查看原批次状态。`;
		} finally {
			i.busy = !1, M();
		}
	}
	async function re() {
		if (!(!T.value || i.busy || i.polling)) {
			try {
				r.storage.removeItem(he);
			} catch {
				i.error = "无法清除上次导入记录，请恢复浏览器存储后重试。";
				return;
			}
			C(), i.request = null, i.batch = null, i.resumePending = null, i.error = "", h = -1, g = 0, await F();
		}
	}
	function V(e) {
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
	return window.addEventListener("storage", V), {
		state: i,
		isRunning: w,
		canReset: T,
		canRetry: E,
		canCancel: O,
		batchTitle: A,
		batchDetails: j,
		availability: ee,
		open: L,
		close: R,
		preview: F,
		changeFilters: I,
		apply: te,
		retry: z,
		poll: B,
		cancel: ne,
		reset: re,
		setActive(e) {
			o || e === a || (a = e, e ? i.batch ? B() : i.open && !i.request && L() : C());
		},
		dispose() {
			o = !0, C(), window.removeEventListener("storage", V);
		}
	};
}
// src/features/email/EmailColumnFilter.vue?vue&type=script&setup=true&lang.ts
var be = {
	key: 0,
	class: "em-filter-field"
}, xe = ["aria-label"], Se = ["data-filter-value"], Ce = [
	"name",
	"value",
	"checked"
], we = ["data-filter-value"], Te = [
	"name",
	"value",
	"checked",
	"onChange",
	"onClick"
], Ee = { key: 0 }, De = {
	key: 1,
	class: "em-filter-field"
}, Oe = [
	"aria-label",
	"type",
	"value"
], ke = { class: "list-filter-actions" }, Ae = ["disabled"], $ = /* @__PURE__ */ t({
	__name: "EmailColumnFilter",
	props: {
		label: {},
		value: {},
		active: { type: Boolean },
		type: {},
		emptyValue: {},
		options: {}
	},
	emits: ["change"],
	setup(e, { emit: t }) {
		let o = e, d = t, m = S(!1);
		i(() => o.active, (e) => {
			e || (m.value = !1);
		});
		let h = v(() => o.value !== (o.emptyValue || "")), _ = v(() => (o.options || []).filter((e) => e.count === void 0 || e.count > 0 || e.value === o.value)), b = !1;
		function x(e) {
			b = !1, d("change", e.target.value);
		}
		function T(e) {
			b || d("change", e.target.value);
		}
		function E(e, t) {
			t.detail <= 0 || (d("change", e), m.value = !1);
		}
		function D() {
			d("change", o.emptyValue || ""), m.value = !1;
		}
		return (t, i) => (n(), f(P, {
			label: e.label,
			active: h.value,
			summary: e.value,
			open: m.value,
			"onUpdate:open": i[5] ||= (e) => m.value = e
		}, {
			default: r(() => [e.options ? (n(), C("div", be, [w(y(e.label) + " ", 1), p("div", {
				class: "list-filter-options",
				role: "radiogroup",
				"aria-label": e.label
			}, [p("label", {
				class: "list-filter-option",
				"data-filter-value": e.emptyValue || ""
			}, [p("input", {
				type: "radio",
				name: `filter-${e.label}`,
				value: e.emptyValue || "",
				checked: !e.value || e.value === (e.emptyValue || ""),
				onChange: i[0] ||= (t) => d("change", e.emptyValue || ""),
				onClick: i[1] ||= (t) => E(e.emptyValue || "", t)
			}, null, 40, Ce), i[6] ||= p("span", null, "全部", -1)], 8, Se), (n(!0), C(u, null, a(_.value, (t) => (n(), C("label", {
				key: t.value,
				class: "list-filter-option",
				"data-filter-value": t.value
			}, [
				p("input", {
					type: "radio",
					name: `filter-${e.label}`,
					value: t.value,
					checked: e.value === t.value,
					onChange: (e) => d("change", t.value),
					onClick: (e) => E(t.value, e)
				}, null, 40, Te),
				p("span", null, y(t.label), 1),
				t.count === void 0 ? c("", !0) : (n(), C("small", Ee, y(t.count), 1))
			], 8, we))), 128))], 8, xe)])) : (n(), C("label", De, [w(y(e.label) + " ", 1), p("input", {
				"aria-label": e.label,
				type: e.type === "date" ? "date" : "search",
				multiple: !1,
				value: e.value,
				onCompositionstart: i[2] ||= (e) => s(b) ? b.value = !0 : b = !0,
				onCompositionend: x,
				onInput: T,
				onKeydown: i[3] ||= l(g((e) => m.value = !1, ["prevent"]), ["enter"])
			}, null, 40, Oe)])), p("div", ke, [p("button", {
				type: "button",
				disabled: !h.value,
				onClick: D
			}, "清除此列", 8, Ae), p("button", {
				type: "button",
				class: "list-filter-primary",
				onClick: i[4] ||= (e) => m.value = !1
			}, "完成")])]),
			_: 1
		}, 8, [
			"label",
			"active",
			"summary",
			"open"
		]));
	}
}), je = ["aria-busy"], Me = {
	key: 0,
	class: "ui-list-count"
}, Ne = {
	key: 1,
	class: "ui-list-count",
	role: "status"
}, Pe = {
	key: 2,
	class: "em-bulk-actions",
	role: "group",
	"aria-label": "选中邮箱批量操作"
}, Fe = ["disabled"], Ie = ["disabled"], Le = ["disabled"], Re = ["disabled"], ze = ["disabled"], Be = ["disabled"], Ve = {
	key: 0,
	class: "ui-list-feedback is-error",
	role: "alert"
}, He = { class: "ui-col-check" }, Ue = [
	"checked",
	"indeterminate",
	"disabled"
], We = { class: "ui-col-check" }, Ge = [
	"aria-label",
	"checked",
	"onChange"
], Ke = { class: "em-source" }, qe = { class: "ui-row-actions em-row-actions" }, Je = ["disabled", "onClick"], Ye = ["disabled", "onClick"], Xe = ["disabled", "aria-label"], Ze = ["disabled", "onClick"], Qe = /* @__PURE__ */ t({
	__name: "EmailInventory",
	props: {
		owner: {},
		active: { type: Boolean },
		butlerLabel: {}
	},
	emits: ["localImport", "butlerImport"],
	setup(e, { emit: t }) {
		let s = e, l = t, m = s.owner.state, b = S(), T = S(null);
		i(() => s.active, (e) => {
			e || (T.value = null);
		});
		let E = !1;
		i([
			() => m.page,
			() => m.size,
			() => Object.values(m.filters)
		], () => {
			E = !0;
		}), i(() => m.items, () => {
			E && b.value && (b.value.scrollTop = 0, E = !1);
		}, { flush: "post" });
		let D = te({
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
		}), O = v(() => m.items.filter((e) => m.selected.has(q(e))).length), k = v(() => Object.entries(m.filters).filter(([e, t]) => t && (e !== "source" || t !== "all")).map(([e, t]) => ({
			key: e,
			label: `${{
				q: "邮箱",
				source: "类型",
				status: "状态",
				used_date: "最近使用日期",
				usage: "使用情况"
			}[e]}：${e === "source" ? U[t] || t : e === "status" ? W[t] || t : e === "usage" && G[t] || t}`,
			removeLabel: `移除${e}筛选`
		}))), A = v(() => Object.entries(U).filter(([e]) => e !== "all").map(([e, t]) => ({
			value: e,
			label: t,
			count: m.facets.source ? m.facets.source.find((t) => t.value === e)?.count ?? 0 : void 0
		}))), j = v(() => [.../* @__PURE__ */ new Set([
			...Object.keys(W),
			...(m.facets.status || []).map((e) => e.value),
			m.filters.status
		])].filter(Boolean).map((e) => ({
			value: e,
			label: W[e] || e,
			count: m.facets.status ? m.facets.status.find((t) => t.value === e)?.count ?? 0 : void 0
		}))), ee = [
			{
				value: "bound",
				label: G.bound
			},
			{
				value: "replaced",
				label: G.replaced
			},
			{
				value: "used_unbound",
				label: G.used_unbound
			},
			{
				value: "account_deleted",
				label: G.account_deleted
			},
			{
				value: "registered_unbound",
				label: G.registered_unbound
			}
		], M = (e) => e.service_sync_error || e.note || e.disabled_reason || "", P = {
			available: "恢复可用",
			disabled: "停用",
			failed: "标失败"
		};
		function H(e) {
			return {
				available: "success",
				used: "active",
				pending_sync: "warning",
				replaced: "warning",
				failed: "danger"
			}[e || ""] || "neutral";
		}
		function se(e) {
			return {
				available: "success",
				used_unbound: "active",
				bound: "active",
				pending_sync: "warning",
				replaced: "warning",
				failed: "danger"
			}[e || ""] || "neutral";
		}
		function K(e) {
			let t = Y(e).text;
			return t.includes("缺少") ? "danger" : t.includes("已配置") ? "success" : "neutral";
		}
		function J(e) {
			return e.registered_account_id == null || !["bound", "replaced"].includes(e.usage_state || "") ? "" : e.usage_state === "replaced" ? `旧址关联 · 账号 #${e.registered_account_id}` : `账号 #${e.registered_account_id}`;
		}
		function ce(e) {
			return {
				outlook: "#377dff",
				generic_api: "#7c5cf0",
				cloudflare_domain: "#e08a1e",
				icloud_hide: "#0e9aa7",
				email_butler: "#1f9d75"
			}[e] || "#98a2b3";
		}
		function ue(e) {
			return Object.entries(P).filter(([t]) => t !== e.status);
		}
		function de(e, t) {
			T.value = null, s.owner.rowAction(e, t);
		}
		function X(e) {
			s.owner.updateFilters({ [e]: e === "source" ? "all" : "" });
		}
		function Z(e) {
			return e.last_activity_at || e.used_at || e.updated_at || e.created_at;
		}
		function Q(e) {
			return `${e.used_at ? "最近使用" : e.last_activity_at ? "最近更新" : "导入时间"}：${R(Z(e))}${e.synced_at ? `\n同步：${R(e.synced_at)}` : ""}`;
		}
		return (t, i) => (n(), C("section", {
			class: "ui-list em-list em-inventory",
			"aria-label": "邮箱池",
			"aria-busy": _(m).loading
		}, [
			o(re, {
				class: "em-toolbar",
				filtered: k.value.length > 0
			}, {
				actions: r(() => [
					k.value.length ? (n(), C("button", {
						key: 0,
						class: "ui-link",
						onClick: i[4] ||= (t) => e.owner.resetFilters()
					}, "清除筛选")) : c("", !0),
					p("button", {
						class: "ui-button",
						disabled: _(m).busy || !_(m).items.length,
						onClick: i[5] ||= (t) => e.owner.copyPage()
					}, "复制当前页", 8, ze),
					p("button", {
						class: "ui-button",
						"data-butler-opener": "",
						onClick: i[6] ||= (e) => l("butlerImport")
					}, y(e.butlerLabel), 1),
					p("button", {
						class: "ui-button ui-button--primary",
						onClick: i[7] ||= (e) => l("localImport")
					}, "导入邮箱"),
					p("button", {
						class: "ui-link",
						onClick: i[8] ||= (...e) => _(D).resetColumns && _(D).resetColumns(...e)
					}, "恢复列宽"),
					p("button", {
						class: "ui-button ui-refresh-button",
						disabled: _(m).loading,
						onClick: i[9] ||= (t) => e.owner.refresh()
					}, y(_(m).loading ? "刷新中…" : "刷新"), 9, Be)
				]),
				default: r(() => [
					_(m).selected.size ? (n(), C("span", Me, "已选 " + y(_(m).selected.size) + " 个邮箱", 1)) : c("", !0),
					_(m).pendingCommandId ? (n(), C("span", Ne, "正在执行批量命令（命令 " + y(_(m).pendingCommandId) + "）", 1)) : c("", !0),
					_(m).selected.size ? (n(), C("div", Pe, [
						p("button", {
							class: "ui-button",
							disabled: _(m).busy,
							onClick: i[0] ||= (t) => e.owner.bulkStatus("available")
						}, "标记未使用", 8, Fe),
						p("button", {
							class: "ui-button",
							disabled: _(m).busy,
							onClick: i[1] ||= (t) => e.owner.bulkStatus("disabled")
						}, "停用选中", 8, Ie),
						p("button", {
							class: "ui-button",
							disabled: _(m).busy,
							onClick: i[2] ||= (t) => e.owner.bulkStatus("failed")
						}, "标失败", 8, Le),
						p("button", {
							class: "ui-button ui-button--danger",
							disabled: _(m).busy,
							onClick: i[3] ||= (t) => e.owner.bulkDelete()
						}, "删除选中", 8, Re)
					])) : c("", !0),
					o(F, {
						items: k.value,
						onRemove: X
					}, null, 8, ["items"])
				]),
				_: 1
			}, 8, ["filtered"]),
			_(m).error ? (n(), C("div", Ve, [w(y(_(m).error) + " ", 1), p("button", {
				class: "ui-link",
				onClick: i[10] ||= (t) => e.owner.refresh()
			}, "重试")])) : c("", !0),
			p("div", {
				ref_key: "tableViewport",
				ref: b,
				class: "ui-table-scroll em-table-wrap",
				role: "region",
				tabindex: "0",
				"aria-label": "邮箱列表，可滚动",
				onScroll: i[36] ||= (e) => T.value = null
			}, [p("table", {
				class: "ui-table ui-table--sticky-end em-table",
				style: x({ "--ui-table-width": `${_(D).total.value}px` })
			}, [
				p("colgroup", null, [(n(!0), C(u, null, a(_(D).widths.value, (e, t) => (n(), C("col", {
					key: t,
					style: x({ width: `${e}px` })
				}, null, 4))), 128))]),
				p("thead", null, [p("tr", null, [
					p("th", He, [p("input", {
						type: "checkbox",
						"aria-label": "全选当前页邮箱资源",
						checked: !!_(m).items.length && O.value === _(m).items.length,
						indeterminate: O.value > 0 && O.value < _(m).items.length,
						disabled: !_(m).items.length,
						onChange: i[11] ||= (t) => e.owner.togglePage(t.target.checked)
					}, null, 40, Ue), o(B, {
						label: "选择",
						onStart: i[12] ||= (e) => _(D).resize(0, e),
						onNudge: i[13] ||= (e) => _(D).resizeWithKeyboard(0, e)
					})]),
					p("th", null, [o($, {
						label: "邮箱",
						value: _(m).filters.q,
						active: e.active,
						onChange: i[14] ||= (t) => e.owner.updateFilters({ q: t })
					}, null, 8, ["value", "active"]), o(B, {
						label: "邮箱",
						onStart: i[15] ||= (e) => _(D).resize(1, e),
						onNudge: i[16] ||= (e) => _(D).resizeWithKeyboard(1, e)
					})]),
					p("th", null, [o($, {
						label: "类型",
						value: _(m).filters.source,
						"empty-value": "all",
						options: A.value,
						active: e.active,
						onChange: i[17] ||= (t) => e.owner.updateFilters({ source: t })
					}, null, 8, [
						"value",
						"options",
						"active"
					]), o(B, {
						label: "类型",
						onStart: i[18] ||= (e) => _(D).resize(2, e),
						onNudge: i[19] ||= (e) => _(D).resizeWithKeyboard(2, e)
					})]),
					p("th", null, [o($, {
						label: "状态",
						value: _(m).filters.status,
						options: j.value,
						active: e.active,
						onChange: i[20] ||= (t) => e.owner.updateFilters({ status: t })
					}, null, 8, [
						"value",
						"options",
						"active"
					]), o(B, {
						label: "状态",
						onStart: i[21] ||= (e) => _(D).resize(3, e),
						onNudge: i[22] ||= (e) => _(D).resizeWithKeyboard(3, e)
					})]),
					p("th", null, [o($, {
						label: "使用情况",
						value: _(m).filters.usage,
						options: ee,
						active: e.active,
						onChange: i[23] ||= (t) => e.owner.updateFilters({ usage: t })
					}, null, 8, ["value", "active"]), o(B, {
						label: "使用情况",
						onStart: i[24] ||= (e) => _(D).resize(4, e),
						onNudge: i[25] ||= (e) => _(D).resizeWithKeyboard(4, e)
					})]),
					p("th", null, [i[37] ||= w("凭证配置", -1), o(B, {
						label: "凭证配置",
						onStart: i[26] ||= (e) => _(D).resize(5, e),
						onNudge: i[27] ||= (e) => _(D).resizeWithKeyboard(5, e)
					})]),
					p("th", null, [o($, {
						label: "最近活动",
						type: "date",
						value: _(m).filters.used_date,
						active: e.active,
						onChange: i[28] ||= (t) => e.owner.updateFilters({ used_date: t })
					}, null, 8, ["value", "active"]), o(B, {
						label: "最近活动",
						onStart: i[29] ||= (e) => _(D).resize(6, e),
						onNudge: i[30] ||= (e) => _(D).resizeWithKeyboard(6, e)
					})]),
					p("th", null, [i[38] ||= w("备注 / 原因", -1), o(B, {
						label: "备注 / 原因",
						onStart: i[31] ||= (e) => _(D).resize(7, e),
						onNudge: i[32] ||= (e) => _(D).resizeWithKeyboard(7, e)
					})]),
					p("th", null, [i[39] ||= w("操作", -1), o(B, {
						label: "操作",
						onStart: i[33] ||= (e) => _(D).resize(8, e),
						onNudge: i[34] ||= (e) => _(D).resizeWithKeyboard(8, e)
					})])
				])]),
				p("tbody", null, [(n(!0), C(u, null, a(_(m).items, (t) => (n(), C("tr", {
					key: _(q)(t),
					class: d({ "is-selected": _(m).selected.has(_(q)(t)) })
				}, [
					p("td", We, [p("input", {
						type: "checkbox",
						"aria-label": `选择邮箱 ${t.email}`,
						checked: _(m).selected.has(_(q)(t)),
						onChange: (n) => e.owner.toggle(t, n.target.checked)
					}, null, 40, Ge)]),
					p("td", null, [o(N, {
						text: t.email,
						secondary: t.remote_label || void 0
					}, null, 8, ["text", "secondary"])]),
					p("td", null, [o(N, { text: _(U)[t.source] || t.source }, {
						default: r(() => [p("span", Ke, [p("i", {
							style: x({ background: ce(t.source) }),
							"aria-hidden": "true"
						}, null, 4), w(y(_(U)[t.source] || t.source), 1)])]),
						_: 2
					}, 1032, ["text"])]),
					p("td", null, [o(N, { text: _(W)[t.status || ""] || t.status || "状态记录缺失" }, {
						default: r(() => [p("span", { class: d(["em-tone", `is-${H(t.status)}`]) }, [i[40] ||= p("i", { "aria-hidden": "true" }, null, -1), w(y(_(W)[t.status || ""] || t.status || "状态记录缺失"), 1)], 2)]),
						_: 2
					}, 1032, ["text"])]),
					p("td", null, [t.usage_detail ? (n(), f(I, {
						key: 0,
						"data-email-usage-detail": t.usage_state,
						label: _(G)[t.usage_state || t.status || ""] || t.usage_state || t.status || "状态记录缺失",
						secondary: J(t),
						title: t.usage_detail,
						tone: se(t.usage_state || t.status)
					}, {
						details: r(() => [w(y(t.usage_detail), 1)]),
						_: 2
					}, 1032, [
						"data-email-usage-detail",
						"label",
						"secondary",
						"title",
						"tone"
					])) : (n(), f(N, {
						key: 1,
						text: _(G)[t.usage_state || t.status || ""] || t.usage_state || t.status || "状态记录缺失",
						secondary: J(t)
					}, {
						default: r(() => [p("span", { class: d(["em-tone", `is-${se(t.usage_state || t.status)}`]) }, [i[41] ||= p("i", { "aria-hidden": "true" }, null, -1), w(y(_(G)[t.usage_state || t.status || ""] || t.usage_state || t.status || "状态记录缺失"), 1)], 2)]),
						_: 2
					}, 1032, ["text", "secondary"]))]),
					p("td", null, [o(I, {
						label: _(Y)(t).text,
						title: _(Y)(t).detail,
						tone: K(t)
					}, {
						details: r(() => [w(y(_(Y)(t).detail), 1)]),
						_: 2
					}, 1032, [
						"label",
						"title",
						"tone"
					])]),
					p("td", null, [o(I, h({ ref_for: !0 }, {
						label: _(z)(Z(t)).text,
						secondary: _(z)(Z(t)).secondary
					}, { title: Q(t) }), {
						details: r(() => [w(y(Q(t)), 1)]),
						_: 2
					}, 1040, ["title"])]),
					p("td", null, [M(t) ? (n(), f(I, {
						key: 0,
						"data-email-note": "",
						label: _(le)(t),
						title: M(t),
						tone: t.service_sync_error ? "danger" : "neutral"
					}, {
						details: r(() => [w(y(M(t)), 1)]),
						_: 2
					}, 1032, [
						"label",
						"title",
						"tone"
					])) : (n(), f(N, {
						key: 1,
						text: "—"
					}))]),
					p("td", null, [p("div", qe, [
						p("button", {
							class: "ui-link",
							disabled: _(m).busy,
							onClick: (n) => e.owner.copyRow(t)
						}, "复制素材", 8, Je),
						p("button", {
							class: "ui-link ui-link--danger",
							disabled: _(m).busy,
							onClick: (n) => e.owner.rowAction(t, "delete")
						}, "删除", 8, Ye),
						["replaced", "pending_sync"].includes(t.status || "") ? c("", !0) : (n(), f(_(V), {
							key: 0,
							open: T.value === _(q)(t),
							modal: !1,
							"onUpdate:open": (e) => T.value = e ? _(q)(t) : null
						}, {
							default: r(() => [o(_(oe), { "as-child": "" }, {
								default: r(() => [p("button", {
									type: "button",
									class: "ui-link",
									disabled: _(m).busy,
									"aria-label": `更多邮箱操作 ${t.email}`
								}, "更多", 8, Xe)]),
								_: 2
							}, 1024), o(_(ie), null, {
								default: r(() => [o(_(ae), {
									class: "em-row-menu",
									"aria-label": `${t.email} 的更多操作`,
									side: "bottom",
									align: "end",
									"side-offset": 6,
									"collision-padding": 10,
									"hide-when-detached": "",
									onOpenAutoFocus: i[35] ||= g(() => {}, ["prevent"])
								}, {
									default: r(() => [(n(!0), C(u, null, a(ue(t), ([e, r]) => (n(), C("button", {
										key: e,
										type: "button",
										class: d({ "is-danger": e === "failed" }),
										disabled: _(m).busy,
										onClick: (n) => de(t, e)
									}, y(r), 11, Ze))), 128))]),
									_: 2
								}, 1032, ["aria-label"])]),
								_: 2
							}, 1024)]),
							_: 2
						}, 1032, ["open", "onUpdate:open"]))
					])])
				], 2))), 128)), _(m).items.length ? c("", !0) : (n(), f(ne, {
					key: 0,
					colspan: 9,
					loading: _(m).loading,
					error: _(m).error ? " " : "",
					"loading-title": "正在加载邮箱资源…",
					"error-title": "邮箱资源加载失败",
					title: "暂无邮箱资源",
					text: "调整筛选条件或导入新的邮箱资源。"
				}, null, 8, ["loading", "error"]))])
			], 4)], 544),
			o(L, {
				compact: "",
				page: _(m).page,
				size: _(m).size,
				total: _(m).total,
				busy: _(m).loading,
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
		], 8, je));
	}
}), $e = ["aria-busy"], et = { class: "em-dialog-head" }, tt = { class: "em-dialog-body" }, nt = {
	key: 0,
	class: "em-error",
	role: "alert"
}, rt = { class: "em-field" }, it = ["value", "disabled"], at = ["value"], ot = { class: "em-field" }, st = [
	"value",
	"placeholder",
	"disabled"
], ct = { class: "em-help" }, lt = {
	key: 1,
	class: "em-field"
}, ut = ["value", "disabled"], dt = {
	key: 2,
	class: "em-preview",
	"aria-label": "导入前检查"
}, ft = { class: "em-stats" }, pt = { key: 0 }, mt = { key: 1 }, ht = { class: "em-dialog-foot" }, gt = ["disabled"], _t = ["disabled"], vt = /* @__PURE__ */ t({
	__name: "EmailLocalImport",
	props: {
		owner: {},
		active: { type: Boolean }
	},
	setup(e) {
		let t = e, r = t.owner.state, i = S();
		return H(i, () => r.open, () => t.active), (t, o) => (n(), C("dialog", {
			ref_key: "dialog",
			ref: i,
			class: "em-dialog",
			"data-email-local-import": "",
			"aria-labelledby": "emailLocalImportTitle",
			"aria-busy": _(r).busy || _(r).loading,
			onCancel: o[7] ||= g((t) => e.owner.close(), ["prevent"]),
			onClick: o[8] ||= (t) => t.target === i.value && e.owner.close()
		}, [
			p("div", et, [o[9] ||= p("div", null, [p("h3", { id: "emailLocalImportTitle" }, "导入邮箱资源"), p("p", null, "手动补充本地库存；Outlook 和通用 API 保留原格式，Butler 类型每行粘贴一个完整 iCloud HME 地址。")], -1), p("button", {
				class: "em-button",
				"aria-label": "关闭邮箱导入",
				onClick: o[0] ||= (t) => e.owner.close()
			}, "关闭")]),
			p("div", tt, [
				_(r).error ? (n(), C("p", nt, y(_(r).error), 1)) : c("", !0),
				p("label", rt, [o[10] ||= w("导入类型", -1), p("select", {
					"aria-label": "导入类型",
					value: _(r).source,
					disabled: _(r).busy,
					onChange: o[1] ||= (t) => e.owner.update({ source: t.target.value })
				}, [(n(!0), C(u, null, a(_(X), (e, t) => (n(), C("option", {
					key: t,
					value: t
				}, y(e.label), 9, at))), 128))], 40, it)]),
				o[16] ||= p("p", { class: "em-help" }, "注册任务只领取本地可用库存；Butler 导入会交接原地址，不自动生成邮箱。", -1),
				p("label", ot, [o[11] ||= w("邮箱资源", -1), p("textarea", {
					"aria-label": "邮箱资源",
					value: _(r).text,
					placeholder: _(X)[_(r).source].placeholder,
					disabled: _(r).busy,
					onInput: o[2] ||= (t) => e.owner.update({ text: t.target.value })
				}, null, 40, st)]),
				p("p", ct, y(_(X)[_(r).source].hint), 1),
				_(r).source === "generic_api" ? (n(), C("label", lt, [
					o[12] ||= w("批次有效期（可选）", -1),
					p("input", {
						"aria-label": "批次有效期",
						type: "text",
						value: _(r).expiresAt,
						disabled: _(r).busy,
						placeholder: "2026-12-01T12:00:00+08:00",
						onInput: o[3] ||= (t) => e.owner.update({ expiresAt: t.target.value })
					}, null, 40, ut),
					o[13] ||= p("small", null, "只补充未在第三字段填写有效期的通用 API 邮箱；留空保留旧两段格式，不会推算有效期。", -1)
				])) : c("", !0),
				_(r).preview ? (n(), C("section", dt, [
					o[15] ||= p("strong", null, "导入前检查", -1),
					p("div", ft, [(n(!0), C(u, null, a([
						["输入行数", _(r).preview.total_lines],
						["可解析", _(r).preview.valid],
						["可新增", _(r).preview.new],
						["已存在", _(r).preview.existing],
						["输入重复", _(r).preview.duplicate_in_input],
						["无效行", _(r).preview.invalid]
					], (e) => (n(), C("div", { key: String(e[0]) }, [p("strong", null, y(e[1] || 0), 1), p("span", null, y(e[0]), 1)]))), 128))]),
					_(r).preview.extra_fields ? (n(), C("p", pt, "检测到 " + y(_(r).preview.extra_fields) + " 个多余字段，导入时会忽略。", 1)) : c("", !0),
					_(r).preview.invalid_rows?.length ? (n(), C("details", mt, [o[14] ||= p("summary", null, "无效行详情", -1), (n(!0), C(u, null, a(_(r).preview.invalid_rows, (e) => (n(), C("p", { key: e.line }, "第 " + y(e.line) + " 行：" + y(e.reason), 1))), 128))])) : c("", !0)
				])) : c("", !0)
			]),
			p("div", ht, [
				p("button", {
					class: "em-button",
					onClick: o[4] ||= (t) => e.owner.close()
				}, "取消"),
				p("button", {
					class: "em-button",
					disabled: _(r).loading || _(r).busy,
					onClick: o[5] ||= (t) => e.owner.preview()
				}, y(_(r).loading ? "解析中…" : "解析预览"), 9, gt),
				p("button", {
					class: "em-button em-primary",
					"data-local-submit": "",
					disabled: _(r).busy || _(r).loading || !_(r).text.trim() || !!_(r).preview && !_(r).preview.new,
					onClick: o[6] ||= (t) => e.owner.submit()
				}, y(_(r).busy ? "正在导入…" : "导入到邮箱池"), 9, _t)
			])
		], 40, $e));
	}
}), yt = ["aria-busy"], bt = { class: "em-dialog-head" }, xt = { id: "emailButlerImportDescription" }, St = { class: "em-dialog-body" }, Ct = {
	key: 0,
	class: "em-dialog-fields"
}, wt = { class: "em-field" }, Tt = ["value", "disabled"], Et = ["value"], Dt = { class: "em-field" }, Ot = ["value", "disabled"], kt = {
	key: 1,
	class: "em-error",
	role: "alert"
}, At = {
	key: 2,
	role: "status",
	"aria-live": "polite"
}, jt = {
	key: 3,
	class: "em-preview",
	"aria-label": "Butler 导入结果"
}, Mt = ["max", "value"], Nt = { class: "em-stats" }, Pt = {
	role: "status",
	"aria-live": "polite"
}, Ft = { class: "em-help em-preserve-lines" }, It = { key: 1 }, Lt = { key: 2 }, Rt = { key: 3 }, zt = { class: "em-dialog-foot" }, Bt = ["disabled"], Vt = ["disabled"], Ht = ["disabled"], Ut = ["disabled"], Wt = /* @__PURE__ */ t({
	__name: "EmailButlerImport",
	props: {
		owner: {},
		active: { type: Boolean }
	},
	setup(e) {
		let t = e, i = t.owner.state, s = S();
		H(s, () => i.open, () => t.active);
		let l = v(() => Number(i.batch?.imported || 0) + Number(i.batch?.skipped || 0) + Number(i.batch?.failed || 0) + Number(i.batch?.unknown || 0)), d = v(() => t.active && !!i.request && !i.open && ![
			"completed",
			"succeeded",
			"done",
			"cancelled"
		].includes(i.batch?.status || ""));
		return (t, f) => (n(), C(u, null, [d.value ? (n(), C("button", {
			key: 0,
			class: "em-recovery em-button",
			"aria-label": "查看 Butler 导入进度",
			onClick: f[0] ||= (t) => e.owner.open()
		}, y(_(i).batch ? `Butler 导入${e.owner.isRunning.value ? "中" : "结果"} · 已导入 ${_(i).batch.imported || 0} / ${_(i).batch.total || 0} · 查看进度` : "Butler 导入请求响应缺失 · 查看进度"), 1)) : c("", !0), p("dialog", {
			ref_key: "dialog",
			ref: s,
			class: "em-dialog",
			"data-email-butler-import": "",
			"aria-labelledby": "emailButlerImportTitle",
			"aria-describedby": "emailButlerImportDescription",
			"aria-busy": _(i).busy || _(i).polling,
			onCancel: f[10] ||= g((t) => e.owner.close(), ["prevent"]),
			onClick: f[11] ||= (t) => t.target === s.value && e.owner.close()
		}, [
			p("div", bt, [p("div", null, [f[12] ||= p("h3", { id: "emailButlerImportTitle" }, "从 Butler 导入邮箱", -1), p("p", xt, y(_(i).request ? "导入进度会自动保存，可随时关闭窗口。" : "从 Butler 分配长期租用的邮箱，加入本地库存后使用。"), 1)]), p("button", {
				class: "em-button",
				"aria-label": "关闭 Butler 导入窗口",
				onClick: f[1] ||= (t) => e.owner.close()
			}, "关闭")]),
			p("div", St, [
				_(i).request ? c("", !0) : (n(), C("div", Ct, [
					p("label", wt, [f[13] ||= w("邮箱类型", -1), p("select", {
						"aria-label": "Butler 邮箱类型",
						value: _(i).filters.provider,
						disabled: _(i).storageError || _(i).busy,
						onChange: f[2] ||= (t) => e.owner.changeFilters({ provider: t.target.value })
					}, [(n(!0), C(u, null, a(_(i).providers, (e) => (n(), C("option", {
						key: e.value,
						value: e.value
					}, y(e.label), 9, Et))), 128))], 40, Tt)]),
					p("label", Dt, [f[14] ||= w("导入数量", -1), p("input", {
						"aria-label": "Butler 导入数量",
						type: "number",
						min: "1",
						step: "1",
						inputmode: "numeric",
						value: _(i).filters.count,
						disabled: _(i).storageError || _(i).busy,
						onInput: f[3] ||= (t) => e.owner.changeFilters({ count: Number(t.target.value) })
					}, null, 40, Ot)]),
					f[15] ||= p("p", { class: "em-help" }, "不足时按预览可用数量导入，确认后由 Butler 分配完整地址。", -1)
				])),
				_(i).error ? (n(), C("p", kt, y(_(i).error), 1)) : c("", !0),
				_(i).request ? c("", !0) : (n(), C("p", At, y(_(i).previewing ? "正在查询当前可用数量…" : e.owner.availability.value), 1)),
				_(i).request ? (n(), C("section", jt, [
					p("h4", null, y(e.owner.batchTitle.value), 1),
					_(i).batch ? (n(), C(u, { key: 0 }, [
						p("progress", {
							max: Math.max(Number(_(i).batch.total || 0), 1),
							value: Math.min(l.value, Number(_(i).batch.total || 0)),
							"aria-label": "邮箱导入进度"
						}, null, 8, Mt),
						p("div", Nt, [(n(!0), C(u, null, a([
							["已导入", _(i).batch.imported],
							["待处理", _(i).batch.pending],
							["租用中", _(i).batch.submitting],
							["已跳过", _(i).batch.skipped],
							["失败", Number(_(i).batch.failed || 0) + Number(_(i).batch.unknown || 0)]
						], (e) => (n(), C("div", { key: String(e[0]) }, [p("strong", null, y(e[1] || 0), 1), p("span", null, y(e[0]), 1)]))), 128))]),
						p("p", Pt, "已处理 " + y(l.value) + " / " + y(_(i).batch.total || 0) + " 个，本次请求 " + y(_(i).batch.requested || 0) + " 个。", 1)
					], 64)) : c("", !0),
					o(I, {
						label: _(ce)(e.owner.batchTitle.value),
						title: e.owner.batchDetails.value,
						tone: _(i).batch?.status === "cancelled" ? "neutral" : _(i).batch?.failed ? "warning" : "active"
					}, {
						details: r(() => [w(y(e.owner.batchDetails.value), 1)]),
						_: 1
					}, 8, [
						"label",
						"title",
						"tone"
					]),
					p("p", Ft, y(_(i).batch?.status === "cancelled" ? "已停止后续导入，原结果与租约保留。" : e.owner.isRunning.value || _(i).resumePending ? "可以关闭窗口，导入会在后台继续。" : _(i).batch?.can_retry ? "可继续原批次处理剩余邮箱，已导入的邮箱会保留。" : "已保存原导入记录。"), 1),
					_(i).request.filters ? (n(), C("small", It, "来源：" + y(_(Q).find((e) => e.value === _(i).request?.filters?.provider)?.label || _(i).request.filters.provider) + " · 原请求数量 " + y(_(i).request.filters.count), 1)) : c("", !0),
					_(i).batch ? (n(), C("small", Lt, "批次：" + y(_(i).batch.batch_id), 1)) : c("", !0),
					_(i).request ? (n(), C("small", Rt, "原请求：" + y(_(i).request.request_id), 1)) : c("", !0)
				])) : c("", !0)
			]),
			p("div", zt, [
				p("button", {
					class: "em-button",
					onClick: f[4] ||= (t) => e.owner.close()
				}, y(e.owner.isRunning.value || _(i).resumePending ? "关闭，后台继续" : "关闭"), 1),
				e.owner.canCancel.value ? (n(), C("button", {
					key: 0,
					class: "em-button em-danger",
					disabled: _(i).busy,
					onClick: f[5] ||= (t) => e.owner.cancel()
				}, y(_(i).busy ? "正在终止…" : "终止批次"), 9, Bt)) : c("", !0),
				e.owner.canReset.value ? (n(), C("button", {
					key: 1,
					class: "em-button",
					disabled: _(i).busy || _(i).polling,
					onClick: f[6] ||= (t) => e.owner.reset()
				}, "新建导入", 8, Vt)) : c("", !0),
				_(i).request ? e.owner.canRetry.value ? (n(), C("button", {
					key: 3,
					class: "em-button em-primary",
					onClick: f[9] ||= (t) => e.owner.retry()
				}, y(_(i).batch ? "继续原批次" : "重试原请求"), 1)) : c("", !0) : (n(), C(u, { key: 2 }, [p("button", {
					class: "em-button",
					disabled: _(i).busy || _(i).previewing || _(i).storageError,
					onClick: f[7] ||= (t) => e.owner.preview()
				}, "刷新可用数量", 8, Ht), p("button", {
					class: "em-button em-primary",
					disabled: _(i).busy || _(i).previewing || _(i).storageError || !_(i).preview?.selected,
					onClick: f[8] ||= (t) => e.owner.apply()
				}, y(_(i).preview?.selected ? `开始导入 ${_(i).preview.selected} 个` : "开始导入"), 9, Ut)], 64))
			])
		], 40, yt)], 64));
	}
}), Gt = { class: "em-page" }, Kt = /* @__PURE__ */ t({
	__name: "EmailPageShell",
	props: {
		api: {},
		deps: {},
		initialView: {},
		initialVisible: { type: Boolean }
	},
	setup(e, { expose: t }) {
		let r = e, i = S(r.initialVisible || !1), a = S(!document.hidden), s = de(r.api, r.deps), c = {
			...r.deps,
			async onInventoryChanged() {
				s.refresh(), await r.deps.onInventoryChanged();
			}
		}, l = Z(r.api, c), u = ye(r.api, c, { storage: {
			getItem: (e) => localStorage.getItem(e),
			setItem: (e, t) => localStorage.setItem(e, t),
			removeItem: (e) => localStorage.removeItem(e)
		} }), d = v(() => u.state.request ? u.isRunning.value ? `Butler 导入中 · ${u.state.batch?.imported || 0}/${u.state.batch?.total || 0}` : "查看 Butler 导入" : "从 Butler 导入");
		function f() {
			let e = i.value && a.value;
			s.setActive(e), l.setActive(e), u.setActive(e);
		}
		function p() {
			l.close(), u.close();
		}
		function h(e) {}
		function g(e) {
			i.value !== e && (i.value = e, e || p(), f());
		}
		async function y(e) {
			l.open(e || ([
				"outlook",
				"generic_api",
				"email_butler"
			].includes(s.state.filters.source) ? s.state.filters.source : "outlook"));
		}
		async function b() {
			await u.open();
		}
		function x() {
			a.value = !document.hidden, f();
		}
		return document.addEventListener("visibilitychange", x), f(), m(() => {
			document.removeEventListener("visibilitychange", x), s.dispose(), l.dispose(), u.dispose();
		}), t({
			setView: h,
			setVisible: g,
			refreshInventory: s.refresh,
			openImport: y,
			openButlerImport: b,
			closeDialogs: p
		}), (e, t) => (n(), C("div", Gt, [
			o(Qe, {
				owner: _(s),
				active: i.value && a.value,
				"butler-label": d.value,
				onLocalImport: t[0] ||= (e) => y(),
				onButlerImport: b
			}, null, 8, [
				"owner",
				"active",
				"butler-label"
			]),
			o(vt, {
				owner: _(l),
				active: i.value && a.value
			}, null, 8, ["owner", "active"]),
			o(Wt, {
				owner: _(u),
				active: i.value && a.value
			}, null, 8, ["owner", "active"])
		]));
	}
});
// src/api/email.ts
function qt(e = (e, t) => O(e, t, e.startsWith("/api/bulk-mutations/") || e === "/api/outlook/status-bulk" || e === "/api/outlook/delete-bulk" ? ee : se)) {
	let t = (t, n) => e(t, { signal: n }), n = (t, n, r) => e(t, {
		method: "POST",
		headers: { "Content-Type": "application/json" },
		body: JSON.stringify(n),
		...r ? { signal: r } : {}
	});
	return {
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
		secret: (e, n) => t(`/api/outlook/secret?${new URLSearchParams({
			...e,
			field: "copy_line"
		})}`, n),
		secrets: (e, t) => n("/api/outlook/secret-bulk", {
			items: e,
			field: "copy_line"
		}, t),
		status: (e) => n("/api/outlook/status", e),
		bulkStatus: async (t, n) => j(await A(e, "/api/outlook/status-bulk", t, n), "email", "update"),
		delete: (e) => n("/api/outlook/delete", e),
		bulkDelete: async (t, n) => j(await A(e, "/api/outlook/delete-bulk", t, n), "email", "delete"),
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
function Jt(e, t) {
	let n = b(Kt, {
		api: qt(),
		deps: t,
		initialVisible: t.visible || !1
	}), r = n.mount(e);
	return {
		setView: r.setView,
		setVisible: r.setVisible,
		refreshInventory: r.refreshInventory,
		openImport: r.openImport,
		openButlerImport: r.openButlerImport,
		closeDialogs: r.closeDialogs,
		destroy: () => n.unmount()
	};
}
export { Jt as mountEmail };
