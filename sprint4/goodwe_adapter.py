"""
goodwe_adapter.py - Camada de integracao com a plataforma GoodWe (Sprint 4).

Dois modos:
  * SIMULADO (padrao): converte a saida do EMS em mensagens no formato de telemetria de
    inversor hibrido GoodWe (campos inspirados na biblioteca open-source `goodwe` e no SEMS Portal)
    e em mensagens OCPP 1.6J (MeterValues) dos carregadores.
  * REAL (opcional): se existir um inversor na rede local, `pip install goodwe` e
    `python3 goodwe_adapter.py --ip 192.168.x.x` le os dados reais (UDP) e os imprime no mesmo formato.
IMPORTANTE: nomes de campos e mapeamento devem ser validados contra o modelo real do inversor.
"""
import json, os, sys, asyncio

AQUI = os.path.dirname(os.path.abspath(__file__))

def telemetria_inversor(passo: dict, bess_kwh=100.0) -> dict:
    """Passo da simulacao -> payload de inversor hibrido (potencias em W)."""
    return {"ppv": int(passo["solar"] * 1000),                       # potencia FV
            "pbattery1": int((passo["carga_bateria"] - passo["de_bateria"]) * 1000),  # + carrega / - descarrega
            "battery_soc": passo["soc_pct"],
            "pgrid": int(passo["de_rede"] * 1000),                   # importacao da rede
            "load_ptotal": int(passo["ev"] * 1000),                  # carga dos EVSE
            "battery_capacity_kwh": bess_kwh}

def meter_values_ocpp(evse_id: str, hora: float, kwh: float, kw: float) -> list:
    """Mensagem OCPP 1.6J [MessageTypeId=2, id, 'MeterValues', payload] enviada pelo carregador ao EMS."""
    return [2, f"{evse_id}-{int(hora*100)}", "MeterValues", {"connectorId": 1, "meterValue": [{
        "timestamp": f"2026-01-01T{int(hora):02d}:{int((hora%1)*60):02d}:00Z",
        "sampledValue": [{"measurand": "Energy.Active.Import.Register", "value": str(round(kwh*1000)), "unit": "Wh"},
                         {"measurand": "Power.Active.Import", "value": str(round(kw*1000)), "unit": "W"}]}]}]

def comando_limite_ocpp(evse_id: str, limite_kw: float) -> list:
    """EMS -> carregador: SetChargingProfile limitando a potencia (como o load balancing e aplicado no hardware)."""
    amps = round(limite_kw * 1000 / (3 * 230), 1)   # trifasico 230 V
    return [2, f"cmd-{evse_id}", "SetChargingProfile", {"connectorId": 1, "csChargingProfiles": {
        "chargingProfileId": 1, "stackLevel": 0, "chargingProfilePurpose": "TxProfile", "chargingProfileKind": "Relative",
        "chargingSchedule": {"chargingRateUnit": "A", "chargingSchedulePeriod": [{"startPeriod": 0, "limit": amps}]}}}]

async def _ler_real(ip):
    import goodwe                                     # pip install goodwe
    inv = await goodwe.connect(ip)
    dados = await inv.read_runtime_data()
    return {k: dados.get(k) for k in ("ppv", "pgrid", "battery_soc", "pbattery1", "load_ptotal", "e_day")}

if __name__ == "__main__":
    if "--ip" in sys.argv:
        print(json.dumps(asyncio.run(_ler_real(sys.argv[sys.argv.index("--ip") + 1])), indent=1))
    else:
        d = json.load(open(os.path.join(AQUI, "dados", "resultados_v4.json"), encoding="utf-8"))
        p = next(x for x in d["series"]["EMS_BESS"] if x["hora"] == 19.0)
        print("Inversor (19h):", json.dumps(telemetria_inversor(p)))
        print("OCPP MeterValues:", json.dumps(meter_values_ocpp("EVSE-01", 19.0, 12.4, 7.3)))
        print("OCPP SetChargingProfile:", json.dumps(comando_limite_ocpp("EVSE-01", 7.3)))
