import tkinter as tk
from tkinter import ttk, messagebox
import os
import json
import yaml
from yaml_handler import YAMLHandler


class TrainParamsWindow:
    """训练参数设置窗口"""
    def __init__(self, parent, config, data_yaml_path=""):
        self.parent = parent
        self.config = config  # 用于存储用户输入的配置
        self.data_yaml_path = data_yaml_path
        self.yaml_handler = YAMLHandler()
        # 固定训练配置文件路径（优先 cfg/train.yaml，其次 cfg/train/train.yaml）
        self.fixed_train_yaml = r"D:\大四上\ultralytics\cfg\train.yaml"
        if not os.path.exists(self.fixed_train_yaml):
            alt_path = r"D:\大四上\ultralytics\cfg\train\train.yaml"
            self.fixed_train_yaml = alt_path if os.path.exists(alt_path) else self.fixed_train_yaml
        
        self.window = tk.Toplevel(parent)
        self.window.title("训练参数设置")
        self.window.geometry("500x600")
        self.window.resizable(True, True)

        # 设置窗口居中
        self.window.transient(parent)
        self.window.grab_set()
        
        # 加载已保存的参数
        self.load_saved_params()

        # 创建表单
        self.create_widgets()
    
    def load_saved_params(self):
        """从文件加载已保存的参数"""
        try:
            if os.path.exists("train_config.json"):
                with open("train_config.json", "r", encoding="utf-8") as f:
                    saved_config = json.load(f)
                    self.config.update(saved_config)
        except Exception as e:
            print(f"加载训练参数时出错: {e}")

    def create_widgets(self):
        # 外层容器
        container = ttk.Frame(self.window, padding="16")
        container.pack(fill=tk.BOTH, expand=True)

        # 顶部：固定读取 train.yaml
        data_frame = ttk.LabelFrame(container, text="训练配置 (固定读取 cfg/train.yaml)", padding=10)
        data_frame.grid(row=0, column=0, columnspan=3, sticky="ew", pady=8)
        data_frame.columnconfigure(1, weight=1)

        ttk.Label(data_frame, text="train.yaml:").grid(row=0, column=0, sticky="w")
        self.data_yaml_var = tk.StringVar(value=self.fixed_train_yaml)
        ttk.Entry(data_frame, textvariable=self.data_yaml_var).grid(row=0, column=1, padx=8, sticky="ew")
        # 取消浏览功能，改为固定路径
        ttk.Button(data_frame, text="加载", command=self.load_data_yaml).grid(row=0, column=2, padx=4)

        # 中部：训练参数两列布局 + 右侧占位框
        params_frame = ttk.LabelFrame(container, text="训练参数", padding=10)
        params_frame.grid(row=1, column=0, columnspan=3, sticky="nsew")
        for c in range(4):
            params_frame.columnconfigure(c, weight=1)
        params_frame.rowconfigure(0, weight=1)

        # 左列
        ttk.Label(params_frame, text="epochs").grid(row=0, column=0, sticky="w", pady=6)
        self.epochs_var = tk.StringVar(value=str(self.config.get("epochs", 300)))
        ttk.Entry(params_frame, textvariable=self.epochs_var, width=10).grid(row=0, column=1, sticky="w")

        ttk.Label(params_frame, text="patience").grid(row=1, column=0, sticky="w", pady=6)
        self.patience_var = tk.StringVar(value=str(self.config.get("patience", 100)))
        ttk.Entry(params_frame, textvariable=self.patience_var, width=10).grid(row=1, column=1, sticky="w")

        ttk.Label(params_frame, text="batch").grid(row=2, column=0, sticky="w", pady=6)
        self.batch_var = tk.StringVar(value=str(self.config.get("batch", 16)))
        ttk.Entry(params_frame, textvariable=self.batch_var, width=10).grid(row=2, column=1, sticky="w")

        ttk.Label(params_frame, text="imgsz").grid(row=3, column=0, sticky="w", pady=6)
        self.imgsz_var = tk.StringVar(value=str(self.config.get("imgsz", 640)))
        ttk.Entry(params_frame, textvariable=self.imgsz_var, width=10).grid(row=3, column=1, sticky="w")

        ttk.Label(params_frame, text="save").grid(row=4, column=0, sticky="w", pady=6)
        self.save_var = tk.BooleanVar(value=bool(self.config.get("save", True)))
        ttk.Checkbutton(params_frame, variable=self.save_var).grid(row=4, column=1, sticky="w")

        # 右列
        ttk.Label(params_frame, text="cache").grid(row=0, column=2, sticky="w", pady=6)
        self.cache_var = tk.BooleanVar(value=bool(self.config.get("cache", False)))
        ttk.Checkbutton(params_frame, variable=self.cache_var).grid(row=0, column=3, sticky="w")

        ttk.Label(params_frame, text="device").grid(row=1, column=2, sticky="w", pady=6)
        self.device_var = tk.StringVar(value=self.config.get("device", ""))
        ttk.Combobox(params_frame, textvariable=self.device_var, values=["", "cpu", "cuda", "0", "1", "2", "3"], state="readonly").grid(row=1, column=3, sticky="w")

        ttk.Label(params_frame, text="workers").grid(row=2, column=2, sticky="w", pady=6)
        self.workers_var = tk.StringVar(value=str(self.config.get("workers", 8)))
        ttk.Entry(params_frame, textvariable=self.workers_var, width=10).grid(row=2, column=3, sticky="w")

        ttk.Label(params_frame, text="project").grid(row=3, column=2, sticky="w", pady=6)
        self.project_var = tk.StringVar(value=self.config.get("project", ""))
        ttk.Entry(params_frame, textvariable=self.project_var, width=14).grid(row=3, column=3, sticky="w")

        ttk.Label(params_frame, text="name").grid(row=4, column=2, sticky="w", pady=6)
        self.name_var = tk.StringVar(value=self.config.get("name", ""))
        ttk.Entry(params_frame, textvariable=self.name_var, width=14).grid(row=4, column=3, sticky="w")

        # 右侧占位框（示意）
        preview = ttk.LabelFrame(params_frame, text="……", padding=10)
        preview.grid(row=0, column=4, rowspan=5, padx=16, sticky="ns")
        ttk.Label(preview, text="预留区域").pack()

        # 底部按钮
        btn_frame = ttk.Frame(container)
        btn_frame.grid(row=2, column=0, columnspan=3, pady=12)
        ttk.Button(btn_frame, text="从train.yaml加载", command=self.load_data_yaml).grid(row=0, column=0, padx=6)
        ttk.Button(btn_frame, text="保存到train.yaml", command=self.save_to_yaml).grid(row=0, column=1, padx=6)
        ttk.Button(btn_frame, text="保存并关闭", command=self.save_and_close).grid(row=0, column=2, padx=6)
        ttk.Button(btn_frame, text="取消", command=self.window.destroy).grid(row=0, column=3, padx=6)

    def browse_data_yaml(self):
        """禁用：固定读取，不再打开文件管理器"""
        messagebox.showinfo("提示", "已固定读取 cfg/train.yaml，不支持浏览选择。")

    def load_data_yaml(self):
        """加载data.yaml文件"""
        yaml_path = self.fixed_train_yaml
        if not yaml_path:
            messagebox.showwarning("警告", "请先选择data.yaml文件！")
            return
        
        try:
            yaml_data = self.yaml_handler.load_yaml(yaml_path)
            if yaml_data:
                # 更新界面中的参数值
                self.update_ui_from_yaml(yaml_data)
                messagebox.showinfo("成功", f"已从 {yaml_path} 加载训练参数")
        except Exception as e:
            messagebox.showerror("错误", f"加载data.yaml时出错: {e}")

    def update_ui_from_yaml(self, yaml_data):
        """从YAML数据更新界面参数"""
        # 与示意图一致的字段
        self.epochs_var.set(str(yaml_data.get("epochs", 300)))
        self.patience_var.set(str(yaml_data.get("patience", 100)))
        self.batch_var.set(str(yaml_data.get("batch", 16)))
        self.imgsz_var.set(str(yaml_data.get("imgsz", 640)))
        self.save_var.set(bool(yaml_data.get("save", True)))

        self.cache_var.set(bool(yaml_data.get("cache", False)))
        self.device_var.set(str(yaml_data.get("device", "")))
        self.workers_var.set(str(yaml_data.get("workers", 8)))
        self.project_var.set(str(yaml_data.get("project", "")))
        self.name_var.set(str(yaml_data.get("name", "")))

    def save_to_yaml(self):
        """保存参数到data.yaml文件"""
        yaml_path = self.fixed_train_yaml
        if not yaml_path:
            messagebox.showwarning("警告", "请先选择data.yaml文件！")
            return
        
        try:
            # 仅更新界面涉及到的键，其他键保持不变
            updates = {k: v for k, v in self.get_current_params().items() if v is not None and v != ""}
            # 合并更新
            ok = self.yaml_handler.update_yaml(yaml_path, updates)
            if ok:
                messagebox.showinfo("成功", f"已更新 {len(updates)} 个训练参数到 {yaml_path}")
            else:
                messagebox.showerror("错误", f"更新 {yaml_path} 失败")
        except Exception as e:
            messagebox.showerror("错误", f"保存到data.yaml时出错: {e}")

    def get_current_params(self):
        """获取当前界面参数"""
        return {
            "epochs": int(self.epochs_var.get()),
            "patience": int(self.patience_var.get()),
            "batch": int(self.batch_var.get()),
            "imgsz": int(self.imgsz_var.get()),
            "save": bool(self.save_var.get()),
            "cache": bool(self.cache_var.get()),
            "device": self.device_var.get(),
            "workers": int(self.workers_var.get()),
            "project": self.project_var.get(),
            "name": self.name_var.get(),
        }

    # 兼容旧按钮名称
    def load_from_yaml(self):
        self.load_data_yaml()

    def save_and_close(self):
        """保存参数并关闭窗口"""
        try:
            # 更新配置
            self.config.update(self.get_current_params())
            
            # 保存到JSON文件
            with open("train_config.json", "w", encoding="utf-8") as f:
                json.dump(self.config, f, ensure_ascii=False, indent=4)
            
            messagebox.showinfo("保存成功", "训练参数已保存")
        except Exception as e:
            messagebox.showerror("保存失败", f"保存训练参数时出错: {e}")
            return
        self.window.destroy()
