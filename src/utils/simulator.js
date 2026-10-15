export const initialVehicles = [
  {
    id: 'EV-01',
    name: 'Frota A - EV-01',
    connected: true,
    status: 'carregando',
    soc: 42,
    capacityKwh: 60,
    requestedPower: 22, // kW
    power: 22,
    etaMinutes: 120,
    accumulatedKwh: 0
  },
  {
    id: 'EV-02',
    name: 'Cliente B - EV-02',
    connected: true,
    status: 'carregando',
    soc: 68,
    capacityKwh: 75,
    requestedPower: 11,
    power: 11,
    etaMinutes: 45,
    accumulatedKwh: 0
  },
  {
    id: 'EV-03',
    name: 'Visitante - EV-03',
    connected: false,
    status: 'aguardando',
    soc: 15,
    capacityKwh: 40,
    requestedPower: 7,
    power: 0,
    etaMinutes: 180,
    accumulatedKwh: 0
  }
];

export function simulateTime() {
  // Retorna nova data; aqui mantemos tempo real para facilidade
  return new Date();
}
