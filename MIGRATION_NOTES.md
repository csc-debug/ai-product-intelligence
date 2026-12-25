# v1.3 In-place Update Notes

**You do not need to import the project as a separate new app.** This update is designed to replace the code files in the existing `ai_product_intelligence_portfolio_v1` folder.

- Keep `data/portfolio_demo.db` and `data/live_images/`.
- The first launch backs up the database to `data/backups/` before adding the new translation dictionary and review tables.
- Existing source records, masters, match events, reviews, image records and feedback are preserved.
- The four known synthetic sample records and their seeded master examples from the previous bundle are hidden from the active workspace (archived, not deleted), so the new Taobao / Lazada Chinese-source examples do not appear mixed with the old placeholder brands. Live-crawled and user-entered records are left untouched.
- Legacy records are moved to a safe `Legacy - needs review` translation state. Run them through the Translation page before they can be matched.
- The new seed sample IDs are unique and do not overwrite old records.

The app does not create a cloud deployment or alter any GitHub repository automatically. It updates the local project files only after you extract the ZIP over the old project folder.


## v1.4 Batch Ingestion Add-on

- Adds `ingestion_batches` and `ingestion_batch_items` tables, plus `batch_id`, `source_fingerprint` and `original_extra_fields` columns on `raw_records`.
- Migration is additive and creates a backup before updating an existing v1.3 database.
- CSV / Excel records are staged first and only enter `raw_records` after a batch is processed.
- Repeated source observations are skipped by retailer + source URL fingerprint; failed rows can be retried.
