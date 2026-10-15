import React from 'react';

export default function VehicleCard({ vehicle, onConnect, onDisconnect, onToggle, onSetPower }) {
  const { id, name, connected, status, soc, power, requestedPower, etaMinutes, accumulatedKwh } = vehicle;
  return (
    <div className={`vehicle-card ${status}`}>
      <div className="v-header">
        <div>
          <strong>{name}</strong>
          <div className="muted">{id} • {status}</div>
        </div>
        <div className="v-actions">
          {!connected ? <button onClick={onConnect}>Conectar</button> : <button onClick={onDisconnect}>Desconectar</button>}
        </div>
      </div>
      <div className="v-body">
        <div className="progress">
          <div className="bar" style={{ width: `${soc}%` }} />
        </div>
        <div className="v-stats">
          <div>SoC: {soc}%</div>
          <div>Potência: {power || 0} kW</div>
          <div>Solicitado: {requestedPower} kW</div>
          <div>ETA: {etaMinutes} min</div>
          <div>kWh acumulado: {accumulatedKwh} kWh</div>
        </div>
        <div className="v-controls">
          <label>Solicitar (kW):
            <input type="number" min="1" max="50" value={requestedPower} onChange={e => onSetPower(e.target.value)} />
          </label>
          <button onClick={onToggle} disabled={!connected}>
            {status === 'carregando' ? 'Pausar' : 'Iniciar'}
          </button>
        </div>
      </div>
    </div>
  );
}
