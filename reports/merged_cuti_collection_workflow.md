# Cu-Ti 数据采集流程合并报告

生成日期：2026-07-03  
合并来源：

- `cu-ti-mac`：以专利实施例、专利表格、同族专利去重和高强钛铜板带/箔材数据为主。
- `CU-Ti-taishiji/CuTi_database`：以期刊文献、全文证据、方法字段补全、阶段统计和目标窗口筛选为主。

## 1. 采集目标

目标是建立一个可持续扩展、可追溯、可复核的 Cu-Ti 及 Cu-Ti-X 合金数据库，用于整理：

**成分 -> 工艺路线 -> 最终状态/测试条件 -> 力学性能 -> 来源证据**

优先字段是屈服强度、抗拉强度和延伸率。硬度、电导率、弯曲性能、测试方向、试样尺寸、测试标准、应变速率等作为重要辅助字段保存，但不能替代力学性能主线。

当前推荐的目标窗口定义为：

| 指标 | 阈值 |
|---|---:|
| YS / Rp0.2 | >= 900 MPa |
| UTS | >= 1000 MPa |
| EL | >= 6% |

## 2. 数据范围

纳入范围：

- 二元 Cu-Ti。
- Cu-Ti-Fe、Cu-Ti-Cr、Cu-Ti-Mg、Cu-Ti-Si、Cu-Ti-Zr、Cu-Ti-Nb、Cu-Ti-Co、Cu-Ti-Ag 等微合金化体系。
- 板、带、箔、线材、连接器材料、弹性铜合金、冷轧/时效/多级热机械处理材料。
- 文献全文、开放 HTML、专利实施例、专利表格、明确正文数值。

低优先级或需单独标记的范围：

- 粉末冶金、复合材料、增材制造、HPT 等非典型板带工艺。
- Cu-Ni-Ti、Cu-Cr-Zr、Cu-Ni-Si、Cu-Be、Cu-Ni-Sn、纯铜或非 Cu 基体系。
- 只适合作为比较体系的线材、块体或低强高导体系。

排除或不得进入结构化性能表的内容：

- 只来自标题、摘要泛泛表述、权利要求、优选范围、发明内容、性能阈值的数值。
- 只描述“提高了 X%”但没有基准绝对值的性能。
- 不能确认 DOI/标题对应关系的二级网页、推荐文章片段或搜索结果片段。

## 3. 总体工作流

每一轮采集都应按小批次推进，避免一次性大规模写入后无法审计。

1. 读取项目状态：`progress.json`、数据库 CSV、最新 `reports/batch_*.md`、最新日志。
2. 建立去重索引：DOI、规范化题名、专利公开号、专利族号、已有 `record_id`、本地 PDF/HTML 路径。
3. 选择一个窄主题：目标窗口候选、缺全文的高价值文献、未处理专利队列、某一合金体系或某一方法字段清理。
4. 检索并保存元数据：只保存对后续有价值的候选；低相关文献要明确标记排除原因。
5. 获取合法全文或公开页面：优先开放 PDF、出版社 HTML、J-STAGE/PMC/MDPI 等开放页面、Google Patents 公共页。
6. 抽取结构化记录：一条记录只代表一个成分、一个工艺路线、一个最终状态、一个测试条件和一组性能。
7. 为每个关键值写证据行：页码、表号、图号、原文句子、数据来源类型、是否数字化、置信度、复核状态。
8. 运行校验和 Excel 导出。
9. 写批次报告、日志和更新 `progress.json`。
10. 记录下一轮主题和未解决问题。

## 4. 文献采集流程

文献检索优先使用公开元数据和合法全文来源：

- Crossref、OpenAlex、Semantic Scholar。
- 出版社页面、开放 PDF、J-STAGE、PMC、MDPI、机构仓储、作者上传全文。
- 本地 `papers/pdf/` 和 `papers/fulltext/`。

常用检索词：

- `Cu-Ti alloy cold rolling aging tensile strength elongation`
- `Cu-3Ti tensile properties aging`
- `Cu-4Ti aging hardness tensile`
- `Cu-Ti-Fe alloy tensile aging`
- `Cu-Ti-Cr alloy mechanical properties`
- `copper titanium alloy thermomechanical treatment`
- `Cu-Ti 0.2% proof stress elongation IACS`

文献相关性建议分级：

| 等级 | 口径 |
|---|---|
| A | 有成分、工艺和拉伸性能，适合结构化抽取 |
| B | 有成分、工艺和部分性能，例如 UTS/EL、硬度或电导率 |
| C | 主题相关但性能不完整，或属于比较体系 |
| D | 弱相关、非 Cu-Ti 主体系、不可用或排除 |

全文不可得但高价值的文献进入 `pending_fulltext.csv`。不要为了填数值而从摘要、结论或检索片段推断缺失字段。

## 5. 专利采集流程

专利是重要来源，但只能从公开实验数据抽取。

优先来源：

- Google Patents、Espacenet、WIPO、USPTO。
- J-PlatPat / 日本公开号、CNIPA/Google Patents CN 页面、KR/TW 公开页面。
- 企业或机构重点：JX/Nippon Mining/Nikko、DOWA、NGK、Mitsubishi、Kobe、Furukawa、Boway/博威、中南大学、有研、北冶。

常用检索词：

- `C1990`
- `NKT322`
- `titanium copper`
- `copper titanium`
- `Cu-Ti based copper alloy sheet`
- `high strength titanium copper strip foil`
- `0.2% proof stress elongation IACS`
- `钛铜`
- `铜钛合金`
- `钛铜带材`
- `弹性铜合金`
- `连接器`

专利抽取规则：

- 可以抽取：实施例、比较例、表格、明确样品编号、明确测试值、明确工艺样品。
- 不可以抽取：权利要求、发明内容、优选范围、宽泛成分范围、性能阈值。
- 如果表格 A 给成分、表格 B 给性能，必须确认样品编号能逐一对应。
- 如果工艺只给范围而非逐样品固定值，可以保留记录，但必须标记人工复核。
- 同族专利要记录 `duplicate_of`，保留数据最完整、证据最清楚的公开版本作为主来源。

## 6. 记录拆分粒度

`mechanical_properties.csv` 的一行代表：

**一个确定成分 + 一条有序工艺路线 + 一个最终状态 + 一个测试方向/条件 + 一组对应性能**

以下任意变化都要拆成新行：

- 合金成分变化。
- 固溶、预时效、冷轧、再时效、退火条件变化。
- 冷轧压下率、最终厚度、材料形态变化。
- RD/TD/LD 或其他测试方向变化。
- 拉伸、弯曲、硬度、导电率对应的状态不同。
- 实施例号或比较例号不同。

不要把不同图、不同表、不同状态中的数值拼成一条“看起来完整”的记录。

## 7. 字段和单位规范

推荐保留两类表：

- 主表：`literature_master.csv`、`patent_candidates.csv`。
- 结构化表：`mechanical_properties.csv`、`compositions.csv`、`processing_routes.csv`、`extraction_evidence.csv`。

单位规范：

| 字段 | 规范 |
|---|---|
| 成分 | wt.%；除非来源只给 at.% 且未批准换算，否则不要随意换算 |
| 温度 | C |
| 时间 | min |
| 厚度 | mm |
| 强度 | MPa |
| 延伸率 | % |
| 电导率 | %IACS 或 MS/m，保留来源单位 |
| 硬度 | 保留 HV/HRB/HB 等尺度，不混算 |

缺失值必须留空，不填 `0`。`room temperature` 不等于可以填 `25 C`，除非来源写出明确数字。

## 8. 证据表规则

每个结构化关键值都要有证据。证据行至少包括：

- `evidence_id`
- `record_id`
- `paper_id` / `patent_id` / `source_id`
- `field_name`
- `extracted_value`
- `unit`
- `source_page`
- `source_table`
- `source_figure`
- `source_sentence`
- `data_source_type`
- `digitized`
- `confidence`
- `verification_status`
- `notes`

证据优先级：

1. 全文表格、专利表格。
2. 全文正文明确句子、专利正文明确句子。
3. 开放 HTML 表格。
4. 经批准的图像数字化。
5. DOI/标题匹配的摘要或出版社预览。

图像数字化只能在明确批准后做，并要记录方法和不确定度。

## 9. 质量控制

每批结束至少检查：

- YS 是否大于 UTS。
- 延伸率是否误录成小数。
- 冷轧压下率是否在 0-100%。
- 成分和 Cu balance 是否合理。
- `processing_route_text` 是否按真实顺序描述。
- 每个关键性能是否有证据。
- 测试方向、延伸率定义、屈服定义是否缺失。
- 专利同族和重复实施例是否重复进入训练集。
- 中置信或预览来源是否标记人工复核。

常用 QA flags：

- `MISSING_COMPOSITION`
- `MISSING_PROCESS_ROUTE`
- `MISSING_TEST_DIRECTION`
- `MISSING_YIELD_DEFINITION`
- `UNKNOWN_ELONGATION_DEFINITION`
- `MISSING_SPECIMEN_GEOMETRY`
- `PREVIEW_ONLY`
- `SECONDARY_SOURCE`
- `FIGURE_DIGITIZED`
- `POSSIBLE_DUPLICATE`
- `SCOPE_COMPARATOR`
- `LOW_CONFIDENCE`

## 10. 合并两个数据库时的特别注意

两台机器的数据库不能直接拼接。

已发现的系统性问题：

- 两边有相同 `paper_id` 指向不同 DOI/题名。
- 两边有相同 `record_id` 指向不同来源和不同性能状态。
- Mac 版包含 `patent_candidates.csv`，台式机版没有。
- Mac 版 `mechanical_properties.csv` 多一个 `needs_manual_review` 列。
- 当前证据表有时把专利 ID 暂放在 `paper_id` 字段，语义上应迁移为统一 `source_id` 或显式 `patent_id`。

推荐合并策略：

1. 先创建 canonical source map。
2. 文献按 DOI 优先去重，无 DOI 时按规范化标题、作者、年份去重。
3. 专利按公开号、申请号、同族号、优先权和实施例表去重。
4. 给来源重新生成全局 `source_id`，例如 `SRC_LIT_2025_0003`、`SRC_PAT_2016_0003`。
5. 给记录重新生成全局 `record_id`，不要沿用两边旧 ID。
6. 原始 `paper_id`、`patent_id`、旧 `record_id` 保留在 legacy 字段，便于追溯。
7. 合并后重新跑完整校验和目标窗口统计。

## 11. 每批交付物

每一批采集结束都要留下：

- 更新后的 CSV。
- 更新后的 Excel：`database/CuTi_mechanical_database.xlsx`。
- 批次报告：`reports/batch_YYYYMMDD_NNN.md`。
- 机器可读日志：`logs/batch_YYYYMMDD_NNN.json` 或 `logs/run_YYYYMMDD_NNN.log`。
- 更新后的 `progress.json`。
- 如有全文或网页：保存到 `papers/pdf/`、`papers/fulltext/` 或 `tmp/patent_pages/`。

批次报告应包含：

- 本批主题。
- 搜索词和来源。
- 新增文献/专利。
- 新增性能记录和证据行。
- 完整 YS+UTS+EL 数量。
- 目标窗口候选。
- 低置信、人工复核和同族重复问题。
- 运行过的校验/导出命令。
- 下一批建议。

## 12. 现有两份成果的定位

| 数据库 | 主要价值 | 当前限制 |
|---|---|---|
| `cu-ti-mac` | 专利实施例表格多，完整 YS+UTS+EL 和目标窗口候选多 | 专利同族、测试方向、逐样品工艺参数和 `paper_id`/专利 ID 语义需清理 |
| `CU-Ti-taishiji/CuTi_database` | 文献覆盖更广，全文证据、方法字段和阶段统计更成熟 | 目标窗口候选少，很多高价值记录仍需全文获取和人工复核 |

建议后续路线：

1. 先建立统一 source/record ID，不直接拼 CSV。
2. 保留台式机版的文献审计和统计流程。
3. 吸收 Mac 版的专利队列、专利抽取规则和专利实施例数据。
4. 优先复核目标窗口记录，再扩展新搜索。
5. 最终输出多个数据层：原始可追溯库、完整拉伸库、高置信库、人工复核通过库、机器学习候选库。
