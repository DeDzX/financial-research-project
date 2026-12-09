import { CartesianGrid, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'

const COLORS = ['#fa8b4a', '#8c7cf7', '#52c4a0', '#64a9ec']

export function TrendLineChart({ data, xKey, series, valueFormatter = (value) => value }) {
  if (!data?.length) return <div className="chart-empty">Chart data will appear when the API returns records.</div>
  return (
    <div className="chart-area">
      <ResponsiveContainer width="100%" height="100%">
        <LineChart data={data} margin={{ top: 8, right: 12, left: 3, bottom: 0 }}>
          <CartesianGrid stroke="#292a2c" strokeDasharray="3 5" vertical={false} />
          <XAxis dataKey={xKey} tick={{ fill: '#85868a', fontSize: 11 }} axisLine={false} tickLine={false} />
          <YAxis tick={{ fill: '#85868a', fontSize: 11 }} axisLine={false} tickLine={false} tickFormatter={(value) => valueFormatter(value, true)} width={54} />
          <Tooltip contentStyle={{ background: '#1c1d1f', border: '1px solid #343538', borderRadius: 10, color: '#f4f2ee' }} formatter={(value, name) => [valueFormatter(value), name]} />
          {series.map((item, index) => <Line key={item.key} type="monotone" dataKey={item.key} name={item.label} stroke={COLORS[index % COLORS.length]} strokeWidth={2.4} dot={{ r: 3, fill: COLORS[index % COLORS.length], strokeWidth: 0 }} activeDot={{ r: 5 }} connectNulls />)}
        </LineChart>
      </ResponsiveContainer>
    </div>
  )
}
