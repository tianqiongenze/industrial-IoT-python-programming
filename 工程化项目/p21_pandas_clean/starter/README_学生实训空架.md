# 学生实训空架指南 —— P2.1 Pandas 工业数据清洗管道（`p21_pandas_clean`）

> 适用课程：03-Python 程序设计-项目实战 · W03 第 5 次课（工单 P2.1）
> 业务场景：雅迪基地车间设备时序采集数据清洗与质量审计台账构建。

---

## 一、实训任务背景

产线注塑、冲压与动力设备的原始采集文件 `data/p21_raw.csv`（约 1206 行）普遍存在以下典型脏数据问题：
1. **时间戳格式混杂**：同时存在 `%Y-%m-%d %H:%M:%S`、`%m/%d/%Y %H:%M`、`%Y%m%d%H%M%S` 三种格式；
2. **字段缺失**：温度（`temp`）、压力（`press`）、工况状态（`status`）存在空值，不能粗暴一刀切 `dropna()`；
3. **异常越界**：传感器漂移导致温度超出 `[20, 120]℃` 或 IQR 统计护栏，需隔离入异常台账；
4. **语义重复**：同一设备同一时刻 `(device_id, ts)` 出现重复上传。

本实训要求你基于 `config/rules.yaml` 规则外置配置，补全七步可审计、可复现的 Pandas 清洗管道，产出 `output/clean.csv`、异常隔离台账 `output/anomalies.csv`、缺失策略对比表及质量评分报告，为下游 P2.2 特征工程和 P3.3 驾驶舱提供高质量真源数据。

---

## 二、学生需实现的模块与函数清单（对齐 `src/pd_clean/` 真实接口）

请对照 `src/pd_clean/` 目录结构逐项实现以下核心接口（保持纯函数零 IO 风格，所有阈值与列名从 `cfg: Settings` 读取，禁止硬编码）：

| 序号 | 模块路径 | 核心函数/接口签名 | 实训实现要点与职责 |
|---|---|---|---|
| 1 | `src/pd_clean/core.py` | `inspect_schema(df, cfg)` | **步骤 0（摸底体检）**：校验 `required_columns`（`device_id/ts/temp/press/status`）是否齐全，缺列立即抛出 `PipelineError` 拒收 |
| 2 | `src/pd_clean/core.py` | `convert_types(df, cfg)` | **步骤 1（类型与时间统一）**：数值列强制 `to_numeric(errors="coerce")`；按 `cfg.lst("pipeline.ts_formats")` 逐格式解析时间戳并 `combine_first` 合并 |
| 3 | `src/pd_clean/core.py` | `handle_missing(df, cfg)` | **步骤 2（分层缺失处理）**：缺失率 `>0.30` 整列剔除；`temp` 按设备组内时间顺序线性插值；`press` 中位数填充；`status` 众数填充（兜底 `UNKNOWN`）；最后对 `dropna_columns` 兜底删行 |
| 4 | `src/pd_clean/core.py` | `detect_anomalies(df, cfg)` | **步骤 3（双轨异常隔离）**：分别标记 IQR 统计异常（`hit_stat`）与物理限位异常（`hit_business`），取并集导出异常台账并按 `outlier_action` 执行 `remove` 或 `clip` |
| 5 | `src/pd_clean/core.py` | `dedupe(df, cfg)` | **步骤 4（语义去重）**：按 `dedupe_subset=["device_id", "ts"]` 保留 `first`，并保证输出重复率为 `0.0%` |
| 6 | `src/pd_clean/core.py` | `apply_custom_rules(df, cfg)` & `validate(df, cfg)` | **步骤 5（严格校验与自定义规则）**：执行 `custom_rules`（`df.query` 语法）过滤，断言区间合法性与设备组内时间单调性 |
| 7 | `src/pd_clean/core.py` | `flag_process_limits(df, cfg)` & `score(df, cfg)` | **步骤 6（工艺红黄线打标与评分）**：对 `warn(80℃)`/`danger(95℃)` 只打旗标不删行；按 `完整性40 + 合规性30 + 一致性20 + 时间性10` 计算百分制质量分 |
| 8 | `src/pd_clean/core.py` | `build_state(df, cfg)` & `incremental_split(df, state, cfg)` | **A 档进阶（增量断点）**：记录分设备最新水位 `last_ts_by_device`，实现仅处理增量记录且重放结果与全量逐字节一致 |
| 9 | `src/pd_clean/pipeline.py` | `run_pipeline(df, cfg)` & `run(cfg, out_dir, ...)` | 串联 7 步纯函数流程、记录 `step_ledger` 审计台账、落盘 7 份产物并输出分层达标结论 |

---

## 三、D / C / B / A 分级验收步骤

1. **D 档（及格）：管道完整 + 质量分 ≥ 85 + PEP 8 ≥ 75%**
   - 跑通 `python run.py`，确认 `output/clean.csv`、`output/anomalies.csv`、`output/report.txt` 全部生成；
   - 查看 `output/report.txt` 质量评分 ≥ 85 分，重复率 `0.0000%`，内置 `stylecheck` PEP 8 达标率 ≥ 75%。
2. **C 档（良好）：质量分 ≥ 88 + 处理日志逐字节可复现**
   - 连续两次运行 `python run.py`，核对 `output/clean_log.txt` 与逐步行数变动台账逐字节一致（`output/` 不含墙钟时间戳）。
3. **B 档（优秀）：质量分 ≥ 90 + PEP 8 ≥ 85% + 可执行使用示例**
   - 核对质量分 ≥ 90 分且 `stylecheck` 达标率 ≥ 85%；
   - 确保 `README.md` 中的 Python 使用示例可直接抽取执行并通过断言。
4. **A 档（超优）：B 档 + 增量处理 + 自定义规则 + 100 万行 < 5 分钟**
   - 验证 `config/rules.yaml` 中 `custom_rules` 生效且增量重放与全量清洗结果逐字节一致；
   - 运行压测，确认 100 万行端到端耗时 `< 300s`（墙钟结果写入 `runtime/bench.json`，不污染 `output/`）。

---

## 四、`pytest` 自检与验收命令

在 `教材出版资料/下册/05-工程化项目/p21_pandas_clean` 目录下执行：

```bash
# 1. 运行端到端清洗管道并查看摘要
python run.py

# 2. 全量单元测试（34 例：核心逻辑 / 配置校验 / 入口解析 / D-C-B-A 档位取证）
python -m pytest -q

# 3. 按模块分项自检
python -m pytest tests/test_core.py -v               # 正常/边界/异常三档逻辑自检
python -m pytest tests/test_config.py -v             # 规则外置与参数校验自检
python -m pytest tests/test_workorder_tiers.py -v    # D/C/B/A 分层达标与配置翻转证伪
```
