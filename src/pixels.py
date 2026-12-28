"""Original pixel characters, made for the Azoth 208 x 64 OLED."""
from PIL import Image, ImageDraw, ImageFont
from pathlib import Path
import os

# The keyboard screen is English only; texts.py has the tray's words.
SCREEN={'idle':'Idle','work':'Working','wait':'Reply?','approve':'Approve?',
        'done':'Done','error':'Error','unknown':'Offline','stop':'Stopped'}
FONT=ImageFont.truetype(str(Path(os.environ['WINDIR'])/'Fonts/segoeuib.ttf'),14)
BIG=ImageFont.truetype(str(Path(os.environ['WINDIR'])/'Fonts/segoeuib.ttf'),19)
GLYPHS = {
'C':(15,16,16,16,16,16,15),'H':(17,17,17,31,17,17,17),
'A':(14,17,17,31,17,17,17),'T':(31,4,4,4,4,4,4),
'G':(15,16,16,23,17,17,15),'P':(30,17,17,30,16,16,16),
'O':(14,17,17,17,17,17,14),'D':(30,17,17,17,17,17,30),
'E':(31,16,16,30,16,16,31),'X':(17,17,10,4,10,17,17),
'Z':(31,1,2,4,8,16,31),'L':(16,16,16,16,16,16,31),
'U':(17,17,17,17,17,17,14),
'0':(14,17,17,17,17,17,14),'1':(4,12,4,4,4,4,14),'2':(14,17,1,6,8,16,31),
'3':(14,17,1,6,1,17,14),'4':(2,6,10,18,31,2,2),'5':(31,16,30,1,1,17,14),
'6':(14,16,16,30,17,17,14),'7':(31,1,2,2,4,4,4),'8':(14,17,17,14,17,17,14),
'9':(14,17,17,15,1,1,14),'%':(25,25,2,4,8,19,19),'?':(14,17,1,6,4,0,4),'!':(4,4,4,4,4,0,4)
}
def word(d,x,y,s,light=255,w=2,h=1):
    for ch in s:
        for j,row in enumerate(GLYPHS[ch]):
            for k in range(5):
                if row & (16>>k):
                    d.rectangle((x+k*w,y+j*h,x+k*w+w-1,y+j*h+h-1),light)
        x+=6*w

def sprite(state,phase,bot):
    """ChatGPT (bot 0) is a speech bubble, Codex (bot 1) a terminal. 3 px per cell, in 96 x 34."""
    im=Image.new('L',(96,34))
    d=ImageDraw.Draw(im)
    lit={'idle':150,'stop':125,'unknown':95}.get(state,220)
    signed=state in ('wait','approve','error','done','idle')
    x=(10 if bot else 14) if signed else (21 if bot else 24)
    y=3
    if state=='done':y-=2*phase
    if state in ('wait','approve'):y-=phase
    def r(a,b,w,h,t=lit):
        d.rectangle((x+a,y+b,x+a+w-1,y+b+h-1),t)
    if bot:
        r(0,0,54,24)
        for n,leg in enumerate((6,42)):
            r(leg,24,6,4 if state=='work' and n==phase else 6)
    else:
        r(6,0,36,24);r(3,3,42,18);r(0,6,48,12)
        r(6,24,9,3);r(6,27,3,3)
    eyes=(9,39) if bot else (9,33)
    if state in ('done','error','stop','unknown') or state=='idle' and not bot:
        for e in eyes:
            if state=='done':
                for k,h in enumerate((4,2,0,2,4)):r(e+k,8+h,2,3,0)
            elif state=='error':
                for k in range(6):r(e+k,8+k,2,1,0);r(e+k,13-k,2,1,0)
            else:r(e-1,11,8,2,0)
        if bot:r(22,17,10,2,0)
    elif bot:  # the prompt is its face; the cursor blinks and text appears while working
        for k in range(5):r(9+3*(2-abs(k-2)),6+3*k,6,3,0)
        if state=='work':
            for k in range(2*phase):r(24+6*k,12,3,6,0)
            r(24+12*phase,18,12,3,0)
        elif phase==0:r(27,18,15,3,0)
    else:
        for e in eyes:r(e+(2*phase if state=='work' else 0),8,6,6,0)
        if state=='work':  # typing dots
            for k in range(2+phase):r(16+6*k,18,3,3,0)
    if state in ('wait','approve','error'):
        word(d,72,6,'?' if state=='wait' else '!',255 if phase else 140,3,3)
    if state=='done':d.line([(69,17),(74,22),(85,8)],255,width=3)
    if state=='idle':
        word(d,71,14,'Z',120,1);word(d,79,5,'Z',175,1)
    return im

def shown(battery):
    """The charge if it is worth the space: while charging, or at 20% or less."""
    return battery if battery and (battery[0]<=20 or battery[1] and battery[0]<100) else None

def badge(d,name,x,phase):
    """Flashing tag for an app on the other page that needs the user."""
    text=name+'!'
    right=x+6*len(text)+4
    d.rectangle((x,0,right,10),0 if phase else 255,255)
    word(d,x+3,2,text,255 if phase else 0,1)

def gauge(d,battery):
    """Battery at the right of the header; a bolt means charging, a reversed number means 20% or less."""
    if not battery:return
    percent,charging=battery
    text='%d%%'%percent if percent<100 else '100'
    x=207-6*len(text)
    low=percent<=20 and not charging
    if low:d.rectangle((x-1,1,207,9),255)
    word(d,x,2,text,0 if low else 215,1)
    x-=16
    d.rectangle((x,1,x+11,9),0,215)
    d.rectangle((x+12,4,x+13,6),215)
    if charging:d.line([(x+7,2),(x+4,5),(x+7,5),(x+4,8)],255)
    else:d.rectangle((x+2,3,x+1+max(1,round(percent*8/100)),7),170)

def screen(pair,phase,battery=None,alert=None):
    img=Image.new('L',(208,64))
    d=ImageDraw.Draw(img)
    d.line((103,12 if alert else 2,103,61),68)
    for i,state in enumerate(pair):
        x=52+104*i
        name=['CHATGPT','CODEX'][i]
        if alert:  # narrow titles leave the middle to the tag
            word(d,(136 if battery else 153) if i else 19,2,name,215,1)
        else:
            word(d,108 if i and battery else x-6*len(name)+1,2,name,215)
        d.line((x-44,11,x+43,11),80)
        img.paste(sprite(state,phase,i),(x-48,12))
        s=SCREEN[state]
        color=170 if state in ('idle','unknown','stop') else 255
        if state in ('wait','approve','error'):
            d.rounded_rectangle((x-40,46,x+39,62),radius=3,fill=245)
            color=0
        d.text((x,59),s,color,font=FONT,anchor='ms')
    gauge(d,battery)
    if alert:badge(d,alert,81,phase)
    return img

MOVING={'work','wait','approve','done','error'}
def frames(pair,battery=None,alert=None):
    return [screen(pair,i,battery,alert) for i in range(2 if alert or set(pair)&MOVING else 1)]

def dark():
    return [Image.new('L',(208,64))]

def mug(state,phase):
    """Claude's page: a mug that steams while it works. In a 100 x 51 area."""
    im=Image.new('L',(100,51))
    d=ImageDraw.Draw(im)
    asleep=state in ('stop','unknown')
    lit=125 if asleep else 170 if state=='idle' else 220  # dimmer at rest, to spare the OLED
    signed=state in ('wait','approve','error','done')
    x,y=10 if signed else 20,14
    if state=='done':y-=3*phase
    if state in ('wait','approve'):y-=phase
    def r(a,b,w,h,t=lit):
        d.rectangle((x+a,y+b,x+a+w-1,y+b+h-1),t)
    r(42,7,12,16);r(42,11,8,8,0)
    r(0,0,44,27);r(3,27,38,3)
    r(3,3,38,2,0)
    for n,foot in enumerate((8,29)):
        r(foot,30,7,3 if state=='work' and n==phase else 5)
    for eye in (10,28):
        if asleep:r(eye-1,14,8,2,0)
        elif state=='done':
            for k,h in enumerate((4,2,0,2,4)):r(eye+k,10+h,2,3,0)
        elif state=='error':
            for k in range(6):r(eye+k,10+k,2,1,0);r(eye+k,15-k,2,1,0)
        else:r(eye+(2*phase if state=='work' else 0),10,6,6,0)
    if state=='work':  # steam
        for n in range(3):
            for k in range(4):r(9+11*n+2*((k//2+n+phase)%2),-11+2*k,2,2,190 if k>1 else 110)
    if state in ('wait','approve','error'):
        word(d,78,16,'?' if state=='wait' else '!',255 if phase else 150,3,3)
    if state=='done':d.line([(74,24),(80,30),(93,14)],255,width=3)
    return im

def claude_screen(state,phase,battery=None,alert=None):
    img=Image.new('L',(208,64))
    d=ImageDraw.Draw(img)
    name='CLAUDE'
    word(d,104-6*len(name)+1,2,name,215)
    d.line((8,11,199,11),80)
    img.paste(mug(state,phase),(2,13))
    x=154
    s='Ready' if state=='idle' else SCREEN[state]  # Claude chat reports no status, so do not call it idle
    color=170 if state in ('idle','unknown','stop') else 255
    if state in ('wait','approve','error'):
        d.rounded_rectangle((x-49,24,x+49,51),radius=4,fill=245)
        color=0
    d.text((x,44),s,color,font=BIG,anchor='ms')
    gauge(d,battery)
    if alert:badge(d,alert,2,phase)
    return img

def claude_frames(state,battery=None,alert=None):
    return [claude_screen(state,i,battery,alert) for i in range(2 if alert or state in MOVING else 1)]
