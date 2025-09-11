import socket
import os
import struct
import tkinter as tk
from tkinter import ttk, filedialog, messagebox, scrolledtext
import threading

class SocketServer:
    def __init__(self):
        self.server = None
        self.client_socket = None
        self.running = False
        self.save_directory = r"D:\大四上\result"
        
        # 创建GUI界面
        self.root = tk.Tk()
        self.root.title("Socket服务器 - 接收预测结果")
        self.root.geometry("600x500")
        
        self.setup_ui()
        
        # 确保保存目录存在
        os.makedirs(self.save_directory, exist_ok=True)
        
    def setup_ui(self):
        # 主框架
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # 服务器状态框架
        status_frame = ttk.LabelFrame(main_frame, text="服务器状态", padding="10")
        status_frame.grid(row=0, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=(0, 10))
        
        self.status_label = ttk.Label(status_frame, text="服务器未启动")
        self.status_label.grid(row=0, column=0, sticky=tk.W)
        
        self.start_button = ttk.Button(status_frame, text="启动服务器", command=self.start_server)
        self.start_button.grid(row=0, column=1, padx=(10, 0))
        
        self.stop_button = ttk.Button(status_frame, text="停止服务器", command=self.stop_server, state="disabled")
        self.stop_button.grid(row=0, column=2, padx=(10, 0))
        
        # 保存路径框架
        path_frame = ttk.LabelFrame(main_frame, text="保存路径设置", padding="10")
        path_frame.grid(row=1, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=(0, 10))
        
        ttk.Label(path_frame, text="保存目录:").grid(row=0, column=0, sticky=tk.W)
        self.path_entry = ttk.Entry(path_frame, width=50)
        self.path_entry.grid(row=0, column=1, padx=(10, 10), sticky=(tk.W, tk.E))
        self.path_entry.insert(0, self.save_directory)
        
        browse_button = ttk.Button(path_frame, text="浏览", command=self.browse_directory)
        browse_button.grid(row=0, column=2, padx=(0, 10))
        
        update_button = ttk.Button(path_frame, text="更新路径", command=self.update_save_path)
        update_button.grid(row=0, column=3)
        
        # 日志显示区域
        log_frame = ttk.LabelFrame(main_frame, text="接收日志", padding="10")
        log_frame.grid(row=2, column=0, columnspan=2, sticky=(tk.W, tk.E, tk.N, tk.S), pady=(0, 10))
        
        self.log_text = scrolledtext.ScrolledText(log_frame, width=70, height=20)
        self.log_text.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # 配置网格权重
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        main_frame.columnconfigure(1, weight=1)
        main_frame.rowconfigure(2, weight=1)
        status_frame.columnconfigure(0, weight=1)
        path_frame.columnconfigure(1, weight=1)
        log_frame.columnconfigure(0, weight=1)
        log_frame.rowconfigure(0, weight=1)
        
    def browse_directory(self):
        """浏览目录"""
        directory = filedialog.askdirectory(initialdir=self.save_directory)
        if directory:
            self.path_entry.delete(0, tk.END)
            self.path_entry.insert(0, directory)
            
    def update_save_path(self):
        """更新保存路径"""
        new_path = self.path_entry.get().strip()
        if new_path:
            self.save_directory = new_path
            os.makedirs(self.save_directory, exist_ok=True)
            self.log_message(f"保存路径已更新为: {self.save_directory}")
        else:
            messagebox.showwarning("警告", "路径不能为空")
            
    def log_message(self, message):
        """在日志区域添加消息"""
        self.log_text.insert(tk.END, f"{message}\n")
        self.log_text.see(tk.END)
        self.root.update_idletasks()
        
    def start_server(self):
        """启动服务器"""
        try:
            self.server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            self.server.bind(('localhost', 9999))
            self.server.listen(1)
            self.running = True
            
            self.status_label.config(text="服务器运行中...")
            self.start_button.config(state="disabled")
            self.stop_button.config(state="normal")
            
            self.log_message("服务器已启动，等待客户端连接...")
            
            # 在新线程中监听连接
            threading.Thread(target=self.listen_for_connections, daemon=True).start()
            
        except Exception as e:
            messagebox.showerror("错误", f"启动服务器失败: {e}")
            
    def listen_for_connections(self):
        """监听客户端连接"""
        while self.running:
            try:
                self.client_socket, address = self.server.accept()
                self.log_message(f"客户端已连接: {address}")
                
                # 在新线程中处理文件接收
                threading.Thread(target=self.receive_files, daemon=True).start()
                
            except Exception as e:
                if self.running:
                    self.log_message(f"接受连接时出错: {e}")
                    
    def receive_files(self):
        """接收文件"""
        try:
            while self.running and self.client_socket:
                # 接收文件名长度
                filename_len_data = self.recv_all(4)
                if not filename_len_data:
                    break
                    
                filename_len = struct.unpack('!I', filename_len_data)[0]
                
                # 接收文件名
                filename_bytes = self.recv_all(filename_len)
                if not filename_bytes:
                    break
                    
                filename = filename_bytes.decode('utf-8')
                
                # 接收文件大小
                file_size_data = self.recv_all(8)
                if not file_size_data:
                    break
                    
                file_size = struct.unpack('!Q', file_size_data)[0]
                
                self.log_message(f"正在接收文件: {filename}, 大小: {file_size} 字节")
                
                # 接收文件内容
                file_path = os.path.join(self.save_directory, filename)
                with open(file_path, 'wb') as f:
                    remaining = file_size
                    while remaining > 0:
                        chunk_size = min(4096, remaining)
                        chunk = self.recv_all(chunk_size)
                        if not chunk:
                            raise Exception("文件接收不完整")
                        f.write(chunk)
                        remaining -= len(chunk)
                        
                self.log_message(f"文件保存成功: {file_path}")
                messagebox.showinfo("保存成功", f"文件已保存至: {file_path}")
                
        except Exception as e:
            self.log_message(f"接收文件时出错: {e}")
        finally:
            if self.client_socket:
                self.client_socket.close()
                self.client_socket = None
                
    def recv_all(self, n):
        """确保接收指定数量的字节"""
        data = b''
        while len(data) < n:
            packet = self.client_socket.recv(n - len(data))
            if not packet:
                return None
            data += packet
        return data
        
    def stop_server(self):
        """停止服务器"""
        self.running = False
        if self.client_socket:
            self.client_socket.close()
            self.client_socket = None
        if self.server:
            self.server.close()
            self.server = None
            
        self.status_label.config(text="服务器已停止")
        self.start_button.config(state="normal")
        self.stop_button.config(state="disabled")
        self.log_message("服务器已停止")
        
    def run(self):
        """运行服务器GUI"""
        self.root.mainloop()

if __name__ == "__main__":
    server = SocketServer()
    server.run()