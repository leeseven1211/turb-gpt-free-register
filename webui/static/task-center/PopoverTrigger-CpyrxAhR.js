import { A as e, B as t, C as n, D as r, E as i, F as a, G as o, H as s, I as c, J as l, M as u, N as d, O as f, P as p, Q as m, R as h, S as g, T as _, U as v, V as y, W as b, X as x, Y as S, Z as C, _ as w, at as T, ct as E, d as ee, dt as te, et as D, f as O, g as k, it as A, j as ne, k as j, l as re, m as M, nt as ie, ot as ae, p as oe, pt as se, q as ce, rt as le, st as N, tt as ue, u as de, ut as fe, v as pe, w as P } from "./_plugin-vue_export-helper-CBsH_ZoE.js";
// ../../../../../code/personal/gpt/turb-gpt-free-register/frontend/node_modules/reka-ui/dist/shared/createContext.js
function me(e, t) {
	let n = typeof e == "string" && !t ? `${e}Context` : t, i = Symbol(n);
	return [(t) => {
		let n = r(i, t);
		if (n || n === null) return n;
		throw Error(`Injection \`${i.toString()}\` not found. Component must be used within ${Array.isArray(e) ? `one of the following components: ${e.join(", ")}` : `\`${e}\``}`);
	}, (e) => (c(i, e), e)];
}
// ../../../../../code/personal/gpt/turb-gpt-free-register/frontend/node_modules/reka-ui/dist/shared/getActiveElement.js
function F() {
	let e = document.activeElement;
	if (e == null) return null;
	for (; e != null && e.shadowRoot != null && e.shadowRoot.activeElement != null;) e = e.shadowRoot.activeElement;
	return e;
}
// ../../../../../code/personal/gpt/turb-gpt-free-register/frontend/node_modules/reka-ui/dist/shared/handleAndDispatchCustomEvent.js
function he(e, t, n) {
	let r = n.originalEvent.target, i = new CustomEvent(e, {
		bubbles: !1,
		cancelable: !0,
		detail: n
	});
	t && r.addEventListener(e, t, { once: !0 }), r.dispatchEvent(i);
}
// ../../../../../code/personal/gpt/turb-gpt-free-register/frontend/node_modules/@vueuse/shared/dist/index.js
function ge(e, t) {
	return S() ? (C(e, t), !0) : !1;
}
function _e(e) {
	let t = !1, n, r = l(!0);
	return ((...i) => (t ||= (n = r.run(() => e(...i)), !0), n));
}
var I = typeof window < "u" && typeof document < "u";
typeof WorkerGlobalScope < "u" && globalThis instanceof WorkerGlobalScope;
var ve = (e) => e !== void 0, ye = Object.prototype.toString, be = (e) => ye.call(e) === "[object Object]", xe = /* #__PURE__ */ Se();
function Se() {
	var e, t;
	return I && !!((e = window) != null && (e = e.navigator) != null && e.userAgent) && (/iP(?:ad|hone|od)/.test(window.navigator.userAgent) || ((t = window) == null || (t = t.navigator) == null ? void 0 : t.maxTouchPoints) > 2 && /iPad|Macintosh/.test(window?.navigator.userAgent));
}
function Ce(e) {
	return Array.isArray(e) ? e : [e];
}
function we(e) {
	return e || P();
}
function Te(e) {
	if (!I) return e;
	let t = 0, n, r, i = () => {
		--t, r && t <= 0 && (r.stop(), n = void 0, r = void 0);
	};
	return ((...a) => (t += 1, r || (r = l(!0), n = r.run(() => e(...a))), ge(i), n));
}
function Ee(e) {
	return x(e) ? m(new Proxy({}, {
		get(t, n, r) {
			return N(Reflect.get(e.value, n, r));
		},
		set(t, n, r) {
			return x(e.value[n]) && !x(r) ? e.value[n].value = r : e.value[n] = r, !0;
		},
		deleteProperty(t, n) {
			return Reflect.deleteProperty(e.value, n);
		},
		has(t, n) {
			return Reflect.has(e.value, n);
		},
		ownKeys() {
			return Object.keys(e.value);
		},
		getOwnPropertyDescriptor() {
			return {
				enumerable: !0,
				configurable: !0
			};
		}
	})) : m(e);
}
function De(e) {
	return Ee(M(e));
}
function Oe(e, ...t) {
	let n = t.flat(), r = n[0];
	return De(() => Object.fromEntries(typeof r == "function" ? Object.entries(A(e)).filter(([e, t]) => !r(T(t), e)) : Object.entries(A(e)).filter((e) => !n.includes(e[0]))));
}
function ke(e, t) {
	we(t) && ne(e, t);
}
function Ae(e, t, n) {
	return s(e, t, {
		...n,
		immediate: !0
	});
}
// ../../../../../code/personal/gpt/turb-gpt-free-register/frontend/node_modules/@vueuse/core/dist/index.js
var je = I ? window : void 0;
I && window.document, I && window.navigator, I && window.location;
function Me(e) {
	let t = T(e);
	return t?.$el ?? t;
}
function Ne(...e) {
	let t = (e, t, n, r) => (e.addEventListener(t, n, r), () => e.removeEventListener(t, n, r)), n = M(() => {
		let t = Ce(T(e[0])).filter((e) => e != null);
		return t.every((e) => typeof e != "string") ? t : void 0;
	});
	return Ae(() => [
		n.value?.map((e) => Me(e)) ?? [je].filter((e) => e != null),
		Ce(T(n.value ? e[1] : e[0])),
		Ce(N(n.value ? e[2] : e[1])),
		T(n.value ? e[3] : e[2])
	], ([e, n, r, i], a, o) => {
		if (!e?.length || !n?.length || !r?.length) return;
		let s = be(i) ? { ...i } : i, c = e.flatMap((e) => n.flatMap((n) => r.map((r) => t(e, n, r, s))));
		o(() => {
			c.forEach((e) => e());
		});
	}, { flush: "post" });
}
function Pe() {
	let e = ie(!1), t = P();
	return t && u(() => {
		e.value = !0;
	}, t), e;
}
function Fe(e) {
	return typeof e == "function" ? e : typeof e == "string" ? (t) => t.key === e : Array.isArray(e) ? (t) => e.includes(t.key) : () => !0;
}
function Ie(...e) {
	let t, n, r = {};
	e.length === 3 ? (t = e[0], n = e[1], r = e[2]) : e.length === 2 ? typeof e[1] == "object" ? (t = !0, n = e[0], r = e[1]) : (t = e[0], n = e[1]) : (t = !0, n = e[0]);
	let { target: i = je, eventName: a = "keydown", passive: o = !1, dedupe: s = !1 } = r, c = Fe(t);
	return Ne(i, a, (e) => {
		e.repeat && T(s) || c(e) && n(e);
	}, o);
}
function Le(e) {
	return JSON.parse(JSON.stringify(e));
}
function Re(t, n, r, i = {}) {
	var a, o;
	let { clone: c = !1, passive: l = !1, eventName: u, deep: d = !1, defaultValue: f, shouldEmit: p } = i, m = P(), h = r || m?.emit || (m == null || (a = m.$emit) == null ? void 0 : a.bind(m)) || (m == null || (o = m.proxy) == null || (o = o.$emit) == null ? void 0 : o.bind(m?.proxy)), g = u;
	n ||= "modelValue", g ||= `update:${n.toString()}`;
	let _ = (e) => c ? typeof c == "function" ? c(e) : Le(e) : e, v = () => ve(t[n]) ? _(t[n]) : f, y = (e) => {
		p ? p(e) && h(g, e) : h(g, e);
	};
	if (l) {
		let r = D(v()), i = !1;
		return s(() => t[n], (t) => {
			i || (i = !0, r.value = _(t), e(() => i = !1));
		}), s(r, (e) => {
			!i && (e !== t[n] || d) && y(e);
		}, { deep: d }), r;
	}
	return M({
		get() {
			return v();
		},
		set(e) {
			y(e);
		}
	});
}
// ../../../../../code/personal/gpt/turb-gpt-free-register/frontend/node_modules/reka-ui/dist/shared/renderSlotFragments.js
function ze(e) {
	return e ? e.flatMap((e) => e.type === ee ? ze(e.children) : [e]) : [];
}
// ../../../../../code/personal/gpt/turb-gpt-free-register/frontend/node_modules/reka-ui/dist/ConfigProvider/ConfigProvider.js
var [Be, Ve] = /*#__PURE__*/ me("ConfigProvider"), He = /* @__PURE__ */ new WeakMap();
function Ue(e, t) {
	let n = He.get(e);
	n || (n = {
		owners: /* @__PURE__ */ new Set(),
		original: e.body.style.pointerEvents
	}, He.set(e, n)), n.owners.add(t), e.body.style.pointerEvents = "none";
}
function We(e, t) {
	let n = He.get(e);
	n?.owners.delete(t) && n.owners.size === 0 && (He.delete(e), e.body.style.pointerEvents = n.original);
}
// ../../../../../code/personal/gpt/turb-gpt-free-register/frontend/node_modules/defu/dist/defu.mjs
function Ge(e) {
	if (typeof e != "object" || !e) return !1;
	let t = Object.getPrototypeOf(e);
	return t !== null && t !== Object.prototype && Object.getPrototypeOf(t) !== null || Symbol.iterator in e ? !1 : Symbol.toStringTag in e ? Object.prototype.toString.call(e) === "[object Module]" : !0;
}
function Ke(e, t, n = ".", r) {
	if (!Ge(t)) return Ke(e, {}, n, r);
	let i = { ...t };
	for (let t of Object.keys(e)) {
		if (t === "__proto__" || t === "constructor") continue;
		let a = e[t];
		a != null && (r && r(i, t, a, n) || (i[t] = Array.isArray(a) && Array.isArray(i[t]) ? [...a, ...i[t]] : Ge(a) && Ge(i[t]) ? Ke(a, i[t], (n ? `${n}.` : "") + t.toString(), r) : a));
	}
	return i;
}
function qe(e) {
	return (...t) => t.reduce((t, n) => Ke(t, n, "", e), {});
}
var Je = qe(), Ye = Symbol("useBodyScrollLock"), Xe = Te(() => {
	let t = D(/* @__PURE__ */ new Map()), n = D(), r = M(() => {
		for (let e of t.value.values()) if (e) return !0;
		return !1;
	}), i = Be({ scrollBody: D(!0) }), a = null, o = () => {
		document.body.style.paddingRight = "", document.body.style.marginRight = "", We(document, Ye), document.documentElement.style.removeProperty("--scrollbar-width"), document.body.style.overflow = n.value ?? "", xe && a?.(), n.value = void 0;
	};
	return s(r, (t, s) => {
		if (!I) return;
		if (!t) {
			s && o();
			return;
		}
		n.value === void 0 && (n.value = document.body.style.overflow);
		let c = window.innerWidth - document.documentElement.clientWidth, l = {
			padding: c,
			margin: 0
		}, u = i.scrollBody?.value ? typeof i.scrollBody.value == "object" ? Je({
			padding: i.scrollBody.value.padding === !0 ? c : i.scrollBody.value.padding,
			margin: i.scrollBody.value.margin === !0 ? c : i.scrollBody.value.margin
		}, l) : l : {
			padding: 0,
			margin: 0
		};
		c > 0 && (document.body.style.paddingRight = typeof u.padding == "number" ? `${u.padding}px` : String(u.padding), document.body.style.marginRight = typeof u.margin == "number" ? `${u.margin}px` : String(u.margin), document.documentElement.style.setProperty("--scrollbar-width", `${c}px`), document.body.style.overflow = "hidden"), xe && (a = Ne(document, "touchmove", (e) => $e(e), { passive: !1 })), e(() => {
			r.value && (Ue(document, Ye), document.body.style.overflow = "hidden");
		});
	}, {
		immediate: !0,
		flush: "sync"
	}), t;
});
function Ze(e) {
	let t = Math.random().toString(36).substring(2, 7), n = Xe();
	n.value.set(t, e ?? !1);
	let r = M({
		get: () => n.value.get(t) ?? !1,
		set: (e) => n.value.set(t, e)
	});
	return ke(() => {
		n.value.delete(t);
	}), r;
}
function Qe(e) {
	let t = window.getComputedStyle(e);
	if (t.overflowX === "scroll" || t.overflowY === "scroll" || t.overflowX === "auto" && e.clientWidth < e.scrollWidth || t.overflowY === "auto" && e.clientHeight < e.scrollHeight) return !0;
	{
		let t = e.parentNode;
		return !(t instanceof Element) || t.tagName === "BODY" ? !1 : Qe(t);
	}
}
function $e(e) {
	let t = e || window.event, n = t.target;
	return n instanceof Element && Qe(n) ? !1 : t.touches.length > 1 || (t.preventDefault && t.cancelable && t.preventDefault(), !1);
}
// ../../../../../code/personal/gpt/turb-gpt-free-register/frontend/node_modules/reka-ui/dist/shared/useDirection.js
function et(e) {
	let t = Be({ dir: D("ltr") });
	return M(() => e?.value || t.dir?.value || "ltr");
}
// ../../../../../code/personal/gpt/turb-gpt-free-register/frontend/node_modules/reka-ui/dist/shared/useEmitAsProps.js
function tt(e) {
	let t = P(), n = t?.type.emits, r = {};
	return n?.length || console.warn(`No emitted event found. Please check component: ${t?.type.__name}`), n?.forEach((t) => {
		r[se(E(t))] = (...n) => e(t, ...n);
	}), r;
}
// ../../../../../code/personal/gpt/turb-gpt-free-register/frontend/node_modules/reka-ui/dist/shared/useFocusGuards.js
var nt = 0;
function rt() {
	v((e) => {
		if (!I) return;
		let t = document.querySelectorAll("[data-reka-focus-guard]");
		document.body.insertAdjacentElement("afterbegin", t[0] ?? it()), document.body.insertAdjacentElement("beforeend", t[1] ?? it()), nt++, e(() => {
			nt === 1 && document.querySelectorAll("[data-reka-focus-guard]").forEach((e) => e.remove()), nt--;
		});
	});
}
function it() {
	let e = document.createElement("span");
	return e.setAttribute("data-reka-focus-guard", ""), e.tabIndex = 0, e.style.outline = "none", e.style.opacity = "0", e.style.position = "fixed", e.style.pointerEvents = "none", e;
}
// ../../../../../code/personal/gpt/turb-gpt-free-register/frontend/node_modules/reka-ui/dist/shared/useForwardExpose.js
function L() {
	let e = P(), t = D(), n = M(() => r());
	p(() => {
		n.value !== r() && ae(t);
	});
	function r() {
		return t.value && "$el" in t.value && ["#text", "#comment"].includes(t.value.$el.nodeName) ? t.value.$el.nextElementSibling : Me(t);
	}
	let i = Object.assign({}, e.exposed), a = {};
	for (let t in e.props) Object.defineProperty(a, t, {
		enumerable: !0,
		configurable: !0,
		get: () => e.props[t]
	});
	if (Object.keys(i).length > 0) for (let e in i) Object.defineProperty(a, e, {
		enumerable: !0,
		configurable: !0,
		get: () => i[e]
	});
	Object.defineProperty(a, "$el", {
		enumerable: !0,
		configurable: !0,
		get: () => e.vnode.el
	}), e.exposed = a;
	function o(n) {
		if (t.value = n, n && (Object.defineProperty(a, "$el", {
			enumerable: !0,
			configurable: !0,
			get: () => n instanceof Element ? n : n.$el
		}), !(n instanceof Element) && !Object.hasOwn(n, "$el"))) {
			let t = n.$.exposed, r = Object.assign({}, a);
			for (let e in t) Object.defineProperty(r, e, {
				enumerable: !0,
				configurable: !0,
				get: () => t[e]
			});
			e.exposed = r;
		}
	}
	return {
		forwardRef: o,
		currentRef: t,
		currentElement: n
	};
}
// ../../../../../code/personal/gpt/turb-gpt-free-register/frontend/node_modules/reka-ui/dist/shared/useForwardProps.js
function at(e) {
	let t = P(), n = Object.keys(t?.type.props ?? {}).reduce((e, n) => {
		let r = (t?.type.props[n]).default;
		return r !== void 0 && (e[n] = r), e;
	}, {}), r = le(e);
	return M(() => {
		let e = {}, i = t?.vnode.props ?? {};
		return Object.keys(i).forEach((t) => {
			e[E(t)] = i[t];
		}), Object.keys({
			...n,
			...e
		}).reduce((e, t) => (r.value[t] !== void 0 && (e[t] = r.value[t]), e), {});
	});
}
// ../../../../../code/personal/gpt/turb-gpt-free-register/frontend/node_modules/reka-ui/dist/shared/useForwardPropsEmits.js
function ot(e, t) {
	let n = at(e), r = t ? tt(t) : {};
	return M(() => ({
		...n.value,
		...r
	}));
}
// ../../../../../code/personal/gpt/turb-gpt-free-register/frontend/node_modules/aria-hidden/dist/es2015/index.js
var st = function(e) {
	return typeof document > "u" ? null : (Array.isArray(e) ? e[0] : e).ownerDocument.body;
}, ct = /* @__PURE__ */ new WeakMap(), lt = /* @__PURE__ */ new WeakMap(), ut = {}, dt = 0, ft = function(e) {
	return e && (e.host || ft(e.parentNode));
}, pt = function(e, t) {
	return t.map(function(t) {
		if (e.contains(t)) return t;
		var n = ft(t);
		return n && e.contains(n) ? n : (console.error("aria-hidden", t, "in not contained inside", e, ". Doing nothing"), null);
	}).filter(function(e) {
		return !!e;
	});
}, mt = function(e, t, n, r) {
	var i = pt(t, Array.isArray(e) ? e : [e]);
	ut[n] || (ut[n] = /* @__PURE__ */ new WeakMap());
	var a = ut[n], o = [], s = /* @__PURE__ */ new Set(), c = new Set(i), l = function(e) {
		e && !s.has(e) && (s.add(e), l(e.parentNode));
	};
	i.forEach(l);
	var u = function(e) {
		e && !c.has(e) && Array.prototype.forEach.call(e.children, function(e) {
			if (s.has(e)) u(e);
			else try {
				var t = e.getAttribute(r), i = t !== null && t !== "false", c = (ct.get(e) || 0) + 1, l = (a.get(e) || 0) + 1;
				ct.set(e, c), a.set(e, l), o.push(e), c === 1 && i && lt.set(e, !0), l === 1 && e.setAttribute(n, "true"), i || e.setAttribute(r, "true");
			} catch (t) {
				console.error("aria-hidden: cannot operate on ", e, t);
			}
		});
	};
	return u(t), s.clear(), dt++, function() {
		o.forEach(function(e) {
			var t = ct.get(e) - 1, i = a.get(e) - 1;
			ct.set(e, t), a.set(e, i), t || (lt.has(e) || e.removeAttribute(r), lt.delete(e)), i || e.removeAttribute(n);
		}), dt--, dt || (ct = /* @__PURE__ */ new WeakMap(), ct = /* @__PURE__ */ new WeakMap(), lt = /* @__PURE__ */ new WeakMap(), ut = {});
	};
}, ht = function(e, t, n) {
	n === void 0 && (n = "data-aria-hidden");
	var r = Array.from(Array.isArray(e) ? e : [e]), i = t || st(e);
	return i ? (r.push.apply(r, Array.from(i.querySelectorAll("[aria-live], script"))), mt(r, i, n, "aria-hidden")) : function() {
		return null;
	};
};
// ../../../../../code/personal/gpt/turb-gpt-free-register/frontend/node_modules/reka-ui/dist/shared/useHideOthers.js
function gt(e) {
	let t;
	s(() => Me(e), (e) => {
		let n = !1;
		try {
			n = !!e?.closest("[popover]:not(:popover-open)");
		} catch {}
		e && !n ? t = ht(e) : t && t();
	}), d(() => {
		t && t();
	});
}
function _t(e, t = "reka") {
	if (e) return e;
	let n, r = Be({ useId: void 0 });
	return n = r.useId ? r.useId() : y?.(), t ? `${t}-${n}` : n;
}
// ../../../../../code/personal/gpt/turb-gpt-free-register/frontend/node_modules/reka-ui/dist/shared/useSize.js
function vt(e) {
	let t = D(), n = M(() => t.value?.width ?? 0), r = M(() => t.value?.height ?? 0), i;
	return u(() => {
		let n = Me(e);
		n ? (t.value = {
			width: n.offsetWidth,
			height: n.offsetHeight
		}, i = new ResizeObserver((e) => {
			if (!Array.isArray(e) || !e.length) return;
			let r = e[0], i, a;
			if ("borderBoxSize" in r) {
				let e = r.borderBoxSize, t = Array.isArray(e) ? e[0] : e;
				i = t.inlineSize, a = t.blockSize;
			} else i = n.offsetWidth, a = n.offsetHeight;
			t.value = {
				width: i,
				height: a
			};
		}), i.observe(n, { box: "border-box" })) : t.value = void 0;
	}), d(() => {
		i?.disconnect(), i = void 0;
	}), {
		width: n,
		height: r
	};
}
// ../../../../../code/personal/gpt/turb-gpt-free-register/frontend/node_modules/reka-ui/dist/shared/useStateMachine.js
function yt(e, t) {
	let n = D(e);
	function r(e) {
		return t[n.value][e] ?? n.value;
	}
	return {
		state: n,
		dispatch: (e) => {
			n.value = r(e);
		}
	};
}
// ../../../../../code/personal/gpt/turb-gpt-free-register/frontend/node_modules/reka-ui/dist/Presence/usePresence.js
function bt(t, n) {
	let r = D({}), i = D("none"), a = D(t), o = t.value ? "mounted" : "unmounted", c, l = n.value?.ownerDocument.defaultView ?? je, { state: u, dispatch: f } = yt(o, {
		mounted: {
			UNMOUNT: "unmounted",
			ANIMATION_OUT: "unmountSuspended"
		},
		unmountSuspended: {
			MOUNT: "mounted",
			ANIMATION_END: "unmounted"
		},
		unmounted: { MOUNT: "mounted" }
	}), p = (e) => {
		if (I) {
			let t = new CustomEvent(e, {
				bubbles: !1,
				cancelable: !1
			});
			n.value?.dispatchEvent(t);
		}
	};
	s(t, async (t, a) => {
		let o = a !== t;
		if (await e(), o) {
			let e = i.value, o = xt(n.value);
			t ? (f("MOUNT"), p("enter"), o === "none" && p("after-enter")) : o === "none" || o === "undefined" || r.value?.display === "none" ? (f("UNMOUNT"), p("leave"), p("after-leave")) : a && e !== o ? (f("ANIMATION_OUT"), p("leave")) : (f("UNMOUNT"), p("after-leave"));
		}
	}, { immediate: !0 });
	let m = (e) => {
		if (e.target !== n.value) return;
		let t = xt(n.value), r = t.includes(CSS.escape(e.animationName)), i = u.value === "mounted" ? "enter" : "leave";
		if (r && (p(`after-${i}`), f("ANIMATION_END"), !a.value)) {
			let e = n.value.style.animationFillMode;
			n.value.style.animationFillMode = "forwards", c = l?.setTimeout(() => {
				n.value?.style.animationFillMode === "forwards" && (n.value.style.animationFillMode = e);
			});
		}
		t === "none" && f("ANIMATION_END");
	}, h = (e) => {
		e.target === n.value && (i.value = xt(n.value));
	}, g = s(n, (e, t) => {
		e ? (r.value = getComputedStyle(e), e.addEventListener("animationstart", h), e.addEventListener("animationcancel", m), e.addEventListener("animationend", m)) : (f("ANIMATION_END"), c !== void 0 && l?.clearTimeout(c), t?.removeEventListener("animationstart", h), t?.removeEventListener("animationcancel", m), t?.removeEventListener("animationend", m));
	}, { immediate: !0 }), _ = s(u, () => {
		let e = xt(n.value);
		i.value = u.value === "mounted" ? e : "none";
	});
	return d(() => {
		g(), _(), n.value && (n.value.removeEventListener("animationstart", h), n.value.removeEventListener("animationcancel", m), n.value.removeEventListener("animationend", m)), c !== void 0 && l?.clearTimeout(c);
	}), { isPresent: M(() => ["mounted", "unmountSuspended"].includes(u.value)) };
}
function xt(e) {
	return e && getComputedStyle(e).animationName || "none";
}
// ../../../../../code/personal/gpt/turb-gpt-free-register/frontend/node_modules/reka-ui/dist/Presence/Presence.js
var St = /*#__PURE__*/ n({
	name: "Presence",
	props: {
		present: {
			type: Boolean,
			required: !0
		},
		forceMount: { type: Boolean }
	},
	slots: {},
	setup(e, { slots: t, expose: n }) {
		let { present: r, forceMount: a } = A(e), o = D(), { isPresent: s } = bt(r, o);
		n({ present: s });
		let c = t.default({ present: s.value });
		c = ze(c || []);
		let l = P();
		if (c && c?.length > 1) {
			let e = l?.parent?.type.name ? `<${l.parent.type.name} />` : "component";
			throw Error([
				`Detected an invalid children for \`${e}\` for  \`Presence\` component.`,
				"",
				"Note: Presence works similarly to `v-if` directly, but it waits for animation/transition to finished before unmounting. So it expect only one direct child of valid VNode type.",
				"You can apply a few solutions:",
				["Provide a single child element so that `presence` directive attach correctly.", "Ensure the first child is an actual element instead of a raw text node or comment node."].map((e) => `  - ${e}`).join("\n")
			].join("\n"));
		}
		return () => a.value || r.value || s.value ? i(t.default({ present: s.value })[0], { ref: (e) => {
			let t = Me(e);
			return t?.hasAttribute === void 0 || (t?.hasAttribute("data-reka-popper-content-wrapper") ? o.value = t.firstElementChild : o.value = t), t;
		} }) : null;
	}
}), Ct = /*#__PURE__*/ n({
	name: "PrimitiveSlot",
	inheritAttrs: !1,
	setup(e, { attrs: t, slots: n }) {
		return () => {
			if (!n.default) return null;
			let e = ze(n.default()), r = e.findIndex((e) => e.type !== de);
			if (r === -1) return e;
			let i = e[r];
			delete i.props?.ref;
			let a = i.props ? j(t, i.props) : t, o = oe({
				...i,
				props: {}
			}, a);
			return e.length === 1 ? o : (e[r] = o, e);
		};
	}
}), wt = [
	"area",
	"img",
	"input"
], R = /*#__PURE__*/ n({
	name: "Primitive",
	inheritAttrs: !1,
	props: {
		asChild: {
			type: Boolean,
			default: !1
		},
		as: {
			type: [String, Object],
			default: "div"
		}
	},
	setup(e, { attrs: t, slots: n }) {
		let r = e.asChild ? "template" : e.as;
		return typeof r == "string" && wt.includes(r) ? () => i(r, t) : r === "template" ? () => i(Ct, t, { default: n.default }) : () => i(e.as, t, { default: n.default });
	}
}), Tt = "dismissableLayer.pointerDownOutside", Et = "dismissableLayer.focusOutside";
function Dt(e) {
	if (typeof e != "object" || !e) return !1;
	let t = e.ownerDocument?.defaultView;
	return typeof Element < "u" && e instanceof Element || !!t && e instanceof t.Element;
}
function Ot(e, t) {
	if (!Dt(t)) return !1;
	if (e.contains(t)) return !0;
	let n = t.closest("[data-dismissable-layer]"), r = e.dataset.dismissableLayer === "" ? e : e.querySelector("[data-dismissable-layer]"), i = Array.from(e.ownerDocument.querySelectorAll("[data-dismissable-layer]"));
	return !!(n && (r === n || i.indexOf(r) < i.indexOf(n)));
}
function kt(e, t, n = !0) {
	let r = D(!1), i = D(() => {});
	return v((a) => {
		if (!I || !T(n)) return;
		let o = t?.value?.ownerDocument ?? globalThis.document, s = async (n) => {
			let a = n.target;
			if (t?.value && a) {
				if (Ot(t.value, a)) o.removeEventListener("click", i.value), r.value = !1;
				else {
					if (n.target && !r.value) {
						let t = { originalEvent: n };
						function r() {
							he(Tt, e, t);
						}
						n.pointerType === "touch" ? (o.removeEventListener("click", i.value), i.value = r, o.addEventListener("click", i.value, { once: !0 })) : r();
					} else o.removeEventListener("click", i.value);
					r.value = !1;
				}
			}
		}, c = window.setTimeout(() => {
			o.addEventListener("pointerdown", s);
		}, 0);
		a(() => {
			window.clearTimeout(c), o.removeEventListener("pointerdown", s), o.removeEventListener("click", i.value);
		});
	}), { onPointerDownCapture: () => {
		T(n) && (r.value = !0);
	} };
}
function At(t, n, r = !0) {
	let i = D(!1);
	return v((a) => {
		if (!I || !T(r)) return;
		let o = n?.value?.ownerDocument ?? globalThis.document, s = async (r) => {
			if (!n?.value) return;
			await e(), await e();
			let a = r.target;
			n.value && a && !Ot(n.value, a) && r.target && !i.value && he(Et, t, { originalEvent: r });
		};
		o.addEventListener("focusin", s), a(() => o.removeEventListener("focusin", s));
	}), {
		onFocusCapture: () => {
			T(r) && (i.value = !0);
		},
		onBlurCapture: () => {
			T(r) && (i.value = !1);
		}
	};
}
// ../../../../../code/personal/gpt/turb-gpt-free-register/frontend/node_modules/reka-ui/dist/DismissableLayer/context.js
var z = /*#__PURE__*/ m({
	layersRoot: /* @__PURE__ */ new Set(),
	layersWithOutsidePointerEventsDisabled: /* @__PURE__ */ new Set(),
	branches: /* @__PURE__ */ new Set()
}), jt = /* @__PURE__ */ n({
	__name: "DismissableLayer",
	props: {
		disableOutsidePointerEvents: {
			type: Boolean,
			required: !1,
			default: !1
		},
		asChild: {
			type: Boolean,
			required: !1
		},
		as: {
			type: null,
			required: !1
		},
		present: {
			type: Boolean,
			required: !1,
			default: !0
		}
	},
	emits: [
		"escapeKeyDown",
		"pointerDownOutside",
		"focusOutside",
		"interactOutside",
		"dismiss"
	],
	setup(t, { emit: n }) {
		let r = t, i = n, { forwardRef: c, currentElement: l } = L(), u = M(() => l.value?.ownerDocument ?? globalThis.document), d = M(() => z.layersRoot), f = M(() => l.value ? Array.from(d.value).indexOf(l.value) : -1), p = M(() => z.layersWithOutsidePointerEventsDisabled.size > 0), m = M(() => {
			let e = Array.from(d.value), [t] = [...z.layersWithOutsidePointerEventsDisabled].slice(-1), n = e.indexOf(t);
			return f.value >= n;
		}), g = kt(async (t) => {
			let n = [...z.branches].some((e) => e?.contains(t.target));
			r.present && m.value && !n && (i("pointerDownOutside", t), i("interactOutside", t), await e(), t.defaultPrevented || i("dismiss"));
		}, l, () => r.present), _ = At((e) => {
			let t = [...z.branches].some((t) => t?.contains(e.target));
			r.present && !t && (i("focusOutside", e), i("interactOutside", e), e.defaultPrevented || i("dismiss"));
		}, l);
		return Ie("Escape", (e) => {
			r.present && f.value === d.value.size - 1 && (i("escapeKeyDown", e), e.defaultPrevented || i("dismiss"));
		}, { target: () => u.value?.defaultView ?? globalThis.window }), s([
			l,
			() => r.disableOutsidePointerEvents,
			() => r.present
		], ([e, t, n], r, i) => {
			if (e && n && t) {
				let t = e.ownerDocument;
				Ue(t, e), z.layersWithOutsidePointerEventsDisabled.add(e), i(() => {
					z.layersWithOutsidePointerEventsDisabled.delete(e), We(t, e);
				});
			}
		}, { immediate: !0 }), s([l, () => r.present], ([e, t], n, r) => {
			e && t && (d.value.add(e), r(() => {
				d.value.delete(e);
			}));
		}, { immediate: !0 }), v((e) => {
			e(() => {
				l.value && (d.value.delete(l.value), z.layersWithOutsidePointerEventsDisabled.delete(l.value));
			});
		}), (e, n) => (a(), k(N(R), {
			ref: N(c),
			"as-child": t.asChild,
			as: t.as,
			"data-dismissable-layer": "",
			style: te({ pointerEvents: p.value ? m.value ? "auto" : "none" : void 0 }),
			onFocusCapture: N(_).onFocusCapture,
			onBlurCapture: N(_).onBlurCapture,
			onPointerdownCapture: N(g).onPointerDownCapture
		}, {
			default: o(() => [h(e.$slots, "default")]),
			_: 3
		}, 8, [
			"as-child",
			"as",
			"style",
			"onFocusCapture",
			"onBlurCapture",
			"onPointerdownCapture"
		]));
	}
}), Mt = _e(() => D([]));
function Nt() {
	let e = Mt();
	return {
		add(t) {
			let n = e.value[0];
			t !== n && n?.pause(), e.value = Pt(e.value, t), e.value.unshift(t);
		},
		remove(t) {
			e.value = Pt(e.value, t), e.value[0]?.resume();
		}
	};
}
function Pt(e, t) {
	let n = [...e], r = n.indexOf(t);
	return r !== -1 && n.splice(r, 1), n;
}
// ../../../../../code/personal/gpt/turb-gpt-free-register/frontend/node_modules/reka-ui/dist/FocusScope/utils.js
var Ft = "focusScope.autoFocusOnMount", It = "focusScope.autoFocusOnUnmount", Lt = {
	bubbles: !1,
	cancelable: !0
};
function Rt(e, t) {
	let n = t;
	for (; n;) {
		if (e.contains(n)) return !0;
		n = n.getRootNode().host ?? null;
	}
	return !1;
}
function zt(e, { select: t = !1 } = {}) {
	let n = F();
	for (let r of e) if (B(r, { select: t }), F() !== n) return !0;
}
function Bt(e) {
	let t = Vt(e);
	return [Ht(t, e), Ht(t.reverse(), e)];
}
function Vt(e) {
	let t = [], n = document.createTreeWalker(e, NodeFilter.SHOW_ELEMENT, { acceptNode: (e) => {
		let t = e.tagName === "INPUT" && e.type === "hidden";
		return e.disabled || e.hidden || t ? NodeFilter.FILTER_SKIP : e.tabIndex >= 0 ? NodeFilter.FILTER_ACCEPT : NodeFilter.FILTER_SKIP;
	} });
	for (; n.nextNode();) t.push(n.currentNode);
	return t.sort((e, t) => e.tabIndex === t.tabIndex ? 0 : e.tabIndex === 0 ? 1 : t.tabIndex === 0 ? -1 : e.tabIndex - t.tabIndex);
}
function Ht(e, t) {
	for (let n of e) if (!Ut(n, { upTo: t })) return n;
}
function Ut(e, { upTo: t }) {
	if (getComputedStyle(e).visibility === "hidden") return !0;
	for (; e;) {
		if (t !== void 0 && e === t) return !1;
		if (getComputedStyle(e).display === "none") return !0;
		e = e.parentElement;
	}
	return !1;
}
function Wt(e) {
	return e instanceof HTMLInputElement && "select" in e;
}
function B(e, { select: t = !1 } = {}) {
	if (e && e.focus) {
		let n = F();
		e.focus({ preventScroll: !0 }), e !== n && Wt(e) && t && e.select();
	}
}
// ../../../../../code/personal/gpt/turb-gpt-free-register/frontend/node_modules/reka-ui/dist/FocusScope/FocusScope.js
var Gt = /* @__PURE__ */ n({
	__name: "FocusScope",
	props: {
		loop: {
			type: Boolean,
			required: !1,
			default: !1
		},
		trapped: {
			type: Boolean,
			required: !1,
			default: !1
		},
		present: {
			type: Boolean,
			required: !1,
			default: !0
		},
		asChild: {
			type: Boolean,
			required: !1
		},
		as: {
			type: null,
			required: !1
		}
	},
	emits: ["mountAutoFocus", "unmountAutoFocus"],
	setup(t, { emit: n }) {
		let r = t, i = n, { currentRef: c, currentElement: l } = L(), u = D(null), d = Nt(), f = /*#__PURE__*/ m({
			paused: !1,
			pause() {
				this.paused = !0;
			},
			resume() {
				this.paused = !1;
			}
		});
		v((e) => {
			if (!I) return;
			let t = l.value;
			if (!r.trapped) return;
			let n = t?.ownerDocument ?? document, i = t ? t.getRootNode() : n;
			function a(e) {
				if (f.paused || !t) return;
				let n = e.target;
				t.contains(n) ? u.value = n : B(u.value, { select: !0 });
			}
			function o(e) {
				if (f.paused || !t) return;
				let n = e.relatedTarget;
				n !== null && (t.contains(n) || B(u.value, { select: !0 }));
			}
			function s(e) {
				let n = u.value;
				if (n === null || !e.some((e) => e.removedNodes.length > 0)) return;
				let r = F();
				r && t.contains(r) || t.contains(n) || B(t);
			}
			function c(e) {
				if (f.paused || !t) return;
				let n = e.composedPath()[0];
				Rt(t, n) || B(u.value, { select: !0 });
			}
			i.addEventListener("focusin", a), i.addEventListener("focusout", o), i !== n && n.addEventListener("focusin", c);
			let d = new MutationObserver(s);
			t && d.observe(t, {
				childList: !0,
				subtree: !0
			}), e(() => {
				i.removeEventListener("focusin", a), i.removeEventListener("focusout", o), i !== n && n.removeEventListener("focusin", c), d.disconnect();
			});
		});
		function p(e, t) {
			let n = new CustomEvent(Ft, Lt), r = (e) => i("mountAutoFocus", e);
			e.addEventListener(Ft, r), e.dispatchEvent(n), e.removeEventListener(Ft, r), n.defaultPrevented || (zt(Vt(e), { select: !0 }), F() === t && B(e));
		}
		v(async (t) => {
			let n = l.value;
			if (await e(), !n) return;
			r.present !== !1 && d.add(f);
			let a = F();
			!n.contains(a) && r.present !== !1 && p(n, a), t(() => {
				let e = new CustomEvent(It, Lt), t = (e) => {
					i("unmountAutoFocus", e);
				};
				n.addEventListener(It, t), n.dispatchEvent(e), n.setAttribute("data-focus-scope-unmounting", ""), setTimeout(() => {
					e.defaultPrevented || B(a ?? document.body, { select: !0 }), n.removeEventListener(It, t), d.remove(f), n.removeAttribute("data-focus-scope-unmounting");
				}, 0);
			});
		}), s(() => r.present, async (t, n) => {
			if (!I) return;
			if (t === !1 && n === !0) {
				d.remove(f);
				return;
			}
			if (t !== !0 || n !== !1) return;
			d.add(f), await e();
			let r = l.value;
			if (!r) return;
			let i = F();
			r.contains(i) || p(r, i);
		});
		function g(e) {
			if (!r.loop && !r.trapped || f.paused) return;
			let t = e.key === "Tab" && !e.altKey && !e.ctrlKey && !e.metaKey, n = F();
			if (t && n) {
				let t = e.currentTarget, [i, a] = Bt(t);
				i && a ? !e.shiftKey && n === a ? (e.preventDefault(), r.loop && B(i, { select: !0 })) : e.shiftKey && n === i && (e.preventDefault(), r.loop && B(a, { select: !0 })) : n === t && e.preventDefault();
			}
		}
		return (e, n) => (a(), k(N(R), {
			ref_key: "currentRef",
			ref: c,
			tabindex: "-1",
			"as-child": t.asChild,
			as: t.as,
			onKeydown: g
		}, {
			default: o(() => [h(e.$slots, "default")]),
			_: 3
		}, 8, ["as-child", "as"]));
	}
}), Kt = /* @__PURE__ */ n({
	__name: "Teleport",
	props: {
		to: {
			type: null,
			required: !1
		},
		disabled: {
			type: Boolean,
			required: !1
		},
		defer: {
			type: Boolean,
			required: !1
		},
		forceMount: {
			type: Boolean,
			required: !1
		}
	},
	setup(e) {
		let t = e, n = Be({}), r = M(() => t.to ?? n.teleportTo?.value ?? "body"), i = Pe();
		return (t, n) => N(i) || e.forceMount ? (a(), k(O, {
			key: 0,
			to: r.value,
			disabled: e.disabled,
			defer: e.defer
		}, [h(t.$slots, "default")], 8, [
			"to",
			"disabled",
			"defer"
		])) : w("v-if", !0);
	}
}), [qt, Jt] = /*#__PURE__*/ me("PopperRoot"), Yt = /* @__PURE__ */ n({
	inheritAttrs: !1,
	__name: "PopperRoot",
	setup(e) {
		let t = D();
		return Jt({
			anchor: t,
			onAnchorChange: (e) => t.value = e
		}), (e, t) => h(e.$slots, "default");
	}
}), Xt = /* @__PURE__ */ n({
	__name: "PopperAnchor",
	props: {
		reference: {
			type: null,
			required: !1
		},
		asChild: {
			type: Boolean,
			required: !1
		},
		as: {
			type: null,
			required: !1
		}
	},
	setup(e) {
		let t = e, { forwardRef: n, currentElement: r } = L(), i = qt();
		return b(() => {
			i.onAnchorChange(t.reference ?? r.value);
		}), (t, r) => (a(), k(N(R), {
			ref: N(n),
			as: e.as,
			"as-child": e.asChild
		}, {
			default: o(() => [h(t.$slots, "default")]),
			_: 3
		}, 8, ["as", "as-child"]));
	}
});
// ../../../../../code/personal/gpt/turb-gpt-free-register/frontend/node_modules/reka-ui/dist/Popper/utils.js
function Zt(e) {
	return e !== null;
}
function Qt(e) {
	return {
		name: "transformOrigin",
		options: e,
		fn(t) {
			let { placement: n, rects: r, middlewareData: i } = t, a = i.arrow?.centerOffset !== 0, o = a ? 0 : e.arrowWidth, s = a ? 0 : e.arrowHeight, [c, l] = $t(n), u = {
				start: e.dir === "rtl" ? "100%" : "0%",
				center: "50%",
				end: e.dir === "rtl" ? "0%" : "100%"
			}[l], d = {
				start: "0%",
				center: "50%",
				end: "100%"
			}[l], f = (i.arrow?.x ?? 0) + o / 2, p = (i.arrow?.y ?? 0) + s / 2, m = "", h = "";
			return c === "bottom" ? (m = a ? u : `${f}px`, h = `${-s}px`) : c === "top" ? (m = a ? u : `${f}px`, h = `${r.floating.height + s}px`) : c === "right" ? (m = `${-s}px`, h = a ? d : `${p}px`) : c === "left" && (m = `${r.floating.width + s}px`, h = a ? d : `${p}px`), { data: {
				x: m,
				y: h
			} };
		}
	};
}
function $t(e) {
	let [t, n = "center"] = e.split("-");
	return [t, n];
}
// ../../../../../code/personal/gpt/turb-gpt-free-register/frontend/node_modules/@floating-ui/utils/dist/floating-ui.utils.mjs
var en = [
	"top",
	"right",
	"bottom",
	"left"
], V = Math.min, H = Math.max, tn = Math.round, nn = Math.floor, U = (e) => ({
	x: e,
	y: e
}), rn = {
	left: "right",
	right: "left",
	bottom: "top",
	top: "bottom"
};
function an(e, t, n) {
	return H(e, V(t, n));
}
function W(e, t) {
	return typeof e == "function" ? e(t) : e;
}
function G(e) {
	return e.split("-")[0];
}
function on(e) {
	return e.split("-")[1];
}
function sn(e) {
	return e === "x" ? "y" : "x";
}
function cn(e) {
	return e === "y" ? "height" : "width";
}
function K(e) {
	let t = e[0];
	return t === "t" || t === "b" ? "y" : "x";
}
function ln(e) {
	return sn(K(e));
}
function un(e, t, n) {
	n === void 0 && (n = !1);
	let r = on(e), i = ln(e), a = cn(i), o = i === "x" ? r === (n ? "end" : "start") ? "right" : "left" : r === "start" ? "bottom" : "top";
	return t.reference[a] > t.floating[a] && (o = yn(o)), [o, yn(o)];
}
function dn(e) {
	let t = yn(e);
	return [
		fn(e),
		t,
		fn(t)
	];
}
function fn(e) {
	return e.includes("start") ? e.replace("start", "end") : e.replace("end", "start");
}
var pn = ["left", "right"], mn = ["right", "left"], hn = ["top", "bottom"], gn = ["bottom", "top"];
function _n(e, t, n) {
	switch (e) {
		case "top":
		case "bottom": return n ? t ? mn : pn : t ? pn : mn;
		case "left":
		case "right": return t ? hn : gn;
		default: return [];
	}
}
function vn(e, t, n, r) {
	let i = on(e), a = _n(G(e), n === "start", r);
	return i && (a = a.map((e) => e + "-" + i), t && (a = a.concat(a.map(fn)))), a;
}
function yn(e) {
	let t = G(e);
	return rn[t] + e.slice(t.length);
}
function bn(e) {
	return {
		top: e.top ?? 0,
		right: e.right ?? 0,
		bottom: e.bottom ?? 0,
		left: e.left ?? 0
	};
}
function xn(e) {
	return typeof e == "number" ? {
		top: e,
		right: e,
		bottom: e,
		left: e
	} : bn(e);
}
function Sn(e) {
	let { x: t, y: n, width: r, height: i } = e;
	return {
		width: r,
		height: i,
		top: n,
		left: t,
		right: t + r,
		bottom: n + i,
		x: t,
		y: n
	};
}
// ../../../../../code/personal/gpt/turb-gpt-free-register/frontend/node_modules/@floating-ui/core/dist/floating-ui.core.mjs
function Cn(e, t, n) {
	let { reference: r, floating: i } = e, a = K(t), o = ln(t), s = cn(o), c = G(t), l = a === "y", u = r.x + r.width / 2 - i.width / 2, d = r.y + r.height / 2 - i.height / 2, f = r[s] / 2 - i[s] / 2, p;
	switch (c) {
		case "top":
			p = {
				x: u,
				y: r.y - i.height
			};
			break;
		case "bottom":
			p = {
				x: u,
				y: r.y + r.height
			};
			break;
		case "right":
			p = {
				x: r.x + r.width,
				y: d
			};
			break;
		case "left":
			p = {
				x: r.x - i.width,
				y: d
			};
			break;
		default: p = {
			x: r.x,
			y: r.y
		};
	}
	let m = on(t);
	return m && (p[o] += f * (m === "end" ? 1 : -1) * (n && l ? -1 : 1)), p;
}
async function wn(e, t) {
	t === void 0 && (t = {});
	let { x: n, y: r, platform: i, rects: a, elements: o, strategy: s } = e, { boundary: c = "clippingAncestors", rootBoundary: l = "viewport", elementContext: u = "floating", altBoundary: d = !1, padding: f = 0 } = W(t, e), p = xn(f), m = o[d ? u === "floating" ? "reference" : "floating" : u], h = Sn(await i.getClippingRect({
		element: await (i.isElement == null ? void 0 : i.isElement(m)) ?? !0 ? m : m.contextElement || await (i.getDocumentElement == null ? void 0 : i.getDocumentElement(o.floating)),
		boundary: c,
		rootBoundary: l,
		strategy: s
	})), g = u === "floating" ? {
		x: n,
		y: r,
		width: a.floating.width,
		height: a.floating.height
	} : a.reference, _ = await (i.getOffsetParent == null ? void 0 : i.getOffsetParent(o.floating)), v = await (i.isElement == null ? void 0 : i.isElement(_)) && await (i.getScale == null ? void 0 : i.getScale(_)) || {
		x: 1,
		y: 1
	}, y = Sn(i.convertOffsetParentRelativeRectToViewportRelativeRect ? await i.convertOffsetParentRelativeRectToViewportRelativeRect({
		elements: o,
		rect: g,
		offsetParent: _,
		strategy: s
	}) : g);
	return {
		top: (h.top - y.top + p.top) / v.y,
		bottom: (y.bottom - h.bottom + p.bottom) / v.y,
		left: (h.left - y.left + p.left) / v.x,
		right: (y.right - h.right + p.right) / v.x
	};
}
var Tn = 50, En = async (e, t, n) => {
	let { placement: r = "bottom", strategy: i = "absolute", middleware: a = [], platform: o } = n, s = o.detectOverflow ? o : {
		...o,
		detectOverflow: wn
	}, c = await (o.isRTL == null ? void 0 : o.isRTL(t)), l = await o.getElementRects({
		reference: e,
		floating: t,
		strategy: i
	}), { x: u, y: d } = Cn(l, r, c), f = r, p = 0, m = {};
	for (let n = 0; n < a.length; n++) {
		let h = a[n];
		if (!h) continue;
		let { name: g, fn: _ } = h, { x: v, y, data: b, reset: x } = await _({
			x: u,
			y: d,
			initialPlacement: r,
			placement: f,
			strategy: i,
			middlewareData: m,
			rects: l,
			platform: s,
			elements: {
				reference: e,
				floating: t
			}
		});
		u = v ?? u, d = y ?? d, m[g] = {
			...m[g],
			...b
		}, x && p < Tn && (p++, typeof x == "object" && (x.placement && (f = x.placement), x.rects && (l = x.rects === !0 ? await o.getElementRects({
			reference: e,
			floating: t,
			strategy: i
		}) : x.rects), {x: u, y: d} = Cn(l, f, c)), n = -1);
	}
	return {
		x: u,
		y: d,
		placement: f,
		strategy: i,
		middlewareData: m
	};
}, Dn = (e) => ({
	name: "arrow",
	options: e,
	async fn(t) {
		let { x: n, y: r, placement: i, rects: a, platform: o, elements: s, middlewareData: c } = t, { element: l, padding: u = 0 } = W(e, t) || {};
		if (l == null) return {};
		let d = xn(u), f = {
			x: n,
			y: r
		}, p = ln(i), m = cn(p), h = await o.getDimensions(l), g = p === "y", _ = g ? "top" : "left", v = g ? "bottom" : "right", y = g ? "clientHeight" : "clientWidth", b = a.reference[m] + a.reference[p] - f[p] - a.floating[m], x = f[p] - a.reference[p], S = await (o.getOffsetParent == null ? void 0 : o.getOffsetParent(l)), C = S ? S[y] : 0;
		C && await (o.isElement == null ? void 0 : o.isElement(S)) || (C = s.floating[y] || a.floating[m]);
		let w = b / 2 - x / 2, T = C / 2 - h[m] / 2 - 1, E = V(d[_], T), ee = V(d[v], T), te = C - h[m] - ee, D = C / 2 - h[m] / 2 + w, O = an(E, D, te), k = !c.arrow && on(i) != null && D !== O && a.reference[m] / 2 - (D < E ? E : ee) - h[m] / 2 < 0, A = k ? D < E ? D - E : D - te : 0;
		return {
			[p]: f[p] + A,
			data: {
				[p]: O,
				centerOffset: D - O - A,
				...k && { alignmentOffset: A }
			},
			reset: k
		};
	}
}), On = function(e) {
	return e === void 0 && (e = {}), {
		name: "flip",
		options: e,
		async fn(t) {
			var n;
			let { placement: r, middlewareData: i, rects: a, initialPlacement: o, platform: s, elements: c } = t, { mainAxis: l = !0, crossAxis: u = !0, fallbackPlacements: d, fallbackStrategy: f = "bestFit", fallbackAxisSideDirection: p = "none", flipAlignment: m = !0, ...h } = W(e, t);
			if ((n = i.arrow) != null && n.alignmentOffset) return {};
			let g = G(r), _ = K(o), v = G(o) === o, y = await (s.isRTL == null ? void 0 : s.isRTL(c.floating)), b = d || (v || !m ? [yn(o)] : dn(o)), x = p !== "none";
			!d && x && b.push(...vn(o, m, p, y));
			let S = [o, ...b], C = await s.detectOverflow(t, h), w = [], T = i.flip?.overflows || [];
			if (l && w.push(C[g]), u) {
				let e = un(r, a, y);
				w.push(C[e[0]], C[e[1]]);
			}
			if (T = [...T, {
				placement: r,
				overflows: w
			}], !w.every((e) => e <= 0)) {
				let e = (i.flip?.index || 0) + 1, t = S[e];
				if (t && (u !== "alignment" || _ === K(t) || T.every((e) => K(e.placement) !== _ || e.overflows[0] > 0))) return {
					data: {
						index: e,
						overflows: T
					},
					reset: { placement: t }
				};
				let n = T.filter((e) => e.overflows[0] <= 0).sort((e, t) => e.overflows[1] - t.overflows[1])[0]?.placement;
				if (!n) switch (f) {
					case "bestFit": {
						let e = T.filter((e) => {
							if (x) {
								let t = K(e.placement);
								return t === _ || t === "y";
							}
							return !0;
						}).map((e) => [e.placement, e.overflows.filter((e) => e > 0).reduce((e, t) => e + t, 0)]).sort((e, t) => e[1] - t[1])[0]?.[0];
						e && (n = e);
						break;
					}
					case "initialPlacement": n = o;
				}
				if (r !== n) return { reset: { placement: n } };
			}
			return {};
		}
	};
};
function kn(e, t) {
	return {
		top: e.top - t.height,
		right: e.right - t.width,
		bottom: e.bottom - t.height,
		left: e.left - t.width
	};
}
function An(e) {
	return en.some((t) => e[t] >= 0);
}
var jn = function(e) {
	return e === void 0 && (e = {}), {
		name: "hide",
		options: e,
		async fn(t) {
			let { rects: n, platform: r } = t, { strategy: i = "referenceHidden", ...a } = W(e, t);
			switch (i) {
				case "referenceHidden": {
					let e = kn(await r.detectOverflow(t, {
						...a,
						elementContext: "reference"
					}), n.reference);
					return { data: {
						referenceHiddenOffsets: e,
						referenceHidden: An(e)
					} };
				}
				case "escaped": {
					let e = kn(await r.detectOverflow(t, {
						...a,
						altBoundary: !0
					}), n.floating);
					return { data: {
						escapedOffsets: e,
						escaped: An(e)
					} };
				}
				default: return {};
			}
		}
	};
}, Mn = /*#__PURE__*/ new Set(["left", "top"]);
async function Nn(e, t) {
	let { placement: n, platform: r, elements: i } = e, a = await (r.isRTL == null ? void 0 : r.isRTL(i.floating)), o = G(n), s = on(n), c = K(n) === "y", l = Mn.has(o) ? -1 : 1, u = a && c ? -1 : 1, d = W(t, e), { mainAxis: f, crossAxis: p, alignmentAxis: m } = typeof d == "number" ? {
		mainAxis: d,
		crossAxis: 0,
		alignmentAxis: null
	} : {
		mainAxis: d.mainAxis || 0,
		crossAxis: d.crossAxis || 0,
		alignmentAxis: d.alignmentAxis
	};
	return s && typeof m == "number" && (p = s === "end" ? m * -1 : m), c ? {
		x: p * u,
		y: f * l
	} : {
		x: f * l,
		y: p * u
	};
}
var Pn = function(e) {
	return e === void 0 && (e = 0), {
		name: "offset",
		options: e,
		async fn(t) {
			var n;
			let { x: r, y: i, placement: a, middlewareData: o } = t, s = await Nn(t, e);
			return a === o.offset?.placement && (n = o.arrow) != null && n.alignmentOffset ? {} : {
				x: r + s.x,
				y: i + s.y,
				data: {
					...s,
					placement: a
				}
			};
		}
	};
}, Fn = function(e) {
	return e === void 0 && (e = {}), {
		name: "shift",
		options: e,
		async fn(t) {
			let { x: n, y: r, placement: i, platform: a } = t, { mainAxis: o = !0, crossAxis: s = !1, limiter: c = { fn: (e) => {
				let { x: t, y: n } = e;
				return {
					x: t,
					y: n
				};
			} }, ...l } = W(e, t), u = {
				x: n,
				y: r
			}, d = await a.detectOverflow(t, l), f = K(i), p = sn(f), m = u[p], h = u[f], g = (e, t) => an(t + d[e === "y" ? "top" : "left"], t, t - d[e === "y" ? "bottom" : "right"]);
			o && (m = g(p, m)), s && (h = g(f, h));
			let _ = c.fn({
				...t,
				[p]: m,
				[f]: h
			});
			return {
				..._,
				data: {
					x: _.x - n,
					y: _.y - r,
					enabled: {
						[p]: o,
						[f]: s
					}
				}
			};
		}
	};
}, In = function(e) {
	return e === void 0 && (e = {}), {
		options: e,
		fn(t) {
			let { x: n, y: r, placement: i, rects: a, middlewareData: o } = t, { offset: s = 0, mainAxis: c = !0, crossAxis: l = !0 } = W(e, t), u = {
				x: n,
				y: r
			}, d = K(i), f = sn(d), p = u[f], m = u[d], h = W(s, t), g = typeof h == "number" ? {
				mainAxis: h,
				crossAxis: 0
			} : {
				mainAxis: h.mainAxis ?? 0,
				crossAxis: h.crossAxis ?? 0
			};
			if (c) {
				let e = f === "y" ? "height" : "width", t = a.reference[f] - a.floating[e] + g.mainAxis, n = a.reference[f] + a.reference[e] - g.mainAxis;
				p < t ? p = t : p > n && (p = n);
			}
			if (l) {
				let e = f === "y" ? "width" : "height", t = Mn.has(G(i)), n = a.reference[d] - a.floating[e] + (t && o.offset?.[d] || 0) + (t ? 0 : g.crossAxis), r = a.reference[d] + a.reference[e] + (t ? 0 : o.offset?.[d] || 0) - (t ? g.crossAxis : 0);
				m < n ? m = n : m > r && (m = r);
			}
			return {
				[f]: p,
				[d]: m
			};
		}
	};
}, Ln = function(e) {
	return e === void 0 && (e = {}), {
		name: "size",
		options: e,
		async fn(t) {
			let { placement: n, rects: r, platform: i, elements: a } = t, { apply: o = () => {}, ...s } = W(e, t), c = await i.detectOverflow(t, s), l = G(n), u = on(n), d = K(n) === "y", { width: f, height: p } = r.floating, m, h;
			l === "top" || l === "bottom" ? (m = l, h = u === (await (i.isRTL == null ? void 0 : i.isRTL(a.floating)) ? "start" : "end") ? "left" : "right") : (h = l, m = u === "end" ? "top" : "bottom");
			let g = p - c.top - c.bottom, _ = f - c.left - c.right, v = V(p - c[m], g), y = V(f - c[h], _), b = t.middlewareData.shift, x = !b, S = v, C = y;
			b != null && b.enabled.x && (C = _), b != null && b.enabled.y && (S = g), x && !u && (d ? C = f - 2 * H(c.left, c.right) : S = p - 2 * H(c.top, c.bottom)), await o({
				...t,
				availableWidth: C,
				availableHeight: S
			});
			let w = await i.getDimensions(a.floating);
			return f !== w.width || p !== w.height ? { reset: { rects: !0 } } : {};
		}
	};
};
// ../../../../../code/personal/gpt/turb-gpt-free-register/frontend/node_modules/@floating-ui/utils/dist/floating-ui.utils.dom.mjs
function Rn() {
	return typeof window < "u";
}
function q(e) {
	return zn(e) ? (e.nodeName || "").toLowerCase() : "#document";
}
function J(e) {
	var t;
	return (e == null || (t = e.ownerDocument) == null ? void 0 : t.defaultView) || window;
}
function Y(e) {
	return ((zn(e) ? e.ownerDocument : e.document) || window.document)?.documentElement;
}
function zn(e) {
	return Rn() ? e instanceof Node || e instanceof J(e).Node : !1;
}
function X(e) {
	return Rn() ? e instanceof Element || e instanceof J(e).Element : !1;
}
function Z(e) {
	return Rn() ? e instanceof HTMLElement || e instanceof J(e).HTMLElement : !1;
}
function Bn(e) {
	return !Rn() || typeof ShadowRoot > "u" ? !1 : e instanceof ShadowRoot || e instanceof J(e).ShadowRoot;
}
function Vn(e) {
	let { overflow: t, overflowX: n, overflowY: r, display: i } = $(e);
	return /auto|scroll|overlay|hidden|clip/.test(t + r + n) && i !== "inline" && i !== "contents";
}
function Hn(e) {
	return /^(table|td|th)$/.test(q(e));
}
function Un(e) {
	try {
		if (e.matches(":popover-open")) return !0;
	} catch {}
	try {
		return e.matches(":modal");
	} catch {
		return !1;
	}
}
var Wn = /transform|translate|scale|rotate|perspective|filter/, Gn = /paint|layout|strict|content/, Q = (e) => !!e && e !== "none", Kn;
function qn(e) {
	let t = X(e) ? $(e) : e;
	return Q(t.transform) || Q(t.translate) || Q(t.scale) || Q(t.rotate) || Q(t.perspective) || !Yn() && (Q(t.backdropFilter) || Q(t.filter)) || Wn.test(t.willChange || "") || Gn.test(t.contain || "");
}
function Jn(e) {
	let t = Qn(e);
	for (; Z(t) && !Xn(t);) {
		if (qn(t)) return t;
		if (Un(t)) return null;
		t = Qn(t);
	}
	return null;
}
function Yn() {
	return Kn ??= typeof CSS < "u" && CSS.supports && CSS.supports("-webkit-backdrop-filter", "none"), Kn;
}
function Xn(e) {
	return /^(html|body|#document)$/.test(q(e));
}
function $(e) {
	return J(e).getComputedStyle(e);
}
function Zn(e) {
	return X(e) ? {
		scrollLeft: e.scrollLeft,
		scrollTop: e.scrollTop
	} : {
		scrollLeft: e.scrollX,
		scrollTop: e.scrollY
	};
}
function Qn(e) {
	if (q(e) === "html") return e;
	let t = e.assignedSlot || e.parentNode || Bn(e) && e.host || Y(e);
	return Bn(t) ? t.host : t;
}
function $n(e) {
	let t = Qn(e);
	return Xn(t) ? (e.ownerDocument || e).body : Z(t) && Vn(t) ? t : $n(t);
}
function er(e, t, n) {
	t === void 0 && (t = []), n === void 0 && (n = !0);
	let r = $n(e), i = r === e.ownerDocument?.body, a = J(r);
	if (i) {
		let e = tr(a);
		return t.concat(a, a.visualViewport || [], Vn(r) ? r : [], e && n ? er(e) : []);
	}
	return t.concat(r, er(r, [], n));
}
function tr(e) {
	return e.parent && Object.getPrototypeOf(e.parent) ? e.frameElement : null;
}
// ../../../../../code/personal/gpt/turb-gpt-free-register/frontend/node_modules/@floating-ui/dom/dist/floating-ui.dom.mjs
function nr(e) {
	let t = $(e), n = parseFloat(t.width) || 0, r = parseFloat(t.height) || 0, i = Z(e), a = i ? e.offsetWidth : n, o = i ? e.offsetHeight : r, s = tn(n) !== a || tn(r) !== o;
	return s && (n = a, r = o), {
		width: n,
		height: r,
		$: s
	};
}
function rr(e) {
	return X(e) ? e : e.contextElement;
}
function ir(e) {
	let t = rr(e);
	if (!Z(t)) return U(1);
	let n = t.getBoundingClientRect(), { width: r, height: i, $: a } = nr(t), o = (a ? tn(n.width) : n.width) / r, s = (a ? tn(n.height) : n.height) / i;
	return o && Number.isFinite(o) || (o = 1), s && Number.isFinite(s) || (s = 1), {
		x: o,
		y: s
	};
}
var ar = /*#__PURE__*/ U(0);
function or(e) {
	let t = J(e);
	return !Yn() || !t.visualViewport ? ar : {
		x: t.visualViewport.offsetLeft,
		y: t.visualViewport.offsetTop
	};
}
function sr(e, t, n) {
	return t === void 0 && (t = !1), !!n && t && n === J(e);
}
function cr(e, t, n, r) {
	t === void 0 && (t = !1), n === void 0 && (n = !1);
	let i = e.getBoundingClientRect(), a = rr(e), o = U(1);
	t && (r ? X(r) && (o = ir(r)) : o = ir(e));
	let s = sr(a, n, r) ? or(a) : U(0), c = (i.left + s.x) / o.x, l = (i.top + s.y) / o.y, u = i.width / o.x, d = i.height / o.y;
	if (a && r) {
		let e = J(a), t = X(r) ? J(r) : r, n = e, i = tr(n);
		for (; i && t !== n;) {
			let e = ir(i), t = i.getBoundingClientRect(), r = $(i), a = t.left + (i.clientLeft + parseFloat(r.paddingLeft)) * e.x, o = t.top + (i.clientTop + parseFloat(r.paddingTop)) * e.y;
			c *= e.x, l *= e.y, u *= e.x, d *= e.y, c += a, l += o, n = J(i), i = tr(n);
		}
	}
	return Sn({
		width: u,
		height: d,
		x: c,
		y: l
	});
}
function lr(e, t) {
	let n = Zn(e).scrollLeft;
	return t ? t.left + n : cr(Y(e)).left + n;
}
function ur(e, t) {
	let n = e.getBoundingClientRect();
	return {
		x: n.left + t.scrollLeft - lr(e, n),
		y: n.top + t.scrollTop
	};
}
function dr(e) {
	let { elements: t, rect: n, offsetParent: r, strategy: i } = e, a = i === "fixed", o = Y(r), s = t ? Un(t.floating) : !1;
	if (r === o || s && a) return n;
	let c = {
		scrollLeft: 0,
		scrollTop: 0
	}, l = U(1), u = U(0), d = Z(r);
	if ((d || !a) && ((q(r) !== "body" || Vn(o)) && (c = Zn(r)), d)) {
		let e = cr(r);
		l = ir(r), u.x = e.x + r.clientLeft, u.y = e.y + r.clientTop;
	}
	let f = o && !d && !a ? ur(o, c) : U(0);
	return {
		width: n.width * l.x,
		height: n.height * l.y,
		x: n.x * l.x - c.scrollLeft * l.x + u.x + f.x,
		y: n.y * l.y - c.scrollTop * l.y + u.y + f.y
	};
}
function fr(e) {
	return e.getClientRects ? Array.from(e.getClientRects()) : [];
}
function pr(e) {
	let t = Zn(e), n = e.ownerDocument.body, r = H(e.scrollWidth, e.clientWidth, n.scrollWidth, n.clientWidth), i = H(e.scrollHeight, e.clientHeight, n.scrollHeight, n.clientHeight), a = -t.scrollLeft + lr(e), o = -t.scrollTop;
	return $(n).direction === "rtl" && (a += H(e.clientWidth, n.clientWidth) - r), {
		width: r,
		height: i,
		x: a,
		y: o
	};
}
var mr = 25;
function hr(e, t, n) {
	n === void 0 && (n = "viewport");
	let r = n === "layoutViewport", i = J(e), a = Y(e), o = i.visualViewport, s = a.clientWidth, c = a.clientHeight, l = 0, u = 0;
	if (o) {
		let e = !Yn() || t === "fixed";
		r ? e || (l = -o.offsetLeft, u = -o.offsetTop) : (s = o.width, c = o.height, e && (l = o.offsetLeft, u = o.offsetTop));
	}
	if (lr(a) <= 0) {
		let e = a.ownerDocument, t = e.body, n = getComputedStyle(t), r = e.compatMode === "CSS1Compat" && parseFloat(n.marginLeft) + parseFloat(n.marginRight) || 0, i = Math.abs(a.clientWidth - t.clientWidth - r), o = getComputedStyle(a).scrollbarGutter === "stable both-edges" ? i / 2 : i;
		o <= mr && (s -= o);
	}
	return {
		width: s,
		height: c,
		x: l,
		y: u
	};
}
function gr(e, t) {
	let n = cr(e, !0, t === "fixed"), r = n.top + e.clientTop, i = n.left + e.clientLeft, a = ir(e);
	return {
		width: e.clientWidth * a.x,
		height: e.clientHeight * a.y,
		x: i * a.x,
		y: r * a.y
	};
}
function _r(e, t, n) {
	let r;
	if (t === "viewport" || t === "layoutViewport") r = hr(e, n, t);
	else if (t === "document") r = pr(Y(e));
	else if (X(t)) r = gr(t, n);
	else {
		let n = or(e);
		r = {
			x: t.x - n.x,
			y: t.y - n.y,
			width: t.width,
			height: t.height
		};
	}
	return Sn(r);
}
function vr(e, t) {
	let n = t.get(e);
	if (n) return n;
	let r = er(e, [], !1).filter((e) => X(e) && q(e) !== "body"), i = null, a = $(e).position === "fixed", o = a ? Qn(e) : e;
	for (; X(o) && !Xn(o);) {
		let e = $(o), t = qn(o), n = i ? i.position : a ? "fixed" : "";
		!t && (n === "fixed" || n === "absolute" && e.position === "static") ? r = r.filter((e) => e !== o) : i = e, o = Qn(o);
	}
	return t.set(e, r), r;
}
function yr(e) {
	let { element: t, boundary: n, rootBoundary: r, strategy: i } = e, a = [...n === "clippingAncestors" ? Un(t) ? [] : vr(t, this._c) : [].concat(n), r], o = _r(t, a[0], i), s = o.top, c = o.right, l = o.bottom, u = o.left;
	for (let e = 1; e < a.length; e++) {
		let n = _r(t, a[e], i);
		s = H(n.top, s), c = V(n.right, c), l = V(n.bottom, l), u = H(n.left, u);
	}
	return {
		width: c - u,
		height: l - s,
		x: u,
		y: s
	};
}
function br(e) {
	let { width: t, height: n } = nr(e);
	return {
		width: t,
		height: n
	};
}
function xr(e, t, n) {
	let r = Z(t), i = Y(t), a = n === "fixed", o = cr(e, !0, a, t), s = {
		scrollLeft: 0,
		scrollTop: 0
	}, c = U(0);
	if ((r || !a) && ((q(t) !== "body" || Vn(i)) && (s = Zn(t)), r)) {
		let e = cr(t, !0, a, t);
		c.x = e.x + t.clientLeft, c.y = e.y + t.clientTop;
	}
	!r && i && (c.x = lr(i));
	let l = i && !r && !a ? ur(i, s) : U(0);
	return {
		x: o.left + s.scrollLeft - c.x - l.x,
		y: o.top + s.scrollTop - c.y - l.y,
		width: o.width,
		height: o.height
	};
}
function Sr(e) {
	return $(e).position === "static";
}
function Cr(e, t) {
	if (!Z(e) || $(e).position === "fixed") return null;
	if (t) return t(e);
	let n = e.offsetParent;
	return Y(e) === n && (n = n.ownerDocument.body), n;
}
function wr(e, t) {
	let n = J(e);
	if (Un(e)) return n;
	if (!Z(e)) {
		let t = Qn(e);
		for (; t && !Xn(t);) {
			if (X(t) && !Sr(t)) return t;
			t = Qn(t);
		}
		return n;
	}
	let r = Cr(e, t);
	for (; r && Hn(r) && Sr(r);) r = Cr(r, t);
	return r && Xn(r) && Sr(r) && !qn(r) ? n : r || Jn(e) || n;
}
var Tr = async function(e) {
	let t = this.getOffsetParent || wr, n = this.getDimensions, r = await n(e.floating);
	return {
		reference: xr(e.reference, await t(e.floating), e.strategy),
		floating: {
			x: 0,
			y: 0,
			width: r.width,
			height: r.height
		}
	};
};
function Er(e) {
	return $(e).direction === "rtl";
}
var Dr = {
	convertOffsetParentRelativeRectToViewportRelativeRect: dr,
	getDocumentElement: Y,
	getClippingRect: yr,
	getOffsetParent: wr,
	getElementRects: Tr,
	getClientRects: fr,
	getDimensions: br,
	getScale: ir,
	isElement: X,
	isRTL: Er
};
function Or(e, t) {
	return e.x === t.x && e.y === t.y && e.width === t.width && e.height === t.height;
}
function kr(e, t, n) {
	let r = null, i, a = Y(e);
	function o() {
		var e;
		clearTimeout(i), (e = r) == null || e.disconnect(), r = null;
	}
	function s(n, c) {
		n === void 0 && (n = !1), c === void 0 && (c = 1), o();
		let l = e.getBoundingClientRect(), { left: u, top: d, width: f, height: p } = l;
		if (n || t(), !f || !p) return;
		let m = nn(d), h = nn(a.clientWidth - (u + f)), g = nn(a.clientHeight - (d + p)), _ = nn(u), v = {
			rootMargin: -m + "px " + -h + "px " + -g + "px " + -_ + "px",
			threshold: H(0, V(1, c)) || 1
		}, y = !0;
		function b(t) {
			let n = t[0].intersectionRatio;
			if (!Or(l, e.getBoundingClientRect())) return s();
			if (n !== c) {
				if (!y) return s();
				n ? s(!1, n) : i = setTimeout(() => {
					s(!1, 1e-7);
				}, 1e3);
			}
			y = !1;
		}
		try {
			r = new IntersectionObserver(b, {
				...v,
				root: a.ownerDocument
			});
		} catch {
			r = new IntersectionObserver(b, v);
		}
		r.observe(e);
	}
	let c = J(e), l = () => s(n);
	return c.addEventListener("resize", l), s(!0), () => {
		c.removeEventListener("resize", l), o();
	};
}
function Ar(e, t, n, r) {
	r === void 0 && (r = {});
	let { ancestorScroll: i = !0, ancestorResize: a = !0, elementResize: o = typeof ResizeObserver == "function", layoutShift: s = typeof IntersectionObserver == "function", animationFrame: c = !1 } = r, l = rr(e), u = i || a ? [...l ? er(l) : [], ...t ? er(t) : []] : [];
	u.forEach((e) => {
		i && e.addEventListener("scroll", n), a && e.addEventListener("resize", n);
	});
	let d = l && s ? kr(l, n, a) : null, f = -1, p = null;
	o && (p = new ResizeObserver((e) => {
		let [r] = e;
		r && r.target === l && p && t && (p.unobserve(t), cancelAnimationFrame(f), f = requestAnimationFrame(() => {
			var e;
			(e = p) == null || e.observe(t);
		})), n();
	}), l && !c && p.observe(l), t && p.observe(t));
	let m, h = c ? cr(e) : null;
	c && g();
	function g() {
		let t = cr(e);
		h && !Or(h, t) && n(), h = t, m = requestAnimationFrame(g);
	}
	return n(), () => {
		var e;
		u.forEach((e) => {
			i && e.removeEventListener("scroll", n), a && e.removeEventListener("resize", n);
		}), d?.(), (e = p) == null || e.disconnect(), p = null, c && cancelAnimationFrame(m);
	};
}
var jr = Pn, Mr = Fn, Nr = On, Pr = Ln, Fr = jn, Ir = Dn, Lr = In, Rr = (e, t, n) => {
	let r = /* @__PURE__ */ new Map(), i = n ?? {}, a = {
		...Dr,
		...i.platform,
		_c: r
	};
	return En(e, t, {
		...i,
		platform: a
	});
};
// ../../../../../code/personal/gpt/turb-gpt-free-register/frontend/node_modules/@floating-ui/vue/dist/floating-ui.vue.mjs
function zr(e) {
	return typeof e == "object" && !!e && "$el" in e;
}
function Br(e) {
	if (zr(e)) {
		let t = e.$el;
		return zn(t) && q(t) === "#comment" ? null : t;
	}
	return e;
}
function Vr(e) {
	return {
		name: "arrow",
		options: e,
		fn(t) {
			let n = Br(T(e.element));
			return n == null ? {} : Ir({
				element: n,
				padding: e.padding
			}).fn(t);
		}
	};
}
function Hr(e) {
	return typeof window > "u" ? 1 : (e.ownerDocument.defaultView || window).devicePixelRatio || 1;
}
function Ur(e, t) {
	let n = Hr(e);
	return Math.round(t * n) / n;
}
function Wr(e, t, n) {
	n === void 0 && (n = {});
	let r = n.whileElementsMounted, i = M(() => T(n.open) ?? !0), a = M(() => T(n.middleware)), o = M(() => T(n.placement) ?? "bottom"), c = M(() => T(n.strategy) ?? "absolute"), l = M(() => T(n.transform) ?? !0), u = M(() => Br(e.value)), d = M(() => Br(t.value)), f = D(0), p = D(0), m = D(c.value), h = D(o.value), g = ie({}), _ = D(!1), v = M(() => {
		let e = {
			position: m.value,
			left: "0",
			top: "0"
		};
		if (!d.value) return e;
		let t = Ur(d.value, f.value), n = Ur(d.value, p.value);
		return l.value ? {
			...e,
			transform: "translate(" + t + "px, " + n + "px)",
			...Hr(d.value) >= 1.5 && { willChange: "transform" }
		} : {
			position: m.value,
			left: t + "px",
			top: n + "px"
		};
	}), y;
	function b() {
		if (u.value == null || d.value == null) return;
		let e = i.value;
		Rr(u.value, d.value, {
			middleware: a.value,
			placement: o.value,
			strategy: c.value
		}).then((t) => {
			f.value = t.x, p.value = t.y, m.value = t.strategy, h.value = t.placement, g.value = t.middlewareData, _.value = e !== !1;
		});
	}
	function x() {
		typeof y == "function" && (y(), y = void 0);
	}
	function w() {
		x(), r === void 0 ? b() : u.value != null && d.value != null && (y = r(u.value, d.value, b));
	}
	function E() {
		i.value || (_.value = !1);
	}
	return s([
		a,
		o,
		c,
		i
	], b, { flush: "sync" }), s([u, d], w, { flush: "sync" }), s(i, E, { flush: "sync" }), S() && C(x), {
		x: ue(f),
		y: ue(p),
		strategy: ue(m),
		placement: ue(h),
		middlewareData: ue(g),
		isPositioned: ue(_),
		floatingStyles: v,
		update: b
	};
}
// ../../../../../code/personal/gpt/turb-gpt-free-register/frontend/node_modules/reka-ui/dist/Popper/PopperContent.js
var Gr = ["dir"], Kr = {
	side: "bottom",
	sideOffset: 0,
	sideFlip: !0,
	align: "center",
	alignOffset: 0,
	alignFlip: !0,
	arrowPadding: 0,
	hideShiftedArrow: !0,
	avoidCollisions: !0,
	collisionBoundary: () => [],
	collisionPadding: 0,
	sticky: "partial",
	hideWhenDetached: !1,
	positionStrategy: "fixed",
	updatePositionStrategy: "optimized",
	prioritizePosition: !1
}, [qr, Jr] = /*#__PURE__*/ me("PopperContent"), Yr = /* @__PURE__ */ n({
	inheritAttrs: !1,
	__name: "PopperContent",
	props: /* @__PURE__ */ f({
		memoDependencies: {
			type: Array,
			required: !1
		},
		side: {
			type: null,
			required: !1
		},
		sideOffset: {
			type: Number,
			required: !1
		},
		sideFlip: {
			type: Boolean,
			required: !1
		},
		align: {
			type: null,
			required: !1
		},
		alignOffset: {
			type: Number,
			required: !1
		},
		alignFlip: {
			type: Boolean,
			required: !1
		},
		avoidCollisions: {
			type: Boolean,
			required: !1
		},
		collisionBoundary: {
			type: null,
			required: !1
		},
		collisionPadding: {
			type: [Number, Object],
			required: !1
		},
		arrowPadding: {
			type: Number,
			required: !1
		},
		hideShiftedArrow: {
			type: Boolean,
			required: !1
		},
		sticky: {
			type: String,
			required: !1
		},
		hideWhenDetached: {
			type: Boolean,
			required: !1
		},
		positionStrategy: {
			type: String,
			required: !1
		},
		updatePositionStrategy: {
			type: String,
			required: !1
		},
		disableUpdateOnLayoutShift: {
			type: Boolean,
			required: !1
		},
		prioritizePosition: {
			type: Boolean,
			required: !1
		},
		reference: {
			type: null,
			required: !1
		},
		dir: {
			type: String,
			required: !1
		},
		asChild: {
			type: Boolean,
			required: !1
		},
		as: {
			type: null,
			required: !1
		}
	}, { ...Kr }),
	emits: ["placed"],
	setup(e, { emit: t }) {
		let n = e, r = t, i = qt(), { forwardRef: s, currentElement: c } = L(), l = et(M(() => n.dir)), u = D(), d = D(), { width: f, height: p } = vt(d), m = M(() => n.side + (n.align === "center" ? "" : `-${n.align}`)), g = M(() => typeof n.collisionPadding == "number" ? n.collisionPadding : {
			top: 0,
			right: 0,
			bottom: 0,
			left: 0,
			...n.collisionPadding
		}), _ = M(() => Array.isArray(n.collisionBoundary) ? n.collisionBoundary : [n.collisionBoundary]), y = M(() => ({
			padding: g.value,
			boundary: _.value.filter(Zt),
			altBoundary: _.value.length > 0
		})), x = M(() => ({
			mainAxis: n.sideFlip,
			crossAxis: n.alignFlip
		})), S = M(() => [
			jr({
				mainAxis: n.sideOffset + p.value,
				alignmentAxis: n.alignOffset
			}),
			n.prioritizePosition && n.avoidCollisions && Nr({
				...y.value,
				...x.value
			}),
			n.avoidCollisions && Mr({
				mainAxis: !0,
				crossAxis: !!n.prioritizePosition,
				limiter: n.sticky === "partial" ? Lr() : void 0,
				...y.value
			}),
			!n.prioritizePosition && n.avoidCollisions && Nr({
				...y.value,
				...x.value
			}),
			Pr({
				...y.value,
				apply: ({ elements: e, rects: t, availableWidth: n, availableHeight: r }) => {
					let { width: i, height: a } = t.reference, o = e.floating.style;
					o.setProperty("--reka-popper-available-width", `${n}px`), o.setProperty("--reka-popper-available-height", `${r}px`), o.setProperty("--reka-popper-anchor-width", `${i}px`), o.setProperty("--reka-popper-anchor-height", `${a}px`);
				}
			}),
			d.value && Vr({
				element: d.value,
				padding: n.arrowPadding
			}),
			Qt({
				arrowWidth: f.value,
				arrowHeight: p.value,
				dir: l.value
			}),
			n.hideWhenDetached && Fr({
				strategy: "referenceHidden",
				...y.value
			})
		]), { floatingStyles: C, placement: w, isPositioned: T, middlewareData: E, update: ee } = Wr(M(() => n.reference ?? i.anchor.value), u, {
			strategy: n.positionStrategy,
			placement: m,
			whileElementsMounted: (...e) => Ar(...e, {
				layoutShift: !n.disableUpdateOnLayoutShift,
				animationFrame: n.updatePositionStrategy === "always"
			}),
			middleware: S
		}), O = M(() => $t(w.value)[0]), A = M(() => $t(w.value)[1]);
		b(() => {
			T.value && r("placed");
		});
		let ne = M(() => {
			let e = E.value.arrow?.centerOffset !== 0;
			return n.hideShiftedArrow && e;
		}), re = D("");
		return v(() => {
			c.value && (re.value = window.getComputedStyle(c.value).zIndex);
		}), Jr({
			placedSide: O,
			onArrowChange: (e) => d.value = e,
			arrowX: M(() => E.value.arrow?.x ?? 0),
			arrowY: M(() => E.value.arrow?.y ?? 0),
			shouldHideArrow: ne
		}), (e, t) => (a(), pe("div", {
			ref_key: "floatingRef",
			ref: u,
			"data-reka-popper-content-wrapper": "",
			dir: N(l),
			style: te({
				...N(C),
				transform: N(T) ? N(C).transform : "translate(0, -200%)",
				minWidth: "max-content",
				zIndex: re.value,
				"--reka-popper-transform-origin": [N(E).transformOrigin?.x, N(E).transformOrigin?.y].join(" "),
				...N(E).hide?.referenceHidden && {
					visibility: "hidden",
					pointerEvents: "none"
				}
			})
		}, [n.memoDependencies ? ce([
			n.asChild,
			n.as,
			O.value,
			A.value,
			N(T),
			...Object.values(e.$attrs),
			...n.memoDependencies
		], () => (a(), k(N(R), j({
			key: 0,
			ref: N(s)
		}, e.$attrs, {
			"as-child": n.asChild,
			as: n.as,
			"data-side": O.value,
			"data-align": A.value,
			style: { animation: N(T) ? void 0 : "none" }
		}), {
			default: o(() => [h(e.$slots, "default")]),
			_: 3
		}, 16, [
			"as-child",
			"as",
			"data-side",
			"data-align",
			"style"
		])), t, 0) : (a(), k(N(R), j({
			key: 1,
			ref: N(s)
		}, e.$attrs, {
			"as-child": n.asChild,
			as: n.as,
			"data-side": O.value,
			"data-align": A.value,
			dir: N(l),
			style: { animation: N(T) ? void 0 : "none" }
		}), {
			default: o(() => [h(e.$slots, "default")]),
			_: 3
		}, 16, [
			"as-child",
			"as",
			"data-side",
			"data-align",
			"dir",
			"style"
		]))], 12, Gr));
	}
}), [Xr, Zr] = /*#__PURE__*/ me("PopoverRoot"), Qr = /* @__PURE__ */ n({
	__name: "PopoverRoot",
	props: {
		defaultOpen: {
			type: Boolean,
			required: !1,
			default: !1
		},
		open: {
			type: Boolean,
			required: !1,
			default: void 0
		},
		modal: {
			type: Boolean,
			required: !1,
			default: !1
		}
	},
	emits: ["update:open"],
	setup(e, { emit: t }) {
		let n = e, r = t, { modal: i } = A(n), s = Re(n, "open", r, {
			defaultValue: n.defaultOpen,
			passive: n.open === void 0
		});
		return Zr({
			contentId: "",
			triggerId: "",
			modal: i,
			open: s,
			onOpenChange: (e) => {
				s.value = e;
			},
			onOpenToggle: () => {
				s.value = !s.value;
			},
			triggerElement: D(),
			hasCustomAnchor: D(!1)
		}), (e, t) => (a(), k(N(Yt), null, {
			default: o(() => [h(e.$slots, "default", {
				open: N(s),
				close: () => s.value = !1
			})]),
			_: 3
		}));
	}
}), $r = /* @__PURE__ */ n({
	__name: "PopoverContentImpl",
	props: {
		trapFocus: {
			type: Boolean,
			required: !1
		},
		memoDependencies: {
			type: Array,
			required: !1
		},
		side: {
			type: null,
			required: !1
		},
		sideOffset: {
			type: Number,
			required: !1
		},
		sideFlip: {
			type: Boolean,
			required: !1
		},
		align: {
			type: null,
			required: !1
		},
		alignOffset: {
			type: Number,
			required: !1
		},
		alignFlip: {
			type: Boolean,
			required: !1
		},
		avoidCollisions: {
			type: Boolean,
			required: !1
		},
		collisionBoundary: {
			type: null,
			required: !1
		},
		collisionPadding: {
			type: [Number, Object],
			required: !1
		},
		arrowPadding: {
			type: Number,
			required: !1
		},
		hideShiftedArrow: {
			type: Boolean,
			required: !1
		},
		sticky: {
			type: String,
			required: !1
		},
		hideWhenDetached: {
			type: Boolean,
			required: !1
		},
		positionStrategy: {
			type: String,
			required: !1
		},
		updatePositionStrategy: {
			type: String,
			required: !1
		},
		disableUpdateOnLayoutShift: {
			type: Boolean,
			required: !1
		},
		prioritizePosition: {
			type: Boolean,
			required: !1
		},
		reference: {
			type: null,
			required: !1
		},
		dir: {
			type: String,
			required: !1
		},
		asChild: {
			type: Boolean,
			required: !1
		},
		as: {
			type: null,
			required: !1
		},
		disableOutsidePointerEvents: {
			type: Boolean,
			required: !1
		}
	},
	emits: [
		"escapeKeyDown",
		"pointerDownOutside",
		"focusOutside",
		"interactOutside",
		"openAutoFocus",
		"closeAutoFocus"
	],
	setup(e, { emit: t }) {
		let n = e, r = t, i = at(Oe(n, "trapFocus", "disableOutsidePointerEvents")), { forwardRef: s } = L(), c = Xr();
		return rt(), (t, n) => (a(), k(N(Gt), {
			"as-child": "",
			loop: "",
			trapped: e.trapFocus,
			onMountAutoFocus: n[5] ||= (e) => r("openAutoFocus", e),
			onUnmountAutoFocus: n[6] ||= (e) => r("closeAutoFocus", e)
		}, {
			default: o(() => [g(N(jt), {
				"as-child": "",
				"disable-outside-pointer-events": e.disableOutsidePointerEvents,
				onPointerDownOutside: n[0] ||= (e) => r("pointerDownOutside", e),
				onInteractOutside: n[1] ||= (e) => r("interactOutside", e),
				onEscapeKeyDown: n[2] ||= (e) => r("escapeKeyDown", e),
				onFocusOutside: n[3] ||= (e) => r("focusOutside", e),
				onDismiss: n[4] ||= (e) => N(c).onOpenChange(!1)
			}, {
				default: o(() => [g(N(Yr), j(N(i), {
					id: N(c).contentId,
					ref: N(s),
					"data-state": N(c).open.value ? "open" : "closed",
					"aria-labelledby": N(c).triggerId,
					style: {
						"--reka-popover-content-transform-origin": "var(--reka-popper-transform-origin)",
						"--reka-popover-content-available-width": "var(--reka-popper-available-width)",
						"--reka-popover-content-available-height": "var(--reka-popper-available-height)",
						"--reka-popover-trigger-width": "var(--reka-popper-anchor-width)",
						"--reka-popover-trigger-height": "var(--reka-popper-anchor-height)"
					},
					role: "dialog"
				}), {
					default: o(() => [h(t.$slots, "default")]),
					_: 3
				}, 16, [
					"id",
					"data-state",
					"aria-labelledby"
				])]),
				_: 3
			}, 8, ["disable-outside-pointer-events"])]),
			_: 3
		}, 8, ["trapped"]));
	}
}), ei = /* @__PURE__ */ n({
	__name: "PopoverContentModal",
	props: {
		memoDependencies: {
			type: Array,
			required: !1
		},
		side: {
			type: null,
			required: !1
		},
		sideOffset: {
			type: Number,
			required: !1
		},
		sideFlip: {
			type: Boolean,
			required: !1
		},
		align: {
			type: null,
			required: !1
		},
		alignOffset: {
			type: Number,
			required: !1
		},
		alignFlip: {
			type: Boolean,
			required: !1
		},
		avoidCollisions: {
			type: Boolean,
			required: !1
		},
		collisionBoundary: {
			type: null,
			required: !1
		},
		collisionPadding: {
			type: [Number, Object],
			required: !1
		},
		arrowPadding: {
			type: Number,
			required: !1
		},
		hideShiftedArrow: {
			type: Boolean,
			required: !1
		},
		sticky: {
			type: String,
			required: !1
		},
		hideWhenDetached: {
			type: Boolean,
			required: !1
		},
		positionStrategy: {
			type: String,
			required: !1
		},
		updatePositionStrategy: {
			type: String,
			required: !1
		},
		disableUpdateOnLayoutShift: {
			type: Boolean,
			required: !1
		},
		prioritizePosition: {
			type: Boolean,
			required: !1
		},
		reference: {
			type: null,
			required: !1
		},
		dir: {
			type: String,
			required: !1
		},
		asChild: {
			type: Boolean,
			required: !1
		},
		as: {
			type: null,
			required: !1
		},
		disableOutsidePointerEvents: {
			type: Boolean,
			required: !1
		}
	},
	emits: [
		"escapeKeyDown",
		"pointerDownOutside",
		"focusOutside",
		"interactOutside",
		"openAutoFocus",
		"closeAutoFocus"
	],
	setup(e, { emit: t }) {
		let n = e, r = t, i = Xr(), s = D(!1);
		Ze(!0);
		let c = ot(n, r), { forwardRef: l, currentElement: u } = L();
		return gt(u), (e, t) => (a(), k($r, j(N(c), {
			ref: N(l),
			"trap-focus": N(i).open.value,
			"disable-outside-pointer-events": "",
			onCloseAutoFocus: t[0] ||= re((e) => {
				r("closeAutoFocus", e), s.value || N(i).triggerElement.value?.focus();
			}, ["prevent"]),
			onPointerDownOutside: t[1] ||= (e) => {
				r("pointerDownOutside", e);
				let t = e.detail.originalEvent, n = t.button === 0 && t.ctrlKey === !0, i = t.button === 2 || n;
				s.value = i;
			},
			onFocusOutside: t[2] ||= re(() => {}, ["prevent"])
		}), {
			default: o(() => [h(e.$slots, "default")]),
			_: 3
		}, 16, ["trap-focus"]));
	}
}), ti = /* @__PURE__ */ n({
	__name: "PopoverContentNonModal",
	props: {
		memoDependencies: {
			type: Array,
			required: !1
		},
		side: {
			type: null,
			required: !1
		},
		sideOffset: {
			type: Number,
			required: !1
		},
		sideFlip: {
			type: Boolean,
			required: !1
		},
		align: {
			type: null,
			required: !1
		},
		alignOffset: {
			type: Number,
			required: !1
		},
		alignFlip: {
			type: Boolean,
			required: !1
		},
		avoidCollisions: {
			type: Boolean,
			required: !1
		},
		collisionBoundary: {
			type: null,
			required: !1
		},
		collisionPadding: {
			type: [Number, Object],
			required: !1
		},
		arrowPadding: {
			type: Number,
			required: !1
		},
		hideShiftedArrow: {
			type: Boolean,
			required: !1
		},
		sticky: {
			type: String,
			required: !1
		},
		hideWhenDetached: {
			type: Boolean,
			required: !1
		},
		positionStrategy: {
			type: String,
			required: !1
		},
		updatePositionStrategy: {
			type: String,
			required: !1
		},
		disableUpdateOnLayoutShift: {
			type: Boolean,
			required: !1
		},
		prioritizePosition: {
			type: Boolean,
			required: !1
		},
		reference: {
			type: null,
			required: !1
		},
		dir: {
			type: String,
			required: !1
		},
		asChild: {
			type: Boolean,
			required: !1
		},
		as: {
			type: null,
			required: !1
		},
		disableOutsidePointerEvents: {
			type: Boolean,
			required: !1
		}
	},
	emits: [
		"escapeKeyDown",
		"pointerDownOutside",
		"focusOutside",
		"interactOutside",
		"openAutoFocus",
		"closeAutoFocus"
	],
	setup(e, { emit: t }) {
		let n = e, r = t, i = Xr(), s = D(!1), c = D(!1), l = ot(n, r);
		return (e, t) => (a(), k($r, j(N(l), {
			"trap-focus": !1,
			"disable-outside-pointer-events": !1,
			onCloseAutoFocus: t[0] ||= (e) => {
				r("closeAutoFocus", e), e.defaultPrevented || (s.value || N(i).triggerElement.value?.focus(), e.preventDefault()), s.value = !1, c.value = !1;
			},
			onInteractOutside: t[1] ||= async (e) => {
				r("interactOutside", e), e.defaultPrevented || (s.value = !0, e.detail.originalEvent.type === "pointerdown" && (c.value = !0));
				let t = e.target;
				N(i).triggerElement.value?.contains(t) && e.preventDefault(), e.detail.originalEvent.type === "focusin" && c.value && e.preventDefault();
			}
		}), {
			default: o(() => [h(e.$slots, "default")]),
			_: 3
		}, 16));
	}
}), ni = /* @__PURE__ */ n({
	__name: "PopoverContent",
	props: {
		forceMount: {
			type: Boolean,
			required: !1
		},
		memoDependencies: {
			type: Array,
			required: !1
		},
		side: {
			type: null,
			required: !1
		},
		sideOffset: {
			type: Number,
			required: !1
		},
		sideFlip: {
			type: Boolean,
			required: !1
		},
		align: {
			type: null,
			required: !1
		},
		alignOffset: {
			type: Number,
			required: !1
		},
		alignFlip: {
			type: Boolean,
			required: !1
		},
		avoidCollisions: {
			type: Boolean,
			required: !1
		},
		collisionBoundary: {
			type: null,
			required: !1
		},
		collisionPadding: {
			type: [Number, Object],
			required: !1
		},
		arrowPadding: {
			type: Number,
			required: !1
		},
		hideShiftedArrow: {
			type: Boolean,
			required: !1
		},
		sticky: {
			type: String,
			required: !1
		},
		hideWhenDetached: {
			type: Boolean,
			required: !1
		},
		positionStrategy: {
			type: String,
			required: !1
		},
		updatePositionStrategy: {
			type: String,
			required: !1
		},
		disableUpdateOnLayoutShift: {
			type: Boolean,
			required: !1
		},
		prioritizePosition: {
			type: Boolean,
			required: !1
		},
		reference: {
			type: null,
			required: !1
		},
		dir: {
			type: String,
			required: !1
		},
		asChild: {
			type: Boolean,
			required: !1
		},
		as: {
			type: null,
			required: !1
		},
		disableOutsidePointerEvents: {
			type: Boolean,
			required: !1
		}
	},
	emits: [
		"escapeKeyDown",
		"pointerDownOutside",
		"focusOutside",
		"interactOutside",
		"openAutoFocus",
		"closeAutoFocus"
	],
	setup(e, { emit: t }) {
		let n = e, r = t, i = Xr(), s = ot(n, r), { forwardRef: c } = L();
		return i.contentId ||= _t(void 0, "reka-popover-content"), (t, n) => (a(), k(N(St), { present: e.forceMount || N(i).open.value }, {
			default: o(() => [N(i).modal.value ? (a(), k(ei, j({ key: 0 }, N(s), { ref: N(c) }), {
				default: o(() => [h(t.$slots, "default")]),
				_: 3
			}, 16)) : (a(), k(ti, j({ key: 1 }, N(s), { ref: N(c) }), {
				default: o(() => [h(t.$slots, "default")]),
				_: 3
			}, 16))]),
			_: 3
		}, 8, ["present"]));
	}
}), ri = /* @__PURE__ */ n({
	__name: "PopoverPortal",
	props: {
		to: {
			type: null,
			required: !1
		},
		disabled: {
			type: Boolean,
			required: !1
		},
		defer: {
			type: Boolean,
			required: !1
		},
		forceMount: {
			type: Boolean,
			required: !1
		}
	},
	setup(e) {
		let t = e;
		return (e, n) => (a(), k(N(Kt), fe(_(t)), {
			default: o(() => [h(e.$slots, "default")]),
			_: 3
		}, 16));
	}
}), ii = /* @__PURE__ */ n({
	__name: "PopoverTrigger",
	props: {
		asChild: {
			type: Boolean,
			required: !1
		},
		as: {
			type: null,
			required: !1,
			default: "button"
		}
	},
	setup(e) {
		let n = e, r = Xr(), { forwardRef: i, currentElement: s } = L();
		return r.triggerId ||= _t(void 0, "reka-popover-trigger"), r.contentId ||= _t(void 0, "reka-popover-content"), u(() => {
			r.triggerElement.value = s.value;
		}), (s, c) => (a(), k(t(N(r).hasCustomAnchor.value ? N(R) : N(Xt)), { "as-child": "" }, {
			default: o(() => [g(N(R), {
				id: N(r).triggerId,
				ref: N(i),
				type: e.as === "button" ? "button" : void 0,
				"aria-haspopup": "dialog",
				"aria-expanded": N(r).open.value,
				"aria-controls": N(r).open.value ? N(r).contentId : void 0,
				"data-state": N(r).open.value ? "open" : "closed",
				as: e.as,
				"as-child": n.asChild,
				onClick: N(r).onOpenToggle
			}, {
				default: o(() => [h(s.$slots, "default")]),
				_: 3
			}, 8, [
				"id",
				"type",
				"aria-expanded",
				"aria-controls",
				"data-state",
				"as",
				"as-child",
				"onClick"
			])]),
			_: 3
		}));
	}
});
export { Re as _, Xr as a, jt as c, _t as d, gt as f, Ze as g, tt as h, Qr as i, R as l, L as m, ri as n, Kt as o, ot as p, ni as r, Gt as s, ii as t, St as u, F as v, me as y };
