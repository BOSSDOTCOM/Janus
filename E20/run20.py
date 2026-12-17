"""One amended stage name. All acquisition and retest semantics are frozen."""
import sys
import session20
session20.schedule['replay']=['clock20.py replay']
if __name__=='__main__':
    if not __debug__:raise SystemExit('enable Python assertions')
    for step in sys.argv[1:]:
        if step=='check':
            import coverage20
            coverage20.collect(False)
        else:session20.record(step)
