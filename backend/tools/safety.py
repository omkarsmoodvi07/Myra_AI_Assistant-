MYRA_PASSWORD = "Omkar@07"  # Change this to your own password

# Commands that need confirmation only
CONFIRM_COMMANDS = [
    "move", "kill", "sleep", "taskkill",
    "stop", "disable", "close"
]

# Commands that need password
CRITICAL_COMMANDS = [
    "delete", "remove", "format", "shutdown",
    "restart", "rd ", "rmdir", "reg ", "diskpart",
    "rm -rf", "del /f"
]

def needs_confirm(cmd):
    cmd_lower = cmd.lower()
    return any(c in cmd_lower for c in CONFIRM_COMMANDS)

def needs_password(cmd):
    cmd_lower = cmd.lower()
    return any(c in cmd_lower for c in CRITICAL_COMMANDS)

def confirm(action):
    ans = input(f"\n⚠️  Are you sure you want to: {action}? (yes/no): ").strip().lower()
    return ans == "yes"

def verify_password():
    pwd = input("🔐 Enter Myra password: ").strip()
    if pwd == MYRA_PASSWORD:
        print("✅ Access granted.")
        return True
    print("❌ Wrong password. Cancelled.")
    return False

def safety_check(action):
    """Returns True if action is allowed to proceed."""
    if needs_password(action):
        if not confirm(action):
            return False
        if not verify_password():
            return False
        return True
    elif needs_confirm(action):
        if not confirm(action):
            return False
        return True
    return True