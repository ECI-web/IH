"""Procesa las fichas de producto del ISP (Ficha.aspx?RegistroISP=...) y detecta cambios.
fichas_raw: {registro: [equivalencia, estado, f_inscribase, f_ult_renov, f_prox_renov, regimen, via, condicion, [[funcion, razon_social, pais],...]]}
"""
import re
def fix(s):
    if not isinstance(s, str): return s
    if 'Ã' in s or 'Â' in s:
        try: return s.encode('cp1252').decode('utf-8')
        except Exception: return s
    return s
def iso(d):
    m = re.match(r'(\d{2})/(\d{2})/(\d{4})', d or '')
    return f'{m.group(3)}-{m.group(2)}-{m.group(1) if m.group(1)!="00" else "01"}' if m else ''
def resumen(v):
    """-> dict con campos útiles"""
    if not v: return None
    eq, est, fi, fu, fp, reg, via, cond, fe = v
    fe = [[fix(a), fix(b), fix(c)] for a, b, c in fe]
    term = [x for x in fe if re.search(r'FABRICACI.N.*(TERMINADO|NACIONAL)|PRODUCTO TERMINADO', x[0], re.I)] or [x for x in fe if re.search('FABRIC', x[0], re.I) and 'PRINCIPIO' not in x[0].upper()]
    pa = [x for x in fe if 'PRINCIPIO' in x[0].upper()]
    eqf = fix(eq or '')
    code = 2 if re.search('biosimil', eqf, re.I) else (1 if eqf.strip() else 0)
    return {'eq': eqf, 'eqc': code, 'estado': fix(est), 'prox': iso(fp), 'ult': iso(fu), 'regimen': fix(reg), 'via': fix(via), 'cond': fix(cond),
            'fab': term[0][1] if term else '', 'pais': term[0][2] if term else '', 'pais_pa': pa[0][2] if pa else ''}
def cambios(prev, now, empresa_now, empresa_prev, today):
    """Compara snapshots {reg: resumen+titular} y devuelve eventos."""
    out = []
    for reg, n in now.items():
        p = prev.get(reg)
        if not p or not n: continue
        if empresa_prev.get(reg) and empresa_now.get(reg) and empresa_prev[reg] != empresa_now[reg]:
            out.append({'tipo': 'tit', 'registro': reg, 'fecha': today, 'antes': empresa_prev[reg], 'despues': empresa_now[reg]})
        if p.get('fab') and n.get('fab') and p['fab'] != n['fab']:
            out.append({'tipo': 'fab', 'registro': reg, 'fecha': today, 'antes': p['fab'], 'despues': n['fab']})
        if p.get('pais') and n.get('pais') and p['pais'] != n['pais']:
            out.append({'tipo': 'pais', 'registro': reg, 'fecha': today, 'antes': p['pais'], 'despues': n['pais']})
        if not p.get('eqc') and n.get('eqc'):
            out.append({'tipo': 'bioeq' if n['eqc'] == 1 else 'biosim', 'registro': reg, 'fecha': today, 'antes': '', 'despues': n['eq']})
    return out
