import math
import unittest

import numpy as np
import torch
from scipy.sparse import load_npz
from sklearn.metrics import f1_score

from src.data import PROCESSED
from src.text import clean_text, preprocess, tfidf_manual, vectorizer
from src.ticket_model import embed
from src.train_tickets import dataset
from src.triage import classify_ticket, deep_model, linear_model, selected


class PartC(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        torch.set_num_threads(2)
        cls.t, cls.labels, cls.y, cls.train, cls.test = dataset()

    def test_cleaning(self):
        s = "LATE! @support #worstservice order #ORD000123 42 https://help.example/t/23"
        self.assertEqual(clean_text(s), ["late"])
        self.assertEqual(clean_text("ORD000123 www.example.com #urgent @shop"), [])
        self.assertEqual(preprocess("The orders were delayed"), ["order", "delay"])

    def test_manual(self):
        self.assertAlmostEqual(tfidf_manual(["late late food", "cold food"], 0, "late"),
                               2 / 3 * math.log(2))
        self.assertEqual(tfidf_manual(["late", "food"], 0, "food"), 0)
        self.assertEqual(tfidf_manual(["late", "late"], 0, "late"), 0)

    def test_encoding_split(self):
        np.testing.assert_array_equal(self.labels.inverse_transform(self.y), self.t.category)
        self.assertFalse(set(self.train) & set(self.test))
        np.testing.assert_array_equal(np.bincount(self.y[self.train]), [120]*6)
        np.testing.assert_array_equal(np.bincount(self.y[self.test]), [30]*6)

    def test_matrices(self):
        for name in ["bow", "tfidf"]:
            vec = vectorizer(name).fit(self.t.ticket_text.iloc[self.train])
            got = load_npz(PROCESSED / f"ticket_{name}.npz")
            np.testing.assert_allclose(got.toarray(), vec.transform(self.t.ticket_text).toarray())
            self.assertEqual(vec.vocabulary_, linear_model()[0].vocabulary_)
            if name == "tfidf":
                np.testing.assert_allclose(vec.idf_, linear_model()[0].idf_)

    def test_embeddings(self):
        x = np.load(PROCESSED / "ticket_embeddings.npy")
        self.assertEqual(x.shape, (900, 384))
        np.testing.assert_allclose(np.linalg.norm(x, axis=1), 1, atol=1e-5)
        np.testing.assert_allclose(embed(self.t.ticket_text.head(3)), x[:3], atol=1e-5)

    def test_checkpoints(self):
        model, classes, losses = deep_model()
        self.assertFalse(model.training)
        self.assertEqual(classes, self.labels.classes_.tolist())
        self.assertEqual(sorted(losses), list(range(10, 101, 10)))
        self.assertTrue(np.isfinite(list(losses.values())).all())
        x = np.load(PROCESSED / "ticket_embeddings.npy")
        with torch.inference_mode():
            pred = model(torch.from_numpy(x[self.test])).argmax(1).numpy()
        linear = self.labels.transform(linear_model().predict(self.t.ticket_text.iloc[self.test]))
        scores = {k: f1_score(self.y[self.test], p, average="macro")
                  for k, p in [("tfidf", linear), ("mlp", pred)]}
        self.assertEqual(selected(), max(scores, key=scores.get))
        self.assertGreaterEqual(scores["tfidf"], .85)
        self.assertIs(deep_model()[0], model)
        self.assertIs(linear_model(), linear_model())

    def test_inference(self):
        result = classify_ticket("my order has not arrived and it is late")
        self.assertEqual(result["category"], "late_delivery")
        self.assertTrue(0 <= result["confidence"] <= 1)
        self.assertEqual(result["human_review"], result["confidence"] < .60)

    def test_invalid(self):
        for value in ["", None, 23, "   ", "!!! 123", "https://example.org", "#tag", "the and"]:
            with self.assertRaises(ValueError):
                classify_ticket(value)
