import pyautogui
import time

# --- THE ULTIMATE SAFETY PROTOCOL ---
# If Myra does something wrong, slam your physical mouse to any of the 4 corners of your screen.
# This will instantly trigger a FailSafeException and completely abort her control.
pyautogui.FAILSAFE = True

# Add a 0.5-second delay between all actions so you always have time to react.
pyautogui.PAUSE = 0.5

def control_os(action_type, param1="", param2=""):
    """
    Dynamically controls the mouse and keyboard safely.
    action_type: 'type', 'press', 'hotkey', 'click', 'scroll'
    param1: text to type, key to press, x-coord, or scroll amount
    param2: secondary key (for hotkey) or y-coord (for click)
    """
    action = str(action_type).lower().strip()

    try:
        if action == "type":
            # Types out a string of text like a human (with a slight delay between keys)
            pyautogui.write(str(param1), interval=0.05)
            return f"Successfully typed text: '{param1}'"

        elif action == "press":
            # Presses a single key (e.g., 'enter', 'space', 'tab', 'win')
            pyautogui.press(str(param1).lower())
            return f"Successfully pressed the '{param1}' key."

        elif action == "hotkey":
            # Presses a combination of keys (e.g., 'ctrl' + 'c', or 'alt' + 'tab')
            if param2:
                pyautogui.hotkey(str(param1).lower(), str(param2).lower())
                return f"Executed hotkey combination: {param1} + {param2}"
            else:
                return "Error: Hotkey requires two parameters (e.g., param1='ctrl', param2='c')."

        elif action == "click":
            # If coordinates are provided, click exactly there. Otherwise, click where the mouse currently is.
            if param1 and param2:
                try:
                    x, y = int(param1), int(param2)
                    pyautogui.click(x, y)
                    return f"Clicked the mouse at coordinates X:{x}, Y:{y}."
                except:
                    return "Error: Click requires valid X and Y integer coordinates."
            else:
                pyautogui.click()
                return "Clicked the mouse at its current location."

        elif action == "scroll":
            # Scrolls the mouse wheel up (positive) or down (negative)
            try:
                amount = int(param1)
                pyautogui.scroll(amount)
                return f"Scrolled the screen by {amount} units."
            except:
                return "Error: Scroll requires a valid integer amount."

        else:
            return f"Error: Unknown action '{action}'. Valid actions are: type, press, hotkey, click, scroll."

    except pyautogui.FailSafeException:
        return "CRITICAL ABORT: The user triggered the manual safety override by moving the mouse to the corner of the screen. Automation halted immediately."
    except Exception as e:
        return f"Automation Error: {e}"

if __name__ == "__main__":
    # A safe local test! This will open your Windows Start Menu, type 'Calculator', and press Enter.
    print("Testing Native Control in 3 seconds... (Don't touch your mouse!)")
    time.sleep(3)
    control_os("press", "win")
    control_os("type", "calculator")
    control_os("press", "enter")