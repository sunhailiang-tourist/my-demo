# 模型解释: 使用 Captum 的 Integrated Gradients

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import torch
from captum.attr import IntegratedGradients
from matplotlib import font_manager


def _setup_chinese_font():
    """优先使用系统中文字体，避免图标题缺字。"""
    candidates = [
        "PingFang SC",
        "Heiti SC",
        "STHeiti",
        "Songti SC",
        "Arial Unicode MS",
    ]
    available = {f.name for f in font_manager.fontManager.ttflist}
    for name in candidates:
        if name in available:
            plt.rcParams["font.sans-serif"] = [name, "DejaVu Sans"]
            plt.rcParams["axes.unicode_minus"] = False
            return name
    return None


def explain_one_sample(model, x_sample, y_true, save_path, model_name="model"):
    """
    对单张样本做积分梯度解释，并保存原图与归因图对照。
    x_sample: shape (28,28) 或 (1,28,28)
    """
    _setup_chinese_font()
    model.eval()
    device = next(model.parameters()).device

    # 统一成 (1,1,28,28)，CNN 与 FCNN 都可接受
    x = torch.as_tensor(x_sample, dtype=torch.float32)
    if x.dim() == 2:
        x = x.unsqueeze(0).unsqueeze(0)
    elif x.dim() == 3:
        x = x.unsqueeze(0)
    x = x.to(device)
    x.requires_grad_(True)

    with torch.no_grad():
        logits = model(x)
        pred = int(logits.argmax(dim=1).item())
        prob = float(torch.softmax(logits, dim=1)[0, pred].item())

    ig = IntegratedGradients(model)
    baseline = torch.zeros_like(x)
    attr = ig.attribute(x, baselines=baseline, target=pred)
    attr_map = attr.detach().cpu().numpy()[0, 0]
    attr_map = np.abs(attr_map)
    if attr_map.max() > 0:
        attr_map = attr_map / attr_map.max()

    img = x.detach().cpu().numpy()[0, 0]

    fig, axes = plt.subplots(1, 2, figsize=(6, 3))
    axes[0].imshow(img, cmap="gray")
    axes[0].set_title(f"原图 真值={y_true} 预测={pred}")
    axes[0].axis("off")

    axes[1].imshow(attr_map, cmap="hot")
    axes[1].set_title(f"积分梯度 置信度={prob:.3f}")
    axes[1].axis("off")

    fig.suptitle(f"{model_name} 模型解释", fontsize=11)
    fig.tight_layout()

    save_path = Path(save_path)
    save_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(save_path, dpi=150, bbox_inches="tight")
    plt.close(fig)

    return {
        "true_label": int(y_true),
        "pred_label": pred,
        "pred_prob": prob,
        "save_path": str(save_path),
    }
