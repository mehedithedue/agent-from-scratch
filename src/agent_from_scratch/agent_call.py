from smolagents import LiteLLMModel

model = LiteLLMModel(
    model_id="ollama_chat/qwen3:4b-instruct",# Or try other Ollama-supported models
    api_base="http://127.0.0.1:11434",  # Default Ollama local server
    num_ctx=8192,
)


messages = [
    {"role": "user", "content": [{"type": "text", "text": "Hello! Explain Python in one sentence."}]}
]

# Call the model
response = model(messages)

# Print just the text reply
print(response.content)