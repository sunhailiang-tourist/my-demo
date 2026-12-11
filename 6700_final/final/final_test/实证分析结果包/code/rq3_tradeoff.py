# RQ3：复杂度、性能与可解释性权衡

from __future__ import annotations

import json

import numpy as np
import pandas as pd

from config import RESULT_DIR
from data_prep import PreparedData


def run_rq3(prepared: PreparedData, rq1_result: dict) -> dict:
    """
    基于 RQ1 结果做部署权衡。
    规则与方案一致：AUC 无显著差异时优先逻辑回归。
    """
    RESULT_DIR.mkdir(parents=True, exist_ok=True)

    lr_auc = rq1_result["逻辑回归指标"]["auc"]
    ann_auc = rq1_result["ANN指标"]["auc"]
    p_value = rq1_result["DeLong检验"]["p值"]
    lr_params = rq1_result["逻辑回归参数量"]
    ann_params = rq1_result["ANN结构"]["参数量"]
    ratio = rq1_result["参数量倍数_ANN相对LR"]

    # 读取系数，给出示例解读（标准化空间）
    coef_path = RESULT_DIR / "03_逻辑回归系数.csv"
    coef_df = pd.read_csv(coef_path)
    tumor_row = coef_df.loc[coef_df["特征"] == "tumor_size"].iloc[0]
    tumor_coef = float(tumor_row["系数"])
    tumor_or = float(tumor_row["比值比OR"])
    # 标准化后 OR：肿瘤大小每增加 1 个标准差，死亡优势比变化
    or_change_pct = (tumor_or - 1.0) * 100

    significant = bool(p_value < 0.05)
    auc_gain = ann_auc - lr_auc
    recommend = "ANN" if (significant and auc_gain > 0.05) else "逻辑回归"

    reason = []
    if not significant:
        reason.append("DeLong 检验显示两模型 AUC 差异不显著")
    if auc_gain <= 0.05:
        reason.append("ANN 相对逻辑回归的 AUC 提升未超过 5 个百分点阈值")
    reason.append(f"ANN 参数量约为逻辑回归的 {ratio} 倍")
    reason.append("逻辑回归系数可直接解释，便于临床沟通与系统集成")

    result = {
        "性能": {
            "逻辑回归AUC": lr_auc,
            "ANNAUC": ann_auc,
            "AUC差值_ANN减LR": auc_gain,
            "DeLong_p值": p_value,
            "差异显著": significant,
        },
        "复杂度": {
            "逻辑回归参数量": lr_params,
            "ANN参数量": ann_params,
            "ANN相对倍数": ratio,
            "ANN结构": rq1_result["ANN结构"]["hidden_layer_sizes"],
        },
        "可解释性示例": {
            "特征": "tumor_size（标准化）",
            "系数": tumor_coef,
            "OR": tumor_or,
            "说明": (
                f"在其他变量不变时，肿瘤大小每增加 1 个标准差，"
                f"死亡优势比约为原来的 {tumor_or:.3f} 倍"
                f"（相对变化约 {or_change_pct:.1f}%）"
            ),
        },
        "部署建议": recommend,
        "建议理由": reason,
    }

    (RESULT_DIR / "08_RQ3权衡结论.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    return result
