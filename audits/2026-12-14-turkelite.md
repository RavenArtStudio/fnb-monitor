# turkelitemedcare.com, search visibility audit, 14 Dec 2026

This is the first manual audit. It replaces the 20 Nov baseline, which was made of the first day's measured readings plus judged scores. The cube now carries `audit_label: Audit`, and the baseline is kept in `audit_history`. Evidence per sub-metric sits in `data/sites/turkelite/cube.json`.

Overall: 6.02 (20 Nov baseline) to 5.68.

| Block | Weight | 20 Nov | 14 Dec |
|---|---|---|---|
| Medical trust | 16 | 4.21 | 3.00 |
| Treatment coverage and depth | 14 | 9.30 | 8.95 |
| GEO and AI answers | 12 | 5.57 | 5.12 |
| Technical SEO | 10 | 9.69 | 9.76 |
| On-page | 10 | 9.10 | 8.42 |
| Languages | 10 | 7.94 | 7.96 |
| Entity and local | 8 | 1.70 | 2.20 |
| Off-site authority | 8 | 0.75 | 0.40 |
| Structured data | 7 | 3.44 | 3.44 |
| Measurement readiness | 5 | 5.28 | 5.40 |

Most of the fall comes from evidence the baseline had not judged, not from a change on the site:

- Authors, dates and credentials: 6.7 to 3.0. Guides and procedure pages show no author and no date.
- Quotable facts: 5.5 to 4.0.
- Recovery and risks: 9.7 to 7.5. All-on-4 gives no recovery timeline and has no risks section.
- English search presence: 6.7 to 3.3, from Search Console.

## Sources

- Live pages read on 13 Dec: home, All-on-4 (EN and DE), /guides/choosing-a-clinic, sitemap.xml, robots.txt and llms.txt (which does not load).
- Last good crawl: 12 Dec 23:15 UTC. The site had no release since then.
- Search Console and Analytics readings from the 13 Dec 22:24 snapshot.
- Ahrefs free Domain Rating and web search, both 13 Dec.

## Five findings that matter most

1. Medical trust is the weakest heavy block at 3.0. A named medical reviewer appears on 3 of 110 treatment pages. No clinic or accreditation is named anywhere. Guides carry no author or date, and /guides/choosing-a-clinic cites no source.
2. Structured data is broken site-wide. 720 JSON-LD blocks fail to parse or lack @context: the Blade templates strip `@context`. Only 30 of 699 pages carry valid markup, and none has MedicalProcedure markup. This one template fix lifts Coverage, the Organization node (Entity clarity) and sameAs.
3. The site has no off-site footprint. Ahrefs DR is 0.0, there are no reviews (the home page says patient stories are still to come), and no third-party page names the brand. No social profile is linked and no directory listing exists.
4. Content breadth and language parity are strong: 10 of 10 treatment areas, 233 of 233 pages in German and in Arabic, a price on 100 of 100 procedure pages, 623 of 699 pages indexed and PageSpeed 100. Search presence lags: English 2 of 6 targets, German 3 of 6, Arabic 1 of 6.
5. The GEO basics are missing. There is no llms.txt, no Organization node and no dated facts, and AI assistants sent 0 visits.

## What only the owner can do

- Name the reviewing doctors (specialty and registration) and the partner clinics with their JCI or Ministry of Health accreditation.
- Publish the health-tourism authorisation number and a phone number.
- Create the Google Business Profile for the Istanbul office and the social profiles, then link them to the site and back.
- Collect patient reviews on Google or Trustpilot, and get listed on medical-travel directories.
- Verify Bing Webmaster Tools.

## For the site developer

- Restore `@context` in the templates.
- Add MedicalProcedure markup and an Organization node.
- Publish llms.txt and an IndexNow key.
- Add an author and an updated date to guides.

## Not verified

- The Google Business Profile.
- Reviews on Google and Trustpilot.
- Backlink counts.
