# LangChain

LangChain versions of chat, tools, memory, model switching, MCP, and RAG.

## Files

| Folder | File | What it does |
|---|---|---|
| `01-basic-chat-model` | `api_calling.py` | `ChatOpenAI.invoke` |
| `02-async-invoke` | `async.py` | `ainvoke` one question |
| `03-async-parallel-calls` | `async2.py` | `asyncio.gather` several questions |
| `04-async-timed-agents` | `async3.py` | parallel calls with timing |
| `05-streaming` | `stream_example.py` | token streaming |
| `06-prompt-template-and-structured-output` | `prompt_template_structured_output.py` | prompt template + Pydantic output |
| `07-tools-and-agent` | `tool_calling.py` | `@tool` order lookup agent |
| `08-chat-without-memory` | `api_calling_using_langchain_no_memory.py` | chat loop, no history |
| `09-chat-with-memory` | `api_calling_using_langchain_with_memory.py` | `RunnableWithMessageHistory` |
| `10-openai-or-ollama` | `llm_switch.py` | local Ollama or OpenAI |
| `11-agent-with-mcp-tools` | `mcp_host.py` | Trello MCP tools + Google Tasks tool |
| `12-langchain-rag` | `ingest.py`, `chat.py` | PDF RAG with Qdrant |

Install as needed:

```bash
pip install langchain langchain-openai langchain-core pydantic
```

RAG project:

```bash
cd 12-langchain-rag
pip install -r requirements.txt
python ingest.py
python chat.py
```
