$ErrorActionPreference="Stop"
[Console]::InputEncoding=[Text.UTF8Encoding]::new($false)
[Console]::OutputEncoding=[Text.UTF8Encoding]::new($false)
Add-Type -AssemblyName UIAutomationClient,UIAutomationTypes,WindowsBase
Add-Type -ReferencedAssemblies UIAutomationClient,UIAutomationTypes,WindowsBase -TypeDefinition @"
using System;
using System.Collections.Generic;
using System.Windows.Automation;
using System.Windows.Automation.Text;
using System.Windows;
using System.Runtime.InteropServices;
public class View {
 public double pos=0,span=1;
 public string error="";
 public List<object> locations=new List<object>();
 static string Flat(string text){return System.Text.RegularExpressions.Regex.Replace(text,@"[\s\u200B\u00AD]+","");}
 static int Raw(string txt,int flat){
    for(int i=0;i<txt.Length;i++){
       if(Char.IsWhiteSpace(txt[i])||txt[i]==0x200b||txt[i]==0xad)continue;
       if(flat--==0)return i;
    }
    return txt.Length;
 }
 public string title="",model="";
 public List<string> samples=new List<string>();
 public List<int[]> hits=new List<int[]>();
 public int[] selection;
 public string quote="";
 [DllImport("user32.dll")] static extern bool SetProcessDPIAware();
 static View(){ SetProcessDPIAware(); }
 static AutomationElement First(AutomationElement a, AutomationProperty p, object value){
    return a.FindFirst(TreeScope.Descendants,new PropertyCondition(p,value));
 }
 public static View Read(long h,string[] quotes,bool select,double jump,string expected){
    View v=new View();
    var root=AutomationElement.FromHandle(new IntPtr(h));
    var d=First(root,AutomationElement.AutomationIdProperty,"RootWebArea");
    if(d==null)return v;
    v.title=d.Current.Name;
    var bar=First(d,AutomationElement.NameProperty,"Chat toolbar");
    if(bar==null)return v;
    var area=bar.Current.BoundingRectangle;
    var edit=First(d,AutomationElement.NameProperty,"Work with Codex");
    double bottom=edit==null?d.Current.BoundingRectangle.Bottom-90:edit.Current.BoundingRectangle.Top;
    var buttons=d.FindAll(TreeScope.Descendants,new PropertyCondition(AutomationElement.ControlTypeProperty,ControlType.Button));
    for(int i=buttons.Count-1;i>=0;i--){
       var a=buttons[i].Current;
       if(a.Name.StartsWith("GPT-",StringComparison.OrdinalIgnoreCase)&&a.BoundingRectangle.Top>area.Bottom){v.model=a.Name;break;}
    }
    if(v.model=="")return v;
    var pattern=(TextPattern)d.GetCurrentPattern(TextPattern.Pattern);
    if(select){
        foreach(var r in pattern.GetSelection()){
            var boxes=r.GetBoundingRectangles();
            if(boxes.Length==0)continue;
            var b=boxes[0];var last=boxes[boxes.Length-1];
            if(b.X<area.Left||b.Top<area.Bottom||last.Bottom>bottom)continue;
            v.quote=r.GetText(6001);
            v.selection=new int[]{(int)b.X,(int)b.Y,(int)last.Right,(int)last.Y};
        }
    }
    var groups=d.FindAll(TreeScope.Descendants,new PropertyCondition(AutomationElement.ControlTypeProperty,ControlType.Group));
    AutomationElement panel=null;
    for(int i=0;i<groups.Count;i++){
        if(groups[i].Current.ClassName.Contains("thread-scroll-container")){panel=groups[i];break;}
    }
    if(panel==null)panel=d;
    object obj;
    var pane=panel.Current.BoundingRectangle;
    if(panel.TryGetCurrentPattern(ScrollPattern.Pattern,out obj)){
        ScrollPattern scroll=(ScrollPattern)obj;
        var state=scroll.Current;
        if(state.VerticallyScrollable){
           v.span=state.VerticalViewSize/100;
           v.pos=state.VerticalScrollPercent/100*(1-v.span);
           if(jump>=0 && expected==v.title && d.Current.Name==expected){
              scroll.SetScrollPercent(ScrollPattern.NoScroll,Math.Min(100,Math.Max(0,100*(jump-.32*v.span)/(1-v.span))));
              return v;
           }
        }
    }
    var texts=panel.FindAll(TreeScope.Descendants,new PropertyCondition(AutomationElement.ControlTypeProperty,ControlType.Text));
    var nodes=new List<AutomationElement>();
    var indices=new List<int>();
    var names=new List<string>();
    var content=new System.Text.StringBuilder();
    for(int j=0;j<texts.Count;j++){
        var elem=texts[j];
        var item=elem.Current;
        var b=item.BoundingRectangle;
        if(item.Name=="You said:"||item.Name=="ChatGPT said:"){content.Append('|');continue;}
        if(b.Width<2||b.Left<area.Left||String.IsNullOrEmpty(item.Name))continue;
        if(b.Top>=area.Bottom&&b.Bottom<=bottom&&item.Name.Length>=24&&v.samples.Count<8)
           v.samples.Add(item.Name.Substring(0,Math.Min(120,item.Name.Length)));
        string f=Flat(item.Name);
        if(f.Length==0)continue;
        nodes.Add(elem);indices.Add(content.Length);names.Add(item.Name);content.Append(f);
    }
    string full=content.ToString();
    indices.Add(full.Length);
    for(int i=0;i<=quotes.Length;i++){
        string q=Flat(i==quotes.Length?v.quote:quotes[i]);
        if(q.Length<1)continue;
        int from=0;
        for(int k=0;k<120;k++){
            int ix=full.IndexOf(q,from,StringComparison.Ordinal);
            if(ix<0)break;
            from=ix+q.Length;
            int first=indices.BinarySearch(ix);
            if(first<0)first=~first-1;
            if(first<0||first>=nodes.Count)continue;
            var boxes=new List<int[]>();
            bool selected=false;
            double loc=-1;
            for(int j=first;j<nodes.Count&&indices[j]<from;j++){
                int left=Raw(names[j],Math.Max(0,ix-indices[j]));
                int right=Raw(names[j],from-indices[j]);
                string sub=names[j].Substring(left,right-left).TrimEnd();
                if(sub.Length==0)continue;
                var range=pattern.RangeFromChild(nodes[j]);
                int skip=0;
                for(int z=0;z<left;){
                    int n=names[j].IndexOf(sub,z,StringComparison.Ordinal);
                    if(n<0||n>=left)break;
                    skip++;z=n+sub.Length;
                }
                TextPatternRange match=null;
                for(int z=0;z<=skip;z++){
                    match=range.FindText(sub,false,false);
                    if(match==null)break;
                    range.MoveEndpointByRange(TextPatternRangeEndpoint.Start,match,TextPatternRangeEndpoint.End);
                }
                if(match==null)continue;
                foreach(var box in match.GetBoundingRectangles()){
                    if(box.Width<=1||box.Height<=2)continue;
                    if(loc<0)loc=v.pos+v.span*(box.Top-pane.Top)/Math.Max(1,pane.Height);
                    if(v.selection!=null&&j==first&&Math.Abs(box.Left-v.selection[0])<=6&&Math.Abs(box.Top-v.selection[1])<=6)selected=true;
                    if(box.Left>=area.Left&&box.Top>=area.Bottom&&box.Bottom<=bottom&&box.Right<=area.Right)
                        boxes.Add(new int[]{i,k,boxes.Count,(int)box.Left,(int)box.Top,(int)box.Width,(int)box.Height});
                }
            }
            string before=full.Substring(Math.Max(0,ix-72),Math.Min(72,ix));
            string after=full.Substring(from,Math.Min(72,full.Length-from));
            v.locations.Add(new {idx=i,num=k,before=before,after=after,at=loc,selected=selected});
            if(i<quotes.Length)v.hits.AddRange(boxes);
        }
    }
    if(d.Current.Name!=v.title)return new View();
    return v;
 }
}
"@
while ($null -ne ($line=[Console]::ReadLine())) {
 try {
   $req=$line | ConvertFrom-Json
   $v=[View]::Read([long]$req.h,[string[]]$req.quotes,[bool]$req.pick,[double]$req.jump,[string]$req.expected)
   [Console]::WriteLine(($v | ConvertTo-Json -Depth 5 -Compress))
 } catch { [Console]::WriteLine('{}') }
}
