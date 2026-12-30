"""Actualización incremental diaria de Intelligence Health.
Uso: python3 update.py Productos.xls AAAA-MM-DD carpeta_pkg salida_base.json [Suspendidos.xls|json]
- Lee el Excel del ISP (todas las empresas, vigentes), filtra medicamentos (F, FX, B, BX).
- Conserva la fecha en que cada registro se vio por primera vez (historial.json): nada de ayer se pierde.
- Registra los que dejaron de estar vigentes en bajas.json con su fecha.
"""
import sys, os, re, json, subprocess, pandas as pd
cambios_hoy = []
import math
def limpio(o):
    # NaN/Infinity de pandas no es JSON válido y deja la plataforma en blanco: se guarda como vacío
    if isinstance(o, float) and (math.isnan(o) or math.isinf(o)): return None
    if isinstance(o, dict): return {k: limpio(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)): return [limpio(v) for v in o]
    return o
xls, today, pkg, out = sys.argv[1:5]
sys.path.insert(0, pkg)
from classify import classify2
from build_data import build, pa_clean
tmp = os.path.join(pkg, '_all.pkl')
subprocess.run([sys.executable, os.path.join(pkg, 'parse.py'), xls, tmp], check=True, stdout=subprocess.DEVNULL)
df = pd.read_pickle(tmp)
total = len(df)
m = df[df.registro.str.match(r'^(F|FX|B|BX)-')].copy()
# registros de prueba del propio ISP (p. ej. B-9999999/26 'PRODUCTO FARMA DE PRUEBA PARA GICONA', empresa 'MNO'): nunca entran
def es_prueba(reg, nombre='', empresa=''):
    return bool(re.match(r'^[A-Z]+-\d{6,}', str(reg))) or 'DE PRUEBA' in str(nombre).upper() or str(empresa).strip().upper() == 'MNO'
m = m[[not es_prueba(a, b, c) for a, b, c in zip(m.registro, m.nombre, m.empresa)]].copy()
# una misma empresa aparece con distinta forma jurídica o puntuación (CRISTALIA CHILE S.p.A. / SpA, ITF - LABOMED LTDA. / S.A.):
# se unifica con el nombre más usado, para no partir su portafolio ni crear competidores falsos
import unicodedata
from collections import Counter
_LEG = {'SA', 'SPA', 'LTDA', 'LIMITADA', 'EIRL', 'LTD', 'SRL', 'S', 'A', 'P'}
def emp_key(n):
    n = unicodedata.normalize('NFD', str(n or '')).encode('ascii', 'ignore').decode().upper().replace('.', '')
    return ' '.join(x for x in re.sub(r'[^A-Z0-9& ]', ' ', n).split() if x not in _LEG)
_cnt = Counter(m.empresa)
CANON = {}
for e, c in sorted(_cnt.items(), key=lambda x: -x[1]):
    CANON.setdefault(emp_key(e), e)
canon = lambda e: CANON.get(emp_key(e), e) if e else e
m['empresa'] = m.empresa.map(canon)
r = [classify2(a, b) for a, b in zip(m.pa, m.nombre)]
m['atc'] = [x[0] for x in r]; m['metodo'] = [x[1] for x in r]
# revisión manual (motor/atc_revision.json): solo completa lo que quedó sin código
_rp = os.path.join(pkg, 'atc_revision.json')
if os.path.exists(_rp):
    _rev = json.load(open(_rp)); _rr = _rev.get('registros', {}); _rpa = _rev.get('principios', {})
    def _fix(reg, pa, atc, met):
        if isinstance(atc, str) and atc and atc != '?': return atc, pa, met
        b = str(reg).split('/')[0]
        if b in _rr: return _rr[b][0], (pa if isinstance(pa, str) and pa.strip() else _rr[b][1]), 'revisión manual'
        k = pa_clean(pa).lower() if isinstance(pa, str) and pa.strip() else ''
        if k in _rpa: return _rpa[k], pa, 'revisión manual'
        return atc, pa, met
    _f = [_fix(a, b, c, d) for a, b, c, d in zip(m.registro, m.pa, m.atc, m.metodo)]
    m['atc'] = [x[0] for x in _f]; m['pa'] = [x[1] for x in _f]; m['metodo'] = [x[2] for x in _f]
hp = os.path.join(pkg, 'historial.json'); bp = os.path.join(pkg, 'bajas.json')
hist = json.load(open(hp)) if os.path.exists(hp) else {}
bajas = json.load(open(bp)) if os.path.exists(bp) else {}
vp = os.path.join(pkg, 'vigentes.json')
prev = json.load(open(vp)) if os.path.exists(vp) else list(hist)
prev_det = prev if isinstance(prev, dict) else {r: None for r in prev}
prev_det = {k: v for k, v in prev_det.items() if not es_prueba(k, *(([v[3], v[0]]) if v else []))}
bajas = {k: v for k, v in bajas.items() if not es_prueba(k, *((([v.get('nombre'), v.get('empresa')]) if isinstance(v, dict) else [])))}
hist = {k: v for k, v in hist.items() if not es_prueba(k)}
prev_vig = set(prev_det)
now = set(m.registro)
# renovaciones: el ISP cambia el sufijo /AA al renovar (F-9943/21 -> F-9943/26). Es el mismo producto: ni baja ni registro nuevo.
base = lambda k: str(k).split('/')[0]
now_b = {base(k): k for k in now}
renov = [(reg, now_b[base(reg)]) for reg in prev_vig - now if base(reg) in now_b]
for old, new in renov:
    cambios_hoy.append({'tipo': 'renov', 'registro': new, 'fecha': today, 'antes': old, 'despues': new, 'nombre': (prev_det.get(old) or [None] * 4)[3] or ''})
# corrige el historial: la fecha en que se vio por primera vez es la del número base, no la del sufijo
first_b = {}
for k, v in hist.items():
    b = base(k)
    if b not in first_b or v < first_b[b]: first_b[b] = v
for k in now:
    if base(k) in first_b and (k not in hist or first_b[base(k)] < hist[k]): hist[k] = first_b[base(k)]
# limpia bajas antiguas que en realidad eran renovaciones
bajas = {k: v for k, v in bajas.items() if base(k) not in now_b}
renov_old = {o for o, _ in renov}
for reg in prev_vig - now - renov_old:
    det = prev_det.get(reg) or [None, None, None, None]
    if not isinstance(bajas.get(reg), dict):
        bajas[reg] = {'fecha': today, 'empresa': det[0], 'pa': det[1], 'atc': det[2], 'nombre': det[3]}
nuevos = sorted(now - set(hist))
data, hist = build(m, today, hist)
data['total_isp'] = total
data['metodo'] = m.metodo.value_counts().to_dict()
data['nuevos_hoy'] = nuevos
data['bajas'] = bajas
data['seguimiento_desde'] = min(hist.values()) if hist else today
# corporaciones (listado IQVIA): mapa empresa titular -> corporación
from corpmap import build as cbuild
cp = os.path.join(pkg, 'corporaciones.json')
if os.path.exists(cp):
    crow = json.load(open(cp)); man = json.load(open(os.path.join(pkg, 'corp_manual.json')))
    corps, cmap = cbuild(crow, data['empresas'], man)
    names = [c['corp'] for c in corps]
    data['corps'] = [[c['corp'], ', '.join(c['labs']), c['rank'], c['ventas'], c['share'], c['tipo']] for c in corps]
    data['empCorp'] = [names.index(cmap[e]) if e in cmap else -1 for e in data['empresas']]
    data['corpFuente'] = 'IQVIA Close Up, Audit Chile 2026.06 (ventas MAT jun-26, MM CLP)'
json.dump(limpio(data), open(out, 'w'), ensure_ascii=False, separators=(',', ':'), allow_nan=False)
json.dump(hist, open(hp, 'w')); json.dump(limpio(bajas), open(bp, 'w'), allow_nan=False); from build_data import pa_clean
json.dump({x.registro: [x.empresa, pa_clean(x.pa) if isinstance(x.pa, str) and x.pa else '', x.atc if isinstance(x.atc, str) and x.atc else '?', x.nombre] for x in m.itertuples()}, open(vp, 'w'), ensure_ascii=False, allow_nan=False)
m.drop(columns=['metodo']).to_csv(os.path.join(pkg, f'base_maestra_{today}.csv'), index=False, sep=';', encoding='utf-8-sig')
# ---- suspendidos (estado 'Vigente con suspensión voluntaria de distribución') ----
sp = sys.argv[5] if len(sys.argv) > 5 else ''
susp_rows = []
if sp and os.path.exists(sp):
    if sp.endswith('.json'):
        susp_rows = json.load(open(sp))
    else:
        subprocess.run([sys.executable, os.path.join(pkg, 'parse.py'), sp, tmp], check=True, stdout=subprocess.DEVNULL)
        susp_rows = pd.read_pickle(tmp).values.tolist()
    susp_rows = [r for r in susp_rows if re.match(r'^(F|FX|B|BX)-', r[0]) and not es_prueba(r[0], r[1], r[3])]
    from build_data import pa_clean, fecha as nfecha
    data['susp'] = [[r[0], r[1], nfecha(r[2]), canon(r[3]), pa_clean(r[4]) if r[4] else '', classify2(r[4], r[1])[0] or '?'] for r in susp_rows]
    spp = os.path.join(pkg, 'suspendidos.json')
    prev_s = set(json.load(open(spp))) if os.path.exists(spp) else None
    now_s = set(r[0] for r in susp_rows)
    if prev_s is not None:
        for r in data['susp']:
            if r[0] not in prev_s: cambios_hoy.append({'tipo': 'susp', 'registro': r[0], 'fecha': today, 'antes': '', 'despues': 'Suspensión voluntaria de distribución · ' + r[3], 'nombre': r[1]})
    json.dump(sorted(now_s), open(spp, 'w'))
    # una baja que pasó a suspendido no es pérdida de vigencia
    for reg in list(bajas):
        if reg in now_s and isinstance(bajas[reg], dict) and bajas[reg].get('fecha') == today: del bajas[reg]
# ---- fichas de producto (fabricante, país, bioequivalencia, próxima renovación) ----
from fichas import resumen, cambios as fcambios
fp = os.path.join(pkg, 'fichas.json')
raw = json.load(open(fp)) if os.path.exists(fp) else {}
S = {k: resumen(v) for k, v in raw.items() if v}
S = {k: v for k, v in S.items() if v and (v['estado'] or v['prox'] or v['fab'])}
snap_p = os.path.join(pkg, 'fichas_snapshot.json')
prev_snap = json.load(open(snap_p)) if os.path.exists(snap_p) else {}
emp_now = {x.registro: x.empresa for x in m.itertuples()}
emp_prev = {k: v[0] for k, v in prev_det.items() if v}
cambios_hoy += [c for c in fcambios(prev_snap, S, emp_now, emp_prev, today) if not (c.get('tipo') == 'tit' and emp_key(c.get('antes')) == emp_key(c.get('despues')))]
fabs, paises = [], []
def ix(lst, v):
    if not v: return -1
    if v not in lst: lst.append(v)
    return lst.index(v)
for row in data['rows']:
    v = S.get(row[0])
    row += [v['prox'], v['eqc'], ix(fabs, v['fab']), ix(paises, v['pais'])] if v else ['', 0, -1, -1]
data['fabs'], data['paises'] = fabs, paises
data['fichas_cobertura'] = sum(1 for r in data['rows'] if r[10] or r[12] >= 0)
json.dump(S, open(snap_p, 'w'), ensure_ascii=False)
# ---- cambios acumulados ----
cp_ = os.path.join(pkg, 'cambios.json')
camb = json.load(open(cp_)) if os.path.exists(cp_) else []
camb += cambios_hoy
camb = limpio(camb); json.dump(camb, open(cp_, 'w'), ensure_ascii=False, allow_nan=False)
data['cambios'] = camb[-3000:]
# ---- serie diaria real (vigentes y suspendidos por día de descarga): la evolución verdadera desde el inicio del seguimiento ----
sp_ = os.path.join(pkg, 'serie.json')
serie = json.load(open(sp_)) if os.path.exists(sp_) else []
serie = [x for x in serie if x[0] != today] + [[today, len(m), len(data.get('susp', [])) or None, len(nuevos), len(prev_vig - now - renov_old)]]
serie.sort(key=lambda x: x[0]); json.dump(serie, open(sp_, 'w'))
data['serie'] = serie
ap = os.path.join(pkg, 'alertas_isp.json')
data['alertas_isp'] = json.load(open(ap)) if os.path.exists(ap) else []
data['bajas'] = bajas
json.dump(limpio(bajas), open(bp, 'w'), allow_nan=False)
json.dump(limpio(data), open(out, 'w'), ensure_ascii=False, separators=(',', ':'), allow_nan=False)
print(json.dumps({'total_isp': total, 'medicamentos': len(m), 'nuevos_hoy': len(nuevos), 'bajas_hoy': len(prev_vig - now - renov_old), 'renovaciones': len(renov)}))
