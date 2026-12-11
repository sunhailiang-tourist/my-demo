# 作业2 提交说明

## 目录结构

```
作业2提交/
  README.md
  code/                 源码
  data/                 MNIST IDX 数据
  outputs/              指标结果、权重、解释图
  report/               报告 PDF
```

## 各类说明

### `MnistDataloader` (`code/mnist_loader.py`)
按 IDX 二进制格式读取 MNIST。实现参考 Kaggle notebook `hojjatk/read-mnist-dataset`。
`load_mnist_arrays` 负责归一化并转成 numpy 数组。

### `FullyConnectedNet` (`code/models.py`)
全连接分类网络。结构: 784 -> 256 -> 128 -> 10, 中间带 ReLU 和 Dropout。

### `ConvNet` (`code/models.py`)
两层卷积分类网络。结构: Conv32 -> Pool -> Conv64 -> Pool -> FC128 -> FC10。

### `compute_metrics` (`code/metrics.py`)
多分类指标计算。覆盖准确率、平衡准确率、加权平衡准确率、宏/微 F1、交叉熵、MCC、Cohen Kappa。

### `train_and_eval` (`code/train_eval.py`)
统一训练与测试流程, 保存 checkpoint 并返回指标。

### `explain_one_sample` (`code/explain.py`)
使用 Captum Integrated Gradients 对单样本做归因可视化。

### `main.py`
作业入口: 训练 FCNN/CNN, 输出指标, 生成解释图。

### `generate_report.py`
根据 `outputs/summary.json` 生成 `report/作业报告.pdf`。

## 运行方式

```bash
cd 作业2提交
python3 -m venv .venv
source .venv/bin/activate
pip install -r code/requirements.txt
python code/main.py
python code/generate_report.py
```

说明:
1. `data/` 已包含解压后的 IDX 文件。若缺失, 可从 GCS 镜像下载:
   `https://storage.googleapis.com/cvdf-datasets/mnist/`
2. 默认在 CPU 上训练 5 个 epoch, 大约 1 分钟左右。
3. 结果写入 `outputs/`, 报告写入 `report/`。

## 本次实验结果(测试集)

| 模型 | 准确率 | 宏 F1 | 交叉熵 |
|------|--------|-------|--------|
| FCNN | 0.9803 | 0.9802 | 0.0631 |
| CNN  | 0.9894 | 0.9893 | 0.0335 |

完整指标见 `outputs/fcnn_metrics.txt` 与 `outputs/cnn_metrics.txt`。

## 已知问题与调试记录

1. 原 LeCun 官网 MNIST 链接返回 404。处理: 改用 GCS 镜像下载, 并用 magic number 校验通过。
2. macOS 默认字体无法显示中文图标题。处理: 在 `explain.py` 中优先切换系统中文字体。
3. 当前实现基于 PyTorch 高层模块(`nn.Linear`/`nn.Conv2d`), 未手写反向传播。若课程要求必须从零实现梯度, 需要再补底层版本。
4. 训练 epoch 设为 5, 主要考虑提交可复现与运行时间。继续加长训练通常还能小幅提升, 但不是本作业重点。
5. 加权平衡准确率按各类召回率的频率加权均值实现; 单标签多分类时该值等于准确率。论文式(8)若再除以类别数会与文字描述冲突, 故未采用该除法。

## 提交内容对照

- README: 本文件
- 代码: `code/` 下 FCNN 与 CNN 全流程
- 报告: `report/作业报告.pdf`
