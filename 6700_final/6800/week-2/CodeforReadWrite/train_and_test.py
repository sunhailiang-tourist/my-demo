import numpy as np
import sys
import load_data
from classifier import Classifier

"""
主程序：
1) 初始化分类器和参数
2) 读训练 / 测试数据
3) 训练
4) 测试并输出指标
"""


def run_one(name, train, test, clf_type, **kwargs):
    """跑一个数据集 + 一个模型"""
    print("=" * 60)
    print("%s | %s" % (name, clf_type))
    print("=" * 60)
    clf = Classifier(clf_type, **kwargs)
    clf.train(train)
    acc, prec, rec = clf.test(test)
    return {
        'dataset': name,
        'model': clf_type,
        'accuracy': acc,
        'precision': prec,
        'recall': rec,
    }


def main():
    # Iris / Congress 默认按 0.7 划分
    ratio = 0.7
    if len(sys.argv) > 1:
        ratio = float(sys.argv[1])

    results = []

    # ---------- Iris（连续特征）----------
    iris_train, iris_test = load_data.load_iris(ratio)
    results.append(run_one('Iris', iris_train, iris_test, 'naive_bayes',
                           feature_type='continuous'))
    results.append(run_one('Iris', iris_train, iris_test, 'logistic_regression',
                           learning_rate=0.2, epochs=800))
    results.append(run_one('Iris', iris_train, iris_test, 'decision_tree',
                           feature_type='continuous', max_depth=6, min_samples=2))

    # ---------- 国会投票（离散特征，? 编码为 2）----------
    cong_train, cong_test = load_data.load_congress_data(ratio)
    results.append(run_one('Congress', cong_train, cong_test, 'naive_bayes',
                           feature_type='discrete'))
    results.append(run_one('Congress', cong_train, cong_test, 'logistic_regression',
                           learning_rate=0.2, epochs=600))
    results.append(run_one('Congress', cong_train, cong_test, 'decision_tree',
                           feature_type='discrete', max_depth=8, min_samples=2))

    # ---------- MONKS 1/2/3（用官方 train/test）----------
    for k in [1, 2, 3]:
        m_train, m_test = load_data.load_monks(k)
        name = 'MONKS-%d' % k
        results.append(run_one(name, m_train, m_test, 'naive_bayes',
                               feature_type='discrete'))
        results.append(run_one(name, m_train, m_test, 'logistic_regression',
                               learning_rate=0.15, epochs=800))
        # monks-2 更难，树稍微深一点
        depth = 10 if k == 2 else 8
        results.append(run_one(name, m_train, m_test, 'decision_tree',
                               feature_type='discrete', max_depth=depth, min_samples=2))

    # 把结果写到文件，方便写报告
    out = open('results_summary.txt', 'w')
    out.write('dataset\tmodel\taccuracy\tprecision\trecall\n')
    print('\n' + '=' * 60)
    print('SUMMARY')
    print('=' * 60)
    for r in results:
        line = '%s\t%s\t%.4f\t%.4f\t%.4f' % (
            r['dataset'], r['model'], r['accuracy'], r['precision'], r['recall'])
        print(line)
        out.write(line + '\n')
    out.close()
    print('\nSaved results_summary.txt')


if __name__ == '__main__':
    main()
