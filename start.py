"""启明智答 · 一键启动脚本

用法：双击 start.bat，或在本目录执行  .venv\\Scripts\\python.exe start.py
功能：缺 venv 就建、缺依赖就装、缺索引就构建、自动打开浏览器、启动 Web 服务。
"""
import os
import socket
import subprocess
import sys
import threading
import time
import webbrowser
from pathlib import Path

ROOT = Path(__file__).resolve().parent
VENV = ROOT / ".venv" / "Scripts" / "python.exe"
INDEX = ROOT / "data" / "index" / "kb_index.joblib"
BANNER = "=" * 46


def say(msg):
    print(msg, flush=True)


def fail(msg):
    say("")
    say("[启动失败] " + msg)
    sys.exit(1)


def port_free(port):
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        return s.connect_ex(("127.0.0.1", port)) != 0


def main():
    say(BANNER)
    say("  启明智答 · 校园智能知识问答系统")
    say(BANNER)

    if sys.version_info < (3, 10):
        fail("需要 Python 3.10 及以上版本，当前为 %s" % sys.version.split()[0])

    if not VENV.exists():
        say("[1/3] 未找到虚拟环境，正在创建，需联网，约 1-3 分钟 ...")
        subprocess.run([sys.executable, "-m", "venv", str(ROOT / ".venv")], check=False)
        if not VENV.exists():
            fail("虚拟环境创建失败，请确认 python -m venv 可用")
        r = subprocess.run([str(VENV), "-m", "pip", "install", "-r",
                            str(ROOT / "requirements.txt")], cwd=str(ROOT))
        if r.returncode != 0:
            fail("依赖安装失败，请检查网络或代理")
        say("[1/3] 依赖安装完成")
    else:
        say("[1/3] 已检测到虚拟环境，跳过创建")

    if not INDEX.exists():
        say("[2/3] 未找到知识库索引，开始构建 ...")
        r = subprocess.run([str(VENV), str(ROOT / "backend" / "scripts" / "build_kb.py")],
                           cwd=str(ROOT))
        if r.returncode != 0:
            fail("知识库构建失败，请看上面的输出")
        say("[2/3] 知识库构建完成")
    else:
        say("[2/3] 已检测到知识库索引，跳过构建")

    port = 8000
    if not port_free(port):
        say("[提示] 8000 端口已被占用，改用 8010")
        port = 8010
        if not port_free(port):
            fail("8000 与 8010 端口都被占用，请关闭占用程序后重试")

    url = "http://127.0.0.1:%d" % port
    say("[3/3] 启动服务：%s    接口文档：%s/docs" % (url, url))
    say("      关闭本窗口即停止服务")
    threading.Timer(2.0, lambda: webbrowser.open(url)).start()

    os.environ.setdefault("PYTHONIOENCODING", "utf-8")
    try:
        subprocess.run([str(VENV), "-m", "uvicorn", "app.main:app",
                        "--host", "127.0.0.1", "--port", str(port)],
                       cwd=str(ROOT / "backend"))
    except KeyboardInterrupt:
        pass
    say("服务已停止。")


if __name__ == "__main__":
    main()
