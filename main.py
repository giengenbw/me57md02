"""首次运行校准工具。"""
from __future__ import annotations
import json,time
from datetime import datetime
from pathlib import Path
import keyboard,pyautogui
from monitor_helper import enable_dpi_awareness,enumerate_monitors,layout_signature,print_monitors,monitor_at
from window_helper import find_window,activate_window

BASE=Path(__file__).resolve().parent; CONFIG=BASE/'config.json'
def wait_f8(prompt:str)->tuple[int,int]:
    """提示用户移动鼠标并按 F8，返回桌面坐标。"""
    print('\n'+prompt+'\n把鼠标放好后按 F8；按 Esc 取消。')
    while True:
        if keyboard.is_pressed('esc'): raise KeyboardInterrupt
        if keyboard.is_pressed('f8'):
            p=pyautogui.position(); time.sleep(.5); print('已记录:',p); return int(p.x),int(p.y)
        time.sleep(.05)
def rel(p,r): return [p[0]-r.left,p[1]-r.top]
def main():
    enable_dpi_awareness(); print('=== SAP 自动化校准 ==='); mons=enumerate_monitors(); print_monitors(mons)
    data=json.loads(CONFIG.read_text(encoding='utf-8'))
    print('\n请打开源页面并保持可见。')
    sw=find_window(data['source_window_keywords']); sr=activate_window(sw)
    p10=wait_f8('标记 Position 10 的 Position 单元格中心')
    m10=wait_f8('标记 Position 10 的 Material 单元格中心')
    p20=wait_f8('标记 Position 20 的 Position 单元格中心')
    source_tab=wait_f8('标记源页面标签中心；若为独立窗口，也请在窗口标签/标题区选安全位置')
    print('\n请切换并打开目标页面。')
    keys=data['source_window_keywords'] if data.get('same_window_tabs') else data['target_window_keywords']
    tw=find_window(keys); tr=activate_window(tw)
    target_material=wait_f8('标记目标 Material 输入框中心')
    back=wait_f8('标记 SAP Logo 左侧返回箭头中心，务必不要标记 Logo')
    target_tab=wait_f8('标记目标页面标签中心；独立窗口可在标题区选安全位置')
    data['coordinates']={'position10':rel(p10,sr),'material10':rel(m10,sr),'position20':rel(p20,sr),'source_tab':rel(source_tab,sr),'target_material':rel(target_material,tr),'back_button':rel(back,tr),'target_tab':rel(target_tab,tr)}
    mon=monitor_at(*p10,mons)
    data['calibration']={'row_height':p20[1]-p10[1],'timestamp':datetime.now().astimezone().isoformat(timespec='seconds'),'source_window_rect':[sr.left,sr.top,sr.width,sr.height],'target_window_rect':[tr.left,tr.top,tr.width,tr.height],'source_monitor_index':mon.index if mon else None,'monitor_layout':layout_signature(mons),'dpi_awareness':'enabled','user_confirmed':False}
    CONFIG.write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf-8')
    print('\n开始无点击验证：鼠标会依次移动到已保存位置。')
    for label,r,p in [('Position10',sr,p10),('Material10',sr,m10),('Position20',sr,p20),('目标Material',tr,target_material),('返回箭头',tr,back)]:
        print(label,p); pyautogui.moveTo(*p,duration=.7); time.sleep(1)
    answer=input('所有位置是否正确？输入 YES 确认，否则直接回车：').strip()
    data=json.loads(CONFIG.read_text(encoding='utf-8')); data['calibration']['user_confirmed']=answer=='YES'
    CONFIG.write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf-8')
    print('校准完成。确认状态:',data['calibration']['user_confirmed'])
if __name__=='__main__':
    try: main()
    except KeyboardInterrupt: print('校准已取消。')
    except Exception as e: print('校准失败:',e); input('按 Enter 退出...')
