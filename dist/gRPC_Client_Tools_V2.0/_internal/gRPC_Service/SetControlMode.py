import grpc
import logging
from google.protobuf.timestamp_pb2 import Timestamp
from PB2 import service_ms_test_interface_pb2_grpc
import test_interface_pb2
import type_pb2
import common_enums_pb2

logger = logging.getLogger(__name__)

def set_control_mode(server: str, device_id: str, dut_position: int, mode: str, timeout: int = 10):
    logger.info(f"SetControlMode called: server={server}, device_id={device_id}, dut_position={dut_position}, mode={mode}, timeout={timeout}")
    try:
        ts = Timestamp()
        session = type_pb2.SessionId(device_id=device_id, start_time=ts)
        mode_enum = (common_enums_pb2.PmBusControlMode.PM_BUS_CONTROL_MODE_NORMAL
                     if mode == "normal" else common_enums_pb2.PmBusControlMode.PM_BUS_CONTROL_MODE_PROGRAMMING)
        request = test_interface_pb2.SetPmBusControlModeRequest(session=session, dut_position=dut_position, mode=mode_enum)
        logger.debug(f"Request: {request}")

        with grpc.insecure_channel(server) as channel:
            stub = service_ms_test_interface_pb2_grpc.TestInterfacePMBusServiceStub(channel)
            logger.debug("Calling stub.SetControlMode...")
            response = stub.SetControlMode(request, timeout=timeout)
            logger.debug(f"Response: code={response.code}, message={response.message}")

        if response.code == 0:
            logger.info("SetControlMode succeeded")
            return True, f"OK - {response.message}"
        else:
            logger.warning(f"SetControlMode failed with code {response.code}: {response.message}")
            return False, f"Error code {response.code}: {response.message}"
    except grpc.RpcError as e:
        logger.error(f"gRPC error: {e.code()} - {e.details()}")
        return False, f"gRPC error: {e.code()} - {e.details()}"
    except Exception as e:
        logger.exception(f"Exception: {e}")
        return False, f"Exception: {e}"