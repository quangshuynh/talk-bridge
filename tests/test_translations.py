from types import SimpleNamespace
from unittest.mock import MagicMock, Mock, call

import pytest

import talk_bridge


@pytest.mark.parametrize("source,other,name", [("vi", "zh-cn", "Chinese"), ("zh-cn", "vi", "Vietnamese")])
@pytest.mark.parametrize("fail_other,fail_english", [(False, False), (False, True), (True, False), (True, True)])
def test_translations_are_independent(monkeypatch, source, other, name, fail_other, fail_english):
    recognizer = Mock()
    recognizer.recognize_google.return_value = "hello 7"
    translator = Mock()
    translator.translate.side_effect = [
        RuntimeError("first") if fail_other else SimpleNamespace(text="other result"),
        RuntimeError("second") if fail_english else SimpleNamespace(text="English result"),
    ]
    monkeypatch.setattr(talk_bridge.sr, "Microphone", MagicMock())
    monkeypatch.setattr(talk_bridge, "recognizer", recognizer)
    monkeypatch.setattr(talk_bridge, "translator", translator)

    app = talk_bridge.TalkBridgeApp.__new__(talk_bridge.TalkBridgeApp)
    app.status_var = Mock()
    app.viet_button, app.chinese_button = Mock(), Mock()
    app._show_error = Mock()
    app.after = lambda delay, callback: callback()
    original, translated, english = Mock(), Mock(), Mock()
    app._record_and_translate("vi-VN" if source == "vi" else "zh-CN", source, other,
                              original, translated, english, "Vietnamese" if source == "vi" else "Chinese")

    plain, display = talk_bridge.prepare_number_text("hello 7", source)
    original.insert.assert_called_once_with("end", display + "\n")
    assert translator.translate.call_args_list == [call(plain, src=source, dest=other),
                                                   call(plain, src=source, dest="en")]
    for widget, failed, result in [(translated, fail_other, "other result"), (english, fail_english, "English result")]:
        if failed:
            widget.insert.assert_not_called()
        else:
            widget.insert.assert_called_once_with("end", result + "\n")

    status = app.status_var.set.call_args.args[0]
    assert (name in status) == fail_other
    assert ("English" in status) == fail_english
    assert (status == "Ready.") == (not fail_other and not fail_english)
    assert app._show_error.call_count == int(fail_other or fail_english)
    app.viet_button.configure.assert_called_with(state="normal")
    app.chinese_button.configure.assert_called_with(state="normal")
