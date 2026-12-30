"""Descarga fichas de producto del ISP a ritmo lento (respetuoso con el servidor público).
Uso: python3 fichas_fetch.py carpeta_motor [max_fichas=600] [pausa_seg=2]
Prioriza registros nuevos (sin ficha) y luego los revisados hace más tiempo. Guarda en motor/fichas.json.
"""
import sys, os, re, json, time, html, requests
def _verify():
    """El servidor del ISP no envía su certificado intermedio; lo agregamos a la cadena de confianza (sin desactivar la verificación)."""
    import os, tempfile, certifi
    base = os.environ.get('REQUESTS_CA_BUNDLE') or os.environ.get('SSL_CERT_FILE') or certifi.where()
    inter = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'isp_intermedio.crt')
    out = os.path.join(tempfile.gettempdir(), 'ih_ca_bundle.pem')
    with open(out, 'w') as f:
        f.write(open(base).read() + '\n' + open(inter).read())
    return out

M = sys.argv[1]; MAX = int(sys.argv[2]) if len(sys.argv) > 2 else 600; PAUSA = float(sys.argv[3]) if len(sys.argv) > 3 else 2
URL = 'https://registrosanitario.ispch.gob.cl/Ficha.aspx?RegistroISP='
fp = os.path.join(M, 'fichas.json'); tp = os.path.join(M, 'fichas_revisadas.json')
fichas = json.load(open(fp)) if os.path.exists(fp) else {}
revis = json.load(open(tp)) if os.path.exists(tp) else {}
vig = json.load(open(os.path.join(M, 'vigentes.json')))
regs = list(vig) + (json.load(open(os.path.join(M, 'suspendidos.json'))) if os.path.exists(os.path.join(M, 'suspendidos.json')) else [])
regs.sort(key=lambda r: (r in fichas, revis.get(r, '')))
def g(t, i):
    m = re.search(r'id="ctl00_ContentPlaceHolder1_' + i + r'"[^>]*>(.*?)</span>', t, re.S)
    return html.unescape(re.sub(r'<[^>]+>|\s+', ' ', m.group(1))).strip() if m else ''
def ficha(t):
    fe = []
    for b in re.findall(r'id="(ctl00_ContentPlaceHolder1_gvFuncionEmpresas_ctl\d+_)lblfnEmpresa"', t):
        q = lambda s: g(t, b.replace('ctl00_ContentPlaceHolder1_', '') + s)
        fe.append([q('lblfnEmpresa'), q('lblRazonSocial'), q('lblpais')])
    return [g(t, 'lblEquivalencia'), g(t, 'lblEstado'), g(t, 'lblFchInscribase'), g(t, 'lblFchResolucion'), g(t, 'lblProxRenovacion'), g(t, 'lblRegimen'), g(t, 'lblViaAdministracion'), g(t, 'lblCondicionVenta'), [x for x in fe if re.search('FABRIC|PROCEDENTE|ACONDICION', x[0], re.I)]]
s = requests.Session(); s.headers['User-Agent'] = 'Mozilla/5.0 IntelligenceHealth/1.0'; import functools; s.request = functools.partial(s.request, verify=_verify())
hoy = time.strftime('%Y-%m-%d'); n = err = 0
for r in regs[:MAX]:
    try:
        t = s.get(URL + requests.utils.quote(r, safe=''), timeout=40).text
        v = ficha(t)
        if v[1] or v[4]: fichas[r] = v
        revis[r] = hoy; n += 1
    except requests.RequestException:
        err += 1
        if err >= 5: break
        time.sleep(30)
    time.sleep(PAUSA)
json.dump(fichas, open(fp, 'w'), ensure_ascii=False); json.dump(revis, open(tp, 'w'))
print(json.dumps({'revisadas': n, 'con_datos': len(fichas), 'errores': err}))
