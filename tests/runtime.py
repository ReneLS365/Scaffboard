"""Settings shared by the standalone browser checks."""
import os
from pathlib import Path

CHROMIUM = os.environ.get("CHROMIUM") or None
HISTORY = Path(os.environ["SCAFF_HISTORY"]) if "SCAFF_HISTORY" in os.environ else None


def enter_building(page):
    """Select the planning workflow on builds with a front page.

    Historical builds, direct links and portable files already show the case.
    """
    page.wait_for_function('!document.body.inert && !!window.flowHost')
    if page.locator('#planBuilding').count():
        page.locator('#planBuilding').click()
        page.locator('#flowRoot nav').wait_for()
