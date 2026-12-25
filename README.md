# AI Product Intelligence Platform — Portfolio v1.5

## What's updated
- Compact page layout and grouped components across the main workflow.
- Overview now includes an end-to-end flowchart with Translation and Matching human-review branches.
- Data Intake has Incoming Records, Intake Dashboard, CSV / Excel Import and Live Crawl views.
- Translation is split into Translation Overview and Human Translation Review. Approved Dictionary lookup is automatic.
- Matching runs the current strict Python identity baseline automatically for Translation-Verified records. ML-based and LLM-based engine choices are visible as integration interfaces, but neither model is connected in this build.
- Added a standalone MDM Catalogue page.
- Product Creation status counts are grouped into one compact summary row.
- QC is organized into Data Quality Dashboard, Run QC and Audit & Feedback components.
- A fresh demo workspace contains 112 synthetic incoming observations (6 existing examples + 106 additional examples) and an expanded MDM catalogue.

## Pipeline logic
1. Data Intake preserves original source observations.
2. Python applies exact approved Dictionary mappings to populated controlled fields. Product Name remains in its original form if no exact title mapping exists; Model Number is copied unchanged.
3. Unknown controlled terms remain in Human Translation Review until approved. Once the record is verified, it automatically flows into Matching.
4. Matching uses the current Python strict baseline. Auto Matches go directly to QC; missing / conflicting / ambiguous identities remain in Human Review.
5. Human links are independently checked by Python for exact Brand + Model Number + Colour agreement before proceeding to QC. Confirmed new items go to Product Creation.
6. QC validates Master attributes, matched source links, duplicates, feature completeness and traceability.

## ML / LLM status
The matching page displays ML-based and LLM-based selection interfaces to make the intended architecture clear. They are **not yet connected to executable models** in v1.5. The active decision engine is the strict Python baseline. ML requires labelled Same / Different product pairs and evaluation; LLM requires a configured model endpoint and constrained prompt. The app does not claim AI accuracy that has not been measured.

## Demo data note
The bundled 112 observations are synthetic and intended for workflow demonstrations. They are not live-crawled retailer data or verified product catalogue facts. Existing user-added records are never overwritten by the one-time seed operation. Reset Demo Data will back up the local SQLite database and recreate the bundled dataset, but will remove local imported changes from the active database.

## Run
1. Extract the ZIP.
2. Run `START_DEMO.bat` on Windows.
3. Open the local Streamlit URL shown in the terminal.

The ZIP does not contain a live SQLite database. The app creates or migrates `data/portfolio_demo.db`; existing records are retained by additive migration.
