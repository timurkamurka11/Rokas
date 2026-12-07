#!/usr/bin/env python3
"""Run the current ROKAS Core console harness without MSBuild/NuGet (sandbox fallback)."""
import argparse,json,re,subprocess,xml.etree.ElementTree as ET
from pathlib import Path
p=argparse.ArgumentParser(description=__doc__)
p.add_argument('repo',type=Path); p.add_argument('sdk_root',type=Path); p.add_argument('out',type=Path)
a=p.parse_args()
repo,dot,out=(x.resolve() for x in (a.repo,a.sdk_root,a.out))
project=repo/'Tests/Core/Rokas.Core.Tests.csproj'
out.mkdir(parents=True,exist_ok=True)
tree=ET.parse(project).getroot()
if tree.findtext('PropertyGroup/TargetFramework')!='net8.0' or tree.findtext('PropertyGroup/EnableDefaultCompileItems')!='false':
    p.error('unsupported test project shape')
if any(e.tag in {'PackageReference','ProjectReference','Reference','Import','Target','Choose'} for e in tree.iter()):
    p.error('use the regular SDK for this project: extra MSBuild behavior')
def latest(parent):
    versions=[x for x in parent.iterdir() if x.is_dir() and re.fullmatch(r'8\.0\.\d+',x.name)]
    return max(versions,key=lambda x:int(x.name.split('.')[-1]))
sdk=latest(dot/'sdk')
ref=latest(dot/'packs/Microsoft.NETCore.App.Ref')/'ref/net8.0'
runtime=latest(dot/'shared/Microsoft.NETCore.App').name
from glob import glob
sources=[]
for el in tree.findall('.//Compile'):
    if set(el.attrib)!={'Include'} or list(el) or '$' in el.attrib['Include']: p.error('unsupported Compile rule')
    fs=sorted(Path(f).resolve() for f in glob(str(project.parent/el.attrib['Include'])))
    if not fs or any(not f.is_relative_to(repo) for f in fs): p.error('missing/out-of-root sources')
    sources+=fs
exe=out/'Rokas.Core.Tests.dll'
(out/'Rokas.Core.Tests.runtimeconfig.json').write_text(json.dumps({'runtimeOptions':{'tfm':'net8.0','framework':{'name':'Microsoft.NETCore.App','version':runtime}}}))
rsp=out/'core.rsp'
rsp.write_text('\n'.join(['-nologo','-nostdlib+','-target:exe','-optimize+',f'-out:"{exe}"']+[f'-r:"{f}"' for f in sorted(ref.glob('*.dll'))]+[f'"{f}"' for f in sources]))
print(f'Sources={len(sources)} SDK={sdk.name} Framework={runtime}',flush=True)
subprocess.run([dot/'dotnet',sdk/'Roslyn/bincore/csc.dll','-noconfig','@'+str(rsp)],check=True)
raise SystemExit(subprocess.run([dot/'dotnet',exe],cwd=out).returncode)
