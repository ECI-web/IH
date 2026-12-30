import pandas as pd, re, json, sys, datetime
from atcmap import strip, norm, comps
L1={'A':('Tracto alimentario y metabolismo','Gastroenterología y metabolismo'),'B':('Sangre y órganos hematopoyéticos','Hematología'),'C':('Sistema cardiovascular','Cardiología'),'D':('Dermatológicos','Dermatología'),'G':('Sistema genitourinario y hormonas sexuales','Ginecología y urología'),'H':('Hormonas sistémicas (excl. sexuales e insulinas)','Endocrinología'),'J':('Antiinfecciosos de uso sistémico','Infectología'),'L':('Antineoplásicos e inmunomoduladores','Oncología e inmunología'),'M':('Sistema musculoesquelético','Traumatología y reumatología'),'N':('Sistema nervioso','Neurología, psiquiatría y dolor'),'P':('Antiparasitarios, insecticidas y repelentes','Parasitología'),'R':('Sistema respiratorio','Neumología y alergia'),'S':('Órganos de los sentidos','Oftalmología y otorrino'),'V':('Varios','Diagnóstico y otros'),'?':('Por clasificar','Revisión pendiente')}
L2={'A02':'Antiácidos y antiulcerosos','A03':'Trastornos gastrointestinales funcionales','A04':'Antieméticos','A05':'Terapia biliar y hepática','A06':'Laxantes','A07':'Antidiarreicos y antiinflamatorios intestinales','A08':'Antiobesidad','A09':'Digestivos y enzimas','A10':'Diabetes','A11':'Vitaminas','A12':'Suplementos minerales','A13':'Tónicos','A14':'Anabólicos','A16':'Otros metabólicos (enfermedades raras)','B01':'Antitrombóticos','B02':'Antihemorrágicos','B03':'Antianémicos','B05':'Soluciones de perfusión y sustitutos','B06':'Otros hematológicos','C01':'Terapia cardíaca','C02':'Antihipertensivos','C03':'Diuréticos','C04':'Vasodilatadores periféricos','C05':'Vasoprotectores','C07':'Betabloqueadores','C08':'Bloqueadores de canales de calcio','C09':'Sistema renina-angiotensina','C10':'Hipolipemiantes','D01':'Antifúngicos dermatológicos','D02':'Emolientes y protectores','D04':'Antipruriginosos','D05':'Antipsoriásicos','D06':'Antibióticos dermatológicos','D07':'Corticoides dermatológicos','D08':'Antisépticos y desinfectantes','D10':'Antiacné','D11':'Otros dermatológicos','G01':'Antiinfecciosos ginecológicos','G02':'Otros ginecológicos','G03':'Hormonas sexuales y anticonceptivos','G04':'Urológicos','H01':'Hormonas hipofisarias e hipotalámicas','H02':'Corticoides sistémicos','H03':'Terapia tiroidea','H04':'Hormonas pancreáticas','H05':'Homeostasis del calcio','J01':'Antibacterianos sistémicos','J02':'Antimicóticos sistémicos','J04':'Antimicobacterianos','J05':'Antivirales sistémicos','J06':'Sueros e inmunoglobulinas','J07':'Vacunas','L01':'Antineoplásicos','L02':'Terapia endocrina oncológica','L03':'Inmunoestimulantes','L04':'Inmunosupresores','M01':'Antiinflamatorios y antirreumáticos','M02':'Tópicos para dolor articular y muscular','M03':'Relajantes musculares','M04':'Antigotosos','M05':'Enfermedades óseas','M09':'Otros musculoesqueléticos','N01':'Anestésicos','N02':'Analgésicos','N03':'Antiepilépticos','N04':'Antiparkinsonianos','N05':'Psicolépticos (antipsicóticos, ansiolíticos, hipnóticos)','N06':'Psicoanalépticos (antidepresivos, estimulantes, antidemencia)','N07':'Otros del sistema nervioso','P01':'Antiprotozoarios','P02':'Antihelmínticos','P03':'Ectoparasiticidas','R01':'Preparados nasales','R02':'Preparados para la garganta','R03':'Asma y EPOC','R05':'Tos y resfrío','R06':'Antihistamínicos sistémicos','R07':'Otros respiratorios','S01':'Oftalmológicos','S02':'Otológicos','V03':'Otros terapéuticos','V04':'Agentes diagnósticos','V07':'Otros no terapéuticos','V08':'Medios de contraste','V09':'Radiofármacos diagnósticos'}
FORMAS=[('Comprimidos',r'COMPRI|COMPRM|COMRPI|COMRIM|TABLETA|GRAGEA'),('Cápsulas',r'C[AÁ]PSULA'),('Inyectables',r'INYECTABLE|INYECCI[OÓ]N|INFUSI[OÓ]N|PERFUSI[OÓ]N|LIOFILIZADO|PARENTERAL|INTRAVENOS'),('Gotas',r'GOTAS'),('Jarabes y soluciones orales',r'JARABE|SOLUCI[OÓ]N ORAL|SUSPENSI[OÓ]N ORAL|ELIXIR|POLVO PARA SUSPENSI[OÓ]N|GRANULADO|GR[AÁ]NULOS|SOBRES'),('Oftálmicos',r'OFT[AÁ]LMIC|COLIRIO'),('Spray nasal',r'NASAL'),('Inhaladores',r'INHALA|AEROSOL|NEBULIZ|RESPIRADOR'),('Tópicos (cremas, geles, ungüentos)',r'CREMA|GEL|UNG[UÜ]ENTO|POMADA|LOCI[OÓ]N|CHAMP|SHAMPOO|JAB[OÓ]N|ESPUMA|T[OÓ]PIC|EMULSI[OÓ]N|LACA|PASTA DENTAL|POLVO \d|POLVOS'),('Parches',r'PARCHE|TRANSD[EÉ]RMIC'),('Vaginales',r'VAGINAL|[OÓ]VULO'),('Supositorios',r'SUPOSITORIO|RECTAL|ENEMA'),('Bucales (enjuagues, láminas, gomas)',r'BUCAL|ENJUAG|COLUTORIO|L[AÁ]MINA|GOMA'),('Diálisis e irrigación',r'DI[AÁ]LISIS|IRRIGACI|HEMOFILTRA|DIANEAL|PERITONEAL')]
def forma(n):
    for f,p in FORMAS:
        if re.search(p,n.upper()): return f
    return 'Otras formas'
def fecha(s):
    s=s.strip()[:10]
    m=re.match(r'(\d{4})-(\d{2})-(\d{2})',s)
    if m: return s
    m=re.match(r'(\d{2})-(\d{2})-(\d{4})',s)
    if m: return f'{m.group(3)}-{m.group(2)}-{m.group(1)}'
    m=re.match(r'(\d{2})/(\d{2})/(\d{4})',s)
    if m: return f'{m.group(3)}-{m.group(2)}-{m.group(1)}'
    return ''
def pa_clean(pa):
    cs=sorted(set(norm(c) for c in comps(pa) if norm(c)))
    return ' + '.join(c.capitalize() for c in cs)
def build(med, today, prev=None):
    med=med.copy()
    med['fecha']=med.fecha.map(fecha)
    med['pa_c']=[pa_clean(p) if p else '' for p in med.pa]
    med['forma']=med.nombre.map(forma)
    med['atc']=med.atc.fillna('?')
    med['tipo']=med.registro.str.extract(r'^([A-Z]+)-')[0].map(lambda x:'Biológico' if x.startswith('B') else 'Farmacéutico')
    med['num']=med.registro.str.extract(r'^[A-Z]+-(\d+)')[0].astype(int)
    # history: first_seen
    hist={}
    if prev: hist=prev
    for r in med.registro:
        if r not in hist: hist[r]=today
    med['visto']=med.registro.map(hist)
    emp=sorted(med.empresa.unique()); pas=sorted(med.pa_c.unique()); fos=[f for f,_ in FORMAS]+['Otras formas']
    E={e:i for i,e in enumerate(emp)}; P={p:i for i,p in enumerate(pas)}; F={f:i for i,f in enumerate(fos)}
    rows=[[r.registro,r.nombre,r.fecha,E[r.empresa],P[r.pa_c],r.atc,F[r.forma],r.control,1 if r.tipo=='Biológico' else 0,r.visto] for r in med.itertuples()]
    out={'generado':today,'fuente':'ISP Chile · registrosanitario.ispch.gob.cl · Empresa titular: todas · Estado: Vigente','total_isp':None,'empresas':emp,'principios':pas,'formas':fos,'L1':L1,'L2':L2,'rows':rows}
    return out, hist
if __name__=='__main__':
    med=pd.read_pickle(sys.argv[1]); today=sys.argv[2]
    out,hist=build(med,today)
    out['total_isp']=int(sys.argv[3])
    json.dump(out,open(sys.argv[4],'w'),ensure_ascii=False,separators=(',',':'))
    json.dump(hist,open(sys.argv[5],'w'))
