"""
00. Verifica el entorno: versiones de Python y librerías, archivos de entrada, columnas y huellas SHA-256.
Uso: python -I src\00_check_env.py
"""
import sys, platform, importlib
import pandas as pd
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))  # para importar common.py con python -I
from common import ROOT, CFG, iniciar_log, cerrar_log, huella, DIRS

log = iniciar_log('00_check_env')
log.info(f'Python {sys.version.split()[0]} | {platform.platform()}')
for lib in ['numpy', 'pandas', 'scipy', 'statsmodels', 'matplotlib', 'yaml']:
    m = importlib.import_module(lib)
    log.info(f'  {lib:12s} {m.__version__}')

ok = True
lineas = []
for rel, esperada in CFG['huellas_entrada'].items():
    p = ROOT / rel
    if not p.exists():
        log.info(f'FALTA  {rel}'); ok = False; continue
    h = huella(p)
    estado = 'OK' if h == esperada else 'DISTINTA'
    if h != esperada: ok = False
    log.info(f'{estado:8s} {rel}  {h}  (esperada {esperada})')
    lineas.append(f'{rel}\t{h}')
(DIRS['logs'] / 'huellas_entrada.txt').write_text('\n'.join(lineas) + '\n', encoding='utf-8')

d = pd.read_csv(ROOT / CFG['rutas']['base'], keep_default_na=False)
necesarias = {'anio', 'sede', 'cod_univ', 'nota_univ', 'puntaje', 'orden', 'condicion', 'valido', 'motivo_exclusion',
              'id_empate', 'tam_empate', 'pos_en_empate', 'apto_complementaria', 'adjudicado', 'etapa_adjudicacion'}
falta = necesarias - set(d.columns)
if falta:
    log.info(f'Columnas faltantes: {falta}'); ok = False
log.info(f'Registros: {len(d)} | por año: {d.groupby("anio").size().to_dict()}')
if not ok:
    log.info('ATENCIÓN: hay diferencias con las entradas del artículo. Revise antes de continuar.')
    cerrar_log(log); sys.exit(1)
log.info('Entorno y entradas verificados.')
cerrar_log(log)
