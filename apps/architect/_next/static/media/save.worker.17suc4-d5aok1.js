import "./worker-scope";
import { createDocumentWorkerHandler } from "./worker";
const handle = createDocumentWorkerHandler(
  (document, input) => {
    const snapshot = input.snapshot ?? document.snapshot();
    return { json: JSON.stringify(snapshot), nodeCount: Object.keys(snapshot.nodes).length };
  },
  (result) => self.postMessage(result)
);
self.onmessage = (event) => handle(event.data);
