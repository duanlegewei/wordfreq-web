# -*- coding: utf-8 -*-
"""
文章 URL 词频分析与可视化（Streamlit + pyecharts + jieba）

功能：
1. 文本输入框输入文章 URL，请求并抓取网页正文
2. 使用 jieba 对正文分词并统计词频
3. 使用 pyecharts 绘制词云等 10 种图表，通过 st.sidebar 下拉框筛选图型
4. 交互过滤低频词（最小词频滑块 + 自定义停用词）
5. 展示词频排名前 20 的词汇

运行：streamlit run app.py
"""

import csv
import io
import json
import re
from collections import Counter
from pathlib import Path
from urllib.parse import urlparse

import jieba
import pandas as pd
import requests
import streamlit as st
import urllib3
from bs4 import BeautifulSoup
from pyecharts import options as opts
from pyecharts.charts import (
    Bar,
    Funnel,
    Line,
    Pie,
    Radar,
    Scatter,
    TreeMap,
    WordCloud,
)
from streamlit.components.v1 import html as st_html

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

# ---------------------------------------------------------------------------
# 设计 Token（单一真源：design_tokens.json / design_tokens.css）
# ---------------------------------------------------------------------------
ROOT_DIR = Path(__file__).resolve().parent


def load_design_tokens() -> dict:
    """读取设计 Token 真源，供 Python 侧组件尺寸使用（不缓存，改动即时生效）。"""
    token_path = ROOT_DIR / "design_tokens.json"
    return json.loads(token_path.read_text(encoding="utf-8"))


def load_design_tokens_css() -> str:
    """读取统一 CSS 变量与布局规则，禁止在页面中硬编码几何数值。"""
    css_path = ROOT_DIR / "design_tokens.css"
    return css_path.read_text(encoding="utf-8")


TOKENS = load_design_tokens()
COLOR = TOKENS["color"]
FONT_SIZE = TOKENS["typography"]["fontSize"]
RADIUS = TOKENS["radius"]
SPACE = TOKENS["spacing"]
RESPONSIVE = TOKENS["responsive"]
CHART_HEIGHT = RESPONSIVE["chartHeight"]["xl"]   # 桌面端基准，窄屏由 CSS 变量降级
TABLE_HEIGHT = RESPONSIVE["tableHeight"]["xl"]

# ---------------------------------------------------------------------------
# 页面基础配置
# ---------------------------------------------------------------------------
st.set_page_config(
    page_title="文章词频分析与可视化",
    page_icon="chart_with_upwards_trend",
    layout="wide",
    initial_sidebar_state="auto",
)

DEFAULT_URL = "http://finance.people.com.cn/n1/2026/1218/c1004-40853517.html"

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
}

# 网页正文常见容器，按优先级排列
CONTENT_SELECTORS = [
    "#rwb_zw",
    ".rm_txt_con",
    ".box_con",
    "article",
    "main",
    ".article",
    ".post-content",
    ".entry-content",
    "#artibody",
    "#article",
    "#content",
    ".content",
    ".news_content",
    "#zoom",
    ".detail",
]

NOISE_TAGS = [
    "script", "style", "noscript", "nav", "footer", "header",
    "aside", "form", "iframe", "svg", "button", "select",
]

# 常见中文停用词
STOPWORDS = set("""
的 了 和 是 就 都 而 及 与 着 或 一个 没有 我们 你们 他们 她们 它们 这个 那个 这些 那些
在 有 我 你 他 她 它 不 人 来 到 大 为 和 国 地 道 以 于 上 下 之 也 很 到 说 要 去
你 会 着 没有 看 好 自己 这 那 里 后 能 对 将 两 可 中 与 及 更 并 但 又 被 给 从
什么 怎么 如何 为什么 因为 所以 如果 虽然 但是 而且 并且 以及 或者 还是 就是 只是 不仅
表示 认为 指出 强调 提出 进行 通过 可以 应该 需要 能够 已经 正在 即将 对于 关于 作为
其中 同时 此外 另外 例如 比如 以及 等等 之后 之前 以上 以下 目前 现在 今天 昨天 明年
一个 一些 一样 一种 一切 一定 一方面 另一方面 相关 有关 各种 不同 主要 重要 更加 十分
非常 比较 尤其 特别 完全 基本 大致 一般 通常 往往 经常 有时 偶尔 一直 始终 已经 曾经
把 被 让 给 向 朝 往 从 自 由 因 为 了 着 过 吗 呢 吧 啊 呀 哦 嗯 啊
也 又 再 还 只 才 就 却 竟 偏 倒 并 且 而 或
个 件 次 条 项 种 类 批 名 位 家 间 所 部 分 秒 分 时 天 日 月 年
the and for with that this from have are was were will can may more than
""".split())

# 内置兜底示例文本（网络异常时使用）
SAMPLE_TEXT = (
    "人工智能正在深刻改变文物保护与利用的方式。借助高精度三维扫描、图像识别与深度学习技术，"
    "博物馆能够为珍贵文物建立数字档案，让修复工作更加精准，也让更多观众通过线上展厅近距离欣赏文物。"
    "技术人员表示，人工智能并不是要替代文保工作者，而是帮助人们拓展能力边界，把更多精力投入到"
    "价值判断、历史研究与创造性阐释当中。在未来，数据与算法将持续赋能文化遗产保护，"
    "让历史遗产以更鲜活的方式走进公众生活，实现文化传承与科技创新的双向融合。"
)

# 图表配色
PALETTE = [
    "#4C78A8", "#F58518", "#E45756", "#54A24B", "#B279A2",
    "#FF9DA6", "#9D755D", "#BAB0AC", "#3B82F6", "#10B981",
    "#8B5CF6", "#F59E0B", "#06B6D4", "#EC4899", "#6366F1",
]

CHART_NAMES = [
    "词云图",
    "柱状图",
    "横向条形图",
    "折线图",
    "饼图",
    "玫瑰饼图",
    "散点图",
    "漏斗图",
    "雷达图",
    "矩形树图",
]


# ---------------------------------------------------------------------------
# 1. URL 请求与正文抓取
# ---------------------------------------------------------------------------
def normalize_url(raw: str) -> str:
    """补全协议并做基础合法性检查。"""
    raw = (raw or "").strip()
    if not raw:
        return ""
    if not re.match(r"^https?://", raw, re.IGNORECASE):
        raw = "http://" + raw
    parsed = urlparse(raw)
    if not parsed.netloc or "." not in parsed.netloc and parsed.netloc != "localhost":
        return ""
    return raw


def clean_text(text: str) -> str:
    text = text.replace("\u3000", " ").replace("\xa0", " ")
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def decode_response(resp) -> str:
    enc = resp.encoding
    if not enc or enc.lower() in ("iso-8859-1", "latin-1"):
        enc = resp.apparent_encoding or "utf-8"
    try:
        return resp.content.decode(enc, errors="replace")
    except (LookupError, TypeError):
        return resp.content.decode("utf-8", errors="replace")


@st.cache_data(show_spinner=False, ttl=3600)
def fetch_article(url: str, timeout: int = 15):
    """请求 URL 并抽取文章标题与正文，返回 (title, text, final_url)。"""
    resp = requests.get(
        url, headers=HEADERS, timeout=timeout, verify=False, allow_redirects=True
    )
    resp.raise_for_status()

    ctype = resp.headers.get("Content-Type", "")
    if ctype and "html" not in ctype.lower() and "text/plain" not in ctype.lower():
        raise ValueError(f"该链接返回的不是网页文本（Content-Type: {ctype}）")

    soup = BeautifulSoup(decode_response(resp), "lxml")
    title = soup.title.get_text(strip=True) if soup.title else ""
    h1 = soup.find("h1")
    if h1 and len(h1.get_text(strip=True)) > 3:
        title = h1.get_text(strip=True)
    title = title or "未命名文章"

    for tag in soup(NOISE_TAGS):
        tag.decompose()

    body_text = ""
    for selector in CONTENT_SELECTORS:
        node = soup.select_one(selector)
        if node:
            candidate = clean_text(node.get_text(" ", strip=True))
            if len(candidate) >= 100:
                body_text = candidate
                break

    if not body_text:
        root = soup.body or soup
        body_text = clean_text(root.get_text(" ", strip=True))

    if len(body_text) < 30:
        raise ValueError("未能从该网页提取到足够的正文内容，请换一个文章链接重试")

    return title, body_text, resp.url


# ---------------------------------------------------------------------------
# 2. 分词与词频统计
# ---------------------------------------------------------------------------
@st.cache_data(show_spinner=False)
def segment_and_count(text: str, cut_all: bool, use_stopwords: bool, extra_stops: tuple):
    """jieba 分词 + 停用词/标点/单字过滤 + 词频统计。"""
    stops = (STOPWORDS | set(extra_stops)) if use_stopwords else set()
    tokens = jieba.lcut(text, cut_all=cut_all)
    words = []
    for tok in tokens:
        tok = tok.strip().lower()
        if len(tok) < 2 or tok in stops:
            continue
        if re.fullmatch(r"[\d.\-+]+", tok):
            continue
        has_cn = bool(re.search(r"[\u4e00-\u9fff]", tok))
        has_en = bool(re.fullmatch(r"[a-z][a-z0-9\-]*", tok))
        if not (has_cn or has_en):
            continue
        words.append(tok)
    return words, Counter(words)


def filter_by_freq(counter: Counter, min_freq: int, top_n: int):
    """交互过滤低频词，返回按词频降序排列的 (词, 词频) 列表。"""
    return [(w, c) for w, c in counter.most_common() if c >= min_freq][:top_n]


# ---------------------------------------------------------------------------
# 3. pyecharts 图表构建（10 种图型）
# ---------------------------------------------------------------------------
def make_title(subtitle: str, chart_name: str):
    short = subtitle[:26] + ("..." if len(subtitle) > 26 else "")
    return opts.TitleOpts(
        title=chart_name,
        subtitle=f"文章：{short}",
        pos_left="center",
        title_textstyle_opts=opts.TextStyleOpts(
            font_size=int(FONT_SIZE["heading4"].removesuffix("px")),
            color=COLOR["text"],
            font_weight="bold",
        ),
        subtitle_textstyle_opts=opts.TextStyleOpts(
            font_size=int(FONT_SIZE["sm"].removesuffix("px")),
            color=COLOR["textTertiary"],
        ),
    )


def init_chart(height: int):
    return opts.InitOpts(
        width="100%", height=f"{height}px", bg_color=COLOR["bgContainer"]
    )


def build_chart(chart_name: str, items, article_title: str, height: int = CHART_HEIGHT):
    """根据所选图型构建并返回 pyecharts 图表对象。"""
    if not items:
        return None
    words = [w for w, _ in items]
    freqs = [c for _, c in items]
    max_freq = max(freqs)
    title = make_title(article_title, chart_name)
    tooltip = opts.TooltipOpts(trigger="item", formatter="{b}: {c} ({d}%)")

    if chart_name == "词云图":
        chart = WordCloud(init_opts=init_chart(height))
        chart.add(
            "",
            [(w, c) for w, c in items],
            word_size_range=[20, 100],
            shape="circle",
            width="100%",
            height=f"{height}px",
            tooltip_opts=opts.TooltipOpts(trigger="item", formatter="{b}: {c}"),
        )
        chart.set_global_opts(title_opts=title)
        return chart

    if chart_name == "柱状图":
        chart = Bar(init_opts=init_chart(height))
        chart.add_xaxis(words)
        chart.add_yaxis(
            "词频", freqs,
            itemstyle_opts=opts.ItemStyleOpts(color=PALETTE[0]),
            label_opts=opts.LabelOpts(position="top", is_show=True),
        )
        chart.set_global_opts(
            title_opts=title,
            xaxis_opts=opts.AxisOpts(axislabel_opts=opts.LabelOpts(rotate=35, interval=0)),
            yaxis_opts=opts.AxisOpts(name="词频", splitline_opts=opts.SplitLineOpts(is_show=True)),
            tooltip_opts=opts.TooltipOpts(trigger="axis", axis_pointer_type="shadow"),
            datazoom_opts=[opts.DataZoomOpts(type_="inside"), opts.DataZoomOpts(type_="slider")],
        )
        return chart

    if chart_name == "横向条形图":
        chart = Bar(init_opts=init_chart(height))
        chart.add_xaxis(words)
        chart.add_yaxis(
            "词频", freqs,
            itemstyle_opts=opts.ItemStyleOpts(color=PALETTE[4]),
            label_opts=opts.LabelOpts(position="right", is_show=True),
        )
        chart.reversal_axis()
        chart.set_global_opts(
            title_opts=title,
            xaxis_opts=opts.AxisOpts(name="词频", splitline_opts=opts.SplitLineOpts(is_show=True)),
            yaxis_opts=opts.AxisOpts(axislabel_opts=opts.LabelOpts(interval=0)),
            tooltip_opts=opts.TooltipOpts(trigger="axis", axis_pointer_type="shadow"),
            datazoom_opts=[opts.DataZoomOpts(type_="inside", orient="vertical")],
        )
        return chart

    if chart_name == "折线图":
        chart = Line(init_opts=init_chart(height))
        chart.add_xaxis(words)
        chart.add_yaxis(
            "词频", freqs,
            is_smooth=True,
            symbol="circle",
            symbol_size=8,
            linestyle_opts=opts.LineStyleOpts(width=3, color=PALETTE[0]),
            itemstyle_opts=opts.ItemStyleOpts(color=PALETTE[0]),
            areastyle_opts=opts.AreaStyleOpts(opacity=0.18, color=PALETTE[0]),
        )
        chart.set_global_opts(
            title_opts=title,
            xaxis_opts=opts.AxisOpts(axislabel_opts=opts.LabelOpts(rotate=35, interval=0)),
            yaxis_opts=opts.AxisOpts(name="词频", splitline_opts=opts.SplitLineOpts(is_show=True)),
            tooltip_opts=opts.TooltipOpts(trigger="axis"),
        )
        return chart

    if chart_name == "饼图":
        chart = Pie(init_opts=init_chart(height))
        chart.add(
            "词频", items[:12],
            radius=["32%", "68%"],
            label_opts=opts.LabelOpts(formatter="{b}: {c} ({d}%)"),
        )
        chart.set_global_opts(title_opts=title, tooltip_opts=tooltip)
        chart.set_colors(PALETTE)
        return chart

    if chart_name == "玫瑰饼图":
        chart = Pie(init_opts=init_chart(height))
        chart.add(
            "词频", items[:12],
            radius=["18%", "75%"],
            rosetype="area",
            label_opts=opts.LabelOpts(formatter="{b}: {c}"),
        )
        chart.set_global_opts(title_opts=title, tooltip_opts=tooltip)
        chart.set_colors(PALETTE)
        return chart

    if chart_name == "散点图":
        chart = Scatter(init_opts=init_chart(height))
        chart.add_xaxis(words)
        chart.add_yaxis(
            "词频", freqs,
            symbol_size=14,
            itemstyle_opts=opts.ItemStyleOpts(color=PALETTE[2], opacity=0.75),
            label_opts=opts.LabelOpts(is_show=False),
        )
        chart.set_global_opts(
            title_opts=title,
            xaxis_opts=opts.AxisOpts(
                name="词汇", type_="category",
                axislabel_opts=opts.LabelOpts(rotate=35, interval=0),
            ),
            yaxis_opts=opts.AxisOpts(name="词频", splitline_opts=opts.SplitLineOpts(is_show=True)),
            tooltip_opts=opts.TooltipOpts(trigger="item", formatter="{b}: {c} 次"),
        )
        return chart

    if chart_name == "漏斗图":
        chart = Funnel(init_opts=init_chart(height))
        chart.add(
            "词频", items[:10],
            gap=2,
            label_opts=opts.LabelOpts(position="right", formatter="{b}: {c}"),
        )
        chart.set_global_opts(title_opts=title, tooltip_opts=opts.TooltipOpts(trigger="item"))
        chart.set_colors(PALETTE)
        return chart

    if chart_name == "雷达图":
        top = items[:6]
        chart = Radar(init_opts=init_chart(height))
        chart.add_schema(
            schema=[opts.RadarIndicatorItem(name=w, max_=max_freq) for w, _ in top],
            splitarea_opt=opts.SplitAreaOpts(is_show=True),
        )
        chart.add(
            "高频词词频", [[c for _, c in top]],
            linestyle_opts=opts.LineStyleOpts(width=2, color=PALETTE[0]),
            areastyle_opts=opts.AreaStyleOpts(opacity=0.25, color=PALETTE[0]),
        )
        chart.set_global_opts(title_opts=title, tooltip_opts=opts.TooltipOpts(trigger="item"))
        return chart

    if chart_name == "矩形树图":
        chart = TreeMap(init_opts=init_chart(height))
        chart.add(
            "词频", [{"name": w, "value": c} for w, c in items],
            label_opts=opts.LabelOpts(formatter="{b}\n{c}"),
            itemstyle_opts=opts.ItemStyleOpts(
                border_color=COLOR["bgContainer"], border_width=2
            ),
        )
        chart.set_global_opts(title_opts=title, tooltip_opts=opts.TooltipOpts(trigger="item"))
        chart.set_colors(PALETTE)
        return chart

    return None


# ---------------------------------------------------------------------------
# 4. 将 pyecharts 图表嵌入 Streamlit（优先使用本地 echarts.min.js，离线可用）
# ---------------------------------------------------------------------------
@st.cache_data(show_spinner=False)
def load_local_js(filename: str) -> str:
    """读取本地 JS 资源（echarts.min.js / echarts-wordcloud.min.js），离线可用。"""
    js_path = Path(__file__).resolve().parent / "assets" / filename
    if js_path.exists():
        return js_path.read_text(encoding="utf-8")
    return ""


def display_chart(chart, height: int = CHART_HEIGHT):
    embed_html = chart.render_embed()
    # 将外部 CDN 脚本全部替换为本地内联资源，避免网络/证书问题导致图表空白
    for filename, pattern in (
        ("echarts.min.js", r'<script[^>]*src="[^"]*echarts\.min\.js"[^>]*></script>'),
        ("echarts-wordcloud.min.js", r'<script[^>]*src="[^"]*echarts-wordcloud\.min\.js"[^>]*></script>'),
    ):
        local_js = load_local_js(filename)
        if local_js:
            embed_html = re.sub(
                pattern,
                lambda _m, js=local_js: '<script type="text/javascript">' + js + "</script>",
                embed_html,
                count=1,
            )
    embed_html = embed_html.replace(
        "<body >", '<body style="margin:0;padding:0;overflow:hidden;">'
    )
    if hasattr(st, "iframe"):
        st.iframe(embed_html, height=height + 8)
    else:
        st_html(embed_html, height=height + 8, scrolling=False)


# ---------------------------------------------------------------------------
# 5. 页面交互
# ---------------------------------------------------------------------------
# 注入统一 Design Tokens（CSS 变量 + 响应式布局规则）
st.markdown(f"<style>\n{load_design_tokens_css()}\n</style>", unsafe_allow_html=True)

# session_state 保存已抓取文章，切换图表时无需重复请求
if "article" not in st.session_state:
    try:
        _title, _text, _final = fetch_article(DEFAULT_URL)
        st.session_state.article = {
            "url": DEFAULT_URL, "final_url": _final, "title": _title, "text": _text
        }
    except Exception:
        st.session_state.article = {
            "url": "", "final_url": "", "title": "内置示例文章：人工智能与文物保护", "text": SAMPLE_TEXT
        }

st.title("文章词频分析与可视化")
st.caption("输入文章 URL → 抓取正文 → jieba 分词统计 → 交互过滤低频词 → pyecharts 多图型可视化")

# --- 主区：URL 输入与抓取按钮 ---
with st.container(border=True):
    st.subheader("1. 输入文章 URL 并采集文本")
    with st.form("url_form", clear_on_submit=False):
        url_input = st.text_input(
            "文章 URL",
            value=st.session_state.get("url_input", DEFAULT_URL),
            placeholder="请输入 http/https 开头的文章链接，例如 https://...",
            label_visibility="visible",
        )
        col_btn, col_tip = st.columns([1, 4])
        with col_btn:
            submitted = st.form_submit_button("抓取并分析", type="primary", use_container_width=True)
        with col_tip:
            st.markdown(
                '<div class="ds-hint">'
                "默认已载入一篇示例文章；也可粘贴任意新闻、博客或公告链接。</div>",
                unsafe_allow_html=True,
            )

    if submitted:
        url = normalize_url(url_input)
        if not url:
            st.error("请输入有效的文章 URL（需包含域名，如 www.example.com/article）")
        else:
            with st.spinner("正在请求 URL 并提取正文..."):
                try:
                    title, text, final_url = fetch_article(url)
                    st.session_state.article = {
                        "url": url, "final_url": final_url, "title": title, "text": text
                    }
                    st.session_state.url_input = url_input
                    st.success(f"抓取成功：{title}（正文 {len(text)} 字）")
                except Exception as exc:
                    st.error(f"抓取失败：{type(exc).__name__}: {exc}")
                    st.info("若目标站点限制访问，可更换链接或点击下方「使用内置示例文本」。")

    if st.button("使用内置示例文本", use_container_width=False):
        st.session_state.article = {
            "url": "", "final_url": "",
            "title": "内置示例文章：人工智能与文物保护",
            "text": SAMPLE_TEXT,
        }
        st.info("已切换为内置示例文本。")

article = st.session_state.article

# --- 侧边栏：图型筛选与低频词交互过滤 ---
st.sidebar.title("控制面板")
st.sidebar.divider()

st.sidebar.subheader("图型筛选（10 种）")
chart_name = st.sidebar.selectbox(
    "选择可视化图型",
    options=CHART_NAMES,
    index=0,
    help="通过下拉框筛选 pyecharts 图型，包含词云、柱状图、折线图、饼图等 10 种",
)

st.sidebar.divider()
st.sidebar.subheader("分词与低频词过滤")
cut_mode = st.sidebar.radio("分词模式", ["精确模式", "全模式"], index=0)
use_stopwords = st.sidebar.checkbox("启用内置停用词过滤", value=True)
custom_stops = st.sidebar.text_area(
    "自定义停用词（逗号或空格分隔）",
    value="",
    height=int(TOKENS["control"]["textareaHeight"].removesuffix("px")),
    placeholder="例如：表示, 认为, 记者",
)
min_freq = st.sidebar.slider(
    "低频词过滤：最小词频",
    min_value=1, max_value=30, value=2, step=1,
    help="词频低于该阈值的词汇将被过滤掉",
)
top_n = st.sidebar.slider(
    "图表展示词数（Top N）",
    min_value=5, max_value=40, value=20, step=1,
)

st.sidebar.divider()
st.sidebar.caption("当前数据源")
st.sidebar.markdown(f"**标题**：{article['title'][:40]}")
st.sidebar.markdown(f"**链接**：{article['url'] or '内置示例文本'}")
st.sidebar.markdown(f"**图型**：{chart_name} ｜ **最小词频**：{min_freq}")

# --- 分词统计 ---
extra = tuple(w.strip() for w in re.split(r"[,，、\s]+", custom_stops) if w.strip())
with st.spinner("正在分词并统计词频..."):
    all_words, counter = segment_and_count(
        article["text"], cut_mode == "全模式", use_stopwords, extra
    )

filtered_items = filter_by_freq(counter, min_freq, max(top_n, 20))
chart_items = filter_by_freq(counter, min_freq, top_n)

# --- 统计指标 ---
st.subheader("2. 文本采集与分词统计结果")
m1, m2, m3, m4 = st.columns(4)
m1.metric("正文字符数", f"{len(article['text']):,}")
m2.metric("分词总数", f"{len(all_words):,}")
m3.metric("有效词汇量（去重）", f"{len(counter):,}")
m4.metric(f"过滤后词汇（≥{min_freq}次）", f"{sum(1 for c in counter.values() if c >= min_freq):,}")

with st.expander("查看抓取到的正文内容", expanded=False):
    st.markdown(f"**文章标题**：{article['title']}")
    if article["final_url"]:
        st.markdown(f"**最终 URL**：{article['final_url']}")
    st.write(article["text"])

# --- 可视化图表 ---
st.subheader(f"3. pyecharts 可视化 — {chart_name}")
chart = build_chart(chart_name, chart_items, article["title"], height=CHART_HEIGHT)
if chart is not None:
    display_chart(chart, height=CHART_HEIGHT)
else:
    st.warning("当前过滤条件下没有可展示的词汇，请调低「最小词频」或更换文章。")

# --- 词频前 20 排名 ---
st.subheader("4. 词频排名前 20 的词汇")
top20 = [(w, c) for w, c in counter.most_common() if c >= min_freq][:20]
if top20:
    total_freq = sum(c for _, c in top20)
    df = pd.DataFrame(
        [
            {"排名": i + 1, "词汇": w, "词频": c, "占比": f"{c / total_freq * 100:.2f}%"}
            for i, (w, c) in enumerate(top20)
        ]
    )
    c_table, c_bar = st.columns([3, 2])
    with c_table:
        st.dataframe(df, hide_index=True, use_container_width=True, height=TABLE_HEIGHT)
        csv_buf = io.StringIO()
        writer = csv.writer(csv_buf)
        writer.writerow(["排名", "词汇", "词频", "占比"])
        for row in df.itertuples(index=False):
            writer.writerow(list(row))
        st.download_button(
            "下载词频 Top20 CSV",
            data=csv_buf.getvalue().encode("utf-8-sig"),
            file_name="wordfreq_top20.csv",
            mime="text/csv",
        )
    with c_bar:
        st.bar_chart(
            pd.DataFrame({"词频": [c for _, c in top20]}, index=[w for w, _ in top20]),
            horizontal=True,
            height=TABLE_HEIGHT,
        )
else:
    st.info("暂无符合条件的词汇，请调低最小词频阈值。")
