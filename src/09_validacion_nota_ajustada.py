"""
09. Validación de la nota ajustada con el examen como criterio común.
¿La nota ajustada por universidad compara mejor a los postulantes de distintas universidades que la nota universitaria?
Para no usar los mismos datos en el ajuste y en la validación, los efectos de universidad se estiman en 2026
y se aplican a la nota de 2027 (validación fuera de muestra). Como referencia, se informa también el ajuste del mismo año.

Se comparan la nota universitaria y la nota ajustada según:
  1. su correlación con el puntaje: total (Spearman), dentro de cada universidad (Pearson centrado) y entre
     universidades (Spearman de las medias, universidades con al menos min_postulantes);
  2. el CCI condicional: proporción de la varianza no explicada por el puntaje que corresponde a la universidad;
  3. la coincidencia con el examen en el grupo superior: de los postulantes en el 20 % superior según cada nota
     (dentro de cada sede), qué porcentaje está también en el 20 % superior según el puntaje.
IC 95 %: bootstrap de universidades (n_boot réplicas). Diferencia = nota ajustada − nota universitaria.

Salidas: tabla9_validacion_nota_ajustada.csv
Uso: python -I src\\09_validacion_nota_ajustada.py   (requiere haber corrido 04_multinivel.py)
"""
import numpy as np
import pandas as pd
from scipy.stats import spearmanr, pearsonr
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))  # para importar common.py con python -I
from common import CFG, DIRS, iniciar_log, cerrar_log, cargar_validos, guardar_tabla, ajustar, cci, remuestrear_universidades

log = iniciar_log('09_validacion_nota_ajustada')
NBOOT, MIN_N, P_SUP = CFG['analisis']['n_boot'], CFG['analisis']['min_postulantes'], 0.20
v = cargar_validos()
ef = pd.read_csv(DIRS['datos'] / 'efectos_universidad.csv')


def muestra(anio, anio_efectos):
    """Postulantes de `anio` con la nota ajustada por los efectos estimados en `anio_efectos`."""
    g = v[v.anio == anio].merge(ef[ef.anio == anio_efectos][['cod_univ', 'efecto']], on='cod_univ', how='inner')
    g['nota_aj'] = g.nota_univ - g.efecto
    return g


def superior(s, p=P_SUP):
    """Indicador del grupo superior (p) dentro de una sede; los empates en el límite entran todos."""
    return s >= s.quantile(1 - p)


def medidas(g, col):
    c = g.assign(nc=g[col] - g.groupby('cod_univ')[col].transform('mean'),
                 pc=g.puntaje - g.groupby('cod_univ').puntaje.transform('mean'))
    m = g.groupby('cod_univ').agg(n=(col, 'size'), nota=(col, 'mean'), puntaje=('puntaje', 'mean'))
    m = m[m.n >= MIN_N]
    top_nota = g.groupby('sede')[col].transform(superior)
    top_exam = g.groupby('sede').puntaje.transform(superior)
    return dict(total=spearmanr(g[col], g.puntaje)[0],
                dentro=pearsonr(c.nc, c.pc)[0],
                entre=spearmanr(m.nota, m.puntaje)[0],
                cci_condicional=cci(ajustar(f'{col} ~ pz + C(sede)', g)),
                coincidencia_20=100 * top_exam[top_nota].mean())


def evaluar(g, etiqueta, rng):
    est = {k: medidas(g, k) for k in ('nota_univ', 'nota_aj')}
    boot = []
    for _ in range(NBOOT):
        gb = remuestrear_universidades(g, rng)
        try:
            boot.append({k: medidas(gb, k) for k in ('nota_univ', 'nota_aj')})
        except Exception:
            pass
    filas = []
    for med in est['nota_univ']:
        b_n = np.array([b['nota_univ'][med] for b in boot]); b_a = np.array([b['nota_aj'][med] for b in boot])
        lo_n, hi_n = np.nanpercentile(b_n, [2.5, 97.5]); lo_a, hi_a = np.nanpercentile(b_a, [2.5, 97.5])
        lo_d, hi_d = np.nanpercentile(b_a - b_n, [2.5, 97.5])
        filas.append(dict(analisis=etiqueta, medida=med,
                          nota_univ=round(est['nota_univ'][med], 3), nota_univ_ic95=f'{lo_n:.3f} a {hi_n:.3f}',
                          nota_ajustada=round(est['nota_aj'][med], 3), nota_ajustada_ic95=f'{lo_a:.3f} a {hi_a:.3f}',
                          diferencia=round(est['nota_aj'][med] - est['nota_univ'][med], 3), diferencia_ic95=f'{lo_d:.3f} a {hi_d:.3f}',
                          n=len(g), universidades=g.cod_univ.nunique(), bootstrap_validos=len(boot)))
    log.info(f'{etiqueta}: {len(g)} postulantes, {g.cod_univ.nunique()} universidades, {len(boot)} réplicas válidas')
    return filas


rng = np.random.default_rng(CFG['semilla'])
g27 = muestra(2027, 2026)
log.info(f'Principal: se excluyen {(v.anio == 2027).sum() - len(g27)} postulantes de 2027 de universidades sin efecto en 2026')
filas = evaluar(g27, 'Principal: 2027 con efectos de 2026 (fuera de muestra)', rng)
for a in sorted(v.anio.unique()):
    filas += evaluar(muestra(a, a), f'Referencia: {a} con efectos del mismo año', rng)
guardar_tabla(pd.DataFrame(filas), 'tabla9_validacion_nota_ajustada', log)
cerrar_log(log)
