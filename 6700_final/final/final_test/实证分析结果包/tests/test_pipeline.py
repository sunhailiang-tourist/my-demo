# 基础复现测试：数据、指标计算、主流程关键产物

from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

CODE_DIR = Path(__file__).resolve().parents[1] / "code"
ROOT = Path(__file__).resolve().parents[1]
if str(CODE_DIR) not in sys.path:
    sys.path.insert(0, str(CODE_DIR))

from config import DATA_FILE, FEATURE_RAW, RESULT_DIR
from data_prep import build_analysis_frame, load_raw, prepare_data
from delong import delong_test
import numpy as np


class TestDataAndMetrics(unittest.TestCase):
    def test_data_file_exists(self):
        self.assertTrue(DATA_FILE.exists(), "缺少 data/lung_cancer_dataset.csv")

    def test_analysis_frame_encoding(self):
        raw = load_raw()
        frame = build_analysis_frame(raw)
        self.assertEqual(len(frame), 2000)
        self.assertTrue(set(frame["death"].unique()).issubset({0, 1}))
        for col in FEATURE_RAW:
            self.assertIn(col, frame.columns)
        # 吸烟指数定义
        expected = frame["cigarettes_per_day"] * frame["years_smoking"]
        self.assertTrue(np.allclose(frame["smoking_index"], expected))

    def test_prepare_split_stratified(self):
        data = prepare_data()
        self.assertEqual(data.n_train + data.n_test, data.n_total)
        # 分层后训练测试死亡率接近
        train_rate = data.y_train.mean()
        test_rate = data.y_test.mean()
        self.assertLess(abs(train_rate - test_rate), 0.03)

    def test_delong_identical_scores(self):
        y = np.array([0, 0, 1, 1, 0, 1, 0, 1])
        p = np.array([0.1, 0.2, 0.8, 0.7, 0.3, 0.9, 0.15, 0.85])
        out = delong_test(y, p, p)
        self.assertAlmostEqual(out["diff"], 0.0, places=6)
        self.assertGreaterEqual(out["p_value"], 0.99)


class TestOutputsIfPresent(unittest.TestCase):
    """若已跑完主流程，则检查关键产物齐全。"""

    def test_result_artifacts(self):
        required = [
            RESULT_DIR / "01_数据摘要.json",
            RESULT_DIR / "04_RQ1性能指标.csv",
            RESULT_DIR / "05_RQ1结果摘要.json",
            RESULT_DIR / "07_RQ2结果摘要.json",
            RESULT_DIR / "08_RQ3权衡结论.json",
            RESULT_DIR / "09_结果总报告.md",
            ROOT / "figures" / "RQ1_ROC对比.png",
            ROOT / "figures" / "RQ2_SHAP_肿瘤大小依赖_年龄着色.png",
        ]
        missing = [str(p.name) for p in required if not p.exists()]
        if missing:
            self.skipTest("尚未运行 run_all，跳过产物检查: " + ", ".join(missing))
        summary = json.loads((RESULT_DIR / "05_RQ1结果摘要.json").read_text(encoding="utf-8"))
        self.assertIn("逻辑回归指标", summary)
        self.assertIn("ANN指标", summary)


if __name__ == "__main__":
    unittest.main(verbosity=2)
