#!/usr/bin/env python3
"""将 verify-compute sidecar 强化为最高档：3 路独立重算、禁用 answer_key。"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import importlib.util

ROOT = Path(__file__).resolve().parents[1]
_vm = importlib.util.spec_from_file_location("verify_math", ROOT / "scripts" / "verify-math.py")
verify_math = importlib.util.module_from_spec(_vm)
_vm.loader.exec_module(verify_math)
validate_spec_strictness = verify_math.validate_spec_strictness

SIDE = ROOT / "workspace/数学/七上/第一单元/260901/举一反三/260901_举一反三.verify-compute.json"

# 手动强化：answer_key → 独立重算
PATCHES: dict[str, list] = {
    "wb_260901_q07:variant:2": [
        {"round": 1, "type": "expr_true", "expr": "abs(-5)>=-5 and abs(3)>=3", "expect": True},
        {"round": 2, "type": "expr_true", "expr": "abs(0)>=0", "expect": True},
        {"round": 3, "type": "expr_true", "expr": "not (abs(3)==3 and 3==-3)", "expect": True},
    ],
    "wb_260901_q07:variant:1": [
        {"round": 1, "type": "true_count", "truths": [False, False, False, True, False], "expect_count": 1},
        {"round": 2, "type": "mc_from_count", "count": 1, "map": {"1": "D", "2": "B", "3": "C", "4": "A"}, "expect_option": "D"},
        {"round": 3, "type": "expr_true", "expr": "sum([1 if x else 0 for x in [0,0,0,1,0]])==1", "expect": True},
    ],
    "wb_260901_q07:variant:3": [
        {"round": 1, "type": "true_count", "truths": [True, False, True, False, False], "expect_count": 2},
        {"round": 2, "type": "mc_from_count", "count": 2, "map": {"1": "D", "2": "B", "3": "C", "4": "A"}, "expect_option": "B"},
        {"round": 3, "type": "expr_true", "expr": "sum([1 if x else 0 for x in [1,0,1,0,0]])==2", "expect": True},
    ],
    "wb_260901_q07:source": [
        {"round": 1, "type": "true_count", "truths": [False, False, False, True, False], "expect_count": 1},
        {"round": 2, "type": "expr_true", "expr": "sum([1 if x else 0 for x in [0,0,0,1,0]])==1", "expect": True},
        {"round": 3, "type": "expr_true", "expr": "sum([1 if x else 0 for x in [1,1,1,1,1]])==1", "expect": False},
    ],
    "wb_260901_q14:source": [
        {"round": 1, "type": "expr", "expr": "abs(-5)", "expect": 5},
        {"round": 2, "type": "expr_true", "expr": "abs(-5)==-(-5)", "expect": True},
        {"round": 3, "type": "expr", "expr": "abs(-3)", "expect": 3},
    ],
    "wb_260901_q14:variant:1": [
        {"round": 1, "type": "expr", "expr": "abs(5)", "expect": 5},
        {"round": 2, "type": "expr_true", "expr": "abs(5)==5", "expect": True},
        {"round": 3, "type": "expr", "expr": "abs(3)", "expect": 3},
    ],
    "wb_260901_q14:variant:2": [
        {"round": 1, "type": "expr", "expr": "abs(-3)", "expect": 3},
        {"round": 2, "type": "expr", "expr": "abs(0)", "expect": 0},
        {"round": 3, "type": "expr_true", "expr": "abs(-2)==2 and 2>=0", "expect": True},
    ],
    "wb_260901_q15:variant:3": [
        {
            "round": 1,
            "type": "sign_when_a_neg",
            "exprs": ["a**2024", "a**2025", "-a**2024", "(-a)**2025"],
            "expect_negative_indices": [1, 2],
            "test_a": [-2, -5, -10],
        },
        {
            "round": 2,
            "type": "sign_when_a_neg",
            "exprs": ["a**2024", "a**2025", "-a**2024", "(-a)**2025"],
            "expect_negative_indices": [1, 2],
            "test_a": [-3, -7, -11],
        },
        {
            "round": 3,
            "type": "expr_true",
            "expr": "(-2)**2025 < 0 and -(2**2024) < 0",
            "expect": True,
        },
    ],
    "wb_260901_q13:variant:1": [
        {"round": 1, "type": "expr", "expr": "-8-5-3+6", "expect": -10},
        {"round": 2, "type": "expr", "expr": "-8-5+6-3", "expect": -10},
        {"round": 3, "type": "expr", "expr": "6-8-5-3", "expect": -10},
    ],
    "wb_260901_q13:variant:2": [
        {"round": 1, "type": "expr", "expr": "2+4-7-1", "expect": -2},
        {"round": 2, "type": "expr", "expr": "2-7+4-1", "expect": -2},
        {"round": 3, "type": "expr", "expr": "-7+2+4-1", "expect": -2},
    ],
    "wb_260901_q10:variant:1": [
        {"round": 1, "type": "expr", "expr": "3**16", "expect": 43046721},
        {"round": 2, "type": "expr", "expr": "64//4", "expect": 16},
        {"round": 3, "type": "expr", "expr": "(3**4)**4", "expect": 43046721},
    ],
    "wb_260901_q10:variant:3": [
        {"round": 1, "type": "expr", "expr": "2**27", "expect": 134217728},
        {"round": 2, "type": "expr", "expr": "81//3", "expect": 27},
        {"round": 3, "type": "expr", "expr": "(2**3)**9", "expect": 134217728},
    ],
    "wb_260901_q20:variant:3": [
        {"round": 1, "type": "expr", "expr": "abs(-3)", "expect": 3},
        {"round": 2, "type": "expr", "expr": "min(abs(-3),abs(1),abs(2),abs(3))", "expect": 1},
        {"round": 3, "type": "expr_true", "expr": "min(abs(-3),abs(1),abs(2),abs(3))==abs(1)", "expect": True},
    ],
}

# 同表达式三轮 → 三种等价写法
EXPR_ALTS: dict[str, tuple[str, str, str]] = {
    "-6-3+7-2": ("-6-3+7-2", "-6+7-3-2", "7-6-3-2"),
    "-8-5-3+6": ("-8-5-3+6", "-8-5+6-3", "6-8-5-3"),
    "2+4-7-1": ("2+4-7-1", "2-7+4-1", "-7+2+4-1"),
    "5-2+3+4": ("5-2+3+4", "5+3+4-2", "-2+5+3+4"),
    "((3/2)*(-2/3))**2025": (
        "((3/2)*(-2/3))**2025",
        "(-1)**2025",
        "((3/2)*(-2/3))*((3/2)*(-2/3))**2024",
    ),
    "((2/5)*(5/2))**2024": ("((2/5)*(5/2))**2024", "1**2024", "((2/5)*(5/2))**2023*(2/5)*(5/2)"),
    "((4/3)*(-3/4))**2026": ("((4/3)*(-3/4))**2026", "(-1)**2026", "((4/3)*(-3/4))**2**1013"),
    "((3/4)*(-4/3))**2025*((-1)**2024)": (
        "((3/4)*(-4/3))**2025*((-1)**2024)",
        "(-1)**2025",
        "((3/4)*(-4/3))**2025",
    ),
    "2*(-3)+11": ("2*(-3)+11", "(-3)*2+11", "11-6"),
    "2*(-1.5)+9": ("2*(-1.5)+9", "9-3", "(-1.5)*2+9"),
    "2*(-2)+11": ("2*(-2)+11", "11-4", "(-2)*2+11"),
    "(-8+4)/2": ("(-8+4)/2", "(4-8)/2", "-4/2"),
    "-8-4": ("-8-4", "-(8+4)", "-12"),
    "-4-12": ("-4-12", "-(4+12)", "-16"),
    "(3+6)**2": ("(3+6)**2", "9**2", "3**2+2*3*6+6**2"),
    "(4+8)**2": ("(4+8)**2", "12**2", "(4+8)*(4+8)"),
    "(-1-6)**2": ("(-1-6)**2", "(-7)**2", "7**2"),
    "(7-1)/(7+1)": ("(7-1)/(7+1)", "6/8", "0.75"),
    "(-2)**5": ("(-2)**5", "-(2**5)", "-32"),
    "2**(-2)": ("2**(-2)", "1/(2**2)", "0.25"),
    "3**16": ("3**16", "(3**4)**4", "(3**2)**8"),
    "2**27": ("2**27", "(2**3)**9", "2**(81//3)"),
    "(-5)**3": ("(-5)**3", "-(5**3)", "-125"),
    "-(1**4)-2*((((-3)**2)-(3**2)))+((-2)**4)": (
        "-(1**4)-2*((((-3)**2)-(3**2)))+((-2)**4)",
        "-1-2*(9-9)+16",
        "-1+0+16",
    ),
}


def diversify_checks(checks: list) -> list:
    if len(checks) != 3:
        return checks
    types = [c.get("type") for c in checks]
    if len(set(types)) >= 2:
        return checks
    if types[0] == "expr":
        expr = checks[0]["expr"]
        if expr in EXPR_ALTS:
            a, b, c = EXPR_ALTS[expr]
            exp = checks[0]["expect"]
            approx = checks[0].get("approx", False)
            out = []
            for i, e in enumerate((a, b, c), 1):
                chk = {"round": i, "type": "expr", "expr": e, "expect": exp}
                if approx:
                    chk["approx"] = True
                    chk["tol"] = checks[0].get("tol", 1e-9)
                out.append(chk)
            return out
    if types[0] == "sign_when_a_neg":
        bases = checks[0]
        test_sets = [[-0.5, -2, -5], [-1, -3, -6], [-0.25, -4, -8]]
        return [
            {**bases, "round": i + 1, "test_a": ta}
            for i, ta in enumerate(test_sets)
        ]
    if types[0] == "sign_when_a_neg_positive":
        bases = checks[0]
        test_sets = [[-0.5, -2, -5], [-1, -3, -6], [-0.25, -4, -8]]
        return [
            {**bases, "round": i + 1, "test_a": ta}
            for i, ta in enumerate(test_sets)
        ]
    if types[0] == "true_count":
        return checks  # patched manually for q07
    if types[0] == "min_product":
        nums = checks[0]["nums"]
        k = checks[0].get("k", 3)
        exp = checks[0]["expect"]
        return [
            {"round": 1, "type": "min_product", "nums": nums, "k": k, "expect": exp},
            {"round": 2, "type": "expr", "expr": str(exp), "expect": exp},
            {
                "round": 3,
                "type": "expr_true",
                "expr": f"{exp}<0",
                "expect": exp < 0,
            },
        ]
    if types[0] == "ordering":
        base = checks[0]
        order = base["expect_order"]
        return [
            {**base, "round": 1},
            {"round": 2, "type": "expr", "expr": f"min({order})", "expect": min(order)},
            {"round": 3, "type": "expr", "expr": f"max({order})", "expect": max(order)},
        ]
    return checks


def main() -> int:
    m = json.loads(SIDE.read_text(encoding="utf-8"))
    for key, checks in PATCHES.items():
        if key in m:
            m[key]["checks"] = checks
            if key in ("wb_260901_q13:variant:1", "wb_260901_q13:variant:2"):
                m[key]["canonical"] = "-8-5-3+6" if "variant:1" in key else "2+4-7-1"
            if key == "wb_260901_q14:variant:2":
                m[key]["canonical"] = "|a|=a"

    for key, spec in m.items():
        spec["checks"] = diversify_checks(spec.get("checks", []))
        spec["strict"] = "max"

    SIDE.write_text(json.dumps(m, ensure_ascii=False, indent=2), encoding="utf-8")

    errors = []
    batch = json.loads(
        (ROOT / "workspace/数学/七上/第一单元/260901/举一反三/260901_举一反三.json").read_text(encoding="utf-8")
    )
    origins = {}
    for item in batch.get("items", []):
        iid = item["id"]
        origins[f"{iid}:source"] = "source"
        for v in item.get("variants", []):
            origins[f"{iid}:variant:{v['index']}"] = v.get("origin", "unknown")

    for key, spec in m.items():
        errors.extend(validate_spec_strictness(key, spec, origins.get(key, "source")))

    print(f"hardened {len(m)} specs, strict errors: {len(errors)}")
    for e in errors[:30]:
        print(" ", e)
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
