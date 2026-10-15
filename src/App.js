import React, { useEffect, useState } from 'react';
import Header from './components/Header';
import DashboardCards from './components/DashboardCards';
import VehicleCard from './components/VehicleCard';
import EnergyControl from './components/EnergyControl';
import BillingPanel from './components/BillingPanel';
import Alerts from './components/Alerts';
import Charts from './components/Charts';
import { initialVehicles, simulateTime } from './utils/simulator';

function App() {
  const MAX_ENERGY = 50; // kW total disponível (exemplo)
  const PRICE_PER_KWH = 0.75; // R$ / kWh (exemplo)

  const [vehicles, setVehicles] = useState(initialVehicles);
  const [availablePower, setAvailablePower] = useState(MAX_ENERGY);
  const [peakAlert, setPeakAlert] = useState(null);
  const [time, setTime] = useState(new Date());
  const [pricePerKwh] = useState(PRICE_PER_KWH);

  // Simula relógio/IA e atualizações em tempo real
  useEffect(() => {
    const t = setInterval(() => {
      const now = simulateTime();
      setTime(now);
      // IA simples baseada em horário
      if (now.getHours() >= 18 && now.getHours() < 22) {
        setPeakAlert({
          type: 'time_peak',
          message: 'Horário de pico detectado. Recomendamos recarga após 22h.'
        });
      } else {
        if (peakAlert && peakAlert.type === 'time_peak') setPeakAlert(null);
      }
    }, 1000);
    return () => clearInterval(t);
    // eslint-disable-next-line
  }, []);

  // Recalcula distribuição de potência e detecta pico
  useEffect(() => {
    const chargingVehicles = vehicles.filter(v => v.status === 'carregando');
    const totalRequested = chargingVehicles.reduce((s, v) => s + v.requestedPower, 0);
    if (totalRequested > MAX_ENERGY) {
      // Distribuição inteligente: reduz potência proporcionalmente
      const scale = MAX_ENERGY / totalRequested;
      const newVehicles = vehicles.map(v => {
        if (v.status === 'carregando') {
          const newPower = +(v.requestedPower * scale).toFixed(2);
          return { ...v, power: newPower };
        }
        return v;
      });
      setVehicles(newVehicles);
      setAvailablePower(0);
      setPeakAlert({
        type: 'demand_peak',
        message: '⚠ Pico de demanda detectado. Distribuição inteligente ativada.'
      });
    } else {
      // Concede as potências solicitadas
      const newVehicles = vehicles.map(v => (v.status === 'carregando' ? { ...v, power: v.requestedPower } : v));
      setVehicles(newVehicles);
      setAvailablePower(MAX_ENERGY - totalRequested);
      if (peakAlert && peakAlert.type === 'demand_peak') setPeakAlert(null);
    }
    // eslint-disable-next-line
  }, [vehicles.length, vehicles.map(v => v.status + v.requestedPower + v.requestedPower).join(',')]);

  // Simula progresso de carga
  useEffect(() => {
    const tick = setInterval(() => {
      setVehicles(prev =>
        prev.map(v => {
          if (v.status !== 'carregando' || v.power <= 0) return v;
          const energyAdded = (v.power / 60); // kWh por minuto (power in kW)
          const newSoC = Math.min(100, +(v.soc + (energyAdded / v.capacityKwh) * 100).toFixed(2));
          let newStatus = v.status;
          if (newSoC >= 100) {
            newStatus = 'concluido';
          }
          const minutesLeft = newStatus === 'concluido' ? 0 : Math.max(0, Math.round(((100 - newSoC) / ((v.power / v.capacityKwh) * 100))));
          return { ...v, soc: newSoC, status: newStatus, etaMinutes: minutesLeft, accumulatedKwh: +(v.accumulatedKwh + energyAdded).toFixed(3) };
        })
      );
    }, 1000 * 10); // passo a cada 10s para demonstrar
    return () => clearInterval(tick);
  }, []);

  // Handlers
  const connectVehicle = id => {
    setVehicles(prev => prev.map(v => (v.id === id ? { ...v, connected: true, status: v.status === 'concluido' ? 'aguardando' : 'carregando' } : v)));
  };
  const disconnectVehicle = id => {
    setVehicles(prev => prev.map(v => (v.id === id ? { ...v, connected: false, status: 'desconectado', power: 0 } : v)));
  };
  const toggleCharging = id => {
    setVehicles(prev => prev.map(v => {
      if (v.id !== id) return v;
      if (!v.connected) return v;
      const next = v.status === 'carregando' ? 'aguardando' : 'carregando';
      return { ...v, status: next };
    }));
  };
  const setRequestedPower = (id, power) => {
    setVehicles(prev => prev.map(v => (v.id === id ? { ...v, requestedPower: +power } : v)));
  };
  const resetBilling = id => {
    setVehicles(prev => prev.map(v => (v.id === id ? { ...v, accumulatedKwh: 0 } : v)));
  };

  const totalUsedPower = vehicles.reduce((s, v) => s + (v.power || 0), 0);
  const connectedCount = vehicles.filter(v => v.connected).length;

  return (
    <div className="app">
      <Header subtitle="Gerenciamento Inteligente de Recarga Elétrica" title="ChargeGrid Smart Control" time={time} />
      <main className="container">
        <DashboardCards
          totalAvailable={availablePower + totalUsedPower}
          totalUsed={+totalUsedPower.toFixed(2)}
          connectedCount={connectedCount}
          gridStatus={availablePower > 5 ? 'Estável' : 'Sob Carga'}
        />
        <Alerts alert={peakAlert} />
        <section className="grid">
          <div className="left">
            <EnergyControl maxEnergy={MAX_ENERGY} available={availablePower} vehicles={vehicles} />
            <div className="vehicles">
              <h3>Veículos</h3>
              <div className="vehicle-list">
                {vehicles.map(v => (
                  <VehicleCard
                    key={v.id}
                    vehicle={v}
                    onConnect={() => connectVehicle(v.id)}
                    onDisconnect={() => disconnectVehicle(v.id)}
                    onToggle={() => toggleCharging(v.id)}
                    onSetPower={p => setRequestedPower(v.id, p)}
                  />
                ))}
              </div>
            </div>
          </div>
          <div className="right">
            <BillingPanel vehicles={vehicles} pricePerKwh={pricePerKwh} onReset={resetBilling} />
            <Charts vehicles={vehicles} maxEnergy={MAX_ENERGY} />
          </div>
        </section>
      </main>
      <footer className="footer">
        Projeto acadêmico — Prova de conceito | Inspirado no desafio GoodWe ChargeGrid Intelligence
      </footer>
    </div>
  );
}

export default App;
