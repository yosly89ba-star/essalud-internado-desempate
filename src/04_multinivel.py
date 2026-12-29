"""
04. Modelos multinivel (postulantes dentro de universidades), por año:
  H1  CCI de la nota universitaria y del puntaje (modelos nulos con sede como efecto fijo), IC bootstrap.
  H2  nota ~ puntaje_z + sede + (1 | universidad): efecto de calificación de cada universidad (BLUP) y su estabilidad.
  Gestión: diferencia privada - pública en la nota (cruda y a igual puntaje) y en el puntaje.
Salidas: tablas 3 a 6, tabla S3 (efectos por universidad), figura S1 (diagnóstico), datos/efectos_universidad.csv
Uso: python -I src\04_multinivel.py
"""
import numpy as np
import pandas as pd
import statsmodels.formula.api as smf
from scipy import stats
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))  # para importar common.py con python -I
from common import (CFG, EN, TINTA, TINTA2, GRIS, COL_ANIO, iniciar_log, cerrar_log, cargar_validos, guardar_tabla,
                    guardar_datos, guardar_figura, estilo, ajustar, cci, remuestrear_universidades, formato_ejes)

log = iniciar_log('04_multinivel')
v = cargar_validos()
NBOOT, MIN_N = CFG['analisis']['n_boot'], CFG['analisis']['min_postulantes']
ANIOS = sorted(v.anio.unique())

# ================= H1 =================
rng = np.random.default_rng(CFG['semilla'])
filas = []
for a in ANIOS:
    g = v[v.anio == a]
    est = {y: cci(ajustar(f'{y} ~ C(sede)', g)) for y in ('nota_univ', 'puntaje')}
    boot = []
    for _ in range(NBOOT):
        gb = remuestrear_universidades(g, rng)
        try: boot.append({y: cci(ajustar(f'{y} ~ C(sede)', gb)) for y in ('nota_univ', 'puntaje')})
        except Exception: pass
    b = pd.DataFrame(boot); b['dif'] = b.nota_univ - b.puntaje
    for y, nombre in (('nota_univ', 'Nota universitaria'), ('puntaje', 'Puntaje del examen'), ('dif', 'Diferencia (nota − examen)')):
        e = est['nota_univ'] - est['puntaje'] if y == 'dif' else est[y]
        lo, hi = np.percentile(b[y], [2.5, 97.5])
        filas.append(dict(anio=a, medida=nombre, cci=round(e, 3), ic95_inf=round(lo, 3), ic95_sup=round(hi, 3),
                          n=len(g), universidades=g.cod_univ.nunique(), bootstrap_validos=len(b)))
    log.info(f'H1 {a}: bootstrap terminado ({len(b)} réplicas válidas)')
guardar_tabla(pd.DataFrame(filas), 'tabla3_h1_cci', log)

# ================= H2 =================
efectos, filas, modelos = [], [], {}
for a in ANIOS:
    g = v[v.anio == a]
    m = ajustar('nota_univ ~ pz + C(sede)', g); modelos[a] = (m, g)
    mml = ajustar('nota_univ ~ pz + C(sede)', g, reml=False)
    ols = smf.ols('nota_univ ~ pz + C(sede)', g).fit()
    lr = 2 * (mml.llf - ols.llf); p_lr = 0.5 * stats.chi2.sf(lr, 1)     # varianza en el borde del espacio: mezcla 50:50 de chi2(0) y chi2(1)
    vu = float(m.cov_re.iloc[0, 0]); ci = m.conf_int().loc['pz']
    filas.append(dict(anio=a, n=len(g), universidades=g.cod_univ.nunique(),
                      beta_puntaje_z=round(m.params['pz'], 3), beta_ic95_inf=round(ci[0], 3), beta_ic95_sup=round(ci[1], 3),
                      var_universidad=round(vu, 3), de_universidad=round(np.sqrt(vu), 3), var_residual=round(m.scale, 3),
                      cci_condicional=round(vu / (vu + m.scale), 3), lr=round(lr, 1), p_lr=f'{p_lr:.1e}'))
    n_u = g.groupby('cod_univ').size()
    for u, re in m.random_effects.items():
        se = float(np.sqrt(m.random_effects_cov[u].iloc[0, 0]))
        efectos.append(dict(anio=a, cod_univ=u, n=int(n_u[u]), efecto=float(re.iloc[0]), ee=se))
guardar_tabla(pd.DataFrame(filas), 'tabla4_h2_modelo', log)
ef = pd.DataFrame(efectos).merge(v.drop_duplicates('cod_univ')[['cod_univ', 'gestion']], on='cod_univ')
ef['ic95_inf'], ef['ic95_sup'] = ef.efecto - 1.96 * ef.ee, ef.efecto + 1.96 * ef.ee
guardar_datos(ef.round(4), 'efectos_universidad')
s2 = ef.pivot_table(index=['cod_univ', 'gestion'], columns='anio', values=['n', 'efecto', 'ic95_inf', 'ic95_sup'])
s2.columns = [f'{c}_{a}' for c, a in s2.columns]
s2 = s2[[f'{c}_{a}' for a in ANIOS for c in ('n', 'efecto', 'ic95_inf', 'ic95_sup')]].round(2).reset_index()
guardar_tabla(s2, 'tablaS3_efectos_universidad', log)
for a, g in ef.groupby('anio'):
    log.info(f'H2 {a}: efectos de {g.efecto.min():.2f} a {g.efecto.max():.2f}; IC excluye 0 en {((g.ic95_inf > 0) | (g.ic95_sup < 0)).sum()} de {len(g)}')

# estabilidad 2026-2027
w = ef.pivot(index='cod_univ', columns='anio', values='efecto'); nn = ef.pivot(index='cod_univ', columns='anio', values='n')
def estabilidad(mask, etiqueta):
    x = w[mask].dropna()
    r, p = stats.pearsonr(x[ANIOS[0]], x[ANIOS[1]]); rho = stats.spearmanr(x[ANIOS[0]], x[ANIOS[1]])[0]
    z, se = np.arctanh(r), 1 / np.sqrt(len(x) - 3)
    return dict(muestra=etiqueta, universidades=len(x), r=round(r, 3), ic95_inf=round(np.tanh(z - 1.96 * se), 3),
                ic95_sup=round(np.tanh(z + 1.96 * se), 3), p=f'{p:.1e}', rho_spearman=round(rho, 3))
guardar_tabla(pd.DataFrame([estabilidad((nn >= MIN_N).all(axis=1), f'>= {MIN_N} postulantes en ambos años'),
                            estabilidad(nn.notna().all(axis=1), 'todas las presentes en ambos años')]), 'tabla5_h2_estabilidad', log)

# ================= gestión =================
filas = []
for a in ANIOS:
    g = v[v.anio == a]
    for f, nombre in (('nota_univ ~ C(sede) + privada', 'Nota universitaria (sin ajustar)'),
                      ('nota_univ ~ pz + C(sede) + privada', 'Nota universitaria a igual puntaje'),
                      ('pz ~ C(sede) + privada', 'Puntaje del examen (DE)')):
        m = ajustar(f, g); ci = m.conf_int().loc['privada']
        filas.append(dict(anio=a, resultado=nombre, dif_privada_menos_publica=round(m.params['privada'], 3),
                          ic95_inf=round(ci[0], 3), ic95_sup=round(ci[1], 3), p=round(m.pvalues['privada'], 4)))
guardar_tabla(pd.DataFrame(filas), 'tabla6_gestion_modelos', log)
filas = []
for (a, gest), x in v.groupby(['anio', 'gestion']):
    filas.append(dict(anio=a, gestion=gest, postulantes=len(x), universidades=x.cod_univ.nunique(),
                      pct_de_postulantes=round(100 * len(x) / (v.anio == a).sum(), 1),
                      seleccionados=int((x.condicion == 'SELECCIONADO').sum()),
                      pct_seleccionados_del_grupo=round(100 * (x.condicion == 'SELECCIONADO').mean(), 1),
                      pct_de_los_seleccionados=round(100 * (x.condicion == 'SELECCIONADO').sum() / ((v.anio == a) & (v.condicion == 'SELECCIONADO')).sum(), 1)))
guardar_tabla(pd.DataFrame(filas), 'tabla6b_gestion_seleccion', log)

# ================= diagnóstico (Figura S1) =================
plt = estilo()
fig, axs = plt.subplots(2, 2, figsize=(7.2, 6.0))
T = dict(res='Standardised residuals' if EN else 'Residuos estandarizados', re='University effects (BLUP)' if EN else 'Efectos de universidad (BLUP)',
         teo='Theoretical normal quantiles' if EN else 'Cuantiles teóricos (normal)', obs='Observed quantiles' if EN else 'Cuantiles observados')
for j, a in enumerate(ANIOS):
    m, g = modelos[a]
    res = m.resid / np.sqrt(m.scale)
    blup = np.array([float(r.iloc[0]) for r in m.random_effects.values()])
    for i, (x, tit) in enumerate(((res, T['res']), (blup, T['re']))):
        ax = axs[i, j]; (osm, osr), (sl, it, _) = stats.probplot(x, dist='norm')
        ax.scatter(osm, osr, s=6 if i == 0 else 18, color=COL_ANIO[a], alpha=0.35 if i == 0 else 0.8, lw=0)
        ax.plot(osm, sl * osm + it, color=TINTA, lw=1)
        ax.set_title(f'{a} · {tit}', loc='left', fontweight='bold', color=COL_ANIO[a])
        ax.set_xlabel(T['teo']); ax.set_ylabel(T['obs'] if j == 0 else ''); formato_ejes(ax)
fig.tight_layout(h_pad=1.8)
guardar_figura(fig, 'figS1_diagnostico_h2', log)
for a in ANIOS:
    m, g = modelos[a]; res = m.resid / np.sqrt(m.scale)
    log.info(f'Diagnóstico {a}: asimetría residuos {stats.skew(res):.2f}, curtosis {stats.kurtosis(res):.2f}')
cerrar_log(log)
