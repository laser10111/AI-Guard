"""Local desktop regression. Real Tk on Windows, response parsing on all platforms."""
import asyncio
import sys
from unittest.mock import patch
from uuid import uuid4

import httpx
import pytest


def test_response_errors():
    from edge_demo import csrf
    request = httpx.Request("GET", "https://127.0.0.1/login")
    with pytest.raises(httpx.HTTPStatusError):
        csrf(httpx.Response(503, request=request))
    with pytest.raises(ValueError):
        csrf(httpx.Response(200, request=request, text="missing"))


@pytest.mark.skipif(sys.platform != "win32", reason="Native Windows desktop only")
def test_desktop_recovery_delivery_and_fail_closed(tmp_path):
    import tkinter as tk

    from edge_demo import Demo

    root = tk.Tk()
    root.withdraw()
    try:
        with asyncio.Runner() as loop:
            demo = Demo(root, tmp_path/"edge.db", loop)
            try:
                demo.user.invoke()
                demo.login()
                assert demo.profile[0] == "student"
                demo.switch_journal()
                assert not demo.monitoring
                demo.generate_backup()
                backup = demo.visible_code.get()
                assert backup and demo.cloud.state.ledger.summary()[0]["backup_code_issued"] == 1
                demo.hide_backup()
                demo.logout()
                demo.open_reset()
                demo.backup.set(backup)
                demo.username.set("student")
                demo.new_password.set("synthetic-demo-123")
                demo.confirm.set(demo.new_password.get())
                demo.change_password()
                assert demo.cloud.state.ledger.summary()[0]["password_reset_success"] == 1
                demo.admin.invoke()
                demo.login()
                with demo.store.connect() as db:
                    target = str(uuid4())
                    for _ in range(5):
                        demo.store.emit(db, "login_failure", target, peer="synthetic")
                demo.switch_journal()
                assert "Alerty" in demo.alert_button.cget("text")
                demo.alert_button.invoke()
                assert demo.show_alerts
                texts = []

                def collect(widget):
                    if isinstance(widget, tk.Label):
                        texts.append(widget.cget("text"))
                    for child in widget.winfo_children():
                        collect(child)

                collect(demo.ledger)
                assert "Jedno konto" in texts and all(target not in line for line in texts)
                demo.toggle()
                assert demo.monitoring and demo.profile[0] == "admin"
                with patch.object(demo.store, "session_user", return_value=None), patch.object(
                        demo.cloud.state.ledger, "recent_alerts", side_effect=AssertionError):
                    demo.journal()
                assert not demo.monitoring
                texts.clear()
                collect(demo.ledger)
                assert "Jedno konto" not in texts
                demo.logout()
                texts.clear()
                collect(demo.ledger)
                assert "Jedno konto" not in texts and not demo.monitoring
                demo.admin.invoke()
                with patch.object(demo.client, "get", side_effect=httpx.ConnectError("lab")):
                    demo.login()
                assert demo.profile is None and not demo.client.cookies
                assert not demo.secret.get() and demo.notice[1] == "bad"
            finally:
                loop.run(demo.client.aclose())
    finally:
        root.destroy()
