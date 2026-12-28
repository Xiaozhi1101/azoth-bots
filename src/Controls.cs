// Read-only Windows accessibility sensor. Never emits names, titles, chat text or URLs.
using System;
using System.Diagnostics;
using System.Runtime.InteropServices;
using System.Windows.Automation;
using System.Collections.Generic;
using System.Threading;
using System.Text.RegularExpressions;

class Controls {
    [DllImport("user32.dll")] static extern bool EnumWindows(Visit proc, IntPtr data);
    delegate bool Visit(IntPtr w, IntPtr data);
    [DllImport("user32.dll")] static extern bool IsWindowVisible(IntPtr w);
    [DllImport("user32.dll")] static extern uint GetWindowThreadProcessId(IntPtr w, out int pid);
    static Condition Is(ControlType type) {
        return new PropertyCondition(AutomationElement.ControlTypeProperty,type);
    }
    static string Inspect(AutomationElement doc, bool app) {
        bool permission=false,stop=false,approve=false,wait=false,input=false,retry=false;
        var req = new CacheRequest();
        req.Add(AutomationElement.NameProperty);
        req.Add(AutomationElement.AutomationIdProperty);
        req.Add(AutomationElement.ClassNameProperty);
        req.AutomationElementMode=AutomationElementMode.None;
        using(req.Activate()){
            var buttons=doc.FindAll(TreeScope.Descendants,Is(ControlType.Button));
            foreach(AutomationElement el in buttons) {
                string id=el.Cached.AutomationId??"", cls=el.Cached.ClassName??"";
                string n=(el.Cached.Name??"").Trim().ToLowerInvariant();
                if(n.Length>64) continue;
                if (app && Regex.IsMatch(n,@"^(更改权限|修改权限|change permissions|permissions|更改审批模式)$")) permission=true;
                if (id=="stop-button" || Regex.IsMatch(n,@"^(stop|stop generating|stop streaming|stop response|stop generation|停止|停止生成|停止回复|停止回答|停止响应|停止產生|停止回應)( \(esc\))?$")) stop=true;
                if (Regex.IsMatch(n,@"^(允许一次|仅允许一次|本次允许|批准一次|仅此一次|allow once|approve once|allow this time|yes, proceed|是，继续|批准并继续|同意执行)$")) approve=true;
                if (Regex.IsMatch(n,@"^(提交答案|提交回答|发送回答|提交回复|submit answers?|send answers?|submit response|answer questions?)$")) wait=true;
                if (Regex.IsMatch(n,@"^(重试|retry|try again|重新尝试)$")) retry=true;
                if (Regex.IsMatch(n,@"^(听写|語音輸入|dictate|voice mode|使用语音模式|开始语音模式|添加文件等内容|add files and more|send prompt|发送提示|发送消息|send message)$") || id=="composer-submit-button" || cls.Contains("button-composer")) input=true;
            }
        }
        string state=approve?"approve":wait?"wait":stop?"work":input?"idle":"unknown";
        if(retry && !stop && state=="idle" && !app) state="retry";
        return (app?(permission?"codex":"app"):"web")+"="+state;
    }
    static string Sample() {
        var processes=new Dictionary<int,bool>();
        foreach (string name in new[]{"ChatGPT","Codex","chrome","msedge","firefox","brave","vivaldi","opera"})
            foreach(var p in Process.GetProcessesByName(name)) using(p) processes[p.Id]=(name=="ChatGPT"||name=="Codex");
        var result=new List<string>();
        EnumWindows(delegate(IntPtr hwnd, IntPtr data){
            int pid; GetWindowThreadProcessId(hwnd,out pid);
            if(!processes.ContainsKey(pid)||!IsWindowVisible(hwnd))return true;
            try {
                var win=AutomationElement.FromHandle(hwnd);
                bool app=processes[pid];
                var doc=win.FindFirst(TreeScope.Descendants,Is(ControlType.Document));
                if(doc==null)return true;
                string url=doc.GetCurrentPropertyValue(ValuePattern.ValueProperty) as string;
                Uri u;
                bool chat=Uri.TryCreate(url,UriKind.Absolute,out u) && u.Scheme=="https" &&
                         (u.Host=="chatgpt.com"||u.Host=="chat.openai.com"||u.Host=="www.chatgpt.com");
                if(!app && !chat)return true;
                if(app && !chat && (url??"").StartsWith("https://"))return true;
                result.Add(Inspect(doc,app));
            } catch(Exception) {}
            return true;
        },IntPtr.Zero);
        return String.Join(" ",result.ToArray());
    }
    [STAThread] static void Main(string[] args) {
        while(true){
            try { Console.WriteLine(Sample()); Console.Out.Flush(); }
            catch { return; }
            if(args.Length==0 || Console.ReadLine()==null)break;
        }
    }
}
