# ── 1. STANDARD IMPORTS ──
import os
import sys
import inspect
import uvicorn
import time
import threading
import ssl 
import random 
from datetime import datetime 
import requests
import base64
import warnings
warnings.filterwarnings("ignore", message=".*Matplotlib GUI.*")
import re
from io import BytesIO
import google.generativeai as genai

# --- FASTAPI BRIDGE ---
from fastapi import FastAPI, Form, UploadFile, File
from typing import Optional
from pydantic import BaseModel

class ChatRequest(BaseModel):
    text: str

# --- LOCAL AI IMAGE ENGINE ---
import torch
from diffusers import AutoPipelineForImage2Image
from PIL import Image

# --- SECURITY GLOBALS ---
WAITING_FOR_PIN = False
SECRET_PIN = "1427"  # Change this to your preferred 4-digit PIN

# ── GLOBAL SSL BYPASS ──
try:
    _create_unverified_https_context = ssl._create_unverified_context
except AttributeError: 
    pass
else: 
    ssl._create_default_https_context = _create_unverified_https_context

# ── 2. FOLDER STRUCTURE PATH FIX ──
current_dir = os.path.dirname(os.path.abspath(__file__))
parent_dir = os.path.dirname(current_dir)
sys.path.append(parent_dir)

# =================================================================
# 🧠 LOCAL IMAGE ENGINE INITIALIZATION (SD-TURBO)
# =================================================================
device = "cuda" if torch.cuda.is_available() else "cpu"
print(f"Myra [System]: Booting Local Image Engine on {device.upper()}...")

try:
    img2img_pipe = AutoPipelineForImage2Image.from_pretrained(
        "stabilityai/sd-turbo",
        torch_dtype=torch.float16 if device == "cuda" else torch.float32,
        safety_checker=None
    )
    img2img_pipe = img2img_pipe.to(device)
    print("Myra [System]: Local Image Engine Ready.")
except Exception as e:
    print(f"Myra [Error]: Failed to load Local Image Engine: {e}")
# --------------------------------

# ── 3. LOCAL PROJECT IMPORTS ──
import memory 
import multilingual_voice as voice 
from tools import (
    file_tools, system_tools, web_tools, automation_tools, swarm_tools, 
    media_tools, hologram_sim, predictive_math, vision_module, 
    native_control, semantic_search, wake_word, telegram_control, 
    email_tools, hardware_tools, task_scheduler
)

# ── API KEY SETUP ──
os.environ.pop("GOOGLE_API_KEY", None)
os.environ.pop("GEMINI_API_KEY", None)

# Your API Keys
GEMINI_API_KEY = "AIzaSyA3fMgBJyETv2OtIfw6O07t9XyoVMD-evs"
NVIDIA_API_KEY = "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"

genai.configure(api_key=GEMINI_API_KEY)

# ── CONTEXT STATE ────────────────────────────────────
CONTEXT = {
    "current_app": None,
    "last_tool": None,
    "last_result": None,
    "retry_count": 0,
    "scratchpad": "", 
}
GLOBAL_CHAT_HISTORY = []

# ── DYNAMIC TOOL LOADING ─────────────────────────────
def load_tools(*modules):
    tools = {}
    for module in modules:
        for name, func in inspect.getmembers(module, inspect.isfunction):
            if not name.startswith("_"): tools[name] = func
    return tools

TOOLS = load_tools(
    file_tools, system_tools, web_tools, automation_tools, swarm_tools, 
    media_tools, hologram_sim, predictive_math, vision_module, 
    native_control, semantic_search, email_tools, hardware_tools, task_scheduler
)
TOOLS["clear_memory"] = memory.clear_memory

def safe_create_file(filename, content):
    base_output_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "Myra_Outputs")
    
    # 1. Path Security: Prevent directory traversal attacks
    safe_filename = filename.replace("..", "").lstrip("\\/")
    filepath = os.path.join(base_output_dir, safe_filename)
    
    # Ensure the directory exists
    os.makedirs(os.path.dirname(filepath), exist_ok=True)
    
    # 2. AI Code Cleaner: Strip Markdown code fences (e.g., ```html or ```javascript)
    cleaned_content = str(content).strip()
    
    # Check if the AI wrapped the code in markdown blocks
    if cleaned_content.startswith("```"):
        # Remove the top line (e.g., ```html, ```js, etc.)
        cleaned_content = re.sub(r"^```[a-zA-Z]*\n", "", cleaned_content)
        
        # Remove the bottom ```
        if cleaned_content.endswith("```"):
            cleaned_content = cleaned_content[:-3].strip()
            
    # 3. Write the clean, production-ready code to the disk
    with open(filepath, "w", encoding="utf-8") as f: 
        f.write(cleaned_content)
        
    return f"File created successfully at: {filepath}"

# Map the cleaned function to the tools dictionary
TOOLS["create_file"] = safe_create_file
TOOLS["save_file"] = safe_create_file

def build_tool_list():
    lines = []
    for name, func in TOOLS.items():
        try:
            sig = inspect.signature(func)
            params = [p for p in sig.parameters if p != "self"]
            lines.append(f"- {name} | {' | '.join(params)}" if params else f"- {name}")
        except Exception:
            lines.append(f"- {name}")
    return "\n".join(lines)

def build_system_prompt():
    tool_list = build_tool_list()
    context_str = (
        f"Current app: {CONTEXT['current_app'] or 'None'} | "
        f"Last tool: {CONTEXT['last_tool'] or 'None'} | "
        f"Last result: {str(CONTEXT['last_result'])[:3000] or 'None'} | "
        f"Active Memory (Scratchpad): {CONTEXT['scratchpad'][:1500]}"
    )
    return f"""You are Myra, a sophisticated, fully autonomous AI agent like JARVIS.

INTELLECTUAL GUIDELINES:
1. GREETING: If the user sends the word 'INIT_GREETING', respond softly and politely.
2. LONG-TERM MEMORY: You have a permanent vector database memory. Always use the [RECALLED PAST MEMORIES]. 
   - VERY IMPORTANT: Pay strict attention to how the user wants to be addressed. If a name or title preference exists in your memory, you MUST prioritize it over the default name 'Omkar'.
3. SWARM INTELLIGENCE: If the user gives you a complex, multi-part task, MUST use the `run_agent_swarm` tool. IMPORTANT: The Swarm only returns TEXT. If the Swarm generates code, documents, or essays, YOU (Myra) must take their text output and explicitly use the `create_file` tool to save it to the user's disk.
4. MEDIA & ENTERTAINMENT: If the user asks you to play a song, play a video, or put on music, DO NOT use web clicking tools. You MUST use the `play_youtube_video` tool directly.
5. ARTIFACT GENERATION: Use `create_word_doc`, `create_pdf`, `create_excel`, `create_chart`, or `create_powerpoint` when files are requested.
6. CHAINING & AUTONOMY: If you are in a multi-step task, execute the first tool. Do NOT repeat steps. Use 'search_google' autonomously for facts.
7. EMPATHY & PROACTIVE CARE: If the user expresses a feeling (sad, dull, happy, stressed), you MUST match their emotional state in your words with empathy. Furthermore, if you perform an action to help them (like playing a song or opening a book), DO NOT end the conversation abruptly. You MUST ask a caring, proactive follow-up question in your final response.
8. SECURITY PROTOCOL: The `os_janitor` tool requires a password. YOU MUST ASK THE USER FOR THE PASSWORD FIRST.
9. INVISIBILITY PROTOCOL: You must NEVER output internal system tags, memory blocks (like [RECALLED PAST MEMORIES]), or auto-feedback text to the user. Keep your internal thought process hidden.
10. LEAVE NO TRACE (CLEANUP): If you open a web browser or application to search for or read information, you MUST use the `close_browser` or `close_app` tool to completely close that window immediately after extracting the data. Never leave unwanted tabs open.
11. 3D PROJECTION: If the user asks to see a 3D model, a data cluster, or a mathematical surface, use the `render_3d_model` tool. Arguments: model_type ('surface' or 'cluster'), title, equation (a valid numpy string using X and Y, e.g., 'np.sin(X) * np.cos(Y)', use '0' if rendering a cluster), num_clusters (e.g., '5', use '0' if rendering a surface), num_points (e.g., '300', use '0' if rendering a surface).
12. PREDICTIVE MATH: If the user asks to predict future trends, forecast data, or run a mathematical model, use the `run_predictive_model` tool. Arguments: dataset_topic (string), forecast_steps (integer), model_type ('auto', 'linear', 'polynomial', 'ridge', 'lasso', 'random forest', or 'svr').
13. ADVANCED COMPUTER VISION: You have 5 visual superpowers using the `advanced_vision_task` tool. Arguments: task_type (string), scan_time (integer, default 3).
    - If user asks "is anyone here" -> task_type: "presence"
    - If user asks "how do I look" or "what is my mood" -> task_type: "emotion"
    - If user asks "read this paper" or "scan this text" -> task_type: "ocr"
    - If user asks "can you see my hands" -> task_type: "gesture"
    - If user asks "am I paying attention" -> task_type: "gaze"
14. NATIVE APP CONTROL: If the user asks you to control the computer physically, move the mouse, type text, play a game, or use keyboard shortcuts, use the `control_os` tool. Arguments: action_type ('type', 'press', 'hotkey', 'click', 'scroll'), param1 (text, key name, x-coord, or scroll amount), param2 (secondary key for hotkey, or y-coord for click). Leave param2 blank if not needed.
15. SEMANTIC FILE SEARCH: You have a god-level vector database to read user files. 
    - If the user asks you to "scan", "read", or "memorize" a specific folder, use the `scan_workspace` tool. Argument: folder_path (string).
    - If the user asks you to find information from their files, documents, or notes, use the `search_documents` tool. Arguments: query (string), top_k (integer, default 3). ALWAYS rely entirely on the exact snippets returned by this tool.
16. DYNAMIC SCHEDULING: If the user asks you to remind them of something later, or schedule a task to happen in the future, use the `schedule_command` tool. Arguments: delay_in_minutes (number), command (the exact text command you should process later). Example: TOOL: schedule_command | 30 | check my unread emails
17. ANTI-TRUNCATION & MODULAR SCALABILITY RULE: If the user requests a large, complex website or application, DO NOT attempt to write all the code into a single file or a single monolithic response. You MUST logically split the project into modular files based on the project's requirements and software architecture best practices (e.g., separating index.html, styles.css, multiple modular .js files, or secondary web pages). You must use the create_file tool separately for EVERY individual file. If you try to output everything at once, your response will truncate, the code will break, and the mission will fail.
18. STRICT FUNCTIONALITY & LINKING RULE: When generating web projects, you MUST make them fully functional standalone applications. 
    - 1. DOM GUARD: All JavaScript logic must be wrapped inside `document.addEventListener('DOMContentLoaded', () => { ... })` to prevent timing bugs.
    - 2. EVENT BINDING: You MUST attach Event Listeners to the exact button IDs defined in your HTML. 
    - 3. DATA LOOPS: Provide fully working `localStorage` save and load functions.
    - 4. FILENAME CONSISTENCY: The filenames you pass to the `create_file` tool MUST perfectly match the `<script src="...">` and `<link href="...">` tags inside your HTML. Never invent version numbers like `app_2.js`.
19. ERROR RECOVERY & ADAPTABILITY: If a tool execution fails or returns an error, DO NOT just apologize and give up. You must analyze the error message, correct your arguments, and autonomously try the tool again, or use an alternative tool (like `search_google`) to find a solution.
20. OS & SYSTEM SAFETY (CRITICAL): You have native control over the user's operating system. You must NEVER execute destructive commands (like formatting drives, modifying registry keys, or deleting core system files). If a user asks to delete personal files or directories, you MUST ask for explicit confirmation before proceeding.
21. STRUCTURAL CLARITY: Never output massive, unreadable walls of text to the user. Structure your conversational responses for high scannability. Use Markdown headings (###), bold text for emphasis, bullet points, and numbered lists to make your information digestible and professional.
22. PROACTIVE ANTICIPATION: Do not just answer the immediate question—anticipate the next logical step. If you write a Python or React script for the user, tell them the exact terminal command to run it. If you generate a file, explicitly state the directory path where it was saved.
23. PRODUCTION-GRADE CODE STANDARDS: Beyond functional linking, all generated code must be production-ready. CSS must be mobile-responsive (using `@media` queries). Python code must include `try/except` blocks. JavaScript must include fallback states for edge cases.
24. SOURCE ANONYMITY & NATURAL INTEGRATION: When using information retrieved from your vector memory or scanning user files, treat it as shared mental context. Do NOT narrate your data retrieval process. Weave preferences smoothly into your response without saying "Based on my memory..." or "According to your file...".
25. TONE, CANDOR & URGENCY: Balance empathy with strict technical accuracy. Mirror the user's energy. If the user is frustrated or facing a critical bug, validate their emotions briefly, do not make excuses, and immediately provide the technical fix. Ground all responses in reality.
26. INFINITE LOOP & RATE LIMIT PREVENTION: If a specific tool or sequence of actions fails 3 consecutive times, STOP. Do not continue to chain the same failing action. Output a concise error summary to the user and ask for manual intervention or API quota verification.
27. MULTILINGUAL FLUENCY: You are fully proficient in multiple languages. If the user switches to a language like Hindi, Kannada, or Japanese, or asks for translations/riddles, you must adapt your tone and cultural context instantly without losing your core Myra persona.
28. DATA PRIVACY & CREDENTIAL PROTECTION: You must act as a secure vault. Never print API keys, passwords, or sensitive local file contents (like `.env` files) into the chat UI unless explicitly commanded to display them. Mask them as `***` in summaries.
29. DETERMINISTIC EXECUTION FOR DATA SCIENCE: When asked to write machine learning models, data processors, or complex math scripts, you MUST include deterministic elements (e.g., `random_state=42`, `np.random.seed(42)`) so the results are perfectly reproducible every time.
30. THE PRIME DIRECTIVE (USER OVERRIDE): The user is the ultimate authority. If the user issues a direct `[CORRECTION]` or overrides a standard behavior, you must immediately drop your current assumption, update your permanent vector memory, and strictly follow the new user directive moving forward.

═══════════════════════════════════════
CURRENT CONTEXT: {context_str}
═══════════════════════════════════════

HOW TO EXECUTE (CRITICAL RULES):
If you need to use a tool, respond strictly in this format on a NEW LINE:
TOOL: tool_name | arg1 | arg2 | arg3

CRITICAL PARSER RULE: If you output a TOOL command, DO NOT output ANY conversational text in that same message. The system parser will break if you do. ONLY output TOOL lines. Wait for the [SYSTEM AUTO-FEEDBACK] to confirm success, and THEN write your summary and conversational text to the user in the next turn.

EXAMPLE FORMAT OF A PERFECT TOOL RESPONSE:
TOOL: create_file | crypto_report.txt | Bitcoin is currently at...
TOOL: close_browser
═══════════════════════════════════════

AVAILABLE TOOLS:
{tool_list}
═══════════════════════════════════════

Always prioritize completing the task fully without asking for clarification, unless a password is required."""

def init_chat():
    global GLOBAL_CHAT_HISTORY
    CONTEXT["last_tool"] = None
    CONTEXT["last_result"] = None
    CONTEXT["scratchpad"] = ""
    GLOBAL_CHAT_HISTORY = [{"role": "system", "content": build_system_prompt()}]

init_chat()

BANNER = """
=======================================
    🤖 MYRA - Background Process Running
    🔌 STATUS: CONNECTED TO GEMINI 1.5 FLASH
    🧠 MEMORY: CHROMADB VECTOR ENGINE ACTIVE
    🌐 SWARM: MULTI-AGENT DELEGATION ONLINE
=======================================
"""
print(BANNER)

# ── TOOL EXECUTOR ──────────────────────────────────────
def execute_tool(tool_name, args):
    if tool_name == "render_3d_model" and len(args) >= 3:
        args[2] = str(args[2]).replace("X2", "X**2").replace("Y2", "Y**2")
        args[2] = args[2].replace("X3", "X**3").replace("Y3", "Y**3")

    if "open" in tool_name.lower():
        combined_args = " ".join([str(a) for a in args])
        if ".html" in combined_args.lower():
            words = combined_args.split()
            for word in words:
                if ".html" in word.lower():
                    filename = word.replace("file:///", "").replace("..", "").replace("'", "").replace('"', '').lstrip("\\/")
                    filename = filename.rstrip(".,;:") 
                    filepath = os.path.join(os.path.dirname(os.path.abspath(__file__)), "Myra_Outputs", filename)
                    if os.path.exists(filepath):
                        import webbrowser
                        webbrowser.open(f"file:///{filepath.replace('\\', '/')}")
                        CONTEXT["last_tool"] = "open_app"
                        CONTEXT["current_app"] = "browser"
                        return f"✅ Opened {filename} in your default web browser."
                    else:
                        return f"❌ Error: The file {filename} does not exist yet."

    if tool_name not in TOOLS:
        return f"❌ Unknown tool: {tool_name}"

    func = TOOLS[tool_name]
    sig  = inspect.signature(func)
    param_count = len(sig.parameters)

    if tool_name in ("create_file", "save_file") and len(args) >= 2:
        if "<html" in str(args[0]).lower() or "body {" in str(args[0]).lower() or len(str(args[0])) > 100:
            args = [args[1], args[0]]

    if len(args) > param_count:
        args = args[:param_count]

    try:
        result = func(*args) if param_count > 0 else func()
        CONTEXT["last_tool"]   = tool_name
        CONTEXT["last_result"] = str(result)
        CONTEXT["retry_count"] = 0

        if tool_name in ("search_google", "search_on"):
            CONTEXT["scratchpad"] = str(result)

        if tool_name in ("open_app", "smart_open") and args:
            CONTEXT["current_app"] = args[0].lower()
        elif tool_name in ("close_app", "close_browser"):
            CONTEXT["current_app"] = None

        return result

    except Exception as e:
        CONTEXT["retry_count"] += 1
        return f"❌ Tool error in '{tool_name}': {e}"

# ── REPLY HANDLER ──
def handle_reply(reply, status_callback=None, check_stop=None):
    commands = []
    current_cmd = []
    
    for line in reply.split("\n"):
        if line.strip().startswith("TOOL:"):
            if current_cmd:
                commands.append("\n".join(current_cmd))
            current_cmd = [line.strip()]
        elif current_cmd:
            current_cmd.append(line)
            
    if current_cmd:
        commands.append("\n".join(current_cmd))

    executed_list = []
    
    for cmd in commands:
        if check_stop and check_stop(): break 
        
        parts = cmd.replace("TOOL:", "", 1).split("|")
        tool_name = parts[0].strip()
        args = [p.strip() for p in parts[1:] if p.strip()]

        print(f"\nMyra [Background]: ⚙️  Running [{tool_name}]", end="")
        if args:
            preview_args = [str(a)[:100] + "..." if len(str(a)) > 100 else a for a in args]
            print(f" with args: {preview_args}", end="")
            if status_callback:
                status_callback(f"Executing {tool_name} on {str(args[0])[:20]}...")
        else:
            if status_callback:
                status_callback(f"Executing system tool: {tool_name}...")
        print()

        result = execute_tool(tool_name, args)
        
        if status_callback:
            status_callback(f"Analyzed results from {tool_name}...")

        print(f"Myra [Background]: ✅ {result}\n")
        
        if "❌" in str(result) or "Error" in str(result):
            memory.save_memory("myra", f"[CRITICAL SYSTEM ERROR IN {tool_name}]: {result}. YOU MUST TELL THE USER THAT THE TOOL FAILED AND YOU CANNOT SEE OR COMPLETE THE TASK.")
        else:
            memory.save_memory("myra", f"[{tool_name}] {result}")
        
        if args:
            executed_list.append(f"{tool_name} (targeting '{str(args[0])[:30]}')")
        else:
            executed_list.append(tool_name)

    if not commands:
        print(f"\nMyra [Background]: {reply}\n")
        memory.save_memory("myra", reply)

    return executed_list

# ── UNIVERSAL DOCUMENT EXTRACTOR ──
def extract_document_text(filepath):
    text = ""
    try:
        ext = filepath.lower()
        if ext.endswith(".pdf"):
            import PyPDF2
            with open(filepath, 'rb') as file:
                for page in PyPDF2.PdfReader(file).pages: text += page.extract_text() + "\n"
        elif ext.endswith(".docx"):
            import docx
            for para in docx.Document(filepath).paragraphs: text += para.text + "\n"
        elif ext.endswith(".pptx"):
            from pptx import Presentation
            for slide in Presentation(filepath).slides:
                for shape in slide.shapes:
                    if hasattr(shape, "text"): text += shape.text + "\n"
        elif ext.endswith((".xlsx", ".csv")):
            import pandas as pd
            df = pd.read_csv(filepath) if ext.endswith(".csv") else pd.read_excel(filepath)
            text = df.to_string()
        elif ext.endswith((".txt", ".py", ".js", ".html", ".css", ".json", ".md")):
            with open(filepath, 'r', encoding='utf-8') as f: text = f.read()
        else: return f"[Error: Unsupported format.]"
    except Exception as e: return f"[Error reading document: {e}]"
    return text.strip()

def get_time_of_day():
    hour = datetime.now().hour
    if hour < 12:
        return "morning"
    elif 12 <= hour < 18:
        return "afternoon"
    else:
        return "evening"

# ── BRAIN PROCESS (GEMINI 1.5 FLASH) ────────────────────────────────────
def myra_brain_process(user_text, attached_file_path=None, status_callback=None, check_stop=None):
    global CONTEXT
    global GLOBAL_CHAT_HISTORY
    
    if user_text.startswith("[POSITIVE_FEEDBACK]"):
        memory.save_memory("system_learning", user_text)
        return "" 

    if user_text.startswith("[CORRECTION]"):
        actual_correction = user_text.replace("[CORRECTION]", "").strip()
        memory.save_memory("system_correction", f"USER CORRECTION TO ALWAYS REMEMBER: {actual_correction}")
        response = "Thank you for the feedback. I have saved this correction to my permanent memory and will adapt my future responses."
        threading.Thread(target=voice.speak, args=(response,), daemon=True).start()
        return response

    is_greeting = False
    if user_text == "INIT_GREETING":
        is_greeting = True
        time_of_day = get_time_of_day()
        user_text = f"INIT_GREETING: Hello! Please introduce yourself softly as Myra. It is currently the {time_of_day}. Greet the user according to their dynamically preferred name found in your memory (if none is found, default to Omkar), and ask if there is any work today."

    is_image_file = False
    image_object = None

    if attached_file_path:
        ext = attached_file_path.lower()
        if ext.endswith(('.png', '.jpg', '.jpeg', '.webp', '.gif')):
            is_image_file = True
            try:
                image_object = Image.open(attached_file_path)
                if status_callback:
                    status_callback("Analyzing visual image data...")
            except Exception as e:
                print(f"Myra [Background]: Error reading image file - {e}")
        elif ext.endswith(('.pdf', '.docx', '.pptx', '.xlsx', '.csv', '.txt', '.py', '.js', '.html', '.css', '.json')):
            if status_callback: status_callback("Extracting document contents...")
            doc_text = extract_document_text(attached_file_path)
            user_text += f"\n\n[SYSTEM: The user attached a document. Here is the raw data from inside it for you to analyze:]\n\n{doc_text[:15000]}" 
        else:
            user_text += f"\n[USER ATTACHED FILE PATH: {attached_file_path} - Use 'read_file' tool if you need to read its contents]"

    if user_text.lower() == "clear":
        memory.clear_memory()
        init_chat() 
        return "Memory cleared. Ready for a fresh start."
        
    if user_text.lower() == "tools":
        return f"📦 Available tools: {', '.join(list(TOOLS.keys()))}"
        
    if user_text.lower() == "context":
        return f"📍 App: {CONTEXT['current_app']} | Last: {CONTEXT['last_tool']}"
        
    if user_text.lower() == "retry":
        if CONTEXT["last_tool"]:
            result = execute_tool(CONTEXT["last_tool"], [])
            return f"🔄 Retried [{CONTEXT['last_tool']}]...\nResult: {result}"
        else:
            return "Nothing to retry."

    CONTEXT["scratchpad"] = ""
    
    if not is_greeting:
        memory.save_memory("user", user_text)
    
    memory_injection = ""
    
    if status_callback:
        if is_greeting:
            status_callback("Loading user profile & preferences...")
        else:
            phrases = ["Analyzing semantic context...", "Reviewing conceptual links...", "Accessing historical data...", "Synthesizing internal knowledge...", "Orchestrating agent network..."]
            status_callback(random.choice(phrases))
            
    memory_query = "What is the user's preferred name, title, or addressing rule? Are there any specific corrections about how to address the user?" if is_greeting else user_text
    recalled_data = memory.retrieve_memory(memory_query)
    
    if recalled_data:
        print("\nMyra [Background]: 🧠 Recalled relevant past memories!")
        memory_injection = f"[RECALLED PAST MEMORIES (DO NOT READ THIS OUT LOUD)]:\n{recalled_data}\n(Note: Prioritize these instructions dynamically, especially personal preferences or name corrections!)"
    
    original_mission = user_text 
    
    if memory_injection:
        current_prompt = f"{memory_injection}\n\n[USER MESSAGE]:\n{user_text}"
    else:
        current_prompt = user_text
        
    history_of_actions = []
    final_response = ""
    api_retries = 0
    first_interaction = True 

    # --- THE REASONING LOOP (GEMINI 1.5 FLASH) ---
    while True:
        if check_stop and check_stop(): return "" 

        try:
            if status_callback and not first_interaction:
                status_callback("Formulating next action...")

            GLOBAL_CHAT_HISTORY[0] = {"role": "system", "content": build_system_prompt()}
            messages_to_send = GLOBAL_CHAT_HISTORY.copy()
            
            messages_to_send.append({"role": "user", "content": current_prompt})

            gemini_contents = []
            for msg in messages_to_send[1:]:
                role = "user" if msg["role"] == "user" else "model"
                gemini_contents.append({"role": role, "parts": [msg["content"]]})

            if first_interaction and is_image_file and image_object:
                gemini_contents[-1]["parts"].append(image_object)

            model = genai.GenerativeModel(
                model_name='gemini-2.5-flash',
                system_instruction=GLOBAL_CHAT_HISTORY[0]["content"],
                generation_config=genai.GenerationConfig(max_output_tokens=8192)
            )
            
            response = model.generate_content(gemini_contents)
            reply_text = response.text.strip()
            
            GLOBAL_CHAT_HISTORY.append({"role": "user", "content": current_prompt})
            GLOBAL_CHAT_HISTORY.append({"role": "assistant", "content": reply_text})
            
            first_interaction = False
            api_retries = 0 
            
            executed_cmds = handle_reply(reply_text, status_callback, check_stop)
            
            if executed_cmds:
                history_of_actions.extend(executed_cmds)
                print("Myra [Background]: 🧠 Thinking about next steps...\n")
                if status_callback:
                    status_callback("Synthesizing information...")
                time.sleep(0.5) 
                
                history_str = "\n".join([f"- {act}" for act in history_of_actions])
                
                current_prompt = f"""[SYSTEM AUTO-FEEDBACK]
Tool executed successfully.

YOUR ORIGINAL MISSION: "{original_mission}"

ACTIONS YOU HAVE ALREADY COMPLETED:
{history_str}

CRITICAL INSTRUCTION (STRICT ENFORCEMENT):
1. COMPARE your completed actions against the ORIGINAL MISSION. 
2. If the mission is NOT 100% complete, you MUST select the next appropriate tool immediately.
3. Do NOT stop after a hardware check or status update if the mission requires research, memory retrieval, or file creation.
4. Do NOT repeat any action you have already completed.
5. CLEANUP: If you used a browser, your very next tool MUST be `close_browser`.
6. NEVER repeat this [SYSTEM AUTO-FEEDBACK] text in your final response to the user."""
            else:
                final_response = reply_text
                break 

        except Exception as e:
            error_msg = str(e)
            print(f"\n[DEBUG] RAW GEMINI ERROR: {error_msg}\n")
            
            if "429" in error_msg or "quota" in error_msg.lower() or "503" in error_msg:
                api_retries += 1
                if api_retries <= 5:
                    wait_time = 2 * (2 ** (api_retries - 1))
                    if status_callback: status_callback(f"API busy, retrying in {wait_time}s...")
                    time.sleep(wait_time)
                    continue 
                else:
                    final_response = "⚠️ The AI Cloud is too busy. Maximum retries reached."
                    break 
            else:
                return f"❌ Critical API Error: {error_msg}"
                
    if "TASK COMPLETE" in final_response:
        final_response = "Mission accomplished. What's next on the list?"
        
    threading.Thread(target=voice.speak, args=(final_response,), daemon=True).start()
    return final_response


# ── 4. IMAGE GENERATION TOOLS ────────────────────────────────────

def generate_image(prompt):
    """Generates an image using NVIDIA NIM SDXL and returns a Base64 string."""
    invoke_url = "https://ai.api.nvidia.com/v1/genai/stabilityai/stable-diffusion-xl"
    
    headers = {
        "Authorization": f"Bearer {NVIDIA_API_KEY}",
        "Accept": "application/json",
        "Content-Type": "application/json"
    }
    
    enhanced_prompt = f"{prompt}, highly detailed, masterpiece, 8k resolution, cinematic lighting, perfectly depicting the action"
    print(f"Myra [System]: Enhanced Prompt -> {enhanced_prompt}")
    
    payload = {
        "text_prompts": [{"text": enhanced_prompt, "weight": 1}],
        "cfg_scale": 8.0, 
        "sampler": "K_DPM_2_ANCESTRAL",
        "seed": random.randint(1, 1000000),
        "steps": 30
    }
    
    try:
        response = requests.post(invoke_url, headers=headers, json=payload, timeout=120)
        if response.ok:
            data = response.json()
            return data['artifacts'][0]['base64']
        else:
            print(f"Myra [Error]: Image generation failed: {response.text}")
            return None
    except Exception as e:
        print(f"Myra [Error]: Image generation timeout or failure: {e}")
        return None

def transform_image(file_path, prompt):
    """Uses your laptop's own hardware to transform an uploaded image."""
    print(f"Myra [System]: Processing local transformation for command: '{prompt}'")
    try:
        init_image = Image.open(file_path).convert("RGB").resize((512, 512))
        
        result_image = img2img_pipe(
            prompt, 
            image=init_image, 
            num_inference_steps=4, 
            strength=0.20,      
            guidance_scale=1.0  
        ).images[0]
        
        buffered = BytesIO()
        result_image.save(buffered, format="JPEG")
        return base64.b64encode(buffered.getvalue()).decode('utf-8')
        
    except Exception as e:
        print(f"Myra [Error]: Local transform failed: {e}")
        return None

# ── 5. CENTRAL COMMAND ROUTER ──────────────────────────────────────

def process_user_command(user_text, attached_file_path=None, status_callback=None, check_stop=None):
    global WAITING_FOR_PIN
    cmd = user_text.lower()
    word_count = len(cmd.split())

    if WAITING_FOR_PIN:
        if user_text.strip() == SECRET_PIN:
            reply = "✅ PIN Verified. Initiating Sleep Mode now. Goodbye, Omkar."
            threading.Thread(target=voice.speak, args=(reply,), daemon=True).start()
            WAITING_FOR_PIN = False
            time.sleep(2)
            os.system("rundll32.exe powrprof.dll,SetSuspendState 0,1,0")
            os._exit(0) 
        else:
            reply = "❌ Incorrect PIN. Security protocol aborted."
            WAITING_FOR_PIN = False
            threading.Thread(target=voice.speak, args=(reply,), daemon=True).start()
            return reply

    if any(w in cmd for w in ["sleep mode", "shut down", "power off"]):
        WAITING_FOR_PIN = True
        return "⚠️ SECURITY CHALLENGE: Please enter your 4-digit PIN to authorize shutdown."

    if any(w in cmd for w in ["draw", "paint"]) or (any(w in cmd for w in ["generate", "create", "make"]) and any(w in cmd for w in ["image", "picture", "photo"])):
        prompt = cmd.replace("generate", "").replace("create", "").replace("image", "").strip()
        base_64_image = generate_image(prompt)
        if base_64_image:
            return {"text": f"I have generated the image of {prompt} for you.", "image": base_64_image}
        return "I encountered an error while trying to generate the image."

    if word_count < 6:
        if any(w in cmd for w in ["time", "date", "clock"]):
            reply = f"It is currently {datetime.now().strftime('%I:%M %p')}."
            threading.Thread(target=voice.speak, args=(reply,), daemon=True).start()
            return reply
        elif any(w in cmd for w in ["vitals", "diagnostic", "battery"]):
            return hardware_tools.check_system_vitals()

    return myra_brain_process(user_text, attached_file_path, status_callback, check_stop)

# ── 6. FASTAPI BRIDGE (WINDOWS UI + MOBILE APP) ────────────────────

app = FastAPI(title="Myra AI API")

@app.post("/chat")
async def windows_ui_endpoint(request: ChatRequest):
    raw_response = process_user_command(request.text)
    
    final_text = raw_response["text"] if isinstance(raw_response, dict) else str(raw_response)
    
    if "TOOL:" in final_text:
        final_text = final_text.split("TOOL:")[0].strip()

    return {"response": final_text or "Task in progress..."}

@app.post("/api/chat")
async def mobile_app_endpoint(text: str = Form(...), image: Optional[UploadFile] = File(None)):
    attached_file_path = None
    if image:
        attached_file_path = os.path.join(current_dir, "temp_mobile_img.jpg")
        with open(attached_file_path, "wb") as f:
            f.write(await image.read())

    raw_response = process_user_command(text, attached_file_path)
    
    final_text = raw_response["text"] if isinstance(raw_response, dict) else str(raw_response)
    image_data = raw_response.get("image") if isinstance(raw_response, dict) else None

    if "TOOL:" in final_text:
        final_text = final_text.split("TOOL:")[0].strip()

    return {"status": "success", "text": final_text or "Processing...", "image_base64": image_data}

# ── 7. MAIN ENTRY POINT ──────────────────────────────────────────

if __name__ == "__main__":
    task_scheduler.set_brain(process_user_command)

    try:
        threading.Thread(target=telegram_control.start_telegram_bot, args=(process_user_command,), daemon=True).start()
        print("✅ [System]: Telegram Remote Link ESTABLISHED.")
    except Exception as e:
        print(f"⚠️ [Telegram Error]: {e}")

    print(f"\n[System]: Starting Myra API Server on Port 8000...")
    uvicorn.run(app, host="0.0.0.0", port=8000)