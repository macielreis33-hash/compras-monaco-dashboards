#!/usr/bin/env python3
"""Converte o relatório do ERP "Acompanhamento de Compras por Fornecedor" (.xlsx)
no CSV padrão de compras (PESSOA_COMPRAS_AAAA-MM.csv).

Uso:
    python scripts/converter_erp_compras.py RELATORIO.xlsx MARIA

O arquivo sai em <negocio>/dados/MARIA_COMPRAS_AAAA-MM.csv, com o mês do fim
do período do relatório. O total convertido é conferido com o "Total Geral" do ERP.
"""
from __future__ import annotations

import csv
import re
import sys
from datetime import datetime
from pathlib import Path

import openpyxl

ROOT = Path(__file__).resolve().parent.parent
PASTA = {"MARIA": "loja-bombom", "ALANA": "loja-bombom", "LUZY": "armazem-monaco"}
COLUNAS = ["data_compra", "numero_pedido", "fornecedor", "cnpj_fornecedor", "categoria", "codigo_produto",
           "descricao_produto", "unidade", "quantidade", "valor_unitario", "valor_total",
           "prazo_pagamento_dias", "data_entrega_prevista", "status", "observacoes",
           "codigo_fornecedor", "valor_recebido", "saldo_pendente", "qtd_recebida", "qtd_pendente"]


def br(v: float) -> str:
    return f"{v:.2f}".replace(".", ",")


def qtd(v: float) -> str:
    return str(int(v)) if float(v).is_integer() else br(v)


def converter(xlsx: Path, pessoa: str) -> Path:
    ws = openpyxl.load_workbook(xlsx, data_only=True).active
    linhas, fornecedor, cod_forn, pedido, data_ped, total_erp, fim = [], "", "", "", None, None, None
    for r in ws.iter_rows(values_only=True):
        r = list(r) + [None] * 16
        c0 = r[0]
        rot = next((x for x in r if isinstance(x, str) and x.startswith("Total Geral")), None)
        if rot:
            i = r.index(rot)
            total_erp = next((float(x) for x in r[i + 1:] if isinstance(x, (int, float))), None)
            continue
        if isinstance(c0, str) and c0.startswith("Período de Compras"):
            m = re.findall(r"(\d{2})/(\d{2})/(\d{4})", c0)
            if m:
                d, mth, a = m[-1]
                fim = f"{a}-{mth}"
        elif isinstance(c0, str) and re.fullmatch(r"\d{3,}", c0.strip()) and r[1] and r[3] is None:
            cod_forn, fornecedor = c0.strip(), str(r[1]).strip()
        elif isinstance(c0, datetime):
            data_ped, pedido = c0.date(), str(r[1] or "").strip()
        elif not c0 and isinstance(r[3], str) and " - " in r[3] and r[7] is not None:
            cod, desc = [s.strip() for s in r[3].split(" - ", 1)]
            valor, receb, saldo = float(r[7] or 0), float(r[8] or 0), float(r[10] or 0)
            q, qr, qp = float(r[12] or 0), float(r[13] or 0), float(r[14] or 0)
            status = "ENTREGUE" if saldo <= 0.01 else ("PEDIDO" if receb <= 0.01 else "PARCIAL")
            linhas.append({
                "data_compra": data_ped.strftime("%d/%m/%Y") if data_ped else "",
                "numero_pedido": pedido, "fornecedor": fornecedor, "codigo_fornecedor": cod_forn,
                "codigo_produto": cod, "descricao_produto": desc, "quantidade": qtd(q),
                "valor_unitario": br(valor / q) if q else "", "valor_total": br(valor),
                "valor_recebido": br(receb), "saldo_pendente": br(saldo),
                "qtd_recebida": qtd(qr), "qtd_pendente": qtd(qp), "status": status,
                "observacoes": "convertido do ERP",
            })
    if not linhas:
        raise SystemExit("Nenhuma linha de item encontrada: o arquivo não parece o relatório do ERP.")
    soma = sum(float(l["valor_total"].replace(",", ".")) for l in linhas)
    destino = ROOT / PASTA[pessoa] / "dados" / f"{pessoa}_COMPRAS_{fim or datetime.now().strftime('%Y-%m')}.csv"
    destino.parent.mkdir(parents=True, exist_ok=True)
    with destino.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=COLUNAS, delimiter=";", extrasaction="ignore")
        w.writeheader()
        for l in linhas:
            w.writerow({c: l.get(c, "") for c in COLUNAS})
    print(f"{destino.relative_to(ROOT)}: {len(linhas)} itens · total R$ {soma:,.2f}"
          + (f" · Total Geral ERP R$ {total_erp:,.2f} · diferença R$ {soma - total_erp:,.2f}" if total_erp else ""))
    return destino


if __name__ == "__main__":
    if len(sys.argv) != 3 or sys.argv[2].upper() not in PASTA:
        raise SystemExit(__doc__)
    converter(Path(sys.argv[1]), sys.argv[2].upper())
