import grpc
import logging
from google.protobuf.timestamp_pb2 import Timestamp
from PB2 import service_ms_test_interface_pb2_grpc
import test_interface_pb2
import type_pb2

logger = logging.getLogger(__name__)

def set_output(server: str, device_id: str, dut_position: int, alias: str, state: bool, timeout: int = 10):
    logger.info(f"SetOutput called: server={server}, device_id={device_id}, dut_position={dut_position}, alias={alias}, state={state}")
    try:
        ts = Timestamp()
        session = type_pb2.SessionId(device_id=device_id, start_time=ts)
        request = test_interface_pb2.IORequest(session=session, dut_position=dut_position, alias=alias, state=state)
        logger.debug(f"Request: {request}")
        with grpc.insecure_channel(server) as channel:
            stub = service_ms_test_interface_pb2_grpc.TestInterfaceGPIOServiceStub(channel)
            response = stub.SetOutput(request, timeout=timeout)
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

def get_input(server: str, device_id: str, dut_position: int, alias: str, timeout: int = 10):
    """Get GPIO input state. Returns (success, state, message)"""
    logger.info(f"GetInput called: server={server}, device_id={device_id}, dut_position={dut_position}, alias={alias}")
    try:
        ts = Timestamp()
        session = type_pb2.SessionId(device_id=device_id, start_time=ts)
        request = test_interface_pb2.IORequest(session=session, dut_position=dut_position, alias=alias, state=False)  # state ignored for input
        logger.debug(f"Request: {request}")
        with grpc.insecure_channel(server) as channel:
            stub = service_ms_test_interface_pb2_grpc.TestInterfaceGPIOServiceStub(channel)
            response = stub.GetInput(request, timeout=timeout)
            logger.debug(f"Response: status={response.status}, state={response.state}")
        if response.status.code == 0:
            return True, response.state, f"OK - {response.status.message}"
        else:
            return False, False, f"Error code {response.status.code}: {response.status.message}"
    except grpc.RpcError as e:
        logger.error(f"gRPC error: {e.code()} - {e.details()}")
        return False, False, f"gRPC error: {e.code()} - {e.details()}"
    except Exception as e:
        logger.exception(f"Exception: {e}")
        return False, False, f"Exception: {e}"

def set_safe_defaults(server: str, device_id: str, dut_position: int, timeout: int = 10):
    """Set IO pins to safe default state."""
    logger.info(f"SetSafeDefaults called: server={server}, device_id={device_id}, dut_position={dut_position}")
    try:
        ts = Timestamp()
        session = type_pb2.SessionId(device_id=device_id, start_time=ts)
        request = test_interface_pb2.IOSafeDefaultsRequest(session=session, dut_position=dut_position)
        logger.debug(f"Request: {request}")
        with grpc.insecure_channel(server) as channel:
            stub = service_ms_test_interface_pb2_grpc.TestInterfaceGPIOServiceStub(channel)
            response = stub.SetSafeDefaults(request, timeout=timeout)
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