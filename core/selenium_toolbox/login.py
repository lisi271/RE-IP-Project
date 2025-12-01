from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from core.utils.ui import log_message
import time


def ensure_logged_in(driver, email: str, password: str):
    """
    Automatically log into Toolbox if login form is visible.
    If already logged in (dashboard visible), return immediately.
    """

    # 1. Check if dashboard is already visible
    try:
        driver.find_element(By.CSS_SELECTOR, "div.todo-task-list")
        log_message("Dashboard already visible; skipping login.")
        return
    except Exception:
        pass

    # 2. Detect login page
    try:
        WebDriverWait(driver, 6).until(
            EC.presence_of_element_located((By.CSS_SELECTOR, "input[type='email']"))
        )
        log_message("Login page detected…")
    except Exception:
        log_message("[Login] Could not detect login form. Waiting for manual login…")
        return

    # 3. Fill login form
    try:
        email_box = driver.find_element(By.CSS_SELECTOR, "input[type='email']")
        pass_box = driver.find_element(By.CSS_SELECTOR, "input[type='password']")
        login_btn = driver.find_element(By.CSS_SELECTOR, "button[type='submit']")

        email_box.clear()
        email_box.send_keys(email)
        pass_box.clear()
        pass_box.send_keys(password)

        log_message("[Login] Submitting login form…")
        login_btn.click()

        # 4. Wait for dashboard load
        WebDriverWait(driver, 20).until(
            EC.presence_of_element_located((By.CSS_SELECTOR, "div.todo-task-list"))
        )
        log_message("Dashboard loaded successfully.")

    except Exception as e:
        log_message(f"[Login Error] Could not complete login: {e}")
