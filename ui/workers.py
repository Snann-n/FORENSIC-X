# ui/workers.py
import logging
from PyQt6.QtCore import QThread, pyqtSignal
from typing import Any, Callable, Dict

class SIFTWorker(QThread):
    """
    A generic worker thread for executing SIFT-related functions
    (which involve network I/O) in the background to prevent UI freezes.
    """
    result_ready = pyqtSignal(object)
    error_ready = pyqtSignal(str)

    def __init__(self, func: Callable, kwargs: Dict[str, Any], parent=None) -> None:
        super().__init__(parent)
        self.func = func
        self.kwargs = kwargs
        self.logger = logging.getLogger(self.__class__.__name__)

    def run(self) -> None:
        """Executes the given SIFT function in a separate thread."""
        self.logger.debug(f"SIFTWorker started for function: {self.func.__name__}")
        try:
            result = self.func(**self.kwargs)
            self.result_ready.emit(result)
        except Exception as e:
            self.logger.error(f"Error in SIFTWorker for function {self.func.__name__}: {e}", exc_info=True)
            self.error_ready.emit(str(e))
        self.logger.debug(f"SIFTWorker finished for function: {self.func.__name__}")
