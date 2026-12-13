import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'

export default function ExplainabilityChart({ explanation }) {
  if (!explanation || !explanation.contributions?.length) {
    return null
  }

  const data = explanation.contributions.map((c) => ({
    name: c.label,
    contribution: Number(c.contribution.toFixed(4)),
    valueLabel: `${c.value} ${c.unit}`.trim(),
    normal: c.normal_range,
    direction: c.direction,
  }))

  return (
    <div className="w-full h-72">
      <ResponsiveContainer width="100%" height="100%">
        <BarChart data={data} layout="vertical" margin={{ top: 8, right: 24, left: 20, bottom: 8 }}>
          <CartesianGrid strokeDasharray="3 3" strokeOpacity={0.2} />
          <XAxis type="number" tick={{ fontSize: 11 }} />
          <YAxis type="category" dataKey="name" width={150} tick={{ fontSize: 11 }} />
          <ReferenceLine x={0} stroke="#64748b" strokeWidth={1.5} />
          <Tooltip
            formatter={(val) => [`${val > 0 ? '+' : ''}${val}`, 'Risk Contribution']}
            labelFormatter={(label, payload) => {
              const item = payload?.[0]?.payload
              return item ? `${label} (Value: ${item.valueLabel}, Ref: ${item.normal})` : label
            }}
            contentStyle={{
              borderRadius: '12px',
              border: '1px solid #cbd5e1',
              fontSize: '12px',
            }}
          />
          <Bar dataKey="contribution" radius={[4, 4, 4, 4]}>
            {data.map((entry, idx) => (
              <Cell
                key={idx}
                fill={
                  entry.contribution > 0
                    ? '#e11d48'
                    : entry.contribution < 0
                    ? '#0d9488'
                    : '#94a3b8'
                }
              />
            ))}
          </Bar>
        </BarChart>
      </ResponsiveContainer>
    </div>
  )
}
