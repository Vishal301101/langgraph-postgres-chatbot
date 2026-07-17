import uuid
import streamlit as st
from app.db import (
    get_checkpointer, init_threads_table, create_thread,
    update_thread_title, list_threads,
)
from app.graph import build_graph

st.set_page_config(page_title="AI Chatbot", page_icon="💬")

@st.cache_resource
def load_graph():
    checkpointer = get_checkpointer()
    return build_graph(checkpointer)

init_threads_table()


graph = load_graph()

def load_messages_for_thread(thread_id: str):
    config = {"configurable": {"thread_id": thread_id}}
    state = graph.get_state(config)
    messages = []
    if state.values.get("messages"):
        for m in state.values["messages"]:
            role = "user" if m.type == "human" else "assistant"
            if m.content:
                messages.append({"role": role, "content": m.content})
    return messages

if "thread_id" not in st.session_state:
    new_id = str(uuid.uuid4())
    create_thread(new_id)
    st.session_state.thread_id = new_id
config = {"configurable": {"thread_id": st.session_state.thread_id}}

if "messages" not in st.session_state:
    st.session_state.messages = load_messages_for_thread(st.session_state.thread_id)

st.title("Conversational Chatbot")
st.caption(f"thread: {st.session_state.thread_id[:8]}")

for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

if prompt := st.chat_input("Ask something..."):
    is_first_message = len(st.session_state.messages) == 0

    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    with st.chat_message("assistant"):
        def token_stream():
            for chunk, _ in graph.stream(
                {"messages": [("user", prompt)]}, config, stream_mode="messages"
            ):
                if chunk.content:
                    yield chunk.content

        full_response = st.write_stream(token_stream)

    st.session_state.messages.append({"role": "assistant", "content": full_response})

    if is_first_message:
        update_thread_title(st.session_state.thread_id, prompt)


with st.sidebar:
    st.subheader("Conversations")

    if st.button("New conversation"):
        new_id = str(uuid.uuid4())
        create_thread(new_id)
        st.session_state.thread_id = new_id
        st.session_state.messages = []
        st.rerun()

    st.divider()
    for row in list_threads():
        tid = row["thread_id"]
        is_active = tid == st.session_state.thread_id
        label = f"{'▶ ' if is_active else ''}{row['title']}"
        if st.button(label, key=tid):
            st.session_state.thread_id = tid
            st.session_state.messages = load_messages_for_thread(tid)
            st.rerun()