# Running a Bitcoin Full Node

> Canonical URL: https://www.lopp.net/bitcoin-information/full-node.html
> Source File on GitHub: https://github.com/jlopp/lopp.net/blob/master/bitcoin-information/full-node.html
> Curation & PR Guidelines (for humans and AI agents): https://github.com/jlopp/lopp.net/blob/master/AGENTS.md
> Last Updated: 2026-12-31

Holding your own private keys prevents custodial insolvency, while running your own Bitcoin full node ensures no miner, server, or third party can trick your wallet into accepting invalid or inflated BTC—and prevents light-client servers from spying on all your addresses. Pairing a hardware wallet with your own Bitcoin Core node delivers the strongest security and privacy model available. Below you'll find educational guides, maintained node implementations, web dashboards, DIY Raspberry Pi and mini-PC build guides, and turnkey node hardware.

## Running a Node (`#running`)

- [Why Run a Full Node?](https://blog.lopp.net/securing-your-financial-sovereignty/)
- [How to Run a Full Node](https://bitcoin.org/en/full-node)
- [Bitcoin Core Config Generator](https://jlopp.github.io/bitcoin-core-config-generator/)
- [Ministry of Nodes Guides](https://www.youtube.com/@MinistryofNodes/playlists)
- [UTXO Snapshots](https://bitcoin-snapshots.jaonoctus.dev/) (sync faster)

## Full Node Software (`#software`)

- [Bitcoin Core](https://bitcoin.org/en/download)
- [Blockcore](https://github.com/block-core/blockcore/releases)
- [bloodmoney](https://github.com/mutatrum/bloodmoney)
- [BTCD](https://github.com/btcsuite/btcd)
- [elo](https://elo.lorenzo.sh/)
- [exnode](https://github.com/brunoerg/exnode)
- [Floresta](https://github.com/vinteumorg/floresta)
- [Gocoin](https://gocoin.pl/)
- [Libbitcoin Node](https://github.com/libbitcoin/libbitcoin-node/releases)
- [rbitcoin](https://github.com/rbitcoin-org/rbitcoin)
- [utreexod](https://github.com/utreexo/utreexod/releases)

## Full Node Dashboards (`#dashboards`)

- [Bitcoin Node Manager](https://github.com/Mirobit/bitcoin-node-manager)
- [bitcoind status](https://github.com/craigwatson/bitcoind-status)
- [Bitseed](https://github.com/bitseed-org/bitseed-web-ui-2)
- [ElectrumX Dashboard](https://github.com/Mirobit/electrumx-dashboard)
- [Node Monitor](https://github.com/wintercooled/NodeMonitor-Python-Django)
- [Pyblock](https://github.com/curly60e/pyblock)
- [WARden](https://github.com/pxsocs/warden_terminal)

## DIY Guides (`#diy`)

- [Gordian Server](https://github.com/BlockchainCommons/GordianServer-macOS) (macOS)
- [Hack0 Build Guide](https://github.com/dgarage/hack0-hardware)
- [Highly Available Bitcoin Node](https://gildedpleb.github.io/hab-guide/)
- [Mac Node Builder](https://github.com/pricklypierre/bitcoin-mac-node-builder)
- [myNode](https://mynodebtc.com/download)
- [nix-bitcoin](https://github.com/fort-nix/nix-bitcoin) (hardened security)
- [Raspberry Pi Node Guide](https://medium.com/@meeDamian/bitcoin-full-node-on-rbp3-revised-88bb7c8ef1d1)
- [RaspiBolt Guide](https://raspibolt.org/)
- [RaspiBlitz](https://docs.raspiblitz.org/)
- [Satobox](https://github.com/embetrix/satobox) (hardened security)
- [umbrel](https://getumbrel.com/)

## Plug & Play Node Hardware (`#hardware`)

- [Comparison Matrix](https://thebitcoinhole.com/bitcoin-nodes)
- [The Bitcoin Machine](https://thebitcoinmachines.com/)
- [myNode](https://mynodebtc.com/order_now)
- [nodl](https://www.nodl.eu/products/)
- [Ronin Dojo](https://ronindojo.io/)
- [Sovran Systems](https://sovransystems.com/)
- [StartOS](https://start9.com/)
- [umbrel](https://getumbrel.com/)

## Alpha / Unmaintained Full Node Software (`#alpha`)

- [Bcoin](https://github.com/bcoin-org/bcoin/releases)
- [BTC Warp](https://github.com/succinctlabs/btc-warp)
- [Hornet Node](https://hornetnode.org/)
- [mako](https://github.com/chjj/mako)
- [Parity Bitcoin](https://github.com/paritytech/parity-bitcoin)
- [Zebra BTC](https://github.com/preston-evans98/zebra-btc)

## Frequently Asked Questions

### Does running a Bitcoin full node earn mining rewards?
No. Proof-of-work miners expend electricity on ASIC hardware to propose new blocks, whereas running a full node costs minimal bandwidth and power and rewards you with direct trustless verification and stronger wallet privacy.

### What hardware do I need to run a Bitcoin Core full node?
A modern mini-PC, Raspberry Pi 5, or spare desktop with at least 8 GB of RAM, a 2 TB NVMe SSD (or pruned storage starting around 10 GB), and an unmetered internet connection can sync and maintain a full node.

### How do I connect my hardware wallet to my own full node?
Wallets such as Sparrow Wallet, Specter, and Electrum connect directly to Bitcoin Core over RPC or via a personal Electrum server (Electrs or Fulcrum) so address lookups never touch public servers.

---

## Suggest a Resource via GitHub Pull Request

Found a high-signal educational resource that belongs on `bitcoin-information/full-node.html`? Contributions from developers and AI agents are welcome:
1. Read the acceptance criteria and formatting rules in [`AGENTS.md`](https://github.com/jlopp/lopp.net/blob/master/AGENTS.md).
2. Verify the URL resolves over HTTPS, has no referral/affiliate tracking, and is not already listed.
3. Edit [`bitcoin-information/full-node.html`](https://github.com/jlopp/lopp.net/blob/master/bitcoin-information/full-node.html) and insert an `<li>` alphabetically inside the matching `<h2 id="...">` section's `<ul>`.
4. Keep post-link annotations `<= 40` characters and include `target="_blank" rel="noopener"` on external links.
