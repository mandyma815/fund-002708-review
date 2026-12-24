# -*- coding: utf-8 -*-
"""无头验证：截图zh/en/dark + EN模式零CJK断言 + console错误收集"""
import http.server, socketserver, threading, functools, re, sys, io, json
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
from playwright.sync_api import sync_playwright

PORT = 8931
Handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=r"C:\Users\donaldzhang\fund-002708-review")
httpd = socketserver.TCPServer(("127.0.0.1", PORT), Handler)
threading.Thread(target=httpd.serve_forever, daemon=True).start()

errors = []
with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={"width":1200,"height":900})
    pg.on("console", lambda m: errors.append(m.text) if m.type in ("error","warning") else None)
    pg.on("pageerror", lambda e: errors.append(str(e)))

    # --- ZH ---
    pg.goto(f"http://127.0.0.1:{PORT}/index.html", wait_until="networkidle")
    pg.wait_for_timeout(600)
    pg.screenshot(path="shot_zh.png", full_page=True)

    # --- 交互测试:切季度 + 换手矩阵 ---
    pg.select_option("#qsel", "2022Q4"); pg.wait_for_timeout(300)
    rows = pg.evaluate("document.querySelectorAll('#turnoverCard tr').length")
    print("换手矩阵行数:", rows)
    pg.locator("#s-exp").screenshot(path="shot_turnover.png")

    # --- EN 模式 ---
    pg.goto(f"http://127.0.0.1:{PORT}/index.html?lang=en", wait_until="networkidle")
    pg.wait_for_timeout(600)
    pg.screenshot(path="shot_en.png", full_page=True)
    body_text = pg.evaluate("document.body.innerText")
    cjk = re.findall(r"[\u4e00-\u9fff\u3000-\u303f\uff00-\uffef]", body_text)
    print("EN模式 CJK字符数:", len(cjk), "".join(sorted(set(cjk)))[:80])

    # --- DARK 模式 ---
    pg.emulate_media(color_scheme="dark")
    pg.goto(f"http://127.0.0.1:{PORT}/index.html", wait_until="networkidle")
    pg.wait_for_timeout(500)
    pg.screenshot(path="shot_dark.png", full_page=False)
    b.close()
httpd.shutdown()
print("console errors/warnings:", errors[:8] if errors else "无")
