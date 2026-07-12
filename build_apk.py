import os
import sys
import time
import shutil
import socket
import subprocess

def get_local_ip():
    """Dynamically resolves the PC's current local network IP address."""
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(('10.255.255.255', 1))
        ip = s.getsockname()[0]
    except Exception:
        ip = '127.0.0.1'
    finally:
        s.close()
    return ip

def safe_cleanup(path):
    """Deletes all files and directories inside a folder without crashing on locked files."""
    if not os.path.exists(path):
        return
    print(f"Performing safe cleanup on {path}...")
    for root, dirs, files in os.walk(path, topdown=False):
        for name in files:
            file_path = os.path.join(root, name)
            try:
                os.remove(file_path)
            except Exception:
                pass
        for name in dirs:
            dir_path = os.path.join(root, name)
            try:
                os.rmdir(dir_path)
            except Exception:
                pass

def build_apk():
    # Force Gradle to use JDK 22 to satisfy Android compile target 21
    os.environ['JAVA_HOME'] = r'C:\Program Files\Java\jdk-22'
    print(f"Forced JAVA_HOME to: {os.environ['JAVA_HOME']}")

    local_ip = get_local_ip()
    print(f"Detected host IP: {local_ip}")
    
    build_dir = 'app_build'
    # Use safe cleanup instead of shutil.rmtree to prevent permission blockages
    safe_cleanup(build_dir)
    
    # Re-verify build directories
    if not os.path.exists(build_dir):
        os.makedirs(build_dir)
    www_dir = os.path.join(build_dir, 'www')
    if not os.path.exists(www_dir):
        os.makedirs(www_dir)
    
    # 1. Read index.html and update relative fetch to absolute IP address of host PC
    src_html = 'templates/index.html'
    dest_html = os.path.join(build_dir, 'www', 'index.html')
    
    if not os.path.exists(src_html):
        print(f"Error: {src_html} template not found. Ensure you are running in project root.")
        sys.exit(1)
        
    print("Preparing HTML and updating server fetch addresses...")
    with open(src_html, 'r', encoding='utf-8') as f:
        content = f.read()
        
    # Replace relative fetch with absolute server address
    old_fetch = "fetch('/command'"
    new_fetch = f"fetch('http://{local_ip}:5000/command'"
    content = content.replace(old_fetch, new_fetch)
    
    with open(dest_html, 'w', encoding='utf-8') as f:
        f.write(content)
        
    # Copy icons for capacitor build
    icons_src = 'static/icons'
    icons_dest = os.path.join(build_dir, 'www', 'static', 'icons')
    if os.path.exists(icons_src):
        if os.path.exists(icons_dest):
            try:
                shutil.rmtree(icons_dest)
            except Exception:
                pass
        try:
            shutil.copytree(icons_src, icons_dest)
        except Exception:
            pass

    # 2. Run NPM setup and install Capacitor dependencies
    print("Installing Capacitor packages (this may take a minute)...")
    subprocess.run("npm init -y", shell=True, cwd=build_dir, check=True)
    subprocess.run("npm install @capacitor/core @capacitor/cli @capacitor/android", shell=True, cwd=build_dir, check=True)
    
    # 3. Create Capacitor project config
    print("Initializing Capacitor project structure...")
    subprocess.run('npx cap init "Remote Media" "com.remotemedia.app" --web-dir=www', shell=True, cwd=build_dir, check=True)
    
    # Write custom configuration with androidScheme set to http to avoid Mixed Content (HTTPS -> HTTP) blocks
    config_path = os.path.join(build_dir, 'capacitor.config.json')
    import json
    with open(config_path, 'r', encoding='utf-8') as f:
        config = json.load(f)
    config['server'] = {
        'androidScheme': 'http'
    }
    with open(config_path, 'w', encoding='utf-8') as f:
        json.dump(config, f, indent=2)
    
    # 4. Handle Android Platform wrapper
    android_proj_dir = os.path.join(build_dir, 'android')
    gradlew_path = os.path.join(android_proj_dir, 'gradlew.bat')
    
    # If the folder exists but has been wiped of gradlew binaries, move it out of the way
    if os.path.exists(android_proj_dir) and not os.path.exists(gradlew_path):
        print("Android platform exists but is missing build wrappers. Renaming folder...")
        try:
            old_dir = os.path.join(build_dir, f"android_old_{int(time.time())}")
            os.rename(android_proj_dir, old_dir)
        except Exception as e:
            print(f"Warning: Could not rename android folder: {e}")
            
    # Add Android Platform if it doesn't exist
    if not os.path.exists(android_proj_dir):
        print("Adding Android wrapper platform...")
        subprocess.run("npx cap add android", shell=True, cwd=build_dir, check=True)
    else:
        print("Android platform already exists and is intact. Skipping add.")
    
    # 5. Lock orientation to landscape and allow cleartext HTTP traffic in AndroidManifest.xml
    print("Modifying Android Manifest configuration...")
    manifest_path = os.path.join(build_dir, 'android', 'app', 'src', 'main', 'AndroidManifest.xml')
    if os.path.exists(manifest_path):
        with open(manifest_path, 'r', encoding='utf-8') as f:
            manifest = f.read()
            
        # Lock MainActivity to landscape orientation natively
        target_orient = 'android:name=".MainActivity"'
        replacement_orient = 'android:name=".MainActivity" android:screenOrientation="landscape"'
        if replacement_orient not in manifest:
            manifest = manifest.replace(target_orient, replacement_orient)
            
        # Allow HTTP cleartext network communication (fixes "offline" bug on HTTP backend)
        target_cleartext = '<application'
        replacement_cleartext = '<application android:usesCleartextTraffic="true"'
        if replacement_cleartext not in manifest:
            manifest = manifest.replace(target_cleartext, replacement_cleartext)
        
        with open(manifest_path, 'w', encoding='utf-8') as f:
            f.write(manifest)
            
    # 6. Override MainActivity.java to enforce hardware-level immersive fullscreen
    print("Configuring MainActivity Java class for immersive fullscreen...")
    java_path = os.path.join(build_dir, 'android', 'app', 'src', 'main', 'java', 'com', 'remotemedia', 'app', 'MainActivity.java')
    if os.path.exists(java_path):
        java_code = """package com.remotemedia.app;

import android.os.Bundle;
import android.view.View;
import com.getcapacitor.BridgeActivity;

public class MainActivity extends BridgeActivity {
    @Override
    public void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        
        // Hide status bar and enable immersive sticky mode
        int uiOptions = View.SYSTEM_UI_FLAG_LAYOUT_STABLE
                      | View.SYSTEM_UI_FLAG_LAYOUT_HIDE_NAVIGATION
                      | View.SYSTEM_UI_FLAG_LAYOUT_FULLSCREEN
                      | View.SYSTEM_UI_FLAG_HIDE_NAVIGATION
                      | View.SYSTEM_UI_FLAG_FULLSCREEN
                      | View.SYSTEM_UI_FLAG_IMMERSIVE_STICKY;
        getWindow().getDecorView().setSystemUiVisibility(uiOptions);
    }
}
"""
        with open(java_path, 'w', encoding='utf-8') as f:
            f.write(java_code)
            
    # 7. Configure local.properties so Gradle knows where to find Android SDK
    print("Configuring Android SDK path in local.properties...")
    local_properties_path = os.path.join(build_dir, 'android', 'local.properties')
    sdk_path = os.path.expandvars('%LocalAppData%\\Android\\Sdk').replace('\\', '\\\\')
    with open(local_properties_path, 'w') as f:
        f.write(f"sdk.dir={sdk_path}\n")
        
    # 8. Sync files to android wrapper
    print("Syncing assets...")
    subprocess.run("npx cap sync", shell=True, cwd=build_dir, check=True)
    
    # 9. Compile using gradlew
    print("Compiling APK using local Gradle Wrapper (gradlew)...")
    gradle_cwd = os.path.join(build_dir, 'android')
    subprocess.run(".\\gradlew.bat assembleDebug", shell=True, cwd=gradle_cwd, check=True)
    
    # 10. Extract completed APK to project root
    apk_src = os.path.join(build_dir, 'android', 'app', 'build', 'outputs', 'apk', 'debug', 'app-debug.apk')
    apk_dest = 'RemoteMediaController.apk'
    
    if os.path.exists(apk_src):
        shutil.copy(apk_src, apk_dest)
        print(f"\n==========================================")
        print(f"SUCCESS! APK generated successfully!")
        print(f"Target file: {os.path.abspath(apk_dest)}")
        print(f"==========================================")
    else:
        print("\nError: app-debug.apk compiled but could not be located.")

if __name__ == '__main__':
    build_apk()
