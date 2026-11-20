#!/usr/bin/env python3
r"""Builds this repository's Markdown files from my_website's job data.

The files mirror the "Some Employers in Singapore" web app: its areas,
its filter menus and its options. Owner decisions of 2026-11-20 (OA relay):

- The date folder is the roles' cut-off day, `--date` (owner
  2026-11-20): listings dated up to 23:59 that day (Singapore time) and at
  most 7 Singapore calendar days old then; later ones wait for the next
  date folder. Government and non-profit employers stay out (the pipeline never
  collects them).
- One date for every area, in Singapore time: `{YYYY-MM-DD}/`.
- Opportunity tables have two columns, Employer and Role Title, and the
  role title links to the role's webpage. No other listing text is
  published.
- One child folder per option; supply chain options sit in a folder per
  layer.
- Folder names are lowercase with symbols turned into `_`; README titles
  keep the option's exact name.
- Every README shows its publication date as a badge committed in this
  repository (tools/badges/), so no outside image is requested. The badge
  shows the publication date, `--published` (default: today).

Run it with my_website's Python, which has the job_listings package:

    ~/Documents/workflows/my_website/.venv/bin/python3 \
        tools/build_employers_repo.py \
        --site ~/Documents/workflows/my_website --date 2026-11-19

It rewrites README.md, employers/ and appendix/, and adds (or replaces)
the `--date` folders under employment_opportunities/. Earlier date
folders are kept.
"""

from __future__ import annotations

import argparse
import dataclasses
import datetime
import importlib
import json
import os
import re
import shutil
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MAX_AGE_DAYS = 7
SGT = datetime.timezone(datetime.timedelta(hours=8))
EMPTY = "0 employment opportunities as of now."
# The cut-off of the date being built, set by main().
CUTOFF: list[datetime.datetime] = []
BADGE_COLOUR = "#3762E3"  # the site's --vibrant-blue
BADGE_LABEL_COLOUR = "#555555"
OPPORTUNITIES = "employment opportunities"

# The homepage's area menu, in its order, and the region whose files hold it.
AREAS = [("Singapore", "sg"), ("Bay Area", "us"), ("New York City", "us")]

# (folder, menu name, page-data key of the options)
FILTERS = [
    ("by_ecosystem", "Ecosystem", "ecosystem_categories"),
    ("by_supply_chain", "Supply Chain", "supply_chain_categories"),
    ("by_role_category", "Role Category", "role_categories"),
    ("by_degree", "Degree", "degree_levels"),
    ("by_people_language", "People Language", "people_languages"),
    (
        "by_programming_language",
        "Programming Language",
        "programming_languages",
    ),
]


@dataclasses.dataclass
class Leaf:
    """One option's README: where it goes and what it lists."""

    folder: str
    date: str
    published: str
    area: str
    menu: str
    option: str
    layer: str | None = None


# ---------------------------------------------------------------- names


def slug(name: str) -> str:
    """Returns the folder name for an option (owner 2026-11-20).

    Lowercase, symbols turned into `_`: "C++" -> c_plus_plus, "C#" ->
    c_sharp, "Cloud & Data Centres" -> cloud_data_centres, "Bachelor's" ->
    bachelors.
    """
    text = name.replace("'", "").replace("’", "")
    text = text.replace("++", " plus plus ").replace("+", " plus ")
    text = text.replace("#", " sharp ")
    text = re.sub(r"[^a-z0-9]+", "_", text.casefold()).strip("_")
    if not text:
        raise ValueError(f"no folder name for {name!r}")
    return text


def check_unique(names: list[str], where: str) -> None:
    """Raises ValueError when two names would share one folder."""
    seen: dict[str, str] = {}
    for name in names:
        folder = slug(name)
        if folder in seen and seen[folder] != name:
            raise ValueError(
                f"{where}: {name!r} and {seen[folder]!r} share {folder!r}"
            )
        seen[folder] = name


def sort_key(text: str) -> tuple[str, str]:
    """A to Z, ignoring case."""
    return (text.casefold(), text)


# ---------------------------------------------------------------- Markdown


def md_text(text: str) -> str:
    """Returns text safe inside a Markdown table cell or link label."""
    text = " ".join(str(text).split())
    for char in "\\|[]*_`<>":
        text = text.replace(char, "\\" + char)
    return text


def md_url(url: str) -> str:
    """Returns a URL safe inside a Markdown link."""
    text = str(url).replace(" ", "%20")
    return text.replace("(", "%28").replace(")", "%29")


def badge_path(date: str) -> str:
    """Returns the badge file of a date."""
    return os.path.join(REPO, "tools", "badges", f"published-{date}.svg")


def write_badge(date: str) -> None:
    """Writes a flat-square "published | YYYY-MM-DD" badge (shields.io look)."""
    label, value = "published", date
    char = 6.6
    label_w = int(len(label) * char + 12)
    value_w = int(len(value) * char + 12)
    svg = "\n".join(
        [
            '<svg xmlns="http://www.w3.org/2000/svg"'
            f' width="{label_w + value_w}" height="20" role="img"'
            f' aria-label="{label}: {value}">',
            f"  <title>{label}: {value}</title>",
            f'  <rect width="{label_w}" height="20"'
            f' fill="{BADGE_LABEL_COLOUR}"/>',
            f'  <rect x="{label_w}" width="{value_w}" height="20"'
            f' fill="{BADGE_COLOUR}"/>',
            '  <g fill="#fff" text-anchor="middle"'
            ' font-family="Verdana,Geneva,DejaVu Sans,sans-serif"'
            ' font-size="11">',
            f'    <text x="{label_w / 2:.1f}" y="14">{label}</text>',
            f'    <text x="{label_w + value_w / 2:.1f}" y="14">{value}</text>',
            "  </g>",
            "</svg>",
            "",
        ]
    )
    os.makedirs(os.path.dirname(badge_path(date)), exist_ok=True)
    with open(badge_path(date), "w", encoding="utf-8") as f:
        f.write(svg)


def badge(readme_dir: str, date: str) -> str:
    """Returns the badge image, linked relative to a README's folder."""
    rel = os.path.relpath(badge_path(date), readme_dir).replace(os.sep, "/")
    return f"![Published {date}]({rel})"


def write_readme(folder: str, date: str, lines: list[str]) -> None:
    """Writes folder/README.md: the badge, then `lines`."""
    os.makedirs(folder, exist_ok=True)
    text = "\n".join([badge(folder, date), "", *lines]).rstrip() + "\n"
    with open(os.path.join(folder, "README.md"), "w", encoding="utf-8") as f:
        f.write(text)


# ---------------------------------------------------------------- data


def load_json(path: str) -> dict:
    """Returns a JSON file's content."""
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def load_site(site: str) -> tuple:
    """Returns my_website's employers_page and transformer modules."""
    sys.path.insert(0, os.path.join(site, "job_listings", "src"))
    return (
        importlib.import_module("job_listings.employers_page"),
        importlib.import_module("job_listings.transformer"),
    )


def region_data(site: str, region: str) -> tuple[dict, dict]:
    """Returns a region's page data and its transformed listings."""
    tables = os.path.join(site, "public", "tables")
    page = load_json(
        os.path.join(tables, f"job_listings_in_{region}", "employers.json")
    )
    transformed = load_json(
        os.path.join(tables, f"job_listings_transformed-{region}.json")
    )
    return page["metadata"], transformed


def parse_time(value: str) -> datetime.datetime:
    """Parses an ISO time; a naive one is taken as UTC."""
    moment = datetime.datetime.fromisoformat(value.replace("Z", "+00:00"))
    if moment.tzinfo:
        return moment
    return moment.replace(tzinfo=datetime.UTC)


def supply_chain_of(entry: dict, page: dict) -> list[tuple[str, str]]:
    """Returns an employer's (layer, label) pairs on the page's menu."""
    layers = {g["layer"]: g["labels"] for g in page["supply_chain_categories"]}
    pairs = []
    labels = [entry.get("primary"), *(entry.get("secondary") or [])]
    for label in labels:
        if not label or ": " not in label:
            continue
        layer, name = label.split(": ", 1)
        if name in layers.get(layer, []):
            pairs.append((layer, name))
    return pairs


def filter_values(listing: dict, name: str, page: dict, ep) -> dict:
    """Returns a listing's values for each filter, as the menus name them."""
    roles = listing.get("Role Categories") or [listing.get("Role Category")]
    degrees = listing.get("Degree Requirements") or []
    people = ep._listing_people_languages(listing)  # noqa: SLF001
    code = ep._listing_programming_languages(listing)  # noqa: SLF001
    return {
        "by_ecosystem": [
            e
            for e in page["employer_ecosystems"].get(name, [])
            if e in page["ecosystem_categories"]
        ],
        "by_role_category": [r for r in roles if r in page["role_categories"]],
        "by_degree": [d for d in degrees if d in page["degree_levels"]],
        "by_people_language": [
            p for p in people if p in page["people_languages"]
        ],
        "by_programming_language": [
            p for p in code if p in page["programming_languages"]
        ],
    }


def _aware(value: datetime.datetime | None) -> datetime.datetime | None:
    if value is None or value.tzinfo:
        return value
    return value.replace(tzinfo=datetime.UTC)


def in_window(listing: dict, cutoff: datetime.datetime, tf) -> bool:
    """Whether a listing belongs to the date folder that ends at `cutoff`.

    A listing with the employer's dates counts from the latest of them on
    or before the cut-off; one with only later dates (published after the
    cut-off) waits for the next date folder. A listing without them counts
    from when it was last seen, capped at the cut-off, if it was first seen
    by then. It is in when that date is at most MAX_AGE_DAYS Singapore
    calendar days before the cut-off, the pipeline's own age rule.
    """
    fields = (
        "Employer Job Listing Publication Date",
        "Employer Job Listing Modification Date",
    )
    employer = [_aware(tf._parse_date(listing.get(f))) for f in fields]  # noqa: SLF001
    employer = [d for d in employer if d is not None]
    if employer:
        dated = [d for d in employer if d <= cutoff]
        if not dated:
            return False
        age_date = max(dated)
    else:
        first = _aware(
            tf._parse_date(listing.get("Program Job Listing Extraction Date"))  # noqa: SLF001
        )
        if first is None or first > cutoff:
            return False
        seen = _aware(
            tf._parse_date(listing.get("Program Job Listing Last Seen Date"))  # noqa: SLF001
        )
        age_date = min(seen or first, cutoff)
    return tf._listing_age_days(cutoff, age_date) <= MAX_AGE_DAYS  # noqa: SLF001


def opportunities(
    site: str, region: str, area: str, labels: dict, modules: tuple
) -> tuple[list[dict], dict]:
    """Returns the area's listings in the date's window, and its page.

    The window ends at `CUTOFF` and reaches back MAX_AGE_DAYS Singapore
    calendar days. Each listing carries its employer, title, URL and filter
    values.
    """
    ep, tf = modules
    page, transformed = region_data(site, region)
    by_url = {
        url: name
        for name, url in (page.get("source_company_urls") or {}).items()
    }
    by_folded = {name.casefold(): name for name in page["employers_list"]}
    out = []
    for listing in transformed["listings"]:
        name = by_url.get(
            listing.get("Employer Careers Webpage Source")
        ) or by_folded.get(str(listing.get("Employer") or "").casefold())
        location = listing.get("Job Location")
        if name is None or area not in ep.launch_area_names_of(
            location, region
        ):
            continue
        if not in_window(listing, CUTOFF[0], tf):
            continue
        # One space between words, as the tables show it, so the sort matches.
        title = " ".join(str(listing.get("Job Title") or "").split())
        url = listing.get("Job Webpage Source")
        if not title or not url:
            continue
        row = {"employer": name, "title": title, "url": url}
        row.update(filter_values(listing, name, page, ep))
        row["by_supply_chain"] = supply_chain_of(labels.get(name) or {}, page)
        out.append(row)
    return out, page


# ---------------------------------------------------------------- writers


def plural(count: int, one: str, many: str) -> str:
    """Returns "1 thing" or "N things"."""
    return f"{count} {one if count == 1 else many}"


def table(rows: list[dict]) -> list[str]:
    """Returns the Employer / Role Title table, Employer then Title A to Z."""
    if not rows:
        return [EMPTY]
    rows = sorted(
        rows,
        key=lambda r: (sort_key(r["employer"]), sort_key(r["title"]), r["url"]),
    )
    employers = len({r["employer"] for r in rows})
    lines = [
        f"{plural(len(rows), 'employment opportunity', OPPORTUNITIES)} from "
        f"{plural(employers, 'employer', 'employers')}.",
        "",
        "| Employer | Role Title |",
        "|---|---|",
    ]
    lines += [
        f"| {md_text(r['employer'])} | "
        f"[{md_text(r['title'])}]({md_url(r['url'])}) |"
        for r in rows
    ]
    return lines


def write_leaf(leaf: Leaf, rows: list[dict]) -> None:
    """Writes one option's README."""
    where = f"{leaf.layer}: {leaf.option}" if leaf.layer else leaf.option
    write_readme(
        leaf.folder,
        leaf.published,
        [
            f"# {leaf.option}",
            "",
            f"Employment opportunities in **{leaf.area}** with the "
            f"{leaf.menu} option **{where}**, from listings dated up to "
            f"{leaf.date} 23:59 (Singapore time) and at most {MAX_AGE_DAYS} "
            "days old then. "
            "Each role title links to the role's webpage on the "
            "employer's careers website.",
            "",
            *table(rows),
        ],
    )


def write_supply_chain(folder: str, base: Leaf, rows: list[dict], page: dict):
    """Writes the supply chain leaves: a folder per layer, then per label."""
    groups = page["supply_chain_categories"]
    check_unique([g["layer"] for g in groups], f"{base.area} layers")
    for group in groups:
        check_unique(group["labels"], f"{base.area} {group['layer']}")
        for label in group["labels"]:
            pair = (group["layer"], label)
            leaf = dataclasses.replace(
                base,
                folder=os.path.join(folder, slug(group["layer"]), slug(label)),
                option=label,
                layer=group["layer"],
            )
            write_leaf(leaf, [r for r in rows if pair in r["by_supply_chain"]])


def write_area(base: str, dates: tuple, area: str, rows: list, page: dict):
    """Writes an area's date folder: one folder per filter and option."""
    date, published = dates
    for key, menu, options_key in FILTERS:
        folder = os.path.join(base, slug(area), date, key)
        leaf = Leaf(folder, date, published, area, menu, "")
        if key == "by_supply_chain":
            write_supply_chain(folder, leaf, rows, page)
            continue
        options = list(page[options_key])
        check_unique(options, f"{area} {menu}")
        for option in options:
            write_leaf(
                dataclasses.replace(
                    leaf,
                    folder=os.path.join(folder, slug(option)),
                    option=option,
                ),
                [r for r in rows if option in r[key]],
            )


def write_employers(date: str, employers: dict[str, dict]) -> None:
    """Writes employers/README.md: every employer, A to Z, with its areas."""
    names = sorted(employers, key=sort_key)
    lines = [
        "# Employers",
        "",
        f"{len(names)} employers, A to Z, as the web app lists them for "
        "Singapore, the Bay Area and New York City. Each name links to the "
        "employer's careers webpage; the areas follow it.",
        "",
    ]
    for name in names:
        employer = employers[name]
        label = md_text(name)
        if employer.get("url"):
            label = f"[{label}]({md_url(employer['url'])})"
        areas = ", ".join(a for a, _ in AREAS if a in employer["areas"])
        lines.append(f"- {label} ({areas})")
    write_readme(os.path.join(REPO, "employers"), date, lines)


def grouped(pages: list[dict], key: str, items: str) -> dict[str, list[str]]:
    """Returns {group: [options]} across the pages, in first-seen order."""
    groups: dict[str, list[str]] = {}
    for page in pages:
        for group in page[key]:
            names = groups.setdefault(group["layer"], [])
            names += [n for n in group[items] if n not in names]
    return groups


def write_appendix(date: str, pages: list[dict]) -> None:
    """Writes appendix/: one folder per filter menu, listing its options."""
    base = os.path.join(REPO, "appendix")
    intro = (
        "The options the web app's {menu} menu shows, in its order. Which "
        "employers or listings match each option is not listed here."
    )

    def section(title: str, names: list[str]) -> list[str]:
        return [f"## {title}", "", *[f"- {md_text(n)}" for n in names], ""]

    for key, menu, options_key in FILTERS:
        lines = [f"# {menu}", "", intro.format(menu=menu), ""]
        if key == "by_supply_chain":
            groups = grouped(pages, options_key, "labels")
            for layer, names in groups.items():
                lines += section(layer, names)
        elif key == "by_role_category":
            groups = grouped(pages, "role_category_groups", "roles")
            for layer, names in groups.items():
                lines += section(layer, names)
        else:
            names = []
            for page in pages:
                names += [v for v in page[options_key] if v not in names]
            lines += [f"- {md_text(n)}" for n in names]
        write_readme(os.path.join(base, key.removeprefix("by_")), date, lines)
    # City: grouped by area, as the City menu shows them.
    lines = ["# City", "", intro.format(menu="City"), ""]
    seen = set()
    for page in pages:
        for group in page["city_groups"]:
            if group["area"] not in seen:
                seen.add(group["area"])
                names = [c["name"] for c in group["cities"]]
                lines += section(group["area"], names)
    write_readme(os.path.join(base, "city"), date, lines)


def root_lines(date: str, n_employers: int, totals: dict[str, int]) -> list:
    """Returns the root README's lines after the badge."""
    areas = ", ".join(f"{a} ({totals[a]})" for a, _ in AREAS)
    folders = ", ".join(f"`{key}/`" for key, _, _ in FILTERS)
    return [
        "# Employers",
        "",
        "## Goal",
        "",
        "List some employers in Singapore, the Bay Area and New York City, "
        "and their recent employment opportunities.",
        "",
        "## Motivations",
        "",
        "- Look for employment opportunities more quickly by area, "
        "ecosystem, supply chain, role category, degree, people language "
        "and programming language,",
        "- Keep track chronologically of newly created, recently modified "
        "or newly discovered employment opportunities.",
        "",
        "## Deliverables",
        "",
        f"1. [`employers/`](employers/): the {n_employers} employers, A to Z.",
        "2. [`employment_opportunities/`](employment_opportunities/): one "
        "folder per area, then one folder per date (`{YYYY-MM-DD}/`, "
        f"Singapore time), then one folder per filter ({folders}) and one "
        "folder per option. Each option's README lists the employment "
        "opportunities, by Employer A to Z and then Role Title A to Z; each "
        "role title links to the role's webpage. A date folder holds the "
        "listings dated up to 23:59 (Singapore time) that day and at most "
        f"{MAX_AGE_DAYS} days old then. On {date}: {areas} employment "
        "opportunities.",
        "3. [`appendix/`](appendix/): one folder per filter menu, listing "
        "the options the Some Employers in Singapore web app shows. It does "
        "not include which "
        "employers or listings match each option.",
        "",
        "The files are written by "
        "[`tools/build_employers_repo.py`](tools/build_employers_repo.py) "
        "from the web app's data.",
        "",
        "## Disclaimers",
        "",
        "1. This repository and/or its author is not affiliated with, "
        "endorsed by, or sponsored by any of the employers listed. The job "
        "listing information in this repository is collected via automated "
        "retrieval from a respective employer's publicly available careers "
        "webpages, and the information remains the property of the "
        "employer. In addition, the job listing information in this "
        "repository is used for a personal, non-commercial project that "
        "aggregates and presents this information for the author's "
        "convenience.",
        "2. The data is presented on a best-effort basis, and there is no "
        "guarantee for accuracy, comprehensiveness and/or freshness.",
        "",
        "## Licence",
        "",
        "No licence is granted. All rights reserved.",
    ]


# ---------------------------------------------------------------- main


def main() -> None:
    """Builds the files for one date."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--site", required=True, help="the my_website folder")
    parser.add_argument(
        "--date", required=True, help="the cut-off day, YYYY-MM-DD, SGT"
    )
    parser.add_argument(
        "--published", help="the publication date, YYYY-MM-DD (default today)"
    )
    args = parser.parse_args()
    site = os.path.abspath(os.path.expanduser(args.site))
    day = datetime.date.fromisoformat(args.date)
    date = day.isoformat()
    published = (
        datetime.date.fromisoformat(args.published)
        if args.published
        else datetime.datetime.now(SGT).date()
    ).isoformat()
    CUTOFF[:] = [
        datetime.datetime.combine(day, datetime.time(23, 59, 59), tzinfo=SGT)
    ]
    modules = load_site(site)
    labels = load_json(
        os.path.join(
            site,
            "public",
            "tables",
            "job_listings_in_sg",
            "employer_labels.json",
        )
    )

    write_badge(published)
    base = os.path.join(REPO, "employment_opportunities")
    employers: dict[str, dict] = {}
    pages, totals = [], {}
    for area, region in AREAS:
        shutil.rmtree(os.path.join(base, slug(area), date), ignore_errors=True)
        rows, page = opportunities(site, region, area, labels, modules)
        if page not in pages:
            pages.append(page)
        write_area(base, (date, published), area, rows, page)
        totals[area] = len(rows)
        # As the web app: Singapore lists every employer in its file; a US
        # area lists the employers with a listing in it (employer_areas).
        for name in page["employers_list"]:
            in_area = page["employer_areas"].get(name, [])
            if area == "Singapore" or area in in_area:
                url = page["source_company_urls"].get(name)
                entry = employers.setdefault(name, {"url": url, "areas": set()})
                entry["areas"].add(area)
        listed = sum(1 for e in employers.values() if area in e["areas"])
        from_employers = len({r["employer"] for r in rows})
        print(
            f"{area}: {len(rows)} opportunities from {from_employers} "
            f"employers ({listed} employers listed for the area)"
        )

    for folder in ("employers", "appendix"):
        shutil.rmtree(os.path.join(REPO, folder), ignore_errors=True)
    write_employers(published, employers)
    write_appendix(published, pages)
    write_readme(REPO, published, root_lines(date, len(employers), totals))
    print(f"employers: {len(employers)}")


if __name__ == "__main__":
    main()
