"""Scraping helpers for Toolbox tasks (stub)."""

from __future__ import annotations

from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException
from selenium.webdriver.remote.webdriver import WebDriver

from core.utils.ui import log_message
from .task_models import TaskDetails, TaskSummary


def fetch_task_summaries(driver: WebDriver) -> list[TaskSummary]:
    """Scrape and return available task summaries from the 'My Tasks' view."""
    cards = driver.find_elements(By.CSS_SELECTOR, "div.todo-task-list .todo-item")
    summaries: list[TaskSummary] = []

    for card in cards:
        title = card.find_element(By.CSS_SELECTOR, "h6.todo-title").text.strip()
        link = (
            card.find_element(By.CSS_SELECTOR, "svg.feather-info")
            .find_element(By.XPATH, "./ancestor::a[1]")
            .get_attribute("href")
        )
        summaries.append(TaskSummary(title=title, batch_url=link))

    return summaries


def fetch_task_details(driver: WebDriver, summary: TaskSummary, root=None, debug: bool = False) -> TaskDetails:
    """Scrape detailed task data given a summary using real selectors."""
    # TODO: navigate to summary.batch_url if needed before scraping.
    def wait_for(selector, by=By.CSS_SELECTOR, label="element"):
        try:
            WebDriverWait(driver, 10).until(
                EC.presence_of_element_located((by, selector))
            )
        except TimeoutException:
            log_message(f"[Scraper Error] Timeout: Element {selector} not found within 10 seconds")
            raise

    def get_text(selector, by=By.CSS_SELECTOR, label="element"):
        try:
            return driver.find_element(by, selector).text.strip()
        except Exception as e:
            log_message(f"[Scraper Error] Missing: {label}")
            raise

    def get_attr(selector, attr, by=By.CSS_SELECTOR, label="element"):
        try:
            return driver.find_element(by, selector).get_attribute(attr)
        except Exception as e:
            log_message(f"[Scraper Error] Missing: {label}")
            raise

    wait_for("h6.todo-title", label="Batch name")
    batch_name = get_text("h6.todo-title", label="Batch name")
    if debug:
        log_message(f"[DEBUG] Batch name: {batch_name}")

    wait_for("//td[contains(text(), 'Open CM date')]/following-sibling::td/strong", by=By.XPATH, label="Open CM date")
    open_cm_date = get_text(
        "//td[contains(text(), 'Open CM date')]/following-sibling::td/strong",
        by=By.XPATH,
        label="Open CM date",
    )
    if debug:
        log_message(f"[DEBUG] Open CM date: {open_cm_date}")

    wait_for("a[target=\"_blank\"][href^=\"Z:\"]", label="Public folder")
    shared_folder = get_attr(
        "a[target=\"_blank\"][href^=\"Z:\"]",
        "href",
        label="Public folder",
    )
    if debug:
        log_message(f"[DEBUG] Public folder: {shared_folder}")

    wait_for("tr.tr-values", label="CM/SM rows")
    rows = driver.find_elements(By.CSS_SELECTOR, "tr.tr-values")
    cm_number = sm_number = None
    for row in rows:
        text = row.text.strip()
        if "CM" in text and cm_number is None:
            cm_number = text
        if "SM" in text and sm_number is None:
            sm_number = text
    if not cm_number:
        log_message("[Scraper Error] Failed selector: CM number")
    if not sm_number:
        log_message("[Scraper Error] Failed selector: SM number")

    try:
        boxes = driver.find_elements(By.CSS_SELECTOR, "div.vs-component.con-vs-checkbox")
    except Exception:
        log_message("[Scraper Error] Failed selector: Re-IP checkbox")
        raise

    checked_modes = []
    for box in boxes:
        try:
            label = box.find_element(By.CSS_SELECTOR, ".con-slot-label").text.strip()
            icon_classes = box.find_element(By.CSS_SELECTOR, ".vs-checkbox--icon").get_attribute("class")
            checked = "vs-checkbox--icon" in icon_classes
            if checked:
                checked_modes.append(label)
        except Exception:
            log_message("[Scraper Error] Failed selector: Re-IP checkbox")
            raise

    if "Re-IP with Trunk" in checked_modes:
        migration_mode = "Re-IP with Trunk"
    elif "Re-IP" in checked_modes and len(checked_modes) == 1:
        migration_mode = "Re-IP During migration"
    else:
        migration_mode = "Mix Re-IP"

    wait_for("div.text-chip, span.text-chip.vs-chip--text", label="Open CM engineer name")
    engineer_name = None
    try:
        engineer_name = driver.find_element(By.CSS_SELECTOR, "div.text-chip").text.strip()
    except Exception:
        try:
            engineer_name = driver.find_element(By.CSS_SELECTOR, "span.text-chip.vs-chip--text").text.strip()
        except Exception:
            log_message("[Scraper Error] Failed selector: Open CM engineer name")
            raise

    if debug:
        log_message(f"[DEBUG] Engineer: {engineer_name}")

    return TaskDetails(
        batch_name=batch_name,
        cm_number=cm_number,
        sm_number=sm_number,
        open_cm_date=open_cm_date,
        migration_mode=migration_mode,
        shared_folder=shared_folder,
        engineer_name=engineer_name,
    )
