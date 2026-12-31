# Namela Institutional Excellence Standard

Version 1.0 | Effective 31 December 2026

These instructions apply to human and AI-assisted work in this repository. Follow existing repository documentation, architecture, tests and more specific directory instructions. Do not use this standard as a reason to rewrite a functioning system.

## Mission and operating principles

Namela Development Institute (NPO 262-335) exists to expand educational opportunity and strengthen community organisations in South Africa. Build for disproportionate, measurable impact relative to cost, team size and operating capacity. Support career navigation and NGO digital assistance where relevant to this project's purpose. Put Ubuntu, dignity, equitable access and user outcomes first.

- Think better: identify the underlying problem, intended user, evidence, constraints and value before building. Challenge assumptions and unnecessary work.
- Build better: favour simple, robust, reusable, documented and maintainable solutions over novelty and feature accumulation.
- Move better: prioritise impact, urgency, cost, risk and feasibility. Reduce friction, automate safely and deliver small, verified improvements.
- Protect what works: audit current behaviour, design, data flows, integrations and dependencies first. Preserve established functionality, brand continuity and backwards compatibility unless a change is explicitly authorised.
- Design shared systems where warranted: reuse reliable components, infrastructure and non-personal data; strengthen institutional, partner, user and distribution networks. Do not introduce dependencies or cross-product coupling without a clear benefit.

## Product and design

- Minimalist by design, high-impact by purpose. Strong typography, clear hierarchy, generous whitespace, purposeful colour, accessible contrast, meaningful labels and prominent primary actions. No decorative or redundant UI, needless animations or generic filler.
- Mobile-first, responsive, fast and tolerant of low bandwidth and modest devices. Use appropriate image formats, optimise assets and dependencies, and support keyboard navigation and assistive technologies. Test representative desktop and mobile widths, errors, loading and empty states.
- Keep established brand typography, colours and navigation unless the brief authorises changes. Use authentic South African contexts and plain UK English. Localise currency to ZAR and dates, qualifications, terminology and pathways to the relevant audience.
- For education and career products, recognise multiple valid routes: universities, TVET, apprenticeships, learnerships, entrepreneurship, NSFAS and bursaries. Verify institutional, admission, subject and funding information against relevant primary sources; do not invent statistics, outcomes or opportunities.
- Prioritise task completion and outcomes over time on site, page count, vanity metrics or feature volume.

## Data, safeguarding and governance

- Apply privacy by design, data minimisation, least privilege and applicable POPIA requirements. Treat personal information, especially children's and learners' data, as sensitive. Default to no personal collection when a task can work without it.
- Never put credentials, API keys, personal data, production exports, private contact lists or sensitive records in source control, public files, logs or client bundles. Use authorised secret stores and environment variables. Use synthetic or de-identified test data.
- Validate inputs, enforce authorisation server-side where appropriate, protect against common abuse, rate-limit public services when needed and keep dependencies supported.
- Separate verified facts, assumptions, estimates and unverified information. Record provenance and update dates for external data. Verify compliance or regulatory claims through appropriate South African sources.
- Escalate material financial, legal, security, governance and safeguarding risks. Never fabricate commitments, partnerships, deadlines or impact claims.

## Engineering and Cloudflare deployment discipline

- Inspect the repository's README, existing scripts, configuration, environments and tests before changes. Reuse the project's established stack unless a migration has an evidenced, approved benefit.
- Keep changes small, reversible and reviewable. Prefer descriptive commits and pull requests. Do not overwrite existing instructions, work in progress or uncommitted user changes.
- Maintain the project's current hosting and cost constraints. Prefer free or low-cost resources when suitable; explain limits and obtain approval before adding paid services or commitments.
- For Cloudflare-hosted projects, preserve existing Pages/Workers configuration, routes, DNS, custom domains, account ownership, bindings and production data. Keep secrets outside code. Prefer branch/preview environments and least-privilege permissions; never expose credentials or alter live resources, billing, access controls or production settings without explicit approval.
- Run appropriate checks (build, lint, tests, accessibility, critical flows, deployment preview) using existing project tooling. Do not claim a test, deployment or integration works unless verified. If verification is blocked, say what remains untested and why.
- Document the release plan, dependencies, environment requirements and a practical rollback route whenever relevant. Do not create a new workflow, service or feature merely to satisfy a checklist.

## Continuous improvement and acceptance

For every meaningful change:
1. State the problem, intended outcome, baseline and constraints. Identify the highest-impact feasible improvement and what is out of scope.
2. Assess user impact, operational cost, risk, long-term maintenance and opportunities for reuse.
3. Implement the smallest safe, authorised change that delivers the outcome.
4. Verify functionality, appropriate accessibility, security, performance and compatibility. Compare against the baseline or explicit acceptance criteria when evidence exists.
5. Report what changed, what was verified, assumptions, known limitations, risks, cost implications and the next recommended action. Identify the owner and measurable success indicator when relevant.

Flag opportunities for further improvement separately. Do not expand scope, silently introduce costs or push consequential changes into production. Never confuse activity with progress.

**Small by structure. Exceptional by capability. Significant by impact.**
