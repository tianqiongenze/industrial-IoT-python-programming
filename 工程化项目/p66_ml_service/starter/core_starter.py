# -*- coding: utf-8 -*-
"""学生实训代码骨架 — p66_ml_service（工业故障诊断建模与推理服务）。

使用方式：
  1. 严格遵守防数据泄漏纪律：标准化与交叉验证均仅在训练集 (Xtr, ytr) 内执行；
  2. 按 `# TODO` 实现候选模型构建、无泄漏交叉验证选模、F1 门禁与单条推理；
  3. 对照 `src/ml_service/core.py` 完成集成，运行 `python -m pytest -q` 验收。
"""


def build_candidates(seed):
    """构建 LR（含 StandardScaler Pipeline）、RF、GBM 三个候选分类器。

    工程要求：
      - LogisticRegression 必须封装在 Pipeline([('scaler', StandardScaler()),
        ('clf', LogisticRegression(...))]) 中，确保特征量纲统一且无泄漏。
    返回：
        dict[str, BaseEstimator]: 候选模型字典
    """
    # TODO-1: 使用固定 random_state=seed 构造 LR(Pipeline)/RF/GBM 候选字典
    raise NotImplementedError("请实现 build_candidates() 候选模型构建")


def evaluate(X, y, seed=42, test_size=0.25, cv_folds=5, min_f1=0.80):
    """五步流无泄漏评估：分层划分 → 训练集 CV → 网格调参 → 按 CV 选优 → 测试集盲测。

    严禁数据泄漏：
      1. cross_val_score 仅在 (Xtr, ytr) 上执行，禁止传入全量 (X, y)；
      2. 最优模型仅依据训练集 cv_mean 选定，禁止用测试集分数选模；
      3. 测试集 (Xte, yte) 仅在定选后执行一次最终盲测并计算 macro-F1。
    """
    # TODO-2: 实现分层切分、训练集交叉验证、按 cv_mean 选模与测试集最终评估
    raise NotImplementedError("请实现 evaluate() 无泄漏五步流评估")


def gate(macro_f1, min_f1=0.80):
    """模型上线质量门禁：macro_f1 < min_f1 时抛出 RuntimeError 拒绝注册。"""
    # TODO-3: 校验 macro_f1 >= min_f1，不达标则抛出 RuntimeError
    raise NotImplementedError("请实现 gate() 模型上线 F1 门禁")


def predict_row(model, feats, n_expected=30):
    """校验单条推理特征维度并返回故障预测类别与正类概率。

    参数：
        model: 已加载的 sklearn 估计器或 Pipeline
        feats (list[float]): 输入特征向量（长度须等于 n_expected）
        n_expected (int): 契约特征维度，默认 30
    返回：
        dict: {'label': int, 'prob': float}
    """
    # TODO-4: 校验 len(feats) == n_expected，调用 model.predict/predict_proba
    raise NotImplementedError("请实现 predict_row() 在线推理封装")
