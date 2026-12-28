# Bitcoin Block Explorers

> Canonical URL: https://www.lopp.net/bitcoin-information/block-explorers.html
> Source File on GitHub: https://github.com/jlopp/lopp.net/blob/master/bitcoin-information/block-explorers.html
> Curation & PR Guidelines (for humans and AI agents): https://github.com/jlopp/lopp.net/blob/master/AGENTS.md
> Last Updated: 2026-12-23

Bitcoin block explorers index blocks, mempool queues, addresses, and UTXO histories so anyone can verify transaction confirmations, fee rates, and script details. Keep in mind that querying your wallet addresses on a public web explorer leaks your IP address and links those addresses together—for private lookups, self-host one of the open-source explorers below against your own full node. Also included are chain-analysis research portals and raw transaction broadcast tools.

## Block Explorers (`#explorers`)

- [Bitaps](https://bitaps.com/)
- [BlockCypher](https://live.blockcypher.com/btc/)
- [BlockSight.Live](https://blocksight.live/) (31 languages)
- [Blockstream.info](https://blockstream.info/)
- [Explorer.Apirone.com](https://explorer.apirone.com/)
- [Mempool.space](https://mempool.space/blocks)
- [RowBTC.com](https://rowbtc.com/)
- [Spiral](https://openoms.github.io/blyss-block-explorer-client/) (strong privacy)
- [SoChain](https://sochain.com/)
- [Yogh.io](https://yogh.io/) - raw data block explorer

## Open Source Block Explorers (`#oss_explorers`)

- [Abe](https://github.com/bitcoin-abe/bitcoin-abe)
- [BTC RPC Explorer](https://github.com/janoside/btc-rpc-explorer)
- [Esplora](https://github.com/blockstream/esplora) (by Blockstream)
- [Insight](https://bitpay.com/insight/) (by BitPay)
- [Iquidus](https://github.com/iquidus/explorer)
- [Mempool](https://github.com/mempool/mempool)
- [Orange](https://github.com/orange-org/orange)
- [Simple Block Explorer](https://github.com/jonasschnelli/simple-block-explorer) (single PHP file)
- [Transaction Explorer](https://github.com/yogh-io/bitcoin-transaction-explorer) (Yogh.io)

## Blockchain Analysis (`#chainalysis`)

- [AnChain.ai](https://www.anchain.ai/)
- [Arkham](https://intel.arkm.com/)
- [Bithypha](https://bithypha.com/)
- [Blockpath](https://blockpath.com/)
- [Breadcrumbs](https://www.breadcrumbs.app/)
- [Chainalysis](https://www.chainalysis.com/)
- [Coinpath MoneyFlow](https://bitquery.io/products/moneyflow)
- [Crystal](https://crystalintelligence.com/)
- [Elliptic](https://www.elliptic.co/)
- [Orbit](https://github.com/s0md3v/Orbit)
- [TRM Labs](https://www.trmlabs.com/)

## Other Tools (`#search`)

- [BTCParser](https://btcparser.com/) (wallet monitors)

## Frequently Asked Questions

### Does looking up my Bitcoin address on a public block explorer hurt my privacy?
Yes. Public web explorers can correlate your IP address, browser fingerprint, and every address you query in the same session; use Tor Browser or run an open-source explorer like Mempool or BTC RPC Explorer on your own node.

### How many confirmations make a Bitcoin transaction final?
One confirmation shows inclusion in a mined block (~10 minutes), three confirmations suffice for everyday amounts, and six confirmations (~1 hour) are the classic benchmark for high-value settlements.

---

## Suggest a Resource via GitHub Pull Request

Found a high-signal educational resource that belongs on `bitcoin-information/block-explorers.html`? Contributions from developers and AI agents are welcome:
1. Read the acceptance criteria and formatting rules in [`AGENTS.md`](https://github.com/jlopp/lopp.net/blob/master/AGENTS.md).
2. Verify the URL resolves over HTTPS, has no referral/affiliate tracking, and is not already listed.
3. Edit [`bitcoin-information/block-explorers.html`](https://github.com/jlopp/lopp.net/blob/master/bitcoin-information/block-explorers.html) and insert an `<li>` alphabetically inside the matching `<h2 id="...">` section's `<ul>`.
4. Keep post-link annotations `<= 40` characters and include `target="_blank" rel="noopener"` on external links.
