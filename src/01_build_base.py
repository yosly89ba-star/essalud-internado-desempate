"""
Construye la base analítica anónima del estudio EsSalud (Internado Médico 2026 y 2027).
Uso: python -I build_base.py <dir_txt_2027> <dir_txt_2027b> <dir_txt_2026> <dir_txt_2026b> <dir_salida>
Los DNI se usan solo en memoria para unir documentos y nunca se escriben.
"""
import re, sys, os, glob, unicodedata, hashlib
import pandas as pd

R27, R27B, R26, R26B, OUT = sys.argv[1:6]
os.makedirs(OUT, exist_ok=True)
COND = r'(SELECCIONADO|APROBADO|DESAPROBADO|AUSENTE|ANULADO)'

def sede_de(path):
    p = os.path.basename(path).lower()
    return 'LIMA' if 'lima' in p else 'ANCASH' if 'ancash' in p else 'AREQUIPA'

def norm(s):
    s = ''.join(c for c in unicodedata.normalize('NFD', str(s).upper()) if unicodedata.category(c) != 'Mn')
    return ' '.join(s.replace('.', '').replace('"', '').split())

# ---------------- 1. Resultados (con DNI en memoria) ----------------
head = re.compile(r'^\s*(\d+)\s+(\S*\d{6,}\S*)\s')
tail = re.compile(r'(UNIVERSIDAD.+?)\s{2,}(\d+(?:\.\d+)?)\s+(\d+\.\d+)\s+(\d+)\s+' + COND + r'\s*$')

def leer_resultados(files, anio):
    rows = {}
    for f in files:
        sede = sede_de(f)
        L = open(f, encoding='utf-8').read().splitlines()
        i = 0
        while i < len(L):
            h = head.match(L[i])
            if h:
                txt, j = L[i], i
                t = tail.search(txt)
                while not t and j + 1 < len(L) and j - i < 4 and not head.match(L[j + 1]):
                    j += 1; txt += '  ' + L[j]; t = tail.search(txt)
                if t:
                    u, nota, p, o, c = t.groups()
                    # quitar la sede si quedó pegada al nombre de la universidad
                    rows[(sede, h.group(2))] = dict(anio=anio, sede=sede, universidad_original=u.strip(),
                        nota_univ=float(nota), puntaje=float(p), orden=int(o), condicion=c)
                    i = j
            i += 1
    return rows

res = {}
res.update({(2026,) + k: v for k, v in leer_resultados(glob.glob(os.path.join(R26, '*resultados*.txt')), 2026).items()})
res.update({(2027,) + k: v for k, v in leer_resultados(glob.glob(os.path.join(R27, '*publicacion*.txt')), 2027).items()})
for v in res.values():
    v.update(adjudicado=0, ipress='', etapa_adjudicacion='', apto_complementaria=0)

# ---------------- 2. Adjudicaciones ----------------
ta = re.compile(r'(\d+\.\d{3})\s+(.*?)\s*(ADJUDICADO|DESISTI\S*)\b')
def leer_adjudicacion(files, anio):
    n = 0
    for f in files:
        sede = sede_de(f)
        L = open(f, encoding='utf-8').read().splitlines()
        for i, l in enumerate(L):
            h = re.match(r'^\s*(?:\d+\s+)?(\S*\d{6,}\S*)\s', l)
            if not h: continue
            txt, j = l, i
            while not ta.search(txt) and j + 1 < len(L) and j - i < 4 and not re.match(r'^\s*(?:\d+\s+)?\d{6,}\s', L[j + 1]):
                j += 1; txt += '  ' + L[j]
            t = ta.search(txt); k = (anio, sede, h.group(1))
            if t and k in res:
                r = res[k]
                if t.group(3) == 'ADJUDICADO':
                    r['adjudicado'] = 1; r['ipress'] = t.group(2).strip()
                    r['etapa_adjudicacion'] = 'regular' if r['condicion'] == 'SELECCIONADO' else 'complementaria'
                else:
                    r['etapa_adjudicacion'] = 'desistio'
                n += 1
    return n
n26 = leer_adjudicacion(glob.glob(os.path.join(R26, '*adjudicacion*.txt')), 2026)
n27 = leer_adjudicacion(glob.glob(os.path.join(R27B, '*reporte-adjudicados*.txt')), 2027)

# ---------------- 3. Listas de aptos para la etapa complementaria ----------------
def marcar_aptos(files, anio, sede_fija=None):
    n = 0
    for f in files:
        for l in open(f, encoding='utf-8'):
            m = re.match(r'^\s*(?:\d+\s+)?(?:\d{6,}\s+)?(\S*\d{6,}\S*)\s.*(APTO|APROBADO)\s*', l)
            if not m: continue
            for sede in ([sede_fija] if sede_fija else ['LIMA', 'ANCASH', 'AREQUIPA']):
                k = (anio, sede, m.group(1))
                if k in res: res[k]['apto_complementaria'] = 1; n += 1; break
    return n
a26 = marcar_aptos(glob.glob(os.path.join(R26B, '*relacion-de-postulantes-2da*.txt')), 2026)
a27 = marcar_aptos(glob.glob(os.path.join(R27B, '*anexo-01*.txt')), 2027, 'LIMA')

df = pd.DataFrame(list(res.values()))   # aquí se descartan los DNI

# ---------------- 4. Universidad armonizada y código ----------------
alias = {
    'UNIVERSIDAD CATOLICA SANTA MARIA - AREQUIPA': 'UNIVERSIDAD CATOLICA DE SANTA MARIA',
    'UNIVERSIDAD NACIONAL DANIEL ALCIDES CARRION PASCO': 'UNIVERSIDAD NACIONAL DANIEL ALCIDES CARRION',
    'UNIVERSIDAD NACIONAL DE SAN AGUSTIN - AREQUIPA': 'UNIVERSIDAD NACIONAL DE SAN AGUSTIN DE AREQUIPA',
    'UNIVERSIDAD NACIONAL DE SAN ANTONIO ABAD DEL CUSCO': 'UNIVERSIDAD NACIONAL DE SAN ANTONIO ABAD DE CUSCO',
    'UNIVERSIDAD NACIONAL DEL ALTIPLANO PUNO': 'UNIVERSIDAD NACIONAL DEL ALTIPLANO',
    'UNIVERSIDAD NACIONAL DEL CENTRO DEL PERU - HUANCAYO': 'UNIVERSIDAD NACIONAL DEL CENTRO DEL PERU',
    'UNIVERSIDAD NACIONAL HERMILIO VALDIZAN DE HUANUCO': 'UNIVERSIDAD NACIONAL HERMILIO VALDIZAN',
    'UNIVERSIDAD NACIONAL JORGE BASADRE GROTMAN - TACNA': 'UNIVERSIDAD NACIONAL JORGE BASADRE GROHMANN',
    'UNIVERSIDAD NACIONAL JOSE FAUSTINO SANCHEZ CARRION - HUACHO': 'UNIVERSIDAD NACIONAL JOSE FAUSTINO SANCHEZ CARRION',
    'UNIVERSIDAD NACIONAL DE SAN CRISTOBAL DE HUAMANGA': 'UNIVERSIDAD NACIONAL SAN CRISTOBAL DE HUAMANGA',
    'UNIVERSIDAD SAN IGNACIO DE LOYOLA SRL': 'UNIVERSIDAD SAN IGNACIO DE LOYOLA',
    'UNIVERSIDAD PERUANA LOS ANDES DE HUANCAYO': 'UNIVERSIDAD PERUANA LOS ANDES',
}
df['universidad'] = df.universidad_original.map(norm).replace(alias)
nombres = sorted(df.universidad.unique())
df['cod_univ'] = df.universidad.map({u: f'U{i+1:02d}' for i, u in enumerate(nombres)})

# ---------------- 5. Nivel del establecimiento ----------------
lev = {}
for f in glob.glob(os.path.join(R27, '*numero-de-vacantes*.txt')) + glob.glob(os.path.join(R26B, '*numero-actualizado*.txt')):
    for l in open(f, encoding='utf-8'):
        m = re.search(r'\s(HN|H IV|H III|H II|H I|HI)\s{2,}(.+?)\s{2,}\d+', l)
        if m: lev.setdefault(norm(m.group(2)), {'H I': 'HI'}.get(m.group(1), m.group(1)))
def nivel(ip):
    if not ip: return ''
    x = norm(ip)
    for k, v in lev.items():
        if k in x or x in k or (k.split()[0] == x.split()[0] and len(set(k.split()) & set(x.split())) >= 2):
            return v
    return 'SIN_DATO'
df['nivel_ipress'] = df.ipress.map(nivel)

# ---------------- 6. Validez del puntaje ----------------
df['motivo_exclusion'] = ''
df.loc[df.condicion == 'AUSENTE', 'motivo_exclusion'] = 'ausente'
df.loc[df.condicion == 'ANULADO', 'motivo_exclusion'] = 'anulado'
df.loc[(df.condicion == 'DESAPROBADO') & (df.puntaje == 0), 'motivo_exclusion'] = 'puntaje_cero'
df['valido'] = (df.motivo_exclusion == '').astype(int)

# ---------------- 7. Grupos de empate ----------------
v = df.valido == 1
df['id_empate'] = ''
df.loc[v, 'id_empate'] = df.loc[v, 'anio'].astype(str) + '_' + df.loc[v, 'sede'] + '_' + df.loc[v, 'puntaje'].map('{:.2f}'.format)
df['tam_empate'] = df.groupby('id_empate').id_empate.transform('size').where(v, 0)
df['pos_en_empate'] = df[v].groupby('id_empate').nota_univ.rank(ascending=False, method='min')
df['pos_en_empate'] = df.pos_en_empate.fillna(0).astype(int)

cols = ['anio', 'sede', 'cod_univ', 'universidad', 'nota_univ', 'puntaje', 'orden', 'condicion', 'valido',
        'motivo_exclusion', 'id_empate', 'tam_empate', 'pos_en_empate', 'apto_complementaria', 'adjudicado',
        'etapa_adjudicacion', 'ipress', 'nivel_ipress']
df = df[cols].sort_values(['anio', 'sede', 'orden']).reset_index(drop=True)
df.to_csv(os.path.join(OUT, 'base_internado_2026_2027.csv'), index=False, encoding='utf-8', lineterminator='\n')
pd.DataFrame({'cod_univ': [f'U{i+1:02d}' for i in range(len(nombres))], 'universidad': nombres}).to_csv(
    os.path.join(OUT, 'codigos_universidades.csv'), index=False, encoding='utf-8', lineterminator='\n')

print('registros', len(df), df.groupby('anio').size().to_dict())
print('adjudicaciones unidas 2026/2027:', n26, n27, '| aptos complementaria 2026/2027:', a26, a27)
print('validos', df.groupby('anio').valido.sum().to_dict(), '| sin nivel', (df.nivel_ipress == 'SIN_DATO').sum())
print('universidades', len(nombres))

# ---------------- 8. Bases por año y unión ----------------
df['nivel_ipress'] = df.nivel_ipress.replace({'HI': 'H I'})
por_anio = {}
for anio, g in df.groupby('anio'):
    g = g.reset_index(drop=True)
    g.to_csv(os.path.join(OUT, f'base_{anio}.csv'), index=False, encoding='utf-8', lineterminator='\n')
    por_anio[anio] = g
union = pd.concat([por_anio[2026], por_anio[2027]], ignore_index=True)
assert list(por_anio[2026].columns) == list(por_anio[2027].columns), 'las bases por año no tienen las mismas variables'
assert len(union) == len(por_anio[2026]) + len(por_anio[2027])
union.to_csv(os.path.join(OUT, 'base_internado_2026_2027.csv'), index=False, encoding='utf-8', lineterminator='\n')
for f in sorted(glob.glob(os.path.join(OUT, '*.csv'))):
    print(os.path.basename(f), hashlib.sha256(open(f, 'rb').read()).hexdigest()[:16])
