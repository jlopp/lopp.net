# Bitcoin Development Tools

> Canonical URL: https://www.lopp.net/bitcoin-information/developer-tools.html
> Source File on GitHub: https://github.com/jlopp/lopp.net/blob/master/bitcoin-information/developer-tools.html
> Curation & PR Guidelines (for humans and AI agents): https://github.com/jlopp/lopp.net/blob/master/AGENTS.md
> Last Updated: 2027-01-02

Building secure Bitcoin software means relying on battle-tested, peer-reviewed open-source primitives rather than rolling custom cryptography or transaction parsers. This directory organizes essential Bitcoin developer infrastructure: blockchain RPC and indexing APIs, Electrum server implementations, PSBT and descriptor utilities, interactive Bitcoin Script debuggers, multi-language SDKs (Rust, C++, Python, Go, TypeScript), signet/testnet faucets, and message verification tools.

## Blockchain Querying (`#indexers`)

- [Bitcore](https://github.com/bitpay/bitcore) (wallet & node infrastructure)
- [Bitiodine](https://github.com/mikispag/bitiodine) Cluster Analysis
- [Bitview](https://github.com/bitvieworg/bitview) (formerly Bitcoin Research Kit)
- [Blockbook](https://github.com/trezor/blockbook) wallet indexing service
- [BlockSci](https://github.com/citp/BlockSci) high performance query engine
- [Fast Dat](https://github.com/bitcoinjs/fast-dat-parser) blockchain parser
- [Bitcoin Iterate](https://github.com/rustyrussell/bitcoin-iterate) blockchain parser
- [Blocks Iterator](https://github.com/RCasatta/blocks_iterator) blockchain parser
- [Bitcoin Graph Database Builder](https://github.com/straumat/blockchain2graph)
- [Bitcoin RPC API in your browser](https://chainquery.com)
- [Dshackle Archive](https://github.com/emeraldpay/dshackle-archive) blockchain ETL
- [Hadoop Crypto Ledger](https://github.com/ZuInnoTe/hadoopcryptoledger)
- [nodsig](https://github.com/amenano/nodsig) key exposure and nonce reuse checks from your own node, offline
- [Orbit](https://github.com/s0md3v/Orbit) Cluster Analysis
- [Rust Bitcoin Indexer](https://github.com/dpc/rust-bitcoin-indexer)
- [Database Generator](https://github.com/ladimolnar/BitcoinDatabaseGenerator)

## Electrum Servers (`#electrum`)

- [Electrs](https://github.com/romanz/electrs)
- [Electrum Personal Server](https://github.com/chris-belcher/electrum-personal-server)
- [ElectrumX](https://github.com/spesmilo/electrumx)
- [Esplora](https://github.com/Blockstream/electrs)
- [Floresta](https://github.com/Davidson-Souza/Floresta)
- [Fulcrum](https://github.com/cculianu/fulcrum)
- [Mempool Electrs](https://github.com/mempool/electrs)

## Developer Tools (`#dev_tools`)

- [Awesome Extensive Tools List](https://github.com/igorbarinov/awesome-bitcoin)
- [Bitcoin Projects Search Engine](https://www.bitcoinprojects.net/)
- [Bitcoin TUI](https://github.com/janb84/bitcoin-tui) (terminal UI for nodes)
- [Blockstream Satellite](https://blockstream.com/satellite/) (send & receive data)
- [Hardware Wallet Interface](https://hwi.readthedocs.io/en/stable/) (Bitcoin Core hardware signer interface)
- [BTCPay Payment Processor](https://github.com/btcpayserver/btcpayserver)
- [Bitcoin Wallet Tracker](https://github.com/shesek/bwt) (HD wallet indexer)
- [Bria](https://github.com/GaloyMoney/bria) (multi-wallet manager)
- [btc-toolkit](https://github.com/devdavidejesus/btc-toolkit) (CLI: txs, addresses, fees, blocks & OP_RETURN)
- [Crypto Toolkit](https://guggero.github.io/cryptography-toolkit/)
- [Coinscope](https://github.com/jameslitton/coinscope) (network observer software)
- [Developer Stack](https://github.com/NGUtech/bitcoin-stack) (regtest docker setup)
- [Entropy Lab](https://github.com/OogaBoogaX/entropylab) (key & wallet generator)
- [GroupHug](https://github.com/Peach2Peach/groupHug) (transaction batching)
- [hal](https://github.com/stevenroose/hal) (rust CLI utilities)
- [HD Key Derivation Tool](https://iancoleman.io/bip39/)
- [Hyperion](https://github.com/sr-gi/hyperion) (p2p network simulator)
- [Mempoolcp](https://github.com/dev7ba/mempoolcp) (mempool copy between nodes)
- [Mempool-server](https://github.com/dev7ba/mempool-server) (mempool download)
- [Mempool-client](https://github.com/dev7ba/mempool-client) (mempool download)
- [Mule Tools](https://github.com/MuleTools/MuleTools) (alternative txn broadcasting)
- [Nigiri](https://github.com/vulpemventures/nigiri) (regtest docker setup)
- [PoW Network Simulator](https://github.com/LarryRuane/minesim)
- [PSBT Commander](https://github.com/Jared-Dahlke/psbt-commander)
- [PSBT Dump](https://github.com/peter-conalgo/psbt_dump)
- [PSBT Explorer](https://bip174.org/)
- [PSBT v2 Explorer](https://bip370.org/)
- [PSBT Faker](https://github.com/Coldcard/psbt_faker)
- [PSBT Toolkit](https://github.com/benthecarman/PSBT-Toolkit)
- [RPC GUI tool](https://github.com/rsbondi/nodes-debug)
- [Transaction Size Calculator](https://jlopp.github.io/bitcoin-transaction-size-calculator/)
- [Vanity Address Generator](https://github.com/JeanLucPons/VanitySearch)
- [Warnet](https://github.com/bitcoin-dev-project/warnet) (launch a network of nodes)
- [xpub Version Converter](https://github.com/jlopp/xpub-converter)
- [yam](https://github.com/leishman/yam) (P2P CLI network tool)

## Bitcoin Scripting (`#script`)

- [Bitcoin Dev Kit](https://bitcoindevkit.org/)
- [Bitcoin Script Debugger](https://bitcoin-script-debugger.visvirial.com/)
- [Bitcoin Script IDE](https://siminchen.github.io/bitcoinIDE/build/editor.html)
- [Bitcoin Script Explorer](https://paulkernfeld.com/bse/)
- [bitcoin4s script debugger](https://github.com/liuhongchao/bitcoin4s)
- [bitcoinutils.dev script debugger](https://bitcoinutils.dev/script/debugger)
- [Bitcoin Script Symbolic Tracer](https://github.com/dgpv/bsst)
- [BitScript](https://www.bitscript.app/) (deep dives & debugger)
- [btcdeb Script Debugger](https://github.com/kallewoof/btcdeb)
- [Covenants Script Editor](https://covenants.diy/)
- [cmarsh script debugger](https://www.crmarsh.com/script-playground/)
- [ivy lang playground](https://www.ivylang.org/bitcoin)
- [Miniscript Studio](https://adys.dev/miniscript)
- [nioctiB Script Debugger](https://bitcoin-decoder.softfork.se/)
- [Payjoin Dev Kit](https://payjoindevkit.org/)
- [Rawbit](https://rawbit.io/) (visual tx builder & script debugger)
- [Saving Satoshi Script Editor](https://script.savingsatoshi.com/)
- [Script Wizard IDE](https://ide.scriptwiz.app/)
- [Tapsim: Bitcoin Tapscript Debugger](https://github.com/halseth/tapsim)

## Programming Libraries (`#libraries`)

- [Bitcoin Cryptography library](https://github.com/nayuki/Bitcoin-Cryptography-Library) (C++ & Java)
- [Bitcoin PHP RPC library](https://github.com/denpamusic/php-bitcoinrpc)
- [Bitcoin Slices](https://github.com/RCasatta/bitcoin_slices) (0 allocation Rust parser)
- [BitcoinJS](https://github.com/bitcoinjs/bitcoinjs-lib) (JavaScript library)
- [bcoin](https://github.com/bcoin-org/bcoin) (JavaScript node & library)
- [bitcoinj](https://bitcoinj.github.io/) (Java Library)
- [bitcoin-s](https://bitcoin-s.org/) (Scala library)
- [bitcoin-ts](https://github.com/bitauth/bitcoin-ts) (TypeScript library)
- [btcd](https://github.com/btcsuite/btcd/) (Golang Library)
- [bitcoinlib](https://github.com/cryptean/bitcoinlib) (C# library)
- [Libauth](https://github.com/bitauth/libauth) (JavaScript library)
- [Libbitcoin](https://libbitcoin.info/) (C++ library)
- [Libwally-core](https://github.com/ElementsProject/libwally-core) (crypto primitives)
- [micro-btc](https://github.com/micro-btc/micro-btc) (JavaScript / TypeScript)
- [NBitcoin](https://github.com/MetacoSA/NBitcoin) (.NET library)
- [scure-btc-signer](https://github.com/paulmillr/scure-btc-signer) (audited JS/TS library)
- [NodeJS HD Key Library](https://github.com/cryptocoinjs/hdkey)
- [PHP Library](https://github.com/Bit-Wasp/bitcoin-php)
- [PHP OP_RETURN Library](https://github.com/coinspark/php-OP_RETURN)
- [Pycoin Utilities](https://github.com/richardkiss/pycoin)
- [Python BIP-329 Wallet Label Library](https://github.com/Labelbase/python-bip329)
- [Python Library](https://ofek.github.io/bit/)
- [Python OP_RETURN Library](https://github.com/F483/btctxstore)
- [Python Tools](https://github.com/sr-gi/bitcoin_tools)
- [Python Utils](https://github.com/karask/python-bitcoin-utils)
- [React Native SDK](https://github.com/photon-sdk)
- [Ruby Library](https://github.com/lian/bitcoin-ruby)
- [Rust Library](https://github.com/rust-bitcoin/rust-bitcoin)
- [rustywallet](https://github.com/nirvagold/rustywallet) (modular Rust wallet toolkit, CLI & MCP server)
- [secp256k1-kmp](https://github.com/ACINQ/secp256k1-kmp) (Kotlin library)
- [Spring Boot Starter](https://github.com/theborakompanioni/bitcoin-spring-boot-starter)
- [Swift Library](https://github.com/blockchain/libwally-swift)

## Testnet Network Info & Faucets (`#faucets`)

- [Bitaps Faucet](https://tbtc.bitaps.com/)
- [BitMixList Testnet4 Faucet](https://bitmixlist.org/faucet) (0.5 tBTC4 per claim)
- [Coinfaucet.eu](https://coinfaucet.eu/en/btc-testnet/)
- [CPUNet](https://github.com/braidpool/bitcoin/blob/cpunet/contrib/cpunet/README.md)
- [Kuttler's Faucet](https://kuttler.eu/en/bitcoin/btc/faucet/)
- [Mempool Testnet4 Faucet](https://mempool.space/testnet4/faucet) (login required)
- [Mutinynet](https://blog.mutinywallet.com/mutinynet/)
- [Testnet.help](https://testnet.help/en/btcfaucet/testnet)
- [Testnet5.com](https://testnet5.com/)
- [UO1 Faucet](https://bitcoinfaucet.uo1.net/)

## Signed Message Verifiers (`#message`)

- [Check Message](https://checkmsg.org/)
- [hal](https://github.com/stevenroose/hal/) (command line)
- [Verify Message](https://www.verifybitcoinmessage.com/)

## Frequently Asked Questions

### Should I test Bitcoin applications on Testnet, Signet, or Regtest?
Use Regtest for fast deterministic local unit tests, Signet for predictable multi-party staging without block storms, and Testnet4 for public peer-to-peer integration testing.

### What is a PSBT (Partially Signed Bitcoin Transaction)?
Defined in BIP174 and BIP370, PSBT is an interoperable binary/base64 format that lets wallets, air-gapped hardware signers, and multisig coordinators construct and sign transactions safely across devices.

---

## Suggest a Resource via GitHub Pull Request

Found a high-signal educational resource that belongs on `bitcoin-information/developer-tools.html`? Contributions from developers and AI agents are welcome:
1. Read the acceptance criteria and formatting rules in [`AGENTS.md`](https://github.com/jlopp/lopp.net/blob/master/AGENTS.md).
2. Verify the URL resolves over HTTPS, has no referral/affiliate tracking, and is not already listed.
3. Edit [`bitcoin-information/developer-tools.html`](https://github.com/jlopp/lopp.net/blob/master/bitcoin-information/developer-tools.html) and insert an `<li>` alphabetically inside the matching `<h2 id="...">` section's `<ul>`.
4. Keep post-link annotations `<= 40` characters and include `target="_blank" rel="noopener"` on external links.
