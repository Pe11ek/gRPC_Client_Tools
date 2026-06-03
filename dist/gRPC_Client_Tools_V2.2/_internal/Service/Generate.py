import os
import re
import sys

# ========== 配置 ==========
PROTO_FILE = "../protos/service_ms_test_interface.proto"  # 请确认此文件在项目根目录
OUTPUT_DIR = "rpc_clients"                       # 生成的脚本存放目录

# 脚本模板（确保导入了常用的 pb2 模块）
TEMPLATE = '''#!/usr/bin/env python3
import argparse
import logging
import grpc
from google.protobuf.timestamp_pb2 import Timestamp
import service_ms_test_interface_pb2_grpc
import test_interface_pb2
import type_pb2
import common_enums_pb2

def parse_args():
    parser = argparse.ArgumentParser(description="Call {service_name}.{rpc_name}")
    parser.add_argument("--device_id", default="1", help="Device ID")
    parser.add_argument("--dut_position", type=int, default=1, help="DUT position")
    parser.add_argument("--server", default="192.168.2.61:50050", help="gRPC server address")
    # TODO: Add RPC-specific arguments here (e.g., --alias, --state)
    return parser.parse_args()

def run():
    args = parse_args()
    ts = Timestamp()
    session = type_pb2.SessionId(device_id=args.device_id, start_time=ts)
    # Build request object (modify according to the actual message definition)
    request = test_interface_pb2.{request_msg}(
        session=session,
        dut_position=args.dut_position
        # Set additional fields as needed
    )
    print(f"Connecting to server: {{args.server}}")
    print(f"Calling {service_name}.{rpc_name} ...")
    try:
        with grpc.insecure_channel(args.server) as channel:
            stub = service_ms_test_interface_pb2_grpc.{stub_class}(channel)
            response = stub.{rpc_name}(request)
        print("\\n====== Response ======")
        print(response)
    except grpc.RpcError as e:
        print(f"gRPC call failed: {{e.code()}} - {{e.details()}}")
    except Exception as e:
        print(f"Error: {{e}}")

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    run()
'''


def ensure_proto_file():
    """确认 proto 文件存在，若不在当前目录则尝试向上查找"""
    global PROTO_FILE   # 必须先声明，才能修改它
    if os.path.exists(PROTO_FILE):
        return True
    # 向上查找两级目录（适配 PyCharm 可能将工作目录设为项目根目录的情况）
    for parent in ["..", "../.."]:
        path = os.path.join(parent, PROTO_FILE)
        if os.path.exists(path):
            PROTO_FILE = path
            return True
    print(f"Error: Cannot find {PROTO_FILE} in current or parent directories.")
    print(f"Current working directory: {os.getcwd()}")
    return False


def extract_services(proto_path):
    """解析 proto 文件，返回服务列表"""
    with open(proto_path, 'r', encoding='utf-8') as f:
        raw = f.read()

    # 去除单行和多行注释（避免正则误匹配）
    raw = re.sub(r'//.*', '', raw)                     # 单行注释
    raw = re.sub(r'/\*.*?\*/', '', raw, flags=re.DOTALL)  # 多行注释

    # 匹配服务块 (允许花括号内包含换行)
    service_pattern = re.compile(r'service\s+(\w+)\s*\{([^}]+)\}', re.DOTALL)
    rpc_pattern = re.compile(r'rpc\s+(\w+)\s*\(\s*([.\w]+)\s*\)\s*returns\s*\(\s*([.\w]+)\s*\)')

    services = []
    for m in service_pattern.finditer(raw):
        service_name = m.group(1)
        body = m.group(2)
        rpcs = []
        for rpc_match in rpc_pattern.finditer(body):
            rpc_name, req_type, resp_type = rpc_match.groups()
            # 提取消息的短名称（去掉包前缀）
            req_short = req_type.split('.')[-1]
            rpcs.append((rpc_name, req_short, resp_type))
        if rpcs:
            services.append((service_name, rpcs))
    return services


def generate_clients():
    if not ensure_proto_file():
        sys.exit(1)

    if not os.path.exists(OUTPUT_DIR):
        os.makedirs(OUTPUT_DIR)
        print(f"Created output directory: {OUTPUT_DIR}")

    services = extract_services(PROTO_FILE)
    if not services:
        print("No services found. Please check the proto file syntax.")
        print(f"Tried to parse: {PROTO_FILE}")
        sys.exit(1)

    total = 0
    for service_name, rpcs in services:
        stub_class = f"{service_name}Stub"
        for rpc_name, req_msg, _ in rpcs:
            filename = f"{service_name}_{rpc_name}.py".lower()
            out_path = os.path.join(OUTPUT_DIR, filename)
            content = TEMPLATE.format(
                service_name=service_name,
                rpc_name=rpc_name,
                request_msg=req_msg,
                stub_class=stub_class
            )
            with open(out_path, 'w', encoding='utf-8') as f:
                f.write(content)
            print(f"Generated: {out_path}")
            total += 1
    print(f"\nSuccessfully generated {total} RPC client scripts in '{OUTPUT_DIR}'")


if __name__ == "__main__":
    generate_clients()