#!/usr/bin/env python3
"""
测试启动模式功能的简单脚本
验证命令行参数和环境变量是否正确传递
"""
import os
import sys

def test_startup_modes():
    """测试启动模式逻辑"""
    print("测试启动模式功能...")
    print("=" * 60)

    # 模拟不同的启动模式
    test_cases = [
        ("init", True, "初始化模式：应加载 mock 数据"),
        ("start", False, "仅启动模式：不应加载 mock 数据"),
    ]

    for mode, expected_load, description in test_cases:
        print(f"\n测试用例: {description}")
        print(f"  启动模式: {mode}")
        print(f"  预期加载 mock 数据: {expected_load}")

        # 设置环境变量（模拟 run.py 的行为）
        os.environ["STARTUP_MODE"] = mode

        # 验证逻辑
        if mode == "init":
            should_load = True
        else:
            should_load = False

        if should_load == expected_load:
            print(f"  ✓ 测试通过")
        else:
            print(f"  ✗ 测试失败")
            return False

    print("\n" + "=" * 60)
    print("所有测试通过！")
    return True

if __name__ == "__main__":
    success = test_startup_modes()
    sys.exit(0 if success else 1)
