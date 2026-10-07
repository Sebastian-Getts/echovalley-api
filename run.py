"""
Development server entry point

支持两种启动模式：
  --mode=start    仅验证数据库连接并启动服务，不修改表结构或数据（默认）
  --mode=init     显式创建表结构并加载开发 mock 数据
"""
import uvicorn
import argparse
import os
from app.core.config import settings

def main():
    parser = argparse.ArgumentParser(
        description="EchoValley API 启动入口",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
启动模式说明：
  start  仅验证数据库连接并启动服务，不修改表结构或数据（默认模式）
  init   显式创建表结构（与 --no-mock 联用可只建表不加载种子）

示例：
  python run.py                       # 默认 start 模式
  python run.py --mode=start          # 仅启动
  python run.py --mode=init           # 建表 + 加载开发 mock 数据
  python run.py --mode=init --no-mock # 仅建表，不加载 mock（生产 schema）
        """
    )

    parser.add_argument(
        "--mode",
        choices=["start", "init"],
        default="start",
        help="启动模式：start（只读检查后启动，默认）或 init（建表并初始化开发数据）"
    )

    parser.add_argument(
        "--no-mock",
        action="store_true",
        help="与 --mode=init 联用：跳过 mock 数据加载，仅创建表结构（生产环境使用）"
    )

    parser.add_argument(
        "--host",
        default="0.0.0.0",
        help="服务器监听地址，默认为 0.0.0.0"
    )

    parser.add_argument(
        "--port",
        type=int,
        default=8001,
        help="服务器监听端口，默认为 8001（生产实例通常用 8002）"
    )

    parser.add_argument(
        "--no-reload",
        action="store_true",
        help="禁用自动重载（即使在 DEBUG 模式下）"
    )

    args = parser.parse_args()

    settings.validate_runtime(args.mode)

    # 将启动模式通过环境变量传递给应用
    os.environ["STARTUP_MODE"] = args.mode
    if args.no_mock:
        # main.py reads INIT_MOCK_DATA to decide whether init_db loads
        # mock_data.sql. Setting it from run.py keeps the flag CLI-driven.
        os.environ["INIT_MOCK_DATA"] = "false"

    # 确定是否启用重载
    reload = settings.DEBUG and not args.no_reload

    # 打印启动信息
    server_label = "EchoValley API 生产服务器" if settings.APP_ENV == "production" else "EchoValley API 开发服务器"
    print("=" * 60)
    print(server_label)
    print(f"运行环境: {settings.APP_ENV}")
    print(f"数据库: {settings.safe_database_url}")
    print(f"MinIO: {settings.MINIO_ENDPOINT}/{settings.MINIO_BUCKET_NAME}")
    print(f"启动模式: {args.mode}")
    print(f"监听地址: {args.host}:{args.port}")
    print(f"自动重载: {'启用' if reload else '禁用'}")
    print("=" * 60)

    if args.mode == "start":
        print("提示：仅验证数据库连接，不会修改表结构或加载 mock 数据")
    elif args.no_mock:
        print("提示：将创建表结构但跳过 mock 数据（适合指向生产数据库结构而不加载种子）")
    else:
        print("提示：将创建表结构并加载 mock 数据（仅开发环境使用）")
    print("=" * 60)

    uvicorn.run(
        "app.main:app",
        host=args.host,
        port=args.port,
        reload=reload,
    )

if __name__ == "__main__":
    main()

