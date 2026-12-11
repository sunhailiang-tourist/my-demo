# 数据预处理：读取、编码、构造吸烟指数、分层划分、标准化

from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler

from config import (
    COL_AGE,
    COL_BMI,
    COL_CPD,
    COL_SURVIVED,
    COL_TUMOR,
    COL_YEARS,
    DATA_FILE,
    FEATURE_RAW,
    RANDOM_SEED,
    RESULT_DIR,
    TEST_SIZE,
)


@dataclass
class PreparedData:
    """预处理后的数据集及元信息。"""

    X_train: np.ndarray
    X_test: np.ndarray
    y_train: np.ndarray
    y_test: np.ndarray
    feature_names: list
    scaler_mean: list
    scaler_scale: list
    n_total: int
    n_train: int
    n_test: int
    death_rate: float


def load_raw(path: Path | None = None) -> pd.DataFrame:
    """读取原始 CSV。"""
    path = path or DATA_FILE
    df = pd.read_csv(path)
    return df


def build_analysis_frame(df: pd.DataFrame) -> pd.DataFrame:
    """
    按研究方案构造分析表。
    存活=0，已故=1；吸烟指数 = 每日吸烟量 * 吸烟年数。
    """
    out = pd.DataFrame()
    out["age"] = df[COL_AGE].astype(float)
    out["tumor_size"] = df[COL_TUMOR].astype(float)
    out["bmi"] = df[COL_BMI].astype(float)
    out["cigarettes_per_day"] = df[COL_CPD].astype(float)
    out["years_smoking"] = df[COL_YEARS].astype(float)
    out["smoking_index"] = out["cigarettes_per_day"] * out["years_smoking"]

    # Survived: Yes=存活 -> 0; No=已故 -> 1
    survived = df[COL_SURVIVED].astype(str).str.strip()
    out["death"] = (survived == "No").astype(int)

    # 简单合理性筛查：保留变量范围内样本
    mask = (
        out["age"].between(30, 89)
        & out["tumor_size"].between(0.5, 13.3)
        & out["bmi"].between(16.0, 40.0)
        & out["cigarettes_per_day"].between(0, 56)
        & out["years_smoking"].between(0, 59)
    )
    out = out.loc[mask].reset_index(drop=True)
    return out


def prepare_data(path: Path | None = None) -> PreparedData:
    """完成读取、构造、分层划分与 Z-score 标准化。"""
    raw = load_raw(path)
    frame = build_analysis_frame(raw)

    X = frame[FEATURE_RAW].to_numpy(dtype=np.float64)
    y = frame["death"].to_numpy(dtype=np.int64)

    X_train, X_test, y_train, y_test = train_test_split(
        X,
        y,
        test_size=TEST_SIZE,
        random_state=RANDOM_SEED,
        stratify=y,
    )

    scaler = StandardScaler()
    X_train_s = scaler.fit_transform(X_train)
    X_test_s = scaler.transform(X_test)

    prepared = PreparedData(
        X_train=X_train_s,
        X_test=X_test_s,
        y_train=y_train,
        y_test=y_test,
        feature_names=list(FEATURE_RAW),
        scaler_mean=scaler.mean_.tolist(),
        scaler_scale=scaler.scale_.tolist(),
        n_total=len(frame),
        n_train=len(y_train),
        n_test=len(y_test),
        death_rate=float(y.mean()),
    )
    return prepared


def save_data_summary(prepared: PreparedData, out_path: Path | None = None) -> Path:
    """保存数据摘要，便于报告引用。"""
    RESULT_DIR.mkdir(parents=True, exist_ok=True)
    out_path = out_path or (RESULT_DIR / "01_数据摘要.json")
    payload = {
        "样本量": prepared.n_total,
        "训练集": prepared.n_train,
        "测试集": prepared.n_test,
        "已故比例": round(prepared.death_rate, 4),
        "特征": prepared.feature_names,
        "划分比例": f"{1 - TEST_SIZE:.0%}:{TEST_SIZE:.0%}",
        "随机种子": RANDOM_SEED,
        "标准化": "Z-score（仅用训练集拟合）",
    }
    out_path.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    return out_path


if __name__ == "__main__":
    data = prepare_data()
    path = save_data_summary(data)
    print("数据准备完成:", path)
    print("样本量", data.n_total, "已故比例", round(data.death_rate, 4))
