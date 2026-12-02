# 字段字典 — 双语翻译结果字段

## bilingual.json
| 字段 | 类型 | 必填 | 含义 |
|-|-|-|-|
| case_id | string | 是 | 案例 id |
| term_table[] | list | 是 | 锁定术语表 |
| term_table[].term_en | string | 是 | 原文术语 |
| term_table[].term_zh | string | 是 | 锁定译名（写入即冻结） |
| term_table[].domain | string | 否 | 领域 |
| term_table[].aliases[] | list | 是 | 同义/变体（复数、缩写展开、连字符变体） |
| term_table[].notes | string | 是 | 译法依据；改译名须在此写理由 |
| segments[] | list | 是 | 切分后的段 |
| segments[].seg_id | string | 是 | `paragraph_id-s序号`，唯一 |
| segments[].source_id | string | 是 | 材料 DOI/paper_id |
| segments[].paragraph_id | string | 是 | JATS 段落号（非 PDF 页码） |
| segments[].section | string | 否 | 章节标题 |
| segments[].source | string | 是 | 原文 |
| segments[].translation | string | 是 | 译文 |
| segments[].terms_used[] | list | 是 | 本段实际用到的 term_en |
| segments[].unsure[] | list | 是 | `[UNSURE: 原因]` 清单 |

## 核验检查项（verify）
`term_consistency`（同 term_en 多个译名 FAIL）/ `alignment`（seg_id 重复或译文缺失 FAIL）/ `number`（数字缺失 FAIL）/ `citation`（引用未保留 WARN）/ `formula`（公式未保留 WARN）/ `unit`（单位未保留 WARN）/ `fact`（语料中重复≥2 次的专名译后未存活 FAIL；译文长度比 <0.3 疑似截断 WARN）/ `negation`+`qualifier`（需人工确认 CONFIRM）。
报告 `summary`：`fail`/`warn`/`confirm` 分级计数，`fail_count`（FAIL 总数），`passed`/`total`（总体检查 PASS/FAIL 数），`per_check`（每类 {pass,fail}）。

## result.json 合同字段映射（export）
`output_contract` 的每个字段按字段名语义填真实值：含 `term`/`glossary`/`vocab` → `term_table`；含 `bilingual`/`align`/`correspond`/`pair`/`segment` → 逐段对齐数组 `bilingual_alignment`；含 `verif`/`check`/`audit`/`conserv`/`fact` → `verification`（核验清单）；含 `translat`/`text`/`result`/`target`/`content` → `translated_text`（全文译文）；含 `source`/`evidence`/`locat`/`refer` → `sources`；含 `uncertain`/`unsure`/`pending` → `uncertainty`；`status`/`state` → `ok`；`case_id`/`id`/`case` → `case_id`。无法匹配的字段显式写 `null`；另加 `contract_check`（contract_total/contract_covered/contract_missing）记录覆盖情况。

## 状态优先级
`blocked` > `insufficient_evidence` > `partial`（有未决/降级）> `ok`。
