# 学生实训空架指南 —— P6.6 机器学习故障诊断与边缘推理服务（`p66_ml_service`）

> 适用课程：03-Python 程序设计-项目实战 · W08 第 15 次课（工单 P6）
> 业务场景：雅迪基地轴承磨损故障分类模型训练、质量门禁、边缘 HTTP 推理服务与 P5 数仓诊断回写。

---

## 一、实训任务背景

将 P2.2 产出的 30 维振动特征与 P5.5 产线数仓串联起来，构建完整的工业 AI 闭环：
1. 在 P2.2 真实 `features.npy` / `labels.npy` 上对比 LR、RF、GBM 与网格调参后的 RF-tuned 模型，设置 **`macro-F1 ≥ 0.80` 硬门禁**（不达标严禁落盘）；
2. 导出带环境版本指纹与 30 维特征契约清单（`manifest.json`）的模型工件 `model_v1.joblib`；
3. 基于标准库 `ThreadingHTTPServer` 实现带线程锁与真推理健康检查的 `GET /health`、`POST /predict` 推理服务，并通过 8 类异常探针与真实 HTTP 压测；
4. 实现与 P5 数仓的联动回写（复制库副本→滑窗抽 30 维特征→预测→回写 `diagnosis/diagnosis_proba`）。

---

## 二、学生需实现的模块与函数清单（对齐 `src/ml_service/` 真实接口）

| 序号 | 模块路径 | 核心函数签名 | 实训实现要点与职责 |
|---|---|---|---|
| 1 | `src/ml_service/data.py` | `validate_feature_names(names)` & `load_dataset(features_path, labels_path, ...)` | 锁定 30 维 `FEATURE_NAMES` 列序契约（禁重复、禁缺维）；优先加载 P2.2 真实产物，缺失时降级合成源并明确标注 `source_note` |
| 2 | `src/ml_service/core.py` | `build_candidates(seed)` & `evaluate(X, y, ...)` & `top_features(model, feature_names, k)` | 构建 LR/RF/GBM 候选模型 + `GridSearchCV` 调参；输出 CV F1、混淆矩阵、Top-k 可解释性特征（LR 用 `\|coef_\|`，树用 `feature_importances_`，并列按 `zlib.crc32` 稳定破序），训练耗时写入 `timing_out`（不入 `output/`） |
| 3 | `src/ml_service/core.py` | `gate(macro_f1, min_f1)` & `save_model(model, path, manifest)` & `predict_row(model, feats, n_expected)` | **硬门禁阻断**：`macro_f1 < 0.80` 直接抛 `RuntimeError` 阻止模型保存；保存 `model_v1.joblib` 及配套 `manifest.json` |
| 4 | `src/ml_service/service.py` | `create_server(model, model_name, n_features, host, port, ...)` | 实现 `GET /health`（零向量真推理探针，失败返 503）与 `POST /predict`（严格校验 JSON/30 维/有限数，错参返 400、未知路径返 404） |
| 5 | `src/ml_service/service.py` | `bench(model, n_features, n_requests, warmup, ...)` & `error_selftest(...)` | 执行真实 HTTP 预热与百次压测（输出 `p50/p95/p99/QPS` 与双端请求对账）；实打 8 类错误探针（`ERROR_PROBES`） |
| 6 | `src/ml_service/bridge.py` | `resolve_p5_db(...)` & `features_from_window(values, fs)` & `run_link(...)` | **B 档数仓联动**：复制 P5 `warehouse.db` 至 `output/warehouse_diagnosis.db`，取每设备最新 32 点振动抽 30 维特征并 `UPDATE` 回写 `diagnosis` 与 `diagnosis_proba` |
| 7 | `src/ml_service/onnx_export.py` | `export_and_compare(model, out_path, sample_x)` | **A 档边缘路线**：真实探测 `skl2onnx/onnxruntime`，已安装则导出并比对输出一致性，未安装则如实报告不伪造 |

---

## 三、D / C / B / A 分级验收步骤

1. **D 档（及格）：流程跑通 + 教师包/本地模型推理 ≥ 10 样本 + `/health` 200**
   - 运行 `python run.py`，确认预测序列、模型工件与报告生成；启动 `--serve` 验证 `GET /health` 返回 `200`。
2. **C 档（良好）：`macro-F1 ≥ 0.80` 门禁通过 + 延迟记录完整**
   - 核对 `output/model_v1.joblib` 与 `manifest.json` 落盘，压测有效计时记录 `≥ 50` 条且客户端/服务端计数一致。
3. **B 档（优秀）：多模型对比 + 调参留痕 + P5 库回写 + 8 类 400/404 异常探针全过**
   - 核对 `output/warehouse_diagnosis.db` 中 `records` 表可 `SELECT` 出非空 `diagnosis`；
   - 确认 8 类 HTTP 异常探针（非 JSON、缺键、错维、NaN、未知路由等）全部返回预期状态码。
4. **A 档（超优）：三维评价（F1 + 训练耗时 + 可解释性 Top-3）+ ONNX 探测 + 墙钟隔离**
   - 核对 `output/report.txt` 含 LR/RF/GBM 可解释性 Top-3；训练耗时仅落 `runtime/train_timing.json`（`output/result.json` 无 `*_ms` 训练键）；
   - 使用 `--no-bench` 验证 `output/` 产物逐字节可复现。

---

## 四、`pytest` 自检与验收命令

在 `教材出版资料/下册/05-工程化项目/p66_ml_service` 目录下执行：

```bash
# 1. 运行训练、门禁、P5 联动、压测与报告全流程
python run.py

# 2. 确定性复现验收（复用压测缓存，output/ 字节不变）
python run.py --no-bench

# 3. 启动本地 HTTP 推理服务（默认 127.0.0.1:8899）
python run.py --serve

# 4. 全量单元测试（56 项，含 live HTTP 与 8 类错误探针实打）
python -m pytest -q

# 5. 分项自检核心门禁、HTTP 服务、P5 联动/ONNX 与三维评价
python -m pytest tests/test_core.py tests/test_service.py -v
python -m pytest tests/test_bridge_onnx.py tests/test_explain_timing.py tests/test_tier_gates.py -v
```
