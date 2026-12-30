"""Revisión rápida (cada hora): baja solo la lista de suspendidos (≈2 MB) y la compara con la última conocida.
Uso: python3 cloud_check.py carpeta_motor -> imprime JSON con nuevas suspensiones (no modifica el estado diario)."""
import os, sys, json, subprocess, tempfile, pandas as pd
M = sys.argv[1]; py = sys.executable; t = tempfile.mkdtemp()
x = os.path.join(t, 's.xls')
subprocess.run([py, os.path.join(M, 'isp_fetch.py'), x, 'Suspendido'], check=True, stdout=subprocess.DEVNULL)
subprocess.run([py, os.path.join(M, 'parse.py'), x, os.path.join(t, 's.pkl')], check=True, stdout=subprocess.DEVNULL)
df = pd.read_pickle(os.path.join(t, 's.pkl')); df = df[df.registro.str.match(r'^(F|FX|B|BX)-')]
prev = set(json.load(open(os.path.join(M, 'suspendidos.json'))))
new = df[~df.registro.isin(prev)]
print(json.dumps({'suspendidos_hoy': len(df), 'nuevas_suspensiones': new[['registro', 'nombre', 'empresa', 'pa']].values.tolist()}, ensure_ascii=False))
