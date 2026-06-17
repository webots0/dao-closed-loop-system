"""
道德经闭环系统 - 主GUI界面
基于Tkinter实现的可视化分析工具
"""

import os
import sys
import json
import threading
import queue
import traceback
from datetime import datetime
from typing import Dict, Optional

import tkinter as tk
from tkinter import ttk, messagebox, filedialog, scrolledtext

# 确保项目根目录在Python路径中
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

import matplotlib
matplotlib.use("TkAgg")
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg, NavigationToolbar2Tk

from core.model import (
    SystemParameters, System, Phase, Polarity, create_system
)
from core.llm_client import AnalysisEngine, parse_json_response
from core import visualization as viz


# ==================== 配置 ====================

DEFAULT_API_KEY = "sk-836a3cb6dad3411d94b9dd12f90f9c04"
DEFAULT_BASE_URL = "https://api.deepseek.com"
APP_TITLE = "道德经闭环系统 - 事件演化分析工具 v1.0"
APP_VERSION = "1.0.0"

# 主题颜色
COLOR_BG = "#f5f6fa"
COLOR_PRIMARY = "#2c3e50"
COLOR_ACCENT = "#3498db"
COLOR_SUCCESS = "#2ecc71"
COLOR_WARNING = "#f39c12"
COLOR_DANGER = "#e74c3c"
COLOR_TEXT = "#2c3e50"

# 示例事件
EXAMPLE_EVENTS = [
    "某互联网公司2018-2024年快速发展后大规模裁员",
    "一个传统零售企业在电商冲击下的转型过程",
    "某城市房地产市场2015-2023年的繁荣与调整",
    "一个创业者从融资扩张到资金链断裂的经历",
    "某教育机构在双减政策下的发展演变",
]


class CustomParamAnalysisWorker(threading.Thread):
    """自定义参数完整分析工作线程"""

    def __init__(self, engine: AnalysisEngine, event_description: str,
                 variables: Dict, parameters: Dict, message_queue: queue.Queue):
        super().__init__(daemon=True)
        self.engine = engine
        self.event_description = event_description
        self.variables = variables
        self.parameters = parameters
        self.message_queue = message_queue

    def run(self):
        try:
            # 跳过要素识别，直接用自定义参数
            self.message_queue.put(("progress", ("step1", "使用自定义参数...", 5)))
            self.message_queue.put(("progress", ("step1_done", "自定义参数已设置", 10)))

            # 第二步：演化推理
            self.message_queue.put(("progress", ("step2", "正在进行演化推理...", 20)))
            evolution_result = self.engine.evolve_reasoning()
            self.message_queue.put(("result", ("evolution", evolution_result)))
            self.message_queue.put(("progress", ("step2_done", "演化推理完成", 40)))

            # 数值模拟
            self.message_queue.put(("progress", ("step3", "正在运行数值模拟...", 50)))
            simulation_result = self.engine.run_simulation()
            self.message_queue.put(("result", ("simulation", simulation_result)))
            self.message_queue.put(("progress", ("step3_done", "数值模拟完成", 70)))

            # 第三步：结论生成
            self.message_queue.put(("progress", ("step4", "正在生成分析结论...", 80)))
            conclusion_result = self.engine.generate_conclusion()
            self.message_queue.put(("result", ("conclusion", conclusion_result)))
            self.message_queue.put(("progress", ("step4_done", "分析全部完成", 100)))

            # 构建模拟的identify结果用于UI展示
            identify_result = {
                "environment": "自定义参数",
                "human": "自定义参数",
                "time_range": "自定义参数",
                "variables": self.variables,
                "parameters": self.parameters,
                "knowability": {
                    "knowable": ["自定义设置的变量和参数"],
                    "partially_knowable": ["临界阈值等"],
                    "black_box": ["I_E(t) 环境内因"]
                },
                "initial_phase": "由自定义参数决定",
                "initial_phase_reason": "用户自定义参数"
            }
            self.message_queue.put(("result", ("identify", identify_result)))

            self.message_queue.put(("done", None))

        except Exception as e:
            error_msg = f"{type(e).__name__}: {str(e)}"
            error_detail = traceback.format_exc()
            self.message_queue.put(("error", (error_msg, error_detail)))


class AnalysisWorker(threading.Thread):
    """后台分析工作线程"""

    def __init__(self, engine: AnalysisEngine, event_description: str,
                 message_queue: queue.Queue, use_web_search: bool = False,
                 search_rounds: int = 10):
        super().__init__(daemon=True)
        self.engine = engine
        self.event_description = event_description
        self.message_queue = message_queue
        self.use_web_search = use_web_search
        self.search_rounds = search_rounds

    def run(self):
        try:
            # 第一步：要素识别
            if self.use_web_search:
                self.message_queue.put(("progress", ("step0", "正在联网搜索相关数据...", 5)))
                # 联网搜索的进度回调
                def search_progress(round_num, query, results):
                    if results is None:
                        self.message_queue.put(("progress",
                            ("step0", f"第{round_num}轮搜索: {query[:30]}...", 5 + round_num * 5)))
                    else:
                        count = len(results) if results else 0
                        self.message_queue.put(("progress",
                            ("step0", f"第{round_num}轮搜索完成，找到{count}条结果", 5 + round_num * 8)))

                self.message_queue.put(("progress", ("step1", "正在结合互联网数据识别要素...", 25)))
                identify_result = self.engine.identify_elements(
                    self.event_description,
                    use_web_search=True,
                    web_search_progress_callback=search_progress,
                    search_rounds=self.search_rounds
                )
            else:
                self.message_queue.put(("progress", ("step1", "正在识别事件要素...", 10)))
                identify_result = self.engine.identify_elements(self.event_description)

            self.message_queue.put(("result", ("identify", identify_result)))
            self.message_queue.put(("progress", ("step1_done", "要素识别完成", 30)))

            # 第二步：演化推理
            self.message_queue.put(("progress", ("step2", "正在进行演化推理...", 40)))
            evolution_result = self.engine.evolve_reasoning()
            self.message_queue.put(("result", ("evolution", evolution_result)))
            self.message_queue.put(("progress", ("step2_done", "演化推理完成", 60)))

            # 数值模拟
            self.message_queue.put(("progress", ("step3", "正在运行数值模拟...", 70)))
            simulation_result = self.engine.run_simulation()
            self.message_queue.put(("result", ("simulation", simulation_result)))
            self.message_queue.put(("progress", ("step3_done", "数值模拟完成", 85)))

            # 第三步：结论生成
            self.message_queue.put(("progress", ("step4", "正在生成分析结论...", 90)))
            conclusion_result = self.engine.generate_conclusion()
            self.message_queue.put(("result", ("conclusion", conclusion_result)))
            self.message_queue.put(("progress", ("step4_done", "分析全部完成", 100)))

            self.message_queue.put(("done", None))

        except Exception as e:
            error_msg = f"{type(e).__name__}: {str(e)}"
            error_detail = traceback.format_exc()
            self.message_queue.put(("error", (error_msg, error_detail)))


class SimulationWorker(threading.Thread):
    """后台纯模拟工作线程（不调用大模型）"""

    def __init__(self, params_dict: Dict, Upsilon_E_0: float, Upsilon_H_0: float,
                 message_queue: queue.Queue):
        super().__init__(daemon=True)
        self.params_dict = params_dict
        self.Upsilon_E_0 = Upsilon_E_0
        self.Upsilon_H_0 = Upsilon_H_0
        self.message_queue = message_queue

    def run(self):
        try:
            self.message_queue.put(("progress", ("step3", "正在运行数值模拟...", 30)))

            params = SystemParameters(**self.params_dict)
            system = create_system(self.Upsilon_E_0, self.Upsilon_H_0, params)
            history = system.simulate(random_seed=42)
            trajectory = system.get_trajectory()
            stats = system.get_phase_statistics()
            turning_points = system.find_turning_points()

            result = {
                'trajectory': trajectory,
                'stats': stats,
                'turning_points': turning_points,
                'params': params,
                'system': system
            }

            self.message_queue.put(("result", ("simulation", result)))
            self.message_queue.put(("progress", ("step3_done", "数值模拟完成", 100)))
            self.message_queue.put(("done", None))

        except Exception as e:
            error_msg = f"{type(e).__name__}: {str(e)}"
            error_detail = traceback.format_exc()
            self.message_queue.put(("error", (error_msg, error_detail)))


class ConfigDialog(tk.Toplevel):
    """API配置对话框"""

    def __init__(self, parent, current_api_key, current_base_url):
        super().__init__(parent)
        self.title("API配置")
        self.geometry("500x250")
        self.resizable(False, False)
        self.transient(parent)
        self.grab_set()

        self.api_key = tk.StringVar(value=current_api_key)
        self.base_url = tk.StringVar(value=current_base_url)
        self.result = None

        self._build_ui()

        # 居中显示
        self.update_idletasks()
        x = parent.winfo_rootx() + (parent.winfo_width() - self.winfo_width()) // 2
        y = parent.winfo_rooty() + (parent.winfo_height() - self.winfo_height()) // 2
        self.geometry(f"+{x}+{y}")

    def _build_ui(self):
        frame = ttk.Frame(self, padding=20)
        frame.pack(fill=tk.BOTH, expand=True)

        # API Key
        ttk.Label(frame, text="DeepSeek API Key:").grid(row=0, column=0, sticky=tk.W, pady=5)
        key_entry = ttk.Entry(frame, textvariable=self.api_key, width=50, show="*")
        key_entry.grid(row=0, column=1, pady=5, padx=(10, 0))

        # Base URL
        ttk.Label(frame, text="API Base URL:").grid(row=1, column=0, sticky=tk.W, pady=5)
        url_entry = ttk.Entry(frame, textvariable=self.base_url, width=50)
        url_entry.grid(row=1, column=1, pady=5, padx=(10, 0))

        # 说明
        info_label = ttk.Label(frame, text="提示：API Key将在本次会话中保存\n"
                                           "模型使用 deepseek-chat",
                              foreground="gray", justify=tk.LEFT)
        info_label.grid(row=2, column=0, columnspan=2, pady=(15, 0), sticky=tk.W)

        # 按钮
        btn_frame = ttk.Frame(frame)
        btn_frame.grid(row=3, column=0, columnspan=2, pady=(20, 0))

        ttk.Button(btn_frame, text="确定", command=self._on_ok).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="取消", command=self._on_cancel).pack(side=tk.LEFT, padx=5)

    def _on_ok(self):
        self.result = (self.api_key.get().strip(), self.base_url.get().strip())
        self.destroy()

    def _on_cancel(self):
        self.result = None
        self.destroy()


class MainApplication(tk.Tk):
    """主应用程序窗口"""

    def __init__(self):
        super().__init__()
        self.title(APP_TITLE)
        self.geometry("1280x800")
        self.minsize(1100, 700)
        self.configure(bg=COLOR_BG)

        # 状态变量
        self.api_key = DEFAULT_API_KEY
        self.base_url = DEFAULT_BASE_URL
        self.engine: Optional[AnalysisEngine] = None
        self.message_queue = queue.Queue()
        self.worker: Optional[threading.Thread] = None
        self.current_results: Dict = {}
        self.current_figures = []

        # 构建UI
        self._build_menu()
        self._build_ui()
        self._poll_queue()

        # 初始化引擎
        self._init_engine()

    def _build_menu(self):
        """构建菜单栏"""
        menubar = tk.Menu(self)

        # 文件菜单
        file_menu = tk.Menu(menubar, tearoff=0)
        file_menu.add_command(label="导出分析报告", command=self._export_report,
                             accelerator="Ctrl+E")
        file_menu.add_command(label="保存图表", command=self._save_figure)
        file_menu.add_separator()
        file_menu.add_command(label="退出", command=self._on_exit)
        menubar.add_cascade(label="文件", menu=file_menu)

        # 设置菜单
        settings_menu = tk.Menu(menubar, tearoff=0)
        settings_menu.add_command(label="API配置", command=self._open_config)
        menubar.add_cascade(label="设置", menu=settings_menu)

        # 帮助菜单
        help_menu = tk.Menu(menubar, tearoff=0)
        help_menu.add_command(label="关于", command=self._show_about)
        help_menu.add_command(label="模型说明", command=self._show_model_info)
        menubar.add_cascade(label="帮助", menu=help_menu)

        self.config(menu=menubar)

        # 绑定快捷键
        self.bind("<Control-e>", lambda e: self._export_report())

    def _build_ui(self):
        """构建主界面"""
        # 主容器
        main_frame = ttk.Frame(self)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        # 顶部标题
        self._build_header(main_frame)

        # 创建Notebook（选项卡）
        self.notebook = ttk.Notebook(main_frame)
        self.notebook.pack(fill=tk.BOTH, expand=True, pady=(10, 0))

        # 各选项卡
        self._build_input_tab()
        self._build_elements_tab()
        self._build_evolution_tab()
        self._build_simulation_tab()
        self._build_conclusion_tab()

        # 底部进度条
        self._build_progress_bar(main_frame)

        # 配置样式
        self._configure_style()

    def _configure_style(self):
        """配置ttk样式"""
        style = ttk.Style()
        try:
            style.theme_use('clam')
        except tk.TclError:
            pass

        style.configure('Header.TLabel', font=('Microsoft YaHei', 14, 'bold'),
                       foreground=COLOR_PRIMARY)
        style.configure('SubHeader.TLabel', font=('Microsoft YaHei', 11, 'bold'),
                       foreground=COLOR_PRIMARY)
        style.configure('Title.TLabel', font=('Microsoft YaHei', 16, 'bold'),
                       foreground=COLOR_PRIMARY)
        style.configure('Action.TButton', font=('Microsoft YaHei', 11))

    def _build_header(self, parent):
        """构建顶部标题区"""
        header_frame = ttk.Frame(parent)
        header_frame.pack(fill=tk.X, pady=(0, 10))

        title_label = ttk.Label(header_frame, text="☰ 道德经闭环系统 · 事件演化分析",
                                style='Title.TLabel')
        title_label.pack(side=tk.LEFT)

        subtitle_label = ttk.Label(header_frame,
                                   text='基于《道德经》"环境—人"闭环共生系统数学模型',
                                   font=('Microsoft YaHei', 9), foreground="gray")
        subtitle_label.pack(side=tk.LEFT, padx=(15, 0), pady=(8, 0))

    def _build_input_tab(self):
        """构建输入选项卡"""
        tab = ttk.Frame(self.notebook, padding=20)
        self.notebook.add(tab, text="① 事件输入")

        # 说明
        ttk.Label(tab, text="输入待分析的事件描述", style='Header.TLabel').pack(anchor=tk.W, pady=(0, 10))

        info_text = ("请描述你要分析的事件，包括：事件类型、时间背景、主要参与者、关键事实等。\n"
                     "系统将基于道德经闭环系统模型，自动完成要素识别、演化推理和结论生成。")
        ttk.Label(tab, text=info_text, foreground="gray",
                 font=('Microsoft YaHei', 9)).pack(anchor=tk.W, pady=(0, 15))

        # 示例按钮
        example_frame = ttk.LabelFrame(tab, text="快速示例", padding=10)
        example_frame.pack(fill=tk.X, pady=(0, 15))

        for i, example in enumerate(EXAMPLE_EVENTS):
            btn = ttk.Button(example_frame, text=f"📌 {example[:40]}...",
                            command=lambda e=example: self._load_example(e))
            btn.pack(side=tk.LEFT, padx=5)

        # 文本输入区
        input_frame = ttk.LabelFrame(tab, text="事件描述", padding=10)
        input_frame.pack(fill=tk.BOTH, expand=True)

        self.event_text = scrolledtext.ScrolledText(input_frame, wrap=tk.WORD,
                                                    font=('Microsoft YaHei', 10),
                                                    height=12)
        self.event_text.pack(fill=tk.BOTH, expand=True)

        # 按钮区
        btn_frame = ttk.Frame(tab)
        btn_frame.pack(fill=tk.X, pady=(15, 0))

        self.analyze_btn = ttk.Button(btn_frame, text="🚀 开始完整分析",
                                      style='Action.TButton', command=self._start_full_analysis)
        self.analyze_btn.pack(side=tk.LEFT)

        self.sim_only_btn = ttk.Button(btn_frame, text="⚙ 自定义参数分析",
                                       command=self._open_sim_config)
        self.sim_only_btn.pack(side=tk.LEFT, padx=(10, 0))

        # 联网开关按钮
        self.web_search_var = tk.BooleanVar(value=False)
        self.web_search_btn = tk.Button(btn_frame, text="🌐 联网关闭",
                                        command=self._toggle_web_search,
                                        font=('Microsoft YaHei', 9),
                                        width=12, relief=tk.RAISED, bd=2)
        self.web_search_btn.pack(side=tk.LEFT, padx=(10, 0))
        self._update_web_search_btn()

        self.clear_btn = ttk.Button(btn_frame, text="🗑 清空", command=self._clear_input)
        self.clear_btn.pack(side=tk.LEFT, padx=(10, 0))

        # 状态标签
        self.status_label = ttk.Label(btn_frame, text="", foreground=COLOR_ACCENT)
        self.status_label.pack(side=tk.RIGHT)

        # 联网搜索轮数设置（第二行）
        settings_frame = ttk.Frame(tab)
        settings_frame.pack(fill=tk.X, pady=(10, 0))

        ttk.Label(settings_frame, text="联网搜索轮数：",
                 font=('Microsoft YaHei', 9)).pack(side=tk.LEFT)
        
        self.search_rounds_var = tk.IntVar(value=10)
        self.search_rounds_scale = ttk.Scale(settings_frame, from_=5, to=50,
                                             variable=self.search_rounds_var,
                                             orient=tk.HORIZONTAL, length=200)
        self.search_rounds_scale.pack(side=tk.LEFT, padx=(5, 10))
        
        self.search_rounds_label = ttk.Label(settings_frame, text="10",
                                             font=('Microsoft YaHei', 9, 'bold'),
                                             foreground=COLOR_ACCENT)
        self.search_rounds_label.pack(side=tk.LEFT)
        
        # 绑定滑块变化事件
        self.search_rounds_scale.configure(command=self._on_search_rounds_change)

    def _build_elements_tab(self):
        """构建要素识别选项卡"""
        tab = ttk.Frame(self.notebook, padding=15)
        self.notebook.add(tab, text="② 要素识别")

        ttk.Label(tab, text="事件要素识别结果", style='Header.TLabel').pack(anchor=tk.W, pady=(0, 10))

        # 联网搜索结果区（新增）
        web_frame = ttk.LabelFrame(tab, text="🌐 联网搜索结果", padding=10)
        web_frame.pack(fill=tk.X, pady=(0, 10))

        self.web_result_text = scrolledtext.ScrolledText(web_frame, wrap=tk.WORD,
                                                         font=('Microsoft YaHei', 9),
                                                         height=5, background="#fafafa")
        self.web_result_text.pack(fill=tk.X)
        self.web_result_text.insert(tk.END, "暂无联网搜索数据（开启联网搜索后显示）")
        self.web_result_text.configure(state=tk.DISABLED)

        # 系统定义区
        define_frame = ttk.LabelFrame(tab, text="系统定义", padding=10)
        define_frame.pack(fill=tk.X, pady=(0, 10))

        self.env_label = ttk.Label(define_frame, text="环境子系统：未分析", wraplength=1000,
                                   font=('Microsoft YaHei', 10))
        self.env_label.pack(anchor=tk.W, pady=2)

        self.human_label = ttk.Label(define_frame, text="人的子系统：未分析", wraplength=1000,
                                     font=('Microsoft YaHei', 10))
        self.human_label.pack(anchor=tk.W, pady=2)

        self.time_label = ttk.Label(define_frame, text="时间范围：未分析", wraplength=1000,
                                    font=('Microsoft YaHei', 10))
        self.time_label.pack(anchor=tk.W, pady=2)

        self.phase_label = ttk.Label(define_frame, text="初始相位：未分析", wraplength=1000,
                                     font=('Microsoft YaHei', 10), foreground=COLOR_ACCENT)
        self.phase_label.pack(anchor=tk.W, pady=2)

        # 变量表
        vars_frame = ttk.LabelFrame(tab, text="变量定义", padding=10)
        vars_frame.pack(fill=tk.BOTH, expand=True, pady=(0, 10))

        cols = ("var", "value", "knowability", "reason")
        self.vars_tree = ttk.Treeview(vars_frame, columns=cols, show="headings", height=8)
        self.vars_tree.heading("var", text="变量")
        self.vars_tree.heading("value", text="初始值/估计值")
        self.vars_tree.heading("knowability", text="可知性")
        self.vars_tree.heading("reason", text="判断依据")

        self.vars_tree.column("var", width=120)
        self.vars_tree.column("value", width=100)
        self.vars_tree.column("knowability", width=100)
        self.vars_tree.column("reason", width=500)

        vsb = ttk.Scrollbar(vars_frame, orient="vertical", command=self.vars_tree.yview)
        self.vars_tree.configure(yscrollcommand=vsb.set)
        self.vars_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        vsb.pack(side=tk.RIGHT, fill=tk.Y)

        # 可知性分类
        know_frame = ttk.LabelFrame(tab, text="可知性分类", padding=10)
        know_frame.pack(fill=tk.X)

        self.know_text = scrolledtext.ScrolledText(know_frame, wrap=tk.WORD, height=6,
                                                   font=('Microsoft YaHei', 9),
                                                   background="#fafafa")
        self.know_text.pack(fill=tk.X)
        self.know_text.configure(state=tk.DISABLED)

    def _build_evolution_tab(self):
        """构建演化推理选项卡"""
        tab = ttk.Frame(self.notebook, padding=15)
        self.notebook.add(tab, text="③ 演化推理")

        ttk.Label(tab, text="事件演化推理", style='Header.TLabel').pack(anchor=tk.W, pady=(0, 10))

        # 阶段表
        stages_frame = ttk.LabelFrame(tab, text="演化阶段", padding=10)
        stages_frame.pack(fill=tk.BOTH, expand=True, pady=(0, 10))

        cols = ("stage", "time", "phase", "E_trend", "H_trend", "Y_HE", "description")
        self.stages_tree = ttk.Treeview(stages_frame, columns=cols, show="headings", height=8)
        self.stages_tree.heading("stage", text="阶段")
        self.stages_tree.heading("time", text="时间")
        self.stages_tree.heading("phase", text="相位")
        self.stages_tree.heading("E_trend", text="Υ_E趋势")
        self.stages_tree.heading("H_trend", text="Υ_H趋势")
        self.stages_tree.heading("Y_HE", text="极性")
        self.stages_tree.heading("description", text="描述")

        self.stages_tree.column("stage", width=80)
        self.stages_tree.column("time", width=100)
        self.stages_tree.column("phase", width=120)
        self.stages_tree.column("E_trend", width=80)
        self.stages_tree.column("H_trend", width=80)
        self.stages_tree.column("Y_HE", width=60)
        self.stages_tree.column("description", width=400)

        ssb = ttk.Scrollbar(stages_frame, orient="vertical", command=self.stages_tree.yview)
        self.stages_tree.configure(yscrollcommand=ssb.set)
        self.stages_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        ssb.pack(side=tk.RIGHT, fill=tk.Y)

        # 转折点（可拖拽调整高度）
        tp_frame = ttk.LabelFrame(tab, text="关键转折点", padding=10)
        tp_frame.pack(fill=tk.BOTH, expand=True)

        self.tp_text = scrolledtext.ScrolledText(tp_frame, wrap=tk.WORD, height=5,
                                                 font=('Microsoft YaHei', 9),
                                                 background="#fafafa")
        self.tp_text.pack(fill=tk.BOTH, expand=True)
        self.tp_text.configure(state=tk.DISABLED)

        # 拖拽手柄 - 放在转折点区域上方，用于调整高度
        self.tp_drag_handle = tk.Frame(tp_frame, height=6, bg="#cccccc", cursor="sb_v_double_arrow")
        self.tp_drag_handle.pack(fill=tk.X, pady=(0, 5))
        self.tp_drag_handle.bind("<ButtonPress-1>", self._on_tp_drag_start)
        self.tp_drag_handle.bind("<B1-Motion>", self._on_tp_drag_motion)
        self._tp_drag_start_y = None
        self._tp_drag_start_height = None

    def _build_simulation_tab(self):
        """构建数值模拟选项卡"""
        tab = ttk.Frame(self.notebook, padding=10)
        self.notebook.add(tab, text="④ 数值模拟")

        ttk.Label(tab, text="数值模拟结果", style='Header.TLabel').pack(anchor=tk.W, pady=(0, 5))

        # 图表选择按钮
        btn_frame = ttk.Frame(tab)
        btn_frame.pack(fill=tk.X, pady=(0, 10))

        ttk.Button(btn_frame, text="📈 演化轨迹图",
                  command=lambda: self._show_figure("trajectory")).pack(side=tk.LEFT, padx=3)
        ttk.Button(btn_frame, text="🎯 相空间图",
                  command=lambda: self._show_figure("phase_space")).pack(side=tk.LEFT, padx=3)
        ttk.Button(btn_frame, text="📊 相位统计",
                  command=lambda: self._show_figure("stats")).pack(side=tk.LEFT, padx=3)
        ttk.Button(btn_frame, text="🔋 能量分布",
                  command=lambda: self._show_figure("energy")).pack(side=tk.LEFT, padx=3)

        # 图表显示区
        self.fig_frame = ttk.Frame(tab)
        self.fig_frame.pack(fill=tk.BOTH, expand=True)

        # 初始提示
        self.fig_placeholder = ttk.Label(self.fig_frame,
                                        text="📊 点击上方按钮查看图表\n\n请先完成数值模拟",
                                        font=('Microsoft YaHei', 14),
                                        foreground="gray", justify=tk.CENTER)
        self.fig_placeholder.pack(expand=True)

        self.current_canvas = None
        self.current_toolbar = None

        # 模拟数据
        self.simulation_data = None

    def _build_conclusion_tab(self):
        """构建结论选项卡"""
        tab = ttk.Frame(self.notebook, padding=15)
        self.notebook.add(tab, text="⑤ 分析结论")

        ttk.Label(tab, text="事件演化分析结论", style='Header.TLabel').pack(anchor=tk.W, pady=(0, 10))

        # 滚动文本区
        self.conclusion_text = scrolledtext.ScrolledText(tab, wrap=tk.WORD,
                                                         font=('Microsoft YaHei', 10),
                                                         background="#ffffff")
        self.conclusion_text.pack(fill=tk.BOTH, expand=True)
        self.conclusion_text.configure(state=tk.DISABLED)

        # 配置文本标签
        self.conclusion_text.tag_configure("title", font=('Microsoft YaHei', 13, 'bold'),
                                          foreground=COLOR_PRIMARY)
        self.conclusion_text.tag_configure("subtitle", font=('Microsoft YaHei', 11, 'bold'),
                                          foreground=COLOR_ACCENT)
        self.conclusion_text.tag_configure("content", font=('Microsoft YaHei', 10),
                                          foreground=COLOR_TEXT)
        self.conclusion_text.tag_configure("quote", font=('Microsoft YaHei', 10, 'italic'),
                                          foreground=COLOR_SUCCESS)

    def _build_progress_bar(self, parent):
        """构建底部进度条"""
        prog_frame = ttk.Frame(parent)
        prog_frame.pack(fill=tk.X, pady=(10, 0))

        self.progress_var = tk.DoubleVar()
        self.progress_bar = ttk.Progressbar(prog_frame, variable=self.progress_var,
                                            maximum=100, length=300)
        self.progress_bar.pack(side=tk.LEFT, fill=tk.X, expand=True)

        self.progress_label = ttk.Label(prog_frame, text="就绪", width=40)
        self.progress_label.pack(side=tk.LEFT, padx=(10, 0))

    # ==================== 工具方法 ====================

    def _init_engine(self):
        """初始化分析引擎"""
        if self.api_key:
            self.engine = AnalysisEngine(self.api_key)
            self.engine.client.base_url = self.base_url

    def _load_example(self, example: str):
        """加载示例事件"""
        self.event_text.delete("1.0", tk.END)
        self.event_text.insert("1.0", example)

    def _clear_input(self):
        """清空输入"""
        self.event_text.delete("1.0", tk.END)

    def _on_search_rounds_change(self, value):
        """联网搜索轮数滑块变化"""
        rounds = int(float(value))
        self.search_rounds_var.set(rounds)
        self.search_rounds_label.config(text=str(rounds))

    def _on_tp_drag_start(self, event):
        """开始拖拽转折点区域"""
        self._tp_drag_start_y = event.y_root
        self._tp_drag_start_height = self.tp_text.winfo_height()

    def _on_tp_drag_motion(self, event):
        """拖拽转折点区域"""
        if self._tp_drag_start_y is not None:
            delta_y = event.y_root - self._tp_drag_start_y
            new_height = max(50, min(400, self._tp_drag_start_height + delta_y))
            # 转换为行数（大约每行20像素）
            new_lines = max(3, min(20, new_height // 20))
            self.tp_text.configure(height=new_lines)

    def _set_status(self, text: str, color=None):
        """设置状态"""
        self.status_label.config(text=text)
        if color:
            self.status_label.config(foreground=color)

    def _toggle_web_search(self):
        """切换联网搜索开关"""
        current = self.web_search_var.get()
        self.web_search_var.set(not current)
        self._update_web_search_btn()

    def _update_web_search_btn(self):
        """更新联网按钮外观"""
        if self.web_search_var.get():
            # 开启状态：绿色背景
            self.web_search_btn.config(
                text="🌐 联网开启",
                bg="#2ecc71",
                fg="white",
                activebackground="#27ae60",
                activeforeground="white"
            )
        else:
            # 关闭状态：灰色背景
            self.web_search_btn.config(
                text="🌐 联网关闭",
                bg="#bdc3c7",
                fg="#2c3e50",
                activebackground="#95a5a6",
                activeforeground="white"
            )

    def _open_config(self):
        """打开API配置"""
        dialog = ConfigDialog(self, self.api_key, self.base_url)
        self.wait_window(dialog)

        if dialog.result:
            self.api_key, self.base_url = dialog.result
            self._init_engine()
            messagebox.showinfo("成功", "API配置已更新")

    def _open_sim_config(self):
        """打开自定义参数分析配置对话框"""
        # 获取当前事件描述
        event_desc = self.event_text.get("1.0", tk.END).strip()
        
        # 如果已有识别结果，预填充参数
        prefill_vars = None
        prefill_params = None
        if self.current_results.get("identify"):
            identify = self.current_results["identify"]
            prefill_vars = identify.get("variables")
            prefill_params = identify.get("parameters")
        
        dialog = SimulationConfigDialog(self, event_desc, prefill_vars, prefill_params)
        self.wait_window(dialog)

        if dialog.result:
            result_type = dialog.result[0]
            if result_type == "full":
                # 完整分析模式
                _, params_dict, Upsilon_E_0, Upsilon_H_0, variables, parameters, event_desc = dialog.result
                self._start_custom_param_analysis(event_desc, variables, parameters, params_dict)
            elif result_type == "sim_only":
                # 仅数值模拟模式
                _, params_dict, Upsilon_E_0, Upsilon_H_0 = dialog.result
                self._start_simulation_only(params_dict, Upsilon_E_0, Upsilon_H_0)

    def _start_custom_param_analysis(self, event_description: str, variables: Dict,
                                     parameters: Dict, params_dict: Dict):
        """启动自定义参数完整分析"""
        if not self.api_key:
            messagebox.showwarning("提示", "请先配置API Key")
            self._open_config()
            return

        # 确认
        if not messagebox.askyesno("确认", "将使用自定义参数进行完整分析。\n"
                                           "分析过程包含：演化推理、数值模拟、结论生成。\n\n"
                                           "是否继续？"):
            return

        # 禁用按钮
        self.analyze_btn.config(state=tk.DISABLED)
        self.sim_only_btn.config(state=tk.DISABLED)
        self._set_status("自定义参数分析中...", COLOR_WARNING)

        # 设置引擎参数
        self._init_engine()
        self.engine.event_description = event_description
        self.engine.variables = variables
        self.engine.parameters = parameters
        self.engine.stages = []
        self.engine.turning_points = []
        self.engine.conclusion = {}
        self.engine.simulation_data = None

        # 切换到第一个选项卡
        self.notebook.select(0)

        # 启动工作线程
        self.worker = CustomParamAnalysisWorker(
            self.engine, event_description, variables, parameters, self.message_queue
        )
        self.worker.start()

    def _start_full_analysis(self):
        """启动完整分析"""
        event_desc = self.event_text.get("1.0", tk.END).strip()
        if not event_desc:
            messagebox.showwarning("提示", "请先输入事件描述")
            return

        if not self.api_key:
            messagebox.showwarning("提示", "请先配置API Key")
            self._open_config()
            return

        use_web = self.web_search_var.get()
        web_hint = "\n\n🌐 联网搜索已开启，将先搜索互联网数据再识别要素。" if use_web else ""

        # 确认
        if not messagebox.askyesno("确认", "将开始完整分析，需要调用DeepSeek API。\n"
                                            "分析过程包含：要素识别、演化推理、数值模拟、结论生成。{web_hint}\n\n"
                                            "是否继续？"):
            return

        # 禁用按钮
        self.analyze_btn.config(state=tk.DISABLED)
        self.sim_only_btn.config(state=tk.DISABLED)
        self.web_search_btn.config(state=tk.DISABLED)
        self._set_status("分析进行中...", COLOR_WARNING)

        # 切换到第一个选项卡
        self.notebook.select(0)

        # 获取搜索轮数设置
        search_rounds = self.search_rounds_var.get()

        # 启动工作线程
        self._init_engine()
        self.worker = AnalysisWorker(self.engine, event_desc, self.message_queue,
                                     use_web_search=use_web,
                                     search_rounds=search_rounds)
        self.worker.start()

    def _start_simulation_only(self, params_dict, Upsilon_E_0, Upsilon_H_0):
        """仅启动数值模拟"""
        self.analyze_btn.config(state=tk.DISABLED)
        self.sim_only_btn.config(state=tk.DISABLED)
        self._set_status("数值模拟中...", COLOR_WARNING)

        self.worker = SimulationWorker(params_dict, Upsilon_E_0, Upsilon_H_0, self.message_queue)
        self.worker.start()

    def _poll_queue(self):
        """轮询消息队列"""
        try:
            while True:
                msg_type, msg_data = self.message_queue.get_nowait()

                if msg_type == "progress":
                    key, text, value = msg_data
                    self.progress_var.set(value)
                    self.progress_label.config(text=text)

                    if key.startswith("step0"):
                        # 联网搜索阶段
                        pass
                    elif key.startswith("step1"):
                        self.notebook.select(1)
                    elif key.startswith("step2"):
                        self.notebook.select(2)
                    elif key.startswith("step3"):
                        self.notebook.select(3)
                    elif key.startswith("step4"):
                        self.notebook.select(4)

                elif msg_type == "result":
                    result_type, result_data = msg_data
                    self.current_results[result_type] = result_data

                    if result_type == "identify":
                        self._update_elements_tab(result_data)
                    elif result_type == "evolution":
                        self._update_evolution_tab(result_data)
                    elif result_type == "simulation":
                        self._update_simulation_tab(result_data)
                    elif result_type == "conclusion":
                        self._update_conclusion_tab(result_data)

                elif msg_type == "done":
                    self.analyze_btn.config(state=tk.NORMAL)
                    self.sim_only_btn.config(state=tk.NORMAL)
                    self.web_search_btn.config(state=tk.NORMAL)
                    self._set_status("分析完成 ✓", COLOR_SUCCESS)
                    self.progress_label.config(text="分析全部完成")
                    messagebox.showinfo("完成", "事件演化分析已完成！\n请查看各选项卡的结果。")

                elif msg_type == "error":
                    error_msg, error_detail = msg_data
                    self.analyze_btn.config(state=tk.NORMAL)
                    self.sim_only_btn.config(state=tk.NORMAL)
                    self.web_search_btn.config(state=tk.NORMAL)
                    self._set_status("分析失败", COLOR_DANGER)
                    self.progress_var.set(0)
                    messagebox.showerror("错误", f"分析过程中出错：\n\n{error_msg}\n\n"
                                                   "详细信息请查看控制台输出。")
                    print(f"ERROR: {error_detail}")

        except queue.Empty:
            pass

        self.after(100, self._poll_queue)

    # ==================== 更新UI方法 ====================

    def _update_elements_tab(self, data: Dict):
        """更新要素识别选项卡"""
        # 更新联网搜索结果区
        web_search_data = data.get('web_search_results', '')
        web_urls = data.get('web_search_urls', [])
        self.web_result_text.config(state=tk.NORMAL)
        self.web_result_text.delete("1.0", tk.END)
        if web_search_data or web_urls:
            if web_urls:
                self.web_result_text.insert(tk.END, "【搜索到的网址】\n", "subtitle")
                for i, url in enumerate(web_urls, 1):
                    self.web_result_text.insert(tk.END, f"  {i}. {url}\n", "content")
                self.web_result_text.insert(tk.END, "\n", "content")
            if web_search_data:
                self.web_result_text.insert(tk.END, web_search_data)
        else:
            self.web_result_text.insert(tk.END, "未开启联网搜索，仅使用大模型自身知识")
        self.web_result_text.config(state=tk.DISABLED)

        # 系统定义
        self.env_label.config(text=f"环境子系统：{data.get('environment', '未定义')}")
        self.human_label.config(text=f"人的子系统：{data.get('human', '未定义')}")
        self.time_label.config(text=f"时间范围：{data.get('time_range', '未定义')}")
        self.phase_label.config(text=f"初始相位：{data.get('initial_phase', '未定义')}")

        # 变量表
        for item in self.vars_tree.get_children():
            self.vars_tree.delete(item)

        variables = data.get('variables', {})
        var_labels = {
            'Upsilon_E_0': ('Υ_E(0) 环境外显', '可知'),
            'Upsilon_H_0': ('Υ_H(0) 人的外求', '可知'),
            'I_H_0': ('I_H(0) 人的内求', '可知'),
            'C_H': ('C_H 总能量', '可知'),
            'Theta_E': ('Θ_E 承载力阈值', '部分可知'),
            'Lambda_plus': ('Λ_+ 繁荣临界', '部分可知'),
            'Lambda_minus': ('Λ_- 衰败临界', '部分可知'),
        }

        for key, (label, knowability) in var_labels.items():
            if key in variables:
                value = variables[key].get('value', '')
                reason = variables[key].get('reason', '')
                self.vars_tree.insert("", tk.END, values=(label, value, knowability, reason))

        # 参数表
        parameters = data.get('parameters', {})
        param_labels = {
            'k': ('k 感统系数', '可知'),
            'm': ('m 环境敏感系数', '可知'),
            'gamma': ('γ 修持系数', '可知'),
            'alpha_plus': ('α_+ 繁荣反转系数', '部分可知'),
            'alpha_minus': ('α_- 衰败反转系数', '部分可知'),
        }

        for key, (label, knowability) in param_labels.items():
            if key in parameters:
                value = parameters[key].get('value', '')
                reason = parameters[key].get('reason', '')
                self.vars_tree.insert("", tk.END, values=(label, value, knowability, reason))

        # 可知性分类
        self.know_text.config(state=tk.NORMAL)
        self.know_text.delete("1.0", tk.END)

        knowability = data.get('knowability', {})
        self.know_text.insert(tk.END, "【可知要素】\n", "subtitle")
        knowable = knowability.get('knowable', [])
        if isinstance(knowable, list):
            for item in knowable:
                self.know_text.insert(tk.END, f"  • {item}\n", "content")
        else:
            self.know_text.insert(tk.END, f"  {knowable}\n", "content")

        self.know_text.insert(tk.END, "\n【部分可知要素】\n", "subtitle")
        partial = knowability.get('partially_knowable', [])
        if isinstance(partial, list):
            for item in partial:
                self.know_text.insert(tk.END, f"  • {item}\n", "content")
        else:
            self.know_text.insert(tk.END, f"  {partial}\n", "content")

        self.know_text.insert(tk.END, "\n【黑箱要素】\n", "subtitle")
        black_box = knowability.get('black_box', [])
        if isinstance(black_box, list):
            for item in black_box:
                self.know_text.insert(tk.END, f"  • {item}\n", "content")
        else:
            self.know_text.insert(tk.END, f"  {black_box}\n", "content")

        self.know_text.config(state=tk.DISABLED)

    def _update_evolution_tab(self, data: Dict):
        """更新演化推理选项卡"""
        # 阶段表
        for item in self.stages_tree.get_children():
            self.stages_tree.delete(item)

        stages = data.get('stages', [])
        for i, stage in enumerate(stages):
            stage_name = stage.get('stage_name', f'阶段{i+1}')
            time_range = stage.get('time_range', '')
            phase = stage.get('phase', '')
            E_trend = stage.get('Upsilon_E_trend', '')
            H_trend = stage.get('Upsilon_H_trend', '')
            Y_HE = stage.get('Y_HE', '')
            desc = stage.get('description', '')
            if len(desc) > 80:
                desc = desc[:80] + "..."

            self.stages_tree.insert("", tk.END,
                                   values=(stage_name, time_range, phase, E_trend,
                                           H_trend, Y_HE, desc))

        # 绑定双击事件查看详情
        self.stages_tree.unbind("<Double-1>")
        self.stages_tree.bind("<Double-1>", self._show_stage_detail)

        # 转折点
        self.tp_text.config(state=tk.NORMAL)
        self.tp_text.delete("1.0", tk.END)

        turning_points = data.get('turning_points', [])
        for tp in turning_points:
            time_str = tp.get('time', '')
            tp_type = tp.get('type', '')
            desc = tp.get('description', '')
            self.tp_text.insert(tk.END, f"⏰ [{time_str}] {tp_type}\n", "subtitle")
            self.tp_text.insert(tk.END, f"   {desc}\n\n", "content")

        # 添加相位标签
        self.tp_text.tag_configure("subtitle", font=('Microsoft YaHei', 10, 'bold'),
                                  foreground=COLOR_ACCENT)
        self.tp_text.tag_configure("content", font=('Microsoft YaHei', 9),
                                  foreground=COLOR_TEXT)

        if not turning_points:
            self.tp_text.insert(tk.END, "暂无转折点数据", "content")

        self.tp_text.config(state=tk.DISABLED)

    def _show_stage_detail(self, event):
        """显示阶段详情"""
        selection = self.stages_tree.selection()
        if not selection:
            return

        item = selection[0]
        values = self.stages_tree.item(item, "values")
        if not values:
            return

        # 查找完整数据
        stages = self.current_results.get("evolution", {}).get("stages", [])
        stage_idx = self.stages_tree.index(item)
        if stage_idx >= len(stages):
            return

        stage = stages[stage_idx]

        # 弹出详情窗口
        detail_win = tk.Toplevel(self)
        detail_win.title(f"阶段详情 - {stage.get('stage_name', '')}")
        detail_win.geometry("600x500")
        detail_win.transient(self)

        text = scrolledtext.ScrolledText(detail_win, wrap=tk.WORD, padx=15, pady=15,
                                        font=('Microsoft YaHei', 10))
        text.pack(fill=tk.BOTH, expand=True)

        text.tag_configure("title", font=('Microsoft YaHei', 14, 'bold'),
                          foreground=COLOR_PRIMARY)
        text.tag_configure("subtitle", font=('Microsoft YaHei', 11, 'bold'),
                          foreground=COLOR_ACCENT)
        text.tag_configure("content", font=('Microsoft YaHei', 10))

        text.insert(tk.END, f"{stage.get('stage_name', '阶段')}\n\n", "title")
        text.insert(tk.END, "时间范围：", "subtitle")
        text.insert(tk.END, f"{stage.get('time_range', '')}\n", "content")
        text.insert(tk.END, "对应相位：", "subtitle")
        text.insert(tk.END, f"{stage.get('phase', '')}\n\n", "content")

        text.insert(tk.END, "环境外显趋势：", "subtitle")
        text.insert(tk.END, f"{stage.get('Upsilon_E_trend', '')}\n", "content")
        text.insert(tk.END, "外求变化趋势：", "subtitle")
        text.insert(tk.END, f"{stage.get('Upsilon_H_trend', '')}\n", "content")
        text.insert(tk.END, "内求变化趋势：", "subtitle")
        text.insert(tk.END, f"{stage.get('I_H_trend', '')}\n", "content")
        text.insert(tk.END, "极性（人对环境）：", "subtitle")
        text.insert(tk.END, f"{stage.get('Y_HE', '')}\n\n", "content")

        text.insert(tk.END, "阶段描述：\n", "subtitle")
        text.insert(tk.END, f"{stage.get('description', '')}\n\n", "content")

        key_events = stage.get('key_events', [])
        if key_events:
            text.insert(tk.END, "关键事件：\n", "subtitle")
            if isinstance(key_events, list):
                for ke in key_events:
                    text.insert(tk.END, f"  • {ke}\n", "content")
            else:
                text.insert(tk.END, f"  {key_events}\n", "content")

        text.config(state=tk.DISABLED)

    def _update_simulation_tab(self, data: Dict):
        """更新数值模拟选项卡"""
        self.simulation_data = data

        # 清除占位符
        if hasattr(self, 'fig_placeholder') and self.fig_placeholder.winfo_exists():
            self.fig_placeholder.pack_forget()

        # 自动显示第一个图
        self._show_figure("trajectory")

    def _show_figure(self, fig_type: str):
        """显示图表"""
        if not self.simulation_data:
            messagebox.showinfo("提示", "请先运行数值模拟")
            return

        trajectory = self.simulation_data.get('trajectory', {})
        stats = self.simulation_data.get('stats', {})
        params = self.simulation_data.get('params', None)

        if not trajectory:
            messagebox.showwarning("警告", "模拟数据为空")
            return

        # 清除现有图表
        if self.current_canvas:
            self.current_canvas.get_tk_widget().destroy()
        if self.current_toolbar:
            self.current_toolbar.destroy()
        if hasattr(self, 'fig_placeholder') and self.fig_placeholder.winfo_exists():
            self.fig_placeholder.pack_forget()

        # 生成图表
        try:
            if fig_type == "trajectory":
                fig = viz.plot_evolution_trajectory(trajectory, params)
            elif fig_type == "phase_space":
                fig = viz.plot_phase_space(trajectory, params)
            elif fig_type == "stats":
                fig = viz.plot_phase_statistics(stats)
            elif fig_type == "energy":
                fig = viz.plot_energy_distribution(trajectory, params)
            else:
                return
        except Exception as e:
            messagebox.showerror("错误", f"生成图表失败：\n{str(e)}")
            return

        # 嵌入到界面
        self.current_canvas = FigureCanvasTkAgg(fig, master=self.fig_frame)
        self.current_canvas.draw()
        self.current_canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)

        self.current_toolbar = NavigationToolbar2Tk(self.current_canvas, self.fig_frame)
        self.current_toolbar.update()

        # 保存当前figure
        self.current_figures = [(fig_type, fig)]

    def _update_conclusion_tab(self, data: Dict):
        """更新结论选项卡"""
        self.conclusion_text.config(state=tk.NORMAL)
        self.conclusion_text.delete("1.0", tk.END)

        # 标题
        self.conclusion_text.insert(tk.END, "═══════════════════════════════════\n", "title")
        self.conclusion_text.insert(tk.END, "        事件演化分析结论\n", "title")
        self.conclusion_text.insert(tk.END, "═══════════════════════════════════\n\n", "title")

        # 总体描述
        summary = data.get('summary', '')
        self.conclusion_text.insert(tk.END, "【一、事件演化总体描述】\n", "subtitle")
        self.conclusion_text.insert(tk.END, f"{summary}\n\n", "content")

        # 关键因素
        key_factors = data.get('key_factors', [])
        if key_factors:
            self.conclusion_text.insert(tk.END, "【二、关键影响因素】\n", "subtitle")
            if isinstance(key_factors, list):
                for i, factor in enumerate(key_factors, 1):
                    if isinstance(factor, dict):
                        self.conclusion_text.insert(tk.END, f"{i}. {factor.get('factor', '')}\n", "content")
                        self.conclusion_text.insert(tk.END, f"   影响：{factor.get('impact', '')}\n", "content")
                        wisdom = factor.get('dao_wisdom', '')
                        if wisdom:
                            self.conclusion_text.insert(tk.END, f"   道德经智慧：{wisdom}\n", "quote")
                    else:
                        self.conclusion_text.insert(tk.END, f"{i}. {factor}\n", "content")
                    self.conclusion_text.insert(tk.END, "\n")
            else:
                self.conclusion_text.insert(tk.END, f"{key_factors}\n\n", "content")

        # 破局之道
        breakthrough = data.get('breakthrough', {})
        if breakthrough:
            self.conclusion_text.insert(tk.END, "【三、破局之道（基于道德经智慧）】\n", "subtitle")
            title = breakthrough.get('title', '')
            content = breakthrough.get('content', '')
            math_meaning = breakthrough.get('mathematical_meaning', '')

            if title:
                self.conclusion_text.insert(tk.END, f"{title}\n", "content")
            self.conclusion_text.insert(tk.END, f"{content}\n", "content")
            if math_meaning:
                self.conclusion_text.insert(tk.END, f"\n💡 数学含义：{math_meaning}\n", "quote")
            self.conclusion_text.insert(tk.END, "\n")

        # 建议
        recommendations = data.get('recommendations', [])
        if recommendations:
            self.conclusion_text.insert(tk.END, "【四、行动建议】\n", "subtitle")
            if isinstance(recommendations, list):
                for i, rec in enumerate(recommendations, 1):
                    if isinstance(rec, dict):
                        action = rec.get('action', '')
                        reason = rec.get('reason', '')
                        effect = rec.get('expected_effect', '')
                        self.conclusion_text.insert(tk.END, f"{i}. {action}\n", "content")
                        self.conclusion_text.insert(tk.END, f"   理由：{reason}\n", "content")
                        self.conclusion_text.insert(tk.END, f"   预期效果：{effect}\n\n", "content")
                    else:
                        self.conclusion_text.insert(tk.END, f"{i}. {rec}\n\n", "content")
            else:
                self.conclusion_text.insert(tk.END, f"{recommendations}\n\n", "content")

        # 道德经原文
        dao_quote = data.get('dao_quote', '')
        if dao_quote:
            self.conclusion_text.insert(tk.END, "【五、道德经原文】\n", "subtitle")
            self.conclusion_text.insert(tk.END, f"『 {dao_quote} 』\n", "quote")

        # 底部
        self.conclusion_text.insert(tk.END, "\n" + "─" * 40 + "\n", "content")
        self.conclusion_text.insert(tk.END, f"生成时间：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n", "content")
        self.conclusion_text.insert(tk.END, f"分析引擎：DeepSeek Chat ({APP_VERSION})\n", "content")

        self.conclusion_text.config(state=tk.DISABLED)

    # ==================== 其他功能 ====================

    def _export_report(self):
        """导出分析报告"""
        if not self.current_results:
            messagebox.showinfo("提示", "暂无分析结果可导出")
            return

        filepath = filedialog.asksaveasfilename(
            defaultextension=".md",
            filetypes=[("Markdown文件", "*.md"), ("文本文件", "*.txt"), ("JSON文件", "*.json")],
            initialfile=f"事件分析报告_{datetime.now().strftime('%Y%m%d_%H%M%S')}.md"
        )

        if not filepath:
            return

        try:
            if filepath.endswith('.json'):
                with open(filepath, 'w', encoding='utf-8') as f:
                    json.dump(self.current_results, f, ensure_ascii=False, indent=2)
            else:
                report = self._generate_text_report()
                with open(filepath, 'w', encoding='utf-8') as f:
                    f.write(report)

            messagebox.showinfo("成功", f"报告已导出到：\n{filepath}")
        except Exception as e:
            messagebox.showerror("错误", f"导出失败：\n{str(e)}")

    def _generate_text_report(self) -> str:
        """生成文本报告"""
        lines = []
        lines.append("# 道德经闭环系统 - 事件演化分析报告\n")
        lines.append(f"**生成时间**：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
        lines.append(f"**分析工具**：道德经闭环系统 v{APP_VERSION}\n\n")
        lines.append("---\n\n")

        # 事件描述
        event_desc = self.event_text.get("1.0", tk.END).strip()
        lines.append("## 一、事件描述\n\n")
        lines.append(f"{event_desc}\n\n")

        # 要素识别
        identify = self.current_results.get("identify", {})
        if identify:
            lines.append("## 二、要素识别\n\n")
            lines.append(f"### 系统定义\n")
            lines.append(f"- **环境子系统**：{identify.get('environment', '')}\n")
            lines.append(f"- **人的子系统**：{identify.get('human', '')}\n")
            lines.append(f"- **时间范围**：{identify.get('time_range', '')}\n")
            lines.append(f"- **初始相位**：{identify.get('initial_phase', '')}\n\n")

            lines.append("### 变量定义\n\n")
            lines.append("| 变量 | 初始值 | 判断依据 |\n")
            lines.append("|------|--------|----------|\n")
            for key, info in identify.get('variables', {}).items():
                lines.append(f"| {key} | {info.get('value', '')} | {info.get('reason', '')} |\n")

            lines.append("\n### 系统参数\n\n")
            lines.append("| 参数 | 值 | 判断依据 |\n")
            lines.append("|------|----|----------|\n")
            for key, info in identify.get('parameters', {}).items():
                lines.append(f"| {key} | {info.get('value', '')} | {info.get('reason', '')} |\n")
            lines.append("\n")

        # 演化推理
        evolution = self.current_results.get("evolution", {})
        if evolution:
            lines.append("## 三、演化推理\n\n")
            lines.append("### 演化阶段\n\n")
            for i, stage in enumerate(evolution.get('stages', []), 1):
                lines.append(f"#### 阶段{i}：{stage.get('stage_name', '')}\n\n")
                lines.append(f"- **时间范围**：{stage.get('time_range', '')}\n")
                lines.append(f"- **对应相位**：{stage.get('phase', '')}\n")
                lines.append(f"- **环境外显趋势**：{stage.get('Upsilon_E_trend', '')}\n")
                lines.append(f"- **外求趋势**：{stage.get('Upsilon_H_trend', '')}\n")
                lines.append(f"- **极性**：{stage.get('Y_HE', '')}\n")
                lines.append(f"- **描述**：{stage.get('description', '')}\n\n")

            turning_points = evolution.get('turning_points', [])
            if turning_points:
                lines.append("### 关键转折点\n\n")
                for tp in turning_points:
                    lines.append(f"- **[{tp.get('time', '')}] {tp.get('type', '')}**：{tp.get('description', '')}\n")
                lines.append("\n")

        # 模拟摘要
        sim = self.current_results.get("simulation", {})
        if sim:
            lines.append("## 四、数值模拟摘要\n\n")
            stats = sim.get('stats', {})
            lines.append("### 六相分布统计\n\n")
            lines.append("| 相位 | 步数 | 占比 |\n")
            lines.append("|------|------|------|\n")
            total = sum(stats.values()) if stats else 1
            for phase, count in stats.items():
                lines.append(f"| {phase.value} | {count} | {count/total*100:.1f}% |\n")
            lines.append("\n")

        # 结论
        conclusion = self.current_results.get("conclusion", {})
        if conclusion:
            lines.append("## 五、分析结论\n\n")
            lines.append("### 事件演化总体描述\n\n")
            lines.append(f"{conclusion.get('summary', '')}\n\n")

            key_factors = conclusion.get('key_factors', [])
            if key_factors:
                lines.append("### 关键影响因素\n\n")
                for factor in key_factors:
                    if isinstance(factor, dict):
                        lines.append(f"- **{factor.get('factor', '')}**：{factor.get('impact', '')}\n")
                        if factor.get('dao_wisdom'):
                            lines.append(f"  - 道德经智慧：{factor.get('dao_wisdom', '')}\n")
                lines.append("\n")

            breakthrough = conclusion.get('breakthrough', {})
            if breakthrough:
                lines.append("### 破局之道\n\n")
                lines.append(f"{breakthrough.get('content', '')}\n\n")
                if breakthrough.get('mathematical_meaning'):
                    lines.append(f"> 数学含义：{breakthrough.get('mathematical_meaning', '')}\n\n")

            recommendations = conclusion.get('recommendations', [])
            if recommendations:
                lines.append("### 行动建议\n\n")
                for i, rec in enumerate(recommendations, 1):
                    if isinstance(rec, dict):
                        lines.append(f"{i}. **{rec.get('action', '')}**\n")
                        lines.append(f"   - 理由：{rec.get('reason', '')}\n")
                        lines.append(f"   - 预期效果：{rec.get('expected_effect', '')}\n")
                lines.append("\n")

            dao_quote = conclusion.get('dao_quote', '')
            if dao_quote:
                lines.append("### 道德经原文\n\n")
                lines.append(f"> 『 {dao_quote} 』\n\n")

        lines.append("---\n\n")
        lines.append('*本报告由道德经闭环系统自动生成，基于《道德经》"环境—人"闭环共生系统数学模型。*\n')

        return "".join(lines)

    def _save_figure(self):
        """保存图表"""
        if not self.current_figures:
            messagebox.showinfo("提示", "暂无图表可保存")
            return

        filepath = filedialog.asksaveasfilename(
            defaultextension=".png",
            filetypes=[("PNG图片", "*.png"), ("JPEG图片", "*.jpg"), ("SVG矢量图", "*.svg")],
            initialfile=f"演化图_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
        )

        if not filepath:
            return

        try:
            fig_type, fig = self.current_figures[0]
            viz.save_figure(fig, filepath, dpi=200)
            messagebox.showinfo("成功", f"图表已保存到：\n{filepath}")
        except Exception as e:
            messagebox.showerror("错误", f"保存失败：\n{str(e)}")

    def _show_about(self):
        """显示关于对话框"""
        about_win = tk.Toplevel(self)
        about_win.title("关于")
        about_win.geometry("450x350")
        about_win.resizable(False, False)
        about_win.transient(self)

        frame = ttk.Frame(about_win, padding=30)
        frame.pack(fill=tk.BOTH, expand=True)

        ttk.Label(frame, text="☰ 道德经闭环系统", font=('Microsoft YaHei', 18, 'bold'),
                 foreground=COLOR_PRIMARY).pack(pady=(20, 5))
        ttk.Label(frame, text=f"事件演化分析工具 v{APP_VERSION}",
                 font=('Microsoft YaHei', 11)).pack(pady=5)

        info_text = ('基于《道德经》"环境—人"闭环共生系统数学模型\n\n'
                     "功能：\n"
                     "• 事件要素识别与定义\n"
                     "• 六相循环演化推理\n"
                     "• 数值模拟与可视化\n"
                     "• 道德经智慧破局分析\n\n"
                     "大模型：DeepSeek Chat")
        ttk.Label(frame, text=info_text, justify=tk.LEFT,
                 font=('Microsoft YaHei', 9)).pack(pady=10)

        ttk.Button(frame, text="确定", command=about_win.destroy).pack(pady=10)

    def _show_model_info(self):
        """显示模型说明"""
        info_win = tk.Toplevel(self)
        info_win.title("模型说明")
        info_win.geometry("600x600")
        info_win.transient(self)

        text = scrolledtext.ScrolledText(info_win, wrap=tk.WORD, padx=15, pady=15,
                                        font=('Microsoft YaHei', 10))
        text.pack(fill=tk.BOTH, expand=True)

        text.tag_configure("title", font=('Microsoft YaHei', 14, 'bold'),
                          foreground=COLOR_PRIMARY)
        text.tag_configure("subtitle", font=('Microsoft YaHei', 11, 'bold'),
                          foreground=COLOR_ACCENT)

        text.insert(tk.END, "道德经闭环共生系统 - 数学模型说明\n\n", "title")

        text.insert(tk.END, "【核心概念】\n", "subtitle")
        text.insert(tk.END, "本系统基于《道德经》哲学思想，将人与环境视为一个闭环共生系统。\n")
        text.insert(tk.END, '环境通过"外显之欲"影响人，人通过"外求之欲"影响环境，形成循环。\n\n')

        text.insert(tk.END, "【变量定义】\n", "subtitle")
        text.insert(tk.END, "• Υ_E(t)：环境外显（正=顺境，负=逆境）\n")
        text.insert(tk.END, "• I_E(t)：环境内因（黑箱，不可预测）\n")
        text.insert(tk.END, "• Υ_H(t)：人的外求（[0, C_H]，向外索取的欲望）\n")
        text.insert(tk.END, "• I_H(t)：人的内求（[0, C_H]，向内修持的力量）\n")
        text.insert(tk.END, "• C_H：总能量常数（I_H + Υ_H = C_H）\n")
        text.insert(tk.END, "• Θ_E：承载力阈值（判断阴阳转化的临界点）\n\n")

        text.insert(tk.END, "【动力学方程】\n", "subtitle")
        text.insert(tk.END, "dΥ_H/dt = k · Υ_E(t) - γ · Υ_H(t)\n")
        text.insert(tk.END, "dI_H/dt = -k · Υ_E(t) + γ · Υ_H(t)\n")
        text.insert(tk.END, "dΥ_E/dt = f(I_E(t)) + m · Y_HE(t) · Υ_H(t)\n\n")

        text.insert(tk.END, "【极性判定】\n", "subtitle")
        text.insert(tk.END, "Y_HE = +1（阳/建设性），当 Υ_H ≤ Θ_E\n")
        text.insert(tk.END, "Y_HE = -1（阴/破坏性），当 Υ_H > Θ_E\n\n")

        text.insert(tk.END, "【六相循环】\n", "subtitle")
        text.insert(tk.END, "相I：顺境生欲 — 环境顺境，外求增加\n")
        text.insert(tk.END, "相II：欲极反阴 — 外求越过阈值，转为破坏\n")
        text.insert(tk.END, "相III：环境衰损 — 环境恶化\n")
        text.insert(tk.END, "相IV：逼返内求 — 环境逆境，外求减少\n")
        text.insert(tk.END, "相V：环境喘息 — 破坏停止，环境复苏\n")
        text.insert(tk.END, "相VI：重返顺境 — 闭环重启\n\n")

        text.insert(tk.END, "【破局之道】\n", "subtitle")
        text.insert(tk.END, "通过最大化内求、最小化外求，斩断破坏性回路：\n")
        text.insert(tk.END, "• Υ_H → ε（极小），I_H → C_H（极大）\n")
        text.insert(tk.END, '• 即《道德经》所说的"无为而无不为"\n')

        text.config(state=tk.DISABLED)

    def _on_exit(self):
        """退出程序"""
        if messagebox.askokcancel("退出", "确定要退出程序吗？"):
            self.destroy()


class SimulationConfigDialog(tk.Toplevel):
    """自定义参数分析配置对话框"""

    def __init__(self, parent, event_description="", prefill_variables=None, prefill_parameters=None):
        super().__init__(parent)
        self.title("自定义参数分析")
        self.geometry("580x780")
        self.transient(parent)
        self.grab_set()

        self.result = None

        # 事件描述
        self.event_desc_var = tk.StringVar(value=event_description)

        # 参数变量（默认值）
        self.C_H = tk.DoubleVar(value=10.0)
        self.Theta_E = tk.DoubleVar(value=5.0)
        self.Lambda_plus = tk.DoubleVar(value=10.0)
        self.Lambda_minus = tk.DoubleVar(value=-10.0)
        self.k = tk.DoubleVar(value=0.3)
        self.m = tk.DoubleVar(value=0.2)
        self.gamma = tk.DoubleVar(value=0.1)
        self.alpha_plus = tk.DoubleVar(value=0.5)
        self.alpha_minus = tk.DoubleVar(value=0.5)
        self.T = tk.DoubleVar(value=50.0)
        self.dt = tk.DoubleVar(value=0.1)
        self.Upsilon_E_0 = tk.DoubleVar(value=5.0)
        self.Upsilon_H_0 = tk.DoubleVar(value=3.0)

        # 如果有预填充数据（来自大模型识别结果），填入
        if prefill_variables:
            self._prefill_from_results(prefill_variables, prefill_parameters)

        self._build_ui()

        # 居中
        self.update_idletasks()
        x = parent.winfo_rootx() + (parent.winfo_width() - self.winfo_width()) // 2
        y = parent.winfo_rooty() + (parent.winfo_height() - self.winfo_height()) // 2
        self.geometry(f"+{x}+{y}")

    def _prefill_from_results(self, variables, parameters):
        """从大模型识别结果预填充参数"""
        var_map = {
            'Upsilon_E_0': self.Upsilon_E_0,
            'Upsilon_H_0': self.Upsilon_H_0,
            'C_H': self.C_H,
            'Theta_E': self.Theta_E,
            'Lambda_plus': self.Lambda_plus,
            'Lambda_minus': self.Lambda_minus,
        }
        param_map = {
            'k': self.k,
            'm': self.m,
            'gamma': self.gamma,
            'alpha_plus': self.alpha_plus,
            'alpha_minus': self.alpha_minus,
        }
        for key, var in var_map.items():
            if key in variables:
                val = variables[key]
                # 兼容 dict 和 list 两种格式
                if isinstance(val, dict):
                    val = val.get('value')
                elif isinstance(val, list) and len(val) > 0:
                    val = val[0] if isinstance(val[0], (int, float)) else None
                if val is not None:
                    try:
                        var.set(float(val))
                    except (ValueError, TypeError):
                        pass
        for key, var in param_map.items():
            if key in parameters:
                val = parameters[key]
                if isinstance(val, dict):
                    val = val.get('value')
                elif isinstance(val, list) and len(val) > 0:
                    val = val[0] if isinstance(val[0], (int, float)) else None
                if val is not None:
                    try:
                        var.set(float(val))
                    except (ValueError, TypeError):
                        pass

    def _build_ui(self):
        canvas = tk.Canvas(self)
        scrollbar = ttk.Scrollbar(self, orient="vertical", command=canvas.yview)
        scroll_frame = ttk.Frame(canvas)

        scroll_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )
        canvas.create_window((0, 0), window=scroll_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)

        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        # 内容
        pad = {'padx': 15, 'pady': 5}

        ttk.Label(scroll_frame, text="自定义参数分析", style='SubHeader.TLabel').pack(pady=10)
        ttk.Label(scroll_frame, text="设置参数后，系统将自动完成演化推理、数值模拟和结论生成",
                 foreground="gray", font=('Microsoft YaHei', 9)).pack(pady=(0, 10))

        # 事件描述
        event_frame = ttk.LabelFrame(scroll_frame, text="事件描述", padding=10)
        event_frame.pack(fill=tk.X, **pad)
        event_entry = ttk.Entry(event_frame, textvariable=self.event_desc_var, width=50)
        event_entry.pack(fill=tk.X)
        ttk.Label(event_frame, text="（用于演化推理和结论生成的上下文）",
                 foreground="gray", font=('Microsoft YaHei', 8)).pack(anchor=tk.W)

        # 初始条件
        init_frame = ttk.LabelFrame(scroll_frame, text="初始条件", padding=10)
        init_frame.pack(fill=tk.X, **pad)
        self._add_param(init_frame, "环境外显初始值 Υ_E(0)：", self.Upsilon_E_0)
        self._add_param(init_frame, "人的外求初始值 Υ_H(0)：", self.Upsilon_H_0)

        # 能量与阈值
        energy_frame = ttk.LabelFrame(scroll_frame, text="能量与阈值", padding=10)
        energy_frame.pack(fill=tk.X, **pad)
        self._add_param(energy_frame, "总能量常数 C_H：", self.C_H)
        self._add_param(energy_frame, "承载力阈值 Θ_E：", self.Theta_E)
        self._add_param(energy_frame, "繁荣临界 Λ_+：", self.Lambda_plus)
        self._add_param(energy_frame, "衰败临界 Λ_-：", self.Lambda_minus)

        # 系统参数
        sys_frame = ttk.LabelFrame(scroll_frame, text="系统参数", padding=10)
        sys_frame.pack(fill=tk.X, **pad)
        self._add_param(sys_frame, "感统系数 k：", self.k)
        self._add_param(sys_frame, "环境敏感系数 m：", self.m)
        self._add_param(sys_frame, "修持系数 γ：", self.gamma)
        self._add_param(sys_frame, "繁荣反转系数 α_+：", self.alpha_plus)
        self._add_param(sys_frame, "衰败反转系数 α_-：", self.alpha_minus)

        # 模拟参数
        sim_frame = ttk.LabelFrame(scroll_frame, text="模拟参数", padding=10)
        sim_frame.pack(fill=tk.X, **pad)
        self._add_param(sim_frame, "总模拟时间 T：", self.T)
        self._add_param(sim_frame, "时间步长 dt：", self.dt)

        # 按钮
        btn_frame = ttk.Frame(scroll_frame)
        btn_frame.pack(fill=tk.X, pady=15, padx=15)

        ttk.Button(btn_frame, text="🚀 完整分析（推理+模拟+结论）",
                  command=self._on_full_analysis).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="⚙ 仅数值模拟",
                  command=self._on_sim_only).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="恢复默认", command=self._reset_defaults).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="取消", command=self._on_cancel).pack(side=tk.LEFT, padx=5)

    def _add_param(self, parent, label, var):
        frame = ttk.Frame(parent)
        frame.pack(fill=tk.X, pady=3)
        ttk.Label(frame, text=label, width=25).pack(side=tk.LEFT)
        ttk.Entry(frame, textvariable=var, width=12).pack(side=tk.LEFT)

    def _reset_defaults(self):
        self.C_H.set(10.0)
        self.Theta_E.set(5.0)
        self.Lambda_plus.set(10.0)
        self.Lambda_minus.set(-10.0)
        self.k.set(0.3)
        self.m.set(0.2)
        self.gamma.set(0.1)
        self.alpha_plus.set(0.5)
        self.alpha_minus.set(0.5)
        self.T.set(50.0)
        self.dt.set(0.1)
        self.Upsilon_E_0.set(5.0)
        self.Upsilon_H_0.set(3.0)

    def _validate_and_build_params(self):
        """验证参数并构建参数字典"""
        params_dict = {
            'C_H': self.C_H.get(),
            'Theta_E': self.Theta_E.get(),
            'Lambda_plus': self.Lambda_plus.get(),
            'Lambda_minus': self.Lambda_minus.get(),
            'k': self.k.get(),
            'm': self.m.get(),
            'gamma': self.gamma.get(),
            'alpha_plus': self.alpha_plus.get(),
            'alpha_minus': self.alpha_minus.get(),
            'T': self.T.get(),
            'dt': self.dt.get(),
        }
        Upsilon_E_0 = self.Upsilon_E_0.get()
        Upsilon_H_0 = self.Upsilon_H_0.get()

        # 验证
        if params_dict['C_H'] <= 0:
            raise ValueError("总能量常数必须大于0")
        if params_dict['dt'] <= 0:
            raise ValueError("时间步长必须大于0")
        if not (0 <= Upsilon_H_0 <= params_dict['C_H']):
            raise ValueError("Υ_H(0) 必须在 [0, C_H] 范围内")

        # 构建variables和parameters字典（与大模型输出格式一致）
        variables = {
            'Upsilon_E_0': {'value': Upsilon_E_0, 'reason': '用户自定义'},
            'Upsilon_H_0': {'value': Upsilon_H_0, 'reason': '用户自定义'},
            'I_H_0': {'value': params_dict['C_H'] - Upsilon_H_0, 'reason': '由C_H和Υ_H(0)计算'},
            'C_H': {'value': params_dict['C_H'], 'reason': '用户自定义'},
            'Theta_E': {'value': params_dict['Theta_E'], 'reason': '用户自定义'},
            'Lambda_plus': {'value': params_dict['Lambda_plus'], 'reason': '用户自定义'},
            'Lambda_minus': {'value': params_dict['Lambda_minus'], 'reason': '用户自定义'},
        }
        parameters = {
            'k': {'value': params_dict['k'], 'reason': '用户自定义'},
            'm': {'value': params_dict['m'], 'reason': '用户自定义'},
            'gamma': {'value': params_dict['gamma'], 'reason': '用户自定义'},
            'alpha_plus': {'value': params_dict['alpha_plus'], 'reason': '用户自定义'},
            'alpha_minus': {'value': params_dict['alpha_minus'], 'reason': '用户自定义'},
        }

        event_desc = self.event_desc_var.get().strip()
        if not event_desc:
            event_desc = "自定义参数分析"

        return params_dict, Upsilon_E_0, Upsilon_H_0, variables, parameters, event_desc

    def _on_full_analysis(self):
        """完整分析（推理+模拟+结论）"""
        try:
            params_dict, Upsilon_E_0, Upsilon_H_0, variables, parameters, event_desc = \
                self._validate_and_build_params()
            # result格式: ("full", params_dict, Upsilon_E_0, Upsilon_H_0, variables, parameters, event_desc)
            self.result = ("full", params_dict, Upsilon_E_0, Upsilon_H_0, variables, parameters, event_desc)
            self.destroy()
        except ValueError as e:
            messagebox.showerror("参数错误", str(e), parent=self)

    def _on_sim_only(self):
        """仅数值模拟"""
        try:
            params_dict, Upsilon_E_0, Upsilon_H_0, variables, parameters, event_desc = \
                self._validate_and_build_params()
            # result格式: ("sim_only", params_dict, Upsilon_E_0, Upsilon_H_0)
            self.result = ("sim_only", params_dict, Upsilon_E_0, Upsilon_H_0)
            self.destroy()
        except ValueError as e:
            messagebox.showerror("参数错误", str(e), parent=self)

    def _on_cancel(self):
        self.result = None
        self.destroy()


def main():
    """主函数"""
    app = MainApplication()
    app.mainloop()


if __name__ == "__main__":
    main()
