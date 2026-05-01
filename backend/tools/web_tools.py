import time
import random
import os
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager

_driver = None

def _get_driver():
    global _driver
    
    # ── MODIFIED: AUTO-HEALING HEALTH CHECK ──
    # If Myra thinks a browser is open, she pings it to see if it's actually alive.
    if _driver is not None:
        try:
            _driver.title # Ping the browser
        except:
            _driver = None # If it fails, the browser was closed. Reset it.

    # If no browser exists (or it was just reset), start a fresh one.
    if _driver is None:
        options = Options()
        options.add_argument("--start-maximized")
        
        # ── STEALTH BYPASS ──
        options.add_argument("--disable-blink-features=AutomationControlled")
        options.add_experimental_option("excludeSwitches", ["enable-automation"])
        options.add_experimental_option('useAutomationExtension', False)
        
        options.add_argument("user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36")
        
        options.add_experimental_option("detach", True)
        
        _driver = webdriver.Chrome(
            service=Service(ChromeDriverManager().install()),
            options=options
        )
        
        _driver.execute_cdp_cmd("Page.addScriptToEvaluateOnNewDocument", {
            "source": """
                Object.defineProperty(navigator, 'webdriver', {
                    get: () => undefined
                })
            """
        })
    return _driver

# ════════════════════════════════════════════════════
#  DYNAMIC SEARCH LOGIC
# ════════════════════════════════════════════════════

def search_on(site, query):
    """FULLY DYNAMIC SEARCH: Logic-based URL construction."""
    d = _get_driver()
    site = str(site).lower().strip()
    query = str(query).strip()
    formatted_query = query.replace(' ', '+')

    if site == "google":
        url = f"https://www.google.com/search?q={formatted_query}"
    elif site == "youtube":
        url = f"https://www.youtube.com/results?search_query={formatted_query}"
    else:
        url = f"https://{site}.com/search?q={formatted_query}" if "." not in site else f"https://{site}/search?q={formatted_query}"

    try:
        d.get(url)
    except:
        home_url = f"https://{site}.com" if "." not in site else f"https://{site}"
        d.get(home_url)
        time.sleep(2)
        try:
            search_box = d.find_element(By.XPATH, "//input[@type='text' or @type='search' or contains(@name, 'q')]")
            search_box.clear()
            search_box.send_keys(query + Keys.RETURN)
        except:
            return f"❌ Visited {site}, but could not dynamically find a search bar."

    time.sleep(random.uniform(2, 4))
    results = get_page_text()
    
    if "unusual traffic" in results.lower() or "captcha" in results.lower():
        return "⚠️ Site blocked the search with a CAPTCHA. Please solve it manually in the window."

    return f"Loaded results for '{query}' on {site}:\n\n{results}"

def search_google(query):
    return search_on("google", query)

def search_youtube(query):
    return search_on("youtube", query)

# ════════════════════════════════════════════════════
#  INTERACTION TOOLS
# ════════════════════════════════════════════════════

def open_website(url):
    """Dynamically opens a web URL or a local file path."""
    import os
    
    # ── PATH AWARENESS ──
    if os.path.exists(str(url)):
        abs_path = os.path.abspath(str(url)).replace("\\", "/")
        url = "file:///" + abs_path
    elif not str(url).startswith("http") and not str(url).startswith("file"):
        url = "https://" + str(url)
        
    d = _get_driver()
    d.get(url)
    return f"✅ Opened: {url}"

def click_element(text):
    d = _get_driver()
    try:
        xpath = f"//*[contains(text(), '{text}')] | //button[contains(., '{text}')] | //a[contains(., '{text}')]"
        el = WebDriverWait(d, 5).until(EC.element_to_be_clickable((By.XPATH, xpath)))
        el.click()
        return f"Clicked: '{text}'"
    except:
        return f"Could not find or click '{text}'"

def type_in_field(field_name, text):
    d = _get_driver()
    try:
        xpath = f"//input[contains(@placeholder, '{field_name}')] | //input[contains(@name, '{field_name}')] | //textarea[contains(@placeholder, '{field_name}')]"
        field = WebDriverWait(d, 5).until(EC.presence_of_element_located((By.XPATH, xpath)))
        field.clear()
        field.send_keys(str(text))
        return f"Typed '{text}' into '{field_name}'"
    except:
        return f"Could not find field: '{field_name}'"

def submit_form(field_identifier):
    d = _get_driver()
    try:
        field = d.find_element(By.XPATH, f"//input[@name='{field_identifier}' or @id='{field_identifier}']")
        field.send_keys(Keys.RETURN)
        time.sleep(1)
        return f"Submitted form: {field_identifier}"
    except:
        return "Error submitting form."

def click_first_result():
    d = _get_driver()
    try:
        results = d.find_elements(By.XPATH, "//h3 | //h2//a | //h1//a")
        if results:
            results[0].click()
            time.sleep(2)
            return f"Clicked first result. Current Title: {d.title}"
        return "No results found."
    except:
        return "Error clicking first result."

# ════════════════════════════════════════════════════
#  DYNAMIC EXTRACTION & NAVIGATION
# ════════════════════════════════════════════════════

def get_page_text():
    """FULLY DYNAMIC TEXT EXTRACTION (NO HARDCODED JUNK LIST)."""
    d = _get_driver()
    try:
        raw_text = d.find_element(By.TAG_NAME, "body").text
        lines = raw_text.split('\n')
        
        clean_lines = []
        for line in lines:
            line = line.strip()
            # DYNAMIC FILTER: Eliminates "Sign in", "Home", "Help", without hardcoding them.
            if len(line) > 50 and len(line.split()) > 8:
                clean_lines.append(line)
        
        return "\n".join(clean_lines)[:3500] 
    except:
        return "Could not read page content."

def scroll_down(amount=500):
    _get_driver().execute_script(f"window.scrollBy(0, {amount})")
    return "Scrolled down"

def scroll_up(amount=500):
    _get_driver().execute_script(f"window.scrollBy(0, -{amount})")
    return "Scrolled up"

def go_back():
    _get_driver().back()
    return "Went back"

def go_forward():
    _get_driver().forward()
    return "Went forward"

def refresh_page():
    _get_driver().refresh()
    return "Refreshed page"

def get_page_title():
    return f"Title: {_get_driver().title}"

def get_current_url():
    return f"URL: {_get_driver().current_url}"

def close_browser():
    global _driver
    if _driver:
        _driver.quit()
        _driver = None
    return "Browser closed."

def open_new_tab(url):
    d = _get_driver()
    d.execute_script(f"window.open('{url}', '_blank')")
    d.switch_to.window(d.window_handles[-1])
    return f"Opened new tab: {url}"

def switch_tab(index):
    d = _get_driver()
    try:
        d.switch_to.window(d.window_handles[int(index)])
        return f"Switched to tab {index}"
    except:
        return "Invalid tab index."