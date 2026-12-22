#!/usr/bin/env python3
"""
Generate a complete suite of GitHub-compatible animated SVG profile cards.

Features:
- Zero JavaScript: pure SVG + CSS keyframes + SMIL animations.
- Subsets Bricolage Grotesque (500/700/800) and Fragment Mono to exact characters
  used per card using fontTools, embedded as base64 WOFF data URIs.
- Measures exact text widths from font hmtx tables for precise layout.
- Pulls brand logos from profile/icons.json (simple-icons path data).
- Fetches live GitHub data via GraphQL API with GITHUB_TOKEN, falling back to
  public REST API and clearly labelled sample data when unavailable.
- Scrapes public achievements from github.com/<username>?tab=achievements.
- Respects prefers-reduced-motion and STATIC=1 (final frame).
"""
from __future__ import annotations

import base64
import datetime as dt
import html
import io
import json
import math
import os
import random
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Tuple
from xml.sax.saxutils import escape as xml_escape

try:
    from fontTools import subset as ft_subset
    from fontTools.ttLib import TTFont
    HAS_FONTTOOLS = True
except ImportError:
    HAS_FONTTOOLS = False

try:
    from PIL import Image, ImageDraw
    HAS_PIL = True
except ImportError:
    HAS_PIL = False

# ==============================================================================
# CONFIGURATION — Edit everything personal here
# ==============================================================================

CONFIG: Dict[str, Any] = {
    "name": "Dhirendra Bam",
    "username": "dhirendrabam001",
    "primary_role": "Junior Full-Stack Developer",
    "title": "MERN Stack Developer | Full-Stack Developer",
    "location": "Kathmandu, Nepal",
    "email": "dhirendrabam12345@gmail.com",
    "college": "Chandigarh Vidya Jyoti Eduversity College (BSc IT, 2026)",
    "learning": "TypeScript, Advanced React.js, Next.js & System Design",
    "education": [
        {
            "degree": "Bachelor of Science in Information Technology",
            "college": "Chandigarh Vidya Jyoti Eduversity College",
            "year": "2026",
        },
        {
            "degree": "Diploma in Computer Engineering",
            "college": "Nepal Polytechnic Institute, Bharatpur, Chitwan",
            "year": "2022",
        },
    ],
    "roles": [
        "Full-Stack Developer",
        "MERN Stack Developer",
        "React.js Developer",
        "Node.js Backend Developer",
    ],
    "about_chat": [
        ("Who are you?", "I'm Dhirendra Bam, a Full-Stack Developer from Kathmandu, Nepal."),
        ("What is your primary tech stack?", "MERN Stack — MongoDB, Express.js, React.js and Node.js."),
        ("What do you build?", "Full-stack apps, REST APIs, dashboards and authentication systems."),
        ("What about your education & focus?", "BSc IT (2026) & Diploma in Computer Eng. (2022) — learning TypeScript, Next.js & system design."),
    ],
    # 36 tools across 3 tilted 3D rings (12 per ring)
    "tech_rings": [
        {
            "title": "FRONTEND",
            "color": "#FF8A3D",
            "items": [
                ("HTML5", "html5"),
                ("CSS3", "css3"),
                ("JavaScript", "javascript"),
                ("TypeScript", "typescript"),
                ("React", "react"),
                ("Next.js", "nextdotjs"),
                ("Redux", "redux"),
                ("Tailwind", "tailwindcss"),
                ("Bootstrap", "bootstrap"),
                ("Vite", "vite"),
                ("EJS", "ejs"),
                ("Axios", "axios"),
            ],
        },
        {
            "title": "BACKEND & DATA",
            "color": "#FFD45C",
            "items": [
                ("Node.js", "nodedotjs"),
                ("Express", "express"),
                ("MongoDB", "mongodb"),
                ("Mongoose", "mongoose"),
                ("PostgreSQL", "postgresql"),
                ("REST API", "openapiinitiative"),
                ("JWT", "jsonwebtokens"),
                ("Python", "python"),
                ("FastAPI", "fastapi"),
                ("GraphQL", "graphql"),
                ("Redis", "redis"),
                ("Socket.IO", "socketdotio"),
            ],
        },
        {
            "title": "TOOLS & CLOUD",
            "color": "#8FD694",
            "items": [
                ("Git", "git"),
                ("GitHub", "github"),
                ("VS Code", "visualstudiocode"),
                ("Postman", "postman"),
                ("Vercel", "vercel"),
                ("Render", "render"),
                ("Docker", "docker"),
                ("GH Actions", "githubactions"),
                ("npm", "npm"),
                ("Figma", "figma"),
                ("Firebase", "firebase"),
                ("Chart.js", "chartdotjs"),
            ],
        },
    ],
    "header_orbit_icons": [
        "react", "nodedotjs", "mongodb", "express",
        "javascript", "typescript", "tailwindcss", "git",
    ],
    "profile_highlights": [
        {
            "file": "highlight-mern.svg",
            "name": "MERN Stack",
            "subtitle": "Primary Full-Stack Engineering",
            "icon": "react",
            "color": "#FF8A3D",
            "headline": "React · Node · Express · MongoDB",
            "badge": "CORE STACK",
            "progress": 1.0,
        },
        {
            "file": "highlight-bsc.svg",
            "name": "BSc in IT",
            "subtitle": "Chandigarh Vidya Jyoti Eduversity",
            "icon": "github",
            "color": "#FF9EB1",
            "headline": "Bachelor of Science in IT",
            "badge": "CLASS OF 2026",
            "progress": 1.0,
        },
        {
            "file": "highlight-diploma.svg",
            "name": "Diploma · CE",
            "subtitle": "Nepal Polytechnic Institute, Chitwan",
            "icon": "nodedotjs",
            "color": "#8FD694",
            "headline": "Computer Engineering Foundation",
            "badge": "CLASS OF 2022",
            "progress": 1.0,
        },
        {
            "file": "highlight-learning.svg",
            "name": "Currently Learning",
            "subtitle": "Next-Level Engineering Focus",
            "icon": "typescript",
            "color": "#FFD45C",
            "headline": "TypeScript · Next.js · System Design",
            "badge": "IN PROGRESS",
            "progress": 0.68,
        },
    ],
    "projects": [
        {
            "file": "project-1.svg",
            "name": "Booking & Order Management",
            "repo": "Booking-And-Order-Management-System",
            "url": "https://github.com/dhirendrabam001/Booking-And-Order-Management-System",
            "description_lines": [
                "Full-stack booking and order system with auth,",
                "dashboards, order workflows & REST APIs.",
            ],
            "language": "JavaScript",
            "tech": ["react", "nodedotjs", "express", "mongodb", "redux", "jsonwebtokens", "bootstrap"],
            "color": "#FF8A3D",
            "fallback_visibility": "Public",
        },
        {
            "file": "project-2.svg",
            "name": "Dhirendra Portfolio",
            "repo": "dhirendraportfolio",
            "url": "https://github.com/dhirendrabam001/dhirendraportfolio",
            "live_url": "https://www.dhirendrabam.com.np/",
            "description_lines": [
                "Responsive personal developer portfolio",
                "showcasing skills, projects and experience.",
            ],
            "language": "EJS",
            "tech": ["nodedotjs", "express", "mongodb", "ejs", "html5", "css3", "javascript"],
            "color": "#FF9EB1",
            "fallback_visibility": "Public",
        },
        {
            "file": "project-3.svg",
            "name": "Electronic Shop Website",
            "repo": "Electronic-Shop-Website",
            "url": "https://github.com/dhirendrabam001/Electronic-Shop-Website",
            "description_lines": [
                "Full-stack electronics e-commerce store with",
                "catalog browsing, cart & MongoDB integration.",
            ],
            "language": "EJS",
            "tech": ["nodedotjs", "express", "mongodb", "mongoose", "ejs", "bootstrap", "javascript"],
            "color": "#8FD694",
            "fallback_visibility": "Public",
        },
        {
            "file": "project-4.svg",
            "name": "Employee Management System",
            "repo": "Employee-Management-System",
            "url": "https://github.com/dhirendrabam001/Employee-Management-System",
            "description_lines": [
                "MERN stack app for managing employee data,",
                "roles, permissions and daily operations.",
            ],
            "language": "JavaScript",
            "tech": ["react", "nodedotjs", "express", "mongodb", "javascript"],
            "color": "#FFD45C",
            "fallback_visibility": "Public",
        },
        {
            "file": "project-5.svg",
            "name": "Job Portal 2025",
            "repo": "Job-Portal-2025",
            "url": "https://github.com/dhirendrabam001/Job-Portal-2025",
            "description_lines": [
                "Full-stack job portal with search, filters,",
                "auth and employer dashboards for hiring.",
            ],
            "language": "JavaScript",
            "tech": ["react", "nodedotjs", "express", "mongodb", "javascript"],
            "color": "#FF8A3D",
            "fallback_visibility": "Public",
        },
        {
            "file": "project-6.svg",
            "name": "Team Activity Tracker",
            "repo": "Team-Activity-Tracker",
            "url": "https://github.com/dhirendrabam001/Team-Activity-Tracker",
            "description_lines": [
                "Full-stack team activity tracker for tasks,",
                "progress updates and collaborative workflows.",
            ],
            "language": "JavaScript",
            "tech": ["react", "nodedotjs", "express", "mongodb", "javascript"],
            "color": "#FF9EB1",
            "fallback_visibility": "Public",
        },
    ],
    "social_buttons": [
        {"file": "email.svg", "label": "Email", "icon": "gmail", "color": "#FF8A3D", "url": "mailto:dhirendrabam12345@gmail.com"},
        {"file": "linkedin.svg", "label": "LinkedIn", "icon": "linkedin", "color": "#FFD45C", "url": "https://www.linkedin.com/in/dhirendrabam001/"},
        {"file": "portfolio.svg", "label": "Portfolio", "icon": "vercel", "color": "#8FD694", "url": "https://www.dhirendrabam.com.np/"},
        {"file": "github.svg", "label": "GitHub", "icon": "github", "color": "#FF9EB1", "url": "https://github.com/dhirendrabam001"},
        {"file": "instagram.svg", "label": "Instagram", "icon": "instagram", "color": "#FF8A3D", "url": "https://www.instagram.com/ig_dhirendra01/"},
        {"file": "facebook.svg", "label": "Facebook", "icon": "facebook", "color": "#FFD45C", "url": "https://www.facebook.com/dhirendrabam001/"},
    ],
    "footer_text": "Thanks for stopping by — let's build something that scales.",
}

# ==============================================================================
# THEME & PATHS
# ==============================================================================

BG = "#0F1012"
BG_ELEV = "#16181C"
BORDER = "#26292E"
TEXT = "#F3EEE6"
MUTED = "#A29C94"
TANGERINE = "#FF8A3D"
BUTTER = "#FFD45C"
SAGE = "#8FD694"
BLUSH = "#FF9EB1"
DARK_TEXT = "#141416"
HEAT = ["#1C1E22", "#2E4429", "#4C7A38", "#8FD694", "#FFD45C", "#FF8A3D"]
LANG_PALETTE = [TANGERINE, BUTTER, SAGE, BLUSH, "#D9A86C", "#B8C480", "#E39B7B", "#9AB0A6"]

ROOT = Path(__file__).resolve().parent
CARDS_DIR = ROOT / "cards"
FONTS_DIR = ROOT / "fonts"
ICONS_PATH = ROOT / "icons.json"
CACHE_DIR = ROOT / ".cache"

STATIC = os.environ.get("STATIC", "0") in ("1", "true", "TRUE", "yes")
GITHUB_TOKEN = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN") or ""
USERNAME = CONFIG["username"]

# ==============================================================================
# FONT LOADING, MEASUREMENT & SUBSETTING
# ==============================================================================

FONT_FILES = {
    ("Bricolage Grotesque", 500): "bricolage-grotesque-latin-500-normal.woff",
    ("Bricolage Grotesque", 700): "bricolage-grotesque-latin-700-normal.woff",
    ("Bricolage Grotesque", 800): "bricolage-grotesque-latin-800-normal.woff",
    ("Fragment Mono", 400): "fragment-mono-latin-400-normal.woff",
}

_FONT_CACHE: Dict[Tuple[str, int], Tuple[Path, Any, int, Dict[int, str], Dict[str, Tuple[int, int]]]] = {}


def load_font_meta(family: str, weight: int):
    key = (family, weight)
    if key in _FONT_CACHE:
        return _FONT_CACHE[key]
    path = FONTS_DIR / FONT_FILES[key]
    if not HAS_FONTTOOLS or not path.exists():
        _FONT_CACHE[key] = (path, None, 1000, {}, {})
        return _FONT_CACHE[key]
    tt = TTFont(str(path))
    upem = tt["head"].unitsPerEm
    cmap = tt.getBestCmap() or {}
    hmtx = tt["hmtx"].metrics
    _FONT_CACHE[key] = (path, tt, upem, cmap, hmtx)
    return _FONT_CACHE[key]


def measure_text(text: str, family: str, weight: int, size: float) -> float:
    """Measure rendered width in px using exact font hmtx advance widths."""
    _, _, upem, cmap, hmtx = load_font_meta(family, weight)
    if not hmtx or not cmap:
        factor = 0.60 if "Mono" in family else (0.56 if weight >= 700 else 0.52)
        return len(text) * size * factor
    total = 0.0
    fallback = hmtx.get("space", (int(upem * 0.5), 0))[0]
    for ch in text:
        gname = cmap.get(ord(ch))
        adv = hmtx[gname][0] if gname and gname in hmtx else fallback
        total += adv
    return (total / upem) * size


def subset_font_css(used_chars: Iterable[str], needed: List[Tuple[str, int]]) -> str:
    """Subset each requested font to the exact chars used and return @font-face CSS."""
    if not HAS_FONTTOOLS:
        return ""
    chars = "".join(sorted(set(used_chars) | {" ", "\u00a0", "·", "—", "-", ".", ",", ":", ";", "!", "?", "/", "%", "+", "#"}))
    rules: List[str] = []
    for family, weight in needed:
        path = FONTS_DIR / FONT_FILES[(family, weight)]
        if not path.exists():
            continue
        try:
            font = TTFont(str(path))
            options = ft_subset.Options()
            options.flavor = "woff"
            options.desubroutinize = True
            options.drop_tables = []
            subsetter = ft_subset.Subsetter(options=options)
            subsetter.populate(text=chars)
            subsetter.subset(font)
            buf = io.BytesIO()
            font.flavor = "woff"
            font.save(buf)
            b64 = base64.b64encode(buf.getvalue()).decode("ascii")
            rules.append(
                f"@font-face{{font-family:'{family}';font-style:normal;font-weight:{weight};"
                f"font-display:swap;src:url(data:font/woff;base64,{b64}) format('woff');}}"
            )
        except Exception as exc:
            print(f"[warn] Font subset failed for {family} {weight}: {exc}", file=sys.stderr)
    return "\n".join(rules)


def wrap_text(text: str, family: str, weight: int, size: float, max_width: float) -> List[str]:
    words = text.split()
    lines: List[str] = []
    cur = ""
    for w in words:
        cand = f"{cur} {w}".strip()
        if not cur or measure_text(cand, family, weight, size) <= max_width:
            cur = cand
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def esc(text: Any) -> str:
    return xml_escape(str(text), {'"': "&quot;", "'": "&#39;"})


# ==============================================================================
# ICONS & COLOUR HELPERS
# ==============================================================================

def load_icons() -> Dict[str, Dict[str, str]]:
    if ICONS_PATH.exists():
        return json.loads(ICONS_PATH.read_text(encoding="utf-8"))
    return {}


ICONS: Dict[str, Dict[str, str]] = load_icons()


def hex_to_rgb(hx: str) -> Tuple[int, int, int]:
    hx = hx.lstrip("#")
    if len(hx) == 3:
        hx = "".join(c * 2 for c in hx)
    return int(hx[0:2], 16), int(hx[2:4], 16), int(hx[4:6], 16)


def rgb_to_hex(r: int, g: int, b: int) -> str:
    return f"#{max(0,min(255,r)):02X}{max(0,min(255,g)):02X}{max(0,min(255,b)):02X}"


def luminance(hx: str) -> float:
    r, g, b = hex_to_rgb(hx)
    return (0.299 * r + 0.587 * g + 0.114 * b) / 255.0


def darken_if_light(hx: str, threshold: float = 0.72, target: float = 0.30) -> str:
    """Darken very light brand colours so they remain crisp on cream 3D spheres."""
    if not hx.startswith("#"):
        hx = "#" + hx
    lum = luminance(hx)
    if lum <= threshold:
        return hx
    r, g, b = hex_to_rgb(hx)
    scale = target / max(lum, 0.01)
    return rgb_to_hex(int(r * scale), int(g * scale), int(b * scale))


def shade_hex(hx: str, factor: float) -> str:
    r, g, b = hex_to_rgb(hx)
    return rgb_to_hex(int(r * factor), int(g * factor), int(b * factor))


def blend_hex(c1: str, c2: str, t: float) -> str:
    r1, g1, b1 = hex_to_rgb(c1)
    r2, g2, b2 = hex_to_rgb(c2)
    return rgb_to_hex(
        int(r1 + (r2 - r1) * t),
        int(g1 + (g2 - g1) * t),
        int(b1 + (b2 - b1) * t),
    )


def icon_path(slug: str, color: Optional[str] = None) -> Tuple[str, str]:
    info = ICONS.get(slug)
    if info:
        hx = info.get("hex", "141416")
        if not hx.startswith("#"):
            hx = "#" + hx
        return info["path"], (color if color else hx)
    # Minimal geometric fallback glyph (24x24)
    return "M12 2L2 7l10 5 10-5-10-5zM2 17l10 5 10-5M2 12l10 5 10-5", (color or TANGERINE)


def render_icon(slug: str, x: float, y: float, size: float, color: Optional[str] = None, opacity: float = 1.0) -> str:
    d, fill = icon_path(slug, color)
    scale = size / 24.0
    op = f' opacity="{opacity:.2f}"' if opacity < 0.999 else ""
    return f'<g transform="translate({x:.2f},{y:.2f}) scale({scale:.4f})"><path d="{esc(d)}" fill="{fill}"{op}/></g>'


# ==============================================================================
# DATA FETCHING (GraphQL -> REST -> Labelled Sample Fallback)
# ==============================================================================

def http_get_json(url: str, headers: Optional[Dict[str, str]] = None, timeout: int = 15) -> Any:
    hdrs = {"User-Agent": "dhirendrabam001-profile-cards/1.0"}
    if headers:
        hdrs.update(headers)
    req = urllib.request.Request(url, headers=hdrs)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def http_post_json(url: str, payload: Dict[str, Any], headers: Optional[Dict[str, str]] = None, timeout: int = 20) -> Any:
    data = json.dumps(payload).encode("utf-8")
    hdrs = {"User-Agent": "dhirendrabam001-profile-cards/1.0", "Content-Type": "application/json"}
    if headers:
        hdrs.update(headers)
    req = urllib.request.Request(url, data=data, headers=hdrs, method="POST")
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def http_get_bytes(url: str, timeout: int = 15) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": "dhirendrabam001-profile-cards/1.0"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read()


def make_sample_calendar(days: int = 371) -> List[Dict[str, Any]]:
    rng = random.Random(42)
    today = dt.date.today()
    start = today - dt.timedelta(days=days - 1)
    # Align start to Sunday so 53x7 grid is exact
    start -= dt.timedelta(days=(start.weekday() + 1) % 7)
    result = []
    cur = start
    while cur <= today:
        wave = 0.5 + 0.5 * math.sin((cur - start).days / 18.0)
        p = rng.random()
        if p < 0.34:
            cnt = 0
        elif p < 0.62:
            cnt = rng.randint(1, 3)
        elif p < 0.84:
            cnt = rng.randint(4, 7)
        elif p < 0.95:
            cnt = rng.randint(8, 13)
        else:
            cnt = int(14 + 10 * wave)
        level = 0 if cnt == 0 else (1 if cnt <= 2 else (2 if cnt <= 5 else (3 if cnt <= 9 else 4)))
        result.append({"date": cur.isoformat(), "count": cnt, "level": level})
        cur += dt.timedelta(days=1)
    return result


def fetch_achievements(username: str) -> Tuple[List[Dict[str, Any]], bool]:
    """Scrape public GitHub achievements from github.com/<user>?tab=achievements."""
    url = f"https://github.com/{username}?tab=achievements"
    try:
        raw = http_get_bytes(url, timeout=15).decode("utf-8", errors="ignore")
        # Look for achievement badges in alt attributes and nearby tier tags
        items: List[Dict[str, Any]] = []
        seen = set()
        for m in re.finditer(r'alt="Achievement:\s*([^"]+)"', raw):
            title = html.unescape(m.group(1)).strip()
            if title in seen:
                continue
            seen.add(title)
            snippet = raw[m.start():m.start() + 600]
            tier_m = re.search(r"achievement-tier-label[^>]*>\s*([^<\s]+)", snippet)
            tier = tier_m.group(1).strip() if tier_m else "x1"
            items.append({"name": title, "tier": tier})
        if items:
            return items, False
    except Exception as exc:
        print(f"[warn] Achievement scrape failed: {exc}", file=sys.stderr)
    return [], True


def fetch_github_data() -> Dict[str, Any]:
    """Fetch profile data via GraphQL (if token), else REST + clearly labelled sample calendar."""
    data: Dict[str, Any] = {
        "is_sample": False,
        "calendar_is_sample": False,
        "followers": 0,
        "stars": 0,
        "repos": 0,
        "contributed_to": 0,
        "commits": 0,
        "prs": 0,
        "issues": 0,
        "total_contributions": 0,
        "account_years": 0.0,
        "created_at": "2022-04-06T07:03:24Z",
        "avatar_url": "https://avatars.githubusercontent.com/u/103100457?v=4",
        "languages": [],
        "calendar": [],
        "repo_visibility": {},
        "achievements": [],
        "achievements_unavailable": True,
    }

    if GITHUB_TOKEN:
        query = """
        query($login: String!) {
          user(login: $login) {
            name
            avatarUrl
            createdAt
            followers { totalCount }
            repositories(ownerAffiliations: OWNER, isFork: false, first: 100, orderBy: {field: PUSHED_AT, direction: DESC}) {
              totalCount
              nodes {
                name
                isPrivate
                stargazerCount
                languages(first: 10, orderBy: {field: SIZE, direction: DESC}) {
                  edges {
                    size
                    node { name color }
                  }
                }
              }
            }
            repositoriesContributedTo(contributionTypes: [COMMIT, PULL_REQUEST, ISSUE]) { totalCount }
            pullRequests { totalCount }
            issues { totalCount }
            contributionsCollection {
              totalCommitContributions
              restrictedContributionsCount
              contributionCalendar {
                totalContributions
                weeks {
                  contributionDays {
                    date
                    contributionCount
                    contributionLevel
                  }
                }
              }
            }
          }
        }
        """
        level_map = {
            "NONE": 0,
            "FIRST_QUARTILE": 1,
            "SECOND_QUARTILE": 2,
            "THIRD_QUARTILE": 3,
            "FOURTH_QUARTILE": 4,
        }
        try:
            res = http_post_json(
                "https://api.github.com/graphql",
                {"query": query, "variables": {"login": USERNAME}},
                headers={"Authorization": f"bearer {GITHUB_TOKEN}"},
            )
            u = res.get("data", {}).get("user")
            if u:
                data["avatar_url"] = u.get("avatarUrl") or data["avatar_url"]
                data["created_at"] = u.get("createdAt") or data["created_at"]
                data["followers"] = u["followers"]["totalCount"]
                data["repos"] = u["repositories"]["totalCount"]
                data["contributed_to"] = u["repositoriesContributedTo"]["totalCount"]
                data["prs"] = u["pullRequests"]["totalCount"]
                data["issues"] = u["issues"]["totalCount"]
                cc = u["contributionsCollection"]
                data["commits"] = cc["totalCommitContributions"] + cc.get("restrictedContributionsCount", 0)
                cal = cc["contributionCalendar"]
                data["total_contributions"] = cal["totalContributions"]
                days = []
                for w in cal["weeks"]:
                    for d in w["contributionDays"]:
                        days.append({
                            "date": d["date"],
                            "count": d["contributionCount"],
                            "level": level_map.get(d["contributionLevel"], 0),
                        })
                data["calendar"] = days
                stars = 0
                lang_bytes: Dict[str, int] = {}
                for node in u["repositories"]["nodes"]:
                    stars += node.get("stargazerCount", 0)
                    data["repo_visibility"][node["name"]] = "Private" if node.get("isPrivate") else "Public"
                    for edge in node.get("languages", {}).get("edges", []):
                        lname = edge["node"]["name"]
                        lang_bytes[lname] = lang_bytes.get(lname, 0) + edge["size"]
                data["stars"] = stars
                total_b = sum(lang_bytes.values()) or 1
                sorted_langs = sorted(lang_bytes.items(), key=lambda kv: kv[1], reverse=True)
                data["languages"] = [
                    {"name": k, "bytes": v, "pct": round(100.0 * v / total_b, 1)}
                    for k, v in sorted_langs[:6]
                ]
        except Exception as exc:
            print(f"[warn] GraphQL fetch failed, falling back to REST: {exc}", file=sys.stderr)

    # REST fallback if GraphQL didn't populate repos/followers
    if not data["calendar"]:
        try:
            u = http_get_json(f"https://api.github.com/users/{USERNAME}")
            data["followers"] = u.get("followers", 0)
            data["repos"] = u.get("public_repos", 0)
            data["created_at"] = u.get("created_at", data["created_at"])
            data["avatar_url"] = u.get("avatar_url", data["avatar_url"])
            repos = http_get_json(f"https://api.github.com/users/{USERNAME}/repos?per_page=100&sort=updated")
            lang_counts: Dict[str, int] = {}
            stars = 0
            for r in repos:
                if not r.get("fork"):
                    stars += r.get("stargazers_count", 0)
                    data["repo_visibility"][r["name"]] = "Private" if r.get("private") else "Public"
                    lang = r.get("language")
                    if lang:
                        # Use repo size as a fair proxy when GraphQL bytes aren't available
                        lang_counts[lang] = lang_counts.get(lang, 0) + max(1, r.get("size", 1))
            data["stars"] = stars
            if not data["languages"] and lang_counts:
                tot = sum(lang_counts.values()) or 1
                data["languages"] = [
                    {"name": k, "bytes": v, "pct": round(100.0 * v / tot, 1)}
                    for k, v in sorted(lang_counts.items(), key=lambda kv: kv[1], reverse=True)[:6]
                ]
        except Exception as exc:
            print(f"[warn] REST fetch failed, using sample data: {exc}", file=sys.stderr)
            data["is_sample"] = True
            data["followers"] = 10
            data["repos"] = 36
            data["stars"] = 0
            data["languages"] = [
                {"name": "JavaScript", "bytes": 540, "pct": 54.0},
                {"name": "EJS", "bytes": 160, "pct": 16.0},
                {"name": "HTML", "bytes": 140, "pct": 14.0},
                {"name": "CSS", "bytes": 90, "pct": 9.0},
                {"name": "PHP", "bytes": 70, "pct": 7.0},
            ]

        data["calendar"] = make_sample_calendar()
        data["calendar_is_sample"] = True
        data["total_contributions"] = sum(d["count"] for d in data["calendar"])
        data["commits"] = int(data["total_contributions"] * 0.82)
        data["prs"] = 0
        data["issues"] = 0
        data["contributed_to"] = 0

    # Compute account age in years
    try:
        created = dt.datetime.fromisoformat(data["created_at"].replace("Z", "+00:00"))
        now = dt.datetime.now(dt.timezone.utc)
        data["account_years"] = max(0.1, round((now - created).days / 365.25, 2))
    except Exception:
        data["account_years"] = 4.0

    # Compute streaks from calendar
    cal = data["calendar"]
    cur_streak = 0
    cur_start = cur_end = ""
    best_streak = 0
    best_start = best_end = ""
    run = 0
    run_start = ""
    for d in cal:
        if d["count"] > 0:
            if run == 0:
                run_start = d["date"]
            run += 1
            if run > best_streak:
                best_streak = run
                best_start = run_start
                best_end = d["date"]
        else:
            run = 0
    # Current streak ending today or yesterday
    idx = len(cal) - 1
    if idx >= 0 and cal[idx]["count"] == 0 and idx > 0 and cal[idx - 1]["count"] > 0:
        idx -= 1
    c_end = cal[idx]["date"] if idx >= 0 else ""
    while idx >= 0 and cal[idx]["count"] > 0:
        cur_streak += 1
        cur_start = cal[idx]["date"]
        idx -= 1
    data["current_streak"] = cur_streak
    data["current_streak_range"] = (cur_start, c_end) if cur_streak > 0 else ("—", "—")
    data["longest_streak"] = best_streak
    data["longest_streak_range"] = (best_start, best_end) if best_streak > 0 else ("—", "—")

    # Achievements
    ach, unavail = fetch_achievements(USERNAME)
    data["achievements"] = ach
    data["achievements_unavailable"] = unavail
    return data


def load_avatar_assets(avatar_url: str, tile_grid: int = 24) -> Tuple[str, List[Tuple[int, int, str]]]:
    """Download avatar, return (circular base64 PNG data URI, list of ~450 sampled tile RGBs)."""
    img = None
    try:
        raw = http_get_bytes(avatar_url, timeout=15)
        if HAS_PIL:
            img = Image.open(io.BytesIO(raw)).convert("RGB")
    except Exception as exc:
        print(f"[warn] Avatar download failed, using monogram fallback: {exc}", file=sys.stderr)

    tiles: List[Tuple[int, int, str]] = []
    if HAS_PIL and img is not None:
        # Crop square center
        w, h = img.size
        s = min(w, h)
        left, top = (w - s) // 2, (h - s) // 2
        sq = img.crop((left, top, left + s, top + s))

        # High-res circular avatar
        hi = sq.resize((256, 256), Image.LANCZOS).convert("RGBA")
        mask = Image.new("L", (256, 256), 0)
        ImageDraw.Draw(mask).ellipse((0, 0, 255, 255), fill=255)
        hi.putalpha(mask)
        buf = io.BytesIO()
        hi.save(buf, format="PNG", optimize=True)
        data_uri = "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode("ascii")

        # Sample ~450 tiles inside circle (24x24 * pi/4 ≈ 452 tiles)
        small = sq.resize((tile_grid, tile_grid), Image.BILINEAR)
        px = small.load()
        cx = cy = (tile_grid - 1) / 2.0
        max_r = tile_grid / 2.0 - 0.1
        for gy in range(tile_grid):
            for gx in range(tile_grid):
                if math.hypot(gx - cx, gy - cy) <= max_r:
                    r, g, b = px[gx, gy]
                    tiles.append((gx, gy, rgb_to_hex(r, g, b)))
        return data_uri, tiles

    # Procedural warm fallback tiles if Pillow/network unavailable
    cx = cy = (tile_grid - 1) / 2.0
    max_r = tile_grid / 2.0 - 0.1
    palette = [TANGERINE, BUTTER, SAGE, BLUSH, "#2A2420", "#4A3A30"]
    for gy in range(tile_grid):
        for gx in range(tile_grid):
            d = math.hypot(gx - cx, gy - cy)
            if d <= max_r:
                c = palette[int((d / max_r) * (len(palette) - 1))]
                tiles.append((gx, gy, c))
    return "", tiles


# ==============================================================================
# SVG DOCUMENT WRAPPER
# ==============================================================================

def build_svg(
    width: int,
    height: int,
    defs: str,
    css: str,
    body: str,
    used_text: str,
    fonts: List[Tuple[str, int]],
    title: str,
    border: bool = True,
    bg: str = BG,
    radius: int = 18,
) -> str:
    font_css = subset_font_css(used_text, fonts)
    static_override = (
        ""
        if not STATIC
        else "*{animation:none !important;transition:none !important;}"
    )
    reduced_css = "@media (prefers-reduced-motion: reduce){*{animation:none !important;transition:none !important;}}"
    frame = (
        f'<rect x="0.5" y="0.5" width="{width - 1}" height="{height - 1}" rx="{radius}" '
        f'fill="{bg}" stroke="{BORDER}" stroke-width="1"/>'
        if border
        else f'<rect x="0" y="0" width="{width}" height="{height}" rx="{radius}" fill="{bg}"/>'
    )
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
        f'width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-label="{esc(title)}">\n'
        f"<title>{esc(title)}</title>\n"
        f"<defs>{defs}</defs>\n"
        f"<style>\n{font_css}\n{css}\n{reduced_css}\n{static_override}\n</style>\n"
        f"{frame}\n"
        f"{body}\n"
        f"</svg>\n"
    )


def write_card(filename: str, content: str) -> None:
    CARDS_DIR.mkdir(parents=True, exist_ok=True)
    (CARDS_DIR / filename).write_text(content, encoding="utf-8")


# ==============================================================================
# CARD 1: HEADER (1280 × 440)
# ==============================================================================

def render_header(data: Dict[str, Any], avatar_uri: str, tiles: List[Tuple[int, int, str]]) -> None:
    W, H = 1280, 440
    cx, cy = 230, 220
    av_r = 96
    tile_grid = 24
    tile_size = (av_r * 2) / tile_grid

    # Build 450 mosaic tiles that fly in from random --dx/--dy/--r offsets
    rng = random.Random(7)
    tile_rects = []
    for i, (gx, gy, hx) in enumerate(tiles):
        tx = cx - av_r + gx * tile_size
        ty = cy - av_r + gy * tile_size
        ang = rng.uniform(0, 2 * math.pi)
        dist = rng.uniform(55, 165)
        dx = math.cos(ang) * dist
        dy = math.sin(ang) * dist
        rot = rng.uniform(-160, 160)
        delay = (i % 45) * 0.018
        if STATIC:
            tile_rects.append(
                f'<rect x="{tx:.1f}" y="{ty:.1f}" width="{tile_size + 0.4:.1f}" height="{tile_size + 0.4:.1f}" fill="{hx}" opacity="0"/>'
            )
        else:
            tile_rects.append(
                f'<rect class="tile" style="--dx:{dx:.1f}px;--dy:{dy:.1f}px;--r:{rot:.0f}deg;animation-delay:{delay:.2f}s" '
                f'x="{tx:.1f}" y="{ty:.1f}" width="{tile_size + 0.4:.1f}" height="{tile_size + 0.4:.1f}" fill="{hx}"/>'
            )

    # 52 radial bars showing weekly contributions in heat colours
    cal = data["calendar"]
    weekly: List[int] = []
    for i in range(0, len(cal), 7):
        weekly.append(sum(d["count"] for d in cal[i:i + 7]))
    weekly = weekly[-52:]
    while len(weekly) < 52:
        weekly.insert(0, 0)
    max_w = max(weekly) or 1
    bars = []
    for i, cnt in enumerate(weekly):
        deg = (i / 52.0) * 360.0 - 90.0
        rad = math.radians(deg)
        r0 = 122
        blen = 6 + (cnt / max_w) * 26
        r1 = r0 + blen
        x0, y0 = cx + r0 * math.cos(rad), cy + r0 * math.sin(rad)
        x1, y1 = cx + r1 * math.cos(rad), cy + r1 * math.sin(rad)
        h_idx = 0 if cnt == 0 else min(5, 1 + int((cnt / max_w) * 4.5))
        bars.append(
            f'<line x1="{x0:.1f}" y1="{y0:.1f}" x2="{x1:.1f}" y2="{y1:.1f}" '
            f'stroke="{HEAT[h_idx]}" stroke-width="3.4" stroke-linecap="round"/>'
        )

    # 8 orbiting tech logos on a dashed circle (radius 168)
    orbit_r = 168
    orbit_items = []
    for i, slug in enumerate(CONFIG["header_orbit_icons"]):
        a = (i / 8.0) * 2 * math.pi
        ox = cx + orbit_r * math.cos(a)
        oy = cy + orbit_r * math.sin(a)
        _, raw_c = icon_path(slug)
        col = darken_if_light(raw_c, threshold=0.80, target=0.32)
        orbit_items.append(
            f'<g transform="translate({ox:.1f},{oy:.1f})">'
            f'<g class="orbit-counter">'
            f'<circle r="17" fill="#F3EEE6" stroke="{BORDER}" stroke-width="1"/>'
            f'{render_icon(slug, -9.5, -9.5, 19, col)}'
            f'</g></g>'
        )

    # Right side text
    rx = 468
    roles = CONFIG["roles"]
    role_spans = []
    for i, r in enumerate(roles):
        cls = f"role r{i}"
        rw = measure_text(r, "Fragment Mono", 400, 23)
        role_spans.append(
            f'<text class="{cls}" x="{rx}" y="198" font-family="Fragment Mono, monospace" font-size="23" fill="{TANGERINE}">{esc(r)}</text>'
        )
        if i == 0 and STATIC:
            role_spans.append(
                f'<rect x="{rx + rw + 6:.1f}" y="177" width="11" height="26" fill="{TANGERINE}"/>'
            )

    def fmt_num(n: int) -> str:
        return f"{n:,}"

    stats_data = [
        ("FOLLOWERS", fmt_num(data["followers"]), TANGERINE),
        ("STARS", fmt_num(data["stars"]), BUTTER),
        ("REPOS", fmt_num(data["repos"]), SAGE),
        ("YEARLY CONTRIBS", fmt_num(data["total_contributions"]) + ("*" if data["calendar_is_sample"] else ""), BLUSH),
    ]
    stat_cards = []
    sw = 180
    gap = 14
    for i, (lbl, val, col) in enumerate(stats_data):
        sx = rx + i * (sw + gap)
        stat_cards.append(
            f'<rect x="{sx}" y="316" width="{sw}" height="76" rx="12" fill="{BG_ELEV}" stroke="{BORDER}" stroke-width="1"/>'
            f'<rect x="{sx}" y="316" width="{sw}" height="3" rx="1.5" fill="{col}"/>'
            f'<text x="{sx + 16}" y="346" font-family="Fragment Mono, monospace" font-size="12.5" fill="{MUTED}" letter-spacing="0.8">{esc(lbl)}</text>'
            f'<text x="{sx + 16}" y="380" font-family="Bricolage Grotesque, sans-serif" font-weight="800" font-size="30" fill="{TEXT}">{esc(val)}</text>'
        )

    # Tiny hand-drawn line icons for location, college, learning
    meta_lines = [
        (232, CONFIG["location"],
         'M12 2C8.1 2 5 5.1 5 9c0 5.2 7 13 7 13s7-7.8 7-13c0-3.9-3.1-7-7-7zm0 9.5a2.5 2.5 0 110-5 2.5 2.5 0 010 5z'),
        (260, CONFIG["college"],
         'M12 3L1 9l11 6 9-4.9V17h2V9L12 3zm0 13L5 12.2v4.3C5 18.4 8.1 20 12 20s7-1.6 7-3.5v-4.3L12 16z'),
        (288, "Learning: " + CONFIG["learning"],
         'M12 2a7 7 0 00-4 12.7V17a1 1 0 001 1h6a1 1 0 001-1v-2.3A7 7 0 0012 2zm-2 18h4v1a1 1 0 01-1 1h-2a1 1 0 01-1-1v-1z'),
    ]
    meta_svg = []
    for my, mtext, mp in meta_lines:
        meta_svg.append(
            f'<g transform="translate({rx},{my - 15}) scale(0.76)"><path d="{mp}" fill="{MUTED}"/></g>'
            f'<text x="{rx + 28}" y="{my}" font-family="Bricolage Grotesque, sans-serif" font-weight="500" font-size="17" fill="{MUTED}">{esc(mtext)}</text>'
        )

    av_layer = (
        f'<image class="real-photo" href="{avatar_uri}" xlink:href="{avatar_uri}" '
        f'x="{cx - av_r}" y="{cy - av_r}" width="{av_r * 2}" height="{av_r * 2}" clip-path="url(#avClip)"/>'
        if avatar_uri
        else f'<circle class="real-photo" cx="{cx}" cy="{cy}" r="{av_r}" fill="#1E2024"/>'
             f'<text class="real-photo" x="{cx}" y="{cy + 20}" text-anchor="middle" font-family="Bricolage Grotesque, sans-serif" font-weight="800" font-size="56" fill="{TANGERINE}">DB</text>'
    )

    sample_note = (
        f'<text x="{W - 36}" y="418" text-anchor="end" font-family="Fragment Mono, monospace" font-size="10.5" fill="{MUTED}">* sample contribution data (no GITHUB_TOKEN)</text>'
        if data["calendar_is_sample"]
        else ""
    )

    defs = f"""
    <linearGradient id="ringGrad" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="{TANGERINE}"/>
      <stop offset="50%" stop-color="{BUTTER}"/>
      <stop offset="100%" stop-color="{SAGE}"/>
    </linearGradient>
    <linearGradient id="scanGrad" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#FFFFFF" stop-opacity="0"/>
      <stop offset="50%" stop-color="#FFFFFF" stop-opacity="0.48"/>
      <stop offset="100%" stop-color="#FFFFFF" stop-opacity="0"/>
    </linearGradient>
    <radialGradient id="hdrGlow" cx="18%" cy="50%" r="42%">
      <stop offset="0%" stop-color="{TANGERINE}" stop-opacity="0.16"/>
      <stop offset="60%" stop-color="{BUTTER}" stop-opacity="0.04"/>
      <stop offset="100%" stop-color="{BG}" stop-opacity="0"/>
    </radialGradient>
    <clipPath id="avClip"><circle cx="{cx}" cy="{cy}" r="{av_r}"/></clipPath>
    <clipPath id="hdrClip"><rect x="0" y="0" width="{W}" height="{H}" rx="18"/></clipPath>
    """

    css = f"""
    .spin-ring{{transform-box:fill-box;transform-origin:center;animation:spin 14s linear infinite;}}
    .orbit{{transform-origin:{cx}px {cy}px;animation:spin 32s linear infinite;}}
    .orbit-counter{{animation:spinRev 32s linear infinite;}}
    .tile{{transform-box:fill-box;transform-origin:center;animation:tileCycle 14s cubic-bezier(.22,.8,.28,1) infinite;}}
    .real-photo{{animation:photoCycle 14s ease-in-out infinite;}}
    .scan-bar{{animation:scanSweep 14s ease-in-out infinite;}}
    .cursor{{animation:blink 1s steps(1) infinite;}}
    .breath{{transform-origin:{cx}px {cy}px;animation:breathGlow 6s ease-in-out infinite;}}
    .beacon{{transform-origin:15px 14px;animation:beaconPing 2s ease-out infinite;}}
    @keyframes breathGlow{{0%,100%{{transform:scale(0.95);opacity:0.05;}}50%{{transform:scale(1.12);opacity:0.12;}}}}
    @keyframes beaconPing{{0%{{transform:scale(1);opacity:0.9;}}100%{{transform:scale(2.5);opacity:0;}}}}
    .role{{opacity:0;}}
    .r0{{opacity:1;animation:roleShow0 12s infinite;}}
    .r1{{animation:roleShow 12s infinite 3s;}}
    .r2{{animation:roleShow 12s infinite 6s;}}
    .r3{{animation:roleShow 12s infinite 9s;}}
    @keyframes spin{{to{{transform:rotate(360deg);}}}}
    @keyframes spinRev{{to{{transform:rotate(-360deg);}}}}
    @keyframes blink{{0%,49%{{opacity:1;}}50%,100%{{opacity:0;}}}}
    @keyframes roleShow0{{
      0%,22%{{opacity:1;transform:translateY(0);}}
      26%,96%{{opacity:0;transform:translateY(-4px);}}
      100%{{opacity:1;transform:translateY(0);}}
    }}
    @keyframes roleShow{{
      0%{{opacity:0;transform:translateY(4px);}}
      5%,22%{{opacity:1;transform:translateY(0);}}
      26%,100%{{opacity:0;transform:translateY(-4px);}}
    }}
    @keyframes tileCycle{{
      0%{{transform:translate(var(--dx),var(--dy)) rotate(var(--r)) scale(0.2);opacity:0;}}
      18%{{transform:translate(0,0) rotate(0deg) scale(1);opacity:1;}}
      30%{{transform:translate(0,0) rotate(0deg) scale(1);opacity:0;}}
      78%{{transform:translate(0,0) rotate(0deg) scale(1);opacity:0;}}
      94%,100%{{transform:translate(var(--dx),var(--dy)) rotate(var(--r)) scale(0.2);opacity:0;}}
    }}
    @keyframes photoCycle{{
      0%,16%{{opacity:0;}}
      28%,76%{{opacity:1;}}
      88%,100%{{opacity:0;}}
    }}
    @keyframes scanSweep{{
      0%,30%{{transform:translateX(-140px);opacity:0;}}
      34%{{opacity:1;}}
      52%{{transform:translateX(260px);opacity:0;}}
      100%{{transform:translateX(260px);opacity:0;}}
    }}
    """

    status_bubble = (
        f'<g transform="translate({cx + 66},{cy + 62})">'
        f'<rect x="0" y="0" width="96" height="28" rx="14" fill="{BG_ELEV}" stroke="{BORDER}" stroke-width="1"/>'
        f'<circle class="beacon" cx="15" cy="14" r="4.5" fill="none" stroke="{SAGE}" stroke-width="1.5"/>'
        f'<circle cx="15" cy="14" r="4.5" fill="{SAGE}"/>'
        f'<text x="27" y="18" font-family="Fragment Mono, monospace" font-size="11" fill="{TEXT}">Open</text>'
        f'</g>'
    )

    # Subtle ambient background dot matrix on right side for depth
    dots_bg = []
    for gx in range(440, W - 20, 44):
        for gy in range(28, H - 20, 44):
            dots_bg.append(f'<circle cx="{gx}" cy="{gy}" r="1.2" fill="{BORDER}" opacity="0.55"/>')

    body = f"""
    <rect x="0" y="0" width="{W}" height="{H}" rx="18" fill="url(#hdrGlow)" clip-path="url(#hdrClip)"/>
    <g clip-path="url(#hdrClip)">{''.join(dots_bg)}</g>
    <circle class="breath" cx="{cx}" cy="{cy}" r="158" fill="{TANGERINE}" opacity="0.06"/>
    <!-- Orbit dashed circle & logos -->
    <circle cx="{cx}" cy="{cy}" r="{orbit_r}" fill="none" stroke="{BORDER}" stroke-width="1.2" stroke-dasharray="5 6"/>
    <g class="orbit">{''.join(orbit_items)}</g>
    <!-- 52-week radial contribution bars -->
    <g>{''.join(bars)}</g>
    <!-- Spinning gradient ring -->
    <circle class="spin-ring" cx="{cx}" cy="{cy}" r="{av_r + 11}" fill="none" stroke="url(#ringGrad)" stroke-width="4" stroke-dasharray="320 42"/>
    <circle cx="{cx}" cy="{cy}" r="{av_r + 2}" fill="{BG}"/>
    <!-- Avatar mosaic & real photo -->
    <g clip-path="url(#avClip)">{''.join(tile_rects)}</g>
    {av_layer}
    <g clip-path="url(#avClip)">
      <rect class="scan-bar" x="{cx - av_r}" y="{cy - av_r}" width="46" height="{av_r * 2}" fill="url(#scanGrad)" transform="skewX(-18)"/>
    </g>
    {status_bubble}
    <!-- Right column -->
    <text x="{rx}" y="76" font-family="Fragment Mono, monospace" font-size="18" fill="{SAGE}">~/github $ whoami</text>
    <text x="{rx}" y="152" font-family="Bricolage Grotesque, sans-serif" font-weight="800" font-size="70" fill="{TEXT}">{esc(CONFIG["name"])}</text>
    {''.join(role_spans)}
    <rect class="cursor" x="{rx + measure_text(roles[0], 'Fragment Mono', 400, 23) + 10 if not STATIC else rx - 999:.1f}" y="177" width="10" height="26" fill="{TANGERINE}"/>
    <line x1="{rx}" y1="212" x2="{W - 44}" y2="212" stroke="{BORDER}" stroke-width="1"/>
    {''.join(meta_svg)}
    {''.join(stat_cards)}
    {sample_note}
    """

    used = (
        f"~/github $ whoami {CONFIG['name']} "
        + " ".join(roles)
        + f" {CONFIG['location']} {CONFIG['college']} Learning: {CONFIG['learning']} "
        + " ".join(l + v for l, v, _ in stats_data)
        + " Open * sample contribution data (no GITHUB_TOKEN) DB"
    )
    svg = build_svg(
        W, H, defs, css, body, used,
        [("Bricolage Grotesque", 500), ("Bricolage Grotesque", 800), ("Fragment Mono", 400)],
        f"{CONFIG['name']} — GitHub Profile Header",
    )
    write_card("header.svg", svg)


# ==============================================================================
# CARD 2: ABOUT AS A CHAT APP (1280 × 620)
# ==============================================================================

def render_about(avatar_uri: str) -> None:
    W, H = 1280, 620
    pad = 36
    bubbles_svg = []
    css_rules = []
    y = 94
    all_text = "online · usually replies in a commit ~/about-chat " + CONFIG["name"] + " "

    pairs = CONFIG["about_chat"]
    msg_idx = 0
    total_loop = 18.0
    timestamps = ["just now", "just now", "1m ago", "1m ago", "2m ago", "2m ago", "now", "now"]

    for q, a in pairs:
        for is_me, text in ((False, q), (True, a)):
            all_text += text + " " + timestamps[msg_idx] + " "
            max_bw = 760
            lines = wrap_text(text, "Bricolage Grotesque", 500, 20, max_bw - 44)
            tw = max(measure_text(ln, "Bricolage Grotesque", 500, 20) for ln in lines)
            bw = max(180, tw + 48)
            bh = len(lines) * 28 + 24
            bx = (W - pad - bw) if is_me else pad
            bg = TANGERINE if is_me else "#1E2025"
            fg = DARK_TEXT if is_me else TEXT
            stroke = "" if is_me else f'stroke="{BORDER}" stroke-width="1"'
            # Show first 4 bubbles (2 Q&A pairs) immediately so card feels rich at t=0
            if not STATIC:
                if msg_idx <= 3:
                    css_rules.append(
                        f"@keyframes msg{msg_idx}{{0%,92%{{opacity:1;transform:translateY(0);}}"
                        f"97%,99%{{opacity:0;transform:translateY(4px);}}100%{{opacity:1;transform:translateY(0);}}}}"
                        f".m{msg_idx}{{animation:msg{msg_idx} {total_loop:.0f}s ease-out infinite;}}"
                        f".d{msg_idx}{{opacity:0;}}"
                    )
                else:
                    msg_show = ((msg_idx - 3) * 10.0)
                    dot_start = max(0.0, msg_show - 8.0)
                    css_rules.append(
                        f"@keyframes msg{msg_idx}{{0%,{msg_show:.1f}%{{opacity:0;transform:translateY(8px);}}"
                        f"{min(92, msg_show + 4.0):.1f}%,92%{{opacity:1;transform:translateY(0);}}98%,100%{{opacity:0;}}}}"
                        f".m{msg_idx}{{animation:msg{msg_idx} {total_loop:.0f}s ease-out infinite;}}"
                        f"@keyframes dot{msg_idx}{{0%,{dot_start:.1f}%{{opacity:0;}}"
                        f"{dot_start + 1:.1f}%,{max(dot_start + 2.0, msg_show - 0.5):.1f}%{{opacity:1;}}"
                        f"{msg_show:.1f}%,100%{{opacity:0;}}}}"
                        f".d{msg_idx}{{animation:dot{msg_idx} {total_loop:.0f}s linear infinite;}}"
                    )
            ts_x = (bx - 10) if is_me else (bx + bw + 10)
            ts_anchor = "end" if is_me else "start"
            text_els = "".join(
                f'<text x="{bx + 24:.1f}" y="{y + 33 + li * 28}" font-family="Bricolage Grotesque, sans-serif" '
                f'font-weight="500" font-size="20" fill="{fg}">{esc(ln)}</text>'
                for li, ln in enumerate(lines)
            ) + f'<text x="{ts_x:.1f}" y="{y + bh - 8}" text-anchor="{ts_anchor}" font-family="Fragment Mono, monospace" font-size="12.5" fill="{MUTED}" opacity="0.72">{timestamps[msg_idx]}</text>'
            typing_x = bx + (bw - 56 if is_me else 0)
            dots = (
                f'<g class="d{msg_idx}" opacity="0">'
                f'<rect x="{typing_x:.1f}" y="{y + 4}" width="56" height="28" rx="14" fill="#1E2025" stroke="{BORDER}"/>'
                f'<circle class="b1" cx="{typing_x + 16:.1f}" cy="{y + 18}" r="3.5" fill="{MUTED}"/>'
                f'<circle class="b2" cx="{typing_x + 28:.1f}" cy="{y + 18}" r="3.5" fill="{MUTED}"/>'
                f'<circle class="b3" cx="{typing_x + 40:.1f}" cy="{y + 18}" r="3.5" fill="{MUTED}"/>'
                f'</g>'
                if not STATIC
                else ""
            )
            bubbles_svg.append(
                f'{dots}'
                f'<g class="m{msg_idx}">'
                f'<rect x="{bx:.1f}" y="{y}" width="{bw:.1f}" height="{bh}" rx="16" fill="{bg}" {stroke}/>'
                f'{text_els}'
                f'</g>'
            )
            y += bh + 15
            msg_idx += 1

    # Resize height tightly if needed
    H = max(560, y + 26)
    mini_av = (
        f'<image href="{avatar_uri}" xlink:href="{avatar_uri}" x="32" y="18" width="40" height="40" clip-path="url(#miniAv)"/>'
        if avatar_uri
        else f'<circle cx="52" cy="38" r="20" fill="#23262C"/><text x="52" y="44" text-anchor="middle" font-family="Bricolage Grotesque, sans-serif" font-weight="800" font-size="16" fill="{TANGERINE}">DB</text>'
    )
    defs = '<clipPath id="miniAv"><circle cx="52" cy="38" r="20"/></clipPath>'
    css = "\n".join(css_rules) + """
    .b1{animation:bounce 0.9s infinite 0s;}
    .b2{animation:bounce 0.9s infinite 0.15s;}
    .b3{animation:bounce 0.9s infinite 0.3s;}
    @keyframes bounce{0%,100%{transform:translateY(0);}50%{transform:translateY(-4px);}}
    """
    body = f"""
    <rect x="0.5" y="0.5" width="{W - 1}" height="74" rx="18" fill="{BG_ELEV}"/>
    <rect x="0.5" y="56" width="{W - 1}" height="19" fill="{BG_ELEV}"/>
    <line x1="0" y1="75" x2="{W}" y2="75" stroke="{BORDER}" stroke-width="1"/>
    {mini_av}
    <circle cx="67" cy="52" r="5.5" fill="{SAGE}" stroke="{BG_ELEV}" stroke-width="2"/>
    <text x="86" y="34" font-family="Bricolage Grotesque, sans-serif" font-weight="700" font-size="21" fill="{TEXT}">{esc(CONFIG["name"])}</text>
    <text x="86" y="57" font-family="Fragment Mono, monospace" font-size="14.5" fill="{SAGE}">online · usually replies in a commit</text>
    <text x="{W - 36}" y="45" text-anchor="end" font-family="Fragment Mono, monospace" font-size="14.5" fill="{MUTED}">~/about-chat</text>
    {''.join(bubbles_svg)}
    """
    svg = build_svg(
        W, H, defs, css, body, all_text + " DB",
        [("Bricolage Grotesque", 500), ("Bricolage Grotesque", 700), ("Bricolage Grotesque", 800), ("Fragment Mono", 400)],
        "About Dhirendra Bam — Chat",
    )
    write_card("about.svg", svg)


# ==============================================================================
# CARD 3: TECH STACK — 36 TOOLS ON 3 TILTED 3D RINGS (1280 × 560)
# ==============================================================================

def render_tech_stack() -> None:
    W, H = 1280, 560
    ring_centers = [(226, 310), (640, 310), (1054, 310)]
    rx_val, ry_val = 158, 70
    used = "TECH STACK 36 TOOLS · 3D ORBIT "

    defs = f"""
    <radialGradient id="sphereGrad" cx="35%" cy="28%" r="70%">
      <stop offset="0%" stop-color="#FFFFFF"/>
      <stop offset="55%" stop-color="#F1EAE0"/>
      <stop offset="88%" stop-color="#CBC2B4"/>
      <stop offset="100%" stop-color="#B7AD9E"/>
    </radialGradient>
    <filter id="ballShadow" x="-40%" y="-40%" width="180%" height="180%">
      <feDropShadow dx="0" dy="6" stdDeviation="5" flood-color="#000000" flood-opacity="0.55"/>
    </filter>
    """

    back_layers = []
    front_layers = []
    guides = []
    titles = []

    for r_idx, ring in enumerate(CONFIG["tech_rings"]):
        cx, cy = ring_centers[r_idx]
        col = ring["color"]
        used += ring["title"] + " "
        direction = 1 if r_idx % 2 == 0 else -1
        dur = 22.0 + r_idx * 4.0

        titles.append(
            f'<text x="{cx}" y="130" text-anchor="middle" font-family="Fragment Mono, monospace" font-size="16" fill="{col}" letter-spacing="2">{esc(ring["title"])}</text>'
            f'<text x="{cx}" y="514" text-anchor="middle" font-family="Fragment Mono, monospace" font-size="14" fill="{MUTED}">12 tools</text>'
        )
        # Back and front elliptical guide arcs + ambient spotlight
        guides.append(
            f'<ellipse cx="{cx}" cy="{cy + 42}" rx="{rx_val * 0.85:.0f}" ry="28" fill="{col}" fill-opacity="0.06"/>'
            f'<ellipse cx="{cx}" cy="{cy}" rx="{rx_val}" ry="{ry_val}" fill="none" stroke="{BORDER}" stroke-width="1.4" stroke-dasharray="4 6"/>'
            f'<ellipse cx="{cx}" cy="{cy}" rx="{rx_val * 0.56:.0f}" ry="{ry_val * 0.56:.0f}" fill="none" stroke="{col}" stroke-opacity="0.22" stroke-width="1.2" stroke-dasharray="8 6"/>'
        )
        # Center glowing hub core
        guides.append(
            f'<circle cx="{cx}" cy="{cy}" r="24" fill="{col}" fill-opacity="0.08"/>'
            f'<circle cx="{cx}" cy="{cy}" r="16" fill="{BG_ELEV}" stroke="{col}" stroke-opacity="0.72" stroke-width="1.6"/>'
            f'<circle cx="{cx}" cy="{cy}" r="5.5" fill="{col}"/>'
        )

        items = ring["items"]
        n = len(items)
        steps = 24
        for i, (label, slug) in enumerate(items):
            used += label + " "
            phase = (i / n) * 2 * math.pi
            d_path, raw_c = icon_path(slug)
            ic_col = darken_if_light(raw_c, threshold=0.72, target=0.28)
            ball_r = 22

            if STATIC:
                x = cx + rx_val * math.cos(phase)
                y = cy + ry_val * math.sin(phase)
                depth = (math.sin(phase) + 1.0) / 2.0  # 0 back, 1 front
                sc = 0.72 + 0.34 * depth
                op = 0.45 + 0.55 * depth
                elem = (
                    f'<g transform="translate({x:.1f},{y:.1f}) scale({sc:.3f})" opacity="{op:.2f}">'
                    f'<circle r="{ball_r}" fill="url(#sphereGrad)" filter="url(#ballShadow)"/>'
                    f'<ellipse cx="-7" cy="-9" rx="7" ry="4" fill="#FFFFFF" opacity="0.65" transform="rotate(-25,-7,-9)"/>'
                    f'{render_icon(slug, -11, -11, 22, ic_col)}'
                    f'</g>'
                )
                if depth < 0.5:
                    back_layers.append(elem)
                else:
                    front_layers.append(elem)
            else:
                tx_vals, sc_vals, op_vals = [], [], []
                for s in range(steps + 1):
                    ang = phase + direction * (s / steps) * 2 * math.pi
                    px = cx + rx_val * math.cos(ang)
                    py = cy + ry_val * math.sin(ang)
                    depth = (math.sin(ang) + 1.0) / 2.0
                    tx_vals.append(f"{px:.1f} {py:.1f}")
                    sc_vals.append(f"{0.68 + 0.36 * depth:.2f}")
                    op_vals.append(f"{0.38 + 0.62 * depth:.2f}")
                elem = (
                    f'<g>'
                    f'<animateTransform attributeName="transform" type="translate" dur="{dur:.1f}s" repeatCount="indefinite" values="{";".join(tx_vals)}"/>'
                    f'<animate attributeName="opacity" dur="{dur:.1f}s" repeatCount="indefinite" values="{";".join(op_vals)}"/>'
                    f'<g>'
                    f'<animateTransform attributeName="transform" type="scale" dur="{dur:.1f}s" repeatCount="indefinite" values="{";".join(sc_vals)}"/>'
                    f'<circle r="{ball_r}" fill="url(#sphereGrad)" filter="url(#ballShadow)"/>'
                    f'<ellipse cx="-7" cy="-9" rx="7" ry="4" fill="#FFFFFF" opacity="0.68" transform="rotate(-25,-7,-9)"/>'
                    f'{render_icon(slug, -11, -11, 22, ic_col)}'
                    f'</g></g>'
                )
                if math.sin(phase) < 0:
                    back_layers.append(elem)
                else:
                    front_layers.append(elem)

    # Compact legend strip at bottom showing all 36 names
    body = f"""
    <text x="40" y="52" font-family="Bricolage Grotesque, sans-serif" font-weight="800" font-size="32" fill="{TEXT}">Tech Stack</text>
    <text x="40" y="80" font-family="Fragment Mono, monospace" font-size="15.5" fill="{MUTED}">36 tools orbiting on three tilted 3D rings</text>
    <text x="{W - 40}" y="54" text-anchor="end" font-family="Fragment Mono, monospace" font-size="15" fill="{TANGERINE}">~/stack --3d</text>
    {''.join(titles)}
    {''.join(back_layers)}
    {''.join(guides)}
    {''.join(front_layers)}
    """
    svg = build_svg(
        W, H, defs, "", body, used + "36 tools orbiting on three tilted 3D rings ~/stack --3d 12 tools",
        [("Bricolage Grotesque", 800), ("Fragment Mono", 400)],
        "Tech Stack — 36 Tools",
    )
    write_card("tech-stack.svg", svg)


# ==============================================================================
# CARD 4A: GITHUB STATS — ISOMETRIC 3D BARS + FLIPPING RANK COIN (630 × 390)
# ==============================================================================

def compute_rank(data: Dict[str, Any]) -> str:
    score = (
        data["commits"] * 1.0
        + data["prs"] * 6.0
        + data["issues"] * 3.0
        + data["stars"] * 8.0
        + data["followers"] * 5.0
        + data["repos"] * 4.0
    )
    if score >= 2500:
        return "S"
    if score >= 1400:
        return "A+"
    if score >= 800:
        return "A"
    if score >= 450:
        return "A-"
    if score >= 200:
        return "B+"
    return "B"


def render_github_stats(data: Dict[str, Any]) -> None:
    W, H = 630, 390
    metrics = [
        ("Commits", data["commits"], TANGERINE),
        ("PRs", data["prs"], BUTTER),
        ("Issues", data["issues"], SAGE),
        ("Stars", data["stars"], BLUSH),
        ("Repos", data["repos"], "#E3A857"),
        ("Follow", data["followers"], "#A8C686"),
    ]
    max_log = max(math.log10(max(v, 0) + 1) for _, v, _ in metrics) or 1.0
    bars = []
    base_y = 316
    bw = 38
    dx, dy = 14, -9  # iso extrusion
    start_x = 46
    spacing = 58
    used = "GitHub Stats ~/stats "

    for i, (lbl, val, col) in enumerate(metrics):
        used += f"{lbl} {val} "
        h_ratio = math.log10(max(val, 0) + 1) / max_log
        bh = max(14, int(185 * h_ratio))
        x = start_x + i * spacing
        top_y = base_y - bh
        right_col = shade_hex(col, 0.72)
        top_col = blend_hex(col, "#FFFFFF", 0.22)
        cls = f"bar b{i}"
        bars.append(
            f'<g class="{cls}">'
            f'<polygon points="{x},{top_y} {x + bw},{top_y} {x + bw},{base_y} {x},{base_y}" fill="{col}"/>'
            f'<polygon points="{x + bw},{top_y} {x + bw + dx},{top_y + dy} {x + bw + dx},{base_y + dy} {x + bw},{base_y}" fill="{right_col}"/>'
            f'<polygon points="{x},{top_y} {x + dx},{top_y + dy} {x + bw + dx},{top_y + dy} {x + bw},{top_y}" fill="{top_col}"/>'
            f'</g>'
            f'<text x="{x + bw / 2 + 5:.1f}" y="{top_y - 16}" text-anchor="middle" font-family="Fragment Mono, monospace" font-size="13.5" fill="{TEXT}">{val}</text>'
            f'<text x="{x + bw / 2:.1f}" y="{base_y + 26}" text-anchor="middle" font-family="Fragment Mono, monospace" font-size="12.5" fill="{MUTED}">{lbl}</text>'
        )

    rank = compute_rank(data)
    used += f"RANK {rank} S A+ A A- B+ B {data['account_years']:.1f}y"

    defs = f"""
    <linearGradient id="coinGold" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#FFF0A8"/>
      <stop offset="38%" stop-color="{BUTTER}"/>
      <stop offset="75%" stop-color="#D4952A"/>
      <stop offset="100%" stop-color="#8A5E14"/>
    </linearGradient>
    <radialGradient id="coinGlow" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="{BUTTER}" stop-opacity="0.28"/>
      <stop offset="100%" stop-color="{BUTTER}" stop-opacity="0"/>
    </radialGradient>
    """
    css = f"""
    .coin{{transform-origin:512px 206px;animation:coinFlip 6s ease-in-out infinite;}}
    @keyframes coinFlip{{
      0%,35%{{transform:scaleX(1);}}
      48%{{transform:scaleX(0.08);}}
      62%,100%{{transform:scaleX(1);}}
    }}
    .bar{{transform-box:fill-box;transform-origin:bottom center;animation:barPulse 4s ease-in-out infinite;}}
    .b1{{animation-delay:0.2s;}}.b2{{animation-delay:0.4s;}}.b3{{animation-delay:0.6s;}}.b4{{animation-delay:0.8s;}}.b5{{animation-delay:1.0s;}}
    @keyframes barPulse{{0%,100%{{transform:scaleY(1);}}50%{{transform:scaleY(0.94);}}}}
    """
    body = f"""
    <text x="32" y="50" font-family="Bricolage Grotesque, sans-serif" font-weight="800" font-size="28" fill="{TEXT}">GitHub Stats</text>
    <text x="{W - 32}" y="48" text-anchor="end" font-family="Fragment Mono, monospace" font-size="14" fill="{TANGERINE}">~/stats</text>
    <line x1="32" y1="316" x2="404" y2="316" stroke="{BORDER}" stroke-width="1.4"/>
    {''.join(bars)}
    <!-- 3D Rank Coin -->
    <circle cx="512" cy="206" r="88" fill="url(#coinGlow)"/>
    <g class="coin">
      <ellipse cx="516" cy="212" rx="64" ry="64" fill="#6F4C10"/>
      <circle cx="512" cy="206" r="64" fill="url(#coinGold)" stroke="#FFF0B5" stroke-width="2"/>
      <circle cx="512" cy="206" r="52" fill="none" stroke="#8A5E14" stroke-width="2" stroke-dasharray="6 4"/>
      <text x="512" y="224" text-anchor="middle" font-family="Bricolage Grotesque, sans-serif" font-weight="800" font-size="56" fill="#2A1C04">{esc(rank)}</text>
    </g>
    <text x="512" y="304" text-anchor="middle" font-family="Fragment Mono, monospace" font-size="13.5" fill="{BUTTER}" letter-spacing="2">RANK</text>
    <text x="512" y="328" text-anchor="middle" font-family="Fragment Mono, monospace" font-size="12.5" fill="{MUTED}">{data['account_years']:.1f} yrs on GitHub</text>
    """
    svg = build_svg(
        W, H, defs, css, body, used + " yrs on GitHub",
        [("Bricolage Grotesque", 800), ("Fragment Mono", 400)],
        "GitHub Stats",
    )
    write_card("github-stats.svg", svg)


# ==============================================================================
# CARD 4B: MOST USED LANGUAGES — TILTED 3D DONUT (630 × 390)
# ==============================================================================

def render_languages(data: Dict[str, Any]) -> None:
    W, H = 630, 390
    langs = data["languages"][:6]
    if not langs:
        langs = [{"name": "JavaScript", "pct": 100.0}]
    cx, cy = 200, 212
    rx, ry = 132, 74
    irx, iry = 66, 37
    depth = 28

    total = sum(l["pct"] for l in langs) or 100.0
    ang = -math.pi / 2
    walls = []
    tops = []
    legend = []
    used = "Most Used Languages ~/langs "

    for i, lang in enumerate(langs):
        col = LANG_PALETTE[i % len(LANG_PALETTE)]
        used += f"{lang['name']} {lang['pct']:.1f}% "
        sweep = (lang["pct"] / total) * 2 * math.pi
        a0, a1 = ang, ang + sweep
        ang = a1

        # Outer arc points
        segs = max(10, int(sweep * 14))
        pts_o_t = [(cx + rx * math.cos(a0 + (a1 - a0) * k / segs), cy + ry * math.sin(a0 + (a1 - a0) * k / segs)) for k in range(segs + 1)]
        pts_i_t = [(cx + irx * math.cos(a1 - (a1 - a0) * k / segs), cy + iry * math.sin(a1 - (a1 - a0) * k / segs)) for k in range(segs + 1)]
        path_top = (
            f"M {pts_o_t[0][0]:.1f},{pts_o_t[0][1]:.1f} "
            + " ".join(f"L {x:.1f},{y:.1f}" for x, y in pts_o_t[1:])
            + f" L {pts_i_t[0][0]:.1f},{pts_i_t[0][1]:.1f} "
            + " ".join(f"L {x:.1f},{y:.1f}" for x, y in pts_i_t[1:])
            + " Z"
        )
        # Front-facing wall extrusion for lower half (sin > 0)
        pts_o_b = [(x, y + depth) for x, y in pts_o_t]
        wall_d = (
            f"M {pts_o_t[0][0]:.1f},{pts_o_t[0][1]:.1f} "
            + " ".join(f"L {x:.1f},{y:.1f}" for x, y in pts_o_t[1:])
            + " ".join(f"L {x:.1f},{y:.1f}" for x, y in reversed(pts_o_b))
            + " Z"
        )
        cls = "top-slice" if i == 0 else "slice"
        walls.append(f'<path class="{cls}" d="{wall_d}" fill="{shade_hex(col, 0.62)}"/>')
        tops.append(f'<path class="{cls}" d="{path_top}" fill="{col}" stroke="{BG}" stroke-width="1.2"/>')

        ly = 110 + i * 44
        bar_max = 198
        bar_fill = max(8, bar_max * (lang["pct"] / 100.0))
        legend.append(
            f'<rect x="382" y="{ly}" width="12" height="12" rx="3.5" fill="{col}"/>'
            f'<text x="404" y="{ly + 11}" font-family="Bricolage Grotesque, sans-serif" font-weight="700" font-size="17" fill="{TEXT}">{esc(lang["name"])}</text>'
            f'<text x="{W - 36}" y="{ly + 11}" text-anchor="end" font-family="Fragment Mono, monospace" font-size="15" fill="{MUTED}">{lang["pct"]:.1f}%</text>'
            f'<rect x="382" y="{ly + 20}" width="{bar_max}" height="4" rx="2" fill="#1E2026"/>'
            f'<rect x="382" y="{ly + 20}" width="{bar_fill:.1f}" height="4" rx="2" fill="{col}"/>'
        )

    css = """
    .top-slice{animation:lift 4.5s ease-in-out infinite;}
    @keyframes lift{0%,100%{transform:translateY(0);}45%,60%{transform:translateY(-11px);}}
    """
    body = f"""
    <text x="32" y="50" font-family="Bricolage Grotesque, sans-serif" font-weight="800" font-size="28" fill="{TEXT}">Most Used Languages</text>
    <text x="{W - 32}" y="48" text-anchor="end" font-family="Fragment Mono, monospace" font-size="14" fill="{BUTTER}">~/langs</text>
    <ellipse cx="{cx}" cy="{cy + depth + 10}" rx="{rx + 4}" ry="{ry}" fill="#000000" opacity="0.4"/>
    {''.join(walls)}
    {''.join(tops)}
    <text x="{cx}" y="{cy + 4}" text-anchor="middle" font-family="Fragment Mono, monospace" font-size="11" fill="{MUTED}">TOP</text>
    <text x="{cx}" y="{cy + 20}" text-anchor="middle" font-family="Bricolage Grotesque, sans-serif" font-weight="800" font-size="14" fill="{TEXT}">{esc(langs[0]["name"])}</text>
    {''.join(legend)}
    """
    svg = build_svg(
        W, H, "", css, body, used + "TOP",
        [("Bricolage Grotesque", 700), ("Bricolage Grotesque", 800), ("Fragment Mono", 400)],
        "Most Used Languages",
    )
    write_card("languages.svg", svg)


# ==============================================================================
# CARD 5: STREAK CARD (1280 × 240)
# ==============================================================================

def render_streak(data: Dict[str, Any]) -> None:
    W, H = 1280, 240
    total = data["total_contributions"]
    cur = data["current_streak"]
    best = data["longest_streak"]
    cal = data["calendar"]
    total_range = f"{cal[0]['date']} → {cal[-1]['date']}" if cal else "—"
    cur_range = f"{data['current_streak_range'][0]} → {data['current_streak_range'][1]}"
    best_range = f"{data['longest_streak_range'][0]} → {data['longest_streak_range'][1]}"

    ring_r = 68
    circum = 2 * math.pi * ring_r
    pct = min(1.0, cur / max(best, 1)) if cur > 0 else 0.08
    dash = circum * pct

    css = f"""
    .flame{{transform-origin:640px 84px;animation:flicker 1.4s ease-in-out infinite;}}
    .spark1{{animation:sparkRise 2.2s ease-out infinite;}}
    .spark2{{animation:sparkRise 2.6s ease-out infinite 0.7s;}}
    .spark3{{animation:sparkRise 2.0s ease-out infinite 1.3s;}}
    @keyframes sparkRise{{0%{{transform:translateY(0) scale(1);opacity:0.95;}}100%{{transform:translateY(-28px) scale(0.2);opacity:0;}}}}
    @keyframes flicker{{
      0%,100%{{transform:scale(1) rotate(0deg);}}
      35%{{transform:scale(1.08,0.95) rotate(-3deg);}}
      70%{{transform:scale(0.96,1.06) rotate(3deg);}}
    }}
    .ring-prog{{animation:ringDraw 1.6s ease-out both;}}
    @keyframes ringDraw{{from{{stroke-dashoffset:{circum:.1f};}}to{{stroke-dashoffset:{circum - dash:.1f};}}}}
    """
    used = f"TOTAL CONTRIBUTIONS {total:,} {total_range} CURRENT STREAK {cur} {cur_range} LONGEST STREAK {best} {best_range} days"
    defs = f'<radialGradient id="streakGlow" cx="50%" cy="48%" r="28%"><stop offset="0%" stop-color="{TANGERINE}" stop-opacity="0.18"/><stop offset="100%" stop-color="{BG}" stop-opacity="0"/></radialGradient>'
    body = f"""
    <circle cx="640" cy="116" r="120" fill="url(#streakGlow)"/>
    <!-- Left: Total Contributions -->
    <text x="230" y="76" text-anchor="middle" font-family="Fragment Mono, monospace" font-size="15" fill="{MUTED}" letter-spacing="1.2">TOTAL CONTRIBUTIONS</text>
    <text x="230" y="138" text-anchor="middle" font-family="Bricolage Grotesque, sans-serif" font-weight="800" font-size="58" fill="{TEXT}">{total:,}</text>
    <text x="230" y="178" text-anchor="middle" font-family="Fragment Mono, monospace" font-size="14.5" fill="{SAGE}">{esc(total_range)}</text>
    <line x1="436" y1="42" x2="436" y2="198" stroke="{BORDER}" stroke-width="1"/>
    <!-- Center: Current Streak + Flame + Sparks + Ring -->
    <circle cx="640" cy="116" r="{ring_r}" fill="none" stroke="{BORDER}" stroke-width="8"/>
    <circle class="ring-prog" cx="640" cy="116" r="{ring_r}" fill="none" stroke="{TANGERINE}" stroke-width="8" stroke-linecap="round"
            stroke-dasharray="{circum:.1f}" stroke-dashoffset="{circum - dash:.1f}" transform="rotate(-90 640 116)"/>
    <circle class="spark1" cx="630" cy="64" r="2.5" fill="{BUTTER}"/>
    <circle class="spark2" cx="650" cy="66" r="2.0" fill="{TANGERINE}"/>
    <circle class="spark3" cx="640" cy="58" r="2.2" fill="{BUTTER}"/>
    <g class="flame">
      <path d="M640 58 C652 72, 658 80, 654 92 C650 100, 644 102, 640 102 C636 102, 630 100, 626 92 C622 80, 630 70, 640 58 Z" fill="{TANGERINE}"/>
      <path d="M640 70 C646 78, 649 83, 647 91 C645 96, 642 97, 640 97 C638 97, 635 96, 633 91 C631 83, 635 77, 640 70 Z" fill="{BUTTER}"/>
    </g>
    <text x="640" y="142" text-anchor="middle" font-family="Bricolage Grotesque, sans-serif" font-weight="800" font-size="44" fill="{TANGERINE}">{cur}</text>
    <text x="640" y="206" text-anchor="middle" font-family="Fragment Mono, monospace" font-size="13.5" fill="{TEXT}" letter-spacing="1.2">CURRENT STREAK · {esc(cur_range)}</text>
    <line x1="844" y1="42" x2="844" y2="198" stroke="{BORDER}" stroke-width="1"/>
    <!-- Right: Longest Streak -->
    <text x="1050" y="76" text-anchor="middle" font-family="Fragment Mono, monospace" font-size="15" fill="{MUTED}" letter-spacing="1.2">LONGEST STREAK</text>
    <text x="1050" y="138" text-anchor="middle" font-family="Bricolage Grotesque, sans-serif" font-weight="800" font-size="58" fill="{BUTTER}">{best}</text>
    <text x="1050" y="178" text-anchor="middle" font-family="Fragment Mono, monospace" font-size="14.5" fill="{MUTED}">{esc(best_range)}</text>
    """
    svg = build_svg(
        W, H, defs, css, body, used,
        [("Bricolage Grotesque", 800), ("Fragment Mono", 400)],
        "Contribution Streak",
    )
    write_card("streak.svg", svg)


# ==============================================================================
# CARD 6: CONTRIBUTION TETRIS (1280 × 360)
# ==============================================================================

def render_contribution_tetris(data: Dict[str, Any]) -> None:
    W, H = 1280, 360
    cal = data["calendar"][-371:]
    cell = 17
    gap = 4.5
    step = cell + gap
    ox, oy = 86, 146

    weeks: List[List[Dict[str, Any]]] = []
    for i in range(0, len(cal), 7):
        weeks.append(cal[i:i + 7])
    weeks = weeks[-53:]
    n_weeks = len(weeks)

    # Find busiest day & today
    busiest = max(cal, key=lambda d: d["count"]) if cal else {"date": "", "count": 0}
    b_col = b_row = 0
    cells_svg = []
    month_labels = []
    last_month = ""
    used = "Contribution Tetris ~/tetris Less More Sun Mon Tue Wed Thu Fri Sat "

    for wc, week in enumerate(weeks):
        if week:
            m = week[0]["date"][:7]
            if m != last_month:
                last_month = m
                mname = dt.date.fromisoformat(week[0]["date"]).strftime("%b")
                month_labels.append(
                    f'<text x="{ox + wc * step:.1f}" y="{oy - 12}" font-family="Fragment Mono, monospace" font-size="13.5" fill="{MUTED}">{mname}</text>'
                )
                used += mname + " "
        for r, d in enumerate(week):
            cx = ox + wc * step
            cy = oy + r * step
            if d["date"] == busiest["date"]:
                b_col, b_row = wc, r
            col = HEAT[min(5, max(0, d["level"]))]
            is_today = (wc == n_weeks - 1 and r == len(week) - 1)
            delay = wc * 0.14
            if STATIC:
                cells_svg.append(
                    f'<rect x="{cx:.1f}" y="{cy:.1f}" width="{cell}" height="{cell}" rx="4" fill="{col}"/>'
                )
            else:
                cells_svg.append(
                    f'<rect class="tcell" style="animation-delay:{delay:.2f}s" '
                    f'x="{cx:.1f}" y="{cy:.1f}" width="{cell}" height="{cell}" rx="4" fill="{col}"/>'
                )
            if is_today:
                cells_svg.append(
                    f'<rect class="today" x="{cx - 2:.1f}" y="{cy - 2:.1f}" width="{cell + 4}" height="{cell + 4}" rx="5" '
                    f'fill="none" stroke="{TANGERINE}" stroke-width="2"/>'
                )

    day_labels = "".join(
        f'<text x="{ox - 14}" y="{oy + r * step + 13}" text-anchor="end" font-family="Fragment Mono, monospace" font-size="13" fill="{MUTED}">{lbl}</text>'
        for r, lbl in [(1, "Mon"), (3, "Wed"), (5, "Fri")]
    )

    # Busiest peak pill placed cleanly in the top header bar (zero overlap with month labels)
    tip_text = f"Peak: {busiest['count']} on {busiest['date']}"
    used += tip_text + " "
    tip_w = measure_text(tip_text, "Fragment Mono", 400, 13.5) + 32
    tooltip = (
        f'<g>'
        f'<rect x="{W - 210 - tip_w:.1f}" y="26" width="{tip_w:.1f}" height="28" rx="14" fill="#1E2025" stroke="{TANGERINE}" stroke-width="1"/>'
        f'<text x="{W - 210 - tip_w / 2:.1f}" y="45" text-anchor="middle" font-family="Fragment Mono, monospace" font-size="13.5" fill="{TEXT}">{esc(tip_text)}</text>'
        f'</g>'
    )

    # Less -> More legend
    leg_x = W - 210
    legend = f'<text x="{leg_x - 8}" y="330" text-anchor="end" font-family="Fragment Mono, monospace" font-size="13.5" fill="{MUTED}">Less</text>'
    for i, hc in enumerate(HEAT):
        legend += f'<rect x="{leg_x + i * 20}" y="317" width="14" height="14" rx="3" fill="{hc}"/>'
    legend += f'<text x="{leg_x + len(HEAT) * 20 + 6}" y="330" font-family="Fragment Mono, monospace" font-size="13.5" fill="{MUTED}">More</text>'

    # Gantry crane riding rail above grid
    rail_y = 82
    grid_w = n_weeks * step
    defs = f"""
    <linearGradient id="sweepG" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#FFFFFF" stop-opacity="0"/>
      <stop offset="50%" stop-color="{BUTTER}" stop-opacity="0.35"/>
      <stop offset="100%" stop-color="#FFFFFF" stop-opacity="0"/>
    </linearGradient>
    """
    css = f"""
    .tcell{{transform-box:fill-box;transform-origin:center;animation:dropIn 16s cubic-bezier(.22,.85,.35,1.15) infinite;}}
    @keyframes dropIn{{
      0%{{transform:translateY(-54px) scale(0.8);opacity:0;}}
      8%,72%{{transform:translateY(0) scale(1);opacity:1;}}
      84%{{transform:scale(1.22);opacity:0;}}
      100%{{transform:translateY(-54px) scale(0.8);opacity:0;}}
    }}
    .crane{{animation:ride 16s ease-in-out infinite;}}
    @keyframes ride{{
      0%{{transform:translateX(0px);}}
      52%{{transform:translateX({grid_w - 22:.1f}px);}}
      72%,100%{{transform:translateX(0px);}}
    }}
    .today{{animation:pulse 1.8s ease-in-out infinite;}}
    @keyframes pulse{{0%,100%{{opacity:1;}}50%{{opacity:0.35;}}}}
    .sweep{{animation:swp 16s linear infinite;}}
    @keyframes swp{{0%,55%{{transform:translateX(-160px);opacity:0;}}60%{{opacity:1;}}76%{{transform:translateX({W}px);opacity:0;}}100%{{opacity:0;}}}}
    """
    body = f"""
    <text x="36" y="48" font-family="Bricolage Grotesque, sans-serif" font-weight="800" font-size="32" fill="{TEXT}">Contribution Tetris</text>
    <text x="{W - 36}" y="46" text-anchor="end" font-family="Fragment Mono, monospace" font-size="14.5" fill="{SAGE}">~/tetris · 53×7</text>
    <!-- Crane rail -->
    <line x1="{ox - 8}" y1="{rail_y}" x2="{ox + grid_w + 8:.1f}" y2="{rail_y}" stroke="#3B4048" stroke-width="4" stroke-linecap="round"/>
    <g class="crane">
      <rect x="{ox - 10}" y="{rail_y - 12}" width="26" height="16" rx="3" fill="{BUTTER}"/>
      <line x1="{ox + 3}" y1="{rail_y + 4}" x2="{ox + 3}" y2="{rail_y + 24}" stroke="{MUTED}" stroke-width="1.8"/>
      <path d="M{ox - 5} {rail_y + 24} L{ox + 11} {rail_y + 24} L{ox + 8} {rail_y + 32} M{ox - 5} {rail_y + 24} L{ox - 2} {rail_y + 32}" fill="none" stroke="{TANGERINE}" stroke-width="2"/>
      <rect x="{ox - 3}" y="{rail_y + 27}" width="12" height="12" rx="2" fill="{SAGE}"/>
    </g>
    {''.join(month_labels)}
    {day_labels}
    {''.join(cells_svg)}
    <rect class="sweep" x="0" y="{oy}" width="140" height="{7 * step:.1f}" fill="url(#sweepG)"/>
    {tooltip}
    {legend}
    <text x="{ox}" y="330" font-family="Fragment Mono, monospace" font-size="13.5" fill="{MUTED}">{"Sample data — set GITHUB_TOKEN for live grid" if data["calendar_is_sample"] else "Live 53-week GitHub contribution grid"}</text>
    """
    svg = build_svg(
        W, H, defs, css, body,
        used + "53×7 Sample data — set GITHUB_TOKEN for live grid Live 53-week GitHub contribution grid",
        [("Bricolage Grotesque", 800), ("Fragment Mono", 400)],
        "Contribution Tetris",
    )
    write_card("contribution-tetris.svg", svg)


# ==============================================================================
# CARD 7: CONTRIBUTION ACTIVITY — 60-DAY 3D RIBBON (1280 × 360)
# ==============================================================================

def render_contribution_activity(data: Dict[str, Any]) -> None:
    W, H = 1280, 360
    last60 = data["calendar"][-60:]
    if not last60:
        last60 = [{"date": "2026-01-01", "count": 0}] * 60
    max_c = max(d["count"] for d in last60) or 1
    peak = max(last60, key=lambda d: d["count"])
    peak_idx = last60.index(peak)

    x0, x1 = 92, W - 92
    floor_y = 296
    max_h = 175
    dx, dy = 26, -24  # isometric roof depth

    pts = []
    for i, d in enumerate(last60):
        px = x0 + (i / max(len(last60) - 1, 1)) * (x1 - x0)
        py = floor_y - (d["count"] / max_c) * max_h
        pts.append((px, py, d["count"]))

    # Isometric floor grid
    grid = []
    for i in range(0, 13):
        gx = x0 + (i / 12.0) * (x1 - x0)
        grid.append(f'<line x1="{gx:.1f}" y1="{floor_y}" x2="{gx + dx:.1f}" y2="{floor_y + dy}" stroke="{BORDER}" stroke-width="1"/>')
    for j in range(0, 4):
        t = j / 3.0
        gy = floor_y + t * dy
        grid.append(f'<line x1="{x0 + t * dx:.1f}" y1="{gy:.1f}" x2="{x1 + t * dx:.1f}" y2="{gy:.1f}" stroke="{BORDER}" stroke-width="1"/>')

    # Roof quads shaded butter -> tangerine by height
    roofs = []
    for i in range(len(pts) - 1):
        xa, ya, ca = pts[i]
        xb, yb, cb = pts[i + 1]
        h_norm = ((ca + cb) / 2.0) / max_c
        rcol = blend_hex(BUTTER, TANGERINE, h_norm)
        roofs.append(
            f'<polygon points="{xa:.1f},{ya:.1f} {xb:.1f},{yb:.1f} {xb + dx:.1f},{yb + dy:.1f} {xa + dx:.1f},{ya + dy:.1f}" '
            f'fill="{rcol}" fill-opacity="0.92" stroke="{shade_hex(rcol, 0.72)}" stroke-width="0.6"/>'
        )

    front_d = (
        f"M {x0:.1f},{floor_y} "
        + " ".join(f"L {x:.1f},{y:.1f}" for x, y, _ in pts)
        + f" L {x1:.1f},{floor_y} Z"
    )
    ridge_d = f"M {pts[0][0]:.1f},{pts[0][1]:.1f} " + " ".join(f"L {x:.1f},{y:.1f}" for x, y, _ in pts[1:])

    px_pk, py_pk, _ = pts[peak_idx]
    pk_lbl = f"Peak: {peak['count']} ({peak['date'][5:]})"
    used = f"Contribution Activity Last 60 days ~/activity {pk_lbl} {last60[0]['date']} {last60[-1]['date']}"

    defs = f"""
    <linearGradient id="ribFront" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="{TANGERINE}" stop-opacity="0.92"/>
      <stop offset="100%" stop-color="#2A1B12" stop-opacity="0.95"/>
    </linearGradient>
    """
    rider = (
        f'<g><animateMotion dur="7s" repeatCount="indefinite" path="{ridge_d}"/>'
        f'<circle r="13" fill="{TANGERINE}" fill-opacity="0.28"/>'
        f'<circle r="6" fill="{TEXT}" stroke="{TANGERINE}" stroke-width="2.5"/></g>'
        if not STATIC
        else f'<circle cx="{px_pk:.1f}" cy="{py_pk:.1f}" r="13" fill="{TANGERINE}" fill-opacity="0.28"/><circle cx="{px_pk:.1f}" cy="{py_pk:.1f}" r="6" fill="{TEXT}" stroke="{TANGERINE}" stroke-width="2.5"/>'
    )
    body = f"""
    <text x="36" y="50" font-family="Bricolage Grotesque, sans-serif" font-weight="800" font-size="32" fill="{TEXT}">Contribution Activity</text>
    <text x="36" y="78" font-family="Fragment Mono, monospace" font-size="15.5" fill="{MUTED}">Last 60 days · 3D extruded ribbon</text>
    <text x="{W - 36}" y="50" text-anchor="end" font-family="Fragment Mono, monospace" font-size="14.5" fill="{TANGERINE}">~/activity</text>
    {''.join(grid)}
    {''.join(roofs)}
    <path d="{front_d}" fill="url(#ribFront)"/>
    <path d="{ridge_d}" fill="none" stroke="{BUTTER}" stroke-width="2"/>
    {rider}
    <g transform="translate({min(W - 230, max(60, px_pk - 80)):.1f},{max(78, py_pk - 58):.1f})">
      <rect width="166" height="28" rx="7" fill="#1E2025" stroke="{BUTTER}" stroke-width="1"/>
      <text x="83" y="19" text-anchor="middle" font-family="Fragment Mono, monospace" font-size="13" fill="{TEXT}">{esc(pk_lbl)}</text>
    </g>
    <text x="{x0}" y="330" font-family="Fragment Mono, monospace" font-size="14" fill="{MUTED}">{last60[0]['date']}</text>
    <text x="{x1}" y="330" text-anchor="end" font-family="Fragment Mono, monospace" font-size="14" fill="{MUTED}">{last60[-1]['date']}</text>
    """
    svg = build_svg(
        W, H, defs, "", body, used + " · 3D extruded ribbon",
        [("Bricolage Grotesque", 800), ("Fragment Mono", 400)],
        "Contribution Activity — 60-Day Ribbon",
    )
    write_card("contribution-activity.svg", svg)


# ==============================================================================
# CARD 8: TROPHY CABINET — 7 3D METAL TROPHIES (1280 × 340)
# ==============================================================================

def render_trophy_cabinet(data: Dict[str, Any]) -> None:
    W, H = 1280, 340
    specs = [
        ("Commits", data["commits"], (50, 200, 600)),
        ("Stars", data["stars"], (5, 25, 100)),
        ("PRs", data["prs"], (5, 20, 50)),
        ("Repos", data["repos"], (5, 15, 30)),
        ("Followers", data["followers"], (5, 25, 100)),
        ("Issues", data["issues"], (5, 15, 40)),
        ("Years", data["account_years"], (1, 3, 5)),
    ]
    used = "Trophy Cabinet ~/trophies GOLD SILVER BRONZE "
    defs = """
    <linearGradient id="metalGold" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#9A6A12"/><stop offset="35%" stop-color="#FFD45C"/><stop offset="65%" stop-color="#FFF2B8"/><stop offset="100%" stop-color="#9A6A12"/>
    </linearGradient>
    <linearGradient id="metalSilver" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#6E747C"/><stop offset="40%" stop-color="#E4E7EC"/><stop offset="68%" stop-color="#FFFFFF"/><stop offset="100%" stop-color="#6E747C"/>
    </linearGradient>
    <linearGradient id="metalBronze" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#5E351A"/><stop offset="40%" stop-color="#D48450"/><stop offset="68%" stop-color="#F2B892"/><stop offset="100%" stop-color="#5E351A"/>
    </linearGradient>
    <linearGradient id="spot" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="#FFD45C" stop-opacity="0.16"/><stop offset="100%" stop-color="#FFD45C" stop-opacity="0"/>
    </linearGradient>
    """
    trophies = []
    col_w = W / 7.0
    for i, (label, val, (t1, t2, t3)) in enumerate(specs):
        cx = col_w * i + col_w / 2.0
        if val >= t3:
            tier, grad, acc = "GOLD", "url(#metalGold)", BUTTER
            prog = 1.0
        elif val >= t2:
            tier, grad, acc = "SILVER", "url(#metalSilver)", "#DDE2E8"
            prog = (val - t2) / max(t3 - t2, 1)
        elif val >= t1:
            tier, grad, acc = "BRONZE", "url(#metalBronze)", "#D48450"
            prog = (val - t1) / max(t2 - t1, 1)
        else:
            tier, grad, acc = "IRON", "#3A3E46", MUTED
            prog = max(0.05, val / max(t1, 1))
        val_str = f"{val:.1f}y" if label == "Years" else f"{int(val)}"
        used += f"{label} {val_str} {tier} "
        trophies.append(
            f'<polygon points="{cx - 46:.1f},76 {cx + 46:.1f},76 {cx + 62:.1f},240 {cx - 62:.1f},240" fill="url(#spot)"/>'
            f'<g class="tfloat" style="animation-delay:{i * 0.25:.2f}s">'
            f'  <path d="M{cx - 26:.1f},116 L{cx + 26:.1f},116 L{cx + 20:.1f},162 C{cx + 16:.1f},182 {cx - 16:.1f},182 {cx - 20:.1f},162 Z" fill="{grad}"/>'
            f'  <path d="M{cx - 25:.1f},124 C{cx - 40:.1f},126 {cx - 38:.1f},152 {cx - 21:.1f},152" fill="none" stroke="{acc}" stroke-width="4"/>'
            f'  <path d="M{cx + 25:.1f},124 C{cx + 40:.1f},126 {cx + 38:.1f},152 {cx + 21:.1f},152" fill="none" stroke="{acc}" stroke-width="4"/>'
            f'  <rect x="{cx - 7:.1f}" y="176" width="14" height="18" fill="{grad}"/>'
            f'  <rect x="{cx - 20:.1f}" y="194" width="40" height="8" rx="3" fill="{grad}"/>'
            f'  <text x="{cx:.1f}" y="152" text-anchor="middle" font-family="Bricolage Grotesque, sans-serif" font-weight="800" font-size="13" fill="#1A1408">{tier[0]}</text>'
            f'</g>'
            # Pedestal
            f'<ellipse cx="{cx:.1f}" cy="234" rx="46" ry="10" fill="#23262C" stroke="{BORDER}"/>'
            f'<rect x="{cx - 46:.1f}" y="234" width="92" height="16" fill="#1A1C21"/>'
            f'<ellipse cx="{cx:.1f}" cy="250" rx="46" ry="10" fill="#15171B" stroke="{BORDER}"/>'
            f'<text x="{cx:.1f}" y="276" text-anchor="middle" font-family="Bricolage Grotesque, sans-serif" font-weight="700" font-size="17" fill="{TEXT}">{esc(label)}</text>'
            f'<text x="{cx:.1f}" y="297" text-anchor="middle" font-family="Fragment Mono, monospace" font-size="13.5" fill="{acc}">{val_str} · {tier}</text>'
            f'<rect x="{cx - 42:.1f}" y="306" width="84" height="5" rx="2.5" fill="#1E2026"/>'
            f'<rect x="{cx - 42:.1f}" y="306" width="{max(6, 84 * min(1, prog)):.1f}" height="5" rx="2.5" fill="{acc}"/>'
        )

    css = """
    .tfloat{animation:tf 4.2s ease-in-out infinite;}
    @keyframes tf{0%,100%{transform:translateY(0);}50%{transform:translateY(-6px);}}
    """
    body = f"""
    <text x="36" y="50" font-family="Bricolage Grotesque, sans-serif" font-weight="800" font-size="32" fill="{TEXT}">Trophy Cabinet</text>
    <text x="{W - 36}" y="48" text-anchor="end" font-family="Fragment Mono, monospace" font-size="14.5" fill="{BUTTER}">~/trophies</text>
    {''.join(trophies)}
    """
    svg = build_svg(
        W, H, defs, css, body, used + "IRON",
        [("Bricolage Grotesque", 700), ("Bricolage Grotesque", 800), ("Fragment Mono", 400)],
        "Trophy Cabinet",
    )
    write_card("trophy-cabinet.svg", svg)


# ==============================================================================
# CARD 9: GITHUB ACHIEVEMENTS (1280 × 320)
# ==============================================================================

def hex_points(cx: float, cy: float, r: float) -> str:
    return " ".join(
        f"{cx + r * math.cos(math.radians(60 * k - 30)):.1f},{cy + r * math.sin(math.radians(60 * k - 30)):.1f}"
        for k in range(6)
    )


def render_achievements(data: Dict[str, Any]) -> None:
    W, H = 1280, 320
    ach = data["achievements"]
    used = "GitHub Achievements ~/achievements "
    if not ach:
        ach = [{"name": "No Public Achievements Found", "tier": ""}]
        note = "Public achievements tab returned no badges or could not be reached"
    else:
        note = f"Scraped live from github.com/{USERNAME}?tab=achievements"
    used += note + " "

    palette = [TANGERINE, BUTTER, SAGE, BLUSH]
    items = []
    n = len(ach)
    slot_w = min(220, (W - 96) / max(n, 1))
    start_x = W / 2.0 - (slot_w * n) / 2.0 + slot_w / 2.0

    for i, a in enumerate(ach[:6]):
        cx = start_x + i * slot_w
        cy = 166
        col = palette[i % len(palette)]
        used += a["name"] + " " + a["tier"] + " "
        chip = (
            f'<rect x="{cx + 22:.1f}" y="{cy + 28:.1f}" width="38" height="22" rx="11" fill="{col}"/>'
            f'<text x="{cx + 41:.1f}" y="{cy + 43:.1f}" text-anchor="middle" font-family="Fragment Mono, monospace" font-weight="700" font-size="11" fill="{DARK_TEXT}">{esc(a["tier"])}</text>'
            if a["tier"]
            else ""
        )
        items.append(
            f'<g class="hex" style="transform-origin:{cx:.1f}px {cy:.1f}px;animation-delay:{i * 0.6:.1f}s">'
            f'<polygon points="{hex_points(cx, cy, 56)}" fill="{BG_ELEV}" stroke="{col}" stroke-width="3"/>'
            f'<polygon points="{hex_points(cx, cy, 46)}" fill="{col}" fill-opacity="0.14"/>'
            f'<path d="M{cx:.1f},{cy - 22} L{cx + 6:.1f},{cy - 7} L{cx + 22:.1f},{cy - 6} L{cx + 10:.1f},{cy + 5} L{cx + 13:.1f},{cy + 21} L{cx:.1f},{cy + 13} L{cx - 13:.1f},{cy + 21} L{cx - 10:.1f},{cy + 5} L{cx - 22:.1f},{cy - 6} L{cx - 6:.1f},{cy - 7} Z" fill="{col}"/>'
            f'{chip}'
            f'</g>'
            f'<text x="{cx:.1f}" y="256" text-anchor="middle" font-family="Bricolage Grotesque, sans-serif" font-weight="700" font-size="14" fill="{TEXT}">{esc(a["name"])}</text>'
        )

    css = """
    .hex{animation:hflip 8s ease-in-out infinite;}
    @keyframes hflip{0%,75%,100%{transform:scaleX(1);}85%{transform:scaleX(0.18);}92%{transform:scaleX(1);}}
    """
    body = f"""
    <text x="36" y="50" font-family="Bricolage Grotesque, sans-serif" font-weight="800" font-size="32" fill="{TEXT}">GitHub Achievements</text>
    <text x="{W - 36}" y="48" text-anchor="end" font-family="Fragment Mono, monospace" font-size="14.5" fill="{BLUSH}">~/achievements</text>
    {''.join(items)}
    <text x="{W / 2:.1f}" y="296" text-anchor="middle" font-family="Fragment Mono, monospace" font-size="14" fill="{MUTED}">{esc(note)}</text>
    """
    svg = build_svg(
        W, H, "", css, body, used,
        [("Bricolage Grotesque", 700), ("Bricolage Grotesque", 800), ("Fragment Mono", 400)],
        "GitHub Achievements",
    )
    write_card("achievements.svg", svg)


# ==============================================================================
# CARD 10: COMPETITIVE PROGRAMMING (4 × 630 × 195)
# ==============================================================================

def render_competitive_cards() -> None:
    """Render 4 solid-colour profile highlight cards (MERN stack, Education, Focus)."""
    W, H = 630, 195
    for idx, card in enumerate(CONFIG["profile_highlights"]):
        col = card["color"]
        headline = card["headline"]
        subtitle = card["subtitle"]
        badge = card["badge"]
        prog_w = max(0.0, min(1.0, float(card.get("progress", 1.0))))

        defs = f"""
        <clipPath id="hlClip{idx}"><rect x="0" y="0" width="{W}" height="{H}" rx="18"/></clipPath>
        <linearGradient id="shine{idx}" x1="0%" y1="0%" x2="100%" y2="0%">
          <stop offset="0%" stop-color="#FFFFFF" stop-opacity="0"/>
          <stop offset="50%" stop-color="#FFFFFF" stop-opacity="0.32"/>
          <stop offset="100%" stop-color="#FFFFFF" stop-opacity="0"/>
        </linearGradient>
        """
        css = f"""
        .sw{{animation:shineMove 5.5s ease-in-out infinite {idx * 0.7:.1f}s;}}
        @keyframes shineMove{{0%,60%{{transform:translateX(-220px);}}90%,100%{{transform:translateX({W + 160}px);}}}}
        """
        watermark = render_icon(card["icon"], W - 180, 12, 165, DARK_TEXT, opacity=0.10)
        body = f"""
        <g clip-path="url(#hlClip{idx})">
          {watermark}
          <rect x="28" y="28" width="46" height="46" rx="12" fill="{DARK_TEXT}" fill-opacity="0.12"/>
          {render_icon(card["icon"], 39, 39, 24, DARK_TEXT)}
          <text x="90" y="50" font-family="Bricolage Grotesque, sans-serif" font-weight="800" font-size="28" fill="{DARK_TEXT}">{esc(card["name"])}</text>
          <text x="90" y="74" font-family="Fragment Mono, monospace" font-size="14" fill="{DARK_TEXT}" opacity="0.78">{esc(subtitle)}</text>
          <text x="32" y="130" font-family="Bricolage Grotesque, sans-serif" font-weight="700" font-size="22" fill="{DARK_TEXT}">{esc(headline)}</text>
          <text x="{W - 32}" y="130" text-anchor="end" font-family="Fragment Mono, monospace" font-size="13.5" fill="{DARK_TEXT}" opacity="0.82">{esc(badge)}</text>
          <rect x="32" y="150" width="{W - 64}" height="8" rx="4" fill="{DARK_TEXT}" fill-opacity="0.16"/>
          <rect x="32" y="150" width="{(W - 64) * prog_w:.1f}" height="8" rx="4" fill="{DARK_TEXT}"/>
          <rect class="sw" x="-160" y="0" width="120" height="{H}" fill="url(#shine{idx})" transform="skewX(-20)"/>
        </g>
        """
        used = f"{card['name']} {subtitle} {headline} {badge}"
        svg = build_svg(
            W, H, defs, css, body, used,
            [("Bricolage Grotesque", 700), ("Bricolage Grotesque", 800), ("Fragment Mono", 400)],
            f"{card['name']} — {headline}",
            border=False, bg=col,
        )
        write_card(card["file"], svg)


# ==============================================================================
# CARD 11: FEATURED PROJECTS (4 × 630 × 220)
# ==============================================================================

def render_project_cards(data: Dict[str, Any]) -> None:
    W, H = 630, 220
    vis_map = data.get("repo_visibility", {})
    for p_idx, proj in enumerate(CONFIG["projects"]):
        col = proj["color"]
        vis = vis_map.get(proj["repo"], proj.get("fallback_visibility", "Public"))
        used = f"{proj['name']} {vis} {proj['language']} VIEW ↗ " + " ".join(proj["description_lines"])

        chips = []
        cx = 28 + measure_text(proj["language"], "Fragment Mono", 400, 11.5) + 46
        for slug in proj["tech"][:7]:
            chips.append(
                f'<circle cx="{cx + 15:.1f}" cy="176" r="15" fill="{DARK_TEXT}" fill-opacity="0.10"/>'
                f'{render_icon(slug, cx + 6.5, 167.5, 17, DARK_TEXT)}'
            )
            cx += 36

        lang_w = measure_text(proj["language"], "Fragment Mono", 400, 11.5) + 28
        vis_w = measure_text(vis, "Fragment Mono", 400, 11) + 22
        defs = f"""
        <clipPath id="prClip{p_idx}"><rect x="0" y="0" width="{W}" height="{H}" rx="18"/></clipPath>
        <linearGradient id="prShine{p_idx}" x1="0%" y1="0%" x2="100%" y2="0%">
          <stop offset="0%" stop-color="#FFFFFF" stop-opacity="0"/>
          <stop offset="50%" stop-color="#FFFFFF" stop-opacity="0.28"/>
          <stop offset="100%" stop-color="#FFFFFF" stop-opacity="0"/>
        </linearGradient>
        """
        css = f"""
        .prsw{{animation:prShineMove 6.2s ease-in-out infinite {p_idx * 0.8:.1f}s;}}
        @keyframes prShineMove{{0%,62%{{transform:translateX(-220px);}}92%,100%{{transform:translateX({W + 180}px);}}}}
        """
        body = f"""
        <g clip-path="url(#prClip{p_idx})">
          <rect x="0" y="0" width="{W}" height="3" fill="#FFFFFF" opacity="0.28"/>
          <rect x="28" y="28" width="22" height="22" rx="6" fill="{DARK_TEXT}" fill-opacity="0.14"/>
          {render_icon("github", 32, 32, 14, DARK_TEXT)}
          <text x="60" y="48" font-family="Bricolage Grotesque, sans-serif" font-weight="800" font-size="25" fill="{DARK_TEXT}">{esc(proj["name"])}</text>
          <rect x="{W - 28 - vis_w:.1f}" y="26" width="{vis_w:.1f}" height="26" rx="13" fill="{DARK_TEXT}" fill-opacity="0.14"/>
          <text x="{W - 28 - vis_w / 2:.1f}" y="44" text-anchor="middle" font-family="Fragment Mono, monospace" font-size="12.5" fill="{DARK_TEXT}">{esc(vis)}</text>
          <text x="28" y="96" font-family="Bricolage Grotesque, sans-serif" font-weight="500" font-size="18" fill="{DARK_TEXT}" opacity="0.90">{esc(proj["description_lines"][0])}</text>
          <text x="28" y="122" font-family="Bricolage Grotesque, sans-serif" font-weight="500" font-size="18" fill="{DARK_TEXT}" opacity="0.90">{esc(proj["description_lines"][1])}</text>
          <line x1="28" y1="146" x2="{W - 28}" y2="146" stroke="{DARK_TEXT}" stroke-opacity="0.16" stroke-width="1"/>
          <rect x="28" y="162" width="{lang_w:.1f}" height="30" rx="15" fill="{DARK_TEXT}"/>
          <text x="{28 + lang_w / 2:.1f}" y="182" text-anchor="middle" font-family="Fragment Mono, monospace" font-size="13" fill="{col}">{esc(proj["language"])}</text>
          {''.join(chips)}
          <text x="{W - 28}" y="181" text-anchor="end" font-family="Fragment Mono, monospace" font-size="13" fill="{DARK_TEXT}" opacity="0.78">VIEW ↗</text>
          <rect class="prsw" x="-160" y="0" width="130" height="{H}" fill="url(#prShine{p_idx})" transform="skewX(-20)"/>
        </g>
        """
        svg = build_svg(
            W, H, defs, css, body, used,
            [("Bricolage Grotesque", 500), ("Bricolage Grotesque", 800), ("Fragment Mono", 400)],
            proj["name"],
            border=False, bg=col,
        )
        write_card(proj["file"], svg)


# ==============================================================================
# CARD 12: SOCIAL BUTTONS & FOOTER
# ==============================================================================

def render_social_buttons() -> None:
    W, H = 172, 74
    for b_idx, btn in enumerate(CONFIG["social_buttons"]):
        col = btn["color"]
        lbl = btn["label"]
        css = f"""
        .glow-bar{{animation:glow 3s ease-in-out infinite {b_idx * 0.25:.2f}s;}}
        @keyframes glow{{0%,100%{{opacity:0.55;transform:scaleX(0.92);}}50%{{opacity:1;transform:scaleX(1);}}}}
        .glow-bar{{transform-box:fill-box;transform-origin:center;}}
        """
        body = f"""
        <rect x="14" y="1" width="{W - 28}" height="1.5" fill="{col}" opacity="0.28"/>
        {render_icon(btn["icon"], 18, 22, 24, col)}
        <text x="54" y="42" font-family="Bricolage Grotesque, sans-serif" font-weight="700" font-size="19" fill="{TEXT}">{esc(lbl)}</text>
        <rect class="glow-bar" x="18" y="61" width="{W - 36}" height="4" rx="2" fill="{col}"/>
        """
        svg = build_svg(
            W, H, "", css, body, lbl,
            [("Bricolage Grotesque", 700)],
            lbl,
            radius=14,
        )
        write_card(btn["file"], svg)


def render_footer() -> None:
    W, H = 1280, 86
    msg = CONFIG["footer_text"]
    tw = measure_text(msg, "Fragment Mono", 400, 22)
    x_start = (W - tw) / 2.0
    defs = f'<clipPath id="typeClip"><rect class="type-mask" x="{x_start:.1f}" y="18" width="{tw + 14:.1f}" height="50"/></clipPath>'
    css = f"""
    .type-mask{{animation:typeReveal 7s steps({len(msg)},end) infinite;}}
    @keyframes typeReveal{{
      0%,58%{{width:{tw + 10:.1f}px;}}
      72%{{width:0px;}}
      94%,100%{{width:{tw + 10:.1f}px;}}
    }}
    .fcur{{animation:fblink 0.9s steps(1) infinite;}}
    @keyframes fblink{{0%,49%{{opacity:1;}}50%,100%{{opacity:0;}}}}
    """
    body = f"""
    <text x="{x_start:.1f}" y="51" font-family="Fragment Mono, monospace" font-size="22" fill="{TEXT}" clip-path="url(#typeClip)">{esc(msg)}</text>
    <rect class="fcur" x="{x_start + tw + 7:.1f}" y="31" width="10" height="25" fill="{TANGERINE}"/>
    """
    svg = build_svg(
        W, H, defs, css, body, msg,
        [("Fragment Mono", 400)],
        "Footer",
    )
    write_card("footer.svg", svg)


# ==============================================================================
# MAIN
# ==============================================================================

def main() -> None:
    print(f"[info] Rendering profile cards for {USERNAME} (STATIC={int(STATIC)})...")
    data = fetch_github_data()
    avatar_uri, tiles = load_avatar_assets(data["avatar_url"])
    print(f"[info] Avatar tiles: {len(tiles)} | Calendar days: {len(data['calendar'])} | Sample calendar: {data['calendar_is_sample']}")

    render_header(data, avatar_uri, tiles)
    render_about(avatar_uri)
    render_tech_stack()
    render_github_stats(data)
    render_languages(data)
    render_streak(data)
    render_contribution_tetris(data)
    render_contribution_activity(data)
    render_trophy_cabinet(data)
    render_achievements(data)
    render_competitive_cards()
    render_project_cards(data)
    render_social_buttons()
    render_footer()

    count = len(list(CARDS_DIR.glob("*.svg")))
    print(f"[done] Wrote {count} SVG cards to {CARDS_DIR}")


if __name__ == "__main__":
    main()
