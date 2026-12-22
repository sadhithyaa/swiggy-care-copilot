import hashlib
import unittest

import numpy as np
import pandas as pd

from src.data import RAW, ROOT, PROCESSED, audit_orders, clean_orders, read_orders, read_tickets
from src.features import build_features
from src.part_a import audit_report, eda_report


class PartA(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = read_orders(RAW / "orders.csv")
        cls.tickets = read_tickets(RAW / "tickets.csv")
        cls.clean = clean_orders(cls.raw)
        cls.model = build_features(cls.clean)

    def test_source_bytes(self):
        expected = {
            "src/generate_data.py": "DC4FB5EB1F681AF6BA52B779080AC26351A16842BA6E4FECB3D3570F7E02262F",
            "data/raw/orders.csv": "71108285001DD77B92CD18ECA6088B4F822A0A49F6569376F5FB144A479B3143",
            "data/raw/tickets.csv": "6C28D84862899288BE3850375F12581D9EBB0B816BD67E73F94941AB33D49482",
            "data/raw/policies.md": "B04DA7E00F19FE3C8913E82FB34EC2021AF2C199591267C56566375ED8BA5F22",
        }
        for path, digest in expected.items():
            self.assertEqual(hashlib.sha256((ROOT / path).read_bytes()).hexdigest().upper(), digest)

    def test_audit(self):
        a = audit_orders(self.raw)
        self.assertEqual(a["shape"], (4080, 21))
        self.assertEqual(a["exact_duplicates"], 80)
        self.assertEqual(a["unique_order_ids"], 4000)
        self.assertEqual(a["total_missing"], 364)
        self.assertEqual(a["conflicting_ids"] + a["invalid_targets"] + a["invalid_dates"], 0)

    def test_tickets(self):
        self.assertEqual(self.tickets.shape, (900, 4))
        self.assertTrue(self.tickets.ticket_id.is_unique)
        self.assertTrue(self.tickets.order_id.isin(self.raw.order_id).all())
        self.assertFalse(self.tickets.isna().any().any())

    def test_clean(self):
        c = self.clean
        self.assertEqual(c.shape, (4000, 22))
        self.assertTrue(c.order_id.is_unique)
        self.assertFalse(c.isna().any().any())
        original = self.raw.drop_duplicates().reset_index(drop=True)
        self.assertTrue(c.order_date.dt.strftime("%d-%m-%Y").eq(original.order_date).all())
        for col, median in [("restaurant_rating", 4.1), ("customer_age", 41)]:
            pd.testing.assert_series_equal(c[col], original[col].fillna(median))
        self.assertTrue(c.is_high_value_order.eq(original.order_value_inr > 705).all())
        self.assertEqual(c.is_high_value_order.sum(), 410)

    def test_invalid_inputs(self):
        conflict = self.raw.iloc[[0]].assign(items_count=100)
        with self.assertRaises(ValueError):
            clean_orders(pd.concat([self.raw, conflict]))
        with self.assertRaises(ValueError):
            clean_orders(self.raw.assign(order_date="31-02-2026"))
        for changes in [{"items_count": 0}, {"promised_eta_min": 0},
                        {"membership_level": "Unknown"}, {"delivery_distance_km": -1}]:
            with self.assertRaises(ValueError):
                build_features(self.clean.head().assign(**changes))

    def test_bands(self):
        sample = self.clean.head(8).assign(delivery_distance_km=[0, 3, 3.1, 6, 6.1, 10, 10.1, 14])
        self.assertEqual(build_features(sample).distance_band.tolist(),
                         ["0-3", "0-3", "3-6", "3-6", "6-10", "6-10", "10+", "10+"])
        self.assertFalse(self.model.distance_band.isna().any())

    def test_features(self):
        c, m = self.clean, self.model
        self.assertTrue(m.order_month.eq(c.order_date.dt.month).all())
        self.assertTrue(m.order_dayofweek.eq(c.order_date.dt.day_of_week).all())
        self.assertTrue(m.is_weekend.eq(m.order_dayofweek >= 5).all())
        self.assertTrue(m.delay_min.eq(c.actual_delivery_min - c.promised_eta_min).all())
        np.testing.assert_allclose(m.delay_ratio * c.promised_eta_min, m.delay_min)
        np.testing.assert_allclose(m.value_per_item * c.items_count, c.order_value_inr)
        for i, name in enumerate(["Basic", "Silver", "Gold"]):
            self.assertTrue((m.membership_level_code.eq(i) == c.membership_level.eq(name)).all())
        for col in ["city_tier", "cuisine_category", "payment_mode", "weather"]:
            self.assertNotIn(col, m)
            for value in c[col].unique():
                self.assertTrue(m[f"{col}_{value}"].eq(c[col].eq(value)).all())

    def test_identifiers_scale_and_target(self):
        original = self.raw.drop_duplicates().reset_index(drop=True)
        for key in ["order_id", "customer_id", "refund_requested"]:
            pd.testing.assert_series_equal(original[key], self.model[key])
        nums = self.clean.select_dtypes("number")
        pd.testing.assert_frame_equal(nums, self.model[nums.columns])
        changed = build_features(self.clean.assign(refund_requested=1-self.clean.refund_requested))
        pd.testing.assert_frame_equal(changed.drop(columns="refund_requested"),
                                      self.model.drop(columns="refund_requested"))

    def test_reproducible_exports(self):
        for name, frame in [("orders_clean", self.clean), ("orders_model", self.model)]:
            self.assertEqual((PROCESSED / f"{name}.csv").read_bytes(),
                             frame.to_csv(index=False, lineterminator="\n").encode())
        for name, text in [("data_audit", audit_report(self.raw, self.tickets, self.clean, self.model)),
                           ("eda_findings", eda_report(self.raw, self.clean))]:
            self.assertEqual((ROOT / f"docs/{name}.md").read_bytes(), text.encode())
