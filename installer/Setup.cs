using System;
using System.IO;
using System.IO.Compression;
using System.Windows.Forms;
using System.Diagnostics;
using System.Reflection;
using System.Security.Cryptography;

class Setup {
 [STAThread]
 static int Main(string[] args) {
  bool quiet=args.Length==1 && args[0]=="/quiet";
  try {
    string home=Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),"Programs","Sidequest");
    string folder;
    using(var stream=Assembly.GetExecutingAssembly().GetManifestResourceStream("payload")){
      using(var sha=SHA256.Create()){
        folder=Path.Combine(home,"app-"+BitConverter.ToString(sha.ComputeHash(stream)).Replace("-","").Substring(0,16));
      }
      stream.Position=0;
      if(!quiet && MessageBox.Show("Install Sidequest for this Windows user?\n\nIncludes desktop, browser and OpenCode files, Python and Tk. Adds two Start menu shortcuts. Browser and terminal activation are separate. No automatic startup.\n\n"+home,"Sidequest Setup",MessageBoxButtons.OKCancel)!=DialogResult.OK)return 1;
      Directory.CreateDirectory(home);
      if(!Directory.Exists(folder)){
        string staging=Path.Combine(home,"setup-"+Guid.NewGuid().ToString("N"));
        Directory.CreateDirectory(staging);
        using(var zip=new ZipArchive(stream,ZipArchiveMode.Read)){
          foreach(var file in zip.Entries){
            string target=Path.GetFullPath(Path.Combine(staging,file.FullName));
            if(!target.StartsWith(staging+Path.DirectorySeparatorChar,StringComparison.OrdinalIgnoreCase))throw new IOException("Invalid archive path");
            Directory.CreateDirectory(Path.GetDirectoryName(target));
            file.ExtractToFile(target);
          }
        }
        Directory.Move(staging,folder);
      }
    }
    string exe=Path.Combine(folder,"pythonw.exe");
    string link=Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.Programs),"Sidequest Desktop.lnk");
    dynamic shell=Activator.CreateInstance(Type.GetTypeFromProgID("WScript.Shell"));
    dynamic shortcut=shell.CreateShortcut(link);
    if(File.Exists(link)&&!((string)shortcut.TargetPath).StartsWith(home+Path.DirectorySeparatorChar,StringComparison.OrdinalIgnoreCase))throw new IOException("Another app already uses this shortcut.");
    shortcut.TargetPath=exe;
    shortcut.WorkingDirectory=folder;
    shortcut.Arguments="-B \""+Path.Combine(folder,"margin.py")+"\"";
    shortcut.Description="Sidequest for Codex and OpenCode";
    shortcut.Save();
    string guide=Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.Programs),"Sidequest Setup.lnk");
    dynamic wizard=shell.CreateShortcut(guide);
    if(File.Exists(guide)&&!((string)wizard.TargetPath).StartsWith(home+Path.DirectorySeparatorChar,StringComparison.OrdinalIgnoreCase))throw new IOException("Setup shortcut already in use.");
    wizard.TargetPath=exe;
    wizard.WorkingDirectory=folder;
    wizard.Arguments="-B \""+Path.Combine(folder,"connect.py")+"\"";
    wizard.Description="Connect Sidequest to your apps";
    wizard.Save();
    if(!quiet)Process.Start(new ProcessStartInfo(exe,(string)wizard.Arguments){WorkingDirectory=folder});
    return 0;
  } catch(Exception ex){
    if(!quiet)MessageBox.Show(ex.Message,"Sidequest Setup");
    else File.WriteAllText(Path.Combine(Path.GetTempPath(),"Sidequest-setup-error.txt"),ex.Message);
    return 2;
  }
 }
}
