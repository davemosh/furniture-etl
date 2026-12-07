import unittest
from datetime import date

import pandas as pd

from clean_payments import clean_payments
from clean_showroom import clean_showroom, parse_date
from clean_web import clean_web

WEB_COLUMNS = ["order_id", "created_at", "customer_name", "phone", "city",
               "sku", "qty", "unit_price", "discount", "status"]


def web_row(**changes):
    row = {"order_id": "W-1", "created_at": "2026-11-11T07:44:45+03:00", "customer_name": " juma ALLY ",
           "phone": "0712345678", "city": "dsm", "sku": "mb-1001", "qty": "2",
           "unit_price": "1,450,000", "discount": "0", "status": "COMPLETED"}
    row.update(changes)
    return row


def run_web(*rows):
    return clean_web(pd.DataFrame(list(rows), columns=WEB_COLUMNS), {"MB-1001"})


class WebTests(unittest.TestCase):
    def test_messy_row_is_cleaned(self):
        clean, rejects = run_web(web_row())
        row = clean.iloc[0]
        self.assertEqual(len(rejects), 0)
        self.assertEqual(row["sku"], "MB-1001")
        self.assertEqual(row["city"], "Dar es Salaam")
        self.assertEqual(row["status"], "completed")
        self.assertEqual(row["customer_name"], "Juma Ally")
        self.assertEqual(row["phone"], "+255712345678")
        self.assertEqual(row["line_total"], 2900000)

    def test_duplicate_order_is_rejected(self):
        clean, rejects = run_web(web_row(), web_row())
        self.assertEqual(len(clean), 1)
        self.assertEqual(rejects.iloc[0]["reason"], "duplicate")

    def test_future_date_is_rejected(self):
        _, rejects = run_web(web_row(created_at="2099-01-01 10:00"))
        self.assertEqual(rejects.iloc[0]["reason"], "future_date")

    def test_word_quantity_is_rejected_not_guessed(self):
        _, rejects = run_web(web_row(qty="two"))
        self.assertEqual(rejects.iloc[0]["reason"], "bad_quantity")

    def test_unknown_sku_is_rejected(self):
        _, rejects = run_web(web_row(sku="MB-9999"))
        self.assertEqual(rejects.iloc[0]["reason"], "unknown_sku")


class ShowroomTests(unittest.TestCase):
    def test_dates_are_read_day_first(self):
        self.assertEqual(parse_date("02/12/2026"), date(2026, 12, 2))
        self.assertEqual(parse_date("23-11-26"), date(2026, 11, 23))
        self.assertIsNone(parse_date("45/13/2026"))

    def test_item_alias_is_matched(self):
        products = pd.DataFrame({"product_id": ["MB-1001"], "name": ["3-Seater Sofa"]})
        raw = pd.DataFrame([{"receipt_no": "R1", "date": "02/11/2026", "branch": "DSM Mikocheni",
                             "item": "three seater sofa", "quantity": "1", "price_tsh": "TSh 1,450,000",
                             "payment_method": "M-Pesa", "salesperson": "Asha"}])
        clean, rejects = clean_showroom(raw, products)
        self.assertEqual(len(rejects), 0)
        self.assertEqual(clean.iloc[0]["sku"], "MB-1001")
        self.assertEqual(clean.iloc[0]["city"], "Dar es Salaam")


class PaymentTests(unittest.TestCase):
    def test_duplicates_and_unmatched_are_separated(self):
        def pay(ref, order):
            return {"payment_ref": ref, "order_ref": order, "method": "mpesa",
                    "amount_tzs": 1000, "paid_at": "2026-11-11T10:00:00", "status": "success"}
        raw = pd.DataFrame([pay("P1", "W-1"), pay("P1", "W-1"), pay("P2", "W-2"), pay("P3", "W-9")])
        clean, rejects, unmatched = clean_payments(raw, {"W-1"}, {"W-2"})
        self.assertEqual(len(clean), 1)
        self.assertEqual(rejects.iloc[0]["reason"], "duplicate")
        self.assertEqual(sorted(unmatched["reason"]), ["no_such_order", "order_rejected"])


if __name__ == "__main__":
    unittest.main()