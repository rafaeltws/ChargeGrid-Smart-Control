"""
vehicle.py
----------
Modela os veículos elétricos (EVs) que se conectam aos pontos de recarga
simulados (EVSE) do ChargeGrid.

Pensamento computacional aplicado: DECOMPOSIÇÃO — o comportamento de "um
veículo carregando" foi isolado do resto do sistema (EMS, tarifação),
podendo ser testado e evoluído de forma independente.
"""

from __future__ import annotations

import random
from dataclasses import dataclass, field


@dataclass
class Veiculo:
    id: str
    nome: str
    capacidade_bateria_kwh: float
    soc_inicial: float          # state of charge inicial, 0.0 - 1.0
    hora_conexao: float         # hora do dia em que conecta (0-24)
    hora_saida_prevista: float  # horário que o usuário informou que sai
    potencia_max_kw: float = 11.0   # limite do carregador AC (padrão residencial/comercial)
    prioridade: int = 1         # 1 = normal, 2 = frota corporativa (prioridade alta)

    soc_atual: float = field(init=False)
    energia_entregue_kwh: float = field(default=0.0, init=False)
    custo_sessao_rs: float = field(default=0.0, init=False)
    conectado: bool = field(default=True, init=False)

    def __post_init__(self):
        self.soc_atual = self.soc_inicial

    @property
    def energia_faltante_kwh(self) -> float:
        return max(0.0, (1.0 - self.soc_atual) * self.capacidade_bateria_kwh)

    @property
    def carga_completa(self) -> bool:
        return self.soc_atual >= 0.999

    @property
    def horas_ate_saida(self) -> float:
        return max(0.1, self.hora_saida_prevista - self.hora_conexao)

    def carregar(self, potencia_alocada_kw: float, passo_h: float, preco_kwh: float):
        """Aplica a potência alocada pelo EMS durante um passo de tempo."""
        if self.carga_completa or potencia_alocada_kw <= 0:
            return
        energia_kwh = min(potencia_alocada_kw * passo_h, self.energia_faltante_kwh)
        self.soc_atual += energia_kwh / self.capacidade_bateria_kwh
        self.energia_entregue_kwh += energia_kwh
        self.custo_sessao_rs += energia_kwh * preco_kwh


# Frota simulada: nomes, capacidade de bateria (kWh) e perfil de uso
_MODELOS = [
    ("Sedã elétrico", 60),
    ("SUV elétrico", 82),
    ("Hatch elétrico", 45),
    ("Van de frota", 90),
]


def gerar_frota_do_dia(n_veiculos: int, semente: int | None = 42) -> list[Veiculo]:
    """
    Gera uma frota simulada de veículos conectando em horários variados,
    concentrados nos picos típicos identificados na Sprint 1 (18h-22h e
    início da manhã), reproduzindo o padrão de uso real de estacionamentos
    comerciais.

    Pensamento computacional aplicado: RECONHECIMENTO DE PADRÕES — os
    horários de conexão não são uniformemente aleatórios; seguem os dois
    picos de demanda identificados na pesquisa da Sprint 1.
    """
    rng = random.Random(semente)
    frota = []
    picos = [(8, 10), (18, 22)]  # janelas de maior probabilidade de chegada

    for i in range(n_veiculos):
        nome, capacidade = rng.choice(_MODELOS)
        janela = rng.choice(picos) if rng.random() < 0.7 else (10, 17)
        hora_conexao = round(rng.uniform(*janela), 2)
        permanencia = rng.uniform(1.5, 5.0)
        hora_saida = min(23.9, round(hora_conexao + permanencia, 2))
        soc_inicial = round(rng.uniform(0.15, 0.55), 2)
        prioridade = 2 if rng.random() < 0.15 else 1  # 15% frota corporativa

        frota.append(Veiculo(
            id=f"EV{i+1:02d}",
            nome=f"{nome} #{i+1}",
            capacidade_bateria_kwh=capacidade,
            soc_inicial=soc_inicial,
            hora_conexao=hora_conexao,
            hora_saida_prevista=hora_saida,
            prioridade=prioridade,
        ))

    return sorted(frota, key=lambda v: v.hora_conexao)


if __name__ == "__main__":
    for v in gerar_frota_do_dia(8):
        print(f"{v.id} {v.nome:20s} conecta {v.hora_conexao:5.2f}h "
              f"sai {v.hora_saida_prevista:5.2f}h SoC {v.soc_inicial:.0%} "
              f"prioridade {v.prioridade}")
