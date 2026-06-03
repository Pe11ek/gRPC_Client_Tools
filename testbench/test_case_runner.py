# testbench/test_case_runner.py
import threading
import logging
import time
from testbench.step_executor import execute_step

class TestCaseRunner:
    def __init__(self, test_case_manager, status_callback=None):
        self.manager = test_case_manager
        self.status_callback = status_callback
        self.abort_flag = threading.Event()
        self.running = False
        self._get_server = None

    def set_server_getter(self, func):
        self._get_server = func

    def run(self, testcase_name, repeat=1):
        if testcase_name not in self.manager.test_cases:
            logging.error(f"Test case '{testcase_name}' not found")
            return False
        steps = self.manager.test_cases[testcase_name]
        if not steps:
            logging.warning(f"Test case '{testcase_name}' has no steps")
            return False
        if self.running:
            logging.warning("Test case already running")
            return False
        self.abort_flag.clear()
        self.running = True
        thread = threading.Thread(target=self._run_impl, args=(steps, repeat, testcase_name), daemon=True)
        thread.start()
        return True

    def _run_impl(self, steps, repeat, testcase_name):
        try:
            server = self._get_server() if self._get_server else None
            total_steps = len(steps)
            for rep in range(repeat):
                if self.abort_flag.is_set():
                    break
                self._safe_update_status(f"Repetition {rep+1}/{repeat}", "orange")
                for i, step in enumerate(steps):
                    if self.abort_flag.is_set():
                        break
                    step_name = step.get('name', f"{step['service']}.{step['rpc']}")
                    self._safe_update_status(f"Step {i+1}/{total_steps}: {step_name}", "orange")
                    delay = step.get('delay_ms', 0)
                    if delay > 0:
                        if self.abort_flag.is_set():
                            break
                        self._interruptible_sleep(delay / 1000.0)
                    try:
                        success, msg = execute_step(step, server, self.abort_flag)
                        if not success and not self.abort_flag.is_set():
                            self._safe_update_status(f"Step failed: {msg}", "red")
                            logging.error(f"Step '{step_name}' failed: {msg}")
                            continue
                        elif success:
                            logging.info(f"Step '{step_name}' succeeded")
                    except Exception as e:
                        logging.error(f"Unexpected error in step '{step_name}': {e}", exc_info=True)
                        self._safe_update_status(f"Step error: {e}", "red")
                        break
        except Exception as e:
            logging.error(f"Fatal error in test runner: {e}", exc_info=True)
            self._safe_update_status(f"Runner crashed: {e}", "red")
        finally:
            self.running = False
            final_status = "Run completed" if not self.abort_flag.is_set() else "Aborted"
            final_color = "green" if not self.abort_flag.is_set() else "red"
            self._safe_update_status(final_status, final_color)
            # Notify UI (the status_callback will be used, UI can check text)
            if self.status_callback:
                self.status_callback(final_status, final_color)

    def abort(self):
        self.abort_flag.set()
        logging.info("Abort requested")

    def _safe_update_status(self, text, color):
        if self.status_callback:
            try:
                self.status_callback(text, color)
            except Exception as e:
                logging.error(f"Status callback error: {e}")

    def _interruptible_sleep(self, seconds):
        interval = 0.1
        elapsed = 0
        while elapsed < seconds and not self.abort_flag.is_set():
            remaining = min(interval, seconds - elapsed)
            time.sleep(remaining)
            elapsed += remaining