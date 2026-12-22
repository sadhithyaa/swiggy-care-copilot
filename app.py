"""Local FastAPI interface to the existing synthetic care services."""
import json
import logging
import os
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from time import perf_counter
from uuid import uuid4

from fastapi import FastAPI, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException

from src import agent, predict, triage
from src.api_models import Classification, Error, Health, Order, Question, Reply, Risk, Ticket
from src.data import PROCESSED, read_orders
from src.llm import check_grounding
from src.memory import Memory
from src.sessions import Sessions, CapacityError

VERSION = "1.0.0"
log = logging.getLogger("care.requests")
log.setLevel(logging.INFO)
log.propagate = False
if not log.handlers:
    log.addHandler(logging.StreamHandler())


def check_services() -> Health:
    """Run local startup probes on real artifacts, using a disposable agent session."""
    version = None
    tickets = policy = orchestrator = False
    try:
        sample = read_orders(PROCESSED / "orders_clean.csv").drop(columns="refund_requested").iloc[0]
        score = predict.predict_one(sample.to_dict())
        if 0 <= score["probability"] <= 1 and score["model_version"] == "v2":
            version = score["model_version"]
    except Exception:
        logging.warning("Risk initialization failed")
    try:
        probe = triage.classify_ticket("my order has not arrived and it is late")
        tickets = bool(probe["category"]) and 0 <= probe["confidence"] <= 1
    except Exception:
        logging.warning("Classifier initialization failed")
    try:
        policy = check_grounding()
    except Exception:
        logging.warning("Policy initialization failed")
    try:
        session = Memory()
        probe = agent.run_agent("ORD000266 was late", session)
        orchestrator = (probe["trace"][-1]["observation"].get("compensation_inr") == 100
                        and session.get("order_id") == "ORD000266")
    except Exception:
        logging.warning("Agent initialization failed")
    ready = all((version, tickets, policy, orchestrator))
    return Health(status="ok" if ready else "degraded", api_version=VERSION, model_version=version,
                  ticket_classifier=tickets, policy_retrieval=policy, agent=ready)


@asynccontextmanager
async def lifespan(application: FastAPI):
    application.state.sessions = Sessions(int(os.getenv("CARE_MAX_SESSIONS", "64")),
                                          int(os.getenv("CARE_IDLE_SECONDS", "1800")),
                                          int(os.getenv("CARE_MAX_TURNS", "100")))
    application.state.health = check_services()
    yield
    del application.state.sessions


app = FastAPI(title="Care Copilot · local synthetic simulation", version=VERSION,
              lifespan=lifespan, debug=False,
              responses={code: {"model": Error} for code in (422, 429, 500, 503)})


def failure(request: Request, status: int, code: str, message: str, fields=None) -> JSONResponse:
    request.state.category = code
    payload = Error(error=code, message=message, request_id=request.state.rid, fields=fields or [])
    return JSONResponse(status_code=status, content=payload.model_dump())


@app.middleware("http")
async def observe(request: Request, call_next):
    start = perf_counter()
    request.state.rid = uuid4().hex
    try:
        response = await call_next(request)
    except Exception:
        response = failure(request, 500, "internal_error", "Unable to process the request.")
    ms = round((perf_counter() - start)*1000, 3)
    response.headers["X-Request-ID"] = request.state.rid
    response.headers["X-Processing-Ms"] = str(ms)
    response.headers["Cache-Control"] = "no-store"
    route = request.scope.get("route")
    log.info(json.dumps(dict(timestamp=datetime.now(timezone.utc).isoformat(),
                             request_id=request.state.rid, method=request.method,
                             endpoint=getattr(route, "path", "unmatched"), status=response.status_code,
                             duration_ms=ms, error=getattr(request.state, "category", None))))
    return response


@app.exception_handler(RequestValidationError)
async def invalid(request: Request, exc: RequestValidationError):
    allowed = set(Order.model_fields) | set(Ticket.model_fields) | set(Question.model_fields)
    fields = sorted({loc[1] for e in exc.errors() if len(loc := e["loc"]) > 1 and loc[1] in allowed})
    return failure(request, 422, "invalid_payload", "Check required fields, formats and values.", fields)


@app.exception_handler(HTTPException)
async def http_error(request: Request, exc: HTTPException):
    return failure(request, exc.status_code, "http_error", "Request could not be served.")


def unavailable(request: Request) -> JSONResponse:
    return failure(request, 503, "unavailable", "Service failed its startup check.")


@app.get("/health", response_model=Health, responses={503: {"model": Health}})
def health(request: Request, response: Response):
    """Latest startup checks. Restart after restoring missing dependencies."""
    result = request.app.state.health
    if result.status != "ok":
        request.state.category = "degraded"
        response.status_code = 503
    return result


@app.post("/predict-risk", response_model=Risk)
def predict_risk(order: Order, request: Request):
    """Score a completed order for human review. No refund decisions."""
    if not request.app.state.health.model_version:
        return unavailable(request)
    if order.customer_id not in predict.mapping().index:
        return failure(request, 422, "unknown_customer", "No segment available. Request human review.",
                       ["customer_id"])
    result = predict.predict_one(order.model_dump())
    return Risk(**result, classification="high" if result["human_review"] else "below_threshold")


@app.post("/triage", response_model=Classification)
def classify(ticket: Ticket, request: Request):
    """Apply the selected ticket classifier with its original review threshold."""
    if not request.app.state.health.ticket_classifier:
        return unavailable(request)
    if not triage.preprocess(ticket.text):
        return failure(request, 422, "invalid_ticket", "Provide meaningful ticket text.", ["text"])
    return triage.classify_ticket(ticket.text)


@app.post("/ask", response_model=Reply)
def ask(question: Question, request: Request):
    """Run the deterministic agent and return public routing summaries and observations."""
    if not request.app.state.health.agent:
        return unavailable(request)
    if not any(c.isalnum() for c in question.message):
        return failure(request, 422, "invalid_message", "Provide a support message.", ["message"])
    try:
        result = request.app.state.sessions.ask(question.session_id, question.message)
    except CapacityError:
        return failure(request, 429, "session_limit", "Session or turn limit reached. Try again later.")
    return Reply(answer=result["response"], session_id=question.session_id, trace=result["trace"],
                 observations=[e["observation"] for e in result["trace"]])
