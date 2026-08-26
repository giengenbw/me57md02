"""紧急停止、暂停、倒计时及安全输入封装。"""
from __future__ import annotations
import threading,time
import keyboard,pyautogui

class StopRequested(RuntimeError): pass
class SafetyController:
    """统一控制停止和暂停；所有长操作应频繁调用 checkpoint。"""
    def __init__(self):
        self.stop_event=threading.Event(); self.pause_event=threading.Event(); self._hooks=[]
    def start_hotkeys(self):
        self._hooks=[keyboard.on_press_key('esc',lambda _e:self.stop()), keyboard.add_hotkey('ctrl+shift+q',self.stop)]
    def close(self):
        for h in self._hooks:
            try: keyboard.unhook(h)
            except Exception: pass
        self._hooks=[]
    def stop(self): self.stop_event.set(); self.pause_event.clear()
    def pause(self): self.pause_event.set()
    def resume(self): self.pause_event.clear()
    def checkpoint(self):
        if self.stop_event.is_set(): raise StopRequested('用户触发紧急停止')
        while self.pause_event.is_set():
            if self.stop_event.wait(.1): raise StopRequested('用户触发紧急停止')
    def wait(self,seconds:float):
        end=time.monotonic()+max(0,seconds)
        while time.monotonic()<end:
            self.checkpoint(); time.sleep(min(.1,end-time.monotonic()))
    def countdown(self,seconds:int,callback=print):
        for i in range(seconds,0,-1): self.checkpoint(); callback(f'{i} 秒后开始'); self.wait(1)

def configure_pyautogui():
    pyautogui.FAILSAFE=True; pyautogui.PAUSE=.12

def safe_move(x:int,y:int,duration:float=.35): pyautogui.moveTo(x,y,duration=duration)
def real_click(x:int,y:int): pyautogui.click(x,y)
def real_hotkey(*keys): pyautogui.hotkey(*keys)
def real_press(key:str): pyautogui.press(key)
