# 学生实训空架指南 —— P3.3 ISO 22400 产线 KPI 驾驶舱与自动日报（`p33_kpi_cockpit`）

> 适用课程：03-Python 程序设计-项目实战 · W05 第 9 次课（工单 P3）
> 业务场景：雅迪基地产线生产监控、ISO 22400 OEE/良率 KPI 实时看板与四段式自动 PDF/HTML 日报。

---

## 一、实训任务背景

车间班组长与生产主管每天早会需要快速掌握产线产量、加权良率、设备在线率、振动告警与 OEE 效率对标，并留存可归档的 PDF 生产日报。
本实训要求你打通上游数据（优先消费 P2.1 `clean.csv` 或 P5.5 交接 CSV，缺失时按固定种子合成兜底），实现 **5 项必选 KPI + 4 项扩展 KPI（共 9 项）**、红/黄/绿灯阈值判定、四段式 HTML/PDF 日报渲染，以及 Streamlit 驾驶舱交互选择联动钻取（`on_select="rerun"` 与 CLI 共用 `core.drill_rows()` 单一真源）。

---

## 二、学生需实现的模块与函数清单（对齐 `src/kpi_cockpit/` 与 `app.py` 真实接口）

| 序号 | 模块路径 | 核心函数/接口签名 | 实训实现要点与职责 |
|---|---|---|---|
| 1 | `src/kpi_cockpit/data_source.py` | `load(cfg, here, source, csv_path)` & `from_clean(...)` / `synth_records(cfg)` | **数据源接入**：按 `candidates` 顺序探测真实 CSV，缺失时按 `seed=2026` 合成 30 分钟粒度数据，记录 `provenance` 溯源信息 |
| 2 | `src/kpi_cockpit/core.py` | `filter_records(records, start, end, devices, date)` & `previous_window(...)` | 按时间窗与设备列表过滤记录，并构造上一对比周期用于计算 KPI 环比 `delta` |
| 3 | `src/kpi_cockpit/core.py` | `compute_kpis(records, rules, lines, prev)` | 计算 5 项必选（总产量、加权平均良率、设备在线数、今日告警数、效率对标）+ 4 项扩展（OEE 均值、计划达成率、平均温度、最高振动）及红/黄/绿灯 `tone` |
| 4 | `src/kpi_cockpit/core.py` | `trend(records, bucket)` & `anomalies(records, rules, topk)` | 生成趋势聚合序列；筛选 `temp > 90℃` 或 `vib > 4.5 mm/s` 的异常记录并生成处置建议 `suggest()` |
| 5 | `src/kpi_cockpit/core.py` | `drill_rows(selection_points, rows, rules)` & `drill_fingerprint(det)` | **A 档联动钻取单一真源**：将图表点选/表格选中事件映射为受 `drill.max_rows` 限制的明细行，并用 `zlib.crc32` 生成确定性指纹 |
| 6 | `src/kpi_cockpit/report.py` | `render_html(ctx, template_path)` & `render_pdf(...)` & `verify_pdf(path, min_bytes)` | 渲染四段式日报（生产概览/详细分析/异常识别/数据附表 50 行），生成非平凡 PDF（`≥1500` 字节，中文字体自动回退 CID） |
| 7 | `src/kpi_cockpit/report.py` | `ui_rubric(rubric_cfg, html, app_src, rules)` | 对真实产物执行 5 项客观美观度检查（标题层级、单位标注、配色、图例、响应式），拒绝主观自评 |
| 8 | `src/kpi_cockpit/schedule.py` | `next_fire(now, at)` & `mailto(...)` & `crontab_line(...)` | A 档定时调度与邮件链接生成，同时校验 HTML 窄屏响应式断点（`≤768px`） |
| 9 | `app.py` | Streamlit 交互仪表盘 | 使用 `@st.cache_data(ttl=300)` 缓存数据；绑定 `st.plotly_chart` / `st.dataframe` 的 `on_select="rerun"` 调用 `core.drill_rows()` |

---

## 三、D / C / B / A 分级验收步骤

1. **D 档（及格）：5 项核心 KPI 正确 + PDF 日报合法生成**
   - 运行 `python run.py`，确认 `output/kpi.json`、`output/daily_report.html`、`output/daily_report.pdf` 产出且 PDF 字节数 `≥ 1500`。
2. **C 档（良好）：多维筛选与趋势/异常明细联动可用**
   - 验证 `core.drill_rows()` 与时间/设备筛选正确返回受限明细行，且日报耗时 `< 120s`。
3. **B 档（优秀）：≥ 7 项指标（实测 9 项）+ UI 客观美观度 ≥ 4/5**
   - 核对 `output/report.txt` 中 9 项 KPI 完整、客观 `ui_rubric` 得分 `≥ 4/5`；修改 `rules.yaml` 权重为 0 时 B 档可被当场证伪。
4. **A 档（超优）：真选择事件联动明细 + 定时/邮件产物 + 移动端适配**
   - 运行 `python run.py --app-check` 执行 Streamlit 无头 `AppTest` 校验；
   - 确认 HTML 含 `max-width ≤ 768px` 媒体查询、`mailto` 与定时配置完整，且双次运行结果确定性一致。

---

## 四、`pytest` 自检与验收命令

在 `教材出版资料/下册/05-工程化项目/p33_kpi_cockpit` 目录下执行：

```bash
# 1. 运行看板与自动日报生成管道
python run.py

# 2. 启动无头 Streamlit 仪表盘自检（无需打开浏览器）
python run.py --app-check

# 3. 启动真实交互式仪表盘（本地预览）
streamlit run app.py

# 4. 全量单元测试（270 例 / 11 文件，应全绿）
python -m pytest -q

# 5. 分项自检核心计算、仪表盘交互与四档闸门
python -m pytest tests/test_core.py tests/test_report.py -v
python -m pytest tests/test_dashboard.py tests/test_tier_gates.py -v
```
