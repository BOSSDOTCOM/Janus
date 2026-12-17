from trial import *
sp.run([sys.executable,'-B','install.py'],check=True)
inputs=[];expected=[]
for arm in ['test','replica','stress']:
 histories={z.split('|')[1]:z.split('|')[3] for z in Path('data',arm+'.txt').read_text().splitlines()}
 for tag in (['4'] if arm=='stress' else ['4','5','6','7','alt']):
  for r in rows('raw/'+arm+tag+'.csv'):
   if idof(r)=='24':
    inputs.append(' '.join([r['game'],r['d'],r['ev'],histories[r['game']]]))
    expected.append(' '.join(r[k] for k in ['game','value','n','pv']))
for opt in ['-DCORE_PORTABLE','-march=native']:
 exe=out/'port.exe'
 sp.run(['clang++','-O3','-std=c++20',opt,'port.cpp','-o',exe],check=True)
 result=sp.run([exe],input='\n'.join(inputs)+'\n',text=True,capture_output=True,check=True,timeout=180)
 assert result.stdout.splitlines()==expected
 print('PASS',opt,len(expected),result.stderr.strip(),flush=True)
