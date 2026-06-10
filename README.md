# 双人情绪共振空间 (Dual Emotional Resonance Space)

> Vibe Coding 期末项目 — 双人情绪识别与可视化共振空间

## 简介

一个基于 p5.js 的双人情绪共振可视化平台。两位用户分别输入文字描述自己的感受，系统通过关键词匹配识别情绪（喜悦、悲伤、愤怒、平静、恐惧、爱意），并通过动态粒子效果、波形和光晕实时可视化两人的情绪状态和共振程度。

## 功能

- 🎭 **六种情绪识别**：喜悦、悲伤、愤怒、平静、恐惧、爱意
- 🌊 **p5.js 粒子可视化**：动态粒子、波形、光晕实时渲染
- 🔗 **双人共振度计算**：实时计算两人情绪的共振分数
- 💬 **聊天版客户端** (`chat-client.html`)：支持实时对话交流
- 🖥️ **Python 后端** (`server.py`)：支持多人连接

## 文件结构

```
dual-emotion-resonance/
├── chat-client.html         # 聊天版客户端（带 WebSocket）
├── server.py                # Python 后端服务
├── dual-emotion-resonance.html       # 独立单文件版
├── dual-emotion-resonance-chat.html  # 聊天增强版
└── README.md
```

## 快速启动

### 独立版

直接在浏览器打开 `dual-emotion-resonance.html`

### 聊天版（带后端）

```bash
pip install websockets
python server.py
# 然后在浏览器打开 http://localhost:8765
```

## 技术栈

- **前端**：HTML5 Canvas, p5.js, CSS Grid
- **后端**：Python, asyncio, WebSocket
- **字体**：Noto Serif SC, Noto Sans SC (Google Fonts)
