
    def create_main_frame(self):
        """创建主界面框架."""
        frame = ttk.Frame(self.root, padding="20")
        frame.grid(row=0, column=0, sticky="nsew")

        # 配置网格权重
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        frame.columnconfigure(0, weight=1)  # 左侧操作中心列
        frame.columnconfigure(1, weight=3)  # 源文件展示区域列
        frame.columnconfigure(2, weight=3)  # 预测结果文件展示区域列
        frame.columnconfigure(3, weight=1)  # 中间面板和右侧控制面板列
        frame.rowconfigure(0, weight=1)

        # 添加欢迎标题
        title_label = ttk.Label(frame, text="AI 模型训练与推理平台", font=("微软雅黑", 16, "bold"))
        title_label.grid(row=0, column=0, columnspan=4, pady=10)

        # 左侧操作面板（文件、模型、数据）
        left_panel = ttk.LabelFrame(frame, text="操作中心", padding=10)
        left_panel.grid(row=1, column=0, padx=10, pady=10, sticky="nsew")
        left_panel.columnconfigure(0, weight=1)  # 确保按钮可以垂直居中

        # 文件操作按钮
        for i, text in enumerate([
            "打开图片", "打开视频", "打开摄像头", 
            "最近文件", "保存结果", "批量检测", "退出"
        ]):
            ttk.Button(left_panel, text=text, command=getattr(self, f"on_{text.replace(' ', '_').lower()}")).grid(
                row=i, column=0, padx=5, pady=5, sticky="ew"
            )

        # 中间面板（模型、数据）
        center_panel = ttk.LabelFrame(frame, text="模型与数据", padding=10)
        center_panel.grid(row=1, column=2, padx=10, pady=10, sticky="nsew")


        # 新增：源文件展示区域
        source_display_frame = ttk.LabelFrame(frame, text="源文件展示\n图片/视频/摄像头", padding=10)
        source_display_frame.grid(row=1, column=1, padx=10, pady=10, sticky="nsew")
        source_display_label = ttk.Label(source_display_frame, text="暂无内容", anchor=tk.CENTER)
        source_display_label.pack(expand=True, fill=tk.BOTH)

        # 新增：预测结果文件展示区域
        prediction_display_frame = ttk.LabelFrame(frame, text="预测结果文件展示\n图片/视频/摄像头", padding=10)
        prediction_display_frame.grid(row=1, column=3, padx=10, pady=10, sticky="nsew")
        prediction_display_label = ttk.Label(prediction_display_frame, text="暂无内容", anchor=tk.CENTER)
        prediction_display_label.pack(expand=True, fill=tk.BOTH)
