import os
from google import genai
import concurrent.futures

# Using your active API key
GEMINI_API_KEY = "AIzaSyBQlfKtlb4xii0wovE8vKGBVdsJi3HjDv8"

def spawn_expert_agent(role, task):
    """
    Spawns a highly specialized, temporary AI agent to complete a specific task.
    It has no memory of the main chat; its only goal is pure execution.
    """
    try:
        client = genai.Client(api_key=GEMINI_API_KEY)
        
        # We give the sub-agent a laser-focused brain
        system_instruction = f"""You are a highly specialized expert: {role}. 
Your sole purpose is to complete the assigned task accurately, efficiently, and brilliantly. 
Do NOT introduce yourself. Do NOT use pleasantries. Return ONLY the final, perfect result."""

        response = client.chats.create(
            model="gemini-2.5-flash",
            config={"system_instruction": system_instruction}
        ).send_message(task)

        return response.text.strip()
    except Exception as e:
        return f"[Agent {role} failed: {e}]"

def run_agent_swarm(tasks_string):
    """
    Runs multiple AI agents simultaneously in parallel.
    Format MUST be: Role1|Task1||Role2|Task2||Role3|Task3
    """
    tasks = tasks_string.split("||")
    results = []

    def worker(task_raw):
        parts = task_raw.split("|")
        if len(parts) >= 2:
            role = parts[0].strip()
            task = parts[1].strip()
            res = spawn_expert_agent(role, task)
            return f"=== 🤖 EXPERT AGENT: {role.upper()} ===\n{res}\n"
        return ""

    # Execute all agents at the exact same time using Threading!
    try:
        with concurrent.futures.ThreadPoolExecutor(max_workers=5) as executor:
            futures = [executor.submit(worker, t) for t in tasks]
            for future in concurrent.futures.as_completed(futures):
                results.append(future.result())
                
        return "\n\n".join(results)
    except Exception as e:
        return f"❌ Swarm execution failed: {e}"