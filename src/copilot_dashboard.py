
import hashlib
import os

import pandas as pd
import streamlit as st

from src.ai_copilot import (
    build_business_context,
    answer_local,
    answer_gemini
)


QUESTIONS = [
    "Summarize my inventory performance.",
    "Which stores have the most capital at risk?",
    "Which products should I prioritize?",
    "Show me the best transfer opportunities.",
    "What are my critical inventory warnings?",
    "Explain my AI inactivity predictions.",
    "Analyze my ABC-XYZ inventory segments.",
    "How can I recover tied-up capital?"
]


def show_copilot_dashboard(df):

    st.title("AI Inventory Copilot")

    st.caption(
        "Your intelligent assistant for inventory "
        "investigation, financial analysis and "
        "business decision support."
    )

    if df.empty:

        st.warning(
            "No inventory matches your filters."
        )

        return

    context = build_business_context(df)

    # Reset conversation when active data changes.

    signature = hashlib.sha256(
        pd.util.hash_pandas_object(
            df,
            index=True
        ).values.tobytes()
    ).hexdigest()

    if (
        st.session_state.get(
            "copilot_data_signature"
        ) != signature
    ):

        st.session_state[
            "copilot_messages"
        ] = []

        st.session_state[
            "copilot_data_signature"
        ] = signature

    if "copilot_messages" not in st.session_state:

        st.session_state[
            "copilot_messages"
        ] = []

    # ==========================================
    # INVENTORY CONTEXT
    # ==========================================

    a, b, c = st.columns(3)

    a.metric(
        "Inventory Records",
        f"{context['inventory_records']:,}"
    )

    b.metric(
        "Capital at Risk",
        f"{context['capital_at_risk']:,.2f}"
    )

    c.metric(
        "Transfer Opportunities",
        f"{context['transfer_opportunities']:,}"
    )

    st.divider()

    # ==========================================
    # ASSISTANT CONFIGURATION
    # ==========================================

    with st.expander(
        "Copilot Configuration",
        expanded=True
    ):

        mode = st.radio(
            "Intelligence Mode",
            [
                "Local Intelligence",
                "Gemini AI"
            ],
            horizontal=True,
            key="copilot_mode"
        )

        api_key = ""
        model_name = "gemini-2.5-flash"
        consent = False

        if mode == "Gemini AI":

            api_key = st.text_input(
                "Gemini API Key",
                type="password",
                key="copilot_api_key"
            )

            # A key set on the server is used without being shown to visitors.
            api_key = api_key or os.getenv("GEMINI_API_KEY", "")

            model_name = st.text_input(
                "Gemini Model",
                value="gemini-2.5-flash",
                key="copilot_model"
            )

            st.markdown(
                "[Get a Gemini API key]"
                "(https://aistudio.google.com/apikey)"
            )

            st.warning(
                "Gemini mode sends calculated "
                "inventory summaries, selected "
                "product/store IDs, your question "
                "and recent conversation to Google."
            )

            consent = st.checkbox(
                "I authorize sending this inventory "
                "context to Gemini.",
                key="copilot_consent"
            )

        else:

            st.success(
                "Local Intelligence Active — "
                "No API key required."
            )

            st.caption(
                "Answers are generated using "
                "actual inventory calculations "
                "and supported question categories."
            )

    # ==========================================
    # SUGGESTED QUESTIONS
    # ==========================================

    st.subheader("Suggested Business Questions")

    selected_question = None

    left, right = st.columns(2)

    for index, question in enumerate(QUESTIONS):

        column = (
            left if index % 2 == 0
            else right
        )

        if column.button(
            question,
            key=f"copilot_question_{index}",
            use_container_width=True
        ):

            selected_question = question

    if st.button(
        "Clear Conversation",
        key="copilot_clear"
    ):

        st.session_state[
            "copilot_messages"
        ] = []

        st.rerun()

    st.divider()

    # ==========================================
    # CHAT INTERFACE
    # ==========================================

    st.subheader("Inventory Intelligence Chat")

    if not st.session_state[
        "copilot_messages"
    ]:

        with st.chat_message("assistant"):

            st.markdown(
                "Hello! I am your **DeadStock "
                "Detective Inventory Copilot**."
            )

            st.write(
                "I can help investigate inventory "
                "risk, financial exposure, store "
                "transfers, early warnings and "
                "recovery opportunities."
            )

            st.write(
                "Select a suggested question or "
                "type your own question below."
            )

    for message in st.session_state[
        "copilot_messages"
    ]:

        with st.chat_message(
            message["role"]
        ):

            st.markdown(
                message["content"]
            )

    typed_question = st.chat_input(
        "Ask about your inventory..."
    )

    question = (
        typed_question or selected_question
    )

    if question:

        history = list(
            st.session_state[
                "copilot_messages"
            ]
        )

        st.session_state[
            "copilot_messages"
        ].append({
            "role": "user",
            "content": question
        })

        with st.chat_message("user"):

            st.markdown(question)

        with st.chat_message("assistant"):

            with st.spinner(
                "Analyzing inventory intelligence..."
            ):

                try:

                    if (
                        mode == "Gemini AI"
                        and api_key
                        and consent
                    ):

                        try:

                            response = answer_gemini(
                                question,
                                context,
                                api_key,
                                model_name,
                                history
                            )

                            response = (
                                "**Gemini AI response**\n\n"
                                + response
                            )

                        except Exception:

                            response = (
                                "**Gemini unavailable. "
                                "Local fallback active.**"
                                "\n\n"
                                + answer_local(
                                    question,
                                    df,
                                    context
                                )
                            )

                    else:

                        response = answer_local(
                            question,
                            df,
                            context
                        )

                        if mode == "Gemini AI":

                            response = (
                                "**Local fallback:** "
                                "Gemini requires an API "
                                "key and authorization."
                                "\n\n"
                                + response
                            )

                except Exception as error:

                    response = (
                        "Unable to complete this "
                        "inventory investigation: "
                        + str(error)
                    )

                st.markdown(response)

        st.session_state[
            "copilot_messages"
        ].append({
            "role": "assistant",
            "content": response
        })

    # ==========================================
    # CONVERSATION EXPORT
    # ==========================================

    if st.session_state[
        "copilot_messages"
    ]:

        conversation = "\n\n".join(
            (
                message["role"].upper()
                + ":\n"
                + message["content"]
            )
            for message in st.session_state[
                "copilot_messages"
            ]
        )

        st.download_button(
            "Download Conversation",
            conversation,
            file_name="inventory_copilot_report.txt",
            mime="text/plain",
            key="copilot_download"
        )

    st.caption(
        "The Copilot analyzes the currently "
        "filtered inventory snapshot. Its answers "
        "support management decisions but do not "
        "automatically execute business actions."
    )
