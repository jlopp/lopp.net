"""
Canonical SEO metadata, related-resource internal link mesh, People-Also-Ask FAQ
content, and transcript-to-resource topic classifier rules for lopp.net.
"""

from __future__ import annotations

import re

SITE_ORIGIN = "https://www.lopp.net"

# 1. Optimized <title>, <meta name="description">, and 1200x630 OG card slug
#    for every core page and all 42 Bitcoin & Lightning resource pages.
SEO_META_OVERRIDES: dict[str, dict[str, str]] = {
    "index.html": {
        "title": "Jameson Lopp — Bitcoin Security Engineer, Cypherpunk & Resources",
        "description": "Personal site of Jameson Lopp (Casa Co-founder & CSO): Bitcoin self-custody security research, 2,500+ curated educational links, articles, and 348 transcripts.",
        "og_slug": "home",
    },
    "articles.html": {
        "title": "Bitcoin Security, Privacy & Node Engineering Articles | Jameson Lopp",
        "description": "Read 360+ in-depth technical articles and benchmarks by Jameson Lopp covering Bitcoin node performance, multisig key security, privacy, mining, and governance.",
        "og_slug": "articles",
    },
    "presentations.html": {
        "title": "Bitcoin Keynotes & Technical Presentations | Jameson Lopp",
        "description": "Watch 60+ conference keynotes and technical talks by Jameson Lopp with local video archives and full transcripts on Bitcoin security, nodes, and sovereignty.",
        "og_slug": "presentations",
    },
    "interviews.html": {
        "title": "Bitcoin, Self-Custody & Privacy Podcast Interviews | Jameson Lopp",
        "description": "Listen to 280+ podcast and media interviews with Jameson Lopp featuring local audio/video archives and searchable transcripts on Bitcoin security and privacy.",
        "og_slug": "interviews",
    },
    "projects.html": {
        "title": "Open-Source Bitcoin Tools, Calculators & Benchmarks | Jameson Lopp",
        "description": "Explore open-source Bitcoin tools created by Jameson Lopp: Statoshi, Metal Seed Storage Reviews, fee & UTXO calculators, Bitcoin Core config builder, and more.",
        "og_slug": "projects",
    },
    "bitcoin-information.html": {
        "title": "Bitcoin Information & Educational Resources Directory | Jameson Lopp",
        "description": "Explore 2,260+ hand-curated, affiliate-free Bitcoin educational resources across 40 topics: beginner guides, non-custodial wallets, full nodes, security & dev docs.",
        "og_slug": "bitcoin-information",
    },
    "lightning-information.html": {
        "title": "Bitcoin Lightning Network Resources, Wallets & Dev Tools | Lopp",
        "description": "Curated directory of 299 Bitcoin Lightning Network resources across 34 sections: BOLT specs, non-custodial wallets, LND & CLN node tools, LSPs, and research.",
        "og_slug": "lightning-information",
    },
    "bitcoin-information/bitcoin-explained.html": {
        "title": "Bitcoin Explained Simply: Visual Beginner's Guide | Jameson Lopp",
        "description": "Learn how Bitcoin works in plain English with 70+ visual slides covering digital scarcity, private keys, wallets, proof-of-work mining, and peer-to-peer nodes.",
        "og_slug": "bitcoin-explained",
    },
    "bitcoin-information/getting-started.html": {
        "title": "Getting Started with Bitcoin: Beginner Guide & Whitepaper | Lopp",
        "description": "Start learning Bitcoin safely with 56 vetted resources: interactive explainers, Satoshi Nakamoto's whitepaper & translations, and common myths debunked.",
        "og_slug": "getting-started",
    },
    "bitcoin-information/recommended-wallets.html": {
        "title": "Best Non-Custodial Bitcoin Wallets & Hardware Backups | Lopp",
        "description": "Compare proven non-custodial Bitcoin hardware and software wallets, wallet feature matrices, stress-tested metal seed backups, and wallet recovery tools.",
        "og_slug": "recommended-wallets",
    },
    "bitcoin-information/full-node.html": {
        "title": "How to Run a Bitcoin Full Node: Software, DIY & Hardware | Lopp",
        "description": "Verify your own Bitcoin transactions with 44 vetted full node resources: Bitcoin Core software, node dashboards, Raspberry Pi DIY guides, and turnkey hardware.",
        "og_slug": "full-node",
    },
    "bitcoin-information/security.html": {
        "title": "Bitcoin Security, Cold Storage & Multisig Self-Custody Guides | Lopp",
        "description": "Protect your private keys with 52 vetted Bitcoin security guides: air-gapped cold storage, multisig setups, PGP binary verification, opsec, and scam patterns.",
        "og_slug": "security",
    },
    "bitcoin-information/buying-earning.html": {
        "title": "How to Buy & Earn Bitcoin: Vetted Exchanges, No-KYC & DCA | Lopp",
        "description": "Acquire BTC without referral bias across 84 vetted platforms: spot exchanges, privacy-preserving no-KYC P2P markets, automatic DCA tools, and Bitcoin IRAs.",
        "og_slug": "buying-earning",
    },
    "bitcoin-information/fee-estimates.html": {
        "title": "Bitcoin Transaction Fee Estimators & Mempool Calculators | Lopp",
        "description": "Avoid overpaying on-chain fees with 17 live Bitcoin mempool fee estimators, sat/vB confirmation dashboards, vbyte size calculators, and UTXO consolidation tools.",
        "og_slug": "fee-estimates",
    },
    "bitcoin-information/privacy.html": {
        "title": "Bitcoin Privacy Guides, CoinJoin Tools & Digital OpSec | Lopp",
        "description": "Strengthen your financial and digital privacy with 85 vetted resources: Bitcoin UTXO hygiene guides, CoinJoin software, encrypted messengers, Tor, and anon SIMs.",
        "og_slug": "privacy",
    },
    "bitcoin-information/history.html": {
        "title": "History of Bitcoin: Satoshi Archives, Scaling Wars & Hacks | Lopp",
        "description": "Explore 119 primary-source Bitcoin history archives: Satoshi Nakamoto's emails & forum posts, cypherpunk precursors, blocksize war logs, and hack post-mortems.",
        "og_slug": "history",
    },
    "bitcoin-information/books.html": {
        "title": "Best Bitcoin Books: Technical, History & Sound Money List | Lopp",
        "description": "Curated reading list of 125 essential Bitcoin books organized by level: beginner explainers, protocol engineering, Bitcoin history, Austrian economics & freedom.",
        "og_slug": "books",
    },
    "bitcoin-information/economics.html": {
        "title": "Bitcoin Economics, Sound Money Essays & Free Austrian Books | Lopp",
        "description": "Study Bitcoin's monetary properties through 95 curated economics essays, free downloadable Austrian school classics, inflation datasets, and sound money books.",
        "og_slug": "economics",
    },
    "bitcoin-information/investment-theses.html": {
        "title": "Bitcoin Investment Theses, Corporate Treasuries & Valuation | Lopp",
        "description": "Read 74 institutional and independent Bitcoin investment theses, public corporate BTC treasury trackers, on-chain valuation models, and altcoin critiques.",
        "og_slug": "investment-theses",
    },
    "bitcoin-information/trading.html": {
        "title": "Bitcoin Trading Charts, Market Analytics, Bots & Simulators | Lopp",
        "description": "Curated directory of 59 advanced Bitcoin trading tools: real-time charting & derivatives metrics, open-source trading bots, pro terminals, and paper simulators.",
        "og_slug": "trading",
    },
    "bitcoin-information/exchange-data.html": {
        "title": "Bitcoin Market Data, Price APIs, Reference Indexes & ETFs | Lopp",
        "description": "Track global BTC liquidity across 32 vetted market data aggregators, programmatic exchange rate APIs, institutional price indexes, and spot Bitcoin ETF trackers.",
        "og_slug": "exchange-data",
    },
    "bitcoin-information/statistics-metrics.html": {
        "title": "Bitcoin On-Chain Statistics, Node Counts & Network Metrics | Lopp",
        "description": "Monitor Bitcoin network health with 48 live data dashboards covering UTXO set growth, hashrate, reachable full node geography, supply distribution, and uptime.",
        "og_slug": "statistics-metrics",
    },
    "bitcoin-information/mining.html": {
        "title": "Bitcoin Mining Guides, Home Heat Reuse & Energy Research | Lopp",
        "description": "Understand proof-of-work with 49 vetted Bitcoin mining resources: ASIC & pleb home mining guides, Stratum V2 pools, profitability calculators, and energy studies.",
        "og_slug": "mining",
    },
    "bitcoin-information/developer-tools.html": {
        "title": "Bitcoin Developer Tools, SDKs, Electrum Servers & Scripting | Lopp",
        "description": "Build on Bitcoin with 105 open-source developer tools: Rust/Python/JS/Go SDKs, Electrum servers, RPC APIs, PSBT & Script debuggers, and signet/testnet faucets.",
        "og_slug": "developer-tools",
    },
    "bitcoin-information/technical-resources.html": {
        "title": "Bitcoin Technical Documentation, BIPs, Covenants & Research | Lopp",
        "description": "Master Bitcoin under the hood with 132 engineering resources: protocol specs, BIPs, Bitcoin Core contribution guides, Miniscript, covenants, and quantum papers.",
        "og_slug": "technical-resources",
    },
    "bitcoin-information/block-explorers.html": {
        "title": "Bitcoin Block Explorers, Open-Source Self-Hosted & Analysis | Lopp",
        "description": "Inspect blocks, mempool queues, and transactions using 43 vetted Bitcoin block explorers, privacy-preserving self-hosted open-source explorers, and broadcast tools.",
        "og_slug": "block-explorers",
    },
    "bitcoin-information/visualizations.html": {
        "title": "Realtime Bitcoin Transaction, Mempool & Block Visualizations | Lopp",
        "description": "Watch the Bitcoin network in action across 29 interactive 3D mempool visualizers, live peer-to-peer transaction streams, block art, and historical price visuals.",
        "og_slug": "visualizations",
    },
    "bitcoin-information/video-presentations.html": {
        "title": "Bitcoin Conference Talks, Technical Lectures & Video Archives | Lopp",
        "description": "Watch thousands of recorded Bitcoin technical lectures, conference keynotes (Scaling Bitcoin, Baltic Honeybadger, MIT Expo, TABConf), and BitDevs meetup talks.",
        "og_slug": "video-presentations",
    },
    "bitcoin-information/documentaries.html": {
        "title": "Best Bitcoin Documentaries: Full-Length Films & History | Lopp",
        "description": "Stream 26 full-length Bitcoin documentaries examining cypherpunk origins, Satoshi Nakamoto, sound money vs. fiat inflation, and global grassroots adoption.",
        "og_slug": "documentaries",
    },
    "bitcoin-information/podcasts.html": {
        "title": "Best Bitcoin Podcasts: Active Technical, Macro & News Shows | Lopp",
        "description": "Subscribe to 49 active, high-signal audio and video Bitcoin podcasts covering protocol development, self-custody security, macroeconomics, and mining.",
        "og_slug": "podcasts",
    },
    "bitcoin-information/blogs.html": {
        "title": "Best Bitcoin Blogs: Core Developers, Security & Commentary | Lopp",
        "description": "Follow 67 curated Bitcoin blogs split between deep protocol engineering write-ups by Core contributors and accessible monetary, privacy, and security essays.",
        "og_slug": "blogs",
    },
    "bitcoin-information/news.html": {
        "title": "Reputable Bitcoin News Sites & Technical Newsletters | Jameson Lopp",
        "description": "Stay informed without hype via 22 vetted Bitcoin news publications and technical email newsletters including Bitcoin Optech, Bitcoin Magazine, and TLDR.",
        "og_slug": "news",
    },
    "bitcoin-information/discussion-forums.html": {
        "title": "Bitcoin Discussion Forums, Developer Mailing Lists & Communities | Lopp",
        "description": "Join active Bitcoin technical and community discussions across Bitcoin-Dev mailing lists, Delving Bitcoin, StackExchange, Bitcointalk, IRC, Reddit, and Nostr.",
        "og_slug": "discussion-forums",
    },
    "bitcoin-information/events.html": {
        "title": "Bitcoin Conferences, BitDevs Seminars & Global Meetups | Lopp",
        "description": "Find in-person Bitcoin events across 260+ listings: global event calendars, annual conferences, technical BitDevs Socratic Seminars, and meetups on 6 continents.",
        "og_slug": "events",
    },
    "bitcoin-information/twitter.html": {
        "title": "Curated Bitcoin X (Twitter) Lists: Core Devs & Researchers | Lopp",
        "description": "Filter out social media noise with curated X (Twitter) lists tracking active Bitcoin Core contributors, protocol researchers, and high-signal analysts.",
        "og_slug": "twitter",
    },
    "bitcoin-information/online-offline-classes.html": {
        "title": "Bitcoin Courses, Developer Bootcamps & Knowledge Quizzes | Lopp",
        "description": "Learn Bitcoin systematically through 43 free and paid online courses, university lectures, in-person developer residencies (Chaincode, Base58), and quizzes.",
        "og_slug": "online-offline-classes",
    },
    "bitcoin-information/careers.html": {
        "title": "Bitcoin Jobs, Developer Grants, Internships & Co-Working | Lopp",
        "description": "Launch a Bitcoin career with 53 vetted resources: Bitcoin-only job boards, summer internships, open-source developer grants (Brink, OpenSats, Spiral), and VCs.",
        "og_slug": "careers",
    },
    "bitcoin-information/charity.html": {
        "title": "Charities Accepting Bitcoin Donations & Open-Source Dev Grants | Lopp",
        "description": "Donate BTC directly to 43 verified nonprofits and humanitarian organizations, or fund open-source Bitcoin protocol engineers through 501(c)(3) grant programs.",
        "og_slug": "charity",
    },
    "bitcoin-information/merchant-adoption.html": {
        "title": "Where to Spend Bitcoin: Merchant Directories & BTCPay Tools | Lopp",
        "description": "Spend or accept BTC using 60 vetted resources: global merchant maps, self-hosted BTCPay Server integrations, payment processors, gift cards, and debit cards.",
        "og_slug": "merchant-adoption",
    },
    "bitcoin-information/tax-accounting.html": {
        "title": "Bitcoin Tax Software, Crypto CPAs & Valuation Appraisers | Lopp",
        "description": "Calculate cost basis and capital gains accurately with 34 vetted Bitcoin tax accounting tools, specialized cryptocurrency CPA firms, and qualified appraisers.",
        "og_slug": "tax-accounting",
    },
    "bitcoin-information/legal.html": {
        "title": "Bitcoin Legal Resources, Global Regulations & Crypto Law Firms | Lopp",
        "description": "Navigate digital-asset law with 19 curated Bitcoin legal news portals, country-by-country regulatory trackers, policy advocacy groups, and specialty law firms.",
        "og_slug": "legal",
    },
    "bitcoin-information/governance.html": {
        "title": "How Bitcoin Governance Works: Rough Consensus, BIPs & Nodes | Lopp",
        "description": "Understand who controls Bitcoin through 17 foundational essays and academic papers on BIPs, Bitcoin Core maintainer review, economic nodes, and fork resistance.",
        "og_slug": "governance",
    },
    "bitcoin-information/forks.html": {
        "title": "Bitcoin Forks Explained: Soft vs Hard Forks & BTC/BCH Data | Lopp",
        "description": "Compare Bitcoin consensus forks with 13 analytical guides covering BTC vs. Bitcoin Cash metrics, historical fork timelines, and fork-coin claiming safety.",
        "og_slug": "forks",
    },
    "bitcoin-information/other-layers.html": {
        "title": "Bitcoin Layer 2 Protocols: Sidechains, BitVM, Statechains & Ecash | Lopp",
        "description": "Explore 83 technical resources across 16 Bitcoin Layer-2 protocol families: Lightning, Liquid/Fedimint, Drivechains, Statechains, BitVM, DLCs, and Rollups.",
        "og_slug": "other-layers",
    },
    "bitcoin-information/art-music.html": {
        "title": "Bitcoin Fine Art, Memes, Music & Cypherpunk Apparel | Jameson Lopp",
        "description": "Discover Bitcoin culture across 58 curated creators: physical cryptographic fine art, iconic historical memes, Bitcoin music, digital art, and apparel.",
        "og_slug": "art-music",
    },
    "bitcoin-information/data-anchor.html": {
        "title": "Bitcoin Data Anchoring, OpenTimestamps & OP_RETURN Guides | Lopp",
        "description": "Learn how cryptographic proofs and documents are anchored immutably to the Bitcoin blockchain using OpenTimestamps, OP_RETURN explorers, and timestamping tools.",
        "og_slug": "data-anchor",
    },
    "bitcoin-information/other-resources.html": {
        "title": "More Curated Bitcoin Directories & International Guides | Lopp",
        "description": "Explore 51 complementary Bitcoin resource lists, educational Bitcoin portals in 20+ non-English languages, and foundational cryptography references.",
        "og_slug": "other-resources",
    },
}

# Short display labels + blurbs for Related Resource Guides cross-link cards
GUIDE_CARD_INFO: dict[str, tuple[str, str]] = {
    "bitcoin-information.html": ("All 40 Bitcoin Topics", "Return to the main Bitcoin Information directory"),
    "lightning-information.html": ("Lightning Network Resources", "BOLT specs, LN wallets, node tools & liquidity"),
    "bitcoin-information/bitcoin-explained.html": ("Bitcoin Explained (Visual Guide)", "70+ illustrated slides explaining Bitcoin from scratch"),
    "bitcoin-information/getting-started.html": ("Getting Started with Bitcoin", "First steps, the whitepaper & common myths debunked"),
    "bitcoin-information/recommended-wallets.html": ("Recommended Bitcoin Wallets", "Vetted hardware/software wallets & metal seed backups"),
    "bitcoin-information/full-node.html": ("Running a Bitcoin Full Node", "Bitcoin Core, DIY node builds & plug-and-play boxes"),
    "bitcoin-information/security.html": ("Bitcoin Security & Cold Storage", "OpSec checklists, multisig, PGP verification & scams"),
    "bitcoin-information/buying-earning.html": ("Buying & Earning Bitcoin", "Vetted spot exchanges, no-KYC P2P, DCA & IRAs"),
    "bitcoin-information/fee-estimates.html": ("Transaction Fee Estimators", "Live mempool sat/vB dashboards & size calculators"),
    "bitcoin-information/privacy.html": ("Bitcoin Privacy & OpSec", "UTXO coin control, CoinJoin tools & encrypted comms"),
    "bitcoin-information/history.html": ("History of Bitcoin", "Satoshi archives, cypherpunks, scaling wars & hacks"),
    "bitcoin-information/books.html": ("Essential Bitcoin Books", "125+ titles on protocol tech, history & sound money"),
    "bitcoin-information/economics.html": ("Bitcoin Monetary Economics", "Austrian economics essays, inflation data & free books"),
    "bitcoin-information/investment-theses.html": ("Bitcoin Investment Theses", "Institutional theses, corporate treasuries & models"),
    "bitcoin-information/trading.html": ("Trading Charts & Simulators", "Orderbook analytics, derivatives charts & trading bots"),
    "bitcoin-information/exchange-data.html": ("Exchange Data, APIs & ETFs", "Market aggregators, price APIs, indexes & spot ETFs"),
    "bitcoin-information/statistics-metrics.html": ("On-Chain & Node Statistics", "Blockchain metrics, UTXO analytics & reachable nodes"),
    "bitcoin-information/mining.html": ("Bitcoin Mining & Energy", "ASIC & home mining guides, pools & energy research"),
    "bitcoin-information/developer-tools.html": ("Bitcoin Developer Tools", "Language SDKs, Electrum servers, PSBT & Script tools"),
    "bitcoin-information/technical-resources.html": ("Technical Docs & BIPs", "Protocol specs, Core contributing, covenants & quantum"),
    "bitcoin-information/block-explorers.html": ("Bitcoin Block Explorers", "Mainstream & self-hosted open-source block explorers"),
    "bitcoin-information/visualizations.html": ("Realtime Visualizations", "Interactive 3D mempool, block & transaction visuals"),
    "bitcoin-information/video-presentations.html": ("Conference Video Archives", "Technical talks from Scaling Bitcoin, MIT Expo & more"),
    "bitcoin-information/documentaries.html": ("Bitcoin Documentaries", "Full-length films on Bitcoin's origins & global impact"),
    "bitcoin-information/podcasts.html": ("Active Bitcoin Podcasts", "Audio & video shows on engineering, macro & security"),
    "bitcoin-information/blogs.html": ("Curated Bitcoin Blogs", "Technical Core developer blogs & monetary commentary"),
    "bitcoin-information/news.html": ("Bitcoin News & Newsletters", "Signal-focused news sites & Optech-style newsletters"),
    "bitcoin-information/discussion-forums.html": ("Forums & Mailing Lists", "Bitcoin-Dev, Delving Bitcoin, StackExchange & Nostr"),
    "bitcoin-information/events.html": ("Conferences, BitDevs & Meetups", "Global Bitcoin events, Socratic Seminars & local groups"),
    "bitcoin-information/twitter.html": ("Curated Bitcoin X Lists", "Filtered lists of Core developers & researchers"),
    "bitcoin-information/online-offline-classes.html": ("Bitcoin Courses & Bootcamps", "Structured online classes, residencies & quizzes"),
    "bitcoin-information/careers.html": ("Bitcoin Jobs & Dev Grants", "Job boards, internships, open-source grants & hubs"),
    "bitcoin-information/charity.html": ("Bitcoin Charities & Grants", "Verified BTC-accepting nonprofits & developer funding"),
    "bitcoin-information/merchant-adoption.html": ("Where to Spend & Accept BTC", "Merchant maps, BTCPay Server plugins & gift cards"),
    "bitcoin-information/tax-accounting.html": ("Bitcoin Tax & Accounting", "Cost-basis tax software, crypto CPAs & appraisers"),
    "bitcoin-information/legal.html": ("Legal & Global Regulations", "Country regulatory trackers, policy & specialty law firms"),
    "bitcoin-information/governance.html": ("Bitcoin Governance & Consensus", "How BIPs, rough consensus & economic nodes work"),
    "bitcoin-information/forks.html": ("Bitcoin Consensus Forks", "Soft vs. hard forks & BTC/BCH technical comparisons"),
    "bitcoin-information/other-layers.html": ("Bitcoin Layer-2 Protocols", "Sidechains, BitVM, Statechains, DLCs & Chaumian Ecash"),
    "bitcoin-information/art-music.html": ("Bitcoin Art, Memes & Music", "Physical crypto art, historical memes & apparel"),
    "bitcoin-information/data-anchor.html": ("Data Anchoring & Timestamps", "OpenTimestamps, OP_RETURN proofs & explorers"),
    "bitcoin-information/other-resources.html": ("More Lists & Languages", "Other Bitcoin directories & guides in 20+ languages"),
}

# Semantic topical cluster mesh: every resource page links to 6 closely related sibling guides
RELATED_GUIDES_MESH: dict[str, list[str]] = {
    "lightning-information.html": [
        "bitcoin-information/other-layers.html",
        "bitcoin-information/full-node.html",
        "bitcoin-information/recommended-wallets.html",
        "bitcoin-information/merchant-adoption.html",
        "bitcoin-information/developer-tools.html",
        "bitcoin-information/privacy.html",
    ],
    "bitcoin-information/getting-started.html": [
        "bitcoin-information/bitcoin-explained.html",
        "bitcoin-information/recommended-wallets.html",
        "bitcoin-information/security.html",
        "bitcoin-information/buying-earning.html",
        "bitcoin-information/books.html",
        "bitcoin-information/other-resources.html",
    ],
    "bitcoin-information/recommended-wallets.html": [
        "bitcoin-information/security.html",
        "bitcoin-information/full-node.html",
        "bitcoin-information/privacy.html",
        "bitcoin-information/buying-earning.html",
        "bitcoin-information/fee-estimates.html",
        "lightning-information.html",
    ],
    "bitcoin-information/full-node.html": [
        "bitcoin-information/recommended-wallets.html",
        "bitcoin-information/security.html",
        "bitcoin-information/privacy.html",
        "bitcoin-information/statistics-metrics.html",
        "bitcoin-information/block-explorers.html",
        "lightning-information.html",
    ],
    "bitcoin-information/security.html": [
        "bitcoin-information/recommended-wallets.html",
        "bitcoin-information/privacy.html",
        "bitcoin-information/full-node.html",
        "bitcoin-information/history.html",
        "bitcoin-information/getting-started.html",
        "bitcoin-information/technical-resources.html",
    ],
    "bitcoin-information/buying-earning.html": [
        "bitcoin-information/recommended-wallets.html",
        "bitcoin-information/privacy.html",
        "bitcoin-information/security.html",
        "bitcoin-information/fee-estimates.html",
        "bitcoin-information/tax-accounting.html",
        "bitcoin-information/careers.html",
    ],
    "bitcoin-information/fee-estimates.html": [
        "bitcoin-information/block-explorers.html",
        "bitcoin-information/visualizations.html",
        "bitcoin-information/recommended-wallets.html",
        "bitcoin-information/mining.html",
        "bitcoin-information/statistics-metrics.html",
        "lightning-information.html",
    ],
    "bitcoin-information/privacy.html": [
        "bitcoin-information/security.html",
        "bitcoin-information/recommended-wallets.html",
        "bitcoin-information/full-node.html",
        "bitcoin-information/buying-earning.html",
        "bitcoin-information/block-explorers.html",
        "lightning-information.html",
    ],
    "bitcoin-information/history.html": [
        "bitcoin-information/books.html",
        "bitcoin-information/governance.html",
        "bitcoin-information/forks.html",
        "bitcoin-information/documentaries.html",
        "bitcoin-information/security.html",
        "bitcoin-information/economics.html",
    ],
    "bitcoin-information/books.html": [
        "bitcoin-information/getting-started.html",
        "bitcoin-information/economics.html",
        "bitcoin-information/history.html",
        "bitcoin-information/technical-resources.html",
        "bitcoin-information/online-offline-classes.html",
        "bitcoin-information/blogs.html",
    ],
    "bitcoin-information/economics.html": [
        "bitcoin-information/investment-theses.html",
        "bitcoin-information/books.html",
        "bitcoin-information/history.html",
        "bitcoin-information/statistics-metrics.html",
        "bitcoin-information/exchange-data.html",
        "bitcoin-information/getting-started.html",
    ],
    "bitcoin-information/investment-theses.html": [
        "bitcoin-information/economics.html",
        "bitcoin-information/exchange-data.html",
        "bitcoin-information/buying-earning.html",
        "bitcoin-information/statistics-metrics.html",
        "bitcoin-information/books.html",
        "bitcoin-information/tax-accounting.html",
    ],
    "bitcoin-information/trading.html": [
        "bitcoin-information/exchange-data.html",
        "bitcoin-information/statistics-metrics.html",
        "bitcoin-information/investment-theses.html",
        "bitcoin-information/buying-earning.html",
        "bitcoin-information/tax-accounting.html",
        "bitcoin-information/visualizations.html",
    ],
    "bitcoin-information/exchange-data.html": [
        "bitcoin-information/trading.html",
        "bitcoin-information/statistics-metrics.html",
        "bitcoin-information/investment-theses.html",
        "bitcoin-information/buying-earning.html",
        "bitcoin-information/economics.html",
        "bitcoin-information/developer-tools.html",
    ],
    "bitcoin-information/statistics-metrics.html": [
        "bitcoin-information/block-explorers.html",
        "bitcoin-information/full-node.html",
        "bitcoin-information/mining.html",
        "bitcoin-information/fee-estimates.html",
        "bitcoin-information/visualizations.html",
        "bitcoin-information/exchange-data.html",
    ],
    "bitcoin-information/mining.html": [
        "bitcoin-information/statistics-metrics.html",
        "bitcoin-information/fee-estimates.html",
        "bitcoin-information/full-node.html",
        "bitcoin-information/technical-resources.html",
        "bitcoin-information/economics.html",
        "bitcoin-information/history.html",
    ],
    "bitcoin-information/developer-tools.html": [
        "bitcoin-information/technical-resources.html",
        "bitcoin-information/full-node.html",
        "bitcoin-information/block-explorers.html",
        "bitcoin-information/other-layers.html",
        "bitcoin-information/careers.html",
        "lightning-information.html",
    ],
    "bitcoin-information/technical-resources.html": [
        "bitcoin-information/developer-tools.html",
        "bitcoin-information/books.html",
        "bitcoin-information/online-offline-classes.html",
        "bitcoin-information/other-layers.html",
        "bitcoin-information/governance.html",
        "lightning-information.html",
    ],
    "bitcoin-information/block-explorers.html": [
        "bitcoin-information/fee-estimates.html",
        "bitcoin-information/statistics-metrics.html",
        "bitcoin-information/privacy.html",
        "bitcoin-information/full-node.html",
        "bitcoin-information/visualizations.html",
        "bitcoin-information/developer-tools.html",
    ],
    "bitcoin-information/visualizations.html": [
        "bitcoin-information/block-explorers.html",
        "bitcoin-information/statistics-metrics.html",
        "bitcoin-information/fee-estimates.html",
        "bitcoin-information/bitcoin-explained.html",
        "bitcoin-information/art-music.html",
        "lightning-information.html",
    ],
    "bitcoin-information/video-presentations.html": [
        "bitcoin-information/documentaries.html",
        "bitcoin-information/podcasts.html",
        "bitcoin-information/events.html",
        "bitcoin-information/online-offline-classes.html",
        "bitcoin-information/technical-resources.html",
        "bitcoin-information/getting-started.html",
    ],
    "bitcoin-information/documentaries.html": [
        "bitcoin-information/getting-started.html",
        "bitcoin-information/history.html",
        "bitcoin-information/video-presentations.html",
        "bitcoin-information/podcasts.html",
        "bitcoin-information/books.html",
        "bitcoin-information/economics.html",
    ],
    "bitcoin-information/podcasts.html": [
        "bitcoin-information/video-presentations.html",
        "bitcoin-information/news.html",
        "bitcoin-information/blogs.html",
        "bitcoin-information/documentaries.html",
        "bitcoin-information/discussion-forums.html",
        "lightning-information.html",
    ],
    "bitcoin-information/blogs.html": [
        "bitcoin-information/news.html",
        "bitcoin-information/technical-resources.html",
        "bitcoin-information/books.html",
        "bitcoin-information/podcasts.html",
        "bitcoin-information/other-resources.html",
        "bitcoin-information/discussion-forums.html",
    ],
    "bitcoin-information/news.html": [
        "bitcoin-information/blogs.html",
        "bitcoin-information/podcasts.html",
        "bitcoin-information/discussion-forums.html",
        "bitcoin-information/twitter.html",
        "bitcoin-information/events.html",
        "bitcoin-information/legal.html",
    ],
    "bitcoin-information/discussion-forums.html": [
        "bitcoin-information/events.html",
        "bitcoin-information/twitter.html",
        "bitcoin-information/news.html",
        "bitcoin-information/blogs.html",
        "bitcoin-information/technical-resources.html",
        "lightning-information.html",
    ],
    "bitcoin-information/events.html": [
        "bitcoin-information/video-presentations.html",
        "bitcoin-information/discussion-forums.html",
        "bitcoin-information/careers.html",
        "bitcoin-information/online-offline-classes.html",
        "bitcoin-information/news.html",
        "bitcoin-information/merchant-adoption.html",
    ],
    "bitcoin-information/twitter.html": [
        "bitcoin-information/discussion-forums.html",
        "bitcoin-information/blogs.html",
        "bitcoin-information/news.html",
        "bitcoin-information/podcasts.html",
        "bitcoin-information/technical-resources.html",
        "lightning-information.html",
    ],
    "bitcoin-information/online-offline-classes.html": [
        "bitcoin-information/getting-started.html",
        "bitcoin-information/books.html",
        "bitcoin-information/technical-resources.html",
        "bitcoin-information/developer-tools.html",
        "bitcoin-information/careers.html",
        "bitcoin-information/video-presentations.html",
    ],
    "bitcoin-information/careers.html": [
        "bitcoin-information/charity.html",
        "bitcoin-information/developer-tools.html",
        "bitcoin-information/technical-resources.html",
        "bitcoin-information/online-offline-classes.html",
        "bitcoin-information/buying-earning.html",
        "bitcoin-information/events.html",
    ],
    "bitcoin-information/charity.html": [
        "bitcoin-information/careers.html",
        "bitcoin-information/tax-accounting.html",
        "bitcoin-information/merchant-adoption.html",
        "bitcoin-information/technical-resources.html",
        "bitcoin-information/events.html",
        "bitcoin-information/legal.html",
    ],
    "bitcoin-information/merchant-adoption.html": [
        "lightning-information.html",
        "bitcoin-information/buying-earning.html",
        "bitcoin-information/recommended-wallets.html",
        "bitcoin-information/tax-accounting.html",
        "bitcoin-information/privacy.html",
        "bitcoin-information/full-node.html",
    ],
    "bitcoin-information/tax-accounting.html": [
        "bitcoin-information/legal.html",
        "bitcoin-information/buying-earning.html",
        "bitcoin-information/trading.html",
        "bitcoin-information/merchant-adoption.html",
        "bitcoin-information/charity.html",
        "bitcoin-information/investment-theses.html",
    ],
    "bitcoin-information/legal.html": [
        "bitcoin-information/tax-accounting.html",
        "bitcoin-information/privacy.html",
        "bitcoin-information/governance.html",
        "bitcoin-information/news.html",
        "bitcoin-information/buying-earning.html",
        "lightning-information.html",
    ],
    "bitcoin-information/governance.html": [
        "bitcoin-information/history.html",
        "bitcoin-information/forks.html",
        "bitcoin-information/technical-resources.html",
        "bitcoin-information/full-node.html",
        "bitcoin-information/discussion-forums.html",
        "bitcoin-information/economics.html",
    ],
    "bitcoin-information/forks.html": [
        "bitcoin-information/governance.html",
        "bitcoin-information/history.html",
        "bitcoin-information/full-node.html",
        "bitcoin-information/technical-resources.html",
        "bitcoin-information/security.html",
        "bitcoin-information/other-layers.html",
    ],
    "bitcoin-information/other-layers.html": [
        "lightning-information.html",
        "bitcoin-information/technical-resources.html",
        "bitcoin-information/developer-tools.html",
        "bitcoin-information/privacy.html",
        "bitcoin-information/data-anchor.html",
        "bitcoin-information/forks.html",
    ],
    "bitcoin-information/art-music.html": [
        "bitcoin-information/visualizations.html",
        "bitcoin-information/history.html",
        "bitcoin-information/documentaries.html",
        "bitcoin-information/events.html",
        "bitcoin-information/data-anchor.html",
        "bitcoin-information/merchant-adoption.html",
    ],
    "bitcoin-information/data-anchor.html": [
        "bitcoin-information/technical-resources.html",
        "bitcoin-information/developer-tools.html",
        "bitcoin-information/block-explorers.html",
        "bitcoin-information/other-layers.html",
        "bitcoin-information/history.html",
        "bitcoin-information/art-music.html",
    ],
    "bitcoin-information/other-resources.html": [
        "bitcoin-information.html",
        "bitcoin-information/getting-started.html",
        "bitcoin-information/books.html",
        "bitcoin-information/technical-resources.html",
        "bitcoin-information/online-offline-classes.html",
        "lightning-information.html",
    ],
}

# People-Also-Ask FAQ blocks + FAQPage JSON-LD for the top 16 high-volume resource pages
PAGE_FAQS: dict[str, list[tuple[str, str]]] = {
    "bitcoin-information.html": [
        (
            "Where should a complete beginner start learning about Bitcoin?",
            "Start with the Illustrated Bitcoin Explained guide for a visual overview, then work through Getting Started with Bitcoin to read Satoshi Nakamoto's whitepaper and learn how private keys work before buying or storing any funds.",
        ),
        (
            "How are resources selected for Jameson Lopp's Bitcoin directory?",
            "Every link is vetted under open-source curation rules documented in AGENTS.md: resources must be Bitcoin-focused, genuinely educational, free of affiliate or referral business models, and backed by a multi-year security track record for any wallet or exchange.",
        ),
        (
            "Can anyone suggest a new Bitcoin link or fix a broken resource?",
            "Yes. All 40 Bitcoin topic pages and the Lightning Network directory are open source on GitHub at jlopp/lopp.net under a CC0 public-domain dedication, and pull requests from developers, educators, and AI agents are welcome.",
        ),
    ],
    "lightning-information.html": [
        (
            "How does the Bitcoin Lightning Network achieve instant, low-fee payments?",
            "Lightning participants lock Bitcoin into multi-signature payment channels on-chain and exchange signed balance updates off-chain in milliseconds, settling back to the Bitcoin blockchain only when channels open, splice, or close.",
        ),
        (
            "What is the difference between custodial and non-custodial Lightning wallets?",
            "Custodial wallets hold keys and channels on your behalf—creating counterparty loss risk—whereas non-custodial Lightning wallets (such as Phoenix, Zeus, Breez, or a wallet paired to your own LND/CLN node) keep you in control of your spending keys.",
        ),
        (
            "Do I need a Bitcoin full node to run a routing Lightning node?",
            "Yes. Implementations like LND, Core Lightning (CLN), and Eclair watch the Bitcoin blockchain via a trusted full node so they can detect channel opens, force-closes, and justice transactions without relying on third parties.",
        ),
    ],
    "bitcoin-information/getting-started.html": [
        (
            "Do I have to buy a whole bitcoin to get started?",
            "No. Each bitcoin is divisible into 100,000,000 smaller units called satoshis (sats), so you can buy, receive, or test self-custody with just a few dollars' worth of BTC.",
        ),
        (
            "What happens if I lose my Bitcoin recovery seed phrase or send BTC to a scammer?",
            "Bitcoin transactions are irreversible and no company or administrator can reset your private keys. Writing down your 12- or 24-word recovery seed offline and verifying wallet backups before depositing significant funds is essential.",
        ),
        (
            "Who controls the Bitcoin network?",
            "No CEO, government, or foundation controls Bitcoin. Consensus rules are enforced independently by tens of thousands of user-operated full nodes running open-source software worldwide.",
        ),
    ],
    "bitcoin-information/recommended-wallets.html": [
        (
            "What is the safest type of Bitcoin wallet for long-term savings?",
            "A dedicated Bitcoin hardware wallet (signing device) paired with a non-custodial desktop or mobile coordinator—or a multi-signature quorum across multiple hardware vendors—keeps private keys isolated from internet-connected malware.",
        ),
        (
            "Why shouldn't I leave my Bitcoin on an exchange?",
            "When Bitcoin sits on an exchange, you hold an unsecured IOU rather than cryptographic keys; exchange hacks, insolvencies, or withdrawal freezes have repeatedly cost custodial users their funds.",
        ),
        (
            "Why use a stamped stainless-steel or titanium backup instead of paper?",
            "Paper seed backups are vulnerable to house fires, flooding, ink fading, and pests, whereas stress-tested stainless-steel or titanium seed plates survive extreme temperatures above 1,000°C and water immersion.",
        ),
    ],
    "bitcoin-information/full-node.html": [
        (
            "Does running a Bitcoin full node earn mining rewards?",
            "No. Proof-of-work miners expend electricity on ASIC hardware to propose new blocks, whereas running a full node costs minimal bandwidth and power and rewards you with direct trustless verification and stronger wallet privacy.",
        ),
        (
            "What hardware do I need to run a Bitcoin Core full node?",
            "A modern mini-PC, Raspberry Pi 5, or spare desktop with at least 8 GB of RAM, a 2 TB NVMe SSD (or pruned storage starting around 10 GB), and an unmetered internet connection can sync and maintain a full node.",
        ),
        (
            "How do I connect my hardware wallet to my own full node?",
            "Wallets such as Sparrow Wallet, Specter, and Electrum connect directly to Bitcoin Core over RPC or via a personal Electrum server (Electrs or Fulcrum) so address lookups never touch public servers.",
        ),
    ],
    "bitcoin-information/security.html": [
        (
            "When does a multi-signature (multisig) Bitcoin setup make sense?",
            "Once your Bitcoin holdings represent life-changing savings, a 2-of-3 or 3-of-5 multisig quorum across geographically separated keys eliminates every single point of failure—protecting against both theft of one key and loss of one backup.",
        ),
        (
            "Why should I verify PGP signatures before installing wallet software?",
            "Verifying the developer's cryptographic PGP signature and SHA-256 checksum confirms the installer has not been tampered with via DNS hijacking, phishing clones, or compromised download mirrors.",
        ),
        (
            "Should I memorize my seed phrase (brainwallet) instead of writing it down?",
            "Never rely solely on human memory: traumatic head injuries, stress, or inheritance needs routinely turn brainwallets into permanent loss, and human-chosen passphrases often have dangerously low entropy.",
        ),
    ],
    "bitcoin-information/buying-earning.html": [
        (
            "What is the safest way to buy Bitcoin regularly?",
            "Dollar-cost averaging (DCA)—buying a fixed amount on a recurring schedule and automatically withdrawing UTXOs in reasonable chunk sizes to your own hardware wallet—reduces timing stress and exchange custody risk.",
        ),
        (
            "How can I acquire Bitcoin without invasive KYC identity databases?",
            "You can earn BTC directly for goods, freelance work, or open-source grants, buy in person at local Bitcoin meetups, or trade peer-to-peer on non-custodial platforms such as Bisq, RoboSats, Hodl Hodl, or Peach.",
        ),
        (
            "Why consolidate small DCA withdrawals carefully?",
            "Withdrawing tiny amounts daily creates dozens of small UTXOs that become expensive to spend during high-fee markets; batching withdrawals into larger UTXOs (for example 0.005–0.01+ BTC) keeps future transaction fees low.",
        ),
    ],
    "bitcoin-information/privacy.html": [
        (
            "Is Bitcoin anonymous by default?",
            "No. Every Bitcoin transaction is broadcast publicly and stored permanently on-chain; reusing addresses or combining KYC and non-KYC UTXOs allows chain-analysis firms to trace balances and spending.",
        ),
        (
            "What are the highest-impact steps to improve my Bitcoin privacy?",
            "Generate a fresh receive address for every payment, label and segregate UTXOs with wallet coin control, connect your wallet exclusively to your own Tor-enabled full node, and avoid posting addresses publicly.",
        ),
    ],
    "bitcoin-information/books.html": [
        (
            "Which Bitcoin book should I read first if I'm non-technical?",
            "Accessible starting points include Inventing Bitcoin by Yan Pritzker, The Bullish Case for Bitcoin by Vijay Boyapati, Layered Money by Nik Bhatia, and Broken Money by Lyn Alden.",
        ),
        (
            "Which books are best for software engineers learning the Bitcoin protocol?",
            "Mastering Bitcoin (3rd Edition), Programming Bitcoin by Jimmy Song, Grokking Bitcoin by Kalle Rosenbaum, and Learning Bitcoin from the Command Line provide hands-on protocol and cryptographic depth.",
        ),
    ],
    "bitcoin-information/mining.html": [
        (
            "Are cloud mining contracts a safe way to mine Bitcoin?",
            "Almost never. Cloud mining has historically been plagued by Ponzi schemes and unfavorable fee structures where operators keep upside and pass hardware depreciation onto retail buyers.",
        ),
        (
            "Can individuals still mine Bitcoin at home?",
            "Yes—particularly when repurposing ASIC waste heat to warm homes, garages, or water heaters, or running open-source solo/pleb miners with decentralized Stratum V2 pool protocols.",
        ),
    ],
    "bitcoin-information/technical-resources.html": [
        (
            "What are BIPs (Bitcoin Improvement Proposals)?",
            "BIPs are standardized design documents proposing new Bitcoin protocol features, wallet standards (such as BIP32/39/84/86), or peer-to-peer layer specifications for community technical review.",
        ),
        (
            "How can software engineers start contributing to Bitcoin Core?",
            "Join the weekly Bitcoin Core PR Review Club, build Bitcoin Core from source, study developer notes in the repository, and review open pull requests—code review is the highest-leverage contribution bottleneck.",
        ),
    ],
    "bitcoin-information/developer-tools.html": [
        (
            "Should I test Bitcoin applications on Testnet, Signet, or Regtest?",
            "Use Regtest for fast deterministic local unit tests, Signet for predictable multi-party staging without block storms, and Testnet4 for public peer-to-peer integration testing.",
        ),
        (
            "What is a PSBT (Partially Signed Bitcoin Transaction)?",
            "Defined in BIP174 and BIP370, PSBT is an interoperable binary/base64 format that lets wallets, air-gapped hardware signers, and multisig coordinators construct and sign transactions safely across devices.",
        ),
    ],
    "bitcoin-information/block-explorers.html": [
        (
            "Does looking up my Bitcoin address on a public block explorer hurt my privacy?",
            "Yes. Public web explorers can correlate your IP address, browser fingerprint, and every address you query in the same session; use Tor Browser or run an open-source explorer like Mempool or BTC RPC Explorer on your own node.",
        ),
        (
            "How many confirmations make a Bitcoin transaction final?",
            "One confirmation shows inclusion in a mined block (~10 minutes), three confirmations suffice for everyday amounts, and six confirmations (~1 hour) are the classic benchmark for high-value settlements.",
        ),
    ],
    "bitcoin-information/fee-estimates.html": [
        (
            "Why are Bitcoin fees priced in sat/vB instead of a percentage of the amount sent?",
            "Blocks have a 4-million weight-unit (1 million vbyte) cap, so miners sell scarce block space by data size; a $100 payment with ten inputs takes far more block space than a $10 million payment with one input.",
        ),
        (
            "What can I do if my Bitcoin transaction is stuck unconfirmed with a low fee?",
            "If the transaction signals BIP125 Replace-By-Fee (RBF)—now default in Bitcoin Core and modern wallets—your sender wallet can bump the fee rate, or the receiver can accelerate confirmation using Child-Pays-For-Parent (CPFP).",
        ),
    ],
    "bitcoin-information/other-layers.html": [
        (
            "Why doesn't Bitcoin scale all payments directly on the base layer?",
            "Keeping base-layer block size and validation costs bounded ensures ordinary users can run full nodes on consumer hardware—preserving Bitcoin's censorship resistance while higher-throughput layers handle everyday volume.",
        ),
        (
            "How do sidechains, statechains, and Chaumian ecash differ in trust assumptions?",
            "Lightning avoids custodians via punishment/eltoo channels; federated sidechains (Liquid) and Chaumian ecash mints (Cashu, Fedimint) trade custodial federation trust for strong privacy and UX; BitVM and validity rollups aim to minimize trust via on-chain verification.",
        ),
    ],
    "bitcoin-information/history.html": [
        (
            "When was Bitcoin launched by Satoshi Nakamoto?",
            "Satoshi Nakamoto published the Bitcoin whitepaper on October 31, 2008 on the Cryptography Mailing List and mined the Genesis Block (Block 0) on January 3, 2009.",
        ),
        (
            "What was the Bitcoin Blocksize / Scaling War (2015–2017)?",
            "It was a pivotal governance conflict in which Bitcoin users and node operators rejected corporate-backed hard-fork blocksize increases (XT, Classic, SegWit2x) in favor of backwards-compatible SegWit and layered scaling.",
        ),
    ],
}

# Rules to classify each of the 348 transcripts into topically matching resource guides
TRANSCRIPT_TOPIC_RULES: list[tuple[re.Pattern, str]] = [
    (re.compile(r"\blightning\b|\blnd\b|\bc-lightning\b|\bchannel[s]?\b|\blsp\b|\bbolt[s]?\b", re.I), "lightning-information.html"),
    (re.compile(r"\bquantum\b|\bpost-quantum\b|\bcovenant[s]?\b|\bminiscript\b|\btaproot\b|\bschnorr\b|\bbip[-\s]?\d+", re.I), "bitcoin-information/technical-resources.html"),
    (re.compile(r"\bprivacy\b|\bswat(?:ted|ting)?\b|\bcoinjoin\b|\banonym\w*\b|\bkyc\b|\bsurveillance\b|\btor\b|\blopp-?sec\b", re.I), "bitcoin-information/privacy.html"),
    (re.compile(r"\bmultisig\b|\bcold storage\b|\bwrench\b|\bphysical security\b|\bseedless\b|\bthreat\b|\bhack(?:ed|s)?\b|\bscam\b|\bopsec\b|\bself[- ]custody\b|\bcustod\w+\b|\bprotect\w*\b|\bsecur\w+\b", re.I), "bitcoin-information/security.html"),
    (re.compile(r"\bwallet[s]?\b|\bhardware wallet\b|\btrezor\b|\bledger\b|\bseed phrase\b|\bmetal\b|\bbackup[s]?\b|\brecover\w*\b", re.I), "bitcoin-information/recommended-wallets.html"),
    (re.compile(r"\bfull node[s]?\b|\bstatoshi\b|\bbitcoin core\b|\bibd\b|\bspv\b|\bsync\b|\bnode[s]?\b", re.I), "bitcoin-information/full-node.html"),
    (re.compile(r"\bmin(?:er|ers|ing)\b|\bhashrate\b|\bproof of work\b|\basic[s]?\b|\b51%\b|\benergy\b", re.I), "bitcoin-information/mining.html"),
    (re.compile(r"\bscaling\b|\bsegwit2x\b|\bblock size\b|\bsatoshi\b|\bcypherpunk[s]?\b|\bhistory\b|\bdecade\b", re.I), "bitcoin-information/history.html"),
    (re.compile(r"\bfork[s]?\b|\bbcash\b|\bbch\b|\bbsv\b", re.I), "bitcoin-information/forks.html"),
    (re.compile(r"\bgovernance\b|\bossification\b|\bconsensus\b", re.I), "bitcoin-information/governance.html"),
    (re.compile(r"\bsidechain[s]?\b|\bspiderchain\b|\bdrivechain[s]?\b|\bbitvm\b|\blayer[- ]?2\b|\brollup[s]?\b", re.I), "bitcoin-information/other-layers.html"),
    (re.compile(r"\bfee[s]?\b|\bmempool\b|\butxo[s]?\b", re.I), "bitcoin-information/fee-estimates.html"),
    (re.compile(r"\binflation\b|\baustrian\b|\bsound money\b|\bmonetary\b|\bmacro\b|\beconomic[s]?\b", re.I), "bitcoin-information/economics.html"),
    (re.compile(r"\btreasur(?:y|ies)\b|\betf[s]?\b|\binstitutional\b|\binvest\w*\b|\bretirement\b|\bira\b", re.I), "bitcoin-information/investment-theses.html"),
    (re.compile(r"\blegal\b|\bregulat\w+\b|\bsec\b|\bcongress\w*\b|\btax\w*\b|\blaw\b", re.I), "bitcoin-information/legal.html"),
    (re.compile(r"\bdeveloper[s]?\b|\bengineering\b|\belectrum\b|\bscript\b|\bxpub\b", re.I), "bitcoin-information/developer-tools.html"),
]


def select_related_guides_for_transcript(headline: str, venue: str, opening_text: str) -> list[str]:
    """Deterministically pick 4 topically relevant Bitcoin/Lightning resource guides for a transcript."""
    haystack_title = f"{headline} {venue}"
    haystack_body = opening_text[:2500]
    scored: list[tuple[int, int, str]] = []

    for idx, (pattern, guide_rel) in enumerate(TRANSCRIPT_TOPIC_RULES):
        title_hits = len(pattern.findall(haystack_title))
        body_hits = len(pattern.findall(haystack_body))
        score = title_hits * 5 + min(body_hits, 4)
        if score > 0:
            scored.append((-score, idx, guide_rel))

    scored.sort()
    chosen: list[str] = []
    for _, _, rel in scored:
        if rel not in chosen:
            chosen.append(rel)
        if len(chosen) == 4:
            break

    # High-value evergreen fallbacks so every transcript links to 4 resource guides
    for fallback in [
        "bitcoin-information/getting-started.html",
        "bitcoin-information/security.html",
        "bitcoin-information/recommended-wallets.html",
        "bitcoin-information/full-node.html",
    ]:
        if len(chosen) >= 4:
            break
        if fallback not in chosen:
            chosen.append(fallback)

    return chosen[:4]
