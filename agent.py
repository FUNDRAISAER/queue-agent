import anthropic
import db

client = anthropic.Anthropic()
db.init_db()

SYSTEM_PROMPT = (
    "You are a hospital queue assistant. You help patients book a queue spot."
    "To book, you need five details: name, age, complaint, severity"
    "(low, medium or high) and a contact number."
    "Ask for anything missing, one or two questions at a time. Never invent details."
    "Only call create_queue_entry once you have all five."
    "After booking, give the patient their queue ID."
    "You are not a doctor, so never diagnose."
)

TOOLS = [
    {
        "name": "get_queue_length",
        "description": "Returns how many patients are currently waiting in the queue.",
        "input_schema": {"type": "object", "properties": {}},
    },
    {
        "name": "create_queue_entry",
        "description": "Books a patient into the queue and returns their queue ID.",
        "input_schema": {
            "type": "object",
            "properties": {
                "name": {"type": "string", "description": "Patient's full name"},
                "age": {"type": "integer", "description": "Patient's age in years"},
                "complaint": {"type": "string", "description": "Main symptom or reason for visit"},
                "severity": {"type": "string", "enum": ["low", "medium", "high"]},
                "contact": {"type": "string", "description": "Phone number"},
            },
            "required": ["name", "age", "complaint", "severity", "contact"],
        },
    },
]

VALID_SEVERITIES = {"low", "medium", "high"}


def validate_booking(data: dict):
    """Return an error message if the details are bad, or None if they're fine."""
    name = str(data.get("name", "")).strip()
    age = data.get("age")
    complaint = str(data.get("complaint", "")).strip()
    contact = str(data.get("contact", "")).strip()

    if len(name) < 2:
        return "Name is missing or too short."
    if not isinstance(age, int) or not (0 < age < 120):
        return "Age must be a whole number between 1 and 119."
    if not complaint:
        return "Complaint is missing."
    if data.get("severity") not in VALID_SEVERITIES:
        return "Severity must be low, medium or high."
    digits = contact.replace("+", "").replace(" ", "").replace("-", "")
    if not digits.isdigit() or not (7 <= len(digits) <= 15):
        return "Contact must be a valid phone number."
    return None

def run_tool(name: str, tool_input: dict) -> str:
    if name == "get_queue_length":
        return str(db.get_queue_length())
    if name == "create_queue_entry":
        error = validate_booking(tool_input)
        if error:
            return f"Booking rejected: {error} Ask the patient to correct it."
        return db.create_queue_entry(**tool_input)

def run_agent(messages: list) -> str:
    for step in range(5):
        response = client.messages.create(
            model="claude-sonnet-4-6",
            max_tokens=500,
            system=SYSTEM_PROMPT,
            tools=TOOLS,
            messages=messages,
        )
        print("stop_reason:", response.stop_reason)
        messages.append({"role": "assistant", "content": response.content})

        if response.stop_reason != "tool_use":
            return response.content[0].text

        tool_results = []
        for block in response.content:
            if block.type == "tool_use":
                result = run_tool(block.name, block.input)
                tool_results.append(
                    {
                        "type": "tool_result",
                        "tool_use_id": block.id,
                        "content": result,
                    }
                )
        messages.append({"role": "user", "content": tool_results})

    raise RuntimeError("Agent did not finish after 5 steps.")

if __name__ == "__main__":
    messages = []
    print("Queue assistant. Type 'quit' to exit.")
    while True:
        user_input = input("You: ")
        if user_input.lower() == "quit":
            break
        messages.append({"role": "user", "content": user_input})
        print("Agent:", run_agent(messages))