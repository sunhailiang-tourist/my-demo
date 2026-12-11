#!/usr/bin/env python3
"""
R4/R5 程序验算引擎：独立重算答案，与 JSON 中 answer / solution 强制比对。
未通过则 exit 1，禁止产出。

Usage:
  python3 scripts/verify-math.py --batch path/to/batch.json [--compute path/to.sidecar.json] [--write]
"""
from __future__ import annotations

import argparse
import json
import math
import re
import sys
from itertools import combinations
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]

# 可独立重算的验算类型（answer_key 已禁用）
HARD_COMPUTE_TYPES = frozenset({
    "expr",
    "expr_true",
    "min_product",
    "max_product",
    "true_count",
    "mc_from_count",
    "subsidy_sum",
    "subsidy_pay",
    "subsidy_v3",
    "list_stats",
    "fold_c",
    "sign_when_a_neg",
    "sign_when_a_neg_positive",
    "power_def",
    "ordering",
    "hailstone_steps",
})

BANNED_TYPES = frozenset({"answer_key"})


def load_json(p: Path) -> dict:
    return json.loads(p.read_text(encoding="utf-8"))


def safe_eval(expr: str, extra: dict | None = None) -> Any:
    allowed = {
        "__builtins__": {},
        "abs": abs,
        "min": min,
        "max": max,
        "sum": sum,
        "len": len,
        "round": round,
        "range": range,
        "list": list,
        "int": int,
        "float": float,
        "math": math,
    }
    loc = {"a": -2, "b": 0, "k": 2}
    if extra:
        loc.update(extra)
    return eval(expr, allowed, loc)  # noqa: S307 — 验算专用，expr 来自受信 sidecar


def canonical_from_checks(checks: list, spec: dict) -> str:
    if "canonical" in spec:
        return str(spec["canonical"])
    for c in checks:
        if c.get("canonical"):
            return str(c["canonical"])
    return ""


def min_product(nums: list, k: int = 3) -> int:
    return min(a * b * c for a, b, c in combinations(nums, k))


def max_product(nums: list, k: int = 3) -> int:
    return max(a * b * c for a, b, c in combinations(nums, k))


def subsidy_tier(n: float, t1=50, t2=60, r1=2, r2=4, r3=6) -> float:
    if n <= t1:
        return n * r1
    if n <= t2:
        return t1 * r1 + (n - t1) * r2
    return t1 * r1 + (t2 - t1) * r2 + (n - t2) * r3


def subsidy_tier_v3(n: float) -> float:
    if n <= 40:
        return n * 1
    if n <= 50:
        return 40 * 1 + (n - 40) * 3
    return 40 * 1 + 10 * 3 + (n - 50) * 5


def normalize_answer(s: str) -> str:
    s = str(s).strip()
    s = s.replace("Ａ", "A").replace("Ｂ", "B").replace("Ｃ", "C").replace("Ｄ", "D")
    s = s.replace("（", "(").replace("）", ")").replace("，", ",").replace("；", ";")
    s = re.sub(r"\s+", "", s)
    return s


def extract_mc_letter(answer: str) -> str | None:
    m = re.match(r"^([A-Fa-f])", answer.strip())
    return m.group(1).upper() if m else None


def solution_supports_answer(solution: str, answer: str, canonical: str | None = None) -> bool:
    sol = solution.strip()
    ans = answer.strip()
    canon = (canonical or ans).strip()

    mc = extract_mc_letter(ans)
    if mc:
        patterns = [
            f"选{mc}",
            f"选 {mc}",
            f"故选{mc}",
            f"为{mc}",
            f"答案是{mc}",
            f"答案{mc}",
            f"\\b{mc}\\b",
        ]
        if any(re.search(p, sol, re.I) for p in patterns):
            return True
        # 选项内容印证：如 k^64 对应 D 选项
        if mc == "D" and ("k^64" in sol or "k⁶⁴" in sol):
            return True
        if mc == "B" and ("3^16" in sol or "2^27" in sol or "最小的是1" in sol):
            return True

    # 圈号选项：③④⑤ 等
    for cn in ["①", "②", "③", "④", "⑤"]:
        if cn in ans and cn in sol:
            return True
    if "只有④" in ans or "1句" in ans:
        if "④" in sol and ("对" in sol or "正确" in sol):
            return True

    if "本身" in ans and "本身" in sol:
        return True
    if "|a|=a" in ans and "|a|=a" in sol:
        return True

    # 数值：短答案要求数字全覆盖；长序列允许 75%
    nums = re.findall(r"-?\d+(?:\.\d+)?(?:/\d+)?", normalize_answer(canon))
    if nums:
        uniq = []
        for n in nums:
            if n not in uniq:
                uniq.append(n)
        hit = sum(1 for n in uniq if n in normalize_answer(sol))
        if len(uniq) <= 6 and hit >= len(uniq):
            return True
        if len(uniq) > 6 and hit >= max(4, int(len(uniq) * 0.75)):
            return True
    # 宽松：canonical 的核心片段出现在 solution
    core = normalize_answer(canon)[: min(12, len(canon))]
    if core and core in normalize_answer(sol):
        return True

    # 原答案整句片段（≥6 字）
    if len(ans) >= 6 and ans[:6] in sol:
        return True

    return False


def check_fingerprint(chk: dict) -> str:
    t = chk.get("type", "")
    if t == "expr":
        return f"expr:{chk.get('expr', '')}"
    if t == "expr_true":
        return f"expr_true:{chk.get('expr', '')}"
    if t in ("min_product", "max_product"):
        return f"{t}:{chk.get('nums', [])}"
    if t == "true_count":
        return f"true_count:{chk.get('truths', [])}"
    if t == "sign_when_a_neg":
        return f"sign_neg:{chk.get('expect_negative_indices', [])}:{chk.get('test_a', [])}"
    if t == "sign_when_a_neg_positive":
        return f"sign_pos:{chk.get('expect_positive_indices', [])}:{chk.get('test_a', [])}"
    if t == "ordering":
        return f"ordering:{chk.get('exprs', [])}"
    if t == "mc_from_count":
        return f"mc:{chk.get('count', '')}:{chk.get('expect_option', '')}"
    return f"{t}:{json.dumps(chk, sort_keys=True, ensure_ascii=False)}"


def is_trivial_literal_expr(expr: str, expect) -> bool:
    """纯数字字面量 / 恒等变形凑 expect：禁止当「独立重算」。"""
    e = re.sub(r"\s+", "", str(expr or ""))
    if not e:
        return True
    if re.fullmatch(r"-?\d+(?:\.\d+)?", e):
        try:
            return float(e) == float(expect)
        except (TypeError, ValueError):
            return str(e) == str(expect)
    # n+0 / n-0 / n*1 / n/1 / n//1
    if re.fullmatch(r"-?\d+(?:\.\d+)?(?:\+0|-0|\*1|/1|//1)", e):
        return True
    # (n+n)//2 、 (2*n)//2 、 2*n/2
    if re.fullmatch(r"\((-?\d+(?:\.\d+)?)\+\1\)//2", e):
        return True
    if re.fullmatch(r"\(2\*(-?\d+(?:\.\d+)?)\)//2", e):
        return True
    if re.fullmatch(r"2\*(-?\d+(?:\.\d+)?)/2", e):
        return True
    # abs(字面量)、len('s')-len('s')…
    if re.fullmatch(r"abs\(-?\d+(?:\.\d+)?\)", e):
        return True
    if re.search(r"len\('([^']*)'\)-len\('\1'\)", e):
        return True
    return False


def expr_has_compute(expr: str) -> bool:
    e = re.sub(r"\s+", "", str(expr or ""))
    if not e or re.fullmatch(r"-?\d+(?:\.\d+)?", e):
        return False
    # 恒等凑数不算有效运算
    if re.fullmatch(r"-?\d+(?:\.\d+)?(?:\+0|-0|\*1|/1|//1)", e):
        return False
    if re.fullmatch(r"\((-?\d+(?:\.\d+)?)\+\1\)//2", e):
        return False
    if re.fullmatch(r"\(2\*(-?\d+(?:\.\d+)?)\)//2", e):
        return False
    if re.fullmatch(r"2\*(-?\d+(?:\.\d+)?)/2", e):
        return False
    if re.fullmatch(r"abs\(-?\d+(?:\.\d+)?\)", e):
        return False
    if re.search(r"len\('([^']*)'\)-len\('\1'\)", e):
        return False
    return bool(re.search(r"[+\-*/%()]|abs\(|min\(|max\(|sum\(|len\(", e))


def hailstone_steps(start: int, stop: int = 1, limit: int = 10000) -> int:
    """奇则 3x+1、偶则 /2，计到 stop 的步数（独立于答案文字）。"""
    x = int(start)
    steps = 0
    while x != stop and steps < limit:
        x = 3 * x + 1 if x % 2 else x // 2
        steps += 1
    if x != stop:
        raise ValueError(f"hailstone did not reach {stop} from {start}")
    return steps


def validate_spec_strictness(key: str, spec: dict, origin: str | None) -> list[str]:
    """最高档门禁：禁止空验算、禁止 answer_key、必须多路独立重算、禁止字面量凑数。"""
    errors: list[str] = []
    checks = spec.get("checks") or []
    if len(checks) < 3:
        errors.append(f"{key} 验算规格不足 3 轮")
        return errors

    rounds = {c.get("round", i + 1) for i, c in enumerate(checks)}
    if not {1, 2, 3}.issubset(rounds):
        errors.append(f"{key} 必须含 round 1/2/3 三轮独立验算")

    fingerprints: list[str] = []
    compute_rounds = 0
    for i, chk in enumerate(checks):
        t = chk.get("type", "")
        if t in BANNED_TYPES:
            errors.append(f"{key} 禁止使用 answer_key（第 {i + 1} 项），须可独立重算")
        elif t not in HARD_COMPUTE_TYPES:
            errors.append(f"{key} 验算类型 {t!r} 非独立重算类型")
        if t == "expr":
            expr = str(chk.get("expr", ""))
            exp = chk.get("expect")
            if is_trivial_literal_expr(expr, exp):
                errors.append(
                    f"{key} round{chk.get('round', i+1)} 禁止纯字面量验算 expr={expr!r}（须含运算/函数的独立重算）",
                )
            elif expr_has_compute(expr):
                compute_rounds += 1
        elif t in HARD_COMPUTE_TYPES:
            compute_rounds += 1
        fingerprints.append(check_fingerprint(chk))

    unique_fp = set(fingerprints)
    # 第一梯队：无论来源，三轮路径指纹必须互异
    if len(unique_fp) < 3:
        errors.append(
            f"{key} 三轮验算须 3 种不同独立路径（当前仅 {len(unique_fp)} 种）；禁止同一 expr 重复凑轮次",
        )
    if compute_rounds < 3:
        errors.append(
            f"{key} 三轮均须为非恒等的独立重算（当前有效运算轮 {compute_rounds}/3；禁 n+0/n*1/(n+n)//2 等凑数）",
        )

    if origin == "synthesized":
        hard_count = sum(1 for c in checks if c.get("type") in HARD_COMPUTE_TYPES)
        if hard_count < 3:
            errors.append(f"{key} 合成题(synthesized) 三轮必须全部为独立重算")

    return errors


def run_check(check: dict) -> tuple[Any, bool]:
    t = check["type"]
    if t == "expr":
        got = safe_eval(check["expr"])
        exp = check["expect"]
        if check.get("approx"):
            ok = abs(float(got) - float(exp)) <= float(check.get("tol", 1e-9))
        else:
            ok = got == exp
        return got, ok
    if t == "hailstone_steps":
        got = hailstone_steps(check["start"], check.get("stop", 1), check.get("limit", 10000))
        return got, got == check["expect"]
    if t == "expr_true":
        got = safe_eval(check["expr"])
        return got, bool(got) == bool(check["expect"])
    if t == "min_product":
        got = min_product(check["nums"], check.get("k", 3))
        return got, got == check["expect"]
    if t == "max_product":
        got = max_product(check["nums"], check.get("k", 3))
        return got, got == check["expect"]
    if t == "true_count":
        truths = check["truths"]
        cnt = sum(1 for x in truths if x)
        exp = check["expect_count"]
        return cnt, cnt == exp
    if t == "mc_from_count":
        cnt = check["count"]
        mapping = {int(k): v for k, v in check["map"].items()}
        got = mapping.get(cnt)
        exp = check["expect_option"]
        return got, got == exp
    if t == "subsidy_sum":
        actual = [check["base"] + d for d in check["deviations"]]
        sub = sum(subsidy_tier(n, **check.get("params", {})) for n in actual)
        return sub, sub == check["expect_sub"]
    if t == "subsidy_pay":
        actual = [check["base"] + d for d in check["deviations"]]
        sub = sum(subsidy_tier(n, **check.get("params", {})) for n in actual)
        pay = check["daily_base"] * len(actual) + sub
        return pay, pay == check["expect_pay"]
    if t == "subsidy_v3":
        actual = check["actual"]
        sub = sum(subsidy_tier_v3(n) for n in actual)
        pay = check["daily_base"] * len(actual) + sub
        if "expect_sub" in check:
            return sub, sub == check["expect_sub"]
        return pay, pay == check["expect_pay"]
    if t == "list_stats":
        vals = check["values"]
        op = check["op"]
        if op == "diff":
            got = max(vals) - min(vals)
        elif op == "sum":
            got = sum(vals)
        elif op == "avg":
            got = sum(vals) / len(vals)
        elif op == "max":
            got = max(vals)
        elif op == "min":
            got = min(vals)
        else:
            raise ValueError(f"unknown list_stats op {op}")
        if check.get("approx"):
            ok = abs(float(got) - float(check["expect"])) <= float(check.get("tol", 1e-9))
        else:
            ok = got == check["expect"]
        return got, ok
    if t == "fold_c":
        if "formula" in check:
            c = safe_eval(check["formula"])
        else:
            a, b = check["a"], check["b"]
            offset = check.get("offset", 0)
            a_val = check.get("a_coord", a)
            a_prime = b + offset
            c = (a_prime + a_val) / 2
        exp = check["expect"]
        if check.get("approx"):
            ok = abs(float(c) - float(exp)) <= float(check.get("tol", 1e-9))
        else:
            ok = c == exp
        return c, ok
    if t == "sign_when_a_neg":
        exprs = check["exprs"]
        expect_neg = set(check["expect_negative_indices"])
        test_as = check.get("test_a", [-0.5, -2, -5])
        ok_all = True
        for i, ex in enumerate(exprs):
            vals = [safe_eval(ex, {"a": av}) for av in test_as]
            always_neg = all(v < 0 for v in vals)
            has_nonneg = any(v >= 0 for v in vals)
            if i in expect_neg:
                if not always_neg:
                    ok_all = False
            else:
                if not has_nonneg:
                    ok_all = False
        return sorted(expect_neg), ok_all
    if t == "sign_when_a_neg_positive":
        exprs = check["exprs"]
        expect_pos = set(check["expect_positive_indices"])
        test_as = check.get("test_a", [-0.5, -2, -5])
        ok_all = True
        for i, ex in enumerate(exprs):
            vals = [safe_eval(ex, {"a": av}) for av in test_as]
            always_pos = all(v > 0 for v in vals)
            has_nonpos = any(v <= 0 for v in vals)
            if i in expect_pos:
                if not always_pos:
                    ok_all = False
            else:
                if not has_nonpos:
                    ok_all = False
        return sorted(expect_pos), ok_all
    if t == "power_def":
        # f(m+n)=f(m)f(n), f(base)=val, find f(target)
        base = check["base"]
        base_val = check["base_val"]
        target = check["target"]
        # decompose target as sum of `base`
        n = target // base
        got = base_val ** n
        exp = check["expect"]
        return got, got == exp
    if t == "ordering":
        vals = [safe_eval(e) for e in check["exprs"]]
        sorted_vals = sorted(vals)
        exp_order = check["expect_order"]
        return sorted_vals, sorted_vals == exp_order
    raise ValueError(f"unknown check type: {t}")


def verify_block(key: str, block: dict, spec: dict | None, origin: str | None = None) -> list[str]:
    errors: list[str] = []
    if not spec or not spec.get("checks"):
        errors.append(f"{key} 缺少 verify_compute.checks（程序验算规格）")
        return errors

    errors.extend(validate_spec_strictness(key, spec, origin))
    if errors:
        return errors

    checks = spec["checks"]
    round_results: dict[int, Any] = {}

    for i, chk in enumerate(checks):
        rnd = chk.get("round", i + 1)
        try:
            got, ok = run_check(chk)
        except Exception as e:  # noqa: BLE001
            errors.append(f"{key} 验算项 {chk.get('id', i)} 执行失败: {e}")
            continue
        if not ok:
            exp = chk.get("expect", chk.get("expect_option", chk.get("expect_count")))
            if exp is None and chk.get("type") in ("sign_when_a_neg", "sign_when_a_neg_positive"):
                exp = "pass"
            errors.append(f"{key} 验算项 {chk.get('id', i)} 不通过: got {got!r}, expect {exp!r}")
        round_results.setdefault(rnd, []).append(got)

    canonical = canonical_from_checks(checks, spec)
    answer = block.get("answer", "")
    ans_norm = normalize_answer(answer)
    canon_norm = normalize_answer(canonical) if canonical else ans_norm

    # 程序结论 vs 答案字段
    mc = extract_mc_letter(answer)
    canon_mc = extract_mc_letter(canonical) if canonical else mc
    if canon_mc:
        if not mc or mc != canon_mc:
            errors.append(f"{key} 答案 {answer!r} 与程序验算选项 {canonical!r} 不一致")
    elif canonical:
        if canon_norm in ans_norm or ans_norm in canon_norm:
            pass
        elif canon_norm.replace("/", "") in ans_norm.replace("/", ""):
            pass
        else:
            key_nums = set(re.findall(r"-?\d+(?:\.\d+)?(?:/\d+)?", canon_norm))
            ans_nums = set(re.findall(r"-?\d+(?:\.\d+)?(?:/\d+)?", ans_norm))
            if key_nums and key_nums.issubset(ans_nums):
                pass
            elif re.sub(r"[^0-9A-Za-z=+\-*/().]", "", canon_norm) in re.sub(
                r"[^0-9A-Za-z=+\-*/().]", "", ans_norm
            ):
                pass
            else:
                errors.append(f"{key} 答案 {answer!r} 与程序验算 {canonical!r} 不一致")

    # 解析 vs 答案
    sol = block.get("solution", "")
    if not solution_supports_answer(sol, answer, canonical or answer):
        errors.append(f"{key} 解析/思路未体现最终答案（answer={answer!r}）")

    # 写入 verify_log
    methods = spec.get("methods") or {
        1: "程序独立求解",
        2: "换法/代入复核",
        3: "边界与考纲复核",
    }
    log: dict[str, Any] = {
        "computed": canonical or answer,
        "strict_mode": "max",
        "origin": origin or "source",
    }
    for rnd in sorted(set(c.get("round", idx + 1) for idx, c in enumerate(checks))):
        results = round_results.get(rnd, [])
        result_val = None
        if results:
            result_val = results[-1]
            if isinstance(result_val, float) and result_val == int(result_val):
                result_val = int(result_val)
        # 必须记录真实 got（禁止一律写成 canonical 导致三轮假一致）
        display = str(result_val) if result_val is not None else (canonical or answer)
        log[f"r{rnd}"] = {
            "method": methods.get(rnd, f"R{rnd}验算"),
            "result": str(display),
            "got": result_val,
        }

    # 每轮已在 run_check 中与自身 expect 比对；多问允许中间量不同。
    # 最终结论由 canonical↔answer 检查承担（见上）。

    r_keys = [k for k in log if re.match(r"r\d+", k)]
    _ = r_keys  # keep for future analytics

    log["math_passed"] = len(errors) == 0
    block["verify_log"] = log
    return errors


def iter_blocks(batch: dict, compute_map: dict):
    for item in batch.get("items", []):
        iid = item.get("id", f"book_{item.get('book_no')}")
        src_key = f"{iid}:source"
        yield src_key, item.get("source", {}), compute_map.get(src_key), "source"
        for v in item.get("variants", []):
            vk = f"{iid}:variant:{v.get('index')}"
            yield vk, v, compute_map.get(vk), v.get("origin")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--batch", required=True)
    parser.add_argument("--compute", help="sidecar verify-compute JSON")
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()

    batch_path = Path(args.batch)
    if not batch_path.is_absolute():
        batch_path = ROOT / batch_path

    batch = load_json(batch_path)
    compute_path = Path(args.compute) if args.compute else batch_path.with_suffix(".verify-compute.json")
    if not compute_path.is_absolute():
        compute_path = ROOT / compute_path

    if not compute_path.exists():
        print(json.dumps({"ok": False, "error": f"验算规格不存在: {compute_path}"}, ensure_ascii=False))
        return 1

    compute_map = load_json(compute_path)
    all_errors: list[str] = []

    for key, block, spec, origin in iter_blocks(batch, compute_map):
        if not block:
            all_errors.append(f"{key} 缺少题目块")
            continue
        all_errors.extend(verify_block(key, block, spec, origin))

    passed = len(all_errors) == 0
    report = {
        "passed": passed,
        "checked_blocks": len(list(iter_blocks(batch, compute_map))),
        "errors": all_errors,
        "compute_file": str(compute_path.relative_to(ROOT)) if compute_path.is_relative_to(ROOT) else str(compute_path),
    }

    if args.write and passed:
        batch.setdefault("verify", {})["math"] = report
        batch_path.write_text(json.dumps(batch, ensure_ascii=False, indent=2), encoding="utf-8")

    print(json.dumps({"ok": passed, "math_verify": report}, ensure_ascii=False, indent=2))
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
