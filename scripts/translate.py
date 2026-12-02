#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""translate.py — deterministic helpers for the literature-translation skill.

Subcommands:
  blocks    raw text / extracted JSON -> pdf_blocks.json   (input bridge)
  split     pdf_blocks.json -> segments.json   (sentence-level segmentation)
  terms     segments.json   -> terms.candidates.json (heuristic term seeding)
  verify    bilingual.json  -> verification_report.json
  export    bilingual.json  -> result.json + bilingual.md + term_table.csv + verification_report.md
  selftest  run the whole pipeline on a real paragraph

All file IO is explicit UTF-8. Works on python3 (runtime Linux) and python (Windows).
Use SKILL_DIR (env) to locate this script's own resources; never depend on CWD.
"""
import json, re, sys, io, os, csv

# SKILL_DIR: locate this script regardless of the caller's working directory.
SKILL_DIR = os.environ.get("SKILL_DIR") or os.path.dirname(os.path.abspath(__file__))

# ---------------------------------------------------------------------------
# IO helpers
# ---------------------------------------------------------------------------
def read_json(path):
    data = io.open(path, "rb").read()
    for enc in ("utf-8-sig", "utf-8", "gb18030", "latin-1"):
        try:
            return json.loads(data.decode(enc))
        except (UnicodeDecodeError, json.JSONDecodeError):
            continue
    raise ValueError("cannot decode " + path)

def read_text(path):
    data = io.open(path, "rb").read()
    for enc in ("utf-8-sig", "utf-8", "gb18030", "latin-1"):
        try:
            return data.decode(enc)
        except UnicodeDecodeError:
            continue
    raise ValueError("cannot decode " + path)

def write_json(path, obj):
    io.open(path, "w", encoding="utf-8", newline="\n").write(
        json.dumps(obj, ensure_ascii=False, indent=2))

def write_text(path, s):
    io.open(path, "w", encoding="utf-8", newline="\n").write(s)


def _emit(obj):
    try:
        print(json.dumps(obj, ensure_ascii=False))
    except UnicodeEncodeError:
        print(json.dumps(obj, ensure_ascii=True))


def as_blocks(obj):
    """Accept either {blocks:[...]} or [...]; each block has text (and optional ids)."""
    if isinstance(obj, dict):
        obj = obj.get("blocks", [])
    return obj if isinstance(obj, list) else []

# ---------------------------------------------------------------------------
# blocks: raw text / extracted JSON -> pdf_blocks.json  (input bridge)
# ---------------------------------------------------------------------------
DOI_RE = re.compile(r"10\.\d{4,9}/[-._;()/:A-Za-z0-9]+")

def _section_of(line):
    s = line.strip()
    if not s:
        return None
    # markdown heading
    if s.startswith("#"):
        return s.lstrip("#").strip()
    # numbered heading like "1. Introduction" / "3.2 Methods" / "Abstract"
    if re.match(r"^\d+(\.\d+)*\s+\S", s) and len(s) < 80:
        return re.sub(r"^\d+(\.\d+)*\s+", "", s).strip()
    return None

def _norm_block(p, source_id, section, k):
    """Coerce one dict/str paragraph into a block record."""
    if isinstance(p, dict):
        txt = (p.get("text") or "").strip()
        return {
            "source_id": p.get("source_id") or p.get("doi") or p.get("paper_id") or source_id,
            "paragraph_id": p.get("paragraph_id") or p.get("id") or ("p%d" % (k + 1)),
            "section": p.get("section") or section,
            "text": txt,
        } if txt else None
    txt = str(p).strip()
    return {
        "source_id": source_id,
        "paragraph_id": "p%d" % (k + 1),
        "section": section,
        "text": txt,
    } if txt else None

def blocks(argv):
    src = argv[0] if len(argv) > 0 else "/input/material.txt"
    dst = argv[1] if len(argv) > 1 else "/app/work/pdf_blocks.json"
    source_id = ""
    section = ""
    i = 2
    while i < len(argv):
        if argv[i] == "--source-id" and i + 1 < len(argv):
            source_id = argv[i + 1]; i += 2
        elif argv[i] == "--section" and i + 1 < len(argv):
            section = argv[i + 1]; i += 2
        else:
            i += 1

    raw = read_text(src)
    parsed = None
    try:
        parsed = json.loads(raw)
    except Exception:
        parsed = None

    out_blocks = []
    if isinstance(parsed, dict):
        if isinstance(parsed.get("blocks"), list):
            out_blocks = [b for b in parsed["blocks"] if isinstance(b, dict) and (b.get("text") or "").strip()]
        elif isinstance(parsed.get("text"), str):
            raw = parsed["text"]
        elif isinstance(parsed.get("paragraphs"), list):
            for k, p in enumerate(parsed["paragraphs"]):
                b = _norm_block(p, source_id, section, k)
                if b:
                    out_blocks.append(b)
        elif isinstance(parsed.get("material"), list):
            for k, p in enumerate(parsed["material"]):
                b = _norm_block(p, source_id, section, k)
                if b:
                    out_blocks.append(b)
    elif isinstance(parsed, list):
        for k, p in enumerate(parsed):
            b = _norm_block(p, source_id, section, k)
            if b:
                out_blocks.append(b)

    # fall back to plain-text paragraph splitting
    if not out_blocks:
        if not source_id:
            m = DOI_RE.search(raw)
            source_id = m.group(0) if m else ""
        cur = []
        def flush(cur, section):
            t = "\n".join(cur).strip()
            if t:
                out_blocks.append({"source_id": source_id,
                                   "paragraph_id": "p%d" % (len(out_blocks) + 1),
                                   "section": section, "text": t})
        for line in raw.splitlines():
            s = line.strip()
            if not s:
                flush(cur, section)
                cur = []
                continue
            head = _section_of(line)
            if head:
                flush(cur, section)
                cur = []
                # 标题也是正文内容，单独成块，不得吞掉（否则破坏"段落完整"）
                out_blocks.append({"source_id": source_id,
                                   "paragraph_id": "p%d" % (len(out_blocks) + 1),
                                   "section": head, "text": s})
                section = head
            else:
                cur.append(s)
        flush(cur, section)

    write_json(dst, {"blocks": out_blocks})
    _emit({"blocks": len(out_blocks), "out": dst})
    return 0

# ---------------------------------------------------------------------------
# split
# ---------------------------------------------------------------------------
ABBR = {"et al", "fig", "eq", "eqs", "vs", "ie", "eg", "cf", "etc", "dr", "dr",
        "no", "nos", "ref", "refs", "sec", "tab", "app", "pp", "al", "vol", "eds",
        "e.g", "i.e", "cf", "ca", "approx", "inc", "ltd", "st", "mr", "ms", "prof"}

def _sentence_split(text):
    """Conservative sentence split. Never splits inside formulas or citation brackets."""
    # protect brackets
    protected = []
    def stash(m):
        protected.append(m.group(0))
        return "\x00%d\x00" % (len(protected) - 1)
    text2 = re.sub(r"\[[^\]]*\]|\([^)]*\)|\$[^$]*\$", stash, text)
    # split on . ! ? followed by space + (capital/digit/open-paren/dollar)
    parts = re.split(r"(?<=[.!?])\s+(?=[A-Z0-9(\[$])", text2)
    out = []
    for p in parts:
        # restore protected brackets
        p = re.sub(r"\x00(\d+)\x00", lambda m: protected[int(m.group(1))], p)
        out.append(p.strip())
    return [p for p in out if p]

def split(argv):
    src = argv[0] if len(argv) > 0 else "/app/work/pdf_blocks.json"
    dst = argv[1] if len(argv) > 1 else "/app/work/segments.json"
    blocks_list = as_blocks(read_json(src))
    segments = []
    for b in blocks_list:
        text = (b.get("text") or "").strip()
        if not text:
            continue
        sid = b.get("source_id") or b.get("doi") or b.get("paper_id") or ""
        pid = b.get("paragraph_id") or b.get("id") or ("p%d" % len(segments))
        sec = b.get("section") or ""
        sents = _sentence_split(text)
        for i, s in enumerate(sents):
            segments.append({
                "seg_id": "%s-s%d" % (pid, i),
                "source_id": sid,
                "paragraph_id": pid,
                "section": sec,
                "seg_index": i,
                "text": s,
                "chars": len(s),
            })
    write_json(dst, {"segments": segments})
    _emit({"segments": len(segments), "out": dst})
    return 0

# ---------------------------------------------------------------------------
# terms (heuristic candidate seeding)
# ---------------------------------------------------------------------------
def terms(argv):
    src = argv[0] if len(argv) > 0 else "/app/work/segments.json"
    dst = argv[1] if len(argv) > 1 else "/app/work/terms.candidates.json"
    obj = read_json(src)
    segs = obj.get("segments", [])
    full = "\n".join(s.get("text", "") for s in segs)
    candidates = {}
    def add(t, kind):
        t = t.strip().strip(".,;:()[]\"'").strip()
        if len(t) >= 2 and re.search(r"[A-Za-z]", t):
            candidates.setdefault(t.lower(), {"candidate": t, "kind": kind,
                                             "count": 0})["count"] += 1
    # acronyms
    for m in re.finditer(r"\b[A-Z][A-Z0-9-]{1,9}\b", full):
        add(m.group(0), "acronym")
    # capitalized multiword noun phrases
    for m in re.finditer(r"\b(?:[A-Z][a-zA-Z0-9-]*\s+){1,3}[A-Z][a-zA-Z0-9-]*\b", full):
        add(m.group(0), "phrase")
    # quoted phrases
    for m in re.finditer(r"[\"'\u2018\u2019]([A-Za-z][^\"'\u2018\u2019]{2,40})[\"'\u2018\u2019]", full):
        add(m.group(1), "quoted")
    # domain-typical single capitalized words (skip sentence-initial false positives roughly)
    rows = sorted(candidates.values(), key=lambda r: -r["count"])
    write_json(dst, {"candidates": rows, "note": "seed only; freeze final table in terms.json"})
    _emit({"candidates": len(rows), "out": dst})
    return 0

# ---------------------------------------------------------------------------
# verify
# ---------------------------------------------------------------------------
NUM_RE = re.compile(r"\d+(?:[.,]\d+)*(?:[eE][+-]?\d+)?")
CIT_RE = re.compile(r"\[\d+(?:[,\-\u2013]\d+)*\]")
AUTHYEAR_RE = re.compile(r"\([A-Z][A-Za-z&. \-]*,?\s*\d{4}[a-z]?\)")
FORMULA_RE = re.compile(r"(\$[^$]*\$|\\\[[^\]]*\\\]|\\frac|\\sum|\\int|\\sqrt|\\alpha|\\beta|\\gamma|\\delta|\\epsilon|\\lambda|\\mu|\\sigma|\\tau|\\phi|\\omega|\\theta|\\pi|\\times|\\pm|\\leq|\\geq|\\approx|\\rightarrow|\\leftarrow|\\infty|\\partial|\\nabla|\\otimes|\\oplus|_[{0-9a-zA-Z}]+|\^[{0-9a-zA-Z}]+)")
UNITS = ["%", "°C", "°F", "K", "mm", "cm", "dm", "m", "km", "s", "ms", "h", "min",
         "kg", "g", "mg", "μg", "ug", "ng", "mL", "ml", "L", "l", "mol", "M", "mM",
         "μM", "uM", "nM", "nm", "μm", "um", "mm", "Hz", "kHz", "MHz", "GHz", "Pa",
         "kPa", "MPa", "GPa", "V", "kV", "mV", "A", "mA", "W", "kW", "MW", "J", "kJ",
         "eV", "keV", "MeV", "GeV", "N", "kN", "dB", "bp", "kbp", "Mbp", "aa", "Da", "kDa"]
NEG_MARKERS = ["not", "no", "never", "none", "neither", "nor", "cannot", "can not",
               "only", "unless", "without", "except", "but", "however", "although",
               "though", "despite", "whereas", "while", "unlike", "unlikely", "rarely",
               "seldom", "hardly", "barely", "instead", "rather than", "in contrast",
               "in contrast to", "by contrast", "conversely", "on the contrary",
               "on the other hand"]
QUAL_MARKERS = ["all", "every", "each", "any", "both", "either", "must", "should",
                "may", "might", "could", "would", "approximately", "about", "roughly",
                "around", "nearly", "almost", "at least", "at most", "up to", "no more than",
                "less than", "more than", "greater than", "at least", "at most", "equal to",
                "exactly", "nearly", "significantly", "slightly",
                "compared to", "compared with", "relative to", "versus", "vs"]

# stop words excluded from named-entity (fact) check
_STOP = set("""the a an we our it is are was were be being been in on of to and or with
for at by as this that these those they their its not no but if than then so such from
into over under between through during before after above below up down out off also
only can could may might must shall should will would do does did has have had i ii iii
iv v vi vii viii ix x xi xii xiii xiv xv and or via per""".split())

ENTITY_RE = re.compile(r"\b[A-Z][a-zA-Z][a-zA-Z0-9-]*\b")

def _tokens(text):
    return set(re.findall(r"[A-Za-z0-9%°C°Fμ.,+\-]+", text))

def _ascii_brackets(s):
    """把全角括号/方括号归一为半角，让引文守卫容忍中文排版。"""
    return (s.replace("（", "(").replace("）", ")")
             .replace("［", "[").replace("］", "]")
             .replace("【", "[").replace("】", "]"))

def _cn_loose(s):
    """吸收中文构词/排版变异：去空白 + 去掉常见虚词字('的/式/性/化')，用于术语是否落地的软匹配。"""
    s = re.sub(r"\s+", "", s)
    for ch in ("的", "式", "性", "化"):
        s = s.replace(ch, "")
    return s

def verify(argv):
    src = argv[0] if len(argv) > 0 else "/app/work/bilingual.json"
    dst = argv[1] if len(argv) > 1 else "/app/work/verification_report.json"
    obj = read_json(src)
    segs = obj.get("segments", [])
    terms = obj.get("term_table", [])
    findings = []
    per_check = {}

    def mark(cat, ok):
        c = per_check.setdefault(cat, {"pass": 0, "fail": 0})
        c["pass" if ok else "fail"] += 1

    # 1) term consistency: same source term -> must map to exactly one zh
    term_zh = {}
    known_terms = set()
    for t in terms:
        en = (t.get("term_en") or "").strip().lower()
        if not en:
            continue
        known_terms.add(en)
        term_zh.setdefault(en, set()).add(t.get("term_zh") or "")
        for a in (t.get("aliases") or []):
            known_terms.add(a.strip().lower())
            term_zh.setdefault(a.strip().lower(), set()).add(t.get("term_zh") or "")
    for en, zhs in sorted(term_zh.items()):
        if len(zhs) > 1:
            findings.append({"check": "term_consistency", "level": "FAIL",
                             "msg": "term '%s' mapped to multiple translations: %s" % (en, sorted(zhs))})
            mark("term_consistency", False)
        else:
            mark("term_consistency", True)

    # fact: 锁定术语必须真的被使用（term_en 出现的段落里，译文须出现 term_zh 或原样保留 term_en）
    for t in terms:
        en = (t.get("term_en") or "").strip()
        zh = (t.get("term_zh") or "").strip()
        if not en or not zh:
            continue
        en_l = en.lower()
        for s in segs:
            if en_l in (s.get("source") or "").lower():
                trg = s.get("translation") or ""
                ok = (zh in trg) or (en in trg) or (bool(_cn_loose(zh)) and _cn_loose(zh) in _cn_loose(trg))
                mark("fact", ok)
                if not ok:
                    findings.append({"check": "fact", "level": "FAIL",
                                     "msg": "%s: 锁定术语 '%s'（→'%s'）未在译文中体现" % (s.get("seg_id", "?"), en, zh)})

    # 2) per-segment parity + alignment
    ids = [s.get("seg_id") for s in segs]
    if len(ids) != len(set(ids)):
        findings.append({"check": "alignment", "level": "FAIL", "msg": "duplicate seg_id detected"})
        mark("alignment", False)
    else:
        mark("alignment", True)

    # 语料级全大写缩写出现频次（供 acronym 事实检查用，只对反复出现的缩写做保留核验）
    acr_freq = {}
    for s in segs:
        for m in re.finditer(r"\b[A-Z][A-Z0-9]{1,9}\b", s.get("source") or ""):
            w = m.group(0)
            if w.lower() in _STOP or len(w) < 2:
                continue
            acr_freq[w] = acr_freq.get(w, 0) + 1

    for s in segs:
        src_t = s.get("source") or ""
        trg_t = s.get("translation") or ""
        seg = s.get("seg_id", "?")
        if not trg_t.strip():
            findings.append({"check": "alignment", "level": "FAIL", "msg": "%s missing translation" % seg})
            mark("alignment", False)
            continue
        mark("alignment", True)
        # numbers parity (fact-level, FAIL)
        sn = NUM_RE.findall(src_t); tn = NUM_RE.findall(trg_t)
        for n in sn:
            ok = n in tn
            mark("number", ok)
            if not ok:
                findings.append({"check": "number", "level": "FAIL", "msg": "%s: number %s missing in translation" % (seg, n)})
        # citations (归一化全角括号，容忍中文排版的全角引文)
        trg_ascii = _ascii_brackets(trg_t)
        for m in CIT_RE.findall(src_t) + AUTHYEAR_RE.findall(src_t):
            ok = m in trg_t or m in trg_ascii
            mark("citation", ok)
            if not ok:
                findings.append({"check": "citation", "level": "WARN", "msg": "%s: citation %s not preserved" % (seg, m)})
        # formulas
        for m in FORMULA_RE.findall(src_t):
            if m.startswith("$") or m.startswith("\\["):
                ok = m in trg_t
                mark("formula", ok)
                if not ok:
                    findings.append({"check": "formula", "level": "WARN", "msg": "%s: formula marker %s not preserved" % (seg, m[:24])})
        # units
        for u in UNITS:
            if re.search(r"\d+\s*" + re.escape(u) + r"(?![A-Za-z0-9])", src_t):
                ok = u in trg_t
                mark("unit", ok)
                if not ok:
                    findings.append({"check": "unit", "level": "WARN", "msg": "%s: unit %s not preserved" % (seg, u)})
        # fact: 反复出现的全大写缩写须原样保留（或已是锁定术语，交由术语表核验）
        seen = set()
        for m in re.finditer(r"\b[A-Z][A-Z0-9]{1,9}\b", src_t):
            w = m.group(0)
            key = w.lower()
            if key in _STOP or len(w) < 2 or key in seen or key in known_terms:
                continue
            seen.add(key)
            if acr_freq.get(w, 0) < 2:
                continue
            ok = w in trg_t
            mark("fact", ok)
            if not ok:
                findings.append({"check": "fact", "level": "WARN", "msg": "%s: acronym %s not preserved in translation" % (seg, w)})
        # fact: coverage ratio (translation suspiciously short vs source)
        if src_t.strip():
            ratio = len(trg_t.strip()) / float(len(src_t.strip()))
            if ratio < 0.3:
                mark("fact", False)
                findings.append({"check": "fact", "level": "WARN", "msg": "%s: translation length ratio %.2f too low (possible truncation)" % (seg, ratio)})
        # negation / qualifier markers (human-confirm list)
        for w in NEG_MARKERS:
            if re.search(r"\b" + re.escape(w) + r"\b", src_t, re.I):
                findings.append({"check": "negation", "level": "CONFIRM", "msg": "%s: confirm '%s' is rendered" % (seg, w)})
        for w in QUAL_MARKERS:
            if re.search(r"\b" + re.escape(w) + r"\b", src_t, re.I):
                findings.append({"check": "qualifier", "level": "CONFIRM", "msg": "%s: confirm '%s' is rendered" % (seg, w)})

    # count checks
    from collections import Counter
    level_cnt = Counter(f["level"] for f in findings)
    total_checks = sum(c["pass"] + c["fail"] for c in per_check.values())
    passed_checks = sum(c["pass"] for c in per_check.values())
    report = {
        "checks": findings,
        "summary": {
            "total_segments": len(segs),
            "terms": len(terms),
            "findings": len(findings),
            "fail": level_cnt.get("FAIL", 0),
            "warn": level_cnt.get("WARN", 0),
            "confirm": level_cnt.get("CONFIRM", 0),
            "fail_count": level_cnt.get("FAIL", 0),
            "passed": passed_checks,
            "total": total_checks,
            "per_check": {k: v for k, v in sorted(per_check.items())},
        }
    }
    write_json(dst, report)
    _emit(report["summary"])
    return 0

# ---------------------------------------------------------------------------
# export
# ---------------------------------------------------------------------------
def export(argv):
    src = argv[0] if len(argv) > 0 else "/app/work/bilingual.json"
    outdir = argv[1] if len(argv) > 1 else "/app/output"
    oc_path = argv[2] if len(argv) > 2 else "/input/case.json"
    os.makedirs(outdir, exist_ok=True)
    obj = read_json(src)
    segs = obj.get("segments", [])
    terms = obj.get("term_table", [])
    case_id = obj.get("case_id", "")
    oc = {}
    try:
        oc = read_json(oc_path)
    except Exception:
        oc = {}
    if not isinstance(oc, dict):
        oc = {}

    unsure = []
    for s in segs:
        for u in (s.get("unsure") or []):
            unsure.append({"seg_id": s.get("seg_id"), **u} if isinstance(u, dict) else {"seg_id": s.get("seg_id"), "reason": str(u)})

    # load verification report (if present) for the contract "verification" field
    verification_checks = []
    vsum = {}
    vp = os.path.join(os.path.dirname(os.path.abspath(src)), "verification_report.json")
    if os.path.exists(vp):
        try:
            rep = read_json(vp)
            verification_checks = rep.get("checks", [])
            vsum = rep.get("summary", {})
        except Exception:
            pass

    vcounts = {"segments": len(segs),
               "translated": sum(1 for s in segs if (s.get("translation") or "").strip()),
               "terms": len(terms), "unsure": len(unsure),
               "fail": vsum.get("fail", 0), "warn": vsum.get("warn", 0),
               "confirm": vsum.get("confirm", 0)}

    # ---- real contract export: map every output_contract field to a real value ----
    # case_id 以 bilingual.json 为准；缺省则回退到合同文件(case.json)里的 case_id
    if not case_id:
        case_id = oc.get("case_id", "")
    # 合同字段：接受两种形式——{"output_contract": {...}}（case.json 原样）或裸 {...}
    contract_fields = {}
    if isinstance(oc.get("output_contract"), dict):
        contract_fields = dict(oc["output_contract"])
    elif isinstance(oc, dict):
        contract_fields = {k: v for k, v in oc.items() if k not in ("case_id", "id", "case")}

    full_translation = "\n\n".join((s.get("translation") or "") for s in segs)
    alignment = [{"seg_id": s.get("seg_id"), "source_id": s.get("source_id"),
                  "paragraph_id": s.get("paragraph_id"), "section": s.get("section"),
                  "source": s.get("source"), "translation": s.get("translation"),
                  "terms_used": s.get("terms_used"), "unsure": s.get("unsure")} for s in segs]
    sources = [{"source_id": s.get("source_id"), "paragraph_id": s.get("paragraph_id"),
                "seg_id": s.get("seg_id")} for s in segs]

    def build_value(field):
        f = (field or "").lower()
        if f in ("case_id", "id", "case"):
            return case_id
        if "bilingual" in f or "align" in f or "correspond" in f or "pair" in f or "segment" in f:
            return alignment
        if "term" in f or "glossary" in f or "vocab" in f:
            return terms
        if "verif" in f or "check" in f or "audit" in f or "conserv" in f or "fact" in f:
            return verification_checks
        if "source" in f or "evidence" in f or "locat" in f or "refer" in f:
            return sources
        if "uncertain" in f or "unsure" in f or "pending" in f:
            return unsure
        if "change" in f or "record" in f or "log" in f or "history" in f:
            return obj.get("change_records", [])
        if "status" in f or "state" in f:
            return "ok"
        if "translat" in f or "text" in f or "result" in f or "target" in f or "content" in f:
            return full_translation
        return None

    covered = 0
    missing = []
    mapping = {}
    for field in contract_fields:
        val = build_value(field)
        mapping[field] = "populated" if val is not None else "null"
        if val is None:
            missing.append(field)
        else:
            covered += 1

    status = "ok"
    if vcounts["translated"] < len(segs):
        status = "partial"
    if unsure:
        status = "partial" if status == "ok" else status
    if vsum.get("fail", 0) > 0:
        status = "partial" if status == "ok" else status

    result = {
        "case_id": case_id,
        "status": status,
        "sources": sources,
        "uncertainty": unsure,
        "change_records": obj.get("change_records", []),
        "summary": {"segments": len(segs), "translated": vcounts["translated"],
                    "terms": len(terms), "unsure": len(unsure)},
        "verification_counts": vcounts,
    }
    # real contract fields: each present with a real value, or explicit null
    for field in contract_fields:
        result[field] = build_value(field)
    # preserve any other top-level input keys (except output_contract which is replaced by its fields)
    for k, v in oc.items():
        if k != "output_contract" and k not in result:
            result[k] = v
    result["contract_check"] = {"contract_total": len(contract_fields),
                                "contract_covered": covered,
                                "contract_missing": missing,
                                "mapping": mapping}

    write_json(os.path.join(outdir, "result.json"), result)

    # bilingual.md
    md = ["# 双语对照翻译（case %s）\n" % case_id]
    for s in segs:
        md.append("## %s  `%s / %s`\n" % (s.get("seg_id", "?"), s.get("source_id", ""), s.get("section", "")))
        md.append("**原文**：%s\n" % (s.get("source") or ""))
        md.append("**译文**：%s\n" % (s.get("translation") or ""))
        if s.get("terms_used"):
            md.append("_术语_：%s\n" % ", ".join(s["terms_used"]))
        if s.get("unsure"):
            md.append("_未决_：%s\n" % "; ".join(u.get("text", "") + "（" + u.get("reason", "") + "）" if isinstance(u, dict) else str(u) for u in s["unsure"]))
        md.append("")
    write_text(os.path.join(outdir, "bilingual.md"), "\n".join(md))

    # term_table.csv
    if terms:
        keys = ["term_en", "term_zh", "domain", "first_source_id", "first_paragraph_id", "aliases", "notes"]
        with io.open(os.path.join(outdir, "term_table.csv"), "w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, fieldnames=keys, extrasaction="ignore")
            w.writeheader()
            for t in terms:
                row = dict(t)
                row["aliases"] = ";".join(t.get("aliases") or [])
                w.writerow(row)

    # verification_report.md (if present)
    if os.path.exists(vp):
        rep = read_json(vp)
        lines = ["# 译文核验报告", ""]
        lines.append("汇总：%s" % json.dumps(rep.get("summary", {}), ensure_ascii=False))
        lines.append("")
        for f in rep.get("checks", []):
            lines.append("- [%s] %s: %s" % (f.get("level"), f.get("check"), f.get("msg")))
        write_text(os.path.join(outdir, "verification_report.md"), "\n".join(lines))

    _emit({"ok": True, "outdir": outdir, "segments": len(segs), "terms": len(terms),
           "unsure": len(unsure), "status": result["status"],
           "contract_covered": covered, "contract_missing": missing})
    return 0

# ---------------------------------------------------------------------------
# selftest
# ---------------------------------------------------------------------------
def selftest(argv):
    import tempfile, shutil
    tmp = tempfile.mkdtemp(prefix="translation_selftest_")
    try:
        # real paragraph (GAT paper) with term + formula + negation + citation
        material = (
            "# Abstract\n\n"
            "We present graph attention networks (GATs), novel neural network architectures "
            "that operate on graph-structured data, leveraging masked self-attentional layers [1].\n\n"
            "# Method\n\n"
            "Unlike prior work, the attention mechanism does not require costly matrix operations; "
            "the attention score is $e_{ij} = a(W h_i, W h_j)$ and is normalized by softmax over 3.1% dropout."
        )
        write_text(os.path.join(tmp, "material.txt"), material)

        # input bridge
        blocks([os.path.join(tmp, "material.txt"), os.path.join(tmp, "pdf_blocks.json"), "--source-id", "10.17863/CAM.48429"])
        split([os.path.join(tmp, "pdf_blocks.json"), os.path.join(tmp, "segments.json")])
        terms([os.path.join(tmp, "segments.json"), os.path.join(tmp, "terms.candidates.json")])

        bilingual = {"case_id": "selftest-gat", "term_table": [
            {"term_en": "graph attention network", "term_zh": "图注意力网络", "domain": "graph neural networks",
             "first_source_id": "10.17863/CAM.48429", "first_paragraph_id": "p1",
             "aliases": ["GAT", "graph attention networks"], "notes": "社区通用译名"}],
            "segments": [
                {"seg_id": "p1-s0", "source_id": "10.17863/CAM.48429", "paragraph_id": "p1", "section": "Abstract",
                 "source": "We present graph attention networks (GATs), novel neural network architectures that operate on graph-structured data, leveraging masked self-attentional layers [1].",
                 "translation": "我们提出图注意力网络（GAT），一种运行在图结构数据上、利用掩码自注意力层的新型神经网络架构 [1]。",
                 "terms_used": ["graph attention network"], "unsure": []},
                {"seg_id": "p2-s0", "source_id": "10.17863/CAM.48429", "paragraph_id": "p2", "section": "Method",
                 "source": "Unlike prior work, the attention mechanism does not require costly matrix operations; the attention score is $e_{ij} = a(W h_i, W h_j)$ and is normalized by softmax over 3.1% dropout.",
                 "translation": "与先前工作不同，该注意力机制不需要代价高昂的矩阵运算；注意力分数为 $e_{ij} = a(W h_i, W h_j)$，并经 softmax 在 3.1% 的 dropout 上归一化。",
                 "terms_used": ["graph attention network"], "unsure": []},
            ]}
        write_json(os.path.join(tmp, "bilingual.json"), bilingual)
        write_json(os.path.join(tmp, "output_contract.json"),
                   {"output_contract": {"translated_text": "string", "bilingual_alignment": "list",
                                        "term_table": "list", "verification": "list"}})
        verify([os.path.join(tmp, "bilingual.json"), os.path.join(tmp, "verification_report.json")])
        export([os.path.join(tmp, "bilingual.json"), os.path.join(tmp, "out"), os.path.join(tmp, "output_contract.json")])

        r = read_json(os.path.join(tmp, "out", "result.json"))
        assert r["summary"]["segments"] == 2, r
        # real contract fields must be populated with actual values (not null)
        for field in ("translated_text", "bilingual_alignment", "term_table", "verification"):
            assert field in r, "missing contract field %s" % field
            assert r[field] is not None, "contract field %s is null" % field
        assert isinstance(r["translated_text"], str) and r["translated_text"].strip()
        assert isinstance(r["bilingual_alignment"], list) and len(r["bilingual_alignment"]) == 2
        assert isinstance(r["term_table"], list) and len(r["term_table"]) == 1
        assert os.path.exists(os.path.join(tmp, "out", "bilingual.md"))
        assert r["verification_counts"]["fail"] == 0, r["verification_counts"]

        # determinism: run export again, byte-identical result.json (no term-name drift)
        export([os.path.join(tmp, "bilingual.json"), os.path.join(tmp, "out2"), os.path.join(tmp, "output_contract.json")])
        r2 = read_json(os.path.join(tmp, "out2", "result.json"))
        assert json.dumps(r, ensure_ascii=False, sort_keys=True) == json.dumps(r2, ensure_ascii=False, sort_keys=True), "non-deterministic export"

        _emit({"ok": True, "segments": r["summary"]["segments"], "terms": r["summary"]["terms"],
               "status": r["status"], "contract_covered": r["contract_check"]["contract_covered"],
               "deterministic": True})
        return 0
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

# ---------------------------------------------------------------------------
def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return 2
    cmd = sys.argv[1]
    if cmd in ("-h", "--help", "help"):
        print(__doc__)
        return 0
    rest = sys.argv[2:]
    if cmd == "blocks":
        return blocks(rest)
    if cmd == "split":
        return split(rest)
    if cmd == "terms":
        return terms(rest)
    if cmd == "verify":
        return verify(rest)
    if cmd == "export":
        return export(rest)
    if cmd == "selftest":
        return selftest(rest)
    print("unknown command:", cmd)
    print(__doc__)
    return 2

if __name__ == "__main__":
    sys.exit(main())
