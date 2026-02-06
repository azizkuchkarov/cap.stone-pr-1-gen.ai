<<<<<<< HEAD
# Data Insights App (Streamlit + Python Agent + Function Calling)

A chat-based **Data Insights App** that queries a database safely using **tool/function calling**.

## Links (fill for submission)
- GitHub repo: <YOUR_GITHUB_LINK>
- Hosted HF Space: <YOUR_HF_SPACE_LINK>

## Requirements checklist
- ✅ Python agent + OpenAI Responses API tool calling
- ✅ Streamlit UI
- ✅ SQLite DB seeded with 800 rows (500+ required)
- ✅ Agent does NOT see full DB (only schema + query previews)
- ✅ Console logs for tool calls
- ✅ Support ticket tool (GitHub Issues)
- ✅ Safety guardrails: SELECT-only SQL

## Run locally
```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
```

Set env vars:
- OPENAI_API_KEY (required)
- OPENAI_MODEL (optional, default gpt-4.1)
- GITHUB_TOKEN, GITHUB_REPO (optional, for support tickets)

Start:
```bash
streamlit run app.py
```

## Hugging Face Spaces
Create a Space (SDK: Streamlit) and push this repo. Add Space Secrets:
- OPENAI_API_KEY
- (optional) GITHUB_TOKEN, GITHUB_REPO

## Screenshots (required)
Put real screenshots into ./screenshots and reference them in README:
- 01_home.png
- 02_query.png
- 03_chart.png
- 04_ticket.png

## Safety
SQL is restricted to SELECT / WITH...SELECT and blocks DDL/DML keywords.
See: agent/safety.py
=======
---
title: Streamlit
emoji: 👁
colorFrom: blue
colorTo: gray
sdk: docker
pinned: false
---

Check out the configuration reference at https://huggingface.co/docs/hub/spaces-config-reference
>>>>>>> 16a47b9 (initial commit)
