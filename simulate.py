"""
simulate.py
-----------
Ponto de entrada da simulação. Roda um dia inteiro de operação do
ChargeGrid Smart Control em passos de tempo discretos, ligando os três
blocos da arquitetura (Geração & EVs -> EMS -> Aplicação/dashboard).

Uso:
    python3 simulate.py

Saída:
    - console: log tipo "dashboard" em tempo real, minuto a minuto simulado
    - dados/sessoes.csv: uma linha por sessão de recarga concluída
    - dados/dashboard.json: snapshot final para o frontend (Sprint 2) consumir
"""

from __future__ import annotations

import csv
import json
import os

from ems import EMS
from solar_profile import geracao_solar_kw
from vehicle import Veiculo, gerar_frota_do_dia

PASSO_MIN = 15
LIMITE_CONTRATADO_KW = 40.0
N_VEICULOS = 20
PASTA_SAIDA = os.path.dirname(os.path.abspath(__file__))  # salva na mesma pasta do script


def rodar_simulacao():
    ems = EMS(limite_contratado_kw=LIMITE_CONTRATADO_KW)
    frota = gerar_frota_do_dia(N_VEICULOS)

    passo_h = PASSO_MIN / 60.0
    hora = 0.0

    picos_demanda: list[float] = []
    energia_total_kwh = 0.0
    energia_solar_kwh = 0.0
    alertas_totais: list[str] = []
    serie_dashboard: list[dict] = []

    while hora <= 24.0:
        ativos = [
            v for v in frota
            if v.hora_conexao <= hora < v.hora_saida_prevista and not v.carga_completa
        ]

        geracao_kw = geracao_solar_kw(hora)

        if ativos:
            alocacoes, fracao_solar, alertas = ems.alocar_potencia(ativos, geracao_kw)
            preco_kwh = ems.tarifa_vigente(hora, fracao_solar)

            mapa_veiculos = {v.id: v for v in ativos}
            for aloc in alocacoes:
                mapa_veiculos[aloc.veiculo_id].carregar(aloc.potencia_kw, passo_h, preco_kwh)

            potencia_total_kw = sum(a.potencia_kw for a in alocacoes)
            picos_demanda.append(potencia_total_kw)
            energia_total_kwh += potencia_total_kw * passo_h
            energia_solar_kwh += sum(a.origem_solar_kw for a in alocacoes) * passo_h

            if alertas:
                for a in alertas:
                    msg = f"[{hora:5.2f}h] ALERTA: {a}"
                    alertas_totais.append(msg)
                    print(msg)

            serie_dashboard.append({
                "hora": round(hora, 2),
                "veiculos_ativos": len(ativos),
                "potencia_total_kw": round(potencia_total_kw, 2),
                "geracao_solar_kw": geracao_kw,
                "fracao_solar": round(fracao_solar, 2),
                "preco_kwh": preco_kwh,
            })

            print(f"[{hora:5.2f}h] {len(ativos)} veículo(s) ativos | "
                  f"potência total {potencia_total_kw:6.2f} kW | "
                  f"solar disponível {geracao_kw:6.1f} kW | "
                  f"tarifa R$ {preco_kwh:.2f}/kWh")

        hora += passo_h

    _exportar_resultados(frota, serie_dashboard, picos_demanda,
                          energia_total_kwh, energia_solar_kwh, alertas_totais)


def _exportar_resultados(frota, serie_dashboard, picos_demanda,
                          energia_total_kwh, energia_solar_kwh, alertas_totais):
    os.makedirs(PASTA_SAIDA, exist_ok=True)

    # 1) log de sessões — o "dado funcional" pedido pela Sprint 3
    caminho_csv = os.path.join(PASTA_SAIDA, "sessoes.csv")
    with open(caminho_csv, "w", newline="", encoding="utf-8") as f:
        escritor = csv.writer(f)
        escritor.writerow([
            "veiculo_id", "nome", "hora_conexao", "hora_saida_prevista",
            "soc_inicial", "soc_final", "energia_entregue_kwh",
            "custo_sessao_rs", "carga_completa"
        ])
        for v in frota:
            escritor.writerow([
                v.id, v.nome, v.hora_conexao, v.hora_saida_prevista,
                f"{v.soc_inicial:.2f}", f"{v.soc_atual:.2f}",
                f"{v.energia_entregue_kwh:.2f}", f"{v.custo_sessao_rs:.2f}",
                v.carga_completa,
            ])

    # 2) snapshot para o dashboard (o frontend React da Sprint 2 pode consumir isso)
    pico_kw = max(picos_demanda) if picos_demanda else 0.0
    fracao_solar_media = (energia_solar_kwh / energia_total_kwh) if energia_total_kwh else 0.0

    resumo = {
        "limite_contratado_kw": LIMITE_CONTRATADO_KW,
        "pico_demanda_kw": round(pico_kw, 2),
        "energia_total_entregue_kwh": round(energia_total_kwh, 2),
        "energia_solar_utilizada_kwh": round(energia_solar_kwh, 2),
        "fracao_solar_media": round(fracao_solar_media, 3),
        "receita_total_rs": round(sum(v.custo_sessao_rs for v in frota), 2),
        "veiculos_atendidos": len(frota),
        "veiculos_carga_completa": sum(1 for v in frota if v.carga_completa),
        "alertas_sobrecarga": len(alertas_totais),
        "serie_tempo": serie_dashboard,
    }

    caminho_json = os.path.join(PASTA_SAIDA, "dashboard.json")
    with open(caminho_json, "w", encoding="utf-8") as f:
        json.dump(resumo, f, ensure_ascii=False, indent=2)

    print("\n===== RESUMO DO DIA (dashboard) =====")
    for chave, valor in resumo.items():
        if chave != "serie_tempo":
            print(f"{chave}: {valor}")
    print(f"\nArquivos gerados em: {PASTA_SAIDA}")
    print(f" - {caminho_csv}")
    print(f" - {caminho_json}")


if __name__ == "__main__":
    rodar_simulacao()
