"""
08. Reúne las cifras que se citan en el manuscrito (cifras_clave.csv) y registra las huellas SHA-256
de todas las salidas (logs/huellas_salida.txt) para comprobar que una nueva corrida da lo mismo.
Uso: python -I src\08_cifras_clave.py
"""
import pandas as pd
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))  # para importar common.py con python -I
from common import DIRS, iniciar_log, cerrar_log, huella, guardar_tabla

log = iniciar_log('08_cifras_clave')
T = lambda n: pd.read_csv(DIRS['tablas'] / f'{n}.csv')
filas = []
def add(seccion, cifra, anio, valor, fuente):
    filas.append(dict(seccion=seccion, cifra=cifra, anio=anio, valor=valor, fuente=fuente))

for r in T('flujo_registros').itertuples():
    for c in ('publicados', 'ausentes', 'anulados', 'puntaje_cero', 'validos', 'universidades', 'pct_empate'):
        add('3.1', c, r.anio, getattr(r, c), 'flujo_registros')
for r in T('tabla_empates').itertuples():
    for c in ('grupos', 'tam_mediana', 'tam_max', 'empatan_tambien_en_nota', 'universidades_notas_enteras'):
        add('3.1', c, r.anio, getattr(r, c), 'tabla_empates')
for r in T('tabla2_correlaciones').itertuples():
    add('3.2', f'correlacion_{r.nivel}', r.anio, f'{r.r} [{r.ic95_inf}; {r.ic95_sup}]', 'tabla2_correlaciones')
for r in T('tabla3_h1_cci').itertuples():
    add('3.3', f'cci {r.medida}', r.anio, f'{r.cci} [{r.ic95_inf}; {r.ic95_sup}]', 'tabla3_h1_cci')
for r in T('tabla4_h2_modelo').itertuples():
    add('3.4', 'de_universidad', r.anio, r.de_universidad, 'tabla4_h2_modelo')
    add('3.4', 'cci_condicional', r.anio, r.cci_condicional, 'tabla4_h2_modelo')
    add('3.4', 'p_lr', r.anio, r.p_lr, 'tabla4_h2_modelo')
r = T('tabla5_h2_estabilidad').iloc[0]
add('3.4', 'estabilidad_r', '2026-2027', f'{r.r} [{r.ic95_inf}; {r.ic95_sup}] ({r.universidades} univ.)', 'tabla5_h2_estabilidad')
for r in T('tabla6_gestion_modelos').itertuples():
    add('3.5', r.resultado, r.anio, f'{r.dif_privada_menos_publica} [{r.ic95_inf}; {r.ic95_sup}] p={r.p}', 'tabla6_gestion_modelos')
for r in T('tabla6b_gestion_seleccion').itertuples():
    add('3.5', f'{r.gestion} % de postulantes / % seleccionados del grupo / % de los seleccionados', r.anio,
        f'{r.pct_de_postulantes} / {r.pct_seleccionados_del_grupo} / {r.pct_de_los_seleccionados}', 'tabla6b_gestion_seleccion')
for r in T('tabla7_desempate').itertuples():
    add('3.6', f'{r.analisis}: % cambia / cambio medio / % seleccionados cambia', r.anio,
        f'{r.pct_cambia_posicion} / {r.cambio_abs_medio} / {r.pct_seleccionados_cambia}', 'tabla7_desempate')
for r in T('tabla7b_desempate_gestion').itertuples():
    add('3.6', f'cambio medio {r.gestion}', r.anio, f'{r.cambio_medio} [{r.ic95_inf}; {r.ic95_sup}]', 'tabla7b_desempate_gestion')
for c, val in T('tabla8_complementaria_2026').iloc[0].items():
    add('3.6', f'complementaria: {c}', 2026, val, 'tabla8_complementaria_2026')
guardar_tabla(pd.DataFrame(filas), 'cifras_clave', log)

lineas = []
for carpeta in ('tablas', 'datos', 'figuras'):
    for p in sorted(DIRS[carpeta].glob('*')):
        if p.suffix in ('.csv', '.png'):          # pdf y tiff incluyen fecha de creación y cambian entre corridas
            lineas.append(f'{carpeta}/{p.name}\t{huella(p)}')
(DIRS['logs'] / 'huellas_salida.txt').write_text('\n'.join(lineas) + '\n', encoding='utf-8')
log.info(f'Huellas de {len(lineas)} archivos en logs/huellas_salida.txt')
cerrar_log(log)
