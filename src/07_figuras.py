"""
07. Figuras 3 a 6 a partir de las tablas y datos de los scripts 04 y 05.
  Figura 3  CCI de la nota universitaria frente al puntaje (H1)
  Figura 4  Efecto de calificación de cada universidad a igual puntaje (H2)
  Figura 5  Estabilidad de los efectos entre 2026 y 2027 (H2)
  Figura 6  Consecuencias del desempate: corte de la etapa complementaria 2026 y cambio medio de posición
Uso: python -I src\07_figuras.py
"""
import numpy as np
import pandas as pd
from matplotlib.lines import Line2D
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))  # para importar common.py con python -I
from common import (CFG, EN, DIRS, TINTA, TINTA2, GRIS, GRIS_CLARO, REJILLA, COL_ANIO, COL_GEST, MARC_GEST,
                    iniciar_log, cerrar_log, guardar_figura, estilo, dec, formato_ejes)

log = iniciar_log('07_figuras')
plt = estilo()
TAB, DAT = DIRS['tablas'], DIRS['datos']
MIN_N = CFG['analisis']['min_postulantes']
T = {'es': dict(pub='Pública', priv='Privada', nota='Nota universitaria', exam='Puntaje del examen',
                cci='Proporción de la varianza explicada por la universidad (CCI)',
                efecto='Efecto de calificación de la universidad\n(puntos de nota a igual puntaje en el examen)',
                e26='Efecto de calificación en 2026', e27='Efecto de calificación en 2027',
                real='Orden real\n(nota universitaria)', cf='Orden con la nota\najustada por universidad',
                corte='Corte: {} vacantes', pos='Posición dentro del grupo empatado en {}',
                cambio='Cambio medio de posición dentro del empate\n(+ retrocede, − avanza)', igual='Línea de igualdad',
                sorteo='Decidido por sorteo', menor=f'< {MIN_N} postulantes (tono claro)',
                compl='etapa complementaria', todos='Todos los empates', ic='IC 95 %:', a=' a ', univ='universidades'),
     'en': dict(pub='Public', priv='Private', nota='University grade', exam='Exam score',
                cci='Share of variance explained by university (ICC)',
                efecto='University grading effect\n(grade points at equal exam score)',
                e26='Grading effect in 2026', e27='Grading effect in 2027',
                real='Actual order\n(university grade)', cf='Order with grade\nadjusted for university',
                corte='Cut-off: {} places', pos='Position within the group tied at {}',
                cambio='Mean change in position within tie\n(+ moves back, − moves up)', igual='Identity line',
                sorteo='Decided by lottery', menor=f'< {MIN_N} applicants (light shade)',
                compl='complementary stage', todos='All ties', ic='95% CI', a=' to ', univ='universities')}['en' if EN else 'es']

def leyenda_gestion(ax, extra=None, **kw):
    h = [Line2D([], [], marker=MARC_GEST[g], ls='', color=COL_GEST[g], ms=6, label=T['pub' if g == 'PUBLICA' else 'priv']) for g in COL_GEST]
    return ax.legend(handles=h + (extra or []), **kw)
def titulo(ax, letra, texto, color=TINTA):
    ax.set_title(f'{letra}   {texto}', loc='left', fontweight='bold', color=color, pad=10)

# ================= Figura 3 =================
h1 = pd.read_csv(TAB / 'tabla3_h1_cci.csv')
fig, ax = plt.subplots(figsize=(7.2, 2.4))
medidas = [('Puntaje del examen', T['exam'], GRIS, 'white'), ('Nota universitaria', T['nota'], TINTA, TINTA)]
anios = sorted(h1.anio.unique())
for i, a in enumerate(anios):
    y = len(anios) - 1 - i; r = h1[h1.anio == a].set_index('medida')
    ax.plot([r.loc['Puntaje del examen', 'cci'], r.loc['Nota universitaria', 'cci']], [y, y], color=GRIS_CLARO, lw=6, solid_capstyle='round', zorder=1)
    for med, _, col, fc in medidas:
        x = r.loc[med]
        ax.plot([x.ic95_inf, x.ic95_sup], [y, y], color=col, lw=1.4, zorder=2)
        ax.scatter(x.cci, y, s=70, color=fc, edgecolor=col, lw=1.6, zorder=3)
        ax.text(x.cci, y + 0.22, dec(x.cci), ha='center', va='bottom', fontsize=8.5, color=TINTA, fontweight='bold')
    razon = r.loc['Nota universitaria', 'cci'] / r.loc['Puntaje del examen', 'cci']
    ax.text(0.715, y, f'×{dec(razon, 1)}', ha='left', va='center', fontsize=10, color=COL_ANIO[a], fontweight='bold')
ax.set_yticks(range(len(anios))); ax.set_yticklabels([str(a) for a in anios[::-1]], fontsize=10, fontweight='bold')
for lbl, a in zip(ax.get_yticklabels(), anios[::-1]): lbl.set_color(COL_ANIO[a])
ax.set_xlim(0, 0.78); ax.set_ylim(-0.6, len(anios) - 0.2); ax.set_xlabel(T['cci']); ax.grid(axis='y', visible=False)
formato_ejes(ax, y=False, k=1)
ax.legend(handles=[Line2D([], [], marker='o', ls='', mfc=fc, mec=col, mew=1.6, ms=7, label=etq) for _, etq, col, fc in medidas],
          loc='upper center', bbox_to_anchor=(0.45, 1.22), ncol=2)
guardar_figura(fig, 'fig3_cci', log)

# ================= Figura 4 =================
ef = pd.read_csv(DAT / 'efectos_universidad.csv')
orden = ef.groupby('cod_univ').efecto.mean().sort_values().index.tolist(); pos = {u: i for i, u in enumerate(orden)}
fig, axs = plt.subplots(1, 2, figsize=(7.2, 7.6), sharey=True, sharex=True)
for ax, (a, g) in zip(axs, ef.groupby('anio')):
    ax.axvline(0, color=TINTA2, lw=0.9, zorder=1)
    for _, r in g.iterrows():
        y = pos[r.cod_univ]; c = COL_GEST[r.gestion]; alfa = 1 if r.n >= MIN_N else 0.4
        ax.plot([r.ic95_inf, r.ic95_sup], [y, y], color=c, lw=1.3, alpha=alfa, zorder=2, solid_capstyle='round')
        ax.scatter(r.efecto, y, marker=MARC_GEST[r.gestion], s=26, color=c, edgecolor='white', lw=0.6, alpha=alfa, zorder=3)
    titulo(ax, 'A' if a == anios[0] else 'B', str(a), COL_ANIO[a])
    ax.grid(axis='y', visible=False); ax.set_xlabel(T['efecto']); formato_ejes(ax, y=False, k=1)
axs[0].set_yticks(range(len(orden))); axs[0].set_yticklabels(orden, fontsize=7); axs[0].set_ylim(-0.8, len(orden) - 0.2)
leyenda_gestion(axs[1], extra=[Line2D([], [], ls='', label=T['menor'])], loc='lower right', fontsize=7.5)
fig.tight_layout(w_pad=1.5)
guardar_figura(fig, 'fig4_efecto_universidad', log)

# ================= Figura 5 =================
est = pd.read_csv(TAB / 'tabla5_h2_estabilidad.csv').iloc[0]
w = ef.pivot(index='cod_univ', columns='anio', values='efecto'); nn = ef.pivot(index='cod_univ', columns='anio', values='n')
gest = ef.drop_duplicates('cod_univ').set_index('cod_univ').gestion
x = w[(nn >= MIN_N).all(axis=1)].dropna()
fig, ax = plt.subplots(figsize=(4.6, 4.4))
lim = [min(x.min().min(), -0.2) - 0.25, max(x.max().max(), 0.2) + 0.25]
ax.plot(lim, lim, color=GRIS, lw=0.9, ls=(0, (4, 3)), zorder=1)
ax.axhline(0, color=REJILLA, lw=0.8); ax.axvline(0, color=REJILLA, lw=0.8)
for u, r in x.iterrows():
    ax.scatter(r[anios[0]], r[anios[1]], s=10 + nn.loc[u].mean() * 0.35, marker=MARC_GEST[gest[u]], color=COL_GEST[gest[u]],
               alpha=0.8, edgecolor='white', lw=0.8, zorder=3)
for u in list(x.sum(axis=1).nlargest(3).index) + list(x.sum(axis=1).nsmallest(3).index):
    ax.annotate(u, (x.loc[u, anios[0]], x.loc[u, anios[1]]), xytext=(5, -2), textcoords='offset points', fontsize=7.5, color=TINTA2)
ax.set_xlim(lim); ax.set_ylim(lim); ax.set_aspect('equal'); ax.set_xlabel(T['e26']); ax.set_ylabel(T['e27']); formato_ejes(ax, k=1)
ax.text(0.03, 0.97, f"r = {dec(est.r)} ({T['ic']} {dec(est.ic95_inf)}{T['a']}{dec(est.ic95_sup)})\n{int(est.universidades)} {T['univ']}",
        transform=ax.transAxes, va='top', fontsize=8.5, color=TINTA)
leyenda_gestion(ax, extra=[Line2D([], [], color=GRIS, lw=0.9, ls=(0, (4, 3)), label=T['igual'])], loc='lower right', fontsize=8)
guardar_figura(fig, 'fig5_estabilidad', log)

# ================= Figura 6 =================
t = pd.read_csv(DAT / 'complementaria_2026_corte.csv')
t8 = pd.read_csv(TAB / 'tabla8_complementaria_2026.csv').iloc[0]; cupos = int(t8.cupos_para_el_empate)
fig = plt.figure(figsize=(7.2, 5.2))
ax = fig.add_axes([0.06, 0.08, 0.50, 0.82]); ax2 = fig.add_axes([0.68, 0.24, 0.30, 0.56])
ax.axhline(cupos + 0.5, color=TINTA, lw=1, ls=(0, (4, 3)), zorder=1)
ax.text(-0.62, cupos + 0.1, T['corte'].format(cupos), ha='left', va='bottom', fontsize=8, color=TINTA, fontweight='bold')
for _, r in t.iterrows():
    cruza = (r.real == 'accede_por_nota' and not r.accede_cf) or (r.real == 'no_accede_por_nota' and r.accede_cf)
    c = COL_GEST[r.gestion]
    ax.plot([0, 1], [r.pos_real, r.pos_cf], color=c, lw=1.8 if cruza else 0.7, alpha=0.95 if cruza else 0.25, zorder=3 if cruza else 2)
    for xx, yy in ((0, r.pos_real), (1, r.pos_cf)):
        ax.scatter(xx, yy, s=16 if cruza else 8, marker=MARC_GEST[r.gestion], color=c, alpha=0.95 if cruza else 0.35, zorder=4, edgecolor='white', lw=0.4)
s = t[t.real == 'sorteo'].pos_real
ax.annotate(f"{T['sorteo']}\n(n = {len(s)})", xy=(-0.03, s.mean()), xytext=(-0.10, s.mean() + 8), fontsize=7.5, color=TINTA2,
            arrowprops=dict(arrowstyle='-', color=TINTA2, lw=0.7), ha='right', va='center')
ax.set_xlim(-0.65, 1.12); ax.set_ylim(len(t) + 1, 0); ax.set_xticks([0, 1]); ax.set_xticklabels([T['real'], T['cf']], fontsize=8.5)
ax.set_ylabel(T['pos'].format(dec(t8.puntaje_corte))); ax.grid(False); ax.spines['bottom'].set_visible(False); ax.tick_params(axis='x', length=0)
titulo(ax, 'A', f"{anios[0]} · {T['compl']}")
leyenda_gestion(ax, loc='lower left', fontsize=8, bbox_to_anchor=(-0.02, -0.02))
b = pd.read_csv(TAB / 'tabla7b_desempate_gestion.csv')
for _, r in b.iterrows():
    y = {anios[0]: 1, anios[1]: 0}[r.anio] + (0.15 if r.gestion == 'PUBLICA' else -0.15)
    ax2.plot([r.ic95_inf, r.ic95_sup], [y, y], color=COL_GEST[r.gestion], lw=1.6)
    ax2.scatter(r.cambio_medio, y, marker=MARC_GEST[r.gestion], s=40, color=COL_GEST[r.gestion], edgecolor='white', lw=0.6, zorder=3)
    pos_x = r.ic95_sup + 0.15 if r.cambio_medio > 0 else r.ic95_inf - 0.15
    ax2.text(pos_x, y, dec(r.cambio_medio), va='center', ha='left' if r.cambio_medio > 0 else 'right', fontsize=7.5, color=TINTA)
ax2.axvline(0, color=TINTA2, lw=0.9); ax2.set_yticks([1, 0]); ax2.set_yticklabels([str(a) for a in anios], fontweight='bold')
for lbl, a in zip(ax2.get_yticklabels(), anios): lbl.set_color(COL_ANIO[a])
ax2.set_ylim(-0.6, 1.6); ax2.set_xlim(np.floor(b.ic95_inf.min()) - 1.5, max(2.5, b.ic95_sup.max() + 1.2))  # margen para las etiquetas
ax2.grid(axis='y', visible=False); ax2.set_xlabel(T['cambio'], fontsize=8)
formato_ejes(ax2, y=False); titulo(ax2, 'B', T['todos'])
guardar_figura(fig, 'fig6_desempate', log)
cerrar_log(log)
