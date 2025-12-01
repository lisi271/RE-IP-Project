"""High-level task scraper for Toolbox."""

from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from core.utils.ui import log_message


def get_today_tasks(driver):
    """Retrieve the list of tasks visible in the 'My Tasks' section."""
    log_message("Retrieving 'My Tasks' list…")
    tasks = []

    try:
        task_elements = driver.find_elements(
            By.CSS_SELECTOR, "div.todo-task-list h6.todo-title"
        )

        if not task_elements:
            log_message("[Tasks] No tasks found on dashboard.")
            return []

        for el in task_elements:
            name = el.text.strip()
            if name:
                log_message(f"[Tasks] Found: {name}")
                tasks.append(name)

    except Exception as e:
        log_message(f"[Tasks Error] Could not read tasks: {e}")

    return tasks


def get_task_details(driver, task_name):
    """Open the task info page and extract details."""
    log_message(f"[Details] Opening task: {task_name}")

    # 1. Click the task container
    task_title = driver.find_element(
        By.XPATH, f"//h6[contains(text(), '{task_name}')]"
    )
    card = task_title.find_element(
        By.XPATH, "./ancestor::div[contains(@class,'todo')]"
    )

    info_btn = card.find_element(By.CSS_SELECTOR, "svg.feather-info")
    info_btn.click()

    WebDriverWait(driver, 15).until(
        EC.presence_of_element_located((By.CSS_SELECTOR, "table"))
    )

    details = {}

    # CM/SM extraction
    try:
        row = driver.find_element(By.CSS_SELECTOR, "tr.tr-values")
        cells = [c.text.strip() for c in row.find_elements(By.CSS_SELECTOR, "td")]
        if len(cells) >= 2:
            details["cm"] = cells[0]
            details["sm"] = cells[1]
        log_message(f"[Details] CM={details['cm']} SM={details['sm']}")
    except:
        log_message("[Details] Could not extract CM/SM.")
        details["cm"] = None
        details["sm"] = None

    # Open CM date
    try:
        details["open_cm_date"] = driver.find_element(
            By.XPATH, "//td[.='Open CM date']/following-sibling::td/strong"
        ).text.strip()
        log_message(f"[Details] Open CM date: {details['open_cm_date']}")
    except:
        details["open_cm_date"] = None

    # Public folder
    try:
        link = driver.find_element(
            By.XPATH, "//a[contains(text(), 'Go to public folder')]"
        )
        details["public_folder"] = link.get_attribute("href")
        log_message(f"[Details] Folder: {details['public_folder']}")
    except:
        details["public_folder"] = None

    return details
