# login_app.py
import tkinter as tk
import re
import mysql.connector
from mysql.connector import Error
from hashlib import sha256
from PIL import Image,ImageTk
from tkinter import ttk, filedialog, messagebox, Menu
import os
import json
import yaml
from typing import List, Dict, Any
import cv2
import threading
import time
# MySQL数据库配置
DB_CONFIG = {
    'host': 'localhost',
    'database': 'yolo',  # 请修改为你的数据库名
    'user': 'root',  # 请修改为你的MySQL用户名
    'password': '123456',  # 请修改为你的MySQL密码
    'port': 3306
}


class DatabaseManager:
    def __init__(self, config):
        self.config = config

    def get_connection(self):
        """获取数据库连接"""
        try:
            connection = mysql.connector.connect(**self.config)
            return connection
        except Error as e:
            print(f"连接MySQL时出错: {e}")
            return None

    def hash_password(self, password):
        """对密码进行哈希加密"""
        return sha256(password.encode('utf-8')).hexdigest()

    def register_user(self, username, password, avatar_path=None):
        """注册新用户"""
        try:
            connection = self.get_connection()
            if connection is None:
                return False

            cursor = connection.cursor()

            password_hash = self.hash_password(password)
            query = "INSERT INTO users (username, password_hash, avatar_path) VALUES (%s, %s, %s)"
            cursor.execute(query, (username, password_hash, avatar_path))

            connection.commit()
            cursor.close()
            connection.close()
            return True
        except mysql.connector.IntegrityError:
            return False  # 用户名已存在
        except Error as e:
            print(f"注册用户时出错: {e}")
            return False

    def verify_user(self, username, password):
        """验证用户登录"""
        try:
            connection = self.get_connection()
            if connection is None:
                return None

            cursor = connection.cursor()

            password_hash = self.hash_password(password)
            query = "SELECT id, username, avatar_path FROM users WHERE username = %s AND password_hash = %s"
            cursor.execute(query, (username, password_hash))

            user_exists = cursor.fetchone()
            print(f"用户存在检查: {user_exists}")  # 调试信息
            # 验证密码
            password_hash = self.hash_password(password)
            print(f"输入密码hash: {password_hash}")  # 调试信息

            query = "SELECT id, username, avatar_path FROM users WHERE username = %s AND password_hash = %s"
            cursor.execute(query, (username, password_hash))
            user = cursor.fetchone()
            print(f"登录验证结果: {user}")  # 调试信息
            cursor.close()
            connection.close()

            return user  # 返回用户信息或None
        except Error as e:
            print(f"验证用户时出错: {e}")
            return None

    def update_password(self, username, new_password):
        """更新用户密码"""
        try:
            connection = self.get_connection()
            if connection is None:
                return False

            cursor = connection.cursor()

            password_hash = self.hash_password(new_password)
            query = "UPDATE users SET password_hash = %s WHERE username = %s"
            cursor.execute(query, (password_hash, username))

            connection.commit()
            rows_affected = cursor.rowcount
            cursor.close()
            connection.close()

            return rows_affected > 0  # 返回是否更新成功
        except Error as e:
            print(f"更新密码时出错: {e}")
            return False

    def get_user_by_username(self, username):
        """根据用户名获取用户信息"""
        try:
            connection = self.get_connection()
            if connection is None:
                return None

            cursor = connection.cursor()

            query = "SELECT id, username, avatar_path FROM users WHERE username = %s"
            cursor.execute(query, (username,))
            user = cursor.fetchone()

            cursor.close()
            connection.close()

            return user
        except Error as e:
            print(f"查询用户时出错: {e}")
            return None


# 创建数据库管理实例
db_manager = DatabaseManager(DB_CONFIG)


class LoginApp:
    def __init__(self, root):
        self.root = root
        self.root.title("用户登录")
        self.root.geometry("500x600")
        self.root.resizable(False, False)

        # 用户信息
        self.current_user = None

        self.create_login_ui()

    def create_login_ui(self):
        """创建登录界面"""
        # 主框架
        main_frame = tk.Frame(self.root, bg='#f0f0f0')
        main_frame.pack(fill='both', expand=True, padx=20, pady=20)

        # 标题
        title_label = tk.Label(main_frame, text="用户登录", font=('Arial', 20, 'bold'), bg='#f0f0f0')
        title_label.pack(pady=(20, 30))

        # 头像区域
        avatar_frame = tk.Frame(main_frame, bg='#f0f0f0')
        avatar_frame.pack(pady=10)

        # 创建头像显示画布
        self.avatar_canvas = tk.Canvas(avatar_frame, width=100, height=100, bg='white', highlightthickness=2)
        self.avatar_canvas.pack()
        # 保存默认头像标识
        self.default_avatar = self.avatar_canvas.create_oval(10, 10, 90, 90, fill='#cccccc', outline='#999999')
        self.avatar_text = self.avatar_canvas.create_text(50, 50, text="头像", font=('Arial', 10))

        # 保存头像图片引用，防止被垃圾回收
        self.avatar_image = None

        # 登录表单
        form_frame = tk.Frame(main_frame, bg='#f0f0f0')
        form_frame.pack(fill='x', padx=50, pady=20)

        # 用户名
        username_frame = tk.Frame(form_frame, bg='#f0f0f0')
        username_frame.pack(fill='x', pady=10)

        tk.Label(username_frame, text="账号:", font=('Arial', 12), bg='#f0f0f0', width=8, anchor='w').pack(side='left')
        self.username_entry = tk.Entry(username_frame, font=('Arial', 12), relief='solid', bd=1)
        self.username_entry.pack(side='left', fill='x', expand=True, ipady=3)
        # 绑定用户名输入事件
        self.username_entry.bind('<KeyRelease>', self.on_username_change)

        # 密码
        password_frame = tk.Frame(form_frame, bg='#f0f0f0')
        password_frame.pack(fill='x', pady=10)

        tk.Label(password_frame, text="密码:", font=('Arial', 12), bg='#f0f0f0', width=8, anchor='w').pack(side='left')
        self.password_entry = tk.Entry(password_frame, font=('Arial', 12), show='*', relief='solid', bd=1)
        self.password_entry.pack(side='left', fill='x', expand=True, ipady=3)

        # 按钮区域
        button_frame = tk.Frame(main_frame, bg='#f0f0f0')
        button_frame.pack(fill='x', padx=50, pady=30)

        # 登录按钮
        login_btn = tk.Button(
            button_frame,
            text="登录",
            font=('Arial', 12, 'bold'),
            bg='#4CAF50',
            fg='white',
            relief='flat',
            padx=20,
            command=self.login
        )
        login_btn.pack(side='left', padx=5)

        # 注册按钮
        register_btn = tk.Button(
            button_frame,
            text="注册",
            font=('Arial', 12, 'bold'),
            bg='#2196F3',
            fg='white',
            relief='flat',
            padx=20,
            command=self.open_register_window
        )
        register_btn.pack(side='left', padx=5)

        # 重置密码按钮
        reset_btn = tk.Button(
            button_frame,
            text="重置密码",
            font=('Arial', 12, 'bold'),
            bg='#FF9800',
            fg='white',
            relief='flat',
            padx=20,
            command=self.open_reset_password_window
        )
        reset_btn.pack(side='left', padx=5)

        # 绑定回车键登录
        self.root.bind('<Return>', lambda event: self.login())

    def validate_username(self, username):
        """验证用户名格式"""
        return re.match(r'^\d{8}$', username) is not None

    def validate_password(self, password):
        """验证密码格式"""
        if len(password) < 8:
            return False

        # 检查是否包含大小写字母
        has_lower = re.search(r'[a-z]', password) is not None
        has_upper = re.search(r'[A-Z]', password) is not None

        return has_lower and has_upper

    def login(self):
        """处理登录"""
        username = self.username_entry.get().strip()
        password = self.password_entry.get()

        if not username or not password:
            messagebox.showerror("错误", "请输入账号和密码")
            return

        if not self.validate_username(username):
            messagebox.showerror("错误", "账号必须是8位数字")
            return

        user = db_manager.verify_user(username, password)
        if user:
            self.current_user = {
                'id': user[0],
                'username': user[1],
                'avatar_path': user[2]
            }
            messagebox.showinfo("成功", f"欢迎，{username}！")
            self.show_main_menu()
        else:
            messagebox.showerror("错误", "账号或密码错误")

    def open_register_window(self):
        """打开注册窗口"""
        self.root.withdraw()  # 隐藏登录窗口
        RegisterWindow(self.root, self)  # 传递self以便回调

    def open_reset_password_window(self):
        """打开重置密码窗口"""
        self.root.withdraw()  # 隐藏登录窗口
        ResetPasswordWindow(self.root, self)  # 传递self以便回调

    def show_main_menu(self):
        """显示主菜单"""
        # 隐藏登录窗口
        self.root.withdraw()

        # 创建主菜单窗口
        menu_window = tk.Toplevel()
        menu_window.title("主菜单")
        menu_window.geometry("800x600")
        menu_window.minsize(600, 400)  # 设置最小尺寸
        #menu_window.resizable(False, False)

        MainMenu(menu_window, self.current_user, self.root)

    def on_username_change(self, event):
        """当用户名输入变化时触发"""
        username = self.username_entry.get().strip()
        if len(username) == 8 and username.isdigit():
            # 查询用户信息
            user = db_manager.get_user_by_username(username)
            if user and user[2]:  # 如果用户存在且有头像路径
                self.load_avatar(user[2])
            else:
                self.show_default_avatar()
        else:
            self.show_default_avatar()

    def load_avatar(self, avatar_path):
        """加载并显示用户头像"""
        try:
            from PIL import Image, ImageTk
            # 打开头像图片
            image = Image.open(avatar_path)
            # 调整图片大小以适应画布
            image = image.resize((90, 90), Image.LANCZOS)
            # 转换为Tkinter可用的格式
            self.avatar_image = ImageTk.PhotoImage(image)

            # 清除默认头像
            self.avatar_canvas.delete(self.default_avatar)
            self.avatar_canvas.delete(self.avatar_text)

            # 显示用户头像
            self.avatar_canvas.create_image(50, 50, image=self.avatar_image)
        except Exception as e:
            print(f"加载头像失败: {e}")
            self.show_default_avatar()

    def show_default_avatar(self):
        """显示默认头像"""
        # 清除可能存在的头像
        self.avatar_canvas.delete("all")
        # 重新创建默认头像
        self.default_avatar = self.avatar_canvas.create_oval(10, 10, 90, 90, fill='#cccccc', outline='#999999')
        self.avatar_text = self.avatar_canvas.create_text(50, 50, text="头像", font=('Arial', 10))
        # 清除图片引用
        self.avatar_image = None


class RegisterWindow:
    def __init__(self, parent, login_app):
        self.window = tk.Toplevel(parent)
        self.login_app = login_app  # 保存login_app引用
        self.window.title("用户注册")
        self.window.geometry("400x400")
        self.window.resizable(False, False)
        self.window.grab_set()  # 模态窗口

        # 绑定窗口关闭事件
        self.window.protocol("WM_DELETE_WINDOW", self.on_closing)

        self.create_ui()

    def create_ui(self):
        """创建注册界面"""
        main_frame = tk.Frame(self.window, bg='#f0f0f0')
        main_frame.pack(fill='both', expand=True, padx=20, pady=20)

        # 标题
        title_frame = tk.Frame(main_frame, bg='#f0f0f0')
        title_frame.pack(fill='x', pady=(0, 20))



        title_label = tk.Label(title_frame, text="用户注册", font=('Arial', 16, 'bold'), bg='#f0f0f0')
        title_label.pack()

        # 用户名
        username_frame = tk.Frame(main_frame, bg='#f0f0f0')
        username_frame.pack(fill='x', pady=10)

        tk.Label(username_frame, text="账号:", font=('Arial', 11), bg='#f0f0f0', width=8).pack(side='left')
        self.username_entry = tk.Entry(username_frame, font=('Arial', 11), relief='solid', bd=1)
        self.username_entry.pack(side='left', fill='x', expand=True, ipady=2)
        # 绑定事件
        #self.username_entry.bind('<FocusIn>', lambda e: self.show_tip("账号必须是8位数字"))
        #self.username_entry.bind('<FocusOut>', lambda e: self.hide_tip())
        # 密码
        password_frame = tk.Frame(main_frame, bg='#f0f0f0')
        password_frame.pack(fill='x', pady=(10,5))

        tk.Label(password_frame, text="密码:", font=('Arial', 11), bg='#f0f0f0', width=8).pack(side='left')
        self.password_entry = tk.Entry(password_frame, font=('Arial', 11), show='*', relief='solid', bd=1)
        self.password_entry.pack(side='left', fill='x', expand=True, ipady=2)
        # 绑定事件
        #self.password_entry.bind('<FocusIn>', lambda e: self.show_tip("密码必须包含大小写字母，至少8位"))
        #self.password_entry.bind('<FocusOut>', lambda e: self.hide_tip())
        # 确认密码
        confirm_frame = tk.Frame(main_frame, bg='#f0f0f0')
        confirm_frame.pack(fill='x', pady=(10,5))

        # 创建提示标签（初始隐藏）
        self.tip_label = tk.Label(main_frame, text="", font=('Arial', 10), fg='blue', bg='#f0f0f0')
        self.tip_label.pack(fill='x', pady=5)
        self.tip_label.pack_forget()  # 初始隐藏

        tk.Label(confirm_frame, text="确认密码:", font=('Arial', 11), bg='#f0f0f0', width=8).pack(side='left')
        self.confirm_entry = tk.Entry(confirm_frame, font=('Arial', 11), show='*', relief='solid', bd=1)
        self.confirm_entry.pack(side='left', fill='x', expand=True, ipady=2)
        # 绑定事件
        #self.confirm_entry.bind('<FocusIn>', lambda e: self.show_tip("请再次输入密码"))
        #self.confirm_entry.bind('<FocusOut>', lambda e: self.hide_tip())

        # 头像选择
        avatar_frame = tk.Frame(main_frame, bg='#f0f0f0')
        avatar_frame.pack(fill='x', pady=15)

        tk.Label(avatar_frame, text="头像:", font=('Arial', 11), bg='#f0f0f0', width=8).pack(side='left')
        self.avatar_path_var = tk.StringVar()
        tk.Entry(avatar_frame, textvariable=self.avatar_path_var, font=('Arial', 11), state='readonly').pack(
            side='left', fill='x', expand=True, ipady=2)
        tk.Button(avatar_frame, text="选择", command=self.select_avatar, font=('Arial', 9)).pack(side='right',
                                                                                                 padx=(5, 0))

        # 按钮
        button_frame = tk.Frame(main_frame, bg='#f0f0f0')
        button_frame.pack(fill='x', pady=20)

        tk.Button(
            button_frame,
            text="注册",
            font=('Arial', 12, 'bold'),
            bg='#4CAF50',
            fg='white',
            relief='flat',
            padx=20,
            command=self.register
        ).pack(side='left', padx=10)

        tk.Button(
            button_frame,
            text="取消",
            font=('Arial', 12, 'bold'),
            bg='#f44336',
            fg='white',
            relief='flat',
            padx=20,
            command=self.go_back
        ).pack(side='right', padx=10)
        # 在界面创建完成后绑定事件
        self.username_entry.bind('<FocusIn>', lambda e: self.show_tip("账号必须是8位数字"))
        self.username_entry.bind('<FocusOut>', lambda e: self.hide_tip())
        self.password_entry.bind('<FocusIn>', lambda e: self.show_tip("密码必须包含大小写字母，至少8位"))
        self.password_entry.bind('<FocusOut>', lambda e: self.hide_tip())
        self.confirm_entry.bind('<FocusIn>', lambda e: self.show_tip("请再次输入密码"))
        self.confirm_entry.bind('<FocusOut>', lambda e: self.hide_tip())
    def show_tip(self, text):
        """显示提示信息"""
        if self.tip_label:
            self.tip_label.config(text=text)
            self.tip_label.pack(fill='x', pady=5)  # 显示提示标签

    def hide_tip(self):
        """隐藏提示信息"""
        if self.tip_label:
            self.tip_label.pack_forget()
    def select_avatar(self):
        """选择头像"""
        file_path = filedialog.askopenfilename(
            title="选择头像",
            filetypes=[("图片文件", "*.png *.jpg *.jpeg *.gif *.bmp")]
        )
        if file_path:
            self.avatar_path_var.set(file_path)

    def register(self):
        """处理注册"""
        username = self.username_entry.get().strip()
        password = self.password_entry.get()
        confirm_password = self.confirm_entry.get()
        avatar_path = self.avatar_path_var.get()

        # 验证输入
        if not username or not password or not confirm_password:
            messagebox.showerror("错误", "请填写所有必填字段")
            return

        if not re.match(r'^\d{8}$', username):
            messagebox.showerror("错误", "账号必须是8位数字")
            return

        if len(password) < 8:
            messagebox.showerror("错误", "密码长度不能少于8位")
            return

        if not re.search(r'[a-z]', password) or not re.search(r'[A-Z]', password):
            messagebox.showerror("错误", "密码必须包含大小写字母")
            return

        if password != confirm_password:
            messagebox.showerror("错误", "两次输入的密码不一致")
            return

        # 注册用户
        success = db_manager.register_user(username, password, avatar_path if avatar_path else None)
        if success:
            messagebox.showinfo("成功", "注册成功！")
            self.go_back()  # 注册成功后返回登录页面
        else:
            messagebox.showerror("错误", "该账号已存在")

    def go_back(self):
        """返回登录页面"""
        self.window.destroy()
        self.login_app.root.deiconify()  # 显示登录窗口

    def on_closing(self):
        """窗口关闭事件"""
        self.go_back()


class ResetPasswordWindow:
    def __init__(self, parent, login_app):
        self.window = tk.Toplevel(parent)
        self.login_app = login_app  # 保存login_app引用
        self.window.title("重置密码")
        self.window.geometry("400x300")
        self.window.resizable(False, False)
        self.window.grab_set()  # 模态窗口

        # 绑定窗口关闭事件
        self.window.protocol("WM_DELETE_WINDOW", self.on_closing)

        self.create_ui()

    def create_ui(self):
        """创建重置密码界面"""
        main_frame = tk.Frame(self.window, bg='#f0f0f0')
        main_frame.pack(fill='both', expand=True, padx=20, pady=20)

        # 标题和返回按钮行
        title_frame = tk.Frame(main_frame, bg='#f0f0f0')
        title_frame.pack(fill='x', pady=(0, 20))

        tk.Button(
            title_frame,
            text="← 返回",
            font=('Arial', 10),
            bg='#9E9E9E',
            fg='white',
            relief='flat',
            command=self.go_back
        ).pack(side='left')

        title_label = tk.Label(title_frame, text="重置密码", font=('Arial', 16, 'bold'), bg='#f0f0f0')
        title_label.pack(side='right')

        # 用户名
        username_frame = tk.Frame(main_frame, bg='#f0f0f0')
        username_frame.pack(fill='x', pady=10)

        tk.Label(username_frame, text="账号:", font=('Arial', 11), bg='#f0f0f0', width=8).pack(side='left')
        self.username_entry = tk.Entry(username_frame, font=('Arial', 11), relief='solid', bd=1)
        self.username_entry.pack(side='left', fill='x', expand=True, ipady=2)

        # 新密码
        password_frame = tk.Frame(main_frame, bg='#f0f0f0')
        password_frame.pack(fill='x', pady=10)

        tk.Label(password_frame, text="新密码:", font=('Arial', 11), bg='#f0f0f0', width=8).pack(side='left')
        self.password_entry = tk.Entry(password_frame, font=('Arial', 11), show='*', relief='solid', bd=1)
        self.password_entry.pack(side='left', fill='x', expand=True, ipady=2)

        # 确认密码
        confirm_frame = tk.Frame(main_frame, bg='#f0f0f0')
        confirm_frame.pack(fill='x', pady=10)

        tk.Label(confirm_frame, text="确认密码:", font=('Arial', 11), bg='#f0f0f0', width=8).pack(side='left')
        self.confirm_entry = tk.Entry(confirm_frame, font=('Arial', 11), show='*', relief='solid', bd=1)
        self.confirm_entry.pack(side='left', fill='x', expand=True, ipady=2)

        # 按钮
        button_frame = tk.Frame(main_frame, bg='#f0f0f0')
        button_frame.pack(fill='x', pady=20)

        tk.Button(
            button_frame,
            text="重置",
            font=('Arial', 12, 'bold'),
            bg='#FF9800',
            fg='white',
            relief='flat',
            padx=20,
            command=self.reset_password
        ).pack(side='left', padx=10)

        tk.Button(
            button_frame,
            text="取消",
            font=('Arial', 12, 'bold'),
            bg='#f44336',
            fg='white',
            relief='flat',
            padx=20,
            command=self.go_back
        ).pack(side='right', padx=10)

    def reset_password(self):
        """处理密码重置"""
        username = self.username_entry.get().strip()
        password = self.password_entry.get()
        confirm_password = self.confirm_entry.get()

        # 验证输入
        if not username or not password or not confirm_password:
            messagebox.showerror("错误", "请填写所有字段")
            return

        # 检查用户是否存在
        user = db_manager.get_user_by_username(username)
        if not user:
            messagebox.showerror("错误", "账号不存在")
            return

        # 验证密码
        if len(password) < 8:
            messagebox.showerror("错误", "密码长度不能少于8位")
            return

        if not re.search(r'[a-z]', password) or not re.search(r'[A-Z]', password):
            messagebox.showerror("错误", "密码必须包含大小写字母")
            return

        if password != confirm_password:
            messagebox.showerror("错误", "两次输入的密码不一致")
            return

        # 更新密码
        success = db_manager.update_password(username, password)
        if success:
            messagebox.showinfo("成功", "密码重置成功！")
            self.go_back()  # 重置成功后返回登录页面
        else:
            messagebox.showerror("错误", "密码重置失败")

    def go_back(self):
        """返回登录页面"""
        self.window.destroy()
        self.login_app.root.deiconify()  # 显示登录窗口

    def on_closing(self):
        """窗口关闭事件"""
        self.go_back()


# import tkinter as tk
# from tkinter import ttk, filedialog, messagebox
# import os
# import json
# import yaml
# from typing import List, Dict, Any
# import threading
# import subprocess
# import sys


# class MainMenu:
#     def __init__(self, window, user_info, login_window):
#         self.window = window
#         self.user_info = user_info
#         self.login_window = login_window
#         self.avatar_image = None

#         # 训练相关属性
#         self.training_process = None
#         self.training_thread = None
#         self.is_training = False

#         # 默认训练参数
#         self.train_params = {
#             'model_yaml_path': r"D:\PycharmProject\ultralytics8.3\ultralytics\cfg\models\11\yolo11.yaml",
#             'data_yaml_path': r"D:\PycharmProject\ultralytics8.3\data.yaml",
#             'pre_model_name': r"D:\PycharmProject\ultralytics8.3\yolo11n.pt",
#             'epochs': 30,
#             'batch': 1,
#             'workers': 2,
#             'imgsz': 640,
#             'patience': 50,
#             'cache': False,
#             'device': '0',
#             'project': 'runs/train',
#             'name': 'exp'
#         }

#         self.create_ui()

#         # 绑定窗口关闭事件
#         self.window.protocol("WM_DELETE_WINDOW", self.on_closing)

#         # 创建菜单
#         self.create_menu()

#     def create_menu(self):
#         """创建主菜单栏"""
#         self.menubar = tk.Menu(self.window)
#         self.window.config(menu=self.menubar)

#         # 训练菜单
#         self.train_menu = tk.Menu(self.menubar, tearoff=0)
#         self.menubar.add_cascade(label="训练", menu=self.train_menu)

#         self.train_menu.add_command(
#             label="调整参数",
#             command=self.show_train_settings
#         )
#         self.train_menu.add_command(
#             label="开始训练",
#             command=self.start_training
#         )
#         self.train_menu.add_command(
#             label="停止训练",
#             command=self.stop_training
#         )

#     def show_train_settings(self):
#         """显示训练参数设置对话框"""
#         settings_window = tk.Toplevel(self.window)
#         settings_window.title("训练参数设置")
#         settings_window.geometry("900x600")
#         settings_window.resizable(True, True)
#         settings_window.grab_set()

#         # 主框架
#         main_frame = tk.Frame(settings_window)
#         main_frame.pack(fill='both', expand=True, padx=10, pady=10)

#         # 左侧参数设置区域
#         param_frame = tk.Frame(main_frame, relief='groove', bd=2)
#         param_frame.pack(side='left', fill='both', expand=True, padx=(0, 5))

#         tk.Label(param_frame, text="训练参数设置", font=('Arial', 14, 'bold')).pack(pady=10)

#         # 参数输入区域 (使用Canvas和Scrollbar支持滚动)
#         canvas = tk.Canvas(param_frame)
#         scrollbar = tk.Scrollbar(param_frame, orient="vertical", command=canvas.yview)
#         scrollable_frame = tk.Frame(canvas)

#         scrollable_frame.bind(
#             "<Configure>",
#             lambda e: canvas.configure(
#                 scrollregion=canvas.bbox("all")
#             )
#         )

#         canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
#         canvas.configure(yscrollcommand=scrollbar.set)

#         # 参数变量字典
#         self.param_vars = {}

#         # 文件路径参数
#         file_params = [
#             ("model_yaml_path", "模型配置文件", self.train_params['model_yaml_path']),
#             ("data_yaml_path", "数据集配置文件", self.train_params['data_yaml_path']),
#             ("pre_model_name", "预训练模型", self.train_params['pre_model_name'])
#         ]

#         for key, label, default in file_params:
#             row_frame = tk.Frame(scrollable_frame)
#             row_frame.pack(fill='x', pady=5, padx=10)

#             tk.Label(row_frame, text=label, width=15, anchor='w').pack(side='left')
#             var = tk.StringVar(value=default)
#             self.param_vars[key] = var
#             entry = tk.Entry(row_frame, textvariable=var)
#             entry.pack(side='left', fill='x', expand=True, padx=(5, 5))

#             # 添加文件选择按钮
#             btn = tk.Button(row_frame, text="浏览", command=lambda k=key: self.browse_file(k))
#             btn.pack(side='right')

#         # 训练参数
#         train_params = [
#             ("epochs", "训练轮数", self.train_params['epochs']),
#             ("batch", "批次大小", self.train_params['batch']),
#             ("workers", "工作线程", self.train_params['workers']),
#             ("imgsz", "图像尺寸", self.train_params['imgsz']),
#             ("patience", "耐心值", self.train_params['patience']),
#             ("device", "设备", self.train_params['device']),
#             ("project", "项目路径", self.train_params['project']),
#             ("name", "实验名称", self.train_params['name'])
#         ]

#         for key, label, default in train_params:
#             row_frame = tk.Frame(scrollable_frame)
#             row_frame.pack(fill='x', pady=5, padx=10)

#             tk.Label(row_frame, text=label, width=15, anchor='w').pack(side='left')
#             if isinstance(default, bool):
#                 var = tk.BooleanVar(value=default)
#             else:
#                 var = tk.StringVar(value=str(default))
#             self.param_vars[key] = var

#             if isinstance(default, bool):
#                 widget = tk.Checkbutton(row_frame, variable=var)
#             else:
#                 widget = tk.Entry(row_frame, textvariable=var)
#             widget.pack(side='left', fill='x', expand=True, padx=(5, 5))

#         # Cache选项
#         cache_frame = tk.Frame(scrollable_frame)
#         cache_frame.pack(fill='x', pady=5, padx=10)
#         tk.Label(cache_frame, text="缓存", width=15, anchor='w').pack(side='left')
#         cache_var = tk.BooleanVar(value=self.train_params['cache'])
#         self.param_vars['cache'] = cache_var
#         tk.Checkbutton(cache_frame, variable=cache_var).pack(side='left', padx=(5, 0))

#         # 布局调整
#         canvas.pack(side="left", fill="both", expand=True)
#         scrollbar.pack(side="right", fill="y")

#         # 右侧日志显示区域
#         log_frame = tk.Frame(main_frame, relief='groove', bd=2)
#         log_frame.pack(side='right', fill='both', expand=True, padx=(5, 0))

#         tk.Label(log_frame, text="训练日志", font=('Arial', 14, 'bold')).pack(pady=10)

#         # 日志文本框
#         self.log_text = tk.Text(log_frame, wrap=tk.WORD)
#         self.log_text.pack(fill='both', expand=True, padx=10, pady=(0, 10))

#         # 滚动条
#         log_scrollbar = tk.Scrollbar(self.log_text)
#         log_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
#         self.log_text.config(yscrollcommand=log_scrollbar.set)
#         log_scrollbar.config(command=self.log_text.yview)

#         # 按钮区域
#         button_frame = tk.Frame(param_frame)
#         button_frame.pack(fill='x', pady=10)

#         tk.Button(button_frame, text="保存参数", command=self.save_train_params, bg='#4CAF50', fg='white').pack(
#             side='left', padx=5)
#         tk.Button(button_frame, text="开始训练", command=self.start_training, bg='#2196F3', fg='white').pack(
#             side='left', padx=5)
#         tk.Button(button_frame, text="停止训练", command=self.stop_training, bg='#f44336', fg='white').pack(side='left',
#                                                                                                             padx=5)
#         tk.Button(button_frame, text="关闭", command=settings_window.destroy).pack(side='right', padx=5)

#     def browse_file(self, param_key):
#         """浏览文件"""
#         file_path = filedialog.askopenfilename(
#             title="选择文件",
#             filetypes=[("配置文件", "*.yaml *.yml"), ("模型文件", "*.pt"), ("所有文件", "*.*")]
#         )
#         if file_path:
#             self.param_vars[param_key].set(file_path)

#     def save_train_params(self):
#         """保存训练参数"""
#         try:
#             # 更新参数
#             for key, var in self.param_vars.items():
#                 if isinstance(var, tk.BooleanVar):
#                     self.train_params[key] = var.get()
#                 else:
#                     value = var.get()
#                     # 根据参数类型转换值
#                     if key in ['epochs', 'batch', 'workers', 'imgsz', 'patience']:
#                         self.train_params[key] = int(value)
#                     elif key in ['device', 'project', 'name', 'model_yaml_path', 'data_yaml_path', 'pre_model_name']:
#                         self.train_params[key] = value
#                     else:
#                         self.train_params[key] = value

#             messagebox.showinfo("成功", "训练参数已保存")
#         except ValueError as e:
#             messagebox.showerror("错误", f"参数格式错误: {str(e)}")

#     def start_training(self):
#         """开始训练"""
#         if self.is_training:
#             messagebox.showwarning("警告", "训练已在进行中")
#             return

#         # 保存当前参数
#         self.save_train_params()

#         # 检查必要文件是否存在
#         required_files = [
#             ('model_yaml_path', '模型配置文件'),
#             ('data_yaml_path', '数据集配置文件'),
#             ('pre_model_name', '预训练模型')
#         ]

#         for key, name in required_files:
#             if not os.path.exists(self.train_params[key]):
#                 messagebox.showerror("错误", f"{name}不存在: {self.train_params[key]}")
#                 return

#         # 在新线程中启动训练
#         self.is_training = True
#         self.training_thread = threading.Thread(target=self.run_training)
#         self.training_thread.daemon = True
#         self.training_thread.start()

#     def run_training(self):
#         """在子线程中运行训练"""
#         try:
#             # 清空日志
#             self.log_text.delete(1.0, tk.END)
#             self.append_log("开始训练...\n")
#             self.append_log(f"模型配置文件: {self.train_params['model_yaml_path']}\n")
#             self.append_log(f"数据集配置文件: {self.train_params['data_yaml_path']}\n")
#             self.append_log(f"预训练模型: {self.train_params['pre_model_name']}\n")
#             self.append_log("-" * 50 + "\n")

#             # 构建训练脚本
#             train_script = f'''
# import warnings
# warnings.filterwarnings("ignore")
# import sys
# import io
# # 设置标准输出编码
# sys.stdout.reconfigure(encoding='utf-8')
# sys.stderr.reconfigure(encoding='utf-8')

# from ultralytics import YOLO

# if __name__ == '__main__':
#     model = YOLO(r"{self.train_params['model_yaml_path']}")
#     model.load(r"{self.train_params['pre_model_name']}")
#     model.train(
#         data=r"{self.train_params['data_yaml_path']}",
#         imgsz={self.train_params['imgsz']},
#         epochs={self.train_params['epochs']},
#         batch={self.train_params['batch']},
#         workers={self.train_params['workers']},
#         device='{self.train_params['device']}',
#         optimizer='SGD',
#         amp=False,
#         cache={self.train_params['cache']},
#         mosaic=0.0,
#         close_mosaic=0,
#         project=r"{self.train_params['project']}",
#         name="{self.train_params['name']}",
#         patience={self.train_params['patience']}
#     )
# '''

#             # 写入临时脚本文件
#             script_path = "temp_train_script.py"
#             with open(script_path, 'w', encoding='utf-8') as f:
#                 f.write(train_script)

#             # 执行训练脚本
#             self.append_log("正在启动训练进程...\n")
#             self.training_process = subprocess.Popen(
#                 [sys.executable, script_path],
#                 stdout=subprocess.PIPE,
#                 stderr=subprocess.STDOUT,
#                 universal_newlines=True,
#                 encoding='utf-8',  # 指定编码
#                 bufsize=1
#             )

#             # 实时读取输出
#             while True:
#                 output = self.training_process.stdout.readline()
#                 if output == '' and self.training_process.poll() is not None:
#                     break
#                 if output:
#                     self.append_log(output)

#             # 等待进程结束
#             self.training_process.wait()

#             if self.training_process.returncode == 0:
#                 self.append_log("\n训练完成！\n")
#             else:
#                 self.append_log(f"\n训练出错，返回码: {self.training_process.returncode}\n")

#         except Exception as e:
#             self.append_log(f"训练过程中发生错误: {str(e)}\n")
#         finally:
#             self.is_training = False
#             # 清理临时文件
#             if os.path.exists("temp_train_script.py"):
#                 os.remove("temp_train_script.py")

#     def append_log(self, text):
#         """在主线程中更新日志显示"""
#         # 过滤掉可能的编码错误字符
#         try:
#             clean_text = str(text)
#         except:
#             clean_text = repr(text)

#         self.window.after(0, lambda: self.log_text.insert(tk.END, clean_text))
#         self.window.after(0, lambda: self.log_text.see(tk.END))

#     def stop_training(self):
#         """停止训练"""
#         if self.is_training and self.training_process:
#             try:
#                 self.training_process.terminate()
#                 self.training_process.wait(timeout=5)
#                 self.append_log("\n训练已停止\n")
#             except subprocess.TimeoutExpired:
#                 self.training_process.kill()
#                 self.append_log("\n训练进程已强制终止\n")
#             except Exception as e:
#                 self.append_log(f"\n停止训练时出错: {str(e)}\n")
#             finally:
#                 self.is_training = False
#         elif self.is_training:
#             self.is_training = False
#             self.append_log("\n训练已停止\n")
#         else:
#             messagebox.showinfo("提示", "当前没有正在进行的训练")

#     def create_ui(self):
#         """创建主菜单界面"""
#         # 创建主框架
#         main_frame = tk.Frame(self.window, bg='#f0f0f0')
#         main_frame.pack(fill='both', expand=True, padx=20, pady=20)

#         # 个人信息区域 - 添加颜色背景标记
#         info_frame = tk.Frame(main_frame, bg='#e3f2fd', relief='raised', bd=2)
#         info_frame.pack(fill='x', pady=(0, 5))

#         # 左侧欢迎信息
#         welcome_text = f"欢迎，{self.user_info['username']}！"
#         tk.Label(info_frame, text=welcome_text, font=('Arial', 14, 'bold'), bg='#e3f2fd', fg='#1976d2').pack(
#             side='left', padx=10, pady=10)

#         # 右侧头像和退出按钮
#         right_frame = tk.Frame(info_frame, bg='#e3f2fd')
#         right_frame.pack(side='right', padx=10, pady=5)

#         # 创建小头像显示画布（50x50）
#         self.avatar_canvas = tk.Canvas(right_frame, width=50, height=50, bg='white', highlightthickness=1,
#                                        highlightbackground='#1976d2')
#         self.avatar_canvas.pack(side='left', padx=(0, 10))
#         self.show_user_avatar()

#         # 退出登录按钮
#         tk.Button(
#             right_frame,
#             text="退出登录",
#             font=('Arial', 10, 'bold'),
#             bg='#f44336',
#             fg='white',
#             relief='flat',
#             padx=10,
#             pady=5,
#             command=self.logout
#         ).pack(side='left')

#         # 主显示区域
#         content_frame = tk.Frame(main_frame, bg='#fafafa', relief='groove', bd=2)
#         content_frame.pack(fill='both', expand=True, pady=(5, 0))

#         # 显示欢迎信息
#         welcome_frame = tk.Frame(content_frame, bg='#fafafa')
#         welcome_frame.pack(expand=True)

#         tk.Label(
#             welcome_frame,
#             text="目标检测训练系统",
#             font=('Arial', 24, 'bold'),
#             bg='#fafafa',
#             fg='#1976d2'
#         ).pack(pady=20)

#         tk.Label(
#             welcome_frame,
#             text="请选择上方菜单开始训练",
#             font=('Arial', 14),
#             bg='#fafafa',
#             fg='#666666'
#         ).pack()

#     def show_user_avatar(self):
#         """显示用户头像"""
#         avatar_path = self.user_info.get('avatar_path')

#         if avatar_path:
#             try:
#                 # 打开头像图片
#                 image = Image.open(avatar_path)
#                 # 调整图片大小以适应画布
#                 image = image.resize((40, 40), Image.LANCZOS)
#                 # 转换为Tkinter可用的格式
#                 self.avatar_image = ImageTk.PhotoImage(image)

#                 # 显示用户头像
#                 self.avatar_canvas.create_image(25, 25, image=self.avatar_image)
#             except Exception as e:
#                 print(f"加载用户头像失败: {e}")
#                 self.show_default_avatar()
#         else:
#             self.show_default_avatar()

#     def show_default_avatar(self):
#         """显示默认头像"""
#         # 创建默认头像
#         self.avatar_canvas.create_oval(10, 10, 40, 40, fill='#cccccc', outline='#999999')
#         self.avatar_canvas.create_text(25, 25, text="头像", font=('Arial', 10))

#     def logout(self):
#         """退出登录"""
#         # 停止训练
#         self.stop_training()

#         self.window.destroy()
#         self.login_window.deiconify()  # 显示登录窗口

#     def on_closing(self):
#         """窗口关闭事件"""
#         self.logout()


# '''class MainMenu:
#     def __init__(self, window, user_info, login_window):
#         self.window = window
#         self.user_info = user_info
#         self.login_window = login_window
#         self.avatar_image = None

#         self.create_ui()

#         # 绑定窗口关闭事件
#         self.window.protocol("WM_DELETE_WINDOW", self.on_closing)

#     def create_ui(self):
#         """创建主菜单界面"""
#         # 创建主框架
#         main_frame = tk.Frame(self.window, bg='#f0f0f0')
#         main_frame.pack(fill='both', expand=True, padx=20, pady=20)

#         # 个人信息区域 - 添加颜色背景标记
#         info_frame = tk.Frame(main_frame, bg='#e3f2fd', relief='raised', bd=2)
#         info_frame.pack(fill='x', pady=(0, 5))  # 进一步减小底部边距

#         # 左侧欢迎信息
#         welcome_text = f"欢迎，{self.user_info['username']}！"
#         tk.Label(info_frame, text=welcome_text, font=('Arial', 14, 'bold'), bg='#e3f2fd', fg='#1976d2').pack(
#             side='left', padx=10, pady=10)

#         # 右侧头像和退出按钮
#         right_frame = tk.Frame(info_frame, bg='#e3f2fd')
#         right_frame.pack(side='right', padx=10, pady=5)

#         # 创建小头像显示画布（50x50）
#         self.avatar_canvas = tk.Canvas(right_frame, width=50, height=50, bg='white', highlightthickness=1,
#                                        highlightbackground='#1976d2')
#         self.avatar_canvas.pack(side='left', padx=(0, 10))
#         self.show_user_avatar()

#         # 退出登录按钮
#         tk.Button(
#             right_frame,
#             text="退出登录",
#             font=('Arial', 10, 'bold'),
#             bg='#f44336',
#             fg='white',
#             relief='flat',
#             padx=10,
#             pady=5,
#             command=self.logout
#         ).pack(side='left')

#         # 功能按钮区域容器 - 用颜色框框起来
#         button_group_frame = tk.Frame(main_frame, bg='#fafafa', relief='groove', bd=2)
#         button_group_frame.pack(fill='both', expand=True, pady=(5, 0))  # 进一步减小顶部边距

#         # 功能按钮容器 - 在区域内居中
#         button_container = tk.Frame(button_group_frame, bg='#fafafa')
#         button_container.pack(anchor='n', pady=20)

#         # 创建6个功能按钮，左对齐排列
#         self.buttons = []
#         function_names = ["文件", "模型", "数据", "训练", "推理", "关于"]
#         colors = ['#2196F3', '#4CAF50', '#FF9800', '#9C27B0', '#E91E63', '#00BCD4']

#         # 创建按钮框架并左对齐
#         buttons_frame = tk.Frame(button_container, bg='#fafafa')
#         buttons_frame.pack()

#         # 按钮按一行排列，左对齐
#         for i in range(6):
#             btn = tk.Button(
#                 buttons_frame,
#                 text=function_names[i],
#                 font=('黑体', 12),
#                 bg=colors[i],
#                 fg='white',
#                 # 设置按钮大小
#                 width=6,  # 设置按钮宽度（字符数）
#                 height=1,  # 设置按钮高度（行数）

#                 relief='flat',
#                 padx=15,
#                 pady=2,
#             )
#             btn.pack(side='left', padx=10, pady=5)  # 进一步减小 pady 值使按钮更靠近信息框
#             self.buttons.append(btn)

#     def show_user_avatar(self):
#         """显示用户头像"""
#         avatar_path = self.user_info.get('avatar_path')

#         if avatar_path:
#             try:
#                 # 打开头像图片
#                 image = Image.open(avatar_path)
#                 # 调整图片大小以适应画布
#                 image = image.resize((40, 40), Image.LANCZOS)
#                 # 转换为Tkinter可用的格式
#                 self.avatar_image = ImageTk.PhotoImage(image)

#                 # 显示用户头像
#                 self.avatar_canvas.create_image(25, 25, image=self.avatar_image)
#             except Exception as e:
#                 print(f"加载用户头像失败: {e}")
#                 self.show_default_avatar()
#         else:
#             self.show_default_avatar()

#     def show_default_avatar(self):
#         """显示默认头像"""
#         # 创建默认头像
#         self.avatar_canvas.create_oval(10, 10, 40, 40, fill='#cccccc', outline='#999999')
#         self.avatar_canvas.create_text(25, 25, text="头像", font=('Arial', 10))

#     def logout(self):
#         """退出登录"""
#         self.window.destroy()
#         self.login_window.deiconify()  # 显示登录窗口

#     def on_closing(self):
#         """窗口关闭事件"""
#         self.logout()'''


if __name__ == "__main__":
    root = tk.Tk()
    app = LoginApp(root)
    root.mainloop()
