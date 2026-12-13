import { useEffect, useRef } from 'react'
import * as echarts from 'echarts/core'
import { BarChart, LineChart } from 'echarts/charts'
import { AriaComponent, GridComponent, LegendComponent, TooltipComponent } from 'echarts/components'
import { CanvasRenderer } from 'echarts/renderers'
import type { EChartsCoreOption } from 'echarts/core'

echarts.use([BarChart,LineChart,AriaComponent,GridComponent,LegendComponent,TooltipComponent,CanvasRenderer])

const palette=['#2456dc','#bd493c','#07816f','#915baf','#917318']
export function Chart({label,option,height=255}:{label:string;option:EChartsCoreOption;height?:number}) {
  const container=useRef<HTMLDivElement>(null)
  useEffect(()=>{
    if(!container.current) return
    const chart=echarts.init(container.current)
    chart.setOption({color:palette,aria:{enabled:true,label:{description:label}},textStyle:{fontFamily:'Inter, Segoe UI, sans-serif'},...option})
    const observer=new ResizeObserver(()=>chart.resize())
    observer.observe(container.current)
    return ()=>{observer.disconnect();chart.dispose()}
  },[option,label])
  return <div ref={container} style={{height}} role="img" aria-label={label}/>
}

export function Trend({rows}:{rows:{start:number;transactions:number;alerts:number}[]}) {
  const label='Transaction and alert counts by relative dataset day'
  return <><Chart label={label} option={{
    tooltip:{trigger:'axis'},legend:{bottom:0},grid:{left:40,right:20,top:15,bottom:55},
    xAxis:{type:'category',data:rows.map(row=>'Day '+Math.floor(row.start/86400)),boundaryGap:false},
    yAxis:{type:'value',minInterval:1,splitLine:{lineStyle:{color:'#e5eaf3'}}},
    series:[{name:'Transactions',type:'line',smooth:true,data:rows.map(row=>row.transactions),areaStyle:{opacity:.09}},
      {name:'Alerts',type:'line',smooth:true,data:rows.map(row=>row.alerts)}]}}/>
    <details className="alt"><summary>View chart data</summary><table><thead><tr><th>Relative day</th><th>Transactions</th><th>Alerts</th></tr></thead>
      <tbody>{rows.map(row=><tr key={row.start}><td>{Math.floor(row.start/86400)}</td><td>{row.transactions}</td><td>{row.alerts}</td></tr>)}</tbody></table></details></>
}

export function Waterfall({items,base,remainder}:{items:{feature:string;contribution:number}[];base:number;remainder:number}) {
  const data=[...items,{feature:'Other features',contribution:remainder}]
  let score=base
  const bars=data.map(({feature,contribution})=>{
    const start=score
    score+=contribution
    return {feature,offset:Math.min(start,score),span:Math.abs(contribution),start,end:score,value:contribution}
  })
  // Shift the stacked display so negative score domains retain their offsets.
  const origin=Math.min(base,score,...bars.map(bar=>bar.offset))
  return <><Chart label="SHAP waterfall. Starts at the base value and adds each signed contribution."
    height={Math.max(255,bars.length*25+55)} option={{
      grid:{left:155,right:25,bottom:40,top:8},tooltip:{trigger:'axis'},
      yAxis:{type:'category',inverse:true,data:bars.map(bar=>bar.feature)},
      xAxis:{type:'value',axisLabel:{formatter:(value:number)=>(value+origin).toFixed(3)}},
      series:[{name:'Starting score',type:'bar',stack:'score',silent:true,itemStyle:{color:'transparent'},data:bars.map(x=>x.offset-origin)},
        {name:'Absolute contribution',type:'bar',stack:'score',data:bars.map(x=>({value:x.span,itemStyle:{color:x.value>=0?'#bd493c':'#2456dc'}}))}]}}/>
    <details className="alt"><summary>View signed contributions</summary>
      <table><thead><tr><th>Feature</th><th>Start</th><th>Contribution</th><th>End</th></tr></thead>
        <tbody>{bars.map(x=><tr key={x.feature}><td>{x.feature}</td><td>{x.start.toFixed(5)}</td><td>{x.value.toFixed(5)}</td><td>{x.end.toFixed(5)}</td></tr>)}</tbody></table>
    </details></>
}
