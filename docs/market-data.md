# Market data in the HTS API

The HTS market-data API pushes live quotes with five price levels for securities and equity options on the Shanghai and Shenzhen exchanges. It offers no bars and no history. The documents say nothing about storing the data or passing it on, so ask the broker before using it as a source for other projects.

This page covers the October 2022 package with market-data API 5.1.7.0. It was written from the documents alone, except for the section on the simulation.

## Sources

The files are private. The codes below are used in the tables, followed by a line or page number.

| Code | File |
| --- | --- |
| H | `DFITCSECMdApi.h`, the market-data interface, in `DFITC_SEC_API/linux_x64/include` |
| S | `DFITCSECApiStruct.h`, the data structures, same folder |
| T | `DFITCSECApiDataType.h`, types and constants, same folder |
| X | `DFITCSECTraderApi.h`, the trading interface, same folder |
| E | `error.xml`, same folder |
| R | API reference (`证券API程序接口说明文档_HTS.doc`, 189 pages) |
| F | FAQ (`HTS_类CTP接口常见问题说明.docx`, 14 pages) |
| D | Demo manual (`HTS_DFITC_SEC_DEMO操作手册.docx`, 33 pages) |
| N | `readme.txt`, the release notes |
| G | Broker access guide (`顶点HTS系统新一代交易接入指南.docx`), by paragraph |

Page numbers are those Word shows for the original files. H and S are identical on Linux and Windows.

## What it delivers

| Question | Answer | Where |
| --- | --- | --- |
| Live quotes | Yes. After a subscription, each update arrives through a callback. Securities and options have separate callbacks. | H 123, 129; R p. 180, 184 |
| Depth | Five bid and five ask levels, each with price and quantity. | S 2959–2978 |
| Indices | The securities feed accepts index codes. The reference uses the Shanghai Composite as an example. | R p. 172 |
| Single quote on request | For one security, through the trading API and its login. Indices are excluded. | X 979; R p. 33, 104 |
| Option contract list | Through the trading API. Each contract comes with its terms, limits, margin figures and a five-level quote. | X 1111; S 1463; R p. 56, 129 |
| List of available instruments | Exchange, code and name only, without prices. | H 265, 272; S 1730 |
| Bars | None. The interface has no such request or callback. | H, whole file |
| History or replay | None. The interface has no request that takes a date or a time range. | H, whole file |
| Trade-by-trade or order-by-order data | None. | H, whole file |
| Greeks or implied volatility | None among the fields. | S 2918–2987 |

## Fields in a quote

| Group | Content | Where |
| --- | --- | --- |
| Identity | Security code, name, exchange, trading day | S 2937–2942 |
| Reference prices | Previous close, open, upper and lower price limit | S 2943–2946 |
| Trading | Last, high and low price, quantity traded, turnover, update time | S 2953–2958 |
| Depth | Levels one to five on both sides | S 2959–2978 |
| Phase | A code for the trading phase, opening restrictions and whether new orders are accepted | S 2979; R p. 185–186 |
| Options only | Contract identifier, strike, previous and current settlement price, open interest, dynamic reference price, one reserved time field | S 2918–2927 |
| Securities only | Two price-earnings ratios | S 2930–2934 |

Prices are floating-point numbers (T 209). The update time is text with room for 12 characters (T 177), and the date comes only from the trading day.

## Exchanges and subscriptions

| Question | Answer | Where |
| --- | --- | --- |
| Exchanges | Shanghai and Shenzhen are the only two exchange codes. Futures exchanges and the Beijing exchange have none. | T 379–383 |
| How to subscribe | By a list of codes with the exchange in front, by whole exchange, or for everything at once with a wildcard: `*` for securities, `#` for options. | H 188–189, 206–207; R p. 172, 174–177; F p. 14 |
| Number of subscriptions | No limit is stated. | R p. 172, 175 |
| Securities and options together | One API instance handles one of the two. Use two instances for both. | F p. 13 |
| Transport | TCP or UDP, chosen in the address. A front may lack multicast. | H 169–170; E 17 |
| After a lost connection | The API reconnects by itself. The program can then log in again. | R p. 14 |
| Slow programs | Callbacks run on the receiving thread, so hand the data to a queue. | R p. 12–13 |

## What access needs

- **An address.** Market data has its own front. The broker's guide lists one for option quotes that also carries the securities quotes (G 9).
- **A login.** Subscribing requires a login first (R p. 172, 175). The request holds an account and a password (S 64–74). The server decides whether it checks them (D p. 10), and a market-data password can be changed separately (H 279; R p. 176).
- **No terminal details for this login.** The demo manual says they can be left out for the option feed (D p. 10). The trading login does need the registration values (R p. 15).
- **A tested account.** The broker's derivatives department supplies the test account. The production address follows after the test (G 6, 10).

## Storing the data and passing it on

None of the files above has a rule on recording, storing, sharing or reselling quotes. The same is true of the broker's blank filing forms and its programme-trading agreement. This silence is not a permission. Until the broker answers in writing, use the feed only for the account holder's own trading and keep recorded quotes out of shared data sets.

## What the documents do not say

- How often quotes are sent, and whether each update is a snapshot or marks a trade.
- Whether the quotes are real-time or delayed, and the expected delay.
- The format and time zone of the update time.
- Whether quantity traded and turnover are totals for the day.
- Whether subscriptions survive a reconnect in the market-data API.
- A limit on subscriptions, sessions or logins.
- Fees, exchange licences and the terms for quotes in production.

The reference and the error file also disagree on one code: a wrong market-data front is -16 in R p. 172 and -17 in E 16.

## Seen in the simulation

These points come from the project's own tests in the broker's simulated environment between 9 and 16 December 2026. The records are private. Production was not tested.

- The option feed accepted the login and delivered two-sided quotes for Shanghai 50ETF options. Quotes for all 168 listed contracts arrived in one session.
- On 9 December a quote arrived, but no confirmation of the subscription came within 15 seconds. Do not wait for it before processing quotes.
- Quotes can be old. On the afternoon of 10 December the newest was about 35 minutes behind the clock. Check the update time before using a price.
- Shenzhen, the securities feed and UDP were not tested.

## Questions for the broker

1. May the account holder store the quotes, and for how long?
2. May other programs or projects of the same person use them? May anyone else?
3. Is the production feed real-time, and does it need a separate application, licence or fee?
4. Is there a limit on contracts or sessions?

[Return to the project guide](../README.md)
