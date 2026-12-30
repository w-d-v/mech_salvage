# Project status

## Workbook status

The work described here is implemented in a user-owned spreadsheet. Users should create their own Google Sheet or upload a compatible workbook copy to their own Drive; this public repository does not include an individual workbook link.

## Work recorded

- Imported 1,334 additional BattleMech rows from the Master Unit List.
- Matched the additions against MegaMek unit records and applied 1,264 loaded costs (ammunition included).
- Left 70 unmatched entries at zero with an unavailable-price note instead of estimating.
- Added 1,147 component names with zero cost/tonnage and missing-data flags.
- Preserved the workbook's existing catalog rows.

The cost source used MegaMek's loaded-cost exporter with `mm-data` commit `611d880`. The original import files and generated patches remain local in `salvage_import/` and are excluded from this public repository until data redistribution terms are verified.

## Planned functionality

- Variant-specific loadouts with component quantities, locations, and ammunition.
- Salvage receipts that increase replacement inventory.
- Repair records that consume available replacement parts and track labor/cost/time.
- Separate per-unit damage/condition from the master unit catalog.
