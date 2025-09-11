import tkinter as tk
from tkinter import ttk, messagebox
from typing import Dict, Any
from yaml_handler import YAMLHandler


class DataYamlEditorWindow:
    """数据集 data.yaml 标签编辑窗口，只编辑 names 字段，其他键保持不变"""

    def __init__(self, parent, yaml_path: str | None, on_loaded=None):
        self.parent = parent
        self.yaml_path = yaml_path
        self.on_loaded = on_loaded
        self.yaml_handler = YAMLHandler()

        self.window = tk.Toplevel(parent)
        self.window.title("数据集标签编辑 - names")
        self.window.geometry("520x520")
        self.window.resizable(True, True)
        self.window.transient(parent)
        self.window.grab_set()

        self.names_vars: Dict[int, tk.StringVar] = {}

        self.data: Dict[str, Any] = {}
        # 若未提供路径，在窗口内选择
        if not self.yaml_path:
            from tkinter import filedialog
            path = filedialog.askopenfilename(
                title="选择数据集 data.yaml",
                filetypes=[("YAML文件", "*.yaml *.yml")]
            )
            if not path:
                self.window.destroy()
                return
            self.yaml_path = path
        # 回调通知外部所选路径
        if callable(self.on_loaded):
            try:
                self.on_loaded(self.yaml_path)
            except Exception:
                pass

        self._load_yaml()
        self._build_ui()

    def _load_yaml(self):
        data = self.yaml_handler.load_yaml(self.yaml_path) or {}
        # names 可能是 list 或 dict，记录原始格式
        names = data.get("names", {})
        if isinstance(names, list):
            self._names_format = "list"
            names = {i: n for i, n in enumerate(names)}
        elif isinstance(names, dict):
            self._names_format = "dict"
        else:
            self._names_format = "list"
            names = {}
        self.data = data
        self.names_dict = {int(k): v for k, v in names.items()}

    def _build_ui(self):
        container = ttk.Frame(self.window, padding="12")
        container.pack(fill=tk.BOTH, expand=True)

        meta = ttk.LabelFrame(container, text="数据集路径", padding=8)
        meta.pack(fill=tk.X)
        ttk.Label(meta, text=self.yaml_path).pack(anchor="w")

        list_frame = ttk.LabelFrame(container, text="标签 names (可编辑)", padding=8)
        list_frame.pack(fill=tk.BOTH, expand=True, pady=8)

        canvas = tk.Canvas(list_frame)
        vsb = ttk.Scrollbar(list_frame, orient="vertical", command=canvas.yview)
        self.inner = ttk.Frame(canvas)
        self.inner.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.create_window((0, 0), window=self.inner, anchor="nw")
        canvas.configure(yscrollcommand=vsb.set)
        canvas.pack(side="left", fill="both", expand=True)
        vsb.pack(side="right", fill="y")

        # 生成行
        self._rows_rendered = 0
        for idx in sorted(self.names_dict.keys()):
            self._append_row(idx, self.names_dict[idx])

        # 添加新类别行按钮
        actions = ttk.Frame(container)
        actions.pack(pady=8)

        ttk.Button(actions, text="添加类别", command=self._add_class_row).grid(row=0, column=0, padx=6)
        ttk.Button(actions, text="保存", command=self._save).grid(row=0, column=1, padx=6)
        ttk.Button(actions, text="关闭", command=self.window.destroy).grid(row=0, column=2, padx=6)

    def _add_class_row(self):
        # 新索引 = 当前最大索引 + 1
        if self.names_vars:
            new_idx = max(self.names_vars.keys()) + 1
        else:
            new_idx = 0
        self.names_dict[new_idx] = "new_class"
        self._append_row(new_idx, "new_class", focus=True)

    def _append_row(self, idx: int, value: str, focus: bool = False):
        ttk.Label(self.inner, text=str(idx)).grid(row=self._rows_rendered, column=0, sticky="w", padx=4, pady=4)
        var = tk.StringVar(value=str(value))
        self.names_vars[idx] = var
        entry = ttk.Entry(self.inner, textvariable=var, width=32)
        entry.grid(row=self._rows_rendered, column=1, sticky="w", padx=4, pady=4)
        if focus:
            entry.focus_set()
        self._rows_rendered += 1

    def _save(self):
        # 收集 names
        updated_names = {idx: var.get() for idx, var in self.names_vars.items()}
        # 合并到现有 names，并按原格式写回
        merged = self.names_dict.copy()
        merged.update(updated_names)
        if self._names_format == "list":
            max_idx = max(merged.keys()) if merged else -1
            names_out = [None] * (max_idx + 1)
            for i in range(max_idx + 1):
                if i in merged:
                    names_out[i] = merged[i]
                else:
                    # 若存在历史数据缺口，用空字符串占位以保持索引
                    names_out[i] = ""
        else:
            names_out = {int(k): v for k, v in merged.items()}

        success = self.yaml_handler.update_yaml(self.yaml_path, {"names": names_out})
        if success:
            messagebox.showinfo("保存成功", f"已更新 names 到 {self.yaml_path}")
        else:
            messagebox.showerror("保存失败", "写入 YAML 时出错")


