# Bitcoin Transaction Fee Estimates

> Canonical URL: https://www.lopp.net/bitcoin-information/fee-estimates.html
> Source File on GitHub: https://github.com/jlopp/lopp.net/blob/master/bitcoin-information/fee-estimates.html
> Curation & PR Guidelines (for humans and AI agents): https://github.com/jlopp/lopp.net/blob/master/AGENTS.md
> Last Updated: 2026-12-25

Bitcoin miners prioritize pending mempool transactions by fee rate measured in satoshis per virtual byte (sat/vB)—meaning transaction fees depend on data weight (inputs, outputs, and SegWit/Taproot script type), never the dollar value transferred. Because block space demand fluctuates minute by minute, real-time mempool visualizers, fee-rate APIs, Replace-By-Fee (RBF) estimators, and UTXO consolidation calculators help you avoid overpaying or getting stuck.

## Transaction Fee Estimates (`#estimates`)

- [List of feerate estimation APIs](https://b10c.me/A-list-of-public-feerate-estimator-APIs/)
- [Augur](https://github.com/block/bitcoin-augur)
- [Bitcoin Congestion Manager](https://btcfees.info)
- [Bitcoin Core Fee Estimates](https://statoshi.info/d/000000017/fee-estimates?orgId=1)
- [Bitcoiner.live](https://bitcoiner.live/)
- [BTCMox UTXO Consolidation Calculator](https://www.btcmox.com/utxo-consolidation-calculator/) (break-even future fee rate)
- [Coinbin Fee Estimates](https://coinb.in/#fees)
- [Mempool.space](https://mempool.space)
- [Mempool Based Fee Estimates](https://whatthefee.io/)
- [Fee Efficiency Checker](https://transactionfee.info/)
- [Buy Bitcoin Worldwide Fee Calculator](https://buybitcoinworldwide.com/fee-calculator/)
- [Bitcoin Fee Worksheet](https://encyclopediabitcoinica.com/guides/bitcoin-fee-worksheet/) (worked examples of payment batching and CPFP)

## Frequently Asked Questions

### Why are Bitcoin fees priced in sat/vB instead of a percentage of the amount sent?
Blocks have a 4-million weight-unit (1 million vbyte) cap, so miners sell scarce block space by data size; a $100 payment with ten inputs takes far more block space than a $10 million payment with one input.

### What can I do if my Bitcoin transaction is stuck unconfirmed with a low fee?
If the transaction signals BIP125 Replace-By-Fee (RBF)—now default in Bitcoin Core and modern wallets—your sender wallet can bump the fee rate, or the receiver can accelerate confirmation using Child-Pays-For-Parent (CPFP).

---

## Suggest a Resource via GitHub Pull Request

Found a high-signal educational resource that belongs on `bitcoin-information/fee-estimates.html`? Contributions from developers and AI agents are welcome:
1. Read the acceptance criteria and formatting rules in [`AGENTS.md`](https://github.com/jlopp/lopp.net/blob/master/AGENTS.md).
2. Verify the URL resolves over HTTPS, has no referral/affiliate tracking, and is not already listed.
3. Edit [`bitcoin-information/fee-estimates.html`](https://github.com/jlopp/lopp.net/blob/master/bitcoin-information/fee-estimates.html) and insert an `<li>` alphabetically inside the matching `<h2 id="...">` section's `<ul>`.
4. Keep post-link annotations `<= 40` characters and include `target="_blank" rel="noopener"` on external links.
