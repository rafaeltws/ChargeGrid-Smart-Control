import React from 'react';

export default function DashboardCards({ totalAvailable, totalUsed, connectedCount, gridStatus }) {
  return (
    <section className="cards">
      <div className="card">
        <h4>Energia total disponível (kW)</h4>
        <div className="card-value">{totalAvailable} kW</div>
      </div>
      <div className="card">
        <h4>Energia utilizada (kW)</h4>
        <div className="card-value">{totalUsed} kW</div>
      </div>
      <div className="card">
        <h4>Veículos conectados</h4>
        <div className="card-value">{connectedCount}</div>
      </div>
      <div className="card">
        <h4>Status da rede</h4>
        <div className="card-value">{gridStatus}</div>
      </div>
    </section>
  );
}
