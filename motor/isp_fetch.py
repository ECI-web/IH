"""Descarga el Excel de productos registrados del ISP sin navegador.
Uso: python3 isp_fetch.py salida.xls [Sí|Suspendido|No]
Funciona en cualquier servidor con salida a internet hacia registrosanitario.ispch.gob.cl
(Linux, Windows o Mac). Replica los pasos del formulario: Empresa titular = %, Estado = Vigente, Exportar.
"""
import re, sys, time, requests
def _verify():
    """El servidor del ISP no envía su certificado intermedio; lo agregamos a la cadena de confianza (sin desactivar la verificación)."""
    import os, tempfile, certifi
    base = os.environ.get('REQUESTS_CA_BUNDLE') or os.environ.get('SSL_CERT_FILE') or certifi.where()
    inter = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'isp_intermedio.crt')
    out = os.path.join(tempfile.gettempdir(), 'ih_ca_bundle.pem')
    with open(out, 'w') as f:
        f.write(open(base).read() + '\n' + open(inter).read())
    return out

URL = 'https://registrosanitario.ispch.gob.cl/'
P = 'ctl00$ContentPlaceHolder1$'
def hidden(html):
    return dict(re.findall(r'<input type="hidden" name="([^"]+)" id="[^"]*" value="([^"]*)"', html))
def main(out, estado='Sí'):
    s = requests.Session(); s.headers['User-Agent'] = 'Mozilla/5.0 IntelligenceHealth/1.0'; import functools; s.request = functools.partial(s.request, verify=_verify())
    h = hidden(s.get(URL, timeout=60).text)
    base = {P+'ddlEstado': estado, P+'chkTipoBusqueda$2': 'on'}
    h = hidden(s.post(URL, data={**h, '__EVENTTARGET': P+'chkTipoBusqueda$2', '__EVENTARGUMENT': '', **base}, timeout=60).text)
    r = s.post(URL, data={**h, '__EVENTTARGET': '', '__EVENTARGUMENT': '', **base, P+'txtEmpresa': '%', P+'btnBuscar': 'Buscar'}, timeout=300)
    txt = r.content.decode('cp1252', 'replace'); h = hidden(txt)
    m = re.search(r'Registros Encontrados\s*:\s*([\d\.]+)', txt)
    x = s.post(URL, data={**h, '__EVENTTARGET': '', '__EVENTARGUMENT': '', **base, P+'txtEmpresa': '%', P+'ImgBntExcel.x': '5', P+'ImgBntExcel.y': '5'}, timeout=600)
    if 'excel' not in x.headers.get('content-type', '') or len(x.content) < 10_000:
        raise SystemExit('El ISP no entregó el Excel (respuesta %s, %d bytes)' % (x.headers.get('content-type'), len(x.content)))
    open(out, 'wb').write(x.content)
    print('ok', m.group(1) if m else '?', 'registros;', len(x.content), 'bytes')
if __name__ == '__main__':
    for i in range(3):
        try: main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else 'Sí'); break
        except requests.RequestException as e:
            print('reintento', i+1, e); time.sleep(30)
    else: raise SystemExit(1)
