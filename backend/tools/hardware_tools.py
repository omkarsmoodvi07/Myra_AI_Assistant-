import psutil

def check_system_vitals():
    """Reads physical hardware states with zero internet and zero hardcoding."""
    try:
        cpu_usage = psutil.cpu_percent(interval=0.5)
        
        ram = psutil.virtual_memory()
        ram_total = round(ram.total / (1024**3), 2)
        ram_used = round(ram.used / (1024**3), 2)
        
        battery_info = "Desktop Power"
        if hasattr(psutil, "sensors_battery"):
            battery = psutil.sensors_battery()
            if battery:
                plugged = "Plugged In" if battery.power_plugged else "On Battery"
                battery_info = f"{battery.percent}% ({plugged})"

        return f"Vitals: CPU at {cpu_usage}%. RAM at {ram.percent}% ({ram_used}GB of {ram_total}GB used). Power: {battery_info}."
    except Exception as e:
        return f"Hardware read error: {e}"