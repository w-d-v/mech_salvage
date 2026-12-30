#!/usr/bin/env python3
"""
Extract BattleTech 'Mech and component CSVs from a local MegaMek / MegaMekLab
repository or installation directory, formatted to match the
"BattleTech Salvage Tracker" Google Sheet:
  - BattleMechs tab: Variant / Model, Name, Weight Class, Tonnage, Tech Base, Era, Base C-Bill Cost, Cost Basis / Notes, Display Name (Lookup)
  - Lookup tab:      Component Name, Category, Tonnage, Base C-Bill Cost, Tech Base

Usage:
  python megamek_to_salvage_csv.py /path/to/MegaMek --out-dir ./salvage_import
"""

from __future__ import annotations

import argparse
import csv
import re
import zipfile
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable


@dataclass
class MechRow:
    variant_model: str
    name: str
    weight_class: str
    tonnage: float
    tech_base: str
    era: str
    base_cbill_cost: int
    cost_basis: str
    display_name: str


@dataclass
class ComponentRow:
    component_name: str
    category: str
    tonnage: float
    base_cbill_cost: int
    tech_base: str


def weight_class_from_tons(tons: float) -> str:
    if tons <= 35:
        return "Light"
    if tons <= 55:
        return "Medium"
    if tons <= 75:
        return "Heavy"
    return "Assault"


def era_from_year(year: int | None) -> str:
    if year is None:
        return "Unknown"
    if year < 2570:
        return "Age of War / Star League"
    if year <= 3049:
        return "Succession Wars"
    if year <= 3061:
        return "Clan Invasion"
    if year <= 3085:
        return "Civil War / Jihad"
    if year <= 3150:
        return "Dark Age"
    return "ilClan"


def normalize_tech_base(raw: str | None, default: str = "Inner Sphere") -> str:
    if not raw:
        return default
    val = raw.strip().lower()
    if "clan" in val:
        return "Clan"
    if "mixed" in val:
        return "Mixed"
    return "Inner Sphere"


def parse_mtf_text(text: str) -> dict[str, str]:
    data: dict[str, str] = {}
    for line in text.splitlines():
        if ":" not in line:
            continue
        key, val = line.split(":", 1)
        data[key.strip().lower()] = val.strip()
    return data


def parse_blk_text(text: str) -> dict[str, str]:
    data: dict[str, str] = {}
    # MegaMek .blk files use <tag> value </tag> XML-like blocks
    for match in re.finditer(
        r"<([A-Za-z0-9_]+)>\s*(.*?)\s*</\1>",
        text,
        re.DOTALL,
    ):
        tag = match.group(1).strip().lower()
        val = " ".join(match.group(2).split())
        data[tag] = val
    return data


def iter_unit_texts(mechfiles_dir: Path) -> Iterable[tuple[str, str]]:
    if not mechfiles_dir.exists():
        return
    for path in sorted(mechfiles_dir.rglob("*")):
        if path.suffix.lower() in {".mtf", ".blk"} and path.is_file():
            yield path.name, path.read_text(encoding="utf-8", errors="replace")
        elif path.suffix.lower() == ".zip" and path.is_file():
            try:
                with zipfile.ZipFile(path, "r") as zf:
                    for info in zf.infolist():
                        if info.is_dir():
                            continue
                        lower = info.filename.lower()
                        if lower.endswith(".mtf") or lower.endswith(".blk"):
                            raw = zf.read(info.filename).decode("utf-8", errors="replace")
                            yield Path(info.filename).name, raw
            except zipfile.BadZipFile:
                continue


def extract_mechs(repo_root: Path) -> list[MechRow]:
    candidate_dirs = [
        repo_root / "megamek" / "data" / "mechfiles",
        repo_root / "data" / "mechfiles",
        repo_root / "megamek" / "testresources",
        repo_root / "testresources",
    ]
    candidate_dirs.extend(
        path
        for path in repo_root.rglob("*")
        if path.is_dir() and path.name.lower() in {"mechfiles", "mekfiles"}
    )
    rows: list[MechRow] = []
    seen_keys: set[tuple[str, str]] = set()

    for base_dir in candidate_dirs:
        for filename, text in iter_unit_texts(base_dir):
            lower = filename.lower()
            if lower.endswith(".mtf"):
                fields = parse_mtf_text(text)
                chassis = fields.get("chassis", "").strip()
                model = fields.get("model", "").strip()
                mass_str = fields.get("mass", "0")
                tech_raw = fields.get("techbase", "")
                year_raw = fields.get("era", "")
                cost_raw = fields.get("cost", "")
            elif lower.endswith(".blk"):
                fields = parse_blk_text(text)
                chassis = fields.get("name", "").strip()
                model = fields.get("model", "").strip()
                mass_str = fields.get("tonnage", "0")
                tech_raw = fields.get("techbase", "")
                year_raw = fields.get("year", "")
                cost_raw = fields.get("cost", "")
            else:
                continue

            if not chassis and not model:
                continue

            try:
                tons = float(re.findall(r"[0-9]+(?:\.[0-9]+)?", mass_str)[0])
            except (IndexError, ValueError):
                tons = 0.0

            year_match = re.search(r"(19|2[0-9]|3[0-2])[0-9]{2}", year_raw)
            year = int(year_match.group(0)) if year_match else None
            era = era_from_year(year)
            tech_base = normalize_tech_base(tech_raw)

            cost_match = re.search(r"[0-9]+", cost_raw.replace(",", ""))
            cost = int(cost_match.group(0)) if cost_match else 0
            basis = "MegaMek unit file cost" if cost > 0 else "Missing in unit file (verify in MegaMekLab)"

            variant_label = f"{chassis} {model}".strip()
            key = (variant_label.lower(), tech_base.lower())
            if key in seen_keys:
                continue
            seen_keys.add(key)

            short_tech = "IS" if tech_base == "Inner Sphere" else ("Clan" if tech_base == "Clan" else tech_base)
            display_name = f"{variant_label} ({short_tech})" if variant_label else filename

            rows.append(
                MechRow(
                    variant_model=model or variant_label,
                    name=chassis or variant_label,
                    weight_class=weight_class_from_tons(tons) if tons > 0 else "Unknown",
                    tonnage=tons,
                    tech_base=tech_base,
                    era=era,
                    base_cbill_cost=cost,
                    cost_basis=basis,
                    display_name=display_name,
                )
            )

    rows.sort(key=lambda r: (r.tech_base, r.tonnage, r.display_name))
    return rows


def categorize_equipment(name: str, raw_type: str = "") -> str:
    s = f"{name} {raw_type}".lower()
    if "ammo" in s:
        return "Ammunition"
    if "heat sink" in s:
        return "Heat Sinks"
    if any(k in s for k in ("gauss", "autocannon", "ac/", "lb ", "ultra", "rotary", "machine gun", "rifle")):
        return "Ballistic Weapons"
    if any(k in s for k in ("lrm", "srm", "mrm", "atm", "streak", "rocket", "narc", "tag", "arrow")):
        return "Missile Weapons"
    if any(k in s for k in ("laser", "ppc", "flamer", "plasma", "ER ", "pulse")):
        return "Energy Weapons"
    if any(k in s for k in ("artillery", "thumper", "sniper", "long tom", "mortar")):
        return "Artillery/Support Weapons"
    if any(k in s for k in ("endo", "ferro", "structure", "armor", "gyro", "engine", "cockpit", "case")):
        return "Structural/Chassis Components"
    return "Electronics/Equipment"


def extract_components(repo_root: Path) -> list[ComponentRow]:
    """
    Parse literal internal names from MegaMek's equipment source classes as a
    starter component CSV; exact C-bill costs should still be cross-checked
    against TechManual / MegaMekLab Reports.
    """
    src_dirs = [
        repo_root / "megamek" / "src",
        repo_root / "src",
    ]
    candidate_files = list(dict.fromkeys(
        path
        for src_dir in src_dirs
        for common_dir in [src_dir / "megamek" / "common"]
        if common_dir.is_dir()
        for path in common_dir.rglob("*.java")
    ))
    rows: list[ComponentRow] = []
    seen: set[tuple[str, str]] = set()

    pattern = re.compile(r'(?:this\.)?setInternalName\s*\(\s*"([^"]+)"\s*\)')
    for path in candidate_files:
        if not path.exists():
            continue
        text = path.read_text(encoding="utf-8", errors="replace")
        for match in pattern.finditer(text):
            internal_name = match.group(1).strip()
            tech_base = "Clan" if internal_name.upper().startswith("CL") else "Inner Sphere"
            key = (internal_name.lower(), tech_base.lower())
            if key in seen:
                continue
            seen.add(key)
            rows.append(
                ComponentRow(
                    component_name=internal_name,
                    category=categorize_equipment(internal_name),
                    tonnage=0.0,
                    base_cbill_cost=0,
                    tech_base=tech_base,
                )
            )
    rows.sort(key=lambda r: (r.category, r.tech_base, r.component_name))
    return rows


def write_mechs_csv(path: Path, rows: list[MechRow]) -> None:
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow([
            "Variant / Model",
            "Name",
            "Weight Class",
            "Tonnage",
            "Tech Base",
            "Era",
            "Base C-Bill Cost",
            "Cost Basis / Notes",
            "Display Name (Lookup)",
        ])
        for r in rows:
            writer.writerow([
                r.variant_model,
                r.name,
                r.weight_class,
                f"{r.tonnage:.1f}",
                r.tech_base,
                r.era,
                r.base_cbill_cost,
                r.cost_basis,
                r.display_name,
            ])


def write_components_csv(path: Path, rows: list[ComponentRow]) -> None:
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow([
            "Component Name",
            "Category",
            "Tonnage",
            "Base C-Bill Cost",
            "Tech Base",
        ])
        for r in rows:
            writer.writerow([
                r.component_name,
                r.category,
                f"{r.tonnage:.1f}",
                r.base_cbill_cost,
                r.tech_base,
            ])


def main() -> None:
    parser = argparse.ArgumentParser(description="Export MegaMek data to Salvage Tracker CSVs.")
    parser.add_argument("repo_dir", type=Path, help="Path to MegaMek repo or install directory")
    parser.add_argument("--out-dir", type=Path, default=Path("./salvage_import"), help="Output folder")
    args = parser.parse_args()

    args.out_dir.mkdir(parents=True, exist_ok=True)
    mechs = extract_mechs(args.repo_dir)
    components = extract_components(args.repo_dir)

    if len(mechs) < 100:
        print(
            f"Warning: found only {len(mechs)} unit records. "
            "A full MegaMek data directory is needed for hundreds of BattleMechs."
        )

    mechs_csv = args.out_dir / "BattleMechs_import.csv"
    comps_csv = args.out_dir / "Lookup_components_import.csv"

    write_mechs_csv(mechs_csv, mechs)
    write_components_csv(comps_csv, components)

    print(f"Wrote {len(mechs)} BattleMechs to {mechs_csv}")
    print(f"Wrote {len(components)} components to {comps_csv}")


if __name__ == "__main__":
    main()
