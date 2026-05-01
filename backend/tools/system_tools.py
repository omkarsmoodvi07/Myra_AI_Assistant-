import os
import subprocess
import psutil
import shutil
from datetime import datetime, timedelta
from tools.safety import safety_check

# ── 🔒 SECURITY PROTOCOL ──
MASTER_PASSWORD = "jarvis_admin"

# ════════════════════════════════════════════════════════
# ── THE ARTIFACT GENERATION SUITE ──
# ════════════════════════════════════════════════════════

def create_powerpoint(filename, title, slide_data_string):
    """Creates a PPTX. format: Slide1Title|Bullet1|Bullet2||Slide2Title|Bullet1|Bullet2"""
    try:
        from pptx import Presentation
        prs = Presentation()
        title_slide_layout = prs.slide_layouts[0]
        slide = prs.slides.add_slide(title_slide_layout)
        slide.shapes.title.text = title
        slide.placeholders[1].text = "Generated autonomously by Myra AI"

        slides_raw = slide_data_string.split("||")
        for slide_raw in slides_raw:
            parts = slide_raw.split("|")
            if len(parts) > 0:
                bullet_slide_layout = prs.slide_layouts[1]
                slide = prs.slides.add_slide(bullet_slide_layout)
                slide.shapes.title.text = parts[0]
                tf = slide.shapes.placeholders[1].text_frame
                for i, bullet in enumerate(parts[1:]):
                    if i == 0: tf.text = bullet
                    else:
                        p = tf.add_paragraph()
                        p.text = bullet
                        p.level = 0
        if not filename.endswith(".pptx"): filename += ".pptx"
        prs.save(filename)
        return f"✅ Success: PowerPoint saved at '{filename}'."
    except Exception as e: return f"❌ Failed to create PowerPoint: {e}"

def create_word_doc(filename, content):
    """Creates an MS Word document."""
    try:
        import docx
        if not filename.endswith(".docx"): filename += ".docx"
        doc = docx.Document()
        doc.add_paragraph(content)
        doc.save(filename)
        return f"✅ Success: Word Document saved at '{filename}'."
    except Exception as e: return f"❌ Failed to create Word Doc: {e}"

def create_pdf(filename, content):
    """Creates a PDF file."""
    try:
        from fpdf import FPDF
        if not filename.endswith(".pdf"): filename += ".pdf"
        pdf = FPDF()
        pdf.add_page()
        pdf.set_font("Arial", size=12)
        # Handle unicode characters gracefully
        for line in content.split('\n'):
            clean_line = line.encode('latin-1', 'replace').decode('latin-1')
            pdf.multi_cell(0, 10, txt=clean_line)
        pdf.output(filename)
        return f"✅ Success: PDF Document saved at '{filename}'."
    except Exception as e: return f"❌ Failed to create PDF: {e}"

def create_excel(filename, csv_data):
    """Creates an Excel sheet. csv_data format: Header1,Header2\nVal1,Val2"""
    try:
        import pandas as pd
        from io import StringIO
        if not filename.endswith(".xlsx"): filename += ".xlsx"
        df = pd.read_csv(StringIO(csv_data))
        df.to_excel(filename, index=False)
        return f"✅ Success: Excel Spreadsheet saved at '{filename}'."
    except Exception as e: return f"❌ Failed to create Excel file: {e}"

def create_chart(filename, chart_type, data_string, title):
    """Creates a chart image. data_string format: Item1,10|Item2,20"""
    try:
        import matplotlib
        matplotlib.use('Agg') # Prevents GUI thread crash
        import matplotlib.pyplot as plt
        
        if not filename.endswith(".png"): filename += ".png"
        
        items = data_string.split('|')
        labels = [i.split(',')[0] for i in items]
        values = [float(i.split(',')[1]) for i in items]

        plt.figure(figsize=(8, 6))
        chart_type = chart_type.lower()
        if chart_type == 'pie':
            plt.pie(values, labels=labels, autopct='%1.1f%%')
        elif chart_type == 'line':
            plt.plot(labels, values, marker='o')
        else: # Default to bar
            plt.bar(labels, values, color='#7B68EE')

        plt.title(title)
        plt.tight_layout()
        plt.savefig(filename)
        plt.close()
        return f"✅ Success: Chart saved as image at '{filename}'."
    except Exception as e: return f"❌ Failed to create Chart: {e}"


# ════════════════════════════════════════════════════════
# ── SYSTEM MANAGEMENT TOOLS ──
# ════════════════════════════════════════════════════════

def os_janitor(action, target_folder, password):
    if password != MASTER_PASSWORD: return "❌ SECURITY ALERT: Incorrect password."
    if not os.path.exists(target_folder): return f"❌ Error: Folder '{target_folder}' does not exist."
    try:
        if action == "organize":
            extensions = {
                "Images": [".jpg", ".jpeg", ".png", ".gif", ".webp"],
                "Documents": [".pdf", ".docx", ".txt", ".xlsx", ".pptx"],
                "Installers_and_Zips": [".exe", ".msi", ".zip", ".tar.gz", ".rar"]
            }
            moved_files = 0
            for filename in os.listdir(target_folder):
                file_path = os.path.join(target_folder, filename)
                if os.path.isfile(file_path):
                    ext = os.path.splitext(filename)[1].lower()
                    for category, exts in extensions.items():
                        if ext in exts:
                            cat_dir = os.path.join(target_folder, category)
                            os.makedirs(cat_dir, exist_ok=True) 
                            shutil.move(file_path, os.path.join(cat_dir, filename))
                            moved_files += 1
                            break
            return f"✅ Cleaned up '{target_folder}'. Organized {moved_files} files."

        elif action == "delete_old":
            deleted_files = 0
            thirty_days_ago = datetime.now() - timedelta(days=30)
            for filename in os.listdir(target_folder):
                file_path = os.path.join(target_folder, filename)
                if os.path.isfile(file_path):
                    file_time = datetime.fromtimestamp(os.path.getmtime(file_path))
                    if file_time < thirty_days_ago:
                        os.remove(file_path)
                        deleted_files += 1
            return f"✅ Deep clean on '{target_folder}'. Permanently deleted {deleted_files} files."
        else: return f"❌ Error: Unknown action."
    except Exception as e: return f"❌ Error: {e}"

def run_command(command):
    if not safety_check(str(command)): return "Cancelled."
    try:
        result = subprocess.run(str(command), shell=True, capture_output=True, text=True, timeout=30)
        return result.stdout or result.stderr or "Command executed."
    except subprocess.TimeoutExpired: return "Command timed out."
    except Exception as e: return f"Error: {e}"

def open_app(app_name):
    import pyautogui
    import time
    app = str(app_name).strip()
    pyautogui.hotkey("win")
    time.sleep(1)
    pyautogui.write(app, interval=0.05)
    time.sleep(2)
    pyautogui.press("enter")
    time.sleep(3)
    return f"Opened: {app}"

def close_app(app_name):
    if not safety_check(f"close {app_name}"): return "Cancelled."
    result = subprocess.run(f"taskkill /IM {app_name}.exe /F", shell=True, capture_output=True, text=True)
    return result.stdout or result.stderr or f"Closed: {app_name}"

def get_system_info():
    cpu   = psutil.cpu_percent(interval=1)
    ram   = psutil.virtual_memory()
    disk  = psutil.disk_usage("/")
    bat   = psutil.sensors_battery()
    bat_s = (f"{bat.percent}% {'(Charging)' if bat.power_plugged else '(Not charging)'}" if bat else "N/A")
    return (f"CPU: {cpu}%\nRAM: {ram.percent}% ({ram.used//(1024**2)}MB / {ram.total//(1024**2)}MB)\n"
            f"Disk: {disk.percent}% used | Free: {disk.free//(1024**3)}GB\nBattery: {bat_s}")

def get_battery():
    bat = psutil.sensors_battery()
    if bat:
        status = "Charging" if bat.power_plugged else "Not charging"
        return f"Battery: {bat.percent}% ({status})"
    return "No battery detected."

def get_cpu_ram():
    cpu = psutil.cpu_percent(interval=1)
    ram = psutil.virtual_memory()
    return f"CPU: {cpu}% | RAM: {ram.percent}% used"

def get_disk_info():
    disk = psutil.disk_usage("/")
    return f"Disk: {disk.percent}% used | Free: {disk.free//(1024**3)}GB / Total: {disk.total//(1024**3)}GB"

def list_processes():
    procs = [(p.pid, p.name()) for p in psutil.process_iter()]
    return "\n".join([f"PID {pid}: {name}" for pid, name in procs[:30]])

def kill_process(name_or_pid):
    if not safety_check(f"kill process '{name_or_pid}'"): return "Cancelled."
    try:
        pid = int(name_or_pid)
        psutil.Process(pid).terminate()
        return f"Process {pid} terminated."
    except ValueError:
        result = subprocess.run(f"taskkill /IM {name_or_pid} /F", shell=True, capture_output=True, text=True)
        return result.stdout or result.stderr

def shutdown_pc():
    if not safety_check("SHUTDOWN the PC"): return "Cancelled."
    os.system("shutdown /s /t 5")
    return "Shutting down in 5 seconds..."

def restart_pc():
    if not safety_check("RESTART the PC"): return "Cancelled."
    os.system("shutdown /r /t 5")
    return "Restarting in 5 seconds..."

def sleep_pc():
    if not safety_check("put PC to SLEEP"): return "Cancelled."
    os.system("rundll32.exe powrprof.dll,SetSuspendState 0,1,0")
    return "Going to sleep..."

def lock_pc():
    os.system("rundll32.exe user32.dll,LockWorkStation")
    return "PC locked."

def get_ip():
    result = subprocess.run("ipconfig", shell=True, capture_output=True, text=True)
    return result.stdout[:600]

def get_time():
    return datetime.now().strftime("Date: %Y-%m-%d | Time: %H:%M:%S")

def set_volume(level):
    try:
        from ctypes import cast, POINTER
        from comtypes import CLSCTX_ALL
        from pycaw.pycaw import AudioUtilities, IAudioEndpointVolume
        devices   = AudioUtilities.GetSpeakers()
        interface = devices.Activate(IAudioEndpointVolume._iid_, CLSCTX_ALL, None)
        volume = cast(interface, POINTER(IAudioEndpointVolume))
        volume.SetMasterVolumeLevelScalar(int(level) / 100, None)
        return f"Volume set to {level}%"
    except Exception as e: return f"Volume error: {e}"

def list_installed_apps():
    result = subprocess.run("powershell Get-StartApps | Select-Object Name | Format-List", shell=True, capture_output=True, text=True)
    return result.stdout[:1000] or "Could not list apps."

def get_running_apps():
    result = subprocess.run('powershell "Get-Process | Where-Object {$_.MainWindowTitle} | Select-Object Name, MainWindowTitle | Format-List"', shell=True, capture_output=True, text=True)
    return result.stdout[:1000] or "No apps running."