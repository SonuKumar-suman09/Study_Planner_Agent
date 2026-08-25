import os
import json
import re
from datetime import datetime

from dotenv import load_dotenv
from openai import OpenAI

from tools import add_task, build_schedule
from memory import get_tasks_from_memory


load_dotenv()


class StudyPlannerAgent:

    def __init__(self):

        self.trace = []

        api_key = os.getenv("OPENAI_API_KEY")
        model = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
        base_url = os.getenv("OPENAI_BASE_URL")

        if api_key and api_key.startswith("gsk_"):
            base_url = base_url or "https://api.groq.com/openai/v1"
            if model == "gpt-4o-mini":
                model = "llama-3.1-8b-instant"

        self.model = model
        self.client = (
            OpenAI(api_key=api_key, base_url=base_url)
            if api_key
            else None
        )

    def log(self, message):
        self.trace.append(message)

    def get_tool_definitions(self):

        return [

            {
                "type": "function",

                "function": {
                    "name": "add_task",

                    "description":
                    "Add a study task and its deadline to memory.",

                    "parameters": {
                        "type": "object",

                        "properties": {

                            "name": {
                                "type": "string",
                                "description":
                                "Name of the study task."
                            },

                            "due": {
                                "type": "string",
                                "description":
                                "Deadline in YYYY-MM-DD format."
                            }

                        },

                        "required": [
                            "name",
                            "due"
                        ]
                    }
                }
            },

            {
                "type": "function",

                "function": {
                    "name": "build_schedule",

                    "description":
                    "Build a study schedule based on task deadlines.",

                    "parameters": {
                        "type": "object",
                        "properties": {}
                    }
                }
            }

        ]

    def execute_tool(self, tool_name, arguments):

        if tool_name == "add_task":

            self.log("🔧 TOOL CALL → add_task()")

            result = add_task(
                arguments.get("name", ""),
                arguments.get("due", "")
            )

            return result

        elif tool_name == "build_schedule":

            self.log("🔧 TOOL CALL → build_schedule()")

            result = build_schedule()

            return result

        return {
            "error": "Unknown tool"
        }

    def extract_tasks(self, user_request):
        """Extract complete task labels without merging neighboring tasks."""
        pattern = re.compile(
            r"(?:^|\band\s+|,\s*)"
            r"(?:an?\s+)?(.+?)\s+(?:due\s+on|due|on)\s+"
            r"(\d{4}-\d{2}-\d{2})\b",
            re.IGNORECASE,
        )
        tasks = []
        for match in pattern.finditer(user_request):
            name = match.group(1).strip(" ,.!?")
            name = re.sub(
                r"^(?:I\s+have|I've\s+got|there\s+is|there\s+are)\s+",
                "",
                name,
                flags=re.IGNORECASE,
            )
            name = re.sub(r"^(?:an?|the)\s+", "", name, flags=re.IGNORECASE)
            if any(word in name.lower() for word in ("exam", "assignment", "test", "task")):
                tasks.append((name, match.group(2)))
        return tasks

    def run_local(self, user_request):
        """Create a useful local plan when an AI provider is unavailable."""
        request = user_request.strip()
        parsed_tasks = self.extract_tasks(request)
        lower_request = request.lower()
        wants_schedule = any(
            phrase in lower_request
            for phrase in (
                "plan",
                "schedule",
                "priority",
                "priorities",
                "study first",
                "what should i study",
            )
        )
        invalid_dates = re.findall(r"\b\d{4}-\d{2}-\d{2}\b", request)
        invalid_date_found = False
        added_tasks = []
        duplicate_tasks = []

        if parsed_tasks:
            for name, due in parsed_tasks:
                try:
                    datetime.strptime(due, "%Y-%m-%d")
                except ValueError:
                    invalid_date_found = True
                    continue
                result = self.execute_tool("add_task", {"name": name, "due": due})
                self.log("👀 TOOL RESULT → add_task()")
                if not result.get("success"):
                    if not result.get("duplicate"):
                        return {"answer": result["message"], "trace": self.trace}
                    duplicate_tasks.append(name)
                else:
                    added_tasks.append(name)
            self.log("📌 Fallback mode processed the task(s)")

        if invalid_dates and not parsed_tasks:
            invalid_date_found = True

        if invalid_date_found:
            return {
                "answer": "I could not add that task because the deadline is invalid. "
                "Please use a real date in YYYY-MM-DD format.",
                "trace": self.trace
            }

        if wants_schedule:
            result = self.execute_tool("build_schedule", {})
            self.log("👀 TOOL RESULT → build_schedule()")
            if result.get("success"):
                schedule = result["schedule"]
                lines = ["Here is your prioritized study plan:", ""]
                for index, item in enumerate(schedule, start=1):
                    days_left = item["days_left"]
                    timing = (
                        "due today" if days_left == 0 else
                        "due tomorrow" if days_left == 1 else
                        f"{days_left} days left" if days_left and days_left > 1 else
                        f"{abs(days_left)} days overdue"
                    )
                    action = (
                        "Start with a focused review now."
                        if index == 1 else
                        "Schedule the next available study block."
                    )
                    lines.append(
                        f"{index}. {item['name']} - {item['priority']} priority "
                        f"({item['due']}, {timing})"
                    )
                    if item["study_blocks"]:
                        for block in item["study_blocks"]:
                            lines.append(
                                f"   {block['date']} | {block['start']}-{block['end']} | "
                                f"{block['activity']}"
                            )
                    else:
                        lines.append("   No study block remains before this deadline.")
                    lines.append(f"   Next step: {action}")
                lines.extend([
                    "",
                    "Focus first on the earliest deadline, then work down the list.",
                    "I can update this plan when you add another task or deadline."
                ])
                return {"answer": "\n".join(lines), "trace": self.trace}

            return {
                "answer": "I do not have any tasks in memory yet. Add a task and "
                "deadline first, and I will build your study plan.",
                "trace": self.trace
            }

        if added_tasks or duplicate_tasks:
            lines = [f"Added to memory: {', '.join(added_tasks)}."] if added_tasks else []
            if duplicate_tasks:
                lines.append(
                    f"Already in memory: {', '.join(duplicate_tasks)}. No duplicate was created."
                )
            return {"answer": "\n".join(lines), "trace": self.trace}

        return {
            "answer": (
                "I can organize your study workload. Tell me the subject or task "
                "and its deadline, for example: 'C++ exam on 2026-08-27'."
            ),
            "trace": self.trace
        }

    def run(self, user_request):

        self.trace = []

        if not user_request or not user_request.strip():
            return {"answer": "Please enter a study request.", "trace": self.trace}

        self.log(
            "🧠 STEP 1 → Understanding user request"
        )

        tasks = get_tasks_from_memory()

        self.log(
            f"🧠 STEP 2 → Reading memory "
            f"({len(tasks)} task(s))"
        )

        self.log("🤖 STEP 3 → Agent deciding next action")

        if self.client is None:
            self.log("🧭 FALLBACK MODE → Local planner is deciding next action")
            return self.run_local(user_request)

        memory_text = json.dumps(
            tasks,
            indent=2
        )

        system_prompt = f"""
You are a Study Planner Agent.

Your job is to help students organize
study tasks around deadlines.

You have exactly two tools:

1. add_task(name, due)
2. build_schedule()

Rules:

- Use add_task when the user gives a new task and deadline.
- Preserve the complete task name exactly as the user stated it.
- Use build_schedule when the user asks for a study plan or priorities.
- If the user gives a new task and asks for a plan, call add_task first,
    observe its result, then call build_schedule.
- For a planning request without a new task, call build_schedule directly.
- Do not invent tasks or call tools that the user did not request.

Current memory:

{memory_text}
"""

        messages = [

            {
                "role": "system",
                "content": system_prompt
            },

            {
                "role": "user",
                "content": user_request
            }

        ]

        tools = self.get_tool_definitions()

        for step in range(5):

            self.log(
                f"🤖 STEP {step + 3} → "
                "Agent deciding next action"
            )

            try:
                response = self.client.chat.completions.create(
                    model=self.model,
                    messages=messages,
                    tools=tools,
                    tool_choice="auto"
                )
            except Exception as error:
                error_name = type(error).__name__
                self.log("🧠 Local planning mode")
                return self.run_local(user_request)

            message = response.choices[0].message

            if not message.tool_calls:

                self.log(
                    "✅ Agent finished"
                )

                return {
                    "answer": message.content,
                    "trace": self.trace
                }

            messages.append(message.model_dump(exclude_none=True))

            for tool_call in message.tool_calls:

                tool_name = tool_call.function.name

                try:
                    arguments = json.loads(tool_call.function.arguments or "{}")
                except json.JSONDecodeError:
                    arguments = {}

                self.log(
                    f"📌 Agent selected → {tool_name}"
                )

                result = self.execute_tool(
                    tool_name,
                    arguments
                )

                self.log(
                    f"👀 TOOL RESULT → {tool_name}"
                )

                messages.append({

                    "role": "tool",

                    "tool_call_id":
                    tool_call.id,

                    "content":
                    json.dumps(result)
                })

        return {
            "answer":
            "The agent reached the maximum number of steps.",

            "trace": self.trace
        }