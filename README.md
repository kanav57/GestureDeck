# 📱 Remote Media Controller

A premium, high-contrast black-screen mobile web remote controller designed specifically for Windows PCs. It lets you control media playback, system volume, and screen brightness from any smartphone on the same Wi-Fi network without looking at your screen, utilizing large tactical controls and invisible touch gestures.

---

## ✨ Features

- **AMOLED-Friendly Layout**: Pure black (`#000000`) theme with high-contrast elements.
- **Massive Playback Buttons**: Expanded white tactile buttons (⏮, ⏯, ⏭) shifted downwards for comfortable one-handed thumb reach.
- **Invisible Touch Gestures**: No sliders or visual clutter. Control settings by swiping vertically anywhere on the screen:
  - **Right Half Swipe Up/Down**: Adjusts Windows system volume.
  - **Left Half Swipe Up/Down**: Adjusts Windows screen brightness.
- **Automatic Immersive Fullscreen**: Seamlessly hides browser headers and address bars on first tap.
- **Screen Sleep Prevention**: Uses the HTML5 Wake Lock API to keep the smartphone screen awake and active during usage.
- **Robust Keystroke Simulation**: Leverages native Windows ctypes API with dynamic hardware scan codes (`MapVirtualKeyW`) to guarantee key events are accepted by modern media players (Spotify, Chrome, Netflix, YouTube, VLC).

---

## 🛠️ Technical Stack

- **PC Server (Backend)**: Python 3, Flask
- **Controller Interface (Frontend)**: HTML5, CSS3, Javascript ES6 (Touch Swipe APIs)
- **App Compilation Wrapper**: Capacitor JS (Android platform), Gradle Wrapper
- **Windows system calls**: ctypes (user32 library), subprocess (WMI PowerShell bindings)

---

## 🚀 Quick Start (Web Browser Version)

### 1. Clone & Install
Clone this repository to your PC and install the server requirements:
```bash
git clone https://github.com/yourusername/remote-media-player.git
cd remote-media-player
pip install -r requirements.txt
```

### 2. Configure Windows Firewall (Crucial Step)
To allow external devices (like your phone) to connect to port `5000` on your PC, you must set your Wi-Fi connection profile to **Private**:
1. Click the **Wi-Fi / Network icon** in the bottom-right corner of the Windows taskbar.
2. Click **Properties** next to your active network name.
3. Under **Network Profile Type**, change the selection from **Public network** to **Private network**.

### 3. Run the Server
Start the Flask application:
```bash
python app.py
```
The console will print your PC's active local network IP address, for example:
`* Running on http://192.168.29.97:5000`

### 4. Connect from your Phone
Open the link printed in the console (e.g., `http://192.168.29.97:5000`) in your smartphone's browser (Safari, Chrome, etc.). 

*Tip: For a native app experience, you can select "Add to Home Screen" in your mobile browser to run it as a standalone, distraction-free app.*

---

## 🤖 Native Android App Compilation (APK)

If you prefer a dedicated native Android application over a browser tab, you can compile the project into an APK. 

The native wrapper features:
- **Natively Locked Landscape Orientation**: Configured natively at the system level. The app starts in landscape mode automatically without requiring your system auto-rotate setting to be on.
- **System-level Immersive Fullscreen**: Automatically hides the Android status bar and bottom softkeys at startup.

### How to Build the APK:

#### 1. Setup Build Tools on your PC:
- Install **Node.js & npm** (required to run Capacitor JS packages).
- Install **JDK 22** (and verify it is located in `C:\Program Files\Java\jdk-22` or update the path variable inside `build_apk.py`).
- Install **Android Studio** and the Android SDK.

#### 2. Run the Compile Script:
Run the build script in your terminal:
```bash
python build_apk.py
```
The script will automatically:
- Resolve your PC's current local IP.
- Configure the frontend fetch endpoints to point directly to your PC.
- Configure Capacitor to run over `http` origin (`androidScheme: "http"` in `capacitor.config.json`) to bypass Android's WebView Mixed Content checks.
- Set up Android permissions and build files.
- Compile and output the file **`RemoteMediaController.apk`** in your project root.

#### 3. Install on your Android Phone:
Copy the generated APK to your phone, install it, and launch. Make sure your PC server is running (`python app.py`) in the background.

---

## 🔍 Troubleshooting

### `TypeError: Failed to fetch` or "Offline" Toast
This means your smartphone cannot reach your PC's local port.
1. Double-check that both devices are connected to the **same Wi-Fi network**.
2. Temporarily **disable mobile data (cellular)** on your phone to prevent iOS/Android from routing local traffic through LTE/5G.
3. Re-verify that your Windows Wi-Fi profile is set to **Private** (Step 2 under Quick Start).
4. **For the App version**: Ensure the app was compiled using the correct PC IP. If your PC's IP address changes (e.g., router lease renewal), you must re-run `python build_apk.py` to compile an updated APK with the new IP address.

### Media Keys Not Triggering Play/Pause
If the console logs show successful clicks (`200 OK`) but nothing happens on the PC:
1. Ensure your PC's active window is not running as **Administrator** (Windows UAC blocks automated keystrokes from standard processes when an admin window has focus).
2. Ensure you have active media loaded in your target player (Spotify, YouTube tab, etc.).

---

## 📄 License
This project is open-source and available under the [MIT License](LICENSE).
