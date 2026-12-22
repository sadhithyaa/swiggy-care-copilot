# Care Copilot · frontend integration

## Environment and scope

Tested the React 18, TypeScript 5.8, Vite 6 and Tailwind 3 console in the OneDrive GitHub checkout on Windows. This is the checkout that contained the original frontend placeholder and proxy. It started on main at 259ea89. The backend, reports, model files and datasets were already present as uncommitted files in this checkout. The existing Documents repository has separate history. These frontend commits do not import that history or stage those backend files. A clone of the frontend commits alone needs the existing backend and its artifacts.

This checkout's Python 3.12 environment has different model package versions. I used the existing verified Python 3.11.9 interpreter from Documents to run **this checkout's** app.py and tests with two CPU threads. The local verifier matched 22 repository artifacts and the cached MiniLM weights. No model training, backend contract changes, simulated responses or paid services were involved.

## Run from the checkout

Terminal one, PowerShell:

```powershell
Set-Location "$HOME/OneDrive/Documents/GitHub/swiggy-care-copilot"
$env:OMP_NUM_THREADS='2'
$env:MKL_NUM_THREADS='2'
$env:OPENBLAS_NUM_THREADS='2'
$env:PYTHONUTF8='1'
& "$HOME/Documents/swiggy-care-copilot/.venv/Scripts/python.exe" -m uvicorn app:app --host 127.0.0.1 --port 8000 --workers 1 --no-access-log
```

Terminal two:

```powershell
Set-Location "$HOME/OneDrive/Documents/GitHub/swiggy-care-copilot/frontend"
npm.cmd ci
npm.cmd run dev -- --host 127.0.0.1 --port 5173 --strictPort
```

Open http://127.0.0.1:5173/ in a browser. The existing Vite dev proxy strips /api. A static production host must also forward /api to FastAPI. npm ci is for installing the locked packages on a fresh setup. It can be skipped with dependencies already installed.

## Implementation

- The workspace reads startup readiness and versions from GET /api/health at mount, on refresh and every 60 seconds. It displays a degraded 503 health body separately from unreachable services. The readiness count uses the four reported components. No live traffic or customer counts are inferred.
- POST /api/predict-risk takes the 21 required cleaned fields. The user can explicitly load the synthetic example. The on-demand Recharts gauge reflects the returned probability and configured cutoff. Changes clear stale results. High risk recommends human review only.
- POST /api/triage uses the actual classifier and displays its category, confidence and review flag. Extremely high probabilities are displayed as greater than 99.99% instead of rounding up to certainty.
- POST /api/ask uses a browser-generated UUID in sessionStorage. Chat state survives navigation while the app remains mounted. A full reload retains the ID but clears displayed messages. New chat switches IDs. Message text is rendered as text with marked policy IDs and expandable public trace and observation details. The application never issues funds.
- Inputs are checked before submission and buttons are guarded while requests are pending. The client handles 422, 429, 503, unexpected errors and timeouts. A failed chat send retains the draft.

## Measured checks

Tests ran against the live local servers using headless Google Chrome via Playwright. All browser checks used real HTTP responses through Vite. Separate configurations deliberately skip cases that require another server state.

| Check | Observed result |
|---|---|
| TypeScript | Standalone tsc --noEmit passed |
| Production build | npm run build passed, 2,002 modules transformed. Initial JS 184.01 kB, risk chart chunk 380.61 kB |
| GET /api/health | HTTP 200, status ok, API 1.0.0, model v2, classifier, retrieval and agent true. Refresh and API reference opened successfully |
| POST /api/predict-risk | Browser request exactly matched request 2 in docs/api_log.md. ORD000266 probability 0.8013577461242676, threshold 0.2, high, v2, human_review true |
| POST /api/triage | “my order has not arrived and it is late” returned late_delivery, confidence 0.9999982118606567, human_review false |
| POST /api/ask | “How long does a card refund take?” returned P02 including 5 to 7 business days. Expanded the search_policy trace |
| Same-session navigation | Visited Overview and returned. “What did I ask earlier about a card refund?” retrieved the exact first question from turn 1 using the same ID. A new ID had no earlier messages |
| Input validation | Empty order was blocked. C9999 returned 422. Blank ticket was rejected locally. “the and” produced a real 422 with an actionable alert |
| Responsive layout | Desktop 1440 × 960 and mobile 390 × 844. All four destinations opened from mobile navigation without horizontal body overflow |
| Backend stopped | Overview reported unavailable with four unknown components. Triage showed the connection error and re-enabled submission |
| CARE_MAX_TURNS=1 | Second request returned 429, draft remained editable, new chat succeeded with P08. Normal settings restored |
| Test totals | Five normal browser tests passed in 11.4 s, one offline test passed in 3.3 s, one limit test passed in 3.7 s. All 60 existing Python tests passed with warnings as errors in 9.647 s |

## Repeat verification

Run the following from frontend with Chrome installed. Each scenario needs a matching server state. Leave Vite running. Restart FastAPI after changing its environment variables.

```powershell
node_modules/.bin/tsc.cmd --noEmit
npm.cmd run build
npm.cmd run test:browser
# Stop FastAPI only
$env:CARE_OFFLINE='1'
npm.cmd run test:browser
Remove-Item Env:CARE_OFFLINE
# In terminal one set $env:CARE_MAX_TURNS='1' and start FastAPI again
$env:CARE_LIMIT_TEST='1'
npm.cmd run test:browser
Remove-Item Env:CARE_LIMIT_TEST
# Stop FastAPI, remove Env:CARE_MAX_TURNS in terminal one, then restart normally
```

The tests save local diagnostic screenshots in ignored test-results. Neither screenshots nor build outputs, caches or node_modules are staged. Node 26 emitted Playwright module registration and terminal color warnings during verification. Neither blocked execution. The unavailable state and 429 were tested directly. A degraded 503 response was not forced in Chrome. The existing backend tests cover degraded health. No physical mobile device, external deployment or production authorization flow was tested. Use synthetic inputs only.
