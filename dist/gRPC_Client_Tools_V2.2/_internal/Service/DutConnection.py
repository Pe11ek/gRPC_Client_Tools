import grpc
import logging
from google.protobuf.timestamp_pb2 import Timestamp
from PB2 import service_ms_test_interface_pb2_grpc
import test_interface_pb2
import type_pb2

logger = logging.getLogger(__name__)

def dut_connection(server: str, device_id: str, dut_position: int, timeout: int = 10):
    logger.info(f"DutConnection called: server={server}, device_id={device_id}, dut_position={dut_position}, timeout={timeout}")
    try:
        ts = Timestamp()
        session = type_pb2.SessionId(device_id=device_id, start_time=ts)
        request = test_interface_pb2.DutConnectedRequest(session=session, dut_position=dut_position)
        logger.debug(f"Request: {request}")

        with grpc.insecure_channel(server) as channel:
            stub = service_ms_test_interface_pb2_grpc.TestInterfaceDutConnectionServiceStub(channel)
            logger.debug("Calling stub.DutConnected...")
            response = stub.DutConnected(request, timeout=timeout)
            logger.debug(f"Response: status={response.status}, dut_connected={response.dut_connected}")

        logger.info(f"DUT connected: {response.dut_connected}")
        return True, response.dut_connected, response.status.message
    except grpc.RpcError as e:
        logger.error(f"gRPC error: {e.code()} - {e.details()}")
        return False, False, f"gRPC error: {e.code()} - {e.details()}"
    except Exception as e:
        logger.exception(f"Exception: {e}")
        return False, False, f"Exception: {e}"