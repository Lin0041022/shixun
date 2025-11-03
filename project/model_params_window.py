from __future__ import annotations

import tkinter as tk
from tkinter import messagebox, ttk

from yaml_handler import YAMLHandler


class ModelParamsWindow:
    """模型参数设置窗口：从推理所用的 YAML 读取/保存 conf、iou、device、imgsz."""

    def __init__(self, parent, infer_yaml_path: str | None, on_loaded=None):
        self.parent = parent
        self.infer_yaml_path = infer_yaml_path
        self.on_loaded = on_loaded
        self.yaml = YAMLHandler()

        self.window = tk.Toplevel(parent)
        self.window.title("模型参数设置")
        self.window.geometry("420x260")
        self.window.transient(parent)
        self.window.grab_set()

        self._build()
        # 若未提供路径，在窗口内选择
        if not self.infer_yaml_path:
            from tkinter import filedialog

            path = filedialog.askopenfilename(
                title="选择推理配置YAML（例如 predict.yaml）", filetypes=[("YAML文件", "*.yaml *.yml")]
            )
            if not path:
                self.window.destroy()
                return
            self.infer_yaml_path = path
        if callable(self.on_loaded):
            try:
                self.on_loaded(self.infer_yaml_path)
            except Exception:
                pass
        self._load()

    def _build(self):
        frame = ttk.Frame(self.window, padding="16")
        frame.pack(fill=tk.BOTH, expand=True)

        ttk.Label(frame, text="Confidence (conf)").grid(row=0, column=0, sticky="w", pady=6)
        self.conf_var = tk.StringVar(value="0.25")
        ttk.Entry(frame, textvariable=self.conf_var, width=12).grid(row=0, column=1, sticky="w")

        ttk.Label(frame, text="IOU (iou)").grid(row=1, column=0, sticky="w", pady=6)
        self.iou_var = tk.StringVar(value="0.7")
        ttk.Entry(frame, textvariable=self.iou_var, width=12).grid(row=1, column=1, sticky="w")

        ttk.Label(frame, text="Device (device)").grid(row=2, column=0, sticky="w", pady=6)
        self.device_var = tk.StringVar(value="")
        ttk.Combobox(frame, textvariable=self.device_var, values=["", "cpu", "cuda", "0", "1"], state="readonly").grid(
            row=2, column=1, sticky="w"
        )

        ttk.Label(frame, text="Image Size (imgsz)").grid(row=3, column=0, sticky="w", pady=6)
        self.imgsz_var = tk.StringVar(value="640")
        ttk.Entry(frame, textvariable=self.imgsz_var, width=12).grid(row=3, column=1, sticky="w")

        btns = ttk.Frame(frame)
        btns.grid(row=4, column=0, columnspan=2, pady=12)
        ttk.Button(btns, text="从YAML加载", command=self._load).grid(row=0, column=0, padx=6)
        ttk.Button(btns, text="保存到YAML", command=self._save).grid(row=0, column=1, padx=6)
        ttk.Button(btns, text="关闭", command=self.window.destroy).grid(row=0, column=2, padx=6)

    def _load(self):
        if not self.infer_yaml_path:
            return
        data = self.yaml.load_yaml(self.infer_yaml_path) or {}
        if "conf" in data and data["conf"] is not None:
            self.conf_var.set(str(data["conf"]))
        if "iou" in data and data["iou"] is not None:
            self.iou_var.set(str(data["iou"]))
        if "device" in data and data["device"] is not None:
            self.device_var.set(str(data["device"]))
        if "imgsz" in data and data["imgsz"] is not None:
            self.imgsz_var.set(str(data["imgsz"]))

    def _save(self):
        if not self.infer_yaml_path:
            messagebox.showwarning("提示", "请先在数据模块选择推理用的 YAML 文件")
            return
        try:
            updates = {
                "conf": float(self.conf_var.get()) if self.conf_var.get() else None,
                "iou": float(self.iou_var.get()) if self.iou_var.get() else None,
                "device": self.device_var.get() if self.device_var.get() else None,
                "imgsz": int(self.imgsz_var.get()) if self.imgsz_var.get() else None,
            }
            # 过滤 None
            updates = {k: v for k, v in updates.items() if v is not None}
            ok = self.yaml.update_yaml(self.infer_yaml_path, updates)
            if ok:
                messagebox.showinfo("保存成功", "已更新到 YAML 文件")
            else:
                messagebox.showerror("保存失败", "写入 YAML 失败")
        except Exception as e:
            messagebox.showerror("错误", str(e))
