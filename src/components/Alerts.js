import React from 'react';

export default function Alerts({ alert }) {
  if (!alert) return null;
  return (
    <div className={`alert ${alert.type === 'demand_peak' ? 'alert-warn' : 'alert-info'}`}>
      {alert.message}
    </div>
  );
}
