# 文献翻译 Skill

按「术语稳 · 段落全 · 关系准 · 可核验」四不变式把科研论文翻译成可回原文、可复核、术语统一的双语对照结果。

## 结构
- `SKILL.md`：完整工作流（硬规则 + 五阶段 + 数据结构 + 输出契约 + 自检）。
- `scripts/translate.py`：`blocks`（文本/JSON 输入桥）/ `split`（切分）/ `terms`（术语预抽）/ `verify`（术语一致性 + 数字/单位/公式/引用/事实/否定限定守恒核验，逐类统计 PASS/FAIL 与 fail_count）/ `export`（真实合同导出：result.json 顶层填充 output_contract 全部字段 + bilingual.md + term_table.csv + verification_report.md）/ `selftest`。
- `reference/`：字段字典、质量清单、故障排查、翻译 schema。
- `templates/result.template.json`：result.json 模板。
- `demo/translation_case/`：真实两段论文翻译案例，含四步流水线产物。
- `SELF_EVAL.md`：提交前自评对照。

## 运行（脚本统一走 `$SKILL_DIR/scripts/translate.py`，不依赖当前目录）
```bash
T="$SKILL_DIR/scripts/translate.py"
python3 "$T" blocks /app/work/材料.txt /app/work/pdf_blocks.json --source-id <DOI>
python3 "$T" split /app/work/pdf_blocks.json /app/work/segments.json
python3 "$T" terms /app/work/segments.json /app/work/terms.candidates.json
python3 "$T" verify /app/work/bilingual.json /app/work/verification_report.json
python3 "$T" export /app/work/bilingual.json /app/output /app/work/output_contract.json
python3 "$T" selftest
```

## 关键词
文献翻译、学术翻译、双语对照、术语一致性、术语表、译文核验、段落对齐、专业翻译、科技翻译。
