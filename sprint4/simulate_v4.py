"""
simulate_v4.py - Sprint 4: EMS + armazenamento (BESS) + energia solar + EVs.

Compara 3 cenarios sobre a mesma frota simulada (vehicle.py, Sprint 3):
  A) SEM_EMS   : cada EV carrega a potencia maxima ao conectar (sem gerenciamento)
  B) EMS       : load balancing por prioridade, rede limitada ao contratado + solar
  C) EMS_BESS  : B + bateria (carrega com excedente solar, descarrega na ponta)
Uso: python3 simulate_v4.py
"""
import sys, os, json, csv, statistics
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(AQUI, ".."))
from vehicle import gerar_frota_do_dia          # Sprint 3
from solar_profile import geracao_solar_kw      # Sprint 3
from ems import EMS, TARIFA_PONTA, TARIFA_FORA_PONTA  # Sprint 3

# ---------------- Parametros (ajustaveis) ----------------
PASSO_H = 0.25                 # 15 min
LIMITE_REDE_KW = 40.0          # demanda contratada (potencia maxima importada da rede)
N_VEICULOS = 20
BESS_KWH, BESS_KW = 100.0, 50.0   # bateria do site (ex.: modulos GoodWe Lynx) - ASSUMIDO
BESS_EFF = 0.95                # eficiencia de carga e de descarga
SOC_MIN, SOC_MAX = 0.10, 1.00
FATOR_CO2 = 0.0385             # kg CO2/kWh - media SIN 2023 (MCTI); conferir valor vigente
HORAS_PONTA = (18.0, 22.0)

def eh_ponta(h): return HORAS_PONTA[0] <= h < HORAS_PONTA[1]
def tarifa_rede(h): return TARIFA_PONTA if eh_ponta(h) else TARIFA_FORA_PONTA

def ratear(veiculos, orcamento_kw, ems):
    """Rateio proporcional ao peso de prioridade com 'water-filling': quem satura no
    teto do carregador libera o excedente para os demais (corrige vies de ordem da Sprint 3)."""
    cap = {v.id: min(v.potencia_max_kw, v.energia_faltante_kwh / PASSO_H) for v in veiculos}
    peso = {v.id: ems._peso_prioridade(v) for v in veiculos}
    aloc = {i: 0.0 for i in cap}; ativos = set(cap); resto = orcamento_kw
    while ativos and resto > 1e-9:
        soma = sum(peso[i] for i in ativos); r0 = resto; saturou = False
        for i in list(ativos):
            parte = r0 * peso[i] / soma
            if aloc[i] + parte >= cap[i] - 1e-9:
                resto -= cap[i] - aloc[i]; aloc[i] = cap[i]; ativos.discard(i); saturou = True
        if not saturou:
            for i in ativos: aloc[i] += r0 * peso[i] / soma
            resto = 0.0
    return aloc

def simular(cenario, semente=42, n=N_VEICULOS):
    ems = EMS(LIMITE_REDE_KW)
    frota = gerar_frota_do_dia(n, semente)
    necessidade = sum(v.energia_faltante_kwh for v in frota)
    usa_bess = cenario == "EMS_BESS"
    soc = SOC_MIN * BESS_KWH            # kWh armazenados (comeca na reserva minima)
    m = dict(ev=0.0, solar=0.0, bat=0.0, rede=0.0, custo_rede=0.0, receita=0.0,
             excedente=0.0, bat_carregada=0.0, pico_rede=0.0, passos_acima=0, ultrap_max=0.0, alertas=0)
    serie = []
    for k in range(96):
        h = k * PASSO_H
        solar = geracao_solar_kw(h)
        ativos = [v for v in frota if v.hora_conexao <= h < v.hora_saida_prevista and not v.carga_completa]
        aloc = {}
        bat_av = min(BESS_KW, max(0.0, (soc - SOC_MIN * BESS_KWH) * BESS_EFF / PASSO_H)) if usa_bess else 0.0
        if ativos:
            if cenario == "SEM_EMS":
                aloc = {v.id: min(v.potencia_max_kw, v.energia_faltante_kwh / PASSO_H) for v in ativos}
            else:
                aloc = ratear(ativos, LIMITE_REDE_KW + solar + bat_av, ems)
        ev_kw = sum(aloc.values())
        # origem da energia: solar > (bateria na ponta) > rede > (bateria p/ cobrir excedente do contrato)
        s_kw = min(ev_kw, solar); resto = ev_kw - s_kw; b_kw = 0.0
        if usa_bess and eh_ponta(h):
            b_kw = min(resto, bat_av); resto -= b_kw
        r_kw = min(resto, LIMITE_REDE_KW) if cenario != "SEM_EMS" else resto
        if cenario != "SEM_EMS": 
            falta = resto - r_kw
            if usa_bess and falta > 0: extra = min(falta, bat_av - b_kw); b_kw += extra
        # bateria
        soc -= b_kw * PASSO_H / BESS_EFF
        sobra = solar - s_kw; c_kw = 0.0
        if usa_bess and sobra > 0:
            c_kw = min(sobra, BESS_KW, (SOC_MAX * BESS_KWH - soc) / (BESS_EFF * PASSO_H))
            soc += c_kw * PASSO_H * BESS_EFF
        m["excedente"] += (sobra - c_kw) * PASSO_H
        # cobranca (tarifa dinamica da Sprint 3, fracao renovavel = solar + bateria)
        frac = (s_kw + b_kw) / ev_kw if ev_kw > 0 else 0.0
        preco = ems.tarifa_vigente(h, frac)
        for v in ativos: v.carregar(aloc[v.id], PASSO_H, preco)
        m["ev"] += ev_kw * PASSO_H; m["solar"] += s_kw * PASSO_H; m["bat"] += b_kw * PASSO_H
        m["rede"] += r_kw * PASSO_H; m["custo_rede"] += r_kw * PASSO_H * tarifa_rede(h)
        m["bat_carregada"] += c_kw * PASSO_H
        m["pico_rede"] = max(m["pico_rede"], r_kw)
        if r_kw > LIMITE_REDE_KW + 1e-6:
            m["passos_acima"] += 1; m["ultrap_max"] = max(m["ultrap_max"], r_kw - LIMITE_REDE_KW)
        if cenario != "SEM_EMS" and sum(min(v.potencia_max_kw, v.energia_faltante_kwh / PASSO_H) for v in ativos) > LIMITE_REDE_KW + solar + bat_av:
            m["alertas"] += 1
        serie.append(dict(hora=round(h, 2), solar=round(solar, 1), ev=round(ev_kw, 1), de_solar=round(s_kw, 1),
                          de_bateria=round(b_kw, 1), de_rede=round(r_kw, 1), carga_bateria=round(c_kw, 1),
                          soc_pct=round(100 * soc / BESS_KWH, 1), veiculos=len(ativos), preco=preco))
    m["receita"] = sum(v.custo_sessao_rs for v in frota)
    ent = m["ev"]; ren = m["solar"] + m["bat"]
    res = dict(energia_entregue_kwh=ent, solar_direta_kwh=m["solar"], bateria_kwh=m["bat"], rede_kwh=m["rede"],
               fracao_renovavel_pct=100 * ren / ent if ent else 0, atendimento_pct=100 * ent / necessidade,
               pico_rede_kw=m["pico_rede"], passos_acima_contrato=m["passos_acima"],
               ultrapassagem_max_kw=m["ultrap_max"], custo_rede_rs=m["custo_rede"], receita_rs=m["receita"],
               margem_rs=m['receita'] - m['custo_rede'], co2_evitado_kg=ren * FATOR_CO2, excedente_solar_kwh=m["excedente"],
               alertas_load_balancing=m["alertas"], soc_final_pct=100 * soc / BESS_KWH if usa_bess else None)
    return {k: (round(v, 2) if isinstance(v, float) else v) for k, v in res.items()}, serie, frota

def main():
    cen = ("SEM_EMS", "EMS", "EMS_BESS")
    out = {"params": dict(limite_rede_kw=LIMITE_REDE_KW, pv_pico_kw=120, bess_kwh=BESS_KWH, bess_kw=BESS_KW,
                          eficiencia=BESS_EFF, fator_co2=FATOR_CO2, veiculos=N_VEICULOS, semente=42),
           "cenarios": {}, "series": {}}
    for c in cen:
        r, s, frota = simular(c); out["cenarios"][c] = r; out["series"][c] = s
        if c == "EMS_BESS":
            with open(os.path.join(AQUI, "dados", "sessoes_v4.csv"), "w", newline="", encoding="utf-8") as f:
                w = csv.writer(f); w.writerow(["veiculo", "conexao_h", "saida_h", "soc_ini", "soc_fim", "kwh", "custo_rs", "prioridade"])
                for v in frota: w.writerow([v.id, v.hora_conexao, v.hora_saida_prevista, v.soc_inicial,
                                            round(v.soc_atual, 2), round(v.energia_entregue_kwh, 2), round(v.custo_sessao_rs, 2), v.prioridade])
    # Monte Carlo: 30 frotas diferentes -> robustez do resultado
    mc = {c: {} for c in cen}
    for c in cen:
        rs = [simular(c, semente=s)[0] for s in range(1, 31)]
        for k in ("fracao_renovavel_pct", "pico_rede_kw", "passos_acima_contrato", "custo_rede_rs", "atendimento_pct", "co2_evitado_kg"):
            vals = [r[k] for r in rs]
            mc[c][k] = dict(media=round(statistics.mean(vals), 2), desvio=round(statistics.pstdev(vals), 2))
    out["monte_carlo_30_frotas"] = mc
    a, c_ = out["cenarios"]["SEM_EMS"], out["cenarios"]["EMS_BESS"]
    out["ganhos_C_vs_A"] = dict(economia_rede_rs=round(a["custo_rede_rs"] - c_["custo_rede_rs"], 2),
        economia_pct=round(100 * (a["custo_rede_rs"] - c_["custo_rede_rs"]) / a["custo_rede_rs"], 1),
        co2_evitado_extra_kg=round(c_["co2_evitado_kg"] - a["co2_evitado_kg"], 2))
    with open(os.path.join(AQUI, "dados", "resultados_v4.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    with open(os.path.join(AQUI, "web", "dados.js"), "w", encoding="utf-8") as f:  # p/ abrir o dashboard via file://
        f.write("window.DADOS=" + json.dumps(out, ensure_ascii=False) + ";")
    for c in cen: print(c, json.dumps(out["cenarios"][c], ensure_ascii=False))
    print("GANHOS", out["ganhos_C_vs_A"]); print("MC", json.dumps(mc, ensure_ascii=False))

if __name__ == "__main__": main()
