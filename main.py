import asyncio
from playwright.async_api import async_playwright

TARGET_API_SUBSTRING = "/api/tokens"
CUPSEY_WALLET = "2fg5QD1eD7rzNNCsvnhmXFm5hqNgwTTG8p7kQ6f3rx6f"

async def fetch_tokens_from_page(page, seen_purchases):
    """
    Fetch the /api/tokens JSON response from the page by intercepting it.
    Returns True if it succeeded.
    """
    response_future = asyncio.get_event_loop().create_future()

    def handle_response(response):
        if TARGET_API_SUBSTRING in response.url and response.status == 200:
            if not response_future.done():
                response_future.set_result(response)

    page.on("response", handle_response)

    # Reload the page to trigger a new /api/tokens request
    await page.reload()
    try:
        response = await asyncio.wait_for(response_future, timeout=15)
        data = await response.json()
        items = data.get("data", [])
        print(f"DEBUG: Found {len(items)} tokens")

        for token in items:
            symbol = token.get("symbol")
            token_address = token.get("token_address")
            for pnl in token.get("pnls", []):
                wallet_address = pnl.get("wallet_address")
                buy_sol = pnl.get("buy_sol")
                if wallet_address == CUPSEY_WALLET:
                    key = (symbol, token_address, buy_sol)
                    if key not in seen_purchases:
                        seen_purchases.add(key)
                        print("Cupsey bought:")
                        print("symbol:", symbol)
                        print("token_address:", token_address)
                        print("wallet_address:", wallet_address)
                        print("buy_sol:", buy_sol)
                        print("-" * 40)
        return True
    except asyncio.TimeoutError:
        print("DEBUG: /api/tokens response not received on reload")
        return False
    finally:
        page.remove_listener("response", handle_response)

async def monitor_tokens():
    seen_purchases = set()
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=False)
        context = await browser.new_context()
        page = await context.new_page()
        await page.goto("https://kolscan.io/tokens")
        print("Monitoring token purchases... Press Ctrl+C to stop.")

        while True:
            await fetch_tokens_from_page(page, seen_purchases)
            await asyncio.sleep(3)  # wait 3 seconds before refreshing again

if __name__ == "__main__":
    asyncio.run(monitor_tokens())
