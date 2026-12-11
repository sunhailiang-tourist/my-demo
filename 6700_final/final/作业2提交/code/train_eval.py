# 训练与评估流程

import time
from pathlib import Path

import numpy as np
import torch
from torch.utils.data import DataLoader, TensorDataset

from metrics import compute_metrics, format_metrics
from models import build_model


def to_tensor_dataset(x, y, for_cnn=False):
    """把 numpy 数据转成 TensorDataset。"""
    if for_cnn:
        xt = torch.from_numpy(x).unsqueeze(1)  # (N,1,28,28)
    else:
        xt = torch.from_numpy(x)
    yt = torch.from_numpy(y)
    return TensorDataset(xt, yt)


def train_one_epoch(model, loader, optimizer, criterion, device):
    model.train()
    total_loss = 0.0
    correct = 0
    total = 0
    for xb, yb in loader:
        xb = xb.to(device)
        yb = yb.to(device)
        optimizer.zero_grad()
        logits = model(xb)
        loss = criterion(logits, yb)
        loss.backward()
        optimizer.step()

        total_loss += loss.item() * xb.size(0)
        pred = logits.argmax(dim=1)
        correct += (pred == yb).sum().item()
        total += xb.size(0)
    return total_loss / total, correct / total


@torch.no_grad()
def evaluate_predictions(model, loader, device):
    """返回真实标签、预测标签、预测概率。"""
    model.eval()
    ys, preds, probas = [], [], []
    for xb, yb in loader:
        xb = xb.to(device)
        logits = model(xb)
        prob = torch.softmax(logits, dim=1).cpu().numpy()
        pred = logits.argmax(dim=1).cpu().numpy()
        ys.append(yb.numpy())
        preds.append(pred)
        probas.append(prob)
    return (
        np.concatenate(ys),
        np.concatenate(preds),
        np.concatenate(probas),
    )


def train_and_eval(
    model_name,
    x_train,
    y_train,
    x_test,
    y_test,
    epochs=5,
    batch_size=128,
    lr=1e-3,
    device=None,
    save_path=None,
):
    """训练指定模型，并在测试集上计算指标。"""
    if device is None:
        device = torch.device("cuda" if torch.cuda.is_available() else "cpu")

    for_cnn = model_name.lower() in ("cnn", "conv")
    train_ds = to_tensor_dataset(x_train, y_train, for_cnn=for_cnn)
    test_ds = to_tensor_dataset(x_test, y_test, for_cnn=for_cnn)
    train_loader = DataLoader(train_ds, batch_size=batch_size, shuffle=True)
    test_loader = DataLoader(test_ds, batch_size=batch_size, shuffle=False)

    model = build_model(model_name).to(device)
    optimizer = torch.optim.Adam(model.parameters(), lr=lr)
    criterion = torch.nn.CrossEntropyLoss()

    history = []
    t0 = time.time()
    for epoch in range(1, epochs + 1):
        loss, acc = train_one_epoch(model, train_loader, optimizer, criterion, device)
        history.append({"epoch": epoch, "train_loss": loss, "train_acc": acc})
        print(f"[{model_name}] epoch {epoch}/{epochs}  loss={loss:.4f}  acc={acc:.4f}")

    y_true, y_pred, y_proba = evaluate_predictions(model, test_loader, device)
    metrics = compute_metrics(y_true, y_pred, y_proba)
    elapsed = time.time() - t0

    print(f"[{model_name}] 训练完成, 用时 {elapsed:.1f}s")
    print(format_metrics(metrics))

    if save_path is not None:
        Path(save_path).parent.mkdir(parents=True, exist_ok=True)
        torch.save(
            {
                "model_name": model_name,
                "state_dict": model.state_dict(),
                "metrics": metrics,
                "history": history,
            },
            save_path,
        )

    return model, metrics, history
