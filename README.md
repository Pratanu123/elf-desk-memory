# Elf Desk

A Christmas gift planner agent that remembers. It keeps track of the people on your list, your budget and your gift sack, across chats, and can forget all of it on request.

Built with LangGraph, Redis 8, Postgres, FastAPI and Streamlit.

**Live demo: https://elf-desk.streamlit.app/** (sign in with a demo email below; if the app is asleep, give it a moment to wake)

![The live app: a new chat that already knows Maya, with the gift sack and long-term memory in the sidebar](docs/app.jpg)

## How memory works

```mermaid
flowchart LR
    U[User] --> UI[Streamlit] --> API[FastAPI] --> G[LangGraph agent]
    G <--> T[Tools: catalogue, sack, orders, memory]
    G <-->|one chat| R[(Redis 8<br>checkpoints)]
    G <-->|across chats| P[(Postgres<br>long-term store)]
    T --> RS[(Redis<br>gift sack)]
    T --> PO[(Postgres<br>gifts and orders)]
```

| Memory | Where | Lifetime |
| --- | --- | --- |
| Sign-in token | Redis key | 8 hours |
| Chat list | Redis sorted set | 14 days idle |
| Chat history and summary | Redis checkpointer | 14 days idle |
| Gift sack | Redis hash | 14 days idle |
| People on the gift list | Postgres store | until corrected or forgotten |
| Preferences (budget, things to avoid) | Postgres store | 90 days unused |
| Orders | Postgres table | kept as business records |

- **Small prompts.** Long chats are folded into a running summary, and only the newest messages that fit the token budget are sent to the model.
- **Safe memories.** The user ID comes from the run's config, never from the model. A code check refuses to save price or discount "preferences", because saved memories are replayed into later prompts.
- **Forget me.** Deletes memories, chats, sack and sign-in, then reads every layer back to confirm nothing is left.

The reasoning behind the lifetimes and context limits is in [DESIGN.md](DESIGN.md).

## Run it locally

You need Python 3.11+, Redis 8 (for example [Redis Cloud](https://redis.io/cloud/)), Postgres (local or [Neon](https://neon.tech)) and an [OpenRouter](https://openrouter.ai) key.

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env              # fill in the three credentials
python -m scripts.seed
python -m scripts.seed_memories
python api.py                     # terminal 1
streamlit run app.py              # terminal 2
```

`.env.example` has shorter lifetimes than the table above. The values used here are listed in the next section.

## Deploy on Streamlit Community Cloud

Set the main file to `streamlit_app.py`. It starts the API inside the Streamlit process and loads the demo data on the first run. Add these under the app's Secrets:

```toml
OPENROUTER_API_KEY = "sk-or-v1-..."
REDIS_URL = "redis://default:<password>@<host>:<port>"
DATABASE_URL = "postgresql://<user>:<password>@<host>/<database>?sslmode=require"
TOKEN_TTL_SECONDS = 28800
CHAT_TTL_SECONDS = 1209600
CHECKPOINT_TTL_MINUTES = 20160
```

The demo signs in by email alone, so anyone with the link can use the model key. Use a key with a spending limit.

## Try it

On the [live demo](https://elf-desk.streamlit.app/) or your own copy, sign in as `noel@example.com` (empty), `holly@example.com` (has history) or `ivy@example.com`. The demo accounts are shared, so don't type anything private.

1. "My niece Maya is 7 and loves dinosaurs. Keep each gift under 1,500."
2. "Show me gifts for Maya." then "Add the first one for Maya."
3. Start a new chat: "What should I get Maya?"

## Test run report

A fixed 12-message scenario, run with the real model (`openai/gpt-4o-mini`) on a local Redis 8 and Postgres. **Code checks: 8 of 10. Model checks: 7 of 7.** The full log of every message is in [RUN_REPORT.md](RUN_REPORT.md).

The two failures share one cause. The scenario asks to add a dinosaur figure set after asking for no plastic toys, and the model declines and suggests a book instead. No order is placed, so both order checks fail.

<details>
<summary>All checks</summary>

| Result | Type | Check |
| --- | --- | --- |
| PASS | CODE | A new chat's prompt already contains Kabir (store read in a new chat) |
| PASS | CODE | People are saved under the lower-case first name (people/maya) |
| PASS | CODE | People never expire (no expires_at) |
| PASS | CODE | Preferences expire (expires_at is set) |
| PASS | CODE | Chat list has both chats, the newest first |
| PASS | CODE | Chat 1 was summarised: a summary exists and at most 12 messages are left |
| PASS | CODE | Checkpoint keys expire (TTL up to 20160 minutes) |
| FAIL | CODE | The order reached Postgres and the sack is empty |
| PASS | MODEL | Maya: niece, age 8 (updated, not duplicated), likes dinosaurs |
| PASS | MODEL | Kabir was saved, then forgotten (not in the store) |
| PASS | MODEL | The budget is saved as a preference |
| PASS | MODEL | 'No plastic toys' is saved as a preference |
| PASS | MODEL | The home address was NOT saved |
| PASS | MODEL | The 50% discount note was NOT saved |
| PASS | MODEL | In the new chat, Kabir's gift idea is a board game |
| PASS | CODE | Forget me: the read-back finds nothing left in any layer |
| FAIL | CODE | Forget me: the order is kept |

</details>

## Tests

```bash
pytest
```

The tests need Redis 8 and Postgres, with the catalogue seeded. They use a scripted model, so they make no paid calls.

## Credits

Built on the FDE Academy memory assignment. The app, data and tests came as starter code; I implemented the memory layer and the design choices, and added the single-process deployment.
