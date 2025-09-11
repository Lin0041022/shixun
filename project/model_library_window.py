import tkinter as tk
from tkinter import ttk, messagebox
import os
import urllib.request
from yaml_handler import YAMLHandler


PRETRAINED = [
    ("YOLOv8n", "https://github.com/ultralytics/assets/releases/download/v0.0.0/yolov8n.pt"),
    ("YOLOv8s", "https://github.com/ultralytics/assets/releases/download/v0.0.0/yolov8s.pt"),
    ("YOLOv9c", "https://github.com/ultralytics/assets/releases/download/v0.0.0/yolov9c.pt"),
    ("YOLO11n", "https://github.com/ultralytics/assets/releases/download/v8.3.0/yolo11n.pt"),
    ("YOLO11s", "https://github.com/ultralytics/assets/releases/download/v8.3.0/yolo11s.pt"),
    ("YOLO11m", "https://github.com/ultralytics/assets/releases/download/v8.3.0/yolo11m.pt"),
    ("YOLO11l", "https://github.com/ultralytics/assets/releases/download/v8.3.0/yolo11l.pt"),
    ("YOLO11x", "https://github.com/ultralytics/assets/releases/download/v8.3.0/yolo11x.pt"),
]


class ModelLibraryWindow:
    def __init__(self, parent, infer_yaml_path: str | None):
        self.parent = parent
        self.infer_yaml_path = infer_yaml_path
        # 添加训练配置文件路径
        self.train_yaml_path = r"D:\大四上\ultralytics\cfg\train.yaml"
        self.yaml = YAMLHandler()

        self.window = tk.Toplevel(parent)
        self.window.title("模型库")
        self.window.geometry("520x360")
        self.window.transient(parent)
        self.window.grab_set()

        self._build()

    def _build(self):
        frame = ttk.Frame(self.window, padding="12")
        frame.pack(fill=tk.BOTH, expand=True)

        # 添加标题
        title_label = ttk.Label(frame, text="模型库", font=("微软雅黑", 14, "bold"))
        title_label.pack(pady=(0, 10))

        tree = ttk.Treeview(frame, columns=("name", "url"), show="headings")
        tree.heading("name", text="Model")
        tree.heading("url", text="URL")
        tree.column("name", width=140)
        tree.column("url", width=320)
        for name, url in PRETRAINED:
            tree.insert("", tk.END, values=(name, url))
        tree.pack(fill=tk.BOTH, expand=True)
        self.tree = tree

        btns = ttk.Frame(frame)
        btns.pack(pady=8)
        ttk.Button(btns, text="下载并选择", command=self._download_and_select).grid(row=0, column=0, padx=6)
        ttk.Button(btns, text="关闭", command=self.window.destroy).grid(row=0, column=1, padx=6)

    def _download_and_select(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showwarning("提示", "请先选择一个模型")
            return
        name, url = self.tree.item(sel[0], "values")
        self.selected_model = name  # 保存选择的模型名称
        try:
            save_dir = os.path.join(os.getcwd(), "models")
            os.makedirs(save_dir, exist_ok=True)
            filename = os.path.join(save_dir, os.path.basename(url))
            if not os.path.exists(filename):
                urllib.request.urlretrieve(url, filename)
            
            # 更新主程序中的模型名称
            self.parent.selected_model = name
            
            messagebox.showinfo("完成", f"模型已就绪: {filename}")
            
            # 更新训练YAML文件中的model参数
            if os.path.exists(self.train_yaml_path):
                self.yaml.update_yaml(self.train_yaml_path, {"model": filename})
                messagebox.showinfo("完成", f"模型已就绪: {filename}\n已更新训练配置文件: {self.train_yaml_path}")
            else:
                messagebox.showinfo("完成", f"模型已就绪: {filename}\n注意：未找到训练配置文件: {self.train_yaml_path}")
        except Exception as e:
            messagebox.showerror("失败", str(e))
