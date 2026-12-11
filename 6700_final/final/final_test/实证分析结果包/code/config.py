# 全局配置：路径、随机种子、变量定义

from pathlib import Path

# 包根目录
ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data"
RESULT_DIR = ROOT / "results"
FIGURE_DIR = ROOT / "figures"

# 复现设置
RANDOM_SEED = 42
TEST_SIZE = 0.3
N_SPLITS = 5

# 原始字段名
COL_AGE = "Age"
COL_TUMOR = "Tumor_Size_cm"
COL_CPD = "Cigarettes_Per_Day"
COL_YEARS = "Years_Smoking"
COL_BMI = "BMI"
COL_SURVIVED = "Survived"

# 建模用特征（标准化前）
FEATURE_RAW = ["age", "tumor_size", "bmi", "smoking_index"]

# 数据文件
DATA_FILE = DATA_DIR / "lung_cancer_dataset.csv"
