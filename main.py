"""带中文 GUI 的 SAP Material 自动化入口。"""
from __future__ import annotations
import logging,sys,threading,tkinter as tk
from pathlib import Path
from tkinter import messagebox
from monitor_helper import enable_dpi_awareness,enumerate_monitors,print_monitors
from safety_helper import SafetyController,StopRequested,configure_pyautogui
from sap_automation import AppConfig,SAPAutomation
BASE=Path(__file__).resolve().parent

def setup_logging(path:Path):
    path.mkdir(parents=True,exist_ok=True)
    logging.basicConfig(level=logging.INFO,format='%(asctime)s | %(levelname)s | %(message)s',handlers=[logging.FileHandler(path/'automation.log',encoding='utf-8'),logging.StreamHandler(sys.stdout)])
class App(tk.Tk):
    def __init__(self,cfg):
        super().__init__(); self.cfg=cfg; self.s=SafetyController(); self.worker=None
        self.title('SAP Material 安全自动化'); self.geometry('620x470'); self.protocol('WM_DELETE_WINDOW',self.close)
        self.vars={k:tk.StringVar(value=v) for k,v in {'mode':'Dry-run' if cfg.dry_run else '正式运行','position':'-','material':'-','step':'等待开始','done':'0','ok':'0','failed':'0','state':'就绪'}.items()}
        for i,(label,key) in enumerate([('当前模式','mode'),('当前 Position','position'),('当前 Material','material'),('当前步骤','step'),('已完成','done'),('成功','ok'),('失败','failed'),('当前状态','state')]):
            tk.Label(self,text=label,font=('Microsoft YaHei UI',10,'bold')).grid(row=i,column=0,sticky='w',padx=18,pady=6); tk.Label(self,textvariable=self.vars[key],anchor='w').grid(row=i,column=1,sticky='w')
        bar=tk.Frame(self); bar.grid(row=9,column=0,columnspan=2,pady=18)
        tk.Button(bar,text='开始',width=10,command=self.start).pack(side='left',padx=5)
        tk.Button(bar,text='暂停',width=10,command=self.s.pause).pack(side='left',padx=5)
        tk.Button(bar,text='继续',width=10,command=self.s.resume).pack(side='left',padx=5)
        tk.Button(bar,text='紧急停止',width=14,bg='#c62828',fg='white',font=('Microsoft YaHei UI',11,'bold'),command=self.s.stop).pack(side='left',padx=8)
        tk.Label(self,text='请先在测试环境或无业务影响的场景中验证。\n本程序通过模拟鼠标和键盘操作 SAP，错误的坐标、窗口状态或页面延迟可能导致误操作。\n运行期间请保持人工监督。',fg='#9b1c1c',justify='left',wraplength=570).grid(row=10,column=0,columnspan=2,padx=18,sticky='w')
    def update_status(self,**kw):
        def apply():
            for k,v in kw.items():
                if k in self.vars:self.vars[k].set(str(v))
        self.after(0,apply)
    def start(self):
        if self.worker and self.worker.is_alive(): return
        if not self.cfg.dry_run and not messagebox.askyesno('风险确认','正式运行会点击、粘贴并按 Enter。确认已在测试环境验证并全程监督？'): return
        self.worker=threading.Thread(target=self.run_job,daemon=True); self.worker.start()
    def run_job(self):
        try:
            self.s.start_hotkeys(); self.update_status(state='倒计时')
            self.s.countdown(self.cfg.countdown_seconds,lambda x:self.update_status(step=x))
            SAPAutomation(self.cfg,self.s,self.update_status).run(); messagebox.showinfo('完成','处理完成，请查看日志和 CSV 报告。')
        except StopRequested as e: self.update_status(state='已紧急停止',step=str(e))
        except Exception as e: logging.exception('运行停止'); self.update_status(state='失败',step=str(e)); messagebox.showerror('已安全停止',str(e))
        finally: self.s.close()
    def close(self): self.s.stop(); self.s.close(); self.destroy()
def main():
    print('DPI Awareness:',enable_dpi_awareness()); configure_pyautogui(); print_monitors(enumerate_monitors())
    cfg=AppConfig.load(BASE/'config.json'); setup_logging(BASE/cfg.logs_path)
    for p in [BASE/'templates'/'README.txt',BASE/'config.json']:
        if not p.exists(): raise RuntimeError(f'缺少文件: {p}')
    App(cfg).mainloop()
if __name__=='__main__': main()
