"""
多分类逻辑回归（softmax）+ 梯度下降
"""

import numpy as np


def _softmax(z):
    # 减最大值，数值更稳定
    z = z - np.max(z, axis=1, keepdims=True)
    exp_z = np.exp(z)
    return exp_z / np.sum(exp_z, axis=1, keepdims=True)


def _one_hot(y, classes):
    # 把标签转成 one-hot
    mapping = {c: i for i, c in enumerate(classes)}
    Y = np.zeros((len(y), len(classes)))
    for i, label in enumerate(y):
        Y[i, mapping[int(label)]] = 1.0
    return Y


def train_logistic_regression(params, training_data):
    X_raw = training_data[:, 1:].astype(float)
    y = training_data[:, 0].astype(int)

    # 特征标准化，方便梯度下降收敛
    mean = np.mean(X_raw, axis=0)
    std = np.std(X_raw, axis=0)
    std[std == 0] = 1.0
    X = (X_raw - mean) / std
    # 加上偏置项
    X = np.hstack([np.ones((X.shape[0], 1)), X])

    classes = np.unique(y)
    Y = _one_hot(y, classes)
    n, d = X.shape
    k = len(classes)

    lr = params.get('learning_rate', 0.1)
    epochs = params.get('epochs', 500)

    # W 的形状：特征数 x 类别数
    W = np.zeros((d, k))
    for _ in range(epochs):
        probs = _softmax(np.dot(X, W))
        grad = np.dot(X.T, (probs - Y)) / n
        W = W - lr * grad

    params['W'] = W
    params['mean'] = mean
    params['std'] = std
    params['classes'] = classes


def predict_logistic_regression(params, data):
    x = np.asarray(data).reshape(-1).astype(float)
    feats = x[1:]
    # 用训练时的均值方差做同样的标准化
    feats = (feats - params['mean']) / params['std']
    feats = np.hstack([[1.0], feats])
    scores = np.dot(feats, params['W'])
    idx = int(np.argmax(scores))
    return params['classes'][idx]
