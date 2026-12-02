# 提交前质量清单（对照四不变式 + 评分五维）

## 术语稳
- [ ] term_table 锁定表 + verify term_consistency 无 FAIL
- [ ] 同义/变体经 aliases 归一，不另立译名
- [ ] 改译名在 notes 写理由并回填已译段落

## 段落全
- [ ] segments 段号连续、seg_id 唯一、无重复无遗漏
- [ ] 跨页跨栏跨章节不漏段

## 关系准
- [ ] 数字/单位/公式/图表编号/引用 `[n]`/作者-年份 原样保留
- [ ] 专名（数据集/模型/方法名）译后存活或已在术语表锁定（fact 检查）
- [ ] 否定（not/only/unless/without/except/but/although/despite）逐词对应
- [ ] 限定（all/every/at most/less than/approximately）逐词对应
- [ ] 指代明确（代词补出指代名词）

## 可核验
- [ ] 每段指回 source_id + paragraph_id + seg_id
- [ ] unsure 与 change_records 完整

## 合同
- [ ] output_contract 字段全部出现在 result.json，缺失显式 null
- [ ] case_id 正确、status 诚实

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
selftest ok=true、verify `fail_count==0`、result.json 合同字段全部非 null 才提交。二次运行 result.json 与 report 应 sha256 一致（无译名漂移）。
