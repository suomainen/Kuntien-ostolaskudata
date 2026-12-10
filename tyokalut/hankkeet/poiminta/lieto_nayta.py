import json,sys
d=json.load(open(sys.argv[1]))
y=d[sys.argv[2]]
for r in y['rows']:
  if 'rivit' in r:
    out=[]
    for k in ('menot','tulot','netto'):
      if k in r['rivit']:
        a=r['rivit'][k]['arvot']; out.append('%s:%s/%s/%s/%s%s'%(k[0].upper(),a.get('ta',''),a.get('muut',''),a.get('mt',''),a.get('tot',''),'' if r['rivit'][k]['tarkistus_ok'] else '!!'))
    print(r['sivu'],(r['ryhma'] or '')[:5],'|',r['hanke'][:70],'|',' '.join(out))
  else:
    a=r['arvot']; print(r['sivu'],(r['ryhma'] or '')[:12],'|',(r['alue'] or '')[:10],'|',r['hanke'][:75],'|',r['tyyppi'][0],a.get('kust',''),a.get('ed',''),a.get('ta',''),a.get('muut',''),a.get('mt',''),a.get('tot',''),a.get('poik',''),'' if r['tarkistus_ok'] else '!!',r['raaka'])
print(json.dumps(y['summary'],ensure_ascii=False))
