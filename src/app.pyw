"""Azoth Bots: AI app status on the ROG Azoth's OLED, with a Windows tray icon."""
import json, logging, os, sys, threading, time
from logging.handlers import RotatingFileHandler
from pathlib import Path
from claude_hook import DATA as DATA_FOLDER
DATA=Path(DATA_FOLDER)
DATA.mkdir(parents=True,exist_ok=True)
logging.basicConfig(level=logging.INFO, format='%(asctime)s %(message)s',
                    handlers=[RotatingFileHandler(DATA/'azoth-bots.log',maxBytes=128000,backupCount=1,encoding='utf8')])
def error(kind,value,tb):logging.error('Unexpected error',exc_info=(kind,value,tb))
sys.excepthook=error
import win32api, win32con as wc, win32event, win32gui as gui
from pixels import frames,claude_frames,dark,shown
from texts import T,LABELS
import attention, azoth, claude_setup, claude_source, sources

VERSION='0.1.0-beta'
FROZEN=getattr(sys,'frozen',False)
ICON=sources.BASE/'bots.ico' if FROZEN else sources.BASE.parent/'assets'/'bots.ico'
MUTEX=win32event.CreateMutex(None,False,'Local\\AzothBots.Tray')
if win32api.GetLastError()==183:sys.exit()
CLASS='AzothBots.Tray'
MSG=wc.WM_USER+5
UPDATE=wc.WM_USER+6
stop=threading.Event()
refresh=threading.Event()
restore=False
uninstalling=False
title='Azoth Bots'
hwnd=0
def startup():
    return Path(os.environ['APPDATA'])/'Microsoft/Windows/Start Menu/Programs/Startup/AzothBots.lnk'
def autostart(enable):
    if not enable:
        startup().unlink(missing_ok=True)
        return
    import win32com.client
    link=win32com.client.Dispatch('WScript.Shell').CreateShortcut(str(startup()))
    link.TargetPath=sys.executable
    link.Arguments='' if FROZEN else '"%s"'%Path(__file__).resolve()
    link.WorkingDirectory=str(Path(sys.executable).parent if FROZEN else sources.BASE)
    link.IconLocation=str(ICON)
    link.Save()
def ask(text,flags=wc.MB_YESNO|wc.MB_ICONQUESTION):
    return gui.MessageBox(hwnd,text,'Azoth Bots',flags|wc.MB_SETFOREGROUND|wc.MB_TOPMOST)
def connect(enable):
    """Add or remove the Claude Code hooks, only ever after the user said yes."""
    if enable and ask(T['ask_claude'])!=wc.IDYES:return
    try:
        claude_setup.write(enable)
        logging.info('Claude Code hooks %s','added' if enable else 'removed')
        ask(T['claude_on' if enable else 'claude_off'],wc.MB_OK|wc.MB_ICONINFORMATION)
    except (OSError,ValueError) as exc:
        logging.warning('Claude Code settings: %s',exc)
        ask(T['claude_failed']%exc,wc.MB_OK|wc.MB_ICONWARNING)
def uninstall():
    """Undo every change made outside the program's folder. Return False if the user or an error stops it."""
    global uninstalling
    if ask(T['ask_uninstall'])!=wc.IDYES:return False
    try:
        if claude_setup.state()!='off':claude_setup.write(False)
        autostart(False)
    except (OSError,ValueError) as exc:
        ask(T['claude_failed']%exc,wc.MB_OK|wc.MB_ICONWARNING)
        return False
    uninstalling=True
    return True
def forget():
    """Delete our own records, and the folder if nothing else is in it."""
    logging.shutdown()
    for name in ('claude-state/*.json','claude-state/*.tmp','claude-state/lock','status.json','status.tmp','accepted','azoth-bots.log*'):
        for file in DATA.glob(name):
            try:file.unlink()
            except OSError:pass
    for folder in (DATA/'claude-state',DATA):
        try:folder.rmdir()
        except OSError:pass
def first_run():
    """Ask before the screen is first replaced. Return False to quit."""
    marker=DATA/'accepted'
    if marker.exists():return True
    if ask(T['welcome'],wc.MB_OKCANCEL|wc.MB_ICONINFORMATION)!=wc.IDOK:return False
    marker.write_text(VERSION)
    if claude_setup.settings_file().parent.exists() and claude_setup.state()=='off':connect(True)
    return True
def show_tip(text):
    global title
    title=text
    if not stop.is_set():
        gui.PostMessage(hwnd,UPDATE,0,0)
def idle():
    """Seconds since the last keyboard or mouse input."""
    return ((win32api.GetTickCount()-win32api.GetLastInputInfo())&0xffffffff)/1000
def export(page,pair,claude,status):
    charge=battery.value
    record=dict(page=page,ChatGPT=pair[0],Codex=pair[1],Claude=claude,device=status,
                battery=charge and charge[0],charging=charge and charge[1],updated=time.strftime('%Y-%m-%d %H:%M:%S'))
    (DATA/'status.tmp').write_text(json.dumps(record,indent=2),encoding='utf8')
    os.replace(DATA/'status.tmp',DATA/'status.json')
    show_tip('GPT '+LABELS[pair[0]]+' | Codex '+LABELS[pair[1]]+' | Claude '+LABELS[claude]+' | '+status+(' | %d%%'%charge[0] if charge else ''))

battery=azoth.Battery()
def monitor():
    source=sources.Combined()
    claude_code=claude_source.Claude()
    chooser=claude_source.Page()
    page,pair,claude='gpt',('unknown','unknown'),'idle'
    rest=attention.Rest()
    view=previous=None
    published=None
    target=None
    next_attempt=scan_at=since=sent=fast_until=0
    verify_at=None
    new_link=False
    endpoint=None
    retries=0
    force=False
    last_error=None
    failed=False
    try:
        while not stop.wait(.45):
            now=time.monotonic()
            try:
                pair=source.read()
                claude=claude_code.read(time.time())
                page=chooser.read(now)
                if rest.lit(now,idle(),(*pair,claude)):
                    view=(page,claude if page=='claude' else pair,shown(battery.value),attention.other_app(page,pair,claude))
                else:view=('dark',)
                waking=bool(previous) and previous[0]=='dark'!=view[0]
                info=(page,pair,claude,battery.value)
                if view!=target:
                    target=view
                    since=now
                if refresh.is_set():
                    refresh.clear()
                    force=True
                    fast_until=now+12
                    scan_at=next_attempt=0
                # Detect a transport change independently of the displayed content.
                # A reconnect or failed transfer starts a complete upload from packet 1.
                if now>=scan_at:
                    scan_at=now+1.25
                    candidate=azoth.select_endpoint()
                    if candidate!=endpoint:
                        fast_until=now+15
                        endpoint=candidate
                        new_link=endpoint is not None
                        verify_at=None
                        logging.info('Transport: %s',endpoint.label if endpoint else 'disconnected')
                        force=True
                        failed=False
                        next_attempt=retries=0
                if not endpoint:
                    if not failed or published!=info:
                        export(page,pair,claude,T['waiting'])
                        published=info
                    failed=True
                    continue
                if battery.update(endpoint,now,idle()<60):continue
                # The keyboard can revert to preset 0 after acknowledging the
                # first upload during hotplug. Verify once, not a wake-up loop.
                if verify_at is not None and now>=verify_at:
                    verify_at=None
                    if not force and view==previous:
                        try:
                            with azoth.connection(endpoint) as link:
                                info21=link.send(b'\x21\0')
                            if len(info21)>=5:
                                logging.info('%s post-connect OLED slot=%d',endpoint.label,info21[4])
                                force=info21[4]==0
                        except OSError as exc:
                            logging.info('OLED verification unavailable: %s',exc)
                if not force and view==previous:
                    if info!=published:
                        export(page,pair,claude,endpoint.label+' OK')
                        published=info
                    continue
                if now<next_attempt or now-since<(0 if waking else .45 if page=='gpt' else 1.0):continue
                # Changing page is something the user just did, so wait less than for a status change.
                if not force and now-sent<(1.5 if page=='gpt' or previous and previous[0]!=view[0] else 3.5):continue
                draw={'dark':dark,'claude':claude_frames,'gpt':frames}[view[0]]
                data=draw(*view[1:])
                result=azoth.upload(data,440 if len(data)>1 else 1000,endpoint)
                if new_link:
                    verify_at=time.monotonic()+7
                    new_link=False
                logging.info('page=%s ChatGPT=%s Codex=%s Claude=%s %s',view[0],*pair,claude,result)
                previous=view
                sent=now
                failed=force=False
                retries=next_attempt=0
                export(page,pair,claude,endpoint.label+' OK')
                published=info
            except Exception as exc:
                if view==('dark',) and endpoint and endpoint.radio:
                    # The keyboard is asleep, so its screen is off already. Do not keep calling it.
                    logging.info('Not darkened, keyboard asleep: %s',exc)
                    previous=view
                    failed=force=False
                    continue
                if not failed or retries==3 or str(exc)!=last_error:
                    logging.warning('Transport or source: %s',exc)
                last_error=str(exc)
                failed=force=True
                retries=min(retries+1,5)
                scan_at=0
                next_attempt=time.monotonic()+(.8 if now<fast_until else min(2**(retries-1),10))
                try:export(page,pair,claude,(endpoint.label+' ' if endpoint else '')+T['retrying'])
                except OSError:pass
    finally:
        source.sense.close()
        if restore:
            try:
                azoth.preset()
                logging.info('Restored preset 0')
            except OSError as e:logging.warning('Restore failed %s',e)

def notify(action):
    gui.Shell_NotifyIcon(action,(hwnd,0,gui.NIF_MESSAGE|gui.NIF_ICON|gui.NIF_TIP,MSG,icon,title[:127]))
def menu():
    m=gui.CreatePopupMenu()
    try:
        connected=claude_setup.state()!='off'
        for key,text,checked in [(0,title,False),(1,T['redraw'],False),(2,T['connect'],connected),
                                 (3,T['login'],startup().exists()),(4,T['folder'],False),
                                 (5,T['quit_restore'],False),(6,T['quit_keep'],False),(7,T['uninstall'],False)]:
            gui.AppendMenu(m,(wc.MF_STRING if key else wc.MF_GRAYED)|(wc.MF_CHECKED if checked else 0),key,text)
        x,y=gui.GetCursorPos()
        gui.SetForegroundWindow(hwnd)
        gui.TrackPopupMenu(m,wc.TPM_LEFTALIGN|wc.TPM_RIGHTBUTTON,x,y,0,hwnd,None)
        gui.PostMessage(hwnd,wc.WM_NULL,0,0)
    finally:gui.DestroyMenu(m)
def dispatch(w,msg,wp,lp):
    global restore
    if msg==MSG and lp in (wc.WM_RBUTTONUP,wc.WM_LBUTTONUP):
        menu()
    elif msg==wc.WM_COMMAND:
        if wp==1:refresh.set()
        if wp==2:connect(claude_setup.state()=='off')
        if wp==3:autostart(not startup().exists())
        if wp==4:os.startfile(str(DATA))
        if wp in (5,6) or wp==7 and uninstall():
            restore=wp!=6
            gui.DestroyWindow(w)
    elif msg==wc.WM_DESTROY:
        stop.set()
        gui.PostQuitMessage(0)
    elif msg==taskbar:notify(gui.NIM_ADD)
    elif msg==UPDATE:notify(gui.NIM_MODIFY)
    else:return gui.DefWindowProc(w,msg,wp,lp)
    return 0

if __name__=='__main__':
    if not first_run():sys.exit()
    try:
        if claude_setup.state()=='moved':  # the program's folder was moved after connecting
            claude_setup.write(True)
            logging.info('Claude Code hooks updated for the new folder')
    except (OSError,ValueError) as exc:logging.warning('Claude Code settings: %s',exc)
    icon=gui.LoadImage(0,str(ICON),wc.IMAGE_ICON,0,0,wc.LR_LOADFROMFILE|wc.LR_DEFAULTSIZE)
    taskbar=gui.RegisterWindowMessage('TaskbarCreated')
    klass=gui.WNDCLASS()
    klass.hInstance=win32api.GetModuleHandle(None)
    klass.lpszClassName=CLASS
    klass.lpfnWndProc=dispatch
    gui.RegisterClass(klass)
    hwnd=gui.CreateWindow(CLASS,'Azoth Bots',0,0,0,0,0,0,0,klass.hInstance,None)
    notify(gui.NIM_ADD)
    worker=threading.Thread(target=monitor)
    worker.start()
    logging.info('Azoth Bots %s started',VERSION)
    try:gui.PumpMessages()
    finally:
        stop.set()
        worker.join(6)
        try:notify(gui.NIM_DELETE)
        except Exception:pass
        logging.info('Stopped')
        if uninstalling:forget()
