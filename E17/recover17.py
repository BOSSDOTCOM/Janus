"""Recalculate the historical record. Stockfish executable is not redistributed."""
from core import *
if __name__=='__main__':
 p=root17/'historical.py'
 print('Offline. Exclude external SF executable check, verify pin against teacher code.')
 import inspect
 assert get('pins.json')[str(command('SF').relative_to(base))] in inspect.getsource(teacher)
 src=p.read_text().replace("['H','C','A','SF']","['H','C','A']")
 exec(compile(src,str(p),'exec'),dict(__name__='__main__'))
