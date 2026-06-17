"""
道德经闭环系统 - 事件演化分析工具
主程序入口

基于《道德经》"环境—人"闭环共生系统数学模型
使用DeepSeek大模型进行智能分析

启动方式：
    python main.py
"""

import os
import sys

# 确保项目根目录在Python路径中
PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

# 设置matplotlib后端
import matplotlib
matplotlib.use("TkAgg")


def check_environment():
    """检查运行环境"""
    errors = []

    # 检查Python版本
    if sys.version_info < (3, 8):
        errors.append("需要Python 3.8或更高版本")

    # 检查必要依赖
    required_packages = {
        'numpy': 'numpy',
        'matplotlib': 'matplotlib',
        'requests': 'requests',
    }

    for import_name, pkg_name in required_packages.items():
        try:
            __import__(import_name)
        except ImportError:
            errors.append(f"缺少依赖包：{pkg_name}，请运行 pip install {pkg_name}")

    # 检查tkinter
    try:
        import tkinter
    except ImportError:
        errors.append("缺少tkinter模块，请安装Python时勾选tk/tcl选项")

    return errors


def main():
    """主函数"""
    print("=" * 60)
    print("  道德经闭环系统 - 事件演化分析工具 v1.0")
    print('  基于道德经"环境—人"闭环共生系统数学模型')
    print("=" * 60)
    print()

    # 检查环境
    errors = check_environment()
    if errors:
        print("❌ 环境检查失败：")
        for error in errors:
            print(f"  - {error}")
        print("\n请修复以上问题后重试。")
        sys.exit(1)

    print("✓ 环境检查通过")
    print("  - Python:", sys.version.split()[0])

    # 显示依赖版本
    try:
        import numpy
        import matplotlib
        print(f"  - numpy: {numpy.__version__}")
        print(f"  - matplotlib: {matplotlib.__version__}")
    except ImportError:
        pass

    print()
    print("正在启动应用程序...")
    print()

    try:
        from gui.main_window import MainApplication
        app = MainApplication()
        print("✓ 应用程序已启动")
        app.mainloop()
        print("应用程序已退出")
    except Exception as e:
        print(f"❌ 启动失败：{e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
