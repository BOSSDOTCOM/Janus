"""Verification in the disposable export and link checks in the original archive."""
from util20 import *
import shutil, re
def links(trial):
    expected={'Explorer.html','Reproduce.md','verification/detached-f00.json','verification/path-f00.json'}
    seen=Counter()
    for file in R.rglob('*.md'):
        for link in re.findall(r'\]\(([^) ]+)\)',file.read_text(encoding='utf8')):
            if link.startswith(('https:','http:','#')):continue
            p=(file.parent/link.split('#')[0]).resolve()
            assert p.is_relative_to(root),(file,link)
            if trial and link in expected and not p.exists():continue
            assert p.exists(),(file,link)
            seen[file.name]+=1
    print('PASS',sum(seen.values()),'local links from',len(seen),'documents',flush=True)
def check(trial):
    import explorer20
    if not trial:
        # Rebuild from raw files and verify the serialized notebook byte for byte.
        assert (R/'Explorer.html').is_file()
        assert sha(R/'Explorer.html')==obj('manifest.json')['Explorer.html']
    explorer20.make(trial)
    if 'JANUS_BROWSER_API' in os.environ and shutil.which('node'):
        sp.run(['node','E20/ui.cjs']+(['trial'] if trial else []),check=True)
    else:print('Optional Chrome interaction skipped on this host',flush=True)
if __name__=='__main__':
    pin(0)
    trial='trial' in sys.argv
    links(trial)
    if 'links' not in sys.argv:check(trial)
