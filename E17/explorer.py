"""Resolve the range input property collision without changing the sealed template or data."""
from pathlib import Path
p=Path(__file__).with_name('render17.py')
s=p.read_text().replace(".replace('INSERTDB',", """.replace('step=+this.value;budget()', 'setTime(+this.value)').replace('function budget(){','function setTime(t){step=t;budget()} function budget(){').replace('INSERTDB',""")
exec(compile(s,str(p),'exec'),dict(__name__='__main__',__file__=str(p)))
