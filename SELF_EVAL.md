# 提交前自评 — 文献翻译（术语稳 · 段落全 · 关系准 · 可核验）

## 硬规则勾选
- [ ] 术语全篇唯一译名（脚本跨全篇校验，改译名回填已译段落）
- [ ] 段落不漏不重不错位，seg_id 与 paragraph_id 一一对应
- [ ] 数字/单位/公式/引用原样保留
- [ ] 否定限定因果让步逐词对应（not/only/unless/without/except/but/although/despite/less than/at most）
- [ ] 指代明确（代词补出指代名词）
- [ ] 译不准显式 [UNSURE: 原因] 标注
- [ ] output_contract 字段全部出现，缺失显式 null
- [ ] status 诚实

## 四不变式自评
- 术语稳：term_table 锁定表 + verify term_consistency 无 FAIL
- 段落全：segments 段号连续、seg_id 唯一、无重复无遗漏
- 关系准：number/citation/formula/unit/fact（专名存活）/negation/qualifier 检查
- 可核验：每段指回 source_id+paragraph_id，unsure 与 change_records 完整；verify 逐类统计 PASS/FAIL 与 fail_count

## 五维评分对照（≥73 过关）
- 实际效果 40：从真实材料出发完成全文翻译，术语一致、段落对齐、关系守恒、可回溯原文。
- 使用增益 25：术语表锁定 + 双语对照 + 自动核验，减少人工逐段核对。
- 创新增益 15：术语表驱动 + 分段上下文携带 + 否定/限定关系核验。
- 可靠体验 10：易用/稳定/异常。
- 生态贡献 10：文档/复用/分享。

## 运行自检
```bash
T="$SKILL_DIR/scripts/translate.py"
python3 "$T" blocks /app/work/材料.txt /app/work/pdf_blocks.json --source-id <DOI>
python3 "$T" split /app/work/pdf_blocks.json /app/work/segments.json
python3 "$T" terms /app/work/segments.json /app/work/terms.candidates.json
python3 "$T" verify /app/work/bilingual.json /app/work/verification_report.json
python3 "$T" export /app/work/bilingual.json /app/output /app/work/output_contract.json
python3 "$T" selftest
```
selftest ok=true、verify `fail_count==0`、result.json 合同字段全部非 null 才提交。二次运行 result.json 应 sha256 一致（无译名漂移）。
