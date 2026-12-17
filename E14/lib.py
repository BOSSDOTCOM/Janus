from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'E13'))
from common import *
root14=base/'E14'
def get(f):return data('../E14/'+f)
def save(f,v):write('../E14/'+f,v)
def book(arm):return get(arm+'.json')['records_selected']
names14={'B':7,'C':8,'D':9,'K':13,'Tax':14,'H':15,'X':16,'Pawn':17,'King':18,'Piece':19,'File':20,'Local':9}
def binary(m):return exe if m=='A' else base/('E13/bin/x.exe' if m in ('B','C','D') else 'E14/bin/new.exe')
def use(c,m):
 if m!='A':c.set(Model=names14[m])
