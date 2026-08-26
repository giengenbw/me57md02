"""截图、模板匹配、区域稳定检测和可选 OCR。"""
from __future__ import annotations
import time
from pathlib import Path
import cv2,numpy as np,mss
from PIL import Image

def capture_region(rect:tuple[int,int,int,int])->Image.Image:
    """使用 mss 截取虚拟桌面区域，支持负坐标。"""
    x,y,w,h=map(int,rect)
    with mss.mss() as s:
        shot=s.grab({'left':x,'top':y,'width':w,'height':h})
        return Image.frombytes('RGB',shot.size,shot.rgb)

def save_error_screenshot(path:Path, rect:tuple[int,int,int,int]|None=None):
    path.parent.mkdir(parents=True,exist_ok=True)
    if rect: capture_region(rect).save(path)
    else:
        with mss.mss() as s:
            m=s.monitors[0]; capture_region((m['left'],m['top'],m['width'],m['height'])).save(path)

def match_template(region:tuple[int,int,int,int], template_path:Path, threshold:float)->tuple[int,int,float]|None:
    if not template_path.exists(): return None
    tpl=cv2.imread(str(template_path),cv2.IMREAD_GRAYSCALE)
    if tpl is None or min(tpl.shape)<8: return None
    img=cv2.cvtColor(np.array(capture_region(region)),cv2.COLOR_RGB2GRAY)
    if tpl.shape[0]>img.shape[0] or tpl.shape[1]>img.shape[1]: return None
    res=cv2.matchTemplate(img,tpl,cv2.TM_CCOEFF_NORMED); _,score,_,loc=cv2.minMaxLoc(res)
    if score<threshold: return None
    x,y,w,h=region; return x+loc[0]+tpl.shape[1]//2,y+loc[1]+tpl.shape[0]//2,float(score)

def wait_stable(region, timeout:float, stable_seconds:float, safety, tolerance:float=1.5)->bool:
    """等待区域平均像素变化持续低于阈值。"""
    end=time.monotonic()+timeout; stable_since=None; prev=None
    while time.monotonic()<end:
        safety.checkpoint(); cur=np.asarray(capture_region(region).convert('L'),dtype=np.float32)
        diff=999 if prev is None else float(np.mean(np.abs(cur-prev))); prev=cur
        stable_since=time.monotonic() if diff<tolerance and stable_since is None else (None if diff>=tolerance else stable_since)
        if stable_since and time.monotonic()-stable_since>=stable_seconds: return True
        safety.wait(.25)
    return False

def ocr_digits(image:Image.Image, executable:str='', min_confidence:float=80)->tuple[str,float]:
    """可选 pytesseract OCR。未安装 Tesseract 时明确失败。"""
    try: import pytesseract
    except ImportError as e: raise RuntimeError('未安装 pytesseract，OCR 不可用') from e
    if executable: pytesseract.pytesseract.tesseract_cmd=executable
    gray=cv2.cvtColor(np.array(image),cv2.COLOR_RGB2GRAY); gray=cv2.resize(gray,None,fx=2,fy=2,interpolation=cv2.INTER_CUBIC)
    bw=cv2.threshold(gray,0,255,cv2.THRESH_BINARY+cv2.THRESH_OTSU)[1]
    data=pytesseract.image_to_data(bw,config='--psm 7 -c tessedit_char_whitelist=0123456789',output_type=pytesseract.Output.DICT)
    candidates=[(t.strip(),float(c)) for t,c in zip(data['text'],data['conf']) if t.strip() and float(c)>=0]
    if not candidates: return '',0.0
    text=''.join(t for t,_ in candidates); conf=min(c for _,c in candidates)
    return text,conf
