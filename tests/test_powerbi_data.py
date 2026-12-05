import csv
import tempfile
import unittest
from pathlib import Path

from powerbi_data import (
    PowerBIDataError,
    deduplicate_user_rows,
    load_powerbi_data,
)


class PowerBIDataTests(unittest.TestCase):
    def test_load_powerbi_data_normalizes_export_headers_and_values(self):
        table_rows = {
            "aggreated_transaction": (
                ["State", "Year", "Quarter", "transaction_name", "transaction_count", "transaction_amount"],
                [["andaman-&-nicobar-islands", "2024", "4", "UPI", "12", "450.5"]],
            ),
            "aggreated_user": (
                ["State", "Year", "Quarter", "registered_users", "app_opens", "brand", "count", "percentage"],
                [["Maharashtra", "2024", "4", "100", "250", "Example", "40", "0.4"]],
            ),
            "aggreated_insurance": (
                ["State", "Year", "Quarter", "name", "insurance_count", "insurance_amount"],
                [["Maharashtra", "2024", "4", "Insurance", "5", "1250"]],
            ),
            "map_transaction": (
                ["State", "Year", "Quater", "name", "transaction_count", "transaction_amount"],
                [["Maharashtra", "2024", "4", "Example district", "7", "300"]],
            ),
            "map_user": (
                ["State", "Year", "Quater", "district", "registered_users", "app_opens"],
                [["Maharashtra", "2024", "4", "Example District", "30", "99"]],
            ),
        }

        with tempfile.TemporaryDirectory() as temporary_directory:
            data_directory = Path(temporary_directory)
            for table, (headers, rows) in table_rows.items():
                with (data_directory / f"{table}.csv").open(
                    "w",
                    encoding="utf-8",
                    newline="",
                ) as output:
                    writer = csv.writer(output)
                    writer.writerow(headers)
                    writer.writerows(rows)

            data = load_powerbi_data(data_directory)

        self.assertEqual(data["transactions"][0]["state"], "andaman-and-nicobar-islands")
        self.assertEqual(data["transactions"][0]["quarter"], 4)
        self.assertEqual(data["transactions"][0]["transaction_amount"], 450.5)
        self.assertEqual(data["users"][0]["count"], 40)
        self.assertEqual(data["insurance"][0]["insurance_count"], 5)
        self.assertEqual(data["district_transactions"][0]["quarter"], 4)
        self.assertEqual(data["district_users"][0]["app_opens"], 99)

    def test_load_powerbi_data_reports_missing_exports(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            with self.assertRaisesRegex(PowerBIDataError, "aggreated_transaction.csv"):
                load_powerbi_data(Path(temporary_directory))

    def test_user_snapshots_are_not_counted_once_per_device_brand(self):
        rows = [
            {
                "state": "maharashtra",
                "year": 2024,
                "quarter": 4,
                "brand": "Example A",
                "registered_users": 100,
                "app_opens": 250,
            },
            {
                "state": "maharashtra",
                "year": 2024,
                "quarter": 4,
                "brand": "Example B",
                "registered_users": 100,
                "app_opens": 250,
            },
        ]

        snapshots = deduplicate_user_rows(rows)

        self.assertEqual(len(snapshots), 1)
        self.assertEqual(snapshots[0]["registered_users"], 100)
        self.assertEqual(snapshots[0]["app_opens"], 250)


if __name__ == "__main__":
    unittest.main()
