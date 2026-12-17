from arena import *
if __name__=='__main__':
 for group,arm,lo,n,m,opp,time in [
    ('main','test',64,120,9,'A','0.25+0.003'),
    ('transfer','rep',50,40,9,'A','0.5+0.006'),
    ('outsideA','test',184,16,'A','SF','0.4+0.005'),
    ('outsideD','test',184,16,9,'SF','0.4+0.005')]:
    q=cfg(arm,lo,n,m,opp,'tc='+time)
    if opp=='SF':q['players'][1]['args'][-1]='option.Skill Level=6'
    write('config/'+group+'.json',q)
 print('portable',sha(exp.with_name('portable.exe')))
