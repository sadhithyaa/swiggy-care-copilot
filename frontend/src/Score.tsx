import {Pie, PieChart, Cell} from 'recharts'
import type {Risk} from './api'
import {percent, Review} from './shared'

export default function Score({result}: {result: Risk}) {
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
