
import sys
import asyncio
import os
import tempfile
import urllib.request
import win32com.client
import win32gui
import win32crypt

from PyQt6.QtWidgets import (
    QApplication, QDialog, QVBoxLayout,
    QLabel, QLineEdit, QPushButton, QMessageBox
)
from PyQt6.QtCore import Qt

from bale import BaleClient, Peer, events, auth, pb
from winotify import Notification

# Suppress all console output (print statements and error logs).
_console_sink = open(os.devnull, "w", encoding="utf-8")
sys.stdout = _console_sink
sys.stderr = _console_sink

avatar_cache = {}


# -------------------- Saved Login --------------------

TOKEN_FILE = os.path.join(
    os.environ.get("APPDATA", os.path.expanduser("~")),
    "BaleNotifier",
    "session.dat"
)

def save_token(token):
    os.makedirs(os.path.dirname(TOKEN_FILE), exist_ok=True)
    result = win32crypt.CryptProtectData(
        token.encode("utf-8"),
        "Bale Notifier session",
        None, None, None, 0
    )
    encrypted = result[1] if isinstance(result, tuple) else result
    with open(TOKEN_FILE, "wb") as file:
        file.write(encrypted)

def load_token():
    if not os.path.isfile(TOKEN_FILE):
        return None

    try:
        with open(TOKEN_FILE, "rb") as file:
            encrypted = file.read()

        result = win32crypt.CryptUnprotectData(
            encrypted, None, None, None, 0
        )
        decrypted = result[1] if isinstance(result, tuple) else result
        return decrypted.decode("utf-8")
    except Exception as e:
        print("SAVED TOKEN ERROR:", repr(e))
        return None

async def validate_token(token):
    client = BaleClient(token)
    async with client:
        await client.get_me()



# -------------------- Login --------------------

class LoginWindow(QDialog):
    def __init__(self):
        super().__init__()

        self.setWindowTitle("Bale Notifier")
        self.setFixedSize(350, 200)
        self.setLayoutDirection(Qt.LayoutDirection.RightToLeft)

        layout = QVBoxLayout(self)

        layout.addWidget(
            QLabel("شماره موبایل خود را وارد کنید:")
        )

        self.phone = QLineEdit()
        self.phone.setPlaceholderText("98912xxxxxxx")
        layout.addWidget(self.phone)

        self.code = QLineEdit()
        self.code.setPlaceholderText("کد تأیید")
        self.code.hide()
        layout.addWidget(self.code)

        self.button = QPushButton("ارسال کد")
        self.button.clicked.connect(self.handle_login)
        layout.addWidget(self.button)

        self.session = None
        self.token = None

    def handle_login(self):
        if not self.session:
            phone = (
                self.phone.text()
                .strip()
                .replace("+", "")
                .replace(" ", "")
            )

            if not phone.isdigit():
                QMessageBox.warning(
                    self,
                    "خطا",
                    "شماره موبایل معتبر نیست."
                )
                return

            try:
                self.session = auth.start_phone_auth(
                    int(phone)
                )

                self.phone.hide()
                self.code.show()
                self.button.setText("تأیید کد")

            except Exception as e:
                QMessageBox.critical(
                    self,
                    "خطای ورود",
                    str(e)
                )

        else:
            code = self.code.text().strip()

            if not code:
                QMessageBox.warning(
                    self,
                    "خطا",
                    "کد را وارد کنید."
                )
                return

            try:
                result = auth.validate_code(
                    self.session.transaction_hash,
                    code
                )

                self.token = result.access_token
                self.accept()

            except Exception as e:
                QMessageBox.critical(
                    self,
                    "خطای ورود",
                    str(e)
                )


# -------------------- Image Download --------------------

def download_image(url, path):
    request = urllib.request.Request(
        url,
        headers={"User-Agent": "Mozilla/5.0"}
    )

    with urllib.request.urlopen(
        request,
        timeout=30
    ) as response:
        data = response.read()

    if not data.startswith(b"\xff\xd8\xff"):
        raise ValueError(
            "فایل دریافتی تصویر JPEG معتبر نیست."
        )

    with open(path, "wb") as file:
        file.write(data)

    return path


# -------------------- Avatar --------------------

async def get_avatar(client, user_id, profile):
    if user_id in avatar_cache:
        path = avatar_cache[user_id]

        if os.path.isfile(path):
            return path

    try:
        request = pb.LoadAvatarsRequest()
        request.peer.uid = user_id
        request.peer.accessHash = profile.peer.access_hash

        result = await client.users.LoadAvatars(request)
        avatars = result.avatars.avatars

        if not avatars:
            return None

        location = avatars[0].largeImage.fileLocation

        response = await client.files.GetNasimFileUrl(
            file=location
        )

        url = response.fileUrl.url

        folder = os.path.join(
            tempfile.gettempdir(),
            "BaleNotifierAvatars"
        )

        os.makedirs(folder, exist_ok=True)

        path = os.path.join(
            folder,
            f"{user_id}.jpg"
        )

        await asyncio.to_thread(
            download_image,
            url,
            path
        )

        avatar_cache[user_id] = path
        return path

    except Exception as e:
        print("AVATAR ERROR:", repr(e))
        return None


# -------------------- Message Type --------------------

def get_message_text(event):
    outer = getattr(event, "message", None)
    content = getattr(outer, "message", None)

    if content is None:
        return getattr(event, "text", "") or "پیام بدون متن"

    try:
        fields = content.ListFields()
    except Exception:
        fields = []

    if not fields:
        return "پیام بدون متن"

    field, value = fields[0]
    kind = field.name.lower()

    print("MESSAGE TYPE:", field.name)

    if "text" in kind:
        return getattr(value, "text", "") or "پیام متنی"

    if "json" in kind:
        import json

        try:
            data = json.loads(value.rawJson)

            if data.get("dataType") == "location":
                location = data.get("data", {}).get("location", {})
                lat = location.get("latitude")
                lon = location.get("longitude")

                return f"📍 موقعیت مکانی\nعرض: {lat}\nطول: {lon}"

        except Exception as e:
            print("JSON ERROR:", repr(e))

    if "sticker" in kind:
        return "🎭 استیکر"

    if "video" in kind:
        return "🎬 ویدیو"

    if "document" in kind:
        mime = getattr(value, "mimeType", "").lower()
        filename = getattr(value, "name", "")

        if mime.startswith("image/"):
            return "🖼️ عکس"

        if mime.startswith("video/"):
            return "🎬 ویدیو"

        if mime.startswith("audio/"):
            return "🎤 پیام صوتی"

        if "documentExVoice" in str(value):
            return "🎤 پیام صوتی"

        if "sticker" in mime:
            return "🎭 استیکر"

        return f"📁 فایل: {filename}" if filename else "📁 فایل"

    if "audio" in kind or "voice" in kind:
        return "🎤 پیام صوتی"

    if "contact" in kind:
        return "👤 مخاطب"

    return "پیام بدون متن"
# -------------------- Notification --------------------

def notify(title, message, url=None, icon=None):
    try:
        notif = Notification(
            app_id="Bale Notifier",
            title=str(title)[:100],
            msg=str(message)[:250] or "(پیام بدون متن)",
            duration="long",
            launch=url,
            icon=icon
        )

        notif.show()

    except Exception as e:
        print("NOTIFICATION ERROR:", repr(e))


# -------------------- User ID --------------------

def get_user_id(sender):
    peer = getattr(sender, "peer", sender)
    return getattr(peer, "id", None)


# -------------------- Active Bale Window --------------------

def is_bale_window_active():
    try:
        hwnd = win32gui.GetForegroundWindow()

        if not hwnd:
            return False

        title = win32gui.GetWindowText(hwnd).strip().casefold()
        print("ACTIVE WINDOW:", title)

        keywords = ("bale", "بله", "web.bale.ai")
        return any(word in title for word in keywords)

    except Exception as e:
        print("WINDOW CHECK ERROR:", repr(e))
        return False


# -------------------- Bale Client --------------------

async def run_bale(token):
    client = BaleClient(token)

    @client.on(events.NewMessage)
    async def on_message(event):
        outer = getattr(event, "message", None)

        # Ignore messages sent by the current account
        if getattr(outer, "out", False) or getattr(event, "out", False):
            print("OUTGOING MESSAGE: Ignored")
            return

        # Ignore notifications while a Bale window is in the foreground
        if is_bale_window_active():
            print("BALE WINDOW IS ACTIVE: Notification ignored")
            return

        print("\nNEW MESSAGE")

        message = get_message_text(event)

        try:
            sender = await client.get_entity(event.peer)

            user_id = get_user_id(sender)

            if not user_id:
                raise Exception("شناسه فرستنده پیدا نشد.")

            profile = await client.get_full(
                Peer.user(user_id)
            )

            name = (
                profile.title
                or profile.username
                or str(user_id)
            )

            avatar = await get_avatar(
                client,
                user_id,
                profile
            )

            url = (
                f"https://web.bale.ai/chat?uid={user_id}"
            )

        except Exception as e:
            print(
                "SENDER ERROR:",
                repr(e)
            )

            name = "مخاطب ناشناس"
            avatar = None
            url = None

        print("SENDER:", name)
        print("MESSAGE:", message)
        print("AVATAR:", avatar)

        notify(
            name,
            message,
            url,
            avatar
        )

    async with client:
        await client.get_me()

        notify(
            "بله",
            "اعلان پیام‌ها فعال شد."
        )

        await client.run_until_disconnected()


# -------------------- Startup --------------------

def add_to_startup():
    startup = os.path.join(
        os.environ["APPDATA"],
        r"Microsoft\Windows\Start Menu\Programs\Startup"
    )

    os.makedirs(startup, exist_ok=True)

    if getattr(sys, "frozen", False):
        target = sys.executable
        arguments = ""
        working_directory = os.path.dirname(sys.executable)
    else:
        # Use pythonw.exe so Windows does not open a console window at login.
        pythonw = os.path.join(os.path.dirname(sys.executable), "pythonw.exe")
        target = pythonw if os.path.isfile(pythonw) else sys.executable
        script = os.path.abspath(sys.argv[0])
        arguments = f'"{script}"'
        working_directory = os.path.dirname(script)

    shortcut_path = os.path.join(
        startup,
        "Bale Notifier.lnk"
    )

    shell = win32com.client.Dispatch("WScript.Shell")

    shortcut = shell.CreateShortCut(shortcut_path)
    shortcut.Targetpath = target
    shortcut.Arguments = arguments
    shortcut.WorkingDirectory = working_directory
    shortcut.save()

# -------------------- Main --------------------

def main():
    app = QApplication(sys.argv)
    app.setApplicationName("Bale Notifier")

    token = load_token()

    if token:
        try:
            asyncio.run(validate_token(token))
            print("SAVED SESSION: Valid")
        except Exception as e:
            print("SAVED SESSION VALIDATION ERROR:", repr(e))
            QMessageBox.warning(
                None,
                "ورود ذخیره‌شده در دسترس نیست",
                "نشست ذخیره‌شده معتبر نیست یا اتصال به بله برقرار نشد.\n"
                "لطفاً دوباره وارد حساب شوید.\n\n" + str(e)
            )
            token = None

    if not token:
        window = LoginWindow()
        window.setWindowFlag(
            Qt.WindowType.WindowStaysOnTopHint
        )

        if window.exec() != QDialog.DialogCode.Accepted:
            return

        token = window.token

        try:
            save_token(token)
        except Exception as e:
            QMessageBox.critical(
                None,
                "خطای ذخیره ورود",
                "ورود انجام شد، اما ذخیره امن نشست ممکن نشد:\n" + str(e)
            )

    try:
        add_to_startup()
        asyncio.run(run_bale(token))

    except Exception as e:
        QMessageBox.critical(
            None,
            "خطای اعلان بله",
            str(e)
        )


if __name__ == "__main__":
    main()
