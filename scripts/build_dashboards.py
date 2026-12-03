#!/usr/bin/env python3
"""Gera os dashboards de Compras do Grupo Monaco a partir dos CSV da equipe.

Uso (só o head do projeto roda):
    python scripts/build_dashboards.py

Lê   <negocio>/dados/*.csv   (CSV baixados da pasta do Google Drive)
Gera <negocio>/dashboard.html (um dashboard por negócio, uma aba por pessoa)
e   <negocio>/validacao.md   (arquivos com problema de nome ou de colunas).
"""
from __future__ import annotations

import base64
import csv
import html
import io
import re
import sys
from collections import defaultdict
from datetime import date, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# ---------------------------------------------------------------- configuração
COLUNAS = {
    "COMPRAS": ["data_compra", "numero_pedido", "fornecedor", "cnpj_fornecedor", "categoria",
                "codigo_produto", "descricao_produto", "unidade", "quantidade", "valor_unitario",
                "valor_total", "prazo_pagamento_dias", "data_entrega_prevista", "status", "observacoes"],
    "PROMOCIONAL": ["negocio", "loja", "campanha", "tipo_acao", "fornecedor_parceiro", "produto_categoria",
                    "data_inicio", "data_fim", "investimento", "verba_fornecedor", "meta_vendas",
                    "vendas_realizadas", "status", "observacoes"],
    "CONTRATOS": ["negocio", "numero_contrato", "fornecedor", "cnpj_fornecedor", "objeto", "tipo",
                  "data_inicio", "data_fim", "valor_mensal", "valor_total", "indice_reajuste",
                  "renovacao_automatica", "status", "responsavel", "observacoes"],
}

NEGOCIOS = {
    "loja-bombom": {
        "codigo": "LOJA_BOMBOM", "nome": "Loja Bombom", "linha": "LOJA BOMBONIERE",
        "logo": "bomboniere.png",
        "pessoas": [
            ("MARIA", "Maria", "Loja Bombom Praça", "COMPRAS"),
            ("ALANA", "Alana", "Loja Bombom Fora da Praça", "COMPRAS"),
            ("JULIANA", "Juliana", "Marketing", "PROMOCIONAL"),
            ("DANIELLE", "Danielle", "Contratos", "CONTRATOS"),
        ],
    },
    "armazem-monaco": {
        "codigo": "ARMAZEM_MONACO", "nome": "Armazém Monaco", "linha": "ARMAZÉM",
        "logo": "armazem.png",
        "pessoas": [
            ("LUZY", "Luzy", "Armazém Monaco", "COMPRAS"),
            ("JULIANA", "Juliana", "Marketing", "PROMOCIONAL"),
            ("DANIELLE", "Danielle", "Contratos", "CONTRATOS"),
        ],
    },
}

NOME_ARQUIVO = re.compile(r"^([A-Z]+)_([A-Z]+)_(\d{4})-(\d{2})\.csv$")


# ---------------------------------------------------------------- leitura
def ler_csv(path: Path) -> list[dict]:
    raw = path.read_bytes()
    for enc in ("utf-8-sig", "cp1252"):
        try:
            txt = raw.decode(enc)
            break
        except UnicodeDecodeError:
            continue
    primeira = txt.splitlines()[0] if txt else ""
    delim = ";" if primeira.count(";") >= primeira.count(",") else ","
    rows = list(csv.DictReader(io.StringIO(txt), delimiter=delim))
    limpo = []
    for r in rows:
        r = {(k or "").strip().lower(): (v or "").strip() for k, v in r.items()}
        if any(r.values()) and "linha de exemplo" not in r.get("observacoes", "").lower():
            limpo.append(r)
    return limpo


def num(v: str) -> float:
    v = (v or "").replace("R$", "").replace(" ", "").strip()
    if not v:
        return 0.0
    if "," in v:
        v = v.replace(".", "").replace(",", ".")
    try:
        return float(v)
    except ValueError:
        return 0.0


def data(v: str) -> date | None:
    v = (v or "").strip()
    for fmt in ("%d/%m/%Y", "%Y-%m-%d", "%d/%m/%y"):
        try:
            return datetime.strptime(v, fmt).date()
        except ValueError:
            pass
    return None


def brl(v: float) -> str:
    s = f"{v:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return f"R$ {s}"


def brl_curto(v: float) -> str:
    if abs(v) >= 1_000_000:
        return "R$ " + f"{v/1_000_000:.1f}".replace(".", ",") + " mi"
    if abs(v) >= 10_000:
        return "R$ " + f"{v/1_000:.0f}" + " mil"
    return brl(v)


def dbr(d: date | None) -> str:
    return d.strftime("%d/%m/%Y") if d else "—"


def esc(s) -> str:
    return html.escape(str(s or ""))


# ---------------------------------------------------------------- coleta
def coletar(pasta_dados: Path, problemas: list[str]):
    """Retorna {(PESSOA, RELATORIO): [(ano_mes, linhas), ...]} ordenado por mês."""
    out = defaultdict(list)
    for p in sorted(pasta_dados.rglob("*.csv")):
        m = NOME_ARQUIVO.match(p.name)
        if not m:
            problemas.append(f"`{p.name}`: nome fora do padrão PESSOA_RELATORIO_AAAA-MM.csv (ignorado)")
            continue
        pessoa, rel, ano, mes = m.groups()
        if rel not in COLUNAS:
            problemas.append(f"`{p.name}`: relatório {rel} ainda não tem modelo (ignorado)")
            continue
        linhas = ler_csv(p)
        cols = set(linhas[0].keys()) if linhas else set()
        faltando = [c for c in COLUNAS[rel] if linhas and c not in cols]
        if faltando:
            problemas.append(f"`{p.name}`: faltam as colunas {', '.join(faltando)}")
        out[(pessoa, rel)].append((f"{ano}-{mes}", linhas))
    for k in out:
        out[k].sort(key=lambda t: t[0])
    return out


# ---------------------------------------------------------------- componentes
def kpi(rotulo, valor, nota=""):
    return (f'<div class="kpi"><div class="kpi-l">{esc(rotulo)}</div>'
            f'<div class="kpi-v">{esc(valor)}</div><div class="kpi-n">{esc(nota)}</div></div>')


def barras_h(titulo, itens, fmt=brl_curto, cor="var(--red)", vazio="Sem dados no período."):
    itens = [i for i in itens if i[1] > 0]
    if not itens:
        return f'<section class="card"><h3>{esc(titulo)}</h3><p class="vazio">{vazio}</p></section>'
    mx = max(v for _, v in itens)
    linhas = "".join(
        f'<div class="hb"><div class="hb-l" title="{esc(n)}">{esc(n)}</div>'
        f'<div class="hb-t"><div class="hb-b" style="width:{v/mx*100:.1f}%;background:{cor}"></div></div>'
        f'<div class="hb-v">{esc(fmt(v))}</div></div>' for n, v in itens)
    return f'<section class="card"><h3>{esc(titulo)}</h3>{linhas}</section>'


def barras_mes(titulo, serie):
    if not serie:
        return f'<section class="card"><h3>{esc(titulo)}</h3><p class="vazio">Sem dados no período.</p></section>'
    mx = max(v for _, v in serie) or 1
    cols = "".join(
        f'<div class="vb"><div class="vb-v">{esc(brl_curto(v))}</div>'
        f'<div class="vb-t"><div class="vb-b" style="height:{v/mx*100:.1f}%"></div></div>'
        f'<div class="vb-l">{esc(m[5:])}/{esc(m[2:4])}</div></div>' for m, v in serie)
    return f'<section class="card wide"><h3>{esc(titulo)}</h3><div class="vbars">{cols}</div></section>'


def tabela(titulo, cab, linhas, num_cols=(), limite=30):
    if not linhas:
        return f'<section class="card wide"><h3>{esc(titulo)}</h3><p class="vazio">Nenhum registro.</p></section>'
    th = "".join(f'<th class="{"n" if i in num_cols else ""}">{esc(c)}</th>' for i, c in enumerate(cab))
    trs = "".join("<tr>" + "".join(
        f'<td class="{"n" if i in num_cols else ""}">{c}</td>' for i, c in enumerate(l)) + "</tr>"
        for l in linhas[:limite])
    extra = f'<p class="nota">Mostrando {limite} de {len(linhas)} registros.</p>' if len(linhas) > limite else ""
    return (f'<section class="card wide"><h3>{esc(titulo)}</h3><div class="tw"><table><thead><tr>{th}'
            f'</tr></thead><tbody>{trs}</tbody></table></div>{extra}</section>')


def selo(status):
    s = (status or "").upper()
    cls = {"ENTREGUE": "ok", "VIGENTE": "ok", "CONCLUIDA": "ok", "CONCLUÍDA": "ok",
           "PARCIAL": "at", "EM_ANDAMENTO": "at", "A_VENCER": "at", "PEDIDO": "neu", "PLANEJADA": "neu",
           "CANCELADO": "ko", "CANCELADA": "ko", "VENCIDO": "ko", "ENCERRADO": "neu"}.get(s, "neu")
    ic = {"ok": "✓ ", "at": "! ", "ko": "✕ ", "neu": ""}[cls]
    return f'<span class="st {cls}">{ic}{esc(s.replace("_", " ").title() or "—")}</span>'


def agrupar(linhas, chave, valor):
    acc = defaultdict(float)
    for r in linhas:
        acc[r.get(chave) or "(sem informação)"] += num(r.get(valor))
    return sorted(acc.items(), key=lambda t: -t[1])


# ---------------------------------------------------------------- abas
def aba_compras(arquivos):
    # o mesmo item (pedido + produto) enviado em mais de um arquivo vale pela versão mais recente
    unicos = {}
    for _, ls in arquivos:
        for i, r in enumerate(ls):
            chave = (r.get("numero_pedido"), r.get("codigo_produto")) if r.get("numero_pedido") else (id(ls), i)
            unicos[chave] = r
    linhas = [r for r in unicos.values() if (r.get("status") or "").upper() != "CANCELADO"]
    if not linhas:
        return None, '<p class="vazio grande">Nenhum CSV de compras recebido ainda.</p>'
    total = sum(num(r.get("valor_total")) for r in linhas)
    pedidos = {r.get("numero_pedido") for r in linhas if r.get("numero_pedido")}
    forn = {r.get("fornecedor") for r in linhas if r.get("fornecedor")}
    prazos = [num(r.get("prazo_pagamento_dias")) for r in linhas if r.get("prazo_pagamento_dias")]
    prazo_med = sum(prazos) / len(prazos) if prazos else 0
    abertos = sum(1 for r in linhas if (r.get("status") or "").upper() in ("PEDIDO", "PARCIAL"))
    por_mes = defaultdict(float)
    for r in linhas:
        d = data(r.get("data_compra"))
        if d:
            por_mes[d.strftime("%Y-%m")] += num(r.get("valor_total"))
    datas = [d for d in (data(r.get("data_compra")) for r in linhas) if d]
    periodo = f"{dbr(min(datas))} a {dbr(max(datas))}" if datas else "—"
    ult = sorted(linhas, key=lambda r: data(r.get("data_compra")) or date.min, reverse=True)
    tem_saldo = any(r.get("saldo_pendente") for r in linhas)
    saldo = sum(num(r.get("saldo_pendente")) for r in linhas)
    if any(r.get("categoria") for r in linhas):
        terceiro = barras_h("Compras por categoria", agrupar(linhas, "categoria", "valor_total")[:10], cor="var(--yellow)")
    else:
        terceiro = barras_h("Top 10 produtos", agrupar(linhas, "descricao_produto", "valor_total")[:10], cor="var(--yellow)")
    corpo = (
        '<div class="kpis">'
        + kpi("Total comprado", brl(total), periodo)
        + kpi("Pedidos", f"{len(pedidos)}", f"{abertos} itens em aberto")
        + kpi("Fornecedores", f"{len(forn)}", "ativos no período")
        + kpi("Ticket médio por pedido", brl(total / len(pedidos)) if pedidos else "—", "")
        + (kpi("Saldo a receber", brl(saldo), f"{saldo/total*100:.0f}% do total ainda não entrou" if total else "")
           if tem_saldo else kpi("Prazo médio de pagamento", f"{prazo_med:.0f} dias" if prazos else "—", ""))
        + "</div><div class=\"grid\">"
        + barras_mes("Compras por mês", sorted(por_mes.items()))
        + barras_h("Top 10 fornecedores", agrupar(linhas, "fornecedor", "valor_total")[:10])
        + terceiro
        + tabela("Últimas compras",
                 ["Data", "Pedido", "Fornecedor", "Produto", "Qtd", "Valor total", "Entrega", "Status"],
                 [[dbr(data(r.get("data_compra"))), esc(r.get("numero_pedido")), esc(r.get("fornecedor")),
                   esc(r.get("descricao_produto")), esc(r.get("quantidade")), brl(num(r.get("valor_total"))),
                   dbr(data(r.get("data_entrega_prevista"))), selo(r.get("status"))] for r in ult],
                 num_cols=(4, 5))
        + "</div>")
    return total, corpo


def aba_promocional(arquivos, codigo):
    # cada campanha vale pela versão mais recente enviada
    camp = {}
    for _, ls in arquivos:
        for r in ls:
            if (r.get("negocio") or "").upper() in (codigo, "AMBOS"):
                camp[(r.get("campanha"), r.get("loja"))] = r
    linhas = list(camp.values())
    if not linhas:
        return None, '<p class="vazio grande">Nenhuma ação promocional para este negócio ainda.</p>'
    inv = sum(num(r.get("investimento")) for r in linhas)
    verba = sum(num(r.get("verba_fornecedor")) for r in linhas)
    meta = sum(num(r.get("meta_vendas")) for r in linhas)
    vend = sum(num(r.get("vendas_realizadas")) for r in linhas)
    ating = vend / meta * 100 if meta else 0
    hoje = date.today()
    ativas = sum(1 for r in linhas if (data(r.get("data_inicio")) or date.max) <= hoje <= (data(r.get("data_fim")) or date.min))
    ordem = sorted(linhas, key=lambda r: data(r.get("data_inicio")) or date.min, reverse=True)
    corpo = (
        '<div class="kpis">'
        + kpi("Ações promocionais", f"{len(linhas)}", f"{ativas} ativas hoje")
        + kpi("Investimento", brl(inv), "")
        + kpi("Verba de fornecedor", brl(verba), f"{verba/inv*100:.0f}% do investimento" if inv else "")
        + kpi("Vendas realizadas", brl(vend), f"meta {brl(meta)}")
        + kpi("Atingimento da meta", f"{ating:.0f}%", "✓ dentro" if ating >= 100 else "! abaixo da meta")
        + "</div><div class=\"grid\">"
        + barras_h("Investimento por tipo de ação", agrupar(linhas, "tipo_acao", "investimento"))
        + barras_h("Verba por fornecedor parceiro", agrupar(linhas, "fornecedor_parceiro", "verba_fornecedor")[:10], cor="var(--yellow)")
        + tabela("Ações promocionais",
                 ["Campanha", "Loja", "Tipo", "Parceiro", "Período", "Investimento", "Verba forn.", "Meta", "Vendas", "Status"],
                 [[esc(r.get("campanha")), esc(r.get("loja")), esc(r.get("tipo_acao")), esc(r.get("fornecedor_parceiro")),
                   f'{dbr(data(r.get("data_inicio")))} a {dbr(data(r.get("data_fim")))}',
                   brl(num(r.get("investimento"))), brl(num(r.get("verba_fornecedor"))),
                   brl(num(r.get("meta_vendas"))), brl(num(r.get("vendas_realizadas"))), selo(r.get("status"))]
                  for r in ordem], num_cols=(5, 6, 7, 8))
        + "</div>")
    return inv, corpo


def aba_contratos(arquivos, codigo):
    # contratos: vale a foto do arquivo mais recente
    _, ultimas = arquivos[-1]
    linhas = [r for r in ultimas if (r.get("negocio") or "").upper() in (codigo, "AMBOS")]
    if not linhas:
        return None, '<p class="vazio grande">Nenhum contrato deste negócio no último relatório.</p>'
    hoje = date.today()
    vig = [r for r in linhas if (r.get("status") or "").upper() in ("VIGENTE", "A_VENCER")]
    mensal = sum(num(r.get("valor_mensal")) for r in vig)
    total = sum(num(r.get("valor_total")) for r in vig)
    venc60 = [r for r in vig if data(r.get("data_fim")) and 0 <= (data(r.get("data_fim")) - hoje).days <= 60]
    vencidos = [r for r in linhas if data(r.get("data_fim")) and data(r.get("data_fim")) < hoje
                and (r.get("status") or "").upper() in ("VIGENTE", "A_VENCER")]
    ordem = sorted(linhas, key=lambda r: data(r.get("data_fim")) or date.max)

    def prazo(r):
        d = data(r.get("data_fim"))
        if not d:
            return "—"
        dias = (d - hoje).days
        if dias < 0:
            return f'<span class="st ko">✕ venceu há {-dias} d</span>'
        if dias <= 60:
            return f'<span class="st at">! {dias} dias</span>'
        return f'<span class="st ok">✓ {dias} dias</span>'

    corpo = (
        '<div class="kpis">'
        + kpi("Contratos vigentes", f"{len(vig)}", f"{len(linhas)} no relatório")
        + kpi("Valor mensal comprometido", brl(mensal), "")
        + kpi("Valor total vigente", brl(total), "")
        + kpi("Vencem em até 60 dias", f"{len(venc60)}", "! renegociar" if venc60 else "✓ nenhum")
        + kpi("Vencidos sem baixa", f"{len(vencidos)}", "✕ atualizar status" if vencidos else "✓ nenhum")
        + "</div><div class=\"grid\">"
        + barras_h("Valor mensal por fornecedor", agrupar(vig, "fornecedor", "valor_mensal")[:10])
        + barras_h("Valor mensal por tipo", agrupar(vig, "tipo", "valor_mensal"), cor="var(--yellow)")
        + tabela("Contratos (por vencimento)",
                 ["Contrato", "Fornecedor", "Objeto", "Início", "Fim", "Prazo", "Mensal", "Reajuste", "Renova", "Status"],
                 [[esc(r.get("numero_contrato")), esc(r.get("fornecedor")), esc(r.get("objeto")),
                   dbr(data(r.get("data_inicio"))), dbr(data(r.get("data_fim"))), prazo(r),
                   brl(num(r.get("valor_mensal"))), esc(r.get("indice_reajuste")),
                   esc(r.get("renovacao_automatica")), selo(r.get("status"))] for r in ordem], num_cols=(6,))
        + "</div>")
    return mensal, corpo


# ---------------------------------------------------------------- página
CSS = """
:root{--red:#D64545;--yellow:#FDB347;--ink:#3B2A24;--muted:#7A6A62;--bg:#FFF8EF;--card:#FFFFFF;
--rose:#F8DEDA;--peach:#FFEBCB;--line:#F1D9D4;--ok:#3E8E5E}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);
font-family:"Nunito Sans","Segoe UI",Calibri,Arial,sans-serif;font-size:14px}
.wrap{max-width:1180px;margin:0 auto;padding:20px 16px 32px}
h1,h2,h3,.kpi-v,.tab,.eyebrow{font-family:Nunito,"Segoe UI",Arial,sans-serif}
header.hero{background:var(--red);color:#fff;border-radius:14px;padding:18px 22px 20px}
.top{display:flex;justify-content:space-between;align-items:center;gap:12px}
.logo{height:48px;display:block}.wordmark{font-family:Nunito,"Segoe UI";font-weight:800;font-size:22px;letter-spacing:.5px}
.selo{background:var(--yellow);color:var(--ink);font-weight:800;border-radius:999px;padding:6px 14px;font-size:13px;white-space:nowrap}
.eyebrow{color:var(--yellow);font-weight:800;letter-spacing:2px;font-size:12px;margin-top:14px}
h1{margin:4px 0 4px;font-weight:800;font-size:28px}.lead{margin:0;opacity:.95}.lead b{color:var(--yellow)}
.tabs{display:flex;gap:8px;flex-wrap:wrap;margin:18px 0 6px}
.tab{border:2px solid var(--red);background:#fff;color:var(--red);font-weight:800;border-radius:10px;padding:8px 14px;cursor:pointer;font-size:14px}
.tab small{display:block;font-weight:600;font-size:11px;color:var(--muted)}
.tab[aria-selected=true]{background:var(--red);color:#fff}.tab[aria-selected=true] small{color:#fff}
.painel{display:none}.painel.on{display:block}
.painel h2{color:var(--red);font-weight:800;margin:16px 0 4px}.fonte{color:var(--muted);font-size:12px;margin:0 0 12px}
.kpis{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:12px;margin-bottom:12px}
.kpi{background:var(--card);border-radius:12px;border-top:4px solid var(--red);padding:12px 14px}
.kpi-l{color:var(--muted);font-size:12px;font-weight:600}.kpi-v{font-size:22px;font-weight:800;margin:4px 0;font-variant-numeric:tabular-nums}
.kpi-n{color:var(--muted);font-size:12px}
.grid{display:grid;grid-template-columns:1fr 1fr;gap:12px}.card{background:var(--card);border-radius:12px;padding:14px 16px;min-width:0}
.card.wide{grid-column:1/-1}.card h3{color:var(--red);font-weight:800;margin:0 0 10px;font-size:16px}
.hb{display:grid;grid-template-columns:minmax(80px,38%) 1fr auto;gap:8px;align-items:center;margin:6px 0}
.hb-l{white-space:nowrap;overflow:hidden;text-overflow:ellipsis}.hb-t{background:var(--bg);border-radius:6px;height:14px}
.hb-b{height:14px;border-radius:6px}.hb-v{font-variant-numeric:tabular-nums;font-weight:600;font-size:12px}
.vbars{display:flex;gap:8px;align-items:flex-end;overflow-x:auto;padding-bottom:4px}
.vb{flex:1 0 46px;text-align:center}.vb-t{height:140px;display:flex;align-items:flex-end;background:var(--bg);border-radius:6px}
.vb-b{width:100%;background:var(--red);border-radius:6px 6px 0 0}.vb-v{font-size:11px;font-weight:700;margin-bottom:4px;white-space:nowrap}
.vb-l{font-size:12px;color:var(--muted);margin-top:4px}
.tw{overflow-x:auto}table{border-collapse:collapse;width:100%;font-size:13px}
th{text-align:left;color:var(--muted);font-weight:700;border-bottom:2px solid var(--line);padding:6px 8px;white-space:nowrap}
td{padding:6px 8px;border-bottom:1px solid var(--line)}tbody tr:nth-child(even){background:#FFFBF7}
.n{text-align:right;font-variant-numeric:tabular-nums;white-space:nowrap}
.st{border-radius:999px;padding:2px 8px;font-size:12px;font-weight:700;white-space:nowrap}
.st.ok{background:#E3F1E8;color:var(--ok)}.st.at{background:var(--peach);color:#8A5A00}.st.ko{background:var(--rose);color:#A12F2F}
.st.neu{background:#F1ECE8;color:var(--muted)}
.vazio{color:var(--muted)}.vazio.grande{background:#fff;border-radius:12px;padding:28px;text-align:center}
.nota{color:var(--muted);font-size:12px}
footer{display:flex;justify-content:space-between;gap:12px;flex-wrap:wrap;border-top:1px solid var(--line);
margin-top:24px;padding-top:10px;color:var(--muted);font-size:12px}
@media(max-width:760px){.grid{grid-template-columns:1fr}h1{font-size:22px}}
"""

JS = """
document.querySelectorAll('.tab').forEach(b=>b.addEventListener('click',()=>{
document.querySelectorAll('.tab').forEach(x=>x.setAttribute('aria-selected',x===b));
document.querySelectorAll('.painel').forEach(p=>p.classList.toggle('on',p.id===b.dataset.alvo));
try{history.replaceState(null,'','#'+b.dataset.alvo)}catch(e){}}));
const h=location.hash.slice(1);const t=h&&document.querySelector('.tab[data-alvo="'+h+'"]');if(t)t.click();
"""


def logo_html(arquivo: str, nome: str) -> str:
    p = ROOT / "assets" / arquivo
    if p.exists():
        b64 = base64.b64encode(p.read_bytes()).decode()
        return f'<img class="logo" src="data:image/png;base64,{b64}" alt="{esc(nome)}">'
    return f'<span class="wordmark">{esc(nome.upper())}</span>'


def gerar(pasta: str, cfg: dict) -> list[str]:
    problemas: list[str] = []
    base = ROOT / pasta
    dados = coletar(base / "dados", problemas)
    hoje = date.today()
    abas, paineis, resumo = [], [], []
    for i, (pid, nome, area, rel) in enumerate(cfg["pessoas"]):
        arqs = dados.get((pid, rel), [])
        if rel == "COMPRAS":
            valor, corpo = aba_compras(arqs) if arqs else (None, '<p class="vazio grande">Nenhum CSV recebido ainda.</p>')
        elif rel == "PROMOCIONAL":
            valor, corpo = aba_promocional(arqs, cfg["codigo"]) if arqs else (None, '<p class="vazio grande">Nenhum CSV recebido ainda.</p>')
        else:
            valor, corpo = aba_contratos(arqs, cfg["codigo"]) if arqs else (None, '<p class="vazio grande">Nenhum CSV recebido ainda.</p>')
        ult = arqs[-1][0] if arqs else None
        fonte = (f"Fonte: {len(arqs)} arquivo(s) {pid}_{rel}_*.csv · último: {ult}" if arqs
                 else f"Aguardando arquivo {pid}_{rel}_AAAA-MM.csv na pasta do Drive.")
        rid = pid.lower()
        rotulo = {"COMPRAS": "Relatório de Compras", "PROMOCIONAL": "Relatório Promocional",
                  "CONTRATOS": "Relatório de Contratos"}[rel]
        abas.append(f'<button class="tab" role="tab" data-alvo="{rid}" aria-selected="{str(i == 0).lower()}">'
                    f'{esc(nome)}<small>{esc(area)}</small></button>')
        paineis.append(f'<div class="painel{" on" if i == 0 else ""}" id="{rid}" role="tabpanel">'
                       f'<h2>{esc(nome)} · {esc(rotulo)}</h2><p class="fonte">{esc(fonte)}</p>{corpo}</div>')
        if rel == "COMPRAS" and valor:
            resumo.append(f"{nome} <b>{esc(brl_curto(valor))}</b> em compras")
    lead = " · ".join(resumo) if resumo else "Dashboard da equipe de Compras, atualizado a partir dos relatórios enviados ao Drive."
    page = f"""<!doctype html><html lang="pt-BR"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Dashboard Compras {esc(cfg['nome'])}</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=Nunito:wght@700;800&family=Nunito+Sans:wght@400;600;700&display=swap" rel="stylesheet">
<style>{CSS}</style></head><body><div class="wrap">
<header class="hero"><div class="top">{logo_html(cfg['logo'], cfg['nome'])}
<span class="selo">Dashboard · {dbr(hoje)}</span></div>
<div class="eyebrow">GRUPO MONACO · {esc(cfg['linha'])} · COMPRAS</div>
<h1>Dashboard da Equipe · {esc(cfg['nome'])}</h1><p class="lead">{lead}</p></header>
<nav class="tabs" role="tablist">{''.join(abas)}</nav>
{''.join(paineis)}
<footer><span>Grupo Monaco · {esc(cfg['nome'])} · Compras · Head do projeto Maciel</span>
<span>Dashboard · atualizado em {dbr(hoje)} · fonte: CSV da equipe no Google Drive</span></footer>
</div><script>{JS}</script></body></html>"""
    (base / "dashboard.html").write_text(page, encoding="utf-8")
    rel_txt = "# Validação dos CSV\n\n" + ("\n".join(f"- {p}" for p in problemas) if problemas else "Nenhum problema encontrado.") + "\n"
    (base / "validacao.md").write_text(rel_txt, encoding="utf-8")
    return problemas


def main():
    for pasta, cfg in NEGOCIOS.items():
        probs = gerar(pasta, cfg)
        print(f"[{pasta}] dashboard.html gerado · {len(probs)} problema(s)")
        for p in probs:
            print("   -", p)
    return 0


if __name__ == "__main__":
    sys.exit(main())
