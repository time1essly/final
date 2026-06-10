"""
双人情绪共振空间 — WebSocket 服务端
=====================================
同一局域网内运行: python server.py
所有设备访问: http://<本机IP>:8080

HTTP 和 WebSocket 共用端口 8080，无需配置防火墙多个端口。
"""

import asyncio
import json
import datetime
import os
import socket
import logging

# ── 配置 ───────────────────────────────────────────
PORT = 8080
HERE = os.path.dirname(os.path.abspath(__file__))

# 日志
logging.basicConfig(level=logging.INFO, format="[%(levelname)s] %(message)s")
logger = logging.getLogger("emotion-server")

# ── 客户端管理 ──────────────────────────────────────
CLIENTS = {}  # {"a": websocket, "b": websocket}
HTML_CACHE = None  # 缓存 HTML 文件内容


def load_html():
    global HTML_CACHE
    if HTML_CACHE is None:
        path = os.path.join(HERE, "chat-client.html")
        with open(path, "r", encoding="utf-8") as f:
            HTML_CACHE = f.read()
    return HTML_CACHE


# ── HTTP 请求处理（与 WebSocket 共用端口）────────────
async def process_request(connection, request):
    """处理普通 HTTP 请求，返回 HTML 页面。
    WebSocket 升级请求不拦截，透传给 handler。"""
    # WebSocket 升级请求 → 放行，不返回 HTTP 响应
    if request.headers.get("Upgrade", "").lower() == "websocket":
        return None

    if request.path == "/" or request.path.endswith(".html"):
        html = load_html()
        response = connection.respond(200, html)
        response.headers["Content-Type"] = "text/html; charset=utf-8"
        response.headers["Cache-Control"] = "no-cache"
        return response
    return connection.respond(404, "Not Found")


# ── WebSocket 消息构造 ──────────────────────────────
def make_msg(user, data):
    return json.dumps({
        "type": "msg",
        "user": user,
        "text": data.get("text", ""),
        "emotion": data.get("emotion", "calm"),
        "intensity": data.get("intensity", 60),
        "time": datetime.datetime.now().strftime("%H:%M"),
    }, ensure_ascii=False)


def make_event(event_type, **kwargs):
    return json.dumps({"type": event_type, **kwargs}, ensure_ascii=False)


# ── WebSocket 连接处理 ──────────────────────────────
async def handle(websocket):
    role = None
    addr = websocket.remote_address
    logger.info(f"连接: {addr}")

    try:
        async for raw in websocket:
            try:
                data = json.loads(raw)
            except json.JSONDecodeError:
                continue

            t = data.get("type")

            # 加入房间
            if t == "join":
                role = data.get("role")
                if role not in ("a", "b"):
                    await websocket.send(make_event("error", msg="角色必须是 a 或 b"))
                    continue

                # 踢掉同一角色的旧连接
                old = CLIENTS.get(role)
                if old:
                    try:
                        await old.send(make_event("kicked"))
                    except Exception:
                        pass

                CLIENTS[role] = websocket
                logger.info(f"用户 {role.upper()} 加入 (来自 {addr})")

                await websocket.send(make_event("joined", role=role))

                # 通知双方在线状态
                other = "b" if role == "a" else "a"
                if CLIENTS.get(other):
                    await websocket.send(make_event("peer_online"))
                    await CLIENTS[other].send(make_event("peer_online"))
                else:
                    await websocket.send(make_event("peer_offline"))

            # 聊天消息 -> 广播给双方
            elif t == "msg" and role:
                payload = make_msg(role, data)
                for r, ws in CLIENTS.items():
                    if ws:
                        try:
                            await ws.send(payload)
                        except Exception:
                            CLIENTS[r] = None

            # 手动情绪覆盖 -> 转发给另一方
            elif t == "emotion" and role:
                other = "b" if role == "a" else "a"
                if CLIENTS.get(other):
                    try:
                        await CLIENTS[other].send(make_event(
                            "peer_emotion",
                            user=role,
                            emotion=data.get("emotion"),
                        ))
                    except Exception:
                        CLIENTS[other] = None

            # 强度变更 -> 转发
            elif t == "intensity" and role:
                other = "b" if role == "a" else "a"
                if CLIENTS.get(other):
                    try:
                        await CLIENTS[other].send(make_event(
                            "peer_intensity",
                            user=role,
                            intensity=data.get("intensity", 60),
                        ))
                    except Exception:
                        CLIENTS[other] = None

            # 正在输入 -> 转发
            elif t == "typing" and role:
                other = "b" if role == "a" else "a"
                if CLIENTS.get(other):
                    try:
                        await CLIENTS[other].send(make_event(
                            "peer_typing",
                            user=role,
                            typing=data.get("typing", False),
                        ))
                    except Exception:
                        pass

    except Exception as e:
        logger.debug(f"连接异常: {e}")
    finally:
        if role and CLIENTS.get(role) == websocket:
            CLIENTS[role] = None
            logger.info(f"用户 {role.upper()} 离开")
            # 通知另一方
            other = "b" if role == "a" else "a"
            if CLIENTS.get(other):
                try:
                    await CLIENTS[other].send(make_event("peer_offline"))
                except Exception:
                    pass


# ── 主入口 ─────────────────────────────────────────
async def main():
    # 获取本机局域网 IP
    local_ip = "127.0.0.1"
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.settimeout(0.1)
        s.connect(("8.8.8.8", 80))
        local_ip = s.getsockname()[0]
        s.close()
    except Exception:
        pass

    print()
    print("╔══════════════════════════════════════════════╗")
    print("║    双人情绪共振空间 — 服务端 v2.0             ║")
    print("║                                              ║")
    print(f"║  本机访问:  http://localhost:{PORT}              ║")
    print(f"║  局域网:    http://{local_ip}:{PORT}          ║")
    print("║                                              ║")
    print("║  两人各打开浏览器，分别选择 A / B 即可       ║")
    print("╚══════════════════════════════════════════════╝")
    print()

    async with websockets.serve(
        handle,
        "0.0.0.0",
        PORT,
        process_request=process_request,
    ):
        logger.info(f"服务已启动，等待连接...")
        await asyncio.Future()  # 永久运行


if __name__ == "__main__":
    import websockets

    asyncio.run(main())
