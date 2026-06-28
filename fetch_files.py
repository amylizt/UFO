import asyncio
import json
import os
import csv
from datetime import datetime
from playwright.async_api import async_playwright

async def download_ufo_manual_assist():
    base_dir = os.path.expanduser("~/repos/UFO")
    log_file = os.path.join(base_dir, "download_log.csv")
    json_path = os.path.join(base_dir, "ufo_data_final.json")

    if not os.path.exists(json_path):
        print(f"Error: {json_path} not found.")
        return

    with open(json_path, "r") as f:
        records = json.load(f)

    async with async_playwright() as p:
        user_data_path = os.path.join(base_dir, "browser_profile")
        context = await p.chromium.launch_persistent_context(
            user_data_path,
            headless=False,
            # We let Chrome handle the download location for manual clicks
            accept_downloads=True 
        )
        page = context.pages[0] if context.pages else await context.new_page()

        print("\n--- MANUAL ASSIST MODE ---")
        print("The script will open the PDF. You click 'Save'.")
        print("Hit ENTER in this terminal to move to the next file.\n")

        await page.goto("https://www.war.gov/UFO/", wait_until="load")

        with open(log_file, mode='a', newline='', encoding='utf-8') as csvfile:
            log_writer = csv.writer(csvfile)

            for record in records:
                title = record.get('title', 'Unknown')
                
                try:
                    print(f"Opening: {title}")
                    
                    # 1. Open the Modal
                    row_btn = page.locator("button.record-row").filter(has_text=title).first
                    await row_btn.scroll_into_view_if_needed()
                    await row_btn.click()

                    # 2. Click the first Download button to open the viewer
                    modal_btn = await page.wait_for_selector(".record-modal-download", state="visible")
                    await modal_btn.click()
                    
                    # 3. PAUSE: Wait for user to save
                    input(" >> Press ENTER here once you have saved the file to move to next...")

                    # 4. Cleanup for next item: Go back to the list
                    # If it opened in a new tab, close it; otherwise, go back.
                    if len(context.pages) > 1:
                        await context.pages[-1].close()
                    else:
                        await page.go_back()
                    
                    # Close the modal if it's still lingering
                    await page.keyboard.press("Escape")
                    await asyncio.sleep(1)

                except Exception as e:
                    print(f"Error on {title}: {e}")
                    # If it breaks, let's try to reset to the main list
                    await page.goto("https://www.war.gov/UFO/")

        await context.close()

if __name__ == "__main__":
    asyncio.run(download_ufo_manual_assist())
