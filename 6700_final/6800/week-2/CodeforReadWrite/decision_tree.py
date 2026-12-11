"""
决策树分类器，用信息增益（熵）选特征
"""

import numpy as np


class Node:
    """决策树节点"""
    def __init__(self):
        self.is_leaf = False
        self.label = None
        self.feature = None
        # 连续特征：阈值分裂，左边 <= thr，右边 > thr
        self.threshold = None
        # 离散特征：取值 -> 子节点
        self.children = {}
        # 当前节点多数类，遇到未见取值时用
        self.default_label = None


def _entropy(y):
    """计算熵"""
    if len(y) == 0:
        return 0.0
    _, counts = np.unique(y, return_counts=True)
    p = counts.astype(float) / len(y)
    p = p[p > 0]
    return float(-np.sum(p * np.log2(p)))


def _majority(y):
    """返回出现次数最多的类别"""
    values, counts = np.unique(y, return_counts=True)
    return values[np.argmax(counts)]


def _best_continuous_split(X, y, feature):
    """连续特征：找最好的阈值"""
    values = np.unique(X[:, feature])
    if len(values) <= 1:
        return None, -1.0
    parent_h = _entropy(y)
    best_gain = -1.0
    best_thr = None
    # 在相邻取值的中点上试
    sorted_vals = np.sort(values)
    for i in range(len(sorted_vals) - 1):
        thr = 0.5 * (sorted_vals[i] + sorted_vals[i + 1])
        left = y[X[:, feature] <= thr]
        right = y[X[:, feature] > thr]
        if len(left) == 0 or len(right) == 0:
            continue
        h = (len(left) * _entropy(left) + len(right) * _entropy(right)) / len(y)
        gain = parent_h - h
        if gain > best_gain:
            best_gain = gain
            best_thr = thr
    return best_thr, best_gain


def _best_discrete_split(X, y, feature):
    """离散特征：按取值多叉分裂，算信息增益"""
    values = np.unique(X[:, feature])
    if len(values) <= 1:
        return -1.0
    parent_h = _entropy(y)
    h = 0.0
    for v in values:
        yv = y[X[:, feature] == v]
        h += (len(yv) * _entropy(yv)) / len(y)
    return parent_h - h


def _build_tree(X, y, feature_type, max_depth, min_samples, depth):
    """递归建树"""
    node = Node()
    node.default_label = _majority(y)

    # 停止条件：纯节点 / 样本太少 / 到最大深度
    if len(np.unique(y)) == 1 or len(y) < min_samples or depth >= max_depth:
        node.is_leaf = True
        node.label = node.default_label
        return node

    n_features = X.shape[1]
    best_feat = None
    best_gain = -1.0
    best_thr = None

    # 遍历所有特征，选信息增益最大的
    for j in range(n_features):
        if feature_type == 'continuous':
            thr, gain = _best_continuous_split(X, y, j)
        else:
            thr = None
            gain = _best_discrete_split(X, y, j)
        if gain > best_gain:
            best_gain = gain
            best_feat = j
            best_thr = thr

    # 没有有用的分裂就直接当叶子
    if best_feat is None or best_gain <= 1e-12:
        node.is_leaf = True
        node.label = node.default_label
        return node

    node.feature = best_feat
    node.threshold = best_thr

    if feature_type == 'continuous':
        left_mask = X[:, best_feat] <= best_thr
        right_mask = ~left_mask
        if np.sum(left_mask) == 0 or np.sum(right_mask) == 0:
            node.is_leaf = True
            node.label = node.default_label
            return node
        node.children['left'] = _build_tree(
            X[left_mask], y[left_mask], feature_type, max_depth, min_samples, depth + 1)
        node.children['right'] = _build_tree(
            X[right_mask], y[right_mask], feature_type, max_depth, min_samples, depth + 1)
    else:
        values = np.unique(X[:, best_feat])
        for v in values:
            mask = X[:, best_feat] == v
            node.children[v] = _build_tree(
                X[mask], y[mask], feature_type, max_depth, min_samples, depth + 1)

    return node


def _predict_one(node, x, feature_type):
    """单条样本从根走到叶子"""
    while not node.is_leaf:
        if feature_type == 'continuous':
            if x[node.feature] <= node.threshold:
                node = node.children['left']
            else:
                node = node.children['right']
        else:
            v = x[node.feature]
            if v in node.children:
                node = node.children[v]
            else:
                # 测试时出现训练没见过的取值，用当前节点多数类
                return node.default_label
    return node.label


def train_decision_tree(params, training_data):
    X = training_data[:, 1:]
    y = training_data[:, 0].astype(int)
    feature_type = params.get('feature_type', 'discrete')
    max_depth = params.get('max_depth', 10)
    min_samples = params.get('min_samples', 2)

    root = _build_tree(X, y, feature_type, max_depth, min_samples, 0)
    params['root'] = root
    params['feature_type'] = feature_type


def predict_decision_tree(params, data):
    x = np.asarray(data).reshape(-1)
    feats = x[1:]
    return _predict_one(params['root'], feats, params['feature_type'])
