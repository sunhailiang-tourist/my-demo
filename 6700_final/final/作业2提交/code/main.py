# 作业入口: 训练 FCNN / CNN, 计算指标, 生成解释图

import json
import sys
from pathlib import Path

CODE_DIR = Path(__file__).resolve().parent
ROOT = CODE_DIR.parent
if str(CODE_DIR) not in sys.path:
    sys.path.insert(0, str(CODE_DIR))

import numpy as np
import torch

from explain import explain_one_sample
from metrics import format_metrics
from mnist_loader import load_mnist_arrays
from train_eval import train_and_eval

DATA_DIR = ROOT / "data"
OUTPUT_DIR = ROOT / "outputs"


def main():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    print("加载 MNIST ...")
    (x_train, y_train), (x_test, y_test) = load_mnist_arrays(str(DATA_DIR))
    print(f"训练集: {x_train.shape}, 测试集: {x_test.shape}")

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print(f"设备: {device}")

    # 固定随机种子，便于复现
    seed = 42
    np.random.seed(seed)
    torch.manual_seed(seed)

    all_metrics = {}
    models = {}

    for name, epochs in [("fcnn", 5), ("cnn", 5)]:
        print("\n" + "=" * 48)
        print(f"开始训练: {name}")
        print("=" * 48)
        model, metrics, history = train_and_eval(
            name,
            x_train,
            y_train,
            x_test,
            y_test,
            epochs=epochs,
            batch_size=128,
            lr=1e-3,
            device=device,
            save_path=OUTPUT_DIR / f"{name}_checkpoint.pt",
        )
        models[name] = model
        all_metrics[name] = metrics

        text_path = OUTPUT_DIR / f"{name}_metrics.txt"
        text_path.write_text(format_metrics(metrics) + "\n", encoding="utf-8")

    # 选一张数字 7 的测试样本做解释
    idx = 0
    for i in range(len(y_test)):
        if y_test[i] == 7:
            idx = i
            break

    explain_info = {}
    for name, model in models.items():
        info = explain_one_sample(
            model,
            x_test[idx],
            int(y_test[idx]),
            save_path=OUTPUT_DIR / f"{name}_ig_explain.png",
            model_name=name.upper(),
        )
        explain_info[name] = info
        print(f"[{name}] 解释图已保存: {info['save_path']}")

    # 路径写成相对路径, 方便提交后迁移
    for name, info in explain_info.items():
        info["save_path"] = f"outputs/{name}_ig_explain.png"

    summary = {
        "metrics": all_metrics,
        "explain": explain_info,
        "sample_index": int(idx),
    }
    with open(OUTPUT_DIR / "summary.json", "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)

    print("\n全部完成。结果目录:", OUTPUT_DIR)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
