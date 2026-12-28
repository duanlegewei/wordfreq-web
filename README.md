# 文章词频分析与可视化

基于 Streamlit + jieba + pyecharts 的文本分析 Web 应用：输入文章 URL → 抓取正文 → 分词统计 → 交互过滤低频词 → 10 种图表可视化 → 词频 Top20 排名与 CSV 下载。

## 本地运行

```bash
pip install -r requirements.txt
streamlit run app.py
```

默认访问 `http://localhost:8501`。

## 部署到 Streamlit Community Cloud

> 注意：Streamlit Community Cloud 仅支持连接 **GitHub** 仓库，不支持 Gitee。

1. 将本项目推送到 GitHub 公开仓库（需包含 `app.py` 与 `requirements.txt`）。
2. 打开 [share.streamlit.io](https://share.streamlit.io)，用 GitHub 账号登录并授权。
3. 点击 **New app** → 选择仓库、分支 `main`、主文件 `app.py` → **Deploy**。
4. 部署完成后获得公开链接 `https://<your-app>.streamlit.app`。

## 功能

- URL 正文抓取（含内置示例文本兜底）
- jieba 精确/全模式分词、内置与自定义停用词、最小词频过滤
- 10 种 pyecharts 图表：词云、柱状、横向条形、折线、饼图、玫瑰饼图、散点、漏斗、雷达、矩形树图
- 4 项统计指标、词频 Top20 表格与 CSV 下载

## 设计规范

页面遵循项目统一设计规范，见 `DESIGN.md`、`design_tokens.json`、`design_tokens.css`。
