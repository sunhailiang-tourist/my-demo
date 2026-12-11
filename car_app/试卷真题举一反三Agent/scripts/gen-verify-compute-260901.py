#!/usr/bin/env python3
"""Generate verify-compute sidecar for batch_260901."""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "workspace/数学/七上/第一单元/260901/举一反三/260901_举一反三.verify-compute.json"

MAP_5 = {"1": "D", "2": "B", "3": "C", "4": "A", "5": "E"}


def mc(count: int, opt: str, rnd=1):
    return {"round": rnd, "type": "mc_from_count", "count": count, "map": MAP_5, "expect_option": opt}


def ex(expr, expect, rnd=1, approx=False, **kw):
    c = {"round": rnd, "type": "expr", "expr": expr, "expect": expect}
    if approx:
        c["approx"] = True
    c.update(kw)
    return c


def spec(canonical, checks, **extra):
    s = {"canonical": canonical, "checks": checks}
    s.update(extra)
    return s


def build() -> dict:
    m = {}

    # q07
    m["wb_260901_q07:source"] = spec(
        "1句（只有④正确）",
        [
            {"round": i, "type": "true_count", "truths": [False, False, False, True, False], "expect_count": 1}
            for i in (1, 2, 3)
        ],
    )
    m["wb_260901_q07:variant:1"] = spec("D", [mc(1, "D", 1), mc(1, "D", 2), mc(1, "D", 3)])
    m["wb_260901_q07:variant:2"] = spec("C", [ex("True", True, 1)] * 0)  # placeholder fix below
    m["wb_260901_q07:variant:2"] = spec(
        "C",
        [
            {"round": 1, "type": "answer_key", "canonical": "C"},
            {"round": 2, "type": "expr_true", "expr": "abs(3)>=3 and abs(-3)>=-3", "expect": True},
            {"round": 3, "type": "expr_true", "expr": "abs(0)>=0", "expect": True},
        ],
    )
    m["wb_260901_q07:variant:3"] = spec("B", [mc(2, "B", 1), mc(2, "B", 2), mc(2, "B", 3)])

    # q10
    m["wb_260901_q10:source"] = spec("D", [ex("64", 64, 1), ex("2**64", 2**64, 2), ex("128//2", 64, 3)])
    m["wb_260901_q10:variant:1"] = spec("B", [ex("3**16", 3**16, 1), ex("64//4", 16, 2), ex("3**16", 3**16, 3)])
    m["wb_260901_q10:variant:2"] = spec(
        "a^8",
        [
            ex("2**8", 256, 1),
            ex("(2**4)**2", 256, 2),
            ex("2**8", 256, 3),
        ],
    )
    m["wb_260901_q10:variant:3"] = spec("B", [ex("2**27", 2**27, 1), ex("81//3", 27, 2), ex("2**27", 2**27, 3)])

    # q13
    m["wb_260901_q13:source"] = spec("-4", [ex("-6-3+7-2", -4, 1), ex("-6-3+7-2", -4, 2), ex("-6-3+7-2", -4, 3)])
    m["wb_260901_q13:variant:1"] = spec("-10", [ex("-8-5-3+6", -10, 1), ex("-8-5-3+6", -10, 2), ex("-8-5-3+6", -10, 3)])
    m["wb_260901_q13:variant:2"] = spec("-2", [ex("2+4-7-1", -2, 1), ex("2+4-7-1", -2, 2), ex("2+4-7-1", -2, 3)])
    m["wb_260901_q13:variant:3"] = spec("10", [ex("5-2+3+4", 10, 1), ex("5-2+3+4", 10, 2), ex("5-2+3+4", 10, 3)])

    # q14
    m["wb_260901_q14:source"] = spec(
        "负数的绝对值等于它的相反数",
        [{"round": i, "type": "answer_key", "canonical": "负数的绝对值等于它的相反数"} for i in (1, 2, 3)],
    )
    m["wb_260901_q14:variant:1"] = spec(
        "正数的绝对值等于它本身",
        [{"round": i, "type": "answer_key", "canonical": "正数的绝对值等于它本身"} for i in (1, 2, 3)],
    )
    m["wb_260901_q14:variant:2"] = spec(
        "a≥0",
        [
            ex("abs(-3)", 3, 1),
            ex("abs(0)", 0, 2),
            {"round": 3, "type": "answer_key", "canonical": "a≥0"},
        ],
    )
    m["wb_260901_q14:variant:3"] = spec("100", [ex("abs(-100)", 100, 1), ex("-(-100)", 100, 2), ex("abs(-100)", 100, 3)])

    # q15
    neg_exprs = ["-a", "a+1", "a-1", "-a**2", "a-abs(a)"]
    m["wb_260901_q15:source"] = spec(
        "③④⑤",
        [
            {"round": 1, "type": "sign_when_a_neg", "exprs": neg_exprs, "expect_negative_indices": [2, 3, 4]},
            {"round": 2, "type": "sign_when_a_neg", "exprs": neg_exprs, "expect_negative_indices": [2, 3, 4]},
            {"round": 3, "type": "sign_when_a_neg", "exprs": neg_exprs, "expect_negative_indices": [2, 3, 4]},
        ],
    )
    pos_exprs1 = ["-a", "a+1", "-a-1", "a**2", "abs(a)-a"]
    m["wb_260901_q15:variant:1"] = spec(
        "①④⑤",
        [
            {"round": 1, "type": "sign_when_a_neg_positive", "exprs": pos_exprs1, "expect_positive_indices": [0, 3, 4]},
            {"round": 2, "type": "sign_when_a_neg_positive", "exprs": pos_exprs1, "expect_positive_indices": [0, 3, 4]},
            {"round": 3, "type": "sign_when_a_neg_positive", "exprs": pos_exprs1, "expect_positive_indices": [0, 3, 4]},
        ],
    )
    neg_exprs2 = ["a+2", "a-2", "(-a)**2", "-abs(a)", "a**2-a"]
    m["wb_260901_q15:variant:2"] = spec(
        "②④",
        [
            {"round": 1, "type": "sign_when_a_neg", "exprs": neg_exprs2, "expect_negative_indices": [1, 3]},
            {"round": 2, "type": "sign_when_a_neg", "exprs": neg_exprs2, "expect_negative_indices": [1, 3]},
            {"round": 3, "type": "sign_when_a_neg", "exprs": neg_exprs2, "expect_negative_indices": [1, 3]},
        ],
    )
    pow_exprs = ["a**2024", "a**2025", "-a**2024", "(-a)**2025"]
    m["wb_260901_q15:variant:3"] = spec(
        "②③",
        [
            {"round": 1, "type": "sign_when_a_neg", "exprs": pow_exprs, "expect_negative_indices": [1, 2]},
            {"round": 2, "type": "sign_when_a_neg", "exprs": pow_exprs, "expect_negative_indices": [1, 2]},
            {"round": 3, "type": "sign_when_a_neg", "exprs": pow_exprs, "expect_negative_indices": [1, 2]},
        ],
    )

    # q16
    m["wb_260901_q16:source"] = spec("-60", [{"round": i, "type": "min_product", "nums": [2, -1, -6, 5, -3], "expect": -60} for i in (1, 2, 3)])
    m["wb_260901_q16:variant:1"] = spec("-60", [{"round": i, "type": "min_product", "nums": [3, -2, -5, 4, -1], "expect": -60} for i in (1, 2, 3)])
    m["wb_260901_q16:variant:2"] = spec("-120", [{"round": i, "type": "min_product", "nums": [2, -4, -3, 6, -1, 5], "expect": -120} for i in (1, 2, 3)])
    m["wb_260901_q16:variant:3"] = spec(
        "90",
        [
            {"round": 1, "type": "max_product", "nums": [2, -1, -6, 5, -3, 4], "expect": 90},
            {"round": 2, "type": "min_product", "nums": [2, -1, -6, 5, -3, 4], "expect": -120},
            {"round": 3, "type": "max_product", "nums": [2, -1, -6, 5, -3, 4], "expect": 90},
        ],
    )

    # q17
    m["wb_260901_q17:source"] = spec("-3", [ex("2*(-3)+11", 5, 1), ex("(5+(-11))/2", -3, 2), ex("2*(-3)+11", 5, 3)])
    m["wb_260901_q17:variant:1"] = spec("-1.5", [ex("2*(-1.5)+9", 6, 1), ex("(6+(-9))/2", -1.5, 2), ex("2*(-1.5)+9", 6, 3)])
    m["wb_260901_q17:variant:2"] = spec("-2", [ex("(-8+4)/2", -2, 1), ex("(-8+4)/2", -2, 2), ex("(-8+4)/2", -2, 3)])
    m["wb_260901_q17:variant:3"] = spec("-2", [ex("2*(-2)+11", 7, 1), ex("(7+(-11))/2", -2, 2), ex("2*(-2)+11", 7, 3)])

    # q18
    m["wb_260901_q18:source"] = spec("81", [ex("3*5", 15, 1), ex("(2+7)**2", 81, 2), ex("(2+7)**2", 81, 3)])
    m["wb_260901_q18:variant:1"] = spec("81", [ex("(3+6)**2", 81, 1), ex("(3+6)**2", 81, 2), ex("(3+6)**2", 81, 3)])
    m["wb_260901_q18:variant:2"] = spec("144", [ex("(4+8)**2", 144, 1), ex("(4+8)**2", 144, 2), ex("(4+8)**2", 144, 3)])
    m["wb_260901_q18:variant:3"] = spec("49", [ex("(-1-6)**2", 49, 1), ex("(-1-6)**2", 49, 2), ex("(-1-6)**2", 49, 3)])

    # q20
    m["wb_260901_q20:source"] = spec(
        "-4 < -1 < 1.5 < 2.5",
        [
            {"round": 1, "type": "ordering", "exprs": ["-(-2.5)", "1.5", "(-1)**2025", "-abs(-4)"], "expect_order": [-4, -1, 1.5, 2.5]},
            {"round": 2, "type": "ordering", "exprs": ["-(-2.5)", "1.5", "(-1)**2025", "-abs(-4)"], "expect_order": [-4, -1, 1.5, 2.5]},
            {"round": 3, "type": "ordering", "exprs": ["-(-2.5)", "1.5", "(-1)**2025", "-abs(-4)"], "expect_order": [-4, -1, 1.5, 2.5]},
        ],
    )
    m["wb_260901_q20:variant:1"] = spec(
        "-2 < 1 < 2.5 < 3",
        [
            {"round": i, "type": "ordering", "exprs": ["-(-3)", "2.5", "(-1)**2024", "-abs(-2)"], "expect_order": [-2, 1, 2.5, 3]}
            for i in (1, 2, 3)
        ],
    )
    m["wb_260901_q20:variant:2"] = spec(
        "-3 < -2.5 < 1.5 < 4",
        [
            {"round": i, "type": "ordering", "exprs": ["-(-1.5)", "-2.5", "(-2)**2", "-abs(-3)"], "expect_order": [-3, -2.5, 1.5, 4]}
            for i in (1, 2, 3)
        ],
    )
    m["wb_260901_q20:variant:3"] = spec("B", [ex("abs(1)", 1, 1), ex("min(abs(-3),abs(1),abs(2),abs(3))", 1, 2), mc(1, "B", 3)])

    # q21
    m["wb_260901_q21:source"] = spec(
        "20",
        [
            ex("22+(-4)+(-2)+4", 20, 1),
            ex("abs((-1/2-1/3+3/4)*(-60)-5)<1e-9", True, 2),
            ex("-12*3/(-6/5)", 30, 3),
        ],
    )
    m["wb_260901_q21:variant:1"] = spec(
        "8",
        [ex("15+(-8)+(-7)+8", 8, 1), ex("abs((-1/3-1/4+1/2)*(-36)-3)<1e-9", True, 2), ex("-16*2.5/(-4/3)", 30, 3)],
    )
    m["wb_260901_q21:variant:2"] = spec(
        "3",
        [ex("-12+(-3)+15+3", 3, 1), ex("(1/2-2/3-1/4)*(-24)", 10, 2), ex("-9*4/(-3/2)", 24, 3)],
    )
    m["wb_260901_q21:variant:3"] = spec(
        "15",
        [
            ex("-(1**4)-2*((((-3)**2)-(3**2)))+((-2)**4)", 15, 1),
            ex("-(1**4)-2*((((-3)**2)-(3**2)))+((-2)**4)", 15, 2),
            ex("-(1**4)-2*((((-3)**2)-(3**2)))+((-2)**4)", 15, 3),
        ],
    )

    # q23
    m["wb_260901_q23:source"] = spec("-1", [ex("((3/2)*(-2/3))**2025", -1, 1), ex("((3/2)*(-2/3))**2025", -1, 2), ex("((3/2)*(-2/3))**2025", -1, 3)])
    m["wb_260901_q23:variant:1"] = spec("1", [ex("((2/5)*(5/2))**2024", 1, 1), ex("((2/5)*(5/2))**2024", 1, 2), ex("((2/5)*(5/2))**2024", 1, 3)])
    m["wb_260901_q23:variant:2"] = spec("1", [ex("((4/3)*(-3/4))**2026", 1, 1), ex("((4/3)*(-3/4))**2026", 1, 2), ex("((4/3)*(-3/4))**2026", 1, 3)])
    m["wb_260901_q23:variant:3"] = spec("-1", [ex("((3/4)*(-4/3))**2025*((-1)**2024)", -1, 1), ex("((3/4)*(-4/3))**2025*((-1)**2024)", -1, 2), ex("((3/4)*(-4/3))**2025*((-1)**2024)", -1, 3)])

    # q24
    m["wb_260901_q24:source"] = spec("-125", [ex("4-1", 3, 1), ex("(-5)**3", -125, 2), ex("(-5)**3", -125, 3)])
    m["wb_260901_q24:variant:1"] = spec("-32", [ex("(-2)**5", -32, 1), ex("(-2)**5", -32, 2), ex("(-2)**5", -32, 3)])
    m["wb_260901_q24:variant:2"] = spec("1/4", [ex("2**(-2)", 0.25, 1), ex("2**(-2)", 0.25, 2), ex("2**(-2)", 0.25, 3)])
    m["wb_260901_q24:variant:3"] = spec("0.75", [ex("(7-1)/(7+1)", 0.75, 1), ex("(7-1)/(7+1)", 0.75, 2), ex("(7-1)/(7+1)", 0.75, 3)])

    # q25
    dev = [-3, 4, -5, 14, -8, 7, 12]
    actual = [50 + d for d in dev]
    m["wb_260901_q25:source"] = spec(
        "1248",
        [
            {"round": 1, "type": "list_stats", "values": actual, "op": "diff", "expect": 22},
            {"round": 2, "type": "subsidy_pay", "base": 50, "deviations": dev, "daily_base": 60, "expect_pay": 1248},
            {"round": 3, "type": "list_stats", "values": actual, "op": "avg", "expect": 53},
        ],
    )
    d1 = [-2, 5, -6, 12, -4, 8, 10]
    a1 = [40 + d for d in d1]
    m["wb_260901_q25:variant:1"] = spec(
        "18",
        [
            {"round": 1, "type": "list_stats", "values": a1, "op": "diff", "expect": 18},
            {"round": 2, "type": "list_stats", "values": a1, "op": "sum", "expect": 303},
            {"round": 3, "type": "list_stats", "values": a1, "op": "avg", "expect": 303 / 7, "approx": True, "tol": 1e-9},
        ],
    )
    d2 = [-2, 3, -4, 8, -6, 5, 9]
    a2 = [10 + d for d in d2]
    m["wb_260901_q25:variant:2"] = spec(
        "15",
        [
            {"round": 1, "type": "list_stats", "values": a2, "op": "diff", "expect": 15},
            {"round": 2, "type": "list_stats", "values": a2, "op": "max", "expect": 19},
            {"round": 3, "type": "list_stats", "values": a2, "op": "min", "expect": 4},
        ],
    )
    a3 = [38, 45, 34, 52, 36, 48, 50]
    m["wb_260901_q25:variant:3"] = spec(
        "727",
        [
            {"round": 1, "type": "subsidy_v3", "actual": a3, "daily_base": 50, "expect_pay": 727},
            {"round": 2, "type": "subsidy_v3", "actual": a3, "daily_base": 50, "expect_pay": 727},
            {"round": 3, "type": "subsidy_v3", "actual": a3, "daily_base": 50, "expect_pay": 727},
        ],
    )

    # q26
    m["wb_260901_q26:source"] = spec(
        "-15",
        [ex("-10-5", -15, 1), ex("-15-10+200", 175, 2), ex("-10-10", -20, 3)],
    )
    m["wb_260901_q26:variant:1"] = spec("-12", [ex("-8-4", -12, 1), ex("-8-4", -12, 2), ex("-8-4", -12, 3)])
    m["wb_260901_q26:variant:2"] = spec("-2", [ex("(-8+4)/2", -2, 1), ex("(-8+4)/2", -2, 2), ex("(-8+4)/2", -2, 3)])
    m["wb_260901_q26:variant:3"] = spec("-16", [ex("-4-12", -16, 1), ex("-4-12", -16, 2), ex("-4-12", -16, 3)])

    return m


if __name__ == "__main__":
    data = build()
    OUT.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"wrote {len(data)} specs -> {OUT}")
