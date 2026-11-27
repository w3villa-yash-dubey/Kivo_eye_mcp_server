"""HTML login page for the face-detect OAuth flow."""

from __future__ import annotations

import html


def render_login_page(txn_id: str, action: str, error: str | None = None) -> str:
    error_html = f'<p class="err">{html.escape(error)}</p>' if error else ""
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <title>Connect Face Detect</title>
  <style>
    body {{ font-family: system-ui, sans-serif; background: #f6f7f9; padding: 2rem; }}
    form {{ max-width: 380px; margin: 0 auto; background: #fff; padding: 1.5rem; border-radius: 12px; }}
    input, button {{ width: 100%; box-sizing: border-box; margin-top: .4rem; padding: .7rem; }}
    button {{ margin-top: 1rem; background: #0b5fff; color: #fff; border: 0; border-radius: 8px; }}
    .err {{ color: #8a1f1f; background: #fdecec; padding: .6rem; border-radius: 8px; }}
  </style>
</head>
<body>
  <form method="post" action="{html.escape(action)}">
    <h1>Connect Face Detect</h1>
    {error_html}
    <input type="hidden" name="txn_id" value="{html.escape(txn_id)}" />
    <label>Access token</label>
    <input name="access_token" type="password" required autocomplete="off" />
    <button type="submit">Connect</button>
  </form>
</body>
</html>"""
