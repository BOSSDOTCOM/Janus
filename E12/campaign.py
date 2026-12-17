from plan import *
series=[('primary','Vice',16,100,'tc=inf depth=4',[]),
        ('budget','NoScores',116,24,'st=0.012 timemargin=10',['option.Entries=0']),
        ('other','BBC',140,12,'tc=inf depth=4',[]),
        ('slower','Vice',152,6,'tc=inf depth=5',[]),
        ('clock','BBC',158,6,'tc=1+0.01',[]),
        ('long','NoScores',164,6,'st=0.024 timemargin=10',['option.Entries=0'])]
if __name__=='__main__':
 for name,op,i,n,tc,options in series:
    if '--lock' in sys.argv:setup(name,op,i,n,tc,[],options)
    else:
        cfg=json.loads((root/'E12/config'/(name+'.json')).read_text())
        run(cfg,root/'E12/matches'/name)
