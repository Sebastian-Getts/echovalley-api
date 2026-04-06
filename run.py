"""
Development server entry point

支持两种启动模式：
  --mode=start    仅启动服务，检查表是否存在（不存在则创建），不加载 mock 数据
  --mode=init     启动服务 + 创建表 + 加载 mock 数据（默认）
"""
import uvicorn
import argparse
import os
from app.core.config import settings

def main():
    parser = argparse.ArgumentParser(
        description="EchoValley API 开发服务器",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
启动模式说明：
  start  仅启动服务，检查表是否存在（不存在则创建），不加载 mock 数据（默认模式）
  init   启动服务 + 创建表 + 加载 mock 数据

示例：
  python run.py                  # 默认使用 start 模式
  python run.py --mode=start     # 仅启动，不加载 mock 数据
  python run.py --mode=init      # 启动并加载 mock 数据
        """
    )

    parser.add_argument(
        "--mode",
        choices=["start", "init"],
        default="start",
        help="启动模式：start（仅启动，默认）或 init（启动+初始化数据）"
    )

    parser.add_argument(
        "--host",
        default="0.0.0.0",
        help="服务器监听地址，默认为 0.0.0.0"
    )

    parser.add_argument(
        "--port",
        type=int,
        default=8000,
        help="服务器监听端口，默认为 8000"
    )

    parser.add_argument(
        "--no-reload",
        action="store_true",
        help="禁用自动重载（即使在 DEBUG 模式下）"
    )

    args = parser.parse_args()

    # 将启动模式通过环境变量传递给应用
    os.environ["STARTUP_MODE"] = args.mode

    # 确定是否启用重载
    reload = settings.DEBUG and not args.no_reload

    # 打印启动信息
    print("=" * 60)
    print(f"EchoValley API 开发服务器")
    print(f"启动模式: {args.mode}")
    print(f"监听地址: {args.host}:{args.port}")
    print(f"自动重载: {'启用' if reload else '禁用'}")
    print("=" * 60)

    if args.mode == "start":
        print("提示：仅启动服务，不会加载 mock 数据")
    else:
        print("提示：将创建表结构并加载 mock 数据")
    print("=" * 60)

    uvicorn.run(
        "app.main:app",
        host=args.host,
        port=args.port,
        reload=reload,
    )

if __name__ == "__main__":
    main()



