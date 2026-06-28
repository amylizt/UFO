import asyncio
import json
import os
from playwright.async_api import async_playwright
from playwright_stealth import Stealth

async def scrape_ufo_final_sanitized():
    async with Stealth().use_async(async_playwright()) as p:
        user_data_path = os.path.expanduser("~/repos/UFO/browser_profile")
        context = await p.chromium.launch_persistent_context(
            user_data_path,
            headless=False,
            channel="chrome",
            args=["--disable-blink-features=AutomationControlled", "--disable-session-crashed-bubble"]
        )
        
        page = context.pages[0] if context.pages else await context.new_page()
        all_records = []

        try:
            base_url = "https://www.war.gov/UFO/"
            print(f"\n--- Navigating to {base_url} ---")
            await page.goto(base_url, wait_until="networkidle", timeout=60000)
            
            for page_num in range(1, 18):
                await page.wait_for_selector(".record-row", timeout=30000)
                await asyncio.sleep(1) 
                
                rows = await page.query_selector_all("button.record-row")
                print(f"Scraping Page {page_num} of 17 (Found {len(rows)} rows)...")
                
                for row in rows:
                    title_elem = await row.query_selector(".record-title")
                    
                    raw_title = None
                    if title_elem:
                        # Grab raw mixed-case text
                        raw_title = await title_elem.evaluate("node => node.textContent")
                        if raw_title:
                            raw_title = raw_title.strip()
                    
                    # Grab metadata
                    meta_list = []
                    meta_elems = await row.query_selector_all(".record-meta")
                    for m in meta_elems:
                        m_text = await m.evaluate("node => node.textContent")
                        meta_list.append(m_text.strip() if m_text else "N/A")
                    
                    if raw_title:
                        # --- THE NEW SANITIZATION LOGIC ---
                        # 1. Remove commas and periods
                        clean_title = raw_title.replace(',', '').replace('.', '')
                        
                        # 2. Remove special dashes (\u2013 is en-dash, \u2014 is em-dash)
                        clean_title = clean_title.replace('\u2013', '').replace('\u2014', '')
                        
                        # 3. Replace spaces with standard dashes
                        clean_title = clean_title.replace(' ', '-')
                        
                        # 4. Construct the URL using Uppercase /UFO/ and the cleaned title
                        pattern_url = f"https://www.war.gov/UFO/#{clean_title}"
                        
                        all_records.append({
                            "title": raw_title, # Keep the original for the 'title' field
                            "agency": meta_list[0] if len(meta_list) > 0 else "N/A",
                            "date": meta_list[1] if len(meta_list) > 1 else "N/A",
                            "file_type": meta_list[4] if len(meta_list) > 4 else "N/A",
                            "download_url": pattern_url,
                            "page": page_num
                        })

                # Pagination: Move to the next set of data
                if page_num < 17:
                    next_button = await page.query_selector("button.pagination-next")
                    if next_button:
                        await next_button.click()
                        try:
                            await page.wait_for_selector(
                                f"button.pagination-button.is-active:has-text('{page_num + 1}')", 
                                timeout=15000
                            )
                        except:
                            await asyncio.sleep(3) 
                    else:
                        break

                # Save updated JSON
                with open("ufo_data_final.json", "w") as f:
                    json.dump(all_records, f, indent=4)

        finally:
            print(f"\nSUCCESS: Scraped {len(all_records)} sanitized records.")
            await context.close()

if __name__ == "__main__":
    asyncio.run(scrape_ufo_final_sanitized())
