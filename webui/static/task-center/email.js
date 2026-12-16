import { C as e, F as t, K as n, L as r, Q as i, R as a, S as o, U as s, _ as c, c as l, d as u, et as d, ft as f, g as p, h as m, ht as h, j as g, k as _, l as v, m as y, mt as b, n as x, nt as S, ut as C, v as w, x as T } from "./_plugin-vue_export-helper-BjR0h-zT.js";
import { n as E, t as D } from "./pagination-Zv8HJD-5.js";
import { n as O, r as k, t as A } from "./client-B5R_MNgP.js";
import { a as j, i as M, r as N, t as P } from "./bulkMutations-BfKWkyU9.js";
import { t as F } from "./ListPagination-BPrxmoJH.js";
import { n as I, r as ee, t as L } from "./ListFilterSummary-8Ot7gR5M.js";
import { n as te, t as R } from "./ColumnResizer-CQJ5BWt2.js";
import { t as z } from "./FilterRadio-CFw_LniE.js";
import { t as B } from "./ListToolbar-DcggJyU2.js";
import { t as V } from "./ListResult-CKrP-yPD.js";
import { n as ne } from "./usePageScroll-LtKp46lw.js";
import { a as H, i as re, n as ie, r as ae } from "./ChoiceSurface-B-5fEs9P.js";
import { n as oe, t as se } from "./time-DOD6oyhP.js";
import { t as ce } from "./useNativeDialog-dX46RJjf.js";
import { r as le } from "./taskIds-BbeylhNy.js";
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
function ue(e, t = 10) {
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
function de(e) {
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
function fe(e, t) {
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
			o() && !O(t) && (e.error = J(t));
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
var pe = {
	source: "all",
	q: "",
	status: "",
	usedDate: "",
	usage: ""
};
function me(e, t) {
	let n = d({
		items: [],
		total: 0,
		page: 1,
		pageSize: 20,
		filters: { ...pe },
		facets: {},
		selected: /* @__PURE__ */ new Map(),
		loading: !1,
		error: "",
		busy: !1,
		pendingCommandId: ""
	}), r, i = fe(n, async (t, r) => {
		for (let i = 0; i < 2; i++) {
			let a = await e.inventory({
				page: n.page,
				pageSize: n.pageSize,
				filters: n.filters
			}, t);
			if (!r()) return;
			n.total = a.total;
			let o = E(n.total, n.pageSize);
			if (n.page > o) {
				if (n.page = o, !i) continue;
				throw Error("列表范围已变化，请刷新后重试");
			}
			n.items = a.items, n.facets = a.facets;
			break;
		}
	});
	function a(e) {
		let t = Object.keys(e).filter((t) => e[t] !== n.filters[t]);
		t.length && (Object.assign(n.filters, e), n.page = 1, t.some((e) => e !== "q") && n.selected.clear(), i.schedule(t.every((e) => e === "q") ? 250 : 0));
	}
	function o(e, t) {
		t ? n.selected.set(q(e), K(e)) : n.selected.delete(q(e));
	}
	function s(e) {
		for (let t of n.items) o(t, e);
	}
	async function c() {
		try {
			await t.onInventoryChanged();
		} catch (e) {
			t.notify(`显示刷新失败：${J(e)}`, { tone: "warning" });
		}
		await i.refresh();
	}
	async function l(e) {
		if (!n.busy) {
			n.busy = !0;
			try {
				await e();
			} catch (e) {
				if (e instanceof Error && e.name === "AbortError") return;
				e instanceof P ? t.notify(e.message, { tone: "warning" }) : t.notify(`操作失败：${J(e)}`, { tone: "error" });
			} finally {
				n.busy = !1, n.pendingCommandId = "";
			}
		}
	}
	let u = { onAccepted: (e) => {
		n.pendingCommandId = String(e.command_id);
	} };
	function f(e, n = [], r = 0) {
		let i = n.map((e) => `${e.email}：${e.reason || "未返回具体原因"}`);
		r && i.unshift(`其中 ${r} 个已保留原租约`), t.notify(`${e}${n.length ? `，跳过 ${n.length} 个` : ""}`, {
			tone: n.length ? "warning" : "success",
			details: i.join("\n")
		});
	}
	async function p() {
		let r = Array.from(n.selected.values(), K), i = n.filters.source;
		r.length && !n.busy && await l(async () => {
			if (!await t.confirm(`确定从本地邮箱池移除选中的 ${r.length} 个邮箱吗？\n\n仅本地移除，不抹历史；存在本地址账号或换绑账号时会跳过；已用、未知或有成功历史的地址保留租约；母子地址分别判断，保留必要收码资料。`)) return;
			let a = await e.bulkDelete({
				items: r,
				source: i
			}, u);
			n.pendingCommandId = "";
			let o = Array.isArray(a.deleted) ? a.deleted : [], s = new Set(r.map(q)), l = new Set(o.map(q).filter((e) => s.has(e)));
			for (let e of l) n.selected.delete(e);
			l.size && (n.items = n.items.filter((e) => !l.has(q(e))), n.total = Math.max(0, n.total - l.size));
			let d = a.lease_retained_count ?? o.filter((e) => e.sync?.lease_retained).length;
			f(`已删除 ${a.deleted_count ?? l.size} 个`, a.skipped, d), await c();
		});
	}
	async function m(r) {
		let i = Array.from(n.selected.values(), K), a = n.filters.source;
		if (!i.length || n.busy) return;
		let o = {
			available: "未使用/可用",
			disabled: "停用",
			failed: "失败"
		}[r] || r;
		await l(async () => {
			if (!await t.confirm(`确定把选中的 ${i.length} 个邮箱标记为${o}吗？`)) return;
			let s = await e.bulkStatus({
				items: i,
				status: r,
				source: a,
				note: `批量标记${o}`
			}, u);
			n.pendingCommandId = "";
			let l = Array.isArray(s.updated) ? s.updated : [];
			for (let e of l) i.some((t) => q(t) === q(e)) && n.selected.delete(q(e));
			f(`已更新 ${s.updated_count ?? l.length} 个`, s.skipped), await c();
		});
	}
	async function h(r, i) {
		let a = K(r);
		await l(async () => {
			if (i === "delete") {
				if (!await t.confirm(`确定从本地邮箱池移除 ${a.email}？\n\n仅本地移除，不抹历史；存在本地址账号或换绑账号时会跳过；已用、未知或有成功历史的地址保留租约；母子地址分别判断，保留必要收码资料。`)) return;
				let r = await e.delete(a);
				r.deleted ? (n.selected.delete(q(a)), n.items = n.items.filter((e) => q(e) !== q(a)), n.total = Math.max(0, n.total - 1), t.notify(r.sync?.message || "本地已移除，保留使用历史", { tone: "success" }), await c()) : t.notify(r.reason ? `未能移除：${r.reason}` : "邮箱未能移除", { tone: "warning" });
			} else {
				if (["replaced", "pending_sync"].includes(r.status || "")) return;
				let n = {
					available: "手动恢复可用",
					disabled: "手动停用",
					failed: "手动标记失败"
				};
				if (!n[i]) return;
				await e.status({
					...a,
					status: i,
					note: n[i]
				}), t.notify(`状态已更新：${a.email}`, {
					tone: "success",
					details: n[i]
				}), await c();
			}
		});
	}
	async function g(n) {
		let i = K(n);
		await l(async () => {
			r = new AbortController();
			let n = r.signal, a = await e.secret(i, n);
			if (!n.aborted) {
				if (!a.value) throw Error("对应内容为空");
				await t.clipboard(a.value), t.notify("已复制");
			}
		});
	}
	async function _() {
		let i = n.items.map(K);
		i.length && await l(async () => {
			r = new AbortController();
			let n = r.signal, a = await e.secrets(i, n);
			if (n.aborted) return;
			let o = (a.values || []).map((e) => e.value).filter(Boolean);
			if (!o.length) throw Error("当前页没有可复制内容");
			await t.clipboard(o.join("\n")), f(`已复制 ${o.length} 个邮箱素材`, a.skipped);
		});
	}
	return {
		state: n,
		refresh: i.refresh,
		setActive(e) {
			e || r?.abort(), i.setActive(e);
		},
		dispose() {
			r?.abort(), i.dispose();
		},
		updateFilters: a,
		toggle: o,
		togglePage: s,
		bulkDelete: p,
		bulkStatus: m,
		rowAction: h,
		copyRow: g,
		copyPage: _,
		resetFilters() {
			Object.assign(n.filters, pe), n.selected.clear(), n.page = 1, i.schedule();
		},
		setPage(e) {
			Number.isSafeInteger(e) && (n.page = D(e, n.total, n.pageSize), i.schedule());
		},
		setSize(e) {
			!Number.isSafeInteger(e) || e < 1 || e > 500 || (n.pageSize = e, n.page = 1, i.schedule());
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
function he(e, t) {
	let n = d({
		open: !1,
		source: "outlook",
		text: "",
		expiresAt: "",
		preview: null,
		loading: !1,
		busy: !1,
		error: ""
	}), r = !1, i = !1, a = 0, o, s = "";
	function c() {
		return {
			source: n.source,
			text: n.text,
			...n.source === "generic_api" && n.expiresAt.trim() ? { expires_at: n.expiresAt.trim() } : {}
		};
	}
	function l() {
		a++, o?.abort(), o = void 0, n.loading = !1, n.preview = null, s = "";
	}
	function u(e) {
		Object.assign(n, e), l(), n.error = "";
	}
	async function f() {
		let t = c(), u = JSON.stringify(t);
		if (l(), !r || document.hidden || !n.open || i) return null;
		if (!t.text.trim()) return n.error = "请粘贴邮箱资源", null;
		let d = a;
		o = new AbortController(), n.loading = !0, n.error = "";
		try {
			let i = await e.localPreview(t, o.signal);
			return d !== a || !r || document.hidden || !n.open || u !== JSON.stringify(c()) ? null : (n.preview = i, s = u, i);
		} catch (e) {
			return d === a && !O(e) && (n.error = J(e)), null;
		} finally {
			d === a && (n.loading = !1);
		}
	}
	async function p() {
		if (n.busy || !n.text.trim()) return;
		let r = c(), i = JSON.stringify(r);
		n.busy = !0, n.error = "";
		try {
			let a = n.preview && s === i ? n.preview : await f();
			if (!a || i !== JSON.stringify(c())) return;
			if (!Number(a.new || 0)) {
				n.error = "没有可新增的邮箱资源，请修改内容后重新预览。";
				return;
			}
			let o = await e.localImport(r);
			JSON.stringify(c()) === i && (n.text = "", l());
			let u = o.skipped || 0, d = `邮箱导入：已接收 ${o.accepted_count ?? o.inserted ?? 0} 个，跳过 ${u} 个`, p = [`解析 ${o.parsed || 0} 行，导入处理中 ${o.pending_sync_count || 0} 个，无效 ${o.invalid || 0} 行，忽略多余字段 ${o.extra_fields || 0} 个`, ...(o.invalid_rows || []).map((e) => `第 ${e.line} 行：${e.reason}`)], m = !!(u || o.invalid || o.extra_fields);
			t.notify(d, {
				tone: m ? "warning" : "success",
				details: p.join("\n")
			});
			try {
				await t.onInventoryChanged();
			} catch (e) {
				t.notify("邮箱库存显示刷新失败", {
					tone: "warning",
					details: J(e)
				});
			}
		} catch (e) {
			let n = e instanceof A && e.status >= 400 && e.status < 500;
			t.notify(n ? "导入被拒绝" : "导入结果未确认", {
				tone: "error",
				details: `${J(e)}。${n ? "已保留原素材。" : "已保留原素材，请先核对库存。系统不会自动重复提交。"}`
			});
		} finally {
			n.busy = !1;
		}
	}
	return {
		state: n,
		update: u,
		preview: f,
		submit: p,
		open(e = "outlook") {
			n.open = !0, X[e] && n.source !== e && u({ source: e });
		},
		close() {
			n.open = !1, l();
		},
		setActive(e) {
			r = e, e || l();
		},
		dispose() {
			i = !0, l();
		}
	};
}
// src/features/email/butlerLabels.ts
var Z = [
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
], ge = {
	source_unavailable: "来源不可用",
	active_same_service: "OpenAI 已租用",
	other_service_exclusive: "其他服务占用",
	history_blocked: "历史占用限制",
	cooldown: "冷却中"
}, _e = {
	global_capacity: "等待全局业务空位",
	type_capacity: "等待邮箱导入空位",
	batch_capacity: "等待当前导入批次空位",
	fairness_turn: "等待其他类型或批次轮转",
	scheduler_store_unavailable: "等待数据库恢复后继续准入",
	concurrency_policy_migration_required: "等待保存部署并发策略",
	concurrency_policy_invalid: "等待修正并发策略",
	concurrency_policy_missing: "等待补齐邮箱导入并发策略"
}, ve = {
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
}, Q = "turb.butler-import.v1", ye = (e) => [
	"completed",
	"succeeded",
	"done"
].includes(e || ""), be = (e) => [
	"pending",
	"queued",
	"running",
	"processing"
].includes(e || ""), xe = (e) => JSON.stringify([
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
function Se(e, t, n) {
	let r = d({
		open: !1,
		filters: {
			provider: "icloud_hme",
			count: 10
		},
		providers: [...Z],
		preview: null,
		request: null,
		batch: null,
		busy: !1,
		polling: !1,
		previewing: !1,
		error: "",
		storageError: !1,
		resumePending: null
	}), i = !1, a = !1, o = 0, s = 0, c, l, u, f, p, m = null, h = -1, g = 0, _ = null, v = n.now || Date.now, b = () => i && !document.hidden && !a;
	try {
		let e = JSON.parse(n.storage.getItem("turb.butler-import.v1") || "null");
		e && typeof e.request_id == "string" && typeof e.preview_token == "string" && (r.request = {
			request_id: e.request_id,
			preview_token: e.preview_token,
			filters: e.filters
		}, e.filters && typeof e.filters.provider == "string" && Number.isSafeInteger(e.filters.count) && (r.filters = {
			provider: e.filters.provider,
			count: e.filters.count
		}), typeof e.batch_id == "string" && e.batch_id && (r.batch = {
			batch_id: e.batch_id,
			status: typeof e.batch_status == "string" ? e.batch_status : "running"
		}, e.batch_status !== "cancelled" && typeof e.resume_revision == "string" && (r.resumePending = e.resume_revision)));
	} catch {
		r.storageError = !0, r.error = "无法读取浏览器中的导入记录；请先恢复浏览器存储后再导入。";
	}
	function x() {
		r.request && n.storage.setItem(Q, JSON.stringify({
			...r.request,
			...r.batch ? {
				batch_id: r.batch.batch_id,
				batch_status: r.batch.status
			} : {},
			...r.resumePending ? { resume_revision: r.resumePending } : {}
		}));
	}
	function S() {
		o++, c?.abort(), u?.abort(), clearTimeout(f), r.preview = null, r.previewing = !1;
	}
	function C() {
		S(), s++, l?.abort(), l = void 0, m = null, r.polling = !1, clearTimeout(p);
	}
	let w = y(() => be(r.batch?.status)), T = y(() => r.batch?.status === "cancelled" || !!r.batch && !r.batch.can_retry && !Number(r.batch.unknown || r.batch.internal_unknown_count || 0) && [
		"completed",
		"succeeded",
		"done",
		"partial",
		"partial_success",
		"failed",
		"rejected"
	].includes(r.batch.status)), E = y(() => !!r.request && !r.busy && !r.polling && r.batch?.status !== "cancelled" && !w.value && !r.resumePending && (!r.batch || r.batch.can_retry === !0)), D = y(() => !!r.batch && r.batch.can_cancel !== !1 && r.batch.status !== "cancelled" && !ye(r.batch.status)), k = y(() => {
		if (r.resumePending) return "正在恢复原批次";
		let e = r.batch;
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
		}[e.status] || "状态记录缺失" : r.busy ? "正在提交导入" : "导入请求响应缺失";
	}), j = y(() => {
		let e = r.batch;
		if (!e) return "可以关闭窗口，已保存原请求；重新打开后可恢复结果。";
		let t = [e.status === "cancelled" ? "已停止后续导入。已导入邮箱、原租约和失败记录均保留；已发出的请求仍会保存结果。" : w.value || r.resumePending ? "可以关闭窗口，导入会在后台继续；刷新页面也能恢复。" : e.can_retry ? "可继续原批次处理剩余邮箱，已导入的邮箱会保留。" : "已导入的邮箱已加入本地库存，可以关闭窗口或新建导入。"];
		for (let n of e.blocked_by || []) t.push(_e[n] || `等待准入（${n}）`);
		e.error_code && t.push(`${ve[e.error_code] || "批次异常"}（${e.error_code}）`);
		for (let [n, r] of Object.entries(e.error_counts || {})) t.push(`${ve[n] || "处理异常"}（${n}）：${r} 个`);
		return e.internal_unknown_count && t.push(`原请求仍有 ${e.internal_unknown_count} 个待核实回执，保留原批次恢复；内部状态：${e.internal_status || "未记录"}。`), t.join("\n");
	}), M = y(() => {
		let e = r.preview;
		if (!e) return "";
		let t = Object.entries(ge).filter(([t]) => Number.isSafeInteger(e.availability_buckets?.[t]) && Number(e.availability_buckets?.[t]) > 0).map(([t, n]) => `${n} ${e.availability_buckets[t]} 个`);
		return `当前可用 ${Number(e.available || 0)} 个 · 本次可导入 ${Number(e.selected || 0)} 个。${t.length ? `${Number.isSafeInteger(e.resource_total) ? `当前查询范围 ${e.resource_total} 个` : "当前查询范围"}：${t.join(" · ")}。` : ""}Butler“未租用”不等于可用于 OpenAI。查询不占用库存；确认后由 Butler 分配地址，导入时再核对本地占用。`;
	});
	function N() {
		clearTimeout(p), b() && r.batch && r.batch.status !== "cancelled" && (w.value || r.resumePending) && (p = setTimeout(() => void B(), 2e3));
	}
	function P() {
		let e = Number(r.batch?.imported || 0);
		!e || e === h || _ || w.value && h >= 0 && v() - g < 15e3 || (_ = Promise.resolve().then(() => t.onInventoryChanged()).then(() => {
			h = e;
		}, (e) => {
			r.error = `邮箱已导入，但显示未完全刷新：${J(e)}`;
		}).finally(() => {
			_ = null, g = v(), !w.value && Number(r.batch?.imported || 0) !== e && P();
		}));
	}
	function F(e) {
		if (!e.batch?.batch_id) throw Error("服务端未返回导入批次");
		if (r.batch && r.batch.batch_id !== e.batch.batch_id) throw Error("服务端返回了不同批次，保留原批次恢复原请求");
		let t = r.batch?.status === "cancelled";
		try {
			let r = JSON.parse(n.storage.getItem("turb.butler-import.v1") || "null");
			t ||= r?.batch_id === e.batch.batch_id && r.batch_status === "cancelled";
		} catch {}
		let i = t ? {
			...e.batch,
			status: "cancelled",
			can_retry: !1,
			can_cancel: !1
		} : e.batch;
		r.resumePending && (be(i.status) || xe(i) !== r.resumePending) && (r.resumePending = null), r.batch = i, i.status === "cancelled" && (r.resumePending = null, s++, l?.abort(), r.polling = !1, clearTimeout(p));
		try {
			x();
		} catch {
			r.error = "原请求已保存，批次编号暂未写入浏览器；重开后将恢复原请求。";
		}
		P();
	}
	async function I() {
		if (!b() || !r.open || r.request || r.busy) return;
		let t = { ...r.filters };
		if (S(), r.error = "", !Z.some((e) => e.value === t.provider)) {
			r.error = "请选择支持的邮箱来源";
			return;
		}
		if (!Number.isSafeInteger(t.count) || t.count < 1) {
			r.error = "数量须为大于0的整数";
			return;
		}
		let n = o;
		c = new AbortController(), r.previewing = !0;
		try {
			let i = await e.butlerPreview(t, c.signal);
			if (n !== o || !b() || !r.open || JSON.stringify(t) !== JSON.stringify(r.filters)) return;
			if (!i.preview_token) throw Error("可用数量查询未返回有效结果，请刷新数量");
			r.preview = {
				...i,
				filters: t
			}, i.selected || (r.error = "当前没有可用于 OpenAI 的邮箱，请在 Butler 按目标服务核对来源状态、历史占用和冷却限制后刷新数量。");
		} catch (e) {
			n === o && !O(e) && (r.error = `查询可用数量失败：${J(e)}`);
		} finally {
			n === o && (r.previewing = !1);
		}
	}
	function ee(e) {
		r.request || (Object.assign(r.filters, e), S(), r.error = "", b() && r.open && (f = setTimeout(() => void I(), 400)));
	}
	async function L() {
		if (r.open = !0, r.storageError) return;
		if (r.batch) {
			await B();
			return;
		}
		if (r.request) {
			r.error = "上次导入未收到响应，请重试原请求恢复结果。";
			return;
		}
		if (!b()) return;
		u = new AbortController();
		let t = o;
		try {
			let n = await e.options(u.signal);
			if (t !== o || !b() || !r.open) return;
			n.providers?.length && (r.providers = n.providers);
		} catch (e) {
			t === o && !O(e) && (r.error = `读取导入选项失败：${J(e)}`);
		}
		t === o && await I();
	}
	function te() {
		r.open = !1, S();
	}
	async function R() {
		if (r.busy || r.polling || !r.request || r.batch?.status === "cancelled" || r.batch && !r.batch.can_retry) return;
		let t = {
			request_id: r.request.request_id,
			preview_token: r.request.preview_token
		}, i = r.batch;
		r.busy = !0, r.error = "";
		try {
			let n = await (i ? e.retryBatch(i.batch_id, t) : e.createBatch(t));
			i && (r.resumePending = xe(i)), F(n);
		} catch (e) {
			if (!r.batch && e instanceof A && [
				"import_preview_not_found",
				"import_preview_expired",
				"import_preview_empty",
				"import_snapshot_conflict"
			].includes(e.code)) try {
				n.storage.removeItem(Q), r.request = null, S(), r.error = `导入尚未开始：${J(e)}。请重新预览。`;
			} catch {
				r.error = "导入尚未开始，但原记录暂未清除；请恢复浏览器存储后重试原请求。";
			}
			else r.error = `导入请求失败：${J(e)}。请${r.batch ? "继续原批次" : "重试原请求"}恢复，已保留原编号。`;
		} finally {
			r.busy = !1, N();
		}
	}
	async function z() {
		if (!(r.busy || r.request || !r.preview || r.preview.selected < 1)) {
			if (JSON.stringify(r.filters) !== JSON.stringify(r.preview.filters)) S(), r.error = "筛选已变化，请刷新可用数量。";
			else {
				try {
					if (r.storageError) throw Error("storage");
					r.request = {
						request_id: (n.uuid || (() => crypto.randomUUID()))(),
						preview_token: r.preview.preview_token,
						filters: { ...r.filters }
					}, x();
				} catch {
					r.request = null, r.error = "无法保存导入请求，请启用浏览器本地存储后重试。";
					return;
				}
				await R();
			}
		}
	}
	async function B() {
		if (m) return m;
		if (!b() || !r.batch || r.busy) return;
		clearTimeout(p);
		let t = ++s, n = r.batch.batch_id;
		l = new AbortController(), r.polling = !0;
		let i = (async () => {
			try {
				let i = await e.batch(n, l.signal);
				if (t !== s || !b() || r.batch?.batch_id !== n) return;
				r.error = "", F(i);
			} catch (e) {
				t === s && !O(e) && (r.error = `暂时无法读取原批次：${J(e)}。请重开此窗口恢复查看。`);
			} finally {
				t === s && (r.polling = !1, m = null, N());
			}
		})();
		m = i, await i;
	}
	async function V() {
		if (r.busy || !D.value || !r.batch) return;
		let t = r.batch.batch_id;
		r.busy = !0, r.error = "";
		try {
			let n = await e.cancelBatch(t);
			if (F(n), n.batch.status !== "cancelled" && !ye(n.batch.status)) throw Error("服务端未返回终止回执");
			s++, l?.abort(), m = null, r.polling = !1;
		} catch (e) {
			r.error = `终止请求失败：${J(e)}。已保留原批次，请重试终止或查看原批次状态。`;
		} finally {
			r.busy = !1, N();
		}
	}
	async function ne() {
		if (!(!T.value || r.busy || r.polling)) {
			try {
				n.storage.removeItem(Q);
			} catch {
				r.error = "无法清除上次导入记录，请恢复浏览器存储后重试。";
				return;
			}
			C(), r.request = null, r.batch = null, r.resumePending = null, r.error = "", h = -1, g = 0, await I();
		}
	}
	function H(e) {
		if (e.key === "turb.butler-import.v1" && e.newValue && r.batch) try {
			let t = JSON.parse(e.newValue);
			if (t.batch_id !== r.batch.batch_id || t.batch_status !== "cancelled") return;
			s++, l?.abort(), m = null, clearTimeout(p), r.polling = !1, r.resumePending = null, r.batch = {
				...r.batch,
				status: "cancelled",
				can_retry: !1,
				can_cancel: !1
			};
		} catch {}
	}
	return window.addEventListener("storage", H), {
		state: r,
		isRunning: w,
		canReset: T,
		canRetry: E,
		canCancel: D,
		batchTitle: k,
		batchDetails: j,
		availability: M,
		open: L,
		close: te,
		preview: I,
		changeFilters: ee,
		apply: z,
		retry: R,
		poll: B,
		cancel: V,
		reset: ne,
		setActive(e) {
			a || e === i || (i = e, e ? r.batch ? B() : r.open && !r.request && L() : C());
		},
		dispose() {
			a = !0, C(), window.removeEventListener("storage", H);
		}
	};
}
// src/features/email/EmailColumnFilter.vue?vue&type=script&setup=true&lang.ts
var Ce = {
	key: 0,
	class: "em-filter-field"
}, we = ["aria-label"], Te = {
	key: 1,
	class: "em-filter-field"
}, Ee = [
	"aria-label",
	"type",
	"value"
], De = { class: "list-filter-actions" }, Oe = ["disabled"], $ = /* @__PURE__ */ e({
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
	setup(e, { emit: a }) {
		let c = e, d = a, f = S(!1);
		s(() => c.active, (e) => {
			e || (f.value = !1);
		});
		let g = y(() => c.value !== (c.emptyValue || "")), _ = y(() => (c.options || []).filter((e) => e.count === void 0 || e.count > 0 || e.value === c.value)), b = !1;
		function x(e) {
			b = !1, d("change", e.target.value);
		}
		function C(e) {
			b || d("change", e.target.value);
		}
		function E() {
			d("change", c.emptyValue || ""), f.value = !1;
		}
		return (a, s) => (t(), p(ee, {
			label: e.label,
			active: g.value,
			summary: e.value,
			open: f.value,
			"onUpdate:open": s[7] ||= (e) => f.value = e
		}, {
			default: n(() => [e.options ? (t(), w("div", Ce, [T(h(e.label) + " ", 1), m("div", {
				class: "list-filter-options",
				role: "radiogroup",
				"aria-label": e.label
			}, [o(z, {
				name: `filter-${e.label}`,
				value: e.emptyValue || "",
				label: "全部",
				checked: !e.value || e.value === (e.emptyValue || ""),
				onChange: s[0] ||= (e) => d("change", e),
				onDone: s[1] ||= (e) => f.value = !1
			}, null, 8, [
				"name",
				"value",
				"checked"
			]), (t(!0), w(u, null, r(_.value, (n) => (t(), p(z, {
				key: n.value,
				name: `filter-${e.label}`,
				value: n.value,
				label: n.label,
				count: n.count,
				checked: e.value === n.value,
				onChange: s[2] ||= (e) => d("change", e),
				onDone: s[3] ||= (e) => f.value = !1
			}, null, 8, [
				"name",
				"value",
				"label",
				"count",
				"checked"
			]))), 128))], 8, we)])) : (t(), w("label", Te, [T(h(e.label) + " ", 1), m("input", {
				"aria-label": e.label,
				type: e.type === "date" ? "date" : "search",
				multiple: !1,
				value: e.value,
				onCompositionstart: s[4] ||= (e) => i(b) ? b.value = !0 : b = !0,
				onCompositionend: x,
				onInput: C,
				onKeydown: s[5] ||= l(v((e) => f.value = !1, ["prevent"]), ["enter"])
			}, null, 40, Ee)])), m("div", De, [m("button", {
				type: "button",
				disabled: !g.value,
				onClick: E
			}, "清除此列", 8, Oe), m("button", {
				type: "button",
				class: "list-filter-primary",
				onClick: s[6] ||= (e) => f.value = !1
			}, "完成")])]),
			_: 1
		}, 8, [
			"label",
			"active",
			"summary",
			"open"
		]));
	}
}), ke = { class: "ui-col-check" }, Ae = [
	"aria-label",
	"checked",
	"onChange"
], je = { class: "em-source" }, Me = { class: "ui-row-actions em-row-actions" }, Ne = ["disabled", "onClick"], Pe = ["disabled", "onClick"], Fe = ["disabled", "aria-label"], Ie = ["disabled", "onClick"], Le = /* @__PURE__ */ e({
	__name: "EmailInventoryTable",
	props: {
		items: {},
		selected: {},
		columnWidths: {},
		tableWidth: {},
		busy: { type: Boolean },
		loading: { type: Boolean },
		error: {},
		openAction: {}
	},
	emits: [
		"toggle",
		"copy",
		"action",
		"update:openAction"
	],
	setup(e, { emit: i }) {
		let s = i, l = (e) => e.service_sync_error || e.note || e.disabled_reason || "", d = {
			available: "恢复可用",
			disabled: "停用",
			failed: "标失败"
		};
		function g(e) {
			return {
				available: "success",
				used: "active",
				pending_sync: "warning",
				replaced: "warning",
				failed: "danger"
			}[e || ""] || "neutral";
		}
		function y(e) {
			return {
				available: "success",
				used_unbound: "active",
				bound: "active",
				pending_sync: "warning",
				replaced: "warning",
				failed: "danger"
			}[e || ""] || "neutral";
		}
		function x(e) {
			let t = Y(e).text;
			return t.includes("缺少") ? "danger" : t.includes("已配置") ? "success" : "neutral";
		}
		function S(e) {
			return e.registered_account_id == null || !["bound", "replaced"].includes(e.usage_state || "") ? "" : e.usage_state === "replaced" ? `旧址关联 · 账号 #${e.registered_account_id}` : `账号 #${e.registered_account_id}`;
		}
		function E(e) {
			return {
				outlook: "#377dff",
				generic_api: "#7c5cf0",
				cloudflare_domain: "#e08a1e",
				icloud_hide: "#0e9aa7",
				email_butler: "#1f9d75"
			}[e] || "#98a2b3";
		}
		function D(e) {
			return Object.entries(d).filter(([t]) => t !== e.status);
		}
		function O(e, t) {
			s("update:openAction", null), s("action", e, t);
		}
		function k(e) {
			return e.last_activity_at || e.used_at || e.updated_at || e.created_at;
		}
		function A(e) {
			return `${e.used_at ? "最近使用" : e.last_activity_at ? "最近更新" : "导入时间"}：${oe(k(e))}${e.synced_at ? `\n同步：${oe(e.synced_at)}` : ""}`;
		}
		return (i, d) => (t(), w("table", {
			class: "ui-table ui-table--sticky-end em-table",
			style: b({ "--ui-table-width": `${e.tableWidth}px` })
		}, [
			m("colgroup", null, [(t(!0), w(u, null, r(e.columnWidths, (e, n) => (t(), w("col", {
				key: n,
				style: b({ width: `${e}px` })
			}, null, 4))), 128))]),
			a(i.$slots, "head"),
			m("tbody", null, [(t(!0), w(u, null, r(e.items, (i) => (t(), w("tr", {
				key: C(q)(i),
				class: f({ "is-selected": e.selected.has(C(q)(i)) })
			}, [
				m("td", ke, [m("input", {
					type: "checkbox",
					"aria-label": `选择邮箱 ${i.email}`,
					checked: e.selected.has(C(q)(i)),
					onChange: (e) => s("toggle", i, e.target.checked)
				}, null, 40, Ae)]),
				m("td", null, [o(I, {
					text: i.email,
					secondary: i.remote_label || void 0
				}, null, 8, ["text", "secondary"])]),
				m("td", null, [o(I, { text: C(U)[i.source] || i.source }, {
					default: n(() => [m("span", je, [m("i", {
						style: b({ background: E(i.source) }),
						"aria-hidden": "true"
					}, null, 4), T(h(C(U)[i.source] || i.source), 1)])]),
					_: 2
				}, 1032, ["text"])]),
				m("td", null, [o(I, { text: C(W)[i.status || ""] || i.status || "状态记录缺失" }, {
					default: n(() => [m("span", { class: f(["em-tone", `is-${g(i.status)}`]) }, [d[1] ||= m("i", { "aria-hidden": "true" }, null, -1), T(h(C(W)[i.status || ""] || i.status || "状态记录缺失"), 1)], 2)]),
					_: 2
				}, 1032, ["text"])]),
				m("td", null, [i.usage_detail ? (t(), p(V, {
					key: 0,
					"data-email-usage-detail": i.usage_state,
					label: C(G)[i.usage_state || i.status || ""] || i.usage_state || i.status || "状态记录缺失",
					secondary: S(i),
					title: i.usage_detail,
					tone: y(i.usage_state || i.status)
				}, {
					details: n(() => [T(h(i.usage_detail), 1)]),
					_: 2
				}, 1032, [
					"data-email-usage-detail",
					"label",
					"secondary",
					"title",
					"tone"
				])) : (t(), p(I, {
					key: 1,
					text: C(G)[i.usage_state || i.status || ""] || i.usage_state || i.status || "状态记录缺失",
					secondary: S(i)
				}, {
					default: n(() => [m("span", { class: f(["em-tone", `is-${y(i.usage_state || i.status)}`]) }, [d[2] ||= m("i", { "aria-hidden": "true" }, null, -1), T(h(C(G)[i.usage_state || i.status || ""] || i.usage_state || i.status || "状态记录缺失"), 1)], 2)]),
					_: 2
				}, 1032, ["text", "secondary"]))]),
				m("td", null, [o(V, {
					label: C(Y)(i).text,
					title: C(Y)(i).detail,
					tone: x(i)
				}, {
					details: n(() => [T(h(C(Y)(i).detail), 1)]),
					_: 2
				}, 1032, [
					"label",
					"title",
					"tone"
				])]),
				m("td", null, [o(V, _({ ref_for: !0 }, {
					label: C(se)(k(i)).text,
					secondary: C(se)(k(i)).secondary
				}, { title: A(i) }), {
					details: n(() => [T(h(A(i)), 1)]),
					_: 2
				}, 1040, ["title"])]),
				m("td", null, [l(i) ? (t(), p(V, {
					key: 0,
					"data-email-note": "",
					label: C(de)(i),
					title: l(i),
					tone: i.service_sync_error ? "danger" : "neutral"
				}, {
					details: n(() => [T(h(l(i)), 1)]),
					_: 2
				}, 1032, [
					"label",
					"title",
					"tone"
				])) : (t(), p(I, {
					key: 1,
					text: "—"
				}))]),
				m("td", null, [m("div", Me, [
					m("button", {
						class: "ui-link",
						disabled: e.busy,
						onClick: (e) => s("copy", i)
					}, "复制素材", 8, Ne),
					m("button", {
						class: "ui-link ui-link--danger",
						disabled: e.busy,
						onClick: (e) => s("action", i, "delete")
					}, "删除", 8, Pe),
					["replaced", "pending_sync"].includes(i.status || "") ? c("", !0) : (t(), p(C(H), {
						key: 0,
						open: e.openAction === C(q)(i),
						modal: !1,
						"onUpdate:open": (e) => s("update:openAction", e ? C(q)(i) : null)
					}, {
						default: n(() => [o(C(ie), { "as-child": "" }, {
							default: n(() => [m("button", {
								type: "button",
								class: "ui-link",
								disabled: e.busy,
								"aria-label": `更多邮箱操作 ${i.email}`
							}, "更多", 8, Fe)]),
							_: 2
						}, 1024), o(C(ae), null, {
							default: n(() => [o(C(re), {
								class: "em-row-menu",
								"aria-label": `${i.email} 的更多操作`,
								side: "bottom",
								align: "end",
								"side-offset": 6,
								"collision-padding": 10,
								"hide-when-detached": "",
								onOpenAutoFocus: d[0] ||= v(() => {}, ["prevent"])
							}, {
								default: n(() => [(t(!0), w(u, null, r(D(i), ([n, r]) => (t(), w("button", {
									key: n,
									type: "button",
									class: f({ "is-danger": n === "failed" }),
									disabled: e.busy,
									onClick: (e) => O(i, n)
								}, h(r), 11, Ie))), 128))]),
								_: 2
							}, 1032, ["aria-label"])]),
							_: 2
						}, 1024)]),
						_: 2
					}, 1032, ["open", "onUpdate:open"]))
				])])
			], 2))), 128)), e.items.length ? c("", !0) : (t(), p(ne, {
				key: 0,
				colspan: 9,
				loading: e.loading,
				error: e.error ? " " : "",
				"loading-title": "正在加载邮箱资源…",
				"error-title": "邮箱资源加载失败",
				title: "暂无邮箱资源",
				text: "调整筛选条件或导入新的邮箱资源。"
			}, null, 8, ["loading", "error"]))])
		], 4));
	}
}), Re = ["aria-busy"], ze = {
	key: 0,
	class: "ui-list-count"
}, Be = {
	key: 1,
	class: "ui-list-count",
	role: "status"
}, Ve = {
	key: 2,
	class: "em-bulk-actions",
	role: "group",
	"aria-label": "选中邮箱批量操作"
}, He = ["disabled"], Ue = ["disabled"], We = ["disabled"], Ge = ["disabled"], Ke = ["disabled"], qe = ["disabled"], Je = {
	key: 0,
	class: "ui-list-feedback is-error",
	role: "alert"
}, Ye = { class: "ui-col-check" }, Xe = [
	"checked",
	"indeterminate",
	"disabled"
], Ze = /* @__PURE__ */ e({
	__name: "EmailInventory",
	props: {
		owner: {},
		active: { type: Boolean },
		butlerLabel: {}
	},
	emits: ["localImport", "butlerImport"],
	setup(e, { emit: r }) {
		let i = e, a = r, l = i.owner.state, u = S(), d = S(null);
		s(() => i.active, (e) => {
			e || (d.value = null);
		});
		let f = !1;
		s([
			() => l.page,
			() => l.pageSize,
			() => Object.values(l.filters)
		], () => {
			f = !0;
		}), s(() => l.items, () => {
			f && u.value && (u.value.scrollTop = 0, f = !1);
		}, { flush: "post" });
		let p = te({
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
		}), g = y(() => l.items.filter((e) => l.selected.has(q(e))).length), _ = y(() => Object.entries(l.filters).filter(([e, t]) => t && (e !== "source" || t !== "all")).map(([e, t]) => ({
			key: e,
			label: `${{
				q: "邮箱",
				source: "类型",
				status: "状态",
				usedDate: "最近使用日期",
				usage: "使用情况"
			}[e]}：${e === "source" ? U[t] || t : e === "status" ? W[t] || t : e === "usage" && G[t] || t}`,
			removeLabel: e === "usedDate" ? "移除used_date筛选" : `移除${e}筛选`
		}))), v = y(() => Object.entries(U).filter(([e]) => e !== "all").map(([e, t]) => ({
			value: e,
			label: t,
			count: l.facets.source ? l.facets.source.find((t) => t.value === e)?.count ?? 0 : void 0
		}))), b = y(() => [.../* @__PURE__ */ new Set([
			...Object.keys(W),
			...(l.facets.status || []).map((e) => e.value),
			l.filters.status
		])].filter(Boolean).map((e) => ({
			value: e,
			label: W[e] || e,
			count: l.facets.status ? l.facets.status.find((t) => t.value === e)?.count ?? 0 : void 0
		}))), x = [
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
		];
		function E(e) {
			i.owner.updateFilters({ [e]: e === "source" ? "all" : "" });
		}
		return (r, i) => (t(), w("section", {
			class: "ui-list em-list em-inventory",
			"aria-label": "邮箱池",
			"aria-busy": C(l).loading
		}, [
			o(B, {
				class: "em-toolbar",
				filtered: _.value.length > 0
			}, {
				actions: n(() => [
					_.value.length ? (t(), w("button", {
						key: 0,
						class: "ui-link",
						onClick: i[4] ||= (t) => e.owner.resetFilters()
					}, "清除筛选")) : c("", !0),
					m("button", {
						class: "ui-button",
						disabled: C(l).busy || !C(l).items.length,
						onClick: i[5] ||= (t) => e.owner.copyPage()
					}, "复制当前页", 8, Ke),
					m("button", {
						class: "ui-button",
						"data-butler-opener": "",
						onClick: i[6] ||= (e) => a("butlerImport")
					}, h(e.butlerLabel), 1),
					m("button", {
						class: "ui-button ui-button--primary",
						onClick: i[7] ||= (e) => a("localImport")
					}, "导入邮箱"),
					m("button", {
						class: "ui-link",
						onClick: i[8] ||= (...e) => C(p).resetColumns && C(p).resetColumns(...e)
					}, "恢复列宽"),
					m("button", {
						class: "ui-button ui-refresh-button",
						disabled: C(l).loading,
						onClick: i[9] ||= (t) => e.owner.refresh()
					}, h(C(l).loading ? "刷新中…" : "刷新"), 9, qe)
				]),
				default: n(() => [
					C(l).selected.size ? (t(), w("span", ze, "已选 " + h(C(l).selected.size) + " 个邮箱", 1)) : c("", !0),
					C(l).pendingCommandId ? (t(), w("span", Be, "正在执行批量命令（命令 " + h(C(l).pendingCommandId) + "）", 1)) : c("", !0),
					C(l).selected.size ? (t(), w("div", Ve, [
						m("button", {
							class: "ui-button",
							disabled: C(l).busy,
							onClick: i[0] ||= (t) => e.owner.bulkStatus("available")
						}, "标记未使用", 8, He),
						m("button", {
							class: "ui-button",
							disabled: C(l).busy,
							onClick: i[1] ||= (t) => e.owner.bulkStatus("disabled")
						}, "停用选中", 8, Ue),
						m("button", {
							class: "ui-button",
							disabled: C(l).busy,
							onClick: i[2] ||= (t) => e.owner.bulkStatus("failed")
						}, "标失败", 8, We),
						m("button", {
							class: "ui-button ui-button--danger",
							disabled: C(l).busy,
							onClick: i[3] ||= (t) => e.owner.bulkDelete()
						}, "删除选中", 8, Ge)
					])) : c("", !0),
					o(L, {
						items: _.value,
						onRemove: E
					}, null, 8, ["items"])
				]),
				_: 1
			}, 8, ["filtered"]),
			C(l).error ? (t(), w("div", Je, [T(h(C(l).error) + " ", 1), m("button", {
				class: "ui-link",
				onClick: i[10] ||= (t) => e.owner.refresh()
			}, "重试")])) : c("", !0),
			m("div", {
				ref_key: "tableViewport",
				ref: u,
				class: "ui-table-scroll em-table-wrap",
				role: "region",
				tabindex: "0",
				"aria-label": "邮箱列表，可滚动",
				onScroll: i[36] ||= (e) => d.value = null
			}, [o(Le, {
				items: C(l).items,
				selected: C(l).selected,
				"column-widths": C(p).widths.value,
				"table-width": C(p).total.value,
				busy: C(l).busy,
				loading: C(l).loading,
				error: C(l).error,
				"open-action": d.value,
				"onUpdate:openAction": i[35] ||= (e) => d.value = e,
				onToggle: e.owner.toggle,
				onCopy: e.owner.copyRow,
				onAction: e.owner.rowAction
			}, {
				head: n(() => [m("thead", null, [m("tr", null, [
					m("th", Ye, [m("input", {
						type: "checkbox",
						"aria-label": "全选当前页邮箱资源",
						checked: !!C(l).items.length && g.value === C(l).items.length,
						indeterminate: g.value > 0 && g.value < C(l).items.length,
						disabled: !C(l).items.length,
						onChange: i[11] ||= (t) => e.owner.togglePage(t.target.checked)
					}, null, 40, Xe), o(R, {
						label: "选择",
						onStart: i[12] ||= (e) => C(p).resize(0, e),
						onNudge: i[13] ||= (e) => C(p).resizeWithKeyboard(0, e)
					})]),
					m("th", null, [o($, {
						label: "邮箱",
						value: C(l).filters.q,
						active: e.active,
						onChange: i[14] ||= (t) => e.owner.updateFilters({ q: t })
					}, null, 8, ["value", "active"]), o(R, {
						label: "邮箱",
						onStart: i[15] ||= (e) => C(p).resize(1, e),
						onNudge: i[16] ||= (e) => C(p).resizeWithKeyboard(1, e)
					})]),
					m("th", null, [o($, {
						label: "类型",
						value: C(l).filters.source,
						"empty-value": "all",
						options: v.value,
						active: e.active,
						onChange: i[17] ||= (t) => e.owner.updateFilters({ source: t })
					}, null, 8, [
						"value",
						"options",
						"active"
					]), o(R, {
						label: "类型",
						onStart: i[18] ||= (e) => C(p).resize(2, e),
						onNudge: i[19] ||= (e) => C(p).resizeWithKeyboard(2, e)
					})]),
					m("th", null, [o($, {
						label: "状态",
						value: C(l).filters.status,
						options: b.value,
						active: e.active,
						onChange: i[20] ||= (t) => e.owner.updateFilters({ status: t })
					}, null, 8, [
						"value",
						"options",
						"active"
					]), o(R, {
						label: "状态",
						onStart: i[21] ||= (e) => C(p).resize(3, e),
						onNudge: i[22] ||= (e) => C(p).resizeWithKeyboard(3, e)
					})]),
					m("th", null, [o($, {
						label: "使用情况",
						value: C(l).filters.usage,
						options: x,
						active: e.active,
						onChange: i[23] ||= (t) => e.owner.updateFilters({ usage: t })
					}, null, 8, ["value", "active"]), o(R, {
						label: "使用情况",
						onStart: i[24] ||= (e) => C(p).resize(4, e),
						onNudge: i[25] ||= (e) => C(p).resizeWithKeyboard(4, e)
					})]),
					m("th", null, [i[37] ||= T("凭证配置", -1), o(R, {
						label: "凭证配置",
						onStart: i[26] ||= (e) => C(p).resize(5, e),
						onNudge: i[27] ||= (e) => C(p).resizeWithKeyboard(5, e)
					})]),
					m("th", null, [o($, {
						label: "最近活动",
						type: "date",
						value: C(l).filters.usedDate,
						active: e.active,
						onChange: i[28] ||= (t) => e.owner.updateFilters({ usedDate: t })
					}, null, 8, ["value", "active"]), o(R, {
						label: "最近活动",
						onStart: i[29] ||= (e) => C(p).resize(6, e),
						onNudge: i[30] ||= (e) => C(p).resizeWithKeyboard(6, e)
					})]),
					m("th", null, [i[38] ||= T("备注 / 原因", -1), o(R, {
						label: "备注 / 原因",
						onStart: i[31] ||= (e) => C(p).resize(7, e),
						onNudge: i[32] ||= (e) => C(p).resizeWithKeyboard(7, e)
					})]),
					m("th", null, [i[39] ||= T("操作", -1), o(R, {
						label: "操作",
						onStart: i[33] ||= (e) => C(p).resize(8, e),
						onNudge: i[34] ||= (e) => C(p).resizeWithKeyboard(8, e)
					})])
				])])]),
				_: 1
			}, 8, [
				"items",
				"selected",
				"column-widths",
				"table-width",
				"busy",
				"loading",
				"error",
				"open-action",
				"onToggle",
				"onCopy",
				"onAction"
			])], 544),
			o(F, {
				compact: "",
				page: C(l).page,
				size: C(l).pageSize,
				total: C(l).total,
				busy: C(l).loading,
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
		], 8, Re));
	}
}), Qe = ["aria-busy"], $e = { class: "em-dialog-head" }, et = { class: "em-dialog-body" }, tt = {
	key: 0,
	class: "em-error",
	role: "alert"
}, nt = { class: "em-field" }, rt = ["value", "disabled"], it = ["value"], at = { class: "em-field" }, ot = [
	"value",
	"placeholder",
	"disabled"
], st = { class: "em-help" }, ct = {
	key: 1,
	class: "em-field"
}, lt = ["value", "disabled"], ut = {
	key: 2,
	class: "em-preview",
	"aria-label": "导入前检查"
}, dt = { class: "em-stats" }, ft = { key: 0 }, pt = { key: 1 }, mt = { class: "em-dialog-foot" }, ht = ["disabled"], gt = ["disabled"], _t = /* @__PURE__ */ e({
	__name: "EmailLocalImport",
	props: {
		owner: {},
		active: { type: Boolean }
	},
	setup(e) {
		let n = e, i = n.owner.state, a = S();
		return ce(a, () => i.open, () => n.active), (n, o) => (t(), w("dialog", {
			ref_key: "dialog",
			ref: a,
			class: "em-dialog",
			"data-email-local-import": "",
			"aria-labelledby": "emailLocalImportTitle",
			"aria-busy": C(i).busy || C(i).loading,
			onCancel: o[7] ||= v((t) => e.owner.close(), ["prevent"]),
			onClick: o[8] ||= (t) => t.target === a.value && e.owner.close()
		}, [
			m("div", $e, [o[9] ||= m("div", null, [m("h3", { id: "emailLocalImportTitle" }, "导入邮箱资源"), m("p", null, "手动补充本地库存；Outlook 和通用 API 保留原格式，Butler 类型每行粘贴一个完整 iCloud HME 地址。")], -1), m("button", {
				class: "em-button",
				"aria-label": "关闭邮箱导入",
				onClick: o[0] ||= (t) => e.owner.close()
			}, "关闭")]),
			m("div", et, [
				C(i).error ? (t(), w("p", tt, h(C(i).error), 1)) : c("", !0),
				m("label", nt, [o[10] ||= T("导入类型", -1), m("select", {
					"aria-label": "导入类型",
					value: C(i).source,
					disabled: C(i).busy,
					onChange: o[1] ||= (t) => e.owner.update({ source: t.target.value })
				}, [(t(!0), w(u, null, r(C(X), (e, n) => (t(), w("option", {
					key: n,
					value: n
				}, h(e.label), 9, it))), 128))], 40, rt)]),
				o[16] ||= m("p", { class: "em-help" }, "注册任务只领取本地可用库存；Butler 导入会交接原地址，不自动生成邮箱。", -1),
				m("label", at, [o[11] ||= T("邮箱资源", -1), m("textarea", {
					"aria-label": "邮箱资源",
					value: C(i).text,
					placeholder: C(X)[C(i).source].placeholder,
					disabled: C(i).busy,
					onInput: o[2] ||= (t) => e.owner.update({ text: t.target.value })
				}, null, 40, ot)]),
				m("p", st, h(C(X)[C(i).source].hint), 1),
				C(i).source === "generic_api" ? (t(), w("label", ct, [
					o[12] ||= T("批次有效期（可选）", -1),
					m("input", {
						"aria-label": "批次有效期",
						type: "text",
						value: C(i).expiresAt,
						disabled: C(i).busy,
						placeholder: "2026-12-01T12:00:00+08:00",
						onInput: o[3] ||= (t) => e.owner.update({ expiresAt: t.target.value })
					}, null, 40, lt),
					o[13] ||= m("small", null, "只补充未在第三字段填写有效期的通用 API 邮箱；留空保留旧两段格式，不会推算有效期。", -1)
				])) : c("", !0),
				C(i).preview ? (t(), w("section", ut, [
					o[15] ||= m("strong", null, "导入前检查", -1),
					m("div", dt, [(t(!0), w(u, null, r([
						["输入行数", C(i).preview.total_lines],
						["可解析", C(i).preview.valid],
						["可新增", C(i).preview.new],
						["已存在", C(i).preview.existing],
						["输入重复", C(i).preview.duplicate_in_input],
						["无效行", C(i).preview.invalid]
					], (e) => (t(), w("div", { key: String(e[0]) }, [m("strong", null, h(e[1] || 0), 1), m("span", null, h(e[0]), 1)]))), 128))]),
					C(i).preview.extra_fields ? (t(), w("p", ft, "检测到 " + h(C(i).preview.extra_fields) + " 个多余字段，导入时会忽略。", 1)) : c("", !0),
					C(i).preview.invalid_rows?.length ? (t(), w("details", pt, [o[14] ||= m("summary", null, "无效行详情", -1), (t(!0), w(u, null, r(C(i).preview.invalid_rows, (e) => (t(), w("p", { key: e.line }, "第 " + h(e.line) + " 行：" + h(e.reason), 1))), 128))])) : c("", !0)
				])) : c("", !0)
			]),
			m("div", mt, [
				m("button", {
					class: "em-button",
					onClick: o[4] ||= (t) => e.owner.close()
				}, "取消"),
				m("button", {
					class: "em-button",
					disabled: C(i).loading || C(i).busy,
					onClick: o[5] ||= (t) => e.owner.preview()
				}, h(C(i).loading ? "解析中…" : "解析预览"), 9, ht),
				m("button", {
					class: "em-button em-primary",
					"data-local-submit": "",
					disabled: C(i).busy || C(i).loading || !C(i).text.trim() || !!C(i).preview && !C(i).preview.new,
					onClick: o[6] ||= (t) => e.owner.submit()
				}, h(C(i).busy ? "正在导入…" : "导入到邮箱池"), 9, gt)
			])
		], 40, Qe));
	}
}), vt = ["aria-busy"], yt = { class: "em-dialog-head" }, bt = { id: "emailButlerImportDescription" }, xt = { class: "em-dialog-body" }, St = {
	key: 0,
	class: "em-dialog-fields"
}, Ct = { class: "em-field" }, wt = ["value", "disabled"], Tt = ["value"], Et = { class: "em-field" }, Dt = ["value", "disabled"], Ot = {
	key: 1,
	class: "em-error",
	role: "alert"
}, kt = {
	key: 2,
	role: "status",
	"aria-live": "polite"
}, At = {
	key: 3,
	class: "em-preview",
	"aria-label": "Butler 导入结果"
}, jt = ["max", "value"], Mt = { class: "em-stats" }, Nt = {
	role: "status",
	"aria-live": "polite"
}, Pt = { class: "em-help em-preserve-lines" }, Ft = { key: 1 }, It = { key: 2 }, Lt = { key: 3 }, Rt = { class: "em-dialog-foot" }, zt = ["disabled"], Bt = ["disabled"], Vt = ["disabled"], Ht = ["disabled"], Ut = /* @__PURE__ */ e({
	__name: "EmailButlerImport",
	props: {
		owner: {},
		active: { type: Boolean }
	},
	setup(e) {
		let i = e, a = i.owner.state, s = S();
		ce(s, () => a.open, () => i.active);
		let l = y(() => Number(a.batch?.imported || 0) + Number(a.batch?.skipped || 0) + Number(a.batch?.failed || 0) + Number(a.batch?.unknown || 0)), d = y(() => i.active && !!a.request && !a.open && ![
			"completed",
			"succeeded",
			"done",
			"cancelled"
		].includes(a.batch?.status || ""));
		return (i, f) => (t(), w(u, null, [d.value ? (t(), w("button", {
			key: 0,
			class: "em-recovery em-button",
			"aria-label": "查看 Butler 导入进度",
			onClick: f[0] ||= (t) => e.owner.open()
		}, h(C(a).batch ? `Butler 导入${e.owner.isRunning.value ? "中" : "结果"} · 已导入 ${C(a).batch.imported || 0} / ${C(a).batch.total || 0} · 查看进度` : "Butler 导入请求响应缺失 · 查看进度"), 1)) : c("", !0), m("dialog", {
			ref_key: "dialog",
			ref: s,
			class: "em-dialog",
			"data-email-butler-import": "",
			"aria-labelledby": "emailButlerImportTitle",
			"aria-describedby": "emailButlerImportDescription",
			"aria-busy": C(a).busy || C(a).polling,
			onCancel: f[10] ||= v((t) => e.owner.close(), ["prevent"]),
			onClick: f[11] ||= (t) => t.target === s.value && e.owner.close()
		}, [
			m("div", yt, [m("div", null, [f[12] ||= m("h3", { id: "emailButlerImportTitle" }, "从 Butler 导入邮箱", -1), m("p", bt, h(C(a).request ? "导入进度会自动保存，可随时关闭窗口。" : "从 Butler 分配长期租用的邮箱，加入本地库存后使用。"), 1)]), m("button", {
				class: "em-button",
				"aria-label": "关闭 Butler 导入窗口",
				onClick: f[1] ||= (t) => e.owner.close()
			}, "关闭")]),
			m("div", xt, [
				C(a).request ? c("", !0) : (t(), w("div", St, [
					m("label", Ct, [f[13] ||= T("邮箱类型", -1), m("select", {
						"aria-label": "Butler 邮箱类型",
						value: C(a).filters.provider,
						disabled: C(a).storageError || C(a).busy,
						onChange: f[2] ||= (t) => e.owner.changeFilters({ provider: t.target.value })
					}, [(t(!0), w(u, null, r(C(a).providers, (e) => (t(), w("option", {
						key: e.value,
						value: e.value
					}, h(e.label), 9, Tt))), 128))], 40, wt)]),
					m("label", Et, [f[14] ||= T("导入数量", -1), m("input", {
						"aria-label": "Butler 导入数量",
						type: "number",
						min: "1",
						step: "1",
						inputmode: "numeric",
						value: C(a).filters.count,
						disabled: C(a).storageError || C(a).busy,
						onInput: f[3] ||= (t) => e.owner.changeFilters({ count: Number(t.target.value) })
					}, null, 40, Dt)]),
					f[15] ||= m("p", { class: "em-help" }, "不足时按预览可用数量导入，确认后由 Butler 分配完整地址。", -1)
				])),
				C(a).error ? (t(), w("p", Ot, h(C(a).error), 1)) : c("", !0),
				C(a).request ? c("", !0) : (t(), w("p", kt, h(C(a).previewing ? "正在查询当前可用数量…" : e.owner.availability.value), 1)),
				C(a).request ? (t(), w("section", At, [
					m("h4", null, h(e.owner.batchTitle.value), 1),
					C(a).batch ? (t(), w(u, { key: 0 }, [
						m("progress", {
							max: Math.max(Number(C(a).batch.total || 0), 1),
							value: Math.min(l.value, Number(C(a).batch.total || 0)),
							"aria-label": "邮箱导入进度"
						}, null, 8, jt),
						m("div", Mt, [(t(!0), w(u, null, r([
							["已导入", C(a).batch.imported],
							["待处理", C(a).batch.pending],
							["租用中", C(a).batch.submitting],
							["已跳过", C(a).batch.skipped],
							["失败", Number(C(a).batch.failed || 0) + Number(C(a).batch.unknown || 0)]
						], (e) => (t(), w("div", { key: String(e[0]) }, [m("strong", null, h(e[1] || 0), 1), m("span", null, h(e[0]), 1)]))), 128))]),
						m("p", Nt, "已处理 " + h(l.value) + " / " + h(C(a).batch.total || 0) + " 个，本次请求 " + h(C(a).batch.requested || 0) + " 个。", 1)
					], 64)) : c("", !0),
					o(V, {
						label: C(ue)(e.owner.batchTitle.value),
						title: e.owner.batchDetails.value,
						tone: C(a).batch?.status === "cancelled" ? "neutral" : C(a).batch?.failed ? "warning" : "active"
					}, {
						details: n(() => [T(h(e.owner.batchDetails.value), 1)]),
						_: 1
					}, 8, [
						"label",
						"title",
						"tone"
					]),
					m("p", Pt, h(C(a).batch?.status === "cancelled" ? "已停止后续导入，原结果与租约保留。" : e.owner.isRunning.value || C(a).resumePending ? "可以关闭窗口，导入会在后台继续。" : C(a).batch?.can_retry ? "可继续原批次处理剩余邮箱，已导入的邮箱会保留。" : "已保存原导入记录。"), 1),
					C(a).request.filters ? (t(), w("small", Ft, "来源：" + h(C(Z).find((e) => e.value === C(a).request?.filters?.provider)?.label || C(a).request.filters.provider) + " · 原请求数量 " + h(C(a).request.filters.count), 1)) : c("", !0),
					C(a).batch ? (t(), w("small", It, "批次：" + h(C(a).batch.batch_id), 1)) : c("", !0),
					C(a).request ? (t(), w("small", Lt, "原请求：" + h(C(a).request.request_id), 1)) : c("", !0)
				])) : c("", !0)
			]),
			m("div", Rt, [
				m("button", {
					class: "em-button",
					onClick: f[4] ||= (t) => e.owner.close()
				}, h(e.owner.isRunning.value || C(a).resumePending ? "关闭，后台继续" : "关闭"), 1),
				e.owner.canCancel.value ? (t(), w("button", {
					key: 0,
					class: "em-button em-danger",
					disabled: C(a).busy,
					onClick: f[5] ||= (t) => e.owner.cancel()
				}, h(C(a).busy ? "正在终止…" : "终止批次"), 9, zt)) : c("", !0),
				e.owner.canReset.value ? (t(), w("button", {
					key: 1,
					class: "em-button",
					disabled: C(a).busy || C(a).polling,
					onClick: f[6] ||= (t) => e.owner.reset()
				}, "新建导入", 8, Bt)) : c("", !0),
				C(a).request ? e.owner.canRetry.value ? (t(), w("button", {
					key: 3,
					class: "em-button em-primary",
					onClick: f[9] ||= (t) => e.owner.retry()
				}, h(C(a).batch ? "继续原批次" : "重试原请求"), 1)) : c("", !0) : (t(), w(u, { key: 2 }, [m("button", {
					class: "em-button",
					disabled: C(a).busy || C(a).previewing || C(a).storageError,
					onClick: f[7] ||= (t) => e.owner.preview()
				}, "刷新可用数量", 8, Vt), m("button", {
					class: "em-button em-primary",
					disabled: C(a).busy || C(a).previewing || C(a).storageError || !C(a).preview?.selected,
					onClick: f[8] ||= (t) => e.owner.apply()
				}, h(C(a).preview?.selected ? `开始导入 ${C(a).preview.selected} 个` : "开始导入"), 9, Ht)], 64))
			])
		], 40, vt)], 64));
	}
}), Wt = { class: "em-page" }, Gt = /* @__PURE__ */ e({
	__name: "EmailPageShell",
	props: {
		api: {},
		deps: {},
		initialView: {},
		initialVisible: { type: Boolean }
	},
	setup(e, { expose: n }) {
		let r = e, i = S(r.initialVisible || !1), a = S(!document.hidden), s = me(r.api, r.deps), c = {
			...r.deps,
			async onInventoryChanged() {
				s.refresh(), await r.deps.onInventoryChanged();
			}
		}, l = he(r.api, c), u = Se(r.api, c, { storage: {
			getItem: (e) => localStorage.getItem(e),
			setItem: (e, t) => localStorage.setItem(e, t),
			removeItem: (e) => localStorage.removeItem(e)
		} }), d = y(() => u.state.request ? u.isRunning.value ? `Butler 导入中 · ${u.state.batch?.imported || 0}/${u.state.batch?.total || 0}` : "查看 Butler 导入" : "从 Butler 导入");
		function f() {
			let e = i.value && a.value;
			s.setActive(e), l.setActive(e), u.setActive(e);
		}
		function p() {
			l.close(), u.close();
		}
		function m(e) {}
		function h(e) {
			i.value !== e && (i.value = e, e || p(), f());
		}
		async function _(e) {
			l.open(e || ([
				"outlook",
				"generic_api",
				"email_butler"
			].includes(s.state.filters.source) ? s.state.filters.source : "outlook"));
		}
		async function v() {
			await u.open();
		}
		function b() {
			a.value = !document.hidden, f();
		}
		return document.addEventListener("visibilitychange", b), f(), g(() => {
			document.removeEventListener("visibilitychange", b), s.dispose(), l.dispose(), u.dispose();
		}), n({
			setView: m,
			setVisible: h,
			refreshInventory: s.refresh,
			openImport: _,
			openButlerImport: v,
			closeDialogs: p
		}), (e, n) => (t(), w("div", Wt, [
			o(Ze, {
				owner: C(s),
				active: i.value && a.value,
				"butler-label": d.value,
				onLocalImport: n[0] ||= (e) => _(),
				onButlerImport: v
			}, null, 8, [
				"owner",
				"active",
				"butler-label"
			]),
			o(_t, {
				owner: C(l),
				active: i.value && a.value
			}, null, 8, ["owner", "active"]),
			o(Ut, {
				owner: C(u),
				active: i.value && a.value
			}, null, 8, ["owner", "active"])
		]));
	}
});
// src/api/email.ts
function Kt(e = (e, t) => k(e, t, e.startsWith("/api/bulk-mutations/") || e === "/api/outlook/status-bulk" || e === "/api/outlook/delete-bulk" ? N : le)) {
	let t = (t, n) => e(t, { signal: n }), n = (t, n, r) => e(t, {
		method: "POST",
		headers: { "Content-Type": "application/json" },
		body: JSON.stringify(n),
		...r ? { signal: r } : {}
	});
	return {
		async inventory({ page: e, pageSize: n, filters: r }, i) {
			let { source: a, q: o, status: s, usedDate: c, usage: l } = r, u = new URLSearchParams({
				paged: "1",
				page: String(e),
				page_size: String(n),
				source: a,
				q: o,
				status: s,
				used_date: c,
				usage: String(l || "")
			}), d = await t(`/api/outlook?${u}`, i);
			return {
				items: d.items || [],
				total: Math.max(0, Number(d.total) || 0),
				facets: d.facets || {}
			};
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
		bulkStatus: async (t, n) => M(await j(e, "/api/outlook/status-bulk", t, n), "email", "update"),
		delete: (e) => n("/api/outlook/delete", e),
		bulkDelete: async (t, n) => M(await j(e, "/api/outlook/delete-bulk", t, n), "email", "delete"),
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
function qt(e, t) {
	let n = x(Gt, {
		api: Kt(),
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
export { qt as mountEmail };
