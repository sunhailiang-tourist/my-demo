"""
算 accuracy / precision / recall
多分类时 precision、recall 用 macro 平均
"""

import numpy as np


def compute_metrics(y_true, y_pred):
    y_true = np.asarray(y_true).astype(int)
    y_pred = np.asarray(y_pred).astype(int)
    n = len(y_true)
    if n == 0:
        return 0.0, 0.0, 0.0

    accuracy = float(np.sum(y_true == y_pred)) / n

    # 按每个类别分别算，再取平均（macro）
    labels = np.unique(np.concatenate([y_true, y_pred]))
    precisions = []
    recalls = []
    for c in labels:
        tp = np.sum((y_pred == c) & (y_true == c))
        fp = np.sum((y_pred == c) & (y_true != c))
        fn = np.sum((y_pred != c) & (y_true == c))
        if tp + fp == 0:
            p = 0.0
        else:
            p = float(tp) / (tp + fp)
        if tp + fn == 0:
            r = 0.0
        else:
            r = float(tp) / (tp + fn)
        precisions.append(p)
        recalls.append(r)

    precision = float(np.mean(precisions))
    recall = float(np.mean(recalls))
    return accuracy, precision, recall


def print_metrics(prefix, y_true, y_pred):
    acc, prec, rec = compute_metrics(y_true, y_pred)
    print("%s accuracy=%.4f  precision=%.4f  recall=%.4f" % (prefix, acc, prec, rec))
    return acc, prec, rec
