"""
朴素贝叶斯分类器
- 离散特征：类别条件概率 + Laplace 平滑
- 连续特征：高斯朴素贝叶斯
"""

import numpy as np


def train_naive_bayes(params, training_data):
    X = training_data[:, 1:]
    y = training_data[:, 0].astype(int)
    feature_type = params.get('feature_type', 'discrete')
    classes = np.unique(y)
    n = len(y)

    # 先验 P(y)
    class_prior = {}
    for c in classes:
        class_prior[c] = float(np.sum(y == c)) / n

    params['classes'] = classes
    params['class_prior'] = class_prior
    params['feature_type'] = feature_type

    if feature_type == 'continuous':
        # 连续特征：估计每一类的均值和方差
        means = {}
        vars_ = {}
        for c in classes:
            Xc = X[y == c]
            means[c] = np.mean(Xc, axis=0)
            # 防止方差为 0
            vars_[c] = np.var(Xc, axis=0) + 1e-6
        params['means'] = means
        params['vars'] = vars_
    else:
        # 离散特征：存 P(x_j = v | y = c)
        cond_prob = {}
        for c in classes:
            Xc = X[y == c]
            nc = len(Xc)
            cond_prob[c] = []
            for j in range(X.shape[1]):
                values = np.unique(X[:, j])
                counts = {}
                for v in values:
                    counts[v] = np.sum(Xc[:, j] == v)
                # Laplace 平滑：(count+1) / (n_c + |V|)
                probs = {}
                for v in values:
                    probs[v] = float(counts[v] + 1) / (nc + len(values))
                cond_prob[c].append(probs)
        params['cond_prob'] = cond_prob


def predict_naive_bayes(params, data):
    x = np.asarray(data).reshape(-1)
    # 第一列是标签，预测时不用
    feats = x[1:]
    classes = params['classes']
    best_c = None
    best_score = None

    for c in classes:
        # 用 log 防止概率连乘下溢
        score = np.log(params['class_prior'][c] + 1e-12)
        if params['feature_type'] == 'continuous':
            mean = params['means'][c]
            var = params['vars'][c]
            # 高斯分布的对数似然
            score += -0.5 * np.sum(np.log(2 * np.pi * var) + ((feats - mean) ** 2) / var)
        else:
            for j, v in enumerate(feats):
                probs = params['cond_prob'][c][j]
                # 没见过的取值给个很小的概率
                p = probs.get(v, 1e-6)
                score += np.log(p)

        if best_score is None or score > best_score:
            best_score = score
            best_c = c
    return best_c
