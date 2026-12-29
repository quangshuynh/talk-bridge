import threading
import tkinter as tk
from tkinter import scrolledtext, messagebox, scrolledtext

import speech_recognition as sr
from googletrans import Translator

from number_text import prepare_number_text


recognizer = sr.Recognizer()
translator = Translator()




class TalkBridgeApp(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title("Talk Bridge")
        self.geometry("1500x600")
        self.minsize(800, 500)
        self.configure(padx=10, pady=10)

        self.status_var = tk.StringVar()
        self.status_var.set("Click a button and speak near the microphone.")

        self.viet_button: tk.Button | None = None
        self.chinese_button: tk.Button | None = None

        self.viet_original: scrolledtext.ScrolledText | None = None
        self.viet_to_chinese: scrolledtext.ScrolledText | None = None
        self.viet_to_english: scrolledtext.ScrolledText | None = None

        self.chinese_original: scrolledtext.ScrolledText | None = None
        self.chinese_to_viet: scrolledtext.ScrolledText | None = None
        self.chinese_to_english: scrolledtext.ScrolledText | None = None

        self._build_ui()

    def _build_ui(self) -> None:
        status_label = tk.Label(self, textvariable=self.status_var, fg="blue")
        status_label.pack(anchor="w", pady=(0, 10))

        container = tk.Frame(self)
        container.pack(fill="both", expand=True)

        viet_frame = tk.LabelFrame(container, text="Vietnamese speaker")
        viet_frame.pack(side="left", fill="both", expand=True, padx=(0, 5))

        self.viet_original = scrolledtext.ScrolledText(viet_frame, height=5, wrap="word")
        self.viet_original.pack(fill="both", expand=False, padx=5, pady=(5, 0))

        self.viet_to_chinese = scrolledtext.ScrolledText(viet_frame, height=5, wrap="word")
        self.viet_to_chinese.pack(fill="both", expand=False, padx=5, pady=(5, 0))

        self.viet_to_english = scrolledtext.ScrolledText(viet_frame, height=5, wrap="word")
        self.viet_to_english.pack(fill="both", expand=True, padx=5, pady=(5, 5))

        self.viet_button = tk.Button(viet_frame, text="Speak Vietnamese", command=self.start_vietnamese)
        self.viet_button.pack(pady=(0, 5))

        chinese_frame = tk.LabelFrame(container, text="Chinese speaker")
        chinese_frame.pack(side="left", fill="both", expand=True, padx=(5, 0))

        self.chinese_original = scrolledtext.ScrolledText(chinese_frame, height=5, wrap="word")
        self.chinese_original.pack(fill="both", expand=False, padx=5, pady=(5, 0))

        self.chinese_to_viet = scrolledtext.ScrolledText(chinese_frame, height=5, wrap="word")
        self.chinese_to_viet.pack(fill="both", expand=False, padx=5, pady=(5, 0))

        self.chinese_to_english = scrolledtext.ScrolledText(chinese_frame, height=5, wrap="word")
        self.chinese_to_english.pack(fill="both", expand=True, padx=5, pady=(5, 5))

        self.chinese_button = tk.Button(chinese_frame, text="Speak Chinese", command=self.start_chinese)
        self.chinese_button.pack(pady=(0, 5))

        clear_button = tk.Button(self, text="Clear All", command=self._clear_all)
        clear_button.pack(pady=(5, 0))

    def _clear_all(self) -> None:
        for widget in (
            self.viet_original,
            self.viet_to_chinese,
            self.viet_to_english,
            self.chinese_original,
            self.chinese_to_viet,
            self.chinese_to_english,
        ):
            if widget is not None:
                widget.delete("1.0", "end")

    def start_vietnamese(self) -> None:
        self._start_recording(
            recognizer_language="vi-VN",
            source_language="vi",
            other_language="zh-cn",
            original_widget=self.viet_original,
            other_widget=self.viet_to_chinese,
            english_widget=self.viet_to_english,
            label="Vietnamese",
        )

    def start_chinese(self) -> None:
        self._start_recording(
            recognizer_language="zh-CN",
            source_language="zh-cn",
            other_language="vi",
            original_widget=self.chinese_original,
            other_widget=self.chinese_to_viet,
            english_widget=self.chinese_to_english,
            label="Chinese",
        )

    def _start_recording(
        self,
        recognizer_language: str,
        source_language: str,
        other_language: str,
        original_widget: scrolledtext.ScrolledText | None,
        other_widget: scrolledtext.ScrolledText | None,
        english_widget: scrolledtext.ScrolledText | None,
        label: str,
    ) -> None:
        if original_widget is None or other_widget is None or english_widget is None:
            return

        self._disable_buttons()
        thread = threading.Thread(
            target=self._record_and_translate,
            args=(
                recognizer_language,
                source_language,
                other_language,
                original_widget,
                other_widget,
                english_widget,
                label,
            ),
            daemon=True,
        )
        thread.start()

    def _record_and_translate(
        self,
        recognizer_language: str,
        source_language: str,
        other_language: str,
        original_widget: scrolledtext.ScrolledText,
        other_widget: scrolledtext.ScrolledText,
        english_widget: scrolledtext.ScrolledText,
        label: str,
    ) -> None:
        try:
            self._set_status(f"Listening for {label} speech...")
            try:
                with sr.Microphone() as source:
                    recognizer.adjust_for_ambient_noise(source, duration=0.5)
                    audio = recognizer.listen(source, timeout=5, phrase_time_limit=10)
            except OSError as exc:
                self._set_status("No microphone found.")
                self._show_error("Microphone error", str(exc))
                return
            except sr.WaitTimeoutError:
                self._set_status("Listening timed out. Try again.")
                return

            self._set_status("Recognizing speech...")
            try:
                text = recognizer.recognize_google(audio, language=recognizer_language)
            except sr.UnknownValueError:
                self._set_status("Could not understand the audio.")
                return
            except sr.RequestError as exc:
                self._set_status("Speech service error.")
                self._show_error("Speech recognition error", str(exc))
                return

            plain_text, display_text = prepare_number_text(text, source_language)
            self._append_text(original_widget, display_text)

            self._set_status("Translating...")
            other_name = "Chinese" if other_language == "zh-cn" else "Vietnamese"
            failures = {}
            for language, name, widget in (
                (other_language, other_name, other_widget),
                ("en", "English", english_widget),
            ):
                try:
                    translation = translator.translate(plain_text, src=source_language, dest=language).text
                except Exception as exc:
                    failures[name] = str(exc)
                else:
                    self._append_text(widget, translation)

            if failures:
                self._set_status(f"Translation failed for {' and '.join(failures)}.")
                details = "\n".join(f"{name}: {error}" for name, error in failures.items())
                self._show_error("Translation error", details)
            else:
                self._set_status("Ready.")
        finally:
            self._enable_buttons()

    def _set_status(self, message: str) -> None:
        def update() -> None:
            self.status_var.set(message)

        self.after(0, update)

    def _append_text(self, widget: scrolledtext.ScrolledText, text: str) -> None:
        def update() -> None:
            widget.insert("end", text + "\n")
            widget.see("end")

        self.after(0, update)

    def _disable_buttons(self) -> None:
        def update() -> None:
            if self.viet_button is not None:
                self.viet_button.configure(state="disabled")
            if self.chinese_button is not None:
                self.chinese_button.configure(state="disabled")

        self.after(0, update)

    def _enable_buttons(self) -> None:
        def update() -> None:
            if self.viet_button is not None:
                self.viet_button.configure(state="normal")
            if self.chinese_button is not None:
                self.chinese_button.configure(state="normal")

        self.after(0, update)

    def _show_error(self, title: str, message: str) -> None:
        def show() -> None:
            messagebox.showerror(title, message)

        self.after(0, show)


def main() -> None:
    app = TalkBridgeApp()
    app.mainloop()


if __name__ == "__main__":
    main()

