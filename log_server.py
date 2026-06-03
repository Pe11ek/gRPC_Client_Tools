# log_server.py
import socket
import sys

def main():
    # 修复可能缺失的 stdout（安全起见）
    if sys.stdout is None:
        import io
        sys.stdout = io.TextIOWrapper(io.BytesIO(), encoding='utf-8')
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server.bind(('127.0.0.1', 19999))
    server.listen(5)
    sys.stdout.write("Log server listening on 127.0.0.1:19999\n")
    sys.stdout.flush()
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
    main()