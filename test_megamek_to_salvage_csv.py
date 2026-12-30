import csv
import tempfile
import unittest
from pathlib import Path

import megamek_to_salvage_csv as converter


class ConverterTests(unittest.TestCase):
    def test_weight_class_boundaries(self) -> None:
        self.assertEqual(converter.weight_class_from_tons(35), "Light")
        self.assertEqual(converter.weight_class_from_tons(55), "Medium")
        self.assertEqual(converter.weight_class_from_tons(75), "Heavy")
        self.assertEqual(converter.weight_class_from_tons(100), "Assault")

    def test_parse_blk_text(self) -> None:
        text = "<Name>Atlas</Name>\n<Model>AS7-D</Model>\n<tonnage>100</tonnage>"
        fields = converter.parse_blk_text(text)
        self.assertEqual(fields["name"], "Atlas")
        self.assertEqual(fields["model"], "AS7-D")
        self.assertEqual(fields["tonnage"], "100")

    def test_extract_mech_from_mtf(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            repo_root = Path(temp_dir)
            mechfiles = repo_root / "megamek" / "data" / "mechfiles"
            mechfiles.mkdir(parents=True)
            (mechfiles / "Atlas_AS7-D.mtf").write_text(
                "chassis: Atlas\n"
                "model: AS7-D\n"
                "mass: 100\n"
                "techbase: Inner Sphere\n"
                "era: 2750\n"
                "cost: 1,234,567\n",
                encoding="utf-8",
            )

            rows = converter.extract_mechs(repo_root)

            self.assertEqual(len(rows), 1)
            self.assertEqual(rows[0].variant_model, "AS7-D")
            self.assertEqual(rows[0].name, "Atlas")
            self.assertEqual(rows[0].base_cbill_cost, 1234567)

    def test_write_csv_headers(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "components.csv"
            converter.write_components_csv(path, [])

            with path.open(newline="", encoding="utf-8") as csv_file:
                header = next(csv.reader(csv_file))

            self.assertEqual(
                header,
                [
                    "Component Name",
                    "Category",
                    "Tonnage",
                    "Base C-Bill Cost",
                    "Tech Base",
                ],
            )

    def test_extract_components_from_individual_equipment_classes(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            repo_root = Path(temp_dir)
            common = repo_root / "megamek" / "src" / "megamek" / "common"
            weapons = common / "weapons"
            weapons.mkdir(parents=True)
            (weapons / "CustomLaser.java").write_text(
                'setInternalName("ISCustomLaser");\n',
                encoding="utf-8",
            )
            (weapons / "CustomMissile.java").write_text(
                'this.setInternalName("CLCustomMissile");\n',
                encoding="utf-8",
            )

            rows = converter.extract_components(repo_root)

            self.assertEqual(
                {row.component_name for row in rows},
                {"ISCustomLaser", "CLCustomMissile"},
            )


if __name__ == "__main__":
    unittest.main()
