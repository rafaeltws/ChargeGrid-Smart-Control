"""
assistente.py - Assistente virtual do ChargeGrid (Sprint 4), em portugues.
Entende perguntas por intencao (palavras-chave) e responde com numeros reais da simulacao.
Funciona offline; o mesmo `responder()` e exposto em /api/assistente (servidor.py), de onde um
webhook de Alexa/Google Assistant ou bot de chat pode consumi-lo.
"""
import json, os, re, unicodedata
AQUI = os.path.dirname(os.path.abspath(__file__))

def _norm(t): return "".join(c for c in unicodedata.normalize("NFD", t.lower()) if unicodedata.category(c) != "Mn")

def carregar(): return json.load(open(os.path.join(AQUI, "dados", "resultados_v4.json"), encoding="utf-8"))

def responder(pergunta: str, d: dict = None) -> str:
    return re.sub(r"(\d)\.(\d)", r"\1,\2", _responder(pergunta, d))

def _responder(pergunta: str, d: dict = None) -> str:
    d = d or carregar(); q = _norm(pergunta); C, A = d["cenarios"]["EMS_BESS"], d["cenarios"]["SEM_EMS"]
    S = d["series"]["EMS_BESS"]; g = d["ganhos_C_vs_A"]; lim = d["params"]["limite_rede_kw"]
    m = re.search(r"(\d{1,2})\s*(h|horas?)\b", q)
    if m:                                                      # "como esta as 19h?"
        h = float(m.group(1)); p = min(S, key=lambda x: abs(x["hora"] - h))
        return (f"As {p['hora']:.0f}h: {p['veiculos']} veiculo(s) carregando a {p['ev']} kW. Origem: {p['de_solar']} kW solar, "
                f"{p['de_bateria']} kW bateria, {p['de_rede']} kW rede (limite {lim:.0f} kW). Bateria em {p['soc_pct']}%.")
    if re.search(r"melhor (hora|momento|horario)|quando|horario", q):
        pk = max(x["solar"] for x in S); jan = [x["hora"] for x in S if x["solar"] >= 0.75 * pk]
        return (f"O melhor momento para carregar e entre {min(jan):.0f}h e {max(jan)+0.25:.0f}h: a geracao solar esta perto do pico e a tarifa dinamica cai para "
                f"R$ 0,35/kWh. Evite 18h-22h (ponta, R$ 1,20/kWh na rede); nesse periodo o sistema usa a bateria para aliviar a rede.")
    if re.search(r"bateria|soc|armazen", q):
        pico = max(S, key=lambda x: x["soc_pct"])
        return (f"A bateria entregou {C['bateria_kwh']} kWh na ponta e chegou a {pico['soc_pct']}% de carga as {pico['hora']:.0f}h, "
                f"carregada somente com excedente solar. Ao fim do dia volta a {C['soc_final_pct']}% (reserva minima).")
    if re.search(r"solar|sol |renov|fv", q):
        return (f"{C['fracao_renovavel_pct']}% da energia entregue aos EVs foi renovavel ({C['solar_direta_kwh']} kWh solar direto + "
                f"{C['bateria_kwh']} kWh via bateria). Sem bateria seriam {d['cenarios']['EMS']['fracao_renovavel_pct']}%.")
    if re.search(r"co2|carbono|emiss|ambient|sustent", q):
        return (f"Foram evitados {C['co2_evitado_kg']} kg de CO2 no dia (fator {d['params']['fator_co2']} kg/kWh, media do SIN), "
                f"{g['co2_evitado_extra_kg']} kg a mais que sem gerenciamento. Obs.: a rede brasileira ja e limpa; o ganho maior e economico e de potencia.")
    if re.search(r"custo|econom|gast|dinheiro|r\$|lucro|margem", q):
        return (f"O custo de energia da rede caiu de R$ {A['custo_rede_rs']} para R$ {C['custo_rede_rs']} (-{g['economia_pct']}%), "
                f"economia de R$ {g['economia_rede_rs']} no dia. Margem do operador: R$ {C['margem_rs']}.")
    if re.search(r"pico|sobrecarga|limite|demanda|alerta|multa", q):
        return (f"Sem EMS o pico de rede chegaria a {A['pico_rede_kw']} kW ({A['passos_acima_contrato']} intervalos acima do contratado de {lim:.0f} kW). "
                f"Com o EMS o pico fica em {C['pico_rede_kw']} kW e nenhum intervalo ultrapassa o contrato.")
    if re.search(r"veiculo|carro|ev |atendi|fila", q):
        return (f"O sistema atendeu {d['params']['veiculos']} veiculos, entregando {C['energia_entregue_kwh']} kWh ({C['atendimento_pct']}% da necessidade ate a carga "
                f"completa, limitada pelo tempo de permanencia). Frota corporativa tem prioridade no rateio.")
    return ("Posso falar sobre: horario ideal para carregar, uso de solar, bateria, custo, CO2, picos de demanda e veiculos. "
            "Tente 'como esta as 19h?' ou 'quanto economizei?'.")

if __name__ == "__main__":
    print("Assistente ChargeGrid (digite 'sair')")
    while (p := input("voce> ").strip().lower()) not in ("sair", "exit"): print("assistente>", responder(p))
