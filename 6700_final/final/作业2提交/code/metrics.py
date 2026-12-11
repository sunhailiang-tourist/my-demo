# 多分类性能指标
# 指标定义参考: https://arxiv.org/pdf/2008.05756

import numpy as np
from sklearn.metrics import (
    accuracy_score,
    balanced_accuracy_score,
    cohen_kappa_score,
    confusion_matrix,
    f1_score,
    log_loss,
    matthews_corrcoef,
)


def weighted_balanced_accuracy(y_true, y_pred):
    """
    加权平衡准确率:
    各类召回率按该类样本占比加权后再平均。
    """
    cm = confusion_matrix(y_true, y_pred)
    support = cm.sum(axis=1).astype(np.float64)
    total = support.sum()
    if total == 0:
        return 0.0

    recalls = []
    weights = []
    for i in range(cm.shape[0]):
        if support[i] == 0:
            continue
        recalls.append(cm[i, i] / support[i])
        weights.append(support[i] / total)

    recalls = np.asarray(recalls, dtype=np.float64)
    weights = np.asarray(weights, dtype=np.float64)
    return float(np.sum(recalls * weights))


def compute_metrics(y_true, y_pred, y_proba=None, num_classes=10):
    """计算作业要求的多分类指标集合。"""
    y_true = np.asarray(y_true)
    y_pred = np.asarray(y_pred)

    result = {
        "accuracy": float(accuracy_score(y_true, y_pred)),
        "balanced_accuracy": float(balanced_accuracy_score(y_true, y_pred)),
        "weighted_balanced_accuracy": weighted_balanced_accuracy(y_true, y_pred),
        "macro_f1": float(f1_score(y_true, y_pred, average="macro")),
        "micro_f1": float(f1_score(y_true, y_pred, average="micro")),
        "mcc": float(matthews_corrcoef(y_true, y_pred)),
        "cohen_kappa": float(cohen_kappa_score(y_true, y_pred)),
    }

    # 交叉熵依赖预测概率
    if y_proba is not None:
        labels = list(range(num_classes))
        result["cross_entropy"] = float(
            log_loss(y_true, y_proba, labels=labels)
        )
    else:
        result["cross_entropy"] = None

    return result


def format_metrics(metrics):
    """把指标字典格式化成可读文本。"""
    lines = []
    name_map = {
        "accuracy": "准确率",
        "balanced_accuracy": "平衡准确率",
        "weighted_balanced_accuracy": "加权平衡准确率",
        "macro_f1": "宏 F1",
        "micro_f1": "微 F1",
        "cross_entropy": "交叉熵",
        "mcc": "马修斯相关系数",
        "cohen_kappa": "科恩卡帕系数",
    }
    for key, title in name_map.items():
        value = metrics.get(key)
        if value is None:
            lines.append(f"{title}: 未计算")
        else:
            lines.append(f"{title}: {value:.6f}")
    return "\n".join(lines)
