import {useState, type FormEvent} from 'react'
import {ArrowRight, ClipboardList, FlaskConical, Gauge, RotateCcw} from 'lucide-react'
import {Pie, PieChart, Cell} from 'recharts'
import {api, choices, type Order, type Risk} from './api'
import {example} from './example'
import {Loading, percent, Problem, Review, useTask} from './shared'

type Key = keyof Order
type Field = [Key, string, {type?: string; min?: number; max?: number; step?: string; pattern?: string; maxLength?: number; placeholder?: string; title?: string}?]
const positive = {min: 0, step: 'any'}
const groups: [string, Field[]][] = [
  ['Order details', [
    ['order_id', 'Order ID', {type: 'text', pattern: 'ORD[0-9]{6}', placeholder: 'ORD000000', title: 'ORD followed by six digits'}],
    ['order_date', 'Order date', {type: 'date'}],
    ['order_hour', 'Hour (0–23)', {min: 0, max: 23}],
    ['city', 'City', {type: 'text', pattern: '.*\\S.*', maxLength: 80}],
    ['city_tier', 'City tier'], ['cuisine_category', 'Cuisine'],
    ['items_count', 'Items', {min: 1}], ['order_value_inr', 'Order value (₹)', positive],
    ['payment_mode', 'Payment mode'], ['is_high_value_order', 'High-value order'],
  ]],
  ['Delivery & restaurant', [
    ['promised_eta_min', 'Promised ETA (min)', {min: 1}],
    ['actual_delivery_min', 'Actual time (min)', {min: 0}],
    ['delivery_distance_km', 'Distance (km)', positive],
    ['weather', 'Weather'], ['restaurant_rating', 'Restaurant rating', {...positive, max: 5}],
  ]],
  ['Customer profile', [
    ['customer_id', 'Customer ID', {type: 'text', pattern: 'C[0-9]{4}', title: 'C followed by four digits', placeholder: 'C0000'}],
    ['membership_level', 'Membership'], ['customer_age', 'Age (years)', {...positive, max: 120}],
    ['customer_tenure_days', 'Tenure (days)', {min: 0}], ['orders_last_90d', 'Orders in 90 days', {min: 0}],
    ['avg_order_value_inr', 'Average value (₹)', positive],
  ]],
]
const options: Partial<Record<Key, readonly string[]>> = {...choices, is_high_value_order: ['0', '1']}

function Score({result}: {result: Risk}) {
  const angle = Math.PI * result.threshold
  return <>
    <div className="flex justify-between items-center mt-5"><strong>{result.order_id}</strong><span className="tag">Model {result.model_version}</span></div>
    <div className="gauge">
      <PieChart width={232} height={130}>
        <Pie data={[{value:result.probability}, {value:1-result.probability}]} dataKey="value"
             cx={111} cy={110} innerRadius={88} outerRadius={104} startAngle={180} endAngle={0}
             stroke="none" isAnimationActive={false}>
          <Cell fill={result.human_review ? '#ff8753' : '#53d9b6'}/><Cell fill="#303b50"/>
        </Pie>
        <line x1={116-83*Math.cos(angle)} x2={116-109*Math.cos(angle)}
              y1={115-83*Math.sin(angle)} y2={115-109*Math.sin(angle)} stroke="white" strokeWidth={2}/>
      </PieChart>
      <b>{percent(result.probability)}</b>
    </div>
    <p className="text-center">Refund request probability</p>
    <dl className="details"><div><dt>Review threshold</dt><dd>{percent(result.threshold)}</dd></div>
      <div><dt>Classification</dt><dd>{result.classification === 'high' ? 'High risk' : 'Below threshold'}</dd></div></dl>
    <Review flag={result.human_review}/>
  </>
}

export function Refund() {
  const task = useTask<Risk>()
  const [source, setSource] = useState<'empty'|'fixture'|'modified'>('empty')
  const [revision, setRevision] = useState(0)
  function load(fixture: boolean) {
    setSource(fixture ? 'fixture' : 'empty')
    setRevision(r => r+1)
    task.reset()
  }
  function submit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault()
    const data = new FormData(e.currentTarget)
    const values: Record<string, string | number> = {}
    for (const [, fields] of groups) {
      for (const [key, label] of fields) {
        const raw = String(data.get(key) ?? '')
        if (!raw.trim()) return task.setError('Enter ' + label + '.')
        const value = typeof example[key] === 'number' ? Number(raw) : raw
        if (typeof value === 'number' && (!Number.isFinite(value) ||
          ((key === 'order_value_inr' || key === 'customer_age') && value <= 0))) {
          return task.setError(label + ' must be greater than zero.')
        }
        if (key === 'order_date' && !/^[0-9]{4}-[0-9]{2}-[0-9]{2}$/.test(raw)) return task.setError('Use a four-digit year.')
        values[key] = value
      }
    }
    task.run(() => api.risk(values as Order))
  }
  return <div className="split">
    <form className="panel editor" onSubmit={submit} onChange={() => {task.reset(); if(source === 'fixture') setSource('modified')}}>
      <div className="row wrap"><h2>Completed order</h2>
        <button type="button" className="secondary" disabled={task.pending} onClick={() => load(true)}><FlaskConical/>Load synthetic example</button></div>
      <p className="mt-3" aria-live="polite">{source === 'empty' ? 'All 21 fields are required. Use a mapped customer ID.' :
        source === 'fixture' ? 'Synthetic example · ORD000266 from the API log' : 'Edited synthetic example'}</p>
      <fieldset key={revision} disabled={task.pending}>
        {groups.map(([name, fields]) => <fieldset className="group" key={name}>
          <legend>{name}</legend><div className="fields">
          {fields.map(([key, label, props]) => {
            const attrs = {name: key, required: true, defaultValue: source !== 'empty' ? example[key] : ''}
            return <label key={key}>{label}
              {options[key] ? <select {...attrs}><option value="">Select…</option>
                {options[key].map(v => <option key={v} value={v}>{key === 'is_high_value_order' ? (v === '1' ? 'Yes' : 'No') : v}</option>)}
              </select> : <input type="number" {...props} {...attrs}/>}
            </label>
          })}
        </div></fieldset>)}
      </fieldset>
      <Problem message={task.error}/>
      <div className="row pt-5"><button type="button" className="plain" disabled={task.pending} onClick={() => load(false)}><RotateCcw/>Clear</button>
        <button className="primary" disabled={task.pending}>{task.pending ? <Loading>Predicting…</Loading> : <>Predict risk <ArrowRight/></>}</button>
      </div>
    </form>
    <aside className="panel result" aria-live="polite"><h2><Gauge/>Risk assessment</h2>
      {task.result ? <Score result={task.result}/> : <div className="empty"><ClipboardList/>{task.pending ? 'Scoring this order…' : 'Submit order details to see the predicted probability and review threshold.'}</div>}
      <p className="note">High risk recommends human review. It never automatically denies a refund.</p>
    </aside>
  </div>
}
