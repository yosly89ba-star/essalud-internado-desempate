"""
03. Relación entre nota universitaria y puntaje: total, dentro de cada universidad y entre universidades.
Tabla 2 y Figura 2. IC 95 % por bootstrap de universidades.
Uso: python -I src\03_correlaciones.py
"""
import numpy as np
import pandas as pd
from scipy.stats import spearmanr, pearsonr
from matplotlib.lines import Line2D
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))  # para importar common.py con python -I
from common import (CFG, EN, TINTA, TINTA2, GRIS, COL_ANIO, COL_GEST, MARC_GEST, iniciar_log, cerrar_log, cargar_validos,
                    guardar_tabla, guardar_figura, estilo, dec, formato_ejes)

log = iniciar_log('03_correlaciones')
plt = estilo()
import matplotlib
v = cargar_validos()
NBOOT, MIN_N = CFG['analisis']['n_boot'], CFG['analisis']['min_postulantes']
ANIOS = sorted(v.anio.unique())

def centrar(g):
    return g.assign(nc=g.nota_univ - g.groupby('cod_univ').nota_univ.transform('mean'),
                    pc=g.puntaje - g.groupby('cod_univ').puntaje.transform('mean'))
def medias(g):
    m = g.groupby('cod_univ').agg(n=('nota_univ', 'size'), nota=('nota_univ', 'mean'), puntaje=('puntaje', 'mean'))
    return m[m.n >= MIN_N]
def estimar(g):
    c = centrar(g); m = medias(g)
    return dict(total=spearmanr(g.nota_univ, g.puntaje)[0], dentro=pearsonr(c.nc, c.pc)[0], entre=spearmanr(m.nota, m.puntaje)[0])

rng = np.random.default_rng(CFG['semilla'])
filas = []
for a in ANIOS:
    g = v[v.anio == a]; est = estimar(g); us = g.cod_univ.unique(); grupos = dict(tuple(g.groupby('cod_univ')))
    boot = []
    for _ in range(NBOOT):
        mu = rng.choice(us, len(us), replace=True)
        boot.append(estimar(pd.concat([grupos[u].assign(cod_univ=f'{u}_{k}') for k, u in enumerate(mu)])))
    boot = pd.DataFrame(boot)
    for nivel in ['total', 'dentro', 'entre']:
        lo, hi = np.nanpercentile(boot[nivel], [2.5, 97.5])
        filas.append(dict(anio=a, nivel=nivel, coef='Spearman' if nivel != 'dentro' else 'Pearson (centrado)',
                          r=round(est[nivel], 3), ic95_inf=round(lo, 3), ic95_sup=round(hi, 3),
                          n=len(g) if nivel != 'entre' else len(medias(g))))
corr = pd.DataFrame(filas)
guardar_tabla(corr, 'tabla2_correlaciones', log)

# sensibilidad de la correlación entre universidades al mínimo de postulantes (Tabla S4)
def entre(g, k):
    m = g.groupby('cod_univ').agg(n=('nota_univ', 'size'), nota=('nota_univ', 'mean'), puntaje=('puntaje', 'mean'))
    m = m[m.n >= k]
    return spearmanr(m.nota, m.puntaje)[0], len(m)
rng = np.random.default_rng(CFG['semilla']); filas = []
for a in ANIOS:
    g = v[v.anio == a]; us = g.cod_univ.unique(); grupos = dict(tuple(g.groupby('cod_univ')))
    muestras = [pd.concat([grupos[u].assign(cod_univ=f'{u}_{k}') for k, u in enumerate(rng.choice(us, len(us), replace=True))])
                for _ in range(NBOOT)]
    for k in (1, 10, MIN_N, 30):
        r, nu = entre(g, k); lo, hi = np.nanpercentile([entre(b, k)[0] for b in muestras], [2.5, 97.5])
        filas.append(dict(anio=a, minimo_postulantes='sin umbral' if k == 1 else k, universidades=nu,
                          rho=round(r, 3), ic95_inf=round(lo, 3), ic95_sup=round(hi, 3)))
guardar_tabla(pd.DataFrame(filas), 'tablaS4_correlacion_umbrales', log)

# ---------- Figura 2 ----------
T = dict(entre='Between universities' if EN else 'Entre universidades', dentro='Within universities' if EN else 'Dentro de cada universidad',
         xm='Mean exam score' if EN else 'Puntaje medio en el examen', ym='Mean university grade' if EN else 'Nota universitaria media',
         xd='Exam score, centred within university' if EN else 'Puntaje centrado en su universidad',
         yd='Grade, centred within university' if EN else 'Nota centrada en su universidad',
         pub='Public' if EN else 'Pública', priv='Private' if EN else 'Privada')
fig, axs = plt.subplots(2, 2, figsize=(7.2, 6.6))
for j, a in enumerate(ANIOS):
    g = v[v.anio == a]; cr = corr[corr.anio == a].set_index('nivel')
    ax = axs[0, j]; m = medias(g).join(g.drop_duplicates('cod_univ').set_index('cod_univ').gestion)
    ax.axhline(g.nota_univ.mean(), color=GRIS, lw=0.8, ls=(0, (3, 3)), zorder=1)
    ax.axvline(g.puntaje.mean(), color=GRIS, lw=0.8, ls=(0, (3, 3)), zorder=1)
    for gest, x in m.groupby('gestion'):
        ax.scatter(x.puntaje, x.nota, s=14 + x.n * 0.8, marker=MARC_GEST[gest], color=COL_GEST[gest], alpha=0.8, ec='white', lw=0.9, zorder=3)
    ax.set_title(f'{a} · {T["entre"]}', loc='left', fontweight='bold', color=COL_ANIO[a], pad=14)
    ax.set_xlabel(T['xm']); ax.set_ylabel(T['ym'] if j == 0 else '')
    ax2 = axs[1, j]; c = centrar(g)
    ax2.hexbin(c.pc, c.nc, gridsize=28, mincnt=1, cmap=matplotlib.colors.LinearSegmentedColormap.from_list('c', ['#f2f2ef', COL_ANIO[a]]),
               lw=0.2, edgecolors='white')
    b1, b0 = np.polyfit(c.pc, c.nc, 1); xs = np.array([c.pc.quantile(.01), c.pc.quantile(.99)])
    ax2.plot(xs, b0 + b1 * xs, color=TINTA, lw=1.6)
    ax2.set_title(f'{a} · {T["dentro"]}', loc='left', fontweight='bold', color=COL_ANIO[a], pad=14)
    ax2.set_xlabel(T['xd']); ax2.set_ylabel(T['yd'] if j == 0 else '')
    for axx, niv, sim in ((ax, 'entre', 'ρ'), (ax2, 'dentro', 'r')):
        r = cr.loc[niv]
        txt = (f'{sim} = {dec(r.r)} (95% CI {dec(r.ic95_inf)} to {dec(r.ic95_sup)})' if EN else
               f'{sim} = {dec(r.r)} (IC 95 %: {dec(r.ic95_inf)} a {dec(r.ic95_sup)})')
        axx.text(0, 1.015, txt, transform=axx.transAxes, ha='left', va='bottom', fontsize=7.8, color=TINTA2)
# mismo eje y en A y B, con margen para que ningún marcador quede cortado
ys = pd.concat([medias(v[v.anio == a]).nota for a in ANIOS]); pad =  0.12 * (ys.max() - ys.min())
for j in range(2): axs[0, j].set_ylim(ys.min() - pad, ys.max() + pad)
for k in ('x', 'y'):
    lims = [getattr(axs[1, j], f'get_{k}lim')() for j in range(2)]
    for j in range(2): getattr(axs[1, j], f'set_{k}lim')(min(l[0] for l in lims), max(l[1] for l in lims))
for ax, L in zip(axs.flat, 'ABCD'):
    ax.text(-0.13, 1.13, L, transform=ax.transAxes, fontsize=12, fontweight='bold', color=TINTA)
    formato_ejes(ax)
fig.tight_layout(h_pad=2.2, w_pad=1.6, rect=(0, 0, 1, 0.965))
fig.legend(handles=[Line2D([], [], marker=MARC_GEST[k], ls='', color=COL_GEST[k], ms=7, label=T['pub' if k == 'PUBLICA' else 'priv'])
                    for k in COL_GEST], loc='upper center', bbox_to_anchor=(0.5, 1.0), ncol=2, fontsize=8.5)
guardar_figura(fig, 'fig2_correlacion_entre_dentro', log)
cerrar_log(log)
