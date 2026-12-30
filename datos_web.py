"""Pasa la base del día a la página. Se detiene si trae datos IQVIA."""
import json, sys
d = json.load(open(sys.argv[1], encoding='utf-8'))
if any(k in d for k in ('corps', 'empCorp', 'corpFuente')): sys.exit('La base trae datos IQVIA: no se publica')
json.dump(d, open('docs/data/base.json', 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
print(d['generado'], len(d['rows']), 'registros')
