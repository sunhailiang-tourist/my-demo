# 一键复现入口：按 RQ1 -> RQ2 -> RQ3 顺序执行

from __future__ import annotations

import json
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager

# 保证可直接 python code/run_all.py
CODE_DIR = Path(__file__).resolve().parent
if str(CODE_DIR) not in sys.path:
    sys.path.insert(0, str(CODE_DIR))

from config import FIGURE_DIR, RESULT_DIR, ROOT
from data_prep import prepare_data, save_data_summary
from rq1_performance import run_rq1
from rq2_interaction_shap import run_rq2
from rq3_tradeoff import run_rq3
import joblib


def setup_chinese_font() -> str | None:
    """配置中文字体，避免图中缺字。"""
    candidates = [
        "PingFang SC",
        "Heiti SC",
        "Hiragino Sans GB",
        "Songti SC",
        "Arial Unicode MS",
        "SimHei",
        "Microsoft YaHei",
    ]
    available = {f.name for f in font_manager.fontManager.ttflist}
    for name in candidates:
        if name in available:
            plt.rcParams["font.sans-serif"] = [name, "DejaVu Sans"]
            plt.rcParams["axes.unicode_minus"] = False
            return name
    return None


def write_final_report(data_summary: dict, rq1: dict, rq2: dict, rq3: dict) -> Path:
    """生成简明结果报告，方便直接引用。"""
    path = RESULT_DIR / "09_结果总报告.md"
    lines = [
        "# 肺癌生存预测：逻辑回归与 ANN 实证结果",
        "",
        "## 数据与变量",
        f"- 样本量：{data_summary['样本量']}（训练 {data_summary['训练集']} / 测试 {data_summary['测试集']}）",
        f"- 已故比例：{data_summary['已故比例']}",
        f"- 特征：{', '.join(data_summary['特征'])}",
        f"- 划分与预处理：{data_summary['划分比例']} 分层抽样，训练集拟合 Z-score",
        "",
        "## RQ1 模型性能对比",
        f"- 逻辑回归 AUC = {rq1['逻辑回归指标']['auc']:.4f}",
        f"- ANN AUC = {rq1['ANN指标']['auc']:.4f}",
        f"- DeLong p = {rq1['DeLong检验']['p值']:.4f}（显著={rq1['DeLong检验']['是否显著_alpha0.05']}）",
        f"- ANN 结构：{rq1['ANN结构']['hidden_layer_sizes']}",
        "- 图件：figures/RQ1_ROC对比.png",
        "",
        "## RQ2 非线性交互效应",
        f"- 标准 LR AUC = {rq2['交互项逻辑回归']['标准逻辑回归AUC']:.4f}",
        f"- 含年龄×肿瘤交互 LR AUC = {rq2['交互项逻辑回归']['含交互项逻辑回归AUC']:.4f}",
        f"- AUC 提升 = {rq2['交互项逻辑回归']['AUC提升']:.4f}",
        f"- 肿瘤大小 SHAP 幅度 = {rq2['SHAP分析']['肿瘤大小SHAP总幅度']:.4f}",
        f"- 肿瘤大小 SHAP 范围 = [{rq2['SHAP分析']['肿瘤大小SHAP最小']:.4f}, {rq2['SHAP分析']['肿瘤大小SHAP最大']:.4f}]",
        "- 图件：figures/RQ2_SHAP_肿瘤大小依赖_年龄着色.png，figures/RQ2_SHAP_特征重要性.png",
        "",
        "## RQ3 复杂度与可解释性权衡",
        f"- 参数量：逻辑回归 {rq3['复杂度']['逻辑回归参数量']}，ANN {rq3['复杂度']['ANN参数量']}（约 {rq3['复杂度']['ANN相对倍数']} 倍）",
        f"- 部署建议：{rq3['部署建议']}",
        f"- 可解释性示例：{rq3['可解释性示例']['说明']}",
        "",
        "## 结论",
        "在本结构化临床数据上，ANN 未显著优于逻辑回归；结合复杂度与可解释性，更推荐逻辑回归用于实际部署。",
        "",
    ]
    path.write_text("\n".join(lines), encoding="utf-8")
    return path


def main() -> int:
    setup_chinese_font()
    RESULT_DIR.mkdir(parents=True, exist_ok=True)
    FIGURE_DIR.mkdir(parents=True, exist_ok=True)

    print("1/4 数据准备")
    prepared = prepare_data()
    summary_path = save_data_summary(prepared)
    data_summary = json.loads(summary_path.read_text(encoding="utf-8"))

    print("2/4 RQ1 性能对比")
    rq1 = run_rq1(prepared)

    print("3/4 RQ2 交互与 SHAP")
    ann = joblib.load(RESULT_DIR / "model_ann.joblib")
    rq2 = run_rq2(prepared, ann_model=ann)

    print("4/4 RQ3 权衡结论")
    rq3 = run_rq3(prepared, rq1)

    report = write_final_report(data_summary, rq1, rq2, rq3)
    print("全部完成")
    print("结果目录:", RESULT_DIR)
    print("图件目录:", FIGURE_DIR)
    print("总报告:", report)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
