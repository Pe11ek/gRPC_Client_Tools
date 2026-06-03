# testbench/test_case_manager.py
import json
import logging
import os
from core.config import TEST_CASES_FILE

class TestCaseManager:
    """测试用例管理器：负责加载、保存、增删改查测试用例"""

    def __init__(self):
        self.test_cases = {}          # 用例名 -> 步骤列表
        self.current_testcase = None  # 当前选中的用例名
        self.file_path = TEST_CASES_FILE
        self.load_from_file()

    # ---------- 持久化 ----------
    def load_from_file(self):
        """从 JSON 文件加载测试用例"""
        if os.path.exists(self.file_path):
            try:
                with open(self.file_path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    # 确保数据结构正确：用例名 -> 步骤列表
                    if isinstance(data, dict):
                        self.test_cases = data
                        logging.info(f"Loaded {len(self.test_cases)} test cases from {self.file_path}")
                    else:
                        logging.warning(f"Invalid test cases file format, using empty dict")
                        self.test_cases = {}
            except Exception as e:
                logging.error(f"Failed to load test cases: {e}")
                self.test_cases = {}
        else:
            self.test_cases = {}

    def save_to_file(self):
        """保存测试用例到 JSON 文件"""
        try:
            with open(self.file_path, 'w', encoding='utf-8') as f:
                json.dump(self.test_cases, f, indent=2, ensure_ascii=False)
            logging.info(f"Saved {len(self.test_cases)} test cases to {self.file_path}")
        except Exception as e:
            logging.error(f"Failed to save test cases: {e}")

    # ---------- 用例管理 ----------
    def get_testcase_names(self):
        """返回所有用例名列表"""
        return list(self.test_cases.keys())

    def get_steps(self, name):
        """获取指定用例的步骤列表"""
        return self.test_cases.get(name, [])

    def add_testcase(self, name):
        """添加新用例（若名称不存在）"""
        if name and name not in self.test_cases:
            self.test_cases[name] = []
            self.current_testcase = name
            self.save_to_file()
            return True
        return False

    def rename_testcase(self, old_name, new_name):
        """重命名用例"""
        if old_name in self.test_cases and new_name and new_name not in self.test_cases:
            self.test_cases[new_name] = self.test_cases.pop(old_name)
            if self.current_testcase == old_name:
                self.current_testcase = new_name
            self.save_to_file()
            return True
        return False

    def delete_testcase(self, name):
        """删除用例"""
        if name in self.test_cases:
            del self.test_cases[name]
            if self.current_testcase == name:
                self.current_testcase = None
            self.save_to_file()
            return True
        return False

    def set_current(self, name):
        """设置当前选中的用例名"""
        if name in self.test_cases or name is None:
            self.current_testcase = name

    # ---------- 步骤管理 ----------
    def add_step(self, testcase_name, step, index=None):
        """
        在指定位置插入步骤。若 index 为 None 则追加到末尾。
        step 格式示例：
            {
                "name": "MyStep",
                "service": "GPIO",
                "rpc": "SetOutput",
                "params": {...},
                "delay_ms": 0
            }
        """
        if testcase_name not in self.test_cases:
            return False
        steps = self.test_cases[testcase_name]
        if index is None:
            steps.append(step)
        else:
            steps.insert(index, step)
        self.save_to_file()
        return True

    def update_step(self, testcase_name, index, step):
        """更新指定索引位置的步骤"""
        if testcase_name not in self.test_cases:
            return False
        steps = self.test_cases[testcase_name]
        if 0 <= index < len(steps):
            steps[index] = step
            self.save_to_file()
            return True
        return False

    def delete_step(self, testcase_name, index):
        """删除指定索引位置的步骤"""
        if testcase_name not in self.test_cases:
            return False
        steps = self.test_cases[testcase_name]
        if 0 <= index < len(steps):
            del steps[index]
            self.save_to_file()
            return True
        return False

    def move_step(self, testcase_name, from_idx, to_idx):
        """移动步骤（拖拽排序）"""
        if testcase_name not in self.test_cases:
            return False
        steps = self.test_cases[testcase_name]
        if 0 <= from_idx < len(steps) and 0 <= to_idx < len(steps):
            step = steps.pop(from_idx)
            steps.insert(to_idx, step)
            self.save_to_file()
            return True
        return False

    def clear_steps(self, testcase_name):
        """清空用例的所有步骤"""
        if testcase_name in self.test_cases:
            self.test_cases[testcase_name] = []
            self.save_to_file()
            return True
        return False

    # ---------- 导入/导出 ----------
    def import_from_json(self, file_path, new_name=None):
        """
        从 JSON 文件导入步骤列表，创建新用例。
        若 new_name 为 None，则使用文件名（不含扩展名）作为用例名。
        返回 (success, name_or_error)
        """
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                steps = json.load(f)
            if not isinstance(steps, list):
                raise ValueError("File does not contain a list of steps.")
            # 验证每个步骤的必需字段
            for step in steps:
                if not all(k in step for k in ('service', 'rpc', 'params')):
                    raise ValueError("Invalid step format: missing service/rpc/params")
                if 'delay_ms' not in step:
                    step['delay_ms'] = 0
                if 'name' not in step:
                    step['name'] = f"{step['service']}.{step['rpc']}"
            # 确定用例名称
            if not new_name:
                base_name = os.path.splitext(os.path.basename(file_path))[0]
                new_name = base_name
                counter = 1
                while new_name in self.test_cases:
                    new_name = f"{base_name}_{counter}"
                    counter += 1
            else:
                if new_name in self.test_cases:
                    return False, f"Test case '{new_name}' already exists"
            self.test_cases[new_name] = steps
            self.current_testcase = new_name
            self.save_to_file()
            return True, new_name
        except Exception as e:
            logging.error(f"Import failed: {e}")
            return False, str(e)

    def export_to_json(self, testcase_name, file_path):
        """将指定用例的步骤列表导出到 JSON 文件"""
        if testcase_name not in self.test_cases:
            return False, "Test case not found"
        steps = self.test_cases[testcase_name]
        try:
            with open(file_path, 'w', encoding='utf-8') as f:
                json.dump(steps, f, indent=2, ensure_ascii=False)
            return True, "Export successful"
        except Exception as e:
            return False, str(e)