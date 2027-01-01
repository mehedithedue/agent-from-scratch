import subprocess
from getpass import getpass
from langchain_openai import ChatOpenAI

OLLAMA_BASE_URL = "http://localhost:11434/v1"

def get_local_models():
    """Get installed models from Ollama."""
    try:
        result = subprocess.run(
            ["ollama", "list"],
            capture_output=True,
            text=True,
            check=True
        )
        lines = result.stdout.strip().splitlines()
        models = []
        for line in lines[1:]:
            if line.strip():
                model_name = line.split()[0]
                models.append(model_name)
        return models
    except FileNotFoundError:
        print("Ollama command not found.")
        return []

    except subprocess.CalledProcessError as e:
        print("Could not retrieve Ollama models:", e)
        return []


def create_local_llm(model_name):
    """Connect LangChain to a local Ollama model."""
    return ChatOpenAI(
        model=model_name,
        base_url=OLLAMA_BASE_URL,
        api_key="ollama",
        temperature=0
    )


def create_openai_llm():
    """Connect LangChain to OpenAI."""
    api_key = getpass("Enter your OpenAI API Key: ")
    model_name = input(
        "Enter OpenAI model name (e.g. gpt-4.1): "
    ).strip()

    return ChatOpenAI(
        model=model_name,
        api_key=api_key,
        temperature=0
    )

def main():
    print("\n========== LLM SELECTOR ==========")

    print("\n1. Local Ollama Model")
    print("2. OpenAI API")

    choice = input("\nSelect LLM (1 or 2): ").strip()

    if choice == "1":
        print("\nChecking locally installed models...")
        models = get_local_models()
        if not models:
            print("No local models found.")
            return
        print("\nAvailable Local Models:")

        for index, model in enumerate(models, start=1):
            print(f"{index}. {model}")

        selection = input(
            "\nSelect model number: "
        ).strip()

        try:
            model_name = models[int(selection) - 1]
        except (ValueError, IndexError):
            print("Invalid model selection.")
            return

        print(f"\nSelected Model: {model_name}")

        llm = create_local_llm(model_name)

    elif choice == "2":

        llm = create_openai_llm()

    else:
        print("Invalid selection.")
        return

    print("\n========== LANGCHAIN CHAT ==========")
    print("Type 'exit' to quit.\n")

    while True:
        question = input("You: ").strip()
        if question.lower() == "exit":
            break
        if not question:
            continue
        try:
            response = llm.invoke(question)
            print("\nAI:", response.content)
            print()

        except Exception as e:
            print("\nLLM Error:", e)
            print()

if __name__ == "__main__":
    main()
