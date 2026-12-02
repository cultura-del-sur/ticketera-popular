from datetime import datetime
from html import escape
from pathlib import Path
import re

root = Path(__file__).resolve().parents[1]
template = Path('.agents/skills/bmad-ux/assets/validation-report-template.html').read_text()
css = re.search(r'<style>(.*?)</style>', template, re.S).group(1)
categories = [
    ('Flow coverage', 'strong', 'The four PRD journeys and first-event supporting actions have named flows.'),
    ('Token completeness', 'thin', 'The web theme is not installed, so semantic colors and contrast remain unverified.'),
    ('Component coverage', 'strong', 'Seven components have matching visual and behavioral contracts.'),
    ('State coverage', 'adequate', 'All thirteen surfaces have relevant states and recovery actions; operating decisions stay explicit.'),
    ('Visual reference coverage', 'strong', 'Checkout and scanner mocks are linked and labeled illustrative.'),
    ('Bloat & overspecification', 'strong', 'The spines add UX decisions without restating the PRD.'),
    ('Inheritance discipline', 'strong', 'Source links, journey names, and component names are consistent.'),
    ('Shape fit', 'strong', 'Both spines use the required structure for this multi-surface product.'),
]
summary = ('The revised pair covers the four PRD journeys, key first-event actions, shared components, '
           'operational states, and two linked visual references. One implementation gate remains: '
           'the web theme does not exist yet, so its semantic colors and contrast cannot be pinned or verified.')
finding = ('Pin the inherited shadcn/ui theme or its exact semantic token source when scaffolding. '
           'Verify primary action, focus, error, and text contrast before implementation acceptance.')
cards = ''.join(f'<div class="dim-card"><div class="dim-name">{escape(n)}</div><div class="dim-verdict" style="color:var(--verdict-{v})">{v}</div></div>' for n,v,_ in categories)
sections = []
for n,v,judgment in categories:
    issue = ''
    if n == 'Token completeness':
        issue = ('<div class="findings-list"><article class="finding"><header>'
                 '<span class="badge badge-sev-high">High</span>'
                 '<h3 class="finding-title">Web theme and contrast unresolved</h3>'
                 '<span class="finding-location">DESIGN.md · Colors and Components</span></header>'
                 '<div class="finding-note">This branch has no application or installed theme.</div>'
                 f'<div class="finding-fix"><strong>Fix:</strong> {escape(finding)}</div>'
                 '</article></div>')
    opened = ' open' if v in ('thin', 'broken') else ''
    sections.append(f'<section class="dimension"><details{opened}><summary><h2>{escape(n)}</h2><span class="verdict-pill verdict-{v}">{v}</span></summary><div class="dim-body"><div class="dim-judgment"><p>{escape(judgment)}</p></div></div>{issue}</details></section>')
stamp = datetime.now().astimezone().isoformat(timespec='seconds')
body = (f'<div class="container"><header class="report-header"><div class="title"><h1>Ticketera Popular — UX Design Validation Report</h1>'
        f'<div class="subtitle">{escape(str(root))}</div></div></header><div class="synthesis"><p>{escape(summary)}</p></div>'
        f'<div class="dimension-summary">{cards}</div>{"".join(sections)}'
        '<div class="mechanical"><h3>Mechanical notes</h3><ul><li>Source and mock links resolve.</li>'
        '<li>The visual baseline is final for planning; theme installation and contrast checks remain a scaffold-time gate.</li></ul></div>'
        f'<footer class="report-footer"><div class="meta"><span>Rubric: review-rubric.md</span><span>Generated: {escape(stamp)}</span></div></footer></div>')
(root / 'validation-report.html').write_text(f'<!doctype html><html lang="en"><meta charset="utf-8"><title>Ticketera Popular UX validation</title><style>{css}</style><body>{body}</body></html>')
lines = ['# Validation Report — Ticketera Popular', '', f'- **DESIGN.md:** `DESIGN.md`', f'- **EXPERIENCE.md:** `EXPERIENCE.md`', f'- **Run at:** {stamp}', '', '## Overall verdict', '', summary, '', '## Category verdicts', '']
lines += [f'- {n} — {v}' for n,v,_ in categories]
lines += ['', '## Findings by severity', '', '### High (1)', '', '**Token completeness — Web theme and contrast unresolved** (`DESIGN.md`, Colors and Components)', '', 'This branch has no application or installed theme.', '', f'Fix: {finding}', '', '### Critical (0) · Medium (0) · Low (0)', '', '## Reviewer files', '', '- `review-rubric.md`', '']
(root / 'validation-report.md').write_text('\n'.join(lines))
