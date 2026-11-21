import os, re, sys

# Scan all JS files for direct Anthropic API calls, exposed API keys
found = []
for root, dirs, files in os.walk('.'):
    dirs[:] = [d for d in dirs if d not in ['node_modules', '__pycache__', '.git']]
    for f in files:
        if f.endswith('.js') and 'node_modules' not in root:
            path = os.path.join(root, f)
            with open(path, 'r', encoding='utf-8', errors='ignore') as fh:
                content = fh.read()
            patterns = [
                (r'api\.anthropic\.com', 'Direct Anthropic call'),
                (r'sk-ant-', 'Anthropic API key hardcoded'),
                (r'service_role', 'Supabase service-role key'),
            ]
            for pattern, label in patterns:
                if re.search(pattern, content, re.IGNORECASE):
                    found.append((path, label, pattern))

if found:
    print('SECURITY ISSUES FOUND:')
    for path, label, pat in found:
        print(f'  {path}: {label} ({pat})')
    sys.exit(1)
else:
    print('OK: No direct Anthropic calls, hardcoded keys, or service-role keys found in JS files.')
    sys.exit(0)
