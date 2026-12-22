import tempfile
import unittest
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score

from src.data import ROOT, PROCESSED
from src.evaluate import costs
from src.predict import (RISK_THRESHOLD, load_model, mapping, predict_batch,
                         predict_frame, predict_one, prepare)
from src.risk import split
from src.segments import MODELS, customers


class PartB(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.orders, cls.x, cls.xt, cls.y, cls.yt = split()
        cls.model = load_model("v2")

    def test_segmentation(self):
        data = pd.read_csv(PROCESSED / "customer_segments.csv").set_index("customer_id")
        self.assertEqual(len(data), 1048)
        self.assertTrue(data.index.is_unique)
        x = customers(self.orders)
        pipe = joblib.load(MODELS / "segmenter.pkl")
        np.testing.assert_allclose(pipe[0].mean_, x.mean())
        np.testing.assert_array_equal(pipe.predict(x), data.cluster)
        pd.testing.assert_series_equal(mapping(), data.segment)
        self.assertEqual(data.segment.nunique(), 3)
        self.assertTrue(self.orders.customer_id.isin(mapping().index).all())

    def test_versions_and_no_leakage(self):
        self.assertTrue(self.x.index.intersection(self.xt.index).empty)
        self.assertEqual((len(self.y), len(self.yt), self.y.sum(), self.yt.sum()), (3200, 800, 342, 85))
        for version in ["v1", "v2"]:
            model = load_model(version)
            self.assertFalse({"customer_id", "order_id", "refund_requested", "segment",
                              "is_high_value_order"} & set(model.feature_names_in_))
            np.testing.assert_allclose(model[0].statistics_, self.x.median())
            p = model.predict_proba(self.xt)[:, 1]
            self.assertTrue(np.isfinite(p).all() and ((p >= 0) & (p <= 1)).all())
        v1 = load_model("v1")
        np.testing.assert_allclose(v1[1].mean_, v1[0].transform(self.x).mean(axis=0))
        self.assertEqual(v1.family_, "Logistic")
        with self.assertRaises(ValueError):
            load_model("latest")

    def test_selection(self):
        scores = pd.read_csv(MODELS / "cv.csv")
        self.assertEqual(scores.model.value_counts().to_dict(), {"Logistic": 1, "Forest": 9, "XGBoost": 12})
        self.assertEqual(scores.loc[scores.mean_test_score.idxmax(), "model"], self.model.family_)
        np.testing.assert_allclose(scores.filter(regex="^split").mean(axis=1), scores.mean_test_score)
        p = self.model.predict_proba(self.xt)[:, 1]
        self.assertAlmostEqual(roc_auc_score(self.yt, p), .794085, places=5)
        cost = costs(self.yt, p)
        self.assertEqual(cost.INR.tolist(), [6435, 7440, 7725, 8175])
        self.assertEqual(cost.loc[cost.INR.idxmin(), "threshold"], RISK_THRESHOLD)

    def test_serving_parity_all_holdout(self):
        orders = self.orders.loc[self.xt.index]
        expected = self.model.predict_proba(self.xt)[:, 1]
        served = predict_frame(orders)
        np.testing.assert_allclose(served.probability, expected, atol=1e-9, rtol=0)
        np.testing.assert_array_equal(served.human_review, expected >= RISK_THRESHOLD)
        self.assertEqual(served.human_review.sum(), 100)
        self.assertTrue(served.segment.eq(orders.customer_id.map(mapping())).all())
        self.assertTrue(served.explanation.str.contains("log-odds").all())

    def test_single_batch(self):
        sample = self.orders.loc[self.xt.index].head(32)
        singles = [predict_one(order) for order in sample.to_dict("records")]
        with tempfile.TemporaryDirectory(dir=ROOT) as tmp:
            src = Path(tmp) / "input.csv"
            dest = Path(tmp) / "output.csv"
            sample.to_csv(src, index=False)
            batch = predict_batch(src, dest)
            disk = pd.read_csv(dest)
            self.assertEqual(batch.order_id.tolist(), sample.order_id.tolist())
            probs = np.array([s["probability"] for s in singles])
            diff = abs(probs - batch.probability.to_numpy()).max()
            csv_diff = abs(probs - disk.probability.to_numpy()).max()
            print(f"32 orders, max absolute error in memory {diff}, CSV {csv_diff}")
            self.assertLessEqual(diff, 1e-9)
            self.assertLessEqual(csv_diff, 1e-6)
            np.testing.assert_array_equal([s["human_review"] for s in singles], disk.human_review)
            with self.assertRaises(FileExistsError):
                predict_batch(src, dest)

    def test_invalid_input(self):
        order = self.orders.iloc[0].to_dict()
        for changes in [{"refund_requested": 1}, {"customer_id": "unknown"},
                        {"payment_mode": "unknown"}, {"items_count": 0},
                        {"restaurant_rating": np.nan}, {"order_value_inr": np.inf}]:
            with self.assertRaises(ValueError):
                predict_one({**order, **changes})
        del order["customer_age"]
        with self.assertRaises(ValueError):
            predict_one(order)

    def test_identifier_invariance(self):
        sample = self.orders.head(20)
        altered = sample.assign(customer_id="other", order_id="different")
        pd.testing.assert_frame_equal(prepare(sample, self.model), prepare(altered, self.model))
