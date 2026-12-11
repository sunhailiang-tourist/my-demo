# 肺癌生存预测实证分析包

本包完整复现文献方案中的 RQ1 至 RQ3：比较逻辑回归与人工神经网络（ANN）在肺癌生存状态预测上的表现，并给出可解释性与部署建议。

## 目录说明

```
实证分析结果包/
  README.md                 本说明（复跑入口）
  requirements.txt          依赖列表
  data/                     原始数据与变量对照表
    lung_cancer_dataset.csv
    研究变量与理论概念测量对照表.xlsx
  code/                     可复现分析代码
    config.py               路径、种子、变量配置
    data_prep.py            数据清洗、吸烟指数、分层划分、标准化
    delong.py               DeLong AUC 差异检验
    rq1_performance.py      RQ1 模型训练与性能对比
    rq2_interaction_shap.py RQ2 交互项与 SHAP
    rq3_tradeoff.py         RQ3 复杂度与可解释性权衡
    run_all.py              一键复跑主入口
  results/                  表格、JSON、模型、总报告
  figures/                  ROC 与 SHAP 图
  tests/                    基础复现测试
    test_pipeline.py
```

## 环境准备

在本目录执行：

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Windows 可改用：

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

## 一键复跑

```bash
python code/run_all.py
```

运行后会覆盖生成 `results/` 与 `figures/` 中的产物。随机种子固定为 42，便于复现。

## 分步运行（可选）

```bash
python code/data_prep.py
python -c "from data_prep import prepare_data; from rq1_performance import run_rq1; run_rq1(prepare_data())"
```

更建议直接使用 `run_all.py`，避免步骤遗漏。

## 测试

```bash
python -m unittest tests/test_pipeline.py -v
```

未跑主流程时，产物完整性检查会自动跳过；数据与指标基础测试仍会执行。

## 主要输出对照

| 文件 | 含义 |
|------|------|
| results/01_数据摘要.json | 样本量、特征、划分信息 |
| results/03_逻辑回归系数.csv | 系数与比值比 |
| results/04_RQ1性能指标.csv | AUC、准确率、灵敏度等 |
| results/05_RQ1结果摘要.json | DeLong 检验与 ANN 结构 |
| results/07_RQ2结果摘要.json | 交互项 AUC 提升与 SHAP 摘要 |
| results/08_RQ3权衡结论.json | 部署建议与理由 |
| results/09_结果总报告.md | 简明总报告 |
| figures/RQ1_ROC对比.png | ROC 曲线 |
| figures/RQ2_SHAP_肿瘤大小依赖_年龄着色.png | 交互可视化 |
| figures/RQ2_SHAP_特征重要性.png | 特征贡献排序 |

## 变量定义（与对照表一致）

- 自变量：age、tumor_size、bmi、smoking_index（每日吸烟量×吸烟年数）
- 因变量：death（Survived=Yes 记为 0；Survived=No 记为 1）
- 预处理：训练集拟合 Z-score，再变换测试集；7:3 分层划分

## 说明

1. 结果数值会因依赖库小版本差异略有波动，方向应保持一致。
2. 图中中文依赖系统字体；macOS 通常可自动匹配。
3. 本包目标是可复查、可复跑的实证结果，不是替代临床决策。
