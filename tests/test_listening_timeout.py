from unittest.mock import MagicMock, Mock

import talk_bridge


def test_listening_timeout_allows_immediate_retry(monkeypatch):
    microphone = MagicMock()
    recognizer = Mock()
    recognizer.listen.side_effect = talk_bridge.sr.WaitTimeoutError()
    translator = Mock()
    monkeypatch.setattr(talk_bridge.sr, "Microphone", microphone)
    monkeypatch.setattr(talk_bridge, "recognizer", recognizer)
    monkeypatch.setattr(talk_bridge, "translator", translator)

    # Use the real status and button callbacks without initializing Tk.
    app = talk_bridge.TalkBridgeApp.__new__(talk_bridge.TalkBridgeApp)
    app.status_var = Mock()
    app.viet_button = Mock()
    app.chinese_button = Mock()
    callbacks = []
    app.after = lambda delay, callback: callbacks.append(callback)
    app._show_error = Mock()

    app._record_and_translate("vi-VN", "vi", "zh-cn", Mock(), Mock(), Mock(), "Vietnamese")
    for callback in callbacks:
        callback()

    recognizer.listen.assert_called_once()
    app.status_var.set.assert_called_with("Listening timed out. Try again.")
    app.viet_button.configure.assert_called_with(state="normal")
    app.chinese_button.configure.assert_called_with(state="normal")
    app._show_error.assert_not_called()
    recognizer.recognize_google.assert_not_called()
    translator.translate.assert_not_called()
