# core/config.py
import sys
import os

# 是否在打包环境中运行
IS_FROZEN = getattr(sys, 'frozen', False)

# 日志终端端口
LOG_PORT = 19999

# 测试用例保存文件名（存放于用户当前工作目录）
TEST_CASES_FILE = "test_cases.json"

# 服务器配置（显示名称，IP起始-结束，端口）
SERVER_CONFIGS = [
    ("TIB3", range(61, 69), 50050),
    ("TCPe", range(71, 79), 50051),
]

def get_resource_path(relative_path):
    """获取资源文件的绝对路径（兼容开发环境和 PyInstaller 打包）"""
    if IS_FROZEN:
        # PyInstaller 打包后，资源文件被解压到 sys._MEIPASS
        base_path = sys._MEIPASS
    else:
        base_path = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base_path, relative_path)