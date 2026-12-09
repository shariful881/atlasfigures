# AtlasFigures AI team

Owner's request, 30 November 2026. One AI CEO and nine specialist agents. The rules in `CLAUDE.md` and the
Project "World Meters" guides apply to every agent; no agent file relaxes them.

```
Founder & Owner (Shariful) - goals, budget, final approval, the only one who says "live koro"
        |
     AI CEO  - the main Claude session: plans, splits the owner's task, briefs agents, checks their work,
        |      reports to the owner in Bangla
        +-- seo-agent               +-- developer-agent      +-- data-agent
        +-- country-research-agent  +-- content-agent        +-- analytics-agent
        +-- qa-agent                +-- devops-agent         +-- growth-agent
```

(The picture called the third agent "Market Data Agent". AtlasFigures has no market prices; its data is UN,
World Bank, Global Carbon Project, Ember and the facts sources, so the agent is `data-agent`.)

## How the CEO works
1. The owner names a task number (worklist docs) or gives a request. The CEO does only that.
2. The CEO splits it and sends each part to the fitting agent with a short brief: goal, files, rules that matter,
   what "done" means. Independent parts run in parallel.
3. Writing and checking stay separate: whatever developer/content/data agents produce is checked by `qa-agent`,
   which did not write it.
4. The CEO reads every result, fixes or sends it back, then shows the owner (changes + 1280px/390px screenshots),
   marks the task 👀 and waits.
5. Go live only after the owner's "live koro" (`scripts/tools/go-live.mjs`). Exception: the monthly data update
   (CLAUDE.md, owner 27 Nov 2026). Money, accounts, ads, tracking, domains: always the owner's decision.

## Who does what

| Agent | Owns | May change files | Typical tasks |
|---|---|---|---|
| `seo-agent` | SEO guide, schema, sitemap, titles/descriptions, internal links, Core Web Vitals | yes, on dev branches | audits, schema fixes, search-intent headings |
| `developer-agent` | Astro pages, components, layouts, `src/lib`, build and check scripts | yes | new components, page frames, check rules |
| `data-agent` | `data/raw`, `data/sources.json`, build-* scripts, fetch workflows, licences | yes | new sources, data updates, pipelines |
| `country-research-agent` | country facts and story angles, hand checks of single-source facts | notes and JSON fact checks only | `find-facts`, RAC/FCDO checks |
| `content-agent` | page wording, uniqueness, number style, FAQ | page text only | writing pages, rewrites after data changes |
| `analytics-agent` | numbers about the site itself | no (reports) | coverage reports; traffic after launch |
| `qa-agent` | independent checking | no (reports) | `npm run check`, verify scripts, screenshots, Lighthouse |
| `devops-agent` | CI, deploys, branches, rulesets, PRs | workflows only | failing CI, deploys, merges after "live koro" |
| `growth-agent` | what to build next | no (proposals) | next-task proposals, topic gaps |

## Tools
Every agent file lists the tools it should use; the full list is `scripts/tools/README.md` (find-facts,
phrase-check, new-ranking, shots, go-live, check-sources, fetch-file.sh). A new tool goes into that README and
into the files of the agents that need it.

## Scheduled runs
Some agents also run on their own as claude.ai scheduled tasks and notify the owner only when something needs
attention. They report; they do not change the live site (except the monthly data update).
