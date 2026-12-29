"""
05. Consecuencias del desempate (ejercicio contrafactual).
Dentro de cada grupo de empate se compara el orden real (nota universitaria) con el orden que daría la nota
ajustada por el efecto de calificación de la universidad (nota - BLUP del script 04).
También: corte de la etapa complementaria 2026 y sensibilidad con los efectos del año anterior.
Salidas: tablas 7, 7b, 8 y datos/contrafactual_empates.csv, datos/complementaria_2026_corte.csv
Uso: python -I src\05_desempate.py   (requiere haber corrido 04_multinivel.py)
"""
import numpy as np
import pandas as pd
from scipy import stats
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))  # para importar common.py con python -I
from common import CFG, DIRS, iniciar_log, cerrar_log, cargar_validos, guardar_tabla, guardar_datos

log = iniciar_log('05_desempate')
VAC = CFG['analisis']['vacantes_complementaria_2026']
v = cargar_validos()
ef = pd.read_csv(DIRS['datos'] / 'efectos_universidad.csv')
v = v.merge(ef[['anio', 'cod_univ', 'efecto']], on=['anio', 'cod_univ'])
v['nota_aj'] = v.nota_univ - v.efecto

def contrafactual(datos, col_aj='nota_aj'):
    e = datos[datos.tam_empate > 1].copy()
    # rangos promedio: si dos postulantes también empatan en la nota, su orden lo decide el sorteo y no se inventa uno
    e['pos_real'] = e.groupby('id_empate').nota_orden.rank(ascending=False, method='average')   # nota a 3 decimales, como EsSalud
    e['pos_cf'] = e.groupby('id_empate')[col_aj].rank(ascending=False, method='average')
    e['cambio'] = e.pos_cf - e.pos_real          # > 0: la nota de su universidad lo había adelantado
    return e

emp = contrafactual(v)
guardar_datos(emp[['anio', 'sede', 'cod_univ', 'gestion', 'puntaje', 'id_empate', 'tam_empate', 'nota_univ', 'nota_orden', 'nota_aj',
                   'pos_real', 'pos_cf', 'cambio', 'condicion']].round(4), 'contrafactual_empates')

def resumen(e, etiqueta):
    filas = []
    for a, g in e.groupby('anio'):
        tau = [stats.kendalltau(x.pos_real, x.pos_cf)[0] for _, x in g.groupby('id_empate') if len(x) > 2]
        s = g[g.condicion == 'SELECCIONADO']
        f = dict(analisis=etiqueta, anio=a, en_empate=len(g), pct_cambia_posicion=round(100 * (g.cambio != 0).mean(), 1),
                 cambio_abs_medio=round(g.cambio.abs().mean(), 2), cambio_abs_p90=float(g.cambio.abs().quantile(.9)),
                 tau_kendall_mediana=round(float(np.nanmedian(tau)), 3),
                 seleccionados_en_empate=len(s), pct_seleccionados_cambia=round(100 * (s.cambio != 0).mean(), 1))
        for gest, x in g.groupby('gestion'):
            f[f'cambio_medio_{gest.lower()}'] = round(x.cambio.mean(), 2)
        filas.append(f)
    return filas

# sensibilidad: 2027 ajustado con los efectos estimados en 2026 (no usa los datos de 2027 para el ajuste)
v27 = v[v.anio == 2027].drop(columns=['efecto', 'nota_aj']).merge(
    ef[ef.anio == 2026][['cod_univ', 'efecto']], on='cod_univ', how='inner')
v27['nota_aj'] = v27.nota_univ - v27.efecto
log.info(f'Sensibilidad 2027: se excluyen {(v.anio == 2027).sum() - len(v27)} postulantes de universidades sin efecto en 2026 '
         f'({sorted(set(v[v.anio == 2027].cod_univ) - set(v27.cod_univ))})')
filas = resumen(emp, 'Principal: efectos del mismo año') + resumen(contrafactual(v27), 'Sensibilidad: 2027 con efectos de 2026')
guardar_tabla(pd.DataFrame(filas), 'tabla7_desempate', log)

# cambio medio por gestión con IC bootstrap por grupo de empate (para la Figura 6B)
rng = np.random.default_rng(CFG['semilla']); filas = []
for (a, gest), x in emp.groupby(['anio', 'gestion']):
    grupos = dict(tuple(x.groupby('id_empate'))); ids = list(grupos)
    bs = [pd.concat([grupos[i] for i in rng.choice(ids, len(ids))]).cambio.mean() for _ in range(CFG['analisis']['n_boot'])]
    lo, hi = np.percentile(bs, [2.5, 97.5])
    filas.append(dict(anio=a, gestion=gest, n=len(x), cambio_medio=round(x.cambio.mean(), 2), ic95_inf=round(lo, 2), ic95_sup=round(hi, 2),
                      pct_avanza=round(100 * (x.cambio < 0).mean(), 1), pct_retrocede=round(100 * (x.cambio > 0).mean(), 1)))
guardar_tabla(pd.DataFrame(filas), 'tabla7b_desempate_gestion', log)

# etapa complementaria 2026
c = v[(v.anio == 2026) & (v.apto_complementaria == 1)].copy()
orden = c.sort_values(['puntaje', 'nota_orden'], ascending=False)
corte = orden.puntaje.iloc[VAC - 1]
cupos = int(VAC - (c.puntaje > corte).sum())
t = c[c.puntaje == corte].copy()
nota_lim = t.sort_values('nota_orden', ascending=False).nota_orden.iloc[cupos - 1]
t['real'] = np.select([t.nota_orden > nota_lim, t.nota_orden < nota_lim], ['accede_por_nota', 'no_accede_por_nota'], 'sorteo')
t['pos_real'] = t.nota_orden.rank(ascending=False, method='average')
t['pos_cf'] = t.nota_aj.rank(ascending=False, method='average')
t['accede_cf'] = t.pos_cf <= cupos
guardar_datos(t[['cod_univ', 'gestion', 'nota_univ', 'nota_aj', 'real', 'pos_real', 'pos_cf', 'accede_cf']].round(4), 'complementaria_2026_corte')
r = t.real
comp = dict(aptos=len(c), vacantes=VAC, puntaje_corte=corte, empatados_en_corte=len(t), cupos_para_el_empate=cupos,
            nota_limite=nota_lim, acceden_por_nota=int((r == 'accede_por_nota').sum()), van_a_sorteo=int((r == 'sorteo').sum()),
            cupos_por_sorteo=int(cupos - (r == 'accede_por_nota').sum()), no_acceden_por_nota=int((r == 'no_accede_por_nota').sum()),
            accedian_y_quedarian_fuera=int(((r == 'accede_por_nota') & ~t.accede_cf).sum()),
            no_accedian_y_entrarian=int(((r == 'no_accede_por_nota') & t.accede_cf).sum()),
            privadas_en_empate=int((t.gestion == 'PRIVADA').sum()),
            privadas_acceden_por_nota=int(((r == 'accede_por_nota') & (t.gestion == 'PRIVADA')).sum()),
            privadas_accederian_cf=int((t.accede_cf & (t.gestion == 'PRIVADA')).sum()))
guardar_tabla(pd.DataFrame([comp]), 'tabla8_complementaria_2026', log)
cerrar_log(log)
