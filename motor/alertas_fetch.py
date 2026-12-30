"""Agrega a alertas_isp.json las alertas de medicamentos que publica el ISP en su canal oficial (RSS).
Uso: python3 alertas_fetch.py carpeta_motor
Solo agrega o reemplaza por la fuente oficial; nunca borra. Si el ISP no responde, no cambia nada y termina con error."""
import datetime, email.utils, html, json, os, re, sys, time, unicodedata
import xml.etree.ElementTree as ET
URL = 'https://www.ispch.gob.cl/alerta/feed/?paged=%d'
NUM = re.compile(r'\b(\d{1,3})\s*[/-]\s*(\d{2})\b')
def plano(s): return unicodedata.normalize('NFD', s or '').encode('ascii', 'ignore').decode().upper()
def es_medicamento(t): return bool(re.search(r'PRODUCTOS? FARMACEUTIC|FARMACOVIGILANCIA|ALERTA FARMACEUTICA|MEDICAMENTO|VACUNA', plano(t)))
def numeros(t):
    """Números de alerta (43/26). Solo los que siguen a 'N°' o 'Alerta(s)', para no confundir dosis como 10/40."""
    m = re.search(r'(?:N\s*[°ºo]\s*|ALERTAS?\s+)(\d{1,3}\s*[/-]\s*\d{2}(?:\s*Y\s*\d{1,3}\s*[/-]\s*\d{2})*)', (t or '').upper())
    return {'%d/%s' % (int(a), b) for a, b in NUM.findall(m[1])} if m else set()
def titulo(t):
    m = re.search(r'^ALERTA DE RETIRO DEL MERCADO.*?PRODUCTO FARMAC[ÉE]UTICO\s+(.+?),?\s+DE\s+((?:(?!\sDE\s).)+?)\.?$', t, re.I); n = sorted(numeros(t))
    if m and n: return 'Alerta %s: retiro del mercado de %s (%s)' % (n[0], re.sub(r'(\d) ?ml\b', r'\1 mL', m[1].lower()), m[2])
    m = re.search(r'COMERCIALIZADO COMO:?\s*(.+?)\.?$', t, re.I)
    if m: return 'Alerta: producto %s: %s' % ('falsificado o sin registro' if 'FALSIFIC' in plano(t) else 'sin registro', m[1])
    t = t.rstrip('.'); return t[0] + t[1:].lower() if t.isupper() else t
def leer(xml, vigentes):
    out = []
    for i in ET.fromstring(xml).iter('item'):
        t = re.sub(r'\s+', ' ', html.unescape(i.findtext('title') or '')).strip(); u = (i.findtext('link') or '').strip(); f = i.findtext('pubDate')
        if not t or not f or not u.startswith('https://www.ispch.gob.cl/') or not es_medicamento(t): continue
        d = re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', i.findtext('description') or ''))).strip(); r = None if re.search('FALSIFIC|SIN REGISTRO', plano(t)) else re.search(r'\b([FB]X?-\d+)', t + ' ' + d)
        out.append({'fecha': email.utils.parsedate_to_datetime(f).date().isoformat(), 'titulo': titulo(t), 'detalle': 'Publicada por el ISP', 'registro': vigentes.get(r[1], '') if r else '', 'url': u, '_n': numeros(t)})
    return out
def unir(viejas, nuevas):
    L = [dict(x) for x in viejas]
    for n in nuevas:
        nn = n.pop('_n'); m = re.search(r'^Alerta \d+/\d+: retiro del mercado de (\S{6,})', n['titulo']); prod = plano(m[1]) if m else ''
        if any(x['url'] == n['url'] or nn & numeros(x['titulo']) for x in L): continue
        # el mismo retiro tomado antes de una noticia, sin número: gana la fuente oficial. Exige el mismo producto; nunca hereda el registro
        dia = datetime.date.fromisoformat
        i = next((k for k, x in enumerate(L) if prod and 'ispch.gob.cl' not in x['url'] and not numeros(x['titulo']) and abs((dia(x['fecha']) - dia(n['fecha'])).days) <= 7 and prod in re.findall(r'[A-Z]+', plano(x['titulo']))), None)
        if i is None: L.append(n)
        else: L[i] = n
    return sorted(L, key=lambda x: x['fecha'])
def main(M):
    import requests
    from isp_fetch import _verify  # agrega el certificado intermedio que el ISP no envía; la verificación sigue activa
    with open(os.path.join(M, 'vigentes.json'), encoding='utf-8') as f: vig = {k.split('/')[0]: k for k in json.load(f)}
    s = requests.Session(); s.headers['User-Agent'] = 'Mozilla/5.0 IntelligenceHealth/1.0'; N = []
    for p in (1, 2, 3):
        for i in range(4):  # el sitio del ISP a veces no contesta a la primera
            try: r = s.get(URL % p, timeout=30, verify=_verify()); r.raise_for_status(); break
            except requests.RequestException as e:
                if i == 3: raise SystemExit('El canal de alertas del ISP no respondió: ' + type(e).__name__)
                time.sleep(10 * (i + 1))
        N += leer(r.content, vig)
    ap = os.path.join(M, 'alertas_isp.json')
    with open(ap, encoding='utf-8') as f: V = json.load(f)
    L = unir(V, N)
    with open(ap + '.tmp', 'w', encoding='utf-8') as f: json.dump(L, f, ensure_ascii=False, indent=1)
    os.replace(ap + '.tmp', ap)
    with open(os.path.join(M, 'alertas_revision.json'), 'w', encoding='utf-8') as f: json.dump({'fecha': datetime.date.today().isoformat()}, f)
    print('alertas del ISP:', len(N), 'de medicamentos en el canal;', len(V), '->', len(L))
if __name__ == '__main__': main(sys.argv[1])
