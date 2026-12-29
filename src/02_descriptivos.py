"""
02. Flujo de registros (Figura 1), Tabla 1 (descriptivos por año, sede y gestión) y empates.
Uso: python -I src\02_descriptivos.py
"""
import numpy as np
import pandas as pd
from matplotlib.patches import FancyBboxPatch
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))  # para importar common.py con python -I
from common import (CFG, EN, TINTA, TINTA2, GRIS, COL_ANIO, iniciar_log, cerrar_log, cargar_base, guardar_tabla,
                    guardar_figura, estilo, dec)

log = iniciar_log('02_descriptivos')
plt = estilo()
d = cargar_base()
v = d[d.valido == 1]
PCT_ENT = CFG['analisis']['pct_notas_enteras']

# ---------- flujo ----------
filas = []
for a, g in d.groupby('anio'):
    gv = g[g.valido == 1]
    filas.append(dict(anio=a, publicados=len(g), ausentes=int((g.motivo_exclusion == 'ausente').sum()),
                      anulados=int((g.motivo_exclusion == 'anulado').sum()), puntaje_cero=int((g.motivo_exclusion == 'puntaje_cero').sum()),
                      validos=len(gv), universidades=gv.cod_univ.nunique(), en_empate=int((gv.tam_empate > 1).sum())))
flujo = pd.DataFrame(filas)
flujo['excluidos'] = flujo.publicados - flujo.validos
flujo['pct_empate'] = (100 * flujo.en_empate / flujo.validos).round(1)
guardar_tabla(flujo, 'flujo_registros', log)

T = dict(ins='Applicants listed' if EN else 'Postulantes publicados', exc='Excluded' if EN else 'Excluidos',
         aus='absent' if EN else 'ausentes', anu='annulled' if EN else 'anulados', cero='zero score' if EN else 'puntaje cero',
         val='Valid exam score' if EN else 'Con puntaje válido', univ='universities' if EN else 'universidades',
         emp='Share their score\nwith another applicant' if EN else 'Comparten puntaje\ncon otro postulante')
fmt = lambda n: f'{int(n):,}'.replace(',', ' ')
fig, ax = plt.subplots(figsize=(7.2, 4.4)); ax.axis('off'); ax.set_xlim(0, 100); ax.set_ylim(0, 100)
def caja(x, y, w, h, txt, borde, fondo='white', negrita=False, fs=8):
    ax.add_patch(FancyBboxPatch((x - w / 2, y - h / 2), w, h, boxstyle='round,pad=0,rounding_size=1.2', fc=fondo, ec=borde, lw=1.1))
    ax.text(x, y, txt, ha='center', va='center', fontsize=fs, color=TINTA, fontweight='bold' if negrita else 'normal', linespacing=1.4)
def flecha(x, y1, y2):
    ax.annotate('', xy=(x, y2), xytext=(x, y1), arrowprops=dict(arrowstyle='-|>', color=TINTA2, lw=1, mutation_scale=9, shrinkA=0, shrinkB=0))
for i, r in enumerate(flujo.itertuples(index=False)):
    cx, col = (16 if i == 0 else 65), COL_ANIO[int(r.anio)]
    ax.text(cx, 97, str(int(r.anio)), ha='center', va='center', fontsize=11, fontweight='bold', color=col)
    caja(cx, 85, 28, 10, f"{T['ins']}\nn = {fmt(r.publicados)}", col)
    caja(cx, 47, 28, 13, f"{T['val']}\nn = {fmt(r.validos)}\n{int(r.universidades)} {T['univ']}", col, negrita=True)
    caja(cx, 11, 28, 13, f"{T['emp']}\nn = {fmt(r.en_empate)} ({dec(r.pct_empate, 1)} %)", col)
    flecha(cx, 80, 53.5); flecha(cx, 40.5, 17.5)
    ex = [f"{T['aus']}: {fmt(r.ausentes)}"] + ([f"{T['anu']}: {fmt(r.anulados)}"] if r.anulados else []) + \
         ([f"{T['cero']}: {fmt(r.puntaje_cero)}"] if r.puntaje_cero else [])
    caja(cx + 24.5, 66, 18, 15, f"{T['exc']}\nn = {fmt(r.excluidos)}\n" + '\n'.join(ex), GRIS, fondo='#f6f6f4', fs=7.2)
    ax.plot([cx, cx + 15.5], [66, 66], color=TINTA2, lw=1)
guardar_figura(fig, 'fig1_flujo', log)

# ---------- Tabla 1 ----------
def resumen(g):
    s = lambda x: f'{x.mean():.2f} ({x.std():.2f})'
    q = lambda x: f'{x.median():.2f} [{x.quantile(.25):.2f}–{x.quantile(.75):.2f}]'
    emp = g[g.tam_empate > 1]
    return pd.Series({'n': len(g), 'universidades': g.cod_univ.nunique(),
                      'pct_privada': round(100 * g.privada.mean(), 1),
                      'puntaje_media_de': s(g.puntaje), 'puntaje_mediana_riq': q(g.puntaje),
                      'nota_media_de': s(g.nota_univ), 'nota_mediana_riq': q(g.nota_univ),
                      'seleccionados': int((g.condicion == 'SELECCIONADO').sum()),
                      'pct_seleccionados': round(100 * (g.condicion == 'SELECCIONADO').mean(), 1),
                      'pct_en_empate': round(100 * len(emp) / len(g), 1)})
partes = [v.groupby(['anio', 'sede']).apply(resumen, include_groups=False),
          v.groupby(['anio', 'gestion']).apply(resumen, include_groups=False).rename(index=lambda x: f'GESTION_{x}' if isinstance(x, str) else x),
          v.groupby('anio').apply(resumen, include_groups=False).assign(grupo='TOTAL').set_index('grupo', append=True)]
for p in partes: p.index.names = ['anio', 'grupo']
t1 = pd.concat(partes).sort_index()
guardar_tabla(t1, 'tabla1_descriptivos', log, index=True)

# ---------- empates ----------
v = v.assign(entera=(v.nota_univ * 1000).round() % 1000 == 0)
ent = v.groupby(['anio', 'cod_univ']).entera.mean()
u_ent = ent[ent > PCT_ENT].reset_index()
guardar_tabla(u_ent.rename(columns={'entera': 'prop_notas_enteras'}).round(3), 'universidades_notas_enteras', log)
e = v[v.tam_empate > 1].copy()
e['empata_nota'] = e.groupby(['id_empate', 'nota_orden']).nota_orden.transform('size') > 1   # empate también en la nota: lo decide el sorteo
filas = []
for a, g in e.groupby('anio'):
    gg = g.drop_duplicates('id_empate')
    filas.append(dict(anio=a, en_empate=len(g), pct_en_empate=round(100 * len(g) / (v.anio == a).sum(), 1),
                      grupos=g.id_empate.nunique(), tam_mediana=int(gg.tam_empate.median()),
                      tam_p25=int(gg.tam_empate.quantile(.25)), tam_p75=int(gg.tam_empate.quantile(.75)), tam_max=int(gg.tam_empate.max()),
                      empatan_tambien_en_nota=int(g.empata_nota.sum()),
                      universidades_notas_enteras=int((u_ent.anio == a).sum())))
guardar_tabla(pd.DataFrame(filas), 'tabla_empates', log)
cerrar_log(log)
