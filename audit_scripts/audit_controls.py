import re, sys

def audit_controls():
    html = open('sidepanel/index.html', encoding='utf-8').read()
    js = open('sidepanel/app.js', encoding='utf-8').read()

    # Enumerate buttons by id
    btn_ids = set(re.findall(r'id="(btn-[^"]+)"', html))
    # Find which btn IDs are referenced in app.js
    wired = set()
    missing = set()
    for bid in btn_ids:
        if bid in js:
            wired.add(bid)
        else:
            missing.add(bid)

    print(f"=== CONTROL WIRING AUDIT ===")
    print(f"Total buttons declared in HTML: {len(btn_ids)}")
    print(f"Buttons wired in app.js: {len(wired)}")
    print(f"Buttons NOT referenced in app.js: {len(missing)}")
    if missing:
        print("\nUNWIRED BUTTONS:")
        for b in sorted(missing):
            print(f"  MISSING HANDLER: {b}")
    else:
        print("\nAll buttons have handler references in app.js.")

    # Check for getElementById calls in app.js with no matching element
    js_ids = set(re.findall(r"getElementById\('([^']+)'\)", js))
    all_html_ids = set(re.findall(r'id="([^"]+)"', html))
    missing_html_ids = set()
    for jid in js_ids:
        if jid not in all_html_ids:
            missing_html_ids.add(jid)
    print(f"\n=== JS -> HTML ID RESOLUTION ===")
    print(f"Unique IDs queried in app.js: {len(js_ids)}")
    if missing_html_ids:
        print("IDs queried in JS but NOT in HTML (would throw null-pointer at runtime):")
        for mid in sorted(missing_html_ids):
            print(f"  NULL-DEREF RISK: {mid}")
    else:
        print("All JS getElementById calls resolve to existing HTML elements.")

    return len(missing), len(missing_html_ids)

unwired, null_refs = audit_controls()
sys.exit(0 if (unwired == 0 and null_refs == 0) else 1)
