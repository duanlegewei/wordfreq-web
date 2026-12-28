# -*- coding: utf-8 -*-
"""
前端设计规范视觉检查器（DESIGN.md / design_tokens.json 守门脚本）

用法：
  python visual_check.py --workspace "E:/作业/python实训" --fix
  python visual_check.py --workspace "E:/作业/python实训" --url http://127.0.0.1:8511

产出：
  <workspace>/design-check/{desktop,tablet,mobile}.png
  <workspace>/design-check/report.json
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

from selenium import webdriver
from selenium.webdriver.chrome.options import Options

VIEWPORTS = [
    ("desktop", 1440, 900, "xl"),
    ("tablet", 768, 1024, "md"),
    ("mobile", 390, 844, "xs"),
]

CHROME_CANDIDATES = [
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    "/usr/bin/google-chrome",
    "/usr/bin/chromium",
]

def find_browser() -> str | None:
    for p in CHROME_CANDIDATES:
        if Path(p).exists():
            return p
    return None


def load_tokens(ws: Path) -> dict:
    return json.loads((ws / "design_tokens.json").read_text(encoding="utf-8"))


def sync_config_toml(ws: Path, tokens: dict) -> list[str]:
    """把 design_tokens.json 的颜色同步到 .streamlit/config.toml。"""
    cfg = ws / ".streamlit" / "config.toml"
    if not cfg.exists():
        return ["config.toml 不存在"]
    text = cfg.read_text(encoding="utf-8")
    color = tokens["color"]
    mapping = {
        "primaryColor": color["primary"],
        "backgroundColor": color["bgPage"],
        "secondaryBackgroundColor": color["bgSubtle"],
        "textColor": color["text"],
    }
    fixes = []
    for key, value in mapping.items():
        pattern = rf"^({key}\s*=\s*\")[^\"]*(\")"
        if re.search(pattern, text, re.MULTILINE):
            new_text = re.sub(pattern, lambda m: m.group(1) + value + m.group(2), text, count=1, flags=re.MULTILINE)
            if new_text != text:
                fixes.append(f"同步 {key} -> {value}")
                text = new_text
        else:
            text = text.rstrip() + f"\n{key} = \"{value}\"\n"
            fixes.append(f"补充 {key} = {value}")
    cfg.parent.mkdir(parents=True, exist_ok=True)
    cfg.write_text(text, encoding="utf-8")
    return fixes


def apply_css_fixes(ws: Path, tokens: dict) -> list[str]:
    """补齐已知响应式规则，移除会破坏列比例的旧规则。"""
    css_path = ws / "design_tokens.css"
    css = css_path.read_text(encoding="utf-8")
    fixes = []
    sentinel = "flex-basis: 0 !important"
    if sentinel in css:
        css = re.sub(r"^\s*flex-basis: 0 !important;\s*\n", "", css, flags=re.MULTILINE)
        fixes.append("移除覆盖 Streamlit flex-basis 的错误规则")
    if '[data-testid="stMainBlockContainer"]' not in css:
        fixes.append("缺少 stMainBlockContainer 选择器（需人工核对主容器样式）")
    if "position: fixed !important;" not in css:
        fixes.append("缺少 <992px 折叠侧栏 fixed 规则（需人工核对）")
    if "--chart-frame-height" not in css:
        fixes.append("缺少响应式图表高度变量（需人工核对）")
    if "--touch-target-min" not in css:
        fixes.append("缺少移动端触控目标规则（需人工核对）")
    if fixes and sentinel in css:
        css_path.write_text(css, encoding="utf-8")
    return fixes


def scan_token_compliance(ws: Path, tokens: dict) -> list[dict]:
    """静态扫描 CSS 与 app.py 中是否存在表外几何数值。"""
    allowed_spacing = set(tokens["spacing"].values())
    allowed_radius = set(tokens["radius"].values())
    allowed_height = set(tokens["control"].values())
    allowed_num = {int(v.removesuffix("px")) for v in allowed_spacing | allowed_radius | allowed_height}
    geom_props = ("margin", "padding", "gap", "border-radius", "font-size", "height", "width")

    issues = []
    css = (ws / "design_tokens.css").read_text(encoding="utf-8")
    # 去掉 :root 定义块与 @media 行，仅检查规则声明
    body = re.sub(r":root\s*\{[^}]*\}", "", css, flags=re.DOTALL)
    body = re.sub(r"@media[^{]*\{", "", body)
    for m in re.finditer(r"(?:^|[;{]\s*)([a-z-]+)\s*:\s*([^;}\n]+)", body):
        prop, val = m.group(1), m.group(2).strip()
        if prop not in geom_props:
            continue
        if "var(" in val or "calc(" in val or "min(" in val or "max(" in val:
            continue
        nums = re.findall(r"(\d+(?:\.\d+)?)px", val)
        if prop == "border-radius":
            ok = all(float(n) in {float(v.removesuffix("px")) for v in allowed_radius} for n in nums)
        else:
            ok = all(float(n) in allowed_num for n in nums)
        if not ok:
            issues.append({"source": "design_tokens.css", "snippet": f"{prop}: {val}", "hint": "改用 var(--space-*) / var(--radius-*) / var(--control-*)"})

    app = (ws / "app.py").read_text(encoding="utf-8")
    for i, line in enumerate(app.splitlines(), 1):
        stripped = line.strip()
        if stripped.startswith("#"):
            continue
        # 检查 CUSTOM_CSS 内联样式中的几何数值
        if re.search(r"(?:margin|padding|border-radius|font-size)\s*:\s*\d+(?:\.\d+)?(?:px|rem)", stripped):
            issues.append({"source": f"app.py:{i}", "snippet": stripped[:120], "hint": "消除硬编码几何样式，引用 design_tokens.css 的类或变量"})
        # 检查过时的 !important 字号覆盖
        if re.search(r"(?:font_size|height)\s*=\s*(?:17|11|70|520|560)\b", stripped):
            issues.append({"source": f"app.py:{i}", "snippet": stripped[:120], "hint": "改用 design_tokens.json 中的 Token 值"})
    return issues


def check_config_sync(ws: Path, tokens: dict) -> list[str]:
    cfg = ws / ".streamlit" / "config.toml"
    if not cfg.exists():
        return [".streamlit/config.toml 缺失"]
    text = cfg.read_text(encoding="utf-8")
    color = tokens["color"]
    mapping = {
        "primaryColor": color["primary"],
        "backgroundColor": color["bgPage"],
        "secondaryBackgroundColor": color["bgSubtle"],
        "textColor": color["text"],
    }
    return [f"{k} 应为 {v}" for k, v in mapping.items() if not re.search(rf"^{k}\s*=\s*\"{re.escape(v)}\"", text, re.MULTILINE)]


def start_server(ws: Path, port: int) -> subprocess.Popen | None:
    url = f"http://127.0.0.1:{port}/_stcore/health"
    try:
        urllib.request.urlopen(url, timeout=1)
        return None
    except Exception:
        pass
    cmd = [
        sys.executable, "-m", "streamlit", "run", "app.py",
        "--server.port", str(port), "--server.headless", "true",
        "--browser.gatherUsageStats", "false",
    ]
    proc = subprocess.Popen(cmd, cwd=str(ws), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    for _ in range(60):
        try:
            urllib.request.urlopen(url, timeout=1)
            return proc
        except Exception:
            time.sleep(0.5)
    proc.terminate()
    raise RuntimeError("Streamlit 服务启动超时")


DOM_JS = r"""
const q = s => Array.from(document.querySelectorAll(s));
const rect = e => { const r = e.getBoundingClientRect(); return {x:Math.round(r.x),y:Math.round(r.y),w:Math.round(r.width),h:Math.round(r.height)}; };
const fs = e => parseFloat(getComputedStyle(e).fontSize);
const title = q('[data-testid="stHeadingWithActionElements"] h1')[0] || q('h1')[0];
const sub = q('[data-testid="stHeadingWithActionElements"] h3')[0] || q('h3')[0];
const cap = q('[data-testid="stCaptionContainer"]')[0];
const main = q('[data-testid="stMainBlockContainer"]')[0];
return {
  scrollW: document.documentElement.scrollWidth,
  clientW: document.documentElement.clientWidth,
  main: main ? rect(main) : null,
  sidebar: q('[data-testid="stSidebar"]').map(rect),
  title: title ? {fs:fs(title), ...rect(title)} : null,
  sub: sub ? {fs:fs(sub), ...rect(sub)} : null,
  caption: cap ? {fs:fs(cap)} : null,
  metrics: q('[data-testid="stMetric"]').map(rect),
  hblocks: q('[data-testid="stHorizontalBlock"]').map(e => ({
    n: e.children.length,
    gap: getComputedStyle(e).gap,
    cols: Array.from(e.children).map(rect)
  })),
  iframes: q('iframe').map(rect),
  buttons: q('[data-testid="stButton"] button,[data-testid="stFormSubmitButton"] button,[data-testid="stDownloadButton"] button').map(rect),
  wrappers: q('[data-testid="stVerticalBlockBorderWrapper"]').map(rect)
};
"""


def evaluate(viewport: str, w: int, h: int, bp: str, dom: dict, tokens: dict) -> list[dict]:
    issues = []

    def add(check: str, ok: bool, detail: str, hint: str = ""):
        issues.append({"viewport": viewport, "check": check, "pass": bool(ok), "detail": detail, "hint": hint})

    # 1. 横向溢出
    add("no_horizontal_overflow", dom["scrollW"] <= dom["clientW"],
        f"scrollWidth={dom['scrollW']} clientWidth={dom['clientW']}",
        "检查列堆叠、侧栏 fixed 定位与主区 padding")

    # 2. 左边缘对齐（标题、区块容器、指标卡、图表）
    xs = []
    if dom["title"]:
        xs.append(("title", dom["title"]["x"]))
    if dom["wrappers"]:
        xs.append(("container", dom["wrappers"][0]["x"]))
    if dom["metrics"]:
        xs.append(("metric", dom["metrics"][0]["x"]))
    if dom["iframes"]:
        xs.append(("chart", dom["iframes"][0]["x"]))
    if len(xs) >= 2:
        base = xs[0][1]
        drift = max(abs(x - base) for _, x in xs)
        add("left_edge_alignment", drift <= 2, f"横向偏差={drift}px ({xs})",
            "统一区块左边缘：检查 --content-padding-x 与容器 padding")

    # 3. 指标卡布局
    ms = dom["metrics"]
    expected_rows = {"xl": 1, "md": 2, "xs": 4}
    expected = expected_rows.get(bp, 1)
    if len(ms) == 4:
        rows = len({m["y"] for m in ms})
        heights = {m["h"] for m in ms}
        add("metric_grid", rows == expected and len(heights) == 1,
            f"行数={rows}(期望{expected}) 高度集合={heights}",
            "核对断点媒体查询中指标卡 flex-basis 与 flex-wrap")

    # 4. 列比例（桌面）
    if bp == "xl" and len(dom["hblocks"]) >= 3:
        url_cols = dom["hblocks"][0]["cols"]
        tbl_cols = dom["hblocks"][2]["cols"]
        r1 = url_cols[0]["w"] / max(url_cols[1]["w"], 1)
        r2 = tbl_cols[0]["w"] / max(tbl_cols[1]["w"], 1)
        add("column_ratios", abs(r1 - 0.25) < 0.03 and abs(r2 - 1.5) < 0.06,
            f"URL区比例={r1:.3f}(期望0.25) 表格区比例={r2:.3f}(期望1.50)",
            "勿覆盖 Streamlit 的 flex-basis，gutter 保持 --gutter-md: 16px")

    # 5. 视觉层级
    if dom["title"] and dom["sub"] and dom["caption"]:
        ok = dom["title"]["fs"] > dom["sub"]["fs"] > dom["caption"]["fs"]
        add("visual_hierarchy", ok,
            f"h1={dom['title']['fs']} h3={dom['sub']['fs']} caption={dom['caption']['fs']}",
            "按 DESIGN.md 字号 Token 设置标题、区块标题、说明层级")

    # 6. 图表高度
    if dom["iframes"]:
        expected_h = tokens["responsive"]["chartHeight"][bp] + 8
        actual_h = dom["iframes"][0]["h"]
        add("chart_height", abs(actual_h - expected_h) <= 2,
            f"实际={actual_h}px 期望={expected_h}px",
            "检查 --chart-height 与 --chart-frame-height 断点变量")

    # 7. 移动端触控目标
    if bp == "xs" and dom["buttons"]:
        min_h = min(b["h"] for b in dom["buttons"])
        target = float(tokens["control"]["touchTargetMin"].removesuffix("px"))
        add("mobile_touch_target", min_h >= target,
            f"最小按钮高={min_h}px 期望>={target}px",
            "在 <=767px 媒体查询中设置按钮 min-height: var(--touch-target-min)")

    return issues


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--workspace", default=str(Path(__file__).resolve().parents[3]))
    ap.add_argument("--url", default=None)
    ap.add_argument("--port", type=int, default=8511)
    ap.add_argument("--fix", action="store_true")
    args = ap.parse_args()

    ws = Path(args.workspace).resolve()
    tokens = load_tokens(ws)
    out_dir = ws / "design-check"
    out_dir.mkdir(exist_ok=True)

    fixes = []
    if args.fix:
        fixes += sync_config_toml(ws, tokens)
        fixes += apply_css_fixes(ws, tokens)

    static_issues = []
    static_issues += [
        {"check": "token_compliance", "pass": False, "detail": i["snippet"], "source": i["source"], "hint": i["hint"]}
        for i in scan_token_compliance(ws, tokens)
    ]
    sync_errs = check_config_sync(ws, tokens)
    static_issues.append({"check": "theme_token_sync", "pass": not sync_errs, "detail": "; ".join(sync_errs) or "一致", "hint": "运行 --fix 同步或手工对齐 config.toml"})

    browser = find_browser()
    if not browser:
        print("ERROR: 未找到 Chrome/Edge 浏览器，无法渲染截图", file=sys.stderr)
        return 2

    proc = None
    url = args.url or f"http://127.0.0.1:{args.port}"
    if not args.url:
        proc = start_server(ws, args.port)

    opts = Options()
    opts.binary_location = browser
    opts.add_argument("--headless=new")
    opts.add_argument("--no-sandbox")
    opts.add_argument("--disable-gpu")
    opts.set_capability("goog:loggingPrefs", {"browser": "ALL"})
    driver = webdriver.Chrome(options=opts)

    checks = []
    try:
        for name, w, h, bp in VIEWPORTS:
            driver.set_window_size(max(w, 520), h)
            driver.execute_cdp_cmd(
                "Emulation.setDeviceMetricsOverride",
                {"width": w, "height": h, "deviceScaleFactor": 1, "mobile": w < 992},
            )
            driver.get(url)
            time.sleep(5)
            dom = driver.execute_script(DOM_JS)
            driver.save_screenshot(str(out_dir / f"{name}.png"))
            checks += evaluate(name, w, h, bp, dom, tokens)
    finally:
        driver.quit()
        if proc:
            proc.terminate()
            try:
                proc.wait(timeout=5)
            except Exception:
                proc.kill()

    checks = static_issues + checks
    failed = [c for c in checks if not c.get("pass")]
    report = {
        "workspace": str(ws),
        "tokens_system": tokens["meta"]["system"],
        "viewports": [{"name": n, "width": w, "height": h, "breakpoint": bp} for n, w, h, bp in VIEWPORTS],
        "auto_fixes": fixes,
        "total": len(checks),
        "passed": len(checks) - len(failed),
        "failed": len(failed),
        "status": "PASS" if not failed else "FAIL",
        "checks": checks,
        "screenshots": [str(out_dir / f"{n}.png") for n, _, _, _ in VIEWPORTS],
    }
    (out_dir / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[{report['status']}] {report['passed']}/{report['total']} checks passed")
    for c in failed:
        print(f"  FAIL [{c.get('viewport', c.get('source','static'))}] {c['check']}: {c['detail']} -> {c.get('hint','')}")
    print(f"Report: {out_dir / 'report.json'}")
    return 0 if not failed else 1


if __name__ == "__main__":
    raise SystemExit(main())
