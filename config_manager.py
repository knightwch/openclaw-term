"""
OpenClaw 配置管理模块
负责服务器配置的保存、读取和 AES 加密存储
"""

import json
import os
from pathlib import Path
from typing import Optional, List, Dict
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
import base64
import getpass


class ConfigManager:
    """配置管理器"""

    def __init__(self):
        self.config_dir = Path.home() / ".openclaw"
        self.config_file = self.config_dir / "config.json"
        self.key_file = self.config_dir / ".key"
        self._cipher: Optional[Fernet] = None
        self._load_or_create_key()
        self._load_config()

    def _load_or_create_key(self):
        """加载或创建加密密钥"""
        self.config_dir.mkdir(parents=True, exist_ok=True)

        if self.key_file.exists():
            with open(self.key_file, "rb") as f:
                salt = f.read(16)
                stored_key = f.read()
            key = self._derive_key(stored_key, salt)
            self._cipher = Fernet(key)
        else:
            # 生成新密钥
            salt = os.urandom(16)
            key = Fernet.generate_key()
            self._cipher = Fernet(key)
            with open(self.key_file, "wb") as f:
                f.write(salt)
                f.write(key)
            # 设置文件权限（仅当前用户可读写）
            os.chmod(self.key_file, 0o600)

    def _derive_key(self, password: bytes, salt: bytes) -> bytes:
        """从密码派生加密密钥"""
        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=32,
            salt=salt,
            iterations=100000,
        )
        return base64.urlsafe_b64encode(kdf.derive(password))

    def _load_config(self):
        """加载配置文件"""
        if self.config_file.exists():
            with open(self.config_file, "r", encoding="utf-8") as f:
                self.config = json.load(f)
        else:
            self.config = {
                "servers": [],
                "default_local_port": 8080,
                "default_server_port": 18789,
                "save_config": False,
                "last_server": ""
            }
            self.save_config()

    def encrypt_password(self, password: str) -> str:
        """加密密码"""
        return self._cipher.encrypt(password.encode()).decode()

    def decrypt_password(self, encrypted_password: str) -> str:
        """解密密码"""
        return self._cipher.decrypt(encrypted_password.encode()).decode()

    def save_server_config(self, server: str, password: str, save: bool = False):
        """保存服务器配置"""
        # 更新最后使用的服务器
        self.config["last_server"] = server

        if save:
            # 查找是否已存在该服务器配置
            servers = self.config.get("servers", [])
            found = False
            for s in servers:
                if s.get("server") == server:
                    s["password"] = self.encrypt_password(password)
                    found = True
                    break

            if not found:
                servers.append({
                    "server": server,
                    "password": self.encrypt_password(password)
                })

            self.config["servers"] = servers
            self.config["save_config"] = True

        self.save_config()

    def get_saved_config(self, server: Optional[str] = None) -> Dict:
        """获取保存的配置"""
        result = {
            "server": self.config.get("last_server", ""),
            "password": "",
            "save_config": self.config.get("save_config", False),
            "local_port": self.config.get("default_local_port", 8080),
            "server_port": self.config.get("default_server_port", 18789)
        }

        if server:
            for s in self.config.get("servers", []):
                if s.get("server") == server:
                    result["password"] = self.decrypt_password(s["password"])
                    break

        return result

    def get_server_list(self) -> List[str]:
        """获取已保存的服务器列表"""
        return [s.get("server", "") for s in self.config.get("servers", [])]

    def delete_server(self, server: str) -> bool:
        """删除服务器配置"""
        servers = self.config.get("servers", [])
        new_servers = [s for s in servers if s.get("server") != server]

        if len(new_servers) != len(servers):
            self.config["servers"] = new_servers
            self.save_config()
            return True
        return False

    def save_config(self):
        """保存配置到文件"""
        with open(self.config_file, "w", encoding="utf-8") as f:
            json.dump(self.config, f, indent=4, ensure_ascii=False)

    def update_port_settings(self, local_port: int = 8080, server_port: int = 18789):
        """更新端口设置"""
        self.config["default_local_port"] = local_port
        self.config["default_server_port"] = server_port
        self.save_config()
