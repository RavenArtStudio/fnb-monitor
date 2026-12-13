# fnbperformance.com, search visibility audit, 14 Dec 2026

Scored on the 13 Nov criteria (0 to 10 per sub-metric, repo weights). Evidence per sub-metric sits in `data/cube.json`. The site is audited as it is after the V2 copy release of 13 Dec.

Overall audit: 5.83 (13 Nov) to 7.33.

| Block | Weight | 13 Nov | 14 Dec |
|---|---|---|---|
| Technical SEO | 12 | 7.55 | 9.50 |
| On-page | 12 | 7.38 | 9.28 |
| Content and topical authority | 15 | 7.05 | 8.70 |
| Structured data | 8 | 7.65 | 8.88 |
| Entity and local | 10 | 3.73 | 4.45 |
| Off-site authority | 8 | 0.60 | 0.35 |
| GEO | 15 | 7.20 | 9.20 |
| AI-answer visibility | 8 | 1.75 | 3.05 |
| Arabic and international | 7 | 7.03 | 8.45 |
| Measurement readiness | 5 | 4.70 | 7.40 |

## Sources

- Live pages read on 13 Dec: home, Arabic home, About, Talabat and Deliveroo guide (EN and AR), Corporate Tax guide, food cost and gratuity calculators, sitemap.xml, robots.txt, llms.txt.
- Last good crawl: 12 Dec 23:02 UTC, before V2. Both 13 Dec crawls read 0 pages, so the 11 URLs that V2 added have not been checked by the crawler.
- Search Console and Analytics readings from the 13 Dec 22:16 snapshot (Google reads still worked).
- Ahrefs free Domain Rating, read 13 Dec. Semrush figures are from 16 Nov: the account has no API units left, and the Ahrefs plan does not allow backlink stats.
- Web search on the brand, the domain and "restaurant accounting dubai".

## Five findings that matter most

1. The site work is mostly done. GEO is 9.2 and the technical and on-page blocks are 9.3 to 9.5. V2 brought labelled short answers, dated official sources (MoF decree-laws, Cabinet Decision 116/2022, MD 84/2025), FAQs, and 69 of 69 Arabic twins.
2. Google barely shows the site yet. 4 of 17 target searches got one impression each in 28 days, at positions 12 to 81. All 6 Arabic targets got none. AI assistants sent 0 visits.
3. Off-site authority is close to zero. Ahrefs DR is 0.0, Semrush Authority Score was 2, and the 144 referring domains are spam (the strongest scores 12). No third-party page names the firm. This block is now the largest gap against target.
4. The entity details are thin. There is no street address or trade licence number anywhere, and the structured-data address has no city. Profiles are two LinkedIn pages and WhatsApp, with no directory listings and no reviews.
5. Some dates contradict each other and the calculators are unattributed. The Talabat guide says "Updated 13 December 2026" but "sources last checked 16 Nov 2026". The calculators name no author. The tool_used event has fired 0 times, although calculators are the main asset.

## What only the owner can do

- Get links and mentions from UAE F&B, finance or business sites, such as a data piece for Gulf News, Khaleej Times or Hospitality News ME, or partner posts by POS and accounting software vendors.
- Complete the Google Business Profile and collect the first client reviews and LinkedIn recommendations.
- List the firm in UAE business directories and in the Zoho, Xero and QuickBooks advisor directories, with identical details.
- Publish the trade licence number and a business address.
- Verify Bing Webmaster Tools.
- Give the service account access to the Analytics Admin API so the key-event setting can be read, and mark generate_lead as a key event.

## Not verified

- The V2 crawl-level checks (status, canonicals, structured data, internal links): no crawl has run since V2.
- Google Business Profile contents and reviews.
- Current backlink counts.
- Indexation of the new URLs.
