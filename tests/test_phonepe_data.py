import unittest

from dashboard_utils import (
    build_history,
    format_compact_count,
    period_value,
    state_map_chart_options,
)
from phonepe_data import (
    growth_rate,
    normalize_state_name,
    parse_state_transactions,
    parse_state_users,
    parse_transaction_aggregate,
    parse_user_aggregate,
    sum_metric,
)


class PhonePeDataParsingTests(unittest.TestCase):
    def test_transaction_aggregate_extracts_totals_by_category(self):
        payload = {
            "data": {
                "transactionData": [
                    {
                        "name": "Merchant payments",
                        "paymentInstruments": [
                            {"type": "UPI", "count": 3, "amount": 20},
                            {"type": "TOTAL", "count": 12, "amount": 450.5},
                        ],
                    }
                ]
            }
        }

        self.assertEqual(
            parse_transaction_aggregate(payload, 2024, 4),
            [
                {
                    "year": 2024,
                    "quarter": 4,
                    "category": "Merchant payments",
                    "transaction_count": 12,
                    "transaction_value": 450.5,
                }
            ],
        )

    def test_user_aggregate_extracts_country_totals_and_device_share(self):
        payload = {
            "data": {
                "aggregated": {"registeredUsers": 100, "appOpens": 250},
                "usersByDevice": [
                    {"brand": "Example", "count": 40, "percentage": 0.4}
                ],
            }
        }

        country, devices = parse_user_aggregate(payload, 2024, 4)

        self.assertEqual(country["registered_users"], 100)
        self.assertEqual(country["app_opens"], 250)
        self.assertEqual(devices[0]["user_count"], 40)
        self.assertEqual(devices[0]["share"], 0.4)

    def test_user_aggregate_allows_source_periods_without_device_breakdown(self):
        country, devices = parse_user_aggregate(
            {
                "data": {
                    "aggregated": {
                        "registeredUsers": 100,
                        "appOpens": 250,
                    },
                    "usersByDevice": None,
                }
            },
            2024,
            4,
        )

        self.assertEqual(country["registered_users"], 100)
        self.assertEqual(devices, [])

    def test_state_parsers_normalize_labels_and_extract_metrics(self):
        transactions = parse_state_transactions(
            {
                "data": {
                    "hoverDataList": [
                        {
                            "name": "Dadra & Nagar Haveli & Daman & Diu",
                            "metric": [
                                {"type": "TOTAL", "count": 17, "amount": 890}
                            ],
                        }
                    ]
                }
            },
            2024,
            4,
        )
        users = parse_state_users(
            {
                "data": {
                    "hoverData": {
                        "Jammu & Kashmir": {
                            "registeredUsers": 30,
                            "appOpens": 99,
                        }
                    }
                }
            },
            2024,
            4,
        )

        self.assertEqual(
            transactions[0]["state"],
            "dadra-and-nagar-haveli-and-daman-and-diu",
        )
        self.assertEqual(transactions[0]["transaction_count"], 17)
        self.assertEqual(users[0]["state"], "jammu-and-kashmir")
        self.assertEqual(users[0]["registered_users"], 30)

    def test_growth_requires_a_positive_baseline(self):
        self.assertAlmostEqual(growth_rate(125, 100), 25.0)
        self.assertIsNone(growth_rate(125, 0))
        self.assertIsNone(growth_rate(125, -1))

    def test_state_name_aliases_are_applied(self):
        self.assertEqual(normalize_state_name("Orissa"), "odisha")
        self.assertEqual(normalize_state_name("Uttaranchal"), "uttarakhand")

    def test_sum_metric_handles_missing_values(self):
        self.assertEqual(
            sum_metric(
                [
                    {"transaction_count": 12},
                    {"transaction_count": 8},
                    {"transaction_count": None},
                ],
                "transaction_count",
            ),
            20,
        )

    def test_dashboard_formatters_and_period_values(self):
        data = {
            "transactions": [
                {
                    "year": 2024,
                    "quarter": 4,
                    "category": "UPI",
                    "transaction_count": 12,
                    "transaction_value": 450.5,
                }
            ],
            "users": [],
            "devices": [],
            "state_transactions": [
                {
                    "year": 2024,
                    "quarter": 4,
                    "state": "maharashtra",
                    "transaction_count": 7,
                    "transaction_value": 300,
                }
            ],
            "state_users": [],
        }

        self.assertEqual(format_compact_count(1_500_000), "1.50M")
        self.assertEqual(
            period_value(
                "Transactions",
                "Transaction count",
                2024,
                4,
                "maharashtra",
                data,
                "All categories",
            ),
            7,
        )

    def test_dashboard_history_and_state_map_chart_are_structured(self):
        data = {
            "transactions": [
                {
                    "year": 2023,
                    "quarter": 4,
                    "category": "UPI",
                    "transaction_count": 10,
                    "transaction_value": 100,
                },
                {
                    "year": 2024,
                    "quarter": 4,
                    "category": "UPI",
                    "transaction_count": 20,
                    "transaction_value": 200,
                },
            ],
            "users": [],
            "devices": [],
            "state_transactions": [],
            "state_users": [],
        }
        history = build_history(
            "Transactions",
            "Transaction count",
            None,
            data,
            "UPI",
            "Quarterly",
            2024,
            4,
        )
        chart_options = state_map_chart_options(
            [
                {
                    "state": "maharashtra",
                    "transaction_count": 20,
                }
            ],
            "transaction_count",
            "maharashtra",
        )

        self.assertEqual([point["value"] for point in history], [10, 20])
        self.assertEqual(chart_options["series"][1]["type"], "scatter")
        self.assertEqual(len(chart_options["series"][1]["data"]), 1)
        self.assertEqual(
            chart_options["series"][1]["data"][0]["itemStyle"]["color"],
            "#D946EF",
        )
        self.assertGreater(
            len(chart_options["series"][0]["data"]),
            20,
        )


if __name__ == "__main__":
    unittest.main()
