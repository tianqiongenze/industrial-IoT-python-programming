# -*- coding: utf-8 -*-
"""学生实训代码骨架 — p21_pandas_clean（工业传感器数据清洗流水线）。

使用方式：
  1. 本项目内置 `data/p21_raw.csv`（1,206 行），开箱即跑；
  2. 按 `# TODO` 依次实现类型转换、缺失值插补、异常检测与主键去重；
  3. 对照 `src/clean_pipeline/core.py` 集成并运行 `python -m pytest -q` 验收。
"""


def convert_types(df, cfg):
    """步骤 1：强制数值列类型转换与多格式时间戳统一解析。

    业务口径：
      - 温度/压力/振动等数值列用 `pd.to_numeric(..., errors='coerce')` 转 float；
      - 时间戳列兼容 ISO 8601 与斜杠格式，统一解析为标准 datetime。
    返回：
        tuple[pd.DataFrame, dict]: (转换后的 DataFrame, 审计记录字典)
    """
    # TODO-1: 实现数值列强转与时间戳标准化，并记录转换前后行数审计
    raise NotImplementedError("请实现 convert_types() 类型与时间标准化")


def handle_missing(df, cfg):
    """步骤 2：按工业传感器物理特性执行缺失值填充或丢弃策略。

    业务口径：
      - 关键标识列（device_id / timestamp）缺失直接剔除；
      - 连续物理量按设备分组线性插值或中位数回填（策略外置 cfg）。
    返回：
        tuple[pd.DataFrame, dict]: (处理后的 DataFrame, 审计记录字典)
    """
    # TODO-2: 按设备分组处理缺失值并输出缺失处理审计
    raise NotImplementedError("请实现 handle_missing() 缺失值治理逻辑")


def detect_anomalies(df, cfg):
    """步骤 3：结合 IQR/3-Sigma 与工艺物理上下限识别异常值并隔离。

    返回：
        tuple[pd.DataFrame, pd.DataFrame, dict]:
            (正常数据集, 隔离异常集, 审计记录字典)
    """
    # TODO-3: 检测越界与统计离群点，将异常行分离至隔离集
    raise NotImplementedError("请实现 detect_anomalies() 异常检测与隔离")


def dedupe(df, cfg):
    """步骤 4：按 (device_id, timestamp) 复合主键去重，保留最新有效采样。

    返回：
        tuple[pd.DataFrame, dict]: (去重后的 DataFrame, 审计记录字典)
    """
    # TODO-4: 使用 drop_duplicates(subset=..., keep='last') 完成主键去重
    raise NotImplementedError("请实现 dedupe() 复合主键去重逻辑")
