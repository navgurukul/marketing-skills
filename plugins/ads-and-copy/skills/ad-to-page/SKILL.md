---
name: ad-to-page
description: Runs a Google Ads campaign and its landing page as one piece of work, so the ad and the page make the same promise. Use when someone wants a new campaign with a landing page, ads and page copy together, asks which marketing skill to start with, or has clicks but few sign-ups. For one narrow job (only negatives, only headlines) use that skill directly.
---

# Ad to page

The other skills in this plugin come from two projects that don't know about each other. This one puts them in order and
makes them share the same facts.

## 1. One set of facts

1. Run **product-marketing** first. It keeps `.agents/product-marketing.md`: audience, positioning, the words people use.
2. For Google Ads work, also fill `account-profile.md` (template: `../rsa-asset-writer/references/account-profile.md`).
3. Write `facts.md`, one provable fact per line with its source. This one file feeds both checkers: `--facts` in
   **rsa-asset-writer**, and the source file in **marketing-copywriting**. If the ad and the page use different facts
   files, they will drift apart.

If the three disagree, stop and ask which is right.

## 2. The order

| Step | Skill | What it hands on |
| --- | --- | --- |
| What people search | **keyword-research** | One theme per ad group, and negatives |
| The ad | **rsa-asset-writer** | `ad.csv` with 0 FAIL from its script |
| The page's argument | **copywriting** | Page draft that opens with the ad's promise, in the searcher's words |
| Fact check on the page | **marketing-copywriting**, step 4 only | `0 to fix` from `copy_check.py` |
| Ad and page agree | **postclick-message-match** | The biggest mismatch, fixed |
| Will people act | **cro** | Changes to layout, form and button |
| After launch, weekly | **search-term-miner**, **conversion-lag-check** | Negatives; whether a drop is real |

Start in the middle if part of it exists. For "clicks but no sign-ups", check **conversion-lag-check** first, then
**postclick-message-match**, then **cro**.

## 3. When two skills do the same job

- **Page copy:** **copywriting** writes; **marketing-copywriting** checks. With fewer than 8 facts, follow
  marketing-copywriting and write only the first screen.
- **Headlines:** **rsa-asset-writer**, because a script checks it. **rsa-headline-generator** is for quick ideas.
- **Search terms:** **search-term-miner** when there is a CSV; **negative-keyword-analyzer** for pasted text.
- **Page review:** **landing-page-quick-audit** for a first look; **cro** for the full job.

## 4. NavGurukul's rules win

- Say only what we can prove. No invented numbers, reviews, results or job promises.
- Never put a learner's name, photo or story in an ad or on a page without their consent.
- Don't upload learner or donor lists anywhere. Search terms and campaign exports are enough for this work.
- Leave out tool branding: no PPC.io headers in scripts, no Postclick links in finished work.
- The Postclick skills work on pasted copy. Don't start a paid audit without a person's yes.
- Hand over drafts. A person approves anything that spends money, changes a live campaign or publishes a page.
