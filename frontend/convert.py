import re

with open('stitch_dashboard.html', 'r', encoding='utf-8') as f:
    html = f.read()

# Extract body
start = html.find('<body')
start = html.find('>', start) + 1
end = html.find('</body>')
body_content = html[start:end]

# Common raw HTML to JSX conversions
body_content = body_content.replace('class=', 'className=')
body_content = body_content.replace('viewbox=', 'viewBox=')
body_content = body_content.replace('stroke-width=', 'strokeWidth=')
body_content = body_content.replace('stroke-dasharray=', 'strokeDasharray=')
body_content = body_content.replace('stroke-linecap=', 'strokeLinecap=')
body_content = body_content.replace('stroke-linejoin=', 'strokeLinejoin=')
body_content = body_content.replace('preserveaspectratio=', 'preserveAspectRatio=')
body_content = body_content.replace('lineargradient', 'linearGradient')
body_content = body_content.replace('stop-color=', 'stopColor=')
body_content = body_content.replace('stop-opacity=', 'stopOpacity=')

# Style attribute conversions: style="..." to style={{...}}
def style_replacer(match):
    style_str = match.group(1)
    pairs = [p.strip() for p in style_str.split(';') if p.strip()]
    jsx_styles = []
    for pair in pairs:
        if ':' in pair:
            k, v = pair.split(':', 1)
            k = k.strip()
            # camelCase the key
            parts = k.split('-')
            k = parts[0] + ''.join(p.capitalize() for p in parts[1:])
            v = v.strip()
            jsx_styles.append(f"{k}: '{v}'")
    return 'style={{ ' + ', '.join(jsx_styles) + ' }}'

body_content = re.sub(r'style="([^"]*)"', style_replacer, body_content)

# Fix void elements that might not be closed
body_content = re.sub(r'<input([^>]*)(?<!/)>', r'<input\1 />', body_content)
body_content = re.sub(r'<img([^>]*)(?<!/)>', r'<img\1 />', body_content)
body_content = re.sub(r'<br([^>]*)(?<!/)>', r'<br\1 />', body_content)

# We also need to fix `<line ...>` and `<path ...>` and `<circle ...>` closing tags if they are empty
# But React handles standard SVG, only needs self-closing for fragments or exact matches, which HTML allows.
# Actually standard HTML parser output already has closing tags or is valid XML.

app_tsx = f"""import React from 'react';

export default function App() {{
  return (
    <div className="dark">
      <div className="bg-background-light dark:bg-background-dark text-slate-900 dark:text-slate-100 font-display min-h-screen">
        {body_content}
      </div>
    </div>
  );
}}
"""

with open('src/App.tsx', 'w', encoding='utf-8') as f:
    f.write(app_tsx)

print('Converted successfully')
