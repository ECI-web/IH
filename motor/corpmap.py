import json,re,unicodedata
def k(s):
    s=''.join(c for c in unicodedata.normalize('NFD',s.lower()) if unicodedata.category(c)!='Mn')
    s=re.sub(r'[^a-z0-9 ]',' ',s)
    stop={'s','a','sa','spa','ltda','limitada','laboratorio','laboratorios','lab','labs','chile','corp','corporation','de','del','la','el','y','co','cia','compania','farmaceutica','farmaceutico','farmaceuticos','pharma','pharmaceuticals','pharmaceutical','industria','industrias','comercial','distribuidora','sociedad','inc','ltd','gmbh','sp','p','sociedada','chi','grp','cor','ch','ph','others','health','healthcare','salud','group','internacional','international','medical','medica','productos','productos','representaciones','drogueria','therapeutics','life','sciences','importadora','s.a','e','i'}
    return [w for w in s.split() if w not in stop and len(w)>1]
def num(x):
    try: return float(x.replace('.','').replace(',','.'))
    except: return None
def build(rows,empresas,manual={}):
    corps=[]
    for r in rows[1:]:
        n,c,labs,v,sh,t=r
        labsl=[x.strip() for x in labs.split(',') if x.strip()]
        corps.append({'rank':int(n),'corp':c,'labs':labsl,'ventas':num(v),'share':num(sh),'tipo':t,'keys':[k(x) for x in labsl+[c]]})
    m={}
    for e in empresas:
        if e in manual: m[e]=manual[e];continue
        ek=k(e); best=None
        for cp in corps:
            for kk in cp['keys']:
                if not kk: continue
                # all tokens of lab key appear in empresa tokens (first token must match)
                if kk[0] in ek and all(w in ek for w in kk):
                    sc=len(' '.join(kk))
                    if not best or sc>best[0] or (sc==best[0] and cp['rank']<best[1]['rank']): best=(sc,cp)
        if best and len(' '.join(ek))>0: m[e]=best[1]['corp']
    return corps,m
