"""Shared offline report design tokens.

Intentionally dependency-free: the reading and review surfaces must stay
usable in the field without fetching fonts, styles or images.
"""
TOKENS = """
:root{
  color-scheme:light;
  --ink:#1b3028;--muted:#496052;--accent:#175a42;--accent-deep:#113c2c;
  --paper:#fffefa;--bg:#f5f4ee;--line:#c6d2c6;--wash:#e9efe7;
  --gold:#70430f;--warn-bg:#fdf3df;--warn-line:#d6b984;
  --focus:#245e9b;--image-stage:#1d2c27;
  --space-1:4px;--space-2:8px;--space-3:12px;--space-4:16px;
  --space-5:24px;--space-6:32px;--space-7:48px;
  --radius:12px;--sans:system-ui,-apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif;
  --serif:Georgia,"Times New Roman",serif;
}
*{box-sizing:border-box}
::selection{background:var(--accent-deep);color:var(--paper)}
:focus-visible{outline:3px solid var(--focus);outline-offset:3px}
body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.55 var(--sans)}
h1,h2,h3,h4{line-height:1.2;overflow-wrap:anywhere}
h1{font-family:var(--serif);font-weight:600;letter-spacing:-.025em;text-wrap:balance}
p{margin:var(--space-2) 0;max-width:72ch}
.muted{color:var(--muted);font-size:.94rem}
a{color:var(--accent);text-underline-offset:3px}
@media(prefers-reduced-motion:reduce){html{scroll-behavior:auto}}
"""
