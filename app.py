import logging
import sys
from flask import Flask, render_template, request, jsonify, send_from_directory

# Set up logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

app = Flask(__name__)

@app.after_request
def add_cors_headers(response):
    response.headers.add('Access-Control-Allow-Origin', '*')
    response.headers.add('Access-Control-Allow-Headers', 'Content-Type,Authorization')
    response.headers.add('Access-Control-Allow-Methods', 'GET,PUT,POST,DELETE,OPTIONS')
    return response

# Native Windows API media key and brightness simulator using ctypes & WMI (highly reliable on Windows)
if sys.platform == 'win32':
    import ctypes
    import subprocess
    
    KEYEVENTF_KEYUP = 0x0002
    
    # Virtual Key Codes for media controls
    VK_MAP = {
        'playpause': 0xB3,
        'nexttrack': 0xB0,
        'prevtrack': 0xB1,
        'volumeup': 0xAF,
        'volumedown': 0xAE
    }
    
    def change_brightness(delta):
        """Changes system screen brightness by a delta (+/-) on Windows using CIM/WMI."""
        ps_cmd = (
            f"$b = (Get-CimInstance -Namespace root/WMI -ClassName WmiMonitorBrightness).CurrentBrightness; "
            f"if (!$b) {{ $b = (Get-WmiObject -Namespace root/WMI -Class WmiMonitorBrightness).CurrentBrightness }}; "
            f"$b = [math]::Max(0, [math]::Min(100, $b + ({delta}))); "
            f"(Get-CimInstance -Namespace root/WMI -ClassName WmiMonitorBrightnessMethods).WmiSetBrightness(1, $b)"
        )
        try:
            subprocess.run(["powershell", "-Command", ps_cmd], capture_output=True, text=True)
            logger.info(f"Adjusted Windows monitor brightness by delta: {delta}")
        except Exception as e:
            logger.error(f"Failed to adjust screen brightness: {e}")
            
    def simulate_media_key(action):
        if action in ['playpause', 'nexttrack', 'prevtrack', 'volumeup', 'volumedown']:
            vk = VK_MAP.get(action)
            if vk is not None:
                # Map virtual key to hardware scan code for higher robustness
                scan_code = ctypes.windll.user32.MapVirtualKeyW(vk, 0)
                # Key Down event
                ctypes.windll.user32.keybd_event(vk, scan_code, 0, 0)
                # Key Up event
                ctypes.windll.user32.keybd_event(vk, scan_code, KEYEVENTF_KEYUP, 0)
                logger.info(f"Triggered Windows virtual keycode for action '{action}' via ctypes with scan code {scan_code}.")
        elif action == 'brightnessup':
            change_brightness(10)
        elif action == 'brightnessdown':
            change_brightness(-10)
        else:
            raise ValueError(f"Unknown action: {action}")
else:
    # Fallback to PyAutoGUI on non-Windows platforms
    import pyautogui
    pyautogui.FAILSAFE = False
    
    def simulate_media_key(action):
        if action in ['playpause', 'nexttrack', 'prevtrack', 'volumeup', 'volumedown']:
            pyautogui.press(action)
            logger.info(f"Triggered keypress for action '{action}' via pyautogui.")
        elif action == 'brightnessup':
            logger.warning("Brightness controls not implemented on non-Windows platforms.")
        elif action == 'brightnessdown':
            logger.warning("Brightness controls not implemented on non-Windows platforms.")
        else:
            raise ValueError(f"Unknown action: {action}")

@app.route('/')
def index():
    """Serves the main controller page."""
    return render_template('index.html')

@app.route('/command', methods=['POST', 'OPTIONS'])
def command():
    """
    Accepts actions: 'playpause', 'nexttrack', 'prevtrack', 'volumeup', 'volumedown', 'brightnessup', 'brightnessdown'.
    Simulates media/system actions accordingly.
    """
    if request.method == 'OPTIONS':
        return '', 200
        
    action = None
    
    # Try parsing action from JSON first, then form data
    if request.is_json:
        data = request.get_json()
        action = data.get('action') if data else None
    else:
        action = request.form.get('action')
        
    if not action:
        logger.warning("Received a command request with no action parameter.")
        return jsonify({'status': 'error', 'message': 'No action provided'}), 400
        
    valid_actions = ['playpause', 'nexttrack', 'prevtrack', 'volumeup', 'volumedown', 'brightnessup', 'brightnessdown']
    if action not in valid_actions:
        logger.warning(f"Received invalid action: {action}")
        return jsonify({'status': 'error', 'message': f'Invalid action. Must be one of {valid_actions}'}), 400
        
    try:
        simulate_media_key(action)
        return jsonify({'status': 'success', 'message': f'Simulated {action}'})
    except Exception as e:
        logger.error(f"Failed to perform action '{action}': {str(e)}")
        return jsonify({'status': 'error', 'message': f'System error: {str(e)}'}), 500

if __name__ == '__main__':
    logger.info("Starting Remote Media Player backend server on port 5000...")
    # Bind to 0.0.0.0 to allow connection from external devices like smartphones
    app.run(host='0.0.0.0', port=5000, debug=True)
