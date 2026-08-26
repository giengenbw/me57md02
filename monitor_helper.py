"""Windows 多显示器和 DPI 辅助。"""
from __future__ import annotations
import ctypes
from dataclasses import dataclass, asdict
from typing import Optional
from screeninfo import get_monitors

@dataclass(frozen=True)
class MonitorInfo:
    """保存单块显示器的虚拟桌面坐标。"""
    index:int; name:str; x:int; y:int; width:int; height:int; is_primary:bool
    def contains(self,x:int,y:int)->bool:
        return self.x <= x < self.x+self.width and self.y <= y < self.y+self.height
    def to_dict(self)->dict: return asdict(self)

def enable_dpi_awareness()->str:
    """启用 Per-Monitor V2 DPI Awareness，失败时逐级回退。"""
    if os_name()!='nt': return 'non-windows'
    try:
        ctypes.windll.user32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4)); return 'PER_MONITOR_AWARE_V2'
    except Exception:
        try:
            ctypes.windll.shcore.SetProcessDpiAwareness(2); return 'PER_MONITOR_AWARE'
        except Exception:
            try: ctypes.windll.user32.SetProcessDPIAware(); return 'SYSTEM_AWARE'
            except Exception: return 'FAILED'

def os_name()->str:
    import os
    return os.name

def enumerate_monitors()->list[MonitorInfo]:
    """枚举全部显示器，保留负坐标。"""
    result=[]
    for i,m in enumerate(get_monitors(),1):
        result.append(MonitorInfo(i,str(getattr(m,'name','') or f'Monitor {i}'),int(m.x),int(m.y),int(m.width),int(m.height),bool(getattr(m,'is_primary',False))))
    return result

def monitor_at(x:int,y:int, monitors:Optional[list[MonitorInfo]]=None)->Optional[MonitorInfo]:
    for m in monitors or enumerate_monitors():
        if m.contains(x,y): return m
    return None

def layout_signature(monitors:Optional[list[MonitorInfo]]=None)->list[dict]:
    return [m.to_dict() for m in (monitors or enumerate_monitors())]

def print_monitors(monitors:Optional[list[MonitorInfo]]=None)->None:
    for m in monitors or enumerate_monitors():
        print(f'显示器 {m.index}: 名称={m.name}, 左上角=({m.x},{m.y}), 大小={m.width}x{m.height}, 主显示器={m.is_primary}')
