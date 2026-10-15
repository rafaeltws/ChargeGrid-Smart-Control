import React from 'react';

export default function Header({ title, subtitle, time }) {
  return (
    <header className="header">
      <div>
        <h1>{title}</h1>
        <p className="subtitle">{subtitle}</p>
      </div>
      <div className="header-right">
        <div className="time">{time.toLocaleString()}</div>
      </div>
    </header>
  );
}
