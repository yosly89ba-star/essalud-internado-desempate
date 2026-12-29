"""
06. Análisis de sensibilidad (Tabla S2): H1, H2 y diferencia por gestión en cuatro escenarios además del principal.
Uso: python -I src\06_robustez.py
"""
import numpy as np
import pandas as pd
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))  # para importar common.py con python -I
from common import CFG, iniciar_log, cerrar_log, cargar_validos, guardar_tabla, ajustar, cci

log = iniciar_log('06_robustez')
vr = cargar_validos()
MIN_N, PCT = CFG['analisis']['min_postulantes'], CFG['analisis']['pct_notas_enteras']
nu = vr.groupby(['anio', 'cod_univ']).cod_univ.transform('size')
entera = (vr.nota_univ * 1000).round() % 1000 == 0
u_ent = entera.groupby([vr.anio, vr.cod_univ]).transform('mean') > PCT
log.info(f'Universidades con notas enteras: {sorted(set(zip(vr[u_ent].anio, vr[u_ent].cod_univ)))}')
escenarios = {'Principal': vr,
              'Sin universidades que remiten notas enteras': vr[~u_ent],
              f'Universidades con >= {MIN_N} postulantes': vr[nu >= MIN_N],
              'Solo sede Lima': vr[vr.sede == 'LIMA'],
              '2026 con los postulantes de puntaje cero': cargar_validos(incluir_ceros=True).query('anio == 2026')}
filas = []
for nombre, x in escenarios.items():
    for a in sorted(x.anio.unique()):
        g = x[x.anio == a]; fs = 'C(sede)' if g.sede.nunique() > 1 else '1'
        m2 = ajustar(f'nota_univ ~ pz + {fs}', g); m3 = ajustar(f'nota_univ ~ pz + {fs} + privada', g)
        ci = m3.conf_int().loc['privada']
        filas.append(dict(escenario=nombre, anio=a, n=len(g), universidades=g.cod_univ.nunique(),
                          cci_nota=round(cci(ajustar(f'nota_univ ~ {fs}', g)), 3), cci_puntaje=round(cci(ajustar(f'puntaje ~ {fs}', g)), 3),
                          de_universidad_h2=round(np.sqrt(float(m2.cov_re.iloc[0, 0])), 3),
                          privada_a_igual_puntaje=round(m3.params['privada'], 3), ic95_inf=round(ci[0], 3), ic95_sup=round(ci[1], 3)))
guardar_tabla(pd.DataFrame(filas), 'tablaS2_sensibilidad', log)
cerrar_log(log)
