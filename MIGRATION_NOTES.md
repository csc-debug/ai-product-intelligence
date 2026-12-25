# v1.5 Migration Notes

- Schema version increments to 5.
- Migration is additive and backs up the local SQLite file before schema updates.
- Adds the 106 additional demo observations once, detected by `RAW-DEMO-112`; it does not overwrite user-created rows.
- Adds 10 synthetic Master Product examples to the MDM Catalogue once with the demo records.
- Existing source records, images, matching events, reviews, feedback and QC history are retained.
- The active workflow automatically processes pending Dictionary checks and strict Python matching at app startup.
