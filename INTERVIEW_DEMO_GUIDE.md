# Interview Demo Walkthrough — Portfolio v1.3 (6–8 minutes)

1. **Overview:** explain Raw Data Pool → Dictionary-controlled Translation → Exact Matching → Product Creation → QC → Ready for Use.
2. **Data Intake:** show an original Chinese product record. Explain the immutable raw source, retailer, source link and record ID.
3. **Translation:** apply approved Brand / Feature Dictionaries. Show that `飞利浦 → Sonicare`, `松下 → Panasonic`, `白色 → White`; an unknown term such as `奶白色` or an unregistered brand goes to Human Review, not a guess.
4. **Matching:** run exact matching on verified records. Only one unique exact Brand + Model Number + Colour match is Auto Matched. Any missing / conflicting / ambiguous value goes to the Human Review Queue. The MDM Catalogue is shown here, not on Data Intake.
5. **Product Creation:** show how a confirmed no-match record is converted into a complete MDM draft and approved.
6. **QC & Insights:** run QC. Explain link validation, required attributes, approved value validation, duplicate detection, feature completeness warnings, source traceability and Sample Audit.
7. **Ready for Use:** show the approved MDM output and export CSV.

Be transparent: v1.3 uses deterministic dictionary and exact-match rules. It does not yet call a live LLM translation Agent or claim measured AI accuracy. Sample catalogue rows and retailer search URLs are illustrative only.
