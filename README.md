```{=html}
<p align="center">
```
`<img src="https://img.shields.io/badge/Platform-Windows-0078D4?style=for-the-badge&logo=windows&logoColor=white" alt="Windows">`{=html}
`<img src="https://img.shields.io/badge/Python-3.10%2B-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python">`{=html}
`<img src="https://img.shields.io/badge/Status-Active-2EA44F?style=for-the-badge" alt="Status">`{=html}
```{=html}
</p>
```
```{=html}
<h1 align="center">
```
🔔 Bale Notifier
```{=html}
</h1>
```
```{=html}
<p align="center">
```
`<strong>`{=html}Smart desktop notifications for Bale
Messenger.`</strong>`{=html}`<br>`{=html} Get notified about incoming
messages directly on your Windows desktop.
```{=html}
</p>
```
```{=html}
<p align="center">
```
`<em>`{=html}Built with Python · PyQt6 · Bale SDK · Windows
Notifications`</em>`{=html}
```{=html}
</p>
```

------------------------------------------------------------------------

## ✨ Overview

**Bale Notifier** is a lightweight Windows desktop application that
connects to your Bale account and displays incoming messages as native
Windows notifications.

It provides sender information, message previews, and profile pictures
where available. After the first sign-in, your session is securely
stored using Windows Data Protection API (DPAPI), so you won't need to
enter your phone number and verification code every time you launch the
app.

## 🚀 Features

  -----------------------------------------------------------------------
  Feature                             Description
  ----------------------------------- -----------------------------------
  🔐 **Persistent login**             Sign in with your phone number and
                                      verification code. Your session is
                                      securely saved for future launches.

  🖼️ **Profile pictures**             Fetches and displays the sender's
                                      profile picture in notifications
                                      when available.

  💬 **Message type detection**       Recognizes text, images, videos,
                                      voice messages, stickers, contacts,
                                      files, and shared locations.

  🚫 **Outgoing-message filter**      Ignores messages sent from your own
                                      account.

  🪟 **Bale window detection**        Suppresses notifications while a
                                      Bale-related window is in the
                                      foreground.

  🔗 **Open conversation**            Clicking a notification attempts to
                                      open the sender's conversation in
                                      Bale Web.

  ⚡ **Run at startup**               Adds a shortcut to the current
                                      Windows user's Startup folder.

  🕶️ **No console window**            Runs without displaying a terminal
                                      window in normal use.
  -----------------------------------------------------------------------

## 🧰 Built With

-   **Python** --- core application logic
-   **PyQt6** --- login interface
-   **Bale SDK** --- communication with Bale and message event handling
-   **winotify** --- native Windows toast notifications
-   **pywin32** --- Windows integration, shortcuts, window detection,
    and DPAPI encryption
-   **asyncio** --- asynchronous event handling

## 💻 Requirements

-   Windows 10 or Windows 11
-   Python 3.10 or newer
-   An active internet connection
-   A Bale account

## 📦 Installation

### 1. Get the project

Clone the repository or download the source code, then open a terminal
in the project directory.

### 2. Install dependencies

``` bash
python -m pip install PyQt6 bale-sdk winotify pywin32
```

> Make sure the installed Bale SDK version is compatible with the API
> used by this project.

### 3. Run the application

``` bash
python main.py
```

On the first launch:

1.  Enter your phone number, including the country code (for example,
    `98912xxxxxxx`).
2.  Enter the verification code sent by Bale.
3.  The application will connect to your account.
4.  Your session will be saved for subsequent launches.

## 🔒 Session Security

The saved session is stored at:

``` text
%APPDATA%\BaleNotifier\session.dat
```

Before being written to disk, the session token is encrypted using
**Windows DPAPI** through `CryptProtectData`. On startup, it is
decrypted with `CryptUnprotectData`.

DPAPI protects the saved data within the Windows user context. The
session file is therefore not intended to be copied between different
Windows user accounts or computers.

**Security note:** Treat the session file as sensitive. Do not share it.
Deleting `session.dat` will make the application request a new login the
next time it starts.

## 🪟 Start with Windows

After a successful startup, the application creates this shortcut:

``` text
Bale Notifier.lnk
```

Inside the current user's Startup folder:

``` text
%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup
```

When running as a packaged executable, the shortcut points to the EXE.
When running from Python, the application attempts to use `pythonw.exe`
to avoid opening a console window.

## 🏗️ Build an EXE (Optional)

You can package the application with
[PyInstaller](https://pyinstaller.org/).

Install it:

``` bash
python -m pip install pyinstaller
```

Build the executable:

``` bash
pyinstaller --onefile --windowed --name "Bale Notifier" main.py
```

The output will be placed in the `dist` directory:

``` text
dist/Bale Notifier.exe
```

> This is a basic build command. Depending on your Python environment
> and installed package versions, additional PyInstaller configuration
> may be required.

## ⚙️ How It Works

1.  The application looks for a previously saved session.
2.  If a session exists, it attempts to validate it.
3.  If no valid session is available, the login dialog is displayed.
4.  Once connected, the Bale client listens for new-message events.
5.  Messages sent by the current account are ignored.
6.  The application checks whether a Bale-related window is currently in
    the foreground.
7.  Sender details and the profile picture are retrieved when possible.
8.  A Windows notification is displayed.

## 📝 Notes & Limitations

-   Bale window detection relies on the foreground window title. It may
    not detect every Bale client or browser configuration.
-   Notifications are received while the application is running and
    connected.
-   Profile pictures depend on their availability and successful
    retrieval.
-   Opening a conversation requires Bale Web and a compatible browser to
    be available.
-   Non-text messages are represented by short descriptions in
    notifications; the application does not play or display the full
    media content inside the notification.

## 🛠️ Troubleshooting

  -----------------------------------------------------------------------
  Issue                               What to check
  ----------------------------------- -----------------------------------
  Saved session is rejected           Check your internet connection and
                                      sign in again if necessary.

  No notifications appear             Make sure the application is
                                      running and Windows notifications
                                      are enabled.

  Profile picture is missing          Check your internet connection and
                                      whether the sender has an available
                                      profile picture.

  App does not launch with Windows    Check that the shortcut exists in
                                      the Startup folder.

  Cannot connect to Bale              Check your internet connection and
                                      session validity.
  -----------------------------------------------------------------------

## 📁 Project Structure

``` text
Bale-Notifier/
│
├── main.py       # Main application
├── README.md     # Project documentation
└── dist/         # Packaged executable (if built)
```

## 📄 License

No license is currently specified in the source code. If you plan to
publish this project, choose an appropriate license and include a
`LICENSE` file in the repository.

------------------------------------------------------------------------

```{=html}
<p align="center">
```
Made with ❤️ and Python
```{=html}
</p>
```
