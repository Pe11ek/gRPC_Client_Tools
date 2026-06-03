# main_gui.py
import sys
import os
import argparse

# 添加项目根目录到 sys.path（开发环境）
sys.path.insert(0, os.path.dirname(__file__))
# 添加 PB2 目录
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'PB2'))

def run_log_server():
    import socket
    import sys
    if sys.stdout is None:
        import io
        sys.stdout = io.TextIOWrapper(io.BytesIO(), encoding='utf-8')
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server.bind(('127.0.0.1', 19999))
    server.listen(5)
    print("Log server listening on 127.0.0.1:19999", flush=True)
    while True:
        conn, addr = server.accept()
        with conn:
            while True:
                data = conn.recv(4096)
                if not data:
                    break
                sys.stdout.write(data.decode('utf-8'))
                sys.stdout.flush()

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--log-server", action="store_true", help="Run as log server only")
    args = parser.parse_args()

    if args.log_server:
        run_log_server()
        sys.exit(0)

    # ---------- 正常启动 GUI ----------
    from core.log_setup import start_log_terminal, setup_logging
    from core.app import MainApplication
    import tkinter as tk

    # 启动独立日志终端（会在新窗口运行日志服务器）
    start_log_terminal()
    # 配置日志系统（会通过 Socket 发送日志到上述终端）
    setup_logging()

    # 创建主窗口
    root = tk.Tk()
    root.attributes('-topmost', True)
    # 短暂置顶后取消，避免一直置顶
    root.after(500, lambda: root.attributes('-topmost', False))
    app = MainApplication(root)
    root.mainloop()