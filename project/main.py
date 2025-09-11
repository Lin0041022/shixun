import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import os
import sys
import json
import shutil
from PIL import Image, ImageTk
from train_params_window import TrainParamsWindow
from infer_params_window import InferParamsWindow
from data_yaml_window import DataYamlEditorWindow
from model_params_window import ModelParamsWindow
from model_library_window import ModelLibraryWindow
from yaml_handler import YAMLHandler
from login_app import LoginApp  # 导入登录界面
import subprocess
import threading
import time
import cv2
import socket
import struct
import os
try:
    import psutil  # type: ignore
except Exception:
    psutil = None


class MainApp:
    def __init__(self, root, current_user=None):
        self.root = root
        self.current_user = current_user  # 保存当前用户信息
        self.root.title("AI 模型训练与推理平台")
        self.root.geometry("1050x650")
        self.root.configure(bg="#f0f8ff")  # 浅蓝色背景

        # 设置字体样式（更现代）
        self.style = ttk.Style()
        self.style.theme_use('clam')
        self.style.configure("TButton", font=("微软雅黑", 9), padding=5)
        self.style.configure("TLabel", font=("微软雅黑", 10))
        self.style.configure("TFrame", background="#f0f8ff")

        # 数据存储区（用于跨窗口传参）
        self.current_model_path = ""
        self.current_source_file = None  # 用于存储当前源文件路径
        self.current_image = None  # 用于存储当前显示的图片
        self.current_image_photo = None  # 用于存储当前图片的PhotoImage对象
        self.selected_model = "YOLO11"  # 用于存储模型库中选择的模型名称
        # 固定路径：data.yaml 与 predict/train.yaml
        self.data_yaml_path = r"D:\大四上\ultralytics\dataset\data.yaml"#标签数据集地址
        self.infer_yaml_path = r"D:\大四上\ultralytics\cfg\predict.yaml"#推理配置文件地址
        self.train_cfg_path = r"D:\大四上\ultralytics\cfg\train.yaml"#训练配置文件地址
        self.train_config = {}
        self.infer_config = {}
        self.yaml_handler = YAMLHandler()
        # 上面已设置固定 train.yaml 路径
        self.training_proc = None
        self.training_paused = False

        # 视频播放相关变量
        self.video_capture = None
        self.video_playing = False
        self.video_thread = None
        self.current_video_path = None

        # 图像缩放相关变量
        self.source_image_scale = 1.0  # 源文件展示区图像缩放比例
        self.prediction_image_scale = 1.0  # 预测结果展示区图像缩放比例
        self.source_image_original = None  # 源文件展示区原始图像
        self.prediction_image_original = None  # 预测结果展示区原始图像
        self.current_source_photo = None  # 源文件展示区当前PhotoImage对象
        self.current_prediction_photo = None  # 预测结果展示区当前PhotoImage对象
        self.avatar_image = None  # 用户头像图片引用

        # 最近文件列表（最多保存5个）
        self.recent_files_list = []
        self.max_recent_files = 5
        self.load_recent_files()

        # 创建顶部菜单栏
        self.create_menu_bar()

        # 创建主内容区域
        self.create_main_frame()

        # 添加欢迎标签（显示用户名和头像）
        if self.current_user:
            welcome_frame = ttk.Frame(frame)
            welcome_frame.grid(row=0, column=0, columnspan=5, sticky="ew", pady=(0, 10))
            
            # 显示用户名
            welcome_label = ttk.Label(welcome_frame, text=f"欢迎, {self.current_user['username']}!", font=("微软雅黑", 12, "bold"))
            welcome_label.pack(side=tk.LEFT, padx=(0, 10))
            
            # 添加退出登录按钮
            logout_btn = ttk.Button(welcome_frame, text="退出登录", command=self.logout)
            logout_btn.pack(side=tk.RIGHT)

        # 添加欢迎标题
        title_label = ttk.Label(frame, text="AI 模型训练与推理平台", font=("微软雅黑", 16, "bold"))
        title_label.grid(row=1, column=0, columnspan=5, pady=10)

        # 左侧操作面板（文件、模型、数据）
        left_panel = ttk.LabelFrame(frame, text="操作中心", padding=10)
        left_panel.grid(row=2, column=0, padx=10, pady=10, sticky="nsew")

    def create_menu_bar(self):
        """创建顶部菜单栏"""
        menubar = tk.Menu(self.root)
        self.root.config(menu=menubar)

        # 文件菜单
        file_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="文件", menu=file_menu)
        file_menu.add_command(label="打开图片", command=self.open_image, accelerator="Ctrl+O")
        file_menu.add_command(label="打开视频", command=self.open_video, accelerator="Ctrl+V")
        file_menu.add_command(label="打开摄像", command=self.open_camera, accelerator="Ctrl+C")
        file_menu.add_command(label="最近文件", command=self.recent_files)
        file_menu.add_command(label="保存结果", command=self.save_results, accelerator="Ctrl+S")
        file_menu.add_command(label="批量检测", command=self.batch_detect)
        file_menu.add_separator()
        file_menu.add_command(label="退出", command=self.on_exit, accelerator="Ctrl+Q")

        # 模型菜单
        model_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="模型", menu=model_menu)
        model_menu.add_command(label="加载模型", command=self.load_model)
        model_menu.add_command(label="模型库", command=self.model_library)
        model_menu.add_command(label="模型参数", command=self.model_params)

        # 数据菜单
        data_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="数据", menu=data_menu)
        data_menu.add_command(label="加载data.yaml", command=self.load_data_yaml)

        # 训练菜单
        train_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="训练", menu=train_menu)
        train_menu.add_command(label="调整参数", command=self.open_train_params)  # 👈 调用训练参数窗口
        train_menu.add_command(label="开始", command=self.start_training)         # 👈 开始训练
        train_menu.add_command(label="暂停", command=self.pause_training)
        train_menu.add_command(label="停止", command=self.stop_training)

        # 推理菜单
        infer_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="推理", menu=infer_menu)
        infer_menu.add_command(label="调整参数", command=self.open_infer_params)  # 👈 调用推理参数窗口
        infer_menu.add_command(label="开始", command=self.start_inference)        # 👈 开始推理
        infer_menu.add_command(label="暂停", command=self.pause_inference)
        infer_menu.add_command(label="停止", command=self.stop_inference)

        # 关于菜单
        about_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="关于", menu=about_menu)
        about_menu.add_command(label="关于", command=self.show_about)

        # 绑定快捷键
        self.root.bind('<Control-o>', lambda event: self.open_image())
        self.root.bind('<Control-v>', lambda event: self.open_video())
        self.root.bind('<Control-c>', lambda event: self.open_camera())
        self.root.bind('<Control-s>', lambda event: self.save_results())
        self.root.bind('<Control-q>', lambda event: self.on_exit())

    def create_main_frame(self):
        """创建主界面框架"""
        frame = ttk.Frame(self.root, padding="20")
        frame.grid(row=0, column=0, sticky="nsew")

        # 配置网格权重
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        # frame.columnconfigure(0, weight=1)
        # frame.rowconfigure(0, weight=1)
        frame.columnconfigure(0, weight=0, minsize=150)  # 操作中心
        frame.columnconfigure(1, weight=1)                # 源文件展示
        frame.columnconfigure(2, weight=1)                # 预测结果展示
        frame.columnconfigure(3, weight=0, minsize=150)  # 模型与数据
        frame.columnconfigure(4, weight=0, minsize=120)  # 训练与推理控制
        frame.rowconfigure(2, weight=1)                  # 主内容行可拉伸

        # 添加欢迎标签（显示用户名和头像）
        if self.current_user:
            welcome_frame = ttk.Frame(frame)
            welcome_frame.grid(row=0, column=0, columnspan=5, sticky="ew", pady=(0, 10))
            
            # 显示用户头像
            self.avatar_canvas = tk.Canvas(welcome_frame, width=30, height=30, bg='white', highlightthickness=1)
            self.avatar_canvas.pack(side=tk.LEFT, padx=(0, 10))
            
            # 加载用户头像
            self.load_user_avatar()
            
            # 显示用户名
            welcome_label = ttk.Label(welcome_frame, text=f"欢迎, {self.current_user['username']}!", font=("微软雅黑", 12, "bold"))
            welcome_label.pack(side=tk.LEFT, padx=(0, 10))
            
            # 添加退出登录按钮
            logout_btn = ttk.Button(welcome_frame, text="退出登录", command=self.logout)
            logout_btn.pack(side=tk.RIGHT)

        # 添加欢迎标题
        title_label = ttk.Label(frame, text="AI 模型训练与推理平台", font=("微软雅黑", 16, "bold"))
        title_label.grid(row=1, column=0, columnspan=5, pady=10)

        # 左侧操作面板（文件、模型、数据）
        left_panel = ttk.LabelFrame(frame, text="操作中心", padding=10)
        left_panel.grid(row=2, column=0, padx=10, pady=10, sticky="nsew")
        left_panel.columnconfigure(0, weight=1)  # 让按钮水平拉伸

        # 文件操作按钮
        ttk.Button(left_panel, text="打开图片", command=self.open_image).grid(row=0, column=0, padx=5, pady=5, sticky="ew")
        ttk.Button(left_panel, text="打开视频", command=self.open_video).grid(row=1, column=0, padx=5, pady=5, sticky="ew")
        ttk.Button(left_panel, text="打开摄像", command=self.open_camera).grid(row=2, column=0, padx=5, pady=5, sticky="ew")
        ttk.Button(left_panel, text="最近文件", command=self.recent_files).grid(row=3, column=0, padx=5, pady=5, sticky="ew")
        ttk.Button(left_panel, text="保存结果", command=self.save_results).grid(row=4, column=0, padx=5, pady=5, sticky="ew")
        ttk.Button(left_panel, text="批量检测", command=self.batch_detect).grid(row=5, column=0, padx=5, pady=5, sticky="ew")
        ttk.Button(left_panel, text="退出", command=self.on_exit).grid(row=6, column=0, padx=5, pady=5, sticky="ew")

        # 新增：源文件展示区域
        source_display_frame = ttk.LabelFrame(frame, text="源文件展示\n图片/视频/摄像头", padding=10)
        source_display_frame.grid(row=2, column=1, padx=10, pady=10, sticky="nsew")
        # 创建Canvas用于显示图片
        self.source_canvas = tk.Canvas(source_display_frame, bg="white")
        self.source_canvas.pack(expand=True, fill=tk.BOTH)
        # 添加提示文本
        self.source_canvas.create_text(
            100, 50, 
            text="暂无内容", 
            fill="gray", 
            tags="placeholder"
        )

        # 新增：预测结果文件展示区域
        prediction_display_frame = ttk.LabelFrame(frame, text="预测结果文件展示\n图片/视频/摄像头", padding=10)
        prediction_display_frame.grid(row=2, column=2, padx=10, pady=10, sticky="nsew")
        # 创建Canvas用于显示预测结果图片
        self.prediction_canvas = tk.Canvas(prediction_display_frame, bg="white")
        self.prediction_canvas.pack(expand=True, fill=tk.BOTH)
        # 添加提示文本
        self.prediction_canvas.create_text(
            100, 50, 
            text="暂无内容", 
            fill="gray", 
            tags="placeholder"
        )
        self.current_prediction_image = None  # 用于存储当前显示的预测图片
        self.current_prediction_photo = None  # 用于存储当前预测图片的PhotoImage对象

        # 中间面板（模型、数据）
        center_panel = ttk.LabelFrame(frame, text="模型与数据", padding=10)
        center_panel.grid(row=2, column=3, padx=10, pady=10, sticky="nsew")

        ttk.Button(center_panel, text="加载模型", command=self.load_model).grid(row=0, column=0, padx=5, pady=5, sticky="ew")
        ttk.Button(center_panel, text="模型库", command=self.model_library).grid(row=1, column=0, padx=5, pady=5, sticky="ew")
        ttk.Button(center_panel, text="模型参数", command=self.model_params).grid(row=2, column=0, padx=5, pady=5, sticky="ew")
        ttk.Button(center_panel, text="加载data.yaml", command=self.load_data_yaml).grid(row=3, column=0, padx=5, pady=5, sticky="ew")

        # 右侧面板（训练与推理控制）
        right_panel = ttk.LabelFrame(frame, text="训练与推理控制", padding=10)
        right_panel.grid(row=2, column=4, padx=10, pady=10, sticky="nsew")

        # 训练控制
        ttk.Label(right_panel, text="训练").grid(row=0, column=0, padx=5, pady=5, sticky="w")
        ttk.Button(right_panel, text="调整参数", command=self.open_train_params).grid(row=1, column=0, padx=5, pady=5, sticky="ew")
        ttk.Button(right_panel, text="开始", command=self.start_training).grid(row=2, column=0, padx=5, pady=5, sticky="ew")
        ttk.Button(right_panel, text="暂停", command=self.pause_training).grid(row=3, column=0, padx=5, pady=5, sticky="ew")
        ttk.Button(right_panel, text="停止", command=self.stop_training).grid(row=4, column=0, padx=5, pady=5, sticky="ew")

        # 推理控制
        ttk.Label(right_panel, text="推理").grid(row=5, column=0, padx=5, pady=10, sticky="w")
        ttk.Button(right_panel, text="调整参数", command=self.open_infer_params).grid(row=6, column=0, padx=5, pady=5, sticky="ew")
        ttk.Button(right_panel, text="开始", command=self.start_inference).grid(row=7, column=0, padx=5, pady=5, sticky="ew")
        ttk.Button(right_panel, text="暂停", command=self.pause_inference).grid(row=8, column=0, padx=5, pady=5, sticky="ew")
        ttk.Button(right_panel, text="停止", command=self.stop_inference).grid(row=9, column=0, padx=5, pady=5, sticky="ew")

        # 状态显示标签
        self.status_label = ttk.Label(frame, text="就绪", foreground="green")
        self.status_label.grid(row=3, column=0, columnspan=5, pady=10)
        
    def logout(self):
        """退出登录"""
        # 隐藏主窗口
        self.root.withdraw()
        
        # 创建新的登录窗口
        login_root = tk.Toplevel()
        login_app = LoginApp(login_root)
        
        # 绑定登录成功后的回调函数
        def on_login_success():
            login_root.destroy()  # 销毁登录窗口
            self.root.deiconify()  # 显示主窗口
            # 更新用户信息
            self.current_user = login_app.current_user
            # 重新创建主界面以显示欢迎标签
            for widget in self.root.winfo_children():
                widget.destroy()
            self.create_menu_bar()
            self.create_main_frame()
        
        # 重新绑定登录成功事件
        login_app.show_main_menu = on_login_success

    def load_user_avatar(self):
        """加载并显示用户头像"""
        try:
            # 如果用户有头像路径，则加载头像
            if self.current_user and self.current_user.get('avatar_path'):
                avatar_path = self.current_user['avatar_path']
                # 打开头像图片
                image = Image.open(avatar_path)
                # 调整图片大小以适应画布
                image = image.resize((30, 30), Image.LANCZOS)
                # 转换为Tkinter可用的格式
                self.avatar_image = ImageTk.PhotoImage(image)
                # 显示用户头像
                self.avatar_canvas.create_image(15, 15, image=self.avatar_image)
            else:
                # 显示默认头像
                self.avatar_canvas.create_oval(5, 5, 25, 25, fill='#cccccc', outline='#999999')
                self.avatar_canvas.create_text(15, 15, text="头", font=('Arial', 8))
        except Exception as e:
            print(f"加载用户头像失败: {e}")
            # 显示默认头像
            self.avatar_canvas.create_oval(5, 5, 25, 25, fill='#cccccc', outline='#999999')
            self.avatar_canvas.create_text(15, 15, text="头", font=('Arial', 8))

    # ==================== 按钮事件处理 ====================

    def open_image(self):
        """打开图片"""
        file_path = filedialog.askopenfilename(
            title="选择图片",
            filetypes=[("图片文件", "*.png *.jpg *.jpeg *.bmp *.gif"), ("所有文件", "*.*")]
        )
        if not file_path:
            return

        try:
            # 创建raw目录（如果不存在）
            raw_dir = r"D:\大四上\ultralytics\raw"#存放上传的图片或视频
            if not os.path.exists(raw_dir):
                os.makedirs(raw_dir)

            # 生成目标文件路径
            target_path = os.path.join(raw_dir, os.path.basename(file_path))

            # 复制文件到raw目录
            shutil.copy2(file_path, target_path)

            # 更新当前源文件路径
            self.current_source_file = target_path

            # 在源文件展示模块中显示图片
            self.display_image_on_canvas(target_path)
            
            # 添加到最近文件列表
            self.add_to_recent_files(file_path)
            
            # 更新predict.yaml中的source属性为上传文件的目标路径
            try:
                if os.path.exists(self.infer_yaml_path):
                    self.yaml_handler.update_yaml(self.infer_yaml_path, {"source": target_path})
                else:
                    messagebox.showwarning("警告", f"未找到推理配置文件: {self.infer_yaml_path}")
            except Exception as e:
                messagebox.showerror("错误", f"更新推理配置文件失败: {e}")

            messagebox.showinfo("提示", f"图片已保存至: {target_path}")
        except Exception as e:
            messagebox.showerror("错误", f"保存图片失败: {e}")

    def open_video(self):
        """打开视频"""
        file_path = filedialog.askopenfilename(
            title="选择视频",
            filetypes=[("视频文件", "*.mp4 *.avi *.mov *.mkv"), ("所有文件", "*.*")]
        )
        if not file_path:
            return

        try:
            # 创建raw目录（如果不存在）
            raw_dir = r"D:\大四上\ultralytics\raw"#存放上传的图片或视频
            if not os.path.exists(raw_dir):
                os.makedirs(raw_dir)

            # 生成目标文件路径
            target_path = os.path.join(raw_dir, os.path.basename(file_path))
            
            # 复制文件到raw目录
            shutil.copy2(file_path, target_path)
            
            # 更新当前源文件路径
            self.current_source_file = target_path
            
            # 在源文件展示模块中显示视频的第一帧或缩略图
            self.display_video_frame(target_path)
            
            # 添加到最近文件列表
            self.add_to_recent_files(file_path)
            
            # 更新predict.yaml中的source属性为上传文件的目标路径
            try:
                if os.path.exists(self.infer_yaml_path):
                    self.yaml_handler.update_yaml(self.infer_yaml_path, {"source": target_path})
                else:
                    messagebox.showwarning("警告", f"未找到推理配置文件: {self.infer_yaml_path}")
            except Exception as e:
                messagebox.showerror("错误", f"更新推理配置文件失败: {e}")
            
            messagebox.showinfo("提示", f"视频已保存至: {target_path}")
        except Exception as e:
            messagebox.showerror("错误", f"保存视频失败: {e}")

    def open_camera(self):
        """打开摄像头"""
        messagebox.showinfo("提示", "正在启动摄像头...（模拟）")

    def display_video_frame(self, video_path):
        """显示视频的第一帧"""
        try:
            # 清除Canvas上的所有内容
            self.source_canvas.delete("placeholder")
            self.source_canvas.delete("image")
            
            # 使用OpenCV读取视频的第一帧
            cap = cv2.VideoCapture(video_path)
            ret, frame = cap.read()
            
            if ret:
                # 转换颜色空间 BGR to RGB
                frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                
                # 获取Canvas的尺寸
                self.source_canvas.update_idletasks()
                canvas_width = self.source_canvas.winfo_width()
                canvas_height = self.source_canvas.winfo_height()
                
                # 如果Canvas尺寸为0（初始状态），使用默认尺寸
                if canvas_width <= 1 or canvas_height <= 1:
                    canvas_width = 300
                    canvas_height = 200
                
                # 转换为PIL图像
                image = Image.fromarray(frame)
                img_width, img_height = image.size
                
                # 计算缩放比例，保持纵横比
                scale_w = canvas_width / img_width
                scale_h = canvas_height / img_height
                scale = min(scale_w, scale_h, 1.0)  # 不放大图片，只缩小
                
                # 计算新尺寸
                new_width = int(img_width * scale)
                new_height = int(img_height * scale)
                
                # 调整图片大小
                resized_image = image.resize((new_width, new_height), Image.LANCZOS)
                
                # 转换为PhotoImage
                self.current_image_photo = ImageTk.PhotoImage(resized_image)
                
                # 在Canvas中心显示图片
                x = (canvas_width - new_width) // 2
                y = (canvas_height - new_height) // 2
                self.source_canvas.create_image(x, y, anchor=tk.NW, image=self.current_image_photo, tags="image")
                
                # 添加双击播放视频功能
                self.source_canvas.bind("<Double-Button-1>", lambda e: self.play_video_on_source_canvas(video_path))
                
                # 添加提示文本
                self.source_canvas.create_text(
                    canvas_width // 2,
                    canvas_height - 20,
                    text="双击播放视频",
                    fill="white",
                    tags="placeholder"
                )
            else:
                # 如果无法读取帧，显示提示信息
                self.source_canvas.create_text(
                    self.source_canvas.winfo_width() // 2 or 100,
                    self.source_canvas.winfo_height() // 2 or 50,
                    text="视频文件已加载\n点击推理开始处理",
                    fill="gray",
                    tags="placeholder"
                )
            
            # 释放视频捕获对象
            cap.release()
        except Exception as e:
            # 如果处理失败，显示错误信息
            self.source_canvas.create_text(
                self.source_canvas.winfo_width() // 2 or 100,
                self.source_canvas.winfo_height() // 2 or 50,
                text=f"无法加载视频: {str(e)}",
                fill="red",
                tags="placeholder"
            )

    def add_to_recent_files(self, file_path):
        """将文件添加到最近文件列表"""
        print(f"添加文件到最近列表: {file_path}")
        # 如果文件已经在列表中，先移除它
        if file_path in self.recent_files_list:
            self.recent_files_list.remove(file_path)
            print(f"文件已在列表中，已移除: {file_path}")
        
        # 将文件添加到列表开头
        self.recent_files_list.insert(0, file_path)
        print(f"文件已添加到列表开头: {file_path}")
        
        # 限制列表长度为5
        if len(self.recent_files_list) > self.max_recent_files:
            self.recent_files_list = self.recent_files_list[:self.max_recent_files]
            print(f"列表已截断到最大长度: {self.max_recent_files}")
        
        print(f"当前最近文件列表: {self.recent_files_list}")
        
        # 保存到文件
        self.save_recent_files()

    def save_recent_files(self):
        """保存最近文件列表到文件"""
        try:
            recent_files_file = os.path.join(os.path.dirname(__file__), "recent_files.json")
            print(f"保存最近文件列表到: {recent_files_file}")
            print(f"当前最近文件列表: {self.recent_files_list}")
            with open(recent_files_file, 'w', encoding='utf-8') as f:
                json.dump(self.recent_files_list, f, ensure_ascii=False, indent=2)
            print("最近文件列表保存成功")
        except Exception as e:
            print(f"保存最近文件列表失败: {e}")

    def load_recent_files(self):
        """从文件加载最近文件列表"""
        try:
            recent_files_file = os.path.join(os.path.dirname(__file__), "recent_files.json")
            print(f"尝试加载最近文件列表: {recent_files_file}")
            if os.path.exists(recent_files_file):
                with open(recent_files_file, 'r', encoding='utf-8') as f:
                    loaded_list = json.load(f)
                    print(f"成功加载最近文件列表: {loaded_list}")
                    self.recent_files_list = loaded_list
            else:
                print(f"最近文件列表文件不存在: {recent_files_file}")
        except Exception as e:
            print(f"加载最近文件列表失败: {e}")
            self.recent_files_list = []

    def recent_files(self):
        """查看最近文件"""
        # 创建最近文件窗口
        recent_win = tk.Toplevel(self.root)
        recent_win.title("最近文件")
        recent_win.geometry("600x300")
        recent_win.resizable(True, True)
        
        # 设置窗口图标和样式
        recent_win.configure(bg="#f0f8ff")
        
        # 创建主框架
        main_frame = ttk.Frame(recent_win, padding="10")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # 添加标题
        title_label = ttk.Label(main_frame, text="最近打开的文件", font=("微软雅黑", 12, "bold"))
        title_label.pack(pady=(0, 10))
        
        # 如果没有最近文件
        if not self.recent_files_list:
            no_files_label = ttk.Label(main_frame, text="暂无历史记录", font=("微软雅黑", 10))
            no_files_label.pack(expand=True)
            return
        
        # 创建列表框和滚动条
        list_frame = ttk.Frame(main_frame)
        list_frame.pack(fill=tk.BOTH, expand=True)
        
        # 创建滚动条
        scrollbar = ttk.Scrollbar(list_frame)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        # 创建列表框
        file_listbox = tk.Listbox(
            list_frame, 
            yscrollcommand=scrollbar.set,
            font=("微软雅黑", 9),
            selectbackground="#4a90e2",
            selectforeground="white",
            activestyle="none",
            relief="flat",
            borderwidth=1
        )
        file_listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        
        # 配置滚动条
        scrollbar.config(command=file_listbox.yview)
        
        # 限制显示最近文件数量为最多5个
        display_files = self.recent_files_list[:5]
        
        # 添加文件到列表框
        self.file_path_map = []  # 用于存储列表项索引对应的完整文件路径
        for i, file_path in enumerate(display_files):
            # 只显示文件名和部分路径
            filename = os.path.basename(file_path)
            dirname = os.path.dirname(file_path)
            display_text = f"{filename} - {dirname}"
            if len(display_text) > 60:
                display_text = f"{filename} - {dirname[:50]}..."
            file_listbox.insert(tk.END, display_text)
            self.file_path_map.append(file_path)  # 存储完整路径到映射列表
        
        # 双击文件事件处理
        def on_file_double_click(event):
            selection = file_listbox.curselection()
            if selection:
                index = selection[0]
                # 从映射列表中获取文件路径
                file_path = self.file_path_map[index]
                # 加载文件
                self.load_recent_file(file_path)
                # 关闭窗口
                recent_win.destroy()
        
        # 绑定双击事件
        file_listbox.bind("<Double-Button-1>", on_file_double_click)
        
        # 添加按钮框架
        button_frame = ttk.Frame(main_frame)
        button_frame.pack(fill=tk.X, pady=(10, 0))
        
        # 添加清除按钮
        def clear_recent_files():
            if messagebox.askyesno("确认", "确定要清除最近文件记录吗？"):
                self.recent_files_list.clear()
                self.save_recent_files()
                file_listbox.delete(0, tk.END)
                no_files_label = ttk.Label(main_frame, text="暂无历史记录", font=("微软雅黑", 10))
                no_files_label.pack(expand=True)
        
        clear_button = ttk.Button(button_frame, text="清除记录", command=clear_recent_files)
        clear_button.pack(side=tk.LEFT, padx=(0, 10))
        
        # 添加关闭按钮
        close_button = ttk.Button(button_frame, text="关闭", command=recent_win.destroy)
        close_button.pack(side=tk.RIGHT)

    def load_recent_file(self, file_path):
        """加载最近文件到源文件展示区"""
        if not os.path.exists(file_path):
            messagebox.showerror("错误", f"文件不存在: {file_path}")
            # 从最近文件列表中移除不存在的文件
            if file_path in self.recent_files_list:
                self.recent_files_list.remove(file_path)
                self.save_recent_files()
            return
        
        try:
            # 根据文件扩展名判断文件类型
            ext = os.path.splitext(file_path)[1].lower()
            
            # 复制文件到raw目录
            raw_dir = r"D:\大四上\ultralytics\raw"#存放上传的图片或视频
            if not os.path.exists(raw_dir):
                os.makedirs(raw_dir)
            
            target_path = os.path.join(raw_dir, os.path.basename(file_path))
            
            # 复制文件
            shutil.copy2(file_path, target_path)
            
            # 更新当前源文件路径
            self.current_source_file = target_path
            
            # 根据文件类型显示
            if ext in ['.png', '.jpg', '.jpeg', '.bmp', '.gif']:
                # 显示图片
                self.display_image_on_canvas(target_path)
            else:
                # 显示视频的第一帧
                self.display_video_frame(target_path)
            
            messagebox.showinfo("提示", f"文件已加载: {target_path}")
        except Exception as e:
            messagebox.showerror("错误", f"加载文件失败: {e}")

    def save_results(self):
        """保存结果 - 通过socket发送到服务器"""
        # 创建新线程执行保存操作，避免阻塞UI
        threading.Thread(target=self._send_results_via_socket, daemon=True).start()
        
    def _send_results_via_socket(self):
        """通过socket发送预测结果到服务器"""
        try:
            # 预测结果目录
            results_dir = r"D:\大四上\ultralytics\results\predict"
            
            # 检查目录是否存在
            if not os.path.exists(results_dir):
                messagebox.showerror("错误", "预测结果目录不存在")
                return
                
            # 获取目录中的所有文件
            files = os.listdir(results_dir)
            if not files:
                messagebox.showwarning("警告", "预测结果目录为空")
                return
                
            # 连接服务器
            client_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            client_socket.connect(('localhost', 9999))
            
            # 发送每个文件
            for filename in files:
                file_path = os.path.join(results_dir, filename)
                
                # 检查是否为文件
                if not os.path.isfile(file_path):
                    continue
                    
                # 获取文件大小
                file_size = os.path.getsize(file_path)
                
                # 发送文件名长度
                filename_bytes = filename.encode('utf-8')
                client_socket.send(struct.pack('!I', len(filename_bytes)))
                
                # 发送文件名
                client_socket.send(filename_bytes)
                
                # 发送文件大小
                client_socket.send(struct.pack('!Q', file_size))
                
                # 发送文件内容
                with open(file_path, 'rb') as f:
                    while True:
                        chunk = f.read(4096)
                        if not chunk:
                            break
                        client_socket.send(chunk)
                        
            client_socket.close()
            messagebox.showinfo("发送成功", f"已成功发送 {len(files)} 个文件到服务器")
            
        except ConnectionRefusedError:
            messagebox.showerror("连接错误", "无法连接到服务器，请确保服务器已启动")
        except Exception as e:
            messagebox.showerror("发送失败", f"发送文件时出错: {str(e)}")

    def batch_detect(self):
        """批量检测"""
        # 选择文件夹
        folder_path = filedialog.askdirectory(title="选择批量检测文件夹")
        if not folder_path:
            return
        
        try:
            # 更新predict.yaml中的source属性为选择的文件夹路径
            if os.path.exists(self.infer_yaml_path):
                self.yaml_handler.update_yaml(self.infer_yaml_path, {"source": folder_path})
                messagebox.showinfo("批量检测", f"已设置批量检测文件夹:\n{folder_path}\n\n现在可以开始推理了。")
            else:
                messagebox.showwarning("警告", f"未找到推理配置文件: {self.infer_yaml_path}")
        except Exception as e:
            messagebox.showerror("错误", f"更新推理配置文件失败: {e}")

    def load_model(self):
        """加载模型：恢复为从文件管理器选择，并写入 predict.yaml 的 model 键"""
        file_path = filedialog.askopenfilename(
            title="选择模型文件",
            filetypes=[("模型文件", "*.pt *.pth *.onnx"), ("所有文件", "*.*")]
        )
        if not file_path:
            return
        self.current_model_path = file_path
        # 将选择的模型路径写入 predict.yaml 的 model 字段
        try:
            if not os.path.exists(self.infer_yaml_path):
                messagebox.showwarning("警告", f"未找到 predict.yaml: {self.infer_yaml_path}")
            else:
                self.yaml_handler.update_yaml(self.infer_yaml_path, {"model": file_path})
        except Exception as e:
            messagebox.showerror("错误", f"更新 predict.yaml 失败: {e}")
            return
        messagebox.showinfo("加载成功", f"模型已加载: {file_path}\n已写入: {self.infer_yaml_path} 的 model 字段")

    def model_library(self):
        """模型库"""
        ModelLibraryWindow(self.root, self.infer_yaml_path)

    def model_params(self):
        """模型参数设置：固定使用 predict.yaml"""
        ModelParamsWindow(self.root, self.infer_yaml_path)

    def load_data_yaml(self):
        """加载data.yaml：打开data.yaml编辑窗口"""
        # 打开data.yaml编辑窗口
        DataYamlEditorWindow(self.root, self.data_yaml_path)

    def open_train_params(self):
        """打开训练参数设置窗口"""
        # 👇 调用独立的训练参数窗口，并传递数据
        TrainParamsWindow(self.root, self.train_config, self.data_yaml_path)

    def start_training(self):
        """开始训练"""
        if self.training_proc and self.training_proc.poll() is None:
            messagebox.showinfo("提示", "训练已在进行中")
            return
        # 确保固定的 train.yaml 存在
        if not os.path.exists(self.train_cfg_path):
            alt = r"D:\大四上\ultralytics\cfg\train.yaml"
            if os.path.exists(alt):
                self.train_cfg_path = alt
        if not os.path.exists(self.train_cfg_path):
            messagebox.showwarning("提示", f"未找到训练配置: {self.train_cfg_path}")
            return

        # 打开训练日志窗口
        log_win = tk.Toplevel(self.root)
        log_win.title("训练日志")
        log_win.geometry("800x480")
        text = tk.Text(log_win, wrap="word")
        text.pack(fill=tk.BOTH, expand=True)
        self.train_log_window = log_win
        self.train_log_text = text

        # 在 uv 创建的 venv 中优先使用 yolo 可执行文件；若不存在则回退到 python -m ultralytics
        project_root = os.path.dirname(os.path.dirname(__file__))
        venv_yolo = os.path.join(project_root, ".venv", "Scripts", "yolo.exe")
        if os.path.exists(venv_yolo):
            cmd = [venv_yolo, "cfg=cfg/train.yaml"]
        else:
            venv_python = os.path.join(project_root, ".venv", "Scripts", "python.exe")
            python_exec = venv_python if os.path.exists(venv_python) else sys.executable
            cmd = [python_exec, "-m", "ultralytics", "cfg=cfg/train.yaml"]

        def run():
            try:
                creationflags = 0
                if os.name == "nt":
                    creationflags = subprocess.CREATE_NEW_PROCESS_GROUP  # type: ignore[attr-defined]
                env = os.environ.copy()
                env["PYTHONIOENCODING"] = "utf-8"
                self.training_proc = subprocess.Popen(
                    cmd,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.STDOUT,
                    text=True,
                    encoding="utf-8",
                    errors="ignore",
                    creationflags=creationflags,
                    cwd=os.path.dirname(os.path.dirname(__file__)),
                    env=env
                )
                self.status_label.config(text="训练进行中...", foreground="orange")
                assert self.training_proc.stdout is not None
                for line in self.training_proc.stdout:
                    s = line.rstrip()
                    try:
                        self.train_log_text.insert(tk.END, s + "\n")
                        self.train_log_text.see(tk.END)
                    except Exception:
                        pass
                    if "epoch" in s.lower():
                        self.status_label.config(text=s[:80])
                rc = self.training_proc.wait()
                if rc == 0:
                    self.status_label.config(text="训练完成", foreground="green")
                else:
                    self.status_label.config(text=f"训练退出({rc})", foreground="red")
            except FileNotFoundError:
                messagebox.showerror("错误", "未找到 .venv\\Scripts\\yolo.exe 或 ultralytics 模块，请确认 .venv 已创建并安装")
                self.status_label.config(text="训练失败", foreground="red")
            except Exception as e:
                messagebox.showerror("错误", str(e))
                self.status_label.config(text="训练失败", foreground="red")

        threading.Thread(target=run, daemon=True).start()

    def pause_training(self):
        """暂停训练"""
        if not self.training_proc or self.training_proc.poll() is not None:
            messagebox.showinfo("提示", "当前没有进行中的训练")
            return
        if not psutil:
            messagebox.showwarning("提示", "暂停功能需要安装 psutil: pip install psutil")
            return
        p = psutil.Process(self.training_proc.pid)
        try:
            if not self.training_paused:
                p.suspend()
                self.training_paused = True
                self.status_label.config(text="训练已暂停", foreground="gray")
            else:
                p.resume()
                self.training_paused = False
                self.status_label.config(text="训练继续", foreground="orange")
        except Exception as e:
            messagebox.showerror("错误", f"暂停/继续失败: {e}")

    def stop_training(self):
        """停止训练"""
        if not self.training_proc or self.training_proc.poll() is not None:
            messagebox.showinfo("提示", "当前没有进行中的训练")
            return
        try:
            if psutil:
                p = psutil.Process(self.training_proc.pid)
                for child in p.children(recursive=True):
                    child.terminate()
                p.terminate()
            else:
                self.training_proc.terminate()
            self.status_label.config(text="训练已停止", foreground="red")
        except Exception as e:
            messagebox.showerror("错误", f"停止失败: {e}")

    def open_infer_params(self):
        """打开推理参数设置窗口"""
        # 👇 调用独立的推理参数窗口，并传递数据
        InferParamsWindow(self.root, self.infer_config, self.data_yaml_path)

    def start_inference(self):
        """开始推理"""
        # 打开推理日志窗口，方式与训练一致
        log_win = tk.Toplevel(self.root)
        log_win.title("推理日志")
        log_win.geometry("800x420")
        text = tk.Text(log_win, wrap="word")
        text.pack(fill=tk.BOTH, expand=True)
        self.infer_log_window = log_win
        self.infer_log_text = text

        # 在 uv 创建的 venv 中优先使用 yolo 可执行文件；否则回退到 python -m ultralytics
        project_root = os.path.dirname(os.path.dirname(__file__))
        venv_yolo = os.path.join(project_root, ".venv", "Scripts", "yolo.exe")
        # 用户要求：直接使用配置文件路径作为命令参数（predict.yaml）
        if os.path.exists(venv_yolo):
            cmd = [venv_yolo, "cfg=cfg/predict.yaml"]
        else:
            venv_python = os.path.join(project_root, ".venv", "Scripts", "python.exe")
            python_exec = venv_python if os.path.exists(venv_python) else sys.executable
            # 回退到模块运行，同样传入配置文件路径
            cmd = [python_exec, "-m", "ultralytics", "cfg=cfg/predict.yaml"]

        def run():
            try:
                creationflags = 0
                if os.name == "nt":
                    creationflags = subprocess.CREATE_NEW_PROCESS_GROUP  # type: ignore[attr-defined]
                env = os.environ.copy()
                env["PYTHONIOENCODING"] = "utf-8"
                proc = subprocess.Popen(
                    cmd,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.STDOUT,
                    text=True,
                    encoding="utf-8",
                    errors="ignore",
                    cwd=project_root,
                    creationflags=creationflags,
                    env=env
                )
                assert proc.stdout is not None
                self.status_label.config(text="推理进行中...", foreground="orange")
                for line in proc.stdout:
                    s = line.rstrip()
                    try:
                        self.infer_log_text.insert(tk.END, s + "\n")
                        self.infer_log_text.see(tk.END)
                    except Exception:
                        pass
                    self.status_label.config(text=s[:80])
                rc = proc.wait()
                if rc == 0:
                    self.status_label.config(text="推理完成", foreground="green")
                    # 推理完成后，显示预测结果文件
                    self.display_prediction_result()
                    # 如果是视频文件，自动播放
                    self.auto_play_prediction_video()
                else:
                    self.status_label.config(text=f"推理退出({rc})", foreground="red")
            except FileNotFoundError:
                self.status_label.config(text="未找到 .venv\\Scripts\\yolo.exe 或 ultralytics 模块", foreground="red")
            except Exception as e:
                self.status_label.config(text=f"推理启动失败: {e}", foreground="red")

        threading.Thread(target=run, daemon=True).start()

    def auto_play_prediction_video(self):
        """自动播放预测结果中的视频文件"""
        try:
            # 预测结果目录
            results_dir = r"D:\大四上\ultralytics\results\predict"
            
            # 检查目录是否存在
            if not os.path.exists(results_dir):
                return
            
            # 如果没有当前源文件，播放所有视频文件中的第一个
            if not self.current_source_file or not os.path.exists(self.current_source_file):
                # 获取目录中的所有视频文件
                files = []
                for file in os.listdir(results_dir):
                    if file.lower().endswith(('.mp4', '.avi', '.mov', '.mkv')):
                        files.append(file)
                
                # 如果有视频文件，自动播放第一个
                if files:
                    files.sort()
                    first_video = files[0]
                    video_path = os.path.join(results_dir, first_video)
                    self.play_video_on_prediction_canvas(video_path)
            else:
                # 获取当前源文件的文件名（不含扩展名）
                source_filename = os.path.splitext(os.path.basename(self.current_source_file))[0]
                
                # 查找与源文件同名的预测视频文件
                matching_videos = []
                for file in os.listdir(results_dir):
                    # 获取预测结果文件名（不含扩展名）
                    result_filename = os.path.splitext(file)[0]
                    # 精确匹配或子串匹配
                    if (result_filename == source_filename or 
                        result_filename.startswith(source_filename + '_') or 
                        result_filename.endswith('_' + source_filename) or
                        source_filename.startswith(result_filename + '_') or
                        source_filename.endswith('_' + result_filename)):
                        if file.lower().endswith(('.mp4', '.avi', '.mov', '.mkv')):
                            matching_videos.append(file)
                
                # 如果没有匹配的视频文件，播放所有视频文件中的第一个
                if not matching_videos:
                    # 获取目录中的所有视频文件
                    files = []
                    for file in os.listdir(results_dir):
                        if file.lower().endswith(('.mp4', '.avi', '.mov', '.mkv')):
                            files.append(file)
                    
                    # 如果有视频文件，自动播放第一个
                    if files:
                        files.sort()
                        first_video = files[0]
                        video_path = os.path.join(results_dir, first_video)
                        self.play_video_on_prediction_canvas(video_path)
                else:
                    # 播放匹配视频中的第一个
                    matching_videos.sort()
                    first_video = matching_videos[0]
                    video_path = os.path.join(results_dir, first_video)
                    self.play_video_on_prediction_canvas(video_path)
        except Exception as e:
            print(f"自动播放视频失败: {e}")

    def pause_inference(self):
        """暂停推理"""
        messagebox.showinfo("暂停", "推理已暂停")

    def stop_inference(self):
        """停止推理"""
        messagebox.showinfo("停止", "推理已停止")

    def display_prediction_result(self):
        """显示预测结果文件"""
        try:
            # 预测结果目录
            results_dir = r"D:\大四上\ultralytics\results\predict"
            
            # 检查目录是否存在
            if not os.path.exists(results_dir):
                self.prediction_canvas.delete("placeholder")
                self.prediction_canvas.delete("image")
                self.prediction_canvas.create_text(
                    self.prediction_canvas.winfo_width() // 2 or 100,
                    self.prediction_canvas.winfo_height() // 2 or 50,
                    text="结果目录不存在",
                    fill="red",
                    tags="placeholder"
                )
                return
            
            # 如果没有当前源文件，显示所有文件中的第一个
            if not self.current_source_file or not os.path.exists(self.current_source_file):
                # 获取目录中的所有文件
                files = []
                for file in os.listdir(results_dir):
                    if file.lower().endswith(('.png', '.jpg', '.jpeg', '.bmp', '.gif', '.mp4', '.avi', '.mov', '.mkv')):
                        files.append(file)
                
                # 如果没有文件
                if not files:
                    self.prediction_canvas.delete("placeholder")
                    self.prediction_canvas.delete("image")
                    self.prediction_canvas.create_text(
                        self.prediction_canvas.winfo_width() // 2 or 100,
                        self.prediction_canvas.winfo_height() // 2 or 50,
                        text="无预测结果",
                        fill="gray",
                        tags="placeholder"
                    )
                    return
                
                # 选择第一个文件（按字母顺序排序）
                files.sort()
                first_file = files[0]
                file_path = os.path.join(results_dir, first_file)
            else:
                # 获取当前源文件的文件名（不含扩展名）
                source_filename = os.path.splitext(os.path.basename(self.current_source_file))[0]
                
                # 查找与源文件同名的预测结果文件
                matching_files = []
                for file in os.listdir(results_dir):
                    # 获取预测结果文件名（不含扩展名）
                    result_filename = os.path.splitext(file)[0]
                    # 精确匹配或子串匹配
                    if (result_filename == source_filename or 
                        result_filename.startswith(source_filename + '_') or 
                        result_filename.endswith('_' + source_filename) or
                        source_filename.startswith(result_filename + '_') or
                        source_filename.endswith('_' + result_filename)):
                        if file.lower().endswith(('.png', '.jpg', '.jpeg', '.bmp', '.gif', '.mp4', '.avi', '.mov', '.mkv')):
                            matching_files.append(file)
                
                # 如果没有匹配的文件，显示所有文件中的第一个
                if not matching_files:
                    # 获取目录中的所有文件
                    files = []
                    for file in os.listdir(results_dir):
                        if file.lower().endswith(('.png', '.jpg', '.jpeg', '.bmp', '.gif', '.mp4', '.avi', '.mov', '.mkv')):
                            files.append(file)
                    
                    # 如果没有文件
                    if not files:
                        self.prediction_canvas.delete("placeholder")
                        self.prediction_canvas.delete("image")
                        self.prediction_canvas.create_text(
                            self.prediction_canvas.winfo_width() // 2 or 100,
                            self.prediction_canvas.winfo_height() // 2 or 50,
                            text="无预测结果",
                            fill="gray",
                            tags="placeholder"
                        )
                        return
                    
                    # 选择第一个文件（按字母顺序排序）
                    files.sort()
                    first_file = files[0]
                    file_path = os.path.join(results_dir, first_file)
                else:
                    # 选择匹配文件中的第一个
                    matching_files.sort()
                    first_file = matching_files[0]
                    file_path = os.path.join(results_dir, first_file)
            
            # 根据文件类型显示
            if first_file.lower().endswith(('.png', '.jpg', '.jpeg', '.bmp', '.gif')):
                # 显示图片
                self.display_image_on_prediction_canvas(file_path)
            else:
                # 显示视频文件信息
                self.display_video_info_on_prediction_canvas(file_path)
        except Exception as e:
            self.prediction_canvas.delete("placeholder")
            self.prediction_canvas.delete("image")
            self.prediction_canvas.create_text(
                self.prediction_canvas.winfo_width() // 2 or 100,
                self.prediction_canvas.winfo_height() // 2 or 50,
                text=f"显示结果失败: {str(e)}",
                fill="red",
                tags="placeholder"
            )

    def auto_play_prediction_video(self):
        """自动播放预测结果中的视频文件"""
        try:
            # 预测结果目录
            results_dir = r"D:\大四上\ultralytics\results\predict"
            
            # 检查目录是否存在
            if not os.path.exists(results_dir):
                return
            
            # 如果没有当前源文件，播放所有视频文件中的第一个
            if not self.current_source_file or not os.path.exists(self.current_source_file):
                # 获取目录中的所有视频文件
                files = []
                for file in os.listdir(results_dir):
                    if file.lower().endswith(('.mp4', '.avi', '.mov', '.mkv')):
                        files.append(file)
                
                # 如果有视频文件，自动播放第一个
                if files:
                    files.sort()
                    first_video = files[0]
                    video_path = os.path.join(results_dir, first_video)
                    self.play_video_on_prediction_canvas(video_path)
            else:
                # 获取当前源文件的文件名（不含扩展名）
                source_filename = os.path.splitext(os.path.basename(self.current_source_file))[0]
                
                # 查找与源文件同名的预测视频文件
                matching_videos = []
                for file in os.listdir(results_dir):
                    # 获取预测结果文件名（不含扩展名）
                    result_filename = os.path.splitext(file)[0]
                    # 精确匹配或子串匹配
                    if (result_filename == source_filename or 
                        result_filename.startswith(source_filename + '_') or 
                        result_filename.endswith('_' + source_filename) or
                        source_filename.startswith(result_filename + '_') or
                        source_filename.endswith('_' + result_filename)):
                        if file.lower().endswith(('.mp4', '.avi', '.mov', '.mkv')):
                            matching_videos.append(file)
                
                # 如果没有匹配的视频文件，播放所有视频文件中的第一个
                if not matching_videos:
                    # 获取目录中的所有视频文件
                    files = []
                    for file in os.listdir(results_dir):
                        if file.lower().endswith(('.mp4', '.avi', '.mov', '.mkv')):
                            files.append(file)
                    
                    # 如果有视频文件，自动播放第一个
                    if files:
                        files.sort()
                        first_video = files[0]
                        video_path = os.path.join(results_dir, first_video)
                        self.play_video_on_prediction_canvas(video_path)
                else:
                    # 播放匹配视频中的第一个
                    matching_videos.sort()
                    first_video = matching_videos[0]
                    video_path = os.path.join(results_dir, first_video)
                    self.play_video_on_prediction_canvas(video_path)
        except Exception as e:
            print(f"自动播放视频失败: {e}")

    def display_image_on_prediction_canvas(self, image_path):
        """在预测结果Canvas中显示图片"""
        # 清除Canvas上的所有内容
        self.prediction_canvas.delete("placeholder")
        self.prediction_canvas.delete("image")
        
        # 打开并调整图片大小以适应Canvas
        try:
            image = Image.open(image_path)
            
            # 保存原始图像用于缩放
            self.prediction_image_original = image
            
            # 获取Canvas的尺寸
            self.prediction_canvas.update_idletasks()  # 确保获取到正确的尺寸
            canvas_width = self.prediction_canvas.winfo_width()
            canvas_height = self.prediction_canvas.winfo_height()
            
            # 如果Canvas尺寸为0（初始状态），使用默认尺寸
            if canvas_width <= 1 or canvas_height <= 1:
                canvas_width = 300
                canvas_height = 200
            
            # 计算图片缩放比例，保持纵横比
            img_width, img_height = image.size
            scale_w = canvas_width / img_width
            scale_h = canvas_height / img_height
            scale = min(scale_w, scale_h, 1.0)  # 不放大图片，只缩小
            
            # 设置初始缩放比例
            self.prediction_image_scale = scale
            
            # 计算新尺寸
            new_width = int(img_width * scale)
            new_height = int(img_height * scale)
            
            # 调整图片大小
            resized_image = image.resize((new_width, new_height), Image.LANCZOS)
            
            # 转换为PhotoImage
            self.current_prediction_photo = ImageTk.PhotoImage(resized_image)
            
            # 在Canvas中心显示图片
            x = (canvas_width - new_width) // 2
            y = (canvas_height - new_height) // 2
            self.prediction_canvas.create_image(x, y, anchor=tk.NW, image=self.current_prediction_photo, tags="image")
            
            # 保存引用以防止被垃圾回收
            self.current_prediction_image = image
            
            # 绑定鼠标滚轮事件用于缩放
            self.prediction_canvas.bind("<MouseWheel>", self._on_prediction_canvas_mousewheel)
            self.prediction_canvas.bind("<Button-4>", self._on_prediction_canvas_mousewheel)
            self.prediction_canvas.bind("<Button-5>", self._on_prediction_canvas_mousewheel)
        except Exception as e:
            # 如果加载图片失败，显示错误信息
            self.prediction_canvas.create_text(
                self.prediction_canvas.winfo_width() // 2 or 100,
                self.prediction_canvas.winfo_height() // 2 or 50,
                text=f"无法加载图片: {str(e)}",
                fill="red",
                tags="placeholder"
            )

    def display_video_info_on_prediction_canvas(self, video_path):
        """在预测结果Canvas中显示视频信息"""
        # 清除Canvas上的所有内容
        self.prediction_canvas.delete("placeholder")
        self.prediction_canvas.delete("image")
        
        try:
            # 使用OpenCV读取视频的第一帧
            cap = cv2.VideoCapture(video_path)
            ret, frame = cap.read()
            
            # 获取Canvas的尺寸
            self.prediction_canvas.update_idletasks()
            canvas_width = self.prediction_canvas.winfo_width()
            canvas_height = self.prediction_canvas.winfo_height()
            
            # 如果Canvas尺寸为0（初始状态），使用默认尺寸
            if canvas_width <= 1 or canvas_height <= 1:
                canvas_width = 300
                canvas_height = 200
            
            if ret:
                # 转换颜色空间 BGR to RGB
                frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                
                # 转换为PIL图像
                image = Image.fromarray(frame)
                img_width, img_height = image.size
                
                # 计算缩放比例，保持纵横比
                scale_w = canvas_width / img_width
                scale_h = canvas_height / img_height
                scale = min(scale_w, scale_h, 1.0)  # 不放大图片，只缩小
                
                # 计算新尺寸
                new_width = int(img_width * scale)
                new_height = int(img_height * scale)
                
                # 调整图片大小
                resized_image = image.resize((new_width, new_height), Image.LANCZOS)
                
                # 转换为PhotoImage
                self.current_image_photo = ImageTk.PhotoImage(resized_image)
                
                # 在Canvas中心显示图片
                x = (canvas_width - new_width) // 2
                y = (canvas_height - new_height) // 2
                self.prediction_canvas.create_image(x, y, anchor=tk.NW, image=self.current_image_photo, tags="image")
                
                # 添加双击播放视频功能
                self.prediction_canvas.bind("<Double-Button-1>", lambda e: self.play_video_on_prediction_canvas(video_path))
                
                # 添加提示文本
                self.prediction_canvas.create_text(
                    canvas_width // 2,
                    canvas_height - 20,
                    text="双击播放视频",
                    fill="white",
                    tags="placeholder"
                )
            else:
                # 显示提示信息
                self.prediction_canvas.create_text(
                    canvas_width // 2,
                    canvas_height // 2,
                    text="视频预测已完成\n文件保存在结果目录中",
                    fill="gray",
                    tags="placeholder"
                )
            
            # 释放视频捕获对象
            cap.release()
        except Exception as e:
            # 如果处理失败，显示错误信息
            self.prediction_canvas.create_text(
                canvas_width // 2 or 100,
                canvas_height // 2 or 50,
                text=f"无法显示视频信息: {str(e)}",
                fill="red",
                tags="placeholder"
            )

    def display_image_on_canvas(self, image_path):
        """在Canvas中显示图片"""
        # 清除Canvas上的所有内容
        self.source_canvas.delete("placeholder")
        self.source_canvas.delete("image")
        
        # 打开并调整图片大小以适应Canvas
        try:
            image = Image.open(image_path)
            
            # 保存原始图像用于缩放
            self.source_image_original = image
            
            # 获取Canvas的尺寸
            self.source_canvas.update_idletasks()  # 确保获取到正确的尺寸
            canvas_width = self.source_canvas.winfo_width()
            canvas_height = self.source_canvas.winfo_height()
            
            # 如果Canvas尺寸为0（初始状态），使用默认尺寸
            if canvas_width <= 1 or canvas_height <= 1:
                canvas_width = 300
                canvas_height = 200
            
            # 计算图片缩放比例，保持纵横比
            img_width, img_height = image.size
            scale_w = canvas_width / img_width
            scale_h = canvas_height / img_height
            scale = min(scale_w, scale_h, 1.0)  # 不放大图片，只缩小
            
            # 设置初始缩放比例
            self.source_image_scale = scale
            
            # 计算新尺寸
            new_width = int(img_width * scale)
            new_height = int(img_height * scale)
            
            # 调整图片大小
            resized_image = image.resize((new_width, new_height), Image.LANCZOS)
            
            # 转换为PhotoImage
            self.current_source_photo = ImageTk.PhotoImage(resized_image)
            
            # 在Canvas中心显示图片
            x = (canvas_width - new_width) // 2
            y = (canvas_height - new_height) // 2
            self.source_canvas.create_image(x, y, anchor=tk.NW, image=self.current_source_photo, tags="image")
            
            # 保存引用以防止被垃圾回收
            self.current_image = image
            
            # 绑定鼠标滚轮事件用于缩放
            self.source_canvas.bind("<MouseWheel>", self._on_source_canvas_mousewheel)
            self.source_canvas.bind("<Button-4>", self._on_source_canvas_mousewheel)
            self.source_canvas.bind("<Button-5>", self._on_source_canvas_mousewheel)
        except Exception as e:
            # 如果加载图片失败，显示错误信息
            self.source_canvas.create_text(
                self.source_canvas.winfo_width() // 2 or 100,
                self.source_canvas.winfo_height() // 2 or 50,
                text=f"无法加载图片: {str(e)}",
                fill="red",
                tags="placeholder"
            )

    def play_video_on_source_canvas(self, video_path):
        """在源文件展示区播放视频"""
        # 如果已经在播放视频，先停止
        if self.video_playing:
            self.stop_video_playback()
        
        # 设置当前视频路径
        self.current_video_path = video_path
        
        # 初始化视频捕获
        self.video_capture = cv2.VideoCapture(video_path)
        if not self.video_capture.isOpened():
            messagebox.showerror("错误", "无法打开视频文件")
            return
        
        # 设置播放状态
        self.video_playing = True
        
        # 在新线程中播放视频
        self.video_thread = threading.Thread(target=self._play_video_source, daemon=True)
        self.video_thread.start()

    def _play_video_source(self):
        """在源文件展示区实际播放视频的线程函数"""
        try:
            while self.video_playing and self.video_capture.isOpened():
                ret, frame = self.video_capture.read()
                if not ret:
                    # 视频播放结束，重新开始
                    self.video_capture.set(cv2.CAP_PROP_POS_FRAMES, 0)
                    continue
                
                # 转换颜色空间 BGR to RGB
                frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                
                # 获取Canvas的尺寸
                self.source_canvas.update_idletasks()
                canvas_width = self.source_canvas.winfo_width()
                canvas_height = self.source_canvas.winfo_height()
                
                # 如果Canvas尺寸为0（初始状态），使用默认尺寸
                if canvas_width <= 1 or canvas_height <= 1:
                    canvas_width = 300
                    canvas_height = 200
                
                # 转换为PIL图像
                image = Image.fromarray(frame)
                img_width, img_height = image.size
                
                # 计算缩放比例，保持纵横比
                scale_w = canvas_width / img_width
                scale_h = canvas_height / img_height
                scale = min(scale_w, scale_h, 1.0)  # 不放大图片，只缩小
                
                # 计算新尺寸
                new_width = int(img_width * scale)
                new_height = int(img_height * scale)
                
                # 调整图片大小
                resized_image = image.resize((new_width, new_height), Image.LANCZOS)
                
                # 转换为PhotoImage
                photo = ImageTk.PhotoImage(resized_image)
                
                # 在主线程中更新Canvas
                self.source_canvas.after(0, self._update_source_canvas, photo)
                
                # 控制播放速度（大约30fps）
                time.sleep(1/30)
        except Exception as e:
            self.video_playing = False
            messagebox.showerror("错误", f"播放视频时出错: {str(e)}")
        finally:
            if self.video_capture:
                self.video_capture.release()

    def _update_source_canvas(self, photo):
        """在主线程中更新源文件展示Canvas"""
        # 清除Canvas上的所有内容
        self.source_canvas.delete("placeholder")
        self.source_canvas.delete("image")
        
        # 获取Canvas的尺寸
        canvas_width = self.source_canvas.winfo_width()
        canvas_height = self.source_canvas.winfo_height()
        
        # 如果Canvas尺寸为0（初始状态），使用默认尺寸
        if canvas_width <= 1 or canvas_height <= 1:
            canvas_width = 300
            canvas_height = 200
            
        # 在Canvas中心显示图片
        x = (canvas_width - photo.width()) // 2
        y = (canvas_height - photo.height()) // 2
        self.source_canvas.create_image(x, y, anchor=tk.NW, image=photo, tags="image")
        
        # 保存引用以防止被垃圾回收
        self.current_image_photo = photo

    def play_video_on_prediction_canvas(self, video_path):
        """在预测结果展示区播放视频"""
        # 如果已经在播放视频，先停止
        if self.video_playing:
            self.stop_video_playback()
        
        # 设置当前视频路径
        self.current_video_path = video_path
        
        # 初始化视频捕获
        self.video_capture = cv2.VideoCapture(video_path)
        if not self.video_capture.isOpened():
            messagebox.showerror("错误", "无法打开视频文件")
            return
        
        # 设置播放状态
        self.video_playing = True
        
        # 在新线程中播放视频
        self.video_thread = threading.Thread(target=self._play_video_prediction, daemon=True)
        self.video_thread.start()

    def _play_video_prediction(self):
        """在预测结果展示区实际播放视频的线程函数"""
        try:
            while self.video_playing and self.video_capture.isOpened():
                ret, frame = self.video_capture.read()
                if not ret:
                    # 视频播放结束，重新开始
                    self.video_capture.set(cv2.CAP_PROP_POS_FRAMES, 0)
                    continue
                
                # 转换颜色空间 BGR to RGB
                frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                
                # 获取Canvas的尺寸
                self.prediction_canvas.update_idletasks()
                canvas_width = self.prediction_canvas.winfo_width()
                canvas_height = self.prediction_canvas.winfo_height()
                
                # 如果Canvas尺寸为0（初始状态），使用默认尺寸
                if canvas_width <= 1 or canvas_height <= 1:
                    canvas_width = 300
                    canvas_height = 200
                
                # 转换为PIL图像
                image = Image.fromarray(frame)
                img_width, img_height = image.size
                
                # 计算缩放比例，保持纵横比
                scale_w = canvas_width / img_width
                scale_h = canvas_height / img_height
                scale = min(scale_w, scale_h, 1.0)  # 不放大图片，只缩小
                
                # 计算新尺寸
                new_width = int(img_width * scale)
                new_height = int(img_height * scale)
                
                # 调整图片大小
                resized_image = image.resize((new_width, new_height), Image.LANCZOS)
                
                # 转换为PhotoImage
                photo = ImageTk.PhotoImage(resized_image)
                
                # 在主线程中更新Canvas
                self.prediction_canvas.after(0, self._update_prediction_canvas, photo)
                
                # 控制播放速度（大约30fps）
                time.sleep(1/30)
        except Exception as e:
            self.video_playing = False
            messagebox.showerror("错误", f"播放视频时出错: {str(e)}")
        finally:
            if self.video_capture:
                self.video_capture.release()

    def _update_prediction_canvas(self, photo):
        """在主线程中更新预测结果展示Canvas"""
        # 清除Canvas上的所有内容
        self.prediction_canvas.delete("placeholder")
        self.prediction_canvas.delete("image")
        
        # 获取Canvas的尺寸
        canvas_width = self.prediction_canvas.winfo_width()
        canvas_height = self.prediction_canvas.winfo_height()
        
        # 如果Canvas尺寸为0（初始状态），使用默认尺寸
        if canvas_width <= 1 or canvas_height <= 1:
            canvas_width = 300
            canvas_height = 200
            
        # 在Canvas中心显示图片
        x = (canvas_width - photo.width()) // 2
        y = (canvas_height - photo.height()) // 2
        self.prediction_canvas.create_image(x, y, anchor=tk.NW, image=photo)
        
        # 保存引用以防止被垃圾回收
        self.current_image_photo = photo

    def stop_video_playback(self):
        """停止视频播放"""
        self.video_playing = False
        if self.video_capture:
            self.video_capture.release()
            self.video_capture = None
        if self.video_thread and self.video_thread.is_alive():
            self.video_thread.join(timeout=1)

    def pause_video_playback(self):
        """暂停视频播放"""
        self.video_playing = False

    def show_about(self):
        """关于信息"""
        about_text = f"""
AI 模型训练与推理平台 v1.0
功能：支持模型加载、训练、推理、数据管理

当前YOLO版本: {self.selected_model}
"""
        messagebox.showinfo("关于", about_text)

    def on_exit(self):
        """退出程序"""
        if messagebox.askyesno("确认退出", "是否要退出程序？"):
            self.root.destroy()

    def _on_source_canvas_mousewheel(self, event):
        """处理源文件展示区鼠标滚轮事件用于图像缩放"""
        # Windows系统使用event.delta，Linux/Mac系统使用event.num
        if event.num == 4 or event.delta > 0:
            # 向上滚动，放大图像
            self.source_image_scale *= 1.1
        elif event.num == 5 or event.delta < 0:
            # 向下滚动，缩小图像
            self.source_image_scale /= 1.1
            # 限制最小缩放比例，不能小于0.1
            if self.source_image_scale < 0.1:
                self.source_image_scale = 0.1
        
        # 重新显示缩放后的图像
        self._redraw_source_image()

    def _on_prediction_canvas_mousewheel(self, event):
        """处理预测结果展示区鼠标滚轮事件用于图像缩放"""
        # Windows系统使用event.delta，Linux/Mac系统使用event.num
        if event.num == 4 or event.delta > 0:
            # 向上滚动，放大图像
            self.prediction_image_scale *= 1.1
        elif event.num == 5 or event.delta < 0:
            # 向下滚动，缩小图像
            self.prediction_image_scale /= 1.1
            # 限制最小缩放比例，不能小于0.1
            if self.prediction_image_scale < 0.1:
                self.prediction_image_scale = 0.1
        
        # 重新显示缩放后的图像
        self._redraw_prediction_image()

    def show_about(self):
        """关于信息"""
        about_text = f"""
AI 模型训练与推理平台 v1.0
功能：支持模型加载、训练、推理、数据管理

当前YOLO版本: {self.selected_model}
"""
        messagebox.showinfo("关于", about_text)

    def on_exit(self):
        """退出程序"""
        if messagebox.askyesno("确认退出", "是否要退出程序？"):
            self.root.destroy()

    def _on_source_canvas_mousewheel(self, event):
        """处理源文件展示区鼠标滚轮事件用于图像缩放"""
        # 检查Ctrl键是否被按下以进行缩放
        if event.state & 0x4:  # Ctrl键被按下
            # 获取鼠标位置
            x = self.source_canvas.canvasx(event.x)
            y = self.source_canvas.canvasy(event.y)
            
            # 根据滚动方向调整缩放比例
            if event.delta > 0:  # 向上滚动，放大
                self.source_image_scale *= 1.1
            else:  # 向下滚动，缩小
                self.source_image_scale = max(0.1, self.source_image_scale * 0.9)
            
            # 重新绘制图像
            self._redraw_source_image()
            
    def _on_prediction_canvas_mousewheel(self, event):
        """处理预测结果展示区鼠标滚轮事件用于图像缩放"""
        # 检查Ctrl键是否被按下以进行缩放
        if event.state & 0x4:  # Ctrl键被按下
            # 获取鼠标位置
            x = self.prediction_canvas.canvasx(event.x)
            y = self.prediction_canvas.canvasy(event.y)
            
            # 根据滚动方向调整缩放比例
            if event.delta > 0:  # 向上滚动，放大
                self.prediction_image_scale *= 1.1
            else:  # 向下滚动，缩小
                self.prediction_image_scale = max(0.1, self.prediction_image_scale * 0.9)
            
            # 重新绘制图像
            self._redraw_prediction_image()
            
    def _redraw_source_image(self):
        """重新绘制源文件展示区的图像"""
        if self.source_image_original is None:
            return
            
        try:
            # 清除Canvas上的所有内容
            self.source_canvas.delete("placeholder")
            self.source_canvas.delete("image")
            
            # 获取Canvas的尺寸
            self.source_canvas.update_idletasks()
            canvas_width = self.source_canvas.winfo_width()
            canvas_height = self.source_canvas.winfo_height()
            
            # 如果Canvas尺寸为0（初始状态），使用默认尺寸
            if canvas_width <= 1 or canvas_height <= 1:
                canvas_width = 300
                canvas_height = 200
            
            # 获取原始图像尺寸
            img_width, img_height = self.source_image_original.size
            
            # 计算新尺寸
            new_width = int(img_width * self.source_image_scale)
            new_height = int(img_height * self.source_image_scale)
            
            # 调整图片大小
            resized_image = self.source_image_original.resize((new_width, new_height), Image.LANCZOS)
            
            # 转换为PhotoImage
            self.current_source_photo = ImageTk.PhotoImage(resized_image)
            
            # 在Canvas中心显示图片
            x = (canvas_width - new_width) // 2
            y = (canvas_height - new_height) // 2
            self.source_canvas.create_image(x, y, anchor=tk.NW, image=self.current_source_photo, tags="image")
        except Exception as e:
            print(f"重新绘制源文件图像时出错: {e}")

    def _redraw_prediction_image(self):
        """重新绘制预测结果展示区的图像"""
        if self.prediction_image_original is None:
            return
            
        try:
            # 清除Canvas上的所有内容
            self.prediction_canvas.delete("placeholder")
            self.prediction_canvas.delete("image")
            
            # 获取Canvas的尺寸
            self.prediction_canvas.update_idletasks()
            canvas_width = self.prediction_canvas.winfo_width()
            canvas_height = self.prediction_canvas.winfo_height()
            
            # 如果Canvas尺寸为0（初始状态），使用默认尺寸
            if canvas_width <= 1 or canvas_height <= 1:
                canvas_width = 300
                canvas_height = 200
            
            # 获取原始图像尺寸
            img_width, img_height = self.prediction_image_original.size
            
            # 计算新尺寸
            new_width = int(img_width * self.prediction_image_scale)
            new_height = int(img_height * self.prediction_image_scale)
            
            # 调整图片大小
            resized_image = self.prediction_image_original.resize((new_width, new_height), Image.LANCZOS)
            
            # 转换为PhotoImage
            self.current_prediction_photo = ImageTk.PhotoImage(resized_image)
            
            # 在Canvas中心显示图片
            x = (canvas_width - new_width) // 2
            y = (canvas_height - new_height) // 2
            self.prediction_canvas.create_image(x, y, anchor=tk.NW, image=self.current_prediction_photo, tags="image")
        except Exception as e:
            print(f"重新绘制预测结果图像时出错: {e}")

# ==================== 子窗口类已移至独立文件 ====================
# TrainParamsWindow 和 InferParamsWindow 现在在独立的模块中


# ==================== 启动主程序 ====================

if __name__ == "__main__":
    # 创建根窗口
    root = tk.Tk()
    root.withdraw()  # 先隐藏主窗口
    
    # 创建登录窗口
    login_window = tk.Toplevel()
    login_app = LoginApp(login_window)
    
    # 定义登录成功后的回调函数
    def on_login_success():
        login_window.destroy()  # 销毁登录窗口
        root.deiconify()  # 显示主窗口
        # 启动主应用程序
        app = MainApp(root, login_app.current_user)
    
    # 绑定登录成功事件
    login_app.show_main_menu = on_login_success
    
    # 运行主循环
    root.mainloop()