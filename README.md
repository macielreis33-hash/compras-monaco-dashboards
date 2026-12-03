# Compras Monaco · Dashboards da Equipe

Repositório único dos dashboards de Compras do Grupo Monaco. Só o head do projeto (Maciel) gera e publica os dashboards. A equipe só entrega CSV no Google Drive.

```
compras-monaco-dashboards/
├── loja-bombom/
│   ├── dados/            ← CSV da Maria, Alana, Juliana e Danielle (copiados do Drive)
│   ├── dashboard.html    ← gerado: abas Maria · Alana · Juliana · Danielle
│   └── validacao.md      ← gerado: arquivos com nome ou colunas fora do padrão
├── armazem-monaco/
│   ├── dados/            ← CSV da Luzy, Juliana e Danielle
│   ├── dashboard.html    ← gerado: abas Luzy · Juliana · Danielle
│   └── validacao.md
├── modelos/              ← modelos CSV (mesmos da pasta 00_MODELOS do Drive)
├── assets/               ← logos brancas (bomboniere.png, armazem.png)
└── scripts/build_dashboards.py
```

## Fluxo

1. **Equipe** salva o relatório do mês na sua pasta do Drive `COMPRAS MONACO — Relatórios da Equipe`, usando o modelo e o nome `PESSOA_RELATORIO_AAAA-MM.csv`.
2. **Head** pede ao Claude "atualizar dashboards". O Claude lê as pastas do Drive pelo conector Google Drive e copia os CSV para `dados/` de cada negócio:
   - `01_LOJA BOMBOM/MARIA…` e `ALANA…` → `loja-bombom/dados/`
   - `02_ARMAZEM MONACO/LUZY…` → `armazem-monaco/dados/`
   - `03_AREA COMUM/JULIANA…` e `DANIELLE…` → as duas pastas `dados/` (cada dashboard filtra pela coluna `negocio`)
3. Se a compradora mandou o relatório do ERP **"Acompanhamento de Compras por Fornecedor" (.xlsx)** em vez do CSV, converte com
   `python scripts/converter_erp_compras.py RELATORIO.xlsx MARIA` (gera `MARIA_COMPRAS_AAAA-MM.csv` e confere o total com o "Total Geral" do ERP).
4. Roda `python scripts/build_dashboards.py`, confere `validacao.md` e faz o commit.

## Regras dos dados

| Relatório | Quem | Como entra no dashboard |
|---|---|---|
| COMPRAS | Maria, Alana, Luzy | Soma de todos os arquivos; o mesmo pedido + produto vale pela versão mais recente. Linhas `CANCELADO` ficam fora. Colunas extras do ERP (`valor_recebido`, `saldo_pendente`) alimentam o KPI "Saldo a receber". |
| PROMOCIONAL | Juliana | Cada campanha (campanha + loja) vale pela versão mais recente. Filtra `negocio` = do dashboard ou `AMBOS`. |
| CONTRATOS | Danielle | Vale a foto do arquivo mais recente (a lista completa de contratos). Filtra `negocio` como acima. |

Formato aceito: separador `;` ou `,`, valores `1.234,56` ou `1234.56`, datas `dd/mm/aaaa` ou `aaaa-mm-dd`, UTF-8 ou Windows (Excel). Linhas com "linha de exemplo" em `observacoes` são ignoradas.

Visual: identidade Grupo Monaco (cabeçalho vermelho #D64545 com logo branca e selo de data, corpo creme, rodapé padrão).
