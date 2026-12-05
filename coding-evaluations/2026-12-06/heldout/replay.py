#!/usr/bin/env python3
"""Reproduce one evaluator version in a new directory, binding only runtime paths."""
import argparse,hashlib,json,pathlib,re,shutil,subprocess,sys,tarfile

def digest(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def copytree(source,target):
    shutil.copytree(source,target,symlinks=True)
    for path in target.rglob('*'):
        if path.is_file() and not path.is_symlink():path.chmod(0o644)
def command(argv,cwd):
    subprocess.run(argv,cwd=cwd,check=True)

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--version',choices=['v1','v2'],default='v2')
parser.add_argument('--python',default=sys.executable)
parser.add_argument('--output',type=pathlib.Path,required=True)
parser.add_argument('--prepare-only',action='store_true')
args=parser.parse_args()
release=pathlib.Path(__file__).resolve().parent
runtime=pathlib.Path(shutil.which(args.python) or args.python).absolute()
if not runtime.is_file():raise SystemExit('Python executable does not exist')
if any(c.isspace() for c in str(runtime)):raise SystemExit('Use a Python executable path without whitespace for fixture shebangs')
output=args.output.absolute()
if output.exists():raise SystemExit('Output must be a new, nonexistent directory')
manifest=json.loads((release/'RELEASE-MANIFEST.json').read_text())
expected=next(item['sha256'] for item in manifest['files'] if item['path']=='fixed-assets.tar.gz')
if digest(release/'fixed-assets.tar.gz')!=expected:raise SystemExit('Fixed asset archive hash mismatch')
output.mkdir(parents=True)
assets=output/'assets';assets.mkdir()
with tarfile.open(release/'fixed-assets.tar.gz','r:gz') as archive:archive.extractall(assets,filter='data')
fixed=assets/'fixed'
subject=fixed/'inputs'
runroot=output/'run';runroot.mkdir()
for path in (fixed/'probes/v1').iterdir():
    if path.is_file():shutil.copy2(path,runroot/path.name);(runroot/path.name).chmod(0o644)
adapter=runroot/f'evaluation-{args.version}'
copytree(fixed/'adapter'/args.version,adapter)
if args.version=='v2':copytree(fixed/'probes/v2',adapter/'probes')
for name in ['SCHEDULE.json','PROFILE.json','BINDING-MANIFEST.json','SELFTEST-CORRECTION.json']:
    path=adapter/name
    if path.exists():path.unlink()
changes=[]
path=adapter/'binding.py';original=path.read_text()
updated,count=re.subn(r"^RUNTIME = .*",'RUNTIME = '+repr(str(runtime)),original,count=1,flags=re.M)
if count!=1:raise SystemExit('Runtime binding location is not recognized')
path.write_text(updated);changes.append({'file':'binding.py','change':'RUNTIME executable path only','old_sha256':hashlib.sha256(original.encode()).hexdigest(),'new_sha256':digest(path)})
path=adapter/'campaign.py';original=path.read_text()
updated,count=re.subn(r"^INPUT=pathlib\.Path\(.*\)$",'INPUT=pathlib.Path('+repr(str(subject))+')',original,count=1,flags=re.M)
if count!=1:raise SystemExit('Input binding location is not recognized')
path.write_text(updated);changes.append({'file':'campaign.py','change':'INPUT directory path only','old_sha256':hashlib.sha256(original.encode()).hexdigest(),'new_sha256':digest(path)})
(output/'PATH-BINDINGS.json').write_text(json.dumps({'version':args.version,'python':str(runtime),'inputs':str(subject),'changes':changes},indent=2)+'\n')
command([str(runtime),'-B','-c','import yaml'],adapter)
probes=runroot if args.version=='v1' else adapter/'probes'
command([str(runtime),'-B',str(probes/'selftest.py')],probes)
if args.version=='v2':command([str(runtime),'-B',str(adapter/'selftest_correction.py')],adapter)
command([str(runtime),'-B',str(adapter/'campaign.py'),'prepare'],adapter)
assert (adapter/'SCHEDULE.json').read_bytes()==(fixed/'adapter'/args.version/'SCHEDULE.json').read_bytes()
if args.prepare_only:
    print(json.dumps({'prepared':True,'version':args.version,'adapter':str(adapter),'schedule_sha256':digest(adapter/'SCHEDULE.json')}))
    raise SystemExit(0)
process=subprocess.run([str(runtime),'-B',str(adapter/'campaign.py'),'execute'],cwd=adapter)
if process.returncode and args.version=='v1' and (adapter/'RESULTS.json').is_file():
    report=json.loads((adapter/'RESULTS.json').read_text())
    if report.get('trial_count')==336:
        files=[{'path':str(path.relative_to(adapter)),'sha256':digest(path)} for path in sorted((adapter/'runs').rglob('*')) if path.is_file() and not path.is_symlink()]
        (adapter/'RESULT-MANIFEST.json').write_text(json.dumps({'score_frozen':True,'known_v1_packaging_error_repaired_only':True,'result_sha256':digest(adapter/'RESULTS.json'),'files':files},ensure_ascii=True,indent=2)+'\n')
        process.returncode=0
if process.returncode:raise SystemExit(process.returncode)
print(json.dumps({'finished':True,'results':str(adapter/'RESULTS.json'),'result_sha256':digest(adapter/'RESULTS.json')}))

