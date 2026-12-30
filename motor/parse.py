import re, html, json, sys
raw=open(sys.argv[1],'rb').read().decode('cp1252',errors='replace')
rows=[]
for tr in re.findall(r'<tr>(.*?)</tr>',raw,re.S)[1:]:
    tds=re.findall(r'<td>(.*?)</td>',tr,re.S)
    cells=[html.unescape(re.sub(r'<[^>]+>','',t)) for t in tds]
    cells=[re.sub(r'\s+',' ',c).strip() for c in cells]
    rows.append(cells[1:7])
print(len(rows)); 
import pandas as pd
df=pd.DataFrame(rows,columns=['registro','nombre','fecha','empresa','pa','control'])
df.to_pickle(sys.argv[2])
print(df.head())
