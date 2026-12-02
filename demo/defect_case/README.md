# 缺陷样例：数字 + 单位被译漏，verify 应报 FAIL

与 `../translation_case` 唯一的差别：第 2 段译文把原文的 `99.5%` 漏译成了「取得了 准确率的…」，
即同时丢失了数字 `99.5` 和单位 `%`。此样例用于验证关系守恒守卫能捕获漏译，而非证明译文正确。

预期 `translate.py verify`（退出码 0，报告里 `fail_count=1`）：

| 守卫 | 结果 | 说明 |
|-|-|-|
| number | FAIL | 原文 `99.5` 在译文中缺失 |
| unit | WARN（fail=1） | 原文 `%` 未被保留 |
| fact | WARN（fail=1） | 译文长度/原文长度比 < 0.3（疑似截断，启发式） |
| term_consistency / citation / alignment | PASS | 均正常 |

复现（先设 `SKILL_DIR`，运行时 Linux 用 `python3`，本机 Windows 用 `python`）：
```bash
"$PY" "$SKILL_DIR/scripts/translate.py" verify bilingual.json verification_report.json   # 退出码 0
```

产物：`verification_report.json`（`summary.fail_count == 1`）。