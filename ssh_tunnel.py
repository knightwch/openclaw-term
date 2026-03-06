"""
OpenClaw SSH 隧道模块
负责建立 SSH 隧道并获取 Dashboard URL

工作流程:
1. SSH 登录服务器
2. 执行 `openclaw dashboard` 获取 Dashboard URL 和 token
3. 建立本地端口转发隧道
"""

import re
import threading
import time
from typing import Optional, Callable, Tuple
import paramiko
from sshtunnel import SSHTunnelForwarder


class OpenClawSSH:
    """OpenClaw SSH 连接管理器"""

    def __init__(self):
        self.server_host = ""
        self.server_port = 22
        self.username = ""
        self.password = ""
        self.local_port = 8080
        self.remote_port = 18789  # OpenClaw Dashboard 端口
        self.is_connected = False
        self.is_running = False
        self.tunnel: Optional[SSHTunnelForwarder] = None
        self.ssh_client: Optional[paramiko.SSHClient] = None
        self.dashboard_url = ""
        self.dashboard_token = ""
        self.status_callback: Optional[Callable[[str], None]] = None
        self.error_callback: Optional[Callable[[str], None]] = None

    def set_status(self, status: str):
        """设置状态"""
        if self.status_callback:
            self.status_callback(status)

    def set_error(self, error: str):
        """设置错误"""
        if self.error_callback:
            self.error_callback(error)

    def connect(self, server_host: str, server_port: int, username: str,
                password: str, local_port: int = 8080) -> Tuple[bool, str]:
        """
        连接 OpenClaw 服务器

        流程:
        1. SSH 登录
        2. 执行 openclaw dashboard 获取 URL
        3. 建立端口转发

        返回：(成功与否，消息/URL)
        """
        try:
            self.server_host = server_host
            self.server_port = server_port
            self.username = username
            self.password = password
            self.local_port = local_port

            # 步骤 1: SSH 登录
            self.set_status("正在 SSH 登录...")
            self.ssh_client = paramiko.SSHClient()
            self.ssh_client.set_missing_host_key_policy(paramiko.AutoAddPolicy())

            try:
                self.ssh_client.connect(
                    hostname=server_host,
                    port=server_port,
                    username=username,
                    password=password,
                    timeout=10,
                    banner_timeout=10,
                    auth_timeout=10
                )
            except paramiko.BadHostKeyException:
                return False, "服务器主机密钥验证失败"
            except paramiko.AuthenticationException:
                return False, "SSH 认证失败：密码或用户名错误"
            except paramiko.SSHException as e:
                if "banner" in str(e).lower():
                    return False, "SSH 协议握手失败：端口可能不是 SSH 服务"
                return False, f"SSH 连接错误：{str(e)}"
            except Exception as e:
                return False, f"连接失败：{str(e)}"

            # 步骤 2: 执行 openclaw dashboard 获取 URL
            self.set_status("正在获取 Dashboard URL...")

            # 先加载用户环境变量，然后执行命令
            # 使用 bash -l -c 确保加载 ~/.bash_profile 等配置文件
            commands_to_try = [
                "bash -l -c 'openclaw dashboard'",
                "bash -c 'openclaw dashboard'",
                "/bin/bash -l -c 'openclaw dashboard'",
                "source ~/.bash_profile && openclaw dashboard",
                "source ~/.bashrc && openclaw dashboard",
                "openclaw dashboard",
            ]

            output = ""
            error_output = ""

            for cmd in commands_to_try:
                try:
                    stdin, stdout, stderr = self.ssh_client.exec_command(cmd, timeout=15)
                    output = stdout.read().decode('utf-8', errors='ignore')
                    error_output = stderr.read().decode('utf-8', errors='ignore')

                    # 检查是否获取到有效输出
                    if output and ("Dashboard URL" in output or "token=" in output):
                        break
                except Exception as e:
                    error_output = str(e)
                    continue

            if not output and error_output:
                if "command not found" in error_output.lower() or "not found" in error_output.lower():
                    # 尝试查找 openclaw 安装位置
                    self.set_status("正在查找 openclaw 安装位置...")
                    stdin, stdout, stderr = self.ssh_client.exec_command(
                        "which openclaw || find / -name 'openclaw' -type f 2>/dev/null | head -5",
                        timeout=15
                    )
                    find_output = stdout.read().decode('utf-8', errors='ignore')
                    if find_output:
                        return False, f"找到 openclaw 路径：{find_output.strip()}\n请手动指定完整路径"
                    return False, "未找到 openclaw 命令，请确认是否已安装"

                if "permission" in error_output.lower():
                    return False, f"权限错误：{error_output}"
                return False, f"命令执行错误：{error_output}"

            if not output:
                return False, "执行 openclaw dashboard 无输出，请确认 OpenClaw 是否已安装并运行"

            # 解析 Dashboard URL 和 token
            url_match = re.search(r'(http://127\.0\.0\.1:18789[^\s]*)', output)
            token_match = re.search(r'token=([a-f0-9]+)', output)

            if url_match:
                self.dashboard_url = url_match.group(1)
            else:
                # 如果没有找到完整 URL，使用默认格式
                self.dashboard_url = "http://127.0.0.1:18789/"

            if token_match:
                self.dashboard_token = token_match.group(1)
                self.dashboard_url = f"http://127.0.0.1:18789/#token={self.dashboard_token}"
            elif not url_match:
                return False, f"无法解析 Dashboard URL，服务器输出：{output or error_output}"

            # 步骤 3: 建立端口转发隧道
            self.set_status("正在建立 SSH 隧道...")

            self.tunnel = SSHTunnelForwarder(
                (self.server_host, self.server_port),
                ssh_username=self.username,
                ssh_password=self.password,
                remote_bind_address=('127.0.0.1', self.remote_port),
                local_bind_address=('127.0.0.1', self.local_port),
                set_keepalive=30,
                compression=True
            )
            self.tunnel.start()

            self.is_connected = True
            self.is_running = True

            # 构建本地访问 URL（替换 127.0.0.1:18789 为本地端口）
            self.local_dashboard_url = self.dashboard_url.replace(
                "http://127.0.0.1:18789",
                f"http://127.0.0.1:{self.local_port}"
            )

            return True, self.local_dashboard_url

        except Exception as e:
            self.is_running = False
            self._cleanup()
            return False, f"连接失败：{str(e)}"

    def disconnect(self):
        """断开连接"""
        try:
            self.set_status("正在断开...")
            if self.tunnel:
                self.tunnel.stop()
            if self.ssh_client:
                self.ssh_client.close()
        except Exception:
            pass
        finally:
            self.is_connected = False
            self.is_running = False
            self.tunnel = None
            self.ssh_client = None
            self.set_status("已断开")

    def _cleanup(self):
        """清理资源"""
        self.is_connected = False
        self.is_running = False
        if self.tunnel:
            try:
                self.tunnel.stop()
            except:
                pass
            self.tunnel = None
        if self.ssh_client:
            try:
                self.ssh_client.close()
            except:
                pass
            self.ssh_client = None

    def get_status(self) -> str:
        """获取当前状态"""
        if self.is_connected:
            return f"已连接 - {self.local_dashboard_url}"
        elif self.is_running:
            return "正在建立连接..."
        else:
            return "未连接"

    def test_ssh_connection(self, server_host: str, server_port: int) -> Tuple[bool, str]:
        """
        测试 SSH 连接是否可达

        返回：(是否可达，消息)
        """
        import socket

        try:
            # 先测试 TCP 连接
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(5)
            result = sock.connect_ex((server_host, server_port))
            sock.close()

            if result != 0:
                return False, f"SSH 端口 {server_port} 无法访问（连接被拒绝）"

            # 尝试 SSH 握手
            self.set_status("正在测试 SSH 连接...")
            ssh = paramiko.SSHClient()
            ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())

            try:
                ssh.connect(
                    hostname=server_host,
                    port=server_port,
                    username="test",  # 随便一个用户名，只测试连接
                    password="test",
                    timeout=5,
                    banner_timeout=5,
                    allow_agent=False,
                    look_for_keys=False
                )
            except paramiko.AuthenticationException:
                # 认证失败说明 SSH 服务是正常的
                return True, "SSH 端口可访问"
            except paramiko.SSHException as e:
                if "banner" in str(e).lower():
                    return False, "SSH 协议握手失败：该端口可能不是 SSH 服务"
                return True, "SSH 端口可访问"
            except Exception as e:
                return False, f"SSH 连接测试失败：{str(e)}"
            finally:
                try:
                    ssh.close()
                except:
                    pass

            return True, "SSH 端口可访问"

        except socket.timeout:
            return False, "连接超时，请检查网络或服务器地址"
        except socket.error as e:
            return False, f"网络错误：{str(e)}"
