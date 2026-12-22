export const choices = {
  city_tier: ['Metro', 'Tier-2'],
  cuisine_category: ['North Indian', 'South Indian', 'Biryani', 'Fast Food', 'Desserts', 'Chinese'],
  membership_level: ['Basic', 'Silver', 'Gold'],
  payment_mode: ['UPI', 'Card', 'Cash on Delivery', 'Wallet'],
  weather: ['Clear', 'Rain'],
} as const

export type Order = { [K in keyof typeof choices]: typeof choices[K][number] } & {
  order_id: string
  customer_id: string
  order_date: string
  order_hour: number
  city: string
  items_count: number
  order_value_inr: number
  delivery_distance_km: number
  promised_eta_min: number
  actual_delivery_min: number
  restaurant_rating: number
  customer_age: number
  customer_tenure_days: number
  orders_last_90d: number
  avg_order_value_inr: number
  is_high_value_order: 0 | 1
}

export interface Health {
  status: 'ok' | 'degraded'
  api_version: string
  model_version: string | null
  ticket_classifier: boolean
  policy_retrieval: boolean
  agent: boolean
}

export interface Risk {
  order_id: string
  probability: number
  threshold: number
  classification: 'high' | 'below_threshold'
  model_version: string
  human_review: boolean
}
export interface Classification { category: string; confidence: number; human_review: boolean }
export type Observation = Record<string, unknown>
export interface Trace {
  thought: string
  action: string
  action_input: Record<string, unknown>
  observation: Observation
}
export interface Reply {
  session_id: string
  answer: string
  trace: Trace[]
  observations: Observation[]
}
interface Problem { error: string; message: string; request_id: string; fields: string[] }

const unavailable = 'Cannot reach the local API. Check that the backend is running and try again.'

async function request<T>(path: string, body?: Order | {text: string} | {message: string; session_id: string}): Promise<T> {
  let response: Response
  let value: unknown
  try {
    response = await fetch('/api' + path, {
      method: body ? 'POST' : 'GET',
      headers: body ? {'Content-Type': 'application/json'} : {},
      body: body && JSON.stringify(body),
      signal: AbortSignal.timeout(45000),
      cache: 'no-store',
    })
    value = await response.json()
  } catch (err) {
    if (err instanceof DOMException && err.name === 'TimeoutError') {
      throw new Error('The API did not respond within 45 seconds. Please check the connection.')
    }
    throw new Error(unavailable)
  }
  // A degraded health probe returns a Health payload with HTTP 503.
  if (response.ok || (path === '/health' && response.status === 503 && (value as Health)?.status === 'degraded')) {
    return value as T
  }
  const problem = value as Partial<Problem>
  const fields = problem.fields?.map(f => f.replaceAll('_', ' ')).join(', ')
  const detail = response.status === 422 ? (problem.message || 'Check the submitted values.') + (fields ? ' Fields: ' + fields : '')
    : response.status === 429 ? 'Session limit reached. Start a new conversation or try again later.'
    : response.status === 503 ? 'This service is unavailable. Check service readiness and retry.'
    : 'The API could not complete your request. Please try again.'
  throw new Error('HTTP ' + response.status + ' · ' + detail)
}

export const api = {
  health: () => request<Health>('/health'),
  risk: (order: Order) => request<Risk>('/predict-risk', order),
  triage: (text: string) => request<Classification>('/triage', {text}),
  ask: (message: string, session_id: string) => request<Reply>('/ask', {message, session_id}),
}
