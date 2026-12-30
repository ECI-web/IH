import pandas as pd, re, unicodedata, json
def strip(s): return ''.join(c for c in unicodedata.normalize('NFD',s) if unicodedata.category(c)!='Mn')
import os
HERE=os.path.dirname(os.path.abspath(__file__))
atc=pd.read_csv(os.path.join(HERE,'atc.csv'))
atc5=atc[atc.atc_code.str.len()==7].copy()
atc5['n']=atc5.atc_name.str.lower().str.strip()
name2codes={}
for c,n in zip(atc5.atc_code,atc5.n): name2codes.setdefault(n,[]).append(c)
SALTS=r'\b(CLORHIDRATO|DICLORHIDRATO|HIDROCLORURO|BROMHIDRATO|SODICO|SODICA|SODIO SAL|SAL SODICA|POTASICO|POTASICA|CALCICO|CALCICA|MAGNESICO|MAGNESIO TRIHIDRATO|TRIHIDRATO|DIHIDRATO|MONOHIDRATO|MONOHIDRATADO|MONOHIDRATADA|HEMIHIDRATO|HEXAHIDRATO|PENTAHIDRATO|SESQUIHIDRATO|ANHIDRO|ANHIDRA|MALEATO|DIMALEATO|BESILATO|MESILATO|FUMARATO|SUCCINATO|TARTRATO|HEMITARTRATO|BITARTRATO|CITRATO|ACETATO|FOSFATO|DISODICO|SULFATO|BISULFATO|MICRONIZADA|MICRONIZADO|COMPACTADA|PROPANODIOL|OLAMINA|MALATO|OXALATO|BENZOATO|TROMETAMOL|DE CALCIO|CILEXETILO|MEDOXOMILO|ETEXILATO|DIPROPIONATO|PROPIONATO|FUROATO|XINAFOATO|ACETONIDO|ETABONATO|DECANOATO|UNDECANOATO|PALMITATO|PEGOL|SOLUCION.*|LIOFILIZADO.*|PELLETS.*|FORMA I|SINTETICA|DC 90 CPC|DE ZINC)\b'
TR=[ # spanish->english suffix / word rules
 (r'^ACIDO (\w+)ICO$', lambda m: m.group(1)+'ic acid'),
 (r'^ACIDO (\w+)$', lambda m: m.group(1)+' acid'),
]
MANUAL={}
try: MANUAL=json.load(open(os.path.join(HERE,'manual.json')))
except: pass
def norm(c):
    c=strip(c.upper())
    c=re.sub(r'\(.*?\)','',c); c=re.sub(r'- ?\(NUEVO\)','',c)
    c=re.sub(SALTS,'',c); c=re.sub(r'[^A-Z0-9 \-]',' ',c)
    return re.sub(r'\s+',' ',c).strip()
SUF=[('INA$','ine'),('ONA$','one'),('ANO$','ane'),('OLO$','ol'),('ILO$','il'),('ATO$','ate'),('IDA$','ide'),('ICO$','ic'),('ENO$','ene'),('INO$','ine'),('ONO$','one'),('AMO$','am'),('ANA$','ane'),('ATAN$','atan'),('ASA$','ase'),('O$',''),('A$','')]
def cands(n):
    out=[n.lower()]
    m=re.match(r'^ACIDO (\w+?)(ICO)?$',n)
    if m: out+= [m.group(1).lower()+'ic acid', m.group(1).lower()+' acid']
    w=n
    for a,b in SUF:
        if re.search(a,w): out.append(re.sub(a,b,w).lower()); break
    # common replacements
    t=n.lower().replace('ph','f')
    rep=[('qu','qu'),('cefal','cefal'),('k','c')]
    out.append(n.lower().replace('k','c'))
    # word-swap e.g. "SODIO CLORURO" -> "sodium chloride"
    return out
def lookup(n):
    if n in MANUAL: return MANUAL[n]
    for c in cands(n):
        if c in name2codes: return name2codes[c][0]
    # first word only
    fw=n.split(' ')[0] if n else ''
    for c in cands(fw):
        if c in name2codes: return name2codes[c][0]
    return None
def comps(pa):
    return [x for x in re.split(r'//|;|/ ',pa or '') if x.strip()]

def skel(s):
    s=strip(s.lower())
    for a,b in [('ph','f'),('th','t'),('ch','c'),('rh','r'),('y','i'),('k','c'),('z','s'),('qu','c'),('h',''),('x','cs'),('ae','e')]:
        s=s.replace(a,b)
    s=re.sub(r'(.)\1',r'\1',s)
    s=re.sub(r'[^a-z0-9 ]','',s)
    def st(w):
        w=re.sub(r'[aeiou]+$','',w); w=re.sub(r'(id|um|at|in|on|ic|ol)$','',w); return w
    s=' '.join(st(w) for w in s.split())
    return s.strip()
SK={}
for c,n in zip(atc5.atc_code,atc5.n):
    SK.setdefault(skel(n),c)
WORD={'SODIO':'sodium','POTASIO':'potassium','CALCIO':'calcium','MAGNESIO':'magnesium','CLORURO':'chloride','CARBONATO':'carbonate','BICARBONATO':'bicarbonate','HIERRO':'iron','ZINC':'zinc','SULFATO':'sulfate','OXIDO':'oxide','HIDROXIDO':'hydroxide','GLUCONATO':'gluconate','BROMURO':'bromide','FLUORURO':'fluoride','ACIDO':'acid','DE':''}
def lookup2(n):
    r=lookup(n)
    if r: return r
    if not n: return None
    k=skel(n)
    if k in SK: return SK[k]
    # acid
    m=re.match(r'^ACIDO (\w+)$',n)
    if m:
        k2=skel(m.group(1).lower().replace('ico','ic')+' acid')
        for kk,c in SK.items():
            if kk==k2 or kk.replace(' acid','')==skel(m.group(1)): return c
    # salt-first: "BROMURO DE IPRATROPIO" / "ROCURONIO BROMURO"
    ws=[w for w in n.split() if w not in WORD]
    if ws:
        k=skel(' '.join(ws))
        if k in SK: return SK[k]
    # swap order salt words: "SODIO CLORURO" -> sodium chloride
    t=' '.join(WORD.get(w,w.lower()) for w in n.split()).strip()
    parts=t.split()
    for cand in [t,' '.join(parts[::-1])]:
        k=skel(cand)
        if k in SK: return SK[k]
    return None
