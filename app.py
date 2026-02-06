import os
import streamlit as st
import pandas as pd

from agent.agent import run_agent_turn
from agent.db import ensure_db, get_table_stats, get_sample_queries, run_readonly_query

st.set_page_config(page_title="Data Insights App", layout="wide")

DB_PATH = os.getenv("DB_PATH", "data/app.db")
ensure_db(DB_PATH)

if "conversation" not in st.session_state:
    st.session_state.conversation = []  # only user/assistant messages (agent.py enforces)
if "messages" not in st.session_state:
    st.session_state.messages = []
if "last_user_text" not in st.session_state:
    st.session_state.last_user_text = None  # rerun guard

left, right = st.columns([2, 1], gap="large")

with right:
    st.subheader("Business panel")
    stats = get_table_stats(DB_PATH)
    st.metric("Tables", len(stats["tables"]))
    st.metric("Total rows", stats["total_rows"])

    with st.expander("Tables & row counts", expanded=True):
        st.dataframe(
            pd.DataFrame(stats["tables"]),
            width="stretch",   # ✅ replaces use_container_width
            hide_index=True
        )

    with st.expander("Sample queries"):
        for q in get_sample_queries():
            st.code(q, language="sql")

    with st.expander("Quick charts", expanded=True):
        df_status = run_readonly_query(
            DB_PATH,
            "SELECT status, COUNT(*) AS cnt FROM orders GROUP BY status ORDER BY cnt DESC;"
        )
        st.write("Orders by status")
        st.bar_chart(df_status.set_index("status"))

        df_rev = run_readonly_query(
            DB_PATH,
            "SELECT order_date as day, ROUND(SUM(total_amount), 2) AS revenue "
            "FROM orders GROUP BY order_date ORDER BY order_date ASC LIMIT 30;"
        )
        st.write("Revenue (last 30 days)")
        st.line_chart(df_rev.set_index("day"))

with left:
    st.title("Data Insights App")
    st.caption("Ask questions about the database. The agent will use tools to query data safely (SELECT-only).")

    for m in st.session_state.messages:
        with st.chat_message(m["role"]):
            st.markdown(m["content"])

    user_text = st.chat_input("Ask about sales, customers, orders, trends… (e.g., 'Top 5 products by revenue')")

    if user_text:
        # ✅ Rerun guard: don’t process the exact same input twice
        if st.session_state.last_user_text == user_text:
            st.stop()
        st.session_state.last_user_text = user_text

        st.session_state.messages.append({"role": "user", "content": user_text})
        with st.chat_message("user"):
            st.markdown(user_text)

        assistant_text, logs = run_agent_turn(
            user_text=user_text,
            db_path=DB_PATH,
            conversation=st.session_state.conversation,
        )

        print("\n=== AGENT LOGS ===")
        for line in logs:
            print(line)
        print("=== END LOGS ===\n")

        st.session_state.messages.append({"role": "assistant", "content": assistant_text})
        with st.chat_message("assistant"):
            st.markdown(assistant_text)

        with st.expander("Debug logs (for demo)", expanded=False):
            st.code("\n".join(logs))
