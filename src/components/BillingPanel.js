import React from 'react';

export default function BillingPanel({ vehicles, pricePerKwh, onReset }) {
  return (
    <div className="panel">
      <h3>Tarifação & Pagamento</h3>
      <div className="billing-list">
        {vehicles.map(v => {
          const energy = v.accumulatedKwh || 0;
          const total = +(energy * pricePerKwh).toFixed(2);
          return (
            <div className="bill-item" key={v.id}>
              <div>
                <strong>{v.name}</strong>
                <div className="muted">{v.id}</div>
              </div>
              <div className="bill-values">
                <div>{energy.toFixed(3)} kWh</div>
                <div>R$ {pricePerKwh.toFixed(2)}/kWh</div>
                <div className="total">R$ {total.toFixed(2)}</div>
                <button onClick={() => onReset(v.id)}>Zerar</button>
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}
