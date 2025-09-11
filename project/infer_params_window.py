import tkinter as tk
from tkinter import ttk, messagebox
import os
import json
import yaml
from yaml_handler import YAMLHandler


class InferParamsWindow:
    """推理参数设置窗口"""
    def __init__(self, parent, config, data_yaml_path=""):
        self.parent = parent
        self.config = config
        self.data_yaml_path = data_yaml_path
        self.yaml_handler = YAMLHandler()
        # 固定预测配置文件路径
        self.fixed_predict_yaml = r"D:\大四上\ultralytics\cfg\predict.yaml"
        
        self.window = tk.Toplevel(parent)
        self.window.title("推理参数设置")
        self.window.geometry("500x500")
        self.window.resizable(True, True)

        self.window.transient(parent)
        self.window.grab_set()
        
        # 加载已保存的参数
        self.load_saved_params()

        self.create_widgets()
    
    def load_saved_params(self):
        """从文件加载已保存的参数"""
        try:
            if os.path.exists("infer_config.json"):
                with open("infer_config.json", "r", encoding="utf-8") as f:
                    saved_config = json.load(f)
                    self.config.update(saved_config)
        except Exception as e:
            print(f"加载推理参数时出错: {e}")

    def create_widgets(self):
        # 外层容器
        container = ttk.Frame(self.window, padding="16")
        container.pack(fill=tk.BOTH, expand=True)

        # 顶部：固定读取 predict.yaml（用于推理参数与模型路径）
        data_frame = ttk.LabelFrame(container, text="推理配置 (固定读取 cfg/predict.yaml)", padding=10)
        data_frame.grid(row=0, column=0, columnspan=3, sticky="ew", pady=8)
        data_frame.columnconfigure(1, weight=1)
        ttk.Label(data_frame, text="predict.yaml:").grid(row=0, column=0, sticky="w")
        self.data_yaml_var = tk.StringVar(value=self.fixed_predict_yaml)
        ttk.Entry(data_frame, textvariable=self.data_yaml_var).grid(row=0, column=1, sticky="ew", padx=8)
        # 不再浏览，直接加载
        ttk.Button(data_frame, text="加载", command=self.load_data_yaml).grid(row=0, column=2, padx=4)

        # 中部：两列布局 + 右侧预留框，与示意图一致
        params_frame = ttk.LabelFrame(container, text="预测参数", padding=10)
        params_frame.grid(row=1, column=0, columnspan=3, sticky="nsew")
        for c in range(4):
            params_frame.columnconfigure(c, weight=1)

        # 左列
        ttk.Label(params_frame, text="project").grid(row=0, column=0, sticky="w", pady=6)
        self.project_var = tk.StringVar(value=self.config.get("project", ""))
        ttk.Entry(params_frame, textvariable=self.project_var, width=14).grid(row=0, column=1, sticky="w")

        ttk.Label(params_frame, text="name").grid(row=1, column=0, sticky="w", pady=6)
        self.name_var = tk.StringVar(value=self.config.get("name", ""))
        ttk.Entry(params_frame, textvariable=self.name_var, width=14).grid(row=1, column=1, sticky="w")

        ttk.Label(params_frame, text="show").grid(row=2, column=0, sticky="w", pady=6)
        self.show_var = tk.BooleanVar(value=self.config.get("show", False))
        ttk.Checkbutton(params_frame, variable=self.show_var).grid(row=2, column=1, sticky="w")

        ttk.Label(params_frame, text="save_frames").grid(row=3, column=0, sticky="w", pady=6)
        self.save_frames_var = tk.BooleanVar(value=self.config.get("save_frames", False))
        ttk.Checkbutton(params_frame, variable=self.save_frames_var).grid(row=3, column=1, sticky="w")

        ttk.Label(params_frame, text="save_txt").grid(row=4, column=0, sticky="w", pady=6)
        self.save_txt_var = tk.BooleanVar(value=self.config.get("save_txt", False))
        ttk.Checkbutton(params_frame, variable=self.save_txt_var).grid(row=4, column=1, sticky="w")

        # 右列
        ttk.Label(params_frame, text="save_conf").grid(row=0, column=2, sticky="w", pady=6)
        self.save_conf_var = tk.BooleanVar(value=self.config.get("save_conf", False))
        ttk.Checkbutton(params_frame, variable=self.save_conf_var).grid(row=0, column=3, sticky="w")

        ttk.Label(params_frame, text="save_crop").grid(row=1, column=2, sticky="w", pady=6)
        self.save_crop_var = tk.BooleanVar(value=self.config.get("save_crop", False))
        ttk.Checkbutton(params_frame, variable=self.save_crop_var).grid(row=1, column=3, sticky="w")

        ttk.Label(params_frame, text="show_labels").grid(row=2, column=2, sticky="w", pady=6)
        self.show_labels_var = tk.BooleanVar(value=self.config.get("show_labels", True))
        ttk.Checkbutton(params_frame, variable=self.show_labels_var).grid(row=2, column=3, sticky="w")

        ttk.Label(params_frame, text="show_conf").grid(row=3, column=2, sticky="w", pady=6)
        self.show_conf_var = tk.BooleanVar(value=self.config.get("show_conf", True))
        ttk.Checkbutton(params_frame, variable=self.show_conf_var).grid(row=3, column=3, sticky="w")

        ttk.Label(params_frame, text="show_boxes").grid(row=4, column=2, sticky="w", pady=6)
        self.show_boxes_var = tk.BooleanVar(value=self.config.get("show_boxes", True))
        ttk.Checkbutton(params_frame, variable=self.show_boxes_var).grid(row=4, column=3, sticky="w")

        # 右侧占位框
        preview = ttk.LabelFrame(params_frame, text="……", padding=10)
        preview.grid(row=0, column=4, rowspan=5, padx=16, sticky="ns")
        ttk.Label(preview, text="预留区域").pack()

        # 底部按钮
        btn_frame = ttk.Frame(container)
        btn_frame.grid(row=2, column=0, columnspan=3, pady=12)
        ttk.Button(btn_frame, text="从predict.yaml加载", command=self.load_data_yaml).grid(row=0, column=0, padx=6)
        ttk.Button(btn_frame, text="保存到predict.yaml", command=self.save_to_yaml).grid(row=0, column=1, padx=6)
        ttk.Button(btn_frame, text="保存并关闭", command=self.save_and_close).grid(row=0, column=2, padx=6)
        ttk.Button(btn_frame, text="取消", command=self.window.destroy).grid(row=0, column=3, padx=6)

    def browse_data_yaml(self):
        """禁用：固定读取，不再打开文件管理器"""
        messagebox.showinfo("提示", "已固定读取 cfg/predict.yaml，不支持浏览选择。")

    def load_data_yaml(self):
        """加载data.yaml文件"""
        yaml_path = self.fixed_predict_yaml
        if not yaml_path:
            messagebox.showwarning("警告", "请先选择data.yaml文件！")
            return
        
        try:
            yaml_data = self.yaml_handler.load_yaml(yaml_path)
            if yaml_data:
                # 更新界面中的参数值
                self.update_ui_from_yaml(yaml_data)
                messagebox.showinfo("成功", f"已从 {yaml_path} 加载推理参数")
        except Exception as e:
            messagebox.showerror("错误", f"加载data.yaml时出错: {e}")

    def update_ui_from_yaml(self, yaml_data):
        """从YAML数据更新界面参数"""
        self.project_var.set(str(yaml_data.get("project", "")))
        self.name_var.set(str(yaml_data.get("name", "")))
        self.show_var.set(bool(yaml_data.get("show", False)))
        self.save_frames_var.set(bool(yaml_data.get("save_frames", False)))
        self.save_txt_var.set(bool(yaml_data.get("save_txt", False)))
        self.save_conf_var.set(bool(yaml_data.get("save_conf", False)))
        self.save_crop_var.set(bool(yaml_data.get("save_crop", False)))
        self.show_labels_var.set(bool(yaml_data.get("show_labels", True)))
        self.show_conf_var.set(bool(yaml_data.get("show_conf", True)))
        self.show_boxes_var.set(bool(yaml_data.get("show_boxes", True)))

    def save_to_yaml(self):
        """保存参数到data.yaml文件"""
        yaml_path = self.fixed_predict_yaml
        if not yaml_path:
            messagebox.showwarning("警告", "请先选择data.yaml文件！")
            return
        
        try:
            # 仅更新界面涉及到的键，其他键保持不变
            updates = {k: v for k, v in self.get_current_params().items() if v is not None and v != ""}
            ok = self.yaml_handler.update_yaml(yaml_path, updates)
            if ok:
                messagebox.showinfo("成功", f"已更新 {len(updates)} 个推理参数到 {yaml_path}")
            else:
                messagebox.showerror("错误", f"更新 {yaml_path} 失败")
        except Exception as e:
            messagebox.showerror("错误", f"保存到data.yaml时出错: {e}")

    def get_current_params(self):
        """获取当前界面参数"""
        return {
            "project": self.project_var.get(),
            "name": self.name_var.get(),
            "show": self.show_var.get(),
            "save_frames": self.save_frames_var.get(),
            "save_txt": self.save_txt_var.get(),
            "save_conf": self.save_conf_var.get(),
            "save_crop": self.save_crop_var.get(),
            "show_labels": self.show_labels_var.get(),
            "show_conf": self.show_conf_var.get(),
            "show_boxes": self.show_boxes_var.get(),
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
            with open("infer_config.json", "w", encoding="utf-8") as f:
                json.dump(self.config, f, ensure_ascii=False, indent=4)
            
            messagebox.showinfo("保存成功", "推理参数已保存")
        except Exception as e:
            messagebox.showerror("保存失败", f"保存推理参数时出错: {e}")
            return
        self.window.destroy()
