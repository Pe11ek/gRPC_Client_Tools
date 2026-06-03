# core/log_setup.py
import logging
import socket
import subprocess
import sys
import os
import time
import shutil
import tempfile
from .config import LOG_PORT, IS_FROZEN

_log_process = None
_temp_script_path = None

def start_log_terminal():
    global _log_process

    if IS_FROZEN:
        # ---------- 打包环境 ----------
        # 从 PyInstaller 临时目录中获取嵌入的 log_server.exe
        bundled_server = os.path.join(sys._MEIPASS, "log_server.exe")
        if os.path.exists(bundled_server):
            # 复制到系统临时目录
            temp_dir = tempfile.gettempdir()
            temp_server = os.path.join(temp_dir, "gRPC_log_server.exe")
            # 删除可能残留的旧文件
            if os.path.exists(temp_server):
                try:
                    os.remove(temp_server)
                except:
                    pass
            shutil.copy2(bundled_server, temp_server)
            # 启动日志服务器，创建新控制台窗口
            try:
                _log_process = subprocess.Popen(
                    [temp_server],
                    creationflags=subprocess.CREATE_NEW_CONSOLE,
                    stdout=None, stderr=None, stdin=None
                )
            except Exception as e:
                print(f"启动日志服务器失败: {e}", file=sys.stderr)
                _log_process = None
            time.sleep(1)
            return
        # 回退方案：如果没有嵌入，则尝试通过主 exe 的 --log-server 参数启动
        exe_path = sys.executable
        try:
            _log_process = subprocess.Popen(
                [exe_path, "--log-server"],
                creationflags=subprocess.CREATE_NEW_CONSOLE,
                stdout=None, stderr=None, stdin=None
            )
        except Exception as e:
            print(f"启动日志子进程失败: {e}", file=sys.stderr)
            _log_process = None
        time.sleep(1)
    else:
        # ---------- 开发环境（保持不变）----------
        global _temp_script_path
        script_content = f'''import socket
import sys
server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
server.bind(('127.0.0.1', {LOG_PORT}))
server.listen(5)
print("Log server listening on 127.0.0.1:{LOG_PORT}", flush=True)
while True:
    conn, addr = server.accept()
    with conn:
        while True:
            data = conn.recv(4096)
            if not data:
                break
            sys.stdout.write(data.decode('utf-8'))
            sys.stdout.flush()
'''
        _temp_script_path = os.path.join(os.environ['TEMP'], '_grpc_log_server.py')
        with open(_temp_script_path, 'w', encoding='utf-8') as f:
            f.write(script_content)

        if sys.platform == "win32":
            cmd = f'start cmd /k python "{_temp_script_path}"'
            _log_process = subprocess.Popen(cmd, shell=True)
        else:
            try:
                cmd = ['gnome-terminal', '--', 'python', _temp_script_path]
                _log_process = subprocess.Popen(cmd)
            except FileNotFoundError:
                try:
                    cmd = ['xterm', '-e', 'python', _temp_script_path]
                    _log_process = subprocess.Popen(cmd)
                except FileNotFoundError:
                    print("无法自动打开终端，日志将无法显示", file=sys.stderr)
                    _log_process = None
        time.sleep(1)


class LogSocketHandler(logging.Handler):
    def __init__(self, host, port):
        super().__init__()
        self.host = host
        self.port = port
        self.sock = None
        self.connect()

    def connect(self):
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        try:
            self.sock.connect((self.host, self.port))
        except:
            self.sock = None

    def emit(self, record):
        if self.sock is None:
            self.connect()
        if self.sock:
            try:
                msg = self.format(record) + "\n"
                self.sock.send(msg.encode('utf-8'))
            except:
                pass


def setup_logging():
    root_logger = logging.getLogger()
    root_logger.setLevel(logging.DEBUG)
    formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')

    socket_handler = LogSocketHandler('127.0.0.1', LOG_PORT)
    socket_handler.setFormatter(formatter)
    root_logger.addHandler(socket_handler)

    if not IS_FROZEN:
        console_handler = logging.StreamHandler()
        console_handler.setFormatter(formatter)
        root_logger.addHandler(console_handler)

    return root_logger


def cleanup_log_terminal():
    global _log_process, _temp_script_path
    if _log_process:
        try:
            _log_process.terminate()
            _log_process.wait(timeout=2)
        except:
            try:
                _log_process.kill()
            except:
                pass
        _log_process = None

    if not IS_FROZEN and _temp_script_path and os.path.exists(_temp_script_path):
        try:
            os.remove(_temp_script_path)
        except:
            pass