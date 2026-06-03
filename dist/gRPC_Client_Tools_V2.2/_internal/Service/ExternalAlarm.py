import grpc
import logging
from google.protobuf.timestamp_pb2 import Timestamp
from PB2 import service_ms_test_interface_pb2_grpc
import test_interface_pb2
import type_pb2
import common_enums_pb2

logger = logging.getLogger(__name__)

def external_alarm(server: str, device_id: str, dut_position: int, alias: str, state: str, timeout: int = 10):
    logger.info(f"ExternalAlarm called: server={server}, device_id={device_id}, dut_position={dut_position}, alias={alias}, state={state}, timeout={timeout}")
    try:
        ts = Timestamp()
        session = type_pb2.SessionId(device_id=device_id, start_time=ts)
        alarm_state = (common_enums_pb2.ExternalAlarmState.EXTERNAL_ALARM_STATE_ACTIVE
                       if state == "on" else common_enums_pb2.ExternalAlarmState.EXTERNAL_ALARM_STATE_INACTIVE)
        request = test_interface_pb2.ExternalAlarmRequest(session=session, dut_position=dut_position, alias=alias, state=alarm_state)
        logger.debug(f"Request: {request}")

        with grpc.insecure_channel(server) as channel:
            stub = service_ms_test_interface_pb2_grpc.TestInterfaceExternalAlarmServiceStub(channel)
            logger.debug("Calling stub.SetAlarm...")
            response = stub.SetAlarm(request, timeout=timeout)
            logger.debug(f"Response: code={response.code}, message={response.message}")

        if response.code == 0:
            logger.info("ExternalAlarm succeeded")
            return True, f"OK - {response.message}"
        else:
            logger.warning(f"ExternalAlarm failed with code {response.code}: {response.message}")
            return False, f"Error code {response.code}: {response.message}"
    except grpc.RpcError as e:
        logger.error(f"gRPC error: {e.code()} - {e.details()}")
        return False, f"gRPC error: {e.code()} - {e.details()}"
    except Exception as e:
        logger.exception(f"Exception: {e}")
        return False, f"Exception: {e}"