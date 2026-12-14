# 学生实训空架指南 —— P2.2 NumPy 30 维时频域特征工厂（`p22_feature_factory`）

> 适用课程：03-Python 程序设计-项目实战 · W04 第 7 次课（工单 P2.2）
> 业务场景：雅迪基地旋转机械与轴承振动信号时频域特征提取、防泄漏标准化与特征降维。

---

## 一、实训任务背景

设备故障诊断不能直接把上千点的原始振动波形喂给传统机器学习模型，必须通过工业信号处理将其压缩为具有明确物理含义的统计与频谱指纹。
本实训要求你基于 NumPy 二维矩阵向量化运算（严禁逐样本 Python `for` 循环），对 `1000 × 1000` 振动波形矩阵（`fs=100 Hz`，基频 `f0=8 Hz`，故障特征二倍频 `16 Hz`）提取 **30 维主特征（时域 10 + 频域 15 + 统计 5）+ 5 维 A 档衍生特征**，完成数学恒等式互证（含 Parseval 能量守恒）、训练集防泄漏标准化、随机森林重要性排序与高相关特征去冗余，为下游 P6.6 故障诊断模型输出 `features.npy` 与 `labels.npy`。

---

## 二、学生需实现的模块与函数清单（对齐 `src/feat_factory/` 真实接口）

请对照 `src/feat_factory/` 补全以下核心函数，所有样本轴运算必须采用 NumPy 广播/轴向聚合（`axis=1`），确保通过 `vector_check.py` AST 静态扫描：

| 序号 | 模块路径 | 核心函数/类签名 | 实训实现要点与职责 |
|---|---|---|---|
| 1 | `src/feat_factory/core.py` | `spectrum(X, fs)` | 对去均值后的波形矩阵执行 `np.fft.rfft`，返回频率轴 `freqs` 与单边幅值谱 `amp` |
| 2 | `src/feat_factory/core.py` | `class Ctx(__init__, amp_at, band_power)` | 预计算信号均值、标准差、单边谱与功率谱上下文；提供指定频率幅值查询（如 `16 Hz`）与频带能量占比查询 |
| 3 | `src/feat_factory/core.py` | `_time_feats(c)` | 向量化提取 10 维时域特征：`mean/std/peak/ptp/rms/var/abs_mean/crest/kurtosis/clearance` |
| 4 | `src/feat_factory/core.py` | `_freq_feats(c)` | 向量化提取 15 维频域特征：主/二/三峰频率与幅值、`a16`、`a16_ratio`、`spec_energy`、`spec_centroid`、`spec_var`、`bandwidth`、`spec_flatness`、高低频能量占比 |
| 5 | `src/feat_factory/core.py` | `_stat_feats(c)` | 向量化提取 5 维统计分布特征：`skewness`、`kurtosis_excess`、`cv`、`shape_factor`、`entropy`（16 桶直方图） |
| 6 | `src/feat_factory/core.py` | `extract_primary(X, fs, ...)` & `extract_derived(F)` | 拼接 30 维主特征矩阵并校验全量有限值（无 `NaN/Inf`）；A 档派生 `d_impact/d_energy_tilt/d_severity/d_h2_rel/d_ptp_norm` 共 5 维衍生特征 |
| 7 | `src/feat_factory/core.py` | `train_test_idx(y, test_size, seed)` & `zscore_fit(X)` / `zscore_apply(X, mu, sd)` | **防数据泄漏**：先分层切分，再仅在训练集上拟合均值与标准差并应用到测试集 |
| 8 | `src/feat_factory/core.py` | `identity_devations(F, names)` & `drop_redundant(R, names, keep_idx, threshold)` | 校验 7 条物理/数学恒等式（含 Parseval `spec_energy ≈ 2·var`）；剔除 `\|r\| ≥ 0.95` 的冗余特征（按 RF 重要性优先保留） |
| 9 | `src/feat_factory/pipeline.py` | `build(cfg, out_dir, ...)` & `run(cfg, out_dir, ...)` | 编排加载→特征提取→标准化→RF 重要性评估→去冗余→落盘 `features.npy/scaler.json/feature_dict.csv` 与箱线图/相关性热图 |

---

## 三、D / C / B / A 分级验收步骤

1. **D 档（及格）：30 维主特征完整产出 + 无 NaN/Inf**
   - 运行 `python run.py`，核对 `output/features.csv`、`output/features.npy`、`output/labels.npy` 落盘，30 维主特征全量有限值。
2. **C 档（良好）：全向量化（0 处逐样本循环）+ 性能达标（< 100 ms）**
   - 通过 `vector_check.py` AST 静态闸门，确认 12 个特征函数逐样本 `for` 循环数为 `0`；
   - 查看 `../runtime/timing.json`，1000 样本特征提取耗时 `< 100 ms`。
3. **B 档（优秀）：7 条恒等式全过 + 防泄漏标准化 + `a16` 重要性排名第 1**
   - 核对 `output/scaler.json` 中 `fit_on == "train_only"` 且 `leak_guard == true`；
   - 核对 Parseval 偏差 `< 5e-3`，且随机森林重要性排行中二倍频幅值 `a16` 位列第 1。
4. **A 档（超优）：5 维衍生特征 + 相关性去冗余 + 性能 < 50 ms**
   - 核对特征矩阵扩展为 35 列，`\|r\| ≥ 0.95` 去冗余逻辑正确剔除冗余特征（保留高重要性特征）；
   - 双 `PYTHONHASHSEED` 复跑确认 `output/` 产物逐字节一致（墙钟耗时严格隔离在 `runtime/`）。

---

## 四、`pytest` 自检与验收命令

在 `教材出版资料/下册/05-工程化项目/p22_feature_factory` 目录下执行：

```bash
# 1. 运行特征工厂全流程并打印结论
python run.py

# 2. 全量单元测试（61 例 / 7 文件，应全绿）
python -m pytest -q

# 3. 关键闸门分项自检
python -m pytest tests/test_vectorization.py -v    # C 档：AST 静态检查 0 逐样本循环
python -m pytest tests/test_drop_redundant.py -v   # B/A 档：30 特征构成、7 条恒等式与去冗余
python -m pytest tests/test_tier_gates.py -v       # D/C/B/A 分层达标与墙钟隔离校验
```
