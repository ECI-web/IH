"""Corrida diaria completa en la nube. Uso: python3 cloud_daily.py carpeta_motor carpeta_salida
Deja en carpeta_salida: base.json y base_demo.json (los dos SIN IQVIA), base_privada.json (con IQVIA: NO publicar), resumen.json.
El enlace principal es público, por eso base.json va sin IQVIA. Solo si Antonia confirma que ese enlace ya es privado se crea
motor/enlace_privado.json con {"privado": true} y base.json vuelve a llevar IQVIA."""
import os, sys, json, subprocess, datetime
from zoneinfo import ZoneInfo
M, OUT = sys.argv[1], sys.argv[2]; os.makedirs(OUT, exist_ok=True)
hoy = datetime.datetime.now(ZoneInfo('America/Santiago')).date().isoformat()
py = sys.executable
xls = os.path.join(OUT, f'Productos_ISP_{hoy}.xls'); sus = os.path.join(OUT, f'Suspendidos_ISP_{hoy}.xls')
if not os.environ.get('IH_SKIP_FETCH'):  # IH_SKIP_FETCH=1 reprocesa las descargas de hoy sin volver a pedirlas al ISP
    subprocess.run([py, os.path.join(M, 'isp_fetch.py'), xls], check=True)
    subprocess.run([py, os.path.join(M, 'isp_fetch.py'), sus, 'Suspendido'])
    subprocess.run([py, os.path.join(M, 'fichas_fetch.py'), M, '300', '2'])
prev = json.load(open(os.path.join(M, 'ultimo_resumen.json'))) if os.path.exists(os.path.join(M, 'ultimo_resumen.json')) else {}
base = os.path.join(OUT, 'base.json')
r = subprocess.run([py, os.path.join(M, 'update.py'), xls, hoy, M, base] + ([sus] if os.path.exists(sus) else []), check=True, capture_output=True, text=True)
res = json.loads(r.stdout.strip().splitlines()[-1])
d = json.load(open(base))
if prev.get('medicamentos') and len(d['rows']) < 0.9 * prev['medicamentos']:
    print(json.dumps({'error': 'caída >10% en medicamentos; no publicar', 'antes': prev['medicamentos'], 'ahora': len(d['rows'])})); sys.exit(2)
nuevos = [r for r in d['rows'] if r[0] in set(d.get('nuevos_hoy', []))]
camb_hoy = [c for c in d.get('cambios', []) if c.get('fecha') == hoy]
res.update({'fecha': hoy, 'medicamentos': len(d['rows']), 'suspendidos': len(d.get('susp', [])), 'cambios_hoy': camb_hoy,
            'nuevos': [[r[0], r[1], d['empresas'][r[3]], r[5]] for r in nuevos][:200],
            'bajas_hoy': [[k, v.get('empresa'), v.get('nombre')] for k, v in d.get('bajas', {}).items() if isinstance(v, dict) and v.get('fecha') == hoy]})
_pf = os.path.join(M, 'enlace_privado.json')
privado = os.path.exists(_pf) and json.load(open(_pf)).get('privado') is True
os.replace(base, os.path.join(OUT, 'base_privada.json'))
if privado: json.dump(d, open(base, 'w'), ensure_ascii=False, separators=(',', ':'))
for k in ('corps', 'empCorp', 'corpFuente'): d.pop(k, None)
if not privado: json.dump(d, open(base, 'w'), ensure_ascii=False, separators=(',', ':'))
print('base.json ' + ('con IQVIA (enlace privado)' if privado else 'SIN IQVIA (enlace público)') + '. base_privada.json trae corps/empCorp para el informe de stand by: no publicarla en ningún enlace.')
json.dump(d, open(os.path.join(OUT, 'base_demo.json'), 'w'), ensure_ascii=False, separators=(',', ':'))
json.dump(res, open(os.path.join(M, 'ultimo_resumen.json'), 'w'), ensure_ascii=False)
json.dump(res, open(os.path.join(OUT, 'resumen.json'), 'w'), ensure_ascii=False)
print(json.dumps({k: (v if not isinstance(v, list) else len(v)) for k, v in res.items()}, ensure_ascii=False))
