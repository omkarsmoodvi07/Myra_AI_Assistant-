import threading
import time
from google import genai
import inspect

# [IMPORTANT] Replace with your active Gemini API key
GEMINI_API_KEY = "AIzaSyBQlfKtlb4xii0wovE8vKGBVdsJi3HjDv8"

class specialized_agent:
    """Simulates a specialized agent with a specific role and skill set."""
    def __init__(self, name, specialty, instructions):
        self.name = name
        self.specialty = specialty
        self.instructions = instructions
        self.client = genai.Client(api_key=GEMINI_API_KEY)
        # Create a private chat session for this agent
        self.session = self.client.chats.create(
            model="gemini-2.5-flash", 
            config={"system_instruction": instructions}
        )

    def execute_task(self, task):
        """Passively executes a task in its own thread/context."""
        try:
            print(f"🤖 Agent Swarm: [{self.name}] starting task: '{task[:50]}...'")
            response = self.session.send_message(task)
            result = response.text.strip()
            print(f"✅ Agent Swarm: [{self.name}] completed task.")
            return f"--- Result from {self.name} ({self.specialty}) ---\n{result}\n"
        except Exception as e:
            return f"❌ Agent Swarm: [{self.name}] error: {e}"

class AgentOrchestrator:
    """The 'master agent' that breaks down a prompt and manages sub-agents."""
    def __init__(self, main_ai_callback):
        self.main_ai_callback = main_ai_callback
        # Defining some standard specialized agents. These are simulations.
        self.available_agents = {
            "web_researcher": specialized_agent(
                name="DeepResearch", 
                specialty="Data Extraction & Summarization",
                instructions="You are DeepResearch. Your only job is to analyze text and search results, extracting precise data and creating concise summaries. Ignore fluff. Provide only the essential information requested. Do not say Hello."
            ),
            "coder": specialized_agent(
                name="ProtoCode", 
                specialty="Python & System Automation",
                instructions="You are ProtoCode, a Senior Python Developer and system automation expert. Provide perfect, safe, well-commented Python code for the user's task. If asked for a system command, provide it. Do not provide pleasantries or introductory text. Just the code or command."
            ),
            "content_writer": specialized_agent(
                name="VerseCraft", 
                specialty="Creative & Professional Writing",
                instructions="You are VerseCraft, a writing master. Create high-quality creative text, poems, essays, or professional letters based on user inputs. Focus on beautiful language, perfect grammar, and hitting the right tone."
            ),
            "math_analytical": specialized_agent(
                name="LogicMath", 
                specialty="Complex Math & Data Analysis",
                instructions="You are LogicMath, a mathematical and analytical genius. Solve complex mathematical problems, analyze data sets, and provide logically derived solutions. Show your step-by-step logic clearly."
            )
        }

    def process_complex_prompt(self, complex_prompt, status_callback=None):
        """Analyze a complex prompt, identify sub-tasks, and spawn agents."""
        
        if status_callback:
            status_callback("Analyzing prompt for multi-agent swarm delegation...")
            time.sleep(1)

        # ─── THE BRAIN DECOMPOSITION ───
        # Use a quick AI call to break down the complex prompt into sub-tasks.
        client = genai.Client(api_key=GEMINI_API_KEY)
        decomposition_instruction = """Break down the following complex user prompt into a list of concise, separate sub-tasks that can be delegated to specialized agents.
Identify which sub-tasks require: 'web_researcher', 'coder', 'content_writer', or 'math_analytical'. 
Output your decomposition as a clean, list-like string, strictly in the format:
- [web_researcher]: Task description...
- [coder]: Task description...
If a part is too simple or unclassifiable, ignore it. Do not provide conversational text. Do not provide solutions."""
        
        response = client.chats.create(
            model="gemini-2.5-flash", 
            config={"system_instruction": decomposition_instruction}
        ).send_message(complex_prompt)
        
        decomposition = response.text.strip()
        tasks = [line.strip("- ").split(": ", 1) for line in decomposition.split("\n") if ": " in line]
        
        if not tasks:
            return f"❌ Multi-Agent error: Could not identify clear sub-tasks for delegation from prompt: '{complex_prompt}'"

        print(f"\n🧠 Master Agent: Broke down '{complex_prompt[:30]}' into {len(tasks)} sub-tasks:")
        for t in tasks: print(f" - Delegate to {t[0]}: {t[1][:50]}...")

        if status_callback:
            status_callback(f"Delegating {len(tasks)} sub-tasks to specialized agent network...")
            time.sleep(1)

        # ─── AGENT SWARM EXECUTION ───
        # Create a list to hold the threads and a list to hold results
        threads = []
        results = [None] * len(tasks)
        
        def run_agent(index, agent_type, task_description):
            if agent_type in self.available_agents:
                results[index] = self.available_agents[agent_type].execute_task(task_description)
            else:
                results[index] = f"❌ Multi-Agent error: Unknown agent type '{agent_type}' for task: '{task_description}'"

        # Spawn agents and run in parallel (threads)
        for i, (agent_type, task_description) in enumerate(tasks):
            t = threading.Thread(target=run_agent, args=(i, agent_type, task_description), daemon=True)
            threads.append(t)
            t.start()

        # Wait for all agents to complete
        for t in threads:
            t.join()

        if status_callback:
            status_callback("Swarm data aggregated. Generating final synthesis...")
            time.sleep(1)

        # ─── SYNTHESIS ───
        # Combine the results into a single output
        final_aggregation = "\n\n".join([r for r in results if r])
        
        print("\n🧠 Master Agent: Aggregate swarm results:")
        print(final_aggregation[:1000] + ("..." if len(final_aggregation) > 1000 else ""))

        return final_aggregation

# Function to activate from chatbot.py
def activate_agent_swarm(callback_to_brain):
    """Factory to create the orchestrator."""
    return AgentOrchestrator(callback_to_brain)