#!/usr/bin/env python3
"""Gera os SVGs do README do perfil (tema Tokyo Night, sem dependencia externa).

Uso:  python3 tools/gen_assets.py [pasta_de_saida=assets]

- Largura de desenho = 840px: a coluna do README no desktop do GitHub tem ~846px,
  entao os SVGs renderizam 1:1 (texto nitido, sem reducao).
- Numeros (repos, atividade, linguagens) vem da API do GitHub via `gh`, incluindo
  repositorios privados. Precisa de `gh auth login` com escopo `repo`.
- Trava de seguranca: o script aborta se qualquer SVG gerado contiver termo da
  BLOCKLIST (dados internos da empresa nao podem ir para o perfil publico).
"""
import collections
import datetime
import html
import json
import pathlib
import re
import subprocess
import sys

OUT = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else "assets")
USER = "Rafael-Ponciano"
W = 840
# repos que nao sao codigo autoral (cofre de notas, backups cifrados, copia, o proprio perfil)
EXCL = {"obsidian-vault", "vps-segredos-backup", "projeto_migracao_BQ_copy", USER}
# lista de termos internos fica FORA do repositorio (arquivo local, nao versionado); sem ela o gerador aborta
_BL = pathlib.Path.home() / ".config" / "profile-gen" / "blocklist.txt"
if not _BL.is_file():
    sys.exit("blocklist local ausente: " + str(_BL))
BLOCKLIST = re.compile(_BL.read_text(encoding="utf-8").strip(), re.I)

C = dict(bg="#1a1b26", bg0="#16161e", bg2="#24283b", line="#3b4261", fg="#c0caf5",
         mut="#8089b3", dim="#565f89", blue="#7aa2f7", cyan="#7dcfff", purple="#bb9af7",
         green="#9ece6a", orange="#ff9e64", yellow="#e0af68", red="#f7768e", teal="#73daca",
         bronze="#cd7f32", silver="#c0c5ce")
FONT = "'Segoe UI', Ubuntu, 'Helvetica Neue', Arial, sans-serif"
MONO = "'Fira Code', 'JetBrains Mono', Consolas, 'DejaVu Sans Mono', monospace"
esc = html.escape


# ------------------------------------------------------------------ dados reais
def gh_json(*args):
    return json.loads(subprocess.check_output(["gh", *args], text=True))


def collect():
    repos = gh_json("repo", "list", USER, "--limit", "200", "--json", "name,pushedAt,isFork")
    now = datetime.datetime.now(datetime.timezone.utc)
    langs, active, code = collections.Counter(), 0, 0
    for r in repos:
        pushed = datetime.datetime.fromisoformat(r["pushedAt"].replace("Z", "+00:00"))
        if (now - pushed).days <= 30:
            active += 1
        if r["isFork"] or r["name"] in EXCL:
            continue
        code += 1
        for k, v in gh_json("api", f"repos/{USER}/{r['name']}/languages").items():
            langs[k] += v
    return dict(total=len(repos), active=active, code=code, langs=langs, date=now.strftime("%d/%m/%Y"))


# ------------------------------------------------------------------ helpers
def keyframes(points, T):
    pts = list(points)
    if pts[0][0] > 0:
        pts.insert(0, (0, pts[0][1]))
    if pts[-1][0] < T:
        pts.append((T, pts[-1][1]))
    kt = ";".join(f"{t / T:.4f}" for t, _ in pts)
    vs = ";".join(str(v) for _, v in pts)
    return kt, vs


def anim(attr, points, T):
    kt, vs = keyframes(points, T)
    return f'<animate attributeName="{attr}" values="{vs}" keyTimes="{kt}" dur="{T}s" repeatCount="indefinite"/>'


def svg_open(h, title, desc="", defs=""):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{h}" viewBox="0 0 {W} {h}" role="img" '
            f'aria-label="{esc(title)}">\n<title>{esc(title)}</title>\n<desc>{esc(desc or title)}</desc>\n<defs>{defs}</defs>\n')


def card(x, y, w, h, r=12, fill=None, stroke=None):
    return (f'<rect x="{x + .75}" y="{y + .75}" width="{w - 1.5}" height="{h - 1.5}" rx="{r}" '
            f'fill="{fill or C["bg"]}" stroke="{stroke or C["bg2"]}" stroke-width="1.5"/>')


def tw(text, fs, factor=0.56):
    return len(text) * fs * factor


def glow_def(gid, col, op=.17):
    """Degrade vertical suave na cor do bloco (substitui barras de destaque no topo)."""
    return (f'<linearGradient id="{gid}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{col}" stop-opacity="{op}"/>'
            f'<stop offset=".6" stop-color="{col}" stop-opacity="0"/></linearGradient>')


def glow_rect(x, y, w, h, gid, r=11.25):
    return f'<rect x="{x + .75:.2f}" y="{y + .75:.2f}" width="{w - 1.5:.2f}" height="{h - 1.5:.2f}" rx="{r}" fill="url(#{gid})"/>'


# ------------------------------------------------------------------ banner
def banner():
    H, T, slot = 240, 14.0, 3.5
    phrases = [
        "dados brutos → decisões de alto impacto",
        "BigQuery · Looker Studio · Python",
        "lakehouse bronze → silver → gold",
        "BI · automação · logística · e-commerce",
    ]
    x0, y_line, fs = 58, 164, 14.5
    defs = f"""
<linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{C['bg0']}"/><stop offset=".55" stop-color="{C['bg']}"/><stop offset="1" stop-color="{C['bg2']}"/></linearGradient>
<radialGradient id="glow" cx=".8" cy=".42" r=".5"><stop offset="0" stop-color="{C['blue']}" stop-opacity=".30"/><stop offset="1" stop-color="{C['blue']}" stop-opacity="0"/></radialGradient>
<pattern id="dots" width="22" height="22" patternUnits="userSpaceOnUse"><circle cx="2" cy="2" r="1" fill="{C['blue']}" opacity=".16"/></pattern>
<linearGradient id="name" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="{C['fg']}"/><stop offset="1" stop-color="{C['blue']}"/></linearGradient>"""
    clips, texts = [], []
    for i, ph in enumerate(phrases):
        s = i * slot
        wpx = round(len(ph) * fs * 0.62 + 8)
        op = [(0, 0), (s, 0), (s + 0.05, 1), (s + slot - 0.4, 1), (s + slot, 0)]
        wd = [(0, 0), (s, 0), (s + 1.5, wpx), (s + slot, wpx)]
        cx = [(0, x0), (s, x0), (s + 1.5, x0 + wpx), (s + slot, x0 + wpx)]
        clips.append(f'<clipPath id="c{i}"><rect x="{x0}" y="{y_line - 20}" width="0" height="28">{anim("width", wd, T)}</rect></clipPath>')
        texts.append(
            f'<text x="{x0}" y="{y_line}" font-family="{MONO}" font-size="{fs}" fill="{C["green"]}" clip-path="url(#c{i})" opacity="0">'
            f'{esc(ph)}{anim("opacity", op, T)}</text>'
            f'<rect x="{x0}" y="{y_line - 14}" width="8" height="18" fill="{C["green"]}" opacity="0">{anim("x", cx, T)}{anim("opacity", op, T)}</rect>')
    defs += "".join(clips)

    # motivo do pipeline (direita)
    cy, r = 100, 24
    nodes = [(530, "B", C["bronze"], "BRONZE"), (622, "S", C["silver"], "SILVER"), (714, "G", C["yellow"], "GOLD")]
    motif = []
    segs = [(562, 590, 0), (654, 682, 1), (746, 770, 2)]
    for xa, xb, k in segs:
        col = nodes[k][2]
        motif.append(
            f'<line x1="{xa}" y1="{cy}" x2="{xb}" y2="{cy}" stroke="{C["line"]}" stroke-width="2" stroke-dasharray="5 5">'
            f'<animate attributeName="stroke-dashoffset" from="0" to="-20" dur="1s" repeatCount="indefinite"/></line>'
            f'<circle r="3.2" fill="{col}"><animateMotion path="M{xa} {cy} L{xb} {cy}" dur="2s" begin="-{k * 0.6:.1f}s" repeatCount="indefinite"/></circle>')
    for cxn, letter, col, label in nodes:
        motif.append(
            f'<circle cx="{cxn}" cy="{cy}" r="{r + 7}" fill="none" stroke="{col}" stroke-width="1.1" stroke-dasharray="3 7" opacity=".55">'
            f'<animateTransform attributeName="transform" type="rotate" from="0 {cxn} {cy}" to="360 {cxn} {cy}" dur="16s" repeatCount="indefinite"/></circle>'
            f'<circle cx="{cxn}" cy="{cy}" r="{r}" fill="{C["bg0"]}" stroke="{col}" stroke-width="2"/>'
            f'<circle cx="{cxn}" cy="{cy}" r="{r - 7}" fill="{col}" fill-opacity=".16" stroke="{col}" stroke-opacity=".6"/>'
            f'<text x="{cxn}" y="{cy + 6}" text-anchor="middle" font-family="{MONO}" font-size="16" font-weight="700" fill="{col}">{letter}</text>'
            f'<text x="{cxn}" y="{cy + r + 26}" text-anchor="middle" font-family="{MONO}" font-size="10.5" letter-spacing="2.2" fill="{C["mut"]}">{label}</text>')
    base = cy + 20
    for bx, col, hs in [(780, C["blue"], (14, 38, 24, 14)), (794, C["purple"], (28, 18, 42, 28)), (808, C["green"], (22, 34, 18, 22))]:
        pts_h = [(t * T / 3, h) for t, h in zip((0, 1, 2, 3), hs)]
        pts_y = [(t, base - h) for t, h in pts_h]
        motif.append(f'<rect x="{bx}" y="{base - hs[0]}" width="9" height="{hs[0]}" rx="2.5" fill="{col}">{anim("height", pts_h, T)}{anim("y", pts_y, T)}</rect>')

    pills, px = [], 40
    for txt, col, dot in [("Peça.aí", C["blue"], True), ("São Paulo, BR", C["mut"], False)]:
        w = int(tw(txt, 12) + (38 if dot else 26))
        pills.append(f'<rect x="{px}" y="188" width="{w}" height="26" rx="13" fill="{col}" fill-opacity=".14" stroke="{col}" stroke-opacity=".6"/>')
        tx = px + 13
        if dot:
            pills.append(f'<circle cx="{px + 14}" cy="201" r="3.6" fill="{col}"><animate attributeName="opacity" values="1;.35;1" dur="2.4s" repeatCount="indefinite"/></circle>')
            tx = px + 24
        pills.append(f'<text x="{tx}" y="205" font-family="{FONT}" font-size="12" font-weight="600" fill="{C["fg"]}">{esc(txt)}</text>')
        px += w + 8

    return (svg_open(H, "Rafael Ponciano, Analista de Dados & BI no Peça.aí", defs=defs)
            + f'<rect width="{W}" height="{H}" rx="16" fill="url(#bg)"/>\n'
            + f'<rect width="{W}" height="{H}" rx="16" fill="url(#dots)"/>\n'
            + f'<rect width="{W}" height="{H}" rx="16" fill="url(#glow)"/>\n'
            + f'<rect x=".75" y=".75" width="{W - 1.5}" height="{H - 1.5}" rx="15.5" fill="none" stroke="{C["bg2"]}" stroke-width="1.5"/>\n'
            + f'<text x="38" y="88" font-family="{FONT}" font-size="40" font-weight="800" fill="url(#name)">Rafael Ponciano</text>\n'
            + f'<text x="40" y="124" font-family="{FONT}" font-size="19" fill="{C["blue"]}">Analista de Dados &amp; BI<tspan fill="{C["dim"]}">  ·  </tspan><tspan fill="{C["fg"]}" font-weight="600">Peça.aí</tspan></text>\n'
            + f'<text x="40" y="{y_line}" font-family="{MONO}" font-size="{fs}" fill="{C["dim"]}">$</text>\n'
            + "\n".join(texts) + "\n" + "\n".join(pills) + "\n" + "\n".join(motif) + "\n</svg>\n")


# ------------------------------------------------------------------ pipeline
def pipeline():
    pad, nw, ny, nh = 20, 112, 38, 96
    H = ny + nh + 20
    gap = (W - 2 * pad - 6 * nw) / 5
    spec = [
        ("FONTES", C["blue"], "Sistemas", ["ERPs e gateways", "APIs, planilhas"]),
        ("ETL", C["green"], "Python", ["Pandas, Requests", "rotinas agendadas"]),
        ("CAMADA 1", C["bronze"], "Bronze", ["dado bruto", "como veio"]),
        ("CAMADA 2", C["silver"], "Silver", ["dado limpo", "padronizado"]),
        ("CAMADA 3", C["yellow"], "Gold", ["fatos e views", "prontos p/ BI"]),
        ("CONSUMO", C["purple"], "Looker Studio", ["dashboards, KPIs", "alertas"]),
    ]
    grads = "".join(
        f'<linearGradient id="pg{i}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{s[1]}" stop-opacity=".20"/>'
        f'<stop offset=".6" stop-color="{s[1]}" stop-opacity="0"/></linearGradient>' for i, s in enumerate(spec))
    out = [svg_open(H, "Fluxo dos dados: fontes, ETL em Python, camadas Bronze, Silver e Gold no BigQuery e consumo no Looker Studio", defs=grads),
           card(0, 0, W, H, 14, C["bg0"]),
           f'<text x="{pad}" y="24" font-family="{MONO}" font-size="10.5" letter-spacing="2.2" fill="{C["dim"]}">FLUXO DOS DADOS</text>']
    cy = ny + nh / 2
    for i, (kick, col, title, lines) in enumerate(spec):
        x = pad + i * (nw + gap)
        mid = x + nw / 2
        out.append(f'<rect x="{x:.1f}" y="{ny}" width="{nw}" height="{nh}" rx="12" fill="{C["bg"]}"/>')
        out.append(f'<rect x="{x:.1f}" y="{ny}" width="{nw}" height="{nh}" rx="12" fill="url(#pg{i})"/>')
        out.append(f'<rect x="{x + .7:.1f}" y="{ny + .7}" width="{nw - 1.4}" height="{nh - 1.4}" rx="11.5" fill="none" stroke="{col}" stroke-opacity=".55" stroke-width="1.4"/>')
        out.append(f'<text x="{mid:.1f}" y="{ny + 25}" text-anchor="middle" font-family="{MONO}" font-size="9.5" letter-spacing="1.5" fill="{col}">{kick}</text>')
        out.append(f'<text x="{mid:.1f}" y="{ny + 48}" text-anchor="middle" font-family="{FONT}" font-size="14.5" font-weight="700" fill="{C["fg"]}">{esc(title)}</text>')
        for j, ln in enumerate(lines):
            out.append(f'<text x="{mid:.1f}" y="{ny + 68 + j * 15}" text-anchor="middle" font-family="{FONT}" font-size="11.2" fill="{C["mut"]}">{esc(ln)}</text>')
        if i < len(spec) - 1:
            xa, xb = x + nw + 5, x + nw + gap - 9
            out.append(
                f'<line x1="{xa:.1f}" y1="{cy}" x2="{xb:.1f}" y2="{cy}" stroke="{C["line"]}" stroke-width="2" stroke-dasharray="4 4">'
                f'<animate attributeName="stroke-dashoffset" from="0" to="-16" dur="1s" repeatCount="indefinite"/></line>'
                f'<polygon points="{xb:.1f},{cy - 4.5} {xb + 7:.1f},{cy} {xb:.1f},{cy + 4.5}" fill="{col}"/>'
                f'<circle r="3" fill="{col}"><animateMotion path="M{xa:.1f} {cy} L{xb:.1f} {cy}" dur="2s" begin="-{i * 0.35:.2f}s" repeatCount="indefinite"/></circle>')
    out.append("</svg>\n")
    return "\n".join(out)


# ------------------------------------------------------------------ stats
def stats(d):
    H = 116
    tiles = [
        (str(d["total"]), "repositórios no GitHub", C["blue"]),
        (str(d["active"]), "ativos em 30 dias", C["green"]),
        (str(len(d["langs"])), "linguagens nos repos", C["purple"]),
        ("3", "camadas no lakehouse", C["yellow"]),
    ]
    g = 24
    tw_ = (W - 3 * g) / 4
    out = [svg_open(H, "Números do GitHub: repositórios, atividade recente e linguagens",
                    defs="".join(glow_def(f"sg{i}", t[2]) for i, t in enumerate(tiles)))]
    for i, (num, label, col) in enumerate(tiles):
        x = i * (tw_ + g)
        out.append(card(x, 0, tw_, 86))
        out.append(glow_rect(x, 0, tw_, 86, f"sg{i}"))
        out.append(f'<text x="{x + 20:.1f}" y="52" font-family="{FONT}" font-size="34" font-weight="800" fill="{col}">{num}</text>')
        out.append(f'<text x="{x + 20:.1f}" y="73" font-family="{FONT}" font-size="12" fill="{C["mut"]}">{esc(label)}</text>')
    out.append(f'<text x="{W}" y="108" text-anchor="end" font-family="{MONO}" font-size="9.5" fill="{C["dim"]}">dados da API do GitHub · {d["date"]}</text>')
    out.append("</svg>\n")
    return "\n".join(out)


# ------------------------------------------------------------------ focus (no que eu trabalho)
def icon(kind, cx, cy, col):
    if kind == "bars":
        return "".join(f'<rect x="{cx + dx}" y="{cy + 9 - h}" width="5.5" height="{h}" rx="1.5" fill="{col}"/>'
                       for dx, h in ((-10, 9), (-2.7, 17), (4.6, 12)))
    if kind == "layers":
        s = ""
        for k, op in enumerate((.9, .55, .3)):
            oy = cy - 9 + k * 7
            s += (f'<polygon points="{cx},{oy} {cx + 11},{oy + 5} {cx},{oy + 10} {cx - 11},{oy + 5}" '
                  f'fill="{col}" fill-opacity="{op * .35:.2f}" stroke="{col}" stroke-width="1.4" stroke-opacity="{op}"/>')
        return s
    if kind == "route":
        return (f'<path d="M{cx - 10} {cy + 8} C{cx - 10} {cy - 4} {cx + 10} {cy + 4} {cx + 10} {cy - 8}" fill="none" '
                f'stroke="{col}" stroke-width="1.6" stroke-dasharray="3 3"/>'
                f'<circle cx="{cx - 10}" cy="{cy + 8}" r="3.2" fill="{col}"/><circle cx="{cx + 10}" cy="{cy - 8}" r="3.2" fill="none" stroke="{col}" stroke-width="1.8"/>')
    return f'<text x="{cx}" y="{cy + 5.5}" text-anchor="middle" font-family="{MONO}" font-size="16" font-weight="700" fill="{col}">&lt;/&gt;</text>'


def focus():
    items = [
        ("bars", C["blue"], "BI & Dashboards", ["Painéis executivos no Looker Studio com KPIs", "operacionais, comerciais e financeiros."]),
        ("layers", C["yellow"], "Modelagem de dados", ["Arquitetura medalhão no BigQuery, com fatos", "e views otimizadas para BI."]),
        ("route", C["teal"], "Analytics de logística", ["Otimização de frete, rotas de coleta e", "análise da operação do CD."]),
        ("code", C["green"], "Engenharia & automação", ["ETL em Python, integrações com APIs e ERPs,", "Google Sheets e rotinas agendadas."]),
    ]
    cw, ch, g = (W - 24) / 2, 84, 16
    H = 2 * ch + g
    out = [svg_open(H, "No que eu trabalho: BI e dashboards, modelagem de dados, analytics de logística, engenharia e automação",
                    defs="".join(glow_def(f"fg{i}", t[1]) for i, t in enumerate(items)))]
    for i, (ic, col, title, lines) in enumerate(items):
        x, y = (i % 2) * (cw + 24), (i // 2) * (ch + g)
        out.append(card(x, y, cw, ch))
        out.append(glow_rect(x, y, cw, ch, f"fg{i}"))
        icx, icy = x + 46, y + ch / 2
        out.append(f'<circle cx="{icx}" cy="{icy}" r="23" fill="{col}" fill-opacity=".10" stroke="{col}" stroke-opacity=".55"/>')
        out.append(icon(ic, icx, icy, col))
        out.append(f'<text x="{x + 86}" y="{y + 34}" font-family="{FONT}" font-size="14.5" font-weight="700" fill="{C["fg"]}">{esc(title)}</text>')
        for j, ln in enumerate(lines):
            out.append(f'<text x="{x + 86}" y="{y + 54 + j * 16}" font-family="{FONT}" font-size="12" fill="{C["mut"]}">{esc(ln)}</text>')
    out.append("</svg>\n")
    return "\n".join(out)


# ------------------------------------------------------------------ projetos
def projects():
    cols = [
        ("No Peça.aí", C["blue"], [
            ("Data Lakehouse no BigQuery", ["Pipelines migrados para Bronze → Silver → Gold,", "alimentando os dashboards corporativos."]),
            ("Otimizador de fretes", ["Agrupa pedidos próximos para reduzir custo", "logístico no e-commerce."]),
            ("Roteirizador de coletas", ["Motor de otimização (VRP, Google OR-Tools)", "para consolidar paradas."]),
            ("App de recebimento do CD", ["Conferência por leitor óptico, com controle", "de concorrência e expedição rápida."]),
        ]),
        ("Iniciativas pessoais", C["purple"], [
            ("Central ETL", ["Plataforma Python/Flask que orquestra fluxos", "entre sistemas, APIs e GCP."]),
            ("Caça-Leads", ["Prospecção B2B autônoma, com scoring e", "relatório de auditoria."]),
            ("BarberFlow Ultra", ["SaaS multi-tenant para barbearias", "(React 19, Shadcn/UI, Supabase)."]),
            ("Wall Street AI", ["Terminal quant em React 19 + Three.js, com", "motor de risco e execução em testnet."]),
        ]),
    ]
    cw = (W - 24) / 2
    row_h, top = 64, 52
    H = top + 4 * row_h + 10
    out = [svg_open(H, "Projetos em destaque: no Peça.aí e iniciativas pessoais",
                    defs="".join(glow_def(f"jg{i}", c[1], .13) for i, c in enumerate(cols)))]
    for ci, (title, col, items) in enumerate(cols):
        x = ci * (cw + 24)
        out.append(card(x, 0, cw, H))
        out.append(glow_rect(x, 0, cw, H, f"jg{ci}"))
        out.append(f'<circle cx="{x + 28}" cy="30" r="5" fill="{col}"/>')
        out.append(f'<text x="{x + 42}" y="35" font-family="{FONT}" font-size="15.5" font-weight="700" fill="{col}">{esc(title)}</text>')
        for k, (name, lines) in enumerate(items):
            y = top + k * row_h
            out.append(f'<line x1="{x + 20}" y1="{y - 4}" x2="{x + cw - 20}" y2="{y - 4}" stroke="{C["bg2"]}" stroke-width="1"/>')
            out.append(f'<rect x="{x + 20}" y="{y + 9}" width="6" height="6" rx="1.5" fill="{col}" fill-opacity=".8"/>')
            out.append(f'<text x="{x + 36}" y="{y + 16}" font-family="{FONT}" font-size="13.5" font-weight="700" fill="{C["fg"]}">{esc(name)}</text>')
            for j, ln in enumerate(lines):
                out.append(f'<text x="{x + 36}" y="{y + 33 + j * 15}" font-family="{FONT}" font-size="11.5" fill="{C["mut"]}">{esc(ln)}</text>')
    out.append("</svg>\n")
    return "\n".join(out)


# ------------------------------------------------------------------ linguagens
def languages(d):
    H = 172
    L = d["langs"]
    groups = collections.OrderedDict()
    for name in ("Python", "TypeScript", "JavaScript", "HTML", "CSS"):
        groups[name] = L.get(name, 0)
    groups["Shell & outros"] = sum(v for k, v in L.items() if k not in groups)
    total = sum(groups.values())
    colors = {"Python": "#3572A5", "TypeScript": "#3178c6", "JavaScript": "#f1e05a", "HTML": "#e34c26",
              "CSS": "#8957e5", "Shell & outros": "#89e051"}
    bw = W - 48
    out = [svg_open(H, "Linguagens mais usadas nos meus repositórios",
                    defs=f'<clipPath id="bar"><rect x="24" y="52" width="{bw}" height="12" rx="6"/></clipPath>'),
           card(0, 0, W, H, 14),
           f'<text x="24" y="33" font-family="{FONT}" font-size="15.5" font-weight="700" fill="{C["blue"]}">Linguagens nos meus repositórios</text>']
    x = 24.0
    out.append('<g clip-path="url(#bar)">')
    for k, v in groups.items():
        w = bw * v / total
        out.append(f'<rect x="{x:.2f}" y="52" width="{w:.2f}" height="12" fill="{colors[k]}"/>')
        x += w
    out.append("</g>")
    for i, (k, v) in enumerate(groups.items()):
        col, row = i % 3, i // 3
        lx, ly = 24 + col * 262, 96 + row * 26
        out.append(f'<circle cx="{lx + 6}" cy="{ly - 4}" r="5.5" fill="{colors[k]}"/>')
        out.append(f'<text x="{lx + 20}" y="{ly}" font-family="{FONT}" font-size="13" font-weight="600" fill="{C["fg"]}">{esc(k)} '
                   f'<tspan fill="{C["mut"]}" font-weight="400">{100 * v / total:.1f}%</tspan></text>')
    out.append(f'<text x="24" y="{H - 14}" font-family="{MONO}" font-size="9.5" fill="{C["dim"]}">bytes de código em {d["code"]} repositórios · SQL vive no BigQuery, fora dos repos · {d["date"]}</text>')
    out.append("</svg>\n")
    return "\n".join(out)


# ------------------------------------------------------------------ stack
def stack():
    rows = [
        ("BI & DADOS", C["blue"], ["Looker Studio", "BigQuery", "SQL avançado", "Window Functions", "CTEs", "Google Sheets API"]),
        ("ENGENHARIA", C["green"], ["Python", "Pandas", "NumPy", "FastAPI", "Flask", "REST & Webhooks", "TypeScript", "React"]),
        ("BANCOS & INFRA", C["purple"], ["PostgreSQL", "Supabase", "SQLite", "GCP", "Docker", "Linux / Bash", "Git & GitHub"]),
    ]
    body, y = [], 20
    for label, col, items in rows:
        body.append(f'<text x="24" y="{y + 8}" font-family="{MONO}" font-size="10.5" letter-spacing="1.8" fill="{col}">{esc(label)}</text>')
        y += 18
        x = 24
        for it in items:
            w = int(tw(it, 12.5, 0.58) + 28)
            if x + w > W - 24:
                x, y = 24, y + 38
            body.append(f'<rect x="{x}" y="{y}" width="{w}" height="30" rx="15" fill="{col}" fill-opacity=".10" stroke="{col}" stroke-opacity=".55"/>')
            body.append(f'<text x="{x + w / 2}" y="{y + 19.5}" text-anchor="middle" font-family="{FONT}" font-size="12.5" font-weight="600" fill="{C["fg"]}">{esc(it)}</text>')
            x += w + 8
        y += 30 + 20
    H = y
    return "\n".join([svg_open(H, "Stack: Looker Studio, BigQuery, SQL, Python, FastAPI, Flask, TypeScript, React, PostgreSQL, Supabase, GCP, Docker, Linux e Git"),
                      card(0, 0, W, H, 14, C["bg0"])] + body + ["</svg>\n"])


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    d = collect()
    files = {"banner.svg": banner(), "pipeline.svg": pipeline(), "stats.svg": stats(d), "focus.svg": focus(),
             "stack.svg": stack(), "languages.svg": languages(d), "projects.svg": projects()}
    for name, content in files.items():
        m = BLOCKLIST.search(content)
        if m:
            sys.exit(f"ABORTADO: termo interno '{m.group(0)}' em {name}")
    for name, content in files.items():
        (OUT / name).write_text(content, encoding="utf-8", newline="\n")
        print(f"{name}: {len(content)} bytes")
    print({k: v for k, v in d.items() if k != "langs"})


if __name__ == "__main__":
    main()
