# 根据训练结果生成 PDF 报告

import json
from pathlib import Path

from matplotlib.backends.backend_pdf import PdfPages
import matplotlib.pyplot as plt
from matplotlib import font_manager
from PIL import Image


ROOT = Path(__file__).resolve().parents[1]
OUTPUT_DIR = ROOT / "outputs"
REPORT_DIR = ROOT / "report"


def setup_font():
    candidates = [
        "PingFang SC",
        "Heiti SC",
        "Hiragino Sans GB",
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


def add_text_page(pdf, title, lines, fontsize=11):
    fig = plt.figure(figsize=(8.27, 11.69))
    fig.text(0.08, 0.94, title, fontsize=16, va="top")
    y = 0.88
    for line in lines:
        fig.text(0.08, y, line, fontsize=fontsize, va="top")
        y -= 0.032
        if y < 0.06:
            break
    pdf.savefig(fig)
    plt.close(fig)


def add_image_page(pdf, title, image_path, caption_lines):
    fig = plt.figure(figsize=(8.27, 11.69))
    fig.text(0.08, 0.94, title, fontsize=16, va="top")
    y = 0.90
    for line in caption_lines:
        fig.text(0.08, y, line, fontsize=11, va="top")
        y -= 0.03
    ax = fig.add_axes([0.08, 0.28, 0.84, 0.52])
    img = Image.open(image_path)
    ax.imshow(img)
    ax.axis("off")
    pdf.savefig(fig)
    plt.close(fig)


def main():
    setup_font()
    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    summary = json.loads((OUTPUT_DIR / "summary.json").read_text(encoding="utf-8"))
    fcnn = summary["metrics"]["fcnn"]
    cnn = summary["metrics"]["cnn"]
    exp = summary["explain"]

    out_pdf = REPORT_DIR / "作业报告.pdf"
    with PdfPages(out_pdf) as pdf:
        add_text_page(
            pdf,
            "作业2 报告: MNIST 手写数字分类",
            [
                "1. 任务说明",
                "在 MNIST 上分别实现全连接神经网络(FCNN)与卷积神经网络(CNN),",
                "完成 0-9 十分类, 并报告多分类指标与模型解释结果。",
                "",
                "2. 数据与读取方式",
                "数据来源: MNIST 官方 IDX 文件(GCS 镜像)。",
                "读取实现: code/mnist_loader.py 中的 MnistDataloader,",
                "参考 Kaggle notebook: hojjatk/read-mnist-dataset。",
                "像素归一化到 [0,1], 训练集 60000, 测试集 10000。",
                "",
                "3. 网络设计",
                "FCNN:",
                "  输入 28x28 展平为 784",
                "  Linear(784->256) + ReLU + Dropout(0.2)",
                "  Linear(256->128) + ReLU + Dropout(0.2)",
                "  Linear(128->10)",
                "CNN:",
                "  Conv2d(1->32, 3x3, padding=1) + ReLU + MaxPool(2)",
                "  Conv2d(32->64, 3x3, padding=1) + ReLU + MaxPool(2)",
                "  展平后 Linear(64*7*7 -> 128) + ReLU",
                "  Linear(128->10)",
                "训练设置: Adam(lr=1e-3), CrossEntropyLoss, batch=128, epoch=5",
            ],
        )

        add_text_page(
            pdf,
            "4. 性能指标(测试集)",
            [
                "指标定义参考 arXiv:2008.05756。",
                "下面给出全部实现指标, 报告重点讨论准确率、宏F1、交叉熵。",
                "",
                "FCNN:",
                f"  准确率: {fcnn['accuracy']:.6f}",
                f"  平衡准确率: {fcnn['balanced_accuracy']:.6f}",
                f"  加权平衡准确率: {fcnn['weighted_balanced_accuracy']:.6f}",
                f"  宏 F1: {fcnn['macro_f1']:.6f}",
                f"  微 F1: {fcnn['micro_f1']:.6f}",
                f"  交叉熵: {fcnn['cross_entropy']:.6f}",
                f"  马修斯相关系数: {fcnn['mcc']:.6f}",
                f"  科恩卡帕系数: {fcnn['cohen_kappa']:.6f}",
                "",
                "CNN:",
                f"  准确率: {cnn['accuracy']:.6f}",
                f"  平衡准确率: {cnn['balanced_accuracy']:.6f}",
                f"  加权平衡准确率: {cnn['weighted_balanced_accuracy']:.6f}",
                f"  宏 F1: {cnn['macro_f1']:.6f}",
                f"  微 F1: {cnn['micro_f1']:.6f}",
                f"  交叉熵: {cnn['cross_entropy']:.6f}",
                f"  马修斯相关系数: {cnn['mcc']:.6f}",
                f"  科恩卡帕系数: {cnn['cohen_kappa']:.6f}",
            ],
        )

        add_text_page(
            pdf,
            "4.1 结果解读",
            [
                f"1) 准确率: CNN({cnn['accuracy']:.4f}) 高于 FCNN({fcnn['accuracy']:.4f}),",
                "   说明卷积结构更适合图像局部结构建模。",
                "",
                f"2) 宏 F1: FCNN={fcnn['macro_f1']:.4f}, CNN={cnn['macro_f1']:.4f},",
                "   均接近各自准确率, 说明各类别表现较均衡。",
                "",
                f"3) 交叉熵: CNN({cnn['cross_entropy']:.4f}) 低于 FCNN({fcnn['cross_entropy']:.4f}),",
                "   说明 CNN 预测概率更集中在正确类别。",
                "",
                "补充: 频率加权的加权平衡准确率在单标签多分类下等于准确率,",
                "这与论文文字描述一致; 论文式(8)若再除以类别数会与文字冲突,",
                "本实现采用频率加权召回均值。",
            ],
        )

        add_image_page(
            pdf,
            "5. 模型解释(Captum Integrated Gradients)",
            OUTPUT_DIR / "cnn_ig_explain.png",
            [
                f"样本索引={summary['sample_index']}, 真值={exp['cnn']['true_label']},",
                f"CNN预测={exp['cnn']['pred_label']}, 置信度={exp['cnn']['pred_prob']:.4f}。",
                "右图越亮表示该像素对预测贡献越大。",
            ],
        )

        add_image_page(
            pdf,
            "补充: FCNN 解释结果",
            OUTPUT_DIR / "fcnn_ig_explain.png",
            [
                f"FCNN预测={exp['fcnn']['pred_label']}, 置信度={exp['fcnn']['pred_prob']:.4f}。",
                "与 CNN 相比, FCNN 的高贡献区域更分散,",
                "符合全连接网络缺少局部归纳偏置的特点。",
            ],
        )

        add_text_page(
            pdf,
            "6. 小结",
            [
                "1) 两种模型均完成 MNIST 十分类, 测试准确率均超过 98%。",
                "2) CNN 在准确率、宏F1、交叉熵上均优于 FCNN。",
                "3) Captum 积分梯度结果显示, CNN 更聚焦笔画关键区域。",
                "4) 完整指标、权重与解释图见 outputs/ 目录。",
            ],
        )

    print("报告已生成:", out_pdf)


if __name__ == "__main__":
    main()
