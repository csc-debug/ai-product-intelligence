# v1.5 更新说明

1. Overview 加入完整 End-to-End Flowchart。
2. Data Intake 整理为 Incoming Records / Intake Dashboard / CSV-Excel Import / Live Crawl。
3. Translation 拆成 Translation Overview 和 Human Translation Review；通过 Python 自动查 Approved Dictionary。
4. Dictionary 通过的记录自动进入 Matching，不需要手动运行翻译或 Matching。
5. Matching 页面显示 ML-based / LLM-based 两个计划接口；这版实际执行仍是 Python strict baseline，尚未连接 ML 或 LLM。
6. Human Match 保存前，由 Python 再检查 Brand + Model Number + Colour 三项完全一致。
7. 新增 MDM Catalogue 页面。
8. Product Creation / QC 采用更紧凑的组件布局。
9. 新增 106 条 synthetic incoming observations；连同原有 6 条示例，在干净数据库中共 112 条。

注意：模拟数据不是实时爬虫数据。升级采用增量 migration，不会删除原有 SQLite 数据。Reset Demo Data 会先备份数据库，但会清空当前活动 Demo Database 后重新初始化，请谨慎使用。
