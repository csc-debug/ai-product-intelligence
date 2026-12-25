# AI Product Intelligence Platform — Portfolio v1.4

This is an in-place update to the existing portfolio app. It keeps the local SQLite database and adds a safe schema migration plus a pre-migration backup. v1.4 adds Python-based CSV / Excel batch ingestion.

## Navigation

1. **Overview** — explains the six-phase workflow.
2. **Data Intake** — imports CSV / Excel batches or collects permitted retailer product data, preserves original Chinese records, tracks batch status and retries failed rows. It does not show the MDM catalogue or make matching decisions.
3. **Translation** — applies exact approved Brand and Feature Dictionary mappings. Unmapped terms enter a Human Translation Review queue. Model Number is copied without changes.
4. **Matching** — runs exact matching only on Translation-Verified records. Auto Matches bypass the human queue and go to QC. Human exceptions appear in the queue; the existing MDM catalogue is shown in this page.
5. **Product Creation** — creates a complete new MDM product draft after a no-existing-product decision is confirmed.
6. **QC & Insights** — checks matched links, mandatory attributes, standard values, duplicate masters, feature completeness, source traceability and sample audit feedback.
7. **Ready for Use** — lists masters that passed blocking QC checks; optional feature gaps can be shown as accepted warnings.

## Dictionary policy

- `飞利浦`, `飞利浦 Sonicare`, `Philips` and `Philips Sonicare` map to the project-approved label `Sonicare`.
- `松下` maps to `Panasonic`.
- Chinese and English colour / feature values map only when the exact source term has an approved dictionary entry.
- Unmapped source values are never guessed. They go to Human Translation Review. Approving a term adds it to the dictionary with reviewer and version metadata.
- Model Number is copied as-is, including suffixes and separators.
- The current app uses deterministic dictionary matching and explicit rules. It has not yet connected a live LLM translation service or AI Agent.

## Important upgrade notes

- The app uses the same folder name and database file name as v1/v1.2: `data/portfolio_demo.db`.
- On first v1.4 launch, the app automatically creates a backup under `data/backups/` before applying additive schema updates.
- Existing rows, source images, match events, reviews, feedback and QC history are not deleted by the migration.
- Only the four known synthetic seed records from the previous bundle (`RAW-0001`–`RAW-0004`) and their seeded MDM masters (`MDM-0001`–`MDM-0004`) are archived from the active workspace. Their database rows and history remain preserved. Live-crawled and user-added records are not archived.
- Existing v1/v1.2 records are labelled `Legacy - needs review` until their original terms are checked against the approved dictionaries. This avoids silently treating old demo values as approved translations.
- The v1.3 bundled sample records are added with new IDs (`RAW-V13-*` / `MDM-V13-*`) using `INSERT OR IGNORE`; they do not overwrite prior records.
- The ZIP intentionally excludes the local `.db` file. To update an existing installation, extract this ZIP into the same project folder and choose **Replace files**, but do not delete the existing `data` folder.

## Run on Windows

1. Close the old Streamlit terminal window with `Ctrl + C`.
2. Make a manual copy of `data/portfolio_demo.db` if you want an additional backup (the app also makes one automatically on migration).
3. Extract the v1.4 ZIP into the same project folder and choose **Replace files**.
4. Keep `data/portfolio_demo.db` and `data/live_images/` in place. Do not delete the `data` folder.
5. Double-click `START_DEMO.bat`. It uses the `python` command directly (the optional Windows `py` launcher is not required), reuses the local `.venv` if present and installs any updated requirements.
6. Open `http://localhost:8501` if the browser does not open automatically.

If you prefer a new folder, copy the entire old `data` folder (especially `portfolio_demo.db` and `live_images`) into the new folder before launching.

## Fresh installation

1. Install Python 3.11 or newer (Python 3.13 is supported by current Streamlit releases).
2. Extract the ZIP.
3. Double-click `START_DEMO.bat`; it checks `python --version`, creates `.venv` with `python -m venv`, and installs packages. First-time package installation requires internet access.

## Demo walkthrough

1. Data Intake: download the CSV template, create a Pending Batch, process it, inspect imported rows and retry any failed rows. Existing sample Chinese records and retailer/source links are also available.
2. Translation: click **Apply Approved Dictionaries**. Review unmapped brands or feature values, then approve an alias to add it to the dictionary.
3. Matching: click **Run Auto Matching**. Exact unique matches go directly to QC; conflicts and missing/ambiguous cases appear in the Human Review Queue.
4. Product Creation: create and approve a new Master when matching has confirmed no existing product.
5. QC & Insights: run Post-Matching QC and inspect feature gaps, duplicate flags and link validation.
6. Ready for Use: export approved Master Data as CSV.

## Portfolio honesty notes

- The v1.3 sample product names, retailer search URLs and model/feature combinations are illustrative data. They are not verified product catalogue claims.
- The `Sonicare` Brand mapping is a project data policy requested for this portfolio; it should not be generalized to unrelated Philips product categories.
- Oracle-inspired QC controls in this app are a portfolio design, not a claim that these exact rules are an Oracle out-of-the-box checklist.
- This is a local Streamlit / SQLite prototype, not a production MDM system.


## Batch ingestion (v1.4)

The Data Intake page supports CSV / Excel upload, Pending batch staging, Python batch processing in chunks of up to 100 rows per processing chunk, duplicate source detection and retry of failed rows. Each upload is capped at 1,000 non-empty rows for this portfolio demo. Imported records remain in the raw staging layer until the Translation stage is run. This is a lightweight Python workflow; Apache Airflow is not required.
