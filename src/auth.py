"""Google sign-in, using Streamlit's built-in login."""
import hashlib

import streamlit as st


def auth_configured():
    try:
        return "auth" in st.secrets
    except FileNotFoundError:
        return False


def require_login():
    """Stop the page until the visitor signs in. Skipped if not set up."""
    if not auth_configured() or st.user.is_logged_in:
        return
    st.title("◈ DeadStock Detective")
    st.write("Sign in to find dead stock and plan its recovery.")
    st.button("Sign in with Google", type="primary", on_click=st.login)
    st.stop()


def show_account():
    if not auth_configured():
        st.sidebar.warning("Google sign-in is not set up. This app is open to everyone.")
        return
    st.sidebar.caption(f"Signed in as {st.user.get('email', 'Google user')}")
    st.sidebar.button("Log out", on_click=st.logout, use_container_width=True)


def scoped_dataset_id(dataset_id):
    """Give each signed-in user a private set of Action Tracker tasks."""
    if not auth_configured() or not st.user.is_logged_in:
        return dataset_id
    owner = hashlib.sha256(st.user["sub"].encode()).hexdigest()[:16]
    return f"{owner}:{dataset_id}"
