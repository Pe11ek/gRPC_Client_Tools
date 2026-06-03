# testbench/step_executor.py
import logging
import time
import socket
import threading
import concurrent.futures
from typing import Tuple, Optional

from core.rpc_registry import RPC_REGISTRY
from Service.PSUController import PSUController
from Service.TelnetService import execute_telnet_command

def execute_step(step: dict, server: str, abort_flag: Optional[threading.Event] = None) -> Tuple[bool, str]:
    service = step["service"]
    rpc = step["rpc"]
    params = step["params"].copy()
    step_name = step.get('name', f"{service}.{rpc}")

    if abort_flag and abort_flag.is_set():
        return False, "Aborted"

    # 1. 系统内置延时步骤
    if service == "System" and rpc == "Delay":
        delay_ms = params.get("delay_ms", 0)
        logging.info(f"Delaying for {delay_ms} ms")
        if abort_flag:
            interval = 0.1
            remaining = delay_ms / 1000.0
            while remaining > 0 and not abort_flag.is_set():
                sleep_time = min(interval, remaining)
                time.sleep(sleep_time)
                remaining -= sleep_time
            if abort_flag.is_set():
                return False, "Aborted"
        else:
            time.sleep(delay_ms / 1000.0)
        return True, "Delay finished"

    # 2. Telnet 命令步骤（新增）
    if service == "Telnet" and rpc == "ExecuteCommand":
        return execute_telnet_command(**params)

    # 3. 内部 PSU 命令
    if service == "Internal" and rpc == "PSUCommand":
        return _execute_psu_command(params, step_name, abort_flag)

    # 4. 普通 gRPC 调用
    rpc_info = RPC_REGISTRY.get(service, {}).get(rpc)
    if not rpc_info:
        return False, "RPC not found"

    func = rpc_info["func"]
    if "server" in rpc_info.get("params", {}):
        params["server"] = server

    try:
        with concurrent.futures.ThreadPoolExecutor(max_workers=1) as executor:
            future = executor.submit(func, **params)
            result = future.result(timeout=30)
    except concurrent.futures.TimeoutError:
        logging.error(f"{service}.{rpc} timed out after 30 seconds")
        return False, "Timeout"
    except Exception as e:
        logging.error(f"{service}.{rpc} exception: {e}", exc_info=True)
        return False, str(e)

    if isinstance(result, tuple) and len(result) >= 2:
        success = bool(result[0])
        msg = str(result[1]) if len(result) > 1 else ""
        if success:
            logging.info(f"{service}.{rpc} SUCCESS: {msg}")
        else:
            logging.error(f"{service}.{rpc} FAILED: {msg}")
        return success, msg
    else:
        logging.info(f"{service}.{rpc} returned: {result}")
        return True, str(result)


def _execute_psu_command(params: dict, step_name: str, abort_flag: Optional[threading.Event] = None) -> Tuple[bool, str]:
    # 保持原有 PSU 实现不变...
    conn_type = params.get('type')
    address = params.get('address')
    port = params.get('port', 5025)
    command = params.get('command')
    expected = params.get('expected', '')

    psu = PSUController()
    try:
        if conn_type == 'ethernet':
            success, msg = psu.connect_ethernet(address, port)
        else:
            try:
                gpib_addr = int(address)
                success, msg = psu.connect_gpib(gpib_addr)
            except ValueError:
                success, msg = False, "Invalid GPIB address"
        if not success:
            return False, msg
        resp = psu.send_command(command)
        if psu.sock:
            psu.sock.settimeout(1.0)
            try:
                extra = psu.sock.recv(1024).decode('latin-1').strip()
                if extra:
                    resp += extra
            except socket.timeout:
                pass
            except Exception:
                pass
        psu.disconnect()
        if expected and expected not in resp:
            return False, f"Expected '{expected}' not in response"
        return True, resp
    except Exception as e:
        logging.error(f"PSU error: {e}")
        return False, str(e)
    finally:
        try:
            psu.disconnect()
        except:
            pass