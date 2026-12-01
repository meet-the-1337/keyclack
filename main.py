#!/usr/bin/env python3
import sys
import os
from pathlib import Path
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QPushButton, QSlider, QLineEdit, QRadioButton, QButtonGroup,
    QFrame, QSystemTrayIcon, QMenu, QInputDialog, QMessageBox, QTextEdit,
    QScrollArea
)
from PyQt6.QtCore import Qt, QSize
from PyQt6.QtGui import QIcon, QFont, QColor
from PyQt6.QtNetwork import QLocalServer, QLocalSocket

from config import load_config, save_config, DEFAULT_PROFILES, SOUNDS_DIR
from audio import SoundEngine
from listener import KeyboardListener

SOCKET_NAME = "keyclack_single_instance_sock"

def check_single_instance():
    socket = QLocalSocket()
    socket.connectToServer(SOCKET_NAME)
    if socket.waitForConnected(300):
        # Already running: signal existing instance to show its window and exit
        socket.write(b"show\n")
        socket.waitForBytesWritten(500)
        socket.waitForDisconnected(500)
        return False
    return True

class SoundProfileCard(QFrame):
    def __init__(self, profile_id, info, is_selected, on_select):
        super().__init__()
        self.profile_id = profile_id
        self.on_select = on_select
        self.is_selected = is_selected

        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setObjectName("profileCard")
        self.update_style()

        layout = QHBoxLayout(self)
        layout.setContentsMargins(14, 10, 14, 10)
        layout.setSpacing(12)

        # Icon
        icon_lbl = QLabel(info.get("icon", "⌨️"))
        icon_lbl.setFont(QFont("Segoe UI Emoji", 20))
        layout.addWidget(icon_lbl)

        # Text column
        text_layout = QVBoxLayout()
        text_layout.setSpacing(2)

        title_layout = QHBoxLayout()
        title_lbl = QLabel(info["name"])
        title_lbl.setFont(QFont("Inter", 10, QFont.Weight.Bold))
        title_lbl.setStyleSheet("color: #cdd6f4;")
        title_layout.addWidget(title_lbl)

        badge_lbl = QLabel(f" {info['badge']} ")
        badge_lbl.setFont(QFont("Inter", 8, QFont.Weight.Bold))
        badge_lbl.setStyleSheet(
            "background-color: #313244; color: #89b4fa; border-radius: 4px; padding: 2px 6px;"
        )
        title_layout.addWidget(badge_lbl)
        title_layout.addStretch()
        text_layout.addLayout(title_layout)

        desc_lbl = QLabel(info["description"])
        desc_lbl.setFont(QFont("Inter", 9))
        desc_lbl.setStyleSheet("color: #a6adc8;")
        desc_lbl.setWordWrap(True)
        text_layout.addWidget(desc_lbl)

        layout.addLayout(text_layout)

        # Radio button indicator
        self.radio = QRadioButton()
        self.radio.setChecked(is_selected)
        self.radio.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        layout.addWidget(self.radio)

    def mousePressEvent(self, event):
        self.on_select(self.profile_id)

    def set_selected(self, selected: bool):
        self.is_selected = selected
        self.radio.setChecked(selected)
        self.update_style()

    def update_style(self):
        if self.is_selected:
            self.setStyleSheet("""
                QFrame#profileCard {
                    background-color: #1e1e2e;
                    border: 2px solid #89b4fa;
                    border-radius: 10px;
                }
            """)
        else:
            self.setStyleSheet("""
                QFrame#profileCard {
                    background-color: #181825;
                    border: 1px solid #313244;
                    border-radius: 10px;
                }
                QFrame#profileCard:hover {
                    background-color: #1e1e2e;
                    border: 1px solid #45475a;
                }
            """)

class KeyClackApp(QMainWindow):
    def __init__(self):
        super().__init__()
        self.config = load_config()

        # Enforce single instance server
        self.local_server = QLocalServer(self)
        QLocalServer.removeServer(SOCKET_NAME)
        self.local_server.listen(SOCKET_NAME)
        self.local_server.newConnection.connect(self.on_ipc_connection)

        # Audio engine and global keyboard listener
        self.sound_engine = SoundEngine()
        self.sound_engine.set_volume(self.config.get("volume", 75))
        self.sound_engine.set_enabled(self.config.get("enabled", True))
        self.sound_engine.set_profile(self.config.get("profile", "cherrymx-blue"))

        self.listener = KeyboardListener(self.sound_engine)
        self.listener.start()

        self.cards = {}
        self.init_ui()
        self.init_tray()

    def on_ipc_connection(self):
        client = self.local_server.nextPendingConnection()
        if client:
            def process():
                try:
                    msg = bytes(client.readAll()).decode("utf-8").strip()
                    if msg == "show":
                        self.show_window()
                except Exception:
                    pass
                client.disconnectFromServer()

            if client.bytesAvailable():
                process()
            else:
                client.readyRead.connect(process)

    def init_ui(self):
        app_name = self.config.get("app_name", "KeyClack")
        self.setWindowTitle(f"{app_name} — Mechanical Keyboard Sound Customizer")
        self.resize(560, 760)
        self.setMinimumSize(500, 600)
        self.setStyleSheet("background-color: #11111b; color: #cdd6f4;")

        icon_path = Path(__file__).parent / "keyclack.svg"
        if icon_path.exists():
            self.setWindowIcon(QIcon(str(icon_path)))

        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QVBoxLayout(central_widget)
        main_layout.setContentsMargins(20, 16, 20, 16)
        main_layout.setSpacing(14)

        # --- Top Header: App Name Customizer ---
        header_layout = QHBoxLayout()
        self.app_title_lbl = QLabel(app_name)
        self.app_title_lbl.setFont(QFont("Inter", 16, QFont.Weight.Bold))
        self.app_title_lbl.setStyleSheet("color: #89b4fa;")
        header_layout.addWidget(self.app_title_lbl)

        rename_btn = QPushButton("✏️ Rename App")
        rename_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        rename_btn.setFont(QFont("Inter", 9))
        rename_btn.setStyleSheet("""
            QPushButton {
                background-color: #1e1e2e;
                color: #cdd6f4;
                border: 1px solid #313244;
                border-radius: 8px;
                padding: 5px 12px;
            }
            QPushButton:hover {
                background-color: #313244;
            }
        """)
        rename_btn.clicked.connect(self.rename_app_dialog)
        header_layout.addWidget(rename_btn)
        main_layout.addLayout(header_layout)

        # --- Master Sound Toggler Card ---
        self.toggle_card = QFrame()
        self.toggle_card.setObjectName("toggleCard")
        toggle_layout = QHBoxLayout(self.toggle_card)
        toggle_layout.setContentsMargins(16, 12, 16, 12)

        toggle_info_layout = QVBoxLayout()
        toggle_title = QLabel("Keyboard Audio Simulation")
        toggle_title.setFont(QFont("Inter", 11, QFont.Weight.Bold))
        toggle_info_layout.addWidget(toggle_title)

        self.toggle_desc = QLabel("Active — Playing globally across all apps")
        self.toggle_desc.setFont(QFont("Inter", 9))
        toggle_info_layout.addWidget(self.toggle_desc)
        toggle_layout.addLayout(toggle_info_layout)

        self.toggle_btn = QPushButton()
        self.toggle_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.toggle_btn.setFont(QFont("Inter", 10, QFont.Weight.Bold))
        self.toggle_btn.setFixedSize(110, 36)
        self.toggle_btn.clicked.connect(self.toggle_sound)
        toggle_layout.addWidget(self.toggle_btn)

        main_layout.addWidget(self.toggle_card)
        self.update_toggle_card_ui()

        # --- Profile Switcher Section ---
        profiles_header = QLabel("Sound Profile Switcher (Monkeytype Authentic)")
        profiles_header.setFont(QFont("Inter", 10, QFont.Weight.Bold))
        profiles_header.setStyleSheet("color: #bac2de; margin-top: 2px;")
        main_layout.addWidget(profiles_header)

        # Scroll area for profile cards
        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        scroll_area.setFrameShape(QFrame.Shape.NoFrame)
        scroll_area.setStyleSheet("""
            QScrollArea {
                background: transparent;
                border: none;
            }
            QScrollBar:vertical {
                background: #181825;
                width: 8px;
                border-radius: 4px;
                margin: 0px;
            }
            QScrollBar::handle:vertical {
                background: #45475a;
                min-height: 24px;
                border-radius: 4px;
            }
            QScrollBar::handle:vertical:hover {
                background: #585b70;
            }
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
                height: 0px;
            }
        """)

        scroll_widget = QWidget()
        scroll_widget.setStyleSheet("background: transparent;")
        cards_layout = QVBoxLayout(scroll_widget)
        cards_layout.setContentsMargins(0, 0, 4, 0)
        cards_layout.setSpacing(8)

        curr_profile = self.config.get("profile", "cherrymx-blue")
        for pid, pinfo in DEFAULT_PROFILES.items():
            is_selected = (pid == curr_profile)
            card = SoundProfileCard(pid, pinfo, is_selected, self.select_profile)
            self.cards[pid] = card
            cards_layout.addWidget(card)

        scroll_area.setWidget(scroll_widget)
        main_layout.addWidget(scroll_area, 1)

        # --- Volume Slider ---
        vol_layout = QHBoxLayout()
        vol_label = QLabel("Volume")
        vol_label.setFont(QFont("Inter", 10, QFont.Weight.Bold))
        vol_label.setStyleSheet("color: #bac2de;")
        vol_layout.addWidget(vol_label)

        self.vol_slider = QSlider(Qt.Orientation.Horizontal)
        self.vol_slider.setRange(0, 100)
        self.vol_slider.setValue(self.config.get("volume", 75))
        self.vol_slider.setStyleSheet("""
            QSlider::groove:horizontal {
                height: 6px;
                background: #313244;
                border-radius: 3px;
            }
            QSlider::sub-page:horizontal {
                background: #89b4fa;
                border-radius: 3px;
            }
            QSlider::handle:horizontal {
                background: #cdd6f4;
                border: 2px solid #89b4fa;
                width: 16px;
                margin-top: -5px;
                margin-bottom: -5px;
                border-radius: 8px;
            }
        """)
        self.vol_slider.valueChanged.connect(self.on_volume_changed)
        vol_layout.addWidget(self.vol_slider)

        self.vol_val_lbl = QLabel(f"{self.config.get('volume', 75)}%")
        self.vol_val_lbl.setFont(QFont("Inter", 10))
        self.vol_val_lbl.setFixedWidth(42)
        vol_layout.addWidget(self.vol_val_lbl)
        main_layout.addLayout(vol_layout)

        # --- Interactive Typing Test Area ---
        test_header = QLabel("Interactive Typing Test")
        test_header.setFont(QFont("Inter", 10, QFont.Weight.Bold))
        test_header.setStyleSheet("color: #bac2de;")
        main_layout.addWidget(test_header)

        self.test_input = QLineEdit()
        self.test_input.setPlaceholderText("Type anything here to test the sound profile...")
        self.test_input.setFont(QFont("Inter", 10))
        self.test_input.setStyleSheet("""
            QLineEdit {
                background-color: #181825;
                color: #cdd6f4;
                border: 1px solid #313244;
                border-radius: 8px;
                padding: 10px 12px;
            }
            QLineEdit:focus {
                border: 1px solid #89b4fa;
            }
        """)
        main_layout.addWidget(self.test_input)

    def init_tray(self):
        icon_path = Path(__file__).parent / "keyclack.svg"
        if not icon_path.exists():
            return

        self.tray = QSystemTrayIcon(QIcon(str(icon_path)), self)
        app_name = self.config.get("app_name", "KeyClack")
        self.tray.setToolTip(f"{app_name} (Active: {self.config.get('profile', 'cherrymx-blue')})")

        menu = QMenu()
        menu.setStyleSheet("""
            QMenu {
                background-color: #1e1e2e;
                color: #cdd6f4;
                border: 1px solid #313244;
                border-radius: 8px;
                padding: 4px;
            }
            QMenu::item:selected {
                background-color: #89b4fa;
                color: #11111b;
                border-radius: 4px;
            }
        """)

        toggle_action = menu.addAction("🔊 Toggle Sound")
        toggle_action.triggered.connect(self.toggle_sound)

        menu.addSeparator()

        # Profiles submenu
        profiles_menu = menu.addMenu("🎵 Sound Profiles")
        for pid, pinfo in DEFAULT_PROFILES.items():
            act = profiles_menu.addAction(f"{pinfo['icon']} {pinfo['name']}")
            act.triggered.connect(lambda checked, p=pid: self.select_profile(p))

        menu.addSeparator()
        show_action = menu.addAction("🪟 Show Window")
        show_action.triggered.connect(self.show_window)

        quit_action = menu.addAction("❌ Quit")
        quit_action.triggered.connect(self.quit_app)

        self.tray.setContextMenu(menu)
        self.tray.activated.connect(self.on_tray_activated)
        self.tray.show()

    def on_tray_activated(self, reason):
        if reason == QSystemTrayIcon.ActivationReason.Trigger:
            self.show_window()

    def show_window(self):
        self.show()
        self.setWindowState(self.windowState() & ~Qt.WindowState.WindowMinimized | Qt.WindowState.WindowActive)
        self.raise_()
        self.activateWindow()

    def closeEvent(self, event):
        # Minimize to tray instead of quitting
        event.ignore()
        self.hide()
        if hasattr(self, 'tray') and self.tray.isVisible():
            self.tray.showMessage(
                self.config.get("app_name", "KeyClack"),
                "Running in background. Keystrokes will play sounds.",
                QSystemTrayIcon.MessageIcon.Information,
                2000
            )

    def quit_app(self):
        self.listener.stop()
        QApplication.quit()

    def rename_app_dialog(self):
        curr_name = self.config.get("app_name", "KeyClack")
        new_name, ok = QInputDialog.getText(
            self, "Customize App Name", "Enter new desktop app name:", text=curr_name
        )
        if ok and new_name.strip():
            new_name = new_name.strip()
            self.config["app_name"] = new_name
            save_config(self.config)
            self.app_title_lbl.setText(new_name)
            self.setWindowTitle(f"{new_name} — Mechanical Keyboard Sound Customizer")
            if hasattr(self, 'tray'):
                self.tray.setToolTip(f"{new_name} (Active: {self.config.get('profile')})")

    def toggle_sound(self):
        is_enabled = not self.config.get("enabled", True)
        self.config["enabled"] = is_enabled
        save_config(self.config)
        self.sound_engine.set_enabled(is_enabled)
        self.update_toggle_card_ui()

    def update_toggle_card_ui(self):
        enabled = self.config.get("enabled", True)
        if enabled:
            self.toggle_card.setStyleSheet("""
                QFrame#toggleCard {
                    background-color: #1e1e2e;
                    border: 1px solid #a6e3a1;
                    border-radius: 12px;
                }
            """)
            self.toggle_desc.setText("🟢 Active — Playing globally across all apps")
            self.toggle_desc.setStyleSheet("color: #a6e3a1;")
            self.toggle_btn.setText("TURN OFF")
            self.toggle_btn.setStyleSheet("""
                QPushButton {
                    background-color: #f38ba8;
                    color: #11111b;
                    border: none;
                    border-radius: 8px;
                }
                QPushButton:hover {
                    background-color: #eba0ac;
                }
            """)
        else:
            self.toggle_card.setStyleSheet("""
                QFrame#toggleCard {
                    background-color: #181825;
                    border: 1px solid #45475a;
                    border-radius: 12px;
                }
            """)
            self.toggle_desc.setText("⚪ Muted — Typing sound disabled")
            self.toggle_desc.setStyleSheet("color: #6c7086;")
            self.toggle_btn.setText("TURN ON")
            self.toggle_btn.setStyleSheet("""
                QPushButton {
                    background-color: #a6e3a1;
                    color: #11111b;
                    border: none;
                    border-radius: 8px;
                }
                QPushButton:hover {
                    background-color: #94e2d5;
                }
            """)

    def select_profile(self, profile_id):
        self.config["profile"] = profile_id
        save_config(self.config)
        self.sound_engine.set_profile(profile_id)

        for pid, card in self.cards.items():
            card.set_selected(pid == profile_id)

        if hasattr(self, 'tray'):
            app_name = self.config.get("app_name", "KeyClack")
            self.tray.setToolTip(f"{app_name} (Active: {profile_id})")

        # Play preview sound only if enabled
        if self.config.get("enabled", True):
            self.sound_engine.play_key("press")

    def on_volume_changed(self, val):
        self.config["volume"] = val
        self.vol_val_lbl.setText(f"{val}%")
        self.sound_engine.set_volume(val)
        save_config(self.config)

def main():
    app = QApplication(sys.argv)

    # Single-instance lock: if already running, focus existing window and exit
    if not check_single_instance():
        print("KeyClack is already running. Brought existing instance to front.")
        sys.exit(0)

    window = KeyClackApp()
    window.show()
    sys.exit(app.exec())

if __name__ == "__main__":
    main()
