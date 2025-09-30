
import asyncio
from playwright.async_api import async_playwright
import json

TARGET_API_SUBSTRING = "/api/tokens"
CUPSEY_WALLET = "2fg5QD1eD7rzNNCsvnhmXFm5hqNgwTTG8p7kQ6f3rx6f"

async def fetch_tokens():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=False)
        context = await browser.new_context()
        page = await context.new_page()

        loop = asyncio.get_event_loop()
        response_future = loop.create_future()

        def handle_response(response):
            if TARGET_API_SUBSTRING in response.url and response.status == 200:
                if not response_future.done():
                    response_future.set_result(response)

        page.on("response", handle_response)

        print("Navigating to kolscan tokens page...")
        await page.goto("https://kolscan.io/tokens")

        print("Waiting for API response to appear...")
        try:
            response = await asyncio.wait_for(response_future, timeout=30)
            data = await response.json()

            items = data.get("data", [])
            print(f"Found {len(items)} tokens.")

            for token in items:
                symbol = token.get("symbol")
                token_address = token.get("token_address")

                # Loop through each PNL entry
                for pnl in token.get("pnls", []):
                    wallet_address = pnl.get("wallet_address")
                    buy_sol = pnl.get("buy_sol")

                    if wallet_address == CUPSEY_WALLET:
                        print("Cupsey bought:")
                        print("symbol:", symbol)
                        print("token_address:", token_address)
                        print("wallet_address:", wallet_address)
                        print("buy_sol:", buy_sol)
                        print("-" * 40)

        except asyncio.TimeoutError:
            print("Timed out waiting for the /api/tokens response.")
        finally:
            await browser.close()

if __name__ == "__main__":
    asyncio.run(fetch_tokens())
