# Jarvis

Portfolio-grade personal assistant with a safe, expandable architecture.

## Phase 0 Deliverables
- Scope and behavior: docs/phase0_scope.md
- Command whitelist: docs/command_whitelist.md
- Permissions template: config/permissions.example.yaml
- Secrets template: .env.example

## Phase 1 (API)
- FastAPI app: app/main.py
- App factory: app/app_factory.py
- Routes: app/api/routes/
- Schemas: app/schemas/
- Settings + prompt: app/core/
- LLM client: app/services/llm_client.py

## Phase 2 (Agent + Tools)
- Agent decision endpoint: /decide
- Tool definitions: app/tools/
- Agent client: app/services/agent_client.py

## Phase 3 (Windows Client)
- Console client: client/main.py
- Backend client: client/services/backend_client.py
- Command executor: client/services/executor.py
- Permissions loader: client/core/permissions.py
- Execution report endpoint: /execution/report
- System prompt: config/system_prompt.txt
- Dependencies: requirements.txt

## Local Setup
1) Copy config/permissions.example.yaml to config/permissions.yaml
2) Copy .env.example to .env and fill secrets

## Performance Notes
- Latency is dominated by the LLM API call.
- You can tune `OPENAI_TIMEOUT_SECONDS` and `LOG_LEVEL` in .env.

## LLM Fallback (No API Key)
- If `OPENAI_API_KEY` is empty, the backend uses Ollama.
- Set `OLLAMA_BASE_URL` and `OLLAMA_MODEL` in .env.

## Run (Phase 1)
1) Install deps: `pip install -r requirements.txt`
2) Start API: `uvicorn app.main:app --reload`
3) POST /chat with JSON: {"message": "Hello"}

## Run (Phase 3)
1) Copy config/permissions.example.yaml to config/permissions.yaml
2) Start API: `uvicorn app.main:app --reload`
3) Run client: `python -m client.main`

## Run (HUD + Full Stack)
1) Copy config/permissions.example.yaml to config/permissions.yaml
2) Run: `python run_all.py`

Note: `run_all.py` will try to start Ollama automatically if `OPENAI_API_KEY` is empty.

## Tests
1) Install deps: `pip install -r requirements.txt`
2) Run: `pytest`

## Notes
Phase 0 is text-only. Commands are declared but not executed.
