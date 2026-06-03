# Service/UartService.py
import grpc
import logging
import json
from google.protobuf.timestamp_pb2 import Timestamp
from PB2 import service_ms_test_interface_pb2_grpc
import test_interface_pb2
import type_pb2
import common_enums_pb2

logger = logging.getLogger(__name__)

def _convert_direction(direction):
    """Convert direction string to integer, or return integer unchanged."""
    if isinstance(direction, str):
        d = direction.strip().lower()
        if d in ("to dut", "to_dut", "todut"):
            return 1
        elif d in ("from dut", "from_dut", "fromdut"):
            return 2
        else:
            try:
                return int(direction)
            except:
                return 1
    return direction

def select_uart(server: str, device_id: str, dut_position: int, alias: str,
                uart_data: str = "", uart_direction=1, timeout: int = 10):
    uart_direction = _convert_direction(uart_direction)
    logger.info(f"SelectUart called: server={server}, device_id={device_id}, dut_position={dut_position}, "
                f"alias={alias}, uart_data={uart_data}, direction={uart_direction}, timeout={timeout}")
    try:
        ts = Timestamp()
        session = type_pb2.SessionId(device_id=device_id, start_time=ts)
        direction = (common_enums_pb2.UartDirection.UART_DIRECTION_TO_DUT
                     if uart_direction == 1 else common_enums_pb2.UartDirection.UART_DIRECTION_FROM_DUT)
        request = test_interface_pb2.UartCommunicationRequest(
            session=session,
            dut_position=dut_position,
            alias=alias,
            uart_data=uart_data,
            uart_direction=direction
        )
        logger.debug(f"Request: {request}")

        with grpc.insecure_channel(server) as channel:
            stub = service_ms_test_interface_pb2_grpc.TestInterfaceUartServiceStub(channel)
            response = stub.SelectUart(request, timeout=timeout)
            logger.debug(f"Response: code={response.status.code}, message={response.status.message}, data='{response.data}'")

        if response.status.code == 0:
            return True, response.data
        else:
            return False, f"Error code {response.status.code}: {response.status.message}"
    except grpc.RpcError as e:
        if e.code() == grpc.StatusCode.INTERNAL and "Exception deserializing response" in e.details():
            error_msg = "Server returned non-UTF8 data. Please check server response encoding."
            logger.error(error_msg)
            return False, error_msg
        logger.error(f"gRPC error: {e.code()} - {e.details()}")
        return False, f"gRPC error: {e.code()} - {e.details()}"
    except Exception as e:
        logger.exception(f"Exception: {e}")
        return False, str(e)

def uart_configuration(server: str, device_id: str, dut_position: int, alias: str,
                       baudrate: int = 115200, parity: str = "NONE", databits: int = 8,
                       stopbits: int = 1, hardware_interface: str = "RS485", voltage_level: str = "V_3P3",
                       uart_direction=1, timeout: int = 10):
    uart_direction = _convert_direction(uart_direction)
    logger.info(f"UartConfiguration called: server={server}, device_id={device_id}, dut_position={dut_position}, "
                f"alias={alias}, baudrate={baudrate}, parity={parity}, databits={databits}, stopbits={stopbits}, "
                f"hw={hardware_interface}, voltage={voltage_level}, direction={uart_direction}")
    try:
        config = {
            "baudrate": baudrate,
            "parity": parity,
            "databits": databits,
            "stopbits": stopbits,
            "hardware_interface": hardware_interface,
            "voltage_level": voltage_level
        }
        uart_data = json.dumps(config)

        ts = Timestamp()
        session = type_pb2.SessionId(device_id=device_id, start_time=ts)
        direction = (common_enums_pb2.UartDirection.UART_DIRECTION_TO_DUT
                     if uart_direction == 1 else common_enums_pb2.UartDirection.UART_DIRECTION_FROM_DUT)
        request = test_interface_pb2.UartCommunicationRequest(
            session=session,
            dut_position=dut_position,
            alias=alias,
            uart_data=uart_data,
            uart_direction=direction
        )
        logger.debug(f"Request: {request}")

        with grpc.insecure_channel(server) as channel:
            stub = service_ms_test_interface_pb2_grpc.TestInterfaceUartServiceStub(channel)
            response = stub.UartConfiguration(request, timeout=timeout)
            logger.debug(f"Response: code={response.status.code}, message={response.status.message}, data='{response.data}'")

        if response.status.code == 0:
            return True, response.data
        else:
            return False, f"Error code {response.status.code}: {response.status.message}"
    except grpc.RpcError as e:
        if e.code() == grpc.StatusCode.INTERNAL and "Exception deserializing response" in e.details():
            error_msg = "Server returned non-UTF8 data. Please check server response encoding."
            logger.error(error_msg)
            return False, error_msg
        logger.error(f"gRPC error: {e.code()} - {e.details()}")
        return False, f"gRPC error: {e.code()} - {e.details()}"
    except Exception as e:
        logger.exception(f"Exception: {e}")
        return False, str(e)