import threading
import time
from datetime import datetime, timedelta
import multilingual_voice as voice

# This will hold a reference to your main myra_brain_process function
brain_ref = None

def set_brain(brain_function):
    """Links the scheduler back to Myra's main brain."""
    global brain_ref
    brain_ref = brain_function

def _execute_delayed(command):
    """The function that runs when the timer hits zero."""
    if brain_ref:
        print(f"\n⏰ [SCHEDULER TRIGGERED]: Executing delayed task -> '{command}'")
        voice.speak("Executing scheduled task.")
        
        # Inject the command back into the brain!
        # We pass None for the file path since it's an automated text command
        brain_ref(f"[AUTOMATED SCHEDULED TASK]: {command}", None)

def schedule_command(delay_in_minutes: float, command: str):
    """
    Schedules a dynamic command to run in the future.
    """
    try:
        delay_sec = float(delay_in_minutes) * 60
        
        # Create a background thread timer that won't block your voice/telegram loop
        t = threading.Timer(delay_sec, _execute_delayed, args=(command,))
        t.daemon = True # Dies quietly if you shut down Myra completely
        t.start()
        
        run_time = datetime.now() + timedelta(minutes=float(delay_in_minutes))
        time_str = run_time.strftime("%I:%M %p")
        
        return f"Success. The command '{command}' has been scheduled and will execute automatically at {time_str}."
        
    except Exception as e:
        return f"❌ Scheduling Error: Make sure delay_in_minutes is a number. Details: {e}"