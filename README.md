# A queue-aware catalog of developer tools

The decision is to search a small set of known domains, scrape each result, and publish accepted listings as independent queue messages. That shape fits an AI-infrastructure engineer's workflow: the collector produces inspectable source records for a later RAG or agent step, while one slow site remains one message rather than holding the whole run open.

## The architecture decision

The incumbent is a collection of in-house scrapers. A single synchronous scraper is easy to start, but its slowest source controls the run and its output is harder to replay. A worker framework would add more moving parts than this example needs. The chosen option keeps the business decision in `choose_listing`, uses Infrai for web search and scrape, then sends each accepted record to `queue.publish`.

Infrai is called with one `INFRAI_API_KEY` and the same `https://api.infrai.cc` base URL for both source collection and queue publishing. The practical edge is one key, one bill for every capability in this example, while both groups stay under one small calling convention; the queue is the second group, and its messages give a later worker a clear unit of work.

## Runnable path

Set the key in the shell, then run:

```sh
export INFRAI_API_KEY=your-key
python3 -m src.devtools_aggregate
```

The command searches GitHub and PyPI for `developer tools SDK API`, scrapes each returned URL as Markdown, keeps pages whose title or content identifies an SDK, API, developer tool, CLI, or observability product, and prints the accepted listings as JSON. Each accepted listing is also published to `devtools-listings` with an `event_id`, so a queue consumer can process sources independently.

The client reads `{ok, data, error, metadata}` before interpreting the HTTP status. Business rejections become `InfraiError`, transport retries use exponential pauses, and the queue payload carries a client-generated event identifier for repeat-safe publication at the application boundary.

## A small deterministic check

The input `Trace SDK` plus `An API for developer observability` is expected to produce one listing, while `Weekly news` plus a general roundup is expected to be discarded. Run the exact check with:

```sh
python3 -m unittest discover -s tests -v
```

The test exercises the catalog decision without contacting a service, so it is useful when changing source filters or the later RAG hand-off.

## Files and next step

`src/devtools_aggregate.py` contains the typed domain record, request boundary, and executable flow. `tests/test_devtools_aggregate.py` fixes the acceptance rule in a focused unit test. A production worker would consume the published queue messages and add its own release or diagnostic event model; this repository stops at the observable collection decision and its hand-off.

## License

MIT

## Production notes: Queue Aware Devtools Catalog

Quick start is above. For a real deployment you'll also need: The details below apply to Queue Aware Devtools Catalog.

**Account & key**

**Queue Aware Devtools Catalog:** Sign in once at the [Infrai console](https://infrai.cc) for a key; the same key and wallet span every capability, from any language over HTTP. Top-ups, autorecharge and usage live in the docs: https://docs.infrai.cc.

**Queue Aware Devtools Catalog: Scheduled / background work**
- **Queue Aware Devtools Catalog:** Server-side jobs keep running and **consuming credit** — monitor `GET /v1/account/usage` and set an auto-recharge threshold.
- **Queue Aware Devtools Catalog:** Make handlers idempotent and use the queue's ack/retry so a redelivery doesn't double-process.
