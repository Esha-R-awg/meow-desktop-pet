"""Ambient sound loops (rain, purr, cozy chords). All three are made from scratch by art/build_sounds.py."""

from pathlib import Path

from PySide6.QtCore import QUrl

try:                                            # QtMultimedia ships with PySide6; fall back to winsound if not
    from PySide6.QtMultimedia import QAudioOutput, QMediaPlayer
except Exception:                               # pragma: no cover
    QAudioOutput = QMediaPlayer = None

SOUNDS = {"rain": "Soft rain", "purr": "Purring", "cozy": "Cozy chords"}


class Ambient:
    def __init__(self, folder):
        self.folder = Path(folder)
        self.current = None
        self.volume = 0.4
        self._player = self._out = None
        if QMediaPlayer is not None:
            try:
                self._player = QMediaPlayer()
                self._out = QAudioOutput()
                self._player.setAudioOutput(self._out)
                self._player.setLoops(QMediaPlayer.Loops.Infinite)
                self._out.setVolume(self.volume)
            except Exception:
                self._player = self._out = None

    def available(self):
        return all((self.folder / f"{n}.wav").exists() for n in SOUNDS)

    def play(self, name):
        path = self.folder / f"{name}.wav"
        if name not in SOUNDS or not path.exists():
            return False
        self.stop()
        self.current = name
        if self._player is not None:
            self._player.setSource(QUrl.fromLocalFile(str(path)))
            self._player.play()
            return True
        try:                                    # Windows only: one loop, volume is the system volume
            import winsound
            winsound.PlaySound(str(path), winsound.SND_FILENAME | winsound.SND_ASYNC | winsound.SND_LOOP)
            return True
        except Exception:
            self.current = None
            return False

    def stop(self):
        if self._player is not None:
            self._player.stop()
        else:
            try:
                import winsound
                winsound.PlaySound(None, winsound.SND_PURGE)
            except Exception:
                pass
        self.current = None

    def set_volume(self, value):
        self.volume = max(0.0, min(1.0, value))
        if self._out is not None:
            self._out.setVolume(self.volume)
