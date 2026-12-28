---
name: frontend-design-system
display_name: 前端设计规范与视觉检查
description: 本项目的强制前端设计守门员。每当新建或修改前端页面、Streamlit 界面、CSS、内联 HTML 或图表容器时，必须先读取 DESIGN.md 与 design_tokens.json，按统一 Design Tokens 实现，然后实际渲染桌面/平板/移动端截图，自动检查对齐、留白、视觉层级、Token 合规与移动端适配，发现问题自动修正并复检，直至全部通过。触发词：前端页面、界面、样式、CSS、Streamlit、布局、改页面、新建页面、设计检查、视觉检查、截图检查、移动端适配。
---

# 前端设计规范与视觉检查 Skill

## 何时触发

**任何**涉及前端界面的操作前必须加载本 Skill：

- 新建或修改 `app.py` 的页面布局、组件、CSS、内联 HTML、pyecharts 图表尺寸；
- 新建任何 `.html` / `.css` / Streamlit 页面；
- 修改 `design_tokens.json` / `design_tokens.css` / `.streamlit/config.toml`；
- 用户要求「检查页面」「看看对齐」「移动端适配」「视觉检查」。

## 强制工作流（不可跳过任何一步）

### Step 1 — 先读规范（写代码之前）

依次读取（绝对路径基于项目根目录 `{workspace}`）：

1. `{workspace}/DESIGN.md` —— 六套规范选型结论、栅格、间距、对齐、层级、留白、断点规则。
2. `{workspace}/design_tokens.json` —— 唯一数值真源。
3. `{workspace}/design_tokens.css` —— CSS 变量与响应式规则。
4. `{workspace}/.streamlit/config.toml` —— Streamlit 主题颜色（与 JSON 同步）。

确认本次改动要使用的 Token 名称与 24 栅格映射。

### Step 2 — 按 Token 实现（禁止硬编码）

硬性规则（违反即视为未通过）：

- `margin` / `padding` / `gap` / `border-radius` / `font-size` / `height` / `width` 必须引用 `var(--*)` 或 `design_tokens.json` 中的值；
- 禁止出现表外几何数值（`10px`、`1.6rem`、`0.85rem`、`17px`、`26px`、`1.9rem` 等）；
- 禁止混用其他设计体系的数值（Carbon 的 `2/6/10/28`、Fluent 的 `20/28/36/52/56`、Apple 的 `40pt/100pt`）；
- Streamlit 列比例必须是 24 栅格整数划分（如 `[1,4]`、`[3,2]`、`st.columns(4)`）；
- 新增 Token 前先改 `design_tokens.json` 与 `DESIGN.md`，再改代码；
- 改颜色 Token 时同步 `.streamlit/config.toml`。

### Step 3 — 实际渲染并截图

运行检查脚本（会自动启动 Streamlit、用无头 Chrome 按 CDP 设备模拟渲染三档视口并截图）：

```bash
python "{workspace}/.workbuddy/skills/frontend-design-system/scripts/visual_check.py" --workspace "{workspace}" --fix
```

- `--fix` 会先应用确定性的自动修正（同步 `.streamlit/config.toml` 颜色、补齐已知响应式规则），再渲染与检查；
- 默认端口 `8511`，若已运行服务可用 `--url http://127.0.0.1:8511` 复用；
- 产出 `{workspace}/design-check/` 下的 `desktop.png`（1440×900）、`tablet.png`（768×1024）、`mobile.png`（390×844）及 `report.json`。

### Step 4 — 检查项（脚本自动判定 + 人工看截图）

| 检查 | 判定标准 |
| --- | --- |
| Token 合规 | CSS 非 `:root` 区与 `app.py` 无表外几何数值 |
| 主题同步 | `.streamlit/config.toml` 颜色与 `design_tokens.json` 一致 |
| 横向溢出 | 三档视口 `scrollWidth <= clientWidth` |
| 对齐一致 | 主标题、区块容器、指标卡、图表左边缘对齐（误差 ≤ 2px） |
| 指标卡布局 | 桌面 4 列同行、平板 2×2、手机 1 列，同组等高 |
| 列比例 | 桌面 URL 区 ≈ 1:4，表格/条形图区 ≈ 3:2 |
| 视觉层级 | 标题字号 > 区块标题字号 > 辅助说明字号 |
| 图表高度 | iframe 高度匹配断点 Token（520/440/360 + 8px） |
| 移动端触控 | 手机端按钮最小高度 ≥ `--touch-target-min`（44px） |
| 渲染错误 | 无 JS 控制台错误 |

同时用 `ViewImage` 人工复核三张截图：对齐、留白节奏、视觉层级、移动端可读性。

### Step 5 — 自动修正闭环

若 `report.json` 中有 `fail` 项：

1. 按 `issues[].hint` 定位根因（Token 违规 → 替换引用；对齐/溢出 → 检查栅格与媒体查询；层级 → 检查字号 Token）；
2. 优先改 Token / 布局层，不就地打补丁；
3. 重跑 `visual_check.py --fix` 重新渲染截图并复检；
4. 直到所有检查 `pass` 且人工复核截图无问题，方可结束。

> 特别注意（Streamlit 实测经验）：
> - 列宽比例由 `flex-basis: calc(p% - 1rem)` 编码，桌面端**不要**覆盖 `flex-basis`，gutter 保持 `--gutter-md: 16px`，否则 1:4 / 3:2 失真或第 4 张指标卡折行；
> - 主容器选择器是 `[data-testid="stMainBlockContainer"]`，不是 `.main .block-container`；
> - `<992px` 侧栏折叠时须设 `position: fixed`，否则仍占据 288px 布局宽度导致主区被挤压；
> - 设计 Token 文件读取函数**不要**加 `@st.cache_data`（无参数缓存会导致改 CSS 不生效）。

### Step 6 — 交付

向用户报告：改动文件、Token 使用情况、三档截图路径、`report.json` 结论（通过项 / 修正项）。
