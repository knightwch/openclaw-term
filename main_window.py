"""
OpenClaw 桌面客户端 - 主界面
现代化设计 · 龙虾主题 · 渐变色彩
"""

import sys
import webbrowser
import os
from typing import Optional
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QLineEdit, QPushButton, QCheckBox,
    QGroupBox, QMessageBox, QStatusBar, QSpinBox,
    QGraphicsDropShadowEffect, QGridLayout, QSizePolicy
)
from PyQt6.QtCore import Qt, QThread, pyqtSignal, QTimer
from PyQt6.QtGui import QFont, QIcon, QColor

from config_manager import ConfigManager
from ssh_tunnel import OpenClawSSH


class ConnectionWorker(QThread):
    """连接工作线程"""
    status_changed = pyqtSignal(str)
    error_occurred = pyqtSignal(str)
    finished = pyqtSignal(bool, str)

    def __init__(self, tunnel: OpenClawSSH, server_host: str, server_port: int,
                 username: str, password: str, local_port: int, dashboard_port: int):
        super().__init__()
        self.tunnel = tunnel
        self.server_host = server_host
        self.server_port = server_port
        self.username = username
        self.password = password
        self.local_port = local_port
        self.dashboard_port = dashboard_port

    def run(self):
        try:
            self.tunnel.remote_port = self.dashboard_port
            self.status_changed.emit("正在 SSH 登录...")
            success, msg = self.tunnel.connect(
                self.server_host, self.server_port,
                self.username, self.password, self.local_port
            )
            if success:
                self.finished.emit(True, msg)
            else:
                self.finished.emit(False, msg)
        except Exception as e:
            self.error_occurred.emit(str(e))
            self.finished.emit(False, str(e))


class GradientButton(QPushButton):
    """渐变色彩按钮"""
    def __init__(self, text, color_start="#FF6B6B", color_end="#EE5A5A"):
        super().__init__(text)
        self.color_start = color_start
        self.color_end = color_end
        self.setMinimumHeight(44)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.setStyleSheet(self._get_style())
        self._add_shadow()

    def _get_style(self):
        return f"""
            QPushButton {{
                background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
                    stop:0 {self.color_start}, stop:1 {self.color_end});
                color: white;
                border: none;
                border-radius: 10px;
                font-size: 14px;
                font-weight: bold;
            }}
            QPushButton:hover {{
                background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
                    stop:0 #FF8585, stop:1 #FF6B6B);
            }}
            QPushButton:pressed {{
                background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
                    stop:0 #EE5A5A, stop:1 #DD4A4A);
            }}
            QPushButton:disabled {{
                background: #CCCCCC;
                color: #888888;
            }}
        """

    def _add_shadow(self):
        shadow = QGraphicsDropShadowEffect()
        shadow.setBlurRadius(12)
        shadow.setXOffset(0)
        shadow.setYOffset(3)
        shadow.setColor(QColor(0, 0, 0, 50))
        self.setGraphicsEffect(shadow)


class StyledLineEdit(QLineEdit):
    """美化输入框"""
    def __init__(self, placeholder=""):
        super().__init__()
        self.setPlaceholderText(placeholder)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.setMinimumHeight(40)
        self.setStyleSheet("""
            QLineEdit {
                background-color: #FAFAFA;
                border: 1px solid #E0E0E0;
                border-radius: 6px;
                padding: 8px 12px;
                font-size: 13px;
                color: #333;
            }
            QLineEdit:focus {
                border: 2px solid #FF6B6B;
                background-color: white;
            }
            QLineEdit:hover {
                border: 1px solid #FFB3B3;
            }
        """)


class StyledSpinBox(QSpinBox):
    """美化数字输入框"""
    def __init__(self):
        super().__init__()
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.setMinimumHeight(40)
        self.setStyleSheet("""
            QSpinBox {
                background-color: #FAFAFA;
                border: 1px solid #E0E0E0;
                border-radius: 6px;
                padding: 8px 25px 8px 12px;
                font-size: 13px;
                color: #333;
            }
            QSpinBox:focus {
                border: 2px solid #FF6B6B;
                background-color: white;
            }
            QSpinBox::up-button {
                border: none;
                background: transparent;
                width: 20px;
                border-radius: 3px;
                margin: 2px;
            }
            QSpinBox::down-button {
                border: none;
                background: transparent;
                width: 20px;
                border-radius: 3px;
                margin: 2px;
            }
            QSpinBox::up-arrow {
                image: none;
                border: none;
                background: #FF6B6B;
                width: 12px;
                height: 12px;
                border-radius: 2px;
                margin: 2px;
            }
            QSpinBox::down-arrow {
                image: none;
                border: none;
                background: #FF6B6B;
                width: 12px;
                height: 12px;
                border-radius: 2px;
                margin: 2px;
            }
            QSpinBox::up-arrow:hover, QSpinBox::down-arrow:hover {
                background: #EE5A5A;
            }
        """)


class OpenClawClient(QMainWindow):
    """OpenClaw 客户端主窗口"""

    def __init__(self):
        super().__init__()
        self.config_manager = ConfigManager()
        self.tunnel = OpenClawSSH()
        self.worker: Optional[ConnectionWorker] = None
        self.dashboard_url = ""
        self._init_ui()
        self._load_saved_config()
        self._setup_status_callback()

    def _init_ui(self):
        """初始化 UI"""
        self.setWindowTitle("OpenClaw 客户端")
        self.setMinimumSize(420, 580)
        self.resize(500, 700)

        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QVBoxLayout(central_widget)
        main_layout.setSpacing(10)
        main_layout.setContentsMargins(15, 12, 15, 15)

        # 标题区域 - 紧凑布局
        title_layout = QVBoxLayout()
        title_layout.setSpacing(2)

        title_label = QLabel("🦞 OpenClaw")
        title_label.setFont(QFont("Microsoft YaHei", 20, QFont.Weight.Bold))
        title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title_label.setStyleSheet("color: #FF6B6B;")
        title_layout.addWidget(title_label)

        subtitle = QLabel("安全便捷的 SSH 隧道连接工具")
        subtitle.setAlignment(Qt.AlignmentFlag.AlignCenter)
        subtitle.setStyleSheet("color: #999; font-size: 12px;")
        title_layout.addWidget(subtitle)

        main_layout.addLayout(title_layout)

        # 服务器配置组
        self._create_server_config(main_layout)

        # 端口设置组
        self._create_port_config(main_layout)

        # 按钮区域
        self._create_buttons(main_layout)

        # 状态显示
        self._create_status(main_layout)

        # 状态栏
        self.statusBar = QStatusBar()
        self.setStatusBar(self.statusBar)
        self.statusBar.setStyleSheet("""
            QStatusBar {
                background-color: #F5F5F5;
                border-top: 1px solid #E0E0E0;
                color: #888;
                font-size: 12px;
            }
        """)
        self.statusBar.showMessage("就绪")

    def _create_server_config(self, layout):
        """创建服务器配置组"""
        group = QGroupBox("服务器配置")
        group.setFont(QFont("Microsoft YaHei", 12, QFont.Weight.Bold))
        group.setStyleSheet("""
            QGroupBox {
                background-color: white;
                border: 1px solid #E8E8E8;
                border-radius: 12px;
                margin-top: 5px;
                padding-top: 10px;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 20px;
                padding: 0 10px;
                color: #FF6B6B;
            }
        """)

        grid = QGridLayout()
        grid.setSpacing(10)  # 行列间距
        grid.setContentsMargins(15, 20, 15, 15)  # 组内边距

        # 服务器 IP
        ip_label = QLabel("服务器 IP:")
        ip_label.setStyleSheet("color: #333; font-size: 13px; font-weight: 500;")
        ip_label.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        self.server_input = StyledLineEdit("例如：192.168.1.100")
        grid.addWidget(ip_label, 0, 0)
        grid.addWidget(self.server_input, 0, 1)

        # SSH 端口
        port_label = QLabel("SSH 端口:")
        port_label.setStyleSheet("color: #333; font-size: 13px; font-weight: 500;")
        port_label.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        self.ssh_port_spin = StyledSpinBox()
        self.ssh_port_spin.setRange(1, 65535)
        self.ssh_port_spin.setValue(22)
        grid.addWidget(port_label, 1, 0)
        grid.addWidget(self.ssh_port_spin, 1, 1)

        # SSH 用户名
        user_label = QLabel("SSH 用户名:")
        user_label.setStyleSheet("color: #333; font-size: 13px; font-weight: 500;")
        user_label.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        self.username_input = StyledLineEdit()
        self.username_input.setText("root")
        grid.addWidget(user_label, 2, 0)
        grid.addWidget(self.username_input, 2, 1)

        # SSH 密码
        pwd_label = QLabel("SSH 密码:")
        pwd_label.setStyleSheet("color: #333; font-size: 13px; font-weight: 500;")
        pwd_label.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        self.password_input = StyledLineEdit()
        self.password_input.setPlaceholderText("请输入 SSH 密码")
        self.password_input.setEchoMode(QLineEdit.EchoMode.Password)
        grid.addWidget(pwd_label, 3, 0)
        grid.addWidget(self.password_input, 3, 1)

        # 保存配置 - 单独一行
        self.save_config_check = QCheckBox("保存配置（AES 加密存储）")
        self.save_config_check.setStyleSheet("""
            QCheckBox {
                color: #666;
                font-size: 13px;
                spacing: 8px;
                padding: 5px;
            }
            QCheckBox::indicator {
                width: 18px;
                height: 18px;
                border-radius: 4px;
                border: 2px solid #FF6B6B;
            }
            QCheckBox::indicator:checked {
                background-color: #FF6B6B;
            }
        """)
        grid.addWidget(self.save_config_check, 4, 0, 1, 2)

        # 设置列 Stretch，输入框占满剩余空间
        grid.setColumnStretch(1, 1)

        group.setLayout(grid)
        layout.addWidget(group)

    def _create_port_config(self, layout):
        """创建端口设置组"""
        group = QGroupBox("端口设置")
        group.setFont(QFont("Microsoft YaHei", 12, QFont.Weight.Bold))
        group.setStyleSheet("""
            QGroupBox {
                background-color: white;
                border: 1px solid #E8E8E8;
                border-radius: 12px;
                margin-top: 5px;
                padding-top: 10px;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 20px;
                padding: 0 10px;
                color: #4ECDC4;
            }
        """)

        port_layout = QVBoxLayout()
        port_layout.setSpacing(12)
        port_layout.setContentsMargins(15, 10, 15, 10)

        # 本地端口
        local_widget = QWidget()
        local_layout = QHBoxLayout(local_widget)
        local_layout.setContentsMargins(0, 0, 0, 0)
        local_layout.setSpacing(12)
        local_label = QLabel("本地端口:")
        local_label.setStyleSheet("color: #333; font-size: 13px;")
        local_label.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        self.local_port_spin = StyledSpinBox()
        self.local_port_spin.setRange(1024, 65535)
        self.local_port_spin.setValue(8080)
        local_layout.addWidget(local_label)
        local_layout.addWidget(self.local_port_spin, 1)
        port_layout.addWidget(local_widget)

        # Dashboard 端口
        dash_widget = QWidget()
        dash_layout = QHBoxLayout(dash_widget)
        dash_layout.setContentsMargins(0, 0, 0, 0)
        dash_layout.setSpacing(12)
        dash_label = QLabel("Dashboard 端口:")
        dash_label.setStyleSheet("color: #333; font-size: 13px;")
        dash_label.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        self.dashboard_port_spin = StyledSpinBox()
        self.dashboard_port_spin.setRange(1, 65535)
        self.dashboard_port_spin.setValue(18789)
        dash_layout.addWidget(dash_label)
        dash_layout.addWidget(self.dashboard_port_spin, 1)
        port_layout.addWidget(dash_widget)

        group.setLayout(port_layout)
        layout.addWidget(group)

    def _create_buttons(self, layout):
        """创建按钮区域"""
        btn_layout = QHBoxLayout()
        btn_layout.setSpacing(12)

        self.connect_btn = GradientButton("连接服务器")
        self.connect_btn.clicked.connect(self._on_connect_clicked)

        self.disconnect_btn = GradientButton("断开连接", "#4ECDC4", "#45B7AF")
        self.disconnect_btn.clicked.connect(self._on_disconnect_clicked)
        self.disconnect_btn.setEnabled(False)

        btn_layout.addWidget(self.connect_btn, 1)
        btn_layout.addWidget(self.disconnect_btn, 1)

        layout.addLayout(btn_layout)

    def _create_status(self, layout):
        """创建状态显示"""
        group = QGroupBox("连接状态")
        group.setFont(QFont("Microsoft YaHei", 12, QFont.Weight.Bold))
        group.setStyleSheet("""
            QGroupBox {
                background-color: white;
                border: 1px solid #E8E8E8;
                border-radius: 12px;
                margin-top: 5px;
                padding-top: 10px;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 20px;
                padding: 0 10px;
                color: #999;
            }
        """)

        status_layout = QVBoxLayout()
        self.status_label = QLabel("未连接")
        self.status_label.setFont(QFont("Microsoft YaHei", 12))
        self.status_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.status_label.setMinimumHeight(45)
        self.status_label.setStyleSheet("""
            QLabel {
                background-color: #F5F5F5;
                border-radius: 8px;
                color: #999;
            }
        """)
        status_layout.addWidget(self.status_label)
        group.setLayout(status_layout)
        layout.addWidget(group)

    def _load_saved_config(self):
        """加载保存的配置"""
        saved = self.config_manager.get_saved_config()
        if saved.get("save_config") and saved.get("server"):
            server = saved["server"]
            if ":" in server:
                host, port = server.rsplit(":", 1)
                self.server_input.setText(host)
                self.ssh_port_spin.setValue(int(port))
            else:
                self.server_input.setText(server)
            self.password_input.setText(saved["password"])
            self.save_config_check.setChecked(True)
            self.local_port_spin.setValue(saved.get("local_port", 8080))
            self.dashboard_port_spin.setValue(saved.get("server_port", 18789))

    def _setup_status_callback(self):
        """设置状态回调"""
        def on_status(status: str):
            self.status_label.setText(status)
            if "已连接" in status:
                self.status_label.setStyleSheet("""
                    QLabel {
                        background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                            stop:0 #E8F5E9, stop:1 #C8E6C9);
                        border-radius: 8px;
                        color: #2E7D32;
                        font-weight: bold;
                    }
                """)
            elif "正在" in status:
                self.status_label.setStyleSheet("""
                    QLabel {
                        background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                            stop:0 #FFF3E0, stop:1 #FFE0B2);
                        border-radius: 8px;
                        color: #EF6C00;
                    }
                """)
            elif "失败" in status or "错误" in status:
                self.status_label.setStyleSheet("""
                    QLabel {
                        background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                            stop:0 #FFEBEE, stop:1 #FFCDD2);
                        border-radius: 8px;
                        color: #C62828;
                    }
                """)
            else:
                self.status_label.setStyleSheet("""
                    QLabel {
                        background-color: #F5F5F5;
                        border-radius: 8px;
                        color: #999;
                    }
                """)

        self.tunnel.status_callback = on_status

    def _on_connect_clicked(self):
        """连接按钮点击"""
        server_host = self.server_input.text().strip()
        server_port = self.ssh_port_spin.value()
        username = self.username_input.text().strip()
        password = self.password_input.text().strip()
        local_port = self.local_port_spin.value()
        dashboard_port = 18789

        if not server_host:
            QMessageBox.warning(self, "输入错误", "服务器 IP 不能为空")
            return
        if not username:
            QMessageBox.warning(self, "输入错误", "SSH 用户名不能为空")
            return
        if not password:
            QMessageBox.warning(self, "输入错误", "SSH 密码不能为空")
            return

        self.connect_btn.setEnabled(False)
        self.disconnect_btn.setEnabled(True)
        self.server_input.setEnabled(False)
        self.ssh_port_spin.setEnabled(False)
        self.username_input.setEnabled(False)
        self.password_input.setEnabled(False)

        save_config = self.save_config_check.isChecked()
        self.config_manager.save_server_config(f"{server_host}:{server_port}", password, save_config)
        self.config_manager.update_port_settings(local_port, dashboard_port)

        self.tunnel.remote_port = dashboard_port
        self.worker = ConnectionWorker(
            self.tunnel, server_host, server_port, username, password, local_port, dashboard_port
        )
        self.worker.status_changed.connect(self._on_worker_status)
        self.worker.error_occurred.connect(self._on_worker_error)
        self.worker.finished.connect(self._on_worker_finished)
        self.worker.start()

    def _on_worker_status(self, status: str):
        self.status_label.setText(status)

    def _on_worker_error(self, error: str):
        self.statusBar.showMessage(f"错误：{error}")
        self._reset_ui_state()

    def _on_worker_finished(self, success: bool, message: str):
        if success:
            self.dashboard_url = message
            QTimer.singleShot(500, self._open_dashboard)
            QMessageBox.information(
                self, "连接成功",
                f"SSH 隧道建立成功！\n\n访问地址：{message}"
            )
        else:
            QMessageBox.warning(self, "连接失败", message)
            self._reset_ui_state()

    def _open_dashboard(self):
        try:
            webbrowser.open(self.dashboard_url)
        except Exception as e:
            self.statusBar.showMessage(f"无法打开浏览器：{e}")

    def _on_disconnect_clicked(self):
        self.tunnel.disconnect()
        self._reset_ui_state()
        self.status_label.setText("已断开")

    def _reset_ui_state(self):
        self.connect_btn.setEnabled(True)
        self.disconnect_btn.setEnabled(False)
        self.server_input.setEnabled(True)
        self.ssh_port_spin.setEnabled(True)
        self.username_input.setEnabled(True)
        self.password_input.setEnabled(True)

    def closeEvent(self, event):
        if self.tunnel.is_connected:
            self.tunnel.disconnect()
        event.accept()


def main():
    """主函数"""
    QApplication.setHighDpiScaleFactorRoundingPolicy(
        Qt.HighDpiScaleFactorRoundingPolicy.PassThrough
    )

    app = QApplication(sys.argv)
    app.setStyle("Fusion")

    icon_path = os.path.join(os.path.dirname(__file__), 'lobster_icon.ico')
    if os.path.exists(icon_path):
        app.setWindowIcon(QIcon(icon_path))

    app.setStyleSheet("""
        QMainWindow {
            background-color: #F5F7FA;
        }
        QWidget {
            font-family: "Microsoft YaHei", "Segoe UI", sans-serif;
        }
    """)

    window = OpenClawClient()
    window.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
