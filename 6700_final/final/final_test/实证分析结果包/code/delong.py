# DeLong 检验：比较两条相关 ROC 曲线的 AUC 差异

from __future__ import annotations

import numpy as np
from scipy import stats


def _compute_midrank(x: np.ndarray) -> np.ndarray:
    """计算 midrank，用于 DeLong 协方差估计。"""
    sorted_idx = np.argsort(x)
    sorted_x = x[sorted_idx]
    n = len(x)
    midranks = np.zeros(n, dtype=np.float64)

    i = 0
    while i < n:
        j = i + 1
        while j < n and sorted_x[j] == sorted_x[i]:
            j += 1
        # 同分值取平均秩
        avg_rank = 0.5 * (i + j - 1) + 1
        midranks[sorted_idx[i:j]] = avg_rank
        i = j
    return midranks


def delong_roc_variance(ground_truth: np.ndarray, predictions: np.ndarray):
    """
    估计单条 ROC 的 AUC 及 DeLong 协方差结构。
    返回 auc, 正负样本相关的 V10/V01 向量。
    """
    y = np.asarray(ground_truth).astype(int)
    pred = np.asarray(predictions, dtype=np.float64)

    pos = pred[y == 1]
    neg = pred[y == 0]
    n_pos = len(pos)
    n_neg = len(neg)
    if n_pos == 0 or n_neg == 0:
        raise ValueError("正负样本均需存在，才能计算 AUC")

    # 全体预测的 midrank
    all_scores = np.concatenate([pos, neg])
    tx = _compute_midrank(all_scores)
    ty = _compute_midrank(pos)
    tz = _compute_midrank(neg)

    # AUC
    auc = (tx[:n_pos].sum() - n_pos * (n_pos + 1) / 2.0) / (n_pos * n_neg)

    # 结构分量
    v10 = (tx[:n_pos] - ty) / n_neg
    v01 = 1.0 - (tx[n_pos:] - tz) / n_pos
    return auc, v10, v01


def delong_test(y_true: np.ndarray, pred_a: np.ndarray, pred_b: np.ndarray) -> dict:
    """
    对模型 A 与模型 B 的预测概率做 DeLong 双侧检验。
    返回 auc_a, auc_b, diff, z, p_value。
    """
    y_true = np.asarray(y_true).astype(int)
    pred_a = np.asarray(pred_a, dtype=np.float64)
    pred_b = np.asarray(pred_b, dtype=np.float64)

    auc_a, v10_a, v01_a = delong_roc_variance(y_true, pred_a)
    auc_b, v10_b, v01_b = delong_roc_variance(y_true, pred_b)

    n_pos = int((y_true == 1).sum())
    n_neg = int((y_true == 0).sum())

    # 协方差矩阵估计
    sx = np.cov(np.vstack([v10_a, v10_b]))
    sy = np.cov(np.vstack([v01_a, v01_b]))
    delong_cov = sx / n_pos + sy / n_neg

    # 对比 L = [1, -1]
    l = np.array([1.0, -1.0])
    var = float(l @ delong_cov @ l)
    diff = auc_a - auc_b
    if var <= 0:
        z = 0.0
        p = 1.0
    else:
        z = diff / np.sqrt(var)
        p = float(2 * stats.norm.sf(abs(z)))

    return {
        "auc_a": float(auc_a),
        "auc_b": float(auc_b),
        "diff": float(diff),
        "z": float(z),
        "p_value": float(p),
    }
