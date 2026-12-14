# -*- coding: utf-8 -*-
"""学生实训代码骨架 — p33_kpi_cockpit（工业 KPI 驾驶舱与 ISO 22400 OEE）。

使用方式：
  1. 按 `# TODO` 依次实现 ISO 22400 三要素 OEE、时间/设备筛选与 KPI 汇总；
  2. 对照 `src/kpi_cockpit/core.py` 完成集成；
  3. 运行 `python -m pytest -q` 与 `python run.py` 验收 268 项用例。
"""


def compute_oee_iso22400(availability, performance, quality):
    """按 ISO 22400 标准计算设备综合效率 OEE（百分比，保留 2 位小数）。

    公式：
        OEE = Availability × Performance × Quality × 100
    约束：
        三个要素均需处于 [0.0, 1.0] 闭区间，越界时抛出 ValueError。
    """
    # TODO-1: 校验三要素范围 [0, 1]，计算乘积并转换为百分比
    raise NotImplementedError("请实现 compute_oee_iso22400() 三要素 OEE 计算")


def filter_records(records, start=None, end=None, devices=None, date=None):
    """按时间区间、设备列表与单日条件筛选车间生产记录。

    参数：
        records (list[dict]): 原始生产/遥测记录列表
        start (str | None): 起始时间/日期
        end (str | None): 结束时间/日期
        devices (list[str] | None): 目标设备编号集合
        date (str | None): 指定单日过滤
    返回：
        list[dict]: 满足全部条件的记录子集
    """
    # TODO-2: 按 start/end/devices/date 组合条件过滤 records
    raise NotImplementedError("请实现 filter_records() 多维筛选逻辑")


def avg_yield_pct(records):
    """计算全量或筛选后产线的加权平均一次合格率（%）。

    口径：
        sum(good) / sum(output) * 100；总产出为 0 时安全返回 0.0（防除零）。
    """
    # TODO-3: 聚合 good 与 output 并做防除零处理
    raise NotImplementedError("请实现 avg_yield_pct() 加权合格率计算")


def compute_kpis(records, rules, lines=None, prev=None):
    """汇总产量、合格率、告警数、在线率与产线 OEE 等全套驾驶舱 KPI 指标。

    返回：
        list[dict]: 每项 KPI 含 name / value / unit / tone / delta
    """
    # TODO-4: 调用各单项指标函数并对照 rules 判定红黄绿灯状态 tone
    raise NotImplementedError("请实现 compute_kpis() 驾驶舱 KPI 汇总")
