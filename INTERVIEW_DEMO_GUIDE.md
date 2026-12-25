# Interview Demo Guide — v1.5

1. Overview：解释 Data Intake → Translation → Matching → Product Creation (conditional) → QC → Ready for Use。
2. Data Intake：查看 112 条 synthetic demo observations；对比 Incoming Records 与 Intake Dashboard；展示 CSV / Excel batch ingestion。
3. Translation：说明 Python exact dictionary lookup；Unknown terms pause for Human Translation Review；批准后记录会自动重跑。
4. Matching：说明当前启用 Python strict baseline；ML / LLM 是清楚展示的后续模型接口，尚未连接执行模型。
5. MDM Catalogue：展示目前可供匹配的 Master products。
6. Human Review：展示冲突 / 缺失字段案例；人工确认 Existing Product 或 No Existing Product；Python 再验证三项身份字段。
7. Product Creation：只展示 MDM 确认不存在的新品候选。
8. QC：展示 Data Quality Dashboard、QC rules、Audit & Feedback。

数据说明：112 条均为 synthetic demo observations，不是 live-crawled retail records。
