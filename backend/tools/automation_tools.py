import os
import time
import subprocess
import pyautogui
import pytesseract
import cv2
import numpy as np

# ── CONFIG ──────────────────────────────────────────
pytesseract.pytesseract.tesseract_cmd = r"C:\Program Files\Tesseract-OCR\tesseract.exe"
pyautogui.FAILSAFE = True
pyautogui.PAUSE = 0.3

# ── CONTEXT ──────────────────────────────────────────
_context = {
    "current_app": None,
    "last_action": None,
    "retry_count": 0,
}

def get_context():
    return str(_context)

def set_context(key, value):
    _context[key] = value
    return f"Context updated: {key} = {value}"

# ════════════════════════════════════════════════════
#  SCREEN VISION
# ════════════════════════════════════════════════════

def read_screen():
    img = np.array(pyautogui.screenshot())
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    text = pytesseract.image_to_string(gray)
    return text.strip()[:2000]

def find_text_on_screen(target):
    img = np.array(pyautogui.screenshot())
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    data = pytesseract.image_to_data(
        gray, output_type=pytesseract.Output.DICT
    )
    for i in range(len(data["text"])):
        word = str(data["text"][i]).strip()
        if not word:
            continue
        if target.lower() in word.lower():
            x = data["left"][i] + data["width"][i] // 2
            y = data["top"][i] + data["height"][i] // 2
            return (x, y)
    return None

def find_all_text_positions(target):
    img = np.array(pyautogui.screenshot())
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    data = pytesseract.image_to_data(
        gray, output_type=pytesseract.Output.DICT
    )
    positions = []
    for i in range(len(data["text"])):
        word = str(data["text"][i]).strip()
        if not word:
            continue
        if target.lower() in word.lower():
            x = data["left"][i] + data["width"][i] // 2
            y = data["top"][i] + data["height"][i] // 2
            positions.append((x, y))
    return positions

def click_text(text):
    pos = find_text_on_screen(text)
    if pos:
        pyautogui.click(pos)
        time.sleep(0.5)
        return f"Clicked: '{text}' at {pos}"
    return f"Text '{text}' not found on screen"

def wait_for_text(text, timeout=15):
    start = time.time()
    while time.time() - start < timeout:
        if find_text_on_screen(text):
            return f"Found: '{text}'"
        time.sleep(1)
    return f"Timeout: '{text}' not found after {timeout}s"

def is_text_on_screen(text):
    pos = find_text_on_screen(text)
    return f"{'YES' if pos else 'NO'} — '{text}' {'visible' if pos else 'not visible'}"

def click_image(image_path):
    try:
        loc = pyautogui.locateCenterOnScreen(image_path, confidence=0.8)
        if loc:
            pyautogui.click(loc)
            return f"Clicked image: {image_path}"
        return f"Image not found: {image_path}"
    except Exception as e:
        return f"Error: {e}"

def get_screen_size():
    w, h = pyautogui.size()
    return f"Screen: {w}x{h}"

# ════════════════════════════════════════════════════
#  BASIC CONTROL
# ════════════════════════════════════════════════════

def type_text(text):
    pyautogui.write(str(text), interval=0.04)
    return f"Typed: {text}"

def type_text_clipboard(text):
    subprocess.run(
        ["powershell", "-command",
         f"Set-Clipboard -Value '{text}'"],
        capture_output=True
    )
    pyautogui.hotkey("ctrl", "v")
    return f"Typed via clipboard: {text}"

def press_key(key):
    keys = str(key).lower().split("+")
    if len(keys) > 1:
        pyautogui.hotkey(*keys)
    else:
        pyautogui.press(keys[0])
    return f"Pressed: {key}"

def click(x, y):
    pyautogui.click(int(x), int(y))
    return f"Clicked ({x},{y})"

def right_click(x, y):
    pyautogui.rightClick(int(x), int(y))
    return f"Right clicked ({x},{y})"

def double_click(x, y):
    pyautogui.doubleClick(int(x), int(y))
    return f"Double clicked ({x},{y})"

def move_mouse(x, y):
    pyautogui.moveTo(int(x), int(y), duration=0.3)
    return f"Moved to ({x},{y})"

def get_mouse_position():
    return str(pyautogui.position())

def scroll_down(amount=500):
    pyautogui.scroll(-int(amount))
    return f"Scrolled down {amount}"

def scroll_up(amount=500):
    pyautogui.scroll(int(amount))
    return f"Scrolled up {amount}"

def wait(seconds):
    time.sleep(float(seconds))
    return f"Waited {seconds}s"

def switch_window():
    pyautogui.hotkey("alt", "tab")
    time.sleep(0.5)
    return "Switched window"

def minimize_all():
    pyautogui.hotkey("win", "d")
    return "Minimized all"

def take_screenshot(filename=None):
    if not filename:
        filename = f"screenshot_{int(time.time())}.png"
    pyautogui.screenshot(filename)
    return f"Screenshot saved: {filename}"

# ════════════════════════════════════════════════════
#  SMART APP LAUNCHER
# ════════════════════════════════════════════════════

def smart_open(app_name):
    app = str(app_name).strip()
    _context["current_app"] = app.lower()
    pyautogui.hotkey("win")
    time.sleep(1)
    pyautogui.write(app, interval=0.05)
    time.sleep(2)
    pyautogui.press("enter")
    time.sleep(3)
    return f"Opened: {app}"

def close_app(app_name):
    result = subprocess.run(
        f"taskkill /IM {app_name}.exe /F",
        shell=True, capture_output=True, text=True
    )
    _context["current_app"] = None
    return result.stdout or result.stderr or f"Closed: {app_name}"

def run_command_dynamic(command):
    result = subprocess.run(
        command, shell=True,
        capture_output=True, text=True, timeout=30
    )
    return result.stdout or result.stderr or "Done."

# ════════════════════════════════════════════════════
#  WHATSAPP
# ════════════════════════════════════════════════════

def _open_whatsapp():
    pyautogui.hotkey("win")
    time.sleep(1)
    pyautogui.write("WhatsApp", interval=0.06)
    time.sleep(2)
    pyautogui.press("enter")
    time.sleep(6)
    _context["current_app"] = "whatsapp"

def _focus_message_box():
    pos = find_text_on_screen("Type a message")
    if pos:
        pyautogui.click(pos)
        time.sleep(0.4)
        return
    sw, sh = pyautogui.size()
    pyautogui.click(int(sw * 0.65), int(sh * 0.93))
    time.sleep(0.4)

def send_whatsapp_message(contact, message):
    if _context["current_app"] != "whatsapp":
        _open_whatsapp()
    else:
        screen = read_screen()
        if "whatsapp" not in screen.lower() and "chats" not in screen.lower():
            _open_whatsapp()

    time.sleep(1)
    pyautogui.hotkey("ctrl", "f")
    time.sleep(1.5)
    pyautogui.hotkey("ctrl", "a")
    pyautogui.press("delete")
    time.sleep(0.3)
    pyautogui.write(str(contact), interval=0.08)
    time.sleep(3)
    pyautogui.press("down")
    time.sleep(0.6)
    pyautogui.press("enter")
    time.sleep(2)
    _focus_message_box()
    time.sleep(0.5)
    pyautogui.write(str(message), interval=0.05)
    time.sleep(0.3)
    pyautogui.press("enter")
    time.sleep(0.5)
    return f"✅ WhatsApp message sent to {contact}: {message}"

def send_whatsapp_file(contact, file_path):
    if _context["current_app"] != "whatsapp":
        _open_whatsapp()
    pyautogui.hotkey("ctrl", "f")
    time.sleep(1.5)
    pyautogui.hotkey("ctrl", "a")
    pyautogui.press("delete")
    time.sleep(0.3)
    pyautogui.write(str(contact), interval=0.08)
    time.sleep(3)
    pyautogui.press("down")
    time.sleep(0.6)
    pyautogui.press("enter")
    time.sleep(2)
    attach_pos = find_text_on_screen("Attach")
    if attach_pos:
        pyautogui.click(attach_pos)
        time.sleep(1)
    doc_pos = find_text_on_screen("Document")
    if doc_pos:
        pyautogui.click(doc_pos)
        time.sleep(1)
    pyautogui.write(os.path.abspath(str(file_path)), interval=0.03)
    pyautogui.press("enter")
    time.sleep(2)
    send_pos = find_text_on_screen("Send")
    if send_pos:
        pyautogui.click(send_pos)
    else:
        pyautogui.press("enter")
    time.sleep(1)
    return f"✅ File sent to {contact}: {file_path}"

# ════════════════════════════════════════════════════
#  NOTEPAD / TEXT EDITOR
# ════════════════════════════════════════════════════

def open_app_type_save(app_name, text, filename):
    """
    MODIFIED: Uses clipboard to paste text reliably.
    """
    smart_open(app_name)
    time.sleep(2)
    
    # MODIFIED: Use clipboard instead of slow keyboard simulation
    type_text_clipboard(str(text))
    
    time.sleep(0.5)
    pyautogui.hotkey("ctrl", "s")
    time.sleep(1.5)
    pyautogui.hotkey("ctrl", "a")
    pyautogui.write(str(filename), interval=0.05)
    pyautogui.press("enter")
    time.sleep(0.5)
    return f"✅ Opened {app_name}, pasted content, and saved as {filename}"

def type_in_active_window(text):
    time.sleep(0.3)
    pyautogui.write(str(text), interval=0.04)
    return f"Typed in active window: {text}"

# ════════════════════════════════════════════════════
#  EMAIL
# ════════════════════════════════════════════════════

def send_email(sender_email, app_password, to_address, subject, body):
    import smtplib
    from email.mime.text import MIMEText
    from email.mime.multipart import MIMEMultipart
    try:
        msg = MIMEMultipart()
        msg["From"]    = sender_email
        msg["To"]      = to_address
        msg["Subject"] = subject
        msg.attach(MIMEText(str(body), "plain"))
        server = smtplib.SMTP("smtp.gmail.com", 587)
        server.starttls()
        server.login(sender_email, app_password)
        server.sendmail(sender_email, to_address, msg.as_string())
        server.quit()
        return f"✅ Email sent to {to_address}"
    except Exception as e:
        return f"❌ Email error: {e}"

def send_email_with_file(sender_email, app_password,
                         to_address, subject, body, file_path):
    import smtplib
    from email.mime.text import MIMEText
    from email.mime.multipart import MIMEMultipart
    from email.mime.base import MIMEBase
    from email import encoders
    try:
        msg = MIMEMultipart()
        msg["From"]    = sender_email
        msg["To"]      = to_address
        msg["Subject"] = subject
        msg.attach(MIMEText(str(body), "plain"))
        with open(file_path, "rb") as f:
            part = MIMEBase("application", "octet-stream")
            part.set_payload(f.read())
        encoders.encode_base64(part)
        part.add_header(
            "Content-Disposition",
            f"attachment; filename={os.path.basename(str(file_path))}"
        )
        msg.attach(part)
        server = smtplib.SMTP("smtp.gmail.com", 587)
        server.starttls()
        server.login(sender_email, app_password)
        server.sendmail(sender_email, to_address, msg.as_string())
        server.quit()
        return f"✅ Email with file sent to {to_address}"
    except Exception as e:
        return f"❌ Email error: {e}"

# ════════════════════════════════════════════════════
#  RETRY ENGINE
# ════════════════════════════════════════════════════

def retry_last_action():
    _context["retry_count"] += 1
    last = _context.get("last_action", "")
    if not last:
        return "No previous action to retry."
    return f"Retrying: {last} (attempt {_context['retry_count']})"