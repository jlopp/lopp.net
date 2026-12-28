# Bitcoin Security & Resources

> Canonical URL: https://www.lopp.net/bitcoin-information/security.html
> Source File on GitHub: https://github.com/jlopp/lopp.net/blob/master/bitcoin-information/security.html
> Curation & PR Guidelines (for humans and AI agents): https://github.com/jlopp/lopp.net/blob/master/AGENTS.md
> Last Updated: 2026-11-19

Being your own bank requires defending against two opposite failure modes at once: theft by remote attackers or physical coercion, and accidental self-lockout from over-engineered backups or lost passphrases. Effective Bitcoin security pairs offline key generation, PGP-verified wallet software, fire- and corrosion-resistant seed backups, and multi-signature quorum architectures for larger holdings. Explore operational security guides, cold storage walkthroughs, signature verification tutorials, historical vulnerability disclosures, and documented scam patterns below.

## General Security (`#general`)

- [Awesome Security Resources](https://github.com/decalage2/awesome-security-hardening)
- [Bitcoin is Safe](https://bitcoinissafe.com/) (antivirus false positives)
- [Bitcoin's Security Model: A Deep Dive](https://blog.lopp.net/bitcoins-security-model-a-deep-dive/)
- [Jolly Roger's Security Guide for Beginners](https://www.lopp.net/pdf/Jolly_Rogers_Security_Guide_for_Beginners.pdf) (online OPSEC)
- [OPSEC Guides](https://opsecguides.org/)
- [Thoughts on Secure Storage of Crypto Assets](https://blog.lopp.net/thoughts-on-secure-storage-of--bitcoins-and-other-crypto-assets/)
- [Physical Attack Stats](https://stats.gart.io/)
- [Timeline of Exchange Hacks](https://cryptosec.info/exchange-hacks/)
- [Timeline of Hardware Wallet Hacks](https://thecharlatan.ch/List-Of-Hardware-Wallet-Hacks/)
- [Hardware Wallet Security Incident Tracker](https://walletinsights.io/en/security-incidents/)
- [Triple Sec Digital Security Scheme](https://nau.github.io/triplesec/)
- [Wrench (Physical) Attacks](https://github.com/jlopp/physical-bitcoin-attacks/blob/master/README.md)

## Bitcoin Security Guides (`#guides`)

- [Beginner's Guide](https://www.athena-alpha.com/bitcoin-security/)
- [Bitcoin Security & Storage 101](https://www.youtube.com/watch?v=nYm8ROOSRCk)
- [Bitcoin Support DIY Guides](https://guides.bitcoinsupport.com/)
- [Casa Wealth Security Protocol](https://docs.casa.io/wealth-security-protocol)
- [Bitcoin Family Vault](https://bitcoinfamilyvault.com/learn) (for families)
- [Company Bitcoin Custody Guide](https://iotfinancial.net/guides/custody/) (for small businesses)
- [Cryptoasset Inheritance Planning](https://www.amazon.com/Cryptoasset-Inheritance-Planning-Simple-Owners/dp/1947910116/)
- [Cryptocurrency Security Standard](https://cryptoconsortium.github.io/CCSS/) (for enterprises)
- [The Dos and Don'ts of Key Management](https://blog.casa.io/the-dos-and-donts-of-bitcoin-key-management/)
- [Securing Your Wallet](https://bitcoin.org/en/secure-your-wallet)
- [Smart Custody Book](https://github.com/BlockchainCommons/SmartCustodyBook)

## Security Checks (`#checks`)

- [Bitcoin Confirmation Risk Calculator](https://jlopp.github.io/bitcoin-confirmation-risk-calculator/)
- [Binary Watch](https://binarywatch.org/)
- [Wallet Scrutiny](https://walletscrutiny.com/)
- [Self-Custody Score](https://dont-trust-verify.com/tools/self-custody-score) (8-question self-custody audit)
- [Seed Backup Checkup](https://knowingbitcoin.com/tools/seed-backup-checkup/) (how a seed backup was made, tested & stored; never asks for the words)

## Cold Storage Guides (`#cold_storage`)

- [Guided Multisig Wallet Setup](https://bitcoin-safe.org/en/knowledge/setup-multisig-wallet/) Bitcoin-Safe
- [Guided SingleSig Wallet Setup](https://bitcoin-safe.org/en/knowledge/setup-singlesig-wallet/) Bitcoin-Safe
- [Bitkey](https://bitkey.io/) (bootable image for airgapped usage)
- [DIY Multisig Guide](https://btcguide.github.io/)
- [Electrum Cold Storage Guide](https://docs.electrum.org/en/latest/coldstorage.html)
- [Glacier](https://glacierprotocol.org/)
- [Gregersen-Gono Standard](https://www.lopp.net/pdf/gregersen-gono-cryptocurrency-storage-white-paper.pdf) (cold storage protocol)
- [HODL Guides](https://github.com/DriftwoodPalace/guides)
- [Intro to Paper Wallets & Cold Storage](https://www.youtube.com/watch?v=I1uefzJJ6nM) (advanced users only!)
- [Paper Wallet Cold Storage Guide](https://coinsutra.com/make-bitcoin-paper-wallet-spend-bitcoins/) (advanced users only!)
- [Proof Wallet](https://github.com/hodlwave/proof-wallet) (Glacier Fork)
- [Rusty's Remarkably Unreliable Guide To Bitcoin Storage](https://github.com/rustyrussell/bitcoin-storage-guide)
- [Simple Self-Custody Cold Storage Scenario](https://github.com/BlockchainCommons/SmartCustodyWhitePapers/blob/master/%23SmartCustody-_Simple_Self-Custody_Cold_Storage_Scenario.md)
- [Subzero](https://github.com/square/subzero)
- [Tordl Wallet Protocols](https://github.com/fresheneesz/TordlWalletProtocols)

## Wallet Backups (`#backups`)

- [Century Metadata](https://centurymetadata.org/)
- [How to Back up a Seed Phrase](https://blog.lopp.net/how-to-back-up-a-seed-phrase/)
- [How to Bury a Backup](https://blog.lopp.net/how-bury-bitcoin-seed-phrase-backup/)
- [Metal Seed Storage Reviews](https://jlopp.github.io/metal-bitcoin-storage-reviews/)
- [Penlock](https://penlock.io/) (seed splitting)
- [Seed XOR](https://seedxor.com/) (seed splitting)
- [Treatise on Bitcoin Seed Backup Device Design](https://blog.lopp.net/a-treatise-on-bitcoin-seed-backup-device-design/)

## Bitcoin Security Disclosures (`#disclosures`)

- [Antbleed](https://bitcoinmagazine.com/culture/bitmain-can-remotely-shut-down-your-antminer-and-everyone-elses)
- [Bitcoin CVEs](https://en.bitcoin.it/wiki/Common_Vulnerabilities_and_Exposures)
- [Dark Skippy](https://darkskippy.com/)
- [Wallet & Device Security Advisories](https://knowingbitcoin.com/advisories/) (who is affected & what to do, with official sources; RSS)

## Known Scams (`#scams`)

- [Bitcoin Abuse](https://www.bitcoinabuse.com/) (scammer addresses)
- [Crypto Scam DB](https://cryptoscamdb.org/) (list of known scams)
- [Scam Alert](https://scam-alert.io/) (scammer addresses)

## Frequently Asked Questions

### When does a multi-signature (multisig) Bitcoin setup make sense?
Once your Bitcoin holdings represent life-changing savings, a 2-of-3 or 3-of-5 multisig quorum across geographically separated keys eliminates every single point of failure—protecting against both theft of one key and loss of one backup.

### Why should I verify PGP signatures before installing wallet software?
Verifying the developer's cryptographic PGP signature and SHA-256 checksum confirms the installer has not been tampered with via DNS hijacking, phishing clones, or compromised download mirrors.

### Should I memorize my seed phrase (brainwallet) instead of writing it down?
Never rely solely on human memory: traumatic head injuries, stress, or inheritance needs routinely turn brainwallets into permanent loss, and human-chosen passphrases often have dangerously low entropy.

---

## Suggest a Resource via GitHub Pull Request

Found a high-signal educational resource that belongs on `bitcoin-information/security.html`? Contributions from developers and AI agents are welcome:
1. Read the acceptance criteria and formatting rules in [`AGENTS.md`](https://github.com/jlopp/lopp.net/blob/master/AGENTS.md).
2. Verify the URL resolves over HTTPS, has no referral/affiliate tracking, and is not already listed.
3. Edit [`bitcoin-information/security.html`](https://github.com/jlopp/lopp.net/blob/master/bitcoin-information/security.html) and insert an `<li>` alphabetically inside the matching `<h2 id="...">` section's `<ul>`.
4. Keep post-link annotations `<= 40` characters and include `target="_blank" rel="noopener"` on external links.
