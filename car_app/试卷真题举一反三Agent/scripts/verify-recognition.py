#!/usr/bin/env python3
"""
原卷识别绝对门禁（一步到位最强可证伪）

对每道原题：
1) 必须绑定错题资产（图片/PDF）
2) 双通道：PDF 文本层 + 工作区光栅 OCR（tesseract chi_sim+eng）
3) 与 source.stem 做锚定交叉证伪（不以答案数字强绑原卷）
4) 同 PDF 页 OCR 结果缓存，避免重复识别
5) 未过 → 禁止进入后续出题门禁

Usage:
  /tmp/figvenv/bin/python scripts/verify-recognition.py --batch .../xx_举一反三.json [--write]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
from datetime import datetime, timezone
from pathlib import Path

try:
    import pymupdf
except ImportError:  # pragma: no cover
    pymupdf = None

ROOT = Path(__file__).resolve().parents[1]
TESSERACT = "/opt/homebrew/bin/tesseract"
WORK = ROOT / "_tmp" / "recog_work"
CACHE = WORK / "ocr_cache"
SCHEMA = "juyifan-source-recog/v1"

MIN_OCR_CHARS = 40
MIN_ANCHOR_HIT = 0.55
MIN_ANCHORS = 3
MIN_NUM_HIT = 0.5  # 仅针对题干中「有辨识度」的数字

STOP = {
    "一个",
    "进行",
    "计算",
    "结果",
    "保留",
    "下列",
    "观察",
    "过程",
    "学习",
    "我们知道",
    "如图",
    "所示",
    "求出",
    "写出",
    "已知",
    "当",
    "若",
    "则",
    "且",
    "与",
    "和",
    "的",
    "了",
    "在",
    "是",
    "有",
}


def norm(s: str) -> str:
    s = str(s or "")
    s = s.replace("²", "^2").replace("³", "^3").replace("×", "*").replace("÷", "/")
    s = s.replace("（", "(").replace("）", ")").replace("，", ",").replace("；", ";")
    s = s.replace("＞", ">").replace("＜", "<").replace("=", "=")
    s = re.sub(r"\s+", "", s)
    return s


def extract_nums_from_stem(stem: str, *, allow_single: bool = False) -> list[str]:
    """只取题干中有辨识度的数字（答案不参与原卷对齐）。"""
    nums = re.findall(r"\d+\.\d+|\d+/\d+|\d+", str(stem or ""))
    out = []
    for n in nums:
        if n in out:
            continue
        if "." in n or "/" in n or len(n) >= 2 or allow_single:
            out.append(n)
    return out


def extract_anchors(stem: str) -> list[str]:
    """提取可核对锚点：汉字短句优先，兼收关键代数片段。"""
    s = str(stem or "")
    out = []
    seen = set()

    def add(x: str):
        x = x.strip()
        if len(x) < 2 or x in STOP or x in seen:
            return
        seen.add(x)
        out.append(x[:16])

    # 1) 连续汉字 2–8
    for m in re.findall(r"[\u4e00-\u9fff]{2,8}", s):
        add(m)
    # 2) 标点切分片段（含中英）
    for p in re.split(r"[\s，。；;、：:\n\(\)（）\[\]【】\.\,\!\?？！]+", s):
        if re.search(r"[\u4e00-\u9fff]", p):
            add(p)
        elif re.search(r"[A-Za-z].*\d|\d.*[A-Za-z]|[A-Za-z]+[²³^=+\-*/]+|[A-Za-z]{2,}", p):
            add(p)
    return out[:36]


def normalize_ocr_math(s: str) -> str:
    """OCR 常见把 +/−/= 识别成 十/一/王。"""
    s = str(s or "")
    s = s.replace("十", "+").replace("＋", "+")
    s = re.sub(r"(?<=[A-Za-z0-9\)）])\s*[一—–\-]\s*(?=[A-Za-z0-9\（(])", "-", s)
    s = s.replace("王", "=").replace("＝", "=")
    s = re.sub(r"的值为", "的值是", s)
    s = s.replace("成本价", "成本单价")
    s = s.replace("标价", "售价")
    return s


def fuzzy_num_in_corpus(n: str, corpus: str, ncorp: str) -> bool:
    if n in corpus or norm(n) in ncorp:
        return True
    if "/" in n:
        a, b = n.split("/", 1)
        if a in corpus and b in corpus:
            return True
        return False
    return False


def fuzzy_anchor_in_corpus(anchor: str, corpus: str, ncorp: str) -> bool:
    if anchor in corpus or norm(anchor) in ncorp:
        return True
    # 去符号后再比
    compact = re.sub(r"[^\u4e00-\u9fffA-Za-z0-9]", "", anchor)
    if len(compact) >= 2 and (compact in re.sub(r"[^\u4e00-\u9fffA-Za-z0-9]", "", corpus)):
        return True
    # 汉字 bigram 覆盖
    hans = re.findall(r"[\u4e00-\u9fff]+", anchor)
    for h in hans:
        if len(h) >= 2 and h in corpus:
            return True
        if len(h) >= 3:
            bigrams = [h[i : i + 2] for i in range(len(h) - 1)]
            if bigrams and sum(1 for b in bigrams if b in corpus) / len(bigrams) >= 0.6:
                return True
    if len(anchor) >= 4:
        for i in range(0, len(anchor) - 3):
            if anchor[i : i + 4] in corpus:
                return True
    return False


def align_stem(stem: str, corpus: str) -> dict:
    corpus = normalize_ocr_math(corpus)
    ncorp = norm(corpus)
    anchors = extract_anchors(stem)
    chinese_anchors = [a for a in anchors if re.search(r"[\u4e00-\u9fff]", a)]
    allow_single = len(chinese_anchors) < MIN_ANCHORS
    nums = extract_nums_from_stem(stem, allow_single=allow_single)

    a_hit = 0
    missing_a = []
    for a in anchors:
        if fuzzy_anchor_in_corpus(a, corpus, ncorp):
            a_hit += 1
        else:
            missing_a.append(a)
    a_rate = (a_hit / len(anchors)) if anchors else 0.0

    n_hit = 0
    missing_n = []
    for n in nums:
        if fuzzy_num_in_corpus(n, corpus, ncorp):
            n_hit += 1
        else:
            missing_n.append(n)
    n_rate = (n_hit / len(nums)) if nums else 1.0

    reasons = []
    passed = True
    if len(corpus.strip()) < MIN_OCR_CHARS:
        passed = False
        reasons.append("ocr_too_short")

    # 主判据：汉字锚点；公式短题降级到数字
    if len(chinese_anchors) >= MIN_ANCHORS:
        ch_hit = sum(1 for a in chinese_anchors if fuzzy_anchor_in_corpus(a, corpus, ncorp))
        ch_rate = ch_hit / len(chinese_anchors)
        if ch_rate < MIN_ANCHOR_HIT:
            passed = False
            reasons.append(f"chinese_anchor_hit_rate<{MIN_ANCHOR_HIT}")
        if nums and n_rate < 0.35 and ch_rate < 0.7:
            passed = False
            reasons.append("weak_num_with_weak_anchor")
    else:
        if nums and n_rate < 0.8:
            passed = False
            reasons.append("formula_stem_num_align")
        if a_rate < 0.4 and (not nums or n_rate < 0.8):
            passed = False
            reasons.append("formula_stem_anchor_align")

    return {
        "anchor_total": len(anchors),
        "anchor_hit": a_hit,
        "anchor_hit_rate": round(a_rate, 4),
        "chinese_anchor_total": len(chinese_anchors),
        "missing_anchors": missing_a[:20],
        "num_total": len(nums),
        "num_hit": n_hit,
        "num_hit_rate": round(n_rate, 4),
        "missing_nums": missing_n[:20],
        "passed": passed,
        "fail_reasons": reasons,
    }


def resolve_asset(batch_dir: Path, ref: str) -> Path | None:
    if not ref:
        return None
    p = Path(ref)
    cands = []
    if p.is_absolute():
        cands.append(p)
    else:
        cands += [
            ROOT / ref,
            batch_dir / ref,
            batch_dir / "错题" / Path(ref).name,
            batch_dir / "举一反三" / Path(ref).name,
        ]
    for c in cands:
        if c.exists() and c.is_file():
            return c
    return None


def tesseract_ocr(image_path: Path) -> tuple[str, float]:
    if not Path(TESSERACT).exists():
        return "", 0.0
    # 输出到同目录 txt，避免 /tmp 权限问题
    out_base = image_path.with_suffix("")
    try:
        proc = subprocess.run(
            [TESSERACT, str(image_path), str(out_base), "-l", "chi_sim+eng", "--psm", "6"],
            capture_output=True,
            timeout=180,
        )
        txt_path = Path(str(out_base) + ".txt")
        if not txt_path.exists():
            err = proc.stderr.decode("utf-8", errors="replace")[:200]
            return "", 0.0
        text = txt_path.read_text(encoding="utf-8", errors="replace")
        conf = 0.0
        if len(text.strip()) >= 20:
            conf = 0.6
        if re.search(r"[\u4e00-\u9fff]", text):
            conf = max(conf, 0.75)
        if re.search(r"\d", text):
            conf = max(conf, 0.8)
        return text, conf
    except Exception:
        return "", 0.0


_OCR_CACHE: dict[str, dict] = {}


def cache_key(path: Path, page: int | None) -> str:
    st = path.stat()
    raw = f"{path.resolve()}::{page}::{st.st_mtime_ns}::{st.st_size}::zoom3::v2"
    return hashlib.sha1(raw.encode()).hexdigest()


def ocr_pdf_page(path: Path, page: int) -> dict:
    key = cache_key(path, page)
    if key in _OCR_CACHE:
        return _OCR_CACHE[key]
    disk = CACHE / f"{key}.json"
    if disk.exists():
        try:
            data = json.loads(disk.read_text(encoding="utf-8"))
            _OCR_CACHE[key] = data
            return data
        except Exception:
            pass

    if pymupdf is None:
        data = {"ok": False, "text": "", "engine": "", "confidence": 0.0}
        _OCR_CACHE[key] = data
        return data

    WORK.mkdir(parents=True, exist_ok=True)
    CACHE.mkdir(parents=True, exist_ok=True)
    doc = pymupdf.open(path)
    try:
        texts = []
        engines = []
        confs = []
        if 0 <= page < doc.page_count:
            tlayer = doc[page].get_text("text") or ""
            # 去掉水印行
            cleaned = "\n".join(
                ln for ln in tlayer.splitlines() if "盗版" not in ln and ln.strip()
            )
            if len(cleaned.strip()) >= 20:
                texts.append(cleaned)
                engines.append(f"pymupdf_text:p{page}")
                confs.append(0.85)
            png = WORK / f"{path.stem[:40]}_p{page}_z3.png"
            pix = doc[page].get_pixmap(matrix=pymupdf.Matrix(3.0, 3.0), alpha=False)
            pix.save(str(png))
            ot, oc = tesseract_ocr(png)
            # 再跑 psm4 并集，提升公式短题召回
            out_base = png.with_name(png.stem + "_psm4")
            try:
                subprocess.run(
                    [
                        TESSERACT,
                        str(png),
                        str(out_base),
                        "-l",
                        "chi_sim+eng",
                        "--psm",
                        "4",
                    ],
                    capture_output=True,
                    timeout=180,
                )
                alt = Path(str(out_base) + ".txt")
                if alt.exists():
                    ot2 = alt.read_text(encoding="utf-8", errors="replace")
                    ot = (ot or "") + "\n" + ot2
                    oc = max(oc, 0.75)
            except Exception:
                pass
            if ot.strip():
                texts.append(normalize_ocr_math(ot))
                engines.append(f"tesseract:p{page}")
                confs.append(oc)
        blob = "\n".join(texts)
        data = {
            "ok": len(blob.strip()) >= MIN_OCR_CHARS,
            "text": blob,
            "engine": "+".join(engines) or "none",
            "confidence": max(confs) if confs else 0.0,
            "page": page,
        }
        disk.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        _OCR_CACHE[key] = data
        return data
    finally:
        doc.close()


def ocr_pdf_asset(path: Path, page: int | None, stem: str = "") -> dict:
    if pymupdf is None:
        return {"ok": False, "text": "", "engine": "", "confidence": 0.0}
    doc = pymupdf.open(path)
    try:
        pages = list(range(doc.page_count))
    finally:
        doc.close()

    # 短 PDF（试卷扫描常见 ≤8 页）：始终全页 OCR 并集，page 仅作定位提示
    if len(pages) <= 8:
        cand_pages = pages
    elif isinstance(page, int) and page >= 0:
        cand_pages = sorted({max(0, page - 1), page, min(pages[-1], page + 1)})
    else:
        cand_pages = pages

    best = None
    best_score = -1
    merged_texts = []
    engines = []
    confs = []
    for pi in cand_pages:
        info = ocr_pdf_page(path, pi)
        text = info.get("text") or ""
        merged_texts.append(text)
        if info.get("engine"):
            engines.append(info["engine"])
        confs.append(float(info.get("confidence") or 0))
        if stem:
            al = align_stem(stem, text)
            score = al["anchor_hit"] * 2 + al["num_hit"]
            if score > best_score:
                best_score = score
                best = {**info, "page_used": pi, "align_probe": al}

    blob = "\n".join(merged_texts)
    # 最终用全页并集对齐（图片 PDF 题干分散/OCR 噪声时更稳），同时记录最佳页
    page_used = best.get("page_used") if best else (cand_pages[0] if cand_pages else None)
    return {
        "ok": len(blob.strip()) >= MIN_OCR_CHARS,
        "text": blob,
        "engine": "+".join(engines[:8]) or "none",
        "confidence": max(confs) if confs else 0.0,
        "page_used": page_used,
        "align_probe": align_stem(stem, blob) if stem else None,
    }


def ocr_image(path: Path) -> dict:
    WORK.mkdir(parents=True, exist_ok=True)
    # 拷到工作区再识别，避免权限问题
    dst = WORK / path.name
    if path.resolve() != dst.resolve():
        dst.write_bytes(path.read_bytes())
    text, conf = tesseract_ocr(dst)
    return {
        "ok": len(text.strip()) >= MIN_OCR_CHARS,
        "text": text,
        "engine": "tesseract_chi_sim+eng",
        "confidence": conf,
    }


def extract_assets(item: dict) -> list[dict]:
    src = item.get("source") or {}
    recog = src.get("recognition") or {}
    assets = []
    for a in recog.get("assets") or []:
        if isinstance(a, dict) and a.get("path"):
            assets.append(dict(a))
        elif isinstance(a, str):
            assets.append({"path": a})
    for ref in src.get("image_refs") or []:
        assets.append({"path": ref, "kind": "image"})
    ocr_meta = str(src.get("ocr_text") or "")
    m = re.search(r"(image(?:\s+copy(?:\s+\d+)?)?\.png)", ocr_meta, re.I)
    if m:
        assets.append({"path": m.group(1), "kind": "image"})
    seen = set()
    out = []
    for a in assets:
        key = (a.get("path"), a.get("page"))
        if key in seen:
            continue
        seen.add(key)
        out.append(a)
    return out


def auto_bind_pdf(input_dir: Path, stem: str) -> dict | None:
    if not input_dir.exists() or pymupdf is None:
        return None
    best = None
    best_score = -1
    for pdf in sorted(input_dir.glob("*.pdf")):
        if pdf.name.startswith("=?"):
            continue
        info = ocr_pdf_asset(pdf, None, stem=stem)
        al = align_stem(stem, info.get("text") or "")
        score = al["anchor_hit"] * 2 + al["num_hit"]
        if score > best_score:
            best_score = score
            rel = str(pdf.relative_to(input_dir.parent))
            best = {
                "path": rel,
                "kind": "pdf",
                "page": info.get("page_used"),
                "auto_located": True,
                "_ocr": info,
                "_align": al,
            }
    if best and best_score > 0:
        return best
    return None


def clean_stem_draft(ocr_text: str, book_no=None) -> str:
    """从 OCR 语料生成题干草稿（去水印噪声）。"""
    lines = []
    for ln in str(ocr_text or "").splitlines():
        s = ln.strip()
        if not s or "盗版" in s:
            continue
        if re.fullmatch(r"[。．\.·\-_=]{2,}", s):
            continue
        lines.append(s)
    text = "\n".join(lines)
    if book_no is not None and str(book_no).isdigit():
        bn = str(book_no)
        # 尝试截取题号附近段落
        m = re.search(rf"(?:^|\n)\s*{re.escape(bn)}[\.．、\)]\s*.{{20,800}}", text)
        if m:
            return m.group(0).strip()[:900]
    return text[:900]


def recognize_item(item: dict, batch_dir: Path, input_dir: Path, *, allow_empty_stem: bool = True) -> dict:
    tag = item.get("id") or f"book_no={item.get('book_no')}"
    src = item.get("source") or {}
    stem = src.get("stem") or ""
    errors = []
    assets = extract_assets(item)

    pre_ocr = None
    if not assets:
        # 无题干时仍尝试绑定：先全量 OCR 周末/亮点卷，用题号或最长文本
        hint = stem or str(src.get("ocr_text") or "") or str(item.get("book_no") or "")
        auto = auto_bind_pdf(input_dir, hint)
        if auto:
            pre_ocr = auto.pop("_ocr", None)
            auto.pop("_align", None)
            assets.append(auto)

    if not assets:
        return {
            "ok": False,
            "tag": tag,
            "errors": [f"{tag} 缺少原卷资产绑定（source.recognition.assets / image_refs）"],
            "recognition": None,
        }

    corpus_parts = []
    engines = []
    confs = []
    resolved = []
    page_used = None

    for a in assets:
        ref = a.get("path") or ""
        abs_p = resolve_asset(batch_dir, ref) or (input_dir / Path(ref).name)
        if not abs_p.exists():
            errors.append(f"{tag} 原卷资产不存在: {ref}")
            continue
        if abs_p.suffix.lower() == ".pdf":
            if pre_ocr and a.get("auto_located"):
                info = pre_ocr
            else:
                page = a.get("page") if isinstance(a.get("page"), int) else None
                info = ocr_pdf_asset(abs_p, page, stem=stem)
            corpus_parts.append(info.get("text") or "")
            engines.append(info.get("engine") or "pdf")
            confs.append(float(info.get("confidence") or 0))
            page_used = info.get("page_used")
            try:
                rel = str(abs_p.relative_to(ROOT))
            except Exception:
                rel = str(abs_p)
            resolved.append(
                {
                    "path": rel,
                    "kind": "pdf",
                    "page": page_used,
                    "auto_located": bool(a.get("auto_located")),
                }
            )
        else:
            info = ocr_image(abs_p)
            if not info.get("ok"):
                errors.append(f"{tag} 图片 OCR 文本过短: {ref}")
            corpus_parts.append(info.get("text") or "")
            engines.append(info.get("engine") or "image")
            confs.append(float(info.get("confidence") or 0))
            try:
                rel = str(abs_p.relative_to(ROOT))
            except Exception:
                rel = str(abs_p)
            resolved.append({"path": rel, "kind": "image"})

    corpus = "\n".join(corpus_parts)
    stem_draft = clean_stem_draft(corpus, item.get("book_no"))
    # 空题干：先产出 stem_draft，对齐用草稿；定稿后再次校验
    align_stem_text = stem if (stem and len(stem) >= 12) else stem_draft
    align = align_stem(align_stem_text, corpus) if align_stem_text else {
        "passed": False,
        "anchor_hit_rate": 0,
        "num_hit_rate": 0,
        "fail_reasons": ["empty_stem_and_draft"],
        "missing_anchors": [],
        "missing_nums": [],
    }
    bootstrapping = not stem or len(stem) < 12
    if bootstrapping:
        # 首次识别允许仅要求 OCR 语料足够；定稿对齐在写回 stem 后由再次 gate 完成
        if len(corpus) < 40:
            errors.append(f"{tag} OCR 语料过短，无法生成 stem_draft")
        elif not stem_draft or len(stem_draft) < 20:
            errors.append(f"{tag} 无法从 OCR 生成可用 stem_draft")
        # 空题干时不把 align 失败算硬错误（草稿阶段）
    elif not align["passed"]:
        errors.append(
            f"{tag} 原卷识别对齐失败 anchor={align['anchor_hit_rate']} num={align['num_hit_rate']} "
            f"reasons={align['fail_reasons']} missing_anchors={align['missing_anchors'][:8]} "
            f"missing_nums={align['missing_nums'][:8]}"
        )

    recog = {
        "schema": SCHEMA,
        "recognized_at": datetime.now(timezone.utc).isoformat(),
        "assets": resolved,
        "stem_draft": stem_draft,
        "stem_bootstrapped": bootstrapping,
        "ocr": {
            "engine": "+".join(engines),
            "chars": len(corpus),
            "confidence": max(confs) if confs else 0.0,
            "text_preview": corpus[:1500],
        },
        "alignment": align,
        "passed": len(errors) == 0 and (bootstrapping or align["passed"]),
    }
    return {
        "ok": recog["passed"],
        "tag": tag,
        "errors": errors,
        "recognition": recog,
        "ocr_text": corpus,
        "stem_draft": stem_draft,
        "bootstrapping": bootstrapping,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--batch", required=True)
    ap.add_argument("--write", action="store_true")
    args = ap.parse_args()

    batch_path = Path(args.batch)
    if not batch_path.is_absolute():
        batch_path = ROOT / batch_path
    batch = json.loads(batch_path.read_text(encoding="utf-8"))
    if batch_path.parent.name == "举一反三":
        batch_dir = batch_path.parent.parent
    else:
        batch_dir = batch_path.parent
    input_dir = batch_dir / "错题"
    out_dir = batch_path.parent / "_recog"
    out_dir.mkdir(parents=True, exist_ok=True)
    WORK.mkdir(parents=True, exist_ok=True)
    CACHE.mkdir(parents=True, exist_ok=True)

    errors = []
    checks = []
    for item in batch.get("items") or []:
        r = recognize_item(item, batch_dir, input_dir)
        checks.append({"item": r["tag"], "ok": r["ok"]})
        errors.extend(r["errors"])
        if r.get("recognition"):
            sidecar = out_dir / f"{item.get('id') or item.get('book_no')}.recog.json"
            payload = {**r["recognition"], "ocr_text_full": r.get("ocr_text") or ""}
            sidecar.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
            r["recognition"]["ocr"]["sidecar"] = str(sidecar.relative_to(ROOT))
            if args.write:
                src = item.setdefault("source", {})
                src["recognition"] = {
                    "schema": r["recognition"]["schema"],
                    "recognized_at": r["recognition"]["recognized_at"],
                    "assets": r["recognition"]["assets"],
                    "stem_draft": r["recognition"].get("stem_draft") or r.get("stem_draft") or "",
                    "stem_bootstrapped": bool(r.get("bootstrapping")),
                    "alignment": r["recognition"]["alignment"],
                    "passed": r["recognition"]["passed"],
                    "ocr": {
                        "engine": r["recognition"]["ocr"]["engine"],
                        "chars": r["recognition"]["ocr"]["chars"],
                        "confidence": r["recognition"]["ocr"]["confidence"],
                        "sidecar": r["recognition"]["ocr"].get("sidecar"),
                    },
                }
                # OCR→stem：空题干时用 stem_draft 引导定稿（仍须二次对齐）
                draft = (r.get("stem_draft") or "").strip()
                if (not (src.get("stem") or "").strip()) and len(draft) >= 20:
                    src["stem"] = draft
                    src["stem_from_ocr"] = True

    if args.write:
        batch_path.write_text(json.dumps(batch, ensure_ascii=False, indent=2), encoding="utf-8")

    ok = len(errors) == 0
    print(
        json.dumps(
            {
                "ok": ok,
                "schema": SCHEMA,
                "checked_blocks": len(checks),
                "errors": errors,
                "checks": checks,
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    raise SystemExit(0 if ok else 1)


if __name__ == "__main__":
    main()
