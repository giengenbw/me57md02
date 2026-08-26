"""Windows 窗口查找、激活和坐标转换。"""
from __future__ import annotations
import time
from dataclasses import dataclass
import pygetwindow as gw

@dataclass
class WindowRect:
    title:str; left:int; top:int; width:int; height:int; minimized:bool
    @property
    def right(self): return self.left+self.width
    @property
    def bottom(self): return self.top+self.height
    def contains(self,x:int,y:int)->bool: return self.left<=x<self.right and self.top<=y<self.bottom

def find_window(keywords:list[str]):
    """查找标题同时包含所有关键字的可见窗口，要求唯一。"""
    keys=[k.casefold() for k in keywords if k.strip()]
    matches=[]
    for w in gw.getAllWindows():
        title=(w.title or '').strip()
        if title and all(k in title.casefold() for k in keys): matches.append(w)
    if len(matches)!=1: raise RuntimeError(f'窗口匹配数量应为 1，实际为 {len(matches)}；关键字={keywords}；匹配={[w.title for w in matches]}')
    return matches[0]

def rect_of(w)->WindowRect:
    return WindowRect(w.title,int(w.left),int(w.top),int(w.width),int(w.height),bool(w.isMinimized))

def activate_window(w, timeout:float=5.0)->WindowRect:
    """恢复并激活窗口，然后验证前台标题。"""
    if w.isMinimized: w.restore()
    w.activate(); end=time.monotonic()+timeout
    while time.monotonic()<end:
        if gw.getActiveWindow() and gw.getActiveWindow().title==w.title:
            r=rect_of(w)
            if r.width<=0 or r.height<=0: raise RuntimeError('目标窗口尺寸无效')
            return r
        time.sleep(.1)
    raise TimeoutError(f'无法激活窗口: {w.title}')

def absolute_point(rect:WindowRect, rel:list[int])->tuple[int,int]:
    x,y=rect.left+int(rel[0]),rect.top+int(rel[1])
    if not rect.contains(x,y): raise RuntimeError(f'相对坐标 {rel} 超出窗口 {rect.title}')
    return x,y
