# OpenClaw 桌面客户端

一款跨平台的 OpenClaw 桌面客户端，通过 SSH 隧道安全连接云端 OpenClaw 服务器。

![OpenClaw](lobster_icon.png)

## 功能特性

- 🦞 **龙虾图标** - 专属定制化图标设计
- 🎨 **美化界面** - 现代化渐变色彩设计
- 🔐 **安全加密** - AES-256 加密存储密码
- 🚀 **自动连接** - 一键建立 SSH 隧道
- 📱 **跨平台** - 支持 Windows/macOS/Linux

## 快速开始

### 方法一：使用已打包的 exe（仅 Windows）

1. 双击运行 `OpenClaw Client.exe`
2. 输入服务器信息
3. 点击"连接服务器"

### 方法二：使用 Python 运行

**1. 安装依赖**
```bash
pip install -r requirements.txt
```

**2. 运行客户端**
```bash
python main.py
```

## 使用说明

### 等效于以下 SSH 命令：

```bash
# 1. SSH 登录并执行 openclaw dashboard
ssh root@<服务器 IP>
> openclaw dashboard

# 2. 建立端口转发隧道
ssh -N -L 8080:127.0.0.1:18789 root@<服务器 IP>

# 3. 打开浏览器访问 Dashboard
http://localhost:8080/#token=<token>
```

### 客户端操作流程：

1. **输入服务器 IP**：填写 OpenClaw 服务器的公网 IP 地址
2. **输入 SSH 端口**：填写 SSH 端口（默认 22）
3. **输入 SSH 用户名**：通常是 `root`
4. **输入 SSH 密码**：填写服务器 SSH 登录密码
5. **勾选保存配置**（可选）：加密保存配置到本地，下次自动填充
6. **点击连接**：
   - SSH 登录服务器
   - 自动执行 `openclaw dashboard` 获取 URL 和 token
   - 建立 SSH 端口转发隧道
7. **访问 Dashboard**：隧道建立成功后自动打开浏览器

## 端口说明

| 端口 | 用途 | 默认值 |
|------|------|--------|
| **SSH 端口** | 服务器 SSH 服务端口 | 22 |
| **本地端口** | 本地转发端口 | 8080 |
| **Dashboard 端口** | OpenClaw Dashboard 在服务器上的端口 | 18789 |

## 配置存储

配置保存在用户主目录：
- **Windows**: `C:\Users\<用户名>\.openclaw\`
- **macOS/Linux**: `~/.openclaw/`

配置文件：
- `config.json`：服务器配置
- `.key`：加密密钥（仅当前用户可读写）

**安全说明**：
- 密码使用 AES-256 加密存储
- 密钥文件权限设置为仅当前用户可读写
- 不保存明文密码

## 打包发布

### Windows (生成 exe)

```bash
# 安装 PyInstaller
pip install pyinstaller

# 打包
pyinstaller --onefile --windowed --name="OpenClaw Client" --icon=lobster_icon.ico main.py

# exe 文件在 dist/ 目录下
```

### macOS (生成 app)

```bash
pip install pyinstaller
pyinstaller --onefile --windowed --name="OpenClaw Client" main.py

# app 文件在 dist/ 目录下
```

### Linux (生成可执行文件)

```bash
pyinstaller --onefile --windowed --name="openclaw-client" main.py
```

## 技术栈

- **GUI 框架**：PyQt6
- **SSH 隧道**：paramiko + sshtunnel
- **加密**：cryptography (Fernet/AES-256)

## 项目结构

```
openclaw-term/
├── main.py              # 主入口
├── main_window.py       # PyQt6 主界面
├── config_manager.py    # 配置管理（加密存储）
├── ssh_tunnel.py        # OpenClaw SSH 隧道管理
├── requirements.txt     # Python 依赖
├── config.json.template # 配置文件模板
└── README.md            # 使用文档
```

## 故障排除

### SSH 认证失败
错误提示"SSH 认证失败：密码或用户名错误"，请检查：
- SSH 用户名是否正确（通常使用 `root`）
- SSH 密码是否正确

### SSH 协议握手失败
错误提示"SSH 协议握手失败：端口可能不是 SSH 服务"，请检查：
- SSH 端口是否正确（默认 22，有些服务器可能使用其他端口如 2222）
- 该端口是否确实是 SSH 服务

### openclaw 命令未找到
错误提示"未找到 openclaw 命令"，请检查：
- 服务器是否正确安装 OpenClaw
- 是否需要使用完整路径

### 本地端口被占用
错误提示"端口已被占用"，请：
- 更换其他本地端口（如 8081、9090 等）
- 或关闭占用该端口的程序

### 连接超时
错误提示"连接超时"，请检查：
- 网络连接是否正常
- 服务器是否在线
- 防火墙设置（服务器需开放 SSH 端口）

## 参考文档

- [OpenClaw 官方文档 - 远程网关](https://docs.openclaw.ai/gateway/remote)
- [OpenClaw 官方文档 - 控制面板 UI](https://docs.openclaw.ai/web/control-ui)

## License

MIT License
