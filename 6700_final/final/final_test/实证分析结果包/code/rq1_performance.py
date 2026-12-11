# RQ1：逻辑回归与 ANN 的预测性能对比

from __future__ import annotations

import json
from pathlib import Path

import joblib
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    brier_score_loss,
    f1_score,
    roc_auc_score,
    roc_curve,
    recall_score,
    confusion_matrix,
)
from sklearn.model_selection import GridSearchCV
from sklearn.neural_network import MLPClassifier

from config import FIGURE_DIR, N_SPLITS, RANDOM_SEED, RESULT_DIR
from data_prep import PreparedData
from delong import delong_test


def _binary_metrics(y_true, y_prob, threshold=0.5) -> dict:
    """计算分类与校准相关指标。"""
    y_pred = (y_prob >= threshold).astype(int)
    tn, fp, fn, tp = confusion_matrix(y_true, y_pred).ravel()
    specificity = tn / (tn + fp) if (tn + fp) else 0.0
    return {
        "auc": float(roc_auc_score(y_true, y_prob)),
        "accuracy": float(accuracy_score(y_true, y_pred)),
        "sensitivity": float(recall_score(y_true, y_pred)),
        "specificity": float(specificity),
        "f1": float(f1_score(y_true, y_pred)),
        "brier": float(brier_score_loss(y_true, y_prob)),
    }


def train_logistic(prepared: PreparedData) -> LogisticRegression:
    """训练逻辑回归基准模型。"""
    model = LogisticRegression(
        solver="lbfgs",
        max_iter=2000,
        random_state=RANDOM_SEED,
    )
    model.fit(prepared.X_train, prepared.y_train)
    return model


def train_ann(prepared: PreparedData) -> MLPClassifier:
    """
    网格搜索确定 ANN 结构。
    候选隐藏层偏小，便于与“线性为主”的假设对照。
    """
    base = MLPClassifier(
        activation="relu",
        solver="adam",
        max_iter=2000,
        random_state=RANDOM_SEED,
        early_stopping=True,
        validation_fraction=0.15,
        n_iter_no_change=20,
    )
    param_grid = {
        "hidden_layer_sizes": [(5,), (8,), (10,), (5, 5), (16,)],
        "alpha": [1e-4, 1e-3, 1e-2],
        "learning_rate_init": [1e-3, 5e-4],
    }
    search = GridSearchCV(
        base,
        param_grid=param_grid,
        scoring="roc_auc",
        cv=N_SPLITS,
        n_jobs=-1,
        refit=True,
    )
    search.fit(prepared.X_train, prepared.y_train)
    best = search.best_estimator_
    # 记录搜索摘要
    RESULT_DIR.mkdir(parents=True, exist_ok=True)
    summary = {
        "最佳参数": {k: str(v) for k, v in search.best_params_.items()},
        "交叉验证最佳AUC": float(search.best_score_),
    }
    (RESULT_DIR / "02_ANN网格搜索摘要.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    return best


def count_ann_params(model: MLPClassifier) -> int:
    """统计 MLP 可训练参数量。"""
    total = 0
    for coef in model.coefs_:
        total += int(np.prod(coef.shape))
    for intercept in model.intercepts_:
        total += int(np.prod(intercept.shape))
    return total


def run_rq1(prepared: PreparedData) -> dict:
    """执行 RQ1 全流程并落盘。"""
    RESULT_DIR.mkdir(parents=True, exist_ok=True)
    FIGURE_DIR.mkdir(parents=True, exist_ok=True)

    lr = train_logistic(prepared)
    ann = train_ann(prepared)

    lr_prob = lr.predict_proba(prepared.X_test)[:, 1]
    ann_prob = ann.predict_proba(prepared.X_test)[:, 1]

    lr_metrics = _binary_metrics(prepared.y_test, lr_prob)
    ann_metrics = _binary_metrics(prepared.y_test, ann_prob)
    delong = delong_test(prepared.y_test, lr_prob, ann_prob)

    # 逻辑回归系数与 OR（标准化空间）
    coef_table = pd.DataFrame(
        {
            "特征": prepared.feature_names,
            "系数": lr.coef_[0],
            "比值比OR": np.exp(lr.coef_[0]),
        }
    )
    coef_table.to_csv(RESULT_DIR / "03_逻辑回归系数.csv", index=False, encoding="utf-8-sig")

    # 指标总表
    metric_table = pd.DataFrame(
        [
            {"模型": "逻辑回归", **lr_metrics},
            {"模型": "ANN", **ann_metrics},
        ]
    )
    metric_table.to_csv(RESULT_DIR / "04_RQ1性能指标.csv", index=False, encoding="utf-8-sig")

    # ROC 图
    fpr_lr, tpr_lr, _ = roc_curve(prepared.y_test, lr_prob)
    fpr_ann, tpr_ann, _ = roc_curve(prepared.y_test, ann_prob)
    plt.figure(figsize=(6, 5))
    plt.plot(fpr_lr, tpr_lr, label=f"逻辑回归 AUC={lr_metrics['auc']:.4f}")
    plt.plot(fpr_ann, tpr_ann, label=f"ANN AUC={ann_metrics['auc']:.4f}")
    plt.plot([0, 1], [0, 1], "--", color="gray", linewidth=1)
    plt.xlabel("假阳性率")
    plt.ylabel("真阳性率")
    plt.title("RQ1 测试集 ROC 对比")
    plt.legend(loc="lower right")
    plt.tight_layout()
    plt.savefig(FIGURE_DIR / "RQ1_ROC对比.png", dpi=150)
    plt.close()

    # 保存模型
    joblib.dump(lr, RESULT_DIR / "model_logistic.joblib")
    joblib.dump(ann, RESULT_DIR / "model_ann.joblib")

    lr_params = int(len(prepared.feature_names) + 1)  # 含截距
    ann_params = count_ann_params(ann)

    result = {
        "逻辑回归指标": lr_metrics,
        "ANN指标": ann_metrics,
        "DeLong检验": {
            "AUC_逻辑回归": delong["auc_a"],
            "AUC_ANN": delong["auc_b"],
            "差值_LR减ANN": delong["diff"],
            "z值": delong["z"],
            "p值": delong["p_value"],
            "是否显著_alpha0.05": bool(delong["p_value"] < 0.05),
        },
        "ANN结构": {
            "hidden_layer_sizes": list(ann.hidden_layer_sizes)
            if isinstance(ann.hidden_layer_sizes, tuple)
            else ann.hidden_layer_sizes,
            "alpha": float(ann.alpha),
            "learning_rate_init": float(ann.learning_rate_init),
            "参数量": ann_params,
        },
        "逻辑回归参数量": lr_params,
        "参数量倍数_ANN相对LR": round(ann_params / lr_params, 2) if lr_params else None,
    }

    (RESULT_DIR / "05_RQ1结果摘要.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    # 预测概率缓存，供 RQ2 使用
    np.savez(
        RESULT_DIR / "cache_test_predictions.npz",
        y_test=prepared.y_test,
        lr_prob=lr_prob,
        ann_prob=ann_prob,
        X_test=prepared.X_test,
        feature_names=np.array(prepared.feature_names),
    )
    return result
