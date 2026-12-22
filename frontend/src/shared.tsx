import {useRef, useState} from 'react'
import {AlertCircle, LoaderCircle, ShieldCheck, UserRoundCheck} from 'lucide-react'

export function useTask<T>() {
  const lock = useRef(false)
  const [pending, setPending] = useState(false)
  const [result, setResult] = useState<T>()
  const [error, setError] = useState('')
  function reset() { setError(''); setResult(undefined) }
  async function run(work: () => Promise<T>) {
    if (lock.current) return
    lock.current = true
    setPending(true)
    reset()
    try {
      const data = await work()
      setResult(data)
      return data
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Request failed. Please try again.')
    } finally {
      setPending(false)
      lock.current = false
    }
  }
  return {pending, result, error, setError, reset, run}
}

export function Problem({message}: {message: string}) {
  return message ? <div className="problem" role="alert"><AlertCircle size={17}/>{message}</div> : null
}

export function Loading({children}: {children: string}) {
  return <span role="status" className="inline-flex items-center gap-2"><LoaderCircle className="animate-spin" size={17}/>{children}</span>
}

export const percent = (value: number) =>
  value > 0.99995 && value < 1 ? '>99.99%' :
  value > 0 && value < 0.00005 ? '<0.01%' : (value * 100).toFixed(2) + '%'
export const readable = (id: string) => id.replaceAll('_', ' ').replace(/^./, c => c.toUpperCase())

export function Review({flag}: {flag: boolean}) {
  return <div className={'review ' + (flag ? 'amber' : 'mint')}>
    {flag ? <UserRoundCheck size={18}/> : <ShieldCheck size={18}/>}
    {flag ? 'Human review recommended' : 'No review flag'}
  </div>
}
