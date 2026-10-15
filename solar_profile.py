"""
solar_profile.py
-----------------
Simula a curva de geração solar fotovoltaica ao longo do dia, representando
o inversor GoodWe integrado ao ChargeGrid (Sprint 1). A curva segue uma
função em formato de sino: zero antes do nascer do sol, pico ao meio-dia,
zero após o pôr do sol.

Pensamento computacional aplicado: ABSTRAÇÃO — em vez de modelar irradiância,
nuvens e ângulo solar real, abstraímos a geração como uma função senoidal
simples parametrizada por potência de pico e janela do dia. É simples o
suficiente para simular, mas mantém o comportamento físico essencial
(geração cresce e decresce suavemente, é zero à noite).
"""

import math

# Parâmetros da instalação solar simulada (ex.: array fotovoltaico comercial)
PICO_GERACAO_KW = 120.0     # potência máxima gerada ao meio-dia
HORA_NASCER_SOL = 6.0       # 06h00
HORA_POR_SOL = 18.0         # 18h00


def geracao_solar_kw(hora: float) -> float:
    """
    Retorna a potência solar gerada (kW) para uma hora do dia (0-24, float).

    Fora da janela [nascer, pôr do sol] -> 0 kW.
    Dentro da janela -> curva senoidal com pico ao meio-dia.
    """
    if hora < HORA_NASCER_SOL or hora > HORA_POR_SOL:
        return 0.0

    duracao_dia = HORA_POR_SOL - HORA_NASCER_SOL
    posicao_relativa = (hora - HORA_NASCER_SOL) / duracao_dia  # 0..1
    fator = math.sin(posicao_relativa * math.pi)  # 0 -> 1 -> 0
    return round(PICO_GERACAO_KW * fator, 2)


def curva_do_dia(passo_min: int = 15) -> list[tuple[float, float]]:
    """Retorna lista de (hora, geração_kw) para o dia inteiro, no passo dado."""
    pontos = []
    passo_h = passo_min / 60.0
    hora = 0.0
    while hora <= 24.0:
        pontos.append((round(hora, 2), geracao_solar_kw(hora)))
        hora += passo_h
    return pontos


if __name__ == "__main__":
    for h, kw in curva_do_dia(60):
        barra = "#" * int(kw / 3)
        print(f"{h:5.1f}h  {kw:6.1f} kW  {barra}")
