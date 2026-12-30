# BattleTech Salvage Tracker

Tools and project notes for a BattleTech salvage-tracking spreadsheet.

To use the tracker, create your own Google Sheet or upload a copy of a compatible workbook to your own Drive. This repository intentionally does not link to or distribute an individual workbook.

## Current spreadsheet status

- Added 1,334 BattleMech entries from the Master Unit List.
- Applied MegaMek loaded costs to 1,264 of those entries; 70 remain marked as unavailable rather than guessed.
- Added 1,147 component names with missing values flagged; the Lookup catalog has 1,279 entries total.
- Existing source rows were preserved.

The spreadsheet is the live data store. Generated CSVs and raw game data are intentionally not tracked here while their redistribution terms are being verified.

Project code is licensed under GPL-3.0; see [LICENSE](LICENSE).

## Converter

`megamek_to_salvage_csv.py` reads a local MegaMek or MegaMekLab checkout/installation and exports starter CSVs for the spreadsheet. The generated unit-file cost is not the same as the validated loaded-cost patch already applied to the spreadsheet.

```powershell
python .\megamek_to_salvage_csv.py C:\path\to\MegaMek --out-dir .\salvage_import
```

Run the focused tests with:

```powershell
python -m unittest -v
```

## Next design direction

Keep catalog reference data separate from campaign records. A future loadout/inventory workflow can represent each unit variant and installed component, then record salvage as stock-in transactions and repairs as stock-out transactions. This preserves salvage history and makes available replacement counts auditable.

## Data and trademarks

This repository contains project code and notes, not the extracted BattleTech catalogs or MegaMek game data. MegaMek data has its own attribution and non-commercial licensing terms; check the license for the exact source snapshot before redistributing generated data. BattleTech and related marks belong to their respective owners. This project is unofficial and unaffiliated.
