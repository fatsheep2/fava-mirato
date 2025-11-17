#!/usr/bin/env python3
"""
开发调试脚本
用于在开发模式下启动 Fava，并加载 fava-mirato 插件
"""

import sys
import os
from pathlib import Path
import argparse


def main():
    parser = argparse.ArgumentParser(
        description="启动 Fava 开发服务器（带 fava-mirato 插件）"
    )
    parser.add_argument(
        "beancount_file",
        nargs="?",
        help="Beancount 文件路径（可选，如果未提供会提示）",
    )
    parser.add_argument(
        "--host",
        default="0.0.0.0",
        help="服务器地址（默认: 0.0.0.0）",
    )
    parser.add_argument(
        "--background",
        action="store_true",
        help="在后台运行（使用nohup）",
    )
    parser.add_argument(
        "--port",
        type=int,
        default=5000,
        help="服务器端口（默认: 5000）",
    )
    parser.add_argument(
        "--debug",
        action="store_true",
        help="启用调试模式",
    )
    parser.add_argument(
        "--open-browser",
        action="store_true",
        help="自动打开浏览器",
    )

    args = parser.parse_args()

    # 如果没有提供 beancount 文件，尝试从环境变量获取
    beancount_file = args.beancount_file or os.getenv("BEANCOUNT_FILE")

    if not beancount_file:
        print("错误: 请提供 Beancount 文件路径")
        print("\n使用方法:")
        print("  python dev.py /path/to/your/ledger.beancount")
        print("  或设置环境变量: export BEANCOUNT_FILE=/path/to/your/ledger.beancount")
        print("\n或者使用 uv:")
        print("  uv run dev.py /path/to/your/ledger.beancount")
        sys.exit(1)

    beancount_path = Path(beancount_file).expanduser().resolve()

    if not beancount_path.exists():
        print(f"错误: 文件不存在: {beancount_path}")
        sys.exit(1)

    print(f"📊 启动 Fava Mirato 开发服务器")
    print(f"📁 Beancount 文件: {beancount_path}")
    print(f"🌐 地址: http://{args.host}:{args.port}")
    print(f"🔧 调试模式: {'开启' if args.debug else '关闭'}")
    print()

    # 确保插件已安装（可编辑模式）
    project_root = Path(__file__).parent
    
    # 首先尝试安装插件（可编辑模式）
    try:
        import subprocess
        print("📦 确保插件已安装（可编辑模式）...")
        result = subprocess.run(
            ["uv", "pip", "install", "-e", str(project_root)],
            capture_output=True,
            text=True,
        )
        if result.returncode != 0:
            print(f"⚠️  安装警告: {result.stderr}")
        else:
            print("✅ 插件已安装")
        print()
    except Exception as e:
        print(f"⚠️  安装插件时出现警告: {e}")
        print()

    # 设置环境变量，确保插件可以被找到
    sys.path.insert(0, str(project_root))

    try:
        import subprocess
        import shutil

        # 检查 fava 命令是否可用
        fava_cmd = shutil.which("fava")
        if not fava_cmd:
            # 尝试使用 uv run
            fava_cmd = "uv"
            fava_args = ["run", "fava"]
        else:
            fava_args = []

        # 构建 fava 命令行参数
        fava_args.extend([
            str(beancount_path),
            "--host",
            args.host,
            "--port",
            str(args.port),
        ])

        if args.debug:
            fava_args.append("--debug")

        # 注意：fava 命令本身不支持 --open-browser，但可以通过环境变量设置
        if args.open_browser:
            import webbrowser
            import threading
            import time

            def open_browser():
                time.sleep(1.5)  # 等待服务器启动
                webbrowser.open(f"http://{args.host}:{args.port}")

            threading.Thread(target=open_browser, daemon=True).start()

        # 使用 subprocess 调用 fava 命令
        # 这样可以确保使用正确的 Python 环境
        if fava_cmd == "uv":
            # 使用 uv run
            cmd = ["uv", "run", "fava"] + fava_args[1:]  # 移除 "run"
        else:
            # 直接使用 fava 命令
            cmd = [fava_cmd] + fava_args

        print(f"🚀 执行命令: {' '.join(cmd)}")
        print()

        # 启动 fava
        if args.background:
            import signal
            # 在后台运行
            process = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                preexec_fn=os.setsid  # 创建新的进程组
            )
            print(f"✅ 服务器已在后台启动，PID: {process.pid}")
            print(f"🌐 访问地址: http://{args.host}:{args.port}")
            print(f"📝 日志输出到: fava.log")
            # 将输出重定向到文件
            with open("fava.log", "w") as log_file:
                log_file.write(f"Fava Mirato 服务器启动\n")
                log_file.write(f"PID: {process.pid}\n")
                log_file.write(f"命令: {' '.join(cmd)}\n")
                log_file.write(f"地址: http://{args.host}:{args.port}\n")
                log_file.write("=" * 50 + "\n")
            # 启动日志监控线程
            import threading
            def log_monitor():
                with open("fava.log", "a") as log_file:
                    while True:
                        try:
                            output = process.stdout.readline()
                            if output:
                                log_file.write(output.decode('utf-8', errors='ignore'))
                                log_file.flush()
                            if process.poll() is not None:
                                break
                        except:
                            break
            threading.Thread(target=log_monitor, daemon=True).start()
            # 等待进程
            try:
                process.wait()
            except KeyboardInterrupt:
                print("\n正在停止服务器...")
                os.killpg(os.getpgid(process.pid), signal.SIGTERM)
                process.wait()
        else:
            subprocess.run(cmd, check=True)

    except subprocess.CalledProcessError as e:
        print(f"错误: Fava 启动失败 (退出码: {e.returncode})")
        sys.exit(1)
    except FileNotFoundError:
        print("错误: 找不到 fava 命令")
        print("\n请确保已安装依赖:")
        print("  uv sync")
        print("  或")
        print("  uv pip install -e .")
        sys.exit(1)
    except Exception as e:
        print(f"错误: {e}")
        import traceback

        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()

