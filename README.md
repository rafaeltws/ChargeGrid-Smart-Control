# ChargeGrid Smart Control — Solução Final Integrada (Sprint 4)

Sistema inteligente de recarga de veículos elétricos (EVs) em ambientes comerciais que **integra geração solar, armazenamento em bateria, automação de carga (EMS), tarifação dinâmica, dashboard e assistente virtual**, com camada de integração no formato de telemetria GoodWe e OCPP 1.6J. Evolução do desafio *GoodWe ChargeGrid Intelligence*.

![Dashboard](docs/dashboard.png)
*Print real do dashboard (`sprint4/web/index.html`) servido por `servidor.py`, com dados da simulação.*

## 1. Equipe

| Nome | RM |
|---|---|
| Rafael Sá | 569223 |
| Gabriel Souza | 571583 |
| João Melo | 571116 |

Disciplina: Tecnologia de Energia / Pensamento Computacional e Automação com Python — FIAP.

## 2. Evolução do projeto

| Sprint | Entrega |
|---|---|
| 1 | Pesquisa dos 4 pilares do ChargeGrid, problemas (pico de demanda, falta de padronização, cobrança) e soluções propostas |
| 2 | Prova de conceito: dashboard React com alertas de pico e tarifação |
| 3 | EMS em Python (load balancing + tarifa dinâmica) sobre solar e frota simulados |
| **4** | **Solução integrada:** armazenamento em bateria, EMS corrigido, comparação de cenários, camada GoodWe/OCPP, assistente virtual, dashboard conectado aos dados |

## 3. Desafio e proposta

**Problema (Sprint 1):** em estacionamentos comerciais, vários EVs conectados ao mesmo tempo (picos de manhã e 18h–22h) ultrapassam a demanda contratada, geram multas, derrubam disjuntores e desperdiçam a geração solar do meio do dia, que quase ninguém usa.

**Proposta:** um EMS que (1) limita a importação da rede ao contratado, (2) reparte a potência por prioridade e urgência, (3) **guarda o excedente solar na bateria** e (4) **descarrega na ponta (18h–22h)**, aliviando a rede quando ela é mais cara.

## 4. Arquitetura final

```mermaid
flowchart LR
    PV["Painéis FV<br/>120 kWp (simulado)"] --> INV["Inversor híbrido GoodWe<br/>(telemetria simulada)"]
    INV <--> BAT["Bateria 100 kWh / 50 kW<br/>(premissa)"]
    GRID["Rede<br/>limite 40 kW"] --> EMS
    INV -->|ppv, pbattery1, soc, pgrid| ADP["goodwe_adapter.py"]
    EVSE["Carregadores AC 11 kW<br/>OCPP 1.6J"] <-->|MeterValues / SetChargingProfile| ADP
    ADP --> EMS["EMS Python<br/>rateio por prioridade + bateria + tarifa dinâmica"]
    EMS --> JSON["resultados_v4.json / CSV"]
    JSON --> API["servidor.py<br/>/api/dados · /api/assistente"]
    API --> DASH["Dashboard web"]
    API --> ASS["Assistente virtual (PT-BR)"]
    DASH --> OP(["Operador"])
    ASS --> OP
```

**Lógica de decisão por intervalo de 15 min** (`sprint4/simulate_v4.py`):

1. Estima a potência disponível = limite da rede + solar + bateria disponível.
2. Reparte entre os EVs por peso (prioridade × urgência × necessidade) com *water-filling*: quem atinge o teto do carregador libera o resto aos demais.
3. Origem da energia: **solar → bateria (na ponta) → rede**; a bateria também cobre o que excederia o contrato fora da ponta.
4. Excedente solar carrega a bateria (nunca carrega pela rede).
5. Tarifa dinâmica: R$ 0,35/kWh com ≥ 60% de energia renovável; R$ 1,20 na ponta; R$ 0,75 nas demais.

## 5. Tecnologias GoodWe e conexão com a disciplina

| Componente | Papel no projeto | Status |
|---|---|---|
| Inversor híbrido GoodWe (família ET) | Gerencia FV, bateria e rede; fonte de `ppv`, `pbattery1`, `battery_soc`, `pgrid` | **Simulado** no formato de telemetria (`goodwe_adapter.py`); modo real opcional via biblioteca `goodwe` (`--ip`) |
| Bateria GoodWe (linha Lynx) | Armazenamento do excedente solar | Capacidade (100 kWh) é **premissa** |
| Carregador GoodWe (linha HCA) / OCPP 1.6J | Medição e limitação de potência por conector | Mensagens `MeterValues` e `SetChargingProfile` geradas; sem hardware |
| SEMS Portal | Monitoramento em nuvem | Dashboard próprio faz o papel; integração real é trabalho futuro |

Pensamento Computacional: **decomposição** (módulos `solar_profile`, `vehicle`, `ems`, `simulate_v4`, `goodwe_adapter`, `assistente`), **padrões** (picos 8–10h e 18–22h), **abstração** (curva solar senoidal; peso numérico de prioridade) e **algoritmos** (rateio *water-filling* + política de despacho da bateria).

## 6. Resultados (simulação de 1 dia, 20 EVs, mesma frota nos 3 cenários)

| Métrica | Sem EMS | EMS | **EMS + bateria** |
|---|---|---|---|
| Pico de importação da rede | 55,0 kW | 40,0 kW | **40,0 kW** |
| Intervalos acima do contrato | 8 (até +15 kW) | 0 | **0** |
| Energia renovável nos EVs | 64,1% | 64,9% | **79,1%** |
| Custo de energia da rede | R$ 222,88 | R$ 212,11 | **R$ 117,88** |
| Margem do operador (receita − custo de rede) | R$ 135,37 | R$ 135,37 | **R$ 165,51** |
| CO₂ evitado | 14,3 kg | 14,3 kg | **17,6 kg** |
| Energia entregue | 579 kWh | 572 kWh | 578 kWh |

**Robustez (30 frotas aleatórias, média):** pico de rede 66,7 → 38,7 kW; ultrapassagens 12,4 → 0 intervalos/dia; renovável 58,9% → 77,2%; custo de rede R$ 260 → R$ 121 (**−53%**).

Reproduzível com `python3 sprint4/simulate_v4.py` → `sprint4/dados/resultados_v4.json` e `sessoes_v4.csv`.

## 7. Diferenciais inovadores

- **Bateria como "amortecedor"**: desloca o sol do meio-dia para a ponta (bateria de 10% a 100% antes das 9h e entrega 85,5 kWh na ponta).
- **Rateio justo e correto**: corrigimos o EMS da Sprint 3, cujo rateio favorecia a ordem de chegada em vez do peso de prioridade.
- **Comparação de cenários e Monte Carlo** para provar o ganho de forma estatística.
- **Camada GoodWe/OCPP**: o mesmo EMS pode consumir telemetria real trocando o simulador pelo adaptador.
- **Assistente virtual em PT-BR** (`assistente.py`, também em `/api/assistente`): responde com números reais ("como está às 19h?", "quanto economizei?", "melhor horário para carregar?"). Pronto para ser chamado por webhook de Alexa/Google.
- **Dashboard** com origem da potência, SoC e comparativo.

## 8. Análise crítica

**Benefícios:** corte de 47% (dia de referência) a 53% (média de 30 frotas) no custo de rede; fim das ultrapassagens de demanda; +15 pontos percentuais de energia renovável; margem do operador +22%.

**Limitações (transparência):**
- **Tudo é simulado**: solar senoidal, frota gerada e tarifas de referência do projeto. Bateria de 100 kWh e fator de 0,0385 kgCO₂/kWh (média SIN 2023; conferir valor vigente) são premissas.
- **CO₂**: a rede brasileira já é limpa, então o ganho ambiental absoluto é pequeno (≈3,3 kg/dia); o ganho principal é econômico e de potência.
- **Atendimento**: o limite de 40 kW na rede reduz em ~4 p.p. a energia entregue frente ao cenário sem controle (média de 30 frotas: 68,3% → 64,2%). A bateria recupera parte disso.
- **Bateria**: degradação, custo de capital e payback não foram modelados.
- **Excedente solar**: ~450 kWh/dia ainda sobram (FV superdimensionada para a demanda). Oportunidade: bateria maior, V2G ou injeção na rede.
- **Assistente**: baseado em regras, não em LLM; entende um conjunto fixo de intenções.
- **Integração GoodWe real** não foi testada em hardware; nomes de campos devem ser validados no modelo do inversor.

**Impacto social e ambiental:** viabiliza recarga comercial sem reforço de rede, favorece uso de energia solar e baixa tarifa nos horários de sol, estimulando a eletromobilidade.

## 9. Frameworks, linguagens e referências

Python 3.10+ (somente biblioteca padrão), HTML/CSS/JS puro com SVG (dashboard Sprint 4), React 18 + Recharts (dashboard Sprint 2), OCPP 1.6J, biblioteca open-source [`goodwe`](https://github.com/marcelblijleven/goodwe) (modo real opcional), Mermaid. Referências: pesquisa da Sprint 1 (`ChargeGrid-Intelligence-Documentacao-de-Pesquisa.pdf`) e documentação pública GoodWe/SEMS.

## 10. Como executar

```bash
# 1) Simulação completa (gera dados em sprint4/dados e sprint4/web/dados.js)
cd sprint4 && python3 simulate_v4.py

# 2) Dashboard + assistente
python3 servidor.py          # abra http://localhost:8000

# 3) Só o assistente no terminal
python3 assistente.py

# 4) Mensagens GoodWe/OCPP simuladas (ou, com inversor real: --ip 192.168.x.x)
python3 goodwe_adapter.py
```

Sprint 3 (inalterada): `python3 simulate.py` na raiz. Dashboard React da Sprint 2: `npm install && npm start`.

## 11. Estrutura do repositório

```
├── ems.py, vehicle.py, solar_profile.py, simulate.py   # Sprint 3
├── src/, public/ (React)                               # Sprint 2
├── sprint4/
│   ├── simulate_v4.py      # EMS + bateria + comparação de cenários + Monte Carlo
│   ├── goodwe_adapter.py   # telemetria GoodWe / OCPP
│   ├── assistente.py       # assistente virtual
│   ├── servidor.py         # API + dashboard
│   ├── web/index.html      # dashboard
│   └── dados/              # resultados_v4.json, sessoes_v4.csv
└── docs/dashboard.png
```
