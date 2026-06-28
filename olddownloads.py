import asyncio
import json
import os
from playwright.async_api import async_playwright
from playwright_stealth import Stealth

async def scrape_ufo_records():
    async with Stealth().use_async(async_playwright()) as p:
        # Use a fresh directory for UFO data to avoid conflict with Maryland project
        user_data_path = os.path.expanduser("~/repos/UFO/browser_profile")
        if not os.path.exists(user_data_path):
            os.makedirs(user_data_path)

        context = await p.chromium.launch_persistent_context(
            user_data_path,
            headless=False,
            channel="chrome",
            # This flag prevents the "Chrome didn't shut down correctly" pop-up
            args=["--disable-blink-features=AutomationControlled", "--no-first-run"]
        )
        
        page = context.pages[0] if context.pages else await context.new_page()
        all_records = []

        try:
            for i in range(1, 18):
                url = f"https://www.war.gov/UFO/?page={i}"
                print(f"\n--- Scraping UFO Page {i} of 17 ---")
                
                await page.goto(url, wait_until="load", timeout=60000)
                
                # Ensure the record rows are loaded
                await page.wait_for_selector(".record-row", timeout=30000)
                rows = await page.query_selector_all("button.record-row")
                
                for row in rows:
                    # 1. Capture Metadata from the row
                    title_elem = await row.query_selector(".record-title")
                    meta_elems = await row.query_selector_all(".record-meta")
                    
                    title = (await title_elem.inner_text()).strip() if title_elem else "Unknown"
                    meta_list = [await m.inner_text() for m in meta_elems]
                    
                    print(f"  -> Opening: {title}")

                    # 2. Open the Modal
                    await row.click()
                    
                    # 3. Extract the Download link from the modal
                    try:
                        # Wait for the modal download button to appear
                        download_btn = await page.wait_for_selector(".record-modal-download", timeout=15000)
                        
                        # Some sites use data-attributes for the URL if href is empty
                        download_url = await download_btn.get_attribute("href")
                        if not download_url:
                             download_url = await download_btn.get_attribute("data-record-modal-download")

                        all_records.append({
                            "title": title,
                            "agency": meta_list[0] if len(meta_list) > 0 else "N/A",
                            "date": meta_list[1] if len(meta_list) > 1 else "N/A",
                            "file_type": meta_list[4] if len(meta_list) > 4 else "N/A",
                            "download_url": download_url,
                            "page": i
                        })

                        # 4. Close the Modal to reset for the next row
                        await page.keyboard.press("Escape")
                        await asyncio.sleep(1) # Brief pause for the UI to settle

                    except Exception as modal_e:
                        print(f"      Error in modal for {title}: {modal_e}")
                        await page.keyboard.press("Escape")

                # Save progress after every page
                with open("ufo_data.json", "w") as f:
                    json.dump(all_records, f, indent=4)

        except Exception as e:
            print(f"Main Loop Error: {e}")

        await context.close()

if __name__ == "__main__":
    asyncio.run(scrape_ufo_records())
