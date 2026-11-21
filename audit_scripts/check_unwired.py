import re

html = open('sidepanel/index.html', encoding='utf-8').read()
buttons_to_check = [
    'btn-capture-contact-tab', 'btn-capture-from-tab',
    'btn-edit-candidate-summary', 'btn-quick-add-contact', 'btn-quick-capture-job'
]
for btn in buttons_to_check:
    idx = html.find(f'id="{btn}"')
    if idx != -1:
        snippet = html[max(0, idx-120):idx+250]
        print(f'=== {btn} ===')
        print(snippet.strip())
        print()
