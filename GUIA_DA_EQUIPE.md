GUIA DA EQUIPE · RELATÓRIOS DE COMPRAS EM CSV
Grupo Monaco · Loja Bombom e Armazém Monaco

COMO FUNCIONA
Cada pessoa entrega o seu relatório em CSV na sua pasta do Drive "COMPRAS MONACO — Relatórios da Equipe". Só o head do projeto (Maciel) gera os dashboards a partir desses arquivos. Ninguém precisa montar gráfico ou planilha bonita: só preencher o modelo.

QUEM ENTREGA O QUÊ E ONDE
- Maria (Loja Bombom Praça): Relatório de Compras → 01_LOJA BOMBOM / MARIA - Loja Bombom Praça → MARIA_COMPRAS_AAAA-MM.csv
- Alana (Loja Bombom Fora da Praça): Relatório de Compras → 01_LOJA BOMBOM / ALANA - Loja Bombom Fora da Praça → ALANA_COMPRAS_AAAA-MM.csv
- Luzy (Armazém Monaco): Relatório de Compras → 02_ARMAZEM MONACO / LUZY - Armazém Monaco → LUZY_COMPRAS_AAAA-MM.csv
- Juliana (MKT): Relatório Promocional → 03_AREA COMUM / JULIANA - MKT → JULIANA_PROMOCIONAL_AAAA-MM.csv
- Danielle (Contratos): Relatório de Contratos → 03_AREA COMUM / DANIELLE - Contratos → DANIELLE_CONTRATOS_AAAA-MM.csv

Exemplo de nome: LUZY_COMPRAS_2026-12.csv (relatório de dezembro de 2026). Nome em MAIÚSCULAS, sem espaço e sem acento.

PASSO A PASSO
1. Baixe o modelo da pasta 00_MODELOS (MODELO_COMPRAS.csv, MODELO_PROMOCIONAL.csv ou MODELO_CONTRATOS.csv).
2. Abra no Excel ou no Google Planilhas. Não mude, não apague e não renomeie as colunas da primeira linha.
3. Apague a linha de exemplo e preencha uma linha por item.
4. Salve como CSV: no Excel, "CSV UTF-8 (separado por vírgula)" ou "CSV (separado por ponto e vírgula)"; no Google Planilhas, Arquivo › Fazer download › CSV.
5. Renomeie com o padrão PESSOA_RELATORIO_AAAA-MM.csv e envie para a sua pasta.
6. Se precisar corrigir, envie de novo com o mesmo nome (substitua o arquivo).

PRAZO
Até o dia 5 de cada mês, com o mês anterior. Arquivos parciais do mês corrente podem ser enviados quando o head pedir.

COMO PREENCHER CADA CAMPO
Datas: dd/mm/aaaa. Valores: só números, como 1234,56 (sem "R$"). Quantidade: número.

Relatório de Compras (Maria, Alana, Luzy): uma linha por item comprado.
data_compra · numero_pedido · fornecedor · cnpj_fornecedor · categoria · codigo_produto (EAN ou código interno) · descricao_produto · unidade (UN, CX, KG, FD) · quantidade · valor_unitario · valor_total · prazo_pagamento_dias · data_entrega_prevista · status · observacoes
status: PEDIDO, PARCIAL, ENTREGUE ou CANCELADO

Relatório Promocional (Juliana): uma linha por ação. Mantenha as ações do mês e atualize vendas_realizadas a cada envio.
negocio (LOJA_BOMBOM, ARMAZEM_MONACO ou AMBOS) · loja · campanha · tipo_acao (Encarte, Lista promocional, Redes sociais, Degustação, Ponta de gôndola…) · fornecedor_parceiro · produto_categoria · data_inicio · data_fim · investimento · verba_fornecedor · meta_vendas · vendas_realizadas · status · observacoes
status: PLANEJADA, EM_ANDAMENTO, CONCLUIDA ou CANCELADA

Relatório de Contratos (Danielle): a lista COMPLETA de contratos a cada mês (não só os novos).
negocio (LOJA_BOMBOM, ARMAZEM_MONACO ou AMBOS) · numero_contrato · fornecedor · cnpj_fornecedor · objeto · tipo (FORNECIMENTO, SERVICO, LOCACAO, COMODATO, OUTRO) · data_inicio · data_fim · valor_mensal · valor_total · indice_reajuste (IPCA, IGPM, FIXO…) · renovacao_automatica (SIM/NAO) · status · responsavel · observacoes
status: VIGENTE, A_VENCER, ENCERRADO ou CANCELADO

DÚVIDAS
Fale com o Maciel, head do projeto.
