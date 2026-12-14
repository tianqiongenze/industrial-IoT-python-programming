# capstone_yd_i40_platform —— 雅迪基地工业4.0实训平台（下册终章·分析智能层）

与上册 `capstone_yd_datacore`（感知/边缘层）拼装为**完整工业4.0平台**：
接入（质量门禁）→ 特征（NumPy 向量化）→ 智能诊断（随机森林+模型注册+预测留痕+阈值兜底降级）→ FastAPI 服务 → Streamlit 驾驶舱。

## 一键运行

```bash
# 0) 先跑上册数据底座：../../上册/05-工程化项目/capstone_yd_datacore/run.py
pip install -r requirements.txt
python run.py                 # 接入→训练注册→样例预测
python run.py --serve         # API：/health /kpis /features /predict /model
streamlit run dashboard.py    # 驾驶舱
python -m pytest tests -q --basetemp=/tmp/pt_cap2
```

## 与上册的拼装关系（工业4.0 分层）

| 层 | 归属 | 组件 |
|---|---|---|
| 感知/边缘层 | 上册 capstone_yd_datacore | 虚拟PLC→JSONL→SQLite→告警→日报→API |
| 接入/治理层 | 本项目 ingest | 抽数+质量门禁（越界进隔离，不入主表） |
| 平台/分析层 | 本项目 features/kpis | 滑窗特征、KPI 聚合 |
| 智能/应用层 | 本项目 train/predict/dashboard | RF+模型注册+预测留痕+降级+驾驶舱 |

## 模型治理（AI 工程化口径）

- 模型注册：`models/registry.json` 记录版本/F1/sha16/训练时间/特征口径；
- 预测留痕：`data/predictions.jsonl`（时间戳+窗口+预测+模式+版本）；
- 降级兜底：模型缺失/加载失败 → 阈值规则（config: model.fallback_stop）；
- 口径对齐：上线预处理=训练口径（8 点滑窗）。

## 文档链（GB/T 映射）

需求与口径 ./docs/需求与口径.md（GB/T 9385）｜测试 ./tests/（GB/T 15532）｜本 README（GB/T 8567）｜AI 生命周期参照 ISO/IEC 5338、AI 管理体系参照 ISO/IEC 42001（教学映射）。
