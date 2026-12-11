# RQ2：非线性交互效应检验（交互项逻辑回归 + SHAP）

from __future__ import annotations

import json

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import shap
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score

from config import FIGURE_DIR, RANDOM_SEED, RESULT_DIR
from data_prep import PreparedData
from rq1_performance import train_ann


def _add_age_tumor_interaction(X: np.ndarray, feature_names: list) -> tuple[np.ndarray, list]:
    """在标准化特征上追加 age * tumor_size 交互项。"""
    idx_age = feature_names.index("age")
    idx_tumor = feature_names.index("tumor_size")
    interaction = (X[:, idx_age] * X[:, idx_tumor]).reshape(-1, 1)
    X_new = np.hstack([X, interaction])
    names = feature_names + ["age_x_tumor"]
    return X_new, names


def run_interaction_lr(prepared: PreparedData) -> dict:
    """比较标准逻辑回归与加入年龄×肿瘤大小交互项后的 AUC。"""
    base = LogisticRegression(max_iter=2000, random_state=RANDOM_SEED)
    base.fit(prepared.X_train, prepared.y_train)
    base_auc = float(
        roc_auc_score(prepared.y_test, base.predict_proba(prepared.X_test)[:, 1])
    )

    Xtr_i, names = _add_age_tumor_interaction(prepared.X_train, prepared.feature_names)
    Xte_i, _ = _add_age_tumor_interaction(prepared.X_test, prepared.feature_names)
    inter = LogisticRegression(max_iter=2000, random_state=RANDOM_SEED)
    inter.fit(Xtr_i, prepared.y_train)
    inter_auc = float(roc_auc_score(prepared.y_test, inter.predict_proba(Xte_i)[:, 1]))

    coef = dict(zip(names, inter.coef_[0].tolist()))
    return {
        "标准逻辑回归AUC": base_auc,
        "含交互项逻辑回归AUC": inter_auc,
        "AUC提升": inter_auc - base_auc,
        "交互项系数_age_x_tumor": coef.get("age_x_tumor"),
    }


def run_shap_analysis(prepared: PreparedData, ann_model=None) -> dict:
    """
    对 ANN 做 SHAP 解释。
    重点看 tumor_size 依赖图，并用 age 着色观察交互。
    """
    FIGURE_DIR.mkdir(parents=True, exist_ok=True)
    RESULT_DIR.mkdir(parents=True, exist_ok=True)

    if ann_model is None:
        ann_model = train_ann(prepared)

    # 背景集不宜过大，保证速度与稳定
    rng = np.random.default_rng(RANDOM_SEED)
    bg_size = min(200, len(prepared.X_train))
    bg_idx = rng.choice(len(prepared.X_train), size=bg_size, replace=False)
    background = prepared.X_train[bg_idx]

    explain_size = min(300, len(prepared.X_test))
    exp_idx = rng.choice(len(prepared.X_test), size=explain_size, replace=False)
    X_explain = prepared.X_test[exp_idx]

    # 使用排列解释器，速度更稳，适合表格型小模型
    predict_death = lambda x: ann_model.predict_proba(x)[:, 1]
    explainer = shap.Explainer(predict_death, background)
    explanation = explainer(X_explain)
    sv = np.asarray(explanation.values)
    if sv.ndim == 3:
        sv = sv[:, :, 0]

    feature_names = prepared.feature_names
    idx_tumor = feature_names.index("tumor_size")
    idx_age = feature_names.index("age")

    tumor_shap = sv[:, idx_tumor]
    tumor_value = X_explain[:, idx_tumor]
    age_value = X_explain[:, idx_age]

    # 按年龄三分位观察肿瘤大小 SHAP 变化幅度
    q_low, q_high = np.quantile(age_value, [1 / 3, 2 / 3])
    groups = {
        "低年龄组": tumor_shap[age_value <= q_low],
        "中年龄组": tumor_shap[(age_value > q_low) & (age_value <= q_high)],
        "高年龄组": tumor_shap[age_value > q_high],
    }
    group_stats = {
        k: {
            "均值": float(np.mean(v)) if len(v) else None,
            "最小": float(np.min(v)) if len(v) else None,
            "最大": float(np.max(v)) if len(v) else None,
            "幅度": float(np.max(v) - np.min(v)) if len(v) else None,
        }
        for k, v in groups.items()
    }
    overall_span = float(np.max(tumor_shap) - np.min(tumor_shap))

    # 依赖散点：横轴肿瘤大小，颜色为年龄
    plt.figure(figsize=(6.5, 5))
    sc = plt.scatter(
        tumor_value,
        tumor_shap,
        c=age_value,
        cmap="viridis",
        alpha=0.75,
        s=28,
    )
    plt.colorbar(sc, label="年龄（标准化）")
    plt.xlabel("肿瘤大小（标准化）")
    plt.ylabel("肿瘤大小的 SHAP 值")
    plt.title("RQ2 ANN：肿瘤大小 SHAP 依赖图（颜色=年龄）")
    plt.tight_layout()
    plt.savefig(FIGURE_DIR / "RQ2_SHAP_肿瘤大小依赖_年龄着色.png", dpi=150)
    plt.close()

    # 汇总条形图
    mean_abs = np.abs(sv).mean(axis=0)
    order = np.argsort(mean_abs)[::-1]
    plt.figure(figsize=(6, 4))
    plt.barh(
        [feature_names[i] for i in order][::-1],
        mean_abs[order][::-1],
        color="#4C78A8",
    )
    plt.xlabel("平均绝对 SHAP")
    plt.title("RQ2 ANN：特征重要性（平均绝对 SHAP）")
    plt.tight_layout()
    plt.savefig(FIGURE_DIR / "RQ2_SHAP_特征重要性.png", dpi=150)
    plt.close()

    # 导出明细，便于复查
    detail = pd.DataFrame(X_explain, columns=feature_names)
    for i, name in enumerate(feature_names):
        detail[f"shap_{name}"] = sv[:, i]
    detail.to_csv(RESULT_DIR / "06_SHAP明细样本.csv", index=False, encoding="utf-8-sig")

    return {
        "肿瘤大小SHAP总幅度": overall_span,
        "肿瘤大小SHAP最小": float(np.min(tumor_shap)),
        "肿瘤大小SHAP最大": float(np.max(tumor_shap)),
        "按年龄组的肿瘤SHAP": group_stats,
        "特征平均绝对SHAP": {
            feature_names[i]: float(mean_abs[i]) for i in range(len(feature_names))
        },
    }


def run_rq2(prepared: PreparedData, ann_model=None) -> dict:
    """执行 RQ2 并保存摘要。"""
    inter = run_interaction_lr(prepared)
    shap_info = run_shap_analysis(prepared, ann_model=ann_model)

    result = {
        "交互项逻辑回归": inter,
        "SHAP分析": shap_info,
        "解读要点": [
            "若交互项带来的 AUC 提升很小，说明线性交互贡献有限",
            "若肿瘤大小 SHAP 随年龄着色未出现明显分簇或弯曲，支持弱非线性交互",
        ],
    }
    (RESULT_DIR / "07_RQ2结果摘要.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    return result
