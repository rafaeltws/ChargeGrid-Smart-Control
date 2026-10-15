import React from 'react';

export default function EnergyControl({ maxEnergy, available, vehicles }) {
  const totalRequested = vehicles.reduce((s, v) => s + (v.requestedPower || 0), 0);
  return (
    <div className="panel">
      <h3>Controle Inteligente de Demanda</h3>
      <div className="panel-row">
        <div>Capacidade máxima: <strong>{maxEnergy} kW</strong></div>
        <div>Disponível: <strong>{available.toFixed(2)} kW</strong></div>
      </div>
      <div className="panel-row">
        <div>Total solicitado: <strong>{totalRequested} kW</strong></div>
        <div>Veículos carregando: <strong>{vehicles.filter(v=>v.status==='carregando').length}</strong></div>
      </div>
      <p className="muted">Se o total solicitado exceder a capacidade, o sistema reduzirá potências automaticamente e emitirá alerta.</p>
    </div>
  );
}
