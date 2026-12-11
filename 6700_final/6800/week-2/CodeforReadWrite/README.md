# 作业1 编程部分说明

## 怎么运行

需要先安装 numpy。建议在本目录下：

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install numpy
python train_and_test.py 0.7
```

`0.7` 是 Iris / Congress 的训练集比例。MONKS 用官方给的 train/test，不受这个参数影响。

运行后终端会打印每个模型在 train/test 上的 accuracy、precision、recall，并生成 `results_summary.txt`。

## 文件说明

- `load_data.py`：读取三个数据集（课程提供的代码，我改了两处，见下面 Known bugs）
- `classifier.py`：统一的 `Classifier` 类，负责 train / predict / test
- `naive_bayes.py`：朴素贝叶斯
- `logistic_regression.py`：逻辑回归（softmax + 梯度下降）
- `decision_tree.py`：决策树，里面有 `Node` 类
- `metrics_util.py`：算 accuracy / precision / recall（多分类用 macro average）
- `train_and_test.py`：主程序，在所有数据集上跑三个模型
- `data/`：作业数据
- `report.pdf`：性能分析报告（也有一份 `report.txt` 备份）
- `results_summary.txt`：跑完实验自动生成的结果汇总（可选提交）

## 每个类 / 模块在干什么

### Classifier（classifier.py）
框架要求的主类。`classifier_type` 可以是：
- `naive_bayes`
- `logistic_regression`
- `decision_tree`

参数放在 `self.params` 里，训练时会改这些参数。`train` 和 `test` 都会打印 accuracy、precision、recall。

### Node（decision_tree.py）
决策树节点。叶子节点存类别；内部节点存分裂特征和 threshold（连续特征）或 children 字典（离散特征）。

### Naive Bayes
- Iris：连续特征，用 Gaussian NB
- Congress / MONKS：离散特征，带 Laplace 平滑

### Logistic Regression
多分类 softmax。特征先标准化，再加 bias，用梯度下降更新权重。

### Decision Tree
用熵和信息增益选特征。
- 连续特征：阈值二分
- 离散特征：按取值多叉分裂

## 数据处理

- Congress 里的 `?` 按框架注释处理：当成第三种取值（编码为 2）
- Iris / Congress：`random.seed(1)` 后按比例划分（和提供的 loader 一致）
- MONKS：直接用官方 train/test 文件，三个问题都测了

## Known bugs / 我改过的地方

1. 原版 `load_monks` 拼 test set 时写成了 `np.vstack((training, vector))`，test 会被弄乱。我改成了 `test`。
2. 原版有一处 Python2 写法：`print "Invalid argument"`，改成了 `print(...)`，不然 Python3 跑不了。
3. loader 里加了跳过空行，避免文件末尾空行报错。

目前三个模型在五个数据设置（Iris、Congress、MONKS-1/2/3）上都能正常跑完。MONKS-2 本身比较难，准确率会低一些，报告里也写了。

## 指标说明

precision / recall 都用 **macro average**（先按每个类算，再平均）。这样二分类和三分类都能统一比较。
