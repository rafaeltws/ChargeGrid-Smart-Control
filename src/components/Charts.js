import React from 'react';
import { LineChart, Line, PieChart, Pie, Cell, ResponsiveContainer, XAxis, YAxis, Tooltip } from 'recharts';

const COLORS = ['#00aaff', '#ffaa00', '#00cc66'];

export default function Charts({ vehicles, maxEnergy }) {
  const timeSeries = vehicles.map((v, idx) => ({ name: v.id, soc: v.soc }));
  const pieData = vehicles.map(v => ({ name: v.id, value: v.power || 0 }));

  const barData = vehicles.map(v => ({ name: v.id, requested: v.requestedPower }));

  return (
    <div className="panel charts">
      <h3>Gráficos</h3>
      <div className="chart-row">
        <div className="chart-item">
          <h4>SoC (instantâneo)</h4>
          <ResponsiveContainer width="100%" height={150}>
            <LineChart data={timeSeries}>
              <XAxis dataKey="name" />
              <YAxis />
              <Tooltip />
              <Line type="monotone" dataKey="soc" stroke="#00aaff" strokeWidth={2} />
            </LineChart>
          </ResponsiveContainer>
        </div>
        <div className="chart-item">
          <h4>Distribuição de carga (kW)</h4>
          <ResponsiveContainer width="100%" height={150}>
            <PieChart>
              <Pie data={pieData} dataKey="value" nameKey="name" innerRadius={30} outerRadius={60} label>
                {pieData.map((entry, idx) => <Cell key={`c-${idx}`} fill={COLORS[idx % COLORS.length]} />)}
              </Pie>
              <Tooltip />
            </PieChart>
          </ResponsiveContainer>
        </div>
      </div>
      <div className="chart-row">
        <div className="chart-item full">
          <h4>Solicitações por veículo</h4>
          <ResponsiveContainer width="100%" height={180}>
            <LineChart data={barData}>
              <XAxis dataKey="name" />
              <YAxis domain={[0, Math.max(maxEnergy, ...barData.map(b => b.requested))]} />
              <Tooltip />
              <Line dataKey="requested" stroke="#ffaa00" strokeWidth={2} />
            </LineChart>
          </ResponsiveContainer>
        </div>
      </div>
    </div>
  );
}
