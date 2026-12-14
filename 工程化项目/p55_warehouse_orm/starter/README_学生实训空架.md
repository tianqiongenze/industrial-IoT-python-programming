# 学生实训空架指南 —— P5.5 SQLAlchemy 2.x 产线四表数仓与 ORM（`p55_warehouse_orm`）

> 适用课程：03-Python 程序设计-项目实战 · W07 第 13 次课（工单 P5）
> 业务场景：雅迪基地工业时序数据仓库建模、批量事务入库、索引与 N+1 查询优化及 P3 看板闭环交接。

---

## 一、实训任务背景

前序 P4 多源采集器持续产生高频设备测点数据，若仅以散落 CSV 文件存放，难以支撑多设备关联溯源、告警闭环管理与历史时段秒级检索。
本实训要求你使用 **SQLAlchemy 2.x 声明式 ORM** 设计并实现 `devices`、`points`、`records`、`alarms` 四张关系表，强制开启 SQLite 外键约束防止孤儿记录，完成 P4 缓冲数据分批事务入库、联合索引 `idx_dev_ts(point_id, ts)` 执行计划对比、`joinedload` 规避 N+1 查询，并将四表 JOIN 聚合结果导出为 `output/p3_dashboard_handoff.csv` 直接喂给 P3 驾驶舱形成业务闭环。

---

## 二、学生需实现的模块与函数清单（对齐 `src/warehouse_orm/` 真实接口）

| 序号 | 模块路径 | 核心类/函数签名 | 实训实现要点与职责 |
|---|---|---|---|
| 1 | `src/warehouse_orm/models.py` | `Device` / `SensorPoint` / `Record` / `AlarmEvent` | **四表声明式建模**：配置主键、外键、列 `comment`、`relationship(..., back_populates=..., cascade="all, delete-orphan")`；在 `Record.__table_args__` 声明联合索引 `Index("idx_dev_ts", "point_id", "ts")` |
| 2 | `src/warehouse_orm/core.py` | `make_engine(db_url, echo)` & `init_db(engine, fresh)` | 创建 SQLAlchemy 引擎并通过事件监听强制执行 `PRAGMA foreign_keys=ON`；初始化 4 张业务表 |
| 3 | `src/warehouse_orm/core.py` | `seed_demo(...)` & `import_buffer(engine, buffer_path, batch_size, ...)` | **批量事务入库**：按 `batch_size=100` 使用 `bulk_save_objects` 分批提交，分别写入 500 条种子数据与 P4 `buffer.db` 缓冲数据（缺失时降级确定性替代源） |
| 4 | `src/warehouse_orm/core.py` | `avg_vib_per_device(session)` / `alarm_top_devices(session, topk)` / `records_per_hour(session)` | 实现 3 条核心产线统计查询，并实现 `hourly_growth_orm` 与 `hourly_growth_raw` 窗口环比互证 |
| 5 | `src/warehouse_orm/core.py` | `data_dictionary(engine)` & `traceability_check(engine, sample)` | 自动反射校验 4 表 18 列注释覆盖率 100%；执行 `alarms → devices → points → records` 四表溯源查询（0 孤儿行） |
| 6 | `src/warehouse_orm/core.py` | `index_bench(engine, rows, reps, ...)` & `n_plus_one_demo(engine, loader)` | **B 档性能优化取证**：在 20,000 行副本表实测建索引前后 `EXPLAIN QUERY PLAN`（`SCAN → SEARCH USING COVERING INDEX`）；用 `before_cursor_execute` 事件统计 `lazy` vs `joinedload` 的 SELECT 条数 |
| 7 | `src/warehouse_orm/core.py` | `device_hourly_summary(session)` & `device_hourly_manual(engine)` | **A 档复杂查询**：四表 JOIN 按 `设备 × 小时` 聚合，并与 Python 逐行手算结果互证误差 `< 1e-6` |
| 8 | `src/warehouse_orm/core.py` | `export_p3_handoff(engine, path)` & `validate_p3_handoff(engine, path)` | 导出 `output/p3_dashboard_handoff.csv`（`ts/device_id/line/temp/vib/status`），校验 0 缺列、0 时间解析失败、0 未知设备 |

---

## 三、D / C / B / A 分级验收步骤

1. **D 档（及格）：4 表建表成功 + ORM 入库一致 + ≥ 2 条统计查询可用**
   - 运行 `python run.py`，核对 `devices/points/records/alarms` 4 表齐全，入库总行数 `== 种子 + 缓冲`，3 条统计查询均有真实行返回。
2. **C 档（良好）：数据字典 100% 完整 + 分批事务提交 + 四表溯源无孤儿**
   - 核对 18/18 列均有成文注释；种子与缓冲批量提交次数均 `≥ 2`（每批 `≤ 100`）；告警四表溯源命中率 100%、外键拒绝孤儿记录。
3. **B 档（优秀）：索引优化 EXPLAIN 证据 + N+1 规避证据**
   - 运行 `python run.py --index-bench`，确认 `EXPLAIN` 计划由 `SCAN` 转为 `SEARCH ... USING COVERING INDEX`（耗时写入 `runtime/bench.json`）；
   - 核对 `joinedload` 查询 SQL 条数显著低于 `lazy`（如 `1 < 4`）。
4. **A 档（超优）：四表 JOIN 聚合互证 + P3 驾驶舱闭环导入**
   - 核对 `设备 × 小时` 聚合桶与手算一致；
   - 执行闭环命令让 P33 直接读取 P55 交接文件生成仪表盘报告。

---

## 四、`pytest` 自检与验收命令

在 `教材出版资料/下册/05-工程化项目/p55_warehouse_orm` 目录下执行：

```bash
# 1. 运行建库、入库、查询、溯源、聚合与交接导出全流程
python run.py

# 2. 单独执行统计查询或重新实测索引基准
python run.py --query all
python run.py --index-bench

# 3. 全量单元测试（57 项，应全绿）
python -m pytest -q

# 4. 分项自检模型/外键、批量/索引基准、查询/交接与四档闸门
python -m pytest tests/test_models.py tests/test_bulk_and_bench.py -v
python -m pytest tests/test_queries.py tests/test_tier_gates.py -v

# 5. A 档跨项目闭环演示：P3 驾驶舱直接读取 P5 数仓交接 CSV
cd ../p33_kpi_cockpit && python run.py --source csv --csv ../p55_warehouse_orm/output/p3_dashboard_handoff.csv
```
