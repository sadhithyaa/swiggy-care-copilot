"""Service integration tests using real local inference except for fault injection."""
import json
import logging
import unittest
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch

from fastapi.testclient import TestClient

from app import app, check_services
from src import predict, triage
from src.data import PROCESSED, read_orders
from src.sessions import Sessions, CapacityError


class PartF(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client = TestClient(app).__enter__()
        cls.addClassCleanup(cls.client.__exit__, None, None, None)
        cls.order = read_orders(PROCESSED / "orders_clean.csv").drop(columns="refund_requested").iloc[0].to_dict()

    def setUp(self):
        self.logs = self.enterContext(self.assertLogs("care.requests", logging.INFO))
        self.client.get("/health")

    def ask(self, sid, text):
        return self.client.post("/ask", json={"session_id": sid, "message": text})

    def test_health(self):
        response = self.client.get("/health")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), dict(status="ok", api_version=app.version, model_version="v2",
                                                ticket_classifier=True, policy_retrieval=True, agent=True))
        self.assertGreaterEqual(float(response.headers["X-Processing-Ms"]), 0)
        self.assertIn("/predict-risk", self.client.get("/openapi.json").json()["paths"])

    def test_degraded(self):
        with patch("app.check_grounding", return_value=False):
            state = check_services()
        self.assertFalse(state.agent)
        self.assertFalse(state.policy_retrieval)
        with patch.object(app.state, "health", state):
            self.assertEqual(self.client.get("/health").status_code, 503)
            self.assertEqual(self.ask("test", "Hi").status_code, 503)

    def test_risk(self):
        actual = self.client.post("/predict-risk", json=self.order)
        self.assertEqual(actual.status_code, 200)
        pred = predict.predict_one(self.order)
        for field in ["order_id", "probability", "threshold", "model_version", "human_review"]:
            self.assertEqual(actual.json()[field], pred[field])
        self.assertEqual(actual.json()["classification"] == "high", pred["human_review"])
        self.assertNotIn("customer_id", actual.json())

    def test_risk_validation(self):
        for change in [dict(order_id="ORD1"), dict(items_count=0), dict(customer_id="C9999"),
                       dict(payment_mode="Bitcoin"), dict(refund_requested=0),
                       dict(order_date="2026-02-30"), dict(order_hour=True)]:
            resp = self.client.post("/predict-risk", json={**self.order, **change})
            self.assertEqual(resp.status_code, 422)
            self.assertEqual(resp.json()["request_id"], resp.headers["X-Request-ID"])

    def test_triage(self):
        for text in ["My order is late", "The food was cold and tasted stale when it arrived"]:
            response = self.client.post("/triage", json={"text": text})
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.json(), triage.classify_ticket(text))

    def test_invalid_ticket(self):
        for text in [None, 100, " ", "123!!!", "the and", "x"*2001]:
            self.assertEqual(self.client.post("/triage", json={"text": text}).status_code, 422)

    def test_grounding(self):
        result = self.ask("card", "How long does a card refund take?").json()
        self.assertIn("[P02]", result["answer"])
        self.assertEqual(result["session_id"], "card")
        self.assertEqual(result["observations"], [row["observation"] for row in result["trace"]])
        self.assertEqual(set(result["trace"][0]), {"action", "thought", "action_input", "observation"})
        self.assertEqual(self.ask("card", "What is the capital of Japan?").json()["answer"],
                         "No policy found for this question.")

    def test_isolation_and_followup(self):
        self.ask("alpha", "ORD000266")
        self.ask("beta", "ORD000047")
        for sid, expected, other in [("alpha", "₹100", "ORD000047"), ("beta", "₹50", "ORD000266")]:
            response = self.ask(sid, "Any compensation?").json()
            self.assertIn(expected, response["answer"])
            self.assertNotIn(other, str(response))

    def test_concurrent(self):
        with ThreadPoolExecutor(max_workers=4) as pool:
            requests = [pool.submit(self.ask, f"user{i}", f"My order ORD00000{i}") for i in range(1, 5)]
            for req in requests:
                self.assertEqual(req.result().status_code, 200)
            repeated = [pool.submit(self.ask, "user1", "Any compensation?") for _ in range(3)]
            for req in repeated:
                self.assertIn("ORD000001", req.result().json()["answer"])
        for i in range(1, 5):
            self.assertIn(f"ORD00000{i}", self.ask(f"user{i}", "Any compensation?").json()["answer"])

    def test_session_limits_and_expiry(self):
        sessions = Sessions(1, 30, 1)
        with patch.object(app.state, "sessions", sessions):
            with patch("src.sessions.monotonic", return_value=1):
                self.ask("first", "ORD000266")
                self.assertEqual(self.ask("second", "hello").status_code, 429)
                self.assertEqual(self.ask("first", "hello").status_code, 429)
            with patch("src.sessions.monotonic", return_value=32):
                reply = self.ask("first", "Any compensation?")
                self.assertEqual(reply.status_code, 200)
                self.assertNotIn("ORD000266", reply.text)

    def test_invalid_session(self):
        for sid in ["", "  ", "..", "a/b", " x", "u"*65, None, 0]:
            self.assertEqual(self.ask(sid, "hello").status_code, 422)
        self.assertEqual(self.ask("user", "").status_code, 422)

    def test_safe_exception(self):
        self.ask("recover", "ORD000047")
        def fail(message, session):
            session.facts["order_id"] = "ORD000266"
            raise RuntimeError("private diagnostics")
        with patch("src.sessions.run_agent", side_effect=fail):
            failed = self.ask("recover", "private input")
        self.assertEqual(failed.status_code, 500)
        self.assertEqual(failed.json()["error"], "internal_error")
        self.assertNotIn("private", failed.text)
        self.assertNotIn("Traceback", failed.text)
        self.assertIn("ORD000047", self.ask("recover", "Any compensation?").text)

    def test_log_privacy(self):
        self.ask("PrivateSession", "I am Aarav from Pune. My order ORD000266 was late.")
        self.client.post("/triage?token=Hidden", json={"text": "secret complaint"},
                         headers={"Authorization": "Bearer PrivateKey"})
        self.client.get("/unknown/PrivateRoute")
        self.assertEqual(self.logs.records[-1].getMessage().count("unmatched"), 1)
        for record in self.logs.records:
            raw = record.getMessage()
            self.assertEqual(set(json.loads(raw)), {"timestamp", "request_id", "method", "endpoint",
                                                   "status", "duration_ms", "error"})
            for secret in ["Private", "Aarav", "Pune", "ORD000266", "Hidden", "complaint"]:
                self.assertNotIn(secret, raw)
