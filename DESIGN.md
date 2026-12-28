# 设计规范（DESIGN.md）

> 本文件是本项目前端视觉与布局的**唯一规范真源**。所有新建、修改的前端页面必须先读取本文件，再按 `design_tokens.json` / `design_tokens.css` 实现，并通过视觉检查流程验收。
>
> 版本：v1.0 ｜ 生效日期：2026-12-28 ｜ 适用项目：文章词频分析与可视化（Streamlit + pyecharts）

---

## 1. 项目定位、目标用户与技术栈

| 维度 | 现状 | 对设计体系的要求 |
| --- | --- | --- |
| 项目定位 | 文章 URL 词频分析与可视化工具：URL 抓取 → jieba 分词 → 低频词过滤 → 10 种 pyecharts 图表 → Top20 词频表 | 信息密度高、以数据与图表为主体的**分析型仪表盘**；需要清晰的区块划分、稳定的图表容器与可读的数据表格 |
| 目标用户 | 中文用户（课程实训 / 文本分析使用者），以桌面端为主，兼顾手机和平板查看结果 | 中文排版友好、术语明确、操作区与结果区分离、移动端不丢功能 |
| 技术栈 | Python + Streamlit（`layout="wide"` + `st.sidebar` + `st.columns` + `st.container(border=True)`）+ 自定义 CSS + pyecharts 内嵌 iframe | 无 React/Vue 组件库；通过 **CSS Token + Streamlit 列容器** 落地；不能依赖前端框架自带的栅格/主题，必须自建统一 Token 层 |
| 页面结构 | 左侧固定控制面板（图型筛选、分词参数、数据源）+ 右侧主内容（URL 输入、4 指标卡、主图表、Top20 表格与条形图） | 典型的 **左右分栏（Split / Left-Right Layout）**，桌面端固定侧栏 + Fluid 主区，窄屏降级为单列 |

---

## 2. 六套官方规范通读对比与选型结论

### 2.1 逐套规范核心规则摘录

| # | 规范 | 栅格 / 布局 | 间距刻度（数值） | 对齐与层级 | 留白原则 | 响应式断点 |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | **Apple HIG – Layout** | Layout guides（版心/阅读宽度约束）+ safe area；tvOS 网格 2–6 列，水平间距 40pt、最小垂直间距 100pt，安全区上/下 60pt、左右 80pt | 以系统标准 margin / layout guide 为准，强调按 size class（compact / regular）适配 | 依阅读顺序（自上而下、自前而后）排重要性；**对齐便于扫视，缩进表达层级**；用负空间/容器/分隔线分组；渐进披露（progressive disclosure）；控件与内容区分 | 负空间分组、渐进披露减少初始信息量、避免拥挤 | **Size classes**：水平/垂直各 compact / regular；按可用空间而非设备类型决策；支持 Dynamic Type 文本缩放 |
| 2 | **Primer React（GitHub）** | 12 列基础；Viewport ranges：`narrow`<768px 1 列、`regular`≥768px 至多 2 列、`wide`≥1400px 至多 3 列；Split page 左栏贴左且独立滚动；Full page 最大宽度 1280px | 4px 基准；Content/Pane padding：xsmall–large 16px，xlarge/xxlarge 24px；1280px 含 24px padding → 视觉宽 1232px | 内容区与窗格区水平居中；Header/Content/Left pane/Right pane/Footer 区域划分；聚焦、平静、无杂乱 | 遵循自然阅读顺序；窄屏拆分页面或底部面板，避免堆叠大量链接把主内容推下去 | `xsmall 320`、`small 544`、`medium 768`、`large 1012`、`xlarge 1280`、`xxlarge 1400` |
| 3 | **Material Design 3** | 自适应网格（随断点增加列数）；Canonical layouts：List-detail、Supporting pane、Feed；4dp 基准网格 | 4dp 基准 spacing tokens（0/2/4/8/12/16/24/32/40/48/56/64…）；支持紧凑/舒适密度 | 以 scaffold 组织 app bar / navigation / content；用间距与分组引导注意力到关键操作 | 用 spacing 分组相关信息并引导注意；密集数据视图提供 density 切换 | Window size classes：compact <600dp、medium 600–840dp、expanded 840–1200dp、large 1200–1600dp、x-large ≥1600dp |
| 4 | **Ant Design – Grid / Layout** | **8px 网格基数，24 栅格**；统一画板宽 1440，示例内容区 1168；Row/Col 基于 Flex，建议横向最多 4 个 box、至少 1 个；左右布局（固定左导航 + 弹性右工作区）、上下布局 | 常用尺度数组均为 **8 的倍数**（8/16/24/32/40/48/56/64…）；gutter 支持 `{xs:8, sm:16, md:24}`；Grid unit = 8 | 内容直接放 Col，Col 直接放 Row；对齐方式 top/middle/bottom/stretch 与 start/center/end/space-between；“秩序之美” | 统一定制画板、明确动态区域、交付关键数字（Gutter/Column）、始终用起止列定义区块 | `xs <576`、`sm ≥576`、`md ≥768`、`lg ≥992`、`xl ≥1200`、`xxl ≥1600`、`xxxl ≥1920`（沿用 Bootstrap 4 媒体查询） |
| 5 | **Fluent 2 – Layout** | 12 列 column grid（列、槽 gutter、边距 margin）；另有 baseline / manuscript / modular 网格；区域按重要性占据更大网格 | **4px 基准 spacing ramp**：0, 2, 4, 6, 8, 10, 12, 16, 20, 24, 28, 32, 36, 40, 48, 52, 56（2/6/10 用于图标对齐）；移动端最小触控目标 iOS/Web 44×44、Android 48×48 | 邻近性表达关联；**垂直对齐**（顶/中/底在同一水平面）、**水平对齐**（左/中/右边缘对齐）、对象居中 + 文本左对齐；中心对齐聚焦 | 间距越大感知关联越弱、越显重要；留白让眼睛休息、形成视觉节奏；用间距而非分割线划分逻辑区块 | `small 320–479`、`medium 480–639`、`large 640–1023`、`x-large 1024–1365`、`xx-large 1366–1919`、`xxx-large ≥1920`；响应技术：reposition / resize / reflow / show-hide / re-architect |
| 6 | **Carbon – Spacing** | 2x Grid（16/8/4 列随断点变化）；Stack 组件统一间距，gutter 分隔 12 列 | **2/4/8 倍数 spacing scale**：`$spacing-01` 2、`02` 4、`03` 8、`04` 12、`05` 16、`06` 24、`07` 32、`08` 40、`09` 48、`10` 64、`11` 80、`12` 96、`13` 160 px；避免越级自定义值 | 近距离 = 相关，等间距模式 = 同等权重；高层级标题周围留白更多；百分比 50%/33% 可用于分栏 | White space 用于分隔区块与聚焦；局部可密集，整页不可拥挤；token 不随断点变化，但允许在断点处跳档 | 断点（v11）：`sm 320`、`md 672`、`lg 1056`、`xlg 1312`、`max 1584`；断点处允许跳 spacing 档位 |

### 2.2 选型结论：**以 Ant Design 5 为唯一数值体系，原则层吸收其余五套**

**为什么选 Ant Design 5：**

1. **形态匹配**：本项目是中文数据处理 / 分析型仪表盘，左侧控制面板 + 右侧图表与数据表，正是 Ant Design 擅长的「左右布局 + 高密度信息承载」场景；其 24 栅格、8px 基数、1440 统一画板与本项目 `layout="wide"` + `st.columns` 天然契合。
2. **生态与落地**：Ant Design 的 `24` 栅格能直接映射 Streamlit 的 `st.columns` 比例（如 `[1,4]`、`[3,2]`、`[1,1,1,1]`），`8px` 网格基数与 pyecharts 图表容器、指标卡、表格行高对齐容易，不需要引入 React 组件库即可用 CSS Token 精确复现。
3. **中文与断点**：断点 `576/768/992/1200/1600` 覆盖国内主流 1366/1440/1920 分辨率与手机端，中文界面排版与 Ant Design 的字体/行高默认值一致。
4. **避免视觉冲突**：六套规范的 spacing ramp 彼此不同（4px / 2-4-8 / 8px 混用会产生 2px、6px、10px、20px、28px 等冲突值）。因此**只采用 Ant Design 一套数值 Token，其余五套仅采纳原则层**，确保「间距、圆角、字号、组件尺寸」全项目单一真源。

**原则层吸收映射（只取思想，不取数值）：**

| 来源 | 吸收的设计原则 | 在本项目中的落地 |
| --- | --- | --- |
| Apple HIG | 阅读顺序决定层级、对齐便于扫视、缩进表达从属、渐进披露、安全区与文本缩放 | 页面按「输入 → 统计 → 图表 → 排名」线性顺序；正文默认折叠；移动端留出安全边距 |
| Primer | 聚焦、平静、无杂乱；Split page 左栏贴左独立滚动；窄屏单列 | 侧栏固定左侧，主区居中限宽；`narrow` 下参数面板置顶、结果单列 |
| M3 | Canonical layout（Supporting pane / Feed）；间距引导注意力；密度 | 侧栏为 Supporting pane，主区为纵向 Feed 卡片流；图表区保持高留白 |
| Fluent 2 | 邻近性、对齐分类（垂直/水平/对象）、留白节奏、响应式 5  techniques | 同组元素用 `--space-2/3`，跨区块用 `--space-6/8`；对象居中、文本左对齐；窄屏 reflow/show-hide |
| Carbon | Token 化纪律、Stack 统一间距、局部可密集但整页留白、断点跳档 | 所有间距/圆角/字号/尺寸均引用 Token；禁止硬编码；断点处按档位切换 |

---

## 3. 栅格布局（Grid）

### 3.1 基准规则（Ant Design 5）

- **网格基数**：`8px`（细刻度 `4px` 仅用于组件内微间距与图标对齐，所有值必须是 4 的倍数，布局间距优先 8 的倍数）。
- **栅格列数**：`24` 列；Row/Col 基于 Flex；内容元素只能直接放入 Col，Col 直接放入 Row；单行横向区块最多 4 个、至少 1 个。
- **统一画板**：`1440px`；常规页面内容最大宽度 `1168px`（1440 画板下左右各留 136px），本项目主内容区最大宽度取 `--content-max-width: 1168px`，居中显示。
- **侧栏宽度**：`288px`（36 × 8px，贴近 Ant Design 常见 240–320px 侧栏区间），`lg`（≥992px）及以上固定于左侧、独立滚动；`<992px` 折叠为抽屉（`initial_sidebar_state="auto"`），主区占满宽度。
- **Gutter（列间距）**：Streamlit 列行固定 `--gutter-md: 16px`（与其 `flex-basis: calc(p% - 1rem)` 对齐，保证 1:4、3:2、4 等分比例精确且不折行）；窄屏按断点降为 `--gutter-sm: 8px`；`--gutter-lg: 24px` 仅用于自定义 24 栅格 CSS 布局，不施加于 Streamlit 列行。不允许逐像素调。

### 3.2 Streamlit 容器到 24 栅格的映射

| 页面区块 | Streamlit 实现 | 24 栅格语义 | 对齐要求 |
| --- | --- | --- | --- |
| 左侧控制面板 | `st.sidebar` | 固定 288px（不占主区 24 列） | 贴左，独立滚动 |
| 页面标题 + 说明 | `st.title` + `st.caption` | 24 列满宽 | 左对齐，与主区左边缘齐平 |
| 1. URL 输入 | `st.container(border=True)` + `st.form` + `st.columns([1,4])` | 按钮 4 列 + 提示 20 列（比例 ≈ 1:4） | 按钮与输入框左边缘对齐，提示文本与按钮垂直居中 |
| 2. 统计指标 | `m1..m4 = st.columns(4)` | 每张卡 6 列 | 4 卡等宽、同高、同一水平基线 |
| 3. 可视化图表 | `display_chart` 内嵌 iframe | 24 列满宽 | 图表容器左右与区块标题齐平，`height` 用 Token |
| 4. Top20 表格 + 条形图 | `st.columns([3,2])` | 表格 14 列 + 条形图 10 列（≈ 3:2） | 两列顶部对齐、等高（`height` 用 Token） |

> 禁止使用 `st.columns([1, 3.7])` 之类的任意小数比例；比例必须来自上表或 24 栅格的整数划分。

---

## 4. 间距刻度（Spacing Scale）

**唯一允许使用的间距值（Ant Design 5 Token 体系，单位 px）：**

| Token | 值 | 语义 | 典型用途 |
| --- | --- | --- | --- |
| `--space-0` | 0 | 无间距 | 重置 |
| `--space-1` | 4 | XXS | 图标与文字微距、标签内边距、紧凑行内 |
| `--space-2` | 8 | XS | 组件内元素间距、紧凑 gutter、按钮组 |
| `--space-3` | 12 | SM | 表单标签与输入间距、卡片内次级间距 |
| `--space-4` | 16 | MD | 默认 gutter、卡片内边距、控件间距 |
| `--space-5` | 20 | LG | 卡片内边距（宽屏）、分组内间距 |
| `--space-6` | 24 | XL | 宽屏 gutter、卡片内边距、区块内边距 |
| `--space-8` | 32 | XXL | 区块之间（主间距）、侧栏内边距 |
| `--space-10` | 40 | XXXL | 大区块之间 |
| `--space-12` | 48 | XXXXL | 页面顶部/章节大留白、宽屏区块间距 |
| `--space-16` | 64 | Section | 宽屏章节分隔 |
| `--space-24` | 96 | Hero | 极宽屏首屏留白 |

**亲密性分级规则（Fluent 2 / Carbon 邻近性原则）：**

- 同一组件内部 / 强相关元素：`--space-1` ~ `--space-3`（4–12px）
- 同一区块内的并列元素 / 表单行：`--space-4` ~ `--space-6`（16–24px）
- 不同区块 / 卡片之间：`--space-8`（32px）
- 页面级章节 / 视觉焦点周围：`--space-12`（48px）及以上

> **硬性禁令**：任何 CSS 的 `margin` / `padding` / `gap` 以及 Streamlit 的 `height` / `st.columns` 间距，均不得出现上表之外的数值（如 `1.6rem`、`10px`、`12.5px`、`26px`）。若需微调，必须先论证并升级本 Token 表，禁止就地硬编码。

---

## 5. 组件对齐（Alignment）

1. **全局左对齐为主**：标题、正文、表单标签、指标卡数值、表格均左对齐；符合中文与拉丁文字阅读起点，也便于扫视（Apple HIG / Fluent 2）。
2. **垂直轴对齐**：同一行内的组件顶部（`top`）或垂直居中（`middle`）对齐；指标卡、图表、表格两列使用同一顶部基线。
3. **水平边缘对齐**：所有一级区块（标题、容器、图表、表格）共享同一左边缘 `--space-0` 与右边缘，不得出现参差缩进。
4. **对象与文本混排**：图标 / 图形居中，文本左对齐（Fluent 2 对象对齐）。
5. **缩进表达层级**：仅用 `--space-4`（16px）整数倍缩进表示从属关系，不用任意缩进。
6. **居中仅限**：页面标题装饰、空状态提示、图表内部标题（pyecharts `pos_left="center"`）；其余正文与操作区禁止居中。
7. **触控目标**：移动端交互控件最小 `44 × 44px`（Fluent 2 / Apple HIG），保证按钮与滑块手柄可点。

---

## 6. 视觉层级（Visual Hierarchy）

### 6.1 字号与字重（Ant Design 5 Typography）

| Token | 字号 | 字重 | 行高 | 用途 |
| --- | --- | --- | --- | --- |
| `--font-size-heading-1` | 30px | 600 | 1.35 | 页面主标题（`st.title`） |
| `--font-size-heading-2` | 24px | 600 | 1.4 | 指标卡数值 / 一级突出数字 |
| `--font-size-heading-3` | 20px | 600 | 1.4 | 区块标题（`st.subheader`） |
| `--font-size-heading-4` | 16px | 600 | 1.5 | 次级标题 / 侧栏分组标题 |
| `--font-size-base` | 14px | 400 | 1.57 | 正文、表格、表单、图表标签 |
| `--font-size-sm` | 12px | 400 | 1.5 | 辅助说明（`st.caption`）、注解、页脚 |

> 禁止出现 `1.9rem`、`0.85rem`、`17px`、`11px` 等表外字号。

### 6.2 颜色层级（浅色主题，Ant Design 5 Neutral + Primary）

| Token | 值 | 用途 |
| --- | --- | --- |
| `--color-primary` | `#1677ff` | 主按钮、强调、链接 |
| `--color-text` | `#1f2937` | 标题与主要正文（高对比） |
| `--color-text-secondary` | `#4b5563` | 次级正文 |
| `--color-text-tertiary` | `#6b7280` | 辅助说明、caption |
| `--color-border` | `#e5e7eb` | 卡片边框、分隔线 |
| `--color-bg-page` | `#ffffff` | 页面背景 |
| `--color-bg-container` | `#ffffff` | 卡片 / 图表背景 |
| `--color-bg-subtle` | `#f8fafc` | 指标卡、侧栏、容器底色 |
| `--color-success` | `#16a34a` | 成功提示 |
| `--color-error` | `#dc2626` | 错误提示 |
| `--color-info` | `#0284c7` | 信息提示 |

### 6.3 圆角、阴影与组件尺寸（Ant Design 5）

| 类别 | Token | 值 |
| --- | --- | --- |
| 圆角 | `--radius-xs` / `--radius-sm` / `--radius-md` / `--radius-lg` | `2px` / `4px` / `6px` / `8px`（卡片默认 `6px`，容器 `8px`） |
| 阴影 | `--shadow-card` | `0 1px 2px rgba(0,0,0,.03), 0 1px 6px -1px rgba(0,0,0,.02)` |
| 控件高度 | `--control-height` / `--control-height-sm` / `--control-height-lg` | `32px` / `24px` / `40px` |
| 侧栏宽 | `--sidebar-width` | `288px` |
| 指标卡高 | `--metric-height` | `88px` |
| 主图表高 | `--chart-height-desktop` / `--chart-height-tablet` / `--chart-height-mobile` | `520px` / `440px` / `360px` |
| 数据表高 | `--table-height-desktop` / `--table-height-mobile` | `560px` / `400px` |
| 正文输入框高 | `--textarea-height` | `88px` |

> pyecharts 图表配色沿用项目现有 `PALETTE`（分类色板），但该色板仅用于数据序列化，不参与 UI 控件着色；UI 颜色必须取自上表。

### 6.4 层级表达（空间优先，装饰其次）

- **第一层**：页面主标题 + 主图表 → 最大留白（`--space-12` 周围）、最高字重与最大面积。
- **第二层**：区块标题 + 指标卡 → `--space-8` 间距、`--font-size-heading-3` / `heading-2`。
- **第三层**：正文、表格、参数控件 → `--space-4` 间距、`--font-size-base`。
- **第四层**：caption、提示语、数据源元信息 → `--font-size-sm` + `--color-text-tertiary`。
- 优先用**间距与留白**区分层级，其次用字号/字重，最后才用边框或底色；避免同时叠加粗边框、重阴影与底色。

---

## 7. 留白原则（Whitespace）

1. **亲密性**：相关元素靠近（4–12px），不相关元素拉开（32px+），优先用留白而非分割线分组。
2. **呼吸感**：局部数据区（表格、指标卡）可密集，但每个区块之间必须有 `--space-8` 以上留白；整页不得全密（Carbon / Fluent 2）。
3. **边界留白**：桌面端主内容区左右各至少 `--space-6`（24px），移动端至少 `--space-4`（16px），并尊重安全区（Apple HIG）。
4. **渐进披露**：抓取到的长正文默认折叠在 `st.expander` 中；侧栏高级参数默认收起或分组，降低首屏认知负荷。
5. **图表呼吸**：主图表容器上下左右与相邻区块保持 `--space-8`，图表内部标题与绘图区由 pyecharts 自身留白控制，不再叠加额外容器边距。

---

## 8. 响应式断点规则（Breakpoints）

采用 **Ant Design 5 断点**（唯一断点真源），全部为 `min-width` 移动优先媒体查询：

| 断点 | 区间 | 列布局 | 侧栏 | 主图表高 | gutter | 主区左右留白 |
| --- | --- | --- | --- | --- | --- | --- |
| `xs` | < 576px | 1 列（所有列堆叠） | 折叠为顶部抽屉 / 汉堡菜单（`st.sidebar` 原生行为） | `--chart-height-mobile` 360px | `--space-2` 8px | `--space-4` 16px |
| `sm` | ≥ 576px | 1 列，指标卡 2×2 | 折叠抽屉 | `--chart-height-mobile` 360px | `--space-2` 8px | `--space-4` 16px |
| `md` | ≥ 768px | 指标卡 2×2；URL 区 1:4；表格/条形图堆叠 | 折叠抽屉 | `--chart-height-tablet` 440px | `--space-4` 16px | `--space-6` 24px |
| `lg` | ≥ 992px | 表格/条形图 3:2；四列指标 | 固定 288px | `--chart-height-desktop` 520px | `--space-4` 16px | `--space-6` 24px |
| `xl` | ≥ 1200px | 同 `lg`，主区限宽 1168px 居中 | 固定 288px | `--chart-height-desktop` 520px | `--space-4` 16px | `--space-6` 24px |
| `xxl` | ≥ 1600px | 同 `xl`，主区仍限宽 1168px（防止行宽过长） | 固定 288px | `--chart-height-desktop` 520px | `--space-4` 16px | `--space-6` 24px |

**响应式响应技术（Fluent 2）：**

- `reflow`：`st.columns(4)` 在 `xs/sm` 通过 CSS 换行降级为 2×2 或 1 列；`st.columns([3,2])` 在 `<992px` 堆叠。
- `resize`：图表高度与 gutter 按断点跳档（Token 值切换，不插值）。
- `reposition`：侧栏从左侧固定变为窄屏顶部可展开面板，主内容始终优先可见。
- `show-hide`：窄屏隐藏纯装饰性提示长文案（保留核心操作与结果）。

---

## 9. Design Tokens 单一真源与禁用规则

- **机器可读真源**：`design_tokens.json`（所有数值集中定义）。
- **CSS 变量层**：`design_tokens.css`（从 JSON 生成/同步，供 `app.py` 注入）。
- **Streamlit 主题层**：`.streamlit/config.toml`（`primaryColor` / `backgroundColor` / `secondaryBackgroundColor` / `textColor` 与 JSON 颜色 Token 一一对应，改 Token 必须同步）。
- **Python 接入**：`app.py` 通过 `load_design_tokens_css()` 读取 `design_tokens.css`，并从 `design_tokens.json` 读取图表/表格高度等数值，替换所有硬编码。
- **禁止行为**：
  - ✗ 在 `app.py`、自定义 HTML、pyecharts 配置中写死间距、圆角、字号、组件尺寸；
  - ✗ 混用其他设计体系的数值（如 Carbon 的 `2/6/10/28`、Fluent 的 `20/28/36/52/56`、Apple 的 `40pt/100pt`）；
  - ✗ 使用 `!important` 覆盖 Token（Streamlit 固有样式覆盖除外，且必须引用 Token）；
  - ✗ 新增 Token 前不更新 `DESIGN.md` 与 `design_tokens.json`。
- **扩展流程**：确需新数值 → 先评估是否归入现有档位 → 否则在 `design_tokens.json` 新增具名 Token 并同步 `DESIGN.md` → 再使用。

---

## 10. 视觉检查流程（每次新建或修改前端页面必须执行）

由 Skill `frontend-design-system` 强制执行，闭环如下：

1. **读规范**：读取 `DESIGN.md` + `design_tokens.json`，确认本次改动的 Token 与栅格映射。
2. **实现**：仅使用 Token，禁止硬编码几何数值。
3. **渲染**：启动页面（Streamlit）并用无头 Chrome 在 **1440×900（桌面）、768×1024（平板）、390×844（手机）** 三档视口实际渲染并截图。
4. **自动检查**：
   - Token 合规：扫描源码中是否存在表外 `margin/padding/gap/border-radius/font-size/height` 数值；
   - 布局与对齐：检查区块左边缘一致性、指标卡等高、列比例；
   - 留白与层级：检查区块间距 ≥ `--space-8`、标题字号层级递增；
   - 移动端适配：检查横向溢出（`scrollWidth > clientWidth`）、列堆叠、触控目标 ≥44px。
5. **人工/视觉复核**：查看截图确认对齐、留白、视觉层级与移动端观感。
6. **自动修正**：发现问题 → 回到 Token/布局层修正 → 重新渲染截图 → 复检直到通过。
7. **产出**：检查报告 `design-check/report.json` 与三档截图保存在 `design-check/` 目录。

检查清单详见 Skill：`E:/作业/python实训/.workbuddy/skills/frontend-design-system/SKILL.md`。
