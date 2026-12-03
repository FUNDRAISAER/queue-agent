import anthropic

client = anthropic.Anthropic()

def get_queue_length() -> int:
    return 7 #we are using default value of 7 for the queue length, you can change it to any other value as per your requirement.

TOOLS = [
    {
        "name": "get_queue_length",
        "description": "Returns how many patients are currently waiting in the queue.",
        "input_schema": {"type": "object", "properties": {}},
    }
]

def run_agent(user_message: str) -> str:
    messages = [{"role": "user", "content": user_message}]

    for step in range(5):
        response = client.messages.create(
            model="claude-sonnet-4-6",
            max_tokens=500,
            tools=TOOLS,
            messages=messages,
        )
        print("stop_reason:", response.stop_reason)

        if response.stop_reason != "tool_use":
            return response.content[0].text

        messages.append({"role": "assistant", "content": response.content})

        tool_results = []
        for block in response.content:
            if block.type == "tool_use":
                result = get_queue_length()
                tool_results.append(
                    {
                        "type": "tool_result",
                        "tool_use_id": block.id,
                        "content": str(result),
                    }
                )
        messages.append({"role": "user", "content": tool_results})
    raise RuntimeError("Agent did not finish after 5 steps.")


if __name__ == "__main__":
    print(run_agent(input("Ask the agent: ")))