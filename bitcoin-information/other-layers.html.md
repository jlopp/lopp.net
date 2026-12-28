# Bitcoin Layer Two Resources

> Canonical URL: https://www.lopp.net/bitcoin-information/other-layers.html
> Source File on GitHub: https://github.com/jlopp/lopp.net/blob/master/bitcoin-information/other-layers.html
> Curation & PR Guidelines (for humans and AI agents): https://github.com/jlopp/lopp.net/blob/master/AGENTS.md
> Last Updated: 2026-12-20

Bitcoin's base layer intentionally prioritizes decentralization, auditability, and conservative consensus rules over high transaction throughput or expressive smart contracts. To unlock instant payments, programmable covenants, privacy, and higher scale, engineers build layered protocols anchored to Bitcoin's security. This catalog maps every major Layer-2 family—including federated and drivechain sidechains, Statechains, BitVM, Discreet Log Contracts (DLCs), validity rollups, Chaumian ecash mints, and cross-chain bridges.

## Lightning Network (`#lightning`)

- [Lightning Network Resources](https://www.lopp.net/lightning-information.html)

## Sidechains (`#sidechains`)

- [Build on L2](https://www.buildonl2.com/)
- [Comprehensive Sidechain Resources](https://github.com/john-light/sidechains)
- [Liquid](https://liquid.net/)
- [Pegged Sidechains Whitepaper](https://www.lopp.net/pdf/sidechains.pdf)
- [PoS Sidechains](https://gist.github.com/mappum/da11e37f4e90891642a52621594d03f6)
- [Rootstock](https://www.rootstock.io)
- [Rootstock Stats](https://stats.rootstock.io/)
- [Sequentia](https://sequentia.io/)

## Sidechain Platforms (`#platforms`)

- [Elements](https://elementsproject.org/)

## Drivechains (`#drivechains`)

- [Drivechain Info](https://www.drivechain.info/)
- [Drivechain Explained](https://fiatjaf.com/drivechain.html)
- [Drivechain Software](https://github.com/LayerTwo-Labs/mainchain)
- [BIP 300: Hashrate Escrows](https://bitcoin.org/bip/300/) (drivechain spec)

## Statechains (`#statechains`)

- [Statechains Explained](https://medium.com/@RubenSomsen/statechains-non-custodial-off-chain-bitcoin-transfer-1ae4845a4a39)
- [Spark](https://www.spark.info/)

## Softchains (`#softchains`)

- [Softchain Proposal](https://gist.github.com/RubenSomsen/7ecf7f13dc2496aa7eed8815a02f13d1)

## Spacechains (`#spacechains`)

- [Spacechain Proposal](https://medium.com/@RubenSomsen/21-million-bitcoins-to-rule-all-sidechains-the-perpetual-one-way-peg-96cb2f8ac302)
- [The Perpetual One-Way Peg](https://www.youtube.com/watch?v=IpHNuohhSFk)
- [Spacechain launcher](https://github.com/supertestnet/spacechain-launcher)

## Spiderchains (`#spiderchains`)

- [Botanix Labs](https://botanixlabs.xyz/en/home)
- [Spiderchain Whitepaper](https://www.lopp.net/pdf/botanix-spiderchain-whitepaper.pdf)

## BitVM (`#bitvm`)

- [Awesome BitVM Resources](https://github.com/Rsync25/awesome-bitvm)
- [BitVM](https://bitvm.org/bitvm.pdf) (whitepaper)
- [BitVM Online](https://supertestnet.github.io/tapleaf-circuits/) (playground)

## Discreet Log Contracts (`#dlcs`)

- [Discreet Log Contracts](https://www.dci.mit.edu/projects/discreet-log-contracts)

## Rollups (`#rollups`)

- [Citrea](https://citrea.xyz/)
- [Validity rollups](https://bitcoinrollups.org/)

## Ecash (`#ecash`)

- [Awesome Cashu Resources](https://github.com/cashubtc/awesome-cashu)
- [Cashu](https://cashu.space/) (Chaumian Mint)
- [Cashu NUTs Specifications](https://cashubtc.github.io/nuts/)
- [FediMint](https://fedimint.org/) (Federated Chaumian Mint)

## Other Anchored Chains (`#anchored`)

- [Stacks](https://www.stacks.co/)

## Identity Protocols (`#identity`)

- [ION](https://identity.foundation/ion/)
- [NOSTR](https://nostr.how)
- [Spaces](https://spacesprotocol.org/)

## Other Protocols (`#protocols`)

- [Bitcoin Layers List](https://www.bitcoinlayers.org/)
- [Ark Dev Docs](https://docs.arklabs.xyz/integrate)
- [Covenants](https://medium.com/fcats-blockchain-incubator/vaulted-bitcoin-custody-d10824b27141)
- [Counterparty](https://counterparty.io) (smart contracts)
- [Cube](https://github.com/cube-vm/cube) (virtual machine)
- [LNP/BP](https://www.lnp-bp.org/) (standards association)
- [Revault](https://wizardsardine.com/revault/)
- [RGB FAQ](https://www.rgbfaq.com/)
- [RGB Info](https://rgb.info/)
- [RGB Tech](https://rgb.tech/)
- [Scalable Semi-Trustless Asset Transfer](https://petertodd.org/2017/scalable-single-use-seal-asset-transfer) (single-use seals & proof-of-publication)
- [Sapio](https://github.com/sapio-lang/sapio) (smart contracts)
- [Tachi](https://tachibtc.com)
- [Taproot Assets Protocol](https://docs.lightning.engineering/the-lightning-network/taproot-assets/taproot-assets-protocol) (Lightning Labs)
- [TradeLayer](https://tradelayer.org) (derivatives trading)

## Cross-Chain Bridges (`#bridges`)

- [Interlay](https://www.interlay.io/)
- [Threshold](https://threshold.network/)
- [Wrapped Bitcoin](https://wbtc.network/)

## Frequently Asked Questions

### Why doesn't Bitcoin scale all payments directly on the base layer?
Keeping base-layer block size and validation costs bounded ensures ordinary users can run full nodes on consumer hardware—preserving Bitcoin's censorship resistance while higher-throughput layers handle everyday volume.

### How do sidechains, statechains, and Chaumian ecash differ in trust assumptions?
Lightning avoids custodians via punishment/eltoo channels; federated sidechains (Liquid) and Chaumian ecash mints (Cashu, Fedimint) trade custodial federation trust for strong privacy and UX; BitVM and validity rollups aim to minimize trust via on-chain verification.

---

## Suggest a Resource via GitHub Pull Request

Found a high-signal educational resource that belongs on `bitcoin-information/other-layers.html`? Contributions from developers and AI agents are welcome:
1. Read the acceptance criteria and formatting rules in [`AGENTS.md`](https://github.com/jlopp/lopp.net/blob/master/AGENTS.md).
2. Verify the URL resolves over HTTPS, has no referral/affiliate tracking, and is not already listed.
3. Edit [`bitcoin-information/other-layers.html`](https://github.com/jlopp/lopp.net/blob/master/bitcoin-information/other-layers.html) and insert an `<li>` alphabetically inside the matching `<h2 id="...">` section's `<ul>`.
4. Keep post-link annotations `<= 40` characters and include `target="_blank" rel="noopener"` on external links.
