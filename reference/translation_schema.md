# 文献翻译 Skill — Schema 与核验口径

## 数据流

```
/input/case.json + PDF/文本材料
        │  (S0) 材料抽取（pdf-text-tool/ocr-tool）+ translate.py blocks 输入桥
        ▼
/app/work/pdf_blocks.json          # {blocks:[{source_id,paragraph_id,section,text}]}
        │  (S0) translate.py split
        ▼
/app/work/segments.json            # 句级段落 {segments:[{seg_id,source_id,paragraph_id,section,text,chars}]}
        │  (S1) translate.py terms + Agent 锁定
        ▼
/app/work/terms.json               # 锁定术语表 {terms:[{term_en,term_zh,domain,first_source_id,first_paragraph_id,aliases,notes}]}
        │  (S2) Agent 逐段翻译
        ▼
/app/work/bilingual.json           # {case_id,term_table,segments:[{...,source,translation,terms_used,unsure}]}
        │  (S3) translate.py verify
        ▼
/app/work/verification_report.json # 术语一致/数字/单位/公式/引用/否定限定/段落完整 核验清单
        │  (S4) translate.py export
        ▼
/app/output/{result.json, bilingual.md, term_table.csv, verification_report.md}
```

## 段（segment）字段

| 字段 | 类型 | 说明 |
|-|-|-|
| seg_id | string | `paragraph_id-s序号`，全篇唯一 |
| source_id | string | 材料 DOI/paper_id |
| paragraph_id | string | JATS 段落号（非 PDF 页码） |
| section | string | 章节标题 |
| source | string | 原文段 |
| translation | string | 译文段 |
| terms_used | string[] | 本段实际用到的锁定术语 term_en |
| unsure | object[] | `{text, reason}` 译不准/无法判断部分 |

## 锁定术语表（term）字段

| 字段 | 说明 |
|-|-|
| term_en | 原文术语首选形 |
| term_zh | 锁定译名（冻结；修改须记理由并回填） |
| domain | 学科/领域 |
| first_source_id / first_paragraph_id | 首见位置 |
| aliases | 同义/变体（复数、缩写展开、连字符变体） |
| notes | 译法依据 / 改译名理由 |

## 核验检查项（translate.py verify）

| 检查 | 级别 | 说明 |
|-|-|-|
| term_consistency | FAIL | 同一 term_en 被译成多个译名 |
| alignment（缺译/重复 seg_id） | FAIL | 漏段、重复、段号错位 |
| number | FAIL | 原文数字在译文中缺失 |
| citation | WARN | [n] / 作者-年份 引用未保留 |
| formula | WARN | $…$ / \[…\] / LaTeX 公式未保留 |
| unit | WARN | 数字+单位符号未保留 |
| fact | FAIL/WARN | 重复出现的专名（数据集/模型/方法名）译后未存活 = FAIL；译文长度比 <0.3 提示疑似截断 = WARN |
| negation | CONFIRM | not/only/unless/without/but/although 等需人工确认对应 |
| qualifier | CONFIRM | all/every/at most/less than/approximately 等需人工确认对应 |

FAIL 必须修复；WARN 尽量修复；CONFIRM 逐条人工确认，不能确定则标 `[UNSURE: 原因]`。报告 `summary` 含 `per_check`（每类 PASS/FAIL 计数）、`passed`/`total`（总体守恒/校验 PASS/FAIL 数）与 `fail_count`（FAIL 总数）。

## 评分对照（100 分 + GitHub 5 分）

| 维度 | 分值 |
|-|-|
| 实际效果（完成15/正确15/完整5/可核验5） | 40 |
| 使用增益（质量15/效率5/可验证5） | 25 |
| 创新增益（新增能力5/方法改进5/创新证据5） | 15 |
| 可靠体验（易用3/稳定4/异常3） | 10 |
| 生态贡献（文档3/复用4/分享3） | 10 |
| GitHub 公开链接 | 5 |

## 失败模式

- 术语只写在提示里、无术语表文件、无脚本校验 → 术语稳失分。
- 同一术语多个译名 → 术语稳失分。
- 数字/单位/公式/引用被意译 → 关系准失分。
- 段号断裂、漏段重复 → 段落全失分。
- 译不准硬译、不回原文 → 可核验失分。
