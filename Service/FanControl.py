import grpc
import logging
from google.protobuf.timestamp_pb2 import Timestamp
from PB2 import service_ms_test_interface_pb2_grpc
from PB2 import test_interface_pb2
from PB2 import type_pb2

logger = logging.getLogger(__name__)

def set_fan_speed(server: str, device_id: str, dut_position: int,
                  alias: str, speed: int, timeout: int = 10):
    """
    Set fan speed (0-100%).
    Returns (success: bool, message: str)
    """
    logger.info(f"SetFanSpeed called: server={server}, device_id={device_id}, dut_position={dut_position}, alias={alias}, speed={speed}")
    try:
        ts = Timestamp()
        session = type_pb2.SessionId(device_id=device_id, start_time=ts)
        request = test_interface_pb2.SetFanSpeedRequest(
            session=session,
            dut_position=dut_position,
            alias=alias,
            speed=speed
        )
        logger.debug(f"Request: {request}")
        with grpc.insecure_channel(server) as channel:
            stub = service_ms_test_interface_pb2_grpc.TestInterfaceFanControlServiceStub(channel)
            response = stub.SetFanSpeed(request, timeout=timeout)
            logger.debug(f"Response: code={response.code}, message={response.message}")
        if response.code == 0:
            return True, f"OK - {response.message}"
        else:
            return False, f"Error code {response.code}: {response.message}"
    except grpc.RpcError as e:
        logger.error(f"gRPC error: {e.code()} - {e.details()}")
        return False, f"gRPC error: {e.code()} - {e.details()}"
    except Exception as e:
        logger.exception(f"Exception: {e}")
        return False, f"Exception: {e}"

def read_fan_speed(server: str, device_id: str, dut_position: int,
                   alias: str, timeout: int = 10):
    """
    Read current fan speed.
    Returns (success: bool, speed: int, message: str)
    """
    logger.info(f"ReadFanSpeed called: server={server}, device_id={device_id}, dut_position={dut_position}, alias={alias}")
    try:
        ts = Timestamp()
        session = type_pb2.SessionId(device_id=device_id, start_time=ts)
        request = test_interface_pb2.ReadFanSpeedRequest(
            session=session,
            dut_position=dut_position,
            alias=alias
        )
        logger.debug(f"Request: {request}")
        with grpc.insecure_channel(server) as channel:
            stub = service_ms_test_interface_pb2_grpc.TestInterfaceFanControlServiceStub(channel)
            response = stub.ReadFanSpeed(request, timeout=timeout)
            logger.debug(f"Response: status={response.status}, speed={response.speed}")
        if response.status.code == 0:
            return True, response.speed, f"OK - {response.status.message}"
        else:
            return False, 0, f"Error code {response.status.code}: {response.status.message}"
    except grpc.RpcError as e:
        logger.error(f"gRPC error: {e.code()} - {e.details()}")
        return False, 0, f"gRPC error: {e.code()} - {e.details()}"
    except Exception as e:
        logger.exception(f"Exception: {e}")
        return False, 0, f"Exception: {e}"

def read_fan_info(server: str, device_id: str, dut_position: int,
                  timeout: int = 10):
    """
    Read all fan info.
    Returns (success: bool, fan_info_list: list of dict, message: str)
    Each dict contains: fan_detected, current, pwm_speed, fan_name
    """
    logger.info(f"ReadFanInfo called: server={server}, device_id={device_id}, dut_position={dut_position}")
    try:
        ts = Timestamp()
        session = type_pb2.SessionId(device_id=device_id, start_time=ts)
        request = test_interface_pb2.ReadFanInfoRequest(
            session=session,
            dut_position=dut_position
        )
        logger.debug(f"Request: {request}")
        with grpc.insecure_channel(server) as channel:
            stub = service_ms_test_interface_pb2_grpc.TestInterfaceFanControlServiceStub(channel)
            response = stub.ReadFanInfo(request, timeout=timeout)
            logger.debug(f"Response received: {response}")
        info_list = []
        for info in response.info:
            info_list.append({
                'fan_detected': info.fan_detected,
                'current': info.current,
                'pwm_speed': info.pwm_speed,
                'fan_name': info.fan_name
            })
        return True, info_list, "Success"
    except grpc.RpcError as e:
        logger.error(f"gRPC error: {e.code()} - {e.details()}")
        return False, [], f"gRPC error: {e.code()} - {e.details()}"
    except Exception as e:
        logger.exception(f"Exception: {e}")
        return False, [], f"Exception: {e}"