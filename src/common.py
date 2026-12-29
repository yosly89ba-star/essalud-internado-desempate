"""
Utilidades comunes: configuración, registro (log), lectura de datos, modelos multinivel,
bootstrap por conglomerado y estilo de figuras.
Ejecutar cualquier script con --quick hace una prueba de humo (pocas réplicas bootstrap).
"""
import sys, logging, hashlib, time, warnings
from pathlib import Path
import numpy as np
import pandas as pd
import yaml

warnings.filterwarnings('ignore')
ROOT = Path(__file__).resolve().parents[1]
QUICK = '--quick' in sys.argv


def cargar_config():
    with open(ROOT / 'config.yaml', encoding='utf-8') as f:
        cfg = yaml.safe_load(f)
    if QUICK:
        cfg['analisis']['n_boot'] = 30
        cfg['rutas']['salidas'] = cfg['rutas']['salidas'] + '_prueba'
    return cfg


CFG = cargar_config()
SALIDAS = ROOT / CFG['rutas']['salidas']
DIRS = {k: SALIDAS / k for k in ('tablas', 'figuras', 'logs', 'datos')}
for d in DIRS.values():
    d.mkdir(parents=True, exist_ok=True)


def iniciar_log(nombre):
    """Log a consola y a resultados/logs/<nombre>.log (se sobrescribe en cada corrida)."""
    log = logging.getLogger(nombre)
    log.setLevel(logging.INFO); log.handlers.clear()
    fmt = logging.Formatter('%(asctime)s | %(message)s', '%Y-%m-%d %H:%M:%S')
    for h in (logging.StreamHandler(sys.stdout), logging.FileHandler(DIRS['logs'] / f'{nombre}.log', 'w', encoding='utf-8')):
        h.setFormatter(fmt); log.addHandler(h)
    log.info(f'Inicio {nombre} | semilla {CFG["semilla"]} | bootstrap {CFG["analisis"]["n_boot"]}' + (' | MODO PRUEBA' if QUICK else ''))
    log.t0 = time.time()
    return log


def cerrar_log(log):
    log.info(f'Fin ({time.time() - log.t0:.0f} s)')


def huella(path, n=16):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()[:n]


def guardar_tabla(df, nombre, log=None, index=False):
    p = DIRS['tablas'] / f'{nombre}.csv'
    df.to_csv(p, index=index, encoding='utf-8', lineterminator='\n')
    if log: log.info(f'Tabla: {p.name}\n{df.to_string(index=index)}')
    return p


def guardar_datos(df, nombre):
    df.to_csv(DIRS['datos'] / f'{nombre}.csv', index=False, encoding='utf-8', lineterminator='\n')


# ---------------- datos ----------------
def cargar_base():
    """Base completa (todos los registros publicados) con el tipo de gestión unido por código."""
    d = pd.read_csv(ROOT / CFG['rutas']['base'], keep_default_na=False)
    at = pd.read_csv(ROOT / CFG['rutas']['atributos'])
    d = d.merge(at[['cod_univ', 'gestion']], on='cod_univ', how='left')
    if d.gestion.isna().any():
        raise ValueError('Hay universidades sin tipo de gestión en universidades_atributos.csv')
    d['privada'] = (d.gestion == 'PRIVADA').astype(int)
    # EsSalud ordenó los empates con la nota redondeada a tres decimales (en 2027 algunas universidades remiten cuatro;
    # con tres decimales el orden publicado no tiene ninguna inversión, con cuatro tiene nueve)
    d['nota_orden'] = d.nota_univ.round(3)
    return d


def cargar_validos(incluir_ceros=False):
    """Postulantes con puntaje válido y puntaje estandarizado dentro de año y sede (pz).
    incluir_ceros=True agrega los postulantes de 2026 con puntaje cero (análisis de sensibilidad)."""
    d = cargar_base()
    v = d[(d.valido == 1) | (incluir_ceros & (d.motivo_exclusion == 'puntaje_cero'))].copy()
    v['pz'] = v.groupby(['anio', 'sede']).puntaje.transform(lambda s: (s - s.mean()) / s.std())
    return v


# ---------------- modelos ----------------
def ajustar(formula, datos, reml=True):
    """Modelo lineal mixto con intercepto aleatorio por universidad.
    Se ajusta con varios optimizadores y se conserva el de mayor verosimilitud
    (algunos se detienen en una varianza de universidad igual a cero)."""
    import statsmodels.formula.api as smf
    mod = smf.mixedlm(formula, datos, groups=datos.cod_univ)
    fits = []
    for met in CFG['analisis']['optimizadores']:
        try: fits.append(mod.fit(reml=reml, method=met))
        except Exception: pass
    if not fits:
        raise RuntimeError(f'No convergió: {formula}')
    return max(fits, key=lambda r: r.llf)


def cci(res):
    vu = float(res.cov_re.iloc[0, 0])
    return vu / (vu + res.scale)


def remuestrear_universidades(g, rng):
    """Bootstrap por conglomerado: universidades con reemplazo; cada copia recibe un código nuevo."""
    us = g.cod_univ.unique(); grupos = dict(tuple(g.groupby('cod_univ')))
    return pd.concat([grupos[u].assign(cod_univ=f'{u}_{k}') for k, u in enumerate(rng.choice(us, len(us)))])


# ---------------- figuras ----------------
TINTA, TINTA2, GRIS, GRIS_CLARO, REJILLA = '#0b0b0b', '#52514e', '#a8a7a2', '#d9d8d3', '#e6e5e0'
COL_ANIO = {2026: '#2a78d6', 2027: '#eb6834'}
COL_GEST = {'PUBLICA': '#1baf7a', 'PRIVADA': '#6250d6'}
MARC_GEST = {'PUBLICA': 'o', 'PRIVADA': '^'}
EN = CFG['figuras']['idioma'] == 'en'


def dec(x, k=2):
    s = f'{x:.{k}f}'
    return (s if EN else s.replace('.', ',')).replace('-', '−')


def estilo():
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    plt.rcParams.update({
        'font.family': 'sans-serif', 'font.sans-serif': ['Arial', 'Helvetica', 'DejaVu Sans'],
        'font.size': 9, 'axes.titlesize': 9.5, 'axes.labelsize': 9, 'xtick.labelsize': 8, 'ytick.labelsize': 8,
        'axes.edgecolor': TINTA2, 'axes.labelcolor': TINTA, 'xtick.color': TINTA2, 'ytick.color': TINTA2,
        'axes.spines.top': False, 'axes.spines.right': False, 'axes.linewidth': 0.8,
        'axes.grid': True, 'grid.color': REJILLA, 'grid.linewidth': 0.6, 'axes.axisbelow': True,
        'axes.formatter.use_locale': False, 'pdf.fonttype': 42, 'savefig.bbox': 'tight',
        'savefig.pad_inches': 0.05, 'legend.frameon': False})
    if not EN:   # coma decimal en los ejes
        from matplotlib.ticker import FuncFormatter
        plt.rcParams['axes.unicode_minus'] = True
    return plt


def formato_ejes(ax, x=True, y=True, k=None):
    """Coma decimal en los ejes cuando las figuras van en español."""
    if EN: return
    from matplotlib.ticker import FuncFormatter
    def f(v, _):
        s = (f'{v:.{k}f}' if k is not None else f'{v:g}').replace('.', ',')
        return s.replace('-', '−')
    if x: ax.xaxis.set_major_formatter(FuncFormatter(f))
    if y: ax.yaxis.set_major_formatter(FuncFormatter(f))


def guardar_figura(fig, nombre, log=None):
    import matplotlib.pyplot as plt
    for ext in CFG['figuras']['formatos']:
        kw = {'dpi': CFG['figuras']['dpi']} if ext in ('png', 'tiff') else {}
        if ext == 'tiff': kw['pil_kwargs'] = {'compression': 'tiff_lzw'}
        fig.savefig(DIRS['figuras'] / f'{nombre}.{ext}', **kw)
    plt.close(fig)
    if log: log.info(f'Figura: {nombre} ({", ".join(CFG["figuras"]["formatos"])})')
