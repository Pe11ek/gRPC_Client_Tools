# Service/TelnetService.py
import socket
import logging
import time

logger = logging.getLogger(__name__)

def execute_telnet_command(ip: str, port: int = 23, command: str = "",
                           timeout: int = 5, wait_for_prompt: str = "") -> tuple:
    """
    Execute a command via Telnet using raw sockets.

    :param ip: Telnet server IP address
    :param port: Telnet port (default 23)
    :param command: Command to send (newline appended automatically)
    :param timeout: Socket timeout in seconds
    :param wait_for_prompt: Optional string to wait for after sending command
    :return: (success, output_or_error_message)
    """
    logger.info(f"Telnet connecting to {ip}:{port}, timeout={timeout}")
    sock = None
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(timeout)
        sock.connect((ip, port))
        logger.info(f"Telnet connected to {ip}:{port}")

        if command:
            logger.info(f"Telnet sending command: {command}")
            sock.sendall(command.encode('ascii') + b"\n")
            if wait_for_prompt:
                logger.info(f"Telnet waiting for prompt: {wait_for_prompt}")
                data = b''
                while True:
                    chunk = sock.recv(1024)
                    if not chunk:
                        break
                    data += chunk
                    if wait_for_prompt.encode('ascii') in data:
                        break
                output = data.decode('ascii', errors='ignore')
                logger.info(f"Telnet received (until prompt): {output[:500]}{'...' if len(output)>500 else ''}")
            else:
                # Short delay to allow response to arrive
                time.sleep(0.5)
                data = sock.recv(4096)
                output = data.decode('ascii', errors='ignore')
                logger.info(f"Telnet received (after delay): {output[:500]}{'...' if len(output)>500 else ''}")
        else:
            # No command, just read available data
            data = sock.recv(4096)
            output = data.decode('ascii', errors='ignore')
            logger.info(f"Telnet received banner: {output[:500]}{'...' if len(output)>500 else ''}")

        sock.close()
        logger.info("Telnet session closed")
        return True, output.strip()
    except Exception as e:
        logger.error(f"Telnet error: {e}")
        return False, str(e)
    finally:
        if sock:
            try:
                sock.close()
            except:
                pass