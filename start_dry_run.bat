"""SAP 只读导航自动化核心。"""
from __future__ import annotations
import csv,json,logging,re,time
from dataclasses import dataclass,field
from datetime import datetime
from pathlib import Path
import pyautogui,pyperclip
from image_helper import capture_region,match_template,save_error_screenshot,wait_stable,ocr_digits
from monitor_helper import enumerate_monitors,layout_signature,monitor_at
from window_helper import find_window,activate_window,absolute_point
from safety_helper import StopRequested,safe_move,real_click,real_hotkey,real_press

@dataclass
class AppConfig:
    """经过验证的运行配置。"""
    dry_run:bool=True; step_mode:bool=True; countdown_seconds:int=10
    source_window_keywords:list[str]=field(default_factory=lambda:['Bestellung anlegen'])
    target_window_keywords:list[str]=field(default_factory=lambda:['Einzelplanung','mehrstufig'])
    same_window_tabs:bool=False
    positions:list[int]=field(default_factory=lambda:[10,20,30])
    start_position:int=10; position_step:int=10; max_position:int=200; max_items:int=20; auto_read:bool=False
    material_regex:str=r'^\d{5,18}$'; read_retries:int=2; consecutive_missing_limit:int=2
    enter_count:int=3; enter_waits:list[float]=field(default_factory=lambda:[1.5,2.0,4.0])
    page_timeout:float=15.0; stable_seconds:float=1.0; click_pre_delay:float=.5; item_delay:float=1.0
    template_matching:bool=True; template_threshold:float=.88; ocr_enabled:bool=False; ocr_min_confidence:float=85.0; tesseract_cmd:str=''
    logs_path:str='logs'; screenshots_path:str='logs/screenshots'; results_csv:str='logs/results.csv'
    coordinates:dict=field(default_factory=dict); calibration:dict=field(default_factory=dict)
    back_search_region:list[int]=field(default_factory=lambda:[0,0,300,140])
    source_cell_capture_size:list[int]=field(default_factory=lambda:[160,32])
    scroll_amount:int=-5; max_scroll_attempts:int=8
    require_layout_match:bool=True; move_only_in_dry_run:bool=True
    @classmethod
    def load(cls,path:Path):
        try: data=json.loads(path.read_text(encoding='utf-8'))
        except FileNotFoundError as e: raise RuntimeError(f'配置文件不存在: {path}') from e
        except json.JSONDecodeError as e: raise RuntimeError(f'config.json 格式错误: {e}') from e
        unknown=set(data)-set(cls.__dataclass_fields__)
        if unknown: raise RuntimeError(f'未知配置字段: {sorted(unknown)}')
        c=cls(**data); c.validate(); return c
    def validate(self):
        if not self.dry_run and not self.calibration.get('user_confirmed',False): raise ValueError('正式运行前必须完成校准确认')
        if self.enter_count<1 or len(self.enter_waits)<self.enter_count: raise ValueError('enter_waits 数量不足')
        for n in ('max_items','read_retries','max_scroll_attempts','consecutive_missing_limit'):
            if int(getattr(self,n))<=0: raise ValueError(f'{n} 必须大于 0')
        if self.position_step<=0 or self.max_position<self.start_position: raise ValueError('Position 范围无效')
        re.compile(self.material_regex)
        required=['position10','material10','position20','target_material','back_button','source_tab','target_tab']
        missing=[k for k in required if k not in self.coordinates]
        if missing: raise ValueError(f'缺少校准坐标: {missing}')

class SAPAutomation:
    """执行窗口验证、Material 读取、目标查询和结果记录。"""
    def __init__(self,cfg:AppConfig,safety,status=lambda **kw:None):
        self.c=cfg; self.s=safety; self.status=status; self.log=logging.getLogger('sap'); self.done=self.ok=self.failed=0
        self.base=Path(__file__).resolve().parent; self.logs=self.base/cfg.logs_path; self.shots=self.base/cfg.screenshots_path
        self.logs.mkdir(parents=True,exist_ok=True); self.shots.mkdir(parents=True,exist_ok=True)
    def _window(self,source:bool):
        keys=self.c.source_window_keywords if source else self.c.target_window_keywords
        if self.c.same_window_tabs: keys=self.c.source_window_keywords
        w=find_window(keys); r=activate_window(w,self.c.page_timeout)
        if r.minimized: raise RuntimeError('窗口处于最小化状态')
        return w,r
    def _switch_page(self,source:bool):
        w,r=self._window(source)
        if self.c.same_window_tabs:
            p=absolute_point(r,self.c.coordinates['source_tab' if source else 'target_tab']); self._action_click(p,r,'切换页面标签')
            self.s.wait(1)
        return self._window(source)[1]
    def _action_click(self,p,r,label):
        if not r.contains(*p): raise RuntimeError(f'{label} 坐标不在目标窗口内')
        self.s.checkpoint(); safe_move(*p); self.s.wait(self.c.click_pre_delay)
        if self.c.dry_run: self.log.info('DRY-RUN 不点击: %s %s',label,p)
        else: real_click(*p)
    def _rel_for_position(self,key10:str,pos:int)->list[int]:
        p10=self.c.coordinates[key10]; row_h=float(self.c.calibration['row_height'])
        return [int(p10[0]),int(round(p10[1]+((pos-self.c.start_position)/self.c.position_step)*row_h))]
    def _read_cell(self,r,rel,pos,label)->str:
        p=absolute_point(r,rel); self._action_click(p,r,f'选择 {label} 单元格')
        if self.c.dry_run:
            # Dry-run 仍允许复制读取；不产生业务变更。
            real_hotkey('ctrl','c')
        else: real_hotkey('ctrl','c')
        self.s.wait(.35); return pyperclip.paste().strip().replace('\r','').replace('\n','').replace('\t','').replace(' ','')
    def _visible_row(self,r,pos)->tuple[list[int],list[int]]:
        pr=self._rel_for_position('position10',pos); mr=self._rel_for_position('material10',pos)
        if r.contains(*absolute_point(r,pr)) and r.contains(*absolute_point(r,mr)): return pr,mr
        raise RuntimeError('预计行不在窗口范围内，需要重新校准或滚动')
    def read_material(self,pos:int)->str:
        r=self._switch_page(True); last=''
        for attempt in range(self.c.read_retries+1):
            self.s.checkpoint()
            try:
                pr,mr=self._visible_row(r,pos)
                actual=self._read_cell(r,pr,pos,'Position')
                if actual != str(pos): raise RuntimeError(f'Position 验证失败，期望 {pos}，读到 {actual!r}')
                value=self._read_cell(r,mr,pos,'Material'); last=value
                if re.fullmatch(self.c.material_regex,value): return value
                if self.c.ocr_enabled:
                    x,y=absolute_point(r,mr); w,h=self.c.source_cell_capture_size
                    text,conf=ocr_digits(capture_region((x-w//2,y-h//2,w,h)),self.c.tesseract_cmd,self.c.ocr_min_confidence)
                    if conf>=self.c.ocr_min_confidence and re.fullmatch(self.c.material_regex,text): return text
                    raise RuntimeError(f'OCR 置信度或格式不合格: {conf:.1f}, {text!r}')
            except Exception:
                if attempt>=self.c.read_retries: raise
                self.s.wait(.6)
        raise RuntimeError(f'Material 读取失败: {last!r}')
    def _target_state(self,r)->bool:
        tpl=self.base/'templates'/'material_field.png'
        if self.c.template_matching and match_template((r.left,r.top,r.width,r.height),tpl,self.c.template_threshold): return True
        return bool(self.c.coordinates.get('target_material'))
    def process_target(self,pos:int,material:str):
        r=self._switch_page(False)
        if not self._target_state(r): raise RuntimeError('无法验证目标初始页面')
        p=absolute_point(r,self.c.coordinates['target_material']); self._action_click(p,r,'Material 输入框')
        if self.c.dry_run:
            self.log.info('DRY-RUN 计划: Ctrl+A, Backspace, 粘贴 %s, Enter x%d, 返回',material,self.c.enter_count); return
        pyperclip.copy(str(material)); real_hotkey('ctrl','a'); real_press('backspace'); real_hotkey('ctrl','v'); self.s.wait(.4)
        # 剪贴板只能验证待粘贴值；浏览器/SAP GUI 通用模式无法可靠回读输入框。
        if pyperclip.paste()!=str(material): raise RuntimeError('剪贴板内容验证失败')
        for i in range(self.c.enter_count):
            self.s.checkpoint(); real_press('enter'); wait=self.c.enter_waits[i]
            stable=wait_stable((r.left,r.top,min(r.width,800),min(r.height,600)),self.c.page_timeout,self.c.stable_seconds,self.s)
            if not stable: self.s.wait(wait)
            self.log.info('Position=%s | Material=%s | 第 %s 次 Enter 完成 | 等待=%.1fs',pos,material,i+1,wait)
        self._click_back(r)
    def _click_back(self,r):
        point=None
        if self.c.template_matching:
            rr=self.c.back_search_region; region=(r.left+rr[0],r.top+rr[1],rr[2],rr[3])
            found=match_template(region,self.base/'templates'/'back_button.png',self.c.template_threshold)
            if found: point=(found[0],found[1])
        if point is None: point=absolute_point(r,self.c.coordinates['back_button'])
        for attempt in range(2):
            self._action_click(point,r,'返回箭头'); self.s.wait(1)
            if self._target_state(r): return
            if attempt==0: self.s.wait(.8)
        raise RuntimeError('点击返回后未验证到初始页面')
    def positions(self):
        seq=self.c.positions if not self.c.auto_read else range(self.c.start_position,self.c.max_position+1,self.c.position_step)
        for i,p in enumerate(seq):
            if i>=self.c.max_items or p>self.c.max_position: break
            yield int(p)
    def run(self):
        if self.c.require_layout_match and self.c.calibration.get('monitor_layout') != layout_signature(): raise RuntimeError('显示器布局与校准时不同，请重新校准')
        missing=0
        for pos in self.positions():
            self.s.checkpoint(); start=datetime.now(); material=''; status='失败'; error=''
            try:
                self.status(position=pos,material='',step='读取 Material',state='运行中')
                material=self.read_material(pos); missing=0
                if self.c.step_mode and not self.c.dry_run:
                    import tkinter.messagebox as mb
                    if not mb.askyesno('单步确认',f'Position: {pos}\nMaterial: {material}\n是否继续？'): raise StopRequested('用户取消单步操作')
                self.status(position=pos,material=material,step='目标页面查询',state='运行中')
                self.process_target(pos,material); status='成功'; self.ok+=1; self.s.wait(self.c.item_delay)
            except StopRequested: raise
            except Exception as e:
                error=str(e); self.failed+=1; self._error_shot(pos,'failed'); self.log.exception('Position=%s | Material=%s | %s',pos,material,error)
                # 自动读取仅允许空行形成受控终止；其他异常一律停止。
                if self.c.auto_read and ('为空' in error or '读到' in error):
                    missing+=1
                    if missing>=self.c.consecutive_missing_limit: break
                    continue
                raise
            finally:
                self.done+=1; self._csv(pos,material,start,datetime.now(),status,error); self.status(done=self.done,ok=self.ok,failed=self.failed)
        self.status(state='已完成',step='全部 Position 处理完成')
    def _error_shot(self,pos,reason):
        name=f"{datetime.now():%Y%m%d_%H%M%S}_position_{pos}_{reason}.png"
        try: save_error_screenshot(self.shots/name)
        except Exception: self.log.exception('错误截图保存失败')
    def _csv(self,pos,mat,start,end,status,error):
        path=self.base/self.c.results_csv; path.parent.mkdir(parents=True,exist_ok=True); new=not path.exists()
        with path.open('a',newline='',encoding='utf-8-sig') as f:
            w=csv.writer(f)
            if new: w.writerow(['Position','Material','开始时间','结束时间','状态','错误原因'])
            w.writerow([pos,str(mat),start.isoformat(timespec='seconds'),end.isoformat(timespec='seconds'),status,error])
