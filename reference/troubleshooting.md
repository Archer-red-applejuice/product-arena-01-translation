# 故障排查与降级处置

| 症状 | 根因 | 处置 |
|-|-|-|
| 同一术语多个译名 | 未用锁定表 | verify term_consistency 检出 FAIL，统一为锁定译名并回填 |
| 段落漏译/重译/错位 | 跨页跨栏未对齐 | 按 paragraph_id 顺序重排，seg_id 重新编号 |
| 数字缺失/被改 | 翻译时改写数值 | number 检查 FAIL，译文补回原数字 |
| 引用 [n] 丢失 | 翻译时删标记 | citation 检查 WARN，译文补回原标记 |
| 专名（数据集/模型）译后消失 | 意译吞掉实体 | fact 检查 FAIL，译文补回原名或列入术语表 |
| 否定词漏译 | not/only 等被忽略 | negation 检查 CONFIRM，逐词复核 |
| 限定词漏译 | at most/less than 等被忽略 | qualifier 检查 CONFIRM，逐词复核 |
| 代词歧义 | 直译"它/这" | 补出指代名词 |
| 译不准硬编 | 臆造 | 标 `[UNSURE: 原因]`，写入 unsure |
| 原文残缺/语言混杂 | 材料质量问题 | status=partial + uncertainty 说明，只译可确定部分 |
| GBK 控制台报错 | 非 UTF-8 终端 | 脚本已用 _emit 降级 ensure_ascii，不影响产物 |
