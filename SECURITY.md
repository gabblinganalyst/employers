# Security Policy

## Scope

This public repository contains generated Markdown summaries of publicly available employer careers pages and recent employment opportunities (`README.md`, `employers/`, `employment_opportunities/`, `appendix/`, and publication date badges under `tools/badges/`). It contains **no** API keys, OAuth tokens, credentials, raw scraped HTML, or private email addresses.

## Security Controls

- **Ephemeral publishing:** Files are generated in a temporary checkout and scanned before every commit for secrets, local filesystem paths, leaked email addresses, and forbidden artifacts.
- **Public-only data:** Only employer names, careers webpage links, role titles, and role links from public careers webpages are published.

## Reporting a Vulnerability

If you identify an unintended data exposure, broken link, or security issue, please open an issue or contact the repository maintainer.
