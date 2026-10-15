"""
ems.py
------
Núcleo de automação do ChargeGrid: o Energy Management System (EMS).

Implementa a solução "Dynamic Load Balancing" proposta na Sprint 1:
- respeita o limite de potência contratado junto à concessionária;
- prioriza o uso da geração solar disponível antes de puxar da rede;
- distribui a potência entre os veículos ativos por prioridade e urgência
  (SoC baixo + pouco tempo até a saída = mais prioridade);
- calcula a tarifa dinâmica: mais barata quanto maior a fração de energia
  solar utilizada naquele instante.

Pensamento computacional aplicado: ALGORITMOS / CONSTRUÇÃO DE SOLUÇÕES —
o balanceamento é construído em camadas: primeiro define-se o orçamento de
potência, depois os pesos de prioridade, depois a alocação proporcional.
"""

from __future__ import annotations

from dataclasses import dataclass

from vehicle import Veiculo


# Tarifas de referência (R$/kWh) — ponta, fora de ponta e crédito solar
TARIFA_PONTA = 1.20          # 18h-22h, sem geração solar
TARIFA_FORA_PONTA = 0.75     # demais horários, rede
TARIFA_SOLAR = 0.35          # quando a energia vem majoritariamente do solar


@dataclass
class Alocacao:
    veiculo_id: str
    potencia_kw: float
    origem_solar_kw: float
    origem_rede_kw: float


class EMS:
    def __init__(self, limite_contratado_kw: float):
        self.limite_contratado_kw = limite_contratado_kw
        self.log_alertas: list[str] = []

    def _peso_prioridade(self, v: Veiculo) -> float:
        """
        Quanto maior o peso, mais potência o veículo recebe no rateio.
        Combina: prioridade cadastrada (frota corporativa), urgência
        (pouco tempo até sair) e necessidade (SoC baixo).
        """
        urgencia = 1 / v.horas_ate_saida
        necessidade = 1 - v.soc_atual
        return v.prioridade * (1 + urgencia) * (1 + necessidade)

    def tarifa_vigente(self, hora: float, fracao_solar: float) -> float:
        """Define o preço do kWh no instante, considerando horário e uso solar."""
        if fracao_solar >= 0.6:
            return TARIFA_SOLAR
        if 18.0 <= hora <= 22.0:
            return TARIFA_PONTA
        return TARIFA_FORA_PONTA

    def alocar_potencia(
        self, veiculos_ativos: list[Veiculo], geracao_solar_kw: float
    ) -> tuple[list[Alocacao], float, list[str]]:
        """
        Distribui a potência disponível entre os veículos ativos.

        Retorna (alocações, fração_solar_usada, alertas_gerados_agora).
        """
        alertas: list[str] = []
        veiculos_pendentes = [v for v in veiculos_ativos if not v.carga_completa]

        if not veiculos_pendentes:
            return [], 0.0, alertas

        demanda_total_kw = sum(
            min(v.potencia_max_kw, v.energia_faltante_kwh) for v in veiculos_pendentes
        )
        orcamento_kw = self.limite_contratado_kw

        if demanda_total_kw > orcamento_kw:
            alertas.append(
                f"Demanda ({demanda_total_kw:.1f} kW) excede o limite contratado "
                f"({orcamento_kw:.1f} kW) — load balancing ativado"
            )

        # Rateio proporcional ao peso de prioridade, respeitando o teto do carregador
        pesos = {v.id: self._peso_prioridade(v) for v in veiculos_pendentes}
        soma_pesos = sum(pesos.values()) or 1.0

        alocacoes: list[Alocacao] = []
        potencia_total_usada = 0.0

        for v in veiculos_pendentes:
            fracao = pesos[v.id] / soma_pesos
            potencia_desejada = min(v.potencia_max_kw, orcamento_kw * fracao * len(veiculos_pendentes))
            potencia_kw = min(potencia_desejada, v.potencia_max_kw)
            # Nunca ultrapassa o que resta do orçamento total
            potencia_kw = min(potencia_kw, max(0.0, orcamento_kw - potencia_total_usada))
            potencia_total_usada += potencia_kw

            origem_solar = min(potencia_kw, max(0.0, geracao_solar_kw - sum(
                a.origem_solar_kw for a in alocacoes
            )))
            origem_rede = potencia_kw - origem_solar

            alocacoes.append(Alocacao(v.id, round(potencia_kw, 2),
                                       round(origem_solar, 2), round(origem_rede, 2)))

        fracao_solar_usada = (
            sum(a.origem_solar_kw for a in alocacoes) / potencia_total_usada
            if potencia_total_usada > 0 else 0.0
        )
        return alocacoes, fracao_solar_usada, alertas
