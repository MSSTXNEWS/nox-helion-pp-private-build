import "@pascal-app/core/worker-scope";
import { createDocumentWorkerHandler } from "@pascal-app/core/document";
import {
  buildPageWorkerResult,
  pageTransfers
} from "../../engine/compiler/page-worker";
const handle = createDocumentWorkerHandler(
  (_document, input) => buildPageWorkerResult(input),
  (result, transfer) => self.postMessage(result, { transfer }),
  pageTransfers
);
self.onmessage = (event) => handle(event.data);
