# Peg Atlas — Solana stablecoin analytics

A read-only report for analysts and writers comparing hourly **USDT per USDC** closes across three independently tracked Solana venues. The goal is to distinguish a disagreement across pools from a single unrepresentative close, not to judge a peg to USD or recommend a trade.

## Run

Requirements: Python 3.10+, curl and HTTPS access to CoinGecko's public MCP. No sign-in, wallet or API key is required.

```sh
python refresh.py snapshot.json
python atlas.py snapshot.json
python -m unittest -v
```

Open `index.html` in a browser. The generated report also works offline. The included `snapshot.json` can reproduce the demonstration without API calls.

## How CoinGecko API is used

The refresh script calls the official [public MCP](https://mcp.api.coingecko.com/) to request [pool OHLCV](https://docs.coingecko.com/reference/pool-ohlcv-contract-address) via the pre-authenticated SDK. It requests hourly candles with `currency=token`, `token=base`, and no empty intervals. The report attributes CoinGecko and links each pool to its GeckoTerminal page. No keys or private data appear in this repository.

## How Solana is used

The data reflect executed swaps on Raydium, Orca and PancakeSwap Solana. The program verifies both canonical mint addresses rather than matching display symbols, normalizes the pair direction, excludes the active UTC hour, and keeps a gap where no usable candle exists. Only hours with two or more pools contribute to the cross-pool gap count. No wallet or transaction is involved.

## Scope and limitations

Positive basis points mean one USDC closed above one USDT. This is a relative token quote, not USD pricing. Pool closes within the same hour may use different trade times, so the spread isn't an executable quote. No liquidity guarantee or solvency inference. Three named pools are a sample, not a census. Peg Atlas was created for the Analytics track from December 4, 2026 as a separate project; it does not reuse the Pool Lens implementation.

## Screenshots
![Overview](overview.png)
![Coverage](coverage.png)
