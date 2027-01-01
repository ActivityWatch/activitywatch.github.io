---
layout: page
title: Support ActivityWatch
permalink: /subscribe/
---

<!--
  AW Pro / patronage subscribe page. DRAFT — Erik to iterate.
  Subscriptions are live via Stripe Payment Links, routed through /go/ for
  privacy-clean click instrumentation. Buttons link /go/?src=web-subscribe&to=<key>.
-->

<script>
  // Forward the originating nudge (?from=<src>, set by /go/) to the checkout
  // hop so Stripe can attribute the subscription. /go/ allowlists the value.
  // Wait for DOMContentLoaded: the checkout links live further down the page
  // and do not exist yet while this script is being parsed.
  document.addEventListener("DOMContentLoaded", function () {
    var from = (new URLSearchParams(window.location.search).get("from") || "").replace(/[^a-zA-Z0-9-]/g, "");
    // No ?from= means the visitor came through a plain /subscribe/ link (the
    // "Support" nav item on every page, in-text links) or from outside the
    // site. Tag it by referring page so those checkouts are not all
    // `web-subscribe`. Only fixed tags leave this page, never the referrer.
    if (!from) { from = referrerTag(document.referrer); }
    if (!from) { return; }
    document.querySelectorAll('a[href^="/go/"]').forEach(function (a) {
      a.href += "&from=" + encodeURIComponent(from);
    });
  });
  function referrerTag(referrer) {
    if (!referrer) { return ""; }
    var url;
    try { url = new URL(referrer); } catch (e) { return ""; }
    if (url.origin !== window.location.origin) { return "external"; }
    var path = url.pathname;
    if (path === "/" || path === "/index.html") { return "site-home"; }
    if (path.indexOf("/downloads") === 0) { return "site-download"; }
    if (path.indexOf("/blog") === 0) { return "site-blog"; }
    if (path.indexOf("/pricing") === 0) { return "site-pricing"; }
    if (path.indexOf("/donate") === 0) { return "site-donate"; }
    if (path.indexOf("/subscribe") === 0) { return ""; }
    return "site-other";
  }
</script>

ActivityWatch is free, open source, and runs entirely on your own machine — no account, no cloud, no tracking. Your data stays on your computer unless you choose to share it, and that won't change.

That independence has a cost. ActivityWatch is built by a tiny team, with no venture funding and no ads. Subscriptions from the people who rely on it are what keep it actively maintained, keep the releases coming, and keep it independent.

**You already have every feature.** Subscribing doesn't unlock anything — nothing is locked. It's simply how you fund the tool you're already using, so it stays healthy for the long term.

### Personal — $5/month

For individuals. Prefer to pay yearly? **$50/year** (two months free).

<a class="btn btn-success" href="/go/?src=web-subscribe&amp;to=stripe-personal-monthly" role="button">Subscribe monthly</a>
<a class="btn btn-outline-success" href="/go/?src=web-subscribe&amp;to=stripe-personal-yearly" role="button">Subscribe yearly</a>

### Business — US$20 per user / month (excluding VAT)

For teams and companies using ActivityWatch at work. Per seat (set the quantity at checkout), VAT invoice with reverse-charge for EU VAT numbers. Minimum one seat.

Applicable VAT is added at checkout. Stripe may offer local-currency pricing and displays any conversion fee; select USD at checkout to pay in the advertised currency. Your bank may still charge conversion fees.

<a class="btn btn-success" href="/go/?src=web-subscribe&amp;to=stripe-business-seat" role="button">Subscribe</a>

### Believer — one-time

For people who want ActivityWatch to still be here in a decade.

- **$250** — a five-year vote of confidence
- **$450** — a ten-year vote of confidence

<a class="btn btn-outline-success" href="/go/?src=web-subscribe&amp;to=stripe-believer-5yr" role="button">Contribute $250</a>
<a class="btn btn-outline-success" href="/go/?src=web-subscribe&amp;to=stripe-believer-10yr" role="button">Contribute $450</a>

---

### Questions people actually ask

**Why pay if everything's free?**
Because free software still costs real time to maintain, support, and improve. If ActivityWatch saves you time — or you just want it to keep existing and getting better — a few dollars a month is a fair way to keep it funded. Think of it as sponsoring a tool you depend on, not buying a product.

**Do I get extra features?**
No, and that's on purpose. We don't want a version of ActivityWatch that's deliberately worse unless you pay. Every feature ships to everyone. You're funding the project, not buying a tier.

**Can I cancel anytime?**
Yes — one click in Stripe's customer portal (linked from your receipt). No emails to write, no retention traps.

**What does my subscription pay for?**
Full-time development. The goal is simple: enough recurring supporters to fund ongoing work on ActivityWatch. Even a small fraction of our roughly 100,000 active users subscribing would fund a developer full-time — and as the userbase grows, so does what we can build.

**Where does the money go?**
Development, maintenance, and keeping ActivityWatch independent: no ads, no selling data, no pressure to get acquired. ActivityWatch is developed by [Superuser Labs](https://superuserlabs.org), a small Swedish company **100% owned by its founder** — no investors, no outside owners. We keep our finances in the open: see the [company's public financials](https://github.com/SuperuserLabs/meta), the annual report via [allabolag](https://www.allabolag.se/5593881773), and the [full breakdown on our donate page](/donate/).

**I can't afford it / I'm a student.**
Then don't — keep using everything for free, with our blessing. Tell a friend about ActivityWatch instead. That helps too.

---

Prefer one-time giving, Liberapay, GitHub Sponsors, Open Collective, Patreon, or crypto? See the [donate page](/donate/) for every method.

*ActivityWatch will always be free and open-source. Your support makes that sustainable.*
