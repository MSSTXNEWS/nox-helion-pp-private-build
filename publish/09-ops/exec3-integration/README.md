# Exec 3 integrated staged candidate

The staged release fuses the backend and LIFE handlers in a separate candidate tree and validates their compatibility. It also checks the Cascade, Selfwork and Ops adapters. Existing launchers, production files, service configuration, queue, and models stay untouched. Do not copy the candidate over the current runtime: the deployed web bridge has not been migrated to owner authentication, and isolated tests are not production acceptance.

Install and check: existing authorized NOX deployment poller runs fixed receipt slot396, pins all inputs, copies them under the staging root, runs tests, and promotes only the verified non-live candidate directory. Temporary JavaScript checks may use [verified Node.js LTS](https://nodejs.org/en/blog/release/v22.23.5/), without replacing any system installation. Any nonzero receipt means the candidate was withheld.
