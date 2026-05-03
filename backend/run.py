import uvicorn
import os
from pathlib import Path


def main():
    env_path = Path(__file__).parent / ".env"
    if env_path.exists():
        from dotenv import load_dotenv
        load_dotenv(env_path)
    
    port = int(os.getenv("PORT", "8000"))
    host = os.getenv("HOST", "0.0.0.0")
    reload = os.getenv("DEBUG", "True").lower() == "true"
    
    print("=" * 60)
    print("  E2E Messenger - 端到端加密即时通讯服务")
    print("=" * 60)
    print(f"  服务地址: http://{host}:{port}")
    print(f"  API 文档: http://{host}:{port}/docs")
    print(f"  调试模式: {reload}")
    print("=" * 60)
    print()
    
    uvicorn.run(
        "app.main:app",
        host=host,
        port=port,
        reload=reload,
        log_level="info" if reload else "warning",
    )


if __name__ == "__main__":
    main()
