"""Play / stop / seek preview of an audio file (tk AudioPreviewPlayer).

numpy, soundfile and sounddevice (the `audio` extra) are imported lazily:
without them the widget still builds, disabled, with a dim explanation.
"""

from __future__ import annotations

import importlib
import logging
import threading
from pathlib import Path
from typing import Any

from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtWidgets import QGroupBox, QHBoxLayout, QLabel, QPushButton, QSlider, QVBoxLayout, QWidget

from ..theme import SPACE_SM, SPACE_XS, set_role

logger = logging.getLogger(__name__)

_CLOCK_MS = 250


class AudioPreviewPlayer(QGroupBox):
    """Titled group with Play / Stop, a seek slider, time and status lines.

    `load_audio(path)` returns False (and shows why) when the file cannot be
    read. `play()` raises RuntimeError when the backend or audio is missing,
    like the tk widget; the Play button shows the reason instead.
    """

    def __init__(self, title: str = "Preview player", parent: QWidget | None = None) -> None:
        super().__init__(title, parent)

        self._np: Any = None
        self._sf: Any = None
        self._sd: Any = None
        self._backend_available = False
        self._missing: list[str] = []
        self._player_audio: Any = None
        self._player_sample_rate = 0
        self._player_total_frames = 0
        self._player_frame_pos = 0
        self._player_duration_seconds = 0.0
        self._player_stream: Any = None
        self._is_dragging_seek = False
        self._player_state_lock = threading.Lock()
        self._loaded_path = ""

        self._clock = QTimer(self)
        self._clock.setInterval(_CLOCK_MS)
        self._clock.timeout.connect(self._tick)

        self._build_widgets()
        self._init_backend()

    # ── Construction ─────────────────────────────────────────────────────
    def _build_widgets(self) -> None:
        layout = QVBoxLayout(self)
        layout.setSpacing(SPACE_XS)

        controls = QHBoxLayout()
        controls.setSpacing(SPACE_SM)
        self.play_btn = QPushButton("Play")
        self.play_btn.clicked.connect(self._on_play_clicked)
        self.stop_btn = QPushButton("Stop")
        self.stop_btn.clicked.connect(self.stop)
        controls.addWidget(self.play_btn)
        controls.addWidget(self.stop_btn)
        controls.addStretch(1)
        layout.addLayout(controls)

        self.seek_slider = QSlider(Qt.Orientation.Horizontal)
        self.seek_slider.setRange(0, 1000)
        self.seek_slider.sliderPressed.connect(self._on_seek_press)
        self.seek_slider.sliderReleased.connect(self._on_seek_release)
        layout.addSpacing(SPACE_XS)
        layout.addWidget(self.seek_slider)

        self.time_label = QLabel("00:00 / 00:00")
        set_role(self.time_label, "dim")
        self.time_label.setAlignment(Qt.AlignmentFlag.AlignRight)
        layout.addWidget(self.time_label)

        self.status_label = QLabel("No audio loaded.")
        set_role(self.status_label, "dim")
        self.status_label.setWordWrap(True)
        layout.addWidget(self.status_label)
        layout.addStretch(1)

    def _init_backend(self) -> None:
        modules = {}
        for name in ("numpy", "soundfile", "sounddevice"):
            try:
                modules[name] = importlib.import_module(name)
            except Exception:  # ImportError, or OSError when PortAudio/libsndfile is missing
                self._missing.append(name)
        self._np = modules.get("numpy")
        self._sf = modules.get("soundfile")
        self._sd = modules.get("sounddevice")
        self._backend_available = not self._missing
        if not self._backend_available:
            self.status_label.setText(self._unavailable_message())
            for widget in (self.play_btn, self.stop_btn, self.seek_slider):
                widget.setEnabled(False)

    def _unavailable_message(self) -> str:
        return (
            f"Audio preview unavailable (missing: {', '.join(self._missing)}). "
            "Install the 'audio' extra."
        )

    @property
    def available(self) -> bool:
        """True when numpy, soundfile and sounddevice could be imported."""
        return self._backend_available

    @property
    def status(self) -> str:
        return self.status_label.text()

    # ── Public API ───────────────────────────────────────────────────────
    def load_audio(self, file_path: str | Path) -> bool:
        source_path = Path(file_path)
        if not self._backend_available:
            self.status_label.setText(self._unavailable_message())
            return False
        try:
            audio, sample_rate = self._sf.read(str(source_path), always_2d=False, dtype="float32")
        except Exception:
            logger.exception("Failed to read preview audio: %s", source_path)
            self.status_label.setText(f"Failed to load preview audio: {source_path.name}")
            return False

        if audio.size == 0:
            self.status_label.setText("Audio file is empty.")
            return False

        work = self._np.asarray(audio, dtype=self._np.float32)
        if work.ndim == 1:
            work = self._np.expand_dims(work, axis=1)

        self.stop()
        self._player_audio = work
        self._player_sample_rate = int(sample_rate)
        self._player_total_frames = int(work.shape[0])
        self._player_duration_seconds = (
            float(self._player_total_frames) / float(self._player_sample_rate)
            if self._player_sample_rate > 0
            else 0.0
        )
        self._player_frame_pos = 0
        self._loaded_path = str(source_path)

        self._set_seek_position(0.0)
        self._update_time_label(0.0)
        self.status_label.setText(f"Loaded: {source_path.name}")
        return True

    def play_selected(self) -> None:
        self.play(0.0)

    def play(self, start_seconds: float = 0.0) -> None:
        if not self._backend_available or self._sd is None:
            raise RuntimeError("sounddevice is not available for local preview")
        if self._player_audio is None or self._player_sample_rate <= 0:
            raise RuntimeError("No audio loaded for preview")

        self._stop_preview_stream()

        start_frame = int(round(max(0.0, start_seconds) * self._player_sample_rate))
        start_frame = max(0, min(start_frame, self._player_total_frames))
        with self._player_state_lock:
            self._player_frame_pos = start_frame

        channels = int(self._player_audio.shape[1])
        self._player_stream = self._sd.OutputStream(
            samplerate=self._player_sample_rate,
            channels=channels,
            dtype="float32",
            callback=self._audio_stream_callback,
        )
        self._player_stream.start()
        self.status_label.setText(
            f"Playing: {Path(self._loaded_path).name if self._loaded_path else 'preview'}"
        )
        self._clock.start()
        self._tick()

    def stop(self) -> None:
        self._stop_preview_stream()
        self._clock.stop()
        self._player_frame_pos = 0
        self._set_seek_position(0.0)
        self._update_time_label(0.0)
        if not self._backend_available:
            return
        if self._loaded_path:
            self.status_label.setText(f"Loaded: {Path(self._loaded_path).name}")
        else:
            self.status_label.setText("No audio loaded.")

    def seek_to(self, target_seconds: float) -> None:
        if self._player_audio is None or self._player_sample_rate <= 0:
            return

        target_frame = int(round(max(0.0, target_seconds) * self._player_sample_rate))
        target_frame = max(0, min(target_frame, self._player_total_frames))
        with self._player_state_lock:
            self._player_frame_pos = target_frame

    # ── Internals ────────────────────────────────────────────────────────
    def _on_play_clicked(self) -> None:
        try:
            self.play_selected()
        except RuntimeError as exc:
            self.status_label.setText(str(exc))

    def _seconds_per_step(self) -> float:
        return max(1.0, self._player_duration_seconds) / self.seek_slider.maximum()

    def _set_seek_position(self, seconds: float) -> None:
        self.seek_slider.blockSignals(True)
        self.seek_slider.setValue(int(round(max(0.0, seconds) / self._seconds_per_step())))
        self.seek_slider.blockSignals(False)

    def _update_time_label(self, current_seconds: float) -> None:
        current = self._format_timestamp(current_seconds)
        total = self._format_timestamp(self._player_duration_seconds)
        self.time_label.setText(f"{current} / {total}")

    @staticmethod
    def _format_timestamp(seconds: float) -> str:
        safe = max(0, int(round(seconds)))
        return f"{safe // 60:02d}:{safe % 60:02d}"

    def _tick(self) -> None:
        with self._player_state_lock:
            current = (
                self._player_frame_pos / float(self._player_sample_rate)
                if self._player_sample_rate > 0
                else 0.0
            )
        current = max(0.0, min(current, max(self._player_duration_seconds, 0.0)))
        if not self._is_dragging_seek:
            self._set_seek_position(current)
            self._update_time_label(current)
        if not self._is_preview_stream_active():
            self._clock.stop()

    def _on_seek_press(self) -> None:
        self._is_dragging_seek = True

    def _on_seek_release(self) -> None:
        self._is_dragging_seek = False
        self.seek_to(self.seek_slider.value() * self._seconds_per_step())

    def _audio_stream_callback(self, outdata, frames, _time, _status) -> None:
        # Runs on the PortAudio thread: only touches the frame position under the lock.
        if self._player_audio is None:
            outdata.fill(0)
            raise self._sd.CallbackStop()

        with self._player_state_lock:
            start = self._player_frame_pos
            end = min(start + frames, self._player_total_frames)
            chunk = self._player_audio[start:end]
            self._player_frame_pos = end

        outdata.fill(0)
        if len(chunk) > 0:
            outdata[: len(chunk)] = chunk

        if end >= self._player_total_frames:
            raise self._sd.CallbackStop()

    def _stop_preview_stream(self) -> None:
        stream = self._player_stream
        self._player_stream = None
        if stream is None:
            return
        try:
            if stream.active:
                stream.stop()
            stream.close()
        except Exception:
            logger.exception("Failed to stop preview stream")

    def _is_preview_stream_active(self) -> bool:
        stream = self._player_stream
        return bool(stream is not None and stream.active)
