from pathlib import Path
import sys,zipfile,subprocess,os
p=Path(sys.base_prefix)
d=Path(__file__).resolve().parents[1]
out=d.parent
work=Path('work').resolve()
work.mkdir(exist_ok=True)
assert sys.version_info[:2]==(3,13)
with zipfile.ZipFile(work/'margin.zip','w',zipfile.ZIP_DEFLATED) as z:
    for folder,patterns in [('browser',('*.js','manifest.json','*.css','icon*.png')),('opencode',('*.mjs','package.json','README.md'))]:
        files=[f for pattern in patterns for f in (d/folder).glob(pattern)]
        assert files,folder
        with zipfile.ZipFile(out/('Sidequest-'+folder+'.zip'),'w',zipfile.ZIP_DEFLATED) as bundle:
            for f in sorted(files):
                z.write(f,folder+'/'+f.name)
                bundle.write(f,f.name)
    for f in [*d.glob('*.py'),d/'read.ps1',d/'README.md']:
        z.write(f,f.name)
    for f in ['pythonw.exe','python313.dll','python3.dll','vcruntime140.dll','vcruntime140_1.dll','LICENSE.txt']:
        z.write(p/f,f)
    for f in '_ctypes.pyd libffi-8.dll _tkinter.pyd tcl86t.dll tk86t.dll _sqlite3.pyd sqlite3.dll _uuid.pyd _queue.pyd select.pyd unicodedata.pyd _bz2.pyd _lzma.pyd zlib1.dll'.split():
        z.write(p/'DLLs'/f,'DLLs/'+f)
    z.writestr('python313._pth','.\nLib\nDLLs\n')
    for folder in ['tcl/tcl8.6','tcl/tk8.6','tcl/tcl8','Lib']:
        for f in (p/folder).rglob('*'):
            if not f.is_file():continue
            r=f.relative_to(p)
            if set(r.parts)&{'site-packages','__pycache__','test','tests','demos','idlelib','ensurepip','venv','turtledemo'}:continue
            if folder=='Lib' and f.suffix!='.py':continue
            z.write(f,r.as_posix())
subprocess.run([str(Path(os.environ['SystemRoot'])/'Microsoft.NET/Framework64/v4.0.30319/csc.exe'),'/nologo','/target:winexe','/platform:x64','/r:System.Windows.Forms.dll','/r:System.IO.Compression.dll','/r:System.IO.Compression.FileSystem.dll','/r:Microsoft.CSharp.dll','/resource:'+str(work/'margin.zip')+',payload','/out:'+str(out/'SidequestSetup.exe'),str(d/'installer/Setup.cs')],check=True)
