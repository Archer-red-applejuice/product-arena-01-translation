---
name: literature-translation
description: 科研文献翻译技能。当任务要求把科研论文（PDF/文本）翻译成中文、生成双语对照结果、统一术语译名、核验译文与原文在数字/单位/公式/文献引用/否定与限定关系上的一致性时使用。Use when a task asks to translate a scientific paper into Chinese, produce a bilingual aligned result, unify terminology across the whole text, or verify that numbers/units/formulas/citations and negation/qualification relations survive translation. 关键词：文献翻译、学术翻译、双语对照、术语一致性、术语表、译文核验、段落对齐、专业翻译、科技翻译。
version: 1.0.0
tags:
  - bohrium
  - science
---

# 文献翻译（术语表驱动 + 双语对照 + 可核验）

把一篇真实科研文献**全文**翻译成**可回原文、可复核、术语统一**的双语对照结果，覆盖标题、摘要、正文、图注、结论的全部段落（不漏段、不摘段落区间）。本技能聚焦四个不变式，逐条用可执行规则和脚本落实，而不是只写在提示里：

1. **术语稳**：同一术语在标题、摘要、正文、图注、结论中使用同一译名；术语表是真实文件，脚本会跨全篇校验译名是否唯一。
2. **段落全**：长文跨页、跨栏、跨章节不漏段、不重复、不错位；段号与原文一一对应。
3. **关系准**：指代对象、否定与限定条件、因果与让步关系、数字单位、公式与文献编号与原文一致。
4. **可核验**：每段译文指回原文的具体段落与句子并说明译法依据；译不准的部分明确标注，不含混。

## 硬规则（违反任何一条都算失败）

1. **术语全篇唯一译名。** 同一术语在标题/摘要/正文/图注/结论用同一译名；脚本跨全篇校验。改译名须在 notes 写理由并回填所有已译段落。
2. **段落不漏不重不错位。** 跨页跨栏跨章节逐段翻译，seg_id 与原文 paragraph_id 一一对应，段号连续。
3. **数字/单位/公式/引用原样保留。** 数值、单位符号、公式标记、图表编号、文献引用 `[n]`/作者-年份 不得改写。
4. **否定限定因果让步逐词对应。** not/only/unless/without/except/but/although/despite/less than/at most 等不得漏译。
5. **指代明确。** 代词翻译后补出指代名词，不得译成歧义"它/这"。
6. **译不准显式标注。** `[UNSURE: 原因]` 标注，禁止含混带过或编造。
7. **合同字段一字不差。** `output_contract` 字段全部出现在 `result.json`，缺失显式 `null`。
8. **状态诚实。** 有未消解冲突标 `source_conflict`、材料不足标 `insufficient_evidence`，不谎报 `ok`。

## 1. 输入契约

运行时输入在 `/input/`：

- `/input/case.json`：含 `output_contract`（本题要求的结构化输出字段）、`case_id`、预算字段。**先读它**，把 `output_contract` 字段名和 `case_id` 记录下来。
- `/input/task.md`：题目要求。
- 科研材料：真实 PDF（`/input/` 下，通常由 `pdf-text-tool` 或 `pdf-render-tool` + `ocr-tool` 读取），或已抽取的文本文件（`material.json` / `primary-material.json` 等）。**读实际文件，不要根据文件名标签臆测内容**。

工作目录 `/app/work`，最终结果与可编辑产物放 `/app/output`。

预算纪律：64 次模型请求、900 秒、单次响应含推理 16384 token。先落骨架、尽早保存诚实的部分交付，再逐步完善。

## 2. 五阶段工作流（脚本段零模型请求，判断由 Agent 推导）

脚本统一用 `python3 "$SKILL_DIR/scripts/translate.py" <子命令>` 调用（`SKILL_DIR` 定位资源，不依赖当前目录，禁裸跑 `python3 translate.py`）。子命令：`blocks`（输入桥）/ `split` / `terms` / `verify` / `export` / `selftest`。
- 首次运行先 `python3 "$SKILL_DIR/scripts/translate.py" selftest` 验证脚本与依赖完好（退出码 0、末行 `deterministic:true` 再继续）。
- 若环境没有可用的 `python3`（如 Windows 上 `python3` 是 WindowsApps 空壳），改用任一可用的 Python 3 解释器（`python` / `py -3`）；脚本仅用标准库，任何 Python 3 均可。

### S0 扫描与切分（脚本，不消耗模型请求）
1. 读 `/input/case.json`，写 `/app/work/case_id.txt`（内容为 case_id）和 `/app/work/output_contract.json`（原样保存 output_contract）。
2. 读材料 PDF/文本，产出 `/app/work/pdf_blocks.json`：`{"blocks":[{"source_id","paragraph_id","section","text"}]}`。source_id 用材料 DOI/paper_id；paragraph_id 用 JATS 段落号（不是 PDF 页码）；section 用标题。**PDF 先抽纯文本**：优先用运行时 `pdf-text-tool` 抽正文；若该工具不可用或报不支持（如 xref-stream 对象流 PDF），退回 Python 提取，任选其一：
   - `python -c "import fitz; d=fitz.open('/input/<材料>.pdf'); open('/app/work/paper.txt','w',encoding='utf-8').write('\n'.join(p.get_text() for p in d))"`（需 pymupdf）
   - 或 `python -c "from pypdf import PdfReader; r=PdfReader('/input/<材料>.pdf'); open('/app/work/paper.txt','w',encoding='utf-8').write('\n'.join((pg.extract_text() or '') for pg in r.pages))"`（需 pypdf）
   抽出的 `/app/work/paper.txt` 再用输入桥切块：`python3 "$SKILL_DIR/scripts/translate.py" blocks /app/work/paper.txt /app/work/pdf_blocks.json [--source-id <DOI>]`（`blocks` 直接吃 txt/md 或已抽取的 JSON：`blocks[]`/`text`/`paragraphs[]`/`material[]`；按空行切段，识别 `#` 标题与编号标题为 section，**标题本身也作为一个独立 block 保留为正文内容，不会被丢弃**）。
3. （可选精细守卫参考）运行 `python3 "$SKILL_DIR/scripts/translate.py" split /app/work/pdf_blocks.json /app/work/segments.json`，把每个 block 按句子边界切成稳定编号句段，供术语预抽与数字/引用守卫细查参考。**注意：最终双语对齐 `bilingual_alignment` 以段落（block）为对齐单元，不是句段**——见 S2。

### S1 术语表抽取与锁定（Agent + 脚本）
1. 先跑 `python3 "$SKILL_DIR/scripts/translate.py" terms /app/work/segments.json /app/work/terms.candidates.json` 预抽候选术语（缩写、首字母大写多词名词、引号内术语）写入 `/app/work/terms.candidates.json`，供你参考但**不是**最终表。
2. Agent 通读 segments，抽取真正的领域术语，写 `/app/work/terms.json`（**锁定术语表**）：
   ```json
   {"terms":[{"term_en":"...","term_zh":"...","domain":"...","first_source_id":"...","first_paragraph_id":"...","aliases":["..."],"notes":"译法依据"}]}
   ```
3. **锁定规则**：`term_zh` 一旦写入即冻结。后续新增术语只能 append，**禁止**静默修改已锁定的 `term_zh`；确需改译名时，必须在 `notes` 写明理由并同步回填所有已译段落（记入 change_records）。同义/变体（复数、缩写展开、连字符变体）通过 `aliases` 归一，不得另立译名。

### S2 分段翻译（Agent，携带上下文 + 锁定术语表）
按阅读顺序**逐段落（block）翻译**：`bilingual.json` 的 `segments` 以**段落为对齐单元**——一个 block 对应一个 segment（`seg_id` = `paragraph_id`，稳号且全篇唯一；`source` = 整段原文；`translation` = 整段译文）。不漏段、不跨段合并、不重复。翻译每段时强制携带：(a) 锁定术语表 `/app/work/terms.json`；(b) 上一段末句作为上下文；(c) 本段所在 section 标题。对每段写 `translation`、`terms_used`（本段实际用到的 term_en 列表）、`unsure`（`[{text, reason}]` 列表，译不准/无法判断的部分，附原因；无未决项写 `[]`）。翻译规则：
- 术语必须用锁定表译名；表内没有的术语先补进 terms.json 再译。
- **数字、单位、公式、图表编号、文献引用标记（如 [1]、[2,5]、作者-年份）原样保留**，不得改写数值或编号。
- 否定、限定、因果、让步关系逐词对应，不得漏译 not/only/unless/without/except/but/although/despite/whereas/less than/at most 等。
- 指代对象翻译后必须明确（必要时补出指代名词），不得译成歧义的"它/这"。
- 无法确定的术语或含义，标 `[UNSURE: 原因]`，禁止含混带过或编造。

增量写 `/app/work/bilingual.json`：`{"case_id","term_table":<terms.json的terms>,"segments":[{"seg_id","source_id","paragraph_id","section","source","translation","terms_used","unsure"}]}`。字段类型：`segments` 是数组、`terms_used` 是字符串数组、`unsure` 是 `[{text, reason}]` 数组（空则 `[]`）；`seg_id` 与原文 `paragraph_id` 一一对应且全篇唯一。

### S3 译文核验（脚本 + Agent）
1. 跑 `python3 "$SKILL_DIR/scripts/translate.py" verify /app/work/bilingual.json /app/work/verification_report.json` → `/app/work/verification_report.json`，自动检查（每类单独统计 PASS/FAIL，报告含 `fail_count` 与 `per_check` 明细）：
   - **术语一致性**：同一 term_en 是否被译成多个不同译名（跨段落扫描）。
   - **数字/单位/公式/引用保留**：source 中的数字、单位符号、公式标记、文献引用标记是否在 translation 中保留。
   - **事实复核（fact）**：①锁定术语落地——`term_en` 出现的段落里，译文须出现锁定的 `term_zh`（或原样保留 `term_en`），容忍中文构词/排版微差（去空格、"的/式/性/化"虚字）；②反复出现的全大写缩写（如 GAT/ICLR/PPI）须原样保留或已在术语表锁定；③译文长度相对原文过短（<0.3）提示疑似截断（WARN）。
   - **否定与限定词**：not/only/unless/without/except/but/although/despite 等是否在译文中找到对应，生成"需人工确认"清单。
   - **段落完整性**：每个 source 段是否有唯一 translation，无孤儿、无重复、seg_id 一一对应。
2. Agent 逐条处理报告中的 FAIL/WARN 项：能确定就修正译文；不确定就在译文中标 `[UNSURE: 原因]` 而不是硬猜。核验结论写进 change_records。若 `fail_count > 0`，导出时 `status` 自动降级为 `partial`。

### S4 导出（脚本）
跑 `python3 "$SKILL_DIR/scripts/translate.py" export /app/work/bilingual.json /app/output /input/case.json` → 在 `/app/output/` 生成（第三参数是含 `output_contract` 的文件：直接传 `/input/case.json` 最稳，也接受 `{"output_contract":{...}}` 包裹形式或裸 `{...}` 字段形式）：
- `result.json`：`output_contract` 的**全部字段真实填充**（术语→term_table、对齐→bilingual_alignment、核验→verification、译文→translated_text，按字段名语义映射真实值；无法计算的字段显式写 `null`）+ `case_id` + `status` + `sources` + `uncertainty` + `change_records` + `summary` + `verification_counts` + `contract_check`（contract_total/contract_covered/contract_missing）。
- `bilingual.md`：段落级双语对照（原文段 / 译文段 / 段号 / 术语标注）。
- `term_table.csv`：锁定术语表。
- `verification_report.md`：核验清单与未决项。

## 3. Schema

### 段（segment）
| 字段 | 说明 |
|-|-|
| seg_id | 稳定编号 `paragraph_id-s序号` |
| source_id / paragraph_id | 回原文定位（JATS 段号，非页码） |
| section | 所在章节标题 |
| source / translation | 原文段 / 译文段 |
| terms_used | 本段实际使用的锁定术语 term_en |
| unsure | `[{text, reason}]` 译不准/无法判断的部分 |

### 锁定术语表（term）
| 字段 | 说明 |
|-|-|
| term_en | 原文术语（首选形） |
| term_zh | 锁定译名（冻结，改需记录理由并回填） |
| domain | 学科/领域 |
| first_source_id / first_paragraph_id | 首见位置 |
| aliases | 同义/变体（复数、缩写展开、连字符变体） |
| notes | 译法依据或改译名理由 |

## 4. 输出契约（result.json）

`result.json` 必须包含 `output_contract` 的**全部原始字段**，并追加：

```json
{
  "case_id": "...",
  "status": "ok | partial | insufficient_evidence | blocked",
  "sources": [{"source_id","paragraph_id","seg_id"}],
  "uncertainty": [{"text","reason"}],
  "change_records": [{"seg_id","field","before","after","reason"}],
  "summary": {"segments":0,"translated":0,"terms":0,"unsure":0,"verification_passed":0,"verification_total":0}
}
```

- `status` 优先级：blocked（材料缺失/无法读取）> insufficient_evidence（材料不足以作答）> partial（有未决/降级）> ok。
- 未报告、无法判断、材料冲突必须写清，不得写成事实。部分结果必须标明其边界。

## 5. 预算与降级

- 脚本段（S0 blocks/split、S1 terms、S3 verify、S4 export）不消耗模型请求，**优先跑**。
- 模型请求只用于：读材料、抽术语、翻译、处理核验报告。不要在脚本能做的事上浪费请求。
- 超时/预算吃紧时：先保证 S0+S2+S4 完整闭环；输出范围以**任务要求与全部要求单元为准**——术语表、核验报告、公式/引用保护均须保留，不得缩减为"核心译文"；核验报告缺失要在 result.json 的 uncertainty 里说明。
- 尽早把 bilingual.json 和 result.json 写到 `/app/output/`（诚实部分交付），再逐步完善。

## 6. 异常与失败模式

| 异常 | 处置 |
|-|-|
| 文字层缺失 / 扫描件 | 用 `pdf-render-tool` 渲染 + `ocr-tool` 识别；无法可靠识别的内容标 `[UNSURE: 无法OCR]` |
| 公式/表格为图片 | 保留位置标记（如 `[公式/图片: paragraph_id]`），不臆造内容 |
| 参考文献无法解析 | 保留原始引用标记，不伪造文献信息 |
| 原文残缺 / 语言混杂 | 在 status=partial 与 uncertainty 中说明，只译可确定部分 |
| 术语无把握 | 标 `[UNSURE: 译名待定]`，不硬译 |

## 7. 质量自检（对照评分，≥73 分过关）

提交前对照打分，不足 73 分先改：

- 实际效果 40：是否真的产出可用的双语对照结果（而非大意/改写）8/15；术语、指代、否定限定、数字单位、公式引用是否与原文一致 10/15；是否覆盖全文段落+图注表头+公式编号+文献引用+术语表条目 4/5；每段能否回原文定位并说明译法依据 4/5。
- 使用增益 25：术语一致率/长文完整率/事实准确率相对基础 Agent 提升是否可验证 15/15（脚本核验提供证据）；是否减少分段/查术语/对照排版/校对时间 5/5。
- 创新增益 15：术语表强制约束与全篇回填、段落级对齐、公式引用保护、译文自检清单等新增能力 13/15。
- 可靠体验 10：调用清晰、可稳定产出、异常有处置 9/10。
- 生态贡献 10：文档/复用/分享 8/10。

## 8. 失败模式（作者自查用，不写入交付）

- 只写提示词"请统一术语"，没有术语表文件与脚本校验 → 术语稳失分。
- 译名不锁定，同一术语多个译法 → 术语稳失分。
- 数字/单位/公式/引用被"意译"掉 → 关系准失分。
- 段落编号断裂、漏段重复 → 段落全失分。
- 译不准硬译、不回原文 → 可核验失分。
