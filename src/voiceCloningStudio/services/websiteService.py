"""Opens the app's website in the default browser."""

from __future__ import annotations

import logging

from PySide6.QtCore import QUrl
from PySide6.QtGui import QDesktopServices

from voiceCloningStudio import appConfig

logger = logging.getLogger(__name__)


def openWebsite() -> bool:
    """Ask the desktop to open the website; False when no browser could open it."""
    opened = QDesktopServices.openUrl(QUrl(appConfig.websiteUrl))
    if not opened:
        logger.warning("Could not open the app website: %s", appConfig.websiteUrl)
    return opened
