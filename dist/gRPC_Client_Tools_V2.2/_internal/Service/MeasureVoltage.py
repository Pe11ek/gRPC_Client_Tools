import grpc
import logging
from google.protobuf.timestamp_pb2 import Timestamp
from PB2 import service_ms_test_interface_pb2_grpc
from PB2 import test_interface_pb2
from PB2 import type_pb2

logger = logging.getLogger(__name__)

def measure_voltage(server: str, device_id: str, dut_position: int,
                    alias: str, load_enabled: bool, timeout: int = 10):
    """
    Call TestInterfaceMeasureVoltageService.MeasureVoltage.
    Returns (success: bool, voltage: float, message: str)
    """
    logger.info(f"MeasureVoltage called: server={server}, device_id={device_id}, dut_position={dut_position}, alias={alias}, load_enabled={load_enabled}")
    try:
        ts = Timestamp()
        session = type_pb2.SessionId(device_id=device_id, start_time=ts)
        request = test_interface_pb2.MeasureVoltageRequest(
            session=session,
            dut_position=dut_position,
            alias=alias,
            load_enabled=load_enabled
        )
        logger.debug(f"Request: {request}")
        with grpc.insecure_channel(server) as channel:
            stub = service_ms_test_interface_pb2_grpc.TestInterfaceMeasureVoltageServiceStub(channel)
            response = stub.MeasureVoltage(request, timeout=timeout)
            logger.debug(f"Response: status.code={response.status.code}, status.message={response.status.message}, value={response.value}")
        if response.status.code == 0:
            return True, response.value, f"OK - {response.status.message}"
        else:
            return False, 0.0, f"Error code {response.status.code}: {response.status.message}"
    except grpc.RpcError as e:
        logger.error(f"gRPC error: {e.code()} - {e.details()}")
        return False, 0.0, f"gRPC error: {e.code()} - {e.details()}"
    except Exception as e:
        logger.exception(f"Exception: {e}")
        return False, 0.0, f"Exception: {e}"