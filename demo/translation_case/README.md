# Demo：术语锁定 + 双语对照翻译 + 关系守恒核验

一个最小但真实的两段论文翻译案例，演示 translate.py 四步流水线：
切分 → 术语抽取 → 核验（术语一致性/数字/引用/否定限定）→ 导出。

- `output_contract.json`：输入契约（`output_contract` 字段占位）；`case_id` 存于 `bilingual.json`。
- `bilingual.json`：切分后的双语结果（2 段 + 1 个锁定术语 + 数字/引用/否定限定保留）。
- `verification_report.json` / `verification_report.md`：`translate.py verify` 产物。
- `result.json` / `bilingual.md` / `term_table.csv`：`translate.py export` 产物。

运行（脚本统一走 `$SKILL_DIR/scripts/translate.py`；运行时 Linux 用 `python3`，本机 Windows 用 `python`，两者产物与退出码一致）：
```bash
PY="${PY:-python3}"            # 本机 Windows 设 PY=python
export SKILL_DIR="$(dirname "$(dirname "$(pwd)")")"   # = 技能根目录
cd demo/translation_case
"$PY" "$SKILL_DIR/scripts/translate.py" verify  bilingual.json verification_report.json
"$PY" "$SKILL_DIR/scripts/translate.py" export  bilingual.json output output_contract.json
"$PY" "$SKILL_DIR/scripts/translate.py" selftest
```

`result.json` 顶层必须包含 `output_contract` 的全部字段真实值（本例：`translated_text`/`bilingual_alignment`/`term_table`/`verification`），`contract_check.contract_missing` 为空。
