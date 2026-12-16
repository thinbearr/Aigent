"""All four surfaces share one design: the generated pages embed the shared tokens, and the apps use the shared Tailwind preset."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TOK = (ROOT / "design/tokens.css").read_text(encoding="utf-8")


def test_tokens_define_both_themes_and_the_accent():
    assert '[data-theme="light"]' in TOK and "--brand:" in TOK and "prefers-reduced-motion" in TOK and ":focus-visible" in TOK


def test_twin_and_results_pages_embed_the_shared_tokens():
    for p in ("web-agent/public/twin/index.html", "web-agent/public/results/index.html"):
        html = (ROOT / p).read_text(encoding="utf8")
        assert "--brand: 255 122 77" in html and "ca-theme" in html, p


def test_both_apps_use_the_preset_and_tokens():
    for app in ("web-agent", "web-plant"):
        assert "design/tailwind.preset.js" in (ROOT / app / "tailwind.config.js").read_text(encoding="utf-8")
        assert "design/tokens.css" in (ROOT / app / "src/index.css").read_text(encoding="utf-8")


def test_six_kaveri_people_match_real_accounts():
    from re import findall
    src = (ROOT / "design/avatars.ts").read_text(encoding="utf-8")
    seed = (ROOT / "src/cyberarena/range/kaveri/seed.py").read_text(encoding="utf-8")
    users = findall(r'user: "([a-z.]+)"', src)
    assert len(users) == 6 and all(f'"{u}"' in seed for u in users)
