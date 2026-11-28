//! 伪 window：直接从 Python oracle 导出的 `src/env_dump.json` 重建。
//!
//! 背景：环境字段（screen/navigator/performance/Math…）会直接进入 sentinel 的
//! token 载荷，任何一处差异都会让 `t` 变化。所以这里不再手写字段，而是由
//! `tools/dump_env.py` 把 Python VM 的 `ctx.window` 递归导出成 JSON，本模块按
//! **导出顺序** 原样重建：
//!
//! * `{"$o": [[k, v], ...]}` — 有序键值对（serde_json 的 map 会排序，所以键序
//!   必须放在数组里）
//! * `{"$fn": path, "$b": behaviour}` — 环境函数，Rust 侧按 `$b` 派发
//! * `{"$self": true}` — 回指 window（self/top/parent/globalThis）
//! * `{"$k": "d"|"p"}` — `d` = Python dict（可 JSON 序列化），`p` = stub 实例
//! * `{"$wild": ...}` — Python 侧带 `__getattr__` 兜底的 stub
//!
//! 重新生成：
//! `python tools/dump_env.py`（固定 profile={}、device_id=x 的 oracle 环境）
use crate::value::*;
use std::rc::Rc;

const ENV_DUMP: &str = include_str!("env_dump.json");

/// 仅严格重放启用的环境配置；隐藏键不会进入 JS 枚举和 JSON。
pub const DEVICE_TIMEZONE_KEY: &str = "$device_timezone";
pub const DEVICE_WEBGL_VENDOR_KEY: &str = "$device_webgl_vendor";
pub const DEVICE_WEBGL_RENDERER_KEY: &str = "$device_webgl_renderer";
pub const DEFAULT_WEBGL_VENDOR: &str = "Google Inc. (Intel)";
pub const DEFAULT_WEBGL_RENDERER: &str =
    "ANGLE (Intel, Intel(R) UHD Graphics Direct3D11 vs_5_0 ps_5_0, D3D11)";

fn s(v: &str) -> Value {
    Value::Str(Rc::from(v))
}

/// 无接收者的环境函数
pub fn b(name: &str) -> Value {
    Value::Env(Rc::new(EnvFn { b: Rc::from(name), this: None }))
}

/// 绑定到某个对象的环境函数（= Python 的 bound method）
pub fn bm(name: &str, this: &ObjRef) -> Value {
    Value::Env(Rc::new(EnvFn {
        b: Rc::from(name),
        this: Some(Value::Obj(this.clone())),
    }))
}

/// ElementStub 的事件属性（顺序与 Python 侧一致）
const ELEMENT_EVENTS: [&str; 12] = [
    "oninput", "onchange", "onclick", "onkeydown", "onkeyup", "onpaste", "onfocus", "onblur",
    "onsubmit", "onmousemove", "onmouseover", "onscroll",
];

/// DocumentStub / ElementStub 方法表（行为名与 dump_env.py 的 `$b` 一致）
const ELEMENT_METHODS: [(&str, &str); 14] = [
    ("appendChild", "ElementStub.appendChild"),
    ("removeChild", "ElementStub.removeChild"),
    ("insertBefore", "ElementStub.insertBefore"),
    ("getAttribute", "ElementStub.getAttribute"),
    ("setAttribute", "ElementStub.setAttribute"),
    ("getContext", "ElementStub.getContext"),
    ("toDataURL", "ElementStub.toDataURL"),
    ("toBlob", "ElementStub.toBlob"),
    ("getBoundingClientRect", "ElementStub.getBoundingClientRect"),
    ("getClientRects", "ElementStub.getClientRects"),
    ("addEventListener", "ElementStub.addEventListener"),
    ("removeEventListener", "ElementStub.removeEventListener"),
    ("querySelector", "ElementStub.querySelector"),
    ("querySelectorAll", "ElementStub.querySelectorAll"),
];

/// `ElementStub(tag)`：document.createElement / createElementNS 等返回的节点。
pub fn element(tag: &str) -> ObjRef {
    let obj = new_obj(vec![]);
    let mut pairs: Vec<(String, Value)> = Vec::new();
    pairs.push(("tagName".into(), s(&tag.to_uppercase())));
    pairs.push(("style".into(), Value::Obj(new_obj(vec![]))));
    pairs.push(("children".into(), Value::Arr(new_arr(vec![]))));
    pairs.push(("parentNode".into(), Value::Null));
    pairs.push(("value".into(), s("")));
    pairs.push(("checked".into(), Value::Bool(false)));
    pairs.push(("disabled".into(), Value::Bool(false)));
    for ev in ELEMENT_EVENTS {
        pairs.push((ev.to_string(), Value::Null));
    }
    for (name, behaviour) in ELEMENT_METHODS {
        pairs.push((name.to_string(), bm(behaviour, &obj)));
    }
    pairs.push((HIDDEN_KIND.to_string(), s("p")));
    *obj.borrow_mut() = pairs;
    obj
}

/// `_Ctx2D()`
pub fn ctx2d() -> ObjRef {
    let obj = new_obj(vec![]);
    let mut pairs: Vec<(String, Value)> = Vec::new();
    pairs.push(("canvas".into(), Value::Null));
    pairs.push(("fillStyle".into(), s("")));
    pairs.push(("strokeStyle".into(), s("")));
    pairs.push(("lineWidth".into(), Value::Num(1.0)));
    pairs.push(("font".into(), s("10px sans-serif")));
    pairs.push(("textAlign".into(), s("start")));
    pairs.push(("textBaseline".into(), s("alphabetic")));
    pairs.push(("globalAlpha".into(), Value::Num(1.0)));
    pairs.push(("globalCompositeOperation".into(), s("source-over")));
    pairs.push(("measureText".into(), bm("Ctx2D.measureText", &obj)));
    pairs.push(("getImageData".into(), bm("Ctx2D.getImageData", &obj)));
    pairs.push(("createImageData".into(), bm("Ctx2D.createImageData", &obj)));
    pairs.push(("createLinearGradient".into(), bm("Ctx2D.gradient", &obj)));
    pairs.push(("createRadialGradient".into(), bm("Ctx2D.gradient", &obj)));
    pairs.push((HIDDEN_KIND.to_string(), s("p")));
    pairs.push((HIDDEN_WILD.to_string(), s("wild_none")));
    *obj.borrow_mut() = pairs;
    obj
}

/// `_WebGL(canvas)`
pub fn webgl(canvas: &Value) -> ObjRef {
    let obj = new_obj(vec![]);
    let mut pairs: Vec<(String, Value)> = Vec::new();
    pairs.push(("canvas".into(), canvas.clone()));
    pairs.push(("VENDOR".into(), Value::Num(7936.0)));
    pairs.push(("RENDERER".into(), Value::Num(7937.0)));
    pairs.push(("UNMASKED_VENDOR_WEBGL".into(), Value::Num(37445.0)));
    pairs.push(("UNMASKED_RENDERER_WEBGL".into(), Value::Num(37446.0)));
    pairs.push(("getExtension".into(), bm("WebGL.getExtension", &obj)));
    pairs.push(("getParameter".into(), bm("WebGL.getParameter", &obj)));
    pairs.push((
        "getSupportedExtensions".into(),
        bm("WebGL.getSupportedExtensions", &obj),
    ));
    pairs.push((HIDDEN_KIND.to_string(), s("p")));
    pairs.push((HIDDEN_WILD.to_string(), s("wild_obj")));
    *obj.borrow_mut() = pairs;
    obj
}

/// `StorageStub()`：localStorage / sessionStorage
pub fn storage() -> ObjRef {
    let obj = new_obj(vec![]);
    let mut pairs: Vec<(String, Value)> = Vec::new();
    pairs.push(("_d".into(), Value::Obj(new_obj(vec![]))));
    for (name, behaviour) in [
        ("getItem", "StorageStub.getItem"),
        ("setItem", "StorageStub.setItem"),
        ("removeItem", "StorageStub.removeItem"),
        ("clear", "StorageStub.clear"),
        ("key", "StorageStub.key"),
    ] {
        pairs.push((name.to_string(), bm(behaviour, &obj)));
    }
    pairs.push(("length".into(), Value::Num(0.0)));
    pairs.push((HIDDEN_KIND.to_string(), s("p")));
    *obj.borrow_mut() = pairs;
    obj
}

/// `SetStub()` / `MapStub()` / `WeakSetStub()` / `WeakMapStub()`
pub fn set_like() -> ObjRef {
    let obj = new_obj(vec![]);
    let mut pairs: Vec<(String, Value)> = Vec::new();
    pairs.push(("_s".into(), Value::Arr(new_arr(vec![]))));
    for (name, behaviour) in [
        ("add", "SetStub.add"),
        ("has", "SetStub.has"),
        ("delete", "SetStub.delete"),
        ("clear", "SetStub.clear"),
        ("values", "SetStub.values"),
        ("keys", "SetStub.keys"),
        ("forEach", "SetStub.forEach"),
    ] {
        pairs.push((name.to_string(), bm(behaviour, &obj)));
    }
    pairs.push(("size".into(), Value::Num(0.0)));
    pairs.push((HIDDEN_KIND.to_string(), s("p")));
    *obj.borrow_mut() = pairs;
    obj
}

// ------------------------------------------------------------ dump 重建

fn build_node(node: &serde_json::Value, root: &ObjRef, this: Option<&ObjRef>) -> Value {
    match node {
        serde_json::Value::Null => Value::Null,
        serde_json::Value::Bool(v) => Value::Bool(*v),
        serde_json::Value::Number(n) => Value::Num(n.as_f64().unwrap_or(f64::NAN)),
        serde_json::Value::String(v) => s(v),
        serde_json::Value::Array(items) => {
            Value::Arr(new_arr(items.iter().map(|x| build_node(x, root, None)).collect()))
        }
        serde_json::Value::Object(map) => {
            if let Some(special) = map.get("$num").and_then(|v| v.as_str()) {
                return Value::Num(match special {
                    "NaN" => f64::NAN,
                    "Infinity" => f64::INFINITY,
                    _ => f64::NEG_INFINITY,
                });
            }
            if map.contains_key("$self") {
                return Value::Obj(root.clone());
            }
            if map.contains_key("$null") {
                return Value::Null;
            }
            if let Some(behaviour) = map.get("$b").and_then(|v| v.as_str()) {
                if !map.contains_key("$o") {
                    return match this {
                        Some(obj) => bm(behaviour, obj),
                        None => b(behaviour),
                    };
                }
            }
            let obj = new_obj(vec![]);
            let mut pairs: Vec<(String, Value)> = Vec::new();
            if let Some(items) = map.get("$o").and_then(|v| v.as_array()) {
                for pair in items {
                    let Some(kv) = pair.as_array() else { continue };
                    if kv.len() != 2 {
                        continue;
                    }
                    let Some(k) = kv[0].as_str() else { continue };
                    pairs.push((k.to_string(), build_node(&kv[1], root, Some(&obj))));
                }
            }
            let kind = map.get("$k").and_then(|v| v.as_str()).unwrap_or("d");
            pairs.push((HIDDEN_KIND.to_string(), s(kind)));
            if let Some(behaviour) = map.get("$b").and_then(|v| v.as_str()) {
                pairs.push((HIDDEN_CALL.to_string(), bm(behaviour, &obj)));
            }
            if let Some(wild) = map.get("$wild").and_then(|v| v.as_str()) {
                pairs.push((HIDDEN_WILD.to_string(), s(wild)));
            }
            *obj.borrow_mut() = pairs;
            Value::Obj(obj)
        }
    }
}

fn from_dump() -> Option<ObjRef> {
    let parsed: serde_json::Value = serde_json::from_str(ENV_DUMP).ok()?;
    let root = new_obj(vec![]);
    let items = parsed.get("$o")?.as_array()?;
    let mut pairs: Vec<(String, Value)> = Vec::with_capacity(items.len() + 1);
    for pair in items {
        let kv = pair.as_array()?;
        if kv.len() != 2 {
            continue;
        }
        let k = kv[0].as_str()?;
        pairs.push((k.to_string(), build_node(&kv[1], &root, Some(&root))));
    }
    let kind = parsed.get("$k").and_then(|v| v.as_str()).unwrap_or("d");
    pairs.push((HIDDEN_KIND.to_string(), s(kind)));
    *root.borrow_mut() = pairs;
    Some(root)
}

/// 构建伪 window。
///
/// **参数当前不参与构建**：`env_dump.json` 来自 oracle 的 `profile={}` /
/// `device_id=x`，字节级一致要求环境常量（1920x1080、en-US、Chrome/152 UA…）
/// 与 oracle 完全相同。等环境改成按 profile 重新生成 dump（或补一套参数覆盖
/// 逻辑）之后再把 4 个参数接回来。
pub fn build_window(ua: &str, lang: &str, width: i64, height: i64) -> ObjRef {
    match from_dump() {
        Some(w) => w,
        None => {
            eprintln!("[env] src/env_dump.json 解析失败：退回手写环境（字段较少）");
            build_window_manual(ua, lang, width, height)
        }
    }
}

/// 环境里与指纹相关的字段（对应 Python `VM._env` 里从 `profile` 取的那些键）。
///
/// `Default::default()` == oracle 用的 `profile={}`，即 [`build_window`] 的默认环境。
#[derive(Clone, Debug)]
pub struct EnvProfile {
    pub user_agent: String,
    pub language: String,
    pub languages: Vec<String>,
    pub platform: String,
    pub vendor: String,
    pub hardware_concurrency: i64,
    pub device_memory: i64,
    pub max_touch_points: i64,
    pub screen_width: i64,
    pub screen_height: i64,
    pub device_pixel_ratio: f64,
    pub timezone: String,
    pub webgl_vendor: String,
    pub webgl_renderer: String,
    /// 普通注册继续使用旧 VM；只有严格重放启用这些运行时覆盖。
    pub enable_runtime_overrides: bool,
    pub viewport_width: Option<i64>,
    pub viewport_height: Option<i64>,
}

impl Default for EnvProfile {
    fn default() -> Self {
        EnvProfile {
            user_agent: "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 \
                         (KHTML, like Gecko) Chrome/152.0.0.0 Safari/537.36"
                .to_string(),
            language: "en-US".to_string(),
            languages: vec!["en-US".to_string(), "en".to_string()],
            platform: "Win32".to_string(),
            vendor: "Google Inc.".to_string(),
            hardware_concurrency: 8,
            device_memory: 8,
            max_touch_points: 0,
            screen_width: 1920,
            screen_height: 1080,
            device_pixel_ratio: 1.0,
            timezone: "UTC".to_string(),
            webgl_vendor: DEFAULT_WEBGL_VENDOR.to_string(),
            webgl_renderer: DEFAULT_WEBGL_RENDERER.to_string(),
            enable_runtime_overrides: false,
            viewport_width: None,
            viewport_height: None,
        }
    }
}

/// 在 dump 环境上按指纹覆盖字段（镜像 Python `VM._env` 里 `p = self.profile` 的用法）。
///
/// 注意：这只改字段值，不会改变键序；`__oai_so_sx0/sy0/lx/ly` 也按 Python 的
/// `randint(a, b) -> a` 下界重新算。
pub fn apply_profile(window: &ObjRef, p: &EnvProfile) {
    let (sw, sh) = (p.screen_width as f64, p.screen_height as f64);
    if let Some(Value::Obj(nav)) = obj_get(window, "navigator") {
        obj_set(&nav, "userAgent", s(&p.user_agent));
        obj_set(&nav, "language", s(&p.language));
        obj_set(
            &nav,
            "languages",
            Value::Arr(new_arr(p.languages.iter().map(|l| s(l)).collect())),
        );
        obj_set(&nav, "platform", s(&p.platform));
        obj_set(&nav, "vendor", s(&p.vendor));
        obj_set(&nav, "hardwareConcurrency", Value::Num(p.hardware_concurrency as f64));
        obj_set(&nav, "deviceMemory", Value::Num(p.device_memory as f64));
        obj_set(&nav, "maxTouchPoints", Value::Num(p.max_touch_points as f64));
    }
    if let Some(Value::Obj(screen)) = obj_get(window, "screen") {
        obj_set(&screen, "width", Value::Num(sw));
        obj_set(&screen, "height", Value::Num(sh));
        obj_set(&screen, "availWidth", Value::Num(sw));
        obj_set(&screen, "availHeight", Value::Num(sh));
    }
    obj_set(window, "innerWidth", Value::Num(sw));
    obj_set(window, "innerHeight", Value::Num(sh));
    obj_set(window, "outerWidth", Value::Num(sw));
    obj_set(window, "outerHeight", Value::Num(sh + 80.0));
    obj_set(window, "devicePixelRatio", Value::Num(p.device_pixel_ratio));
    if p.enable_runtime_overrides {
        obj_set(window, DEVICE_WEBGL_VENDOR_KEY, s(&p.webgl_vendor));
        obj_set(window, DEVICE_WEBGL_RENDERER_KEY, s(&p.webgl_renderer));
        if !p.timezone.is_empty() {
            obj_set(window, DEVICE_TIMEZONE_KEY, s(&p.timezone));
            let intl = match obj_get(window, "Intl") {
                Some(Value::Obj(intl)) => intl,
                _ => {
                    let intl = new_obj(vec![(HIDDEN_KIND.to_string(), s("d"))]);
                    obj_set(window, "Intl", Value::Obj(intl.clone()));
                    intl
                }
            };
            obj_set(&intl, "DateTimeFormat", b("Intl.DateTimeFormat"));
        } else {
            // 原快照没有可用 Intl 时保留该事实，仍允许复现 GPU 和视口。
            window.borrow_mut().retain(|(key, _)| key != DEVICE_TIMEZONE_KEY);
            if let Some(Value::Obj(intl)) = obj_get(window, "Intl") {
                obj_set(&intl, "DateTimeFormat", Value::Null);
            }
        }
        if let Some(width) = p.viewport_width {
            obj_set(window, "innerWidth", Value::Num(width as f64));
        }
        if let Some(height) = p.viewport_height {
            obj_set(window, "innerHeight", Value::Num(height as f64));
        }
    }
    for (key, value) in [
        ("__oai_so_sx0", (sw / 4.0).floor()),
        ("__oai_so_sy0", (sh / 4.0).floor()),
        ("__oai_so_lx", (sw / 3.0).floor()),
        ("__oai_so_ly", (sh / 3.0).floor()),
    ] {
        obj_set(window, key, Value::Num(value));
    }
}

/// 按指纹构造伪 window（`build_window` + [`apply_profile`]）。
pub fn build_window_for(profile: &EnvProfile) -> ObjRef {
    let w = build_window(&profile.user_agent, &profile.language, profile.screen_width, profile.screen_height);
    apply_profile(&w, profile);
    w
}

/// 只采集设备白名单；时区和 WebGL 通过实际 VM 函数读取，缺失值保留 null。
pub fn observe_window(window: &ObjRef) -> serde_json::Value {
    use serde_json::{json, Map, Value as JsonValue};

    fn primitive(value: Option<Value>) -> JsonValue {
        match value {
            Some(Value::Bool(v)) => JsonValue::Bool(v),
            Some(Value::Num(v)) => serde_json::Number::from_f64(v)
                .map(JsonValue::Number)
                .unwrap_or(JsonValue::Null),
            Some(Value::Str(v)) => JsonValue::String(v.to_string()),
            Some(Value::Arr(v)) => {
                JsonValue::Array(v.borrow().iter().cloned().map(|v| primitive(Some(v))).collect())
            }
            _ => JsonValue::Null,
        }
    }

    fn fields(obj: Option<ObjRef>, names: &[&str]) -> JsonValue {
        let values: Map<String, JsonValue> = names
            .iter()
            .map(|name| {
                (
                    (*name).to_string(),
                    primitive(obj.as_ref().and_then(|obj| obj_get(obj, name))),
                )
            })
            .collect();
        JsonValue::Object(values)
    }

    let nav = match obj_get(window, "navigator") {
        Some(Value::Obj(nav)) => Some(nav),
        _ => None,
    };
    let screen = match obj_get(window, "screen") {
        Some(Value::Obj(screen)) => Some(screen),
        _ => None,
    };
    let navigator = fields(
        nav,
        &[
            "userAgent", "language", "languages", "platform", "vendor",
            "hardwareConcurrency", "deviceMemory", "maxTouchPoints",
        ],
    );
    let screen = fields(
        screen,
        &["width", "height", "availWidth", "availHeight", "colorDepth", "pixelDepth"],
    );
    let dimensions = fields(
        Some(window.clone()),
        &["innerWidth", "innerHeight", "outerWidth", "outerHeight", "devicePixelRatio"],
    );
    let mut machine = crate::vm::Vm::new(window.clone());
    let timezone = (|| {
        let Value::Obj(intl) = obj_get(window, "Intl")? else { return None };
        let constructor = obj_get(&intl, "DateTimeFormat")?;
        let Value::Obj(formatter) = machine.call(&constructor, &[]).ok()? else { return None };
        let resolved = obj_get(&formatter, "resolvedOptions")?;
        let Value::Obj(options) = machine.call(&resolved, &[]).ok()? else { return None };
        obj_get(&options, "timeZone")
    })();
    let timezone_available = matches!(&timezone, Some(Value::Str(_)));
    let webgl = webgl(&Value::Null);
    let get_parameter = obj_get(&webgl, "getParameter").unwrap_or(Value::Undef);
    let vendor = machine.call(&get_parameter, &[Value::Num(37445.0)]).ok();
    let renderer = machine.call(&get_parameter, &[Value::Num(37446.0)]).ok();
    let fields_available = [&navigator, &screen, &dimensions].iter().all(|section| {
        section.as_object().is_some_and(|fields| fields.values().all(|value| !value.is_null()))
    });
    let complete = timezone_available
        && fields_available
        && matches!(&vendor, Some(Value::Str(_)))
        && matches!(&renderer, Some(Value::Str(_)));
    json!({
        "observation_scope": "sentinel_vm_device_allowlist",
        "observation_status": if complete { "complete" } else { "partial" },
        "navigator": navigator,
        "screen": screen,
        "window": dimensions,
        "timezone_iana": primitive(timezone),
        "timezone_status": if timezone_available { "observed" } else { "unavailable" },
        "webgl_vendor": primitive(vendor),
        "webgl_renderer": primitive(renderer),
    })
}

/// 手写兜底（仅在 env_dump.json 无法解析时使用；字段比 dump 少）。
pub fn build_window_manual(ua: &str, lang: &str, width: i64, height: i64) -> ObjRef {
    let root = new_obj(vec![]);
    let mut w: Vec<(String, Value)> = Vec::new();

    let document = new_obj(vec![
        ("cookie".into(), s("oai-did=x")),
        ("referrer".into(), s("https://auth.openai.com/")),
        ("title".into(), s("")),
        ("readyState".into(), s("complete")),
        ("visibilityState".into(), s("visible")),
        ("hidden".into(), Value::Bool(false)),
        ("URL".into(), s("https://auth.openai.com/")),
        ("documentURI".into(), s("https://auth.openai.com/")),
        ("scripts".into(), Value::Arr(new_arr(vec![Value::Obj(element("script"))]))),
        ("currentScript".into(), Value::Obj(element("script"))),
        ("documentElement".into(), Value::Obj(element("html"))),
        ("body".into(), Value::Obj(element("body"))),
        ("head".into(), Value::Obj(element("head"))),
        ("createElement".into(), bm("DocStub.createElement", &new_obj(vec![]))),
        ("getElementById".into(), b("DocStub.getElementById")),
        ("querySelector".into(), b("DocStub.querySelector")),
        ("querySelectorAll".into(), b("DocStub.querySelectorAll")),
        (HIDDEN_KIND.to_string(), s("p")),
    ]);

    let navigator = new_obj(vec![
        ("userAgent".into(), s(ua)),
        ("appVersion".into(), s("5.0")),
        ("appName".into(), s("Netscape")),
        ("platform".into(), s("Win32")),
        ("vendor".into(), s("Google Inc.")),
        ("language".into(), s(lang)),
        ("languages".into(), Value::Arr(new_arr(vec![s(lang), s("en")]))),
        ("hardwareConcurrency".into(), Value::Num(8.0)),
        ("deviceMemory".into(), Value::Num(8.0)),
        ("maxTouchPoints".into(), Value::Num(0.0)),
        ("webdriver".into(), Value::Bool(false)),
        ("onLine".into(), Value::Bool(true)),
        ("cookieEnabled".into(), Value::Bool(true)),
        ("plugins".into(), Value::Arr(new_arr(vec![]))),
        ("mimeTypes".into(), Value::Arr(new_arr(vec![]))),
        (HIDDEN_KIND.to_string(), s("p")),
    ]);

    let screen = new_obj(vec![
        ("width".into(), Value::Num(width as f64)),
        ("height".into(), Value::Num(height as f64)),
        ("availWidth".into(), Value::Num(width as f64)),
        ("availHeight".into(), Value::Num(height as f64)),
        ("colorDepth".into(), Value::Num(24.0)),
        ("pixelDepth".into(), Value::Num(24.0)),
        ("orientation".into(), Value::Obj(new_obj(vec![
            ("type".into(), s("landscape-primary")),
            ("angle".into(), Value::Num(0.0)),
        ]))),
        (HIDDEN_KIND.to_string(), s("d")),
    ]);

    let performance = new_obj(vec![
        ("memory".into(), Value::Obj(new_obj(vec![(
            "jsHeapSizeLimit".into(),
            Value::Num(4_294_967_296.0),
        )]))),
        ("now".into(), b("performance.now")),
        ("timeOrigin".into(), Value::Num(1_699_999_999_984.0)),
        ("getEntriesByType".into(), b("PerfStub.getEntriesByType")),
        ("getEntriesByName".into(), b("PerfStub.getEntriesByName")),
        ("mark".into(), b("PerfStub.mark")),
        ("measure".into(), b("PerfStub.measure")),
        (HIDDEN_KIND.to_string(), s("p")),
    ]);

    let math = new_obj(vec![
        ("random".into(), b("MathStub.random")),
        ("floor".into(), b("MathStub.floor")),
        ("ceil".into(), b("MathStub.ceil")),
        ("round".into(), b("MathStub.round")),
        ("abs".into(), b("MathStub.abs")),
        ("max".into(), b("MathStub.max")),
        ("min".into(), b("MathStub.min")),
        ("imul".into(), b("MathStub.imul")),
        ("pow".into(), b("MathStub.pow")),
        ("sqrt".into(), b("MathStub.sqrt")),
        (HIDDEN_KIND.to_string(), s("p")),
    ]);

    let object = new_obj(vec![
        ("create".into(), b("ObjectStub.create")),
        ("keys".into(), b("ObjectStub.keys")),
        ("values".into(), b("ObjectStub.values")),
        ("assign".into(), b("ObjectStub.assign")),
        ("getPrototypeOf".into(), b("ObjectStub.getPrototypeOf")),
        ("defineProperty".into(), b("ObjectStub.defineProperty")),
        ("freeze".into(), b("ObjectStub.freeze")),
        ("entries".into(), b("ObjectStub.entries")),
        (HIDDEN_KIND.to_string(), s("p")),
    ]);

    let reflect = new_obj(vec![
        ("get".into(), b("ReflectStub.get")),
        ("set".into(), b("ReflectStub.set")),
        ("has".into(), b("ReflectStub.has")),
        ("deleteProperty".into(), b("ReflectStub.deleteProperty")),
        ("ownKeys".into(), b("ReflectStub.ownKeys")),
        ("apply".into(), b("ReflectStub.apply")),
        ("construct".into(), b("ReflectStub.construct")),
        ("getPrototypeOf".into(), b("ReflectStub.getPrototypeOf")),
        (HIDDEN_KIND.to_string(), s("p")),
    ]);

    let crypto = new_obj(vec![
        ("getRandomValues".into(), b("CryptoStub.getRandomValues")),
        ("randomUUID".into(), b("CryptoStub.randomUUID")),
        (HIDDEN_KIND.to_string(), s("p")),
    ]);

    w.push(("Reflect".into(), Value::Obj(reflect)));
    w.push(("Math".into(), Value::Obj(math)));
    w.push(("Object".into(), Value::Obj(object)));
    w.push(("performance".into(), Value::Obj(performance)));
    w.push(("navigator".into(), Value::Obj(navigator)));
    w.push(("document".into(), Value::Obj(document)));
    w.push(("screen".into(), Value::Obj(screen)));
    w.push(("localStorage".into(), Value::Obj(storage())));
    w.push(("sessionStorage".into(), Value::Obj(storage())));
    w.push(("crypto".into(), Value::Obj(crypto)));
    w.push(("btoa".into(), b("b64e")));
    w.push(("atob".into(), b("b64d")));
    w.push(("innerWidth".into(), Value::Num(width as f64)));
    w.push(("innerHeight".into(), Value::Num(height as f64)));
    w.push(("outerWidth".into(), Value::Num(width as f64)));
    w.push(("outerHeight".into(), Value::Num(height as f64)));
    w.push(("devicePixelRatio".into(), Value::Num(1.0)));
    w.push(("window".into(), Value::Obj(root.clone())));
    w.push(("self".into(), Value::Obj(root.clone())));
    w.push(("top".into(), Value::Obj(root.clone())));
    w.push(("parent".into(), Value::Obj(root.clone())));
    w.push(("globalThis".into(), Value::Obj(root.clone())));
    w.push((
        "location".into(),
        Value::Obj(new_obj(vec![
            ("href".into(), s("https://auth.openai.com/")),
            ("origin".into(), s("https://auth.openai.com")),
            ("protocol".into(), s("https:")),
            ("host".into(), s("auth.openai.com")),
            ("hostname".into(), s("auth.openai.com")),
            ("pathname".into(), s("/")),
            ("search".into(), s("")),
            ("hash".into(), s("")),
        ])),
    ));
    w.push((HIDDEN_KIND.to_string(), s("d")));
    *root.borrow_mut() = w;
    root
}

#[cfg(test)]
mod device_observation_tests {
    use super::*;

    #[test]
    fn strict_vm_exposes_selected_timezone_and_webgl_through_real_calls() {
        let p = EnvProfile {
            timezone: "Asia/Tokyo".into(),
            webgl_vendor: "Vendor selected without normalization".into(),
            webgl_renderer: "Renderer selected without normalization".into(),
            enable_runtime_overrides: true,
            viewport_width: Some(1024),
            viewport_height: Some(700),
            screen_width: 1536,
            screen_height: 864,
            ..EnvProfile::default()
        };
        let window = build_window_for(&p);
        let facts = observe_window(&window);
        assert_eq!(facts["timezone_iana"], "Asia/Tokyo");
        assert_eq!(facts["webgl_vendor"], p.webgl_vendor);
        assert_eq!(facts["webgl_renderer"], p.webgl_renderer);
        assert_eq!(facts["screen"]["height"].as_f64(), Some(864.0));
        assert_eq!(facts["window"]["outerHeight"].as_f64(), Some(944.0));
        assert_eq!(facts["window"]["innerWidth"].as_f64(), Some(1024.0));
        assert_eq!(facts["window"]["innerHeight"].as_f64(), Some(700.0));
        assert_eq!(facts["navigator"]["userAgent"], p.user_agent);
    }

    #[test]
    fn ordinary_vm_preserves_unavailable_intl_and_legacy_intel() {
        let window = build_window_for(&EnvProfile::default());
        let facts = observe_window(&window);
        assert_eq!(facts["timezone_iana"], serde_json::Value::Null);
        assert_eq!(facts["timezone_status"], "unavailable");
        assert_eq!(facts["webgl_vendor"], "Google Inc. (Intel)");
        assert!(facts["webgl_renderer"].as_str().unwrap().contains("Intel(R) UHD"));
        assert!(obj_get(&window, DEVICE_TIMEZONE_KEY).is_none());
    }

    #[test]
    fn strict_replay_can_preserve_unavailable_timezone_with_selected_gpu_and_viewport() {
        let p = EnvProfile {
            timezone: String::new(),
            webgl_vendor: "Recorded GPU".into(),
            enable_runtime_overrides: true,
            viewport_width: Some(1280),
            ..EnvProfile::default()
        };
        let facts = observe_window(&build_window_for(&p));
        assert_eq!(facts["timezone_iana"], serde_json::Value::Null);
        assert_eq!(facts["timezone_status"], "unavailable");
        assert_eq!(facts["webgl_vendor"], "Recorded GPU");
        assert_eq!(facts["window"]["innerWidth"].as_f64(), Some(1280.0));
    }

    #[test]
    fn observation_omits_cookies_storage_and_session_state() {
        let window = build_window_for(&EnvProfile::default());
        obj_set(&window, "accessToken", s("secret-token"));
        let facts = observe_window(&window).to_string();
        assert!(!facts.contains("secret-token"));
        assert!(!facts.contains("oai-did"));
        assert!(!facts.contains("cookie"));
        assert!(!facts.contains("localStorage"));
    }
}
